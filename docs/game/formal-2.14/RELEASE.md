# 液态战争重制版 2.14 正式包

2.14 / code 87，包名 `com.xenris.liquidwarsos.haoke`，非调试包（Release + R8）。
- 大小：`674,609,089` 字节（`643.36 MiB`）
- 包 SHA-256：`5fae54bb4ddf6e1149f08d91e8cb618684e38f420215775fe271d22bc47905c7`
- 证书 SHA-256：`4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`（与 2.13 一致，APK v2/v3 签名与 16KiB zipalign 通过）
- 支持 Android 8.0+（minSdk 26 / targetSdk 34），四架构 `arm64-v8a / armeabi-v7a / x86 / x86_64`。

## 本版变化
1. 新增四大可选战术玩法：擒王模式（强化双倍防御 + 翻倍血量王核：2D 300 / 3D 360，移速惩罚 `-14%`）、3D 战略地形与潮汐安全圈收缩、3D 实时战争迷雾云层、开局液态基因（3 选 1）。
2. 「死亡时间」重做并更名为「半数蒸发」主动道具（经典与 3D 通用），入右下角第 4 槽，最多叠 10 个、冷却 45 秒，一键削减场上所有非无敌敌军 50% 粒子并保留王核。
3. 2D 道具图鉴新增「沙盒试用」入口；完成 3D 画面、特效与 HUD 防遮挡五轮实机打磨；基于 Noto Sans SC（SIL OFL 1.1）重生成 3 套内嵌字体子集，补齐全部新增汉字（0 缺字）。

## 验收证据
- Godot 4.7.2 无头导入、`scene_contract.gd`（`GAME_TEST_PASS`）、`vfx_contract.gd`（`VFX_CONTRACT_PASS`）、`battle.pck` 导出通过。
- Gradle `:app:testReleaseUnitTest`、`:app:lintVitalRelease`、`:app:assembleRelease`（61 项任务，R8 混淆与四 ABI NDK）0 错误通过。
- `tools/release_signing.py` 使用既有正式证书完成签名，`zipalign -c -P 16 4` 与 `apksigner verify` 均通过。
- MuMu 模拟器（`127.0.0.1:16416`，Android 15）实装 2.14 正式签名包：首次启动自动弹出「本次更新 · 2.14」且新增汉字零缺字，二次冷启动不再重复弹窗；2D 经典与 3D 远征（含迷雾云层、安全圈、王核、液态基因与 4 主动槽）均正常启动运行，logcat `0` 崩溃 / `0` R8 反射异常 / `0` Shader 或脚本错误。
- 真机（`ee723f1e` OPPO PKG110）已于同版本 QA 隔离包完成 2D 沙盒手动拾取/释放「半数蒸发」、王核强化与 3D 远征 120 FPS 全链路实拍验证；正式包未在真机自动确认安装，未重跑 2.13→2.14 偏好字节哈希回归。

## 网站与下载通知状态
- **已完成网站资料同步与客户端签名更新发布（2026-11-28）**：`f2a585b84fbf5b85` 目录 `revision 31`、`com.xenris.liquidwarsos.haoke/stable` v1 feed `revision 4`（`2.14 / versionCode 87`），客户端内嵌 Ed25519 公钥验签通过；原网盘下载链接、五张截图、既有视频/文章与源码链接原样保留。GitHub `v2.14` 源码 Release 尚未推送。
