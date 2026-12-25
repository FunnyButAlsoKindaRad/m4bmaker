; Inno Setup script for m4bmaker Windows installer
; Called by GitHub Actions after PyInstaller produces dist\m4bmaker\

#define AppName "m4bmaker"
#define AppVersion "2.0.0"
#define AppPublisher "Sageframe"
#define AppURL "https://github.com/FunnyButAlsoKindaRad/m4bmaker"
#define AppExeName "m4bmaker.exe"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
DefaultDirName={autopf}\{#AppName}
UsePreviousAppDir=no
DefaultGroupName={#AppName}
CloseApplications=yes
AllowNoIcons=yes
UninstallDisplayIcon={app}\{#AppExeName}
SetupIconFile=m4bmaker\gui\resources\m4bmaker.ico
LicenseFile=LICENSE
OutputDir=dist
OutputBaseFilename=m4bmaker-windows-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
Type: files; Name: "{app}\m4Bookmaker.exe"

[Files]
Source: "dist\m4bmaker\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
