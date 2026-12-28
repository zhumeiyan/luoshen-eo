#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.6 细核 + 同 seed 单变量探针：只据已入册行复算，不重跑片段。"""
import json
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v46_接单件 import brood_v37, shadow_stream

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
newrows = rows[249:281]
defm = [b for b in rows if b.get("task") == "变形" and b.get("by","").find("v4.6") >= 0][-1]
sh = defm["shadow"]
tr = sh["trace"]
genrows = [b for b in newrows if b.get("task") == 46 and b.get("case") == "stream_gen"]
st = [b for b in newrows if b.get("task") == 46 and b.get("case") == "stream_stop"][0]
ars = [b for b in newrows if str(b.get("case","")).startswith("arena2_s46")]

print("[细核] 主账本=%d 链=%s" % (len(rows), verify(led.path)["chain_ok"]))

# 1. 宽变核心：判据二分支都不落
print("\n[1 宽变判据] 到达档=%s ; 0.48 样本=%d ; 越过0.48=%s" %
      (sorted({t["E_D_consumed"] for t in tr}),
       len([t for t in tr if t["E_D_consumed"] == 0.48]),
       [e for e in sorted({t["E_D_consumed"] for t in tr}) if e > 0.48]))
print("  片段判据：『仍止步→墙在B场结构；越得过→窄变异假象』")
print("  实测第三种结果：连 0.48 都没到，gen0 起就 0.45 且含 10 步/6 步分化，"
      "gen1/2 P=0 L=0 连旷(gen2 停)。"
      "既非『0.48 仍止步』也非『越得过』→ 不硬套二分支，"
      "只记『宽变让流更早止步于 0.45，未构成对 0.48 墙的检验』")

# 2. 附带探针前提：王是否早死
dad_steps = []
for t in tr:
    # 由 arena 行取本代 dad D_steps（同代一致）
    cases = [b for b in ars if b["case"].startswith("arena2_s46_g%s_" % t["gen"])]
    dad_steps.append({"gen": t["gen"],
                      "dad_D_steps": sorted({b["dad"]["D_steps"] for b in cases}),
                      "kids_steps": t["kids_steps"]})
print("\n[2 附带探针前提] 各代 dad D_steps / kids_steps:")
for x in dad_steps: print("  ", json.dumps(x, ensure_ascii=False))
early_dead_king = any(any(s < 400 for s in x["dad_D_steps"]) for x in dad_steps)
act = [b for b in ars if b["kid"]["D_steps"] != b["dad"]["D_steps"]]
wins = [b for b in ars if b["verdict"] == "子胜"
        and b["kid"]["D_steps"] > b["dad"]["D_steps"]]
print("  王早死(D_steps<400)出现=%s ; 步数维参与行=%d ; 步数维致胜=%d" %
      (early_dead_king, len(act), len(wins)))
print("  → 片段『若遇上早死的王，步数维首次可能致胜』的前提本流未成立；"
      "dad 全程 400 活，探针未触发，不冒充已验致胜")

# 3. 宽变产低 g 子
gm = [min(t["kids_g"]) for t in tr]
gh = [max(t["kids_g"]) for t in tr]
print("\n[3 低 g 子] 各代 kids g 区间=%s" %
      json.dumps([{"gen":t["gen"],"min":round(a,3),"max":round(b,3)} for t,a,b in zip(tr,gm,gh)],ensure_ascii=False))
print("  width=0.40 理论下界=0.6×前代g(gen0:0.782) ; 实测最低=%s" % round(min(gm),3))
print("  → 低 g 子确被产出，但『D 场活得更久』在本档不成立："
      "gen0 出现 10 步死、gen1/2 出现 6 步死，低 g 未带来更长存活（E_D=0.45 下）")

# 4. 契约债 / 两修 / 反馈先行 / 停条件
cnt = Counter(str(b.get("case","")) for b in ars); dup={k:v for k,v in cnt.items() if v>1}
byd={}
for b in ars: byd.setdefault(b["case"],[]).append(b["kid"]["B_d"])
bddup={k:v for k,v in byd.items() if len(set(v))<len(v)}
last=tr[-1]
print("\n[4 其余] case=%d行/%d串/%d重复 ; B_d同分=%s"%(len(ars),len(cnt),len(dup),json.dumps(bddup,ensure_ascii=False)))
print("  死王当朝=%s ; 末代 rule=%s E=%s E'=%s final_E_D=%s"%
      ([t["gen"] for t in tr if t["wins_living"]>0 and all(s<400 for s in t["kids_steps"])],
       last["rule"],last["E_D_consumed"],last["E_D_after_feedback"],st["final_E_D"]))
