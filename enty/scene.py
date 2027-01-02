"""Escenarios vectoriales y objetos. Todo se dibuja en SVG con el estilo de la marca."""
import math
import random
from functools import lru_cache
from io import BytesIO

from PIL import Image

from .cast import DRAW, INK, sprite

# El fondo se dibuja un poco más grande que el video para poder mover la cámara.
BG_W, BG_H = 1188, 2112
GROUND_Y = 1560  # línea del suelo en coordenadas del fondo

PLACES = ("jardin", "bosque", "estanque", "playa", "nieve", "girasoles", "cueva", "huerto", "colina")
TIMES = ("dia", "atardecer", "noche")
WEATHER = ("despejado", "lluvia", "nieve", "hojas", "luciernagas", "burbujas")
PROPS = ("semilla", "manzana", "pelota", "regalo", "estrella", "flor", "hongo", "hoja", "cometa", "piedra",
         "fresa", "concha", "libro", "libro_cerrado", "farol", "corazon", "castillo", "catarina", "rana", "rana_seria", "rana_asustada", "casita_hojas",
         "cangrejo", "flor_marchita", "flor_cerrada", "manzana_mordida", "media_manzana", "media_fresa", "cometa_sin_cola", "sombra_conejo", "sombra_mariposa",
         "sombra_enty", "sombra_lumi", "sombra_nubi", "sombra_tito", "sombra_kiki")
SOMBRA, LUZ = (22, 20, 52, 235), (255, 214, 130, 150)   # sombras en la pared y la luz que las recorta
# Objetos que se toman de los dibujos de los videos largos: nombre en enty/dibujos.py y lado a escala 1 (px del fondo).
DE_DIBUJOS = {"castillo": ("castillo", 300), "catarina": ("mariquita", 105), "rana": ("rana", 165),
              "rana_seria": ("rana_seria", 165), "rana_asustada": ("rana_asustada", 165)}
CIELOS = ("", "arcoiris", "sin_luna")   # `escenario.cielo`: lo que la voz dice que hay (o que falta) en el cielo

SKIES = {
    "dia": ("#9FDCFF", "#E8F7FF"),
    "atardecer": ("#FF9E7A", "#FFE3B3"),
    "noche": ("#1B2350", "#3B3F87"),
}
SKIES_NUBLADO = {   # con lluvia: cielo gris y sin sol (revisión del 21 dic: llovía con el sol brillando)
    "dia": ("#8FA9BF", "#D3E0EA"),
    "atardecer": ("#A98A9A", "#E3C9BE"),
    "noche": ("#1B2350", "#3B3F87"),
}
GROUNDS = {
    "jardin": ("#7ED957", "#5CC93C"), "bosque": ("#5DBB63", "#3E9C4A"), "estanque": ("#7ED957", "#5CC93C"),
    "playa": ("#FFE0A3", "#F6CB7A"), "nieve": ("#FFFFFF", "#DDE9FF"), "girasoles": ("#9BD86A", "#7CC24F"),
    "cueva": ("#6B5B95", "#54477A"), "huerto": ("#B5835A", "#9A6B45"), "colina": ("#8EDB6A", "#6CC74E"),
}


def _night_tint(hex_color: str, time: str) -> str:
    if time != "noche":
        return hex_color
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = int(r * 0.45 + 20), int(g * 0.45 + 25), int(b * 0.55 + 60)
    return f"#{r:02X}{g:02X}{b:02X}"


# ---------- elementos ----------

def _tree(x, y, s, time, snow=False, pine=False):
    trunk = _night_tint("#A0703E", time)
    leaf = _night_tint("#4CB860" if not pine else "#2E8B57", time)
    if pine:
        tri = "".join(f'<path d="M{x - 120 * s + i * 20 * s} {y - i * 120 * s} L{x} {y - 220 * s - i * 120 * s} '
                      f'L{x + 120 * s - i * 20 * s} {y - i * 120 * s}Z" fill="{leaf}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>'
                      for i in range(3))
        cap = (f'<path d="M{x - 40 * s} {y - 400 * s} L{x} {y - 460 * s} L{x + 40 * s} {y - 400 * s} Q{x} {y - 385 * s} {x - 40 * s} {y - 400 * s}Z" fill="#fff"/>'
               if snow else "")
        return (f'<rect x="{x - 18 * s}" y="{y - 10}" width="{36 * s}" height="{70 * s}" fill="{trunk}" stroke="{INK}" stroke-width="8"/>'
                + tri + cap)
    return (f'<path d="M{x - 26 * s} {y + 40} L{x - 18 * s} {y - 200 * s} L{x + 18 * s} {y - 200 * s} L{x + 26 * s} {y + 40}Z" fill="{trunk}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>'
            f'<circle cx="{x}" cy="{y - 300 * s}" r="{150 * s}" fill="{leaf}" stroke="{INK}" stroke-width="9"/>'
            f'<circle cx="{x - 110 * s}" cy="{y - 220 * s}" r="{90 * s}" fill="{leaf}" stroke="{INK}" stroke-width="9"/>'
            f'<circle cx="{x + 110 * s}" cy="{y - 230 * s}" r="{95 * s}" fill="{leaf}" stroke="{INK}" stroke-width="9"/>'
            f'<circle cx="{x - 40 * s}" cy="{y - 350 * s}" r="{30 * s}" fill="#fff" fill-opacity=".18"/>')


def _flower(x, y, s, color, time):
    c = _night_tint(color, time)
    petals = "".join(
        f'<circle cx="{x + math.cos(a) * 22 * s:.1f}" cy="{y - 90 * s + math.sin(a) * 22 * s:.1f}" r="{16 * s}" fill="{c}" stroke="{INK}" stroke-width="5"/>'
        for a in [i * math.pi * 2 / 5 for i in range(5)])
    return (f'<path d="M{x} {y} Q{x + 8 * s} {y - 45 * s} {x} {y - 90 * s}" stroke="{INK}" stroke-width="12" fill="none"/>'
            f'<path d="M{x} {y} Q{x + 8 * s} {y - 45 * s} {x} {y - 90 * s}" stroke="{_night_tint("#5CC93C", time)}" stroke-width="5" fill="none"/>'
            + petals + f'<circle cx="{x}" cy="{y - 90 * s}" r="{13 * s}" fill="#FFD166" stroke="{INK}" stroke-width="5"/>')


