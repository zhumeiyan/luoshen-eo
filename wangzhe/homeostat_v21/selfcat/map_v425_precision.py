#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.25 落核精确化：把片段两支预判的落空与行数组成钉准。
append-only 不回改变形行；终核全链/原件/基线。"""
import json
from collections import Counter
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
rows = bodies("ledger.jsonl")
seg = rows[4826:]
kinds = Counter()
for b in seg:
    if b.get("task") == "契约": kinds["契约行"] += 1
    elif b.get("task") == 5 and str(b.get("case", "")).startswith("arena2_s425_"):
        kinds["竞技行"] += 1
    elif b.get("case") == "lock_zone_map": kinds["map 行"] += 1
    elif b.get("task") == "变形": kinds["变形行"] += 1
    elif b.get("task") == "变形补充(闭锁区细核)": kinds["细核行"] += 1
    else: kinds["其它"] += 1
print("[组成] 本轮新增", len(seg), "行 =", dict(kinds))

rec = {"task": "变形补充(预判落核精确化)",
       "by": "本机执行者(v4.25 链核)",
       "change": "钉准片段 docstring 两支预判的落空、行数组成口径；"
                 "append-only 不回改变形行/细核行",
       "finding": [
         "片段 (d) 预判『两档全闭 ⇒ 梯子天花板钉在 0.50，入册为墙』**未落**："
         "k1.0 臂 0.55/0.60 两档确为空（全 4 步离决），但 k1.2 臂同档开出 "
         "[1.0,1.975] 宽 0.975（40/41 格活）与 [1.1,1.925] 宽 0.825"
         "（34/41 格活）⇒ both_closed=False、天花板判定不成立。"
         "天花板是机器变体相对的，不硬钉 0.50、不入册为墙",
         "片段 docstring 引导句『v4.15 已证粗格右岸是分辨率伪岸』在本区**不可外推**："
         "粗图噪声种群(v4.9 适配类)在同一 41 格细谱 × 3 seed 下 0.55/0.60 "
         "仍 123/123 实例全 4 步离决、0 个 400 ⇒ 闭锁区不是分辨率伪岸；"
         "v4.15 伪岸结论只适用于 0.45~0.48 右岸。开窗归因于 "
         "k_trig=1.2 触发阈值旋钮（机器变体），不是细格分辨率、不是噪声种群",
         "片段 (b) 设问『k1.2 在闭锁区还留不留高 g 窄窗』的答案比设问更强："
         "留下的不是窄窗而是几乎全谱宽窗，触发解耦在闭锁区不彻底——"
         "是彻底到把闭锁区整体打开",
         f"行数组成口径：主跑独立复算时点 1971 行 = 契约 1 + 竞技 1968 + map 2；"
         f"细核 R1 时点 1972 = 再加变形 1；终核(本行入册前) {len(seg)} 行 = "
         f"{dict(kinds)}。主跑 rc=0、细核首跑 rc=1(KeyError 已留档并修)、"
         "细核复跑 rc=0，本行是落核精确化不是失败修复",
         "append-only：不回改主跑打印/变形行/细核行；"
         "链上 line2200 错误仍唯一且永久保留",
       ],
       "prejudice_branches": {"d_ceiling_050": "落空（非全闭）",
         "v415_pseudo_shore_extrapolation": "落空（闭锁区非伪岸）",
         "b_narrow_window": "落空（开的是宽窗）"},
       "composition": dict(kinds), "segment_lines": len(seg),
       "snapshots": {"main_independent_recheck": {"lines": 6797, "from_4826": 1971,
         "breakdown": {"契约": 1, "arena2_s425": 1968, "lock_zone_map": 2}},
         "detail_R1": {"lines": 6798, "from_4826": 1972,
         "breakdown": {"契约": 1, "arena2_s425": 1968, "lock_zone_map": 2, "变形": 1}}},
       "data_untouched": True, "append_only": True,
       "scope": "仅追加本行；此前所有文件与链上旧行原样未改"}
sha = led.append(rec)
v = verify("ledger.jsonl")
print(f"\n[落核精确化行] sha={sha}")
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("错误仅2200行:", v["errors"] == ["line2200: sha mismatch"])
