"""El golpe de golf del laboratorio 3D, con las dos manos en el palo, sin Blender.

Solo lo usa el laboratorio (ENTY_3D_LAB=1). Nació el 30 dic, con el primer guion que lo pide (160, escena 3): con el swing de
producción (`personaje3d.swing_golf`) quien lo actúa llevaba las manos abiertas junto al palo (a 41 mm de él), el palo se perdía
detrás de la espalda en cuanto pegaba y, al terminar de puntas, su zapato se hundía 29 mm. Aquí es un golpe de aproximación, de
medio recorrido: las manos no pasan del pecho, los pies no dejan el pasto y el palo se ve de principio a fin.

Las posturas se buscaron probando miles, con los tres cuerpos a la vez y sobre todo el recorrido (cada 0.05 segundos): las que
aguantan las muñecas, los antebrazos y el alcance de los brazos. Todo va en tamaños del personaje y los tiempos, en segundos
respecto al golpe. Visto desde la raíz: +x a su izquierda (hacia la bandera), -y al frente (hacia la pelota) y z hacia arriba,
como en `bateo_lab3d` y `tiro_lab3d`.
"""
from __future__ import annotations

import math

from sports import bateo_lab3d, manos_lab3d as M

# (cuándo, el punto del mango entre las dos palmas, la cabeza del palo a los lados, lo que sube del pasto, giro e inclinación
# del torso, la altura de la cadera, lo que se corre hacia la bandera y hacia dónde sale cada codo). Las manos y los codos,
# vistos desde el torso: las manos, del centro de los hombros y en alcances del brazo
CLAVES = [
    (-0.95, (-0.022, -0.878, -0.538), -0.050, 0.000, 11.180, 48.000, 0.846, 0.000, (0.826, -0.270, -0.495), (-0.695, 0.258, -0.671)),
    # espera con la cabeza del palo detrás de la pelota
    (-0.80, (-0.022, -0.878, -0.538), -0.050, 0.000, 11.180, 48.000, 0.846, 0.000, (0.826, -0.270, -0.495), (-0.695, 0.258, -0.671)),
    (-0.55, (-0.148, -0.980, -0.267), -0.637, 0.507, -7.760, 48.000, 0.852, -0.020, (0.864, -0.299, -0.406), (-0.681, -0.000, -0.732)),
    # hasta aquí lo lleva: a media altura
    (-0.28, (-0.177, -0.925, -0.217), -1.022, 1.053, -28.894, 41.288, 0.872, -0.030, (0.876, -0.205, -0.436), (-0.650, 0.022, -0.760)),
    (-0.10, (-0.084, -1.012, -0.218), -0.533, 0.517, -6.483, 47.744, 0.852, 0.010, (0.753, -0.453, -0.477), (-0.725, 0.099, -0.682)),
    # le pega
    (0.00, (-0.153, -0.900, -0.482), 0.000, 0.000, 13.747, 48.000, 0.841, 0.030, (0.749, -0.279, -0.602), (-0.647, 0.040, -0.761)),
    (0.10, (0.046, -0.957, -0.096), 0.561, 0.657, 23.589, 47.965, 0.854, 0.040, (0.757, -0.008, -0.653), (-0.736, 0.496, -0.460)),
    # termina con el palo hacia la bandera
    (0.34, (-0.018, -0.967, -0.157), 0.907, 1.159, 47.539, 36.716, 0.901, 0.060, (0.698, -0.409, -0.587), (-0.690, -0.118, -0.714)),
    (0.80, (-0.018, -0.967, -0.157), 0.907, 1.159, 47.539, 36.716, 0.901, 0.060, (0.698, -0.409, -0.587), (-0.690, -0.118, -0.714)),
    # y lo recoge, ya derecho
    (1.70, (0.057, -0.776, -0.341), 0.412, 1.614, 13.614, 20.056, 0.929, 0.000, (0.800, -0.078, -0.594), (-0.874, -0.043, -0.485)),
]
VOLTEA = {"l": 35.0, "r": -35.0}    # grados que cada puño gira alrededor del mango: así el antebrazo no se tuerce hasta su tope
LARGO = 0.7256                      # de entre las dos palmas a la cabeza del palo, en partes de lo que hay del piso a su barbilla
DE_PIE = 0.98                       # la altura de la cadera de pie
R_PALO = bateo_lab3d.R_MANGO        # el radio del mango donde van las manos
CABEZA = (0.13, 0.05, 0.058)        # la cabeza del palo: larga, gruesa y alta
MEDIA_CABEZA = 0.03                 # lo que su centro queda del pasto
ASOMA = 0.11                        # lo que el mango sigue más arriba de las dos palmas
ABRE_PIES = 0.28                    # cada pie, a este lado del centro
PELOTA, BANDERA = (0.05, -0.75, -0.66), (0.90, -0.42, -0.10)     # hacia dónde ve: la pelota, la bandera
A_CAMARA = (0.10, -0.99, 0.02)      # y, ya que la vio irse, la cámara
VE = ((0.08, 0.40), (1.7, 0.7))     # cuándo voltea a cada una y lo que tarda


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pose(t: float, a_camara: bool = True) -> dict:
    """Todo lo que el golpe pide a los `t` segundos de pegarle (ver `CLAVES`) y `ve`, hacia dónde mira, visto desde la raíz.
    Ya que terminó, sigue vivo: respira y pasa el peso de un pie al otro."""
    manos, cabeza, sube, giro, inclina, alto, raiz, codo_l, codo_r = M.curva(CLAVES, t)
    vivo = _suave((t - 1.2) / 0.8)
    mece = vivo * math.sin(2 * math.pi * 0.32 * (t - 1.2))
    ve = M._mas(PELOTA, M._mas(BANDERA, PELOTA, -1.0), _suave((t - VE[0][0]) / VE[0][1]))
    if a_camara:
        ve = M._mas(ve, M._mas(A_CAMARA, ve, -1.0), _suave((t - VE[1][0]) / VE[1][1]))
    return {"manos": manos, "hoja": cabeza, "sube": max(0.0, sube), "giro": giro + 3.0 * mece, "alto": alto, "raiz": raiz + 0.034 * mece,
            "inclina": inclina + 0.9 * vivo * math.sin(2 * math.pi * 0.32 * t), "codos": {"l": M._uni(codo_l), "r": M._uni(codo_r)},
            "ve": M._uni(ve)}


