"""La talla de quien actúa en el laboratorio 3D: cuánto mide, dónde le queda cada cosa y cómo pisa. Sin Blender.

Solo la usa el laboratorio (ENTY_3D_LAB=1). Nació de la fila 105 de la lista del 28 dic («Los zapatos del futbolista
parecen penetrar el terreno»), medida el 30 dic con las mallas de los dos actores como se ven: producción
(`actor3d.Actor.doblar`) le da a quien actúa la pierna del muñeco y le pone el tobillo donde el del muñeco
(`_contactos`), a 0.03 de su alto sobre el piso; pero su zapato mide 84 mm del tobillo a la suela (76 el de Rain), así
que la suela quedaba de 45 a 83 mm bajo el pasto en todos los cuadros. Aquí están las cuentas para que pise con su
suela: su tobillo sube lo que mide su zapato, su talla baja lo justo para que de pie la pierna le quede derecha, y el pie
que se para de puntas dobla los dedos sobre el piso en vez de clavar la punta. Las medidas del muñeco son las de
`personaje3d.Personaje` (no se cambian aquí).
"""
from __future__ import annotations

import math

from sports.piernas_lab3d import CADERA, TOBILLO

PIERNA_MUNECO = 0.87          # muslo + espinilla del muñeco, por su alto (0.44 + 0.43 en `personaje3d.Personaje`)
# Quien actúa, en sus metros y en el reposo de su esqueleto, donde los dos calzan con la suela plana (medido el 30 dic con
# sus mallas). PIERNA_DE: muslo + espinilla, de la cadera al tobillo. PIE_DE: del tobillo a la suela; y, sobre la suela, del
# tobillo al borde del talón (atrás), a la articulación de los dedos y a la punta del zapato (adelante), y su ancho.
# `tacon`: lo que el talón baja de más. El zapato del actor alto es 3 mm más hondo atrás que adelante (medido el 30 dic con
# el pie plano en el golf, en la pista y con Pelé: talón -2.9, medio -1.9 y punta +0.1 mm de su suela); el de Rain es parejo.
PIERNA_DE = {"rain": 0.7792, "snow": 0.7627}
# «rain descalza»: quien nada sale sin tenis (`actor3d.Actor.de_nadador`) y pisa con la planta del pie, 4 mm más arriba
PIE_DE = {"rain": {"suela": 0.0763, "tacon": 0.0, "talon": 0.0509, "dedos": 0.1044, "punta": 0.1823, "ancho": 0.095},
          "snow": {"suela": 0.0840, "tacon": 0.0029, "talon": 0.0521, "dedos": 0.1436, "punta": 0.2285, "ancho": 0.126},
          "rain descalza": {"suela": 0.0720, "tacon": 0.0, "talon": 0.0415, "dedos": 0.1044, "punta": 0.1714, "ancho": 0.088}}
DEDOS_DOBLAN = 60.0           # grados: lo más que los dedos doblan hacia el empeine (de puntas, al empujar el paso)

# La suela, del punto más bajo del calzado para arriba: hasta el canto que las dos mallas traen marcado (L37)
ALTO_SUELA = 0.0195


def es_suela(z: float, bajo: float) -> bool:
    """¿La cara con el centro a esa altura es de la suela? `bajo` = lo más bajo de su calzado (reposo del esqueleto)."""
    return z < bajo + ALTO_SUELA


def es_talon(centro, atras: float, medio: float) -> bool:
    """¿La cara es de la tira de atrás del talón? `atras` = el y más atrás de su calzado; `medio` = el x del pie."""
    return centro[1] > atras - 0.022 and abs(abs(centro[0]) - abs(medio)) < 0.013 and centro[2] > 0.024


def quien_pisa(nombre: str, ropa: str) -> str:
    """Con qué pie pisa quien actúa con esa ropa (`personaje3d.ROPA`): su zapato o, si nada, su pie descalzo. Es la clave
    de `PIE_DE` que piden las demás cuentas."""
    return f"{nombre} descalza" if ropa == "natacion" and f"{nombre} descalza" in PIE_DE else nombre


def _pierna(quien) -> float:
    return PIERNA_DE[quien.split(" ")[0]]


