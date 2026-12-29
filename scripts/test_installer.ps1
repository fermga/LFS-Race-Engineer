# Installs the setup program the way a user would, runs the installed
# application, and removes it again. Meant for a machine that can be thrown
# away: the release workflow runs it on the CI runner before anything is
# published. It installs for the current user only, into a temporary
# folder, without shortcuts, and uninstalls at the end; on your own PC it
# would still add and remove an "installed programs" entry.
#
#   pwsh scripts\test_installer.ps1 -Installer installer\Output\lfs-race-engineer-setup-0.7.0.exe
#   pwsh scripts\test_installer.ps1 -Installer <new setup> -PreviousInstaller <setup of the last release>
#
# What it checks
#   1. Fresh install: the files are there, the installed program passes its
#      self-test and reports the expected version, the command line answers.
#      The plugin for assistants finds it. Then again over it with an assistant
#      connected to the program, which has to leave for its files to be
#      replaced.
#   2. Uninstall: the program is gone, and what told the plugin where it was.
#   3. With -PreviousInstaller: the previous release is installed first,
#      a few files a user could have left in the install folder are added,
#      and the new setup is run over it. Nothing the old version installed
#      may be left next to the .exe (a stale library there would be loaded
#      instead of the new one), the user's files must survive, and the
#      updated program must pass its self-test.
#
# ASCII only: Windows PowerShell 5.1 reads a script without a byte-order
# mark in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Installer,
    [string]$PreviousInstaller = "",
    [string]$ExpectedVersion = "",
    [string]$WorkDir = ""
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$Installer = (Resolve-Path $Installer).Path
if ($PreviousInstaller) { $PreviousInstaller = (Resolve-Path $PreviousInstaller).Path }
if (-not $WorkDir) { $WorkDir = Join-Path ([System.IO.Path]::GetTempPath()) ("lfsre-installer-test-" + [guid]::NewGuid().ToString("N").Substring(0, 8)) }
New-Item -ItemType Directory -Force $WorkDir | Out-Null
$ExeName = "lfs-race-engineer.exe"
# Where Setup writes where the program is, for the plugin.
$AppPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\App Paths\$ExeName"
$PluginStarter = Join-Path $PSScriptRoot "..\plugin\start.cmd" -Resolve

# Settings, cache and logs of the test runs go here, not to the profile.
$env:LFS_RACE_ENGINEER_HOME = Join-Path $WorkDir "home"

function Invoke-Setup([string]$Setup, [string]$Dir, [string]$Log, [switch]$ExpectRejection) {
    $arguments = @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER", "/NOICONS", "/TASKS=", "/DIR=`"$Dir`"", "/LOG=`"$Log`"")
    $proc = Start-Process -FilePath $Setup -ArgumentList $arguments -Wait -PassThru -WindowStyle Hidden
    if ($ExpectRejection) {
        if ($proc.ExitCode -ne 7) { throw "Expected a destination check failure in $Dir, exit code was $($proc.ExitCode)" }
        return
    }
    if ($proc.ExitCode -ne 0) {
        if (Test-Path $Log) { Get-Content $Log -Tail 40 | Write-Host }
        throw "$(Split-Path $Setup -Leaf) exited with code $($proc.ExitCode)"
    }
}

function Invoke-SelfTest([string]$Dir, [string]$Label) {
    $exe = Join-Path $Dir $ExeName
    if (-not (Test-Path $exe)) { throw "${Label}: $exe is missing" }
    $report = Join-Path $WorkDir ("self_test_" + ($Label -replace "[^a-z]", "") + ".json")
    if (Test-Path $report) { Remove-Item $report -Force }
    # Started from another folder on purpose: the program must find its
    # data wherever it is started from.
    $proc = Start-Process -FilePath $exe -ArgumentList @("--self-test", "`"$report`"") -WorkingDirectory $WorkDir -Wait -PassThru -WindowStyle Hidden
    if (-not (Test-Path $report)) { throw "${Label}: the self-test wrote no report (exit code $($proc.ExitCode))" }
    $result = Get-Content $report -Raw | ConvertFrom-Json
    if ($proc.ExitCode -ne 0 -or -not $result.ok) { throw "${Label}: self-test failed:`n$($result.error)" }
    if ($ExpectedVersion -and $result.version -ne $ExpectedVersion) { throw "${Label}: the installed program reports version '$($result.version)', expected '$ExpectedVersion'" }
    if (-not $result.layout_upgrade) { throw "${Label}: the old layout and restart were not tested" }
    if (-not ($result.observer_media.vp8 -and $result.observer_media.opus)) { throw "${Label}: Observer media test did not run" }
    $cli = Start-Process -FilePath $exe -ArgumentList @("--cli", "capture", "--help") -WorkingDirectory $WorkDir -Wait -PassThru -WindowStyle Hidden
    if ($cli.ExitCode -ne 0) { throw "${Label}: '--cli capture --help' exited with code $($cli.ExitCode)" }
    $launch = Start-Process -FilePath $exe -ArgumentList @("--replay-launch", "--help") -WorkingDirectory $WorkDir -Wait -PassThru -WindowStyle Hidden
    if ($launch.ExitCode -ne 0) { throw "${Label}: '--replay-launch --help' exited with code $($launch.ExitCode)" }
    $supervisor = Start-Process -FilePath $exe -ArgumentList @("--engineer-tunnel", "--help") -WorkingDirectory $WorkDir -Wait -PassThru -WindowStyle Hidden
    if ($supervisor.ExitCode -ne 0) { throw "${Label}: '--engineer-tunnel --help' exited with code $($supervisor.ExitCode)" }
    $chief = Start-Process -FilePath $exe -ArgumentList @("--open-crew-chief", "--help") -WorkingDirectory $WorkDir -Wait -PassThru -WindowStyle Hidden
    if ($chief.ExitCode -ne 0) { throw "${Label}: '--open-crew-chief --help' exited with code $($chief.ExitCode)" }
    Write-Host "${Label}: self-test OK (version $($result.version), commit $($result.commit))"
}

