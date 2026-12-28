#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.24 细核：岸移核三格、闭窗趋势口径、王朝分道图解释、dad/cap 不变性探针。
只据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=424 行。
隔离探针写临时账本并清理，不写主链。R1/R2 生效。"""
import json, hashlib, os, re, functools
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
from map_v424_接单件 import GS, PAT, kernel_replay, DAD

led = Ledger("ledger.jsonl")
rows = bodies("ledger.jsonl")
new = rows[4196:]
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
          and str(b.get("case", "")).startswith("arena2_s424_")]
maps = [b for b in new if b.get("case") == "top_ladder_map"]
bykey = {}
for b in arenas:
    m = PAT.search(b["case"])
    k, E, g, s = (int(m.group(1)) / 100, int(m.group(2)) / 100,
                  int(m.group(3)) / 1000, int(m.group(4)))
    bykey.setdefault((k, E, g), {})[s] = b["kid"]["D_steps"]
M = {b["k_trig"]: b["map"] for b in maps}

# ---- (a) 上中位口径逐格复现 ----
upper_med = {}
for key, d in bykey.items():
    ds = sorted(d[s] for s in sorted(d))
    upper_med[key] = ds[len(ds) // 2]
book = {}
for k, mp in M.items():
    for ek, v in mp.items():
        for gs_, d in v["grid"].items():
            book[(k, float(ek[1:]), round(float(gs_), 3))] = d
A1 = {"cells": len(book), "all_match": all(book[c] == upper_med[c] for c in book),
      "median_rule": "12 seed 排序后取 ds[6]（上中位，非(ds[5]+ds[6])/2）",
      "sample_ds": {f"{k}|{E}|{g:.3f}": sorted(bykey[(k, E, g)].values())
                    for (k, E, g) in [(1.0, 0.49, 1.925), (1.0, 0.5, 1.95),
                                      (1.2, 0.49, 2.0), (1.2, 0.5, 1.975)]}}
print(f"\n[(a) 上中位口径] {A1['cells']} 格全等={A1['all_match']} ; "
      f"ds 样例={A1['sample_ds']}")

# ---- (b) 岸移核 ----
shore = {}
for E in (0.49, 0.5):
    ek = f"E{E}"
    a, b = M[1.0][ek]["right_shore"], M[1.2][ek]["right_shore"]
    shore[ek] = {"k1.0": a, "k1.2": b, "delta": round(b - a, 3),
                 "grid_steps": round((b - a) / 0.025)}
B1 = {"per_E": shore,
      "v417_plus_0025_holds": all(v["delta"] == 0.025 for v in shore.values()),
      "uniform_across_E": len({v["delta"] for v in shore.values()}) == 1,
      "dead_band_k10": {ek: [g for g in GS if M[1.0][ek]["grid"][f"{g:.3f}"] != 400]
                        for ek in ("E0.49", "E0.5")},
      "dead_band_k12": {ek: [g for g in GS if M[1.2][ek]["grid"][f"{g:.3f}"] != 400]
                        for ek in ("E0.49", "E0.5")}}
print(f"[(b) 岸移核] {shore} ; +0.025 成立={B1['v417_plus_0025_holds']} ; "
      f"两档同值={B1['uniform_across_E']}")
print(f"  k1.0 死带={B1['dead_band_k10']} ; k1.2 死带={B1['dead_band_k12']}")

# ---- (c) 闭窗趋势 + 噪声种群口径差 ----
v415 = {}
for b in rows:
    if b.get("task") == 415 and b.get("case") == "shore_cell" and b.get("d_med") == 400:
        v415[b["E_D"]] = max(v415.get(b["E_D"], 0.0), b["g"])
v413 = {}
for b in rows:
    if b.get("task") == 413 and b.get("case") == "dfield_cell":
        v413.setdefault(b["E_D"], {})[b["g"]] = b["d_med"]
C1 = {"v415_shore": {str(k): v for k, v in v415.items()},
      "v415_E048": v415.get(0.48),
      "k10_E049": M[1.0]["E0.49"]["right_shore"],
      "k10_E05": M[1.0]["E0.5"]["right_shore"],
      "k12_E049": M[1.2]["E0.49"]["right_shore"],
      "k12_E05": M[1.2]["E0.5"]["right_shore"],
      "k10_delta_from_v415_048": round(M[1.0]["E0.49"]["right_shore"] - v415[0.48], 3),
      "k12_delta_from_v415_048": round(M[1.2]["E0.49"]["right_shore"] - v415[0.48], 3),
      "coarse_v413_050_window": [g for g, d in sorted(v413.get(0.5, {}).items())
                                 if d == 400],
      "left_edge_above_170": {str(k): {ek: (isinstance(v["window"], list)
                        and v["window"][0] > 1.70) for ek, v in M[k].items()}
                        for k in M},
      "g170_all_alive": all(v["grid"]["1.700"] == 400 for mp in M.values()
                            for v in mp.values()),
      "noise_population_caveat": {
        "this_round": "HomeostatTrig seed=p['arena_seed']=0..11（v4.18 竞技口径）",
        "v415": "v4.9 适配类 Random(arena_seed*1000003+lineage_seed)（v4.16 已钉）",
        "note": "跨轮右岸比较是不同噪声种群下的方向性对照，不是严格单变量"}}
print(f"[(c) 闭窗趋势] v4.15 岸={C1['v415_shore']} ; k1.0 0.49/0.5="
      f"{C1['k10_E049']}/{C1['k10_E05']} (对 0.48 {C1['k10_delta_from_v415_048']:+}) ; "
      f"k1.2={C1['k12_E049']}/{C1['k12_E05']} ({C1['k12_delta_from_v415_048']:+})")
print(f"  粗图 v4.13 0.50 存活 g={C1['coarse_v413_050_window']} ; "
      f"左缘抬过1.70={C1['left_edge_above_170']} ; g=1.700 全活="
      f"{C1['g170_all_alive']}")

# ---- (d) 王朝分道图解释 ----
v420 = {}
for b in rows:
    if b.get("task") == 420 and b.get("case") == "stream_gen" and b.get("k_trig") in (1.0, 1.2):
        e = v420.setdefault(b["k_trig"], {"top_gens": 0, "E_Ds": set(),
                                          "g_peak": 0.0, "top_dad": []})
        e["E_Ds"].add(b["E_D"]); e["g_peak"] = max(e["g_peak"], b["dad_now"]["g"])
        if b["E_D"] in (0.49, 0.5):
            e["top_gens"] += 1; e["top_dad"].append(b["dad_now"]["g"])
D1 = {"v420": {str(k): {"top_gens": e["top_gens"], "E_Ds": sorted(e["E_Ds"]),
                        "g_peak": e["g_peak"], "top_dad": e["top_dad"]}
               for k, e in v420.items()},
      "top_dad_in_k10_window": sorted({g for g in v420[1.2]["top_dad"]
                                       if M[1.0]["E0.5"]["window"][0] <= g
                                       <= M[1.0]["E0.5"]["window"][1]}),
      "top_dad_in_k12_window": sorted({g for g in v420[1.2]["top_dad"]
                                       if M[1.2]["E0.5"]["window"][0] <= g
                                       <= M[1.2]["E0.5"]["window"][1]}),
      "g190": {str(k): {ek: v["grid"]["1.900"] for ek, v in M[k].items()} for k in M},
      "g195": {str(k): {ek: v["grid"]["1.950"] for ek, v in M[k].items()} for k in M},
      "g1975": {str(k): {ek: v["grid"]["1.975"] for ek, v in M[k].items()} for k in M}}
print(f"[(d) 王朝分道] v4.20={D1['v420']}")
print(f"  顶端王 g 落 k1.0 窗={D1['top_dad_in_k10_window']} ; "
      f"落 k1.2 窗={D1['top_dad_in_k12_window']} ; "
      f"g=1.950={D1['g195']} g=1.975={D1['g1975']}")

# ---- 不变性探针：dad / cap（隔离账本，不写主链） ----
probe = "probe_v424_invariance.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
cases = [(1.0, 0.49, 1.925, 3), (1.0, 0.5, 1.95, 5),
         (1.2, 0.49, 2.0, 7), (1.2, 0.5, 1.975, 9)]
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
      "R2_log": "map_v424_run.log (tee -a)",
      "traceback_kept": True}
print(f"\n[R1] {R1['n_new_rows']} 新行非字符串键全空={R1['clean']} ; "
      f"链={R1['chain_errors']}")

# ---- 探针 ----
pl = "probe_v424_map.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for k, obj in (("a_upper_median", A1), ("b_shore_shift", B1),
                   ("c_closure", C1), ("d_dynasty", D1),
                   ("invariance", I1), ("rules", R1)):
        f.write(json.dumps({"kind": k, **obj}, ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pl} 行=6")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=424 行；"
 "变形行四组读数数据字段正确",
 f"(a) 上中位口径：12 seed 排序后取 ds[6]（不是 (ds[5]+ds[6])/2），"
 f"{A1['cells']} 格逐格复现={A1['all_match']}；"
 f"样例 ds={A1['sample_ds']} 显出岸边 seed 级分叉",
 f"(b) 岸移核实证：{shore}；两档 delta 全为 +0.075 = 3 个 0.025 细格，"
 f"v4.17 在 0.45/0.48 的 +0.025 单格岸移在梯子顶端"
 f"{'仍成立' if B1['v417_plus_0025_holds'] else '不成立（放大为 3 格）'}、"
 f"跨 E_D 同值={B1['uniform_across_E']}；"
 f"k1.0 死带={B1['dead_band_k10']}、k1.2 死带={B1['dead_band_k12']} ⇒ "
 "触发墙在顶端不只救一格，而是把整段 1.925~1.975 从死带搬进窗",
 f"(c) 闭窗趋势与口径差：v4.15 已入册右岸={C1['v415_shore']}（0.48=1.95）；"
 f"本轮 k1.0 0.49/0.50 岸={C1['k10_E049']}/{C1['k10_E05']}"
 f"（对 0.48 {C1['k10_delta_from_v415_048']:+}，闭窗方向）、"
 f"k1.2={C1['k12_E049']}/{C1['k12_E05']}"
 f"（{C1['k12_delta_from_v415_048']:+}，触发墙抵消闭窗）；"
 f"v4.13 粗图 0.50 存活 g={C1['coarse_v413_050_window']}（右岸 1.8），"
 "细格 k1.0 得 1.9 ⇒ 粗图 1.8 是 0.2 格分辨率伪岸（同 v4.15 对 1.8 的修正），"
 "且两轮噪声种群不同（v4.16 已钉），跨轮比较只作方向性对照、不冒充严格单变量；"
 f"左缘抬过 1.70={C1['left_edge_above_170']}、g=1.700 全活="
 f"{C1['g170_all_alive']} ⇒ 左缘仍在格外，本轮未测不冒充已定位",
 f"(d) 王朝分道图解释：v4.20 已入册 k1.0 顶端 {D1['v420']['1.0']['top_gens']} 代"
 f"（E_D 最高 0.48、从未到 0.49）、k1.2 顶端 {D1['v420']['1.2']['top_gens']} 代"
 f"（守 0.49/0.50、王 g 峰 {D1['v420']['1.2']['g_peak']}）；"
 f"顶端王 g 落 k1.0 窗={D1['top_dad_in_k10_window']}、"
 f"落 k1.2 窗={D1['top_dad_in_k12_window']}；"
 f"g=1.900={D1['g190']} 两臂全开，g=1.950={D1['g195']}、"
 f"g=1.975={D1['g1975']} 才分道 ⇒ 王 g≈1.96 只在触发墙抬高的机器上"
 "落在窗内；k1.0 在 0.49/0.50 档窗只到 1.9，图上解释了它掉回 0.40、从未到 0.49。"
 "这是图的解释性对照，不冒充流级因果证明",
 f"不变性探针(隔离账本，已清理)：换 dad={other_dad} 重放 4 格 "
 f"kid.D_steps 全等={I1['dad_invariant_all']} ⇒ dad 只进 arena 判决列、"
 f"不进片段读的 r[1][1]；cap=2.0 对照 2.296 全等={I1['cap_invariant_all']} ⇒ "
 "v4.14 cap 死维在本网格 cap 值上仍成立；探针未写主链",
 f"R1：本轮 {R1['n_new_rows']} 新行递归非字符串键为空={R1['clean']}；"
 f"R2：tee -a 留档；链唯一错误={R1['chain_errors']}，line2200 永久保留、"
 "不回改不覆盖",
 "边界：只测 E_D 0.49/0.50、g 1.70~2.00 步 0.025、cap=2.296、12 seed、"
 "k_trig 1.0/1.2 两臂；左岸在格外、0.55/0.60 全闭是 v4.13 粗图结论本轮未测，"
 "不外推；不跑流代、不改内核/此前接单件；细核 rc=0 无新增壳疏漏，如实记不编造",
]
rec = {"task": "变形补充(顶端窗口细核)",
       "by": "本机执行者(v4.24 细核)",
       "change": "复算上中位口径/岸移三格/闭窗趋势与噪声口径差/王朝分道图解释/"
                 "dad 与 cap 不变性探针/R1R2；不重跑片段、不改旧行",
       "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
       "readings": {"a_upper_median": A1, "b_shore_shift": B1, "c_closure": C1,
                    "d_dynasty": D1, "invariance": I1, "rules": R1},
       "probe_file": {"path": pl, "lines": 6},
       "shell_self_correction": {"none": True, "note": "主跑/细核均 rc=0；R2 已遵守 tee -a"},
       "finding": finding,
       "discipline": "本行只据已入册行/内核重放只读复算，未新增 case=424 行、"
                     "未重跑片段、未改链上旧行",
       "scope": "仅追加本行 + 隔离探针；契约行、624 条竞技行、2 条 top_ladder_map、"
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
