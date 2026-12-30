"""Prepara Aikest para publicar y comprueba que no falte ni sobre nada. No sube nada a internet.

Uso: python publicar.py [carpeta del repositorio]   (por defecto ../Opsti-VR)
Antes: ./compilar.sh pc, ./compilar.sh quest y escritorio-vr/compilar.bat
Necesita Inno Setup 6 para el instalador: winget install JRSoftware.InnoSetup
"""
import getpass, hashlib, os, re, shutil, socket, subprocess, sys, tempfile, zipfile
from pathlib import Path

M = Path(__file__).resolve().parent
R = Path(sys.argv[1] if len(sys.argv) > 1 else M.parent / "Opsti-VR").resolve()
PC = M / "ALVR/build/alvr_streamer_windows"
# Nombre en el ZIP: de dónde sale. Lo que no esté aquí no se publica.
ZIP = {
    **{f"alvr/{f}": PC / f for f in ("Aikest.exe", "driver.vrdrivermanifest", "bin/win64/driver_alvr_server.dll",
                                    "bin/win64/openvr_api.dll", "bin/win64/vcruntime140_1.dll")},
    **{f: M / f for f in ("Jugar.bat", "Crear informe.bat", "escritorio-vr/Aikest Escritorio.exe", "escritorio-vr/icono.png",
                          "escritorio-vr/openvr_api.dll", "telemetria/Telemetria.bat", "telemetria/equipo.py",
                          "telemetria/informe.py", "telemetria/telemetria.py", "telemetria/textura.py")},
    "LICENCIAS-TERCEROS.txt": R / "LICENCIAS-TERCEROS.txt", "PRIVACIDAD.md": R / "PRIVACIDAD.md",
    "LICENSE-ALVR.txt": R / "LICENSE", "LICENSE-OpenVR.txt": R / "LICENSE-OpenVR",
}
CODIGO = ("Jugar.bat", "Crear informe.bat", "Medir imagenes.bat", "publicar.py", "instalador/aikest.iss", "marca/aikest.ico", "escritorio-vr/compilar.bat", "escritorio-vr/escritorio.cpp",
          "escritorio-vr/pantallas.h", "escritorio-vr/icono.png", "escritorio-vr/icono.rc",
          *(f"telemetria/{f}" for f in ("Telemetria.bat", "equipo.py", "informe.py", "leer_informes.py", "medir_imagenes.py", "pruebas.py",
                                        "telemetria.py", "textura.py", "vigilar.py")))


def exigir(bien, texto):
    if not bien:
        sys.exit(f"NO PUBLICAR: {texto}")


def limpiar(datos):
    """Rust deja en el .exe la ruta de la carpeta del usuario. Se cambia por otro texto igual de largo."""
    nombre = getpass.getuser().encode()
    return re.sub(rb"(?i)(Users[\\/]{1,2})" + re.escape(nombre), lambda m: m[1] + b"usuario".ljust(len(nombre), b"_")[:len(nombre)], datos)


def privado(datos):
    correo = subprocess.run(["git", "config", "--global", "user.email"], capture_output=True, text=True).stdout.strip()
    for s in filter(lambda s: len(s) > 3, (getpass.getuser(), socket.gethostname(), "" if "noreply" in correo else correo)):
        for codigo in ("utf-8", "utf-16-le"):
            if s.lower().encode(codigo) in datos.lower():
                return "tu usuario, tu PC o tu correo"
    return "una IP de tu red" if re.search(rb"(?<![\d.])(?:192\.168|10\.\d+|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+(?![\d.])", datos) else None


def leeme():
    """El README sin imágenes ni enlaces que solo funcionan en GitHub."""
    t = (R / "README.md").read_text(encoding="utf-8")
    for viejo, nuevo in ((r'<p align="center"><img[^\n]*\n\n', ""), (r"\| En el PC \| En el visor \|\n[^\n]*\n[^\n]*\n\n", ""),
                         (r"\[Aikest-Instalador\.exe\]\([^)]*\)", "Aikest-Instalador.exe"),
                         (r"\[Aikest-PC\.zip\]\([^)]*\)", "Aikest-PC.zip"), (r"\[Aikest-Quest\.apk\]\([^)]*\)", "Aikest-Quest.apk"),
                         (r'<img src="imagenes/panel\.png"[^\n]*\n\n', ""), (r"\[licencia MIT\]\(LICENSE\)", "licencia MIT (LICENSE-ALVR.txt)"),
                         (r"\[licencia BSD\]\(LICENSE-OpenVR\)", "licencia BSD (LICENSE-OpenVR.txt)"),
                         (r"\[LICENCIAS-TERCEROS\.txt\]\([^)]*\)", "LICENCIAS-TERCEROS.txt")):
        t, veces = re.subn(viejo, lambda _: nuevo, t)
        exigir(veces == 1, f"el README ha cambiado y no encuentro {viejo}")
    return t.encode()


