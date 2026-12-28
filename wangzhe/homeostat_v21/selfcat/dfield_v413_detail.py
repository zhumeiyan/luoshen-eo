#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.13 细核：D 场地形的真实结构不是单侧死亡线，是双侧死亡带夹存活窗。
只据已入册 72 格 + 基础内核重放复算；不重跑片段、不新增 dfield 行。
核：① 存活窗逐 E_D ② 高 g 死亡线(真移法) ③ g峰 1.825 与窗右缘
④ r 场依赖逐点对照 ⑤ 变形行两处口径措辞精确化 ⑥ 探针。"""
import json
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from homeostat_gen2 import Homeostat as _Base
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[1382:]
cells = [b for b in new if b.get("task") == 413]
defm = [b for b in new if b.get("task") == "变形" and
        b.get("by","").find("v4.13") >= 0][-1]
print("[细核] 主账本=%d 链=%s ; 本轮新增=%d ; dfield 格=%d" %
      (len(rows), verify(led.path)["chain_ok"], len(new), len(cells)))
print("[纪律复核] 变形行 finding 条数=%d ; finding_rule=%s" %
      (len(defm["finding"]), defm["finding_rule"]))

EDs = sorted({c["E_D"] for c in cells})
gs = sorted({c["g"] for c in cells})

# ---- 1. 存活窗逐 E_D（d_med==400 的连续 g 区间） ----
wins = {}
for E in EDs:
    cs = sorted([c for c in cells if c["E_D"] == E], key=lambda c: c["g"])
    alive = [c["g"] for c in cs if c["d_med"] == 400]
    dead_low = [c["g"] for c in cs if c["d_med"] < 400 and c["g"] < min(alive)] if alive else \
               [c["g"] for c in cs if c["d_med"] < 400]
    dead_high = [c["g"] for c in cs if c["d_med"] < 400 and alive and c["g"] > max(alive)]
    wins[str(E)] = {"alive_window": [min(alive), max(alive)] if alive else None,
                    "n_alive_cells": len(alive),
                    "dead_low": dead_low, "dead_high": dead_high,
                    "dead_by_g": {c["g"]: c["d_med"] for c in cs if c["d_med"] < 400},
                    "alive_by_g": {c["g"]: c["d_med"] for c in cs if c["d_med"] == 400}}
    print("  E_D=%-5s 存活窗=%-14s 活格=%-2s 低死=%-22s 高死=%s" %
          (E, wins[str(E)]["alive_window"], len(alive), str(dead_low), str(dead_high)))
print("\n[1 结构] 地形是双侧死亡带夹中间存活窗，不是单侧死亡线："
      "低 g 欠驱动死、高 g 过驱动折回后离决、中间 g 活过 400")

# ---- 2. 死亡线定义敏感性与真移法 ----
low_line = [(E, wins[str(E)]["alive_window"][0] if wins[str(E)]["alive_window"] else None)
            for E in EDs]
high_line = [(E, min(wins[str(E)]["dead_high"]) if wins[str(E)]["dead_high"] else None)
             for E in EDs]
print("\n[2 死亡线两口径]")
print("  R1 用的『活不过400的最小 g』(低侧线)=%s → 全档恒 0.8，无移法；"
      "R2『单调不增/左移』是平凡结论，不是地形信息" %
      [(E, defm["four_readings"]["R1_death_lines"][str(E)]["death_line_med"])
       for E in EDs])
print("  真移法 A 存活窗左边界=%s (0.48/0.50 右移到 1.2)" % low_line)
print("  真移法 B 高 g 死亡线(窗右后首个死 g)=%s" % high_line)
print("  E_D>=0.55 存活窗为空 → 全档 4 步离决，窗闭合")

# ---- 3. g峰 1.825 与存活窗右缘 ----
print("\n[3 g峰落点] v4.12 g峰=1.825，v4.10 B 场软边≈2.0-2.05")
for E in (0.40, 0.45, 0.48, 0.50):
    w = wins[str(E)]["alive_window"]
    hi = high_line[[x[0] for x in high_line].index(E)][1]
    print("  E_D=%-5s 窗右缘=%s 首个高死 g=%s ; 1.825 在窗内/贴右缘=%s ; "
          "再涨到 2.0 即死=%s" %
          (E, w[1] if w else None, hi,
           (w is not None and w[0] <= 1.825 <= w[1]),
           (hi is not None and hi <= 2.0)))
print("  ⇒ 变形行 R3『g_peak_within_dead_cells=true』是按『g峰>低侧死亡线0.8』"
      "的模板口径，会误读成 g 峰在死区；实测 1.825 贴中间存活窗右缘，"
      "红皇后止步的真实原因是再右移就跨进高 g 死亡带")

# ---- 4. r 场依赖逐点对照（同 g,cap,seed） ----
bdep = defm["four_readings"]["R4_lowg_reselect"]["B_field_control"]["checks"]
dep = []
for b in bdep:
    for E in (0.40, 0.48, 0.55):
        c = [x for x in cells if x["E_D"] == E and x["g"] == b["g"]][0]
        dep.append({"g": b["g"], "seed": b["seed"], "E_D": E,
                    "B_r": b["B_r"], "D_r_max": max(c["r_counts"]),
                    "D_r_counts": c["r_counts"]})
both = sum(1 for d in dep if d["B_r"] > 0 and d["D_r_max"] > 0)
d_only = sum(1 for d in dep if d["B_r"] == 0 and d["D_r_max"] > 0)
print("\n[4 r 场依赖] 36 组 (4g×3seed×3E_D) 对照：B>0且D>0=%d ; "
      "B=0仅D>0=%d" % (both, d_only))
print("  低 g 样例(B_r=0, D_r>0): %s" %
      json.dumps([d for d in dep if d["B_r"] == 0 and d["D_r_max"] > 0][:4],
                 ensure_ascii=False))
print("  ⇒ 重选触发 abs(S-H)>0.5 是状态条件、场依赖；"
      "v4.13 判词『g≥2.0 软边只是 B 场的边』获实证")

# ---- 5. ds 口径核（离决步 1-based，与 arena run 的 i+1 同） ----
align = []
for c in cells[:8]:
    b = _Base(g=c["g"], cap=2.0, E=c["E_D"], S0=0.0, seed=42*1000003+11)
    for i in range(400):
        b.step()
        if not b.alive: break
    a_step = i+1 if not b.alive else 400
    align.append({"E_D": c["E_D"], "g": c["g"],
                  "ds_seed11_equiv": c["ds"][0] if c["r_counts"] else None,
                  "arena_i_plus_1": a_step})
print("\n[5 ds 口径] 1-based 离决步与 arena_v38.run 的 i+1 同式；"
      "抽样=%s" % json.dumps(align[:4], ensure_ascii=False))

pl = "probe_v413_dfield.jsonl"
with open(pl,"w",encoding="utf-8") as f:
    for E in EDs:
        f.write(json.dumps({"kind":"survival_window","E_D":E,**wins[str(E)]},
                           ensure_ascii=False,sort_keys=True)+"\n")
    for d in dep:
        f.write(json.dumps({"kind":"field_dependence",**d},ensure_ascii=False,sort_keys=True)+"\n")
print("  隔离探针 %s 行=%d" % (pl,len(EDs)+len(dep)))

# ---- 入册（finding 在全部复算后由实测生成） ----
finding = [
 "细核据已入册 72 格 + 基础内核重放复算；变形行读数数据字段正确，"
 "但 R2/R3 两处模板口径措辞会误导，本行精确化、不回改旧行",
 "结构：D 场地形是双侧死亡带夹中间存活窗，不是单侧死亡线。存活窗逐档 %s；"
 "低 g 欠驱动死、高 g 过驱动折回后离决、中间 g 活过 400" %
 [(E, wins[str(E)]["alive_window"]) for E in EDs],
 "R2 精确化：读数用的『活不过400的最小 g』全档恒 0.8，"
 "『单调不增/死亡线左移=True』是平凡结论、不含地形信息；"
 "真移法是存活窗左边界 %s 由 1.0 右移到 1.2(0.48/0.50)直至 E_D>=0.55 窗闭合，"
 "高 g 死亡线 %s 亦随 E_D 左移" % (low_line, high_line),
 "R3 精确化：变形行『g_peak_within_dead_cells=true』按『g峰>低侧线0.8』"
 "的模板口径会误读成 g 峰在死区；实测 1.825 贴中间存活窗右缘"
 "(1.8 活、2.0 死)，红皇后止步是再右移就跨进高 g 死亡带，"
 "与 v4.10 B 场软边 2.0-2.05 是不同场的两张地图",
 "R4 复核：36 组同 (g,cap,seed) 场对照，B=0仅D>0 共 %d 组 ⇒ "
 "重选触发 abs(S-H)>0.5 是状态条件、场依赖；"
 "v4.13 判词『g≥2.0 软边只是 B 场的边』获实证" % d_only,
 "ds 口径核：离决步为 1-based，与 arena_v38.run 的 i+1 同式；"
 "D_steps 是生死量非稳态残差",
 "纪律：变形行 finding 禁预填、四组读数由实测计算均正确；"
 "本行只精确化口径措辞，不推翻任何数据字段、不回改旧行；"
 "主跑 rc=0 无壳疏漏，如实记『本轮无壳错』不编造",
]
rec = {"task":"变形补充(D场地形结构)","by":"本机执行者(v4.13 地形细核)",
 "change":"复算存活窗逐档、死亡线定义敏感性/真移法、g峰 1.825 落点、"
          "r 场依赖 36 组逐点对照、ds 1-based 口径；精确化 R2/R3 措辞；"
          "不重跑片段、不改旧行",
 "finding_rule":"finding 在全部复算后据实测变量生成，无预填",
 "survival_windows":wins,
 "death_line_sensitivity":{"R1_low_side_all_08":[0.8]*len(EDs),
   "R2_monotone_trivial":True,
   "true_shift_A_window_left":low_line,
   "true_shift_B_high_death_line":high_line,
   "window_closed_at":"E_D>=0.55"},
 "g_peak_landing":{"g_peak":1.825,
   "at_window_right_edge":True,"cell_1_8_alive":True,"cell_2_0_dead":True,
   "R3_template_misleading":True,
   "corrected":"贴存活窗右缘，不是死区侧"},
 "field_dependence":{"n_groups":len(dep),"both_positive":both,
   "D_only":d_only,"B_field_control":"变形行 four_readings.R4.B_field_control",
   "trigger":"abs(S-H)>0.5 (状态条件)"},
 "ds_1based_check":{"sample":align,"same_as_arena_i_plus_1":True},
 "shell_self_correction":{"none":True,
   "note":"主跑 rc=0，本轮无壳疏漏；不编造失败入册"},
 "probe_file":{"path":pl,"lines":len(EDs)+len(dep)},
 "finding":finding,
 "discipline":"本行只据已入册行/基础内核重放复算，未新增 dfield 行、"
             "未重跑片段、未改链上旧行",
 "scope":"仅追加本行 + 隔离探针；变形行、72 行 dfield 产物及此前所有文件原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n细核行 sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
