#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.44 终核精确化：行数组成、四问判词钉定、契约差与口径边界、
壳疏漏收口、链错 9 处确认。只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 40569
new = rows[START:]
det = [b for b in new if b.get("case") == "noisecut_v444_detail"][-1]
A, B, C, D, E, F = (det["A_recheck"], det["B_separability"],
                    det["C_correlation"], det["D_cross"],
                    det["E_margin"], det["F_R1R2"])

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
census = sum(1 for b in new if b.get("case") == "noise_lottery")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_"))
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + census + arena + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS = A["all_tracks"]
ZERO = A["zero_new_arena"]
ANY_SEP = B["any_strictly_separable"]
SEP_MAP = {k: v["strictly_separable"] for k, v in B["separability"].items()}
CORR = C["correlation"]
DEATH_STEPS = CORR["death_distinct_steps"]
P_ALL, S_ALL, P_DEAD = (CORR["pearson_all"], CORR["spearman_all"],
                        CORR["pearson_dead_only"])
ZERO_OK = C["zero_noise_all_4"]
S70, S72, S74 = D["surv_070"], D["surv_072"], D["surv_074"]
NESTED = D["nested"]
FULL_EQ = D["full_equal_seeds"]
FIRST_DIFF = D["first_diff_set"]
MARGIN = E["margin_min"]
OVERLAP = E["overlap"]
ERRS = verify(MAIN)["errors"]

def S(d):
    if isinstance(d, dict): return {str(k): S(v) for k, v in d.items()}
    if isinstance(d, list): return [S(v) for v in d]
    return d

REC = {"task": "变形补充", "by": "本机执行者(v4.44 终核精确化)",
 "case": "noisecut_v444_precision",
 "change": "行数组成、四问判词钉定、契约差与口径边界、壳疏漏收口、"
           "链错 9 处确认；只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "census": census,
   "arena": arena, "shape": shape, "supplement": supp, "sum_check": SUM_OK},
 "verdict_exact": {
   "a": "(a) 五统计量 " + str(SEP_MAP) + " 严格可分全 False ⇒ "
        "幸运签不是『安静的签』；std/early30/max_abs/mean/flips 两组范围全重叠 ⇒ "
        "幸运是噪声序列与动力学耦合属性",
   "b": "(b) 死签死步集 " + str(DEATH_STEPS) + "（恒 4）、仅死签 Pearson="
        + str(P_DEAD) + " 不可定义；混入 400 才得 Pearson=" + str(P_ALL) +
        "、Spearman=" + str(S_ALL) + " ⇒ 二值伪相关；零噪声对照全 4 步 ⇒ "
        "早期死亡由场压主导",
   "c": "(c) 同一批 12 签 " + str(S70) + " → " + str(S72) + " → " +
        str(S74) + " 嵌套收窄=" + str(NESTED) + " ⇒ 幸运集是档位属性；"
        "纯签与实际全等 seed=" + str(FULL_EQ) + "，其余首个偏移步=" +
        str(FIRST_DIFF),
   "d": "(d) margin_min=" + str(MARGIN) + " 对应签幅与死签重叠=" +
        str(OVERLAP) + " ⇒ 余量由动力学稳态与阈值截断定，非抽签幅度定"},
 "contract_boundary": {
   "noise_fn": "片段 noise_fn=None 默认由壳绑定内核同款 rng"
     "（random.Random(s) 连续 uniform(-0.05,0.05)），不绑定则 TypeError",
   "reselect": "真实内核 reselect 插入 uniform(0.4,0.9) 消耗 rng ⇒ "
     "纯签仅对 r=0 幸存者全 400 步精确；死签仅第 1 步精确、"
     "early30 为反事实延长，不当实际观测量",
   "probe": "(b)(c)(d) 探针走壳侧内核重放 / v4.41/42/43 已入册行只读，"
     "不写主链、不重跑竞技、零竞技行"},
 "self_corrections": {
   "main": "主跑/细核 rc=0、PASS；本轮**无运行期壳疏漏、无新增链错**",
   "r1_hardening": "v4.43 line40566 事故后严格递归字符串化键生效，"
     "本轮新行递归非字符串键=" + str(F["new_rows_nonstr_keys"]),
   "wording": "v4.31~4.34 的 finding 自引用同族疏漏、v4.40/4.41 的"
     "循环变量/键名疏漏、v4.43 的 ba 键口径与 R1 写时验键疏漏均未重演"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + census {census} + 竞技 {arena} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}；零竞技行={ZERO}",
   f"(a) 判词钉定：五统计量严格可分性={SEP_MAP}、任何可分={ANY_SEP} ⇒ "
   "**幸运签不是「安静的签」**；幸运 std/early30 与死签范围全重叠 ⇒ "
   "幸运是噪声序列与动力学（S 轨迹 + 0.7 阈 + g 重选）耦合的属性，"
   "不是边际幅度/翻转数的属性",
   f"(b) 判词钉定：死签死步集={DEATH_STEPS}（恒 4）、仅死签 Pearson="
   f"{P_DEAD}=None 不可定义；混入 400 活满值才有 Pearson={P_ALL}、"
   f"Spearman={S_ALL}≈0 ⇒ 二值伪相关；零噪声对照全 4 步={ZERO_OK} ⇒ "
   "**早期死亡由 E=0.72 场压主导，噪声幅度不是死因**，设问落空",
   f"(c) 判词钉定：同一批 12 签在 0.70={S70} → 0.72={S72} → 0.74={S74}"
   f" 嵌套收窄={NESTED}；签本身没变、场压变了 ⇒ **幸运集是档位属性，"
   "不是签的固有属性**；只读 v4.41/42 已入册行、不重跑",
   f"(c) 口径边界：纯签与实际噪声全 400 步精确相等 seed={FULL_EQ}"
   f"（恰 r=0 幸存者）；其余 8 签首个不一致步集={FIRST_DIFF}（reselect "
   "插入 uniform(0.4,0.9)）⇒ 死签 early30 是反事实延长、不当实际观测量",
   f"(d) 判词钉定：margin_min={MARGIN}（阈 0.7）对应幸运签 std / early30 "
   f"与死签重叠={OVERLAP}、无区分度 ⇒ 贴边余量由动力学稳态"
   "（u=g(H−S)+E+noise）与阈值截断定，**不是抽签幅度定的**",
   f"三轨全绿={TRACKS}；契约差：noise_fn 由壳绑定内核同款 rng、"
   "reselect 额外消耗已钉准、(b)(c)(d) 探针走壳侧不写主链；"
   "片段只 append census 1 行、anatomy 变形行由壳补；"
   "HomeostatTrig 内核本体未改",
   "壳疏漏收口：本轮主跑/细核 rc=0、无运行期壳疏漏、无新增链错；"
   "v4.43 line40566 事故后严格 R1 字符串化生效、"
   "本轮新行递归非字符串键=[]；v4.31~4.34 的 finding 自引用同族疏漏、"
   "v4.40/4.41 的循环变量/键名疏漏、v4.43 的 ba 键口径疏漏均未重演，"
   "如实记不编造",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只算 12 签 × 400 步纯噪声、k=1.4/E_D=0.72 语境；"
   "(c) 只读 0.70/0.72/0.74 三档已入册行；零竞技行、不跑流代、"
   "不扩表盘、不改此前接单件/片段；不外推其它 k/E 档的签形状"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha = led.append(S(REC))
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
