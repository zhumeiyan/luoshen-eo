#!/usr/bin/env python3
"""EC-1 约束柜固件 —— 装在「根据现有沙盒/云端配置设计的电脑」上的启动程序。

零依赖、固定 seed、可复现、可复算。别侧：
    python3 machine/firmware_selfcat.py --verify   # 只跑核 + 四项自检（跨机器指纹一致）
    python3 machine/firmware_selfcat.py --post     # 只读上电自检（机器相关，不进指纹）
    python3 machine/firmware_selfcat.py            # 两者都出

设计决策（经得起考验的关键）：
  指纹只取递推链与读数，不取 boot_id / uptime / 路径 / 进程号 / 时延。
  POST 读数是「柜面盖的不可预填的章」，单独输出，绝不混进指纹 ⇒ 别侧可独立复算。

硬件因果：CPU 算 Δ、内存攒 Σ、外写把 ⊗ 落盘、哈希链作身份；
  欠 3 拍队列 = 延迟兑现；R=1024 识别面 = 内存 1024 格；
  chi 第 4 项 −1 = 反手位点；瞳孔 12 拍窗口 = 关窗重组缝。

不喊证明、不认领攻克、不认领生命、不认领终态兑出。
"""
import glob
import hashlib
import json
import math
import os
import platform
import resource
import shutil
import sys
import time

P = 2**31 - 1
CHI = [1, 1, 1, -1, 1, 1, 1, 1, 1]
R = 1024
DELAY = 3
PUPIL = [256, 256, 256, 207, 256, 87, 256, 0, 0, 0, 0, 0]
SEED = "EC1_firmware_v1|固定seed|不预填方向"
N = 100


def h(tag):
    return int.from_bytes(hashlib.sha256(f"{SEED}|{tag}".encode()).digest()[:8],
                          "little") % P


def face(bins):
    g = [0] * R
    for b in bins:
        g[int(b) % R] += 1
    tot = sum(g) or 1
    return {"cells": sum(1 for x in g if x > 0),
            "entropy": round(-sum((c / tot) * math.log2(c / tot)
                                  for c in g if c > 0), 4)}


def run(chi=None, inject=None, n=N):
    """固定 seed 的 100 拍自指约束核；inject={t:delta} 用于错误注入。"""
    chi = list(CHI if chi is None else chi)
    a = [h(f"init{i}") % P for i in range(3)]
    rows, chain = [], [hashlib.sha256(SEED.encode()).hexdigest()]
    prev_bin = h("prev0") % R
    for t in range(n):
        v = (int(chi[t % 9]) * a[-1] + a[-min(DELAY, len(a))] + h(f"t{t}")) % P
        if inject and t in inject:
            v = (v + inject[t]) % P
        a.append(v)
        b = v % R
        delta = (b - prev_bin) % P          # 精卫 Δ，CPU 算
        sigma = (b + prev_bin) % P          # 精卫 Σ，内存攒
        link = hashlib.sha256(
            f"{chain[-1]}|{delta}|{sigma}|{v}|{t}".encode()).hexdigest()
        chain.append(link)                  # ⊗ 落链，外写
        rows.append({"t": t, "bin": b,
                     "morph": hashlib.sha256(f"{SEED}|{v}|{t}".encode()).hexdigest()[:8],
                     "pupil": PUPIL[t % len(PUPIL)], "queue_left": DELAY,
                     "chi": int(chi[t % 9]), "reads_self_prev": True,
                     "chain_head": link[:12]})
        prev_bin = b
    f = face([r["bin"] for r in rows])
    return {
        "rows": rows, "chain": chain, "face": f,
        "distinct_morphs": len({r["morph"] for r in rows}),
        "diff_sum": sum(abs(rows[i]["bin"] - rows[i - 1]["bin"])
                        for i in range(1, len(rows))),
        "chain_len": len(chain) - 1, "chain_tip": chain[-1],
        "pupil_closed_at": next((r["t"] for r in rows if r["pupil"] == 0), None),
        "queue_left": DELAY,
        "params": {"p": P, "chi": chi, "R": R, "delay": DELAY,
                   "pupil_seq": PUPIL, "n": n, "seed": SEED},
    }


