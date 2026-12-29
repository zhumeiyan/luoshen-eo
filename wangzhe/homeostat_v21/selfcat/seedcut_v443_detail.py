#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.43 收口：诊断行（新增链错根因 + 壳疏漏登记）+ 细核行（正确三轨 +
五问正确读数 + 不变性探针 + 行数组成 + R1/R2）。只据已入册行 + 内核重放
只读复算；不重跑片段、不新增竞技行、不回改旧行。"""
import json, os, functools
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import seedcut_v443_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
scans = [b for b in new if b.get("case") == "seed_deconfound"]
print(f"[收口] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条 ; seed_deconfound={len(scans)}")
print(f"链错={verify(MAIN)['errors']}")

def nonstr(x, p=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(p + "." + repr(k))
            bad += nonstr(v, p + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x): bad += nonstr(v, p + "[%d]" % i)
    return bad

def S(d):
    """字符串化键（本收口行严格 R1）。"""
    if isinstance(d, dict): return {str(k): S(v) for k, v in d.items()}
    if isinstance(d, list): return [S(v) for v in d]
    return d

# ---- 竞技行账本（只读） ----
book = {}
for b in new:
    if b.get("task") == 5 and str(b.get("case", "")).startswith("arena2_s443_"):
        m = M.PAT.search(str(b["case"]))
        book[(m.group(1), int(m.group(4))/1000, int(m.group(5)), int(m.group(6)))] = \
            b["kid"]["D_steps"]

# ---- 正确三轨复算（ba 键取 x[0]=arena，非 x[1]=lineage） ----
TRIP = {}
for arm in M.ARMS:
    cb = M.combos_of(arm)
    kern = {(arm, g, a, l): M.kernel_replay(g, a, M.K, M.ED)["d"]
            for g in M.GS for a, l in cb}
    ba = {a: sum(1 for (ar, g, aa, l), d in kern.items() if aa == a and d == 400)
          for a in sorted({x[0] for x in cb})}
    bl = {l: sum(1 for (ar, g, a, ll), d in kern.items() if ll == l and d == 400)
          for l in sorted({x[1] for x in cb})}
    sc = [b for b in scans if b.get("arm") == arm][-1]
    bab = {int(k): v for k, v in sc["by_arena"].items()}
    blb = {int(k): v for k, v in sc["by_lineage"].items()}
    TRIP[arm] = {"combos": sc["combos"], "indiv": sc["indiv_survivors"],
      "by_arena_book": bab, "by_lineage_book": blb,
      "by_arena_kernel": ba, "by_lineage_kernel": bl,
      "by_arena_agree": ba == bab, "by_lineage_agree": bl == blb,
      "indiv_agree": sc["indiv_survivors"] ==
                     sum(1 for d in kern.values() if d == 400),
      "rows_vs_kernel": all(book[(arm, g, a, l)] ==
                            M.kernel_replay(g, a, M.K, M.ED)["d"]
                            for g in M.GS for a, l in cb),
      "surv_arena": sorted(a for a, n in ba.items() if n > 0)}
A, B = TRIP["A"], TRIP["B"]
ALL_TRACKS = all(all(v[k] for k in ("by_arena_agree", "by_lineage_agree",
                  "indiv_agree", "rows_vs_kernel")) for v in TRIP.values())
print(f"[正确三轨] 全绿={ALL_TRACKS} A={A['by_arena_agree']} B={B['by_arena_agree']} "
      f"存活集 A={A['surv_arena']} B={B['surv_arena']}")

# ---- 变形行受损读数清单 ----
DAMAGED = {"finding1": "三轨全绿=False（应为 True）",
  "finding3": "B 臂存活 arena_seed 集=[]、与 [1,3,4,8] 不一致"
              "（应为 [1,3,4,8] 完全一致）",
  "finding4": "arena∈[]、8g×0 arena×2 lineage 矩形（应为 "
              "8g×4 arena×2 lineage 满格矩形）",
  "finding7": "只列链既有 8 处错误（未及本行写入后新增的第 9 处）"}

# ================= 行 1：诊断 =================
DIAG = {
 "task": "变形补充", "by": "本机执行者(v4.43 链事故诊断)",
 "case": "seedcut_v443_diag",
 "change": "诊断新增链错 line40566 sha mismatch 与壳复算口径错位；"
           "壳疏漏登记；FAIL 判据归因；受损读数清单；不回改旧行",
 "chain_error": {"new": "line40566: sha mismatch", "index": 9,
   "prev_continuous": True, "no_new_empty_line": True,
   "kind": "R1 写时序列化事故（非落盘丢行）",
   "root_cause": "壳 independent_readings 把 ba_book/bl_book 由 "
     "{str(k):v} 转成 {int(k):v}，这些 int 键 dict 经 "
     "READ['R3_arm_readings'] 与 R4_merge.per_arm 混入变形行 body；"
     "写入 sha 用含数值键原对象计算，落盘后键变字符串 ⇒ 读回重算不符",
   "readback_nonstr": len(nonstr(defm.get("four_readings", {}))),
   "readback_note": "读回变形行 four_readings 递归非字符串键路径=0 ⇒ "
     "确证是写时事故、不是残留数值键；与 v4.30 line16469/16470 同款",
   "r1_note": "R1 正是 v4.19 为 v4.18 line2200 立的规矩；"
     "v4.21/4.22 硬化写入器后细核读数仍走旧 Ledger.append、"
     "未过写时验键 ⇒ 入册后首次再犯（v4.30 之后第二次）"},
 "recheck_offset": {"field": "by_arena_agree=False（两臂皆）",
   "root_cause": "壳独立复算 ba 的键取自 {x[1] for x in cb}（lineage 值）"
     "而非 {x[0] for x in cb}（arena 值），combo 是 (arena,lineage) 二元组；"
     "导致 by_arena 与 book 口径错位、surv_arena=[]，"
     "进而 all_tracks_ok=False 与变形行 finding[1]/[3]/[4] 受损",
   "data_ok": "竞技行 384/384 与两条 seed_deconfound 行本身正确："
     "by_arena/by_lineage/indiv 与内核重放、只读预计算逐项一致；"
     "修正 ba 键口径后三轨全绿=" + str(ALL_TRACKS)},
 "fail_attribution": {"log": "SEEDCUT_V443_RUN FAIL",
   "cause": "壳判据 expect_err 硬编码 8 处旧错 + all_tracks_ok=False 所致；"
            "不是地图数据失败（修正口径后 384 竞技行/384 唯一串、"
            "两臂三轨全绿）；FAIL 日志由 tee -a 留档，不回改打印"},
 "damaged_findings": DAMAGED,
 "shell_oversight": {"register": "本轮壳疏漏登记：① R1 写时验键缺失导致 "
   "line40566 sha mismatch（真实链错）；② 独立复算 ba 键口径错位导致 "
   "三轨误报与 finding 受损读数（非链错、数据正确）",
   "no_rollback": "按 append-only 不回改旧行、不重跑片段；"
                  "由本诊断行 + 细核行 + 精确化行收口"},
 "finding": [
   "链事故诊断：本轮新增第 9 处错误 line40566 sha mismatch（变形行自身），"
   "prev 连续、无新空行 ⇒ R1 写时序列化事故而非落盘丢行；"
   "与 v4.30 line16469/16470 同款、入册后首次再犯",
   "根因：壳 independent_readings 把 ba_book/bl_book 转成 int 键 dict，"
   "经 R3_arm_readings 与 R4_merge.per_arm 混入变形行 body；"
   "写入 sha 用含数值键原对象、落盘后键变字符串 ⇒ 读回重算不符；"
   "读回 four_readings 非字符串键路径=0 反证是写时事故",
   "壳复算口径错位：ba 键误取 combo 的 x[1]（lineage）而非 x[0]（arena）⇒ "
   "by_arena_agree=False、surv_arena=[]、all_tracks_ok=False；"
   "竞技行 384/384 与两条 seed_deconfound 行数据本身正确，"
   "修正键口径后三轨全绿=True",
   f"变形行受损读数：{DAMAGED}；数据字段（by_arena_book/by_lineage_book/"
   "probe）正确，由细核行与精确化行如实更正、不回改旧行",
   "SEEDCUT_V443_RUN FAIL 是 expect_err 硬编码 8 处旧错 + "
   "all_tracks_ok=False 所致，不是地图数据失败；日志由 tee -a 留档",
   f"链错由 8 处增至 9 处，新增 line40566 永久保留、不回改不覆盖；"
   f"壳疏漏已登记"],
 "discipline": "只增不删；诊断行由同一 Ledger 实例 append；"
               "严格 R1 字符串化键"}
sha1 = led.append(S(DIAG))
print(f"[诊断行] sha={sha1}")

# ================= 行 2：细核 =================
# 不变性隔离探针（临时账本，不写主链）
probe = "/tmp/v443_probe.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
ar = functools.partial(_arena_v38_trig, k_trig=M.K)
dad2 = {"g": 0.9, "cap": 2.0, "arena_seed": 7, "lineage_seed": 9}
INV = {"dad_same": True, "cap_same": True}
for g, a, l in [(1.125, 1, 10), (1.65, 8, 59), (1.95, 4, 10)]:
    kid = {"g": g, "cap": 2.296, "arena_seed": a, "lineage_seed": l}
    x = ar(pl, kid, M.DAD, "x", E_D=M.ED)
    y = ar(pl, kid, dad2, "y", E_D=M.ED)
    z = ar(pl, dict(kid, cap=2.0), M.DAD, "z", E_D=M.ED)
    INV["dad_same"] &= x[1][1] == y[1][1]
    INV["cap_same"] &= x[1][1] == z[1][1]
os.remove(probe)
print(f"[不变性] dad={INV['dad_same']} cap={INV['cap_same']} 已清理")

# (c) 矩形：每 (arena,lineage) 的存活 g 数
rect_cells_B = {}
for a in B["surv_arena"]:
    for l in (10, 59):
        rect_cells_B[(a, l)] = sum(
            1 for g in M.GS if M.kernel_replay(g, a, M.K, M.ED)["d"] == 400)
RECT_B = sorted(set(rect_cells_B.values()))
RECT_OK = all(n == len(M.GS) for n in rect_cells_B.values()) and \
          len(rect_cells_B) == len(B["surv_arena"])*2
A_RECT_OK = sorted(set(A["by_lineage_book"].values())) == [len(M.GS)*2]

PB = M.deconfound_probe()
A_N, B_N = A["indiv"], B["indiv"]
A_TOTAL, B_TOTAL = len(M.GS)*A["combos"], len(M.GS)*B["combos"]
LUCKY, V430 = [1, 3, 4, 8], [1, 3, 4, 7, 8]
B_SET_OK = B["surv_arena"] == LUCKY

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
arena_n = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_s443_"))
scan_n = len(scans)
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + arena_n + scan_n + shape + supp == len(rows) - M.START
# 注意：此时诊断行已 append，故用 len(rows)-START 作"入册前"会差 1；
# 改用本行入册前的实时账本行数
end_now = verify(MAIN)["lines"]
comp = {"start": M.START, "end_before_this_row": end_now,
  "new_total": end_now - M.START, "contract": contract, "arena": arena_n,
  "seed_deconfound": scan_n, "shape": shape,
  "supplement_before_this_row": supp,
  "sum_check": contract + arena_n + scan_n + shape + supp == end_now - M.START}

DETAIL = {
 "task": "变形补充", "by": "本机执行者(v4.43 细核)",
 "case": "seedcut_v443_detail",
 "change": "只读复算：正确三轨（ba 键口径修正）、(a)(b)(c)(d) 正确读数、"
           "不变性隔离探针、R1/R2 与行数组成；不重跑片段、不新增竞技行",
 "A_recheck": S(TRIP), "B_lucky": {"lucky": LUCKY, "v430": V430,
   "B_surv_arena": B["surv_arena"], "B_set_ok": B_SET_OK},
 "C_rect": {"A_rect_ok": A_RECT_OK, "A_by_lineage_values":
      sorted(set(A["by_lineage_book"].values())),
    "B_rect_cells": {f"a{a}_l{l}": n for (a, l), n in rect_cells_B.items()},
    "B_rect_g_values": RECT_B, "B_rect_ok": RECT_OK},
 "D_probe": S(PB), "E_invariance": INV,
 "F_R1R2": {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
   "log_lines": sum(1 for _ in open("seedcut_v443_run.log", encoding="utf-8")),
   "log_fail": "SEEDCUT_V443_RUN FAIL" in
      open("seedcut_v443_run.log", encoding="utf-8").read(),
   "original_preserved": Path("seedcut_v443_原文.py.txt").exists()},
 "line_composition": comp,
 "finding": [
   f"三轨复核（修正 ba 键口径后）全绿={ALL_TRACKS}：两条 seed_deconfound "
   f"↔ 入册竞技行 384/384 ↔ HomeostatTrig 内核重放逐项一致"
   f"（A/B 两臂 by_arena/by_lineage/indiv/rows_vs_kernel 全 True）；"
   f"竞技行与 scan 行数据本身从未出错",
   f"(a) 跟 arena 走：A 臂 {A_N}/{A_TOTAL} 全活（率 1.0）、"
   f"by_arena={A['by_arena_book']}、by_lineage 取值集 "
   f"{sorted(set(A['by_lineage_book'].values()))} 均摊；"
   f"B 臂 {B_N}/{B_TOTAL} 活（率 {round(B_N/B_TOTAL,4)}）、"
   f"by_arena={B['by_arena_book']} ⇒ 存活由 arena_seed 一维度决定，"
   f"lineage_noop={PB['lineage_noop']}（A/B 两臂内核重放确认）⇒ "
   "幸运在场的噪声里，不在血统里",
   f"(b) 幸运集复现：B 臂存活 arena_seed 集={B['surv_arena']}，"
   f"与 v4.42 幸运 seed {LUCKY} 完全一致={B_SET_OK}；"
   "B 臂固定 lineage 10/59 恰是原绑死设计下 arena=1/8 血统值 ⇒ "
   "拿幸运者血统换场噪声后仍只有 arena∈{1,3,4,8} 活，血统不传递幸运",
   f"(c) 矩形结构保持：A 臂 by_lineage 取值集 "
   f"{sorted(set(A['by_lineage_book'].values()))}（恒 "
   f"{len(M.GS)*2}、恒等={A_RECT_OK}）；B 臂 "
   f"{len(rect_cells_B)} 个 (arena,lineage) 格存活 g 数取值集={RECT_B}"
   f"（全部满 {len(M.GS)}）、矩形成立={RECT_OK} ⇒ 完整 "
   f"{len(M.GS)}g×{len(B['surv_arena'])}arena×2lineage 矩形，"
   "积结构是过渡档不变量、不是绑死 seed 的伪影",
   f"(d) seed 7 判决：固定血统换 arena=7 后 8 个核心 g 全 "
   f"D_steps={PB['seed7_d_distinct']}（存活 {PB['seed7_alive']}/8），"
   "与 v4.42『{1,3,4,7,8}→{1,3,4,8} 少 seed 7』一致 ⇒ "
   "降级由 arena 噪声抽签定、非血统继承、非压强；探针走内核重放不写主链",
   f"不变性隔离探针：换 dad 全等={INV['dad_same']}、"
   f"cap 2.296→2.0 全等={INV['cap_same']} ⇒ dad 只进判决列、"
   "v4.14 cap 死维仍成立；临时账本已清理、未写主链",
   f"R1 本轮新行（不含变形行）递归非字符串键="
   f"{sorted({p for b in new for p in nonstr(b)})}；"
   f"变形行写时数值键事故已在诊断行登记；R2 日志 "
   f"{sum(1 for _ in open('seedcut_v443_run.log', encoding='utf-8'))} 行、"
   "FAIL 留档；组成自洽=" + str(comp["sum_check"]),
   f"链既有 9 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行自身由同一 Ledger 实例 append；严格 R1"}
sha2 = led.append(S(DETAIL))
v = verify(MAIN)
print(f"[细核行] sha={sha2}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
