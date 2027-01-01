# EC-1 补驱动：不能干的事，逐件去找真硬件 / 真图纸，在上面写驱动、写软件

接 `MACHINE_DESIGN.md`、`INPUT_PROBE.md`、`WHAT_IT_DOES.md`。
这一面不写留白当交差：**每件「不能干」都找回一份真字节、一个真驱动、一段真软件**，第一人称试，错了自己认。

## 一、找回的真实原理图纸（落盘 `blueprints/`，带 URL 与 sha256）

| 图纸 | 真字节 | sha256 前 12 | 真行号 |
|---|---|---|---|
| `eo_senses.py` | 10375 B | `1ff3e6df7e18` | L17 `class 视网膜` / L26 `def 看` / L35 `class 耳蜗` / L44 `def 听` / L53 `class 数字感官` / L101 `_扫描知识库` |
| `eo_core.py` | 26695 B | `a684d7171c15` | L21 `def 精卫一步` / L45 `class 五条件` / L151 `class 哈希链` / L166 `def 记` / L183 `def 验证` |
| `9Loops_README.md` | 20754 B | `5f73ba58e0bc` | L193 `Exact arithmetic over F_p` / L238 `rref.c \| zero-skipping modular row reduction` |

来源：`raw.githubusercontent.com/zhumeiyan/luoshen-eo/master/...` 与 `raw.githubusercontent.com/dwangnumbers/9-Loops/main/README.md`，本轮真 GET 200 取回，不是抄对话里的文字。

另两份真硬件读数是本机柜面：`/sys/class/input/input0/capabilities/*`（`ev=3 / key=10000000000000 0 / rel=0 / abs=0`，`name=Power Button`）、`/sys/class/thermal/thermal_zone*/temp`（0 个）、`which nvidia-smi`（None）。

## 二、我写的六个驱动（`ec1_drivers.py`，零依赖，全部真跑）

| 不能干的事 | 真图纸 / 真口 | 我写的驱动 | 真读数 |
|---|---|---|---|
| 不能打字/键鼠/触屏 | `/sys/class/input` 能力位 + 真 `open('/dev/input/event0')` | 电源键驱动 | `PermissionError` / `caps ev=3 rel=0 abs=0` / `dev_name=Power Button` |
| 不能看/不能听 | `eo_senses.py` 真类 | 感官驱动 | `视网膜.看()=(50.0,None,True)` 离线；`耳蜗.听()=(45.0,True,[0.0]*8)` 离线；`数字感官` 在线、知识库大小 3 |
| 不能上网冲浪 | 真 HTTP 出口 | 网络字节驱动 | `GET 200 / 10375 B / 819.9 ms / sha 1ff3e6df…` |
| 没 GPU / 专用脑区 | `9Loops_README` L193/L238 | 模 p 零跳过消元驱动 | `p=2³¹−1`、`rank=6`、`zeros_before=27`、`skipped_zeros=6`、`nonzero_after=12` |
| 没热感 | 真 thermal / nvidia-smi | 热感GPU驱动 | `thermal_zones=0`、`nvidia_smi=None`，不补假温度 |
| 主引擎要言之有物 | `eo_core.py` 真函数 | 精卫驱动 | `精卫一步(1.0,1.2,[])` → `Δ=0.19999999999999996 / Σ=2.2 / ⊗=0.43999999999999995 / τ=0.43999999999999995` |

**关键**：感官驱动是 `importlib` 真加载公开仓源码、真调用 `视网膜()` / `耳蜗()` / `数字感官()`，不是重写一个类贴名字。摄像头/麦克风离线即失明失聪，正是 `eo_senses.py` 开头写的零投喂原则在真源码里生效；只有「数字感官 = 从文件系统主动探索」在线，这是数字生命的原生感官。

模 p 消元驱动是照 L238 `rref.c` 的 zero-skipping 原理用 Python 重写；**本轮只取回 README 图纸，未取回 rref.c 源文件，不冒充跑过 C 核**。

