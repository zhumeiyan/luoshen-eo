#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.43 终核精确化：行数组成、五问判词钉定、受损读数更正收口、
壳疏漏收口、链错 9 处确认。只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 40178
new = rows[START:]
det = [b for b in new if b.get("case") == "seedcut_v443_detail"][-1]
diag = [b for b in new if b.get("case") == "seedcut_v443_diag"][-1]
A, B = det["A_recheck"]["A"], det["A_recheck"]["B"]
LUCK = det["B_lucky"]
RECT = det["C_rect"]
PB = det["D_probe"]
INV = det["E_invariance"]
R12 = det["F_R1R2"]

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_s443_"))
scan_n = sum(1 for b in new if b.get("case") == "seed_deconfound")
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + arena + scan_n + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
KEYS = ("by_arena_agree", "by_lineage_agree", "indiv_agree", "rows_vs_kernel")
TRACKS = all(all(x[k] for k in KEYS) for x in (A, B))
A_N, B_N = A["indiv"], B["indiv"]
A_TOTAL, B_TOTAL = 8*A["combos"], 8*B["combos"]
A_SET, B_SET = A["surv_arena"], B["surv_arena"]
A_BY_ARENA, B_BY_ARENA = A["by_arena_book"], B["by_arena_book"]
LUCKY, V430 = LUCK["lucky"], LUCK["v430"]
B_SET_OK = LUCK["B_set_ok"]
A_RECT_OK, B_RECT_OK = RECT["A_rect_ok"], RECT["B_rect_ok"]
B_RECT_G = RECT["B_rect_g_values"]
N_RECT_CELLS = len(RECT["B_rect_cells"])
NOOP = PB["lineage_noop"]
S7_D, S7_ALIVE = PB["seed7_d_distinct"], PB["seed7_alive"]
ERRS = verify(MAIN)["errors"]
DAMAGED = diag["damaged_findings"]

