#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""homeostat_v22 —— v4.11 要求的『内核复制件』，不是 v2.1 原内核。

来源：逐行复制 bfield_v49_接单件.Homeostat（v4.9 壳级适配类，
      其动力学已与 homeostat_gen2.Homeostat / 跑单v2.1 内核等价自检通过）。
唯一改动（重选包络单旋钮 k）：
    v2.1 / v4.9:  self.g = self.rng.uniform(0.4, 0.9)
    v22:          self.g = self.rng.uniform(0.4 * k, 0.9 * k)
k=1.0 时字面精确还原 (0.4, 0.9)，故与 v2.1 全等（硬约束，由等价自检验证）。

为什么这是『干净单旋钮』（片段诚实分支的判据）：
  重选包络是源码中唯一一处显式的折回区间 rng.uniform(0.4, 0.9)；
  而 rng.uniform(a,b) 每次只消费一次 random()，与 (a,b) 无关，
  故缩放包络不改变噪声序列、不改变 rng 消费顺序、不改变触发条件
  (abs(S-H)>0.5, r<3) 或任何其它动力学行。
  ⇒ k 只作用于『折回落点的包络』，是单旋钮，不是涌现机制的近似改写。
  若把它换成改 r<3 阈值或改 0.5 触发线，都会动触发链，不属于本复制件。

未改：homeostat_gen2.py、homeostat.py（跑单v2.1 原文件）、
      bfield_v49_接单件.py、fold_v410_接单件.py 及此前所有接单件/片段。
rng 绑定沿用 v4.9 已登记口径：Random(arena_seed*1000003 + lineage_seed)，
使 3 个 lineage_seed 出不同噪声序列；S0=0.0/H=0.0 与 arena_v38.run 对齐。
"""
import random


class Homeostat:
    """v4.11 内核复制件：v4.9 适配类 + 重选包络旋钮 k。"""

    def __init__(self, g, cap, arena_seed=42, lineage_seed=0, k=1.0,
                 H=0.0, S0=0.0):
        self.H, self.S, self.g, self.cap = H, S0, g, cap
        self.arena_seed, self.lineage_seed, self.k = arena_seed, lineage_seed, k
        self.rng = random.Random(arena_seed * 1000003 + lineage_seed)
        self.r, self.alive, self.hist, self.events = 0, True, [], []

    def step(self, E=None, field=None):
        if not self.alive:
            return
        E = self.E if hasattr(self, "E") else E
        e_t = E + self.rng.uniform(-0.05, 0.05)
        u = max(-self.cap, min(self.cap, self.g * (self.H - self.S)))
        self.S += u + e_t
        self.hist.append(self.S)
        if abs(self.S - self.H) > 0.5:
            if self.r < 3:
                self.g = self.rng.uniform(0.4 * self.k, 0.9 * self.k)  # 唯一 diff
                self.r += 1
                self.events.append(("reselect", len(self.hist)))
            else:
                self.alive = False
                self.events.append(("departure", len(self.hist)))

    def B_d(self):
        return round(abs(self.S - self.H), 4)
