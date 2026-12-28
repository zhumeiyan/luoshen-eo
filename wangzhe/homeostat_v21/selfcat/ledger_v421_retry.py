#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.21 续跑：契约行已入册，首跑在 results['log_lines'] 处 OSError [Errno 5]
（读仍被两个 'a' 句柄持有的日志时瞬时 I/O 错），片段未 append writer_selftest 行。
本脚本只在**新进程**里重跑片段本身（函数体一字未动、同参）；片段自检清场只对其
scratch/log 生效，不改主账本契约行/旧行；traceback 由 tee -a 留在 ledger_v421_run.log。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify
from ledger_v421_接单件 import ledger_v421, SCRATCH, LOGPATH

led = Ledger("ledger.jsonl")
print(f"[续跑] 起始行数={led.lines} verify={json.dumps(verify(led.path), ensure_ascii=False)}")
before = led.lines
ok = ledger_v421(led, scratch=SCRATCH, logpath=LOGPATH)
print(f"[续跑] 片段返回={ok} ; 新增 {led.lines-before} 行")
lines = [l for l in Path(led.path).read_text(encoding="utf-8").splitlines() if l.strip()]
for l in lines[-2:]:
    print(l.strip()[:600])
print("FINAL VERIFY:", json.dumps(verify(led.path), ensure_ascii=False))
