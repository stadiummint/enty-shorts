"""El cuerpo de quien actúa, esculpido: pantorrilla, rodilla, clavículas, dedo índice y la complexión de cada persona.

Solo lo usa el laboratorio (ENTY_3D_LAB=1). Sale de la lista de SM del 28 dic: la pantorrilla con una sola curva pareja (10), la
rodilla sin huesos (11), el cuello que se funde con los hombros (12), todos los hombres con el mismo cuerpo (13) y el índice
muy delgado (49). `mueve` dice a dónde va cada punto de la malla en reposo; es la misma cuenta para la piel y para la ropa, que
así se mueven juntas, y no toca las articulaciones: el esqueleto y las medidas con que se calculan los agarres no cambian
(`talla_lab3d.CUERPO`). Sin Blender: quien la aplica es `reparto_lab3d.esculpir`.

En metros del actor en reposo: de pie, los brazos en cruz, la cara hacia -y; todo se describe del lado izquierdo (+x) y el
derecho es su espejo.
"""
from __future__ import annotations

import math

# las articulaciones de cada actor en reposo (de su esqueleto) y, del índice, sus nudillos hasta la punta
HUESOS = {
    "snow": {"cadera": (0.082, -0.006, 0.843), "rodilla": (0.082, -0.007, 0.490), "tobillo": (0.083, 0.019, 0.081),
             "codo": (0.443, 0.025, 1.342), "muneca": (0.670, 0.009, 1.330), "hombro": 0.200, "axila": 1.25, "clavicula": 1.405,
             "indice": ((0.769, -0.035, 1.332), (0.814, -0.043, 1.328), (0.845, -0.048, 1.322), (0.877, -0.054, 1.314))},
    "rain": {"cadera": (0.082, -0.022, 0.856), "rodilla": (0.076, -0.025, 0.468), "tobillo": (0.066, -0.004, 0.077),
             "codo": (0.318, 0.014, 1.241), "muneca": (0.529, -0.013, 1.231), "hombro": 0.113, "axila": 1.16, "clavicula": 1.255,
             "indice": ((0.601, -0.046, 1.223), (0.637, -0.053, 1.215), (0.658, -0.056, 1.207), (0.681, -0.060, 1.197))},
}
INDICE = {"snow": 1.12, "rain": 1.20}     # cuánto se engruesa el índice
RADIO_INDICE = 0.0125                     # lo que está a menos de esto de sus huesos es del índice
COMPLEXION = (0.90, 1.14)                 # del más delgado al más corpulento


