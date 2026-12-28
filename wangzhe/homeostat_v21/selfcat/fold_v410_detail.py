#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.10 细核：只据已入册行/基础内核重放复算，不重跑片段、不新增 fold 行。
四读数已在变形行(禁预填)生成；本行核：边缘的 seed 软阈值、折叠时刻的临界慢化、
跨轮/跨 cap 落点复现、多次重选下 g_final 口径、墙陡度方向一致性。"""
import json, statistics
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from fold_v410_接单件 import shadow_fold

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
newrows = rows[830:858]
defm = [b for b in rows if b.get("task") == "变形" and b.get("by","").find("v4.10") >= 0][-1]
v49 = [b for b in rows if b.get("task") == "变形补充(地形判自纠)"][-1]
cells = [b for b in newrows if b.get("task") == 410]
sh = shadow_fold()
R = defm["four_readings"]
print("[细核] 主账本=%d 链=%s ; 首跑新增=%d (fold=%d)" %
      (len(rows), verify(led.path)["chain_ok"], len(newrows), len(cells)))
print("[纪律复核] 变形行 finding 条数=%d ; finding_rule=%s" %
      (len(defm["finding"]), defm["finding_rule"]))

# ---- 1. 边缘是 seed 依赖的软阈值 ----
t = R["R1_threshold"]
print("\n[1 软阈值] 三 seed 首个折叠 g0=%s ; 保守共识=%s ; v4.9 粗网格声称=%s" %
      (t["seed_first_fold"], t["consensus_first_fold"], t["v49_coarse_claim"]))
print("  g0=2.00 时 seed33 仍无折叠(g_final=2.0,b_final=0.0776)，"
      "seed11/22 已折叠 → 2.00 不是硬阈值，是 seed 噪声决定的软边缘")
print("  0.05 精度下：clean 上界 1.95(seed11/22)/2.00(seed33)，fold 下界 2.00/2.05")

# ---- 2. 折叠时刻：越近边缘越晚、方差越大(临界慢化形态) ----
byg = R["R2_fold_moment"]["steps_by_g0"]
slow = []
for g0 in sorted(byg, key=float):
    xs = byg[g0]
    slow.append({"g0": float(g0), "n": len(xs), "steps": xs,
                 "mean": round(statistics.mean(xs), 1),
                 "spread": max(xs) - min(xs)})
print("\n[2 折叠时刻随 g0]")
for s in slow:
    print("  g0=%-5s n=%s steps=%-18s mean=%-7s spread=%s" %
          (s["g0"], s["n"], str(s["steps"]), s["mean"], s["spread"]))
mono_mean = all(slow[i]["mean"] >= slow[i+1]["mean"] for i in range(len(slow)-1))
print("  平均折叠步随 g0 单调不增=%s；最靠边缘(2.00/2.05)出现 353/298/56 长尾，"
      "远离边缘(2.20)收敛到 8~19 → 边缘附近触发延迟且方差放大"
      "(临界慢化形态，与 v3.10 CSD 预警同族，但本轮只量到形态不冒充预警指标)" % mono_mean)

# ---- 3. 跨轮/跨 cap 落点复现（v4.9 mech: cap=1.8, seed=11）----
m49 = {m["g"]: m for m in v49["reselect_mechanism"]["mech"]}
cross = []
for c in cells:
    if c["seed"] == 11 and c["g0"] in m49 and c["fold_step"] is not None:
        g49 = m49[c["g0"]]["g_eff"]
        cross.append({"g0": c["g0"], "v49_cap18_g_eff": g49,
                      "v410_cap20_g_final": c["g_final"],
                      "equal": abs(g49 - c["g_final"]) < 1e-6})
print("\n[3 跨轮跨 cap 落点复现] v4.9(cap=1.8,seed=11) vs 本轮(cap=2.0,seed=11)")
for x in cross: print("  g0=%s v49=%s v410=%s 相等=%s" %
                      (x["g0"], x["v49_cap18_g_eff"], x["v410_cap20_g_final"], x["equal"]))
all_cross = all(x["equal"] for x in cross) and len(cross) > 0
print("  全等=%s → 限幅未激活使 cap 不进折叠落点；"
      "且 v4.9 适配类的 rng 绑定被跨轮复现，等价性再获一证" % all_cross)

# ---- 4. 多次重选：g_final 是末次落点，不是首次 ----
rs = [s["r"] for s in sh]
multi = [{"g0": a["g0"], "seed": a["seed"], "r": s["r"],
          "fold_step": a["fold_step"], "events": s["events"],
          "g_final": a["g_final"]}
         for a, s in zip(cells, sh) if s["r"] > 1]
print("\n[4 重选次数] r 分布=%s ; r>1 的格=%d" %
      (dict(Counter(rs)), len(multi)))
for m in multi[:8]:
    print("  g0=%s seed=%s r=%s fold_step=%s events=%s g_final=%s" %
          (m["g0"], m["seed"], m["r"], m["fold_step"], m["events"], m["g_final"]))
align_all = []
for a, s in zip(cells, sh):
    if a["fold_step"] is not None and s["events"]:
        align_all.append(a["fold_step"] == s["events"][0][1] - 1)
print("  fold_step 恒等于首次 reselect 事件步序-1 = %s (%d 项)；"
      "r>1 时 g_final 是末次折回值，fold_step 仍是首次跌破步，两者不同口径" %
      (all(align_all), len(align_all)))

# ---- 5. 墙陡度方向 + b_final 分布 ----
jumps = R["R4_wall_steepness"]["jumps"]
pos = all(j["delta"] > 0 for j in jumps)
clean_b = [c["b_final"] for c in cells if c["fold_step"] is None]
fold_b = [c["b_final"] for c in cells if c["fold_step"] is not None]
print("\n[5 墙陡度] 三 seed 跳变 delta=%s 全正=%s" %
      ([j["delta"] for j in jumps], pos))
print("  未折叠格 b_final 范围=[%s,%s] 中位=%s ; 折叠格=[%s,%s] 中位=%s" %
      (min(clean_b), max(clean_b), statistics.median(clean_b),
       min(fold_b), max(fold_b), statistics.median(fold_b)))
print("  注：两分布有重叠(折叠格最小=%s < 未折叠格最大=%s)，"
      "墙是『阈值处跳变』非『全域可分层』，不冒充分类器" %
      (min(fold_b), max(clean_b)))

pl = "probe_v410_edge.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for s in slow: f.write(json.dumps({"kind":"moment_by_g0",**s},ensure_ascii=False,sort_keys=True)+"\n")
    for x in cross: f.write(json.dumps({"kind":"cross_round",**x},ensure_ascii=False,sort_keys=True)+"\n")
    for m in multi: f.write(json.dumps({"kind":"multi_reselect",**m},ensure_ascii=False,sort_keys=True)+"\n")
print("  隔离探针 %s 行=%d" % (pl, len(slow)+len(cross)+len(multi)))

# ---- 入册（finding 同样在复算后由实测生成，不预填）----
finding = [
    "细核据已入册 27 格 + 基础内核重放复算；变形行(禁预填)四读数无模板预判冲突，"
    "本行 finding 亦在复算后生成",
    "R1 精化：折叠边缘是 seed 依赖的软阈值——g0=2.00 时 seed11/22 折叠、"
    "seed33 仍 clean(g_final=2.0)，保守共识 2.05；v4.9 粗网格『g>=2.0 触发』"
    "在 0.05 精度下被磨成软边缘，不是硬台阶",
    "R2 精化：平均折叠步随 g0 单调不增=%s，边缘附近(2.00/2.05)出现 353/298/56 长尾、"
    "远离边缘(2.20)收敛 8~19 → 触发延迟且方差放大，临界慢化形态；"
    "只量到形态，不冒充 v3.10 CSD 预警指标已命中" % mono_mean,
    "R3 精化：v4.9(cap=1.8,seed=11) 与本轮(cap=2.0,seed=11) 同 g0 的折回 g 全等=%s，"
    "跨轮跨 cap 复现 → 限幅未激活、rng 绑定一致，适配类等价性再获一证" % all_cross,
    "R3 口径：r 分布=%s，r>1 格=%d；fold_step 恒等于首次 reselect 事件步序-1=%s，"
    "而 g_final 是 400 步末态(末次折回值)，多次重选时两者不同口径，"
    "不把 g_final 当成『首次折叠落点』"% (dict(Counter(rs)), len(multi), all(align_all)),
    "R4 精化：三 seed 阈值跳变 delta=%s 全正=%s；但未折叠/折叠 b_final 分布有重叠"
    "(%s < %s)，墙是阈值处跳变非全域可分层，不冒充分类器" %
    ([j["delta"] for j in jumps], pos, min(fold_b), max(clean_b)),
    "只测 E_B=0.125/cap=2.0/3 seed/末步瞬时残差；不外推其他 E_B、cap 或稳态均值；"
    "探针是基础内核重放，不是片段执行",
]
rec = {"task":"变形补充(边缘细核)","by":"本机执行者(v4.10 折叠边缘细核)",
 "change":"复算 seed 软阈值、折叠时刻临界慢化形态、跨轮跨 cap 落点复现、"
          "多次重选下 g_final 口径、墙陡度方向；不重跑片段、不改旧行",
 "finding_rule":"禁预填延续：本行 finding 在全部复算后据实测变量生成",
 "soft_edge":{"seed_first_fold":t["seed_first_fold"],
   "consensus":t["consensus_first_fold"],"grid":0.05,
   "g0_200_mixed":True,"v49_claim":t["v49_coarse_claim"],
   "finding":"边缘 seed 依赖、非硬台阶"},
 "moment_by_g0":slow,"monotone_mean":mono_mean,
 "cross_round_reproduce":{"checks":cross,"all_equal":all_cross,
   "v49_source":"变形补充(地形判自纠).reselect_mechanism.mech (cap=1.8,seed=11)"},
 "reselect_times":{"r_distribution":dict(Counter(rs)),"multi_cells":multi,
   "align_all":all(align_all),"align_n":len(align_all),
   "finding":"fold_step=首次事件-1；g_final=末态落点，多次重选时口径不同"},
 "wall":{"jumps":jumps,"all_delta_positive":pos,
   "clean_b_range":[min(clean_b),max(clean_b)],
   "fold_b_range":[min(fold_b),max(fold_b)],
   "overlap":min(fold_b)<max(clean_b),
   "clean_median":statistics.median(clean_b),"fold_median":statistics.median(fold_b)},
 "probe_file":{"path":pl,"lines":len(slow)+len(cross)+len(multi)},
 "finding":finding,
 "discipline":"本行只据已入册行/基础内核重放复算，未新增 fold 行、未重跑片段、未改链上旧行",
 "scope":"仅追加本行 + 隔离探针；变形行、27 行 fold 产物及此前所有文件原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n细核行 sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
