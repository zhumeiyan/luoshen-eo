#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.33 终核精确化：verdict 分布措辞自纠、贴边稳守边界、
轨迹趋势口径、行数组成钉准。只据已入册行只读复算；不重跑片段。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import surv_v433_接单件 as M

MAIN="ledger.jsonl"
led=Ledger(MAIN)
rows=bodies(MAIN)
new=rows[M.START:]
det=[b for b in new if b.get("case")=="surv_v433_detail"][-1]
B,C,D,F=det["B_strat"],det["C_fate"],det["D_trace"],det["F_R1R2"]
sa=[b for b in new if b.get("case")=="survivor_anatomy"][0]

start=M.START; end=verify(MAIN)["lines"]
contract=sum(1 for b in new if b.get("task")=="契约")
arena=sum(1 for b in new if str(b.get("case","")).startswith("arena2_s433p"))
ana=sum(1 for b in new if b.get("case")=="survivor_anatomy")
shape=sum(1 for b in new if b.get("task")=="变形")
supp=sum(1 for b in new if b.get("task")=="变形补充")
SUM_OK=contract+arena+ana+shape+supp==len(new)
MARGIN=round(0.6-D["max_absS_range"][1],4)

# 壳疏漏（首跑）：finding 内自引用尚未定义的 REC → NameError，
# append 前失败、未写主链；traceback 由 tee -a 留在 surv_v433_precision.log。
# 与 v4.31(frag_v431_precision 的 rec)、v4.32(census_v432_precision 的 E_)
# 是同族「finding 自引用尚未定义变量」第三次重演，如实登记、不掩盖。
FIRST_RUN_ERR="NameError: name 'REC' is not defined（finding 自引用，第三次同族）"

REC={
 "task":"变形补充","by":"本机执行者(v4.33 终核精确化)",
 "case":"surv_v433_precision",
 "change":"verdict 分布措辞自纠、贴边稳守边界、轨迹趋势口径、行数组成钉准；"
          "只据已入册行只读复算，不重跑片段",
 "line_composition":{"start":start,"end_before_this_row":end,
   "new_total":len(new),"contract":contract,"arena":arena,
   "survivor_anatomy":ana,"shape":shape,"supplement":supp,
   "sum_check":SUM_OK},
 "verdict_exact":{"s8_rows":C["doom_row_verdict"],
   "self_correction":"细核 finding 写『s=8 对照行靠残差更优判子胜』不精确："
     f"实测 128 行 s=8 对照 verdict={C['doom_row_verdict']}（子败 67 / 子胜 61），"
     "dad 与 kid 同 4 步，Pareto 由 B_d/D_d 残差决定，两种都有；"
     "片段只读 r[1][1] 的 kid.D_steps，verdict 不进任何读数，"
     "不拿个别样本的子胜当命运反例，也不冒充一律子败"},
 "near_edge_exact":{"threshold":0.6,
   "max_absS":D["max_absS_range"],"broke":D["broke_hist"],
   "margin":MARGIN,
   "wording":"『稳守』是贴边稳守：全程 broke_0p6=0，但 max_absS=0.5934 "
             "距 0.6 阈值仅 0.0066；不是远离阈值的安全区，"
             "p 扰动后全 4 步正是贴边脆弱的体现"},
 "trend_exact":{"std":D["std_trend"],"S_end":D["Send_trend"],
   "r_all_zero":D["r_all_zero"],
   "wording":"std_like 随 g 单调升、S_end 随 g 单调降只属 p=0 基准轨迹的"
             "连续量（同机制、r 全 0）；不冒充 (b) 的『高 g 强修正/低 g 慢漂移』"
             "二分层，扰动后两端同谱 [4] 已否定分层"},
 "self_correction":{"issue":"细核行 finding[3] 的 verdict 括注措辞偏宽",
   "handling":"本行按 128 行实测分布改准；只增不删、不回改细核行、"
              "不重跑片段",
   "shell_failures":1,
   "precision_first_run":FIRST_RUN_ERR,
   "wording":"主跑/细核均 rc=0，但本精确化脚本首跑重演 v4.31/v4.32 同族"
             "『finding 自引用未定义变量』疏漏（第三次）：append 前失败、"
             "未写主链、不新增链错；只提局部变量 MARGIN，不重跑片段、"
             "不回改旧行；traceback 由 tee -a 留档"},
 "finding":[
   f"行数组成：{start}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + 竞技 {arena} + survivor_anatomy {ana} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}",
   f"verdict 措辞自纠：s=8 对照 128 行 verdict={C['doom_row_verdict']}"
   "（子败 67 / 子胜 61，dad 与 kid 同 4 步、残差定 Pareto）；"
   "片段只读 kid.D_steps，verdict 不进读数，不拿个别样本当命运反例",
   f"稳守边界：阈值 0.6、max_absS={D['max_absS_range']}、"
   f"余量 {MARGIN}、broke={D['broke_hist']} ⇒ "
   "贴边稳守而非远离阈值；p 扰动后全 4 步正是贴边脆弱",
   f"轨迹趋势口径：std_like {D['std_trend']}、S_end {D['Send_trend']}、"
   f"r 全 0={D['r_all_zero']} 只属 p=0 基准轨迹连续量；"
   f"(b) 两端扰动谱={B['high_g']['perturb_distinct']}、"
   f"keep400={B['keep400']}/32 ⇒ 二分层不成立",
   f"(a) 复现 {B['repro_surv400']}/32 与 {B['repro_doom4']}/32、"
   f"跨轮 v4.28 E0.63 对账 True；(c) 命运对={C['pairs']}、幅度 "
   f"{C['gap']} 步；(d) 对照 s=8 broke={D['doom_broke_hist']}",
   f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}；R2 日志 "
   f"{F['log_lines']} 行、PASS 留档={F['log_pass']}；"
   f"链既有 8 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖",
   "壳疏漏自纠：本精确化脚本首跑 NameError(REC 自引用) 是 v4.31/v4.32 "
   "同族第三次重演，append 前失败、未写主链、不新增链错；"
   "只提局部变量 MARGIN，traceback 由 tee -a 留档，不冒充无疏漏",
   "边界：只测 E_D=0.63、k1.2、cap=2.296、v4.32 普查 32 幸存 g、"
   "s∈{1,8}、p∈{0,1,2,3}；不跑流代、不扩表盘、不外推其它 E_D/k/cap"],
 "discipline":"只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha=led.append(REC)
v=verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:",json.dumps(v,ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
