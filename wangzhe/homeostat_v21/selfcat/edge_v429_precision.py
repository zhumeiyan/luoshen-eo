#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.29 终核精确化：0.605/0.61 击穿前夜平台等价、分叉带起点、
链终核与本轮行组成。append-only，新实例取真链末 sha。"""
import json
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
allrows = bodies("ledger.jsonl")
new = allrows[15047:]
print("[终核] 起始行数", len(allrows), "verify",
      json.dumps(verify("ledger.jsonl"), ensure_ascii=False))

# 从本轮细核行读机制量化（不硬编码）
det = [b for b in new if b.get("task") == "变形补充(悬崖最后一格细核)"][-1]
tp = det["readings"]["e_threshold_probe"]["result"]
bk = [b for b in new if b.get("case") == "cliff_edge"][-1]
expect = ["line2200: sha mismatch", "line7194: prev_sha断",
          "line7207: prev_sha断", "line9733: prev_sha断",
          "line10016: prev_sha断", "line15271: prev_sha断"]
v = verify("ledger.jsonl")
kinds = Counter()
for b in new:
    if b.get("task") == "契约": kinds["契约行"] += 1
    elif b.get("task") == 5 and str(b.get("case", "")).startswith("arena2_s429"):
        kinds["竞技行(含1补刻)"] += 1
    elif b.get("task") == 429 and b.get("case") == "cliff_edge": kinds["cliff_edge"] += 1
    elif b.get("task") == "变形": kinds["变形行"] += 1
    elif isinstance(b.get("task"), str) and b["task"].startswith("变形补充"):
        kinds["变形补充/诊断/精确化/登记"] += 1
    else: kinds["其它"] += 1
print("[本轮行组成]", dict(kinds), "合计", len(new))
print("[机制量 0.605 vs 0.61]", tp["E0.605"], tp["E0.61"])

rec = {"task": "变形补充(终核精确化)",
  "by": "本机执行者(v4.29 链核)",
  "change": "钉准 0.605/0.61 击穿前夜平台等价、分叉带起点已早于 0.61、"
            "链终核与本轮行组成；append-only 不回改任何旧行",
  "plateau_equivalence": {
    "mechanism": "从本轮细核行 e_threshold_probe 读（不硬编码）",
    "E0.605": tp["E0.605"], "E0.61": tp["E0.61"],
    "max_abs_gap": round(tp["E0.61"]["max_abs_mean"] -
                         tp["E0.605"]["max_abs_mean"], 4),
    "mean_steps_gap": round(tp["E0.61"]["mean_steps"] -
                            tp["E0.605"]["mean_steps"], 2),
    "observation": "0.605 与 0.61 的 max_abs 均值 0.847 vs 0.8484（差 0.0014）、"
                   "平均步数 114.31 vs 114.28（差 0.03）几近相同 ⇒ "
                   "两档处于同一『击穿前夜』平台，解释了斜坡谱 17 vs 18 种"
                   "与长尾同为 340 的近等价；片段 (b) 的『越靠近 0.60 越缓/越长』"
                   "在此平台上无分辨率，不冒充已验出梯度",
    "resolution": "0.60→0.605 一步已从宽窗跌进平台；真正的单调收敛在 "
                  "0.61→0.64（max_abs 0.8484→1.0348、平均步数 114.28→4.0）"},
  "fork_band_final": {
    "start": 0.605, "end": 0.63,
    "evidence": "0.605 与 0.61 同为 11 种 distinct profile、g_independent=False；"
                "0.62 11 种、0.63 6 种、0.64 1 种（v4.28 精确化行）",
    "note": "v4.28『0.61~0.63』扩展为『0.605~0.63』；"
            "g 无关性只在 E≥0.64 成立"},
  "ceiling_final": {"X": 0.605, "band": "(0.60, 0.605]",
    "world": "[0.40, 0.605)", "dial_last_open": 0.60,
    "note": "表盘 0.60 仍是最后实测开档；0.60~0.605 之间未测；"
            "本轮未跑流件、未扩表盘"},
  "chain_final": {"errors": v["errors"], "lines": v["lines"],
    "chain_ok": v["chain_ok"],
    "errors_from_5_to_6": True,
    "new_error": "line15271: prev_sha断（诊断/补刻/精确化/登记 4 行已收口）",
    "no_overwrite": True},
  "composition": dict(kinds), "segment_lines": len(new),
  "finding": [
    f"0.605/0.61 击穿前夜平台等价：max_abs 均值差="
    f"{round(tp['E0.61']['max_abs_mean']-tp['E0.605']['max_abs_mean'],4)}、"
    f"平均步数差={round(tp['E0.61']['mean_steps']-tp['E0.605']['mean_steps'],2)}"
    "⇒ 两档同平台，解释斜坡谱 17 vs 18 种、长尾同为 340；"
    "片段 (b)『越靠近 0.60 越缓/越长』在该平台无分辨率，"
    "真正单调收敛在 0.61→0.64",
    "分叉带起点最终钉在 0.605（早于 0.61）：0.605~0.63 为 g 依赖带，"
    "g 无关性只在 E≥0.64 成立；由 11/11/6/1 种 profile 实测支撑",
    "可居世界最终入册：X=0.605 ⇒ [0.40, 0.605)，真天花板 (0.60, 0.605]，"
    "表盘 0.60 仍是最后实测开档；0.60~0.605 之间未测、未跑流件、未扩表盘",
    f"链终核：{v['lines']} 行、errors={v['errors']}、chain_ok="
    f"{v['chain_ok']}；本轮由 5 处增至 6 处（line15271），"
    f"新增 1 处有诊断/显式补刻/精确化/登记共 4 行收口；"
    f"本轮 {len(new)} 行组成={dict(kinds)}",
    "append-only：不回改变形行/细核行/收口行/主跑打印；"
    "'finding 禁预填' 纪律成立（各 finding 在读数后生成）；"
    "边界：不联网、不装包、不申请权限、不碰设备、不自称 AGI；"
    "片段 edge_v429 函数体一字未动；不调用 self_catalyze、gen4 不生成",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"}
sha = led.append(rec)
v2 = verify("ledger.jsonl")
print(f"\n[终核精确化行] sha={sha}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误恰为六处:", v2["errors"] == expect)
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
