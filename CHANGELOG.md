# 2.16.2 Android 正式版（2026-12-18，Android `versionCode 91`；Windows x64 保持 `2.16 / 89`）

> 本次为 **Android 端战斗内 HUD 轻量通透与防遮挡专项优化版**，沿用用户要求**不做瘦身**（完整保留 `arm64-v8a / armeabi-v7a / x86 / x86_64` 四架构、全部 160 张地图 PNG 与商用 `Noto Sans SC` SIL OFL 1.1 字体）；Windows x64 保持已验证的 `2.16 / versionCode 89` 不变。

### 战斗 HUD 尺寸、透明度与触控穿透优化（全模式同步）
- **大幅缩小并贴边（面积缩减约 50%–60%）**：顶栏按钮高度 `27→20dp` 且右侧总宽收窄约 30%（`ItemOverlay.java` 统一由 `topRightLayout` 驱动绘制与命中）；底栏 11 键指挥坞高度 `30→22dp`、单键 `40→29dp`（总宽收窄约 28%，`TacticalOverlay.java`）；右下角 4 个主动道具槽 `52×60→34×38dp`（`ActiveSlots.java`，总宽 `238→151dp`）；`控点` 栏在宽屏有空位时自动并入顶栏正中不再多占一行，据点数字牌、状态标签、旗帜与开局倒计时卡（`MatchIntroView.java`）同步变轻变小；`3D 远征` 与 `大地图` HUD（`ExpeditionOverlay.java` / `LargeMapHud.java` / `BattleHudLayout.java`）同步紧凑化并缩小常驻小地图。
- **常态轻薄半透 + 全员触控自动半隐**：去除厚重不透明深色底框与实心亮绿模式块，改为低不透明玻璃填充 + 细微描边与轻量文字阴影（保证亮色地形/粒子下清晰可读）；扩展 `BattleTouchLayout.setBattleHolding` 联动刷新 `TacticalOverlay`、`ItemOverlay` 与 `ExpeditionOverlay`，按住或拖动战场时全部 HUD 一起淡化（采用零离屏 `saveLayerAlpha` 开销的 `BattleHudLayout.scaleAlpha`）。局内设置标签同步为 `触控半隐：开/关`（`JoystickOverlay.java`）。
- **消除无效触控拦截**：移除左上角纯展示状态牌（`ItemOverlay` 原 `topControl==5`）与 3D/大图顶部计数牌（原 `return 99`）的触控吞噬；新增 `ActiveSlots.hitUsable`，数量为 `×0` 的空主动槽与按钮间隙全部直接穿透至战场，`无道具纯净` 模式下直接隐藏 4 个空槽；顶栏音效/帧率/图鉴按钮 `ACTION_UP` 补齐范围校验，滑出取消不再误触发。

### 构建与验证（Android `2.16.2 / 91`）
- 重生成 3 套商用 `Noto Sans SC` 字体子集（各 `1,334` 字形、`0` 缺字）。
- `:app:testReleaseUnitTest` **`91/91` 全部通过（15 套件，0 失败/错误/跳过，新增 `ActiveSlots.hitUsable` 空槽穿透、左上角状态牌穿透与 `scaleAlpha` 断言）**；`:app:lintVitalRelease` 0 错误；16KiB `zipalign -c -P 16 4` 与 APK v2/v3 验签通过（沿用证书 SHA-256 `4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`）；`MAP_PNG_COUNT=160`、`LEAK_SCAN_HITS=0`、`inspect_apk.py` 为 `unmodified`。
- 最终产物：`液态战争重制版_2.16.2_Android.apk`（`622,121,323` 字节，约 `593.30 MiB`，SHA-256 `29afa1c83529ff184327991797f8b5f3efa1b2f06f36a37132d662a7530bcb96`）。
- 实体真机 **`OnePlus PKG110`（Android 17 / API 37，`2376×1080` 横屏）** 覆盖安装验证通过（不卸载、保留本地数据）：逐张审看 14 张截屏，确认更新说明无缺字、主菜单 `2.16.2` 正常、2D 据点争夺常态/按住全员半隐/暂停/1.5x 倍速/3 旗/点击 `×0` 冻结槽与左上角状态牌穿透落旗（4/5 号旗）/设置 `触控半隐：开`/返回键保持暂停/切回跟随清旗/道具图鉴打开/无道具模式隐藏 4 空槽/Godot 3D 远征实时 HUD 全部正常；`dumpsys gfxinfo` 采样 `9,286` 帧、卡顿 `57` 帧（`0.61%`），CPU `50th=7ms / 90th=13ms / 99th=19ms`，GPU `50th=3ms / 90th=10ms / 99th=16ms`。

