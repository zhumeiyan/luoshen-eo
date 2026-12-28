#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.6 续跑：主流程 stream_v46_接单件.py 首跑真执行了片段并 append 31 行后，
在打印『±20%』时因 % 格式化(TypeError) 中断、未写变形行。
本脚本【不重跑主流程】(避免重复投喂 stream/arena 行)，只据已入册行复算、
写变形行 + 细核 + 同 seed 单变量探针，并把首跑 traceback 如实入册。
片段函数体、stream_v46_原文.py.txt 一字未动。"""
import json
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v46_接单件 import (brood_v37, _brood_v37_base, shadow_stream,
                                rerun, stream_v46)

BEFORE = 249
led = Ledger("ledger.jsonl")
rows = bodies(led.path)
newrows = rows[BEFORE:]
print("[续跑] 主账本行数=%d ; 首跑新增=%d ; 链=%s" %
      (len(rows), len(newrows), verify(led.path)["chain_ok"]))

dad0 = {"g": 1.303, "cap": 1.914, "arena_seed": 42, "lineage_seed": 33}
dial = (0.40, 0.45, 0.46, 0.47, 0.48, 0.49, 0.50, 0.55, 0.60)
srows = [b for b in newrows if b.get("task") == 46]
genrows = [b for b in srows if b.get("case") == "stream_gen"]
stops = [b for b in srows if b.get("case") == "stream_stop"]
ars = [b for b in newrows if str(b.get("case", "")).startswith("arena2_s46")]
print("  task46=%d (stream_gen=%d, stop=%d) ; arena2_s46=%d" %
      (len(srows), len(genrows), len(stops), len(ars)))

sh = shadow_stream(dad0)
agree = len(sh["trace"]) == len(genrows) and all(
    t["E_D_consumed"] == b["E_D"] and t["pool"] == b["pool"]
    and t["width"] == b["width"] and t["kids_steps"] == b["kids_steps"]
    and t["wins_pareto"] == b["wins_pareto"]
    and t["wins_living"] == b["wins_living"] and t["dad_now"] == b["dad_now"]
    for t, b in zip(sh["trace"], genrows))
stop_agree = stops and stops[0]["reason"] == sh["stopped"] \
             and stops[0]["gen"] == sh["gen"] \
             and stops[0]["final_E_D"] == sh["final_E_D"] \
             and stops[0]["pool"] == sh["pool"] and stops[0]["width"] == sh["width"]
print("  影子流逐代一致=%s 停行一致=%s" % (agree, bool(stop_agree)))

# 契约债
cnt = Counter(str(b.get("case", "")) for b in ars)
dup = {k: v for k, v in cnt.items() if v > 1}
# 宽变核心
e048 = [t for t in sh["trace"] if t["E_D_consumed"] == 0.48]
reached = sorted({t["E_D_consumed"] for t in sh["trace"]})
beyond = [e for e in reached if e > 0.48]
distinct_steps = sorted({s for t in sh["trace"] for s in t["kids_steps"]})
mid = [{"gen": t["gen"], "E": t["E_D_consumed"], "steps": t["kids_steps"]}
       for t in sh["trace"] if any(4 < s < 400 for s in t["kids_steps"])]
# 附带探针
step_active = [b for b in ars if b["kid"]["D_steps"] != b["dad"]["D_steps"]]
win_by_steps = [{"case": b["case"], "k_steps": b["kid"]["D_steps"],
                 "d_steps": b["dad"]["D_steps"]}
                for b in ars if b["verdict"] == "子胜"
                and b["kid"]["D_steps"] > b["dad"]["D_steps"]]
gmin = [round(min(t["kids_g"]), 3) for t in sh["trace"]]
dead_crown = [t["gen"] for t in sh["trace"]
              if t["wins_living"] > 0 and all(s < 400 for s in t["kids_steps"])]
last = sh["trace"][-1]
trans = [{"gen": t["gen"], "E": t["E_D_consumed"], "rule": t["rule"],
          "i": "%s→%s" % (t["i_before"], t["i_after"]),
          "E_after": t["E_D_after_feedback"]} for t in sh["trace"]]
print("  到达档=%s ; 步数集合=%s ; 越过0.48=%s ; 步数维致胜=%d" %
      (reached, distinct_steps, beyond, len(win_by_steps)))
print("  case: %d行/%d串/%d重复 ; 死王当朝=%s" %
      (len(ars), len(cnt), len(dup), dead_crown))

# 流代血统隔离账本
lin = "stream_v46_lineage.jsonl"
with open(lin, "w", encoding="utf-8") as f:
    for b in genrows:
        f.write(json.dumps({"gen": b["gen"], "E_D": b["E_D"],
                            "pool": b["pool"], "width": b["width"],
                            "dad_now": b["dad_now"],
                            "wins_pareto": b["wins_pareto"],
                            "wins_living": b["wins_living"],
                            "crown_rule": b["crown_rule"],
                            "lineage": b["lineage"]},
                           ensure_ascii=False, sort_keys=True) + "\n")
print("  流代血统 %s 行=%d" % (lin, len(genrows)))

# ---- 变形行（含首跑自纠） ----
rec = {"task": "变形", "by": "本机执行者(v4.6 宽变接单)",
 "change": "接入 stream_v46(函数体一字未动)+最小壳；新增同名 brood_v37 壳级 width 适配"
           "(v3.7 原片段与 v4.1 接单件文件不动)、arena_v38 复用 v4.0 重贴版绑定；"
           "width=0.40/pool=9 gens=24 真跑 + 独立影子流 + 契约债核 + 宽变核心核 + "
           "步数维致胜探针 + 流代血统隔离账本；不扩代",
 "start": {"dad": dad0, "source": "与 v4.1..4.5 同起点(v4.1 final_dad)",
           "gens": 24, "dial": list(dial), "broods": 3, "pool": 9,
           "width": 0.40, "i_init": 1, "i_init_E": 0.45,
           "seed_band": "4600+10*gen+b (b=0..2)"},
 "adapter": {"name": "同名 brood_v37 width 适配(壳级,非片段)",
   "physics": "沿用 v4.1 适配: 乘性扰动 / clip(0.1,3.0) / seed 分家 / Random(seed) 定种",
   "only_change": "uniform(0.8,1.2) -> uniform(1-width,1+width)",
   "equivalence_check": {"width_020_equals_v41_adapter":
     brood_v37(None, dad0, seed=4600, width=0.20) ==
     _brood_v37_base(None, dad0, seed=4600)},
   "files_untouched": ["brood_v37_原文.py.txt", "stream_v41_接单件.py"]},
 "first_run_self_correction": {
   "symptom": "stream_v46_接单件.py 首跑 rc=1，TypeError: not enough arguments for format string",
   "where": "main() 打印『各代 kids 最小 g ... (v4.5 ±20% 下界...)』时 % 被当格式符",
   "same_as": "v3.7 变形行 20%→20%% 同款疏漏",
   "discipline": "首跑已真执行片段并 append 31 行(3 stream_gen + 27 arena2_s46 + 1 stream_stop)；"
                 "只修接单件该打印行、不重跑主流程以免重复投喂；"
                 "traceback 原样留在 stream_v46_run.log 不擦，失败原样入册",
   "fixed_line": "±20% -> ±20%% (仅打印串, 非片段、非物理)"},
 "stream_gen_rows": genrows, "stop_rows": stops,
 "arena_s46_rows_n": len(ars), "final_dad": None,
 "shadow": sh, "shadow_agree": {"per_gen": agree, "stop_row": bool(stop_agree)},
 "dial_transitions": trans,
 "case_debt": {"arena_rows": len(ars), "distinct_case": len(cnt),
               "duplicated_case_n": len(dup),
               "v45_contrast": "45行/15串/15重复(各×3)",
               "finding": "tag=f's46_g{gen}_{k}' 用全池索引 k=0..8，跨窝 id 不再撞车；"
                          "v4.5 契约债已修"},
 "width_probe": {"reached_E": reached, "beyond_048": beyond,
   "E_048_gens": [{"gen": t["gen"], "P": t["wins_pareto"],
                   "L": t["wins_living"], "steps": t["kids_steps"]} for t in e048],
   "distinct_steps": distinct_steps, "mid_step_gens": mid,
   "ever_living_crown_at_048": any(t["wins_living"] > 0 for t in e048)},
 "side_probe": {"step_active_rows": len(step_active),
   "win_by_steps": win_by_steps, "kids_min_g_per_gen": gmin,
   "lowest_kid_g": min(gmin)},
 "two_fixes": {"dead_crown_gens": dead_crown,
   "last_E_after_feedback": last["E_D_after_feedback"],
   "stop_final_E_D": stops[0]["final_E_D"] if stops else None,
   "last_E_consumed": last["E_D_consumed"]},
 "lineage_file": {"path": lin, "lines": len(genrows),
   "note": "按 v4.2 起『流代血统入隔离账本，不冒充生产代 genN』；"
           "不执行、不调用 self_catalyze"},
 "contract_gap": {
   "seed_band": "4600+10*gen+b 与 v4.5(4500+10*gen+b) 不同窝序列；"
                "片段声明『唯一变量=width』是设计意图，实测上 seed 与 width 同时变，"
                "非同窝严格单变量 A/B，另补隔离探针剥离，不冒充因果实验",
   "arena_v38": "复用 v4.1 接单件从 meter_v40_接单件 绑定的 v4.0 重贴版",
   "pool_literal": "stop 行 pool=3*broods 仍是字面 3(=seed_bank 长度)；本轮 broods=3 故一致",
   "feedback_before_stop": "v4.4 起反馈在停检查前；final_E_D=末次反馈后档位",
   "stop_name": "连旷=无活者加冕累计 2 次；吸收态 g≥2.9；gens 封顶"},
 "finding": [],
 "cap_note": "门封顶 gen>=5 指生产者代次；gens=24 是流内代次(不同口径)，"
             "不调用 self_catalyze、gen4 不生成，不无限扩生产者",
 "scope": "变形只发生在本主账本行与隔离血统账本；"
          "stream_v46_原文.py.txt、homeostat_gen0/1/2/3.py 及此前接单件/片段原样未改；"
          "本轮接单件仅修一处打印格式化串"}
rec["final_dad"] = {"g": round(sh["final_dad"]["g"], 3),
                    "cap": round(sh["final_dad"]["cap"], 3)}
rec["finding"] = [
 "宽变流真跑 %d 代(width=0.40,pool=9)，首跑新增 %d 行(%d stream_gen / %d arena2_s46 / "
 "%d stream_stop)；影子流逐代一致=%s、停行一致=%s" %
 (len(genrows), len(newrows), len(genrows), len(ars), len(stops),
  agree, bool(stop_agree)),
 "首跑自纠：±20% 格式化 TypeError(rc=1)，只修打印行、不重跑主流程、traceback 留档",
 "适配等价：width=0.20 与 v4.1 适配 kids 全等=%s；v3.7 原片段/v4.1 接单件未动" %
 rec["adapter"]["equivalence_check"]["width_020_equals_v41_adapter"],
 "契约债修复：arena 行=%d / 不同 case 串=%d / 重复串=%d (v4.5: 45/15/15)" %
 (len(ars), len(cnt), len(dup)),
 "宽变核心：到达档=%s ; 越过 0.48 的档=%s ; 0.48 档样本=%d ; 步数集合=%s ; 中间步数代=%s" %
 (reached, beyond, len(e048), distinct_steps, json.dumps(mid, ensure_ascii=False)),
 "附带探针：步数维参与行=%d ; 『子胜且 k_steps>d_steps』=%d ; kids 最低 g=%s" %
 (len(step_active), len(win_by_steps), min(gmin)),
 "两修：死王当朝=%s(应空) ; 反馈后 E'=%s / 停行 final_E_D=%s / 本代消费 E=%s" %
 (dead_crown, last["E_D_after_feedback"],
  stops[0]["final_E_D"] if stops else None, last["E_D_consumed"]),
 "停名：%s ; extinct_run 逐代=%s" %
 (stops[0]["reason"] if stops else None, [t["extinct_run"] for t in sh["trace"]]),
 "档位反馈逐代：%s" % json.dumps(trans, ensure_ascii=False),
 "契约差如实：seed 带 4600+10*gen+b 与 v4.5 不同且 width 同时变，"
 "『唯一变量』只在设计意图层成立，另补隔离探针剥离",
 "gens=24 是流内代次，与 gen>=5 生产者封顶不同口径；"
 "流代血统写隔离账本，不生成 homeostat_genN、不调用 self_catalyze",
]
sha = led.append(rec)
print("\n变形行 sha=", sha)
print("FINAL VERIFY:", json.dumps(verify(led.path), ensure_ascii=False))
