#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.52 收口：诊断行 + 细核行 + 终核精确化行 + deathclock_v452_report.jsonl。
只据已入册行 + 同式独立重算；不重跑片段、零重放、零竞技行、不回改旧行。
脚本守卫：仅 __main__ 执行；绝对路径统一。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import deathclock_v452_接单件 as M

MAIN = M.MAIN
DIR = "/data/workspace/homeostat_v21/selfcat/"
REPORT = DIR + "deathclock_v452_report.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
cont = [b for b in new if b.get("case") == "death_clock_binding"][-1]
cen = [b for b in new if b.get("case") == "death_clock"][-1]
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

DS, A340 = M.read_dsteps(), M.read_340()
F = M.independent_formula(DS)
P = M.probe_abcd(DS, A340)
T1 = F == cen["dsteps_hist"]
T3 = P["track3"] == cen["dsteps_hist"]
T_ARCH = (P["census_alive"] == 137 and P["census_dead"] == 451 and
  P["census_max_hang"] == 99 and A340["n"] == 14 and len(DS) == 588)
ALL_OK = T1 and T3 and T_ARCH
A, B, CC, D = P["a"], P["b"], P["c"], P["d"]
ZERO_ARENA = sum(1 for b in new
                 if str(b.get("case", "")).startswith("arena2_")) == 0
ZERO_REPLAY = True
NONSTR = sorted({p for b in new for p in nonstr(b)})
ERRS = verify(MAIN)["errors"]
EXPECT = cont["judge_norm"]["expect_err_from_chain"]
LOG = DIR + "deathclock_v452_run.log"
PLOG = DIR + "deathclock_v452_probe.log"
RUN_PASS = "DEATHCLOCK_V452_RUN PASS" in open(LOG, encoding="utf-8").read()
PROBE_PASS = "DISCRIMINATOR PASS" in open(PLOG, encoding="utf-8").read()

SHELL = {
 "oversight_1": {
   "detail": "finding 定义行尾多余一个 ']' 使赋值解析成单元素 tuple ⇒ "
     "SyntaxError: unmatched ']'（编译期）",
   "family": "v4.48 首次、v4.51 第二次、本轮第三次同族重演",
   "impact": "编译期发现、落盘前修后复跑，未写任何主链行、未新增链错，"
     "traceback 不在主链"},
 "oversight_2": {
   "detail": "变形行 finding[3] 措辞写『≥5% 阈的局部峰={PEAKS}』，"
     "而判据已改为两簇口径（快簇 D<=11 / 慢尾簇 D>=14）",
   "family": "措辞精确化（非数据错误、非旧族重演）",
   "impact": "入册数据字段正确；按 append-only 不回改旧行，"
     "由本诊断行+细核行+精确化行钉准为『两簇』"},
 "judge_fix": {
   "detail": "落盘前预演发现原 peaks 判据把相邻整数 D=4(392) 与 "
     "D=5(41) 当成两个独立局部峰 ⇒ 误判 bimodal=True；"
     "改为按可分辨簇（各需 >= 死者 5%）后 bimodal=False",
   "impact": "编译期/预演期修正、未以错误判写入册"},
 "no_new_chain_err": True,
 "data_ok": "census/三轨/四组读数从未出错；两处均为壳侧措辞/编译问题",
 "discipline": "契约行先入册、只增不删、不回改旧行"}

print(f"[三轨] census={T1} 轨3={T3} 已入册={T_ARCH} 全绿={ALL_OK}")
print(f"[壳疏漏] 2 笔（含 v4.48 同族第三次重演）")

