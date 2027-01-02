"""Los estadios y lugares reales en el laboratorio 3D (ver sports/lab3d.py): el telón de cada `sede`, con las mismas fichas del
2D (`data/sports/sedes.json`) pero pintado con volumen (luz arriba, sombra bajo los balcones, sin contornos), como el fondo de
escena_lab3d.fondo_lab.

Las medidas del 2D sirven tal cual: el cuadro del Short ve del telón un pedazo de 1080 × 1920 (100 px = 1 unidad del mundo).
Una coordenada (u, v) va de 0 a 1 en ese cuadro, como en sports/sedes.py; el telón sigue hacia los lados (u de -1.5 a 2.5) porque
la cámara se mueve. Un estadio nuevo de futbol sale solo con su ficha; los demás lugares llevan además su dibujo en `TIPOS`.

  python -m sports.sedes_lab3d /tmp/telones.jpg [clave ...]        # los telones, como los ve la cámara
"""
from __future__ import annotations

import json
import math
import random
from functools import lru_cache
from pathlib import Path

from sports import config, detalle_lab3d as Y
from sports import publico_lab3d as U

W, H = 4400, 2244                 # el telón
PISO = 1734                       # la fila del piso (z = 0); la misma de escena_lab3d
CW, CH = 1080, 1920               # el cuadro
RUTA = Path(__file__).resolve().parent.parent / "data" / "sports" / "sedes.json"
MADERA, PIEDRA = (158, 107, 64), (204, 189, 158)
SUPERFICIE = {"roland-garros": "arcilla", "wimbledon": "pasto"}      # la cancha de cada torneo, si el guion no la dice
RECTA = [False]                   # gradas sin curva: el telón de la cancha de tenis va lejos y se ven varias copias (hacía olas)


LETREROS_PUESTOS: dict = {}       # la caja del letrero de cada estadio ya pintado, y lo que asoma del último techo, para el control
REMATES_PUESTOS: list = []
LETRERO_EN = (-0.9, -0.2, 0.5, 1.2, 1.9)      # a lo ancho del telón: uno solo en el cuadro lo tapaba quien presenta («SHE» por ARTHUR ASHE)


@lru_cache(maxsize=1)
def sedes() -> dict:
    return json.loads(RUTA.read_text(encoding="utf-8"))


def ficha(plan: dict) -> dict | None:
    """La ficha de la sede de este plan, si es de su mismo lugar (la pregunta y el objeto se ven en la cancha del deporte)."""
    f = sedes().get(plan.get("sede") or "")
    return f if f and plan.get("lugar") in (f["lugar"], "pregunta", "objeto") else None


def lista(clave: str) -> bool:
    f = sedes().get(clave)
    return bool(f) and (f["tipo"] in TIPOS if f.get("tipo") else set(f.get("hitos", ())) <= set(HITOS))


def _hx(c: str) -> tuple:
    return tuple(int(c[k:k + 2], 16) for k in (1, 3, 5))


def _k(c, k: float) -> tuple:
    return tuple(max(0, min(255, int(v * k))) for v in c)


def _mezcla(a, b, k: float) -> tuple:
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


# El cielo, del cenit al horizonte: (color de arriba, color de abajo, qué tanto se junta el cambio cerca del horizonte). De
# día el aire lo aclara casi todo en el último tramo (la bruma); de noche es el de siempre.
CIELO = {False: ((50, 116, 204), (206, 229, 241), 2.1), True: ((7, 12, 34), (34, 48, 98), 1.2)}
# Las nubes de día, por capas: (cuántas, de qué fila a qué fila del telón, tamaño, qué tan marcadas de 0 a 255). Grandes y
# blancas las de arriba, chicas y tenues las del horizonte: así el cielo tiene fondo (lista del 28 dic, 167). Ninguna va
# más marcada que las de antes (150) ni toca la fila de arriba, de donde toma su color el cielo que sigue sobre el telón.
NUBES = ((4, 250, 560, (25, 36), 150), (9, 640, 980, (13, 22), 128), (16, 1040, 1330, (6, 11), 92))


