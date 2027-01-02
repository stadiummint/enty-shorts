"""Imagen «estudio» de Enty Stories: el mismo elenco, los mismos colores y el mismo trazo, con mejor puesta en escena.

SM la aprobó el 24 dic para los Shorts: el flujo la enciende con ENTY_ESTUDIO=1 (ver config.py). Cambia lo que rodea a
los personajes y cómo se mueven, nunca su diseño:

- Actuación: hojas de Enty, antenas y alas con vida propia, parpadeo con cuadro intermedio, boca que se abre según
  el volumen de la voz, brazo que saluda y miradas hacia quien habla.
- Fondo en capas (cielo, nubes, colinas, árboles, suelo y hojas cercanas), cada una con su profundidad.
- Encuadre: la cámara se acerca todo lo que quepa sin cortar a nadie, en lugar de dejar medio cuadro de cielo vacío.
- Sombras suaves pegadas a los pies, y clima detrás de los personajes para no taparles la cara.
"""
import math
import random
import re
from functools import lru_cache
from io import BytesIO

from PIL import Image, ImageColor, ImageDraw, ImageFilter

from . import config
from .animate import (AGUA_MEDIO, AGUA_Y, BASE_HEIGHT, BORDE, CAJA_OBJETO, ESCALA_OBJETO, CORONILLA, FLYERS, FONDO_AGUA, GROUND_Y, LUGARES_OBJETO, SIZE, ancho,
                      colocar, colocar_objetos, desplazamiento_caminar, en_aire, en_suelo, escala_objeto, piso_objeto,
                      ocupado_suelo, sin_sol, _luz_cine, _medio_objeto, _weather)
from .cast import DRAW, INK, MIRAN_IZQUIERDA, OJOS_CERRADOS, _mouth
from .dibujos import COLORES
from .scene import BG_H, BG_W, _arcoiris, _estrella_mar, _flower, _luna, _mushroom, _pumpkin, _sunflower, prop, sol

LUGARES = ("jardin", "bosque", "huerto", "colina", "girasoles", "estanque", "playa", "nieve", "cueva")
PISO = GROUND_Y + 170                       # donde pisan Enty y Tito
PIE = {"enty": 0.027, "tito": 0.067}        # aire transparente bajo los pies, en fracción del alto del dibujo
ZOOM_MAX = 1.42                             # lo más cerca que llega la cámara
ZOOM_MIN = 0.92                             # lo más lejos
MOVIMIENTO = 0.07                           # cuánto se acerca o se aleja durante la escena
TECHO = 352                                 # px del cuadro que ocupan arriba el sol y la marca de agua
AIRE = 46                                   # px entre un personaje y la orilla del cuadro


# ---------------- dibujo en vectores ----------------

def _raster(svg: str, escala: float = 1.0) -> Image.Image:
    """SVG a imagen sin pasar por un PNG (es lo que más tardaba por cuadro)."""
    from cairosvg.parser import Tree
    from cairosvg.surface import PNGSurface

    s = PNGSurface(Tree(bytestring=svg.encode()), BytesIO(), 96, scale=escala)
    w, h = s.cairo.get_width(), s.cairo.get_height()
    s.cairo.flush()
    return Image.frombuffer("RGBA", (w, h), bytes(s.cairo.get_data()), "raw", "BGRa", s.cairo.get_stride(), 1)


def _svg(w: float, h: float, cuerpo: str, x0: float = 0, y0: float = 0) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x0} {y0} {w} {h}">{cuerpo}</svg>'


