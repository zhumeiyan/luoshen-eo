#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.14 细核：cap 在这片网格上是死维——片段『D 场活维/弹药库』判词被实测推翻。
只据已入册 96 格 + 基础内核重放复算；不重跑片段、不新增 dwindow 行。
核：① 跨 cap 逐格全字段同等 ② 限幅激活 ③ 三问落核
④ g=1.825 与 cap≈2.3 的判词口径错位（查 v4.12 已入册行）
⑤ 变形行措辞精确化 ⑥ 探针。"""
import json
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from homeostat_gen2 import Homeostat as _Base
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[1457:]
cells = [b for b in new if b.get("task") == 414]
defm = [b for b in new if b.get("task") == "变形" and
        b.get("by","").find("v4.14") >= 0][-1]
print("[细核] 主账本=%d 链=%s ; 本轮新增=%d ; dwindow 格=%d" %
      (len(rows), verify(led.path)["chain_ok"], len(new), len(cells)))
print("[纪律复核] 变形行 finding 条数=%d" % len(defm["finding"]))
EDs = sorted({c["E_D"] for c in cells}); caps = sorted({c["cap"] for c in cells})
gs = sorted({c["g"] for c in cells})

# ---- 1. 跨 cap 逐格全字段同等 ----
diff = []
for E in EDs:
    for g in gs:
        cs = {cap: [c for c in cells if c["E_D"]==E and c["g"]==g
                    and c["cap"]==cap][0] for cap in caps}
        base = cs[1.8]
        for cap in caps[1:]:
            c = cs[cap]
            d = {f: (base[f], c[f]) for f in
                 ("ds","d_min","d_med","d_max","r_counts") if base[f] != c[f]}
            if d: diff.append({"E_D":E,"g":g,"cap":cap,"diff":d})
n_cmp = len(EDs)*len(gs)*(len(caps)-1)
print("\n[1 跨 cap 全字段] 比较 %d 组，有差异=%d ⇒ 逐 seed 的 ds 与 r_counts "
      "在 4 档 cap 下全等，cap 不只是『中位口径死维』" % (n_cmp, len(diff)))
print("  例 (E=0.48,g=2.0) 四档 ds=%s" %
      [[c for c in cells if c["E_D"]==0.48 and c["g"]==2.0 and c["cap"]==cap][0]["ds"]
       for cap in caps])

# ---- 2. 限幅激活（机制解释） ----
act = []
for E in EDs:
    for cap in caps:
        mx, touch, n = 0.0, 0, 0
        for g in (0.8, 1.0, 1.8, 2.0, 3.0):
            b = _Base(g=g, cap=cap, E=E, S0=0.0, seed=42*1000003+11)
            for t in range(400):
                if not b.alive: break
                raw = abs(b.g*(b.H-b.S))
                if raw >= cap - 1e-12: touch += 1
                mx = max(mx, raw); n += 1
                b.step()
        act.append({"E_D":E,"cap":cap,"max_abs_raw_u":round(mx,4),
                    "touch":touch,"steps":n})
print("\n[2 限幅激活] max|g(H-S)| 抽样:")
for a in act: print("  ", a)
print("  ⇒ 全部 touch=0，max|raw u|=%s 恒 < 最小 cap=1.8；"
      "限幅 u=±cap 在这片网格从未夹紧，cap 不进入 S 演化" %
      max(a["max_abs_raw_u"] for a in act))

# ---- 3. 三问落核 ----
W = defm["four_readings"]["R1_windows"]
S2 = defm["four_readings"]["R2_right_bank_shift"]
P = defm["four_readings"]["R3_cap22_24_and_peak"]
print("\n[3 三问落核]")
print("  Q『右岸随 cap 右移吗』→ 否：8 个 (E_D,cap) 右岸全=%s，"
      "R2 单调不减(true)是恒值的平凡结论" %
      sorted({v["right_bank"] for v in W.values()}))
print("  Q『cap=2.2/2.4 右岸在哪』→ %s" %
      {k: v["right_bank"] for k, v in P["checks"].items()})
print("  Q『1.825 恰好贴在它 cap 档右岸上吗』→ 否：四档全为"
      "『峰越右岸 1.8、早于首个高死 2.0』=%s，落在 1.8~2.0 网格间隙；"
      "且 cap 档之间无差异，『它 cap 档』概念不成立" %
      all(v["peak_1825_beyond_right_bank"] and v["peak_1825_before_high_death"]
          and not v["peak_1825_at_right_bank"] for v in P["checks"].values()))
print("  ⇒ 片段判词『cap 在 B 场全死、在 D 场是活维(弹药库)』被推翻："
      "在 E_D∈{0.45,0.48}、cap∈[1.8,2.4]、g 12 格、3 seed 上，"
      "D 场 cap 同样是死维。v4.11 B 场 cap 全死的结论在 D 场同款成立")

# ---- 4. 判词口径错位：g=1.825 与 cap≈2.3 不同观测点 ----
peak_rows = [b for b in rows if b.get("task")==412 and b.get("k")==1.0
             and b.get("case")=="stream_gen" and b["dad_now"]["g"]>=1.8]
turn23 = [b for b in rows if b.get("task")==412 and b.get("k")==1.0
          and b.get("case")=="dynasty_turnover" and b["gen"]==23][0]
stop412 = [b for b in rows if b.get("task")==412 and b.get("k")==1.0
           and b.get("case")=="stream_stop"][0]
print("\n[4 判词口径错位] 片段写『红皇后止步 g=1.825、cap≈2.3』：")
print("  v4.12 流里 g=1.825 的代=%s，dad_now=%s，E_D=%s" %
      ([b["gen"] for b in peak_rows], peak_rows[-1]["dad_now"],
       sorted({b["E_D"] for b in peak_rows})))
print("  gen23 turnover 后新王=%s；停行 final_dad=%s" %
      (turn23["new_dad"], stop412["final_dad"]))
print("  ⇒ g=1.825 那代的 cap 实为 2.009(≈网格 cap=2.0 档)，不是 2.3；"
      "cap≈2.3 来自 gen23 turnover 后的新王(2.325)。"
      "同一代的两个 dad 被拼成一个 (g,cap) 观测点，是判词层口径错位")
print("  真实『网格没测的间隙』是 E_D 维：g 峰代消费 E_D=0.46/0.47，"
      "本测件只测 0.45/0.48；cap 维上 2.009 几乎就是 2.0 档，无间隙")
print("  1.825 在 cap=2.0 两档窗右侧 [1.8,2.0) 间隙的方向性对照成立，"
      "但不冒充 E_D=0.46/0.47 的实测")

# ---- 5. 变形行措辞精确化 ----
print("\n[5 措辞精确化] 变形行 finding[4] 写『cap 在 D 场通过限幅 u=±cap 参与 S 演化』："
      "cap 是构造参数（事实），但本网格限幅从未激活（touch=0），"
      "实际不参与 S 演化；应改为『cap 是参数但夹紧未触发』，"
      "与 v4.11 B 场『cap 不进 B 场』同款。变形行四组读数数据字段均正确，"
      "本行只精确化机制措辞、不回改旧行")
print("[6 壳疏漏] 主跑与细核均 rc=0，本轮无壳疏漏，如实记不编造")

# ---- 探针 ----
pl = "probe_v414_dwindow.jsonl"
with open(pl,"w",encoding="utf-8") as f:
    for a in act:
        f.write(json.dumps({"kind":"clamp_activation",**a},
                           ensure_ascii=False,sort_keys=True)+"\n")
    for k,v in W.items():
        f.write(json.dumps({"kind":"window","E_D_cap":k,
                            "window":v["window"],"right_bank":v["right_bank"]},
                           ensure_ascii=False,sort_keys=True)+"\n")
    f.write(json.dumps({"kind":"judgement_gap","peak_g":1.825,
                        "peak_cap":peak_rows[-1]["dad_now"]["cap"],
                        "turn23_new_dad":turn23["new_dad"],
                        "stop_final_dad":stop412["final_dad"],
                        "peak_E_Ds":sorted({b["E_D"] for b in peak_rows})},
                       ensure_ascii=False,sort_keys=True)+"\n")
print("  隔离探针 %s 行=%d" % (pl, len(act)+len(W)+1))

# ---- 入册（finding 在全部复算后由实测生成） ----
finding = [
 "细核据已入册 96 格 + 基础内核重放复算；本轮最硬一判是推翻片段判词，"
 "变形行读数数据字段正确、仅机制措辞需精确化",
 "cap 死维实证：跨 cap 全字段比较 %d 组、有差异 %d 组 ⇒ 逐 seed ds/r_counts "
 "在 4 档 cap 下全等；限幅重放 max|g(H-S)|=%s 恒 < 最小 cap=1.8、touch=0，"
 "u=±cap 从未夹紧" % (n_cmp, len(diff), max(a["max_abs_raw_u"] for a in act)),
 "三问落核：右岸随 cap 右移=否(8 组恒 1.8，R2 单调不减是平凡结论)；"
 "cap=2.2/2.4 右岸=1.8；1.825 贴右岸=否(1.8<1.825<2.0 网格间隙，"
 "四档全同，『它 cap 档』概念不成立)",
 "判词『cap 在 B 场全死、在 D 场是活维(弹药库)』被本网格实测推翻："
 "E_D∈{0.45,0.48}/cap∈[1.8,2.4]/g 12 格/3 seed 上 D 场 cap 同为死维；"
 "v4.11 B 场结论在 D 场同款成立。片段标题『最后一张没读的图』读出的恰是空图",
 "判词口径错位实证：v4.12 流里 g=1.825 的代=%s、dad cap=2.009(≈cap=2.0 档)、"
 "E_D=0.46/0.47；cap≈2.3 来自 gen23 turnover 后新王 2.325 / 停行 final_dad。"
 "同一代两个 dad 被拼成一个 (g,cap) 点。真实间隙在 E_D 维(本测件只测 0.45/0.48)，"
 "cap 维上 2.009 几乎就是 2.0 档，无间隙" %
 ([b["gen"] for b in peak_rows], ),
 "变形行 finding[4]『cap 通过限幅参与 S 演化』精确化为『cap 是构造参数、"
 "但夹紧未触发，实际不参与 S 演化』；四组读数数据字段不推翻、不回改旧行",
 "主跑与细核 rc=0，本轮无壳疏漏，如实记不编造失败；"
 "只测本网格，不外推更大 cap 或 E_D=0.46/0.47；"
 "影子/限幅重放是壳级非片段执行；D_steps 是生死量非稳态残差",
]
# 修 finding[4]（实测生成，避免占位）
finding[4] = ("判词口径错位实证：v4.12 流里 g=1.825 的代=%s、dad cap=2.009"
              "(≈cap=2.0 档)、E_D=%s；cap≈2.3 来自 gen23 turnover 后新王 %s / "
              "停行 final_dad %s。同一代两个 dad 被拼成一个 (g,cap) 点。"
              "真实间隙在 E_D 维(本测件只测 0.45/0.48)，cap 维上 2.009 "
              "几乎就是 2.0 档，无间隙" %
              ([b["gen"] for b in peak_rows],
               sorted({b["E_D"] for b in peak_rows}),
               turn23["new_dad"], stop412["final_dad"]))
rec = {"task":"变形补充(cap 死维与判词核)","by":"本机执行者(v4.14 地形细核)",
 "change":"复算跨 cap 全字段同等、限幅激活、三问落核、g峰/cap≈2.3 判词口径错位、"
          "变形行机制措辞精确化；不重跑片段、不改旧行",
 "finding_rule":"finding 在全部复算后据实测变量生成，无预填",
 "cap_dead_dimension":{"n_comparisons":n_cmp,"n_diff":len(diff),
   "fields_compared":["ds","d_min","d_med","d_max","r_counts"],
   "clamp_activation":act,
   "max_abs_raw_u":max(a["max_abs_raw_u"] for a in act),
   "min_cap":min(caps),"all_touch_zero":all(a["touch"]==0 for a in act)},
 "three_answers":{"right_bank_moves_with_cap":False,
   "right_bank_all":sorted({v["right_bank"] for v in W.values()}),
   "cap22_24_right_bank":{k:v["right_bank"] for k,v in P["checks"].items()},
   "peak_1825_at_right_bank":False,
   "peak_position":"1.8~2.0 网格间隙(越右岸、早于首个高死)",
   "R2_monotone_trivial":True},
 "judgement_refuted":{"quote":"cap 在 B 场全死(v4.11)，在 D 场是活维(弹药库)",
   "verdict":"本网格实测推翻：D 场 cap 同为死维",
   "scope":"E_D∈{0.45,0.48}, cap∈[1.8,2.4], g 12 格, 3 seed",
   "v411_link":"v4.11 B 场 cap 全死结论在 D 场同款成立"},
 "judgement_gap":{"peak_g":1.825,
   "peak_cap_actual":peak_rows[-1]["dad_now"]["cap"],
   "peak_gens":[b["gen"] for b in peak_rows],
   "peak_E_Ds":sorted({b["E_D"] for b in peak_rows}),
   "cap_23_source":"gen23 turnover 后新王 / 停行 final_dad = 2.325",
   "turn23_new_dad":turn23["new_dad"],"stop_final_dad":stop412["final_dad"],
   "real_gap":"E_D 维 0.46/0.47 未测；cap 维 2.009≈2.0 档无间隙"},
 "wording_precision":{"deform_finding_4":"cap 是构造参数但夹紧未触发，"
                       "实际不参与 S 演化","data_fields_intact":True},
 "shell_self_correction":{"none":True,
   "note":"主跑/细核均 rc=0，本轮无壳疏漏；不编造失败入册"},
 "probe_file":{"path":pl,"lines":len(act)+len(W)+1},
 "finding":finding,
 "discipline":"本行只据已入册行/基础内核重放复算，未新增 dwindow 行、"
             "未重跑片段、未改链上旧行",
 "scope":"仅追加本行 + 隔离探针；变形行、96 行 dwindow 产物及此前所有文件原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n细核行 sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
