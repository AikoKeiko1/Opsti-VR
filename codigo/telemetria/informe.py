# /// script
# requires-python = ">=3.11"
# ///
"""Prepara un informe de rendimiento sin tu nombre ni tu IP. No envía nada: lo enseña, lo guarda y tú decides si lo mandas.

Solo pasa lo que está en las listas de este archivo. Nunca incluye nombres, direcciones, rutas, fechas ni horas.
"""
import argparse, csv, json, os, platform, re, statistics, subprocess, sys, webbrowser
from pathlib import Path

AQUI = Path(__file__).resolve().parent
FORMULARIO = "https://github.com/AikoKeiko1/Opsti-VR/issues/new?template=informe.yml"
VISORES = {"Quest 1", "Quest 2", "Quest 3", "Quest 3S", "Quest Pro", "Pico Neo 3", "Pico 4", "Pico 4 Pro", "Pico 4 Enterprise",
           "Pico 4 Ultra", "Pico G3", "VIVE Focus 3", "VIVE Focus Vision", "VIVE XR Elite", "YVR", "Play For Dream MR", "Lynx Headset"}
LIMITES = {"Todo bien", "Sin juego", "Gráfica muy caliente", "Red", "Visor", "Vídeo", "VRAM llena", "Procesador y gráfica al límite",
           "Procesador", "Gráfica", "FPS por debajo de lo previsto", "El visor pierde imágenes", "Batería baja", "Latencia alta",
           "Gráfica caliente", "RAM casi llena", "VRAM casi llena"}
MEDIDAS = ("latencia_ms", "codificar_ms", "red_ms", "decodificar_ms", "mbps", "cpu_ms", "gpu_ms", "cpu_pct", "nucleo_pct",
           "ram_pct", "gpu_pct", "vram_pct", "gpu_c", "hotspot_c")
AJUSTES = re.compile(r"(a medida|[\d.]{1,5})/(no|[\d.]{1,5})/(H264|Hevc|AV1)/(Quality|Balanced|Speed)/(no|[\d.]{1,5})/(no|\d{1,5})")
PIEZA = re.compile(r"(AMD|NVIDIA|Intel|Radeon|GeForce|Ryzen|Core|Ultra|Arc|Xeon|Athlon|Threadripper|Graphics|Processor|Laptop|GPU|CPU|"
                   r"RTX|GTX|GT|RX|XT|XTX|GRE|Ti|SUPER|PRO|Pro|Max|HX|AI|Iris|Xe|UHD|HD|Vega|Quadro|w/|with|\d+-Core|"
                   r"\d+th|Gen|@|[\d.]+GHz|(i[3579]-?)?\d{1,5}[A-Z]{0,3}\d?[A-Z]?|[ABM]\d{3,4}[A-Z]?|[3579])")


def pieza(nombre):
    """Deja solo palabras habituales de un modelo: el nombre de un equipo se puede cambiar a mano."""
    limpio = re.sub(r"\((R|TM|C)\)", " ", nombre or "", flags=re.I)
    return " ".join(p for p in limpio.split() if PIEZA.fullmatch(p))[:70] or "desconocido"


def leer_registro_windows(clave, valor):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, clave) as k:
            return winreg.QueryValueEx(k, valor)[0]
    except OSError:
        return None


def graficas():
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    todas = (pieza(leer_registro_windows(rf"{base}\{i:04d}", "DriverDesc")) for i in range(12))
    return sorted({g for g in todas if re.search(r"Radeon|GeForce|Arc|Iris|UHD|HD|Quadro|RTX", g)})


