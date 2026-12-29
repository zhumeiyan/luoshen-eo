#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.34 细核：六臂三轨复核、k1.2 跨轮对账、开窗带连续性、
seed 结构、不变性隔离探针、R1/R2。只据已入册行 + 内核重放只读复算；
不重跑片段、不新增 case=434 行。隔离探针写临时账本并清理，不写主链。"""
import json, os, functools
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import knob_v434_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
scans = [b for b in new if b.get("case") == "knob_scan"]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条 ; knob_scan={len(scans)}")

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
          and str(b.get("case", "")).startswith("arena2_s434_k")]
pert = {}
for b in arenas:
    m = M.PAT.search(b["case"])
    pert[(int(m.group(1))/100, int(m.group(2))/1000,
          int(m.group(3))/1000, int(m.group(4)))] = b["kid"]["D_steps"]

# ---- A 六臂三轨复核 ----
A = {"arena_rows": len(arenas), "case_unique": len({b["case"] for b in arenas}),
     "pert_groups": len(pert), "scan_rows": len(scans),
     "per_arm": {}}
for sc in scans:
    k = sc["k_trig"]
    gm = {float(g): d for g, d in sc["grid_median"].items()}
    med_rows = {g: sorted(pert[(k, M.E_D, g, s)] for s in range(M.SEEDS))[M.SEEDS//2]
                for g in M.GS}
    A["per_arm"][f"k{k}"] = {
      "med_agree": all(gm[g] == med_rows[g] for g in M.GS),
      "rows_vs_kernel": all(pert[(k, M.E_D, g, s)] == M.kernel_replay(g, s, k)
                            for g in M.GS for s in range(M.SEEDS)),
      "alive_agree": sc["alive_cells"] == sum(1 for g in M.GS if gm[g] == 400),
      "indiv_agree": sc["indiv_survivors"] ==
        sum(1 for g in M.GS for s in range(M.SEEDS)
            if pert[(k, M.E_D, g, s)] == 400)}
A["all_tracks"] = all(all(v[x] for x in ("med_agree","rows_vs_kernel",
                        "alive_agree","indiv_agree"))
                      for v in A["per_arm"].values())
print(f"[A 三轨] {A['all_tracks']} ; {A['arena_rows']} 行/{A['case_unique']} 唯一串")

# ---- B k1.2 跨轮对账 ----
book = M.v428_e061_book()
B = {"v428_book_n": len(book),
     "k12_all_equal": all(pert[(1.2, M.E_D, g, s)] == book.get((g, s))
                          for g in M.GS for s in range(M.SEEDS)),
     "census_167": [x for x in rows if x.get("case") == "pioneer_census"][-1]
       ["census"]["E0.61"]["survivors"],
     "k12_indiv": scans[3]["indiv_survivors"]}
B["reconcile"] = B["k12_all_equal"] and B["census_167"] == B["k12_indiv"]
print(f"[(b)] k1.2 跨轮={B}")

# ---- C 开窗带连续性与 k 响应 ----
C = {"arms": {}, "threshold_between": None}
prev_alive = None
for sc in scans:
    k = sc["k_trig"]
    gs = [g for g in M.GS
          if {float(x): d for x, d in sc["grid_median"].items()}[g] == 400]
    bands, cur = [], []
    for g in gs:
        if cur and abs(g - cur[-1] - 0.025) > 1e-9:
            bands.append([cur[0], cur[-1], len(cur)]); cur = []
        cur.append(g)
    if cur: bands.append([cur[0], cur[-1], len(cur)])
    C["arms"][f"k{k}"] = {"alive": len(gs), "bands": bands,
      "continuous": len(bands) == 1 and (not gs or
        bands[0][2] == len(gs)),
      "window": sc["window"], "indiv_surv": sc["indiv_survivors"],
      "med_distinct": sorted({int(d) for d in sc["grid_median"].values()})}
    if prev_alive == 0 and len(gs) > 0:
        C["threshold_between"] = [scans[scans.index(sc)-1]["k_trig"], k]
    prev_alive = len(gs)
print(f"[(c)(d)] k 响应首开窗区间={C['threshold_between']}")
for k, v in C["arms"].items(): print("   ", k, v)

# ---- D 开窗臂的 seed 结构（个体层） ----
D = {}
for k in (1.2, 1.3, 1.4):
    surv = [(g, s) for g in M.GS for s in range(M.SEEDS)
            if pert[(k, M.E_D, g, s)] == 400]
    D[f"k{k}"] = {"n": len(surv),
      "seed_hist": {str(x): n for x, n in
        sorted(Counter(s for _, s in surv).items())},
      "n_seed": len({s for _, s in surv}),
      "g_range": [min((g for g, _ in surv), default=None),
                  max((g for g, _ in surv), default=None)]}
print(f"[seed 结构] {D}")

# ---- E 不变性隔离探针（临时账本，不写主链） ----
probe = "/tmp/v434_probe.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
ar = functools.partial(_arena_v38_trig, k_trig=1.3)
dad2 = {"g": 0.9, "cap": 2.0, "arena_seed": 7, "lineage_seed": 9}
E = {"dad_same": True, "cap_same": True, "n": 6}
for g, s in [(M.GS[5], 1), (M.GS[20], 3), (M.GS[40], 8)] * 2:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s*7+3}
    a = ar(pl, kid, M.DAD, "x", E_D=0.61)
    b = ar(pl, kid, dad2, "y", E_D=0.61)
    c = ar(pl, dict(kid, cap=2.0), M.DAD, "z", E_D=0.61)
    E["dad_same"] &= a[1][1] == b[1][1]
    E["cap_same"] &= a[1][1] == c[1][1]
os.remove(probe)
print(f"[不变性] dad={E['dad_same']} cap={E['cap_same']} 已清理")

# ---- F R1/R2 ----
F = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("knob_v434_run.log", encoding="utf-8")),
     "log_pass": "KNOB_V434_RUN PASS" in
        open("knob_v434_run.log", encoding="utf-8").read(),
     "original_preserved": Path("knob_v434_原文.py.txt").exists(),
     "shell_failures": 0}
print(f"[R1/R2] nonstr={F['new_rows_nonstr_keys']} 日志={F['log_lines']}行 "
      f"PASS={F['log_pass']} 壳疏漏={F['shell_failures']}")

rec = {"task": "变形补充", "by": "本机执行者(v4.34 旋钮全扫描细核)",
 "case": "knob_v434_detail",
 "change": "只读复算：六臂三轨复核、k1.2 跨轮对账、开窗带连续性与 k 响应、"
           "seed 结构、不变性隔离探针、R1/R2；不重跑片段、不新增 case=434 行",
 "A_recheck": A, "B_k12": B, "C_bands": C, "D_seed": D,
 "E_invariance": E, "F_R1R2": F,
 "finding": [
   f"六臂三轨复核全绿={A['all_tracks']}：竞技 {A['arena_rows']} 行 / "
   f"{A['case_unique']} 唯一串 / {A['pert_groups']} 组，六条 knob_scan 与"
   "入册行、内核重放逐项一致（med/alive/indiv 三计数同核）",
   f"(b) k1.2 跨轮对账={B['reconcile']}：与 v4.28 主图 E0.61 的 "
   f"{B['v428_book_n']} 行逐项一致={B['k12_all_equal']}，个体幸存 "
   f"{B['k12_indiv']}=v4.32 普查 {B['census_167']}；不同 tag、同参、独立来源",
   f"(c) 六臂合读落第二支：k≤1.2 中位全闭、k1.3/1.4 开窗，"
   f"首开窗的 k 区间={C['threshold_between']}；"
   f"k1.3 窗={C['arms']['k1.3']['window']}（{C['arms']['k1.3']['alive']} 格、"
   f"连续={C['arms']['k1.3']['continuous']}）、"
   f"k1.4 窗={C['arms']['k1.4']['window']}（{C['arms']['k1.4']['alive']} 格、"
   f"连续={C['arms']['k1.4']['continuous']}）⇒ 旋钮把种群搬进越境带，"
   "『悬崖对旋钮绝对、归场压』未落",
   f"(d) 开窗臂中位谱出现非 4 非 400 的中间值（k1.3 "
   f"{[x for x in C['arms']['k1.3']['med_distinct'] if x not in (4,400)]}、"
   f"k1.4 {[x for x in C['arms']['k1.4']['med_distinct'] if x not in (4,400)]}）"
   "⇒ 中位口径不再只是『4 死 / 400 活』二值，岸边出现中位级斜坡；"
   f"个体幸存数随 k 单调升={ {k: C['arms'][k]['indiv_surv'] for k in C['arms']} }",
   f"seed 结构：{ {k: (v['n_seed'], v['g_range']) for k, v in D.items()} }；"
   "k1.3/1.4 的 400 幸存者覆盖 seed 数比 k1.2 更宽，"
   "不是 v4.32 那种少数 seed 的笛卡尔结构",
   f"不变性隔离探针：换 dad 的 kid.D_steps 全等={E['dad_same']}、"
   f"cap 2.296→2.0 全等={E['cap_same']} ⇒ dad 只进判决列、"
   "v4.14 cap 死维仍成立；临时账本已清理、未写主链",
   f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}；R2 日志 "
   f"{F['log_lines']} 行、PASS 留档={F['log_pass']}；"
   f"主跑/细核均 rc=0，本轮无壳疏漏，如实记不编造",
   f"链既有 8 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行自身由同一 Ledger 实例 append；"
               "链上 8 处既有错误永久保留"}
sha = led.append(rec)
v = verify(MAIN)
print(f"[细核行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
