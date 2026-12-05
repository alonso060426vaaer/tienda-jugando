"""Ilustracion de respaldo para productos sin foto.

En vez de un recuadro gris con "Sin imagen", se dibuja la silueta de la prenda
(segun su nombre o categoria) en el color de su primera variante disponible.
"""

import hashlib
import re

from markupsafe import Markup, escape

# Colores de prenda conocidos. Las claves van sin tildes y en minusculas.
COLORES_HEX = {
    "negro": "#26221f",
    "blanco": "#f4f1ec",
    "azul marino": "#23345c",
    "azul": "#2f5fa8",
    "celeste": "#8ec3e6",
    "gris melange": "#9a9ca0",
    "gris": "#8a8d91",
    "beige": "#d9c4a3",
    "crema": "#efe3c8",
    "verde militar": "#5a6440",
    "verde": "#3f7d4f",
    "rojo": "#b32d2e",
    "vino": "#6e1f2e",
    "rosado": "#e8a6b8",
    "rosa": "#e8a6b8",
    "marron": "#6e4b33",
    "camel": "#b8834f",
    "amarillo": "#e8c547",
    "mostaza": "#c99a2e",
    "naranja": "#e07b39",
    "morado": "#6c4a8a",
    "lila": "#b9a3d6",
    "jean": "#4a6a96",
    "denim": "#4a6a96",
}

# Siluetas en una caja de 100 x 100: (forma rellena, trazos de detalle).
SILUETAS = {
    "polo": (
        "M36 14 L18 22 L6 40 L20 47 L26 38 L26 90 L74 90 L74 38 L80 47 L94 40 L82 22 L64 14 "
        "C61 21 56 25 50 25 C44 25 39 21 36 14 Z",
        "M36 14 C39 21 44 25 50 25 C56 25 61 21 64 14 M26 84 L74 84 M20 47 L26 38 M80 47 L74 38",
    ),
    "camisa": (
        "M38 12 L20 20 L8 70 L20 73 L28 42 L28 92 L72 92 L72 42 L80 73 L92 70 L80 20 L62 12 L50 24 Z",
        "M50 24 L50 92 M38 12 L44 27 L50 24 L56 27 L62 12 M9 66 L21 69 M91 66 L79 69 "
        "M53 36 h.1 M53 50 h.1 M53 64 h.1 M53 78 h.1",
    ),
    "pantalon": (
        "M28 8 L72 8 L77 94 L56 94 L50 36 L44 94 L23 94 Z",
        "M28 16 L72 16 M50 16 L50 36 M31 16 C34 24 38 27 43 27 M69 16 C66 24 62 27 57 27 "
        "M24 86 L44 86 M56 86 L76 86",
    ),
    "casaca": (
        "M36 10 L20 16 L8 68 L20 72 L28 44 L28 92 L72 92 L72 44 L80 72 L92 68 L80 16 L64 10 "
        "L58 18 L42 18 Z",
        "M50 18 L50 92 M36 10 L42 18 M64 10 L58 18 M34 64 L44 64 M56 64 L66 64 M9 64 L21 68 "
        "M91 64 L79 68 M28 86 L72 86",
    ),
    "vestido": (
        "M40 8 L40 18 L34 30 L40 42 L18 94 L82 94 L60 42 L66 30 L60 18 L60 8 L56 8 L56 15 "
        "C54 18 46 18 44 15 L44 8 Z",
        "M40 42 L60 42 M45 52 L37 92 M55 52 L63 92 M50 50 L50 93",
    ),
    "gorro": (
        "M20 70 C20 42 33 28 50 28 C67 28 80 42 80 70 Z M17 68 L83 68 L83 84 L17 84 Z "
        "M42 20 a8 8 0 1 0 16 0 a8 8 0 1 0 -16 0 Z",
        "M26 70 L26 82 M34 70 L34 82 M42 70 L42 82 M50 70 L50 82 M58 70 L58 82 M66 70 L66 82 "
        "M74 70 L74 82 M50 30 L50 66",
    ),
    "correa": (
        "M4 44 L74 44 L74 56 L4 56 Z",
        "M74 38 L94 38 L94 62 L74 62 Z M74 50 L90 50 M58 50 h.1 M64 50 h.1 M52 50 h.1",
    ),
}

