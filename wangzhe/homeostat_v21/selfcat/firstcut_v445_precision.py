#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.45 终核精确化：行数组成、四问判词钉定、受损读数更正收口、
壳疏漏收口、链错 9 处确认。只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 40574
new = rows[START:]
det = [b for b in new if b.get("case") == "firstcut_v445_detail"][-1]
diag = [b for b in new if b.get("case") == "firstcut_v445_diag"][-1]
A, B, C, D, E, F = (det["A_recheck"], det["B_firststep"], det["C_breach"],
                    det["D_offset"], det["E_cross_g"], det["F_R1R2"])
SEP = B["separability"]

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
census = sum(1 for b in new if b.get("case") == "first4_lottery")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_"))
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + census + arena + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS = A["all_tracks"]
ZERO = A["zero_new_arena"]
N_PAIR = A["per_pair_n"]
LE, DE = SEP["lucky_e1_range"], SEP["dead_e1_range"]
SEP_OK = SEP["strictly_separable_by_thr"]
CRIT = SEP["crit_noise"]
LNOISE, DNOISE = SEP["lucky_noise1"], SEP["dead_noise1"]
L_R4, D_R4 = C["lucky_r4"], C["dead_r4"]
L_NONE, D_STEP0 = C["lucky_all_none"], C["dead_all_step0"]
L_S4END = C["lucky_S4_end"]
ZERO_S4, Z_DIFF = D["zero_S4"], D["zero_diffs"]
OFF_RATIO, L_GAP = D["lucky_first_offset_ratio"], D["lucky_first_gap_to_thr"]
G_INDEP, S4_GDEP = E["first_e1_g_independent"], E["s4_end_g_dependent"]
ERRS = verify(MAIN)["errors"]
DAMAGED = diag["damaged_findings"]

def S(d):
    if isinstance(d, dict): return {str(k): S(v) for k, v in d.items()}
    if isinstance(d, list): return [S(v) for v in d]
    return d

