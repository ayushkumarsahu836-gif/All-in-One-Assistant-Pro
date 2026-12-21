; Inno Setup script for All-in-One Assistant Pro.
;
; Build it on Windows with Inno Setup 6:
;   ISCC.exe installer\All-in-One-Assistant-Pro.iss
; or, to set the version from outside:
;   ISCC.exe /DMyAppVersion=1.2.0 installer\All-in-One-Assistant-Pro.iss
;
; It needs dist\All-in-One-Assistant-Pro.exe first. Run build_exe.bat, or let
; the GitHub workflow in .github/workflows/build-installer.yml do both steps.

#ifndef MyAppVersion
  #define MyAppVersion "1.1.0"
#endif
#define MyAppName "All-in-One Assistant Pro"
#define MyAppPublisher "Ayush Kumar Sahu"
#define MyAppURL "https://github.com/ayushkumarsahu836-gif/All-in-One-Assistant-Pro"
#define MyAppExeName "All-in-One-Assistant-Pro.exe"

[Setup]
AppId={{7C4F1E52-3B7A-4E5C-9A11-0B6E2F8D4A31}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
VersionInfoVersion={#MyAppVersion}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
LicenseFile=..\LICENSE
OutputDir=..\dist\installer
OutputBaseFilename=All-in-One-Assistant-Pro-{#MyAppVersion}-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableWelcomePage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
MinVersion=10.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion isreadme

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{#MyAppName} on GitHub"; Filename: "{#MyAppURL}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Start {#MyAppName} now"; Flags: nowait postinstall skipifsilent
