# /// script
# requires-python = ">=3.11"
# dependencies = ["aiohttp", "pillow"]
# ///
"""Escribe una línea solo cuando pasa algo relevante en ALVR, SteamVR o VRChat."""
import argparse, asyncio, csv, json, re, statistics, subprocess, sys, time
from collections import Counter, deque
import aiohttp
from telemetria import AQUI, que_limita

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
p = argparse.ArgumentParser(); p.add_argument("--puerto", type=int, default=8082)
p.add_argument("--resumen", type=float, default=300); A = p.parse_args()
VISTOS, ultimos = {}, {"t": 0.0}
di = lambda s: print(time.strftime("%H:%M:%S"), s, flush=True)


def del_panel():
    """Última fila del registro del panel (trae FPS del juego, procesador y gráfica), si es reciente."""
    try:
        f = max((AQUI / "registros").glob("*.csv"), key=lambda x: x.stat().st_mtime)
        if time.time() - f.stat().st_mtime > 4: return {}
        with f.open("rb") as a:  # solo la cabecera y el final: el registro crece durante horas
            cabecera = a.readline().decode("utf-8")
            a.seek(max(a.tell(), f.stat().st_size - 2000))
            ultima = a.read().decode("utf-8", "replace").splitlines()[-1]
        fila = next(csv.DictReader([cabecera, ultima]))
        return {"sin_juego": fila["limita"].startswith("Sin juego"),
                **{k: float(v) for k, v in fila.items() if v and k not in ("hora", "limita", "ajustes", "version")}}
    except (OSError, ValueError, IndexError, StopIteration, AttributeError): return {}


def una_vez(clave, texto, cada=120):
    if time.monotonic() - VISTOS.get(clave, -1e9) > cada:
        VISTOS[clave] = time.monotonic(); di(texto)


async def procesos():
    nombres = {"Aikest.exe": "app Aikest", "Aikest Escritorio.exe": "escritorio en VR", "vrserver.exe": "SteamVR", "VRChat.exe": "VRChat",
               "VirtualDesktop.Streamer.exe": "Virtual Desktop Streamer"}
    antes = None
    while True:
        r = await asyncio.to_thread(subprocess.run, ["tasklist", "/fo", "csv", "/nh"], capture_output=True)
        if r.returncode == 0:
            t = r.stdout.decode("mbcs", "replace")
            ahora = {n for n in nombres if f'"{n}"' in t}
            if antes is None:
                di("Vigilando. Abierto ahora: " + (", ".join(nombres[n] for n in ahora) or "nada"))
            else:
                for n in ahora - antes: di(f"Abierto: {nombres[n]}")
                for n in antes - ahora: di(f"Cerrado: {nombres[n]}")
            if {"vrserver.exe", "VirtualDesktop.Streamer.exe"} <= ahora:
                una_vez("vd", "AVISO: SteamVR y Virtual Desktop Streamer abiertos a la vez", 1800)
            antes = ahora
        await asyncio.sleep(3)


async def alvr(http):
    async with http.ws_connect(f"http://127.0.0.1:{A.puerto}/api/events", headers={"X-ALVR": "true"}, max_msg_size=0) as ws:
        di("ALVR responde dentro de SteamVR")
        filas, ultimas, malos, inicio, activo, hz = [], deque(maxlen=40), deque(maxlen=40), time.monotonic(), False, 72
        try:
            while True:
                try:
                    m = await ws.receive(timeout=5)
                except asyncio.TimeoutError:
                    m = None
                if activo and time.monotonic() - ultimos["t"] > 5:
                    activo = False; di("El visor ha dejado de enviar datos")
                if m is None: continue
                if m.type != aiohttp.WSMsgType.TEXT: return
                if '"StatisticsSummary"' not in m.data and '"Log"' not in m.data: continue
                e = json.loads(m.data)["event_type"]
                if e.get("id") == "Log":
                    l = e["data"]; txt = l["content"].replace("\n", " ")[:260]
                    if l["severity"] in ("Error", "Warning") or txt.startswith("Visor:"):
                        una_vez(re.sub(r"\d+", "#", txt)[:80], f"ALVR {l['severity']}: {txt}")
                elif e.get("id") == "StatisticsSummary":
                    s = e["data"]; ultimos["t"] = time.monotonic()
                    if not activo:
                        activo = True; di(f"Visor transmitiendo: {s['client_fps']} FPS, {s['total_latency_ms']:.0f} ms, batería {s['battery_hmd']}%")
                    panel = del_panel() if A.puerto == 8082 else {}
                    if panel.get("sin_juego"): malos.clear(); ultimas.clear(); continue  # menú, carga o pausa
                    s["juego"] = panel.get("fps_juego", s["client_fps"]); s["visor"] = panel.get("fps_visor", s["client_fps"]); filas.append(s); ultimas.append(s)
                    d = {"fps_visor": s["client_fps"], "hz": hz, "red_ms": s["network_latency_ms"],
                         "decodificar_ms": s["decode_latency_ms"], "perdidos_s": s["packets_lost_per_sec"], "codificar_ms": s["encode_latency_ms"],
                         **{k: panel[k] for k in ("hz", "cpu_ms", "gpu_ms", "fps_juego", "visor_medio", "juego_medio") if k in panel}}
                    hz = d["hz"]
                    motivo = que_limita(d)[0]; malos.append(None if motivo == "Todo bien" or motivo.startswith("Batería baja") else motivo)
                    if len(malos) == 40 and sum(map(bool, malos)) >= 32:  # una lectura buena suelta no borra el problema
                        u = ultimas
                        una_vez("malo", f"PROBLEMA durante 20 s: {Counter(filter(None, malos)).most_common(1)[0][0]} | {statistics.mean(x['juego'] for x in u):.0f} FPS del juego, "
                                f"red {statistics.mean(x['network_latency_ms'] for x in u):.0f} ms, cortes {statistics.mean(x['packets_lost_per_sec'] for x in u):.0f}/s", 180)
                    if 0 < s["battery_hmd"] <= 15 and not s["hmd_plugged"]: una_vez("bat", f"Batería del visor al {s['battery_hmd']}%", 900)
                    if time.monotonic() - inicio > A.resumen:
                        inicio = time.monotonic(); resumen(filas); filas = []
        finally:
            resumen(filas); di("ALVR ha dejado de responder")


def resumen(f):
    if len(f) >= 10:
        fps = sorted(round(x["juego"]) for x in f); med = lambda k: statistics.median(x[k] for x in f)
        di(f"Resumen {len(f) / 2:.0f} s: {statistics.mean(fps):.0f} FPS (peor 5 %: {fps[len(fps)//20]}), visor {statistics.mean(x['visor'] for x in f):.0f}, {med('total_latency_ms'):.0f} ms, "
           f"red {med('network_latency_ms'):.0f} ms, {med('video_mbits_per_sec'):.0f} Mb/s, batería {f[-1]['battery_hmd']}%")


async def main():
    tarea = asyncio.create_task(procesos())
    async with aiohttp.ClientSession() as http:
        while True:
            if tarea.done(): tarea.result()
            try: await alvr(http)
            except (aiohttp.ClientError, OSError): pass
            await asyncio.sleep(2)

asyncio.run(main())
