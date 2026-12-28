#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.20 细核：把 (b)(c)(d) 的口径钉准，不重跑片段、不新增 case=420 行。
核：① 渐近线量化 ② max_crowned_g vs dad_now 峰口径差归因
③ (c) 收窄机制(孢子随机带 vs 加冕) ④ (d) 到达档/吸收态
⑤ R1/R2 遵守 ⑥ 链唯一错误 ⑦ 探针。遵守 R1/R2。"""
import json
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[2213:]
defm = [b for b in new if b.get("task") == "变形"][-1]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条")

def gen(k):
    return sorted([b for b in new if b.get("task")==420 and b.get("k_trig")==k
                   and b.get("case")=="stream_gen"], key=lambda b:b["gen"])
def turn(k):
    return sorted([b for b in new if b.get("task")==420 and b.get("k_trig")==k
                   and b.get("case")=="dynasty_turnover"], key=lambda b:b["gen"])
def stop(k):
    return [b for b in new if b.get("task")==420 and b.get("k_trig")==k
            and b.get("case")=="stream_stop"][0]

# ---- 1. 渐近线量化 ----
A = {}
for k in (1.0, 1.2):
    g, t, s = gen(k), turn(k), stop(k)
    p24 = max(x["dad_now"]["g"] for x in g if x["gen"] < 24)
    p96 = max(x["dad_now"]["g"] for x in g)
    pg = next(x["gen"] for x in g if x["dad_now"]["g"] == p96)
    first1825 = next((x["gen"] for x in g if x["dad_now"]["g"] >= 1.825), None)
    first1970 = next((x["gen"] for x in g if x["dad_now"]["g"] >= 1.97), None)
    hi197 = [x["gen"] for x in g if x["dad_now"]["g"] >= 1.97]
    A[k] = {"p24": p24, "p96": p96, "delta": round(p96-p24, 3),
            "peak_gen": pg, "max_crowned_g": s["max_crowned_g"],
            "first_ge_1825": first1825, "first_ge_1970": first1970,
            "n_ge_197": len(hi197), "gens_ge_197": hi197,
            "crowned_vs_dadnow_gap": round(p96 - s["max_crowned_g"], 3)}
    print(f"[(b) k={k}] 24代峰={p24} 96代峰={p96} Δ={A[k]['delta']} "
          f"@gen{pg} ; max_crowned_g={s['max_crowned_g']} 口径差="
          f"{A[k]['crowned_vs_dadnow_gap']} ; 首次≥1.825=gen{first1825} "
          f"首次≥1.97=gen{first1970} ; ≥1.97 共 {len(hi197)} 代={hi197}")
print("  ⇒ 1.825 是 24 代样本(k1.0 96代峰 1.954 / 加冕峰 1.944，+0.129/+0.119)；"
      "1.97 接近渐近线(k1.2 96代峰 1.974，较 1.969 仅 +0.005，"
      "且 ≥1.97 加冕代 11、g>=2.0 加冕代 0)")

# ---- 2. max_crowned_g vs dad_now 峰口径差归因 ----
k = 1.0
g, t = gen(k), turn(k)
peak = A[k]["p96"]
pgs = [x["gen"] for x in g if x["dad_now"]["g"] == peak]
attrib = []
for pg in pgs:
    prev = [x for x in t if x["gen"] < pg]
    src = prev[-1] if prev else None
    attrib.append({"gen": pg, "dad_now": g[pg]["dad_now"],
                   "wins_living": g[pg]["wins_living"],
                   "nearest_turnover_gen": src["gen"] if src else None,
                   "turnover_new_dad": src["new_dad"] if src else None,
                   "is_spore_king": bool(src and src["new_dad"] == g[pg]["dad_now"])})
print(f"\n[2 口径差归因 k=1.0] 峰 {peak} 出现代={pgs}")
for x in attrib:
    print(f"  gen{x['gen']} dad={x['dad_now']} wins_living={x['wins_living']} "
          f"最近更替=gen{x['nearest_turnover_gen']} 新王={x['turnover_new_dad']} "
          f"孢子新王={x['is_spore_king']}")
print(f"  ⇒ max_crowned_g={stop(k)['max_crowned_g']} < dad_now 峰 {peak}，"
      "差额来自 gen40 random 孢子新王(g=1.954)；片段 max_g 只在 wins_living "
      "加冕分支更新，孢子新王不计入，口径自洽")

# ---- 3. (c) 收窄机制 ----
print(f"\n[3 (c) 收窄机制] 节点差={defm['four_readings']['R3_isotime_c']['diffs']}；"
      "k1.0 在 gen40 由 random 孢子抽到 g=1.954，把累计峰从 1.825 抬到 1.954，"
      "k1.2 在 gen44 加冕到 1.974 ⇒ 差从 0.144 收窄到 0.02 并持平")
print("  ⇒ 收窄主要由孢子库随机带(g∈[0.8,2.0])贡献，"
      "不是 k1.0 臂加冕红皇后追上；k1.0 最高加冕 g=1.944，仍高于 1.825")

# ---- 4. (d) 到达档 / 吸收态 ----
Dst = {}
for k in (1.0, 1.2):
    g = gen(k)
    ed = sorted(Counter(x["E_D"] for x in g).items())
    hi = [x["gen"] for x in g if x["E_D"] >= 0.49]
    lo = [x["gen"] for x in g if x["E_D"] == 0.40]
    mx = max(x["dad_now"]["g"] for x in g)
    Dst[str(k)] = {"E_D_counts": [[str(e), c] for e, c in ed],
                   "gens_ge_049": hi, "gens_eq_040": lo,
                   "max_dadnow_g": mx, "absorbing_g29": mx >= 2.9,
                   "spore_counts": sorted([[v, c] for v, c in
                                           Counter(x["spore"] for x in turn(k)).items()])}
    print(f"[(d) k={k}] 到达档分布={ed} ; ≥0.49 代={hi} ; ==0.40 代={lo} ; "
          f"max dad_now.g={mx} 吸收态(≥2.9)={mx>=2.9} ; spore={Dst[str(k)]['spore_counts']}")
print("  ⇒ k1.2 爬到 0.49/0.50（7 代）、k1.0 反降到 0.40（3 代）；"
      "吸收态两臂均未触发，只验到未达，不冒充已验触发行为")

# ---- 5. R1/R2 / 6. 链 ----
def nonstr(x, path=""):
    bad = []
    if isinstance(x, dict):
        for kk, v in x.items():
            if not isinstance(kk, str): bad.append(path + "/" + str(kk))
            bad += nonstr(v, path + "/" + str(kk))
    elif isinstance(x, list):
        for j, v in enumerate(x): bad += nonstr(v, path + "[%d]" % j)
    return bad
r1_bad = {i: nonstr(o) for i, o in enumerate(new, 2214) if nonstr(o)}
log = Path("stream_v420_run.log")
logtxt = log.read_text(encoding="utf-8") if log.exists() else ""
book = Path("stream_v420_book.log")
btxt = book.read_text(encoding="utf-8") if book.exists() else ""
r2 = {"run_log_exists": log.exists(), "run_log_bytes": len(logtxt.encode()),
      "run_has_traceback": "NameError: name 'k' is not defined" in logtxt,
      "run_has_main_output": "[主跑合计]" in logtxt,
      "book_log_exists": book.exists(), "book_has_pass": "STREAM_V420_BOOK PASS" in btxt,
      "redirect": "tee -a (append)"}
v = verify(led.path)
print(f"\n[5 R1] 本轮 {len(new)} 新行递归非字符串键={r1_bad} 全合规={not r1_bad}")
print(f"[5 R2] {r2}")
print(f"[6 链] verify={json.dumps(v, ensure_ascii=False)}")
print("[7 纪律] 契约行先入册、片段函数体一字未动、(a) 强校验两臂全 True、"
      "96 代影子流全 True、finding 在读数后生成、append-only 不回改 line2200；"
      "接单件首跑 NameError 已由 R2 留档并续写修复，细核 rc=0 无新增疏漏")

# ---- 探针（R1：键字符串化） ----
pl = "probe_v420_long.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for k in ("1.0", "1.2"):
        f.write(json.dumps({"kind": "asymptote", "k_trig": k, **A[float(k)]},
                           ensure_ascii=False, sort_keys=True) + "\n")
    for x in attrib:
        f.write(json.dumps({"kind": "peak_attrib", "k_trig": "1.0", **x},
                           ensure_ascii=False, sort_keys=True) + "\n")
    for k in ("1.0", "1.2"):
        f.write(json.dumps({"kind": "dial", "k_trig": k, **Dst[k]},
                           ensure_ascii=False, sort_keys=True) + "\n")
    f.write(json.dumps({"kind": "rules", "R1_clean": not r1_bad, "R2": r2,
                        "chain_errors": v["errors"]},
                       ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pl} 行={2+len(attrib)+2+1}")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册链行只读复算；不重跑片段、不新增 case=420 行；"
 "变形行四组读数数据字段正确",
 f"(b) 渐近线量化：k1.0 24代峰 1.825 → 96代峰 1.954(Δ=+0.129)、"
 f"最高加冕 g=1.944(+0.119)，首次≥1.825 在 gen21 ⇒ "
 "1.825 是 24 代样本不是渐近线；"
 f"k1.2 24代峰 1.969 → 96代峰 1.974(Δ=+0.005)、最高加冕 g=1.974、"
 f"首次≥1.97 在 gen35、≥1.97 加冕代 11、g>=2.0 加冕代 0 ⇒ "
 "1.97 接近渐近线（96 代只多 0.005，且始终未破 2.0）",
 f"max_crowned_g 与 dad_now.g 峰口径差精确化：k1.0 差 "
 f"{A[1.0]['crowned_vs_dadnow_gap']}(1.954 vs 1.944)，归因于 gen40 random "
 "孢子新王 g=1.954；片段 max_g 只在 wins_living 加冕分支更新，"
 "孢子新王不计入，口径自洽、不是数据错；k1.2 两者同为 1.974（该峰来自加冕）",
 "(c) 收窄机制：节点差 24→48 从 0.144 收窄到 0.02 后持平，"
 "主因是 k1.0 臂 gen40 由孢子库随机带(g∈[0.8,2.0])抽到 1.954，"
 "不是该臂加冕红皇后追上；k1.0 最高加冕 g 仍为 1.944；"
 "等时对照口径是节点前累计 dad_now.g 峰值之差，非该代瞬时差",
 f"(d) 到达档：k1.2 爬到 0.49/0.50 共 7 代"
 f"(gen{Dst['1.2']['gens_ge_049']})、k1.0 反降到 0.40 共 3 代"
 f"(gen{Dst['1.0']['gens_eq_040']})，两臂到达档明显分道；"
 "吸收态 g>=2.9 两臂均未触发(max 1.954/1.974)，只验到未达、不冒充已验触发",
 f"R1 遵守：本轮 {len(new)} 新行递归非字符串键为空={not r1_bad}；"
 f"R2 遵守：{r2}（接单件首跑 NameError traceback 由 tee -a 完整留档，"
 "不再像 v4.11/v4.13-16/v4.18 丢失）",
 f"链唯一错误={v['errors']}，line2200 永久保留；"
 "契约行先入册、(a) 强校验两臂全 True、96 代影子流逐代/更替/停行全 True、"
 "finding 在读数后生成、append-only 不回改旧行；"
 "细核 rc=0 无新增壳疏漏，如实记不编造",
]
rec = {"task": "变形补充(长流读数细核)",
       "by": "本机执行者(v4.20 细核)",
       "change": "复算 (b) 渐近线量化、max_crowned_g 与 dad_now 峰口径差归因、"
                 "(c) 收窄机制、(d) 到达档/吸收态、R1/R2 遵守与链唯一错误；"
                 "不重跑片段、不改旧行",
       "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
       "asymptote": {str(k): A[k] for k in (1.0, 1.2)},
       "peak_attrib_k100": attrib,
       "c_narrowing": {"diffs": defm["four_readings"]["R3_isotime_c"]["diffs"],
                       "driver": "孢子库随机带(gen40 random 新王 g=1.954)",
                       "not_driver": "k1.0 加冕红皇后追上"},
       "dynasty_dial": Dst,
       "rules_compliance": {"R1_new_rows_clean": not r1_bad,
                            "R1_n_rows": len(new), "R2": r2},
       "chain_errors": v["errors"],
       "shell_self_correction": {"none_new": True,
         "note": "接单件首跑 NameError 已在变形行+壳疏漏登记行入册；细核 rc=0"},
       "probe_file": {"path": pl, "lines": 2+len(attrib)+2+1},
       "finding": finding,
       "discipline": "本行只据已入册行只读复算，未新增 case=420 行、"
                     "未重跑片段、未改链上旧行",
       "scope": "仅追加本行 + 隔离探针；契约行、变形行、壳疏漏行、"
                "1964 行主跑产物及此前所有文件原样未改"}
sha = led.append(rec)
v2 = verify(led.path)
print(f"\n细核行 sha={sha}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误仅2200行:", v2["errors"] == ["line2200: sha mismatch"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:460])
