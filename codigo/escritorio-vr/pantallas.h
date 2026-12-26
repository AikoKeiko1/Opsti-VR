// Aikest: enciende el monitor virtual y, si se pide, desconecta los de la mesa.
// Nunca guarda «solo el virtual» en Windows.
#pragma once
#include <windows.h>
#include <cfgmgr32.h>

#include <algorithm>
#include <chrono>
#include <cwctype>
#include <string>
#include <vector>

namespace pantallas {

enum Modo { Normal, Extra, SoloVirtual };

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
        r.p.resize(p);
        r.m.resize(m);
        e = QueryDisplayConfig(cuales, &p, r.p.data(), &m, r.m.data(), nullptr);
        r.p.resize(p);
        r.m.resize(m);
    }
    r.bien = !e;
    return e ? Rutas{} : r;
}

// Reconoce solo Virtual Display Driver; el monitor de Virtual Desktop no se toca
enum Clase { Fisico, Virtual, NoSe };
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
    return Fisico;
}
inline bool es_virtual(const DISPLAYCONFIG_PATH_INFO& ruta) { return clase(ruta) == Virtual; }

inline bool instalado() {
    for (auto& r : leer(QDC_ALL_PATHS).p)
        if (r.targetInfo.targetAvailable && es_virtual(r)) return true;
    return false;
}

