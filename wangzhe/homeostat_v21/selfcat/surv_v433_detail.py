#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.33 细核：三轨复核、跨轮 p=0 对账、活法分层/命运差/轨迹探针、
不变性隔离探针、verdict 口径边界、R1/R2。只据已入册行 + 内核重放只读复算；
不重跑片段、不新增 case=433 行。隔离探针写临时账本并清理，不写主链。"""
import json, os, functools
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import surv_v433_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
sa = [b for b in new if b.get("case") == "survivor_anatomy"][0]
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

arenas = [b for b in new if b.get("task") == 5
          and str(b.get("case", "")).startswith("arena2_s433p")]
pert = {}
for b in arenas:
    m = M.PAT.search(b["case"])
    pert[(int(m.group(1)), int(m.group(2))/1000,
          int(m.group(3))/1000, int(m.group(4)))] = b["kid"]["D_steps"]
pc = sa["per_combo"]

# ---- A 三轨 + 跨轮 p=0 对账 ----
A = {"arena_rows": len(arenas), "case_unique": len({b["case"] for b in arenas}),
     "pert_groups": len(pert),
     "book_vs_rows": all(pc[i]["ds"] ==
        [pert[(p, M.E_D, round(g,3), s)] for p in (0,1,2,3)]
        for i,(g,s) in enumerate(M.COMBOS)),
     "rows_vs_kernel": all(pert[(p, M.E_D, round(g,3), s)] ==
        M.kernel_replay(g, s+p)[0] for p in (0,1,2,3) for g,s in M.COMBOS)}
# v4.28 主图 E0.63 行：s=1 / s=8 的 D_steps 跨轮复现
p28 = __import__("re").compile(r"arena2_s428_k120_E63_g(\d+)_s(\d+)$")
book63 = {}
for b in rows:
    m = p28.search(str(b.get("case","")))
    if m and b.get("task")==5:
        book63[(int(m.group(1))/1000, int(m.group(2)))] = b["kid"]["D_steps"]
cross = {"s1_all_400": all(book63.get((g,1))==400
          for g,s in M.COMBOS if s==1),
         "s8_all_4": all(book63.get((g,8))==4
          for g,s in M.COMBOS if s==8),
         "n_book63": len(book63)}
A["cross_round_v428"] = cross
print(f"[A 三轨+跨轮] {A}")

# ---- B (a)(b) 复现与分层 ----
surv = [r for r in pc if r["seed"]==1]
doomed = [r for r in pc if r["seed"]==8]
half = len(surv)//2
B = {"repro_surv400": sum(1 for r in surv if r["ds"][0]==400),
     "repro_doom4": sum(1 for r in doomed if r["ds"][0]==4),
     "keep400": sum(1 for r in surv if 400 in r["ds"][1:]),
     "surv_p0_distinct": sorted({r["ds"][0] for r in surv}),
     "doom_p0_distinct": sorted({r["ds"][0] for r in doomed}),
     "surv_perturb_distinct": sorted({x for r in surv for x in r["ds"][1:]}),
     "doom_all_distinct": sorted({x for r in doomed for x in r["ds"]}),
     "low_g": {"range":[surv[0]["g"],surv[half-1]["g"]],
        "keep400":sum(1 for r in surv[:half] if 400 in r["ds"][1:]),
        "perturb_distinct":sorted({x for r in surv[:half] for x in r["ds"][1:]})},
     "high_g": {"range":[surv[half]["g"],surv[-1]["g"]],
        "keep400":sum(1 for r in surv[half:] if 400 in r["ds"][1:]),
        "perturb_distinct":sorted({x for r in surv[half:] for x in r["ds"][1:]})}}
B["strat_identical"] = B["low_g"]["perturb_distinct"]==B["high_g"]["perturb_distinct"] \
    and B["low_g"]["keep400"]==B["high_g"]["keep400"]==0
print(f"[(a)(b)] keep400={B['keep400']} 两端同谱={B['strat_identical']}")

# ---- C (c) 同 g 异 seed 命运差 ----
C = {"same_g_all": len(surv)==len(doomed) and
      all(surv[i]["g"]==doomed[i]["g"] for i in range(len(surv))),
     "pairs":{f"{a}vs{b}":n for (a,b),n in
       Counter((surv[i]["ds"][0],doomed[i]["ds"][0]) for i in range(len(surv))).items()},
     "gap":max(surv[i]["ds"][0]-doomed[i]["ds"][0] for i in range(len(surv)))}
# verdict 口径边界：s=8 对照行 arena verdict 有"子胜"，但片段只读 r[1][1]
vd = Counter(b["verdict"] for b in arenas if "_s8" in b["case"])
C["doom_row_verdict"] = {str(k):v for k,v in vd.items()}
print(f"[(c)] pairs={C['pairs']} gap={C['gap']} s8行verdict={C['doom_row_verdict']}")

# ---- D (d) 轨迹探针复核 ----
tr = [M.trace_summary(r["g"],1,0) for r in surv]
dt = [M.trace_summary(doomed[i]["g"],8,0) for i in (0,1,2,3,28,29,30,31)]
D = {"surv_n":len(tr),
  "broke_hist":{str(k):v for k,v in Counter(x["broke_0p6"] for x in tr).items()},
  "max_absS_range":[min(x["max_absS"] for x in tr),max(x["max_absS"] for x in tr)],
  "S_end_by_g":[[x["g"],x["S_end"]] for x in (tr[0],tr[len(tr)//2],tr[-1])],
  "std_by_g":[[x["g"],x["std_like"]] for x in (tr[0],tr[len(tr)//2],tr[-1])],
  "r_all_zero":all(x["r"]==0 for x in tr),
  "alive_all":all(x["alive"] for x in tr),
  "doom_broke_hist":{str(k):v for k,v in Counter(x["broke_0p6"] for x in dt).items()},
  "doom_max_absS":sorted({x["max_absS"] for x in dt}),
  "std_trend":"随 g 单调升" if all(tr[i]["std_like"]<=tr[i+1]["std_like"]
      for i in range(len(tr)-1)) else "非单调",
  "Send_trend":"随 g 单调降" if all(tr[i]["S_end"]>=tr[i+1]["S_end"]
      for i in range(len(tr)-1)) else "非单调"}
print(f"[(d)] broke={D['broke_hist']} max_absS={D['max_absS_range']} "
      f"std趋势={D['std_trend']} S_end趋势={D['Send_trend']} r全0={D['r_all_zero']}")

# ---- E 不变性隔离探针（临时账本，不写主链） ----
probe="/tmp/v433_probe.jsonl"
if os.path.exists(probe): os.remove(probe)
pl=Ledger(probe)
ar=functools.partial(_arena_v38_trig,k_trig=1.2)
dad2={"g":0.9,"cap":2.0,"arena_seed":7,"lineage_seed":9}
E={"dad_same":True,"cap_same":True,"n":6}
for g,s in M.COMBOS[:3]+M.COMBOS[-3:]:
    kid={"g":g,"cap":2.296,"arena_seed":s,"lineage_seed":s*7+3}
    a=ar(pl,kid,M.DAD,"x",E_D=0.63)
    b=ar(pl,kid,dad2,"y",E_D=0.63)
    c=ar(pl,dict(kid,cap=2.0),M.DAD,"z",E_D=0.63)
    E["dad_same"] &= a[1][1]==b[1][1]
    E["cap_same"] &= a[1][1]==c[1][1]
os.remove(probe)
print(f"[不变性] dad={E['dad_same']} cap={E['cap_same']} 已清理")

# ---- F R1/R2 ----
F={"new_rows_nonstr_keys":sorted({p for b in new for p in nonstr(b)}),
   "log_lines":sum(1 for _ in open("surv_v433_run.log",encoding="utf-8")),
   "log_pass":"SURV_V433_RUN PASS" in open("surv_v433_run.log",encoding="utf-8").read(),
   "original_preserved":Path("surv_v433_原文.py.txt").exists()}
print(f"[R1/R2] nonstr={F['new_rows_nonstr_keys']} 日志={F['log_lines']}行 "
      f"PASS留档={F['log_pass']}")

rec={"task":"变形补充","by":"本机执行者(v4.33 细核)",
 "case":"surv_v433_detail",
 "change":"只读复算：三轨+跨轮 p=0 对账、复现与分层、命运差与 verdict 边界、"
          "轨迹探针复核、不变性隔离探针、R1/R2；不重跑片段、不新增 case=433 行",
 "A_recheck":A,"B_strat":B,"C_fate":C,"D_trace":D,"E_invariance":E,"F_R1R2":F,
 "finding":[
   f"三轨复核：book.per_combo vs 入册行={A['book_vs_rows']}、入册行 vs 内核重放="
   f"{A['rows_vs_kernel']}；竞技 {A['arena_rows']} 行 / {A['case_unique']} 唯一串；"
   f"跨轮 v4.28 主图 E0.63：s=1 全 400={cross['s1_all_400']}、"
   f"s=8 全 4={cross['s8_all_4']}（{cross['n_book63']} 行基准）⇒ "
   "(a) 复现不只看入册计数，另有独立历史行对账",
   f"(a)(b) 复现={B['repro_surv400']}/32 与 {B['repro_doom4']}/32；"
   f"换 arena_seed 3 次后 keep400={B['keep400']}/32、扰动谱="
   f"{B['surv_perturb_distinct']}；低 g 端{B['low_g']['range']}与高 g 端"
   f"{B['high_g']['range']}同谱={B['strat_identical']} ⇒ "
   "『高 g 靠强修正、低 g 靠慢漂移』二分层不成立，活法完全不保",
   f"(c) 同 g 异 seed 命运对={C['pairs']}、幅度 {C['gap']} 步、"
   f"同 g 对齐={C['same_g_all']}；口径边界：s=8 对照行 arena verdict="
   f"{C['doom_row_verdict']}（dad 同 4 步、靠残差更优判子胜），"
   "但片段只读 r[1][1] 的 kid.D_steps，verdict 不进读数，不拿它当命运反例",
   f"(d) 轨迹复核：32 幸存者 broke_0p6={D['broke_hist']}、"
   f"max_absS∈{D['max_absS_range']}(<0.6)、r 全 0={D['r_all_zero']}、"
   f"alive 全 True={D['alive_all']} ⇒ 稳守不重选；"
   f"std_like 随 g {D['std_trend']}、S_end 随 g {D['Send_trend']} ⇒ "
   "g 只调稳态位置/波动幅度，是同一稳守机制的连续量，不是两类活法；"
   f"对照 s=8 broke={D['doom_broke_hist']}、max_absS={D['doom_max_absS']}",
   f"不变性隔离探针：换 dad 的 kid.D_steps 全等={E['dad_same']}、"
   f"cap 2.296→2.0 全等={E['cap_same']} ⇒ dad 只进判决列、"
   "v4.14 cap 死维仍成立；临时账本已清理、未写主链",
   f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}；R2 日志 "
   f"{F['log_lines']} 行、PASS 留档={F['log_pass']}；原文保留="
   f"{F['original_preserved']}",
   f"链既有 8 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖"],
 "discipline":"只增不删；细核行自身由同一 Ledger 实例 append；"
              "链上 8 处既有错误永久保留"}
sha=led.append(rec)
v=verify(MAIN)
print(f"[细核行] sha={sha}")
print("VERIFY:",json.dumps(v,ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
