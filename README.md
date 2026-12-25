# 液态战争重制版 · Liquid Wars OS

[安装与更新 · Download](https://www.haoke.org/software/f2a585b84fbf5b85)　·　[2.20.1 源码附件 · Source assets](https://github.com/zh1414319052-lgtm/liquid-wars-android-haoke/releases/tag/v2.20.1)　·　[编译指南 · Build](BUILDING.md)　·　[更新记录 · Changelog](CHANGELOG.md)

**Android 2.20.1 / 99** · 2026-12-25 · 液态战争重制版 / Liquid Wars OS。安卓 8.0 起，支持 arm64-v8a、armeabi-v7a、x86_64 和 x86，需 OpenGL ES 3.0。发行模块为 `fjordLite`，沿用原发布证书和包名 `com.xenris.liquidwarsos.haoke`，已装同签名旧版可直接覆盖升级并保留存档。Windows 仍为 2.16。

50 张 3D 战场全部在 Blender 里重做。场地是原来的 3 倍大，每张外形不同，1 倍视图一屏看到约三分之一。粒子可以沿坡道走上高台。黑洞持续 8 秒。「缩放」按钮点一下换一档倍率，任何倍率下都能多指分兵。50 张图一览见[地图目录](docs/game/shoals/地图.md)，重做方法见[制作指南](docs/game/shoals/制作.md)。

首页保留 3D 混战、原版 3D 远征、据点争夺和两张经典 2D。支持单机、局域网和蓝牙对战。仅主菜单前台检查签名版本信息，可在 **对战设置 → 关于与更新** 查看许可和手动检查。

## 从 GitHub 获取完整源码

本版基于 [Liquid Wars OS](https://github.com/xenris/liquid-wars-android)，是非官方修改版，按 GPL-3.0-or-later 分发。克隆 `v2.20.1` 标签或解压对应的 GitHub 源码包，在项目根目录运行 `python3 tools/restore_android.py` 补齐安卓编译所需的 `fjord.pck`。加 `--editor` 同时还原 Godot 工程的贴图与模型，加 `--all` 再还原 50 张地图的 Blender 场景。脚本逐项校验 SHA-256，已有的不同版本文件会得到保留。

2.18.2 及以前的平面版地图、逐图生成数据和参考图，仍在 [v2.18.2](https://github.com/zh1414319052-lgtm/liquid-wars-android-haoke/releases/tag/v2.18.2) 的标签与附件里。

## 和朋友联机

双方都要安装 2.20.0 或 2.20.1，这两版可以互相同房，与 2.19.1 及更早版本不能同房。需要混战的玩家在首页选择同一种联机方式。首页选择的地图、阵营数、对局时间和机关设置由房主带入房间，加入者自动跟随。

- **局域网联机** 连接同一 Wi-Fi。房主点创建房间，客机点击附近的房间。没有发现房间时，可手动输入房主屏幕上显示的局域网 IP。
- **蓝牙联机** 允许附近设备权限，创建蓝牙房间。其他设备查找并选择房主，按系统提示配对。已配对时可刷新配对列表。可同时连接的手机数取决于硬件。
- **新版 3D** 选择 2 至 6 方。至少两人，客机准备后房主开始，空位由电脑补齐。联机菜单不暂停时间。客机中途退出时电脑接手，房主离开会关闭对局。
- **经典联机** 可从联机页切换，或由经典大厅进入。Wi-Fi 最多 6 人，经典蓝牙为双人。可选经典吞噬或据点争夺。保留单机游戏的独立设置和原有数据。

## 开始一局

- 安装发行 APK 后打开游戏，选择地图和 2 至 6 方，点 **开始混战**。拖动引导液体，围住对手转化粒子。小地图可以远距离下令。点「缩放」换一档倍率（4×、2×、1×），按住左右滑可以细调。右上切到全图，再点可回到本局倍率。
- 战场上同时放 2 至 10 根手指，全军平均分成几路，各跟一根手指走，任何倍率下都能用。手指要一根接一根按下，隔约 0.2 秒，三根同时落下会触发部分手机的截屏手势。
- 粒子沿坡道走上高台，崖壁翻不过去。上坡慢、下坡快。低处咬高处时，每四次有一次落空。
- 密集接触时电弧会向相邻对手传递。一般最多 4 跳，在第 50 图使用过载电芯后最多 8 跳。换方向断开连接，能阻止对方继续传导。胜负取决于剩余兵力。无限时要消灭全部对手。
- 吞下主动道具会给右下角的槽充能。点亮起的图标施放冻结、净化、黑洞或半数蒸发。在 **道具图鉴** 可以逐个练习。四个主动技还可以慢放、拖动时间轴或隐藏界面观看。
- 限时道具的基础持续时间为 **5 秒**。黑洞先点图标，再点选或拖到落点松手。选点时可取消，红色无效点不扣次数。黑洞持续 **8 秒**，预警计入在内。瞬发效果、技能冷却、补给刷新和对局计时各自独立。
- 3D 混战中从按钮区开始拖动也能指挥粒子。按钮下有己方粒子时，轻点用于指挥，按住约 0.2 秒再松开才操作按钮。
- 每张图有各自的道具和陷阱。选图时能翻卡看提示，暂停可查看本图用法。对战设置里可分别开关经典道具和地图机制。
- 点 **3D 远征** 选择 2 至 10 席与电脑难度。每席初始 1,000 颗。可切换擒王、地形与风暴、迷雾、开局基因，按原版轮次侦察和结算。
- 点 **据点争夺** 使用原版 59 张地图。占点产兵，先积 180 分或消灭敌军即可获胜。选图独立于新版 3D 混战。
- 点 **经典 2D** 进入紫晶洞盆或枝珊瑚海。保留旧版的游戏视角、触控和规则。
- [构建与测试](BUILDING.md) · [地图目录](docs/game/shoals/地图.md) · [验证报告](docs/game/shoals/验证.md) · [制作指南](docs/game/shoals/制作.md) · [来源与许可](THIRD_PARTY.md) · [GPL](LICENSE)

## Android release

Version 2.20.1 brings 50 rebuilt 3D arenas. Each one is three times the previous area and has its own outline, with terraces your liquid can climb by ramp. Pick an arena and two to six factions, then drag to steer. Surround opponents to convert their drops. Put two to ten fingers on the field to split the army evenly at any zoom level. Tap the zoom button to step through 4×, 2× and 1×, or hold it and slide for fine control. Collect 23 power-ups, use four active abilities and choose where the black hole lands. It lasts eight seconds. The original Expedition (2–10 seats), Conquest (59 maps, 180 points or elimination) and classic 2D maps 48 and 40 remain available.

Play against the computer or over LAN or Bluetooth. Every device needs 2.20.0 or 2.20.1. These two versions can share a room, older versions cannot join. Classic rooms and 3D rooms are separate. In 3D, guests tap Ready before the host starts the match. Two-phone LAN and Bluetooth sessions have not been play-tested on this release.

From a fresh `v2.20.1` checkout run `python3 tools/restore_android.py` to download the Godot 4.7.2 pack. Use `--all` for the complete source assets. Build with JDK 21, Android SDK 35 and NDK 28.2.13676358 using `bash gradlew :fjordLite:assembleRelease`. See [build instructions](BUILDING.md) and [licenses](THIRD_PARTY.md). A signed build with the original release certificate is required for an in-place update. No release secrets are included.

| 发行信息 · Release | 值 · Value |
|---|---|
| APK | 液态战争重制版_2.20.1_Android.apk · 574,078,036 bytes |
| SHA-256 | `875d6171be659fd465375ce45e4a0045d509aca7207bc938884dad792f9fafcd` |
| 证书 SHA-256 · Certificate | `4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede` |
| 实测范围 | 一加 PKG110（安卓 17）覆盖安装并实测。两台手机的局域网和蓝牙对战未测。见[验证记录](docs/game/shoals/验证.md) |

以下均为旧版本资料。历史链接、构建任务、功能、设备和测试数字仅对应所注版本。

---

# 冰裂峡湾 3D · Android 2.17.0 独立试玩

这份工程从液态战争重制版 2.16.2 的 Android 源码分出，包含峡湾完整版和单图轻量版。先读 [峡湾工程索引](docs/game/fjord/README.md)、[本机构建](docs/game/fjord/BUILD.md)、[美术与关卡](docs/game/fjord/ASSETS.md) 和 [测试记录](docs/game/fjord/QA.md)。只想在 Mac 上玩，可在工程根目录用 `bash tools/fjord/preview.command --play`，需要安装 Xcode 命令行工具和 Godot。

下方是基线说明与历史链接。请使用上层试玩目录的两个 APK，历史正式版的安装地址、签名、版本和其他平台指令不适用于此分支。

---

# 液态战争重制版 · Haoke Liquid Wars OS

**Android `2.16.2 / versionCode 91` · Windows x64 `2.16 / versionCode 89`**，GNU GPL-3.0-or-later（非上游官方发布，基于 [xenris/liquid-wars-android](https://github.com/xenris/liquid-wars-android) `v1.43` 二次优化）。

[下载详情（浩科工具站）](https://www.haoke.org/software/f2a585b84fbf5b85) · [Windows 详情](https://www.haoke.org/software/f2a585b84fbf5b85?platform=windows) · [Android 详情](https://www.haoke.org/software/f2a585b84fbf5b85?platform=android) · [构建](BUILDING.md) · [许可](THIRD_PARTY.md) · [更新记录](CHANGELOG.md)

## 2.16.2 Android 正式版（2026-12-18）

本次 `2.16.2 / versionCode 91` 仅更新 **Android 端**（Windows x64 保持已验证的 `2.16 / versionCode 89`），**按要求不做瘦身**，专注解决 `2.16.1` 战斗内按钮偏大、不透明及边缘拦截问题：
- **大幅缩小并贴边（2D / 大图 / 3D 全模式）**：顶栏 `27→20dp`、底栏指挥坞 `30→22dp` 且总宽收窄约 28%、右下角主动道具槽 `52×60→34×38dp`（面积缩减 50%–60%）；`控点` 栏宽屏自动并入顶栏正中不再多占一行；据点数字牌、状态标签、旗帜、开局倒计时卡与 3D/大图 HUD 同步轻量紧凑化。
- **常态半透、全员触控半隐与穿透**：去除厚重底框与实心亮绿块，改为轻薄半透玻璃并保留细微文字阴影；按住或拖动战场时顶栏、底栏、道具槽、状态横幅与 3D/大图 HUD 同步淡化（零 `saveLayerAlpha` 开销）；左上角纯状态牌、3D/大图顶部计数牌、数量为 `×0` 的空道具槽及按钮间隙全部直接穿透至战场（`无道具模式` 隐藏 4 个空槽）；顶栏按钮滑出取消不再误触发。
- **Android 2.16.2 产物信息**：`液态战争重制版_2.16.2_Android.apk`
  - 大小：`622,121,323` 字节（约 `593.30 MiB`）
  - SHA-256：`29afa1c83529ff184327991797f8b5f3efa1b2f06f36a37132d662a7530bcb96`
  - 包名：`com.xenris.liquidwarsos.haoke`，正式证书 SHA-256：`4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`（**请直接覆盖安装原正式版，勿先卸载或清数据**）
  - 验证：`Noto Sans SC` 3 套子集重生成（各 `1,334` 字形、`0` 缺字）；`:app:testReleaseUnitTest` **`91/91` 全部通过**、`:app:lintVitalRelease` 0 错误、16KiB `zipalign` 与 APK v2/v3 验签通过、`MAP_PNG_COUNT=160`、`LEAK_SCAN_HITS=0`；**实体真机测试 `DEVICE TESTED — PASS`**（`OnePlus PKG110`，14 张截屏逐张核验，实测空槽与左上角状态牌穿透落旗、触控全员半隐与无道具模式隐藏，`gfxinfo` 卡顿 `0.61%` / `50th=7ms`）。

## 2.16.1 Android 正式版（2026-12-18）

本次 `2.16.1 / versionCode 90` 仅更新 **Android 端**（Windows x64 保持已验证的 `2.16 / versionCode 89`），**按要求不做瘦身**：
- **「深海液态战术台」（Style A）全量 UI 焕新与新图标**：重做自适应液滴应用图标（含单色主题图标）、主菜单（顶栏 + 流体漩涡主视觉卡 + 2+3 玻璃模式矩阵 + 本地联机横条）、开局设置页（悬浮切图箭头 + 地图名胶囊 + 2×2 发光战术开关 + 三段式道具模式条 + 右侧紧凑玻璃表单）、玩法说明、Wi-Fi/蓝牙大厅、房间设置、支持页、AI 指挥室、全量弹窗与 2D 战场 HUD 统一玻璃指挥坞；设计工作台 v2 五画板规范已归档于 [`docs/game/ui-2.16.1/`](docs/game/ui-2.16.1/)。
- **实体真机实测与全部已知 UI 问题修复**：在 `OnePlus PKG110`（Android 17，`2376×1080` 横屏）完成同签名覆盖安装与全量界面/2D/3D 战场实测（`APP_BAD_COUNT=0`），修复 `360dp` 横屏主菜单联机栏裁切、阵型弹窗第 4 按钮被压扁、暂停/擒王横幅与控点栏重叠、插旗重影与切离残留、暂停态下返回键先解暂停而非先关设置、3D 倒计时卡遮挡「你在这里」及多处弹窗按钮对比度偏暗。
- **Android 2.16.1 产物信息**：`液态战争重制版_2.16.1_Android.apk`
  - 大小：`622,113,131` 字节（约 `593.29 MiB`）
  - SHA-256：`dadd922c884c2aeb292794e680f4804ea94116b2a332fa9071dd25e37d6a29ef`
  - 包名：`com.xenris.liquidwarsos.haoke`，正式证书 SHA-256：`4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`（**请直接覆盖安装原正式版，勿先卸载或清数据**）
  - 验证：`Noto Sans SC` 3 套子集重生成（各 `1,325` 字形、`0` 缺字）；`:app:testReleaseUnitTest` **`90/90` 全部通过**、`:app:lintVitalRelease` 0 错误、16KiB `zipalign` 与 APK v2/v3 验签通过、`MAP_PNG_COUNT=160`、`LEAK_SCAN_HITS=0`；**实体真机测试 `DEVICE TESTED — PASS`**（`OnePlus PKG110`，终版回归 `APP_BAD_COUNT=0`）。

## 2.16 双端正式版（2026-12-17）

本次 `2.16 / versionCode 89` 同步覆盖 **Android** 与 **Windows x64**，重点解决「玩法说明」闪退、兼容性与规则可读性，并将 2D 战争迷雾、风暴圈、据点争夺入口、单手插旗与预设阵型、倍速/暂停下令、残局防偷大招与夹击视觉反馈同步落入双端。**按要求不做瘦身**，完整保留 Android 四架构、全部 160 张地图 PNG、Windows 59 张真 2K/4K 地图与 `Noto Sans SC` 字体。

### 共享核心与双端新增（2.16）
- **2D 实时战争迷雾与风暴缩圈**：经典 2D 与 4 倍大图支持勾选 `战争迷雾`（`128×80` 平滑迷雾网格，同步遮蔽敌军粒子、引力线、道具与小地图敌方点位；战败或观战自动解除）与 `风暴缩圈`（30 秒后向随机安全中心收缩并持续削减圈外粒子）；原 3D 地形移速/防御仍仅限 3D 模式。
- **残局公平机制（单人/本地）**：总兵力 `>= 120` 时，残存 `< 15` 颗或 `< 5%` 的极弱队伍无法吞噬抢占冻结/死亡/无敌/重置/主动冻结/主动黑洞/半数蒸发等极端翻盘道具；`<= 40` 颗且 `< 1.5%` 持续 10 秒未增长自动投降归并至最大非同盟存活队伍。跨平台 LAN 联机（`flags==0`）保持与 `2.15` 协议 33 完全一致的位级兼容。
- **道具模式三档开关**：开局可选 `全部道具` / `平衡道具`（剔除重置、死亡、因果律、结界、半数蒸发）/ `无道具`（保持对局计时）。
- **吞噬/夹击视觉反馈与残兵雷达**：新增零规则影响的只读遥测输出，显示 `夹击!` / `围杀!` 飘字与 `3秒` 净兵力变化，并为 `< 3%` 或 `<= 30` 颗的极少残兵绘制脉冲雷达提示圈（遵守迷雾与隐身规则），溃败时弹出提示横幅。
- **据点争夺显眼入口与预设阵型/倍速/暂停**：双端主菜单升级为 3×2 卡片网格并新增「据点争夺」直达入口；单人局内支持 `0.5x / 1x / 1.5x / 2x` 倍速与非阻塞战术暂停下令（联机禁用）。

### Android 2.16（`versionCode 89`）
- **系统与架构**：Android 8.0+（`minSdk 26 / targetSdk 34 / compileSdk 35`），完整保留 `arm64-v8a / armeabi-v7a / x86 / x86_64`。
- **关键修复与体验**：
  - 修复点击「玩法说明」必现闪退（以轻量矢量控件 `InstructionDiagramView` 替换 `instructions.xml` 中 3 处已删除的旧 `ArenaArtView`），并重写中英文玩法说明讲清真实吞噬机制（非 1:1 互换：4 次命中扣 3 点生命 + 后排友邻每步约 4% 回复）。
  - 针对 vivo / 鸿蒙 4.2 等机型加固启动与 GL 兼容：全部 11 个 Activity 扩展 `configChanges`、配置克隆与 insets 保护、仅落盘本地 `last_crash.txt` 的崩溃记录与一次性复制提示（绝不上报）、`SmoothConfigChooser` MSAA=0 崩溃回退、`MyGLSurfaceView` 500ms `framePending` 看门狗、`DisplayFrameRate` 异常保护。
  - 主菜单 3×2 新增「据点争夺」与「道具沙盒」直达；局内底栏新增「插旗」（最多 5 面可点按/拖动/移除持久锚点）与「阵型」菜单（合兵/两翼钳形/半月凹阵/清旗）；顶栏按钮改用纯 Canvas 绘制防缺字；道具放大并带分类光环与双字简称标签。
- **产物信息**：`液态战争重制版_2.16_Android.apk`
  - 大小：`621,776,082` 字节（约 `592.97 MiB`）
  - SHA-256：`e10ab135607fdf8be1b4f53bd755f37f744034628d22bb2156db4c5a418b42aa`
  - 包名：`com.xenris.liquidwarsos.haoke`，正式证书 SHA-256：`4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`（与 2.13–2.15 一致，**请直接覆盖安装原正式版，勿先卸载或清数据**）
- **验证状态**：3 套商用 `Noto Sans SC` 字体子集重生成（各 `1,303` 字形、`0` 缺字）；Gradle `:app:testReleaseUnitTest` **`89/89` 全部通过**（含新增 `instructionsActivityOpensWithoutCrash` 与 3×2 菜单测试）、`:app:lintVitalRelease` 0 错误、`:app:assembleRelease`（四架构 NDK + R8）、16KiB `zipalign` 与 APK v2/v3 验签通过。**实体安卓真机测试：`NOT TESTED`（本轮构建机未连接 USB 实体安卓手机）。**

### Windows x64 2.16（`versionCode 89`）
- **系统与架构**：Windows 10（2004 / 19041）及以上 64 位（x64），Godot 4.7.2 + MSVC x64 `/MT` 静态链接（免装 VC++ 运行库）。
- **关键修复与体验**：
  - 延续 2.15 全套 59 张真 2K/4K 16:9 立体沙盘地图、镜面液态水银流体、V4 纯公平宗师级 AI 与原生 C++17 Ed25519 浩科 v2 签名更新。
  - 主菜单升级 3×2 网格新增「据点争夺」直达与可滚动「关于与 2.16」说明窗；局内新增 `0.5x~2x` 倍速芯片与 `[` / `]` 热键（`\` 切粒子大小）、`P` 键非阻塞战术暂停横幅、底部快捷阵型栏（`合兵 / 钳形 2 / 凹阵 3 / 围剿 5`，`X` 键循环 2/3/5 点阵型）及道具简称/分类外圈、2D 迷雾叠加与风暴圈、残兵雷达与夹击火花飘字。
  - 修复既有 `draw_minimap` 小地图协议解析错误（`0x4c575349` 5-int 头 + stride 4），小地图恢复显示各队兵点；修复 Godot 4.7 `const SPEED_STEPS` 常量表达式解析错误。
- **产物信息**：`液态战争重制版_2.16_Windows_x64_Setup.exe`（Inno Setup 6 中英文双语安装器）
  - 大小：`695,330,584` 字节（约 `663.12 MiB`）
  - SHA-256：`e5a2012e140b45a2aac9f1c1df32f82c8b74f69e5b4e5b2531a9c4c2295b9deb`
  - 共享发布签名：`CN=Haoke Tools`（DER SHA-256 `7b901b9abb66eb94a376de231ba1df28d421cbec23e7f129923de66826591620`，DigiCert RFC3161 时间戳；内部 `液态战争重制版.exe` 与 `liquidwars_win64.dll` 一并签名）
  - 用户数据存于 `%APPDATA%\Haoke\LiquidWarsOS\`，覆盖升级与默认卸载均保留。
- **验证状态**：C++ 核心机制测试 `4/4` 通过（确定性/遥测/小地图、无道具、平衡道具池、2D 迷雾与风暴缩圈）、LAN v33 回环测试通过；Windows 实机完成隔离静默安装、5 组实机截图（中/英主菜单、`battle_2d`、`battle_2d_v216`、`battle_2d_fx`，全部 `exit=0`、`0 ERROR` 并逐张视觉复核）、覆盖升级保数据与官方卸载保数据验收。注：历史遗留的旧 3D 脚本 `windows/native/smoke_test.gd` 因 Windows 版已于 2.15 移除 3D 模式且路径过时未通过，属已知历史测试。

### 下载与大体积资产恢复
- 安装包通过[浩科工具站软件详情页](https://www.haoke.org/software/f2a585b84fbf5b85)提供的网盘入口发布（GitHub 仓库与 Release 不托管已签名 APK/EXE 安装包）；**2.16 正式包待作者上传网盘后，再同步官网目录与客户端签名更新通知**。
- **Windows 从源码构建**：`windows/pc_maps/` 与 `2.15` 完全一致未改动，请从 Release [`v2.15-windows`](https://github.com/zh1414319052-lgtm/liquid-wars-android-haoke/releases/tag/v2.15-windows) 下载 `liquidwars-2.15-windows-pc-maps.zip`（`416,757,240` 字节，SHA-256 `97fcc5b4954991c982c2fa9d24ea0ee5089c90cf54b3e9fa579339cca13c362f`）解压至仓库根目录（或运行 `python windows/generate_pc_2k_maps.py` 重新生成），安装 MSVC x64、Godot 4.7.2 与 Inno Setup 6 后执行 `powershell -NoProfile -ExecutionPolicy Bypass -File windows/build_formal_win64.ps1`。
- **Android 离线原件**：历史 `art/` 可从 Release [`v2.14`](https://github.com/zh1414319052-lgtm/liquid-wars-android-haoke/releases/tag/v2.14) 解压 `liquidwars-2.14-resources.zip`（SHA-256 `4fe7df99995a4f6605c13da49041dd7d3391a41a8ed8c0ba0779912eae36f84e`）恢复；`2.16.1` 新增运行时图标与 Hero 底图已直接位于 `app/src/main/res/drawable-nodpi/`（可直接从仓库重建），设计工作台五画板规范位于 `docs/game/ui-2.16.1/`；历史已停用的用户音轨 `audio-2.07` 不是构建依赖，未随公开资源包分发。
- **隐私与联机**：公网账号与公网匹配已移除，无广告、无遥测、无崩溃自动上报（Android 本地崩溃日志仅存本机，仅用户手动点击复制）；经典模式保留 Wi-Fi 局域网（Android 另保留蓝牙），3D 远征与可选外接模型 API 仅在本地/用户自备 Key 下使用；仅在前台执行 Ed25519 签名更新元数据检查。

---

## English

**Android `2.16.2 / versionCode 91` · Windows x64 `2.16 / versionCode 89`** (GNU GPL-3.0-or-later; unofficial modified edition based on [xenris/liquid-wars-android](https://github.com/xenris/liquid-wars-android) `v1.43`). Download page: [haoke.org/software/f2a585b84fbf5b85](https://www.haoke.org/software/f2a585b84fbf5b85).

### Android 2.16.2 (`versionCode 91` · 2026-12-18)
Android-only battle HUD compactness, translucency, and touch pass-through polish (Windows x64 stays on verified `2.16 / versionCode 89`; **no asset shrinking**):
- **Compact & Edge-Tucked Across All Battle Modes**: Top bar `27→20dp` (~30% narrower), bottom command dock `30→22dp` (~28% narrower), active item slots `52×60→34×38dp` (50–60% smaller footprint); Conquest score bar sits inline in the top row when space allows; slimmer site badges, flags, countdown card, and 3D Expedition / Large-Map HUD.
- **Translucent Glass, Full-HUD Auto-Fade & Touch Pass-Through**: Replaced opaque slabs and the solid mint mode block with whisper-thin translucent glass plus subtle text shadows; holding/dragging on the battlefield now fades the entire HUD together (zero `saveLayerAlpha` overhead); display-only status pills, empty `×0` active slots, and button gaps pass touches straight through (`No-Items` mode hides all 4 empty slots); sliding off top-right buttons cleanly cancels.
- **Artifact**: `液态战争重制版_2.16.2_Android.apk` (`622,121,323` bytes / ~`593.30 MiB`, SHA-256 `29afa1c83529ff184327991797f8b5f3efa1b2f06f36a37132d662a7530bcb96`), package `com.xenris.liquidwarsos.haoke`, release cert SHA-256 `4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`. Install over existing official builds without uninstalling or clearing data.
- **Verification**: 3 `Noto Sans SC` subsets rebuilt (`1,334` glyphs each, `0` missing); `:app:testReleaseUnitTest` **`91/91` passed**; `:app:lintVitalRelease` clean; 16KiB `zipalign` & APK v2/v3 verified; `MAP_PNG_COUNT=160`, `LEAK_SCAN_HITS=0`; **Physical Android device testing: `DEVICE TESTED — PASS`** (`OnePlus PKG110`, 14 screenshots inspected, `gfxinfo` `0.61%` jank / `50th=7ms`).

### Android 2.16.1 (`versionCode 90` · 2026-12-18)
Android-only full UI redesign and physical-device polish release (Windows x64 stays on verified `2.16 / versionCode 89`; **no asset shrinking**):
- **“Tactical Fluid Glass” (Style A) Redesign & Icon**: New adaptive droplet launcher icon (foreground, radial-gradient background, monochrome themed icon, and legacy mipmaps); redesigned main menu (top bar, fluid vortex hero card, 2+3 glass mode matrix, local-link bar fitting `792×360 dp` without clipping), setup screen (floating map arrows, clickable map-name pill, 2×2 glowing tactical toggles, 3-segment item mode selector, compact glass form card with side-by-side start actions), How-To-Play, Wi-Fi/Bluetooth lobbies, host/client rooms, Support, AI Command Room, all dialogs, and unified bottom command dock in the 2D battle HUD. Design Workbench v2 5-board spec archived in [`docs/game/ui-2.16.1/`](docs/game/ui-2.16.1/).
- **Physical-Device Fixes (`OnePlus PKG110`, Android 17)**: Fixed `360dp` landscape main-menu clipping, squished 4th Formation button (now 2×2 grid), Tactical Pause & King Capture banner overlap against the Conquest bar, flag digit/pole ghosting & lingering flags on mode switch, Back-key priority while paused with settings open, 3D countdown card touching the “You are here” badge, and dim dialog button contrast.
- **Artifact**: `液态战争重制版_2.16.1_Android.apk` (`622,113,131` bytes / ~`593.29 MiB`, SHA-256 `dadd922c884c2aeb292794e680f4804ea94116b2a332fa9071dd25e37d6a29ef`), package `com.xenris.liquidwarsos.haoke`, release cert SHA-256 `4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`. Install over existing official builds without uninstalling or clearing data.
- **Verification**: 3 `Noto Sans SC` subsets rebuilt (`1,325` glyphs each, `0` missing); `:app:testReleaseUnitTest` **`90/90` passed**; `:app:lintVitalRelease` clean; 16KiB `zipalign` & APK v2/v3 verified; `MAP_PNG_COUNT=160`, `LEAK_SCAN_HITS=0`; **Physical Android device testing: `DEVICE TESTED — PASS`** (`OnePlus PKG110`, final regression `APP_BAD_COUNT=0`).

No asset shrinking was performed in `2.16`: all 4 Android ABIs, all 160 PNG maps, all 59 Windows 2K/4K maps, and `Noto Sans SC` (SIL OFL 1.1) are retained intact.

### Shared Core & Cross-Platform Changes (2.16 · 2026-12-17)
- **2D Fog of War & Storm Ring**: Unlocks `FLAG_FOG` (`128×80` smooth grid, hiding enemy dots, gravity lines, pickups, and minimap dots; lifted on defeat/spectate) and `FLAG_TERRAIN_STORM` (random safe center inside 30%–70%, starts shrinking after 30s) for 2D modes. 3D terrain speed/defense stays 3D-only.
- **Endgame Fairness (Solo/Local)**: `FLAG_ENDGAME_FAIR` prevents tiny straggler teams (`< 15` dots or `< 5%` when total `>= 120`) from stealing high-impact swing items (Freeze, Death, Invincible, Reset, Active Freeze, Black Hole, Half Evaporate), and auto-routs non-growing teams (`<= 40` dots and `< 1.5%` for 10s, non-sandbox/non-expedition). LAN matches (`flags == 0`) remain bit-exact compatible with `2.15` protocol 33.
- **3-Way Item Mode**: All items / Balanced pool (excludes Reset, Death, Causal, Ward, Half Evaporate) / No items (match timer still advances).
- **Read-Only Flank/Capture Telemetry**: Appends an optional 12-int tail to `ModesExt::snapshot` (`TELEMETRY_MAGIC`, zero RNG/rule impact) driving `Flank!` / `Surround!` callouts, rolling `3s` net delta, and rout banners, plus pulsing radar rings for stragglers (`< 3%` or `<= 30`, respecting fog/cloak).
- **Conquest Shortcut, Speed & Tactical Pause**: Balanced 3×2 main-menu grid with a prominent **Conquest Mode** entry; solo matches add `0.5x / 1x / 1.5x / 2x` speed control and non-blocking tactical pause (disabled in LAN).

### Android 2.16 (`versionCode 89`)
- **Fixes & Ergonomics**: Fixes the reproducible crash when opening **Instructions** by replacing 3 removed `ArenaArtView` tags in `instructions.xml` with lightweight vector `InstructionDiagramView`; rewrites bilingual rules explaining the real capture formula (not 1:1 trade: 4 hits = 3 HP + ~4%/step rear neighbor healing); hardens startup/GL compatibility (vivo / HarmonyOS 4.2) via expanded `configChanges` on all 11 activities, cloned `Configuration`, insets guards, local-only `last_crash.txt` capture with one-time copy prompt, MSAA=0 `gl-compat` fallback, 500ms `framePending` watchdog, and guarded `DisplayFrameRate`; adds a **Sandbox** menu shortcut, one-handed **Flag** placement (up to 5 persistent anchors), **Formation** presets (Merge / Pincer / Concave / Clear), canvas-drawn top chips (no emoji tofu), and enlarged labeled pickups with category halos.
- **Artifact**: `液态战争重制版_2.16_Android.apk` (`621,776,082` bytes / ~`592.97 MiB`, SHA-256 `e10ab135607fdf8be1b4f53bd755f37f744034628d22bb2156db4c5a418b42aa`), Android 8.0+ (`arm64-v8a / armeabi-v7a / x86 / x86_64`), package `com.xenris.liquidwarsos.haoke`, release cert SHA-256 `4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`. Install over existing official builds without uninstalling or clearing data.
- **Verification**: 3 `Noto Sans SC` font subsets rebuilt (`1,303` glyphs each, `0` missing); `:app:testReleaseUnitTest` **`89/89` passed**, `:app:lintVitalRelease` clean, 4-ABI NDK/R8 release build, 16KiB `zipalign`, and APK v2/v3 verification passed. **Physical Android device testing: `NOT TESTED`** (no USB phone attached during this build).

### Windows x64 2.16 (`versionCode 89`)
- **Features & Fixes**: Retains all 59 2K/4K 16:9 PC maps, Liquid Chrome rendering, V4 fair Master AI, and native C++17 Ed25519 Haoke v2 signed updates. Adds the 3×2 main menu with Conquest shortcut, scrollable `About & 2.16` modal, `0.5x–2x` speed chip (`[` / `]`, `\` cycles particle size), `P` non-blocking tactical pause, bottom quick-formation bar (`Merge / Pincer 2 / Concave 3 / Surround 5`, `X` cycles), labeled pickups, 2D fog overlay (also hiding enemy dots/clash sparks in GDExtension), storm ring, straggler radar, and flank/delta/rout HUD. Also fixes a pre-existing `draw_minimap` protocol mismatch (`0x4c575349` 5-int header, stride 4) and a Godot 4.7 `const SPEED_STEPS` expression error.
- **Artifact**: `液态战争重制版_2.16_Windows_x64_Setup.exe` (`695,330,584` bytes / ~`663.12 MiB`, SHA-256 `e5a2012e140b45a2aac9f1c1df32f82c8b74f69e5b4e5b2531a9c4c2295b9deb`), Inno Setup 6 bilingual x64 installer signed with `CN=Haoke Tools` (DER SHA-256 `7b901b9abb66eb94a376de231ba1df28d421cbec23e7f129923de66826591620`, DigiCert RFC3161 timestamp; inner EXE and DLL signed identically). User data persists in `%APPDATA%\Haoke\LiquidWarsOS\`.
- **Verification**: `4/4` C++ core checks passed, LAN v33 loopback passed, real Windows silent install, 5 visually inspected screenshots (`exit=0`, `0 ERROR`), overwrite upgrade, and uninstall (data preserved) all passed. Legacy 3D script `windows/native/smoke_test.gd` fails because Windows dropped 3D in 2.15 and references an obsolete path.

### Unchanged Large Source Archives
- **Windows `pc_maps/`**: Unchanged from `2.15`. Extract `liquidwars-2.15-windows-pc-maps.zip` (`416,757,240` bytes, SHA-256 `97fcc5b4954991c982c2fa9d24ea0ee5089c90cf54b3e9fa579339cca13c362f`) from Release [`v2.15-windows`](https://github.com/zh1414319052-lgtm/liquid-wars-android-haoke/releases/tag/v2.15-windows) at repository root (or run `windows/generate_pc_2k_maps.py`).
- **Offline `art/`**: Unchanged from `2.14`. Extract `liquidwars-2.14-resources.zip` (SHA-256 `4fe7df99995a4f6605c13da49041dd7d3391a41a8ed8c0ba0779912eae36f84e`) from Release [`v2.14`](https://github.com/zh1414319052-lgtm/liquid-wars-android-haoke/releases/tag/v2.14).

Copyright (C) 2013 Henry Shepperd and contributors; [upstream](https://github.com/xenris/liquid-wars-android). Original GPL notices remain. Noto Sans SC: SIL OFL 1.1. Godot Engine 4.7.2: MIT. ODE: LGPL-2.1-or-later. Grafika & AndroidX: Apache-2.0. EdDSA-Java 0.3.0 & Poly Haven Aerial Grass Rock: CC0-1.0.
