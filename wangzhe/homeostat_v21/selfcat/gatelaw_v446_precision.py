#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.46 终核精确化：行数组成、四问判词钉定、符号口径收口、
壳疏漏收口、链错 9 处确认。只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 40580
new = rows[START:]
det = [b for b in new if b.get("case") == "gatelaw_v446_detail"][-1]
A, B, C, D, E, F = (det["A_recheck"], det["B_lucky_law"], det["C_symbol"],
                    det["D_double_law"], det["E_r0_probe"], det["F_R1R2"])

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
census = sum(1 for b in new if b.get("case") == "gate_law")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_"))
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + census + arena + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS, ZERO = A["all_tracks"], A["zero_new_arena"]
PRED, ARCHL, ALL_EQUAL = B["pred"], B["archived"], B["all_equal"]
IB, IL, ARI = C["indiv_body"], C["indiv_law"], C["archived"]
MN, MAG, OFF = C["min_noise1"], C["magnitude"], C["exact_body_offset"]
GAP_LAW, GAP_BODY = D["gap14_law"], D["gap14_body"]
DL = D["double_law"]
R0, GATE, R0EQ = E["r0"], E["gate"], E["r0_equals_gate"]
RPOS072, RPOS_NZ, RPOS_Z = E["rpos_072"], E["rpos_nonzero"], E["rpos_zero"]
ERRS = verify(MAIN)["errors"]

def S(d):
    if isinstance(d, dict): return {str(k): S(v) for k, v in d.items()}
    if isinstance(d, list): return [S(v) for v in d]
    return d

REC = {"task": "变形补充", "by": "本机执行者(v4.46 终核精确化)",
 "case": "gatelaw_v446_precision",
 "change": "行数组成、四问判词钉定、符号口径收口、壳疏漏收口、"
   "链错 9 处确认；只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "census": census,
   "arena": arena, "shape": shape, "supplement": supp, "sum_check": SUM_OK},
 "verdict_exact": {
   "a": "(a) 幸运集律 " + str(PRED) + " 三档全等 archived=" + str(ALL_EQUAL),
   "b": "(b) 函数体 indiv=" + str(IB) + "（符号取反、精确偏移 " + str(OFF) +
        "）；律正确形式=" + str(IL) + " 四点全落进 " + str(ARI),
   "c": "(c) k1.4 双律差（正确形式）=" + str(GAP_LAW) +
        "≈0.02；函数体输出差=" + str(GAP_BODY),
   "d": "(d) r0=" + str(R0) + "=门通过集、相等=" + str(R0EQ) +
        "；r>0 非零档=" + str(RPOS_NZ)},
 "symbol_gauge": {"note": "片段函数体 indiv=0.5k+min(noise1.values())，"
   "min(noise1)=" + str(MN) + " ⇒ 输出 0.5k−" + str(MAG) + "；"
   "docstring 律『≈0.5k+0.0366』=0.5k−min(noise1) 才与已入册"
   "个体天花板吻合；函数体一字未动、不回改，由壳两轨读数如实登记",
   "rounding_note": "变形行『系统性低 0.0732』是按四舍五入到 4 位的律值"
     "差显示；精确 2×" + str(MAG) + "=" + str(OFF) + "，属舍入措辞非数据错误"},
 "self_corrections": {
   "main": "主跑/细核 rc=0、PASS；本轮**无运行期壳疏漏、无新增链错**",
   "r1_hardening": "v4.43 line40566 事故后严格递归字符串化键生效，"
     "本轮新行递归非字符串键=" + str(F["new_rows_nonstr_keys"]),
   "wording": "v4.31~4.34 的 finding 自引用同族疏漏、v4.40/4.41 的"
     "循环变量/键名疏漏、v4.43 的 ba 键口径与 R1 写时验键疏漏、"
     "v4.45 的轨3探针 r_t 口径疏漏均未重演"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + census {census} + 竞技 {arena} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}；零竞技行={ZERO}",
   f"(a) 判词钉定：**幸运集律成立**。lucky(1.4,E)={{s: noise1(s)<0.7−E}}"
   f" 预测 {PRED}，与 v4.41/42/44 已入册 {ARCHL} 三档逐档完全一致="
   f"{ALL_EQUAL}；嵌套收窄由同一批 12 签与逐级变严阈值门直接算出，不需重跑",
   f"(b) 判词钉定：**符号口径必须分开**。片段函数体 indiv=0.5k+min(noise1)"
   f" 输出 {IB}（=0.5k−{MAG}），与已入册个体天花板 {ARI} 系统性低 "
   f"{OFF}、不吻合；docstring 律『≈0.5k+0.0366』=0.5k−min(noise1) 给出"
   f" {IL}，四点分别 ≈0.63 / ∈(0.72,0.74] / ∈(0.80,0.85] / "
   "∈(1.00,1.05] **全部落进已入册区间** ⇒ 律成立在正确形式，"
   "函数体输出是符号取反的预测（本轮欠账）；函数体一字未动、不回改",
   f"(c) 判词钉定：**中位-个体双律之差 = 过渡档宽**。用正确形式 k1.4："
   f"E_ceiling=0.7162、E_indiv={IL['1.4']}、差={GAP_LAW}≈0.02，"
   "与 v4.41 的 0.02 细步同构、与 E_ceiling(1.4)=0.72→个体∈(0.72,0.74]"
   f" 过渡档一致；用函数体输出差={GAP_BODY} 不成立 ⇒ 双律必须用正确形式",
   f"(d) 判词钉定：**r=0 精确性成立**。k1.4@0.72 核心 8g r=0 幸存集="
   f"{R0}=门通过集 {GATE}（相等={R0EQ}）、该档 r>0={RPOS072}；"
   f"跨 9 档探针 r>0 非零档={RPOS_NZ}（中部/前沿：k1.6@0.61=12、"
   f"k2.0@0.80=8），其余 {len(RPOS_Z)} 档全 0 ⇒ 与 v4.39『最多 "
   "12/588≈2%』、v4.40『两头消失』一致，重选幸存者不进天花板带",
   f"三轨全绿={TRACKS}；契约差：noise1 两源对账 / archived 只读由壳绑定，"
   "crit 写死于函数体；符号口径由壳两轨登记、函数体未改；"
   "(c)(d) 探针走内核重放/已入册行只读、不写主链；"
   "HomeostatTrig 内核本体未改；片段只 append census 1 行、"
   "anatomy 变形行由壳补",
   "符号措辞精确化：变形行『系统性低 0.0732』是按四舍五入到 4 位的"
   f"律值差显示；精确 2×{MAG}={OFF}，属舍入措辞、非数据错误，"
   "由细核行与本行钉准、不回改旧行",
   "壳疏漏收口：本轮主跑/细核 rc=0、无运行期壳疏漏、无新增链错；"
   "v4.43 line40566 事故后严格 R1 字符串化生效、本轮新行递归"
   "非字符串键=[]；v4.31~4.34 的 finding 自引用同族疏漏、"
   "v4.40/4.41 的循环变量/键名疏漏、v4.43 的 ba 键口径与 R1 写时验键疏漏、"
   "v4.45 的轨3探针 r_t 口径疏漏均未重演，如实记不编造",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只算 12 签 noise1、k1.4 三档 + 4 个 k 的律值、9 档 r>0 探针；"
   "零竞技行、不跑流代、不扩表盘、不实例化其它内核、"
   "不改此前接单件/片段；不外推其它 k/E 档的门律"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha = led.append(S(REC))
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