def talla(quien, pierna: float = PIERNA_MUNECO) -> float:
    """Por cuánto se multiplica la talla que producción le da a quien actúa (su pierna, la del muñeco) para que de la
    cadera a la suela mida lo que el muñeco de la cadera al piso: de pie pisa con la suela y con la pierna derecha.
    `pierna`: muslo + espinilla del muñeco, por su alto. El muñeco (`quien` None) se queda como es."""
    if quien not in PIE_DE:
        return 1.0
    return (pierna + TOBILLO) / pierna * _pierna(quien) / (_pierna(quien) + PIE_DE[quien]["suela"])


def escala(quien, s: float, pierna: float = PIERNA_MUNECO) -> float:
    """Unidades del mundo por cada metro de quien actúa a un muñeco de alto `s`, ya con su talla del laboratorio."""
    return (pierna + TOBILLO) * s / (_pierna(quien) + PIE_DE[quien]["suela"])


def sube_el_tobillo(quien, escala: float, s: float) -> float:
    """Cuánto más arriba que el tobillo del muñeco va el de quien lo actúa, hacia el empeine del pie del muñeco (unidades
    del mundo): lo que mide su zapato del tobillo a la suela, menos lo que el muñeco lleva el tobillo sobre la suya. Así
    las dos suelas quedan en el mismo plano con el pie como lo tenga el muñeco."""
    return PIE_DE[quien]["suela"] * escala - TOBILLO * s


def a_su_talla(medidas: dict, k: float) -> dict:
    """Las medidas de alguien tomadas con la talla de producción (`MEDIDO`), a su talla del laboratorio (`k`, de `talla`).
    Lo que no se mueve es la articulación de la cadera, que `actor3d.Actor.doblar` pone en la del muñeco (`CADERA` abajo de
    su raíz): los puntos se acercan a ella y los largos se acortan."""
    if k == 1.0:
        return dict(medidas)
    a = {}
    for clave, v in medidas.items():
        if isinstance(v, bool):
            a[clave] = v
        elif isinstance(v, tuple):
            a[clave] = (v[0] * k, v[1] * k, (v[2] + CADERA) * k - CADERA)
        else:
            a[clave] = v * k
    return a


ASIENTA = (0.006, 0.03)       # metros de quien actúa sobre el piso: hasta lo primero el pie va plano; de lo segundo para arriba, como lo trae
# grados de ladeo: hasta lo primero se le quita entero; de lo segundo en adelante el pie va de canto y así se queda (quien
# está tirado en el pasto). Lo más que el muñeco ladea un pie apoyado, medido el 30 dic en 3,470 lecturas de 88 escenas:
# 39.2 en el peloteo de tenis, 28.2 el bateador, 13 el golf. Con 20 y 35 esos pies quedaban de canto y 10 a 14 mm en el aire
LADEA = (45.0, 65.0)
APUNTA = (60.0, 80.0)         # grados que la punta baja (o sube): pasado lo segundo el pie apunta al piso y no hay hacia dónde asentarlo
POSA = (0.006, 0.014)         # metros de quien actúa: el pie que flota a lo primero (o menos) del piso se posa en él; de lo segundo para arriba va en el aire


def _suelta(x: float, hasta: float, desde: float) -> float:
    """1 hasta `hasta`, 0 desde `desde` y, entre los dos, una bajada suave (sin esquinas)."""
    if x <= hasta:
        return 1.0
    if x >= desde:
        return 0.0
    t = (desde - x) / (desde - hasta)
    return t * t * (3.0 - 2.0 * t)


