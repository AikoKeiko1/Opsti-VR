; Instalador de Aikest para PC. Lo compila publicar.py:
;   ISCC /DVersion=1.0.0 /DArchivos=<carpeta con lo que se publica> /DSalida=<carpeta> aikest.iss
#define Nombre "Aikest"

[Setup]
AppId={{6F0B1C52-3C1E-4E0B-9B53-0A1D7C6E41A9}
AppName={#Nombre}
AppVersion={#Version}
AppPublisher=AikoKeiko1
AppPublisherURL=https://github.com/AikoKeiko1/Opsti-VR
; Para un solo usuario: no pide administrador y Aikest puede guardar sus ajustes en su carpeta
PrivilegesRequired=lowest
DefaultDirName={autopf}\Aikest
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir={#Salida}
OutputBaseFilename=Aikest-Instalador
SetupIconFile={#SourcePath}\..\marca\aikest.ico
UninstallDisplayIcon={app}\alvr\Aikest.exe
UninstallDisplayName={#Nombre}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=no

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "escritorio"; Description: "Crear un acceso directo en el escritorio"
Name: "panel"; Description: "Panel de FPS en la muñeca. Guarda en tu PC un registro del rendimiento y descarga uv, un programa gratuito de Astral"; Flags: unchecked

[Files]
Source: "{#Archivos}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{autoprograms}\Aikest\Aikest"; Filename: "{app}\alvr\Aikest.exe"
Name: "{autoprograms}\Aikest\Crear informe"; Filename: "{app}\Crear informe.bat"
Name: "{autoprograms}\Aikest\Guía"; Filename: "{app}\LEEME.md"
Name: "{autodesktop}\Aikest"; Filename: "{app}\alvr\Aikest.exe"; Tasks: escritorio

[Run]
Filename: "{cmd}"; Parameters: "/C winget install --id astral-sh.uv -e || pause"; StatusMsg: "Instalando uv para el panel…"; Tasks: panel; Check: FaltaUv; Flags: skipifsilent
Filename: "{app}\alvr\Aikest.exe"; Description: "Abrir Aikest"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{app}\alvr\Aikest.exe"; Parameters: "--desinstalar"; RunOnceId: "limpiar"

[Code]
function Abierto(Programa: String): Boolean;
var R: Integer;
begin
  Result := Exec(ExpandConstant('{cmd}'), '/C tasklist /fi "imagename eq ' + Programa + '" /fo csv /nh | find /i "' + Programa + '"',
    '', SW_HIDE, ewWaitUntilTerminated, R) and (R = 0);
end;

{ SteamVR tiene abierto el controlador: a medias quedaría una mezcla de versiones }
function EsperarCierre: Boolean;
begin
  Result := True;
  while Abierto('Aikest.exe') or Abierto('vrserver.exe') do
    if SuppressibleMsgBox('Cierra Aikest y SteamVR para continuar.', mbError, MB_RETRYCANCEL, IDCANCEL) <> IDRETRY then
    begin
      Result := False;
      Exit;
    end;
end;

{ Sus dos ayudantes se quedan esperando a SteamVR en ventanas minimizadas }
procedure CerrarAyudantes;
var R: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/f /im "Aikest Escritorio.exe"', '', SW_HIDE, ewWaitUntilTerminated, R);
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/f /t /fi "windowtitle eq Telemetria Aikest*"', '', SW_HIDE, ewWaitUntilTerminated, R);
end;

function InitializeSetup: Boolean;
begin
  Result := EsperarCierre;
end;

function InitializeUninstall: Boolean;
begin
  Result := EsperarCierre;
end;

function FaltaUv: Boolean;
var R: Integer;
begin
  Result := not (Exec(ExpandConstant('{cmd}'), '/C where uv', '', SW_HIDE, ewWaitUntilTerminated, R) and (R = 0));
end;

procedure CurStepChanged(Paso: TSetupStep);
var T: String;
begin
  if Paso = ssInstall then CerrarAyudantes;
  if Paso = ssPostInstall then
  begin
    T := ExpandConstant('{app}\telemetria\');
    if WizardIsTaskSelected('panel') then
    begin
      DeleteFile(T + 'sin-panel');
      SaveStringToFile(T + 'con-panel', '', False);
    end else
    begin
      DeleteFile(T + 'con-panel');
      SaveStringToFile(T + 'sin-panel', '', False);
    end;
  end;
end;

procedure CurUninstallStepChanged(Paso: TUninstallStep);
begin
  if Paso = usUninstall then CerrarAyudantes;
  if (Paso = usPostUninstall) and DirExists(ExpandConstant('{app}')) then
    if SuppressibleMsgBox('¿Borrar también tus ajustes, visores y registros de Aikest?', mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
    begin
      { Solo lo suyo: en la carpeta elegida podría haber otras cosas }
      DelTree(ExpandConstant('{app}\alvr'), True, True, True);
      DelTree(ExpandConstant('{app}\telemetria'), True, True, True);
      DelTree(ExpandConstant('{app}\escritorio-vr'), True, True, True);
      RemoveDir(ExpandConstant('{app}'));
    end;
end;