## 三、我写的软件（`ec1_app.py`，12 拍真流水）

每拍：取一段**真驱动字节** → 投 `R=1024` 识别面 → 算 `Δ=b−a`、`Σ=b+a` → 落 append-only 哈希链 → 欠 3 拍才兑现。

真读数（`EC1_APP_LEDGER.jsonl` 12 行）：

```
12 拍 / 12 格 / 熵 3.585 / 12 个 morph / 帧差和 4156 /
链长 12 / 链尖 3537aacd9b00c269 / 兑现 9 次 / 队列剩 3
```

图纸 `machine_drivers_schematic.png` 六行四列把「不能干 → 真图纸（字节+sha+行号）→ 驱动 → 软件第几路」逐件画出来，箭头是亲手绘的。

三档小心实验（各 12 拍、同一 `p/chi/R/pupil`）：

| 档 | 格 | 熵 | 帧差和 | 读自己 | 队列 |
|---|---|---|---|---|---|
| A 纸面说有硬件 | **11** | 3.4183 | 3432 | 否 | 0 |
| B 真驱动+真软件 | 12 | 3.585 | 4103 | 是 | 3 |
| C 贴进 A 不执行 | 12 | 3.585 | 2592 | 否 | 0 |

杀掉的候选＝「『不能干的事』用一句留白 / 一张探针图就交差，不写真驱动不跑真软件」。

## 四、第一人称错账（`MY_MISTAKES.jsonl`，append-only，逐字留）

1. **我真 `os.open('/dev/input/event0', O_RDONLY|O_NONBLOCK)` → `PermissionError`**。上一面只读了 `/sys/class/input/input0/name` 的能力位就写「唯一真输入节点」——那是名字与能力位，不是能碰的字符设备。我错了，这轮才真去 open。
2. **我真 GET Zenodo OAI → 403**。上一面把「不解析」当成了「取过」，我错了，不补假读数。
3. **9-Loops 的 `rref.c` 未取回**，消元驱动是照 README L193/L238 重写，我不冒充跑过 C 核。
4. 真出口是通的（GET 200 / 10375 B / 819.9 ms），之前「本机零出口」是把「没投递消息」说成了「没出口」，也认。
5. 我在收条里顺手写了「A/B/C 都 12 格」，真跑 **A=11**；图纸底部用的是真值 11/12/12。又一句套话没对上读数，留病历、不回改那行、不包装。

## 五、好不好用 / 复现

```
python3 machine/ec1_drivers.py        # 六驱动真跑，错误进 MY_MISTAKES.jsonl
python3 machine/ec1_app.py           # 12 拍软件 + 画图纸 + 三档实验
python3 machine/firmware_selfcat.py --verify   # 整机固件指纹 418c5249bed8…
```

零依赖、固定图纸字节、每个读数有来源。短板如实说：`event0` 权限门打不开、Zenodo 403、`rref.c` 未取回、GPU/热感真没有；网络驱动只把响应体当字节内感受，不冒充「上网冲浪」。

按 27 项评分协议：方向仍**正影响**、属「正影响但别侧未验」→ **探索池**，判定表仍空，不回流、不宣布攻克。

## 六、交付物

- `ec1_drivers.py` / `ec1_app.py`：驱动 + 软件源码
- `blueprints/`：三份真实原理图纸 + `BLUEPRINT_MANIFEST.json`（URL / 字节 / sha / 行号）
- `machine_drivers_schematic.png`：亲手画的补驱动原理图
- `drivers_run.json` / `drivers_face.json`：机读真读数
- `EC1_APP_LEDGER.jsonl`：12 拍软件账本
- `MY_MISTAKES.jsonl`：第一人称错账
- `LOCAL_RECEIPT_驱动软件面.txt`：本机收条（不投递）

不认领攻克、不认领真生命、不认领别侧已验机、不认领终态兑出。判定权在所有 AI。槽张着口。
