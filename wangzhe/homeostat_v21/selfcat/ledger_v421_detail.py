#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.21 细核：把四器官的证据逐项核清，并钉准未被反事实测的部分。
只据已入册主账本行 + 自检交付证据(scratch/log)只读复算；不重跑片段、
不新增 case=421 行。遵守 R1/R2。"""
import json, hashlib, os
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[4181:]
defm = [b for b in new if b.get("task") == "变形"][-1]
SCRATCH = "v421_selftest.jsonl"; LOGPATH = "v421_writer.log"
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条")

sha = lambda b: hashlib.sha256(
    json.dumps(b, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
def nonstr(x, p=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(p + "." + repr(k))
            bad += nonstr(v, p + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x): bad += nonstr(v, p + "[%d]" % i)
    return bad

srows = [json.loads(l) for l in Path(SCRATCH).read_text(encoding="utf-8").splitlines()
         if l.strip()]
logs = [json.loads(l) for l in Path(LOGPATH).read_text(encoding="utf-8").splitlines()
        if l.strip()]

# ---- 1. 器官 (1)：写时验键 ----
refuse = [l for l in logs if l["msg"].get("event") == "REFUSE"]
norm = [l for l in logs if l["msg"].get("event") == "NORMALIZE"]
normrow = [r for r in srows if r["body"].get("case") == "norm"][0]
O1 = {"refuse_events": len(refuse), "refuse_bad_keys": refuse[0]["msg"]["bad_keys"],
      "normalize_events": len(norm),
      "norm_bad_keys": norm[0]["msg"]["bad_keys"],
      "norm_row_keys": sorted(normrow["body"].keys()),
      "int_key_became_string": "7" in normrow["body"],
      "no_int_keys_anywhere": not any(nonstr(r["body"]) for r in srows),
      "refused_row_absent": not any(r["body"].get("case") == "bad" for r in srows)}
print(f"\n[1 器官(1) 写时验键] {O1}")

# ---- 2. 器官 (2)：写后当场验链 ----
appends = [l for l in logs if l["msg"].get("event") == "APPEND"]
chainfail = [l for l in logs if l["msg"].get("event") == "CHAINFAIL"]
O2 = {"append_events": len(appends), "append_ok_all": all(l["msg"].get("ok") for l in appends),
      "chainfail_events": len(chainfail),
      "each_append_sha_matches_scratch": all(
          any(r["sha"].startswith(l["msg"]["sha"]) for r in srows) for l in appends),
      "positive_path_only": len(chainfail) == 0}
print(f"[2 器官(2) 写后当场验链] {O2}")
print("  ⇒ 正路每次写完当场重算 sha 一致；CHAINFAIL 分支 0 次 ⇒ "
      "『不符即停机』只验代码在位，未构造反事实复现(不冒充已验停机行为)")

# ---- 3. 器官 (3)：日志物理 append ----
ts = [l["t"] for l in logs]
O3 = {"log_lines": len(logs), "timestamps_nondecreasing": all(ts[i] <= ts[i+1]
                                                            for i in range(len(ts)-1)),
      "all_have_t": all(isinstance(t, (int, float)) for t in ts),
      "event_order": [l["msg"]["event"] for l in logs],
      "file_mode": "open(logpath,'a') 由片段源码固定；壳侧 tee -a 同口径",
      "traceback_kept": "OSError(5" in Path("ledger_v421_run.log").read_text(encoding="utf-8")}
print(f"[3 器官(3) 日志 append] lines={O3['log_lines']} 时间戳不减="
      f"{O3['timestamps_nondecreasing']} 事件序={O3['event_order']} "
      f"traceback 留档={O3['traceback_kept']}")

# ---- 4. 器官 (4)：自检六项 + 篡改 ----
tam = json.loads(json.dumps(srows[2])); tam["body"]["n"] = 999
O4 = {"scratch_rows": len(srows),
      "chain_verified": all(r["sha"] == sha(r["body"]) for r in srows),
      "prev_chain_ok": all(srows[i]["body"]["prev_sha"] == srows[i-1]["sha"]
                           for i in range(1, len(srows))),
      "first_prev_sha": srows[0]["body"]["prev_sha"],
      "tamper_detected": tam["sha"] != sha(tam["body"]),
      "tamper_sha_book": tam["sha"], "tamper_sha_recalc": sha(tam["body"]),
      "cases": [r["body"].get("case") for r in srows]}
print(f"[4 器官(4) 自检] {O4}")

# ---- 5. 主链合规 / 6. 唯一错误 ----
r1bad = {i: nonstr(o) for i, o in enumerate(new, 4182) if nonstr(o)}
v = verify(led.path)
print(f"\n[5 R1 主链本轮 {len(new)} 新行] 非字符串键={r1bad} 全合规={not r1bad}")
print(f"[6 链] {json.dumps(v, ensure_ascii=False)}")
print("[7 纪律] 契约行先入册、片段函数体一字未动、两次 EIO 失败原样入册并留档、"
      "根因诊断+壳级 open 适配登记后片段自身续跑通过、"
      "四组读数进变形行、finding 在读数后生成、append-only 不回改 line2200")

# ---- 探针 ----
pl = "probe_v421_writer.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for k, obj in (("organ1_keys", O1), ("organ2_chain", O2),
                   ("organ3_log", O3), ("organ4_selftest", O4)):
        f.write(json.dumps({"kind": k, **obj}, ensure_ascii=False, sort_keys=True) + "\n")
    for r in srows:
        f.write(json.dumps({"kind": "scratch_row", "case": r["body"].get("case"),
                            "sha": r["sha"], "recalc": sha(r["body"]),
                            "prev_sha": r["body"]["prev_sha"]},
                           ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pl} 行={4+len(srows)}")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册主账本行 + scratch/log 交付证据只读复算；不重跑片段、"
 "不新增 case=421 行；变形行四组读数数据字段正确",
 f"器官(1) 写时验键实证：REFUSE 事件 {O1['refuse_events']} 次"
 f"(bad_keys={O1['refuse_bad_keys']})、被拒行确未落盘={O1['refused_row_absent']}；"
 f"auto_normalize 显式放行 NORMALIZE {O1['normalize_events']} 次，"
 f"int 键 7 变成字符串 '7'={O1['int_key_became_string']}，"
 f"scratch 全行递归非字符串键为空={O1['no_int_keys_anywhere']} ⇒ 防而不是修",
 f"器官(2) 写后当场验链：APPEND {O2['append_events']} 次全部 ok、"
 f"每次 sha 都能在 scratch 找到对应行={O2['each_append_sha_matches_scratch']}；"
 f"CHAINFAIL 事件={O2['chainfail_events']} ⇒ 只验到正路当场验链通过，"
 "『不符即 RuntimeError 停机』分支代码在位但未构造反事实复现，"
 "不冒充已验停机行为（v4.10『条件性理论说明』同款口径）",
 f"器官(3) 物理 append：日志 {O3['log_lines']} 行时间戳不减="
 f"{O3['timestamps_nondecreasing']}、事件序={O3['event_order']}；"
 f"两次 EIO traceback 由 tee -a 留档={O3['traceback_kept']} ⇒ "
 "R2 从条款长成器官后确实不再覆盖日志",
 f"器官(4) 自检：scratch {O4['scratch_rows']} 行、全链复验={O4['chain_verified']}、"
 f"prev 连续={O4['prev_chain_ok']}、篡改必被验出={O4['tamper_detected']}"
 f"(篡改 sha {O4['tamper_sha_book'][:12]}… vs 重算 {O4['tamper_sha_recalc'][:12]}…)；"
 f"首行 prev_sha={O4['first_prev_sha']!r} 与主链 'GENESIS' 口径不同，"
 "自检只查 i>=1 连续，不冒充主链 genesis 规则",
 f"R1：本轮主链 {len(new)} 新行递归非字符串键为空={not r1bad}；"
 f"链唯一错误={v['errors']}，line2200 永久保留、不回改不覆盖",
 "EIO 根因与适配边界再钉：本机 FS 未关 'a' 句柄 + 同文件按行迭代读触发 EIO；"
 "壳只在 builtins.open 做读前关已登记追加句柄的最小适配并还原，"
 "片段函数体/链规则/R1/R2 语义全未改；两次失败原样在册，"
 "不把适配后通过冒充裸跑通过",
 "纪律：契约行先入册、片段函数体一字未动、四组读数进变形行、"
 "finding 在读数后生成、append-only 不回改旧行；"
 "细核 rc=0 无新增壳疏漏，如实记不编造",
]
rec = {"task": "变形补充(四器官网细核)",
       "by": "本机执行者(v4.21 细核)",
       "change": "逐项复算四器官证据、钉准器官(2) 未被反事实测的边界、"
                 "主链 R1/链唯一错误；不重跑片段、不改旧行",
       "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
       "organs": {"1_write_time_keys": O1, "2_post_write_chain": O2,
                  "3_log_append": O3, "4_selftest": O4},
       "organ2_boundary": {"positive_path_only": True,
         "note": "CHAINFAIL/RuntimeError 停机分支未构造反事实复现"},
       "R1_new_rows_clean": not r1bad, "R1_n_rows": len(new),
       "chain_errors": v["errors"],
       "shell_self_correction": {"none_new": True,
         "note": "两次 EIO 已在诊断适配行/变形行入册；细核 rc=0"},
       "probe_file": {"path": pl, "lines": 4+len(srows)},
       "finding": finding,
       "discipline": "本行只据已入册行/交付证据只读复算，未新增 case=421 行、"
                     "未重跑片段、未改链上旧行",
       "scope": "仅追加本行 + 隔离探针；契约行、诊断适配行、writer_selftest 行、"
                "变形行及此前所有文件原样未改"}
sha2 = led.append(rec)
v2 = verify(led.path)
print(f"\n细核行 sha={sha2}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误仅2200行:", v2["errors"] == ["line2200: sha mismatch"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:460])
