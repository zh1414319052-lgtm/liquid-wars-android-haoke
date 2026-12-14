# SPDX-License-Identifier: GPL-3.0-or-later
# Sync 2D item/VFX assets, SIL OFL 1.1 Noto Sans SC font and app icon into Windows project.
$ErrorActionPreference = "Stop"

$winDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$srcRoot = Split-Path -Parent $winDir
$godotSrc = Join-Path $srcRoot "app\godot"
$projDir = Join-Path $winDir "project"
$pcFontsDir = Join-Path $projDir "pc\fonts"

New-Item -ItemType Directory -Force -Path $projDir | Out-Null
New-Item -ItemType Directory -Force -Path $pcFontsDir | Out-Null

# 1. Sync ONLY 2D-used vector item icons & 2D VFX atlas from app/godot/assets (no 3D scenes/GLBs!)
$itemsSrc = Join-Path $godotSrc "assets\classic-items"
$itemsDst = Join-Path $projDir "assets\classic-items"
if (Test-Path $itemsSrc) {
    robocopy $itemsSrc $itemsDst /E /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) {
        throw "robocopy failed syncing classic-items (code $LASTEXITCODE)"
    }
}
$vfxAtlasSrc = Join-Path $godotSrc "assets\visual3d\vfx_atlas.png"
$vfxAtlasDstDir = Join-Path $projDir "assets\visual3d"
if (Test-Path $vfxAtlasSrc) {
    New-Item -ItemType Directory -Force -Path $vfxAtlasDstDir | Out-Null
    Copy-Item -Force $vfxAtlasSrc (Join-Path $vfxAtlasDstDir "vfx_atlas.png")
}

# 2. Copy commercially licensed Noto Sans SC Variable Font (SIL OFL 1.1)
$fontCandidates = @(
    (Join-Path $srcRoot "art\source\free-maps-1.60\fonts\NotoSansSC-VF.ttf"),
    "C:\Windows\Fonts\NotoSansSC-VF.ttf"
)
$fontFound = $null
foreach ($c in $fontCandidates) {
    if (Test-Path $c) { $fontFound = $c; break }
}
if (-not $fontFound) {
    throw "Required commercial-free font NotoSansSC-VF.ttf (SIL OFL 1.1) not found!"
}
$fontDst = Join-Path $pcFontsDir "NotoSansSC-VF.ttf"
if (-not (Test-Path $fontDst) -or (Get-Item $fontDst).Length -ne (Get-Item $fontFound).Length) {
    Copy-Item -Force $fontFound $fontDst
}

# 3. Copy app icon for window icon & branding
$iconCandidates = @(
    (Join-Path $srcRoot "app\src\main\res\mipmap-xxxhdpi\ic_launcher.png"),
    (Join-Path $srcRoot "app\src\main\res\mipmap-xxhdpi\ic_launcher.png"),
    (Join-Path $srcRoot "app\src\main\res\drawable-nodpi\launcher_foreground.png")
)
foreach ($ic in $iconCandidates) {
    if (Test-Path $ic) {
        Copy-Item -Force $ic (Join-Path $projDir "pc\icon.png")
        break
    }
}

Write-Host "SYNC_ASSETS_OK font=$fontFound"
