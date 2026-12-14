# 液态战争重制版 · Haoke Liquid Wars OS

**Android & Windows x64 2.15 / versionCode 88**，GPL-3.0-or-later。

[下载详情（浩科工具站）](https://www.haoke.org/software/f2a585b84fbf5b85) · [Windows 详情](https://www.haoke.org/software/f2a585b84fbf5b85?platform=windows) · [Android 详情](https://www.haoke.org/software/f2a585b84fbf5b85?platform=android) · [构建](BUILDING.md) · [许可](THIRD_PARTY.md) · [更新记录](CHANGELOG.md)

## Windows PC 2.15 正式版（2026-12-14）

Windows 10（2004 / 19041）及以上 64 位（x64），直接复用并同步安卓 2.15 原生 C++ 核心仿真引擎（Godot 4.7.2 + MSVC x64 `/MT` 静态链接免 VC++ 运行库）：
- **全套 59 张真 2K/4K 16:9 电脑端立体沙盘地图**：49 张经典图升级 `2560×1440`（`960×540` 16:9 网格）、10 张 4 倍大图升级 `3840×2160` 四瓦片（`1920×1080` 16:9 网格），16:9 屏幕满屏零黑边；进入跨平台 Wi-Fi 局域网联机（TCP 51055 / UDP 51056，协议 33）时自动回落原版网格，确保与安卓 2.15 手机帧同步零漂移。
- **镜面液态水银流体与 142.8Hz 丝滑动态渲染**：GPU 双 Pass 流体融合着色器、动态拉丝触须、地面阴影、高对比交战电焊火花、23 种矢量发光道具徽章、引力折射黑洞、悬浮金色皇冠王核与地形动态环境粒子（按用户确认已移除旧 3D 模式）。
- **纯正 PC RTS 零冲突键鼠体系**：默认左键单击持续行军/拖拽微调、`F` 键一键切换自由悬停跟随、右键 2–5 点均分、`Space` 一键合兵、`S/G` 原地固守、`X` 展开 3/5 点包抄、`F1~F5` 快捷重设锚点、光标中心缩放、WASD/方向键/中键/边缘滚屏、小地图右键直接下令及 `1/2/3/4` 零冲突主动道具热键（设置中可切换 MOBA `QWER`）。
- **全新 V4 纯公平宗师级 AI（零作弊）**：纯地形无权 BFS 全图导航、实时反杀偷王、薄弱侧切王穿透、冻结/无敌锁杀、反领先合围与精确抢道具算账。
- **正式双语安装器与浩科跨平台 v2 签名更新**：Inno Setup 6 中英文自动适配安装器（用户数据存于 `%APPDATA%\Haoke\LiquidWarsOS\`，升级与卸载均保留），原生 C++17 RFC 8032 Ed25519 + Win32 Authenticode + WinHTTP 前台单飞核验（绝不静默下载或强制安装），全量使用可商用 `Noto Sans SC`（SIL OFL 1.1）。

正式安装器：`液态战争重制版_2.15_Windows_x64_Setup.exe`（`695,313,040` 字节，约 `663.10 MiB`）；SHA-256 `8a9ac65692e1e9ab067a224d4735ff18243b4b49ab7708b51660fe900dc8dfd2`；共享发布签名 `CN=Haoke Tools`（DER SHA-256 `7b901b9abb66eb94a376de231ba1df28d421cbec23e7f129923de66826591620`，DigiCert RFC3161 时间戳）。安装包已由作者上传至与手机版相同的原网盘入口（详见[浩科 Windows 详情页](https://www.haoke.org/software/f2a585b84fbf5b85?platform=windows)）。

- **Windows 自动化与实机验收**：官方 15 组 v2 签名夹具及生命周期测试 `104/104` 通过、LAN v33 回环测试通过；Windows 实机完成含中文路径隔离静默安装、已签名主程序 5 场景冷启动截图（中/英文界面、真实签名主程序内手动检查更新、2D 2K 经典与 4K 大图，全部 `exit=0`、`0 ERROR`）、覆盖升级保数据与官方卸载保数据验收。
- **Windows 从源码构建**：解压同版本 Release `v2.15-windows` 附件 `liquidwars-2.15-windows-pc-maps.zip`（`416,757,240` 字节，SHA-256 `97fcc5b4954991c982c2fa9d24ea0ee5089c90cf54b3e9fa579339cca13c362f`）至仓库根目录恢复 `windows/pc_maps/`（或运行 `python windows/generate_pc_2k_maps.py` 重新生成），安装 MSVC x64、Godot 4.7.2 与 Inno Setup 6 后执行 `powershell -NoProfile -ExecutionPolicy Bypass -File windows/build_formal_win64.ps1`。

## Android 2.15 正式版（2026-12-10）

Android **2.15 / versionCode 88**，沿用正式包名和发布证书，Android 8.0+，支持 ARM64、ARM32、x86、x86_64。

本次 2.15 针对玩家真实反馈重点攻克四项体验短板：
- **多指平均分兵与防误触重做**：2–5 指按下即刻按容量约束 Power-Diagram 空间均等配额拆分全军（五指按下立刻每指各分 20% 且按扇区互不交叉），抬指即时重均分，系统手势中断保留峰值分兵落点；修复首指轻擦边缘 HUD 锁死多指的问题，多指生效时显示 `1..5` 编号准星环。
- **根治地图边缘吞兵与岩缝卡死**：修复路径模式贴墙死角返回 `(-1,-1)` 导致粒子冻结的漏洞，并为直接跟随与多指分兵加入按需粗网格 BFS 绕障流场及粒子级 `90°/135°` 贴墙脱困滑行。
- **手机小屏可视化、缩放与防遮挡**：开放 2D 经典地图画幅缩放（`1.0x / 1.35x / 1.75x`，含主力平滑跟随与小地图联动）、粒子大小调节（标准 / 大颗 `1.28x` / 超大 `1.55x`）、指尖防遮挡向上偏移准星（关闭 / 轻偏 `18dp` / 强偏 `32dp`）与指挥时底栏自动半隐，统一收纳至局内「设置」并持久化保存。
- **2D / 3D 人机史诗增强与新增纯公平「宗师」极限档**：修复 `AiController` 拦截 2D 主动道具 `-5` 指令码导致电脑无法释放主动技能的隐藏漏洞；标准/困难/宗师全线提速（宗师每步实时微操、3D 提速至 160ms 并新增难度选择器），困难/宗师解锁 2D 无迷雾全图公平视野、敌军速度追踪提前量截击、联动 2.15 均等分兵引擎的 **3–4 路立体包饺子**、第三方混战**渔翁收割**、王核前排盾墙阻截、3D 中央产兵主据点最高优先级争夺与黑洞+净化连招；外接大模型（如 DeepSeek）放宽响应窗口至 `9s / 10.5s` 并限频节流，标注实验属性并避开慢速推理模型（`reasoner/R1`），默认开启“延迟/超时由本地 AI 临时托管”开关，避免队伍原地发呆。

保留既有 2.14 四大战术玩法（擒王高耐久王核、3D 战略地形与潮汐安全圈收缩、3D 实时战争迷雾云层、开局液态基因 3 选 1）、四槽主动道具（冻结 / 净化 / 黑洞 / 半数蒸发，各最多 10 个）、2D 道具图鉴与沙盒试用、左右摇杆、经典/大地图/Godot 3D、主菜单、本地首次更新说明、自愿“支持游戏”及声音设置。3D 仍在优化中。

**公网账号与公网匹配已移除**；经典模式保留 Wi-Fi 局域网和蓝牙，3D 使用本地 AI。

正式 APK：`621632722` 字节（约 `592.84 MiB`）；SHA-256 `0038fc067bbc878afa4665ef1b7d5437fb0a9daabf060d2eaeb96e63e75db33f`。包名 `com.xenris.liquidwarsos.haoke`，证书 SHA-256 `4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`。

本版同步清理了历史遗留的废弃旧界面与死代码（旧 `main_menu.xml`、`ArenaArtView`、`StickLayout`、`TouchCursor`、`ruins_trial_ready` 调试弹窗、`assets/emotes/`、停用的 `ai_tactics` 静态库以及两代已被 Godot 取代的旧 3D 渲染器与 `garden3d/tile*`、`garden3d/live/*` 资产），净释放约 `118.3 MiB` 无用源码资产并使最终 APK 瘦身约 `50.8 MiB`。

**直接覆盖安装原正式版，不要先卸载或清除数据。** 独立 QA 包与正式版数据隔离，不会自动迁移。2.15 正式包已由作者上传至既有网盘下载入口（可通过[浩科软件详情页](https://www.haoke.org/software/f2a585b84fbf5b85?platform=android)获取），官网目录资料、Android `stable` 签名更新通知及本 GitHub GPL 源码仓库同步更新；自动化流程未代传或校验远端网盘文件。

本版已通过商用 Noto Sans SC（SIL OFL 1.1）3 套字体子集重生成（各 1,267 字形、0 缺字）、Gradle `:app:testReleaseUnitTest`（88 项全部通过）、`:app:lintVitalRelease`、`:app:assembleRelease`（61 项任务含四架构 NDK 与 R8 混淆）、16KiB `zipalign` 与 APK v2/v3 验签。实体真机（OPPO PKG110 / Android 17）已完成正式包覆盖安装、首次「本次更新 · 2.15」弹窗零缺字、二次冷启动不复弹、2D 经典缩放/小地图/粒子放大/半隐底栏/局内设置、2D「宗师」6 队混战包夹、AI 指挥室托管开关、瘦身版「支持游戏」及 Godot 4.7.2 3D 远征宗师难度选择与实战（稳定 120 FPS）与全量 logcat 验收（0 崩溃/0 报错）；本轮未做双设备 Wi-Fi/蓝牙联机与真实付费 DeepSeek API 联调实测。

当前源码与 `v2.14` 的 `liquidwars-2.14-resources.zip` 完全兼容（本版未改动 `art/` 原件，全部运行资产均在 Git 仓库中）；在仓库根目录解压 `v2.14` 资源包即可恢复 `art/`。历史已停用的用户音轨不是构建依赖，未随公开资源包分发。

## English

**Android & Windows x64 2.15 / versionCode 88** (GPL-3.0-or-later). Download page: [haoke.org/software/f2a585b84fbf5b85](https://www.haoke.org/software/f2a585b84fbf5b85).

### Windows PC 2.15 (2026-12-14)
- **Native 2K/4K 16:9 PC Maps**: All 59 maps rebuilt for widescreen desktops (49 classic maps at `2560×1440` / `960×540` grid; 10 4x large maps at `3840×2160` 4-tile / `1920×1080` grid, borderless on 16:9 screens), with automatic fallback to canonical Android grids during cross-platform Wi-Fi LAN play (TCP 51055 / UDP 51056, protocol 33).
- **142.8Hz Liquid Chrome Fluid & PC RTS Controls**: Dual-pass GPU fluid fusion, clash sparks, 23 glowing vector items, lensing Black Hole, floating King Crown, conflict-free RTS controls (left-click rally / `F` hover-follow, right-click 2–5 split, `Space` merge, `X` spread, `1–4` active slots or MOBA `QWER`, minimap right-click orders), and upgraded V4 fair zero-cheat Master AI.
- **Signed Bilingual Setup & Haoke v2 Updates**: Inno Setup 6 x64 installer (`695,313,040` bytes / ~`663.10 MiB`, SHA-256 `8a9ac65692e1e9ab067a224d4735ff18243b4b49ab7708b51660fe900dc8dfd2`, signed by `CN=Haoke Tools` DER SHA-256 `7b901b9abb66eb94a376de231ba1df28d421cbec23e7f129923de66826591620` with DigiCert RFC3161 timestamp), native C++17 Ed25519 + WinHTTP foreground update verification (`104/104` automated fixture & lifecycle tests + LAN v33 loopback + real Windows install/cold-start/upgrade/uninstall verified).
- **Build from Source**: Extract `liquidwars-2.15-windows-pc-maps.zip` (`416,757,240` bytes, SHA-256 `97fcc5b4954991c982c2fa9d24ea0ee5089c90cf54b3e9fa579339cca13c362f`) from Release `v2.15-windows` at repository root to restore `windows/pc_maps/` (or run `windows/generate_pc_2k_maps.py`), then build with `windows/build_formal_win64.ps1` (MSVC x64 + Godot 4.7.2 + Inno Setup 6).

### Android 2.15 (2026-12-10)

Android **2.15 / versionCode 88** (GPL-3.0-or-later), Android 8.0+ (`arm64-v8a / armeabi-v7a / x86 / x86_64`).

Version 2.15 focuses on touch control precision, pathing reliability, small-screen ergonomics, and tactical AI upgrades:
- **Balanced Multi-Touch Splitting (2–5 Fingers)**: Replaces nearest-finger clustering with capacity-constrained Power-Diagram spatial partitioning so 2–5 simultaneous fingers immediately divide the army evenly (`1/N`, e.g. 20% each on 5 fingers) without crossing paths. Fixes edge-HUD brush lockout on finger 1, preserves peak targets across OS gesture cancellation (`ACTION_CANCEL`), and renders `1..5` numbered multi-finger target rings.
- **Wall-Edge & Crevice Trap Fixes**: Fixes the `(-1,-1)` pathing stall near jagged edges and adds coarse-grid BFS detour guidance plus `90°/135°` particle wall-sliding for direct follow and multi-touch movement.
- **Small-Screen Zoom, Particle Scale & Anti-Thumb Offset**: Adds 2D classic map zoom (`1.0x / 1.35x / 1.75x` with follow camera and minimap), adjustable particle scale (`Normal / Large 1.28x / XL 1.55x`), upward anti-thumb touch offset (`Off / Mild 18dp / High 32dp` with guide line), and auto-fading bottom bar during active touch—all persisted in the in-battle Settings panel.
- **Major 2D / 3D AI Overhaul + Fair Master Difficulty**: Fixes the `AiController` bug that silently dropped 2D active-item `-5` commands; speeds up decision cadence across Standard/Hard/Master (160ms in 3D with a new 3D difficulty selector); unlocks full-map fair visibility on fog-free 2D maps, velocity-lead interception, 3–4-way balanced surround, third-party skirmish poaching, King Core front-line shielding, 3D core-spawner priority, and Black Hole + Cleanse combos—all with zero stat cheats. Widens external LLM timeouts (`9s / 10.5s`) with `600ms` pacing, marks DeepSeek experimental while avoiding slow reasoner/R1 models, and enables local AI fallback during latency/errors by default.

The official package identity (`com.xenris.liquidwarsos.haoke`) and release certificate (`4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`) remain unchanged. Official APK size: `621632722` bytes (~`592.84 MiB`, slimmed by ~`50.8 MiB` after removing dead legacy UI, unused `emotes/`, superseded `ai_tactics`, and two generations of obsolete pre-Godot 3D assets); SHA-256 `0038fc067bbc878afa4665ef1b7d5437fb0a9daabf060d2eaeb96e63e75db33f`. Install over the existing official app without uninstalling or clearing data.

Release unit tests (`88/88`), `lintVitalRelease`, 4-ABI NDK/R8 release build, 16KiB `zipalign`, APK v2/v3 verification, and physical-device verification on OPPO PKG110 (Android 17, 2D Master spectate + Godot 4.7.2 3D Master at 120 FPS after removing legacy 3D assets, 0 app crashes/R8/shader errors) all passed. Dual-device Wi-Fi/Bluetooth peer testing and live paid DeepSeek API calls were not run this pass. Following author confirmation of APK upload to the existing cloud-drive links, the Haoke website catalog, signed `stable` client-update feed and this GPL repository are updated accordingly; automation does not upload or remotely verify cloud-drive files. Extract `liquidwars-2.14-resources.zip` from `v2.14` at the repository root to restore `art/` (unchanged in 2.15).

Copyright (C) 2013 Henry Shepperd and contributors; [upstream](https://github.com/xenris/liquid-wars-android). Original GPL notices remain. Noto Sans SC: SIL OFL 1.1. Godot: MIT. User-supplied materials retain their separate provenance.