def _sunflower(x, y, s, time):
    petal = _night_tint("#FFC93C", time)
    petals = "".join(
        f'<ellipse cx="{x + math.cos(a) * 46 * s:.1f}" cy="{y - 260 * s + math.sin(a) * 46 * s:.1f}" rx="{30 * s}" ry="{13 * s}" '
        f'transform="rotate({math.degrees(a):.0f} {x + math.cos(a) * 46 * s:.1f} {y - 260 * s + math.sin(a) * 46 * s:.1f})" fill="{petal}" stroke="{INK}" stroke-width="5"/>'
        for a in [i * math.pi * 2 / 12 for i in range(12)])
    return (f'<path d="M{x} {y} L{x} {y - 260 * s}" stroke="{INK}" stroke-width="16"/>'
            f'<path d="M{x} {y} L{x} {y - 260 * s}" stroke="{_night_tint("#5CC93C", time)}" stroke-width="8"/>'
            + petals + f'<circle cx="{x}" cy="{y - 260 * s}" r="{36 * s}" fill="{_night_tint("#8B5A2B", time)}" stroke="{INK}" stroke-width="6"/>')


# los lunares, todos dentro del sombrero (se veían dos, cortados; revisión del 28 dic)
LUNARES_HONGO = ((-46, -74, 7), (-22, -92, 10), (6, -76, 9), (18, -99, 8), (40, -76, 8))


def _mushroom(x, y, s, time):
    return (f'<rect x="{x - 22 * s}" y="{y - 70 * s}" width="{44 * s}" height="{70 * s}" rx="{14 * s}" fill="{_night_tint("#FFF4E0", time)}" stroke="{INK}" stroke-width="7"/>'
            f'<path d="M{x - 80 * s} {y - 60 * s} Q{x} {y - 170 * s} {x + 80 * s} {y - 60 * s}Z" fill="{_night_tint("#FF6B6B", time)}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
            + "".join(f'<circle cx="{x + dx * s}" cy="{y + dy * s}" r="{r * s}" fill="#fff"/>' for dx, dy, r in LUNARES_HONGO))


def _estrella_mar(x, y, s, time):
    pts = " ".join(f"{x + math.cos(math.pi / 2 + i * math.pi / 5) * (42 if i % 2 == 0 else 19) * s:.1f},"
                   f"{y - 40 * s - math.sin(math.pi / 2 + i * math.pi / 5) * (42 if i % 2 == 0 else 19) * s:.1f}" for i in range(10))
    return (f'<polygon points="{pts}" fill="{_night_tint("#FF9F6B", time)}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
            f'<circle cx="{x}" cy="{y - 40 * s:.1f}" r="{5 * s:.1f}" fill="{INK}" opacity=".45"/>')


def _fresa(x, y, s) -> str:
    return (f"M{x} {y} C{x - 20 * s} {y - 6 * s} {x - 58 * s} {y - 52 * s} {x - 54 * s} {y - 82 * s} "
            f"C{x - 50 * s} {y - 112 * s} {x - 16 * s} {y - 112 * s} {x} {y - 100 * s} "
            f"C{x + 16 * s} {y - 112 * s} {x + 50 * s} {y - 112 * s} {x + 54 * s} {y - 82 * s} "
            f"C{x + 58 * s} {y - 52 * s} {x + 20 * s} {y - 6 * s} {x} {y}Z")


def _corona_fresa(x, y, s) -> str:
    return (f'<path d="M{x} {y - 104 * s} L{x + 4 * s} {y - 128 * s}" stroke="{INK}" stroke-width="{9 * s}" stroke-linecap="round"/>'
            f'<path d="M{x - 46 * s} {y - 104 * s} L{x - 20 * s} {y - 114 * s} L{x} {y - 118 * s} L{x + 20 * s} {y - 114 * s} L{x + 46 * s} {y - 104 * s} '
            f'L{x + 24 * s} {y - 98 * s} L{x + 20 * s} {y - 80 * s} L{x + 4 * s} {y - 96 * s} L{x - 14 * s} {y - 78 * s} L{x - 22 * s} {y - 98 * s}Z" '
            f'fill="#4FBF36" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')


def _luna(cx: float, cy: float) -> str:
    """Luna menguante de una sola pieza. Antes era un disco tapado con otro del color de arriba del cielo, y como el
    cielo es un degradado, el disco que tapaba se veía junto a la luna (revisión del 23 dic)."""
    r1, r2, dx, dy = 110, 100, 50, -30
    d = math.hypot(dx, dy)
    a = (r1 ** 2 - r2 ** 2 + d ** 2) / (2 * d)
    h = math.sqrt(r1 ** 2 - a ** 2)
    mx, my = cx + a * dx / d, cy + a * dy / d
    p, q = (mx - h * dy / d, my + h * dx / d), (mx + h * dy / d, my - h * dx / d)   # donde se cruzan los dos círculos
    return (f'<path d="M{p[0]:.1f} {p[1]:.1f} A{r1} {r1} 0 1 1 {q[0]:.1f} {q[1]:.1f} A{r2} {r2} 0 0 0 {p[0]:.1f} {p[1]:.1f}Z" '
            f'fill="#FFF3C4" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>')


def _pumpkin(x, y, s, time):
    c = _night_tint("#FF9F43", time)
    return (f'<ellipse cx="{x - 30 * s}" cy="{y - 50 * s}" rx="{45 * s}" ry="{52 * s}" fill="{c}" stroke="{INK}" stroke-width="7"/>'
            f'<ellipse cx="{x + 30 * s}" cy="{y - 50 * s}" rx="{45 * s}" ry="{52 * s}" fill="{c}" stroke="{INK}" stroke-width="7"/>'
            f'<ellipse cx="{x}" cy="{y - 52 * s}" rx="{42 * s}" ry="{56 * s}" fill="{c}" stroke="{INK}" stroke-width="7"/>'
            f'<path d="M{x} {y - 104 * s} q6 -24 22 -30" stroke="{INK}" stroke-width="10" fill="none" stroke-linecap="round"/>')


def _cloud(x, y, s, color="#FFFFFF"):
    return (f'<path d="M{x - 90 * s} {y} C{x - 130 * s} {y} {x - 130 * s} {y - 60 * s} {x - 80 * s} {y - 62 * s} '
            f'C{x - 70 * s} {y - 110 * s} {x + 10 * s} {y - 120 * s} {x + 30 * s} {y - 80 * s} '
            f'C{x + 80 * s} {y - 100 * s} {x + 130 * s} {y - 60 * s} {x + 100 * s} {y}Z" fill="{color}" fill-opacity=".9"/>')


