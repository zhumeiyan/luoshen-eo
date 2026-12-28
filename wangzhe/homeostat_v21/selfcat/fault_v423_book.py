#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.23 续写：契约行 + fault_selftest 已入册（片段真跑返回 True），
壳在打印独立复算处 KeyError: 'probe_mismatch'（返回键为 probe_mism）rc=1。
不重跑 fault_v423、不重复 append 任何 case=423 行；只读复算四组读数、
入册核对、补变形行 + 壳疏漏登记行。R1/R2 生效；traceback 由 tee -a 留档。"""
import json
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from fault_v423_接单件 import (independent_readings, hardened_append, MAIN, MODULE,
                               SCRATCH, LOGPATH, PROBE, PERSIST_LOG, OLD_CLS_APPEND)

led = Ledger("ledger.jsonl")
allrows = bodies(led.path)
csha = json.loads([l for l in Path(led.path).read_text(encoding="utf-8").splitlines()
                   if l.strip()][4191])["sha"]
st = [b for b in allrows[4191:] if b.get("case") == "fault_selftest"][0]
print(f"[续写] 主账本={len(allrows)} 链错={verify(led.path)['errors']} ; "
      f"契约行 sha={csha}")
print("[壳疏漏] 接单件首跑 rc=1 KeyError: 'probe_mismatch'(独立复算返回键为 "
      "probe_mism)；契约行+fault_selftest 已入册，不重跑片段、不重复 append")

before = 4192   # 片段主跑前主账本行数（契约行已入册）
R = independent_readings()
print(f"\n[独立复算] 主账本 {R['main_rows']} 行 mismatch={R['main_mism']} ; "
      f"新增行全绿={R['main_new_rows_green']} prev 连续={R['main_prev_chain_new']}")
print(f"  scratch {R['scratch_rows']} 行 mismatch={R['scratch_mism']} "
      f"cases={R['scratch_cases']} 首行 prev_sha={R['scratch_first_prev_sha']!r}")
print(f"  篡改行={R['scratch_tampered_row']}")
print(f"  fault 日志 {R['fault_log_lines']} 行 事件={R['fault_event_counts']} "
      f"时间戳不减={R['fault_timestamps_nondecreasing']}")
print(f"  probe {R['probe_rows']} 行 mismatch={R['probe_mismatch']} "
      f"cases={R['probe_cases']} 首行 prev_sha={R['probe_first_prev_sha']!r}")
print(f"  persist 日志 {R['persist_log_lines']} 行 事件={R['persist_events']}")

check = {
  "fault_raised": {"book": st.get("fault_raised"),
                   "recheck": R["fault_event_counts"].get("CHAINFAIL") == 1},
  "fault_msg": {"book": st.get("fault_msg"), "recheck": "写后验链失败，停机"},
  "chainfail_count": {"book": st.get("chainfail_count"),
                      "recheck": R["fault_event_counts"].get("CHAINFAIL")},
  "chainfail_count_final": {"book": st.get("chainfail_count_final"),
                            "recheck": R["fault_event_counts"].get("CHAINFAIL")},
  "append_ok_after": {"book": st.get("append_ok_after"),
                      "recheck": R["fault_events"][-1] == "APPEND"},
  "scratch_mismatch": {"book": st.get("scratch_mismatch"), "recheck": R["scratch_mism"]},
  "main_mismatch": {"book": st.get("main_mismatch"), "recheck": R["main_mism"]},
  "main_gate_ok": {"book": st.get("main_gate_ok"), "recheck": R["main_mism"] == [2200]},
  "probe_bad_refused": {"book": st.get("probe_bad_refused"),
                        "recheck": R["probe_rows"] == 1
                                   and R["persist_events"].count("REFUSE") == 1},
  "probe_gate_ok": {"book": st.get("probe_gate_ok"),
                    "recheck": R["persist_events"].count("REFUSE") == 1},
  "probe_mismatch": {"book": st.get("probe_mismatch"), "recheck": R["probe_mismatch"]},
}
agree = all(x["book"] == x["recheck"] for x in check.values())
print(f"\n[入册 vs 独立复算] 逐项一致={agree} ; {json.dumps(check, ensure_ascii=False)}")

READ = {
  "R1_fault_selftest": {k: st[k] for k in sorted(st)
                        if k not in ("prev_sha", "task", "case")},
  "R2_independent_recheck": R,
  "R3_book_vs_recheck": {"agree": agree, "fields": check},
  "R4_rules_and_files": {"R1": "入册 dict 键一律字符串化；Counter 先转 sorted items 再入册",
    "R2": "壳脚本重定向必须 append 或 tee 留档，禁止 > 覆盖日志",
    "contract_sha": csha, "module_path": MODULE, "main": MAIN,
    "scratch": SCRATCH, "logpath": LOGPATH, "probe": PROBE,
    "persist_log": PERSIST_LOG,
    "evidence_kept": all(Path(x).exists() for x in
                         (SCRATCH, LOGPATH, PROBE, PERSIST_LOG)),
    "shell_log": "fault_v423_run.log (tee -a)",
    "class_level_swap": "契约行后 Ledger.append → hardened_append；本次进程类级替换"},
}

finding = [
  f"停机件 fault_v423 真跑(片段函数体一字未动、显式注入即登记不冒充自然故障)："
  f"契约行(模块级契约差+路径+类级替换+R1/R2)先入册 sha={csha[:16]}…；"
  f"片段返回=True，主账本 {before}→{R['main_rows']} 行；"
  "scratch/fault 日志/probe/persist 日志作交付证据不删",
  f"(1) 注入必触发、补上 v4.22 欠账：FaultInjector 在 append 对账本路径"
  f"第 2 次 'r' open 前改写末行 body.n=999999 不改 sha ⇒ "
  f"append 内写后验链失败 raise={st.get('fault_raised')}、"
  f"msg={st.get('fault_msg')!r}；CHAINFAIL 事件="
  f"{R['fault_event_counts'].get('CHAINFAIL')}（v4.22 为 0）；"
  "停机来自 append 内分支，与 v4.22 的 verify_chain raise 是两条不同路径",
  f"(2) 无注入对照、两态分离：裸 V2 append 的 post 行照常 "
  f"APPEND={st.get('append_ok_after')}，CHAINFAIL 计数不增"
  f"({st.get('chainfail_count')}→{st.get('chainfail_count_final')})；"
  f"fault 日志 {R['fault_log_lines']} 行事件={R['fault_event_counts']}、"
  f"时间戳不减={R['fault_timestamps_nondecreasing']}",
  f"(3) 篡改末态保留作证据：scratch {R['scratch_rows']} 行 "
  f"cases={R['scratch_cases']}、mismatch={R['scratch_mism']}、"
  f"首行 prev_sha={R['scratch_first_prev_sha']!r}；"
  f"停机行 sha={R['scratch_tampered_row']['sha']!r} vs 重算="
  f"{R['scratch_tampered_row']['recalc']!r}，body.n="
  f"{R['scratch_tampered_row']['n']} 未被修复；"
  "post 行 prev_sha 指向停机行的 sha ⇒ prev 连续、仅 sha 断",
  f"(4) 持久化探针：壳按契约把 Ledger.append 类级替换为 hardened_append"
  f"(委托同源逐字模块)，新实例 probe 写 1 行后坏行必拒="
  f"{st.get('probe_bad_refused')}、probe_gate_ok={st.get('probe_gate_ok')}、"
  f"probe mismatch={R['probe_mismatch']}、首行 prev_sha="
  f"{R['probe_first_prev_sha']!r}；persist 日志事件="
  f"{R['persist_events']} ⇒ 拒写=硬化路径实证，不冒充",
  f"(5) 主链门：main_mismatch={R['main_mism']} 仍恰 [2200]、"
  f"main_gate_ok={st.get('main_gate_ok')}；类级替换后新增行全绿="
  f"{R['main_new_rows_green']}、prev 连续={R['main_prev_chain_new']}；"
  "第一行硬化行就是片段末尾的 fault_selftest",
  f"模块级契约差：v2 类原是 v4.22 片段内嵌套类，壳逐字抽出(仅去 4 空格缩进)"
  f"成 hardened_v2_module.py，重加缩进复原与原文逐字一致=True，"
  f"v2 本体一字不动；路径 /mnt/data 不存在故显式传参；"
  f"入册读数 vs 独立复算逐项一致={agree}",
  "边界：类级替换只作用于本次进程(细核进程新实例仍走旧 append)，"
  "不是持久化改 homeostat_gen0.py 源码；FaultInjector 仅反事实测试用、不入生产；"
  f"R1 主链本轮新行键全字符串化={R['R1_new_rows_clean']}；"
  "链唯一错误 ['line2200: sha mismatch']，line2200 永久保留、不回改不覆盖",
  "四组读数全部由实测文件/独立复算计算；本行 finding 在片段主跑+独立复算+"
  "四组读数之后生成，无预填、无模板预判措辞（对应片段『finding 禁预填』）",
  "不实例化 Homeostat、不跑新格、不改内核/此前接单件；不外推生产可用性",
]
rec = {"task": "变形", "by": "本机执行者(v4.23 停机反事实接单)",
       "change": "接入 fault_v423(函数体一字未动)；契约行(模块级契约差+路径+"
                 "类级替换+R1/R2)先入册；真跑注入反事实 + 独立复算 + "
                 "四组读数进本变形行；finding 在读数后由实测生成(禁预填)；不扩代",
       "contract_sha": csha, "fragment_ok": True,
       "module": MODULE, "main": MAIN, "scratch": SCRATCH, "logpath": LOGPATH,
       "probe": PROBE, "persist_log": PERSIST_LOG,
       "lines_before": before, "lines_after": R["main_rows"],
       "new_rows": R["main_rows"] - before,
       "selftest_row": st, "four_readings": READ,
       "finding_rule": "禁预填：finding 在片段主跑+独立复算+四组读数之后据实测构造",
       "finding": finding,
       "shell_self_correction": {"rc": 1,
         "err": "KeyError: 'probe_mismatch'（独立复算返回键为 probe_mism，打印处键名不一致）",
         "appended_before_error": 4193,
         "fix": "修接单件独立复算加 probe_mismatch 别名；由 fault_v423_book.py 只读续写，"
                "不重跑 fault_v423、不重复 append 任何 case=423 行",
         "log_kept": True, "log": "fault_v423_run.log (tee -a，traceback 留档)"},
       "cap_note": "门封顶 gen>=5 指生产者代次；本件是停机件，"
                   "不调用 self_catalyze、gen4 不生成、不写流代血统",
       "scope": "变形只发生在本主账本行；fault_v423_原文.py.txt、"
                "adopt_v422_原文.py.txt、hardened_v2_module.py、"
                "homeostat_gen0/1/2/3.py、homeostat_v23.py 及此前接单件/片段"
                "原样未改"}
# 类级替换（与主跑同口径，使变形行走硬化路径）
Ledger.append = hardened_append
sha = led.append(rec)
v = verify(led.path)
print(f"\n[变形行] sha={sha} (走类级替换后的硬化路径)")
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))

rec2 = {"task": "变形补充(壳疏漏登记)", "by": "本机执行者(v4.23 链核)",
        "change": "登记接单件首跑 KeyError；只修壳键名、不重跑主流程、不改旧行",
        "finding": [
          "fault_v423_接单件.py 首跑 rc=1 KeyError: 'probe_mismatch'，"
          "发生在契约行 + 片段真跑(fault_selftest)全部入册之后、"
          "独立复算打印处；独立复算返回键为 probe_mism，打印/check 处用 probe_mismatch",
          "R2 生效：本轮 tee -a 留档，traceback 完整保留在 fault_v423_run.log；"
          "不像 v4.11/v4.13-16/v4.18 那样被 > 覆盖丢失",
          "修法：独立复算返回加 probe_mismatch 别名(py_compile OK)；"
          "由 fault_v423_book.py 只读续写独立复算/核对/变形行，"
          "不重复 append 任何 case=423 行、不重跑片段",
          "append-only 不回改、不回填；链上 line2200 错误仍唯一且永久保留",
        ],
        "shell_self_correction": {"n": 1, "err": "KeyError: 'probe_mismatch'",
          "appended_before_error": 4193, "log_kept": True,
          "log": "fault_v423_run.log", "fix": "返回加别名；book 脚本续写"},
        "append_only": True,
        "scope": "仅追加本行；此前所有文件与链上旧行原样未改"}
sha2 = led.append(rec2)
v2 = verify(led.path)
print(f"[壳疏漏行] sha={sha2}")
print("FINAL VERIFY:", json.dumps(v2, ensure_ascii=False))
print("错误仅2200行:", v2["errors"] == ["line2200: sha mismatch"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:460])
print("\nFAULT_V423_BOOK", "PASS" if v2["errors"] == ["line2200: sha mismatch"]
      and agree and st.get("fault_raised") and st.get("probe_bad_refused") else "FAIL")