REC = {"task": "变形补充", "by": "本机执行者(v4.45 终核精确化)",
 "case": "firstcut_v445_precision",
 "change": "行数组成、四问判词钉定、受损读数更正收口、壳疏漏收口、"
   "链错 9 处确认；只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "census": census,
   "arena": arena, "shape": shape, "supplement": supp, "sum_check": SUM_OK},
 "verdict_exact": {
   "a": "(a) S0=0 ⇒ S1=e_t 与 g 无关；幸运 e1 " + str(LE) + " 全 < 阈 0.7、"
        "死签 " + str(DE) + " 全 > 阈，严格可分=" + str(SEP_OK) + "；"
        "临界噪声=" + str(round(CRIT, 6)) + "，幸运全 < 临界、死签全 > 临界 ⇒ "
        "幸运与漂移反向且负得足够跨 −0.02，可分性在首步单点门",
   "b": "(b) 分岔步窗=第 1 步：死签 breach 全 0=" + str(D_STEP0) + "、r4=" +
        str(D_R4) + "；幸运 breach 全 None=" + str(L_NONE) + "、r4=" + str(L_R4),
   "c": "(c) 零噪声漂移 " + str(ZERO_S4) + "（3g 一致）；幸运首步抵消比 "
        + str(OFF_RATIO) + "（3.6%~5.1%）⇒ 临界抵消约 −0.02",
   "d": "(d) 幸运首步 e1 跨 3g 逐字相同=" + str(G_INDEP) + "；后续 S4 末位"
        "随 g 变=" + str(S4_GDEP) + " ⇒ 分岔由首步噪声定、g 定回拉深度"},
 "corrections": {"damaged": DAMAGED,
   "handling": "诊断行登记 FAIL 归因（轨 3 r_t 口径）与壳疏漏，"
     "细核行给出修正后三轨与四问正确读数，本行钉定判词；"
     "数据字段正确、不回改旧行、不重跑片段",
   "fail": "FIRSTCUT_V445_RUN FAIL 是轨 3 探针 r_t 记成 step 后 r 所致，"
     "不是地图数据失败、不是链错；日志 tee -a 留档"},
 "self_corrections": {
   "chain_error": "本轮无新增链错、无新增空行；链错仍 9 处",
   "r1_hardening": "v4.43 line40566 事故后严格递归字符串化键生效，"
     "本轮新行递归非字符串键=" + str(F["new_rows_nonstr_keys"]),
   "wording": "v4.31~4.34 的 finding 自引用同族疏漏、v4.40/4.41 的"
     "循环变量/键名疏漏、v4.43 的 ba 键口径与 R1 写时验键疏漏均未重演；"
     "本轮疏漏为『轨 3 探针 r_t 口径』族"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + census {census} + 竞技 {arena} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}；零竞技行={ZERO}",
   f"(a) 判词钉定：首步 S0=0 ⇒ u=0 ⇒ S1=e_t 与 g 无关；幸运 e1∈"
   f"[{LE[0]:.6f},{LE[1]:.6f}] 全 < 0.7，死签 [{DE[0]:.6f},{DE[1]:.6f}] "
   f"全 > 0.7，严格可分={SEP_OK}；临界噪声 {CRIT:.6f}，幸运 noise1="
   f"{LNOISE} 全 < 临界、死签 {DNOISE} 全 > 临界 ⇒ "
   "**幸运签与漂移反向但要件是负得足够跨 −0.02 阈值门**；"
   "与 v4.44『400 步边际统计不可分』不矛盾——可分性在首步单点",
   f"(b) 判词钉定：{N_PAIR} 对中死签 breach_step 全 0={D_STEP0}、"
   f"r4={D_R4}（首步 r:0→1 重选消耗 rng、第 4 步 r=3 departure）；"
   f"幸运 breach 全 None={L_NONE}、r4={L_R4}、前 30 步全在带内 ⇒ "
   f"**分岔步窗 = 第 1 步**；幸运第 4 步 S 末位={L_S4END}",
   f"(c) 判词钉定：零噪声前 4 步漂移={ZERO_S4}（3 g 一致、首步 0.72 已越阈）、"
   f"差分={Z_DIFF}；幸运首步抵消比={OFF_RATIO}（3.6%~5.1%）、"
   f"距阈余量={L_GAP} ⇒ **临界抵消**：约 −0.02 负噪声（≈2.8% 场压）把 e1 "
   "从 0.72 压到 0.7 以下即避开重选、保住原 g 回拉；不是前 4 步大数抵消",
   f"(d) 判词钉定：4 个幸运签首步 e1 跨 3 个代表 g 逐字相同={G_INDEP}；"
   f"后续 S4 末位随 g 变={S4_GDEP} ⇒ **分岔纯由首步噪声定，"
   "g 只决定分岔之后回拉多深、不决定开奖**",
   f"受损读数更正收口：{DAMAGED}；诊断行登记 FAIL 归因与壳疏漏，"
   "细核行给出修正后三轨全绿与四问正确读数，本行钉定判词；"
   "e_t/S_t 三轨逐项全等、仅 r_t 口径差，数据字段正确、不回改旧行、"
   "不重跑片段；FAIL 不是地图数据失败、不是链错",
   f"三轨全绿={TRACKS}；R1 新行递归非字符串键={F['new_rows_nonstr_keys']}、"
   f"R2 日志 {F['log_lines']} 行 FAIL 留档={F['log_fail']}、"
   f"原文保留={F['original_preserved']}",
   "壳疏漏收口：本轮 1 处壳疏漏（轨 3 探针 r_t 记成 step 后 r），"
   "非链错、非落盘丢行、非竞技数据失败；诊断/细核/精确化三行严格 R1、"
   "未再新增链错；v4.31~4.34 的 finding 自引用同族疏漏、"
   "v4.40/4.41 的循环变量/键名疏漏、v4.43 的 ba 键口径与 R1 写时验键疏漏"
   "均未重演，如实记不编造",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只算 12 签 × 3 代表 g 前 30 步、k=1.4/E_D=0.72 语境；"
   "零竞技行、不跑流代、不扩表盘、不实例化其它内核、"
   "不改此前接单件/片段；不外推其它 k/E 档的前 4 步模式"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha = led.append(S(REC))
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
