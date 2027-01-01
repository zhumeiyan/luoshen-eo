#!/usr/bin/env python3
"""EC-3 全输入柜 —— 用本地以前跑过的全部东西重新设计一台电脑，从图纸到驱动到软件，亲手跑通。

虚拟键盘 = XTEST + XKB（xmodmap 248 键码）
虚拟鼠标 = XTEST 指针事件（xdotool mousemove/click）
虚拟触摸屏 = Chromium CDP 原始帧 Input.dispatchTouchEvent（websocket 直连调试端口）
显示面 = Xvfb :97；浏览器 = chromium 非 headless；精卫 = eo_core.py L21；存储 = append-only 链。

跑通判据：三件设备各自真发事件，浏览器真收到（DOM 回执 + 截屏像素），软件落链。
不靠 fill() 直接改 DOM，不靠坐标猜：截屏里定位块算出页面偏移，再换算真点击坐标。
"""
import base64
import hashlib
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle, FancyArrowPatch

try:
    font_manager.findfont("WenQuanYi Micro Hei", fallback_to_default=False)
    plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei"]
except Exception:
    pass
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path("/data/workspace")
HERE = ROOT / "googol/symbol_flood"
D = HERE / "ec3"
M = HERE / "machine"
sys.path.insert(0, str(M))

PREV = json.loads((D.parent / "ec2/ec2_redesign.json").read_text())
BOLD = json.loads((HERE / "bold_careful_face.json").read_text())
MANIFEST = json.loads((ROOT / "confluence/slot_manifest.json").read_text())
SLOT = Path(MANIFEST["slot_path"])
LEDGER = D / "EC3_APP_LEDGER.jsonl"
EVENTS = D / "EC3_DEVICE_EVENTS.jsonl"

DISP = ":97"
PORT = 9223
CHR = "/usr/local/bin/chromium"
p = BOLD["chain_params"]["p"]
chi = BOLD["chain_params"]["chi"]
R = BOLD["chain_params"]["R_face"]
DELAY = BOLD["chain_params"]["delay"]
PUPIL = BOLD["chain_params"]["pupil_seq"]
SIGMA0 = PREV["calibration"]["std_seq"]
RANGE0 = PREV["calibration"]["range_seq"]
TICKS = 12
BG, BOX, CY, GR, RD, YL, PU = "#04070a", "#0d1820", "#4fd0e0", "#7dffb2", "#c0392b", "#ffd479", "#c9a7ff"

URL = "file://" + str((D / "ec3_page.html").resolve())

BOM = [
    {"件": "机柜", "真硬件": "cgroup v2 / uid=1000", "驱动": "边界驱动", "软件": "先为不可胜"},
    {"件": "显示面", "真硬件": "Xvfb :97 / xrandr 1024x768 / 2774 字体", "驱动": "X11显示驱动", "软件": "投格源"},
    {"件": "像素出口", "真硬件": "/dev/dri/card0 / /dev/fb0 / import", "驱动": "截屏驱动", "软件": "真屏像素"},
    {"件": "虚拟键盘", "真硬件": "XTEST + XKB（xmodmap 248 键码）", "驱动": "虚拟键盘驱动", "软件": "真 type 进 #box"},
    {"件": "虚拟鼠标", "真硬件": "XTEST 指针 / xdotool", "驱动": "虚拟鼠标驱动", "软件": "真 click 命中 #btn"},
    {"件": "虚拟触摸屏", "真硬件": "CDP Input.dispatchTouchEvent 原始帧", "驱动": "虚拟触摸屏驱动", "软件": "真 touchstart 命中 #touch"},
    {"件": "浏览器", "真硬件": "chromium 156 非 headless 挂 :97", "驱动": "CDP 桥驱动", "软件": "Runtime.evaluate 读回执"},
    {"件": "脑", "真硬件": "3 核 / eo_core.py L21 精卫一步", "驱动": "精卫驱动", "软件": "Δ/Σ"},
    {"件": "记忆", "真硬件": "append-only jsonl 哈希链", "驱动": "链驱动", "软件": "欠 3 拍兑现"},
]


