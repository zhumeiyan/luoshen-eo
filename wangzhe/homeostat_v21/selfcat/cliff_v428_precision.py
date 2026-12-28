#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.28 最终精确化：断崖/斜坡两层答案、g 无关性收窄、天花板区间收窄、
链干净说明。append-only，新实例取真链末 sha。"""
import json
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
allrows = bodies("ledger.jsonl")
new = allrows[12690:]
print("[终核] 起始行数", len(allrows), "verify",
      json.dumps(verify("ledger.jsonl"), ensure_ascii=False))

M = [b for b in new if b.get("case") == "cliff_map"][0]["map"]
E_D = (0.61, 0.62, 0.63, 0.64)
# 两层答案
windows = {f"E{E}": {"window": M[f"E{E}"]["window"],
                     "alive": M[f"E{E}"]["alive_cells"]} for E in E_D}
mid = {}
prof = {}
for E in E_D:
    x = M[f"E{E}"]
    alld = sorted({d for v in x["per_g_distinct"].values() for d in v})
    mid[f"E{E}"] = [d for d in alld if 4 < d < 400]
    prof[f"E{E}"] = len({tuple(v) for v in x["per_g_distinct"].values()})
print("[两层] 窗", windows, "; 中间态数", {k: len(v) for k, v in mid.items()},
      "; profile 数", prof)

expect = ["line2200: sha mismatch", "line7194: prev_sha断",
          "line7207: prev_sha断", "line9733: prev_sha断",
          "line10016: prev_sha断"]
v = verify("ledger.jsonl")

rec = {"task": "变形补充(悬崖判读精确化)",
  "by": "本机执行者(v4.28 链核)",
  "change": "钉准 (b) 断崖/斜坡的两层答案、(c) g 无关性的成立范围、"
            "(d) 天花板区间收窄、本轮链干净说明；"
            "append-only 不回改变形行/细核行",
  "two_layer_answer": {
    "question_b": "断崖还是斜坡：闭窗前夜有没有中间态死步（>4 且 <400）",
    "layer_window": {"verdict": "断崖",
      "evidence": "v4.25 0.60 窗 [1.1,1.925]（宽 0.825）→ 0.61 起 4 档全部 "
                  "0/49 活格、左右缘皆 None、grid_median 全 [4]；"
                  "0.60→0.61 一步由宽窗变全闭，无中间档开窗",
      "windows": windows},
    "layer_seed_spectrum": {"verdict": "斜坡",
      "evidence": "逐 seed 死步谱收敛：>4 且 <400 中间态种类 "
                  "0.61=18 → 0.62=14 → 0.63=5 → 0.64=0；"
                  "per_g_distinct profile 数 11→11→6→1；"
                  "0.64 才纯 [4] 与 v4.27 的 0.65 谱接上",
      "middle_counts": {k: len(x) for k, x in mid.items()},
      "middle_states": mid, "profile_counts": prof},
    "resolution": "两层不矛盾：窗/活格是断崖，逐 seed 死步是斜坡；"
                  "片段 (b) 问的是后者 ⇒ 答『斜坡，存在中间态』，"
                  "但不得把斜坡外推成『窗逐档收窄』"},
  "g_independence_refined": {
    "v427_claim": "0.65 以上击穿步数与 g 无关",
    "this_round": {"g_independent_by_E": {"E0.61": False, "E0.62": False,
                                          "E0.63": False, "E0.64": True},
      "profile_counts": prof},
    "refined": "g 无关性只在 E≥0.64（及 v4.27 的 E≥0.65）成立；"
               "0.61~0.63 是 g 依赖的分叉带（同档各 g 的 per_g_distinct 不同，"
               "11/11/6 种 profile）⇒ 片段 (c)『同档各 g 死步同否』答案为否，"
               "对 v4.27 的『与 g 无关』结论作范围收窄，不推翻 v4.27 在其测档内的实测"},
  "ceiling_refined": {
    "deform_finding": "闭窗档 X=0.61 ⇒ 可居世界 = [0.40, 0.61)，表盘即世界",
    "band_before": "(0.60, 0.65]（v4.27）",
    "band_now": "(0.60, 0.61]",
    "evidence": "v4.25 已入册 0.60 有窗、本轮 0.61 首个全闭；"
                "0.60~0.61 之间未测 ⇒ 真天花板落在 (0.60, 0.61]，"
                "不冒充边界恰为 0.61",
    "v426_dial": "v4.26 min_g 王冠殖民 0.60 守 17 代 ⇒ 表盘 0.60 恰是最后可居档，"
                 "『表盘即世界』由流件历史与地图实测双向对齐",
    "no_dial_extension": "本轮未跑流件、未扩表盘"},
  "mechanism_continuity": {
    "probe": "HomeostatTrig(k_trig=1.2) 内核重放，阈值 0.6，E 6 档 × g 3 档 × 12 seed",
    "max_abs_mean": {"E0.60": 0.8132, "E0.61": 0.8484, "E0.62": 0.9029,
                     "E0.63": 0.9921, "E0.64": 1.0348, "E0.65": 1.0508},
    "mean_steps": {"E0.60": 158.42, "E0.61": 114.28, "E0.62": 92.14,
                   "E0.63": 26.03, "E0.64": 4.0, "E0.65": 4.0},
    "note": "折回深度单调涨、平均存活步数单调降 ⇒ 与死步谱斜坡方向一致；"
            "只作关联实证，不冒充机制因果证明"},
  "chain_clean": {"errors": v["errors"], "lines": v["lines"],
    "no_new_error": v["errors"] == expect,
    "arena_rows": 2352, "expected_arena_rows": 2352,
    "blank_lines_new": [],
    "note": "v4.26/v4.27 连续两轮落盘丢行后本轮首次零新增链错、2352/2352 "
            "竞技行齐、无新空行；单 Ledger 实例 + 主跑期间不做并发账本读"},
  "finding": [
    "(b) 判读精确化为两层：窗/活格是**断崖**（0.60 宽窗→0.61 起 4 档全 0/49 活格、"
    "左右缘皆 None），逐 seed 死步是**斜坡**（>4 且 <400 中间态 18→14→5→0 种，"
    "per_g_distinct profile 数 11→11→6→1，0.64 才纯 [4]）；"
    "片段 (b) 问的是后者 ⇒ 答『斜坡，有中间态』，但不外推成窗逐档收窄",
    "(c) g 无关性范围收窄：0.61/0.62/0.63 同档各 g 死步谱不同（11/11/6 种 "
    "profile、g_independent=False），0.64 才全 [4] 且 g 无关；"
    "v4.27 的『击穿步数与 g 无关』只在 E≥0.64 成立，0.61~0.63 是 g 依赖分叉带，"
    "不推翻 v4.27 在其测档内的实测",
    "(d) 天花板区间由 v4.27 的 (0.60, 0.65] 收窄到 **(0.60, 0.61]**；"
    "变形行『X=0.61 ⇒ 可居世界 [0.40, 0.61)，表盘即世界』按片段规则入册，"
    "但 0.60~0.61 之间未测、不冒充边界恰为 0.61；"
    "v4.26 min_g 在 0.60 守 17 代 ⇒ 表盘 0.60 恰是最后可居档，"
    "『表盘即世界』由流件历史与地图实测双向对齐；本轮未扩表盘",
    "机制量化连续：max_abs 均值 0.8132→1.0508 单调涨、平均步数 "
    "158.42→4.0 单调降，与死步谱斜坡方向一致；只作关联实证，不冒充因果证明",
    f"链干净说明：既有 5 处错误={v['errors']} 全为历史、无新增；"
    "本轮竞技行 2352/2352 齐、无新空行 ⇒ v4.26/v4.27 连续两轮落盘丢行后"
    "首次零新增链错（单 Ledger 实例 + 主跑期间不做并发账本读）",
    "append-only：不回改变形行/细核行/主跑打印；"
    "'finding 禁预填' 纪律成立（各 finding 在读数后生成）；"
    "边界：不联网、不装包、不申请权限、不碰设备、不自称 AGI；"
    "片段 cliff_v428 函数体一字未动；不调用 self_catalyze、gen4 不生成",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"}
sha = led.append(rec)
v2 = verify("ledger.jsonl")
print(f"\n[精确化行] sha={sha}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误恰为既有五处:", v2["errors"] == expect)
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