# The server that an assistant starts and talks to over a pipe. It has no window.
# With a plugin it is the plugin that finds the program and starts it.
function Start-Assistant([string]$Dir, [string]$Label, [string]$Plugin = "") {
    $start = New-Object System.Diagnostics.ProcessStartInfo((Join-Path $Dir $ExeName), "--mcp")
    if ($Plugin) { $start = New-Object System.Diagnostics.ProcessStartInfo($Plugin) }
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardInput = $true
    $start.RedirectStandardOutput = $true
    $proc = [System.Diagnostics.Process]::Start($start)
    $hello = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"installer-test","version":"1"}}}' + "`n"
    $bytes = [System.Text.Encoding]::ASCII.GetBytes($hello)
    $proc.StandardInput.BaseStream.Write($bytes, 0, $bytes.Length)
    $proc.StandardInput.BaseStream.Flush()
    $answer = $proc.StandardOutput.ReadLineAsync()
    if (-not $answer.Wait(60000) -or -not $answer.Result) {
        if (-not $proc.HasExited) { $proc.Kill() }
        throw "${Label}: the server of the assistant did not answer"
    }
    $server = ($answer.Result | ConvertFrom-Json).result.serverInfo
    if ($server.name -ne "lfs-race-engineer") { throw "${Label}: unexpected answer to the assistant: $($answer.Result)" }
    Write-Host "${Label}: an assistant is connected (version $($server.version))"
    return $proc
}

function Assert-Left([System.Diagnostics.Process]$Assistant, [string]$Label) {
    if (-not $Assistant.WaitForExit(5000)) {
        $Assistant.Kill()
        throw "${Label}: the server of the assistant was still running"
    }
    if ($Assistant.ExitCode -ne 0) { throw "${Label}: the server of the assistant ended with code $($Assistant.ExitCode)" }
}

