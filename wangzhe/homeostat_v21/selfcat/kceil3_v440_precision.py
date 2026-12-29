#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.40 终核精确化：行数组成、4 实点曲线裁定边界、(c) 逐段降幅自纠、
(d) 均匀性分层、(e) 贴边终局口径、壳疏漏收口。只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 33097
new = rows[START:]
det = [b for b in new if b.get("case") == "kceil3_v440_detail"][-1]
A, B, C, D, E, F, G = (det["A_recheck"], det["B_curve"], det["C_decline"],
                       det["D_probe_d"], det["E_margin"], det["F_invariance"],
                       det["G_R1R2"])

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_s440_k"))
scan_n = sum(1 for b in new if b.get("case") == "e_ceiling_curve_ends")
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + arena + scan_n + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS = A["all_tracks"]
CEIL20 = B["ceiling_k20"]
CEIL13 = B["ceiling_k13"]
POINTS = B["points"]
SLOPES = B["slopes"]
OVERALL = B["overall_slope"]
EXTRAP = B["v439_extrap"]
EXTRAP_ERR = B["extrap_error"]
SHAPE_PINNED = B["shape_pinned"]
INT20 = B["interval_k20"]
INT13 = B["interval_k13"]
K20_ALIVE = B["k20_alive"]
K13_ALIVE = B["k13_alive"]
SEQ20 = C["k20_seq"]
SEQ13 = C["k13_seq"]
DROP20 = C["k20_drops"]
DROP13 = C["k13_drops"]
D063066 = C["k13_drop_063_066"]
D066070 = C["k13_drop_066_070"]
D100105 = C["k20_drop_100_105"]
SC_C = C["self_correction"]
ALLR3 = D["all_r3"]
ALLB4 = D["all_b4"]
PROBEOK = D["probe_vs_book"]
UNIFORM = D["uniform"]
NONUNIFORM = D["nonuniform"]
EDGE = E["edge"]
MARGINS = E["margin_set"]
RPTOTAL = E["rp_total"]
NONMONO = E["nonmonotone"]
ERRS = verify(MAIN)["errors"]

