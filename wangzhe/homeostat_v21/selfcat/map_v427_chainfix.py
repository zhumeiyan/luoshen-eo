#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.27 收口：line10016 断链诊断、丢失竞技行显式补刻、判词口径精确化、
壳疏漏登记。append-only：不回改、不删除任何已入册行。"""
import json, hashlib, re, os
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import _arena_v38_trig, HomeostatTrig
from map_v427_接单件 import DAD, MAIN_ARM, MAIN_E_D, kernel_replay, PAT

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
BAD = 10016
b = L[BAD-1]["body"]
print("[断点] line", BAD, "case", b.get("case"),
      "body_prev 在全链出现行", {r["sha"]: n for n, r in enumerate(L, 1)}.get(b.get("prev_sha")))

# ---- 缺失竞技行 ----
have = {}
for n, r in enumerate(L, 1):
    m = PAT.search(str(r["body"].get("case", "")))
    if m:
        have[(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)))] = r["body"]
miss = [(k, E, g, s) for k in (120, 100)
        for E in ([65, 70, 75, 80] if k == 120 else [65])
        for g in range(800, 2001, 25) for s in range(12)
        if (k, E, g, s) not in have]
print("[缺失竞技行]", miss, "实到", len(have), "应有", 2940)

# ---- 补刻（隔离账本生成 + 内核重放逐字段核验） ----
probe = "probe_v427_reconstruct.jsonl"
if os.path.exists(probe): os.remove(probe)
tmp = Ledger(probe)
RECON = []
for k, E, g, s in miss:
    kk, EE, gg = k / 100, E / 100, g / 1000
    kid = {"g": gg, "cap": 2.296, "arena_seed": s, "lineage_seed": s * 7 + 3}
    tag = f"s427_k{k}_E{E}_g{g}_s{s}"
    _arena_v38_trig(tmp, kid, DAD, tag, k_trig=kk, E_D=EE)
    row = [x for x in bodies(probe) if x.get("case") == f"arena2_{tag}"][-1]
    # 内核重放独立核验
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
    # 与同 (k,E,g) 的邻居 s7/s9 行对照
    nb = {ss: have[(k, E, g, ss)]["kid"]["D_steps"]
          for ss in (7, 9) if (k, E, g, ss) in have}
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

# ---- 口径精确化数据 ----
v425 = {}
for x in L:
    if x["body"].get("task") == 425 and x["body"].get("case") == "lock_zone_map":
        v425[str(x["body"]["k_trig"])] = {ek: v["window"]
            for ek, v in x["body"]["map"].items()}
main_maps = [x["body"] for x in L if x["body"].get("task") == 427
             and x["body"].get("case") == "beyond_dial_map"]
M = {x["k_trig"]: x["map"] for x in main_maps}
ceiling_band = "(0.60, 0.65]"
print("[口径] v4.25 窗", v425, "; 本轮主臂窗",
      {ek: v["window"] for ek, v in M[1.2].items()},
      "; 天花板区间", ceiling_band)

# ---- 入册 ----
s1 = led.append({"task": "变形补充(断链诊断与补刻)",
  "by": "本机执行者(v4.27 链核)",
  "change": "诊断 line10016、定位 1 行缺失竞技行、给显式补刻与口径精确化；"
            "append-only 不回改",
  "diagnosis": D, "blank_line_splitlines_index": blanks,
  "missing_arena": [list(x) for x in miss],
  "arena_rows_observed": len(have), "arena_rows_expected": 2940,
  "reconstruction": [{k: v for k, v in x.items() if k != "row"} for x in RECON],
  "v426_hypothesis_recheck": {
    "v426_hypothesis": "疑似壳级并发只读 I/O 落盘事故",
    "this_round": "主跑期间未做任何并发账本读（仅 py_compile 细核脚本），"
                  "仍丢 1 行 ⇒ 并发只读假说未获证实",
    "current_status": "本机 FS 追加写入偶发丢行（根因未定位、不冒充已定位）；"
                      "v4.26 诊断行的『疑似』措辞保留，不回改"},
  "main_run_fail_correction": {
    "printed": "MAP_V427_RUN FAIL",
    "cause": "主跑末尾 expect_err 严格按既有 4 处错误比对，本轮新增 line10016 ⇒ FAIL；"
             "不是片段/地图数据失败",
    "data_checks": "三轨复算 book vs 入册行=book vs 内核重放=入册行 vs 内核重放=True，"
                   "245 格全一致；2 条 beyond_dial_map 齐",
    "note": "不回改主跑打印，以本行更正为准"},
  "finding": [
    "链上错误由既有 4 处增至 5 处：新增 line10016 prev_sha断（arena2_s427_k120_"
    "E65_g1350_s9），其 body.prev_sha 指向的 sha 在全链不存在；"
    "实到 2939 条竞技行、应到 2940 ⇒ 缺 arena2_s427_k120_E65_g1350_s8；"
    "另有 1 个空行残留于 splitlines 10018（s9 行之后），与 v4.26 的"
    "『整行缺失 + 空行残留』形态同款",
    "v4.26『疑似并发只读 I/O』假说本轮未获证实：本轮主跑期间未做并发账本读，"
    "仍丢失 1 行 ⇒ 更像本机 FS 追加写入偶发丢行，根因未定位、不冒充已定位；"
    "v4.26 诊断行的『疑似』措辞按 append-only 保留",
    "补刻行显式标记 reconstructed，由片段 kid 公式 + HomeostatTrig 内核重放生成，"
    "逐字段核验 True，并与同 (k,E,g) 邻居 s7/s9 的 D_steps 对照；"
    "空行保留、不删除不回填",
    "MAP_V427_RUN FAIL 由 expect_err 严格按 4 处旧错比对造成，不是地图数据失败："
    "245 格三轨复算全一致、2 条 beyond_dial_map 齐；不回改主跑打印，以本行更正为准",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})
s2 = [led.append(x["row"]) for x in RECON]
s3 = led.append({"task": "变形补充(判词口径精确化)",
  "by": "本机执行者(v4.27 链核)",
  "change": "钉准天花板区间/两缘合拢形态/对照臂判别力/机制预期量化；"
            "append-only 不回改变形行",
  "precision": {
    "ceiling": {"deform_finding": "触发机器真天花板=0.65（首个 k1.2 闭窗档）",
      "refined": f"0.65 是本轮测的首个 k1.2 闭窗档，真天花板落在 {ceiling_band}；"
                 "v4.25 已入册 0.60 窗=[1.1,1.925]（宽 0.825），"
                 "0.60→0.65 一步内由几乎全谱开窗变全闭 ⇒ "
                 "不冒充边界恰为 0.65，0.60~0.65 之间未测",
      "E080_open": False,
      "branch_taken": "片段 (d) 第一支：入册为墙；第二支『表盘之上还有世界/扩表盘』未落"},
    "two_edges": {"question": "闭窗从哪档开始、两缘怎么合拢",
      "answer": "本轮 4 档全部 0/49 活格，左缘/右缘均不存在 ⇒ "
                "不是逐档收窄合拢，而是 0.60 宽窗到 0.65 全闭的一步悬崖；"
                "细格 49 × 12 seed 全谱下无一处存活，排除分辨率伪岸"},
    "control_arm": {"question": "k1.0 对照 0.65 仍全 4 步离决（闭锁归因再钉一遍）",
      "observed": "k1.0 0.65 逐 seed 588/588 全 4 步；但同档 k1.2 也全闭",
      "refined": "0.65 档两臂同闭 ⇒ 该档对照不再具备判别力；"
                 "k_trig 的判别力由 v4.25 在 0.55/0.60 已实证（k1.0 全闭 vs "
                 "k1.2 宽窗），本轮 0.65 之上闭锁归因于场压而非触发旋钮"},
    "mechanism": {"claim": "折回深度随 E_D 涨，S 终将击穿抬高的阈值 0.5*k_trig",
      "probe": "HomeostatTrig(k_trig=1.2) 内核重放，阈值 0.6，E 5 档 × g 3 档 × 12 seed",
      "observed": "max_abs(S-H) 均值 0.60 档 g=1.4/1.8 为 0.7297、"
                  "0.65 档全 g 1.0508、0.80 档全 g 1.2909；"
                  "E≥0.65 各 (E,g) 组合 12/12 seed 在 4 步离决、"
                  "阈值击穿步数 48=4×12，与 g 无关",
      "status": "机制预期与实测方向一致且给出 g 无关性的量化解释；"
                "仍只作关联实证，不冒充严格因果证明"},
    "death_spectrum": "5 个 (k,E) 组合逐 seed distinct 全 [4]；"
                      "k1.2|E0.65 为 587/588（缺的 1 正是补刻的 s8），"
                      "其余 588/588；与 v4.13 粗图 4 步口径一致，"
                      "细格下不是 [20,400]/[5,6,400] 那样的分叉谱",
  },
  "finding": [
    f"天花板口径精确化：变形行『真天花板=0.65』应读作『0.65 是本轮测的首个 "
    f"k1.2 闭窗档，真天花板落在 {ceiling_band}』；v4.25 已入册 0.60 窗 "
    "[1.1,1.925]（宽 0.825），0.60→0.65 一步由宽窗变全闭，"
    "0.60~0.65 之间未测、不冒充边界恰为 0.65",
    "片段 (d) 第一支落（入册为墙）、第二支『0.80 仍开 ⇒ 表盘之上还有世界，"
    "流件随后扩表盘』未落：0.80 仍开=False；本轮未跑流件，不冒充已扩表盘",
    "(a) 两缘合拢形态：4 档全 0/49 活格、左右缘皆 None ⇒ "
    "不是逐档收窄合拢，是 0.60 宽窗到 0.65 全闭的一步悬崖；"
    "49 格 × 12 seed 全谱无存活格，排除分辨率伪岸",
    "(c) 对照判别力精确化：k1.0 0.65 逐 seed 588/588 全 4 步成立，"
    "但同档 k1.2 也全闭 ⇒ 该档对照不再判别；k_trig 判别力由 v4.25 在 "
    "0.55/0.60 实证，0.65 之上闭锁归因于场压而非触发旋钮",
    "机制预期量化与实测方向一致：max_abs(S-H) 随 E_D 从 0.7297 涨到 1.2909，"
    "E≥0.65 时 12/12 seed 在 4 步离决且阈值(0.6)击穿步数与 g 无关 ⇒ "
    "解释了本轮 g 全谱同时全闭；只作关联实证，不冒充严格因果证明",
    "死步谱：5 个 (k,E) 组合逐 seed distinct 全 [4]；k1.2|E0.65 为 587/588"
    "（缺的 1 正是补刻的 s8），其余 588/588；与 v4.13 粗图 4 步口径一致，"
    "不是 v4.25 那种 [20,400]/[5,6,400] 分叉谱",
    "append-only：不回改变形行/细核行/主跑打印；既有 5 处链错永久保留",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})
s4 = led.append({"task": "变形补充(壳疏漏登记)",
  "by": "本机执行者(v4.27 链核)",
  "change": "登记本轮壳疏漏与 R2 遵守；只追加登记行，不回改旧行、不重跑主流程",
  "shell_issues": [
    {"n": 1, "err": "主跑 expect_err 硬编码既有 4 处错误，新增 line10016 即 FAIL",
     "effect": "MAP_V427_RUN FAIL 打印，实质数据检查全绿",
     "fix": "由断链诊断与补刻行更正；不回改打印"},
    {"n": 2, "err": "1 条 append 落盘行丢失 + 1 空行残留（本机 FS 偶发）",
     "effect": "line10016 prev_sha断、竞技行 2939/2940",
     "fix": "显式 reconstructed 补刻 + 内核重放核验；"
            "根因未定位，且本轮无并发读 ⇒ v4.26 并发只读假说未证实"},
  ],
  "R2": {"log": "map_v427_run.log / map_v427_detail.log / map_v427_chainfix.log (tee -a)",
         "traceback_or_diag_kept": True,
         "note": "主跑与细核均 rc=0 无 traceback；诊断/补刻/精确化过程全部入册留档"},
  "finding": [
    "两笔壳疏漏逐笔登记：expect_err 硬编码 / 落盘丢行+空行残留；"
    "均不是片段函数体错误，片段 map_v427 一字未动",
    "R2 生效：主跑/细核/收口日志全部 tee -a 留档，诊断与补刻过程入册，"
    "不出现 v4.11/v4.13-16/v4.18 那样 > 覆盖丢失",
    "链上错误由 4 处增至 5 处，本轮如实交付、不掩盖、不回滚；"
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
          "line10016: prev_sha断"]
print("错误恰为五处:", v["errors"] == expect)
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
