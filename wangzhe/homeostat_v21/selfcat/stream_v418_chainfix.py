#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.18 断链诊断：细核行因 int 键触发 sha mismatch，append-only 不回改。
本脚本如实入册诊断行 + 规范化重刻行（内容等价、键全字符串化），
并验证此后新增行自身验链通过；链上第 2200 行错误永久保留。"""
import json, hashlib, copy
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
lines = [l for l in Path(led.path).read_text(encoding="utf-8").splitlines() if l.strip()]
o = json.loads(lines[-1]); b = o["body"]
print("[诊断] 主账本=%d 行 ; verify=%s" % (len(lines), json.dumps(verify(led.path), ensure_ascii=False)))

# 复现两种序列化
w = copy.deepcopy(b)
w["ceiling"]["D_steps"] = {int(k): v for k, v in w["ceiling"]["D_steps"].items()}
sw = json.dumps(w, ensure_ascii=False, sort_keys=True)
sr = json.dumps(b, ensure_ascii=False, sort_keys=True)
sha_write = hashlib.sha256(sw.encode()).hexdigest()
sha_read = hashlib.sha256(sr.encode()).hexdigest()
print("[根因] 写入时 body 含 int 键 ceiling.D_steps=%s；"
      "json.dumps(sort_keys=True) 按数值序 → 文件 sha=%s" %
      (list(w["ceiling"]["D_steps"].keys()), o["sha"]))
print("      json.loads 后键变字符串，verify 重算 sort_keys=True 按字典序=%s → %s" %
      (sorted(b["ceiling"]["D_steps"].keys()), sha_read))
print("      写入 sha 复现=%s ; 规范 sha 复现=%s ; 两字符串相等=%s" %
      (sha_write == o["sha"], sha_read == "d5ab848f5513abe3f9fae874da2ad872de3e654fb39bfa496fdac49002423b8d",
       sw == sr))

diag = {"task": "变形补充(断链诊断)",
        "by": "本机执行者(v4.18 链核)",
        "change": "核实细核行 sha mismatch 根因；append-only 不回改第 2200 行；"
                  "另刻规范化重刻行(内容等价、键全字符串化)",
        "finding": [
          "链上唯一错误 line2200: sha mismatch，chain_ok=False；"
          "主跑契约行/两臂/变形行 2199 行链完好，细核行内容完整未损",
          "根因不是片段错、不是内核错、不是数据错：细核 rec 的 "
          "ceiling.D_steps=dict(Counter(...)) 带 **int 键** [6,8,10,12,14,26]；"
          "Ledger.append 对原 dict 做 json.dumps(sort_keys=True) 时按数值序，"
          "算出 sha=%s 并写入文件；写文件后 json.loads 把键全变字符串，"
          "verify 重算 sort_keys=True 按字典序 ['10','12','14','26','6','8']，"
          "得 %s ⇒ 同一 body 两种序列化字符串不同、sha 不符" %
          (o["sha"], sha_read),
          "复现证据：把读回 body 的 D_steps 键还原 int 后 "
          "json.dumps(sort_keys=True) 的 sha=%s 与文件 sha 全等=%s；"
          "两种序列化字符串相等=%s" %
          (sha_write, sha_write == o["sha"], sw == sr),
          "纪律：append-only 不删改、不回填、不重算覆盖第 2200 行；"
          "本诊断行与规范化重刻行只追加。此后行以文件内 sha 为 prev_sha 续链，"
          "verify 仍会且只会报 line2200 一条，如实交付不掩盖",
          "这是链上第一次由 int 键触发的账本序列化口径事故；"
          "后续入册行禁止任何非字符串键(Counter 先转 str 键)",
        ],
        "root_cause": "int 键在 json.loads 后变字符串，"
                      "sort_keys 数值序 vs 字典序导致 sha 不符",
        "bad_line": len(lines), "bad_sha_written": o["sha"],
        "canonical_sha": sha_read,
        "serialize_int_keys": sw, "serialize_str_keys": sr,
        "write_reproduced": sha_write == o["sha"],
        "strings_equal": sw == sr,
        "append_only": True, "no_backfill": True,
        "discipline": "链上错误永久保留；只追加诊断与规范化重刻",
        "scope": "本行 + 规范化重刻行；此前所有文件与链上旧行原样未改"}
s1 = led.append(diag)
print("\n[诊断行] sha=%s" % s1)

# 规范化重刻：内容等价，键全字符串化，去掉 prev_sha 由 append 重加
rec = copy.deepcopy(b)
rec.pop("prev_sha", None)
rec["ceiling"]["D_steps"] = {str(k): v for k, v in rec["ceiling"]["D_steps"].items()}
rec["task"] = "变形补充(细核规范化重刻)"
rec["by"] = "本机执行者(v4.18 链核)"
rec["change"] = ("细核行内容等价重刻：唯一差别是 ceiling.D_steps 键由 int 改字符串"
                 "（JSON 读回后的规范形态）；解决 sort_keys 数值序/字典序歧义")
rec["finding"] = [x for x in rec["finding"]] + [
  "本行是第 2200 行细核行的规范化重刻：内容等价、"
  "D_steps 键字符串化；append 用同一 Ledger，验链应通过",
  "原第 2200 行不删不改、错误保留在链上；两行并存是 append-only 的诚实形态",
]
def all_str_keys(x, path=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(path + "/" + str(k))
            bad += all_str_keys(v, path + "/" + str(k))
    elif isinstance(x, list):
        for j, v in enumerate(x): bad += all_str_keys(v, path + "[%d]" % j)
    return bad
bad = all_str_keys(rec)
assert not bad, bad
s2 = led.append(rec)
v = verify(led.path)
last = json.loads([l for l in Path(led.path).read_text(encoding="utf-8").splitlines() if l.strip()][-1])
re_calc = json.dumps(last["body"], ensure_ascii=False, sort_keys=True)
print("[规范化重刻] sha=%s ; 非字符串键=%s ; 该行 sha 自验=%s" %
      (s2, bad, hashlib.sha256(re_calc.encode()).hexdigest() == last["sha"]))
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("错误是否仅第 2200 行:", v["errors"] == ["line2200: sha mismatch"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:460])
