"""El público de las tribunas del laboratorio 3D (ver sports/lab3d.py): quién se sienta dónde, cómo es cada quien y cómo se pinta.

Lo usan las dos tribunas del laboratorio: la de las sedes reales (`sedes_lab3d.Telon.gente`) y la de cuando no hay sede
(`escena_lab3d.fondo_lab`). Antes cada una pintaba la suya, y las dos eran una cuadrícula del mismo muñeco: la misma cabeza,
los mismos hombros y cinco colores repartidos al azar (lista de SM del 28 dic: 100 y 169 a 173, y 179). Aquí cada persona es
distinta (complexión, estatura, peinado o gorra, prenda y postura), se sienta a su manera (se mueve en su asiento, hay
asientos vacíos juntos y pasillos), lleva su propio tono de los colores de la sede, las filas del fondo salen más chicas y
cada cuerpo se oscurece hacia abajo, a la sombra de la fila de adelante. Todo apagado: el público acompaña, no compite.

`sentar` decide a la gente, `vestir` le da los tonos con que de verdad se pinta, `pintar` la dibuja y `revisar` mide lo
pintado con las reglas de `CALIDAD.md`. Lo que se pintó para la escena queda en `ULTIMO`, que es lo que mira el control.
"""
from __future__ import annotations

import colorsys
import math
import random
from typing import Callable, NamedTuple

PIELES = ((238, 190, 150), (205, 150, 108), (150, 100, 66), (98, 64, 42), (246, 210, 176))
PELOS = ((30, 24, 22), (70, 44, 26), (150, 104, 50), (20, 18, 20), (104, 70, 40), (186, 184, 178), (196, 158, 92))
SOMBREROS = ((92, 82, 70), (78, 69, 58), (52, 50, 54), (118, 104, 86), (206, 190, 150), (64, 58, 66))
PAJA = ((222, 204, 160), (236, 226, 200), (204, 180, 132))
CLAROS = ((236, 234, 226), (214, 212, 206), (58, 60, 70), (232, 224, 204))      # lo que asoma bajo una chamarra abierta

PASO, FILA = 2.7, 2.3          # de asiento a asiento y de fila a fila, en veces el tamaño de la persona
FONDO_CHICO = 0.78             # la fila del fondo se pinta a esta parte del tamaño de la de adelante (más lo que le toque)
SE_MUEVE = 0.2                 # cuánto se corre cada quien de su asiento, en partes del paso
PASILLO = (13, 19)             # cada cuántos asientos de la primera fila pasa una escalera
SOMBRA_ABAJO = 0.62            # la luz de la parte baja del cuerpo: la tapa la fila de adelante
SOMBRA_PRIMERA = 0.86          # la primera fila no tiene a nadie delante: apenas se oscurece
APAGA = 0.46                   # cuánto se va al gris la ropa del público (era 0.24: competía con quien habla)
DETALLE_DESDE = 9.5            # más chica que esto (pixeles), una persona ya no lleva bufanda, cuello ni manos: no se verían

# qué tan seguido sale cada cosa (se reparte con un número al azar por persona, así que la misma semilla da la misma gente)
CUERPOS = (("nino", 0.08), ("delgado", 0.27), ("medio", 0.40), ("ancho", 0.25))
PEINADOS = {"dia": (("corto", 0.27), ("largo", 0.19), ("rizado", 0.10), ("gorra", 0.17), ("chongo", 0.08), ("calvo", 0.07),
                    ("pamela", 0.07), ("gorro", 0.05)),
            "noche": (("corto", 0.30), ("largo", 0.21), ("rizado", 0.11), ("gorra", 0.12), ("chongo", 0.08), ("calvo", 0.07),
                      ("gorro", 0.11)),
            "epoca": (("sombrero", 0.58), ("gorra", 0.17), ("corto", 0.12), ("calvo", 0.05), ("chongo", 0.05), ("largo", 0.03))}