function Assert-Layout([string]$Dir, [string]$Label) {
    foreach ($relative in @(
        $ExeName, "_internal",
        "_internal\lfs_telemetry\data\racing_lines\BL1_racing.csv",
        "_internal\lfs_telemetry\data\tracks\BL.webp",
        "_internal\lfs_telemetry\data\docs\MANUAL.en.md",
        "_internal\lfs_telemetry\data\docs\MANUAL.es.md",
        "_internal\lfs_telemetry\data\docs\MANUAL.fr.md",
        "_internal\lfs_telemetry\data\docs\MANUAL.de.md",
        "_internal\lfs_telemetry\data\docs\MANUAL.it.md",
        "_internal\lfs_telemetry\data\docs\MANUAL.pt.md",
        "_internal\lfs_telemetry\data\docs\MANUAL.ru.md",
        "_internal\lfs_telemetry\data\docs\MANUAL.zh.md",
        "_internal\lfs_telemetry\data\docs\MANUAL.tr.md",
        "_internal\PySide6\translations\qtbase_es.qm",
        "_internal\PySide6\translations\qtbase_fr.qm",
        "_internal\PySide6\translations\qtbase_de.qm",
        "_internal\PySide6\translations\qtbase_it.qm",
        "_internal\PySide6\translations\qtbase_pt_BR.qm",
        "_internal\PySide6\translations\qtbase_ru.qm",
        "_internal\PySide6\translations\qtbase_zh_CN.qm",
        "_internal\PySide6\translations\qtbase_tr.qm",
        "_internal\lfs_telemetry\data\fonts\Oxanium.ttf",
        "_internal\lfs_telemetry\data\fonts\OFL.txt",
        "_internal\lfs_telemetry\data\fonts\RaceEngineerDisplay.ttf",
        "_internal\lfs_telemetry\data\fonts\RaceEngineerClock.ttf",
        "_internal\openvr\libopenvr_api_64.dll",
        "README.txt", "README.es.txt", "LICENSE.txt", "CREDITS.txt", "THIRD_PARTY_NOTICES.txt"
    )) {
        if (-not (Test-Path (Join-Path $Dir $relative))) { throw "${Label}: '$relative' was not installed" }
    }
    # Only the program, its own folder, the documents and the uninstaller
    # belong next to the .exe. A library there would shadow the bundled one.
    $stray = @(Get-ChildItem $Dir -File | Where-Object { $_.Extension -in @(".dll", ".pyd", ".zip") })
    if ($stray.Count -gt 0) { throw "${Label}: libraries next to the .exe: $(($stray | ForEach-Object Name) -join ', ')" }
    foreach ($old in @("PySide6", "shiboken6", "numpy", "pandas", "scipy", "pyqtgraph", "racing_lines", "assets", "docs", "tracks")) {
        if (Test-Path (Join-Path $Dir $old)) { throw "${Label}: folder '$old' of an older version is still next to the .exe" }
    }
}

function Invoke-Uninstall([string]$Dir, [string]$Label) {
    $uninstaller = Get-ChildItem $Dir -Filter "unins*.exe" | Select-Object -First 1
    if (-not $uninstaller) { throw "${Label}: no uninstaller in $Dir" }
    $proc = Start-Process -FilePath $uninstaller.FullName -ArgumentList @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART") -Wait -PassThru -WindowStyle Hidden
    if ($proc.ExitCode -ne 0) { throw "${Label}: uninstall failed with code $($proc.ExitCode)" }
    # The uninstaller carries on from a copy of itself: give it a moment.
    $exe = Join-Path $Dir $ExeName
    for ($i = 0; $i -lt 120 -and ((Test-Path $exe) -or (Test-Path (Join-Path $Dir "_internal"))); $i++) { Start-Sleep -Milliseconds 500 }
    if (Test-Path $exe) { throw "${Label}: $ExeName is still there after uninstalling" }
    if (Test-Path (Join-Path $Dir "_internal")) { throw "${Label}: _internal is still there after uninstalling" }
    Write-Host "${Label}: uninstalled"
}

# Only use new, disposable targets, even if a caller reuses -WorkDir.
foreach ($leaf in @("unrelated", "fresh", "update")) {
    if (Test-Path -LiteralPath (Join-Path $WorkDir $leaf)) { throw "Test target exists: $leaf" }
}
$other = Join-Path $WorkDir "unrelated"
$sentinels = @("docs\notes.txt", "assets\photo.jpg", "_internal\data.csv", "tool.dll")
foreach ($item in $sentinels) {
    $path = Join-Path $other $item
    New-Item -ItemType Directory -Force (Split-Path $path -Parent) | Out-Null
    [System.IO.File]::WriteAllText($path, "keep")
}
Invoke-Setup $Installer $other (Join-Path $WorkDir "rejected.log") -ExpectRejection
if (Test-Path (Join-Path $other $ExeName)) { throw "Setup wrote to the unrelated folder" }
foreach ($item in $sentinels) {
    if ([System.IO.File]::ReadAllText((Join-Path $other $item)) -ne "keep") {
        throw "Setup changed an unrelated file: $item"
    }
}

