"""Bateo del laboratorio 3D: el swing de béisbol, sin Blender.

Solo lo usa el laboratorio (ENTY_3D_LAB=1). Nació el 29 dic, al ver de cerca al bateador con quien lo actúa: las manos iban
abiertas y el bate les pasaba por la muñeca. Cerrarlas sobre el swing de producción (`personaje3d.swing_bate`) no bastaba:
medido con las medidas de cada actor, del golpe en adelante sus muñecas tendrían que desviarse hasta 54 grados más de lo que
dan, y el swing termina con el bate envuelto en la espalda, a 135 grados del antebrazo (una muñeca no pasa de 110). Además
ese swing arranca a toda velocidad, corre las manos de 2.5 en 2.5 cm para sacarlas del pecho, se frena en seco y baja el bate
dando media vuelta en un cuadro.

Aquí se dice, para cada instante, dónde van las manos, el bate, el torso, la cabeza y los pies (`pose`, `piernas`), y cómo
quedan los dos brazos de quien batea con sus medidas (`brazos`): cada puño se cierra sobre el mango con el rumbo que le
queda más cerca a su antebrazo (`manos_lab3d.puno_en_mango`). Tres cosas lo hacen posible para las muñecas (medidas pose por
pose con el muñeco y con cada actor): los codos salen hacia donde el antebrazo no tiene que torcerse para llevar el bate (y
no siempre hacia el mismo lado), el torso se inclina sobre el plato al pegar (con él derecho, la mano de arriba tendría que
voltear la palma casi 90 grados; su tope es 85) y, después del golpe, las manos acompañan al bate hasta el hombro de adelante
en vez de quedarse frente al pecho. Las pruebas lo recorren cuadro por cuadro.

Todo va en tamaños del personaje y los tiempos, en segundos respecto al golpe. Visto desde la raíz del muñeco (su cadera):
+x a su izquierda (hacia el lanzador), -y al frente (hacia el plato) y z hacia arriba. Visto desde su torso es igual, pero
girando e inclinándose con él.
"""
from __future__ import annotations

import math

from sports import manos_lab3d as M

ESPERA = -0.60                # hasta aquí espera en su postura, meneando apenas el bate
CARGA = -0.36                 # acaba de cargar: las manos atrás y el torso cerrado; de aquí en adelante se suelta
FINAL = 0.42                  # la clave de su final: el bate sobre el hombro de adelante
FRENA = 0.19                  # el bate pasa derecho hacia arriba: de aquí a su final el swing se va frenando parejo
LLEGA = FRENA + 1.5 * (FINAL - FRENA)     # cuando llega a su final, ya sin velocidad: tarda vez y media lo que a paso corrido
ASIENTA = (0.60, 1.35)        # de cuándo a cuándo se endereza, junta los pies y asienta el bate (producción: 0.26 s)
MEDIO = 1.10                  # a medio asentarse, el bate va bajando del hombro por el lado de afuera, lejos de la cabeza
SEPARA = 0.95                 # entre los centros de las dos palmas sobre el mango, en partes de lo que mide la mano (de la
#                               muñeca a los nudillos): un puño junto al otro
R_MANGO = 0.024               # el radio del mango donde van las manos (`personaje3d.bate_beisbol`: 0.02 en el pomo)
POMO = 0.07                   # del origen del bate de producción a su pomo, hacia atrás
LARGO = 0.8                   # del pomo a la punta
GRUESO = (0.02, 0.05)         # el radio del bate en el pomo y en la punta (`personaje3d.bate_beisbol`)
CABEZA = ((0.0, 0.17, 0.08), 0.16)    # de la barbilla al centro de la cabeza, vista desde el torso, y el radio de la
#                               bola que la cubre con todo y pelo (la del muñeco mide 0.14 y la de quien lo actúa es
#                               tan ancha como los hombros de Rain: 0.13 a cada lado)
ASOMA = 0.02                  # lo que asoma el mango entre el pomo y la mano de abajo
PISO = 0.03                   # el tobillo sobre el piso con el pie plano
MIRA = 56.0                   # grados que la cabeza voltea hacia el lanzador mientras espera
QUEDA = {"cabeza": -4.0, "cabeza_gira": 48.0}     # ya asentado, sigue con la cabeza la pelota
RESPIRA = (0.35, 1.2)         # ya asentado respira: ciclos por segundo y grados que el torso va y viene
VAIVEN = (0.21, 0.009)        # y pasa el peso de una pierna a la otra: ciclos por segundo y lo que la cadera se corre a cada lado
DESCANSA = 0.006              # lo que la cadera queda abajo de estar derecho: las rodillas sin trabar, dobladas unos 13 grados
VOLTEA = (0.5, 0.75, 1.3, 3.8)    # y voltea a la cámara: a los cuántos segundos de asentado, lo que tarda en voltear (sin prisa:
#                               son 74 grados), lo que se queda mirándola y cada cuánto lo repite (entre una y otra mira
#                               hacia donde se fue la pelota)
AL_FRENTE = (10.0, 4.0, 0.0)  # al voltear: los grados que el torso regresa hacia la cámara, hacia dónde queda la cabeza vista
#                               desde el mundo (grados a su izquierda) y lo que la baja
ASIENTE = (0.9, 0.2, 6.0)     # y, mirando a la cámara, asiente: cuándo (segundos desde que empezó a voltear), lo que dura y
#                               los grados que baja la cabeza

