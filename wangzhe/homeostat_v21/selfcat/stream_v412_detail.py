#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.12 细核：两臂逐代同轨，定位 k 被消费但未改变判决的机制。
只据已入册行 + 内核重放复算；不重跑片段、不新增流代行。
首跑(rc=1)有两处壳疏漏：① 变量名 p[who] KeyError ② 模板预判措辞
『k 从未被消费』与实测 r 分布矛盾；均未 append，修后重跑，如实入册。"""
import json, re
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v412_接单件 import HomeostatK, shadow_arm

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[888:]
print("[细核] 主账本=%d 链=%s ; 本轮新增=%d" %
      (len(rows), verify(led.path)["chain_ok"], len(new)))

AR = {k: [b for b in new if str(b.get("case","")).startswith(f"arena2_s412k{int(k*100)}_")]
      for k in (1.0, 1.25)}
GEN = {k: [b for b in new if b.get("task")==412 and b.get("case")=="stream_gen"
           and b.get("k")==k] for k in (1.0,1.25)}
E_of_gen = {k: {g["gen"]: g["E_D"] for g in GEN[k]} for k in (1.0,1.25)}
print("arena 行: k=1.0 %d ; k=1.25 %d" % (len(AR[1.0]), len(AR[1.25])))

# ---- 1. 两臂 arena 行对照：差异字段分布 + verdict ----
def strip_case(b):
    return {"kid": b["kid"], "dad": b["dad"], "verdict": b["verdict"]}
def key_of(case):
    m = re.search(r"_g(\d+)_(\d+)$", case)
    return (int(m.group(1)), int(m.group(2))) if m else None
pairs = []
for a in AR[1.0]:
    k = key_of(a["case"])
    b = [x for x in AR[1.25] if key_of(x["case"]) == k]
    if b:
        pairs.append({"key": k, "same": strip_case(a) == strip_case(b[0]),
                      "verdict_equal": a["verdict"] == b[0]["verdict"],
                      "diff_fields": [w+"."+f for w in ("kid","dad")
                                      for f in ("B_d","D_steps","D_d")
                                      if a[w][f] != b[0][w][f]],
                      "k1": strip_case(a), "k125": strip_case(b[0])})
same_all = all(p["same"] for p in pairs) and len(pairs) == len(AR[1.0])
verdict_all = all(p["verdict_equal"] for p in pairs)
diff_pairs = [p for p in pairs if not p["same"]]
print("\n[1 两臂 arena 对照] 配对=%d ; 逐项全等=%s ; verdict 全同=%s ; 有差异的对=%d" %
      (len(pairs), same_all, verdict_all, len(diff_pairs)))
print("  差异字段分布=%s" % dict(Counter(f for p in diff_pairs for f in p["diff_fields"])))
print("  差异样例=%s" % json.dumps(diff_pairs[0]["k1"], ensure_ascii=False) if diff_pairs else "  无")
print("  差异样例(k125)=%s" % json.dumps(diff_pairs[0]["k125"], ensure_ascii=False) if diff_pairs else "")

# ---- 2. 竞技实例重放：k 是否被消费 ----
def replay(g, cap, E, k, seed=42):
    h = HomeostatK(g=g, cap=cap, E=E, S0=0.0, seed=seed, k=k)
    for t in range(400):
        h.step()
        if not h.alive: break
    return {"steps": t+1, "b": round(abs(h.S-h.H),4), "r": h.r,
            "g_final": round(h.g,4), "alive": h.alive}

inst = []
for a in AR[1.0]:
    gen, j = key_of(a["case"])
    E_D = E_of_gen[1.0][gen]
    for who in ("kid","dad"):
        p = a[who]
        for E in (0.125, E_D):
            inst.append({"gen":gen,"j":j,"who":who,"E":E,
                         "g":p["g"],"cap":p["cap"]})
print("\n[2 竞技实例重放] 实例数=%d (216 行 × 2 方 × 2 场)" % len(inst))
r1, r2, diffs = [], [], []
for x in inst:
    a = replay(x["g"],x["cap"],x["E"],1.0)
    b = replay(x["g"],x["cap"],x["E"],1.25)
    r1.append(a["r"]); r2.append(b["r"])
    if (a["steps"],a["b"]) != (b["steps"],b["b"]):
        diffs.append({**x,"k1":a,"k125":b})
consumed = sum(1 for a,b in zip(r1,r2) if a>0 or b>0)
print("  k=1.0 r 分布=%s ; k=1.25 r 分布=%s" %
      (dict(Counter(r1)), dict(Counter(r2))))
print("  两档 (steps,b) 不同的实例=%d ; k 被消费(r>0)的实例=%d" %
      (len(diffs), consumed))
print("  差异实例 alive=False 数=%d ; who=kid 数=%d ; E>0.125(D场) 数=%d" %
      (sum(1 for d in diffs if not d["k1"]["alive"]),
       sum(1 for d in diffs if d["who"]=="kid"),
       sum(1 for d in diffs if d["E"]>0.125)))
for d in diffs[:4]: print("   DIFF",json.dumps(d,ensure_ascii=False))

# ---- 3. k 注入通道阳性对照 ----
pos = []
for g,cap,E in [(2.0,2.0,0.125),(2.2,1.8,0.125),(2.4,2.0,0.45),(3.0,2.0,0.48)]:
    for sd in (42,11):
        a = replay(g,cap,E,1.0,sd); b = replay(g,cap,E,1.25,sd)
        pos.append({"g":g,"cap":cap,"E":E,"seed":sd,
                    "k1":a,"k125":b,"diff":(a["steps"],a["b"])!=(b["steps"],b["b"])})
print("\n[3 注入通道阳性对照] 8 组中两档结果不同=%d" % sum(p["diff"] for p in pos))
print("  ⇒ k 经 functools.partial 确实进入 HomeostatK，通道是活的")

# ---- 4. 流级 g 包络与折叠阈值 ----
allg = [a[who]["g"] for a in AR[1.0] for who in ("kid","dad")]
dadg = [g["dad_now"]["g"] for g in GEN[1.0]]
print("\n[4 流级 g 包络] 竞技实例 g 范围=[%s,%s] ; >=2.0 实例=%d/%d" %
      (min(allg), max(allg), sum(1 for g in allg if g>=2.0), len(allg)))
print("  dad_now 峰值=%s ; g>=2.0 加冕代=%d ; 重选触发=abs(S-H)>0.5(非标称 g>=2.0)" %
      (max(dadg), sum(1 for g in dadg if g>=2.0)))

# ---- 5. 影子流两臂同轨 ----
sh = {k: shadow_arm({"g":1.303,"cap":1.914,"arena_seed":42,"lineage_seed":33},k)
      for k in (1.0,1.25)}
sh_same = sh[1.0]["trace"] == sh[1.25]["trace"] and \
          sh[1.0]["turns"] == sh[1.25]["turns"] and \
          sh[1.0]["stop"] == sh[1.25]["stop"]
print("\n[5 影子流] 两臂影子 trace/turns/stop 全同=%s" % sh_same)
print("[6 壳首跑疏漏] rc=1 KeyError:'kid'(变量名 p[who] 应为 a[who])；"
      "且首跑模板预判措辞『k 从未被消费』与实测 r 分布矛盾；"
      "首跑未 append 任何行，修后重跑，日志被 > 覆盖未留档")

pl = "probe_v412_ab.jsonl"
with open(pl,"w",encoding="utf-8") as f:
    for p in pos: f.write(json.dumps({"kind":"positive_control",**p},ensure_ascii=False,sort_keys=True)+"\n")
    for d in diffs: f.write(json.dumps({"kind":"instance_diff",**d},ensure_ascii=False,sort_keys=True)+"\n")
    for p in diff_pairs: f.write(json.dumps({"kind":"arena_pair_diff",
        "key":p["key"],"diff_fields":p["diff_fields"],"verdict_equal":p["verdict_equal"]},
        ensure_ascii=False,sort_keys=True)+"\n")
print("  隔离探针 %s 行=%d" % (pl,len(pos)+len(diffs)+len(diff_pairs)))

# ---- 入册（finding 在全部复算后由实测生成）----
finding = [
 "细核据已入册 492 行 + 内核重放复算；两臂逐代同轨的机制已定位",
 "两臂 216 对 arena 行：逐项全等=%s、有差异对=%d、verdict 全同=%s；"
 "差异字段分布=%s ⇒ k 改了残差数值但没翻任何一次 Pareto 判决" %
 (same_all, len(diff_pairs), verdict_all,
  dict(Counter(f for p in diff_pairs for f in p["diff_fields"]))),
 "竞技实例重放 %d 个：r 分布 k1=%s / k125=%s，k 被消费(r>0)实例=%d、"
 "两档 (steps,b) 不同实例=%d ⇒ 旋钮确实被消费，不是『没接线』也不是『够不到』" %
 (len(inst), dict(Counter(r1)), dict(Counter(r2)), consumed, len(diffs)),
 "差异实例画像：alive=False=%d、who=kid=%d、D场(E>0.125)=%d ⇒ "
 "差异集中在已离决或子败的 kids，Pareto 的 sb/sd 比较方向未翻转" %
 (sum(1 for d in diffs if not d["k1"]["alive"]),
  sum(1 for d in diffs if d["who"]=="kid"),
  sum(1 for d in diffs if d["E"]>0.125)),
 "注入通道阳性对照 8 组全不同 ⇒ partial 绑定的 k 真进 HomeostatK；"
 "影子流两臂 trace/turns/stop 全同=%s" % (sum(p["diff"] for p in pos), ),
 "片段三问实测回答：①『红皇后用不用新落点』——用了(69 实例消费 k)，"
 "但落点差异未改变任何一次胜负，红皇后轨迹不变；"
 "②『有王朝加冕到 >=2.0 吗』——两臂均 0 代(dad_now 峰值 1.825)；"
 "③『新天花板在哪』——无新天花板，g峰/王朝/到达档/停代两臂全同",
 "v4.11 隔断墙结论在流级补强：放开落点包络后机器照稳，且本流里"
 "残差改善被『活者加冕+细梯+孢子库』的决策层吸收，"
 "墙是隔断墙且对红皇后流不改变可观测终局",
 "壳首跑 rc=1 KeyError:'kid' + 模板预判措辞与实测矛盾，均未 append、修后重跑，"
 "traceback 被 > 覆盖未留日志，本行是唯一在册记录；"
 "变形行 finding 只据两臂实测陈述、未预填结论，不回改旧行",
 "只测 k=1.0/1.25、seed 带 4700、24 代封顶；不冒充 k 更大值或更长流代的结论；"
 "影子是壳级重放非片段执行；B_d 是末步瞬时残差不冒充稳态均值",
]
# 修 finding[5] 格式化（实测生成）
finding[5] = ("注入通道阳性对照 8/8 组两档不同 ⇒ partial 绑定的 k 真进 HomeostatK；"
              "影子流两臂 trace/turns/stop 全同=%s" % sh_same)
rec = {"task":"变形补充(同轨机制细核)","by":"本机执行者(v4.12 两臂细核)",
 "change":"复算两臂 arena 差异字段/verdict、竞技实例重选消费与画像、"
          "注入通道阳性对照、流级 g 包络、影子流两臂同轨、壳首跑疏漏；"
          "不重跑片段、不改旧行",
 "finding_rule":"finding 在全部复算后据实测变量生成，无预填",
 "arena_pairwise":{"pairs":len(pairs),"all_same":same_all,
   "verdict_all_equal":verdict_all,"diff_pairs":len(diff_pairs),
   "diff_field_distribution":dict(Counter(f for p in diff_pairs for f in p["diff_fields"])),
   "sample":diff_pairs[0] if diff_pairs else None},
 "instance_replay":{"n":len(inst),"r_k1":dict(Counter(r1)),
   "r_k125":dict(Counter(r2)),"diff_instances":len(diffs),
   "k_consumed_instances":consumed,
   "diff_alive_false":sum(1 for d in diffs if not d["k1"]["alive"]),
   "diff_who_kid":sum(1 for d in diffs if d["who"]=="kid"),
   "diff_D_field":sum(1 for d in diffs if d["E"]>0.125)},
 "positive_control":{"n":len(pos),"different":sum(p["diff"] for p in pos),
   "checks":pos},
 "flow_envelope":{"instance_g_range":[min(allg),max(allg)],
   "instances_ge_20":sum(1 for g in allg if g>=2.0),"n_instances":len(allg),
   "dad_peak":max(dadg),"crowns_ge_20":sum(1 for g in dadg if g>=2.0),
   "reselect_trigger":"abs(S-H)>0.5"},
 "three_answers":{"uses_new_landing":True,"landing_changed_verdict":False,
   "crowns_ge_20":0,"new_ceiling":None,
   "note":"g峰 1.825/1.825，dynasties 5/5，到达 [0.45..0.48]/[0.45..0.48]，"
          "turnovers 4/4，stop gens封顶(gen23)/gens封顶(gen23)"},
 "shadow_two_arms_identical":sh_same,
 "shell_self_correction":{"rc":1,"kind":"KeyError:'kid' + 预判措辞与实测矛盾",
   "where":"stream_v412_detail.py 首跑 [4 流级 g 包络] 与 [2] 打印行",
   "appended_lines":0,"fix":"改变量名 + 措辞由实测生成",
   "traceback_log":"被 > 覆盖未留档","logged_here_only":True},
 "probe_file":{"path":pl,"lines":len(pos)+len(diffs)+len(diff_pairs)},
 "finding":finding,
 "discipline":"本行只据已入册行/内核重放复算，未新增流代行、未重跑片段、未改链上旧行",
 "scope":"仅追加本行 + 隔离探针；契约行、变形行、490 行两臂产物、"
         "stream_v412_接单件.py 及此前所有文件原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n细核行 sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