PRENDAS = (("lisa", 0.44), ("abierta", 0.22), ("cuello", 0.14), ("franja", 0.10), ("bufanda", 0.10))
# de la más animada a la más quieta: quien ya festejaba en una escena tranquila sigue festejando en el festejo
POSES = {False: (("de_pie", 0.02), ("brazos", 0.04), ("brazo", 0.04), ("aplaude", 0.10), ("inclinado", 0.14), ("sentado", 0.66)),
         True: (("de_pie", 0.16), ("brazos", 0.33), ("brazo", 0.14), ("en_alto", 0.08), ("aplaude", 0.13), ("inclinado", 0.04),
                ("sentado", 0.12))}
FESTEJAN = {"de_pie", "brazos", "brazo", "en_alto"}

# ---------------------------------------------------------------- las reglas (CALIDAD.md, «Laboratorio 3D»)
MIN_SILUETAS = 24              # 169: siluetas distintas (complexión, peinado, prenda y postura) en una tribuna (o 4 de cada 10 personas)
MAX_MISMA_SILUETA = 0.2        # 169: y ninguna pasa de la quinta parte de la gente
MIN_TONOS = 10                 # 170: tonos de ropa que se distinguen en cada tramo de 40 personas (eran los de la ficha, repetidos: de 3 a 8)
TRAMO = 40
MAX_EN_SU_LUGAR = 0.6          # 171: parte de la gente que queda a un paso exacto de su vecino
MIN_SUBE_Y_BAJA = 0.14         # 171: cuánto suben y bajan las cabezas de una fila, en veces su tamaño
MAX_FONDO = 0.9                # 172: tamaño de la fila del fondo frente a la de adelante, en gradas de tres filas o más
MAX_LUZ_ABAJO = 0.8            # 173: luz de la parte baja del cuerpo frente a la de los hombros, en promedio
MAX_CROMA = 0.16               # 179: qué tan viva es, en promedio, la ropa ya pintada (0 a 1; era de 0.18 a 0.32 donde hay color)
MIN_FESTEJO, MAX_SIN_FESTEJO = 0.45, 0.2      # 100: parte de la gente con los brazos arriba o de pie, con festejo y sin él
MIN_GENTE = 40                 # con menos gente pintada no hay qué medir (una carretera, una orilla)

ULTIMO: list = []              # la gente del telón que se pintó para esta escena (lo llenan las dos tribunas)


class Persona(NamedTuple):
    """Una persona ya pintada: dónde quedó su cabeza y con qué tonos se dibujó."""
    x: float
    y: float
    tam: float                 # su unidad de dibujo, en pixeles del telón (la cabeza mide 1.3 de ancho)
    fila: int                  # 0 = la del fondo
    filas: int
    grada: int                 # qué nivel de la tribuna
    paso: float                # de asiento a asiento en su fila
    cuerpo: str
    peinado: str
    prenda: str
    pose: str
    ancho: float
    cabeza: float
    ropa: tuple
    baja: tuple
    piel: tuple
    pelo: tuple
    detalle: tuple
    gesto: tuple               # lo que cambia de una persona a otra dentro de la misma postura (hacia dónde sube cada brazo…)


class Plaza(NamedTuple):
    """Una persona antes de pintarla: su asiento y cómo es, con los colores todavía sin la luz del lugar."""
    x: float
    v: float                   # a qué altura de la grada va su fila (0 = arriba, 1 = abajo)
    sube: float                # cuánto sube o baja su cabeza de la línea de su fila, en veces su tamaño
    tam: float
    fila: int
    filas: int
    paso: float
    luz: float
    cuerpo: str
    peinado: str
    prenda: str
    pose: str
    ancho: float
    cabeza: float
    ropa: tuple
    piel: tuple
    pelo: tuple
    detalle: tuple
    gesto: tuple


def _de(tabla, u: float) -> str:
    """El nombre que toca en una tabla de (nombre, parte) para un número de 0 a 1."""
    suma = 0.0
    for nombre, parte in tabla:
        suma += parte
        if u < suma:
            return nombre
    return tabla[-1][0]


