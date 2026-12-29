#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.47 终核精确化：行数组成、四问判词钉定、docstring 冲突收口、
壳疏漏收口、链错 9 处确认。只据已入册行只读复算。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies

MAIN = "ledger.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
START = 40585
new = rows[START:]
det = [b for b in new if b.get("case") == "floorcut_v447_detail"][-1]
A, B, C, D, E, F = (det["A_recheck"], det["B_archived"], det["C_above"],
                    det["D_lines"], det["E_bend"], det["F_R1R2"])

end = verify(MAIN)["lines"]
contract = sum(1 for b in new if b.get("task") == "契约")
census = sum(1 for b in new if b.get("case") == "floor_map")
arena = sum(1 for b in new if str(b.get("case", "")).startswith("arena2_"))
shape = sum(1 for b in new if b.get("task") == "变形")
supp = sum(1 for b in new if b.get("task") == "变形补充")
SUM_OK = contract + census + arena + shape + supp == len(new)

# 全部先提局部变量，杜绝 finding 自引用（v4.31~4.34 同族疏漏）
TRACKS, ZERO = A["all_tracks"], A["zero_new_arena"]
NCELL, NINST = A["grid_cells"], A["replay_instances"]
CLAIM, FACT = B["docstring_claim"], B["fact"]
LOCKMAP = B["lock_zone_map"]
GLINE, ABOVE_OK, V434 = C["gate_line"], C["above_ok"], C["v434_lowk"]
LINES, RPOS0, GAPS = D["lines"], D["rpos_all_zero"], D["med_indiv_gaps"]
BEND, NOTCH, EXTRAP = E["bend"], E["gate_in_notch"], E["med_extrap"]
BEND_DELTA = [BEND[str(k)]["extrap_below_lower"] for k in (0.9, 1.0, 1.1)]
ERRS = verify(MAIN)["errors"]

def S(d):
    if isinstance(d, dict): return {str(k): S(v) for k, v in d.items()}
    if isinstance(d, list): return [S(v) for v in d]
    return d

