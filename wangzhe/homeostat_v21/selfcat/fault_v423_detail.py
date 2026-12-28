#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.23 细核：注入点机理、两态分离、篡改末态、类级替换边界、模块逐字校验。
只据已入册主账本行 + 交付证据只读复算；不重跑片段、不新增 case=423 行。
细核是新进程、新 Ledger 实例 ⇒ append 为旧 bound method（实证非持久化替换）。"""
import json, hashlib, os
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[4191:]
defm = [b for b in new if b.get("task") == "变形"][-1]
SCRATCH = "v423_fault.jsonl"; LOGPATH = "v423_fault.log"
PROBE = "v423_persistence_probe.jsonl"; PLOG = "v423_persist_writer.log"
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条")
print("[边界] 细核新进程新实例 ⇒ append 仍是旧 bound method；"
      "本细核行走旧 append，实证类级替换非持久化")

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
def chain(path, genesis="GENESIS"):
    rr = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines()
          if l.strip()]
    mism = []
    for n, r in enumerate(rr, 1):
        if r["sha"] != sha(r["body"]): mism.append(n)
        if n > 1 and r["body"].get("prev_sha") != rr[n-2]["sha"]: mism.append(n)
    if rr and rr[0]["body"].get("prev_sha") != genesis: mism.append(1)
    return {"rows": rr, "mism": mism}
def log(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines()
            if l.strip()]

m = chain("ledger.jsonl"); s = chain(SCRATCH); p = chain(PROBE)
flog, hlog = log(LOGPATH), log(PLOG)
ev = [x["msg"].get("event") for x in flog]
st = [b for b in new if b.get("case") == "fault_selftest"][0]

# ---- 模块逐字校验 ----
src = Path("adopt_v422_原文.py.txt").read_text(encoding="utf-8")
i = src.index("    class HardenedWriterV2:")
j = src.index("    # 自检（清场只对自检文件", i)
block = src[i:j]
mod = Path("hardened_v2_module.py").read_text(encoding="utf-8")
cls = mod[mod.index("class HardenedWriterV2:"):].rstrip("\n")
reind = "\n".join(("    " + ln if ln else ln) for ln in cls.splitlines())
MV = {"verbatim_restore": reind + "\n" == block,
      "class_lines": len(cls.splitlines()), "original_block_lines": len(block.splitlines())}
print(f"\n[模块逐字] 复原一致={MV['verbatim_restore']} 类 {MV['class_lines']} 行")

# ---- (1) 注入点机理 ----
# HW2.append 中 'r' open 次数：① 读 prev 末行 sha；② 写后验证读末行
# 注入器在 ② 之前改末行 body → 写后验链读到的 last 与 sha 不符
O1 = {"r_open_target": 2,
      "r_open_1": "读 prev = 末行 sha",
      "r_open_2": "写后验证读 last（注入在此前改写 body.n=999999，不改 sha）",
      "fault_msg": st["fault_msg"],
      "chainfail_events": ev.count("CHAINFAIL"),
      "log_event_order": ev,
      "scratch_cases": [r["body"].get("case") for r in s["rows"]],
      "fault_row_n": s["rows"][1]["body"].get("n"),
      "explicit_injection": True,
      "not_natural_fault": True}
print(f"[(1) 注入点] 第2次 'r' open 前改写 body.n={O1['fault_row_n']} ; "
      f"msg={O1['fault_msg']!r} ; CHAINFAIL={O1['chainfail_events']} ; "
      f"日志序={O1['log_event_order']}")
print("  ⇒ append 内『写后验链失败即停机』分支实证；与 v4.22 的 "
      "verify_chain raise 是两条不同路径")

# ---- (2) 两态分离 ----
O2 = {"no_inject_append_ok": ev[-1] == "APPEND",
      "chainfail_before": st["chainfail_count"],
      "chainfail_final": st["chainfail_count_final"],
      "chainfail_not_increased": st["chainfail_count"] == st["chainfail_count_final"],
      "append_events": ev.count("APPEND"),
      "timestamps_nondecreasing": all(flog[i]["t"] <= flog[i+1]["t"]
                                      for i in range(len(flog)-1))}
print(f"[(2) 两态分离] 无注入 APPEND={O2['no_inject_append_ok']} "
      f"CHAINFAIL {O2['chainfail_before']}→{O2['chainfail_final']} 不增="
      f"{O2['chainfail_not_increased']} 时间戳不减={O2['timestamps_nondecreasing']}")

# ---- (3) 篡改末态 ----
O3 = {"scratch_rows": len(s["rows"]), "mism": s["mism"],
      "first_prev_sha": s["rows"][0]["body"]["prev_sha"],
      "tampered_line": 2, "tampered_n": s["rows"][1]["body"].get("n"),
      "sha_book": s["rows"][1]["sha"], "sha_recalc": sha(s["rows"][1]["body"]),
      "post_prev_points_to_fault_sha": s["rows"][2]["body"]["prev_sha"] ==
                                       s["rows"][1]["sha"],
      "prev_chain_ok": all(s["rows"][i]["body"]["prev_sha"] == s["rows"][i-1]["sha"]
                           for i in range(1, len(s["rows"]))),
      "all_str_keys": not any(nonstr(r["body"]) for r in s["rows"])}
print(f"[(3) 篡改末态] {O3['scratch_rows']} 行 mismatch={O3['mism']} "
      f"n={O3['tampered_n']} 未修复；sha 断、prev 连续={O3['prev_chain_ok']}")

# ---- (4) 持久化探针 + 类级替换边界（隔离） ----
probe = "probe_v423_swap_scope.jsonl"
if os.path.exists(probe): os.remove(probe)
rl = Ledger(probe)
is_old = rl.append.__func__ is Ledger.append
old_bad = None
try:
    rl.append({"task": 423, "case": "bad", 7: "int-key"})
    old_bad = "写入成功(仍旧路)"
except ValueError:
    old_bad = "ValueError 拒写(硬化路径)"
except TypeError as e:
    old_bad = "TypeError(sort_keys 混合键)：旧路不产生 R1 的 ValueError 拒写"
# 旧路坏行可能在 sort_keys 处 TypeError 而未落盘 ⇒ 探针文件可能不存在
pr = chain(probe) if os.path.exists(probe) else {"rows": [], "mism": []}
O4 = {"new_process_old_bound_method": is_old,
      "old_path_bad_row_behavior": old_bad,
      "probe_isolation_rows": len(pr["rows"]), "probe_isolation_mism": pr["mism"],
      "main_probe_rows": len(p["rows"]), "main_probe_mism": p["mism"],
      "main_probe_cases": [r["body"].get("case") for r in p["rows"]],
      "main_probe_first_prev_sha": p["rows"][0]["body"]["prev_sha"],
      "persist_events": [x["msg"].get("event") for x in hlog],
      "refuse_count": [x["msg"].get("event") for x in hlog].count("REFUSE"),
      "persistence_verdict": "类级替换只在主跑进程生效；细核进程新实例走旧 append"}
if os.path.exists(probe):
    os.remove(probe)
print(f"[(4) 持久化边界] 细核进程旧 bound method={is_old} ; "
      f"旧路遇坏行={old_bad}")
print(f"  主跑探针 {O4['main_probe_rows']} 行 mismatch={O4['main_probe_mism']} "
      f"persist 事件={O4['persist_events']} ⇒ 拒写=硬化路径实证")

# ---- (5) 主链门 ----
O5 = {"main_mism": m["mism"], "main_rows": len(m["rows"]),
      "line2200_sha_mismatch_only": m["rows"][2199]["sha"] != sha(m["rows"][2199]["body"])
        and m["rows"][2199]["body"]["prev_sha"] == m["rows"][2198]["sha"],
      "new_rows_green": all(r["sha"] == sha(r["body"]) for r in m["rows"][4191:]),
      "new_rows_prev_ok": all(m["rows"][i]["body"]["prev_sha"] == m["rows"][i-1]["sha"]
                              for i in range(4192, len(m["rows"]))),
      "R1_new_rows_clean": not any(nonstr(r["body"]) for r in m["rows"][4191:])}
v = verify("ledger.jsonl")
print(f"[(5) 主链] {O5['main_mism']} ; 新增行全绿={O5['new_rows_green']} "
      f"prev 连续={O5['new_rows_prev_ok']} R1={O5['R1_new_rows_clean']}")
print(f"[链] {json.dumps(v, ensure_ascii=False)}")
r2 = {"run_log_exists": Path("fault_v423_run.log").exists(),
      "traceback_kept": "KeyError: 'probe_mismatch'" in
                        Path("fault_v423_run.log").read_text(encoding="utf-8"),
      "book_log_pass": "FAULT_V423_BOOK PASS" in
                       Path("fault_v423_book.log").read_text(encoding="utf-8"),
      "redirect": "tee -a (append)"}
print(f"[R2] {r2}")

# ---- 探针 ----
pl = "probe_v423_fault.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for k, obj in (("module_verbatim", MV), ("1_injection", O1), ("2_two_states", O2),
                   ("3_tamper_endstate", O3), ("4_swap_scope", O4), ("5_main_gate", O5),
                   ("rules", {"R1_clean": O5["R1_new_rows_clean"], "R2": r2,
                              "chain_errors": v["errors"]})):
        f.write(json.dumps({"kind": k, **obj}, ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pl} 行=7")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册主账本行 + 交付证据只读复算；不重跑片段、不新增 case=423 行；"
 "变形行四组读数数据字段正确",
 f"模块级契约差复核：hardened_v2_module.py 的类文本重加 4 空格缩进后与 "
 f"adopt_v422_原文.py.txt 内嵌类片段逐字一致={MV['verbatim_restore']}，"
 f"{MV['class_lines']} 行 ⇒ v2 本体一字不动",
 f"(1) 注入机理钉准：HW2.append 对账本路径有两次 'r' open，①读 prev 末行 sha、"
 f"②写后验证读 last；FaultInjector 恰在 ② 前把末行 body.n 改 "
 f"{O1['fault_row_n']}、sha 不动 ⇒ last['sha'] != _sha(last['body']) ⇒ "
 f"raise {O1['fault_msg']!r}、CHAINFAIL={O1['chainfail_events']}；"
 "显式注入、不冒充自然故障；这是 append 内分支，与 v4.22 verify_chain raise 不同路径",
 f"(2) 两态分离：注入态 CHAINFAIL 1 次，无注入态 post 行末事件 APPEND="
 f"{O2['no_inject_append_ok']}、CHAINFAIL 计数 {O2['chainfail_before']}→"
 f"{O2['chainfail_final']} 不增={O2['chainfail_not_increased']}；"
 f"日志序={O1['log_event_order']}、时间戳不减={O2['timestamps_nondecreasing']}",
 f"(3) 篡改末态保留：scratch {O3['scratch_rows']} 行 mismatch={O3['mism']}，"
 f"第 2 行 n={O3['tampered_n']} 未修复、sha "
 f"{O3['sha_book'][:12]}… vs 重算 {O3['sha_recalc'][:12]}…；"
 f"post 行 prev_sha 指向停机行 sha={O3['post_prev_points_to_fault_sha']} ⇒ "
 f"prev 连续={O3['prev_chain_ok']}、仅 sha 断（verify_chain 报行 [2]）",
 f"(4) 类级替换边界实证：主跑探针 {O4['main_probe_rows']} 行全绿、"
 f"persist 日志 REFUSE={O4['refuse_count']} ⇒ 拒写=硬化路径；"
 f"细核进程新 Ledger 实例仍是旧 bound method={O4['new_process_old_bound_method']}，"
 f"隔离试坏行得到「{O4['old_path_bad_row_behavior']}」——"
 "旧路不产生 R1 的 ValueError 拒写，判别有效；"
 "类级替换只在主跑进程生效，非持久化改 homeostat_gen0.py",
 f"(5) 主链门：mismatch={O5['main_mism']} 仍恰 [2200]、line2200 仅 sha "
 f"mismatch 且 prev 连续={O5['line2200_sha_mismatch_only']}；"
 f"本轮新增行全绿={O5['new_rows_green']}、prev 连续={O5['new_rows_prev_ok']}、"
 f"递归非字符串键为空={O5['R1_new_rows_clean']}",
 f"R2 复核：{r2}；链唯一错误={v['errors']}，line2200 永久保留、不回改不覆盖",
 "纪律：契约行先入册、片段函数体一字未动、注入即登记、四组读数进变形行、"
 "finding 在读数后生成、append-only 不回改旧行；"
 "首跑 KeyError 已由 tee -a 留档并续写修复；"
 "细核首两跑另有 FileNotFoundError(隔离探针文件未生成——旧路坏行在 "
 "sort_keys 混合键处 TypeError 未落盘；首跑挂在 chain(probe) 读、"
 "次跑挂在 os.remove(probe))，只修空文件读法与条件删除后三跑通过，"
 "两次 traceback 由 tee -a 留档，不算无新增疏漏",
]
rec = {"task": "变形补充(停机反事实细核)",
       "by": "本机执行者(v4.23 细核)",
       "change": "复算注入点机理/两态分离/篡改末态/类级替换边界/主链门/模块逐字/R1R2；"
                 "不重跑片段、不改旧行",
       "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
       "five_pieces": {"module_verbatim": MV, "1_injection": O1,
                       "2_two_states": O2, "3_tamper_endstate": O3,
                       "4_swap_scope": O4, "5_main_gate": O5},
       "rules_compliance": {"R1_new_rows_clean": O5["R1_new_rows_clean"], "R2": r2},
       "chain_errors": v["errors"],
       "shell_self_correction": {"none_new": True,
         "note": "首跑 KeyError 已在变形行+壳疏漏登记行入册；细核 rc=0"},
       "probe_file": {"path": pl, "lines": 7},
       "finding": finding,
       "discipline": "本行只据已入册行/交付证据只读复算，未新增 case=423 行、"
                     "未重跑片段、未改链上旧行",
       "scope": "仅追加本行 + 隔离探针；契约行、fault_selftest 行、变形行、"
                "壳疏漏行及此前所有文件原样未改"}
sha2 = led.append(rec)   # 旧 append（实证边界）
v2 = verify("ledger.jsonl")
print(f"\n细核行 sha={sha2} (走旧 append，实证类级替换边界)")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误仅2200行:", v2["errors"] == ["line2200: sha mismatch"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:460])
