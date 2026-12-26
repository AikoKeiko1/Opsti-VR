// Aikest: tu escritorio de Windows dentro de VR.
// Aparece como una pestaña más del menú de SteamVR y se puede dejar fijo en la sala.
// Solo captura mientras se ve. No toca VRChat ni ningún otro programa.
#define NOMINMAX
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <d2d1_1.h>
#include <d3d11.h>
#include <dwrite.h>
#include <dxgi1_2.h>
#include <wincodec.h>
#include <tlhelp32.h>
#include <wrl/client.h>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

#include "openvr.h"
#include "pantallas.h"

using Microsoft::WRL::ComPtr;
using Reloj = std::chrono::steady_clock;

static void ok(HRESULT hr, const char* que) {
    if (FAILED(hr)) {
        char t[160];
        snprintf(t, sizeof t, "%s (0x%08lx)", que, (unsigned long)hr);
        throw std::runtime_error(t);
    }
}

// ---------- Monitores ----------
struct Monitor {
    ComPtr<IDXGIAdapter1> tarjeta;
    ComPtr<IDXGIOutput1> salida;
    RECT zona{};
    DXGI_MODE_ROTATION giro{};
    std::wstring nombre;
    int ancho() const { return zona.right - zona.left; }
    int alto() const { return zona.bottom - zona.top; }
};

static std::vector<Monitor> monitores(ComPtr<IDXGIFactory1>* fabrica = nullptr) {
    std::vector<Monitor> lista;
    ComPtr<IDXGIFactory1> f;
    ok(CreateDXGIFactory1(IID_PPV_ARGS(&f)), "DXGI");
    ComPtr<IDXGIAdapter1> a;
    for (UINT i = 0; f->EnumAdapters1(i, &a) == S_OK; i++) {
        ComPtr<IDXGIOutput> o;
        for (UINT j = 0; a->EnumOutputs(j, &o) == S_OK; j++) {
            DXGI_OUTPUT_DESC d;
            Monitor m;
            if (o->GetDesc(&d) == S_OK && d.AttachedToDesktop && o.As(&m.salida) == S_OK) {
                m.tarjeta = a;
                m.zona = d.DesktopCoordinates;
                m.giro = d.Rotation;
                m.nombre = d.DeviceName;
                lista.push_back(m);
            }
        }
    }
    if (fabrica) *fabrica = f;  // IsCurrent() avisa cuando cambian los monitores
    // De izquierda a derecha, como están en la mesa
    std::sort(lista.begin(), lista.end(), [](auto& x, auto& y) { return x.zona.left < y.zona.left; });
    return lista;
}

// ---------- Cuentas sueltas, comprobadas con --prueba ----------
struct Punto { LONG x, y; };

// De la imagen del panel (origen abajo a la izquierda) al escritorio de Windows
static Punto a_escritorio(float x, float y, float ancho, float alto_total, float alto_monitor, const RECT& z) {
    float px = x / ancho * (z.right - z.left);
    float py = (alto_total - y) / alto_monitor * (z.bottom - z.top);
    return { std::clamp((LONG)(z.left + px), z.left, z.right - 1), std::clamp((LONG)(z.top + py), z.top, z.bottom - 1) };
}

// Del escritorio a las unidades 0-65535 que pide SendInput
static Punto normaliza(Punto p, int vx, int vy, int vw, int vh) {
    return { (LONG)std::lround((p.x - vx) * 65535.0 / std::max(1, vw - 1)), (LONG)std::lround((p.y - vy) * 65535.0 / std::max(1, vh - 1)) };
}

// ---------- Ratón y teclado ----------
static void raton(Punto p, DWORD extra = 0, int rueda = 0) {
    Punto n = normaliza(p, GetSystemMetrics(SM_XVIRTUALSCREEN), GetSystemMetrics(SM_YVIRTUALSCREEN),
                        GetSystemMetrics(SM_CXVIRTUALSCREEN), GetSystemMetrics(SM_CYVIRTUALSCREEN));
    INPUT i{};
    i.type = INPUT_MOUSE;
    i.mi = { n.x, n.y, (DWORD)rueda, MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK | extra, 0, 0 };
    SendInput(1, &i, sizeof i);
}

static void tecla(WORD vk, WORD letra = 0) {
    INPUT i[2]{};
    for (auto& k : i) {
        k.type = INPUT_KEYBOARD;
        k.ki.wVk = vk;
        k.ki.wScan = letra;
        k.ki.dwFlags = letra ? KEYEVENTF_UNICODE : 0;
    }
    i[1].ki.dwFlags |= KEYEVENTF_KEYUP;
    SendInput(2, i, sizeof(INPUT));
}

static void escribir(const char* t, size_t maximo) {
    std::string s(t, strnlen(t, maximo));
    if (s.size() == 3 && s[0] == 27 && s[1] == '[' && s[2] >= 'A' && s[2] <= 'D') {
        static const WORD flechas[] = { VK_UP, VK_DOWN, VK_RIGHT, VK_LEFT };
        return tecla(flechas[s[2] - 'A']);
    }
    wchar_t w[32];
    int n = MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), w, 32);
    for (int i = 0; i < n; i++) {
        if (w[i] == L'\n' || w[i] == L'\r') tecla(VK_RETURN);
        else if (w[i] == L'\b') tecla(VK_BACK);
        else if (w[i] == L'\t') tecla(VK_TAB);
        else if (w[i] == 27) tecla(VK_ESCAPE);
        else tecla(0, w[i]);
    }
}

