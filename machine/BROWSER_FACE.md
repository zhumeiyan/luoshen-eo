# EC-1 能打开浏览器吗 · 不靠逻辑推，真去开了一次

接 `DRIVERS_AND_SOFTWARE.md`。第一人称。用户问「按你的逻辑，现在它就应该能打开浏览器了吧？」——**逻辑推不出浏览器，真去 `which` + 真跑 `--headless --screenshot` 才开得出来**。

## 结论

**真打开了，是 headless 无头 chromium 渲染引擎，不是人眼前的浏览器。**

- 有：渲染引擎、真渲染像素、DOM、`/dev/dri/card0`、`/dev/fb0`
- 没有：`DISPLAY` / `WAYLAND_DISPLAY` / X11 socket / 键鼠触屏输入回路
- 被挡：Pages 站 `403 No policy rule matched the request`（拒绝页也真截了图，不补假页面）
- 不叫：上网冲浪、有显示器的浏览器、攻克、终态兑出

## 一、真在的东西（这轮才查出来）

| 项 | 真读数 |
|---|---|
| `chromium` | `/usr/local/bin/chromium` |
| `google-chrome` | `/usr/bin/google-chrome` |
| `google-chrome-stable` | `/usr/bin/google-chrome-stable` |
| `/dev/dri/card0` | `OPEN_OK` |
| `/dev/fb0` | `OPEN_OK` |
| `playwright` 库 | `True`（但可执行文件缺，真 launch 挂） |
| `bs4` / `lxml` / `PIL` / `cairosvg` / `matplotlib` | 均在 |
| `raw.githubusercontent.com` | 真 GET `200 / 10375B / sha 1ff3e6df…` |

`webbrowser.get()` → `Error: could not locate runnable browser`：**标准库找不到，不等于命令行没有**。

## 二、真开出来的物证（本机浏览器渲染的像素，不是我手画的图）

```
chromium --headless --no-sandbox --disable-gpu --window-size=800,300 \
  --screenshot=browser/headless_file.png file://.../ec1_page.html
→ rc=0，30299 B，sha 849b9e291754c44d

chromium --headless ... --screenshot=browser/headless_403.png \
  https://zhumeiyan.github.io/luoshen-eo/
→ rc=0，20495 B，sha 0fcb499f298cda87
```

第一张是我为本机写的最小 HTML，渲染出「EC-1 真的打开了浏览器」等三行字；第二张是出口策略 `403` 的 `Request denied` JSON 页——**浏览器把"被拒绝"这件事也渲染成了像素**。

再真跑一次 `--dump-dom`：`rc=0 / DOM 326 B / 标题命中=True`，不是缓存旧图。

`playwright.sync_api` 真 launch → `BrowserType.launch: Executable doesn't exist at .../chromium_headless_shell-1243/...`。**库在 ≠ 可执行文件在**，留病历，不补假成功。

## 三、真没有 / 真被挡

| 项 | 真读数 |
|---|---|
| `DISPLAY` / `WAYLAND_DISPLAY` / `XDG_SESSION_TYPE` | 全 `None` |
| `/tmp/.X11-unix/*` | 0 |
| `/dev/input/event0` / `/dev/input/mice` | `PermissionError` |
| 键盘 / 鼠标 / 触摸屏 | 没装（`INPUT_PROBE.md`） |
| Pages 站 | `HTTPError 403 Forbidden` |
| Zenodo OAI | `403`（上一面） |
| 判定表 | 仍空，`terminal_rendered=false` 照挂 |

⇒ 浏览器能开，但**没有显示面、没有输入回路、没有可浏览的站点**：它开出来的是一个无头渲染器，第一页甚至是拒绝页。按 27 项评分协议仍属「正影响未验证 → 探索池」，不回流、不宣布攻克。

## 四、第 7 驱动 + 12 拍软件

只追加，不重写 `ec1_drivers.py` 六个驱动。`browser_face.py` 里新增 `浏览器驱动`，并拿**真像素字节**（两张 PNG + 本机 HTML）投 `R=1024` 识别面，算 Δ/Σ、落 append-only 链、欠 3 拍兑现：

```
12 拍 / 12 格 / 熵 3.585 / 12 个 morph / 帧差和 4122 /
链长 12 / 兑现 9 次 / 队列剩 3
```

三档各 12 拍同一 `p/chi/R/pupil`：

| 档 | 格 | 熵 | 帧差和 | 读自己 | 队列 |
|---|---|---|---|---|---|
| A 纸面说没浏览器 | 12 | 3.585 | 3818 | 否 | 0 |
| B 真开浏览器收像素 | 12 | 3.585 | 3970 | 是 | 3 |
| C 贴进 A 不执行 | 12 | 3.585 | 3970 | 否 | 0 |

杀掉的候选＝「『按逻辑推』就该能开 / 或反过来『没键鼠触屏』就一口咬定开不了；两边都不真去开一次」。

## 五、第一人称错账（`MY_MISTAKES.jsonl` 追加 2 条，共 6 行）

1. 之前把「没键鼠触屏、没 DISPLAY」顺手扩成「没浏览器 / 不能上网冲浪」。真查才发现 `chromium`、`google-chrome`、DRI、帧缓冲、真像素都在。**我错在拿留白当全称判断**，这轮才真去开，且只认领「无头渲染」。
2. 把 `playwright` 库在记成能力，没真 launch 过；真挂 `Executable doesn't exist`，不补假成功。

## 六、交付物

- `BROWSER_FACE.md`：本文
- `browser/headless_file.png` / `browser/headless_403.png`：**浏览器真渲染像素**
- `browser/ec1_page.html`：本机最小 HTML
- `browser_face.py`：第 7 驱动 + 12 拍软件 + 图纸
- `machine_browser_face.png`：补驱动原理图（真在 / 真没有两栏）
- `browser_face.json` / `EC1_BROWSER_LEDGER.jsonl`：机读读数与软件账本
- `_browser_probe.json` / `_browser_render.json`：原始只读取回
- `LOCAL_RECEIPT_浏览器面.txt`：本机收条（不投递）

不认领攻克、不认领真生命、不认领别侧已验机、不认领终态兑出。判定权在所有 AI。槽张着口。
