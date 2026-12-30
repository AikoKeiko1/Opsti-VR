# /// script
# requires-python = ">=3.11"
# dependencies = ["aiohttp", "pillow"]
# ///
"""¿Se distinguen las imágenes nuevas de VRChat de las repetidas? Hace falta saberlo para crear imágenes intermedias.

Compara lo que recibe Aikest con lo que SteamVR dice del juego. No guarda imágenes ni toca VRChat.
"""
import argparse, csv, ctypes as c, json, statistics, sys, time
from pathlib import Path

from telemetria import DLL, FrameTiming, SteamVR

AQUI = Path(__file__).resolve().parent
CARPETA = next((r for r in (AQUI.parent / b for b in ("alvr", "ALVR/build/alvr_streamer_windows")) if (r / "Aikest.exe").exists()), None)


def conectar():
    """Solo para leer tiempos: sin panel, que ya lo pone la telemetría."""
    vr, err = object.__new__(SteamVR), c.c_int()
    vr.dll = c.WinDLL(str(DLL))
    vr.dll.VR_GetGenericInterface.restype = c.c_void_p
    vr.dll.VR_InitInternal2(c.byref(err), 3, None)  # segundo plano: nunca arranca SteamVR
    if err.value:
        raise RuntimeError("SteamVR no está abierto")
    vr._tiempos = vr._fn(vr._tabla(b"FnTable:IVRCompositor_027"), 8, c.c_bool, c.c_void_p, c.c_uint32)
    return vr


def analizar(presentes, juego, hz=72):
    """presentes: filas del controlador. juego: {fotograma: (hora en s, veces enseñado, flags)}."""
    if len(presentes) < 100 or len(juego) < 20:
        return {"error": f"pocos datos: {len(presentes)} imágenes y {len(juego)} fotogramas del juego"}
    t = [int(p["t_us"]) / 1e6 for p in presentes]
    desde, hasta = max(t[0], min(v[0] for v in juego.values())), min(t[-1], max(v[0] for v in juego.values()))
    if hasta - desde < 5:
        return {"error": "las dos medidas no coinciden en el tiempo"}
    dentro = [i for i in range(1, len(t)) if desde <= t[i] <= hasta]
    segundos = hasta - desde
    # por el número de fotograma: el historial de SteamVR puede saltarse alguno
    numeros = [n for n, v in juego.items() if desde <= v[0] <= hasta]
    fps = (max(numeros) - min(numeros)) / segundos
    cambia = lambda k: sum(presentes[i][k] != presentes[i - 1][k] for i in dentro) / segundos
    dif = [(float(presentes[i]["distinto"]), presentes[i]["pose"] != presentes[i - 1]["pose"]) for i in dentro]
    med = lambda v: round(statistics.median(v), 3) if v else None
    r = {"segundos": round(segundos), "imagenes_s": round(len(dentro) / segundos, 1), "juego_fps": round(fps, 1),
         "poses_nuevas_s": round(cambia("pose"), 1), "objetivos_nuevos_s": round(cambia("objetivo_ns"), 1),
         "contenido_nuevo_s": round(sum(d > 0 for d, _ in dif) / segundos, 1),
         "diferencia_con_pose_nueva": med([d for d, n in dif if n and d >= 0]),
         "diferencia_con_pose_igual": med([d for d, n in dif if not n and d >= 0]),
         "sin_lectura_pct": round(100 * sum(d < 0 for d, _ in dif) / len(dif), 1),
         "profundidad_pct": round(100 * sum(presentes[i]["profundidad"] == "1" for i in dentro) / len(dentro)),
         "capas": sorted({p["capas"] for p in presentes}), "flags": sorted({p["flags"] for p in presentes}),
         "flags_juego": sorted({hex(v[2]) for v in juego.values()})}
    if abs(r["imagenes_s"] - r["juego_fps"]) < 5 and fps < hz * .85:
        r["conclusion"] = "NO LLEGAN REPETIDAS: SteamVR manda una imagen por cada fotograma del juego"
    elif r["imagenes_s"] - r["juego_fps"] < 5:
        r["conclusion"] = "SIN RESPUESTA: el juego no se quedó por debajo de los hercios. Repite en una sala llena."
    else:
        señales = [n for n in ("poses_nuevas_s", "contenido_nuevo_s") if abs(r[n] - fps) <= max(2, fps * .05)]
        r["conclusion"] = f"SE DISTINGUEN por {' y '.join(señales)}" if señales else "NO SE DISTINGUEN con estas señales"
    return r


def medir(segundos):
    if not CARPETA:
        sys.exit("No encuentro Aikest.")
    try:
        vr = conectar()
    except (RuntimeError, OSError) as x:
        sys.exit(f"{x}. Entra primero en VRChat con el visor.")
    aviso, salida = CARPETA / "medir-imagenes", CARPETA / "medir-imagenes.csv"
    salida.unlink(missing_ok=True)
    juego, desfase = {}, float("inf")
    print(f"Midiendo {segundos} segundos. Juega normal y mueve la cabeza de vez en cuando…")
    try:
        aviso.touch()
        fin = time.monotonic() + segundos
        while time.monotonic() < fin:
            for i in range(1, 61):
                f = FrameTiming(size=c.sizeof(FrameTiming))
                if vr._tiempos(c.byref(f), i):
                    # SteamVR cuenta desde que arranca: el fotograma más reciente da la diferencia con la hora
                    desfase = min(desfase, time.time() - f.time)
                    juego[f.frame] = (f.time, f.presents, f.flags)
            time.sleep(.4)
    finally:
        aviso.unlink(missing_ok=True)
        time.sleep(2)  # el controlador cierra el archivo al ver que ya no está el aviso
        vr.dll.VR_ShutdownInternal()
    if not salida.exists():
        sys.exit("Aikest no ha apuntado nada. ¿Está el visor conectado y se reinició SteamVR con la versión nueva?")
    with open(salida, encoding="utf-8", newline="") as f:
        presentes = [p for p in csv.DictReader(f) if p["distinto"]]
    juego = {n: (t + desfase, *resto) for n, (t, *resto) in juego.items()}
    hz = json.loads((CARPETA / "session.json").read_text(encoding="utf-8"))["openvr_config"]["refresh_rate"]
    with open(CARPETA / "medir-juego.csv", "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([("fotograma", "t_s", "veces", "flags"), *((k, *v) for k, v in sorted(juego.items()))])
    for k, v in analizar(presentes, juego, hz).items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--segundos", type=int, default=90)
    medir(p.parse_args().segundos)