def equipo():
    import ctypes as c
    from equipo import _Memoria
    m = _Memoria(size=c.sizeof(_Memoria))
    c.windll.kernel32.GlobalMemoryStatusEx(c.byref(m))
    return {"procesador": pieza(leer_registro_windows(r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString")),
            "graficas": graficas(), "ram_gb": round(m.total / 2**30 / 4) * 4, "windows": 11 if int(platform.version().split(".")[-1]) >= 22000 else 10}


def visores(sesion):
    try:
        clientes = json.loads(sesion.read_text(encoding="utf-8"))["client_connections"].values()
        return sorted({x["display_name"] if x.get("display_name") in VISORES else "otro" for x in clientes})
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        return []


def numero(v):
    try:
        x = float(v)
        return x if 0 <= x < 1e6 else None
    except (TypeError, ValueError):
        return None


def resumir(filas):
    """Resume una sesión de juego, o None si es demasiado corta. Hay unas dos lecturas por segundo."""
    juego = [f for f in filas if (numero(f.get("fps_juego")) or 0) > 0 and (numero(f.get("fps_visor")) or 0) > 0]
    if len(juego) < 120:
        return None
    fps = lambda k: round(sum(numero(f[k]) for f in juego) / len(juego), 1)  # cada lectura cubre el mismo tiempo
    s = {"minutos": round(len(juego) / 120), "hz": round(statistics.median(numero(f.get("hz")) or 0 for f in juego)),
         "fps_juego": fps("fps_juego"), "fps_visor": fps("fps_visor"),
         "fps_juego_peor_5": round(sorted(numero(f["fps_juego"]) for f in juego)[len(juego) // 20], 1)}
    puestos = {f.get("ajustes") for f in juego}
    puesto = puestos.pop() if len(puestos) == 1 else None
    s["ajustes"] = puesto if puesto and AJUSTES.fullmatch(puesto) else "desconocido"
    con = juego[-1].get("version") or ""
    s["version"] = con if re.fullmatch(r"[\d.]{1,12}|desarrollo", con) else "desconocida"
    for k in MEDIDAS:
        v = sorted(x for x in (numero(f.get(k)) for f in juego) if x is not None)
        if v:
            s[k] = [round(v[len(v) // 2], 1), round(v[len(v) * 95 // 100], 1)]  # lo normal y el 5 % más alto
    s["paquetes_perdidos_por_minuto"] = round(sum(numero(f.get("perdidos_s")) or 0 for f in juego) / len(juego) * 60, 1)
    cuenta = {}
    for f in juego:
        t = f.get("limita") if f.get("limita") in LIMITES else "otro"
        cuenta[t] = cuenta.get(t, 0) + 1
    s["que_limita_pct"] = {t: round(100 * n / len(juego)) for t, n in sorted(cuenta.items(), key=lambda x: -x[1]) if n * 100 >= len(juego)}
    return s


def crear(registros, sesion, cuantas=5):
    sesiones = []
    for ruta in sorted(registros.glob("*.csv"), reverse=True):  # las más recientes primero
        try:
            with open(ruta, encoding="utf-8", newline="") as f:
                s = resumir(list(csv.DictReader(f)))
        except (OSError, ValueError, csv.Error):
            continue
        if s:
            sesiones.append(s)
        if len(sesiones) == cuantas:
            break
    return {"informe_aikest": 1, "equipo": equipo(), "visores": visores(sesion), "sesiones": sesiones}


def si(pregunta):
    try:
        return input(f"{pregunta} (S/N) ").strip().lower() in ("s", "si", "sí")
    except EOFError:
        return False


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registros", type=Path, default=AQUI / "registros")
    p.add_argument("--salida", type=Path, default=AQUI.parent / "informe-aikest.json")
    a = p.parse_args()
    sesion = next((r for r in (AQUI.parent / b / "session.json" for b in ("alvr", "ALVR/build/alvr_streamer_windows")) if r.exists()), Path("no"))
    informe = crear(a.registros, sesion)
    if not informe["sesiones"]:
        print("Todavía no hay datos. Juega al menos un minuto con el panel de FPS abierto y vuelve a intentarlo.")
        return
    texto = json.dumps(informe, ensure_ascii=False, indent=1)
    texto = re.sub(r"\[\s+([\d.]+),\s+([\d.]+)\s+\]", r"[\1, \2]", texto)
    print("INFORME DE RENDIMIENTO DE AIKEST\n\nEsto es TODO lo que contiene:\n")
    print(texto)
    print("\nEn las medidas con dos números, el primero es lo normal y el segundo, el valor más alto (sin contar picos sueltos).\n"
          "No incluye tu nombre, tu IP, tus archivos, ni cuándo o con quién juegas.\nTodavía no se ha enviado nada.\n")
    if not si("¿Quieres guardarlo?"):
        print("De acuerdo. No se ha guardado ni enviado nada.")
        return
    try:
        a.salida.write_text(texto, encoding="utf-8")
    except OSError as x:
        print(f"No se ha podido guardar: {x}")
        return
    print(f"\nGuardado en: {a.salida}\n\nPara enviarlo hace falta una cuenta de GitHub. El informe será PÚBLICO y se verá junto a tu usuario.")
    if not si("¿Abro la página para enviarlo?"):
        print("De acuerdo. Se queda solo en tu PC; puedes borrarlo cuando quieras.")
        return
    try:
        copiado = not subprocess.run([Path(os.environ["SystemRoot"]) / "System32/clip.exe"], input=texto.encode("utf-16")).returncode
    except OSError:
        copiado = False
    webbrowser.open(FORMULARIO)
    print("\nEl informe está copiado: pégalo en la página con Ctrl+V, revísalo y pulsa el botón de enviar." if copiado
          else "\nAbre el archivo guardado, copia el texto y pégalo en la página.")


if __name__ == "__main__":
    main()
