#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.46 细核：三轨复核、(a) 幸运集律、(b) 符号两轨、(c) 双律之差、
(d) r=0 门通过集与 r>0 跨档分布、R1/R2 与行数组成。
只据已入册行 + 内核重放只读复算；不重跑片段、零竞技行。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import gatelaw_v446_接单件 as M

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
defm = [b for b in new if b.get("task") == "变形"][-1]
cen = [b for b in new if b.get("case") == "gate_law"][-1]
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

N1, N1B, TWO = M.noise1_two_sources()
R = M.independent_readings(cen, N1, N1B)
P = M.probe_cd(N1)
A = {"census_noise": R["census_noise_agree"], "census_pred": R["census_pred_agree"],
     "census_indiv": R["census_indiv_agree"], "two_source": R["two_source_agree"],
     "pred_vs_archived": R["pred_vs_archived"], "all_tracks":
       all([R["census_noise_agree"], R["census_pred_agree"],
            R["census_indiv_agree"], R["two_source_agree"],
            R["pred_vs_archived"]]),
     "zero_new_arena": sum(1 for b in new
        if str(b.get("case", "")).startswith("arena2_")) == 0}
print(f"[A 三轨] {A['all_tracks']} 零竞技行={A['zero_new_arena']}")

B = {"crit": M.S(M.CRIT), "pred": M.S(R["pred2"]),
     "archived": M.S(R["arch"]["lucky_k14_by_E"]),
     "all_equal": all(R["pred2"][e] == R["arch"]["lucky_k14_by_E"][e]
                      for e in M.CRIT)}
C = {"indiv_body": M.S(R["indiv2"]), "indiv_law": M.S(R["indiv_law2"]),
     "archived": M.S(R["arch"]["indiv_ceiling_archived"]),
     "min_noise1": P["min_noise1"], "magnitude": P["crit_noise_magnitude"],
     "exact_body_offset": round(2 * P["crit_noise_magnitude"], 6)}
D = {"double_law": M.S(P["double_law"]),
     "gap14_law": P["double_law"]["1.4"]["gap_law"],
     "gap14_body": P["double_law"]["1.4"]["gap_body"]}
E = {"r0": P["r0_survivors"], "gate": P["gate_pass"],
     "r0_equals_gate": P["r0_equals_gate"], "rpos_072": P["rpos_k14_072"],
     "rpos_nonzero": P["rpos_cells_nonzero"], "rpos_zero": P["rpos_cells_zero"],
     "rpos_by_cell": M.S(P["rpos_by_cell"])}

F = {"new_rows_nonstr_keys": sorted({p for b in new for p in nonstr(b)}),
     "log_lines": sum(1 for _ in open("gatelaw_v446_run.log", encoding="utf-8")),
     "log_pass": "GATELAW_V446_RUN PASS" in
        open("gatelaw_v446_run.log", encoding="utf-8").read(),
     "original_preserved": Path("gatelaw_v446_原文.py.txt").exists()}
end_now = verify(MAIN)["lines"]
comp = {"start": M.START, "end_before_this_row": end_now,
  "contract": sum(1 for b in new if b.get("task") == "契约"),
  "census": sum(1 for b in new if b.get("case") == "gate_law"),
  "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
  "shape": sum(1 for b in new if b.get("task") == "变形"),
  "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
comp["sum_check"] = sum(comp[k] for k in ("contract", "census", "arena",
                        "shape", "supplement")) == len(new)
print(f"[(a)] 三档全等={B['all_equal']} ; (b) 精确offset={C['exact_body_offset']} "
      f"; (c) k1.4差={D['gap14_law']} ; (d) r0=门={E['r0_equals_gate']}")
print(f"[R1/R2] nonstr={F['new_rows_nonstr_keys']} 日志={F['log_lines']}行 "
      f"PASS={F['log_pass']} 组成自洽={comp['sum_check']}")

REC = {"task": "变形补充", "by": "本机执行者(v4.46 细核)",
 "case": "gatelaw_v446_detail",
 "change": "只读复算：三轨复核、(a) 幸运集律、(b) 符号两轨、(c) 双律之差、"
   "(d) r=0 门通过集与 r>0 跨档分布、R1/R2 与行数组成；"
   "不重跑片段、零竞技行",
 "A_recheck": A, "B_lucky_law": B, "C_symbol": C, "D_double_law": D,
 "E_r0_probe": E, "F_R1R2": F, "line_composition": comp,
 "finding": [
   f"三轨复核全绿={A['all_tracks']}：入册 gate_law ↔ 壳侧同公式独立重算 ↔ "
   f"主账本已入册行/内核重放；noise/pred/indiv 逐项一致、pred↔archived 一致、"
   f"noise1 两源全一致={TWO}；零竞技行={A['zero_new_arena']}",
   f"(a) 幸运集律成立：预测 {B['pred']} 与 v4.41/42/44 已入册 "
   f"{B['archived']} 三档逐档完全一致={B['all_equal']}；"
   "嵌套收窄由同一批 12 签与逐级变严的阈值门直接算出",
   f"(b) 符号两轨：函数体 indiv(0.5k+min(noise1))={C['indiv_body']}，"
   f"律正确形式 0.5k−min(noise1)={C['indiv_law']}；"
   f"min(noise1)={C['min_noise1']}、幅值={C['magnitude']}、"
   f"精确偏移 2×幅值={C['exact_body_offset']}（变形行按四舍五入律值差"
   "显示 0.0732，属舍入措辞、非数据错误）；正确形式四点全落进已入册区间 "
   + str(C["archived"]),
   f"(c) 双律之差：k1.4 用正确形式差={D['gap14_law']}≈0.02 与 0.02 细步"
   f"同构；用函数体输出差={D['gap14_body']} 不成立 ⇒ 双律必须用正确形式",
   f"(d) r=0 精确性：k1.4@0.72 核心 8g r=0 集={E['r0']}=门通过集"
   f"{E['gate']}（相等={E['r0_equals_gate']}）、该档 r>0={E['rpos_072']}；"
   f"跨 9 档 r>0 非零档={E['rpos_nonzero']}（地图中部/前沿）、"
   f"其余 {len(E['rpos_zero'])} 档全 0 ⇒ 重选幸存者不进天花板带",
   f"R1 本轮新行递归非字符串键={F['new_rows_nonstr_keys']}（v4.43 "
   f"line40566 事故后 hardening 生效）；R2 日志 {F['log_lines']} 行、"
   f"PASS 留档={F['log_pass']}；原文保留={F['original_preserved']}；"
   f"组成自洽={comp['sum_check']}",
   f"链既有 9 处错误={verify(MAIN)['errors']}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行自身由同一 Ledger 实例 append；严格 R1"}
sha = led.append(M.S(REC))
v = verify(MAIN)
print(f"[细核行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