def asienta(quien, escala: float, tobillo: tuple, frente: tuple, arriba: tuple, piso: float | None) -> tuple:
    """Hacia dónde ve el empeine del pie de quien actúa: `arriba`, sin el ladeo si el pie está en el piso. El pie del
    muñeco solo dobla hacia adelante: con las piernas abiertas queda ladeado lo mismo que la pierna (13 grados en el golf,
    5 en quien espera la pelota, 39 en el peloteo de tenis), y quien lo actúa copiaba ese ladeo: el zapato sobre una
    orilla. Una persona asienta el pie: gira el tobillo y la suela queda plana. Aquí el empeine gira sobre el largo del pie
    (`frente` no cambia) hasta
    quedar a escuadra con él y sin ladeo; entero a menos de `ASIENTA[0]` del piso y con menos de `LADEA[0]` grados, y cada
    vez menos hasta `ASIENTA[1]` y `LADEA[1]`: el pie que va en el aire y el que va de canto (el de quien está tirado en el
    pasto) quedan como los trae el muñeco. Mismos datos que `pisa`, que se llama después con lo que esto devuelve."""
    if piso is None or quien not in PIE_DE:
        return arriba
    llano = math.hypot(frente[0], frente[1])                            # el coseno de lo que la punta baja o sube
    cuanto = _suelta(math.degrees(math.acos(min(1.0, llano))), *APUNTA)
    if cuanto <= 0.0:
        return arriba
    plano = (-frente[0] * frente[2] / llano, -frente[1] * frente[2] / llano, llano)     # a escuadra con el pie y sin ladeo
    ladeo = math.acos(max(-1.0, min(1.0, sum(a * b for a, b in zip(arriba, plano)))))
    if ladeo < 1e-9:
        return arriba
    m = PIE_DE[quien]
    bajo_el_tobillo = tobillo[2] - m["suela"] * escala * plano[2]
    z_talon = bajo_el_tobillo - m["tacon"] * escala * plano[2] - m["talon"] * escala * frente[2]
    alto = (min(z_talon, bajo_el_tobillo + m["dedos"] * escala * frente[2]) - piso) / escala
    cuanto *= _suelta(alto, *ASIENTA) * _suelta(math.degrees(ladeo), *LADEA)
    if cuanto <= 0.0:
        return arriba
    if cuanto >= 1.0:
        return plano
    queda = (1.0 - cuanto) * ladeo                                      # del empeine que trae al asentado, por el arco entre los dos
    return tuple((math.sin(queda) * a + math.sin(ladeo - queda) * b) / math.sin(ladeo) for a, b in zip(arriba, plano))


def pisa(quien, escala: float, tobillo: tuple, frente: tuple, arriba: tuple, piso: float | None, posa: bool = True) -> tuple:
    """Cómo apoya el pie de quien actúa: (sube, dobla). `tobillo`: dónde le va el tobillo, en el mundo; `frente` y
    `arriba`: hacia dónde ven la punta y el empeine de ese pie (vectores de largo 1); `piso`: la altura de lo que tiene
    debajo (None: nada). `sube` es lo que el tobillo tiene que subir (unidades del mundo) para que ni el talón ni la
    articulación de los dedos queden bajo el piso, contando la orilla del zapato si el pie va ladeado; negativo, lo que
    baja el pie que flotaba a ras del piso para posarse en él (`POSA`: el muñeco abre las piernas sin bajar la cadera y
    sus pies se despegan unos milímetros; sin `posa` no baja: quien va en patines lleva el zapato sobre la cuchilla).
    `dobla`, los grados que los dedos doblan hacia el empeine para que la punta tampoco baje del piso: de puntas quedan
    planos sobre él. En el aire, o plantado, no hay nada que hacer: (0.0, 0.0)."""
    if piso is None or quien not in PIE_DE:
        return 0.0, 0.0
    m = PIE_DE[quien]
    suela, tacon, talon, dedos, punta = (m[c] * escala for c in ("suela", "tacon", "talon", "dedos", "punta"))
    ladeo = abs(arriba[0] * frente[1] - arriba[1] * frente[0])           # lo que el costado del pie ve hacia abajo
    bajo_el_tobillo = tobillo[2] - suela * arriba[2] - m["ancho"] * escala / 2 * ladeo
    z_talon = bajo_el_tobillo - tacon * arriba[2] - talon * frente[2]
    z_dedos = bajo_el_tobillo + dedos * frente[2]
    falta = piso - min(z_talon, z_dedos)                                # lo que baja del piso; negativo, lo que flota
    sube = (falta if falta >= 0.0 else falta * _suelta(-falta / escala, *POSA) if posa else 0.0) or 0.0
    z_dedos += sube
    largo, baja = punta - dedos, -frente[2]                             # los dedos del zapato, y el seno de lo que la punta ve abajo
    if baja <= 0.0 or z_dedos - largo * baja >= piso:
        return sube, 0.0
    falta = math.asin(min(1.0, baja)) - math.asin(min(1.0, max(0.0, (z_dedos - piso) / largo)))
    return sube, min(DEDOS_DOBLAN, math.degrees(falta))


# ---------------------------------------------------------------- la media, que entra al zapato

