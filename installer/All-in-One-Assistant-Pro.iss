; Inno Setup script for All-in-One Assistant Pro.
;
; Build it on Windows with Inno Setup 6:
;   ISCC.exe installer\All-in-One-Assistant-Pro.iss
; or, to set the version from outside:
;   ISCC.exe /DMyAppVersion=1.2.0 installer\All-in-One-Assistant-Pro.iss
;
; It needs dist\All-in-One-Assistant-Pro.exe first. Run build_exe.bat, or let
; the GitHub workflow in .github/workflows/build-installer.yml do both steps.
;
; The wizard is the stock Inno wizard: welcome, licence, privacy, folder, start
; menu, shortcuts, ready, progress, finish. No custom pages, so nothing takes
; focus away from where a screen reader expects it, and every page is reachable
; with Tab, Space and Enter alone. It never installs silently by default.

#ifndef MyAppVersion
  #define MyAppVersion "1.1.0"
#endif

; The architecture is set from the workflow, so the display name and the file
; name say which build this is.
#ifndef MyAppArch
  #define MyAppArch "x64"
#endif

; A second setup is built from the same code without the hearing engine inside
; it, for sending to someone whose chat will not take a file over 50 MB. The
; name says which is which.
#ifndef MyAppFlavour
  #define MyAppFlavour ""
#endif
#define MyAppName "All-in-One Assistant Pro"
#define MyAppPublisher "Ayush Kumar Sahu"
#define MyAppURL "https://github.com/ayushkumarsahu836-gif/All-in-One-Assistant-Pro"
#define MyAppExeName "All-in-One-Assistant-Pro.exe"

[Setup]
AppId={{7C4F1E52-3B7A-4E5C-9A11-0B6E2F8D4A31}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion} ({#MyAppArch})
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
VersionInfoVersion={#MyAppVersion}
VersionInfoDescription={#MyAppName} {#MyAppVersion} setup
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
; The version is in the window title (SetupWindowTitle, below) and on the
; welcome and finish pages.
WindowVisible=yes
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=no
PrivilegesRequired=lowest
; The licence must be accepted: Next stays disabled until "I accept the agreement"
; is chosen, which is Inno's own behaviour for a license page.
LicenseFile=..\LICENSE
; The privacy policy page: a standard Inno information page, shown before the
; install folder page. It is plain text and points at PRIVACY.md in the repo.
InfoBeforeFile=..\PRIVACY.md
OutputDir=..\dist\installer
OutputBaseFilename=All-in-One-Assistant-Pro-{#MyAppVersion}-{#MyAppArch}-setup{#MyAppFlavour}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableWelcomePage=no
DisableReadyPage=no
DisableFinishedPage=no
AllowNoIcons=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName} {#MyAppVersion} ({#MyAppArch})
MinVersion=10.0
; No silent install by default: nothing here sets a silent switch, and the
; documentation never suggests one.
SetupLogging=yes
UsePreviousAppDir=yes
UsePreviousGroup=yes
UsePreviousTasks=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked
Name: "quicklaunchicon"; Description: "Create a Quick Launch shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked; OnlyBelowVersion: 6.3

[Files]
Source: "..\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\PRIVACY.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion isreadme

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{#MyAppName} on GitHub"; Filename: "{#MyAppURL}"
Name: "{group}\Privacy policy"; Filename: "{app}\PRIVACY.md"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: quicklaunchicon

; The finish page has "Launch All-in-One Assistant Pro" ticked, which is this
; entry. Nothing runs during a silent install.
[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent

; What the uninstaller removes: the program and the documents it copied into the
; install folder. It never touches the person's own data, which lives in
; %APPDATA%\AllInOneAssistantPro: settings, notes, to-dos, timers, chats, skills
; and the error log all stay where they are.
[UninstallDelete]
Type: files; Name: "{app}\{#MyAppExeName}"
Type: files; Name: "{app}\LICENSE"
Type: files; Name: "{app}\README.md"
Type: files; Name: "{app}\PRIVACY.md"

[Messages]
SetupWindowTitle=Setup - {#MyAppName} {#MyAppVersion} ({#MyAppArch})
WelcomeLabel1=Welcome to the {#MyAppName} {#MyAppVersion} ({#MyAppArch}) Setup Wizard
WelcomeLabel2=This will install {#MyAppName} {#MyAppVersion} on your computer.%n%nIt is a screen-reader-first assistant for Windows: it answers in words, speaks them, and asks before it does anything that changes this computer.%n%nPython is not needed. Everything it needs is inside this installer.%n%nTo continue, press Next.
FinishedHeadingLabel=Completing the {#MyAppName} {#MyAppVersion} Setup Wizard
FinishedLabelNoIcons={#MyAppName} {#MyAppVersion} is installed. Type help in the assistant to see what it can do.
