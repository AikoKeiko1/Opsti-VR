# /// script
# requires-python = ">=3.11"
# dependencies = ["aiohttp", "pillow"]
# ///
"""Panel de telemetría para ALVR: se ve dentro de VR y guarda un registro por sesión, salvo si se quita el panel.

Solo lee los datos que publican ALVR y SteamVR. No toca VRChat.
"""
import _thread, argparse, asyncio, csv, ctypes as c, json, re, statistics, sys, tempfile, threading, time, traceback
from collections import deque
from contextlib import suppress
from pathlib import Path

import aiohttp
from PIL import Image, ImageDraw, ImageFont

from equipo import Equipo
from textura import Textura

AQUI = Path(__file__).resolve().parent
DLL = next((d for d in (AQUI.parent / b / "bin/win64/openvr_api.dll" for b in ("alvr", "ALVR/build/alvr_streamer_windows")) if d.exists()),
           Path("openvr_api.dll"))  # carpeta publicada o carpeta de desarrollo
OCULTO = AQUI / "panel-oculto"  # si existe, el panel no se ve; lo crea y lo borra el botón del escritorio en VR
W, H = 640, 756  # medidas del diseño; se dibuja a E veces ese tamaño y se entrega a la mitad, para suavizar bordes
E = 3
VERDE, AMARILLO, ROJO = (76, 217, 150), (255, 190, 70), (255, 105, 110)
BLANCO, GRIS, AZUL = (242, 245, 250), (188, 196, 212), (104, 170, 255)
FONDO, TARJETA, RIEL = (13, 16, 24), (26, 31, 43), (52, 60, 78)
CAMPOS = ["hora", "fps_juego", "fps_visor", "fps_pc", "hz", "latencia_ms", "codificar_ms", "red_ms", "decodificar_ms",
          "mbps", "perdidos_s", "cpu_ms", "gpu_ms", "bateria", "limita",
          "visor_medio", "juego_medio",  # medias de unos 10 s
          "intervalo_ms", "muestras", "repetidas", "envio_ms", "espera_ms", "mando", "bateria_izq", "bateria_der",  # datos en bruto para contrastar
          "cpu_pct", "nucleo_pct", "ram_pct", "gpu_pct", "vram_pct", "ventilador_pct", "gpu_c", "hotspot_c", "vram_c", "ajustes", "version"]


# ---------- SteamVR (openvr_api.dll, interfaces de la versión que incluye ALVR) ----------
class Pose(c.Structure):
    _fields_ = [("m", c.c_float * 12), ("vel", c.c_float * 3), ("ang", c.c_float * 3),
                ("res", c.c_int), ("valid", c.c_bool), ("conn", c.c_bool)]


class FrameTiming(c.Structure):
    _fields_ = ([(n, c.c_uint32) for n in ("size", "frame", "presents", "mispresented", "dropped", "flags")]
                + [("time", c.c_double)]
                + [(n, c.c_float) for n in (
                    "pre_gpu", "post_gpu", "total_gpu", "comp_gpu", "comp_cpu", "comp_idle", "client_interval",
                    "present_call", "wait_present", "submit", "wait_poses", "poses_ready", "frame_ready",
                    "comp_start", "comp_end", "comp_render")]
                + [("pose", Pose), ("vsync_ready", c.c_uint32), ("vsync_first", c.c_uint32)])


class Evento(c.Structure):
    _fields_ = [("tipo", c.c_uint32), ("dispositivo", c.c_uint32), ("edad", c.c_float), ("datos", c.c_byte * 256)]


