; Windows-Installer (Inno Setup 6). Wird in der CI aufgerufen:
;   iscc /DAppVersion=0.5.0 /DSourceDir=..\..\dist\Berea /DOutputDir=..\..\dist\pakete installer.iss
; Installiert ohne Administratorrechte in den Benutzerordner (kann im Dialog geändert werden).

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\..\dist\Berea"
#endif
#ifndef OutputDir
  #define OutputDir "..\..\dist\pakete"
#endif
#define AppName "Berea"
#define AppFile "Berea"

[Setup]
AppId={{6A8F3C52-1D4B-4E2A-9C7E-3B5D1F0A2E91}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Berea
AppPublisherURL=https://github.com/Daaniyl/Berea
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

[CustomMessages]
de.GpuCaption=Grafikkarte
en.GpuCaption=Graphics card
de.GpuDescription=Womit soll Berea die Predigt erkennen?
en.GpuDescription=What should Berea use to recognise the sermon?
de.GpuSub=Mit Grafikkarte erscheint eine Bibelstelle etwa 1–2 statt 5–8 Sekunden nach dem Aussprechen. Das Paket wird beim ersten Start einmalig heruntergeladen. Klappt es nicht, rechnet Berea automatisch auf dem Prozessor. Später änderbar unter Einstellungen → Spracherkennung.%n%nGefunden: %1
en.GpuSub=With a graphics card a Bible reference appears about 1–2 instead of 5–8 seconds after it is said. The package is downloaded once at the first start. If it does not work, Berea computes on the processor automatically. You can change this later in Settings → Speech recognition.%n%nFound: %1
de.GpuCpu=Prozessor – läuft auf jedem PC (wenn unsicher, dies wählen)
en.GpuCpu=Processor – works on every PC (choose this if unsure)
de.GpuNvidia=Grafikkarte NVIDIA (GeForce GTX/RTX) – lädt ca. 1,3 GB
en.GpuNvidia=NVIDIA graphics card (GeForce GTX/RTX) – downloads about 1.3 GB
de.GpuAmd=Grafikkarte AMD Radeon RX 6000/7000 – experimentell, lädt ca. 0,4 GB
en.GpuAmd=AMD Radeon RX 6000/7000 graphics card – experimental, downloads about 0.4 GB
de.GpuUnknown=keine Angabe
en.GpuUnknown=not known

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppFile}.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppFile}.exe"; Tasks: desktopicon

[UninstallDelete]
Type: files; Name: "{app}\grafikkarte.txt"

[Run]
Filename: "{app}\{#AppFile}.exe"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[Code]
// Page "Graphics card": the choice goes into {app}\grafikkarte.txt; Berea downloads the package itself.
var
  GpuPage: TInputOptionWizardPage;
  GpuNames: String;

function DetectGpu(): Integer;   // 0 = none/unknown, 1 = NVIDIA, 2 = AMD Radeon RX 6000/7000
var
  Locator, Service, Items, Item: Variant;
  I: Integer;
  Name: String;
begin
  Result := 0;
  GpuNames := '';
  try
    Locator := CreateOleObject('WbemScripting.SWbemLocator');
    Service := Locator.ConnectServer('.', 'root\CIMV2');
    Items := Service.ExecQuery('SELECT Name FROM Win32_VideoController');
    for I := 0 to Items.Count - 1 do
    begin
      Item := Items.ItemIndex(I);
      Name := Item.Name;
      if GpuNames <> '' then
        GpuNames := GpuNames + ', ';
      GpuNames := GpuNames + Name;
      Name := Uppercase(Name);
      if Pos('NVIDIA', Name) > 0 then
        Result := 1
      else if (Result = 0) and ((Pos('RADEON RX 6', Name) > 0) or (Pos('RADEON RX 7', Name) > 0)) then
        Result := 2;
    end;
  except
    Result := 0;
  end;
end;

procedure InitializeWizard();
var
  Found, Previous: Integer;
begin
  Found := DetectGpu();
  if GpuNames = '' then
    GpuNames := CustomMessage('GpuUnknown');
  GpuPage := CreateInputOptionPage(wpSelectTasks, CustomMessage('GpuCaption'), CustomMessage('GpuDescription'),
    FmtMessage(CustomMessage('GpuSub'), [GpuNames]), True, False);
  GpuPage.Add(CustomMessage('GpuCpu'));
  GpuPage.Add(CustomMessage('GpuNvidia'));
  GpuPage.Add(CustomMessage('GpuAmd'));
  Previous := StrToIntDef(GetPreviousData('Grafikkarte', '-1'), -1);
  if (Previous >= 0) and (Previous <= 2) then
    GpuPage.SelectedValueIndex := Previous
  else if Found = 1 then
    GpuPage.SelectedValueIndex := 1     // AMD is experimental: only on purpose
  else
    GpuPage.SelectedValueIndex := 0;
end;

procedure RegisterPreviousData(PreviousDataKey: Integer);
begin
  SetPreviousData(PreviousDataKey, 'Grafikkarte', IntToStr(GpuPage.SelectedValueIndex));
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Kind: String;
begin
  if CurStep = ssPostInstall then
  begin
    case GpuPage.SelectedValueIndex of
      1: Kind := 'nvidia';
      2: Kind := 'amd';
    else
      Kind := 'cpu';
    end;
    SaveStringToFile(ExpandConstant('{app}\grafikkarte.txt'), Kind, False);
  end;
end;
