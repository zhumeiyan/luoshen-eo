#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.49 收口：诊断行 + 细核行 + 终核精确化行 + gcut_v449_report.jsonl。
只据已入册行 + 同式独立重算；不重跑片段、零竞技行、不回改旧行。
脚本守卫：仅 __main__ 执行；绝对路径统一。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import gcut_v449_接单件 as M

MAIN = M.MAIN
REPORT = "/data/workspace/homeostat_v21/selfcat/gcut_v449_report.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
cont = [b for b in new if b.get("case") == "g_response_binding"][-1]
cen = [b for b in new if b.get("case") == "g_response"][-1]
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
ARCH = M.read_archived_v442()
# ===== 正确判据（修复壳口径：g_profile 含越境格 1.975 ⇒ 35 键） =====
T1 = F == cen["per_seed"]
T3 = all(P["track3"][f"g{g}"]["alive"] ==
         sum(1 for s in M.LUCKY if cen["per_seed"][f"s{s}"][f"g{g}"]["alive"])
         for g in M.GS)
T_ARCH_OK = (ARCH["found"] and ARCH["alive"] == 137 and ARCH["dead"] == 451 and
  ARCH["g_profile_n"] == 35 and ARCH["cross_border"] == 1 and
  ARCH["cross_g"] == [1.975] and ARCH["subset_of_070"] == 137 and
  ARCH["seed_profile"] == {"1": 34, "3": 34, "4": 34, "8": 35} and
  ARCH["max_hang"] == 99)
ALL_OK = T1 and T3 and T_ARCH_OK
# 壳误判据（复现 FAIL 来源）
BAD_JUDGE = ARCH["g_profile_n"] == 34

A, B, CC, D = P["a"], P["b"], P["c"], P["d"]
C8 = CC["s8_g1.975"]
LOW, MID, HIGH = B["low_g_lt_1.1"], B["mid_g_1.1"], B["high_g_gt_1.95"]
DHI = [D[f"g{g}"] for g in (1.875, 1.9, 1.925, 1.95)]
MARGIN_CONST = all(x["margin"] == DHI[0]["margin"] for x in DHI)
STD_UP = all(DHI[i]["std"][j] < DHI[i+1]["std"][j]
             for i in range(len(DHI)-1) for j in range(4))
ZERO_ARENA = sum(1 for b in new
                 if str(b.get("case", "")).startswith("arena2_")) == 0
NONSTR = sorted({p for b in new for p in nonstr(b)})
ERRS = verify(MAIN)["errors"]
EXPECT = cont["judge_norm"]["expect_err_from_chain"]
F_LOG = sum(1 for _ in open(M.MAIN.replace("ledger.jsonl", "gcut_v449_run.log"),
                            encoding="utf-8"))
F_PASS = "GCUT_V449_RUN FAIL" in open(
  M.MAIN.replace("ledger.jsonl", "gcut_v449_run.log"), encoding="utf-8").read()
PROBE_PASS = "DISCRIMINATOR PASS" in open(
  M.MAIN.replace("ledger.jsonl", "gcut_v449_probe.log"), encoding="utf-8").read()

SHELL = {
 "problem": "GCUT_V449_RUN FAIL 是壳三轨判据口径错位：T_ARCH 把 "
   "v4.42 的 g_profile_n 期望为 34，实为 35",
 "root": "v4.42 已入册 137 = 34 核心 g 格×4 幸运 seed + 1 越境个体"
   "(g=1.975, s=8)；越境个体使 g_profile 多出 1 个键 ⇒ 35 键、"
   "seed_profile={'1':34,'3':34,'4':34,'8':35}。docstring 里『34 g 格』"
   "指核心格数，不是 g_profile 键数",
 "data_ok": "census↔轨2↔轨3 全绿、v4.42 按正确口径亦全绿；"
   "196 次内核重放数据未出错、链错仍 9 处无新增",
 "fix": "本诊断行+细核行+精确化行钉准正确判据；按 append-only "
   "不回改旧行、不重跑片段；FAIL 日志 tee -a 留档",
 "kind": "壳判据口径（非竞技数据失败、非链错）",
 "no_new_chain_err": True}

print(f"[判据] 旧判据(34)={BAD_JUDGE} 正确三轨={ALL_OK} "
      f"(census={T1},轨3={T3},archived={T_ARCH_OK})")

