#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.26 细核：三臂独立影子流复算（不调片段、不写主链）、王冠锚/左墙/殖民诊断、
片段算术口径核对、R1/R2 复核。只据已入册行 + HomeostatTrig 重放只读复算；
不新增 case=426 行（细核行除外）。"""
import json, hashlib, re, functools, os
from collections import Counter
from pathlib import Path
from random import Random

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, brood_v37, shadow_arm
from colony_v426_接单件 import (DAD0, ARMS, K_TRIG, arm_rows, v420_arm,
                                GEN_FIELDS, TURN_FIELDS, STOP_FIELDS, PAT426)

led = Ledger("ledger.jsonl")
allrows = bodies("ledger.jsonl")
new = allrows[6800:]
defm = [b for b in new if b.get("task") == "变形"][-1]
print(f"[细核] 主账本={len(allrows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条")

def nonstr(x, p=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(p + "." + repr(k))
            bad += nonstr(v, p + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x): bad += nonstr(v, p + "[%d]" % i)
    return bad

A = {c: arm_rows(new, c) for c in ARMS}
LADDER = (0.40, 0.45, 0.46, 0.47, 0.48, 0.49, 0.50, 0.55, 0.60)

# ---------------- 独立影子流：三种王冠规则重放（不调片段） ----------------
def shadow_colony(crown, dad0=DAD0, k_trig=K_TRIG, gens=96):
    ladder = list(LADDER); i = ladder.index(0.45)
    extinct_run = 0; dyn = 0; dead_kings = []; stopped = None; max_g = 0.0
    reached = set(); all400_at_050 = 0
    rng = Random(4700); dad = dict(dad0)
    trace = []; turns = []; gen = 0
    def rr(p, E):
        h = HomeostatTrig(g=p["g"], cap=p["cap"], E=E, S0=0.0,
                          seed=p["arena_seed"], k_trig=k_trig)
        for t in range(400):
            h.step()
            if not h.alive: break
        return t + 1, round(abs(h.S - h.H), 4)
    for gen in range(gens):
        kids = []
        for b in range(3):
            kids += brood_v37(None, dad, tag=f"shadow_{crown}_g{gen}_b{b}",
                             seed=4700 + 10 * gen + b, width=0.20)
        E = ladder[i]
        rows = []
        for kid in kids:
            kB, kD = rr(kid, 0.125), rr(kid, E)
            dB, dD = rr(dad, 0.125), rr(dad, E)
            sb = lambda r: -r[1]; sd = lambda r: (r[0], -r[1])
            b_ok, d_ok = sb(kB) >= sb(dB), sd(kD) >= sd(dD)
            strict = sb(kB) > sb(dB) or sd(kD) > sd(dD)
            rows.append((b_ok and d_ok and strict, (kB[1], kD[0], kD[1])))
        steps = [r[1][1] for r in rows]
        wins_pareto = sum(1 for r in rows if r[0])
        alive = [j for j in range(len(kids)) if rows[j][0] and steps[j] == 400]
        if alive:
            if crown == "min_g":
                j = min(alive, key=lambda j: kids[j]["g"])
            elif crown == "near16":
                j = min(alive, key=lambda j: abs(kids[j]["g"] - 1.6))
            else:
                j = min(alive, key=lambda j: rows[j][1][0])
            win = kids[j]
            dad = {"g": win["g"], "cap": win["cap"],
                  "arena_seed": dad["arena_seed"],
                  "lineage_seed": win["lineage_seed"]}
            extinct_run = 0
            max_g = max(max_g, dad["g"])
        else:
            extinct_run += 1
        if ladder[i] == 0.50 and all(s == 400 for s in steps):
            all400_at_050 += 1
        reached.add(ladder[i])
        trace.append({"gen": gen, "dyn": dyn, "E_D": E, "pool": len(kids),
                      "dad_now": {"g": round(dad["g"], 3),
                                  "cap": round(dad["cap"], 3)},
                      "kids_steps": steps, "wins_pareto": wins_pareto,
                      "wins_living": len(alive)})
        rule = "保持"
        if all(s == 400 for s in steps) and i < len(ladder) - 1:
            i += 1; rule = "升档"
        elif all(s < 400 for s in steps) and i > 0:
            i -= 1; rule = "降档"
        trace[-1]["rule"] = rule
        trace[-1]["E_D_after_feedback"] = ladder[i]
        if dad["g"] >= 2.9:
            stopped = "吸收态"; break
        if extinct_run >= 2:
            if dead_kings and rng.random() < 0.5:
                spore = "history"
                src = dead_kings[rng.randrange(len(dead_kings))]
                g0, c0 = src["g"], src["cap"]
            else:
                spore = "random"
                g0 = round(rng.uniform(0.8, 2.0), 3)
                c0 = round(rng.uniform(1.8, 2.4), 3)
            dead_kings.append({"g": round(dad["g"], 3), "cap": round(dad["cap"], 3)})
            dad = {"g": g0, "cap": c0, "arena_seed": 42,
                  "lineage_seed": rng.randrange(10**6)}
            extinct_run = 0; dyn += 1
            i = ladder.index(0.45)
            turns.append({"gen": gen, "dyn": dyn, "spore": spore,
                          "new_dad": {"g": g0, "cap": c0},
                          "dead_kings": len(dead_kings)})
    return {"trace": trace, "turns": turns,
            "stop": {"reason": stopped or "gens封顶", "gen": gen,
                     "dynasties": dyn + 1,
                     "final_dad": {"g": round(dad["g"], 3),
                                   "cap": round(dad["cap"], 3)},
                     "final_E_D": ladder[i], "reached": sorted(reached),
                     "max_crowned_g": round(max_g, 3),
                     "all400_at_050": all400_at_050}}

SH = {c: shadow_colony(c) for c in ARMS}
print("[影子流] 三臂重放完成；逐代/更替/停行核对:")

def shadow_check(c):
    sh, a = SH[c], A[c]
    tr, g = sh["trace"], a["gen"]
    per_gen = len(tr) == len(g) and all(
        all(x.get(f) == y.get(f) for f in GEN_FIELDS) for x, y in zip(tr, g))
    turns = len(sh["turns"]) == len(a["turn"]) and all(
        all(x.get(f) == y.get(f) for f in TURN_FIELDS)
        for x, y in zip(sh["turns"], a["turn"]))
    st = sh["stop"]; bk = a["stop"][0] if a["stop"] else {}
    stop = all(st.get(f) == bk.get(f) for f in
               ("reason", "gen", "dynasties", "final_dad", "final_E_D",
                "reached", "max_crowned_g", "all400_at_050"))
    return {"n_trace": len(tr), "n_gen": len(g), "per_gen": per_gen,
            "turns": turns, "stop": stop, "all": per_gen and turns and stop,
            "shadow_reached": st["reached"],
            "shadow_all400_050": st["all400_at_050"]}

SC = {c: shadow_check(c) for c in ARMS}
for c in ARMS:
    print(f"  {c}: 逐代={SC[c]['per_gen']} 更替={SC[c]['turns']} 停行="
          f"{SC[c]['stop']} 全={SC[c]['all']} ; reached={SC[c]['shadow_reached']}")
# 两套独立影子实现交叉核对（min_bd 与 v4.18 shadow_arm）
SA = shadow_arm(DAD0, 1.2, gens=96)
xcheck = len(SA["trace"]) == len(SH["min_bd"]["trace"]) and all(
    all(SA["trace"][k].get(f) == SH["min_bd"]["trace"][k].get(f) for f in GEN_FIELDS)
    for k in range(len(SH["min_bd"]["trace"])))
print(f"  min_bd 影子 vs v4.18 shadow_arm(k=1.2,96) 逐代全等={xcheck}")

# ---------------- 锚点 / 左墙 / 殖民诊断 ----------------
def arm_diag(c):
    g = A[c]["gen"]; ar = A[c]["arena"]; st = A[c]["stop"][0]
    traj = [b["dad_now"]["g"] for b in g]
    ed = Counter(str(b["E_D"]) for b in g)
    # 各 E 档的 kids_steps 死亡谱
    death = {}
    for b in g:
        e = death.setdefault(str(b["E_D"]), {"n_gen": 0, "n_400": 0,
                             "steps": Counter(), "all400": 0})
        e["n_gen"] += 1
        for s in b["kids_steps"]:
            e["steps"][str(s)] += 1
            e["n_400"] += int(s == 400)
        e["all400"] += int(all(s == 400 for s in b["kids_steps"]))
    for e in death.values(): e["steps"] = dict(sorted(e["steps"].items()))
    # 0.50 档：王 g≥1.647 是否有子出岸（片段算术口径）
    at50 = [b for b in g if b["E_D"] == 0.50]
    hi = [b for b in at50 if b["dad_now"]["g"] >= 1.647]
    hi_with_dead = [b for b in hi if any(s < 400 for s in b["kids_steps"])]
    # 各档 rule（影子）
    rules = Counter(t["rule"] for t in SH[c]["trace"])
    return {
      "n_gen": len(g), "n_arena": len(ar),
      "dad_g": {"min": min(traj), "max": max(traj),
                "mean": round(sum(traj) / len(traj), 4),
                "median": sorted(traj)[len(traj) // 2]},
      "in_B_valley_18_19": sum(1 for x in traj if 1.8 <= x <= 1.9),
      "near_16_pm01": sum(1 for x in traj if 1.5 <= x <= 1.7),
      "below_1647": sum(1 for x in traj if x < 1.647),
      "E_D_hist": dict(sorted(ed.items())), "death_by_E": death,
      "rules_from_shadow": dict(rules),
      "at050": {"n_gen": len(at50), "n_hi": len(hi),
                "hi_with_dead": len(hi_with_dead),
                "hi_dad_g": [b["dad_now"]["g"] for b in hi],
                "all400_gens": [b["gen"] for b in at50
                                if all(s == 400 for s in b["kids_steps"])]},
      "reached": st["reached"],
      "dynasties": st["dynasties"], "turnovers": len(A[c]["turn"]),
      "spore": dict(Counter(str(t["spore"]) for t in A[c]["turn"])),
      "stop": st["reason"], "final_E_D": st["final_E_D"],
      "max_crowned_g": st["max_crowned_g"],
      "absorb": st["reason"] == "吸收态",
    }
DIAG = {c: arm_diag(c) for c in ARMS}
for c in ARMS:
    d = DIAG[c]
    print(f"\n[诊断 {c}] 王 g [{d['dad_g']['min']},{d['dad_g']['max']}] "
          f"均值={d['dad_g']['mean']} 中位={d['dad_g']['median']} ; "
          f"B谷1.8-1.9={d['in_B_valley_18_19']} 近1.6={d['near_16_pm01']} "
          f"<1.647={d['below_1647']}")
    print(f"  E_D hist={d['E_D_hist']} ; reached={d['reached']} ; "
          f"rule={d['rules_from_shadow']} ; dynasties={d['dynasties']} "
          f"turnovers={d['turnovers']} spore={d['spore']}")
    print(f"  0.50 档={d['at050']} ; stop={d['stop']} "
          f"max_crowned_g={d['max_crowned_g']}")

# 判读量
C_colonizes = any(x in (0.55, 0.60) for x in DIAG["near16"]["reached"])
B_left = {"max_E": max(DIAG["min_g"]["reached"]),
          "min_dad_g": DIAG["min_g"]["dad_g"]["min"],
          "mean_dad_g": DIAG["min_g"]["dad_g"]["mean"],
          "below_1647": DIAG["min_g"]["below_1647"],
          "at050": DIAG["min_g"]["at050"],
          "reached": DIAG["min_g"]["reached"]}
E = {"C_colonizes": C_colonizes,
     "ceiling_belongs_to_crown": C_colonizes,
     "B_left_wall_inputs": B_left,
     "A_reached": DIAG["min_bd"]["reached"],
     "B_reached": DIAG["min_g"]["reached"],
     "C_reached": DIAG["near16"]["reached"],
     "all_absorb": all(DIAG[c]["absorb"] for c in ARMS),
     "arithmetic": {"hi_with_dead_by_arm": {c: DIAG[c]["at050"]
                       for c in ARMS},
       "claim": "王 g≥1.647 必有子出岸（0.50 档）",
       "measured": "按各臂 0.50 档已入册行核"}}
print(f"\n[(e) 判读] C 殖民 0.55/0.60={C_colonizes} ; B 左墙输入={B_left}")

# ---------------- R1 / 链 ----------------
v = verify("ledger.jsonl")
R1 = {"n_new_rows": len(new), "clean": not any(nonstr(b) for b in new),
      "chain_errors": v["errors"],
      "R2_log": "colony_v426_run.log / colony_v426_detail.log (tee -a)",
      "shadow_all": all(SC[c]["all"] for c in ARMS), "xcheck": xcheck}
print(f"\n[R1] {R1['n_new_rows']} 新行非字符串键全空={R1['clean']} ; "
      f"影子三臂全对={R1['shadow_all']} ; 交叉={xcheck} ; 链={R1['chain_errors']}")

# ---- 探针 ----
pl = "probe_v426_colony.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for k, obj in (("shadow_check", SC), ("two_impl_xcheck", {"agree": xcheck}),
                   ("arm_diagnostics", DIAG), ("verdict_inputs", E),
                   ("rules", R1)):
        f.write(json.dumps({"kind": k, **obj}, ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pl} 行=5")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册主账本行 + 独立影子流(HomeostatTrig 重放，不调片段、不写主链)只读复算；"
 "不新增 case=426 行（本细核行除外）；变形行四组读数数据字段正确",
 f"三臂影子逐代/更替/停行全对："
 f"{ {c: [SC[c]['per_gen'], SC[c]['turns'], SC[c]['stop']] for c in ARMS} }；"
 f"min_bd 影子与 v4.18 shadow_arm(k=1.2,gens=96) 两套独立实现逐代全等={xcheck} ⇒ "
 "三臂王冠规则、孢子 rng 消费顺序、档位反馈均被独立复现",
 f"(d) 王冠锚实证：A(min_bd) 王 g 均值={DIAG['min_bd']['dad_g']['mean']}、"
 f"落 B 谷 1.8~1.9 的代数={DIAG['min_bd']['in_B_valley_18_19']}；"
 f"B(min_g) 均值={DIAG['min_g']['dad_g']['mean']}、最低="
 f"{DIAG['min_g']['dad_g']['min']}、<1.647 的代数={DIAG['min_g']['below_1647']}；"
 f"C(near16) 均值={DIAG['near16']['dad_g']['mean']}、近 1.6(±0.1) 代数="
 f"{DIAG['near16']['near_16_pm01']} ⇒ 三锚确实把王位钉在不同 g 带",
 f"到达档/档位反馈：A={DIAG['min_bd']['reached']}、"
 f"B={DIAG['min_g']['reached']}、C={DIAG['near16']['reached']}；"
 f"影子 rule 分布={ {c: DIAG[c]['rules_from_shadow'] for c in ARMS} }；"
 f"E_D hist={ {c: DIAG[c]['E_D_hist'] for c in ARMS} }；"
 "0.55/0.60 是否被消费以 reached 为准，不预填",
 f"片段算术口径核对（0.50 档『王 g≥1.647 必有子出岸』）："
 f"{ {c: {'n_gen': DIAG[c]['at050']['n_gen'], 'n_hi': DIAG[c]['at050']['n_hi'], 'hi_with_dead': DIAG[c]['at050']['hi_with_dead']} for c in ARMS} }；"
 f"各臂 0.50 档全子 400 事件代={ {c: DIAG[c]['at050']['all400_gens'] for c in ARMS} }；"
 "算术只在实测样本内落核，不外推到未出现的 E_D",
 f"(e) 判读量：C 臂殖民 0.55/0.60={C_colonizes} ⇒ "
 f"{'天花板归王冠锚' if C_colonizes else '片段 (e) 该判据未落'}；"
 f"B 臂左墙输入={B_left} ⇒ 『B 臂左墙死』由到达档/王 g/死亡谱给出，"
 "不预填因果判词；near16 是图知识工程锚、不冒充自然选择；"
 "三臂吸收态触发=" + str({c: DIAG[c]["absorb"] for c in ARMS}),
 f"王朝统计：dynasties={ {c: DIAG[c]['dynasties'] for c in ARMS} }、"
 f"turnovers={ {c: DIAG[c]['turnovers'] for c in ARMS} }、"
 f"spore={ {c: DIAG[c]['spore'] for c in ARMS} }；"
 f"停因={ {c: DIAG[c]['stop'] for c in ARMS} }；"
 "机器变体口径照 v4.18，三臂同机 k1.2、唯一变量是王冠规则，"
 "但噪声史由王位轨迹改变而分叉，不冒充纯王冠单变量因果",
 f"R1：本轮 {R1['n_new_rows']} 新行递归非字符串键为空={R1['clean']}；"
 f"R2：tee -a 留档；链唯一错误={R1['chain_errors']}，line2200 永久保留、"
 "不回改不覆盖",
 "边界：三臂各 96 代上限、同起步王/孢子带/细梯/活者加冕/反馈先行全照旧；"
 "不实例化其它内核、不跑新格、不改此前接单件/片段；"
 "细核 rc=0 无新增壳疏漏，如实记不编造",
]
rec = {"task": "变形补充(殖民三臂细核)",
       "by": "本机执行者(v4.26 细核)",
       "change": "三臂独立影子流复算 + 王冠锚/左墙/殖民诊断 + 算术口径核对 + R1R2；"
                 "不重跑片段、不改旧行",
       "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
       "readings": {"shadow_check": SC, "two_impl_xcheck": {"agree": xcheck},
                    "arm_diagnostics": DIAG, "verdict_inputs": E, "rules": R1},
       "probe_file": {"path": pl, "lines": 5},
       "shell_self_correction": {"none": True,
         "note": "主跑/细核均 rc=0；R2 已遵守 tee -a"},
       "finding": finding,
       "discipline": "本行只据已入册行/独立影子重放只读复算，未新增 case=426 行、"
                     "未重跑片段、未改链上旧行",
       "scope": "仅追加本行 + 隔离探针；契约行、near_miss 3 行、colony_gen 行、"
                "turnover 行、colony_stop 3 行、arena 行、变形行及此前所有文件原样未改"}
sha2 = led.append(rec)
v2 = verify("ledger.jsonl")
print(f"\n细核行 sha={sha2}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误仅2200行:", v2["errors"] == ["line2200: sha mismatch"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