# (cuándo, las manos, el giro y la inclinación del torso, el bate, el codo izquierdo, el codo derecho).
# Las manos: el punto del mango que queda entre las dos palmas, visto desde el torso, contado desde el centro de los hombros y
# en alcances del brazo de quien batea (así, a quien tiene el brazo más corto le queda igual de doblado). El bate: hacia dónde
# va, del pomo al barril, visto desde la raíz. Los codos: hacia dónde sale cada uno, visto desde el torso. Las dos primeras
# claves son la misma y también las dos del final: arranca desde quieto y no se frena en seco.
# Cada pose se buscó midiendo con los tres cuerpos: sobran, lo menos, 8 grados en las muñecas y 14 en el giro del antebrazo
CLAVES = [
    (-0.95, (-0.36, -0.48, -0.09), -10.0, 16.0, (-0.25, 0.30, 0.92), (0.30, -0.57, -0.77), (-0.38, 0.32, -0.87)),
    (ESPERA, (-0.36, -0.48, -0.09), -10.0, 16.0, (-0.25, 0.30, 0.92), (0.30, -0.57, -0.77), (-0.38, 0.32, -0.87)),
    (CARGA, (-0.40, -0.44, -0.05), -22.0, 17.0, (-0.12, 0.45, 0.88), (0.60, -0.48, -0.64), (-0.38, 0.32, -0.87)),   # carga
    (-0.18, (-0.36, -0.46, -0.08), -16.0, 19.0, (-0.45, 0.50, 0.74), (0.55, -0.33, -0.77), (-0.25, 0.43, -0.87)),   # arranca
    (-0.10, (-0.34, -0.56, -0.22), 8.0, 22.0, (-0.70, 0.12, 0.70), (0.55, -0.33, -0.77), (-0.09, 0.15, -0.98)),     # el bate atrás
    (-0.05, (-0.26, -0.66, -0.35), 36.0, 25.0, (-0.78, -0.55, 0.30), (0.38, -0.32, -0.87), (-0.09, 0.30, -0.93)),
    (0.0, (-0.15, -0.72, -0.50), 62.0, 26.0, (0.10, -0.99, -0.05), (0.62, -0.17, -0.77), (-0.17, 0.30, -0.94)),     # golpe
    (0.06, (0.00, -0.80, -0.52), 82.0, 25.0, (0.95, -0.30, 0.12), (0.34, 0.00, -0.94), (-0.30, 0.17, -0.94)),       # brazos largos
    (0.125, (0.13, -0.75, -0.17), 98.0, 22.0, (0.568, -0.027, 0.822), (0.38, -0.32, -0.87), (-0.25, -0.43, -0.87)),  # sube
    (0.19, (0.25, -0.55, -0.01), 104.0, 18.0, (0.012, 0.059, 0.998), (0.38, -0.32, -0.87), (-0.25, -0.43, -0.87)),
    (FINAL, (0.33, -0.39, 0.12), 106.0, 14.0, (-0.799, -0.066, 0.598), (0.38, -0.32, -0.87), (-0.33, -0.69, -0.64)),  # sobre el hombro
    (ASIENTA[0], (0.33, -0.39, 0.12), 106.0, 14.0, (-0.799, -0.066, 0.598), (0.38, -0.32, -0.87), (-0.33, -0.69, -0.64)),
    (MEDIO, (0.26, -0.46, -0.08), 68.0, 8.0, (-0.072, 0.507, 0.859), (0.17, -0.30, -0.94), (-0.60, -0.48, -0.64)),   # lo baja por su lado
    (ASIENTA[1], (0.16, -0.50, -0.26), 30.0, 3.0, (0.35, 0.25, 0.90), (0.09, -0.15, -0.98), (-0.50, 0.00, -0.87)),   # asentado
]


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def asentado(t: float) -> dict:
    """La vida de quien ya se asentó con el bate en las dos manos, a los `t` segundos del golpe: `respira` y `vaiven` (el
    peso, de una pierna a la otra), de -1 a 1; `voltea` (cuánto está volteado hacia la cámara) y `asiente`, de 0 a 1. Antes
    de asentarse todo vale 0. El bateador se queda así hasta que acaba la escena, que puede durar cinco segundos más: sin
    esto quedaba de estatua (ESCENA_QUIETA: dos segundos sin mover las manos ni la cara)."""
    u = t - ASIENTA[1]
    vivo = _suave(u / 0.8)
    if u < VOLTEA[0]:
        voltea = asiente = 0.0
    else:
        v = (u - VOLTEA[0]) % VOLTEA[3]
        voltea = _suave(v / VOLTEA[1]) * (1 - _suave((v - VOLTEA[1] - VOLTEA[2]) / VOLTEA[1]))
        asiente = math.exp(-((v - ASIENTE[0]) / ASIENTE[1]) ** 2)
    return {"respira": math.sin(2 * math.pi * RESPIRA[0] * u) * vivo, "vaiven": math.sin(2 * math.pi * VAIVEN[0] * u) * vivo,
            "voltea": voltea, "asiente": asiente}