class SteamVR:
    SALIR = 700
    fallos_textura = 0  # tras tres, se usa el método lento por archivo

    def __init__(self, sitio, ancho):
        self.sitio, self.ancho, self.handle, self.puesto_en = sitio, ancho, c.c_uint64(), None
        self.turno, self.textura = 0, None
        self.dll = c.WinDLL(str(DLL))
        self.dll.VR_InitInternal2.restype = c.c_ssize_t
        self.dll.VR_GetGenericInterface.restype = c.c_void_p
        err = c.c_int()
        # 3 = segundo plano: nunca arranca SteamVR por su cuenta. 2 = panel.
        for tipo in (3, 2):
            self.dll.VR_InitInternal2(c.byref(err), tipo, None)
            if err.value:
                raise RuntimeError(f"SteamVR no está listo (código {err.value})")
            if tipo == 3:
                self.dll.VR_ShutdownInternal()
        try:
            self.sistema = self._tabla(b"FnTable:IVRSystem_022")
            self.compositor = self._tabla(b"FnTable:IVRCompositor_027")
            self.panel = self._tabla(b"FnTable:IVROverlay_025")
            u32, u64, f, p = c.c_uint32, c.c_uint64, c.c_float, c.c_void_p
            self._tarjeta = self._fn(self.sistema, 7, None, p)
            self._mando = self._fn(self.sistema, 17, u32, c.c_int)
            self._prop_si = self._fn(self.sistema, 21, c.c_bool, u32, c.c_int, p)
            self._prop = self._fn(self.sistema, 22, f, u32, c.c_int, p)
            self._evento = self._fn(self.sistema, 29, c.c_bool, p, u32)
            self._adios = self._fn(self.sistema, 43, None)
            self._tiempos = self._fn(self.compositor, 8, c.c_bool, p, u32)
            self._ancho = self._fn(self.panel, 21, c.c_int, u64, f)
            self._pegar = self._fn(self.panel, 32, c.c_int, u64, u32, p)
            self._mostrar = self._fn(self.panel, 41, c.c_int, u64)
            self._esconder = self._fn(self.panel, 42, c.c_int, u64)
            self._textura = self._fn(self.panel, 57, c.c_int, u64, p)
            self._imagen = self._fn(self.panel, 60, c.c_int, u64, c.c_char_p)
            crear = self._fn(self.panel, 1, c.c_int, c.c_char_p, c.c_char_p, p)
            self._ok(crear(b"mivrchatlink.telemetria", b"Aikest: telemetria", c.byref(self.handle)))
            self._ok(self._ancho(self.handle, ancho))
        except Exception:
            self.cerrar()
            raise

    def _tabla(self, nombre):
        err = c.c_int()
        t = self.dll.VR_GetGenericInterface(nombre, c.byref(err))
        if err.value or not t:
            raise RuntimeError(f"SteamVR no ofrece {nombre.decode()} (código {err.value})")
        return c.cast(t, c.POINTER(c.c_void_p))

    @staticmethod
    def _fn(tabla, i, ret, *args):
        return c.WINFUNCTYPE(ret, *args)(tabla[i])

    @staticmethod
    def _ok(codigo):
        if codigo:
            raise RuntimeError(f"Error {codigo} del panel de SteamVR")

    def hz(self):
        return self._prop(0, 2002, None)  # Prop_DisplayFrequency_Float

    def baterias(self):
        """Carga de los mandos en %, o None. La app del Quest solo la manda si se le dio permiso por USB."""
        d = {}
        for clave, papel in (("bateria_izq", 1), ("bateria_der", 2)):
            i = self._mando(papel)
            hay = i != 0xFFFFFFFF and self._prop_si(i, 1026, None)  # Prop_DeviceProvidesBatteryStatus_Bool
            d[clave] = self._prop(i, 1012, None) * 100 if hay else None  # Prop_DeviceBatteryPercentage_Float
        return d

    def tiempos(self):
        """Tiempos de los últimos fotogramas del juego, o None si no hay ninguno dibujando."""
        cpu, gpu, intervalo, repetidas, envio, espera, vistos = [], [], [], [], [], [], set()
        for i in range(1, 31):
            t = FrameTiming(size=c.sizeof(FrameTiming))
            if self._tiempos(c.byref(t), i) and t.frame not in vistos:
                vistos.add(t.frame)
                cpu.append(max(0.0, t.frame_ready - t.poses_ready))
                gpu.append(t.pre_gpu + t.post_gpu)
                repetidas.append(t.dropped)
                envio.append(t.submit)
                espera.append(t.wait_present)
                if t.client_interval > 0:
                    intervalo.append(t.client_interval)
        # Todo a cero significa que no hay ningún juego dibujando: mejor sin dato que un 0 engañoso
        if not any(cpu) and not any(gpu):
            return None
        med = statistics.median
        return {"cpu_ms": med(cpu), "gpu_ms": med(gpu), "muestras": len(cpu), "repetidas": statistics.mean(repetidas),
                "envio_ms": med(envio), "espera_ms": med(espera),
                "intervalo_ms": statistics.mean(intervalo) if intervalo else None}

    def visible(self):
        """Obedece al botón de quitar y poner. Al volver, se coloca de nuevo."""
        if not OCULTO.exists():
            return True
        if self.puesto_en is not None:
            self._ok(self._esconder(self.handle))
            self.puesto_en = None
        return False

    def colocar(self):
        if self.sitio == "cabeza":
            disp, m = 0, (1, 0, 0, -.32, 0, 1, 0, -.24, 0, 0, 1, -1)
        else:
            disp = self._mando(1 if self.sitio == "izquierda" else 2)
            # Tumbado sobre la muñeca, mirando hacia arriba, como un reloj
            m = (1, 0, 0, 0, 0, 0, 1, .06, 0, -1, 0, .05 + self.ancho * H / W / 2)
        if disp == 0xFFFFFFFF or disp == self.puesto_en:
            return
        self._ok(self._pegar(self.handle, disp, c.byref((c.c_float * 12)(*m))))
        self._ok(self._mostrar(self.handle))
        self.puesto_en = disp

    def pintar(self, img):
        if SteamVR.fallos_textura < 3:
            try:
                if not self.textura:
                    n = c.c_int32(-1)
                    self._tarjeta(c.byref(n))
                    self.textura = Textura(*img.size, n.value)
                self._ok(self._textura(self.handle, c.byref(self.textura.escribir(img.tobytes()))))
                SteamVR.fallos_textura = 0
                return True
            except (OSError, RuntimeError) as x:
                SteamVR.fallos_textura += 1
                raise RuntimeError(f"No se pudo pasar la imagen por la gráfica: {x}")
        # Reserva. SetOverlayRaw deja de funcionar tras unas 200 imágenes; se alternan dos archivos
        # para no escribir sobre el que SteamVR pueda estar leyendo.
        self.turno = 1 - self.turno
        ruta = Path(tempfile.gettempdir()) / f"mivrchatlink-panel{self.turno}.png"
        try:
            img.save(ruta, compress_level=1)
        except OSError:  # SteamVR aún la está leyendo o no hay sitio en el disco: se pinta la siguiente
            return False
        self._ok(self._imagen(self.handle, str(ruta).encode("utf-8")))
        return True

    def salir_pedido(self):
        e = Evento()
        while self._evento(c.byref(e), c.sizeof(e)):
            if e.tipo == self.SALIR:
                self._adios()
                return True
        return False

    def cerrar(self):
        self.dll.VR_ShutdownInternal()
        if self.textura:  # después: SteamVR ya no la usa
            self.textura.cerrar()
            self.textura = None


