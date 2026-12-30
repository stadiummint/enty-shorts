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
voltear la palma casi 90 grados; su tope es 85) y, después del golpe, la mano de arriba suelta el bate (`SUELTA`) y la de
abajo se lo lleva al frente: con las dos manos hasta el final, la cámara de la escena, que ve al bateador de perfil, veía
los puños o el bate junto a su cara (`junto_a_la_cara`). Las pruebas lo recorren cuadro por cuadro.

Todo va en tamaños del personaje y los tiempos, en segundos respecto al golpe. Visto desde la raíz del muñeco (su cadera):
+x a su izquierda (hacia el lanzador), -y al frente (hacia el plato) y z hacia arriba. Visto desde su torso es igual, pero
girando e inclinándose con él.
"""
from __future__ import annotations

import math

from sports import manos_lab3d as M, piernas_lab3d

ESPERA = -0.60                # hasta aquí espera en su postura, meneando apenas el bate
CARGA = -0.36                 # acaba de cargar: las manos atrás y el torso cerrado; de aquí en adelante se suelta
SUELTA = 0.085                # la mano de arriba (la derecha) suelta el mango: ya que los brazos van largos (0.06 s) y antes
#                               de que el bate suba. Con las dos manos hasta el final, el bate acababa junto a la cara
SE_VA = 0.40                  # y lo que ese brazo tarda en recogerse delante del cuerpo
RECOGIDA = ((0.20, 0.15), (1.0, 0.45, -0.45), (-0.8, 0.5, -0.3))      # el brazo que soltó, recogido mientras termina el swing:
#                               lo que el brazo alto se abre hacia afuera y al frente por cada tanto que baja (cuelga del
#                               hombro); hacia dónde va el antebrazo (al frente de su pecho, hacia abajo y hacia afuera:
#                               negativo, hacia adentro) y hacia dónde sale su codo, visto desde el torso. El codo queda
#                               doblado unos 65 grados. Baja a colgar (`CUELGA`) hasta que se endereza (`ASIENTA`): yéndose
#                               a colgar en cuanto soltaba, la mano cruzaba por delante de la cadera con los dedos hacia
#                               ella y a la actriz le pasaba por dentro del pantalón (`libra_la_cadera`)
DEJA = 0.2                    # para quien lo actúa: lo que su brazo tarda en pasar del agarre a ir suelto
ABRE = 0.1                    # y lo que tardan sus dedos en abrirse
CUELGA = ((0.10, -0.04), (0.04, 0.34), (-0.3, 0.9, -0.2))     # el brazo que cuelga a plomo: lo que el brazo alto y el antebrazo
#                               se abren hacia afuera y al frente por cada tanto que bajan, y hacia dónde sale su codo. El codo
#                               queda doblado 21 grados: más derecho, al brazo no le alcanza (`manos_lab3d.ALCANCE`)
RELAJADA = (-15.0, 8.0, 0.0)  # y su mano: lo que gira el antebrazo (la palma hacia la pierna, algo vuelta hacia atrás) y lo que
#                               se dobla la muñeca hacia la palma y hacia el pulgar, en grados
FRENA = 0.227                 # de aquí a su final el swing se va frenando parejo (`_trazo`)
FINAL = 0.30                  # la clave de su final: el brazo de adelante tendido al frente y el bate arriba, lejos de la cara
LLEGA = FRENA + 1.5 * (FINAL - FRENA)     # cuando llega a su final, ya sin velocidad: tarda vez y media lo que a paso corrido
ASIENTA = (0.50, 1.45)        # de cuándo a cuándo se endereza, junta los pies y baja el bate a su lado (producción: 0.26 s)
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
MUSLO, PIERNA = 0.44, 0.43    # lo que miden el muslo y la pierna del muñeco (`personaje3d.Personaje`)
GRUESO_DE_CADERA = 0.15       # el radio de las cápsulas que cubren la cadera (de una articulación a la otra) y cada muslo de
#                               quien lo actúa, con todo y ropa (`libra_la_cadera`). Con 0.13 la cuenta ya daba a la actriz
#                               con los dedos 2 a 4 cm adentro en los cuadros en que el vestir le sacó la mano del pantalón
#                               2, 6 y 4 cm, y a los otros dos cuerpos, afuera (128, cuadros 38 a 40, 29 dic): se deja 2 cm
#                               más gruesa, que es lo que le faltó
MIRA = 56.0                   # grados que la cabeza voltea hacia el lanzador mientras espera
PELOTA = 98.0                 # hacia dónde sale la pelota, en grados a la izquierda de quien batea: después del golpe la sigue
#                               con la cabeza (iba con el torso, que gira hasta 104)
QUEDA = {"cabeza": -4.0, "cabeza_gira": 48.0}     # ya asentado, sigue con la cabeza la pelota
RESPIRA = (0.35, 1.2)         # ya asentado respira: ciclos por segundo y grados que el torso va y viene
VAIVEN = (0.21, 0.009)        # y pasa el peso de una pierna a la otra: ciclos por segundo y lo que la cadera se corre a cada lado
DESCANSA = 0.006              # lo que la cadera queda abajo de estar derecho: las rodillas sin trabar, dobladas unos 13 grados
HUNDE = 0.03                  # lo que la cadera se hunde al dar el paso hacia el lanzador: con la cadera arriba, la pierna de
#                               adelante no alcanzaba el piso (le faltaban hasta 1.3 cm)
SE_ENDEREZA = 0.30            # la parte del asentarse en que la cadera empieza a subir: antes, el pie de adelante sigue
#                               plantado lejos y esa pierna no da para más (subiendo desde el principio le faltaban 2.5 cm)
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
# claves son la misma y también las dos de su final: arranca desde quieto y no se frena en seco.
# Cada pose se buscó midiendo con los tres cuerpos: a la mano que lleva el bate le sobran, lo menos, 6 grados en la muñeca y
# 12 en el giro del antebrazo (lo comprueban las pruebas, cuadro por cuadro).
# Del golpe en adelante lo lleva solo la mano de abajo (`SUELTA`). Con las dos manos se probaron tres finales (los puños a la
# altura del hombro, frente al hombro y más abajo) y en los tres la cámara veía los puños o el bate pegados al perfil de la
# cara; buscando a ciegas entre las posturas que aguantan las muñecas, la mejor dejaba el bate a menos de 1 cm de la
# barbilla en alguna de las cinco cámaras de la cola. A una mano, el bate primero sube (tendido, el antebrazo tendría que
# voltear la palma más de lo que puede) y el brazo acaba tendido al frente y a su izquierda, a la altura de la cintura, con
# el bate arriba y lejos de la cara; un final más largo, con el bate por detrás del cuerpo, lo pasaba por detrás de la
# cabeza durante 3 a 5 cuadros. De ahí lo baja por delante hasta dejarlo a su lado, apuntando al frente y hacia abajo. Los
# tiempos de las claves que siguen al golpe se buscaron para que el bate se frene parejo: no pierde más de 7 grados por
# cuadro de un cuadro al siguiente ni vuelve a acelerar. El codo derecho de esas claves es el de la mano que suelta, mientras
# todavía sigue al mango (`_dejando`): sale hacia afuera, para que el brazo que cruza frente al pecho no lo roce
CLAVES = [
    (-0.95, (-0.36, -0.48, -0.09), -10.0, 16.0, (-0.25, 0.30, 0.92), (0.30, -0.57, -0.77), (-0.38, 0.32, -0.87)),
    (ESPERA, (-0.36, -0.48, -0.09), -10.0, 16.0, (-0.25, 0.30, 0.92), (0.30, -0.57, -0.77), (-0.38, 0.32, -0.87)),
    (CARGA, (-0.40, -0.44, -0.05), -22.0, 17.0, (-0.12, 0.45, 0.88), (0.60, -0.48, -0.64), (-0.38, 0.32, -0.87)),   # carga
    (-0.18, (-0.36, -0.46, -0.08), -16.0, 19.0, (-0.45, 0.50, 0.74), (0.55, -0.33, -0.77), (-0.25, 0.43, -0.87)),   # arranca
    (-0.10, (-0.34, -0.56, -0.22), 8.0, 22.0, (-0.70, 0.12, 0.70), (0.55, -0.33, -0.77), (-0.09, 0.15, -0.98)),     # el bate atrás
    (-0.05, (-0.26, -0.66, -0.35), 36.0, 25.0, (-0.78, -0.55, 0.30), (0.38, -0.32, -0.87), (-0.09, 0.30, -0.93)),
    (0.0, (-0.15, -0.72, -0.50), 62.0, 26.0, (0.10, -0.99, -0.05), (0.62, -0.17, -0.77), (-0.17, 0.30, -0.94)),     # golpe
    (0.06, (0.00, -0.80, -0.52), 82.0, 25.0, (0.931, -0.294, 0.216), (0.34, 0.00, -0.94), (-0.30, 0.17, -0.94)),    # brazos largos
    (0.124, (0.32, -0.86, -0.50), 95.0, 22.0, (0.583, 0.046, 0.811), (0.40, -0.45, -0.80), (-0.96, 0.00, -0.29)),  # ya a una mano: sube
    (0.179, (0.629, -0.876, -0.453), 100.0, 20.0, (0.431, 0.397, 0.810), (0.40, -0.45, -0.80), (-0.96, 0.00, -0.29)),
    (FRENA, (0.78, -0.83, -0.45), 102.5, 18.5, (0.403, 0.534, 0.743), (0.40, -0.45, -0.80), (-0.96, 0.00, -0.29)),
    (FINAL, (0.867, -0.806, -0.457), 103.5, 17.5, (0.360, 0.639, 0.679), (0.40, -0.45, -0.80), (-0.96, 0.00, -0.29)),   # al frente
    (ASIENTA[0], (0.867, -0.806, -0.457), 103.5, 17.5, (0.360, 0.639, 0.679), (0.40, -0.45, -0.80), (-0.96, 0.00, -0.29)),
    (ASIENTA[0] + 0.30, (0.948, -0.645, -0.579), 86.0, 13.0, (0.796, 0.309, 0.521), (0.492, 0.357, -0.794), (-0.96, 0.00, -0.29)),  # lo baja
    (ASIENTA[0] + 0.63, (0.875, -0.281, -0.712), 58.0, 7.5, (0.982, -0.154, 0.110), (0.604, 0.412, -0.683), (-0.96, 0.00, -0.29)),
    (ASIENTA[1], (0.79, 0.06, -0.82), 30.0, 3.0, (0.602, -0.646, -0.469), (0.551, 0.831, 0.080), (-0.96, 0.00, -0.29)),   # a su lado
]

# Lo que la cámara ve junto a la cara. El perfil de la cara: de la punta de la barbilla, cuánto al frente y cuánto arriba
# (medido en las mallas de Rain y de Snow, en tamaños). La cabeza gira sobre su hueso (`NUCA`, contado igual: atrás de la
# barbilla y arriba) y tapa lo que le queda detrás (`CRANEO`: su centro, contado igual, y su radio sin pelo). `TAPAN`: el
# grueso del cuello, del brazo alto y del antebrazo de quien tiene los hombros del muñeco, y su tronco (lo que sale de
# cada hombro hacia afuera, medio fondo y lo que baja del hombro por cada tanto de su altura)
PERFIL = {"barbilla": (0.0, 0.0), "boca": (0.02, 0.05), "nariz": (0.032, 0.097), "ceja": (0.0, 0.18), "frente": (-0.02, 0.25)}
NUCA = (-0.15, 0.05)
CRANEO = ((-0.13, 0.15), 0.125)
TAPAN = {"cuello": 0.055, "brazo": 0.05, "antebrazo": 0.04, "tronco": (0.04, 0.105, 0.42 / 0.47)}
# lo menos que la cámara ha de ver, en su imagen, entre el perfil de la cara y los puños o el bate (tamaños). Con menos se
# leía como si tuviera el bate en la boca: esta cuenta marca los tres finales a dos manos justo en los cuadros en que se
# vio mal (29 dic)
LIBRE_DE_LA_CARA = {"puño-barbilla": 0.08, "puño-cara": 0.10, "bate-cara": 0.08, "bate-barbilla": 0.05}
# desde dónde ve la cámara a quien batea al terminar el swing en las cinco escenas de bateo de la cola (087: 1, 2 y 3; 128:
# 2 y 4): grados a su izquierda (0 es de frente, como espera el lanzamiento) y grados arriba. El control mide además cada
# escena con su cámara de verdad, cuadro por cuadro (BATE_JUNTO_A_LA_CARA)
CAMARAS = ((26.0, -14.5), (22.0, 19.0), (31.0, -3.0), (21.0, 18.0), (-5.0, -8.5))


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def asentado(t: float) -> dict:
    """La vida de quien ya se asentó con el bate en la mano de adelante, a los `t` segundos del golpe: `respira` y `vaiven` (el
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
    un cuadro (medido en la escena del 128, 29 dic). Queda quieto en su final hasta `ASIENTA[0]` y, al asentarse,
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
    peso de una pierna a la otra, ya asentado; `suelta`: cuánto ha soltado el mango la mano de arriba, de 0 a 1). Ya
    asentado sigue vivo (`asentado`): al respirar y al voltear a la cámara el bate va con el torso, como lo lleva la mano,
    y la cabeza voltea además por su cuenta y asiente. Hasta el golpe la cabeza mira al lanzador; después sigue la pelota."""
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
    cabeza_gira = (MIRA * ve + PELOTA * (1 - ve) - giro0) * (1 - rec) + QUEDA["cabeza_gira"] * rec
    return {"manos": (manos[0], manos[1], manos[2] + 0.012 * vida["respira"]), "bate": bate, "giro": giro, "inclina": inclina,
            "codos": {"l": M._uni(codo_l), "r": M._uni(codo_r)},
            "cabeza": cabeza + (AL_FRENTE[2] - cabeza) * vida["voltea"] + ASIENTE[2] * vida["asiente"],
            "cabeza_gira": cabeza_gira + (AL_FRENTE[1] - giro - cabeza_gira) * vida["voltea"],
            "abre": abre, "rec": rec, "paso": paso, "dado": dado, "carga": carga, "vaiven": vida["vaiven"],
            "suelta": _suave((t - SUELTA) / SE_VA)}


def piernas(p: dict, alto_cadera: float) -> dict:
    """La cadera y los pies de esa `pose`: `raiz` (lo que la cadera se corre hacia el lanzador, su altura), `pie_l` y `pie_r`
    (cada tobillo respecto a su sitio en el piso) y `talon_r` (grados que el pie de atrás gira sobre su punta). Es la cuenta
    de `personaje3d.swing_bate`: los pies no resbalan, el de adelante da un paso corto y, al asentarse, se juntan con dos
    pasos cortos (primero el de atrás) y queda de pie (a `alto_cadera` iría con las rodillas trabadas: queda `DESCANSA`
    más abajo), pasando el peso de una pierna a la otra (`VAIVEN`). La altura de la cadera ya no es la de producción: con
    esa, la pierna de adelante no alcanzaba su pie en 11 cuadros (le faltaban hasta 1.3 cm al dar el paso y hasta 2.5 al
    enderezarse; el muñeco la estira hasta donde da y el pie queda flotando). Aquí la cadera se hunde al dar el paso
    (`HUNDE`), sube un poco al abrir y no empieza a enderezarse hasta que el pie de adelante está por regresar
    (`SE_ENDEREZA`): ninguna pierna va más estirada que de pie."""
    abre, rec = p["abre"], p["rec"]
    ur, ul = _suave(rec / 0.55), _suave((rec - 0.45) / 0.55)
    alto = 0.85 - HUNDE * p["dado"] + (HUNDE - 0.02) * abre
    alto += (alto_cadera - DESCANSA - alto) * _suave((rec - SE_ENDEREZA) / (1 - SE_ENDEREZA))
    pie_l = (0.34 + 0.16 * p["dado"] + (0.1 - 0.34 - 0.16 * p["dado"]) * ul, 0.0,
             PISO + 0.10 * p["paso"] * (1 - ul) + 0.05 * math.sin(math.pi * ul))
    pie_r = (-0.34 + 0.04 * abre + (-0.1 + 0.34 - 0.04 * abre) * ur, 0.0,
             PISO + 0.14 * abre * (1 - ur) + 0.05 * math.sin(math.pi * ur))
    return {"raiz": ((0.04 * abre - 0.04 * p["carga"]) * (1 - rec) + VAIVEN[1] * p["vaiven"], alto), "pie_l": pie_l, "pie_r": pie_r,
            "talon_r": 50.0 * abre * (1 - ur)}


def rodillas(p: dict, alto_cadera: float) -> dict:
    """Dónde va cada rodilla ("l", "r") en esa `pose`, vista desde la raíz. Es la cuenta con que el swing posa las piernas
    del muñeco (`personaje3d._ik`): de la articulación de la cadera (`piernas_lab3d.SEPARA`, `CADERA`) al tobillo que dice
    `piernas`, dos huesos en un plano y la rodilla al frente."""
    pn = piernas(p, alto_cadera)
    sale = {}
    for lado, sx in (("l", 1.0), ("r", -1.0)):
        cadera = (sx * piernas_lab3d.SEPARA, 0.0, -piernas_lab3d.CADERA)
        pie = pn["pie_" + lado]
        vx, vy, vz = pie[0] - pn["raiz"][0] - cadera[0], pie[1], pie[2] - pn["raiz"][1] - cadera[2]
        abajo = math.hypot(vx, vz)                           # en el plano de la pierna: lo que el tobillo queda abajo (y de lado)
        lejos = max(1e-4, min(math.hypot(vy, abajo), (MUSLO + PIERNA) * 0.995))
        sube = math.atan2(-vy, abajo) + math.acos(max(-1.0, min(1.0, (MUSLO * MUSLO + lejos * lejos - PIERNA * PIERNA) / (2 * MUSLO * lejos))))
        sale[lado] = (cadera[0] + MUSLO * math.cos(sube) * vx / abajo, -MUSLO * math.sin(sube),
                      cadera[2] + MUSLO * math.cos(sube) * vz / abajo)
    return sale


def libra_la_cadera(p: dict, alto_cadera: float, punto, talla: float = 1.0) -> float:
    """Lo que le falta a `punto` (visto desde la raíz) para tocar la cadera o un muslo de quien batea en esa `pose`, con todo
    y ropa (negativo: lo que entra). Son tres cápsulas de radio `GRUESO_DE_CADERA`: de una articulación de la cadera a la
    otra y de cada una a su rodilla (`rodillas`). El tronco del muñeco (`manos_lab3d.TRONCO`) empieza en la cintura: sin
    esta cuenta, nada en el diseño del swing decía que una mano pasaba por dentro del pantalón. El grueso se midió con la
    talla de producción: con `talla` (`talla_lab3d.talla`), la cadera y los muslos son los de quien actúa a su talla del
    laboratorio, más chicos alrededor de la articulación de la cadera."""
    r = rodillas(p, alto_cadera)
    izq, der = ((sx * piernas_lab3d.SEPARA, 0.0, -piernas_lab3d.CADERA) for sx in (1.0, -1.0))
    punto = (punto[0] / talla, punto[1] / talla, (punto[2] + piernas_lab3d.CADERA) / talla - piernas_lab3d.CADERA)
    return (min(_a_segmento(der, izq, punto), _a_segmento(izq, r["l"], punto), _a_segmento(der, r["r"], punto)) - GRUESO_DE_CADERA) * talla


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
    (el del bate de producción, `POMO` adelante del pomo). Con `suelta` (la de la `pose`) mayor que 0, la mano de arriba ya
    dejó el mango y todo lo suyo es lo del brazo que se recoge y luego baja a colgar (`_dejando`); su `centro` es por donde
    le pasaría un mango a esa mano, como va: con él, quien lo actúa pone su muñeca donde va esta."""
    rota = torso(p["giro"], p["inclina"])
    hx, hy, hz = quien["hombro"]
    alcance = quien["brazo"] + quien["antebrazo"]
    bate = M._uni(p["bate"])
    agarre = M._por(rota, (alcance * p["manos"][0], hy + alcance * p["manos"][1], hz + alcance * p["manos"][2]))
    media = 0.5 * SEPARA * quien["nudillo"]
    pomo = M._mas(agarre, bate, -(2 * media + ASOMA))
    sale = {"bate": bate, "agarre": agarre, "pomo": pomo, "origen": M._mas(pomo, bate, POMO), "suelta": p.get("suelta", 0.0)}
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
    if sale["suelta"] > 0.0:
        sale["r"] = _dejando(quien, p, sale["r"], sale["suelta"])
    return sale


