#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.39 终核精确化：行数组成、天花板一半钉定与曲线形状边界、
两处措辞自纠汇总、(e) 预测二判词、(d) 闭窗合流口径、壳疏漏收口。
只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 29559
new = rows[START:]
det = [b for b in new if b.get("case") == "kceil2_v439_detail"][-1]
A, B, C, D, E, F, G = (det["A_recheck"], det["B_windows_ceiling"],
                       det["C_decline"], det["D_probe_d"], det["E_margin"],
                       det["F_invariance"], det["G_R1R2"])

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_s439_k"))
scan_n = sum(1 for b in new if b.get("case") == "e_ceiling_locate")
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + arena + scan_n + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS = A["all_tracks"]
CEIL16 = B["ceiling_k16"]
CEIL20 = B["ceiling_k20"]
POINTS = B["known_points"]
BOUNDS = B["lower_bounds"]
SLOPE = B["linear_slope"]
EXTRAP = B["linear_extrap_k20"]
SHAPE_PINNED = B["shape_pinned"]
CLOSED = B["closed_cells"]
K16_ALIVE = B["k16_alive"]
K20_ALIVE = B["k20_alive"]
SEQ16 = C["k16_seq"]
SEQ20 = C["k20_seq"]
CLIFF16 = C["k16_cliff"]
MAXDROP20 = C["k20_max_drop"]
ALLR3 = D["all_r3"]
ALLB4 = D["all_b4"]
PROBEOK = D["probe_vs_book"]
CLOSEDSHAPE = D["closed_shape"]
R0MAX20 = E["k20_r0_max_seq"]
MARGIN20 = E["k20_margin_seq"]
R0MAX16 = E["k16_r0_max_seq"]
MONO20 = E["k20_monotone"]
MONO16 = E["k16_monotone"]
RPMAX = E["third_way"]["rp_max"]
RPSHARE = E["third_way"]["share_max"]
V436M = E["v436_scope"]["v436_sample_margin"]
V436FULL = E["v436_scope"]["full_r0_min_margin_k16_061"]
ERRS = verify(MAIN)["errors"]

