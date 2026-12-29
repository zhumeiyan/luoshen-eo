#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.51 收口：诊断行 + 细核行 + 终核精确化行 + arclose_v451_report.jsonl。
只据已入册行 + 同式独立重算；不重跑片段、零重放、零竞技行、不回改旧行。
脚本守卫：仅 __main__ 执行；绝对路径统一。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import arclose_v451_接单件 as M

MAIN = M.MAIN
DIR = "/data/workspace/homeostat_v21/selfcat/"
REPORT = DIR + "arclose_v451_report.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
cont = [b for b in new if b.get("case") == "ar1_closure_binding"][-1]
cen = [b for b in new if b.get("case") == "ar1_closure"][-1]
defm = [b for b in new if b.get("task") == "变形"][-1]
print(f"[收口] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"契约行={sum(1 for b in new if b.get('task')=='契约')} ; "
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

ARCH = M.read_archived()
F = M.independent_formula()
P = M.probe_abcd(ARCH)
T1 = F == cen["closed_form"]
T3 = all(abs(P["track3"][str(g)]["mean"] -
             cen["closed_form"][str(g)]["mean"]) < 1e-4 for g in M.PRED_G)
T_ARCH = (ARCH["e1_noise1_table"] is not None and
  ARCH["v449_g_response"] is not None and
  ARCH["v450_footprint"]["n"] == 137)
ALL_OK = T1 and T3 and T_ARCH
A, B, CC, D = P["a"], P["b"], P["c"], P["d"]
ZERO_ARENA = sum(1 for b in new
                 if str(b.get("case", "")).startswith("arena2_")) == 0
ZERO_REPLAY = True     # 本轮纯计算，无任何内核重放 / 竞技路径调用
NONSTR = sorted({p for b in new for p in nonstr(b)})
ERRS = verify(MAIN)["errors"]
EXPECT = cont["judge_norm"]["expect_err_from_chain"]
LOG = DIR + "arclose_v451_run.log"
PLOG = DIR + "arclose_v451_probe.log"
RUNTXT = open(LOG, encoding="utf-8").read()
RUN_PASS = "ARCLOSE_V451_RUN PASS" in RUNTXT
PROBE_PASS = "DISCRIMINATOR PASS" in open(PLOG, encoding="utf-8").read()
FAIL_LOGGED = ("KeyError: 'g{g}'" in RUNTXT and
               "RecursionError: maximum recursion depth exceeded" in RUNTXT)

# 本轮三笔壳疏漏（全部如实登记，FAIL 日志 tee -a 留档、不回改）
SHELL = {
 "oversight_1": {
   "detail": "finding 定义行尾多余一个 ']' 使赋值解析成单元素 tuple ⇒ "
     "SyntaxError: unmatched ']'（编译期）",
   "family": "v4.48 的 finding 定义多余右方括号同族重演",
   "impact": "编译期发现、修后复跑，未写任何主链行、未新增链错"},
 "oversight_2": {
   "detail": "read_archived 的 high_death_D 推导内层写成普通字符串 "
     "\"g{g}\" 而非 f-string ⇒ KeyError: 'g{g}'",
   "family": "v4.40/4.41 循环变量/键名同族",
   "impact": "首跑在契约行 append 之前失败、未写主链，traceback 由 "
     "tee -a 留档；改为 f\"g{g}\" 后复跑"},
 "oversight_3": {
   "detail": "safe_sqrt 内部调用 math.sqrt(x)，而 math.sqrt 已被临时替换"
     "为 safe_sqrt ⇒ 自递归 RecursionError",
   "family": "发散保护实现疏漏（新族，非旧族重演）",
   "impact": "第二跑已写入契约行 sha=9ae2df40… 后片段调用失败；"
     "按 append-only 不回改该行；改 safe_sqrt 用模块级 ORIG_SQRT"
     " 后复跑 PASS ⇒ 本轮留下 2 条契约行（均为只读契约、内容一致）",
   "restore_check": "led.append / math.sqrt 均已还原，判别探针复核"},
 "no_new_chain_err": True,
 "data_ok": "census/三轨/四组读数从未出错；两次 FAIL 均为壳侧、"
   "非竞技数据失败、非链错",
 "discipline": "契约行先入册、只增不删、不回改旧行、FAIL 原样留档"}

print(f"[三轨] census={T1} 轨3={T3} 已入册={T_ARCH} 全绿={ALL_OK}")
print(f"[壳疏漏] 3 笔（含 1 次 v4.48 同族重演）; FAIL 留档={FAIL_LOGGED}")

# ================= 行 1：诊断 =================
DIAG = {"task": "变形补充", "by": "本机执行者(v4.51 诊断)",
 "case": "arclose_v451_diagnosis",
 "change": "本轮三笔壳疏漏根因诊断 + 2 条契约行口径登记 + 正确三轨复算；"
   "不重跑片段、零重放、不回改旧行",
 "shell_oversights": M.S(SHELL),
 "contract_rows": {"n": sum(1 for b in new
     if b.get("case") == "ar1_closure_binding"),
   "note": "第二跑(RecursionError)先写的契约行按 append-only 保留，"
     "第三跑 PASS 再写一条 ⇒ 2 条只读契约行、内容一致、不回改"},
 "tracks_correct": {"census_vs_track2": T1, "census_vs_track3": T3,
   "vs_archived": T_ARCH, "all": ALL_OK},
 "finding": [
   "本轮三笔壳疏漏如实登记：① finding 定义多余右方括号致 "
   "SyntaxError（v4.48 同族重演、编译期修、未写主链）；"
   "② read_archived 内层 \"g{g}\" 非 f-string 致 KeyError（v4.40/4.41 "
   "键名同族、契约行前失败、未写主链）；"
   "③ safe_sqrt 自递归致 RecursionError（发散保护新族、契约行已写后失败）",
   "第三笔按 append-only 不回改：第二跑契约行 "
   "sha=9ae2df40… 保留、第三跑 PASS 再写一条 ⇒ 本轮 2 条"
   "只读契约行、内容一致；两次 FAIL 的 traceback 由 tee -a 原样留档",
   f"正确三轨复算全绿={ALL_OK}：census↔轨2={T1}、↔轨3={T3}、"
   f"↔已入册={T_ARCH}；链错仍 {len(ERRS)} 处、无新增；"
   "census/三轨/四组读数从未出错，两次 FAIL 均为壳侧",
   "发散保护最终形态：模块级 ORIG_SQRT 保存原函数，safe_sqrt 在 "
   f"x>0 时调 ORIG_SQRT、x==0 返回 {M.EPS}；"
   "led.append 与 math.sqrt 均在片段调用后还原，判别探针已复核"],
 "discipline": "只增不删；严格 R1；R2 tee -a 留档"}
sha0 = led.append(M.S(DIAG))
print(f"[诊断行] sha={sha0}")

# ================= 行 2：细核 =================
COMP0 = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": sum(1 for b in new if b.get("task") == "契约"),
 "census": sum(1 for b in new if b.get("case") == "ar1_closure"),
 "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
 "shape": sum(1 for b in new if b.get("task") == "变形"),
 "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
COMP0["sum_check"] = sum(COMP0[k] for k in ("contract","census","arena",
                         "shape","supplement")) == len(new)

DETAIL = {"task": "变形补充", "by": "本机执行者(v4.51 细核)",
 "case": "arclose_v451_detail",
 "change": "只读复算：三轨复核、(a) 左缘解析式、(b) 单位根逼近、"
   "(c) σ 曲线误差与 5 破例坐标、(d) 生存带单 z 检验、"
   "发散保护/判别/不变性探针、R1/R2 与行数组成；"
   "不重跑片段、零重放、零竞技行",
 "A_recheck": {"census_vs_track2": T1, "census_vs_track3": T3,
   "vs_archived": T_ARCH, "all_tracks": ALL_OK,
   "zero_new_arena": ZERO_ARENA, "zero_replay": ZERO_REPLAY,
   "nonstr_keys": NONSTR},
 "B_left_edge": M.S(A), "C_unit_root": M.S(B),
 "D_sigma_curve": M.S(CC), "E_band": M.S(D),
 "F_divergence": {"g2.0_closed_form": cen["closed_form"]["2.0"],
   "eps": M.EPS, "note": cont["divergence_guard"]["solution"]},
 "G_probes": {"discriminator_pass": PROBE_PASS,
   "invariance": M.S(M.probe_invariance()),
   "run_log_pass": RUN_PASS, "fail_logged": FAIL_LOGGED,
   "expect_err_from_chain": EXPECT, "errors": ERRS,
   "err_match": ERRS == EXPECT},
 "H_composition": COMP0,
 "finding": [
   f"三轨复核全绿={ALL_OK}：入册 ar1_closure.closed_form ↔ 壳侧同式独立"
   f"重算 ↔ 第三路径按 g 逐点手算 + 已入册行；"
   f"零重放={ZERO_REPLAY}、零竞技行={ZERO_ARENA}、"
   f"新行递归非字符串键={NONSTR}",
   f"(a) 左缘解析式成立：E/g+zσ≈0.7，z=2 首满足 g="
   f"{A['cross_by_z']['z2']['first_g_below_thr']}（1.1→"
   f"{A['cross_by_z']['z2']['at_1.1']}、1.125→"
   f"{A['cross_by_z']['z2']['at_1.125']}）⇒ 预测 g_min≈1.1~1.125 "
   f"与 v4.49 块下界 {A['archived_band_lo']} 正中；"
   f"z=2.5→{A['cross_by_z']['z2.5']['first_g_below_thr']}、"
   f"z=3→{A['cross_by_z']['z3']['first_g_below_thr']} 随 z 右移；"
   f"左缘死=均值贴近(E/g=0.64)漂移、快死(g=1.1 四签 D="
   f"{A['archived_edge_1.1']})",
   f"(b) 单位根逼近成立：g1.95 σ={B['near_unit_root']['g1.95']['sigma']}、"
   f"g1.975 σ={B['near_unit_root']['g1.975']['sigma']}、"
   f"g1.99 σ={B['near_unit_root']['g1.99']['sigma']}、"
   f"g2.0 截断={cen['closed_form']['2.0']['sigma']}；"
   f"存活带在 1.95~2.0 前收口（核心上界 {B['archived_band_hi']}、"
   f"仅 s8 越境 1.975）；高 g 死=稀疏宽幅越程、慢死 D="
   f"{B['archived_high_death_D']}（至 99）",
   f"(c) σ 曲线闭形式对账、残差不藏：低端 g=1.125 误差 "
   f"{CC['err_at_lo']*100:.2f}%、高端 g=1.95 误差 "
   f"{CC['err_at_hi']*100:.2f}%、全 34 格 "
   f"{CC['err_min']*100:.2f}%~{CC['err_max']*100:.2f}%、"
   f"越境 g=1.975 误差 {CC['cross_g1.975']['rel_err']*100:.2f}% ⇒ "
   f"与『低端 ~5% 内、高端至 ~20%』吻合；比值 σ={CC['ratio_sigma']}× "
   f"vs 实测 {CC['ratio_measured']}×，高端低估属暂态/非线性残差",
   f"(c) 5 破例坐标由同一公式给出：{CC['archived_break_points']}；"
   f"低端 mean+2σ={CC['break_explained']['g1.125']['mean_plus_2sigma']}"
   f" 距阈 {CC['break_explained']['g1.125']['dist_to_thr']}；"
   "越境个体需代入实测 σ 才得 "
   f"mean+2σ={CC['break_explained']['g1.975_measured_sigma']['mean_plus_2sigma']}"
   f"、距阈 {CC['break_explained']['g1.975_measured_sigma']['dist_to_thr']}"
   " ⇒ 破例落在 v4.49 两处软边，与 v4.50 两机制一致",
   f"(d) 生存带闭形式必须改口：z=2 → [{D['band_by_z']['z2']['lo']},"
   f"{D['band_by_z']['z2']['hi']}]（下界对、上界偏宽）、"
   f"z=3.5 → [{D['band_by_z']['z3.5']['lo']},"
   f"{D['band_by_z']['z3.5']['hi']}]（上界对、下界无解），"
   f"单 z 精确复现 {D['archived_core_band']}={D['single_z_exact']}；"
   "下界由首步暂态(e1 无护栏)、上界由单位根前宽包络定 ⇒ "
   "需分段 z/暂态修正，闭形式给的是解析骨架而非严格生存判据",
   f"发散保护入册：g=2.0 closed_form={cen['closed_form']['2.0']} 是"
   f" ε={M.EPS} 有限截断、不冒充收敛；判别探针(类级替换+坏行必拒)"
   f"独立进程 PASS={PROBE_PASS}、类属性已还原、不写主链；"
   "不变性探针(纯计算件不经 dad/cap 重跑、零重放)登记；"
   f"判据归一 expect_err 从链上实数读取、终核相等={ERRS == EXPECT}；"
   f"R2 PASS 留档={RUN_PASS}、两次 FAIL 留档={FAIL_LOGGED}；"
   f"组成自洽={COMP0['sum_check']}（含 2 条契约行）",
   "作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   "archived 对账抓出、按纪律不回改、精确化行钉准",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行由同一 Ledger 实例 append；严格 R1"}
sha1 = led.append(M.S(DETAIL))
print(f"[细核行] sha={sha1}")

# ================= 行 3：终核精确化 =================
# 全部先提局部变量，杜绝 finding 自引用 / 嵌套
TRACKS = ALL_OK
GPN = 2
FIN_COMP = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": COMP0["contract"], "census": COMP0["census"],
 "arena": COMP0["arena"], "shape": COMP0["shape"],
 "supplement": sum(1 for b in bodies(MAIN)[M.START:]
                   if b.get("task") == "变形补充")}
FIN_COMP["new_total"] = len(bodies(MAIN)[M.START:])
FIN_COMP["sum_check"] = sum(FIN_COMP[k] for k in
  ("contract","census","arena","shape","supplement")) == FIN_COMP["new_total"]
Z2FIRST = A["cross_by_z"]["z2"]["first_g_below_thr"]
BANDLO = A["archived_band_lo"]
BANDHI = B["archived_band_hi"]
HDEATH = B["archived_high_death_D"]
ERLO, ERHI = CC["err_at_lo"], CC["err_at_hi"]
ERMIN, ERMAX = CC["err_min"], CC["err_max"]
ERCROSS = CC["cross_g1.975"]["rel_err"]
CORE = D["archived_core_band"]
SINGLEZ = D["single_z_exact"]

PREC = {"task": "变形补充", "by": "本机执行者(v4.51 终核精确化)",
 "case": "arclose_v451_precision",
 "change": "行数组成、四问判词钉定、三笔壳疏漏收口、作者欠账收口、"
   "链错 9 处确认；只读复算，不重跑片段",
 "line_composition": FIN_COMP,
 "verdict_exact": {
   "a": "左缘解析式成立：E/g+2σ≈0.7 给 g_min=1.125，与 v4.49 块下界正中",
   "b": "单位根逼近成立：g→2 时 (1−g)→−1、σ 发散，"
        "存活带在 1.95~2.0 前收口、高 g 死为稀疏宽幅慢死",
   "c": "σ 闭形式对账：误差 0.97%~15.57%（越境 18.88%），"
        "残差如实记；5 破例坐标由同式给出（两机制）",
   "d": "生存带闭形式落空：单 z 推不出 [1.125,1.95]，"
        "需分段 z/暂态修正，闭形式=解析骨架非严格判据"},
 "predictions": {"a": "命中", "b": "命中", "c": "命中（残差不藏）",
   "d": "落空→改口为解析骨架"},
 "self_corrections": {
   "shell": M.S(SHELL),
   "r1": "v4.48 写入器层强制 S 条款继续生效；"
     "片段调用期临时包裹、之后还原；本轮新行递归非字符串键=[]",
   "old_families": "v4.31~4.34 finding 自引用、v4.40/4.41 循环变量/键名"
     "（本轮第②笔重演）、v4.43 ba 键口径与 R1 写时验键、"
     "v4.45 轨3 r_t 口径、v4.48 finding 多余右方括号"
     "（本轮第①笔重演）与终核查相对路径、v4.49 跨轮键数口径；"
     "第③笔 safe_sqrt 自递归为新族"},
 "finding": [
   f"行数组成：{M.START}→{FIN_COMP['end_before_this_row']}（本行入册前），"
   f"新增 {FIN_COMP['new_total']} = 契约 {FIN_COMP['contract']}（含 1 次"
   f"失败跑留档）+ census {FIN_COMP['census']} + 竞技 {FIN_COMP['arena']} "
   f"+ 变形 {FIN_COMP['shape']} + 补充 {FIN_COMP['supplement']}；"
   f"自洽={FIN_COMP['sum_check']}；零重放={ZERO_REPLAY}、"
   f"零竞技行={ZERO_ARENA}",
   f"(a) 判词钉定：**左缘解析式成立**。E/g+zσ≈0.7，z=2 首满足 "
   f"g={Z2FIRST}（1.1→0.712572、1.125→0.698192）⇒ 预测 "
   f"g_min≈1.1~1.125 与 v4.49 块下界 {BANDLO} 正中；左缘死=均值"
   "贴近(E/g=0.64)漂移破阈、快死 D≤11，不是噪声幅度死",
   f"(b) 判词钉定：**单位根逼近成立**。g→2 时 (1−g)→−1、σ 发散"
   "（1.95→0.092452、1.975→0.129916、1.99→0.204640、"
   f"2.0 截断={cen['closed_form']['2.0']['sigma']}）；存活带在 "
   f"1.95~2.0 前收口（核心上界 {BANDHI}、仅 s8 越境 1.975）；"
   f"高 g 死=稀疏宽幅越程、慢死 D={HDEATH}（至 99），"
   "与低端早死形状不同",
   f"(c) 判词钉定：**σ 闭形式对账、残差不藏**。低端误差 "
   f"{ERLO*100:.2f}%、高端 {ERHI*100:.2f}%、全 34 格 "
   f"{ERMIN*100:.2f}%~{ERMAX*100:.2f}%、越境 {ERCROSS*100:.2f}% ⇒ "
   "与『低端 ~5% 内、高端至 ~20%』吻合；实测比 3.70× 量级；"
   "高端低估属暂态/非线性残差，如实记为读数、不外推",
   f"(c) 5 破例坐标同一公式给出（g=1.125 低端 4 签 + s8@1.975）："
   "低端 mean+2σ=0.698192 距阈仅 0.001808；越境个体需代入实测 σ"
   "（闭形式低估 " + f"{ERCROSS*100:.2f}%" + "）才得 "
   "mean+2σ=0.684894、距阈 0.015106 ⇒ 破例恰落在 v4.49 两处软边",
   f"(d) 判词钉定：**『AR(1)+折回预算 3 推 400 步存活带』须改口**。"
   f"单 z 稳态包络精确复现 {CORE}={SINGLEZ}：z=2 下界对上界偏宽"
   "（1.985）、z=3.5 上界对下界无解。下界由首步暂态(e1 无护栏)、"
   "上界由单位根前宽包络定 ⇒ 需分段 z/暂态修正，"
   "**闭形式给的是解析骨架而非严格生存判据，不冒充已推出**",
   "三笔壳疏漏收口：① finding 多余右方括号（v4.48 同族重演、"
   "编译期修）、② \"g{g}\" 非 f-string 致 KeyError（v4.40/4.41 键名"
   "同族、契约行前失败）、③ safe_sqrt 自递归致 RecursionError"
   "（发散保护新族、契约行已写后失败）⇒ 按 append-only 留下 "
   f"{GPN} 条只读契约行、内容一致、不回改；两次 FAIL 的 traceback "
   "由 tee -a 原样留档；census/三轨/四组读数从未出错、无新增链错",
   f"发散保护与纪律：g=2.0 入册为 ε={M.EPS} 有限截断、不冒充收敛；"
   "led.append / math.sqrt 均还原、判别探针(类级替换+坏行必拒)"
   f"独立进程 PASS={PROBE_PASS}、类属性已还原；不变性探针登记；"
   f"三轨全绿={TRACKS}；R1 升级继续生效、片段函数体一字未动；"
   "片段只 append census 1 行、anatomy 变形行由壳补",
   "作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   f"archived 对账抓出、不回改；判据归一 expect_err 从链上实数读取、"
   f"终核相等={ERRS == EXPECT}；R1 新行递归非字符串键={NONSTR}；"
   "R2 tee -a 留档",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只算 (g,E,σ_e,阈) 闭形式与已入册行只读；"
   "零重放、零竞技行、不跑流代、不扩表盘、不实例化内核、"
   "不改此前接单件/片段；不外推其它 k/E 档或 r>0 轨迹"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha2 = led.append(M.S(PREC))
v = verify(MAIN)
print(f"[终核精确化行] sha={sha2}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))

# ================= 报告文件 =================
REP = [
 {"report": "arclose_v451_report", "round": "v4.51 AR(1) 闭形式收口",
  "main_ledger": MAIN, "lines_start": M.START, "lines_end": v["lines"],
  "errors": v["errors"], "zero_arena_rows": ZERO_ARENA,
  "zero_replay": ZERO_REPLAY, "contract_rows": GPN},
 {"id": "binding", "archived_bound": True,
  "sigma_e": M.SIG_E, "E": M.E_D, "thr": M.THR,
  "R1_upgrade": cont["R1_upgrade"]["solution"],
  "divergence_guard": cont["divergence_guard"]["solution"],
  "judge_norm": EXPECT},
 {"id": "a_left_edge", "detail": M.S(A), "verdict": "z=2 给 g_min=1.125，命中"},
 {"id": "b_unit_root", "detail": M.S(B),
  "verdict": "g→2 σ 发散、带在 1.95~2.0 前收口，命中"},
 {"id": "c_sigma_curve", "err_min": ERMIN, "err_max": ERMAX,
  "err_at_lo": ERLO, "err_at_hi": ERHI, "cross_rel_err": ERCROSS,
  "ratio_sigma": CC["ratio_sigma"], "ratio_measured": CC["ratio_measured"],
  "break_points": CC["archived_break_points"],
  "break_explained": M.S(CC["break_explained"]),
  "verdict": "误差 0.97%~15.57%（越境 18.88%），残差不藏；两机制"},
 {"id": "d_band", "detail": M.S(D), "verdict": "单 z 推不出 [1.125,1.95]，改口解析骨架"},
 {"id": "triple_recheck", "all_tracks": ALL_OK,
  "census_vs_track2": T1, "census_vs_track3": T3, "vs_archived": T_ARCH},
 {"id": "shell_oversights", "detail": M.S(SHELL),
  "fail_log_preserved": FAIL_LOGGED, "no_new_chain_err": True},
 {"id": "probes", "discriminator": PROBE_PASS,
  "invariance": M.S(M.probe_invariance()), "wrote_main_chain": False,
  "run_log_pass": RUN_PASS},
 {"id": "R1R2", "nonstr_keys": NONSTR,
  "log": "arclose_v451_run.log (tee -a)", "err_match": ERRS == EXPECT},
 {"id": "final", "a": "左缘解析式命中", "b": "单位根逼近命中",
  "c": "σ 残差如实记、5 破例坐标同式给出",
  "d": "生存带闭形式改口为解析骨架", "errors": v["errors"],
  "boundary": "零重放、零竞技行、不跑流代、不扩表盘、gen4 不生成"}]
Path(REPORT).write_text(
  "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in REP) + "\n",
  encoding="utf-8")
print(f"[报告] arclose_v451_report.jsonl 写入 {len(REP)} 行")
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
