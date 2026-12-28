#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.20 续写：契约行 + 1964 行两臂 96 代主跑已入册，壳在 strong_check 处
NameError: name 'k' is not defined(rc=1) 使后续缺席。
不重跑 stream_v420、不重复 append 任何 case=420 行；只读已入册行复算
(a) 强校验 / (c) 等时对照 / 影子流 / 四组读数，并补变形行 + 壳疏漏登记行。
遵守 R1(键字符串化) / R2(tee -a 留档)。"""
import json
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v420_接单件 import (arm_rows, v418_rows, strong_check,
                                dom_gen_readings, isotime, shadow_arm)

dad0 = {"g": 1.303, "cap": 1.914, "arena_seed": 42, "lineage_seed": 33}

led = Ledger("ledger.jsonl")
allrows = bodies(led.path)
new = allrows[2213:]
contract = [b for b in allrows[2212:2213] if b.get("case") == "long_stream_channel_and_rules"][0]
csha = [l for l in Path(led.path).read_text(encoding="utf-8").splitlines() if l.strip()][2212]
csha = json.loads(csha)["sha"]
print(f"[续写] 主账本={len(allrows)} 链错={verify(led.path)['errors']} ; "
      f"主跑已入册={len(new)} 行 ; 契约行 sha={csha}")
print("[壳疏漏] 接单件首跑 rc=1 NameError: name 'k' is not defined "
      "(strong_check 内 key 函数残留形参 k)，发生在 1964 行已入册之后；"
      "只修该处、由本脚本续写，不重跑 stream_v420")

A = {k: arm_rows(new, k) for k in (1.0, 1.2)}
B = {k: v418_rows(allrows, k) for k in (1.0, 1.2)}
D = {k: dom_gen_readings(A[k]) for k in (1.0, 1.2)}

# ---- (a) 强校验 ----
SC = {k: strong_check(A[k], B[k]) for k in (1.0, 1.2)}
for k in (1.0, 1.2):
    s = SC[k]
    print(f"[(a) 强校验 k={k}] 前24代逐代={s['per_gen_equal']} spore={s['spore_sequence_equal']} "
          f"arena {s['arena_pairs']} 对={s['arena_equal']} ⇒ all_pass={s['all_pass']}")
sc_all = all(SC[k]["all_pass"] for k in (1.0, 1.2))

# ---- (c) 等时 ----
ISO = isotime(A[1.0], A[1.2])
print(f"[(c) 等时] 差={ISO['diffs']} 首→末={ISO['trend_first_to_last']} "
      f"单调不减={ISO['monotone']}")

# ---- 影子流 96 代 ----
SH = {k: shadow_arm(dad0, k, gens=96) for k in (1.0, 1.2)}
shadow_ok = {}
for k in (1.0, 1.2):
    tr, g = SH[k]["trace"], A[k]["gen"]
    shadow_ok[k] = {
      "per_gen": len(tr) == len(g) and all(
          a["gen"] == b["gen"] and a["dyn"] == b["dyn"]
          and a["E_D"] == b["E_D"] and a["kids_steps"] == b["kids_steps"]
          and a["wins_pareto"] == b["wins_pareto"]
          and a["wins_living"] == b["wins_living"]
          and a["dad_now"] == b["dad_now"] for a, b in zip(tr, g)),
      "turn_rows": [{kk: t[kk] for kk in ("gen","dyn","spore","new_dad","dead_kings")}
                    for t in SH[k]["turns"]] ==
                   [{kk: t[kk] for kk in ("gen","dyn","spore","new_dad","dead_kings")}
                    for t in A[k]["turn"]],
      "stop_row": (SH[k]["stop"]["reason"] == A[k]["stop"][0]["reason"]
                   and SH[k]["stop"]["dynasties"] == A[k]["stop"][0]["dynasties"]
                   and SH[k]["stop"]["final_dad"] == A[k]["stop"][0]["final_dad"]
                   and SH[k]["stop"]["final_E_D"] == A[k]["stop"][0]["final_E_D"])}
    print(f"[影子 k={k}] {json.dumps(shadow_ok[k], ensure_ascii=False)}")
sh_all = all(all(v.values()) for v in shadow_ok.values())

# ---- 四组读数 ----
R = {
  "R1_strong_check_a": {str(k): SC[k] for k in (1.0, 1.2)},
  "R2_new_domain_b": {str(k): D[k] for k in (1.0, 1.2)},
  "R3_isotime_c": ISO,
  "R4_dynasty_d": {
    "turnovers": [D[1.0]["turnovers"], D[1.2]["turnovers"]],
    "dynasties": [D[1.0]["dynasties"], D[1.2]["dynasties"]],
    "reached": [D[1.0]["reached_E"], D[1.2]["reached_E"]],
    "reached_049_050": [sorted({e for e in D[1.0]["reached_E"] if e >= 0.49}),
                        sorted({e for e in D[1.2]["reached_E"] if e >= 0.49})],
    "absorbing": [D[1.0]["stop"] == "吸收态", D[1.2]["stop"] == "吸收态"],
    "stop": [D[1.0]["stop"], D[1.2]["stop"]],
    "spore_counts": [sorted([[v, D[1.0]["spore"].count(v)]
                             for v in set(D[1.0]["spore"])]),
                     sorted([[v, D[1.2]["spore"].count(v)]
                             for v in set(D[1.2]["spore"])])]},
}
for k in (1.0, 1.2):
    d = D[k]
    print(f"[臂 k={k}] gens={d['gens']} arena={d['arena_rows']} 峰={d['g_peak_dadnow']}"
          f"@gen{d['peak_gen']} max_crowned_g={d['max_crowned_g']} "
          f"g>=1.97={len(d['g_ge_197'])} g>=2.0={len(d['g_ge_20'])} "
          f"到达={d['reached_E']} stop={d['stop']}")

# ---- 变形行：finding 在四组读数之后由实测生成（禁预填） ----
d1, d2 = D[1.0], D[1.2]
finding = [
  f"长流件 stream_v420 真跑(片段函数体一字未动)：两臂各 96 代、主账本新增 "
  f"{len(new)} 行(契约行先入册 sha={csha[:16]}…)；96 代影子流逐代/更替/停行全一致={sh_all}",
  f"(a) 强校验：前 24 代逐代复现 v4.18 两臂——"
  f"k1.0 逐代={SC[1.0]['per_gen_equal']} spore={SC[1.0]['spore_sequence_equal']} "
  f"arena {SC[1.0]['arena_pairs']} 对={SC[1.0]['arena_equal']}；"
  f"k1.2 逐代={SC[1.2]['per_gen_equal']} spore={SC[1.2]['spore_sequence_equal']} "
  f"arena {SC[1.2]['arena_pairs']} 对={SC[1.2]['arena_equal']} ⇒ 整体={sc_all}；"
  "忽略 task/lineage/prev_sha/case 标签差，steps/P/L/dyn/E_D/dad/spore 序列全等",
  f"(b) 新域：96 代 dad_now.g 峰 k1.0={d1['g_peak_dadnow']}@gen{d1['peak_gen']}、"
  f"k1.2={d2['g_peak_dadnow']}@gen{d2['peak_gen']}；"
  f"stop 行 max_crowned_g={d1['max_crowned_g']}/{d2['max_crowned_g']}"
  f"（仅 wins_living 加冕，不含孢子新王）；"
  f"g>=1.97 加冕代={len(d1['g_ge_197'])}/{len(d2['g_ge_197'])}、"
  f"g>=2.0 加冕代={len(d1['g_ge_20'])}/{len(d2['g_ge_20'])}；"
  "1.97/1.825 是样本还是渐近线按此读数判定，不预填判词",
  f"(c) 等时对照：节点 24/48/72/96 累计峰值差={ISO['diffs']}，"
  f"首→末={ISO['trend_first_to_last']}、单调不减={ISO['monotone']}"
  "（口径：各节点前累计 dad_now.g 峰值之差，非该代瞬时差）",
  f"(d) 王朝统计：更替={R['R4_dynasty_d']['turnovers']}、"
  f"dynasties={R['R4_dynasty_d']['dynasties']}、到达档="
  f"{R['R4_dynasty_d']['reached']}、≥0.49 档="
  f"{R['R4_dynasty_d']['reached_049_050']}、吸收态="
  f"{R['R4_dynasty_d']['absorbing']}、stop={R['R4_dynasty_d']['stop']}",
  "噪声分叉口径照 v4.18：k_trig 改触发即改 rng 消费次数与噪声史，"
  "两臂是机器变体对机器变体，不冒充纯阈值因果；"
  "壳用 functools.partial 每臂重绑 globals()['arena_v38']"
  "（本轮唯一 globals 绑定，契约行登记），复用 v4.18 组件未改",
  "R1/R2 生效(v4.19 契约)：本轮入册键全字符串化、Counter 转 sorted items；"
  "壳脚本重定向用 tee -a 留档，禁止 > 覆盖；"
  "链上 line2200 错误永久保留、不回改不覆盖",
  "四组读数全部由实测行/影子复算计算；本行 finding 在两臂主跑+(a) 强校验+"
  "(c) 等时对照+影子复算+四组读数之后生成，无预填、无模板预判措辞"
  "（对应片段『finding 禁预填』）",
  "只读自检：不新建内核、不跑新格、不改此前接单件/片段；"
  "只测两臂 96 代封顶、seed 带 4700、池 9、±20%、k_trig∈{1.0,1.2}，"
  "不外推更长流代/更大 k_trig；max_crowned_g 与 dad_now.g 峰值口径分列不混",
]
rec = {"task": "变形", "by": "本机执行者(v4.20 长流接单)",
       "change": "接入 stream_v420(函数体一字未动)；契约行(注入通道+R1/R2+读数定义)"
                 "先入册；真跑 1.0/1.2 两臂各 96 代 + 前 24 代复现 v4.18 强校验 + "
                 "96 代影子流 + 四组读数进本变形行；finding 在读数后由实测生成(禁预填)；"
                 "不扩代",
       "contract_sha": csha,
       "dad0": dad0, "seed_band": "4700+10*gen+b", "rng": "Random(4700)",
       "new_rows": len(new),
       "strong_check": {str(k): SC[k] for k in (1.0, 1.2)},
       "shadow_agree": {str(k): shadow_ok[k] for k in (1.0, 1.2)},
       "arms": {str(k): D[k] for k in (1.0, 1.2)},
       "four_readings": R,
       "finding_rule": "禁预填：finding 在四组读数之后据实测变量构造",
       "finding": finding,
       "shell_self_correction": {"rc": 1,
         "err": "NameError: name 'k' is not defined (strong_check 内 key 残留形参 k)",
         "appended_before_error": 1964 + 1,
         "fix": "修 key(s) 去掉 k 形参；由 stream_v420_book.py 续写，不重跑 stream_v420",
         "log_kept": True, "log": "stream_v420_run.log (tee -a，traceback 留档)"},
       "cap_note": "门封顶 gen>=5 指生产者代次；本件是流件，"
                   "不调用 self_catalyze、gen4 不生成、流代血统不入账本行",
       "scope": "变形只发生在本主账本行；stream_v420_原文.py.txt、"
                "stream_v418_接单件.py、homeostat_v23.py、homeostat_gen0/1/2/3.py "
                "及此前接单件/片段原样未改"}
sha = led.append(rec)
print(f"\n[变形行] sha={sha}")

# ---- 壳疏漏登记行（历轮风格，append-only） ----
rec2 = {"task": "变形补充(壳疏漏登记)", "by": "本机执行者(v4.20 链核)",
        "change": "登记接单件首跑 NameError；只修壳、不重跑主流程、不改旧行",
        "finding": [
          "stream_v420_接单件.py 首跑 rc=1 NameError: name 'k' is not defined"
          "（strong_check 的 key(s,k) 残留形参但调用未传）；错误发生在契约行 + "
          "1964 行两臂 96 代主跑全部入册之后、强校验/变形行生成处",
          "R2 生效：本轮 tee -a 留档，traceback 完整保留在 stream_v420_run.log；"
          "不像 v4.11/v4.13-16/v4.18 那样被 > 覆盖丢失",
          "修法：key(s) 去掉 k 形参(py_compile OK)；由 stream_v420_book.py "
          "只读续写强校验/等时对照/影子流/四组读数/变形行，"
          "不重复 append 任何 case=420 行、不重跑片段",
          "append-only 不回改、不回填；链上 line2200 错误仍唯一且永久保留",
        ],
        "shell_self_correction": {"n": 1, "err": "NameError: name 'k' is not defined",
          "appended_before_error": 1965, "log_kept": True,
          "log": "stream_v420_run.log", "fix": "key(s) 去形参；book 脚本续写"},
        "append_only": True,
        "scope": "仅追加本行；此前所有文件与链上旧行原样未改"}
sha2 = led.append(rec2)
v = verify(led.path)
print(f"[壳疏漏行] sha={sha2}")
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("错误仅2200行:", v["errors"] == ["line2200: sha mismatch"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:460])
print("\nSTREAM_V420_BOOK", "PASS" if v["errors"] == ["line2200: sha mismatch"]
      and sc_all and sh_all else "FAIL")
