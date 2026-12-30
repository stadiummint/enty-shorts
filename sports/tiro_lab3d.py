"""El disparo de hockey del laboratorio 3D, con las dos manos en el palo, sin Blender.

Solo lo usa el laboratorio (ENTY_3D_LAB=1). Nació el 30 dic, al ver de cerca a quien dispara: el palo colgaba de la muñeca del
muñeco, a donde el brazo de quien lo actúa no llega (quedaba en el aire, de 4 a 13 cm de su mano), y la otra mano no lo tocaba.
Aquí se dice, para cada instante, dónde van el puño de arriba, la hoja, el torso y la cadera (`pose`) y cómo quedan los dos
brazos con las medidas de cada quien (`brazos`). El palo mide siempre lo mismo y la hoja va a la altura que se le pide: lo que
queda por decidir, qué tan lejos del cuerpo cae, sale de su largo. Las posturas se buscaron probando miles por clave, con los
tres cuerpos a la vez: las que aguantan las muñecas, los antebrazos y el alcance de los brazos (los de la actriz son cortos: por
eso el torso va tan inclinado).

Todo va en tamaños del personaje y los tiempos, en segundos respecto al golpe. Visto desde la raíz: +x a su izquierda (hacia la
portería), -y al frente (hacia el disco) y z hacia arriba, como en `bateo_lab3d`.
"""
from __future__ import annotations

import math

from sports import bateo_lab3d, manos_lab3d as M

# (cuándo, el puño de arriba, la hoja a los lados, lo que la hoja sube del hielo, giro e inclinación del torso, la altura de la
# cadera y lo que se corre hacia la portería). El puño, visto desde el torso, del centro de los hombros y en alcances del brazo
CLAVES = [
    (-0.95, (0.0, -0.617, -0.531), -0.17, 0.0, 16.4, 48.8, 0.784, -0.012),
    (-0.50, (0.0, -0.617, -0.531), -0.17, 0.0, 16.4, 48.8, 0.784, -0.012),        # espera, con la hoja detrás del disco
    (-0.20, (-0.018, -0.654, -0.45), -0.694, 0.376, -1.5, 44.1, 0.798, -0.082),   # la lleva atrás
    (0.0, (0.003, -0.628, -0.525), 0.0, 0.0, 20.5, 48.8, 0.783, 0.05),            # le pega
    (0.10, (-0.006, -0.697, -0.441), 0.369, 0.179, 32.7, 46.7, 0.782, 0.093),
    (0.24, (-0.026, -0.734, -0.385), 0.721, 0.473, 46.8, 41.4, 0.791, 0.128),     # termina apuntando a la portería
    (0.40, (-0.026, -0.734, -0.385), 0.721, 0.473, 46.8, 41.4, 0.791, 0.128),
    (1.10, (0.0, -0.617, -0.54), 0.094, 0.0, 24.7, 47.5, 0.784, 0.025),           # regresa la hoja al hielo
    (2.20, (-0.067, -0.617, -0.569), -0.058, 0.0, 21.9, 45.8, 0.799, 0.002),
]
CODOS = {"l": (0.855, 0.11, -0.34), "r": (-0.615, 0.595, -0.74)}      # hacia dónde sale cada codo, visto desde el torso
VOLTEA = {"l": 35.6, "r": -48.1}    # grados que cada puño gira alrededor del palo: así la muñeca se dobla un poco hacia atrás y
#                                     el antebrazo no tiene que torcerse hasta su tope
SEPARA = 0.40                       # entre las dos palmas, en alcances del brazo de quien lo lleva
LARGO = 0.80                        # del puño de arriba al talón de la hoja, en partes de lo que hay del piso a su barbilla
DE_PIE = 0.98                       # la altura de la cadera de pie
R_PALO = 0.017                      # el radio del palo donde van las manos
ASOMA = 0.05                        # lo que el palo sale arriba del puño
HOJA = (0.27, 0.022, 0.07)          # la hoja: larga, gruesa y alta
MEDIA_HOJA = HOJA[2] / 2            # su centro, cuando va en el hielo
ABRE_PIES = 0.24                    # cada pie, a este lado del centro
DISCO, PORTERIA = (0.0, -0.85, -0.75), (0.86, -0.30, -0.22)      # hacia dónde ve: el disco, la portería
A_CAMARA = (-0.62, -0.76, 0.05)     # y, ya que lo vio entrar, la cámara, que lo ve por su derecha
VE = ((0.05, 0.35), (1.3, 0.6))     # cuándo voltea a cada una y lo que tarda


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pose(t: float, a_camara: bool = True) -> dict:
    """Todo lo que el disparo pide a los `t` segundos del golpe (ver `CLAVES`): `manos`, `hoja`, `sube`, `giro`, `inclina`,
    `alto` y `raiz`; y `ve`, hacia dónde mira, visto desde la raíz. Ya que regresó la hoja al hielo, respira."""
    manos, hoja, sube, giro, inclina, alto, raiz = M.curva(CLAVES, t)
    vivo = _suave((t - 0.9) / 0.6)
    mece = vivo * math.sin(2 * math.pi * 0.27 * (t - 0.9))        # y pasa el peso de un patín al otro: solo respirando se quedaba quieto
    giro, raiz = giro - 5.0 * mece, raiz - 0.022 * mece
    ve = M._mas(DISCO, M._mas(PORTERIA, DISCO, -1.0), _suave((t - VE[0][0]) / VE[0][1]))
    if a_camara:
        ve = M._mas(ve, M._mas(A_CAMARA, ve, -1.0), _suave((t - VE[1][0]) / VE[1][1]))
    return {"manos": manos, "hoja": hoja, "sube": max(0.0, sube), "giro": giro, "raiz": raiz, "alto": alto, "ve": M._uni(ve),
            "inclina": inclina + 0.9 * vivo * math.sin(2 * math.pi * 0.32 * t)}


