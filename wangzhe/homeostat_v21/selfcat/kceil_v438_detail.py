#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.38 细核：六格三轨复核、(b) 天花板下界族、(c) 衰减曲线口径自纠、
(d) 折回预算跨 E 核对、不变性隔离探针、R1/R2。只据已入册行 + 内核重放只读复算；
不重跑片段、不新增 case=438 行。"""
import json, os, functools, re
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import kceil_v438_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
scans = [b for b in new if b.get("case") == "e_ceiling_highk"]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条 ; e_ceiling_highk={len(scans)}")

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
          and str(b.get("case", "")).startswith("arena2_s438_k")]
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

# ---- B (a)(b) 窗 / 天花板下界族 ----
CELL = A["per_cell"]
K16 = {Ef: CELL[f"k1.6_E{Ef}"] for Ef in (0.65, 0.70, 0.75)}
K20 = {Ef: CELL[f"k2.0_E{Ef}"] for Ef in (0.65, 0.70, 0.75)}
B = {"k16_alive": {Ef: K16[Ef]["alive"] for Ef in K16},
     "k16_window": {Ef: K16[Ef]["window"] for Ef in K16},
     "k20_alive": {Ef: K20[Ef]["alive"] for Ef in K20},
     "k20_window": {Ef: K20[Ef]["window"] for Ef in K20},
     "full_closed": [k for k, v in CELL.items() if v["alive"] == 0],
     "ceiling_lower_bound": {"k1.2": 0.605, "k1.3": 0.63, "k1.4": 0.63,
                            "k1.6": 0.75, "k2.0": 0.75},
     "k16_left_shift": [K16[Ef]["window"][0] for Ef in (0.65, 0.70, 0.75)],
     "k16_right_shore": [K16[Ef]["window"][1] for Ef in (0.65, 0.70, 0.75)]}
B["k20_flat_49"] = all(v == 49 for v in B["k20_alive"].values())
B["curve_shape_shown"] = False
print(f"[(a)(b)] k16_alive={B['k16_alive']} 左缘={B['k16_left_shift']} "
      f"右岸={B['k16_right_shore']} ; 全闭格={B['full_closed']}")

# ---- C (c) 衰减曲线口径自纠 ----
IND16 = {Ef: K16[Ef]["indiv"] for Ef in K16}
IND20 = {Ef: K20[Ef]["indiv"] for Ef in K20}
# 跨轮 0.61 起点（已入册 v4.37 k_upper_cliff / v4.35 knob_ceiling）
base = {}
for b in rows:
    if b.get("case") in ("knob_ceiling", "k_upper_cliff") and b.get("E_D") == 0.61:
        base[b["k_trig"]] = b["indiv_survivors"]
B16, B20 = base.get(1.6), base.get(2.0)
C = {"base_061": {"k1.6": B16, "k2.0": B20},
     "k16_seq": [B16, IND16[0.65], IND16[0.70], IND16[0.75]],
     "k20_seq": [B20, IND20[0.65], IND20[0.70], IND20[0.75]]}
C["k16_drops"] = [C["k16_seq"][i] - C["k16_seq"][i+1] for i in range(3)]
C["k20_drops"] = [C["k20_seq"][i] - C["k20_seq"][i+1] for i in range(3)]
C["k16_total_drop"] = C["k16_seq"][0] - C["k16_seq"][-1]
C["k20_total_drop"] = C["k20_seq"][0] - C["k20_seq"][-1]
C["self_correction"] = {
  "issue": "变形行 finding[4] 写『k1.6 衰减 −30/−25/588 量级』口径混乱："
           "把 0.61→0.65 的 −30、0.70→0.75 的 −25 与 k2.0 起点 588 混在一句，"
           "且漏了 0.65→0.70 的 −43；同句内的『降幅 [43,25]』是六格内部"
           "两段，与 −30/−25 不同口径",
  "handling": "统一为『从 0.61 起点起的逐段降幅 + 累计降幅』；"
              "数据字段本身正确，不回改旧行，由本行与精确化行钉准",
  "no_new_chain_error": True}
print(f"[(c)] k1.6 序列={C['k16_seq']} 逐段={C['k16_drops']} 累计={C['k16_total_drop']}")
print(f"[(c)] k2.0 序列={C['k20_seq']} 逐段={C['k20_drops']} 累计={C['k20_total_drop']}")

# ---- D (d) 折回预算跨 E 核对 ----
probes = {f"k{k}_E{Ef}": M.dead_probe(k, Ef) for k, Ef in M.COMBOS}
D = {"thr_by_k": {f"k{k}": round(0.5*k, 4) for k in (1.6, 2.0)},
     "dead_n": {k: p["dead_n"] for k, p in probes.items()},
     "r_dist": {k: p["r_dist"] for k, p in probes.items()},
     "broke_dist": {k: p["broke_dist"] for k, p in probes.items()},
     "low_g_dead": {k: p["low_g_dead"] for k, p in probes.items()},
     "high_g_dead": {k: p["high_g_dead"] for k, p in probes.items()}}
D["all_r3"] = all(set(p["r_dist"]) <= {"3"} for p in probes.values())
D["all_b4"] = all(set(p["broke_dist"]) <= {"4"} for p in probes.values())
D["probe_vs_book"] = all(probes[f"k{k}_E{Ef}"]["dead_n"] ==
                         sum(1 for g in M.GS for s in range(M.SEEDS)
                             if pert[(k, Ef, g, s)] < 400)
                         for k, Ef in M.COMBOS)
print(f"[(d)] all_r3={D['all_r3']} all_b4={D['all_b4']} "
      f"探针对账={D['probe_vs_book']} ; low_g={D['low_g_dead']}")

# ---- E 不变性隔离探针（临时账本，不写主链） ----
probe = "/tmp/v438_probe.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
ar = functools.partial(_arena_v38_trig, k_trig=1.6)
dad2 = {"g": 0.9, "cap": 2.0, "arena_seed": 7, "lineage_seed": 9}
E = {"dad_same": True, "cap_same": True}
for g, s in [(0.8, 0), (1.4, 3), (2.0, 8)]:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s*7+3}
    a = ar(pl, kid, M.DAD, "x", E_D=0.65)
    b = ar(pl, kid, dad2, "y", E_D=0.65)
    c = ar(pl, dict(kid, cap=2.0), M.DAD, "z", E_D=0.65)
    E["dad_same"] &= a[1][1] == b[1][1]
    E["cap_same"] &= a[1][1] == c[1][1]
os.remove(probe)
print(f"[不变性] dad={E['dad_same']} cap={E['cap_same']} 已清理")

# ---- F R1/R2 与行数组成 ----
F = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("kceil_v438_run.log", encoding="utf-8")),
     "log_pass": "KCEIL_V438_RUN PASS" in
        open("kceil_v438_run.log", encoding="utf-8").read(),
     "original_preserved": Path("kceil_v438_原文.py.txt").exists()}
comp = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
  "contract": sum(1 for b in new if b.get("task") == "契约"),
  "arena": len(arenas), "e_ceiling_highk": len(scans),
  "shape": sum(1 for b in new if b.get("task") == "变形"),
  "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
comp["sum_check"] = sum(comp[k] for k in ("contract","arena","e_ceiling_highk",
                                        "shape","supplement")) == len(new)
print(f"[R1/R2] nonstr={F['new_rows_nonstr_keys']} 日志={F['log_lines']}行 "
      f"PASS={F['log_pass']} 组成自洽={comp['sum_check']}")

REC = {"task": "变形补充", "by": "本机执行者(v4.38 细核)",
 "case": "kceil_v438_detail",
 "change": "只读复算：六格三轨复核、(b) 天花板下界族、(c) 衰减曲线口径自纠、"
           "(d) 折回预算跨 E 核对、不变性隔离探针、R1/R2；不重跑片段、"
           "不新增 case=438 行",
 "A_recheck": A, "B_windows_ceiling": B, "C_decline_self_correction": C,
 "D_probe_d": D, "E_invariance": E, "F_R1R2": F, "line_composition": comp,
 "finding": [
   f"三轨复核全绿={A['all_tracks']}：竞技 {A['arena_rows']} 行 / "
   f"{A['case_unique']} 唯一串 / {A['pert_groups']} 组，六条 e_ceiling_highk "
   "与入册行、HomeostatTrig 内核重放逐项一致（med/window/alive/indiv 同核）",
   f"(a)(b) 复核：k1.6 活格={B['k16_alive']} 左缘={B['k16_left_shift']} "
   f"右岸={B['k16_right_shore']}（左缘被啃、右岸恒 1.975）；"
   f"k2.0 全谱平={B['k20_flat_49']}；六格全闭档={B['full_closed']}（空）"
   f"⇒ E_ceiling 下界族={B['ceiling_lower_bound']}，曲线形状显形="
   f"{B['curve_shape_shown']}（未显形，不冒充已定位）",
   f"(c) 衰减口径自纠：{C['self_correction']['issue']}；"
   f"统一为 k1.6 序列={C['k16_seq']} 逐段降幅={C['k16_drops']} "
   f"累计={C['k16_total_drop']}、k2.0 序列={C['k20_seq']} "
   f"逐段={C['k20_drops']} 累计={C['k20_total_drop']} ⇒ "
   "k 越高对 E 越钝感（98 vs 4 累计差 24.5 倍）；数据字段正确、不回改旧行",
   f"(d) 折回预算跨 E 复核：{D['thr_by_k']}；死者数={D['dead_n']}，"
   f"全格 r⊆{{3}}={D['all_r3']}、破阈⊆{{4}}={D['all_b4']}、"
   f"探针死数与入册竞技行一致={D['probe_vs_book']} ⇒ "
   "折回预算 3 / 破阈 4 跨 E(0.65~0.75) 与跨 k(1.6/2.0) 成立；"
   f"k1.6 低 g 死者={D['low_g_dead']} 随 E 扩散、与 (a) 左缘右移对齐；"
   "k2.0 死者全在 g=2.0",
   f"不变性隔离探针：换 dad 全等={E['dad_same']}、cap 2.296→2.0 全等="
   f"{E['cap_same']} ⇒ dad 只进判决列、v4.14 cap 死维仍成立；"
   "临时账本已清理、未写主链",
   f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}；R2 日志 "
   f"{F['log_lines']} 行、PASS 留档={F['log_pass']}；"
   f"原文保留={F['original_preserved']}；组成自洽={comp['sum_check']}",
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
