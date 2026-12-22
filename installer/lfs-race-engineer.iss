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
english.ChooseAppFolder=This folder contains other files. Select an empty folder or the existing LFS Race Engineer installation.
spanish.ChooseAppFolder=Esta carpeta contiene otros archivos. Elige una carpeta vacía o la instalación existente de LFS Race Engineer.
english.CannotProtectCars=Uninstall stopped because it could not protect %1. Close any program using this file and try again.
spanish.CannotProtectCars=Se ha detenido la desinstalación porque no se pudo proteger %1. Cierra los programas que usen ese archivo y vuelve a intentarlo.
english.CarsSavedAs=Your car settings are safe in %1. Restore this file manually to %2 after checking the destination.
spanish.CarsSavedAs=Tus ajustes de coches se conservan en %1. Comprueba el destino antes de restaurar el archivo en %2.
english.CsvOpenWith=Offer LFS Race Engineer for opening .csv files
spanish.CsvOpenWith=Ofrecer LFS Race Engineer para abrir archivos .csv
english.Associations=File associations
spanish.Associations=Asociaciones de archivos
english.LaunchApp=Open LFS Race Engineer
spanish.LaunchApp=Abrir LFS Race Engineer

; === SETUP TASKS ===
[Tasks]
Name: "desktopicon";        Description: "{cm:CreateDesktopIcon}";        GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "assoc_lfs_csv";      Description: "{cm:CsvOpenWith}"; GroupDescription: "{cm:Associations}"; Flags: unchecked

; === FILES ===
[Files]
; Main application directory (PyInstaller one-folder build)
Source: "{#MyAppSourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; README and licence
Source: "..\README.md";     DestDir: "{app}"; Flags: ignoreversion; DestName: "README.txt"
Source: "..\README.es.md";  DestDir: "{app}"; Flags: ignoreversion; DestName: "README.es.txt"
Source: "..\LICENSE";       DestDir: "{app}"; Flags: ignoreversion; DestName: "LICENSE.txt"
Source: "..\CREDITS.md";    DestDir: "{app}"; Flags: ignoreversion; DestName: "CREDITS.txt"
; Licence texts of the bundled libraries, also at the top level where they are easy to find.
Source: "{#MyAppSourceDir}\_internal\THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