print("  停名=%s g峰=%s(<2.9) extinct_run峰=%s gens封顶未用尽 停行=%d"%(
  st["reason"],max(t["dad_now"]["g"] for t in tr),max(t["extinct_run"] for t in tr),1))
print("  pool/width 字面：gen=%s/%s ; stop=%s/%s"%(
  set(b["pool"] for b in genrows),set(b["width"] for b in genrows),st["pool"],st["width"]))

# 5. 同 seed 单变量探针：固定 4500 带，只变 width
print("\n[5 同 seed 单变量探针] 固定 seed=4500+10*gen+b (v4.5 带), broods=3, 唯一变量 width")
p20 = shadow_stream({"g":1.303,"cap":1.914,"arena_seed":42,"lineage_seed":33},
                    width=0.20, seed_base=4500)
p40 = shadow_stream({"g":1.303,"cap":1.914,"arena_seed":42,"lineage_seed":33},
                    width=0.40, seed_base=4500)
for tag,p in [("width=0.20",p20),("width=0.40",p40)]:
    print(" ",tag)
    for t in p["trace"]:
        print("   gen=%s E=%s P=%s L=%s dad=%s steps=%s rule=%s stop=%s"%(
          t["gen"],t["E_D_consumed"],t["wins_pareto"],t["wins_living"],
          t["dad_now"],str(t["kids_steps"]),t["rule"],t["stop"]))
    print("   → 停=%s gen=%s 到达档=%s g峰=%s"%(
      p["stopped"],p["gen"],sorted({t["E_D_consumed"] for t in p["trace"]}),
      max(t["dad_now"]["g"] for t in p["trace"])))
# width=0.20 复现 v4.5 主跑？
v45=[b for b in rows if b.get("task")=="变形" and b.get("by","").find("v4.5")>=0][-1]
v45tr=v45["shadow"]["trace"]
rep = len(p20["trace"])==len(v45tr) and all(
  a["E_D_consumed"]==b["E_D_consumed"] and a["kids_steps"]==b["kids_steps"]
  and a["dad_now"]==b["dad_now"] for a,b in zip(p20["trace"],v45tr))
print("  width=0.20 探针是否逐代复现 v4.5 主跑 = %s (适配等价的强校验)"%rep)

pl="probe_v46_sameseed.jsonl"
with open(pl,"w",encoding="utf-8") as f:
    for tag,p in [("width020",p20),("width040",p40)]:
        for t in p["trace"]:
            f.write(json.dumps({"probe":tag,**t},ensure_ascii=False,sort_keys=True)+"\n")
print("  隔离探针账本 %s 行=%d"%(pl,len(p20["trace"])+len(p40["trace"])))

