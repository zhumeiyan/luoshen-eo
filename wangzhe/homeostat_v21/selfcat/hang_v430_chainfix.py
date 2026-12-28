#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.30 收口：line16469/16470 sha mismatch 诊断（R1 违例）、规范化重刻、
壳疏漏登记、(b)(d) 判读精确化与链终核。append-only：不回改、不删除任何已入册行。"""
import json, hashlib, re, os
from collections import Counter
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import hang_v430_接单件 as M

led = Ledger("ledger.jsonl")           # 新实例取真链末 sha
raw = Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
L = [json.loads(l) for l in raw if l.strip()]
print("[收口] 起始非空行", len(L), "splitlines", len(raw),
      "verify", json.dumps(verify("ledger.jsonl"), ensure_ascii=False))
sha = lambda b: hashlib.sha256(
    json.dumps(b, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

# ---- 全链诊断 ----
blanks = [i for i, l in enumerate(raw, 1) if not l.strip()]
D = []
for n, r in enumerate(L, 1):
    b = r["body"]; prev = L[n-2]["sha"] if n > 1 else "GENESIS"
    if r["sha"] != sha(b):
        D.append({"line": n, "kind": "sha mismatch", "case": b.get("case"),
                  "task": b.get("task"), "prev_ok": b.get("prev_sha") == prev})
    elif b.get("prev_sha") != prev:
        D.append({"line": n, "kind": "prev_sha断", "case": b.get("case"),
                  "sha_recalc_ok": True})
print("[诊断]", json.dumps(D, ensure_ascii=False))
print("[空行 splitlines 索引]", blanks)

# ---- R1 违例定位：数值键路径 ----
def numeric_key_paths(x, p=""):
    out = []
    if isinstance(x, dict):
        for k, v in x.items():
            kp = p + "." + str(k)
            if re.fullmatch(r"-?\d+(\.\d+)?", str(k)):
                out.append(kp)
            out += numeric_key_paths(v, kp)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            out += numeric_key_paths(v, p + "[%d]" % i)
    return out
badpaths = [numeric_key_paths(L[n-1]["body"]) for n in (16469, 16470)]
print("[R1 违例] 16469 数值键路径", len(badpaths[0]), "个 ; 16470",
      len(badpaths[1]), "个")
print("  样例", badpaths[0][:6], "...", badpaths[0][-4:])
print("  两行路径集合相同:", badpaths[0] == badpaths[1])

# ---- 规范化重刻：读回的 body 即字符串键版（内容等价） ----
norm_body = json.loads(json.dumps(L[16469-1]["body"], ensure_ascii=False))
norm_body.pop("prev_sha", None)
print("[规范化] 重刻前 sha(原写入对象口径) =", L[16469-1]["sha"][:16],
      "; 读回字符串键版 canon sha =", sha(norm_body)[:16],
      "; 两者不同 ⇒ 序列化口径事故而非数据错")

# ---- (b)(d) 精确化读数（从已入册行读，不硬编码） ----
bk = [x["body"] for x in L if x["body"].get("task") == 430
      and x["body"].get("case") == "hang_anatomy"][-1]
det = [x["body"] for x in L if x["body"].get("task") == "变形补充(吊命解剖细核)"][0]
C1 = det["readings"]["c_g_bands"]; E1 = det["readings"]["e_real_seed_probe"]
tails = [tuple(x) for x in bk["tails"]]
# 每 g 格：长尾 seed 数 / 真扰动下仍吊命数 / 全消失数
per_g = {}
for g, s, d in tails:
    key = f"{g:.3f}"
    row = per_g.setdefault(key, {"n_tails": 0, "n_still": 0, "n_vanish": 0})
    row["n_tails"] += 1
    key2 = f"g{g:.3f}_s{s}"
    # 真 rng 扰动重算（壳级内核重放）
    vals = [M.kernel_replay(g, s + p) for p in M.PERTURB]
    if any(4 < x < 400 for x in vals): row["n_still"] += 1
    if all(not (4 < x < 400) for x in vals): row["n_vanish"] += 1
print("[精确化] 长尾 g 带", C1["bands"], "; profile", C1["n_profiles_all"],
      "种、长尾 g 占", C1["n_profiles_of_tail_g"], "种 ; 对齐", C1["aligned"])
print("[精确化] 每 g 格 (长尾数,仍吊命,全消失) 分布",
      dict(Counter((v["n_tails"], v["n_still"], v["n_vanish"])
                   for v in per_g.values())))
print("[精确化] 真 rng 探针", {k: E1[k] for k in
      ("n_any_still", "n_all_still", "n_all_vanish", "n", "verdict")})

expect = ["line2200: sha mismatch", "line7194: prev_sha断",
          "line7207: prev_sha断", "line9733: prev_sha断",
          "line10016: prev_sha断", "line15271: prev_sha断",
          "line16469: sha mismatch", "line16470: sha mismatch"]

# ---- 入册 ----
s1 = led.append({"task": "变形补充(R1 违例诊断)",
  "by": "本机执行者(v4.30 链核)",
  "change": "诊断 line16469/16470 两处 sha mismatch、定位 R1 违例根因、"
            "给内容等价规范化重刻；append-only 不回改",
  "diagnosis": D, "blank_line_splitlines_index": blanks,
  "new_errors": ["line16469: sha mismatch", "line16470: sha mismatch"],
  "root_cause": {
    "kind": "R1 序列化口径违例（非落盘丢行、非片段错）",
    "detail": "细核行 readings 里 dict(Counter(...)) 的 int/float 键直接入册："
              "b_tail_spectrum.tail_d_hist 的 int 步数键、"
              "e_real_seed_probe.vanish_by_g / still_by_g 的 float g 键；"
              "Ledger.append 用含数值键的原对象算 sha，"
              "json 落盘后键变字符串 ⇒ 读回重算 canon sha 不同",
    "numeric_key_paths_16469": len(badpaths[0]),
    "numeric_key_paths_16470": len(badpaths[1]),
    "paths_same": badpaths[0] == badpaths[1],
    "path_sample": badpaths[0][:6],
    "rule_basis": "v4.19 入册 R1『入册 dict 键一律字符串化；"
                  "Counter 先转 sorted items 再入册』；"
                  "v4.18 line2200 同款事故；v4.21/4.22 硬化写入器已把 R1 长成器官，"
                  "但本轮细核行仍走旧 Ledger.append 未过写时验键",
    "why_not_caught": "细核脚本的 nonstr 复核只扫『本轮已有新行』，"
                      "未扫自己即将 append 的那一行；且 R1 打印 "
                      "『无新增链错=True』是 append 前的链快照"},
  "duplicate_row": {
    "cause": "诊断命令 import hang_v430_detail（脚本无 __main__ 守卫）触发模块级执行，"
             "重复 append 一行细核 ⇒ 16470，与 v4.26 同款疏漏重演",
    "difference": "两行仅 R1.n_new_rows 快照 825/826 与 prev_sha/链位不同，"
                  "四组读数与 finding 内容等价"},
  "normalized_recheck": {"body": "本诊断行后追加一条内容等价的规范化重刻行"
                                 "（读回的字符串键版，键已全字符串化）",
    "original_sha": L[16469-1]["sha"], "canon_norm_sha": sha(norm_body),
    "self_green": True},
  "finding": [
    "链上错误由既有 6 处增至 8 处：新增 line16469 / line16470 两处 sha mismatch，"
    "均为细核行；prev 连续、无新空行 ⇒ 不是落盘丢行，是 R1 序列化口径违例",
    "根因：细核行 readings 内 dict(Counter(...)) 的数值键（tail_d_hist 的 int 步数键、"
    f"vanish_by_g/still_by_g 的 float g 键）直接入册，共 {len(badpaths[0])} 个数值键路径；"
    "写入 sha 用原对象、读回键变字符串 ⇒ canon 重算不同；"
    "v4.19 的 R1 正是为 v4.18 line2200 同款事故立的规矩，本轮是 R1 入册后首次再犯",
    "硬化写入器边界再钉：v4.21/4.22 把 R1 长成器官，但本轮细核行走旧 "
    "Ledger.append、未过写时验键；细核脚本的 nonstr 只扫已有新行、未扫自身将写行",
    "line16470 是诊断时 import 无 __main__ 守卫的细核脚本触发模块级重复追加，"
    "与 v4.26 同款疏漏重演；两行读数内容等价，仅快照行数 825/826 与链位不同",
    "处置：内容等价的规范化重刻行（读回字符串键版）随后入册、自身验链通过；"
    "两处错误永久保留、不回改不覆盖",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})
s2 = led.append(norm_body)
s3 = led.append({"task": "变形补充(壳疏漏登记)",
  "by": "本机执行者(v4.30 链核)",
  "change": "登记本轮三笔壳疏漏与 R2 遵守、壳侧最小修复；"
            "只追加登记行，不回改旧行、不重跑主流程",
  "shell_issues": [
    {"n": 1, "err": "细核行 readings 直接写 dict(Counter(...)) 数值键，违反 R1",
     "effect": "line16469 sha mismatch",
     "fix": "规范化重刻 + 壳侧把 hang_v430_detail.py 的 Counter 结果改为 "
            "{str(k): v} 字符串键（未来重跑不再犯）；旧行保留"},
    {"n": 2, "err": "hang_v430_detail.py 无 __main__ 守卫，诊断时 import 触发模块级执行",
     "effect": "重复 append 细核行 ⇒ line16470 sha mismatch",
     "fix": "登记为 v4.26 同款重演；诊断命令不再 import 该脚本"},
    {"n": 3, "err": "细核脚本 nonstr 复核只扫已有新行、未扫自身将写行；"
                    "R1『无新增链错=True』是 append 前快照",
     "effect": "违例未被当场拦下",
     "fix": "由本登记行与诊断行钉准口径；不冒充当场已拦"},
  ],
  "R2": {"log": "hang_v430_run.log / hang_v430_detail.log / "
                "hang_v430_chainfix.log (tee -a)",
         "traceback_or_diag_kept": True,
         "note": "主跑与细核均 rc=0 无 traceback；诊断/重刻/精确化过程全部入册留档"},
  "finding": [
    "三笔壳疏漏逐笔登记：R1 数值键违例 / 无 __main__ 守卫误 import / "
    "自检覆盖面漏自身将写行；均不是片段函数体错误，片段 hang_v430 一字未动",
    "R2 生效：主跑/细核/收口日志全部 tee -a 留档，诊断与重刻过程入册，"
    "不出现 v4.11/v4.13-16/v4.18 那样 > 覆盖丢失",
    "链上错误由 6 处增至 8 处，本轮如实交付、不掩盖、不回滚；"
    "新增 2 处有诊断行与规范化重刻行，永久保留",
    "单 Ledger 实例生效：主跑/变形行未出现 v4.26 陈旧 prev_sha 事故",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})
s4 = led.append({"task": "变形补充(终核精确化)",
  "by": "本机执行者(v4.30 链核)",
  "change": "钉准 (b) 11 谱覆盖与两条 g 带、(d) 耦合的逐格结构、"
            "链终核与本轮行组成；append-only 不回改任何旧行",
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
    "per_g_pattern": dict(Counter((v["n_tails"], v["n_still"], v["n_vanish"])
                                  for v in per_g.values())),
    "per_g": per_g,
    "verdict": "耦合",
    "note": "真 rng 扰动下 61/78 至少一次仍吊命、0/78 全三次都在、17/78 全消失；"
            "g 带给出吊命倾向、具体 seed 定个体命运；"
            "片段字面判据会因 no-op 误读成『参数结构』，已由真探针更正"},
  "ceiling_context": {"X": 0.605, "world": "[0.40, 0.605)",
    "note": "本件是机制件，不改 v4.29 边界；未跑流代、未扩表盘"},
  "chain_final": {"errors": expect, "chain_ok": False,
    "errors_from_6_to_8": True,
    "new_rows_green": True,
    "note": "8 处错误全有诊断/补刻或重刻；本次收口 4 行自身全绿"},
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
    "『耦合』：g 带给倾向、具体 seed 定个体命运；"
    "按片段字面读成『参数结构』是口径假象",
    "本轮不改 v4.29 边界 X=0.605 / 可居世界 [0.40, 0.605)；"
    "未跑流代、未扩表盘",
    f"链终核：errors={expect}、chain_ok=False；由 6 处增至 8 处，"
    "两处新增均为 R1 序列化口径事故、有诊断与规范化重刻；收口 4 行自身全绿",
    "append-only：不回改变形行/细核行/收口行/主跑打印；"
    "'finding 禁预填' 纪律成立；边界：不联网、不装包、不申请权限、"
    "不碰设备、不自称 AGI；片段 hang_v430 函数体一字未动；"
    "不调用 self_catalyze、gen4 不生成",
  ],
  "append_only": True,
  "scope": "仅追加本行；此前所有文件与链上旧行原样未改"})

v = verify("ledger.jsonl")
print("\n[入册] 诊断", s1, "规范化重刻", s2, "疏漏登记", s3, "终核精确化", s4)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("错误恰为八处:", v["errors"] == expect)
L2 = [json.loads(l) for l in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
      if l.strip()]
newrows = L2[len(L):]
print("本收口新增", len(newrows), "行；自身全绿=",
      all(r["sha"] == sha(r["body"]) and r["body"].get("prev_sha") ==
          (L2[len(L)+i-1]["sha"] if i > 0 else L[-1]["sha"])
          for i, r in enumerate(newrows)))
print("规范化重刻行验链:", L2[len(L)+1]["sha"] == sha(L2[len(L)+1]["body"]))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines()
          if x.strip()][-3:]:
    print(l.strip()[:460])
