#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.48 常设条款：类级替换启动 + 判别探针 + 不变性探针。
独立进程、独立 probe 文件，不写主链；判别用『坏行必拒』：
拒写=硬化路径，写入成功=仍旧路。跑完还原类属性。"""
import json, os
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify
import shapecut_v448_接单件 as M

PROBE = "/data/workspace/homeostat_v21/selfcat/v448_discriminator_probe.jsonl"
MAIN = "ledger.jsonl"

def find_nonstr(obj, path=""):
    bad = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str): bad.append(f"{path}.{k!r}")
            bad += find_nonstr(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj): bad += find_nonstr(v, f"{path}[{i}]")
    return bad

ORIG = Ledger.append

def hardened_append(self, body):
    """类级替换：写时验键（R1 升级同源），坏行 ValueError 拒写。"""
    bad = find_nonstr(body)
    if bad:
        raise ValueError(f"R1 拒写：非字符串键 {bad}")
    return ORIG(self, body)

def main():
    print("[判别探针] 主账本(探针前):", verify(MAIN)["lines"],
          "链错:", verify(MAIN)["errors"], flush=True)
    if os.path.exists(PROBE): os.remove(PROBE)
    Ledger.append = hardened_append
    try:
        probe = Ledger(PROBE)
        probe.append({"task": 448, "case": "discriminator_good", "n": 0})
        refused = False; msg = None
        try:
            probe.append({"task": 448, "case": "discriminator_bad", 7: "int-key"})
        except ValueError as e:
            refused = True; msg = str(e)
        lines = [json.loads(l) for l in Path(PROBE).read_text(encoding="utf-8").splitlines()
                 if l.strip()]
        print(f"[判别] 好行写入={len(lines)} 坏行拒写={refused} msg={msg}", flush=True)
        # 不变性探针：9 实点表不随 dad/cap 变（纯读数件，回读已入册结论）
        inv = M.probe_invariance(M.MED)
        print(f"[不变性探针] {inv}", flush=True)
        print("DISCRIMINATOR", "PASS" if refused and len(lines) == 1 else "FAIL",
              flush=True)
    finally:
        Ledger.append = ORIG
        print("[判别探针] Ledger.append 类属性已还原=", Ledger.append == ORIG, flush=True)
        if os.path.exists(PROBE): os.remove(PROBE)
    print("[判别探针] 主账本(探针后):", verify(MAIN)["lines"],
          "链错:", verify(MAIN)["errors"], flush=True)

if __name__ == "__main__":
    main()
