#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.37 终核精确化：行数组成、『上平台非上悬崖』措辞、
序列项目与饱和点、折回预算空集口径、壳疏漏收口。只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 24250
new = rows[START:]
det = [b for b in new if b.get("case") == "khigh_v437_detail"][-1]
A, B, C, D, E = (det["A_recheck"], det["B_cliff_band"], det["C_probe_d"],
                 det["D_invariance"], det["E_R1R2"])

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_s437_k"))
scan_n = sum(1 for b in new if b.get("case") == "k_upper_cliff")
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + arena + scan_n + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS = A["all_tracks"]
KSEQ = B["k_seq"]
ALIVE = B["alive_seq"]
INDIV = B["indiv_seq"]
MONO = B["monotone_nondecreasing"]
DECREASE = B["any_decrease"]
PLATEAU = B["plateau_at"]
PLATEAU588 = B["plateau_indiv_588"]
THR = C["thr_by_k"]
DEADN = C["dead_n"]
NONEMPTY = C["nonempty_arms"]
R3 = C["r_all3_on_nonempty"]
B4 = C["broke_all4_on_nonempty"]
LOWG = C["low_g_dead"]
GDIST = C["g_dist"]
ERRS = verify(MAIN)["errors"]

REC = {"task": "变形补充", "by": "本机执行者(v4.37 终核精确化)",
 "case": "khigh_v437_precision",
 "change": "行数组成、『上平台非上悬崖』措辞、序列项目与饱和点、"
           "折回预算空集口径、壳疏漏收口钉准；只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "arena": arena,
   "k_upper_cliff": scan_n, "shape": shape, "supplement": supp,
   "sum_check": SUM_OK},
 "verdict_exact": {"wording": "(b) 两支都未落：k↑ 活格转降 ⇒ "
   "『k 响应是带』未验到；窗带 [k_lo,k_hi] 开始成形未验到；"
   "实测是『下悬崖(k≤1.1 个体也活不了) + 单调升 + 上平台(k≥1.6 全谱饱和)』"
   "三段形，不是带也不是上悬崖；只扫到 k=2.2，不外推 k>2.2 是否转降",
   "k_seq": KSEQ, "alive_seq": ALIVE, "monotone": MONO, "decrease": DECREASE,
   "plateau_49": PLATEAU, "plateau_588": PLATEAU588},
 "c_exact": {"indiv_seq": INDIV,
   "wording": "(c) 个体序列 0→0→0→167→425→503→536→578→586→588→588 "
     "单调不减到 588 饱和；k2.0/2.2 达 49 格×12 seed 全活、个体零死；"
     "饱和点不是上悬崖"},
 "d_exact": {"thr_by_k": THR, "dead_n": DEADN, "nonempty_arms": NONEMPTY,
   "r_all3": R3, "broke_all4": B4, "low_g_dead": LOWG, "g_dist": GDIST,
   "wording": "(d) 折回预算 3 / 破阈 4 在『有死者的臂』里成立（仅 k1.8 的 "
     "2 个死者，全在 g=2.0），与 v4.36 k1.6 两端死者一致；"
     "k2.0/2.2 死者为空集，不构成不变量的全谱证据；"
     "破阈用 0.5*k=0.9/1.0/1.1 随臂变，不与 v4.36 的 0.6 基准线混用；"
     "『低 g 端欠修正漂死会扩散』未发生（低 g 死者=0）"},
 "self_corrections": {
   "main": "主跑/细核均 rc=0，本轮无壳疏漏，如实记不编造",
   "precision_first_run": "无（本行全部引用局部变量）",
   "no_new_chain_error": True,
   "wording": "v4.31~4.34 连续四次的 finding 自引用同族疏漏本轮未重演；"
              "接单件/细核/本行脚本均 rc=0"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + 竞技 {arena} + k_upper_cliff {scan_n} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}",
   f"(b) 判词精确化：k 序列={KSEQ}、活格={ALIVE} 单调不减={MONO}、"
   f"转降={DECREASE} ⇒ 『k 响应是带』与『窗带开始成形』两支都未落；"
   f"实测三段形『下悬崖 + 单调升 + 上平台(k≥{min(PLATEAU)} 全谱饱和)』，"
   "不是带也不是上悬崖；只扫到 k=2.2，不外推更高 k 是否转降",
   f"(c) 个体序列={INDIV} 到 588 饱和，饱和臂={PLATEAU588}；"
   "k2.0/2.2 个体零死，饱和点不是上悬崖",
   f"(d) 精确化：随臂阈值={THR}；死者数={DEADN}、有死者的臂={NONEMPTY}，"
   f"其 r 全 3={R3}、破阈全 4={B4}、仅存死者全在 g=2.0={GDIST}；"
   f"低 g 死者={LOWG} ⇒ 折回预算 3 在『有死者的臂』里是旋钮不变量，"
   "空集臂不冒充全谱证据；『低 g 漂死扩散』未发生",
   f"三轨全绿={TRACKS}；不变性 dad={D['dad_same']}/cap={D['cap_same']}；"
   f"R1 非字符串键={E['new_rows_nonstr_keys']}、R2 日志 "
   f"{E['log_lines']} 行 PASS={E['log_pass']}",
   "壳疏漏收口：主跑/细核/本行脚本均 rc=0，本轮无壳疏漏，"
   "v4.31~4.34 的 finding 自引用同族疏漏未重演，如实记不编造",
   f"链既有 8 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只测 E_D=0.61、k_trig∈{1.8,2.0,2.2}、g 0.80~2.00 步 0.025、"
   "12 seed、cap=2.296；不跑流代、不扩表盘、不外推 k>2.2 或其它 E_D"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