# 2.16.1 Android 正式版（2026-12-18，Android `versionCode 90`；Windows x64 保持 `2.16 / 89`）

> 本次为 **Android 端全量界面 UI 焕新与真机验收修复版**，沿用用户要求**不做瘦身**（完整保留 `arm64-v8a / armeabi-v7a / x86 / x86_64` 四架构、全部 160 张地图 PNG 与商用 `Noto Sans SC` SIL OFL 1.1 字体）；Windows x64 保持已验证的 `2.16 / versionCode 89` 不变。

### 「深海液态战术台」（Style A）全量 UI 重构与新图标
- **同风格自适应应用图标**：全新设计深海玻璃发光液滴图标（`launcher_foreground.png`、`launcher_background.xml` 径向渐变、`launcher_monochrome.png` 单色主题图标及 10 张传统 `mipmap-*` 图标），经 `OnePlus PKG110` ColorOS 实机桌面与 108dp/圆/圆角矩形/单色蒙版逐一核验无裁切。
- **主菜单重构（`MainMenuView.java` / `MenuSkin.java`）**：紧凑顶栏（液滴标识 + `LIQUID WARS` + 版本胶囊 + 3 枚玻璃辅助胶囊）、左侧 37% 流体漩涡主视觉卡（含微幅呼吸动效与 `开始单人对战` 主按钮，尊重系统减弱动态效果开关）、右侧 63% 2+3 磨砂玻璃模式矩阵（`据点争夺` 琥珀旗标、`大地图模式`、`3D模式` 优化中徽章、`观战 AI`、`道具沙盒`）与底部「本地联机」横条（`Wi-Fi 联机` / `蓝牙联机`），在 `792×360 dp`（`2376×1080`）横屏下一屏完整展示不裁切。
- **开局设置页重构（`single_game_setup.xml` / `SinglePlayerGameSetupActivity.java` / `OperationMode.java` / `DifficultyPicker.java`）**：悬浮圆形切图箭头与底部地图名胶囊（点击直开地图选择弹窗）+ 连续圆角描边 + 2×2 发光翡翠绿战术开关（擒王/基因/2D 战争迷雾/风暴收缩圈）+ 三段式道具模式条（标准全道具/平衡竞技/无道具纯净）+ 右侧紧凑玻璃表单（含阵营色点与并排 `开始对局` / `观战 AI` 按钮，观战入口自动隐藏重复按钮），无需滚动即可一屏勾选迷雾/风暴与点击全部选项。
- **全量次级页面、弹窗与 2D 战场 HUD 统一**：`instructions.xml` / `InstructionDiagramView.java`（顶栏 `检查浩科版更新` 绿框胶囊 + `浩科工具站` 胶囊 + 三张等高玻璃示意图卡 + 底部左右双栏规则/开源归属卡）、`multiplayer_menu.xml` / `bluetooth_menu.xml` / `lan_room_row.xml` / `multi_game_setup.xml` / `client_game_setup.xml`、`GameSupportActivity`、`ModelSettingsActivity`、`ReleaseNotesHost`、`MatchIntroView`、`TacticalModes` 3 选 1 基因卡、`JoystickOverlay` 设置面板、`ActiveSlots` 与 3D 远征弹窗统一玻璃描边与深海翡翠绿/琥珀/珊瑚配色；2D 战场顶栏芯片新增描边与风暴警告高亮，底栏整合为统一玻璃指挥坞（`插旗/跟随` 实心绿、`阵型` 绿框、`停止` 珊瑚框）。