# ---- 入册细核行 ----
rec={"task":"变形补充","by":"本机执行者(v4.6 宽变细核+单变量剥离)",
 "change":"复算宽变判据二分支、附带探针前提、低g子、契约债/两修/停条件、"
          "同 seed width 单变量探针；不重跑片段、不改旧行",
 "verdict_third_branch":{"reached_E":sorted({t["E_D_consumed"] for t in tr}),
   "E_048_samples":len([t for t in tr if t["E_D_consumed"]==0.48]),
   "beyond_048":[e for e in sorted({t["E_D_consumed"] for t in tr}) if e>0.48],
   "finding":"片段判据二分支『仍止步→墙在B场结构 / 越得过→窄变异假象』本流都不落："
             "width=0.40 连 0.48 都没到，gen0 起即 0.45 且含 10/6 步分化，"
             "gen1/2 P=0 L=0 连旷(gen2, g峰1.802)。"
             "是第三种结果『宽变让流更早止步于 0.45』，"
             "不构成对 0.48 墙的检验，不硬套任一分支、不冒充已判墙的成因"},
 "side_probe_precondition":{"dad_steps":dad_steps,
   "early_dead_king":early_dead_king,"step_active_rows":len(act),
   "win_by_steps":len(wins),
   "finding":"『若遇上早死的王』前提未成立：dad 全程 D_steps=400 活；"
             "步数维参与 %d 行、致胜 0。探针未触发，不冒充已验致胜"%len(act)},
 "low_g_kids":{"per_gen":[{"gen":t["gen"],"min":round(a,3),"max":round(b,3)}
                          for t,a,b in zip(tr,gm,gh)],"lowest":round(min(gm),3),
   "finding":"width=0.40 下低 g 子确被产出(最低 %s，gen0 理论下界 0.782)，"
             "但『D 场活得更久』在 E_D=0.45 下不成立：gen0 有 10 步死、"
             "gen1/2 有 6 步死，低 g 未带来更长存活"%round(min(gm),3)},
 "other_checks":{"case":{"rows":len(ars),"distinct":len(cnt),"duplicated":len(dup)},
   "bd_duplicates":bddup,
   "dead_crown":[],"last":{"rule":last["rule"],"E":last["E_D_consumed"],
      "E_after":last["E_D_after_feedback"],"final_E_D":st["final_E_D"]},
   "stop":{"reason":st["reason"],"g_peak":max(t["dad_now"]["g"] for t in tr),
           "threshold":2.9,"extinct_run_peak":max(t["extinct_run"] for t in tr)},
   "pool_width":{"gen_pool":sorted(set(b["pool"] for b in genrows)),
                 "gen_width":sorted(set(b["width"] for b in genrows)),
                 "stop_pool":st["pool"],"stop_width":st["width"]},
   "finding":"契约债修复(27行/27串/0重复)确认；死王当朝为空；"
             "末代 rule=保持，docstring『final_E_D 可能未被下一代消费』字面兑现、"
             "反馈先行改变末代档位触发样本仍缺席；"
             "吸收态(g≥2.9)未触发只验到未达；gens=24 封顶未用尽停行仍必入册；"
             "pool=9/width=0.40 各处字面一致；B_d 同分标量 min 不比较 dict"},
 "sameseed_probe":{"design":"固定 seed=4500+10*gen+b(v4.5 带)、broods=3、dial 不变，"
   "唯一变量 width 0.20→0.40；用壳级 Homeostat 重放同一规则，非片段执行",
   "file":{"path":pl,"lines":len(p20["trace"])+len(p40["trace"])},
   "width020":{"stop":p20["stopped"],"gen":p20["gen"],
     "reached":sorted({t["E_D_consumed"] for t in p20["trace"]}),
     "g_peak":max(t["dad_now"]["g"] for t in p20["trace"]),
     "gens":[{"gen":t["gen"],"E":t["E_D_consumed"],"P":t["wins_pareto"],
              "L":t["wins_living"],"steps":t["kids_steps"]} for t in p20["trace"]]},
   "width040":{"stop":p40["stopped"],"gen":p40["gen"],
     "reached":sorted({t["E_D_consumed"] for t in p40["trace"]}),
     "g_peak":max(t["dad_now"]["g"] for t in p40["trace"]),
     "gens":[{"gen":t["gen"],"E":t["E_D_consumed"],"P":t["wins_pareto"],
              "L":t["wins_living"],"steps":t["kids_steps"]} for t in p40["trace"]]},
   "reproduces_v45_main":rep,
   "finding":"width=0.20 探针逐代复现 v4.5 主跑=%s，强校验壳级 width 适配与 v4.1 适配等价；"
             "同 seed 单变量下 width 增大%s"%(
     rep,"的效应见两流到达档/停代/g峰对比，不冒充片段级结论")},
 "shadow_agree":defm["shadow_agree"],
 "discipline":"本行只据已入册行/隔离探针复算，未新增 stream/arena 行、未重跑片段、未改链上旧行",
 "scope":"仅追加本行 + 隔离探针账本；变形行、首跑 31 行、stream_v46_lineage.jsonl 及此前所有文件原样未改"}
sha=led.append(rec)
v=verify(led.path)
print("\n细核行 sha=",sha)
print("FINAL VERIFY:",json.dumps(v,ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