# ---------- Interpretación ----------
def ajustes():
    """Resumen de los ajustes de vídeo, para comparar sesiones: resolución/ampliación/códec/calidad/centro nítido/Mb/s."""
    try:
        v = json.loads((DLL.parents[2] / "session.json").read_text(encoding="utf-8"))["session_settings"]["video"]
        res, amp, bordes = v["transcoding_view_resolution"], v["upscaling"], v["foveated_encoding"]
        modo = v["bitrate"]["mode"]
        tope = modo["Adaptive"]["max_throughput_mbps"]
        mbps = modo["ConstantMbps"] if modo["variant"] == "ConstantMbps" else tope["content"] if tope["enabled"] else "no"
        return "/".join(str(x) for x in (
            res["Scale"] if res["variant"] == "Scale" else "a medida", amp["content"]["upscale_factor"] if amp["enabled"] else "no",
            v["preferred_codec"]["variant"], v["encoder_config"]["quality_preset"]["variant"],
            bordes["content"]["center_size_x"] if bordes["enabled"] else "no", mbps))
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None


def version():
    """Versión de Aikest de la carpeta publicada."""
    try:
        v = re.search(r"\d+(\.\d+){1,3}", (AQUI.parent / "VERSION.txt").read_text(encoding="utf-8"))
        return v[0] if v else None
    except OSError:
        return "desarrollo"


VERSION = version()


def reloj(texto):
    """«14:05:09.250» en segundos, o None."""
    try:
        h, m, s = texto.split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)
    except (AttributeError, ValueError):
        return None


def fps_real(d):
    """FPS del juego si SteamVR los da; si no, los del vídeo (que pueden incluir imágenes repetidas)."""
    if d.get("sin_juego"):
        return None
    return d["fps_juego"] if d.get("fps_juego") is not None else d.get("fps_visor")


def medias(ultimos):
    """FPS medios del visor y del juego. Cada lectura cubre el mismo tiempo, así que basta la media normal."""
    if len(ultimos) < 20:
        return {}
    return {k: sum(x[i] for x in ultimos) / len(ultimos) for i, k in enumerate(("visor_medio", "juego_medio"))}


def visor_pierde(d):
    return bool(d.get("visor_medio") and d.get("juego_medio") and d["visor_medio"] < d["juego_medio"] * .87)


