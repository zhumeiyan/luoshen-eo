#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
血统：跑单v2.1 → 自催化 → gen2_gate → hunt自养 → 先天门v3.4 → 第5窍v3.5
      → v3.6配子认亲 → v3.7 seed分家 → v3.8 双场景Pareto → v3.9 二维扫谱
      → v3.10 中间带 → v3.11 查表 → v3.12 预言 → v4.0 测我件
      → v4.1..4.8 流系 → v4.9 B场地形 → v4.10 折叠边缘
      → v4.11 隔断墙(homeostat_v22 单旋钮 k) → 本件(v4.12 两臂孢子流 A/B)。
片段 stream_v412 函数体一字未动；壳补：
  (1) 模块全局 Random（片段 Random(4700) 未导入）；
  (2) HomeostatK：基础 v2.1 内核的 k 感知复制类，构造签名
      (H,S0,g,cap,E,seed,k) 与 arena_v38.run 的关键字调用对齐，
      唯一改动同 v4.11 homeostat_v22：重选 uniform(0.4,0.9)→uniform(0.4k,0.9k)；
      k=1.0 字面还原基础内核（等价自检验证）；
  (3) 契约行（task="契约"）先于主跑：k 注入通道 + diff + 等价自检；
  (4) _arena_v38_k：v4.0 重贴版 arena_v38 同式，run 用 HomeostatK(k=k)；
      片段调用不传 k → 壳用 functools.partial 在模块 globals 绑定，
      每臂前重绑（登记为本轮唯一 globals 绑定，v3.8 同款）；
  (5) 两臂真跑 + 独立影子流逐代复算 + 读数/落核行。
片段硬约束：k=1.0 须逐代复现 v4.7 主跑
  (dynasties 5、g峰 1.825、到达 [0.45..0.48])。
边界：只读自检；不联网、不装包、不申请权限、不碰设备、不自称 AGI；
      v2.1 原内核/homeostat_v22.py/此前接单件与片段原样未改。