def _matiz(c, r, neutro: bool) -> tuple:
    """El color de la ficha con el tono de una prenda en particular: nadie lleva exactamente el mismo rojo. `neutro` lo deja
    casi gris (un abrigo, una camisa clara), del mismo matiz que la sede."""
    h, s, v = colorsys.rgb_to_hsv(*(q / 255 for q in c))
    h = (h + r.uniform(-0.025, 0.025)) % 1.0
    s = s * (r.uniform(0.1, 0.32) if neutro else r.uniform(0.5, 1.0))
    v = v * (r.uniform(0.42, 0.95) if neutro else r.uniform(0.68, 1.08))
    return tuple(int(255 * max(0.0, min(1.0, q))) for q in colorsys.hsv_to_rgb(h, max(0.0, min(1.0, s)), v))


def escala(fila: int, filas: int) -> float:
    """El tamaño de una fila frente a la de adelante: la del fondo queda más lejos."""
    return 1.0 if filas < 2 else FONDO_CHICO + (1 - FONDO_CHICO) * fila / (filas - 1)


def alturas(filas: int) -> list:
    """A qué altura de la grada va cada fila (0 = arriba, 1 = abajo): las del fondo, más juntas."""
    pesos = [escala(f, filas) for f in range(filas)]
    total, suma, out = sum(pesos), 0.0, []
    for p in pesos:
        out.append(suma / total)
        suma += p
    return out


def sentar(semilla, x0: float, x1: float, tam: float, filas: int, colores, *, noche: bool = False, sombreros: bool = False,
           festejo: bool = False, bufandas: bool = False, lleno: float = 0.95, paso: float = PASO, luces=None) -> list:
    """La gente de una grada, por filas y de atrás hacia adelante: `filas` listas de `Plaza`. La misma semilla sienta a la
    misma gente (el mismo público en todas las escenas del video); con `festejo` solo cambia la postura. `luces` da la luz
    de cada fila si la tribuna tiene la suya (bajo un techo, las del fondo van más oscuras)."""
    r = random.Random(semilla)
    ancho_primera = tam * paso
    pasillos, x = [], x0 + ancho_primera * r.uniform(5, PASILLO[1])
    while x < x1:
        pasillos.append(x)
        x += ancho_primera * r.randint(*PASILLO)
    peinados = PEINADOS["epoca" if sombreros else "noche" if noche else "dia"]
    arriba = alturas(filas)
    out = []
    for f in range(filas):
        e = escala(f, filas)
        t, lado = tam * e, tam * e * paso
        luz = luces[f] if luces else 0.78 + 0.2 * (f + 1) / filas
        fila, vacio, antes = [], False, None
        x = x0 + lado * r.uniform(0.0, 1.0)
        while x <= x1:
            # una tirada de cada cosa por asiento, se siente alguien o no: así un asiento vacío no le cambia la ropa al de junto
            u = [r.random() for _ in range(12)]
            corre, sube = r.uniform(-SE_MUEVE, SE_MUEVE), r.uniform(-0.16, 0.16)
            ropa_r = random.Random(r.getrandbits(32))
            vacio = u[0] < (0.4 if vacio else 1 - lleno)                 # los asientos vacíos salen juntos
            en_pasillo = any(abs(x - p) < 0.62 * lado for p in pasillos)
            px, x = x + corre * lado, x + lado
            if vacio or en_pasillo or not x0 + t * 0.4 <= px <= x1 - t * 0.4:
                antes = None
                continue
            cuerpo = _de(CUERPOS, u[1])
            nino = cuerpo == "nino"
            talla = 0.7 if nino else 0.9 + 0.24 * u[2]
            ancho = {"nino": 0.8, "delgado": 0.88, "medio": 1.0, "ancho": 1.18}[cuerpo] * (0.95 + 0.1 * u[3])
            peinado = _de(peinados, u[4])
            prenda = _de(PRENDAS, u[5])
            if prenda == "bufanda" and not bufandas:
                prenda = "lisa"
            pose = _de(POSES[bool(festejo)], u[6])
            if pose == "en_alto" and not bufandas:
                pose = "brazos"
            if sombreros and not festejo and pose in FESTEJAN:         # el público de época mira con el sombrero puesto
                pose = "sentado"
            base = antes if antes is not None and u[7] < 0.3 else ropa_r.choice(colores)    # los amigos van del mismo color
            antes = base
            ropa = _matiz(base, ropa_r, u[8] < 0.24)
            otro = ropa_r.choice([c for c in colores if c != base] or list(colores))
            if peinado in ("sombrero", "pamela"):
                detalle = ropa_r.choice(SOMBREROS if peinado == "sombrero" else PAJA)
            elif prenda == "abierta" and peinado not in ("gorra", "gorro"):
                detalle = ropa_r.choice(CLAROS)
            else:
                detalle = _matiz(otro, ropa_r, False)
            gesto = (1.0 if u[9] < 0.5 else -1.0, 0.8 + 0.9 * u[10], -1.65 + 1.0 * u[11], 0.8 + 0.9 * u[3], -1.65 + 1.0 * u[2])
            fila.append(Plaza(px, arriba[f], sube + (1 - talla) * 1.5 - (1.1 if pose == "de_pie" else 0.0), t * (0.94 if nino else 1.0),
                              f, filas, lado, luz, cuerpo, peinado, prenda, pose, ancho, 0.9 if nino else 0.93 + 0.14 * u[3],
                              ropa, ropa_r.choice(PIELES), ropa_r.choice(PELOS), detalle, gesto))
        out.append(fila)
    return out