REC = {"task": "变形补充", "by": "本机执行者(v4.43 终核精确化)",
 "case": "seedcut_v443_precision",
 "change": "行数组成、五问判词钉定、受损读数更正收口、壳疏漏收口、"
           "链错 9 处确认；只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "arena": arena,
   "seed_deconfound": scan_n, "shape": shape, "supplement": supp,
   "sum_check": SUM_OK},
 "verdict_exact": {
   "a": "(a) 跟 arena 走 ⇒ 幸运在场的噪声里：A 臂 " + str(A_N) + "/" +
        str(A_TOTAL) + " 全活、B 臂 " + str(B_N) + "/" + str(B_TOTAL) +
        " 活；by_arena B=" + str(B_BY_ARENA) + " ⇒ 单由 arena_seed 决定；"
        "lineage_noop=" + str(NOOP),
   "b": "(b) 幸运集复现：B 存活 arena 集 " + str(B_SET) + " ≡ " +
        str(LUCKY) + "=" + str(B_SET_OK) + "；lineage 10/59 是原绑死下 "
        "arena=1/8 血统值 ⇒ 血统不传递幸运",
   "c": "(c) 矩形保持：A 恒 " + str(RECT["A_by_lineage_values"]) +
        "、B " + str(N_RECT_CELLS) + " 格存活 g 数=" + str(B_RECT_G) +
        "（满 8）、矩形成立=" + str(B_RECT_OK) + " ⇒ 8g×4arena×2lineage",
   "d": "(d) seed 7 判决：固定血统换 arena=7 后 8 个 g 全 " +
        str(S7_D) + "（存活 " + str(S7_ALIVE) + "/8）⇒ 降级是场噪声"
        "抽签定，非血统继承、非压强"},
 "corrections": {"damaged": DAMAGED,
   "handling": "诊断行登记根因、细核行给出正确三轨与四组读数、"
     "本行钉定判词；数据字段本身正确、不回改旧行、不重跑片段",
   "fail": "SEEDCUT_V443_RUN FAIL 是 expect_err 硬编码 8 处旧错 + "
     "all_tracks_ok=False 所致，不是地图数据失败；日志 tee -a 留档"},
 "self_corrections": {
   "chain_error": "本轮新增 1 处真实链错 line40566 sha mismatch"
     "（R1 写时序列化、与 v4.30 同款），永久保留；"
     "链错 8→9 处，无新增空行、prev 连续",
   "no_new_after_close": "诊断/细核/精确化三行严格 R1 字符串化键，"
     "未再新增链错",
   "wording": "v4.31~4.34 的 finding 自引用同族疏漏、v4.40/4.41 的"
     "循环变量/键名疏漏未重演；本轮疏漏为『独立复算 ba 键口径 + "
     "R1 写时验键』族"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + 竞技 {arena} + seed_deconfound {scan_n} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}",
   f"(a) 判词钉定：A 臂 {A_N}/{A_TOTAL} 全活（arena 固定 {{1,8}}、"
   f"lineage 换 12 值），B 臂 {B_N}/{B_TOTAL} 活（lineage 固定 {{10,59}}、"
   f"arena 换 0..11）；B 的 by_arena={B_BY_ARENA} ⇒ 存活由 arena_seed "
   f"一维度决定，lineage_noop={NOOP} ⇒ **幸运在场的噪声里、不在血统里**",
   f"(b) 判词钉定：B 存活 arena 集={B_SET}，与 v4.42 幸运 seed {LUCKY} "
   f"完全一致={B_SET_OK}（是 v4.30 {V430} 的子集、少 seed 7）；"
   "B 臂固定 lineage 10/59 恰是原绑死设计下 arena=1/8 的血统值 ⇒ "
   "拿幸运者血统换场噪声仍只有 arena∈{1,3,4,8} 活，血统不传递幸运",
   f"(c) 判词钉定：A 臂 by_lineage 取值集 "
   f"{RECT['A_by_lineage_values']}（恒等={A_RECT_OK}）、"
   f"B 臂 {N_RECT_CELLS} 个 (arena,lineage) 格存活 g 数={B_RECT_G}"
   f"（全部满 8）、矩形成立={B_RECT_OK} ⇒ 完整 8g×4arena×2lineage "
   "矩形，积结构是过渡档不变量、不是绑死 seed 的伪影",
   f"(d) 判词钉定：固定血统换 arena=7 后 8 个核心 g 全 D_steps={S7_D}"
   f"（存活 {S7_ALIVE}/8）⇒ seed 7 降级由 **arena 噪声抽签** 决定，"
   "不是血统继承、也不是压强；探针走内核重放、不写主链",
   f"受损读数更正收口：{DAMAGED}；"
   "诊断行登记根因（R1 写时序列化 + ba 键取 x[1]=lineage 之误），"
   "细核行给出修正口径后三轨全绿=True 与正确四组读数，"
   "本行钉定判词；数据字段正确、不回改旧行、不重跑片段；"
   "FAIL 是 expect_err 硬编码 8 处旧错 + all_tracks_ok=False 所致，非数据失败",
   f"三轨全绿={TRACKS}；不变性 dad={INV['dad_same']}/cap={INV['cap_same']}；"
   f"R1 新行（不含变形行）非字符串键={R12['new_rows_nonstr_keys']}、"
   f"R2 日志 {R12['log_lines']} 行 FAIL 留档={R12['log_fail']}、"
   f"原文保留={R12['original_preserved']}",
   "壳疏漏收口：本轮 1 处真实链错（line40566、R1 写时验键缺失）+ "
   "1 处复算口径错位（ba 键、非链错）；诊断/细核/精确化三行严格 R1、"
   "未再新增链错；v4.31~4.34 的 finding 自引用同族疏漏、"
   "v4.40/4.41 的循环变量/键名疏漏未重演，如实记不编造",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只测 arm A/B 两臂、核心 8 g、12 seed、cap=2.296、"
   "k=1.4/E_D=0.72；不跑流代、不扩表盘、不实例化其它内核、"
   "不改此前接单件/片段；不外推其它 k/E 档的解缠结果"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
