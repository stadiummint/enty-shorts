"""La mano que toca una pelota, en el laboratorio 3D (ver sports/lab3d.py): la palma la ve (sin Blender: son cuentas).

SM, 31 dic, con el video de prueba de beisbol (128): «la mano está vertical y debería estar horizontal y hace que se vea mal.
Pero esto hay que corregirlo hacia todos los deportes». Medido con quien actúa: la palma de la mano que avienta la pelota
quedaba a 119 grados de ella (de canto, con el pulgar arriba, y la pelota sobre la muñeca), la que bota el balón de básquet a 70,
las que enseñan una pelota de beisbol o de golf a 58 y la que detiene el balón en la fábrica a 50. El muñeco de producción no
tiene muñeca: su mano sale derecha del antebrazo y nada decía hacia dónde ve la palma.

Aquí va lo que la jugada pide (`palma_arriba`, `palma_a_la_pelota`), en qué cuadros una mano toca una pelota (`contactos`,
`pesos`) y la regla que lo mide ya vestido (`de_canto`: PALMA_NO_VE_LA_PELOTA). Todo en tamaños del personaje y visto desde su
torso (+x a su izquierda, -y al frente, z sobre la cadera), como en `manos_lab3d`.
"""
from __future__ import annotations

import math

from sports import manos_lab3d as M

TOPE_PALMA = 45.0            # grados entre la palma y la pelota que toca: con más, la mano se ve de canto

# ---------------------------------------------------------------- la palma arriba (la pelota que se avienta o se enseña)
AVIENTA = (-0.33, -0.36, 0.24)       # el centro de la pelota que se avienta, con la mano quieta: a un lado del pecho, no de la cara
LADEA = 15.0                 # la palma arriba, apenas ladeada hacia el cuerpo: es lo que da el antebrazo sin forzarse
ABRE = -20.0                 # y los dedos al frente, apenas hacia afuera
CODO = (0.2, 0.45, -0.8)     # el codo derecho, pegado al costado: con el codo abierto, el antebrazo no alcanza a voltear la palma


def centro_al_aventar(dz: float, radio: float) -> tuple:
    """El centro de la pelota en la mano que la avienta: `dz` es lo que la mano sube o baja (`manos_lab3d.avienta`)."""
    return (AVIENTA[0], AVIENTA[1], AVIENTA[2] + radio + dz)


def en_la_palma(t: float, radio: float, dura: float) -> tuple:
    """El centro de la pelota que alguien enseña en la palma, a los `t` segundos de una escena que dura `dura`: a la altura
    del pecho; la ofrece a la cámara dos veces, como el balón de dos manos (`manos_lab3d.ofrece_el_balon`)."""
    ofrece = M.ofrece_el_balon(t)
    return (-0.24 + 0.008 * math.sin(1.1 * t), -0.38 - 0.04 * ofrece - 0.006 * math.sin(1.7 * t),
            0.25 + radio + 0.035 * ofrece + 0.008 * math.sin(2.2 * t))


def _de_ese_lado(v, lado: str) -> tuple:
    return tuple(v) if lado == "r" else (-v[0], v[1], v[2])


def palma_arriba(quien: dict, lado: str, centro, radio: float) -> dict:
    """El brazo y la mano `lado` de `quien` con la pelota de ese `radio` descansando en la palma (`manos_lab3d.tocar`)."""
    a, b = math.radians(ABRE), math.radians(LADEA)
    dedos = _de_ese_lado((math.sin(a), -math.cos(a), 0.0), lado)
    palma = _de_ese_lado((math.sin(b), 0.0, math.cos(b)), lado)
    hx, hy, hz = quien["hombro"]
    largo, grueso = M.PALMA * quien["nudillo"], quien["palma"]
    return M.tocar(_de_ese_lado((-hx, hy, hz), lado), quien["brazo"], quien["antebrazo"], _de_ese_lado(CODO, lado), tuple(centro),
                   dedos, palma, (largo, grueso + radio, 0.0), lado)


# ---------------------------------------------------------------- la palma hacia la pelota, en cualquier jugada

SUELTA = {"flexion": 50.0, "extension": 50.0, "radial": 18.0, "cubital": 28.0}     # lo que la muñeca da al tocar una pelota


