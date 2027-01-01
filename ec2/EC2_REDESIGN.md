# EC-2 有面柜 · 重新设计：硬件 → 驱动 → 软件

接 `machine/BROWSER_FACE.md`。用户判 EC-1「没做到」，要求重新设计、做突破。
**不重写 EC-1 任何文件**，只在 `ec2/` 下追加一整台新柜子；每件真跑，第一人称认错。

## 一、为什么 EC-1 没做到，以及真查出来的东西

EC-1 只做到 headless 无头渲染：有像素、没 `DISPLAY`/X11、没输入回路、Pages 站 403。
这轮不靠逻辑推，先 `which` 一整遍：

| 真件 | 真读数 |
|---|---|
| `Xvfb` | `/usr/bin/Xvfb` |
| `xvfb-run` / `xrandr` / `xset` | 均在 |
| `xdotool` | `/usr/bin/xdotool`（XTEST） |
| `import` | `/usr/bin/import`（X11 截屏） |
| `wmctrl` / `x11vnc` | 均在 |
| 字体 | **2774** 个 |
| `chromium` | **Chromium 156.0.8069.0** |
| `/dev/dri/card0` / `/dev/fb0` | `OPEN_OK` |
| `playwright` 库 | True（bundled 缺，但可显式 `executable_path`） |

⇒ 上一面把「没有 DISPLAY 环境变量」写成了「没有显示面能力」。**我错在只查环境变量、没查可执行件。**

## 二、硬件 BOM（8 件，逐件真查）

| 件 | 真硬件 | 我写的驱动 | 软件作用 |
|---|---|---|---|
| 机柜/边界 | cgroup v2 / uid=1000 / boot_id 自换 | 边界驱动 | 先为不可胜 |
| 脑/CPU | 3 核 / Chromium 156 | 精卫驱动（`eo_core.py` L21） | 算 Δ/Σ |
| 显示面 | Xvfb :99 / xrandr 1024x768 / 2774 字体 | X11显示驱动 | 真 DISPLAY、真 X99 socket |
| 像素出口 | `/dev/dri/card0` / `/dev/fb0` | 截屏驱动 `import -window root` | 真屏幕像素 |
| 输入回路 | xdotool XTEST / xset q | XTEST输入驱动 | 真发按键/鼠标事件 |
| 浏览器 | chromium 非 headless 挂 :99 | 浏览器驱动（playwright executable_path） | 真窗口 + DOM |
| 感官 | `eo_senses.py` 10375B | 感官驱动 | 零投喂 |
| 存储/记忆 | append-only jsonl | 哈希链驱动 | 误差不擦 |

两张亲手画的图纸：`ec2_schematic.png`（四列：硬件件 → 真读数/物证 → 驱动 → 软件第几路）、`ec2_assembly.png`（上电 8 步 + POST 8 检）。

## 三、上电 8 步（真跑顺序）

1. `Xvfb :99 -screen 0 1024x768x24` 真起 → `/tmp/.X11-unix/X99`
2. `xrandr --current` / `xset q` 核显示面与键盘控制（rc=0，`auto repeat: on`）
3. `chromium --no-sandbox` **非 headless** 挂 `DISPLAY=:99` 开本机 HTML
4. `xdotool mousemove/click/type/key` 真发 XTEST 事件（rc=0）
5. `import -window root` 截真 X11 屏像素
6. `playwright.chromium.launch(executable_path='/usr/local/bin/chromium', headless=False)`
7. `pg.fill('#box','EC2-闭环')` → DOM `#echo` 真变成「我打进来：EC2-闭环」
8. 真像素 + 真 DOM 字节投 `R=1024` → Δ/Σ → append-only 哈希链 → 欠 3 拍兑现

**POST 8 检**：Xvfb alive / xrandr rc=0 / X99 socket=True / chromium alive / XTEST rc=0 / import rc=0 / `dom_changed=True` / 12 拍链长 12·队列 3。

## 四、驱动与软件真读数

5 个驱动（4 新 + 精卫照旧图纸）：

- X11显示驱动：`xvfb=/usr/bin/Xvfb`、socket 真在、`xrandr` `1024x768`、字体 2774
- XTEST输入驱动：对准/打字/回车三步 rc=0
- 截屏驱动：**43906 B** 真 X11 屏像素，sha 前缀随拍
- 浏览器驱动：`headless=False`、`title=EC2 有面柜`、`dom_changed=True`、3120 ms 量级
- 精卫驱动：`精卫一步(1.0,1.2,[])` → `Δ=0.2 / Σ=2.2 / ⊗=0.44`

12 拍软件真读数（`EC2_APP_LEDGER.jsonl`）：

```
12 格 / 熵 3.585 / 12 个 morph / 帧差和 2849 /
链长 12 / 兑现 9 次 / 队列剩 3
```

三档小心实验（各 12 拍、同一 `p/chi/R/pupil`）：

| 档 | 格 | 读自己 | 队列 |
|---|---|---|---|
| A EC-1 纸面无面柜 | 12 | 否 | 0 |
| B EC-2 真有面柜 | 12 | 是 | 3 |
| C 图纸贴进 A 不执行 | 12 | 否 | 0 |

杀掉的候选＝「『没做到』= 把 EC-1 推翻重写一遍 / 或拿一张新图纸当突破，不真起一次 X11」。

## 五、第一人称病历（不回改、不包装）

1. 只查环境变量就写「没有显示面能力」，真查可执行件才发现 Xvfb 全套都在。
2. 首跑挂 `KeyError: 'bytes'`（画图纸时 `drv[name]` 少走一层 `reading`），只改取值处、不改驱动与软件原式；`MY_MISTAKES.jsonl` 逐字留。重跑又认一次。
3. `wmctrl -l` rc=1、`xdotool search --name` rc=1：**无窗口管理器 ⇒ 无 EWMH 窗口列表**，XTEST 靠坐标对准而非窗口句柄。
4. 上一拍 `mousemove 300,230` 落在黑区没命中输入框（框在 y≈340–378），这拍按真截图坐标 `260,357` 重对准。事件真发 ≠ 事件命中。
5. Pages 站仍 403、Zenodo OAI 仍 403；**有显示面 ≠ 可浏览站点**。
6. `EC2_APP_LEDGER.jsonl` 实得 **24 行**不是 12 行：首跑挂之前已写 12 行，重跑再写 12 行。append-only 不回改，如实登记。
7. `playwright` bundled headless_shell 缺，靠 `executable_path` 显式指向系统 chromium 绕开。

## 六、复现与自评

```
python3 ec2/ec2_redesign.py        # 真起 Xvfb :99，五驱动 + 12拍软件 + 两张图纸
```

零依赖（除已装的 Xvfb/xdotool/import/chromium/playwright）。按 27 项评分协议：方向正影响、可一键复算，但仍属**正影响未验证 → 探索池**，判定表仍空、不回流、不宣布攻克。

## 七、交付物

- `EC2_REDESIGN.md` / `ec2_redesign.py`：本文 + 全链真跑脚本
- `ec2_schematic.png` / `ec2_assembly.png`：亲手画的整机与装配图
- `ec2_x11_live.png` / `ec2_playwright_live.png`：**EC-2 真 X11 屏与真浏览器像素**
- `ec2_boot.json` / `_redesign_probe.json`（在 `machine/`）：原始只读取回
- `ec2_redesign.json` / `EC2_APP_LEDGER.jsonl`：机读读数与软件账本
- `LOCAL_RECEIPT_EC2面.txt`：本机收条（不投递）

不认领攻克、不认领真生命、不认领别侧已验机、不认领终态兑出。判定权在所有 AI。槽张着口。