# Metros de quien actúa, por fuera de su piel. La media es la piel de la pierna corrida hacia afuera (`ropa_lab3d.medias`);
# iba toda a 10 mm (6 y 4 de tela) desde 6 cm del piso y el zapato tapa la piel hasta 6 a 7.5 cm (hasta 9 o 10 con la
# lengüeta), con el cuero a 1.4 mm de la piel en el talón y en la lengüeta del actor alto: la media quedaba por fuera del
# zapato, como una polaina, y la lengüeta y las agujetas asomaban por ella a manchas (medido el 30 dic con las dos mallas).
MEDIA = 0.010                 # la cara de afuera de la media a lo largo de la espinilla
MEDIA_EN_LA_BOCA = 0.002      # y en la boca del zapato, donde entra: ahí va delgada
MEDIA_AFINA = 0.03            # en lo que adelgaza de una a otra, medido sobre la piel desde la boca
BAJO_EL_CUERO = 0.0015        # lo que queda entre la media y el cuero que la tapa
MEDIA_SE_HUNDE = 0.006        # lo más que se mete bajo la piel donde el cuero va pegado a ella (ahí la piel no se dibuja)
MEDIA_PRENDE = 0.015          # dentro del zapato, a esto de la boca la media ya se mueve con el zapato y no con la piel


def media(al_borde: float | None, bajo_el_cuero: float | None, cuero_de_afuera: float | None = None) -> float | None:
    """Dónde va la cara de afuera de la media en un punto de la piel de la pierna, en metros por fuera de la piel; None
    si ahí no se teje. `bajo_el_cuero`: si el zapato tapa ese punto, lo que hay de la piel a la primera pared de cuero
    (negativo si se mete en la piel), y `cuero_de_afuera`, a la última, la que se ve por fuera; None si no lo tapa.
    `al_borde`, para el punto que se ve: lo que hay de él al cuero más cercano; None si el zapato queda lejos o no hay.
    A la vista la media adelgaza hacia la boca. Tapada, va por debajo del cuero (`BAJO_EL_CUERO`), nunca más gruesa que en
    la boca, hasta abajo: cortada a 2 cm de la boca se le veía la orilla bajo la lengüeta a quien corre de puntas. Donde el
    cuero se mete en la piel más de lo que la media puede hundirse (la lengüeta del actor alto, gruesa, entra hasta 9 mm en
    su espinilla), va dentro del grueso del cuero, bajo su cara de afuera; si ni esa la tapa, la piel se sale entera del
    zapato (quien actúa la esconde) y ahí no se teje."""
    if bajo_el_cuero is None:
        if al_borde is None:
            return MEDIA
        return MEDIA_EN_LA_BOCA + (MEDIA - MEDIA_EN_LA_BOCA) * (1.0 - _suelta(al_borde, 0.0, MEDIA_AFINA))
    afuera = min(MEDIA_EN_LA_BOCA, bajo_el_cuero - BAJO_EL_CUERO)
    if afuera >= -MEDIA_SE_HUNDE:
        return afuera
    tapa = bajo_el_cuero if cuero_de_afuera is None else cuero_de_afuera
    return -MEDIA_SE_HUNDE if tapa - BAJO_EL_CUERO >= -MEDIA_SE_HUNDE else None


def prende(al_borde: float | None) -> float:
    """Cuánto se mueve con el zapato (1) y cuánto con la piel (0) un punto de la media que el zapato tapa. `al_borde`: lo
    que hay de él al punto de la media más cercano que se ve (None: no hay ninguno cerca). La piel de quien actúa se dobla
    con la espinilla y su zapato con el pie: con el pie de puntas la lengüeta se separa de la espinilla, y la media que
    iba ahí abajo, sobre la piel, se quedaba con la piel y enseñaba su orilla. En la boca sigue a la pierna; de
    `MEDIA_PRENDE` hacia adentro, al zapato."""
    return 1.0 if al_borde is None else 1.0 - _suelta(al_borde, 0.0, MEDIA_PRENDE)


def adentro(va: float) -> bool:
    """Si un punto de la media va del todo con el zapato (`prende` da 1: tapado y a `MEDIA_PRENDE` o más de la boca). Se
    mueve pegado al cuero que lo tapa: ni sale a la vista ni hace falta que el zapato lo empuje. Lo demás (lo que se ve
    y lo tapado junto a la boca) sigue en parte a la pierna, y con el tobillo muy doblado el cuello del zapato lo cruza."""
    return va >= 1.0


