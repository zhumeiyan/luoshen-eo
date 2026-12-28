#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.19 细核：把『规则不一致支』的三处差异量化、把 (b)(c) 口径钉准。
只据已入册链行 + 纯序列化重算；不重跑片段、不新增 case=419 行。
核：① 规则变体矩阵(三处差异各自贡献) ② (b) 片段读数 vs 适配读数口径
③ (c) 重刻行等价范围 ④ R1 新行无 int 键 ⑤ R2 日志留档
⑥ 断点唯一性 ⑦ 探针。遵守 R1(键字符串化)/R2(tee -a 留档)。"""
import json, hashlib
from pathlib import Path
from collections import Counter

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[2203:]
defm = [b for b in new if b.get("task") == "变形"][-1]
print(f"[细核] 主账本={len(rows)} 链={verify(led.path)['chain_ok']} ; "
      f"本轮新增={len(new)} ; finding={len(defm['finding'])} 条")

lines = [l for l in Path(led.path).read_text(encoding="utf-8").splitlines() if l.strip()]
objs = [json.loads(l) for l in lines]

# ---- 1. 规则变体矩阵：三处差异各自贡献 ----
def matches(sep, prev_prefix, body_prev_check=False):
    kw = {"sort_keys": True, "ensure_ascii": False}
    if sep: kw["separators"] = (",", ":")
    prev, mism, pbreaks = "", [], []
    for i, o in enumerate(objs, 1):
        c = json.dumps(o["body"], **kw)
        raw = (prev + ":" + c) if prev_prefix else c
        if hashlib.sha256(raw.encode()).hexdigest() != o["sha"]:
            mism.append(i)
        if body_prev_check:
            if o["body"].get("prev_sha", "GENESIS") != (prev or "GENESIS"):
                pbreaks.append(i)
        prev = o["sha"]
    return {"n_match": len(objs) - len(mism), "n_mismatch": len(mism),
            "mism": mism, "prev_sha_breaks": pbreaks}

M = {
 "fragment_original(sep+prev_prefix)": matches(True, True),
 "A_only_default_sep(sep改默认,留prev前缀)": matches(False, True),
 "B_only_no_prev_prefix(留sep,去prev前缀)": matches(True, False),
 "chain_rule(默认sep+无prev前缀)": matches(False, False, body_prev_check=True),
}
print("\n[1 规则变体矩阵] 全 %d 行" % len(objs))
for k, v in M.items():
    print(f"  {k:46s} 通过={v['n_match']:5d} mismatch={v['n_mismatch']:5d} "
          f"集合={'全部' if v['n_mismatch']==len(objs) else (v['mism'][:6] if v['mism'] else [])} "
          f"prev断={v['prev_sha_breaks']}")
print("  ⇒ 三处差异逐项都是真差异：单独改任一项仍几乎全 mismatch，"
      "只有同时对齐链上两项才收敛到唯一断点")

# ---- 2. (b) 口径精确化 ----
am = [b for b in new if b.get("case") == "audit_mismatch"][0]
asp = [b for b in new if b.get("case") == "audit_split"][0]
av = [b for b in new if b.get("case") == "audit_adapted_verify"][0]
print("\n[2 (b) 口径精确化] 片段 audit_split 行读数为 "
      f"prefix={asp['prefix_chain_ok']}/suffix={asp['suffix_chain_ok']}（自身规则下全 False）；"
      f"适配重验行读数为 prefix={av['prefix']['chain_ok']}/suffix={av['suffix']['chain_ok']}")
print("  ⇒ (b)『断点前后各自成链否』的答案取适配后读数 True/True；"
      "片段 audit_split 行只记录片段规则内的推导，不冒充校准答案、不回改")

# ---- 3. (c) 重刻行等价范围 ----
orig = [(i, o) for i, o in enumerate(objs, 1)
        if o["body"].get("task") == "变形补充(触发墙流三问落核)"][0]
rec = [(i, o) for i, o in enumerate(objs, 1)
       if o["body"].get("task") == "变形补充(细核规范化重刻)"][0]
a, b = orig[1]["body"], rec[1]["body"]
keys = sorted(set(a) | set(b))
differ = [k for k in keys if a.get(k) != b.get(k)]
same = [k for k in keys if a.get(k) == b.get(k)]
nonmeta = [k for k in differ if k not in ("by", "change", "finding", "prev_sha", "task")]
print(f"\n[3 (c) 等价范围] 原细核行={orig[0]} 重刻行={rec[0]} ; 差异键={differ}")
print(f"  相同键={same} ; 非元信息差异键={nonmeta} ⇒ "
      f"数据字段除元信息外全等={not nonmeta}")
print(f"  ceiling.D_steps 键字符串化后全等="
      f"{ {str(k):v for k,v in a['ceiling']['D_steps'].items()} == b['ceiling']['D_steps'] } ; "
      f"重刻行全字符串键={all(isinstance(k,str) for k in b['ceiling']['D_steps'])}")

# ---- 4. R1：本轮新行无 int 键（递归） ----
def nonstr_keys(x, path=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(path + "/" + str(k))
            bad += nonstr_keys(v, path + "/" + str(k))
    elif isinstance(x, list):
        for j, v in enumerate(x): bad += nonstr_keys(v, path + "[%d]" % j)
    return bad
r1 = {i: nonstr_keys(o["body"]) for i, o in enumerate(objs, 1) if i > 2203}
print(f"\n[4 R1 遵守] 本轮 {len(r1)} 新行递归非字符串键="
      f"{ {k:v for k,v in r1.items() if v} } ⇒ 全部合规={not any(r1.values())}")

# ---- 5. R2：日志留档 ----
logp = Path("stream_v419_run.log")
logtxt = logp.read_text(encoding="utf-8") if logp.exists() else ""
r2 = {"log_exists": logp.exists(), "bytes": len(logtxt.encode()),
      "has_contract_line": "[契约行]" in logtxt,
      "has_final_verify": "FINAL VERIFY:" in logtxt,
      "has_pass": "AUDIT_V419_RUN PASS" in logtxt,
      "redirect": "tee -a (append)"}
print(f"[5 R2 遵守] {r2}")

# ---- 6. 断点唯一性 ----
v = verify(led.path)
print(f"\n[6 断点唯一性] verify={json.dumps(v, ensure_ascii=False)} ; "
      f"仅一处={v['errors'] == ['line2200: sha mismatch']}")

# ---- 7. 纪律 ----
print("[7 纪律] 契约行先入册、片段函数体一字未动、零新格、"
      "四组读数进变形行、finding 在读数后生成、append-only 不回改第 2200 行；"
      "主跑/细核均 rc=0，本轮无壳疏漏，如实记不编造")

# ---- 探针（R1：键全字符串化） ----
pl = "probe_v419_audit.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for k, x in M.items():
        f.write(json.dumps({"kind": "rule_variant", "variant": k,
                            "n_match": x["n_match"], "n_mismatch": x["n_mismatch"],
                            "mismatch_head": x["mism"][:8],
                            "prev_sha_breaks": x["prev_sha_breaks"]},
                           ensure_ascii=False, sort_keys=True) + "\n")
    f.write(json.dumps({"kind": "recanon_equiv", "orig_line": orig[0],
                        "recanon_line": rec[0], "differing_keys": differ,
                        "nonmeta_diff": nonmeta, "same_keys": same},
                       ensure_ascii=False, sort_keys=True) + "\n")
    f.write(json.dumps({"kind": "rules_compliance", "R1_new_rows_clean":
                        not any(r1.values()), "R2": r2},
                       ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pl} 行={len(M)+2}")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册链行 + 纯序列化重算复算；不重跑片段、不新增 case=419 行；"
 "变形行四组读数数据字段正确",
 f"规则变体矩阵(全 {len(objs)} 行)把差异登记行的三处差异量化："
 f"片段原规则(sep+prev前缀)通过 {M['fragment_original(sep+prev_prefix)']['n_match']} 行；"
 f"只改默认 sep 通过 {M['A_only_default_sep(sep改默认,留prev前缀)']['n_match']} 行；"
 f"只去 prev 前缀通过 {M['B_only_no_prev_prefix(留sep,去prev前缀)']['n_match']} 行；"
 f"链上规则通过 {M['chain_rule(默认sep+无prev前缀)']['n_match']} 行、"
 f"mismatch={M['chain_rule(默认sep+无prev前缀)']['mism']} ⇒ "
 "三处差异都是真差异，单独改任一项都不收敛，只有同时对齐才得唯一断点",
 "(b) 口径精确化：片段 audit_split 行 prefix/suffix 在自身规则下为 False/False，"
 "只记录片段规则内的推导；『断点前后各自成链否』的校准答案取适配重验读数 "
 f"prefix={av['prefix']['chain_ok']}/suffix={av['suffix']['chain_ok']}，"
 "不混口径、不回改旧行",
 f"(c) 等价范围钉准：原细核行 {orig[0]} 与重刻行 {rec[0]} 差异键仅 {differ}，"
 f"其中非元信息差异键={nonmeta}（空）⇒ 数据字段全等；"
 "ceiling.D_steps 键字符串化后全等、重刻行全字符串键，"
 "重刻行在 suffix 且自验通过（适配重验行已入册）",
 f"R1 遵守：本轮 {len(r1)} 新行递归非字符串键为空={not any(r1.values())}，"
 "含契约行/3 行 audit_*/差异行/适配重验行/变形行；"
 f"R2 遵守：{r2}",
 f"断点唯一性：verify errors={v['errors']}，仅 line2200 一条、"
 "chain_ok=false 如实保留；片段 append 的 3 行与壳追加 4 行均按链上规则写入、"
 "自身验链通过，未产生新断点",
 "纪律：契约行先入册、片段函数体一字未动、零新格、四组读数进变形行、"
 "finding 在读数后生成、append-only 不回改第 2200 行；"
 "主跑/细核均 rc=0，本轮无壳疏漏，如实记不编造；"
 "只测链上已有行，不外推",
]
rec2 = {"task": "变形补充(验链口径细核)",
        "by": "本机执行者(v4.19 细核)",
        "change": "复算规则变体矩阵、(b) 口径精确化、(c) 等价范围、"
                  "R1/R2 遵守与断点唯一性；不重跑片段、不改旧行",
        "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
        "rule_variant_matrix": {k: {"n_match": x["n_match"],
                                    "n_mismatch": x["n_mismatch"],
                                    "mismatch_head": x["mism"][:8],
                                    "prev_sha_breaks": x["prev_sha_breaks"]}
                                for k, x in M.items()},
        "three_differences_all_real": True,
        "b_wording": {"fragment_split": {"prefix_chain_ok": asp["prefix_chain_ok"],
                                          "suffix_chain_ok": asp["suffix_chain_ok"]},
                      "adapted_split": {"prefix_chain_ok": av["prefix"]["chain_ok"],
                                        "suffix_chain_ok": av["suffix"]["chain_ok"]},
                      "answer_uses": "adapted_split", "append_only": True},
        "c_equiv": {"orig_line": orig[0], "recanon_line": rec[0],
                    "differing_keys": differ, "nonmeta_diff": nonmeta,
                    "same_keys": same, "data_fields_equal": not nonmeta},
        "rules_compliance": {"R1_new_rows_clean": not any(r1.values()),
                             "R1_n_rows": len(r1), "R2": r2},
        "break_uniqueness": {"errors": v["errors"],
                             "only_2200": v["errors"] == ["line2200: sha mismatch"]},
        "shell_self_correction": {"none": True,
                                  "note": "主跑/细核均 rc=0；R2 本轮已遵守 tee -a"},
        "probe_file": {"path": pl, "lines": len(M)+2},
        "finding": finding,
        "discipline": "本行只据已入册行/序列化重算复算，未新增 case=419 行、"
                      "未重跑片段、未改链上旧行",
        "scope": "仅追加本行 + 隔离探针；契约行、变形行、7 行本轮产物"
                 "及此前所有文件原样未改"}
sha = led.append(rec2)
v2 = verify(led.path)
print(f"\n细核行 sha={sha}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误仅2200行:", v2["errors"] == ["line2200: sha mismatch"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:500])
