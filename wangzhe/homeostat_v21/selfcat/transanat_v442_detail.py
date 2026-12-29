#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.42 细核：三轨复核、(a) 笛卡尔块与两岸、(b) 幸运 seed 对照、
(c) 死亡地理、(d) 340 过度概括精确化、(e) 子集/掉队/两种越境口径、
R1/R2 与行数组成。只据已入册行 + 内核重放只读复算；不重跑片段、
不新增 case=442 行、零新竞技行。"""
import json, re
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import transanat_v442_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
cen = [b for b in new if b.get("case") == "transition_notch_census"][-1]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条 ; census={cen['cell']}")

def nonstr(x, p=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(p + "." + repr(k))
            bad += nonstr(v, p + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x): bad += nonstr(v, p + "[%d]" % i)
    return bad

ROWS = M.build_rows()
cell72 = [r for r in ROWS if str(r.get("tag", "")).startswith("s441_k140_E720_")]
cell70 = [r for r in ROWS if str(r.get("tag", "")).startswith("s441_k140_E700_")]
surv = [r for r in cell72 if r["D_steps"] == 400]
dead = [r for r in cell72 if r["D_steps"] != 400]
g_surv = {f"{r['g']:.3f}": sum(1 for x in surv if f"{x['g']:.3f}" == f"{r['g']:.3f}")
          for r in surv}
seed_surv = {str(r["arena_seed"]): sum(1 for x in surv
             if str(x["arena_seed"]) == str(r["arena_seed"])) for r in surv}
core = [r for r in surv if 1.1 <= r["g"] <= 1.95]
cross = [r for r in surv if r["g"] < 1.1 or r["g"] > 1.95]
set70 = {(r["g"], r["arena_seed"]) for r in cell70 if r["D_steps"] == 400}
surv70 = [r for r in cell70 if r["D_steps"] == 400]
lost = [r for r in surv70
        if (r["g"], r["arena_seed"]) not in {(x["g"], x["arena_seed"]) for x in surv}]
deadg = {f"{r['g']:.3f}": sum(1 for x in dead if f"{x['g']:.3f}" == f"{r['g']:.3f}")
         for r in dead}

# ---- A 三轨复核 ----
P = M.kernel_probe_72()
A = {"rows_n": len(ROWS), "cell72_n": len(cell72), "cell70_n": len(cell70),
     "surv_n": len(surv), "dead_n": len(dead),
     "g_profile_agree": g_surv == cen["g_profile"],
     "seed_profile_agree": seed_surv == cen["seed_profile"],
     "death_steps_agree": sorted(r["D_steps"] for r in dead) == cen["death_steps"],
     "max_hang_agree": P["max_hang"] == cen["max_hang"],
     "kernel_vs_rows": all(M.kernel_replay(r["g"], r["arena_seed"], M.K, M.E72)["d"]
                           == r["D_steps"] for r in cell72),
     "zero_new_arena": sum(1 for b in new
        if str(b.get("case", "")).startswith("arena2_")) == 0}
A["all_tracks"] = all(A[k] for k in ("g_profile_agree", "seed_profile_agree",
                      "death_steps_agree", "max_hang_agree", "kernel_vs_rows"))
print(f"[A 三轨] {A['all_tracks']} ; 零新竞技行={A['zero_new_arena']}")

# ---- B (a) 笛卡尔块与两岸 ----
CORE_G = len({r["g"] for r in core})
CORE_SEEDS = sorted({r["arena_seed"] for r in core})
B = {"g_distinct": len(g_surv), "g_min": min(g_surv), "g_max": max(g_surv),
     "core_g": CORE_G, "core_n": len(core), "core_seeds": CORE_SEEDS,
     "cartesian": len(core) == CORE_G * len(CORE_SEEDS),
     "per_g_count": dict(Counter(len([x for x in surv
        if f"{x['g']:.3f}" == g]) for g in g_surv)),
     "low_g_dead": sum(n for g, n in deadg.items() if float(g) < 1.1),
     "high_g_dead": sum(n for g, n in deadg.items() if float(g) > 1.95),
     "core_dead_per_g": sorted({deadg.get(f"{r['g']:.3f}", 0) for r in core})}
B["exact_left_edge"] = {
  "issue": "变形行 finding[2] 说『34 格落在原窗 [1.1,1.95] 内』准确，"
           "但可再精确：0.70 档窗为 [1.1,1.95] 共 35 格，0.72 档幸存者"
           "最小 g=1.125 ⇒ 左缘从 1.1 收到 1.125（少了 g=1.1 整格），"
           "右岸反而冒出 1 个 g=1.975 越境个体（超出 1.95）",
  "handling": "精确化为『左缘收一格、右岸冒一个越境』，"
              "数据字段正确、不回改旧行"}
print(f"[(a)] 笛卡尔 {CORE_G}×{len(CORE_SEEDS)}={len(core)} 成立={B['cartesian']} "
      f"low死={B['low_g_dead']} high死={B['high_g_dead']}")

# ---- C (b) seed 对照 ----
C = {"seed_cover": len(seed_surv), "seed_set": sorted(int(s) for s in seed_surv),
     "seed_profile": {s: seed_surv[s] for s in sorted(seed_surv)},
     "v430_set": [1, 3, 4, 7, 8],
     "is_subset_v430": set(int(s) for s in seed_surv) <= {1, 3, 4, 7, 8},
     "lost_seed_from_v430": sorted({1,3,4,7,8} - set(int(s) for s in seed_surv))}
print(f"[(b)] seed 集={C['seed_set']} 是 v430 子集={C['is_subset_v430']} "
      f"少={C['lost_seed_from_v430']}")

# ---- D (c) 死亡地理 ----
D = {"death_steps_distinct": sorted(set(cen["death_steps"])),
     "death_steps_hist": {str(a): b for a, b in
        sorted(Counter(r["D_steps"] for r in dead).items())},
     "dead_g_distinct": len(deadg),
     "dead_g_uniform12": all(n == 12 for n in deadg.values()),
     "core_dead_per_g": B["core_dead_per_g"],
     "edge_dead_per_g": sorted({n for g, n in deadg.items()
        if float(g) < 1.1 or float(g) > 1.95})}
print(f"[(c)] 死步谱={D['death_steps_distinct']} g位={D['dead_g_distinct']} "
      f"均匀12={D['dead_g_uniform12']}")

# ---- E (d) 340 过度概括精确化 ----
PAT = re.compile(r"arena2_s(\d+)_k(\d+)_E(\d+)_g(\d+)_s(\d+)$")
c340 = Counter()
for b in rows:
    if b.get("task") != 5: continue
    m = PAT.search(str(b.get("case", "")))
    if m and b["kid"]["D_steps"] == 340:
        c340[(int(m.group(2))/100, int(m.group(3))/1000)] += 1
E = {"hang_n": P["hang_n"], "hang_distinct": P["hang_distinct"],
     "max_hang": P["max_hang"], "340_v441_total": M.check_340_across_v441(),
     "340_history_cells": [{"k": k, "E": e, "n": n}
                           for (k, e), n in sorted(c340.items())],
     "340_history_cells_n": len(c340), "340_history_total": sum(c340.values()),
     "dead_r3": sorted(P["dead_r_dist"]) == ["3"],
     "dead_b4": sorted(P["dead_br_dist"]) == ["4"]}
E["exact_340"] = {
  "issue": "变形行 finding[5] 写『340 只在 k1.2/k1.6/k2.0 的低 E 档出现』"
           "方向对但措辞松：实测全链 340 出现在 " + str(len(c340)) +
           " 个 (k,E) 档共 " + str(sum(c340.values())) + " 次，"
           "含 k1.2 悬崖附近(0.605/0.61)、k1.6@0.61、k2.0@0.8；"
           "k2.0@0.8 相对该臂 ceiling 1.05 属中低档，不宜统称『低 E』",
  "handling": "精确化为『340 是少数特定 (k,E) 档的长尾、非跨 k 普适，"
              "v4.41 六档全 0』，数据字段正确、不回改旧行"}
print(f"[(d)] max_hang={E['max_hang']} 340 历史档={E['340_history_cells_n']} "
      f"v441 六档 340 总数={sum(x['n340'] for x in E['340_v441_total'].values())}")

# ---- F (e) 子集/掉队/两种越境 ----
F = {"subset_of_070": cen["subset_of_070"], "surv70_n": len(surv70),
     "surv70_g_distinct": len({r["g"] for r in surv70}),
     "lost_n": len(lost),
     "lost_nonlucky_seed": sum(1 for r in lost if r["arena_seed"] not in {1,3,4,8}),
     "lost_seed_set": sorted({r["arena_seed"] for r in lost}),
     "lost_outside_window": sum(1 for r in lost if r["g"] < 1.1 or r["g"] > 1.95),
     "cross_border": len(cross), "cross_g": cen["cross_g"],
     "cross_indiv": [{"g": r["g"], "seed": r["arena_seed"]} for r in cross],
     "kernel_probe_e": {"surv_r": P["surv_r_dist"],
       "surv_max_absS": P["surv_max_absS"],
       "surv_margin_min": P["surv_margin_min"], "thr": P["thr"]},
     "two_kinds": "档级『个体越境』(137 越过中位断崖) vs "
                  "g 空间越界(1 个 g=1.975)，片段 cross_border 只数后者"}
print(f"[(e)] 子集={F['subset_of_070']}/137 掉队={F['lost_n']} "
      f"非幸运seed={F['lost_nonlucky_seed']} 越境={F['cross_border']}")

# ---- G R1/R2 与行数组成 ----
G = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("transanat_v442_run.log", encoding="utf-8")),
     "log_pass": "TRANSANAT_V442_RUN PASS" in
        open("transanat_v442_run.log", encoding="utf-8").read(),
     "original_preserved": Path("transanat_v442_原文.py.txt").exists()}
comp = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
  "contract": sum(1 for b in new if b.get("task") == "契约"),
  "census": sum(1 for b in new if b.get("case") == "transition_notch_census"),
  "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
  "shape": sum(1 for b in new if b.get("task") == "变形"),
  "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
comp["sum_check"] = sum(comp[k] for k in ("contract","census","arena",
                        "shape","supplement")) == len(new)
print(f"[R1/R2] nonstr={G['new_rows_nonstr_keys']} 日志={G['log_lines']}行 "
      f"PASS={G['log_pass']} 组成自洽={comp['sum_check']}")

REC = {"task": "变形补充", "by": "本机执行者(v4.42 细核)",
 "case": "transanat_v442_detail",
 "change": "只读复算：三轨复核、(a) 笛卡尔块与两岸左缘精确化、"
           "(b) 幸运 seed 对照、(c) 死亡地理、(d) 340 过度概括精确化、"
           "(e) 子集/掉队/两种越境口径、R1/R2 与行数组成；"
           "不重跑片段、不新增 case=442 行、零新竞技行",
 "A_recheck": A, "B_geography": B, "C_seed": C, "D_death": D,
 "E_hang": E, "F_cross": F, "G_R1R2": G, "line_composition": comp,
 "finding": [
   f"三轨复核全绿={A['all_tracks']}：整理 rows {A['rows_n']} 行 ↔ 入册 "
   f"census 行 ↔ HomeostatTrig 内核重放逐项一致（g/seed/death_steps/max_hang/"
   f"kernel）；cell72={A['cell72_n']} 活 {A['surv_n']} 死 {A['dead_n']}，"
   f"零新竞技行={A['zero_new_arena']}",
   f"(a) 笛卡尔块精确化：{B['core_g']} g × {len(B['core_seeds'])} 幸运 seed "
   f"= {B['core_n']}（CARTESIAN={B['cartesian']}），每 g 计数分布="
   f"{B['per_g_count']}；low 端死 {B['low_g_dead']}、high 端死 "
   f"{B['high_g_dead']}、核心带每格死 {B['core_dead_per_g']} ⇒ "
   f"{B['exact_left_edge']['issue']}；{B['exact_left_edge']['handling']}",
   f"(b) seed 对照：覆盖 {C['seed_cover']}/12、集 {C['seed_set']}、"
   f"计数 {C['seed_profile']}；是 v4.30 {{1,3,4,7,8}} 子集="
   f"{C['is_subset_v430']}、少 seed {C['lost_seed_from_v430']} ⇒ "
   "幸运 seed 主导且越境 seed 集随场压收窄",
   f"(c) 死亡地理：死步谱 {D['death_steps_distinct']}、hist="
   f"{D['death_steps_hist']}；g 位 {D['dead_g_distinct']} 格、均匀12="
   f"{D['dead_g_uniform12']}、核心带每格死 {D['core_dead_per_g']}、"
   f"两端每格死 {D['edge_dead_per_g']} ⇒ "
   "死者是『全体 minus 核心带×幸运 seed』",
   f"(d) 340 精确化：{E['exact_340']['issue']}；"
   f"{E['exact_340']['handling']}；本档吊命 {E['hang_n']} 个、"
   f"谱 {E['hang_distinct']}、max_hang={E['max_hang']}，"
   f"v441 六档 340 总数="
   f"{sum(x['n340'] for x in E['340_v441_total'].values())}；"
   f"死者 r⊆{{3}}={E['dead_r3']}、破阈⊆{{4}}={E['dead_b4']} ⇒ "
   "折回预算 3 / 破阈 4 在过渡档仍成立",
   f"(e) 子集/掉队/越境：subset={F['subset_of_070']}/137（100%）、"
   f"0.70 幸存 {F['surv70_n']}、掉队 {F['lost_n']}（其中 "
   f"{F['lost_nonlucky_seed']} 个非幸运 seed）⇒ 活过断崖主要是 seed 筛选；"
   f"g 窗外越境 {F['cross_border']} 个 {F['cross_indiv']}；"
   f"两种口径={F['two_kinds']}；内核探针 margin_min="
   f"{F['kernel_probe_e']['surv_margin_min']} ⇒ 贴边复现",
   f"R1 本轮新行递归非字符串键={G['new_rows_nonstr_keys']}；R2 日志 "
   f"{G['log_lines']} 行、PASS 留档={G['log_pass']}；"
   f"原文保留={G['original_preserved']}；组成自洽={comp['sum_check']}",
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