SOBRE_EL_CUERO = MEDIA_EN_LA_BOCA      # lo más que la media puede tapar del cuero: su propio grueso al entrar al zapato


def revisar_media(lecturas: list) -> tuple | None:
    """MEDIA_SOBRE_EL_ZAPATO: la media dibujada sobre el zapato. `lecturas`: `[(cuadro, lado, cuánto cuero queda debajo
    de la cara de afuera de la media, en metros de quien actúa)]`, de los puntos de la media que se ven (los mide
    `ropa_lab3d.media_sobre_el_zapato`). Devuelve `(lo peor, su cuadro, su lado, cuántos puntos se pasan)` si alguno tapa
    más que `SOBRE_EL_CUERO`; si no, None."""
    pasan = [x for x in lecturas if x[2] > SOBRE_EL_CUERO]
    if not pasan:
        return None
    cuadro, lado, cuanto = max(pasan, key=lambda x: x[2])
    return cuanto, cuadro, lado, len(pasan)


def del_otro_lado(hueso: str) -> str:
    """El hueso del otro lado del cuerpo (`.L` y `.R`): el zapato del actor alto es media malla con espejo."""
    for a, b in ((".L", ".R"), (".R", ".L")):
        if hueso.endswith(a):
            return hueso[:-len(a)] + b
    return hueso


def pesos_de_media(de_la_piel: dict, del_zapato: dict, cuanto: float) -> dict:
    """Los huesos con que se mueve un punto de la media, `{hueso: peso}` y sumando 1: los de la piel que cubre y los del
    cuero que lo tapa, mezclados por `cuanto` va con el zapato (`prende`). Si el cuero no trae huesos, los de la piel."""
    def a_uno(pesos: dict) -> dict:
        total = sum(w for w in pesos.values() if w > 0)
        return {h: w / total for h, w in pesos.items() if w > 0} if total > 0 else {}
    piel, cuero = a_uno(de_la_piel), a_uno(del_zapato)
    if not cuero or not piel:
        return piel or cuero
    k = min(1.0, max(0.0, cuanto))
    mezcla = {h: (1.0 - k) * piel.get(h, 0.0) + k * cuero.get(h, 0.0) for h in {*piel, *cuero}}
    return {h: w for h, w in mezcla.items() if w > 1e-9}


# ---------------------------------------------------------------- el piso bajo cada pie y las reglas que lo miden

SIN_PISO = ("agua",)          # lo que no sostiene un pie aunque sea grande y plano: el pie que patalea sale del agua y vuelve a entrar
PISO_MIDE = 6.0               # unidades del mundo, de lado: lo que mide por lo menos lo que cuenta como piso (2.7 m de verdad)
PISO_VE_ARRIBA = 0.9          # y lo que su cara ve hacia arriba donde lo pisan: una rampa empinada o una pared no son piso
HUNDIDO = 0.02                # alto del muñeco: lo más que su pie puede bajar del piso que se ve (PIE_BAJO_EL_PISO)
BAJO_EL_PISO = 0.006          # metros de quien actúa: lo más que su suela puede bajar del piso (ZAPATO_BAJO_EL_PISO)
EN_EL_AIRE = 0.008            # y lo más que puede quedar arriba con el pie en el piso (ZAPATO_EN_EL_AIRE)
TOCA = 0.006                  # alto del muñeco: su pie está en el piso si lo más bajo le queda a esto o menos (plano va a 0.004)


def es_piso(nombre: str, ancho: float, largo: float) -> bool:
    """¿Algo con ese nombre y de ese tamaño (unidades del mundo) puede ser el piso bajo un pie? Lo grande: la cancha, la
    pista, el piso de un cuarto, la nieve sobre el hielo. No el agua, ni una franja angosta pintada encima, ni lo que se
    carga. Que se vea en el render y que vea hacia arriba se mide con el objeto (`pies_lab3d.piso_bajo`)."""
    return not nombre.startswith(SIN_PISO) and min(ancho, largo) >= PISO_MIDE


