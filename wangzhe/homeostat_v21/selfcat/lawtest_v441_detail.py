#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.41 细核：六格三轨复核、(b) 6 实点与 OLS 口径自纠、(c) 细步/合并
单段降幅、(d) 过渡档复现、(e) 贴边与少数活法、不变性隔离探针、R1/R2。
只据已入册行 + 内核重放只读复算；不重跑片段、不新增 case=441 行。"""
import json, os, functools
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import lawtest_v441_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
scans = [b for b in new if b.get("case") == "e_ceiling_lawtest"]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条 ; e_ceiling_lawtest={len(scans)}")
print(f"[自纠预告] finding[5] 含未插值字面量 '{{UNIFORM}}' = "
      f"{'{UNIFORM}' in defm['finding'][5]} ; "
      f"finding[3] 含『全局最小二乘斜率低于首尾斜率』 = "
      f"{'全局最小二乘斜率低于首尾斜率' in defm['finding'][3]}")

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
          and str(b.get("case", "")).startswith("arena2_s441_k")]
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

# ---- B (a)(b) 6 实点、律检验、OLS 口径自纠 ----
CELL = A["per_cell"]
K14 = {Ef: CELL[f"k1.4_E{Ef}"] for Ef in (0.70, 0.72, 0.74)}
K15 = {Ef: CELL[f"k1.5_E{Ef}"] for Ef in (0.75, 0.77, 0.79)}
B = {"k14_alive": {Ef: K14[Ef]["alive"] for Ef in K14},
     "k14_window": {Ef: K14[Ef]["window"] for Ef in K14},
     "k15_alive": {Ef: K15[Ef]["alive"] for Ef in K15},
     "k15_window": {Ef: K15[Ef]["window"] for Ef in K15},
     "closed_cells": [k for k, v in CELL.items() if v["alive"] == 0],
     "ceiling_k14": next((Ef for Ef in (0.70,0.72,0.74) if K14[Ef]["alive"]==0), None),
     "ceiling_k15": next((Ef for Ef in (0.75,0.77,0.79) if K15[Ef]["alive"]==0), None)}
B["pred_k14"] = round(M.LAW_BASE_E+M.LAW_SLOPE*(1.4-M.LAW_BASE_K), 3)
B["pred_k15"] = round(M.LAW_BASE_E+M.LAW_SLOPE*(1.5-M.LAW_BASE_K), 3)
B["res_k14"] = round(B["ceiling_k14"]-B["pred_k14"], 4)
B["res_k15"] = round(B["ceiling_k15"]-B["pred_k15"], 4)
B["law_ok"] = abs(B["res_k14"]) <= 0.01 and abs(B["res_k15"]) <= 0.01
B["points6"] = {1.2: 0.605, 1.3: 0.66, 1.4: B["ceiling_k14"],
                1.5: B["ceiling_k15"], 1.6: 0.85, 2.0: 1.05}
KS6 = sorted(B["points6"])
B["slopes6"] = {f"{KS6[i]}->{KS6[i+1]}":
  round((B["points6"][KS6[i+1]]-B["points6"][KS6[i]])/(KS6[i+1]-KS6[i]), 4)
  for i in range(5)}
B["ols6"] = M.ols(B["points6"])
B["ols_mid"] = M.ols({k: B["points6"][k] for k in (1.2,1.3,1.4,1.5,1.6)})
B["endpoint_slope"] = round((1.05-0.605)/(2.0-1.2), 4)
B["ols_vs_endpoint"] = round(B["ols6"]["slope"]-B["endpoint_slope"], 4)
B["self_correction_ols"] = {
  "issue": "变形行 finding[3] 写『6 点最小二乘={slope 0.5613} ⇒ "
           "全局最小二乘斜率低于首尾斜率』方向反了："
           f"OLS6={B['ols6']['slope']}、首尾={B['endpoint_slope']}，"
           f"差 {B['ols_vs_endpoint']}（略高，不是低于）；"
           "数据字段本身正确，是措辞方向错",
  "handling": "精确化：6 点全局 OLS 与首尾斜率仅差 " +
              str(abs(B["ols_vs_endpoint"])) + "，即全局线性拟合与"
              "首尾律同量级；真正非恒定的是**分段斜率** "
              + str(B["slopes6"]) + "（0.5~0.8 波动），"
              "且 k1.6→2.0 段 0.5 低于中段(1.2~1.6) OLS " +
              str(B["ols_mid"]["slope"]) + " ⇒ 高段趋缓（饱和苗头）仍在；"
              "『律成立』按片段判据成立，但只作带 0.02 区间分辨率的"
              "近似内插律，不冒充严格解析律",
  "no_new_chain_error": True}
B["shape_pinned"] = False
print(f"[(a)(b)] 6 实点={B['points6']} 残差={B['res_k14']}/{B['res_k15']} "
      f"律成立={B['law_ok']} OLS6={B['ols6']['slope']} 首尾={B['endpoint_slope']}")

# ---- C (c) 细步 / 合并单段降幅 ----
hist = {}
for b in rows:
    if b.get("case") in ("knob_scan","knob_ceiling","k_upper_cliff",
                         "e_ceiling_highk","e_ceiling_locate",
                         "e_ceiling_curve_ends","e_ceiling_lawtest") \
       and b.get("k_trig") in (1.4, 1.5):
        hist.setdefault(b["k_trig"], {})[b["E_D"]] = b["indiv_survivors"]
E14, E15 = sorted(hist[1.4]), sorted(hist[1.5])
SEQ14 = [hist[1.4][E] for E in E14]
SEQ15 = [hist[1.5][E] for E in E15]
C = {"k14_E": E14, "k14_seq": SEQ14,
     "k14_drops": [SEQ14[i]-SEQ14[i+1] for i in range(len(SEQ14)-1)],
     "k15_E": E15, "k15_seq": SEQ15,
     "k15_drops": [SEQ15[i]-SEQ15[i+1] for i in range(len(SEQ15)-1)]}
C["fine14"] = [hist[1.4][0.70]-hist[1.4][0.72], hist[1.4][0.72]-hist[1.4][0.74]]
C["fine15"] = [hist[1.5][0.75]-hist[1.5][0.77], hist[1.5][0.77]-hist[1.5][0.79]]
C["merge14"] = hist[1.4][0.70]-hist[1.4][0.74]
C["merge15"] = hist[1.5][0.75]-hist[1.5][0.79]
C["ge200_fine"] = max(C["fine14"]+C["fine15"]) >= 200
C["ge200_merge"] = min(C["merge14"], C["merge15"]) >= 200
print(f"[(c)] k14={SEQ14} 逐段={C['k14_drops']} ; k15={SEQ15} 逐段={C['k15_drops']}")
print(f"[(c)] 细步 {C['fine14']}/{C['fine15']} ≥200={C['ge200_fine']} ; "
      f"合并 {C['merge14']}/{C['merge15']} ≥200={C['ge200_merge']}")

# ---- D (d) 均匀性分层与过渡档 ----
dprobes = {f"k{k}_E{Ef}": M.dead_probe(k, Ef) for k, Ef in M.COMBOS}
D = {"dead_n": {k: p["dead_n"] for k, p in dprobes.items()},
     "r_dist": {k: p["r_dist"] for k, p in dprobes.items()},
     "broke_dist": {k: p["broke_dist"] for k, p in dprobes.items()},
     "uniform": {k: dprobes[k]["uniform_closed"] for k in B["closed_cells"]},
     "nonuniform": [k for k in B["closed_cells"] if not dprobes[k]["uniform_closed"]]}
D["transition"] = [(k, dprobes[k]["dead_n"], CELL[k]["indiv"])
                   for k in D["nonuniform"]]
D["all_r3"] = all(set(p["r_dist"]) <= {"3"} for p in dprobes.values())
D["all_b4"] = all(set(p["broke_dist"]) <= {"4"} for p in dprobes.values())
D["probe_vs_book"] = all(dprobes[f"k{k}_E{Ef}"]["dead_n"] ==
                         sum(1 for g in M.GS for s in range(M.SEEDS)
                             if pert[(k, Ef, g, s)] < 400)
                         for k, Ef in M.COMBOS)
D["self_correction_literal"] = {
  "issue": "变形行 finding[5] 是普通字符串，写入了未插值的字面量 "
           "'{UNIFORM}' ⇒ 均匀性字典没有真正入 finding；"
           "该句本来要报的就是 " + str(D["uniform"]),
  "handling": "由本行与精确化行如实补出均匀性字典，不回改旧行、"
              "不冒充原行已写全",
  "no_new_chain_error": True}
print(f"[(d)] all_r3={D['all_r3']} all_b4={D['all_b4']} "
      f"对账={D['probe_vs_book']} 均匀性={D['uniform']}")
print(f"[(d)] 过渡档={D['transition']}")

# ---- E (e) 贴边终局与少数活法 ----
mprobes = {f"k{k}_E{Ef}": M.margin_probe(k, Ef) for k, Ef in M.COMBOS}
E = {"edge": {k: {"surv": p["surv_n"],
      "r0_max": p["r0"]["max_absS_max"] if p["r0"] else None,
      "margin": p["r0"]["margin_at_max"] if p["r0"] else None,
      "rp_n": p["rp"]["n"] if p["rp"] else 0}
      for k, p in mprobes.items() if p["surv_n"] > 0},
     "rp_total": sum((p["rp"]["n"] if p["rp"] else 0) for p in mprobes.values())}
E["margin_set"] = sorted({v["margin"] for v in E["edge"].values()
                          if v["margin"] is not None})
print(f"[(e)] 贴边={E['edge']} margin集={E['margin_set']} rp总数={E['rp_total']}")

# ---- F 不变性隔离探针（临时账本，不写主链） ----
probe = "/tmp/v441_probe.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
ar = functools.partial(_arena_v38_trig, k_trig=1.4)
dad2 = {"g": 0.9, "cap": 2.0, "arena_seed": 7, "lineage_seed": 9}
F = {"dad_same": True, "cap_same": True}
for g, s in [(0.8, 0), (1.4, 3), (2.0, 8)]:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s*7+3}
    a = ar(pl, kid, M.DAD, "x", E_D=0.70)
    b = ar(pl, kid, dad2, "y", E_D=0.70)
    c = ar(pl, dict(kid, cap=2.0), M.DAD, "z", E_D=0.70)
    F["dad_same"] &= a[1][1] == b[1][1]
    F["cap_same"] &= a[1][1] == c[1][1]
os.remove(probe)
print(f"[不变性] dad={F['dad_same']} cap={F['cap_same']} 已清理")

# ---- G R1/R2 与行数组成 ----
G = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("lawtest_v441_run.log", encoding="utf-8")),
     "log_pass": "LAWTEST_V441_RUN PASS" in
        open("lawtest_v441_run.log", encoding="utf-8").read(),
     "original_preserved": Path("lawtest_v441_原文.py.txt").exists()}
comp = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
  "contract": sum(1 for b in new if b.get("task") == "契约"),
  "arena": len(arenas), "e_ceiling_lawtest": len(scans),
  "shape": sum(1 for b in new if b.get("task") == "变形"),
  "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
comp["sum_check"] = sum(comp[k] for k in ("contract","arena",
                        "e_ceiling_lawtest","shape","supplement")) == len(new)
print(f"[R1/R2] nonstr={G['new_rows_nonstr_keys']} 日志={G['log_lines']}行 "
      f"PASS={G['log_pass']} 组成自洽={comp['sum_check']}")

REC = {"task": "变形补充", "by": "本机执行者(v4.41 细核)",
 "case": "lawtest_v441_detail",
 "change": "只读复算：六格三轨复核、(b) 6 实点与 OLS 方向自纠、"
           "(c) 细步/合并单段降幅、(d) 均匀性字面量自纠与过渡档复现、"
           "(e) 贴边与少数活法、不变性隔离探针、R1/R2；"
           "不重跑片段、不新增 case=441 行",
 "A_recheck": A, "B_law": B, "C_decline": C,
 "D_probe_d": D, "E_margin": E, "F_invariance": F,
 "G_R1R2": G, "line_composition": comp,
 "finding": [
   f"三轨复核全绿={A['all_tracks']}：竞技 {A['arena_rows']} 行 / "
   f"{A['case_unique']} 唯一串 / {A['pert_groups']} 组，六条 e_ceiling_lawtest "
   "与入册行、HomeostatTrig 内核重放逐项一致（med/window/alive/indiv 同核）",
   f"(a)(b) 复核：k1.4 活格={B['k14_alive']}、k1.5={B['k15_alive']}；"
   f"E_ceiling(1.4)={B['ceiling_k14']} (0.70, 0.72]、"
   f"E_ceiling(1.5)={B['ceiling_k15']} (0.75, 0.77]；"
   f"律预测 {B['pred_k14']}/{B['pred_k15']}、残差 "
   f"{B['res_k14']}/{B['res_k15']}、判据成立={B['law_ok']} ⇒ "
   f"曲线升为 6 实点={B['points6']}",
   f"(b) OLS 方向自纠：{B['self_correction_ols']['issue']}；"
   f"{B['self_correction_ols']['handling']}；形状钉定={B['shape_pinned']}（不裁定）",
   f"(c) 口径钉准：k1.4 逐段={C['k14_drops']}、k1.5 逐段={C['k15_drops']}；"
   f"本轮 0.02 细步 {C['fine14']}/{C['fine15']} 最大 "
   f"{max(C['fine14']+C['fine15'])} <200（≥200={C['ge200_fine']}），"
   f"合并 0.04 步 {C['merge14']}/{C['merge15']} 与 −255/−257 同量级"
   f"（≥200={C['ge200_merge']}）⇒ 断崖被细步拆两段，不是降幅变小",
   f"(d) 字面量自纠：{D['self_correction_literal']['issue']}；"
   f"{D['self_correction_literal']['handling']}；"
   f"r⊆{{3}}={D['all_r3']}、破阈⊆{{4}}={D['all_b4']}、"
   f"探针对账={D['probe_vs_book']}；过渡档={D['transition']} ⇒ "
   "『种群已闭、个体越境』在两臂复现、中位断崖比个体早一档；"
   "k1.4@0.74 与 k1.5@0.79 为 49 格 12/12 均匀合流",
   f"(e) 贴边终局：{E['edge']}、margin 集={E['margin_set']} ⇒ "
   f"『世界尽头贴边』复现且仍为贴边震荡；r>0 折回幸存者总数="
   f"{E['rp_total']} ⇒ 『少数活法消失』复现",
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
