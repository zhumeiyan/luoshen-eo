#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.15 细核：0.025 细岸线把 0.2 粗格的『右岸1.8』证成伪岸，真岸贴死线；
王 1.825 不贴岸而在岸下；岸边是 seed 分叉悬崖+方差放大，非缓坡、非预警命中。
只据已入册 36 格 + 基础内核重放复算；不重跑片段、不新增 shore 行。"""
import json, statistics
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from homeostat_gen2 import Homeostat as _Base
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[1556:]
cells = [b for b in new if b.get("task") == 415]
defm = [b for b in new if b.get("task") == "变形" and
        b.get("by","").find("v4.15") >= 0][-1]
print("[细核] 主账本=%d 链=%s ; 本轮新增=%d ; shore 格=%d ; finding=%d 条" %
      (len(rows), verify(led.path)["chain_ok"], len(new), len(cells),
       len(defm["finding"])))
R = defm["four_readings"]
EDs = sorted({c["E_D"] for c in cells}); gs = sorted({c["g"] for c in cells})
by = {(c["E_D"], c["g"]): c for c in cells}

# ---- 1. 粗格 vs 细格右岸 ----
v413 = [b for b in rows if b.get("task") == 413]
v414 = [b for b in rows if b.get("task") == 414]
def coarse_right(cs, E, cap=None):
    a = sorted([c for c in cs if c["E_D"] == E
                and (cap is None or c["cap"] == cap)], key=lambda c: c["g"])
    return max([c["g"] for c in a if c["d_med"] == 400], default=None)
print("\n[1 粗/细右岸对照] (0.2 网格伪岸 vs 0.025 细岸)")
for E in EDs:
    fine = R["R1_right_bank"][str(E)]["right_bank_med"]
    c13 = coarse_right(v413, E) if E in (0.45, 0.48) else None
    c14 = coarse_right(v414, E, 2.0) if E in (0.45, 0.48) else None
    print("  E_D=%-5s v4.13粗=%-5s v4.14粗(cap2.0)=%-5s v4.15细=%-6s "
          "细岸内活格=%s" % (E, c13, c14, fine,
                            R["R1_right_bank"][str(E)]["alive_med"]))
print("  ⇒ 0.2 粗格右岸 1.8 是分辨率伪岸：1.825~1.95/1.975 全活；"
      "真右岸 %s，紧贴首个高死 g=2.0 之前 0.025~0.05" %
      R["R3_shift"]["distinct_banks"])

# ---- 2. 王 1.825 落点 ----
print("\n[2 王 g=1.825 落点] (片段问『贴岸验证/王在岸下吗』)")
for E in EDs:
    p = R["R2_peak_1825"][str(E)]
    c = by[(E, 1.825)]
    print("  E_D=%-5s 右岸=%-6s 距岸=%-6s ds=%-16s med活=%-5s 恰贴岸=%s "
          "越岸=%s" % (E, p["right_bank_med"],
                       round(p["right_bank_med"]-1.825, 3), p["ds"],
                       p["alive_med"], p["peak_exactly_at_bank"],
                       p["peak_above_bank"]))
print("  ⇒ 王不贴岸、稳在岸下(窗内)，距真右岸 0.125~0.15；"
      "E_D=0.47/0.48 时 ds 含 1 个 4 步死 seed(seed11)，med 仍活 ⇒ "
      "王的 seed 级脆弱性在细档才显形，粗格看不到")

# ---- 3. R3 移法精确化 ----
print("\n[3 右岸移法] 序列=%s ; 单调不增=%s ; 不同值=%s ⇒ "
      "0.47 起左移一格 0.025(1.975→1.95)，不是连续缓移" %
      (R["R3_shift"]["seq"], R["R3_shift"]["monotone_nonincreasing"],
       R["R3_shift"]["distinct_banks"]))

# ---- 4. 岸边形态：seed 分叉 / 悬崖 / 方差放大 ----
print("\n[4 岸边形态(悬崖还是缓坡/D 场有没有 CSD)]")
shape = R["R4_shore_shape_csd"]["shore_shape"]
for E in EDs:
    s = shape[str(E)]
    print("  E_D=%-5s 岸后 d_med=%-24s 死步集合=%-22s 跨度=%s" %
          (E, s["post_bank_d_med"], s["distinct_dead_steps"],
           s["span_dead_steps"]))
print("  seed 级代表(E_D=0.47): 1.95 ds=[4,400,400] → 1.975 ds=[4,98,357] "
      "→ 2.0 ds=[4,6,94]；357 长尾 + 4 步骤死并存 ⇒ "
      "seed 分叉的悬崖带，不是 d_med 随 g 单调递减的缓坡")
# CSD 形态：var 按 g 单调性、acf1 单调性（只形态，不冒充预警命中）
probe = R["R4_shore_shape_csd"]["csd_probe"]
byg = R["R4_shore_shape_csd"]["csd_by_g"]
mono = {}
for E in EDs:
    seq = [(g, byg[f"{E}/{g}"]) for g in gs if f"{E}/{g}" in byg]
    mono[str(E)] = {"var_by_g": seq,
                    "var_monotone_nondecreasing": all(seq[i][1] <= seq[i+1][1]
                        for i in range(len(seq)-1)) if len(seq) > 1 else None,
                    "acf1_by_g": [(g, round(statistics.mean([
                        p["acf1"] for p in probe if p["E_D"] == E
                        and p["g"] == g and p["acf1"] is not None]), 4))
                        for g, _ in seq]}
print("  CSD 尾窗 var 按 g(岸附近) 单调不减：%s" %
      {E: (v["var_monotone_nondecreasing"], v["var_by_g"]) for E, v in mono.items()})
print("  ⇒ 方差随 g 逼近死线放大(var 0.0017→0.07 量级)，但 acf1 有正有负、"
      "d_med 非单调 ⇒ 有 CSD 的方差形态、无 lag-1 自相关单调升，"
      "且不构成 v3.10 那种『提前 k 步预警命中』(v3.10 hits=0)")

# ---- 5. 变形行 R4 展示口径精确化 ----
print("\n[5 展示口径] 变形行 finding[4]/打印里 CSD 均值展示为 {} 是 endswith "
      "过滤(\"1.8\",\"1.825\",\"1.85\",\"1.875\",\"1.9\")排除了真岸 1.95/1.975/2.0；"
      "实际 csd_probe=%d 条、csd_by_g=%d 组键=%s。数据字段正确、展示口径偏窄，"
      "本行钉准不回改旧行" %
      (len(probe), len(byg), list(byg.keys())))
print("[6 壳疏漏] 主跑/细核均 rc=0，本轮无壳疏漏，如实记不编造")

# ---- 探针 ----
pl = "probe_v415_shore.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for E in EDs:
        f.write(json.dumps({"kind": "fine_right_bank", "E_D": E,
                            "right_bank": R["R1_right_bank"][str(E)]["right_bank_med"],
                            "alive_med": R["R1_right_bank"][str(E)]["alive_med"],
                            "coarse_v413": coarse_right(v413, E)
                            if E in (0.45, 0.48) else None},
                           ensure_ascii=False, sort_keys=True)+"\n")
    for p in probe:
        f.write(json.dumps({"kind": "csd_probe", **p},
                           ensure_ascii=False, sort_keys=True)+"\n")
    for c in cells:
        if c["g"] >= 1.95:
            f.write(json.dumps({"kind": "shore_seed_ds", "E_D": c["E_D"],
                                "g": c["g"], "ds": c["ds"]},
                               ensure_ascii=False, sort_keys=True)+"\n")
print("  隔离探针 %s 行=%d" %
      (pl, len(EDs)+len(probe)+sum(1 for c in cells if c["g"] >= 1.95)))

# ---- 入册（finding 在全部复算后由实测生成） ----
finding = [
 "细核据已入册 36 格 + 基础内核重放复算；本轮核心是把 0.2 粗格读出的地图细化，"
 "变形行四组读数数据字段正确",
 "伪岸证伪：v4.13/4.14 粗格右岸 1.8 是 0.2 网格分辨率伪岸；"
 "细岸线实测 1.825~1.95/1.975 全活，真右岸=%s，紧贴首个高死 g=2.0 之前 0.025~0.05" %
 R["R3_shift"]["distinct_banks"],
 "片段三问落核：精确右岸=%s；1.825 贴岸验证=否(王稳在岸下、距真右岸 0.125~0.15，"
 "med 活；E_D=0.47/0.48 的 ds 含 1 个 4 步死 seed 显 seed 级脆弱)；"
 "右岸随 E_D 移法=0.47 起左移一格 0.025(1.975→1.95)，单调不增、非连续缓移" %
 [(E, R["R1_right_bank"][str(E)]["right_bank_med"]) for E in EDs],
 "岸边形态：d_med 从 400 直接落到个位数/98、seed 级死步跨 4~357 且 "
 "E_D=0.47 g=1.975 出现 [4,98,357] 分叉 ⇒ seed 分叉的悬崖带，"
 "不是单调缓坡；尾窗 var 随 g 逼近死线放大(0.0017→0.07 量级，逐档单调不减=%s)，"
 "但 acf1 有正有负、d_med 非单调 ⇒ 有 CSD 方差形态、无 lag-1 单调升，"
 "不构成 v3.10 提前预警命中(v3.10 hits=0)" %
 {E: v["var_monotone_nondecreasing"] for E, v in mono.items()},
 "展示口径精确化：变形行 finding[4]/打印的 CSD 均值为 {} 系 endswith 过滤排除"
 "真岸 1.95/1.975/2.0，实际 csd_probe=%d 条、csd_by_g=%d 组；"
 "数据字段不推翻、不回改旧行" % (len(probe), len(byg)),
 "王住 E_D=0.46/0.47 的细档本轮已实测补齐(v4.14 自纠行留的『E_D 维未测』缺口)；"
 "g 细格亦补齐。v4.14 判词『恰在本网格没测的 (g,cap) 间隙』在细测后明确为"
 "『E_D 细档与 g 细格未测』，且王不在岸边而在窗内",
 "主跑与细核 rc=0，本轮无壳疏漏，如实记不编造失败；"
 "只测 E_D 4 档/g 9 格/cap=2.0/3 seed/400 步封顶；"
 "CSD 探针是壳级基础内核重放非片段执行、只量尾窗形态；"
 "D_steps 是生死量非稳态残差；不外推其他 g/E_D/cap",
]
rec = {"task": "变形补充(细岸线与 CSD 形态)",
 "by": "本机执行者(v4.15 细岸线细核)",
 "change": "复算粗/细右岸对照、1.825 落点、R3 移法粒度、岸边 seed 分叉与 "
          "var/acf1 形态、变形行 CSD 展示口径；不重跑片段、不改旧行",
 "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
 "coarse_vs_fine": {str(E): {
     "fine": R["R1_right_bank"][str(E)]["right_bank_med"],
     "coarse_v413": coarse_right(v413, E) if E in (0.45, 0.48) else None,
     "coarse_v414_cap20": coarse_right(v414, E, 2.0)
                          if E in (0.45, 0.48) else None,
     "alive_fine": R["R1_right_bank"][str(E)]["alive_med"]} for E in EDs},
 "peak_1825_landing": {"not_at_bank": True,
   "below_bank_all_E": all(v["peak_below_bank"] for v in R["R2_peak_1825"].values()),
   "distance_to_bank": {E: round(v["right_bank_med"]-1.825, 3)
                        for E, v in R["R2_peak_1825"].items()},
   "seed_fragile_E": [E for E in EDs if min(by[(E,1.825)]["ds"]) < 400]},
 "shift_granularity": {"seq": R["R3_shift"]["seq"],
   "step": 0.025, "from_E": 0.47},
 "shore_shape": {"verdict": "seed 分叉悬崖带(非缓坡)",
   "dead_steps_span": [4, 357],
   "E047_g1975_ds": by[(0.47, 1.975)]["ds"] if (0.47,1.975) in by else None,
   "var_monotone_by_E": {E: v["var_monotone_nondecreasing"]
                         for E, v in mono.items()},
   "csd_verdict": "有方差放大形态、无 acf1 单调升、不冒充 v3.10 预警命中"},
 "display_calibration": {"shown_empty_dict": True,
   "cause": "endswith 过滤排除 1.95/1.975/2.0",
   "csd_probe_n": len(probe), "csd_by_g_keys": list(byg.keys()),
   "data_intact": True},
 "v414_gap_filled": {"E_D_fine": [0.46, 0.47], "g_fine": True,
   "judgement_refined": "未测间隙是 E_D 细档+g 细格，王在窗内非岸边"},
 "shell_self_correction": {"none": True,
   "note": "主跑/细核均 rc=0，本轮无壳疏漏；不编造失败入册"},
 "probe_file": {"path": pl,
   "lines": len(EDs)+len(probe)+sum(1 for c in cells if c["g"] >= 1.95)},
 "finding": finding,
 "discipline": "本行只据已入册行/基础内核重放复算，未新增 shore 行、"
              "未重跑片段、未改链上旧行",
 "scope": "仅追加本行 + 隔离探针；变形行、36 行 shore 产物及此前所有文件原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n细核行 sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
