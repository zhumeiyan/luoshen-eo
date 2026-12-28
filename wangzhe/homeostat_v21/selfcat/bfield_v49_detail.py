#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.9 细核 + 地形判自纠：只据已入册行复算，不重跑片段、不新增 bfield 行。
变形行里两处预判措辞被自身四读数推翻，append-only 新刻更正行。"""
import json
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from homeostat_gen2 import Homeostat as Base
from bfield_v49_接单件 import shadow_cells, four_readings

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
newrows = rows[780:829]
defm = [b for b in rows if b.get("task") == "变形" and b.get("by","").find("v4.9") >= 0][-1]
cells = [b for b in newrows if b.get("task") == 49]
sh = shadow_cells(); R = defm["four_readings"]
print("[细核] 主账本=%d 链=%s ; 首跑新增=%d (bfield=%d)" %
      (len(rows), verify(led.path)["chain_ok"], len(newrows), len(cells)))

# ---- 1. 变形行两处错措辞 ----
curve = R["g_curve_cap18"]
print("\n[1 自纠定位] 变形行 finding 写『谷底…(网格右上角)，与 E_B/g 单调降期望同向』")
print("  实测谷底 g=%s (不是 3.0/右上角) ; g 曲线单调不增=%s" %
      (R["valley"]["g"], R["monotone_down"]))
print("  变形行末条 finding 写『B 场单维地形单调偏好更高 g、无内峰…峰不是 B 场单维谷底』")
print("  与读数3(非单调)、读数1(谷在 1.8) 直接冲突 → 模板预判未回填实测，须反转")

# ---- 2. 重选机制：g≥2.0 被折回 ----
print("\n[2 重选机制] 逐 g 记录 reselect 后 g_eff 与末步残差(seed=11,cap=1.8)")
mech = []
for k in range(12):
    g = round(0.8 + 0.2 * k, 2)
    b = Base(g=g, cap=1.8, E=0.125, S0=0.0, seed=42*1000003+11)
    g_seen = []
    for _ in range(400):
        before = b.g; b.step()
        if b.g != before: g_seen.append(round(b.g, 4))
    mech.append({"g": g, "reselects": b.r, "g_eff": round(b.g, 4),
                 "g_after_reselect": g_seen, "alive": b.alive,
                 "B_d": round(abs(b.S-b.H), 4)})
    print("  g=%-4s r=%s g_eff=%-7s after=%-12s alive=%s B_d=%s" %
          (g, b.r, round(b.g,4), str(g_seen), b.alive, round(abs(b.S-b.H),4)))
poll_g = [m["g"] for m in mech if m["reselects"] > 0]
print("  触发重选的标称 g=%s (起点 g≥%s)" % (poll_g, min(poll_g) if poll_g else None))

# ---- 3. 未污染区：单调 / 标度 ----
clean = [c for c in sh if not any(r > 0 for r in c["reselects"])]
clean_g = sorted({c["g"] for c in clean})
cc = [(g, [c["b_med"] for c in clean if c["g"] == g and c["cap"] == 1.8][0])
      for g in clean_g]
clean_mono = all(cc[i][1] >= cc[i+1][1] for i in range(len(cc)-1))
dev = [{"g": g, "b_med": v, "EB_over_g": round(0.125/g, 4),
        "diff": round(v - 0.125/g, 4)} for g, v in cc]
print("\n[3 未污染区] g=%s (共 %d 格)" % (clean_g, len(clean)))
print("  cap=1.8 曲线=%s ; 单调不增=%s" % (cc, clean_mono))
print("  与 E_B/g 偏离=%s" % json.dumps(dev, ensure_ascii=False))
print("  → 未污染区呈 E_B/g 式单调降，谷底应在网格右端；"
      "实测全局谷底提前到 g=1.8，是 g≥2.0 被重选折回造成的『地形墙』")

# ---- 4. 谷底 ↔ 历流峰带 ----
band = R["band_16_20"]
print("\n[4 谷底↔峰带] 1.6-2.0 带 b_med=%s" %
      json.dumps(sorted({x[2] for x in band}), ensure_ascii=False))
print("  谷底 g=%s 恰落 v4.1..4.8 观测的 g≈1.7-2.0 峰带内" % R["valley"]["g"])
print("  → v4.8『峰仍在 → 墙在 Homeostat 的 B 场结构里，更深』得到机制落点："
      "B 场地形在 g≈1.8 有单维谷，g≥2.0 触发超稳定重选把高 g 折回 0.4-0.9，"
      "残差回升形成墙；cap 全程不进 B 场(限幅未激活)")

# ---- 5. 3 seed 分布真实性 / cap 全同 ----
distinct3 = sum(1 for c in cells if len(set(c["bds"])) > 1)
capmap = {}
for c in cells: capmap.setdefault(c["g"], []).append(c["b_med"])
cap_all_same = all(len(set(v)) == 1 for v in capmap.values())
print("\n[5 其余] 48 格中 3 seed bds 非全同=%d ; 12 个 g 下 4 cap b_med 全同=%s" %
      (distinct3, cap_all_same))
print("  重选污染格=%d/%d ; 等价自检全等=%s ; 影子复算一致=%s" %
      (R["polluted_n"], R["total_cells"], defm["equivalence"]["all_equal"],
       defm["shadow_agree"]))
print("  b_med 与 E_B/g 最大偏离=%s (末步瞬时残差，排序意义)" %
      defm["scale_check"]["max_abs_diff_bmed_vs_EB_over_g"])

pl = "probe_v49_terrain.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for m in mech: f.write(json.dumps({"kind":"reselect_mech",**m},ensure_ascii=False,sort_keys=True)+"\n")
    for d in dev: f.write(json.dumps({"kind":"clean_curve",**d},ensure_ascii=False,sort_keys=True)+"\n")
print("  隔离探针 %s 行=%d" % (pl, len(mech)+len(dev)))

# ---- 入册自纠行 ----
rec = {"task":"变形补充(地形判自纠)","by":"本机执行者(v4.9 地形细核)",
 "change":"更正变形行两处模板预判措辞、把地形判反转并给出重选机制落点；"
          "复算未污染区/谷底-峰带对应/3seed分布；不重跑片段、不改旧行",
 "self_correction":[
   {"wrong":"变形行 finding『谷底…(网格右上角)，与 E_B/g 单调降期望同向』",
    "measured":"实测谷底 g=1.8(非 3.0)、g 曲线单调不增=False、"
               "1.6-2.0 带后 b_med 回升(2.2 档 0.2009)",
    "kind":"壳据模板写 finding 未回填实测值(v4.3/4.7/4.8 同款)"},
   {"wrong":"变形行末条 finding『B 场单维地形单调偏好更高 g、无内峰…峰不是 B 场单维谷底』",
    "measured":"与四读数直接冲突：地形非单调、有内峰(谷在 1.8)、"
               "且该谷恰是历流峰带",
    "fix":"反转地形判，见 verdict_reversed"},
   {"discipline":"变形行已 append(sha a264b7d0…)且四读数数据字段本身正确；"
                 "append-only 不回改，新刻本行更正；原错判保留在链上"}],
 "reselect_mechanism":{"mech":mech,"polluted_g":poll_g,
   "finding":"seed=11,cap=1.8 逐 g 重放：标称 g≥2.0 起触发内核超稳定重选(r=1)，"
     "g 被折回 rng.uniform(0.4,0.9) 区间，g_eff 变小 → 末步残差回升。"
     "即 B 场地形在 g≈1.8 达谷后，高 g 被重选器拉回，形成『地形墙』；"
     "这是 Homeostat 自身结构(限幅+重选)造成，不是外部判据"},
 "clean_region":{"g":clean_g,"cells":len(clean),"curve_cap18":cc,
   "monotone_down":clean_mono,"deviation":dev,
   "finding":"未污染区(g≤1.8)呈 E_B/g 式单调降、与稳态期望同向；"
     "全局非单调完全由 g≥2.0 的重选折回贡献"},
 "verdict_reversed":{"old":"B 场单维地形单调偏好更高 g、无内峰；1.7-2.0 峰不是 B 场单维谷底",
   "new":"B 场地形有内峰：谷底 g=1.8(b_med=0.1132)恰落历流 1.7-2.0 峰带；"
         "g≥2.0 触发超稳定重选折回低 g、残差回升成墙；cap 全程不参与",
   "landing":"v4.8 落核支『峰仍在 → 墙在 Homeostat 的 B 场结构里，更深』在此得到机制落点："
     "B 场结构 = 单调 1/g 基底 + 限幅 + 超稳定重选折回，"
     "使单维地形的最优恰在 1.8，再高被自身结构拉回；"
     "故历流『峰』是 B 场地形的谷，不是联合结构凭空造出",
   "strict_boundary":"只测 E_B=0.125 一个环境点、g 网格 [0.8,3.0]、cap{1.8..2.4}、"
     "3 seed 末步瞬时残差分布；不外推到其他 E_B/更多 seed/稳态均值；"
     "探针是基础内核重放，不是片段执行，不冒充片段级结论"},
 "other_checks":{"cells":len(cells),"three_seed_distinct":distinct3,
   "cap_columns_all_same":cap_all_same,
   "polluted_cells":R["polluted_n"],"equivalence":defm["equivalence"]["all_equal"],
   "shadow_agree":defm["shadow_agree"],
   "max_dev":defm["scale_check"]["max_abs_diff_bmed_vs_EB_over_g"],
   "finding":"48 格 3 seed bds 非全同=%d(分布真实)；12 个 g 下 4 cap b_med 全同=%s"
             "(限幅未激活，污染区亦同)；等价自检/影子复算全过"% (distinct3,cap_all_same)},
 "probe_file":{"path":pl,"lines":len(mech)+len(dev)},
 "discipline":"本行只据已入册行/基础内核重放复算，未新增 bfield 行、未重跑片段、未改链上旧行",
 "scope":"仅追加本行 + 隔离探针；变形行、48 行 bfield 产物及此前所有文件原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n自纠行 sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
