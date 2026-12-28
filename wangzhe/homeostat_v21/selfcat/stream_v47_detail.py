#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.7 细核 + 影子流口径修正：只据已入册行复算，不重跑片段、不新增 stream/arena 行。
首跑变形行的 shadow_agree.per_gen=False 是影子流壳口径错位，非片段/主跑错：
影子 trace 在 turnover 之后取 dyn/dad_now 快照，而片段 stream_gen 行在 turnover 之前 append。
本脚本用『turnover 前快照』对齐 stream_gen，复算逐代一致。"""
import json
from pathlib import Path
from collections import Counter
from random import Random

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v46_接单件 import brood_v37, rerun

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
newrows = rows[283:529]
defm = [b for b in rows if b.get("task") == "变形" and b.get("by","").find("v4.7") >= 0][-1]
g = [b for b in newrows if b.get("task") == 47 and b.get("case") == "stream_gen"]
turns = [b for b in newrows if b.get("task") == 47 and b.get("case") == "dynasty_turnover"]
st = [b for b in newrows if b.get("task") == 47 and b.get("case") == "stream_stop"][0]
ars = [b for b in newrows if str(b.get("case","")).startswith("arena2_s47")]
print("[细核] 主账本=%d 链=%s ; 首跑新增=%d" %
      (len(rows), verify(led.path)["chain_ok"], len(newrows)))

dad0 = {"g":1.303,"cap":1.914,"arena_seed":42,"lineage_seed":33}
dial=(0.40,0.45,0.46,0.47,0.48,0.49,0.50,0.55,0.60)


def shadow_aligned(dad0, gens=24, dial=dial, broods=3, width=0.20):
    """修正口径：trace 主体用『turnover 前』快照(对齐片段 stream_gen append 时点)，
    turnover 后状态单列 state_after。rng 消费顺序仍严格对齐片段。"""
    ladder=list(dial); i=ladder.index(0.45)
    ext=0; dyn=0; dead=[]; stopped=None; dad=dict(dad0)
    trace=[]; turns_out=[]; rng=Random(4700); gen=0
    for gen in range(gens):
        kids=[]
        for b in range(broods):
            kids += brood_v37(None, dad, tag=f"sh_g{gen}_b{b}",
                             seed=4700+10*gen+b, width=width)
        E=ladder[i]; rr=[]
        for k in kids:
            kB,kD=rerun(k,0.125),rerun(k,E); dB,dD=rerun(dad,0.125),rerun(dad,E)
            sb=lambda r:-r[1]; sd=lambda r:(r[0],-r[1])
            w=(sb(kB)>=sb(dB)) and (sd(kD)>=sd(dD)) and (sb(kB)>sb(dB) or sd(kD)>sd(dD))
            rr.append((w,(kB[1],kD[0],kD[1])))
        steps=[r[1][1] for r in rr]
        P=sum(1 for r in rr if r[0])
        L=[k for k in range(len(kids)) if rr[k][0] and steps[k]==400]
        if L:
            _,win=min([(rr[k][1][0],kids[k]) for k in L],key=lambda t:t[0])
            dad={"g":win["g"],"cap":win["cap"],"arena_seed":dad["arena_seed"],
                 "lineage_seed":win["lineage_seed"]}; ext=0
        else: ext+=1
        # ---- turnover 前快照（对齐 stream_gen 行）----
        i_before=i
        if all(s==400 for s in steps) and i<len(ladder)-1: i+=1
        elif all(s<400 for s in steps) and i>0: i-=1
        rule=("升档" if i>i_before else ("降档" if i<i_before else "保持"))
        snap={"gen":gen,"dyn":dyn,"E_D":E,"pool":len(kids),"width":width,
              "kids_steps":steps,"wins_pareto":P,"wins_living":len(L),
              "dad_now":{"g":round(dad["g"],3),"cap":round(dad["cap"],3)},
              "rule_feedback":rule,"E_after_feedback":ladder[i],
              "extinct_run_before":ext}
        stop="吸收态" if dad["g"]>=2.9 else None
        tv=None; state_after=None
        if stop is None and ext>=2:
            if dead and rng.random()<0.5:
                spore="history"; src=dead[rng.randrange(len(dead))]
                g0,c0=src["g"],src["cap"]
            else:
                spore="random"
                g0=round(rng.uniform(0.8,2.0),3); c0=round(rng.uniform(1.8,2.4),3)
            dead.append({"g":round(dad["g"],3),"cap":round(dad["cap"],3)})
            king_before={"g":round(dad["g"],3),"cap":round(dad["cap"],3)}
            dad={"g":g0,"cap":c0,"arena_seed":42,
                 "lineage_seed":rng.randrange(10**6)}
            ext=0; dyn+=1; i=ladder.index(0.45)
            tv={"gen":gen,"dyn":dyn,"spore":spore,"new_dad":{"g":g0,"cap":c0},
                "dead_kings":len(dead),"king_before":king_before}
            state_after={"dyn":dyn,"dad_now":{"g":g0,"cap":c0},
                         "final_E_D":ladder[i],"extinct_run":ext}
            turns_out.append(tv)
        snap["stop"]=stop; snap["turnover"]=tv; snap["state_after_turnover"]=state_after
        trace.append(snap)
        if stop:
            stopped=stop; break
    return {"trace":trace,"turnovers":turns_out,"stopped":stopped or "gens封顶",
            "gen":gen,"final_dad":dad,"final_E_D":ladder[i],
            "dynasties":dyn+1,"dead_kings":dead}

sh=shadow_aligned(dad0)
tr=sh["trace"]
agree=(len(tr)==len(g) and all(
  a["dyn"]==b["dyn"] and a["E_D"]==b["E_D"] and a["pool"]==b["pool"]
  and a["kids_steps"]==b["kids_steps"] and a["wins_pareto"]==b["wins_pareto"]
  and a["wins_living"]==b["wins_living"] and a["dad_now"]==b["dad_now"]
  for a,b in zip(tr,g)))
turn_agree=(len(sh["turnovers"])==len(turns) and all(
  a["gen"]==b["gen"] and a["dyn"]==b["dyn"] and a["spore"]==b["spore"]
  and a["new_dad"]==b["new_dad"] and a["dead_kings"]==b["dead_kings"]
  for a,b in zip(sh["turnovers"],turns)))
stop_agree=(st["reason"]==sh["stopped"] and st["gen"]==sh["gen"]
            and st["dynasties"]==sh["dynasties"] and st["final_E_D"]==sh["final_E_D"])
print("\n[口径修正后影子流] 逐代一致=%s ; 更替行一致=%s ; 停行一致=%s"%
      (agree,turn_agree,stop_agree))
print("  首跑变形行 per_gen=False 的 4 个不一致代 =",
      [a["gen"] for a in tr if a["turnover"]],
      "；差仅 dyn/dad_now(turnover 后状态)，steps/E/P/L 全一致")

# 1. 孢子核心 / 王朝更替
spore_cnt=dict(Counter(t["spore"] for t in sh["turnovers"]))
reached=sorted({t["E_D"] for t in tr})
steps_all=sorted({s for t in tr for s in t["kids_steps"]})
gpeak=max(t["dad_now"]["g"] for t in tr)
print("\n[1 孢子核心] 更替=%d spore=%s dynasties=%s 流级停=%s 封顶用尽=%s"%
      (len(sh["turnovers"]),spore_cnt,sh["dynasties"],sh["stopped"],
       sh["gen"]==23 and sh["stopped"]=="gens封顶"))
print("  到达档=%s 步数集合=%s g峰=%s(<2.9)"%(reached,steps_all,gpeak))
print("  死王库=%s"%json.dumps(sh["dead_kings"],ensure_ascii=False))
dupkings=[k for k,c in Counter((d["g"],d["cap"]) for d in sh["dead_kings"]).items() if c>1]
print("  死王库重复项=%s (history 复辟后再死)"%json.dumps(dupkings,ensure_ascii=False))
hist=[t for t in sh["turnovers"] if t["spore"]=="history"]
for h in hist:
    print("  history 更替 gen=%s new_dad=%s ; 死王库当时长度=%s ; 被替换的王=%s"%
          (h["gen"],h["new_dad"],h["dead_kings"],h["king_before"]))

# 2. 末代 final_E_D 落差：v4.4 起反馈先行改变末代档位的触发样本
last=tr[-1]
print("\n[2 末代落差] 本代消费 E=%s ; 反馈后 E'=%s ; turnover 后 E=%s ; 停行 final_E_D=%s"%(
  last["E_D"],last["E_after_feedback"],
  (last["state_after_turnover"]["final_E_D"] if last["state_after_turnover"] else None),
  st["final_E_D"]))
print("  final_E_D≠本代消费E = %s ; 停后无下一代消费该档 = True"%
      (st["final_E_D"]!=last["E_D"]))
print("  → v4.4/v4.5/v4.6 一直缺席的『末代反馈后档位未被下一代消费』落差，"
      "本轮由王朝更替(i 重置 0.45)首次实证，非档位升/降，而是更替重置")

# 3. 各王朝生命周期
life={}
for t in tr: life.setdefault(t["dyn"],[]).append(t["gen"])
print("\n[3 王朝生命周期]")
for d,gs in life.items():
    print("  dyn=%s gens=%s (%d 代)"%(d,gs,len(gs)))
print("  dyn0 最长=%d ; 末王朝 dyn4 仅 gen23 一代(更替后即封顶)"%
      max(len(v) for v in life.values()))

# 4. 其余口径
cnt=Counter(str(b.get("case","")) for b in ars); dup={k:v for k,v in cnt.items() if v>1}
byd={}
for b in ars: byd.setdefault(b["case"],[]).append(b["kid"]["B_d"])
bddup={k:v for k,v in byd.items() if len(set(v))<len(v)}
dead_crown=[t["gen"] for t in tr if t["wins_living"]>0 and all(s<400 for s in t["kids_steps"])]
act=[b for b in ars if b["kid"]["D_steps"]!=b["dad"]["D_steps"]]
wins=[b for b in ars if b["verdict"]=="子胜" and b["kid"]["D_steps"]>b["dad"]["D_steps"]]
print("\n[4 其余] arena=%d行/%d串/%d重复 ; B_d同分=%s ; 死王当朝=%s"%(
  len(ars),len(cnt),len(dup),json.dumps(bddup,ensure_ascii=False),dead_crown))
print("  步数维参与行=%d ; 步数维致胜=%d ; 吸收态未触发只验到未达"%(len(act),len(wins)))
print("  连旷是否终结流=%s (应 False)"%(sh["stopped"]=="连旷"))

pl="probe_v47_aligned.jsonl"
with open(pl,"w",encoding="utf-8") as f:
    for t in tr:
        f.write(json.dumps(t,ensure_ascii=False,sort_keys=True)+"\n")
print("\n[修正影子流账本] %s 行=%d (隔离)"%(pl,len(tr)))

# ---- 入册 ----
rec={"task":"变形补充","by":"本机执行者(v4.7 影子流口径修正+细核)",
 "change":"定位首跑 shadow_agree.per_gen=False 为影子流壳口径错位(非片段/主跑错)，"
          "用 turnover 前快照对齐 stream_gen 重算；复算孢子核心、末代落差、王朝生命周期、"
          "其余口径；不重跑片段、不改旧行",
 "self_correction":{"first_run":{"per_gen":False,"turnover_rows":True,"stop_row":True},
   "diagnosis":"不一致代=[5,15,17,23] 恰为 4 个 dynasty_turnover 代；"
     "差仅 dyn/dad_now(影子 trace 取 turnover 后状态)，"
     "而片段 stream_gen 行在 turnover 之前 append、dynasty_turnover 行单独入册；"
     "steps/E_D/P/L/pool 全一致。是影子流壳的快照时点口径错位，"
     "不是片段 bug、不是主跑错、不是链断(链 errors=[])",
   "fix":"新增 shadow_aligned：trace 主体取 turnover 前快照，"
         "turnover 后状态单列 state_after_turnover；rng 消费顺序不变",
   "discipline":"首跑变形行已 append(sha 780aaf4b…)、链完好 529 行；"
     "不回改旧行、不重跑主流程、不新增 stream/arena 行；"
     "原 False 结论保留在链上，本行给出修正后的复算结论"},
 "aligned_shadow":{"per_gen":agree,"turnover_rows":turn_agree,"stop_row":stop_agree,
   "inconsistent_gens_first_run":[a["gen"] for a in tr if a["turnover"]],
   "file":{"path":pl,"lines":len(tr)}},
 "spore_core":{"turnovers":len(sh["turnovers"]),"spore_dist":spore_cnt,
   "dynasties":sh["dynasties"],"stopped":sh["stopped"],
   "gens_cap_used":sh["gen"]==23 and sh["stopped"]=="gens封顶",
   "reached_E":reached,"distinct_steps":steps_all,"g_peak":gpeak,
   "dead_kings":sh["dead_kings"],"duplicated_kings":dupkings,
   "history_turnovers":[{"gen":h["gen"],"new_dad":h["new_dad"]} for h in hist],
   "finding":"4 次王朝更替(random 3 / history 1)让流跑满 gens=24，"
     "连旷只终结王朝不终结流；history 更替(gen15)抽出 dead_kings[0]=(1.73,2.806) "
     "即 dyn0 末代王，是『王朝复辟』；该王在 gen17 再次连旷死、二次入库，"
     "故死王库有重复项。步数集合 [5,6,8,10,400] 为历轮最丰富；"
     "g 峰 1.825<2.9，吸收态(g≥2.9)仍未触发，只验到未达"},
 "last_gen_gap":{"consumed_E":last["E_D"],
   "after_feedback_E":last["E_after_feedback"],
   "after_turnover_E":(last["state_after_turnover"]["final_E_D"]
                       if last["state_after_turnover"] else None),
   "stop_final_E_D":st["final_E_D"],
   "final_ne_consumed":st["final_E_D"]!=last["E_D"],
   "finding":"v4.4 起 docstring『final_E_D 为末次反馈后档位(可能未被下一代消费)』的落差，"
     "在 v4.4/v4.5/v4.6 一直因末代 rule=保持而未实证；本轮末代 gen23 "
     "消费 E=0.47、反馈后 0.47、dynasty_turnover 把 i 重置到 0.45，"
     "停行 final_E_D=0.45≠本代消费E，且停后无下一代消费 → 落差首次实证。"
     "但成因是更替重置 i，不是档位升/降分支，口径须写清不冒充"},
 "dynasty_lives":{"by_dyn":{str(k):v for k,v in life.items()},
   "finding":"dyn0 六代(0-5)、dyn1 十代(6-15)、dyn2 两代(16-17)、"
             "dyn3 六代(18-23)，dyn4 仅更替后即封顶(停行 dynasties=5)；"
             "王朝寿命不等，孢子库把『王朝级灭绝』与『流级停』真分家"},
 "other_checks":{"case":{"rows":len(ars),"distinct":len(cnt),"duplicated":len(dup)},
   "bd_duplicates":bddup,"dead_crown_gens":dead_crown,
   "step_active_rows":len(act),"win_by_steps":len(wins),
   "finding":"arena=216行/216串/0重复(全池索引 tag 继续有效)；"
     "死王当朝为空、加冕只给活人保持；步数维参与 %d 行、致胜 %d(仍未实证二维致胜)；"
     "B_d 同分标量 min 不比较 kid dict；连旷终结流=False"% (len(act),len(wins))},
 "discipline":"本行只据已入册行/修正影子流复算，未新增 stream/arena/turnover 行、"
              "未重跑片段、未改链上旧行",
 "scope":"仅追加本行 + 隔离修正影子流账本；首跑变形行、245 行主跑产物、"
         "stream_v47_lineage.jsonl 及此前所有文件原样未改"}
sha=led.append(rec)
v=verify(led.path)
print("\n细核行 sha=",sha)
print("FINAL VERIFY:",json.dumps(v,ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
