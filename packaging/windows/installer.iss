; Windows-Installer (Inno Setup 6). Wird in der CI aufgerufen:
;   iscc /DAppVersion=0.5.0 /DSourceDir=..\..\dist\Bibelstellen-OpenLP /DOutputDir=..\..\dist\pakete installer.iss
; Installiert ohne Administratorrechte in den Benutzerordner (kann im Dialog geändert werden).

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\..\dist\Bibelstellen-OpenLP"
#endif
#ifndef OutputDir
  #define OutputDir "..\..\dist\pakete"
#endif
#define AppName "Bibelstellen für OpenLP"
#define AppFile "Bibelstellen-OpenLP"

[Setup]
AppId={{6A8F3C52-1D4B-4E2A-9C7E-3B5D1F0A2E91}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=OpenLP speech-to-text
AppPublisherURL=https://github.com/Daaniyl/OpenLP_speech-to-text
DefaultDirName={autopf}\{#AppFile}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir={#OutputDir}
OutputBaseFilename={#AppFile}-{#AppVersion}-windows-x64-setup
SetupIconFile=..\icon.ico
UninstallDisplayIcon={app}\{#AppFile}.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppFile}.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppFile}.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppFile}.exe"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