def digest(d):
    """可比对的复算指纹：只取读数与链尖，不取机器状态/时间/路径。"""
    core = {"face": d["face"], "distinct_morphs": d["distinct_morphs"],
            "diff_sum": d["diff_sum"], "chain_len": d["chain_len"],
            "chain_tip": d["chain_tip"], "pupil_closed_at": d["pupil_closed_at"],
            "queue_left": d["queue_left"], "params": d["params"]}
    return hashlib.sha256(json.dumps(core, sort_keys=True,
                                    ensure_ascii=False).encode()).hexdigest()


def selfcheck():
    d1, d2 = run(), run()
    bad = run(inject={7: 1})
    bad_chi = run(chi=[1, 1, 1, 1, 1, 1, 1, 1, 1])
    return {
        "fingerprint": digest(d1),
        "same_process_reproducible": digest(d1) == digest(d2),
        "error_injection_detected": (bad["chain_tip"] != d1["chain_tip"]
                                     and bad_chi["chain_tip"] != d1["chain_tip"]),
        "inject_tip_changed": bad["chain_tip"] != d1["chain_tip"],
        "chi_flip_tip_changed": bad_chi["chain_tip"] != d1["chain_tip"],
        "reading": {
            "cells": d1["face"]["cells"], "entropy": d1["face"]["entropy"],
            "distinct_morphs": d1["distinct_morphs"], "diff_sum": d1["diff_sum"],
            "chain_len": d1["chain_len"], "pupil_closed_at": d1["pupil_closed_at"],
            "queue_left": d1["queue_left"], "chain_tip": d1["chain_tip"][:16],
        },
        "verdict_claimed": False, "proof_claimed": False,
        "life_claimed": False, "terminal_rendered": False,
    }


def post():
    """上电自检：只读柜面；机器相关，明确不进指纹。"""
    m = dict(l.split(":", 1) for l in open("/proc/meminfo") if ":" in l)
    cg = {}
    for p in ("/sys/fs/cgroup/memory.max",
              "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        if os.path.exists(p):
            cg[p] = open(p).read().strip()
    boot = None
    if os.path.exists("/proc/sys/kernel/random/boot_id"):
        boot = open("/proc/sys/kernel/random/boot_id").read().strip()
    t0 = time.perf_counter()
    sum(i * i for i in range(100000))
    t1 = time.perf_counter()
    tmp = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".post.tmp")
    s = time.perf_counter()
    with open(tmp, "w") as f:
        f.write("x" * 4096)
    os.replace(tmp, tmp + ".bak")
    os.remove(tmp + ".bak")
    s2 = time.perf_counter()
    u = shutil.disk_usage(os.path.dirname(os.path.abspath(__file__)))
    return {
        "cpu_count": os.cpu_count(),
        "mem_total_kb": int(m["MemTotal"].split()[0]),
        "mem_avail_kb": int(m["MemAvailable"].split()[0]),
        "cgroup": cg,
        "disk_total_gb": round(u.total / 1e9, 1),
        "disk_free_gb": round(u.free / 1e9, 1),
        "boot_id": boot,
        "uptime_s": float(open("/proc/uptime").read().split()[0]),
        "loadavg": list(os.getloadavg()),
        "thermal_zones": len(glob.glob("/sys/class/thermal/thermal_zone*/temp")),
        "nvidia_smi": shutil.which("nvidia-smi"),
        "rlimit_as": resource.getrlimit(resource.RLIMIT_AS),
        "rlimit_nofile": resource.getrlimit(resource.RLIMIT_NOFILE),
        "platform": platform.platform(), "python": sys.version.split()[0],
        "compute_ms": round((t1 - t0) * 1000, 3),
        "file_roundtrip_ms": round((s2 - s) * 1000, 3),
        "io_compute_ratio": round((s2 - s) / (t1 - t0), 2),
        "note": "POST 是柜面盖的章，不进指纹；boot_id 每拍自换，不作持久身份",
    }


if __name__ == "__main__":
    if "--verify" in sys.argv:
        print(json.dumps(selfcheck(), ensure_ascii=False, sort_keys=True))
    elif "--post" in sys.argv:
        print(json.dumps(post(), ensure_ascii=False, sort_keys=True))
    else:
        print(json.dumps({"selfcheck": selfcheck(), "post": post()},
                         ensure_ascii=False, sort_keys=True))