def _mezcla(a: str, b: str, k: float) -> str:
    p, q = ([int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for c in (a, b))
    return "#" + "".join(f"{round(u + (v - u) * k):02X}" for u, v in zip(p, q))


def _tono(c: str, hora: str) -> str:
    """La hora del día tiñe el paisaje (antes el pasto del atardecer era el mismo verde del mediodía)."""
    if hora == "atardecer":
        return _mezcla(c, "#F28A4B", 0.20)
    if hora == "noche":
        return _mezcla(_mezcla(c, "#26306E", 0.52), "#6F7FD0", 0.10)
    return c


# ---------------- personajes: el dibujo de cast.py, con sus partes en movimiento ----------------

def _g(t: str, s: str) -> str:
    return f'<g transform="{t}">{s}</g>'


def _parpados(svg: str, k: float) -> str:
    """Cierra los ojos una fracción (k: 1 abiertos, 0 cerrados) aplastando cada ojo sobre su centro."""
    patron = r'<ellipse cx="([\d.]+)" cy="([\d.]+)" rx="[\d.]+" ry="[\d.]+" fill="#fff" [^>]*/>(?:<circle [^>]*/>){3}'
    return re.sub(patron, lambda m: _g(f"translate(0 {float(m[2]) * (1 - k):.2f}) scale(1 {k:.2f})", m[0]), svg)


def _mirada(svg: str, dx: float) -> str:
    """Corre las pupilas unos píxeles hacia quien habla, sin salirse del ojo."""
    patron = r'(<ellipse [^>]*fill="#fff" [^>]*/>)((?:<circle [^>]*/>){3})'
    return re.sub(patron, lambda m: m[1] + _g(f"translate({dx:.1f} 0)", m[2]), svg)


BOCA = {"enty": (200, 262, 64, 8), "lumi": (200, 206, 40, 7), "nubi": (202, 246, 40, 7), "tito": (114, 292, 36, 7),
        "kiki": (212, 284, 34, 7)}


def dibujo(nombre: str, expr: str, pose: dict) -> str:
    """Contenido SVG (caja 400×420) de un personaje en una pose. Con la pose vacía es idéntico al de cast.py."""
    cerrado = expr in OJOS_CERRADOS or pose.get("ojos", 1) <= 0.05
    svg = DRAW[nombre](expr, cerrado)
    svg = svg[svg.index(">") + 1:svg.rindex("</svg>")]
    voz = pose.get("voz", 0)
    if voz > 0 and expr != "triste" and expr not in OJOS_CERRADOS:
        x, y, w, sw = BOCA[nombre]
        svg = svg.replace(_mouth(x, y, w, expr, sw), _g(f"translate(0 {y * (1 - voz):.2f}) scale(1 {voz:.2f})", _mouth(x, y, w, "hablar", sw)))
    if not cerrado:
        if pose.get("mirada"):
            svg = _mirada(svg, pose["mirada"])
        if pose.get("ojos", 1) < 1:
            svg = _parpados(svg, pose["ojos"])
    if nombre == "tito" and pose.get("escondido"):
        return _tito_escondido(cerrado)
    v, ala, brazo = pose.get("vaiven", 0.0), pose.get("ala", 0.0), pose.get("brazo", 0.0)
    ls = svg.strip().split("\n")
    if nombre == "enty":
        # 0 tallo, 1 y 2 hojas, 3 y 4 pies, 5 brazos, 6 cuerpo
        hojas = ls[0] + _g(f"rotate({v * 0.8 - pose.get('hoja', 0):.2f} 202 46)", ls[1]) + _g(f"rotate({v * 0.8 + pose.get('hoja', 0):.2f} 202 46)", ls[2])
        trazos = re.findall(r"<path [^>]*/>", ls[5])
        brazos = _g(f"rotate({-pose.get('hombros', 0):.2f} 58 246)", "".join(trazos[:2])) + _g(f"rotate({pose.get('hombros', 0) - brazo:.2f} 342 246)", "".join(trazos[2:]))
        ls[:6] = [_g(f"rotate({v:.2f} 200 96)", hojas), ls[3], ls[4], brazos]
    elif nombre == "lumi":
        k = next(i for i, l in enumerate(ls) if l.startswith("<path"))      # antenas: dos trazos y dos bolitas
        antenas = (_g(f"rotate({v:.2f} 170 92)", ls[k] + ls[k + 2]) + _g(f"rotate({v:.2f} 230 92)", ls[k + 1] + ls[k + 3]))
        alas = _g(f"rotate({ala:.2f} 150 240)", ls[k + 4]) + _g(f"rotate({-ala:.2f} 250 240)", ls[k + 5])
        ls[k:k + 6] = [antenas, alas]
        b = 1 + 0.10 * pose.get("brillo", 0)
        ls[k - 1] = _g(f"translate({200 * (1 - b):.2f} {290 * (1 - b):.2f}) scale({b:.3f})", ls[k - 1])
    elif nombre == "nubi" and expr == "triste":
        f = pose.get("gota", 0.0)
        gotas = re.findall(r"<path [^>]*/>", ls[0])
        ls[0] = "".join(f'<g transform="translate(0 {((f + i * 0.37) % 1) * 46 - 14:.1f})" opacity="{math.sin(math.pi * ((f + i * 0.37) % 1)):.2f}">{g}</g>'
                        for i, g in enumerate(gotas))
    elif nombre == "tito":
        k = next(i for i, l in enumerate(ls) if l.startswith('<path d="M92 170'))
        ls[k:k + 4] = [_g(f"rotate({v:.2f} 92 170)", ls[k] + ls[k + 2]) + _g(f"rotate({v * 0.8:.2f} 132 170)", ls[k + 1] + ls[k + 3])]
    elif nombre == "kiki":
        ls[0] = _g(f"rotate({ala:.2f} 176 240)", ls[0])
        ls[1] = _g(f"rotate({-ala:.2f} 218 220)", ls[1])
    return "\n".join(ls)


def _tito_escondido(cerrado: bool) -> str:
    """Tito metido en su casita: la concha en el suelo y, en la entrada, solo sus ojos (revisión del 29 dic: «Tito
    escondió la cabecita» con la cabeza de fuera)."""
    tinta = 'stroke="#1F2A44"'
    ojos = "".join(f'<path d="M{x - 15} 322 Q{x} 334 {x + 15} 322" {tinta} stroke-width="7" fill="none" stroke-linecap="round"/>' if cerrado else
                   f'<circle cx="{x}" cy="320" r="17" fill="#fff" {tinta} stroke-width="5"/><circle cx="{x - 3}" cy="323" r="8" fill="#1F2A44"/>'
                   for x in (106, 150))
    return (f'<path d="M62 388 C62 366 90 358 128 358 L300 358 C340 358 352 372 350 388Z" fill="#C7B3FF" {tinta} stroke-width="9" stroke-linejoin="round"/>'
            f'<circle cx="222" cy="252" r="130" fill="#FF9F43" {tinta} stroke-width="10"/>'
            f'<path d="M236 236 m0 0 a18 18 0 1 1 18 18 a40 40 0 1 1 -48 -44 a64 64 0 1 1 86 72 a86 86 0 0 1 -136 -40" {tinta} stroke-width="8" fill="none" stroke-linecap="round"/>'
            f'<path d="M116 226 a120 120 0 0 1 66 -84" stroke="#FFC98F" stroke-width="12" fill="none" stroke-linecap="round"/>'
            f'<ellipse cx="128" cy="322" rx="66" ry="52" fill="#C7B3FF" {tinta} stroke-width="9"/>{ojos}')


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _parpadeo(t: float, idx: int) -> float:
    """1 abiertos, 0 cerrados. Baja y sube en 5 cuadros; a veces parpadea dos veces seguidas."""
    periodo = 3.3 + idx * 0.7
    u, vuelta = (t + 1.2 + idx * 1.3) % periodo, int((t + 1.2 + idx * 1.3) / periodo)
    for inicio in (0.0, 0.28) if vuelta % 3 == 2 else (0.0,):
        if inicio <= u < inicio + 0.17:
            return min(1.0, abs((u - inicio) / 0.17 - 0.5) * 2.6 - 0.25) if abs((u - inicio) / 0.17 - 0.5) > 0.12 else 0.0
    return 1.0


def _salto(t: float) -> tuple[float, float]:
    """(altura 0..1, estiramiento): se agacha, sube con gravedad, cae y amortigua; luego respira antes de repetir."""
    u = t % 1.45
    if u < 0.20:
        return 0.0, -0.09 * math.sin(math.pi * u / 0.20 / 2)
    if u < 0.80:
        k = (u - 0.20) / 0.60
        return 4 * k * (1 - k), 0.07 * abs(1 - 2 * k) - 0.09 * max(0, 1 - k * 8)
    if u < 1.10:
        k = (u - 0.80) / 0.30
        return 0.0, -0.10 * math.exp(-3 * k) * math.cos(2 * math.pi * k)
    return 0.0, 0.0


SALTO = 135


def _movimiento(nombre: str, accion: str, c: dict, t: float, dur: float, i: int) -> tuple[float, float, float, float]:
    """(dx, dy, giro, estiramiento vertical) del cuerpo."""
    dx = dy = giro = 0.0
    s = 0.016 * math.sin(2 * math.pi * t / 2.1 + i)                        # respira
    if accion == "saltar":
        h, est = _salto(t + i * 0.31)
        dy, s = dy - SALTO * h, s * 0.4 + est
    elif accion == "caminar":
        dx = desplazamiento_caminar(c, t, dur)
        if nombre == "tito":                                               # un caracol se desliza, no da brincos
            s += 0.02 * math.sin(2 * math.pi * t / 0.9)
        else:
            dy, giro = -20 * abs(math.sin(math.pi * t / 0.42)), 3.5 * math.sin(math.pi * t / 0.42)
    elif accion == "volar":
        dx, dy = 26 * math.sin(2 * math.pi * t / 3.3 + i), 28 * math.sin(2 * math.pi * t / 1.65 + i)
        giro = 4 * math.cos(2 * math.pi * t / 3.3 + i)
    elif accion == "temblar":
        dx = 5 * math.sin(2 * math.pi * t * 8) * (0.6 + 0.4 * math.sin(2 * math.pi * t / 1.3))
    elif accion == "bailar":
        giro, dy = 8 * math.sin(2 * math.pi * t / 1.2), -26 * abs(math.sin(2 * math.pi * t / 1.2))
        s += 0.03 * math.cos(4 * math.pi * t / 1.2)
    elif accion == "saludar":
        giro = 3 * math.sin(2 * math.pi * t / 1.6)
    else:
        giro = 1.1 * math.sin(2 * math.pi * t / 3.7 + i * 2)
    if nombre in FLYERS and accion not in ("volar", "caminar"):       # quien camina va por el suelo
        dy += 16 * math.sin(2 * math.pi * t / 2.0 + i)
    return dx, dy, giro, s


def camina(c: dict) -> bool:
    """Quien vuela y en esta escena va a pie (Nubi es una nube: ella nunca)."""
    return c["nombre"] in ("kiki", "lumi") and c.get("accion") == "caminar"


def _alto(c: dict) -> float:
    return BASE_HEIGHT[c["nombre"]] * SIZE.get(c.get("tamano", "normal"), 1.0) * c.get("_k", 1.0)


def _bases(chars: list[dict], casita: list[dict]) -> list[float]:
    """Altura (y) donde se apoya cada personaje. Quien vuela pasa por encima de la cabeza de quien está debajo, y
    cuenta también lo que ese salta."""
    suelo = [(float(c["x"]) * BG_W, PISO - _alto(c) - (SALTO if c.get("accion") == "saltar" else 26 if c.get("accion") == "bailar" else 0), ancho(c["nombre"], c))
             for c in chars if c["nombre"] not in FLYERS] + [(float(o["x"]) * BG_W, GROUND_Y - 500, 520) for o in casita]
    out = []
    for c in chars:
        if c["nombre"] not in FLYERS:
            out.append(PISO + PIE[c["nombre"]] * _alto(c))
            continue
        if camina(c):                          # Kiki caminaba en el aire (revisión del 29 dic, «Kiki camina como Tito»)
            out.append(PISO + 10)
            continue
        y = GROUND_Y - (600 if c["nombre"] == "nubi" else 215)
        for x, top, w in suelo:
            if abs(x - float(c["x"]) * BG_W) < (w + ancho(c["nombre"], c)) / 2 - 20:
                y = min(y, top - 12 + (_alto(c) * 0.25 if c["nombre"] == "nubi" else 0))
        out.append(y)
    return out


def _encimados(a: dict, ya: float, b: dict, yb: float) -> float:
    """Px que se enciman a lo ancho dos que vuelan (0 si uno pasa por encima del otro sin tocarlo)."""
    (a0, a1), (b0, b1) = VISIBLE[a["nombre"]], VISIBLE[b["nombre"]]
    alto = min(ya - _alto(a) * (1 - a1), yb - _alto(b) * (1 - b1)) - max(ya - _alto(a) * (1 - a0), yb - _alto(b) * (1 - b0))
    return max(0.0, (ancho(a["nombre"], a) + ancho(b["nombre"], b)) / 2 - abs(float(a["x"]) - float(b["x"])) * BG_W) if alto > 40 else 0.0


def _aire_libre(chars: list[dict], casita: list[dict]) -> list[float]:
    """Alturas de todos, después de separar a los que vuelan juntos (Nubi tapaba media cara de Kiki)."""
    bases = _bases(chars, casita)
    vuelan = [i for i, c in enumerate(chars) if c["nombre"] in FLYERS]
    for _ in range(6):
        for i in vuelan:
            for j in vuelan:
                a, b = chars[i], chars[j]
                if i == j or float(a["x"]) > float(b["x"]):
                    continue
                falta = _encimados(a, bases[i], b, bases[j])
                if falta > 0:
                    m, n = ancho(a["nombre"], a) / 2 + BORDE, ancho(b["nombre"], b) / 2 + BORDE
                    a["x"] = max(min(float(a["x"]) * BG_W, m), float(a["x"]) * BG_W - falta / 2 - 6) / BG_W
                    b["x"] = min(max(float(b["x"]) * BG_W, BG_W - n), float(b["x"]) * BG_W + falta / 2 + 6) / BG_W
                    bases = _bases(chars, casita)
    return bases


# Parte del dibujo con trazo, de arriba abajo (el resto es transparente)
VISIBLE = {"enty": (0.02, 0.98), "tito": (0.19, 0.94), "lumi": (0.03, 0.95), "kiki": (0.17, 0.97), "nubi": (0.24, 0.73)}


# ---------------- fondo en capas ----------------

CIELO = {"dia": ("#5DBDF7", "#A9E0FF", "#FFF4D2"), "atardecer": ("#8A6FCB", "#FF9C80", "#FFE0A6"), "noche": ("#141A47", "#2B3483", "#7466B4")}
CIELO_NUBLADO = {"dia": ("#7F9AB3", "#B4C7D6", "#E3EAEE"), "atardecer": ("#7F7196", "#BE99A2", "#E9CFC0"), "noche": ("#141A47", "#262E70", "#565596")}
PASTO = {"jardin": ("#8BE05E", "#4FB93A"), "bosque": ("#6CC769", "#36904A"), "estanque": ("#8BE05E", "#4FB93A"),
         "girasoles": ("#A9DE6C", "#6DB445"), "huerto": ("#C4946A", "#8C5E3C"), "colina": ("#9BE272", "#58BC44"),
         "playa": ("#FFE3AC", "#F3C577"), "nieve": ("#FFFFFF", "#CFE0FA"), "cueva": ("#7D6BAE", "#4C3F74")}
SIN_PASTO = ("playa", "nieve", "cueva")
NIEVE_ATARDECER = ("#FFF1EC", "#DDC6EA", "#C9AEDD")      # suelo claro, suelo en sombra, colinas
CRISTALES = ("#8EECF5", "#C77DFF", "#7AF7C3", "#FFB3E6")
COPA = {"bosque": "#3FAE62"}
MARGEN = 220       # lo que sobra a cada lado de una capa para poder mover la cámara


class Capa:
    """Imagen del fondo con su lugar y su profundidad: 0 se mueve con el suelo, 1 no se mueve, < 0 está delante."""

    def __init__(self, img: Image.Image, x0: float, y0: float, escala: float, fondo: float):
        caja = img.getchannel("A").getbbox() or (0, 0, 1, 1)
        self.img, self.escala, self.fondo = img.crop(caja), escala, fondo
        self.x0, self.y0 = x0 + caja[0] / escala, y0 + caja[1] / escala

    def pegar(self, lienzo: Image.Image, cam: tuple[float, float, float], dx: float = 0.0, mece: float = 0.0) -> None:
        k, ox, oy = _proyecta(cam, self.fondo)
        w, h = config.WIDTH, config.HEIGHT
        x = (self.x0 + dx) * k + ox
        y = self.y0 * k + oy
        r = k / self.escala
        a, b = max(0, math.floor(y)), min(h, math.ceil(y + self.img.height * r) + 1)
        if b <= a:
            return
        # el viento inclina la capa sin mover su base
        m = mece / r
        base = y + self.img.height * r
        franja = self.img.transform((w, b - a), Image.AFFINE,
                                    (1 / r, m, -x / r + m * (a - base), 0, 1 / r, (a - y) / r), Image.BILINEAR)
        lienzo.paste(franja, (0, a), franja)


def objetos_libres(props: list[dict], chars: list[dict], bases: list[float]) -> list[dict]:
    """Lo que flota se corre a los lados hasta que nadie lo tapa: el corazón del final quedaba escondido detrás de Lumi
    (revisión del 29 dic). Si no cabe en ninguna parte, se queda donde menos lo tapan."""
    out = [dict(o) for o in props]
    cajas = []
    for c, base in zip(chars, bases):
        x, medio, h = float(c["x"]) * BG_W, ancho(c["nombre"], c) / 2 + (32 if c.get("accion") == "volar" else 8), _alto(c)
        a, b = VISIBLE[c["nombre"]]
        cajas.append((x - medio, base - h * (1 - a) - (SALTO if c.get("accion") == "saltar" else 26), x + medio, base - h * (1 - b) + 26))
    for o in out:
        if not en_aire(o) or o["nombre"].startswith("sombra_"):
            continue
        medio, abajo = _medio_objeto(o), GROUND_Y - 480
        arriba = abajo - CAJA_OBJETO.get(o["nombre"], (70, 140))[1] * ESCALA_OBJETO.get(o.get("tamano", "normal"), 1.0) - 20
        x0 = float(o.get("x", .5)) * BG_W
        orilla = medio + BORDE

        area = 2 * medio * (abajo - arriba)

        def tapa(x: float, s: float) -> float:
            return sum(max(0.0, min(x + medio, k[2]) - max(x - medio, k[0])) * max(0.0, min(abajo - s, k[3]) - max(arriba - s, k[1])) for k in cajas) / area

        lugares = [(min(max(x0 + d, orilla), BG_W - orilla), s) for s in (0, 90, 180, 270, 360) for k in range(0, BG_W, 12) for d in (k, -k)]
        x, s = min(lugares, key=lambda q: (max(0.0, round(tapa(*q) - 0.05, 2)), abs(q[0] - x0) + 1.5 * q[1]))
        o["x"], o["_sube"], o["_tapa"] = x / BG_W, s, tapa(x, s)
        cajas.append((x - medio, arriba - s, x + medio, abajo - s))
    return out


def nubes_libres(nubes: list[Capa], plan: tuple, n: int, dur: float, nubi: tuple | None = None) -> list[Capa]:
    """Las nubes que en ningún momento de la escena quedan detrás de la marca de agua: de cerca, la blanca la borraba
    (revisión del 26 dic). La nube grande que tapa la luna (`sin_luna`) está del otro lado y nunca la toca.
    `nubi`: caja de Nubi en el fondo; una nube blanca detrás de ella se confunde con su cuerpo (revisión del 29 dic)."""
    from .render import MARCA_ANCHO, MARCA_X, MARCA_Y

    aire, lado = 14, config.WIDTH * MARCA_ANCHO
    marca = (MARCA_X - aire, MARCA_Y - aire, MARCA_X + lado + aire, MARCA_Y + lado + aire)

    def choca(nube: Capa, t: float) -> bool:
        k, ox, oy = _proyecta(_camara(plan, t, dur), nube.fondo)
        x, y = (nube.x0 + (n * 6 + t) * 4) * k + ox, nube.y0 * k + oy
        w, h = nube.img.width * k / nube.escala, nube.img.height * k / nube.escala
        zonas = [marca]
        if nubi:
            k, ox, oy = _proyecta(_camara(plan, t, dur))
            zonas.append((nubi[0] * k + ox, nubi[1] * k + oy, nubi[2] * k + ox, nubi[3] * k + oy))
        return any(x < z[2] and x + w > z[0] and y < z[3] and y + h > z[1] for z in zonas)

    return [nube for nube in nubes if not any(choca(nube, dur * u / 4) for u in range(5))]


def _proyecta(cam: tuple[float, float, float], fondo: float = 0.0) -> tuple[float, float, float]:
    """(escala, x, y) para pasar del fondo al cuadro con la cámara (centro x, centro y, zoom)."""
    cx, cy, z = cam
    z = 1 + (z - 1) * (1 - 0.75 * fondo)
    cx, cy = BG_W / 2 + (cx - BG_W / 2) * (1 - fondo), BG_H / 2 + (cy - BG_H / 2) * (1 - fondo)
    k = z * config.WIDTH / BG_W
    return k, config.WIDTH / 2 - cx * k, config.HEIGHT / 2 - cy * k


def _bolas(x, y, s, bolas, corre=(0, 0), k=1.0) -> str:
    return "".join(f'<circle cx="{x + (a + corre[0]) * s:.1f}" cy="{y + (b + corre[1]) * s:.1f}" r="{r * k * s:.1f}"/>' for a, b, r in bolas)


def _arbol(x, y, s, hora, rnd, color="#4CB860") -> str:
    """Mismo árbol redondo de siempre, con un solo contorno por copa, luz del lado del sol y sombra abajo."""
    hoja, tronco = _tono(color, hora), _tono("#A0703E", hora)
    copa = [(0, -300, 150), (-112, -222, 92), (112, -230, 97), (0, -205, 95)]
    luces = "".join(f'<ellipse cx="{x + a * s:.0f}" cy="{y + b * s:.0f}" rx="{r * s:.0f}" ry="{r * .62 * s:.0f}" transform="rotate(24 {x + a * s:.0f} {y + b * s:.0f})"/>'
                    for a, b, r in [(52, -376, 54), (-26, -322, 26), (150, -264, 26), (-122, -254, 22)])
    hojitas = "".join(f'<path d="M{x + a * s:.0f} {y + b * s:.0f} q{12 * s:.0f} {14 * s:.0f} {26 * s:.0f} 0" stroke="{_mezcla(hoja, INK, .32)}" stroke-width="{5 * s:.1f}" fill="none" stroke-linecap="round"/>'
                      for a, b in [(rnd.uniform(-130, 110), rnd.uniform(-350, -180)) for _ in range(7)])
    return (f'<path d="M{x - 30 * s} {y + 46} Q{x - 16 * s} {y - 60 * s} {x - 18 * s} {y - 200 * s} L{x + 18 * s} {y - 200 * s} Q{x + 16 * s} {y - 60 * s} {x + 32 * s} {y + 46}Z" fill="{tronco}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>'
            f'<path d="M{x + 4 * s} {y + 34} Q{x + 8 * s} {y - 60 * s} {x + 6 * s} {y - 130 * s}" stroke="{_mezcla(tronco, "#FFFFFF", .22)}" stroke-width="{9 * s:.0f}" fill="none" stroke-linecap="round"/>'
            f'<g fill="{INK}" stroke="{INK}" stroke-width="17">{_bolas(x, y, s, copa)}</g><g fill="{_mezcla(hoja, INK, .20)}">{_bolas(x, y, s, copa)}</g>'
            f'<g fill="{hoja}">{_bolas(x, y, s, copa, (7, -13), .90)}</g>'
            f'<g fill="{_mezcla(hoja, "#FFF6B0", .32)}">{luces}</g>{hojitas}')


def _arbusto(x, y, s, hora, color) -> str:
    c = _tono(color, hora)
    forma = "".join(f'<circle cx="{x + a * s:.0f}" cy="{y + b * s:.0f}" r="{r * s:.0f}"/>' for a, b, r in [(-80, -20, 56), (-10, -56, 74), (74, -26, 62), (0, 0, 60)])
    return (f'<g fill="{_mezcla(c, INK, .45)}" stroke="{_mezcla(c, INK, .45)}" stroke-width="12">{forma}</g><g fill="{c}">{forma}</g>'
            f'<g fill="{_mezcla(c, "#FFF6B0", .35)}" opacity=".6"><ellipse cx="{x + 12 * s:.0f}" cy="{y - 92 * s:.0f}" rx="{36 * s:.0f}" ry="{18 * s:.0f}"/><ellipse cx="{x + 92 * s:.0f}" cy="{y - 56 * s:.0f}" rx="{24 * s:.0f}" ry="{13 * s:.0f}"/></g>')


def _nube(x, y, s, luz, sombra) -> str:
    bolas = [(-105, -44, 44), (-48, -66, 66), (34, -78, 78), (104, -50, 50)]
    base = lambda y1, h, m: f'<rect x="{x - m * s:.0f}" y="{y - y1 * s:.0f}" width="{2 * m * s:.0f}" height="{h * s:.0f}" rx="{h / 2 * s:.0f}"/>'  # noqa: E731
    return (f'<g fill="{sombra}">{_bolas(x, y, s, bolas)}{base(56, 56, 150)}</g>'
            f'<g fill="{luz}">{_bolas(x, y, s, bolas, (4, -8), .88)}{base(62, 40, 132)}</g>')


def _mata(x, y, s, c) -> str:
    """Mata de pasto de cinco hojas."""
    return "".join(f'<path d="M{x + a * .35 * s:.0f} {y:.0f} Q{x + a * .5 * s:.0f} {y - h * .6 * s:.0f} {x + a * s:.0f} {y - h * s:.0f} Q{x + a * .4 * s + 7 * s:.0f} {y - h * .5 * s:.0f} {x + a * .35 * s + 9 * s:.0f} {y:.0f}Z" fill="{c}"/>'
                   for a, h in [(-26, 26), (-12, 40), (2, 48), (16, 38), (30, 24)])


def _hoja_forma(x, y, largo, ang, c, borde=None) -> str:
    b = f' stroke="{borde}" stroke-width="7" stroke-linejoin="round"' if borde else ""
    return (f'<g transform="translate({x:.0f} {y:.0f}) rotate({ang:.0f})"><path d="M0 0 C{largo * .25:.0f} {-largo * .36:.0f} {largo * .75:.0f} {-largo * .32:.0f} {largo:.0f} 0 '
            f'C{largo * .75:.0f} {largo * .32:.0f} {largo * .25:.0f} {largo * .36:.0f} 0 0Z" fill="{c}"{b}/>'
            f'<path d="M{largo * .08:.0f} 0 L{largo * .82:.0f} 0" stroke="{_mezcla(c, INK, .35)}" stroke-width="{max(3, largo * .035):.0f}" stroke-linecap="round"/></g>')


def _pino(x, y, s, hora) -> str:
    """Pino con nieve en cada piso (nieve)."""
    hoja, tronco, nieve = _tono("#2E8B57", hora), _tono("#A0703E", hora), _tono("#FFFFFF", hora)
    p = [f'<rect x="{x - 20 * s:.0f}" y="{y - 40 * s:.0f}" width="{40 * s:.0f}" height="{40 * s + 46:.0f}" fill="{tronco}" stroke="{INK}" stroke-width="8"/>']
    for i in range(4):
        m, y0, y1 = (150 - i * 30) * s, y - (20 + i * 105) * s, y - (205 + i * 105) * s
        p.append(f'<path d="M{x - m:.0f} {y0:.0f} Q{x - m * .35:.0f} {y0 - 60 * s:.0f} {x:.0f} {y1:.0f} Q{x + m * .35:.0f} {y0 - 60 * s:.0f} {x + m:.0f} {y0:.0f} Q{x:.0f} {y0 + 34 * s:.0f} {x - m:.0f} {y0:.0f}Z" fill="{hoja}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>'
                 f'<path d="M{x - m * .52:.0f} {y0 - 48 * s:.0f} Q{x - m * .22:.0f} {y0 - 85 * s:.0f} {x:.0f} {y1 + 9 * s:.0f} Q{x + m * .22:.0f} {y0 - 85 * s:.0f} {x + m * .52:.0f} {y0 - 48 * s:.0f} q{-m * .16:.0f} {30 * s:.0f} {-m * .33:.0f} 0 q{-m * .19:.0f} {32 * s:.0f} {-m * .38:.0f} 0 q{-m * .16:.0f} {28 * s:.0f} {-m * .33:.0f} 0Z" fill="{nieve}"/>')
    return "".join(p)


def _palmera(x, y, s, hora, lado) -> str:
    """Palmera inclinada hacia el centro (playa). `lado`: 1 si crece hacia la derecha, -1 hacia la izquierda."""
    tronco, hoja = _tono("#B98350", hora), _tono("#4CB860", hora)
    cx, cy = x + 95 * s * lado, y - 560 * s
    p = [f'<path d="M{x - 34 * s:.0f} {y + 40} Q{x - 20 * s:.0f} {y - 300 * s:.0f} {cx - 16 * s:.0f} {cy:.0f} L{cx + 16 * s:.0f} {cy:.0f} Q{x + 24 * s:.0f} {y - 290 * s:.0f} {x + 34 * s:.0f} {y + 40}Z" fill="{tronco}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>']
    for i in range(1, 7):
        u = i / 7
        px, py = x + (cx - x) * u ** 1.7, y + 20 + (cy - y) * u
        p.append(f'<path d="M{px - 20 * s:.0f} {py:.0f} q{20 * s:.0f} {13 * s:.0f} {40 * s:.0f} 0" stroke="{_mezcla(tronco, INK, .35)}" stroke-width="{6 * s:.0f}" fill="none" stroke-linecap="round"/>')
    for ang, largo in [(-150, 250), (-30, 250), (-185, 235), (5, 235), (-112, 215), (-68, 215), (-215, 190), (35, 190)]:
        p.append(_hoja_forma(cx, cy, largo * s, ang, _mezcla(hoja, "#FFF6B0" if ang in (-150, -68, 5) else INK, .10), INK))
    p.append("".join(f'<circle cx="{cx + a * s:.0f}" cy="{cy + 18 * s:.0f}" r="{23 * s:.0f}" fill="{_tono("#8A5A34", hora)}" stroke="{INK}" stroke-width="7"/>' for a in (-22, 22)))
    return "".join(p)


def _cristales(x, y, s, color, contorno=True) -> str:
    """Racimo de tres cristales de colores (cueva)."""
    b = f' stroke="{INK}" stroke-width="7" stroke-linejoin="round"' if contorno else ""
    p = []
    for dx, h, g in [(-46, 130, -17), (48, 112, 19), (0, 205, 0)]:
        p.append(f'<g transform="translate({x + dx * s:.0f} {y:.0f}) rotate({g}) scale({s:.2f})"><path d="M-34 12 L-38 {-h * .68:.0f} L0 {-h} L38 {-h * .68:.0f} L34 12Z" fill="{color}"{b}/>'
                 f'<path d="M6 8 L8 {-h * .64:.0f} L0 {-h + 12:.0f} L31 {-h * .66:.0f} L28 8Z" fill="{_mezcla(color, INK, .22)}"/>'
                 f'<path d="M-24 {-h * .15:.0f} L-26 {-h * .62:.0f}" stroke="#FFFFFF" stroke-width="7" stroke-linecap="round" opacity=".75"/></g>')
    return "".join(p)


def _picos(w0, w, y, alto, paso, rnd, abajo: bool) -> str:
    """Orilla de roca con puntas redondeadas: del techo hacia abajo o del suelo hacia arriba."""
    x, d, k = w0, f"M{w0} {y}", 1 if abajo else -1
    while x < w0 + w:
        a, h = paso * rnd.uniform(.7, 1.3), alto * rnd.uniform(.35, 1)
        d += f" C{x + a * .30:.0f} {y + k * h * .3:.0f} {x + a * .38:.0f} {y + k * h:.0f} {x + a / 2:.0f} {y + k * h:.0f} S{x + a * .70:.0f} {y + k * h * .3:.0f} {x + a:.0f} {y:.0f}"
        x += a
    fin = y - k * 1500
    return f"{d} L{x:.0f} {fin} L{w0} {fin}Z"


@lru_cache(maxsize=4)
def _capas(lugar: str, hora: str, semilla: int, nublado: bool, ocupado: tuple, cielo: str, escala: float,
           lirios: bool = True) -> dict[str, Capa]:
    rnd = random.Random(semilla)
    w0, w = -MARGEN, BG_W + 2 * MARGEN
    a, b, c = (CIELO_NUBLADO if nublado else CIELO)[hora]
    if lugar == "cueva":                                  # adentro no hay cielo: penumbra morada, más clara al fondo
        a, b, c = ("#1C1638", "#43356F", "#8069B4") if hora != "noche" else ("#151130", "#352A5E", "#64539A")
        cielo, nublado = "", True
    sx, sy = sol(hora)
    defs = (f'<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset=".42" stop-color="{b}"/><stop offset=".74" stop-color="{c}"/></linearGradient>'
            f'<radialGradient id="h"><stop offset="0" stop-color="{"#FFF3C4" if hora != "noche" else "#C9D4FF"}" stop-opacity="{.85 if hora != "noche" else .42}"/><stop offset=".35" stop-color="{"#FFE79A" if hora != "noche" else "#AEBBFF"}" stop-opacity="{.35 if hora != "noche" else .16}"/><stop offset="1" stop-color="#FFE79A" stop-opacity="0"/></radialGradient></defs>')
    p = [defs, f'<rect x="{w0}" y="-200" width="{w}" height="{BG_H + 400}" fill="url(#s)"/>']
    if hora == "noche" and lugar != "cueva":
        for _ in range(120):
            r = rnd.choice([1.6, 2.2, 3, 4.2])
            p.append(f'<circle cx="{rnd.uniform(w0, BG_W + MARGEN):.0f}" cy="{rnd.uniform(-60, GROUND_Y - 480):.0f}" r="{r}" fill="#FFF7D6" opacity="{rnd.uniform(.35, .95):.2f}"/>')
    if not nublado and cielo != "sin_luna":
        p.append(f'<circle cx="{sx}" cy="{sy}" r="{620 if hora != "noche" else 460}" fill="url(#h)"/>')
        if hora == "noche":
            p.append(_luna(sx, sy))
        else:
            rayos = "".join(f'<path d="M{sx} {sy} L{sx + 1700 * math.cos(g - .055):.0f} {sy + 1700 * math.sin(g - .055):.0f} L{sx + 1700 * math.cos(g + .055):.0f} {sy + 1700 * math.sin(g + .055):.0f}Z"/>'
                            for g in [1.15 + i * .30 for i in range(7)])
            p.append(f'<g fill="#FFF6CF" opacity=".10">{rayos}</g><circle cx="{sx}" cy="{sy}" r="95" fill="#FFD23F" stroke="{INK}" stroke-width="8"/>'
                     f'<path d="M{sx - 58} {sy - 34} A68 68 0 0 1 {sx - 8} {sy - 67}" stroke="#FFF1B0" stroke-width="13" fill="none" stroke-linecap="round"/>')
    capas = {"cielo": Capa(_raster(_svg(w, BG_H + 400, "".join(p), w0, -200), min(escala, 1.0)), w0, -200, min(escala, 1.0), 1.0)}

    # nubes: en dos alturas, lejos del sol y de la marca de agua
    luz, sombra = {"dia": ("#FFFFFF", "#CFE6F7"), "atardecer": ("#FFE9D6", "#F2A9A0"), "noche": ("#4A549F", "#38418A")}[hora]
    if nublado:
        luz, sombra = {"dia": ("#C9D5DE", "#A3B4C2"), "atardecer": ("#CDB6BC", "#A58E9C"), "noche": ("#3F488C", "#303872")}[hora]
    # (cada una va en su propia capa: la que en esta toma pasaría detrás de la marca no se dibuja; 26 dic)
    nubes = [_nube(rnd.uniform(90, 330), rnd.uniform(560, 680), rnd.uniform(1.0, 1.25), luz, sombra),
             _nube(rnd.uniform(800, 1050), rnd.uniform(660, 800), rnd.uniform(.75, .95), luz, sombra),
             _nube(rnd.uniform(330, 400), rnd.uniform(330, 440), rnd.uniform(.6, .75), luz, sombra),
             _nube(rnd.uniform(-160, -60), rnd.uniform(820, 920), rnd.uniform(.7, .9), luz, sombra)]
    if cielo == "sin_luna":
        nubes.append(_nube(sx, sy + 90, 1.7, luz, sombra))
    if lugar == "cueva":
        nubes = []
    capas["nubes"] = [Capa(_raster(_svg(w, 1200, nube, w0, 0), escala), w0, 0, escala, 0.6) for nube in nubes]

    # colinas: cuanto más lejos, más del color del cielo
    g1, g2 = PASTO[lugar]
    verde = {"huerto": "#6CC26A", "nieve": "#A9C6F0"}.get(lugar, g2)
    bruma = c
    if lugar == "nieve" and hora != "noche":        # la nieve refleja el cielo: azulada de día, rosada al atardecer
        bruma = "#E6F1FF" if hora == "dia" else "#FFD9CF"
    p, olas = [], []
    if cielo == "arcoiris":
        p.append(_arcoiris(BG_W))
    if lugar == "playa":
        mar, orilla = _tono("#2FB4E4", hora), GROUND_Y - 330
        isla = _mezcla(_tono("#5CB86A", hora), c, .55)
        p.append(f'<defs><linearGradient id="m" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{_mezcla(mar, INK, .12)}"/><stop offset="1" stop-color="{_mezcla(mar, "#C9FFF6", .55 if hora != "noche" else .22)}"/></linearGradient></defs>'
                 f'<path d="M120 {orilla + 4} Q200 {orilla - 78} 300 {orilla - 62} Q360 {orilla - 118} 450 {orilla - 50} Q520 {orilla - 34} 560 {orilla + 4}Z" fill="{isla}"/>'
                 f'<rect x="{w0}" y="{orilla}" width="{w}" height="640" fill="url(#m)"/><path d="M{w0} {orilla} H{w0 + w}" stroke="{_mezcla(mar, "#FFFFFF", .6)}" stroke-width="5"/>')
        for i in range(34):                               # brillos del agua; más juntos bajo el sol o la luna
            y = orilla + 16 + rnd.random() ** 1.3 * 260
            x = rnd.gauss(sx, 40 + (y - orilla) * .28) if i % 2 and not nublado else rnd.uniform(w0, w0 + w)
            l = (y - orilla) * .16 + rnd.uniform(14, 34)
            p.append(f'<path d="M{x - l:.0f} {y:.0f} H{x + l:.0f}" stroke="{"#FFF6D0" if i % 2 else "#FFFFFF"}" stroke-width="{4 + (y - orilla) * .018:.0f}" stroke-linecap="round" opacity="{.75 if i % 2 else .4}"/>')
        for k, dy in enumerate((165, 85)):                # olas que van y vienen
            y, a1 = GROUND_Y - dy, 150 + 40 * k
            cresta = f"M{w0} {y} " + " ".join(f"q{a1 / 2} {-30 - 8 * k} {a1} 0" for _ in range(int(w / a1) + 2))
            olas.append(f'<path d="{cresta} V{GROUND_Y + 90} H{w0}Z" fill="{_mezcla(mar, "#C9FFF6", .30 + .22 * k if hora != "noche" else .10 + .08 * k)}"/><path d="{cresta}" stroke="{_tono("#FFFFFF", hora) if hora != "noche" else "#B9C8F0"}" stroke-width="{12 + 5 * k}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    if lugar == "cueva":
        for k, (arriba, alto, suelo, lejos) in enumerate([(640, 330, 470, .30), (520, 300, 300, .62)]):
            roca = _mezcla(c, "#2A2147", lejos)
            p.append(f'<path d="{_picos(w0, w, arriba, alto, 190, rnd, True)}" fill="{roca}"/><path d="{_picos(w0, w, GROUND_Y - suelo * .45, suelo * .8, 210, rnd, False)}" fill="{roca}"/>')
            for _ in range(5):
                x, y, col = rnd.uniform(w0 + 60, BG_W + 160), GROUND_Y - suelo * .45 + 30, rnd.choice(CRISTALES)
                p.append(f'<circle cx="{x:.0f}" cy="{y - 50:.0f}" r="120" fill="{col}" opacity=".13"/><circle cx="{x:.0f}" cy="{y - 50:.0f}" r="70" fill="{col}" opacity=".16"/>'
                         + _cristales(x, y, rnd.uniform(.35, .5) * (1 + .3 * k), _mezcla(col, roca, .30), False))
    for k, (dy, amp, lejos) in enumerate([(430, 90, .62), (315, 70, .36)] if lugar not in ("playa", "cueva") else []):
        base, col = GROUND_Y - dy, _mezcla(NIEVE_ATARDECER[2] if lugar == "nieve" and hora == "atardecer" else _tono(verde, hora), bruma, lejos)
        f = rnd.uniform(0, 6)
        pts = " ".join(f"L{x} {base - amp * math.sin(x / (260 - 40 * k) + f):.0f}" for x in range(w0, w0 + w + 40, 40))
        p.append(f'<path d="M{w0} {GROUND_Y + 200} {pts} L{w0 + w} {GROUND_Y + 200}Z" fill="{col}"/>')
        for x in range(w0 + 30, w0 + w, 95 if k == 0 else 150):      # arbolitos lejanos
            if rnd.random() < .62:
                x2, r = x + rnd.uniform(-25, 25), rnd.uniform(20, 32) * (1 + .5 * k)
                y2 = base - amp * math.sin(x2 / (260 - 40 * k) + f)
                if lugar == "nieve":
                    p.append(f'<path d="M{x2 - r:.0f} {y2 + 8:.0f} L{x2:.0f} {y2 - r * 3:.0f} L{x2 + r:.0f} {y2 + 8:.0f}Z" fill="{_mezcla(_mezcla(_tono("#3C8A72", hora), c, lejos * .8), "#FFFFFF", .12)}"/>'
                             f'<path d="M{x2 - r * .45:.0f} {y2 - r * 1.55:.0f} L{x2:.0f} {y2 - r * 3:.0f} L{x2 + r * .45:.0f} {y2 - r * 1.55:.0f} L{x2:.0f} {y2 - r * 1.9:.0f}Z" fill="{_mezcla(col, "#FFFFFF", .55)}"/>')
                    continue
                p.append(f'<g fill="{_mezcla(col, INK, .13)}"><rect x="{x2 - 3:.0f}" y="{y2 - 8:.0f}" width="6" height="26"/><ellipse cx="{x2:.0f}" cy="{y2 - r:.0f}" rx="{r * .82:.0f}" ry="{r * 1.15:.0f}"/></g>')
    y0 = 400 if lugar != "cueva" else -200                                        # la pared de la cueva llega hasta el techo
    capas["colinas"] = Capa(_raster(_svg(w, 1900 - y0, "".join(p), w0, y0), escala), w0, y0, escala, 0.4)

    if olas:
        capas["olas"] = Capa(_raster(_svg(w, 400, "".join(olas), w0, GROUND_Y - 260), escala), w0, GROUND_Y - 260, escala, 0.2)

    # árboles y arbustos, a los lados
    p = []
    if lugar == "nieve":
        for x, s in [(215, .72), (BG_W - 235, .70), (-30, 1.12), (BG_W + 15, 1.2)]:
            p.append(_pino(x + rnd.uniform(-22, 22), GROUND_Y - 6, s * rnd.uniform(.95, 1.06), hora))
    elif lugar == "playa":
        p += [_palmera(-20, GROUND_Y - 4, 1.05, hora, 1), _palmera(BG_W + 30, GROUND_Y - 4, .92, hora, -1)]
    elif lugar == "cueva":
        for x, s in [(60, 1.25), (250, .72), (BG_W - 210, .82), (BG_W - 30, 1.35)]:
            col = CRISTALES[rnd.randrange(4)]
            p.append("".join(f'<circle cx="{x}" cy="{GROUND_Y - 90 * s:.0f}" r="{q * s:.0f}" fill="{col}" opacity=".10"/>' for q in (240, 180, 125))
                     + _cristales(x, GROUND_Y - 6, s, _mezcla(col, "#2B3483", .18) if hora == "noche" else col))
    elif lugar != "girasoles":
        copa = COPA.get(lugar, "#4CB860")
        lados = [(-60, 1.05), (BG_W + 20, 1.15)] + ([(230, .8), (BG_W - 250, .78)] if lugar == "bosque" else [])
        for x, s in sorted(lados, key=lambda v: v[1]):
            p.append(_arbol(x + rnd.uniform(-30, 30), GROUND_Y - 4, s * rnd.uniform(.94, 1.08), hora, rnd, copa))
    for x in (rnd.uniform(110, 190), rnd.uniform(520, 640), rnd.uniform(930, 1010)) if lugar not in SIN_PASTO else ():
        p.append(_arbusto(x, GROUND_Y - 22, rnd.uniform(.7, 1.0), hora, _mezcla(g2 if lugar != "huerto" else "#5DB45C", "#2E8B57", .35)))
    if lugar == "girasoles":
        for i in range(7):
            p.append(_sunflower(-20 + i * 205 + rnd.uniform(-25, 25), GROUND_Y + rnd.uniform(10, 40), rnd.uniform(1.0, 1.3), hora if hora == "noche" else "dia"))
    capas["arboles"] = Capa(_raster(_svg(w, 900, "".join(p), w0, GROUND_Y - 800), escala), w0, GROUND_Y - 800, escala, 0.12)

    # suelo
    c1, c2 = NIEVE_ATARDECER[:2] if lugar == "nieve" and hora == "atardecer" else (_tono(g1, hora), _tono(g2, hora))
    borde = _mezcla(c2, INK, .30 if lugar != "nieve" else .18)
    curva = lambda y, h: f'M{w0} {y} Q{BG_W / 2} {y - h} {w0 + w} {y}'  # noqa: E731
    p = [f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient></defs>',
         f'<path d="{curva(GROUND_Y + 10, 90)} L{w0 + w} {BG_H + 300} L{w0} {BG_H + 300}Z" fill="url(#g)"/><path d="{curva(GROUND_Y + 10, 90)}" stroke="{borde}" stroke-width="5" fill="none"/>']
    for y, h, o in [(GROUND_Y + 130, 60, .16), (GROUND_Y + 330, 50, .14)]:       # lomas suaves
        p.append(f'<path d="{curva(y, h)} L{w0 + w} {BG_H + 300} L{w0} {BG_H + 300}Z" fill="{_mezcla(c2, INK, .25)}" opacity="{o}"/>')
    for _ in range(9):
        x, y = rnd.uniform(w0, w0 + w), rnd.uniform(GROUND_Y + 50, BG_H)
        p.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{rnd.uniform(90, 190):.0f}" ry="{rnd.uniform(10, 20):.0f}" fill="{_mezcla(c1, "#FFF6B0", .4)}" opacity=".22"/>')
    if lugar == "huerto":                                                         # surcos
        for i in range(5):
            p.append(f'<path d="{curva(GROUND_Y + 70 + i * 88 + i * i * 6, 50)}" stroke="{_mezcla(c2, INK, .3)}" stroke-width="{7 + i * 2}" fill="none" opacity=".35"/>')
    if lugar == "playa":                                                          # arena mojada y ondas del viento
        p.append(f'<path d="{curva(GROUND_Y + 14, 90)}" stroke="{_mezcla(c2, INK, .16)}" stroke-width="22" fill="none"/><path d="{curva(GROUND_Y - 2, 90)}" stroke="{_mezcla("#FFFFFF", c1, .15)}" stroke-width="12" fill="none"/>')
        for _ in range(16):
            x, y, l = rnd.uniform(w0, BG_W), rnd.uniform(GROUND_Y + 70, BG_H), rnd.uniform(60, 130)
            p.append(f'<path d="M{x:.0f} {y:.0f} q{l / 4:.0f} -12 {l / 2:.0f} 0 t{l / 2:.0f} 0" stroke="{_mezcla(c2, INK, .18)}" stroke-width="5" fill="none" stroke-linecap="round" opacity=".5"/>')
        for _ in range(60):
            p.append(f'<circle cx="{rnd.uniform(w0, w0 + w):.0f}" cy="{rnd.uniform(GROUND_Y + 40, BG_H + 60):.0f}" r="{rnd.uniform(2, 4):.1f}" fill="{_mezcla(c2, INK, .30)}" opacity=".5"/>')
    elif lugar == "nieve":                                                        # montoncitos y destellos
        for _ in range(9):
            x, y, l = rnd.uniform(w0, w0 + w), rnd.uniform(GROUND_Y + 60, BG_H), rnd.uniform(80, 150)
            p.append(f'<path d="M{x - l:.0f} {y:.0f} Q{x - l * .5:.0f} {y - l * .34:.0f} {x:.0f} {y - l * .32:.0f} T{x + l:.0f} {y:.0f} Q{x:.0f} {y + 16:.0f} {x - l:.0f} {y:.0f}Z" fill="{_mezcla(c1, c2, .25)}"/><path d="M{x - l:.0f} {y:.0f} Q{x:.0f} {y + 18:.0f} {x + l:.0f} {y:.0f}" stroke="{_mezcla(c2, INK, .13)}" stroke-width="7" fill="none" stroke-linecap="round"/>')
        for _ in range(26):
            x, y, l = rnd.uniform(w0, w0 + w), rnd.uniform(GROUND_Y + 30, BG_H), rnd.uniform(7, 14)
            p.append(f'<path d="M{x - l:.0f} {y:.0f} Q{x:.0f} {y:.0f} {x:.0f} {y - l:.0f} Q{x:.0f} {y:.0f} {x + l:.0f} {y:.0f} Q{x:.0f} {y:.0f} {x:.0f} {y + l:.0f} Q{x:.0f} {y:.0f} {x - l:.0f} {y:.0f}Z" fill="#FFFFFF" opacity=".9"/>')
    elif lugar == "cueva":                                                        # piedras planas y reflejos de los cristales
        for _ in range(12):
            x, y, l = rnd.uniform(w0, w0 + w), rnd.uniform(GROUND_Y + 60, BG_H + 40), rnd.uniform(40, 95)
            p.append(f'<ellipse cx="{x:.0f}" cy="{y + 7:.0f}" rx="{l:.0f}" ry="{l * .24:.0f}" fill="{_mezcla(c2, INK, .35)}" opacity=".6"/><ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{l:.0f}" ry="{l * .24:.0f}" fill="{_mezcla(c1, c2, .35)}"/>')
        for _ in range(7):
            p.append(f'<ellipse cx="{rnd.uniform(0, BG_W):.0f}" cy="{rnd.uniform(GROUND_Y + 60, BG_H):.0f}" rx="{rnd.uniform(90, 170):.0f}" ry="18" fill="{rnd.choice(CRISTALES)}" opacity=".16"/>')
    for x in range(w0, w0 + w, 38) if lugar not in SIN_PASTO else ():                                              # orilla de pasto sobre el horizonte
        if lugar != "huerto" or rnd.random() < .35:
            u = (x - w0) / w
            y = GROUND_Y + 16 - 2 * u * (1 - u) * 90
            p.append(_mata(x + rnd.uniform(-14, 14), y, rnd.uniform(.6, 1.05), borde))
    cajas = list(ocupado)
    medio = 420
    if lugar == "estanque":
        agua = _tono("#6FD3F7", hora)
        cx, cy = BG_W / 2, GROUND_Y + 330
        cajas.append((cx - medio, cy - 110, cx + medio, cy + 230))
        p.append(f'<ellipse cx="{cx}" cy="{cy + 8}" rx="{medio + 20}" ry="122" fill="{_mezcla(c2, INK, .35)}"/><ellipse cx="{cx}" cy="{cy}" rx="{medio}" ry="110" fill="{agua}" stroke="{INK}" stroke-width="9"/>'
                 f'<ellipse cx="{cx + 30}" cy="{cy - 26}" rx="{medio - 90}" ry="62" fill="{_mezcla(agua, c, .55)}" opacity=".6"/>')
        # con hojas en la escena no hay hojas de lirio: «una, dos, tres» hojitas se contaban como cinco (31 dic)
        for x, y, r in [(cx - 160, cy - 10, 70), (cx + 190, cy + 20, 60)] if lirios else ():
            p.append(f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r * .31:.0f}" fill="{_tono("#5CC93C", hora)}" stroke="{INK}" stroke-width="6"/>')

    def adorno(an, al, y0, y1, s0, s1):
        for _ in range(25):
            x, y, s = rnd.uniform(20, BG_W - 20), rnd.uniform(y0, y1), rnd.uniform(s0, s1)
            q = (x - an * s / 2, y - al * s, x + an * s / 2, y)
            if not any(q[0] < k[2] and k[0] < q[2] and q[1] < k[3] and k[1] < q[3] for k in cajas):
                cajas.append(q)
                return x, y, s
        return None

    cosas = []
    for _ in range({"huerto": 4, "bosque": 4, "girasoles": 0, "playa": 4, "nieve": 0, "cueva": 3}.get(lugar, 8)):
        an, al = {"huerto": (160, 140), "bosque": (170, 130), "playa": (90, 90), "cueva": (150, 130)}.get(lugar, (80, 135))
        q = adorno(an, al, GROUND_Y + 60, BG_H - 60, .7, 1.05)
        if q:
            cosas.append(q)
    for x, y, s in sorted(cosas, key=lambda q: q[1]):
        p.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{(60 if lugar in ("huerto", "bosque") else 24) * s:.0f}" ry="{9 * s:.0f}" fill="{INK}" opacity=".22"/>')
        p.append(_pumpkin(x, y, s, "dia").replace("#FF9F43", _mezcla("#FF9F43", "#3A3570", .34) if hora == "noche" else _tono("#FF9F43", hora)) if lugar == "huerto" else _mushroom(x, y, s, hora) if lugar == "bosque"
                 else _estrella_mar(x, y, s, hora) if lugar == "playa" else _cristales(x, y - 8, s * .62, rnd.choice(CRISTALES)) if lugar == "cueva"
                 else _flower(x, y, s, rnd.choice(["#FF8FA3", "#FFD166", "#C77DFF", "#FFFFFF", "#4CC9F0"]), hora))
    for _ in range(0 if lugar in SIN_PASTO else 26 if lugar != "huerto" else 9):
        x, y = rnd.uniform(w0, w0 + w), rnd.uniform(GROUND_Y + 40, BG_H - 20)
        if not any(k[0] < x < k[2] and k[1] < y < k[3] + 30 for k in cajas):
            p.append(_mata(x, y, rnd.uniform(.6, 1.0), _mezcla(_tono("#5CB84A", hora) if lugar == "huerto" else c2, INK, .14)))
    capas["suelo"] = Capa(_raster(_svg(w, BG_H + 300 - GROUND_Y + 120, "".join(p), w0, GROUND_Y - 120), escala), w0, GROUND_Y - 120, escala, 0.0)

    # hojas cercanas y fuera de foco: abajo en las esquinas y arriba en la orilla
    oscuro = _mezcla(_tono("#3E9C4A", hora), INK, .30 if hora != "noche" else .45)
    p = []
    for lado in (0, 1):
        x0 = -30 if lado == 0 else BG_W + 30
        for i in range(6):
            g = -90 + (1 if lado == 0 else -1) * (8 + i * 13)
            p.append(_hoja_forma(x0 + (1 if lado == 0 else -1) * i * 34, BG_H + 90, rnd.uniform(190, 260) - i * 18, g, _mezcla(oscuro, "#8BE05E", rnd.uniform(0, .22))))
    for i in range(13):
        x = -120 + i * 118 + rnd.uniform(-20, 20)
        p.append(_hoja_forma(x, -46, rnd.uniform(120, 175), rnd.uniform(55, 125), _mezcla(oscuro, "#8BE05E", rnd.uniform(0, .18))))
    if lugar == "nieve":                       # ramas de pino con nieve arriba y montones de nieve abajo
        verde, nieve = _mezcla(_tono("#2E8B57", hora), INK, .30), _tono("#F2F7FF", hora)
        p = [f'<ellipse cx="{x}" cy="{BG_H + 40}" rx="330" ry="120" fill="{nieve}"/>' for x in (-60, BG_W + 60)]
        for x0, lado in ((-90, 1), (BG_W + 90, -1)):
            for i in range(17):
                x, y = x0 + lado * i * 24, -34 + i * 5
                p.append(f'<path d="M{x} {y} l{lado * 46} {120 - i * 4} M{x} {y} l{lado * -8} {130 - i * 5}" stroke="{_mezcla(verde, "#8FD6B0", rnd.uniform(0, .2))}" stroke-width="17" stroke-linecap="round"/>')
            p.append(f'<path d="M{x0} -44 L{x0 + lado * 400} 48" stroke="{nieve}" stroke-width="36" stroke-linecap="round"/>')
    elif lugar == "cueva":                     # roca oscura: techo con puntas y dos piedras en las esquinas
        roca = "#1A1430"
        p = [f'<path d="{_picos(w0, w, -30, 190, 150, rnd, True)}" fill="{roca}"/>', *(f'<ellipse cx="{x}" cy="{BG_H + 70}" rx="300" ry="150" fill="{roca}"/>' for x in (-90, BG_W + 90))]
    e = min(escala, 1.0) / 2
    img = _raster(_svg(w, BG_H + 400, "".join(p), w0, -100), e).filter(ImageFilter.GaussianBlur(3))
    capas["cerca"] = Capa(img, w0, -100, e, -0.12)
    return capas


# ---------------- objetos nuevos ----------------

def casita_svg(hora: str) -> str:
    """Casita de hojas rojas, amarillas y cafés, con su puerta iluminada."""
    rnd = random.Random(5)
    p = [f'<path d="M70 610 C60 330 180 120 350 60 C520 120 640 330 630 610Z" fill="{_tono("#8A5A34", hora)}" stroke="{INK}" stroke-width="10" stroke-linejoin="round"/>']
    for fila in range(6):                        # de abajo arriba, como tejas
        y = 566 - fila * 92
        medio = 285 * math.sqrt(max(0.0, 1 - ((566 - y) / 560) ** 1.9))
        n = max(2, round(medio * 2 / 84))
        for i in range(n + 1):
            x = 350 - medio + 2 * medio * i / n
            if fila == 0 and abs(x - 350) < 125:       # aquí va la puerta
                continue
            c = ["#E4573D", "#FFC93C", "#A9713F", "#FF9F43"][(i * 3 + fila * 2 + rnd.randint(0, 1)) % 4]
            p.append(_hoja_forma(x, y - 70, 138, 90 + (350 - x) * .10 + rnd.uniform(-9, 9), _tono(c, hora), INK))
    p.append(f'<path d="M250 612 L250 470 A100 100 0 0 1 450 470 L450 612Z" fill="#5A3A28" stroke="{INK}" stroke-width="10"/>'
             f'<path d="M272 612 L272 476 A78 78 0 0 1 428 476 L428 612Z" fill="#FFCF70"/><path d="M300 612 L300 490 A50 54 0 0 1 400 490 L400 612Z" fill="#FFE9AE"/>'
             + _hoja_forma(350, 66, 100, -120, _tono("#7ED957", hora), INK) + _hoja_forma(350, 66, 100, -58, _tono("#5CC93C", hora), INK))
    return "".join(p)


@lru_cache(maxsize=4)
def _casita(hora: str, escala: float) -> Image.Image:
    """La casita en su caja de 860×720, apoyada abajo."""
    return _raster(_svg(860, 720, casita_svg(hora), -80, -80), escala)


# ---------------- clima ----------------

@lru_cache(maxsize=32)
def _hoja_suelta(c: str, giro: int, volteo: int, desenfoque: int) -> Image.Image:
    img = _raster(_svg(120, 120, f'<g transform="translate(60 60) rotate({giro * 15}) scale(1 {max(.25, abs(math.cos(volteo * math.pi / 8))):.2f}) translate(-60 -60)">{_hoja_forma(12, 60, 96, 0, c, INK)}</g>'))
    return img.filter(ImageFilter.GaussianBlur(desenfoque)) if desenfoque else img


@lru_cache(maxsize=4)
def _brillo(r: int, c: tuple[int, int, int]) -> Image.Image:
    a = Image.radial_gradient("L").resize((2 * r, 2 * r))
    a = a.point([int(255 * max(0, 1 - v / 180) ** 2.2) for v in range(256)])
    img = Image.new("RGBA", a.size, (*c, 0))
    img.putalpha(a)
    return img


def _con_alfa(img: Image.Image, k: float) -> Image.Image:
    img = img.copy()
    img.putalpha(img.getchannel("A").point([int(v * k) for v in range(256)]))
    return img


def _clima(lienzo: Image.Image, clase: str, t: float, semilla: int, delante: bool) -> None:
    """Todo lo que cae o flota va detrás de los personajes; delante solo pasan unas hojas borrosas por las orillas."""
    W, H = config.WIDTH, config.HEIGHT
    rnd = random.Random(semilla + delante * 7)
    if clase == "hojas":
        for i in range(3 if delante else 13):
            x0, y0, v, f = rnd.random(), rnd.random(), rnd.uniform(.8, 1.2), rnd.uniform(0, 6)
            c = rnd.choice(["#FF9F43", "#E4573D", "#FFC93C", "#C98544"])
            s = rnd.uniform(1.0, 1.3) if delante else rnd.uniform(.38, .72)
            y = (y0 * (H + 200) + t * (250 if delante else 95) * v) % (H + 200) - 100
            x = (x0 * 90 if i % 2 else W - x0 * 90) if delante else x0 * W + 60 * math.sin(t * 1.1 * v + f)
            hoja = _hoja_suelta(c, int(t * 3 * v + f * 4 + 40 * math.sin(t * .4 + f) / 15) % 24, int(t * 4 * v + f) % 16, 5 if delante else 0)
            hoja = hoja.resize((int(120 * s), int(120 * s)), Image.BILINEAR)
            lienzo.paste(hoja, (int(x - hoja.width / 2), int(y - hoja.height / 2)), hoja)
    elif clase == "luciernagas" and not delante:
        for i in range(18):
            x = rnd.uniform(0, W) + 55 * math.sin(t * rnd.uniform(.5, .9) + i)
            y = rnd.uniform(H * .32, H * .86) + 40 * math.sin(t * rnd.uniform(.7, 1.2) + i * 2)
            k = .25 + .75 * max(0.0, math.sin(t * rnd.uniform(1.3, 2.2) + i)) ** 1.5
            r = rnd.choice([26, 36, 48])
            halo, punto = _con_alfa(_brillo(r, (255, 236, 130)), k * .8), _con_alfa(_brillo(r // 3, (255, 253, 224)), k)
            lienzo.paste(halo, (int(x - r), int(y - r)), halo)
            lienzo.paste(punto, (int(x - r // 3), int(y - r // 3)), punto)
    elif clase == "lluvia":
        capa = Image.new("RGBA", (W, H), (190, 220, 245, 0))
        d = ImageDraw.Draw(capa)
        for i in range(26 if delante else 90):
            v = rnd.uniform(.85, 1.15)
            y, x = (rnd.uniform(0, H) + t * (2300 if delante else 1500) * v) % (H + 120) - 60, rnd.uniform(0, W + 160)
            x -= y * .07
            largo = 78 if delante else 42
            d.line((x, y, x - largo * .07, y + largo), fill=(200, 228, 250, 95 if delante else 120), width=4 if delante else 3)
        lienzo.paste(capa, (0, 0), capa)
    elif clase not in ("hojas", "luciernagas", "lluvia", "", None, "despejado") and not delante:
        _weather(lienzo, clase, t, semilla)


# ---------------- cámara ----------------

def _plan(spec: dict, chars: list[dict], props: list[dict], bases: list[float], n: int) -> tuple:
    """Encuadre de la escena: el más cercano en el que caben todos los personajes y objetos con aire alrededor."""
    x0, y0, x1, y1 = BG_W, BG_H, 0.0, 0.0
    for c, base in zip(chars, bases):
        x, h, medio = float(c["x"]) * BG_W, _alto(c), ancho(c["nombre"], c) / 2 * (1.08 if c["nombre"] == "tito" else 1)   # la cola
        a, b = VISIBLE[c["nombre"]]
        mx = 32 if c.get("accion") == "volar" else 10
        if c.get("accion") == "caminar":
            mx = 0.15 * BG_W
        sube = SALTO if c.get("accion") == "saltar" else 34
        x0, x1 = min(x0, x - medio - mx), max(x1, x + medio + mx)
        y0, y1 = min(y0, base - h * (1 - a) - sube), max(y1, base - h * (1 - b) + 20)
    for o in props:
        x, m = float(o.get("x", .5)) * BG_W, (330 if o["nombre"] == "casita_hojas" else _medio_objeto(o))
        x0, x1 = min(x0, x - m), max(x1, x + m)
        y0 = min(y0, GROUND_Y - 560 if o["nombre"] == "casita_hojas" else GROUND_Y - 1130 if o["nombre"].startswith("sombra_") else GROUND_Y - 760 - o.get("_sube", 0) if en_aire(o) else y0)
        y1 = max(y1, AGUA_Y + 40 if o.get("lugar") == "agua" else AGUA_Y + FONDO_AGUA + 20 if o.get("lugar") == "fondo" else piso_objeto(o) if en_suelo(o) else y1)
    # arriba quedan libres el sol y la marca de agua (TECHO) y abajo la zona de los botones (18 %); si alguien vuela muy
    # alto, la cámara se aleja un poco más que el fondo de siempre
    ancho_px, alto_px = x1 - x0 + 2 * AIRE, max((max(y1, PISO if y1 > GROUND_Y else 0) + 30 - y0) / (0.815 - TECHO / config.HEIGHT), 700)
    z = min(ZOOM_MAX, max(1.0, BG_W / ancho_px), max(ZOOM_MIN, BG_H / alto_px))
    zs = (max(min(z, 1.0), z - MOVIMIENTO), z)
    return (zs if n % 2 == 0 else zs[::-1]), (x0 + x1) / 2, (y0, y1)


def _camara(plan: tuple, t: float, dur: float) -> tuple[float, float, float]:
    (z0, z1), cx, (y0, y1) = plan
    z = z0 + (z1 - z0) * _suave(t / max(dur, .1))
    vw, vh = BG_W / z, BG_H / z
    pies = PISO + 30 if y1 > GROUND_Y else y1 + 0.16 * vh      # sin nadie en el suelo, el grupo va al centro
    cy = pies - 0.315 * vh
    if y1 <= GROUND_Y:
        cy = (y0 + y1) / 2 + 0.04 * vh
    cx = min(max(cx, vw / 2), BG_W - vw / 2) if vw < BG_W else BG_W / 2
    if y1 <= GROUND_Y:
        cy = min(cy, y0 + vh * (0.5 - TECHO / config.HEIGHT))
    return cx, min(max(cy, vh / 2 - 180), BG_H - vh / 2 + 180), z


# ---------------- cuadro ----------------

@lru_cache(maxsize=1)
def _sombra() -> Image.Image:
    g = Image.radial_gradient("L").resize((256, 64))
    img = Image.new("RGBA", g.size, (24, 34, 66, 0))
    img.putalpha(g.point([int(150 * max(0.0, 1 - v / 181) ** 0.9) for v in range(256)]))
    return img


def _pon_sombra(lienzo, x, y, w, k, fuerza=1.0):
    s = _con_alfa(_sombra().resize((max(2, int(w * k)), max(2, int(w * k * .17))), Image.BILINEAR), fuerza)
    lienzo.paste(s, (int(x - s.width / 2), int(y - s.height / 2)), s)


def _pon(lienzo: Image.Image, img: Image.Image, x: float, y: float) -> None:
    lienzo.paste(img, (round(x), round(y)), img)


def actua(c: dict, base: float, t: float, dur: float, i: int, voz: float, objetivo: float | None) -> dict:
    """Dónde está y cómo actúa un personaje en el instante `t` (px del fondo y grados). Lo usan el 2D y el 3D."""
    nombre, accion, expr = c["nombre"], c.get("accion", "quieto"), c.get("expresion", "feliz")
    dx, dy, giro, s = _movimiento(nombre, accion, c, t, dur, i)
    antes = _movimiento(nombre, accion, c, max(0, t - 0.1), dur, i)       # lo suelto (hojas, antenas) llega tarde
    x, y, h = float(c["x"]) * BG_W + dx, base + dy, _alto(c)
    izquierda = c.get("mirar", "derecha") == "izquierda"
    voltea = izquierda != (nombre in MIRAN_IZQUIERDA)
    signo = -1 if voltea else 1
    arrastre = max(-13, min(13, -(dx - antes[0]) * .35 * signo - (giro - antes[2]) * 1.6 * signo))
    pose = {"ojos": _parpadeo(t, i), "voz": voz,
            "vaiven": 3.4 * math.sin(2 * math.pi * t / 2.4 + i) + arrastre,
            "hoja": 2.5 * math.sin(2 * math.pi * t / 1.7 + i) + max(-15, min(15, (dy - antes[1]) * .28)),
            "hombros": 3 * math.sin(2 * math.pi * t / 2.1 + i) + (14 if accion == "saltar" and dy < -20 else 0),
            "brillo": math.sin(2 * math.pi * t / 1.9), "gota": t / 1.1,
            "ala": (15 * math.sin(2 * math.pi * t * 6.3) if nombre == "kiki" else 9 * math.sin(2 * math.pi * t * 4.1))}
    if expr == "dormido":                   # dormida, las alas solo respiran: seguían aleteando a toda velocidad (28 dic)
        pose["ala"] = 2 * math.sin(2 * math.pi * t / 2.6)
    if c.get("escondido"):
        pose["escondido"] = True
    if c.get("hojita") == "caida":          # Enty triste o malito: la voz dice que su hojita está caída (27 dic)
        pose["hoja"] = 58 + 0.4 * pose["hoja"]
    if accion == "saludar" and nombre == "enty":
        pose["brazo"] = (4 if expr in ("risa", "sorpresa") else 62) + 18 * math.sin(2 * math.pi * t / .55)
    if objetivo is not None and abs(objetivo - x) > 60:
        pose["mirada"] = round(5 * (1 if objetivo > x else -1) * signo * _suave(t / .4), 1)
    return {"x": x, "y": y, "h": h, "giro": giro, "s": s, "signo": signo, "pose": pose}


def _pon_personaje(lienzo, c, base, t, dur, i, cam, voz, objetivo) -> tuple[float, float]:
    nombre, expr = c["nombre"], c.get("expresion", "feliz")
    k, ox, oy = _proyecta(cam)
    a = actua(c, base, t, dur, i, voz, objetivo)
    x, y, h, giro, s, signo, pose = (a[q] for q in ("x", "y", "h", "giro", "s", "signo", "pose"))
    pose["ojos"], pose["voz"] = round(pose["ojos"], 1), round(pose["voz"], 1)
    # caja con lugar para antenas, alas y brazos en movimiento; el dibujo se apoya en (x, y)
    m, e = 70, h * k / 420
    px, py = x * k + ox, y * k + oy
    ix, iy = math.floor(px), math.floor(py)
    W, H = 400 + 2 * m, 420 + 2 * m
    apoyo = "translate(200 420)"
    cuerpo = _g(f"translate({(px - ix) / e:.2f} {(py - iy) / e:.2f}) {apoyo} rotate({giro:.2f}) scale({signo * (1 - s * .6):.4f} {1 + s:.4f}) translate(-200 -420)", dibujo(nombre, expr, pose))
    img = _raster(_svg(W, H, cuerpo, -m, -m), e)
    lienzo.paste(img, (ix - round((200 + m) * e), iy - round((420 + m) * e)), img)
    return x, y - h * (1 + s) * (1 - CORONILLA[nombre])


@lru_cache(maxsize=64)
def _objeto(nombre: str, escala: float, hora: str, color: str | None) -> Image.Image:
    """El dibujo de un objeto del cuento. De noche baja solo un poco: es lo que la voz nombra, y con el tono de noche
    completo una fresa salía morada y no se reconocía (revisión del 26 dic)."""
    dia = prop(nombre, escala, "dia", color)
    return dia if hora != "noche" else Image.blend(dia, prop(nombre, escala, "noche", color), .35)


HOJA_PUESTA = 46      # lo que baja una hoja que va de sombrero, para que descanse en la cabeza


def _mueve(o: dict, t: float, dur: float) -> tuple[float, float, float]:
    """Cuánto se corre un objeto (x, y) y cuánto crece según su campo `mueve`. La voz decía «subió, subió y subió» o «la
    estrella crece y se achica» y el objeto estaba quieto (revisión del 1 ene). Al final queda en su lugar de siempre, así
    que ni tapa los subtítulos ni se sale del cuadro."""
    modo, u = o.get("mueve"), min(1.0, max(0.0, t / max(.1, dur)))
    if modo == "sube":                       # del suelo a lo alto, meciéndose
        return 16 * math.sin(2 * math.pi * t / 1.9), 330 * (1 - min(1.0, u / .8)) ** 1.6, 1.0
    if modo == "respira":                    # crece al meter aire y se achica al sacarlo
        return 0.0, 0.0, 1 + .24 * math.sin(2 * math.pi * t / 4.0)
    if modo == "salta":
        return 0.0, -120 * abs(math.sin(math.pi * t / .8)), 1.0
    if modo == "se_va":                      # se aleja despacito por el agua, hacia la orilla que le queda más lejos
        lado = -1 if float(o.get("x", .5)) >= .5 else 1
        return lado * 210 * u, 0.0, 1 - .30 * u
    if modo == "cruza":                      # cruza el cielo en diagonal y se queda brillando
        v = 1 - (1 - min(1.0, u / .55)) ** 2
        return (-430 if float(o.get("x", .5)) >= .5 else 430) * (1 - v), -110 * (1 - v), 1.0
    return 0.0, 0.0, 1.0


def _pon_objetos(lienzo, props, t, hora, cam, aire, cabezas=(), dur=4.0):
    k, ox, oy = _proyecta(cam)
    for i, o in enumerate(props):
        if o["nombre"] == "casita_hojas" or en_aire(o) != aire:
            continue
        x, lugar = float(o.get("x", .5)) * BG_W, LUGARES_OBJETO.get(o.get("lugar", "suelo"), "suelo")
        y = piso_objeto(o)
        if o["nombre"] == "cangrejo":        # la concha que camina, camina: pasitos de lado
            x, y = x + 26 * math.sin(2 * math.pi * t / 3.6), y - 5 * abs(math.sin(2 * math.pi * t / 0.45))
        if aire:
            y = GROUND_Y - (690 if o["nombre"].startswith("sombra_") else 500 + o.get("_sube", 0)) + 20 * math.sin(2 * math.pi * t / 2.4 + i)
        elif lugar == "cabeza" and cabezas:
            x, y = min(cabezas, key=lambda q: abs(q[0] - x))
            if o["nombre"] == "hoja":        # la hoja va puesta como gorro: flotaba arriba de la cabeza de Kiki (30 dic)
                y += HOJA_PUESTA * escala_objeto(o)
        elif lugar == "agua":
            x = x + _mueve(o, t, dur)[0]
            x, y = min(max(x, BG_W / 2 - AGUA_MEDIO), BG_W / 2 + AGUA_MEDIO), AGUA_Y + 7 * math.sin(2 * math.pi * t / 1.8 + i)
        elif lugar == "fondo":
            x, y = min(max(x, BG_W / 2 - AGUA_MEDIO), BG_W / 2 + AGUA_MEDIO), AGUA_Y + FONDO_AGUA
        else:
            _pon_sombra(lienzo, x * k + ox, y * k + oy - 2, _medio_objeto(o) * 2.2, k, .9)
        mx, my, crece = _mueve(o, t, dur)
        if lugar not in ("agua", "fondo", "cabeza"):
            x, y = x + mx, y + my
        e = escala_objeto(o)
        img = _objeto(o["nombre"], e * ZOOM_MAX, hora, COLORES.get(o.get("color")))
        if lugar == "fondo":                 # bajo el agua: azulado y con burbujas que suben
            azul = Image.new("RGBA", img.size, ImageColor.getrgb(_tono("#6FD3F7", hora)) + (255,))
            azul.putalpha(img.getchannel("A"))
            img = Image.blend(img, azul, .42)
            for j in range(3):
                u = (t / 1.6 + j / 3) % 1
                r, bx, by = (7 + 3 * j) * k, (x - 34 + 34 * j) * k + ox, (y - 70 - 80 * u) * k + oy
                ImageDraw.Draw(lienzo, "RGBA").ellipse((bx - r, by - r, bx + r, by + r), outline=(255, 255, 255, int(230 * (1 - u))), width=max(2, int(3 * k)))
        antes = img.height * k / ZOOM_MAX
        img = img.resize((round(img.width * k * crece / ZOOM_MAX), round(img.height * k * crece / ZOOM_MAX)), Image.BILINEAR)
        baja = (img.height - antes) / 2 if aire else 0        # lo que flota crece desde su centro; lo demás, desde el suelo
        _pon(lienzo, img, x * k + ox - img.width / 2, y * k + oy - img.height + baja + 20 * k / ZOOM_MAX)


def scene_frame(spec: dict, t: float, dur: float, n: int, voz: float = 0.0, cerca: bool = True) -> Image.Image:
    """Un cuadro de la escena `n`. `voz`: 0 callado, hasta 1 con la boca bien abierta (de quien está en `habla`).
    `cerca`: con las hojas de la orilla del cuadro."""
    esc = spec.get("escenario", {})
    lugar, hora, clima = esc.get("lugar", "jardin"), esc.get("hora", "dia"), esc.get("clima", "despejado")
    semilla = 1000 + len(lugar) * 31 + sum(map(ord, hora))      # el mismo lugar se ve igual en todo el cuento
    chars = sorted(colocar([c for c in spec.get("personajes", []) if c.get("nombre") in DRAW]), key=lambda c: c["nombre"] in FLYERS)
    casita = [o for o in spec.get("objetos", []) if o.get("nombre") == "casita_hojas"]
    props = colocar_objetos([o for o in spec.get("objetos", []) if o not in casita], chars, esc.get("lugar", ""))
    bases = _aire_libre(chars, casita)
    props = objetos_libres(props, chars, bases)
    plan = _plan(spec, chars, props + casita, bases, n)
    cam = _camara(plan, t, dur)
    k, ox, oy = _proyecta(cam)
    ocupado = ocupado_suelo(props, chars) + tuple((int(float(o["x"]) * BG_W - 330), GROUND_Y - 60, int(float(o["x"]) * BG_W + 330), GROUND_Y + 130) for o in casita)
    lienzo = Image.new("RGBA", (config.WIDTH, config.HEIGHT))
    lugar = lugar if lugar in LUGARES else "jardin"
    capas = _capas(lugar, hora, semilla, sin_sol(esc), ocupado, esc.get("cielo", ""), round(max(plan[0]) * config.WIDTH / BG_W, 3),
                   not any(o.get("nombre") == "hoja" for o in spec.get("objetos", [])))
    viento = 0.006 * math.sin(2 * math.pi * t / 4.2 + n)
    capas["cielo"].pegar(lienzo, cam)
    nubi = next(((float(c["x"]) * BG_W - ancho("nubi", c) / 2 - 30, b - _alto(c) * (1 - VISIBLE["nubi"][0]) - 30,
                  float(c["x"]) * BG_W + ancho("nubi", c) / 2 + 30, b - _alto(c) * (1 - VISIBLE["nubi"][1]) + 30)
                 for c, b in zip(chars, bases) if c["nombre"] == "nubi"), None)
    tapa_luna = esc.get("cielo") == "sin_luna"            # esa nube es del cuento: se queda
    for nube in nubes_libres(capas["nubes"], plan, n, dur, None if tapa_luna else nubi):
        nube.pegar(lienzo, cam, dx=(n * 6 + t) * 4)
    capas["colinas"].pegar(lienzo, cam)
    if "olas" in capas:
        capas["olas"].pegar(lienzo, cam, dx=34 * math.sin(2 * math.pi * t / 5.5 + n))
    capas["arboles"].pegar(lienzo, cam, mece=viento if lugar != "cueva" else 0.0)
    capas["suelo"].pegar(lienzo, cam)
    for o in casita:
        x, img = float(o["x"]) * BG_W, _casita(hora, 1.0)
        u = min(1.0, t / .45) if o.get("aparece") else 1.0                   # se arma con un pequeño rebote
        r = k * (1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2) if u < 1 else k
        img = img.resize((max(1, round(860 * r)), max(1, round(720 * r))), Image.BICUBIC)
        _pon_sombra(lienzo, x * k + ox, (GROUND_Y + 66) * k + oy, 700, r, .9)
        _pon(lienzo, img, x * k + ox - img.width / 2, (GROUND_Y + 90) * k + oy - img.height)
    _clima(lienzo, clima, t, semilla + n * 13, delante=False)
    _pon_objetos(lienzo, props, t, hora, cam, aire=True, dur=dur)
    for i, c in enumerate(chars):
        dx, dy, _, _ = _movimiento(c["nombre"], c.get("accion", "quieto"), c, t, dur, i)
        alto = max(0.0, -dy) / 300 if c["nombre"] not in FLYERS or camina(c) else .62
        if c["nombre"] != "nubi":
            _pon_sombra(lienzo, (float(c["x"]) * BG_W + dx) * k + ox, (PISO - 4) * k + oy,
                        ancho(c["nombre"], c) * (.98 if c["nombre"] not in FLYERS else .8) * (1 - .35 * alto), k, 1 - .7 * alto)
    habla = spec.get("habla")
    foco = habla or spec.get("protagonista")
    xs = {c["nombre"]: float(c["x"]) * BG_W for c in chars}
    cabezas = [_pon_personaje(lienzo, c, bases[i], t, dur, i, cam, voz if c["nombre"] == habla else 0.0,
                              xs.get(foco) if c["nombre"] != foco else None) for i, c in enumerate(chars)]
    _pon_objetos(lienzo, props, t, hora, cam, aire=False, cabezas=cabezas, dur=dur)
    _clima(lienzo, clima, t, semilla + n * 13, delante=True)
    if cerca:                                   # las hojas cercanas nunca se despegan de la orilla del cuadro
        z = max(1.0, cam[2])
        orilla = (cam[0], min(max(cam[1], BG_H / z / 2), BG_H - BG_H / z / 2), z)
        capas["cerca"].pegar(lienzo, orilla, mece=viento * 2 if lugar != "cueva" else 0.0)
    return _luz(lienzo.convert("RGB"), hora)


def cajas(spec: dict, n: int, t: float) -> tuple[list[tuple[str, tuple]], tuple | None]:
    """Dónde quedan en el cuadro (px del video) cada personaje y el sol o la luna, sin dibujar nada; lo usa el
    control de calidad. `t`: 0 al empezar la escena, 1 al terminar. Cuenta lo que vuela y salta."""
    esc = spec.get("escenario", {})
    chars = sorted(colocar([c for c in spec.get("personajes", []) if c.get("nombre") in DRAW]), key=lambda c: c["nombre"] in FLYERS)
    casita = [o for o in spec.get("objetos", []) if o.get("nombre") == "casita_hojas"]
    props = colocar_objetos([o for o in spec.get("objetos", []) if o not in casita], chars, esc.get("lugar", ""))
    bases = _aire_libre(chars, casita)
    props = objetos_libres(props, chars, bases)
    cam = _camara(_plan(spec, chars, props + casita, bases, n), t, 1)
    k, ox, oy = _proyecta(cam)
    out = []
    for c, base in zip(chars, bases):
        x, m, h, accion = float(c["x"]) * BG_W, ancho(c["nombre"], c) / 2, _alto(c), c.get("accion")
        a, b = VISIBLE[c["nombre"]]
        sube = SALTO if accion == "saltar" else 26 if accion in ("volar", "bailar") else 14
        out.append((c["nombre"], ((x - m) * k + ox, (base - h * (1 - a) - sube) * k + oy, (x + m) * k + ox, (base - h * (1 - b)) * k + oy)))
    astro = None
    if esc.get("lugar") != "cueva" and not sin_sol(esc) and esc.get("cielo") != "sin_luna":
        (sx, sy), (k, ox, oy) = sol(esc.get("hora", "dia")), _proyecta(cam, 1.0)
        astro = ((sx - 95) * k + ox, (sy - 95) * k + oy, (sx + 95) * k + ox, (sy + 95) * k + oy)
    return out, astro


def en_el_aire(spec: dict) -> list[dict]:
    """Lo que flota en la escena, ya acomodado, con la parte que le tapan los personajes en `_tapa` (control de calidad)."""
    chars = sorted(colocar([c for c in spec.get("personajes", []) if c.get("nombre") in DRAW]), key=lambda c: c["nombre"] in FLYERS)
    casita = [o for o in spec.get("objetos", []) if o.get("nombre") == "casita_hojas"]
    bases = _aire_libre(chars, casita)
    return [o for o in objetos_libres([o for o in spec.get("objetos", []) if o not in casita], chars, bases) if en_aire(o)]


def boca(voz, inicio: float, cuadros: int, fps: int) -> list[float]:
    """Cuánto se abre la boca en cada cuadro (0 a 1) según el volumen de la voz. Reemplaza al abrir y cerrar parejo
    de `animate.mouth_track`: sigue las sílabas y se queda cerrada en las pausas."""
    import subprocess

    import numpy as np

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(voz), "-ac", "1", "-af", "highpass=f=200,lowpass=f=3500", "-ar", "8000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    n = int(len(pcm) * fps / 8000)
    if not n:
        return [0.0] * cuadros
    rms = np.array([np.sqrt((pcm[int(i * 8000 / fps):int((i + 1) * 8000 / fps)] ** 2).mean()) for i in range(n)])
    tope = max(float(np.percentile(rms, 95)), 1.0)
    abre = np.clip((rms / tope - 0.16) / 0.70, 0, 1) ** 0.7
    abre = np.where(abre > 0.08, 0.30 + 0.70 * abre, 0.0)
    d = int(inicio * fps)
    return [float(abre[i - d]) if 0 <= i - d < n else 0.0 for i in range(cuadros)]


def _luz(img: Image.Image, hora: str) -> Image.Image:
    import numpy as np

    ganancia, suma = _luz_cine(hora)
    return Image.fromarray((np.asarray(img, dtype="float32") * ganancia + suma).clip(0, 255).astype("uint8"), "RGB")
