#define MyAppName "My Planner"
#define MyAppVersion "0.1.0"
#define MyAppExeName "My Planner.exe"

[Setup]
AppId={{B1A2C3D4-E5F6-4789-ABCD-1234567890AB}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\My Planner
DefaultGroupName={#MyAppName}
OutputDir=installer
OutputBaseFilename=MyPlanner_Setup
SetupIconFile=MyPlanner.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma
SolidCompression=yes
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"; Flags: checkedonce

[Files]
Source: "dist\My Planner\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Dirs]
Name: "{userappdata}\MyPlanner"; Permissions: users-modify

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch My Planner"; Flags: postinstall nowait skipifsilent
