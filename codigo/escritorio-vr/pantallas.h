// Aikest: enciende el monitor virtual solo cuando no queda ninguno encendido en la mesa, y lo apaga cuando vuelve uno.
// Nunca apaga un monitor de la mesa.
#pragma once
#include <windows.h>
#include <cfgmgr32.h>

#include <algorithm>
#include <cstdio>
#include <cwctype>
#include <string>
#include <vector>

namespace pantallas {

struct Rutas {
    std::vector<DISPLAYCONFIG_PATH_INFO> p;
    std::vector<DISPLAYCONFIG_MODE_INFO> m;
    bool bien = false;  // false: Windows no ha contestado; no es lo mismo que «no hay monitores»
};

inline Rutas leer(UINT32 cuales) {
    Rutas r;
    LONG e = ERROR_INSUFFICIENT_BUFFER;
    for (int i = 0; i < 5 && e == ERROR_INSUFFICIENT_BUFFER; i++) {
        UINT32 p = 0, m = 0;
        if (GetDisplayConfigBufferSizes(cuales, &p, &m)) return {};
        if (!p) return { {}, {}, true };  // ninguna pantalla en marcha; pedir cero rutas daría error
        r.p.resize(p);
        r.m.resize(m);
        e = QueryDisplayConfig(cuales, &p, r.p.data(), &m, r.m.data(), nullptr);
        r.p.resize(p);
        r.m.resize(m);
    }
    r.bien = !e;
    return e ? Rutas{} : r;
}

// Virtual es solo Virtual Display Driver. Otro: pantallas creadas por otros programas; ni se tocan ni cuentan como monitor
enum Clase { Fisico, Virtual, Otro, NoSe };
inline Clase clase(const DISPLAYCONFIG_PATH_INFO& ruta) {
    DISPLAYCONFIG_ADAPTER_NAME a{};
    a.header = { DISPLAYCONFIG_DEVICE_INFO_GET_ADAPTER_NAME, sizeof a, ruta.targetInfo.adapterId, 0 };
    if (DisplayConfigGetDeviceInfo(&a.header)) return NoSe;
    // \\?\ROOT#DISPLAY#0001#{...} -> ROOT\DISPLAY\0001
    std::wstring s = a.adapterDevicePath;
    if (s.size() < 9 || _wcsnicmp(s.c_str() + 4, L"ROOT#", 5)) return Fisico;
    size_t fin = s.rfind(L"#{");
    s = s.substr(4, fin == std::wstring::npos ? fin : fin - 4);
    std::replace(s.begin(), s.end(), L'#', L'\\');
    DEVINST d;
    if (CM_Locate_DevNodeW(&d, s.data(), CM_LOCATE_DEVNODE_NORMAL)) return NoSe;
    wchar_t ids[512]{};
    ULONG n = sizeof ids - 2 * sizeof(wchar_t);
    if (CM_Get_DevNode_Registry_PropertyW(d, CM_DRP_HARDWAREID, nullptr, ids, &n, 0)) return NoSe;
    for (const wchar_t* p = ids; *p; p += wcslen(p) + 1) {
        std::wstring id = p;
        for (auto& c : id) c = (wchar_t)towlower(c);
        if (id.find(L"mttvdd") != std::wstring::npos) return Virtual;
    }
    return Otro;
}
inline bool es_virtual(const DISPLAYCONFIG_PATH_INFO& ruta) { return clase(ruta) == Virtual; }

inline bool instalado() {
    for (auto& r : leer(QDC_ALL_PATHS).p)
        if (r.targetInfo.targetAvailable && es_virtual(r)) return true;
    return false;
}

// Se queda solo con las rutas elegidas y coloca la primera en el 0,0 (será la principal)
template <class F>
inline Rutas filtrar(const Rutas& r, F vale) {
    Rutas f;
    std::vector<int> nuevo(r.m.size(), -1);
    auto mover = [&](UINT32& i) {
        if (i == DISPLAYCONFIG_PATH_MODE_IDX_INVALID || i >= r.m.size()) { i = DISPLAYCONFIG_PATH_MODE_IDX_INVALID; return; }
        if (nuevo[i] < 0) { nuevo[i] = (int)f.m.size(); f.m.push_back(r.m[i]); }
        i = (UINT32)nuevo[i];
    };
    for (auto p : r.p) {
        if (!vale(p)) continue;
        mover(p.sourceInfo.modeInfoIdx);
        mover(p.targetInfo.modeInfoIdx);
        f.p.push_back(p);
    }
    bool hay_principal = false;
    const POINTL* primera = nullptr;
    for (auto& m : f.m) {
        if (m.infoType != DISPLAYCONFIG_MODE_INFO_TYPE_SOURCE) continue;
        auto& pos = m.sourceMode.position;
        hay_principal |= !pos.x && !pos.y;
        if (!primera) primera = &pos;
    }
    if (primera && !hay_principal) {
        POINTL d = *primera;
        for (auto& m : f.m)
            if (m.infoType == DISPLAYCONFIG_MODE_INFO_TYPE_SOURCE) { m.sourceMode.position.x -= d.x; m.sourceMode.position.y -= d.y; }
    }
    return f;
}

inline bool aplicar(Rutas r, UINT32 extra) {
    return !r.p.empty() && !SetDisplayConfig((UINT32)r.p.size(), r.p.data(), (UINT32)r.m.size(), r.m.data(), SDC_USE_SUPPLIED_DISPLAY_CONFIG | SDC_ALLOW_CHANGES | extra);
}

// Monitores de la mesa que Windows ve conectados, encendidos o no en el escritorio; -1 si no contesta
inline int conectados() {
    auto r = leer(QDC_ALL_PATHS);
    if (!r.bien) return -1;
    std::vector<std::pair<LONGLONG, UINT32>> v;
    for (auto& p : r.p) {
        if (!p.targetInfo.targetAvailable) continue;
        Clase c = clase(p);
        if (c == NoSe) return -1;
        std::pair<LONGLONG, UINT32> id{ ((LONGLONG)p.targetInfo.adapterId.HighPart << 32) | p.targetInfo.adapterId.LowPart, p.targetInfo.id };
        if (c == Fisico && std::find(v.begin(), v.end(), id) == v.end()) v.push_back(id);
    }
    return (int)v.size();
}

// Ninguna: Windows contesta, pero no hay ninguna pantalla en marcha. Ajena: solo hay pantallas de otros programas
enum Estado { Mesa, Mezcla, SoloElVirtual, Ajena, Ninguna, Desconocido };
inline Estado estado(const Rutas& r) {
    int f = 0, v = 0;
    for (auto& p : r.p) {
        Clase c = clase(p);
        if (c == NoSe) return Desconocido;
        f += c == Fisico;
        v += c == Virtual;
    }
    if (!r.bien) return Desconocido;
    if (f) return v ? Mezcla : Mesa;
    return v ? SoloElVirtual : r.p.empty() ? Ninguna : Ajena;
}
inline Estado estado() { return estado(leer(QDC_ONLY_ACTIVE_PATHS)); }

// Un intento de volver a los monitores de siempre. true solo si se ha visto que están y el virtual no
inline bool recuperar() {
    Estado e = estado();
    if (e == Mesa) return true;
    if (e == Desconocido || e == Ajena || conectados() <= 0) return false;  // sin monitores en la mesa, el virtual se queda
    SetDisplayConfig(0, nullptr, 0, nullptr, SDC_APPLY | SDC_USE_DATABASE_CURRENT);
    if (e = estado(); e == SoloElVirtual || e == Ninguna) SetDisplayConfig(0, nullptr, 0, nullptr, SDC_APPLY | SDC_TOPOLOGY_EXTEND);
    auto r = leer(QDC_ONLY_ACTIVE_PATHS);
    if (estado(r) == Mezcla)  // recién instalado, Windows lo enciende solo y lo recuerda
        aplicar(filtrar(r, [](auto& p) { return clase(p) != Virtual; }), SDC_APPLY | SDC_SAVE_TO_DATABASE);
    return estado() == Mesa;
}

// Enciende solo el virtual: se llama cuando no queda ningún monitor. No lo guarda en Windows
inline bool encender_virtual() {
    for (auto p : leer(QDC_ALL_PATHS).p) {
        if (!p.targetInfo.targetAvailable || !es_virtual(p)) continue;
        p.flags = DISPLAYCONFIG_PATH_ACTIVE;
        p.sourceInfo.modeInfoIdx = p.targetInfo.modeInfoIdx = DISPLAYCONFIG_PATH_MODE_IDX_INVALID;  // que elija Windows
        Rutas r;
        r.p.push_back(p);
        return aplicar(r, SDC_APPLY) && estado() == SoloElVirtual;
    }
    return false;
}

// Qué toca en cada revisión (una cada 2 o 3 s). Sin llamadas a Windows, para poder probarlo
struct Automatico {
    enum Orden { Nada, Encender, Volver };
    int iguales = 0, hacen_falta = 2;  // revisiones seguidas con lo mismo; algunos monitores aparecen y desaparecen solos
    int intentos = 0, espera = 0;
    bool habia = true;
    Estado visto = Mesa;

