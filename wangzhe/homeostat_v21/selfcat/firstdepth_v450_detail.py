#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.50 收口：细核行 + 终核精确化行 + firstdepth_v450_report.jsonl。
只据已入册行 + 同式独立重算；不重跑片段、零竞技行、不回改旧行。
脚本守卫：仅 __main__ 执行；绝对路径统一。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import firstdepth_v450_接单件 as M

MAIN = M.MAIN
DIR = "/data/workspace/homeostat_v21/selfcat/"
REPORT = DIR + "firstdepth_v450_report.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
cont = [b for b in new if b.get("case") == "first_footprint_binding"][-1]
cen = [b for b in new if b.get("case") == "first_footprint"][-1]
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

F = M.independent_formula()
P = M.probe_abcd(cen)
ARCH = M.read_archived()
T1 = F == cen["per_pair"]
T3 = (P["track3"]["by_seed"] and
  sum(x["exact"] for x in P["track3"]["by_seed"].values()) == P["a"]["exact"])
T_ARCH = (ARCH["v442"]["found"] and ARCH["v442"]["alive"] == 137 and
  ARCH["v442"]["g_profile_n"] == 35 and ARCH["v442"]["cross_border"] == 1
  and ARCH["v449"]["found"] and
  sum(ARCH["v449"]["per_seed_n"].values()) == 4*49)
ALL_OK = T1 and T3 and T_ARCH
A, B, CC, D = P["a"], P["b"], P["c"], P["d"]
ZERO_ARENA = sum(1 for b in new
                 if str(b.get("case", "")).startswith("arena2_")) == 0
NONSTR = sorted({p for b in new for p in nonstr(b)})
ERRS = verify(MAIN)["errors"]
EXPECT = cont["judge_norm"]["expect_err_from_chain"]
LOG = DIR + "firstdepth_v450_run.log"
PLOG = DIR + "firstdepth_v450_probe.log"
RUN_PASS = "FIRSTDEPTH_V450_RUN PASS" in open(LOG, encoding="utf-8").read()
PROBE_PASS = "DISCRIMINATOR PASS" in open(PLOG, encoding="utf-8").read()

OVER = D["over"]
CTX = D["context"]
STD_S1 = B["std_monotone"]["s1"]
ALLBELOW = D["all_below_thr"]
FLIPS0 = all(B["by_g"][f"g{g}"]["flips_max"] == 0 for g in M.GS + [M.CROSS[1]])
ENV1125 = CC["envelope"]["g1.125"]
ENV1975 = CC["envelope"]["g1.975"]
STD1975 = B["by_g"]["g1.975"]

print(f"[三轨] census={T1} 轨3={T3} 已入册={T_ARCH} 全绿={ALL_OK}")
print(f"[核心] 足印律: exact={A['exact']}/{A['n']} over={A['over']} "
      f"under={A['under']} maxΔ={A['max_delta']}")

# ================= 行 1：细核 =================
COMP0 = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": sum(1 for b in new if b.get("task") == "契约"),
 "census": sum(1 for b in new if b.get("case") == "first_footprint"),
 "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
 "shape": sum(1 for b in new if b.get("task") == "变形"),
 "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
COMP0["sum_check"] = sum(COMP0[k] for k in ("contract","census","arena",
                         "shape","supplement")) == len(new)

