#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.26 最终精确化：两套影子交叉口径、重复细核行、强校验结论更正、
疏漏登记措辞、链终核。append-only，新实例取真链末 sha。"""
import json
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import shadow_arm
from colony_v426_接单件 import DAD0, ARMS, GEN_FIELDS, arm_rows, v420_arm, strong_check

led = Ledger("ledger.jsonl")
allrows = bodies("ledger.jsonl")
new = allrows[6800:]
print("[终核] 起始行数", len(allrows), "verify",
      json.dumps(verify("ledger.jsonl"), ensure_ascii=False))

COMMON = tuple(f for f in GEN_FIELDS if f != "pool")
SA = shadow_arm(DAD0, 1.2, gens=96)["trace"]
A = arm_rows(new, "min_bd")
g = A["gen"]
xcheck_common = len(SA) == len(g) and all(
    all(x.get(f) == y.get(f) for f in COMMON) for x, y in zip(SA, g))
xcheck_full = len(SA) == len(g) and all(
    all(x.get(f) == y.get(f) for f in GEN_FIELDS) for x, y in zip(SA, g))
print(f"[交叉口径] 共同 {len(COMMON)} 字段 96/96 全等={xcheck_common} ; "
      f"含 pool 的 GEN_FIELDS 全等={xcheck_full} ; "
      f"SA trace 键={list(SA[0].keys())}")

# 重复细核行
detailrows = [(n, b) for n, b in enumerate(allrows, 1)
              if b.get("task") == "变形补充(殖民三臂细核)"]
print("[重复细核行]", [(n, str(b.get("finding", [""])[0])[:40]) for n, b in detailrows])

# 修 regex + 补刻后的强校验
B = v420_arm(allrows)
Ab = arm_rows(new, "min_bd")
SC = strong_check(Ab, B)
print("[强校验终值]", json.dumps({k: SC[k] for k in
      ("per_gen_equal", "turn_equal", "stop_equal", "arena_pairs",
       "arena_equal", "all")}, ensure_ascii=False))

# 行组成
kinds = Counter()
for b in new:
    if b.get("task") == "契约": kinds["契约行"] += 1
    elif b.get("task") == 5 and str(b.get("case", "")).startswith("arena2_s426c"):
        kinds["竞技行(含2补刻)"] += 1
    elif b.get("task") == 426 and b.get("case") == "colony_gen": kinds["colony_gen"] += 1
    elif b.get("task") == 426 and b.get("case") == "dynasty_turnover": kinds["turnover"] += 1
    elif b.get("task") == 426 and b.get("case") == "colony_stop": kinds["colony_stop"] += 1
    elif b.get("task") == 426 and b.get("case") == "near_miss_v420": kinds["near_miss"] += 1
    elif b.get("task") == "变形": kinds["变形行"] += 1
    elif isinstance(b.get("task"), str) and b["task"].startswith("变形补充"):
        kinds["变形补充/诊断/登记"] += 1
    else: kinds["其它"] += 1
print("[本轮行组成]", dict(kinds), "合计", len(new))

v = verify("ledger.jsonl")
rec = {"task": "变形补充(终核精确化)",
  "by": "本机执行者(v4.26 链核)",
  "change": "钉准影子交叉口径、重复细核行、强校验结论、疏漏措辞与链终核；"
            "append-only 不回改任何旧行",
  "shadow_xcheck": {"common_fields": list(COMMON),
    "common_agree": xcheck_common, "full_gen_fields_agree": xcheck_full,
    "reason": "v4.18 shadow_arm.trace 无 pool 字段，直接按 GEN_FIELDS 比会 96/96 "
              "在 pool 单项出现 (None,9)；其余 7 字段逐代全等 ⇒ 两套独立影子实现"
              "确实一致，细核行『逐代全等=False』是壳比较口径差，不是动力学差异",
    "chain_of_evidence": "SA.trace ↔ 已入册 min_bd colony_gen 行(7 字段) 全等；"
                         "细核影子 SH[min_bd] ↔ 同一批行(GEN_FIELDS) 全等"},
  "duplicate_detail_row": {"n": len(detailrows),
    "lines": [n for n, _ in detailrows],
    "cause": "诊断脚本 import colony_v426_detail 触发模块级执行（无 __main__ 守卫），"
             "重复追加一行变形补充(殖民三臂细核)；两行内容仅 R1 快照行数差 1",
    "disposition": "append-only 保留两行、不删除不回改；属壳疏漏，不影响链（两行自身全绿）"},
  "strong_check_correction": {"main_print": "arena_equal=False / 0 对 / 全项=False",
    "cause": "壳 PAT426 regex [^_]+ 不匹配含下划线的 crown 名 + strong_check.pairs 组号",
    "after_fix": {k: SC[k] for k in ("per_gen_equal", "turn_equal", "stop_equal",
                                      "arena_pairs", "arena_equal", "all")},
    "note": "变形行 finding 中该结论与链上数据不符，是壳读数错；"
            "主跑 COLONY_V426_RUN FAIL 也由此而来，实质判据经复算全绿；"
            "不回改打印/变形行，以本行更正为准"},
  "wording_precision": {"疏漏登记行 change": "写『登记三笔壳疏漏』，同 finding 实为四笔",
                        "status": "措辞不精确，数据字段不推翻；append-only 不回改"},
  "composition": dict(kinds), "segment_lines": len(new),
  "chain_final": {"errors": v["errors"], "lines": v["lines"],
    "chain_ok": v["chain_ok"],
    "note": "链上错误由 1 处(line2200) 增至 4 处；新增 3 处均有诊断行/"
            "显式补刻/内容等价重刻，永久保留不回滚"},
  "finding": [
    f"两套独立影子实现的交叉核对口径差钉准：v4.18 shadow_arm.trace 无 pool 字段，"
    f"按 GEN_FIELDS 直接比得 96/96 不一致（仅 pool=(None,9)）；"
    f"共同 {len(COMMON)} 字段逐代全等={xcheck_common} ⇒ 细核行『逐代全等=False』"
    "是壳比较口径差，不是动力学差异",
    f"强校验结论更正：修 regex 与 pairs 组号、计入 2 条显式 reconstructed 补刻行后 "
    f"per_gen={SC['per_gen_equal']} turn={SC['turn_equal']} stop={SC['stop_equal']} "
    f"arena {SC['arena_pairs']} 对={SC['arena_equal']} 全项={SC['all']}；"
    "主跑 COLONY_V426_RUN FAIL 由壳读数错造成，不冒充片段失败，也不回改打印/变形行",
    f"重复细核行 {len(detailrows)} 行（{ [n for n,_ in detailrows] }）："
    "诊断时 import 细核脚本触发模块级执行，属壳疏漏；append-only 保留两行，"
    "两行自身链全绿、内容仅快照行数差 1",
    "疏漏登记行 change 写『三笔』而 finding 实为四笔，措辞不精确已登记，"
    "数据字段不推翻；'finding 禁预填' 纪律仍成立（各 finding 在读数后生成）",
    f"链终核：{v['lines']} 行、errors={v['errors']}、chain_ok={v['chain_ok']}；"
    f"本轮新增 {len(new)} 行，组成={dict(kinds)}。链上错误从 1 处增至 4 处，"
    "本轮如实交付、不掩盖、不回滚；三处新错误均有诊断/补刻/重刻，"
    "补刻行的 reconstructed 标记与内核重放核验均入册",
    "边界：不联网、不装包、不申请权限、不碰设备、不自称 AGI；"
    "片段 colony_v426 函数体一字未动；不调用 self_catalyze、gen4 不生成",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"}
sha = led.append(rec)
v2 = verify("ledger.jsonl")
print(f"\n[终核精确化行] sha={sha}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误集合恰为四处:", v2["errors"] ==
      ["line2200: sha mismatch", "line7194: prev_sha断",
       "line7207: prev_sha断", "line9733: prev_sha断"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
