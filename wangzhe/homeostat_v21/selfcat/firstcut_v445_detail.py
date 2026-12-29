#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.45 收口：诊断行（FAIL 归因 + 壳疏漏登记 + 轨3 口径修正）+
细核行（修正后三轨 + 四问正确读数 + R1/R2 + 行数组成）。
只据已入册行 + 内核重放只读复算；不重跑片段、零竞技行、不回改旧行。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import firstcut_v445_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
cen = [b for b in new if b.get("case") == "first4_lottery"][-1]
print(f"[收口] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条")

def nonstr(x, p=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(p + "." + repr(k))
            bad += nonstr(v, p + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x): bad += nonstr(v, p + "[%d]" % i)
    return bad

R = M.independent_readings(cen)   # 修正 kernel_traj 后重跑
SEP, BR, OFF, XG = R["separability"], R["breach"], R["offset"], R["cross_g"]
ALL_TRACKS = R["census_vs_track2"] and R["census_vs_track3"] and R["track2_vs_track3"]
print(f"[修正后三轨] 全绿={ALL_TRACKS}")

# ================= 行 1：诊断 =================
DIAG = {"task": "变形补充", "by": "本机执行者(v4.45 壳疏漏诊断)",
 "case": "firstcut_v445_diag",
 "change": "诊断 FIRSTCUT_V445_RUN FAIL 归因、轨 3 探针 r_t 口径修正、"
   "壳疏漏登记；不回改旧行、不重跑片段",
 "fail_attribution": {"log": "FIRSTCUT_V445_RUN FAIL",
   "cause": "壳轨 3（HomeostatTrig 内核对象重放）把 r_t 记成了 step 之后的 "
     "h.r（重选后 r+=1），而片段/轨 2 的 r_t 记的是「该步判断用的 r」"
     "（重选前）；导致 census↔kernel=False、traj2↔kernel=False、"
     "all_tracks_ok=False，进而 FAIL",
   "data_ok": "e_t 与 S_t 三轨逐项完全一致（36 对 × 前 4 步全等）；"
     "仅 r_t 口径差，死签 r4 轨 2=[0,1,2,3] vs 轨 3=[1,2,3,3]；"
     "census 行与轨 2 数据从未出错",
   "fix": "kernel_traj 改为在 h.step() 前取 r_before=h.r 记录；"
     "修正后 census↔traj2 / census↔kernel / traj2↔kernel 全 True",
   "kind": "壳复算探针口径错位（非链错、非落盘丢行、非竞技数据失败）"},
 "shell_oversight": {"register": "本轮壳疏漏登记：轨 3 探针 r_t 记成 step 后 "
   "r、与片段『判断前 r』口径错位 ⇒ 三轨误报与 FAIL；"
   "不新增链错、不回改账本旧行、不重跑片段",
   "no_rollback": "按 append-only 由本诊断行 + 细核行 + 精确化行收口",
   "r1_ok": "严格 R1 字符串化键生效、本轮新行递归非字符串键="
     + str(sorted({p for b in new for p in nonstr(b)}))},
 "damaged_findings": {"finding1": "三轨全绿=False（修正后应为 True）",
   "finding1b": "census↔kernel=False、traj2↔kernel=False（修正后全 True）"},
 "finding": [
   "FIRSTCUT_V445_RUN FAIL 是壳轨 3 探针口径错位所致：内核对象重放把 r_t "
   "记成 step 后的 h.r（重选后 r+=1），而片段/轨 2 的 r_t 是『该步判断用的 r』",
   "e_t 与 S_t 三轨逐项完全一致（36 对前 4 步全等）；仅死签 r4 口径差 "
   "轨2=[0,1,2,3] vs 轨3=[1,2,3,3]；census 行与轨 2 数据从未出错，"
   "不是地图数据失败、不是链错、不是落盘丢行",
   "修正：kernel_traj 在 h.step() 前取 r_before=h.r 记录；修正后 "
   "census↔traj2 / census↔kernel / traj2↔kernel 全 True；"
   "FAIL 日志由 tee -a 留档、不回改打印",
   f"变形行受损读数：三轨全绿=False（应为 True）、"
   f"census↔kernel/traj2↔kernel=False（应为 True）；"
   f"数据字段（per_pair/separability/breach/offset/cross_g）正确，"
   f"由细核行与精确化行如实更正、不回改旧行",
   f"链错仍 9 处、无新增={verify(MAIN)['errors']}；永久保留、不回改不覆盖；"
   "壳疏漏已登记"],
 "discipline": "只增不删；诊断行由同一 Ledger 实例 append；严格 R1"}
sha1 = led.append(M.S(DIAG))
print(f"[诊断行] sha={sha1}")

# ================= 行 2：细核 =================
# (b) 补充：死签 4 步后 departure 的精确 r 序列与 S 末位
DEAD_R4 = BR["dead_r4"]; LUCK_R4 = BR["lucky_r4"]
DETAIL = {"task": "变形补充", "by": "本机执行者(v4.45 细核)",
 "case": "firstcut_v445_detail",
 "change": "只读复算：修正后三轨、(a) 首步阈值门、(b) 分岔步窗与 S 轨迹、"
   "(c) 零噪声漂移与临界抵消、(d) 跨 g 一致性、R1/R2 与行数组成；"
   "不重跑片段、零竞技行",
 "A_recheck": {"census_vs_track2": R["census_vs_track2"],
   "census_vs_track3": R["census_vs_track3"],
   "track2_vs_track3": R["track2_vs_track3"],
   "all_tracks": ALL_TRACKS,
   "zero_new_arena": sum(1 for b in new
      if str(b.get("case", "")).startswith("arena2_")) == 0,
   "per_pair_n": len(cen["per_pair"])},
 "B_firststep": M.S({"first_step": R["first_step"], "separability": SEP}),
 "C_breach": M.S(BR), "D_offset": M.S(OFF), "E_cross_g": M.S(XG),
 "F_R1R2": {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
   "log_lines": sum(1 for _ in open("firstcut_v445_run.log", encoding="utf-8")),
   "log_fail": "FIRSTCUT_V445_RUN FAIL" in
      open("firstcut_v445_run.log", encoding="utf-8").read(),
   "original_preserved": Path("firstcut_v445_原文.py.txt").exists()},
 "line_composition": {"start": M.START,
   "end_before_this_row": verify(MAIN)["lines"],
   "contract": sum(1 for b in new if b.get("task") == "契约"),
   "census": sum(1 for b in new if b.get("case") == "first4_lottery"),
   "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
   "shape": sum(1 for b in new if b.get("task") == "变形"),
   "supplement": sum(1 for b in new if b.get("task") == "变形补充")},
 "finding": [
   f"修正后三轨复核全绿={ALL_TRACKS}：入册 per_pair ↔ 壳侧独立 traj_fn ↔ "
   f"HomeostatTrig 内核对象重放逐项一致（e_t/S_t/r_t/breach 全等）；"
   f"{len(cen['per_pair'])} 对前 30 步轨迹、零竞技行="
   f"{sum(1 for b in new if str(b.get('case','')).startswith('arena2_'))==0}",
   f"(a) 首步阈值门：S0=0 ⇒ u=0 ⇒ S1=e_t 与 g 无关；幸运 e1 范围 "
   f"{SEP['lucky_e1_range']} 全 < 阈 {M.THR}、死签 {SEP['dead_e1_range']} "
   f"全 > 阈，严格可分={SEP['strictly_separable_by_thr']}；临界噪声="
   f"{SEP['crit_noise']:.6f}，幸运 noise1={SEP['lucky_noise1']} 全 < 临界、"
   f"死签 noise1={SEP['dead_noise1']} 全 > 临界 ⇒ "
   "幸运签与漂移反向且负得足够跨 −0.02，可分性藏在首步单点门",
   f"(b) 分岔步窗=第 1 步：死签 breach 全 0={BR['dead_all_step0']}、"
   f"r4={DEAD_R4}（首步 r:0→1 重选消耗 rng、第 4 步 r=3 departure）；"
   f"幸运 breach 全 None={BR['lucky_all_none']}、r4={LUCK_R4}、"
   "前 30 步全在带内；幸运 S4 末位=" + str(BR["lucky_S4_end"]),
   f"(c) 零噪声前 4 步漂移={OFF['zero_S4']}（3 g 一致：首步 0.72 已越阈）、"
   f"差分={OFF['zero_diffs']}；幸运首步抵消比="
   f"{OFF['lucky_first_offset_ratio']}（3.6%~5.1%）、距阈余量="
   f"{OFF['lucky_first_gap_to_thr']} ⇒ 临界抵消：约 −0.02 负噪声把 e1 "
   "从 0.72 压到 0.7 以下即避开重选、保住原 g 回拉",
   f"(d) 幸运首步 e1 跨 3 个 g 逐字相同={XG['first_e1_g_independent']}；"
   f"后续 S4 末位随 g 变={XG['s4_end_g_dependent']} ⇒ "
   "分岔纯由首步噪声定、g 只决定分岔后回拉深度",
   f"R1 本轮新行递归非字符串键={sorted({p for b in new for p in nonstr(b)})}；"
   f"R2 日志 {sum(1 for _ in open('firstcut_v445_run.log', encoding='utf-8'))} "
   "行、FAIL 留档；原文保留=" +
   str(Path("firstcut_v445_原文.py.txt").exists()),
   f"链既有 9 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行自身由同一 Ledger 实例 append；严格 R1"}
sha2 = led.append(M.S(DETAIL))
v = verify(MAIN)
print(f"[细核行] sha={sha2}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