def _trazo(t: float) -> float:
    """El tiempo de `CLAVES` que le toca al segundo `t` del swing. Hasta `FRENA` son el mismo. De ahí a su final el swing
    se frena parejo (su velocidad baja como 1 − x²) y llega sin velocidad en `LLEGA`: a paso corrido llegaba con un frenón
    (de 4.8 grados por cuadro a 0.6) y, entre las dos claves iguales del final, el trazo se pasaba y regresaba 2 grados en
    un cuadro (medido en la escena del 128, 29 dic). Queda quieto sobre el hombro hasta `ASIENTA[0]` y, al asentarse,
    recorre sus claves sin prisa al salir y al llegar: se despega del final y se queda quieto sin rebotar."""
    if t < FRENA:
        return t
    if t < LLEGA:
        x = (t - FRENA) / (LLEGA - FRENA)
        return FRENA + (FINAL - FRENA) * 1.5 * (x - x ** 3 / 3)
    if t < ASIENTA[0]:
        return FINAL
    return ASIENTA[0] + (ASIENTA[1] - ASIENTA[0]) * _suave((t - ASIENTA[0]) / (ASIENTA[1] - ASIENTA[0]))


def pose(t: float) -> dict:
    """Todo lo que el swing pide a los `t` segundos del golpe: `manos`, `bate` (de largo 1) y `codos` (ver `CLAVES`), `giro`
    e `inclina` del torso, `cabeza` y `cabeza_gira`, y lo que mueve a las piernas (`abre`: la cadera, de 0 a 1; `carga`,
    `paso` y `dado`: el peso atrás y el paso corto hacia el lanzador; `rec`: cuánto se ha asentado, de 0 a 1; `vaiven`: el
    peso de una pierna a la otra, ya asentado). Ya asentado sigue vivo (`asentado`): al respirar y al voltear a la cámara el
    bate va con el torso, como lo llevan las manos, y la cabeza voltea además por su cuenta y asiente."""
    rec = _suave((t - ASIENTA[0]) / (ASIENTA[1] - ASIENTA[0]))
    manos, giro0, inclina0, bate, codo_l, codo_r = M.curva(CLAVES, _trazo(t))
    abre = _suave((t + 0.14) / 0.26)                        # la cadera abre: 0 antes de arrancar, 1 justo después del golpe
    paso = math.sin(math.pi * _suave((t + 0.44) / 0.28)) if t < -0.16 else 0.0      # el pie de adelante se levanta y pisa
    dado = _suave((t + 0.44) / 0.28)
    carga = math.sin(math.pi * _suave((t + 0.60) / 0.50)) if t < -0.10 else 0.0    # el peso va atrás y regresa
    ve = 1 - _suave((t - 0.02) / 0.22)                      # los ojos en la pelota hasta el golpe
    u = (t - CLAVES[0][0]) / (ESPERA - CLAVES[0][0])
    menea = math.sin(math.pi * u) ** 2 if 0.0 < u < 1.0 else 0.0                   # el meneo de la espera entra y sale sin escalón
    vida = asentado(t)
    giro = giro0 - AL_FRENTE[0] * vida["voltea"]
    inclina = inclina0 + RESPIRA[1] * vida["respira"]
    bate = M._uni((bate[0] + 0.045 * menea, bate[1] + 0.03 * menea, bate[2]))
    bate = M._por(torso(giro, inclina), M._por(tuple(zip(*torso(giro0, inclina0))), bate))       # el bate va con el torso
    cabeza = (8.0 * ve - 2.0) * (1 - rec) + QUEDA["cabeza"] * rec
    cabeza_gira = (MIRA - giro0) * ve * (1 - rec) + QUEDA["cabeza_gira"] * rec
    return {"manos": (manos[0], manos[1], manos[2] + 0.012 * vida["respira"]), "bate": bate, "giro": giro, "inclina": inclina,
            "codos": {"l": M._uni(codo_l), "r": M._uni(codo_r)},
            "cabeza": cabeza + (AL_FRENTE[2] - cabeza) * vida["voltea"] + ASIENTE[2] * vida["asiente"],
            "cabeza_gira": cabeza_gira + (AL_FRENTE[1] - giro - cabeza_gira) * vida["voltea"],
            "abre": abre, "rec": rec, "paso": paso, "dado": dado, "carga": carga, "vaiven": vida["vaiven"]}


