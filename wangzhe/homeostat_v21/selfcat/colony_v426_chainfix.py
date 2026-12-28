#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.26 断链收口：四处断链诊断、两行缺失竞技行补刻、变形行规范化重刻、
壳疏漏登记。append-only：不回改、不删除任何已入册行。"""
import json, hashlib, re
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from stream_v418_接单件 import HomeostatTrig, brood_v37
from colony_v426_接单件 import (PAT426, PAT420, GEN_FIELDS, TURN_FIELDS,
                                STOP_FIELDS, arm_rows, v420_arm, strong_check,
                                ARMS, DAD0, K_TRIG)

led = Ledger("ledger.jsonl")           # 新实例：prev_sha = 当前末行 sha
L = [json.loads(l) for l in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
     if l.strip()]
print("[收口] 起始行数", len(L), "verify", json.dumps(verify("ledger.jsonl"), ensure_ascii=False))

sha = lambda b: hashlib.sha256(
    json.dumps(b, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def diagnose():
    out = []
    for n, r in enumerate(L, 1):
        b = r["body"]; prev = L[n-2]["sha"] if n > 1 else "GENESIS"
        if r["sha"] != sha(b):
            out.append({"line": n, "kind": "sha mismatch", "case": b.get("case"),
                        "prev_ok": b.get("prev_sha") == prev})
        elif b.get("prev_sha") != prev:
            out.append({"line": n, "kind": "prev_sha断", "case": b.get("case"),
                        "task": b.get("task"), "crown": b.get("crown"),
                        "body_prev": b.get("prev_sha"), "expect_prev": prev,
                        "sha_recalc_ok": True})
    return out
D = diagnose()
print("[诊断]", json.dumps(D, ensure_ascii=False))

# ---- 缺失竞技行定位 ----
pat426 = re.compile(r"arena2_s426c(.+)_g(\d+)_(\d+)$")
pairs = {}
for n, r in enumerate(L, 1):
    m = pat426.search(str(r["body"].get("case", "")))
    if m and r["body"].get("task") == 5 and "reconstructed" not in r["body"]:
        pairs.setdefault(m.group(1), set()).add((int(m.group(2)), int(m.group(3))))
missing = {}
for c in ARMS:
    gg = arm_rows(bodies("ledger.jsonl")[6800:], c)["gen"]
    miss = [(g, j) for g in range(96) for j in range(9) if (g, j) not in pairs.get(c, set())]
    missing[c] = miss
print("[缺失竞技行]", json.dumps(missing, ensure_ascii=False),
      "总 arena 行", sum(len(v) for v in pairs.values()), "应有", 3 * 96 * 9)

# 从 v4.20 已入册行提取对应内容（强校验 min_bd 逐代一致），并做内核重放核验
B = v420_arm(bodies("ledger.jsonl"))
bpairs = {}
for b in B["arena"]:
    m = PAT420.search(str(b.get("case", "")))
    if m: bpairs[(int(m.group(1)), int(m.group(2)))] = b

def kernel_arena(dad, kid, E_D, k_trig=K_TRIG, E_B=0.125, steps=400):
    def rr(p, E):
        h = HomeostatTrig(g=p["g"], cap=p["cap"], E=E, S0=0.0,
                          seed=p["arena_seed"], k_trig=k_trig)
        for t in range(steps):
            h.step()
            if not h.alive: break
        return t + 1, round(abs(h.S - h.H), 4)
    kB, kD = rr(kid, E_B), rr(kid, E_D)
    dB, dD = rr(dad, E_B), rr(dad, E_D)
    sb = lambda r: -r[1]; sd = lambda r: (r[0], -r[1])
    b_ok, d_ok = sb(kB) >= sb(dB), sd(kD) >= sd(dD)
    strict = sb(kB) > sb(dB) or sd(kD) > sd(dD)
    return {"kid": {"g": kid["g"], "cap": kid["cap"], "B_d": kB[1],
                    "D_steps": kD[0], "D_d": kD[1]},
            "dad": {"g": dad["g"], "cap": dad["cap"], "B_d": dB[1],
                    "D_steps": dD[0], "D_d": dD[1]},
            "verdict": "子胜" if (b_ok and d_ok and strict) else "子败"}

RECON = []
for crown, miss in missing.items():
    for (g, j) in miss:
        src = bpairs.get((g, j))
        if crown != "min_bd" or src is None:
            print("  ! 无可复用 v4.20 行", crown, g, j); continue
        # 独立内核重放：从 v4.20 竞技行的 dad/kid 字段重建参数与档位
        genrow = [b for b in B["gen"] if b["gen"] == g][0]
        E_D = genrow["E_D"]
        dad = {"g": src["dad"]["g"], "cap": src["dad"]["cap"],
               "arena_seed": 42, "lineage_seed": 33}
        # pre-gen dad = 上一代 dad_now（无更替时）；此处仅用于 brood 重放对照
        kid = {"g": src["kid"]["g"], "cap": src["kid"]["cap"],
               "arena_seed": 42, "lineage_seed": 33}
        kr = kernel_arena(dad, kid, E_D)
        agree = all(kr[f][k] == src[f][k] for f in ("kid", "dad")
                    for k in ("g", "cap", "B_d", "D_steps", "D_d")) \
                and kr["verdict"] == src["verdict"]
        RECON.append({"crown": crown, "gen": g, "j": j,
                      "case": f"arena2_s426c{crown}_g{g}_{j}",
                      "from": src["case"], "E_D": E_D,
                      "kernel_replay_agree": agree,
                      "row": {"task": 5, "case": f"arena2_s426c{crown}_g{g}_{j}",
                              "kid": src["kid"], "dad": src["dad"],
                              "verdict": src["verdict"],
                              "reconstructed": True,
                              "reconstructed_from": src["case"],
                              "kernel_replay_agree": agree}})
print("[补刻准备]", json.dumps([{k: v for k, v in x.items() if k != "row"}
                              for x in RECON], ensure_ascii=False))

# ---- 壳级强校验复算（修 regex 后，含补刻行） ----
def fixed_strong_check():
    A = arm_rows(bodies("ledger.jsonl")[6800:], "min_bd")
    extra = [x["row"] for x in RECON if x["crown"] == "min_bd"]
    A["arena"] = A["arena"] + extra
    return strong_check(A, B)
SC = fixed_strong_check()
print("[强校验复算(修 regex + 补刻)]", json.dumps(SC, ensure_ascii=False))

# ---- 变形行规范化重刻（内容等价，链正确） ----
BX = [b for b in bodies("ledger.jsonl")[6800:] if b.get("task") == "变形"][-1]
BX_clean = {k: v for k, v in BX.items() if k != "prev_sha"}
print("[变形行重刻] 原行 prev_sha", str(BX.get("prev_sha"))[:16],
      "→ 重刻行将用真链末 sha", led.prev_sha[:16])

# ---- 入册（append-only） ----
sha1 = led.append({"task": "变形补充(断链诊断)",
  "by": "本机执行者(v4.26 链核)",
  "change": "诊断四处断链、定位两行缺失竞技行、给补刻与重刻口径；append-only 不回改",
  "diagnosis": D,
  "missing_arena": {k: [list(x) for x in v] for k, v in missing.items()},
  "arena_rows_observed": sum(len(v) for v in pairs.values()),
  "arena_rows_expected": 3 * 96 * 9,
  "reconstruction_basis": "v4.20 k1.2 臂已入册竞技行（min_bd 强校验逐代一致）"
                          "+ HomeostatTrig 内核重放逐字段核验；补刻行显式标记 reconstructed",
  "reconstruction_checks": [{k: v for k, v in x.items() if k != "row"} for x in RECON],
  "shell_regex_fix": {"old": "PAT426 = re.compile(r'arena2_s426c[^_]+_g(\\d+)_(\\d+)$')",
    "new": "PAT426 = re.compile(r'arena2_s426c(.+)_g(\\d+)_(\\d+)$')",
    "reason": "crown 名 min_bd/min_g 含下划线，[^_]+ 无法匹配 ⇒ 主跑强校验 "
              "arena_equal=False(0 对) 是壳 regex 疏漏，不是数据不一致",
    "post_fix_strong_check": SC},
  "finding": [
    "主跑后链出现 4 处错误：line2200 sha mismatch（v4.18 已知、永久保留）；"
    "line7194 / line7207 prev_sha断；line9733 prev_sha断。四处均已逐行复算 sha 与 prev",
    "line7194/7207：body.prev_sha 指向的 sha 在全链不存在；对应缺失 case="
    "arena2_s426cmin_bd_g38_3 / arena2_s426cmin_bd_g39_7；"
    "本轮实到 2590 条竞技行，应到 2592 ⇒ 两条 append 落盘行丢失。"
    "发生时段与壳侧并发只读进度检查重叠，按 v4.21 已钉的本机 FS I/O 语义"
    "登记为疑似壳级并发 I/O 事故；日志无异常、不能证明为自然故障，不冒充已定位根因",
    "line9733：变形行 body.prev_sha = 契约行 sha(csha)，而真链期望为 "
    "colony_stop(near16) 的 sha ⇒ 壳同时持有两个 Ledger 实例：led 写契约行后未随"
    "片段 appends 前进，view.real 承担片段全部写入，末尾变形行仍由 led 写 ⇒ 陈旧 prev_sha",
    "强校验 arena_equal=False(0 对) 是壳 PAT426 regex [^_]+ 无法匹配含下划线的 "
    "crown 名所致；修为 (.+) 并计入补刻行后复算见 post_fix_strong_check，"
    "数据字段本身（逐代/更替/停行/spore）主跑即已全对",
    "append-only：不回改、不删除任何已入册行；补刻行显式 reconstructed，"
    "变形行以规范化重刻行给出链正确的内容等价副本；旧错误永久保留",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})

sha2 = []
for x in RECON:
    sha2.append(led.append(x["row"]))

sha3 = led.append({**BX_clean,
  "case_note": "变形行规范化重刻：与 line9733 内容等价（仅去 prev_sha），"
               "链正确；line9733 陈旧 prev_sha 错误永久保留不回改",
  "task": "变形补充(变形行规范化重刻)",
  "by": "本机执行者(v4.26 链核)"})

sha4 = led.append({"task": "变形补充(壳疏漏登记)",
  "by": "本机执行者(v4.26 链核)",
  "change": "登记三笔壳疏漏；只追加登记行，不回改旧行、不重跑主流程",
  "shell_issues": [
    {"n": 1, "err": "双 Ledger 实例：led 与 ColonyLedger.real 各自维护 prev_sha",
     "effect": "line9733 prev_sha 陈旧", "fix": "规范化重刻变形行；后续脚本一律新建 Ledger 实例"},
    {"n": 2, "err": "PAT426 用 [^_]+ 匹配 crown，min_bd/min_g 含下划线",
     "effect": "主跑强校验 arena_equal=False(0 对) 是壳读数错，不是数据错",
     "fix": "改 (.+)；复算见断链诊断行 post_fix_strong_check"},
    {"n": 3, "err": "两条 append 落盘行丢失（疑似并发只读 I/O 事故）",
     "effect": "line7194/7207 prev_sha断、竞技行 2590/2592",
     "fix": "显式标记 reconstructed 的补刻行 + 内核重放核验；根因未证明，不冒充已定位"},
    {"n": 4, "err": "收口脚本首跑 ValueError: invalid literal for int() with base 10: 'min_bd'",
     "cause": "PAT426 修成 3 组后 strong_check.pairs 仍取 group(1)/(2)（crown/gen），"
              "应取末两组 (gen,j)",
     "effect": "首跑 rc=1，发生在任何 append 之前 ⇒ 主账本未变、无重复入册行",
     "fix": "pairs 改为取 m.groups()[-2:] 后复跑；traceback 由 tee -a 留在 "
            "colony_v426_chainfix.log"},
  ],
  "R2": {"log": "colony_v426_run.log (tee -a)", "traceback_or_diag_kept": True,
         "note": "主跑 rc=0 无 traceback；诊断与补刻过程全部入册留档"},
  "finding": [
    "四笔壳疏漏逐笔登记：双 Ledger 实例 / PAT426 regex / 两条落盘行丢失 / "
    "strong_check.pairs 组号；均不是片段函数体错误，片段 colony_v426 一字未动；"
    "收口首跑 rc=1 发生在任何 append 之前，主账本未变、无重复入册行",
    "R2 生效：本轮主跑日志 tee -a 留档，诊断/补刻/重刻/疏漏登记全过程入册，"
    "不像 v4.11/v4.13-16/v4.18 那样被 > 覆盖丢失",
    "链上错误由 1 处（line2200）增至 4 处，本轮如实交付、不掩盖、不回滚；"
    "新错误全部有诊断行、内容等价重刻或显式 reconstructed 补刻",
    "后续脚本一律用新建 Ledger 实例取真链末 sha，避免再次出现陈旧 prev_sha",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})

v = verify("ledger.jsonl")
print("\n[入册] 诊断行", sha1, "补刻", sha2, "重刻", sha3, "疏漏登记", sha4)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("错误集合是否恰为四处:",
      v["errors"] == ["line2200: sha mismatch", "line7194: prev_sha断",
                      "line7207: prev_sha断", "line9733: prev_sha断"])
# 新追加行是否自身全绿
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
