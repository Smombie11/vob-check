; VOB-Check - Inno Setup-Skript
; Sprache: Deutsch
; Kompiliert mit Inno Setup 6.x

#define AppName "VOB-Check"
#define AppPublisher "VOB-Check Entwickler"
#define AppVersionValue ReadIni(AddBackslash(SourcePath) + "..\version.txt", "Version", "Number", "1.0.0")
#define AppSourceDir "..\dist\VOB-Check"

[Setup]
AppName={#AppName}
AppVersion={#AppVersionValue}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\VOB-Check
DefaultGroupName={#AppName}
OutputDir={#SourcePath}\output
OutputBaseFilename=VOB-Check-Setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
CreateAppDir=yes
CreateUninstallRegKey=yes
UninstallDisplayName={#AppName}
WizardStyle=modern
AppId={{2C7D5C0F-3A4C-4B4A-AC5B-E7A4F2C1C5A1}}

[Languages]
Name: "deutsch"; MessagesFile: "compiler:Languages\German.isl"

[Files]
Source: "{#AppSourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "baupruef.db,storage\*"
Source: "{#AppSourceDir}\baupruef.db"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist uninsneveruninstall

[Icons]
Name: "{group}\VOB-Check"; Filename: "{app}\VOB-Check.exe"; WorkingDir: "{app}"
Name: "{commondesktop}\VOB-Check"; Filename: "{app}\VOB-Check.exe"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{userdesktop}\VOB-Check"; Filename: "{app}\VOB-Check.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Run]
Filename: "{app}\VOB-Check.exe"; Description: "VOB-Check starten"; Flags: nowait postinstall skipifsilent

[Code]
function IsPreviousVersionInstalled(): Boolean;
begin
  Result :=
    RegKeyExists(HKLM, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\VOB-Check_is1') or
    RegKeyExists(HKCU, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\VOB-Check_is1');
end;

function GetPreviousUninstallString(): string;
var
  s: string;
begin
  Result := '';

  if RegQueryStringValue(HKLM, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\VOB-Check_is1', 'UninstallString', s) then
    Result := s
  else if RegQueryStringValue(HKCU, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\VOB-Check_is1', 'UninstallString', s) then
    Result := s;
end;

function InitializeSetup(): Boolean;
var
  uninstallString: string;
  resultCode: Integer;
begin
  Result := True;

  if IsPreviousVersionInstalled() then
  begin
    uninstallString := GetPreviousUninstallString();

    if uninstallString <> '' then
    begin
      if not Exec(uninstallString, '/VERYSILENT /NORESTART /SUPPRESSMSGBOXES', '', SW_HIDE, ewWaitUntilTerminated, resultCode) then
      begin
        MsgBox('Die ältere Version konnte nicht automatisch deinstalliert werden. Bitte deinstallieren Sie sie manuell und starten Sie die Installation erneut.', mbError, MB_OK);
        Result := False;
      end;
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
  begin
    if MsgBox(
         'Benutzerdaten löschen? (baupruef.db und storage-Verzeichnis)' + #13#10 +
         'Standard: Nein',
         mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
    begin
      if FileExists(ExpandConstant('{app}\baupruef.db')) then
        DeleteFile(ExpandConstant('{app}\baupruef.db'));

      if DirExists(ExpandConstant('{app}\storage')) then
        DelTree(ExpandConstant('{app}\storage'), True, True, True);
    end;
  end;
end;