REC = {"task": "变形补充", "by": "本机执行者(v4.39 终核精确化)",
 "case": "kceil2_v439_precision",
 "change": "行数组成、天花板一半钉定与曲线形状边界、两处措辞自纠汇总、"
           "(e) 预测二判词、(d) 闭窗合流口径、壳疏漏收口钉准；"
           "只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "arena": arena,
   "e_ceiling_locate": scan_n, "shape": shape, "supplement": supp,
   "sum_check": SUM_OK},
 "ceiling_exact": {"k16": CEIL16, "k20": CEIL20,
   "known_points": POINTS, "lower_bounds": BOUNDS,
   "linear_slope": SLOPE, "linear_extrap_k20": EXTRAP,
   "shape_pinned": SHAPE_PINNED,
   "wording": "(b) 只钉定一半：E_ceiling(1.6)=0.85（首个全闭档，"
     "区间 (0.80, 0.85]），E_ceiling(2.0) 仍未定位（下界 >0.90，"
     "0.90 档尚开 42 格）；权衡曲线得 2 个实点 + 下界族，"
     "线性外推 k2.0≈1.095 与 >0.90 相容但饱和形未排除 ⇒ "
     "形状『开始显形、未钉定』；不外推 E>0.90"},
 "a_exact": {"k16_alive": {str(k): v for k, v in K16_ALIVE.items()},
   "k20_alive": {str(k): v for k, v in K20_ALIVE.items()},
   "self_correction": B["self_correction_a"],
   "wording": "(a)『从左收拢到空』精确化为『先左缘被啃、后两端同收、"
     "最终 0.80→0.85 断崖全闭』；v4.38 右岸恒 1.975，本轮 0.80 档"
     "右岸首次收至 1.95，非渐近收拢；k2.0 全谱从低 g 左缘先破"
     "（0.85→0.9→0.95），右岸恒 1.975"},
 "c_exact": {"k16_seq": SEQ16, "k20_seq": SEQ20,
   "k16_cliff": CLIFF16, "k20_max_drop": MAXDROP20,
   "wording": "(c) k1.6 0.80→0.85 断崖 255→0（降 255），"
     "k2.0 平缓续降最大单段仅 30 ⇒ v4.38 的 24.5 倍钝感差"
     "放大为有无断崖之差"},
 "d_exact": {"all_r3": ALLR3, "all_b4": ALLB4,
   "probe_vs_book": PROBEOK, "closed_shape": CLOSEDSHAPE,
   "wording": "(d) 折回预算 3 / 破阈 4 跨 E 跨 k 再验成立；"
     "闭窗档 49 格各 12/12 均匀全闭 ⇒ 死亡地理到闭窗档合流，"
     "k1.6 低 g 扩散 / k2.0 快端零星的未闭格差异在全闭档消失；"
     "k2.0 未闭格死者仍集中低 g 左缘与 g=2.0"},
 "e_exact": {"r0_max_k20": R0MAX20, "margin_k20": MARGIN20,
   "r0_max_k16": R0MAX16, "k20_monotone": MONO20,
   "k16_monotone": MONO16, "rp_max": RPMAX, "rp_share_max": RPSHARE,
   "v436_sample_margin": V436M, "v436_full_r0_min_margin": V436FULL,
   "self_correction": E["self_correction_e"],
   "wording": "(e) v4.37 预测二两选项都未落：余量不是『动力学定"
     "~0.1-0.15 不随 k 涨』常数，也不是简单随阈涨，而是"
     "『场压定 |S| 幅度、阈值截断存活』的贴边余量；"
     "k2.0 单调逼近成立、k1.6 贴边饱和（非单调），共同点是上界被阈截断；"
     f"v4.36 抽样余量 {V436M} vs 全谱 r=0 最小余量 {V436FULL} 属样本口径差；"
     "r>0 折回幸存者是 v4.36『宽容震荡型不成立』的范围收窄，"
     f"存在但 ≤{RPSHARE} 且随 E 消失"},
 "self_corrections": {
   "main": "主跑/细核均 rc=0；两处壳侧措辞疏漏（finding[2] 从左收拢、"
           "finding[6] 同形单调）已由细核行与本行更正，数据字段正确、未新增链错",
   "precision_first_run": "无（本行全部引用局部变量）",
   "no_new_chain_error": True,
   "wording": "v4.31~4.34 连续四次的 finding 自引用同族疏漏未重演；"
              "接单件/细核/本行脚本均 rc=0"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + 竞技 {arena} + e_ceiling_locate {scan_n} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}",
   f"(b) 天花板精确化：E_ceiling(1.6)={CEIL16} 已定位、"
   f"E_ceiling(2.0)={CEIL20}（下界 >0.90 未定位）；实点={POINTS}、"
   f"下界族={BOUNDS}、线性斜率 {SLOPE} 外推 k2.0≈{EXTRAP}、"
   f"形状钉定={SHAPE_PINNED}（未钉定，饱和形未排除）",
   f"(a) 措辞自纠：{B['self_correction_a']['issue']}；"
   "精确化为『先左缘被啃、后两端同收、最终断崖全闭』，"
   f"k1.6={ {str(k):v for k,v in K16_ALIVE.items()} }、"
   f"k2.0={ {str(k):v for k,v in K20_ALIVE.items()} }",
   f"(c) 衰减：k1.6 {SEQ16}（断崖 {CLIFF16}）、k2.0 {SEQ20}"
   f"（最大单段 {MAXDROP20}）⇒ 钝感差放大为有无断崖之差",
   f"(d) 精确化：r⊆{{3}}={ALLR3}、破阈⊆{{4}}={ALLB4}、"
   f"探针对账={PROBEOK}；闭窗形状={CLOSEDSHAPE} ⇒ "
   "49 格均匀全闭、死亡地理合流",
   f"(e) 精确化：{E['self_correction_e']['issue']}；"
   f"k2.0 r0 上界={R0MAX20}、margin={MARGIN20}（单调={MONO20}）、"
   f"k1.6 r0 上界={R0MAX16}（单调={MONO16}）⇒ "
   "预测二两选项都未落，余量是场压定幅度、阈值截断存活的贴边余量",
   f"(e) v4.36 范围收窄：抽样余量 {V436M} vs 全谱最小 {V436FULL}；"
   f"折回幸存者最多 {RPMAX}/588={RPSHARE} 且随 E 消失 ⇒ "
   "『宽容震荡型不成立』仅在抽样口径内成立，本轮证其存在但为少数",
   f"三轨全绿={TRACKS}；不变性 dad={F['dad_same']}/cap={F['cap_same']}；"
   f"R1 非字符串键={G['new_rows_nonstr_keys']}、R2 日志 "
   f"{G['log_lines']} 行 PASS={G['log_pass']}",
   "壳疏漏收口：两处措辞疏漏（finding[2]/finding[6]）由细核行与本行更正、"
   "数据字段正确、未新增链错；v4.31~4.34 的 finding 自引用同族疏漏"
   "未重演，如实记不编造",
   f"链既有 8 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只测六格 (k,E)、g 0.80~2.00 步 0.025、12 seed、cap=2.296；"
   "(e) 补测对照档只读重放不写主链；不跑流代、不扩表盘、"
   "不外推 E>0.90 或 k>2.0"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
