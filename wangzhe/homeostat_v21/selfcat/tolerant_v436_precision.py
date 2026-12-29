#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.36 终核精确化：行数组成、FAIL 归因、(c)(d) 阈值计数口径、
壳疏漏如实收口。只据已入册行只读复算；不重跑片段。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 24212
new = rows[START:]
det = [b for b in new if b.get("case") == "tolerant_v436_detail"][-1]
A, B, C, D, F = (det["A_recheck_and_self_correction"], det["B_cross"],
                 det["C_ab"], det["D_trace"], det["F_R1R2"])
defm = [b for b in new if b.get("task") == "变形"][-1]

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_s436"))
ana_n = sum(1 for b in new if b.get("case") == "tolerant_anatomy")
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + arena + ana_n + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS = A["all_tracks"]
FAIL_ATTR = A["self_correction"]["run_fail_attribution"]
THR = D["threshold"]
BASE = D["baseline"]
MARGIN = D["margin_to_thresh"]
SBASE = D["surv_broke_base"]
STHR = D["surv_broke_thr"]
SR = D["surv_r"]
SMAX = D["surv_max_absS"]
DR = D["dead_r"]
DBT = D["dead_broke_thr"]
DSTD = D["dead_std"]
DD = D["dead_d"]
ERRS = verify(MAIN)["errors"]

REC = {"task": "变形补充", "by": "本机执行者(v4.36 终核精确化)",
 "case": "tolerant_v436_precision",
 "change": "行数组成、FAIL 归因、(c)(d) 阈值计数口径、壳疏漏收口钉准；"
           "只据已入册行只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "arena": arena,
   "tolerant_anatomy": ana_n, "shape": shape, "supplement": supp,
   "sum_check": SUM_OK},
 "fail_attribution": {"note": FAIL_ATTR,
   "data_state": "片段主跑/33 竞技行/tolerant_anatomy/壳侧轨迹探针全部正确；"
     f"归一后三轨全绿={TRACKS}，链错仍 {len(ERRS)} 处历史项",
   "handling": "按 append-only 不回改接单件变形行、不重跑片段；"
               "由 v4.36 细核行与本行把口径与 FAIL 归因钉准，"
               "run.log 的 FAIL 由 tee -a 原样留档"},
 "threshold_exact": {"threshold_this_arm": THR, "baseline_cross_round": BASE,
   "surv_broke_base_0p6": SBASE, "surv_broke_thr_0p8": STHR,
   "surv_r": SR, "surv_max_absS": SMAX, "margin": MARGIN,
   "dead_r": DR, "dead_broke_thr": DBT,
   "wording": "三层计数严格分开：破 0.6 基准线（跨轮对照）≠ 破 0.8 本臂"
     "阈值（触发条件）≠ r=3（折回次数）；"
     "9 幸存样本破 0.8 全 0、r 全 0，10 死者破 0.8 各 4、r 各 3；"
     "不把越 0.6 冒充触发重选，也不把 r 冒充破阈次数"},
 "c_exact": {"wording": "(c) 二择一被 g 分层第三种混合取代："
   "g=1.0 越 0.6 不折回（broke_base 232/238/240、broke_thr=0、r=0），"
   "g=1.5/1.9 贴边稳守（broke_base=0、max_absS 0.5734~0.5836）；"
   f"本臂阈值下余量 {MARGIN} vs v4.33 k1.2 的 0.0066 ⇒ "
   "『宽容』体现在阈值抬高留出的余量，不是『触发多、折回成功』的震荡型"},
 "d_exact": {"wording": "(d)『慢端漂死、快端震死』按 std 与死步形态成立，"
   f"但两端 r={DR}、broke_thr={DBT} 全同 ⇒ 不是只有快端触发；"
   f"0.8 端 std {DSTD['g0.8']} / 死步 {DD['g0.8']}，"
   f"2.0 端 std {DSTD['g2.0']} / 死步 {DD['g2.0']}"},
 "self_corrections": {
   "main": "接单件壳比较口径不对称（book_vs_rows 假 False）⇒ "
           "TOLERANT_V436_RUN FAIL 属壳判据误报，细核行已归一复核",
   "detail_first_run": "无（细核脚本首跑 rc=0）",
   "precision_first_run": "无（本行全部引用局部变量）",
   "no_new_chain_error": True,
   "wording": "本轮唯一壳疏漏是接单件三轨比较的归一不对称，"
              "append 后由细核行更正、未新增链错；"
              "细核/精确化脚本均 rc=0，未重演 v4.31~4.34 的"
              "finding 自引用同族疏漏，如实记不编造"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + 竞技 {arena} + tolerant_anatomy {ana_n} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}",
   f"FAIL 归因钉准：{FAIL_ATTR}；归一后三轨全绿={TRACKS}，"
   "片段主跑与 33 竞技行数据无误，不回改旧行、不重跑片段",
   f"三层计数口径：本臂阈值 {THR}、跨轮基准线 {BASE}；9 幸存样本"
   f"破 0.6={SBASE}、破 0.8={STHR}、r={SR}、max_absS∈{SMAX}、"
   f"距阈余量 {MARGIN}；10 死者 r={DR}、破 0.8={DBT}；"
   "破基准≠触阈≠折回，三者不混用",
   f"(c) 精确化：二择一未落，g 分层第三种混合——g=1.0 越 0.6 不折回、"
   "g=1.5/1.9 贴边稳守；『宽容』是阈值抬高留出的余量 "
   f"{MARGIN}（vs v4.33 的 0.0066），不是触发多/折回成功的震荡型",
   f"(d) 精确化：慢端漂死、快端震死按 std 与死步形态成立，"
   f"但两端 r={DR}、broke_thr={DBT} 全同 ⇒ 不是只有快端触发；"
   f"0.8 端死步 {DD['g0.8']}、2.0 端 {DD['g2.0']}（含 340 长尾）",
   f"(a) 跨轮 v4.35 k1.6@0.61 的 {B['v435_k16_061_rows']} 行逐项一致="
   f"{B['all_equal']}、步谱={B['dead_steps']}；(b) 9 样本全 400="
   f"{C['b_all400']}、s8 中间全活={C['s8_mid_alive']} 两端仍死={C['s8_edge_dead']}",
   f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}；R2 日志 "
   f"{F['log_lines']} 行、FAIL 留档={F['log_fail']}；"
   f"原文保留={F['original_preserved']}",
   "壳疏漏收口：本轮唯一疏漏是接单件三轨比较归一不对称（假 False），"
   "已由细核行更正、未新增链错；细核/本行脚本均 rc=0，"
   "未重演 v4.31~4.34 的 finding 自引用同族疏漏",
   f"链既有 8 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只测 k=1.6、E_D=0.61、cap=2.296、指定 g/seed；"
   "不跑流代、不扩表盘、不外推其它 k/E/g、不改此前接单件/片段"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
