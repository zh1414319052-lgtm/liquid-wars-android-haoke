# SPDX-License-Identifier: GPL-3.0-or-later
# Build native Windows x64 GDExtension DLL directly from canonical C++ game core.
$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$windowsDir = Split-Path -Parent $scriptDir
$buildDir = Join-Path $scriptDir "build"
$outDllDir = Join-Path $windowsDir "project\bin"

New-Item -ItemType Directory -Force -Path $buildDir | Out-Null
New-Item -ItemType Directory -Force -Path $outDllDir | Out-Null

$vcvars = "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if (-not (Test-Path $vcvars)) {
    throw "Cannot find vcvars64.bat at $vcvars"
}

# Use relative ASCII paths inside response file so cl.exe handles Chinese parent directories cleanly.
$relApp = "..\..\app\src\main\cpp\application"
$relAclib = "..\..\app\src\main\cpp\aclib"

$sources = @(
    "gdext_bridge.cpp",
    "haoke_updates_win.cpp",
    "win_shims\assets.cpp",
    "$relAclib\lodepng.cpp",
    "$relApp\ai.cpp",
    "$relApp\dot.cpp",
    "$relApp\expedition.cpp",
    "$relApp\garden_live.cpp",
    "$relApp\garden_scene.cpp",
    "$relApp\info.cpp",
    "$relApp\items.cpp",
    "$relApp\local_tactics.cpp",
    "$relApp\map.cpp",
    "$relApp\modes_ext.cpp",
    "$relApp\move.cpp",
    "$relApp\operations.cpp",
    "$relApp\player.cpp",
    "$relApp\random.cpp",
    "$relApp\spiral.cpp",
    "$relApp\state.cpp",
    "$relApp\visual_texture.cpp"
)

$rspFile = Join-Path $buildDir "cl_args.rsp"
$rspLines = @(
    "/nologo",
    "/O2",
    "/MT",
    "/EHsc",
    "/MP",
    "/std:c++17",
    "/utf-8",
    "/D_USE_MATH_DEFINES",
    "/DNOMINMAX",
    "/D_CRT_SECURE_NO_WARNINGS",
    "/DLW_MAP_CATALOG_OVERRIDE",
    "/FIwin_shims/map_catalog.hpp",
    "/W2",
    "/wd4244",
    "/wd4267",
    "/wd4305",
    "/Iwin_shims",
    "/I$relApp",
    "/I$relAclib",
    "/I.",
    "/Fobuild\",
    "/Fe..\project\bin\liquidwars_win64.dll",
    "/LD"
)
foreach ($s in $sources) {
    $rspLines += $s
}
$rspLines += "/link"
$rspLines += "/IMPLIB:build\liquidwars_win64.lib"
$rspLines += "winhttp.lib"
$rspLines += "bcrypt.lib"
$rspLines += "crypt32.lib"

[System.IO.File]::WriteAllLines($rspFile, $rspLines, [System.Text.UTF8Encoding]::new($false))

Push-Location $scriptDir
try {
    $cmd = "`"$vcvars`" >nul && cl.exe @build\cl_args.rsp"
    Write-Host "Building ..\project\bin\liquidwars_win64.dll (MT static CRT) ..."
    cmd.exe /d /s /c $cmd
    if ($LASTEXITCODE -ne 0) {
        throw "MSVC build failed with exit code $LASTEXITCODE"
    }
} finally {
    Pop-Location
}

$outDll = Join-Path $outDllDir "liquidwars_win64.dll"
$item = Get-Item $outDll
Write-Host ("SUCCESS: {0} ({1:N0} bytes)" -f $item.FullName, $item.Length)
