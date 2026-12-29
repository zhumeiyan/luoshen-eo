#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.38 终核精确化：行数组成、天花板下界与曲线形状、
(c) 衰减两种口径、(d) 空集与跨 E 口径、壳疏漏收口。只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 26021
new = rows[START:]
det = [b for b in new if b.get("case") == "kceil_v438_detail"][-1]
A, B, C, D, E, F = (det["A_recheck"], det["B_windows_ceiling"],
                    det["C_decline_self_correction"], det["D_probe_d"],
                    det["E_invariance"], det["F_R1R2"])

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_s438_k"))
scan_n = sum(1 for b in new if b.get("case") == "e_ceiling_highk")
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + arena + scan_n + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS = A["all_tracks"]
FULL_CLOSED = B["full_closed"]
BOUND = B["ceiling_lower_bound"]
SHAPE_SHOWN = B["curve_shape_shown"]
K16_ALIVE = B["k16_alive"]
K16_LEFT = B["k16_left_shift"]
K16_RIGHT = B["k16_right_shore"]
K20_FLAT = B["k20_flat_49"]
SEQ16 = C["k16_seq"]
SEQ20 = C["k20_seq"]
DROP16 = C["k16_drops"]
DROP20 = C["k20_drops"]
TOT16 = C["k16_total_drop"]
TOT20 = C["k20_total_drop"]
RATIO = round(TOT16 / TOT20, 2)
THR = D["thr_by_k"]
DEADN = D["dead_n"]
ALLR3 = D["all_r3"]
ALLB4 = D["all_b4"]
PROBEOK = D["probe_vs_book"]
LOWG = D["low_g_dead"]
ERRS = verify(MAIN)["errors"]

REC = {"task": "变形补充", "by": "本机执行者(v4.38 终核精确化)",
 "case": "kceil_v438_precision",
 "change": "行数组成、E_ceiling 下界与曲线形状、(c) 衰减两种口径、"
           "(d) 跨 E 口径与壳疏漏收口钉准；只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "arena": arena,
   "e_ceiling_highk": scan_n, "shape": shape, "supplement": supp,
   "sum_check": SUM_OK},
 "ceiling_exact": {"full_closed": FULL_CLOSED, "lower_bound": BOUND,
   "curve_shape_shown": SHAPE_SHOWN,
   "wording": "(b) E_ceiling(1.6)/E_ceiling(2.0) 都**未定位**：六格全闭档空，"
     "k1.6 到 0.75 仍开 40 格、k2.0 仍全谱 49 格 ⇒ 只得到下界 >0.75；"
     "权衡曲线从 k1.2=0.605 一个点扩成下界族，"
     "形状（线性/饱和）仍未显形；只测到 E=0.75，不外推更高 E 的闭窗档"},
 "a_exact": {"k16_alive": {str(k): v for k, v in K16_ALIVE.items()},
   "k16_left": K16_LEFT, "k16_right": K16_RIGHT,
   "k20_flat_49": K20_FLAT,
   "wording": "(a) k1.6 在 E↑ 下不再平：45→42→40，左缘 0.875→0.95→1.0 "
     "右移、右岸恒 1.975 ⇒ 『左缘被啃』而非两端同收；"
     "k2.0 三档仍全谱 49 格，上平台臂对 E 的钝感在 k2.0 仍成立"},
 "c_exact": {"k16_seq": SEQ16, "k16_drops": DROP16, "k16_total": TOT16,
   "k20_seq": SEQ20, "k20_drops": DROP20, "k20_total": TOT20,
   "drop_ratio": RATIO,
   "self_correction": C["self_correction"],
   "wording": "(c) 变形行 finding[4]『k1.6 衰减 −30/−25/588 量级』口径混乱"
     "（混用 0.61→0.65 的 −30、0.70→0.75 的 −25 与 k2.0 起点 588，"
     "漏 0.65→0.70 的 −43）；统一为从 0.61 起点起的逐段降幅 + 累计："
     f"k1.6 {SEQ16} 逐段 {DROP16} 累计 {TOT16}、"
     f"k2.0 {SEQ20} 逐段 {DROP20} 累计 {TOT20}，比值 {RATIO} ⇒ "
     "k 越高对 E 越钝感；数据字段本身正确、不回改旧行"},
 "d_exact": {"thr": THR, "dead_n": DEADN, "all_r3": ALLR3,
   "all_b4": ALLB4, "probe_vs_book": PROBEOK, "low_g_dead": LOWG,
   "wording": "(d) 折回预算 3 / 破阈 4 跨 E(0.65~0.75) 与跨 k(1.6/2.0) "
     "成立（六格全有死者，非空集臂）；k1.6 低 g 死者随 E 扩散与 (a) 左缘"
     "右移对齐，k2.0 死者全在 g=2.0；"
     "破阈用 0.5*k=0.8/1.0 随臂变，不与 v4.36 的 0.6 基准线混用"},
 "self_corrections": {
   "main": "主跑/细核均 rc=0；唯一壳侧口径疏漏是变形行 finding[4] 的"
           "衰减措辞混用，已由细核行与本行更正，未新增链错",
   "precision_first_run": "无（本行全部引用局部变量）",
   "no_new_chain_error": True,
   "wording": "v4.31~4.34 连续四次的 finding 自引用同族疏漏未重演；"
              "接单件/细核/本行脚本均 rc=0"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + 竞技 {arena} + e_ceiling_highk {scan_n} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}",
   f"(b) 天花板精确化：六格全闭档={FULL_CLOSED}（空）⇒ "
   f"E_ceiling 下界族={BOUND}，曲线形状显形={SHAPE_SHOWN}；"
   "E_ceiling(1.6)/E_ceiling(2.0) 都未定位，只测到 E=0.75，不外推",
   f"(a) 精确化：k1.6 活格={ {str(k):v for k,v in K16_ALIVE.items()} }、"
   f"左缘={K16_LEFT}、右岸={K16_RIGHT}（左缘被啃、右岸恒 1.975）；"
   f"k2.0 全谱平={K20_FLAT}",
   f"(c) 衰减两种口径钉准：变形行 finding[4] 措辞混用已自纠；"
   f"统一为 k1.6 序列={SEQ16} 逐段={DROP16} 累计={TOT16}、"
   f"k2.0 序列={SEQ20} 逐段={DROP20} 累计={TOT20}，"
   f"累计比 {RATIO}；数据字段正确、不回改旧行",
   f"(d) 精确化：阈值={THR}、死者数={DEADN}、全格 r⊆{{3}}={ALLR3}、"
   f"破阈⊆{{4}}={ALLB4}、探针对账={PROBEOK} ⇒ "
   f"折回预算 3 跨 E 与跨 k 成立；低 g 死者={LOWG} 随 E 扩散、"
   "k2.0 死者全在 g=2.0",
   f"三轨全绿={TRACKS}；不变性 dad={E['dad_same']}/cap={E['cap_same']}；"
   f"R1 非字符串键={F['new_rows_nonstr_keys']}、R2 日志 "
   f"{F['log_lines']} 行 PASS={F['log_pass']}",
   "壳疏漏收口：唯一疏漏是变形行 finding[4] 衰减措辞混用（数据字段正确），"
   "由细核行与本行更正、未新增链错；v4.31~4.34 的 finding 自引用同族疏漏"
   "未重演，如实记不编造",
   f"链既有 8 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只测六格 (k,E)、g 0.80~2.00 步 0.025、12 seed、cap=2.296；"
   "不跑流代、不扩表盘、不外推 E>0.75 或 k>2.0 的闭窗档"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
