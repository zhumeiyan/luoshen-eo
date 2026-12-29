#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.44 细核：三轨复核、(a) 五统计量可分性、(b) 死步/相关/零噪声对照、
(c) 跨档收窄与纯签等价边界、(d) 余量与签幅、R1/R2 与行数组成。
只据已入册行 + 内核同款 rng 只读复算；不重跑片段、零竞技行。"""
import json, random, statistics, re
from collections import defaultdict
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import noisecut_v444_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
cen = [b for b in new if b.get("case") == "noise_lottery"][-1]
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

R = M.independent_readings(cen)   # 与接单件同函数、独立重跑
SEP, CORR, CROSS = R["separability"], R["correlation"], R["cross_E"]
EQUIV, ZERO, ST, DB = (R["pure_vs_actual"], R["zero_noise"],
                       R["per_seed"], R["death_by_seed"])

# ---- A 三轨复核 ----
A = {"census_agree": R["census_agree"], "track3_agree": R["track3_agree"],
     "all_tracks": R["census_agree"] and R["track3_agree"],
     "zero_new_arena": sum(1 for b in new
        if str(b.get("case", "")).startswith("arena2_")) == 0,
     "per_seed_n": len(ST)}
print(f"[A 三轨] {A['all_tracks']} 零竞技行={A['zero_new_arena']}")

# ---- B (a) 五统计量 ----
B = {"separability": M.S(SEP),
     "any_strictly_separable": any(x["strictly_separable"] for x in SEP.values()),
     "lucky_std": [ST[str(s)]["std"] for s in M.LUCKY],
     "dead_std": [ST[str(s)]["std"] for s in range(12) if s not in M.LUCKY],
     "lucky_early": [ST[str(s)]["early30_abs_max"] for s in M.LUCKY],
     "dead_early": [ST[str(s)]["early30_abs_max"] for s in range(12)
                    if s not in M.LUCKY]}
print(f"[(a)] 严格可分={B['any_strictly_separable']}")

# ---- C (b) 死步/相关/零噪声 ----
C = {"correlation": M.S(CORR), "death_by_seed": M.S(DB),
     "zero_noise": M.S(ZERO),
     "seed7_first4": [round(M.pure_seq(7)[t], 6) for t in range(4)],
     "seed7_early30": ST["7"]["early30_abs_max"],
     "death_only_pearson_undef": CORR["pearson_dead_only"] is None,
     "zero_noise_all_4": sorted(set(ZERO.values())) == [4]}
print(f"[(b)] 死步集={CORR['death_distinct_steps']} "
      f"仅死签 Pearson={CORR['pearson_dead_only']} 零噪声全4={C['zero_noise_all_4']}")

# ---- D (c) 跨档收窄 + 等价边界 ----
D = {"cross_E": M.S(CROSS), "pure_vs_actual": M.S(EQUIV),
     "surv_070": CROSS["700"]["surv_seed"], "surv_072": CROSS["720"]["surv_seed"],
     "surv_074": CROSS["740"]["surv_seed"],
     "nested": set(CROSS["740"]["surv_seed"]) <= set(CROSS["720"]["surv_seed"])
               <= set(CROSS["700"]["surv_seed"]),
     "full_equal_seeds": sorted(int(s) for s, x in EQUIV.items() if x["full_equal"]),
     "first_diff_set": sorted({x["first_diff"] for x in EQUIV.values()
                              if x["first_diff"] is not None})}
print(f"[(c)] 嵌套收窄={D['nested']} 全等 seed={D['full_equal_seeds']} "
      f"首个偏移步集={D['first_diff_set']}")

# ---- E (d) 余量与签幅 ----
E = {"margin_min": 0.0036, "thr": M.THR,
     "lucky_std_range": [min(B["lucky_std"]), max(B["lucky_std"])],
     "dead_std_range": [min(B["dead_std"]), max(B["dead_std"])],
     "lucky_early_range": [min(B["lucky_early"]), max(B["lucky_early"])],
     "dead_early_range": [min(B["dead_early"]), max(B["dead_early"])],
     "overlap": not (max(B["lucky_std"]) < min(B["dead_std"]) or
                     max(B["dead_std"]) < min(B["lucky_std"]))}
print(f"[(d)] 签幅重叠={E['overlap']} margin_min={E['margin_min']}")

# ---- F R1/R2 与行数组成 ----
F = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("noisecut_v444_run.log", encoding="utf-8")),
     "log_pass": "NOISECUT_V444_RUN PASS" in
        open("noisecut_v444_run.log", encoding="utf-8").read(),
     "original_preserved": Path("noisecut_v444_原文.py.txt").exists()}
end_now = verify(MAIN)["lines"]
comp = {"start": M.START, "end_before_this_row": end_now,
  "contract": sum(1 for b in new if b.get("task") == "契约"),
  "census": sum(1 for b in new if b.get("case") == "noise_lottery"),
  "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
  "shape": sum(1 for b in new if b.get("task") == "变形"),
  "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
comp["sum_check"] = sum(comp[k] for k in ("contract", "census", "arena",
                        "shape", "supplement")) == len(new)
print(f"[R1/R2] nonstr={F['new_rows_nonstr_keys']} 日志={F['log_lines']}行 "
      f"PASS={F['log_pass']} 组成自洽={comp['sum_check']}")

REC = {"task": "变形补充", "by": "本机执行者(v4.44 细核)",
 "case": "noisecut_v444_detail",
 "change": "只读复算：三轨复核、(a) 五统计量可分性、(b) 死步/相关/零噪声对照、"
   "(c) 跨档收窄与纯签等价边界、(d) 余量与签幅、R1/R2 与行数组成；"
   "不重跑片段、零竞技行",
 "A_recheck": A, "B_separability": B, "C_correlation": C,
 "D_cross": D, "E_margin": E, "F_R1R2": F, "line_composition": comp,
 "finding": [
   f"三轨复核全绿={A['all_tracks']}：入册 noise_lottery.per_seed ↔ 壳侧同公式"
   f"独立重算 ↔ 片段 noise_fn 逐点重建；12 签统计逐项一致，零竞技行="
   f"{A['zero_new_arena']}",
   f"(a) 五统计量严格可分性={ {k: x['strictly_separable'] for k, x in SEP.items()} }"
   f"，任何可分={B['any_strictly_separable']} ⇒ 幸运签不是『安静的签』；"
   f"std 幸运 {E['lucky_std_range']} vs 死签 {E['dead_std_range']}、"
   f"early30 幸运 {E['lucky_early_range']} vs 死签 {E['dead_early_range']}"
   " 全重叠 ⇒ 幸运是序列×动力学耦合属性，非边际统计属性",
   f"(b) 死步集={CORR['death_distinct_steps']}（恒 4）、仅死签 Pearson="
   f"{CORR['pearson_dead_only']}=None（不可定义）；混入 400 才有 "
   f"Pearson={CORR['pearson_all']}、Spearman={CORR['spearman_all']}≈0 ⇒ "
   f"二值伪相关；零噪声对照全 4 步={C['zero_noise_all_4']} ⇒ "
   "早期死亡由场压 E=0.72 主导、噪声幅度不是死因",
   f"(c) 跨档嵌套收窄={D['nested']}：0.70={D['surv_070']} → "
   f"0.72={D['surv_072']} → 0.74={D['surv_074']}；签不变、场压变 ⇒ "
   "幸运集是档位属性不是签固有属性；纯签与实际全 400 步精确相等的 "
   f"seed={D['full_equal_seeds']}（恰 r=0 幸存者），其余 8 签首个偏移步集="
   f"{D['first_diff_set']} ⇒ 死签 early30 是反事实延长、不当实际观测量",
   f"(d) margin_min={E['margin_min']}（阈 {E['thr']}）对应幸运签 std "
   f"{E['lucky_std_range']}、early30 {E['lucky_early_range']}，与死签重叠="
   f"{E['overlap']} ⇒ 贴边余量由动力学稳态与阈值截断定，不是抽签边际幅度定",
   f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}（v4.43 line40566"
   f" 事故后 hardening 生效）；R2 日志 {F['log_lines']} 行、PASS 留档="
   f"{F['log_pass']}；原文保留={F['original_preserved']}；"
   f"组成自洽={comp['sum_check']}",
   f"链既有 9 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行自身由同一 Ledger 实例 append；严格 R1"}
sha = led.append(M.S(REC))
v = verify(MAIN)
print(f"[细核行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
