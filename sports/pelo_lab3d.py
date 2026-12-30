"""El pelo de las fichas no es una pieza lisa (laboratorio 3D; lista de SM del 28 dic, 15: «El cabello tiene una apariencia
de pieza sólida»).

El peinado de una ficha es una cáscara esculpida en mechones alrededor del cráneo (`fichas_lab3d.peinado`). Salía de un solo
color liso y con el brillo parejo: de cerca, los 12 peinados se veían como una pieza moldeada (30 dic). Aquí va lo que no
necesita Blender: por dónde corre la hebra en cada punto de cada peinado (la misma cuenta con que se esculpen sus mechones),
dónde lee el material esa hebra, los números con que se pinta cada familia de peinados y la regla que dice qué le falta a un
pelo para no verse de una pieza (`PELO_DE_UNA_PIEZA`, al vestir).

Se probaron y no entraron: las hebras en los rizados y en el pelo al ras (no tienen rumbo y salían como manchas), una orilla
deshilachada en la frente (se probó cuando debajo de la cáscara no había cabeza y se veían huecos) y un brillo suave de pelusa
en el rizado negro (casi no cambia).

Debajo del peinado hay cabeza (30 dic). El actor esconde con su máscara el cuero cabelludo, porque su propio pelo lo tapa, y
el peinado de la ficha no lo tapaba entero: visto de atrás, en la nuca quedaba una franja negra (el hueco de la cabeza), detrás
de la oreja una orilla dentada (la orilla de esa máscara) y al calvo se le veía la coronilla hundida y de color de pelo. Aquí
van la altura desde la que esa piel escondida es cuero cabelludo, hasta dónde baja la cáscara de los peinados cortos para pasar
su línea de pelo en la nuca y la regla que lo mide al vestir (`CABEZA_ABIERTA`).
"""
from __future__ import annotations

import math

RIZOS = ("rizado", "rizado_largo", "afro")
AL_RAS = ("rapado", "rasurado")

# Cómo se pinta cada familia de peinados. `gruesa` y `fina`: cuántas hebras caben en un decímetro de cabeza (dos tamaños
# revueltos); `oscuro` y `claro`: el color de la hebra oscura y el de la clara, sobre el de la ficha (entre las dos lo
# conservan); `sombra`: cuánto queda del color en el fondo del surco entre dos mechones o entre dos rizos; `aspera`: la
# aspereza de la hebra clara y la de la oscura (así el brillo va por hebra y no parejo); `relieve`: cuánto levanta la hebra;
# `brillo`: cuánto brilla el pelo
PINTA = {
    "lacio": {"gruesa": 7.0, "fina": 25.0, "oscuro": 0.6, "claro": 1.4, "sombra": 0.45, "aspera": (0.5, 0.85), "relieve": 0.25, "brillo": 0.5},
    "rizo": {"gruesa": 30.0, "fina": 90.0, "oscuro": 0.7, "claro": 1.3, "sombra": 0.3, "aspera": (0.75, 0.92), "relieve": 0.3, "brillo": 0.3},
    "ras": {"gruesa": 60.0, "fina": 160.0, "oscuro": 0.8, "claro": 1.2, "sombra": 1.0, "aspera": (0.8, 0.9), "relieve": 0.0, "brillo": 0.25},
}
CONTRASTE = 1.3          # la hebra clara, cuántas veces la oscura, para que una se distinga de la de junto
PAREJO = 0.1             # con menos diferencia de aspereza entre hebras, el brillo es parejo
MATE = 0.7               # de aquí para arriba el pelo ya no brilla aunque vaya parejo

# La cáscara del peinado baja desde la coronilla en anillos, uno cada PASO grados. Bajaba 125 grados (90 anillos) en todos los
# peinados cortos; sobre el molde de la cabeza de Snow, la línea del pelo de la nuca (1.545 m) se pasa a los 158.5 grados y a
# los lados el molde se acaba a los 159: la cáscara se cortaba 4.5 cm antes de su línea, con todo su grueso
PASO = 124.0 / 90        # grados entre dos anillos: el de siempre, para que lo esculpido no se mueva
NUCA = 1.0 + PASO * 115  # hasta dónde baja la cáscara de un peinado corto (159.4 grados): pasa su línea también en la nuca
CUERO = 1.50             # la piel que el actor esconde arriba de esta altura (metros, en reposo) es cuero cabelludo: la que
#                          va bajo la ropa acaba en 1.43 y el cuero empieza en 1.57
ORILLA = 0.001           # lo más que la orilla de un peinado corto puede quedar por fuera de la cabeza (metros)
RAS = (0.0025, -0.012)   # el rasurado: lo que su sombra de pelo se levanta de la cabeza y lo que se mete al pasar su línea
PASA = 0.004             # en cuánto (metros arriba y abajo de la línea del pelo) pasa de lo uno a lo otro


def familia(estilo: str) -> str:
    """Cómo se pinta ese peinado: «rizo», «ras» o «lacio» (todos los que se peinan con rumbo, y cualquiera nuevo)."""
    return "rizo" if estilo in RIZOS else "ras" if estilo in AL_RAS else "lacio"


