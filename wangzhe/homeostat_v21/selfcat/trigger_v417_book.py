#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.17 续写变形行：契约行+42 主测行已入册，变形行因壳 KeyError 缺席。
不重跑 trigger_v417、不重复 append 任何 case=417 行，只读已入册行复算读数
并补 1 行变形；壳疏漏如实入册。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
from trigger_v417_接单件 import readings, shadow_v417, K_TRIG

led = Ledger("ledger.jsonl")
rows = bodies(led.path)
new = rows[1661:]
assert len(new) == 43 and sum(1 for b in new if b.get("case")=="trigger_contract")==1
print("[续写] 主账本=%d 链=%s ; 本轮已入册=%d 行；变形行缺席=%s" %
      (len(rows), verify(led.path)["chain_ok"], len(new),
       not any(b.get("task") == "变形" and b.get("by","").find("v4.17") >= 0 for b in new)))
contract = [b for b in new if b.get("case")=="trigger_contract"][0]
contract_obj = {"v23_sha256": contract["v23_sha256"],
                "equiv_rows": contract["equiv_rows"],
                "diff": contract["diff"]}
sh = shadow_v417(k_trig=K_TRIG)
bcell = [b for b in new if b.get("case")=="trigger_bcell"]
fold = [b for b in new if b.get("case")=="trigger_fold"]
dcliff = [b for b in new if b.get("case")=="trigger_dcliff"]
agree = (len(bcell)==len(sh[0]) and len(fold)==len(sh[1]) and len(dcliff)==len(sh[2])
         and all(a["folds"]==b["folds"] and a["bds_max"]==b["bds_max"]
                 and a["departures"]==b["departures"] and a["fold_steps"]==b["fold_steps"]
                 for a,b in zip(bcell,sh[0]))
         and all(a["ds"]==b["ds"] and a["r_counts"]==b["r_counts"]
                 for a,b in zip(dcliff,sh[2])))
print("[影子 vs 入册行] 一致=%s (v23@%s 直接重放)" % (agree, K_TRIG))
R = readings(new, contract_obj)
print("[R1] 折叠格=%s fold行=%s deps=%s bds_max=%s fold_step跨度=%s" %
      (R["R1_B_grid"]["n_fold_cells"], R["R1_B_grid"]["n_fold_rows"],
       R["R1_B_grid"]["n_departures"], R["R1_B_grid"]["bds_max_global"],
       R["R1_B_grid"]["fold_step_span"]))
print("[R2]")
for E,v in R["R2_D_cliff"]["cliff_by_E_D"].items():
    print("  E_D",E,"右岸",v["right_bank"],"首死",v["first_dead_med"],
          "r>0格",v["rpos_cells"],"死步",v["distinct_dead_steps"])
print("[R3] 等价=%s/%s 阈值=%s diff=%s行" %
      (R["R3_contract"]["equivalence_all"], R["R3_contract"]["equivalence_n"],
       R["R3_contract"]["threshold"], R["R3_contract"]["diff_lines"]))
print("[R4] v4.15岸=%s v4.17右岸=%s" %
      (R["R4_cross_round"]["v415_shore"], R["R4_cross_round"]["v417_right_bank"]))

