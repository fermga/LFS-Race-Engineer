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
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "portuguese"; MessagesFile: "compiler:Languages\Portuguese.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "chinesesimplified"; MessagesFile: "ChineseSimplified.isl"
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[LangOptions]
portuguese.LanguageName=Português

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
french.ChooseAppFolder=Ce dossier contient d’autres fichiers. Choisissez un dossier vide ou le dossier d’installation de LFS Race Engineer.
french.CannotProtectCars=La désinstallation a été interrompue car la sauvegarde de %1 a échoué. Fermez les programmes qui utilisent ce fichier et réessayez.
french.CarsSavedAs=Les paramètres de vos voitures sont conservés dans %1. Vérifiez la destination avant de restaurer manuellement ce fichier dans %2.
french.CsvOpenWith=Proposer LFS Race Engineer pour ouvrir les fichiers .csv
french.Associations=Associations de fichiers
french.LaunchApp=Ouvrir LFS Race Engineer
german.ChooseAppFolder=Dieser Ordner enthält andere Dateien. Wähle einen leeren Ordner oder die vorhandene Installation von LFS Race Engineer.
german.CannotProtectCars=Die Deinstallation wurde angehalten, weil %1 nicht gesichert werden konnte. Schließe alle Programme, die diese Datei verwenden, und versuche es erneut.
german.CarsSavedAs=Deine Fahrzeugeinstellungen sind in %1 gesichert. Prüfe das Ziel und stelle die Datei anschließend manuell unter %2 wieder her.
german.CsvOpenWith=LFS Race Engineer zum Öffnen von .csv-Dateien anbieten
german.Associations=Dateizuordnungen
german.LaunchApp=LFS Race Engineer öffnen
italian.ChooseAppFolder=Questa cartella contiene altri file. Scegli una cartella vuota o quella in cui è già installato LFS Race Engineer.
italian.CannotProtectCars=Disinstallazione interrotta. Non è stato possibile proteggere %1. Chiudi i programmi che usano il file e riprova.
italian.CarsSavedAs=Le impostazioni delle auto sono al sicuro in %1. Controlla la destinazione prima di ripristinare il file manualmente in %2.
italian.CsvOpenWith=Proponi LFS Race Engineer per aprire i file .csv
italian.Associations=Associazioni dei file
italian.LaunchApp=Apri LFS Race Engineer
portuguese.ChooseAppFolder=Esta pasta contém outros ficheiros. Escolha uma pasta vazia ou a instalação existente do LFS Race Engineer.
portuguese.CannotProtectCars=A desinstalação foi interrompida porque não foi possível proteger %1. Feche os programas que utilizam o ficheiro e tente novamente.
portuguese.CarsSavedAs=As definições dos carros estão guardadas em %1. Confirme o destino antes de repor manualmente o ficheiro em %2.
portuguese.CsvOpenWith=Propor o LFS Race Engineer para abrir ficheiros .csv
portuguese.Associations=Associações de ficheiros
portuguese.LaunchApp=Abrir LFS Race Engineer
russian.ChooseAppFolder=В этой папке есть другие файлы. Выберите пустую папку или папку с установленным LFS Race Engineer.
russian.CannotProtectCars=Удаление остановлено. Не удалось сохранить %1. Закройте программы, использующие файл, и повторите попытку.
russian.CarsSavedAs=Настройки машин сохранены в %1. Проверьте путь назначения и вручную восстановите файл в %2.
russian.CsvOpenWith=Предлагать LFS Race Engineer для открытия файлов .csv
russian.Associations=Связи с типами файлов
russian.LaunchApp=Открыть LFS Race Engineer
chinesesimplified.ChooseAppFolder=此文件夹包含其他文件。请选择空文件夹或现有的 LFS Race Engineer 安装目录。
chinesesimplified.CannotProtectCars=无法保护 %1，卸载已停止。请关闭正在使用该文件的程序后重试。
chinesesimplified.CarsSavedAs=车辆设置已保存至 %1。请核对目标路径后，将文件手动恢复到 %2。
chinesesimplified.CsvOpenWith=在 .csv 文件的打开方式中添加 LFS Race Engineer
chinesesimplified.Associations=文件关联
chinesesimplified.LaunchApp=打开 LFS Race Engineer
turkish.ChooseAppFolder=Bu klasörde başka dosyalar var. Boş bir klasör veya mevcut LFS Race Engineer kurulumunu seçin.
turkish.CannotProtectCars=%1 dosyası korunamadığı için kaldırma işlemi durduruldu. Bu dosyayı kullanan tüm programları kapatıp yeniden deneyin.
turkish.CarsSavedAs=Araç ayarlarınız %1 dosyasında güvende. Hedefi kontrol ettikten sonra bu dosyayı elle %2 konumuna geri yükleyin.
turkish.CsvOpenWith=LFS Race Engineer, .csv dosyalarını açmak için önerilsin
turkish.Associations=Dosya ilişkilendirmeleri
turkish.LaunchApp=LFS Race Engineer uygulamasını aç
english.LapsTitle=Folder for your laps
english.LapsQuestion=Where should LFS Race Engineer save the laps you record?
english.LapsOrder=Each lap is saved as soon as it ends, in folders by circuit, car and start of the stint. For example:
english.LapsLater=You can choose another folder later in LFS Race Engineer, create folders and move laps between them. The laps you already have are not moved.
english.LapsFolder=Folder for laps:
spanish.LapsTitle=Carpeta de tus vueltas
spanish.LapsQuestion=¿Dónde quieres que LFS Race Engineer guarde las vueltas que grabes?
spanish.LapsOrder=Cada vuelta se guarda al terminar, en carpetas por circuito, coche e inicio de la tanda. Por ejemplo:
spanish.LapsLater=Más adelante podrás elegir otra carpeta en LFS Race Engineer, crear carpetas y mover vueltas entre ellas. Las vueltas que ya tienes no se mueven.
spanish.LapsFolder=Carpeta de las vueltas:
french.LapsTitle=Dossier de vos tours
french.LapsQuestion=Où LFS Race Engineer doit-il enregistrer vos tours ?
french.LapsOrder=Chaque tour est enregistré dès qu’il se termine, dans des dossiers par circuit, voiture et début du relais. Par exemple :
french.LapsLater=Vous pourrez ensuite choisir un autre dossier dans LFS Race Engineer, créer des dossiers et y déplacer des tours. Les tours que vous avez déjà ne sont pas déplacés.
french.LapsFolder=Dossier des tours :
german.LapsTitle=Ordner für deine Runden
german.LapsQuestion=Wo soll LFS Race Engineer deine aufgenommenen Runden speichern?
german.LapsOrder=Jede Runde wird gespeichert, sobald sie endet, in Ordnern nach Strecke, Fahrzeug und Beginn des Stints. Zum Beispiel:
german.LapsLater=Du kannst später in LFS Race Engineer einen anderen Ordner wählen, Ordner anlegen und Runden verschieben. Vorhandene Runden bleiben, wo sie sind.
german.LapsFolder=Ordner für Runden:
italian.LapsTitle=Cartella dei tuoi giri
italian.LapsQuestion=Dove vuoi che LFS Race Engineer salvi i giri che registri?
italian.LapsOrder=Ogni giro viene salvato appena finisce, in cartelle per circuito, auto e inizio dello stint. Per esempio:
italian.LapsLater=In seguito potrai scegliere un’altra cartella in LFS Race Engineer, creare cartelle e spostarvi i giri. I giri che hai già non vengono spostati.
italian.LapsFolder=Cartella dei giri:
portuguese.LapsTitle=Pasta das suas voltas
portuguese.LapsQuestion=Onde deve o LFS Race Engineer guardar as voltas que gravar?
portuguese.LapsOrder=Cada volta é guardada assim que termina, em pastas por circuito, carro e início da série de voltas. Por exemplo:
portuguese.LapsLater=Mais tarde pode escolher outra pasta no LFS Race Engineer, criar pastas e mover voltas entre elas. As voltas que já tem não são movidas.
portuguese.LapsFolder=Pasta das voltas:
russian.LapsTitle=Папка для ваших кругов
russian.LapsQuestion=Где LFS Race Engineer будет сохранять записанные круги?
russian.LapsOrder=Каждый круг сохраняется сразу после завершения, в папках по трассе, машине и началу стинта. Например:
russian.LapsLater=Позже в LFS Race Engineer можно выбрать другую папку, создавать папки и перемещать между ними круги. Уже записанные круги остаются на месте.
russian.LapsFolder=Папка для кругов:
chinesesimplified.LapsTitle=圈次文件夹
chinesesimplified.LapsQuestion=LFS Race Engineer 应将您采集的圈次保存在哪里？
chinesesimplified.LapsOrder=每圈结束后立即保存，并按赛道、车辆和连续圈的开始时间放入文件夹。例如：
chinesesimplified.LapsLater=之后可以在 LFS Race Engineer 中选择其他文件夹、新建文件夹，并在文件夹之间移动圈次。已有的圈次不会被移动。
chinesesimplified.LapsFolder=圈次文件夹：
turkish.LapsTitle=Turlarınızın klasörü
turkish.LapsQuestion=LFS Race Engineer kaydettiğiniz turları nereye kaydetsin?
turkish.LapsOrder=Her tur biter bitmez pist, araç ve stint başlangıcına göre klasörlere kaydedilir. Örneğin:
turkish.LapsLater=Daha sonra LFS Race Engineer içinde başka bir klasör seçebilir, klasör oluşturabilir ve turları taşıyabilirsiniz. Mevcut turlarınız taşınmaz.
turkish.LapsFolder=Tur klasörü:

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
; Where the program is: Windows opens it by its name, and the plugin for
; assistants (plugin\start.cmd) looks for it here. Versions before 0.8.0 did
; not write it, and they have nothing to say to an assistant.
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\App Paths\{#MyAppExeName}"; ValueType: string; ValueData: "{app}\{#MyAppExeName}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\App Paths\{#MyAppExeName}"; ValueType: string; ValueName: "Path"; ValueData: "{app}"; Flags: uninsdeletekey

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
function CreateEvent(Security: THandle; ManualReset, Signalled: BOOL; Name: String): THandle;
  external 'CreateEventW@kernel32.dll stdcall';
function SetEvent(Event: THandle): BOOL;
  external 'SetEvent@kernel32.dll stdcall';
function ResetEvent(Event: THandle): BOOL;
  external 'ResetEvent@kernel32.dll stdcall';

var
  FlatInstall, BundledInstall: Boolean;
  SavedCars: String;
  LapsPage: TInputDirWizardPage;
  OfferedFolder: String;
  StopEvent: THandle;

// An assistant that the user has connected keeps the program running while
// it is open, without a window that could be closed, and that holds the
// files. This event asks every one to leave (STOP_EVENT in
// app\assistant_server.py). It stays set while the files change, for those
// that are started in the meantime.
procedure StopAssistants;
begin
  if StopEvent <> 0 then Exit;
  StopEvent := CreateEvent(0, True, True, 'Local\LFSRaceEngineer_StopAssistant');
  // 183: it was there already, so there is somebody waiting for it.
  if (StopEvent <> 0) and (DLLGetLastError = 183) then
  begin
    SetEvent(StopEvent);
    Sleep(1000);
  end;
end;

procedure LetAssistantsIn;
begin
  if StopEvent <> 0 then ResetEvent(StopEvent);
end;

// The folder Studio saves laps in now, if there is one. Qt keeps it in
// settings.ini with every backslash doubled and, for some characters,
// between quotes.
function CurrentLapsFolder: String;
var
  Lines: TArrayOfString;
  Section, Line: String;
  Index: Integer;
begin
  Result := '';
  if LoadStringsFromFile(ExpandConstant('{localappdata}\{#MyAppName}\') + 'settings.ini', Lines) then
    for Index := 0 to GetArrayLength(Lines) - 1 do
    begin
      Line := Trim(Lines[Index]);
      if Copy(Line, 1, 1) = '[' then
        Section := Line
      else if (Section = '[workspace]') and (Copy(Line, 1, 5) = 'last=') then
        Result := RemoveQuotes(Copy(Line, 6, Length(Line)));
    end;
  StringChangeEx(Result, '\\', '\', True);
  // Studio falls back on its own folder when the last one is gone.
  if not DirExists(Result) then Result := '';
end;

// Installing for one user: ask where the laps go, and say how they are
// kept. An update offers the folder in use.
procedure InitializeWizard;
var
  Gap: String;
begin
  if IsAdminInstallMode then Exit;
  Gap := #13#10#13#10;
  OfferedFolder := CurrentLapsFolder;
  if OfferedFolder = '' then OfferedFolder := ExpandConstant('{userdocs}\{#MyAppName}');
  LapsPage := CreateInputDirPage(wpSelectDir, CustomMessage('LapsTitle'),
    CustomMessage('LapsQuestion'),
    CustomMessage('LapsOrder') + Gap + '      BL1\XFG\2026-12-26 10-15-30' + Gap +
    CustomMessage('LapsLater') + Gap + SetupMessage(msgSelectDirBrowseLabel),
    False, '{#MyAppName}');
  LapsPage.Add('');
  LapsPage.Values[0] := OfferedFolder;
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo,
  MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := MemoDirInfo;
  if LapsPage <> nil then
    Result := Result + NewLine + NewLine + CustomMessage('LapsFolder') +
      NewLine + Space + LapsPage.Values[0];
  if MemoGroupInfo <> '' then Result := Result + NewLine + NewLine + MemoGroupInfo;
  if MemoTasksInfo <> '' then Result := Result + NewLine + NewLine + MemoTasksInfo;
end;

// Leave the folder for Studio, which reads it once when it starts
// (_installer_workspace in studio\__main__.py). Nothing to say if it is
// the one that was offered: Studio opens that one by itself.
procedure SaveLapsFolder;
var
  Data: String;
  Lines: TArrayOfString;
begin
  if (LapsPage = nil) or (CompareText(LapsPage.Values[0], OfferedFolder) = 0) then Exit;
  Data := ExpandConstant('{localappdata}\{#MyAppName}\');
  SetArrayLength(Lines, 1);
  Lines[0] := LapsPage.Values[0];
  if not (ForceDirectories(Data) and SaveStringsToUTF8File(Data + 'workspace.txt', Lines, False)) then
    Log('Could not leave the folder for laps in ' + Data);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then SaveLapsFolder;
end;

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
  if CurUninstallStep = usUninstall then
  begin
    ProtectCars;
    StopAssistants;
  end;
  if CurUninstallStep = usPostUninstall then RestoreCars;
end;

procedure DeinitializeUninstall;
begin
  // Restore on early exit too, if the normal post-uninstall step was skipped.
  RestoreCars;
  LetAssistantsIn;
end;

procedure DeinitializeSetup;
begin
  LetAssistantsIn;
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
// Setup looks for files in use right after this.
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
    Result := CustomMessage('ChooseAppFolder')
  else if Existing then
    StopAssistants;
end;