# Palabras del nombre o la categoria que eligen la silueta. Gana la primera.
PALABRAS_SILUETA = [
    ("gorro", "gorro"), ("chullo", "gorro"), ("boina", "gorro"),
    ("correa", "correa"), ("cinturon", "correa"),
    ("vestido", "vestido"), ("falda", "vestido"),
    ("jean", "pantalon"), ("pantalon", "pantalon"), ("short", "pantalon"), ("buzo", "pantalon"),
    ("casaca", "casaca"), ("chompa", "casaca"), ("cortaviento", "casaca"), ("abrigo", "casaca"),
    ("polera", "casaca"), ("chaqueta", "casaca"),
    ("camisa", "camisa"), ("blusa", "camisa"),
    ("polo", "polo"), ("camiseta", "polo"), ("top", "polo"),
]


def _sin_tildes(texto: str) -> str:
    reemplazos = str.maketrans("áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN")
    return (texto or "").translate(reemplazos).lower().strip()


def color_hex(nombre: str | None) -> str:
    """Color de pantalla para un nombre de color de prenda."""
    clave = _sin_tildes(nombre or "")
    if clave in COLORES_HEX:
        return COLORES_HEX[clave]
    for conocido, valor in COLORES_HEX.items():
        if conocido in clave:
            return valor
    # Color desconocido: uno estable derivado del nombre.
    tono = int(hashlib.md5(clave.encode()).hexdigest()[:2], 16) * 360 // 255
    return f"hsl({tono} 35% 45%)"


def _a_rgb(color: str) -> tuple[int, int, int]:
    if not color.startswith("#"):
        return (120, 110, 100)
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _mezclar(a: str, b: str, t: float) -> str:
    ra, ga, ba = _a_rgb(a)
    rb, gb, bb = _a_rgb(b)
    return "#{:02x}{:02x}{:02x}".format(
        round(ra + (rb - ra) * t), round(ga + (gb - ga) * t), round(ba + (bb - ba) * t)
    )


def _es_claro(color: str) -> bool:
    r, g, b = _a_rgb(color)
    return (0.299 * r + 0.587 * g + 0.114 * b) > 170


def silueta_de(producto) -> str:
    texto = _sin_tildes(f"{producto.nombre} {getattr(producto.categoria, 'nombre', '')}")
    for palabra, silueta in PALABRAS_SILUETA:
        if re.search(rf"\b{palabra}", texto):
            return silueta
    return "polo"


def color_principal(producto) -> str:
    colores = producto.colores_disponibles or [v.color for v in producto.variantes_activas]
    return color_hex(colores[0] if colores else None)


def ilustracion_producto(producto, clase: str = "", color: str | None = None) -> Markup:
    """Foto del producto si la tiene; si no, su ilustracion en SVG.

    `color` pinta la prenda del color de una variante concreta (carrito, busqueda).
    """
    if producto.imagen:
        return Markup(
            f'<img src="/static/{escape(producto.imagen)}" alt="{escape(producto.nombre)}" '
            f'class="{escape(clase)}" loading="lazy">'
        )

    tela = color_hex(color) if color else color_principal(producto)
    if not tela.startswith("#"):
        tela = "#8a7f74"
    fondo_a = _mezclar("#f7f2ea", tela, 0.10)
    fondo_b = _mezclar("#efe6d9", tela, 0.24)
    borde = _mezclar(tela, "#000000", 0.35) if _es_claro(tela) else _mezclar(tela, "#000000", 0.45)
    detalle = _mezclar(tela, "#000000", 0.28) if _es_claro(tela) else _mezclar(tela, "#ffffff", 0.22)
    forma, trazos = SILUETAS[silueta_de(producto)]
    uid = f"p{producto.id}{tela.lstrip('#')}"

    svg = f"""<svg class="{escape(clase)}" viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{escape(producto.nombre)}" preserveAspectRatio="xMidYMid slice">
  <defs>
    <linearGradient id="{uid}f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{fondo_a}"/><stop offset="1" stop-color="{fondo_b}"/></linearGradient>
    <linearGradient id="{uid}t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{_mezclar(tela, '#ffffff', 0.10)}"/><stop offset="1" stop-color="{_mezclar(tela, '#000000', 0.12)}"/></linearGradient>
  </defs>
  <rect width="300" height="400" fill="url(#{uid}f)"/>
  <circle cx="250" cy="70" r="120" fill="#ffffff" opacity=".28"/>
  <ellipse cx="150" cy="318" rx="92" ry="12" fill="#000" opacity=".08"/>
  <g transform="translate(55 105) scale(1.9)" stroke-linejoin="round" stroke-linecap="round">
    <path d="{forma}" fill="url(#{uid}t)" stroke="{borde}" stroke-width="1.4"/>
    <path d="{trazos}" fill="none" stroke="{detalle}" stroke-width="1.3" opacity=".9"/>
  </g>
</svg>"""
    return Markup(svg)