def que_limita(d):
    """Devuelve (texto, color) con el cuello de botella más probable."""
    if not d:
        return "Sin datos del visor", GRIS
    if d.get("sin_juego"):
        return "Sin juego: menú, carga o pausa", GRIS
    hz, fps = d.get("hz") or 90, fps_real(d) or 0
    margen = 1000 / hz
    if (d.get("hotspot_c") or 0) > 100 or (d.get("vram_c") or 0) > 100:
        return "Gráfica muy caliente: ventila el PC", ROJO
    if (d.get("perdidos_s") or 0) >= 6 or (d.get("red_ms") or 0) > 25:
        return "Red: acércate al router o baja los datos", ROJO
    if (d.get("decodificar_ms") or 0) > 25:
        return "Visor: baja la resolución o los datos", ROJO
    gpu, cpu = d.get("gpu_ms"), d.get("cpu_ms")
    pierde = visor_pierde(d)
    if pierde and (d.get("codificar_ms") or 0) > margen:
        return "Vídeo: la gráfica no da más, baja la resolución", AMARILLO
    if fps < hz * .92:
        if (d.get("vram_pct") or 0) > 95:
            return "VRAM llena: oculta avatares", ROJO
        # Manda el que más tarda: culpar siempre a la gráfica escondía al procesador
        if max(cpu or 0, gpu or 0) > margen * .9:
            # Tiempos parecidos: la medida del procesador puede incluir esperas a la gráfica
            if min(cpu or 0, gpu or 0) > max(cpu or 0, gpu or 0) * .8:
                return "Procesador y gráfica al límite", AMARILLO
            if (cpu or 0) >= (gpu or 0):
                return "Procesador: oculta avatares", AMARILLO
            return "Gráfica: baja la resolución", AMARILLO
        if not pierde:
            return "FPS por debajo de lo previsto", AMARILLO
    if pierde:
        return "El visor pierde imágenes: baja la resolución", AMARILLO
    if 0 < (d.get("bateria") or 0) <= 15:
        return "Batería baja: carga el visor", ROJO
    if any(d.get(k) is not None and d[k] <= 10 for k in ("bateria_izq", "bateria_der")):
        return "Batería baja: cambia la pila del mando", ROJO
    # Con buenos FPS también hay que avisar: nunca «Todo bien» con un dato en rojo
    for clave, tope, texto in (("latencia_ms", 110, "Latencia alta: baja los datos"), ("gpu_c", 85, "Gráfica caliente: ventila el PC"),
                               ("ram_pct", 92, "RAM casi llena: cierra programas"), ("vram_pct", 95, "VRAM casi llena: oculta avatares")):
        if (d.get(clave) or 0) > tope:
            return texto, ROJO
    return "Todo bien", VERDE


def color(v, bien, regular, al_reves=False):
    if v is None:
        return GRIS
    if al_reves:
        return VERDE if v >= bien else AMARILLO if v >= regular else ROJO
    return VERDE if v <= bien else AMARILLO if v <= regular else ROJO


def letra(t, negrita=False):
    try:
        return ImageFont.truetype("segoeuib.ttf" if negrita else "seguisb.ttf", t * E)
    except OSError:
        return ImageFont.load_default(t * E)


F = {"g": letra(62, True), "m": letra(32, True), "b": letra(25, True), "p": letra(24)}


class Lienzo:
    """Dibuja en las medidas del diseño, sea cual sea la escala."""

    def __init__(self):
        self.img = Image.new("RGB", (W * E, H * E), FONDO)
        self.g = ImageDraw.Draw(self.img)

    def caja(self, x0, y0, x1, y1, radio, col):
        self.g.rounded_rectangle([v * E for v in (x0, y0, x1, y1)], radio * E, col)

    def linea(self, puntos, col, ancho):
        self.g.line([(x * E, y * E) for x, y in puntos], col, round(ancho * E), joint="curve")

    def texto(self, x, y, t, col, f, ancla="ls"):
        self.g.text((x * E, y * E), t, col, F[f], anchor=ancla)

    def arco(self, cx, cy, radio, desde, hasta, col, ancho):
        self.g.arc([v * E for v in (cx - radio, cy - radio, cx + radio, cy + radio)], desde, hasta, col, ancho * E)

    def alerta(self, x, y, col):
        """Triángulo junto a los valores que vigilar: no todo el mundo distingue bien el rojo del verde."""
        self.g.polygon([(x * E, y * E), ((x + 18) * E, y * E), ((x + 9) * E, (y - 17) * E)], col)

    def barra(self, x, y, ancho, pct, col):
        self.caja(x, y, x + ancho, y + 8, 4, RIEL)
        if pct:
            self.caja(x, y, x + max(8, ancho * min(pct, 100) / 100), y + 8, 4, col)


def aviso(v, regular, malo):
    """Blanco mientras va bien: así solo llama la atención lo que hay que mirar."""
    return GRIS if v is None else BLANCO if v <= regular else AMARILLO if v <= malo else ROJO


def silueta():
    """Forma del panel, con las esquinas redondas y algo de transparencia. No cambia: se hace una vez."""
    m = Image.new("L", (W * E, H * E), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, (W - 1) * E, (H - 1) * E), 30 * E, 246)
    return m.reduce(2)