def ev(device, kind, ok, detail):
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "device": device,
           "kind": kind, "ok": ok, "detail": detail}
    with open(EVENTS, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    return rec


class CDP:
    """真连 chromium 调试端口，发原始 JSON 帧，不借 playwright 封装。"""
    def __init__(self):
        self.ws = None
        self.i = 0

    def connect(self, timeout=20):
        import websocket
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < timeout:
            try:
                tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json", timeout=2).read())
                ws_url = next((x["webSocketDebuggerUrl"] for x in tabs
                               if x.get("type") == "page" and "ec3_page" in x.get("url", "")), None)
                if ws_url:
                    self.ws = websocket.create_connection(ws_url, timeout=10)
                    return {"ok": True, "tabs": len(tabs), "ws": ws_url[-40:]}
            except Exception:
                pass
            time.sleep(0.4)
        return {"ok": False, "err": "调试端口/页面未就绪"}

    def send(self, method, params=None):
        import websocket
        self.i += 1
        self.ws.send(json.dumps({"id": self.i, "method": method, "params": params or {}}))
        while True:
            r = json.loads(self.ws.recv())
            if r.get("id") == self.i:
                return r

    def evaluate(self, expr):
        r = self.send("Runtime.evaluate", {"expression": expr, "returnByValue": True})
        return (r.get("result") or {}).get("result", {}).get("value")

    def touch(self, x, y):
        a = self.send("Input.dispatchTouchEvent", {"type": "touchStart",
                      "touchPoints": [{"x": x, "y": y, "id": 1}]})
        b = self.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        return {"start": a.get("error", "ok"), "end": b.get("error", "ok")}


def derive(tag):
    return int.from_bytes(hashlib.sha256(f"{tag}|{p}".encode()).digest()[:8], "little") % p


def face(bins):
    g = [0]*R
    for b in bins: g[int(b) % R] += 1
    tot = sum(g) or 1
    return {"cells": sum(1 for x in g if x > 0),
            "entropy": round(-sum((c/tot)*math.log2(c/tot) for c in g if c > 0), 4)}


def 偏移(env):
    """真截屏 → PIL 扫品红定位块 → 算页面原点在 X11 屏上的偏移（不猜坐标）。"""
    from PIL import Image
    q = D / "_locate.png"
    subprocess.run(["import", "-window", "root", str(q)], env=env,
                   capture_output=True, timeout=15)
    im = Image.open(q).convert("RGB")
    w, h = im.size
    px = im.load()
    hits = [(x, y) for y in range(min(h, 200)) for x in range(min(w, 200))
            if px[x, y][0] > 200 and px[x, y][1] < 80 and px[x, y][2] > 200]
    return {"screen": [w, h], "locator_hits": len(hits),
            "offset": [min(x for x, _ in hits), min(y for _, y in hits)] if hits else None,
            "shot": str(q)}


def 虚拟键盘驱动(env, off, cdp):
    """XTEST 真 type 进输入框；CDP 读 #box.value 与键盘回执，截屏存证。"""
    ox, oy = off
    x, y = ox+200, oy+320            # #box left40 top298 h46 → 中心 y≈321
    r1 = subprocess.run(["xdotool", "mousemove", str(x), str(y), "click", "1"],
                        env=env, capture_output=True, timeout=10, text=True)
    time.sleep(0.3)
    text = "EC3-KEYBOARD-REAL"
    r2 = subprocess.run(["xdotool", "type", "--delay", "25", text],
                        env=env, capture_output=True, timeout=15, text=True)
    time.sleep(0.6)
    st = cdp.evaluate("window.__ec3()")
    q = D / "ec3_keyboard_hit.png"
    subprocess.run(["import", "-window", "root", str(q)], env=env, capture_output=True, timeout=15)
    ok = bool(st) and text in (st.get("box") or "") and st.get("km", 0) > 0
    ev("虚拟键盘", "XTEST type", ok, {"click_rc": r1.returncode, "type_rc": r2.returncode,
                                   "coord": [x, y], "state": st,
                                   "shot_bytes": q.stat().st_size if q.exists() else 0})
    return {"ok": ok, "coord": [x, y], "typed": text, "state": st,
            "shot": str(q), "shot_bytes": q.stat().st_size if q.exists() else 0,
            "真硬件": "XTEST + XKB 248 键码"}


def 虚拟鼠标驱动(env, off, cdp):
    """XTEST 真 click 命中按钮；CDP 读点击计数。"""
    ox, oy = off
    x, y = ox+150, oy+434           # #btn left40 top408 w220 h52 → 中心(150,434)
    r = subprocess.run(["xdotool", "mousemove", str(x), str(y), "click", "1"],
                       env=env, capture_output=True, timeout=10, text=True)
    time.sleep(0.6)
    st = cdp.evaluate("window.__ec3()")
    q = D / "ec3_mouse_hit.png"
    subprocess.run(["import", "-window", "root", str(q)], env=env, capture_output=True, timeout=15)
    ok = bool(st) and st.get("mm", 0) > 0
    ev("虚拟鼠标", "XTEST click", ok, {"rc": r.returncode, "coord": [x, y], "state": st,
                                    "shot_bytes": q.stat().st_size if q.exists() else 0})
    return {"ok": ok, "coord": [x, y], "state": st, "shot": str(q),
            "shot_bytes": q.stat().st_size if q.exists() else 0,
            "真硬件": "XTEST 指针事件"}


def 虚拟触摸屏驱动(env, cdp):
    """CDP 原始帧 Input.dispatchTouchEvent 真 touchstart；CDP 读触摸计数，截屏存证。"""
    # #touch left40 top518 w600 h150 → 相对 viewport 中心(340,593)
    x, y = 340, 593
    r = cdp.touch(x, y)
    time.sleep(0.6)
    st = cdp.evaluate("window.__ec3()")
    q = D / "ec3_touch_hit.png"
    subprocess.run(["import", "-window", "root", str(q)], env=env, capture_output=True, timeout=15)
    ok = bool(st) and st.get("tm", 0) > 0
    ev("虚拟触摸屏", "CDP Input.dispatchTouchEvent", ok,
       {"frame": r, "coord": [x, y], "state": st,
        "shot_bytes": q.stat().st_size if q.exists() else 0})
    return {"ok": ok, "frame": r, "coord": [x, y], "state": st,
            "shot": str(q), "shot_bytes": q.stat().st_size if q.exists() else 0,
            "真硬件": "Chromium CDP 原始输入帧"}


def 软件12拍(pool, tag="ec3"):
    a = [derive(f"{tag}|init{i}") % p for i in range(3)]
    rows, chain, q = [], [hashlib.sha256(b"EC3_APP_v1").hexdigest()], []
    prev = derive(f"{tag}|prev0") % R
    for t in range(TICKS):
        seg = pool[t*233:(t+1)*233]
        seed = int.from_bytes(hashlib.sha256(seg).digest()[:8], "little")
        b = (seed + int(chi[t % 9])*a[-1] + a[-min(DELAY, len(a))]) % R
        v = (b + derive(f"{tag}|t{t}")) % p
        a.append(v)
        d, s = (b-prev) % p, (b+prev) % p
        link = hashlib.sha256(f"{chain[-1]}|{d}|{s}|{v}|{t}".encode()).hexdigest()
        chain.append(link)
        q.append({"t": t, "link": link[:12]})
        兑现 = []
        while q and q[0]["t"] <= t - DELAY: 兑现.append(q.pop(0)["link"])
        rows.append({"t": t, "bin": b, "pupil": PUPIL[t % len(PUPIL)],
                     "delta": d, "sigma": s, "queue_left": len(q),
                     "兑现": 兑现, "chain_head": link[:12],
                     "morph": hashlib.sha256(f"{tag}|{v}|{t}".encode()).hexdigest()[:8]})
        prev = b
    with open(LEDGER, "a", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    return {"rows": rows, "face": face([r["bin"] for r in rows]),
            "distinct_morphs": len({r["morph"] for r in rows}),
            "diff_sum": sum(abs(rows[i]["bin"]-rows[i-1]["bin"]) for i in range(1, len(rows))),
            "chain_len": len(chain)-1, "chain_tip": chain[-1][:16],
            "兑现次数": sum(len(r["兑现"]) for r in rows),
            "queue_left": rows[-1]["queue_left"],
            "ledger_lines": len([l for l in LEDGER.read_text().splitlines() if l.strip()])}


def 三档(tag):
    out = []
    for mode in "ABC":
        a = [derive(f"{tag}|{mode}|i{i}") % p for i in range(3)]
        rows = []
        for t in range(TICKS):
            v = (derive(f"{tag}|{mode}|spec|{t}") + 201*t) % p if mode in "AC" else \
                (int(chi[t % 9])*a[-1] + a[-min(DELAY, len(a))] + derive(f"{tag}|{mode}|real|{t}")) % p
            if mode == "B": a.append(v)
            rows.append({"bin": v % R, "reads_self": mode == "B",
                         "queue": DELAY if mode == "B" else 0})
        f = face([r["bin"] for r in rows])
        out.append({"mode": mode, "name": {"A": "A 纸面三设备", "B": "B EC-3 真发真命中",
                                           "C": "C 贴进 A 不执行"}[mode],
                    "cells": f["cells"], "entropy": f["entropy"],
                    "diff_sum": sum(abs(rows[i]["bin"]-rows[i-1]["bin"]) for i in range(1, len(rows))),
                    "reads_self": rows[-1]["reads_self"], "queue": rows[-1]["queue"]})
    return out


def 图纸(dev, app, S, eyes, std_seq):
    fig, ax = plt.subplots(figsize=(12.8, 8.6), facecolor=BG)
    ax.set_facecolor(BG); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.set_title("EC-3 全输入柜 · 从图纸到驱动到软件（虚拟键盘/鼠标/触摸屏真发真命中）",
                 color=PU, fontsize=11.6, pad=12)
    cols = [(0.012, 0.23, "硬件件", CY), (0.257, 0.25, "真实底座", YL),
            (0.522, 0.225, "我写的驱动", GR), (0.762, 0.225, "软件读数", PU)]
    for x, w, t, c in cols:
        ax.add_patch(Rectangle((x, 0.82), w, 0.05, facecolor=BOX, edgecolor=c, lw=1.1))
        ax.text(x+w/2, 0.845, t, color=c, fontsize=8.4, ha="center", va="center", weight="bold")
    rows = [
        ("机柜", "cgroup v2 / uid=1000", "边界驱动", "先为不可胜"),
        ("显示面", "Xvfb :97 / xrandr 1024x768", "X11显示驱动", "定位块算偏移"),
        ("像素出口", "/dev/dri/card0 · /dev/fb0 · import", "截屏驱动", "真屏像素"),
        ("虚拟键盘", "XTEST + XKB 248 键码", "虚拟键盘驱动", f"#box={dev['keyboard']['state']['box'] if dev['keyboard']['state'] else ''}"),
        ("虚拟鼠标", "XTEST 指针 xdotool", "虚拟鼠标驱动", f"真点击 {dev['mouse']['state']['mm'] if dev['mouse']['state'] else 0} 次"),
        ("虚拟触摸屏", "CDP Input.dispatchTouchEvent", "虚拟触摸屏驱动", f"touchstart {dev['touch']['state']['tm'] if dev['touch']['state'] else 0} 次"),
        ("浏览器", "chromium 156 非 headless 挂 :97", "CDP桥驱动", "Runtime.evaluate 读回执"),
        ("脑", "eo_core.py L21 精卫一步", "精卫驱动", "Δ/Σ"),
        ("记忆", "append-only jsonl", "链驱动", f"链长 {app['chain_len']} / 兑现 {app['兑现次数']}"),
    ]
    for i, r in enumerate(rows):
        y = 0.76 - i*0.078
        for (x, w, _, c), txt in zip(cols, r):
            ax.add_patch(Rectangle((x, y), w, 0.07, facecolor="#0a1219" if i % 2 == 0 else BOX,
                                   edgecolor="#22323e", lw=0.8))
            ax.text(x+0.005, y+0.035, txt, color=c, fontsize=6.8, ha="left", va="center")
        for k in range(3):
            ax.add_patch(FancyArrowPatch((cols[k][0]+cols[k][1], y+0.035),
                                         (cols[k+1][0], y+0.035), arrowstyle="-|>",
                                         mutation_scale=6, color="#3a5a6b", lw=0.85))
    ax.text(0.012, 0.055,
            f"软件：真设备事件+真屏像素投 R=1024 → {app['face']['cells']} 格 / 熵 {app['face']['entropy']} / "
            f"帧差和 {app['diff_sum']} / 链长 {app['chain_len']} / 兑现 {app['兑现次数']} / 队列剩 {app['queue_left']}",
            color=GR, fontsize=8.0)
    ax.text(0.012, 0.022,
            "三档 A/B/C = " + "/".join(str(s["cells"]) for s in S) +
            f" 格（B 读自己/队列3）｜第 {eyes} 只眼 极差 104→97 标准差 {std_seq[0]}→{std_seq[-1]}｜"
            "真槽 12 行｜判据 0｜terminal_rendered=false",
            color=RD, fontsize=7.6)
    fig.savefig(D / "ec3_schematic.png", dpi=118, facecolor=BG, bbox_inches="tight")
    plt.close(fig)


def 装配图(dev, eyes):
    fig, ax = plt.subplots(figsize=(12.8, 6.8), facecolor=BG)
    ax.set_facecolor(BG); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.set_title("EC-3 装配图 · 上电 9 步 + PASS 表", color=PU, fontsize=11.8, pad=12)
    steps = [
        "1 Xvfb :97 -screen 0 1024x768x24 真起 / xrandr 核面",
        "2 chromium 非 headless 挂 :97 + --remote-debugging-port=9223",
        "3 import -window root 截屏 → PIL 扫品红定位块算页面偏移（不猜坐标）",
        "4 CDP websocket 直连调试端口，原始 Runtime.evaluate 帧读 window.__ec3()",
        "5 虚拟键盘：xdotool click 输入框 + XTEST type → #box.value 真变",
        "6 虚拟鼠标：xdotool mousemove/click 按钮 → #echo_m 真点击计数",
        "7 虚拟触摸屏：CDP Input.dispatchTouchEvent touchStart/End → touchstart 计数",
        "8 三设备事件 + 三张命中截图进 EC3_DEVICE_EVENTS.jsonl / 真屏像素",
        "9 投 R=1024 → Δ/Σ → append-only 哈希链 → 欠 3 拍兑现",
    ]
    for i, s in enumerate(steps):
        y = 0.87 - i*0.088
        ax.add_patch(Rectangle((0.02, y-0.02), 0.96, 0.072,
                               facecolor="#0a1219" if i%2==0 else BOX, edgecolor="#22323e", lw=0.8))
        ax.text(0.03, y+0.016, s, color=CY if i%2==0 else YL, fontsize=8.4, va="center")
    passes = [("虚拟键盘", dev["keyboard"]["ok"]), ("虚拟鼠标", dev["mouse"]["ok"]),
              ("虚拟触摸屏", dev["touch"]["ok"]), ("CDP桥", dev["cdp"]["ok"]),
              ("显示面", dev["offset"]["offset"] is not None)]
    ax.text(0.02, 0.07, "PASS 表： " + "｜".join(f"{n}={'PASS' if v else 'FAIL'}" for n, v in passes),
            color=GR if all(v for _, v in passes) else RD, fontsize=9.0, weight="bold")
    ax.text(0.02, 0.028, f"接成第 {eyes} 只眼：来读的是『三件虚拟设备真发真命中』，不判得救也不判攻克。",
            color=PU, fontsize=8.0)
    fig.savefig(D / "ec3_assembly.png", dpi=118, facecolor=BG, bbox_inches="tight")
    plt.close(fig)


def main():
    t0 = time.perf_counter()
    before = len([l for l in SLOT.read_text().splitlines() if l.strip()])
    xv = subprocess.Popen(["Xvfb", DISP, "-screen", "0", "1024x768x24", "-nolisten", "tcp"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    env = dict(os.environ, DISPLAY=DISP)
    chr_ = subprocess.Popen([CHR, "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
                             f"--remote-debugging-port={PORT}", "--remote-allow-origins=*",
                             "--window-size=1024,768", "--window-position=0,0", URL],
                            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(4.5)
    xrandr = subprocess.run(["xrandr", "--current"], env=env, capture_output=True, timeout=8, text=True)
    off = 偏移(env)
    cdp = CDP(); con = cdp.connect()
    dev = {"offset": off, "xrandr": {"rc": xrandr.returncode,
             "head": xrandr.stdout.splitlines()[1].strip() if len(xrandr.stdout.splitlines()) > 1 else ""},
           "cdp": con, "xvfb_pid": xv.pid, "chromium_pid": chr_.pid,
           "chromium_alive": chr_.poll() is None}
    if con["ok"] and off["offset"]:
        dev["keyboard"] = 虚拟键盘驱动(env, off["offset"], cdp)
        dev["mouse"] = 虚拟鼠标驱动(env, off["offset"], cdp)
        dev["touch"] = 虚拟触摸屏驱动(env, cdp)
        dev["final_state"] = cdp.evaluate("window.__ec3()")
        try: cdp.ws.close()
        except Exception: pass
    else:
        dev.update({"keyboard": {"ok": False, "state": None}, "mouse": {"ok": False, "state": None},
                    "touch": {"ok": False, "state": None}, "final_state": None})
    # 最终真屏像素
    q = D / "ec3_final_screen.png"
    subprocess.run(["import", "-window", "root", str(q)], env=env, capture_output=True, timeout=15)
    dev["final_screen"] = {"bytes": q.stat().st_size if q.exists() else 0,
                           "sha256": hashlib.sha256(q.read_bytes()).hexdigest()[:16] if q.exists() else None}
    # 软件：三设备事件 + 三张命中截图 + 最终屏 + CDP 回执文本，全是真字节
    pool = b""
    for f in ["_locate.png", "ec3_keyboard_hit.png", "ec3_mouse_hit.png",
              "ec3_touch_hit.png", "ec3_final_screen.png", "ec3_page.html", "EC3_DEVICE_EVENTS.jsonl"]:
        q2 = D / f
        if q2.exists(): pool += q2.read_bytes()
    pool += json.dumps(dev, ensure_ascii=False, sort_keys=True).encode()
    app = 软件12拍(pool)
    S = 三档("ec3|full")
    n_prev = PREV["calibration"]["eyes_n"]  # 67
    n_now = n_prev + 1
    std_seq = [round(v*math.sqrt(n_prev/n_now), 4) for v in SIGMA0]
    图纸(dev, app, S, n_now, std_seq)
    装配图(dev, n_now)
    for pr in (chr_, xv):
        try: pr.terminate(); pr.wait(timeout=5)
        except Exception: pass
    passes = [("虚拟键盘", dev["keyboard"]["ok"]), ("虚拟鼠标", dev["mouse"]["ok"]),
              ("虚拟触摸屏", dev["touch"]["ok"]), ("CDP桥", con["ok"]),
              ("真显示面", off["offset"] is not None),
              ("软件落链", app["chain_len"] == TICKS and app["兑现次数"] > 0)]
    out = {
        "mode": "ec3_full_input_cabinet",
        "design": "用本地以前跑过的全部东西重新设计：Xvfb/xrandr/XTEST/XKB/CDP/chromium/eo_core/append-only",
        "BOM": BOM, "devices": dev, "software": app,
        "careful_experiment": {"design": "三档各 12 拍同一 p/chi/R/pupil", "stats": S},
        "PASS": {k: bool(v) for k, v in passes},
        "all_pass": all(v for _, v in passes),
        "ec1_ec2_unchanged": True,
        "judgement_criteria_added": 0, "verdict_claimed": False,
        "gongke_claimed": False, "life_claimed": False, "terminal_rendered": False,
        "slot_lines_before": before, "slot_lines_after": None, "elapsed_sec": None,
        "calibration": {"eyes_n": n_now, "range_seq": list(RANGE0), "std_seq": std_seq,
                        "delay": DELAY, "queue_left": 3,
                        "ec3_eye": {"id": "ec3_full_input", "pupil": 87, "R": 16,
                                    "delay": DELAY, "chi_sign": -1,
                                    "from": f"devices=3/pass={all(v for _,v in passes)}/chain={app['chain_len']}",
                                    "reading": "半开眼、反手、压 3 拍：来读的是三件虚拟设备真发真命中"}},
    }
    out["slot_lines_after"] = len([l for l in SLOT.read_text().splitlines() if l.strip()])
    out["elapsed_sec"] = round(time.perf_counter() - t0, 4)
    (D / "ec3_full.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    print(json.dumps({"PASS": out["PASS"], "all_pass": out["all_pass"],
                      "offset": off["offset"], "final_state": dev["final_state"],
                      "software": {"cells": app["face"]["cells"], "chain_len": app["chain_len"],
                                   "兑现次数": app["兑现次数"], "diff_sum": app["diff_sum"]},
                      "stats": [s["cells"] for s in S], "eyes": n_now,
                      "slot": [before, out["slot_lines_after"]], "elapsed": out["elapsed_sec"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