"""
import json, os, random, functools, statistics
from pathlib import Path
from random import Random                      # 壳补：片段 Random(4700) 的名字

os.chdir(os.path.dirname(os.path.abspath(__file__)))
from homeostat_gen0 import Ledger
from homeostat_gen2 import Homeostat as _Base
from brood_arena_cull_接单件 import verify, bodies
from stream_v46_接单件 import brood_v37        # v4.6 壳级适配(±20%,clip(0.1,3.0),seed分家)
import meter_v40_接单件 as _m40                # 取其 arena_v38 源码作同式基准


# ---------------- 壳：k 感知内核（基础 v2.1 动力学 + 唯一旋钮） ----------------
class HomeostatK:
    """基础 homeostat_gen2.Homeostat 的 k 感知复制类。
    唯一 diff：self.g = self.rng.uniform(0.4,0.9) → uniform(0.4*self.k,0.9*self.k)
    构造签名与 arena_v38.run 的 Homeostat(g=,cap=,E=,S0=0.0,seed=) 对齐，
    额外 k 关键字（默认 1.0 ⇒ 字面还原基础内核）。"""
    def __init__(self, H=0.0, S0=0.6, g=0.74, cap=2.0, E=0.0, seed=None, k=1.0):
        self.H, self.S, self.g, self.cap, self.E, self.k = H, S0, g, cap, E, k
        self.rng = random.Random(seed if seed is not None else 20261228)
        self.r, self.alive, self.hist, self.events = 0, True, [], []

    def step(self):
        if not self.alive:
            return
        e_t = self.E + self.rng.uniform(-0.05, 0.05)
        u = max(-self.cap, min(self.cap, self.g * (self.H - self.S)))
        self.S += u + e_t
        self.hist.append(self.S)
        if abs(self.S - self.H) > 0.5:
            if self.r < 3:
                self.g = self.rng.uniform(0.4 * self.k, 0.9 * self.k)  # 唯一 diff
                self.r += 1
                self.events.append(("reselect", len(self.hist)))
            else:
                self.alive = False
                self.events.append(("departure", len(self.hist)))


def k_equivalence_check():
    """k=1.0 时 HomeostatK 与基础 v2.1 内核逐项全等（含重选落点/次数/存活）。"""
    out = []
    for g in (0.8, 1.4, 1.9, 2.0, 2.4, 3.0):
        for cap in (1.9, 2.4):
            for E in (0.125, 0.45):
                for sd in (42, 11):
                    a = HomeostatK(g=g, cap=cap, E=E, S0=0.0, seed=sd, k=1.0)
                    b = _Base(g=g, cap=cap, E=E, S0=0.0, seed=sd)
                    for _ in range(400):
                        a.step(); b.step()
                    out.append({"g": g, "cap": cap, "E": E, "seed": sd,
                                "B_d": round(abs(a.S-a.H), 4),
                                "base_B_d": round(abs(b.S-b.H), 4),
                                "g_final": round(a.g, 4), "base_g": round(b.g, 4),
                                "r": a.r, "base_r": b.r,
                                "alive": a.alive, "base_alive": b.alive})
    ok = all(x["B_d"] == x["base_B_d"] and x["g_final"] == x["base_g"]
             and x["r"] == x["base_r"] and x["alive"] == x["base_alive"]
             for x in out)
    return {"n": len(out), "all_equal": ok, "checks": out,
            "baseline": "homeostat_gen2.Homeostat (= 跑单v2.1 内核)"}


# ---------------- 壳：k 注入的 arena_v38（v4.0 重贴版同式） ----------------
def _arena_v38_k(led, kid, dad, tag, k, E_B=0.125, E_D=0.5, steps=400):
    """与 meter_v40_接单件.arena_v38(v4.0 重贴版) 同式，仅 run 用 HomeostatK(k=k)。
    k 由 functools.partial 绑定，片段调用 arena_v38(..., E_D=ladder[i]) 不带 k。"""
    def run(p, E):
        hm = HomeostatK(g=p["g"], cap=p["cap"], E=E, S0=0.0,
                        seed=p["arena_seed"], k=k)
        for i in range(steps):
            hm.step()
            if not hm.alive:
                break
        return i + 1, round(abs(hm.S - hm.H), 4)
    kB, kD = run(kid, E_B), run(kid, E_D)
    dB, dD = run(dad, E_B), run(dad, E_D)
    sb = lambda r: -r[1]
    sd = lambda r: (r[0], -r[1])
    b_ok, d_ok = sb(kB) >= sb(dB), sd(kD) >= sd(dD)
    strict = sb(kB) > sb(dB) or sd(kD) > sd(dD)
    wins = b_ok and d_ok and strict
    led.append({"task": 5, "case": f"arena2_{tag}",
                "kid": {"g": kid["g"], "cap": kid["cap"],
                        "B_d": kB[1], "D_steps": kD[0], "D_d": kD[1]},
                "dad": {"g": dad["g"], "cap": dad["cap"],
                        "B_d": dB[1], "D_steps": dD[0], "D_d": dD[1]},
                "verdict": "子胜" if wins else "子败"})
    return wins, (kB[1], kD[0], kD[1])


# 片段调用前由 run_arm 把 globals()["arena_v38"] 重绑为 partial(..., k=当前臂)
arena_v38 = functools.partial(_arena_v38_k, k=1.0)


# ---------------- 用户片段（原样，函数体一字未动） ----------------
def stream_v412(led, dad, k, gens=24,
                dial=(0.40, 0.45, 0.46, 0.47, 0.48, 0.49, 0.50, 0.55, 0.60),
                broods=3, width=0.20):
    """v4.12 流件：隔断墙后面的红皇后——两臂孢子流 A/B。
    v4.11：隔断墙——放开包络 k=1.25，谷右移 1.8→2.0、残差更好、机器照稳、折叠照发生。
    本轮：同一孢子流（seed 带 4700、同起步王）跑两臂——
    k=1.0 须逐代复现 v4.7 主跑（dynasties 5、g峰 1.825、到达 [0.45..0.48]）；
    k=1.25 是实验臂：红皇后用不用新落点？有王朝加冕到 ≥2.0 吗？新天花板在哪？
    落点包络是 v4.11 验证的唯一旋钮；触发器未动——流级只测这一变。"""
    ladder = list(dial)
    i = ladder.index(0.45)
    extinct_run = 0
    dyn = 0
    dead_kings = []
    stopped = None
    rng = Random(4700)
    for gen in range(gens):
        kids = []
        for b in range(broods):
            kids += brood_v37(led, dad, tag=f"s412k{int(k*100)}_g{gen}_b{b}",
                             seed=4700 + 10 * gen + b, width=width)
        rows = [arena_v38(led, kid, dad, f"s412k{int(k*100)}_g{gen}_{j}", E_D=ladder[i])
                for j, kid in enumerate(kids)]
        steps = [r[1][1] for r in rows]
        wins_pareto = [r[0] for r in rows].count(True)
        wins_living = [(rows[j][1][0], kid) for j, kid in enumerate(kids)
                       if rows[j][0] and steps[j] == 400]
        if wins_living:
            _, win = min(wins_living, key=lambda t: t[0])
            dad = {"g": win["g"], "cap": win["cap"],
                  "arena_seed": dad["arena_seed"],
                  "lineage_seed": win["lineage_seed"]}
            extinct_run = 0
        else:
            extinct_run += 1
        led.append({"task": 412, "case": "stream_gen", "k": k, "gen": gen, "dyn": dyn,
                    "E_D": ladder[i], "pool": len(kids),
                    "dad_now": {"g": round(dad["g"], 3), "cap": round(dad["cap"], 3)},
                    "kids_steps": steps, "wins_pareto": wins_pareto,
                    "wins_living": len(wins_living),
                    "crown_rule": "alive_only", "lineage": f"v4.12 隔断墙流 k={k}"})
        if all(s == 400 for s in steps) and i < len(ladder) - 1:
            i += 1
        elif all(s < 400 for s in steps) and i > 0:
            i -= 1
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
            extinct_run = 0
            dyn += 1
            i = ladder.index(0.45)
            led.append({"task": 412, "case": "dynasty_turnover", "k": k, "gen": gen,
                        "dyn": dyn, "spore": spore,
                        "new_dad": {"g": g0, "cap": c0},
                        "dead_kings": len(dead_kings)})
    led.append({"task": 412, "case": "stream_stop", "k": k,
                "reason": stopped or "gens封顶", "gen": gen,
                "dynasties": dyn + 1,
                "final_dad": {"g": round(dad["g"], 3), "cap": round(dad["cap"], 3)},
                "final_E_D": ladder[i]})
    return dad


# ---------------- 壳：独立影子流（不调片段、不写主账本） ----------------
def shadow_arm(dad0, k, gens=24,
               dial=(0.40, 0.45, 0.46, 0.47, 0.48, 0.49, 0.50, 0.55, 0.60),
               broods=3, width=0.20):
    """按片段同规则重放；trace 在 turnover 前 append（v4.7 aligned 口径）。
    rng 消费顺序严格对齐(dead_kings 空时短路不消费 random())。"""
    ladder = list(dial); i = ladder.index(0.45)
    extinct_run = 0; dyn = 0; dead_kings = []; stopped = None
    dad = dict(dad0); trace = []; turns = []; rng = Random(4700); gen = 0
    for gen in range(gens):
        kids = []
        for b in range(broods):
            kids += brood_v37(None, dad, tag=f"shadow_g{gen}_b{b}",
                             seed=4700 + 10*gen + b, width=width)
        E = ladder[i]
        def rr(p, EE):
            h = HomeostatK(g=p["g"], cap=p["cap"], E=EE, S0=0.0,
                           seed=p["arena_seed"], k=k)
            for t in range(400):
                h.step()
                if not h.alive: break
            return t+1, round(abs(h.S-h.H), 4)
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
        wins_living = [j for j in range(len(kids)) if rows[j][0] and steps[j] == 400]
        if wins_living:
            _, win = min([(rows[j][1][0], kids[j]) for j in wins_living],
                         key=lambda t: t[0])
            dad = {"g": win["g"], "cap": win["cap"],
                   "arena_seed": dad["arena_seed"],
                   "lineage_seed": win["lineage_seed"]}
            extinct_run = 0
        else:
            extinct_run += 1
        trace.append({"k": k, "gen": gen, "dyn": dyn, "E_D": E,
                      "dad_now": {"g": round(dad["g"], 3),
                                  "cap": round(dad["cap"], 3)},
                      "kids_steps": steps, "wins_pareto": wins_pareto,
                      "wins_living": len(wins_living)})
        ib = i
        if all(s == 400 for s in steps) and i < len(ladder)-1: i += 1
        elif all(s < 400 for s in steps) and i > 0: i -= 1
        rule = "升档" if i > ib else ("降档" if i < ib else "保持")
        if dad["g"] >= 2.9: stopped = "吸收态"; break
        if extinct_run >= 2:
            if dead_kings and rng.random() < 0.5:
                spore = "history"; src = dead_kings[rng.randrange(len(dead_kings))]
                g0, c0 = src["g"], src["cap"]
            else:
                spore = "random"
                g0 = round(rng.uniform(0.8, 2.0), 3)
                c0 = round(rng.uniform(1.8, 2.4), 3)
            dead_kings.append({"g": round(dad["g"], 3), "cap": round(dad["cap"], 3)})
            dad = {"g": g0, "cap": c0, "arena_seed": 42,
                   "lineage_seed": rng.randrange(10**6)}
            extinct_run = 0; dyn += 1; i = ladder.index(0.45)
            turns.append({"gen": gen, "dyn": dyn, "spore": spore,
                          "new_dad": {"g": g0, "cap": c0},
                          "dead_kings": len(dead_kings)})
    return {"trace": trace, "turns": turns,
            "stop": {"reason": stopped or "gens封顶", "gen": gen,
                     "dynasties": dyn+1,
                     "final_dad": {"g": round(dad["g"], 3),
                                   "cap": round(dad["cap"], 3)},
                     "final_E_D": ladder[i]},
            "last_rule": rule}


def arm_rows(newrows, k):
    s = [b for b in newrows if b.get("task") == 412 and b.get("k") == k]
    return {"gen": [b for b in s if b.get("case") == "stream_gen"],
            "turn": [b for b in s if b.get("case") == "dynasty_turnover"],
            "stop": [b for b in s if b.get("case") == "stream_stop"],
            "arena": [b for b in newrows
                      if str(b.get("case", "")).startswith(f"arena2_s412k{int(k*100)}")]}


def arm_summary(A, k):
    g = A["gen"]
    return {"k": k, "gens": len(g),
            "turnovers": len(A["turn"]),
            "dynasties": A["stop"][0]["dynasties"] if A["stop"] else None,
            "stop": A["stop"][0]["reason"] if A["stop"] else None,
            "stop_gen": A["stop"][0]["gen"] if A["stop"] else None,
            "g_peak": max(x["dad_now"]["g"] for x in g),
            "g_ge_20": [{"gen": x["gen"], "dyn": x["dyn"],
                         "g": x["dad_now"]["g"], "cap": x["dad_now"]["cap"]}
                        for x in g if x["dad_now"]["g"] >= 2.0],
            "reached_E": sorted({x["E_D"] for x in g}),
            "spore": [t["spore"] for t in A["turn"]],
            "turn_gens": [t["gen"] for t in A["turn"]],
            "final_dad": A["stop"][0]["final_dad"] if A["stop"] else None,
            "final_E_D": A["stop"][0]["final_E_D"] if A["stop"] else None,
            "arena_rows": len(A["arena"]),
            "dad_curve": [(x["gen"], x["dyn"], x["dad_now"]["g"]) for x in g]}


def main():
    led = Ledger("ledger.jsonl")
    print("[接单] 主账本起始行数=%d 链=%s" % (led.lines, verify(led.path)["chain_ok"]))
    dad0 = {"g": 1.303, "cap": 1.914, "arena_seed": 42, "lineage_seed": 33}
    print("[起点] 同 v4.7 起步王=%s ; seed 带 4700+10*gen+b ; rng=Random(4700)" % dad0)

    eq = k_equivalence_check()
    print("\n[k=1.0 等价自检] HomeostatK vs 基础 v2.1 内核 %d 组全等=%s" %
          (eq["n"], eq["all_equal"]))
    C = {"task": "契约", "by": "本机执行者(v4.12 两臂孢子流契约行)",
         "case": "k_injection_and_equivalence",
         "change": "按片段要求跑两臂；壳补 k 感知内核 HomeostatK 与 k 注入通道、"
                   "等价自检；基础 v2.1 内核/homeostat_v22.py 一字未动",
         "k_channel": {
             "problem": "片段把 k 留在 stream 层，arena_v38 调用不带 k，"
                        "而 k 必须作用于竞技内核的重选包络",
             "solution": "壳级 functools.partial(_arena_v38_k, k=当前臂) 绑定到模块 "
                         "globals()['arena_v38']，run_arm 每臂前重绑；"
                         "_arena_v38_k 与 v4.0 重贴版 arena_v38 同式，"
                         "run 改用 HomeostatK(k=k)",
             "registration": "本轮唯一 globals 绑定（v3.8 同款）；"
                             "v3.9 起『参数进数据不进 globals』口径在此不适用："
                             "片段签名不提供 k 透传通道，如实登记为壳级例外",
             "v411_link": "HomeostatK 唯一 diff 与 v4.11 homeostat_v22 相同；"
                          "homeostat_v22 构造是 (g,cap,arena_seed,lineage_seed,k)，"
                          "本类按 arena run 的 (g,cap,E,S0,seed) 关键字签名对齐，"
                          "两件不互相替换"},
         "single_change": "self.g = self.rng.uniform(0.4, 0.9) → "
                          "self.g = self.rng.uniform(0.4*self.k, 0.9*self.k)",
         "equivalence": eq,
         "baseline_v47": {"dynasties": 5, "g_peak": 1.825,
                          "reached": [0.45, 0.46, 0.47, 0.48],
                          "spore": ["random","history","random","random"],
                          "stop": "gens封顶", "gen": 23},
         "files_untouched": ["homeostat_gen2.py", "homeostat.py",
                             "homeostat_v22.py", "stream_v412_原文.py.txt"],
         "discipline": "契约行先于两臂主跑入册；只增不删、不改链上旧行"}
    sha_c = led.append(C)
    print("[契约行] sha=%s" % sha_c)

    before = led.lines
    arms = {}
    for k in (1.0, 1.25):
        globals()["arena_v38"] = functools.partial(_arena_v38_k, k=k)
        final = stream_v412(led, dict(dad0), k)
        arms[k] = final
        print("\n[臂 k=%s] 片段返回 final_dad=%s" % (k, final))
    newrows = bodies(led.path)[before:]
    print("\n[主跑合计] 新增 %d 行" % len(newrows))
    A = {k: arm_rows(newrows, k) for k in (1.0, 1.25)}
    S = {k: arm_summary(A[k], k) for k in (1.0, 1.25)}
    for k in (1.0, 1.25):
        s = S[k]
        print("\n[臂 k=%s 摘要] gens=%s turn=%s dyn=%s stop=%s(gen%s) g峰=%s" %
              (k, s["gens"], s["turnovers"], s["dynasties"], s["stop"],
               s["stop_gen"], s["g_peak"]))
        print("  到达 E=%s ; spore=%s ; turn_gen=%s ; arena 行=%s" %
              (s["reached_E"], s["spore"], s["turn_gens"], s["arena_rows"]))
        print("  g>=2.0 加冕代=%s" % json.dumps(s["g_ge_20"], ensure_ascii=False))
        print("  final_dad=%s final_E_D=%s" % (s["final_dad"], s["final_E_D"]))
        print("  dad 曲线=%s" % json.dumps(s["dad_curve"], ensure_ascii=False))

    # ---- k=1.0 硬约束：逐代复现 v4.7 ----
    v47 = [b for b in bodies(led.path)
           if b.get("task") == 47 and b.get("case") == "stream_gen"]
    t47 = [b for b in bodies(led.path)
           if b.get("task") == 47 and b.get("case") == "dynasty_turnover"]
    st47 = [b for b in bodies(led.path)
            if b.get("task") == 47 and b.get("case") == "stream_stop"][-1]
    pergen = all(a["gen"] == b["gen"] and a["dyn"] == b["dyn"]
                 and a["E_D"] == b["E_D"] and a["kids_steps"] == b["kids_steps"]
                 and a["wins_pareto"] == b["wins_pareto"]
                 and a["wins_living"] == b["wins_living"]
                 and a["dad_now"] == b["dad_now"]
                 for a, b in zip(A[1.0]["gen"], v47))
    v47_peak = max(x["dad_now"]["g"] for x in v47)
    hard_ok = (pergen and S[1.0]["dynasties"] == st47["dynasties"]
               and S[1.0]["g_peak"] == v47_peak
               and S[1.0]["reached_E"] == sorted({x["E_D"] for x in v47})
               and S[1.0]["spore"] == [t["spore"] for t in t47])
    print("\n[k=1.0 硬约束复现] 逐代一致=%s ; dynasties=%s/%s ; g峰=%s/%s ; "
          "到达=%s/%s ; spore 同=%s ⇒ %s" %
          (pergen, S[1.0]["dynasties"], st47["dynasties"],
           S[1.0]["g_peak"], v47_peak, S[1.0]["reached_E"],
           sorted({x["E_D"] for x in v47}),
           S[1.0]["spore"] == [t["spore"] for t in t47], hard_ok))

    # ---- 影子流逐代复算 ----
    SH = {k: shadow_arm(dad0, k) for k in (1.0, 1.25)}
    shadow_ok = {}
    for k in (1.0, 1.25):
        tr = SH[k]["trace"]; g = A[k]["gen"]
        shadow_ok[k] = {
            "per_gen": len(tr) == len(g) and all(
                a["gen"] == b["gen"] and a["dyn"] == b["dyn"]
                and a["E_D"] == b["E_D"] and a["kids_steps"] == b["kids_steps"]
                and a["wins_pareto"] == b["wins_pareto"]
                and a["wins_living"] == b["wins_living"]
                and a["dad_now"] == b["dad_now"] for a, b in zip(tr, g)),
            "turn_rows": [{"gen": t["gen"], "dyn": t["dyn"], "spore": t["spore"],
                           "new_dad": t["new_dad"], "dead_kings": t["dead_kings"]}
                          for t in SH[k]["turns"]] == [
                          {"gen": t["gen"], "dyn": t["dyn"], "spore": t["spore"],
                           "new_dad": t["new_dad"], "dead_kings": t["dead_kings"]}
                          for t in A[k]["turn"]],
            "stop_row": (SH[k]["stop"]["reason"] == A[k]["stop"][0]["reason"]
                         and SH[k]["stop"]["dynasties"] == A[k]["stop"][0]["dynasties"]
                         and SH[k]["stop"]["final_dad"] == A[k]["stop"][0]["final_dad"]
                         and SH[k]["stop"]["final_E_D"] == A[k]["stop"][0]["final_E_D"])}
    print("[影子复算] k=1.0 %s ; k=1.25 %s" %
          (json.dumps(shadow_ok[1.0], ensure_ascii=False),
           json.dumps(shadow_ok[1.25], ensure_ascii=False)))

    # ---- 两臂读数（由实测生成，无预填） ----
    d = {"dynasties": [S[1.0]["dynasties"], S[1.25]["dynasties"]],
         "g_peak": [S[1.0]["g_peak"], S[1.25]["g_peak"]],
         "turnovers": [S[1.0]["turnovers"], S[1.25]["turnovers"]],
         "reached": [S[1.0]["reached_E"], S[1.25]["reached_E"]],
         "g_ge_20": [len(S[1.0]["g_ge_20"]), len(S[1.25]["g_ge_20"])],
         "final_dad": [S[1.0]["final_dad"], S[1.25]["final_dad"]]}
    print("\n[两臂读数] %s" % json.dumps(d, ensure_ascii=False))
    print("[k=1.25 加冕 >=2.0 明细] %s" %
          json.dumps(S[1.25]["g_ge_20"], ensure_ascii=False))

    rec = {"task": "变形", "by": "本机执行者(v4.12 两臂孢子流接单)",
           "change": "接入 stream_v412(函数体一字未动)；契约行(k 注入通道+等价自检)"
                     "先入册；真跑 k=1.0/1.25 两臂 + 独立影子流逐代复算 + "
                     "k=1.0 复现 v4.7 硬约束核验 + 两臂读数",
           "contract_sha": sha_c,
           "dad0": dad0, "seed_band": "4700+10*gen+b", "rng": "Random(4700)",
           "newrows": len(newrows),
           "equivalence": {"n": eq["n"], "all_equal": eq["all_equal"]},
           "v47_hard_constraint": {"per_gen_equal": pergen, "all_pass": hard_ok,
                                   "dynasties": [S[1.0]["dynasties"], st47["dynasties"]],
                                   "g_peak": [S[1.0]["g_peak"], v47_peak],
                                   "reached": [S[1.0]["reached_E"],
                                               sorted({x["E_D"] for x in v47})],
                                   "spore_equal": S[1.0]["spore"] == [t["spore"] for t in t47]},
           "shadow_agree": shadow_ok,
           "arms": {str(k): S[k] for k in (1.0, 1.25)},
           "readings": d,
           "finding": [],
           "cap_note": "门封顶 gen>=5 指生产者代次；本件是流件，"
                       "不调用 self_catalyze、gen4 不生成、流代血统不入账本行",
           "scope": "变形只发生在本主账本行；stream_v412_原文.py.txt、"
                    "homeostat_gen2.py、homeostat.py、homeostat_v22.py 及此前接单件原样未改"}
    s1, s2 = S[1.0], S[1.25]
    rec["finding"] = [
        "两臂真跑：主账本新增 %d 行；契约行先入册(k 注入通道 + k=1.0 等价自检 %d 组全等=%s)；"
        "影子流逐代复算 k=1.0=%s / k=1.25=%s" %
        (len(newrows), eq["n"], eq["all_equal"],
         shadow_ok[1.0], shadow_ok[1.25]),
        "k=1.0 硬约束：逐代复现 v4.7 主跑=%s，dynasties=%s/%s、g峰=%s/%s、"
        "到达=%s、spore 同=%s ⇒ 整体=%s" %
        (pergen, s1["dynasties"], st47["dynasties"], s1["g_peak"], v47_peak,
         s1["reached_E"], S[1.0]["spore"] == [t["spore"] for t in t47], hard_ok),
        "k=1.25 实验臂：stop=%s(gen%s) dynasties=%s turnovers=%s g峰=%s ; "
        "到达档=%s ; final_dad=%s final_E_D=%s" %
        (s2["stop"], s2["stop_gen"], s2["dynasties"], s2["turnovers"],
         s2["g_peak"], s2["reached_E"], s2["final_dad"], s2["final_E_D"]),
        "『有王朝加冕到 >=2.0 吗』：k=1.0 加冕代=%d、k=1.25=%d；"
        "明细=%s" % (len(s1["g_ge_20"]), len(s2["g_ge_20"]),
                     json.dumps(s2["g_ge_20"], ensure_ascii=False)),
        "『红皇后用不用新落点/新天花板』：g峰 %s→%s，dynasties %s→%s，"
        "到达档 %s→%s；只据两臂实测陈述，不外推 k 更大值" %
        (s1["g_peak"], s2["g_peak"], s1["dynasties"], s2["dynasties"],
         s1["reached_E"], s2["reached_E"]),
        "k 注入纪律：片段不带 k 进 arena，壳用 functools.partial 每臂重绑 "
        "globals()['arena_v38']（本轮唯一 globals 绑定，已在契约行登记）；"
        "触发器 abs(S-H)>0.5 / r<3 与细梯/活者加冕/孢子库全未改，只动落点包络",
        "只测 k=1.0/1.25 两档、seed 带 4700、24 代封顶、E_B=0.125；"
        "B_d 是末步瞬时残差不冒充稳态均值；影子是壳级重放非片段执行；"
        "不冒充形式稳定性证明或 AGI",
    ]
    sha = led.append(rec)
    v = verify(led.path)
    print("\n[变形行] sha=%s" % sha)
    print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
    print("\n=== 主账本末三行 ===")
    lines = [l for l in Path(led.path).read_text(encoding="utf-8").splitlines() if l.strip()]
    for l in lines[-3:]:
        print(l.strip()[:600])
    print("\nSTREAM_V412_RUN",
          "PASS" if v["chain_ok"] and hard_ok and eq["all_equal"]
          and all(all(x.values()) if isinstance(x, dict) else x
                  for x in [shadow_ok[1.0], shadow_ok[1.25]]) else "FAIL")


if __name__ == "__main__":
    main()
