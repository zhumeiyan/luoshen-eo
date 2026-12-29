#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.36 细核：三轨口径自纠、跨轮 v4.35 对账、(a)~(d) 读数复核、
不变性隔离探针、R1/R2。只据已入册行 + 内核重放只读复算；
不重跑片段、不新增 case=436 行。"""
import json, os, functools, re
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import tolerant_v436_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
ana = [b for b in new if b.get("case") == "tolerant_anatomy"][0]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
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

PA, PB = re.compile(r"arena2_s436_k(\d+)_E(\d+)_g(\d+)_s(\d+)$"), \
         re.compile(r"arena2_s436s_g(\d+)_s(\d+)$")
arenas = [b for b in new if b.get("task") == 5
          and str(b.get("case", "")).startswith("arena2_s436")]
pa, pb = {}, {}
for b in arenas:
    c = str(b.get("case", ""))
    m = PA.search(c)
    if m: pa[(int(m.group(3))/1000, int(m.group(4)))] = b["kid"]["D_steps"]
    m = PB.search(c)
    if m: pb[(int(m.group(1))/1000, int(m.group(2)))] = b["kid"]["D_steps"]

# ---- A 三轨口径自纠 ----
dead_book = {k: [list(x) for x in v]
             for k, v in ana["dead_seed_positions"].items()}
dead_from_rows = {f"g{g}": [[s, pa[(g, s)]] for s in range(12)
                  if pa[(g, s)] != 400] for g in (0.8, 2.0)}
sv = ana["survivor_repro"]
A = {"arena_rows": len(arenas), "case_unique": len({b["case"] for b in arenas}),
     "pa_n": len(pa), "pb_n": len(pb),
     "dead_book_vs_rows_normalized": dead_book == dead_from_rows,
     "surv_book_vs_rows": all(sv[f"g{g}_s{s}"] == pb[(g, s)]
        for g in (1.0, 1.5, 1.9) for s in (1, 4, 8)),
     "rows_vs_kernel": all(pa[(g, s)] == M.kernel_replay(g, s)["d"]
        for g in (0.8, 2.0) for s in range(12)) and
        all(pb[(g, s)] == M.kernel_replay(g, s)["d"]
        for g in (1.0, 1.5, 1.9) for s in (1, 4, 8)),
     "counts_ok": ana["dead_n"] == {k: len(v) for k, v in dead_from_rows.items()}
        and ana["survivor_all400"] == all(v == 400 for v in sv.values()),
     "self_correction": {
       "issue": "接单件 independent_readings 的 book_vs_rows=False 是壳比较口径错："
                "dead_book 做了 list() 归一，dead_from_rows 仍是 list-of-tuple；"
                "两侧结构不对称，不是数据不符",
       "handling": "两侧统一 list-of-list 后 True；片段主跑/入册行/内核重放均无误，"
                   "不重跑片段、不回改旧行",
       "run_fail_attribution": "TOLERANT_V436_RUN FAIL 由该 False 触发，"
          "是壳判据误报，不是地图/机制数据失败；由本行与精确化行钉准"}}
A["all_tracks"] = all((A["dead_book_vs_rows_normalized"],
                       A["surv_book_vs_rows"], A["rows_vs_kernel"],
                       A["counts_ok"]))
print(f"[A 三轨+自纠] 全绿={A['all_tracks']} ; {A}")

# ---- B 跨轮 v4.35 对账 ----
P435 = re.compile(r"arena2_s435_k160_E610_g(\d+)_s(\d+)$")
book435 = {}
for b in rows:
    m = P435.search(str(b.get("case", "")))
    if m and b.get("task") == 5:
        book435[(int(m.group(1))/1000, int(m.group(2)))] = b["kid"]["D_steps"]
B = {"v435_k16_061_rows": len(book435),
     "all_equal": all(pa[(g, s)] == book435.get((g, s))
                      for g in (0.8, 2.0) for s in range(12)),
     "dead_steps": sorted({d for v in dead_from_rows.values() for _, d in v})}
print(f"[B 跨轮] {B}")

# ---- C (a)(b) 复核 ----
C = {"a_dead": dead_from_rows, "a_dead_n": ana["dead_n"],
     "a_seed_g08": [s for s, _ in dead_from_rows["g0.8"]],
     "a_seed_g20": [s for s, _ in dead_from_rows["g2.0"]],
     "b_all400": ana["survivor_all400"], "b_surv": sv,
     "s8_mid_alive": all(sv[f"g{g}_s8"] == 400 for g in (1.0, 1.5, 1.9)),
     "s8_edge_dead": [g for g in (0.8, 2.0)
                      if any(s == 8 for s, _ in dead_from_rows[f"g{g}"])]}
print(f"[(a)(b)] s8 中间全活={C['s8_mid_alive']} 两端仍死={C['s8_edge_dead']}")

# ---- D (c)(d) 轨迹复核 ----
surv_tr = [M.trace(g, s) for g in (1.0, 1.5, 1.9) for s in (1, 4, 8)]
dead_tr = {f"g{g}": [M.trace(g, s) for s, _ in dead_from_rows[f"g{g}"]]
           for g in (0.8, 2.0)}
D = {"threshold": M.THRESH, "baseline": M.BASELINE,
  "surv_broke_base": {str(k): v for k, v in
      Counter(x["broke_base"] for x in surv_tr).items()},
  "surv_broke_thr": {str(k): v for k, v in
      Counter(x["broke_thr"] for x in surv_tr).items()},
  "surv_r": {str(k): v for k, v in Counter(x["r"] for x in surv_tr).items()},
  "surv_max_absS": [min(x["max_absS"] for x in surv_tr),
                    max(x["max_absS"] for x in surv_tr)],
  "margin_to_thresh": round(M.THRESH - max(x["max_absS"] for x in surv_tr), 4),
  "g10": [x for x in surv_tr if x["g"] == 1.0],
  "g15_19": [x for x in surv_tr if x["g"] in (1.5, 1.9)],
  "dead_r": {k: {str(a): b for a, b in Counter(x["r"] for x in v).items()}
             for k, v in dead_tr.items()},
  "dead_broke_thr": {k: {str(a): b for a, b in
      Counter(x["broke_thr"] for x in v).items()} for k, v in dead_tr.items()},
  "dead_max_absS": {k: [min(x["max_absS"] for x in v),
                        max(x["max_absS"] for x in v)] for k, v in dead_tr.items()},
  "dead_std": {k: [min(x["std"] for x in v), max(x["std"] for x in v)]
               for k, v in dead_tr.items()},
  "dead_d": {k: sorted(x["d"] for x in v) for k, v in dead_tr.items()}}
print(f"[(c)] base={D['surv_broke_base']} thr={D['surv_broke_thr']} "
      f"r={D['surv_r']} max_absS={D['surv_max_absS']} 余量={D['margin_to_thresh']}")
print(f"[(d)] r={D['dead_r']} broke_thr={D['dead_broke_thr']} "
      f"std={D['dead_std']} d={D['dead_d']}")

# ---- E 不变性隔离探针（临时账本，不写主链） ----
probe = "/tmp/v436_probe.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
ar = functools.partial(_arena_v38_trig, k_trig=1.6)
dad2 = {"g": 0.9, "cap": 2.0, "arena_seed": 7, "lineage_seed": 9}
E = {"dad_same": True, "cap_same": True}
for g, s in [(0.8, 0), (1.0, 1), (1.9, 8), (2.0, 8)]:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s*7+3}
    a = ar(pl, kid, M.DAD, "x", E_D=0.61)
    b = ar(pl, kid, dad2, "y", E_D=0.61)
    c = ar(pl, dict(kid, cap=2.0), M.DAD, "z", E_D=0.61)
    E["dad_same"] &= a[1][1] == b[1][1]
    E["cap_same"] &= a[1][1] == c[1][1]
os.remove(probe)
print(f"[不变性] dad={E['dad_same']} cap={E['cap_same']} 已清理")

# ---- F R1/R2 ----
F = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("tolerant_v436_run.log", encoding="utf-8")),
     "log_fail": "TOLERANT_V436_RUN FAIL" in
        open("tolerant_v436_run.log", encoding="utf-8").read(),
     "original_preserved": Path("tolerant_v436_原文.py.txt").exists()}
print(f"[R1/R2] nonstr={F['new_rows_nonstr_keys']} 日志={F['log_lines']}行 "
      f"FAIL留档={F['log_fail']}")

REC = {"task": "变形补充", "by": "本机执行者(v4.36 细核)",
 "case": "tolerant_v436_detail",
 "change": "只读复算：三轨口径自纠、跨轮 v4.35 对账、(a)~(d) 读数复核、"
           "不变性隔离探针、R1/R2；不重跑片段、不新增 case=436 行",
 "A_recheck_and_self_correction": A, "B_cross": B, "C_ab": C, "D_trace": D,
 "E_invariance": E, "F_R1R2": F,
 "finding": [
   f"三轨口径自纠：接单件报 book_vs_rows=False 是壳比较两侧结构不对称"
   "（dead_book 归一为 list-of-list、dead_from_rows 仍是 list-of-tuple），"
   f"统一归一后 True；本行三轨全绿={A['all_tracks']}（dead/surv/内核/计数），"
   f"竞技 {A['arena_rows']} 行 / {A['case_unique']} 唯一串；"
   "TOLERANT_V436_RUN FAIL 属壳判据误报，不是数据失败，不重跑、不回改",
   f"跨轮 v4.35 对账：k1.6@0.61 的 {B['v435_k16_061_rows']} 行基准逐项一致="
   f"{B['all_equal']}；(a) 死位 g0.8 seed={C['a_seed_g08']}、"
   f"g2.0 seed={C['a_seed_g20']}、步谱={B['dead_steps']} 与 v4.35 括注一致",
   f"(b) 9 幸存样本全 400={C['b_all400']}；s=8 在中间三档全活="
   f"{C['s8_mid_alive']}、在两端仍死={C['s8_edge_dead']} ⇒ 牺牲位属性由"
   "v4.33 的全局收缩到谱两端，不冒充全局消失",
   f"(c) 轨迹复核：阈值 {D['threshold']}、基准线 {D['baseline']}；"
   f"9 幸存样本破 0.6={D['surv_broke_base']}、破 0.8={D['surv_broke_thr']}、"
   f"r={D['surv_r']}、max_absS∈{D['surv_max_absS']}、距阈余量="
   f"{D['margin_to_thresh']} ⇒ 无折回、无触阈，"
   "『宽容震荡型(触发多、折回成功)』不成立；g=1.0 越 0.6 不折回、"
   "g=1.5/1.9 贴边稳守，是 g 分层的第三种混合，"
   "且余量远宽于 v4.33 k1.2 的 0.0066",
   f"(d) 死者复核：两端 r={D['dead_r']}、破 0.8 次数="
   f"{D['dead_broke_thr']}、max_absS={D['dead_max_absS']} ⇒ "
   "两端都折回三次、都触阈四次；0.8 端 std "
   f"{D['dead_std']['g0.8']} / 死步 {D['dead_d']['g0.8']}（小波动早死、"
   f"漂死），2.0 端 std {D['dead_std']['g2.0']} / 死步 "
   f"{D['dead_d']['g2.0']}（大震荡含 340 长尾、震死）⇒ "
   "『慢端漂死、快端震死』方向成立，但『只有快端触发』不成立",
   f"不变性隔离探针：换 dad 全等={E['dad_same']}、cap 2.296→2.0 全等="
   f"{E['cap_same']} ⇒ dad 只进判决列、v4.14 cap 死维仍成立；"
   "临时账本已清理、未写主链",
   f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}；R2 日志 "
   f"{F['log_lines']} 行、FAIL 由 tee -a 留档={F['log_fail']}；"
   f"原文保留={F['original_preserved']}",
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