# --- 1 and 2: fresh install, run, uninstall --------------------------------
$fresh = Join-Path $WorkDir "fresh"
Write-Host "==> Fresh install into $fresh"
Invoke-Setup $Installer $fresh (Join-Path $WorkDir "fresh_install.log")
Assert-Layout $fresh "fresh install"
Invoke-SelfTest $fresh "fresh install"
if (-not (Test-Path $AppPath)) { throw "Setup did not write where the program is" }
$assistant = Start-Assistant $fresh "plugin" $PluginStarter
$assistant.StandardInput.Close()
Assert-Left $assistant "plugin"
# Reinstall over the new layout. No top-level wildcard cleanup is allowed.
$note = Join-Path $fresh "docs\keep.txt"
New-Item -ItemType Directory -Path (Split-Path $note -Parent) | Out-Null
[System.IO.File]::WriteAllText($note, "keep")
$assistant = Start-Assistant $fresh "reinstall"
Invoke-Setup $Installer $fresh (Join-Path $WorkDir "reinstall.log")
Assert-Left $assistant "reinstall"
if ([System.IO.File]::ReadAllText($note) -ne "keep") { throw "Reinstall changed a user file" }
Invoke-SelfTest $fresh "reinstall"
$assistant = Start-Assistant $fresh "uninstall"
Invoke-Uninstall $fresh "fresh install"
Assert-Left $assistant "uninstall"
if (Test-Path $AppPath) { throw "Uninstall left written where the program was" }
if ([System.IO.File]::ReadAllText($note) -ne "keep") { throw "Uninstall changed a user file" }

# --- 3: update over the previous release -----------------------------------
if ($PreviousInstaller) {
    $update = Join-Path $WorkDir "update"
    Write-Host "==> Previous release ($(Split-Path $PreviousInstaller -Leaf)) into $update"
    Invoke-Setup $PreviousInstaller $update (Join-Path $WorkDir "previous_install.log")
    if (-not (Test-Path (Join-Path $update $ExeName))) { throw "the previous release did not install $ExeName" }

    # What a user may have in the install folder of an older version.
    $kept = [ordered]@{
        "captures\keep_me.csv" = "time_ms`n0`n"
        "exports\keep_me.txt"  = "mine"
        "config\cars.json"     = '{"cars": {"XFG": {"mass_kg": 1000}}}'
        "config\cars.json.lfsre-keep-0" = "user backup"
    }
    foreach ($relative in $kept.Keys) {
        $path = Join-Path $update $relative
        New-Item -ItemType Directory -Force (Split-Path $path -Parent) | Out-Null
        [System.IO.File]::WriteAllText($path, $kept[$relative], (New-Object System.Text.ASCIIEncoding))
    }

    # The old install owns cars.json in its uninstall log. Exercise the
    # collision case too, without allowing the uninstaller to leave debris.
    $backups = @(Get-ChildItem -LiteralPath (Join-Path $update "config") -Filter 'cars.json.lfsre-keep-*').Count
    Write-Host "==> Update with $(Split-Path $Installer -Leaf)"
    Invoke-Setup $Installer $update (Join-Path $WorkDir "update_install.log")
    Assert-Layout $update "update"
    foreach ($relative in $kept.Keys) {
        $path = Join-Path $update $relative
        if (-not (Test-Path $path)) { throw "update: the user's file '$relative' was deleted" }
        if ([System.IO.File]::ReadAllText($path) -ne $kept[$relative]) { throw "update: the user's file '$relative' was changed" }
    }
    Invoke-SelfTest $update "update"
    Invoke-Uninstall $update "update"
    foreach ($relative in $kept.Keys) {
        if (-not (Test-Path -LiteralPath (Join-Path $update $relative))) {
            throw "uninstall: user's file '$relative' is missing"
        }
        if ([System.IO.File]::ReadAllText((Join-Path $update $relative)) -ne $kept[$relative]) {
            throw "uninstall: user's file '$relative' was changed"
        }
    }
    if (@(Get-ChildItem -LiteralPath (Join-Path $update "config") -Filter 'cars.json.lfsre-keep-*').Count -ne $backups) {
        throw "uninstall: unexpected car settings backup"
    }
}

Write-Host "Installer test passed."
