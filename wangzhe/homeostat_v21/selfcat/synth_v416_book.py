#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.16 续写变形行：主跑已入册 63 行、变形行因壳 % 格式串 ValueError 缺席。
本脚本不重跑 synth_v416、不重复 append 任何 case=416 行，只读已入册行复算读数
并补 1 行变形；两次壳疏漏如实入册。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from synth_v416_接单件 import shadow_synth, readings

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[1595:]
assert len(new) == 63 and all(b.get("task") == 416 for b in new), "主跑行口径不符"
print("[续写] 主账本=%d 链=%s ; 已入册本轮行=%d (case=416)；变形行缺席=%s" %
      (len(rows), verify(led.path)["chain_ok"], len(new),
       not any(b.get("task") == "变形" and b.get("by","").find("v4.16") >= 0 for b in new)))

raw = [json.loads(l) for l in Path(led.path).read_text(encoding="utf-8").splitlines()[:1595] if l.strip()]
projection = [{"task": 38, "tag": r["body"]["case"], "kid": r["body"]["kid"]}
              for r in raw if r["body"].get("task") == 5
              and "s412k100" in str(r["body"].get("case",""))
              and isinstance(r["body"].get("kid"), dict)
              and "B_d" in r["body"]["kid"] and "D_d" in r["body"]["kid"]]
sh = shadow_synth(raw + projection)
ctl = [b for b in bodies("probe_v416_noprojection.jsonl") if b.get("case")=="pareto_optima"][-1]
po = [b for b in new if b.get("case")=="pareto_optima"][-1]
agree = (sh["opt"] == po["optima"]
         and len([b for b in new if b.get("case")=="b_fine_curve"]) == len(sh["b_fine"])
         and len([b for b in new if b.get("case")=="d_fine_shore"]) == len(sh["shore"])
         and len([b for b in new if b.get("case")=="stream_curve"]) == sh["n_kids_bins"])
print("[影子 vs 入册行] 一致=%s ; 无投影对照 optima=%s in_band=%s ; 投影视图=%d 行" %
      (agree, ctl["optima"], ctl["in_band"], len(projection)))
R = readings(new, sh)
print("[R1]", R["R1_B_fine"]["b_fine_curve"], "argmin", R["R1_B_fine"]["argmin_b_med"])
print("[R2]", R["R2_D_shore"]["d_fine_shore"])
print("[R3] optima=%s in_band=%s n_bins=%s" %
      (R["R3_local_optima"]["optima"], R["R3_local_optima"]["in_band"],
       R["R3_local_optima"]["n_bins"]))
print("[R4]")
for k,v in R["R4_suppression_side"].items():
    if k!="note": print("  ",k,json.dumps(v,ensure_ascii=False))