### 真机验收发现并修复的问题（`OnePlus PKG110`）
- 修复 `2.16` 实机 `360dp` 高横屏主菜单 `Wi-Fi 联机 / 蓝牙联机` 仅露出 46px 被裁切问题，并补充 `w792dp-h360dp-land-xxhdpi` 单元测试断言。
- 修复「阵型」弹窗第 4 按钮 `清除全部旗帜` 被压扁成灰条（改为 `ScrollView` 内 2×2 网格）。
- 修复据点争夺模式下「战术暂停」横幅及「擒王成功/溃散」横幅与「控点」栏重叠（三层动态错位避让）；「控点」栏新增队伍分隔与编号；顶栏倍速/缩放改标 `速1x / 镜1.0x`。
- 修复插旗数字与旗杆重影（旗杆上移至圆环上方、有旗时隐藏重复 `drawFollowTargets`）及切换离插旗模式残留旧旗。
- 修复暂停状态下打开摇杆/画面设置后按返回键先解除暂停而非先关闭设置面板（调整 `GameActivity` `requestLeaveMatch()` 优先级）。
- 修复 3D 远征居中视角下开局倒计时卡遮挡「你在这里」标记（阈值由 `155dp` 扩至 `202dp` 自动侧移避让）。
- 提亮局内帮助、3D 指南、道具图鉴与观战停止 API 弹窗按钮对比度，并为全部可滚动区域开启常驻滚动条；收紧 Wi-Fi 顶栏副标题胶囊与开局右侧表单高度；统一 `ui_play` 为实心三角并将 3D 载入底色统一为 `#0B151A`。

### 构建与验证（Android `2.16.1 / 90`）
- 重生成 3 套商用 `Noto Sans SC` 字体子集（各 `1,325` 字形、`0` 缺字）；归档本地设计工作台 v2 五画板规范至 `docs/game/ui-2.16.1/`（不含 `.collab.sqlite3`）。
- `:app:testReleaseUnitTest` **`90/90` 全部通过（15 套件，0 失败/错误/跳过）**；`:app:lintVitalRelease` 0 错误；16KiB `zipalign -c -P 16 4` 与 APK v2/v3 验签通过（沿用证书 SHA-256 `4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`）；`MAP_PNG_COUNT=160`，`LEAK_SCAN_HITS=0`。
- 最终产物：`液态战争重制版_2.16.1_Android.apk`（`622,113,131` 字节，约 `593.29 MiB`，SHA-256 `dadd922c884c2aeb292794e680f4804ea94116b2a332fa9071dd25e37d6a29ef`）。
- 实体真机 **`OnePlus PKG110`（Android 17 / API 37，`2376×1080` 横屏）** 覆盖安装验证通过（不卸载、保留本地数据）：逐张审看桌面图标、主菜单、更新说明、玩法说明、支持游戏、Wi-Fi/蓝牙大厅、房间设置、据点争夺开局、地图选择、3D 弹窗、基因选卡、2D 迷雾/风暴/据点战场、战术暂停、2×2 阵型、3 旗与切离清除、帮助、设置、道具图鉴、道具沙盒与 Godot 3D 实景；终版回归 `APP_BAD_COUNT=0`；工作台视觉审计（`16:9` 原稿 vs `2.2:1` 实拍）：首页 `85.46`（色彩 `91.70`）、Wi-Fi 大厅 `86.89`（色彩 `92.19`）、玩法说明 `82.43`（色彩 `91.10`）、开局设置 `81.02`（色彩 `88.71`）、战场 HUD `75.21`（结构 `78.50`）。

# 2.16 双端正式版（2026-12-17，Android & Windows x64，versionCode 89）

> 本版按用户要求**不做瘦身**，完整保留 Android 四架构（`arm64-v8a / armeabi-v7a / x86 / x86_64`）与全部 160 张地图 PNG、Windows 全套 59 张真 2K/4K 地图以及商用 `Noto Sans SC`（SIL OFL 1.1）字体。

