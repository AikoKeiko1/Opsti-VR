# Instala o quita el controlador del monitor virtual (Virtual Display Driver, licencia MIT).
#   monitor-virtual.ps1                   descarga la versión comprobada de su página oficial e instala
#   monitor-virtual.ps1 -Zip <archivo>    instala un archivo ya descargado
#   monitor-virtual.ps1 -Quitar           lo desinstala
param([string]$Zip, [switch]$Quitar, [switch]$Elevado)
$ErrorActionPreference = 'Stop'
$huella = '9238068c6288e05445381e7bfb111d71e1a554d44f5f9293d5156d181c83c066'  # 26.12.3, x64
$enlace = 'https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/download/26.12.3/VirtualDisplayDriver-x64.Driver.Only.zip'
$destino = 'C:\VirtualDisplayDriver'
$registro = Join-Path $PSScriptRoot 'monitor-virtual.log'

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
    if ($Elevado) { 'No se han conseguido permisos de administrador.'; exit 1 }
    if (-not $Quitar -and -not $Zip) {
        $ProgressPreference = 'SilentlyContinue'
        [Net.ServicePointManager]::SecurityProtocol = 'Tls12'
        $Zip = Join-Path $env:TEMP 'VirtualDisplayDriver-26.12.3-x64.zip'
        "Descargando Virtual Display Driver 26.12.3 (0,2 MB)..."
        Invoke-WebRequest $enlace -OutFile $Zip -UseBasicParsing
    }
    $a = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-Elevado')
    if ($Quitar) { $a += '-Quitar' } else { $a += @('-Zip', "`"$((Resolve-Path -LiteralPath $Zip).Path)`"") }
    $p = Start-Process powershell.exe -Verb RunAs -ArgumentList $a -Wait -PassThru
    if (Test-Path $registro) { Get-Content $registro -Tail 25 }
    exit $p.ExitCode
}

function Buscar-Equipo { Get-PnpDevice -Class Display -ErrorAction SilentlyContinue | Where-Object { $_.HardwareID -contains 'Root\MttVDD' } }

function Quitar-Todo {
    $inf = Buscar-Equipo | ForEach-Object {
        (Get-PnpDeviceProperty -InstanceId $_.InstanceId -KeyName 'DEVPKEY_Device_DriverInfPath' -ErrorAction SilentlyContinue).Data
        pnputil /remove-device $_.InstanceId | Out-Host
    } | Where-Object { $_ -match '^oem\d+\.inf$' } | Select-Object -Unique
    foreach ($i in $inf) { pnputil /delete-driver $i /uninstall | Out-Host }
}

Start-Transcript -Path $registro -Force | Out-Null
$codigo = 0
try {
    if ($Quitar) { Quitar-Todo; "Quitado. La carpeta $destino se conserva."; return }
    if (Buscar-Equipo) { 'Ya estaba instalado.'; return }
    if ((Get-FileHash -LiteralPath $Zip -Algorithm SHA256).Hash -ne $huella) { throw 'El archivo no es el esperado: la huella no coincide.' }

    $tmp = Join-Path $env:TEMP ('aikest-monitor-' + [guid]::NewGuid())
    Expand-Archive -LiteralPath $Zip -DestinationPath $tmp
    $inf = @(Get-ChildItem $tmp -Recurse -Filter MttVDD.inf)
    if ($inf.Count -ne 1) { throw 'No encuentro el controlador dentro del archivo.' }
    $origen = $inf[0].DirectoryName
    foreach ($c in Get-ChildItem $origen -Filter *.cat) {
        $f = Get-AuthenticodeSignature -LiteralPath $c.FullName
        "Firma: $($f.Status), $($f.SignerCertificate.Subject)"
        if ($f.Status -ne 'Valid') { throw 'La firma del controlador no es válida.' }
    }
    if (-not (Get-ChildItem $origen -Filter *.cat)) { throw 'El controlador no viene firmado.' }
    if (Test-Path $destino) { Rename-Item $destino ("VirtualDisplayDriver-anterior-" + (Get-Date -Format yyyyMMdd-HHmmss)) }  # sin equipo instalado, son restos
    Copy-Item -LiteralPath $origen -Destination $destino -Recurse

    # Un monitor, con resoluciones cómodas de leer en el visor
    $xml = Join-Path $destino 'vdd_settings.xml'
    if (-not (Test-Path $xml)) {
        $otro = Get-ChildItem $tmp -Recurse -Filter vdd_settings.xml | Select-Object -First 1
        if (-not $otro) { throw 'Falta vdd_settings.xml.' }
        Copy-Item $otro.FullName $xml
    }
    $d = New-Object Xml.XmlDocument
    $d.PreserveWhitespace = $true
    $d.Load($xml)
    $d.vdd_settings.monitors.count = '1'
    $res = $d.SelectSingleNode('/vdd_settings/resolutions')
    $res.RemoveAll()
    foreach ($r in @(1920, 1080), @(2560, 1440)) {
        $n = $res.AppendChild($d.CreateElement('resolution'))
        $n.InnerXml = "<width>$($r[0])</width><height>$($r[1])</height><refresh_rate>60</refresh_rate>"
    }
    $d.Save($xml)

    Add-Type -TypeDefinition @'
using System; using System.ComponentModel; using System.Runtime.InteropServices; using System.Text;
public static class EquipoRaiz {
    [StructLayout(LayoutKind.Sequential)] struct Info { public int tam; public Guid clase; public uint nodo; public IntPtr r; }
    [DllImport("setupapi.dll", SetLastError = true)] static extern IntPtr SetupDiCreateDeviceInfoList(ref Guid c, IntPtr v);
    [DllImport("setupapi.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool SetupDiCreateDeviceInfoW(IntPtr l, string n, ref Guid c, string d, IntPtr v, uint f, ref Info i);
    [DllImport("setupapi.dll", SetLastError = true)] static extern bool SetupDiSetDeviceRegistryPropertyW(IntPtr l, ref Info i, uint p, byte[] b, int n);
    [DllImport("setupapi.dll", SetLastError = true)] static extern bool SetupDiCallClassInstaller(uint f, IntPtr l, ref Info i);
    [DllImport("setupapi.dll")] static extern bool SetupDiDestroyDeviceInfoList(IntPtr l);
    [DllImport("newdev.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool UpdateDriverForPlugAndPlayDevicesW(IntPtr v, string id, string inf, uint f, out bool reinicio);
    static void Ok(bool b, string q) { if (!b) throw new Exception(q + ": " + new Win32Exception(Marshal.GetLastWin32Error()).Message); }
    public static bool Crear(string id, string inf) {
        var c = new Guid("4d36e968-e325-11ce-bfc1-08002be10318");
        var l = SetupDiCreateDeviceInfoList(ref c, IntPtr.Zero);
        Ok(l != new IntPtr(-1), "Lista");
        try {
            var i = new Info(); i.tam = Marshal.SizeOf(i);
            Ok(SetupDiCreateDeviceInfoW(l, "Display", ref c, null, IntPtr.Zero, 1, ref i), "Crear");
            var b = Encoding.Unicode.GetBytes(id + "\0\0");
            Ok(SetupDiSetDeviceRegistryPropertyW(l, ref i, 1, b, b.Length), "Identificador");
            Ok(SetupDiCallClassInstaller(0x19, l, ref i), "Registrar");
        } finally { SetupDiDestroyDeviceInfoList(l); }
        bool r; Ok(UpdateDriverForPlugAndPlayDevicesW(IntPtr.Zero, id, inf, 1, out r), "Instalar"); return r;
    }
}
'@
    try { $reiniciar = [EquipoRaiz]::Crear('Root\MttVDD', (Join-Path $destino 'MttVDD.inf')) }
    catch { Quitar-Todo; throw }
    "Instalado. Hace falta reiniciar el PC: $reiniciar"
    Buscar-Equipo | Format-List Status, FriendlyName, InstanceId
} catch { "ERROR: $($_.Exception.Message)"; $codigo = 1 }
finally { Stop-Transcript | Out-Null; $global:LASTEXITCODE = $codigo }
exit $codigo
