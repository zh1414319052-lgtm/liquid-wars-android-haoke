# 液态战争重制版 · Haoke Liquid Wars OS

Android **2.14 / versionCode 87**，GPL-3.0-or-later。沿用正式包名和发布证书，Android 8.0+，支持 ARM64、ARM32、x86、x86_64。

[下载详情](https://www.haoke.org/software/f2a585b84fbf5b85?platform=android) · [构建](BUILDING.md) · [许可](THIRD_PARTY.md) · [本版验证](docs/game/formal-2.14/RELEASE.md)

本次新增四大可选战术玩法（擒王高耐久王核、3D 战略地形与潮汐安全圈收缩、3D 实时战争迷雾云层、开局液态基因 3 选 1），将原「死亡时间」重做并更名为「半数蒸发」主动道具（经典与 3D 通用，入右下角第 4 槽，一键削减场上所有非无敌敌军 50% 数量并保留王核，冷却 45 秒），新增 2D 道具图鉴「沙盒试用」入口，并完成 3D 画面清晰度、特效层次、HUD 防遮挡与商用 Noto Sans SC 字体子集补全。

保留既有左右摇杆设置、经典/大地图/Godot 3D、指挥和道具玩法。3D 仍在优化中。主动道具（冻结、净化、黑洞、半数蒸发）各最多 10 个。现有主菜单、本地首次更新说明、自愿“支持游戏”及声音设置保留。

**公网账号与公网匹配已移除**；经典模式保留 Wi-Fi 局域网和蓝牙，3D 使用本地 AI。

正式 APK：`674609089` 字节；SHA-256 `5fae54bb4ddf6e1149f08d91e8cb618684e38f420215775fe271d22bc47905c7`。包名 `com.xenris.liquidwarsos.haoke`，证书 SHA-256 `4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`。

**直接覆盖安装原正式版，不要先卸载或清除数据。** 独立 QA 包与正式版数据隔离，不会自动迁移。作者确认上传 2.14 正式包后，已于 2026-11-28 完成浩科网站目录同步与 `stable` 通道客户端签名更新发布（feed revision 4，code 87）；既有网盘入口保持不变，自动化流程未代传或校验远端网盘文件。

本版已通过 Godot 4.7.2 无头导入与 `scene_contract.gd` / `vfx_contract.gd` 校验，以及 Gradle `:app:testReleaseUnitTest`、`:app:lintVitalRelease`、`:app:assembleRelease`（含四架构 NDK 与 R8 混淆）、16KiB `zipalign` 与 APK v2/v3 验签。MuMu 模拟器（Android 15）已完成正式包首次弹窗/零缺字、二次冷启动与 2D/3D 全流程实跑验证；实体真机（OnePlus PKG110）已完成 2D 沙盒半数蒸发、王核强化与 3D 远征实机实录验证；本轮未做双设备 Wi-Fi/蓝牙联机实测。

当前源码与 `v2.14` 的 `liquidwars-2.14-resources.zip` 共同提供构建材料和可编辑素材；在仓库根目录解压资源包恢复 `art/`。历史已停用的用户音轨不是构建依赖，未随公开资源包分发；本地维护原件保留且不重定许可。

## English

Android **2.14 / versionCode 87** (GPL-3.0-or-later), Android 8.0+ (`arm64-v8a / armeabi-v7a / x86 / x86_64`).

Version 2.14 adds four optional tactical modes across 2D Classic and Godot 3D Expedition: **King Core** (doubled defense and HP — 2D 300 / 3D 360; capturing a rival King converts their entire army), **Opening Liquid Genes** (pick 1 of 3 passive traits), **3D strategic terrain bonuses with a shrinking tidal storm circle**, and **dynamic 3D fog-of-war clouds**. The former Death Time item is reworked into the **Half Evaporate** active item in the 4th bottom-right slot (stacks to 10, 45s cooldown), reducing all non-invincible enemy armies by 50% while preserving King Cores in both 2D and 3D. The 2D item guide also adds one-tap **Sandbox Tryout**, alongside refined 3D visuals, HUD spacing and updated Noto Sans SC font subsets.

The official package identity (`com.xenris.liquidwarsos.haoke`) and release certificate (`4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`) remain unchanged. Official APK size: `674609089` bytes; SHA-256 `5fae54bb4ddf6e1149f08d91e8cb618684e38f420215775fe271d22bc47905c7`. Install over the existing official app without uninstalling or clearing data; separate QA installations do not migrate data.

Godot 4.7.2 headless contract checks (`GAME_TEST_PASS` / `VFX_CONTRACT_PASS`), Gradle release unit tests, `lintVitalRelease`, 4-ABI NDK/R8 release build, 16KiB `zipalign` and APK v2/v3 verification passed. Runtime checks passed on MuMu emulator (Android 15) and OnePlus PKG110 physical device; dual-device Wi-Fi/Bluetooth peer testing was not run this pass. See [release notes](docs/game/formal-2.14/RELEASE.md) for details.

Public matchmaking and accounts remain removed; classic local Wi-Fi/Bluetooth and 3D local AI remain. Following author confirmation of APK upload, the Haoke website catalog and signed `stable` client-update feed were published on 2026-11-28 (feed revision 4, code 87). Existing cloud-drive destinations are unchanged and not verified remotely by automation. Extract `liquidwars-2.14-resources.zip` at the repository root to restore `art/`.

Copyright (C) 2013 Henry Shepperd and contributors; [upstream](https://github.com/xenris/liquid-wars-android). Original GPL notices remain. Noto Sans SC: SIL OFL 1.1. Godot: MIT. User-supplied materials retain their separate provenance.