SILUETA = silueta()


def dibujar(d, historial):
    z = Lienzo()
    hz, fps = d.get("hz") or 90, fps_real(d)
    n = lambda k, f: "–" if d.get(k) is None else f.format(d[k])

    # FPS: el anillo se llena al acercarse a los hercios del visor
    col = color(fps, hz * .92, hz * .45, True)  # la mitad de los hercios es lo normal en salas llenas
    z.arco(98, 104, 74, 135, 405, RIEL, 12)
    if fps:
        z.arco(98, 104, 74, 135, 135 + 270 * min(fps / hz, 1), col, 12)
    z.texto(98, 122, "–" if fps is None else f"{fps:.0f}", BLANCO if fps else GRIS, "g", "ms")
    z.texto(98, 170, "FPS", GRIS, "p", "ms")

    z.texto(W - 30, 46, time.strftime("%H:%M"), BLANCO, "b", "rs")

    # Último minuto de FPS, con la referencia de los hercios y de la mitad
    x0, y0, x1, y1 = 198, 66, W - 70, 168
    alto = lambda v: y1 - min(v / hz, 1.05) * (y1 - y0)
    if len(historial) > 1:
        pts = [(x1 - (len(historial) - 1 - i) * (x1 - x0) / 119, alto(v)) for i, v in enumerate(historial)]
        z.g.polygon([(x * E, y * E) for x, y in [(pts[0][0], y1), *pts, (x1, y1)]], (28, 48, 80))
    for v in (hz, hz / 2):
        z.linea([(x0, alto(v)), (x1, alto(v))], RIEL, 1.5)
        z.texto(x1 + 10, alto(v) + 7, f"{v:.0f}", GRIS, "p")
    if len(historial) > 1:
        z.linea(pts, AZUL, 3)

    # Qué pasa ahora mismo, en palabras
    texto, col = que_limita(d)
    z.caja(20, 192, W - 20, 242, 16, tuple(round(a * .8 + b * .2) for a, b in zip(TARJETA, col)))
    if col in (AMARILLO, ROJO):
        z.alerta(36, 226, col)
    else:
        z.caja(38, 210, 52, 224, 7, col)
    z.texto(66, 226, texto, BLANCO if col in (GRIS, ROJO) else col, "b")

    # Procesador y gráfica: lo que tarda cada imagen y su uso
    def valor(x, y, t, cv, f):
        z.texto(x, y, t, cv, f, "rs")
        if cv in (AMARILLO, ROJO):
            z.alerta(x - F[f].getlength(t) / E - 24, y - 1, cv)

    ms = lambda v: aviso(v, 1000 / hz, 2200 / hz)
    for x, titulo, clave, filas in (
            (20, "Procesador", "cpu_ms", (("Uso total", "cpu_pct", 85, 100), ("Núcleo máx.", "nucleo_pct", 90, 100), ("RAM", "ram_pct", 80, 92))),
            (326, "Gráfica", "gpu_ms", (("Uso", "gpu_pct", 100, 100), ("VRAM", "vram_pct", 85, 95), ("Ventilador", "ventilador_pct", 100, 100)))):
        z.caja(x, 254, x + 294, 444, 18, TARJETA)
        z.texto(x + 16, 288, titulo, GRIS, "p")
        c_ms = ms(d.get(clave))
        valor(x + 278, 290, n(clave, "{:.1f} ms" if c_ms not in (AMARILLO, ROJO) else "{:.0f} ms"), c_ms, "m")
        for i, (nombre, k, regular, malo) in enumerate(filas):
            y, cv = 324 + i * 46, aviso(d.get(k), regular, malo)
            z.texto(x + 16, y, nombre, GRIS, "p")
            valor(x + 278, y, n(k, "{:.0f} %"), cv, "b")
            z.barra(x + 16, y + 10, 262, d.get(k), AZUL if cv == BLANCO else cv)

    # Temperaturas de la gráfica y conexión
    for y, datos in (
            (456, (("Temp. GPU", "gpu_c", "{:.0f} °C", 75, 85), ("Temp. máx.", "hotspot_c", "{:.0f} °C", 90, 100),
                   ("Temp. VRAM", "vram_c", "{:.0f} °C", 90, 100))),
            (552, (("Latencia", "latencia_ms", "{:.0f} ms", 80, 110), ("Red", "red_ms", "{:.0f} ms", 12, 25),
                   ("Mb/s", "mbps", "{:.0f}", 1e9, 1e9), ("Cortes", "perdidos_s", "{:.0f} /s", 0, 5)))):
        z.caja(20, y, W - 20, y + 84, 18, TARJETA)
        paso = (W - 40) / len(datos)
        for i, (nombre, k, formato, regular, malo) in enumerate(datos):
            cx, cv = 20 + paso * (i + .5), aviso(d.get(k), regular, malo)
            z.texto(cx, y + 31, nombre, GRIS, "p", "ms")
            z.texto(cx, y + 69, n(k, formato) if (d.get(k) or 0) < 1000 else "+999", cv, "m", "ms")
            if cv in (AMARILLO, ROJO):
                z.alerta(cx - F["p"].getlength(nombre) / E / 2 - 24, y + 30, cv)
    # Baterías, con los mandos en el lado de cada mano
    z.caja(20, 648, W - 20, 732, 18, TARJETA)
    paso = (W - 40) / 3
    for i, (nombre, k) in enumerate((("Mando izq.", "bateria_izq"), ("Visor", "bateria"), ("Mando der.", "bateria_der"))):
        cx, v = 20 + paso * (i + .5), d.get(k)
        cb = GRIS if v is None else color(v, 30, 15, True)
        z.texto(cx, 679, nombre, GRIS, "p", "ms")
        if cb in (AMARILLO, ROJO):
            z.alerta(cx - F["p"].getlength(nombre) / E / 2 - 24, 678, cb)
        z.texto(cx + 22, 717, "–" if v is None else f"{v:.0f} %", cb if cb != VERDE else BLANCO, "m", "ms")
        x = cx + 22 - F["m"].getlength("100 %") / E / 2 - 46  # dibujo de la pila
        z.caja(x, 696, x + 36, 716, 5, cb)
        z.caja(x + 3, 699, x + 33, 713, 3, TARJETA)
        z.caja(x + 37, 702, x + 41, 710, 1, cb)
        if v:
            z.caja(x + 5, 701, x + 5 + max(2, 26 * min(v, 100) / 100), 711, 2, cb)
    img = z.img.reduce(2)
    img.putalpha(SILUETA)  # al final: reducir con transparencia cuesta el doble
    return img


