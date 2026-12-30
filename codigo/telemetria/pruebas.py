# /// script
# requires-python = ">=3.11"
# dependencies = ["aiohttp", "pillow"]
# ///
"""Pruebas del panel y del informe: uv run pruebas.py. No necesitan visor ni SteamVR."""
import csv, itertools, json, tempfile
from collections import deque
from pathlib import Path

import informe
import medir_imagenes
import telemetria as t


def informe_sin_datos_personales():
    secretos = ["Aiko", "Keiko", "203.0.113", "C:\\", "PC-DE", "<script", "1234.client", "secreto", "04:11", "2026"]
    with tempfile.TemporaryDirectory() as x:
        x = Path(x)
        with open(x / "20261220-010203.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, t.CAMPOS + ["nota"])
            w.writeheader()
            for i in range(300):
                w.writerow({"hora": "04:11:42", "fps_juego": 60, "fps_visor": 58, "hz": 72, "red_ms": "secreto" if i % 9 else 4,
                            "limita": "C:\\Users\\Aiko" if i % 2 else "Procesador", "ajustes": "1.3/Hevc secreto",
                            "version": "PC-DE-Prueba", "nota": "<script>"})
        (x / "roto.csv").write_bytes(b"\xff\xfe\x00")
        s = x / "session.json"
        s.write_text(json.dumps({"client_connections": {
            "1234.client": {"display_name": "PC-DE Aiko", "current_ip": "203.0.113.13"}, "b": {"display_name": "Quest 3S"}}}))
        r = informe.crear(x, s)
    texto = json.dumps(r, ensure_ascii=False)
    assert not [z for z in secretos if z in texto], texto
    assert len(r["sesiones"]) == 1 and r["visores"] == ["Quest 3S", "otro"]
    assert informe.pieza("Aiko GeForce RTX 4070 203.0.113.13") == "GeForce RTX 4070"


def todos_los_avisos_salen_en_el_informe():
    """Un aviso nuevo en el panel que falte en LIMITES llegaría al informe como «otro»."""
    normal = dict(hz=72, fps_juego=72, fps_visor=72, visor_medio=72, juego_medio=72, latencia_ms=60, red_ms=4, decodificar_ms=8,
                  codificar_ms=5, cpu_ms=5, gpu_ms=5, vram_pct=50, ram_pct=50, gpu_c=50, bateria=80)
    raros = [{}, *({k: v} for k, v in dict(sin_juego=True, hotspot_c=105, red_ms=40, decodificar_ms=30, bateria=10, bateria_izq=5,
             bateria_der=0, latencia_ms=150, gpu_c=90, ram_pct=95, vram_pct=97, cpu_ms=20, gpu_ms=20, codificar_ms=20).items()),
             dict(fps_juego=40, juego_medio=40), dict(fps_visor=40, visor_medio=40)]
    vistos = {t.que_limita({**normal, **a, **b, **c})[0].split(":")[0] for a, b, c in itertools.product(raros, repeat=3)}
    assert vistos == informe.LIMITES, vistos ^ informe.LIMITES


def baterias():
    assert t.que_limita(dict(hz=72, fps_visor=72, bateria=80, bateria_izq=None, bateria_der=8))[0].startswith("Batería baja")
    for izq, der in ((None, None), (0, 100), (40.0, 9.6)):
        img = t.dibujar(dict(hz=72, fps_visor=70, fps_juego=70, latencia_ms=60, bateria=80, bateria_izq=izq, bateria_der=der), deque([70, 71]))
        assert img.size == (t.W * t.E // 2, t.H * t.E // 2), img.size


def imagenes_repetidas():
    def caso(repite, pose_nueva_siempre, hz=72):
        """72 imágenes por segundo de un juego que hace una de cada `repite`."""
        p, j = [], {}
        for i in range(72 * 20):
            n = i // repite
            j[n] = (1000 + n * repite / 72, repite, 0)
            p.append(dict(t_us=str(int((1000 + i / 72) * 1e6)), objetivo_ns=str(n), textura="a", profundidad="0", capas="1", formato="28", flags="0",
                          pose=str(i if pose_nueva_siempre else n), distinto="3.1" if pose_nueva_siempre or i % repite == 0 else "0.0000"))
        return medir_imagenes.analizar(p, j, hz)["conclusion"]
    assert caso(2, False).startswith("SE DISTINGUEN")
    assert caso(2, True).startswith("NO SE")
    assert caso(1, False).startswith("SIN RESPUESTA")
    assert caso(1, False, hz=144).startswith("NO LLEGAN REPETIDAS")
    assert "error" in medir_imagenes.analizar([], {})


if __name__ == "__main__":
    for prueba in (imagenes_repetidas, informe_sin_datos_personales, todos_los_avisos_salen_en_el_informe, baterias):
        prueba()
        print("bien", prueba.__name__)