### 共享 C++ 核心与玩法升级（双端同步）
- **2D 实时战争迷雾与风暴缩圈**：开放 `FLAG_FOG`（`128×80` 平滑迷雾网格，经典/大图视野自适应，同步遮蔽敌军粒子、引力线、道具点位与小地图敌方点位；战败或观战自动解除）与 `FLAG_TERRAIN_STORM`（2D 安全区中心 `30%–70%` 随机、30 秒后开始收缩并持续清理圈外粒子）；原 3D 地形移速/防御仍仅限 3D 模式。
- **残局防偷大招与极小残兵自动溃败（单人/本地）**：新增 `FLAG_ENDGAME_FAIR`（仅单人/本地非沙盒启用，联机 `flags==0` 保持与 `2.15` 协议 33 完全一致的位级兼容）。总兵力 `>= 120` 时，残存 `< 15` 颗或 `< 5%` 的队伍无法吞噬并抢占高影响力大招道具（冻结/死亡/无敌/重置/主动冻结/主动黑洞/半数蒸发）；非远征模式下 `<= 40` 颗且 `< 1.5%` 持续 10 秒未增长自动投降归并至场上最大非同盟存活队伍。
- **道具模式三档开关**：新增 `FLAG_NO_ITEMS`（纯战术无道具，保持对局计时）与 `FLAG_BALANCED_ITEMS`（平衡道具池，剔除重置/死亡/因果律/结界/半数蒸发等极端翻转项）。
- **吞噬/夹击只读视觉遥测**：`ModesExt::snapshot` 尾部追加 12-int 可选遥测段（`TELEMETRY_MAGIC`，零 RNG 与规则影响），输出 `3.0s` 滚动净兵力变化与节流夹击/围杀爆发事件（`surround >= 3` → `夹击!`，`>= 5` → `围杀!`）。

### Android 2.16（`versionCode 89`）
- **修复「玩法说明」必现闪退并重写双语规则**：新增轻量矢量示意图控件 `InstructionDiagramView`，替换 `instructions.xml` 中 3 处已删除的旧 `ArenaArtView` 标签；重写中英文玩法说明与局内帮助，明确真实吞噬机制（非 1:1 互换，4 次命中扣 3 点生命 + 后排友邻每步约 4% 回复，因此凹阵夹击占优），并更新许可归属与 GPL 源码仓库/3 年书面承诺说明。
- **启动与 GL 兼容性加固（针对 vivo / 鸿蒙 4.2 等机型）**：全部 11 个 Activity 扩展 `configChanges`；`LocalizedActivity` 克隆基础 `Configuration`、保护 insets 并安装仅落盘本地 `last_crash.txt` 的崩溃记录（绝不上报）；`MainMenuActivity` / `InstructionsActivity` / `SinglePlayerGameSetupActivity` 保护 `requestWindowFeature` 并增加一次性本地崩溃日志复制弹窗；`GameActivity` 将 `WindowInsetsControllerCompat.hide` 移至 `super.onCreate` 之后；`SmoothConfigChooser` 加入 `gl-compat` MSAA=0 崩溃回退；`MyGLSurfaceView` 增加 500ms `framePending` 看门狗与首帧确认；`DisplayFrameRate` 包裹 `setAttributes`。
- **主菜单 3×2 直达、单手插旗与预设阵型、倍速与暂停、战场可读性**：主菜单重构为 3×2 卡片网格，新增醒目「据点争夺」与「道具沙盒」直达入口；单人开局新增 2D 战争迷雾/风暴圈勾选与 3 档道具模式；单人局内支持 `0.5x / 1x / 1.5x / 2x` 倍速与非阻塞战术暂停下令（返回键恢复暂停）；底栏新增 `插旗` 模式（最多 5 面可点按/拖动/移除持久锚点）与 `阵型` 预设菜单（合兵/两翼钳形/半月凹阵/清旗）；顶栏改用纯 Canvas 绘制按钮避免 emoji 豆腐块；道具放大并带分类光环与双字简称标签；极少残兵（`< 3%` 或 `<= 30`）显示脉冲雷达圈，同步显示 `夹击!/围杀!` 飘字、`3秒` 净变化与溃败横幅。
- **构建与验证**：重生成 3 套 `Noto Sans SC` 字体子集（各 1,303 字形、0 缺字）；修复 5 处多 `%` 字符串 `formatted="false"` 警告；Gradle `:app:testReleaseUnitTest` `89/89` 全部通过（含新增 `instructionsActivityOpensWithoutCrash` 与 3×2 菜单断言）、`:app:lintVitalRelease` 0 错误、16KiB `zipalign` 与 APK v2/v3 验签通过；沿用包名 `com.xenris.liquidwarsos.haoke` 与正式证书（SHA-256 `4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede`），最终 APK `621,776,082` 字节（约 `592.97 MiB`），SHA-256 `e10ab135607fdf8be1b4f53bd755f37f744034628d22bb2156db4c5a418b42aa`。本轮无 USB 实体安卓机接入，实体真机运行记为 `NOT TESTED`。

