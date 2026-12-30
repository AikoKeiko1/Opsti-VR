"""Uso y temperaturas del PC. Solo contadores generales de Windows y del controlador de AMD: no abre VRChat."""
import ctypes as c, os

from textura import tarjetas


class _Memoria(c.Structure):
    _fields_ = [("size", c.c_uint32), ("uso", c.c_uint32)] + [(n, c.c_uint64) for n in (
        "total", "libre", "pag_total", "pag_libre", "virt_total", "virt_libre", "ext")]


class _Nucleo(c.Structure):
    _fields_ = [("inactivo", c.c_int64), ("nucleo", c.c_int64), ("usuario", c.c_int64),
                ("dpc", c.c_int64), ("interrupcion", c.c_int64), ("n", c.c_uint32)]


class _Sensores(c.Structure):
    _fields_ = [("size", c.c_int), ("s", (c.c_int * 2) * 256)]


class _InfoMemoria(c.Structure):
    _fields_ = [("bytes", c.c_int64), ("tipo", c.c_char * 256), ("ancho", c.c_int64)]


class Equipo:
    # Posición de cada dato en la tabla de sensores de AMD (adl_defines.h)
    AMD = {"gpu_c": 8, "vram_c": 9, "ventilador_pct": 15, "gpu_pct": 19, "hotspot_c": 27}

    def __init__(self):
        self.antes, self.suave = self._nucleos(), {}
        self.adl, self.ctx, self.gpu, self.vram_total = None, c.c_void_p(), None, 0
        try:
            # Con una AMD integrada y otra marca dedicada, sus datos no son los del juego
            if max(tarjetas(), key=lambda t: t[1], default=(0, 0))[0] == 0x1002:
                self._abrir_amd()
        except (OSError, AttributeError):  # sin gráfica AMD: esos datos salen como «–»
            self.gpu = None

    def _abrir_amd(self):
        self.adl, self._bloques = c.WinDLL("atiadlxx.dll"), []

        @c.WINFUNCTYPE(c.c_void_p, c.c_int)
        def reservar(n):
            self._bloques.append(c.create_string_buffer(n))
            return c.addressof(self._bloques[-1])

        self._reservar = reservar  # el controlador la guarda: no puede liberarse
        if self.adl.ADL2_Main_Control_Create(reservar, 1, c.byref(self.ctx)):
            return
        n = c.c_int()
        self.adl.ADL2_Adapter_NumberOfAdapters_Get(self.ctx, c.byref(n))
        mejor = 0
        for i in range(n.value):  # con varias gráficas, la de más memoria
            m = _InfoMemoria()
            if self._sensores(i) and not self.adl.ADL2_Adapter_MemoryInfo_Get(self.ctx, i, c.byref(m)) and m.bytes > mejor:
                mejor, self.gpu, self.vram_total = m.bytes, i, m.bytes / 2**20
        if self.gpu is not None:  # la primera consulta tarda más de medio segundo: mejor ahora que jugando
            self.adl.ADL2_Adapter_DedicatedVRAMUsage_Get(self.ctx, self.gpu, c.byref(n))

    def _sensores(self, i):
        d = _Sensores(size=c.sizeof(_Sensores))
        return None if self.adl.ADL2_New_QueryPMLogData_Get(self.ctx, i, c.byref(d)) else d.s

    @staticmethod
    def _nucleos():
        t, n = (_Nucleo * (os.cpu_count() or 1))(), c.c_uint32()
        if c.windll.ntdll.NtQuerySystemInformation(8, t, c.sizeof(t), c.byref(n)):
            return []
        return [(x.inactivo, x.nucleo + x.usuario) for x in t[:n.value // c.sizeof(_Nucleo)]]

    def _media(self, k, v):
        """Suaviza los porcentajes: a dos lecturas por segundo, los valores sueltos bailan demasiado."""
        self.suave[k] = v if k not in self.suave else self.suave[k] * .6 + v * .4
        return self.suave[k]

    def leer(self):
        d, ahora = {}, self._nucleos()
        uso = [100 * (1 - (a[0] - b[0]) / (a[1] - b[1])) for a, b in zip(ahora, self.antes) if a[1] > b[1]]
        self.antes = ahora
        if uso:
            d["cpu_pct"] = self._media("cpu_pct", sum(uso) / len(uso))
            d["nucleo_pct"] = self._media("nucleo_pct", max(uso))
        m = _Memoria(size=c.sizeof(_Memoria))
        if c.windll.kernel32.GlobalMemoryStatusEx(c.byref(m)):
            d["ram_pct"] = 100 * (1 - m.libre / m.total)
        s = self._sensores(self.gpu) if self.gpu is not None else None
        if s:
            d.update({k: s[i][1] for k, i in self.AMD.items() if s[i][0]})
            if "gpu_pct" in d:
                d["gpu_pct"] = self._media("gpu_pct", d["gpu_pct"])
            v = c.c_int()
            if self.vram_total and not self.adl.ADL2_Adapter_DedicatedVRAMUsage_Get(self.ctx, self.gpu, c.byref(v)):
                d["vram_pct"] = 100 * v.value / self.vram_total
        return d


if __name__ == "__main__":
    import time
    e = Equipo()
    for _ in range(4):
        time.sleep(.5)
        print({k: round(v, 1) for k, v in e.leer().items()})
