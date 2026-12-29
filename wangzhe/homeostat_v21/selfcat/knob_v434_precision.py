#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.34 终核精确化：空带 continuous 口径、seed 覆盖、
(d) 机制措辞、行数组成钉准。只据已入册行只读复算；不重跑片段。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import knob_v434_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
det = [b for b in new if b.get("case") == "knob_v434_detail"][-1]
A, B, C, D, F = (det["A_recheck"], det["B_k12"], det["C_bands"],
                 det["D_seed"], det["F_R1R2"])
scans = [b for b in new if b.get("case") == "knob_scan"]

start = M.START
end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_s434_k"))
scan_n = sum(1 for b in new if b.get("case") == "knob_scan")
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + arena + scan_n + shape + supp == len(new)

# 关键精确化量（全部局部变量，避免 finding 自引用）
open_arms = [1.3, 1.4]
k13 = C["arms"]["k1.3"]
k14 = C["arms"]["k1.4"]
v425_060 = [1.1, 1.925]
MED_MID_13 = [x for x in k13["med_distinct"] if x not in (4, 400)]
MED_MID_14 = [x for x in k14["med_distinct"] if x not in (4, 400)]
SEED_N = {k: D[k]["n_seed"] for k in D}
INDIV = {k: C["arms"][k]["indiv_surv"] for k in C["arms"]}
BOTH_SINGLE = k13["continuous"] and k14["continuous"]

# 壳疏漏（首跑）：finding 内仍有一处自引用尚未定义的 REC → NameError，
# append 前失败、未写主链；traceback 由 tee -a 留在 knob_v434_precision.log。
# v4.31(rec)/v4.32(E_)/v4.33(REC) 之后第四次同族『finding 自引用未定义变量』，
# 如实登记、不掩盖。
FIRST_RUN_ERR = "NameError: name 'REC' is not defined（finding 自引用，第四次同族）"