def largo(quien: dict) -> float:
    """Del puño de arriba al talón de la hoja, para `quien`: un palo de hockey le llega a su dueño a la barbilla."""
    return LARGO * (DE_PIE + quien["barbilla"][2])


def brazos(quien: dict, p: dict) -> dict:
    """El palo y los dos brazos de `quien` (`talla_lab3d.CUERPO`) en esa `pose`, vistos desde la raíz: `puno` (el centro de
    la palma de arriba), `talon` (donde el palo llega a la hoja), `palo` (hacia dónde va, del puño a la hoja) y, de cada
    lado, `hombro`, `codo`, `muneca`, `dedos`, `palma`, `centro`, `polo`, lo que le pide a la muñeca y al antebrazo
    (`flexion`, `desvio`, `giro`) y lo que le `falta` al brazo para llegar."""
    rota = bateo_lab3d.torso(p["giro"], p["inclina"])
    hx, hy, hz = quien["hombro"]
    alcance = quien["brazo"] + quien["antebrazo"]
    puno = M._por(rota, (alcance * p["manos"][0], hy + alcance * p["manos"][1], hz + alcance * p["manos"][2]))
    mide = largo(quien)
    de_lado, baja = p["hoja"] - p["raiz"] - puno[0], MEDIA_HOJA + p["sube"] - p["alto"] - puno[2]
    palo = M._uni((de_lado, -math.sqrt(max(0.04, mide * mide - de_lado * de_lado - baja * baja)), baja))
    sale = {"palo": palo, "puno": puno, "talon": M._mas(puno, palo, mide)}
    for lado, sx, abajo in (("l", 1.0, 0.0), ("r", -1.0, SEPARA * alcance)):
        hombro = M._por(rota, (sx * hx, hy, hz))
        polo, centro = M._por(rota, M._uni(CODOS[lado])), M._mas(puno, palo, abajo)
        ante = M._mas(centro, hombro, -1.0)
        for _ in range(12):                                  # la mano sigue a su antebrazo y, al girar, mueve su muñeca
            cerrada = M.puno_en_mango(ante, palo, lado)
            dedos, palma = (M._girar(cerrada[k], palo, VOLTEA[lado]) for k in ("dedos", "palma"))
            muneca = M.muneca_de(centro, dedos, palma, M.PALMA * quien["nudillo"], quien["palma"], R_PALO)
            codo, llega, falta = M.codo_de(hombro, muneca, quien["brazo"], quien["antebrazo"], polo)
            ante = M._mas(llega, codo, -1.0)
        flexion, desvio = M.doblez(ante, dedos, palma, lado)
        sale[lado] = {"hombro": hombro, "codo": codo, "muneca": muneca, "dedos": dedos, "palma": palma, "centro": centro,
                      "polo": polo, "flexion": flexion, "desvio": desvio, "falta": falta,
                      "giro": M.giro(M._mas(codo, hombro, -1.0), ante, dedos, palma, lado)}
    return sale


def acuesta(quien: dict) -> float:
    """Los grados que el palo va acostado (0 es a plomo) al pegar: con ese ángulo se arma la hoja para que pegue plana."""
    return math.degrees(math.acos(-brazos(quien, pose(0.0))["palo"][2]))


def ejes(palo: tuple) -> tuple:
    """Los ejes del palo que va hacia `palo`: x hacia la punta de la hoja, y hacia donde sale el disco y z del talón al puño."""
    z = (-palo[0], -palo[1], -palo[2])
    x = M._de_lado((palo[0], palo[1], 0.0), z)
    return x, M._cruz(z, x), z


def mirada(rota: tuple, ve: tuple, tope: tuple = (45.0, 68.0)) -> tuple:
    """(cabeza, cabeza_gira) en grados, de un torso girado `rota`, para ver hacia `ve`; el cuello no pasa de `tope`."""
    v = M._uni(M._por(tuple(zip(*rota)), ve))
    baja, gira = -math.degrees(math.asin(v[2])), math.degrees(math.atan2(v[0], -v[1]))
    return max(-tope[0], min(tope[0], baja)), max(-tope[1], min(tope[1], gira))
