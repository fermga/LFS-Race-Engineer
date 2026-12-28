<#
.SYNOPSIS
    Build LFS Race Engineer: PyInstaller one-folder app, self-test, and
    (optionally) the Inno Setup installer.

.DESCRIPTION
    The one build entry point, used by developers and by the release
    workflow alike. The version is read from pyproject.toml and nowhere
    else; the git commit is recorded inside the build.

    Works in Windows PowerShell 5.1 and in PowerShell 7. This file is plain
    ASCII on purpose: PowerShell 5.1 reads BOM-less files as ANSI.

.PARAMETER Python
    Interpreter of the build environment. It must already have the
    dependencies of requirements/build-win.txt and the project installed.
    Default: .venv-build\Scripts\python.exe if present, else "python".

.PARAMETER Installer
    Also compile installer\lfs-race-engineer.iss with Inno Setup (ISCC).

.PARAMETER SkipSelfTest
    Do not run the packaged app's self-test after building.

.EXAMPLE
    uv venv .venv-build --python 3.13
    uv pip install --python .venv-build\Scripts\python.exe --require-hashes -r requirements\build-win.txt
    uv pip install --python .venv-build\Scripts\python.exe --no-deps .
    .\scripts\build.ps1 -Installer
#>
[CmdletBinding()]
param(
    [string]$Python = "",
    [switch]$Installer,
    [switch]$SkipSelfTest
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Invoke-Checked {
    param([string]$What, [scriptblock]$Block)
    Write-Host "==> $What"
    & $Block
    if ($LASTEXITCODE -ne 0) { throw "$What failed (exit code $LASTEXITCODE)" }
}

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not $Python) {
    $candidate = Join-Path $Root ".venv-build\Scripts\python.exe"
    if (Test-Path $candidate) { $Python = $candidate } else { $Python = "python" }
}

# --- Version: pyproject.toml is the only source ---------------------------
$versionLine = Select-String -Path (Join-Path $Root "pyproject.toml") -Pattern '^version\s*=\s*"([^"]+)"\s*$' | Select-Object -First 1
if (-not $versionLine) { throw "No version line found in pyproject.toml" }
$Version = $versionLine.Matches[0].Groups[1].Value
if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw "Version '$Version' is not MAJOR.MINOR.PATCH" }

# --- Source commit ---------------------------------------------------------
$Commit = (& git rev-parse HEAD 2>$null)
if ($LASTEXITCODE -ne 0 -or -not $Commit) { $Commit = ""; $Dirty = $false }
else {
    $Dirty = [bool](& git status --porcelain)
    # The spec collects these trees recursively, including ignored files.
    # Reject unrelated code or data before it can enter the installer.
    $unexpected = @(& git ls-files --others -- src/lfs_telemetry |
        Where-Object { $_ -notmatch '/__pycache__/' -and ($_ -like '*.py' -or $_ -like 'src/lfs_telemetry/data/*') })
    if ($LASTEXITCODE -ne 0) { throw "Could not inventory package files" }
    if ($unexpected.Count) { throw "Untracked package files: $($unexpected -join ', ')" }
}
$BuiltUtc = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
Write-Host "LFS Race Engineer $Version  commit=$Commit  dirty=$Dirty"

# --- The build environment must hold this very version of the project ------
$installed = (& $Python -c "import importlib.metadata as m; print(m.version('lfs-race-engineer'))" 2>$null)
if ($LASTEXITCODE -ne 0 -or "$installed".Trim() -ne $Version) {
    throw "The build environment has lfs-race-engineer '$installed' installed, but pyproject.toml says '$Version'. Install the project first (pip install --no-deps .)."
}

# --- Generated build inputs ------------------------------------------------
$BuildDir = Join-Path $Root "build"
New-Item -ItemType Directory -Force $BuildDir | Out-Null

