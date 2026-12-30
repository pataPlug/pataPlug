#define AppName "PataPlug"
#define AppVersion GetEnv("APP_VERSION")
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{B77E9C45-40D2-4D50-9B1A-6B7B8A1A6D20}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=pataPlug
DefaultDirName={autopf}\PataPlug
DefaultGroupName=PataPlug
OutputDir=..\artifacts
OutputBaseFilename=PataPlug-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\PataPlug.WiFi.exe
SetupLogging=yes

[Files]
Source: "..\artifacts\publish\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\PataPlug"; Filename: "{app}\PataPlug.WiFi.exe"
Name: "{autodesktop}\PataPlug"; Filename: "{app}\PataPlug.WiFi.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Run]
Filename: "{app}\PataPlug.WiFi.exe"; Description: "Launch PataPlug"; Flags: postinstall nowait skipifsilent
