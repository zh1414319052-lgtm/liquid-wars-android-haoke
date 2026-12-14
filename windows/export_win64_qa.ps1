# SPDX-License-Identifier: GPL-3.0-or-later
# Full reproducible build + export of Liquid Wars OS 2.15 Windows x64 QA build.
$ErrorActionPreference = "Stop"

$winDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$srcRoot = Split-Path -Parent $winDir
$deliverRoot = Split-Path -Parent $srcRoot
$projDir = Join-Path $winDir "project"
$androidAssets = Join-Path $srcRoot "app\src\main\assets"
$outDir = Join-Path $deliverRoot "液态战争重制版_2.15_Windows_x64_QA"
$godotExe = "D:\Tools\Godot\4.7.2\Godot_v4.7.2-stable_win64_console.exe"

# 1. Ensure native C++ DLL & 2D/font assets are up to date
& (Join-Path $winDir "native\build_native.ps1")
& (Join-Path $winDir "sync_assets.ps1")

# 2. Clean contents inside output directory (keeps outer folder intact so an open Explorer window never causes SMB DELETE_PENDING)
if (Test-Path $outDir) {
    Get-ChildItem -LiteralPath $outDir -Force -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
} else {
    New-Item -ItemType Directory -Force -Path $outDir | Out-Null
}

# 3. Export Windows x64 Release executable via Godot 4.7.2
$outExe = Join-Path $outDir "液态战争重制版.exe"
Write-Host "Exporting Windows x64 executable to $outExe ..."
& $godotExe --headless --path $projDir --export-release "Windows Desktop" $outExe
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $outExe)) {
    throw "Godot Windows Desktop export failed (code $LASTEXITCODE)"
}

# 4. Ensure native GDExtension DLL is beside the executable (and bin/ fallback if Godot references it)
$dllSrc = Join-Path $projDir "bin\liquidwars_win64.dll"
$dllDstRoot = Join-Path $outDir "liquidwars_win64.dll"
if (-not (Test-Path $dllDstRoot)) {
    Copy-Item -Force $dllSrc $dllDstRoot
}

# 5. Copy runtime data assets (maps, 2D active-item icons, audio, licenses) + PC 2K/4K 16:9 maps_pc into data/
$dataDst = Join-Path $outDir "data"
New-Item -ItemType Directory -Force -Path $dataDst | Out-Null
foreach ($sub in @("maps", "audio", "licenses")) {
    $fromSub = Join-Path $androidAssets $sub
    $toSub = Join-Path $dataDst $sub
    if (Test-Path $fromSub) {
        robocopy $fromSub $toSub /E /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) {
            throw "robocopy failed copying $sub (code $LASTEXITCODE)"
        }
    }
}
# Copy ONLY the 5 small PNGs used by 2D active item bar & Black Hole VFX (no 3D garden3d data!)
$expDst = Join-Path $dataDst "expedition"
New-Item -ItemType Directory -Force -Path $expDst | Out-Null
foreach ($png in @("freeze.png", "cleanse.png", "black-hole.png", "death.png", "black-hole-atlas.png")) {
    $pSrc = Join-Path $androidAssets "expedition\$png"
    if (Test-Path $pSrc) {
        Copy-Item -Force $pSrc (Join-Path $expDst $png)
    }
}
$pcMapsSrc = Join-Path $winDir "pc_maps"
$pcMapsDst = Join-Path $dataDst "maps_pc"
if (Test-Path $pcMapsSrc) {
    robocopy $pcMapsSrc $pcMapsDst /E /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) {
        throw "robocopy failed copying pc_maps (code $LASTEXITCODE)"
    }
}

# 6. Write concise QA playtest guide
$guide = @"
液态战争重制版（Liquid Wars OS）2.15 Windows x64 电脑版 · QA 测试版（2K/4K 16:9 地图 + 镜面液态水银）
====================================================================================================
双击「液态战争重制版.exe」即可直接游玩（纯绿色免安装，无需联网/账号，静态编译零 VC++ 运行库依赖）。

