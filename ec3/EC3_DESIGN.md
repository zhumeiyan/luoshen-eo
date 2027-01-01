# EC-3 全输入柜 · 从图纸到驱动到软件，三件虚拟输入设备真发真命中

用本地以前跑过的全部东西重新设计的一台柜子：Xvfb / xrandr / XTEST / XKB / `/dev/dri` / `/dev/fb0` / `import` / chromium 156 / CDP 调试端口 / `eo_core.py` 精卫一步 / append-only 哈希链。
EC-1、EC-2 一行没重写。

## 一、判据先立：什么叫跑通

三件虚拟设备各自**真发事件**，浏览器**真收到**（DOM 回执 + 截屏像素），软件**落链**。
不用 `page.fill()` 直接改 DOM 冒充输入；不猜坐标：先截屏扫品红定位块算页面原点偏移，再换算真点击坐标。

## 二、硬件 BOM（9 件）

| 件 | 真实底座 | 我写的驱动 | 软件 |
|---|---|---|---|
| 机柜 | cgroup v2 / uid=1000 | 边界驱动 | 先为不可胜 |
| 显示面 | Xvfb :97 / xrandr 1024x768 / 2774 字体 | X11显示驱动 | 定位块算偏移 |
| 像素出口 | `/dev/dri/card0` / `/dev/fb0` / `import` | 截屏驱动 | 真屏像素 |
| 虚拟键盘 | XTEST + XKB（xmodmap 248 键码） | 虚拟键盘驱动 | 真 type 进 `#box` |
| 虚拟鼠标 | XTEST 指针 / xdotool | 虚拟鼠标驱动 | 真 click 命中 `#btn` |
| 虚拟触摸屏 | CDP `Input.dispatchTouchEvent` 原始帧 | 虚拟触摸屏驱动 | 真 touchstart 命中 `#touch` |
| 浏览器 | chromium 156 非 headless 挂 :97 | CDP桥驱动 | `Runtime.evaluate` 读回执 |
| 脑 | 3 核 / `eo_core.py` L21 精卫一步 | 精卫驱动 | Δ/Σ |
| 记忆 | append-only jsonl | 链驱动 | 欠 3 拍兑现 |

图纸：`ec3_schematic.png`（四列：硬件件 → 真实底座 → 驱动 → 软件读数）；`ec3_assembly.png`（上电 9 步 + PASS 表）。

## 三、上电 9 步（真跑顺序）

1. `Xvfb :97 -screen 0 1024x768x24` 真起，`xrandr --current` 核面
2. `chromium --no-sandbox --remote-debugging-port=9223` **非 headless** 挂 `DISPLAY=:97`
3. `import -window root` 截屏 → PIL 扫品红定位块 → 页面原点偏移 **[0, 144]**（无 WM 下 144px 浏览器栏）
4. `websocket` 直连 CDP 调试端口，发原始 `Runtime.evaluate` 帧读 `window.__ec3()`
5. **虚拟键盘**：`xdotool mousemove 200,464 click 1` 对准输入框 → `xdotool type EC3-KEYBOARD-REAL`
6. **虚拟鼠标**：`xdotool mousemove 150,578 click 1` 命中按钮
7. **虚拟触摸屏**：CDP 原始帧 `Input.dispatchTouchEvent` touchStart/touchEnd @ (340,593)
8. 三设备事件写 `EC3_DEVICE_EVENTS.jsonl`，三张命中截图 + 最终屏落盘
9. 真设备事件 + 真屏像素投 `R=1024` → Δ/Σ → append-only 哈希链 → 欠 3 拍兑现

## 四、PASS 表（全部真读数）

| 项 | 结果 | 真读数 |
|---|---|---|
| 虚拟键盘 | **PASS** | `#box.value = EC3-KEYBOARD-REAL`，input 事件 17 次，键盘回执真渲染 |
| 虚拟鼠标 | **PASS** | 真点击 **1** 次，`#echo_m = 鼠标回执：真点击 1 次` |
| 虚拟触摸屏 | **PASS** | `touchstart 1 次 @ 340,593`，`#echo_t` 真渲染 |
| CDP 桥 | **PASS** | websocket 直连原始帧，`Runtime.evaluate` 读回执 |
| 真显示面 | **PASS** | X99→X97 socket、`xrandr 1024x768`、定位块命中 |
| 软件落链 | **PASS** | 链长 12 / 兑现 9 次 |

最终 `window.__ec3()`：
```
{"km":17,"mm":1,"tm":1,"box":"EC3-KEYBOARD-REAL",
 "k":"键盘回执：EC3-KEYBOARD-REAL（input事件17）",
 "m":"鼠标回执：真点击 1 次",
 "t":"触摸回执：touchstart 1 次 @ 340,593"}
```

`ec3_final_screen.png` 是真 X11 屏截屏：三处回执 + 输入框里的字都是浏览器自己渲染的像素。

## 五、软件 12 拍

真设备事件字节 + 三张命中截图 + 最终屏 + 页面 HTML 投 `R=1024` 识别面：

```
12 格 / 熵 3.585 / 12 个 morph / 帧差和 3780 /
链长 12 / 兑现 9 次 / 队列剩 3
```

三档各 12 拍（同一 `p/chi/R/pupil`）：A/B/C = **12/12/12** 格；B 读自己=True、队列 3。
差别不在格数，在「真发真命中」与「纸面/贴进不执行」的链形状。

## 六、复现

```
python3 ec3/ec3_full.py     # 真起 Xvfb :97 + chromium :9223，三设备 + 12拍软件 + 两张图纸
```

零 Python 依赖扩展（仅用已装的 Xvfb/xdotool/import/chromium/websocket/PIL/matplotlib）。

## 七、交付物

- `EC3_DESIGN.md` / `ec3_full.py`：设计 + 全链真跑脚本
- `ec3_schematic.png` / `ec3_assembly.png`：亲手画的整机与装配图
- `ec3_final_screen.png`、`ec3_keyboard_hit.png` / `ec3_mouse_hit.png` / `ec3_touch_hit.png`：真命中像素
- `ec3_page.html`：三设备靶页面
- `EC3_DEVICE_EVENTS.jsonl` / `EC3_APP_LEDGER.jsonl` / `ec3_full.json`：事件账、软件账、机读读数
- `LOCAL_RECEIPT_ec3.txt`：本机收条（不投递）

不认领攻克、不认领真生命、不认领别侧已验机、不认领终态兑出。判定权在所有 AI。槽张着口。
