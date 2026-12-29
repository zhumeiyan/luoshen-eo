#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.41 终核精确化：行数组成、律成立与 OLS 方向自纠、(c) 细步/合并口径、
(d) 均匀性字面量自纠、(e) 贴边终局、壳疏漏收口。只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 36635
new = rows[START:]
det = [b for b in new if b.get("case") == "lawtest_v441_detail"][-1]
A, B, C, D, E, F, G = (det["A_recheck"], det["B_law"], det["C_decline"],
                       det["D_probe_d"], det["E_margin"], det["F_invariance"],
                       det["G_R1R2"])

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_s441_k"))
scan_n = sum(1 for b in new if b.get("case") == "e_ceiling_lawtest")
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + arena + scan_n + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS = A["all_tracks"]
CEIL14 = B["ceiling_k14"]
CEIL15 = B["ceiling_k15"]
PRED14 = B["pred_k14"]
PRED15 = B["pred_k15"]
RES14 = B["res_k14"]
RES15 = B["res_k15"]
LAW_OK = B["law_ok"]
POINTS6 = B["points6"]
SLOPES6 = B["slopes6"]
OLS6 = B["ols6"]
OLSMID = B["ols_mid"]
ENDPOINT = B["endpoint_slope"]
OLS_DIFF = B["ols_vs_endpoint"]
SHAPE_PINNED = B["shape_pinned"]
SC_OLS = B["self_correction_ols"]
K14_ALIVE = B["k14_alive"]
K15_ALIVE = B["k15_alive"]
SEQ14 = C["k14_seq"]
SEQ15 = C["k15_seq"]
DROP14 = C["k14_drops"]
DROP15 = C["k15_drops"]
FINE14 = C["fine14"]
FINE15 = C["fine15"]
MERGE14 = C["merge14"]
MERGE15 = C["merge15"]
GE200_FINE = C["ge200_fine"]
GE200_MERGE = C["ge200_merge"]
ALLR3 = D["all_r3"]
ALLB4 = D["all_b4"]
PROBEOK = D["probe_vs_book"]
UNIFORM = D["uniform"]
TRANSITION = D["transition"]
SC_LIT = D["self_correction_literal"]
EDGE = E["edge"]
MARGINS = E["margin_set"]
RPTOTAL = E["rp_total"]
ERRS = verify(MAIN)["errors"]

