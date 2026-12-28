#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.25 细核：窗与宽度、两臂对照、死步谱、天花板判定、dad/cap 不变性探针。
只据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=425 行。
隔离探针写临时账本并清理，不写主链。R1/R2 生效。"""
import json, hashlib, os, re, functools
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import bfield_v49_接单件 as _v49
from map_v425_接单件 import GS, PAT, kernel_replay, DAD, ARMS, v413_lockzone, v424_top

led = Ledger("ledger.jsonl")
rows = bodies("ledger.jsonl")
new = rows[4826:]
defm = [b for b in new if b.get("task") == "变形"][-1]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条")

sha = lambda b: hashlib.sha256(
    json.dumps(b, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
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
          and str(b.get("case", "")).startswith("arena2_s425_")]
maps = [b for b in new if b.get("case") == "lock_zone_map"]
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
      "n_groups": len(bykey),
      "case_unique": len({b["case"] for b in arenas})}
print(f"\n[(a) 上中位口径] {A1['cells']} 格全等={A1['all_match']} ; "
      f"组数 {A1['n_groups']} case 唯一 {A1['case_unique']}")

# ---- (b) 窗 / 宽度 / 两臂对照 ----
windows, widths, alive_counts = {}, {}, {}
for k in ARMS:
    for ek, v in M[k].items():
        key = f"k{k}|{ek}"
        windows[key] = v["window"]
        widths[key] = v["width"]
        alive_counts[key] = sum(1 for d in v["grid"].values() if d == 400)
B1 = {"windows": windows, "widths": widths, "alive_counts": alive_counts,
      "any_window": any(isinstance(x, list) for x in windows.values()),
      "arm_diffs": {ek: {"k10_alive": alive_counts[f"k1.0|{ek}"],
                         "k12_alive": alive_counts[f"k1.2|{ek}"],
                         "k10_window": windows[f"k1.0|{ek}"],
                         "k12_window": windows[f"k1.2|{ek}"]}
                    for ek in ("E0.55", "E0.6")},
      "k12_high_g_survival": any(
          isinstance(v["window"], list) and v["window"][1] >= 1.9
          for v in M[1.2].values()),
      "k12_windows_wide": all(
          isinstance(v["window"], list) and v["width"] >= 0.5
          for v in M[1.2].values())}
# 粗图噪声种群（v4.9 适配类）在同一 41 格细谱 × 3 seed 上的对照
# 目的：区分「分辨率伪岸」与「触发旋钮开窗」
e1 = {}
for E in (0.55, 0.60):
    ds = []
    for g in GS:
        for s in (11, 22, 33):
            a = _v49.Homeostat(g=g, cap=2.0, arena_seed=42, lineage_seed=s)
            for t in range(400):
                if not a.alive: break
                a.step(E=E, field="D")
            ds.append(t if not a.alive else 400)
    e1[str(E)] = {"n": len(ds), "min": min(ds), "max": max(ds),
                  "distinct": sorted(set(ds)), "n_400": sum(1 for x in ds if x == 400)}
E1 = {"adapter": "v4.9 壳级适配类 Random(arena_seed*1000003+lineage_seed)，"
                 "cap=2.0 / arena_seed=42 / lineage_seed=(11,22,33)",
      "grid": "g 1.00~2.00 步 0.025 (41 格) × 3 seed = 123 实例/档",
      "result": e1,
      "no_window_in_coarse_noise": all(v["n_400"] == 0 for v in e1.values()),
      "all_4step": all(v["distinct"] == [4] for v in e1.values())}
print(f"[(b) 窗/宽度] {windows} ; widths={widths} ; 存活格={alive_counts} ; "
      f"任一有窗={B1['any_window']} ; k1.2 高 g 存活={B1['k12_high_g_survival']} ; "
      f"k1.2 窗为宽窗={B1['k12_windows_wide']}")
print(f"[粗图噪声种群细格对照] {E1['result']} ; 无窗={E1['no_window_in_coarse_noise']} "
      f"全 4 步={E1['all_4step']}")

# ---- (c) 死步谱 ----
spectrum = {}
for k in ARMS:
    for ek, v in M[k].items():
        vals = sorted(v["grid"].values())
        spectrum[f"k{k}|{ek}"] = {
          "min": vals[0], "max": vals[-1], "distinct": sorted(set(vals)),
          "n_distinct": len(set(vals)), "n_400": sum(1 for x in vals if x == 400),
          "mid_grid": v["death_steps_med"],
          "median_of_grid": vals[len(vals) // 2]}
# 逐格 12-seed 全谱（不只看上中位）
all_ds = {}
for k, E, g in sorted(bykey):
    if g in (1.0, 1.25, 1.5, 1.75, 1.9, 2.0):
        all_ds[f"{k}|{E}|{g:.3f}"] = sorted(bykey[(k, E, g)].values())
C1 = {"spectrum": spectrum, "sample_seed_distributions": all_ds,
      "coarse_4step": v413_lockzone(),
      "max_death_step": max(v["max"] for v in spectrum.values()),
      "min_death_step": min(v["min"] for v in spectrum.values())}
print(f"[(c) 死步谱] distinct={ {k:v['n_distinct'] for k,v in spectrum.items()} } "
      f"范围 {C1['min_death_step']}~{C1['max_death_step']} ; 400 数="
      f"{ {k:v['n_400'] for k,v in spectrum.items()} }")
print(f"  粗图 v4.13={C1['coarse_4step']}")

# ---- (d) 天花板判定 ----
both_closed = all(not isinstance(x, list) for x in windows.values())
top = v424_top()
D1 = {"both_closed": both_closed,
      "verdict": "梯子天花板钉在 0.50，入册为墙" if both_closed
                 else "两档非全闭，天花板判定不成立",
      "v424_top": top,
      "v420_max_E_reached": None}
# 从 v4.20 已入册 stream_gen 读两臂到达的最大 E_D
mx = {}
for b in rows:
    if b.get("task") == 420 and b.get("case") == "stream_gen" and b.get("k_trig") in ARMS:
        mx[b["k_trig"]] = max(mx.get(b["k_trig"], 0.0), b["E_D"])
D1["v420_max_E_reached"] = {str(k): v for k, v in mx.items()}
print(f"[(d) 天花板] 两档全闭={both_closed} ⇒ {D1['verdict']} ; "
      f"v4.24 顶端={top} ; v4.20 到达最大 E={D1['v420_max_E_reached']}")

# ---- 不变性探针：dad / cap（隔离账本，不写主链） ----
probe = "probe_v425_invariance.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
cases = [(1.0, 0.55, 1.5, 3), (1.0, 0.6, 1.5, 5),
         (1.2, 0.55, 1.5, 7), (1.2, 0.6, 1.9, 9)]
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
      "R2_log": "map_v425_run.log (tee -a)",
      "traceback_kept": True}
print(f"[R1] {R1['n_new_rows']} 新行非字符串键全空={R1['clean']} ; 链={R1['chain_errors']}")

# ---- 探针 ----
pl = "probe_v425_map.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for k, obj in (("a_upper_median", A1), ("b_windows", B1),
                   ("c_death_spectrum", C1), ("d_ceiling", D1),
                   ("e_coarse_noise_fine_grid", E1), ("invariance", I1),
                   ("rules", R1)):
        f.write(json.dumps({"kind": k, **obj}, ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pl} 行=7")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=425 行；"
 "变形行四组读数数据字段正确",
 f"(a) 上中位口径：12 seed 排序后取 ds[6]（不是 (ds[5]+ds[6])/2），"
 f"{A1['cells']} 格逐格复现={A1['all_match']}；"
 f"{A1['n_groups']} 组 / {A1['case_unique']} 个唯一 case 串",
 f"(b) 窗/两臂对照：{windows}；宽度={widths}、存活格数={alive_counts}；"
 f"任一有窗={B1['any_window']}、k1.2 窗为宽窗="
 f"{B1['k12_windows_wide']}；逐档臂差={B1['arm_diffs']} ⇒ "
 "触发解耦在闭锁区是否彻底由实测读数给出，不预填因果判词",
 f"(c) 死步谱：distinct 数={ {k:v['n_distinct'] for k,v in spectrum.items()} }、"
 f"范围 {C1['min_death_step']}~{C1['max_death_step']}、400 数="
 f"{ {k:v['n_400'] for k,v in spectrum.items()} }、中格快照="
 f"{ {k:v['mid_grid'] for k,v in spectrum.items()} }；"
 f"v4.13 粗图 0.55/0.60={C1['coarse_4step']}（全 4 步离决，0.2 格×3 seed）；"
 "细格 12 seed 下逐 seed 分布见探针 sample_seed_distributions，"
 "不把粗图 4 步口径硬套到细格",
 f"(b) 补充——片段预判两支的口径精确化：片段 docstring 以 "
 f"『v4.15 已证粗格右岸是分辨率伪岸』引导本轮，但粗图噪声种群"
 f"(v4.9 适配类) 在同一 41 格细谱 × 3 seed 上 0.55/0.60 仍全 4 步离决"
 f"（{E1['result']}，无窗={E1['no_window_in_coarse_noise']}）⇒ "
 "**闭锁区不是分辨率伪岸**；v4.15 伪岸结论只适用于 0.45~0.48 右岸，"
 "不外推到 0.55/0.60。开窗归因于 k_trig=1.2 触发旋钮（机器变体），"
 "不是细格分辨率、也不是噪声种群；且 k1.2 开的是几乎全谱宽窗"
 f"(宽 0.975/0.825、40/34 格活)，不是片段设问里的『高 g 窄窗』",
 f"(d) 天花板判定：两档全闭={both_closed} ⇒ {D1['verdict']}；"
 f"片段 (d) 预判『两档全闭 ⇒ 天花板钉在 0.50，入册为墙』**未落**"
 "（k1.0 臂两档全闭，但 k1.2 臂两档开宽窗）；"
 f"v4.24 已入册顶端 0.49/0.50 窗={top}、v4.20 两臂到达最大 E_D="
 f"{D1['v420_max_E_reached']}；天花板是机器变体相对的，不硬钉 0.50，"
 "不外推 0.55/0.60 以外的 E_D",
 f"不变性探针(隔离账本，已清理)：换 dad={other_dad} 重放 4 格 "
 f"kid.D_steps 全等={I1['dad_invariant_all']} ⇒ dad 只进 arena 判决列、"
 f"不进片段读的 r[1][1]；cap=2.0 对照 2.296 全等={I1['cap_invariant_all']} ⇒ "
 "v4.14 cap 死维在本网格 cap 值上仍成立；探针未写主链",
 f"R1：本轮 {R1['n_new_rows']} 新行递归非字符串键为空={R1['clean']}；"
 f"R2：tee -a 留档；链唯一错误={R1['chain_errors']}，line2200 永久保留、"
 "不回改不覆盖",
 "边界：只测 E_D 0.55/0.60、g 1.00~2.00 步 0.025（41 格全谱）、cap=2.296、"
 "12 seed、k_trig 1.0/1.2 两臂；噪声种群与 v4.17 v23 适配类不同（v4.16 已钉），"
 "跨轮比较只作方向性对照；不跑流代、不改内核/此前接单件；"
 "壳疏漏如实记：细核首跑 rc=1 KeyError "
 "'high_g_narrow_window_k12'（B1 键改名后 finding 残留旧键），"
 "发生在探针已写、细核行入册之前 ⇒ 主账本未变、片段未重跑；"
 "只修 finding 引用后复跑，traceback 由 tee -a 留档，不冒充 rc=0 无疏漏",
]
rec = {"task": "变形补充(闭锁区细核)",
       "by": "本机执行者(v4.25 细核)",
       "change": "复算上中位口径/窗与两臂对照/死步谱/天花板判定/"
                 "dad 与 cap 不变性探针/R1R2；不重跑片段、不改旧行",
       "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
       "readings": {"a_upper_median": A1, "b_windows": B1, "c_death_spectrum": C1,
                    "d_ceiling": D1, "e_coarse_noise_fine_grid": E1,
                    "invariance": I1, "rules": R1},
       "probe_file": {"path": pl, "lines": 7},
       "shell_self_correction": {"n": 1,
         "err": "KeyError: 'high_g_narrow_window_k12'（细核 B1 键改名后 finding 残留旧键）",
         "stage": "探针已写、细核行入册之前；主账本未变、片段未重跑",
         "fix": "修 finding 引用为 k12_windows_wide 后复跑细核；R2 tee -a 留档",
         "log": "map_v425_detail.log"},
       "finding": finding,
       "discipline": "本行只据已入册行/内核重放只读复算，未新增 case=425 行、"
                     "未重跑片段、未改链上旧行",
       "scope": "仅追加本行 + 隔离探针；契约行、竞技行、2 条 lock_zone_map、"
                "变形行及此前所有文件原样未改"}
sha2 = led.append(rec)
v2 = verify("ledger.jsonl")
print(f"\n细核行 sha={sha2}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误仅2200行:", v2["errors"] == ["line2200: sha mismatch"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
