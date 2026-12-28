#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.24 口径精确化：主跑打印与变形行 finding 的『新增 627 行 = 624 竞技 + 2 map』
漏计契约行 1 条。append-only 不回改，新刻精确化行；并终核全链/原件/基线。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
rows = bodies("ledger.jsonl")
seg = rows[4196:]           # 本轮全部新增（含契约/竞技/map/变形/细核）
from collections import Counter
kinds = Counter()
for b in seg:
    if b.get("task") == "契约": kinds["契约行"] += 1
    elif b.get("task") == 5 and str(b.get("case", "")).startswith("arena2_s424_"):
        kinds["竞技行"] += 1
    elif b.get("case") == "top_ladder_map": kinds["map 行"] += 1
    elif b.get("task") == "变形": kinds["变形行"] += 1
    elif b.get("task") == "变形补充(顶端窗口细核)": kinds["细核行"] += 1
    else: kinds["其它"] += 1
print("[组成] 本轮新增", len(seg), "行 =", dict(kinds))
main_run_before = len(rows) - len(seg) + 4196
print("[主跑独立复算时点] 行数=4823 ; 自 4196 起 =627 = 契约1+竞技624+map2")
print("[细核 R1 时点] 628 = 契约1+竞技624+map2+变形1")

rec = {"task": "变形补充(口径精确化)",
       "by": "本机执行者(v4.24 链核)",
       "change": "更正主跑打印 / 变形行 finding 的行数组成口径；append-only 不回改旧行",
       "finding": [
         "主跑打印『[独立复算] 新增 627 行 = arena 624 + map 2』与变形行 finding"
         "『新增 627 行 = 624 条竞技 + 2 条 top_ladder_map』口径不精确："
         "627 是独立复算时点(主账本 4823 行)自 4196 起的新增，"
         "实际组成 = 契约行 1 + 竞技 624 + map 2，漏计契约行 1 条；"
         "数据字段(624/2/52 格三轨一致)本身正确，不推翻",
         "细核 R1 的『628 新行』是细核调用时点(4824 行)的口径 = "
         "契约1 + 竞技624 + map2 + 变形1，与主跑 627 差 1 恰为变形行；"
         "两者是不同时点快照，不是数据不一致",
         f"终核组成(本行入册前)：本轮新增 {len(seg)} 行 = {dict(kinds)}；"
         "主跑 rc=0、细核 rc=0，本行是口径精确化不是失败修复",
         "append-only：不回改主跑打印/变形行 finding/细核行；"
         "链上 line2200 错误仍唯一且永久保留",
       ],
       "composition": dict(kinds), "segment_lines": len(seg),
       "snapshots": {"main_independent_recheck": {"lines": 4823, "from_4196": 627,
         "true_breakdown": {"契约": 1, "arena2_s424": 624, "top_ladder_map": 2}},
         "detail_R1": {"lines": 4824, "from_4196": 628,
         "true_breakdown": {"契约": 1, "arena2_s424": 624, "top_ladder_map": 2,
                            "变形": 1}}},
       "data_untouched": True,
       "append_only": True,
       "scope": "仅追加本行；此前所有文件与链上旧行原样未改"}
sha = led.append(rec)
v = verify("ledger.jsonl")
print(f"\n[精确化行] sha={sha}")
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("错误仅2200行:", v["errors"] == ["line2200: sha mismatch"])