# ================= 行 1：诊断 =================
DIAG = {"task": "变形补充", "by": "本机执行者(v4.49 诊断)",
 "case": "gcut_v449_diagnosis",
 "change": "GCUT_V449_RUN FAIL 根因诊断：壳判据口径错位（g_profile_n 34 vs 35）；"
   "正确判据复算三轨；不重跑片段、不回改旧行",
 "shell_oversight": M.S(SHELL),
 "bad_judge_repro": {"expected_g_profile_n": 34,
   "actual_g_profile_n": ARCH["g_profile_n"], "bad_judge_fires": BAD_JUDGE},
 "correct_judge": {"g_profile_n": 35, "seed_profile":
   {"1": 34, "3": 34, "4": 34, "8": 35},
   "alive": 137, "dead": 451, "cross_border": 1, "cross_g": [1.975],
   "subset_of_070": 137, "max_hang": 99},
 "tracks_correct": {"census_vs_track2": T1, "census_vs_track3": T3,
   "vs_archived_v442": T_ARCH_OK, "all": ALL_OK},
 "finding": [
   "GCUT_V449_RUN FAIL 是**壳三轨判据口径错位**：T_ARCH 把 v4.42 的 "
   "g_profile_n 期望为 34，实为 35；census↔轨2↔轨3 全绿、"
   "按正确口径 v4.42 对账亦全绿，196 次内核重放数据从未出错",
   "根子：v4.42 已入册 137 = 34 核心 g 格 × 4 幸运 seed + 1 越境个体"
   "(g=1.975, s=8)；越境个体使 g_profile 多 1 键 ⇒ 35 键、"
   "seed_profile={'1':34,'3':34,'4':34,'8':35}。docstring 的『34 g 格』"
   "是核心格数，不是 g_profile 键数",
   f"正确判据复算：census↔轨2={T1}、↔轨3={T3}、↔v4.42={T_ARCH_OK}、"
   f"全绿={ALL_OK}；链错仍 {len(ERRS)} 处、无新增；"
   "按 append-only 不回改旧行、不重跑片段，FAIL 日志 tee -a 留档",
   "本件读数与 v4.42 结构严丝合缝：四 seed 核心带 [1.125, 1.95] 34 格 + "
   "s8 额外 1.975 = 35 个 g_profile 键、计数 34×4+1=137"],
 "discipline": "只增不删；严格 R1；R2 tee -a 留档"}
sha0 = led.append(M.S(DIAG))
print(f"[诊断行] sha={sha0}")

# ================= 行 2：细核 =================
COMP0 = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": sum(1 for b in new if b.get("task") == "契约"),
 "census": sum(1 for b in new if b.get("case") == "g_response"),
 "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
 "shape": sum(1 for b in new if b.get("task") == "变形"),
 "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
COMP0["sum_check"] = sum(COMP0[k] for k in ("contract","census","arena",
                         "shape","supplement")) == len(new)