def piernas(p: dict, alto_cadera: float) -> dict:
    """La cadera y los pies de esa `pose`: `raiz` (lo que la cadera se corre hacia el lanzador, su altura), `pie_l` y `pie_r`
    (cada tobillo respecto a su sitio en el piso) y `talon_r` (grados que el pie de atrás gira sobre su punta). Es la cuenta
    de `personaje3d.swing_bate`: los pies no resbalan, el de adelante da un paso corto y, al asentarse, se juntan con dos
    pasos cortos (primero el de atrás) y queda de pie (a `alto_cadera` iría con las rodillas trabadas: queda `DESCANSA`
    más abajo), pasando el peso de una pierna a la otra (`VAIVEN`)."""
    abre, rec = p["abre"], p["rec"]
    ur, ul = _suave(rec / 0.55), _suave((rec - 0.45) / 0.55)
    alto = 0.85 - 0.02 * abre
    alto += (alto_cadera - DESCANSA - alto) * rec
    pie_l = (0.34 + 0.16 * p["dado"] + (0.1 - 0.34 - 0.16 * p["dado"]) * ul, 0.0,
             PISO + 0.10 * p["paso"] * (1 - ul) + 0.05 * math.sin(math.pi * ul))
    pie_r = (-0.34 + 0.04 * abre + (-0.1 + 0.34 - 0.04 * abre) * ur, 0.0,
             PISO + 0.14 * abre * (1 - ur) + 0.05 * math.sin(math.pi * ur))
    return {"raiz": ((0.04 * abre - 0.04 * p["carga"]) * (1 - rec) + VAIVEN[1] * p["vaiven"], alto), "pie_l": pie_l, "pie_r": pie_r,
            "talon_r": 50.0 * abre * (1 - ur)}


