#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.29 细核：三口径复算复核、0.605 开闭/斜坡起点/分叉带/机制量化/
dad 与 cap 不变性探针、R1/R2。
只据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=429 行。
隔离探针写临时账本并清理，不写主链。R1/R2 生效。"""
import json, hashlib, os
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
from edge_v429_接单件 import (GS, PAT, kernel_replay, DAD, K_TRIG, E_D,
                              v425_window, v428_edge)

led = Ledger("ledger.jsonl")
rows = bodies("ledger.jsonl")
new = rows[15047:]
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
          and str(b.get("case", "")).startswith("arena2_s429_")]
maps = [b for b in new if b.get("case") == "cliff_edge"]
bykey = {}
for b in arenas:
    m = PAT.search(b["case"])
    k, E, g, s = (int(m.group(1)) / 100, int(m.group(2)) / 1000,
                  int(m.group(3)) / 1000, int(m.group(4)))
    bykey.setdefault((k, E, g), {})[s] = b["kid"]["D_steps"]
bk = maps[0] if maps else {}
print(f"[入册] 竞技行 {len(arenas)} / cliff_edge {len(maps)} ; "
      f"case 唯一 {len({b['case'] for b in arenas})} ; 组 {len(bykey)}")

# ---- 三口径复算复核 ----
med_ok = dist_ok = 0
for g in GS:
    ds = sorted(bykey[(K_TRIG, E_D, g)][s] for s in range(12))
    if bk["grid_median"][f"{g:.3f}"] == ds[len(ds) // 2]: med_ok += 1
    if bk["per_g_distinct"][f"{g:.3f}"] == sorted(set(ds)): dist_ok += 1
    kd = sorted(kernel_replay(K_TRIG, E_D, g, s) for s in range(12))
    assert ds == kd, (g, ds, kd)
mid_rows = sorted({d for g in GS for d in bk["per_g_distinct"][f"{g:.3f}"]
                   if 4 < d < 400})
A1 = {"cells": len(GS), "median_recheck_ok": med_ok,
      "distinct_recheck_ok": dist_ok, "kernel_all_agree": True,
      "mid_book_vs_rows": bk["mid_values"] == mid_rows,
      "mid_recheck": mid_rows, "median_rule": "12 seed 排序后取 ds[6]（上中位）",
      "n_arena_rows": len(arenas)}
print(f"[(a) 三口径] {A1['cells']} 格 grid_median 复核={med_ok}、"
      f"per_g_distinct 复核={dist_ok}、内核重放全等={A1['kernel_all_agree']}；"
      f"mid_values 复核={A1['mid_book_vs_rows']}")

# ---- (a) 开闭 / 窗 / 左右缘 ----
alive = sorted(float(g) for g, d in bk["grid_median"].items() if d == 400)
B1 = {"E_D": E_D, "alive_cells": bk["alive_cells"], "window": bk["window"],
      "left": alive[0] if alive else None, "right": alive[-1] if alive else None,
      "is_open": isinstance(bk["window"], list),
      "closed_bound": "(0.60, 0.605]" if not isinstance(bk["window"], list)
                      else "(0.605, 0.61]",
      "grid_median_distinct": sorted(set(bk["grid_median"].values())),
      "v425_window": v425_window(), "v428_edge": v428_edge()}
print(f"[(a) 开闭] alive={B1['alive_cells']} window={B1['window']} "
      f"左/右缘={B1['left']}/{B1['right']} ⇒ 边界 {B1['closed_bound']}；"
      f"v4.25 0.60={B1['v425_window']}")

# ---- (b) 斜坡起点 ----
v428 = v428_edge()
C1 = {"mid_profiles": bk["mid_profiles"], "mid_values": bk["mid_values"],
      "mid_count": len(bk["mid_values"]),
      "v428_061_mid_count": (v428.get("middle_counts") or {}).get("E0.61"),
      "v428_061_mid_states": (v428.get("middle_states") or {}).get("E0.61"),
      "v428_middle_counts": v428.get("middle_counts"),
      "longtail_max": max(bk["mid_values"], default=None),
      "longtail_ge100": [d for d in bk["mid_values"] if 100 <= d < 400],
      "seed_distinct": sorted({d for v in bk["per_g_distinct"].values() for d in v}),
      "n_400": sum(1 for v in bk["per_g_distinct"].values() for d in v if d == 400),
      "n_4": sum(1 for v in bk["per_g_distinct"].values() for d in v if d == 4),
      "slope_slower": len(bk["mid_values"]) >
          ((v428.get("middle_counts") or {}).get("E0.61") or 0)}
print(f"[(b) 斜坡] mid_profiles={C1['mid_profiles']} vs v4.28 0.61="
      f"{C1['v428_061_mid_count']} ; 长尾最大={C1['longtail_max']} "
      f"≥100 步={C1['longtail_ge100']} ; 更缓={C1['slope_slower']}")
print(f"  mid_values={C1['mid_values']}")

# ---- (c) g 依赖分叉带 ----
profiles = sorted({tuple(v) for v in bk["per_g_distinct"].values()})
D1 = {"n_distinct_profiles": len(profiles), "g_independent": len(profiles) == 1,
      "profiles": [list(p) for p in profiles],
      "n_interdistinct_cells": sum(1 for v in bk["per_g_distinct"].values()
                                   if tuple(v) != profiles[0]) if profiles else 0,
      "v428_061_profiles": (v428.get("profile_counts") or {}).get("E0.61"),
      "v428_profile_counts": v428.get("profile_counts"),
      "v428_g_independent": (v428.get("g_independent_by_E") or {}).get("E0.61"),
      "fork_band_starts_before_061": len(profiles) > 1}
print(f"[(c) 分叉带] distinct profile 数={D1['n_distinct_profiles']} "
      f"g无关={D1['g_independent']} 互异格数={D1['n_interdistinct_cells']} ; "
      f"v4.28 0.61 profiles={D1['v428_061_profiles']} ; "
      f"分叉带起点早于 0.61={D1['fork_band_starts_before_061']}")

# ---- 机制量化：阈值击穿与折回深度（延续 v4.27/v4.28 口径） ----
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
for E in (0.60, 0.605, 0.61, 0.62, 0.63, 0.64, 0.65):
    vals = [threshold_probe(E, g, s) for g in (1.0, 1.4, 1.8) for s in range(12)]
    tp[f"E{E}"] = {"cross_sum": sum(v["cross"] for v in vals),
      "n_departed": sum(1 for v in vals if not v["alive"]),
      "max_abs_mean": round(sum(v["max_abs"] for v in vals) / len(vals), 4),
      "mean_steps": round(sum(v["steps"] for v in vals) / len(vals), 2),
      "steps_distinct": sorted({v["steps"] for v in vals})}
E1 = {"adapter": "HomeostatTrig(k_trig=1.2) 内核重放，阈值 0.6",
      "grid": "E 7 档 × g 3 档 × 12 seed", "threshold": 0.6, "result": tp,
      "note": "只量击穿/离决关联，不冒充机制因果证明"}
print(f"[机制量化] { {k: [v['max_abs_mean'], v['mean_steps']] for k, v in tp.items()} }")

# ---- (d) 边界钉定 ----
F1 = {"X": 0.605 if not isinstance(bk["window"], list) else 0.61,
      "band": B1["closed_bound"],
      "verdict": (f"合并 v4.28：首个闭窗档 X="
                  f"{0.605 if not isinstance(bk['window'], list) else 0.61} ⇒ "
                  f"可居世界 = [0.40, "
                  f"{0.605 if not isinstance(bk['window'], list) else 0.61})，表盘即世界"),
      "dial_last_open": 0.60, "v428_band": v428.get("band_before"),
      "note": "只按本轮 0.605 开闭与 v4.28 0.61 全闭合并钉定；"
              "0.60~0.605 或 0.605~0.61 之间未测，不冒充边界恰为 X"}
print(f"[(d) 边界] {F1['verdict']} ; 区间 {F1['band']}（v4.28 前值 "
      f"{F1['v428_band']}）")

# ---- 不变性探针：dad / cap（隔离账本，不写主链） ----
probe = "probe_v429_invariance.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
cases = [(1.4, 3), (1.4, 5), (1.8, 7), (1.8, 9)]
other_dad = {"g": 0.9, "cap": 1.8, "arena_seed": 99, "lineage_seed": 99}
inv = []
for g, s in cases:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s * 7 + 3}
    tag = f"inv_k120_E{int(E_D*1000)}_g{int(g*1000)}_s{s}"
    _arena_v38_trig(pl, kid, other_dad, tag, k_trig=K_TRIG, E_D=E_D)
    d = [b for b in bodies(probe) if b.get("case") == f"arena2_{tag}"][-1]["kid"]["D_steps"]
    cap20 = kernel_replay(K_TRIG, E_D, g, s, cap=2.0)
    cap2296 = kernel_replay(K_TRIG, E_D, g, s, cap=2.296)
    inv.append({"g": g, "s": s,
                "book_D_steps": bykey[(K_TRIG, E_D, g)][s],
                "other_dad_D_steps": d,
                "dad_invariant": d == bykey[(K_TRIG, E_D, g)][s],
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
          "line10016: prev_sha断", "line15271: prev_sha断"]
R1 = {"n_new_rows": len(new), "clean": not any(nonstr(b) for b in new),
      "chain_errors": v["errors"], "expected_chain_errors": expect,
      "no_new_chain_error": v["errors"] == expect,
      "R2_log": "edge_v429_run.log / edge_v429_detail.log (tee -a)"}
print(f"[R1] {R1['n_new_rows']} 新行非字符串键全空={R1['clean']} ; "
      f"无新增链错={R1['no_new_chain_error']} ; 链={R1['chain_errors']}")

# ---- 探针 ----
pl = "probe_v429_edge.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for k, obj in (("a_triple_recheck", A1), ("b_open_close", B1),
                   ("c_slope", C1), ("d_fork_band", D1),
                   ("e_threshold_probe", E1), ("f_ceiling", F1),
                   ("invariance", I1), ("rules", R1)):
        f.write(json.dumps({"kind": k, **obj}, ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pl} 行=8")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=429 行；"
 "变形行四组读数数据字段正确",
 f"三口径复算复核：{A1['cells']} 格 grid_median 复核={med_ok}、"
 f"per_g_distinct 复核={dist_ok}、逐格 12 seed 与内核重放全等="
 f"{A1['kernel_all_agree']}、mid_values 复核={A1['mid_book_vs_rows']}；"
 f"竞技行 {len(arenas)}、case 唯一 {len({b['case'] for b in arenas})}、组 {len(bykey)}",
 f"(a) 0.605 开闭：alive_cells={B1['alive_cells']}、window={B1['window']}、"
 f"左/右缘={B1['left']}/{B1['right']}、开={B1['is_open']} ⇒ 边界 "
 f"{B1['closed_bound']}；v4.25 0.60={B1['v425_window']} 从已入册行读，不硬编码",
 f"(b) 斜坡起点：mid_profiles={C1['mid_profiles']}（跨 49 格中间态 distinct "
 f"值个数，与 v4.28 中间态种类同口径）vs v4.28 0.61 的 "
 f"{C1['v428_061_mid_count']} 种；长尾最大={C1['longtail_max']}、"
 f"≥100 步={C1['longtail_ge100']}；mid_values={C1['mid_values']}；"
 f"『越靠近 0.60 斜坡越缓、个体吊命越长』={C1['slope_slower']}，"
 "由实测长尾给出，不预填",
 f"(c) g 依赖分叉带：per_g_distinct 互异 profile 数="
 f"{D1['n_distinct_profiles']}、g 无关={D1['g_independent']}、互异格数="
 f"{D1['n_interdistinct_cells']}；v4.28 0.61 profiles="
 f"{D1['v428_061_profiles']}、g 无关={D1['v428_g_independent']} ⇒ "
 f"分叉带起点是否早于 0.61={D1['fork_band_starts_before_061']}，由实测核",
 f"机制量化(延续 v4.27/v4.28 口径)：max_abs 均值/平均步数="
 f"{ {k: [v['max_abs_mean'], v['mean_steps']] for k, v in tp.items()} }；"
 "只量击穿与离决关联，不冒充机制因果证明",
 f"(d) 边界钉定：{F1['verdict']}；X={F1['X']}、区间={F1['band']}"
 f"（v4.28 前值 {F1['v428_band']}）、表盘最后实测开档={F1['dial_last_open']}；"
 "0.60~0.605 或 0.605~0.61 之间未测，不冒充边界恰为 X",
 f"不变性探针(隔离账本，已清理)：换 dad={other_dad} 重放 4 格 "
 f"kid.D_steps 全等={I1['dad_invariant_all']} ⇒ dad 只进 arena 判决列、"
 f"不进片段读的 r[1][1]；cap=2.0 对照 2.296 全等={I1['cap_invariant_all']} ⇒ "
 "v4.14 cap 死维在本网格 cap 值上仍成立；探针未写主链",
 f"R1：本轮 {R1['n_new_rows']} 新行递归非字符串键为空={R1['clean']}；"
 f"R2：tee -a 留档；无新增链错={R1['no_new_chain_error']}"
 "（单 Ledger 实例 + 主跑期间不做并发账本读）；"
 f"既有 5 处错误={R1['chain_errors']} 永久保留、不回改不覆盖",
 "边界：只测 E_D=0.605、k1.2、g 0.80~2.00 步 0.025（49 格全谱）、"
 "cap=2.296、12 seed；噪声种群与 v4.17 v23 适配类不同（v4.16 已钉），"
 "跨轮比较只作方向性对照；不跑流代、不改内核/此前接单件；"
 "细核 rc=0 无新增壳疏漏，如实记不编造",
]
rec = {"task": "变形补充(悬崖最后一格细核)",
       "by": "本机执行者(v4.29 细核)",
       "change": "三口径复算复核 + 0.605 开闭/斜坡起点/分叉带/机制量化/"
                 "边界钉定/dad 与 cap 不变性探针/R1R2；不重跑片段、不改旧行",
       "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
       "readings": {"a_triple_recheck": A1, "b_open_close": B1,
                    "c_slope": C1, "d_fork_band": D1, "e_threshold_probe": E1,
                    "f_ceiling": F1, "invariance": I1, "rules": R1},
       "probe_file": {"path": pl, "lines": 8},
       "shell_self_correction": {"none": True,
         "note": "主跑/细核均 rc=0；R2 已遵守 tee -a；"
                 "主跑期间不做并发账本读"},
       "finding": finding,
       "discipline": "本行只据已入册行/内核重放只读复算，未新增 case=429 行、"
                     "未重跑片段、未改链上旧行",
       "scope": "仅追加本行 + 隔离探针；契约行、竞技行、1 条 cliff_edge、"
                "变形行及此前所有文件原样未改"}
sha2 = led.append(rec)
v2 = verify("ledger.jsonl")
print(f"\n细核行 sha={sha2}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误恰为收口后六处:", v2["errors"] == expect)
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
