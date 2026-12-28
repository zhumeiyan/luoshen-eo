#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.30 终核续写：链收口脚本在 s4 处 TypeError（tuple 键）后，
只修壳、不重跑片段、不回改旧行；字符串化键后补终核精确化行 +
TypeError 疏漏补登记行。append-only。"""
import json, hashlib
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import hang_v430_接单件 as M

led = Ledger("ledger.jsonl")
L = [json.loads(l) for l in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
     if l.strip()]
print("[续写] 起始行数", len(L), "verify",
      json.dumps(verify("ledger.jsonl"), ensure_ascii=False))
sha = lambda b: hashlib.sha256(
    json.dumps(b, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

bk = [x["body"] for x in L if x["body"].get("task") == 430
      and x["body"].get("case") == "hang_anatomy"][-1]
det = [x["body"] for x in L if x["body"].get("task") == "变形补充(吊命解剖细核)"][0]
C1 = det["readings"]["c_g_bands"]; E1 = det["readings"]["e_real_seed_probe"]
tails = [tuple(x) for x in bk["tails"]]
per_g = {}
for g, s, d in tails:
    key = f"{g:.3f}"
    row = per_g.setdefault(key, {"n_tails": 0, "n_still": 0, "n_vanish": 0})
    row["n_tails"] += 1
    vals = [M.kernel_replay(g, s + p) for p in M.PERTURB]
    if any(4 < x < 400 for x in vals): row["n_still"] += 1
    if all(not (4 < x < 400) for x in vals): row["n_vanish"] += 1
# 字符串化（收口脚本 s4 在此处用 tuple 键触发 TypeError，本次改正）
pat = {"|".join(str(z) for z in k): v for k, v in
       Counter((v["n_tails"], v["n_still"], v["n_vanish"])
               for v in per_g.values()).items()}
print("[续写] per_g_pattern 字符串键 =", pat)
print("[续写] bad_keys 自检：", [k for k in pat if not isinstance(k, str)])

expect = ["line2200: sha mismatch", "line7194: prev_sha断",
          "line7207: prev_sha断", "line9733: prev_sha断",
          "line10016: prev_sha断", "line15271: prev_sha断",
          "line16469: sha mismatch", "line16470: sha mismatch"]

s4 = led.append({"task": "变形补充(终核精确化)",
  "by": "本机执行者(v4.30 链核)",
  "change": "钉准 (b) 11 谱覆盖与两条 g 带、(d) 耦合的逐格结构、"
            "链终核；收口脚本 s4 的 tuple 键已字符串化后补写；"
            "append-only 不回改任何旧行",
  "b_final": {"bands": C1["bands"], "n_tail_gs": C1["n_tail_gs"],
    "n_profiles_all": C1["n_profiles_all"],
    "n_profiles_of_tail_g": C1["n_profiles_of_tail_g"],
    "aligned": C1["aligned"],
    "note": "长尾不是均匀撒在 49 格：17 个 g 格切成 "
            "[0.8,1.1] 13 格与 [1.925,2.0] 4 格两条带，"
            "占全谱 11 种 per_g_distinct profile 中的 10 种；"
            "含长尾 g 格数 17 == 长尾 g 格数 17 ⇒ 与互异谱严格同带对齐"},
  "d_final": {"frag_no_op": "78/78 片段扰动 D_steps 不变（lineage_seed 惰性）",
    "real_probe": {k: E1[k] for k in ("n_any_still", "n_all_still",
                                      "n_all_vanish", "n", "verdict")},
    "per_g_pattern": pat, "per_g": per_g, "verdict": "耦合",
    "note": "真 rng 扰动下 61/78 至少一次仍吊命、0/78 全三次都在、17/78 全消失；"
            "逐格模式 (长尾数,仍吊命,全消失)：15 格为 (5,4,1)、1 格 (2,1,1)、"
            "1 格 (1,0,1) ⇒ 每个长尾 g 格恰 1 个个体彻底失吊命，"
            "g 带给出倾向、具体 seed 定个体命运；"
            "片段字面判据会因 no-op 误读成『参数结构』，已由真探针更正"},
  "ceiling_context": {"X": 0.605, "world": "[0.40, 0.605)",
    "note": "本件是机制件，不改 v4.29 边界；未跑流代、未扩表盘"},
  "chain_final": {"errors": expect, "chain_ok": False,
    "errors_from_6_to_8": True, "new_rows_green": True,
    "note": "8 处错误全有诊断/补刻或重刻；收口行自身全绿"},
  "finding": [
    f"(b) 精确化：长尾集中在 {C1['n_tail_gs']} 个 g 格、"
    f"{len(C1['bands'])} 条连续带 {C1['bands']}，占 "
    f"{C1['n_profiles_all']} 种 per_g_distinct profile 中的 "
    f"{C1['n_profiles_of_tail_g']} 种；含长尾 g 格数="
    f"{C1['n_g_with_tail']} 与长尾 g 集严格对齐={C1['aligned']} ⇒ "
    "长尾与互异谱同带，不是均匀撒在 49 格",
    f"(d) 精确化：片段 perturb 78/78 不变是 lineage_seed 惰性的 no-op；"
    f"真 rng 扰动(arena_seed=s+p) 至少一次仍吊命={E1['n_any_still']}、"
    f"全在={E1['n_all_still']}、全消失={E1['n_all_vanish']} / {E1['n']} ⇒ "
    "『耦合』；逐格模式 "
    f"{pat} ⇒ 每个长尾 g 格恰 1 个个体彻底失吊命，"
    "g 带给出倾向、具体 seed 定个体命运",
    "本轮不改 v4.29 边界 X=0.605 / 可居世界 [0.40, 0.605)；"
    "未跑流代、未扩表盘",
    f"链终核：errors={expect}、chain_ok=False；由 6 处增至 8 处，"
    "两处新增均为 R1 序列化口径事故、有诊断与规范化重刻；收口行自身全绿",
    "append-only：不回改变形行/细核行/收口行/主跑打印；"
    "'finding 禁预填' 纪律成立；边界：不联网、不装包、不申请权限、"
    "不碰设备、不自称 AGI；片段 hang_v430 函数体一字未动；"
    "不调用 self_catalyze、gen4 不生成",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})

s5 = led.append({"task": "变形补充(TypeError 疏漏补登记)",
  "by": "本机执行者(v4.30 链核)",
  "change": "登记收口脚本 s4 的 tuple 键 TypeError 与续写处置；"
            "只追加登记行，不回改旧行、不重跑主流程",
  "shell_issue": {
    "err": "TypeError: keys must be str, int, float, bool or None, not tuple",
    "where": "hang_v430_chainfix.py 第 174 行 s4 = led.append(...)；"
             "d_final.per_g_pattern = dict(Counter((n_tails,n_still,n_vanish)))"
             " 的 tuple 键不可 JSON 序列化",
    "timing": "发生在 s1 诊断行 / s2 规范化重刻行 / s3 壳疏漏登记行 已入册之后、"
              "s4 终核精确化行之前；编译期无错，append 时当场拒写",
    "effect": "s4 未写入；主账本停在 16473 行，链错仍恰 8 处；"
              "traceback 由 tee -a 完整留在 hang_v430_chainfix.log",
    "classification": "与本轮 R1 违例同族的键口径疏漏，但被 "
                      "Ledger.append 当场拒写、未落进链 ⇒ 不新增链错；"
                      "不同于 16469/16470 的『写入后读回才 mismatch』",
    "fix": "续写脚本把 (5,4,1) 等模式键字符串化为 '5|4|1' 后补写 s4；"
           "不重跑片段、不重跑收口脚本、不回改已入册 3 行"},
  "R2": {"log": "hang_v430_chainfix.log / hang_v430_finalize.log (tee -a)",
         "traceback_kept": True,
         "note": "R2 生效：TypeError traceback 完整留档，"
                 "不出现 v4.11/v4.13-16/v4.18 那样 > 覆盖丢失"},
  "finding": [
    "收口脚本第 4 行 s4 在 append 时触发 TypeError（tuple 键不可 JSON 序列化），"
    "发生在 3 行收口已入册之后；编译期无错、append 当场拒写 ⇒ 未落进链、不新增链错",
    "与本轮 R1 违例同族的键口径疏漏：16469/16470 是写入后读回才 mismatch，"
    "本次是写时即被拒；分类口径已钉准，不混为一谈",
    "处置：续写脚本把逐格模式键字符串化后补写终核精确化行，"
    "不重跑片段、不重跑收口脚本、不回改已入册 3 行",
    "R2 生效：TypeError traceback 由 tee -a 完整留档；链上 8 处错误如实交付、"
    "不掩盖、不回滚",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})

v = verify("ledger.jsonl")
print("\n[入册] 终核精确化", s4, "TypeError 疏漏补登记", s5)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("错误恰为八处:", v["errors"] == expect)
L2 = [json.loads(l) for l in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
      if l.strip()]
newrows = L2[len(L):]
print("续写新增", len(newrows), "行；自身全绿=",
      all(r["sha"] == sha(r["body"]) and r["body"].get("prev_sha") ==
          (L2[len(L)+i-1]["sha"] if i > 0 else L[-1]["sha"])
          for i, r in enumerate(newrows)))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