def _dejando(quien: dict, p: dict, m: dict, suelta: float) -> dict:
    """El brazo de arriba (`m`, como iría sobre el mango) cuando ya lo soltó. Su muñeca va de donde la tendría sobre el mango
    (hasta donde el brazo le alcanza: así, al soltar, sigue un momento al bate en vez de frenarse en seco) a recogerse
    delante del cuerpo (`RECOGIDA`: el brazo alto colgando del hombro y el antebrazo al frente de su pecho) y ahí se
    queda mientras termina el swing; conforme se endereza (`rec`, de la `pose`) baja a colgar a su lado (`CUELGA`). Las
    dos posturas van a plomo respecto al piso aunque el torso vaya inclinado, y el codo pasa de como iba a salir hacia
    afuera y atrás. La mano se va con su antebrazo: su muñeca y el giro del antebrazo pasan de como iban al soltar a como
    cuelga (`RELAJADA`), sin quebrarse. `suelta`, de 0 a 1, dice cuánto lleva del camino a recogerse."""
    rota, plano = torso(p["giro"], p["inclina"]), torso(p["giro"], 0.0)
    fuera, frente, abajo = M._por(plano, (-1.0, 0.0, 0.0)), M._por(plano, (0.0, -1.0, 0.0)), (0.0, 0.0, -1.0)
    alto, bajo = (M._mas(M._mas(abajo, fuera, a), frente, b) for a, b in CUELGA[:2])
    colgada = M.brazo_con(m["hombro"], alto, bajo, quien["brazo"], quien["antebrazo"])
    (a, b), (al_frente, hacia_abajo, hacia_afuera), sale = RECOGIDA
    recogida = M.brazo_con(m["hombro"], M._mas(M._mas(abajo, fuera, a), frente, b),
                           tuple(al_frente * f + hacia_abajo * z + hacia_afuera * x for f, z, x in zip(frente, abajo, fuera)),
                           quien["brazo"], quien["antebrazo"])
    baja = p["rec"]
    va = M._mas(M._mas(recogida, recogida, -baja), colgada, baja)
    sale = M._por(rota, M._mas(M._mas(sale, sale, -baja), CUELGA[2], baja))
    en_el_mango = M.codo_de(m["hombro"], m["muneca"], quien["brazo"], quien["antebrazo"], m["polo"])[1]
    polo = M._uni(M._mas(M._mas(m["polo"], m["polo"], -suelta), sale, suelta))
    codo, llega, falta = M.codo_de(m["hombro"], M._mas(M._mas(en_el_mango, en_el_mango, -suelta), va, suelta),
                                   quien["brazo"], quien["antebrazo"], polo)
    iba = brazos(quien, dict(pose(SUELTA), suelta=0.0))["r"]                  # como llevaba la muñeca al soltar
    gira, flexion, desvio = (a + (b - a) * suelta for a, b in zip((iba["giro"] or 0.0, iba["flexion"], iba["desvio"]), RELAJADA))
    dedos, palma = M.mano_con(M._mas(codo, m["hombro"], -1.0), M._mas(llega, codo, -1.0), "r", gira, flexion, desvio)
    return dict(m, codo=codo, muneca=llega, polo=polo, falta=falta, dedos=dedos, palma=palma, giro=gira, flexion=flexion,
                desvio=desvio, centro=M.llevado(llega, dedos, palma, M.PALMA * quien["nudillo"], quien["palma"], R_MANGO))