$info = [ordered]@{ version = $Version; commit = $Commit; built_utc = $BuiltUtc; dirty = $Dirty }
$infoJson = $info | ConvertTo-Json
[System.IO.File]::WriteAllText((Join-Path $BuildDir "build_info.json"), $infoJson, (New-Object System.Text.UTF8Encoding($false)))

$parts = $Version.Split(".")
$tuple = "({0}, {1}, {2}, 0)" -f $parts[0], $parts[1], $parts[2]
$versionInfo = @"
# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(filevers=$tuple, prodvers=$tuple, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
        StringStruct('CompanyName', 'LFS Race Engineer contributors'),
        StringStruct('FileDescription', 'LFS Race Engineer'),
        StringStruct('FileVersion', '$Version'),
        StringStruct('InternalName', 'lfs-race-engineer'),
        StringStruct('LegalCopyright', 'Copyright (c) 2025 F. Martinez Gamo. MIT License.'),
        StringStruct('OriginalFilename', 'lfs-race-engineer.exe'),
        StringStruct('ProductName', 'LFS Race Engineer'),
        StringStruct('ProductVersion', '$Version')
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"@
[System.IO.File]::WriteAllText((Join-Path $BuildDir "version_info.txt"), $versionInfo, (New-Object System.Text.UTF8Encoding($false)))

# Licence texts of everything that gets bundled, taken from this environment.
Invoke-Checked "Third-party notices" { & $Python (Join-Path $Root "scripts\third_party_notices.py") (Join-Path $BuildDir "THIRD_PARTY_NOTICES.txt") }

# --- PyInstaller -----------------------------------------------------------
Invoke-Checked "PyInstaller" { & $Python -m PyInstaller (Join-Path $Root "lfs-race-engineer.spec") --noconfirm --clean --log-level WARN }

$DistDir = Join-Path $Root "dist\lfs-race-engineer"
$Exe = Join-Path $DistDir "lfs-race-engineer.exe"
if (-not (Test-Path $Exe)) { throw "Build produced no $Exe" }
foreach ($relative in @(
    "THIRD_PARTY_NOTICES.txt",
    "lfs_telemetry\data\docs\MANUAL.en.md", "lfs_telemetry\data\docs\MANUAL.es.md",
    "lfs_telemetry\data\docs\MANUAL.fr.md", "lfs_telemetry\data\docs\MANUAL.de.md",
    "lfs_telemetry\data\docs\MANUAL.it.md",
    "lfs_telemetry\data\docs\MANUAL.pt.md",
    "lfs_telemetry\data\docs\MANUAL.ru.md",
    "lfs_telemetry\data\docs\MANUAL.zh.md",
    "lfs_telemetry\data\docs\MANUAL.tr.md",
    "PySide6\translations\qtbase_es.qm", "PySide6\translations\qtbase_fr.qm",
    "PySide6\translations\qtbase_de.qm",
    "PySide6\translations\qtbase_it.qm",
    "PySide6\translations\qtbase_pt_BR.qm",
    "PySide6\translations\qtbase_ru.qm",
    "PySide6\translations\qtbase_zh_CN.qm",
    "PySide6\translations\qtbase_tr.qm",
    "lfs_telemetry\data\fonts\Oxanium.ttf", "lfs_telemetry\data\fonts\OFL.txt",
    "lfs_telemetry\data\fonts\RaceEngineerDisplay.ttf",
    "lfs_telemetry\data\fonts\RaceEngineerClock.ttf",
    "openvr\libopenvr_api_64.dll"
)) {
    $file = Get-Item -LiteralPath (Join-Path $DistDir "_internal\$relative")
    if ($file.Length -eq 0) { throw "Empty package asset: $relative" }
}
$sizeMb = [math]::Round(((Get-ChildItem $DistDir -Recurse -File | Measure-Object Length -Sum).Sum / 1MB), 1)
Write-Host "Built $Exe ($sizeMb MB in $DistDir)"