def _lo_peor(lecturas: list, regla: str, tope: float) -> list:
    """De `[(cuadro, lado, cuánto)]`, el peor cuadro de cada pie que pasa de `tope`: `[(regla, cuadro, lado, cuánto)]`."""
    peor = {}
    for cuadro, lado, cuanto in lecturas:
        if cuanto > tope and (lado not in peor or cuanto > peor[lado][1]):
            peor[lado] = (cuadro, cuanto)
    return sorted(((regla, cuadro, lado, cuanto) for lado, (cuadro, cuanto) in peor.items()), key=lambda r: r[1])


def revisar_pies(lecturas: list) -> list:
    """PIE_BAJO_EL_PISO, con el muñeco: `lecturas` es `[(cuadro, lado, lo que su pie baja del piso que se ve, en altos
    suyos)]` (negativo: en el aire). Una jugada que entierra un pie, o algo grande y plano que no es el piso y quedó
    arriba de él, se ve aquí antes de que entre quien lo actúa."""
    return _lo_peor(lecturas, "PIE_BAJO_EL_PISO", HUNDIDO)


def revisar_suelas(lecturas: list) -> list:
    """ZAPATO_BAJO_EL_PISO y ZAPATO_EN_EL_AIRE, con la malla del zapato de quien actúa: `lecturas` es `[(cuadro, lado, lo
    que su suela baja del piso en metros suyos, ¿el muñeco tiene ese pie en el piso?)]`. Bajo el piso cuenta siempre; en
    el aire, solo si el pie del muñeco toca el piso (`TOCA`): plano, de puntas o ladeado. El que da el paso o brinca va en
    el aire porque así es la jugada."""
    bajo = _lo_peor([(c, lado, z) for c, lado, z, _ in lecturas], "ZAPATO_BAJO_EL_PISO", BAJO_EL_PISO)
    aire = _lo_peor([(c, lado, -z) for c, lado, z, en_el_piso in lecturas if en_el_piso], "ZAPATO_EN_EL_AIRE", EN_EL_AIRE)
    return bajo + aire


# Dónde queda cada quien, visto desde el torso del muñeco y en tamaños del personaje (+x a su izquierda, -y al frente, z
# sobre la raíz del muñeco): la punta de la barbilla, el hombro izquierdo y lo que miden brazo, antebrazo y mano (de la
# muñeca a los nudillos, y del hueso a la piel de la palma). Medido con los actores ya doblados sobre el muñeco con la
# talla de producción, el 28 y el 29 dic; `CUERPO` son las mismas ya en su talla del laboratorio.
MEDIDO = {
    None: {"barbilla": (0.0, -0.175, 0.64), "hombro": (0.22, 0.0, 0.47), "brazo": 0.28, "antebrazo": 0.29, "nudillo": 0.07, "palma": 0.02,
           "a_plomo": False, "cintura": (0.225, -0.045, 0.05)},
    "rain": {"barbilla": (0.004, -0.146, 0.567), "hombro": (0.126, 0.033, 0.403), "brazo": 0.229, "antebrazo": 0.238, "nudillo": 0.089, "palma": 0.0185,
             "a_plomo": True, "cintura": (0.249, -0.057, 0.06)},
    "snow": {"barbilla": (0.008, -0.178, 0.726), "hombro": (0.2145, 0.0075, 0.5613), "brazo": 0.293, "antebrazo": 0.26, "nudillo": 0.1165, "palma": 0.0242,
             "a_plomo": True, "cintura": (0.289, -0.08, 0.06)},
}       # a_plomo: quien actúa tiene cadera y short de verdad, y el brazo que cuelga no le baja inclinado hacia adentro como al
        # muñeco (`manos_lab3d.con_sus_hombros`); el muñeco solo se queda con su brazo como va, y lo que lleva, en su mano
        # cintura: dónde descansa su muñeca izquierda con el puño en la cintura, visto desde la cadera (la raíz del muñeco).
        # Medido el 29 dic con el short puesto (105): con el punto del muñeco, que les queda adentro, la mano de Snow
        # llegaba a 0.262 del centro y el vestir la sacaba a 0.289 (MANO_A_BRINCOS, 14 a 19 mm), y la de Rain, a 0.249
ALTO_MEDIDO = {None: 0.28, "rain": 0.34, "snow": 0.38}      # de la barbilla a la coronilla (con pelo), en tamaños del personaje

CUERPO = {quien: a_su_talla(m, talla(quien)) for quien, m in MEDIDO.items()}
ALTO_CABEZA = {quien: alto * talla(quien) for quien, alto in ALTO_MEDIDO.items()}
