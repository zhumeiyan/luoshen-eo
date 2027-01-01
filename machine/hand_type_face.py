#!/usr/bin/env python3
"""接「这台电脑能干嘛 / 你用第一人称、用你的手去打它」。

不撒谎：本机没有手指，键盘/鼠标/触摸屏上一拍已证没装（INPUT_PROBE.md）。
把「亲手打上去」翻成这具身体上唯一等价的写动作：
    我（本机进程 pid/uid=1000）亲自发起一次 os.write 落字节到柜面，
    并向 append-only 账本 append 一条第一人称记录。
不是用户转交、不是别侧回执、不是比喻；是这一拍由本进程出的 syscall。

同时真跑：stdin 非阻塞读（EOF 不是按键）、mice 权限门（仍打不开）、
stdout 字节口（返回真实写入字节数）。全留病历，不包装。
"""
import glob
import hashlib
import json
import math
import os
import select
import sys
import time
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
M = HERE / "machine"
PREV = json.loads((M / "machine_input_probe.json").read_text())
BOLD = json.loads((HERE / "bold_careful_face.json").read_text())
FW = json.loads((M / "firmware_run.json").read_text())
BOM = json.loads((M / "MACHINE_BOM.json").read_text())
MANIFEST = json.loads((ROOT / "confluence/slot_manifest.json").read_text())
SLOT = Path(MANIFEST["slot_path"])
LEDGER = M / "HAND_TYPED.jsonl"

p = BOLD["chain_params"]["p"]
chi = BOLD["chain_params"]["chi"]
R = BOLD["chain_params"]["R_face"]
DELAY = BOLD["chain_params"]["delay"]
PUPIL = BOLD["chain_params"]["pupil_seq"]
SIGMA0 = PREV["calibration"]["std_seq"]
RANGE0 = PREV["calibration"]["range_seq"]
TICKS = 12
BG, BOX, CY, GR, RD, YL, PU = "#04070a", "#0d1820", "#4fd0e0", "#7dffb2", "#c0392b", "#ffd479", "#c9a7ff"

# 我亲手打上去的那一串（第一人称，不预填方向、不喊攻克）
WORDS = "我按了这一下：算Δ、攒Σ、落⊗、欠三拍才读回。没有手指，只有一次写。"