// ---------- Panel de rendimiento de la muñeca ----------
// Lo dibuja telemetria.py; el aviso para quitarlo es un archivo vacío, así que la elección se recuerda
static std::wstring telemetria(const wchar_t* archivo) {
    wchar_t w[MAX_PATH];
    GetModuleFileNameW(nullptr, w, MAX_PATH);
    std::wstring s = w;
    s = s.substr(0, s.rfind(L'\\'));
    return s.substr(0, s.rfind(L'\\')) + L"\\telemetria\\" + archivo;
}
static bool existe(const std::wstring& r) { return GetFileAttributesW(r.c_str()) != INVALID_FILE_ATTRIBUTES; }
static bool panel_puesto() { return !existe(telemetria(L"panel-oculto")); }
static bool panel_abierto() {  // telemetria.py crea este cerrojo mientras funciona
    HANDLE h = OpenMutexW(SYNCHRONIZE, FALSE, L"mivrchatlink-telemetria-8082");
    if (h) CloseHandle(h);
    return h != nullptr;
}
static bool poner_panel(bool si) {
    auto r = telemetria(L"panel-oculto");
    if (si) return DeleteFileW(r.c_str()) || !existe(r);
    HANDLE h = CreateFileW(r.c_str(), GENERIC_WRITE, 0, nullptr, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (h == INVALID_HANDLE_VALUE) return false;
    CloseHandle(h);
    return true;
}

// ---------- Imagen: monitor, puntero y barra de botones ----------
enum Accion { Cambiar, Menos, Mas, Teclado, Fijar, MonitorExtra, SoloVR, Panel };
struct Boton { Accion que; int indice; std::wstring texto; D2D1_RECT_F r; bool activo; };

class Imagen {
public:
    float W = 0, H = 0, HM = 0;  // ancho, alto total y alto de la parte del monitor
    std::vector<Boton> botones;
    ComPtr<ID3D11Texture2D> destino;
    int sobre = -1;
    std::wstring aviso;
    bool hay_panel = existe(telemetria(L"telemetria.py"));
    bool hay_virtual = false;  // controlador del monitor virtual instalado
    pantallas::Modo modo = pantallas::Normal;
    std::wstring virtual_es;   // nombre de Windows del monitor virtual encendido
    bool rehacer = false;  // el monitor ha cambiado o ha dejado de dar imagen: hay que volver a abrirlo

    void abrir(const std::vector<Monitor>& lista, int cual, bool fijado) {
        m = lista.at(cual);
        rehacer = false;
        sobre = -1;
        dup.Reset(); copia.Reset(); bmp.Reset(); bmp_copia.Reset(); ctx2d.Reset(); dev.Reset();
        ok(D3D11CreateDevice(m.tarjeta.Get(), D3D_DRIVER_TYPE_UNKNOWN, nullptr, D3D11_CREATE_DEVICE_BGRA_SUPPORT, nullptr, 0,
                             D3D11_SDK_VERSION, &dev, nullptr, &ctx), "D3D11");
        if (!d2d) {
            ok(D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED, IID_PPV_ARGS(&d2d)), "Direct2D");
            ok(DWriteCreateFactory(DWRITE_FACTORY_TYPE_SHARED, __uuidof(IDWriteFactory), (IUnknown**)dw.GetAddressOf()), "DirectWrite");
        }
        ComPtr<IDXGIDevice> dx;
        ComPtr<ID2D1Device> dd;
        ok(dev.As(&dx), "DXGI");
        ok(d2d->CreateDevice(dx.Get(), &dd), "Direct2D");
        ok(dd->CreateDeviceContext(D2D1_DEVICE_CONTEXT_OPTIONS_NONE, &ctx2d), "Direct2D");

        W = (float)std::min(m.ancho(), 2560);
        HM = std::round(W * m.alto() / m.ancho());
        barra = std::round(std::max(W, HM) * .05f);
        H = HM + barra * 1.35f;
        H = std::ceil(H);
        CD3D11_TEXTURE2D_DESC d(DXGI_FORMAT_B8G8R8A8_UNORM, (UINT)W, (UINT)H, 1, 1, D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE,
                                D3D11_USAGE_DEFAULT, 0, 1, 0, D3D11_RESOURCE_MISC_SHARED);
        ok(dev->CreateTexture2D(&d, nullptr, &destino), "Imagen");
        ComPtr<IDXGISurface> s;
        ok(destino.As(&s), "Superficie");
        auto p = D2D1::BitmapProperties1(D2D1_BITMAP_OPTIONS_TARGET | D2D1_BITMAP_OPTIONS_CANNOT_DRAW,
                                         D2D1::PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM, D2D1_ALPHA_MODE_PREMULTIPLIED), 96, 96);
        ok(ctx2d->CreateBitmapFromDxgiSurface(s.Get(), &p, &bmp), "Imagen");
        ctx2d->SetTarget(bmp.Get());
        ctx2d->SetTextAntialiasMode(D2D1_TEXT_ANTIALIAS_MODE_GRAYSCALE);
        ok(ctx2d->CreateSolidColorBrush(D2D1::ColorF(0xffffff), &pincel), "Color");
        colocar((int)lista.size(), cual, fijado, indice_virtual(lista));
    }

    int indice_virtual(const std::vector<Monitor>& lista) const {
        for (size_t i = 0; i < lista.size(); i++)
            if (!virtual_es.empty() && lista[i].nombre == virtual_es) return (int)i;
        return -1;
    }

    void crear_letra(float t) {
        letra.Reset();
        ok(dw->CreateTextFormat(L"Segoe UI", nullptr, DWRITE_FONT_WEIGHT_SEMI_BOLD, DWRITE_FONT_STYLE_NORMAL, DWRITE_FONT_STRETCH_NORMAL,
                                t, L"es", &letra), "Letra");
        letra->SetTextAlignment(DWRITE_TEXT_ALIGNMENT_CENTER);
        letra->SetParagraphAlignment(DWRITE_PARAGRAPH_ALIGNMENT_CENTER);
        letra->SetWordWrapping(DWRITE_WORD_WRAPPING_NO_WRAP);
    }

    void colocar(int cuantos, int cual, bool fijado, int virt = -1) {
        botones.clear();
        crear_letra(barra * .42f);
        for (int i = 0, n = 0; i < cuantos && i < 5; i++)
            botones.push_back({ Cambiar, i, i == virt ? L"Virtual" : cuantos > 1 ? L"Monitor " + std::to_wstring(++n) : L"Mi monitor", {}, i == cual });
        botones.push_back({ Menos, 0, L"\u2212", {}, false });
        botones.push_back({ Mas, 0, L"+", {}, false });
        botones.push_back({ Teclado, 0, L"Teclado", {}, false });
        botones.push_back({ Fijar, 0, fijado ? L"Quitar de la sala" : L"Fijar en la sala", {}, fijado });
        if (hay_panel) botones.push_back({ Panel, 0, panel_puesto() ? L"Quitar panel FPS" : L"Poner panel FPS", {}, false });
        if (hay_virtual) {
            botones.push_back({ MonitorExtra, 0, L"Monitor extra", {}, modo == pantallas::Extra });
            botones.push_back({ SoloVR, 0, L"Solo en VR", {}, modo == pantallas::SoloVirtual });
        }
        float hueco = barra * .2f, total = -hueco;
        std::vector<float> anchos;
        for (auto& b : botones) {
            ComPtr<IDWriteTextLayout> t;
            DWRITE_TEXT_METRICS tm{};
            ok(dw->CreateTextLayout(b.texto.c_str(), (UINT32)b.texto.size(), letra.Get(), 4000, barra, &t), "Texto");
            t->GetMetrics(&tm);
            anchos.push_back(std::max(barra * 1.1f, tm.width + barra * .7f));
            total += anchos.back() + hueco;
        }
        float k = std::min(1.f, W / total), x = (W - total * k) / 2, y = HM + barra * .25f;  // en monitores verticales, se encoge
        if (k < 1) crear_letra(barra * .42f * k);
        for (size_t i = 0; i < botones.size(); i++) {
            botones[i].r = { x, y, x + anchos[i] * k, y + barra };
            x += (anchos[i] + hueco) * k;
        }
    }

    int boton_en(float x, float y) const {  // coordenadas con el origen arriba
        for (size_t i = 0; i < botones.size(); i++) {
            auto& r = botones[i].r;
            if (x >= r.left && x < r.right && y >= r.top && y < r.bottom) return (int)i;
        }
        return -1;
    }

    bool capturando() const { return dup != nullptr; }
    void soltar() { dup.Reset(); }

    bool perdido() {
        dup.Reset();
        ok(dev->GetDeviceRemovedReason(), "La gr\u00e1fica se ha reiniciado");
        rehacer = true;
        return false;
    }

    // true si hay imagen nueva del monitor
    bool capturar(UINT espera) {
        if (!dup) {
            HRESULT hr = m.salida->DuplicateOutput(dev.Get(), &dup);
            if (FAILED(hr)) return perdido();  // pantalla de bloqueo o de permisos, monitor quitado…
        }
        DXGI_OUTDUPL_FRAME_INFO info{};
        ComPtr<IDXGIResource> r;
        HRESULT hr = dup->AcquireNextFrame(espera, &info, &r);
        if (hr == DXGI_ERROR_WAIT_TIMEOUT) return false;
        if (FAILED(hr)) return perdido();
        bool nueva = info.LastPresentTime.QuadPart != 0 || !copia;
        ComPtr<ID3D11Texture2D> t;
        if (nueva && r.As(&t) == S_OK) {
            D3D11_TEXTURE2D_DESC d;
            t->GetDesc(&d);
            if (!copia) crear_copia(d.Width, d.Height, d.Format);
            ctx->CopyResource(copia.Get(), t.Get());
        }
        dup->ReleaseFrame();
        return nueva;
    }

    void crear_copia(UINT w, UINT h, DXGI_FORMAT f) {
        CD3D11_TEXTURE2D_DESC d(f, w, h, 1, 1, D3D11_BIND_SHADER_RESOURCE | D3D11_BIND_RENDER_TARGET);
        ok(dev->CreateTexture2D(&d, nullptr, &copia), "Copia");
        ComPtr<IDXGISurface> s;
        ok(copia.As(&s), "Superficie");
        auto p = D2D1::BitmapProperties1(D2D1_BITMAP_OPTIONS_NONE, D2D1::PixelFormat(f, D2D1_ALPHA_MODE_IGNORE), 96, 96);
        ok(ctx2d->CreateBitmapFromDxgiSurface(s.Get(), &p, &bmp_copia), "Copia");
    }

    void dibujar(Punto cursor) {
        auto color = [&](UINT32 c, float a = 1) { pincel->SetColor(D2D1::ColorF(c, a)); return pincel.Get(); };
        ctx2d->BeginDraw();
        ctx2d->SetTransform(D2D1::Matrix3x2F::Identity());
        ctx2d->Clear(D2D1::ColorF(0, 0));
        if (bmp_copia) {
            auto t = bmp_copia->GetSize();
            D2D1::Matrix3x2F g = D2D1::Matrix3x2F::Identity();
            float w = t.width, h = t.height;
            if (m.giro == DXGI_MODE_ROTATION_ROTATE90) { g = { 0, 1, -1, 0, h, 0 }; std::swap(w, h); }
            else if (m.giro == DXGI_MODE_ROTATION_ROTATE180) g = { -1, 0, 0, -1, w, h };
            else if (m.giro == DXGI_MODE_ROTATION_ROTATE270) { g = { 0, -1, 1, 0, 0, w }; std::swap(w, h); }
            ctx2d->SetTransform(g * D2D1::Matrix3x2F::Scale(W / w, HM / h));
            ctx2d->DrawBitmap(bmp_copia.Get(), nullptr, 1, D2D1_INTERPOLATION_MODE_LINEAR);
            ctx2d->SetTransform(D2D1::Matrix3x2F::Identity());
        } else {
            ctx2d->FillRectangle({ 0, 0, W, HM }, color(0x10121e));
            texto(L"Sin imagen. \u00bfEst\u00e1 encendido el monitor?", { 0, 0, W, HM }, 0xa6adc8);
        }
        if (!aviso.empty()) {
            ctx2d->FillRectangle({ 0, 0, W, barra * 1.2f }, color(0x3a1420, .95f));
            texto(aviso, { 0, 0, W, barra * 1.2f }, 0xffb347);
        }
        ctx2d->DrawRectangle({ 1, 1, W - 1, HM - 1 }, color(0x6854f0, .8f), 3);
        if (cursor.x >= m.zona.left && cursor.x < m.zona.right && cursor.y >= m.zona.top && cursor.y < m.zona.bottom)
            flecha((cursor.x - m.zona.left) * W / m.ancho(), (cursor.y - m.zona.top) * HM / m.alto(), W / 1920);
        for (size_t i = 0; i < botones.size(); i++) {
            auto& b = botones[i];
            D2D1_ROUNDED_RECT r{ b.r, barra * .3f, barra * .3f };
            ctx2d->FillRoundedRectangle(r, color(b.activo ? 0x6854f0 : (int)i == sobre ? 0x3a3f66 : 0x1b1e31));
            ctx2d->DrawRoundedRectangle(r, color((int)i == sobre ? 0xffb347 : 0x343958), 2);
            texto(b.texto, b.r, 0xf2f4fc);
        }
        HRESULT hr = ctx2d->EndDraw();
        ok(hr, "Dibujo");  // si la gráfica se reinicia, se empieza de nuevo
        ctx->Flush();
    }

    // Solo para --prueba: un dibujo de relleno en lugar del escritorio real
    void relleno() {
        bool gira = m.giro == DXGI_MODE_ROTATION_ROTATE90 || m.giro == DXGI_MODE_ROTATION_ROTATE270;
        int w = gira ? m.alto() : m.ancho(), h = gira ? m.ancho() : m.alto();
        crear_copia(w, h, DXGI_FORMAT_B8G8R8A8_UNORM);
        std::vector<UINT32> p((size_t)w * h);
        for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++) p[(size_t)y * w + x] = (x / 120 + y / 120) % 2 ? 0xff28406e : 0xff1c2c50;
        ctx->UpdateSubresource(copia.Get(), 0, nullptr, p.data(), w * 4, 0);
    }

    std::vector<UINT32> leer() {
        D3D11_TEXTURE2D_DESC d;
        destino->GetDesc(&d);
        d.Usage = D3D11_USAGE_STAGING; d.BindFlags = 0; d.MiscFlags = 0; d.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
        ComPtr<ID3D11Texture2D> t;
        ok(dev->CreateTexture2D(&d, nullptr, &t), "Lectura");
        ctx->CopyResource(t.Get(), destino.Get());
        D3D11_MAPPED_SUBRESOURCE mp;
        ok(ctx->Map(t.Get(), 0, D3D11_MAP_READ, 0, &mp), "Lectura");
        std::vector<UINT32> v((size_t)d.Width * d.Height);
        for (UINT y = 0; y < d.Height; y++) memcpy(&v[(size_t)y * d.Width], (char*)mp.pData + (size_t)y * mp.RowPitch, d.Width * 4);
        ctx->Unmap(t.Get(), 0);
        return v;
    }

    Monitor m;