; === LEFTOVERS OF OLDER VERSIONS ===
; Up to 0.5.x the program was installed flat: the Python runtime, every
; library and the data folders sat next to the .exe. Everything is under
; _internal\ now, and a library left behind by an older version next to the
; .exe would be loaded instead of the new one. Remove what those versions
; installed. Never touched: captures\ and exports\ (the user's recordings)
; and config\cars.json (a file the user may have edited).
[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"; Check: HasBundledRuntime
Type: files;          Name: "{app}\*.dll"; Check: HasFlatRuntime
Type: files;          Name: "{app}\*.pyd"; Check: HasFlatRuntime
Type: files;          Name: "{app}\base_library.zip"; Check: HasFlatRuntime
Type: files;          Name: "{app}\build_info.json"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\*.dist-info"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\PySide6"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\shiboken6"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\numpy"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\numpy.libs"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\pandas"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\pandas.libs"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\scipy"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\scipy.libs"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\pyqtgraph"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\openvr"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\tzdata"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\PIL"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\dateutil"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\charset_normalizer"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\markupsafe"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\setuptools"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\racing_lines"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\tracks"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\assets"; Check: HasFlatRuntime
Type: filesandordirs; Name: "{app}\docs"; Check: HasFlatRuntime
Type: files;          Name: "{app}\config\track_overlays.json"; Check: HasFlatRuntime
Type: files;          Name: "{app}\config\cars.example.json"; Check: HasFlatRuntime
Type: dirifempty;     Name: "{app}\config"; Check: HasFlatRuntime

; === ICONS & SHORTCUTS ===
[Icons]
; Start Menu
Name: "{group}\{#MyAppName}";                   Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Comment: "Launch {#MyAppName}"
Name: "{group}\README";                         Filename: "{app}\README.txt"; Comment: "Documentation"
Name: "{group}\README (Español)";               Filename: "{app}\README.es.txt"; Comment: "Documentación en español"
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
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent unchecked

; === UNINSTALL CLEANUP ===
[UninstallDelete]
; Captures live in the user's Documents (or wherever the user chose) and
; settings in %LOCALAPPDATA%\LFS Race Engineer: neither is touched here.
Type: dirifempty;  Name: "{app}"

; === CODE ===
[Code]
var
  FlatInstall, BundledInstall: Boolean;
  SavedCars: String;

// 0.5.x installed config\cars.json as a program file. Inno appends to
// the uninstall log on upgrade, so the old entry would delete even an
// edited copy. Keep the rest of that log for old shortcuts and libraries.
procedure ProtectCars;
var
  Original, Backup: String;
  Index: Integer;
begin
  Original := ExpandConstant('{app}\config\cars.json');
  if (SavedCars <> '') or not FileExists(Original) then Exit;

  // Rename in place after confirmation. Never overwrite another backup.
  Index := 0;
  repeat
    Backup := Original + '.lfsre-keep-' + IntToStr(Index);
    Index := Index + 1;
  until not (FileExists(Backup) or DirExists(Backup));
  if not RenameFile(Original, Backup) then
  begin
    SuppressibleMsgBox(FmtMessage(CustomMessage('CannotProtectCars'), [Original]),
      mbError, MB_OK, IDOK);
    Abort;
  end;
  SavedCars := Backup;
  Log('Preserved car settings at ' + SavedCars);
end;

procedure RestoreCars;
var
  Original: String;
begin
  if SavedCars = '' then Exit;
  Original := ExpandConstant('{app}\config\cars.json');
  if not RenameFile(SavedCars, Original) then
  begin
    Log('Could not restore car settings. Kept ' + SavedCars);
    SuppressibleMsgBox(FmtMessage(CustomMessage('CarsSavedAs'), [SavedCars, Original]),
      mbError, MB_OK, IDOK);
  end;
  SavedCars := '';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then ProtectCars;
  if CurUninstallStep = usPostUninstall then RestoreCars;
end;

procedure DeinitializeUninstall;
begin
  // Restore on early exit too, if the normal post-uninstall step was skipped.
  RestoreCars;
end;

function HasFlatRuntime: Boolean;
begin
  Result := FlatInstall;
end;

function HasBundledRuntime: Boolean;
begin
  Result := BundledInstall;
end;

// A previous uninstall may have left the user's data folders in place.
function OnlyUserFolders(const Root: String): Boolean;
var
  Entry: TFindRec;
  Name: String;
begin
  Result := True;
  if FindFirst(Root + '*', Entry) then
  try
    repeat
      Name := Lowercase(Entry.Name);
      if (Name <> '.') and (Name <> '..') then
        if ((Entry.Attributes and FILE_ATTRIBUTE_DIRECTORY) = 0) or
           ((Name <> 'captures') and (Name <> 'exports') and (Name <> 'config')) then
        begin
          Result := False;
          Exit;
        end;
    until not FindNext(Entry);
  finally
    FindClose(Entry);
  end;
end;

// Check once, before InstallDelete runs. A new install never triggers
// runtime cleanup, and a modern update never sweeps top-level libraries.
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Root: String;
  Existing: Boolean;
begin
  Root := AddBackslash(ExpandConstant('{app}'));
  Existing := FileExists(Root + '{#MyAppExeName}') and
              FileExists(Root + 'unins000.dat') and FileExists(Root + 'unins000.exe');
  BundledInstall := Existing and FileExists(Root + '_internal\base_library.zip');
  FlatInstall := Existing and not BundledInstall and FileExists(Root + 'base_library.zip');
  Result := '';
  if FileExists(Root + 'LFS.exe') or
     (DirExists(Root) and not (BundledInstall or FlatInstall) and not OnlyUserFolders(Root)) then
    Result := CustomMessage('ChooseAppFolder');
end;
