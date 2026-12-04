; Inno Setup 6 script for Deskflow. Built by build.ps1 -Installer, which passes:
;   AppVersion, SourceDir (the PyInstaller folder), OutputDir, IconFile, LicenseFile
; Installs for the current user only (no admin rights), into %LOCALAPPDATA%\Programs\Deskflow.

#define AppName "Deskflow"
#define AppExe "Deskflow.exe"

[Setup]
; Never change the AppId: Windows uses it to recognise updates and the uninstaller.
AppId={{7E3B1C52-5A9D-4F0E-9C6B-2D4A8E1F6B37}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Deskflow
AppPublisherURL=https://github.com/istvan-kadar-dr/deskflow
AppSupportURL=https://github.com/istvan-kadar-dr/deskflow/issues
DefaultDirName={localappdata}\Programs\{#AppName}
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
OutputDir={#OutputDir}
OutputBaseFilename={#AppName}-{#AppVersion}-Windows-Setup
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
LicenseFile={#LicenseFile}
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Close a running Deskflow before replacing its files
CloseApplications=force
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; The AppUserModelID matches the app's own, so the taskbar and notifications show Deskflow.
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; AppUserModelID: "Deskflow.Deskflow"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; AppUserModelID: "Deskflow.Deskflow"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Start Deskflow"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; Stop Deskflow and remove its sign-in task. Settings in %APPDATA%\Deskflow are kept.
Filename: "{sys}\taskkill.exe"; Parameters: "/IM {#AppExe} /F"; Flags: runhidden; RunOnceId: "StopDeskflow"
Filename: "{sys}\schtasks.exe"; Parameters: "/Delete /TN Deskflow /F"; Flags: runhidden; RunOnceId: "RemoveTask"
