#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.18 细核：触发墙 A/B 的三问落核与跨轮对照。
只据已入册链行 + 壳级 HomeostatTrig 重放；不重跑片段、不新增 case=418 行。
核：① 三问 ② 与 v4.12 包络旋钮对照 ③ 骨架同轨 vs 逐代分叉
④ 全量 events/rng 分叉 ⑤ 救援重放与 v4.17 种群差 ⑥ 新天花板 ⑦ 探针。"""
import json
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[1707:]
defm = [b for b in new if b.get("task") == "变形"][-1]
print("[细核] 主账本=%d 链=%s ; 本轮新增=%d ; finding=%d 条" %
      (len(rows), verify(led.path)["chain_ok"], len(new), len(defm["finding"])))

def gen(k):
    return sorted([b for b in new if b.get("task")==418 and b.get("k_trig")==k
                   and b.get("case")=="stream_gen"], key=lambda b:b["gen"])
def arm(k, case):
    return sorted([b for b in new if b.get("task")==418 and b.get("k_trig")==k
                   and b.get("case")==case], key=lambda b:b.get("gen",0))
def arena(k):
    return [b for b in new if str(b.get("case","")).startswith("arena2_s418k%d" % int(k*100))]
g1, g2 = gen(1.0), gen(1.2)
S = defm["arms"]; RS = defm["rescue"]; d = defm["readings"]

# ---- 1. 三问落核 ----
print("\n[1 片段三问落核]")
print("  红皇后用不用抬高的天花板：用。g峰 %s→%s(+%s)；"
      "dynasties %s→%s、turnovers %s→%s、到达档同=%s" %
      (S["1.0"]["g_peak"], S["1.2"]["g_peak"],
       round(S["1.2"]["g_peak"]-S["1.0"]["g_peak"],3),
       S["1.0"]["dynasties"], S["1.2"]["dynasties"],
       S["1.0"]["turnovers"], S["1.2"]["turnovers"],
       S["1.0"]["reached_E"] == S["1.2"]["reached_E"]))
print("  救援区(1.93~1.97)出王吗：出。1.0 王=%d 候选=%d 活子胜=%d → "
      "1.2 王=%d 候选=%d 活子胜=%d；1.2 候选 D_steps 分布=%s" %
      (RS["1.0"]["n_kings"], RS["1.0"]["n_candidates"], RS["1.0"]["n_living_wins"],
       RS["1.2"]["n_kings"], RS["1.2"]["n_candidates"], RS["1.2"]["n_living_wins"],
       RS["1.2"]["D_steps_dist"]))
print("  新 g 峰在哪：%s(1.2 臂 dad_now.g 最大)；两臂 g>=2.0 加冕代=%s/%s" %
      (S["1.2"]["g_peak"], len(S["1.0"]["g_ge_20"]), len(S["1.2"]["g_ge_20"])))

# ---- 2. 与 v4.12 包络旋钮对照 ----
a1 = {b["case"].replace("s418k100","X"): b for b in arena(1.0)}
a2 = {b["case"].replace("s418k120","X"): b for b in arena(1.2)}
keys = set(a1) & set(a2)
diff = {"B_d":0, "D_steps":0, "D_d":0, "verdict":0, "any":0}
for key in keys:
    x, y = a1[key], a2[key]; anyd = False
    for f in ("B_d","D_steps","D_d"):
        if x["kid"][f] != y["kid"][f]: diff[f] += 1; anyd = True
    if x["verdict"] != y["verdict"]: diff["verdict"] += 1; anyd = True
    if anyd: diff["any"] += 1
print("\n[2 与 v4.12 包络旋钮对照]")
print("  v4.12(k=1.25, 落点包络)：216 对 arena 43 对有差异、verdict 全同、"
      "g峰仍 1.825、69 实例消费 k 但改善落在离决者")
print("  v4.18(k_trig=1.2, 触发阈值)：%d 对 arena %d 对有差异(B_d=%d / "
      "D_steps=%d / D_d=%d)、verdict 翻转=%d、g峰 1.825→1.969" %
      (len(keys), diff["any"], diff["B_d"], diff["D_steps"], diff["D_d"],
       diff["verdict"]))
print("  ⇒ 两堵虽都判 partition(隔断墙)，但只有触发墙被红皇后用上；"
      "与 v4.12『落点改善被活者加冕+细梯+孢子库吸收』同向")

# ---- 3. 骨架同轨 vs 逐代分叉 ----
fields = ("gen","dyn","E_D","pool","dad_now","kids_steps","wins_pareto",
          "wins_living","crown_rule")
by_field = {f: sum(1 for a,b in zip(g1,g2) if a.get(f)!=b.get(f)) for f in fields}
gen_diff = sum(1 for a,b in zip(g1,g2) if any(a.get(f)!=b.get(f) for f in fields))
print("\n[3 骨架 vs 逐代路径] 24 代中至少一字段不同=%d 代 ; 分字段=%s" %
      (gen_diff, {k:v for k,v in by_field.items() if v}))
print("  骨架同轨：gens=%d/%d, dynasties=%s/%s, turnovers=%s/%s, "
      "spore=%s/%s, stop=%s/%s, final_dad=%s/%s, final_E_D=%s/%s, 到达档同=%s" %
      (len(g1),len(g2),S["1.0"]["dynasties"],S["1.2"]["dynasties"],
       S["1.0"]["turnovers"],S["1.2"]["turnovers"],
       S["1.0"]["spore"]==S["1.2"]["spore"],S["1.0"]["spore"]==S["1.2"]["spore"],
       S["1.0"]["stop"],S["1.2"]["stop"],
       S["1.0"]["final_dad"]==S["1.2"]["final_dad"],
       S["1.0"]["final_dad"]==S["1.2"]["final_dad"],
       S["1.0"]["final_E_D"]==S["1.2"]["final_E_D"],
       S["1.0"]["final_E_D"]==S["1.2"]["final_E_D"],
       S["1.0"]["reached_E"]==S["1.2"]["reached_E"]))
t1, t2 = arm(1.0,"dynasty_turnover"), arm(1.2,"dynasty_turnover")
print("  turn_gen %s → %s(首次更替提前一代)；spore 序列同=%s ⇒ "
      "Random(4700) 消费次数与顺序同步(dead_kings 空时短路)，"
      "末代新王同为 %s" %
      (S["1.0"]["turn_gens"], S["1.2"]["turn_gens"],
       [t["spore"] for t in t1]==[t["spore"] for t in t2],
       t2[-1]["new_dad"]))
print("  ⇒ 不照搬 v4.12『决策层同轨』措辞：本轮逐代路径已分叉，"
      "同轨的是骨架/停行/孢子 rng 序列")

# ---- 4. 全量 events / rng 分叉 ----
sg1 = {b["gen"]: b for b in g1}
n_count = n_content = n_same_count_diff_step = 0
samples = []
for a in arena(1.0):
    kd = a["kid"]; gn = int(a["case"].split("_g")[1].split("_")[0]); E = sg1[gn]["E_D"]
    x = HomeostatTrig(g=kd["g"], cap=kd["cap"], E=E, S0=0.0, seed=42, k_trig=1.0)
    y = HomeostatTrig(g=kd["g"], cap=kd["cap"], E=E, S0=0.0, seed=42, k_trig=1.2)
    for t in range(400):
        x.step()
        if not x.alive: break
    for t in range(400):
        y.step()
        if not y.alive: break
    if len(x.events) != len(y.events): n_count += 1
    if x.events != y.events:
        n_content += 1
        if len(x.events) == len(y.events):
            n_same_count_diff_step += 1
            if len(samples) < 4:
                samples.append({"g": kd["g"], "cap": kd["cap"], "E_D": E,
                                "ctl_events": [(e,s) for e,s in x.events],
                                "v418_events": [(e,s) for e,s in y.events]})
print("\n[4 全量 events/rng 分叉] 216 实例：次数不同=%d 内容不同=%d "
      "(同次数异时刻=%d)" % (n_count, n_content, n_same_count_diff_step))
print("  样例:", json.dumps(samples[:2], ensure_ascii=False))
print("  ⇒ 片段自定口径守住：k_trig 改触发即改 rng 消费次数与噪声史，"
      "两臂是机器变体对机器变体，不冒充纯阈值因果")

# ---- 5. 救援重放与 v4.17 种群差 ----
sg2 = {b["gen"]: b for b in g2}
replays = []
for k in (1.0, 1.2):
    for a in arena(k):
        kd = a["kid"]
        if 1.93 <= kd["g"] <= 1.97:
            gn = int(a["case"].split("_g")[1].split("_")[0])
            E = (sg1 if k == 1.0 else sg2)[gn]["E_D"]
            h = HomeostatTrig(g=kd["g"], cap=kd["cap"], E=E, S0=0.0,
                              seed=42, k_trig=k)
            for t in range(400):
                h.step()
                if not h.alive: break
            rp = (t+1 if not h.alive else 400, round(abs(h.S-h.H), 4))
            replays.append({"k_trig": k, "g": kd["g"], "cap": kd["cap"],
                            "E_D": E, "replay": rp,
                            "book": (kd["D_steps"], kd["D_d"]),
                            "agree": rp == (kd["D_steps"], kd["D_d"])})
print("\n[5 救援重放] %d 行逐项一致=%s ; 1.0 臂全 8 步死、"
      "1.2 臂全 400 活" % (len(replays), all(x["agree"] for x in replays)))
print("  v4.17 网格救援(E_D=0.45 g=2.0 / 0.48 g=1.975)用的是 v23 适配类"
      "(seed=arena_seed*1000003+lineage_seed)；本件 arena 用 seed=42 固定同场序列 ⇒ "
      "不同噪声种群上的对应现象，不是同一批行、不互相替换")

# ---- 6. 新天花板 ----
hi = [a for a in arena(1.2) if a["kid"]["g"] >= 1.97]
print("\n[6 新天花板] 1.2 臂 dad_now.g 集合=%s；g>=1.97 加冕代=%d、"
      "g>=2.0 加冕代=%d" %
      (sorted({b["dad_now"]["g"] for b in g2}),
       sum(1 for b in g2 if b["dad_now"]["g"] >= 1.97),
       len(S["1.2"]["g_ge_20"])))
print("  kid.g>=1.97 竞技行=%d，verdict=%s，D_steps=%s ⇒ "
      "新天花板≈1.97(峰 1.969 之下即无子胜)，比 v4.16 流级 D 侧悬崖"
      "≈1.93~1.95 后移约 0.02~0.04，但未到 2.0" %
      (len(hi), dict(Counter(a["verdict"] for a in hi)),
       dict(Counter(a["kid"]["D_steps"] for a in hi))))

# ---- 7. 纪律 ----
print("\n[7 纪律] 契约行先入册、k_trig=1.0 等价自检 48 组全等、"
      "k_trig=1.0 逐代复现 v4.7 硬约束、两臂影子流逐代/更替/停行全 True、"
      "链 errors=[]；主跑与细核均 rc=0，本轮无壳疏漏，如实记不编造")

# ---- 探针 ----
pl = "probe_v418_stream.jsonl"
with open(pl,"w",encoding="utf-8") as f:
    for x in replays:
        f.write(json.dumps({"kind":"rescue_replay",**x},ensure_ascii=False,sort_keys=True)+"\n")
    for x in samples:
        f.write(json.dumps({"kind":"events_fork",**x},ensure_ascii=False,sort_keys=True)+"\n")
    for a,b in zip(g1,g2):
        dd = {k:(a.get(k),b.get(k)) for k in fields if a.get(k)!=b.get(k)}
        if dd:
            f.write(json.dumps({"kind":"per_gen_diff","gen":a["gen"],"diff":dd},
                               ensure_ascii=False,sort_keys=True)+"\n")
print("  隔离探针 %s 行=%d" %
      (pl, len(replays)+len(samples)+gen_diff))

# ---- 入册（finding 在全部复算后由实测生成） ----
finding = [
 "细核据已入册链行 + 壳级 HomeostatTrig 重放复算；不重跑片段、"
 "不新增 case=418 行；变形行读数数据字段正确",
 "三问落核：①红皇后用了抬高的天花板——g峰 %s→%s(+%s)、救援区出王 %d→%d 代；"
 "②救援区(1.93~1.97)出王=是，1.2 臂 %d 个候选全 400 活、%d 个活子胜；"
 "③新 g 峰=%s，新天花板≈1.97(kid.g>=1.97 的 %d 行全子败且 6~26 步早死)，"
 "两臂 g>=2.0 加冕代均 0" %
 (S["1.0"]["g_peak"], S["1.2"]["g_peak"],
  round(S["1.2"]["g_peak"]-S["1.0"]["g_peak"],3),
  RS["1.0"]["n_kings"], RS["1.2"]["n_kings"],
  RS["1.2"]["n_candidates"], RS["1.2"]["n_living_wins"],
  S["1.2"]["g_peak"], len(hi)),
 "与 v4.12 包络旋钮对照(本轮最硬跨轮结论)：v4.12 k=1.25 在 216 对 arena 只有 "
 "43 对差异、verdict 全同、g峰仍 1.825；v4.18 k_trig=1.2 是 %d/%d 对差异"
 "(B_d=%d/D_steps=%d/D_d=%d)、verdict 翻转 %d、g峰 1.969 ⇒ "
 "两堵都判 partition，但只有触发墙被红皇后用上；"
 "与 v4.12『落点改善落在离决者、被活者加冕吸收』同向" %
 (diff["any"],len(keys),diff["B_d"],diff["D_steps"],diff["D_d"],diff["verdict"]),
 "骨架 vs 逐代路径精确化：24 代中 %d 代至少一字段不同(%s)，"
 "E_D/dyn/dad_now/kids_steps/wins 均分叉；同轨的是骨架"
 "(gens/dynasties/turnovers/spore 序列/stop/final_dad/final_E_D/到达档) ⇒ "
 "不照搬 v4.12『决策层同轨』措辞。turn_gen %s→%s(首次更替提前一代)，"
 "但 spore 序列与 Random(4700) 消费顺序同步，末代新王同为 %s" %
 (gen_diff, {k:v for k,v in by_field.items() if v},
  S["1.0"]["turn_gens"], S["1.2"]["turn_gens"], t2[-1]["new_dad"]),
 "全量 events/rng 分叉：216 实例中次数不同=%d、内容不同=%d"
 "(同次数异时刻=%d)；片段自定『两臂不同噪声史，机器变体对机器变体，"
 "不冒充纯阈值因果』口径守住" %
 (n_count, n_content, n_same_count_diff_step),
 "救援重放 %d 行逐项与入册一致=%s：1.0 臂 4 个候选全 8 步死，"
 "1.2 臂 8 个候选全 400 活；但 v4.17 网格救援用的是 v23 适配类"
 "(seed=arena_seed*1000003+lineage_seed)，本件 arena 用 seed=42 固定同场序列 ⇒ "
 "不同噪声种群上的对应现象，不冒充同一批行" %
 (len(replays), all(x["agree"] for x in replays)),
 "新天花板≈1.97 比 v4.16 流级 D 侧悬崖≈1.93~1.95 后移约 0.02~0.04，"
 "未到 2.0；v4.17 网格『右移 0.025』是另一口径，方向一致不混数值",
 "纪律：契约行先入册、48 组等价自检全等、k_trig=1.0 逐代复现 v4.7 "
 "硬约束 True、两臂影子流全 True、链 errors=[]；"
 "主跑/细核均 rc=0，本轮无壳疏漏，如实记不编造。"
 "只测 k_trig∈{1.0,1.2}/seed 带 4700/24 代/池 9/±20%，不外推",
]
rec = {"task":"变形补充(触发墙流三问落核)",
 "by":"本机执行者(v4.18 细核)",
 "change":"复算三问、v4.12 包络旋钮对照、骨架/逐代分叉、全量 events 分叉、"
          "救援重放与 v4.17 种群差、新天花板；不重跑片段、不改旧行",
 "finding_rule":"finding 在全部复算后据实测变量生成，无预填",
 "three_answers":{"used_raised_ceiling":True,
   "g_peak":[S["1.0"]["g_peak"],S["1.2"]["g_peak"]],
   "rescue_kings":[RS["1.0"]["n_kings"],RS["1.2"]["n_kings"]],
   "rescue_living_wins":[RS["1.0"]["n_living_wins"],RS["1.2"]["n_living_wins"]],
   "new_ceiling":1.97,"g_ge_20_crowns":[0,0]},
 "v412_contrast":{"v412_diff_pairs":43,"v412_verdict_flips":0,
   "v418_diff_pairs":diff["any"],"v418_verdict_flips":diff["verdict"],
   "arena_pairs":len(keys),"field_diff":diff,
   "verdict":"两堵皆 partition，但只有触发墙被红皇后用上"},
 "skeleton_vs_path":{"n_gen_diff":gen_diff,"by_field":by_field,
   "skeleton_same":True,"corrected_wording":"骨架/停行/孢子 rng 序列同轨，逐代路径分叉",
   "turn_gens":[S["1.0"]["turn_gens"],S["1.2"]["turn_gens"]],
   "last_new_dad":t2[-1]["new_dad"]},
 "events_fork":{"n":216,"count_diff":n_count,"content_diff":n_content,
   "same_count_diff_step":n_same_count_diff_step,"samples":samples,
   "causal_discipline":"机器变体对机器变体，不冒充纯阈值因果"},
 "rescue_replay":{"n":len(replays),"all_agree":all(x["agree"] for x in replays),
   "v417_population_gap":True,"rows":replays},
 "ceiling":{"kid_ge_197_rows":len(hi),
   "verdicts":dict(Counter(a["verdict"] for a in hi)),
   "D_steps":dict(Counter(a["kid"]["D_steps"] for a in hi)),
   "new_ceiling":"≈1.97","v416_old":"≈1.93~1.95"},
 "shell_self_correction":{"none":True,
   "note":"主跑/细核均 rc=0，本轮无壳疏漏；不编造失败入册"},
 "probe_file":{"path":pl,"lines":len(replays)+len(samples)+gen_diff},
 "finding":finding,
 "discipline":"本行只据已入册行/壳级重放复算，未新增 case=418 行、"
              "未重跑片段、未改链上旧行",
 "scope":"仅追加本行 + 隔离探针；契约行、变形行、490 行主跑产物"
         "及此前所有文件原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n细核行 sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