# ---------- Bucle principal ----------
class Sesion:
    def __init__(self, carpeta):
        carpeta.mkdir(parents=True, exist_ok=True)
        self.ruta = carpeta / time.strftime("%Y%m%d-%H%M%S.csv")
        self.archivo = open(self.ruta, "w", newline="", encoding="utf-8")
        self.csv = csv.DictWriter(self.archivo, CAMPOS, extrasaction="ignore")
        self.csv.writeheader()
        self.hay, self.fps, self.lat, self.inicio = False, [], [], time.monotonic()

    def anotar(self, d):
        fila = {**d, "hora": time.strftime("%H:%M:%S"), "limita": que_limita(d)[0].split(":")[0]}
        self.csv.writerow({k: round(v, 2) if isinstance(v, float) else v for k, v in fila.items()})
        self.archivo.flush()
        self.hay = True
        if fps_real(fila) is not None:
            self.fps.append(round(fps_real(fila)))
            self.lat.append(fila["latencia_ms"])

    def cerrar(self):
        try:
            self.archivo.close()
        finally:  # con el disco lleno también falla el cierre: que no quede un archivo vacío por reintento
            if not self.hay:
                self.ruta.unlink()
        if not self.hay:
            return
        if not self.fps:
            print(f"\nSin juego en esta sesión. Registro: {self.ruta}")
            return
        fps, lat = sorted(self.fps), statistics.median(self.lat)
        print(f"\nResumen: {time.monotonic() - self.inicio:.0f} s | FPS medio {statistics.mean(fps):.0f}, peor 5 % {fps[len(fps) // 20]}"
              f" | latencia {lat:.0f} ms\nRegistro: {self.ruta}")


class Registro:
    """El registro es opcional: si no se puede guardar, el panel sigue y se reintenta cada minuto."""

    def __init__(self, carpeta):
        self.carpeta, self.sesion, self.reintento = carpeta, None, 0.0

    def anotar(self, d):
        if time.monotonic() < self.reintento:
            return
        try:
            self.sesion = self.sesion or Sesion(self.carpeta)
            self.sesion.anotar(d)
        except OSError as x:  # carpeta protegida o disco lleno
            print(f"\nNo puedo guardar el registro: {x}. El panel sigue; lo reintento en un minuto.")
            self.reintento = time.monotonic() + 60
            self.cerrar()

    def cerrar(self):
        sesion, self.sesion = self.sesion, None
        try:
            if sesion:
                sesion.cerrar()
        except OSError as x:
            print(f"\nEl registro puede haber quedado incompleto: {x}")