### Windows x64 2.16（`versionCode 89`）
- **双端玩法与 UI 同步**：主菜单升级为 3×2 卡片网格并新增「据点争夺」直达入口与「关于与 2.16」可滚动说明窗（含真实吞噬规则、GPL-3.0 与源码链接、3 年书面承诺与 `Noto Sans SC` 致谢）；开局弹窗同步加入 2D 战争迷雾/风暴圈勾选与 3 档道具模式；局内新增 `0.5x / 1x / 1.5x / 2x` 倍速芯片与 `[` / `]` 快捷键（联机锁定、`\` 切粒子大小）、非阻塞战术暂停横幅（`P` 键，暂停时禁用悬停跟随）、底部快捷阵型栏（`合兵 / 钳形 2 / 凹阵 3 / 围剿 5`，`X` 键循环 2/3/5 点阵型，同步上移主动道具栏防遮挡）、2D 迷雾叠加与回放重拉、风暴圈与内圈、道具分类外圈与简称、尊重迷雾与隐身的残兵雷达圈、`夹击!/围杀!` 火花与飘字、`3秒` 净变化与溃败横幅；GDExtension 2D 粒子与火花接口同步遵守战争迷雾遮蔽。
- **额外修复**：顺带修复既有 `battle_2d.gd` `draw_minimap` 小地图协议解析错误（正确按 `0x4c575349` 5-int 头 + stride 4 解析，小地图实时显示各队兵点）；修复 Godot 4.7 中 `const SPEED_STEPS` 使用 `PackedFloat32Array` 引发的 GDScript 解析错误。
- **构建与验证**：`test_v216_core.gd` 4/4 核心检查通过、LAN v33 回环测试通过；Inno Setup 6 双语正式安装器 `695,330,584` 字节（约 `663.12 MiB`），SHA-256 `e5a2012e140b45a2aac9f1c1df32f82c8b74f69e5b4e5b2531a9c4c2295b9deb`，`CN=Haoke Tools` + DigiCert RFC3161 正式签名；Windows 实机完成隔离静默安装、5 组截图（中/英主菜单、`battle_2d`、`battle_2d_v216`、`battle_2d_fx`，全部 `exit=0`、`0 ERROR` 且逐张视觉复核）、覆盖升级保数据与官方卸载保数据验收。

# 2.15 Windows PC 正式版（2026-12-14，Windows x64）

- **全套 59 张真 2K/4K 16:9 电脑端立体沙盘地图**：49 张经典图升级 `2560×1440`（`960×540` 网格）+ 10 张 4 倍大图升级 `3840×2160` 四瓦片（`1920×1080` 网格），16:9 屏幕满屏零黑边；跨平台 Wi-Fi 局域网联机（TCP 51055 / UDP 51056，协议 33）自动回落兼容安卓 2.15 网格。
- **镜面液态水银流体与 142.8Hz 丝滑动态渲染**：GPU 流体融合高光、拉丝触须、地面阴影、白热交战火花、23 种矢量发光道具、引力折射黑洞、悬浮金色皇冠王核与地形动态氛围粒子；移除旧 3D 模式。
- **纯正 PC RTS 零冲突键鼠体系**：左键点控/拖拽、`F` 键切自由悬停、右键 2–5 点均分、`Space` 合兵、`S/G` 固守、`X` 3/5 点包抄、`F1~F5` 锚点定位、光标中心缩放、小地图右键下令与 `1/2/3/4` 主动道具热键（可选 MOBA `QWER`）。
- **全新 V4 纯公平宗师级 AI（零作弊）**：纯地形无权 BFS 全图导航、反杀偷王、薄弱侧切王穿透、冻结/无敌锁杀、反领先合围与精确道具争夺算账。
- **原生浩科跨平台 v2 签名更新与双语正式安装器**：纯 C++17 RFC 8032 Ed25519 + Win32 Authenticode + WinHTTP 前台单飞核验（通过 104 项官方夹具与生命周期测试）；Inno Setup 6 双语安装器（`695,313,040` 字节，SHA-256 `8a9ac65692e1e9ab067a224d4735ff18243b4b49ab7708b51660fe900dc8dfd2`），`CN=Haoke Tools` + DigiCert RFC3161 正式签名，实机安装/启动/升级保数据/卸载验收通过。

# 2.15 正式版（2026-12-10，Android）

- **多指平均分兵与防误触重做**：2–5 指按下时改为基于容量约束 Power-Diagram 的空间均等配额分配（五指即刻均分每指 20% 且互不交叉）；抬指即时重均分，遇系统手势中断保留峰值分兵落点；修复首指轻擦边缘 HUD 锁死多指的问题；多指生效时显示 `1..5` 编号准星环。
- **地图边缘吞兵与岩缝卡死根治**：修复 `Operations::target()` 在贴墙死角返回 `(-1,-1)` 永久冻结粒子的漏洞；为直接跟随与多指分兵加入按需粗网格 BFS 绕障流场及粒子级 `90°/135°` 贴墙脱困滑行。
- **手机小屏可视化与防遮挡升级**：开放 2D 经典地图画幅缩放（`1.0x / 1.35x / 1.75x`，含主力平滑跟随与小地图联动）、粒子大小调节（标准 / 大颗 / 超大）、指尖防遮挡向上偏移准星（关闭 / 轻偏 / 强偏）与指挥时底栏自动半隐，统一集成至局内「设置」并持久化保存。
- **2D / 3D 人机 AI 全面增强并新增纯公平「宗师」极限档**：修复 `AiController` 拦截 2D 主动道具 `-5` 指令码导致电脑放不出主动技能的隐蔽漏洞；2D 困难/宗师解锁无迷雾全图公平视野、毫秒级高频微操、敌军速度追踪提前量截击、3–4 路均等分兵立体合围、第三方混战渔翁收割、王核盾墙阻截与黑洞+净化连招；3D 远征同步新增难度选择器并提速至 160ms（宗师），大幅提高中央产兵主据点争夺权重并支持 3–4 路立体包夹；外接大模型放宽响应超时至 9s/10.5s、标注 DeepSeek 实验属性并避开慢推理模型、默认开启“超时/报错由本地 AI 临时托管”开关。
- **彻底清理历史旧界面、死代码与废弃旧 3D 资产**：移除旧 `main_menu.xml`、`ArenaArtView`、`StickLayout`、`TouchCursor`、`ruins_trial_ready` 调试弹窗、`assets/emotes/`、旧 `ai_tactics` 静态库以及两代已被 Godot 取代的旧 3D 渲染器与 `garden3d/tile*`、`garden3d/live/*` 资产，`garden_live.cpp` 净化为纯 Godot 3D 数据桥，最终 APK 净瘦身约 `50.8 MiB`。
- 补齐简中/英文与繁中简中回退文案及商用 Noto Sans SC 字体子集（0 缺字）；Release `88`，沿用既有包名 `com.xenris.liquidwarsos.haoke` 与正式发布证书。

# 2.14 正式版（2026-11-27）

- 新增四大可选拓展战术玩法：擒王模式（双倍防御+翻倍血量高耐久王核，斩首收编全军）、3D 战略地形与潮汐安全圈收缩、3D 实时战争迷雾云层、开局液态基因（5 选 3 挑 1）。
- 原「死亡时间」重做并更名为「半数蒸发」主动道具，进入右下角第 4 主动槽（经典 2D、大地图与 3D 远征通用），最多叠 10 个、冷却 45 秒，一键削减场上所有非无敌敌军 50% 粒子并保留王核。
- 2D 道具图鉴新增「沙盒试用」入口，点击即可在独立沙盒对局中逐一试用全部道具。
- 完成 3D 模式连续 5 轮实机画质、特效与 HUD 防遮挡打磨；补齐商用 Noto Sans SC 字体子集新增汉字覆盖。
- Release 87，沿用原包名与既有正式证书；已于 2026-11-28 完成浩科网站同步、客户端签名更新发布及 GitHub 对应源码 Release（`v2.14`）。

# 2.13 正式版（2026-11-18）

- 两侧摇杆共用原跟随触点；摇杆模式地图普通点击隔离，主动道具仍可使用。
- 设置移到帮助右侧，2D/大地图/3D一致，小地图原位置不变。
- 保存摇杆位置、大小、灵敏度及各模式开局选择；同签覆盖升级不重置。
- Release 86，原包名与签名，68项测试及MuMu1覆盖检查通过。客户端更新通知等待网盘上传后明确指令。

# 2.07 本地正式版（2026-11-18）

- 可选摇杆移动指挥点，经典/3D共用，松手保留目标，默认仍为跟随。
- 黑洞前1.5秒预警、1秒渐进、吸入放慢，增加细引力线；仍被障碍阻挡且可净化。
- 吞噬声音使用用户提供素材，黑洞保留暗涡。
- 正式包77，原包名/签名；公网账号与匹配保持移除。更新通知、网站及GitHub发布待用户后续指令。

# 2.04

移除经典和 3D 公网联机、好友房、匹配、游客注册、邮箱注册登录和密码重置。Wi-Fi 多人对战仅允许直连局域网地址。保留蓝牙、单机和本地 3D 远征。正式包沿用已有签名，versionCode 74。

# 2.03 · 2026-11-17

沿用正式签名和包名，Android versionCode 73。3D 使用经典粒子、560 格默认远景及自然林地外观，主菜单提示仍在优化。公网大厅重排；加入时输入房间码，创建后显示自动生成的码。经典公网同步减少等待阻塞；新增支持游戏和浏览器打开 QQ 群邀请。客户端更新通知待用户上传网盘后另行发布。

# 1.94 · 2026-11-16

Formalizes the accepted 1.93 gameplay and Godot/HUD/devouring effects, retains publisher identity, adds English fallback for new HUD, protects Godot JNI/reflected methods from R8. Version64, protocol193. Client-update notification explicitly deferred.

# 1.85 正式版 · 2026-11-14

整合1.80–1.85的据点/分队路线、长按跟随、10秒道具、音效、弱化HUD、公网匹配/AI补位/表情、密码与验证码重置、联机UI、全面屏及系统分享。新增仅安全前台检查的签名更新。版本55，协议30，原发布证书。详细范围、证据与边界见 README 和 docs/game/formal-1.85/RELEASE.md。

# 更新记录 / Changelog

##1.79 · 2026-11-08

离线本地战术AI增强；保留1.78触屏与镜头。修正卡边缘与传送隐藏占位读取；错峰规划、地形和道具边缓存。现有战斗规则、协议28、权限、依赖和地图素材不变。

标准/困难战术更新，休闲保留。192局真实核心对照和MuMu2检查，失败与限制见docs/game/local-ai-1.79/RESULT.md。来源、构建及原件同时发布，未进行客户端通知。

Offline tactical AI improvement; existing camera, authoritative rules and assets retained. See the bilingual README and evidence report for measured scope and limitations.
