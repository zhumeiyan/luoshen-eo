#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.29 收口：line15271 断链诊断、丢失竞技行显式补刻、(a)(b)(c)(d) 判词精确化、
壳疏漏登记。append-only：不回改、不删除任何已入册行。"""
import json, hashlib, re, os
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import _arena_v38_trig, HomeostatTrig
from edge_v429_接单件 import DAD, K_TRIG, E_D, kernel_replay, PAT

led = Ledger("ledger.jsonl")           # 新实例取真链末 sha
raw = Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
L = [json.loads(l) for l in raw if l.strip()]
print("[收口] 起始非空行", len(L), "splitlines", len(raw),
      "verify", json.dumps(verify("ledger.jsonl"), ensure_ascii=False))
sha = lambda b: hashlib.sha256(
    json.dumps(b, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

# ---- 诊断 ----
blanks = [i for i, l in enumerate(raw, 1) if not l.strip()]
D = []
for n, r in enumerate(L, 1):
    b = r["body"]; prev = L[n-2]["sha"] if n > 1 else "GENESIS"
    if r["sha"] != sha(b):
        D.append({"line": n, "kind": "sha mismatch", "case": b.get("case"),
                  "prev_ok": b.get("prev_sha") == prev})
    elif b.get("prev_sha") != prev:
        D.append({"line": n, "kind": "prev_sha断", "case": b.get("case"),
                  "body_prev": b.get("prev_sha"), "expect_prev": prev,
                  "sha_recalc_ok": True})
print("[诊断]", json.dumps(D, ensure_ascii=False))
print("[空行 splitlines 索引]", blanks)
BAD = 15271
b = L[BAD-1]["body"]
print("[断点] line", BAD, "case", b.get("case"),
      "body_prev 在全链出现行",
      {r["sha"]: n for n, r in enumerate(L, 1)}.get(b.get("prev_sha")))

# ---- 缺失竞技行 ----
have = {}
for n, r in enumerate(L, 1):
    m = PAT.search(str(r["body"].get("case", "")))
    if m:
        have[(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)))] = r["body"]
miss = [(120, 605, g, s) for g in range(800, 2001, 25) for s in range(12)
        if (120, 605, g, s) not in have]
print("[缺失竞技行]", miss, "实到", len(have), "应有", 588)

# ---- 补刻（隔离账本生成 + 内核重放逐字段核验） ----
probe = "probe_v429_reconstruct.jsonl"
if os.path.exists(probe): os.remove(probe)
tmp = Ledger(probe)
RECON = []
for k, E, g, s in miss:
    kk, EE, gg = k / 100, E / 1000, g / 1000
    kid = {"g": gg, "cap": 2.296, "arena_seed": s, "lineage_seed": s * 7 + 3}
    tag = f"s429_k{k}_E{E}_g{g}_s{s}"
    _arena_v38_trig(tmp, kid, DAD, tag, k_trig=kk, E_D=EE)
    row = [x for x in bodies(probe) if x.get("case") == f"arena2_{tag}"][-1]
    def rr(p, Ef):
        h = HomeostatTrig(g=p["g"], cap=p["cap"], E=Ef, S0=0.0,
                          seed=p["arena_seed"], k_trig=kk)
        for t in range(400):
            h.step()
            if not h.alive: break
        return t + 1, round(abs(h.S - h.H), 4)
    kB, kD = rr(kid, 0.125), rr(kid, EE)
    dB, dD = rr(DAD, 0.125), rr(DAD, EE)
    agree = (row["kid"] == {"g": gg, "cap": 2.296, "B_d": kB[1],
                            "D_steps": kD[0], "D_d": kD[1]}
             and row["dad"] == {"g": DAD["g"], "cap": DAD["cap"],
                                "B_d": dB[1], "D_steps": dD[0], "D_d": dD[1]})
    nb = {ss: have[(k, E, g, ss)]["kid"]["D_steps"]
          for ss in (5, 7) if (k, E, g, ss) in have}
    RECON.append({"case": f"arena2_{tag}", "k_trig": kk, "E_D": EE,
                  "g": gg, "s": s, "kernel_replay_agree": agree,
                  "neighbour_D_steps": {str(x): y for x, y in nb.items()},
                  "row": {"task": 5, "case": f"arena2_{tag}",
                          "kid": row["kid"], "dad": row["dad"],
                          "verdict": row["verdict"],
                          "reconstructed": True,
                          "reconstructed_from": "片段 kid 公式 + HomeostatTrig 内核重放",
                          "kernel_replay_agree": agree}})
if os.path.exists(probe): os.remove(probe)
print("[补刻核验]", json.dumps([{k: v for k, v in x.items() if k != "row"}
                              for x in RECON], ensure_ascii=False))

# ---- 判词读数（从已入册行读，不硬编码） ----
bk = [x["body"] for x in L if x["body"].get("task") == 429
      and x["body"].get("case") == "cliff_edge"][-1]
v428 = [x["body"] for x in L
        if x["body"].get("task") == "变形补充(悬崖判读精确化)"][-1]
mc = v428["two_layer_answer"]["layer_seed_spectrum"]["middle_counts"]
ms = v428["two_layer_answer"]["layer_seed_spectrum"]["middle_states"]
pc = v428["two_layer_answer"]["layer_seed_spectrum"]["profile_counts"]
gi = v428["g_independence_refined"]["this_round"]["g_independent_by_E"]
profiles = sorted({tuple(v) for v in bk["per_g_distinct"].values()})
mid = bk["mid_values"]
print("[判词读数] 0.605 mid_profiles", bk["mid_profiles"], "vs 0.61", mc["E0.61"],
      "; 0.61 mid_states", ms["E0.61"],
      "; 0.605 profile 数", len(profiles), "vs 0.61", pc["E0.61"],
      "; 0.605 长尾 max", max(mid, default=None),
      "; 0.61 长尾 max", max(ms["E0.61"], default=None))

# ---- 入册 ----
s1 = led.append({"task": "变形补充(断链诊断与补刻)",
  "by": "本机执行者(v4.29 链核)",
  "change": "诊断 line15271、定位 1 行缺失竞技行、给显式补刻；"
            "append-only 不回改",
  "diagnosis": D, "blank_line_splitlines_index": blanks,
  "missing_arena": [list(x) for x in miss],
  "arena_rows_observed": len(have), "arena_rows_expected": 588,
  "reconstruction": [{k: v for k, v in x.items() if k != "row"} for x in RECON],
  "io_semantics": {
    "this_round": "主跑期间未做任何并发账本读（仅写细核脚本 + py_compile），"
                  "仍丢 1 行 ⇒ v4.26『疑似并发只读 I/O』假说再次未获证实",
    "blank_line": "本轮空行索引仍为历史 [7208, 10018]，无新空行 ⇒ "
                  "本次是『整行缺失』形态（与 v4.26 g38_3 同款），"
                  "区别于 v4.26 g39_7 / v4.27 g1350_s8 的『空行残留』形态",
    "status": "本机 FS 追加写入偶发丢行，根因未定位、不冒充已定位；"
              "v4.26/v4.27 诊断行的『疑似』措辞按 append-only 保留"},
  "main_run_fail_correction": {
    "printed": "EDGE_V429_RUN FAIL",
    "cause": "主跑 expect_err 严格按既有 5 处错误比对，本轮新增 line15271 ⇒ FAIL；"
             "不是片段/地图数据失败",
    "data_checks": "三口径三轨复算 grid_median/per_g_distinct/mid_values 全 True，"
                   "49 格全一致；1 条 cliff_edge 齐",
    "note": "不回改主跑打印，以本行更正为准"},
  "finding": [
    "链上错误由既有 5 处增至 6 处：新增 line15271 prev_sha断"
    "（arena2_s429_k120_E605_g1250_s7），其 body.prev_sha 指向的 sha 在全链不存在；"
    "实到 587 条竞技行、应到 588 ⇒ 缺 arena2_s429_k120_E605_g1250_s6",
    "本轮无新空行（空行索引仍为历史 7208/10018）⇒ 与 v4.26 g38_3 同款"
    "『整行缺失』形态，区别于 v4.26 g39_7 / v4.27 的『空行残留』；"
    "主跑期间未做并发账本读仍丢行 ⇒ v4.26 并发只读假说再次未获证实，"
    "根因未定位、不冒充已定位",
    "补刻行显式标记 reconstructed，由片段 kid 公式 + HomeostatTrig 内核重放生成，"
    "逐字段核验 True，并与同 (k,E,g) 邻居 s5/s7 的 D_steps 对照",
    "EDGE_V429_RUN FAIL 由 expect_err 硬编码 5 处旧错比对造成，不是地图数据失败："
    "三口径三轨 49 格全一致、1 条 cliff_edge 齐；不回改主跑打印，以本行更正为准",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})
s2 = [led.append(x["row"]) for x in RECON]
s3 = led.append({"task": "变形补充(边界判词精确化)",
  "by": "本机执行者(v4.29 链核)",
  "change": "钉准 (a) 0.605 开闭/(b) 斜坡起点机制预期是否落/"
            "(c) 分叉带起点/(d) 可居世界 X 与区间；"
            "append-only 不回改变形行",
  "precision": {
    "a_open_close": {"observed": "alive_cells=0、window=空（全离决）、左右缘皆 None",
      "verdict": "0.605 闭 ⇒ 真天花板区间 (0.60, 0.605]，X=0.605",
      "v425_060": "0.60 窗 [1.1,1.925]（宽 0.825）仍是最后实测开档",
      "no_interpolation": "0.60~0.605 之间未测，不冒充边界恰为 0.605"},
    "b_slope": {"claim": "越靠近 0.60 斜坡越缓、个体吊命越长（长尾步数）",
      "mid_profiles_0605": bk["mid_profiles"], "mid_profiles_061": mc["E0.61"],
      "mid_values_0605": mid, "mid_states_061": ms["E0.61"],
      "longtail_max_0605": max(mid, default=None),
      "longtail_max_061": max(ms["E0.61"], default=None),
      "observed": "0.605 中间态 distinct 值 17 种（0.61 为 18 种）；"
                  "长尾最大同为 340；0.605 独有 44/54/58，0.61 独有 8/9/24/36",
      "status": "片段机制预期未落：种类数 17<18（未更缓）、长尾最大持平 340"
                "（未更长）⇒ 不能据 0.605 断言『越靠近 0.60 越缓/越长』；"
                "斜坡形状是 0.60 的 [5,6,400] → 0.605 的 17 种 / 0.61 的 18 种"
                "峰值带 → 0.62 14 → 0.63 5 → 0.64 0 收敛，"
                "中间态种类在 0.605~0.61 达峰而非单调",
      "caveat": "mid_profiles 是跨 49 格中间态 distinct 值个数，"
                "与 v4.28『中间态种类数』同口径可比；"
                "不同于 per_g_distinct profile 数（11/11/6/1）"},
    "c_fork_band": {"observed": "0.605 有 11 种 distinct profile、g_independent=False",
      "v428_061_profiles": pc["E0.61"], "v428_g_independent": gi["E0.61"],
      "status": "分叉带起点早于 0.61：0.605 已与 0.61 同为 11 种 profile；"
                "v4.28 精确化行『0.61~0.63 是 g 依赖分叉带』应扩展为 "
                "『0.605~0.63』，g 无关性仍只在 E≥0.64 成立"},
    "d_ceiling": {"X": 0.605, "band": "(0.60, 0.605]",
      "verdict": "合并 v4.28：首个闭窗档 X=0.605 ⇒ 可居世界 = [0.40, 0.605)，"
                 "表盘即世界；表盘 0.60 仍是最后实测开档",
      "v428_band": "(0.60, 0.61]",
      "note": "本轮未跑流件、未扩表盘；0.60~0.605 之间未测"},
  },
  "finding": [
    "(a) 0.605 闭：alive_cells=0、窗空、左右缘皆 None ⇒ 真天花板区间 "
    "**(0.60, 0.605]**、X=0.605；v4.25 0.60 宽窗 [1.1,1.925] 仍是最后实测开档；"
    "0.60~0.605 之间未测、不冒充边界恰为 0.605",
    "(b) 片段机制预期『越靠近 0.60 斜坡越缓、个体吊命越长』**未落**："
    f"0.605 mid_profiles={bk['mid_profiles']}（0.61 为 {mc['E0.61']}，未更缓）、"
    f"长尾最大同为 340（未更长）；0.605 独有 44/54/58、0.61 独有 8/9/24/36。"
    "斜坡真实形状是 0.60 [5,6,400] → 0.605/0.61 的 17/18 种峰值带 → "
    "0.62 14 → 0.63 5 → 0.64 0 收敛，中间态种类在 0.605~0.61 达峰而非单调",
    "(c) 分叉带起点早于 0.61：0.605 已 11 种 distinct profile、g_independent=False，"
    "与 0.61 持平 ⇒ v4.28『0.61~0.63 是 g 依赖分叉带』扩展为『0.605~0.63』，"
    "g 无关性仍只在 E≥0.64 成立",
    "(d) 合并 v4.28：首个闭窗档 X=0.605 ⇒ 入册『可居世界 = [0.40, 0.605)，"
    "表盘即世界』，区间由 v4.28 的 (0.60, 0.61] 收窄到 (0.60, 0.605]；"
    "表盘 0.60 仍是最后实测开档；本轮未跑流件、未扩表盘",
    "口径精确化：mid_profiles 是跨 49 格中间态 distinct 值个数，"
    "与 v4.28 中间态种类数同口径可比，不同于 per_g_distinct profile 数；"
    "append-only：不回改变形行/细核行/主跑打印；既有 6 处链错永久保留",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})
s4 = led.append({"task": "变形补充(壳疏漏登记)",
  "by": "本机执行者(v4.29 链核)",
  "change": "登记本轮壳疏漏与 R2 遵守；只追加登记行，不回改旧行、不重跑主流程",
  "shell_issues": [
    {"n": 1, "err": "主跑 expect_err 硬编码既有 5 处错误，新增 line15271 即 FAIL",
     "effect": "EDGE_V429_RUN FAIL 打印，实质数据检查全绿",
     "fix": "由断链诊断与补刻行更正；不回改打印"},
    {"n": 2, "err": "1 条 append 落盘行丢失（本机 FS 偶发，整行缺失形态）",
     "effect": "line15271 prev_sha断、竞技行 587/588",
     "fix": "显式 reconstructed 补刻 + 内核重放核验；根因未定位，"
            "且本轮无并发读 ⇒ v4.26 并发只读假说再次未证实"},
  ],
  "R2": {"log": "edge_v429_run.log / edge_v429_detail.log / "
                "edge_v429_chainfix.log (tee -a)",
         "traceback_or_diag_kept": True,
         "note": "主跑与细核均 rc=0 无 traceback；诊断/补刻/精确化过程全部入册留档"},
  "finding": [
    "两笔壳疏漏逐笔登记：expect_err 硬编码 / 落盘丢行；"
    "均不是片段函数体错误，片段 edge_v429 一字未动",
    "R2 生效：主跑/细核/收口日志全部 tee -a 留档，诊断与补刻过程入册，"
    "不出现 v4.11/v4.13-16/v4.18 那样 > 覆盖丢失",
    "链上错误由 5 处增至 6 处，本轮如实交付、不掩盖、不回滚；"
    "新增 1 处有诊断行与显式 reconstructed 补刻，永久保留",
    "单 Ledger 实例生效：本轮未出现 v4.26 变形行陈旧 prev_sha 事故",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})

v = verify("ledger.jsonl")
print("\n[入册] 诊断", s1, "补刻", s2, "精确化", s3, "疏漏登记", s4)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
expect = ["line2200: sha mismatch", "line7194: prev_sha断",
          "line7207: prev_sha断", "line9733: prev_sha断",
          "line10016: prev_sha断", "line15271: prev_sha断"]
print("错误恰为六处:", v["errors"] == expect)
L2 = [json.loads(l) for l in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
      if l.strip()]
newrows = L2[len(L):]
print("本收口新增", len(newrows), "行；自身全绿=",
      all(r["sha"] == sha(r["body"]) and r["body"].get("prev_sha") ==
          (L2[len(L)+i-1]["sha"] if i > 0 else L[-1]["sha"])
          for i, r in enumerate(newrows)))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
