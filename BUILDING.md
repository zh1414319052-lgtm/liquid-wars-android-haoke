# 液态战争 3D · 2.20.1 构建

## 从标签构建 Android / Build from the tag

使用 Python 3.9 或更高版本，无需安装第三方包。在操作系统的本地磁盘执行以下命令。GitHub 自动生成的源码包和 Git 仓库均需补齐大型资源。下载与手动解压时使用同一版本的 [Release 附件](https://github.com/zh1414319052-lgtm/liquid-wars-android-haoke/releases/tag/v2.20.1)。

```sh
git clone --branch v2.20.1 --depth 1 https://github.com/zh1414319052-lgtm/liquid-wars-android-haoke.git
cd liquid-wars-android-haoke
python3 tools/restore_android.py
bash gradlew :fjordLite:assembleRelease --no-daemon
```

| 需要的内容 | 执行命令 | 附件下载量 |
| --- | --- | --- |
| 安卓编译所需场景包 | `python3 tools/restore_android.py` | 145 MiB |
| 以上内容及 Godot 工程的贴图、模型和道具原件 | `python3 tools/restore_android.py --editor` | 454 MiB |
| 全部内容，包含 50 张地图的 Blender 场景 | `python3 tools/restore_android.py --all` | 2.30 GiB |

已下载附件时，在相应命令末尾加 `--from-dir /path/to/assets`，指定保存原始文件的目录即可离线恢复。也可手动将 `fjord.pck` 放在 `app/src/main/assets/`，将其余 ZIP 解压至项目根目录。核对 [附件和逐个文件的 SHA-256 清单](tools/android-2.20.1-assets.json)。已有本地修改时建议在全新目录恢复，避免混合不同版本。

The Git tag and its matching Release assets together provide the corresponding source. The commands above restore the runtime pack and build an unsigned APK. To edit the levels, run `python3 tools/restore_android.py --all`. Use `--from-dir PATH` with a folder of downloaded assets for offline restoration. The helper verifies both archives and individual files. Modified Blender references use project-relative paths.

## 工具链与项目结构

本版的 Android 编译、Godot 预览、Blender 源件与 MuMu 复测步骤见 [制作指南](docs/game/shoals/制作.md)。从源码根目录运行 `bash gradlew :fjordLite:assembleRelease --no-daemon` 会使用已恢复的场景包生成未签名 APK。修改 Godot 后需重新导出相应场景包。3D 混战使用 `app/fjord` 和 `fjord.pck`，原版远征使用 `app/godot` 和 `battle.pck`。

对应版本需安装 JDK 21、SDK 35、NDK 28.2.13676358。包名 com.xenris.liquidwarsos.haoke。发行模块使用外部签名，私钥不随源码分发。回归测试可运行 `bash gradlew :app:testReleaseUnitTest :fjordLite:lintVitalRelease -I tools/fjord/jvm-test.gradle`。主机测试沿用 :app 模块，安装包始终从 :fjordLite 构建。

联机界面代码位于 `activities/AtlasLobby.java` 和 `activities/AtlasArt.java`，房间生命周期由 `FleetRoomActivity` 管理。`fjordLite` 从 `app/fjord/shoals/cards` 和 `app/fjord/fonts` 取地图预览与字体。局域网和蓝牙共用 `net/FleetSession.java`，战局由各端的 C++ 模拟执行。经典联机继续使用原有 Client、Server 和 GameWire。

桌面端的传输测试工具是 `tools/shoals/check_fleet.py`。在安装 JDK 21、C++ 编译器和 Python 3 后，先执行 `bash tools/fjord/build-native.sh`。工具使用项目内的蓝牙接口替身。真机配对、权限弹窗与无线连接质量须由设备实际操作确认。

以下为旧版存档。旧构建任务和签名示例仅适用于对应历史版本。

---

# 冰裂峡湾 3D · 2.17.0 构建入口

本目录以 Android 试玩为目标，另提供 Mac 端 Godot 联调入口。请优先阅读 [峡湾构建指南](docs/game/fjord/BUILD.md)，其中列出两个模块、场景打包、地图生成、触控和持续对局测试的命令。下方原文仅对应上游历史版本。

---

# 构建 / Build 2.14 (87)

JDK 21、Android SDK 35 / build-tools 35.0.1、NDK 28.2.13676358、项目自带 Gradle wrapper。Godot Android 依赖为 4.7.2.stable；minSdk 26、targetSdk 34。仅设置本进程 JAVA_HOME / ANDROID_HOME，或使用不提交的 local.properties。

```text
gradlew.bat :app:assembleRelease :app:testReleaseUnitTest :app:lintVitalRelease
```

输出四 ABI 未签名包 app/build/outputs/apk/release/app-release-unsigned.apk。正式发布者使用既有受保护签名：

```text
python tools/release_signing.py sign --input app/build/outputs/apk/release/app-release-unsigned.apk --output <new-signed.apk>
```

输出文件须不存在；不会创建新签名或导出凭据。公开证书引用在 docs/game/formal-1.53/signing-public.json。自行签名的包不能覆盖原发布者安装。QA 使用 `:app:assembleDebug :app:testDebugUnitTest -PgardenQa186`，独立包名，不覆盖正式应用。

## 场景、素材、字体

app/godot 是可编辑 Godot 场景；运行数据 app/src/main/assets/battle.pck 已提供。GitHub 用户另下载同版本 liquidwars-2.13-resources.zip，在仓库根目录解压，恢复 art/。本地交付「源码」已含真实原件，无需再下载。

修改场景后用准确 Godot 4.7.2 导入并重新导出：

```text
godot --headless --path app/godot --editor --import
godot --headless --path app/godot --export-pack "Android data" ../src/main/assets/battle.pck
```

实际战斗由 Android 宿主和原生核心驱动；桌面场景预览不代表完整游戏。新增中文后可运行 tools/build185_font.py，使用已归档 Noto Sans SC / OFL 原件生成字体子集。黑洞源稿 art/source/black-hole-2.05，声音 art/source/audio-2.06，主菜单设计 art/source/menu-2.12。用户指定的旧吞噬音轨已停用，常规构建不需要 audio-2.07 原视频，也不运行历史音轨提取脚本。

本版检查：68 项 release JVM 测试、R8/JNI 与最终资源核验、同签升级、首次说明/重启、菜单与对战入口。具体结果以 docs/game/formal-2.13/RELEASE.md 为准。只在指定设备上测试，不修改设备全局设置或清用户数据。历史测试/发布脚本包含各自的版本与设备绑定，不自动用于当前版本。

No build command uploads an APK or publishes an update. Preserve upstream attribution and third-party license files. Private signing keys, administrator credentials and player data are not distributed.
