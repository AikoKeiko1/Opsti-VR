"""Imagen del panel en la memoria de la gráfica, para que SteamVR la cambie de golpe.

Al darle un archivo nuevo cada vez, SteamVR lo carga aparte y el panel puede parpadear.
"""
import ctypes as c

RGBA, UN_USO, RECURSO_Y_DESTINO, COMPARTIDA = 28, 0, 0x8 | 0x20, 0x2
CREAR_TEXTURA, ACTUALIZAR, VACIAR, SOLTAR, ADAPTADORES, ESTADO, DATOS = 5, 48, 111, 2, 12, 39, 8  # posición en las tablas de Direct3D 11 y DXGI


FABRICA = (c.c_byte * 16).from_buffer_copy(bytes.fromhex("78ae0a77 6ff2ba4d a829253c 83d1b387"))  # IDXGIFactory1


class Descripcion(c.Structure):
    _fields_ = [(n, c.c_uint32) for n in ("ancho", "alto", "niveles", "capas", "formato", "muestras", "calidad",
                                          "uso", "enlace", "cpu", "varios")]


class Textura_t(c.Structure):
    """Texture_t de OpenVR."""
    _fields_ = [("handle", c.c_void_p), ("tipo", c.c_int), ("color", c.c_int)]


def llamar(objeto, i, ret, tipos, *args):
    tabla = c.cast(objeto, c.POINTER(c.POINTER(c.c_void_p)))[0]
    return c.WINFUNCTYPE(ret, c.c_void_p, *tipos)(tabla[i])(objeto, *args)


def bien(hr, que):
    if hr < 0:
        raise OSError(f"{que} (0x{hr & 0xffffffff:08x})")


def tarjetas():
    """(marca, memoria propia) de cada gráfica del PC."""
    fabrica, p, lista = c.c_void_p(), c.c_void_p, []
    crear = c.WinDLL("dxgi").CreateDXGIFactory1
    crear.argtypes, crear.restype = [p, p], c.c_long
    bien(crear(FABRICA, c.byref(fabrica)), "DXGI")
    while True:
        a, d = p(), c.create_string_buffer(312)  # DXGI_ADAPTER_DESC: la marca en el byte 256 y la memoria en el 272
        if llamar(fabrica, ADAPTADORES, c.c_long, (c.c_uint32, p), len(lista), c.byref(a)) < 0:
            break
        llamar(a, DATOS, c.c_long, (p,), d)
        lista.append((int.from_bytes(d[256:260], "little"), int.from_bytes(d[272:280], "little")))
        llamar(a, SOLTAR, c.c_ulong, ())
    llamar(fabrica, SOLTAR, c.c_ulong, ())
    return lista


class Textura:
    def __init__(self, ancho, alto, tarjeta=-1):
        """tarjeta: la que usa SteamVR, para portátiles con dos; -1 si no lo dice."""
        self.ancho, self.alto, self.turno = ancho, alto, 0
        self.dispositivo, self.contexto, self.texturas = c.c_void_p(), c.c_void_p(), []
        fabrica, adaptador = c.c_void_p(), c.c_void_p()
        p, u = c.c_void_p, c.c_uint32
        try:
            if tarjeta >= 0:
                crear = c.WinDLL("dxgi").CreateDXGIFactory1
                crear.argtypes, crear.restype = [p, p], c.c_long
                bien(crear(FABRICA, c.byref(fabrica)), "DXGI")
                bien(llamar(fabrica, ADAPTADORES, c.c_long, (u, p), tarjeta, c.byref(adaptador)), "Tarjeta gráfica")
            crear = c.WinDLL("d3d11").D3D11CreateDevice
            crear.argtypes, crear.restype = [p, c.c_int, p, u, p, u, u, p, p, p], c.c_long
            bien(crear(adaptador, 0 if adaptador else 1, None, 0, None, 0, 7, c.byref(self.dispositivo), None,
                       c.byref(self.contexto)), "Direct3D")
            d = Descripcion(ancho, alto, 1, 1, RGBA, 1, 0, UN_USO, RECURSO_Y_DESTINO, 0, COMPARTIDA)
            for _ in range(2):  # dos: nunca se escribe en la que SteamVR pueda estar leyendo
                t = c.c_void_p()
                bien(llamar(self.dispositivo, CREAR_TEXTURA, c.c_long, (p, p, p), c.byref(d), None, c.byref(t)), "Imagen")
                self.texturas.append(t)
        except Exception:
            self.cerrar()
            raise
        finally:
            for x in (adaptador, fabrica):
                if x:
                    llamar(x, SOLTAR, c.c_ulong, ())

    def escribir(self, datos):
        """Copia los píxeles RGBA y devuelve la textura lista para SteamVR."""
        if len(datos) != self.ancho * self.alto * 4:
            raise OSError("La imagen no tiene el tamaño del panel")
        self.turno = 1 - self.turno
        t, p, u = self.texturas[self.turno], c.c_void_p, c.c_uint32
        llamar(self.contexto, ACTUALIZAR, None, (p, u, p, c.c_char_p, u, u), t, 0, None, datos, self.ancho * 4, 0)
        llamar(self.contexto, VACIAR, None, ())
        bien(llamar(self.dispositivo, ESTADO, c.c_long, ()), "La gráfica se ha reiniciado")
        return Textura_t(t.value, 0, 1)  # DirectX, color normal

    def cerrar(self):
        for x in (*self.texturas, self.contexto, self.dispositivo):
            if x:
                llamar(x, SOLTAR, c.c_ulong, ())
        self.texturas, self.contexto, self.dispositivo = [], None, None