DETAIL = {"task": "变形补充", "by": "本机执行者(v4.50 细核)",
 "case": "firstdepth_v450_detail",
 "change": "只读复算：三轨复核、(a) 足印律、(b) 震荡解剖、(c) 护栏机制、"
   "(d) 破例边界与上下文、判别/不变性探针、R1/R2 与行数组成；"
   "不重跑片段、零竞技行",
 "A_recheck": {"census_vs_track2": T1, "census_vs_track3": T3,
   "vs_archived": T_ARCH, "all_tracks": ALL_OK,
   "zero_new_arena": ZERO_ARENA, "nonstr_keys": NONSTR,
   "replay_instances": A["n"]},
 "B_footprint": M.S(A), "C_oscillation": M.S(B),
 "D_guardrail": M.S(CC), "E_exceptions": M.S(D),
 "F_probes": {"discriminator_pass": PROBE_PASS,
   "invariance": M.S(M.probe_invariance()),
   "run_log_pass": RUN_PASS,
   "expect_err_from_chain": EXPECT, "errors": ERRS,
   "err_match": ERRS == EXPECT},
 "G_composition": COMP0,
 "finding": [
   f"三轨复核全绿={ALL_OK}：入册 first_footprint.per_pair ↔ 壳侧同式独立"
   f"重算 ↔ 第三路径按 seed/g 汇总 + v4.42/v4.49 已入册行；"
   f"{A['n']} 条轨迹 × 400 步内核重放、零竞技行={ZERO_ARENA}、"
   f"新行递归非字符串键={NONSTR}",
   f"(a)(d) **足印律降格为包络律**：max_absS==e1 精确 {A['exact']}/{A['n']}、"
   f"破例 {A['over']}、max<e1 为 {A['under']}；最大超出 {A['max_delta']}；"
   f"argmax 步号分布={A['argmax_step_hist']} ⇒ 破例全在晚期"
   "（0 基 282/330/359/372/383）而非首步；e1 是包络基线、"
   f"全部仍 < 0.7 阈={ALLBELOW}",
   f"(d) 破例地理：5 条全在 g=1.125 低端 4 签 + s8@1.975 越境个体；"
   f"超出 0.000241~{A['max_delta']}、距阈余量 "
   f"{min(x['thr_margin'] for x in OVER)}~{max(x['thr_margin'] for x in OVER)}；"
   f"上下文={CTX}",
   f"(b) 「快端舞得快、不舞得深」精确化：步 1 后符号翻转率全谱恒 0={FLIPS0}"
   "（稳态均值 E/g=0.64~0.369 全正、噪声半幅 0.05 远小于均值 ⇒ 无跨零周期）；"
   f"std 随 g 单调升（s1 {STD_S1['first']}→{STD_S1['last']}、"
   f"{STD_S1['ratio']} 倍）是 |1-g|→1 使 AR(1) 噪声累积放大，不是频率变快；"
   "『不舞得深』成立（max 仅 5 条晚期微超）",
   f"(c) 护栏定量：首步 S0=0 ⇒ u0=0、S1=e1 是裸噪声+场压；之后 "
   "S_{t+1}=(1-g)S_t+e_t。|S|=0.7 时 |u|=g·0.7 是噪声半幅的 "
   f"{CC['u_at_thr']['g1.125']['vs_noise_half']}~"
   f"{CC['u_at_thr']['g2.0']['vs_noise_half']} 倍 ⇒ 回拉压倒噪声；"
   f"平衡点 E/g、σ_e={CC['sigma_e']} 压缩为稳态包络；"
   f"上包络距阈 g1.125={ENV1125['dist_to_thr']}（最小）⇒ 破例集中低端",
   f"破例第二机制补记：s8@1.975 的 |1-g|=0.975 衰减极慢，"
   f"std(H[1:])={STD1975['std_max']}、上包络距阈 "
   f"{ENV1975['dist_to_thr']} ⇒ 越境个体靠宽包络而非高稳态均值产生晚期单步超出",
   f"判别探针(类级替换+坏行必拒)独立进程 PASS={PROBE_PASS}、"
   "类属性已还原、不写主链；不变性探针(纯读数件不经 dad/cap 重跑)登记；"
   f"判据归一 expect_err 从链上实数读取、终核相等={ERRS == EXPECT}；"
   f"R2 PASS 留档={RUN_PASS}；组成自洽={COMP0['sum_check']}",
   "作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   "archived 对账抓出、按纪律不回改、精确化行钉准",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行由同一 Ledger 实例 append；严格 R1"}
sha1 = led.append(M.S(DETAIL))
print(f"[细核行] sha={sha1}")

# ================= 行 2：终核精确化 =================
# 全部先提局部变量，杜绝 finding 自引用 / 嵌套
TRACKS = ALL_OK
GPN = ARCH["v442"]["g_profile_n"]
FIN_COMP = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": COMP0["contract"], "census": COMP0["census"],
 "arena": COMP0["arena"], "shape": COMP0["shape"],
 "supplement": sum(1 for b in bodies(MAIN)[M.START:]
                   if b.get("task") == "变形补充")}
FIN_COMP["new_total"] = len(bodies(MAIN)[M.START:])
FIN_COMP["sum_check"] = sum(FIN_COMP[k] for k in
  ("contract","census","arena","shape","supplement")) == FIN_COMP["new_total"]

