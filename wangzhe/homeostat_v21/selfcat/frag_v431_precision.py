#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.31 终核精确化：把变形行/细核行的边界措辞钉准，并刻首跑 SyntaxError 自纠。
只据已入册行与只读复算；不重跑片段、不新增 case=431 行。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import frag_v431_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
det = [b for b in new if b.get("case") == "frag_v431_detail"][-1]
fs = [b for b in new if b.get("case") == "frag_strat"][0]
B, C, D, F = det["B_strat"], det["C_doomed"], det["D_king"], det["F_R1R2"]

# 行数组成（独立读盘核）
start_lines = M.START
end_lines = verify(MAIN)["lines"]
arena_n = sum(1 for b in new if str(b.get("case","")).startswith("arena2_s431p"))
strat_n = sum(1 for b in new if b.get("case") == "frag_strat")
contract_n = sum(1 for b in new if b.get("task") == "契约")
shape_n = sum(1 for b in new if b.get("task") == "变形")
supp_n = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract_n + arena_n + strat_n + shape_n + supp_n == len(new)

# 壳疏漏（首跑）：finding 内自引用尚未定义的 rec → NameError，
# 编译期无错、append 前失败、未写主链；traceback 由 tee -a 留在
# frag_v431_precision.log。只提局部变量 SUM_OK，不重跑片段、不回改旧行。
FIRST_RUN_ERR = "NameError: name 'rec' is not defined（finding 自引用）"

rec = {"task":"变形补充","by":"本机执行者(v4.31 终核精确化)",
       "case":"frag_v431_precision",
       "change":"把梯度/注定者/王者三处措辞钉准，刻首跑签名 SyntaxError 自纠；"
                "只据已入册行只读复算，不重跑片段",
       "line_composition": {"start":start_lines,"end_before_this_row":end_lines,
         "new_total":len(new),"contract":contract_n,"arena":arena_n,
         "frag_strat":strat_n,"shape":shape_n,"supplement":supp_n,
         "sum_check":SUM_OK},
       "gradient_exact": {"three_band_strict":B["gradient_strict"],
         "individual_monotone":B["individual_monotone"],
         "short_band_negative":B["short_band_negative"],
         "wording":"『越长越脆』只在三段均值口径成立；个体级降幅非单调；"
                   "5-10 层负降幅是扰动后平均变韧/变活，不是『也脆』"},
       "doomed_exact": {"is_longest":C["is_longest"],"van_n":C["van_n"],
         "seed_hist":C["seed_hist"],
         "wording":"设问『是不是本格 base 最长者』只 9/17 成立；"
                   "15/17 注定者同为 s=8 ⇒ seed 位比 base 长度更解释注定"},
       "king_exact": {"drop_ratio":D["drop_ratio"],
         "perturbed":D["king"][0][3]["perturbed"],
         "wording":"王者最脆：降幅 0.932、5 次里 4 次 4 步死、1 次 99 步，"
                   "无一保住 340 级吊命；不冒充『最韧』反例"},
       "perturb_count_gap": {"v430_p3_all_vanish":17,
         "v431_p5_all_vanish":D["frag"]["n_all_vanish"],
         "any_still":D["frag"]["n_any_still"],"all_still":D["frag"]["n_all_still"],
         "wording":"p 从 3 扩到 5，全消失 17→2 是扰动次数口径差，"
                   "与 v4.30『耦合』不矛盾；全仍吊命仍为 0"},
       "self_correction": {"issue":"片段原文本 def 行 "
         "E_D=0.61, tails 触发 SyntaxError: parameter without a default "
         "follows parameter with a default",
         "handling":"首跑编译期失败、未 append 任何行；壳只归一签名为 "
         "tails=None，函数体一字未动，调用仍显式传 tails=TAILS；"
         "原文逐字存 frag_v431_原文.py.txt",
         "traceback_kept":F["log_has_syntaxerror"],
         "log_lines":F["log_lines"],
         "no_rerun_of_other_flows":True,
         "wording":"这是本轮唯一壳级语法适配，且已在契约行 signature_gap "
                   "与变形行 finding 同步登记；不冒充片段原文可直接编译"},
       "finding":[
         f"行数组成：{start_lines}→{end_lines}（本行入册前），新增 {len(new)} = "
         f"契约 {contract_n} + 竞技 {arena_n} + frag_strat {strat_n} + "
         f"变形 {shape_n} + 补充 {supp_n}；加和自洽={SUM_OK}",
         f"梯度精确化：三段降幅严格递增={B['gradient_strict']}，"
         f"个体级单调={B['individual_monotone']}，短层负降幅="
         f"{B['short_band_negative']} ⇒ 只在三段均值口径入册『越长越脆』",
         f"注定者精确化：本格最长者 {C['is_longest']}/{C['van_n']}，"
         f"seed_hist={C['seed_hist']} ⇒ 改口为『seed 位主导、base 长度部分成立』",
         f"王者精确化：降幅={D['drop_ratio']}、谱={D['king'][0][3]['perturbed']}"
         " ⇒ 最脆，非最韧",
         f"口径差：p=5 的全消失={D['frag']['n_all_vanish']}（p=3 时 17），"
         f"任一仍吊命={D['frag']['n_any_still']}、全仍吊命="
         f"{D['frag']['n_all_still']}；不改 v4.30『耦合』结论",
         f"自纠：首跑 SyntaxError 由 tee -a 留档={F['log_has_syntaxerror']}"
         f"（日志 {F['log_lines']} 行）；壳只归一签名、函数体一字未动、"
         "未重跑其它流程、未回改旧行",
         f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}；"
         f"链上 8 处既有错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖",
         "边界：只测 E_D=0.61、k1.2、cap=2.296、v4.30 已入册 78 长尾、"
         "perturb=(1,2,3,4,5)；不跑流代、不扩表盘、不外推其它 E_D"],
       "precision_first_run_self_correction": {
         "issue":FIRST_RUN_ERR,
         "handling":"append 前失败、未写主链；只把 sum_check 提为局部变量 "
                    "SUM_OK，不重跑片段、不回改旧行",
         "traceback_kept":"frag_v431_precision.log (tee -a)",
         "no_new_chain_error":True},
       "discipline":"只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha = led.append(rec)
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:",json.dumps(v,ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
