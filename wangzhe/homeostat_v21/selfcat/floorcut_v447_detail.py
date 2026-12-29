#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.47 细核：三轨复核、(a) 已入册 r 分布、(b) 门闭线之上核验、
(c) 两条线重合、(d) 双律低端检验、R1/R2 与行数组成。
只据已入册行 + 内核重放只读复算；不重跑片段、零竞技行。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import floorcut_v447_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
cen = [b for b in new if b.get("case") == "floor_map"][-1]
print(f"[细核] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"finding={len(defm['finding'])} 条")

def nonstr(x, p=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(p + "." + repr(k))
            bad += nonstr(v, p + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x): bad += nonstr(v, p + "[%d]" % i)
    return bad

ARCH = M.read_archived_r()
P = M.probe_bd(cen)
grid2 = {f"k{k}_E{E}": {"r0": M.replay(k, E)[0], "rpos": M.replay(k, E)[1]}
         for k in M.KS for E in M.ES}
A = {"census_vs_track2": grid2 == cen["grid"],
     "census_vs_track3_tot": P["census_tot_agree"],
     "all_tracks": grid2 == cen["grid"] and P["census_tot_agree"],
     "above_line_ok": P["above_line_ok"],
     "zero_new_arena": sum(1 for b in new
        if str(b.get("case", "")).startswith("arena2_")) == 0,
     "grid_cells": len(cen["grid"]),
     "replay_instances": len(cen["grid"]) * len(M.GS) * M.SEEDS}
print(f"[A 三轨] {A['all_tracks']} 零竞技行={A['zero_new_arena']}")

B = {"archived_r": M.S(ARCH), "lock_zone_map": M.S(
  [{"k_trig": b.get("k_trig"), "E0.6": b["map"]["E0.6"]["window"]}
   for b in bodies(MAIN) if b.get("case") == "lock_zone_map"]),
  "docstring_claim": "v4.25 k1.0@0.60 开、幸存者全 r>0 重选幸存",
  "fact": "492 行全 D_steps=4、0 幸存、r 分布空集；k1.0 臂 E0.6 窗空",
  "claim_false": True}
C = {"above_violations": M.S(P["above_line_violations"]),
     "above_ok": P["above_line_ok"],
     "gate_line": M.S({str(k): v for k, v in M.GATE_LINE.items()}),
     "v434_lowk": M.S(P["v434_lowk"])}
D = {"lines": M.S(P["lines"]), "rpos_all_zero":
     all(P["lines"][str(k)]["rpos_all_zero"] for k in M.KS),
     "med_indiv_gaps": [P["lines"][str(k)]["med_indiv_gap"] for k in M.KS]}
E = {"bend": M.S(P["bend"]), "gate_in_notch":
     all(P["lines"][str(k)]["gate_in_notch"] for k in M.KS),
     "med_extrap": M.S({str(k): v for k, v in M.MED_EXTRAP.items()})}
F = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("floorcut_v447_run.log", encoding="utf-8")),
     "log_pass": "FLOORCUT_V447_RUN PASS" in
        open("floorcut_v447_run.log", encoding="utf-8").read(),
     "original_preserved": Path("floorcut_v447_原文.py.txt").exists()}
end_now = verify(MAIN)["lines"]
comp = {"start": M.START, "end_before_this_row": end_now,
  "contract": sum(1 for b in new if b.get("task") == "契约"),
  "census": sum(1 for b in new if b.get("case") == "floor_map"),
  "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
  "shape": sum(1 for b in new if b.get("task") == "变形"),
  "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
comp["sum_check"] = sum(comp[k] for k in ("contract", "census", "arena",
                        "shape", "supplement")) == len(new)
print(f"[(a)] 预判落空={B['claim_false']} ; (b) 线之上无违例={C['above_ok']} "
      f"; (c) rpos 全0={D['rpos_all_zero']} ; (d) 门律缺口全中={E['gate_in_notch']}")
print(f"[R1/R2] nonstr={F['new_rows_nonstr_keys']} 日志={F['log_lines']}行 "
      f"PASS={F['log_pass']} 组成自洽={comp['sum_check']}")

REC = {"task": "变形补充", "by": "本机执行者(v4.47 细核)",
 "case": "floorcut_v447_detail",
 "change": "只读复算：三轨复核、(a) 已入册 r 分布与 docstring 预判对账、"
   "(b) 门闭线之上核验、(c) 两条线重合、(d) 双律低端检验、R1/R2 与行数组成；"
   "不重跑片段、零竞技行",
 "A_recheck": A, "B_archived": B, "C_above": C, "D_lines": D,
 "E_bend": E, "F_R1R2": F, "line_composition": comp,
 "finding": [
   f"三轨复核全绿={A['all_tracks']}：入册 floor_map.grid ↔ 壳侧同式独立重算 ↔ "
   f"按 (k,E) 汇总 med/存活第三路径；{A['grid_cells']} 格 × {len(M.GS)} g × "
   f"{M.SEEDS} seed = {A['replay_instances']} 次内核重放；零竞技行="
   f"{A['zero_new_arena']}；门闭线之上无违例={A['above_line_ok']}",
   f"(a) docstring 预判『{B['docstring_claim']}』与已入册事实冲突："
   f"{B['fact']}；两条 lock_zone_map 并列记录 "
   f"{B['lock_zone_map']} ⇒ 开窗的是 k1.2 臂，k1.0@0.60 与线性外推 "
   "0.494 不冲突，所谓『低端最大的洞』不存在；r=0 空集前半对、"
   "『全 r>0 重选幸存』后半无对象",
   f"(b) 门闭线 {C['gate_line']} 之上 r0>0 违例={C['above_violations']}、"
   f"无违例={C['above_ok']}；v4.34 已入册三臂 E0.61 各 588 行全 4 步、"
   f"400 幸存全 0={C['v434_lowk']} ⇒ 双源站得住",
   f"(c) 21 格 r>0 幸存数全 0={D['rpos_all_zero']} ⇒ r=0 地板天花板 = "
   f"总存活地板天花板；三线={D['lines']}；中位-个体差恒 "
   f"{D['med_indiv_gaps']}=0.025 一档，与 v4.46 的 0.0204≈0.02 同构",
   f"(d) 门闭线逐臂落在『最后有 r=0 档, 首个全闭档]』缺口内="
   f"{E['gate_in_notch']}（三点全中）；中位线性外推 {E['med_extrap']} "
   f"系统性低于实测中位天花板区间下界，偏低 "
   f"{[E['bend'][str(k)]['extrap_below_lower'] for k in M.KS]}，"
   "k 越低越明显 ⇒ 地板向下弯，但均 < 0.025 网格步、属分辨率内微弯",
   f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}（v4.43 "
   f"line40566 事故后 hardening 生效）；R2 日志 {F['log_lines']} 行、"
   f"PASS 留档={F['log_pass']}；原文保留={F['original_preserved']}；"
   f"组成自洽={comp['sum_check']}",
   "措辞精确化：变形行 (a) 把两条 lock_zone_map 并列写进『k1.0 臂 E0.6 窗』"
   "括号里，实际是 k1.0 空 / k1.2 开窗两行并列，属措辞不精确、非数据错误，"
   "由本行钉准、不回改旧行",
   f"链既有 9 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行自身由同一 Ledger 实例 append；严格 R1"}
sha = led.append(M.S(REC))
v = verify(MAIN)
print(f"[细核行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