def rumbo(estilo: str, g: float, q: tuple):
    """Por dónde corre la hebra en un punto de la cabeza: `(s, k)`. `s` (radianes) vale lo mismo a lo largo de una hebra y
    cambia de una hebra a la de junto; los mechones esculpidos son los lomos de `surco(s, k)`. `g`: el ángulo del punto
    desde el frente (grados, de -180 a 180); `q`: el punto visto desde el centro del cráneo (metros). None si el peinado
    no tiene rumbo (rizos y pelo al ras)."""
    x, y, z = q
    if estilo in RIZOS or estilo in AL_RAS:
        return None
    if estilo == "calvo":                          # lo que queda a los lados y atrás, hacia abajo
        return math.radians(g), 26
    if estilo == "peinado_atras":                  # de la frente a la nuca
        return math.atan2(x, z + 0.03), 11
    if estilo == "raya":                           # de la raya hacia los lados
        return math.atan2(y, z + 0.04) + 0.25 * x / 0.1, 10
    if estilo == "cresta":                         # hacia arriba, mechón tras mechón
        return 10 * y, 9.5
    if estilo in ("melena", "largo"):              # de la coronilla hacia abajo
        return math.radians(g), 15
    return math.radians(g) + 5 * y, 9              # corto y entradas: desde la coronilla, con un giro


def surco(s: float, k: float) -> float:
    """El mechón esculpido: 1 en su lomo y 0 en la hendidura que lo separa del de junto."""
    return abs(math.sin(k * s)) ** 0.7


def donde(estilo: str, g: float, q: tuple) -> tuple:
    """Dónde lee el material la hebra de ese punto (en decímetros de cabeza). Con rumbo, un punto de un círculo: lo mismo a
    lo largo de la hebra y sin costura donde el ángulo da la vuelta. Sin rumbo, el punto mismo: el grano va en su lugar."""
    r = rumbo(estilo, g, q)
    if r is None:
        return tuple(10.0 * v for v in q)
    return (math.cos(r[0]), math.sin(r[0]), 0.0)


def milimetros(fam: str, cual: str) -> float:
    """El ancho de una hebra («fina» o «gruesa») de esa familia sobre la cabeza."""
    return 100.0 / PINTA[fam][cual]


def falta(hebras: bool, contraste: float, aspera: tuple) -> list:
    """Lo que le falta a un pelo para no verse de una pieza. `hebras`: su malla y su material llevan hebras; `contraste`:
    la hebra clara, cuántas veces la oscura; `aspera`: la aspereza de la hebra clara y la de la oscura."""
    out = []
    if not hebras:
        out.append("no lleva hebras: es de un solo color liso")
    if contraste < CONTRASTE:
        out.append(f"sus hebras no se distinguen (la clara es {contraste:.2f} veces la oscura y hacen falta {CONTRASTE})")
    if max(aspera) - min(aspera) < PAREJO and min(aspera) < MATE:
        out.append(f"brilla parejo, como plástico (aspereza {min(aspera):.2f} en todo el pelo)")
    return out


def al_ras(alto: float) -> float:
    """Lo que la cáscara de un rasurado se separa de la cabeza a `alto` metros arriba de su línea de pelo (negativo: abajo).
    Pasaba de un salto de 2.5 mm por fuera a 12 por dentro, y la orilla salía en escalones, uno por cada cuadro de la malla;
    ahora baja de corrido."""
    t = min(1.0, max(0.0, (alto + PASA) / (2 * PASA)))
    return RAS[1] + (RAS[0] - RAS[1]) * t * t * (3 - 2 * t) + hondo(alto)


def hondo(alto: float) -> float:
    """Lo que la cáscara se mete de más donde ya va muy abajo de su línea de pelo (quijada y cuello, donde nunca se ve): a 12 mm
    apenas, en el pliegue del cuello de una quijada ancha volvía a salir y se veía como una raya negra."""
    t = min(1.0, max(0.0, (-alto - 0.03) / 0.04))
    return -0.03 * t * t * (3 - 2 * t)


def anillos(largo: float) -> int:
    """Cuántos anillos lleva una cáscara que baja `largo` grados desde la coronilla, con el paso de siempre."""
    return round((largo - 1.0) / PASO)


def abierta(orilla, escondidos: int) -> list:
    """Lo que le falta a una cabeza con peinado de ficha para verse cerrada. `orilla`: cuánto queda por fuera de la cabeza
    la orilla de la cáscara (metros, lo más de toda la vuelta; negativo si se mete), None si el pelo cuelga suelto (largo);
    `escondidos`: cuántos vértices del cuero cabelludo siguen sin dibujarse."""
    out = []
    if orilla is not None and orilla > ORILLA:
        out.append(f"la orilla del peinado queda al aire, a {orilla * 1000:.1f} mm de la cabeza: se corta antes de su línea de pelo")
    if escondidos:
        out.append(f"debajo no hay cabeza: {escondidos} vértices del cuero cabelludo siguen escondidos y por ahí se ve el hueco")
    return out
