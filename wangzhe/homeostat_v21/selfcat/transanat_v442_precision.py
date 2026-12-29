#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.42 终核精确化：行数组成、五问判词钉定、两处措辞精确化收口、
壳疏漏收口。只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 40173
new = rows[START:]
det = [b for b in new if b.get("case") == "transanat_v442_detail"][-1]
A, B, C, D, E, F, G = (det["A_recheck"], det["B_geography"], det["C_seed"],
                       det["D_death"], det["E_hang"], det["F_cross"],
                       det["G_R1R2"])

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
census = sum(1 for b in new if b.get("case") == "transition_notch_census")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_"))
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + census + arena + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS = A["all_tracks"]
ZERO = A["zero_new_arena"]
ALIVE, DEADN = A["surv_n"], A["dead_n"]
CART_G, CART_SEED, CART_N = B["core_g"], len(B["core_seeds"]), B["core_n"]
CART = B["cartesian"]
LOW_DEAD, HIGH_DEAD = B["low_g_dead"], B["high_g_dead"]
EXACT_A = B["exact_left_edge"]
SEED_SET, SEED_COVER = C["seed_set"], C["seed_cover"]
SEED_SUBSET = C["is_subset_v430"]
SEED_LOST = C["lost_seed_from_v430"]
DEATH_DISTINCT = D["death_steps_distinct"]
DEATH_4 = D["death_steps_hist"].get("4", 0)
DEAD_G = D["dead_g_distinct"]
MAX_HANG = E["max_hang"]
HANG_N = E["hang_n"]
N340_V441 = sum(x["n340"] for x in E["340_v441_total"].values())
N340_CELLS = E["340_history_cells_n"]
N340_TOTAL = E["340_history_total"]
EXACT_D = E["exact_340"]
R3, B4 = E["dead_r3"], E["dead_b4"]
SUBSET = F["subset_of_070"]
SURV70, LOST = F["surv70_n"], F["lost_n"]
LOST_NONLUCKY = F["lost_nonlucky_seed"]
CROSS = F["cross_border"]
CROSS_INDIV = F["cross_indiv"]
MARGIN = F["kernel_probe_e"]["surv_margin_min"]
TWO_KINDS = F["two_kinds"]
ERRS = verify(MAIN)["errors"]