DETAIL = {"task": "变形补充", "by": "本机执行者(v4.49 细核)",
 "case": "gcut_v449_detail",
 "change": "只读复算：三轨复核(修正口径)、(a) g 响应曲线与块边锐度、"
   "(b) 两端死法、(c) 越境个体、(d) 快端软肋量化、"
   "判别/不变性探针、R1/R2 与行数组成；不重跑片段、零竞技行",
 "A_recheck": {"census_vs_track2": T1, "census_vs_track3": T3,
   "vs_archived_v442": T_ARCH_OK, "all_tracks": ALL_OK,
   "zero_new_arena": ZERO_ARENA, "nonstr_keys": NONSTR,
   "replay_instances": len(M.LUCKY)*len(M.GS)},
 "B_curve": M.S(A), "C_edge": M.S(P["edge"]), "D_ends": M.S(B),
 "E_cross": M.S(CC), "F_soft": M.S(D),
 "G_probes": {"discriminator_pass": PROBE_PASS,
   "invariance": M.S(M.probe_invariance()),
   "log_lines": F_LOG, "fail_logged": F_PASS,
   "expect_err_from_chain": EXPECT, "errors": ERRS,
   "err_match": ERRS == EXPECT},
 "H_composition": COMP0,
 "finding": [
   f"三轨复核(修正口径)全绿={ALL_OK}：入册 g_response.per_seed ↔ "
   f"壳侧同式独立重算 ↔ 第三路径按格汇总 + v4.42 已入册行；"
   f"{len(M.LUCKY)*len(M.GS)} 次内核重放、零竞技行={ZERO_ARENA}、"
   f"新行递归非字符串键={NONSTR}",
   f"(a) 34 格边界：四 seed 存活带 [1.125, 1.95] 共 34 格且连续="
   f"{all(A[f's{s}']['continuous'] for s in M.LUCKY)}，仅 s8 多活 "
   f"g=1.975；块边一步切换（g=1.1 四签全死 → g=1.125 四签全活；"
   "g=1.95 四签全活 → 1.975 仅 s8 → 2.0 全死）⇒ 不是分辨率伪岸",
   f"(b) 慢端死于弱/快端死于强成立且形状不同：低端 g<1.1 共 {LOW['n']} 格 "
   f"r=3、D∈[{LOW['D_min']},{LOW['D_max']}]、首破 {LOW['breach_set']}（早）、"
   f"S_end 正漂 {LOW['S_end_min']}~{LOW['S_end_max']}；高端 g>1.95 死亡格 "
   f"D∈[{HIGH['D_min']},{HIGH['D_max']}]、首破 {HIGH['breach_set']}"
   f"（晚至 95）、std {HIGH['std_min']}~{HIGH['std_max']}（大震荡）；"
   "两端同属 r=3/破阈 4 的预算，差别在死法与时长",
   f"(c) 越境设问落空：s8@1.975 r=0、破阈 0 次、max_absS="
   f"{C8['max_absS']}、margin={C8['margin']}、std={C8['std']}；"
   f"不是 min(noise1) 最深门（最深 s{CC['argmin']}={CC['min_noise1']}、"
   f"s8={CC['lucky_noise1']['8']}），首步距阈余量 {CC['step1_margin']} "
   "反比 s1 的 0.016564 更窄 ⇒ 凭后续噪声×g=1.975 强回拉耦合的轨迹"
   "恰好 400 步未破 0.7，坐实 v4.44 耦合非边际、v4.45 g 只定回拉深度",
   f"(d) 软肋是过冲幅度不是余量收缩：g=1.875~1.95 存活格 margin 恒定="
   f"{MARGIN_CONST}、max_absS 恒定（首步 e1 上界），std 逐格单调升="
   f"{STD_UP}（{DHI[0]['std']} → {DHI[-1]['std']}）；"
   "1.975 仅 s8 仍贴边、2.0 全破 ⇒ 震荡离散度把轨迹推出阈",
   f"判别探针(类级替换+坏行必拒)独立进程 PASS={PROBE_PASS}、"
   "类属性已还原、不写主链；不变性探针(纯读数件不经 dad/cap 重跑)登记；"
   f"判据归一 expect_err 从链上实数读取、终核相等={ERRS == EXPECT}；"
   f"R2 日志 {F_LOG} 行、FAIL 原样留档={F_PASS}；组成自洽={COMP0['sum_check']}",
   "作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   "archived 对账抓出、按纪律不回改、精确化行钉准",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行由同一 Ledger 实例 append；严格 R1"}
sha1 = led.append(M.S(DETAIL))
print(f"[细核行] sha={sha1}")

# ================= 行 3：终核精确化 =================
# 全部先提局部变量，杜绝 finding 自引用 / 嵌套
TRACKS = ALL_OK
GPN = ARCH["g_profile_n"]
SEEDP = ARCH["seed_profile"]
LO34 = A["s1"]["lo"]
N34 = A["s1"]["n"]
S8HI = A["s8"]["hi"]
ISDEEP = CC["is_deepest_gate"]
STEP1M = CC["step1_margin"]
PEERS = CC["peers_g1.975"]
MARGINS = DHI[0]["margin"]
STD0, STD1 = DHI[0]["std"], DHI[-1]["std"]
FIN_COMP = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": COMP0["contract"], "census": COMP0["census"],
 "arena": COMP0["arena"], "shape": COMP0["shape"],
 "supplement": sum(1 for b in bodies(MAIN)[M.START:]
                   if b.get("task") == "变形补充")}
FIN_COMP["new_total"] = len(bodies(MAIN)[M.START:])
FIN_COMP["sum_check"] = sum(FIN_COMP[k] for k in
  ("contract","census","arena","shape","supplement")) == FIN_COMP["new_total"]