def vestir(q: Plaza, y: float, tono: Callable, grada: int = 0) -> Persona:
    """La persona ya con los tonos del lugar: `tono(color, luz)` da el color a la luz de la escena."""
    abajo = SOMBRA_PRIMERA if q.fila == q.filas - 1 else SOMBRA_ABAJO
    return Persona(q.x, y, q.tam, q.fila, q.filas, grada, q.paso, q.cuerpo, q.peinado, q.prenda, q.pose, q.ancho, q.cabeza,
                   tono(q.ropa, q.luz), tono(q.ropa, q.luz * abajo), tono(q.piel, q.luz), tono(q.pelo, q.luz),
                   tono(q.detalle, q.luz), q.gesto)


def _k(c, k: float) -> tuple:
    return tuple(max(0, min(255, int(v * k))) for v in c)


def pintar(d, p: Persona) -> None:
    """Dibuja a una persona en el lienzo `d` (ImageDraw), con volumen y sin contornos: brazos, cuerpo (más oscuro hacia
    abajo), prenda, pelo o gorra y cara."""
    t, x, y, a = p.tam, p.x, p.y, p.ancho
    fino = t >= DETALLE_DESDE
    lado, mx, my, nx, ny = p.gesto
    hx, hy = (x + lado * 0.3 * t, y + 0.12 * t) if p.pose == "inclinado" else (x, y)
    manos = []
    if p.pose in ("brazos", "de_pie", "en_alto", "brazo"):
        for sx, dx, dy in ((-1, mx, my), (1, nx, ny)):
            if p.pose == "brazo" and sx != lado:
                continue
            m = (x + sx * dx * t, y + dy * t)
            d.line((x + sx * 0.9 * a * t, y + 1.3 * t, *m), fill=p.ropa, width=max(2, int(t * 0.46)))
            d.ellipse((m[0] - t * 0.32, m[1] - t * 0.36, m[0] + t * 0.32, m[1] + t * 0.3), fill=p.piel)
            manos.append(m)
    if p.pose == "en_alto" and len(manos) == 2:       # la bufanda estirada entre las dos manos
        (ax, ay), (bx, by) = manos
        d.line((ax, ay, (ax + bx) / 2, (ay + by) / 2 + 0.28 * t, bx, by), fill=p.detalle, width=max(2, int(t * 0.5)), joint="curve")
    w, pie = 1.12 * a * t, y + (4.1 if p.pose == "de_pie" else 3.0) * t
    d.rounded_rectangle((x - w, y + 0.72 * t, x + w, pie), radius=int(t * 0.7), fill=p.ropa)
    d.rectangle((x - w, y + 1.75 * t, x + w, pie), fill=tuple((a + b) // 2 for a, b in zip(p.ropa, p.baja)))
    d.rectangle((x - w, y + 2.3 * t, x + w, pie), fill=p.baja)
    if fino:
        if p.prenda == "abierta":
            d.rectangle((x - 0.3 * t, y + 0.8 * t, x + 0.3 * t, pie), fill=p.detalle)
        elif p.prenda == "franja":
            d.rectangle((x - 0.34 * t, y + 0.8 * t, x + 0.34 * t, pie), fill=p.detalle)
        elif p.prenda == "cuello":
            d.polygon(((x - 0.5 * t, y + 0.74 * t), (x + 0.5 * t, y + 0.74 * t), (x, y + 1.45 * t)), fill=p.detalle)
        elif p.prenda == "bufanda":
            d.rounded_rectangle((x - 0.82 * t, y + 0.62 * t, x + 0.82 * t, y + 1.16 * t), radius=int(t * 0.25), fill=p.detalle)
            d.rectangle((x + lado * 0.2 * t - 0.2 * t, y + 1.0 * t, x + lado * 0.2 * t + 0.2 * t, y + 2.1 * t), fill=_k(p.detalle, 0.88))
        if p.pose == "aplaude":
            for sx in (-1, 1):
                d.line((x + sx * 0.95 * a * t, y + 1.45 * t, x + sx * 0.2 * t, y + 1.62 * t), fill=_k(p.ropa, 0.9), width=max(2, int(t * 0.4)))
            d.ellipse((x - 0.38 * t, y + 1.3 * t, x + 0.38 * t, y + 1.9 * t), fill=p.piel)
    c = p.cabeza
    cara = (hx - 0.64 * c * t, hy - 0.45 * t, hx + 0.64 * c * t, hy + 0.9 * t)
    if p.peinado == "largo":                          # cae a los lados de la cara, hasta los hombros
        d.rounded_rectangle((hx - 0.88 * c * t, hy - 0.3 * t, hx + 0.88 * c * t, hy + 1.55 * t), radius=int(t * 0.4), fill=p.pelo)
    if p.peinado == "rizado":
        d.ellipse((hx - 1.02 * c * t, hy - 1.2 * t, hx + 1.02 * c * t, hy + 0.7 * t), fill=p.pelo)
    elif p.peinado != "calvo":
        d.ellipse((hx - 0.8 * c * t, hy - 0.92 * t, hx + 0.8 * c * t, hy + 0.92 * t), fill=p.pelo)
    if p.peinado == "chongo":
        d.ellipse((hx - 0.38 * t, hy - 1.42 * t, hx + 0.38 * t, hy - 0.7 * t), fill=p.pelo)
    if p.peinado == "calvo":
        d.ellipse((hx - 0.66 * c * t, hy - 0.84 * t, hx + 0.66 * c * t, hy + 0.9 * t), fill=p.piel)
    d.ellipse(cara, fill=_k(p.piel, 0.9))                               # la cara, con la luz de arriba a la izquierda
    d.ellipse((hx - 0.56 * c * t, hy - 0.4 * t, hx + 0.36 * c * t, hy + 0.62 * t), fill=p.piel)
    if p.peinado in ("gorra", "gorro"):
        d.pieslice((hx - 0.78 * c * t, hy - 1.02 * t, hx + 0.78 * c * t, hy + 0.36 * t), 180, 360, fill=p.detalle)
        banda = _k(p.detalle, 0.66 if p.peinado == "gorra" else 1.16)
        d.rounded_rectangle((hx - 0.7 * c * t, hy - 0.46 * t, hx + 0.7 * c * t, hy - 0.2 * t), radius=max(1, int(t * 0.1)), fill=banda)
    elif p.peinado in ("sombrero", "pamela"):
        ala = 1.2 if p.peinado == "sombrero" else 1.5
        d.rounded_rectangle((hx - 0.75 * t, hy - 1.1 * t, hx + 0.75 * t, hy - 0.2 * t), radius=max(2, int(t * 0.3)), fill=p.detalle)
        d.ellipse((hx - ala * t, hy - 0.47 * t, hx + ala * t, hy - 0.05 * t), fill=_k(p.detalle, 0.84))


# ---------------------------------------------------------------- la tribuna de cuando no hay sede

ROPA_SIN_SEDE = ((214, 76, 66), (236, 178, 60), (52, 150, 128), (70, 112, 200), (225, 225, 228), (130, 88, 170), (232, 128, 58),
                 (60, 66, 92))
TAM_SIN_SEDE = 18.0            # la cabeza de 14.5 pixeles de radio, como era
FILAS_SIN_SEDE = 18            # eran 13, de 58 pixeles: a la gente se le veía el cuerpo entero y entre fila y fila, el concreto
ANCHO_TELON = 4400


def luces_sin_sede(noche: bool) -> list:
    """La luz de cada fila de la tribuna sin sede, de la del fondo a la de adelante: bajo el techo se va apagando."""
    n = FILAS_SIN_SEDE
    return [(0.62 if noche else 0.92) - 0.36 * (n - 1 - f) / (n - 1) for f in range(n)]


def escalones_sin_sede(primera: float, alto: float) -> list:
    """La fila del telón donde va el escalón de cada fila de gente, de la del fondo a la de adelante: la de adelante queda
    en `primera` y la del fondo, donde quedaba la última de las trece filas de antes (`alto` es lo que medían todas)."""
    arriba = alturas(FILAS_SIN_SEDE)
    fondo = primera - alto * 12 / 13
    return [fondo + (primera - fondo) * v / arriba[-1] for v in arriba]


def sin_sede(noche: bool, festejo: bool = False, primera: float = 1599.0, alto: float = 754.0) -> list:
    """La gente de la tribuna sin sede (lista de `Persona`, de atrás hacia adelante): `primera` es la fila del telón donde
    se sienta la primera fila y `alto` lo que mide la tribuna. De noche va hacia el azul de la noche."""
    def tono(c, luz):
        g = sum(c) / 3
        if noche:
            return tuple(int((v * 0.5 + g * 0.35 + az * 0.15) * luz) for v, az in zip(c, (60, 80, 150)))
        return tuple(int((v * (1 - APAGA) + g * APAGA) * luz) for v in c)
    escalones = escalones_sin_sede(primera, alto)
    out = []
    for fila in sentar(7, -30.0, ANCHO_TELON + 30.0, TAM_SIN_SEDE, FILAS_SIN_SEDE, ROPA_SIN_SEDE, noche=noche, festejo=festejo,
                       bufandas=True, luces=luces_sin_sede(noche)):
        out += [vestir(q, escalones[q.fila] - 2.43 * q.tam + q.sube * q.tam, tono) for q in fila]
    return out


# ---------------------------------------------------------------- medir lo pintado

def _luz(c) -> float:
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def _croma(c) -> float:
    """Qué tan vivo es un color ya pintado (0 = gris, blanco o negro; 1 = puro y a plena luz)."""
    return (max(c) - min(c)) / 255


def _tono_visible(c) -> tuple:
    """El tono de una prenda como lo distingue el ojo: dos prendas con la misma clave se ven del mismo color. La luz se
    cuenta por pasos de proporción (en lo oscuro un paso chico ya se nota), más cinco grados de viveza y doce matices."""
    h, s, _v = colorsys.rgb_to_hsv(*(q / 255 for q in c))
    return int(math.log2(_luz(c) + 12) * 7), int(s * 5), int(h * 12) if s >= 0.15 else -1


def medir(gente: list) -> dict:
    """Las medidas de un público ya pintado (lista de `Persona`); cada una es la de una regla de `revisar`."""
    filas = {}
    for p in gente:
        filas.setdefault((p.grada, p.fila), []).append(p)
    largas = [sorted(f, key=lambda p: p.x) for f in filas.values() if len(f) >= 12]
    siluetas = {}
    for p in gente:
        k = (p.cuerpo, p.peinado, p.prenda if p.tam >= DETALLE_DESDE else "", p.pose)
        siluetas[k] = siluetas.get(k, 0) + 1
    en_su_lugar, sube = [], []
    for f in largas:
        huecos = [(b.x - a.x) / a.paso for a, b in zip(f, f[1:])]
        en_su_lugar.append(sum(abs(h - round(h)) <= 0.1 for h in huecos) / len(huecos))
        # sin la curva de la grada: lo que cada cabeza se aparta de sus dos vecinas, en veces su tamaño
        aparta = [(b.y - (a.y + c.y) / 2) / b.tam for a, b, c in zip(f, f[1:], f[2:])]
        sube.append((sum(v * v for v in aparta) / len(aparta)) ** 0.5)
    en_orden = sorted(gente, key=lambda p: (p.grada, p.fila, p.x))
    tramos = [en_orden[k:k + TRAMO] for k in range(0, len(en_orden) - TRAMO + 1, TRAMO)]
    fondo = []
    for g in {p.grada for p in gente}:
        adultos = [p for p in gente if p.grada == g and p.cuerpo != "nino"]
        n = max((p.filas for p in adultos), default=0)
        atras, frente = [p.tam for p in adultos if p.fila == 0], [p.tam for p in adultos if p.fila == n - 1]
        if n >= 3 and atras and frente:
            fondo.append((sum(atras) / len(atras)) / (sum(frente) / len(frente)))

    def media(v):
        return sum(v) / len(v) if v else 0.0
    return {
        "gente": len(gente),
        "siluetas": len(siluetas),
        "misma_silueta": max(siluetas.values(), default=0) / max(1, len(gente)),
        "tonos": media([len({_tono_visible(p.ropa) for p in t}) for t in tramos]),
        "en_su_lugar": media(en_su_lugar),
        "sube_y_baja": media(sube),
        "fondo": max(fondo) if fondo else None,
        "luz_abajo": media([_luz(p.baja) / max(1.0, _luz(p.ropa)) for p in gente]),
        "croma": media([_croma(p.ropa) for p in gente]),
        "festejan": media([1.0 if p.pose in FESTEJAN else 0.0 for p in gente]),
    }


def revisar(gente: list, festejo: bool = False) -> list:
    """Las reglas que no cumple un público ya pintado: lista de (regla, medida). Con poca gente no se mide."""
    if len(gente) < MIN_GENTE:
        return []
    m, out = medir(gente), []
    if m["siluetas"] < min(MIN_SILUETAS, 0.4 * m["gente"]) or m["misma_silueta"] > MAX_MISMA_SILUETA:
        out.append(("PUBLICO_CLONADO", m["misma_silueta"]))
    if m["tonos"] < MIN_TONOS:
        out.append(("PUBLICO_COLOR_REPETIDO", m["tonos"]))
    if m["en_su_lugar"] > MAX_EN_SU_LUGAR or m["sube_y_baja"] < MIN_SUBE_Y_BAJA:
        out.append(("PUBLICO_EN_CUADRICULA", m["en_su_lugar"]))
    if m["fondo"] is not None and m["fondo"] > MAX_FONDO:
        out.append(("PUBLICO_SIN_DISTANCIA", m["fondo"]))
    if m["luz_abajo"] > MAX_LUZ_ABAJO:
        out.append(("GRADAS_SIN_FONDO", m["luz_abajo"]))
    if m["croma"] > MAX_CROMA:
        out.append(("PUBLICO_CHILLON", m["croma"]))
    if (m["festejan"] < MIN_FESTEJO) if festejo else (m["festejan"] > MAX_SIN_FESTEJO):
        out.append(("PUBLICO_SIN_FESTEJO" if festejo else "PUBLICO_ALBOROTADO", m["festejan"]))
    return out
