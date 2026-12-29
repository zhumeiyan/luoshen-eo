#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.32 细核 + 自纠：修壳独立复算口径错位后重验 rows 注入、四读数、
零新竞技行、R1/R2，并把首跑 inject_ok=False / CENSUS_V432_RUN FAIL 的
壳疏漏如实入册。只据已入册行只读复算；不重跑片段、不新增 case=432 行。"""
import json, os
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import census_v432_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
pc = [b for b in new if b.get("case") == "pioneer_census"][0]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条")

def nonstr(x, p=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(p + "." + repr(k))
            bad += nonstr(v, p + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x): bad += nonstr(v, p + "[%d]" % i)
    return bad

# ---- A 修口径后的三轨复算 ----
rebuilt = M.load_rows_from_book()          # 全账本重建（修复后）
A = {"rows_n": len(M.ROWS), "rebuilt_n": len(rebuilt),
     "inject_ok": rebuilt == M.ROWS and len(M.ROWS) == pc["rows_n"],
     "per_E_n": {f"E{E}": sum(1 for r in M.ROWS if r["E"] == E) for E in M.E_SET},
     "zero_new_arena": sum(1 for x in new if str(x.get("case",""))
                           .startswith("arena2_")) == 0,
     "census_rows": sum(1 for x in new if x.get("case") == "pioneer_census"),
     "shell_gap": "接单件首跑 independent_readings 把 load_rows_from_book(rows) "
                  "传入『本轮新增行』而非全账本 ⇒ rebuilt=[]、inject_ok=False 是"
                  "壳读数口径错位，不是 rows 注入错或片段错；修后由全账本重建"}
print(f"[A 修复后] inject_ok={A['inject_ok']} zero_new_arena={A['zero_new_arena']}")

# ---- B (a) 各档 census 独立复算 ----
census = pc["census"]
B = {}
for E in M.E_SET:
    rs = [r for r in M.ROWS if r["E"] == E]
    surv = [r for r in rs if r["d"] == 400]
    k = f"E{E}"
    B[k] = {"n": len(rs), "surv": len(surv),
            "surv_g": sorted({round(r["g"],3) for r in surv}),
            "surv_seed": sorted({r["seed"] for r in surv}),
            "rate": round(len(surv)/len(rs),3) if rs else 0.0,
            "agree": census[k]["n"] == len(rs)
              and census[k]["survivors"] == len(surv)
              and census[k]["surv_g"] == sorted({round(r["g"],3) for r in surv})
              and census[k]["surv_seed"] == sorted({r["seed"] for r in surv})
              and census[k]["surv_rate"] == (round(len(surv)/len(rs),3) if rs else 0.0)}
print("[(a)] ", {k: (v["surv"],v["agree"]) for k,v in B.items()})

# ---- C (b) 吊命带 vs 稳活带 ----
LOW = [round(.8+.025*i,3) for i in range(13)]
HIGH = [1.925,1.95,1.975,2.0]
ha = [x for x in rows if x.get("case") == "hang_anatomy"][-1]
tail_gs = sorted({round(g,3) for g,_,_ in [tuple(t) for t in ha["tails"]]})
C = {"low_band":[LOW[0],LOW[-1]],"high_band":HIGH,
     "tail_gs_v430":tail_gs,"per_E":{}}
for E in M.E_SET:
    surv=[r for r in M.ROWS if r["E"]==E and r["d"]==400]
    gs=sorted({round(r["g"],3) for r in surv})
    inlo=[g for g in gs if g in LOW]; inhi=[g for g in gs if g in HIGH]
    other=[g for g in gs if g not in LOW and g not in HIGH]
    C["per_E"][f"E{E}"]={"surv_g_n":len(gs),"in_low":len(inlo),
      "in_high":len(inhi),"outside":len(other),
      "outside_range":[min(other),max(other)] if other else None,
      "predominantly_hang_bands":len(inlo)+len(inhi)>len(other)}
# 互补性：幸存 g 集与长尾 g 集的交
all_surv_gs={round(r["g"],3) for r in M.ROWS if r["d"]==400}
C["surv_cap_tail_intersection"]=sorted(all_surv_gs & set(tail_gs))
C["surv_band_complement"]=sorted(all_surv_gs - set(tail_gs))
print(f"[(b)] 幸存g与长尾g交集={C['surv_cap_tail_intersection']} ; "
      f"稳活带格数={len(C['surv_band_complement'])}")

# ---- D (c) seed 结构 ----
D={}
for E in M.E_SET:
    surv=[r for r in M.ROWS if r["E"]==E and r["d"]==400]
    ss=sorted({r["seed"] for r in surv})
    D[f"E{E}"]={"seed_set":ss,"n_seed":len(ss),
      "seed_hist":{str(k):v for k,v in Counter(r["seed"] for r in surv).items()},
      "n_surv_g":len({round(r["g"],3) for r in surv}),
      "hist_matches_g":len(ss)>0 and
        max(Counter(r["seed"] for r in surv).values()) >=
        len({round(r["g"],3) for r in surv})-2,
      "all_12":ss==list(range(12))}
print(f"[(c)] seed 集={ {k:v['seed_set'] for k,v in D.items()} }")

# ---- E (d) 个体天花板 ----
last=None
for E in M.E_SET:
    surv=[r for r in M.ROWS if r["E"]==E and r["d"]==400]
    if surv: last=(E,surv)
E_ = {"ceiling_E":last[0],"n":len(last[1]),
      "g":sorted({round(r["g"],3) for r in last[1]}),
      "seed":sorted({r["seed"] for r in last[1]}),
      "book_ceiling":pc["individual_ceiling"],
      "beyond":[x for x in M.E_SET if x>0.605 and any(
        r["d"]==400 for r in M.ROWS if r["E"]==x)],
      "group_world":"[0.40, 0.605)",
      "E_span":round(last[0]-0.605,3),
      "dials":len([x for x in M.E_SET if x>0.605 and any(
        r["d"]==400 for r in M.ROWS if r["E"]==x)])}
print(f"[(d)] ceiling={E_['ceiling_E']} n={E_['n']} beyond={E_['beyond']} "
      f"入册天花板={E_['book_ceiling']}")

# ---- F R1/R2 ----
F={"new_rows_nonstr_keys":sorted({p for b in new for p in nonstr(b)}),
   "log_exists":os.path.exists("census_v432_run.log"),
   "log_lines":sum(1 for _ in open("census_v432_run.log",encoding="utf-8")),
   "log_has_fail":"CENSUS_V432_RUN FAIL" in
      open("census_v432_run.log",encoding="utf-8").read(),
   "original_preserved":Path("census_v432_原文.py.txt").exists(),
   "original_body_unchanged":"census[f\"E{E}\"]" in
      Path("census_v432_原文.py.txt").read_text(encoding="utf-8")}
print(f"[R1/R2] nonstr={F['new_rows_nonstr_keys']} 日志={F['log_lines']}行 "
      f"FAIL留档={F['log_has_fail']}")

# ---- 细核+自纠行入册 ----
rec={"task":"变形补充","by":"本机执行者(v4.32 细核与壳疏漏自纠)",
     "case":"census_v432_detail",
     "change":"修壳独立复算口径错位后重验注入/四读数/零新竞技行/R1R2；"
              "首跑 inject_ok=False 与 CENSUS_V432_RUN FAIL 如实入册；"
              "不重跑片段、不新增 case=432 行",
     "self_correction":{"issue":"接单件首跑 independent_readings 把 "
       "load_rows_from_book(rows) 传入本轮新增行，重建结果为空 ⇒ "
       "inject_ok=False、变形行 finding 的『逐条核=False』、"
       "CENSUS_V432_RUN FAIL 全是壳读数口径错位",
       "handling":"只把接单件壳读数行改为 load_rows_from_book()（全账本重建）；"
         "片段函数体与调用一字未动、未重跑主流程、未回改账本旧行；"
         "修后由本细核脚本独立复算，FAIL 日志由 tee -a 留档不覆盖",
       "traceback_kept":F["log_has_fail"],
       "corrected":{"inject_ok":A["inject_ok"],"zero_new_arena":A["zero_new_arena"],
         "all_census_agree":all(v["agree"] for v in B.values())}},
     "A_recheck":A,
     "B_a":{k:{kk:vv for kk,vv in v.items() if kk!="surv_g"} for k,v in B.items()},
     "C_b":C,"D_c":D,"E_d":E_,"F_R1R2":F,
     "finding":[
       f"壳疏漏自纠：首跑 inject_ok=False / CENSUS_V432_RUN FAIL 源于"
       " independent_readings 只从本轮新增行重建 rows（应全账本）；"
       f"修后全账本重建 {A['rebuilt_n']} 条与注入 {A['rows_n']} 条逐条一致="
       f"{A['inject_ok']}，各档 census 一致="
       f"{all(v['agree'] for v in B.values())}，零新竞技行={A['zero_new_arena']}；"
       "只修壳读数行、不重跑片段、不回改旧行，FAIL 日志留档",
       f"(a) 幸存数={ {k:v['surv'] for k,v in B.items()} }、率="
       f"{ {k:v['rate'] for k,v in B.items()} }；0.61=167 与 v4.30 报数对账成立"
       "（本件取 v4.28 主图行，与 v4.30 主跑行不同来源）",
       f"(b) 预判『两条吊命带』被推翻：0.61 幸存 g {C['per_E']['E0.61']['surv_g_n']}"
       f" 格、低带 {C['per_E']['E0.61']['in_low']}、高带 "
       f"{C['per_E']['E0.61']['in_high']}、带外 "
       f"{C['per_E']['E0.61']['outside']} 格="
       f"{C['per_E']['E0.61']['outside_range']}；幸存 g 与 v4.30 长尾 g 交集="
       f"{C['surv_cap_tail_intersection']} ⇒ 稳活中间带与吊命带互补，不是同一批",
       f"(c) seed 集={ {k:v['seed_set'] for k,v in D.items()} }，非全 12、"
       "随 E 收窄；每 seed 幸存数≈该档幸存 g 格数 ⇒ 少数 seed × 连续 g 带的"
       "笛卡尔结构；E0.63 只剩 seed=1",
       f"(d) 个体天花板 E={E_['ceiling_E']}、{E_['n']} 个幸存者"
       f"（全 seed={E_['seed']}、g {E_['g'][0]}~{E_['g'][-1]}），入册="
       f"{E_['book_ceiling']}；群体 [0.40,0.605)，越境档={E_['beyond']} 共 "
       f"{E_['dials']} 档（E 跨度 {E_['E_span']}），0.64 起与中位口径合流",
       f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}；R2 日志 "
       f"{F['log_lines']} 行、FAIL 留档={F['log_has_fail']}；原文保留="
       f"{F['original_preserved']}/{F['original_body_unchanged']}",
       f"链既有 8 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖；"
       "本行只增不删，由同一 Ledger 实例 append"],
     "discipline":"只增不删；细核行自身由同一 Ledger 实例 append；"
                  "链上 8 处既有错误永久保留"}
sha=led.append(rec)
v=verify(MAIN)
print(f"[细核自纠行] sha={sha}")
print("VERIFY:",json.dumps(v,ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
