; Установщик Арыга для Windows (Inno Setup 6).
;
; Собирается из dist\Aryg после build_windows.ps1:
;   iscc.exe installer\aryg.iss
;
; Установка — для текущего пользователя, без прав администратора.
; Автозапуск — отдельная галочка, по умолчанию выключена.
; Удаление — обычное, через «Программы и компоненты» или ярлык удаления.

#define MyAppName "Арыг"
#define MyAppVersion "2.2.2"
#define MyAppPublisher "AregaGochi"
#define MyAppExeName "Aryg.exe"

[Setup]
AppId={{B2A5E5B0-5C7B-4A5E-9F3E-6E1D8C2A7B41}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\Aryg
DefaultGroupName=Aryg
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist\installer
OutputBaseFilename=Aryg-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\assets\icon.ico
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
CloseApplications=yes
SetupLogging=yes

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Ярлыки:"; Flags: unchecked
Name: "autostart"; Description: "Запускать Арыга при входе в Windows (можно выключить позже)"; GroupDescription: "Автозапуск:"; Flags: unchecked

[Files]
Source: "..\dist\Aryg\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Aryg"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Пульт Арыга"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--hub"
Name: "{group}\Uninstall Aryg"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Aryg"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\Aryg"; Filename: "{app}\{#MyAppExeName}"; Tasks: autostart

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Запустить {#MyAppName}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{app}\{#MyAppExeName}"; Parameters: "--stop"; Flags: runhidden skipifdoesntexist; RunOnceId: "StopAryg"

[UninstallDelete]
; Ярлык автозапуска мог создать не установщик, а само приложение из меню.
Type: files; Name: "{userstartup}\Aryg.lnk"