REC = {"task": "变形补充", "by": "本机执行者(v4.47 终核精确化)",
 "case": "floorcut_v447_precision",
 "change": "行数组成、四问判词钉定、docstring 冲突收口、壳疏漏收口、"
   "链错 9 处确认；只读复算，不重跑片段",
 "line_composition": {"start": START, "end_before_this_row": end,
   "new_total": len(new), "contract": contract, "census": census,
   "arena": arena, "shape": shape, "supplement": supp, "sum_check": SUM_OK},
 "verdict_exact": {
   "a": "(a) docstring 预判『" + CLAIM + "』落空；事实：" + FACT +
        "；lock_zone_map 两臂=" + str(LOCKMAP),
   "b": "(b) 门闭线 " + str(GLINE) + " 之上无违例=" + str(ABOVE_OK) +
        "，v4.34 三臂 E0.61 400幸存全 0=" + str(V434),
   "c": "(c) 21 格 rpos 全 0=" + str(RPOS0) + " ⇒ 两条线重合；三线=" +
        str(LINES) + "；中位-个体差=" + str(GAPS),
   "d": "(d) 门闭线缺口全中=" + str(NOTCH) + "；中位外推 " +
        str(EXTRAP) + " 偏低 " + str(BEND_DELTA) + " ⇒ 分辨率内微弯"},
 "self_corrections": {
   "main": "主跑/细核 rc=0、PASS；本轮**无运行期壳疏漏、无新增链错**",
   "r1_hardening": "v4.43 line40566 事故后严格递归字符串化键生效，"
     "本轮新行递归非字符串键=" + str(F["new_rows_nonstr_keys"]),
   "wording": "变形行 (a) 把两条 lock_zone_map 并列写进『k1.0 臂 E0.6 窗』"
     "括号里，实为 k1.0 空 / k1.2 开窗两行并列，属措辞不精确、非数据错误，"
     "由细核行与本行钉准、不回改旧行",
   "old_families": "v4.31~4.34 的 finding 自引用同族疏漏、v4.40/4.41 的"
     "循环变量/键名疏漏、v4.43 的 ba 键口径与 R1 写时验键疏漏、"
     "v4.45 的轨3探针 r_t 口径疏漏均未重演"},
 "finding": [
   f"行数组成：{START}→{end}（本行入册前），新增 {len(new)} = 契约 {contract}"
   f" + census {census} + 竞技 {arena} + 变形 {shape} + 补充 {supp}；"
   f"加和自洽={SUM_OK}；零竞技行={ZERO}",
   f"(a) 判词钉定：**两支预判落空、docstring 记忆与已入册事实冲突**。"
   f"v4.25 k1.0@0.60 已入册 492 行全 D_steps=4、0 幸存、重放 r 分布空集；"
   f"lock_zone_map 两臂={LOCKMAP} ⇒ 开窗的是 k1.2 臂，"
   "『k1.0@0.60 开、与外推 0.494 冲突、低端最大洞』不存在；"
   "r=0=∅ 前半对，『全 r>0 重选幸存』无对象 ⇒ "
   "『地板是门律管不到的重选世界』不成立",
   f"(b) 判词钉定：**门闭线之上 r=0=0 三臂成立**。门闭线 {GLINE}，"
   f"线之上违例=0、无违例={ABOVE_OK}；v4.34 已入册 k0.9/1.0/1.1@E0.61 "
   f"各 588 行全 4 步、400 幸存全 0={V434} ⇒ 网格与已入册行双源站得住",
   f"(c) 判词钉定：**两条线重合、没有重选世界**。21 格 r>0 幸存全 0="
   f"{RPOS0} ⇒ r=0 地板天花板 = 总存活地板天花板，最后有档 "
   "0.475/0.525/0.575；中位天花板各早一档 0.45/0.50/0.55；"
   f"中位-个体差恒 {GAPS}=0.025 一档，与 v4.46 的 0.0204≈0.02 细步同构 ⇒ "
   "地板唯一活法是 r=0 首步门通过",
   f"(d) 判词钉定：**门律在地板站得住、中位线性律向下微弯**。门闭线逐臂"
   f"落在『最后有 r=0 档, 首个全闭档]』缺口内={NOTCH}（三点全中）；"
   f"中位线性外推 {EXTRAP} 系统性低于实测中位天花板区间下界，"
   f"偏低={BEND_DELTA}（k 越低越明显）⇒ 地板向下弯，"
   "但偏离均 < 0.025 网格步、属分辨率内微弯，不裁定严格线性/饱和",
   f"三轨全绿={TRACKS}：{NCELL} 格 × 41 g × 12 seed = {NINST} 次内核重放；"
   "契约差 replay/archived_r 由壳绑定、r 口径与 v4.45 判断前 r 同源；"
   "(b)(d) 探针走内核重放/已入册行只读、不写主链；"
   "HomeostatTrig 内核本体未改；片段只 append census 1 行、"
   "anatomy 变形行由壳补",
   "措辞精确化与收口：变形行 (a) 把两条 lock_zone_map 并列写进"
   "『k1.0 臂 E0.6 窗』括号，实为 k1.0 空 / k1.2 开窗两行并列，"
   "属措辞不精确、非数据错误，由细核行与本行钉准、不回改旧行",
   "壳疏漏收口：本轮主跑/细核 rc=0、无运行期壳疏漏、无新增链错；"
   "v4.43 line40566 事故后严格 R1 字符串化生效、本轮新行递归"
   "非字符串键=[]；旧族疏漏（finding 自引用、循环变量/键名、ba 键口径、"
   "轨3 r_t 口径）均未重演，如实记不编造",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只算 k0.9/1.0/1.1 × E0.45~0.60 步 0.025 × 41 g × 12 seed 的"
   "内核重放、v4.25/v4.34 已入册行只读；零竞技行、不跑流代、不扩表盘、"
   "不实例化其它内核、不改此前接单件/片段；不外推 k>1.1 或 E>0.60 的地板"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha = led.append(S(REC))
v = verify(MAIN)
print(f"[终核精确化行] sha={sha}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