def largo(quien: dict) -> float:
    """De entre las dos palmas a la cabeza del palo, para `quien`."""
    return LARGO * (DE_PIE + quien["barbilla"][2])


def brazos(quien: dict, p: dict) -> dict:
    """El palo y los dos brazos de `quien` (`talla_lab3d.CUERPO`) en esa `pose`, vistos desde la raíz: `agarre` (el punto entre
    las dos palmas), `talon` (el centro de la cabeza del palo), `palo` (hacia dónde va, del mango a la cabeza) y, de cada lado,
    lo mismo que `tiro_lab3d.brazos`. El palo mide siempre lo mismo y su cabeza va a la altura y al lado que se le piden: lo que
    queda por decidir, qué tan lejos del cuerpo cae, sale de su largo. La izquierda va arriba, un puño junto al otro."""
    rota = bateo_lab3d.torso(p["giro"], p["inclina"])
    hx, hy, hz = quien["hombro"]
    alcance, mide = quien["brazo"] + quien["antebrazo"], largo(quien)
    agarre = M._por(rota, (alcance * p["manos"][0], hy + alcance * p["manos"][1], hz + alcance * p["manos"][2]))
    de_lado, baja = p["hoja"] - p["raiz"] - agarre[0], MEDIA_CABEZA + p["sube"] - p["alto"] - agarre[2]
    palo = M._uni((de_lado, -math.sqrt(max(0.0004, mide * mide - de_lado * de_lado - baja * baja)), baja))
    media = 0.5 * bateo_lab3d.SEPARA * quien["nudillo"]
    sale = {"palo": palo, "agarre": agarre, "talon": M._mas(agarre, palo, mide)}
    for lado, sx in (("l", 1.0), ("r", -1.0)):
        hombro = M._por(rota, (sx * hx, hy, hz))
        polo, centro = M._por(rota, p["codos"][lado]), M._mas(agarre, palo, -sx * media)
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
    """Los grados que el palo va acostado (0 es a plomo) al pegar: con ese ángulo se arma su cabeza para que pegue plana."""
    return math.degrees(math.acos(-brazos(quien, pose(0.0))["palo"][2]))


def ejes(palos: dict, golpe: int) -> dict:
    """{cuadro: (x, y, z)} del palo que en cada cuadro va hacia `palos[cuadro]`: x hacia la punta de su cabeza, y hacia donde
    sale la pelota y z hacia el mango. Al pegar, la cara ve a la bandera; de ahí a los dos lados, cuadro por cuadro, el palo
    gira sobre sí mismo lo menos que se puede (pasa por acostado, donde no hay un «arriba» del cual tomarse)."""
    def con(palo, x):
        z = (-palo[0], -palo[1], -palo[2])
        x = M._de_lado(x, z)
        return x, M._cruz(z, x), z
    inicio = min(max(golpe, min(palos)), max(palos))
    sale = {inicio: con(palos[inicio], (palos[inicio][0], palos[inicio][1], 0.0))}
    for paso in (1, -1):
        f = inicio + paso
        while f in palos:
            sale[f] = con(palos[f], sale[f - paso][0])
            f += paso
    return sale