private:
    void texto(const std::wstring& t, D2D1_RECT_F r, UINT32 c) {
        pincel->SetColor(D2D1::ColorF(c));
        ctx2d->DrawText(t.c_str(), (UINT32)t.size(), letra.Get(), r, pincel.Get(), D2D1_DRAW_TEXT_OPTIONS_CLIP);
    }

    void flecha(float x, float y, float k) {
        static const D2D1_POINT_2F p[] = { { 0, 0 }, { 0, 27 }, { 6, 21 }, { 11, 31 }, { 15, 29 }, { 11, 20 }, { 19, 20 } };
        if (!puntero) {
            ComPtr<ID2D1GeometrySink> s;
            ok(d2d->CreatePathGeometry(&puntero), "Puntero");
            ok(puntero->Open(&s), "Puntero");
            s->BeginFigure(p[0], D2D1_FIGURE_BEGIN_FILLED);
            s->AddLines(p + 1, 6);
            s->EndFigure(D2D1_FIGURE_END_CLOSED);
            ok(s->Close(), "Puntero");
        }
        ctx2d->SetTransform(D2D1::Matrix3x2F::Scale(k * 1.3f, k * 1.3f) * D2D1::Matrix3x2F::Translation(x, y));
        pincel->SetColor(D2D1::ColorF(0xffffff));
        ctx2d->FillGeometry(puntero.Get(), pincel.Get());
        pincel->SetColor(D2D1::ColorF(0x111111));
        ctx2d->DrawGeometry(puntero.Get(), pincel.Get(), 2);
        ctx2d->SetTransform(D2D1::Matrix3x2F::Identity());
    }

    float barra = 0;
    ComPtr<ID3D11Device> dev;
    ComPtr<ID3D11DeviceContext> ctx;
    ComPtr<IDXGIOutputDuplication> dup;
    ComPtr<ID3D11Texture2D> copia;
    ComPtr<ID2D1Factory1> d2d;
    ComPtr<ID2D1DeviceContext> ctx2d;
    ComPtr<ID2D1Bitmap1> bmp, bmp_copia;
    ComPtr<ID2D1SolidColorBrush> pincel;
    ComPtr<ID2D1PathGeometry> puntero;
    ComPtr<IDWriteFactory> dw;
    ComPtr<IDWriteTextFormat> letra;
};

