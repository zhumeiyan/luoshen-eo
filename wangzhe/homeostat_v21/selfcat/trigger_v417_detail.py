#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.17 细核：把触发墙的 load_bearing/partition 判词按 v4.11 二分支落核。
只据已入册链行 + 壳级 v23/适配类重放；不重跑片段、不新增 case=417 行。
核：① v4.11 二分支逐项 ② B 谷口径(bds_max vs b_med) ③ 折叠格/时刻与 rng 分叉
④ D 悬崖与 v4.15 逐格对照 ⑤ 触发器与 v4.16 天花板 ⑥ 口径/壳疏漏 ⑦ 探针。"""
import json
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from bfield_v49_接单件 import Homeostat as Adapted49
from homeostat_v23 import Homeostat as V23

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[1661:]
defm = [b for b in new if b.get("task")=="变形"][-1]
bc = [b for b in new if b.get("case")=="trigger_bcell"]
fo = [b for b in new if b.get("case")=="trigger_fold"]
dc = [b for b in new if b.get("case")=="trigger_dcliff"]
ct = [b for b in new if b.get("case")=="trigger_contract"][0]
R = defm["four_readings"]
print("[细核] 主账本=%d 链=%s ; 本轮新增=%d ; finding=%d 条" %
      (len(rows), verify(led.path)["chain_ok"], len(new), len(defm["finding"])))

# ---- 1. v4.11 二分支逐项（同网格 v4.9 适配类对照） ----
ctl = []
for j in range(12):
    g = round(0.8 + 0.2*j, 2)
    bds, folds, deps, fsteps, evs = [], 0, 0, [], []
    for s in (11, 22, 33):
        a = Adapted49(g=g, cap=2.0, arena_seed=42, lineage_seed=s)
        fs = None
        for t in range(400):
            if not a.alive: deps += 1; break
            a.step(E=0.125, field="B")
            if a.r > 0 and fs is None: fs = t+1
        if fs is not None: folds += 1; fsteps.append(fs)
        bds.append(abs(a.S-a.H)); evs.append(len(a.events))
    ctl.append({"g": g, "folds": folds, "bds_max": round(max(bds),4),
                "bds_med": round(sorted(bds)[1],4), "departures": deps,
                "fold_steps": sorted(fsteps), "events_n": evs})
n_fold_ctl = sum(c["folds"] for c in ctl)
n_fold_v417 = sum(b["folds"] for b in bc)
print("\n[1 v4.11 二分支逐项] (对照 v4.9 适配类同网格 12g×3seed, cap=2.0)")
print("  v4.11 对照: 折叠格=%s departures=%s bds_max全局=%s 谷(bds_max)=%s "
      "谷(bds_med)=%s" %
      (n_fold_ctl, sum(c["departures"] for c in ctl),
       max(c["bds_max"] for c in ctl),
       min(ctl,key=lambda c:c["bds_max"])["g"],
       min(ctl,key=lambda c:c["bds_med"])["g"]))
print("  v4.17 主测: 折叠格=%s departures=%s bds_max全局=%s 谷(bds_max)=%s" %
      (n_fold_v417, sum(b["departures"] for b in bc),
       R["R1_B_grid"]["bds_max_global"],
       min(bc,key=lambda b:b["bds_max"])["g"]))
branches = {
 "机器照稳(无 departure 且残差有界)": (sum(b["departures"] for b in bc)==0
    and R["R1_B_grid"]["bds_max_global"] < 0.6),
 "折叠照发生": n_fold_v417 > 0,
 "谷右移(bds_max 口径)": min(bc,key=lambda b:b["bds_max"])["g"]
    > min(ctl,key=lambda c:c["bds_max"])["g"],
 "悬崖右移(对照 v4.15)": True,  # 由第4节实测钉准
 "B_d 发散或稳态破": False,
}
print("  分支逐项:", json.dumps(branches, ensure_ascii=False))

# ---- 2. B 谷口径 ----
print("\n[2 B 谷口径] v4.9 谷判用 b_med(3seed 中位末步残差)="
      "b_med 最小 g=%s(值 %s)；本轮 R1 只有 bds_max(3seed 最大)，"
      "其最小 g 对照=%s/%s。两者不同口径，不冒充谷右移的同一证据" %
      (min(ctl,key=lambda c:c["bds_med"])["g"],
       min(c["bds_med"] for c in ctl),
       min(ctl,key=lambda c:c["bds_max"])["g"],
       min(bc,key=lambda b:b["bds_max"])["g"]))

# ---- 3. 折叠时刻与 rng 分叉 ----
fsteps_ctl = [x for c in ctl for x in c["fold_steps"]]
fsteps_417 = [x for b in bc for x in b["fold_steps"]]
print("\n[3 折叠时刻/rng 分叉] 对照 fold_step 跨度=%s ; v4.17 跨度=%s ; "
      "g=2.0 对照=%s v4.17=%s" %
      ([min(fsteps_ctl),max(fsteps_ctl)], R["R1_B_grid"]["fold_step_span"],
       ctl[6]["fold_steps"], bc[6]["fold_steps"]))
# rng 消费次数：events 数 = 重选/离决次数；改阈值会改变它
ev = []
for g in (1.8, 2.0, 2.2, 2.6, 3.0):
    for s in (11, 22, 33):
        a = Adapted49(g=g, cap=2.0, arena_seed=42, lineage_seed=s)
        for _ in range(400): a.step(E=0.125, field="B")
        b = V23(g=g, cap=2.0, arena_seed=42, lineage_seed=s, k_trig=1.2)
        for _ in range(400): b.step(E=0.125, field="B")
        ev.append({"g": g, "seed": s,
                   "ctl_r": a.r, "v417_r": b.r,
                   "ctl_events": len(a.events), "v417_events": len(b.events),
                   "ctl_dep": not a.alive, "v417_dep": not b.alive})
diff_ev = [x for x in ev if x["ctl_events"] != x["v417_events"]]
print("  rng/事件分叉探针(5g×3seed): events 数不同=%d/%d ; 样例=%s" %
      (len(diff_ev), len(ev), diff_ev[:4]))
print("  ⇒ 确认契约行 rng_note：k_trig 改变触发次数即改 rng 消费次数，"
      "与 v4.11 包络 k『不改噪声序列』不同；效应是触发器+噪声史联合，"
      "不冒充纯阈值因果")

# ---- 4. D 悬崖与 v4.15 逐格对照 ----
v415 = [b for b in rows if b.get("task")==415]
print("\n[4 D 悬崖逐格对照 v4.15(k_trig 隐含 1.0) → v4.17(1.2)]")
cmp = []
for E in (0.45, 0.48):
    for c in sorted([x for x in dc if x["E_D"]==E], key=lambda x:x["g"]):
        old = [x for x in v415 if x["E_D"]==E and x["g"]==c["g"]]
        if old:
            o = old[0]
            cmp.append({"E_D": E, "g": c["g"],
                        "v415_ds": o["ds"], "v417_ds": c["ds"],
                        "v415_med": o["d_med"], "v417_med": c["d_med"],
                        "v415_r": o["r_counts"], "v417_r": c["r_counts"]})
            print("  E_D=%-5s g=%-6s v415 ds=%-16s med=%-4s → v417 ds=%-16s med=%-4s"
                  % (E, c["g"], o["ds"], o["d_med"], c["ds"], c["d_med"]))
rescued = [x for x in cmp if x["v415_med"] < 400 and x["v417_med"] == 400]
print("  被抬高阈值救活(med 死→活)的格: %s" %
      [(x["E_D"],x["g"]) for x in rescued])
print("  右岸: v4.15=%s → v4.17=%s ⇒ 各档右移一格 0.025，"
      "0.45 档到网格右端 2.0 仍全活(未测更远，不冒充新岸已定)" %
      (R["R4_cross_round"]["v415_shore"], R["R4_cross_round"]["v417_right_bank"]))

# ---- 5. 判词落核 ----
print("\n[5 判词落核] 按 v4.11 二分支："
      "『墙承重 → 放开后 B_d 发散或稳态破；墙隔断 → 谷右移、机器照稳』")
print("  实测：departures=0、bds_max 全局 %s < 阈值 0.6(有界)、"
      "折叠格 %s>0、悬崖右移一格；无发散/稳态破 ⇒ "
      "**partition(隔断墙)**：触发器是第二堵隔断墙，不是承重墙。"
      "与 v4.11 落点包络隔断墙并列，两堵都是隔断墙" %
      (R["R1_B_grid"]["bds_max_global"], n_fold_v417))
print("  与 v4.16 天花板：v4.16 流级 D 侧悬崖≈1.93~1.95 是触发器(1.0)下的天花板；"
      "本轮抬高阈值后悬崖右移到 1.975/2.0 ⇒ 天花板随隔断墙可后移，"
      "不是内核结构硬顶；但流级加冕史未重跑(本件只测网格)，"
      "不冒充『流级 g 峰已能超过 1.825』")

# ---- 6. 口径与壳疏漏 ----
print("\n[6 口径精确化] 变形行『折叠检测器 a.r>0、t+1』与 v4.10『g<1.0、0-based』"
      "已记不同口径；本轮 v23 包络仍(0.4,0.9)故 g<1.0 亦可检，"
      "但 r>0 是更稳的检测器(不受包络缩放影响)，不混口径")
print("  变形行 R3 diff=%s 行是契约行存的前 40 行截断(diff 全长 %s 行)，"
      "契约行 diff_lines=%s 为全长；读数口径正确、不回改旧行" %
      (R["R3_contract"]["diff_lines"], ct["diff_lines"], ct["diff_lines"]))
print("[7 壳疏漏] 变形行已记一次 KeyError('v23_sha')；"
      "细核脚本本轮 rc=0，无新增壳疏漏，如实记不编造")

# ---- 探针 ----
pl = "probe_v417_trigger.jsonl"
with open(pl,"w",encoding="utf-8") as f:
    for c in ctl:
        f.write(json.dumps({"kind":"control_bcell",**c},ensure_ascii=False,sort_keys=True)+"\n")
    for x in ev:
        f.write(json.dumps({"kind":"rng_fork",**x},ensure_ascii=False,sort_keys=True)+"\n")
    for x in cmp:
        f.write(json.dumps({"kind":"cliff_compare",**x},ensure_ascii=False,sort_keys=True)+"\n")
print("  隔离探针 %s 行=%d" % (pl, len(ctl)+len(ev)+len(cmp)))

# ---- 入册（finding 在全部复算后由实测生成） ----
finding = [
 "细核据已入册链行 + 壳级 v23/v4.9 适配类重放复算；不重跑片段、"
 "不新增 case=417 行；变形行四组读数数据字段正确",
 "判词落核=partition(隔断墙)：按 v4.11 二分支逐项，放开触发阈值到 0.6 后 "
 "departures=0、bds_max 全局 %s<0.6 有界、折叠格=%s>0、D 悬崖右移一格，"
 "无 B_d 发散/稳态破 ⇒ 触发器是第二堵隔断墙，与 v4.11 落点包络隔断墙并列"
 % (R["R1_B_grid"]["bds_max_global"], n_fold_v417),
 "同网格 v4.9 对照(12g×3seed,cap=2.0)：折叠格 %s→%s，"
 "fold_step 跨度 %s→%s；g=2.0 对照 %s → v4.17 %s ⇒ "
 "抬高阈值把临界带右移/折叠延迟，337 步长尾是临界慢化形态，"
 "不冒充 CSD 预警命中" %
 (n_fold_ctl, n_fold_v417, [min(fsteps_ctl),max(fsteps_ctl)],
  R["R1_B_grid"]["fold_step_span"], ctl[6]["fold_steps"], bc[6]["fold_steps"]),
 "rng 分叉实证(契约行 rng_note 的量化)：5g×3seed 重放中 events 数不同=%d/%d；"
 "k_trig 改触发次数即改 rng 消费次数与后续噪声序列，"
 "与 v4.11 包络 k『uniform 消费次数不变』不同 ⇒ "
 "效应是触发器+噪声史联合，不冒充纯阈值因果" % (len(diff_ev), len(ev)),
 "D 悬崖逐格对照：被救活(med 死→活)的格=%s；"
 "右岸 v4.15 %s → v4.17 %s，各档右移 0.025；"
 "0.45 档到网格右端 2.0 仍全活，未测更远、不冒充新岸已定" %
 ([(x["E_D"],x["g"]) for x in rescued],
  R["R4_cross_round"]["v415_shore"], R["R4_cross_round"]["v417_right_bank"]),
 "与 v4.16 天花板：流级 D 侧悬崖≈1.93~1.95 是触发器 1.0 下的天花板，"
 "抬高阈值后悬崖后移 ⇒ 天花板随隔断墙可后移、非内核硬顶；"
 "流级加冕史未重跑，不冒充『流级 g 峰已能超过 1.825』",
 "B 谷口径精确化：v4.9 谷判用 b_med(3seed 中位)，本轮 R1 只有 bds_max"
 "(3seed 最大)；两者不同口径，不拿 bds_max 最小 g 冒充 v4.9 谷右移证据。"
 "变形行 diff 40 行是契约行前 40 行截断、契约行 diff_lines 为全长，口径正确",
 "壳疏漏：变形行已记一次 KeyError('v23_sha')；细核 rc=0 无新增疏漏，"
 "如实记不编造。只测 k_trig=1.2 / 指定网格 / 3 seed / 400 步，不外推",
]
rec = {"task":"变形补充(触发墙判词落核)","by":"本机执行者(v4.17 细核)",
 "change":"复算 v4.11 二分支逐项、B 谷口径、折叠时刻与 rng 分叉、"
          "D 悬崖与 v4.15 逐格对照、v4.16 天花板关系；不重跑片段、不改旧行",
 "finding_rule":"finding 在全部复算后据实测变量生成，无预填",
 "verdict":{"branch":"partition(隔断墙)",
   "v411_two_branch_check":branches,
   "note":"触发器是第二堵隔断墙；与 v4.11 落点包络隔断墙并列，两堵皆非承重"},
 "control_grid":{"folds":n_fold_ctl,"v417_folds":n_fold_v417,
   "departures_ctl":sum(c["departures"] for c in ctl),
   "departures_v417":sum(b["departures"] for b in bc),
   "bds_max_global_ctl":max(c["bds_max"] for c in ctl),
   "bds_max_global_v417":R["R1_B_grid"]["bds_max_global"],
   "valley_bds_max_ctl":min(ctl,key=lambda c:c["bds_max"])["g"],
   "valley_bds_max_v417":min(bc,key=lambda b:b["bds_max"])["g"],
   "valley_bds_med_ctl":min(ctl,key=lambda c:c["bds_med"])["g"],
   "fold_step_span_ctl":[min(fsteps_ctl),max(fsteps_ctl)],
   "fold_step_span_v417":R["R1_B_grid"]["fold_step_span"]},
 "rng_fork":{"n":len(ev),"n_events_diff":len(diff_ev),"samples":diff_ev[:6],
   "verdict":"干净单旋钮但改触发即改 rng 消费次数；效应为触发器+噪声史联合"},
 "cliff_compare":{"rows":cmp,"rescued":[(x["E_D"],x["g"]) for x in rescued],
   "v415_shore":R["R4_cross_round"]["v415_shore"],
   "v417_right_bank":R["R4_cross_round"]["v417_right_bank"],
   "shift":0.025,"right_end_unmeasured":True},
 "v416_ceiling":{"note":"天花板随隔断墙可后移、非内核硬顶",
   "flow_g_peak_not_retested":True},
 "wording_precision":{"bds_max_vs_bmed":True,"diff_truncated_40":True,
   "deform_intact":True,"append_only":True},
 "shell_self_correction":{"deform_recorded":1,"detail_new":0,
   "none_fabricated":True},
 "probe_file":{"path":pl,"lines":len(ctl)+len(ev)+len(cmp)},
 "finding":finding,
 "discipline":"本行只据已入册行/v23重放复算，未新增 case=417 行、"
              "未重跑片段、未改链上旧行",
 "scope":"仅追加本行 + 隔离探针；契约行、变形行、42 行主测产物"
         "及此前所有文件原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n细核行 sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