def libra_la_cabeza(quien: dict, p: dict) -> float:
    """Lo que le falta al bate para tocar la cabeza de `quien` en esa `pose` (negativo: lo que entra en ella). La cabeza se
    mide como una bola (`CABEZA`) que va con el torso; el bate, con su grueso de verdad, del pomo a la punta."""
    b = brazos(quien, p)
    centro = M._por(torso(p["giro"], p["inclina"]), tuple(a + c for a, c in zip(quien["barbilla"], CABEZA[0])))
    return min(math.dist(M._mas(b["pomo"], b["bate"], LARGO * k / 32), centro) - GRUESO[0] - (GRUESO[1] - GRUESO[0]) * k / 32
               for k in range(33)) - CABEZA[1]


def punos_ante_la_cara(quien: dict, p: dict) -> float:
    """Cuánto cuenta, de 0 a 1, el puño que más queda delante de la cara de `quien` en esa `pose`, con la cabeza derecha.
    Es la cuenta del puño que festeja (`manos_lab3d.ante_la_cara`: del todo a la altura de la cara; nada de 13 cm abajo de
    la barbilla para abajo ni detrás de las orejas), para el puño que queda a menos de medio ancho de cara más medio puño
    (`manos_lab3d.CARA`) del centro de la cara, de cualquiera de sus dos lados. Cuentan los puños que van sobre el mango:
    la mano que ya lo soltó, no."""
    b = brazos(quien, p)
    al_torso = tuple(zip(*torso(p["giro"], p["inclina"])))
    bx, by, bz = quien["barbilla"]
    cuenta = 0.0
    for lado in "lr" if b["suelta"] == 0.0 else "l":
        x, y, z = M._por(al_torso, b[lado]["centro"])
        if abs(x - bx) < M.CARA[0] + M.CARA[1]:
            cuenta = max(cuenta, M.ante_la_cara((abs(x - bx), y - by, z - bz)))
    return cuenta


