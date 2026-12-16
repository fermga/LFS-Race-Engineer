; Inno Setup 6.3+ script for LFS Race Engineer.
;
; Build it through the one build script, which passes the version read
; from pyproject.toml:
;   .\scripts\build.ps1 -Installer
; Output:
;   installer\Output\lfs-race-engineer-setup-<version>.exe

#define MyAppName       "LFS Race Engineer"
#define MyAppShortName  "lfs-race-engineer"
; The version has one source, pyproject.toml. There is no fallback here on
; purpose: a stale hard-coded number is worse than a failed build.
#ifndef MyAppVersion
  #error Pass /DMyAppVersion=x.y.z (scripts\build.ps1 -Installer does it).
#endif
#define MyAppPublisher  "LFS Race Engineer Contributors"
#define MyAppURL        "https://github.com/fermga/LFS-Race-Engineer"
#define MyAppExeName    "lfs-race-engineer.exe"
#define MyAppSourceDir  "..\dist\lfs-race-engineer"

[Setup]
; === FUNDAMENTAL ===
AppId={{B7A4F3D2-9E81-4C57-A2D3-7F8B1C5E6A40}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
AppVerName={#MyAppName} {#MyAppVersion}

; Windows 10 1809 or newer (what Qt 6 supports).
MinVersion=10.0.17763
; The running application holds this mutex: Setup and the uninstaller ask
; the user to close it instead of replacing files in use.
AppMutex=LFSRaceEngineer_Running

; === DIRECTORIES & LAYOUT ===
; Support both per-user and per-machine installs (user decides during setup).
DefaultDirName={autopf}\{#MyAppShortName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
DirExistsWarning=auto
AlwaysShowDirOnReadyPage=yes
UsePreviousAppDir=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog commandline

; === APPEARANCE ===
WizardStyle=modern
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputDir=Output
OutputBaseFilename={#MyAppShortName}-setup-{#MyAppVersion}
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible

; === COMPRESSION & PERFORMANCE ===
Compression=lzma2/ultra
SolidCompression=yes
InternalCompressLevel=ultra
DiskSpanning=no

; === INTERNATIONALISATION ===
ShowLanguageDialog=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
english.RemoveUserData=Do you also want to delete your LFS Race Engineer settings, workbooks, car calibration and lap cache?%n%nYour captures are not touched.
spanish.RemoveUserData=¿Quieres borrar también los ajustes, workbooks, calibración de coches y caché de vueltas de LFS Race Engineer?%n%nTus capturas no se tocan.

; === SETUP TASKS ===
[Tasks]
Name: "desktopicon";        Description: "{cm:CreateDesktopIcon}";        GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "assoc_lfs_csv";      Description: "Associate .csv files (telemetry replays)";  GroupDescription: "File associations"; Flags: unchecked

; === FILES ===
[Files]
; Main application directory (PyInstaller one-folder build, flat layout)
Source: "{#MyAppSourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; README and licence
Source: "..\README.md";     DestDir: "{app}"; Flags: ignoreversion; DestName: "README.txt"
Source: "..\LICENSE";       DestDir: "{app}"; Flags: ignoreversion; DestName: "LICENSE.txt"
Source: "..\CREDITS.md";    DestDir: "{app}"; Flags: ignoreversion; DestName: "CREDITS.txt"

; === ICONS & SHORTCUTS ===
[Icons]
; Start Menu
Name: "{group}\{#MyAppName}";                   Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Comment: "Launch {#MyAppName}"
Name: "{group}\README";                         Filename: "{app}\README.txt"; Comment: "Documentation"
Name: "{group}\{#MyAppName} on GitHub";         Filename: "{#MyAppURL}"; Comment: "Visit the project"
Name: "{group}\Uninstall {#MyAppName}";         Filename: "{uninstallexe}"; Comment: "Remove {#MyAppName}"

; Desktop shortcut (if task selected)
Name: "{autodesktop}\{#MyAppName}";             Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon; Comment: "Race Engineer overlay"

; === REGISTRY ===
[Registry]
; File association for .csv (telemetry replays) — if task selected
Root: HKA; Subkey: "Software\Classes\.csv\OpenWithProgids"; ValueType: string; ValueName: "{#MyAppShortName}.Replay"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc_lfs_csv
Root: HKA; Subkey: "Software\Classes\{#MyAppShortName}.Replay"; ValueType: string; ValueData: "{#MyAppName} Telemetry Replay"; Flags: uninsdeletekey; Tasks: assoc_lfs_csv
Root: HKA; Subkey: "Software\Classes\{#MyAppShortName}.Replay\shell\open\command"; ValueType: string; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Flags: uninsdeletekey; Tasks: assoc_lfs_csv
Root: HKA; Subkey: "Software\Classes\{#MyAppShortName}.Replay\DefaultIcon"; ValueType: string; ValueData: "{app}\{#MyAppExeName},0"; Tasks: assoc_lfs_csv

; === EXECUTION ===
[Run]
; Launch after install (unchecked by default; user can opt-in)
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent unchecked

; === UNINSTALL CLEANUP ===
[UninstallDelete]
; Captures live in the user's Documents (or wherever the user chose) and
; settings in %LOCALAPPDATA%\LFS Race Engineer: neither is touched here.
Type: dirifempty;  Name: "{app}"

; === CODE ===
[Code]
// Everything the application stores about a user lives in one folder
// (%LOCALAPPDATA%\LFS Race Engineer). Offer to remove it; the default
// answer, and the answer of a silent uninstall, is No.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    DataDir := ExpandConstant('{localappdata}\LFS Race Engineer');
    if DirExists(DataDir) then
      if MsgBox(ExpandConstant('{cm:RemoveUserData}'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(DataDir, True, True, True);
  end;
end;
