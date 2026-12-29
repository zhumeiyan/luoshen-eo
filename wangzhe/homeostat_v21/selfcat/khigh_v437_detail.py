#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.37 细核：三臂三轨复核、(b) 上悬崖/带判据、(c) 序列饱和、
(d) 折回预算口径、不变性隔离探针、R1/R2。只据已入册行 + 内核重放只读复算；
不重跑片段、不新增 case=437 行。"""
import json, os, functools, re
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import khigh_v437_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
scans = [b for b in new if b.get("case") == "k_upper_cliff"]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条 ; k_upper_cliff={len(scans)}")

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
          and str(b.get("case", "")).startswith("arena2_s437_k")]
pert = {}
for b in arenas:
    m = M.PAT.search(str(b.get("case", "")))
    pert[(int(m.group(1))/100, int(m.group(3))/1000,
          int(m.group(4)))] = b["kid"]["D_steps"]

# ---- A 三臂三轨复核 ----
A = {"arena_rows": len(arenas), "case_unique": len({str(b.get("case","")) for b in arenas}),
     "pert_groups": len(pert), "scan_rows": len(scans), "per_arm": {}}
for sc in scans:
    k = sc["k_trig"]
    gm = {float(g): d for g, d in sc["grid_median"].items()}
    med_rows = {g: sorted(pert[(k, g, s)] for s in range(M.SEEDS))[M.SEEDS//2]
                for g in M.GS}
    alive = [g for g in M.GS if gm[g] == 400]
    A["per_arm"][f"k{k}"] = {
      "med_agree": all(gm[g] == med_rows[g] for g in M.GS),
      "rows_vs_kernel": all(pert[(k, g, s)] == M.kernel_replay(g, s, k)["d"]
                            for g in M.GS for s in range(M.SEEDS)),
      "alive_agree": sc["alive_cells"] == len(alive),
      "window_agree": (sc["window"] == [min(alive), max(alive)] if alive
                       else sc["window"] == "空（全离决）"),
      "indiv_agree": sc["indiv_survivors"] ==
        sum(1 for g in M.GS for s in range(M.SEEDS) if pert[(k, g, s)] == 400),
      "alive": len(alive), "window": sc["window"],
      "indiv": sc["indiv_survivors"],
      "med_distinct": sorted({int(d) for d in sc["grid_median"].values()})}
A["all_tracks"] = all(all(v[x] for x in ("med_agree","rows_vs_kernel",
                        "alive_agree","window_agree","indiv_agree"))
                      for v in A["per_arm"].values())
print(f"[A 三轨] {A['all_tracks']} ; {A['arena_rows']} 行/{A['case_unique']} 唯一串")

# ---- B (b) 上悬崖 / 带判据 ----
hist = {}
for b in rows:
    if b.get("case") in ("knob_scan", "knob_ceiling", "k_upper_cliff") \
       and b.get("E_D") == 0.61:
        hist[b["k_trig"]] = {"alive": b["alive_cells"],
                             "indiv": b["indiv_survivors"]}
seq_k = sorted(hist)
seq_alive = [hist[k]["alive"] for k in seq_k]
seq_indiv = [hist[k]["indiv"] for k in seq_k]
B = {"k_seq": seq_k, "alive_seq": seq_alive, "indiv_seq": seq_indiv,
     "monotone_nondecreasing": all(seq_alive[i] <= seq_alive[i+1]
                                   for i in range(len(seq_alive)-1)),
     "any_decrease": any(seq_alive[i] > seq_alive[i+1]
                         for i in range(len(seq_alive)-1)),
     "indiv_monotone_nondecreasing": all(seq_indiv[i] <= seq_indiv[i+1]
                                         for i in range(len(seq_indiv)-1)),
     "plateau_at": [k for k in seq_k if hist[k]["alive"] == 49],
     "plateau_indiv_588": [k for k in seq_k if hist[k]["indiv"] == 588]}
print(f"[(b)(c)] alive_seq={seq_alive} ; 单调不减={B['monotone_nondecreasing']} "
      f"转降={B['any_decrease']} ; 平台={B['plateau_at']}")

# ---- C (d) 折回预算口径 ----
probes = {k: M.dead_probe(k) for k in M.KS}
C = {"thr_by_k": {f"k{k}": round(0.5*k, 4) for k in M.KS},
     "dead_n": {f"k{k}": probes[k]["dead_n"] for k in M.KS},
     "r_dist": {f"k{k}": probes[k]["r_dist"] for k in M.KS},
     "broke_dist": {f"k{k}": probes[k]["broke_dist"] for k in M.KS},
     "g_dist": {f"k{k}": probes[k]["g_dist"] for k in M.KS},
     "nonempty_arms": [k for k in M.KS if probes[k]["dead_n"] > 0]}
C["r_all3_on_nonempty"] = all(set(probes[k]["r_dist"]) == {"3"}
                              for k in C["nonempty_arms"])
C["broke_all4_on_nonempty"] = all(set(probes[k]["broke_dist"]) == {"4"}
                                  for k in C["nonempty_arms"])
C["low_g_dead"] = sum(1 for k in M.KS for x in probes[k]["dead"] if x["g"] < 1.0)
C["probe_vs_book_dead"] = all(
    probes[k]["dead_n"] == sum(1 for g in M.GS for s in range(M.SEEDS)
                               if pert[(k, g, s)] < 400) for k in M.KS)
print(f"[(d)] {C}")

# ---- D 不变性隔离探针（临时账本，不写主链） ----
probe = "/tmp/v437_probe.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
ar = functools.partial(_arena_v38_trig, k_trig=2.0)
dad2 = {"g": 0.9, "cap": 2.0, "arena_seed": 7, "lineage_seed": 9}
D = {"dad_same": True, "cap_same": True}
for g, s in [(0.8, 0), (1.4, 3), (2.0, 8)]:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s*7+3}
    a = ar(pl, kid, M.DAD, "x", E_D=0.61)
    b = ar(pl, kid, dad2, "y", E_D=0.61)
    c = ar(pl, dict(kid, cap=2.0), M.DAD, "z", E_D=0.61)
    D["dad_same"] &= a[1][1] == b[1][1]
    D["cap_same"] &= a[1][1] == c[1][1]
os.remove(probe)
print(f"[不变性] dad={D['dad_same']} cap={D['cap_same']} 已清理")

# ---- E R1/R2 与行数组成 ----
E = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("khigh_v437_run.log", encoding="utf-8")),
     "log_pass": "KHIGH_V437_RUN PASS" in
        open("khigh_v437_run.log", encoding="utf-8").read(),
     "original_preserved": Path("khigh_v437_原文.py.txt").exists()}
comp = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
  "contract": sum(1 for b in new if b.get("task") == "契约"),
  "arena": len(arenas), "k_upper_cliff": len(scans),
  "shape": sum(1 for b in new if b.get("task") == "变形"),
  "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
comp["sum_check"] = sum(comp[k] for k in ("contract","arena","k_upper_cliff",
                                        "shape","supplement")) == len(new)
print(f"[R1/R2] nonstr={E['new_rows_nonstr_keys']} 日志={E['log_lines']}行 "
      f"PASS={E['log_pass']} 组成自洽={comp['sum_check']}")

REC = {"task": "变形补充", "by": "本机执行者(v4.37 细核)",
 "case": "khigh_v437_detail",
 "change": "只读复算：三臂三轨复核、(b) 上悬崖/带判据、(c) 序列饱和、"
           "(d) 折回预算口径、不变性隔离探针、R1/R2；不重跑片段、"
           "不新增 case=437 行",
 "A_recheck": A, "B_cliff_band": B, "C_probe_d": C,
 "D_invariance": D, "E_R1R2": E, "line_composition": comp,
 "finding": [
   f"三轨复核全绿={A['all_tracks']}：竞技 {A['arena_rows']} 行 / "
   f"{A['case_unique']} 唯一串 / {A['pert_groups']} 组，三条 k_upper_cliff "
   "与入册行、HomeostatTrig 内核重放逐项一致（med/window/alive/indiv 同核）",
   f"(b) 上悬崖/带判据：0.61 全序列 k={B['k_seq']}、活格={B['alive_seq']}"
   f" 单调不减={B['monotone_nondecreasing']}、转降={B['any_decrease']} ⇒ "
   "『k↑ 活格转降即 k 响应是带』未落，『窗带 [k_lo,k_hi] 开始成形』未落；"
   f"k≥{min(B['plateau_at'])} 起 49/49 全谱平台饱和，"
   "低 g 端欠修正漂死未扩散（低 g 死者=" + str(C["low_g_dead"]) + "）",
   f"(c) 个体序列={B['indiv_seq']} 单调不减="
   f"{B['indiv_monotone_nondecreasing']}，588 个体零死出现在 "
   f"k={B['plateau_indiv_588']}；接续 v4.34/35 的 0→167→425→503→536→578 "
   "后到 586→588→588 饱和",
   f"(d) 折回预算口径：{C}；有死者的臂={C['nonempty_arms']}，"
   f"其 r 全 3={C['r_all3_on_nonempty']}、破本臂阈值全 4="
   f"{C['broke_all4_on_nonempty']}、探针死数与入册竞技行一致="
   f"{C['probe_vs_book_dead']} ⇒ 折回预算 3 在『有死者的臂』里是旋钮不变量，"
   "与 v4.36 k1.6 一致；k2.0/2.2 死者空集，不冒充全谱已证",
   f"破阈口径：随臂变化的 0.5*k={C['thr_by_k']}（0.9/1.0/1.1），"
   "与 v4.36 的 0.6 基准线分开；k1.8 仅存 2 死者全在 g=2.0",
   f"不变性隔离探针：换 dad 全等={D['dad_same']}、cap 2.296→2.0 全等="
   f"{D['cap_same']} ⇒ dad 只进判决列、v4.14 cap 死维仍成立；"
   "临时账本已清理、未写主链",
   f"R1 本轮新行递归非字符串键={E['new_rows_nonstr_keys']}；R2 日志 "
   f"{E['log_lines']} 行、PASS 留档={E['log_pass']}；"
   f"原文保留={E['original_preserved']}；组成自洽={comp['sum_check']}",
   f"链既有 8 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行自身由同一 Ledger 实例 append；"
               "链上 8 处既有错误永久保留"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[细核行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
