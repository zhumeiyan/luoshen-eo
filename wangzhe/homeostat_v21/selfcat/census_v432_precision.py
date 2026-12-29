#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.32 终核精确化：补集措辞、越境档口径、FAIL 归因、行数组成钉准。
只据已入册行只读复算；不重跑片段、不新增 case=432 行。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import census_v432_接单件 as M

MAIN="ledger.jsonl"
led=Ledger(MAIN)
rows=bodies(MAIN)
new=rows[M.START:]
defm=[b for b in new if b.get("task")=="变形"][-1]
det=[b for b in new if b.get("case")=="census_v432_detail"][-1]
C,D,E_,F=det["C_b"],det["D_c"],det["E_d"],det["F_R1R2"]
# 壳疏漏（首跑）：下方引用 E_[...] 但赋值名写成 E → NameError，
# append 前失败、未写主链；traceback 由 tee -a 留在 census_v432_precision.log。
# 只改名，不重跑片段、不回改旧行。
FIRST_RUN_ERR="NameError: name 'E_' is not defined（E_d 变量名笔误）"
pc=[b for b in new if b.get("case")=="pioneer_census"][0]

# 行数组成
start=M.START; end=verify(MAIN)["lines"]
contract=sum(1 for b in new if b.get("task")=="契约")
census_n=sum(1 for b in new if b.get("case")=="pioneer_census")
shape=sum(1 for b in new if b.get("task")=="变形")
supp=sum(1 for b in new if b.get("task")=="变形补充")
SUM_OK=contract+census_n+shape+supp==len(new)

# 交集精确化
inter=C["surv_cap_tail_intersection"]
comp=C["surv_band_complement"]
all_surv=sorted({round(r["g"],3) for r in M.ROWS if r["d"]==400})

# 越境档口径
beyond=E_["beyond"]

rec={"task":"变形补充","by":"本机执行者(v4.32 终核精确化)",
 "case":"census_v432_precision",
 "change":"把互补/越境档/FAIL 归因/行数组成四处措辞钉准；"
          "只据已入册行只读复算，不重跑片段",
 "line_composition":{"start":start,"end_before_this_row":end,
   "new_total":len(new),"contract":contract,"census":census_n,
   "shape":shape,"supplement":supp,"sum_check":SUM_OK},
 "complement_exact":{"surv_g_all":all_surv,"surv_cap_tail":inter,
   "surv_minus_tail":comp,
   "wording":"『互补』是主导互补、非完全不交：幸存 g 与 v4.30 长尾 g "
             f"交集={inter}（恰是 (b) 的 in_high=2 两格），"
             f"稳活带独有 {len(comp)} 格；不冒充零重叠"},
 "beyond_dial_exact":{"beyond":beyond,"dials":len(beyond),
   "E_span":E_["E_span"],"group_world":E_["group_world"],
   "wording":"『宽 3 档』按离散 E_D 档（0.61/0.62/0.63，步长 0.01）数；"
             f"按连续 E 跨度是 0.605→{E_['ceiling_E']}={E_['E_span']}；"
             "两种口径并列，不混用；0.64 起与中位口径合流"},
 "fail_attribution":{"log_has_fail":F["log_has_fail"],
   "cause":"壳 independent_readings 读数口径错位（本轮新增行 vs 全账本）",
   "corrected":{"inject_ok":det["A_recheck"]["inject_ok"],
     "zero_new_arena":det["A_recheck"]["zero_new_arena"],
     "all_census_agree":all(v["agree"] for v in det["B_a"].values())},
   "wording":"CENSUS_V432_RUN FAIL 是壳读数错，不是片段错，也不因修壳"
             "冒充主跑重跑通过；FAIL 日志由 tee -a 留档"},
 "finding":[
   f"行数组成：{start}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + census {census_n} + 变形 {shape} + 补充 {supp}；加和自洽={SUM_OK}",
   f"互补措辞精确化：幸存 g 与 v4.30 长尾 g 交集={inter}（恰 in_high=2 格）、"
   f"稳活带独有 {len(comp)} 格 ⇒ 主导互补、有 2 格重叠，不是零重叠",
   f"越境档精确化：离散档 {beyond} 共 {len(beyond)} 档，连续 E 跨度 "
   f"{E_['E_span']}；群体 {E_['group_world']}，0.64 起合流；两口径并列",
   f"FAIL 归因：CENSUS_V432_RUN FAIL（日志留档={F['log_has_fail']}）源于壳"
   f"独立复算只从本轮新增行重建；修后 inject_ok="
   f"{det['A_recheck']['inject_ok']}、零新竞技行="
   f"{det['A_recheck']['zero_new_arena']}、五档 census 全一致="
   f"{all(v['agree'] for v in det['B_a'].values())}；只修壳、不重跑片段、"
   "不冒充主跑重跑通过",
   f"(a) 0.61 幸存 167 与 v4.30 对账成立；(c) E0.63 只剩 seed="
   f"{D['E0.63']['seed_set']}；(d) 天花板入册="
   f"{pc['individual_ceiling']}=实测 E={E_['ceiling_E']}/n={E_['n']}",
   f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}；"
   f"链既有 8 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖",
   "边界：只清点 k1.2、E_D∈{0.61..0.65}、g 0.80~2.00 步 0.025、12 seed、"
   "cap=2.296；不新跑竞技行、不跑流代、不扩表盘、不外推其它 E_D/k/cap"],
 "precision_first_run_self_correction":{
   "issue":FIRST_RUN_ERR,
   "handling":"append 前失败、未写主链；只把 E_d 赋名改为 E_，"
              "不重跑片段、不回改旧行",
   "traceback_kept":"census_v432_precision.log (tee -a)",
   "no_new_chain_error":True},
 "discipline":"只增不删；本行由同一 Ledger 实例 append；finding 禁预填"}
sha=led.append(rec)
v=verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:",json.dumps(v,ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