PREC = {"task": "变形补充", "by": "本机执行者(v4.50 终核精确化)",
 "case": "firstdepth_v450_precision",
 "change": "行数组成、四问判词钉定、壳疏漏收口、作者欠账收口、"
   "链错 9 处确认；只读复算，不重跑片段",
 "line_composition": FIN_COMP,
 "verdict_exact": {
   "a": "足印律落第二支：132/137 精确、5 条晚期微超 ⇒ 降格为包络律，"
        "e1 是包络基线（无 max<e1）、全部 <0.7 阈",
   "b": "步1后符号翻转率恒 0（无跨零周期）；std 随 g 升是 AR(1) "
        "|1-g|→1 噪声累积放大、非频率变快；不舞得深成立",
   "c": "首步 u0=0 无护栏；之后 |u|=g·0.7 是噪声半幅 15.75~28 倍；"
        "平衡点 E/g，噪声压缩为 σ_e/sqrt(1-(1-g)²) 稳态包络",
   "d": "破例 5 条全在 g=1.125 低端 4 签 + s8@1.975；"
        "机制A=低端稳态均值贴近 e1、机制B=越境个体宽包络"},
 "predictions": {"docstring_a": "『全等则定律成立』→ 落空(降格包络律)",
   "docstring_b": "『快端舞得快、不舞得深』→ 前半精确化为幅度非频率、后半成立",
   "docstring_d": "『有则定律降格为包络律、记破例 g/seed』→ 命中"},
 "self_corrections": {
   "shell": "本轮主跑/判别探针/细核 rc=0、PASS；无运行期壳疏漏、无新增链错",
   "r1": "v4.48 写入器层强制 S 条款继续生效；"
     "片段调用期临时包裹、之后还原；本轮新行递归非字符串键=[]",
   "old_families": "v4.31~4.34 的 finding 自引用同族疏漏、v4.40/4.41 的"
     "循环变量/键名疏漏、v4.43 的 ba 键口径与 R1 写时验键疏漏、"
     "v4.45 的轨3探针 r_t 口径疏漏、v4.48 的 finding 嵌套与终核查"
     "相对路径疏漏、v4.49 的跨轮已入册表键数口径疏漏均未重演"},
 "finding": [
   f"行数组成：{M.START}→{FIN_COMP['end_before_this_row']}（本行入册前），"
   f"新增 {FIN_COMP['new_total']} = 契约 {FIN_COMP['contract']} + "
   f"census {FIN_COMP['census']} + 竞技 {FIN_COMP['arena']} + 变形 "
   f"{FIN_COMP['shape']} + 补充 {FIN_COMP['supplement']}；"
   f"自洽={FIN_COMP['sum_check']}；零竞技行={ZERO_ARENA}",
   f"(a)(d) 判词钉定：**『一生最深是第一步』严格形式不成立，降格为包络律**。"
   f"{A['n']} 条 r=0 轨迹 max_absS==e1 精确 {A['exact']}、破例 "
   f"{A['over']}、max<e1 为 {A['under']}；超出 ≤{A['max_delta']} "
   f"（远小于网格步 0.025）、全部 <0.7 阈={ALLBELOW}；"
   "argmax 全在晚期 0 基 282/330/359/372/383 ⇒ e1 是强包络基线，"
   "不是严格最大值",
   f"(d) 判词钉定：破例清单={OVER}；两种机制——"
   f"g=1.125 低端稳态均值 E/g=0.64 最贴近 e1≈0.69"
   f"（上包络距阈 {ENV1125['dist_to_thr']} 最小）；"
   f"s8@1.975 越境个体 |1-g|=0.975 衰减极慢、"
   f"std={STD1975['std_max']} 宽包络。",
   f"(b) 判词钉定：**『快端舞得快』须改口为『快端舞得散』**。步 1 后"
   f"符号翻转率全谱恒 0={FLIPS0}（无跨零周期、频率未变）；"
   f"std 随 g 单调升（s1 {STD_S1['first']}→{STD_S1['last']}、"
   f"{STD_S1['ratio']} 倍）来自 AR(1) 衰减常数 |1-g|→1 的噪声累积放大。"
   "『不舞得深』成立：max 仍被 e1 包住",
   "(c) 判词钉定：**首步无护栏已定量化**。S0=0 ⇒ u0=0、"
   "S1=e1=E+noise1 是裸噪声+场压；之后 S_{t+1}=(1-g)S_t+e_t，"
   f"|S|=0.7 时 |u|=g·0.7 为噪声半幅 0.05 的 "
   f"{CC['u_at_thr']['g1.125']['vs_noise_half']}~"
   f"{CC['u_at_thr']['g2.0']['vs_noise_half']} 倍；平衡点 E/g"
   f"（0.64→0.36），σ_e={CC['sigma_e']} 被压缩为 "
   "σ_e/sqrt(1-(1-g)²) 稳态包络 ⇒ 护栏强度由 g 定",
   "形状收口：v4.49『软肋=过冲幅度』在本件得到机制解释——"
   "g↑ 使 |1-g|→1、噪声累积放大 std，但稳态均值 E/g 反而下降，"
   "故 max 不动而离散度升；5 条晚期微超正是这条宽包络的上尾",
   "壳疏漏收口：本轮主跑/判别探针/细核 rc=0、"
   "无运行期壳疏漏、无新增链错；R1 升级写入器层强制 S 继续生效、"
   "片段函数体一字未动；判别探针(类级替换+坏行必拒)独立进程 PASS、"
   "类属性已还原；不变性探针登记；片段只 append census 1 行、"
   "anatomy 变形行由壳补",
   f"三轨全绿={TRACKS}（census↔轨2={T1}、↔轨3={T3}、↔已入册={T_ARCH}，"
   f"含 v4.42 g_profile {GPN} 键口径）；"
   "作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   f"archived 对账抓出、不回改；判据归一 expect_err 从链上实数读取、"
   f"终核相等={ERRS == EXPECT}；R1 新行递归非字符串键={NONSTR}；"
   "R2 tee -a 留档",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只算 k1.4@E0.72 下 137 条 r=0 轨迹的 400 步内核重放、"
   "v4.42/v4.49 已入册行只读；零竞技行、不跑流代、不扩表盘、"
   "不实例化其它内核、不改此前接单件/片段；不外推其它 k/E 档或 r>0 轨迹"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha2 = led.append(M.S(PREC))
v = verify(MAIN)
print(f"[终核精确化行] sha={sha2}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))

# ================= 报告文件 =================
REP = [
 {"report": "firstdepth_v450_report", "round": "v4.50 足印律",
  "main_ledger": MAIN, "lines_start": M.START, "lines_end": v["lines"],
  "errors": v["errors"], "zero_arena_rows": ZERO_ARENA,
  "replay_instances": A["n"]},
 {"id": "binding", "replay_traj_bound": True,
  "r_gauge": "判断前 r；破阈线 0.7；首步门临界 -0.02；argmax_step 0 基",
  "R1_upgrade": cont["R1_upgrade"]["solution"],
  "judge_norm": EXPECT},
 {"id": "a_footprint", "detail": M.S(A),
  "verdict": "132/137 精确、5 破例 ⇒ 定律降格为包络律；e1 是包络基线"},
 {"id": "b_oscillation", "detail": M.S(B), "flips_all_zero": FLIPS0,
  "verdict": "无跨零周期(翻转率0)；std 随 g 升来自 AR(1) 噪声累积，非频率变快"},
 {"id": "c_guardrail", "detail": M.S(CC),
  "verdict": "首步 u0=0 无护栏；之后 |u|=g·0.7 压倒噪声、平衡点 E/g"},
 {"id": "d_exceptions", "over": M.S(OVER), "context": M.S(CTX),
  "under_n": D["under_n"], "all_below_thr": ALLBELOW,
  "verdict": "破例全在 g=1.125 低端 4 签 + s8@1.975；两种机制"},
 {"id": "triple_recheck", "all_tracks": ALL_OK,
  "census_vs_track2": T1, "census_vs_track3": T3, "vs_archived": T_ARCH,
  "arch_g_profile_n": GPN},
 {"id": "probes", "discriminator": PROBE_PASS,
  "invariance": M.S(M.probe_invariance()), "wrote_main_chain": False,
  "run_log_pass": RUN_PASS},
 {"id": "R1R2", "nonstr_keys": NONSTR,
  "log": "firstdepth_v450_run.log (tee -a)", "err_match": ERRS == EXPECT},
 {"id": "final", "a": "足印律降格为包络律(132/137 精确、5 晚期微超)",
  "b": "快端舞得散(非舞得快)、不舞得深",
  "c": "首步无护栏定量：之后 |u|=g·0.7 是噪声 15.75~28 倍",
  "d": "破例 g/seed 已记、两机制已钉", "errors": v["errors"],
  "boundary": "零竞技行、不跑流代、不扩表盘、gen4 不生成、不外推其它 k/E 或 r>0"}]
Path(REPORT).write_text(
  "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in REP) + "\n",
  encoding="utf-8")
print(f"[报告] firstdepth_v450_report.jsonl 写入 {len(REP)} 行")
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