def _s(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _bulto(x: float, donde: float, ancho: float) -> float:
    return math.exp(-((x - donde) / ancho) ** 2)


def complexion(ancho: float) -> float:
    """La complexión de una ficha (`ancho` del 2D, de 0.88 a 1.25) en lo que el cuerpo 3D da sin deformarse."""
    return max(COMPLEXION[0], min(COMPLEXION[1], ancho))


def _pierna(x, y, z, h, a, marca):
    """Un punto de la pierna izquierda: lo que se mueve en x y en y."""
    (cx, cy, cz), (rx, ry, rz), (tx, ty, tz) = h["cadera"], h["rodilla"], h["tobillo"]
    if z > rz:
        k = min(1.0, (z - rz) / (cz - rz))
        ex, ey = rx + (cx - rx) * k, ry + (cy - ry) * k
    else:
        k = min(1.0, (rz - z) / (rz - tz))
        ex, ey = rx + (tx - rx) * k, ry + (ty - ry) * k
    vx, vy = x - ex, y - ey
    r = math.hypot(vx, vy)
    if r < 1e-6:
        return 0.0, 0.0
    ux, uy = vx / r, vy / r
    atras, frente, adentro, afuera = max(0.0, uy), max(0.0, -uy), max(0.0, -ux), max(0.0, ux)
    # la complexión: toda la pierna, sin llegar al pie ni a la ingle
    grueso = (a - 1) * 0.85 * r * _s((z - tz - 0.02) / 0.08) * (1 - _s((z - cz + 0.10) / 0.10))
    d = grueso
    dentro_de = _s((0.11 - r) / 0.03)
    if z < rz and marca:
        u = (rz - z) / (rz - tz)
        # los gemelos: el de adentro más abajo y más lleno, el de afuera más arriba; luego se adelgaza hacia el tendón
        d += dentro_de * (0.0075 * atras * _bulto(u, 0.30, 0.17) + 0.0065 * adentro * _bulto(u, 0.36, 0.14)
                          + 0.0045 * afuera * _bulto(u, 0.24, 0.13) - 0.0055 * (0.4 + 0.6 * atras) * _bulto(u, 0.74, 0.16)
                          - 0.0025 * frente * _bulto(u, 0.45, 0.25))
    if marca:
        dz = z - rz
        # la rótula, los huecos a sus lados, el hueso de abajo y el músculo de adentro del muslo
        d += dentro_de * frente ** 2 * (0.0105 * math.exp(-((dz - 0.010) / 0.024) ** 2 - (vx / 0.022) ** 2)
                                        + 0.0060 * math.exp(-((dz + 0.052) / 0.017) ** 2 - (vx / 0.014) ** 2))
        lado = abs(vx) - 0.034
        d -= dentro_de * _s(frente * 1.6) * 0.0060 * math.exp(-((dz + 0.004) / 0.024) ** 2 - (lado / 0.011) ** 2)
        d += dentro_de * _s(frente * 1.4) * adentro * 0.0055 * math.exp(-((dz - 0.062) / 0.030) ** 2)
        d -= dentro_de * atras ** 2 * 0.0035 * math.exp(-(dz / 0.022) ** 2)          # la corva
    d *= _s(r / 0.022)                                       # en el eje mismo no hay hacia dónde
    return ux * d, uy * d


def _brazo(x, y, z, h, a):
    """Un punto del brazo izquierdo en cruz: lo que se mueve en y y en z."""
    (cx, cy, cz), (mx, my, mz) = h["codo"], h["muneca"]
    k = (x - cx) / (mx - cx)
    ey, ez = cy + (my - cy) * k, cz + (mz - cz) * k
    d = (a - 1) * 0.85 * _s((x - h["hombro"]) / 0.07) * (1 - _s((x - mx + 0.05) / 0.05))
    return (y - ey) * d, (z - ez) * d


def _dedo(p, h, k):
    """El índice, más grueso alrededor de sus huesos."""
    mejor = None
    for a, b in zip(h["indice"], h["indice"][1:]):
        ab = tuple(q - w for q, w in zip(b, a))
        t = max(0.0, min(1.0, sum((q - w) * e for q, w, e in zip(p, a, ab)) / sum(e * e for e in ab)))
        c = tuple(w + e * t for w, e in zip(a, ab))
        d = math.dist(p, c)
        if mejor is None or d < mejor[0]:
            mejor = (d, c)
    d, c = mejor
    pesa = (k - 1) * _s((RADIO_INDICE - d) / 0.003) * _s((p[0] - h["indice"][0][0] + 0.004) / 0.012)
    return tuple((q - w) * pesa for q, w in zip(p, c))


def mueve(p: tuple, quien: str, ancho: float = 1.0, marca: bool = True) -> tuple:
    """A dónde va el punto `p` de la malla de `quien` en reposo, para alguien de complexión `ancho`. `marca`: la pantorrilla, la
    rodilla, las clavículas y el índice; sin ella, solo la complexión."""
    h, a = HUESOS[quien], complexion(ancho)
    lado = 1.0 if p[0] >= 0 else -1.0
    x, y, z = p[0] * lado, p[1], p[2]
    dx = dy = dz = 0.0
    alto_cadera = h["cadera"][2]
    if z < alto_cadera and x < 0.25:
        dx, dy = _pierna(x, y, z, h, a, marca)
        dx *= _s(x / 0.02)                                   # entre las piernas, cada una de su lado
    if x > h["hombro"] and z > h["axila"] - 0.01:
        by, bz = (v * _s((z - h["axila"] + 0.01) / 0.03) for v in _brazo(x, y, z, h, a))
        dy, dz = dy + by, dz + bz
        if marca and x > h["indice"][0][0] - 0.01:
            ix, iy, iz = _dedo((x, y, z), h, INDICE[quien])
            dx, dy, dz = dx + ix, dy + iy, dz + iz
    # el tronco: de la ingle a la axila, y de ahí al cuello solo hacia el frente y atrás
    sube = _s((z - alto_cadera + 0.10) / 0.10)
    if sube > 0:
        arriba = 1 - _s((z - h["axila"]) / 0.06)
        cuello = (1 - _s((z - h["clavicula"] + 0.05) / 0.05)) * max(arriba, 1 - _s((x - h["hombro"] + 0.02) / 0.04))
        dx += x * (a - 1) * 0.9 * sube * arriba * (1 - _s((x - 0.18) / 0.08))
        dy += y * (a - 1) * 0.9 * sube * cuello
    if marca and abs(z - h["clavicula"]) < 0.06 and x < h["hombro"]:
        # la clavícula y el hueco de arriba: así el cuello termina y el hombro empieza
        ancho_h = h["hombro"]
        largo = _s((x - 0.012) / 0.015) * (1 - _s((x - 0.75 * ancho_h) / (0.25 * ancho_h)))
        eje = h["clavicula"] + 0.012 * x / ancho_h
        adelante = _s((-y - 0.0) / 0.03)
        dy -= largo * adelante * (0.0085 * math.exp(-((z - eje) / 0.011) ** 2) - 0.0075 * math.exp(-((z - eje - 0.024) / 0.013) ** 2))
    return (p[0] + dx * lado, p[1] + dy, p[2] + dz)
