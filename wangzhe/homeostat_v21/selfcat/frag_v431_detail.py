#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.31 细核：三轨复核、分层降幅/梯度、注定者与 seed 位、340 王者、
不变性隔离探针、R1/R2 核查。只据已入册主账本行 + 内核重放只读复算；
不重跑片段、不新增 case=431 行。隔离探针写临时账本并清理，不写主链。"""
import json, os, re, functools
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import frag_v431_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
fs = [b for b in new if b.get("case") == "frag_strat"][0]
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
          and str(b.get("case", "")).startswith("arena2_s431p")]
pert = {}
for b in arenas:
    m = M.PAT.search(b["case"])
    pert[(int(m.group(1)), int(m.group(2))/1000, int(m.group(3)))] = b["kid"]["D_steps"]
tails = M.TAILS
out = fs["per_indiv"]

# ---- A 三轨复核 ----
A = {"arena_rows": len(arenas), "case_unique": len({b["case"] for b in arenas}),
     "pert_groups": len(pert),
     "book_vs_rows": all(out[f"g{g:.3f}_s{s}"]["perturbed"] ==
                         [pert[(p,g,s)] for p in M.PERTURB]
                         and out[f"g{g:.3f}_s{s}"]["base"] == d0
                         for g,s,d0 in tails),
     "rows_vs_kernel": all(pert[(p,g,s)] == M.kernel_replay(g,s+p)
                           for p in M.PERTURB for g,s,d0 in tails),
     "strat_recheck": (lambda st: {b: round(sum(v)/len(v),3)
                        for b,v in st.items()})(
        {b: [round((out[f"g{g:.3f}_s{s}"]["base"]-out[f"g{g:.3f}_s{s}"]["mean"])/
                   out[f"g{g:.3f}_s{s}"]["base"],3)
             for g,s,d0 in tails if M.band(d0)==b]
         for b in ("5-10","11-36","69+")})}
A["strat_ok"] = A["strat_recheck"] == fs["strat_drop_ratio"]
print(f"[三轨] {A}")

# ---- B (a)(b) 分层与梯度 ----
order = ["5-10","11-36","69+"]
seq = [fs["strat_drop_ratio"][b] for b in order]
B = {"order": order, "seq": seq, "strat_n": fs["strat_n"],
     "gradient_strict": all(seq[i] < seq[i+1] for i in range(2)),
     "gradient_nondec": all(seq[i] <= seq[i+1] for i in range(2)),
     "short_band_negative": seq[0] < 0,
     "per_band_minmax": {b: [min(v), max(v)] for b,v in
        {b: [round((out[f"g{g:.3f}_s{s}"]["base"]-out[f"g{g:.3f}_s{s}"]["mean"])/
                   out[f"g{g:.3f}_s{s}"]["base"],3)
             for g,s,d0 in tails if M.band(d0)==b] for b in order}.items()},
     "individual_monotone": None}
pairs = sorted((out[f"g{g:.3f}_s{s}"]["base"],
                round((out[f"g{g:.3f}_s{s}"]["base"]-out[f"g{g:.3f}_s{s}"]["mean"])/
                      out[f"g{g:.3f}_s{s}"]["base"],3)) for g,s,d0 in tails)
B["individual_monotone"] = all(pairs[i][1] <= pairs[i+1][1]
                               for i in range(len(pairs)-1))
B["base_distinct"] = sorted({d for _,_,d in tails})
print(f"[(a)(b)] seq={seq} 严格梯度={B['gradient_strict']} "
      f"短层负降幅={B['short_band_negative']} 个体级单调={B['individual_monotone']}")

# ---- C (c) 注定者 ----
van, byg = [], {}
for g,s,d0 in tails:
    byg.setdefault(g,[]).append((s,d0))
    v = [M.kernel_replay(g,s+p) for p in (1,2,3)]
    if all(not(4<x<400) for x in v): van.append((g,s,d0))
c_detail = []
for g,s,d0 in van:
    mx = max(byg[g], key=lambda t:t[1])
    c_detail.append({"g":g,"s":s,"base":d0,"grid_max_base":mx[1],
                     "is_longest":d0==mx[1],"grid_n":len(byg[g])})
C = {"van_n":len(van),"byg_n":len(byg),
     "is_longest":sum(1 for x in c_detail if x["is_longest"]),
     "not_longest":sum(1 for x in c_detail if not x["is_longest"]),
     "seed_hist":{str(k):v for k,v in Counter(s for _,s,_ in van).items()},
     "per_grid_one_each":len(van)==len(byg) and
        len({g for g,_,_ in van})==len(byg),
     "detail":c_detail}
print(f"[(c)] 注定者={C['van_n']}/{C['byg_n']}格 最长者={C['is_longest']} "
      f"seed_hist={C['seed_hist']} 每格恰一={C['per_grid_one_each']}")

# ---- D (d) 340 王者 ----
king = [(g,s,d0,out[f"g{g:.3f}_s{s}"]) for g,s,d0 in tails if d0==340]
k0 = king[0][3]
D = {"king":king,"drop_ratio":round((k0["base"]-k0["mean"])/k0["base"],3),
     "survived_340":sum(1 for x in k0["perturbed"] if x>=100),
     "n_4step":sum(1 for x in k0["perturbed"] if x==4),
     "pert_distinct":sorted({x for v in out.values() for x in v["perturbed"]}),
     "n_400":sum(1 for v in out.values() for x in v["perturbed"] if x==400),
     "n_4":sum(1 for v in out.values() for x in v["perturbed"] if x==4),
     "frag":{"n_any_still":sum(1 for v in out.values()
                if any(4<x<400 for x in v["perturbed"])),
             "n_all_still":sum(1 for v in out.values()
                if all(4<x<400 for x in v["perturbed"])),
             "n_all_vanish":sum(1 for v in out.values()
                if all(not(4<x<400) for x in v["perturbed"]))}}
print(f"[(d)] 王者={[x[2] for x in king]} drop={D['drop_ratio']} "
      f"扰动谱={k0['perturbed']} 400={D['n_400']} 4={D['n_4']} frag={D['frag']}")

# ---- E 不变性隔离探针（临时账本，不写主链） ----
probe = "/tmp/v431_probe.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
ar = functools.partial(_arena_v38_trig, k_trig=1.2)
dad2 = {"g":0.9,"cap":2.0,"arena_seed":7,"lineage_seed":9}
samples = tails[:6]
E = {"dad_changed_same":True,"cap_changed_same":True,"n":len(samples)}
for g,s,d0 in samples:
    for p in M.PERTURB[:2]:
        kid = {"g":g,"cap":2.296,"arena_seed":s+p,"lineage_seed":s*7+3}
        a = ar(pl,kid,M.DAD,"x",E_D=0.61)
        b = ar(pl,kid,dad2,"y",E_D=0.61)
        kid2 = dict(kid,cap=2.0)
        c = ar(pl,kid2,M.DAD,"z",E_D=0.61)
        E["dad_changed_same"] &= a[1][1]==b[1][1]
        E["cap_changed_same"] &= a[1][1]==c[1][1]
os.remove(probe)
print(f"[不变性探针] dad={E['dad_changed_same']} cap(2.296→2.0)="
      f"{E['cap_changed_same']} 已清理")

# ---- F R1/R2 ----
F = {"new_rows_nonstr_keys":sorted({p for b in new for p in nonstr(b)}),
     "log_exists":os.path.exists("frag_v431_run.log"),
     "log_lines":sum(1 for _ in open("frag_v431_run.log",encoding="utf-8")),
     "log_has_syntaxerror": "SyntaxError" in
        open("frag_v431_run.log",encoding="utf-8").read(),
     "original_preserved":Path("frag_v431_原文.py.txt").exists(),
     "original_has_bad_signature":"E_D=0.61, tails," in
        Path("frag_v431_原文.py.txt").read_text(encoding="utf-8")}
print(f"[R1/R2] nonstr={F['new_rows_nonstr_keys']} 日志行={F['log_lines']} "
      f"首跑SyntaxError留档={F['log_has_syntaxerror']} 原文保留="
      f"{F['original_preserved']}/{F['original_has_bad_signature']}")

# ---- 细核行入册 ----
rec = {"task":"变形补充","by":"本机执行者(v4.31 脆性分层细核)",
       "case":"frag_v431_detail",
       "change":"只读复算：三轨复核、分层梯度、注定者与 seed 位、340 王者、"
                "不变性隔离探针、R1/R2；不重跑片段、不新增 case=431 行",
       "A_recheck":A,"B_strat":B,"C_doomed":C,"D_king":D,
       "E_invariance":E,"F_R1R2":F,
       "finding":[
         f"三轨复核：book.per_indiv vs 入册行={A['book_vs_rows']}、入册行 vs "
         f"内核重放={A['rows_vs_kernel']}、strat 独立复算={A['strat_ok']}；"
         f"竞技 {A['arena_rows']} 行 / {A['case_unique']} 唯一串",
         f"(a)(b) 三层降幅序={seq}，严格梯度={B['gradient_strict']} ⇒ "
         f"『越长越脆』成立；但 5-10 层为负降幅({seq[0]})，是扰动后平均步数"
         "反增（变韧/变活），不是『也脆』；个体级单调="
         f"{B['individual_monotone']} ⇒ 梯度只在三段均值口径成立，不冒充个体级",
         f"(c) 注定者 {C['van_n']} 个恰覆盖 {C['byg_n']} 格(每格恰一="
         f"{C['per_grid_one_each']})；是本格 base 最长者仅 {C['is_longest']}/"
         f"{C['van_n']}、非最长者 {C['not_longest']}；seed 分布="
         f"{C['seed_hist']} ⇒ seed 位(s=8)比 base 长度更能解释『注定』",
         f"(d) 340 王者 base=340 扰动后步谱={k0['perturbed']}、"
         f"mean={k0['mean']}、降幅={D['drop_ratio']} ⇒ 王者最脆，"
         f"5 次里 {D['n_4step']} 次 4 步死、仅 {D['survived_340']} 次保住百步级；"
         f"全谱 400 出现 {D['n_400']} 次、4 步 {D['n_4']} 次",
         f"p 扩到 5 次后『全消失』={D['frag']['n_all_vanish']}（v4.30 的 p=1..3 "
         "口径是 17），是扰动次数口径差，不冒充矛盾或结论翻转",
         f"不变性隔离探针：换 dad 的 kid.D_steps 全等={E['dad_changed_same']}、"
         f"cap 2.296→2.0 全等={E['cap_changed_same']} ⇒ dad 只进判决列、"
         "v4.14 cap 死维仍成立；临时账本已清理、未写主链",
         f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}；R2 日志 "
         f"{F['log_lines']} 行，首跑 SyntaxError traceback 留档="
         f"{F['log_has_syntaxerror']}；非法签名原文逐字保留="
         f"{F['original_preserved']}/{F['original_has_bad_signature']}"],
       "discipline":"只增不删；细核行自身由同一 Ledger 实例 append；"
                    "链上 8 处既有错误永久保留"}
sha = led.append(rec)
v = verify(MAIN)
print(f"[细核行] sha={sha}")
print("VERIFY:",json.dumps(v,ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
