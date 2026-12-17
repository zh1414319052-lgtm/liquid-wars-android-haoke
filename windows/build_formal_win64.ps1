# SPDX-License-Identifier: GPL-3.0-or-later
# Reproducible Formal Windows x64 Release Build + Authenticode Signing + Inno Setup 6 Installer.
# Reads shared signing certificate & password strictly in memory from Z:\password (or \\192.168.31.28\Home1\password).
# Never logs, prints, or stores signing passwords in source, build artifacts, or command output.
param(
    [string]$OutDir = "",
    [string]$StageDir = ""
)

$ErrorActionPreference = "Stop"

$winDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$srcRoot = Split-Path -Parent $winDir
$deliverRoot = Split-Path -Parent $srcRoot
$projDir = Join-Path $winDir "project"
$androidAssets = Join-Path $srcRoot "app\src\main\assets"
$issPath = Join-Path $winDir "installer\liquidwars_setup.iss"

if ([string]::IsNullOrWhiteSpace($StageDir)) {
    $StageDir = Join-Path $env:LOCALAPPDATA "Temp\LW_Formal_216_Stage"
}
if ([string]::IsNullOrWhiteSpace($OutDir)) {
    $OutDir = Join-Path $env:LOCALAPPDATA "Temp\LW_Formal_216_Out"
}

$godotExe = "D:\Tools\Godot\4.7.2\Godot_v4.7.2-stable_win64_console.exe"
$isccExe = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
$signtoolExe = "C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\signtool.exe"
$expectedPublisher = "CN=Haoke Tools"
$expectedCertSha256 = "7b901b9abb66eb94a376de231ba1df28d421cbec23e7f129923de66826591620"

foreach ($tool in @($godotExe, $isccExe, $signtoolExe)) {
    if (-not (Test-Path $tool)) { throw "Required build tool missing: $tool" }
}

# Resolve shared Z:\password root (with UNC fallback)
$pwdRoot = $null
foreach ($cand in @("Z:\password", "\\192.168.31.28\Home1\password")) {
    if (Test-Path (Join-Path $cand "signing\windows\shared-release\haoke-windows-release.pfx")) {
        $pwdRoot = $cand
        break
    }
}
if (-not $pwdRoot) { throw "Shared Windows release certificate root not found under Z:\password or UNC share." }

$pfxPath = Join-Path $pwdRoot "signing\windows\shared-release\haoke-windows-release.pfx"
$credJsonPath = Join-Path $pwdRoot "signing\android\shared-release-password\credentials.json"
if (-not (Test-Path $credJsonPath)) { throw "Shared release password file not found." }

function Invoke-HaokeSign {
    param(
        [string]$FilePath,
        [string]$Description,
        [string]$Pfx,
        [string]$Pass
    )
    $tsServers = @("http://timestamp.digicert.com", "http://timestamp.sectigo.com", "http://timestamp.globalsign.com/tsa/r6advanced1")
    $signedOk = $false
    foreach ($ts in $tsServers) {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $signtoolExe
        $psi.UseShellExecute = $false
        $psi.RedirectStandardOutput = $true
        $psi.RedirectStandardError = $true
        $psi.CreateNoWindow = $true
        # Build argv carefully without logging secret
        $argList = @(
            "sign", "/fd", "SHA256",
            "/f", $Pfx,
            "/p", $Pass,
            "/tr", $ts, "/td", "SHA256",
            "/d", $Description,
            "/du", "https://haoke.org",
            $FilePath
        )
        $escaped = $argList | ForEach-Object { '"' + ($_ -replace '"', '\"') + '"' }
        $psi.Arguments = $escaped -join " "
        $proc = [System.Diagnostics.Process]::Start($psi)
        $null = $proc.StandardOutput.ReadToEnd()
        $null = $proc.StandardError.ReadToEnd()
        $proc.WaitForExit()
        if ($proc.ExitCode -eq 0) {
            $signedOk = $true
            Write-Host ("SIGN_OK file={0} tsa={1}" -f (Split-Path -Leaf $FilePath), $ts)
            break
        }
        Write-Host ("SIGN_RETRY file={0} tsa={1} exit={2}" -f (Split-Path -Leaf $FilePath), $ts, $proc.ExitCode)
    }
    if (-not $signedOk) {
        throw ("Authenticode signing failed for {0}" -f (Split-Path -Leaf $FilePath))
    }
}

