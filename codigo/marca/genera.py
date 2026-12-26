"""Genera el logotipo de Aikest (SVG) y sus tamaños. Uso: uv run --with pillow --with resvg_py marca/genera.py"""
from pathlib import Path

import resvg_py
from PIL import Image
AQUI = Path(__file__).resolve().parent

DEFS = '''<defs>
<linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3a1466"/><stop offset="1" stop-color="#0e0a20"/></linearGradient>
<linearGradient id="b" gradientUnits="userSpaceOnUse" x1="90" y1="450" x2="440" y2="130"><stop offset="0" stop-color="#8a3dff"/><stop offset=".5" stop-color="#e0349b"/><stop offset="1" stop-color="#ff4a5e"/></linearGradient>
<linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#d9d4ff"/></linearGradient>
<linearGradient id="c" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#ff7a3d"/><stop offset="1" stop-color="#ffd76b"/></linearGradient>
</defs>'''

# Mascota por detrás: cuerpo enroscado, cabeza asomada y patita sobre la A
N = "#120c2c"  # contorno
CUERPO = "M404 214 C468 300 430 446 262 450 C130 452 56 350 86 270 C106 212 146 200 198 222"
RODEA = f'''<path d="{CUERPO}" fill="none" stroke="{N}" stroke-width="58"/>
<path d="{CUERPO}" fill="none" stroke="url(#b)" stroke-width="38"/>'''
_OREJAS = "M330 176 L306 150 L344 150 Z M462 176 L500 146 L458 146 Z"
_CUERNOS = "M352 136 C336 120 334 98 346 78 C352 98 366 108 384 112 Z M440 136 C456 120 460 98 448 78 C442 98 428 108 410 112 Z"
_ALAS = "M440 262 C462 236 482 232 504 236 C496 250 496 262 502 276 C488 272 480 276 474 288 C464 280 452 280 442 288 Z"
DETRAS = f'''<path d="{_ALAS}" fill="#a12bd6" stroke="{N}" stroke-width="10" stroke-linejoin="round"/>''' + RODEA + f'''
<path d="{_OREJAS}" fill="#ff4a5e" stroke="{N}" stroke-width="22" stroke-linejoin="round" paint-order="stroke"/>
<path d="{_CUERNOS}" fill="url(#c)" stroke="{N}" stroke-width="20" stroke-linejoin="round" paint-order="stroke"/>
<ellipse cx="396" cy="184" rx="84" ry="74" fill="{N}"/><ellipse cx="396" cy="184" rx="74" ry="64" fill="#ff4a5e"/>
<path d="{_OREJAS}" fill="#ff4a5e" stroke="#ff4a5e" stroke-width="4" stroke-linejoin="round"/>
<path d="M354 152 L384 163 M442 152 L412 163" stroke="{N}" stroke-width="8" stroke-linecap="round"/>
<ellipse cx="373" cy="188" rx="17" ry="20" fill="#fff"/><ellipse cx="425" cy="188" rx="17" ry="20" fill="#fff"/>
<ellipse cx="377" cy="190" rx="10" ry="14" fill="{N}"/><ellipse cx="421" cy="190" rx="10" ry="14" fill="{N}"/><circle cx="380" cy="184" r="4" fill="#fff"/><circle cx="424" cy="184" r="4" fill="#fff"/>
<ellipse cx="348" cy="214" rx="11" ry="7" fill="#ff9aa6"/><ellipse cx="448" cy="214" rx="11" ry="7" fill="#ff9aa6"/>
<path d="M380 216 Q400 236 424 212" fill="none" stroke="{N}" stroke-width="6" stroke-linecap="round"/>
<path d="M408 225 L420 218 L418 235 Z" fill="#fff" stroke="{N}" stroke-width="3" stroke-linejoin="round"/>'''
A = '''<path d="M212 118 C178 112 160 84 166 48 C184 74 204 82 234 88 Z M300 118 C334 112 352 84 346 48 C328 74 308 82 278 88 Z" fill="url(#c)" stroke="#120c2c" stroke-width="10" stroke-linejoin="round" paint-order="stroke"/>
<path d="M150 402 L256 122 L362 402 M192 318 L320 318" fill="none" stroke="#120c2c" stroke-width="86" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M150 402 L256 122 L362 402 M192 318 L320 318" fill="none" stroke="url(#a)" stroke-width="62" stroke-linecap="round" stroke-linejoin="round"/>'''
# La cola vuelve por delante de la pata izquierda: es lo que hace que «rodee» la A
PUNTA = "M204 178 L248 232 L180 254 Q198 224 204 178 Z"
_COLA = f'''<clipPath id="k"><rect x="90" y="150" width="200" height="126"/></clipPath>
<g clip-path="url(#k)">{RODEA}</g>
<path d="{PUNTA}" fill="url(#c)" stroke="{N}" stroke-width="22" stroke-linejoin="round" paint-order="stroke"/>
<path d="{PUNTA}" fill="url(#c)" stroke="url(#c)" stroke-width="6" stroke-linejoin="round"/>'''
DELANTE = _COLA + f'<ellipse cx="332" cy="254" rx="27" ry="21" fill="#ff4a5e" stroke="{N}" stroke-width="10"/>'


def svg(fondo=True, escala=.9, mini=False):
    t = 256 * (1 - escala)
    f = '<rect width="512" height="512" rx="112" fill="url(#f)"/>' if fondo else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">{DEFS}{f}'
            f'<g transform="translate({t} {t - 4}) scale({escala})">{RODEA + A + _COLA if mini else DETRAS + A + DELANTE}</g></svg>')


def pintar(codigo, destino, w=1024):
    destino.write_bytes(bytes(resvg_py.svg_to_bytes(svg_string=codigo, width=w)))


if __name__ == "__main__":
    (AQUI / "aikest-icono.svg").write_text(svg(), encoding="utf-8")
    (AQUI / "aikest-simbolo.svg").write_text(svg(False, 1), encoding="utf-8")
    pintar(svg(), AQUI / "aikest-icono.png")
    pintar(svg(False, 1), AQUI / "aikest-simbolo.png")
    pintar(svg(escala=1.04, mini=True), AQUI / "aikest-mini.png")
    # En los tamaños pequeños la cara no se distingue: se usa la versión sin ella
    grande, mini = (Image.open(AQUI / f"aikest-{n}.png").convert("RGBA") for n in ("icono", "mini"))
    capas = [(grande if n >= 48 else mini).resize((n, n), Image.Resampling.LANCZOS) for n in (256, 128, 64, 48, 32, 24, 16)]
    capas[0].save(AQUI / "aikest.ico", sizes=[c.size for c in capas], append_images=capas[1:])
    # Quest: logotipo sin fondo para la sala de inicio e icono adaptable de Android
    quest = AQUI.parent / "ALVR/alvr"
    simbolo = Image.open(AQUI / "aikest-simbolo.png").convert("RGBA")
    (quest / "graphics/resources/logo_320.rgba").write_bytes(simbolo.resize((320, 320), Image.Resampling.LANCZOS).tobytes())
    capa = Image.new("RGBA", (432, 432))  # Android recorta los bordes: el dibujo va en el centro
    capa.alpha_composite(simbolo.resize((290, 290), Image.Resampling.LANCZOS), (71, 71))
    capa.save(quest / "client_openxr/resources/drawable/ic_launcher_foreground.png")