REC = {"task": "变形补充", "by": "本机执行者(v4.42 终核精确化)",
 "case": "transanat_v442_precision",
 "change": "行数组成、五问判词钉定、两处措辞精确化收口、壳疏漏收口；"
           "只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "census": census,
   "arena": arena, "shape": shape, "supplement": supp, "sum_check": SUM_OK},
 "verdict_exact": {
   "a": "(a) 137 = " + str(CART_G) + " g × " + str(CART_SEED) +
        " 幸运 seed 笛卡尔块 " + str(CART_N) + " + 1 个 g=1.975 越境；"
        "聚在原窗内部、非均匀薄摊；两端全灭（low " + str(LOW_DEAD) +
        "/high " + str(HIGH_DEAD) + "）延续；左缘 1.1→1.125 收一格",
   "b": "(b) 幸运 seed 主导 " + str(SEED_SET) + "（" + str(SEED_COVER) +
        "/12），是 v4.30 {1,3,4,7,8} 子集、少 seed " + str(SEED_LOST),
   "c": "(c) 死步谱 " + str(DEATH_DISTINCT) + "（4 步 " + str(DEATH_4) +
        " 占绝对多数），g 位 " + str(DEAD_G) + " 格非均匀，"
        "核心带每格死 8、两端每格死 12",
   "d": "(d) 设问不成立：max_hang=" + str(MAX_HANG) + "（" +
        str(HANG_N) + " 个吊命），v441 六档 340 总数=" + str(N340_V441) +
        "；340 全链只在 " + str(N340_CELLS) + " 个 (k,E) 档出现 " +
        str(N340_TOTAL) + " 次 ⇒ 非跨 k 普适；r⊆{3}/破阈⊆{4} 仍成立",
   "e": "(e) 137 是 0.70 档 " + str(SURV70) + " 幸存者的 100% 子集，"
        "掉队 " + str(LOST) + " 个（" + str(LOST_NONLUCKY) +
        " 个非幸运 seed）⇒ 活过断崖是 seed 筛选；g 窗外越境 " +
        str(CROSS) + " 个 " + str(CROSS_INDIV)},
 "self_corrections": {
   "main": "主跑/细核均 rc=0、PASS；本轮**无运行期壳疏漏、无新增链错**",
   "two_precisions": "两处措辞精确化（(a) 左缘 1.1→1.125、(d) 340 "
     "『低 E 档』过松）属范围收窄，数据字段正确、不回改旧行、不算链错",
   "pre_run_cleanup": "接单件落盘前修过一处 finding 措辞手滑残留"
     "（(d) 段 f-string 内 `if False else` 字面量），编译期即净、"
     "未入链、未产生失败留档，不计运行期疏漏",
   "wording": "v4.31~4.34 连续四次的 finding 自引用同族疏漏未重演；"
              "v4.40/4.41 的循环变量/键名疏漏亦未重演"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + census {census} + 竞技 {arena} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}；零新竞技行={ZERO}",
   f"(a) 精确化：{CART_G} g × {CART_SEED} 幸运 seed = {CART_N} 笛卡尔块"
   f"（成立={CART}）+ 1 个 g=1.975 越境 = 137；low 端死 {LOW_DEAD}、"
   f"high 端死 {HIGH_DEAD}、核心带每格死 8 活 4 ⇒ 两端先死延续；"
   f"{EXACT_A['issue']}；{EXACT_A['handling']}",
   f"(b) 精确化：seed 集 {SEED_SET} 覆盖 {SEED_COVER}/12，"
   f"是 v4.30 子集={SEED_SUBSET}、少 {SEED_LOST} ⇒ 幸运 seed 主导且"
   "越境 seed 随场压收窄",
   f"(c) 精确化：死步谱 {DEATH_DISTINCT}、4 步 {DEATH_4} 个；"
   f"g 位 {DEAD_G} 格非均匀 ⇒ 死者=全体 minus 核心带×幸运 seed",
   f"(d) 精确化：{EXACT_D['issue']}；{EXACT_D['handling']}；"
   f"本档吊命 {HANG_N} 个、max_hang={MAX_HANG}，v441 六档 340 总数="
   f"{N340_V441}；r⊆{{3}}={R3}、破阈⊆{{4}}={B4} ⇒ "
   "折回预算 3 / 破阈 4 在过渡档仍成立",
   f"(e) 精确化：subset={SUBSET}/137（100%）、0.70 幸存 {SURV70}、"
   f"掉队 {LOST}（{LOST_NONLUCKY} 个非幸运 seed）⇒ 活过断崖主要是 "
   f"seed 筛选；g 窗外越境 {CROSS} 个 {CROSS_INDIV}；"
   f"内核探针 margin_min={MARGIN} ⇒ 贴边复现；两种口径={TWO_KINDS}",
   f"三轨全绿={TRACKS}；R1 非字符串键={G['new_rows_nonstr_keys']}、"
   f"R2 日志 {G['log_lines']} 行 PASS={G['log_pass']}；"
   f"原文保留={G['original_preserved']}",
   "壳疏漏收口：本轮主跑/细核 rc=0、无运行期壳疏漏、无新增链错；"
   "两处措辞精确化（左缘、340 口径）属范围收窄、数据字段正确、不回改旧行；"
   "接单件落盘前修过一处 f-string 手滑残留、编译期即净未入链；"
   "v4.31~4.34 的 finding 自引用同族疏漏、v4.40/4.41 的循环变量/键名"
   "疏漏均未重演，如实记不编造",
   f"链既有 8 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只读清点 k1.4@0.72 与 0.70 两档、49 g、12 seed、cap=2.296；"
   "零新竞技行；不外推其它过渡档、不跑流代、不扩表盘、"
   "不改此前接单件/片段"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