def sol(time: str, w: int = BG_W) -> tuple[float, float]:
    """Centro del sol (o de la luna) en el fondo. Siempre arriba a la derecha, por encima de donde vuelan
    Kiki, Lumi y Nubi: al atardecer estaba a la izquierda y a media altura, justo en la cabeza de Enty
    (revisión del 18 dic). La marca de agua va arriba a la izquierda, así que tampoco se encuentran."""
    return w - 308, 300


def _arcoiris(w: int) -> str:
    """Arcoíris grande que sale de detrás de las colinas y pasa por encima de los personajes."""
    cx, cy, r = w / 2, GROUND_Y - 330, 520
    franjas = ("#FF5A5F", "#FF9F43", "#FFD23F", "#5CC93C", "#4C8DF6", "#A66CFF")
    arco = lambda radio: f'M{cx - radio} {cy + 200} L{cx - radio} {cy} A{radio} {radio} 0 0 1 {cx + radio} {cy} L{cx + radio} {cy + 200}'  # noqa: E731
    return ('<g opacity=".92">' + "".join(f'<path d="{arco(r - i * 30)}" stroke="{c}" stroke-width="31" fill="none"/>'
                                          for i, c in enumerate(franjas))
            + "".join(f'<path d="{arco(k)}" stroke="{INK}" stroke-width="7" fill="none"/>' for k in (r + 17, r - 167)) + '</g>')


