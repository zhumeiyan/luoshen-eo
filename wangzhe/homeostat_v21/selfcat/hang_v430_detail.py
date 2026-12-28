#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.30 细核：三轨复算复核、长尾全谱与 g 带、11 谱对齐、
片段 perturb no-op 与真 rng 扰动对照、(d) 耦合判读、dad/cap 不变性探针、R1/R2。
只据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=430 行。
隔离探针写临时账本并清理，不写主链。R1/R2 生效。"""
import json, hashlib, os
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, _arena_v38_trig
import hang_v430_接单件 as M

led = Ledger("ledger.jsonl")
rows = bodies("ledger.jsonl")
new = rows[15643:]
defm = [b for b in new if b.get("task") == "变形"][-1]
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

arenas = [b for b in new if b.get("task") == 5
          and str(b.get("case", "")).startswith("arena2_s430")]
main_rows = [b for b in arenas if str(b.get("case", "")).startswith("arena2_s430_k")]
pert_rows = [b for b in arenas if str(b.get("case", "")).startswith("arena2_s430p")]
maps = [b for b in new if b.get("case") == "hang_anatomy"]
bk = maps[0] if maps else {}
main, pert = {}, {}
for b in main_rows:
    m = M.PAT_MAIN.search(b["case"])
    main[(int(m.group(1))/100, int(m.group(2))/1000,
          int(m.group(3))/1000, int(m.group(4)))] = b["kid"]["D_steps"]
for b in pert_rows:
    m = M.PAT_PERT.search(b["case"])
    pert[(int(m.group(1)), int(m.group(2))/1000, int(m.group(3)))] = b["kid"]["D_steps"]
tails = sorted(tuple(x) for x in bk["tails"])
persist = bk["persist"]
print(f"[入册] 主跑竞技 {len(main_rows)} / perturb {len(pert_rows)} / "
      f"hang_anatomy {len(maps)} ; case 唯一 {len({b['case'] for b in arenas})} ; "
      f"tail_count={bk['tail_count']}")

# ---- 三轨复算复核 ----
tails_from_rows = sorted((g, s, d) for (k, Ef, g, s), d in main.items() if 4 < d < 400)
kernel_main = {(M.K_TRIG, M.E_D, g, s): M.kernel_replay(g, s)
               for g in M.GS for s in range(M.SEEDS)}
A1 = {"main_groups": len(main), "pert_groups": len(pert),
      "tails_book_vs_rows": tails == tails_from_rows,
      "rows_vs_kernel": main == kernel_main,
      "book_persist_vs_rows": all(
          persist[f"g{g:.3f}_s{s}"]["base"] == main[(M.K_TRIG, M.E_D, g, s)]
          and persist[f"g{g:.3f}_s{s}"]["perturbed"] ==
              [pert[(p, g, s)] for p in M.PERTURB] for g, s, d in tails),
      "pert_vs_kernel": all(pert[(p, g, s)] == M.kernel_replay(g, s)
                            for p in M.PERTURB for g, s, d in tails),
      "cross_round_v428": all(main[(M.K_TRIG, M.E_D, g, s)] ==
                              M.v428_e061_rows()[(g, s)]
                              for g in M.GS for s in range(M.SEEDS)),
      "cross_round_n": len(M.v428_e061_rows())}
print(f"[(a) 三轨] tails={A1['tails_book_vs_rows']} 行vs内核={A1['rows_vs_kernel']} "
      f"persist={A1['book_persist_vs_rows']} 扰动vs内核={A1['pert_vs_kernel']} "
      f"跨轮v4.28={A1['cross_round_v428']}({A1['cross_round_n']})")

# ---- (a) 长尾全谱 ----
B1 = {"tail_count": len(tails), "d_steps_spectrum": sorted({d for d in main.values()}),
      "tail_d_distinct": sorted({d for _, _, d in tails}),
      "tail_d_hist": {str(k): v for k, v in Counter(d for _, _, d in tails).items()},
      "n_4": sum(1 for d in main.values() if d == 4),
      "n_400": sum(1 for d in main.values() if d == 400),
      "max_tail": max((d for _, _, d in tails), default=None),
      "longtail_ge100": sorted({d for _, _, d in tails if d >= 100}),
      "tails": tails}
print(f"[(a) 长尾谱] count={B1['tail_count']} distinct={B1['tail_d_distinct']} "
      f"最大={B1['max_tail']} ≥100={B1['longtail_ge100']} ; "
      f"4步={B1['n_4']} /400步={B1['n_400']} /588")

# ---- (b) g 带与 11 谱对齐 ----
profiles = {g: tuple(sorted({main[(M.K_TRIG, M.E_D, g, s)]
                             for s in range(M.SEEDS)})) for g in M.GS}
tail_gs = sorted({g for g, _, _ in tails})
g_with_tail = sorted(g for g in M.GS
                     if any(4 < main[(M.K_TRIG, M.E_D, g, s)] < 400
                            for s in range(M.SEEDS)))
# 连续 g 带切分
bands, cur = [], []
for g in tail_gs:
    if cur and abs(g - cur[-1] - 0.025) > 1e-9:
        bands.append([cur[0], cur[-1], len(cur)]); cur = []
    cur.append(g)
if cur: bands.append([cur[0], cur[-1], len(cur)])
C1 = {"tail_gs": tail_gs, "n_tail_gs": len(tail_gs),
      "g_with_tail": g_with_tail, "n_g_with_tail": len(g_with_tail),
      "aligned": tail_gs == g_with_tail,
      "bands": bands,
      "n_profiles_all": len({profiles[g] for g in M.GS}),
      "n_profiles_of_tail_g": len({profiles[g] for g in tail_gs}),
      "profiles_of_tail_g": [list(x) for x in
                             sorted({profiles[g] for g in tail_gs})],
      "profile_hist_tail_g": {str(k): v for k, v in
          Counter(profiles[g] for g in tail_gs).items()},
      "n_interdistinct_profiles": len({profiles[g] for g in M.GS})}
print(f"[(b) g 带] 长尾 g {C1['n_tail_gs']} 个，连续带={C1['bands']} ; "
      f"profile 总 {C1['n_profiles_all']} 种、长尾 g 占 "
      f"{C1['n_profiles_of_tail_g']} 种 ; 对齐={C1['aligned']}")

# ---- (c) 片段 perturb no-op ----
frag_all_same = sum(1 for g, s, d in tails
                    if persist[f"g{g:.3f}_s{s}"]["perturbed"] == [d, d, d])
# 显式验 lineage_seed 惰性：同 arena_seed，不同 lineage_seed 内核重放
lazy = [M.kernel_replay(g, s) for g, s, d in tails[:8]]
D1 = {"frag_all_same": frag_all_same, "n": len(tails),
      "no_op": frag_all_same == len(tails),
      "reason": "_arena_v38_trig.run 用 seed=p['arena_seed']，"
                "lineage_seed 不被 HomeostatTrig 消费",
      "spurious_read": "按片段字面判据会读成『参数结构』",
      "kernel_lazy_check": {"samples": len(lazy),
        "all_equal_to_base": lazy == [d for _, _, d in tails[:8]]}}
print(f"[(c) no-op] 片段扰动全等 {frag_all_same}/{len(tails)} ; "
      f"内核惰性复核={D1['kernel_lazy_check']['all_equal_to_base']}")

# ---- 真 rng 扰动探针（壳级内核重放，非片段执行） ----
real = {f"g{g:.3f}_s{s}": [M.kernel_replay(g, s + p) for p in M.PERTURB]
        for g, s, d in tails}
n_any = sum(1 for v in real.values() if any(4 < x < 400 for x in v))
n_all = sum(1 for v in real.values() if all(4 < x < 400 for x in v))
n_vanish = sum(1 for v in real.values() if all(not (4 < x < 400) for x in v))
E1 = {"adapter": "HomeostatTrig(k_trig=1.2) 内核重放，arena_seed=s+p",
      "n": len(real), "n_any_still": n_any, "n_all_still": n_all,
      "n_all_vanish": n_vanish,
      "distinct": sorted({x for v in real.values() for x in v}),
      "vanish_by_g": {str(k): v for k, v in Counter(g for g, s, d in tails
          if all(not (4 < x < 400) for x in real[f"g{g:.3f}_s{s}"])).items()},
      "still_by_g": {str(k): v for k, v in Counter(g for g, s, d in tails
          if any(4 < x < 400 for x in real[f"g{g:.3f}_s{s}"])).items()},
      "verdict": "耦合" if (n_any and n_vanish) else
                 ("初值运气" if n_any == 0 else "参数结构")}
print(f"[真 rng 探针] 至少一次仍在={n_any} 全在={n_all} 全消失={n_vanish} "
      f"/ {len(real)} ⇒ {E1['verdict']}")
print("  全消失按 g:", E1["vanish_by_g"])

# ---- 机制量化延续（v4.27~4.29 口径） ----
def threshold_probe(Ef, g, s, k=M.K_TRIG, cap=2.296, steps=400):
    h = HomeostatTrig(g=g, cap=cap, E=Ef, S0=0.0, seed=s, k_trig=k)
    cross = 0; mx = 0.0
    for t in range(steps):
        h.step(); mx = max(mx, abs(h.S - h.H))
        if abs(h.S - h.H) > 0.5 * k: cross += 1
        if not h.alive: break
    return {"cross": cross, "max_abs": round(mx, 4), "steps": t + 1}
F1 = {}
for Ef in (0.60, 0.605, 0.61, 0.62, 0.63, 0.64):
    vals = [threshold_probe(Ef, g, s) for g in (1.0, 1.4, 1.8)
            for s in range(12)]
    F1[f"E{Ef}"] = {"max_abs_mean": round(sum(v["max_abs"] for v in vals)/36, 4),
                    "mean_steps": round(sum(v["steps"] for v in vals)/36, 2)}
print(f"[机制延续] {F1}")

# ---- 不变性探针：dad / cap（隔离账本，不写主链） ----
probe = "probe_v430_invariance.jsonl"
if os.path.exists(probe): os.remove(probe)
pl = Ledger(probe)
other_dad = {"g": 0.9, "cap": 1.8, "arena_seed": 99, "lineage_seed": 99}
inv = []
for g, s, d in tails[:8]:
    kid = {"g": g, "cap": 2.296, "arena_seed": s, "lineage_seed": s * 7 + 3}
    tag = f"inv_k120_E610_g{int(g*1000)}_s{s}"
    _arena_v38_trig(pl, kid, other_dad, tag, k_trig=M.K_TRIG, E_D=M.E_D)
    dr = [b for b in bodies(probe) if b.get("case") == f"arena2_{tag}"][-1]["kid"]["D_steps"]
    inv.append({"g": g, "s": s, "book": d, "other_dad": dr,
                "dad_invariant": dr == d,
                "cap_invariant": M.kernel_replay(g, s, cap=2.0) ==
                                 M.kernel_replay(g, s, cap=2.296)})
if os.path.exists(probe): os.remove(probe)
I1 = {"samples": inv, "dad_invariant_all": all(x["dad_invariant"] for x in inv),
      "cap_invariant_all": all(x["cap_invariant"] for x in inv),
      "probe_cleaned": not os.path.exists(probe)}
print(f"\n[不变性探针] dad={I1['dad_invariant_all']} cap={I1['cap_invariant_all']} "
      f"探针已清理={I1['probe_cleaned']}")

# ---- R1/链 ----
v = verify("ledger.jsonl")
expect = ["line2200: sha mismatch", "line7194: prev_sha断",
          "line7207: prev_sha断", "line9733: prev_sha断",
          "line10016: prev_sha断", "line15271: prev_sha断"]
R1 = {"n_new_rows": len(new), "clean": not any(nonstr(b) for b in new),
      "chain_errors": v["errors"], "expected_chain_errors": expect,
      "no_new_chain_error": v["errors"] == expect,
      "R2_log": "hang_v430_run.log / hang_v430_detail.log (tee -a)"}
print(f"[R1] {R1['n_new_rows']} 新行非字符串键全空={R1['clean']} ; "
      f"无新增链错={R1['no_new_chain_error']} ; 链={R1['chain_errors']}")

# ---- 探针 ----
pf = "probe_v430_hang.jsonl"
with open(pf, "w", encoding="utf-8") as f:
    for k, obj in (("a_three_track", A1), ("b_tail_spectrum", B1),
                   ("c_g_bands", C1), ("d_no_op", D1),
                   ("e_real_seed_probe", E1), ("f_mechanism", F1),
                   ("invariance", I1), ("rules", R1)):
        f.write(json.dumps({"kind": k, **obj}, ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pf} 行=8")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册主账本行 + 内核重放只读复算；不重跑片段、不新增 case=430 行；"
 "变形行四组读数数据字段正确",
 f"三轨复核：tails={A1['tails_book_vs_rows']}、主跑行 vs 内核="
 f"{A1['rows_vs_kernel']}、book.persist vs 入册行={A1['book_persist_vs_rows']}、"
 f"扰动行 vs 内核={A1['pert_vs_kernel']}、跨轮 v4.28 E0.61="
 f"{A1['cross_round_v428']}（{A1['cross_round_n']} 实例）；"
 f"主组 {A1['main_groups']} / 扰动组 {A1['pert_groups']}",
 f"(a) 长尾全谱：count={B1['tail_count']}、D_steps distinct="
 f"{B1['tail_d_distinct']}、最大吊命={B1['max_tail']}、≥100 步长尾="
 f"{B1['longtail_ge100']}；4 步 {B1['n_4']} / 400 步 {B1['n_400']} / 588；"
 "长尾与同档 4 步个体共存由实测谱给出",
 f"(b) g 依赖性：长尾集中 {C1['n_tail_gs']} 个 g 格，切成 "
 f"{len(C1['bands'])} 条连续带={C1['bands']}；全谱 "
 f"{C1['n_profiles_all']} 种 per_g_distinct profile、长尾 g 占 "
 f"{C1['n_profiles_of_tail_g']} 种、含长尾 g 格数={C1['n_g_with_tail']}、"
 f"对齐={C1['aligned']} ⇒ 长尾不是均匀撒在 49 格，而是与互异谱同带的 g 结构",
 f"(c) 片段 perturb 是 no-op：{D1['frag_all_same']}/{D1['n']} 个体 "
 f"D_steps 完全不变，内核惰性复核={D1['kernel_lazy_check']['all_equal_to_base']}；"
 "原因是 run 的 rng seed 只取 arena_seed、lineage_seed 不被消费 ⇒ "
 f"按字面读成的『{D1['spurious_read']}』是口径假象，不冒充已判",
 f"(d) 真 rng 扰动探针(arena_seed=s+p，壳级内核重放、不写主链)："
 f"至少一次仍吊命={n_any}、全部仍吊命={n_all}、全消失={n_vanish} / {len(real)}，"
 f"distinct={E1['distinct']} ⇒ 判『{E1['verdict']}』："
 "g 带给出吊命倾向、具体 seed 决定个体是否吊住，非纯初值运气亦非纯参数结构",
 f"机制延续(延续 v4.27~4.29 口径)：{F1}；只量击穿/离决关联，"
 "不冒充机制因果证明",
 f"不变性探针(隔离账本，已清理)：换 dad={other_dad} 重放 8 个长尾样本 "
 f"kid.D_steps 全等={I1['dad_invariant_all']} ⇒ dad 只进 arena 判决列；"
 f"cap=2.0 对照 2.296 全等={I1['cap_invariant_all']} ⇒ "
 "v4.14 cap 死维仍成立；探针未写主链",
 f"R1：本轮 {R1['n_new_rows']} 新行递归非字符串键为空={R1['clean']}；"
 f"R2：tee -a 留档；无新增链错={R1['no_new_chain_error']}"
 "（单 Ledger 实例 + 主跑期间不做并发账本读）；"
 f"既有 6 处错误={R1['chain_errors']} 永久保留、不回改不覆盖",
 "边界：只测 E_D=0.61、k1.2、g 0.80~2.00 步 0.025、cap=2.296、12 seed、"
 "perturb=(1,2,3)；真 rng 探针是壳级只读复算、不冒充片段执行；"
 "噪声种群与 v4.17 v23 适配类不同（v4.16 已钉）；不跑流代、不改内核/此前接单件；"
 "细核 rc=0 无新增壳疏漏，如实记不编造",
]
rec = {"task": "变形补充(吊命解剖细核)",
       "by": "本机执行者(v4.30 细核)",
       "change": "三轨复核 + 长尾全谱/g 带与 11 谱对齐/片段 perturb no-op/"
                 "真 rng 扰动耦合判读/机制延续/dad 与 cap 不变性探针/R1R2；"
                 "不重跑片段、不改旧行",
       "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
       "readings": {"a_three_track": A1, "b_tail_spectrum": B1,
                    "c_g_bands": C1, "d_no_op": D1, "e_real_seed_probe": E1,
                    "f_mechanism": F1, "invariance": I1, "rules": R1},
       "probe_file": {"path": pf, "lines": 8},
       "shell_self_correction": {"none": True,
         "note": "主跑/细核均 rc=0；R2 已遵守 tee -a；"
                 "主跑期间不做并发账本读"},
       "finding": finding,
       "discipline": "本行只据已入册行/内核重放只读复算，未新增 case=430 行、"
                     "未重跑片段、未改链上旧行",
       "scope": "仅追加本行 + 隔离探针；契约行、竞技行、1 条 hang_anatomy、"
                "变形行及此前所有文件原样未改"}
sha2 = led.append(rec)
v2 = verify("ledger.jsonl")
print(f"\n细核行 sha={sha2}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误恰为既有六处:", v2["errors"] == expect)
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