# --- Self-test of the packaged app -----------------------------------------
if (-not $SkipSelfTest) {
    $report = Join-Path $BuildDir "self_test.json"
    if (Test-Path $report) { Remove-Item $report -Force }
    Write-Host "==> Self-test"
    $proc = Start-Process -FilePath $Exe -ArgumentList @("--self-test", "`"$report`"") -Wait -PassThru -WindowStyle Hidden
    if (-not (Test-Path $report)) { throw "Self-test wrote no report (exit code $($proc.ExitCode))" }
    $result = Get-Content $report -Raw | ConvertFrom-Json
    if ($proc.ExitCode -ne 0 -or -not $result.ok) { throw "Self-test failed:`n$($result.error)" }
    if (-not ($result.observer_media.vp8 -and $result.observer_media.opus)) { throw "Observer media test did not run" }
    if ($result.version -ne $Version) { throw "The exe reports version '$($result.version)', pyproject.toml says '$Version'" }
    if ($Commit -and $result.commit -ne $Commit) { throw "The exe reports commit '$($result.commit)', expected '$Commit'" }
    $fileVersion = (Get-Item $Exe).VersionInfo.FileVersion
    if ($fileVersion -ne $Version) { throw "The exe version resource says '$fileVersion', expected '$Version'" }
    Write-Host "Self-test OK: version $($result.version), commit $($result.commit), Python $($result.python), Qt $($result.qt)"

    Write-Host "==> CLI smoke test"
    $cli = Start-Process -FilePath $Exe -ArgumentList @("--cli", "capture", "--help") -Wait -PassThru -WindowStyle Hidden
    if ($cli.ExitCode -ne 0) { throw "'--cli capture --help' exited with code $($cli.ExitCode)" }
    $launch = Start-Process -FilePath $Exe -ArgumentList @("--replay-launch", "--help") -Wait -PassThru -WindowStyle Hidden
    if ($launch.ExitCode -ne 0) { throw "'--replay-launch --help' exited with code $($launch.ExitCode)" }
    $supervisor = Start-Process -FilePath $Exe -ArgumentList @("--engineer-tunnel", "--help") -Wait -PassThru -WindowStyle Hidden
    if ($supervisor.ExitCode -ne 0) { throw "'--engineer-tunnel --help' exited with code $($supervisor.ExitCode)" }
    $chief = Start-Process -FilePath $Exe -ArgumentList @("--open-crew-chief", "--help") -Wait -PassThru -WindowStyle Hidden
    if ($chief.ExitCode -ne 0) { throw "'--open-crew-chief --help' exited with code $($chief.ExitCode)" }
}

# --- Installer -------------------------------------------------------------
if ($Installer) {
    $iscc = (Get-Command iscc -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source)
    if (-not $iscc) {
        foreach ($p in @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe")) {
            if ($p -and (Test-Path $p)) { $iscc = $p; break }
        }
    }
    if (-not $iscc) { throw "Inno Setup 6 (ISCC.exe) not found. Install it from https://jrsoftware.org/isdl.php" }
    Invoke-Checked "Inno Setup" { & $iscc "/DMyAppVersion=$Version" "/Qp" (Join-Path $Root "installer\lfs-race-engineer.iss") }
    $setup = Join-Path $Root "installer\Output\lfs-race-engineer-setup-$Version.exe"
    if (-not (Test-Path $setup)) { throw "Inno Setup produced no $setup" }
    $hash = (Get-FileHash $setup -Algorithm SHA256).Hash.ToLower()
    $line = "$hash  lfs-race-engineer-setup-$Version.exe`n"
    [System.IO.File]::WriteAllText("$setup.sha256", $line, (New-Object System.Text.ASCIIEncoding))
    $setupMb = [math]::Round((Get-Item $setup).Length / 1MB, 1)
    Write-Host "Installer: $setup ($setupMb MB)  sha256=$hash"
}

Write-Host "Done."
