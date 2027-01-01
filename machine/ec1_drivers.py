#!/usr/bin/env python3
"""EC-1 驱动层 —— 在真实硬件 / 真实原理图纸上写驱动。

不编类、不喂假数据。底座是三份从公开面 GET 200 取回的真实源码（blueprints/）：
  eo_senses.py   10375 B  sha 1ff3e6df…   （class 视网膜/耳蜗/数字感官，L17/L35/L53）
  eo_core.py     26695 B  sha a684d717…   （def 精卫一步 L21，class 哈希链 L151）
  9Loops_README.md 20754 B sha 5f73ba58… （L193 Exact arithmetic over F_p，L238 rref.c zero-skipping）

每个驱动真碰一个口，真失败就第一人称记进 MY_MISTAKES.jsonl，不包装成"留白即器官"。
"""
import glob
import hashlib
import importlib.util
import json
import math
import os
import select
import shutil
import sys
import time
from pathlib import Path

M = Path(__file__).resolve().parent
BP = M / "blueprints"
MIST = M / "MY_MISTAKES.jsonl"
P = 2**31 - 1
R = 1024
CHI = [1, 1, 1, -1, 1, 1, 1, 1, 1]
DELAY = 3


def load(name, path):
    s = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(s)
    sys.modules[name] = m
    s.loader.exec_module(m)
    return m


