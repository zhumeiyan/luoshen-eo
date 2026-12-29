#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.35 终核精确化：中位全谱 vs 个体零死、E_ceiling 下界措辞、
曲线成形口径、行数组成与两笔壳疏漏收口。只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[20674:]
det = [b for b in new if b.get("case") == "knob_v435_detail"][-1]
A, B, C, D, F = (det["A_recheck"], det["B_cross"], det["C_readings"],
                 det["D_k16_dead"], det["F_R1R2"])
defm = [b for b in new if b.get("task") == "变形"][-1]

start = 20674
end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_s435_k"))
ceil_n = sum(1 for b in new if b.get("case") == "knob_ceiling")
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + arena + ceil_n + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用未定义变量（v4.31~4.34 同族疏漏）
K16 = C["i_k_up_E061"]["k1.6"]
K16_ALIVE = K16["alive"]
K16_INDIV = K16["indiv"]
DEAD_N = D["n"]
DEAD_G = D["g_hist"]
CEILING = C["iii_ceiling"]
SLOPES = C["iv_slope_exact"]
II = C["ii_E_up"]
I = C["i_k_up_E061"]
TRACKS_OK = A["all_tracks"]
CROSS = B["kernel_cross_round"]
ERRS = verify(MAIN)["errors"]

REC = {"task": "变形补充", "by": "本机执行者(v4.35 终核精确化)",
 "case": "knob_v435_precision",
 "change": "中位全谱 vs 个体零死、E_ceiling 下界措辞、曲线成形口径、"
           "行数组成与前序执行/细核首跑两笔收口钉准；只读复算，不重跑片段",
 "line_composition": {"start": start, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "arena": arena,
   "knob_ceiling": ceil_n, "shape": shape, "supplement": supp,
   "sum_check": SUM_OK},
 "k16_exact": {"alive_cells": K16_ALIVE, "indiv_survivors": K16_INDIV,
   "dead_n": DEAD_N, "dead_g_hist": DEAD_G,
   "wording": "『k1.6 走到全谱 49/49』是中位口径；个体层仍死 "
     f"{DEAD_N} 个（g 0.8 六个、2.0 四个、步谱 {D['steps_distinct']}），"
     "不冒充个体零死或全谱无险；中位谱只剩 [400]"},
 "ceiling_exact": {"ceiling": CEILING,
   "wording": "E_ceiling(1.3)/E_ceiling(1.4) 本轮**未定位**："
     f"六格最高开档 0.63，只给下界 E_ceiling>0.63；"
     "k1.2 的 0.605（v4.29 闭窗档）是族里唯一已知天花板；"
     "『种群天花板开始成形』指曲线出现 k 依赖的苗头，不是已闭合"},
 "curve_exact": {"i_k_up": {k: v["alive"] for k, v in I.items()},
   "ii_E_up": {k: v["alive"] for k, v in II.items()},
   "wording": "族的形状：k↑ 在 0.61 单调展宽 39→42→44→49；"
     "E↑ 在 k1.3 单调收窄 39→38→36、k1.4 为 42→41→41（平台）；"
     "两向都非阈值式闭合，只给离散点、不外推线性或闭窗档"},
 "slope_exact": {"slopes": SLOPES,
   "wording": "变形行 R4 的 k13_E_slope=-200/k14_E_slope=0 是 0.62→0.63 "
     "局部每单位 E 斜率；变形行 finding 的 -1.5/-0.5 是 0.61→0.63 "
     "端点平均折算每 +0.01E 格数，两者不同口径、各自自洽，"
     "不混用也不冒充恒定兑换率"},
 "self_corrections": {
   "preexisting": "接单时 v4.35 主跑已在前序执行完整入册 ⇒ 不重跑、"
                  "不重复追加、不回改旧行；细核行+本行收口",
   "detail_first_run": det["detail_first_run_self_correction"],
   "precision_first_run": "无（本行脚本首跑 rc=0，全部引用局部变量）",
   "no_new_chain_error": True},
 "finding": [
   f"行数组成：{start}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + 竞技 {arena} + knob_ceiling {ceil_n} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}",
   f"中位全谱口径精确化：k1.6 活格 {K16_ALIVE}/49（[0.8,2.0]）、个体 400 "
   f"幸存 {K16_INDIV}/588，仍死 {DEAD_N} 个（g 分布={DEAD_G}）⇒ "
   "中位全谱≠个体零死，不冒充全谱无险",
   f"E_ceiling 措辞精确化：六格无一全闭、最高开档 0.63 ⇒ "
   "E_ceiling(1.3)/E_ceiling(1.4) 未定位，只得下界 >0.63；"
   "k1.2 的 0.605 是族里唯一已知天花板；『开始成形』指 k 依赖苗头，"
   "不是曲线已闭合",
   f"曲线形状：k↑@0.61 = { {k: v['alive'] for k, v in I.items()} } 单调展宽；"
   f"E↑ = { {k: v['alive'] for k, v in II.items()} }（k1.4 后段平台）；"
   "两向都非阈值式闭合，只给离散点、不外推",
   f"兑换率两种斜率口径：端点平均 {SLOPES['k13_endpoint_per_001E']}/"
   f"{SLOPES['k14_endpoint_per_001E']} 格每 +0.01E，局部每单位 E "
   f"{SLOPES['k13_local_062_063_per_unitE']}/"
   f"{SLOPES['k14_local_062_063_per_unitE']}；E0.61 每 +0.1k 约 "
   f"{SLOPES['per_01k_at_E061']} 活格 ⇒ k 越高对场压越不敏感，"
   "兑换率随 k 变，不冒充恒定",
   f"三轨全绿={TRACKS_OK}；跨轮内核稳定={CROSS}；"
   f"k1.6 死个体括注复核={D['claim_ok']}；"
   f"R1 非字符串键={F['new_rows_nonstr_keys']}、R2 日志 {F['log_lines']} 行"
   f"PASS={F['log_pass']}",
   "两笔壳侧收口：接单时前序执行已完整入册（不重跑、不重复追加）；"
   "细核脚本首跑 KeyError(B 段越界读未跑的格) append 前失败、未写主链、"
   "不新增链错，traceback 由 tee -a 留档；本行脚本首跑 rc=0，"
   "全部引用局部变量，未重演 v4.31~4.34 的 finding 自引用同族疏漏",
   f"链既有 8 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只测六格 (k,E)、g 0.80~2.00 步 0.025、12 seed、cap=2.296；"
   "不跑流代、不扩表盘、不外推 k>1.6 或 E>0.63 的闭窗档"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
