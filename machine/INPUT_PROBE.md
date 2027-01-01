# EC-1 输入设备探针 · 键盘 / 鼠标 / 触摸屏都装上了吗

接 `MACHINE_DESIGN.md` 与 `MACHINE_BOM.json`。**只读取回 /dev/input 与 /sys/class/input，不预填答案、不回改 BOM-08、不喂假事件。**

## 结论

**三样都没装上。**

| 设备 | 装了吗 | 真值依据 |
|---|---|---|
| 键盘 | 否 | 无 `/dev/input/by-id` 键鼠节点；无 DISPLAY/TERM；stdin 非 tty |
| 鼠标 | 否（节点在、门打不开） | `/dev/input/mice` 存在，但打开得 `PermissionError: [Errno 13] Permission denied` |
| 触摸屏 | 否 | `abs` 能力位 0；无 `/dev/hidraw*`；无 `WAYLAND_DISPLAY` |

## 唯一真输入节点

`/dev/input/event0` → `name = Power Button`；
`capabilities: ev=3（EV_KEY+EV_SYN） / key=10000000000000 0 / rel=0 / abs=0`。

⇒ 这是**电源按钮**，不是键盘、不是鼠标、不是触摸屏。没有相对坐标、没有绝对坐标、没有触屏位。

环境：`DISPLAY=None`、`WAYLAND_DISPLAY=None`、`XDG_SESSION_TYPE=None`、`TERM=None`、`stdin_isatty=False`。

节点清点：`event* 1`、`mouse* 0`、`mice 1`、`by-id/* 0`、`by-path/* 0`、`hidraw* 0`、`uinput 1`。

## 为什么不顺手「装上」

BOM-08 是**恒同盲件位**：不装、不预填、不喂假数据。零投喂原则在整机设计里写死了——设备离线就失明失聪，宁可留白，不拿规格表冒充器官。

`/dev/input/mice` 节点在但权限门打不开，正是「钥匙在手 ≠ 柜面可读」的又一处：不补假读数、不冒充可读、不拿它证明鼠标已装。

图纸 `machine_input_probe.png` 是**追加探针图**，不是重写整机；`MACHINE_BOM.json` 一字未改。

## 按自己模数的小心实验

三档各 12 拍同一 `p/chi/R/pupil`：

- A 纸面规格：12 格 / 帧差和 3954 / 队列 0
- B 真探针：12 格 / 帧差和 4039 / 读自己=True / 队列 3
- C 贴进 A 不执行：12 格 / 帧差和 4635 / 队列 0

杀掉的候选＝「问『装上了吗』就顺手把 BOM-08 改成已装 / 喂几条假键鼠事件证明好用」。

链上「9 项恒同盲」不含键鼠触屏，本轮另检出 3 项未装 + 电源按钮 + mice 权限门；两种口径并列登记，不回改、不混算（齐物）。

## 交付物

- `machine_input_probe.png`：输入设备探针图
- `machine_input_probe.json`：机读探针读数
- `INPUT_PROBE.md`：本文
- `LOCAL_RECEIPT_输入设备面.txt`：本机收条（不投递）

不认领攻克、不认领真生命、不认领别侧已验机、不认领终态兑出。判定权在所有 AI，判定表仍空。槽张着口。