// Nombre de Windows (\\.\DISPLAY5) del monitor virtual, o vacío si está apagado
inline std::wstring nombre_virtual() {
    for (auto& r : leer(QDC_ONLY_ACTIVE_PATHS).p) {
        if (!es_virtual(r)) continue;
        DISPLAYCONFIG_SOURCE_DEVICE_NAME n{};
        n.header = { DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME, sizeof n, r.sourceInfo.adapterId, r.sourceInfo.id };
        if (!DisplayConfigGetDeviceInfo(&n.header)) return n.viewGdiDeviceName;
    }
    return L"";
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

enum Estado { Mesa, Mezcla, SoloElVirtual, Desconocido };
inline Estado estado(const Rutas& r) {
    int f = 0, v = 0;
    for (auto& p : r.p) {
        Clase c = clase(p);
        if (c == NoSe) return Desconocido;
        ++(c == Virtual ? v : f);
    }
    return !r.bien || !(f + v) ? Desconocido : !v ? Mesa : f ? Mezcla : SoloElVirtual;
}
inline Estado estado() { return estado(leer(QDC_ONLY_ACTIVE_PATHS)); }

// Un intento de volver a los monitores de siempre. true solo si se ha visto que están y el virtual no
inline bool recuperar() {
    Estado e = estado();
    if (e == Mesa) return true;
    if (e == Desconocido || conectados() == 0) return false;  // sin monitores en la mesa, el virtual se queda
    SetDisplayConfig(0, nullptr, 0, nullptr, SDC_APPLY | SDC_USE_DATABASE_CURRENT);
    if (estado() == SoloElVirtual) SetDisplayConfig(0, nullptr, 0, nullptr, SDC_APPLY | SDC_TOPOLOGY_EXTEND);
    auto r = leer(QDC_ONLY_ACTIVE_PATHS);
    if (estado(r) == Mezcla)  // recién instalado, Windows lo enciende solo y lo recuerda
        aplicar(filtrar(r, [](auto& p) { return clase(p) == Fisico; }), SDC_APPLY | SDC_SAVE_TO_DATABASE);
    return estado() == Mesa;
}

inline bool encender_virtual() {
    if (!nombre_virtual().empty()) return true;
    auto r = leer(QDC_ONLY_ACTIVE_PATHS);
    for (auto p : leer(QDC_ALL_PATHS).p) {
        if (!p.targetInfo.targetAvailable || !es_virtual(p)) continue;
        p.flags = DISPLAYCONFIG_PATH_ACTIVE;
        p.sourceInfo.modeInfoIdx = p.targetInfo.modeInfoIdx = DISPLAYCONFIG_PATH_MODE_IDX_INVALID;  // que elija Windows
        r.p.push_back(p);
        return aplicar(r, SDC_APPLY) && !nombre_virtual().empty();
    }
    return false;
}

// Recuperar en bucle. Sin imagen en la mesa se insiste siempre; si ya la hay y solo sobra el virtual,
// tres intentos y basta, para no dejar los monitores parpadeando
struct Insistir {
    int mezclas = 0;
    bool toca(Estado e) {
        if (e == Mesa) mezclas = 0;
        return e != Mesa && (e != Mezcla || mezclas++ < 3);
    }
    bool rendido(Estado e) const { return e == Mezcla && mezclas >= 3; }
    void paso() { if (toca(estado())) recuperar(); }
};

inline bool cumple(Modo modo) {
    Estado e = estado();
    return e == Desconocido || (modo == Normal ? e == Mesa : modo == Extra ? e != Mesa : e == SoloElVirtual);
}

// Extra o SoloVirtual; para volver a lo normal está Guardian::normal()
inline bool poner(Modo modo) {
    if (modo == Extra && estado() == SoloElVirtual) recuperar();
    if (!encender_virtual()) return false;
    if (modo == SoloVirtual) aplicar(filtrar(leer(QDC_ONLY_ACTIVE_PATHS), es_virtual), SDC_APPLY);
    Estado e = estado();
    return modo == Extra ? e == Mezcla || e == SoloElVirtual : e == SoloElVirtual;
}

// Qué hacer cuando los monitores ya no están como se pidió. Sin llamadas a Windows, para poder probarlo
struct Vigia {
    using T = std::chrono::steady_clock::time_point;
    enum Orden { Nada, Repetir, Volver };
    int en_mesa = 0, repetidos = 0;
    T cambio{}, bajada{};
    void empezar(int conectados, T t) { en_mesa = conectados; repetidos = 0; cambio = t; bajada = {}; }
    Orden revisar(Modo modo, int conectados, bool cumple, T t) {
        using namespace std::chrono_literals;
        if (modo == Normal || conectados < 0) return Nada;
        if (conectados < en_mesa) { en_mesa = conectados; bajada = t; }
        // Han encendido un monitor de la mesa. Los primeros segundos se espera: algunos parpadean al apagarse
        if (conectados > en_mesa && t - cambio > 15s) {
            if (modo == SoloVirtual) return Volver;
            en_mesa = conectados;
        }
        if (cumple) return Nada;
        // Al apagar un monitor, Windows puede encender otro: eso se corrige. Lo demás lo ha cambiado alguien a propósito
        if (bajada != T{} && t - bajada < 6s && repetidos < 4) { repetidos++; return Repetir; }
        return Volver;
    }
};

// Proceso aparte, dueño de la recuperación: insiste hasta que vuelven los monitores de la mesa si se le pide,
// si se pulsa Ctrl+Alt+Inicio o si el programa muere.
#define AIKEST_NORMAL L"Local\\aikest-monitores-normal"
#define AIKEST_LISTO L"Local\\aikest-guardian-listo"

class Guardian {
public:
    Guardian() : pedir(CreateEventW(nullptr, TRUE, TRUE, AIKEST_NORMAL)), listo(CreateEventW(nullptr, TRUE, FALSE, AIKEST_LISTO)) {}

    bool vivo() const { return proceso && WaitForSingleObject(proceso, 0) == WAIT_TIMEOUT && WaitForSingleObject(listo, 0) == WAIT_OBJECT_0; }

    bool arrancar() {
        if (vivo()) return true;
        if (!pedir || !listo) return false;
        if (proceso) { TerminateProcess(proceso, 1); CloseHandle(proceso); proceso = nullptr; }
        ResetEvent(listo);
        wchar_t yo[MAX_PATH];
        GetModuleFileNameW(nullptr, yo, MAX_PATH);
        std::wstring otro = yo;  // con otro nombre, para que cerrar el programa por nombre no lo cierre también
        otro = otro.substr(0, otro.rfind(L'\\')) + L"\\Aikest Guardian.exe";
        if (!CopyFileW(yo, otro.c_str(), FALSE)) otro = yo;
        std::wstring orden = L"\"" + otro + L"\" --guardian " + std::to_wstring(GetCurrentProcessId());
        STARTUPINFOW s{ sizeof s };
        PROCESS_INFORMATION p;
        if (!CreateProcessW(otro.c_str(), orden.data(), nullptr, nullptr, FALSE, DETACHED_PROCESS, nullptr, nullptr, &s, &p)) return false;
        CloseHandle(p.hThread);
        proceso = p.hProcess;
        HANDLE h[] = { listo, proceso };  // si no consigue la tecla de emergencia, termina
        return WaitForMultipleObjects(2, h, FALSE, 5000) == WAIT_OBJECT_0;
    }

    bool piden_normal() const { return WaitForSingleObject(pedir, 0) == WAIT_OBJECT_0; }
    void permitir() { ResetEvent(pedir); }

    // Vuelve a lo normal; si no se logra enseguida, el guardián sigue insistiendo
    bool normal() {
        SetEvent(pedir);
        if (!vivo()) return recuperar();
        for (int i = 0; i < 25; i++, Sleep(200))
            if (estado() == Mesa) return true;
        return false;
    }

private:
    HANDLE pedir, listo, proceso = nullptr;
};

inline int vigilar(DWORD pid) {
    HANDLE pedir = CreateEventW(nullptr, TRUE, TRUE, AIKEST_NORMAL), listo = CreateEventW(nullptr, TRUE, FALSE, AIKEST_LISTO);
    HANDLE padre = OpenProcess(SYNCHRONIZE, FALSE, pid);
    if (padre && !RegisterHotKey(nullptr, 1, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_HOME)) return 2;
    if (padre) SetEvent(listo);
    Insistir insistir;
    while (padre && WaitForSingleObject(padre, 0) == WAIT_TIMEOUT) {
        // Se mira siempre el estado real: recordar un éxito anterior dejaría pasar un cambio posterior
        if (WaitForSingleObject(pedir, 0) == WAIT_OBJECT_0) insistir.paso();
        else insistir = {};
        MsgWaitForMultipleObjects(1, &padre, FALSE, 1000, QS_ALLINPUT);
        for (MSG m; PeekMessageW(&m, nullptr, 0, 0, PM_REMOVE);)
            if (m.message == WM_HOTKEY) { SetEvent(pedir); insistir = {}; }
    }
    ResetEvent(listo);
    insistir = {};
    for (; estado() != Mesa && !insistir.rendido(estado()); Sleep(1500)) insistir.paso();  // el programa ya no está: no se va hasta devolverlos
    return 0;
}

// --recuperar: también avisa al programa abierto para que no los vuelva a quitar
inline int recuperar_ya() {
    if (HANDLE h = OpenEventW(EVENT_MODIFY_STATE, FALSE, AIKEST_NORMAL)) SetEvent(h);
    for (int i = 0; i < 10; i++, Sleep(1000))
        if (recuperar()) return 0;
    return 1;
}

}  // namespace pantallas