function Assert-HaokeSignature {
    param([string]$FilePath)
    $sig = Get-AuthenticodeSignature -LiteralPath $FilePath
    if ($null -eq $sig -or $null -eq $sig.SignerCertificate) {
        throw ("Missing Authenticode signature on {0}" -f (Split-Path -Leaf $FilePath))
    }
    if ($sig.Status -eq "NotSigned" -or $sig.Status -eq "HashMismatch") {
        throw ("Invalid Authenticode signature status ({0}) on {1}" -f $sig.Status, (Split-Path -Leaf $FilePath))
    }
    $subj = $sig.SignerCertificate.Subject
    $der = $sig.SignerCertificate.RawData
    $shaObj = [System.Security.Cryptography.SHA256]::Create()
    try {
        $hashBytes = $shaObj.ComputeHash($der)
    } finally {
        $shaObj.Dispose()
    }
    $certSha256 = ([BitConverter]::ToString($hashBytes) -replace "-", "").ToLowerInvariant()
    if ($subj -ne $expectedPublisher) {
        throw ("Unexpected signer subject '{0}' on {1}" -f $subj, (Split-Path -Leaf $FilePath))
    }
    if ($certSha256 -ne $expectedCertSha256) {
        throw ("Unexpected certificate DER SHA-256 '{0}' on {1}" -f $certSha256, (Split-Path -Leaf $FilePath))
    }
    $hasTs = ($null -ne $sig.TimeStamperCertificate)
    if (-not $hasTs) {
        throw ("Missing RFC3161 timestamp counter-signature on {0}" -f (Split-Path -Leaf $FilePath))
    }
    Write-Host ("VERIFY_SIG_OK file={0} subject={1} certSha256={2} status={3} ts={4}" -f (Split-Path -Leaf $FilePath), $subj, $certSha256, $sig.Status, $sig.TimeStamperCertificate.Subject)
}

# 1. Build native GDExtension DLL & sync 2D assets/commercial font
& (Join-Path $winDir "native\build_native.ps1")
& (Join-Path $winDir "sync_assets.ps1")

# 2. Prepare clean local staging & output directories (incremental mirror for data/ to speed rebuilds)
New-Item -ItemType Directory -Force -Path $StageDir | Out-Null
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
Get-ChildItem -LiteralPath $StageDir -File -ErrorAction SilentlyContinue | Remove-Item -Force

# 3. Export Windows x64 Release EXE via Godot 4.7.2
$stageExe = Join-Path $StageDir "液态战争重制版.exe"
Write-Host "Exporting formal Windows x64 executable to $stageExe ..."
& $godotExe --headless --path $projDir --export-release "Windows Desktop" $stageExe
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $stageExe)) {
    throw "Godot Windows Desktop formal export failed (code $LASTEXITCODE)"
}

# 4. Copy native DLL, license files & runtime data assets (excluding 3D garden3d!)
$stageDll = Join-Path $StageDir "liquidwars_win64.dll"
Copy-Item -Force (Join-Path $projDir "bin\liquidwars_win64.dll") $stageDll
Copy-Item -Force (Join-Path $srcRoot "LICENSE") (Join-Path $StageDir "LICENSE")
Copy-Item -Force (Join-Path $srcRoot "THIRD_PARTY.md") (Join-Path $StageDir "THIRD_PARTY.md")