// ---------- SteamVR ----------
static std::string carpeta() {
    wchar_t w[MAX_PATH];
    GetModuleFileNameW(nullptr, w, MAX_PATH);
    *wcsrchr(w, L'\\') = 0;
    char s[MAX_PATH * 3];
    WideCharToMultiByte(CP_UTF8, 0, w, -1, s, sizeof s, nullptr, nullptr);
    return s;
}

static bool abierto(const wchar_t* programa) {
    HANDLE s = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (s == INVALID_HANDLE_VALUE) return true;
    PROCESSENTRY32W p{ sizeof p };
    bool si = false;
    for (BOOL b = Process32FirstW(s, &p); b && !si; b = Process32NextW(s, &p)) si = !_wcsicmp(p.szExeFile, programa);
    CloseHandle(s);
    return si;
}

static bool steamvr_abierto() { return abierto(L"vrserver.exe"); }

static bool conectar() {
    // Si aún falta vrmonitor, conectar ahora lo abriría a nombre de este programa
    if (!steamvr_abierto() || !abierto(L"vrmonitor.exe")) return false;
    vr::EVRInitError e;
    vr::VR_Init(&e, vr::VRApplication_Background);  // así nunca arranca SteamVR por su cuenta
    if (e) return false;
    vr::VR_Shutdown();
    if (!steamvr_abierto()) return false;
    vr::VR_Init(&e, vr::VRApplication_Overlay);
    return !e;
}

static void vrok(vr::EVROverlayError e, const char* que) {
    if (e) throw std::runtime_error(std::string(que) + ": " + vr::VROverlay()->GetOverlayErrorNameFromEnum(e));
}

// Botón del láser: se suelta siempre, también si algo falla a medio arrastre
struct Raton {
    DWORD pulsado = 0;  // orden que lo suelta
    Punto antes{};
    bool movido = false;
    void mover(Punto p, DWORD extra = 0) { raton(antes = p, extra); movido = true; }
    void soltar() {
        if (pulsado) raton(antes, pulsado);
        pulsado = 0;
    }
    ~Raton() { soltar(); }
};

// Lo que has pedido. Solo se vuelve a poner si SteamVR se reinicia y regresa enseguida
static pantallas::Modo pedido = pantallas::Normal;
static Reloj::time_point cerrado{};
static pantallas::Guardian& guardian() { static pantallas::Guardian g; return g; }

// Al acabar la sesión, por lo que sea, vuelven los monitores de la mesa
struct Devolver { ~Devolver() { if (pedido != pantallas::Normal) guardian().normal(); } };