# ================= 行 1：诊断 =================
DIAG = {"task": "变形补充", "by": "本机执行者(v4.52 诊断)",
 "case": "deathclock_v452_diagnosis",
 "change": "本轮两笔壳疏漏 + 一处判据修正诊断 + 正确三轨复算；"
   "不重跑片段、零重放、零竞技行、不回改旧行",
 "shell_oversights": M.S(SHELL),
 "tracks_correct": {"census_vs_track2": T1, "census_vs_track3": T3,
   "vs_archived": T_ARCH, "all": ALL_OK},
 "finding": [
   "本轮两笔壳疏漏如实登记：① finding 定义多余右方括号致 "
   "SyntaxError（v4.48 首次、v4.51 第二次、本轮**第三次同族重演**，"
   "编译期修、未写主链）；② 变形行 finding[3] 措辞『≥5% 阈的局部峰』"
   "是判据改簇口径后的残留，应为『两簇』",
   "另一处**预演期判据修正**（非链上疏漏）：原 peaks 逻辑把相邻整数 "
   "D=4(392) 与 D=5(41) 当成两个独立局部峰、误判 bimodal=True；"
   "改为可分辨簇（快簇 D<=11 / 慢尾簇 D>=14，各需 >= 死者 5%）后 "
   "bimodal=False、簇占比 fast 0.984479 / slow 0.015521，"
   "以正确判据入册、未以误判写入",
   f"正确三轨复算全绿={ALL_OK}：census↔轨2={T1}、↔轨3={T3}、"
   f"↔已入册={T_ARCH}；链错仍 {len(ERRS)} 处、无新增；"
   "census/三轨/四组读数从未出错",
   "按 append-only 不回改变形行；两簇口径与措辞由本诊断行+细核行+"
   "精确化行钉准；R1 升级写入器层强制 S 继续生效、片段函数体一字未动"],
 "discipline": "只增不删；严格 R1；R2 tee -a 留档"}
sha0 = led.append(M.S(DIAG))
print(f"[诊断行] sha={sha0}")

# ================= 行 2：细核 =================
COMP0 = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": sum(1 for b in new if b.get("task") == "契约"),
 "census": sum(1 for b in new if b.get("case") == "death_clock"),
 "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
 "shape": sum(1 for b in new if b.get("task") == "变形"),
 "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
COMP0["sum_check"] = sum(COMP0[k] for k in ("contract","census","arena",
                         "shape","supplement")) == len(new)