def parche():
    """Todos los cambios sobre ALVR, también los archivos nuevos, sin tocar el índice de Git del proyecto."""
    with tempfile.TemporaryDirectory() as x:
        git = lambda *a: subprocess.run(["git", "-C", M / "ALVR", *a], check=True, capture_output=True,
                                        env={**os.environ, "GIT_INDEX_FILE": str(Path(x, "indice"))}).stdout
        git("read-tree", "HEAD")
        git("add", "-A", "--", "alvr", "Cargo.lock")
        return git("diff", "--cached", "--binary", "HEAD")


def instalador(archivos, version, destino):
    """Un solo .exe con lo mismo que el ZIP."""
    iscc = next((p for c in ("LOCALAPPDATA", "ProgramFiles(x86)", "ProgramFiles")
                 for p in [Path(os.environ.get(c, "."), "Programs" if c == "LOCALAPPDATA" else "", "Inno Setup 6/ISCC.exe")] if p.exists()), None)
    exigir(iscc, "falta Inno Setup 6")
    with tempfile.TemporaryDirectory() as x:
        for n, datos in archivos.items():
            f = Path(x, "archivos", n)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(datos)
        r = subprocess.run([iscc, "/Qp", f"/DVersion={version}", f"/DArchivos={Path(x, 'archivos')}", f"/DSalida={x}",
                            M / "instalador/aikest.iss"], capture_output=True, text=True, errors="replace")
        exigir(r.returncode == 0, f"el instalador no compila: {r.stdout}{r.stderr}")
        shutil.copyfile(Path(x, "Aikest-Instalador.exe"), destino)


def main():
    version_rs = (M / "ALVR/alvr/common/src/version.rs").read_text(encoding="utf-8")
    version = re.search(r'AIKEST_VERSION: &str = "([\d.]+)"', version_rs)[1]
    readme = (R / "README.md").read_text(encoding="utf-8")
    exigir(f"**Versión {version}.**" in readme and f"**{version}**" in readme, f"el README no habla de la versión {version}")
    apk = M / "ALVR/build/alvr_client_android/alvr_client_android.apk"
    for f in (*ZIP.values(), *(M / f for f in CODIGO), apk):
        exigir(f.is_file(), f"falta {f}")
    fuentes = [f for f in (M / "ALVR/alvr").rglob("*") if f.suffix in (".rs", ".cpp", ".h", ".toml", ".wgsl")]
    for f in (PC / "Aikest.exe", PC / "bin/win64/driver_alvr_server.dll", apk):
        ultimo = max((x for x in fuentes if f.name == "Aikest.exe" or "dashboard" not in x.parts), key=lambda x: x.stat().st_mtime)
        exigir(f.stat().st_mtime > ultimo.stat().st_mtime, f"{f.name} es más antiguo que {ultimo.name}: compila otra vez")
    exigir((M / "escritorio-vr/Aikest Escritorio.exe").stat().st_mtime > max((M / "escritorio-vr" / f).stat().st_mtime
           for f in ("escritorio.cpp", "pantallas.h")), "Aikest Escritorio.exe es antiguo: compila otra vez")

    zip_ = {n: limpiar(f.read_bytes()) for n, f in ZIP.items()}
    zip_["LEEME.md"], zip_["VERSION.txt"] = leeme(), f"Aikest {version}\n".encode()
    codigo = {f: (M / f).read_bytes() for f in CODIGO} | {"mi-version.patch": parche()}
    exigir(version.encode() in zip_["alvr/Aikest.exe"], f"Aikest.exe no es la versión {version}")
    with zipfile.ZipFile(apk) as z:
        dentro_apk = {f"APK {n}": z.read(n) for n in z.namelist()}
    for n, datos in (*zip_.items(), *codigo.items(), *dentro_apk.items()):
        exigir(not (que := privado(datos)), f"{n} contiene {que}")

    # Todo comprobado: a partir de aquí se escribe
    (R / "descargas").mkdir(exist_ok=True)
    with zipfile.ZipFile(R / "descargas/Aikest-PC.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n, datos in sorted(zip_.items()):
            z.writestr(f"Aikest-PC/{n}", datos)
    instalador(zip_, version, R / "descargas/Aikest-Instalador.exe")
    shutil.copyfile(apk, R / "descargas/Aikest-Quest.apk")
    (R / "descargas/SHA256SUMS.txt").write_text("".join(
        f"{hashlib.sha256((R / 'descargas' / n).read_bytes()).hexdigest()}  {n}\n" for n in ("Aikest-Instalador.exe", "Aikest-PC.zip", "Aikest-Quest.apk")), newline="\n")
    (R / "VERSION.txt").write_bytes(zip_["VERSION.txt"])  # la lee el aviso de versiones nuevas
    for n, datos in codigo.items():
        (R / "codigo" / n).parent.mkdir(parents=True, exist_ok=True)
        (R / "codigo" / n).write_bytes(datos)
    print(f"Aikest {version} preparado en {R}. {len(zip_)} archivos en el ZIP y en el instalador, sin datos personales. No se ha subido nada.")


if __name__ == "__main__":
    main()