def palma_a_la_pelota(quien: dict, lado: str, centro, hacia, radio: float, dedos, polo) -> dict:
    """La mano `lado` de `quien` que toca la pelota de `radio` en `centro` por el lado contrario a `hacia` (de la mano a la
    pelota), con los dedos lo más cerca de `dedos` y el codo del lado de `polo`. La palma ve a la pelota hasta donde la
    muñeca y el antebrazo dan; la mano sigue tocándola aunque no llegue a verla de frente."""
    hx, hy, hz = quien["hombro"]
    n = M._uni(hacia)
    d = M._mas(dedos, n, -M._punto(dedos, n))
    d = M._uni(d) if M._largo(d) > 0.15 else M._de_lado((0.0, -0.8, 0.6), n)
    largo, grueso = M.PALMA * quien["nudillo"], quien["palma"]
    return M.tocar(_de_ese_lado((-hx, hy, hz), lado), quien["brazo"], quien["antebrazo"], tuple(polo), tuple(centro), d, n,
                   (largo, grueso + radio, 0.0), lado, SUELTA)


EN_LA_ORILLA = 0.95          # de la muñeca al filo de lo plano, en partes de lo que hay a los nudillos: los dedos pasan por delante


def en_la_orilla(quien: dict, lado: str, punto) -> dict:
    """La mano `lado` de `quien` que lleva algo plano (una medalla, una playera, la primera plana) por su orilla, en `punto`:
    la palma hacia adentro, los dedos por delante y el pulgar por detrás, con el codo abajo."""
    sx = 1.0 if lado == "l" else -1.0
    hx, hy, hz = quien["hombro"]
    return M.tocar((sx * hx, hy, hz), quien["brazo"], quien["antebrazo"], (sx * 0.5, 0.6, -0.8), tuple(punto), (0.0, -0.95, 0.3),
                   (-sx, 0.0, 0.0), (EN_LA_ORILLA * quien["nudillo"], quien["palma"], 0.0), lado, SUELTA)


def donde_toca(m: dict, quien: dict) -> tuple:
    """El centro de la palma (en la piel) de una mano de `palma_a_la_pelota` o `palma_arriba`."""
    return M.llevado(m["muneca"], m["dedos"], m["palma"], M.PALMA * quien["nudillo"], quien["palma"], 0.0)


JUNTO = 0.14                 # de la muñeca del muñeco a la pelota, en tamaños suyos: más lejos no la toca
TOCA = 0.05                  # y así de cerca la toca aunque sea un solo cuadro (el remate)
SE_VA = 0.013                # lo que la pelota se le mueve a la mano de un cuadro al siguiente: con más, ya va suelta
ENTRE = 0.9                  # segundos entre un toque y otro en que la mano no se voltea: ya va a tocarla otra vez
LLEGA = 0.3                  # y los que tarda en llegar al primero y en irse del último


def contactos(serie: dict) -> list:
    """Los cuadros en que una mano toca la pelota: `serie` = {cuadro: (lo que hay de la mano a la pelota, de la mano a su
    centro)}. La lleva si la pelota no se le mueve de un cuadro al siguiente; la toca de paso si llega a quedar pegada."""
    out = []
    for f in sorted(serie):
        hueco, va = serie[f]
        if hueco > JUNTO:
            continue
        vecinos = [serie[g] for g in (f - 1, f + 1) if g in serie]
        lleva = any(math.dist(va, otra) <= SE_VA for _, otra in vecinos)
        if lleva or hueco <= TOCA and all(hueco <= otro for otro, _ in vecinos):
            out.append(f)
    return out


EN_MEDIO, ABIERTAS = 0.19, 0.32      # entre las dos manos: a esto de su punto medio (al subirlo va hasta 0.175 adelante, para librar la
                                      # cara), y con cada mano a no más de esto de la pelota


def entre_las_dos(izq: dict, der: dict) -> list:
    """Los cuadros en que la pelota va en medio de las dos manos aunque no las toque (las series de `contactos` de cada una): la
    lleva con las dos. Al subir el balón en el tiro de básquet los brazos del muñeco se abren y las manos se le quedaban a los
    lados, en el aire (120, 31 dic)."""
    out = []
    for f in sorted(set(izq) & set(der)):
        (a, va), (b, vb) = izq[f], der[f]
        medio = [(x + y) / 2 for x, y in zip(va, vb)]          # del punto medio de las manos a la pelota
        if max(a, b) <= ABIERTAS and math.hypot(*medio) <= EN_MEDIO:
            out.append(f)
    return out