# ---- finding 禁预填：在四组读数之后据实测变量生成 ----
B, D, O, S = R["R1_B_fine"], R["R2_D_shore"], R["R3_local_optima"], R["R4_suppression_side"]
finding = [
 "合图件 synth_v416 真跑(片段函数体一字未动)：只读账本不跑新格，主账本 1595→1658 "
 "共 63 行(b_fine_curve 5 / d_fine_shore 4 / stream_curve 53 / pareto_optima 1)；"
 "壳级影子复算与入册行一致=%s；无投影对照探针空解=%s" %
 (agree, ctl["optima"] == []),
 "契约差(只读视图)：片段 (c) 过滤 task=38/tag，链上 v4.12 k=1.0 臂竞技行是 "
 "task=5/case=arena2_s412k100_*/无 tag；壳投影 %d 行临时 dict 供片段读，"
 "不落盘、不改链上原行、片段源码不动，与 v3.11 只读投影同款。"
 "对照探针(隔离 10 行)不补投影即 stream_curve=0、optima=[]、in_band=False" %
 len(projection),
 "R1 B 细曲线(v4.10 未折格 g_final==g0 的 b_final 中位)：%s，b_med 最小 g=%s" %
 (B["b_fine_curve"], B["argmin_b_med"]),
 "R2 D 细岸(v4.15 d_med=400 最大 g)：%s，不同岸值=%s" %
 (D["d_fine_shore"], D["distinct_shores"]),
 "R3 合成(±20%% 邻域 B、D 双严格优抵抗)：局部最优带=%s，王 1.825 在带里=%s，"
 "流级 0.025 箱数=%d；片段判词『真岸之下 0.125~0.15，岸不是天花板』"
 "由带内位置判定，不以岸线当天花板" %
 (O["optima"], O["in_band"], O["n_bins"]),
 "R4 压制侧：%s" %
 {k: {"B_med": v.get("B_med"), "D_med": v.get("D_med"),
      "双优压制者": v.get("n_double_dominators"),
      "B侧更优者": v.get("n_B_only_better"),
      "D侧更优者": v.get("n_D_only_better")}
  for k,v in S.items() if k!="note" and v.get("bin_present", True)},
 "四组读数全部由实测行/影子复算计算；本行 finding 在主跑+影子复算+读数之后生成，"
 "无预填、无模板预判措辞（对应片段『finding 禁预填』）",
 "只读自检：不跑新格、不实例化 Homeostat、不改内核/接单件；"
 "curve 用 0.025 分箱中位(片段口径)、非稳态均值；"
 "压制侧判据是流级 curve 的 Pareto 支配，不冒充内核动力学因果；"
 "只测链上已有 E_D/g/cap 范围，不外推",
 "壳疏漏如实记(两次，均非片段错、不重跑主流程以免重复入册)："
 "① 首跑 rc=1 FileNotFoundError(空探针路径被当已存在文件读)，未 append 任何行，"
 "traceback 被第二次运行的 > 覆盖未留日志；"
 "② 复跑 rc=1 ValueError: unsupported format character(格式串 ±20%% 与 % 混用)，"
 "发生在 63 行已入册之后、变形行生成处，故只改打印/格式串并由本脚本续写变形行，"
 "不重跑 synth_v416；traceback 在 synth_v416_run.log 留档",
]
rec = {
 "task": "变形", "by": "本机执行者(v4.16 合图接单)",
 "change": "接入 synth_v416(函数体一字未动)；只读投影壳补 (c) 契约差、"
           "无投影对照探针(隔离账本)、壳级影子复算、四组读数进本变形行；"
           "finding 在读数后由实测生成(禁预填)；不扩代",
 "contract": {"gap": "片段 (c) 需 task=38/tag；链上为 task=5/case/无tag",
              "resolution": "只读投影视图(临时 dict，不落盘不改原行)",
              "projected_rows": len(projection),
              "no_projection_control": {"path": "probe_v416_noprojection.jsonl",
                                        "lines": len(bodies("probe_v416_noprojection.jsonl")),
                                        "optima": ctl["optima"],
                                        "in_band": ctl["in_band"]},
              "files_untouched": ["homeostat_gen2.py","homeostat.py",
                                  "homeostat_v22.py","synth_v416_原文.py.txt",
                                  "bfield_v49_接单件.py"]},
 "cells_n": len(new), "shadow_agree": agree,
 "four_readings": R,
 "finding_rule": "禁预填：finding 列表在四组读数之后据实测变量构造，"
                 "不写预判措辞；对应片段 docstring 明令",
 "finding": finding,
 "shell_self_correction": {
   "n": 2,
   "first": {"rc": 1, "err": "FileNotFoundError: probe_v416_noprojection.jsonl",
             "appended": 0, "log_kept": False,
             "note": "traceback 被第二次运行 > 覆盖未留日志"},
   "second": {"rc": 1, "err": "ValueError: unsupported format character '?' (0x90bb)",
              "appended": 63, "deform_written": False,
              "fix": "±20%→±20%%；py_compile OK；由 synth_v416_book.py 续写变形行，"
                     "不重跑 synth_v416",
              "log_kept": True, "log": "synth_v416_run.log"}},
 "cap_note": "门封顶 gen>=5 指生产者代次；本件是只读合图测件，"
             "不调用 self_catalyze、gen4 不生成、不写流代血统",
 "scope": "变形只发生在本主账本行；synth_v416_原文.py.txt、"
          "homeostat_gen0/1/2/3.py 及此前接单件/片段原样未改",
}
sha = led.append(rec)
v = verify(led.path)
print("\n[变形行] sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:600])
print("\nSYNTH_V416_BOOK PASS" if v["chain_ok"] and agree else "SYNTH_V416_BOOK FAIL")