def torso(giro: float, inclina: float) -> tuple:
    """El giro del torso (sus tres filas): primero gira sobre la espalda y luego se inclina hacia el plato, igual que el
    muñeco (`rotation_mode` ZYX)."""
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    ci, si = math.cos(math.radians(inclina)), math.sin(math.radians(inclina))
    return ((c, -s, 0.0), (ci * s, ci * c, -si), (si * s, si * c, ci))


def brazos(quien: dict, p: dict) -> dict:
    """Los dos brazos de `quien` (sus medidas: `escena_lab3d.CUERPO`) en esa `pose`, vistos desde la raíz, con un puño junto
    al otro sobre el mango y el izquierdo junto al pomo. De cada lado: `hombro`, `codo`, `muneca`, la mano (`dedos`,
    `palma`), `centro` (por dónde le pasa el mango por la palma), `abre` (a cuántos grados cruza el mango su palma), lo que
    le pide a la muñeca y al antebrazo (`flexion`, `desvio`, `giro`), hacia dónde sale su codo (`polo`) y lo que le `falta`
    al brazo para llegar. Y del bate: `bate` (hacia dónde va), `agarre` (el punto entre las dos palmas), `pomo` y `origen`
    (el del bate de producción, `POMO` adelante del pomo)."""
    rota = torso(p["giro"], p["inclina"])
    hx, hy, hz = quien["hombro"]
    alcance = quien["brazo"] + quien["antebrazo"]
    bate = M._uni(p["bate"])
    agarre = M._por(rota, (alcance * p["manos"][0], hy + alcance * p["manos"][1], hz + alcance * p["manos"][2]))
    media = 0.5 * SEPARA * quien["nudillo"]
    pomo = M._mas(agarre, bate, -(2 * media + ASOMA))
    sale = {"bate": bate, "agarre": agarre, "pomo": pomo, "origen": M._mas(pomo, bate, POMO)}
    largo, grueso = M.PALMA * quien["nudillo"], quien["palma"]
    for lado, sx in (("l", 1.0), ("r", -1.0)):
        hombro = M._por(rota, (sx * hx, hy, hz))
        polo = M._por(rota, p["codos"][lado])
        centro = M._mas(agarre, bate, -sx * media)
        ante = M._mas(centro, hombro, -1.0)
        for _ in range(12):                                  # la mano sigue a su antebrazo y, al girar, mueve su muñeca
            puno = M.puno_en_mango(ante, bate, lado)
            muneca = M.muneca_de(centro, puno["dedos"], puno["palma"], largo, grueso, R_MANGO)
            codo, llega, falta = M.codo_de(hombro, muneca, quien["brazo"], quien["antebrazo"], polo)
            ante = M._mas(llega, codo, -1.0)
        flexion, desvio = M.doblez(ante, puno["dedos"], puno["palma"], lado)
        sale[lado] = {"hombro": hombro, "codo": codo, "muneca": muneca, "dedos": puno["dedos"], "palma": puno["palma"],
                      "centro": centro, "abre": puno["abre"], "flexion": flexion, "desvio": desvio, "polo": polo,
                      "giro": M.giro(M._mas(codo, hombro, -1.0), ante, puno["dedos"], puno["palma"], lado), "falta": falta}
    return sale


def libra_la_cabeza(quien: dict, p: dict) -> float:
    """Lo que le falta al bate para tocar la cabeza de `quien` en esa `pose` (negativo: lo que entra en ella). La cabeza se
    mide como una bola (`CABEZA`) que va con el torso; el bate, con su grueso de verdad, del pomo a la punta."""
    b = brazos(quien, p)
    centro = M._por(torso(p["giro"], p["inclina"]), tuple(a + c for a, c in zip(quien["barbilla"], CABEZA[0])))
    return min(math.dist(M._mas(b["pomo"], b["bate"], LARGO * k / 32), centro) - GRUESO[0] - (GRUESO[1] - GRUESO[0]) * k / 32
               for k in range(33)) - CABEZA[1]