def background_svg(place: str, time: str, seed: int, w: int = BG_W, nublado: bool = False,
                   ocupado: tuple[tuple[int, int, int, int], ...] = (), cielo: str = "") -> str:
    """Fondo de BG_H de alto y `w` de ancho (BG_W para Shorts verticales, más ancho para videos largos).
    `nublado`: cielo gris y sin sol ni luna. `ocupado`: cajas (x0, y0, x1, y1) de los personajes y objetos del
    cuento; el adorno del suelo (flores, hongos, calabazas) no se pone ahí ni encima de otro adorno.
    `cielo`: "arcoiris" lo dibuja detrás de las colinas; "sin_luna" tapa la luna con una nube;
    "sin_astro" no dibuja ni sol ni luna (largos: la escena trae los suyos y se veían dos; 24 dic)."""
    rnd = random.Random(seed)
    place = place if place in PLACES else "jardin"
    time = time if time in TIMES else "dia"
    f = w / BG_W          # cuánto más ancho que el fondo vertical
    n = lambda k: max(1, round(k * f))  # noqa: E731  — más elementos si el fondo es más ancho
    top, bottom = SKIES[time]
    if place == "cueva":
        top, bottom = "#2A2147", "#4A3B78"
    elif nublado:
        top, bottom = SKIES_NUBLADO[time]
    cajas = list(ocupado)
    if place == "estanque":   # las flores no crecen dentro del agua
        mitad = 420 * min(f, 1.6)
        cajas.append((w / 2 - mitad, GROUND_Y + 220, w / 2 + mitad, GROUND_Y + 560))

    def adorno(ancho: float, alto: float, x0: float, x1: float, y0: float, y1: float, s0: float, s1: float):
        """Lugar libre (x, y, escala) para un adorno de ese tamaño, o None si no cabe."""
        for _ in range(25):
            x, y, s = rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(s0, s1)
            c = (x - ancho * s / 2, y - alto * s, x + ancho * s / 2, y)
            if not any(c[0] < k[2] and k[0] < c[2] and c[1] < k[3] and k[1] < c[3] for k in cajas):
                cajas.append(c)
                return x, y, s
        return None

    parts = [f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/>'
             f'<stop offset="1" stop-color="{bottom}"/></linearGradient></defs>',
             f'<rect width="{w}" height="{BG_H}" fill="url(#sky)"/>']

    if place != "cueva":
        sun_x, sun_y = sol(time, w)
        if time == "noche":
            for _ in range(n(60)):
                sx, sy, r = rnd.uniform(0, w), rnd.uniform(0, GROUND_Y - 500), rnd.uniform(2, 6)
                parts.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{r:.1f}" fill="#FFF7D6" opacity="{rnd.uniform(.5, 1):.2f}"/>')
            if cielo == "sin_luna":
                parts.append(_cloud(sun_x - 10, sun_y + 90, 2.1, "#6B73AE"))
            elif not nublado and cielo != "sin_astro":
                parts.append(_luna(sun_x, sun_y))
        else:
            if not nublado and cielo != "sin_astro":
                parts.append(f'<circle cx="{sun_x:.0f}" cy="{sun_y}" r="130" fill="#FFE07A" opacity=".45"/>'
                             f'<circle cx="{sun_x:.0f}" cy="{sun_y}" r="95" fill="#FFD23F" stroke="{INK}" stroke-width="8"/>')
            for _ in range(n(3)):
                parts.append(_cloud(rnd.uniform(100, w - 88), rnd.uniform(220, 800), rnd.uniform(.9, 1.5),
                                    "#B9C7D3" if nublado else "#FFFFFF"))

        if cielo == "arcoiris":
            parts.append(_arcoiris(w))

    g1, g2 = (_night_tint(c, time) for c in GROUNDS[place])
    # colinas del fondo
    if place == "playa":
        sea = _night_tint("#4CC9F0", time)
        wave = "".join(f" T{x} {GROUND_Y - 360}" for x in range(600, int(w) + 300, 300))
        parts.append(f'<rect x="0" y="{GROUND_Y - 360}" width="{w}" height="400" fill="{sea}"/>'
                     f'<path d="M0 {GROUND_Y - 360} Q150 {GROUND_Y - 380} 300 {GROUND_Y - 360}{wave}" stroke="#fff" stroke-width="10" fill="none" opacity=".7"/>')
    elif place == "cueva":
        parts.append(f'<path d="M0 0 L{w} 0 L{w} 700 Q{w - 120} 520 {w - 260} 640 Q{w / 2} 380 {300 * f:.0f} 620 Q{140 * f:.0f} 500 0 700Z" fill="#1A1430" opacity=".8"/>')
        for _ in range(n(9)):
            cx, cy, h = rnd.uniform(60, w - 60), rnd.uniform(GROUND_Y - 120, GROUND_Y + 60), rnd.uniform(80, 200)
            col = rnd.choice(["#8EECF5", "#C77DFF", "#7AF7C3", "#FFB3E6"])
            parts.append(f'<path d="M{cx - h * .3:.0f} {cy:.0f} L{cx:.0f} {cy - h:.0f} L{cx + h * .3:.0f} {cy:.0f}Z" fill="{col}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
                         f'<path d="M{cx:.0f} {cy - h:.0f} L{cx + h * .3:.0f} {cy:.0f} L{cx + h * .08:.0f} {cy:.0f}Z" fill="#fff" opacity=".35"/>')
    else:
        far = _night_tint(g2, "dia") if time != "noche" else _night_tint(g2, time)
        colina = f'M0 {GROUND_Y - 260} Q{300 * f:.0f} {GROUND_Y - 460} {620 * f:.0f} {GROUND_Y - 280} T{w} {GROUND_Y - 300} L{w} {GROUND_Y} L0 {GROUND_Y}Z'
        if cielo == "arcoiris":   # la colina es translúcida: sin esto se verían los pies del arcoíris a través de ella
            parts.append(f'<path d="{colina}" fill="{bottom}"/>')
        parts.append(f'<path d="{colina}" fill="{far}" opacity=".75"/>')

    if place in ("bosque", "jardin", "huerto", "colina"):
        for i in range(n(2 if place != "bosque" else 4)):
            tx = rnd.choice([rnd.uniform(40, 260 * f), rnd.uniform(w - 260 * f, w - 40)])
            parts.append(_tree(tx, GROUND_Y + 20, rnd.uniform(.9, 1.3) if place == "bosque" else rnd.uniform(.8, 1.1), time))
    if place == "nieve":
        xs = (120, w - 140, 330) if f < 1.5 else (120, 330, w * .45, w - 360, w - 140)
        for tx in xs:
            parts.append(_tree(tx, GROUND_Y + 10, rnd.uniform(.9, 1.2), time, snow=True, pine=True))

    # suelo
    parts.append(f'<path d="M0 {GROUND_Y} Q{w / 2} {GROUND_Y - 70} {w} {GROUND_Y} L{w} {BG_H} L0 {BG_H}Z" fill="{g1}" stroke="{INK}" stroke-width="10"/>'
                 f'<path d="M0 {GROUND_Y + 160} Q{w / 2} {GROUND_Y + 110} {w} {GROUND_Y + 170} L{w} {BG_H} L0 {BG_H}Z" fill="{g2}"/>')

    if place == "estanque":
        water = _night_tint("#6FD3F7", time)
        parts.append(f'<ellipse cx="{w / 2}" cy="{GROUND_Y + 330}" rx="{420 * min(f, 1.6):.0f}" ry="110" fill="{water}" stroke="{INK}" stroke-width="9"/>'
                     f'<ellipse cx="{w / 2 - 160}" cy="{GROUND_Y + 320}" rx="70" ry="22" fill="{_night_tint("#5CC93C", time)}" stroke="{INK}" stroke-width="6"/>'
                     f'<ellipse cx="{w / 2 + 190}" cy="{GROUND_Y + 350}" rx="60" ry="18" fill="{_night_tint("#5CC93C", time)}" stroke="{INK}" stroke-width="6"/>')
        for rx_ in (150, w - 158):
            parts.append(f'<path d="M{rx_} {GROUND_Y + 60} L{rx_} {GROUND_Y - 160}" stroke="{INK}" stroke-width="14"/>'
                         f'<rect x="{rx_ - 14}" y="{GROUND_Y - 220}" width="28" height="80" rx="14" fill="{_night_tint("#8B5A2B", time)}" stroke="{INK}" stroke-width="7"/>')
    if place == "playa":
        # estrellas de mar, no conchas: la voz contaba «dos conchas» y se veían seis, y Lumi decía que no encontró
        # ninguna con cuatro a sus pies (revisión del 23 dic)
        for _ in range(n(4)):
            lugar = adorno(90, 90, 80, w - 80, GROUND_Y + 120, BG_H - 200, .8, 1.1)
            if lugar:
                parts.append(_estrella_mar(*lugar, time))

    # detalles del suelo
    if place in ("jardin", "colina", "estanque"):
        for _ in range(n(7)):
            lugar = adorno(80, 135, 40, w - 40, GROUND_Y + 60, BG_H - 150, .7, 1.1)
            if lugar:
                parts.append(_flower(*lugar, rnd.choice(["#FF8FA3", "#FFD166", "#C77DFF", "#FFFFFF", "#4CC9F0"]), time))
    if place == "girasoles":
        k = n(6)
        step = (w - 160) / max(k - 1, 1)
        for i in range(k):
            parts.append(_sunflower(80 + i * step + rnd.uniform(-30, 30), GROUND_Y + rnd.uniform(40, 120), rnd.uniform(.9, 1.2), time))
    if place == "bosque":
        for _ in range(n(4)):
            lugar = adorno(170, 130, 60, w - 60, GROUND_Y + 80, BG_H - 160, .7, 1.1)
            if lugar:
                parts.append(_mushroom(*lugar, time))
    if place == "huerto":
        for _ in range(n(5)):
            lugar = adorno(160, 140, 80, w - 80, GROUND_Y + 120, BG_H - 120, .8, 1.2)
            if lugar:
                parts.append(_pumpkin(*lugar, time))
    if place == "nieve":
        for _ in range(n(6)):
            x = rnd.uniform(40, w - 40); y = rnd.uniform(GROUND_Y + 80, BG_H - 120)
            parts.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{rnd.uniform(40, 90):.0f}" ry="14" fill="#C9DAF8" opacity=".7"/>')
    # pasto
    if place not in ("playa", "nieve", "cueva"):
        for _ in range(n(18)):
            x, y = rnd.uniform(0, w), rnd.uniform(GROUND_Y + 30, BG_H - 60)
            if place == "estanque" and abs(x - w / 2) < mitad + 30 and GROUND_Y + 210 < y < GROUND_Y + 470:
                continue   # dentro del agua no hay pasto
            parts.append(f'<path d="M{x:.0f} {y:.0f} l8 -26 l8 26 l8 -20 l6 20" stroke="{_night_tint(g2, "dia")}" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{BG_H}" viewBox="0 0 {w} {BG_H}">{"".join(parts)}</svg>'


@lru_cache(maxsize=32)
def background(place: str, time: str, seed: int, nublado: bool = False,
               ocupado: tuple[tuple[int, int, int, int], ...] = (), cielo: str = "") -> Image.Image:
    import cairosvg

    png = cairosvg.svg2png(bytestring=background_svg(place, time, seed, BG_W, nublado, ocupado, cielo).encode())
    return Image.open(BytesIO(png)).convert("RGB")


# ---------- objetos que pueden aparecer en la historia ----------

CON_COLOR = ("manzana", "manzana_mordida", "media_manzana", "hoja", "flor", "flor_cerrada", "regalo", "cometa", "cometa_sin_cola", "pelota", "concha")   # objetos que aceptan color («manzana:verde»)


def prop_svg_inline(name, x, y, s, time="dia", color=None):
    t = lambda c: _night_tint(c, time)  # noqa: E731
    if name in DE_DIBUJOS:
        from .dibujos import _thing
        dibujo, lado = DE_DIBUJOS[name]
        k = lado * s / 300
        return f'<g transform="translate({x - 150 * k:.1f} {y - 275 * k:.1f}) scale({k:.3f})">{_thing(dibujo, None)}</g>'
    if name == "casita_hojas":      # en los Shorts la dibuja estudio.py a su tamaño, detrás de los personajes
        from .estudio import casita_svg
        k = 0.42 * s
        return f'<g transform="translate({x - 350 * k:.1f} {y - 615 * k:.1f}) scale({k:.3f})">{casita_svg(time)}</g>'
    if name == "semilla":
        return f'<ellipse cx="{x}" cy="{y - 30 * s}" rx="{24 * s}" ry="{32 * s}" fill="{t("#C68B59")}" stroke="{INK}" stroke-width="7"/><path d="M{x - 6 * s} {y - 48 * s} q6 -8 12 0" stroke="#fff" stroke-width="5" fill="none" opacity=".6"/>'
    if name == "manzana":
        return (f'<circle cx="{x}" cy="{y - 55 * s}" r="{55 * s}" fill="{t(color or "#FF5A5F")}" stroke="{INK}" stroke-width="8"/>'
                f'<path d="M{x} {y - 108 * s} q4 -24 16 -30" stroke="{INK}" stroke-width="8" fill="none"/>'
                f'<path d="M{x + 6 * s} {y - 118 * s} q30 -26 50 -4 q-26 22 -50 4Z" fill="#7ED957" stroke="{INK}" stroke-width="6"/>'
                f'<circle cx="{x - 22 * s}" cy="{y - 74 * s}" r="{12 * s}" fill="#fff" opacity=".5"/>')
    if name == "manzana_mordida":    # la manzana de siempre con su mordida: tres dientes y la pulpa clara
        a, b = math.radians(-52), math.radians(38)          # de dónde a dónde llega la mordida, a la derecha
        cy, r = y - 55 * s, 55 * s
        p1, p2 = (x + r * math.cos(a), cy + r * math.sin(a)), (x + r * math.cos(b), cy + r * math.sin(b))
        dientes = f"A{16 * s:.1f} {16 * s:.1f} 0 0 0 {x + 22 * s:.1f} {cy - 14 * s:.1f} A{16 * s:.1f} {16 * s:.1f} 0 0 0 {x + 20 * s:.1f} {cy + 14 * s:.1f} A{16 * s:.1f} {16 * s:.1f} 0 0 0 {p2[0]:.1f} {p2[1]:.1f}"
        return (f'<path d="M{p1[0]:.1f} {p1[1]:.1f} {dientes} A{r:.1f} {r:.1f} 0 1 1 {p1[0]:.1f} {p1[1]:.1f}Z" fill="{t(color or "#FF5A5F")}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>'
                f'<path d="M{p1[0]:.1f} {p1[1]:.1f} {dientes}" transform="translate({-9 * s:.1f} 0)" fill="none" stroke="{t("#FFF3D6")}" stroke-width="{11 * s:.1f}" stroke-linejoin="round" stroke-linecap="round"/>'
                f'<path d="M{x} {y - 108 * s} q4 -24 16 -30" stroke="{INK}" stroke-width="8" fill="none"/>'
                f'<path d="M{x + 6 * s} {y - 118 * s} q30 -26 50 -4 q-26 22 -50 4Z" fill="{t("#7ED957")}" stroke="{INK}" stroke-width="6"/>'
                f'<circle cx="{x - 22 * s}" cy="{y - 74 * s}" r="{12 * s}" fill="#fff" opacity=".5"/>')
    if name == "media_manzana":      # partida a lo largo: cáscara, pulpa clara y el corazón con sus dos semillas
        cy = y - 52 * s
        media = lambda r: (f'M{x} {cy - .78 * r * s:.1f} C{x + .55 * r * s:.1f} {cy - 1.25 * r * s:.1f} {x + 1.3 * r * s:.1f} {cy - .55 * r * s:.1f} {x + .98 * r * s:.1f} {cy + .25 * r * s:.1f} '
                           f'C{x + .75 * r * s:.1f} {cy + .95 * r * s:.1f} {x + .35 * r * s:.1f} {cy + 1.05 * r * s:.1f} {x} {cy + .86 * r * s:.1f} '
                           f'C{x - .35 * r * s:.1f} {cy + 1.05 * r * s:.1f} {x - .75 * r * s:.1f} {cy + .95 * r * s:.1f} {x - .98 * r * s:.1f} {cy + .25 * r * s:.1f} '
                           f'C{x - 1.3 * r * s:.1f} {cy - .55 * r * s:.1f} {x - .55 * r * s:.1f} {cy - 1.25 * r * s:.1f} {x} {cy - .78 * r * s:.1f}Z')
        return (f'<path d="{media(50)}" fill="{t(color or "#FF5A5F")}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/><path d="{media(39)}" fill="{t("#FFF3D6")}"/>'
                f'<path d="M{x} {cy - 24 * s} Q{x + 22 * s} {cy} {x} {cy + 24 * s} Q{x - 22 * s} {cy} {x} {cy - 24 * s}Z" fill="{t("#F2DDAA")}"/>'
                + "".join(f'<ellipse cx="{x + dx * s}" cy="{cy}" rx="{4 * s}" ry="{8 * s}" fill="{t("#7A4A2B")}"/>' for dx in (-7, 7))
                + f'<path d="M{x} {cy - 38 * s} q2 -24 14 -32" stroke="{INK}" stroke-width="8" fill="none"/>'
                f'<path d="M{x + 6 * s} {cy - 60 * s} q30 -26 50 -4 q-26 22 -50 4Z" fill="{t("#7ED957")}" stroke="{INK}" stroke-width="6"/>')
    if name == "flor_cerrada":       # el botón de la flor antes de abrirse: mismo tallo y mismo alto que `flor`
        k, col, cy = 1.6 * s, t(color or "#FF8FA3"), y - 92 * 1.6 * s
        tallo = f'M{x} {y} Q{x + 8 * k} {y - 45 * k} {x} {cy + 20 * k}'
        return (f'<path d="{tallo}" stroke="{INK}" stroke-width="12" fill="none"/><path d="{tallo}" stroke="{t("#5CC93C")}" stroke-width="5" fill="none"/>'
                f'<path d="M{x} {cy - 40 * k} Q{x + 30 * k} {cy - 8 * k} {x} {cy + 24 * k} Q{x - 30 * k} {cy - 8 * k} {x} {cy - 40 * k}Z" fill="{col}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
                f'<path d="M{x} {cy - 38 * k} Q{x + 12 * k} {cy - 10 * k} {x - 2 * k} {cy + 12 * k}" fill="none" stroke="{INK}" stroke-width="4"/>'
                f'<path d="M{x - 17 * k} {cy} Q{x - 14 * k} {cy + 26 * k} {x} {cy + 27 * k} Q{x + 14 * k} {cy + 26 * k} {x + 17 * k} {cy} Q{x + 6 * k} {cy + 8 * k} {x} {cy + 2 * k} Q{x - 6 * k} {cy + 8 * k} {x - 17 * k} {cy}Z" fill="{t("#5CC93C")}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    if name == "pelota":
        return (f'<circle cx="{x}" cy="{y - 60 * s}" r="{60 * s}" fill="{t(color or "#4CC9F0")}" stroke="{INK}" stroke-width="8"/>'
                f'<path d="M{x - 60 * s} {y - 60 * s} Q{x} {y - 10 * s} {x + 60 * s} {y - 60 * s}" stroke="{t("#FFD166")}" stroke-width="{18 * s}" fill="none"/>'
                f'<circle cx="{x}" cy="{y - 60 * s}" r="{60 * s}" fill="none" stroke="{INK}" stroke-width="8"/>')
    if name == "regalo":
        return (f'<rect x="{x - 60 * s}" y="{y - 110 * s}" width="{120 * s}" height="{110 * s}" rx="10" fill="{t(color or "#C77DFF")}" stroke="{INK}" stroke-width="8"/>'
                f'<rect x="{x - 12 * s}" y="{y - 110 * s}" width="{24 * s}" height="{110 * s}" fill="{t("#FFD166")}" stroke="{INK}" stroke-width="6"/>'
                f'<path d="M{x} {y - 112 * s} q-50 -50 -40 -10 q10 14 40 10 q30 4 40 -10 q10 -40 -40 10Z" fill="{t("#FFD166")}" stroke="{INK}" stroke-width="6"/>')
    if name == "estrella":
        pts = " ".join(f"{x + math.cos(math.pi / 2 + i * math.pi / 5) * (60 if i % 2 == 0 else 26) * s:.1f},"
                       f"{y - 70 * s - math.sin(math.pi / 2 + i * math.pi / 5) * (60 if i % 2 == 0 else 26) * s:.1f}" for i in range(10))
        return f'<polygon points="{pts}" fill="#FFD23F" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
    if name == "flor":
        return _flower(x, y, s * 1.6, color or "#FF8FA3", time)
    if name == "hongo":
        return _mushroom(x, y, s * 1.2, time)
    if name == "hoja":
        return f'<path d="M{x - 60 * s} {y - 20 * s} Q{x - 10 * s} {y - 120 * s} {x + 70 * s} {y - 80 * s} Q{x + 20 * s} {y + 10 * s} {x - 60 * s} {y - 20 * s}Z" fill="{t(color or "#FF9F43")}" stroke="{INK}" stroke-width="7"/><path d="M{x - 50 * s} {y - 25 * s} L{x + 60 * s} {y - 78 * s}" stroke="{INK}" stroke-width="5"/>'
    if name in ("cometa", "cometa_sin_cola"):
        return (f'<path d="M{x} {y - 260 * s} L{x + 70 * s} {y - 170 * s} L{x} {y - 60 * s} L{x - 70 * s} {y - 170 * s}Z" fill="{t(color or "#FF6B6B")}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>'
                f'<path d="M{x} {y - 260 * s} L{x} {y - 60 * s} M{x - 70 * s} {y - 170 * s} L{x + 70 * s} {y - 170 * s}" stroke="{INK}" stroke-width="5"/>'
                + ("" if name == "cometa_sin_cola" else
                   f'<path d="M{x} {y - 60 * s} q-30 40 0 80 q30 40 0 80" stroke="{INK}" stroke-width="5" fill="none"/>'))
    if name == "piedra":
        # una roca de contorno disparejo, con luz, sombra y una grieta (era media luna gris y lisa; 30 dic)
        roca = (f'M{x - 84 * s:.1f} {y} Q{x - 96 * s:.1f} {y - 30 * s:.1f} {x - 70 * s:.1f} {y - 56 * s:.1f} Q{x - 54 * s:.1f} {y - 90 * s:.1f} {x - 16 * s:.1f} {y - 88 * s:.1f} '
                f'Q{x + 14 * s:.1f} {y - 104 * s:.1f} {x + 42 * s:.1f} {y - 76 * s:.1f} Q{x + 80 * s:.1f} {y - 66 * s:.1f} {x + 82 * s:.1f} {y - 32 * s:.1f} Q{x + 98 * s:.1f} {y - 12 * s:.1f} {x + 84 * s:.1f} {y}Z')
        return (f'<path d="{roca}" fill="{t("#A8B2C8")}"/>'
                f'<path d="M{x - 84 * s:.1f} {y} Q{x - 20 * s:.1f} {y - 26 * s:.1f} {x + 30 * s:.1f} {y - 30 * s:.1f} Q{x + 58 * s:.1f} {y - 44 * s:.1f} {x + 82 * s:.1f} {y - 32 * s:.1f} Q{x + 98 * s:.1f} {y - 12 * s:.1f} {x + 84 * s:.1f} {y}Z" fill="{t("#8993AE")}"/>'
                f'<path d="M{x - 54 * s:.1f} {y - 58 * s:.1f} Q{x - 42 * s:.1f} {y - 76 * s:.1f} {x - 16 * s:.1f} {y - 75 * s:.1f}" stroke="{t("#DCE3F0")}" stroke-width="{9 * s:.1f}" fill="none" stroke-linecap="round"/>'
                f'<path d="M{x + 22 * s:.1f} {y - 80 * s:.1f} L{x + 14 * s:.1f} {y - 60 * s:.1f} L{x + 28 * s:.1f} {y - 48 * s:.1f}" stroke="{INK}" stroke-width="{4 * s:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<path d="{roca}" fill="none" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>')
    if name == "fresa":              # de hombros anchos y punta, con su corona de hojas y semillas (parecía un escudo; 28 dic)
        return (f'<path d="{_fresa(x, y, s)}" fill="{t("#FF2F4F")}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
                f'<path d="M{x - 38 * s} {y - 84 * s} Q{x - 42 * s} {y - 62 * s} {x - 31 * s} {y - 44 * s}" stroke="#fff" stroke-width="{6 * s}" fill="none" stroke-linecap="round" opacity=".55"/>'
                + "".join(f'<ellipse cx="{x + dx * s}" cy="{y + dy * s}" rx="{3.4 * s}" ry="{5.6 * s}" fill="#FFE27A"/>'
                          for dx, dy in [(-20, -72), (4, -76), (28, -72), (-10, -52), (16, -50), (2, -28)])
                + _corona_fresa(x, y, s))
    if name == "concha":
        return (f'<path d="M{x - 50 * s} {y} Q{x} {y - 110 * s} {x + 50 * s} {y}Z" fill="{t(color or "#FFB3C6")}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
                + "".join(f'<path d="M{x} {y} L{x + dx * s} {y - 60 * s}" stroke="{INK}" stroke-width="4"/>' for dx in (-30, -10, 10, 30)))
    if name == "media_fresa":        # partida a lo largo: se ve la pulpa clara por dentro
        dentro = _fresa(x, y - 16 * s, .7 * s)
        return (f'<path d="{_fresa(x, y, s)}" fill="{t("#FF2F4F")}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
                f'<path d="{dentro}" fill="{t("#FFB8C4")}"/>'
                f'<path d="M{x} {y - 80 * s} Q{x + 15 * s} {y - 58 * s} {x} {y - 32 * s} Q{x - 15 * s} {y - 58 * s} {x} {y - 80 * s}Z" fill="{t("#FFF1F3")}"/>'
                + _corona_fresa(x, y, s))
    if name == "flor_marchita":      # la flor triste: tallo doblado, cabeza caída y pétalos sin color
        cx, cy = x + 62 * s, y - 96 * s
        petalos = "".join(f'<ellipse cx="{cx + dx * s:.1f}" cy="{cy + dy * s:.1f}" rx="{17 * s:.1f}" ry="{27 * s:.1f}" transform="rotate({g} {cx + dx * s:.1f} {cy + dy * s:.1f})" fill="{t("#CFC3B8")}" stroke="{INK}" stroke-width="6"/>'
                          for dx, dy, g in ((-30, 6, 62), (30, 6, -62), (-17, 28, 28), (17, 28, -28), (0, 34, 0)))
        return (f'<path d="M{x} {y} C{x - 14 * s} {y - 90 * s} {x - 6 * s} {y - 176 * s} {x + 32 * s} {y - 172 * s} Q{x + 62 * s} {y - 168 * s} {cx} {cy - 8 * s}" stroke="{INK}" stroke-width="{20 * s}" fill="none" stroke-linecap="round"/>'
                f'<path d="M{x} {y} C{x - 14 * s} {y - 90 * s} {x - 6 * s} {y - 176 * s} {x + 32 * s} {y - 172 * s} Q{x + 62 * s} {y - 168 * s} {cx} {cy - 8 * s}" stroke="{t("#9AA86B")}" stroke-width="{11 * s}" fill="none" stroke-linecap="round"/>'
                f'<path d="M{x - 5 * s} {y - 50 * s} Q{x - 54 * s} {y - 52 * s} {x - 60 * s} {y - 6 * s} Q{x - 22 * s} {y - 12 * s} {x - 5 * s} {y - 50 * s}Z" fill="{t("#A9AF7A")}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
                f'{petalos}<ellipse cx="{cx}" cy="{cy}" rx="{25 * s}" ry="{20 * s}" fill="{t("#B79A63")}" stroke="{INK}" stroke-width="6"/>')
    if name == "cangrejo":           # el cangrejito ermitaño: la concha con sus patitas, sus pinzas y sus ojos
        naranja, lineas = t("#FF8A3D"), ""
        for tinta, grosor in ((INK, 19), (naranja, 9)):      # primero el contorno y encima el color
            lineas += "".join(f'<path d="M{x + a * s} {y - 18 * s} Q{x + b * s} {y - 30 * s} {x + c * s} {y}" stroke="{tinta}" stroke-width="{grosor * s}" fill="none" stroke-linecap="round"/>'
                              for a, b, c in ((-22, -30, -40), (0, -4, -10), (22, 22, 20), (48, 60, 54)))
            lineas += f'<path d="M{x + 56 * s} {y - 26 * s} L{x + 92 * s} {y - 34 * s}" stroke="{tinta}" stroke-width="{grosor * s}" stroke-linecap="round"/>'
        ojos = "".join(f'<path d="M{x + 58 * s} {y - 34 * s} L{x + ox * s} {y - 68 * s}" stroke="{INK}" stroke-width="{6 * s}"/>'
                       f'<circle cx="{x + ox * s}" cy="{y - 72 * s}" r="{12 * s}" fill="#fff" stroke="{INK}" stroke-width="{4 * s}"/>'
                       f'<circle cx="{x + (ox + 3) * s}" cy="{y - 72 * s}" r="{5.5 * s}" fill="{INK}"/>' for ox in (52, 78))
        pinza = (f'<path d="M{x + 88 * s} {y - 26 * s} Q{x + 84 * s} {y - 62 * s} {x + 114 * s} {y - 66 * s} L{x + 106 * s} {y - 46 * s} L{x + 126 * s} {y - 50 * s} Q{x + 122 * s} {y - 20 * s} {x + 88 * s} {y - 26 * s}Z" '
                 f'fill="{naranja}" stroke="{INK}" stroke-width="{5 * s}" stroke-linejoin="round"/>')
        cara = f'<ellipse cx="{x + 52 * s}" cy="{y - 26 * s}" rx="{24 * s}" ry="{18 * s}" fill="{naranja}" stroke="{INK}" stroke-width="{5 * s}"/>'
        return lineas + ojos + cara + pinza + prop_svg_inline("concha", x - 8 * s, y - 14 * s, 1.15 * s, time, color)
    if name.startswith("sombra_"):   # sombras en la pared: solo la silueta (la de un personaje la hace `prop`)
        if name == "sombra_conejo":
            return (f'<g fill="#16143A"><ellipse cx="{x}" cy="{y - 62 * s}" rx="{62 * s}" ry="{56 * s}"/>'
                    f'<ellipse cx="{x - 30 * s}" cy="{y - 158 * s}" rx="{19 * s}" ry="{62 * s}" transform="rotate(-11 {x - 30 * s} {y - 158 * s})"/>'
                    f'<ellipse cx="{x + 32 * s}" cy="{y - 156 * s}" rx="{19 * s}" ry="{62 * s}" transform="rotate(15 {x + 32 * s} {y - 156 * s})"/></g>')
        if name == "sombra_mariposa":
            return (f'<g fill="#16143A"><ellipse cx="{x}" cy="{y - 105 * s}" rx="{11 * s}" ry="{58 * s}"/>'
                    + "".join(f'<path d="M{x} {y - 112 * s} C{x + g * 30 * s} {y - 226 * s} {x + g * 128 * s} {y - 214 * s} {x + g * 116 * s} {y - 138 * s} Q{x + g * 106 * s} {y - 98 * s} {x} {y - 104 * s}Z"/>'
                              f'<path d="M{x} {y - 104 * s} C{x + g * 74 * s} {y - 104 * s} {x + g * 106 * s} {y - 62 * s} {x + g * 70 * s} {y - 26 * s} Q{x + g * 26 * s} {y - 8 * s} {x} {y - 84 * s}Z"/>'
                              f'<path d="M{x} {y - 158 * s} Q{x + g * 8 * s} {y - 196 * s} {x + g * 30 * s} {y - 206 * s}" stroke="#16143A" stroke-width="{6 * s}" fill="none" stroke-linecap="round"/>' for g in (-1, 1)) + "</g>")
        return ""
    if name == "libro":
        return (f'<path d="M{x - 80 * s} {y - 20 * s} L{x} {y} L{x + 80 * s} {y - 20 * s} L{x + 80 * s} {y - 110 * s} L{x} {y - 90 * s} L{x - 80 * s} {y - 110 * s}Z" fill="#fff" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
                f'<path d="M{x} {y} L{x} {y - 90 * s}" stroke="{INK}" stroke-width="6"/>')
    if name == "libro_cerrado":      # acostado, con su tapa y sus hojas
        return (f'<rect x="{x - 84 * s}" y="{y - 58 * s}" width="{168 * s}" height="{58 * s}" rx="{12 * s}" fill="{t(color or "#4C8DF6")}" stroke="{INK}" stroke-width="7"/>'
                f'<path d="M{x + 86 * s} {y - 44 * s} L{x - 62 * s} {y - 44 * s} Q{x - 76 * s} {y - 29 * s} {x - 62 * s} {y - 14 * s} L{x + 86 * s} {y - 14 * s}Z" fill="{t("#FFF9EC")}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
                f'<path d="M{x - 50 * s} {y - 29 * s} L{x + 74 * s} {y - 29 * s}" stroke="{INK}" stroke-width="3" opacity=".45"/>')
    if name == "farol":              # techo, vidrio con flama, base y asa (era un rectángulo amarillo; 28 dic)
        return (f'<circle cx="{x}" cy="{y - 72 * s}" r="{92 * s}" fill="#FFC93C" opacity=".4"/>'
                f'<path d="M{x - 30 * s} {y - 132 * s} Q{x} {y - 208 * s} {x + 30 * s} {y - 132 * s}" stroke="{INK}" stroke-width="7" fill="none"/>'
                f'<path d="M{x - 34 * s} {y - 112 * s} L{x + 34 * s} {y - 112 * s} L{x + 40 * s} {y - 20 * s} L{x - 40 * s} {y - 20 * s}Z" fill="#FFF0A8" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
                f'<path d="M{x} {y - 94 * s} Q{x + 27 * s} {y - 56 * s} {x + 13 * s} {y - 36 * s} Q{x} {y - 26 * s} {x - 13 * s} {y - 36 * s} Q{x - 27 * s} {y - 56 * s} {x} {y - 94 * s}Z" fill="#FF8A1F" stroke="{INK}" stroke-width="5"/>'
                f'<path d="M{x} {y - 66 * s} Q{x + 11 * s} {y - 46 * s} {x} {y - 36 * s} Q{x - 11 * s} {y - 46 * s} {x} {y - 66 * s}Z" fill="#FFE14D"/>'
                f'<path d="M{x - 50 * s} {y - 108 * s} L{x - 22 * s} {y - 140 * s} L{x + 22 * s} {y - 140 * s} L{x + 50 * s} {y - 108 * s}Z" fill="{t("#E4572E")}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
                f'<rect x="{x - 50 * s}" y="{y - 24 * s}" width="{100 * s}" height="{24 * s}" rx="{8 * s}" fill="{t("#E4572E")}" stroke="{INK}" stroke-width="7"/>')
    if name == "corazon":
        return (f'<path d="M{x} {y - 20 * s} C{x - 90 * s} {y - 70 * s} {x - 60 * s} {y - 150 * s} {x} {y - 110 * s} '
                f'C{x + 60 * s} {y - 150 * s} {x + 90 * s} {y - 70 * s} {x} {y - 20 * s}Z" fill="#FF6B8B" stroke="{INK}" stroke-width="8"/>')
    return ""


@lru_cache(maxsize=64)
def prop(name: str, scale: float = 1.0, time: str = "dia", color: str | None = None) -> Image.Image:
    import cairosvg

    size = int(320 * scale) + 40
    if name.startswith("sombra_") and name.split("_")[1] in DRAW:     # la silueta del propio personaje
        quien = sprite(name.split("_")[1], height=int(230 * scale))
        lienzo = Image.new("RGBA", (max(size, quien.width), size))
        lienzo.paste(quien, ((lienzo.width - quien.width) // 2, size - 20 - quien.height))
        return _silueta(lienzo)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
           f'{prop_svg_inline(name, size / 2, size - 20, scale, time, color)}</svg>')
    img = Image.open(BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert("RGBA")
    return _silueta(img) if name.startswith("sombra_") else img


def _silueta(img: Image.Image) -> Image.Image:
    """La sombra sobre un círculo de luz: en la cueva, negro sobre morado no se veía."""
    from PIL import ImageDraw, ImageFilter
    img = img.crop(img.getbbox())
    ancho, alto = int(max(img.size) * 1.6), int(max(img.size) * 1.45)
    luz = Image.new("L", (ancho // 4, alto // 4), 0)
    ImageDraw.Draw(luz).ellipse((ancho // 32, alto // 32, ancho // 4 - ancho // 32, alto // 4 - alto // 32), fill=LUZ[3])
    out = Image.new("RGBA", (ancho, alto), LUZ[:3] + (0,))
    out.putalpha(luz.filter(ImageFilter.GaussianBlur(ancho / 90)).resize((ancho, alto), Image.BILINEAR))
    forma = Image.new("RGBA", img.size, SOMBRA[:3] + (0,))
    forma.putalpha(img.getchannel("A").point(lambda a: a * SOMBRA[3] // 255))
    out.alpha_composite(forma, ((ancho - img.width) // 2, (alto - img.height) // 2))
    return out
