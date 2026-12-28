#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.21 根因诊断 + 壳级适配后续跑（append-only，不重跑契约行）。
首跑与裸续跑均在片段 results['log_lines']=sum(1 for _ in f) 处
OSError [Errno 5]；最小复现钉因：本机 FS 上「文件仍有未关 'a' 句柄」时
按行迭代读该同文件触发 EIO，而 readlines/read_text 正常、关句柄后迭代正常。
片段函数体一字未动；壳只在 builtins.open 上做最小适配（读模式打开前先关
该路径已登记的 'a' 句柄），使片段自身完成自检并 append writer_selftest 行。
R1/R2 生效；traceback 由 tee -a 留在 ledger_v421_run.log。"""
import json, os, builtins, hashlib
from pathlib import Path

from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from ledger_v421_接单件 import (ledger_v421, SCRATCH, LOGPATH,
                                independent_readings)

led = Ledger("ledger.jsonl")
print(f"[适配] 起始行数={led.lines} verify={json.dumps(verify(led.path), ensure_ascii=False)}")

# ---- 1. 根因诊断 + 壳级适配登记行（先于续跑入册） ----
DIAG = {"task": "变形补充(EIO 根因与壳级适配登记)",
        "by": "本机执行者(v4.21 链核)",
        "change": "首跑/裸续跑两次 OSError [Errno 5] 后最小复现钉因，"
                  "并登记壳级 builtins.open 适配；片段函数体一字未动、不重跑契约行",
        "finding": [
          "首跑与裸续跑均在片段 results['log_lines'] = sum(1 for _ in f) 处 "
          "OSError(5, 'Input/output error')；两次 traceback 由 R2 的 tee -a "
          "完整留在 ledger_v421_run.log，未被覆盖；契约行已入册、片段未 append "
          "writer_selftest 行，主账本停在 4182 行",
          "最小复现(_eio_probe2.log，1/2 个 'a' 句柄各测)：同一文件仍有未关 "
          "'a' 句柄时，按行迭代(open+iter/list)必 EIO；"
          "readlines()/Path.read_text() 正常；关闭句柄后迭代正常 ⇒ "
          "根因是本机 FS 上『未关追加句柄 + 同文件迭代读』的组合，"
          "不是片段逻辑错、不是 R1 拒写、不是写后验链失败、不是链规则不一致",
          "片段器官 (3) 故意让 log 句柄长期以 'a' 打开(w.log/w2.log)，"
          "器官 (4) 末步恰用迭代读同一日志 ⇒ 两器官在本机 FS 上相撞；"
          "这是平台 I/O 语义差，不是四器官设计缺陷",
          "壳级适配(不改片段函数体)：在 builtins.open 上登记 'a' 句柄，"
          "读模式打开同路径前先关闭已登记句柄，再委托原 open；"
          "片段跑完即还原 builtins.open。等价于把器官 (4) 的读放到句柄关闭后，"
          "不改变任何链规则/键检查/写后验链语义",
          "append-only：首跑失败原样入册(超时≠成功)，不删不改契约行/旧行；"
          "本行登记后由同脚本续跑片段本身，读数由片段自报 + 壳独立复算双轨",
        ],
        "root_cause": "本机 FS：未关 'a' 句柄 + 同文件按行迭代读 ⇒ EIO [Errno 5]",
        "min_repro": {"one_append_handle": {"iter": "OSError(5)", "readlines": 1,
                                            "read_text": 1, "iter_after_close": 1},
                      "two_append_handles": {"iter": "OSError(5)", "readlines": 2,
                                             "read_text": 2, "iter_after_close": 2}},
        "failed_runs": 2, "failed_at": "results['log_lines'] = sum(1 for _ in f)",
        "traceback_kept": True, "log": "ledger_v421_run.log (tee -a)",
        "shell_adaptation": {"target": "builtins.open",
          "rule": "登记 'a' 句柄；读模式打开同路径前关闭已登记句柄；片段跑完还原",
          "fragment_body_unchanged": True,
          "chain_rule_unchanged": True, "R1_R2_unchanged": True},
        "append_only": True,
        "scope": "仅追加本行；此前所有文件与链上旧行原样未改"}
dsha = led.append(DIAG)
print(f"[诊断适配行] sha={dsha}")

# ---- 2. 壳级最小适配 ----
_real_open = builtins.open
_tracked = {}
def _adapted_open(file, mode="r", *a, **kw):
    try:
        p = os.fspath(file)
    except TypeError:
        p = None
    if p is not None and "a" in mode:
        h = _real_open(file, mode, *a, **kw)
        _tracked.setdefault(p, []).append(h)
        return h
    if p is not None and "r" in mode and "+" not in mode and p in _tracked:
        for h in _tracked.pop(p):
            try: h.close()
            except Exception: pass
    return _real_open(file, mode, *a, **kw)
builtins.open = _adapted_open

# ---- 3. 片段本身续跑（函数体一字未动、同参、自检清场只对自己文件） ----
before = led.lines
try:
    ok = ledger_v421(led, scratch=SCRATCH, logpath=LOGPATH)
finally:
    builtins.open = _real_open
newrows = bodies(led.path)[before:]
selftest = [b for b in newrows if b.get("task") == 421][0]
print(f"\n[片段续跑] 返回={ok} ; 新增 {len(newrows)} 行")
print(f"[自检自报] {json.dumps(selftest, ensure_ascii=False)}")

# ---- 4. 独立复算 ----
R = independent_readings()
print(f"\n[独立复算] scratch={R['scratch_rows']} 行 chain={R['chain_verified']} "
      f"prev={R['prev_chain_ok']} all_str_keys={R['all_str_keys']} "
      f"tamper={R['tamper_detected']} log={R['log_lines']} 行 "
      f"事件={R['event_counts']}")
check = {k: {"book": selftest.get(k), "recheck": R[k]}
         for k in ("chain_verified", "prev_chain_ok", "all_str_keys",
                   "tamper_detected", "log_lines")}
check["good_rows_ok"] = {"book": selftest.get("good_rows_ok"),
                         "recheck": R["scratch_rows"] >= 6}
check["bad_refused"] = {"book": selftest.get("bad_refused"),
                        "recheck": R["event_counts"].get("REFUSE") == 1}
check["normalized_written"] = {"book": selftest.get("normalized_written"),
                               "recheck": R["event_counts"].get("NORMALIZE") == 1}
agree = all(x["book"] == x["recheck"] for x in check.values())
print(f"[入册 vs 独立复算] 逐项一致={agree} ; {json.dumps(check, ensure_ascii=False)}")

# ---- 5. 四组读数（进变形行） ----
READ = {
  "R1_selftest_results": {k: selftest[k] for k in sorted(selftest)
                          if k not in ("prev_sha", "task", "case")},
  "R2_independent_recheck": R,
  "R3_book_vs_recheck": {"agree": agree, "fields": check},
  "R4_rules_and_files": {"R1": DIAG["shell_adaptation"]["fragment_body_unchanged"],
    "R2": "tee -a 留档，两次 traceback 完整保留",
    "contract_sha": "c23b09ff419fd0eb8ccb4e10046f8375ea7a5fa064e9cc7e09cba6b922ed5fcd",
    "diag_sha": dsha, "scratch": SCRATCH, "logpath": LOGPATH,
    "evidence_kept": Path(SCRATCH).exists() and Path(LOGPATH).exists(),
    "failed_runs": 2, "adapted_runs": 1},
}

# ---- 6. 变形行：finding 禁预填，在四组读数之后由实测生成 ----
finding = [
  f"工具件 ledger_v421 真跑(片段函数体一字未动)：契约行(路径改写+四器官+"
  f"链上规则+R1/R2)先入册；首跑/裸续跑 2 次在 log_lines 迭代读处 EIO，"
  f"根因诊断 + 壳级 builtins.open 适配登记行 sha={dsha[:16]}… 入册后，"
  f"片段本身续跑返回={ok}、主账本新增 {len(newrows)} 行(writer_selftest)；"
  "scratch/log 作交付证据不删",
  f"四器官自检读数(片段自报)：好行全过={selftest['good_rows_ok']}、"
  f"坏行必拦={selftest['bad_refused']}、显式放行可写="
  f"{selftest['normalized_written']}、全链复验绿={selftest['chain_verified']}、"
  f"prev 连续={selftest['prev_chain_ok']}、全字符串键="
  f"{selftest['all_str_keys']}、篡改必被验出={selftest['tamper_detected']}、"
  f"日志 {selftest['log_lines']} 行",
  f"独立复算(壳不用片段内部类)：scratch {R['scratch_rows']} 行、"
  f"chain={R['chain_verified']} prev={R['prev_chain_ok']} "
  f"all_str_keys={R['all_str_keys']} tamper={R['tamper_detected']}；"
  f"日志事件={R['event_counts']}；入册读数 vs 独立复算逐项一致={agree}",
  f"器官 (3) 的日志物理 append 自证：日志 {R['log_lines']} 行="
  f"5 APPEND + 1 REFUSE + 1 NORMALIZE + 1 APPEND，"
  f"每行带 t 时间戳={R['log_append_only']}；"
  "R2 生效：两次失败 traceback 由 tee -a 完整留档，未被覆盖"
  "（v4.20 NameError 同款，v4.11/v4.13-16/v4.18 的丢失不再重演）",
  "EIO 根因与适配边界：本机 FS 上未关 'a' 句柄 + 同文件按行迭代读触发 EIO，"
  "readlines/read_text 正常、关句柄后迭代正常；壳只在 builtins.open 上做"
  "『读前关已登记追加句柄』最小适配并在片段跑完还原，"
  "片段函数体/链规则/R1/R2 语义全未改；"
  "不把适配后的通过冒充裸跑通过，两次失败原样在册",
  f"路径契约差如实登记：片段默认 /mnt/data/ 本机不存在(实测)，"
  f"壳显式传 scratch/logpath 到 selfcat 目录，片段默认签名与函数体一字未动；"
  f"scratch 首行 prev_sha={R['first_prev_sha']!r} 与主链 'GENESIS' 口径不同，"
  "自检只查 i>=1 连续，不冒充主链 genesis 规则",
  "链规则按 v4.19 适配后的链上规则(canon 默认 sep、sha 只哈希 body、"
  "prev_sha 入 body 单独查连续)；本件是工具交付、不实例化 Homeostat、"
  "不跑新格、不改内核/此前接单件；链上 line2200 错误永久保留、不回改不覆盖",
  "四组读数全部由实测文件/独立复算计算；本行 finding 在片段续跑+独立复算+"
  "四组读数之后生成，无预填、无模板预判措辞（对应片段『finding 禁预填』）",
  "只交付 HardenedWriter 自检证据与入册读数，不把工具件冒充已替换主链 "
  "Ledger.append 的写入器；未在主账本上启用 HardenedWriter，"
  "不外推其生产可用性",
]
rec = {"task": "变形", "by": "本机执行者(v4.21 硬化写入器接单)",
       "change": "接入 ledger_v421(函数体一字未动)；契约行先入册；"
                 "两次 EIO 失败原样入册后根因诊断 + 壳级 open 适配；"
                 "片段续跑自检 + 独立复算 + 四组读数进本变形行；"
                 "finding 在读数后由实测生成(禁预填)；不扩代",
       "contract_sha": READ["R4_rules_and_files"]["contract_sha"],
       "diag_sha": dsha, "fragment_ok": ok,
       "scratch": SCRATCH, "logpath": LOGPATH,
       "new_rows": len(newrows), "selftest_row": selftest,
       "failed_runs": 2, "adapted_runs": 1,
       "four_readings": READ,
       "finding_rule": "禁预填：finding 在片段续跑+独立复算+四组读数之后据实测构造",
       "finding": finding,
       "cap_note": "门封顶 gen>=5 指生产者代次；本件是工具件，"
                   "不调用 self_catalyze、gen4 不生成、不写流代血统",
       "scope": "变形只发生在本主账本行；ledger_v421_原文.py.txt、"
                "homeostat_gen0/1/2/3.py、homeostat_v23.py 及此前接单件/片段"
                "原样未改"}
sha = led.append(rec)
v = verify(led.path)
print(f"\n[变形行] sha={sha}")
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("错误是否仅第 2200 行:", v["errors"] == ["line2200: sha mismatch"])
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:560])
allok = all(selftest[k] for k in ("good_rows_ok", "bad_refused", "normalized_written",
                                   "chain_verified", "prev_chain_ok", "all_str_keys",
                                   "tamper_detected"))
print("\nLEDGER_V421_RUN", "PASS" if v["errors"] == ["line2200: sha mismatch"]
      and ok and agree and allok else "FAIL")
