[Setup]
AppId=XMON4U.MicUplink
AppName=MicUplink
AppVersion=1.0.1
AppPublisher=XMON4U
AppPublisherURL=https://github.com/Xmon4u/MicUplink
DefaultDirName={localappdata}\Programs\MicUplink
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
WizardStyle=modern
SetupIconFile=MicUplink.ico
UninstallDisplayIcon={app}\MicUplink.exe
LicenseFile=LICENSE
OutputDir=dist
OutputBaseFilename=MicUplink-Setup
Compression=lzma2
SolidCompression=yes
DisableProgramGroupPage=yes
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "dist\MicUplink.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"
Source: "*-LICENSE.txt"; DestDir: "{app}"
Source: "README.md"; DestDir: "{app}"
[Icons]
Name: "{userprograms}\MicUplink"; Filename: "{app}\MicUplink.exe"
Name: "{userdesktop}\MicUplink"; Filename: "{app}\MicUplink.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\MicUplink.exe"; Description: "Launch MicUplink"; Flags: nowait postinstall skipifsilent
