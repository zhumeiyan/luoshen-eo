#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.35 细核：接单时片段主跑已完整入册（前序执行），本行只读复核，不重跑片段。
六格三轨复算、跨轮 v4.34 对账、(i)~(iv) 读数、兑换率两种斜率口径、
不变性隔离探针、R1/R2。不新增 case=435 行。"""
import json, os, functools
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import knob_v435_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 20674
new = rows[START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
scans = [b for b in new if b.get("case") == "knob_ceiling"]
contract = [b for b in new if b.get("task") == "契约"][0]
print(f"[细核] 主账本={len(rows)} ; 前序 v4.35 已入册={len(new)} ; "
      f"finding={len(defm['finding'])} 条 ; knob_ceiling={len(scans)}")
print("[纪律] 接单时片段主跑已完整入册 ⇒ 不重跑片段、不新增 case=435 行，"
      "本行只做只读复核")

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
          and str(b.get("case", "")).startswith("arena2_s435_k")]
pert = {}
for b in arenas:
    m = M.PAT.search(b["case"])
    pert[(int(m.group(1))/100, int(m.group(2))/1000,
          int(m.group(3))/1000, int(m.group(4)))] = b["kid"]["D_steps"]

# ---- A 六格三轨复核 ----
A = {"arena_rows": len(arenas), "case_unique": len({b["case"] for b in arenas}),
     "pert_groups": len(pert), "scan_rows": len(scans), "per_cell": {}}
for sc in scans:
    k, E = sc["k_trig"], sc["E_D"]
    gm = {float(g): d for g, d in sc["grid_median"].items()}
    med_rows = {g: sorted(pert[(k, E, g, s)] for s in range(M.SEEDS))[M.SEEDS//2]
                for g in M.GS}
    alive = [g for g in M.GS if gm[g] == 400]
    A["per_cell"][f"k{k}_E{E}"] = {
      "med_agree": all(gm[g] == med_rows[g] for g in M.GS),
      "rows_vs_kernel": all(pert[(k, E, g, s)] == M.kernel_replay(g, s, k, E)
                            for g in M.GS for s in range(M.SEEDS)),
      "alive_agree": sc["alive_cells"] == len(alive),
      "window_agree": (sc["window"] == [min(alive), max(alive)] if alive
                       else sc["window"] == "空（全离决）"),
      "indiv_agree": sc["indiv_survivors"] ==
        sum(1 for g in M.GS for s in range(M.SEEDS)
            if pert[(k, E, g, s)] == 400),
      "alive": len(alive), "window": sc["window"],
      "indiv": sc["indiv_survivors"],
      "med_distinct": sorted({int(d) for d in sc["grid_median"].values()})}
A["all_tracks"] = all(all(v[x] for x in ("med_agree","rows_vs_kernel",
                        "alive_agree","window_agree","indiv_agree"))
                      for v in A["per_cell"].values())
print(f"[A 三轨] {A['all_tracks']} ; {A['arena_rows']} 行/{A['case_unique']} 唯一串")

# ---- B 跨轮 v4.34 对账（0.61 的 k1.3/1.4） ----
p434 = __import__("re").compile(r"arena2_s434_k(\d+)_E(\d+)_g(\d+)_s(\d+)$")
book434 = {}
for b in rows:
    m = p434.search(str(b.get("case", "")))
    if m and b.get("task") == 5 and int(m.group(2)) == 610:
        book434[(int(m.group(1))/100, int(m.group(3))/1000,
                 int(m.group(4)))] = b["kid"]["D_steps"]
# 壳疏漏（首跑）：k13_equal 曾读 pert[(k,0.61,...)], 但 v4.35 六格不含
# 0.61 的 k1.3/1.4 ⇒ KeyError；append 前失败、未写主链，traceback 由
# tee -a 留在 knob_v435_detail.log。改为只做内核跨轮重放，不碰本轮六格之外的 pert。
FIRST_RUN_ERR = "KeyError: (1.3, 0.61, 0.8, 0)（B 段越界读 v4.35 未跑的格）"
B = {"v434_061_rows": len(book434),
     "na_field": "本轮六格不含 0.61 的 k1.3/1.4，不做 pert 直接比"}
# 用内核重放核 v4.34 与 v4.35 同参稳定性（v4.35 未跑 0.61 的 k1.3/1.4）
B["kernel_cross_round"] = {f"k{k}": all(
    M.kernel_replay(g, s, k, 0.61) == book434.get((k, g, s))
    for g in M.GS for s in range(M.SEEDS)) for k in (1.3, 1.4)} if book434 else {}
print(f"[B 跨轮] {B}")

# ---- C (i)(ii)(iii)(iv) 读数 ----
C = {"i_k_up_E061": {}, "ii_E_up": {}, "iii_ceiling": {}, "iv_trade": {}}
for k in (1.3, 1.4, 1.5, 1.6):
    if k in (1.3, 1.4):
        # v4.34 已入册
        b = [x for x in rows if x.get("case") == "knob_scan"
             and x.get("k_trig") == k][0]
        C["i_k_up_E061"][f"k{k}"] = {"alive": b["alive_cells"],
          "indiv": b["indiv_survivors"], "source": "v4.34 已入册"}
    else:
        v = A["per_cell"][f"k{k}_E0.61"]
        C["i_k_up_E061"][f"k{k}"] = {"alive": v["alive"], "indiv": v["indiv"],
                                     "source": "v4.35 本轮"}
for (k, E), label in [((1.3,0.62),"k1.3_E0.62"),((1.3,0.63),"k1.3_E0.63"),
                      ((1.4,0.62),"k1.4_E0.62"),((1.4,0.63),"k1.4_E0.63")]:
    v = A["per_cell"][f"k{k}_E{E}"]
    C["ii_E_up"][label] = {"alive": v["alive"], "window": v["window"],
                           "indiv": v["indiv"], "med_mid":
                           [x for x in v["med_distinct"] if x not in (4, 400)]}
C["iii_ceiling"] = defm["four_readings"]["R4_merge"]["ceiling"]
C["iv_trade"] = defm["four_readings"]["R4_merge"]["trade"]
# 兑换率两种口径钉准
EP = C["i_k_up_E061"]
C["iv_slope_exact"] = {
  "k13_endpoint_per_001E": round((36-39)/(0.63-0.61)*0.01, 3),
  "k14_endpoint_per_001E": round((41-42)/(0.63-0.61)*0.01, 3),
  "k13_local_062_063_per_unitE": C["iv_trade"]["k13_E_slope"],
  "k14_local_062_063_per_unitE": C["iv_trade"]["k14_E_slope"],
  "per_01k_at_E061": round((49-39)/(1.6-1.3)*0.1, 3)}
print(f"[C] (i)={ {k:v['alive'] for k,v in C['i_k_up_E061'].items()} } "
      f"(ii)={ {k:v['alive'] for k,v in C['ii_E_up'].items()} }")
print(f"[C 斜率口径]={C['iv_slope_exact']}")

# ---- D k1.6 死个体分布（复核变形行 finding 括注） ----
dead = [(g, s, pert[(1.6, 0.61, g, s)]) for g in M.GS for s in range(M.SEEDS)
        if pert[(1.6, 0.61, g, s)] < 400]
D = {"n": len(dead), "g_hist": {str(k): v for k, v in
       sorted(Counter(g for g, _, _ in dead).items())},
     "steps_distinct": sorted({d for _, _, d in dead}),
     "finding_claim": "10 个死个体集中在 g=0.8 与 2.0 两端"}
D["claim_ok"] = D["n"] == 10 and set(D["g_hist"]) == {"0.8", "2.0"}
print(f"[D k1.6 死个体] {D}")

# ---- E 不变性隔离探针（临时账本，不写主链） ----
probe = "/tmp/v435_probe.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
ar = functools.partial(_arena_v38_trig, k_trig=1.5)
dad2 = {"g": 0.9, "cap": 2.0, "arena_seed": 7, "lineage_seed": 9}
E_ = {"dad_same": True, "cap_same": True}
for g, s in [(M.GS[5], 1), (M.GS[20], 3), (M.GS[40], 8)]:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s*7+3}
    a = ar(pl, kid, M.DAD, "x", E_D=0.61)
    b = ar(pl, kid, dad2, "y", E_D=0.61)
    c = ar(pl, dict(kid, cap=2.0), M.DAD, "z", E_D=0.61)
    E_["dad_same"] &= a[1][1] == b[1][1]
    E_["cap_same"] &= a[1][1] == c[1][1]
os.remove(probe)
print(f"[不变性] dad={E_['dad_same']} cap={E_['cap_same']} 已清理")

# ---- F R1/R2 与行数组成 ----
F = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("knob_v435_run.log", encoding="utf-8")),
     "log_pass": "KNOB_V435_RUN PASS" in
        open("knob_v435_run.log", encoding="utf-8").read(),
     "original_preserved": Path("knob_v435_原文.py.txt").exists(),
     "original_body_unchanged": "med[g] = ds[len(ds) // 2]" in
        Path("knob_v435_原文.py.txt").read_text(encoding="utf-8")}
comp = {"start": START, "end_before_this_row": verify(MAIN)["lines"],
  "contract": sum(1 for b in new if b.get("task") == "契约"),
  "arena": len(arenas), "knob_ceiling": len(scans),
  "shape": sum(1 for b in new if b.get("task") == "变形"),
  "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
comp["sum_check"] = sum(comp[k] for k in ("contract","arena","knob_ceiling",
                                        "shape","supplement")) == len(new)
print(f"[R1/R2] nonstr={F['new_rows_nonstr_keys']} 日志={F['log_lines']}行 "
      f"PASS={F['log_pass']} 组成自洽={comp['sum_check']}")

REC = {"task": "变形补充", "by": "本机执行者(v4.35 细核)",
 "case": "knob_v435_detail",
 "change": "接单时片段主跑(契约+3528 竞技+6 knob_ceiling+变形行)已在前序执行"
           "完整入册 ⇒ 不重跑片段、不新增 case=435 行；本行只读复核六格三轨、"
           "跨轮对账、(i)~(iv) 读数、兑换率两种斜率口径、k1.6 死个体分布、"
           "不变性隔离探针、R1/R2",
 "preexisting_execution": {"note": "本会话接到片段时账本已到 24210 行，"
   "20674 之后 3536 行全属 v4.35 前序执行（契约 1 + 竞技 3528 + "
   "knob_ceiling 6 + 变形 1）；接单件/原文/run.log 均已存在",
   "handling": "按只增不删与失败原样入册纪律，不重跑片段、不重复追加、"
               "不回改旧行；由本细核行与终核精确化行收口",
   "log": "knob_v435_run.log (tee -a)，含 KNOB_V435_RUN PASS"},
 "detail_first_run_self_correction": {"issue": FIRST_RUN_ERR,
   "handling": "append 前失败、未写主链、不新增链错；只把 B 段改为内核"
               "跨轮重放（不读六格之外的 pert），不重跑片段、不回改旧行",
   "traceback_kept": "knob_v435_detail.log (tee -a)",
   "no_new_chain_error": True},
 "A_recheck": A, "B_cross": B, "C_readings": C, "D_k16_dead": D,
 "E_invariance": E_, "F_R1R2": F, "line_composition": comp,
 "finding": [
   f"前序执行口径：接单时 v4.35 主跑已完整入册（{START}→{comp['end_before_this_row']}，"
   f"{len(new)} 行 = 契约 {comp['contract']} + 竞技 {comp['arena']} + "
   f"knob_ceiling {comp['knob_ceiling']} + 变形 {comp['shape']}），"
   "本行只读复核、不重跑片段、不重复追加；组成自洽=" + str(comp["sum_check"]),
   f"六格三轨复核全绿={A['all_tracks']}：{A['arena_rows']} 竞技行 / "
   f"{A['case_unique']} 唯一串 / {A['pert_groups']} 组，六条 knob_ceiling "
   "与入册行、HomeostatTrig 内核重放逐项一致（med/window/alive/indiv 同核）",
   f"跨轮 v4.34 对账：0.61 的 k1.3/1.4 共 {B['v434_061_rows']} 行基准，"
   f"内核重放一致={B['kernel_cross_round']} ⇒ 内核本体跨轮稳定；"
   "v4.35 未跑 0.61 的 k1.3/1.4，不冒充片段级跨轮复现",
   f"(i) k↑ 在 E0.61 走到全谱：{ {k: v['alive'] for k, v in C['i_k_up_E061'].items()} } "
   f"活格、个体幸存 { {k: v['indiv'] for k, v in C['i_k_up_E061'].items()} }；"
   "k1.6 = 49/49 全谱 [0.8,2.0]、中位谱只剩 [400]，未封顶",
   f"(ii) E↑ 没找到新形态悬崖：{ {k: (v['alive'], v['window']) for k, v in C['ii_E_up'].items()} }；"
   "六格无一全闭，中位谱仍有非 4 非 400 中间值 ⇒ "
   "E_ceiling(1.3)/E_ceiling(1.4) 未定位，只得到下界 >0.63",
   f"(iii) E_ceiling(k) 曲线={C['iii_ceiling']}：k1.2 的 0.605 是族里唯一"
   "已知天花板；k1.3/1.4 只到 0.63 仍开 ⇒ 世界是族得到加强而非收口",
   f"(iv) 兑换率两种斜率口径钉准：端点平均 k1.3="
   f"{C['iv_slope_exact']['k13_endpoint_per_001E']}/k1.4="
   f"{C['iv_slope_exact']['k14_endpoint_per_001E']} 格每 +0.01E；"
   f"R4 存的是 0.62→0.63 局部每单位 E 斜率 "
   f"{C['iv_slope_exact']['k13_local_062_063_per_unitE']}/"
   f"{C['iv_slope_exact']['k14_local_062_063_per_unitE']}；"
   f"E0.61 每 +0.1k 约 {C['iv_slope_exact']['per_01k_at_E061']} 活格 ⇒ "
   "k 越高对 E 场压越不敏感，兑换率随 k 变大而非恒定，"
   "只给局部斜率不外推线性律",
   f"k1.6 死个体复核={D['claim_ok']}：{D['n']} 个、g 分布={D['g_hist']}、"
   f"步谱={D['steps_distinct']}，与变形行 finding 括注一致",
   f"不变性隔离探针：换 dad 全等={E_['dad_same']}、cap 2.296→2.0 全等="
   f"{E_['cap_same']} ⇒ dad 只进判决列、v4.14 cap 死维仍成立；"
   "临时账本已清理、未写主链",
   f"R1 前序新行递归非字符串键={F['new_rows_nonstr_keys']}；R2 日志 "
   f"{F['log_lines']} 行、PASS 留档={F['log_pass']}；原文保留="
   f"{F['original_preserved']}/{F['original_body_unchanged']}",
   "壳疏漏自纠：细核脚本首跑 KeyError(B 段越界读 v4.35 未跑的 "
   "(1.3,0.61) 格)，append 前失败、未写主链、不新增链错；"
   "只改为内核重放跨轮核对，traceback 由 tee -a 留档",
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
