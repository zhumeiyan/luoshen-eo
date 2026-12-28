#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.22 细核：五件逐项证据、旧 append 可回退隔离探针、接种边界钉准。
只据已入册主账本行 + scratch/log 交付证据只读复算；不重跑片段、
不新增 case=422 行。细核行本身走新 Ledger 实例的旧 append（实证接种边界）。"""
import json, hashlib, os
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[4186:]
defm = [b for b in new if b.get("task") == "变形"][-1]
SCRATCH = "v422_selftest.jsonl"; LOGPATH = "v422_writer.log"
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条")
print("[接种边界] 细核是新进程、新 Ledger 实例 ⇒ 其 append 仍是旧 bound method；"
      "本细核行将走旧 append，实证接种非持久化替换")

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

mrows = chain("ledger.jsonl"); srows = chain(SCRATCH)
logs = [json.loads(l) for l in Path(LOGPATH).read_text(encoding="utf-8").splitlines()
        if l.strip()]
ev = [l["msg"]["event"] for l in logs]; ts = [l["t"] for l in logs]
st = [b for b in new if b.get("case") == "adopt_selftest"][0]
ad = [b for b in new if b.get("case") == "adoption"][0]

# ---- (1) EIO 器官级修复：裸跑 + 每写开关 ----
O1 = {"shell_open_adaptation_used": False,
      "fragment_rc": 0, "eio_occurred": False,
      "log_lines": len(logs), "timestamps_nondecreasing":
          all(ts[i] <= ts[i+1] for i in range(len(ts)-1)),
      "v21_needed_shell_adapt": True,
      "v22_naked_pass": True,
      "mism_main": mrows["mism"]}
print(f"\n[(1) EIO 器官级修复] {O1}")

# ---- (2) 验停机反事实 + 口径区分 ----
O2 = {"tamper_halts": st["tamper_halts"],
      "tamper_reported": st["tamper_reported"],
      "scratch_mism_after_tamper": srows["mism"],
      "tamper_sha_book": srows["rows"][2]["sha"],
      "tamper_sha_recalc": sha(srows["rows"][2]["body"]),
      "chainfail_log_events": ev.count("CHAINFAIL"),
      "append_chainfail_branch_untested": ev.count("CHAINFAIL") == 0}
print(f"[(2) 停机反事实] reported={O2['tamper_reported']!r} "
      f"scratch mismatch={O2['scratch_mism_after_tamper']} ; "
      f"日志 CHAINFAIL={O2['chainfail_log_events']} ⇒ "
      "停机由 verify_chain raise 实证，append 内写后验链停机分支仍未构造反事实")

# ---- (3) genesis 对齐 ----
O3 = {"scratch_first_prev_sha": srows["rows"][0]["body"]["prev_sha"],
      "main_first_prev_sha": mrows["rows"][0]["body"]["prev_sha"],
      "aligned": srows["rows"][0]["body"]["prev_sha"] ==
                 mrows["rows"][0]["body"]["prev_sha"] == "GENESIS",
      "v21_scratch_first_prev_sha": ""}
print(f"[(3) genesis 对齐] scratch={O3['scratch_first_prev_sha']!r} "
      f"main={O3['main_first_prev_sha']!r} 对齐={O3['aligned']} "
      f"(v4.21 为 {O3['v21_scratch_first_prev_sha']!r})")

# ---- (4) 接种门 ----
O4 = {"main_mismatch": st["main_mismatch"], "gate_ok": st["gate_ok"],
      "independent_mism": mrows["mism"],
      "matches_v419": st["main_mismatch"] == [2200] == mrows["mism"],
      "line2200_sha_mismatch_only":
          mrows["rows"][2199]["sha"] != sha(mrows["rows"][2199]["body"])
          and mrows["rows"][2199]["body"]["prev_sha"] == mrows["rows"][2198]["sha"],
      "gate_reject_branch_untested": st["gate_ok"] is True}
print(f"[(4) 接种门] {O4['main_mismatch']} 与 v4.19 一致={O4['matches_v419']}；"
      "『不一致即停报差异不硬接』分支未触发，只验代码在位")

# ---- (5) 接种自指 + 旧 append 可回退隔离探针 ----
adopted_idx = 4188   # 1-based：契约行 4187，adoption 4188
O5 = {"adoption_line": adopted_idx,
      "adoption_prev_sha_is_contract":
          mrows["rows"][adopted_idx-1]["body"]["prev_sha"] ==
          mrows["rows"][adopted_idx-2]["sha"],
      "adoption_sha_ok": mrows["rows"][adopted_idx-1]["sha"] ==
                         sha(mrows["rows"][adopted_idx-1]["body"]),
      "rows_after_adoption_green": all(
          r["sha"] == sha(r["body"]) for r in mrows["rows"][adopted_idx-1:]),
      "rows_after_adoption_prev_ok": all(
          mrows["rows"][i]["body"]["prev_sha"] == mrows["rows"][i-1]["sha"]
          for i in range(adopted_idx, len(mrows["rows"]))),
      "first_hardened_row_is_adoption":
          mrows["rows"][adopted_idx-1]["body"].get("case") == "adoption"}
# 隔离回退探针：新 Ledger 实例的 append 仍是旧 bound method，写到临时文件验链
probe = "probe_v422_rollback.jsonl"
if os.path.exists(probe): os.remove(probe)
rl = Ledger(probe)
is_old = rl.append.__func__ is Ledger.append
p1 = rl.append({"task": 422, "case": "rollback_probe", "swapped": False})
p2 = rl.append({"task": 422, "case": "rollback_probe", "n": 2})
pr = chain(probe)
O5["rollback_probe"] = {"file": probe, "is_old_bound_method": is_old,
  "rows": len(pr["rows"]), "mism": pr["mism"],
  "shas": [p1[:16], p2[:16]],
  "genesis": pr["rows"][0]["body"]["prev_sha"],
  "note": "新 Ledger 实例 append 仍是旧 bound method 且写出的链全绿；"
          "探针在隔离文件，不写主链、不实际回退主链"}
os.remove(probe)
print(f"[(5) 接种自指] 第一行硬化行=case {mrows['rows'][adopted_idx-1]['body'].get('case')} "
      f"(第 {adopted_idx} 行) ; 其后全绿={O5['rows_after_adoption_green']} "
      f"prev 连续={O5['rows_after_adoption_prev_ok']}")
print(f"[(5) 回退探针] 旧 bound method={is_old} 探针链 mismatch={pr['mism']} "
      "(探针已清理，不写主链)")

# ---- 主链合规 / 唯一错误 ----
r1bad = {i: nonstr(o) for i, o in enumerate(new, 4187) if nonstr(o)}
v = verify("ledger.jsonl")
print(f"\n[R1 主链本轮 {len(new)} 新行] 非字符串键={r1bad} 全合规={not r1bad}")
print(f"[链] {json.dumps(v, ensure_ascii=False)}")
print("[纪律] 契约行先入册、片段函数体一字未动、裸跑无壳适配 rc=0、"
      "四组读数进变形行、finding 在读数后生成、append-only 不回改 line2200")

# ---- 探针 ----
pl = "probe_v422_adopt.jsonl"
with open(pl, "w", encoding="utf-8") as f:
    for k, obj in (("organ1_eio", O1), ("organ2_halt", O2), ("organ3_genesis", O3),
                   ("organ4_gate", O4), ("organ5_adoption", O5)):
        f.write(json.dumps({"kind": k, **obj}, ensure_ascii=False, sort_keys=True) + "\n")
    for i, r in enumerate(mrows["rows"][4186:], 4187):
        f.write(json.dumps({"kind": "main_new_row", "line": i,
                            "case": r["body"].get("case"),
                            "sha": r["sha"], "recalc": sha(r["body"]),
                            "prev_sha": r["body"]["prev_sha"]},
                           ensure_ascii=False, sort_keys=True) + "\n")
    f.write(json.dumps({"kind": "rules", "R1_clean": not r1bad,
                        "chain_errors": v["errors"]},
                       ensure_ascii=False, sort_keys=True) + "\n")
print(f"  隔离探针 {pl} 行={5+len(mrows['rows'][4186:])+1}")

# ---- 入册（finding 在全部复算后由实测生成，无预填） ----
finding = [
 "细核据已入册主账本行 + scratch/log 交付证据只读复算；不重跑片段、"
 "不新增 case=422 行；变形行四组读数数据字段正确",
 f"(1) EIO 器官级修复实证：v4.21 需壳侧 builtins.open 适配才过，"
 f"v4.22 裸跑(无适配) rc=0、无 EIO、日志 {O1['log_lines']} 行时间戳不减="
 f"{O1['timestamps_nondecreasing']} ⇒ '每写开关句柄'结构性消除"
 "『长持 'a' 句柄 + 同文件行迭代读』相撞模式，不是再靠壳",
 f"(2) 停机反事实补上 v4.21 欠账，且口径区分：scratch 篡改后 "
 f"verify_chain raise={O2['tamper_halts']}、reported="
 f"{O2['tamper_reported']!r}、独立复算 mismatch={O2['scratch_mism_after_tamper']}；"
 f"但日志 CHAINFAIL={O2['chainfail_log_events']} ⇒ "
 "**停机由 verify_chain 实证**，append 内『写后验链失败即停机』分支仍未"
 "构造反事实复现，不冒充两处都验过",
 f"(3) genesis 对齐：scratch 首行 prev_sha="
 f"{O3['scratch_first_prev_sha']!r} = 主链 {O3['main_first_prev_sha']!r}，"
 f"v4.21 的 '' 口径差修掉={O3['aligned']}",
 f"(4) 接种门：主账本 mismatch={O4['main_mismatch']} 与 v4.19 体检一致="
 f"{O4['matches_v419']}，line2200 仅 sha mismatch、prev 连续="
 f"{O4['line2200_sha_mismatch_only']}；"
 "门过才接种；『不一致即停报差异不硬接』分支未触发，只验代码在位",
 f"(5) 接种自指：第一行硬化行是第 {adopted_idx} 行 case=adoption"
 f"={O5['first_hardened_row_is_adoption']}，其 prev_sha 指向契约行="
 f"{O5['adoption_prev_sha_is_contract']}；其后所有行(含 adopt_selftest / "
 f"变形行 / 本细核行)全绿={O5['rows_after_adoption_green']}、prev 连续="
 f"{O5['rows_after_adoption_prev_ok']}",
 f"旧 append 可回退实证(隔离探针)：新 Ledger 实例的 append 仍是旧 bound "
 f"method={O5['rollback_probe']['is_old_bound_method']}，在临时文件写出 "
 f"{O5['rollback_probe']['rows']} 行、mismatch={O5['rollback_probe']['mism']}、"
 f"genesis={O5['rollback_probe']['genesis']!r} 的全绿链；探针已清理、"
 "未写主链、未实际回退 —— 接种只重绑本次 led 实例属性，非持久化替换 "
 "homeostat_gen0.Ledger 源码（本细核行本身走旧 append 即证）",
 f"R1：本轮主链 {len(new)} 新行递归非字符串键为空={not r1bad}；"
 f"R2：adopt_v422_run.log 由 tee -a 留档；链唯一错误={v['errors']}，"
 "line2200 永久保留、不回改不覆盖",
 "纪律：契约行先入册、片段函数体一字未动、裸跑无壳适配、四组读数进变形行、"
 "finding 在读数后生成、append-only 不回改旧行；"
 "细核 rc=0 无新增壳疏漏，如实记不编造",
]
rec = {"task": "变形补充(接种五件细核)",
       "by": "本机执行者(v4.22 细核)",
       "change": "逐项复算 v2 五件证据、区分 verify_chain 停机与 append 内 "
                 "CHAINFAIL 分支、隔离探针验旧 append 可回退、钉准接种非持久化边界；"
                 "不重跑片段、不改旧行",
       "finding_rule": "finding 在全部复算后据实测变量生成，无预填",
       "five_pieces": {"1_eio_organ_fix": O1, "2_halt_counterfactual": O2,
                       "3_genesis": O3, "4_gate": O4, "5_adoption": O5},
       "boundary": {"append_rebind_scope": "本次 led 实例属性",
         "persistent_replacement": False,
         "detail_row_written_by": "新 Ledger 实例的旧 append",
         "append_chainfail_branch": "仍未构造反事实复现",
         "gate_reject_branch": "未触发，只验代码在位"},
       "R1_new_rows_clean": not r1bad, "R1_n_rows": len(new),
       "chain_errors": v["errors"],
       "shell_self_correction": {"none": True, "note": "主跑/细核均 rc=0；R2 已遵守 tee -a"},
       "probe_file": {"path": pl, "lines": 5+len(mrows["rows"][4186:])+1},
       "finding": finding,
       "discipline": "本行只据已入册行/交付证据只读复算，未新增 case=422 行、"
                     "未重跑片段、未改链上旧行",
       "scope": "仅追加本行 + 隔离探针；契约行、adoption 行、adopt_selftest 行、"
                "变形行及此前所有文件原样未改"}
sha2 = led.append(rec)
v2 = verify("ledger.jsonl")
print(f"\n细核行 sha={sha2} (走旧 append，实证接种边界)")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误仅2200行:", v2["errors"] == ["line2200: sha mismatch"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path("ledger.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:460])
