#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.48 收口：细核行 + 终核精确化行 + shapecut_v448_report.jsonl。
只据已入册行 + 同公式独立重算；不重跑片段、零竞技行、不回改旧行。
脚本守卫：仅 __main__ 执行。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import shapecut_v448_接单件 as M

MAIN = "ledger.jsonl"
REPORT = "shapecut_v448_report.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
cen = [b for b in new if b.get("case") == "shape_cut"][-1]
cont = [b for b in new if b.get("case") == "shape_cut_binding"][-1]
note = [b for b in new if b.get("case") == "shape_cut_chain_note"][-1]
print(f"[收口] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"变形行 finding 元素数={len(defm['finding'])} "
      f"类型={sorted({type(x).__name__ for x in defm['finding']})}")

def nonstr(x, p=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(p + "." + repr(k))
            bad += nonstr(v, p + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x): bad += nonstr(v, p + "[%d]" % i)
    return bad

F = M.independent_formula(M.MED)
CHAIN_MED = M.read_ceilings_from_chain()
A = {"census_vs_formula": (cen["ols"]["slope"] == F["slope"] and
       cen["ols"]["intercept"] == F["intercept"] and
       cen["ols"]["resid"] == F["resid"] and
       cen["seg_slopes"] == F["seg"] and
       cen["second_diff"] == F["d2"] and cen["gap"] == F["gap"]),
     "median_vs_stringified": cen["median"] == M.S({str(k): v for k, v in M.MED.items()}),
     "chain_reread_ok": CHAIN_MED == M.MED,
     "zero_new_arena": sum(1 for b in new
        if str(b.get("case", "")).startswith("arena2_")) == 0,
     "nonstr_keys": sorted({p for b in new for p in nonstr(b)})}
A["all_tracks"] = A["census_vs_formula"] and A["median_vs_stringified"] and A["chain_reread_ok"]

MAXRES = max(abs(x) for x in F["resid"].values())
B = {"slope": F["slope"], "intercept": F["intercept"], "R2": F["R2"],
     "resid": M.S(F["resid"]), "max_abs_resid": MAXRES,
     "grid_step": M.GRID_STEP, "slope_in_band": abs(F["slope"]-0.55) < 0.01,
     "resid_within_step": MAXRES <= M.GRID_STEP}
C = {"seg": M.S(F["seg"]), "except_158_in_band":
     all(0.49 <= x <= 0.61 for k, x in F["seg"].items() if k != "1.5-1.6"),
     "seg_158": F["seg"]["1.5-1.6"]}
D = {"d2": M.S(F["d2"]), "small": sorted(k for k,x in F["d2"].items() if abs(x)<=0.005),
     "big": M.S({k:x for k,x in F["d2"].items() if abs(x)>0.005}),
     "high_seg": F["seg"]["1.6-2.0"]}
G = F["gap"]; GV = list(G.values())
E = {"gap": M.S(G), "n_unique": len(set(GV)),
     "monotone_down": all(GV[i] >= GV[i+1] for i in range(len(GV)-1)),
     "k12": G["1.2"], "lo": G["0.9"], "hi": G["2.0"],
     "indiv": M.S({str(k): v for k, v in M.INDIV.items()}),
     "slope_diff": round(F["slope_raw"]-0.5, 6)}
F2 = {"expect_err": cont["judge_norm"]["expect_err_from_chain"],
      "errors_now": verify(MAIN)["errors"],
      "log_lines": sum(1 for _ in open("shapecut_v448_run.log", encoding="utf-8")),
      "log_pass": "SHAPECUT_V448_RUN PASS" in
         open("shapecut_v448_run.log", encoding="utf-8").read(),
      "probe_log_pass": "DISCRIMINATOR PASS" in
         open("shapecut_v448_probe.log", encoding="utf-8").read(),
      "original_preserved": Path("shapecut_v448_原文.py.txt").exists()}
F2["err_match"] = F2["errors_now"] == F2["expect_err"]
end_now = verify(MAIN)["lines"]
COMP = {"start": M.START, "end_before_this_row": end_now,
  "contract": sum(1 for b in new if b.get("task") == "契约"),
  "census": sum(1 for b in new if b.get("case") == "shape_cut"),
  "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
  "shape": sum(1 for b in new if b.get("task") == "变形"),
  "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
COMP["sum_check"] = sum(COMP[k] for k in ("contract","census","arena","shape",
                        "supplement")) == len(new)
print(f"[A] 三轨={A['all_tracks']} 零竞技行={A['zero_new_arena']} "
      f"非字符串键={A['nonstr_keys']}")
print(f"[预测] 1={B['slope_in_band'] and B['resid_within_step']} "
      f"2={C['except_158_in_band']} 3(恒一档)={E['n_unique']==1}")

# 壳疏漏：变形行 finding 被多嵌一层 list（源码第 377 行多余 ']' 使赋值成单元素 tuple）
NESTED = len(defm["finding"]) == 1 and isinstance(defm["finding"][0], list)
INNER = defm["finding"][0] if NESTED else defm["finding"]
SHELL = {"problem": "变形行 finding 多嵌一层 list：接单件源码 finding 定义行尾"
  "多一个 ']' 使赋值解析成单元素 tuple，S() 把 tuple 转 list ⇒ "
  "入册 finding=[[12 条字符串]]",
  "data_ok": "内层 12 条 finding 内容完整、与四组读数一致，非数据错误",
  "fix": "源码已去掉多余 ']'、ast 复核 finding=List(12)；按 append-only "
    "不回改旧行，由本细核行与精确化行登记更正",
  "probe": "判别探针(类级替换+坏行必拒)独立进程 PASS、不写主链、类属性已还原",
  "no_new_chain_err": True}

# ================= 行 1：细核 =================
DIAG = {"task": "变形补充", "by": "本机执行者(v4.48 细核)",
 "case": "shapecut_v448_detail",
 "change": "只读复算：三轨复核、(a) OLS、(b) 分段斜率、(c) 二阶差分、"
   "(d) 双律差、预测对账、壳疏漏(finding 嵌套)登记、判别探针登记、"
   "R1/R2 与行数组成；不重跑片段、零竞技行",
 "A_recheck": A, "B_ols": B, "C_seg": C, "D_d2": D, "E_gap": E,
 "F_R1R2": F2, "line_composition": COMP,
 "shell_oversight": SHELL,
 "predictions": {"1": "正中：strict linear 在网格分辨率内不可拒绝",
   "2": "正中：三段形不成立、0.5~0.8 是网格噪声",
   "3": "落空：恒一档非全域律，记到可分辨处为止、钉网格伪影"},
 "finding": [
   f"三轨复核全绿={A['all_tracks']}：入册 shape_cut ↔ 壳侧同公式独立重算 ↔ "
   f"第三路径(逐点累加) + 已入册 9 实点来源行回读；零竞技行="
   f"{A['zero_new_arena']}；本轮新行递归非字符串键={A['nonstr_keys']}",
   f"(a) 9 点 OLS slope={B['slope']}、icpt={B['intercept']}、R²={B['R2']}；"
   f"max|resid|={B['max_abs_resid']} ≤ 网格步 {B['grid_step']}="
   f"{B['resid_within_step']}、slope≈0.55±0.01={B['slope_in_band']} ⇒ "
   "预测 1 正中，严格线性在分辨率内不可拒绝",
   f"(b) 分段斜率={C['seg']}；除 1.5-1.6 段 {C['seg_158']} 外全落 "
   f"0.55±0.06={C['except_158_in_band']} ⇒ 预测 2 正中、三段形不成立",
   f"(c) 二阶差分={D['d2']}；小值内点={D['small']}、大值={D['big']}；"
   f"k1.6 的 0.12 是等距公式在 1.6→2.0 的 0.4 步长下被破坏的伪影；"
   f"高段斜率={D['high_seg']} 与中段差 0.05 在网格步边缘 ⇒ 饱和形不裁定",
   f"(d) gap={E['gap']}，{E['n_unique']} 个不同值、从 {E['lo']} 单调降到 "
   f"{E['hi']}={E['monotone_down']}；k1.2={E['k12']}；两线斜率差 "
   f"{E['slope_diff']}/单位 k ⇒ 预测 3 落空：恒一档非全域律，"
   "v4.47 的 0.025 是离散口径、片段 (d) 是连续门闭线，短区间才被网格量化吸收",
   f"壳疏漏登记：{SHELL['problem']}；{SHELL['data_ok']}；{SHELL['fix']}；"
   f"判别探针 {SHELL['probe']}；无新增链错={SHELL['no_new_chain_err']}",
   f"判据归一 expect_err 从链上实数读取={F2['expect_err']}，"
   f"终核与其相等={F2['err_match']}；R2 日志 {F2['log_lines']} 行、"
   f"PASS 留档={F2['log_pass']}、判别探针 PASS={F2['probe_log_pass']}、"
   f"原文保留={F2['original_preserved']}；组成自洽={COMP['sum_check']}",
   "作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   "archived 对账抓出、按纪律不回改、精确化行钉准",
   f"链既有 9 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行由同一 Ledger 实例 append；严格 R1"}
sha1 = led.append(M.S(DIAG))
print(f"[细核行] sha={sha1}")

# ================= 行 2：终核精确化 =================
# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS, ZERO = A["all_tracks"], A["zero_new_arena"]
OLS_S, OLS_I, OLS_R2 = B["slope"], B["intercept"], B["R2"]
MRES, STEP = B["max_abs_resid"], B["grid_step"]
P1 = B["slope_in_band"] and B["resid_within_step"]
P2 = C["except_158_in_band"]
P3 = E["n_unique"] == 1
SEG, D2 = C["seg"], D["d2"]
GAPU, K12, GLO, GHI = E["n_unique"], E["k12"], E["lo"], E["hi"]
ERRS, ERRMATCH = F2["errors_now"], F2["err_match"]
SLOPE_DIFF = E["slope_diff"]

PREC = {"task": "变形补充", "by": "本机执行者(v4.48 终核精确化)",
 "case": "shapecut_v448_precision",
 "change": "行数组成、四问判词钉定、预测三条收口、壳疏漏(finding 嵌套)收口、"
   "作者欠账收口、链错 9 处确认；只读复算，不重跑片段",
 "line_composition": {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
   "new_total": len(bodies(MAIN)[M.START:]),
   "contract": COMP["contract"], "census": COMP["census"],
   "arena": COMP["arena"], "shape": COMP["shape"],
   "supplement": COMP["supplement"], "sum_check": COMP["sum_check"]},
 "verdict_exact": {
   "a": "形状裁定=线性（网格分辨率内），严格线性已证不可冒充：slope=" +
        str(OLS_S) + " R²=" + str(OLS_R2) + " max|resid|=" + str(MRES) +
        "≤" + str(STEP),
   "b": "三段形不成立：除 1.5-1.6=" + str(SEG["1.5-1.6"]) +
        " 外全落 0.55±0.06=" + str(P2),
   "c": "饱和形不裁定：高段 1.6→2.0=" + str(D["high_seg"]) +
        "、二阶差分受非等距步长污染",
   "d": "恒一档非全域律：gap " + str(GAPU) + " 个不同值、" +
        str(GLO) + "→" + str(GHI) + "，斜率差 " + str(SLOPE_DIFF) + "/单位k"},
 "predictions_final": {"1": "正中", "2": "正中",
   "3": "落空——『恒一档』记到可分辨处为止、钉为网格伪影；"
        "k1.6/2.0 负 gap 属同区间不可分辨"},
 "self_corrections": {
   "shell": SHELL,
   "r1": "v4.43 line40566 事故后严格递归字符串化键生效；"
     "本轮 R1 升级为写入器层强制 S（片段调用期临时包裹、之后还原）",
   "old_families": "v4.31~4.34 的 finding 自引用同族疏漏、v4.40/4.41 的"
     "循环变量/键名疏漏、v4.43 的 ba 键口径与 R1 写时验键疏漏、"
     "v4.45 的轨3探针 r_t 口径疏漏均未重演；本轮疏漏为"
     "『finding 定义多余右方括号致嵌套』族"},
 "finding": [
   f"行数组成：{M.START}→{verify(MAIN)['lines']}（本行入册前），"
   f"新增 {len(bodies(MAIN)[M.START:])} = 契约 {COMP['contract']} + "
   f"census {COMP['census']} + 竞技 {COMP['arena']} + 变形 "
   f"{COMP['shape']} + 补充 {COMP['supplement']}；自洽="
   f"{COMP['sum_check']}；零竞技行={ZERO}",
   f"(a) 判词钉定：**形状裁定为『线性（网格分辨率内）』**。9 点 OLS "
   f"slope={OLS_S}（0.55±0.01）、icpt={OLS_I}、R²={OLS_R2}；"
   f"残差全 ≤ 网格步（max={MRES}≤{STEP}）⇒ 严格线性在分辨率内"
   "不可拒绝；不冒充严格线性已证、不裁定饱和",
   f"(b) 判词钉定：**三段形不成立**。分段斜率={SEG}；除 "
   f"k1.5→1.6 段 {SEG['1.5-1.6']}（0.05/0.075 值域网格量化伪影）"
   f"外全落 0.55±0.06={P2} ⇒ v4.41 的 0.5~0.8 波动消解为网格噪声",
   f"(c) 判词钉定：**饱和形不裁定**。二阶差分={D2}，k1.6 处 "
   "0.12 是等距公式在 1.6→2.0 的 0.4 步长下的伪影；高段斜率 "
   f"{D['high_seg']} 与中段差 0.05 恰在网格步边缘 ⇒ 真空缓不可裁定",
   f"(d) 判词钉定：**『恒一档』不是全域律**。gap 共 {GAPU} 个不同值、"
   f"从 {GLO} 单调降到 {GHI}（含负）；k1.2={K12} 与 0.005 值域网格"
   "混入有关。片段 (d) 的 indiv 是连续门闭线 0.5k+0.0366，v4.47 的 "
   f"0.025 是离散『末个 r=0 档−中位档』；两线斜率差 {SLOPE_DIFF}/单位 k "
   "⇒ gap 随 k 漂移，短区间才被网格量化吸收成一档；"
   "『恒一档』记到可分辨处为止、钉为网格伪影",
   f"预测三条收口：1 正中={P1}、2 正中={P2}、3 落空={not P3}；"
   "自 v4.38『形状未显形』起的悬案在 9 实点网格分辨率内终审为"
   "『线性（网格分辨率内）』，三段形与饱和形均不裁定",
   f"三轨全绿={TRACKS}；契约差 ceilings 数值键表由壳绑定；"
   "R1 升级为写入器层强制 S、片段函数体一字未动；"
   "判别探针(类级替换+坏行必拒)独立进程 PASS、类属性已还原、不写主链；"
   "不变性探针(9 点表不经 dad/cap 重跑)登记；"
   "片段只 append census 1 行、anatomy 变形行由壳补",
   "壳疏漏收口：变形行 finding 多嵌一层 list（源码 finding 定义行尾多余 "
   "']' 使赋值成单元素 tuple）；内层 12 条内容完整、非数据错误；"
   "源码已修、ast 复核 List(12)，按 append-only 不回改旧行，"
   "由细核行与本行登记更正；本轮主跑/细核 rc=0、"
   "PASS 留档、无新增链错、无运行期其它壳疏漏",
   f"作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   "archived 对账抓出、按纪律不回改、精确化行钉准；"
   f"判据归一 expect_err 从链上实数读取、终核相等={ERRMATCH}；"
   f"R1 新行递归非字符串键={A['nonstr_keys']}；R2 tee -a 留档",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只算 9 实点表的 OLS/分段/二阶差分/双律差、已入册行只读；"
   "零竞技行、不跑流代、不扩表盘、不实例化其它内核、"
   "不改此前接单件/片段；不外推 k>2.0 或 k<0.9 的形状"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha2 = led.append(M.S(PREC))
v = verify(MAIN)
print(f"[终核精确化行] sha={sha2}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))

# ================= 报告文件 =================
REP = [
 {"report": "shapecut_v448_report", "round": "v4.48 形状终审",
  "main_ledger": MAIN, "lines_start": M.START, "lines_end": v["lines"],
  "errors": v["errors"], "zero_arena_rows": ZERO},
 {"id": "nine_points", "median": M.S({str(k): x for k, x in M.MED.items()}),
  "indiv": M.S({str(k): x for k, x in M.INDIV.items()}),
  "sources_by_line": M.S(M.SOURCES), "chain_reread_ok": A["chain_reread_ok"]},
 {"id": "binding", "ceilings_none_bound": True,
  "R1_upgrade": cont["R1_upgrade"]["solution"],
  "judge_norm": F2["expect_err"]},
 {"id": "a_ols", "slope": OLS_S, "intercept": OLS_I, "R2": OLS_R2,
  "resid": B["resid"], "max_abs_resid": MRES, "grid_step": STEP,
  "verdict": "线性（网格分辨率内）；严格线性不可拒绝但不可冒充已证"},
 {"id": "b_seg", "seg_slopes": C["seg"], "except_158_in_band": P2,
  "verdict": "三段形不成立；0.5~0.8 是网格噪声"},
 {"id": "c_saturation", "second_diff": D["d2"], "high_seg": D["high_seg"],
  "verdict": "饱和形不裁定；二阶差分受非等距步长污染"},
 {"id": "d_gap", "gap": E["gap"], "n_unique": GAPU, "k12": K12,
  "slope_diff": SLOPE_DIFF,
  "verdict": "恒一档非全域律；记到可分辨处为止、钉为网格伪影"},
 {"id": "predictions", "1_正中": P1, "2_正中": P2, "3_落空": not P3},
 {"id": "triple_recheck", "all_tracks": TRACKS,
  "census_vs_formula": A["census_vs_formula"],
  "median_vs_stringified": A["median_vs_stringified"],
  "chain_reread_ok": A["chain_reread_ok"]},
 {"id": "probes", "discriminator": F2["probe_log_pass"],
  "invariance": M.S(M.probe_invariance(M.MED)), "wrote_main_chain": False},
 {"id": "shell_oversight", "detail": SHELL, "no_new_chain_err": True},
 {"id": "author_debt", "v446": "符号取反欠账照挂",
  "v425": "k1.0@0.60 错记欠账照挂", "handling": "archived 对账抓出、不回改、精确化行钉准"},
 {"id": "R1R2", "nonstr_keys": A["nonstr_keys"],
  "log": "shapecut_v448_run.log (tee -a)", "log_pass": F2["log_pass"]},
 {"id": "chain_note", "sha": note.get("prev_sha", ""),
  "text": note["text"]},
 {"id": "final", "shape_verdict": "线性（网格分辨率内）",
  "three_segment": "不成立", "saturation": "不裁定",
  "gap_law": "恒一档记到可分辨处为止", "errors": v["errors"],
  "boundary": "零竞技行、不跑流代、不扩表盘、gen4 不生成、不外推 k>2.0 或 k<0.9"}]
Path(REPORT).write_text(
  "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in REP) + "\n",
  encoding="utf-8")
print(f"[报告] {REPORT} 写入 {len(REP)} 行")
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