REC = {"task": "变形补充", "by": "本机执行者(v4.40 终核精确化)",
 "case": "kceil3_v440_precision",
 "change": "行数组成、4 实点曲线裁定边界、(c) 逐段降幅自纠、"
           "(d) 均匀性分层、(e) 贴边终局口径、壳疏漏收口钉准；"
           "只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "arena": arena,
   "e_ceiling_curve_ends": scan_n, "shape": shape, "supplement": supp,
   "sum_check": SUM_OK},
 "curve_exact": {"ceil_k20": CEIL20, "ceil_k13": CEIL13,
   "intervals": {"k2.0": INT20, "k1.3": INT13},
   "points": POINTS, "slopes": SLOPES, "overall": OVERALL,
   "v439_extrap": EXTRAP, "extrap_error": EXTRAP_ERR,
   "shape_pinned": SHAPE_PINNED,
   "wording": "(b) 4 实点齐全：E_ceiling(2.0)=1.05、E_ceiling(1.3)=0.66；"
     "分段斜率 0.55/0.6333/0.50、整体 0.5563；v4.39 外推 1.095 "
     "高估 0.045 ⇒ 近似线性 + 高段趋缓（饱和苗头），低段 0.55 "
     "比整体略缓（答『基本持平、略缓』）；受闭窗区间 0.05/0.03 "
     "档位分辨率限制，**不裁定严格线性、也不裁定饱和**"},
 "c_exact": {"k20_seq": SEQ20, "k20_drops": DROP20,
   "k13_seq": SEQ13, "k13_drops": DROP13,
   "drop_063_066": D063066, "drop_066_070": D066070,
   "drop_100_105": D100105,
   "self_correction": SC_C,
   "wording": "(c) 变形行 finding[4] 把 169 用了两次："
     "0.63→0.66 实为 158（327−169）、0.66→0.70 才是 169；"
     "按 E 档对齐后数据字段正确、不回改旧行；"
     "k2.0 1.00→1.05 断崖 257 打破 v4.39『最大单段 −30』，"
     "钝感差只在非天花板段成立"},
 "d_exact": {"all_r3": ALLR3, "all_b4": ALLB4,
   "probe_vs_book": PROBEOK, "uniform": UNIFORM,
   "nonuniform": NONUNIFORM,
   "wording": "(d) 折回预算 3 / 破阈 4 到曲线两头成立；"
     "4 个闭窗档中 3 个 49 格 12/12 均匀合流，"
     "k1.3@0.66 非均匀（中位全闭、169 个体越境）⇒ "
     "『种群已闭、个体越境』过渡档，不冒充均匀闭窗档"},
 "e_exact": {"edge": EDGE, "margin_set": MARGINS,
   "nonmonotone_seq": NONMONO, "rp_total": RPTOTAL,
   "wording": "(e)『世界尽头贴边』在两头复现：margin 集含 0.0，"
     "k2.0@0.95 上界正好触阈、@1.00 为 0.0037、k1.3@0.66 为 0.0035；"
     "接续 v4.39 的 0.90=0.0004 得 0.0004→0.0→0.0037 贴边震荡，"
     "不是单调吃光；本轮 r>0 折回幸存者总数为 0 ⇒ "
     "v4.39 的少数第三种活法到曲线两头消失"},
 "self_corrections": {
   "main": "主跑 rc=0；壳侧两笔疏漏：",
   "detail_first_run": "细核脚本首跑 NameError: name 'p' is not defined "
     "（D 段 uniform 字典引用了循环外变量 p），append 前失败、"
     "未写主链、未新增链错；改为 dprobes[k] 后复跑通过，"
     "traceback 由 tee -a 留档",
   "finding_4": "变形行 finding[4] 逐段降幅措辞错位，"
     "由细核行与本行更正，数据字段本身正确",
   "no_new_chain_error": True,
   "wording": "v4.31~4.34 连续四次的 finding 自引用同族疏漏未重演"
              "（本轮疏漏是循环变量引用，不同族）"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + 竞技 {arena} + e_ceiling_curve_ends {scan_n} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}",
   f"(b) 曲线精确化：E_ceiling(2.0)={CEIL20} {INT20}、"
   f"E_ceiling(1.3)={CEIL13} {INT13}，4 实点={POINTS}；"
   f"分段斜率={SLOPES}、整体={OVERALL}、v4.39 外推 {EXTRAP} "
   f"高估 {EXTRAP_ERR} ⇒ 近似线性 + 高段趋缓（饱和苗头），"
   f"低段基本持平略缓；形状钉定={SHAPE_PINNED}（不裁定线性/饱和）",
   f"(a) 复核：k2.0 活格={ {str(k):v for k,v in K20_ALIVE.items()} }、"
   f"k1.3={ {str(k):v for k,v in K13_ALIVE.items()} }；"
   "k2.0 顶端断崖 1.00→1.05、k1.3 低段断崖 0.63→0.66（中位）",
   f"(c) 自纠：{SC_C['issue']}；{SC_C['handling']}；"
   f"k13 逐段={DROP13}（0.63→0.66={D063066}、0.66→0.70={D066070}）、"
   f"k20 逐段={DROP20}（1.00→1.05={D100105} 打破 −30）",
   f"(d) 精确化：r⊆{{3}}={ALLR3}、破阈⊆{{4}}={ALLB4}、"
   f"探针对账={PROBEOK}；均匀性={UNIFORM}、非均匀={NONUNIFORM} ⇒ "
   "3 个闭窗档合流、k1.3@0.66 为越境过渡档",
   f"(e) 精确化：贴边={EDGE}、margin 集={MARGINS}（含 0.0）；"
   f"接续 {NONMONO} 为贴边震荡非单调；r>0 折回幸存者总数={RPTOTAL} ⇒ "
   "v4.39 少数第三种活法到两头消失",
   f"三轨全绿={TRACKS}；不变性 dad={F['dad_same']}/cap={F['cap_same']}；"
   f"R1 非字符串键={G['new_rows_nonstr_keys']}、R2 日志 "
   f"{G['log_lines']} 行 PASS={G['log_pass']}",
   "壳疏漏收口：细核首跑 NameError（循环变量 p）append 前失败、"
   "未新增链错，修后复跑通过、traceback 由 tee -a 留档；"
   "finding[4] 措辞错位由细核行与本行更正、数据字段正确；"
   "v4.31~4.34 的 finding 自引用同族疏漏未重演，如实记不编造",
   f"链既有 8 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只测六格 (k,E)、g 0.80~2.00 步 0.025、12 seed、cap=2.296；"
   "E_ceiling 一律中位口径；不跑流代、不扩表盘、"
   "不外推 E>1.05 或 k>2.0"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
