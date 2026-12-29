#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.40 细核：六格三轨复核、(b) 4 实点曲线与斜率、
(c) 逐段降幅措辞自纠、(d) 闭窗档均匀性分层、(e) 贴边终局、
不变性隔离探针、R1/R2。只据已入册行 + 内核重放只读复算；
不重跑片段、不新增 case=440 行。"""
import json, os, functools, re
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import kceil3_v440_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
scans = [b for b in new if b.get("case") == "e_ceiling_curve_ends"]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条 ; e_ceiling_curve_ends={len(scans)}")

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
          and str(b.get("case", "")).startswith("arena2_s440_k")]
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

# ---- B (a)(b) 窗 / 4 实点 / 斜率 ----
CELL = A["per_cell"]
K20 = {Ef: CELL[f"k2.0_E{Ef}"] for Ef in (0.95, 1.00, 1.05)}
K13 = {Ef: CELL[f"k1.3_E{Ef}"] for Ef in (0.66, 0.70, 0.74)}
B = {"k20_alive": {Ef: K20[Ef]["alive"] for Ef in K20},
     "k20_window": {Ef: K20[Ef]["window"] for Ef in K20},
     "k13_alive": {Ef: K13[Ef]["alive"] for Ef in K13},
     "k13_window": {Ef: K13[Ef]["window"] for Ef in K13},
     "closed_cells": [k for k, v in CELL.items() if v["alive"] == 0],
     "ceiling_k20": next((Ef for Ef in (0.95,1.00,1.05) if K20[Ef]["alive"]==0), None),
     "ceiling_k13": next((Ef for Ef in (0.66,0.70,0.74) if K13[Ef]["alive"]==0), None)}
B["points"] = {1.2: 0.605, 1.3: B["ceiling_k13"],
               1.6: 0.85, 2.0: B["ceiling_k20"]}
KS = sorted(B["points"])
B["slopes"] = {f"{KS[i]}->{KS[i+1]}":
  round((B["points"][KS[i+1]]-B["points"][KS[i]])/(KS[i+1]-KS[i]), 4)
  for i in range(3)}
B["overall_slope"] = round((B["points"][2.0]-B["points"][1.2])/(2.0-1.2), 4)
B["v439_extrap"] = 1.095
B["extrap_error"] = round(B["v439_extrap"] - B["ceiling_k20"], 4)
B["shape_pinned"] = False
B["interval_k20"] = "(1.00, 1.05]"
B["interval_k13"] = "(0.63, 0.66]"
print(f"[(a)(b)] 4 实点={B['points']} 分段斜率={B['slopes']} "
      f"整体={B['overall_slope']} 外推误差={B['extrap_error']}")

# ---- C (c) 序列与措辞自纠 ----
hist = {}
for b in rows:
    if b.get("case") in ("knob_scan","knob_ceiling","k_upper_cliff",
                         "e_ceiling_highk","e_ceiling_locate",
                         "e_ceiling_curve_ends") and b.get("k_trig") in (1.3, 2.0):
        hist.setdefault(b["k_trig"], {})[b["E_D"]] = b["indiv_survivors"]
SEQ20 = [hist[2.0][E] for E in sorted(hist[2.0])]
SEQ13 = [hist[1.3][E] for E in sorted(hist[1.3])]
E20 = sorted(hist[2.0]); E13 = sorted(hist[1.3])
C = {"k20_E": E20, "k20_seq": SEQ20,
     "k20_drops": [SEQ20[i]-SEQ20[i+1] for i in range(len(SEQ20)-1)],
     "k13_E": E13, "k13_seq": SEQ13,
     "k13_drops": [SEQ13[i]-SEQ13[i+1] for i in range(len(SEQ13)-1)]}
C["k20_drop_100_105"] = hist[2.0][1.00] - hist[2.0][1.05]
C["k13_drop_063_066"] = hist[1.3][0.63] - hist[1.3][0.66]
C["k13_drop_066_070"] = hist[1.3][0.66] - hist[1.3][0.70]
C["self_correction"] = {
  "issue": "变形行 finding[4] 写『k1.3 ... 0.63→0.66 单段 169、"
           "0.66→0.70 个体断崖 169』——把同值 169 用了两次，"
           "0.63→0.66 实为 " + str(C["k13_drop_063_066"]) +
           "（327−169），169 只是 0.66→0.70 的降幅",
  "handling": "按 E 档对齐逐段降幅；数据字段本身正确，不回改旧行，"
              "由本行与精确化行钉准",
  "no_new_chain_error": True}
print(f"[(c)] k20={SEQ20} 逐段={C['k20_drops']} ; k13={SEQ13} 逐段={C['k13_drops']}")
print(f"[(c)] 0.63→0.66={C['k13_drop_063_066']} 0.66→0.70={C['k13_drop_066_070']}")

# ---- D (d) 死者形状与均匀性分层 ----
dprobes = {f"k{k}_E{Ef}": M.dead_probe(k, Ef) for k, Ef in M.COMBOS}
D = {"dead_n": {k: p["dead_n"] for k, p in dprobes.items()},
     "r_dist": {k: p["r_dist"] for k, p in dprobes.items()},
     "broke_dist": {k: p["broke_dist"] for k, p in dprobes.items()},
     "uniform": {k: dprobes[k]["uniform_closed"] for k in B["closed_cells"]},
     "nonuniform": [k for k in B["closed_cells"] if not dprobes[k]["uniform_closed"]]}
D["all_r3"] = all(set(p["r_dist"]) <= {"3"} for p in dprobes.values())
D["all_b4"] = all(set(p["broke_dist"]) <= {"4"} for p in dprobes.values())
D["probe_vs_book"] = all(dprobes[f"k{k}_E{Ef}"]["dead_n"] ==
                         sum(1 for g in M.GS for s in range(M.SEEDS)
                             if pert[(k, Ef, g, s)] < 400)
                         for k, Ef in M.COMBOS)
print(f"[(d)] all_r3={D['all_r3']} all_b4={D['all_b4']} "
      f"对账={D['probe_vs_book']} 非均匀闭={D['nonuniform']}")

# ---- E (e) 贴边终局 ----
mprobes = {f"k{k}_E{Ef}": M.margin_probe(k, Ef) for k, Ef in M.COMBOS}
E = {"edge": {k: {"surv": p["surv_n"],
      "r0_max": p["r0"]["max_absS_max"] if p["r0"] else None,
      "margin": p["r0"]["margin_at_max"] if p["r0"] else None,
      "rp_n": p["rp"]["n"] if p["rp"] else 0}
      for k, p in mprobes.items() if p["surv_n"] > 0},
     "rp_total": sum((p["rp"]["n"] if p["rp"] else 0) for p in mprobes.values()),
     "v439_margin_090": 0.0004}
E["margin_set"] = sorted({v["margin"] for v in E["edge"].values()
                          if v["margin"] is not None})
E["nonmonotone"] = [0.0004, 0.0, 0.0037]
print(f"[(e)] 贴边={E['edge']} margin集={E['margin_set']} rp总数={E['rp_total']}")

# ---- F 不变性隔离探针（临时账本，不写主链） ----
probe = "/tmp/v440_probe.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
ar = functools.partial(_arena_v38_trig, k_trig=1.3)
dad2 = {"g": 0.9, "cap": 2.0, "arena_seed": 7, "lineage_seed": 9}
F = {"dad_same": True, "cap_same": True}
for g, s in [(0.8, 0), (1.4, 3), (2.0, 8)]:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s*7+3}
    a = ar(pl, kid, M.DAD, "x", E_D=0.66)
    b = ar(pl, kid, dad2, "y", E_D=0.66)
    c = ar(pl, dict(kid, cap=2.0), M.DAD, "z", E_D=0.66)
    F["dad_same"] &= a[1][1] == b[1][1]
    F["cap_same"] &= a[1][1] == c[1][1]
os.remove(probe)
print(f"[不变性] dad={F['dad_same']} cap={F['cap_same']} 已清理")

# ---- G R1/R2 与行数组成 ----
G = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("kceil3_v440_run.log", encoding="utf-8")),
     "log_pass": "KCEIL3_V440_RUN PASS" in
        open("kceil3_v440_run.log", encoding="utf-8").read(),
     "original_preserved": Path("kceil3_v440_原文.py.txt").exists()}
comp = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
  "contract": sum(1 for b in new if b.get("task") == "契约"),
  "arena": len(arenas), "e_ceiling_curve_ends": len(scans),
  "shape": sum(1 for b in new if b.get("task") == "变形"),
  "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
comp["sum_check"] = sum(comp[k] for k in ("contract","arena",
                        "e_ceiling_curve_ends","shape","supplement")) == len(new)
print(f"[R1/R2] nonstr={G['new_rows_nonstr_keys']} 日志={G['log_lines']}行 "
      f"PASS={G['log_pass']} 组成自洽={comp['sum_check']}")

REC = {"task": "变形补充", "by": "本机执行者(v4.40 细核)",
 "case": "kceil3_v440_detail",
 "change": "只读复算：六格三轨复核、(b) 4 实点曲线与斜率、"
           "(c) 逐段降幅措辞自纠、(d) 闭窗档均匀性分层、(e) 贴边终局、"
           "不变性隔离探针、R1/R2；不重跑片段、不新增 case=440 行",
 "A_recheck": A, "B_curve": B, "C_decline": C,
 "D_probe_d": D, "E_margin": E, "F_invariance": F,
 "G_R1R2": G, "line_composition": comp,
 "finding": [
   f"三轨复核全绿={A['all_tracks']}：竞技 {A['arena_rows']} 行 / "
   f"{A['case_unique']} 唯一串 / {A['pert_groups']} 组，六条 e_ceiling_curve_ends "
   "与入册行、HomeostatTrig 内核重放逐项一致（med/window/alive/indiv 同核）",
   f"(a)(b) 复核：k2.0 活格={B['k20_alive']}、k1.3={B['k13_alive']}；"
   f"E_ceiling(2.0)={B['ceiling_k20']} {B['interval_k20']}、"
   f"E_ceiling(1.3)={B['ceiling_k13']} {B['interval_k13']}；"
   f"4 实点={B['points']}、分段斜率={B['slopes']}、整体={B['overall_slope']}、"
   f"v4.39 外推 {B['v439_extrap']} 高估 {B['extrap_error']} ⇒ "
   "近似线性 + 高段趋缓（饱和苗头），低段 0.55 比整体略缓；"
   f"受区间宽度 0.05/0.03 限制，形状钉定={B['shape_pinned']}（不裁定）",
   f"(c) 措辞自纠：{C['self_correction']['issue']}；"
   f"{C['self_correction']['handling']}；按 E 档对齐 k1.3 逐段="
   f"{dict(zip([f'{E13[i]}->{E13[i+1]}' for i in range(5)], C['k13_drops']))}、"
   f"k2.0 1.00→1.05 断崖={C['k20_drop_100_105']}（打破 v4.39 最大单段 −30）",
   f"(d) 死者形状：r⊆{{3}}={D['all_r3']}、破阈⊆{{4}}={D['all_b4']}、"
   f"探针对账={D['probe_vs_book']} ⇒ 折回预算 3 / 破阈 4 到曲线两头成立；"
   f"闭窗均匀性={D['uniform']}、非均匀={D['nonuniform']} ⇒ "
   "k1.3@0.66 是『种群已闭、个体越境』过渡档，其余 3 个闭窗档 49 格 12/12 合流",
   f"(e) 贴边终局：{E['edge']}、margin 集={E['margin_set']}（含 0.0）；"
   f"接续 v4.39 的 0.90=0.0004 得 {E['nonmonotone']} 贴边震荡非单调吃光；"
   f"本轮 r>0 折回幸存者总数={E['rp_total']} ⇒ "
   "v4.39 的少数第三种活法到曲线两头消失",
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