    Orden revisar(int conectados, Estado e, bool en_vr) {
        if (conectados < 0 || e == Desconocido) return Nada;  // Windows no contesta
        bool hay = conectados > 0;
        if (hay != habia) iguales = intentos = espera = 0;
        habia = hay;
        if (++iguales >= 60) hacen_falta = 2;  // un par de minutos tranquilo
        Orden o = Nada;
        if (hay && e != Mesa && e != Ajena) o = Volver;
        if (!hay && e != SoloElVirtual && e != Ajena && en_vr) o = Encender;
        if (o == Nada) { intentos = espera = 0; return Nada; }
        if (iguales < hacen_falta || espera-- > 0) return Nada;
        // Con imagen en la mesa y solo el virtual de más, tres intentos y basta. Sin imagen se sigue, cada vez más despacio
        if (e == Mezcla && hay && intentos >= 3) return Nada;
        espera = std::min(1 << std::min(intentos++, 4), 15);
        if (o == Encender && intentos == 1) hacen_falta = std::min(hacen_falta * 2, 16);  // si va y viene, cada vez espera más
        return o;
    }

    void paso(bool en_vr) {
        if (!instalado()) return;
        int c = conectados();
        Estado e = estado();
        Orden o = revisar(c, e, en_vr);
        if (o == Nada) return;
        bool bien = o == Encender ? encender_virtual() : recuperar();
        SYSTEMTIME t;
        GetLocalTime(&t);
        printf("%02d:%02d:%02d %s: %s (%d monitores, estado %d)\n", t.wHour, t.wMinute, t.wSecond,
               o == Encender ? "No hay monitores encendidos, uso el virtual" : "Vuelven tus monitores, apago el virtual",
               bien ? "hecho" : "no ha podido ser, lo reintento", c, (int)e);
        fflush(stdout);
    }
};

}  // namespace pantallas