$dataDst = Join-Path $StageDir "data"
New-Item -ItemType Directory -Force -Path $dataDst | Out-Null
foreach ($sub in @("maps", "audio", "licenses")) {
    $fromSub = Join-Path $androidAssets $sub
    $toSub = Join-Path $dataDst $sub
    if (Test-Path $fromSub) {
        robocopy $fromSub $toSub /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "robocopy failed copying $sub (code $LASTEXITCODE)" }
    }
}
$expDst = Join-Path $dataDst "expedition"
if (Test-Path $expDst) { Remove-Item -Recurse -Force $expDst }
New-Item -ItemType Directory -Force -Path $expDst | Out-Null
foreach ($png in @("freeze.png", "cleanse.png", "black-hole.png", "death.png", "black-hole-atlas.png")) {
    $pSrc = Join-Path $androidAssets "expedition\$png"
    if (Test-Path $pSrc) { Copy-Item -Force $pSrc (Join-Path $expDst $png) }
}
$pcMapsSrc = Join-Path $winDir "pc_maps"
$pcMapsDst = Join-Path $dataDst "maps_pc"
if (-not (Test-Path $pcMapsSrc)) { throw "PC 2K/4K 16:9 maps directory missing: $pcMapsSrc" }
robocopy $pcMapsSrc $pcMapsDst /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed copying pc_maps (code $LASTEXITCODE)" }

# 5. Stage leakage audit: guarantee 0 debug/QA/secret files in stage
$forbidden = Get-ChildItem -Recurse -File -LiteralPath $StageDir | Where-Object {
    $_.Extension -in @(".pdb", ".ilk", ".exp", ".lib", ".log", ".pfx", ".jks", ".keystore", ".key", ".pem") -or
    $_.Name -match "(QA|credential|secret|password|test_)"
}
if ($forbidden) {
    $names = ($forbidden | ForEach-Object { $_.FullName }) -join "; "
    throw "Forbidden files detected in formal stage: $names"
}

# 6. Sign inner EXE + DLL, build Inno Setup 6 installer, and sign final Setup.exe
$cred = $null
$certPass = $null
try {
    $cred = Get-Content -Raw -LiteralPath $credJsonPath | ConvertFrom-Json
    $certPass = [string]$cred.store_pass
    if ([string]::IsNullOrEmpty($certPass)) { throw "Shared signing password is empty." }

    Invoke-HaokeSign -FilePath $stageExe -Description "Liquid Wars OS 2.16" -Pfx $pfxPath -Pass $certPass
    Invoke-HaokeSign -FilePath $stageDll -Description "Liquid Wars OS Native Engine" -Pfx $pfxPath -Pass $certPass

    Assert-HaokeSignature -FilePath $stageExe
    Assert-HaokeSignature -FilePath $stageDll

    # Build Inno Setup 6 Setup.exe
    Write-Host "Building Inno Setup 6 bilingual installer..."
    & $isccExe "/DStageDir=$StageDir" "/DOutDir=$OutDir" $issPath
    if ($LASTEXITCODE -ne 0) {
        throw "ISCC.exe failed with exit code $LASTEXITCODE"
    }

    $setupExe = Join-Path $OutDir "液态战争重制版_2.16_Windows_x64_Setup.exe"
    if (-not (Test-Path $setupExe)) {
        throw "Expected installer not produced: $setupExe"
    }

    Invoke-HaokeSign -FilePath $setupExe -Description "Liquid Wars OS 2.16 Setup" -Pfx $pfxPath -Pass $certPass
    Assert-HaokeSignature -FilePath $setupExe
} finally {
    $certPass = $null
    $cred = $null
}

$setupItem = Get-Item -LiteralPath (Join-Path $OutDir "液态战争重制版_2.16_Windows_x64_Setup.exe")
$setupSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $setupItem.FullName).Hash.ToLowerInvariant()
$exeSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $stageExe).Hash.ToLowerInvariant()
$dllSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $stageDll).Hash.ToLowerInvariant()
Write-Host ("FORMAL_BUILD_OK setup={0} bytes={1} ({2:N2} MiB) setup_sha256={3} exe_sha256={4} dll_sha256={5}" -f $setupItem.FullName, $setupItem.Length, ($setupItem.Length / 1MB), $setupSha, $exeSha, $dllSha)