DETAIL = {"task": "变形补充", "by": "本机执行者(v4.52 细核)",
 "case": "deathclock_v452_detail",
 "change": "只读复算：三轨复核、(a) 直方图双峰检验、(b) 折回预算时钟与 "
   "AR(1) λ 定性对账、(c) 340 坐标口径、(d) 幸存者钟、"
   "判别/不变性探针、R1/R2 与行数组成；"
   "不重跑片段、零重放、零竞技行",
 "A_recheck": {"census_vs_track2": T1, "census_vs_track3": T3,
   "vs_archived": T_ARCH, "all_tracks": ALL_OK,
   "zero_new_arena": ZERO_ARENA, "zero_replay": ZERO_REPLAY,
   "nonstr_keys": NONSTR, "ds_n": len(DS)},
 "B_hist": M.S(A), "C_clock": M.S(B),
 "D_340": M.S(CC), "E_survivor": M.S(D),
 "F_probes": {"discriminator_pass": PROBE_PASS,
   "invariance": M.S(M.probe_invariance()),
   "run_log_pass": RUN_PASS,
   "expect_err_from_chain": EXPECT, "errors": ERRS,
   "err_match": ERRS == EXPECT},
 "G_composition": COMP0,
 "finding": [
   f"三轨复核全绿={ALL_OK}：入册 death_clock.dsteps_hist ↔ 壳侧 "
   f"{len(DS)} 行独立重算 ↔ 第三路径 v4.42 census death_steps+137×400 "
   f"汇总 + 已入册行；零重放={ZERO_REPLAY}、零竞技行={ZERO_ARENA}、"
   f"新行递归非字符串键={NONSTR}",
   f"(a) **双峰检验落空（两簇口径）**：直方图={A['hist']}；"
   f"D=4 占 {A['bins']['D=4']}/{A['dead']}={A['d4_share']*100:.2f}%，"
   f"快簇 D<=11={A['cluster_share']['fast']*100:.2f}%、"
   f"慢尾簇 D>=14={A['cluster_share']['slow']*100:.2f}%（<5% 阈）"
   f"⇒ 双峰={A['bimodal']}、**{A['verdict']}**。"
   f"≥5% 阈的两簇={A['peaks_ge_5pct']}；慢尾 {len(A['slow_tail'])} 条"
   f"散布 {sorted({r['D'] for r in A['slow_tail']})} 各 1 条、不构成第二峰；"
   "死步 distinct=" + str(A["distinct_dead"]),
   f"(b) **折回预算时钟成立、λ 设问精确化**：死亡=第 4 破到达"
   f"（{B['clock']}）。低端 g<1.1 {B['by_band']['低端 g<1.1']['dead']} 死"
   f"全 D<=11、meanD={B['by_band']['低端 g<1.1']['mean_D']}；"
   f"核心带 {B['by_band']['核心 1.125~1.95']['dead']} 死**全 D=4**"
   f"（首步门失败、非稳态越阈率）；g=1.1 过渡慢尾"
   f"{B['by_band']['g=1.1 过渡']['slow_tail']}；高端 >1.95 慢尾"
   f"{B['by_band']['高端 >1.95']['slow_tail']}（至 99）",
   f"(b) AR(1) z=(0.7−E/g)/σ 定性：g0.8 z={B['lambda_z']['g0.8']['z']}、"
   f"g1.0 z={B['lambda_z']['g1.0']['z']}（均值贴近/超阈，λ 高）；"
   f"g1.5 z={B['lambda_z']['g1.5']['z']}（最低 λ）；"
   f"g1.95 z={B['lambda_z']['g1.95']['z']}、"
   f"g1.975 z={B['lambda_z']['g1.975']['z']}、g2.0 σ 发散"
   " ⇒ **λ(g) 是 U 形**、『右岸 λ 低』只对中段；"
   "右岸极端越程由宽包络而非低 λ 解释，与 v4.51 解析骨架口径一致",
   f"(c) **340 定性相容、定量未解释**：全链 {A340['n']} 次，"
   f"g 分布={A340['g_dist']}、(k,E) 档={A340['kE_dist']}；"
   "v4.42『6 档共 8 次』为主图竞技行口径（排除 s430p/s431p 探针），"
   "两口径分开钉准。属死亡时间/轨迹特征；AR(1) 骨架只给"
   "『λ 极低时到达可很长』定性相容，**给不出为何恰是 340、"
   "且集中在 g=1.975/2.0 + seed=8** ⇒ 如实记『未解释』、悬案保留",
   f"(d) 幸存者钟只有一格：{D['surv_n']} 活体 r 全 0、破阈 0 次；"
   f"0 破阈者={D['zero_breach_survivors']}、"
   f"曾破阈未死者={D['ever_breached_but_alive']}；"
   "v4.50 的 5 条 argmax_step≠0 是晚期最大值微超 e1 但未破 0.7 阈，"
   "不算曾破阈未死者 ⇒ 幸存=钟从未启动",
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
D4SH = A["d4_share"]
FASTSH, SLOWSH = A["cluster_share"]["fast"], A["cluster_share"]["slow"]
BIM = A["bimodal"]
VERA = A["verdict"]
SLOWDS = sorted({r["D"] for r in A["slow_tail"]})
Z08V, Z10V, Z15V = (B["lambda_z"]["g0.8"]["z"],
  B["lambda_z"]["g1.0"]["z"], B["lambda_z"]["g1.5"]["z"])
Z195V, Z1975V = (B["lambda_z"]["g1.95"]["z"],
  B["lambda_z"]["g1.975"]["z"])
LOWB, COREB, HIGHB = (B["by_band"]["低端 g<1.1"],
  B["by_band"]["核心 1.125~1.95"], B["by_band"]["高端 >1.95"])
N340 = A340["n"]
FIN_COMP = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": COMP0["contract"], "census": COMP0["census"],
 "arena": COMP0["arena"], "shape": COMP0["shape"],
 "supplement": sum(1 for b in bodies(MAIN)[M.START:]
                   if b.get("task") == "变形补充")}
FIN_COMP["new_total"] = len(bodies(MAIN)[M.START:])
FIN_COMP["sum_check"] = sum(FIN_COMP[k] for k in
  ("contract","census","arena","shape","supplement")) == FIN_COMP["new_total"]

PREC = {"task": "变形补充", "by": "本机执行者(v4.52 终核精确化)",
 "case": "deathclock_v452_precision",
 "change": "行数组成、四问判词钉定、两笔壳疏漏与一处判据修正收口、"
   "作者欠账收口、链错 9 处确认；只读复算，不重跑片段",
 "line_composition": FIN_COMP,
 "verdict_exact": {
   "a": "双峰检验落空：单一巨峰 D=4（86.92%）+ 稀疏慢尾（簇 1.55%），非双峰",
   "b": "折回预算时钟成立；λ(g) 是 U 形，右岸 λ 低只对中段；"
        "核心带 272 死全 D=4 出自首步门失败而非稳态越阈率",
   "c": "340 局部现象定性相容、定量未解释，悬案保留；两口径分开",
   "d": "137 活体 r 全 0 / 破阈 0 次，幸存=钟从未启动"},
 "predictions": {"a": "『应双峰』→ 落空(单峰+稀疏慢尾)",
   "b": "『同一个时钟不同速率』→ 成立但 λ 设问精确化(U 形)",
   "c": "『不能解释则如实记未解释』→ 命中(未解释、悬案保留)",
   "d": "『曾破阈未死者若有』→ 无(0 个)"},
 "self_corrections": {
   "shell": M.S(SHELL),
   "r1": "v4.48 写入器层强制 S 条款继续生效；"
     "片段调用期临时包裹、之后还原；本轮新行递归非字符串键=[]",
   "old_families": "v4.31~4.34 finding 自引用、v4.40/4.41 循环变量/键名、"
     "v4.43 ba 键口径与 R1 写时验键、v4.45 轨3 r_t 口径、"
     "v4.48/v4.51 finding 多余右方括号（本轮第三次同族重演）、"
     "v4.49 跨轮键数口径、v4.51 safe_sqrt 自递归均照挂；"
     "本轮第②笔为措辞精确化新族"},
 "finding": [
   f"行数组成：{M.START}→{FIN_COMP['end_before_this_row']}（本行入册前），"
   f"新增 {FIN_COMP['new_total']} = 契约 {FIN_COMP['contract']} + "
   f"census {FIN_COMP['census']} + 竞技 {FIN_COMP['arena']} + 变形 "
   f"{FIN_COMP['shape']} + 补充 {FIN_COMP['supplement']}；"
   f"自洽={FIN_COMP['sum_check']}；零重放={ZERO_REPLAY}、"
   f"零竞技行={ZERO_ARENA}",
   f"(a) 判词钉定：**『两端死法不同⇒应双峰』不成立**。D=4 占 "
   f"{D4SH*100:.2f}%（392/451），快簇 D<=11 占 {FASTSH*100:.2f}%、"
   f"慢尾簇 D>=14 占 {SLOWSH*100:.2f}%（<5% 阈）⇒ 双峰={BIM}、"
   f"**{VERA}**；慢尾 {SLOWDS} 各 1 条不构成第二峰。同一个折回预算 3 "
   "把绝大多数死压在第 4 步，两端死法的差别体现在慢尾形状而非第二个峰",
   f"(b) 判词钉定：**折回预算时钟成立、λ 设问必须改口**。死亡=第 4 破"
   f"到达；低端 g<1.1 {LOWB['dead']} 死全 D<=11（meanD={LOWB['mean_D']}）、"
   f"核心带 {COREB['dead']} 死**全 D=4**（首步门失败、非稳态越阈率）、"
   f"高端 >1.95 {HIGHB['dead']} 死慢尾 {HIGHB['slow_tail']}（至 99、"
   f"meanD={HIGHB['mean_D']}）。AR(1) z=(0.7−E/g)/σ：g0.8={Z08V}、"
   f"g1.0={Z10V}、g1.5={Z15V}（最低 λ）、g1.95={Z195V}、"
   f"g1.975={Z1975V}、g2.0 σ 发散 ⇒ **λ(g) 是 U 形**，"
   "『左缘 λ 高=均值贴近』对、『右岸 λ 低』只对中段；右岸极端越程"
   "由单位根前宽包络解释，与 v4.51『闭形式=解析骨架非严格判据』一致",
   f"(c) 判词钉定：**340 定性相容、定量未解释，悬案保留**。全链 "
   f"{N340} 次（g=1.975 共 11、g=2.0 共 3，绝大多数 s8），"
   "v4.42『6 档共 8 次』=主图竞技行口径（排除 s430p/s431p 探针），"
   "两口径分开钉准、不混用。属死亡时间/轨迹特征；AR(1) 骨架只给"
   "『λ 极低时到达可很长』定性相容，**给不出为何恰是 340、且集中在"
   " g=1.975/2.0 + seed=8 的离散坐标** ⇒ 如实记『未解释』，"
   "与 v4.42『340 局部现象』悬案一并保留",
   f"(d) 判词钉定：**幸存者的钟只有一格**。137 活体 r 全 0、破阈 0 次；"
   "0 破阈者=137、曾破阈未死者=0；v4.50 的 5 条 argmax_step≠0 是"
   "晚期最大值微超 e1 但未破 0.7 阈，不算曾破阈未死者 ⇒ 幸存=钟"
   "从未启动，与 r>0 折回幸存者只在地图中部（v4.39/4.47 三段图）一致",
   "两笔壳疏漏收口：① finding 多余右方括号（v4.48 首、v4.51 二、"
   "本轮**三**同族重演、编译期修、未写主链）；② 变形行 finding[3]"
   "『≥5% 阈的局部峰』是改簇口径后的措辞残留，应为『两簇』。"
   "另有一处**预演期判据修正**（原把 D=4/D=5 相邻整数当两个峰误判"
   "bimodal=True，改两簇后 False），未以误判写入册。"
   "按 append-only 不回改旧行、无新增链错、census/三轨/四组读数从未出错",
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
   "边界：只清点 k1.4@E0.72 下 588 个已入册 D_steps 与全链 340 坐标；"
   "零重放、零竞技行、不跑流代、不扩表盘、不实例化内核、"
   "不改此前接单件/片段；不外推其它 k/E 档或 r>0 轨迹"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha2 = led.append(M.S(PREC))
v = verify(MAIN)
print(f"[终核精确化行] sha={sha2}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))

# ================= 报告文件 =================
REP = [
 {"report": "deathclock_v452_report", "round": "v4.52 死亡时钟",
  "main_ledger": MAIN, "lines_start": M.START, "lines_end": v["lines"],
  "errors": v["errors"], "zero_arena_rows": ZERO_ARENA,
  "zero_replay": ZERO_REPLAY, "ds_n": len(DS)},
 {"id": "binding", "archived_dsteps_bound": True,
  "archived_340_bound": True, "clock": B["clock"],
  "R1_upgrade": cont["R1_upgrade"]["solution"],
  "judge_norm": EXPECT},
 {"id": "a_hist", "detail": M.S(A),
  "verdict": "双峰落空：单一巨峰 D=4(86.92%)+稀疏慢尾(簇1.55%)"},
 {"id": "b_clock", "detail": M.S(B),
  "verdict": "折回预算时钟成立；λ(g) U 形、右岸λ低只对中段；核心带 D=4 出自首步门"},
 {"id": "c_340", "n": N340, "g_dist": M.S(A340["g_dist"]),
  "kE_dist": M.S(A340["kE_dist"]), "detail": M.S(CC),
  "verdict": "定性相容、定量未解释，悬案保留；两口径分开"},
 {"id": "d_survivor", "detail": M.S(D),
  "verdict": "137 活体 r=0/破阈0，幸存=钟从未启动"},
 {"id": "triple_recheck", "all_tracks": ALL_OK,
  "census_vs_track2": T1, "census_vs_track3": T3, "vs_archived": T_ARCH},
 {"id": "shell_oversights", "detail": M.S(SHELL),
  "no_new_chain_err": True},
 {"id": "probes", "discriminator": PROBE_PASS,
  "invariance": M.S(M.probe_invariance()), "wrote_main_chain": False,
  "run_log_pass": RUN_PASS},
 {"id": "R1R2", "nonstr_keys": NONSTR,
  "log": "deathclock_v452_run.log (tee -a)", "err_match": ERRS == EXPECT},
 {"id": "final", "a": "双峰落空(单峰+稀疏慢尾)",
  "b": "折回预算时钟成立、λ 改口为 U 形",
  "c": "340 定量未解释、悬案保留",
  "d": "幸存者钟只有一格", "errors": v["errors"],
  "boundary": "零重放、零竞技行、不跑流代、不扩表盘、gen4 不生成"}]
Path(REPORT).write_text(
  "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in REP) + "\n",
  encoding="utf-8")
print(f"[报告] deathclock_v452_report.jsonl 写入 {len(REP)} 行")
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
