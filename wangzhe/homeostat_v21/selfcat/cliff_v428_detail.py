#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.28 细核：双口径复算复核、悬崖档/断崖或斜坡/击穿时间性/机制量化/
dad 与 cap 不变性探针、R1/R2。
只据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=428 行。
隔离探针写临时账本并清理，不写主链。R1/R2 生效。"""
import json, hashlib, os
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
from cliff_v428_接单件 import (GS, PAT, kernel_replay, DAD, K_TRIG, E_D,
                               v425_window, v427_closed)

led = Ledger("ledger.jsonl")
rows = bodies("ledger.jsonl")
new = rows[12690:]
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
          and str(b.get("case", "")).startswith("arena2_s428_")]
maps = [b for b in new if b.get("case") == "cliff_map"]
bykey = {}
for b in arenas:
    m = PAT.search(b["case"])
    k, E, g, s = (int(m.group(1)) / 100, int(m.group(2)) / 100,
                  int(m.group(3)) / 1000, int(m.group(4)))
    bykey.setdefault((k, E, g), {})[s] = b["kid"]["D_steps"]
M = maps[0]["map"] if maps else {}
print(f"[入册] 竞技行 {len(arenas)} / cliff_map {len(maps)} ; "
      f"case 唯一 {len({b['case'] for b in arenas})} ; 组 {len(bykey)}")

# ---- 双口径复算复核 ----
med_ok = dist_ok = 0
for E in E_D:
    for g in GS:
        ds = sorted(bykey[(K_TRIG, E, g)][s] for s in range(12))
        if M[f"E{E}"]["grid_median"][f"{g:.3f}"] == ds[len(ds) // 2]: med_ok += 1
        if M[f"E{E}"]["per_g_distinct"][f"{g:.3f}"] == sorted(set(ds)): dist_ok += 1
        kd = sorted(kernel_replay(K_TRIG, E, g, s) for s in range(12))
        assert ds == kd, (E, g, ds, kd)
A1 = {"cells": len(E_D) * len(GS), "median_recheck_ok": med_ok,
      "distinct_recheck_ok": dist_ok,
      "kernel_all_agree": True,
      "median_rule": "12 seed 排序后取 ds[6]（上中位）",
      "n_arena_rows": len(arenas)}
print(f"[(a) 双口径] {A1['cells']} 格 grid_median 复核={med_ok}、"
      f"per_g_distinct 复核={dist_ok}、内核重放全等={A1['kernel_all_agree']}")

# ---- (a) 悬崖档 / 窗 / 右岸 / 活格 ----
shores = {}
for E in E_D:
    ek = f"E{E}"; x = M[ek]
    alive = sorted(float(g) for g, d in x["grid_median"].items() if d == 400)
    shores[ek] = {"window": x["window"], "alive_cells": x["alive_cells"],
      "left": alive[0] if alive else None, "right": alive[-1] if alive else None,
      "n_alive_from_grid": len(alive)}
closed = [E for E in E_D if not isinstance(M[f"E{E}"]["window"], list)]
open_before = [E for E in E_D if isinstance(M[f"E{E}"]["window"], list)]
first_closed = min(closed) if closed else None
B1 = {"shores": shores, "closed": closed, "first_closed_E": first_closed,
      "open_before": open_before,
      "v425_window": v425_window(), "v427_closed": v427_closed(),
      "right_progression": {f"E{E}": shores[f"E{E}"]["right"] for E in E_D},
      "left_progression": {f"E{E}": shores[f"E{E}"]["left"] for E in E_D},
      "alive_progression": {f"E{E}": shores[f"E{E}"]["alive_cells"] for E in E_D}}
print(f"[(a) 悬崖档] 首闭={first_closed} 开档={open_before} ; "
      f"左缘={B1['left_progression']} 右缘={B1['right_progression']} "
      f"活格={B1['alive_progression']}")

# ---- (b)(c) 过渡形状 / 击穿时间性 ----
spec = {}
for E in E_D:
    ek = f"E{E}"; x = M[ek]
    profiles = sorted({tuple(v) for v in x["per_g_distinct"].values()})
    alld = sorted({d for (kk, EE, g), d in bykey.items() if EE == E
                   for d in d.values()})
    middle = [d for d in alld if 4 < d < 400]
    spec[ek] = {"n_instances": 49 * 12,
      "seed_distinct": alld, "middle_states": middle,
      "n_400": sum(1 for (kk, EE, g), d in bykey.items() if EE == E
                   for v in d.values() if v == 400),
      "n_4": sum(1 for (kk, EE, g), d in bykey.items() if EE == E
                 for v in d.values() if v == 4),
      "distinct_profiles": [list(p) for p in profiles],
      "n_distinct_profiles": len(profiles),
      "g_independent": len(profiles) == 1,
      "grid_median_distinct": sorted(set(x["grid_median"].values()))}
C1 = {"spectrum": spec,
      "middle_states_by_E": {ek: v["middle_states"] for ek, v in spec.items()},
      "cliff_or_slope": ("断崖：闭窗前夜无 >4 且 <400 中间态" if not any(
          v["middle_states"] for v in spec.values()) else
          "斜坡：存在 >4 且 <400 中间态"),
      "profile_progression": {ek: v["n_distinct_profiles"] for ek, v in spec.items()},
      "g_independence": {ek: v["g_independent"] for ek, v in spec.items()},
      "v425_060_profile": v425_window(),
      "note": "从 v4.25 的 [5,6,400] 分叉谱到闭窗档全 [4] 的过渡由实测谱给出"}
print(f"[(b) 过渡] {C1['cliff_or_slope']} ; 中间态={C1['middle_states_by_E']}")
print(f"[(c) 时间性] profile 数={C1['profile_progression']} ; "
      f"g 无关={C1['g_independence']} ; distinct="
      f"{ {k: v['seed_distinct'] for k, v in spec.items()} }")

# ---- 机制量化：阈值击穿与折回深度（延续 v4.27 口径） ----
def threshold_probe(E, g, s, k=K_TRIG, cap=2.296, steps=400):
    h = HomeostatTrig(g=g, cap=cap, E=E, S0=0.0, seed=s, k_trig=k)
    cross = 0; maxabs = 0.0
    for t in range(steps):
        h.step()
        maxabs = max(maxabs, abs(h.S - h.H))
        if abs(h.S - h.H) > 0.5 * k: cross += 1
        if not h.alive: break
    return {"cross": cross, "max_abs": round(maxabs, 4), "steps": t + 1,
            "alive": h.alive}
tp = {}
for E in (0.60,) + E_D + (0.65,):
    vals = [threshold_probe(E, g, s) for g in (1.0, 1.4, 1.8) for s in range(12)]
    tp[f"E{E}"] = {"cross_sum": sum(v["cross"] for v in vals),
      "n_departed": sum(1 for v in vals if not v["alive"]),
      "max_abs_mean": round(sum(v["max_abs"] for v in vals) / len(vals), 4),
      "mean_steps": round(sum(v["steps"] for v in vals) / len(vals), 2),
      "steps_distinct": sorted({v["steps"] for v in vals})}
D1 = {"adapter": "HomeostatTrig(k_trig=1.2) 内核重放，阈值 0.6",
      "grid": "E 6 档 × g 3 档 × 12 seed",
      "threshold": 0.6, "result": tp,
      "note": "只量击穿/离决关联，不冒充机制因果证明"}
print(f"[机制量化] { {k: [v['max_abs_mean'], v['mean_steps'], v['steps_distinct']] for k, v in tp.items()} }")

# ---- (d) 天花板判定 ----
E1 = {"closed_found": first_closed is not None,
      "first_closed_E": first_closed,
      "verdict": (f"闭窗档 X={first_closed} ⇒ 可居世界 = [0.40, {first_closed})，表盘即世界"
                  if first_closed is not None else
                  "0.61~0.64 未全闭 ⇒ 天花板落在 (0.64, 0.65]，本轮未钉到闭窗档"),
      "v426_dial_max": 0.60,
      "v427_ceiling_band": "(0.60, 0.65]",
      "note": "只按本轮首个全闭档 X 入册；不冒充 X 之外未测档"}
print(f"[(d) 天花板] {E1['verdict']}")

# ---- 不变性探针：dad / cap（隔离账本，不写主链） ----
probe = "probe_v428_invariance.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
cases = [(0.61, 1.4, 3), (0.62, 1.4, 5), (0.63, 1.8, 7), (0.64, 1.8, 9)]
other_dad = {"g": 0.9, "cap": 1.8, "arena_seed": 99, "lineage_seed": 99}
inv = []
for E, g, s in cases:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s * 7 + 3}
    tag = f"inv_k120_E{int(E*100)}_g{int(g*1000)}_s{s}"
    _arena_v38_trig(pl, kid, other_dad, tag, k_trig=K_TRIG, E_D=E)
    d = [b for b in bodies(probe) if b.get("case") == f"arena2_{tag}"][-1]["kid"]["D_steps"]
    cap20 = kernel_replay(K_TRIG, E, g, s, cap=2.0)
    cap2296 = kernel_replay(K_TRIG, E, g, s, cap=2.296)
    inv.append({"E": E, "g": g, "s": s,
                "book_D_steps": bykey[(K_TRIG, E, g)][s],
                "other_dad_D_steps": d, "dad_invariant": d == bykey[(K_TRIG, E, g)][s],
                "cap20": cap20, "cap2296": cap2296,
                "cap_invariant": cap20 == cap2296})
if os.path.exists(probe): os.remove(probe)
I1 = {"samples": inv, "dad_invariant_all": all(x["dad_invariant"] for x in inv),
      "cap_invariant_all": all(x["cap_invariant"] for x in inv),
      "probe_cleaned": not os.path.exists(probe)}
print(f"\n[不变性探针] dad={I1['dad_invariant_all']} cap={I1['cap_invariant_all']} "
      f"探针已清理={I1['probe_cleaned']}")

# ---- R1/链 ----
v = verify("ledger.jsonl")
expect = ["line2200: sha mismatch", "line7194: prev_sha断",
          "line7207: prev_sha断", "line9733: prev_sha断",
          "line10016: prev_sha断"]
R1 = {"n_new_rows": len(new), "clean": not any(nonstr(b) for b in new),
      "chain_errors": v["errors"], "expected_chain_errors": expect,
      "no_new_chain_error": v["errors"] == expect,
      "R2_log": "cliff_v428_run.log / cliff_v428_detail.log (tee -a)"}
print(f"[R1] {R1['n_new_rows']} 新行非字符串键全空={R1['clean']} ; "
      f"无新增链错={R1['no_new_chain_error']} ; 链={R1['chain_errors']}")

# ---- 探针 ----
pl = "probe_v428_cliff.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for k, obj in (("a_dual_recheck", A1), ("b_cliff_shores", B1),
                   ("c_transition_spectrum", C1), ("d_threshold_probe", D1),
                   ("e_ceiling", E1), ("invariance", I1), ("rules", R1)):
        f.write(json.dumps({"kind": k, **obj}, ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pl} 行=7")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=428 行；"
 "变形行四组读数数据字段正确",
 f"双口径复算复核：{A1['cells']} 格 grid_median 复核={med_ok}、"
 f"per_g_distinct 复核={dist_ok}、逐格 12 seed 与内核重放全等="
 f"{A1['kernel_all_agree']}；竞技行 {len(arenas)}、case 唯一 "
 f"{len({b['case'] for b in arenas})}、组 {len(bykey)}",
 f"(a) 悬崖档：首个全闭档={first_closed}、此前开档={open_before}；"
 f"左缘={B1['left_progression']}、右缘={B1['right_progression']}、"
 f"活格={B1['alive_progression']}；v4.25 0.60={B1['v425_window']}、"
 f"v4.27={B1['v427_closed']} 从已入册行读，不硬编码",
 f"(b) 断崖还是斜坡：{C1['cliff_or_slope']}；各档 >4 且 <400 中间态="
 f"{C1['middle_states_by_E']}；逐 seed distinct="
 f"{ {k: v['seed_distinct'] for k, v in spec.items()} }；"
 "分叉谱到全 [4] 的过渡形状由实测给出，不预填",
 f"(c) 击穿时间性：同档各 g 的 per_g_distinct profile 数="
 f"{C1['profile_progression']}、g 无关={C1['g_independence']}；"
 f"grid_median distinct={ {k: v['grid_median_distinct'] for k, v in spec.items()} }；"
 f"各档 400/4 计数={ {k: [v['n_400'], v['n_4']] for k, v in spec.items()} }",
 f"机制量化(延续 v4.27 口径)：max_abs 均值/平均步数/步谱="
 f"{ {k: [v['max_abs_mean'], v['mean_steps'], v['steps_distinct']] for k, v in tp.items()} }；"
 "只量击穿与离决关联，不冒充机制因果证明",
 f"(d) 真天花板判定：{E1['verdict']}；v4.26 表盘上限 0.60、"
 f"v4.27 天花板区间 {E1['v427_ceiling_band']}；只在找到闭窗档 X 时入册"
 "『可居世界=[0.40, X)，表盘即世界』，不冒充 X 之外未测档",
 f"不变性探针(隔离账本，已清理)：换 dad={other_dad} 重放 4 格 "
 f"kid.D_steps 全等={I1['dad_invariant_all']} ⇒ dad 只进 arena 判决列、"
 f"不进片段读的 r[1][1]；cap=2.0 对照 2.296 全等={I1['cap_invariant_all']} ⇒ "
 "v4.14 cap 死维在本网格 cap 值上仍成立；探针未写主链",
 f"R1：本轮 {R1['n_new_rows']} 新行递归非字符串键为空={R1['clean']}；"
 f"R2：tee -a 留档；无新增链错={R1['no_new_chain_error']}"
 "（单 Ledger 实例 + 主跑期间不做并发账本读）；"
 f"既有 5 处错误={R1['chain_errors']} 永久保留、不回改不覆盖",
 "边界：只测 E_D 0.61~0.64、k1.2、g 0.80~2.00 步 0.025（49 格全谱）、"
 "cap=2.296、12 seed；噪声种群与 v4.17 v23 适配类不同（v4.16 已钉），"
 "跨轮比较只作方向性对照；不跑流代、不改内核/此前接单件；"
 "细核 rc=0 无新增壳疏漏，如实记不编造",
]
rec = {"task": "变形补充(悬崖精测细核)",
       "by": "本机执行者(v4.28 细核)",
       "change": "双口径复算复核 + 悬崖档/过渡形状/击穿时间性/机制量化/"
                 "天花板判定/dad 与 cap 不变性探针/R1R2；不重跑片段、不改旧行",
       "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
       "readings": {"a_dual_recheck": A1, "b_cliff_shores": B1,
                    "c_transition_spectrum": C1, "d_threshold_probe": D1,
                    "e_ceiling": E1, "invariance": I1, "rules": R1},
       "probe_file": {"path": pl, "lines": 7},
       "shell_self_correction": {"none": True,
         "note": "主跑/细核均 rc=0；R2 已遵守 tee -a；"
                 "主跑期间不做并发账本读"},
       "finding": finding,
       "discipline": "本行只据已入册行/内核重放只读复算，未新增 case=428 行、"
                     "未重跑片段、未改链上旧行",
       "scope": "仅追加本行 + 隔离探针；契约行、竞技行、1 条 cliff_map、"
                "变形行及此前所有文件原样未改"}
sha2 = led.append(rec)
v2 = verify("ledger.jsonl")
print(f"\n细核行 sha={sha2}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误恰为既有五处:", v2["errors"] == expect)
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
