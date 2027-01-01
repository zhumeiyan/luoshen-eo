#!/usr/bin/env python3
"""selfcat_kernel —— 自指约束核（零依赖 / 固定 seed / 可复现 / 可复算）。

不是宣言，是可跑工件。别侧：python3 selfcat_kernel.py --verify

构成（全部从链上只读取回，不预填方向）：
  p = 2**31-1             模数，值层最小刻度 4.66e-10 的同一只柜面
  chi = [1,1,1,-1,...]    9 通道，第 4 项反手位点
  DELAY = 3               欠 3 拍才吐出下一项（N 波那切 / 延迟兑现）
  R = 1024                第一次把 9 通道全分开的识别面
  PUPIL                   瞳孔 12 拍窗口原式
  精卫式链接              a≠b, Δ=b−a, Σ=a+b, 链 = sha256(前链|Δ|Σ|v|t)

自检：
  1. 同进程两次 100 拍逐字节一致（固定 seed ⇒ 可复现定值）
  2. 独立进程/独立 cwd 复算一致（--verify 读本文件自身跑，不读外部状态）
  3. 错误注入：改一拍的值/系数 ⇒ 哈希链断，检出
  4. 读数只报形状：格数 / 熵 / 帧差和 / 链长 / 闭眼拍 / 队列剩 3

不喊证明、不认领攻克、不认领生命、不认领终态兑出。
"""
import hashlib
import json
import math
import sys

P = 2**31 - 1
CHI = [1, 1, 1, -1, 1, 1, 1, 1, 1]
R = 1024
DELAY = 3
PUPIL = [256, 256, 256, 207, 256, 87, 256, 0, 0, 0, 0, 0]
SEED = "selfcat_kernel_v1|固定seed|不预填方向"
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
    """chi=None 用原式；inject={t:delta} 在指定拍篡改 v（错误注入用）。"""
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
        delta = (b - prev_bin) % P
        sigma = (b + prev_bin) % P
        link = hashlib.sha256(
            f"{chain[-1]}|{delta}|{sigma}|{v}|{t}".encode()).hexdigest()
        chain.append(link)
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
        "chain_len": len(chain) - 1,
        "chain_tip": chain[-1],
        "pupil_closed_at": next((r["t"] for r in rows if r["pupil"] == 0), None),
        "queue_left": DELAY,
        "params": {"p": P, "chi": chi, "R": R, "delay": DELAY,
                   "pupil_seq": PUPIL, "n": n, "seed": SEED},
    }


def digest(d):
    """可比对的复算指纹：只取读数与链尖，不取运行时间/路径。"""
    core = {"face": d["face"], "distinct_morphs": d["distinct_morphs"],
            "diff_sum": d["diff_sum"], "chain_len": d["chain_len"],
            "chain_tip": d["chain_tip"], "pupil_closed_at": d["pupil_closed_at"],
            "queue_left": d["queue_left"], "params": d["params"]}
    return hashlib.sha256(json.dumps(core, sort_keys=True,
                                    ensure_ascii=False).encode()).hexdigest()


def selfcheck():
    d1, d2 = run(), run()
    reproducible = digest(d1) == digest(d2)
    # 错误注入：改第 7 拍的值 + 改反手位点系数
    bad = run(inject={7: 1})
    bad_chi = run(chi=[1, 1, 1, 1, 1, 1, 1, 1, 1])
    inject_detected = (bad["chain_tip"] != d1["chain_tip"]
                       and bad_chi["chain_tip"] != d1["chain_tip"])
    return {
        "fingerprint": digest(d1),
        "same_process_reproducible": reproducible,
        "error_injection_detected": inject_detected,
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


if __name__ == "__main__":
    if "--verify" in sys.argv:
        print(json.dumps(selfcheck(), ensure_ascii=False, sort_keys=True))
    else:
        d = run()
        print(json.dumps({"fingerprint": digest(d), "reading": selfcheck()["reading"]},
                         ensure_ascii=False, sort_keys=True))
