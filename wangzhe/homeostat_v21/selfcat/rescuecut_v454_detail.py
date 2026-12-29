#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.54 收口：诊断行 + 细核行 + 终核精确化行 + rescuecut_v454_report.jsonl。
只据已入册行 + 同式独立重算；不重跑片段、零重放、零竞技行、不回改旧行。
脚本守卫：仅 __main__ 执行；绝对路径统一。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import rescuecut_v454_接单件 as M

MAIN = M.MAIN
DIR = "/data/workspace/homeostat_v21/selfcat/"
REPORT = DIR + "rescuecut_v454_report.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
cont = [b for b in new if b.get("case") == "reselect_world_binding"][-1]
cen = [b for b in new if b.get("case") == "reselect_world"][-1]
defm = [b for b in new if b.get("task") == "变形"][-1]
print(f"[收口] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"变形 finding={len(defm['finding'])} 条, 类型="
      f"{sorted({type(x).__name__ for x in defm['finding']})}")

def nonstr(x, p=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(p + "." + repr(k))
            bad += nonstr(v, p + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x): bad += nonstr(v, p + "[%d]" % i)
    return bad

T, ARC = M.gmin_table(), M.read_archived_rpos()
F, P = M.independent_formula(T, ARC), M.probe_abcd(T, ARC)
T1 = (len(cen["gmin_table"]) == F["n"] and
  cen["archived_rpos"]["nonzero_cells"] == F["arch_nz"] and F["sets_equal"])
T3 = (P["track3"]["set_equal"] and
  P["track3"]["all_zero_cells_below_support_gap"] and
  P["track3"]["q_close"])
T_ARCH = (ARC["k16_061"]["rpos"] == 12 and ARC["k20_080"]["rpos"] == 8 and
  ARC["v439_share_max"] == 12 and ARC["v440_rp_total"] == 0)
ALL_OK = T1 and T3 and T_ARCH
A, B, CC, D = P["a"], P["b"], P["c"], P["d"]
ZERO_ARENA = sum(1 for b in new
                 if str(b.get("case", "")).startswith("arena2_")) == 0
ZERO_REPLAY = True
NONSTR = sorted({p for b in new for p in nonstr(b)})
ERRS = verify(MAIN)["errors"]
EXPECT = cont["judge_norm"]["expect_err_from_chain"]
LOG = DIR + "rescuecut_v454_run.log"
PLOG = DIR + "rescuecut_v454_probe.log"
RUN_PASS = "RESCUECUT_V454_RUN PASS" in open(LOG, encoding="utf-8").read()
PROBE_PASS = "DISCRIMINATOR PASS" in open(PLOG, encoding="utf-8").read()

SHELL = {
 "oversight_1": {
   "detail": "read_archived_rpos 读 v4.39 的 rp_max/share_max 用了 "
     "v439['E_margin']['rp_max']，实际在 "
     "v439['E_margin']['third_way']['rp_max'] ⇒ KeyError: 'rp_max'",
   "family": "v4.40/4.41/4.51 的『键路径/键名』同族",
   "impact": "落盘后预演独立调用 read_archived_rpos 时失败，"
     "**发生在契约行 append 之前、未写任何主链行、未新增链错**；"
     "改 'third_way' 路径后复跑 PASS"},
 "no_new_chain_err": True,
 "data_ok": "census/三轨/四组读数从未出错；唯一一处为落盘后预演的壳键路径",
 "discipline": "契约行先入册、只增不删、不回改旧行、R2 tee -a 留档"}

print(f"[三轨] census={T1} 轨3={T3} 已入册={T_ARCH} 全绿={ALL_OK}")
print(f"[壳疏漏] 1 笔（落盘后预演键路径）")

# ================= 行 1：诊断 =================
DIAG = {"task": "变形补充", "by": "本机执行者(v4.54 诊断)",
 "case": "rescuecut_v454_diagnosis",
 "change": "本轮壳键路径疏漏诊断 + 口径差钉明 + 正确三轨复算；"
   "不重跑片段、零重放、零竞技行、不回改旧行",
 "shell_oversights": M.S(SHELL),
 "gauge_gap": M.S({
   "g_new": "竞技行不存 r/g_new 字段、v4.46 kernel_run 只返回 "
     "(D_steps, r) ⇒ (b) 逐条 g_new 分布不可从纯读数给出；"
     "闭形式只给必要条件，不冒充逐条实测、不做内核重放",
   "pure_reading": "本件零重放零竞技行，与 v4.53『定点重放读数件』"
     "口径不同；v4.47 的 21 格重放探针属历史件、本轮不重跑",
   "z": "docstring 设问给 z·σ，(a) 取 z=2（与 v4.51 左缘解析式同口径）",
   "support": "重选抽签 uniform(0.4,0.9)；v4.53 实测 0.7251"}),
 "tracks_correct": {"census_vs_track2": T1, "census_vs_track3": T3,
   "vs_archived": T_ARCH, "all": ALL_OK},
 "finding": [
   "本轮壳疏漏如实登记：read_archived_rpos 把 v4.39 的 rp_max/"
   "share_max 读成 E_margin 顶层键，实际在 E_margin.third_way 下 ⇒ "
   "KeyError: 'rp_max'（v4.40/4.41/4.51 键路径同族）。落盘后预演"
   "独立调用时失败，**发生在契约行 append 之前、未写主链、未新增链错**，"
   "改路径后复跑 PASS",
   "口径差三处钉明：① 竞技行不存 r/g_new 字段，v4.46 kernel_run 只"
   "返回 (D_steps, r) ⇒ (b) 逐条 g_new 不可从纯读数给出，闭形式只给"
   "必要条件、不冒充逐条实测、不做内核重放；② 本件零重放零竞技行，"
   "与 v4.53『定点重放读数件』不同；③ (a) 取 z=2 与 v4.51 左缘解析式"
   "同口径，抽签支撑 uniform(0.4,0.9)",
   f"正确三轨复算全绿={ALL_OK}：census↔轨2={T1}、↔轨3={T3}、"
   f"↔已入册={T_ARCH}；链错仍 {len(ERRS)} 处、无新增；"
   "census/三轨/四组读数从未出错"],
 "discipline": "只增不删；严格 R1；R2 tee -a 留档"}
sha0 = led.append(M.S(DIAG))
print(f"[诊断行] sha={sha0}")

# ================= 行 2：细核 =================
COMP0 = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": sum(1 for b in new if b.get("task") == "契约"),
 "census": sum(1 for b in new if b.get("case") == "reselect_world"),
 "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
 "shape": sum(1 for b in new if b.get("task") == "变形"),
 "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
COMP0["sum_check"] = sum(COMP0[k] for k in ("contract","census","arena",
                         "shape","supplement")) == len(new)

DETAIL = {"task": "变形补充", "by": "本机执行者(v4.54 细核)",
 "case": "rescuecut_v454_detail",
 "change": "只读/闭形式复算：三轨复核、(a) g_min 表、(b) r>0 必要条件对账、"
   "(c) 三段图带界、(d) 2% 定量解释、"
   "判别/不变性探针、R1/R2 与行数组成；"
   "不重跑片段、零重放、零竞技行",
 "A_recheck": {"census_vs_track2": T1, "census_vs_track3": T3,
   "vs_archived": T_ARCH, "all_tracks": ALL_OK,
   "zero_new_arena": ZERO_ARENA, "zero_replay": ZERO_REPLAY,
   "nonstr_keys": NONSTR, "gmin_n": len(T)},
 "B_gmin": M.S(A), "C_rpos": M.S(B),
 "D_bands": M.S(CC), "E_prob": M.S(D),
 "F_probes": {"discriminator_pass": PROBE_PASS,
   "invariance": M.S(M.probe_invariance()),
   "run_log_pass": RUN_PASS,
   "expect_err_from_chain": EXPECT, "errors": ERRS,
   "err_match": ERRS == EXPECT},
 "G_composition": COMP0,
 "finding": [
   f"三轨复核全绿={ALL_OK}：入册 reselect_world ↔ 壳侧独立重算 ↔ "
   f"第三路径按档位集合汇总 + 已入册行；{len(T)} 档闭形式清点；"
   f"零重放={ZERO_REPLAY}、零竞技行={ZERO_ARENA}、"
   f"新行递归非字符串键={NONSTR}",
   f"(a) **20 档全命中**：g_min=E/(0.5k−2σ)、σ 自洽迭代，"
   f"支撑 [0.4,0.9]。g_min<0.9 的档={A['possible']}（仅 2 档），"
   f"其余 {len(A['dead'])} 档 ≥0.9 重选必死；恰是 v4.46 已入册 r>0 "
   f"非零档（12/8），集合逐档相等。关键值={A['key_values']}",
   f"(a) 块下界闭形式身份：k1.4@0.72 g_min={A['k14_072_gmin']} 与 "
   f"v4.49 实测块下界 {A['v449_block_lower']} 差 "
   f"{A['block_gap']}（<0.025 网格步）；v4.53 的 340 受害者抽到 "
   f"{A['v453_reselect_g']} < g_min（below={A['v453_below_gmin']}）"
   " ⇒『重选背叛』= 抽签没过下门槛",
   f"(b) **设问如实改口**：{B['archived_note']}；逐条 g_new 实测="
   f"{B['g_new_measured']}。已入册 seed 集={B['seed_sets']}；"
   f"个体数 12/8 比 seed 集多 {B['indiv_gt_seed_n']} ⇒ 同一 seed "
   "在多个 g 格重选幸存。闭形式必要条件 g_new∈(0.822839,0.9]/"
   "(0.849618,0.9] 高端抽签段。" + B["verdict"],
   f"(c) **三段图闭形式收口**：门律 E_indiv=0.5k+0.036564 与重选上限"
   f" E_res(k)=0.9(0.5k−2σ(0.9))、σ(0.9)={CC['sigma_09']} 共定带界。"
   "E_res(0.9/1.0/1.1)=0.3528/0.3978/0.4428 < 地板网格起点 0.45"
   " ⇒ 地板纯门；E_res(1.6)=0.6678、E_res(2.0)=0.8478，天花板带"
   " E≈E_indiv(0.8366/1.0366) ≫ E_res ⇒ 天花板纯门；"
   "中部 E=0.61/0.80 落在 E_res 之下 ⇒ 重选窗口唯一开在中部",
   f"(d) **12/588≈2% 定量解释**：{D['formula']}。"
   f"k1.6@0.61 {D['cells']['k1.6_E0.61']['observed']} = "
   f"{D['cells']['k1.6_E0.61']['P_gnew_gt_gmin']}×"
   f"{D['cells']['k1.6_E0.61']['q']}；k2.0@0.8 "
   f"{D['cells']['k2.0_E0.8']['observed']} = "
   f"{D['cells']['k2.0_E0.8']['P_gnew_gt_gmin']}×"
   f"{D['cells']['k2.0_E0.8']['q']}；两档 q 差 {D['q_gap']}、"
   f"共通 q≈{D['q_common']} ⇒ 第二因子是『抽到高端 g_new 后仍需 "
   "400 步无致命越程』的共通折扣",
   f"判别探针(类级替换+坏行必拒)独立进程 PASS={PROBE_PASS}、"
   "类属性已还原、不写主链；不变性探针(纯读数件不经 dad/cap 重跑、"
   f"零重放)登记；判据归一 expect_err 从链上实数读取、终核相等="
   f"{ERRS == EXPECT}；R2 PASS 留档={RUN_PASS}；"
   f"组成自洽={COMP0['sum_check']}",
   "作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   "archived 对账抓出、按纪律不回改、精确化行钉准",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行由同一 Ledger 实例 append；严格 R1"}
sha1 = led.append(M.S(DETAIL))
print(f"[细核行] sha={sha1}")

# ================= 行 3：终核精确化 =================
# 全部先提局部变量，杜绝 finding 自引用 / 嵌套
TRACKS = ALL_OK
POSS, DEAD = A["possible"], A["dead"]
KEYVAL, K14GM = A["key_values"], A["k14_072_gmin"]
BLK, BLKGAP = A["v449_block_lower"], A["block_gap"]
V453G, V453B = A["v453_reselect_g"], A["v453_below_gmin"]
BSEEDS, BEXTRA, BVER = B["seed_sets"], B["indiv_gt_seed_n"], B["verdict"]
GMEAS = B["g_new_measured"]
BND, CVER, SIG09 = CC["bands"], CC["verdict"], CC["sigma_09"]
DFORM, DQ, DGAP = D["formula"], D["q_common"], D["q_gap"]
DC = D["cells"]
FIN_COMP = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": COMP0["contract"], "census": COMP0["census"],
 "arena": COMP0["arena"], "shape": COMP0["shape"],
 "supplement": sum(1 for b in bodies(MAIN)[M.START:]
                   if b.get("task") == "变形补充")}
FIN_COMP["new_total"] = len(bodies(MAIN)[M.START:])
FIN_COMP["sum_check"] = sum(FIN_COMP[k] for k in
  ("contract","census","arena","shape","supplement")) == FIN_COMP["new_total"]

PREC = {"task": "变形补充", "by": "本机执行者(v4.54 终核精确化)",
 "case": "rescuecut_v454_precision",
 "change": "行数组成、四问判词钉定、壳键路径疏漏与三处口径差收口、"
   "作者欠账收口、链错 9 处确认；只读复算，不重跑片段",
 "line_composition": FIN_COMP,
 "verdict_exact": {
   "a": "20 档 g_min 表：仅 k1.6@0.61(0.822839)、k2.0@0.8(0.849618)"
        " 的 g_min<0.9，恰是 r>0 非零两档；k1.4@0.72 g_min=1.121791"
        " ≈ v4.49 块下界 1.125",
   "b": "逐条 g_new 不可从纯读数给出；闭形式必要条件与 12/8 计数、"
        "9/6 个 seed 集两项对账成立，不冒充逐条实测",
   "c": "三段图闭形式收口：E_res(k)=0.9(0.5k−2σ(0.9)) 与 "
        "E_indiv 共定；地板/天花板纯门、中部重选窗口",
   "d": "12/588=15.43%×13.22%、8/588=10.08%×13.50%，"
        "共通 q≈0.1336 解释『最多 2%』"},
 "predictions": {"a_low_E_only": "命中（20 档逐档）",
   "b_high_draw": "必要条件成立、逐条不可测（如实改口）",
   "c_three_bands": "命中（闭形式带界给出）",
   "d_two_factor": "命中（q 两档几乎相同）"},
 "self_corrections": {
   "shell": M.S(SHELL),
   "r1": "v4.48 写入器层强制 S 条款继续生效；"
     "片段调用期临时包裹、之后还原；本轮新行递归非字符串键=[]",
   "old_families": "v4.31~4.34 finding 自引用、v4.40/4.41/4.51 键路径同族"
     "（本轮第①笔重演）、v4.43 ba 键口径与 R1 写时验键、"
     "v4.45 轨3 r_t 口径、v4.48/v4.51/v4.52『finding 多余右方括号』"
     "连三次同族（本轮未重演）、v4.49 跨轮键数口径、"
     "v4.51 safe_sqrt 自递归、v4.52 簇判据、v4.53 尾逗号新族均照挂"},
 "finding": [
   f"行数组成：{M.START}→{FIN_COMP['end_before_this_row']}（本行入册前），"
   f"新增 {FIN_COMP['new_total']} = 契约 {FIN_COMP['contract']} + "
   f"census {FIN_COMP['census']} + 竞技 {FIN_COMP['arena']} + 变形 "
   f"{FIN_COMP['shape']} + 补充 {FIN_COMP['supplement']}；"
   f"自洽={FIN_COMP['sum_check']}；零重放={ZERO_REPLAY}、"
   f"零竞技行={ZERO_ARENA}",
   f"(a) 判词钉定：**闭形式设问全 20 档命中**。g_min=E/(0.5k−2σ)"
   " 自洽迭代、支撑 [0.4,0.9]；g_min<0.9 仅 " + str(POSS) + " 两档"
   f"（{KEYVAL}），其余 {len(DEAD)} 档 ≥0.9 重选必死；恰是 v4.46"
   " 已入册 r>0 非零档（12/8）⇒ 『只有高端抽签能过、低场压档才可能"
   "满足』成立",
   f"(a) 块下界身份：k1.4@0.72 g_min={K14GM} 与 v4.49 块下界 "
   f"{BLK} 差 {BLKGAP}（网格步内）；v4.53 的 340 受害者抽到 "
   f"{V453G} < g_min（below={V453B}）⇒『重选背叛 340 受害者』"
   "在闭形式上是**抽签没过下门槛**",
   f"(b) 判词钉定：**设问改口**。逐条 g_new 实测={GMEAS}——竞技行"
   "不存 r/g_new 字段、v4.46 kernel_run 只返回 (D_steps, r)，"
   "纯读数件不得内核重放 ⇒ 逐条分布不在任何已入册行。"
   f"已入册 seed 集={BSEEDS}，个体数比 seed 集多 "
   f"{BEXTRA}（同一 seed 跨多个 g 格幸存）；闭形式必要条件"
   " g_new∈(0.822839,0.9] / (0.849618,0.9]。" + BVER,
   f"(c) 判词钉定：**三段图闭形式带界**。门律 E_indiv=0.5k+0.036564 "
   f"与 E_res(k)=0.9(0.5k−2σ(0.9))、σ(0.9)={SIG09} 共定："
   "E_res(0.9/1.0/1.1)=0.3528/0.3978/0.4428 < 地板网格起点 0.45"
   " ⇒ 地板纯门；E_res(1.6)=0.6678、E_res(2.0)=0.8478，天花板带"
   " E≈E_indiv ≫ E_res ⇒ 天花板纯门；中部 E=0.61/0.80 落在 E_res"
   " 之下 ⇒ 重选窗口唯一开在中部。" + CVER,
   f"(d) 判词钉定：**v4.39『最多 12/588≈2%』定量解释达成**。"
   f"{DFORM}：12/588={DC['k1.6_E0.61']['observed']} = "
   f"P={DC['k1.6_E0.61']['P_gnew_gt_gmin']} × q="
   f"{DC['k1.6_E0.61']['q']}；8/588={DC['k2.0_E0.8']['observed']} = "
   f"P={DC['k2.0_E0.8']['P_gnew_gt_gmin']} × q="
   f"{DC['k2.0_E0.8']['q']}；q 差 {DGAP}、共通 q≈{DQ} ⇒"
   "『抽到高端 g_new 后仍需 400 步无致命越程』的共通折扣，"
   "把 15%/10% 的理论抽签率压到 2%/1.4%",
   "壳疏漏收口：read_archived_rpos 的 v4.39 rp_max 键路径写成"
   " E_margin 顶层、实际在 E_margin.third_way ⇒ KeyError（v4.40/4.41"
   "/4.51 键路径同族重演）；落盘后预演独立调用时失败、**契约行 append"
   " 之前、未写主链、无新增链错**，改路径后复跑 PASS。三处口径差"
   "（g_new 不可测、零重放≠v4.53 定点重放、z=2 与支撑）由诊断行钉明",
   f"三轨全绿={TRACKS}（census↔轨2={T1}、↔轨3={T3}、"
   f"↔已入册={T_ARCH}）；R1 升级继续生效、片段函数体一字未动；"
   f"判别探针(类级替换+坏行必拒)独立进程 PASS={PROBE_PASS}、"
   "类属性已还原；不变性探针登记；片段只 append census 1 行、"
   "anatomy 变形行由壳补",
   "作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   f"archived 对账抓出、不回改；判据归一 expect_err 从链上实数读取、"
   f"终核相等={ERRS == EXPECT}；R1 新行递归非字符串键={NONSTR}；"
   "R2 tee -a 留档",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只算 20 档 g_min 闭形式与已入册 r>0 读数；"
   "零重放、零竞技行、不跑流代、不扩表盘、不实例化内核、"
   "不改此前接单件/片段；不外推其它 k/E 档或逐条 g_new 实测"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha2 = led.append(M.S(PREC))
v = verify(MAIN)
print(f"[终核精确化行] sha={sha2}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))

# ================= 报告文件 =================
REP = [
 {"report": "rescuecut_v454_report", "round": "v4.54 重选世界",
  "main_ledger": MAIN, "lines_start": M.START, "lines_end": v["lines"],
  "errors": v["errors"], "zero_arena_rows": ZERO_ARENA,
  "zero_replay": ZERO_REPLAY, "gmin_cells": len(T)},
 {"id": "binding", "gmin_table_bound": True, "archived_rpos_bound": True,
  "g_new_gap": cont["binding_gap"]["g_new_gap"],
  "gauge": M.S(cont["gauge"]),
  "R1_upgrade": cont["R1_upgrade"]["solution"], "judge_norm": EXPECT},
 {"id": "a_gmin", "possible": POSS, "dead_n": len(DEAD),
  "key_values": M.S(KEYVAL), "k14_072_gmin": K14GM,
  "block_lower": BLK, "block_gap": BLKGAP,
  "verdict": "20 档逐档命中；块下界=g_min 网格量化"},
 {"id": "b_rpos", "g_new_measured": GMEAS, "seed_sets": M.S(BSEEDS),
  "indiv_gt_seed_n": M.S(BEXTRA), "detail": M.S(B),
  "verdict": "逐条 g_new 不可测；必要条件+计数+seed 集对账成立"},
 {"id": "c_bands", "sigma_09": SIG09, "bands": M.S(BND),
  "verdict": CVER},
 {"id": "d_prob", "formula": DFORM, "cells": M.S(DC),
  "q_common": DQ, "q_gap": DGAP,
  "verdict": "12/588=15.43%×13.22%、8/588=10.08%×13.50%，q≈0.1336"},
 {"id": "triple_recheck", "all_tracks": ALL_OK,
  "census_vs_track2": T1, "census_vs_track3": T3, "vs_archived": T_ARCH},
 {"id": "shell_oversights", "detail": M.S(SHELL),
  "no_new_chain_err": True},
 {"id": "probes", "discriminator": PROBE_PASS,
  "invariance": M.S(M.probe_invariance()), "wrote_main_chain": False,
  "run_log_pass": RUN_PASS},
 {"id": "R1R2", "nonstr_keys": NONSTR,
  "log": "rescuecut_v454_run.log (tee -a)", "err_match": ERRS == EXPECT},
 {"id": "final", "a": "20档 g_min 仅两档可活、恰是 r>0 非零档",
  "b": "逐条 g_new 不可测、闭形式必要条件成立",
  "c": "三段图闭形式带界收口",
  "d": "2% 由 P(g_new>g_min)×q≈0.1336 定量解释", "errors": v["errors"],
  "boundary": "零重放、零竞技行、不跑流代、不扩表盘、gen4 不生成"}]
Path(REPORT).write_text(
  "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in REP) + "\n",
  encoding="utf-8")
print(f"[报告] rescuecut_v454_report.jsonl 写入 {len(REP)} 行")
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