static void sesion() {
    Devolver devolver;
    auto* o = vr::VROverlay();
    vr::VROverlayHandle_t panel, mini, sala;
    vrok(o->CreateDashboardOverlay("aikest.escritorio", "Aikest: mi escritorio", &panel, &mini), "Panel");
    vrok(o->CreateOverlay("aikest.escritorio.sala", "Aikest: escritorio en la sala", &sala), "Panel de la sala");
    o->SetOverlayFromFile(mini, (carpeta() + "\\icono.png").c_str());

    ComPtr<IDXGIFactory1> fabrica;
    auto lista = monitores(&fabrica);
    if (lista.empty()) throw std::runtime_error("No hay monitores");
    int cual = 0;
    for (size_t i = 0; i < lista.size(); i++)
        if (lista[i].zona.left == 0 && lista[i].zona.top == 0) cual = (int)i;  // el principal
    float metros = 2.4f;
    bool fijado = false;
    Imagen img;

    auto medir = [&] {  // «metros» es el lado largo, para que un monitor vertical no salga gigante
        for (auto h : { panel, sala }) o->SetOverlayWidthInMeters(h, img.H > img.W ? metros * img.W / img.H : metros);
    };
    auto preparar = [&] {
        img.abrir(lista, cual, fijado);
        vr::HmdVector2_t escala{ { img.W, img.H } };
        for (auto h : { panel, sala }) {
            o->SetOverlayInputMethod(h, vr::VROverlayInputMethod_Mouse);
            o->SetOverlayMouseScale(h, &escala);
            o->SetOverlayFlag(h, vr::VROverlayFlags_SendVRDiscreteScrollEvents, true);
            o->SetOverlayFlag(h, vr::VROverlayFlags_IsPremultiplied, true);
        }
        medir();
        o->SetOverlayCurvature(sala, .1f);
    };
    // Vuelve a mirar qué monitores hay; false si Windows aún no ha terminado de cambiarlos
    auto actualizar = [&](std::wstring ver) {
        auto otra = monitores(&fabrica);
        if (otra.empty()) { img.rehacer = true; return false; }
        lista = otra;
        img.virtual_es = pantallas::nombre_virtual();
        cual = 0;
        for (size_t i = 0; i < lista.size(); i++)
            if (lista[i].zona.left == 0 && lista[i].zona.top == 0) cual = (int)i;
        for (size_t i = 0; i < lista.size(); i++)
            if (lista[i].nombre == ver) cual = (int)i;
        preparar();
        return true;
    };
    pantallas::Vigia vigia;
    pantallas::Insistir insistir;
    auto cambiar_modo = [&](pantallas::Modo nuevo, bool a_mano = true) {
        bool bien = false;
        img.aviso.clear();
        if (nuevo != pantallas::Normal) {
            if (!guardian().arrancar()) img.aviso = L"No se puede: otro programa usa Ctrl+Alt+Inicio, la tecla de emergencia";
            else {
                pedido = nuevo;  // antes de tocar nada, para que un fallo a medias también se deshaga
                if (a_mano) guardian().permitir();
                bien = pantallas::poner(nuevo) && !guardian().piden_normal();  // la tecla pudo pulsarse mientras tanto
                if (!bien) img.aviso = L"Windows no ha podido cambiar los monitores";
            }
        }
        if (!bien) {
            pedido = pantallas::Normal;
            if (!guardian().normal() && img.aviso.empty()) img.aviso = L"Recuperando los monitores de la mesa\u2026";
        } else if (a_mano) vigia.empezar(pantallas::conectados(), Reloj::now());
        img.modo = pedido;
        Sleep(500);  // Windows recoloca las ventanas
        vr::VREvent_t e;  // los clics hechos mientras tanto apuntaban a la barra anterior
        for (auto h : { panel, sala })
            while (o->PollNextOverlayEvent(h, &e, sizeof e)) {}
        actualizar(pedido == pantallas::Normal ? L"" : pantallas::nombre_virtual());
    };
    img.hay_virtual = pantallas::instalado();
    img.virtual_es = pantallas::nombre_virtual();
    preparar();
    auto antes = pedido;
    pedido = pantallas::Normal;
    if (img.hay_virtual && antes != pantallas::Normal && Reloj::now() - cerrado < std::chrono::seconds(90)) cambiar_modo(antes);
    printf("Escritorio listo: abre el men\u00fa de SteamVR y elige el icono de Aikest.\n");

    bool pendiente = true;
    Raton rat;

    auto accion = [&](const Boton b, vr::VROverlayHandle_t desde) {
        switch (b.que) {
        case Cambiar: lista = monitores(&fabrica); cual = std::min(b.indice, (int)lista.size() - 1); if (cual < 0) throw std::runtime_error("No hay monitores"); preparar(); break;
        case Menos: case Mas:
            metros = std::clamp(metros * (b.que == Mas ? 1.15f : 1 / 1.15f), .8f, 5.f);
            medir();
            break;
        case Panel:
            if (!panel_abierto()) img.aviso = L"El panel no está abierto. Abre Jugar.bat para ver cómo tenerlo";
            else if (!poner_panel(!panel_puesto())) img.aviso = L"No se ha podido cambiar el panel";
            img.colocar((int)lista.size(), cual, fijado, img.indice_virtual(lista));
            break;
        case MonitorExtra: rat.soltar(); cambiar_modo(img.modo == pantallas::Extra ? pantallas::Normal : pantallas::Extra); break;
        case SoloVR: rat.soltar(); cambiar_modo(img.modo == pantallas::SoloVirtual ? pantallas::Normal : pantallas::SoloVirtual); break;
        case Teclado:
            o->ShowKeyboardForOverlay(desde, vr::k_EGamepadTextInputModeNormal, vr::k_EGamepadTextInputLineModeSingleLine,
                                      vr::KeyboardFlag_Minimal, "Escribir en Windows", 256, "", 0);
            break;
        case Fijar:
            fijado = !fijado;
            if (fijado) {
                vr::TrackedDevicePose_t p[1];
                vr::VRSystem()->GetDeviceToAbsoluteTrackingPose(vr::TrackingUniverseStanding, 0, p, 1);
                auto& m = p[0].mDeviceToAbsoluteTracking.m;
                float ang = std::atan2(m[0][2], m[2][2]), s = std::sin(ang), c = std::cos(ang), d = 2.2f;  // delante de ti, recto
                float alto = img.H > img.W ? metros : metros * img.H / img.W;
                vr::HmdMatrix34_t t{ { { c, 0, s, m[0][3] - s * d }, { 0, 1, 0, std::max(m[1][3], alto / 2 + .15f) }, { -s, 0, c, m[2][3] - c * d } } };
                o->SetOverlayTransformAbsolute(sala, vr::TrackingUniverseStanding, &t);
                o->ShowOverlay(sala);
            } else o->HideOverlay(sala);
            img.colocar((int)lista.size(), cual, fijado, img.indice_virtual(lista));
            break;
        }
        pendiente = true;
    };

    auto evento = [&](const vr::VREvent_t& e, vr::VROverlayHandle_t desde) {
        auto boton = [&](bool abajo) -> DWORD {
            switch (e.data.mouse.button) {
            case vr::VRMouseButton_Right: return abajo ? MOUSEEVENTF_RIGHTDOWN : MOUSEEVENTF_RIGHTUP;
            case vr::VRMouseButton_Middle: return abajo ? MOUSEEVENTF_MIDDLEDOWN : MOUSEEVENTF_MIDDLEUP;
            default: return abajo ? MOUSEEVENTF_LEFTDOWN : MOUSEEVENTF_LEFTUP;
            }
        };
        float x = e.data.mouse.x, y = img.H - e.data.mouse.y;
        switch (e.eventType) {
        case vr::VREvent_MouseMove: {
            int b = rat.pulsado ? -1 : img.boton_en(x, y);
            if (b != img.sobre) { img.sobre = b; pendiente = true; }
            if (y < img.HM || rat.pulsado) rat.mover(a_escritorio(x, img.H - y, img.W, img.H, img.HM, img.m.zona));
            break;
        }
        case vr::VREvent_MouseButtonDown:
            if (y < img.HM) {
                rat.soltar();
                rat.mover(a_escritorio(x, img.H - y, img.W, img.H, img.HM, img.m.zona), boton(true));
                rat.pulsado = boton(false);
            } else if (int b = img.boton_en(x, y); b >= 0) { img.aviso.clear(); accion(img.botones[b], desde); }
            break;
        case vr::VREvent_MouseButtonUp: rat.soltar(); break;
        case vr::VREvent_ScrollDiscrete:
        case vr::VREvent_ScrollSmooth:
            if (rat.movido) raton(rat.antes, MOUSEEVENTF_WHEEL, (int)(e.data.scroll.ydelta * WHEEL_DELTA));
            break;
        case vr::VREvent_KeyboardCharInput: escribir(e.data.keyboard.cNewInput, sizeof e.data.keyboard.cNewInput); break;
        case vr::VREvent_OverlayHidden: case vr::VREvent_FocusLeave: rat.soltar(); break;
        }
    };

    Punto cursor{};
    bool se_veia = false;
    auto revision = Reloj::now();
    for (;;) {
        auto inicio = Reloj::now();
        bool toca = inicio - revision > std::chrono::seconds(2);
        if (toca) {
            revision = inicio;
            if (!steamvr_abierto()) return;  // cerrado sin avisar
            if (pedido != pantallas::Normal) {
                auto orden = guardian().piden_normal() || !guardian().arrancar() ? pantallas::Vigia::Volver
                    : vigia.revisar(pedido, pantallas::conectados(), pantallas::cumple(pedido), Reloj::now());
                if (orden != pantallas::Vigia::Nada) {
                    rat.soltar();
                    cambiar_modo(orden == pantallas::Vigia::Volver ? pantallas::Normal : pedido, false);
                    pendiente = true;
                }
            } else if (img.hay_virtual && !guardian().vivo()) insistir.paso();  // Windows lo ha encendido solo, o quedó a medias
        }
        vr::VREvent_t e;
        while (vr::VRSystem()->PollNextEvent(&e, sizeof e))
            if (e.eventType == vr::VREvent_Quit) {
                rat.soltar();
                vr::VRSystem()->AcknowledgeQuit_Exiting();
                return;
            }
        for (auto h : { panel, sala })
            while (o->PollNextOverlayEvent(h, &e, sizeof e)) evento(e, h);
        if (!o->IsDashboardVisible()) rat.soltar();  // sin menú no hay láser

        bool se_ve = o->IsOverlayVisible(panel);
        if (se_ve != se_veia) { se_veia = se_ve; pendiente = true; }
        if (!se_ve && !fijado) {  // nadie mira: ni captura ni gasta gráfica
            rat.soltar();
            if (img.capturando()) img.soltar();
            pendiente = true;
            Sleep(100);
            continue;
        }
        if (img.rehacer || (toca && !fabrica->IsCurrent())) {  // resolución, giro o monitores distintos
            rat.soltar();
            if (img.rehacer) Sleep(150);
            img.hay_virtual = pantallas::instalado();
            if (!actualizar(img.m.nombre)) { Sleep(500); continue; }
            pendiente = true;
        }
        bool nueva = img.capturar(20);
        POINT p{};
        GetCursorPos(&p);
        if (p.x != cursor.x || p.y != cursor.y) { cursor = { p.x, p.y }; pendiente = true; }
        if (nueva || pendiente) {
            img.dibujar(cursor);
            vr::Texture_t t{ img.destino.Get(), vr::TextureType_DirectX, vr::ColorSpace_Gamma };
            if (se_ve) vrok(o->SetOverlayTexture(panel, &t), "SteamVR no acepta la imagen");
            if (fijado) vrok(o->SetOverlayTexture(sala, &t), "SteamVR no acepta la imagen");
            pendiente = false;
        }
        std::this_thread::sleep_until(inicio + std::chrono::milliseconds(22));  // unas 45 imágenes por segundo, para no quitar FPS al juego
    }
}