def _a_segmento(a, b, p) -> float:
    """Lo menos que hay del punto `p` al segmento que va de `a` a `b`."""
    ab = M._mas(b, a, -1.0)
    u = max(0.0, min(1.0, M._punto(M._mas(p, a, -1.0), ab) / max(M._punto(ab, ab), 1e-12)))
    return M._largo(M._mas(p, M._mas(a, ab, u), -1.0))


def _entre_segmentos(p1, q1, p2, q2) -> float:
    """Lo menos que hay entre el segmento que va de `p1` a `q1` y el que va de `p2` a `q2`."""
    d1, d2, r = M._mas(q1, p1, -1.0), M._mas(q2, p2, -1.0), M._mas(p1, p2, -1.0)
    a, e, f, c, b = M._punto(d1, d1), M._punto(d2, d2), M._punto(d2, r), M._punto(d1, r), M._punto(d1, d2)
    den = a * e - b * b
    s = max(0.0, min(1.0, (b * f - c * e) / den)) if den > 1e-12 else 0.0
    t = max(0.0, min(1.0, (b * s + f) / max(e, 1e-12)))
    s = max(0.0, min(1.0, (b * t - c) / max(a, 1e-12)))
    return M._largo(M._mas(M._mas(p1, d1, s), M._mas(p2, d2, t), -1.0))