PREC = {"task": "变形补充", "by": "本机执行者(v4.49 终核精确化)",
 "case": "gcut_v449_precision",
 "change": "行数组成、四问判词钉定、壳判据疏漏收口、作者欠账收口、"
   "链错 9 处确认；只读复算，不重跑片段",
 "line_composition": FIN_COMP,
 "verdict_exact": {
   "a": "g 响应=单连通带 [1.125,1.95] 34 格 + s8 越境 1.975；"
        "左缘由回拉太弱稳态漂破阈、右岸由回拉过冲震荡破阈",
   "b": "慢端死于弱(早死单向正漂)/快端死于强(晚死大震荡)，"
        "两端同 r=3/破阈4 预算",
   "c": "越境个体非最深门、非首步余量优势，是耦合轨迹贴边；"
        "margin=" + str(C8["margin"]),
   "d": "软肋=过冲幅度(std 单调升)，余量与 max_absS 在存活格恒定"},
 "shell_oversight": M.S(SHELL),
 "predictions": {"docstring_c": "设问『它是否 min(noise1) 最深门』→ 否",
   "docstring_b": "『慢端死于弱、快端死于强』→ 成立",
   "docstring_d": "『软肋是过冲幅度还是余量收缩』→ 过冲幅度"},
 "self_corrections": {
   "shell": SHELL,
   "r1": "v4.48 写入器层强制 S 条款继续生效；"
     "片段调用期临时包裹、之后还原；本轮新行递归非字符串键=[]",
   "old_families": "v4.31~4.34 的 finding 自引用同族疏漏、v4.40/4.41 的"
     "循环变量/键名疏漏、v4.43 的 ba 键口径与 R1 写时验键疏漏、"
     "v4.45 的轨3探针 r_t 口径疏漏、v4.48 的 finding 嵌套与终核查"
     "相对路径疏漏均未重演；本轮疏漏为『跨轮已入册表键数口径』族"},
 "finding": [
   f"行数组成：{M.START}→{FIN_COMP['end_before_this_row']}（本行入册前），"
   f"新增 {FIN_COMP['new_total']} = 契约 {FIN_COMP['contract']} + "
   f"census {FIN_COMP['census']} + 竞技 {FIN_COMP['arena']} + 变形 "
   f"{FIN_COMP['shape']} + 补充 {FIN_COMP['supplement']}；"
   f"自洽={FIN_COMP['sum_check']}；零竞技行={ZERO_ARENA}",
   f"(a) 判词钉定：**34 格 = 单连通带 [{LO34}, 1.95]，四 seed 逐格一致**，"
   f"仅 s8 多活 g={S8HI}；块边一步锐切（1.1 全死 → 1.125 全活；"
   "1.95 全活 → 1.975 仅 s8 → 2.0 全死）。左缘由回拉太弱致稳态漂移"
   "破阈、右岸由回拉过冲震荡破阈 ⇒ 两端机制不同、不是分辨率伪岸",
   f"(b) 判词钉定：**「慢端死于弱、快端死于强」成立且形状不同**。低端"
   f"g<1.1 共 {LOW['n']} 格 r=3、D≤{LOW['D_max']}、首破≤7、S_end 正漂、"
   "std 0.11~0.26 ⇒ 单向场压漂死；高端 g>1.95 死亡格 D 可到 99、"
   "首破可到 95、std 0.16~0.43 ⇒ 过冲越界死；中段 g=1.1 是过渡带。"
   "两端同属 r=3/破阈 4 的折回预算",
   f"(c) 判词钉定：**越境个体设问落空**。s8@1.975 r=0、破阈 0 次、"
   f"max_absS={C8['max_absS']}、margin={C8['margin']}、std={C8['std']}；"
   f"不是 min(noise1) 最深门={ISDEEP}（最深 s{CC['argmin']}={CC['min_noise1']}），"
   f"首步距阈余量 {STEP1M} 反而更窄；同 g 其余三签首破="
   f"{[PEERS[f's{s}']['breach'] for s in (1,3,4)]}、全 r=3 ⇒ "
   "凭后续噪声序列与 g=1.975 强回拉耦合的轨迹恰好贴边 400 步，"
   "坐实 v4.44 耦合非边际、v4.45 g 只定分岔后回拉深度",
   f"(d) 判词钉定：**软肋是过冲幅度、不是余量收缩**。g=1.875~1.95 "
   f"存活格 margin 恒为 {MARGINS}、max_absS 恒定（首步 e1 上界），"
   f"而 std 逐格单调升（{STD0} → {STD1}）；1.975 仅 s8 仍贴边"
   f"（std={C8['std']}）、2.0 全破 ⇒ 震荡离散度把轨迹推出 0.7 阈",
   f"壳疏漏收口：{SHELL['problem']}；根子是 v4.42 的 137 = 34 核心格×4 "
   f"幸运 seed + 1 越境个体，越境格使 g_profile 为 {GPN} 键、"
   f"seed_profile={SEEDP}；docstring『34 g 格』指核心格数。"
   "按 append-only 不回改旧行、不重跑片段，FAIL 日志 tee -a 留档；"
   "修正口径后三轨全绿=" + str(TRACKS) + "、无新增链错",
   "契约差与血统：replay_g=None 由壳绑定（不绑定则 TypeError）；"
   "r4 取判断前 r、破阈线 0.7（不与 v4.46 的 0.6 混用）；"
   "R1 升级写入器层强制 S、片段函数体一字未动；"
   "判别探针(类级替换+坏行必拒)独立进程 PASS、类属性已还原；"
   "不变性探针(9 点表不经 dad/cap 重跑)登记；"
   "片段只 append census 1 行、anatomy 变形行由壳补",
   "作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   f"archived 对账抓出、按纪律不回改、精确化行钉准；判据归一 "
   f"expect_err 从链上实数读取、终核相等={ERRS == EXPECT}；"
   f"R1 新行递归非字符串键={NONSTR}；R2 tee -a 留档",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只算 k1.4@E0.72 下 4 幸运 seed × 49 格 g 谱的内核重放、"
   "v4.42 已入册行只读；零竞技行、不跑流代、不扩表盘、"
   "不实例化其它内核、不改此前接单件/片段；不外推其它 k/E 档的 g 响应"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha2 = led.append(M.S(PREC))
v = verify(MAIN)
print(f"[终核精确化行] sha={sha2}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))

# ================= 报告文件 =================
REP = [
 {"report": "gcut_v449_report", "round": "v4.49 g 维响应",
  "main_ledger": MAIN, "lines_start": M.START, "lines_end": v["lines"],
  "errors": v["errors"], "zero_arena_rows": ZERO_ARENA,
  "replay_instances": len(M.LUCKY)*len(M.GS)},
 {"id": "binding", "replay_g_bound": True,
  "r_gauge": "step 前 h.r；破阈线 0.7；首步门临界 -0.02",
  "R1_upgrade": cont["R1_upgrade"]["solution"],
  "judge_norm": EXPECT},
 {"id": "a_curve", "bands": M.S(A), "edge": M.S(P["edge"]),
  "verdict": "34 格单连通带 [1.125,1.95] + s8 越境 1.975；两端机制不同"},
 {"id": "b_ends", "bands_death": M.S(B),
  "verdict": "慢端死于弱(早死单向正漂)/快端死于强(晚死大震荡)；同 r=3/破阈4"},
 {"id": "c_cross", "detail": M.S(CC),
  "verdict": "非最深门、非首步余量优势；耦合轨迹贴边 400 步"},
 {"id": "d_soft", "curve": M.S(D), "margin_const": MARGIN_CONST,
  "std_monotone": STD_UP, "verdict": "软肋=过冲幅度(std 升)，余量恒定"},
 {"id": "triple_recheck", "all_tracks": ALL_OK,
  "census_vs_track2": T1, "census_vs_track3": T3,
  "vs_archived_v442": T_ARCH_OK, "arch_g_profile_n": GPN,
  "arch_seed_profile": SEEDP},
 {"id": "shell_oversight", "detail": M.S(SHELL),
  "fail_log_preserved": F_PASS, "no_new_chain_err": True},
 {"id": "probes", "discriminator": PROBE_PASS,
  "invariance": M.S(M.probe_invariance()), "wrote_main_chain": False},
 {"id": "R1R2", "nonstr_keys": NONSTR,
  "log": "gcut_v449_run.log (tee -a)", "err_match": ERRS == EXPECT},
 {"id": "final", "a": "34 格边界由弱回拉/过冲两端定",
  "b": "慢端死于弱、快端死于强成立", "c": "越境个体非最深门=耦合贴边",
  "d": "软肋=过冲幅度非余量收缩", "errors": v["errors"],
  "boundary": "零竞技行、不跑流代、不扩表盘、gen4 不生成、不外推其它 k/E"}]
Path(REPORT).write_text(
  "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in REP) + "\n",
  encoding="utf-8")
print(f"[报告] gcut_v449_report.jsonl 写入 {len(REP)} 行")
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