// ---------- Comprobaciones sin visor ----------
static void guardar(Imagen& img, const wchar_t* ruta) {
    auto v = img.leer();
    ComPtr<IWICImagingFactory> f;
    ok(CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f)), "WIC");
    ComPtr<IWICStream> s;
    ComPtr<IWICBitmapEncoder> c;
    ComPtr<IWICBitmapFrameEncode> m;
    ok(f->CreateStream(&s), "PNG");
    ok(s->InitializeFromFilename(ruta, GENERIC_WRITE), "PNG");
    ok(f->CreateEncoder(GUID_ContainerFormatPng, nullptr, &c), "PNG");
    ok(c->Initialize(s.Get(), WICBitmapEncoderNoCache), "PNG");
    ok(c->CreateNewFrame(&m, nullptr), "PNG");
    ok(m->Initialize(nullptr), "PNG");
    ok(m->SetSize((UINT)img.W, (UINT)img.H), "PNG");
    WICPixelFormatGUID g = GUID_WICPixelFormat32bppBGRA;
    ok(m->SetPixelFormat(&g), "PNG");
    ok(m->WritePixels((UINT)img.H, (UINT)img.W * 4, (UINT)v.size() * 4, (BYTE*)v.data()), "PNG");
    ok(m->Commit(), "PNG");
    ok(c->Commit(), "PNG");
}

// Diferencia media (0-255) entre lo dibujado y lo que ve Windows; todo en memoria
static double diferencia(const Imagen& img, const std::vector<UINT32>& v, bool del_reves) {
    HDC pantalla = GetDC(nullptr), dc = CreateCompatibleDC(pantalla);
    int w = (int)img.W, h = (int)img.HM;
    BITMAPINFO bi{};
    bi.bmiHeader = { sizeof(BITMAPINFOHEADER), w, -h, 1, 32, BI_RGB };
    void* bits = nullptr;
    HBITMAP b = CreateDIBSection(pantalla, &bi, DIB_RGB_COLORS, &bits, nullptr, 0);
    HGDIOBJ viejo = SelectObject(dc, b);
    SetStretchBltMode(dc, HALFTONE);
    StretchBlt(dc, 0, 0, w, h, pantalla, img.m.zona.left, img.m.zona.top, img.m.ancho(), img.m.alto(), SRCCOPY);
    GdiFlush();
    double suma = 0;
    size_t n = 0;
    for (int y = 10; y < h - 10; y += 7)
        for (int x = 10; x < w - 10; x += 7, n++) {
            int xx = del_reves ? w - 1 - x : x, yy = del_reves ? h - 1 - y : y;
            suma += std::abs((int)((v[(size_t)yy * w + xx] >> 8) & 255) - (int)((((UINT32*)bits)[(size_t)y * w + x] >> 8) & 255));
        }
    SelectObject(dc, viejo); DeleteObject(b); DeleteDC(dc); ReleaseDC(nullptr, pantalla);
    return suma / n;
}