# ---- finding 禁预填：在四组读数之后据实测变量生成 ----
B, D, C, X = R["R1_B_grid"], R["R2_D_cliff"], R["R3_contract"], R["R4_cross_round"]
finding = [
 "触发墙承重测试真跑(片段函数体一字未动)：契约行先入册(diff %d 行 + "
 "k_trig=1.0 全网格 %d 组等价=%s + v23 sha 先于主跑)，主账本 1661→1704 "
 "共 43 行(契约 1 / bcell 12 / fold 16 / dcliff 14)；"
 "v23 直接重放影子逐项一致=%s" %
 (C["diff_lines"], C["equivalence_n"], C["equivalence_all"], agree),
 "诚实分支落主分支：执行源码 0.5 唯一、单点消费 ⇒ 建 homeostat_v23.py；"
 "唯一 diff 是触发阈值 >0.5→>0.5*k_trig(主测 %s ⇒ 阈值 %s)；"
 "壳 partial 注入 k_trig(片段不传参)，登记为 v4.12 同款 globals 例外" %
 (C["k_trig_main"], C["threshold"]),
 "R1 B 网格(12g×3seed, E_B=0.125)：折叠格=%s / fold 行=%s / "
 "departures=%s / bds_max 全局=%s / fold_step 跨度=%s；"
 "折叠检测器用 a.r>0、步序为 t+1(1-based)，"
 "与 v4.10 的 g<1.0 / 0-based 是不同口径" %
 (B["n_fold_cells"], B["n_fold_rows"], B["n_departures"],
  B["bds_max_global"], B["fold_step_span"]),
 "R2 D 悬崖细格(7g×2E_D×3seed)：%s" %
 {E: {"右岸": v["right_bank"], "首死(med)": v["first_dead_med"],
      "r>0格": v["rpos_cells"], "d_med": v["d_med_by_g"]}
  for E,v in D["cliff_by_E_D"].items()},
 "R4 跨轮对照：v4.15 细岸=%s ; v4.17 右岸=%s ; "
 "v4.16 流级 D 侧悬崖≈1.93~1.95。悬崖移不移按此对照判定，不预填判词" %
 (X["v415_shore"], X["v417_right_bank"]),
 "判词 load_bearing/partition 由细核行据四组读数落核，本变形行只交读数；"
 "四组读数全部由实测行/契约自检计算；本行 finding 在主跑+影子复算+读数"
 "之后生成，无预填、无模板预判措辞（对应片段『finding 禁预填』）",
 "只测 k_trig=1.2 一档 / B 12g / D 7g×2E_D / cap=2.0 / 3 seed / 400 步；"
 "v23 是干净单旋钮但改触发会改 rng 消费次数与噪声序列，"
 "效应是触发器与噪声史的联合效应，不冒充纯阈值因果；"
 "bds 是末步瞬时残差、ds 是生死量，均非稳态均值；"
 "影子是壳级重放非片段执行；不外推其他 k_trig/E_D/g",
 "壳疏漏如实记：主跑末段 readings 取 contract['v23_sha'] 而契约行键为 "
 "'v23_sha256' → KeyError(rc=1)，发生在 43 行已入册之后、变形行生成处；"
 "只改键名、由本脚本续写变形行，不重跑 trigger_v417；"
 "traceback 在 trigger_v417_run.log 留档",
]
rec = {"task": "变形", "by": "本机执行者(v4.17 触发墙接单)",
 "change": "接入 trigger_v417(函数体一字未动)；诚实分支主分支建 "
           "homeostat_v23.py、契约行(diff+36组等价+sha)先入册、"
           "partial 注入 k_trig、v23 影子复算、四组读数进本变形行；"
           "finding 在读数后由实测生成(禁预填)；不扩代",
 "contract": {"honest_branch": "干净单旋钮 ⇒ 主分支建 v23",
   "v23_sha256": contract["v23_sha256"], "diff_lines": C["diff_lines"],
   "equiv_all": contract["equiv_all"],
   "binding": contract["binding"],
   "order": "契约行 sha=%s 先于主跑" % contract["prev_sha"],
   "rng_note": contract["rng_note"],
   "files_untouched": ["homeostat.py","homeostat_gen2.py","homeostat_v22.py",
                       "trigger_v417_原文.py.txt","bfield_v49_接单件.py"]},
 "new_rows": len(new), "shadow_agree": agree,
 "four_readings": R,
 "finding_rule": "禁预填：finding 在四组读数之后据实测变量构造，不写预判措辞",
 "finding": finding,
 "shell_self_correction": {"rc": 1,
   "err": "KeyError: 'v23_sha' (契约行键为 v23_sha256)",
   "appended": 43, "deform_written": False,
   "fix": "readings 键名改 v23_sha256；py_compile OK；由本脚本续写变形行",
   "log_kept": True, "log": "trigger_v417_run.log"},
 "cap_note": "门封顶 gen>=5 指生产者代次；本件是测件，"
             "不调用 self_catalyze、gen4 不生成、不写流代血统",
 "scope": "变形只发生在本主账本行；trigger_v417_原文.py.txt、"
          "homeostat_gen0/1/2/3.py 及此前接单件/片段原样未改"}
sha = led.append(rec)
v = verify(led.path)
print("\n[变形行] sha=", sha)
print("FINAL VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(led.path).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:600])
print("\nTRIGGER_V417_BOOK PASS" if v["chain_ok"] and agree else "TRIGGER_V417_BOOK FAIL")