def cara(quien: dict, p: dict) -> tuple:
    """(los puntos del perfil de la cara de `quien` en esa `pose`, el centro de su cabeza), vistos desde la raíz. La cabeza
    gira sobre su hueso: primero se inclina (`cabeza`: positivo, la baja) y luego voltea (`cabeza_gira`, a su izquierda)."""
    rota = torso(p["giro"], p["inclina"])
    bx, by, bz = quien["barbilla"]
    hueso = (bx, by - NUCA[0], bz + NUCA[1])
    gira = M._giro_xyz((math.radians(p["cabeza"]), 0.0, math.radians(p["cabeza_gira"])))

    def punto(al_frente: float, arriba: float) -> tuple:
        return M._por(rota, M._mas(hueso, M._por(gira, (0.0, NUCA[0] - al_frente, arriba - NUCA[1]))))
    return {nombre: punto(*v) for nombre, v in PERFIL.items()}, punto(*CRANEO[0])


def _tapado(punto, radio: float, a_camara, quien: dict, p: dict, b: dict, cabeza, suyo: str = "") -> bool:
    """¿Algo del cuerpo de `quien` queda entre esa bola (su centro y su `radio`) y la cámara? La tapan la cabeza, el cuello,
    los brazos (menos el antebrazo `suyo`, el de ese mismo puño) y el tronco. Una bola cuenta como tapada cuando lo que
    la tapa le cubre la mitad."""
    rota = torso(p["giro"], p["inclina"])
    hx, hy, hz = quien["hombro"]
    ancho = hx / 0.22                                         # los gruesos de `TAPAN` son los de quien tiene esos hombros
    lejos = M._mas(punto, a_camara, 2.5)
    if M._punto(M._mas(cabeza, punto, -1.0), a_camara) > 0 and _a_segmento(punto, lejos, cabeza) < CRANEO[1] - 0.5 * radio:
        return True
    bx, by, bz = quien["barbilla"]
    if _entre_segmentos(punto, lejos, M._por(rota, (0.0, hy, hz)), M._por(rota, (bx, by - NUCA[0], bz + NUCA[1]))) \
            < TAPAN["cuello"] * ancho - 0.5 * radio:
        return True
    for lado in "lr":
        m = b[lado]
        if _entre_segmentos(punto, lejos, m["hombro"], m["codo"]) < TAPAN["brazo"] * ancho - 0.5 * radio:
            return True
        if lado != suyo and _entre_segmentos(punto, lejos, m["codo"], m["muneca"]) < TAPAN["antebrazo"] * ancho - 0.5 * radio:
            return True
    al_torso = tuple(zip(*rota))
    sale, fondo, baja = TAPAN["tronco"]
    for k in range(1, 41):                                    # el tronco: un cilindro ovalado, de la cintura a los hombros
        x, y, z = M._por(al_torso, M._mas(punto, a_camara, 0.03 * k))
        if hz - baja * hz < z < hz + 0.02 and (x / (hx + sale * ancho)) ** 2 + ((y - hy) / (fondo * ancho)) ** 2 < 1.0:
            return True
    return False