【电脑端专属视觉与性能升级】
- 全套 59 张 2K 16:9 立体沙盘地图（2560×1440，960×540 网格）+ 10 张 4K 四瓦片 4 倍超大地图（3840×2160，1920×1080 网格），16:9 屏幕满屏零黑边。
- 镜面液态水银（Anodized Liquid Chrome Mercury）着色器 + 142.8Hz 微步插值丝滑流淌，支持拉丝触须、独立水珠、地面投影、白热交战焊缝与细涟漪火花。
- 完整保留 23 种矢量发光道具、悬浮金色王核皇冠、引力扭曲黑洞、地形动态氛围粒子、宗师级公平 AI 与 23 种道具沙盒试玩。
- 跨平台 Wi-Fi 局域网联机：自动回落兼容安卓 2.15 原版网格，确保电脑与手机同 Wi-Fi 帧同步零断连。

【PC RTS 零冲突键鼠操作（默认方案，可在主菜单/局内设置随时切换）】
- 鼠标左键单击：下达持续行军目标（松手继续进军不累手）；按住左键拖动可实时牵引微调；双击左键合兵至光标处
- 鼠标右键单击：快速放下第 2~5 枚发光分兵锚点（2.15 功率图实时均分兵力）；右键点已有锚点移除；拖动锚点微调位置
- F：一键切换「RTS 精准点控 / 经典 PC 自由悬停跟随」模式
- Space（空格）：一键合兵收束至当前鼠标位置
- G（或经典全览 S / Shift+S）：原地收缩驻守（向己方主力质心收拢固守）
- X：在光标处一键展开 3 点扇形包抄阵型（再按切 5 点环形围剿）
- F1~F5：快速将第 1~5 号分兵锚点定位至当前鼠标位置
- 滚轮：以鼠标光标为中心无级缩放；中键拖拽 / WASD / 方向键 / 边缘滚屏：顺滑平移镜头
- H / Home：一键居中聚焦己方主力/王核 | C：切换镜头跟随开关
- 小地图：左键点/拖瞬移镜头，右键直接向目标战区下达行军或分兵指令
- 主动道具（默认 RTS 零冲突）：1 极寒冻结 / 2 净化解冻 / 3 引力黑洞 / 4 半数蒸发（设置中可一键切 MOBA QWER 方案）
- Q：瞬移瞄准/响应待选卡牌 | Tab（按住）：实时战术记分板
- P：暂停 | F11：全屏 | Esc：取消瞄准或打开设置/暂停菜单

【与安卓 2.15 手机跨平台 Wi-Fi 联机】
- 电脑与手机连在同一个 Wi-Fi 路由器下（若弹出 Windows 防火墙提示，请允许「专用网络」访问）：
  - 电脑建房：主菜单 → Wi-Fi 局域网联机 → 开放局域网房间（UDP 51056 广播 + TCP 51055），手机端自动搜到或输入电脑局域网 IP 加入。
  - 手机建房：手机端开房后，电脑端自动发现点击加入或手动输入手机 IP 直连。

开源协议：GPL-3.0-or-later | 商用字体：Noto Sans SC (SIL OFL 1.1)
"@
[System.IO.File]::WriteAllText((Join-Path $outDir "电脑版QA测试说明.txt"), $guide, [System.Text.UTF8Encoding]::new($false))

$exeItem = Get-Item $outExe
$dllItem = Get-Item $dllDstRoot
$pckItem = Get-Item (Join-Path $outDir "液态战争重制版.pck")
$totalBytes = (Get-ChildItem -Recurse -File $outDir | Measure-Object -Property Length -Sum).Sum
$sha = (Get-FileHash -Algorithm SHA256 $outExe).Hash.ToLowerInvariant()

Write-Host ("EXPORT_QA_OK exe={0:N0}B pck={1:N0}B dll={2:N0}B total={3:N2}MiB sha256={4}" -f $exeItem.Length, $pckItem.Length, $dllItem.Length, ($totalBytes / 1MB), $sha)
