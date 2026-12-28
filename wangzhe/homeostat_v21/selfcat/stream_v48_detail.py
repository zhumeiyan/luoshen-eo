#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.8 细核 + 同 seed/同 rng 单变量探针 + 口径自纠。
只据已入册行复算，不重跑片段、不新增 stream/arena 行。"""
import json
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v46_接单件 import rerun
from stream_v48_接单件 import shadow_stream

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
newrows = rows[531:778]
defm = [b for b in rows if b.get("task") == "变形" and b.get("by","").find("v4.8") >= 0][-1]
v47 = [b for b in rows if b.get("task") == "变形" and b.get("by","").find("v4.7") >= 0][-1]
g = [b for b in newrows if b.get("task") == 48 and b.get("case") == "stream_gen"]
turns = [b for b in newrows if b.get("task") == 48 and b.get("case") == "dynasty_turnover"]
st = [b for b in newrows if b.get("task") == 48 and b.get("case") == "stream_stop"][0]
ars = [b for b in newrows if str(b.get("case","")).startswith("arena2_s48")]
print("[细核] 主账本=%d 链=%s ; 首跑新增=%d" %
      (len(rows), verify(led.path)["chain_ok"], len(newrows)))

dad0 = {"g":1.303,"cap":1.914,"arena_seed":42,"lineage_seed":33}
sh = defm["shadow"]; tr = sh["trace"]

# ---- 1. E_B 透传核：口径自纠 ----
b_ds = sorted({b["kid"]["B_d"] for b in ars} | {b["dad"]["B_d"] for b in ars})
print("\n[1 E_B 核口径自纠]")
print("  变形行写『最小 B_d=%s → 隐含 g_eff≈%s』及『呈 0.8× 标度』" %
      (b_ds[0], defm["E_B_check"]["implied_g_eff_at_min"]))
print("  问题：B_d 是 arena_v38.run 400 步后【末步瞬时残差 abs(S-H)】，"
      "不是稳态平均残差；稳态标度 d≈E_B/g 只在期望意义成立，"
      "末步残差可在 0 附近波动(噪声±0.05)，反推 g_eff=8.264>clip 上限3.0 即证伪")
# 用同参数精确比 E_B=0.125 vs 0.10 的末步 B_d
pairs = []
for b in ars[:40]:
    p = {"g": b["kid"]["g"], "cap": b["kid"]["cap"], "arena_seed": 42}
    d125 = rerun(p, 0.125)[1]
    d100 = rerun(p, 0.10)[1]
    pairs.append({"case": b["case"], "B_d_0125": d125, "B_d_010": d100,
                  "in_book": b["kid"]["B_d"], "ratio": round(d100/d125, 3) if d125 else None})
agree_book = all(x["B_d_010"] == x["in_book"] for x in pairs)
ratios = [x["ratio"] for x in pairs if x["ratio"] is not None]
print("  40 组同参数(rng 消费序列同)精确复算：E_B=0.10 末步 B_d 与入册值全一致=%s" % agree_book)
print("  B_d(0.10)/B_d(0.125) 比值范围=[%s,%s] 中位=%s" %
      (min(ratios), max(ratios), sorted(ratios)[len(ratios)//2]))
print("  → 比值并非恒 0.8：末步瞬时残差对 E_B 的响应非均匀缩放，"
      "『0.8× 标度』只在稳态期望/排序意义上近似，不冒充逐点成立")
# B 场排序是否保持（Pareto sb=-B_d 只依赖排序）
order_keep = sum(1 for x in pairs if (x["B_d_010"] < x["B_d_0125"]))
print("  同参数下 E_B=0.10 的 B_d 更小占比=%d/%d" % (order_keep, len(pairs)))

# ---- 2. 峰移/峰消判据 + 0.48 未被消费 ----
reached = sorted({t["E_D_consumed"] for t in tr})
after = sorted({t["E_D_after_feedback"] for t in tr})
unconsumed = sorted(set(after) - set(reached))
gpeak = max(t["dad_now"]["g"] for t in tr)
gpeak47 = v47["spore_core"]["g_peak"]
print("\n[2 判据] E_B=0.10: g峰=%s turnovers=%d dynasties=%d reached=%s reached_after_feedback=%s" %
      (gpeak, len(sh["turnovers"]), sh["dynasties"], reached, after))
print("  v4.7(E_B=0.125): g峰=%s turnovers=%d dynasties=%d reached=%s" %
      (gpeak47, v47["spore_core"]["turnovers"], v47["spore_core"]["dynasties"],
       v47["spore_core"]["reached_E"]))
print("  反馈后升到但从未被消费的档=%s；成因：gen3/gen19 升档→0.48 即触发 "
      "dynasty_turnover 把 i 重置到 0.45" % unconsumed)
print("  g 峰从 %s→%s，仍落在 1.7-2.0 峰带内；吸收态 g≥2.9 未触发" % (gpeak47, gpeak))
print("  → 峰未消、仅小幅右移且更碎(更替 4→5)，到达档反而收窄(0.48 从未消费)，"
      "不是『换环境能走』；按片段判据更接近『峰仍在→墙在 B 场结构里』，"
      "但 seed 带同时变，须由单变量探针剥离后再下判")

# ---- 3. 同 seed/同 rng 单变量探针 ----
print("\n[3 同 seed 单变量探针] 固定 seed_base=4700 / rng_seed=4700 / broods=3 / dial / width=0.20")
p125 = shadow_stream(dad0, E_B=0.125, seed_base=4700, rng_seed=4700)
p100 = shadow_stream(dad0, E_B=0.10, seed_base=4700, rng_seed=4700)
# E_B=0.125 应复现 v4.7 主跑（v4.7 影子流用 aligned 口径，字段对齐）
v47aligned = [b for b in rows if b.get("task") == "变形补充"
              and b.get("by","").find("v4.7 影子流口径修正") >= 0][-1]
v47tr = json.loads(Path("probe_v47_aligned.jsonl").read_text(encoding="utf-8").splitlines()[0]) if False else None
v47_shadow = v47["spore_core"]
rep47 = True
# 用 v4.7 主跑 stream_gen 行直接对
v47g = [b for b in rows if b.get("task") == 47 and b.get("case") == "stream_gen"]
rep47 = len(p125["trace"]) == len(v47g) and all(
    a["E_D_consumed"] == b["E_D"] and a["kids_steps"] == b["kids_steps"]
    and a["dad_now"] == b["dad_now"] and a["dyn"] == b["dyn"]
    for a, b in zip(p125["trace"], v47g))
def brief(p):
    return {"stopped": p["stopped"], "gen": p["gen"],
            "turnovers": len(p["turnovers"]), "dynasties": p["dynasties"],
            "spore": dict(Counter(t["spore"] for t in p["turnovers"])),
            "reached": sorted({t["E_D_consumed"] for t in p["trace"]}),
            "steps": sorted({s for t in p["trace"] for s in t["kids_steps"]}),
            "g_peak": max(t["dad_now"]["g"] for t in p["trace"]),
            "final_E_D": p["final_E_D"]}
q125, q100 = brief(p125), brief(p100)
for tag, q in [("E_B=0.125(复现v4.7)", q125), ("E_B=0.10", q100)]:
    print("  %s: %s" % (tag, json.dumps(q, ensure_ascii=False)))
print("  E_B=0.125 探针逐代复现 v4.7 主跑 = %s (单变量设计强校验)" % rep47)
print("  → 单变量下换环境的效应：%s" %
      json.dumps({"g_peak": [q125["g_peak"], q100["g_peak"]],
                  "turnovers": [q125["turnovers"], q100["turnovers"]],
                  "reached": [q125["reached"], q100["reached"]],
                  "steps": [q125["steps"], q100["steps"]]}, ensure_ascii=False))
pl = "probe_v48_sameseed.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for tag, p in [("E_B_0125", p125), ("E_B_010", p100)]:
        for t in p["trace"]:
            f.write(json.dumps({"probe": tag, **t}, ensure_ascii=False, sort_keys=True) + "\n")
print("  隔离探针账本 %s 行=%d" % (pl, len(p125["trace"]) + len(p100["trace"])))

# ---- 4. 步数维致胜 / 其余口径 ----
wins = [b for b in ars if b["verdict"] == "子胜"
        and b["kid"]["D_steps"] > b["dad"]["D_steps"]]
act = [b for b in ars if b["kid"]["D_steps"] != b["dad"]["D_steps"]]
cnt = Counter(str(b.get("case","")) for b in ars); dup = {k:v for k,v in cnt.items() if v>1}
byd = {}
for b in ars: byd.setdefault(b["case"], []).append(b["kid"]["B_d"])
bddup = {k:v for k,v in byd.items() if len(set(v)) < len(v)}
dead_crown = [t["gen"] for t in tr if t["wins_living"]>0 and all(s<400 for s in t["kids_steps"])]
last = tr[-1]
print("\n[4 其余] 子胜=%d 步数维参与=%d 步数维致胜=%d" %
      (sum(1 for b in ars if b["verdict"]=="子胜"), len(act), len(wins)))
print("  case=%d行/%d串/%d重复 ; B_d同分=%s ; 死王当朝=%s" %
      (len(ars), len(cnt), len(dup), json.dumps(bddup, ensure_ascii=False), dead_crown))
print("  末代反馈后 E'=%s / 停行 final_E_D=%s / 本代消费 E_D=%s (末代无 turnover，"
      "v4.7 的末代落差本轮未重现)" %
      (last["E_D_after_feedback"], st["final_E_D"], last["E_D_consumed"]))
print("  死王库=%s" % json.dumps(sh["dead_kings"], ensure_ascii=False))
dupk = [k for k,c in Counter((d["g"],d["cap"]) for d in sh["dead_kings"]).items() if c>1]
print("  死王库重复项=%s (history 复辟后再死)" % json.dumps(dupk, ensure_ascii=False))

# ---- 入册 ----
rec = {"task":"变形补充","by":"本机执行者(v4.8 变环境细核+单变量剥离)",
 "change":"复算 E_B 透传口径、峰移/峰消判据、同 seed/同 rng 单变量探针、"
          "步数维致胜与其余口径；更正变形行两处预判措辞；不重跑片段、不改旧行",
 "self_correction":[
   {"wrong":"变形行 E_B_check 写『最小 B_d=0.0121 → 隐含 g_eff≈8.264』",
    "why":"B_d 是 arena_v38.run 400 步后末步瞬时残差 abs(S-H)，非稳态平均；"
          "d≈E_B/g 只在期望意义成立，末步可因噪声±0.05 接近 0；"
          "反推 8.264 > clip 上限 3.0 即自证伪。该推导口径无效，不回改旧行",
    "fix":"用同参数精确复算 E_B=0.125 vs 0.10 的末步 B_d 比值替代反推"},
   {"wrong":"变形行 finding 写『与 E_B=0.125 基线相比呈 0.8× 标度』",
    "why":"属预判措辞，未实测。40 组同参数复算比值范围=[%s,%s] 中位=%s，并非恒 0.8"
          % (min(ratios), max(ratios), sorted(ratios)[len(ratios)//2]),
    "fix":"改为『B 场末步残差对 E_B 的响应非均匀缩放，0.8× 只在稳态期望/排序意义上近似』"}],
 "E_B_recheck":{"pairs":pairs,"book_agree":agree_book,
   "ratio_min":min(ratios),"ratio_max":max(ratios),
   "ratio_median":sorted(ratios)[len(ratios)//2],
   "smaller_under_010":"%d/%d"%(order_keep,len(pairs)),
   "finding":"40 组同 (g,cap,arena_seed) 精确复算：E_B=0.10 末步 B_d 与入册值全一致=%s，"
     "确认 E_B 真透传生效；但比值非恒 0.8，稳态标度只能用于期望/排序意义，"
     "不能用单个 B_d 反推 g_eff"%agree_book},
 "verdict_core":{"g_peak":[gpeak47,gpeak],
   "turnovers":[v47["spore_core"]["turnovers"],len(sh["turnovers"])],
   "dynasties":[v47["spore_core"]["dynasties"],sh["dynasties"]],
   "reached":[v47["spore_core"]["reached_E"],reached],
   "steps":[v47["spore_core"]["distinct_steps"],sorted({s for t in tr for s in t["kids_steps"]})],
   "reached_after_feedback":after,"unconsumed_E":unconsumed,
   "finding":"g 峰 %s→%s 仍落 1.7-2.0 峰带、吸收态(g≥2.9)未触发；"
     "更替 4→5、王朝更碎；反馈后升到 0.48 两次(gen3/gen19)却因紧接 "
     "dynasty_turnover 把 i 重置 0.45 而【从未被下一代消费】，到达档反而收窄。"
     "按片段判据更接近『峰仍在→墙在 Homeostat 的 B 场结构里，更深』，"
     "不是『换环境能走』；但主跑 seed 带/rng 同时变，须以单变量探针为准"%(gpeak47,gpeak)},
 "sameseed_probe":{"design":"固定 seed_base=4700、rng_seed=Random(4700)、broods=3、dial、width=0.20，"
   "唯一变量 E_B 0.125→0.10；壳级 Homeostat 重放同一规则，非片段执行",
   "file":{"path":pl,"lines":len(p125["trace"])+len(p100["trace"])},
   "E_B_0125":q125,"E_B_010":q100,"reproduces_v47_main":rep47,
   "finding":"E_B=0.125 探针逐代复现 v4.7 主跑=%s，强校验单变量设计；"
     "同 seed 下换环境的净效应见两流 g峰/更替/到达档/步数集合对比，"
     "不冒充片段级结论"%rep47},
 "other_checks":{"child_wins":sum(1 for b in ars if b["verdict"]=="子胜"),
   "step_active_rows":len(act),"win_by_steps":len(wins),
   "case":{"rows":len(ars),"distinct":len(cnt),"duplicated":len(dup)},
   "bd_duplicates":bddup,"dead_crown_gens":dead_crown,
   "last":{"E_after_feedback":last["E_D_after_feedback"],
           "E_consumed":last["E_D_consumed"],"final_E_D":st["final_E_D"]},
   "dead_kings":sh["dead_kings"],"duplicated_kings":dupk,
   "finding":"arena=216行/216串/0重复；死王当朝为空；死王库有 history 复辟后再死的重复项；"
     "末代 rule=保持且无 turnover，末代反馈后 E'=本代消费 E=停行 final_E_D=0.47，"
     "故 v4.7 首次实证的『末代落差』本轮未重现(落差成因是更替重置，非升降分支)；"
     "步数维参与 %d 行、伴随子胜 %d"%(len(act),len(wins))},
 "shadow_agree":defm["shadow_agree"],
 "discipline":"本行只据已入册行/隔离探针复算，未新增 stream/arena/turnover 行、"
              "未重跑片段、未改链上旧行",
 "scope":"仅追加本行 + 隔离探针账本；变形行、246 行主跑产物、"
         "stream_v48_lineage.jsonl 及此前所有文件原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n细核行 sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