static int prueba(const wchar_t* ruta) {
    int fallos = 0;
    auto igual = [&](const char* que, Punto a, Punto b) {
        bool bien = std::abs(a.x - b.x) <= 1 && std::abs(a.y - b.y) <= 1;
        printf("%s %s: %ld,%ld\n", bien ? "bien" : "MAL ", que, a.x, a.y);
        fallos += !bien;
    };
    RECT z{ -1920, 100, 0, 1180 };  // un monitor a la izquierda del principal
    igual("esquina superior izquierda", a_escritorio(0, 1200, 1920, 1200, 1080, z), { -1920, 100 });
    igual("centro", a_escritorio(960, 660, 1920, 1200, 1080, z), { -960, 640 });
    igual("fuera por abajo", a_escritorio(960, 0, 1920, 1200, 1080, z), { -960, 1179 });
    igual("inicio del escritorio", normaliza({ -1920, 0 }, -1920, 0, 5360, 1440), { 0, 0 });
    igual("final del escritorio", normaliza({ 3439, 1439 }, -1920, 0, 5360, 1440), { 65535, 65535 });

    // Pantallas: se pregunta a Windows si aceptaría los cambios, sin aplicar ninguno
    auto rutas = pantallas::leer(QDC_ONLY_ACTIVE_PATHS);
    auto comprobar = [&](const char* que, bool bien) { printf("%s %s\n", bien ? "bien" : "MAL ", que); fallos += !bien; };
    comprobar("leer los monitores activos", !rutas.p.empty());
    comprobar("Windows acepta la configuraci\u00f3n le\u00edda", pantallas::aplicar(pantallas::filtrar(rutas, [](auto&) { return true; }), SDC_VALIDATE));
    comprobar("Windows puede recuperar la guardada", !SetDisplayConfig(0, nullptr, 0, nullptr, SDC_VALIDATE | SDC_USE_DATABASE_CURRENT));
    for (size_t i = 0; i < rutas.p.size(); i++) {
        auto& t = rutas.p[i].targetInfo;
        auto una = pantallas::filtrar(rutas, [&](auto& p) { return p.targetInfo.id == t.id && !memcmp(&p.targetInfo.adapterId, &t.adapterId, sizeof t.adapterId); });
        comprobar("Windows acepta dejar un solo monitor", una.p.size() == 1 && pantallas::aplicar(una, SDC_VALIDATE));
    }
    {
        using V = pantallas::Vigia;
        using namespace std::chrono_literals;
        auto t = Reloj::now();
        const auto solo = pantallas::SoloVirtual;
        V v;
        v.empezar(2, t);
        comprobar("apagar el primero: se corrige", v.revisar(solo, 1, false, t + 5s) == V::Repetir);
        comprobar("apagar el segundo: sin cambios", v.revisar(solo, 0, true, t + 9s) == V::Nada);
        comprobar("encender uno durante la espera: espera", v.revisar(solo, 1, true, t + 12s) == V::Nada);
        comprobar("y al acabar la espera, vuelve", v.revisar(solo, 1, true, t + 17s) == V::Volver);
        v.empezar(2, t);
        comprobar("cambio hecho desde Windows: se respeta", v.revisar(solo, 2, false, t + 30s) == V::Volver);
        comprobar("si Windows no contesta, no se hace nada", v.revisar(solo, -1, true, t + 31s) == V::Nada);
        v.empezar(9, t);
        int n = 0;
        for (int i = 0; i < 8; i++) n += v.revisar(solo, 8 - i, false, t + std::chrono::seconds(20 + i)) == V::Repetir;
        comprobar("no insiste sin fin", n == 4);
        pantallas::Insistir r;
        n = 0;
        for (int i = 0; i < 10; i++) n += r.toca(pantallas::Mezcla);
        comprobar("si solo sobra el virtual, tres intentos", n == 3 && r.rendido(pantallas::Mezcla));
        for (int i = 0; i < 10; i++) n += r.toca(pantallas::SoloElVirtual) + r.toca(pantallas::Desconocido);
        comprobar("a oscuras, insiste siempre", n == 23);
        comprobar("con la mesa bien, no toca nada", !r.toca(pantallas::Mesa) && r.toca(pantallas::SoloElVirtual));
    }
    if (existe(telemetria(L"telemetria.py"))) {
        bool antes = panel_puesto();
        comprobar("quitar el panel", poner_panel(false) && !panel_puesto() && poner_panel(false));
        comprobar("poner el panel", poner_panel(true) && panel_puesto() && poner_panel(true));
        poner_panel(antes);
    }
    printf("monitor virtual: %s\n", pantallas::instalado() ? "instalado" : "no instalado");

    auto lista = monitores();
    for (size_t i = 0; i < lista.size(); i++) {
        Imagen img;
        img.abrir(lista, (int)i, false);
        // Captura real: solo se cuentan imágenes y tiempos, no se guarda nada
        int nuevas = 0;
        double ms = 0;
        for (auto fin = Reloj::now() + std::chrono::seconds(3); Reloj::now() < fin;) {
            if (!img.capturar(20)) continue;
            auto t = Reloj::now();
            img.dibujar({ -99999, 0 });
            ms += std::chrono::duration<double, std::milli>(Reloj::now() - t).count();
            nuevas++;
        }
        auto v = img.leer();
        double recto = diferencia(img, v, false), reves = diferencia(img, v, true);
        printf("%s orientaci\u00f3n: diferencia %.1f del derecho, %.1f del rev\u00e9s\n", recto < 8 && recto <= reves ? "bien" : "MAL ", recto, reves);
        fallos += !(recto < 8 && recto <= reves);
        size_t vivos = 0;
        for (size_t k = 0; k < (size_t)(img.W * img.HM); k += 97) vivos += (v[k] & 0xffffff) != 0;
        printf("monitor %zu: %dx%d giro %d, %d im\u00e1genes en 3 s, %.2f ms cada una, con contenido: %s\n", i + 1, lista[i].ancho(), lista[i].alto(),
               (int)lista[i].giro, nuevas, nuevas ? ms / nuevas : 0, vivos ? "s\u00ed" : "no");
        for (auto& b : img.botones) {
            bool dentro = b.r.left >= 0 && b.r.right <= img.W && b.r.bottom <= img.H;
            if (!dentro || img.boton_en((b.r.left + b.r.right) / 2, (b.r.top + b.r.bottom) / 2) != &b - img.botones.data()) { fallos++; printf("MAL  bot\u00f3n %ls\n", b.texto.c_str()); }
        }
        for (int cuantos : { 1, 3, 5 }) {
            img.hay_virtual = cuantos > 1;
            img.colocar(cuantos, 0, true, cuantos > 1 ? cuantos - 1 : -1);
            if (img.botones.front().r.left < 0 || img.botones.back().r.right > img.W + 1 || (int)img.botones.size() != cuantos + 4 + 2 * img.hay_virtual + img.hay_panel) { fallos++; printf("MAL  barra con %d monitores\n", cuantos); }
        }
        img.perdido();
        bool pide = img.rehacer;
        img.abrir(lista, (int)i, false);
        // Con la pantalla en movimiento, la foto de Windows y la nuestra no son del mismo instante: varios intentos
        double d2 = 999;
        for (int j = 0; j < 6 && d2 >= 8; j++) {
            for (int k = 0; k < 10 && !img.capturar(100); k++) {}
            img.dibujar({ -99999, 0 });
            double d = diferencia(img, img.leer(), false);
            if (j) printf("     intento %d: %.1f\n", j + 1, d);
            d2 = std::min(d2, d);
        }
        printf("%s recuperaci\u00f3n tras perder el monitor: diferencia %.1f\n", pide && d2 < 8 ? "bien" : "MAL ", d2);
        fallos += !(pide && d2 < 8);
        if (i + 1 == lista.size()) {
            Imagen f;
            f.hay_virtual = true;
            f.abrir(lista, (int)i, true);
            f.relleno();
            f.sobre = (int)f.botones.size() - 2;
            f.dibujar({ lista[i].zona.left + 300, lista[i].zona.top + 300 });
            guardar(f, ruta);
        }
    }
    printf(fallos ? "FALLOS: %d\n" : "TODO CORRECTO\n", fallos);
    return fallos;
}

