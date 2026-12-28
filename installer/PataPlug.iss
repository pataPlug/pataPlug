; PataPlug Windows installer (Inno Setup 6)
#define AppName "PataPlug"
#define AppVersion "1.0.0"
#define AppPublisher "PataPlug"
#define AppExeName "PataPlug.WiFi.exe"

[Setup]
AppId={{A4E7C0D1-6C9B-4C4A-9E5F-1A2B3C4D5E6F}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\PataPlug
DefaultGroupName=PataPlug
DisableProgramGroupPage=yes
OutputDir=..\publish
OutputBaseFilename=PataPlug-Setup-x64
SetupIconFile=..\windows\src\PataPlug.WiFi\Assets\pataplug.ico
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
ArchitecturesAllowed=x64
PrivilegesRequired=lowest
CloseApplications=force
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\publish\windows\PataPlug.WiFi.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\PataPlug"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\PataPlug"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch PataPlug"; Flags: postinstall nowait skipifsilent