REC = {"task": "变形补充", "by": "本机执行者(v4.34 终核精确化)",
 "case": "knob_v434_precision",
 "change": "空带 continuous 口径、seed 覆盖、(d) 机制措辞、行数组成钉准；"
           "只据已入册行只读复算，不重跑片段",
 "line_composition": {"start": start, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "arena": arena,
   "knob_scan": scan_n, "shape": shape, "supplement": supp,
   "sum_check": SUM_OK},
 "continuous_exact": {
   "note": "细核 C_bands 中 k0.9~k1.2 的 continuous=False 是空带平凡结论，"
           "不是『窗不连续』；只有 k1.3/k1.4 的非空带 continuous=True 才含地形信息",
   "k13": k13["bands"], "k14": k14["bands"],
   "both_single_band": BOTH_SINGLE},
 "seed_exact": {"seed_n": SEED_N,
   "wording": "k1.2 的 400 幸存者只覆盖 5 个 seed（v4.32 的笛卡尔结构）；"
     "k1.3 扩到 11、k1.4 到全 12，且各 seed 幸存数≈该臂活格数 ⇒ "
     "抬高 k 把『少数 seed 的越境』变成『几乎全 seed × 连续 g 带』的种群级窗，"
     "这是中位口径开窗的个体层机制"},
 "d_exact": {"v425_k12_E060": v425_060,
   "k12_E061": "空（全离决）", "k13_window": k13["window"],
   "k14_window": k14["window"],
   "med_mid_k13": MED_MID_13, "med_mid_k14": MED_MID_14,
   "indiv_surv": INDIV,
   "wording": "片段 (d) 问『锁区开窗机制在悬崖边剩多少效力』："
     "k1.2 在 0.60 宽窗 [1.1,1.925]、在 0.61 中位全闭但个体仍活 167 ⇒ "
     "效力先退到个体层而非直接归零；k1.3/1.4 在 0.61 重开连续宽窗"
     "（39/42 活格）⇒ 不是单调衰减到零，是 k 与 E_D 场压的相对关系——"
     "抬高触发阈值可把种群重新搬进越境带"},
 "verdict_exact": {"all_closed": False, "open_arms": open_arms,
   "branch": "任一臂开窗 ⇒ 新形态：旋钮能把种群搬进越境带",
   "wording": "『悬崖对旋钮绝对、归场压』未落；种群悬崖 0.605 只对 k1.2 "
              "这一机器变体成立，不冒充场压绝对墙；"
              "本轮只扫 E_D=0.61 一档，不外推更高 E_D 的 k 响应"},
 "self_correction": {"issue": "细核 finding 把空带的 continuous=False 与"
   "非空带并列展示，易被读成窗不连续",
   "handling": "本行钉成『空带平凡结论』；只增不删、不回改细核行、"
              "不重跑片段", "shell_failures": 1,
   "precision_first_run": FIRST_RUN_ERR,
   "wording": "主跑/细核均 rc=0，但本精确化脚本首跑重演 v4.31/v4.32/v4.33 "
             "同族『finding 自引用未定义变量』疏漏（第四次）：append 前失败、"
             "未写主链、不新增链错；只提局部变量 BOTH_SINGLE，"
             "traceback 由 tee -a 留档，不冒充无疏漏"},
 "finding": [
   f"行数组成：{start}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + 竞技 {arena} + knob_scan {scan_n} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}",
   f"continuous 口径精确化：k0.9~k1.2 的 continuous=False 是空带平凡结论；"
   f"k1.3 单带={k13['bands']}、k1.4 单带={k14['bands']}，"
   f"两开窗臂均为单一连续 g 带={BOTH_SINGLE}",
   f"seed 覆盖精确化：{SEED_N} ⇒ k1.2 五个 seed 的越境，k1.3 十一、"
   "k1.4 全 12；各 seed 幸存数≈该臂活格数，是『几乎全 seed × 连续 g 带』"
   "的种群级窗，与 v4.32 少数 seed 笛卡尔结构不同",
   f"(d) 措辞精确化：v4.25 k1.2 在 0.60 窗={v425_060}、本轮 k1.2 在 0.61 "
   f"中位全闭但个体仍活 167，k1.3/1.4 重开 {k13['window']}/{k14['window']}；"
   f"中位谱出现中间值 k1.3={MED_MID_13}/k1.4={MED_MID_14}；"
   f"个体幸存 {INDIV} ⇒ 效力先退到个体层，靠抬高 k 抵消场压重新开窗，"
   "不是单调衰减到零",
   f"(c) 判词精确化：全闭=False、开窗臂={open_arms} ⇒ "
   "『任一臂开窗→旋钮能把种群搬进越境带』；0.605 悬崖是 k1.2 机器变体的"
   "边界，不冒充场压绝对墙；只扫 E_D=0.61 一档，不外推更高 E_D",
   f"(b) k1.2 跨轮对账={B['reconcile']}（v4.28 主图 {B['v428_book_n']} 行、"
   f"v4.32 普查 {B['census_167']}）；(a) 六臂中位活格 "
   f"{ {k: C['arms'][k]['alive'] for k in C['arms']} }",
   f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}；R2 日志 "
   f"{F['log_lines']} 行、PASS 留档={F['log_pass']}；"
   f"链既有 8 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖",
   "壳疏漏自纠：本精确化脚本首跑 NameError(REC 自引用) 是 v4.31/v4.32/v4.33 "
   "同族第四次重演，append 前失败、未写主链、不新增链错；"
   "只提局部变量 BOTH_SINGLE，traceback 由 tee -a 留档，不冒充无疏漏",
   "边界：只测 E_D=0.61、k_trig∈{0.9,1.0,1.1,1.2,1.3,1.4}、"
   "g 0.80~2.00 步 0.025、12 seed、cap=2.296；不跑流代、不扩表盘、"
   "不外推其它 E_D 或 k>1.4"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