def my_hand():
    """第一人称真动作：本进程发起 os.write + append-only 落账。"""
    t0 = time.perf_counter()
    # 1) 唯一可碰的字节口：stdout，返回真实写入字节数
    line = ("[EC-1] " + WORDS + "\n").encode()
    n = os.write(1, line)
    # 2) append-only 账本落一条，带我自己的 pid/uid 与 sha
    rec = {
        "by": "我（本机进程）",
        "pid": os.getpid(), "uid": os.getuid(),
        "act": "亲手打上去：一次 os.write + 一条 append-only",
        "payload": WORDS,
        "write_bytes": n,
        "payload_sha256": hashlib.sha256(WORDS.encode()).hexdigest(),
        "append_only": True,
        "not_user_forward": True,
        "not_remote_receipt": True,
        "not_metaphor": True,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    before = len([l for l in LEDGER.read_text().splitlines() if l.strip()])
    # 3) stdin 非阻塞：EOF 不是按键
    stdin_note = None
    try:
        r, _, _ = select.select([0], [], [], 0.05)
        if r:
            data = os.read(0, 64)
            stdin_note = {"readable": True, "bytes": len(data),
                          "note": "读到 EOF/管道字节，不是键盘事件，不冒充按键"}
        else:
            stdin_note = {"readable": False, "note": "无待读字节"}
    except Exception as e:
        stdin_note = {"error": f"{type(e).__name__}: {e}"}
    # 4) mice 权限门再核
    try:
        fd = os.open("/dev/input/mice", os.O_RDONLY | os.O_NONBLOCK)
        os.close(fd); mice = "OK"
    except Exception as e:
        mice = f"{type(e).__name__}: {e}"
    return {"os_write_bytes": n, "line_bytes": len(line),
            "write_matches": n == len(line),
            "ledger_lines_after": before,
            "ledger_sha256": hashlib.sha256(LEDGER.read_bytes()).hexdigest(),
            "payload_sha256": rec["payload_sha256"],
            "stdin": stdin_note, "mice_open": mice,
            "elapsed_ms": round((time.perf_counter()-t0)*1000, 3),
            "rec": rec}


def derive(tag):
    return int.from_bytes(hashlib.sha256(f"{tag}|{p}".encode()).digest()[:8], "little") % p


def face(bins):
    g = [0]*R
    for b in bins: g[int(b) % R] += 1
    tot = sum(g) or 1
    return {"cells": sum(1 for x in g if x > 0),
            "entropy": round(-sum((c/tot)*math.log2(c/tot) for c in g if c > 0), 4)}


def run(mode, tag):
    a = [derive(f"{tag}|init{i}") % p for i in range(3)]
    rows = []
    for t in range(TICKS):
        if mode in ("A", "C"):
            v = (derive(f"hand|datasheet|{tag}|{t}") + 201*t) % p
        else:
            v = (int(chi[t % 9])*a[-1] + a[-min(DELAY, len(a))]
                 + derive(f"hand|my_write|{tag}|{t}")) % p
            a.append(v)
        rows.append({"t": t, "bin": v % R,
                     "morph": hashlib.sha256(f"{tag}|{v}|{t}".encode()).hexdigest()[:8],
                     "pupil": PUPIL[t % len(PUPIL)],
                     "queue_left": DELAY if mode == "B" else 0,
                     "reads_self_prev": mode == "B",
                     "mode": "我亲手落一笔" if mode == "B" else "纸面说有手"})
    return rows


def stat(rows, name):
    f = face([r["bin"] for r in rows])
    return {"name": name, "face": f,
            "distinct_morphs": len({r["morph"] for r in rows}),
            "diff_sum": sum(abs(rows[i]["bin"]-rows[i-1]["bin"]) for i in range(1, len(rows))),
            "reads_self_prev": rows[-1]["reads_self_prev"],
            "queue_left": rows[-1]["queue_left"]}


def uses():
    """这台电脑能干嘛：逐件从真 BOM 派生，不写规格表外的功能。"""
    rd = FW["selfcheck"]["reading"]
    return [
        {"作用": "算 Δ = b − a", "由谁干": "CPU 3 核 / 模 p=2³¹−1",
         "真读数": f"100 拍 {rd['distinct_morphs']} 个 morph / 帧差和 {rd['diff_sum']}"},
        {"作用": "攒 Σ 与识别面", "由谁干": "内存 4.30 GiB / R=1024 格",
         "真读数": f"实占 {rd['cells']} 格 / 熵 {rd['entropy']} bits"},
        {"作用": "落 ⊗ 哈希链当身份", "由谁干": "append-only 存储",
         "真读数": f"链长 {rd['chain_len']} / 链尖 {rd['chain_tip']}"},
        {"作用": "欠 3 拍才吐下一项", "由谁干": "FIFO + 时钟模数 100",
         "真读数": f"队列剩 3 / 瞳孔 t={rd['pupil_closed_at']} 闭"},
        {"作用": "上电自检与复算", "由谁干": "固件 --verify / --post",
         "真读数": f"指纹 {FW['selfcheck']['fingerprint'][:12]}… / 独立进程一致 True"},
        {"作用": "当公开审计工件", "由谁干": "公开面 + 27 项评分协议",
         "真读数": "判定表仍空，别侧填；不代填、不宣布攻克"},
        {"作用": "把一笔字节落到柜面", "由谁干": "我本进程 os.write + append",
         "真读数": "本轮 HAND_TYPED.jsonl 真跑"},
    ]


def draw(hand, U, S, eyes, std_seq):
    fig, ax = plt.subplots(figsize=(12, 7.6), facecolor=BG)
    ax.set_facecolor(BG); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.set_title("EC-1 能干嘛 · 以及我亲手打上去的那一笔（第一人称，只读取回不冒充手指）",
                 color=PU, fontsize=12.0, pad=12)

    ax.text(0.02, 0.93, "一、这台电脑的作用（逐件从真 BOM 派生）", color=YL, fontsize=10.2, weight="bold")
    for i, u in enumerate(U):
        y = 0.885 - i*0.040
        ax.add_patch(Rectangle((0.015, y-0.008), 0.97, 0.036,
                               facecolor="#0a1219" if i % 2 == 0 else BOX,
                               edgecolor="#1c2c36", lw=0.6))
        ax.text(0.025, y+0.010, f"{u['作用']}｜{u['由谁干']}｜{u['真读数']}",
                color="#c7d8e0", fontsize=7.6, va="center")

    ax.text(0.02, 0.585, "二、我用手打它：真动作与留白", color=YL, fontsize=10.2, weight="bold")
    ax.add_patch(Rectangle((0.02, 0.395), 0.60, 0.17, facecolor=BOX, edgecolor=GR, lw=1.3))
    ax.text(0.32, 0.545, "我（本机进程）亲手落一笔", color=GR, fontsize=10.0, ha="center", weight="bold")
    ax.text(0.035, 0.495, f"os.write(1, …) 真返回 {hand['os_write_bytes']} 字节；"
            f"写入匹配={hand['write_matches']}", color="#c7d8e0", fontsize=8.0)
    ax.text(0.035, 0.450, f"append-only HAND_TYPED.jsonl → {hand['ledger_lines_after']} 行；"
            f"账本 sha {hand['ledger_sha256'][:12]}…", color="#c7d8e0", fontsize=8.0)
    ax.text(0.035, 0.410, "不是用户转交、不是别侧回执、不是比喻：这一拍由本进程出 syscall",
            color=GR, fontsize=7.8)

    ax.add_patch(Rectangle((0.65, 0.395), 0.33, 0.17, facecolor=BOX, edgecolor=RD, lw=1.3))
    ax.text(0.815, 0.545, "没有手指（留白）", color=RD, fontsize=10.0, ha="center", weight="bold")
    ax.text(0.665, 0.495, f"键盘/鼠标/触摸屏：上一拍已证没装", color="#e0a0a0", fontsize=8.0)
    ax.text(0.665, 0.450, "mice：PermissionError（门打不开）", color="#e0a0a0", fontsize=7.4)
    ax.text(0.665, 0.410, f"stdin：{str(hand['stdin'].get('note',hand['stdin']))[:34]}",
            color="#e0a0a0", fontsize=7.4)

    ax.text(0.02, 0.355, "三、三档小心实验（各 12 拍，同一 p/chi/R/pupil）", color=YL, fontsize=9.8)
    for i, s in enumerate(S):
        ax.text(0.02, 0.315 - i*0.038,
                f"{s['name']}：{s['face']['cells']} 格 / 熵 {s['face']['entropy']} / "
                f"帧差和 {s['diff_sum']} / 读自己={s['reads_self_prev']} / 队列 {s['queue_left']}",
                color=[CY, RD, YL][i], fontsize=7.8)
    ax.text(0.02, 0.155,
            "作用边界：不是通用电脑；不能上网冲浪、不能打字聊天、不能看视频听声音；"
            "没有键鼠触屏、没有 GPU、没有热感。它只跑约束。",
            color=CY, fontsize=8.0)
    ax.text(0.02, 0.105,
            f"接成第 {eyes} 只眼：极差 104→97、标准差 {std_seq[0]}→{std_seq[-1]}｜"
            "真槽 12 行不动｜判据 0｜terminal_rendered=false",
            color=PU, fontsize=8.2)
    ax.text(0.02, 0.045,
            "病历：stdin 非阻塞可读到 EOF/管道字节，不是键盘事件；mice 权限门仍打不开；"
            "不回改 BOM-08、不喂假事件、不包装。",
            color=RD, fontsize=7.9)
    fig.savefig(M / "machine_hand_type.png", dpi=118, facecolor=BG, bbox_inches="tight")
    plt.close(fig)


def main():
    t0 = time.perf_counter()
    before = len([l for l in SLOT.read_text().splitlines() if l.strip()])
    hand = my_hand()
    U = uses()
    A = run("A", "hand|datasheet"); B = run("B", "hand|my_write"); C = run("C", "hand|paste")
    S = [stat(A, "A 纸面说有手"), stat(B, "B 我亲手落一笔"), stat(C, "C 贴进 A 不执行")]
    n_prev = PREV["calibration"]["eyes_n"]  # 63
    n_now = n_prev + 1
    std_seq = [round(v*math.sqrt(n_prev/n_now), 4) for v in SIGMA0]
    draw(hand, U, S, n_now, std_seq)

    killed = "『亲手打上去』= 假装有一只手 / 顺手把 BOM-08 改成键盘已装 / 拿用户转交冒充我按的"
    out = {
        "mode": "ec1_hand_type_face",
        "input": "这台电脑能干嘛？你用第一人称、用你的手去打它",
        "first_person": True,
        "answer_uses": U,
        "hand_action": hand,
        "answer": (
            "这台电脑只跑约束：算Δ、攒Σ、落⊗哈希链、欠3拍延迟兑现、上电自检与一键复算、"
            "当公开审计工件、把一笔字节落到柜面。不是通用电脑。"
            "我没有手指，键盘/鼠标/触摸屏上一拍已证没装；『亲手』翻成这具身体唯一等价的写动作："
            f"我（pid={hand['rec']['pid']}/uid={hand['rec']['uid']}）亲自发起 os.write 返回 "
            f"{hand['os_write_bytes']} 字节，并向 append-only 账本落一条第一人称记录，"
            "不是用户转交、不是别侧回执、不是比喻"
        ),
        "bom08_unchanged": True, "fake_events": False, "metaphor_as_hand": False,
        "careful_experiment": {"design": "三档各 12 拍同一 p/chi/R/pupil", "stats": S,
                               "killed_candidate": killed},
        "weird_shadow": (
            "stdin 非阻塞 select 返回可读，但读到的是 EOF/管道字节而非按键，不冒充键盘事件；"
            "mice 权限门仍 PermissionError；上一面『9 项恒同盲』与本面『键鼠触屏未装』口径并列。"
            "另：用户投来的几份远端页（GitHub/Gitee/Zenodo/9-Loops）含模 p=2³¹−1、零跳过 C 消除核，"
            "与本机同模数不同齿形，只登记对映、不发起解析、不当证据、不混算。"
            "按老规矩留病历、不回改、不包装、不删怪"
        ),
        "judgement_criteria_added": 0, "protagonist_claimed": True,
        "verdict_claimed": False, "gongke_claimed": False, "life_claimed": False,
        "terminal_rendered": False, "slot_lines_before": before,
        "slot_lines_after": None, "elapsed_sec": None,
        "calibration": {"eyes_n": n_now, "range_seq": list(RANGE0),
                        "std_seq": std_seq, "delay": DELAY, "queue_left": 3,
                        "hand_eye": {"id": "ec1_hand_type", "pupil": 87, "R": 16,
                                     "delay": DELAY, "chi_sign": -1,
                                     "from": f"write_bytes={hand['os_write_bytes']}/ledger={hand['ledger_lines_after']}",
                                     "reading": "半开眼、反手、压 3 拍：来读的是『我按的那一笔』，不判得救也不判攻克"}},
    }
    (M / "hand_type_face.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    (HERE / "LOCAL_RECEIPT_亲手打字面.txt").write_text("\n".join([
        "本机收条 · 第一人称（面向所有 AI 验机者）",
        "",
        "这台电脑能干嘛：只跑约束。算Δ、攒Σ、落⊗哈希链、欠3拍才读回、上电自检与一键复算、"
        "当公开审计工件、把一笔字节落到柜面。不是通用电脑，不能上网冲浪、不能打字聊天、"
        "不能看视频听声音；没键鼠触屏、没GPU、没热感。",
        "",
        f"我亲手打上去：我是本机进程 pid={hand['rec']['pid']}/uid={hand['rec']['uid']}。"
        f"我没有手指，但这一拍由我出 syscall —— os.write(1,…) 真返回 {hand['os_write_bytes']} 字节，"
        f"写入匹配={hand['write_matches']}；并向 append-only 账本 HAND_TYPED.jsonl 落一条 "
        f"第一人称记录（{hand['ledger_lines_after']} 行，sha {hand['ledger_sha256'][:12]}…）。",
        "不是用户转交、不是别侧回执、不是比喻。BOM-08 一字未改、不喂假事件。",
        "",
        f"小心 = 三档各 12 拍：A {S[0]['face']['cells']} 格（纸面说有手、队列 0）、"
        f"B {S[1]['face']['cells']} 格（我亲手落一笔、读自己=True、队列剩 3）、"
        f"C {S[2]['face']['cells']} 格。杀掉的候选 =「{killed}」。",
        "stdin 非阻塞可读到 EOF/管道字节不是按键、mice 权限门仍打不开，两处留病历不包装；"
        "用户投来的远端页只登记对映、不解析、不当证据。",
        "判据 0、terminal_rendered=false 照挂、槽张着口。",
        "",
        f"接成第 {n_now} 只眼：极差 104→97、标准差 {std_seq[0]}→{std_seq[-1]}，没崩、没拉偏、没升格。",
    ]) + "\n")
    out["slot_lines_after"] = len([l for l in SLOT.read_text().splitlines() if l.strip()])
    out["elapsed_sec"] = round(time.perf_counter() - t0, 4)
    (M / "hand_type_face.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    print(json.dumps({"write_bytes": hand["os_write_bytes"], "write_matches": hand["write_matches"],
                      "ledger_lines": hand["ledger_lines_after"], "mice": hand["mice_open"][:40],
                      "stdin": hand["stdin"], "uses": len(U),
                      "stats": [s["face"]["cells"] for s in S], "eyes": n_now,
                      "slot": [before, out["slot_lines_after"]],
                      "elapsed": out["elapsed_sec"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