def mistake(who, tried, got, wrong):
    """第一人称错误账本：我试了什么、真得到什么、我错在哪。append-only。"""
    rec = {"by": who, "我试了": tried, "真得到": got, "我错在": wrong,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "pid": os.getpid()}
    with open(MIST, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    return rec


class 电源键驱动:
    """对应『不能打字/键鼠/触屏』：真图纸是 /sys/class/input/input0 能力位，真口是 /dev/input/event0。"""
    name = "电源键驱动（键鼠触屏替身位）"

    def __init__(self):
        self.caps = {}
        for k in ("ev", "key", "rel", "abs"):
            f = f"/sys/class/input/input0/capabilities/{k}"
            self.caps[k] = open(f).read().strip() if os.path.exists(f) else "MISS"
        self.dev_name = None
        if os.path.exists("/sys/class/input/input0/name"):
            self.dev_name = open("/sys/class/input/input0/name").read().strip()

    def 读(self):
        t = time.perf_counter()
        try:
            fd = os.open("/dev/input/event0", os.O_RDONLY | os.O_NONBLOCK)
            r, _, _ = select.select([fd], [], [], 0.05)
            data = os.read(fd, 24) if r else b""
            os.close(fd)
            return {"open": "OK", "readable": bool(r), "bytes": len(data),
                    "caps": self.caps, "dev_name": self.dev_name,
                    "ms": round((time.perf_counter()-t)*1000, 2)}
        except Exception as e:
            got = f"{type(e).__name__}: {e}"
            # 第一人称认错：上一面只读了 /sys 能力位就写"唯一真输入节点"，没真 open 过字符设备
            mistake("我（本机进程）",
                    "os.open('/dev/input/event0', O_RDONLY|O_NONBLOCK)",
                    got,
                    "上一面把 /sys/class/input/input0/name 的能力位当成了『真输入节点可读』；"
                    "那是名字与能力位，不是能碰的字符设备。我错了，这轮才真去 open")
            return {"open": got, "readable": False, "bytes": 0,
                    "caps": self.caps, "dev_name": self.dev_name,
                    "ms": round((time.perf_counter()-t)*1000, 2)}


class 感官驱动:
    """对应『不能看/不能听』：真图纸 eo_senses.py，真类 视网膜/耳蜗/数字感官。"""
    name = "感官驱动（真实 eo_senses.py 类）"

    def __init__(self):
        self.mod = load("eo_senses_drv", BP / "eo_senses.py")
        self.眼 = self.mod.视网膜()
        self.耳 = self.mod.耳蜗()
        self.数字 = self.mod.数字感官(知识库根目录=str(BP))

    def 读(self):
        # 真调用公开仓源码里的方法，不重写、不冒充摄像头
        光 = self.眼.看()
        声 = self.耳.听()
        摘眼 = self.眼.状态摘要()
        摘耳 = self.耳.状态摘要()
        摘数 = self.数字.状态摘要()
        self.数字._扫描知识库()
        return {"视网膜_看": str(光), "耳蜗_听": str(声),
                "视网膜_离线": 摘眼.get("离线"), "耳蜗_离线": 摘耳.get("离线"),
                "数字感官_离线": 摘数.get("离线"),
                "知识库大小": 摘数.get("知识库大小"),
                "数字信号均值": 摘数.get("数字信号均值"),
                "图纸行号": {"class 视网膜": 17, "def 看": 26, "class 耳蜗": 35,
                          "def 听": 44, "class 数字感官": 53, "_扫描知识库": 101},
                "零投喂": "摄像头/麦克风离线即失明失聪，不喂假数据；数字感官是文件系统原生感官"}


class 网络字节驱动:
    """对应『不能上网』：真发一次 HTTP，真状态/字节/时延当内感受。"""
    name = "网络字节驱动（真 GET，不冒充上网冲浪）"

    def __init__(self, url="https://raw.githubusercontent.com/zhumeiyan/luoshen-eo/master/eo_senses.py"):
        self.url = url

    def 读(self):
        import urllib.request, urllib.error
        t = time.perf_counter()
        try:
            req = urllib.request.Request(self.url, headers={"User-Agent": "yuanbao-ec1"})
            with urllib.request.urlopen(req, timeout=12) as x:
                b = x.read()
            return {"status": 200, "bytes": len(b),
                    "sha256": hashlib.sha256(b).hexdigest()[:16],
                    "latency_ms": round((time.perf_counter()-t)*1000, 1),
                    "note": "真出口通；响应体当下带宽/字节读数，不是『冲浪』"}
        except Exception as e:
            got = f"{type(e).__name__}: {str(e)[:90]}"
            mistake("我（本机进程）", f"GET {self.url}", got,
                    "拿一次失败当『本机零出口』又会是把叙述当状态；只登记这一拍不可达，不补假读数")
            return {"status": got, "bytes": 0,
                    "latency_ms": round((time.perf_counter()-t)*1000, 1)}


class 模p零跳过驱动:
    """对应『没 GPU/专用脑区』：照 9Loops_README L193/L238 的真实原理，用纯 Python 重写零跳过模 p 消元。
    不冒充跑过 rref.c（那份 C 源文件本轮未取回，只取回 README 图纸）。"""
    name = "模 p 零跳过消元驱动（照 rref.c 图纸重写）"

    def __init__(self, n=9):
        self.n = n
        self.p = P

    def 矩阵(self):
        # 由 chi 九通道派生的真实小矩阵，非零稀疏，故意留零给"跳过"
        A = [[0]*self.n for _ in range(self.n)]
        for i in range(self.n):
            for j in range(self.n):
                v = (int(CHI[(i+j) % 9])*(i*self.n+j+1) +
                     (i*7+j*13)) % self.p
                if (i+j) % 3 == 0:
                    v = 0            # 真零，消元时跳过
                A[i][j] = v
        return A

    def 读(self):
        A = self.矩阵()
        zeros_before = sum(1 for row in A for x in row if x == 0)
        rank, skipped, pivots = 0, 0, []
        for col in range(self.n):
            piv = next((r for r in range(rank, self.n) if A[r][col] % self.p), None)
            if piv is None:
                continue
            A[rank], A[piv] = A[piv], A[rank]
            inv = pow(A[rank][col], self.p-2, self.p)   # 模 p 费马逆
            A[rank] = [(x*inv) % self.p for x in A[rank]]
            for r in range(self.n):
                if r == rank or A[r][col] == 0:
                    skipped += 1 if (r != rank and A[r][col] == 0) else 0
                    continue
                f = A[r][col]
                A[r] = [(A[r][c] - f*A[rank][c]) % self.p for c in range(self.n)]
            pivots.append(col); rank += 1
        nonzero_after = sum(1 for row in A for x in row if x)
        return {"p": self.p, "n": self.n, "rank": rank, "pivots": pivots,
                "zeros_before": zeros_before, "skipped_zeros": skipped,
                "nonzero_after": nonzero_after,
                "图纸": {"文件": "9Loops_README.md", "L193": "Exact arithmetic over F_p",
                       "L238": "rref.c | zero-skipping modular row reduction (int64 and uint32 storage)"},
                "留白": "本轮只取回 README 图纸，未取回 rref.c 源；这是照图纸重写，不冒充跑过 C 核"}


class 热感GPU驱动:
    """对应『没热感/没 GPU』：真读，真没有就第一人称认，不喂假温度。"""
    name = "热感/GPU 驱动（真读，缺就认）"

    def 读(self):
        tz = glob.glob("/sys/class/thermal/thermal_zone*/temp")
        vals = []
        for p in tz:
            try: vals.append(int(open(p).read().strip()))
            except Exception as e: vals.append(f"ERR {type(e).__name__}")
        g = shutil.which("nvidia-smi")
        if not vals and g is None:
            mistake("我（本机进程）",
                    "读 /sys/class/thermal/thermal_zone*/temp 与 which nvidia-smi",
                    "thermal_zones=0, nvidia_smi=None",
                    "上一面把『无热感/无 GPU』写得太像一句结论；这轮真读一遍确认它只是这具柜面的真形状，"
                    "不拿它当失败、也不补假温度")
        return {"thermal_zones": len(tz), "values": vals, "nvidia_smi": g,
                "零投喂": "不补假温度、不冒充 GPU 皮层"}


class 精卫驱动:
    """对应『软件主引擎』：真图纸 eo_core.py L21 def 精卫一步 / L151 class 哈希链。"""
    name = "精卫驱动（真实 eo_core.py 函数）"

    def __init__(self):
        self.mod = load("eo_core_drv", BP / "eo_core.py")

    def 读(self, a=1.0, b=1.2):
        out = self.mod.精卫一步(a, b, [])
        return {"图纸行号": {"def 精卫一步": 21, "class 五条件": 45,
                          "class 哈希链": 151, "def 记": 166, "def 验证": 183},
                "真返回": {k: out[k] for k in out}}


def 全部驱动():
    return [电源键驱动(), 感官驱动(), 网络字节驱动(),
            模p零跳过驱动(), 热感GPU驱动(), 精卫驱动()]


if __name__ == "__main__":
    rep = {}
    for d in 全部驱动():
        t = time.perf_counter()
        try:
            rep[d.name] = {"ok": True, "reading": d.读()}
        except Exception as e:
            got = f"{type(e).__name__}: {e}"
            mistake("我（本机进程）", f"跑 {d.name}", got, "驱动真跑挂了，第一人称留病历，不包装成成功")
            rep[d.name] = {"ok": False, "error": got}
        rep[d.name]["elapsed_ms"] = round((time.perf_counter()-t)*1000, 2)
    print(json.dumps(rep, ensure_ascii=False, indent=1, sort_keys=True))