async def escuchar(http, a, equipo):
    """Una conexión con ALVR, desde que aparece hasta que se cierra."""
    async with http.ws_connect(f"http://127.0.0.1:{a.puerto}/api/events", headers={"X-ALVR": "true"},
                               max_msg_size=0) as ws:
        print("Conectado a ALVR. Esperando datos del visor…")
        d, historial, vr, aviso, ultimo, puestos, leidos = {}, deque(maxlen=120), None, "", 0.0, None, 0.0
        cuadros, perdidos, sello = 0, None, None  # imágenes enseñadas por el visor y paquetes perdidos hasta la lectura anterior
        registro, ultimos = Registro(a.registros), deque(maxlen=20)
        toca = False
        SteamVR.fallos_textura = 0  # SteamVR ha vuelto a empezar

        def pintar(img):
            """Actualiza el panel. Si SteamVR falla, lo suelta y se vuelve a crear en la siguiente lectura."""
            nonlocal vr
            try:
                if not vr.visible():
                    return True
                bien = vr.pintar(img())  # primero la imagen: al volver a ponerlo no asoma la antigua
                vr.colocar()
                return bien
            except RuntimeError as x:
                print(f"\n{x}")
                vr.cerrar()
                vr = None
                return True

        try:
            while True:
                img = None
                try:
                    m = await ws.receive(timeout=1)
                except asyncio.TimeoutError:
                    m = None
                if m and m.type != aiohttp.WSMsgType.TEXT:
                    return
                if vr and vr.salir_pedido():
                    return
                if m and '"GraphStatistics"' in m.data:
                    cuadros += 1  # llega uno por cada imagen que enseña el visor
                    continue
                if m is None or '"StatisticsSummary"' not in m.data:
                    # El visor se ha desconectado: que el panel no enseñe datos viejos como actuales
                    if d and time.monotonic() - ultimo > 4:
                        historial.clear()
                        ultimos.clear()
                        if not vr or pintar(lambda: dibujar({}, historial)):
                            d = {}  # si no se pudo pintar, se reintenta
                    continue
                mensaje = json.loads(m.data)
                e = mensaje["event_type"]
                if e.get("id") != "StatisticsSummary":
                    continue
                s, ahora = e["data"], time.monotonic()
                pasado, ultimo = ahora - ultimo, ahora
                sello, antes = reloj(mensaje.get("timestamp")), sello
                if pasado > 4:  # el visor acaba de conectarse: son los que va a usar
                    leidos, cuadros, perdidos = 0.0, 0, None
                elif sello is not None and antes is not None:  # la hora de SteamVR: aquí pueden llegar varias de golpe
                    pasado = (sello - antes) % 86400
                pasado = max(pasado, .25)
                if ahora - leidos > 30:  # los Mb/s se pueden cambiar jugando
                    puestos, leidos = ajustes(), ahora
                total = s["packets_lost_total"]
                nuevos = s["packets_lost_per_sec"] if perdidos is None else max(0, total - perdidos) / pasado
                visor, cuadros, perdidos = cuadros / pasado or s["client_fps"], 0, total
                d = {"fps_visor": visor, "fps_pc": s["server_fps"], "latencia_ms": s["total_latency_ms"],
                     "codificar_ms": s["encode_latency_ms"], "red_ms": s["network_latency_ms"],
                     "decodificar_ms": s["decode_latency_ms"], "mbps": s["video_mbits_per_sec"],
                     "perdidos_s": nuevos, "bateria": s["battery_hmd"], "hz": a.hz, "ajustes": puestos, "version": VERSION,
                     **await asyncio.to_thread(equipo.leer)}
                if not a.sin_vr and vr is None:
                    try:
                        vr = SteamVR(a.sitio, a.ancho)
                        print("Panel visible en VR.")
                    except (RuntimeError, OSError) as x:
                        if str(x) != aviso:
                            aviso = str(x)
                            print(f"Sin panel por ahora: {aviso}")
                if vr:
                    d["hz"] = vr.hz() or a.hz
                    d.update(vr.tiempos() or {})
                    d.update(vr.baterias())
                    # Gráfica a cero: VRChat no está dibujando (menú, carga o pausa) y esos FPS no son suyos
                    d["sin_juego"] = (d.get("gpu_ms") or 0) < .05
                    if d["sin_juego"]:
                        d["cpu_ms"] = d["gpu_ms"] = None
                    elif d["intervalo_ms"]:
                        d["fps_juego"] = min(d["hz"], 1000 / d["intervalo_ms"])
                if d.get("fps_juego") and d["fps_visor"] > 0:
                    ultimos.append((d["fps_visor"], d["fps_juego"]))
                else:
                    ultimos.clear()
                d.update(medias(ultimos))
                if fps_real(d) is not None:
                    historial.append(fps_real(d))
                else:
                    historial.clear()  # sin juego: que no quede una gráfica antigua
                toca = not toca  # dibujar es lo que más gasta: una de cada dos lecturas, una vez por segundo
                if a.foto or toca and vr and not OCULTO.exists():
                    img = await asyncio.to_thread(dibujar, d, historial)
                    if a.foto:
                        img.save(a.foto)
                if vr and toca:
                    pintar(lambda: img or dibujar(d, historial))
                if vr:
                    d["mando"] = vr.puesto_en  # si cambia mucho, el panel salta de sitio
                if not OCULTO.exists():  # sin panel tampoco se guardan datos
                    registro.anotar(d)
                if sys.stdout.isatty():
                    print(f"\r{fps_real(d) or 0:>3.0f} FPS | {d['latencia_ms']:.0f} ms | {d['mbps']:.0f} Mb/s | "
                          f"CPU {d.get('cpu_pct') or 0:.0f} % | GPU {d.get('gpu_pct') or 0:.0f} % {d.get('gpu_c') or 0} °C | "
                          f"{que_limita(d)[0]:<45}", end="", flush=True)
        finally:
            if vr:
                vr.cerrar()
            registro.cerrar()
            # ALVR nunca contesta al cierre y, con el visor transmitiendo, se esperaría para siempre
            with suppress(asyncio.TimeoutError):
                await asyncio.wait_for(ws.close(), 1)