def cielo(noche: bool) -> tuple:
    """(imagen, nubes) del cielo del telón: el degradado con su bruma y, de día, las nubes (x, fila, tamaño, marca)."""
    from PIL import Image, ImageDraw, ImageFilter
    arriba, abajo, junta = CIELO[bool(noche)]
    col = Image.new("RGB", (1, H))
    for y in range(H):
        col.putpixel((0, y), _mezcla(arriba, abajo, min(1.0, y / PISO) ** junta))
    im, nubes = col.resize((W, H)), []
    if noche:
        return im, nubes
    r = random.Random(5)
    capa = Image.new("L", (W // 4, H // 4))
    n = ImageDraw.Draw(capa)
    for cuantas, y0, y1, (t0, t1), marca in NUBES:
        for _ in range(cuantas):
            x, y, t = r.uniform(0, W / 4), r.uniform(y0, y1) / 4, r.uniform(t0, t1)
            nubes.append((x * 4, y * 4, t * 4, marca))
            for k in range(7):
                dx, q = (k - 3) * t * 0.85, t * r.uniform(0.7, 1.0) * (1.15 - abs(k - 3) / 4)
                n.ellipse((x + dx - q, y - q * 0.75, x + dx + q, y + q * 0.45), fill=marca)
    im.paste((255, 255, 255), (0, 0), capa.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BICUBIC))
    return im, nubes


class Telon:
    """El lienzo. `v0` es la altura del cuadro donde está el piso en el dibujo 2D de ese lugar."""

    def __init__(self, noche: bool, v0: float = 0.58, festejo: bool = False):
        from PIL import ImageDraw
        self.noche, self.v0, self.festejo, self.clave = noche, v0, festejo, ""
        self.im, self.nubes = cielo(noche)
        self.d = ImageDraw.Draw(self.im)

    def x(self, u: float) -> float:
        return W / 2 + (u - 0.5) * CW

    def y(self, v: float) -> float:
        return PISO + (v - self.v0) * CH

    def yc(self, v: float, x: float, curva: float) -> float:
        """La orilla de una grada: sube hacia los lados porque el óvalo se acerca a la cámara; ya fuera del cuadro, menos."""
        if RECTA[0]:
            return self.y(v)
        q = (x - W / 2) / (CW / 2)
        return self.y(v) - curva * CH * q * q / (1 + 0.22 * q * q)

    def luz(self, c, k: float = 1.0) -> tuple:
        """El color a la luz de la escena: de noche, más oscuro y hacia el azul."""
        return _k(_mezcla(c, (40, 60, 130), 0.28), 0.72 * k) if self.noche else _k(c, k)

    # ---------------- formas con volumen

    def poli(self, puntos, color, k: float = 1.0) -> None:
        self.d.polygon([(float(a), float(b)) for a, b in puntos], fill=self.luz(color, k))

    def raya(self, puntos, color, ancho: float, k: float = 1.0) -> None:
        self.d.line([(float(a), float(b)) for a, b in puntos], fill=self.luz(color, k), width=max(1, int(ancho)), joint="curve")

    def caja(self, x, y, w, h, color, volumen: float = 0.12) -> None:
        """Una pared: más clara del lado del sol (izquierda) y con sombra en la orilla derecha y al pie."""
        n = max(1, min(14, int(w / 8)))
        for j in range(n):
            self.d.rectangle((x + w * j / n, y, x + w * (j + 1) / n, y + h), fill=self.luz(color, 1 + volumen * (0.6 - 1.6 * j / n)))
        self.d.rectangle((x, y, x + w, y + max(2, h * 0.02)), fill=self.luz(color, 1.18))

    def bola(self, x, y, r, color, achata: float = 1.0) -> None:
        for e, k, dx in ((1.0, 0.72, 0), (0.86, 0.9, -0.1), (0.62, 1.06, -0.2), (0.34, 1.2, -0.28)):
            cx, cy, q = x + dx * r, y + dx * r * achata, r * e
            self.d.ellipse((cx - q, cy - q * achata, cx + q, cy + q * achata), fill=self.luz(color, k))

    def banda(self, v0, v1, curva, color, k0: float = 1.05, k1: float = 0.8) -> None:
        """Un nivel de la grada de lado a lado: con luz arriba (`k0`) y sombra abajo (`k1`)."""
        xs = range(0, W + 1, 55)
        n = max(1, min(12, int((v1 - v0) * CH / 9)))
        for j in range(n):
            a, b = v0 + (v1 - v0) * j / n, v0 + (v1 - v0) * (j + 1) / n + 0.0008
            self.poli([(x, self.yc(a, x, curva)) for x in xs] + [(x, self.yc(b, x, curva)) for x in reversed(xs)], color, k0 + (k1 - k0) * j / max(1, n - 1))

    def sombra(self, v0, v1, curva, fuerza: float = 0.55) -> None:
        """Lo que oscurece un balcón o un techo sobre lo que tiene debajo; se va perdiendo hacia abajo."""
        from PIL import Image, ImageDraw
        capa = Image.new("L", (W, H))
        s = ImageDraw.Draw(capa)
        n = 10
        for j in range(n):
            a, b = v0 + (v1 - v0) * j / n, v0 + (v1 - v0) * (j + 1) / n
            s.polygon([(x, self.yc(a, x, curva)) for x in range(0, W + 1, 55)] + [(x, self.yc(b, x, curva)) for x in range(W, -1, -55)],
                      fill=int(255 * fuerza * (1 - j / n)))
        self.im.paste((8, 10, 26), (0, 0), capa)
        self.d = ImageDraw.Draw(self.im)

    def gente(self, v0, v1, curva, colores, semilla, tam=15.0, sombreros=False, x0=0.0, x1=float(W), lleno=0.95, bufandas=False) -> None:
        """El público de un nivel, de atrás hacia adelante. Lo sienta y lo pinta `publico_lab3d` (cada persona distinta, las
        filas del fondo más chicas y cada cuerpo a la sombra de la fila de adelante); aquí se le da su lugar en la grada y
        la luz de la escena: apagado, para que acompañe y no compita con quien habla, y un poco más pálido lo más lejano."""
        filas = max(1, round((v1 - v0) * CH / (tam * U.FILA)))
        aire = (16, 22, 48) if self.noche else (178, 196, 214)

        def tono(c, luz, lejos):
            g = sum(c) / 3
            return self.luz(_mezcla(_mezcla(c, (g * 0.9, g * 0.92, g), U.APAGA), aire, lejos), luz)
        for fila in U.sentar(semilla, x0, x1, tam, filas, colores, noche=self.noche, sombreros=sombreros, festejo=self.festejo,
                             bufandas=bufandas, lleno=lleno):
            for q in fila:
                y = self.yc(v0, q.x, curva) + tam * 1.0 + q.v * (v1 - v0) * CH + q.sube * q.tam
                lejos = 0.3 * max(0.0, min(1.0, (17.0 - q.tam) / 9.0))
                persona = U.vestir(q, y, lambda c, k: tono(c, k, lejos), semilla)
                U.pintar(self.d, persona)
                U.ULTIMO.append(persona)

    def barda(self, color, alto: float = 86) -> None:
        """La barda al pie de la grada, sin anuncios."""
        self.d.rectangle((0, PISO - alto, W, H), fill=self.luz(color, 0.85))
        Y.muro(self.d, 0, W, PISO - alto + 9, PISO + 40, _k(color, 0.85), self.luz, 41)       # con uso: era de un solo color (177)
        self.d.rectangle((0, PISO - alto, W, PISO - alto + 9), fill=self.luz(color, 1.35))

    def arbol(self, x, piso, r, color=(69, 143, 77)) -> None:
        self.d.rectangle((x - r * 0.11, piso - r, x + r * 0.11, piso), fill=self.luz((104, 76, 54)))
        for dx, dy, e in ((-0.5, -1.2, 0.62), (0.5, -1.2, 0.62), (0, -1.3, 0.66), (0.05, -1.75, 0.72)):
            self.bola(x + dx * r, piso + dy * r, r * e, color)

    def pino(self, x, piso, alto) -> None:
        a = alto * 0.018
        self.poli([(x - a * 1.5, piso), (x - a, piso - alto * 0.9), (x + a, piso - alto * 0.9), (x + a * 1.5, piso)], (118, 80, 54))
        for k, (h, w) in enumerate(((0.52, 0.17), (0.62, 0.15), (0.72, 0.16), (0.83, 0.13), (0.92, 0.09))):
            for s in (-1, 1):
                self.bola(x + s * alto * w * 0.42, piso - alto * h, alto * w * 0.66, (44, 108, 62), 0.52)

    def palmera(self, x, piso, alto, ladea=20.0) -> None:
        eje = [(x + ladea * (k / 12) ** 2, piso - alto * k / 12) for k in range(13)]
        self.raya(eje, (140, 108, 78), 13)
        cx, cy = eje[-1]
        for j in range(9):
            a = math.radians(-196 + 26.5 * j)
            largo = alto * (0.27 + 0.03 * (j % 3))
            hoja = [(cx + largo * q * math.cos(a), cy + largo * q * math.sin(a) * 0.75 + largo * 0.8 * q * q) for q in (k / 9 for k in range(10))]
            for i in range(9):
                an = largo * 0.21 * math.sin(math.pi * min(1, (i + 1.2) / 10.5))
                self.poli([hoja[i], hoja[i + 1], (hoja[i + 1][0], hoja[i + 1][1] + an), (hoja[i][0], hoja[i][1] + an)], (54, 124, 66), 0.85 + 0.1 * (j % 3))

    def edificio(self, u, w, alto, color, pisos, ventanas, techo=(89, 92, 107), agua=50) -> None:
        x, piso, w = self.x(u), PISO, w * CW
        self.caja(x, piso - alto, w, alto, color)
        if agua:
            self.poli([(x - 6, piso - alto), (x + w * 0.12, piso - alto - agua), (x + w * 0.88, piso - alto - agua), (x + w + 6, piso - alto)], techo)
        for i in range(pisos):
            for j in range(ventanas):
                vx, vy, vh = x + w * (j + 0.5) / ventanas, piso - alto + alto * (i + 0.22) / pisos, alto / pisos * 0.5
                self.d.rectangle((vx - 11, vy - 3, vx + 11, vy + vh + 3), fill=self.luz(color, 1.16))
                self.d.rectangle((vx - 8, vy, vx + 8, vy + vh), fill=self.luz((92, 118, 142)))

    def brillos(self, puntos, r: float = 46) -> None:
        """Lámparas encendidas con su halo."""
        from PIL import Image, ImageChops, ImageDraw, ImageFilter
        b = Image.new("RGB", (W // 8, H // 8))
        d = ImageDraw.Draw(b)
        for x, y in puntos:
            d.ellipse(((x - r * 1.5) / 8, (y - r) / 8, (x + r * 1.5) / 8, (y + r) / 8), fill=(120, 136, 176))
        self.im = ImageChops.screen(self.im, b.filter(ImageFilter.GaussianBlur(7)).resize((W, H), Image.BICUBIC))
        self.d = ImageDraw.Draw(self.im)
        for x, y in puntos:
            for k in range(-2, 3):
                self.d.ellipse((x + k * 17 - 7, y - 7, x + k * 17 + 7, y + 7), fill=(255, 250, 232))

    def lomas(self, v, color, alto=60.0, largo=430.0, fase=0.0) -> None:
        self.poli([(0, H)] + [(x, self.y(v) - alto * (0.5 + 0.5 * math.sin(x / largo + fase)) - alto * 0.22 * math.sin(x / (largo * 0.37) + fase * 2))
                              for x in range(0, W + 40, 40)] + [(W, H)], color)

    def pie(self, color, alto: float = 30) -> None:
        """La franja de pasto lejano que junta el telón con la cancha."""
        for j in range(6):
            self.d.rectangle((0, PISO - alto * (1 - j / 6), W, H), fill=self.luz(color, 1.08 - 0.04 * j))


# ---------------------------------------------------------------- hitos que hacen reconocible a un estadio

def _torre_homenajes(t: Telon) -> None:
    """Centenario: la torre alta y delgada que sale de la tribuna, con dos alas de avión y la proa de un barco."""
    x, b, a, c = t.x(0.71), t.y(0.44), t.y(0.17), (230, 217, 184)
    for q0, q1, k in ((-1, -0.35, 1.08), (-0.35, 0.4, 1.0), (0.4, 1, 0.8)):
        t.poli([(x + 52 * q0, b + 30), (x + 34 * q0, a), (x + 34 * q1, a), (x + 52 * q1, b + 30)], c, k)
    for k in range(9):
        y = a + 60 + k * (b - a - 190) / 9
        t.d.rectangle((x - 13, y, x + 13, y + 24), fill=t.luz((89, 115, 148)))
    for k in range(3):
        t.caja(x - 46 + k * 9, a - 22 - k * 20, 92 - k * 18, 22, c)
    t.raya([(x, a - 82), (x, a - 176)], (170, 170, 176), 6)
    for k in range(5):                            # la bandera, con sus franjas
        t.d.rectangle((x + 4, a - 172 + k * 10, x + 84, a - 162 + k * 10), fill=t.luz((250, 250, 250) if k % 2 == 0 else (51, 107, 191)))
    for s in (-1, 1):
        t.poli([(x + s * 40, b - 110), (x + s * 178, b - 136), (x + s * 178, b - 112), (x + s * 42, b - 62)], c, 1.06 if s < 0 else 0.86)
    t.poli([(x - 74, b - 56), (x + 74, b - 56), (x + 26, b + 8), (x - 26, b + 8)], c, 0.8)


def _torres_gemelas(t: Telon) -> None:
    c, b = (242, 240, 230), t.y(0.36)
    for u in (0.24, 0.76):
        x = t.x(u)
        t.caja(x - 78, b - 210, 156, 250, c)
        for k in range(3):
            t.d.rounded_rectangle((x - 52 + k * 40, b - 160, x - 28 + k * 40, b - 70), radius=10, fill=t.luz((140, 158, 178)))
        t.caja(x - 90, b - 232, 180, 26, c)
        t.caja(x - 56, b - 270, 112, 40, c)
        t.bola(x, b - 270, 50, c)
        t.caja(x - 58, b - 268, 116, 38, c)
        t.raya([(x, b - 318), (x, b - 412)], (190, 190, 198), 6)
        t.poli([(x + 3, b - 410), (x + 74, b - 398), (x + 3, b - 364)], (217, 46, 51))


def _arco_wembley(t: Telon) -> None:
    def p(q):
        a, b, c, d = (-0.02, 0.29), (0.2, 0.04), (0.8, 0.04), (1.02, 0.29)
        r = [(1 - q) ** 3 * a[i] + 3 * q * (1 - q) ** 2 * b[i] + 3 * q * q * (1 - q) * c[i] + q ** 3 * d[i] for i in (0, 1)]
        return t.x(r[0]), t.y(r[1])
    arco = [p(k / 60) for k in range(61)]
    for k in range(3, 58, 6):
        t.raya([arco[k], (W / 2 + (arco[k][0] - W / 2) * 0.9, t.y(0.29))], (190, 196, 210), 3)
    t.raya(arco, (250, 250, 253), 26, 1.35)
    t.raya([(x + 4, y + 8) for x, y in arco], (190, 196, 212), 8)


def _tribuna_aguas(t: Telon) -> None:
    """La tribuna principal de los estadios ingleses viejos: techo de lámina a dos aguas con su frontón."""
    y, x = t.y(0.40), t.x
    t.caja(x(0.10), y, 0.80 * CW, 0.075 * CH, (77, 77, 87))
    t.gente(0.41, 0.468, 0, [(92, 87, 92), (115, 97, 82), (140, 138, 133)], 13, 9, True, x(0.11), x(0.89))
    t.poli([(x(0.05), y + 8), (x(0.14), y - 92), (x(0.86), y - 92), (x(0.95), y + 8)], (120, 128, 128))
    for k in range(1, 30):
        t.raya([(x(0.05 + 0.9 * k / 30), y + 4), (x(0.14 + 0.72 * k / 30), y - 90)], (120, 128, 128), 4, 0.86 if k % 2 else 1.1)
    t.poli([(x(0.40), y + 6), (x(0.5), y - 130), (x(0.60), y + 6)], (219, 214, 194))
    t.bola(x(0.5), y - 48, 27, (247, 245, 235))
    t.raya([(x(0.5), y - 66), (x(0.5), y - 48), (x(0.5) + 13, y - 42)], (30, 30, 34), 4)
    for k in range(7):
        t.raya([(x(0.13 + 0.74 * k / 6), y + 8), (x(0.13 + 0.74 * k / 6), t.y(0.475))], (204, 204, 199), 7)


CANTO_DEL_TECHO = {True: 1.0, False: 0.66}          # la luz del canto del techo y de sus postes: de noche y de día

HITOS = {"torre_homenajes": _torre_homenajes, "torres_gemelas": _torres_gemelas, "arco_wembley": _arco_wembley, "tribuna_aguas": _tribuna_aguas}


# ---------------------------------------------------------------- estadios de futbol, armados con su ficha

def _remata(t: Telon, orilla, concreto: tuple) -> None:
    """Lo que va sobre la orilla de arriba de un estadio: sus piezas, las banderas y su nombre."""
    REMATES_PUESTOS[:] = Y.remates(t.d, 0, W, orilla, t.luz, 61, _k(concreto, 0.62))
    paises, puestas = Y.BANDERAS.get(t.clave, ()), 0
    for k in range(-9, 16) if paises else ():
        x = t.x(0.02 + 0.185 * k)
        if any(abs(x - t.x(u)) < 230 for u in LETRERO_EN):       # la tela no va detrás del letrero
            continue
        Y.bandera(t.d, x, orilla(x), paises[puestas % len(paises)], t.luz)
        puestas += 1
    if t.clave in Y.LETREROS:
        for u in LETRERO_EN:
            LETREROS_PUESTOS[t.clave] = Y.letrero(t.im, t.x(u), orilla(t.x(u)), Y.LETREROS[t.clave], t.luz, str(config.FONT),
                                                  patas=92 if t.noche else 16)         # de noche, arriba de los reflectores


def _estadio(t: Telon, f: dict) -> None:
    curva, concreto, asientos = f.get("curva", 0.03), _hx(f["concreto"]), _hx(f["asientos"])
    colores = [_hx(c) for c in f["publico"]]
    for h in f.get("hitos", ()):
        if h != "tribuna_aguas":
            HITOS[h](t)
    niveles, techo = f["niveles"], f.get("techo", "")
    alto = niveles[-1][0]
    if techo:                                         # bajo el techo, el fondo de la grada queda en penumbra
        t.banda(f.get("techo_y", alto - 0.05) + 0.02, alto + 0.01, 0 if techo == "recto" else curva, _k(concreto, 0.42), 0.8, 1.1)
    for i in range(len(niveles) - 1, -1, -1):         # del más alto al más bajo
        v0, v1 = niveles[i]
        abajo = niveles[i - 1][0] if i else 0.6
        t.banda(v0 - 0.008, abajo + 0.01, curva, concreto)
        t.banda(v0, v1, curva, asientos, 0.7, 0.95)
        t.gente(v0, v1, curva, colores, 11 + i, 17 - 1.6 * i, f.get("sombreros", False), bufandas=True)
        if i:
            Y.bocas(t.d, 0, W, lambda x, v=v0: t.yc(v, x, curva), lambda x, v=v1: t.yc(v, x, curva), t.luz, concreto, 23 + i)
        if i:                                         # la barda del balcón, y su sombra sobre el nivel de abajo
            # de día el canto va a media luz y el hueco no es negro: las franjas del Azteca, tan juntas, rayaban la cabeza de
            # quien cobraba el tiro desde cualquier cámara (165 escena 1, 31 dic)
            luz = 1.0 if t.noche else 0.66
            t.banda(v1 + 0.010, abajo + 0.004, curva, (30, 30, 42) if t.noche else (74, 70, 74), 0.9, 1.2)
            t.banda(v1 - 0.002, v1 + 0.013, curva, concreto, 1.15 * luz, 0.9 * luz)
            t.sombra(abajo, abajo + 0.045, curva, 0.5)
    if "tribuna_aguas" in f.get("hitos", ()):
        _tribuna_aguas(t)
    if techo == "anillo":                             # enorme, oscuro por abajo y con costillas de concreto
        c = curva * 0.9
        t.sombra(alto - 0.012, alto + 0.05, curva, 0.55)
        t.banda(alto - 0.085, alto - 0.012, c, (92, 89, 98), 0.72, 1.1)
        for k in range(-24, 43):
            x = t.x(k / 18)
            x2 = W / 2 + (x - W / 2) * 0.82
            t.raya([(x2, t.yc(alto - 0.083, x2, c)), (x, t.yc(alto - 0.013, x, c))], (166, 160, 150), 8)
        t.banda(alto - 0.096, alto - 0.080, c, (199, 194, 179), 1.15, 0.9)
    elif techo in ("volado", "recto"):
        c, v = 0 if techo == "recto" else curva, f["techo_y"]
        # de día el canto del techo y sus postes van a media luz, como lo que queda bajo una cubierta: casi blancos, una
        # camiseta blanca se perdía contra ellos de los hombros para arriba (lista del 28 dic: 220 y 254)
        luz = CANTO_DEL_TECHO[t.noche]
        t.sombra(v + 0.04, v + 0.12, c, 0.5)
        t.banda(v, v + 0.030, c, concreto, 1.12 * luz, 0.88 * luz)
        t.banda(v + 0.030, v + 0.042, c, concreto, 0.5, 0.36)
        for k in range(-21, 36):
            x = t.x(k / 14)
            t.raya([(x, t.yc(v + 0.002, x, c)), (x, t.yc(v + 0.028, x, c))], concreto, 4, 0.76 * luz)
        if techo == "recto":                          # los postes que lo sostienen
            for k in range(-8, 14):
                x = t.x(0.1 + 0.2 * k)
                t.raya([(x, t.y(v + 0.042)), (x, t.y(niveles[0][0]))], (214, 214, 209), 11, luz)
                t.raya([(x + 4, t.y(v + 0.042)), (x + 4, t.y(niveles[0][0]))], (214, 214, 209), 3, 0.7 * luz)
    # la orilla de arriba: era una regla (178). Encima, lo que un estadio sí tiene, las banderas y su nombre (118, 174 y 175)
    if techo == "anillo":
        c, v = curva * 0.9, alto - 0.096
    elif techo:
        c, v = 0 if techo == "recto" else curva, f["techo_y"]
    else:
        c, v = curva, alto - 0.008

    def orilla(x):
        return t.yc(v, x, c)
    _remata(t, orilla, concreto)
    if t.noche:
        v = f.get("techo_y", alto - 0.02) + (0.036 if techo else -0.02)
        t.brillos([(t.x(u), t.yc(v, t.x(u), curva)) for u in (0.06 + 0.11 * k for k in range(-14, 23))])
    if f.get("pista_galgos"):
        t.d.rectangle((0, t.y(0.552), W, H), fill=t.luz((168, 140, 102)))
        for k in range(-42, 70):
            t.raya([(t.x(k / 27), t.y(0.543)), (t.x(k / 27), t.y(0.565))], (242, 242, 235), 6)
        t.raya([(0, t.y(0.544)), (W, t.y(0.544))], (242, 242, 235), 6)
    else:
        # la barda va del color de los asientos, más oscuro (o del que diga la ficha). Era la mezcla de concreto y asientos:
        # en El Molinón, de gradas rojas y blancas, salía rosa (lista del 28 dic, 252)
        t.barda(_hx(f["barda"]) if f.get("barda") else _k(asientos, 0.62), 62)


# ---------------------------------------------------------------- béisbol

def _dodger(t: Telon, f: dict) -> None:
    t.lomas(0.40, (156, 172, 200), 150, 210, 1.0)
    t.lomas(0.43, (138, 158, 112), 95, 160, 2.2)
    for k, (u, a) in enumerate(((0.05, 250), (0.13, 300), (0.40, 270), (0.47, 320), (0.54, 280), (0.60, 310), (0.88, 290), (0.96, 250), (-0.2, 280), (-0.5, 310), (1.2, 290), (1.5, 260))):
        t.palmera(t.x(u), t.y(0.45), a, 26 * (-1) ** k)
    for u in (0.25, 0.75):                            # los dos marcadores de seis lados
        x, y, w, h = t.x(u), t.y(0.335), 180, 82
        for dx in (-70, 70):
            t.raya([(x + dx, t.y(0.45)), (x + dx, t.y(0.36))], (190, 196, 204), 15)
        hexa = [(-w, 0), (-w * 0.72, -h), (w * 0.72, -h), (w, 0), (w * 0.72, h), (-w * 0.72, h)]
        t.poli([(x + a * 1.05, y + b * 1.1) for a, b in hexa], (214, 220, 228))
        t.poli([(x + a, y + b) for a, b in hexa], (33, 69, 133))
        for k in range(3):
            t.raya([(x - w * 0.6, y - 36 + 36 * k), (x + w * 0.6, y - 36 + 36 * k)], (242, 224, 140), 9)
    colores = [_hx(c) for c in f["publico"]]
    for lado in (-1, 1):                              # los pabellones con techo en zigzag
        x0, x1 = (0, t.x(0.46)) if lado < 0 else (t.x(0.54), W)
        t.d.rectangle((x0, t.y(0.455), x1, t.y(0.537)), fill=t.luz((235, 199, 107), 0.8))
        t.gente(0.462, 0.535, 0, colores, 3, 14, False, x0, x1)
        paso, n = 83, int((x1 - x0) / 83)
        borde = x1 if lado < 0 else x0
        pts = [(borde + (k * paso / 2 if lado > 0 else -k * paso / 2), t.y(0.428 if k % 2 else 0.448)) for k in range(2 * n + 2)]
        for a, b in zip(pts, pts[1:]):
            t.poli([a, b, (b[0], b[1] + 26), (a[0], a[1] + 26)], (245, 245, 242), 1.05 if (a[1] > b[1]) == (b[0] > a[0]) else 0.84)
        for k in range(n + 1):
            x = borde + (k * paso if lado > 0 else -k * paso)
            t.raya([(x, t.y(0.462)), (x, t.y(0.532))], (232, 232, 232), 7)
    t.caja(t.x(0.46), t.y(0.475), 0.08 * CW, 0.11 * CH, (31, 77, 56))
    t.barda((31, 89, 168), 60)


def _yankee(t: Telon, f: dict) -> None:
    colores, c = [_hx(q) for q in f["publico"]], 0.012
    for i, (a, b) in enumerate(((0.30, 0.375), (0.405, 0.455), (0.482, 0.535))):
        t.banda(a - 0.008, 0.56, c, (224, 227, 230))
        t.banda(a, b, c, (33, 56, 107), 0.8, 1.1)
        t.gente(a, b, c, colores, 20 + i, 13 + i)
        if i:
            t.sombra(a, a + 0.035, c, 0.45)
    t.banda(0.225, 0.243, c, (250, 250, 250), 1.05, 0.92)
    a = CW / 12
    for k in range(-20, 33):                          # el friso: arcos blancos con el cielo atrás
        x = t.x((k + 0.5) / 12)
        y = t.yc(0.243, x, c)
        arco = [(x - a * 0.40 * math.cos(math.pi * j / 14), y + 62 - a * 0.40 * math.sin(math.pi * j / 14)) for j in range(15)]
        t.poli([(x - a / 2 - 1, y - 3), (x + a / 2 + 1, y - 3), (x + a / 2 + 1, y + 62), *reversed(arco), (x - a / 2 - 1, y + 62)], (250, 250, 250), 0.97)
        t.raya([(q[0] + 2, q[1] + 3) for q in arco], (196, 202, 212), 4)
    t.barda((33, 56, 107), 60)


def _campo_siglo_xix(t: Telon, f: dict) -> None:
    t.lomas(0.50, (126, 164, 138), 70, 380, 0.6)
    for k in range(-13, 23):
        t.arbol(t.x(0.02 + 0.12 * k), t.y(0.505), 62 + 18 * (k % 3), (74, 138, 74) if k % 2 else (92, 150, 82))
    t.pie((104, 160, 84), 100)
    t.gente(0.482, 0.53, 0, [_hx(c) for c in f["publico"]], 8, 18, True)
    for x in range(0, W, 56):                         # la cerca de tablas
        t.caja(x, PISO - 74, 44, 80, (229, 222, 200))
        t.poli([(x, PISO - 74), (x + 22, PISO - 92), (x + 44, PISO - 74)], (229, 222, 200), 1.1)
    for y in (PISO - 58, PISO - 26):
        t.raya([(0, y), (W, y)], (206, 198, 174), 9)


# ---------------------------------------------------------------- golf

def _mar(t: Telon, v0=0.50, v1=0.56, u1=None) -> None:
    x1 = W if u1 is None else t.x(u1)
    for j in range(12):
        t.d.rectangle((0, t.y(v0 + (v1 - v0) * j / 12), x1, H), fill=t.luz(_mezcla((70, 124, 168), (108, 164, 196), j / 12)))
    r = random.Random(3)
    for _ in range(150):
        x, v = r.uniform(0, x1), r.uniform(v0 + 0.006, v1)
        t.raya([(x, t.y(v)), (min(x1, x + r.uniform(30, 110)), t.y(v))], (206, 228, 238), 3)


def _links(t: Telon, f: dict) -> None:
    """Dunas junto al mar, con pasto seco y sin un solo árbol."""
    _mar(t)
    r = random.Random(6)
    for k in range(-7, 13):
        x, q, c = t.x(0.05 + 0.24 * k), (190, 150, 210, 180)[k % 4], ((189, 179, 112), (168, 173, 107))[k % 2]
        for e, m in ((1.0, 0.86), (0.9, 0.96), (0.72, 1.05), (0.45, 1.13)):
            dx = -(1 - e) * q * 0.45
            t.d.ellipse((x + dx - q * e, PISO + 6 - q * 0.5 * e, x + dx + q * e, PISO + 6 + q * 0.5 * e), fill=t.luz(c, m))
        for _ in range(26):                           # el pasto alto, peinado por el viento
            a = r.uniform(math.pi * 1.08, math.pi * 1.92)
            px, py = x + q * 0.95 * math.cos(a), PISO + 6 + q * 0.47 * math.sin(a)
            for j in (-7, 0, 7):
                t.raya([(px + j, py + 6), (px + j + 14, py - r.uniform(16, 34))], (150, 142, 78), 3)
    t.pie((140, 180, 100), 34)


def _st_andrews(t: Telon, f: dict) -> None:
    _mar(t, 0.515, 0.56, 0.16)
    gris = (179, 168, 148)
    for u, w, a, c, p, v in ((1.02, 0.2, 190, (168, 156, 138), 3, 5), (1.24, 0.22, 160, (150, 142, 130), 3, 5), (1.48, 0.2, 200, (176, 160, 138), 4, 4), (1.7, 0.24, 150, (158, 148, 132), 3, 5)):
        t.edificio(u, w, a, c, p, v)
    t.edificio(0.80, 0.24, 170, (158, 148, 133), 3, 5)
    x = t.x(0.93)                                     # la torre del pueblo
    t.caja(x - 26, PISO - 270, 52, 270, (150, 142, 130))
    t.poli([(x - 32, PISO - 268), (x, PISO - 380), (x, PISO - 268)], (112, 116, 128), 1.1)
    t.poli([(x + 32, PISO - 268), (x, PISO - 380), (x, PISO - 268)], (112, 116, 128), 0.8)
    t.edificio(0.66, 0.15, 205, (168, 153, 135), 4, 4)
    t.edificio(0.505, 0.15, 265, (178, 87, 66), 5, 5, (82, 84, 97), 34)      # de piedra roja, con su cúpula
    t.bola(t.x(0.545), PISO - 296, 32, (140, 184, 168))
    t.edificio(0.505, 0.15, 265, (178, 87, 66), 5, 5, (82, 84, 97), 34)
    # la casa club: dos pisos de piedra gris, balaustrada, reloj y el mirador al frente
    t.edificio(0.14, 0.34, 165, gris, 2, 9, agua=0)
    t.caja(t.x(0.13), PISO - 182, 0.36 * CW, 20, _k(gris, 1.12))
    for k in range(4):
        t.caja(t.x(0.17 + 0.09 * k), PISO - 226, 26, 44, _k(gris, 0.9))
    t.poli([(t.x(0.27), PISO - 180), (t.x(0.31), PISO - 232), (t.x(0.35), PISO - 180)], gris, 1.05)
    t.bola(t.x(0.31), PISO - 200, 14, (250, 250, 242))
    t.caja(t.x(0.235), PISO - 92, 0.15 * CW, 92, _k(gris, 1.1))
    for k in range(4):
        x = t.x(0.247 + k * 0.034)
        t.d.rectangle((x, PISO - 74, x + 24, PISO - 18), fill=t.luz((140, 178, 214)))
    t.pie((133, 189, 92), 14)
    for x in range(0, W, 46):                         # la cerquita blanca
        t.raya([(x, PISO), (x, PISO - 34)], (250, 250, 250), 7)
    t.raya([(0, PISO - 28), (W, PISO - 28)], (250, 250, 250), 6)


def _augusta(t: Telon, f: dict) -> None:
    for k in range(-30, 50):                          # la segunda línea de pinos, más clara por la distancia
        t.bola(t.x(0.05 * k), t.y(0.50) - 26 * (k % 3), 74, (104, 150, 122))
    t.d.rectangle((0, t.y(0.50), W, H), fill=t.luz((92, 138, 106)))
    for k in range(-16, 27):
        t.pino(t.x(0.02 + 0.098 * k), t.y(0.575), 430 + 90 * ((k * 5) % 4))
    t.pie((84, 189, 92), 70)
    r = random.Random(4)
    for k in range(330):                              # azaleas
        x, v = r.uniform(0, W), r.uniform(0.528, 0.566)
        q, c = r.uniform(15, 27), r.choice([(237, 89, 153), (250, 140, 184), (217, 56, 115), (250, 250, 250)])
        t.bola(x, t.y(v), q, c, 0.85)
        t.bola(x + r.uniform(-30, 30), t.y(v) + 18, 14, (52, 128, 64), 0.7)
    puente = [(t.x(0.62 + 0.4 * k / 24), PISO - 22 - 62 * math.sin(math.pi * k / 24)) for k in range(25)]      # el puente de piedra
    t.raya(puente, (189, 178, 158), 34)
    t.raya([(x, y - 18) for x, y in puente], (189, 178, 158), 9, 1.2)
    t.pie((84, 189, 92), 26)


# ---------------------------------------------------------------- tenis

def _ashe(t: Telon, f: dict) -> None:
    colores, c = [_hx(q) for q in f["publico"]], 0.05
    t.banda(0.198, 0.235, c, (120, 134, 156), 0.7, 0.9)
    for i, (a, b) in enumerate(((0.235, 0.35), (0.385, 0.435), (0.462, 0.522))):
        t.banda(a - 0.008, 0.56, c, (204, 212, 224))
        t.banda(a, b, c, (41, 87, 168), 0.75, 1.0)
        t.gente(a, b, c, colores, 30 + i, 13 + i)
        t.banda(b, b + 0.012, c, (237, 240, 245), 1.05, 0.9)
        if i:
            t.sombra(a, a + 0.035, c, 0.45)
    t.banda(0.165, 0.198, c, (242, 245, 250), 1.05, 0.9)                      # el techo blanco, abierto, con su armadura
    for k in range(-24, 41):
        x, x2, x3 = (t.x((k + q) / 16) for q in (0, 0.5, 1))
        t.raya([(x, t.yc(0.198, x, c)), (x2, t.yc(0.224, x2, c)), (x3, t.yc(0.198, x3, c))], (247, 247, 252), 7)
    t.sombra(0.224, 0.27, c, 0.4)
    _remata(t, lambda x: t.yc(0.165, x, c), (204, 212, 224))
    t.barda((26, 56, 112), 96)


CANTO_WIMBLEDON = (128, 146, 134)


def _wimbledon(t: Telon, f: dict) -> None:
    colores, verde, c = [_hx(q) for q in f["publico"]], (30, 88, 54), 0.02
    t.banda(0.27, 0.56, c, verde, 0.8, 1.0)
    for i, (a, b) in enumerate(((0.31, 0.405), (0.435, 0.515))):
        t.gente(a, b, c, colores, 40 + i, 15 + i)
        t.banda(b + 0.003, b + 0.018, c, verde, 1.5, 1.2)
        if i:
            t.sombra(a, a + 0.035, c, 0.45)
    t.sombra(0.29, 0.35, c, 0.4)
    # el canto del techo va verde gris, a medio camino entre la sombra de abajo y el cielo: casi blanco, cruzaba la cabeza de
    # quien sostiene la raqueta desde cualquier cámara (170, escena 3)
    t.banda(0.235, 0.29, c, verde, 1.5, 1.05)
    t.banda(0.220, 0.238, c, CANTO_WIMBLEDON, 1.05, 0.9)
    _remata(t, lambda x: t.yc(0.220, x, c), (150, 158, 150))
    t.barda(verde, 100)


def _roland(t: Telon, f: dict) -> None:
    colores, c = [_hx(q) for q in f["publico"]], 0.035
    for i, (a, b) in enumerate(((0.28, 0.375), (0.42, 0.512))):
        t.banda(a - 0.014, 0.56, c, (224, 217, 203))
        t.banda(a, b, c, (158, 107, 71), 0.75, 1.0)
        t.gente(a, b, c, colores, 50 + i, 15 + i)
        if i:
            t.sombra(a - 0.004, a + 0.035, c, 0.45)
    for k in range(-16, 27):                          # los pasillos y sus muros de concreto claro
        x = t.x(0.1 + 0.27 * k)
        t.poli([(x - 9, t.yc(0.392, x, c)), (x + 9, t.yc(0.392, x, c)), (x + 11, t.yc(0.41, x, c)), (x - 11, t.yc(0.41, x, c))], (70, 66, 62))
    _remata(t, lambda x: t.yc(0.266, x, c), (224, 217, 203))
    t.barda((24, 92, 70), 118)


# ---------------------------------------------------------------- otros

def _springfield(t: Telon, f: dict) -> None:
    """El gimnasio de 1891: ladrillo con ventanas altas, balcón con barandal y la canasta de duraznos clavada en él. El
    ladrillo va oscuro y las ventanas en penumbra: claros, el oro de «1891» se perdía en los vidrios (crítica del 29 dic)."""
    r = random.Random(5)
    t.d.rectangle((0, 0, W, H), fill=(104, 66, 50))
    for y in range(0, H, 26):                         # ladrillo
        for x in range(-60, W, 66):
            q = r.random()
            t.d.rectangle((x + (33 if y // 26 % 2 else 0), y, x + (33 if y // 26 % 2 else 0) + 62, y + 22), fill=_k((138, 80, 58), 0.88 + 0.2 * q))
    for k in range(-8, 14):
        x = t.x(0.02 + 0.2 * k) + 14
        a, b = t.y(0.13), t.y(0.32)
        t.d.rounded_rectangle((x - 14, a - 14, x + 186, b + 14), radius=74, fill=_k(MADERA, 0.8))
        t.d.rounded_rectangle((x, a, x + 172, b), radius=60, fill=(92, 124, 142))
        t.d.rounded_rectangle((x, (a + b) / 2, x + 172, b), radius=60, fill=(112, 142, 154))
        for q in (0.33, 0.66):
            t.raya([(x + 172 * q, a), (x + 172 * q, b)], MADERA, 8, 0.8)
        for q in (0.27, 0.52, 0.77):
            t.raya([(x, a + (b - a) * q), (x + 172, a + (b - a) * q)], MADERA, 8, 0.8)
    t.sombra(0.427, 0.50, 0, 0.6)
    for x in range(0, W, 38):
        t.caja(x, t.y(0.352), 13, t.y(0.405) - t.y(0.352), (150, 102, 62), 0.3)
    t.caja(0, t.y(0.342), W, 0.013 * CH, _k(MADERA, 1.15), 0)
    t.caja(0, t.y(0.405), W, 0.024 * CH, MADERA, 0)
    for k in range(-2, 4):                            # espalderas de gimnasia
        x0, x1 = t.x(0.02 + 0.98 * k), t.x(0.24 + 0.98 * k)
        for j in range(8):
            t.raya([(x0, t.y(0.455 + 0.017 * j)), (x1, t.y(0.455 + 0.017 * j))], MADERA, 11, 1.05)
        for x in (x0, x1):
            t.raya([(x, t.y(0.445)), (x, PISO)], MADERA, 16, 0.85)
    for k in (-1, 0, 1):
        x, y = t.x(0.80 + k), t.y(0.408)
        for j in range(12):
            a, b = -1 + j / 6, -1 + (j + 1) / 6
            t.poli([(x + 92 * a, y - 14), (x + 92 * b, y - 14), (x + 66 * b, y + 118), (x + 66 * a, y + 118)], (224, 173, 97), (1.12, 0.94)[j % 2] - 0.02 * j)
        for dy, w in ((-20, 98), (44, 84), (104, 72)):
            t.caja(x - w, y + dy, 2 * w, 18, (194, 138, 71), 0.35)
    t.caja(0, PISO - 34, W, 40, MADERA, 0)


def duela(ruta: Path) -> Path:
    """El piso de aquel gimnasio: tablas de madera sin pintar. La cancha de hoy, con su línea de tres y su área, no existía."""
    from PIL import Image, ImageDraw, ImageFilter
    r = random.Random(9)
    w, h, tabla = 2000, 3200, 22
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for x in range(0, w, tabla):
        y = -r.randint(0, 500)
        while y < h:
            largo = r.randint(420, 900)
            d.rectangle((x, y, x + tabla, y + largo), fill=_k((158, 104, 62), r.uniform(0.86, 1.1)))
            d.line((x, y, x + tabla, y), fill=(74, 44, 26), width=2)
            y += largo
        d.line((x, 0, x, h), fill=(92, 56, 34), width=2)
    veta = Image.effect_noise((w, h // 16), 40).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.7))
    Image.composite(im, im.point(lambda v: int(v * 0.84)), veta).save(ruta)
    return ruta


def _alberca68(t: Telon, f: dict) -> None:
    for y in range(0, PISO):
        t.d.line((0, y, W, y), fill=_mezcla((120, 126, 134), (206, 206, 200), min(1, y / t.y(0.2)) if y < t.y(0.2) else 1.0))
    for k in range(26):                               # el techo cuelga: más bajo al centro
        v = 0.18 - 0.016 * k
        t.raya([(x, t.y(v) - 52 * ((x - W / 2) / CW) ** 2) for x in range(0, W + 60, 60)], (104, 110, 120), 7)
    t.banda(0.155, 0.225, 0.012, (158, 92, 66))
    t.banda(0.215, 0.41, 0.012, (184, 181, 173), 0.8, 1.0)
    t.gente(0.222, 0.395, 0.012, [_hx(c) for c in f["publico"]], 60, 15)
    for k in range(-5, 9):
        x = t.x(0.2 + 0.3 * k)
        t.poli([(x - 13, t.yc(0.222, x, 0.012)), (x + 13, t.yc(0.222, x, 0.012)), (x + 18, t.y(0.405)), (x - 18, t.y(0.405))], (204, 201, 194))
    t.sombra(0.222, 0.28, 0.012, 0.45)
    t.barda((173, 102, 77), 82)


def _paris(t: Telon, f: dict) -> None:
    x = t.x(0.155)                                    # la Torre Eiffel, a lo lejos
    perfil = [(0.53, 88), (0.505, 66), (0.478, 50), (0.45, 36), (0.408, 24), (0.36, 14), (0.30, 8), (0.255, 5)]
    for s, k in ((-1, 1.05), (1, 0.85)):
        t.poli([(x, t.y(0.53))] + [(x + s * w, t.y(v)) for v, w in perfil] + [(x, t.y(0.255))], (158, 136, 118), k)
    t.poli([(x - 46, t.y(0.531))] + [(x + 46 * math.cos(math.pi * (1 - j / 12)), t.y(0.531) - 74 * math.sin(math.pi * j / 12)) for j in range(13)], (196, 220, 236))
    for v, w in ((0.478, 60), (0.408, 32)):
        t.caja(x - w, t.y(v), 2 * w, 15, (140, 116, 98))
    t.raya([(x, t.y(0.255)), (x, t.y(0.235))], (150, 128, 110), 4)
    for u, a in ((0.77, 330), (0.94, 390), (1.11, 350), (1.28, 400), (1.45, 340), (-0.22, 340), (-0.39, 390), (-0.56, 350)):
        t.edificio(u, 0.17, a, (230, 217, 189), 5, 4, (115, 128, 148), 62)
    c, x, w, a = (226, 212, 180), t.x(0.5), 175, 330   # el Arco del Triunfo
    t.caja(x - w, PISO - a, 2 * w, a, c)
    arco = [(x - 62, PISO), (x - 62, PISO - 170)] + [(x - 62 * math.cos(math.pi * j / 12), PISO - 170 - 62 * math.sin(math.pi * j / 12)) for j in range(13)] + [(x + 62, PISO)]
    t.poli(arco, (170, 200, 222))
    t.raya(arco[1:-1], c, 9, 0.75)
    t.caja(x - w - 12, PISO - a + 58, 2 * w + 24, 16, c)
    t.caja(x - w - 12, PISO - a - 12, 2 * w + 24, 22, c)
    for s in (-1, 1):
        t.caja(x + s * 118 - 34, PISO - 220, 68, 96, _k(c, 0.86))
        t.caja(x + s * 118 - 38, PISO - 96, 76, 70, _k(c, 0.92))
    for k in range(-9, 10):                           # los árboles de la avenida, más grandes hacia la cámara
        if abs(k) >= 1:
            q = min(abs(k), 6)
            t.arbol(x + math.copysign(CW * (0.125 + 0.085 * abs(k)), k), PISO - 20, 40 + 13 * q, (62, 134, 72))
    t.d.rectangle((0, PISO - 122, W, H), fill=t.luz((190, 184, 170)))
    t.gente(0.52, 0.565, 0, [_hx(q) for q in f["publico"]], 70, 19)
    t.d.rectangle((0, PISO - 56, W, H), fill=t.luz((226, 227, 232)))           # la valla
    for x in range(0, W, 38):
        t.raya([(x, PISO - 52), (x, PISO)], (150, 156, 172), 5)
    t.raya([(0, PISO - 54), (W, PISO - 54)], (244, 245, 248), 8)


def _hayward(t: Telon, f: dict) -> None:
    colores, c = [_hx(q) for q in f["publico"]], 0.03
    x = t.x(0.80)
    t.caja(x, t.y(0.13), 96, t.y(0.40) - t.y(0.13), (189, 194, 202))           # la torre, gris
    for k in range(6):
        t.raya([(x, t.y(0.15 + 0.035 * k)), (x + 96, t.y(0.165 + 0.035 * k))], (133, 140, 153), 6)
    t.banda(0.33, 0.37, c, (92, 104, 104), 0.8, 1.0)
    for i, (a, b) in enumerate(((0.36, 0.445), (0.475, 0.56))):
        t.banda(a - 0.008, 0.60, c, (219, 222, 219))
        t.banda(a, b, c, (36, 107, 66), 0.75, 1.0)
        t.gente(a, b, c, colores, 80 + i, 15 + i)
        if i:
            t.sombra(a, a + 0.03, c, 0.45)
    t.sombra(0.337, 0.39, c, 0.4)
    t.banda(0.245, 0.335, c, (214, 233, 245), 1.06, 0.92)                      # el techo claro y sus costillas de madera
    for k in range(-15, 26):
        x = t.x((k + 0.5) / 10)
        izq = [(-13, 0.247), (-14, 0.275), (-19, 0.30), (-32, 0.322), (-58, 0.336)]
        for s, m in ((1, 1.08), (-1, 0.84)):
            t.poli([(x, t.yc(0.247, x, c))] + [(x + s * a, t.yc(v, x + s * a, c)) for a, v in izq] + [(x, t.yc(0.336, x, c))], (214, 158, 97), m)
    t.barda((36, 107, 66), 40)


def _jahn(t: Telon, f: dict) -> None:
    for k in range(-15, 26):
        t.arbol(t.x(0.02 + 0.107 * k), t.y(0.465), 52 + 12 * (k % 3), (82, 140, 82))
    for u, dx in ((0.16, 40), (0.84, -40), (-0.7, 40), (1.7, -40)):            # torres de luz inclinadas hacia la cancha
        x, y = t.x(u), t.y(0.18)
        t.poli([(x - 16, t.y(0.46)), (x + 16, t.y(0.46)), (x + dx + 8, y), (x + dx - 8, y)], (178, 184, 191))
        t.caja(x + dx - 92, y - 38, 184, 76, (206, 210, 214))
        for i in range(5):
            for j in range(2):
                t.bola(x + dx - 72 + 36 * i, y - 17 + 34 * j, 13, (250, 248, 226))
    t.banda(0.445, 0.60, 0.02, (204, 201, 191))
    t.gente(0.455, 0.545, 0.02, [_hx(c) for c in f["publico"]], 90, 16)
    t.barda((168, 166, 158), 52)


TIPOS = {"dodger": (_dodger, 0.55), "yankee": (_yankee, 0.55), "campo_siglo_xix": (_campo_siglo_xix, 0.55), "links": (_links, 0.58),
         "st_andrews": (_st_andrews, 0.565), "augusta": (_augusta, 0.58), "ashe": (_ashe, 0.55), "wimbledon": (_wimbledon, 0.55),
         "roland_garros": (_roland, 0.55), "springfield": (_springfield, 0.6), "alberca68": (_alberca68, 0.44), "paris": (_paris, 0.58),
         "hayward": (_hayward, 0.58), "jahn": (_jahn, 0.58)}


def suave(im, publico: bool):
    """El dibujo de un fondo en gris (0 a 255), como arreglo y ya suavizado, para medir si lo que queda detrás de una cabeza
    cambia de claro a oscuro: (arreglo, de qué fracción a qué fracción del ancho del dibujo cubre). Un dibujo con público
    (la tribuna) se reduce y se desenfoca hasta que la gente pintada deja de contar y quedan sus franjas (el frente de un
    balcón, el canto de un techo); el de un piso se deja casi como está: sus rayas son delgadas."""
    import numpy as np
    from PIL import Image, ImageFilter
    w, h = im.size
    u0, u1 = 0.0, 1.0
    if publico and w > ANCHO_MEDIDO:                  # el telón llega cuatro veces más ancho que lo que alcanza a verse
        u0, u1 = (w - ANCHO_MEDIDO) / 2 / w, (w + ANCHO_MEDIDO) / 2 / w
        im = im.crop((int(u0 * w), 0, int(u1 * w), h))
    g = im.convert("L")
    if publico:
        g = g.resize((max(1, g.size[0] // 4), max(1, g.size[1] // 4)), Image.BOX)
    return np.asarray(g.filter(ImageFilter.GaussianBlur(SUAVE if publico else 1)), dtype=np.float32), u0, u1


ANCHO_MEDIDO = 6400       # pixeles del centro de un telón que se miden (64 unidades: más allá no llega ninguna toma)
SUAVE = 3                 # desenfoque del dibujo de una tribuna ya reducido a la cuarta parte (12 pixeles del original)


def salto(tonos: list, paso: int = 1) -> float:
    """El mayor cambio de tono entre dos muestras de una fila de ellas, separadas `paso` lugares. Una muestra sin dato (None:
    la mirada no llegó a nada) vale lo que la anterior."""
    llenos, antes = [], None
    for t in tonos:
        antes = t if t is not None else antes
        llenos.append(antes)
    llenos = [t for t in llenos if t is not None]
    return max((abs(b - a) for a, b in zip(llenos, llenos[paso:])), default=0.0)


def telon(clave: str, noche: bool | None = None, festejo: bool = False):
    """El fondo de la sede, del tamaño de escena_lab3d.fondo_lab. Con `festejo`, su público festeja. La gente pintada queda
    en `publico_lab3d.ULTIMO`, para el control."""
    from PIL import ImageFilter
    f = sedes()[clave]
    pinta, v0 = TIPOS[f["tipo"]] if f.get("tipo") else (_estadio, 0.58)
    t = Telon(f.get("noche", False) if noche is None else bool(noche), v0, festejo)
    t.clave = clave
    U.ULTIMO.clear()
    pinta(t, f)
    return t.im.filter(ImageFilter.GaussianBlur(2.5))


def publico(clave: str, noche: bool | None = None, festejo: bool = False) -> list:
    """La gente que se pinta en las gradas de la sede (lista de `publico_lab3d.Persona`)."""
    telon(clave, noche, festejo)
    return list(U.ULTIMO)


# ---------------------------------------------------------------- lo que en esa sede está sobre el piso, ya con volumen

def puente(E, S, x: float, y: float, largo: float) -> None:
    """El puente Swilcan de Saint Andrews: un arco bajo de piedra con sus pretiles, sobre el arroyo."""
    import bpy
    piedra = E.material("lab_piedra", (0.36, 0.32, 0.26), 0.9)
    claro = E.material("lab_piedra_c", (0.46, 0.42, 0.34), 0.9)
    agua = E.material("lab_arroyo", (0.03, 0.12, 0.18), 0.15)
    a = largo / 2

    def lomo(q):
        return 0.06 + 0.62 * (1 - q * q)
    r, n = random.Random(8), 22
    for k in range(n):                                # dovelas y pretiles, piedra por piedra
        q0, q1 = -1 + 2 * k / n, -1 + 2 * (k + 1) / n
        z = lomo((q0 + q1) / 2)
        giro = math.atan2(lomo(q0) - lomo(q1), a * (q1 - q0))
        for dy, alto, sube, m in ((0.0, 0.2, 0.0, piedra), (-0.62, 0.3, 0.2, claro), (0.62, 0.3, 0.2, claro)):
            o = S.caja("puente", (x + a * (q0 + q1) / 2, y + dy, z + sube), (a * (q1 - q0) * 1.03, 1.4 if not dy else 0.24, alto * r.uniform(0.9, 1.08)), m, 0.03, rot=(0, giro, 0))
            o["sin_choque"] = 1
    for s in (-1, 1):                                 # los estribos
        S.caja("estribo", (x + s * a * 0.86, y, 0.1), (a * 0.36, 1.35, 0.42), piedra, 0.05)["sin_choque"] = 1
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, 0.012), rotation=(0, 0, math.radians(8)))
    o = bpy.context.object
    o.scale = (a * 0.9, 9, 1)
    o.data.materials.append(agua)
    o["sin_choque"] = 1


def main() -> None:
    import sys

    from PIL import Image
    claves = sys.argv[2:] or list(sedes())
    w, h, cols = 330, 587, 8
    hoja = Image.new("RGB", (w * cols, h * -(-len(claves) // cols)))
    for i, k in enumerate(claves):
        im = telon(k)
        lado = 700
        im = im.crop((W // 2 - lado, 0, W // 2 + lado, H)).crop((160, PISO - 1480, 1240, PISO + 440))
        im.paste((90, 150, 90), (0, 1480, 1080, 1920))
        hoja.paste(im.resize((w, h), Image.LANCZOS), (i % cols * w, i // cols * h))
    hoja.save(sys.argv[1], quality=90)


if __name__ == "__main__":
    main()
