#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.53 收口：诊断行 + 细核行 + 终核精确化行 + cut340_v453_report.jsonl。
只据已入册行 + 同式独立重算 + 定点重放；不重跑片段、零竞技行、不回改旧行。
脚本守卫：仅 __main__ 执行；绝对路径统一。"""
import json
from pathlib import Path
from homeostat_gen0 import Ledger
from brood_arena_cull_接单件 import verify, bodies
import cut340_v453_接单件 as M

MAIN = M.MAIN
DIR = "/data/workspace/homeostat_v21/selfcat/"
REPORT = DIR + "cut340_v453_report.jsonl"
led = Ledger(MAIN)
rows = bodies(MAIN)
new = rows[M.START:]
cont = [b for b in new if b.get("case") == "cut340_binding"][-1]
cen = [b for b in new if b.get("case") == "cut_340"][-1]
defm = [b for b in new if b.get("task") == "变形"][-1]
print(f"[收口] 主账本={len(rows)} ; 本轮新增={len(new)} ; "
      f"变形 finding={len(defm['finding'])} 条, 类型="
      f"{sorted({type(x).__name__ for x in defm['finding']})}")

def nonstr(x, p=""):
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            if not isinstance(k, str): bad.append(p + "." + repr(k))
            bad += nonstr(v, p + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x): bad += nonstr(v, p + "[%d]" % i)
    return bad

CO, NO, TR = M.read_coords(), M.read_noise_at(), {}
TR = M.read_traj_at(CO)
F = M.independent_formula(CO, NO, TR)
P = M.probe_abcd(CO, NO, TR)
T1 = (len(cen["coords"]) == F["coords_n"] and
  cen["noise_at"]["ext_all_n"] == F["ext_all_n"] and
  len(cen["traj_at"]) == F["traj_D_dist"].get("340", 0))
T3 = (P["track3"]["all_D340"] and P["track3"]["all_first337"] and
  P["track3"]["all_breach_same"] and
  P["track3"]["all_death_noise_nonext"] and
  P["track3"]["all_r3"])
T_ARCH = (len(CO) == 14 and F["arena_seed_set"] == [8] and
  F["g_dist"] == {"1.975": 11, "2.0": 3})
ALL_OK = T1 and T3 and T_ARCH
A, B, CC, D = P["a"], P["b"], P["c"], P["d"]
ZERO_ARENA = sum(1 for b in new
                 if str(b.get("case", "")).startswith("arena2_")) == 0
NONSTR = sorted({p for b in new for p in nonstr(b)})
ERRS = verify(MAIN)["errors"]
EXPECT = cont["judge_norm"]["expect_err_from_chain"]
LOG = DIR + "cut340_v453_run.log"
PLOG = DIR + "cut340_v453_probe.log"
RUN_PASS = "CUT340_V453_RUN PASS" in open(LOG, encoding="utf-8").read()
PROBE_PASS = "DISCRIMINATOR PASS" in open(PLOG, encoding="utf-8").read()

SHELL = {
 "oversight_1": {
   "detail": "finding 列表末行带尾逗号 ⇒ 赋值解析成单元素 Tuple"
     "(List,)，经 S() 后会多嵌一层 list（v4.48 finding 嵌套同款后果）",
   "family": "**新族：尾逗号致 Tuple**，非 v4.48/v4.51/v4.52 的"
     "『多余右方括号』同族；链上连三次同族后本轮换了新形态",
   "impact": "落盘前 ast 预演发现（finding 赋值=Tuple 元素数 1）、"
     "去掉尾逗号后 List(13) 复跑；**未写任何主链行、未新增链错**，"
     "不冒充 v4.48 同族第四次重演"},
 "no_new_chain_err": True,
 "data_ok": "census/三轨/四组读数从未出错；唯一一处为落盘前壳语法形态",
 "discipline": "契约行先入册、只增不删、不回改旧行、R2 tee -a 留档"}

print(f"[三轨] census={T1} 轨3={T3} 已入册={T_ARCH} 全绿={ALL_OK}")
print(f"[壳疏漏] 1 笔（落盘前新族）")

# ================= 行 1：诊断 =================
DIAG = {"task": "变形补充", "by": "本机执行者(v4.53 诊断)",
 "case": "cut340_v453_diagnosis",
 "change": "本轮落盘前壳疏漏诊断 + 口径差钉明 + 正确三轨复算；"
   "不重跑片段、零竞技行、不回改旧行",
 "shell_oversights": M.S(SHELL),
 "gauge_gap": M.S({
   "thr": "docstring (c) 的 0.7 是 k1.4 口径；本批 14 条阈为 "
     "0.6(11)/0.8(2)/1.0(1)，不适用",
   "replay_vs_pure": "本件是定点重放读数件（有壳侧内核重放探针、"
     "零竞技行），与 v4.51/4.52 的『纯读数件零重放』口径不同；"
     "重选消耗 rng 使实际流自 338 步起与纯种子流错位",
   "arena_seed_fold": "v4.30 s430p{p} lineage no-op ⇒ arena_seed=s；"
     "v4.31 s431p{p} ⇒ arena_seed=s+p；(3,5)(4,4)(7,1) 全折算 8"}),
 "tracks_correct": {"census_vs_track2": T1, "census_vs_track3": T3,
   "vs_archived": T_ARCH, "all": ALL_OK},
 "finding": [
   "本轮落盘前壳疏漏如实登记：finding 列表末行带尾逗号 ⇒ "
   "赋值成单元素 Tuple(List,)，经 S() 会多嵌一层 list（v4.48 "
   "finding 嵌套同款后果）。**但根因是新族（尾逗号）**，"
   "不是 v4.48/v4.51/v4.52 连三次的『多余右方括号』同族；"
   "ast 预演发现、去尾逗号后 List(13) 复跑，未写主链、未新增链错",
   "口径差三处钉明：① docstring (c) 的 0.7 是 k1.4 口径，"
   "本批 14 条阈为 0.6(11)/0.8(2)/1.0(1)；② 本件是定点重放读数件"
   "（壳侧内核重放探针、零竞技行），与 v4.51/4.52『纯读数件零重放』"
   "不同；③ arena_seed 折算规则（v4.30 no-op / v4.31 s+p）",
   "纯种子流与实际重放流自 338 步起错位（337/338/339 重选各消耗"
   " rng.uniform(0.4,0.9)）⇒ 定点重放按内核同款消耗逐字对齐，"
   "不冒充纯流即实际流",
   f"正确三轨复算全绿={ALL_OK}：census↔轨2={T1}、↔轨3={T3}、"
   f"↔已入册={T_ARCH}；链错仍 {len(ERRS)} 处、无新增；"
   "census/三轨/四组读数从未出错"],
 "discipline": "只增不删；严格 R1；R2 tee -a 留档"}
sha0 = led.append(M.S(DIAG))
print(f"[诊断行] sha={sha0}")

# ================= 行 2：细核 =================
COMP0 = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": sum(1 for b in new if b.get("task") == "契约"),
 "census": sum(1 for b in new if b.get("case") == "cut_340"),
 "arena": sum(1 for b in new if str(b.get("case", "")).startswith("arena2_")),
 "shape": sum(1 for b in new if b.get("task") == "变形"),
 "supplement": sum(1 for b in new if b.get("task") == "变形补充")}
COMP0["sum_check"] = sum(COMP0[k] for k in ("contract","census","arena",
                         "shape","supplement")) == len(new)

DETAIL = {"task": "变形补充", "by": "本机执行者(v4.53 细核)",
 "case": "cut340_v453_detail",
 "change": "只读/定点重放复算：三轨复核、(a) 坐标清点、(b) 噪声流解剖、"
   "(c) 死亡越程对账与预算时钟、(d) 假说判定、"
   "判别/不变性探针、R1/R2 与行数组成；"
   "不重跑片段、零竞技行",
 "A_recheck": {"census_vs_track2": T1, "census_vs_track3": T3,
   "vs_archived": T_ARCH, "all_tracks": ALL_OK,
   "zero_new_arena": ZERO_ARENA, "nonstr_keys": NONSTR,
   "coords_n": len(CO), "traj_n": len(TR)},
 "B_coords": M.S(A), "C_noise": M.S(B),
 "D_death": M.S(CC), "E_verdict": M.S(D),
 "F_probes": {"discriminator_pass": PROBE_PASS,
   "invariance": M.S(M.probe_invariance()),
   "run_log_pass": RUN_PASS,
   "expect_err_from_chain": EXPECT, "errors": ERRS,
   "err_match": ERRS == EXPECT},
 "G_composition": COMP0,
 "finding": [
   f"三轨复核全绿={ALL_OK}：入册 cut_340 ↔ 壳侧独立重算 ↔ 第三路径"
   f"按事件序列汇总 + 已入册行；{len(CO)} 坐标 / {len(TR)} 定点重放；"
   f"零竞技行={ZERO_ARENA}、新行递归非字符串键={NONSTR}",
   f"(a) **14/14 同一噪声流**：实际 arena_seed 分布={A['arena_seed_dist']}"
   f" ⇒ 全为 8；g 分布={A['g_dist']}；(k,E) 档={A['kE_dist']}。"
   "折算：v4.30 的 s430p{p} 扰动是 lineage_seed no-op ⇒ arena_seed=s；"
   "v4.31 的 s431p{p} 是 arena_seed=s+p ⇒ (3,5)(4,4)(7,1) 三例全折算 8。"
   "⇒ 设问『340 是噪声的性质、不是个体的性质』**强成立**",
   f"(b) **设问字面落空**：纯种子流 Random(8) 全 400 步 |n|>0.04 共 "
   f"{B['ext_all_n']} 次（{B['ext_all_rate']*100:.2f}%，理论 "
   f"{B['theory_rate']*100:.0f}%）⇒ 极端噪声不罕见（rare={B['rare']}）；"
   f"第 340 步纯流 P340={B['P340']}、实际流死步噪声="
   f"{CC['death_noise_set']} 均非极端（ext_at_340={B['ext_at_340']}）。"
   f"335~345 窗口极端={B['window_ext']}；真正不寻常的是 331~337 "
   f"七步内连发 {len(B['cluster_331_337'])} 次："
   f"{B['cluster_331_337']}",
   f"(b) 流错位钉准：{B['rng_shift']['cause']} ⇒ 实际重放流自 338 步"
   f"起与纯种子流错位（{B['rng_shift']['actual_vs_pure_335_340']}）；"
   "定点重放按内核同款 rng 消耗逐字对齐",
   f"(c) **『一步推过 0.7』不成立**：阈分布={CC['thr_dist']}"
   "（0.7 是 k1.4 口径、本批不适用）；破阈步="
   f"{CC['breach_steps_union']}、事件={CC['events_union']}、"
   f"重选后 g={CC['g_after_first_set']}（1.975/2.0→0.7251、回拉骤弱）、"
   f"死步噪声={CC['death_noise_set']}、|n|>0.04 死亡步="
   f"{CC['death_noise_ext_n']} 条。337 步 +0.044676 启动首次破阈后"
   "338/339/340 连续 3 步破阈、S 单调上漂 ⇒ 不是单步一击致死，"
   "是极端噪声簇启动 + 重选后弱回拉的正反馈",
   f"(c) **v4.52『定量未解释』本轮解释**：{CC['clock']}，与 v4.52"
   "『死亡=第 4 破到达』逐字一致；『为什么恰是 340』由 seed=8 噪声簇"
   "在 337 启动 + 预算 3 步耗尽给出",
   f"(d) 判词：{D['verdict']}；悬案保留部分={D['unexplained_remaining']}",
   f"判别探针(类级替换+坏行必拒)独立进程 PASS={PROBE_PASS}、"
   "类属性已还原、不写主链；不变性探针(定点重放不经 dad/cap 重跑、"
   f"不写主链)登记；判据归一 expect_err 从链上实数读取、终核相等="
   f"{ERRS == EXPECT}；R2 PASS 留档={RUN_PASS}；"
   f"组成自洽={COMP0['sum_check']}",
   "作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   "archived 对账抓出、按纪律不回改、精确化行钉准",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖"],
 "discipline": "只增不删；细核行由同一 Ledger 实例 append；严格 R1"}
sha1 = led.append(M.S(DETAIL))
print(f"[细核行] sha={sha1}")

# ================= 行 3：终核精确化 =================
# 全部先提局部变量，杜绝 finding 自引用 / 嵌套
TRACKS = ALL_OK
SEEDD, GDIST, KEDIST = A["arena_seed_dist"], A["g_dist"], A["kE_dist"]
WEXT, P340V = B["window_ext"], B["P340"]
EXTN, EXTRATE, THRATE = B["ext_all_n"], B["ext_all_rate"], B["theory_rate"]
CLUST, RARE, EXT340 = B["cluster_331_337"], B["rare"], B["ext_at_340"]
THRD, BRST, EVTS = CC["thr_dist"], CC["breach_steps_union"], CC["events_union"]
GAFT, DNOI = CC["g_after_first_set"], CC["death_noise_set"]
CLK = CC["clock"]
VERD, UNEXP = D["verdict"], D["unexplained_remaining"]
FIN_COMP = {"start": M.START, "end_before_this_row": verify(MAIN)["lines"],
 "contract": COMP0["contract"], "census": COMP0["census"],
 "arena": COMP0["arena"], "shape": COMP0["shape"],
 "supplement": sum(1 for b in bodies(MAIN)[M.START:]
                   if b.get("task") == "变形补充")}
FIN_COMP["new_total"] = len(bodies(MAIN)[M.START:])
FIN_COMP["sum_check"] = sum(FIN_COMP[k] for k in
  ("contract","census","arena","shape","supplement")) == FIN_COMP["new_total"]

PREC = {"task": "变形补充", "by": "本机执行者(v4.53 终核精确化)",
 "case": "cut340_v453_precision",
 "change": "行数组成、四问判词钉定、落盘前壳疏漏与三处口径差收口、"
   "作者欠账收口、链错 9 处确认；只读复算，不重跑片段",
 "line_composition": FIN_COMP,
 "verdict_exact": {
   "a": "14/14 实际 arena_seed=8 ⇒ 340 是噪声的性质（强成立）；"
        "g=1.975×11 / 2.0×3",
   "b": "设问字面落空：|n|>0.04 全流 78/400(19.5%) 不罕见；"
        "第 340 步 P=-0.033026 非极端；真簇在 331~337 七步 4 次",
   "c": "一步推过 0.7 不成立（阈 0.6/0.8/1.0）；"
        "破阈 337/338/339/340、重选后 g=0.7251；"
        "340=首次破阈337+预算3",
   "d": "(b) 字面不成立 ⇒ 越程假说落空；但噪声性质判据成立，"
        "机制精确化为预算时钟，给定 rng 簇仍悬案"},
 "predictions": {"noise_nature": "命中（强成立）",
   "rare_ext_at_340": "落空", "one_step_0.7": "落空",
   "d_fallback": "命中（记越程假说落空、悬案保留）"},
 "self_corrections": {
   "shell": M.S(SHELL),
   "r1": "v4.48 写入器层强制 S 条款继续生效；"
     "片段调用期临时包裹、之后还原；本轮新行递归非字符串键=[]",
   "old_families": "v4.31~4.34 finding 自引用、v4.40/4.41 循环变量/键名、"
     "v4.43 ba 键口径与 R1 写时验键、v4.45 轨3 r_t 口径、"
     "v4.48/v4.51/v4.52『finding 多余右方括号』连三次同族"
     "（本轮**未**第四次重演，换成尾逗号新族）、v4.49 跨轮键数口径、"
     "v4.51 safe_sqrt 自递归、v4.52 簇判据与措辞精确化均照挂"},
 "finding": [
   f"行数组成：{M.START}→{FIN_COMP['end_before_this_row']}（本行入册前），"
   f"新增 {FIN_COMP['new_total']} = 契约 {FIN_COMP['contract']} + "
   f"census {FIN_COMP['census']} + 竞技 {FIN_COMP['arena']} + 变形 "
   f"{FIN_COMP['shape']} + 补充 {FIN_COMP['supplement']}；"
   f"自洽={FIN_COMP['sum_check']}；零竞技行={ZERO_ARENA}",
   f"(a) 判词钉定：**14/14 实际 arena_seed={list(SEEDD.keys())[0]}**"
   f"（g={GDIST}，(k,E)={KEDIST}）⇒『340 是噪声的性质、不是个体的性质』"
   "**强成立**；v4.30 lineage no-op / v4.31 s+p 折算三例 (3,5)(4,4)(7,1)"
   " 全归 8，这是全轮最硬一笔",
   f"(b) 判词钉定：**『第 ~340 步有罕见极端越程』落空**。"
   f"|n|>0.04 全流 {EXTN}/400={EXTRATE*100:.2f}%（理论 "
   f"{THRATE*100:.0f}%）不罕见；P340={P340V}、实际死步噪声={DNOI}"
   f" 均非极端；335~345 窗口极端={WEXT}。真正不寻常的是 "
   f"331~337 七步 {len(CLUST)} 次极端簇：{CLUST}",
   f"(b) 流错位钉定：337/338/339 重选各消耗 rng.uniform(0.4,0.9) "
   "⇒ 实际重放流自 338 步起与纯种子流错位；定点重放按内核同款"
   "消耗逐字对齐，不冒充纯流即实际流",
   f"(c) 判词钉定：**『一步推过 0.7』不成立**。阈={THRD}"
   f"（0.7 是 k1.4 口径）；破阈={BRST}、事件={EVTS}、"
   f"重选后 g={GAFT}（回拉骤弱）、死步噪声={DNOI} 非极端。"
   "337 步 +0.044676 启动首次破阈后 338/339/340 连续 3 步破阈、"
   "S 单调上漂 ⇒ 极端噪声簇启动 + 重选后弱回拉的正反馈，非单步一击",
   f"(c) **v4.52『定量未解释』本轮解释**：{CLK}，与 v4.52"
   "『死亡=第 4 破到达』逐字一致。『为什么恰是 340』由 seed=8 噪声簇"
   "在 337 启动 + 折回预算 3 步耗尽给出，不再是 AR(1) 骨架只定性相容",
   f"(d) 判词钉定：**按 docstring 判据记『越程假说落空』**"
   f"（(b) 字面不成立）⇒ {VERD}。噪声性质判据仍强成立，故不把整轮"
   f"写成『无解释』；悬案保留部分：{UNEXP}",
   "落盘前壳疏漏收口：finding 末行尾逗号致单元素 Tuple（经 S() 会多嵌"
   "一层 list，与 v4.48 嵌套同款后果）⇒ **新族**、非 v4.48/v4.51/v4.52"
   "『多余右方括号』连三次同族的第四次；ast 预演发现、去尾逗号后 "
   "List(13) 复跑，未写主链、无新增链错。三处口径差（阈 0.7 不适用、"
   "定点重放≠纯读数零重放、arena_seed 折算）由诊断行钉明",
   f"三轨全绿={TRACKS}（census↔轨2={T1}、↔轨3={T3}、"
   f"↔已入册={T_ARCH}）；R1 升级继续生效、片段函数体一字未动；"
   f"判别探针(类级替换+坏行必拒)独立进程 PASS={PROBE_PASS}、"
   "类属性已还原；不变性探针登记；片段只 append census 1 行、"
   "anatomy 变形行由壳补",
   "作者错记欠账照挂：v4.46 符号取反、v4.25 k1.0@0.60 错记——"
   f"archived 对账抓出、不回改；判据归一 expect_err 从链上实数读取、"
   f"终核相等={ERRS == EXPECT}；R1 新行递归非字符串键={NONSTR}；"
   "R2 tee -a 留档",
   f"链既有 9 处错误={ERRS}，永久保留、不回改不覆盖",
   "边界：只解剖 14 条 D_steps==340 坐标的定点重放与 Random(8) 噪声流；"
   "零竞技行、不跑流代、不扩表盘、不实例化其它内核、"
   "不改此前接单件/片段；不外推其它 (k,E)/g/seed 组合"],
 "discipline": "只增不删；本行由同一 Ledger 实例 append；finding 禁预填；严格 R1"}
sha2 = led.append(M.S(PREC))
v = verify(MAIN)
print(f"[终核精确化行] sha={sha2}")
print("VERIFY:", json.dumps(v, ensure_ascii=False))

# ================= 报告文件 =================
REP = [
 {"report": "cut340_v453_report", "round": "v4.53 340 噪声越程解剖",
  "main_ledger": MAIN, "lines_start": M.START, "lines_end": v["lines"],
  "errors": v["errors"], "zero_arena_rows": ZERO_ARENA,
  "coords_n": len(CO), "replay_n": len(TR)},
 {"id": "binding", "coords_bound": True, "noise_at_bound": True,
  "traj_at_bound": True, "arena_seed_fold": cont["binding_gap"]["coords"],
  "gauge_gap": cont["gauge"]["thr"],
  "R1_upgrade": cont["R1_upgrade"]["solution"], "judge_norm": EXPECT},
 {"id": "a_coords", "detail": M.S(A),
  "verdict": "14/14 arena_seed=8 ⇒ 340 是噪声的性质（强成立）"},
 {"id": "b_noise", "ext_all_n": EXTN, "ext_all_rate": EXTRATE,
  "theory_rate": THRATE, "P340": P340V, "window_ext": M.S(WEXT),
  "cluster_331_337": M.S(CLUST), "rng_shift": M.S(B["rng_shift"]),
  "verdict": "第~340步罕见极端越程落空；不罕见(19.5%)；真簇在331~337"},
 {"id": "c_death", "detail": M.S(CC),
  "verdict": "一步推过0.7不成立；破阈337-340+预算3；340=337+3"},
 {"id": "d_verdict", "detail": M.S(D),
  "verdict": "越程假说落空、悬案保留；噪声性质判据成立"},
 {"id": "triple_recheck", "all_tracks": ALL_OK,
  "census_vs_track2": T1, "census_vs_track3": T3, "vs_archived": T_ARCH},
 {"id": "shell_oversights", "detail": M.S(SHELL),
  "no_new_chain_err": True},
 {"id": "probes", "discriminator": PROBE_PASS,
  "invariance": M.S(M.probe_invariance()), "wrote_main_chain": False,
  "run_log_pass": RUN_PASS},
 {"id": "R1R2", "nonstr_keys": NONSTR,
  "log": "cut340_v453_run.log (tee -a)", "err_match": ERRS == EXPECT},
 {"id": "final", "a": "14/14 同 seed=8，噪声性质强成立",
  "b": "罕见极端越程落空(19.5%不罕见、340步非极端)",
  "c": "一步推0.7落空；340=首次破阈337+预算3，定量解释达成",
  "d": "越程假说落空、给定rng簇仍悬案", "errors": v["errors"],
  "boundary": "零竞技行、不跑流代、不扩表盘、gen4 不生成"}]
Path(REPORT).write_text(
  "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in REP) + "\n",
  encoding="utf-8")
print(f"[报告] cut340_v453_report.jsonl 写入 {len(REP)} 行")
print("\n=== 主账本末三行 ===")
for l in [x for x in Path(MAIN).read_text(encoding="utf-8").splitlines() if x.strip()][-3:]:
    print(l.strip()[:400])