def junto_a_la_cara(quien: dict, p: dict, az: float, el: float) -> dict:
    """Lo menos que una cámara ve, en su imagen, entre el perfil de la cara de `quien` y sus puños o su bate en esa `pose`:
    {"puño-barbilla", "puño-cara", "bate-cara", "bate-barbilla"}, en tamaños (infinito si no se ve ninguno). La cámara ve
    a quien batea desde `az` grados a su izquierda (0: de frente, como espera el lanzamiento) y `el` grados arriba, de
    lejos (sin fondo: lo que queda más lejos de una cámara que mira hacia abajo se ve más arriba). Cada puño es una bola
    de media mano (la mano que ya soltó el bate cuenta igual, donde va); el bate, con su grueso, de donde acaban las manos
    a la punta. Lo que el cuerpo tapa no cuenta (`_tapado`), ni la parte de la cara que la cámara no ve: por detrás de la
    cabeza no hay nada que medir. Las cámaras de la cola la ven de 43 grados a su izquierda a 10 a su derecha."""
    a, e = math.radians(az), math.radians(el)
    a_camara = (math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
    derecha, arriba = (math.cos(a), math.sin(a), 0.0), (-math.sin(a) * math.sin(e), math.cos(a) * math.sin(e), math.cos(e))
    b = brazos(quien, p)
    perfil, cabeza = cara(quien, p)
    perfil = {nombre: punto for nombre, punto in perfil.items() if not _tapado(punto, 0.0, a_camara, quien, p, b, cabeza)}
    media, mano = 0.5 * SEPARA * quien["nudillo"], 0.5 * quien["nudillo"]
    cosas = [("puño", b["l"]["centro"], mano, "l"),           # la que ya lo soltó cuenta donde va, sin mango
             ("puño", M._mas(b["r"]["muneca"], b["r"]["dedos"], M.PALMA * quien["nudillo"]) if b["suelta"] > 0.0 else b["r"]["centro"], mano, "r")]
    desde = ASOMA + (2 if b["suelta"] > 0.0 else 4) * media   # donde acaba la mano de más arriba que lo lleva
    for k in range(33):
        a_lo_largo = desde + (LARGO - desde) * k / 32
        cosas.append(("bate", M._mas(b["pomo"], b["bate"], a_lo_largo), GRUESO[0] + (GRUESO[1] - GRUESO[0]) * a_lo_largo / LARGO, ""))
    sale = {"puño-barbilla": math.inf, "puño-cara": math.inf, "bate-cara": math.inf, "bate-barbilla": math.inf}
    for que, punto, radio, suyo in cosas:
        if _tapado(punto, radio, a_camara, quien, p, b, cabeza, suyo):
            continue
        x, y = M._punto(punto, derecha), M._punto(punto, arriba)
        for nombre, de_la_cara in perfil.items():
            par = f"{que}-{'barbilla' if nombre == 'barbilla' else 'cara'}"
            sale[par] = min(sale[par], math.hypot(x - M._punto(de_la_cara, derecha), y - M._punto(de_la_cara, arriba)) - radio)
    return sale