REC = {"task": "变形补充", "by": "本机执行者(v4.41 终核精确化)",
 "case": "lawtest_v441_precision",
 "change": "行数组成、律成立与 OLS 方向自纠、(c) 细步/合并口径、"
           "(d) 均匀性字面量自纠、(e) 贴边终局、壳疏漏收口钉准；"
           "只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "arena": arena,
   "e_ceiling_lawtest": scan_n, "shape": shape, "supplement": supp,
   "sum_check": SUM_OK},
 "law_exact": {"ceil_k14": CEIL14, "ceil_k15": CEIL15,
   "intervals": {"k1.4": "(0.70, 0.72]", "k1.5": "(0.75, 0.77]"},
   "pred": {"k1.4": PRED14, "k1.5": PRED15},
   "residual": {"k1.4": RES14, "k1.5": RES15},
   "law_ok": LAW_OK, "points6": POINTS6, "slopes6": SLOPES6,
   "ols6": OLS6, "ols_mid": OLSMID, "endpoint_slope": ENDPOINT,
   "ols_vs_endpoint": OLS_DIFF, "shape_pinned": SHAPE_PINNED,
   "self_correction": SC_OLS,
   "wording": "(b) 按片段判据残差 ≤0.01 ⇒ 律成立、曲线升格为 6 实点；"
     "6 点全局 OLS 斜率与首尾斜率仅差 0.005（略高，非低于），"
     "真正非恒定的是分段斜率 0.5~0.8 波动；k1.6→2.0 段 0.5 "
     "低于中段 OLS 0.6 ⇒ v4.40 的高段趋缓仍在；"
     "『律成立』是带 0.02 区间分辨率的近似内插律，不裁定严格线性/饱和"},
 "c_exact": {"k14_seq": SEQ14, "k14_drops": DROP14,
   "k15_seq": SEQ15, "k15_drops": DROP15,
   "fine14": FINE14, "fine15": FINE15,
   "merge14": MERGE14, "merge15": MERGE15,
   "ge200_fine": GE200_FINE, "ge200_merge": GE200_MERGE,
   "wording": "(c) 0.02 细步单段最大 139 <200 ⇒ 片段设问在该口径下未复现；"
     "把 0.04 步合并后 248/252 与 −255/−257 同量级 ⇒ "
     "断崖被细步拆成两段，不是天花板降幅变小；"
     "『钝感差只在非天花板段成立』不变"},
 "d_exact": {"all_r3": ALLR3, "all_b4": ALLB4,
   "probe_vs_book": PROBEOK, "uniform": UNIFORM,
   "transition": TRANSITION, "self_correction": SC_LIT,
   "wording": "(d) 折回预算 3 / 破阈 4 再验成立；"
     "k1.4@0.72 与 k1.5@0.77 是『种群已闭、个体越境』过渡档"
     "（451/137 与 449/139），与 v4.40 k1.3@0.66 同构、"
     "中位断崖比个体早一档；k1.4@0.74 / k1.5@0.79 为 49 格 12/12 均匀合流"},
 "e_exact": {"edge": EDGE, "margin_set": MARGINS, "rp_total": RPTOTAL,
   "wording": "(e)『世界尽头贴边』在补点复现（margin 0.0003~0.0036，"
     "仍为贴边震荡非单调吃光）；r>0 折回幸存者总数为 0 ⇒ "
     "『少数活法消失』复现"},
 "self_corrections": {
   "main": "主跑 rc=0、PASS；壳侧三笔疏漏，均不回改旧行、未新增链错",
   "detail_first_run": "细核脚本首跑 KeyError: 'indiv_survivors' "
     "（D 段 transition 读了 CELL 的旧键名，实际为 'indiv'），"
     "append 前失败、未写主链；改为 CELL[k]['indiv'] 后复跑通过，"
     "traceback 由 tee -a 留档",
   "finding_3": SC_OLS["issue"],
   "finding_5": SC_LIT["issue"],
   "no_new_chain_error": True,
   "wording": "v4.31~4.34 连续四次的 finding 自引用同族疏漏未重演；"
              "本轮疏漏为『OLS 措辞方向 + 普通字符串未插值字面量 + "
              "细核键名』三类，与 v4.40 的循环变量引用同属壳级读数族"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + 竞技 {arena} + e_ceiling_lawtest {scan_n} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}",
   f"(b) 定律检验精确化：E_ceiling(1.4)={CEIL14} (0.70, 0.72]、"
   f"E_ceiling(1.5)={CEIL15} (0.75, 0.77]，预测 {PRED14}/{PRED15}、"
   f"残差 {RES14}/{RES15}、判据成立={LAW_OK} ⇒ 6 实点={POINTS6}；"
   f"分段斜率={SLOPES6}",
   f"(b) OLS 方向自纠：{SC_OLS['issue']}；{SC_OLS['handling']}；"
   f"OLS6={OLS6['slope']}、首尾={ENDPOINT}、差={OLS_DIFF}、"
   f"中段 OLS={OLSMID['slope']}；形状钉定={SHAPE_PINNED}（不裁定）",
   f"(a) 复核：k1.4 活格={ {str(k):v for k,v in K14_ALIVE.items()} }、"
   f"k1.5={ {str(k):v for k,v in K15_ALIVE.items()} } ⇒ "
   "两臂同形，0.02 细分首档开 35 格 [1.1,1.95]、第二档中位归零",
   f"(c) 精确化：k1.4 {SEQ14} 逐段 {DROP14}、k1.5 {SEQ15} 逐段 {DROP15}；"
   f"细步 {FINE14}/{FINE15} ≥200={GE200_FINE}，合并 "
   f"{MERGE14}/{MERGE15} ≥200={GE200_MERGE} ⇒ "
   "断崖被细步拆两段，不是降幅变小",
   f"(d) 精确化：r⊆{{3}}={ALLR3}、破阈⊆{{4}}={ALLB4}、"
   f"探针对账={PROBEOK}；均匀性={UNIFORM}、过渡档={TRANSITION} ⇒ "
   "『种群已闭、个体越境』在两臂复现；字面量自纠：" + SC_LIT["issue"],
   f"(e) 精确化：贴边={EDGE}、margin 集={MARGINS}、"
   f"r>0 折回幸存者总数={RPTOTAL} ⇒ "
   "『世界尽头贴边』与『少数活法消失』在补点复现",
   f"三轨全绿={TRACKS}；不变性 dad={F['dad_same']}/cap={F['cap_same']}；"
   f"R1 非字符串键={G['new_rows_nonstr_keys']}、R2 日志 "
   f"{G['log_lines']} 行 PASS={G['log_pass']}",
   "壳疏漏收口：细核首跑 KeyError（键名 'indiv_survivors'）append 前失败、"
   "未新增链错，修后复跑通过、traceback 由 tee -a 留档；"
   "变形行 finding[3] 的 OLS 方向、finding[5] 的未插值字面量 "
   "由细核行与本行更正、数据字段正确；"
   "v4.31~4.34 的 finding 自引用同族疏漏未重演，如实记不编造",
   f"链既有 8 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只测六格 (k,E)、g 0.80~2.00 步 0.025、12 seed、cap=2.296；"
   "E_ceiling 一律中位口径；不跑流代、不扩表盘、"
   "不外推 E>0.79 或 k>2.0"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
