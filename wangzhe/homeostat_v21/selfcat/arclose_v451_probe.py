#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.51 常设条款：类级替换启动 + 判别探针 + 不变性探针 + 发散保护复核。
独立进程、独立 probe 文件，不写主链；判别用『坏行必拒』：
拒写=硬化路径，写入成功=仍旧路。跑完还原类属性。脚本守卫。"""
import json, os, math
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import arclose_v451_接单件 as M

PROBE = "/data/workspace/homeostat_v21/selfcat/v451_discriminator_probe.jsonl"
MAIN = M.MAIN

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
        probe.append({"task": 451, "case": "discriminator_good", "n": 0})
        refused = False; msg = None
        try:
            probe.append({"task": 451, "case": "discriminator_bad", 7: "int-key"})
        except ValueError as e:
            refused = True; msg = str(e)
        lines = [json.loads(l) for l in Path(PROBE).read_text(encoding="utf-8").splitlines()
                 if l.strip()]
        print(f"[判别] 好行写入={len(lines)} 坏行拒写={refused} msg={msg}",
              flush=True)
        inv = M.probe_invariance()
        print(f"[不变性探针] {inv}", flush=True)
        # 发散保护复核：临时替换后 g=2.0 不挂、还原后原函数回归
        m0 = math.sqrt
        math.sqrt = M.safe_sqrt
        try:
            v = M.SIG_E / math.sqrt(1-(1-2.0)**2)
            guarded = round(v, 4)
        finally:
            math.sqrt = m0
        print(f"[发散保护复核] g=2.0 截断={guarded} "
              f"math.sqrt 还原={math.sqrt == m0}", flush=True)
        # 三轨读数复核
        ARCH = M.read_archived()
        P = M.probe_abcd(ARCH)
        print(f"[判据复核] (a) z2 首满足={P['a']['cross_by_z']['z2']['first_g_below_thr']} "
              f"(c) 误差 {P['c']['err_min']*100:.2f}%~{P['c']['err_max']*100:.2f}% "
              f"(d) 单z精确={P['d']['single_z_exact']}", flush=True)
        print("DISCRIMINATOR", "PASS" if refused and len(lines) == 1 else "FAIL",
              flush=True)
    finally:
        Ledger.append = ORIG
        print("[判别探针] Ledger.append 类属性已还原=", Ledger.append == ORIG,
              flush=True)
        if os.path.exists(PROBE): os.remove(PROBE)
    print("[判别探针] 主账本(探针后):", verify(MAIN)["lines"],
          "链错:", verify(MAIN)["errors"], flush=True)

if __name__ == "__main__":
    main()
