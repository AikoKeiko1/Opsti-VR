# /// script
# requires-python = ">=3.11"
# ///
"""Para quien mantiene Aikest: junta los informes públicos de GitHub y los compara. Los datos son de desconocidos: se validan."""
import argparse, json, re, statistics, sys, urllib.error, urllib.request
from pathlib import Path

from informe import AJUSTES, LIMITES, pieza

API = "https://api.github.com/repos/AikoKeiko1/Opsti-VR/issues?state=all&per_page=100&page={}"


def descargar():
    for pagina in range(1, 11):
        r = urllib.request.Request(API.format(pagina), headers={"Accept": "application/vnd.github+json", "User-Agent": "informes"})
        with urllib.request.urlopen(r, timeout=20) as f:
            lista = json.load(f)
        yield from (((x.get("user") or {}).get("login"), x.get("body") or "") for x in lista if "pull_request" not in x)
        if len(lista) < 100:
            return


def extraer(texto):
    """El JSON del informe que haya en un texto, o None."""
    i = texto.find('"informe_aikest"')
    i = texto.rfind("{", 0, i) if i >= 0 else -1
    if i < 0 or len(texto) > 100_000:
        return None
    try:
        return json.JSONDecoder().raw_decode(texto[i:])[0]
    except (ValueError, RecursionError):
        return None


def num(v, tope):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= tope else None


def filas(informe):
    """Sesiones con datos creíbles; lo demás se descarta."""
    if not isinstance(informe, dict) or informe.get("informe_aikest") != 1 or not isinstance(informe.get("sesiones"), list):
        return
    eq = informe.get("equipo") if isinstance(informe.get("equipo"), dict) else {}
    g = eq.get("graficas") if isinstance(eq.get("graficas"), list) else []
    grafica = " + ".join(pieza(x) for x in g[:2] if isinstance(x, str)) or "desconocida"
    cpu = pieza(eq["procesador"]) if isinstance(eq.get("procesador"), str) else "desconocido"
    for s in informe["sesiones"][:5]:
        if not isinstance(s, dict):
            continue
        hz, juego, visor = num(s.get("hz"), 200), num(s.get("fps_juego"), 200), num(s.get("fps_visor"), 200)
        if not hz or not juego or not visor:
            continue
        lat = s.get("latencia_ms")
        lim = s.get("que_limita_pct") if isinstance(s.get("que_limita_pct"), dict) else {}
        lim = {k: v for k, v in lim.items() if k in LIMITES and num(v, 100) is not None}
        aj = s.get("ajustes")
        yield {"grafica": grafica, "cpu": cpu, "hz": round(hz), "juego": juego, "visor": visor,
               "latencia": num(lat[0], 10000) if isinstance(lat, list) and lat else None,
               "ajustes": aj if isinstance(aj, str) and AJUSTES.fullmatch(aj) else "desconocido",
               "limita": max(lim, key=lim.get) if lim else "–"}


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--carpeta", type=Path, help="lee archivos .json de una carpeta en lugar de GitHub")
    a = p.parse_args()
    try:
        textos = [(f.name, f.read_text(encoding="utf-8", errors="replace")) for f in a.carpeta.glob("*.json")] if a.carpeta else list(descargar())
    except (urllib.error.URLError, TimeoutError) as x:
        sys.exit(f"No se han podido descargar los informes: {x}")
    grupos, vistos, validos = {}, set(), 0
    for quien, texto in textos:  # «quien» solo se usa aquí, para contar personas; no se enseña ni se guarda
        nuevas = 0
        for f in filas(extraer(texto)):
            huella = (quien, *f.values())
            if huella not in vistos:  # el mismo informe enviado dos veces cuenta una
                vistos.add(huella)
                grupos.setdefault((f["grafica"], f["cpu"], f["ajustes"], f["hz"]), []).append({**f, "quien": quien})
                nuevas += 1
        validos += nuevas > 0
    print(f"{validos} informes con datos\n\nAjustes: resolución/ampliación/códec/calidad/centro nítido/Mb/s\n")
    for (g, cpu, aj, hz), fs in sorted(grupos.items()):
        def med(k):
            v = [f[k] for f in fs if f[k] is not None]
            return f"{statistics.median(v):.0f}" if v else "sin dato"
        causas = [f["limita"] for f in fs]
        print(f"{g} | {cpu}\n   {aj} a {hz} Hz, {len({f['quien'] for f in fs})} personas, {len(fs)} sesiones: juego {med('juego')} FPS, "
              f"visor {med('visor')} FPS, retraso {med('latencia')} ms. Limita: {max(set(causas), key=causas.count)}")


if __name__ == "__main__":
    main()