def pesos(hay: list, f0: int, f1: int, fps: int) -> dict:
    """{cuadro: cuánto manda la pelota sobre la mano, de 0 a 1}: entero de un toque al siguiente si van seguidos (`ENTRE`), y
    poco a poco al llegar al primero y al irse del último (`LLEGA`)."""
    out = {}
    tramos = []
    for f in sorted(hay):
        if tramos and f - tramos[-1][1] <= ENTRE * fps:
            tramos[-1][1] = f
        else:
            tramos.append([f, f])
    n = max(1, int(round(LLEGA * fps)))
    for a, b in tramos:
        for f in range(max(f0, a - n), min(f1, b + n) + 1):
            w = 1.0 if a <= f <= b else M._suave(1.0 - (a - f if f < a else f - b) / n)
            if w > 0.0:
                out[f] = max(out.get(f, 0.0), w)
    return out


# ---------------------------------------------------------------- la regla (PALMA_NO_VE_LA_PELOTA)

def de_canto(serie: list) -> tuple:
    """(grados, cuadro) de la vez que la palma queda más lejos de ver la pelota que toca, o (0, None) si siempre la ve.
    `serie` = [(cuadro, grados entre la palma y el centro de la pelota)]."""
    f, peor = max(serie, key=lambda m: m[1], default=(None, 0.0))
    return (peor, f) if peor > TOPE_PALMA else (0.0, None)


# ---------------------------------------------------------------- un mango que se empuja con las dos manos (la pala del hielo)

DONDE = {"l": (0.96, 0.95), "r": (0.89, 0.85)}      # dónde agarra cada mano, en partes de lo que hay de la hoja a la punta
AL_CODO = ((0.9, 0.35, -0.5), (0.65, 0.6, -0.6), (0.9, 0.0, -0.4))


def manos_en_el_mango(quien: dict, pasos: list, asi: dict, lado: str, radio: float) -> list:
    """El brazo `lado` de `quien` en cada uno de los `pasos` (ejes de su torso, su lugar, la hoja y la punta del mango; todo en
    tamaños suyos), cerrado en el mango como dice `asi` (`en_el_mango`)."""
    out, sx = [], 1.0 if lado == "l" else -1.0
    hx, hy, hz = quien["hombro"]
    for rota, torso, hoja, punta in pasos:
        hombro = tuple(sum(fila[k] * v for k, v in enumerate((sx * hx, hy, hz))) + t for fila, t in zip(rota, torso))
        va = tuple(b - a for a, b in zip(hoja, punta))
        centro = tuple(a + asi["donde"] * v for a, v in zip(hoja, va))
        out.append(M.empuna(hombro, centro, tuple(asi["hacia"] * v for v in va), lado, quien, _de_ese_lado(asi["codo"], lado), radio, asi["voltea"]))
    return out


def en_el_mango(quien: dict, pasos: list, radio: float) -> dict:
    """{lado: cómo se cierra esa mano en el mango} para que en todos los `pasos` llegue y la muñeca y el antebrazo queden lo más
    cómodos: qué tan arriba agarra, si el pulgar va hacia la punta o hacia la hoja, cuánto gira el puño y hacia dónde sale el codo."""
    def pena(m: dict) -> float:
        return (1000.0 * m["falta"] + 10.0 * (M.sobra(m["flexion"], m["desvio"]) + M.sobra_giro(m["giro"] or 0.0))
                + math.hypot(m["flexion"], m["desvio"]) / 10.0 + abs(m["giro"] or 0.0) / 30.0)
    mejor = {}
    for lado in "lr":
        formas = [{"donde": d, "hacia": h, "voltea": 15.0 * v, "codo": (-c[0], c[1], c[2])}
                  for d in DONDE[lado] for h in (1.0, -1.0) for v in range(-6, 7) for c in AL_CODO]
        mejor[lado] = min(formas, key=lambda a: max(pena(m) for m in manos_en_el_mango(quien, pasos, a, lado, radio)))
    return mejor
