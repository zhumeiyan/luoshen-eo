#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.39 细核：六格三轨复核、(b) 天花板实点与曲线形状、
(c) 衰减序列、(d) 闭窗档合流、(e) margin 分层与两处措辞自纠、
不变性隔离探针、R1/R2。只据已入册行 + 内核重放只读复算；
不重跑片段、不新增 case=439 行。"""
import json, os, functools, re
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import kceil2_v439_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
scans = [b for b in new if b.get("case") == "e_ceiling_locate"]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条 ; e_ceiling_locate={len(scans)}")

def nonstr(x, p=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(p + "." + repr(k))
            bad += nonstr(v, p + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x): bad += nonstr(v, p + "[%d]" % i)
    return bad

arenas = [b for b in new if b.get("task") == 5
          and str(b.get("case", "")).startswith("arena2_s439_k")]
pert = {}
for b in arenas:
    m = M.PAT.search(str(b.get("case", "")))
    pert[(int(m.group(1))/100, int(m.group(2))/1000,
          int(m.group(3))/1000, int(m.group(4)))] = b["kid"]["D_steps"]

# ---- A 六格三轨复核 ----
A = {"arena_rows": len(arenas), "case_unique": len({str(b.get("case","")) for b in arenas}),
     "pert_groups": len(pert), "scan_rows": len(scans), "per_cell": {}}
for sc in scans:
    k, Ef = sc["k_trig"], sc["E_D"]
    gm = {float(g): d for g, d in sc["grid_median"].items()}
    med_rows = {g: sorted(pert[(k, Ef, g, s)] for s in range(M.SEEDS))[M.SEEDS//2]
                for g in M.GS}
    alive = [g for g in M.GS if gm[g] == 400]
    A["per_cell"][f"k{k}_E{Ef}"] = {
      "med_agree": all(gm[g] == med_rows[g] for g in M.GS),
      "rows_vs_kernel": all(pert[(k, Ef, g, s)] == M.kernel_replay(g, s, k, Ef)["d"]
                            for g in M.GS for s in range(M.SEEDS)),
      "alive_agree": sc["alive_cells"] == len(alive),
      "window_agree": (sc["window"] == [min(alive), max(alive)] if alive
                       else sc["window"] == "空（全离决）"),
      "indiv_agree": sc["indiv_survivors"] ==
        sum(1 for g in M.GS for s in range(M.SEEDS) if pert[(k, Ef, g, s)] == 400),
      "alive": len(alive), "window": sc["window"],
      "indiv": sc["indiv_survivors"],
      "med_distinct": sorted({int(d) for d in sc["grid_median"].values()})}
A["all_tracks"] = all(all(v[x] for x in ("med_agree","rows_vs_kernel",
                        "alive_agree","window_agree","indiv_agree"))
                      for v in A["per_cell"].values())
print(f"[A 三轨] {A['all_tracks']} ; {A['arena_rows']} 行/{A['case_unique']} 唯一串")

# ---- B (a)(b) 窗 / E_ceiling 实点 / 曲线形状 ----
CELL = A["per_cell"]
K16 = {Ef: CELL[f"k1.6_E{Ef}"] for Ef in (0.80, 0.85, 0.90)}
K20 = {Ef: CELL[f"k2.0_E{Ef}"] for Ef in (0.80, 0.85, 0.90)}
B = {"k16_alive": {Ef: K16[Ef]["alive"] for Ef in K16},
     "k16_window": {Ef: K16[Ef]["window"] for Ef in K16},
     "k20_alive": {Ef: K20[Ef]["alive"] for Ef in K20},
     "k20_window": {Ef: K20[Ef]["window"] for Ef in K20},
     "closed_cells": [k for k, v in CELL.items() if v["alive"] == 0],
     "ceiling_k16": next((Ef for Ef in (0.80,0.85,0.90) if K16[Ef]["alive"]==0), None),
     "ceiling_k20": next((Ef for Ef in (0.80,0.85,0.90) if K20[Ef]["alive"]==0), None),
     "known_points": {"k1.2": 0.605, "k1.6": 0.85},
     "lower_bounds": {"k1.3": 0.63, "k1.4": 0.63, "k2.0": 0.90},
     "linear_slope": round((0.85-0.605)/(1.6-1.2), 4),
     "linear_extrap_k20": round(0.85 + (2.0-1.6)*(0.85-0.605)/(1.6-1.2), 4),
     "shape_pinned": False}
B["self_correction_a"] = {
  "issue": "变形行 finding[2] 写『从左收拢到空成立（左缘 1.0→1.075、"
           "右岸 1.975→1.95 同收）』口径自相矛盾：既说『从左』又承认右岸同收；"
           "且 0.80→0.85 是 36 格直接归零的断崖，不是渐近收拢",
  "handling": "精确化：v4.38 阶段是『左缘被啃、右岸恒 1.975』，"
              "本轮 0.80 档右岸首次收至 1.95（两端同收）后 0.85 断崖全闭；"
              "设问『从左收拢到空』答为『先左缘后两端同收、最终断崖』，"
              "不回改旧行、不冒充渐近收拢"}
print(f"[(a)(b)] k16={B['k16_alive']} k20={B['k20_alive']} 闭格={B['closed_cells']} "
      f"ceiling16={B['ceiling_k16']} ceiling20={B['ceiling_k20']} "
      f"斜率={B['linear_slope']} 外推={B['linear_extrap_k20']}")

# ---- C (c) 衰减序列 ----
IND16 = {Ef: K16[Ef]["indiv"] for Ef in K16}
IND20 = {Ef: K20[Ef]["indiv"] for Ef in K20}
SEQ16 = [578, 548, 505, 480, IND16[0.80], IND16[0.85], IND16[0.90]]
SEQ20 = [588, 587, 586, 584, IND20[0.80], IND20[0.85], IND20[0.90]]
C = {"k16_seq": SEQ16, "k20_seq": SEQ20,
     "k16_drops": [SEQ16[i]-SEQ16[i+1] for i in range(6)],
     "k20_drops": [SEQ20[i]-SEQ20[i+1] for i in range(6)],
     "k16_cliff": SEQ16[4] - SEQ16[5], "k20_max_drop": max(
         [SEQ20[i]-SEQ20[i+1] for i in range(6)])}
print(f"[(c)] k1.6={SEQ16} 断崖={C['k16_cliff']} ; k2.0={SEQ20} 最大单段={C['k20_max_drop']}")

# ---- D (d) 死者形状与闭窗档合流 ----
dprobes = {f"k{k}_E{Ef}": M.dead_probe(k, Ef) for k, Ef in M.COMBOS}
D = {"dead_n": {k: p["dead_n"] for k, p in dprobes.items()},
     "r_dist": {k: p["r_dist"] for k, p in dprobes.items()},
     "broke_dist": {k: p["broke_dist"] for k, p in dprobes.items()},
     "low_g": {k: p["low_g_dead"] for k, p in dprobes.items()},
     "high_g": {k: p["high_g_dead"] for k, p in dprobes.items()},
     "closed_shape": {k: {"g_distinct": len(dprobes[k]["g_dist"]),
       "all_12": all(v == 12 for v in dprobes[k]["g_dist"].values())}
       for k in B["closed_cells"]}}
D["all_r3"] = all(set(p["r_dist"]) <= {"3"} for p in dprobes.values())
D["all_b4"] = all(set(p["broke_dist"]) <= {"4"} for p in dprobes.values())
D["probe_vs_book"] = all(dprobes[f"k{k}_E{Ef}"]["dead_n"] ==
                         sum(1 for g in M.GS for s in range(M.SEEDS)
                             if pert[(k, Ef, g, s)] < 400)
                         for k, Ef in M.COMBOS)
print(f"[(d)] all_r3={D['all_r3']} all_b4={D['all_b4']} "
      f"对账={D['probe_vs_book']} 闭窗形状={D['closed_shape']}")

# ---- E (e) margin 分层与措辞自纠 ----
ecombos = M.COMBOS + [(1.6,0.61),(1.6,0.75),(2.0,0.61),(2.0,0.75)]
mprobes = {f"k{k}_E{Ef}": M.margin_probe(k, Ef) for k, Ef in ecombos}
E = {"thr": {"k1.6": 0.8, "k2.0": 1.0},
     "r0_max": {k: (p["r0"]["max_absS_max"] if p["r0"] else None)
                for k, p in mprobes.items()},
     "r0_margin": {k: (p["r0"]["margin_at_max"] if p["r0"] else None)
                   for k, p in mprobes.items()},
     "rp_n": {k: (p["rp"]["n"] if p["rp"] else 0) for k, p in mprobes.items()}}
E["k20_r0_max_seq"] = [E["r0_max"][f"k2.0_E{Ef}"]
                       for Ef in (0.61,0.75,0.80,0.85,0.90)]
E["k20_margin_seq"] = [E["r0_margin"][f"k2.0_E{Ef}"]
                       for Ef in (0.61,0.75,0.80,0.85,0.90)]
E["k16_r0_max_seq"] = [E["r0_max"][f"k1.6_E{Ef}"]
                       for Ef in (0.61,0.75,0.80)]
E["k20_monotone"] = all(E["k20_r0_max_seq"][i] <= E["k20_r0_max_seq"][i+1]
                        for i in range(4))
E["k16_monotone"] = all(E["k16_r0_max_seq"][i] <= E["k16_r0_max_seq"][i+1]
                        for i in range(2))
E["self_correction_e"] = {
  "issue": "变形行 finding[6] 写『r=0 层 max_absS 上界随 E 单调逼近阈："
           "k2.0 [...]、k1.6 [...] 同形贴 0.8 阈』——『同形』若读作单调"
           "则不成立：k1.6 序列 0.7981→0.8→0.7973 非单调，是贴边饱和/震荡",
  "handling": "精确化：k2.0 单调逼近成立（" + str(E["k20_monotone"]) +
              "），k1.6 为贴边饱和（" + str(E["k16_monotone"]) +
              " 为 False）；两者共同点是『上界被阈值截断』，"
              "不是同一单调形；数据字段正确、不回改旧行"}
E["v436_scope"] = {"v436_sample_margin": 0.1401, "v436_sample_n": 9,
  "full_r0_min_margin_k16_061": E["r0_margin"]["k1.6_E0.61"],
  "note": "v4.36 的 0.1401 是 9 个抽样幸存者余量，全谱 r=0 最小余量仅 "
          + str(E["r0_margin"]["k1.6_E0.61"]) + "；属样本口径差，不推翻旧数据"}
E["third_way"] = {"rp_max": max(E["rp_n"].values()),
  "rp_at_k20_090": E["rp_n"]["k2.0_E0.9"],
  "share_max": round(max(E["rp_n"].values())/588, 4),
  "note": "r>0 折回幸存者（max_absS 超阈、margin 负、靠 r≤3 活到 400）"
          "是 v4.36『宽容震荡型不成立』结论的范围收窄：存在但 ≤2% 且随 E 消失"}
print(f"[(e)] k20 单调={E['k20_monotone']} k16 单调={E['k16_monotone']} "
      f"margin_seq={E['k20_margin_seq']} rp_max={E['third_way']['rp_max']}")

# ---- F 不变性隔离探针（临时账本，不写主链） ----
probe = "/tmp/v439_probe.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
ar = functools.partial(_arena_v38_trig, k_trig=2.0)
dad2 = {"g": 0.9, "cap": 2.0, "arena_seed": 7, "lineage_seed": 9}
F = {"dad_same": True, "cap_same": True}
for g, s in [(0.8, 0), (1.4, 3), (2.0, 8)]:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s*7+3}
    a = ar(pl, kid, M.DAD, "x", E_D=0.80)
    b = ar(pl, kid, dad2, "y", E_D=0.80)
    c = ar(pl, dict(kid, cap=2.0), M.DAD, "z", E_D=0.80)
    F["dad_same"] &= a[1][1] == b[1][1]
    F["cap_same"] &= a[1][1] == c[1][1]
os.remove(probe)
print(f"[不变性] dad={F['dad_same']} cap={F['cap_same']} 已清理")

# ---- G R1/R2 与行数组成 ----
G = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("kceil2_v439_run.log", encoding="utf-8")),
     "log_pass": "KCEIL2_V439_RUN PASS" in
        open("kceil2_v439_run.log", encoding="utf-8").read(),
     "original_preserved": Path("kceil2_v439_原文.py.txt").exists()}
comp = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
  "contract": sum(1 for b in new if b.get("task") == "契约"),
  "arena": len(arenas), "e_ceiling_locate": len(scans),
  "shape": sum(1 for b in new if b.get("task") == "变形"),
  "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
comp["sum_check"] = sum(comp[k] for k in ("contract","arena","e_ceiling_locate",
                                        "shape","supplement")) == len(new)
print(f"[R1/R2] nonstr={G['new_rows_nonstr_keys']} 日志={G['log_lines']}行 "
      f"PASS={G['log_pass']} 组成自洽={comp['sum_check']}")

REC = {"task": "变形补充", "by": "本机执行者(v4.39 细核)",
 "case": "kceil2_v439_detail",
 "change": "只读复算：六格三轨复核、(a)(b) 天花板实点与两处措辞自纠、"
           "(c) 衰减序列、(d) 闭窗档合流、(e) margin 分层与 v4.36 范围收窄、"
           "不变性隔离探针、R1/R2；不重跑片段、不新增 case=439 行",
 "A_recheck": A, "B_windows_ceiling": B, "C_decline": C,
 "D_probe_d": D, "E_margin": E, "F_invariance": F,
 "G_R1R2": G, "line_composition": comp,
 "finding": [
   f"三轨复核全绿={A['all_tracks']}：竞技 {A['arena_rows']} 行 / "
   f"{A['case_unique']} 唯一串 / {A['pert_groups']} 组，六条 e_ceiling_locate "
   "与入册行、HomeostatTrig 内核重放逐项一致（med/window/alive/indiv 同核）",
   f"(a) 措辞自纠：{B['self_correction_a']['issue']}；"
   f"{B['self_correction_a']['handling']}；实测 k1.6={B['k16_alive']}、"
   f"k2.0={B['k20_alive']}、窗 k2.0={B['k20_window']}",
   f"(b) 天花板实点：E_ceiling(1.6)={B['ceiling_k16']}（区间 (0.80, 0.85]）、"
   f"E_ceiling(2.0)={B['ceiling_k20']}（未定位，下界 >0.90）；"
   f"实点={B['known_points']}、下界族={B['lower_bounds']}、"
   f"两点线性斜率 {B['linear_slope']}/单位 k、外推 k2.0≈{B['linear_extrap_k20']} "
   f"与 >0.90 相容，饱和形未排除 ⇒ 形状钉定={B['shape_pinned']}（未钉定）",
   f"(c) 衰减序列：k1.6 {C['k16_seq']} 逐段 {C['k16_drops']}（0.80→0.85 断崖"
   f" {C['k16_cliff']}）、k2.0 {C['k20_seq']} 逐段 {C['k20_drops']} "
   f"（最大单段 {C['k20_max_drop']}）⇒ 钝感差放大为有无断崖之差",
   f"(d) 死者形状：全格 r⊆{{3}}={D['all_r3']}、破阈⊆{{4}}={D['all_b4']}、"
   f"探针死数与入册行一致={D['probe_vs_book']} ⇒ 折回预算 3 / 破阈 4 "
   "跨 E 跨 k 再验成立；闭窗档形状=" + str(D["closed_shape"]) +
   " ⇒ 49 格各 12/12 均匀全闭，死亡地理在闭窗档合流；"
   "k2.0 未闭格死者仍集中低 g 左缘与 g=2.0",
   f"(e) 措辞自纠：{E['self_correction_e']['issue']}；"
   f"{E['self_correction_e']['handling']}；k2.0 r0 上界="
   f"{E['k20_r0_max_seq']}、margin={E['k20_margin_seq']}，"
   f"k1.6 r0 上界={E['k16_r0_max_seq']} ⇒ "
   "余量是『场压定 |S| 幅度、阈值截断存活』的贴边余量，"
   "v4.37 预测二两选项都未落",
   f"(e) v4.36 范围收窄：{E['v436_scope']}；{E['third_way']}",
   f"不变性隔离探针：换 dad 全等={F['dad_same']}、cap 2.296→2.0 全等="
   f"{F['cap_same']} ⇒ dad 只进判决列、v4.14 cap 死维仍成立；"
   "临时账本已清理、未写主链",
   f"R1 本轮新行递归非字符串键={G['new_rows_nonstr_keys']}；R2 日志 "
   f"{G['log_lines']} 行、PASS 留档={G['log_pass']}；"
   f"原文保留={G['original_preserved']}；组成自洽={comp['sum_check']}",
   f"链既有 8 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行自身由同一 Ledger 实例 append；"
               "链上 8 处既有错误永久保留"}
sha = led.append(REC)
v = verify(MAIN)
print(f"[细核行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
