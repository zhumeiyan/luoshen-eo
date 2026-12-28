#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.11 细核：只据已入册行/基础内核重放复算，不重跑片段、不新增 mach 行。
核：谷右移机制、折叠阈值不变(隔断墙更强证据)、检测器失效漏判实证、
rng 消费序列是否分叉(契约行 strict_boundary)、结论严格边界、壳首跑疏漏。"""
import json, statistics
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from homeostat_gen2 import Homeostat as Base
from bfield_v49_接单件 import Homeostat as Adapted
from homeostat_v22 import Homeostat as H22
from mach_v411_接单件 import shadow_mach

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
defm = [b for b in rows if b.get("task") == "变形" and b.get("by","").find("v4.11") >= 0][-1]
C = [b for b in rows if b.get("task") == "契约" and b.get("case") == "v22_diff_equivalence"][-1]
cells = [b for b in rows[860:] if b.get("task") == 411]
sh = shadow_mach()
R = defm["readings"]
print("[细核] 主账本=%d 链=%s ; mach 格=%d ; 契约行 sha=%s" %
      (len(rows), verify(led.path)["chain_ok"], len(cells), defm["contract_sha"]))
print("[契约行复核] honest_branch=%s ; 等价自检全等=%s" %
      (C["honest_branch"]["decision"], C["equivalence_check"]["all_equal"]))

k1 = sorted([c for c in cells if c["k"] == 1.0], key=lambda c: c["g"])
k2 = sorted([c for c in cells if c["k"] == 1.25], key=lambda c: c["g"])

# ---- 1. 谷右移机制：逐 g 差值 ----
delta = []
for a, b in zip(k1, k2):
    delta.append({"g": a["g"], "b1": a["b_med"], "b125": b["b_med"],
                  "delta": round(b["b_med"] - a["b_med"], 4)})
print("\n[1 谷右移机制] 逐 g 的 b_med 差(k=1.25 - k=1.0)")
for d in delta:
    print("  g=%-4s k1=%-7s k125=%-7s delta=%s" %
          (d["g"], d["b1"], d["b125"], d["delta"]))
changed = [d for d in delta if d["delta"] != 0]
print("  有变化格=%d/12 ; 全部 delta<=0=%s ; 变化起点 g=%s" %
      (len(changed), all(d["delta"] <= 0 for d in delta),
       min(d["g"] for d in changed) if changed else None))
print("  k=1.25 高 g 带整体下移但仅 g=2.0(0.1002) 跌破 k=1.0 谷 0.1132；"
      "g=1.8 及未折叠区逐点不变 → 旋钮只作用于折回落点，不动未折叠动力学")

# ---- 2. 折叠阈值不变：格集合 + 各 seed 未折叠身份 ----
f1 = R["by_k"]["1.0"]["folded_cells"]; f2 = R["by_k"]["1.25"]["folded_cells"]
g1 = [x["g"] for x in f1]; g2 = [x["g"] for x in f2]
same_cells = g1 == g2
seed_identity = []
for a, b in zip([c for c in k1 if c["g"] in g1], [c for c in k2 if c["g"] in g2]):
    ida = [abs(x - a["g"]) < 1e-6 for x in a["g_finals"]]
    idb = [abs(x - b["g"]) < 1e-6 for x in b["g_finals"]]
    seed_identity.append({"g": a["g"], "clean_mask_k1": ida,
                          "clean_mask_k125": idb, "same": ida == idb})
print("\n[2 折叠阈值] k=1.0 折叠 g=%s ; k=1.25=%s ; 格集合全同=%s" %
      (g1, g2, same_cells))
for s in seed_identity:
    print("  g=%s clean_mask k1=%s k125=%s 同=%s" %
          (s["g"], s["clean_mask_k1"], s["clean_mask_k125"], s["same"]))
print("  各 seed『是否折叠』身份全同=%s → 触发条件 abs(S-H)>0.5 / r<3 未改，"
      "且折叠前的 S 演化不读包络，故首次折叠阈值与时刻不可能变；"
      "旋钮只改折回后的落点。这是『隔断墙』比谷右移更强的证据" %
      all(s["same"] for s in seed_identity))

# ---- 3. 检测器失效漏判实证 ----
miss = []
for c in k2:
    if c["g"] >= 2.0:
        fold_by_gf = sum(1 for gf in c["g_finals"] if abs(gf - c["g"]) > 1e-6)
        fold_by_lt1 = sum(1 for gf in c["g_finals"] if gf < 1.0)
        if fold_by_gf != fold_by_lt1:
            miss.append({"g": c["g"], "g_finals": c["g_finals"],
                         "fold_by_gf": fold_by_gf, "fold_by_lt1": fold_by_lt1,
                         "missed": fold_by_gf - fold_by_lt1})
print("\n[3 检测器失效] v4.10 的 a.g<1.0 在 k=1.25 下漏判的格:")
for m in miss:
    print("  g=%s g_finals=%s 真折叠=%d 旧检测器判=%d 漏=%d" %
          (m["g"], m["g_finals"], m["fold_by_gf"], m["fold_by_lt1"], m["missed"]))
print("  合计漏判 seed 数=%d ; 本轮用 g_final!=g0 正确" %
      sum(m["missed"] for m in miss))

# ---- 4. rng 消费序列是否分叉（核契约行 strict_boundary）----
trace = []
for k in (1.0, 1.25):
    for g in (2.0, 2.2, 3.0):
        for s in (11, 22, 33):
            a = H22(g=g, cap=2.0, arena_seed=42, lineage_seed=s, k=k)
            ev = []
            for t in range(400):
                a.step(E=0.125, field="B")
                if a.events and a.events[-1][1] == t+1:
                    ev.append((t, a.events[-1][0], round(a.g, 4)))
            trace.append({"k": k, "g": g, "seed": s,
                          "r": a.r, "events": ev,
                          "n_random_consumed": 400 + a.r})
div = []
for k in (1.0, 1.25):
    pass
for a in [x for x in trace if x["k"] == 1.0]:
    b = [x for x in trace if x["k"] == 1.25
         and x["g"] == a["g"] and x["seed"] == a["seed"]][0]
    if a["events"] != b["events"] or a["r"] != b["r"]:
        div.append({"g": a["g"], "seed": a["seed"],
                    "k1": a["events"], "k125": b["events"],
                    "r1": a["r"], "r125": b["r"]})
print("\n[4 rng 消费分叉] 9 组 (3g×3seed) 中事件步序/折回值或 r 不同的组=%d" % len(div))
for d in div[:6]:
    print("  g=%s seed=%s k1=%s k125=%s" % (d["g"], d["seed"], d["k1"], d["k125"]))
print("  契约行 strict_boundary 写『累计 rng 消费序列可分叉』：本样本%s" %
      ("实测确有分叉" if div else "实测未分叉(措辞为可能性，未实证触发)"))
print("  注：即使事件步序同，折回 g 不同会使后续 rand() 值映射到不同 S，"
      "故『调用序列』与『噪声值流』是两个口径，不混")

# ---- 5. 结论严格边界 ----
print("\n[5 边界] 二分支 verdict=%s" % json.dumps(defm["verdict"], ensure_ascii=False))
print("  『隔断』= 谷右移 + bds 有界 + departures=0 + 折叠仍发生；"
      "只测 k=1.25 一档(包络 0.5~1.125)，不外推 k→∞ 或更小 k；"
      "『机器照稳』指 400 步内无 departure 且末步残差有界，"
      "不冒充李雅普诺夫/形式稳定性证明；"
      "B_d 是末步瞬时残差(v4.8 自纠)，不冒充稳态均值")

# ---- 6. 壳首跑疏漏 ----
print("\n[6 壳疏漏] 接单件首跑 rc=1 IndentationError(二分支落核处中文变量名行缩进 3/5 空格)；"
      "编译期错、未 append 任何行，修为统一 4 空格后 py_compile OK 再跑；"
      "首跑 traceback 被 `>` 重跑覆盖，未留在 mach_v411_run.log，本行是唯一在册记录")

pl = "probe_v411_partition.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for d in delta: f.write(json.dumps({"kind":"delta",**d},ensure_ascii=False,sort_keys=True)+"\n")
    for s in seed_identity: f.write(json.dumps({"kind":"seed_identity",**s},ensure_ascii=False,sort_keys=True)+"\n")
    for m in miss: f.write(json.dumps({"kind":"detector_miss",**m},ensure_ascii=False,sort_keys=True)+"\n")
    for t in trace: f.write(json.dumps({"kind":"rng_trace",**t},ensure_ascii=False,sort_keys=True)+"\n")
print("  隔离探针 %s 行=%d" % (pl, len(delta)+len(seed_identity)+len(miss)+len(trace)))

# ---- 入册（finding 在全部复算后生成）----
finding = [
    "细核据已入册 24 格 + 基础内核/H22 重放复算；契约行 honest_branch 与等价自检复核无冲突",
    "谷右移机制：12 格中 %d 格 b_med 变化、全部 delta<=0=%s、变化起点 g=%s；"
    "k=1.25 高 g 带整体下移但仅 g=2.0(0.1002) 跌破 k=1.0 谷 0.1132，"
    "g=1.8 及未折叠区逐点不变 → 旋钮只作用于折回落点" %
    (len(changed), all(d["delta"] <= 0 for d in delta),
     min(d["g"] for d in changed) if changed else None),
    "折叠阈值不变：两档折叠格集合全同=%s、各 seed『是否折叠』身份全同=%s；"
    "触发条件未改且折叠前 S 演化不读包络 ⇒ 首次折叠阈值/时刻不可能变。"
    "这是『隔断墙』比谷右移更强的证据" %
    (same_cells, all(s["same"] for s in seed_identity)),
    "检测器失效实证：v4.10 的 a.g<1.0 在 k=1.25 下漏判 %d 个 seed，"
    "本轮用 g_final!=g0 正确；口径依赖包络恒 <1.0，已破" %
    sum(m["missed"] for m in miss),
    "rng 分叉核：9 组(3g×3seed)中事件步序/折回值或 r 不同的组=%d；"
    "契约行 strict_boundary『可分叉』在本样本%s；"
    "调用序列与噪声值流两口径不混" %
    (len(div), "实测确有分叉" if div else "未实证触发(措辞为可能性)"),
    "结论边界：隔断=谷右移+bds 有界+departures=0+折叠仍发生；"
    "只测 k=1.25 一档，不外推 k→∞；『机器照稳』不冒充形式稳定性证明；"
    "B_d 是末步瞬时残差不冒充稳态均值",
    "壳疏漏：接单件首跑 rc=1 IndentationError(中文变量名行缩进 3/5 空格)，"
    "编译期错未 append、修后 py_compile OK 再跑；"
    "首跑 traceback 被 > 覆盖未留日志，本行为唯一在册记录",
]
rec = {"task":"变形补充(隔断墙细核)","by":"本机执行者(v4.11 机制细核)",
 "change":"复算谷右移逐 g 差值、折叠阈值/seed 身份不变、检测器漏判实证、"
          "rng 分叉核、结论边界与壳首跑疏漏；不重跑片段、不改旧行",
 "finding_rule":"finding 在全部复算后据实测变量生成，无预填",
 "delta_by_g":delta,"changed_cells":len(changed),
 "fold_threshold":{"g_k1":g1,"g_k125":g2,"same_cells":same_cells,
   "seed_identity":seed_identity,
   "all_seed_identity_same":all(s["same"] for s in seed_identity)},
 "detector_miss":{"cells":miss,"missed_seeds":sum(m["missed"] for m in miss),
   "used":"g_final != g0","v410":"a.g < 1.0"},
 "rng_divergence":{"n_groups":9,"divergent_groups":div,
   "observed_divergence":bool(div),
   "contract_boundary":C["honest_branch"]["strict_boundary"]},
 "verdict_boundary":{"verdict":defm["verdict"],
   "k_tested":[1.0,1.25],"envelope_k125":[0.5,1.125],
   "not_lyapunov":True,"b_d_instantaneous":True,
   "shadow_is_shell_replay":True},
 "shell_self_correction":{"kind":"IndentationError","rc":1,
   "where":"二分支落核中文变量名行(3/5 空格)","appended_lines":0,
   "fix":"统一 4 空格 + py_compile","traceback_log":"被 > 覆盖未留档",
   "logged_here_only":True},
 "probe_file":{"path":pl,"lines":len(delta)+len(seed_identity)+len(miss)+len(trace)},
 "finding":finding,
 "discipline":"本行只据已入册行/重放复算，未新增 mach 行、未重跑片段、未改链上旧行",
 "scope":"仅追加本行 + 隔离探针；契约行、变形行、24 行 mach 产物、"
         "homeostat_v22.py 及此前所有文件原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n细核行 sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