async def principal(a):
    print("Telemetría de Aikest. Déjala abierta y juega; Ctrl+C para salir.\nEsperando a SteamVR con ALVR…")
    aviso, equipo = "", await asyncio.to_thread(Equipo)
    async with aiohttp.ClientSession() as http:
        while True:
            try:
                await escuchar(http, a, equipo)
                print("\nALVR se ha cerrado. Esperando a que vuelva…")
            except aiohttp.ClientError:
                pass
            except OSError as x:
                if str(x) != aviso:
                    aviso = str(x)
                    print(f"\nError: {aviso}")
            except Exception:  # un dato inesperado no puede dejar sin panel toda la partida
                if (x := traceback.format_exc()) != aviso:
                    aviso = x
                    print(f"\nError inesperado, se reintenta:\n{x}")
            if a.una_vez:
                return
            await asyncio.sleep(2)


def vigilar_padre(k32, pid):
    k32.OpenProcess.restype, k32.WaitForSingleObject.argtypes = c.c_void_p, [c.c_void_p, c.c_uint32]
    if h := k32.OpenProcess(0x100000, False, pid):  # solo esperar a que termine
        k32.WaitForSingleObject(h, 0xffffffff)
    _thread.interrupt_main()  # como Ctrl+C: guarda el registro y quita el panel


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sitio", choices=("izquierda", "derecha", "cabeza"), default="izquierda")
    p.add_argument("--ancho", type=float, default=.18, help="ancho del panel en metros")
    p.add_argument("--hz", type=float, default=90, help="solo si SteamVR no lo indica")
    p.add_argument("--puerto", type=int, default=8082)
    p.add_argument("--registros", type=Path, default=AQUI / "registros")
    p.add_argument("--sin-vr", action="store_true", help="solo consola y registro")
    p.add_argument("--foto", help="guarda el panel como imagen (pruebas)")
    p.add_argument("--una-vez", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--padre", type=int, help=argparse.SUPPRESS)  # proceso de Aikest: al cerrarse, se cierra también el panel
    a = p.parse_args()
    # Dos a la vez se pelearían por el panel y por el registro
    k32 = c.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = c.c_void_p
    k32.CloseHandle.argtypes = [c.c_void_p]
    for _ in range(20 if a.padre else 1):  # al reabrir Aikest enseguida, el anterior tarda un poco en salir
        cerrojo = k32.CreateMutexW(None, False, f"mivrchatlink-telemetria-{a.puerto}")
        if c.get_last_error() != 183:
            break
        k32.CloseHandle(cerrojo)
        time.sleep(.5)
    else:
        print("La telemetría ya está abierta en otra ventana.")
        sys.exit(3)  # Telemetria.bat no deja esta ventana abierta
    k32.GetCurrentProcess.restype, k32.SetPriorityClass.argtypes = c.c_void_p, [c.c_void_p, c.c_uint32]
    k32.SetPriorityClass(k32.GetCurrentProcess(), 0x4000)  # por debajo de lo normal: primero, el juego
    if a.padre:
        threading.Thread(target=vigilar_padre, args=(k32, a.padre), daemon=True).start()
    try:
        asyncio.run(principal(a))
    except KeyboardInterrupt:
        pass
