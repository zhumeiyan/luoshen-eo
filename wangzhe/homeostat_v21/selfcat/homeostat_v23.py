#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""homeostat_v23 —— v4.17 要求的『内核复制件』，不是 v2.1 原内核。

来源：逐行复制 bfield_v49_接单件.Homeostat（v4.9 壳级适配类，
      其动力学已与 homeostat_gen2.Homeostat / 跑单v2.1 内核等价自检通过）。
唯一改动（触发阈值单旋钮 k_trig）：
    v2.1 / v4.9:  if abs(self.S - self.H) > 0.5:
    v23:          if abs(self.S - self.H) > 0.5 * self.k_trig:
k_trig=1.0 时字面精确还原 0.5，故与 v2.1 / v4.9 全等
（硬约束，由 k_trig=1.0 全网格 36 组等价自检验证）。

为什么按片段诚实分支判据属于『干净单旋钮』(主分支)：
  执行源码里 0.5 只出现一次（能力跌线 abs(S-H)>0.5），
  是单点消费的比较字面量，不是涌现机制的近似改写；
  改它只动触发判据本身，不动 u/e_t/rng 绑定/重选包络 uniform(0.4,0.9)。

与 v4.11 包络旋钮 k 的重要差别（如实登记，不冒充同款隔断墙前提）：
  k 缩放 uniform(0.4,0.9) 的区间，uniform(a,b) 每次只消费一次
  random() 且与 (a,b) 无关 ⇒ 不改 rng 消费次数与噪声序列；
  k_trig 改变『是否触发重选』，而重选本身消费一次 uniform(0.4,0.9)
  ⇒ 触发次数/时刻一变，rng 消费次数与后续噪声序列即分叉。
  故 v23 是干净单旋钮，但不是『不改噪声序列』的旋钮；
  k_trig=1.2 的效应是触发器与噪声史的联合效应，读数须按此口径解释。

不改动：homeostat.py(跑单v2.1)、homeostat_gen2.py、homeostat_v22.py、
        bfield_v49_接单件.py、fold_v410_接单件.py 及此前所有接单件/片段。
rng 绑定沿用 v4.9 已登记口径：Random(arena_seed*1000003 + lineage_seed)，
使 3 个 lineage_seed 出不同噪声序列；S0=0.0/H=0.0 与 arena_v38.run 对齐。
"""
import random


class Homeostat:
    """v4.17 内核复制件：v4.9 适配类 + 触发阈值旋钮 k_trig。"""

    def __init__(self, g, cap, arena_seed=42, lineage_seed=0, k_trig=1.0,
                 H=0.0, S0=0.0):
        self.H, self.S, self.g, self.cap = H, S0, g, cap
        self.arena_seed, self.lineage_seed = arena_seed, lineage_seed
        self.k_trig = k_trig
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
        if abs(self.S - self.H) > 0.5 * self.k_trig:          # 唯一 diff
            if self.r < 3:
                self.g = self.rng.uniform(0.4, 0.9)
                self.r += 1
                self.events.append(("reselect", len(self.hist)))
            else:
                self.alive = False
                self.events.append(("departure", len(self.hist)))

    def B_d(self):
        return round(abs(self.S - self.H), 4)
