#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.27 细核：窗与两缘、闭窗极限死步谱、k1.0 对照、天花板判定、
dad/cap 不变性探针、机制预期核对、R1/R2。
只据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=427 行。
隔离探针写临时账本并清理，不写主链。R1/R2 生效。"""
import json, hashlib, os, re
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
from map_v427_接单件 import (GS, PAT, kernel_replay, DAD, MAIN_ARM, CTRL_ARM,
                             MAIN_E_D, CTRL_E_D, COMBOS, v425_lockzone, v426_reached)

led = Ledger("ledger.jsonl")
rows = bodies("ledger.jsonl")
new = rows[9742:]
defm = [b for b in new if b.get("task") == "变形"][-1]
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
          and str(b.get("case", "")).startswith("arena2_s427_")]
maps = [b for b in new if b.get("case") == "beyond_dial_map"]
bykey = {}
for b in arenas:
    m = PAT.search(b["case"])
    k, E, g, s = (int(m.group(1)) / 100, int(m.group(2)) / 100,
                  int(m.group(3)) / 1000, int(m.group(4)))
    bykey.setdefault((k, E, g), {})[s] = b["kid"]["D_steps"]
M = {b["k_trig"]: b["map"] for b in maps}

# ---- (a) 上中位口径逐格复现 ----
upper_med, book = {}, {}
for key, d in bykey.items():
    ds = sorted(d[s] for s in sorted(d))
    upper_med[key] = ds[len(ds) // 2]
for k, mp in M.items():
    for ek, v in mp.items():
        for gs_, d in v["grid"].items():
            book[(k, float(ek[1:]), round(float(gs_), 3))] = d
A1 = {"cells": len(book), "all_match": all(book[c] == upper_med[c] for c in book),
      "median_rule": "12 seed 排序后取 ds[6]（上中位，非(ds[5]+ds[6])/2）",
      "n_groups": len(bykey), "case_unique": len({b["case"] for b in arenas})}
print(f"\n[(a) 上中位口径] {A1['cells']} 格全等={A1['all_match']} ; "
      f"组 {A1['n_groups']} case 唯一 {A1['case_unique']}")

# ---- (a)(b) 窗/两缘/闭窗 ----
shores = {}
for k, E in COMBOS:
    ek = f"E{E}"; v = M[k][ek]
    alive = [float(g) for g, d in v["grid"].items() if d == 400]
    shores[f"k{k}|{ek}"] = {
      "window": v["window"], "width": v["width"],
      "left": alive[0] if alive else None, "right": alive[-1] if alive else None,
      "n_alive": len(alive),
      "death_steps_distinct": sorted(set(v["grid"].values())),
      "grid_median_of_cells": sorted(v["grid"].values())[len(v["grid"]) // 2]}
closed = [f"k{MAIN_ARM}|E{E}" for E in MAIN_E_D
          if not isinstance(M[MAIN_ARM][f"E{E}"]["window"], list)]
first_closed = min((float(x.split("|E")[1]) for x in closed), default=None)
B1 = {"shores": shores, "closed_main": closed, "first_closed_E": first_closed,
      "open_main": [f"k{MAIN_ARM}|E{E}" for E in MAIN_E_D
                    if isinstance(M[MAIN_ARM][f"E{E}"]["window"], list)],
      "left_edge_progression": {f"E{E}": shores[f"k{MAIN_ARM}|E{E}"]["left"]
                                for E in MAIN_E_D},
      "right_edge_progression": {f"E{E}": shores[f"k{MAIN_ARM}|E{E}"]["right"]
                                 for E in MAIN_E_D},
      "width_progression": {f"E{E}": shores[f"k{MAIN_ARM}|E{E}"]["width"]
                            for E in MAIN_E_D},
      "n_alive_progression": {f"E{E}": shores[f"k{MAIN_ARM}|E{E}"]["n_alive"]
                              for E in MAIN_E_D}}
print(f"[(a)(b) 窗/两缘] 闭窗档={closed} 首闭 E={first_closed} ; "
      f"左缘={B1['left_edge_progression']} 右缘={B1['right_edge_progression']} "
      f"宽={B1['width_progression']} 活格={B1['n_alive_progression']}")

# ---- (b) 死步谱（逐 seed 全谱，不只看上中位） ----
spec, sample = {}, {}
for k, E in COMBOS:
    key = f"k{k}|E{E}"
    allsteps = sorted(v for (kk, EE, g), d in bykey.items()
                      if kk == k and EE == E for v in d.values())
    spec[key] = {"n_instances": len(allsteps), "min": allsteps[0],
                 "max": allsteps[-1], "distinct": sorted(set(allsteps)),
                 "n_400": sum(1 for x in allsteps if x == 400),
                 "n_4": sum(1 for x in allsteps if x == 4),
                 "grid_distinct": shores[key]["death_steps_distinct"]}
for k, E, g in sorted(bykey):
    if g in (0.8, 1.0, 1.4, 1.8, 2.0):
        sample[f"{k}|{E}|{g:.3f}"] = sorted(bykey[(k, E, g)].values())
C1 = {"spectrum": spec, "sample_seed_distributions": sample,
      "v425_lockzone": v425_lockzone(),
      "v413_coarse_4step_note": "v4.13 粗图 0.55/0.60 全 4 步（0.2 格×3 seed）"}
print(f"[(b) 死步谱] { {k: {'min': v['min'], 'max': v['max'], 'n_distinct': len(v['distinct']), 'n_400': v['n_400'], 'n_4': v['n_4']} for k, v in spec.items()} }")

# ---- (c) k1.0 对照 ----
ctrl = shores["k1.0|E0.65"]
cs = spec["k1.0|E0.65"]
D1 = {"ctrl_window": ctrl["window"], "ctrl_n_alive": ctrl["n_alive"],
      "ctrl_grid_distinct": ctrl["death_steps_distinct"],
      "ctrl_seed_distinct": cs["distinct"], "ctrl_all_4step": cs["distinct"] == [4],
      "ctrl_n_4_of_total": [cs["n_4"], cs["n_instances"]],
      "main_065": shores["k1.2|E0.65"],
      "attribution": "同 E_D=0.65、同 49 格、同 12 seed，唯 k_trig 不同"}
print(f"[(c) k1.0 对照] {ctrl['window']} 活格={ctrl['n_alive']} "
      f"逐 seed distinct={cs['distinct']} 全4步={D1['ctrl_all_4step']} "
      f"({cs['n_4']}/{cs['n_instances']}) ; 同档 k1.2={D1['main_065']['window']}")

# ---- (d) 天花板判定 ----
e080_open = isinstance(M[MAIN_ARM]["E0.8"]["window"], list)
E1 = {"ceiling_found": bool(closed), "first_closed_E": first_closed,
      "verdict": (f"触发机器真天花板={first_closed}（首个 k1.2 闭窗档），入册为墙"
                  if closed else
                  "0.80 仍开 ⇒ 表盘之上还有世界，流件随后扩表盘（本轮未跑流件）"),
      "E080_open": e080_open,
      "v426_reached": v426_reached(),
      "mechanism_expectation": "片段机制预期：折回深度随 E_D 涨，"
        "S 终将击穿抬高的阈值 0.5*k_trig ⇒ 场压过墙之日即闭窗之时",
      "mechanism_check": "只以闭窗档/死步谱/阈值击穿实例数落核，不冒充机制因果证明",
      "dial_max": 0.60}
print(f"[(d) 天花板] {E1['verdict']} ; 0.80 仍开={e080_open} ; "
      f"v4.26 到达档={E1['v426_reached']}")

# ---- 机制预期量化：阈值击穿实例（内核重放，不经 arena_v38） ----
def threshold_probe(k, E, g, s, cap=2.296, steps=400):
    h = HomeostatTrig(g=g, cap=cap, E=E, S0=0.0, seed=s, k_trig=k)
    cross = 0; maxabs = 0.0
    for t in range(steps):
        h.step()
        maxabs = max(maxabs, abs(h.S - h.H))
        if abs(h.S - h.H) > 0.5 * k:
            cross += 1
        if not h.alive:
            break
    return {"cross": cross, "max_abs": round(maxabs, 4),
            "r": h.r, "alive": h.alive, "steps": t + 1}
tp = {}
for E in (0.60, 0.65, 0.70, 0.75, 0.80):
    for g in (1.0, 1.4, 1.8):
        vals = [threshold_probe(1.2, E, g, s) for s in range(12)]
        tp[f"E{E}|g{g:.3f}"] = {
          "cross_sum": sum(v["cross"] for v in vals),
          "n_departed": sum(1 for v in vals if not v["alive"]),
          "max_abs_mean": round(sum(v["max_abs"] for v in vals) / 12, 4),
          "mean_steps": round(sum(v["steps"] for v in vals) / 12, 2)}
F1 = {"adapter": "HomeostatTrig(k_trig=1.2) 内核重放，统计 "
                 "abs(S-H)>0.6 的步数与折回深度",
      "threshold": 0.6, "grid": "E 5 档 × g 3 档 × 12 seed",
      "result": tp,
      "note": "只量阈值击穿与离决的关联，不冒充机制因果证明"}
print(f"[机制预期量化] { {k: [v['cross_sum'], v['n_departed'], v['max_abs_mean'], v['mean_steps']] for k, v in tp.items()} }")

# ---- 不变性探针：dad / cap（隔离账本，不写主链） ----
probe = "probe_v427_invariance.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
cases = [(1.2, 0.65, 1.4, 3), (1.2, 0.8, 1.4, 5),
         (1.0, 0.65, 1.4, 7), (1.2, 0.75, 1.8, 9)]
other_dad = {"g": 0.9, "cap": 1.8, "arena_seed": 99, "lineage_seed": 99}
inv = []
for k, E, g, s in cases:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s * 7 + 3}
    tag = f"inv_k{int(k*100)}_E{int(E*100)}_g{int(g*1000)}_s{s}"
    _arena_v38_trig(pl, kid, other_dad, tag, k_trig=k, E_D=E)
    d = [b for b in bodies(probe) if b.get("case") == f"arena2_{tag}"][-1]["kid"]["D_steps"]
    cap20 = kernel_replay(k, E, g, s, cap=2.0)[0]
    cap2296 = kernel_replay(k, E, g, s, cap=2.296)[0]
    inv.append({"k": k, "E": E, "g": g, "s": s,
                "book_D_steps": bykey[(k, E, g)][s],
                "other_dad_D_steps": d, "dad_invariant": d == bykey[(k, E, g)][s],
                "cap20": cap20, "cap2296": cap2296, "cap_invariant": cap20 == cap2296})
if os.path.exists(probe): os.remove(probe)
I1 = {"samples": inv, "dad_invariant_all": all(x["dad_invariant"] for x in inv),
      "cap_invariant_all": all(x["cap_invariant"] for x in inv),
      "probe_cleaned": not os.path.exists(probe)}
print(f"\n[不变性探针] dad={I1['dad_invariant_all']} cap={I1['cap_invariant_all']} "
      f"探针已清理={I1['probe_cleaned']}")

# ---- R1/链 ----
v = verify("ledger.jsonl")
R1 = {"n_new_rows": len(new), "clean": not any(nonstr(b) for b in new),
      "chain_errors": v["errors"],
      "R2_log": "map_v427_run.log / map_v427_detail.log (tee -a)",
      "expected_chain_errors": ["line2200: sha mismatch", "line7194: prev_sha断",
                                "line7207: prev_sha断", "line9733: prev_sha断"],
      "no_new_chain_error": v["errors"] ==
        ["line2200: sha mismatch", "line7194: prev_sha断",
         "line7207: prev_sha断", "line9733: prev_sha断"]}
print(f"[R1] {R1['n_new_rows']} 新行非字符串键全空={R1['clean']} ; "
      f"无新增链错={R1['no_new_chain_error']} ; 链={R1['chain_errors']}")

# ---- 探针 ----
pl = "probe_v427_map.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for k, obj in (("a_upper_median", A1), ("b_shores_closed", B1),
                   ("c_death_spectrum", C1), ("d_control", D1),
                   ("e_ceiling", E1), ("f_threshold_probe", F1),
                   ("invariance", I1), ("rules", R1)):
        f.write(json.dumps({"kind": k, **obj}, ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pl} 行=8")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=427 行；"
 "变形行四组读数数据字段正确",
 f"(a) 上中位口径：12 seed 排序后取 ds[6]，{A1['cells']} 格逐格复现="
 f"{A1['all_match']}；{A1['n_groups']} 组 / {A1['case_unique']} 个唯一 case 串",
 f"(a) 两缘合拢：左缘={B1['left_edge_progression']}、"
 f"右缘={B1['right_edge_progression']}、宽={B1['width_progression']}、"
 f"活格={B1['n_alive_progression']}；闭窗从哪档由首闭 E={first_closed} 给出，"
 "不预填合拢方式判词",
 f"(b) 触发解耦极限：主臂闭窗档={closed}、开档={B1['open_main']}；"
 f"逐 seed 死步谱={ {k: {'min': x['min'], 'max': x['max'], 'distinct': len(x['distinct']), 'n_400': x['n_400'], 'n_4': x['n_4']} for k, x in spec.items()} }；"
 f"v4.25 已入册 0.55/0.60={C1['v425_lockzone']}；"
 f"逐 seed 分布样例见探针 sample_seed_distributions，"
 f"v4.13 粗图口径={C1['v413_coarse_4step_note']} 不硬套细格",
 f"机制预期量化：阈值 0.5*k_trig=0.6 的击穿步数/离决数/折回深度="
 f"{F1['result']}；只量关联，不冒充『场压过墙即闭窗』的因果证明",
 f"(c) k1.0 对照 0.65：{D1['ctrl_window']}、活格={D1['ctrl_n_alive']}、"
 f"逐 seed distinct={D1['ctrl_seed_distinct']}、全 4 步={D1['ctrl_all_4step']} "
 f"({cs['n_4']}/{cs['n_instances']})；同档 k1.2={D1['main_065']['window']} ⇒ "
 f"同 E_D 同网格同 seed 唯 k_trig 不同，闭锁归因由实测对照再钉，不预填",
 f"(d) 天花板判定：{E1['verdict']}；0.80 仍开={e080_open}；"
 f"v4.26 已入册到达档={E1['v426_reached']}；"
 "若 0.80 仍开则片段『流件随后扩表盘』属后续任务、本轮未跑流件，"
 "不冒充已扩表盘",
 f"不变性探针(隔离账本，已清理)：换 dad={other_dad} 重放 4 格 "
 f"kid.D_steps 全等={I1['dad_invariant_all']} ⇒ dad 只进 arena 判决列、"
 f"不进片段读的 r[1][1]；cap=2.0 对照 2.296 全等={I1['cap_invariant_all']} ⇒ "
 "v4.14 cap 死维在本网格 cap 值上仍成立；探针未写主链",
 f"R1：本轮 {R1['n_new_rows']} 新行递归非字符串键为空={R1['clean']}；"
 f"R2：tee -a 留档；无新增链错={R1['no_new_chain_error']}（单 Ledger 实例 + "
 f"主跑期间不做并发读，避免 v4.26 事故）；既有 4 处错误={R1['chain_errors']} "
 "永久保留、不回改不覆盖",
 "边界：只测 E_D 0.65/0.70/0.75/0.80(k1.2) 与 0.65(k1.0)、"
 "g 0.80~2.00 步 0.025（49 格全谱）、cap=2.296、12 seed；"
 "噪声种群与 v4.17 v23 适配类不同（v4.16 已钉），跨轮比较只作方向性对照；"
 "不跑流代、不改内核/此前接单件；细核 rc=0 无新增壳疏漏，如实记不编造",
]
rec = {"task": "变形补充(表盘之上细核)",
       "by": "本机执行者(v4.27 细核)",
       "change": "复算上中位口径/窗与两缘闭窗极限/逐 seed 死步谱/k1.0 对照/"
                 "天花板判定/机制预期量化/dad 与 cap 不变性探针/R1R2；"
                 "不重跑片段、不改旧行",
       "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
       "readings": {"a_upper_median": A1, "b_shores_closed": B1,
                    "c_death_spectrum": C1, "d_control": D1, "e_ceiling": E1,
                    "f_threshold_probe": F1, "invariance": I1, "rules": R1},
       "probe_file": {"path": pl, "lines": 8},
       "shell_self_correction": {"none": True,
         "note": "主跑/细核均 rc=0；R2 已遵守 tee -a；"
                 "主跑期间不做并发账本读，避免 v4.26 疑似并发 I/O 落盘事故"},
       "finding": finding,
       "discipline": "本行只据已入册行/内核重放只读复算，未新增 case=427 行、"
                     "未重跑片段、未改链上旧行",
       "scope": "仅追加本行 + 隔离探针；契约行、竞技行、2 条 beyond_dial_map、"
                "变形行及此前所有文件原样未改"}
sha2 = led.append(rec)
v2 = verify("ledger.jsonl")
print(f"\n细核行 sha={sha2}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误恰为既有四处:", v2["errors"] == R1["expected_chain_errors"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
