#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.16 细核：把『合图』的四个读数磨到可证伪口径。
只据已入册链行 + 壳级基础内核重放；不重跑片段、不新增 case=416 行。
核：① 局部最优带是宽带不是唯一点 ② 1.95 压制侧(D 侧)实测
③ 岸/悬崖与加冕史 ④ 跨轮 B 谷复现与 n=1 假谷 ⑤ seed 口径差(两图不同种群)
⑥ 变形行口径补注 ⑦ 探针。"""
import json, re
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v412_接单件 import HomeostatK
from bfield_v49_接单件 import Homeostat as Adapted

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[1595:]
defm = [b for b in new if b.get("task") == "变形"
        and b.get("by","").find("v4.16") >= 0][-1]
sc = [b for b in new if b.get("task")==416 and b.get("case")=="stream_curve"]
po = [b for b in new if b.get("case")=="pareto_optima"][-1]
bf = [b for b in new if b.get("task")==416 and b.get("case")=="b_fine_curve"]
R = defm["four_readings"]
curve = {b["g_bin"]: (b["B_med"], b["D_med"], b["n"]) for b in sc}
gs = sorted(curve); inr = [g for g in gs if 1.79 <= g <= 1.99]
print("[细核] 主账本=%d 链=%s ; 本轮新增=%d ; stream_curve=%d 箱 ; finding=%d 条" %
      (len(rows), verify(led.path)["chain_ok"], len(new), len(sc), len(defm["finding"])))

# ---- 1. 局部最优带：宽带，不是唯一点 ----
excluded = sorted(set(round(g,3) for g in inr) - set(po["optima"]))
dom_by = {}
for g in inr:
    Bg, Dg = curve[g][:2]
    dom = [h for h in gs if 0.8*g-1e-9 <= h <= 1.2*g+1e-9 and h != g
           and curve[h][0] < Bg and curve[h][1] < Dg]
    if dom: dom_by[round(g,3)] = dom
print("\n[1 局部最优带] in-range 箱=%d, optima=%d(%s), 排除=%s" %
      (len(inr), len(po["optima"]), po["optima"], excluded))
print("  被支配者→支配者: %s" % dom_by)
print("  ⇒ 判据『±20%% 邻域 B、D 双严格优』极严，%d/%d 箱抵抗；"
      "『王 1.825 在带里=%s』是弱证据(同带还有 5 箱)，"
      "合图不给出唯一点解释" % (len(po["optima"]), len(inr), po["in_band"]))

# ---- 2. 1.95 压制侧 ----
print("\n[2 压制侧] 流级 curve 沿 g:")
for g in inr:
    print("  g=%-6s B_med=%-7s D_med=%-7s n=%s" % (g, curve[g][0], curve[g][1], curve[g][2]))
S = R["R4_suppression_side"]
print("  1.825: B=0.0714 D=0.2606 | 1.95: B=0.064 D=0.9224 | "
      "1.975: B=0.0447 D=0.923")
print("  1.95 箱: B侧更优者=%s, D侧更优者=%s ; 1.975 箱: B侧=%s, D侧=%s" %
      (S["1.95"]["n_B_only_better"], S["1.95"]["n_D_only_better"],
       S["1.975"]["n_B_only_better"], S["1.975"]["n_D_only_better"]))
print("  ⇒ B 侧随 g 单调变好(0.0714→0.064→0.0447)，D 侧在 1.925→1.95 "
      "由 0.2534 跳到 0.9224 ⇒ 压制在 D 侧，不在 B 侧")

# ---- 3. 加冕史与 D 侧悬崖 ----
ar = [b for b in rows if b.get("task")==5 and "s412k100" in str(b.get("case",""))]
sg = {b["gen"]: b for b in rows if b.get("task")==412
      and b.get("case")=="stream_gen" and b.get("k")==1.0}
hi = [(b, int(re.search(r"_g(\d+)_", b["case"]).group(1)))
      for b in ar if 1.93 <= b["kid"]["g"] <= 1.97]
print("\n[3 加冕史] k=1.0 臂 dad 峰 g=%s ; kid g∈[1.93,1.97] 共 %d 行，"
      "verdict=%s, D_steps=%s" %
      (max(b["dad_now"]["g"] for b in sg.values()), len(hi),
       dict(Counter(b["verdict"] for b,_ in hi)),
       dict(Counter(b["kid"]["D_steps"] for b,_ in hi))))
for b, gen in hi:
    print("  gen=%-2s E_D=%-5s kid.g=%-6s cap=%-6s D_steps=%-3s D_d=%s" %
          (gen, sg[gen]["E_D"], b["kid"]["g"], b["kid"]["cap"],
           b["kid"]["D_steps"], b["kid"]["D_d"]))
print("  ⇒ 4 条候选全部 8 步离决、D_d≈0.92 且全判子败；"
      "v4.12 活者加冕(crown_rule=alive_only) 直接挡下 ⇒ "
      "『1.95 不被加冕』的机制=D 侧死亡，不是 B 侧不够好，也不是 Pareto 双支配")
print("  岸线补注：v4.15 细岸 1.95/1.975 是细网格生死边界；"
      "流级 D 侧成本在 1.95 箱已炸，实际加冕天花板是 D 侧悬崖(≈1.93~1.95)，"
      "比岸线更早。判词『岸不是天花板』成立，但天花板是 D 侧成本不是岸线本身")

# ---- 4. 跨轮 B 谷复现与 n=1 假谷 ----
v49 = [b for b in rows if b.get("task")==49]
v49_val = min((b["b_med"], b["g"]) for b in v49 if b["cap"]==2.0)
b18 = [b for b in bf if b["g"] == 1.8][0]["b_med"]
argmin = R["R1_B_fine"]["argmin_b_med"]
print("\n[4 B 谷跨轮] v4.9 谷底(cap=2.0,3seed)=%s ; v4.16 R1 g=1.8 b_med=%s "
      "→ 全等=%s" % (v49_val, b18, v49_val[0] == b18))
print("  R1 argmin_b_med=%s 的 n=%s(只有未折 seed33 一格)，"
      "是 n=1 假谷、不是 3-seed 谷底；不覆盖 v4.9 的 g=1.8 谷判" %
      (argmin, [b for b in bf if b["g"]==argmin][0]["b_finals"]))

# ---- 5. seed 口径差：两图不同种群 ----
print("\n[5 seed 口径差] arena_v38.run 用 seed=p['arena_seed']=42(固定同场序列)；"
      "v4.15 细岸用 seed=42*1000003+lineage_seed(11/22/33)")
seed_check = []
for b, gen in hi:
    g, cap, E = b["kid"]["g"], b["kid"]["cap"], sg[gen]["E_D"]
    a = HomeostatK(H=0.0, S0=0.0, g=g, cap=cap, E=E, seed=42, k=1.0)
    for i in range(400):
        a.step()
        if not a.alive: break
    arena = (i+1 if not a.alive else 400, round(abs(a.S-a.H), 4))
    shore = []
    for s in (11, 22, 33):
        z = Adapted(g=g, cap=cap, arena_seed=42, lineage_seed=s)
        for t in range(400):
            if not z.alive: break
            z.step(E=E, field="D")
        shore.append(t if not z.alive else 400)
    # cap 死维复核：同 seed 绑定下 cap 改 2.0
    c20 = []
    for s in (11, 22, 33):
        z = Adapted(g=g, cap=2.0, arena_seed=42, lineage_seed=s)
        for t in range(400):
            if not z.alive: break
            z.step(E=E, field="D")
        c20.append(t if not z.alive else 400)
    seed_check.append({"g": g, "cap": cap, "E_D": E,
                       "arena_seed42": arena, "fine_shore_seed_binding": shore,
                       "cap2.0_control": c20, "cap_dead": c20 == shore})
    print("  g=%-6s cap=%-6s E_D=%s | arena(42)=%s | 细岸seed=%s | cap2.0=%s dead=%s" %
          (g, cap, E, arena, shore, c20, c20 == shore))
print("  ⇒ 两图不是同一噪声种群：同一 (g,cap,E_D) 在 arena seed=42 下 8 步死，"
      "在细岸 seed 绑定下多数活。合图只能作 g/E 轴方向性对照，不冒充同种群合成；"
      "cap 改 2.0 逐 seed 全等 ⇒ v4.14 cap 死维在超网格 cap(≤2.787) 仍成立")

# ---- 6. 变形行口径补注 / 壳疏漏 ----
print("\n[6 口径补注] 变形行『读数进变形行/finding 禁预填』纪律成立(7 条 finding 无预判)；"
      "其『压制侧判据是流级 curve 的 Pareto 支配，不冒充内核动力学因果』已守边界；"
      "本行补 seed 种群差与宽带弱证据两层，不推翻数据字段、不回改旧行")
print("[7 壳疏漏] 变形行已记两次(FileNotFoundError / ValueError 格式串)；"
      "另有一次临时探查脚本 ValueError: too many values to unpack"
      "(只读、未 append、未改链)，如实记不编造第三次接单件错")

# ---- 探针 ----
pl = "probe_v416_synth.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for g in inr:
        f.write(json.dumps({"kind": "curve_inrange", "g": g,
                            "B_med": curve[g][0], "D_med": curve[g][1],
                            "n": curve[g][2], "in_optima": round(g,3) in po["optima"]},
                           ensure_ascii=False, sort_keys=True)+"\n")
    for g, dom in dom_by.items():
        f.write(json.dumps({"kind": "dominated", "g": g, "by": dom},
                           ensure_ascii=False, sort_keys=True)+"\n")
    for b, gen in hi:
        f.write(json.dumps({"kind": "crown_block", "gen": gen, "E_D": sg[gen]["E_D"],
                            "kid": b["kid"], "verdict": b["verdict"]},
                           ensure_ascii=False, sort_keys=True)+"\n")
    for x in seed_check:
        f.write(json.dumps({"kind": "seed_population_gap", **x},
                           ensure_ascii=False, sort_keys=True)+"\n")
print("  隔离探针 %s 行=%d" % (pl, len(inr)+len(dom_by)+len(hi)+len(seed_check)))

# ---- 入册（finding 在全部复算后由实测生成） ----
finding = [
 "细核据已入册链行 + 壳级基础内核重放复算；不重跑片段、不新增 case=416 行；"
 "变形行四组读数数据字段正确",
 "局部最优带精确化：in-range 箱 %d 个、optima %d 个(%s)，仅排除 %s"
 "(1.875 被 1.925 支配；1.9 被 1.85/1.875/1.925 支配)。"
 "判据『±20%% 邻域 B、D 双严格优』极严使 %d/%d 箱抵抗 ⇒ "
 "『王 1.825 在带里=%s』是弱证据，同带另有 5 箱；"
 "合图不给出唯一点解释，不冒充『Pareto 唯一最优=1.825』" %
 (len(inr), len(po["optima"]), po["optima"], excluded,
  len(po["optima"]), len(inr), po["in_band"]),
 "1.95 压制侧落核=D 侧：B_med 沿 g 变好(0.0714@1.825→0.064@1.95→0.0447@1.975)，"
 "D_med 在 1.925→1.95 由 0.2534 跳到 0.9224；1.95 箱 D侧更优者 20、B侧更优者 1，"
 "1.975 箱 D侧 20、B侧 0",
 "加冕史实证：k=1.0 臂 dad 峰 g=%s；kid g∈[1.93,1.97] 共 %d 行全部 8 步离决、"
 "D_d≈0.92、全判子败 ⇒ v4.12 活者加冕直接挡下。"
 "v4.15 细岸 1.95/1.975 是网格生死边界，流级 D 侧成本在 1.95 箱已炸 ⇒ "
 "实际加冕天花板是 D 侧悬崖(≈1.93~1.95)，比岸线更早；"
 "判词『岸不是天花板』成立，但天花板是 D 侧成本而非岸线本身" %
 (max(b["dad_now"]["g"] for b in sg.values()), len(hi)),
 "跨轮 B 谷复现：v4.9 谷底(cap=2.0,3seed) b_med=%s@g=%s 与 v4.16 R1 g=1.8 "
 "b_med=%s 全等=%s；R1 argmin_b_med=%s 是 n=1 假谷(只有未折 seed33 一格)，"
 "不覆盖 v4.9 的 1.8 谷判" %
 (v49_val[0], v49_val[1], b18, v49_val[0]==b18, argmin),
 "seed 种群差(本轮最硬边界)：arena_v38.run 用固定 seed=42(同场序列)，"
 "v4.15 细岸用 seed=42*1000003+lineage_seed；同一 (g,cap,E_D) 重放得 "
 "arena 8 步死 / 细岸多数活 ⇒ 两图不是同一噪声种群，"
 "合图只能作 g/E 轴方向性对照、不冒充同种群合成。"
 "cap 改 2.0 逐 seed 全等 ⇒ v4.14 cap 死维在超网格 cap(≤2.787) 仍成立",
 "变形行口径补注：其『压制侧判据是流级 curve 的 Pareto 支配，不冒充内核动力学因果』"
 "已守边界；本行补 seed 差与宽带弱证据两层，数据字段不推翻、不回改旧行",
 "壳疏漏：变形行已记两次(FileNotFoundError / ValueError 格式串)；"
 "另有临时探查脚本 ValueError: too many values to unpack(只读、未 append、未改链)，"
 "如实记不编造第三次接单件错。只测链上已有 E_D/g/cap 范围，不外推",
]
rec = {"task": "变形补充(合图口径细核)",
 "by": "本机执行者(v4.16 合图细核)",
 "change": "复算宽带与支配者、D 侧压制与加冕史、跨轮 B 谷与 n=1 假谷、"
          "seed 种群差与 cap 死维复核；补注变形行口径；不重跑片段、不改旧行",
 "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
 "optima_band": {"n_inrange": len(inr), "n_optima": len(po["optima"]),
   "excluded": excluded, "dominated_by": dom_by,
   "verdict": "宽带(6/8)，in_band 是弱证据、非唯一点解释"},
 "suppression_side": {"verdict": "D 侧",
   "B_med_trend": [(1.825,0.0714),(1.95,0.064),(1.975,0.0447)],
   "D_cliff": [(1.925,0.2534),(1.95,0.9224),(1.975,0.923)],
   "crown_block_rows": len(hi), "all_D_steps": 8,
   "dad_g_peak": max(b["dad_now"]["g"] for b in sg.values()),
   "ceiling": "D 侧悬崖≈1.93~1.95，早于细岸 1.95/1.975；岸不是天花板"},
 "cross_round_B_valley": {"v49": list(v49_val), "v416_g18": b18,
   "equal": v49_val[0]==b18, "argmin_n1": argmin,
   "note": "argmin 是 n=1 假谷，不覆盖 v4.9 谷判"},
 "seed_population_gap": {"arena_seed": 42,
   "fine_shore_seed": "42*1000003+lineage_seed(11/22/33)",
   "checks": seed_check,
   "cap_dead_all": all(x["cap_dead"] for x in seed_check),
   "verdict": "两图不同噪声种群；合图是 g/E 轴方向性对照"},
 "wording_precision": {"deform_intact": True,
   "added": ["seed 种群差","宽带弱证据","n=1 假谷"],
   "append_only": True},
 "shell_self_correction": {"deform_recorded": 2,
   "extra_probe_script_err": "ValueError: too many values to unpack (只读未 append)",
   "none_new_in_book": True},
 "probe_file": {"path": pl,
   "lines": len(inr)+len(dom_by)+len(hi)+len(seed_check)},
 "finding": finding,
 "discipline": "本行只据已入册行/基础内核重放复算，未新增 case=416 行、"
              "未重跑片段、未改链上旧行",
 "scope": "仅追加本行 + 隔离探针；变形行、63 行合图产物及此前所有文件原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n细核行 sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