// Con el controlador instalado: recorre los modos de verdad. Cada paso deja los monitores en negro unos segundos
static int ciclo(const std::wstring& fin_como) {
    using namespace pantallas;
    int fallos = 0;
    auto ve = [&](const char* que, bool bien) { printf("%s %s\n", bien ? "bien" : "MAL ", que); fflush(stdout); fallos += !bien; };
    auto imagen = [&] {  // el monitor virtual da imagen de verdad
        auto lista = monitores();
        auto nombre = nombre_virtual();
        for (size_t i = 0; i < lista.size(); i++) {
            if (lista[i].nombre != nombre) continue;
            Imagen img;
            img.abrir(lista, (int)i, false);
            for (int k = 0; k < 20; k++)
                if (img.capturar(100)) {
                    img.dibujar({ -99999, 0 });
                    auto v = img.leer();
                    size_t vivos = 0;
                    for (size_t j = 0; j < (size_t)(img.W * img.HM); j += 97) vivos += (v[j] & 0xffffff) != 0;
                    printf("     virtual %dx%d en %ld,%ld, con contenido: %s\n", lista[i].ancho(), lista[i].alto(), lista[i].zona.left, lista[i].zona.top, vivos ? "s\u00ed" : "no");
                    return vivos > 0;
                }
        }
        return false;
    };
    struct Fin { ~Fin() { guardian().normal(); } } fin;
    ve("controlador reconocido", instalado());
    ve("limpieza inicial: solo la mesa", recuperar() && nombre_virtual().empty());
    ve("guardi\u00e1n en marcha", guardian().arrancar());
    if (fallos) return fallos;
    guardian().permitir();
    if (!fin_como.empty()) {
        ve("solo en VR", poner(SoloVirtual));
        for (int i = 0; fin_como == L"esperar" && i < 80; i++, Sleep(100))
            if (estado() == Mesa) { printf("     me los han devuelto desde fuera\n"); return fallos; }
        printf("     me cierro de golpe\n"); fflush(stdout);
        TerminateProcess(GetCurrentProcess(), 99);
    }
    ve("monitor extra", poner(Extra) && estado() == Mezcla);
    Sleep(1000);
    ve("el extra da imagen", imagen());
    ve("solo en VR", poner(SoloVirtual) && estado() == SoloElVirtual);
    Sleep(1000);
    ve("solo en VR da imagen", imagen());
    ve("monitores de la mesa conectados", conectados() > 0);
    ve("sigue igual", cumple(SoloVirtual));
    ve("de solo en VR a extra", poner(Extra) && estado() == Mezcla);
    ve("vuelta a lo normal", guardian().normal() && estado() == Mesa);
    printf(fallos ? "FALLOS: %d\n" : "TODO CORRECTO\n", fallos);
    return fallos;
}

int wmain(int n, wchar_t** a) {
    SetConsoleOutputCP(CP_UTF8);
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    CoInitializeEx(nullptr, COINIT_MULTITHREADED);
    try {
        if (n == 3 && !wcscmp(a[1], L"--prueba")) return prueba(a[2]);
        if (n == 3 && !wcscmp(a[1], L"--guardian")) return pantallas::vigilar(wcstoul(a[2], nullptr, 10));
        if (n >= 2 && !wcscmp(a[1], L"--ciclo")) return ciclo(n == 3 ? a[2] : L"");
        if (n == 2 && !wcscmp(a[1], L"--recuperar")) return pantallas::recuperar_ya();
        CreateMutexW(nullptr, FALSE, L"aikest-escritorio-vr");
        if (GetLastError() == ERROR_ALREADY_EXISTS) { printf("El escritorio de Aikest ya est\u00e1 abierto.\n"); return 1; }
    } catch (const std::exception& e) { printf("%s\n", e.what()); return 1; }
    SetPriorityClass(GetCurrentProcess(), BELOW_NORMAL_PRIORITY_CLASS);
    printf("Escritorio de Aikest. Esperando a SteamVR\u2026\n");
    std::string aviso;
    pantallas::Insistir insistir;
    for (;;) {
        if (!guardian().vivo() && pantallas::instalado()) insistir.paso();  // por si la última vez acabó mal
        if (conectar()) {
            try { sesion(); aviso.clear(); cerrado = Reloj::now(); printf("SteamVR se ha cerrado. Esperando a que vuelva\u2026\n"); }
            catch (const std::exception& e) {
                pedido = pantallas::Normal;  // tras un fallo no se repite solo
                if (aviso != e.what()) printf("%s\n", (aviso = e.what()).c_str());
            }
            vr::VR_Shutdown();
            for (int i = 0; aviso.empty() && steamvr_abierto() && i < 60; i++) Sleep(500);  // que termine de cerrarse
        }
        Sleep(3000);
    }
}
