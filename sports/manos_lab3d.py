"""La forma de las manos de los actores del laboratorio 3D (ver sports/lab3d.py).

Lista de SM del 28 dic: las manos se veían tiesas aunque sujetaran algo (7), con los dedos juntos y paralelos (8) y a la
misma distancia unos de otros (146), los puños como un bloque (9), el pulgar sin oponerse (145) y la mano del balón sin
envolverlo (133). `actor3d.Actor.MANOS` (producción) cierra las tres falanges de un dedo con el mismo ángulo y nunca abre
los dedos ni mueve el pulgar de su lado.

Aquí cada gesto dice, por dedo, cuánto se dobla en el nudillo, en la falange media y en la punta, y cuánto se abre hacia
el pulgar; y del pulgar, cuánto se opone a la palma, cuánto se separa de los dedos y cuánto cierra sus dos falanges.
`revisar` mide una forma con las reglas de abajo. Este archivo no usa Blender: lo leen las pruebas y el control.
Quien pone la forma en los huesos es `actuacion_lab3d._Mano.forma`.
"""
from __future__ import annotations

import math

DEDOS = ("Index", "Middle", "Ring", "Pinky")

MIN_ABANICO = 6.0            # grados que el índice se abre más que el meñique: con menos, los dedos van paralelos (8)
MIN_HUECO_DISTINTO = 1.5     # entre el hueco más grande y el más chico de los tres que hay entre los dedos (146)
MIN_FALANGES = 8.0           # entre la falange que más se dobla y la que menos, en un dedo doblado (7)
MIN_CASCADA = 8.0            # en la mano cerrada, lo que el último dedo cierra más que el primero (9)
MIN_PULGAR, MIN_PULGAR_CERRADA = 15.0, 30.0   # cuánto se opone el pulgar a la palma (145)
DOBLADO = 45.0               # un dedo cuenta como doblado desde esta suma de sus tres falanges
CERRADA = 180.0              # y la mano como cerrada cuando sus dedos doblados promedian esto

# gesto → dedo → (nudillo, falange media, punta, abre hacia el pulgar), en grados;
#         "Thumb" → (se opone a la palma, se separa de los dedos, cierra la falange media, cierra la punta)
FORMAS = {
    # la mano suelta: cada dedo un poco más cerrado que el anterior y el meñique hacia afuera
    "relajada": {"Index": (10, 24, 12, 5), "Middle": (16, 30, 15, 1), "Ring": (22, 36, 18, -4), "Pinky": (28, 42, 20, -11),
                 "Thumb": (18, 12, 8, 12)},
    # el índice derecho; los otros tres cerrados y el pulgar encima de ellos
    "senala": {"Index": (0, 4, 2, 4), "Middle": (80, 96, 62, 0), "Ring": (84, 100, 66, -2), "Pinky": (88, 102, 70, -5),
               "Thumb": (44, -14, 26, 44)},
    # «así de poquito»: la yema del índice casi toca la del pulgar y los otros tres se cierran, para que se vea la rendija
    "poquito": {"Index": (34, 46, 24, 7), "Middle": (72, 88, 54, 1), "Ring": (78, 94, 60, -2), "Pinky": (84, 100, 66, -6),
                "Thumb": (40, 8, 12, 10)},
    # el puño: los nudillos en escalera y el pulgar cruzado sobre el índice y el medio
    "puno": {"Index": (76, 98, 60, 4), "Middle": (80, 100, 64, 1), "Ring": (84, 102, 68, -1), "Pinky": (88, 104, 72, -5),
             "Thumb": (46, -16, 28, 48)},
    # la mano recogida, como quien lleva algo redondo
    "agarra": {"Index": (22, 34, 18, 9), "Middle": (26, 38, 20, 2), "Ring": (30, 42, 22, -6), "Pinky": (34, 46, 24, -15),
               "Thumb": (34, 24, 10, 16)},
    # palma arriba con una pelota encima: los dedos apenas hacen un cuenco, sin taparla
    "cuenco": {"Index": (18, 20, 10, 11), "Middle": (19, 24, 12, 2), "Ring": (23, 27, 14, -5), "Pinky": (28, 31, 16, -15),
               "Thumb": (24, 30, 8, 12)},
    # la orilla de algo plano (la medalla, la primera plana): los dedos por delante, casi derechos, y el pulgar por detrás
    "orilla": {"Index": (66, 14, 5, 8), "Middle": (68, 16, 6, 1), "Ring": (71, 18, 7, -4), "Pinky": (75, 22, 9, -10),
               "Thumb": (30, 8, 10, 14)},
    # cerrada sobre algo delgado (manubrio, mango de la raqueta): el pulgar da la vuelta por el otro lado
    "manubrio": {"Index": (54, 78, 44, 5), "Middle": (60, 82, 48, 1), "Ring": (66, 86, 50, -1), "Pinky": (72, 90, 54, -6),
                 "Thumb": (44, -4, 24, 38)},
    # abierta sobre un balón: cuánto cierra cada falange lo decide el balón (`_Mano.cerrar`); de aquí sale el abanico
    "balon": {"Index": (14, 22, 12, 13), "Middle": (16, 24, 13, 3), "Ring": (18, 26, 14, -8), "Pinky": (22, 30, 16, -20),
              "Thumb": (30, 32, 8, 14)},
}


def de_actor(tabla: dict) -> dict:
    """Una forma de `actor3d.Actor.MANOS` (un ángulo por dedo) escrita como las de aquí, para medirla igual."""
    out = {d: (float(tabla[d]),) * 3 + (0.0,) for d in DEDOS}
    out["Thumb"] = (0.0, 0.0, float(tabla["Thumb"]), float(tabla["Thumb"]))
    return out


def medir(forma: dict) -> dict:
    """Lo que las reglas miran de una forma (grados)."""
    abre = [forma[d][3] for d in DEDOS]
    huecos = [abre[i] - abre[i + 1] for i in range(3)]
    cierra = {d: sum(forma[d][:3]) for d in DEDOS}
    doblados = [d for d in DEDOS if cierra[d] >= DOBLADO]
    return {"abanico": abre[0] - abre[3], "huecos": max(huecos) - min(huecos),
            "falanges": min((max(forma[d][:3]) - min(forma[d][:3]) for d in doblados), default=0.0),
            "cascada": cierra[doblados[-1]] - cierra[doblados[0]] if len(doblados) > 1 else 0.0,
            "cerrada": len(doblados) >= 3 and sum(cierra[d] for d in doblados) / len(doblados) >= CERRADA,
            "pulgar": forma["Thumb"][0]}


def revisar(forma: dict) -> list:
    """[(regla, medida)] de lo que esa forma tiene de mano de maniquí; vacío si pasa."""
    m = medir(forma)
    mal = []
    if m["abanico"] < MIN_ABANICO:
        mal.append(("DEDOS_PARALELOS", m["abanico"]))
    if m["huecos"] < MIN_HUECO_DISTINTO:
        mal.append(("DEDOS_A_LA_MISMA_DISTANCIA", m["huecos"]))
    if m["falanges"] < MIN_FALANGES:
        mal.append(("MANO_TIESA", m["falanges"]))
    if m["cerrada"] and (m["cascada"] < MIN_CASCADA or m["falanges"] < MIN_FALANGES):
        mal.append(("PUNO_DE_BLOQUE", min(m["cascada"], m["falanges"])))
    if m["pulgar"] < (MIN_PULGAR_CERRADA if m["cerrada"] else MIN_PULGAR):
        mal.append(("PULGAR_SIN_OPOSICION", m["pulgar"]))
    return mal


def revisar_gesto(nombre: str) -> list:
    """Como `revisar`, por nombre: un gesto que solo exista en producción sale como MANO_SIN_FORMA."""
    return revisar(FORMAS[nombre]) if nombre in FORMAS else [("MANO_SIN_FORMA", nombre)]


# ---------------------------------------------------------------- la muñeca y el antebrazo
# Lista de SM del 28 dic: muñecas con ángulos excesivos (4), flexión rara al señalar (59), la de la raqueta desviada (93) y
# saltos de una posición a otra (147). El muñeco no tiene muñeca: su mano es la punta del antebrazo. Al doblarlo, la mano
# del actor copiaba ese giro aunque su antebrazo (más corto) apuntara a otro lado, y la mano que lleva algo copiaba el giro
# del objeto sin mirar al brazo. Aquí la mano se mide contra el brazo que la lleva, como se mueve una mano de verdad:
#   · el antebrazo gira sobre sí mismo (pronación y supinación), desde el pulgar hacia arriba con el codo doblado;
#   · la muñeca se dobla hacia la palma (flexión) o hacia el dorso (extensión) y se desvía hacia el pulgar (radial) o hacia
#     el meñique (cubital).
# Todo en grados y con vectores sueltos (tuplas): `antebrazo` va del codo a la muñeca, `brazo_alto` del hombro al codo,
# `dedos` de la muñeca a los nudillos y `palma` sale de la palma hacia lo que la mano agarra.

MUNECA = {"flexion": 55.0, "extension": 55.0, "radial": 20.0, "cubital": 32.0}      # más que esto se ve rota (4, 59, 93)
EMPUNA = {"flexion": 25.0, "extension": 50.0, "radial": 18.0, "cubital": 25.0}      # la mano que lleva una raqueta
COMODA = {"flexion": 28.0, "extension": 32.0, "radial": 10.0, "cubital": 18.0}      # la mano que no lleva nada
GIRO = {"pronacion": 80.0, "supinacion": 85.0}        # lo que gira el antebrazo hacia cada lado
MAX_SALTO_MUNECA = 28.0      # grados que puede cambiar el doblez de la muñeca de un cuadro al siguiente (147)
MAX_SALTO_GIRO = 55.0        # y el giro del antebrazo
ABRE_RAQUETA = 50.0          # del rumbo de la mano al mango: el aro sale del puño por el lado del pulgar
ABRE_MANGO = (ABRE_RAQUETA, 90.0)    # entre lo que un mango cruza la palma del puño que lo lleva: de como va la raqueta a
#                                      como va el manubrio (a escuadra de la mano)
CODO_RECTO = 0.2             # con el codo casi recto (seno de su ángulo) no se sabe hacia dónde gira el antebrazo
HOLGURA = 0.5                # grados que no cuentan: la mano que se deja justo en el tope se mide una pizca de más
PALMA = 0.86                 # de la muñeca al centro de la palma, en partes de lo que hay de la muñeca a los nudillos


def _punto(a, b) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cruz(a, b) -> tuple:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _mas(a, b, k: float = 1.0) -> tuple:
    return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])


def _largo(a) -> float:
    return math.sqrt(_punto(a, a))


def _uni(a) -> tuple:
    n = _largo(a)
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-12 else (0.0, 0.0, 0.0)


def _de_lado(a, eje) -> tuple:
    """`a` sin lo que tiene de `eje` (que mide 1), y de largo 1."""
    return _uni(_mas(a, eje, -_punto(a, eje)))


def _girar(v, eje, grados: float) -> tuple:
    """`v` girado alrededor de `eje` (de largo 1)."""
    c, s = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    k = _punto(eje, v) * (1 - c)
    x = _cruz(eje, v)
    return (v[0] * c + x[0] * s + eje[0] * k, v[1] * c + x[1] * s + eje[1] * k, v[2] * c + x[2] * s + eje[2] * k)


def _arco(desde, hacia, v) -> tuple:
    """`v` con el giro más corto que lleva `desde` a `hacia` (los dos de largo 1)."""
    eje = _cruz(desde, hacia)
    seno, coseno = _largo(eje), _punto(desde, hacia)
    if seno < 1e-9:
        if coseno > 0:
            return tuple(v)
        eje = _de_lado((1.0, 0.0, 0.0) if abs(desde[0]) < 0.9 else (0.0, 1.0, 0.0), desde)     # media vuelta: por cualquier lado
        return _girar(v, eje, 180.0)
    return _girar(v, _uni(eje), math.degrees(math.atan2(seno, coseno)))


def pulgar(dedos, palma, lado: str) -> tuple:
    """Hacia dónde queda el pulgar de la mano `lado` ("l" o "r")."""
    return _cruz(dedos, palma) if lado == "r" else _cruz(palma, dedos)


def empuna(hombro, centro, mango, lado: str, quien: dict, polo, r: float, voltea: float = 0.0, s: float = 1.0) -> dict:
    """El brazo de `quien` (`talla_lab3d.CUERPO`, en tallas `s`) que cierra la mano en el punto `centro` de un mango de radio `r`,
    que sale hacia `mango` por el lado de su pulgar, con el codo hacia `polo`: dónde quedan su codo, su muñeca, sus dedos y su
    palma, y lo que eso le pide a la muñeca (`flexion` y `desvio`), al antebrazo (`giro`) y al alcance (`falta`). `voltea`: los
    grados que el puño gira alrededor del mango, para que el antebrazo no se tuerza hasta su tope."""
    alto, bajo = s * quien["brazo"], s * quien["antebrazo"]
    ante = _mas(centro, hombro, -1.0)
    for _ in range(12):                                      # la mano sigue a su antebrazo y, al girar, mueve su muñeca
        cerrada = puno_en_mango(ante, mango, lado)
        dedos, palma = (_girar(cerrada[k], _uni(mango), voltea) for k in ("dedos", "palma"))
        muneca = muneca_de(centro, dedos, palma, s * PALMA * quien["nudillo"], s * quien["palma"], r)
        codo, llega, falta = codo_de(hombro, muneca, alto, bajo, polo)
        ante = _mas(llega, codo, -1.0)
    flexion, desvio = doblez(ante, dedos, palma, lado)
    return {"hombro": hombro, "codo": codo, "muneca": muneca, "dedos": dedos, "palma": palma, "centro": centro, "polo": polo,
            "flexion": flexion, "desvio": desvio, "falta": falta, "giro": giro(_mas(codo, hombro, -1.0), ante, dedos, palma, lado)}


def doblez(antebrazo, dedos, palma, lado: str) -> tuple:
    """(flexión, desvío) de la muñeca: flexión hacia la palma (negativa: extensión, hacia el dorso) y desvío hacia el pulgar
    (negativo: hacia el meñique). La suma de las dos, como vector, es el ángulo entre el antebrazo y la mano."""
    a, d = _uni(antebrazo), _uni(dedos)
    p = _de_lado(palma, d)
    t = pulgar(d, p, lado)
    hacia_palma, hacia_pulgar = -_punto(a, p), -_punto(a, t)
    de_lado = math.hypot(hacia_palma, hacia_pulgar)
    doblado = math.degrees(math.atan2(de_lado, _punto(a, d)))
    if de_lado < 1e-9:
        return (doblado, 0.0)
    return (doblado * hacia_palma / de_lado, doblado * hacia_pulgar / de_lado)


def _topes(flexion: float, desvio: float, topes: dict) -> tuple:
    return (topes["flexion"] if flexion >= 0 else topes["extension"], topes["radial"] if desvio >= 0 else topes["cubital"])


def sobra(flexion: float, desvio: float, topes: dict = MUNECA) -> float:
    """Los grados que la muñeca pasa de lo que puede (0 si no pasa). Doblarse y desviarse a la vez cuenta junto."""
    tf, td = _topes(flexion, desvio, topes)
    r = math.hypot(flexion / tf, desvio / td)
    return 0.0 if r <= 1 + 1e-9 else math.hypot(flexion, desvio) * (1 - 1 / r)


def limitar(flexion: float, desvio: float, topes: dict = COMODA) -> tuple:
    """El doblez más cercano que la muñeca sí puede, sin cambiarle el rumbo. Lo que ya cabía no se toca."""
    tf, td = _topes(flexion, desvio, topes)
    r = math.hypot(flexion / tf, desvio / td)
    return (flexion, desvio) if r <= 1 else (flexion / r, desvio / r)


def giro(brazo_alto, antebrazo, dedos, palma, lado: str) -> float | None:
    """Cuánto gira el antebrazo sobre sí mismo: 0 con el pulgar hacia el hombro (la palma viendo hacia adentro), positivo
    al voltear la palma hacia arriba (supinación) y negativo hacia abajo (pronación). None con el codo casi recto."""
    u, b, d = _uni(brazo_alto), _uni(antebrazo), _uni(dedos)
    bisagra = _cruz(u, b)                                    # el eje del codo
    if _largo(bisagra) < CODO_RECTO:
        return None
    bisagra = _uni(bisagra)
    neutra = (-bisagra[0], -bisagra[1], -bisagra[2]) if lado == "r" else bisagra     # la palma con el antebrazo sin girar
    p = _de_lado(_arco(d, b, _de_lado(palma, d)), b)         # la palma con la muñeca derecha
    alfa = math.degrees(math.atan2(_punto(b, _cruz(neutra, p)), _punto(neutra, p)))
    return alfa if lado == "r" else -alfa


def _limitar_giro(grados: float, giros: dict) -> float:
    """El giro del antebrazo más cercano que sí puede; el que está justo al revés se va al tope que le queda más cerca."""
    medio = (giros["supinacion"] - giros["pronacion"]) / 2
    g = (grados - medio + 180.0) % 360.0 - 180.0 + medio
    return max(-giros["pronacion"], min(giros["supinacion"], g))


def sobra_giro(grados: float, giros: dict = GIRO) -> float:
    """Los grados que el antebrazo gira de más (0 si no pasa)."""
    medio = (giros["supinacion"] - giros["pronacion"]) / 2
    g = (grados - medio + 180.0) % 360.0 - 180.0 + medio
    return max(0.0, g - giros["supinacion"], -giros["pronacion"] - g)


def mano_con(brazo_alto, antebrazo, lado: str, gira: float, flexion: float, desvio: float) -> tuple:
    """(dedos, palma) de la mano `lado` en ese brazo, con el antebrazo girado `gira` y la muñeca doblada (flexión, desvío).
    Necesita el codo doblado. Es la cuenta al revés de `giro` y `doblez`."""
    u, b = _uni(brazo_alto), _uni(antebrazo)
    bisagra = _uni(_cruz(u, b))
    neutra = (-bisagra[0], -bisagra[1], -bisagra[2]) if lado == "r" else bisagra
    p = _girar(neutra, b, gira if lado == "r" else -gira)
    return _doblar(b, b, p, lado, flexion, desvio)


def _doblar(b, d, p, lado: str, flexion: float, desvio: float) -> tuple:
    """La mano (d, p) girada lo menos posible para que su muñeca quede con ese doblez respecto al antebrazo `b`."""
    doblado = math.hypot(flexion, desvio)
    if doblado < 1e-9:
        return _arco(d, b, d), _arco(d, b, p)
    t = pulgar(d, p, lado)
    seno, coseno = math.sin(math.radians(doblado)), math.cos(math.radians(doblado))
    v = _mas(_mas((d[0] * coseno, d[1] * coseno, d[2] * coseno), p, -seno * flexion / doblado), t, -seno * desvio / doblado)
    return _uni(_arco(v, b, d)), _uni(_arco(v, b, p))       # donde la mano veía al antebrazo con ese doblez, ahí queda el antebrazo


def acomodar(brazo_alto, antebrazo, dedos, palma, lado: str, topes: dict = MUNECA, giros: dict = GIRO) -> dict:
    """La mano más cercana a la que se pide (`dedos`, `palma`) que ese brazo sí puede poner: la muñeca dentro de `topes`
    y el antebrazo dentro de `giros`. Regresa la mano que queda, sus medidas y cuántos grados hubo que moverla."""
    u, b, d0 = _uni(brazo_alto), _uni(antebrazo), _uni(dedos)
    p0 = _de_lado(palma, d0)
    d, p = d0, p0
    flexion, desvio = doblez(b, d, p, lado)
    if sobra(flexion, desvio, topes) > 0:
        flexion, desvio = limitar(flexion, desvio, topes)
        d, p = _doblar(b, d, p, lado, flexion, desvio)
        p = _de_lado(p, d)
    gira = giro(u, b, d, p, lado)
    if gira is not None:
        puede = _limitar_giro(gira, giros)
        if abs(puede - gira) > 1e-9:
            codo = _largo(_cruz(u, b))                       # cerca del codo recto la corrección entra poco a poco
            peso = min(1.0, (codo - CODO_RECTO) / CODO_RECTO)
            peso = peso * peso * (3 - 2 * peso)
            cuanto = (puede - gira) * peso * (1 if lado == "r" else -1)
            d, p = _uni(_girar(d, b, cuanto)), _uni(_girar(p, b, cuanto))
            gira = giro(u, b, d, p, lado)
    return {"dedos": d, "palma": p, "flexion": flexion, "desvio": desvio, "giro": gira, "movio": _entre_manos(d0, p0, d, p, lado)}


def _entre_manos(d0, p0, d1, p1, lado: str) -> float:
    """Los grados que hay que girar una mano para dejarla como la otra."""
    traza = _punto(d0, d1) + _punto(p0, p1) + _punto(pulgar(d0, p0, lado), pulgar(d1, p1, lado))
    return math.degrees(math.acos(max(-1.0, min(1.0, (traza - 1) / 2))))


def _sobre_la_palma(b, d, p, lado: str, topes: dict) -> tuple:
    """El rumbo de la mano girado sobre su palma (la palma sigue viendo a donde veía) lo menos posible para que la muñeca
    quepa en `topes`; si ni con la mano en línea con el antebrazo cabe, se queda en línea."""
    if sobra(*doblez(b, d, p, lado), topes) == 0:
        return d
    en_palma = _mas(b, p, -_punto(b, p))                     # el antebrazo acostado sobre la palma
    if _largo(en_palma) < 0.05:                              # el antebrazo sale derecho de la palma: no hay hacia dónde girar
        return d
    en_palma = _uni(en_palma)
    todo = math.degrees(math.atan2(_punto(p, _cruz(d, en_palma)), _punto(d, en_palma)))
    if sobra(*doblez(b, en_palma, p, lado), topes) > 0:
        return en_palma
    no, si = 0.0, 1.0
    for _ in range(24):
        medio = (no + si) / 2
        if sobra(*doblez(b, _girar(d, p, todo * medio), p, lado), topes) > 0:
            no = medio
        else:
            si = medio
    return _uni(_girar(d, p, todo * si))


def empunar(brazo_alto, antebrazo, cara, alza, lado: str = "r") -> dict:
    """La raqueta en la mano `lado` de ese brazo. La jugada pide que las cuerdas vean hacia `cara` (del lado de la palma)
    y que el aro suba hacia `alza`; la raqueta va fija en el puño (el mango a `ABRE_RAQUETA` grados del rumbo de la mano,
    con el aro del lado del pulgar) y la mano llega hasta donde la muñeca y el antebrazo pueden: si no alcanza, ceden las
    cuerdas, no la muñeca (93). Regresa `mango` (hacia el aro), `cara` (hacia donde quedan viendo las cuerdas), la mano
    (`dedos`, `palma`), sus medidas (`flexion`, `desvio`, `giro`) y `cede` (grados que la raqueta quedó de lo pedido)."""
    n = _uni(cara)
    sube = _mas(alza, n, -_punto(alza, n))
    if _largo(sube) < 1e-6:                                  # piden el aro justo hacia donde ven las cuerdas: sigue al brazo
        sube = _mas(antebrazo, n, -_punto(antebrazo, n))
    if _largo(sube) < 1e-6:
        sube = _cruz(n, (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0))
    sube = _uni(sube)
    signo = 1 if lado == "r" else -1
    pide = _girar(sube, n, signo * ABRE_RAQUETA)             # el rumbo de la mano que dejaría la raqueta justo así
    cabe = _sobre_la_palma(_uni(antebrazo), pide, n, lado, EMPUNA)       # primero cede el aro: las cuerdas siguen viendo igual
    mano = acomodar(brazo_alto, antebrazo, cabe, n, lado, EMPUNA, GIRO)
    mano["movio"] = _entre_manos(pide, n, mano["dedos"], mano["palma"], lado)
    mango, _ = raqueta_de(mano["dedos"], mano["palma"], lado)
    return {"mango": mango, "cara": mano["palma"], "dedos": mano["dedos"], "palma": mano["palma"], "flexion": mano["flexion"],
            "desvio": mano["desvio"], "giro": mano["giro"], "cede": mano["movio"]}


def mango_de(dedos, palma, lado: str, abre: float) -> tuple:
    """Hacia dónde sale, por el lado del pulgar, el mango que esa mano lleva en el puño, cruzando su palma a `abre` grados
    del rumbo de la mano."""
    return _uni(_girar(_uni(dedos), _uni(palma), (-1 if lado == "r" else 1) * abre))


def raqueta_de(dedos, palma, lado: str = "r") -> tuple:
    """(hacia dónde va el aro, hacia dónde ven las cuerdas) de la raqueta que lleva esa mano."""
    return mango_de(dedos, palma, lado, ABRE_RAQUETA), _uni(palma)


def puno_en_mango(antebrazo, mango, lado: str, abre: tuple = ABRE_MANGO) -> dict:
    """El puño que ese `antebrazo` (del codo a la muñeca) cierra sobre un mango que sale hacia `mango` por el lado de su
    pulgar (el barril del bate): el que le queda más cerca. El mango va acostado en la palma y la cruza a `abre` grados del
    rumbo de la mano; mientras cabe en lo que da un puño (`ABRE_MANGO`), la mano sigue derecho a su antebrazo, y cuando no,
    la muñeca solo se desvía hacia un lado (`desvio`: hacia el pulgar, positivo), sin doblarse hacia la palma ni hacia el
    dorso. Es la cuenta al revés de `mango_de`. Las manos del bateador iban abiertas y el bate les pasaba por la muñeca
    (visto de cerca el 29 dic); un bate es redondo, así que cada puño lo toma por el lado que le queda a su brazo."""
    a, e = _uni(antebrazo), _uni(mango)
    entre = math.degrees(math.acos(max(-1.0, min(1.0, _punto(a, e)))))
    de_lado = _mas(a, e, -_punto(a, e))
    if _largo(de_lado) < 1e-6:                               # el antebrazo en línea con el mango: cualquier lado sirve
        de_lado = _cruz(e, (1.0, 0.0, 0.0) if abs(e[0]) < 0.9 else (0.0, 1.0, 0.0))
    de_lado = _uni(de_lado)
    cruza = max(abre[0], min(abre[1], entre))
    c, s = math.cos(math.radians(cruza)), math.sin(math.radians(cruza))
    dedos = _uni(_mas((e[0] * c, e[1] * c, e[2] * c), de_lado, s))
    al_pulgar = _uni(_mas(e, dedos, -c))
    palma = _cruz(al_pulgar, dedos) if lado == "r" else _cruz(dedos, al_pulgar)
    return {"dedos": dedos, "palma": _uni(palma), "abre": cruza, "desvio": entre - cruza}


def dedos_en_raqueta(lado: str = "r") -> tuple:
    """El rumbo de la mano visto desde la raqueta (su +z va al aro y sus cuerdas ven a -y): siempre el mismo, porque la
    raqueta no se mueve dentro del puño."""
    a = math.radians(ABRE_RAQUETA)
    return ((-1 if lado == "r" else 1) * math.sin(a), 0.0, math.cos(a))


def hondo_en_tronco(punto, tronco: dict) -> float:
    """Cuánto entra `punto` (visto desde el torso del muñeco, en tamaños del personaje) en su tronco; negativo: lo que le
    falta para tocarlo. `tronco` = {"z": (de, a), "radio": (abajo, arriba), "ancho", "fondo"}: una cápsula más ancha que
    honda que ensancha hacia arriba, la que arma `personaje3d` y la que mide el control (BRAZO_ATRAVIESA_CUERPO)."""
    z0, z1 = tronco["z"]
    z = min(max(punto[2], z0), z1)
    radio = tronco["radio"][0] + (tronco["radio"][1] - tronco["radio"][0]) * (z - z0) / (z1 - z0)
    return radio - math.sqrt((punto[0] / tronco["ancho"]) ** 2 + (punto[1] / tronco["fondo"]) ** 2 + (punto[2] - z) ** 2)


def brazo_con(hombro, brazo_alto, antebrazo, l_alto: float, l_ante: float) -> tuple:
    """La muñeca de un brazo que sale de `hombro` con esos rumbos y esas medidas. Dos cuerpos de distinto tamaño que ponen el
    brazo con los mismos rumbos tienen el codo y la muñeca doblados igual: es lo que el actor le copia al muñeco cuando lleva
    algo en la mano (su brazo mide distinto: si copiara dónde va la mano, la muñeca se le doblaba; medido el 29 dic)."""
    return _mas(_mas(hombro, _uni(brazo_alto), l_alto), _uni(antebrazo), l_ante)


def rumbos_del_brazo(puestos, cuadro: int, hombro, codo, mano) -> tuple:
    """(rumbo del brazo alto, rumbo del antebrazo) contra los que se mide la muñeca de la mano que lleva algo: los rumbos con
    que se puso en ese cuadro (`puestos`: los `brazos` de su agarre) y, si no los hay, los del brazo del muñeco (`hombro`,
    `codo`, `mano`). Quien actúa lleva lo suyo con su brazo, que cuelga a plomo y más abierto que el del muñeco
    (`con_sus_hombros`): medida contra el antebrazo del muñeco, la muñeca que lleva la raqueta se leía 12 grados más
    doblada de lo que va (MUNECA_DESVIADA falso en el peloteo de 119, control del 30 dic)."""
    suyos = (puestos or {}).get(cuadro)
    if suyos:
        return tuple(suyos[0]), tuple(suyos[1])
    return _mas(codo, hombro, -1.0), _mas(mano, codo, -1.0)


def llevado(muneca, dedos, palma, largo: float, grueso: float, r: float) -> tuple:
    """El centro de lo que esa mano lleva en el puño (un mango de radio `r`): por delante de la palma, a `largo` de la
    muñeca a lo largo de la mano; `grueso` es lo que hay del hueso a la piel de la palma."""
    return _mas(_mas(muneca, _uni(dedos), largo), _uni(palma), grueso + r)


def muneca_de(centro, dedos, palma, largo: float, grueso: float, r: float) -> tuple:
    """Al revés que `llevado`: dónde va la muñeca de la mano que agarra así algo que está en `centro`."""
    return _mas(_mas(centro, _uni(dedos), -largo), _uni(palma), -(grueso + r))


# ---------------------------------------------------------------- el balón en las dos manos (lista del 28 dic, 147)

SOSTIENE = {"flexion": 20.0, "extension": 45.0, "radial": 15.0, "cubital": 25.0}    # la mano que sostiene un balón con la palma
ALCANCE = 0.985              # lo más que se estira un brazo, en partes de su largo (el muñeco de producción no pasa de ahí)
# el tronco del muñeco de producción (la cápsula de `personaje3d`), visto desde su torso y en tamaños del personaje, y lo
# que el eje del antebrazo se deja libre de él: su malla mide 0.044 de radio y el control avisa cuando entra 0.045
# (BRAZO_ATRAVIESA_CUERPO); así entra, lo más, 0.014. Lo usan el balón a dos manos y la raqueta (tenis_lab3d)
TRONCO = {"z": (0.12, 0.39), "radio": (0.14, 0.158), "ancho": 1.2, "fondo": 0.82}
LIBRE = 0.03


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


LEJOS_DEL_HOMBRO = 0.24         # lo menos que la mano que sube una raqueta pasa de su hombro (el codo, a unos 50 grados)


def rodea_el_hombro(mano, hombro, lado: str) -> tuple:
    """La mano que sube algo de la cintura a atrás de la cabeza, por fuera de su hombro y no a través de él: cuando queda a
    menos de `LEJOS_DEL_HOMBRO` se corre hacia su lado y un poco al frente lo justo para salir. Más lejos no se toca."""
    v = _mas(mano, hombro, -1.0)
    cerca = LEJOS_DEL_HOMBRO ** 2 - _punto(v, v)
    if cerca <= 0.0:
        return tuple(mano)
    afuera = _uni((1.0 if lado == "l" else -1.0, -0.45, 0.0))
    b = _punto(v, afuera)
    return _mas(mano, afuera, math.sqrt(b * b + cerca) - b)


def _por(rota, v) -> tuple:
    """`v` con el giro `rota` (sus tres filas)."""
    return (_punto(rota[0], v), _punto(rota[1], v), _punto(rota[2], v))


def codo_de(hombro, muneca, l_alto: float, l_ante: float, polo, alcance: float = ALCANCE) -> tuple:
    """(codo, muñeca a la que sí llega, lo que le faltó) del brazo que sale de `hombro` hacia `muneca` con el codo del lado
    de `polo`. Es la cuenta de `personaje3d._brazo_hacia` y de `actuacion_lab3d._brazo`, sin Blender: con ella se sabe desde
    el diseño cómo va a quedar el brazo de quien actúa."""
    linea = _mas(muneca, hombro, -1.0)
    lejos = _largo(linea)
    largo = max(abs(l_alto - l_ante) + 1e-4, min(lejos, (l_alto + l_ante) * alcance))
    n = _uni(linea)
    m = _mas(polo, n, -_punto(polo, n))
    m = _uni(m) if _largo(m) > 1e-4 else _de_lado((1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0), n)
    ca = (l_alto * l_alto + largo * largo - l_ante * l_ante) / (2 * l_alto * largo)
    codo = _mas(_mas(hombro, n, l_alto * ca), m, l_alto * math.sqrt(max(0.0, 1 - ca * ca)))
    return codo, _mas(hombro, n, largo), max(0.0, lejos - largo)


GIRO_AL_TOCAR = 5.0          # grados que el antebrazo se queda antes de su tope cuando la mano toca algo (medido, llega justo)


def tocar(hombro, l_alto: float, l_ante: float, polo, punto, dedos, palma, toca, lado: str, topes: dict = COMODA,
          giros: dict | None = None, alcance: float = 0.998) -> dict:
    """La mano `lado` que toca `punto` con un punto suyo, `toca` (desde la muñeca: lo que hay a lo largo de la mano, hacia
    la palma y a lo ancho), lo más parecida a la que se pide (`dedos`, `palma`) que ese brazo sí puede poner: la muñeca
    dentro de `topes` y el antebrazo dentro de `giros`. Al girar la mano sobre lo que toca cambia dónde va su muñeca, y con
    eso el antebrazo: se repite hasta que ya no se mueve. Regresa la `muneca`, el `codo`, la mano (`dedos`, `palma`), lo
    que miden (`flexion`, `desvio`, `giro`), cuántos grados se `movio` de lo pedido y lo que le `falta` al brazo.
    Pensando, el puño debajo de la barbilla y la otra mano debajo de ese codo iban con un giro fijo, el mismo para todos:
    al actor alto el antebrazo izquierdo le giraba 105 grados de los 85 que puede (medido el 29 dic)."""
    if giros is None:
        giros = {"pronacion": GIRO["pronacion"] - GIRO_AL_TOCAR, "supinacion": GIRO["supinacion"] - GIRO_AL_TOCAR}
    d0 = _uni(dedos)
    p0 = _de_lado(palma, d0)

    def brazo_con_mano(d, p):
        c = _cruz(d, p)
        muneca = tuple(punto[i] - d[i] * toca[0] - p[i] * toca[1] - c[i] * toca[2] for i in range(3))
        codo, llega, falta = codo_de(hombro, muneca, l_alto, l_ante, polo, alcance)
        return muneca, codo, _mas(codo, hombro, -1.0), _mas(llega, codo, -1.0), falta
    d, p = d0, p0
    for _ in range(12):
        _, _, alto, bajo, _ = brazo_con_mano(d, p)
        cabe = acomodar(alto, bajo, d0, p0, lado, topes, giros)
        cambia = _entre_manos(d, p, cabe["dedos"], cabe["palma"], lado)
        d, p = cabe["dedos"], _de_lado(cabe["palma"], cabe["dedos"])
        if cambia < 0.01:
            break
    muneca, codo, alto, bajo, falta = brazo_con_mano(d, p)
    flexion, desvio = doblez(bajo, d, p, lado)
    return {"muneca": muneca, "codo": codo, "dedos": d, "palma": p, "flexion": flexion, "desvio": desvio,
            "giro": giro(alto, bajo, d, p, lado), "movio": _entre_manos(d0, p0, d, p, lado), "falta": falta}


def soltando(f: int, hasta: int, dura: int) -> float:
    """Cuánto queda de una pose que se sostuvo hasta el cuadro `hasta` y se suelta en los `dura` cuadros que siguen: 1
    mientras se sostiene, 0 ya suelta y, entre uno y otro, baja sin escalón. Depende solo del cuadro: el video se arma en
    pedazos que no se ven entre sí (graficos.TROZO_3D)."""
    if f <= hasta:
        return 1.0
    if dura <= 0 or f >= hasta + dura:
        return 0.0
    return 1.0 - _suave((f - hasta) / dura)


def mano_en_balon(lado: str, baja: float, sube: float) -> tuple:
    """(palma, dedos) de la mano `lado` sobre un balón, vistos desde su centro (+x a la izquierda de quien lo sostiene, -y al
    frente): la palma en su costado, `baja` grados abajo del ecuador (lo acuna), y los dedos hacia el frente, levantados
    `sube` grados. `palma` dice hacia dónde queda la palma desde el centro del balón."""
    sx = 1.0 if lado == "l" else -1.0
    b, a = math.radians(baja), math.radians(sube)
    arriba = (sx * math.sin(b), 0.0, math.cos(b))
    return (sx * math.cos(b), 0.0, -math.sin(b)), (arriba[0] * math.sin(a), -math.cos(a), arriba[2] * math.sin(a))


AL_PECHO = 0.22                 # del eje del cuerpo a la cara de atrás del balón que alguien enseña, en tamaños del personaje
OFRECIDO = 0.07                 # y lo que lo adelanta al ofrecerlo: con los dos, el brazo llega a donde llegaba (0.14 y 0.15)
DESPEGADO = 0.08                # lo menos que ese balón se separa del pecho (8 cm de una persona): más cerca, de frente se
                                # veía recargado en la camiseta, y ni la tocaba (lista del 28 dic, 148)
LEJOS_DE_LA_ROPA = 0.05         # y lo menos que queda de la ropa de quien lo actúa, en metros suyos (BALON_PEGADO_A_LA_ROPA)
OFRECE = (0.9, 3.3)             # los segundos en que empieza a ofrecerlo a la cámara
LO_ADELANTA = (0.45, 0.95, 0.55)    # lo que tarda en adelantarlo, cuándo empieza a regresarlo y lo que tarda en regresarlo
MIRA_ANTES = 0.12               # la mirada sale antes que las manos: deja el balón, y vuelve a él, esto antes de que se mueva
DESPEDIDA = 1.0                 # el último segundo de la escena ve a la cámara
MIRADA_CORTA = 1.2              # de que baja la mirada al balón a que la sube, lo menos: más corta es un cabeceo
SUBE_LA_MIRADA = 0.45           # lo que tarda en subirla para despedirse


def ofrece_el_balon(t: float) -> float:
    """Cuánto ofrece a la cámara el balón que enseña con las dos manos (de 0 a 1) a los `t` segundos: lo adelanta y lo
    regresa, dos veces (`OFRECE`, `LO_ADELANTA`)."""
    sale, vuelve, regresa = LO_ADELANTA
    return sum(_suave((t - t0) / sale) * (1 - _suave((t - t0 - vuelve) / regresa)) for t0 in OFRECE)


def se_despide(dura: float) -> float:
    """El segundo en que quien enseña un balón deja de mirarlo para despedirse viendo a la cámara, en una escena que dura
    `dura`: `DESPEDIDA` antes de que acabe. Si para entonces llevaría menos de `MIRADA_CORTA` de haber bajado la mirada
    después de ofrecerlo, ya no la baja (sería un cabeceo): se despide desde antes de bajarla."""
    desde = dura - DESPEDIDA
    for t0 in OFRECE:
        baja = t0 + LO_ADELANTA[1] - MIRA_ANTES      # cuando la mirada regresa al balón después de ofrecerlo
        if baja - SUBE_LA_MIRADA <= desde < baja + MIRADA_CORTA:
            return baja - SUBE_LA_MIRADA
    return desde


def ve_el_balon(t: float, dura: float) -> float:
    """Cuánto mira el balón que enseña (de 0 a 1) a los `t` segundos de una escena que dura `dura`: lo mira mientras lo
    tiene junto al pecho y lo gira; ve a la cámara cuando se lo ofrece (la mirada sale `MIRA_ANTES` de que las manos se
    muevan) y al final, para despedirse (`se_despide`). Antes lo veía al empezar y, si la escena era larga, un momento a
    media escena: el resto del tiempo lo giraba viendo a la cámara (lista del 28 dic: 34 y 150)."""
    return (1.0 - ofrece_el_balon(t + MIRA_ANTES)) * (1.0 - _suave((t - se_despide(dura)) / SUBE_LA_MIRADA))


def balon_al_pecho(t: float, radio: float, dura: float) -> tuple:
    """(centro, giro) del balón que alguien enseña con las dos manos, a los `t` segundos de una escena que dura `dura`:
    visto desde su torso (+x a su izquierda, -y al frente, z sobre la cadera) y en tamaños del personaje. Va a la altura del
    pecho y despegado de él (`AL_PECHO`; `claro_al_pecho` nunca baja de `DESPEGADO`), lo ofrece a la cámara dos veces (lo
    adelanta `OFRECIDO` y lo regresa) y lo mece como un volante mientras lo mira (`ve_el_balon`); con la mirada en la cámara
    lo deja casi quieto, a tres décimas de lo que lo mece. El giro son sus tres filas."""
    ofrece = ofrece_el_balon(t)
    centro = (0.012 * math.sin(1.1 * t), -(AL_PECHO + radio) - OFRECIDO * ofrece - 0.008 * math.sin(1.7 * t),
              0.315 + 0.035 * ofrece + 0.01 * math.sin(2.2 * t))
    vivo = 0.3 + 0.7 * ve_el_balon(t, dura)
    mece, gira = 11 * vivo * math.sin(2.1 * t + 0.4), 8 * vivo * math.sin(1.5 * t)
    columnas = [_girar(_girar(e, (0.0, 0.0, 1.0), gira), (0.0, 1.0, 0.0), mece) for e in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))]
    return centro, tuple(tuple(columnas[j][i] for j in range(3)) for i in range(3))


def claro_al_pecho(centro, radio: float, tronco: dict | None = None) -> float:
    """Lo que separa del pecho al balón que se sostiene al frente (`centro` visto desde el torso, en tamaños del personaje):
    de su cara de atrás al frente del tronco (`TRONCO`), a la altura de su centro. Negativo: lo que entra."""
    tronco = tronco or TRONCO
    z0, z1 = tronco["z"]
    z = min(max(centro[2], z0), z1)
    grueso = tronco["radio"][0] + (tronco["radio"][1] - tronco["radio"][0]) * (z - z0) / (z1 - z0)
    return -centro[1] - radio - tronco["fondo"] * grueso


def pegado_al_pecho(lecturas: list) -> tuple | None:
    """Lo que mide BALON_PEGADO_AL_PECHO: de `lecturas` = [(cuadro, centro, radio)] del balón que alguien enseña con las dos
    manos (visto desde su torso, en tamaños del personaje), (lo que lo separa del pecho, cuadro) en el cuadro en que queda
    más cerca, si es menos de `DESPEGADO`. None si va despegado de principio a fin."""
    if not lecturas:
        return None
    claro, cuadro = min((claro_al_pecho(centro, radio), cuadro) for cuadro, centro, radio in lecturas)
    return (claro, cuadro) if claro < DESPEGADO else None


def al_sostener(quien: dict, lado: str, centro, rota, radio: float, mano, polo) -> dict:
    """Lo que le pide a `quien` (sus medidas, en tamaños del personaje) tener la mano `lado` sobre un balón de ese `radio`.
    `centro` y `rota` (el giro) del balón van vistos desde su torso; `mano` = (hacia dónde queda la palma, hacia dónde van
    los dedos), vistos desde el balón; el codo va del lado de `polo`. Regresa dónde quedan la `muneca` y el `codo`, la
    `flexion` y el `desvio` de la muñeca, el `giro` del antebrazo, lo que le `falta` al brazo para llegar y lo `hondo` que
    el eje del antebrazo entra al tronco (negativo: lo que le falta para tocarlo)."""
    sx = 1.0 if lado == "l" else -1.0
    u = _uni(_por(rota, mano[0]))
    d = _de_lado(_por(rota, mano[1]), u)
    palma = (-u[0], -u[1], -u[2])
    pide = muneca_de(centro, d, palma, PALMA * quien["nudillo"], quien["palma"], radio)
    hombro = (sx * quien["hombro"][0], quien["hombro"][1], quien["hombro"][2])
    codo, muneca, falta = codo_de(hombro, pide, quien["brazo"], quien["antebrazo"], polo)
    ante = _mas(muneca, codo, -1.0)
    flexion, desvio = doblez(ante, d, palma, lado)
    return {"muneca": pide, "codo": codo, "flexion": flexion, "desvio": desvio, "giro": giro(_mas(codo, hombro, -1.0), ante, d, palma, lado),
            "falta": falta, "hondo": max(hondo_en_tronco(_mas(codo, ante, k / 5), TRONCO) for k in range(6))}


BAJA = (0.0, 8.0, 16.0, 24.0)                   # la palma en el costado del balón: los grados abajo de su ecuador que se prueban
SUBE = (-10.0, 0.0, 10.0, 20.0, 30.0)           # y los dedos, levantados del frente
CODOS = ((0.45, 1.0, -0.6), (0.45, 0.6, -0.6), (0.75, 1.0, -1.0), (0.2, 0.25, -1.0), (0.75, 0.25, -0.6), (0.45, 0.0, -1.0))
ADELANTA = (0.0, 0.03, 0.06)                    # lo que el balón se aleja de más del pecho, en tamaños del personaje
GIRO_COMODO = 60.0                              # lo que el antebrazo gira sin esfuerzo mientras sostiene algo
ROZA = 0.01                                     # con su eje a menos de esto del tronco, el antebrazo ya lo toca


def _cuesta(m: dict, hombro_z: float) -> float:
    """Lo mal que queda un brazo al sostener (`al_sostener`), en grados: los que la muñeca y el antebrazo pasan de lo cómodo.
    Que la mano no llegue, que el antebrazo toque el tronco o que el codo suba hasta el hombro cuesta mucho más que eso;
    que el antebrazo pase cerca del tronco (a menos de `LIBRE`), un poco; y de dos que quedan igual, la muñeca menos doblada."""
    gira = abs(m["giro"]) - GIRO_COMODO if m["giro"] is not None else 0.0
    return (4.0 * (sobra(m["flexion"], m["desvio"], SOSTIENE) + max(0.0, gira)) + 2000.0 * m["falta"] + 2000.0 * max(0.0, m["hondo"] + ROZA)
            + 100.0 * max(0.0, m["hondo"] + LIBRE) + 100.0 * max(0.0, m["codo"][2] - hombro_z + 0.08)
            + 0.02 * math.hypot(m["flexion"], m["desvio"]))


def sostener_balon(quien: dict, pasos: list, radio: float) -> dict:
    """Cómo sostiene `quien` (sus medidas) un balón con las dos manos a lo largo de `pasos` = [(centro, giro)] del balón
    visto desde su torso: {"manos": {lado: (palma, dedos)}, "polos": {lado: hacia dónde va el codo}, "adelanta": lo que el
    balón se aleja del pecho}, lo mismo de principio a fin (las manos van pegadas al balón) y las dos manos iguales. De los
    agarres con la palma en el costado y los dedos al frente (`BAJA`, `SUBE`) y los codos hacia abajo y atrás (`CODOS`), el
    que menos le pide a la muñeca en su peor momento; quien tiene la mano y el antebrazo largos lo lleva un poco más lejos
    (`ADELANTA`), para que el antebrazo quepa entre el balón y su cuerpo.
    Antes era un solo agarre para todos, con los dedos hacia arriba y los codos abiertos: el antebrazo llegaba de lado y la
    muñeca se doblaba de 60 a 85 grados hacia el dorso (lista del 28 dic, 147)."""
    hombro_z = quien["hombro"][2]
    mejor = None
    for adelanta in ADELANTA:
        muestras = [((c[0], c[1] - adelanta, c[2]), rota) for c, rota in pasos[::2] + pasos[-1:]]
        for baja in BAJA:
            for sube in SUBE:
                manos = {lado: mano_en_balon(lado, baja, sube) for lado in "lr"}
                for polo in CODOS:
                    polos = {"l": polo, "r": (-polo[0], polo[1], polo[2])}
                    peor = 10.0 * adelanta                     # de dos que quedan igual, el que lo lleva más cerca
                    for centro, rota in muestras:
                        for lado in "lr":
                            peor = max(peor, 10.0 * adelanta + _cuesta(al_sostener(quien, lado, centro, rota, radio, manos[lado], polos[lado]), hombro_z))
                        if mejor is not None and peor >= mejor[0]:
                            break
                    if mejor is None or peor < mejor[0]:
                        mejor = (peor, manos, polos, adelanta)
    return {"manos": mejor[1], "polos": mejor[2], "adelanta": mejor[3]}


# ---------------------------------------------------------------- el balón bajo el brazo (lista del 28 dic, 59 y 4)
# Quien señala lleva su balón bajo el otro brazo, apoyado en la cadera. La mano iba siempre en el mismo lugar del balón, el
# que le queda al muñeco: a Rain, de brazo más corto y hombros angostos, le pedía doblar la muñeca 41 grados con el balón de
# básquetbol (MUNECA_DOBLADA en 139, control del 30 dic con la talla nueva de los actores) y de 34 a 36 con los otros dos.
AL_COSTADO = ((0.8, -0.3, 0.22), (0.1, -0.75, -0.6))        # la mano izquierda de siempre, vista desde el balón: la palma por fuera; los dedos, al frente y hacia abajo
CODOS_AL_COSTADO = ((0.9, 0.9, -0.1), (0.6, 1.0, -0.2), (0.3, 1.0, -0.3))      # el codo izquierdo: afuera y atrás, y cada vez más atrás
RODEA = (0.0, 15.0, 30.0, 45.0)                              # grados que la mano rodea el balón hacia atrás, a la misma altura
ANTEBRAZO = 0.02                                             # del eje del antebrazo a su piel, en tamaños del personaje


def balon_al_costado(lado: str, radio: float) -> tuple:
    """El centro del balón que se lleva bajo el brazo `lado`, visto desde el torso y en tamaños del personaje: a la altura
    de la cadera, un poco al frente y pegado al cuerpo (entra en el tronco del muñeco 3 centésimas de su radio)."""
    return ((1.0 if lado == "l" else -1.0) * (0.165 + radio * 0.97), -0.05, 0.11)


PEGADO_A_LA_CADERA = 0.003      # metros de quien actúa entre el balón que lleva bajo el brazo y su ropa
ARRIMA_LO_MAS = 0.09            # y lo más que se corre hacia él


def arrima(claro: float) -> float:
    """Cuánto se corre hacia el cuerpo el balón que se lleva bajo el brazo para que descanse en la cadera, si su ropa le
    queda a `claro` metros. Va donde cabe en el muñeco, y quien actúa es más angosto: con el hueco parecía colgado de la
    mano (lista del 28 dic, 132)."""
    return max(0.0, min(ARRIMA_LO_MAS, claro - PEGADO_A_LA_CADERA))


def mano_al_costado(lado: str, rodea: float) -> tuple:
    """(palma, dedos) de la mano `lado` sobre el balón que lleva bajo ese brazo, vistos desde el balón: la de siempre
    (`AL_COSTADO`), recorrida `rodea` grados hacia atrás alrededor del balón, sin subir ni bajar."""
    sx = 1.0 if lado == "l" else -1.0
    palma = _uni(AL_COSTADO[0])
    palma, dedos = (_girar(v, (0.0, 0.0, 1.0), rodea) for v in (palma, _de_lado(AL_COSTADO[1], palma)))
    return (sx * palma[0], palma[1], palma[2]), (sx * dedos[0], dedos[1], dedos[2])


def claro_del_antebrazo(centro, radio: float, codo, muneca) -> float:
    """Lo que el eje del antebrazo (del `codo` a la `muneca`) queda separado de la cáscara de un balón; negativo: lo que
    entra en él."""
    tramo = _mas(muneca, codo, -1.0)
    largo = _punto(tramo, tramo)
    t = 0.0 if largo < 1e-12 else max(0.0, min(1.0, _punto(_mas(centro, codo, -1.0), tramo) / largo))
    return _largo(_mas(_mas(codo, tramo, t), centro, -1.0)) - radio


def comodo_al_costado(m: dict, centro, radio: float) -> bool:
    """Si el brazo que quedó así (`al_sostener`) lleva el balón bajo el brazo sin esfuerzo: la muñeca dentro de lo que da
    al sostener (`SOSTIENE`), el antebrazo sin girar de más (`GIRO_COMODO`), la mano llega, y el antebrazo ni toca el
    tronco ni se mete en el balón."""
    return (sobra(m["flexion"], m["desvio"], SOSTIENE) == 0.0 and (m["giro"] is None or abs(m["giro"]) <= GIRO_COMODO)
            and m["falta"] == 0.0 and m["hondo"] <= -ROZA and claro_del_antebrazo(centro, radio, m["codo"], m["muneca"]) >= ANTEBRAZO)


def sostener_al_costado(quien: dict, lado: str, radio: float) -> dict:
    """Cómo lleva `quien` (sus medidas, en tamaños del personaje) un balón de ese `radio` bajo el brazo `lado`: {"mano":
    (palma, dedos), "polo": hacia dónde va el codo, "rodea": los grados que la mano rodea el balón hacia atrás}. Es el
    agarre de siempre si le queda cómodo (`comodo_al_costado`: así lo conservan el muñeco y el actor alto); si no, la mano
    rodea el balón hacia atrás lo menos que haga falta (`RODEA`), con el codo cada vez más atrás (`CODOS_AL_COSTADO`): a
    quien tiene el brazo corto, la mano le llega a donde le alcanza y el antebrazo le pasa por detrás del balón, como se
    lleva de verdad bajo el brazo. Se probó con la mano encima del balón (30 dic): la muñeca también queda derecha, pero
    se lee como una mano apoyada en un balón que flota. Si nada le queda cómodo, lo que menos le cuesta (`_cuesta`)."""
    sx = 1.0 if lado == "l" else -1.0
    centro = balon_al_costado(lado, radio)
    quieto = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    mejor = None
    for rodea in RODEA:
        mano = mano_al_costado(lado, rodea)
        for polo in CODOS_AL_COSTADO:
            asi = {"mano": mano, "polo": (sx * polo[0], polo[1], polo[2]), "rodea": rodea}
            m = al_sostener(quien, lado, centro, quieto, radio, mano, asi["polo"])
            if comodo_al_costado(m, centro, radio):
                return asi
            cuesta = _cuesta(m, quien["hombro"][2]) + 2000.0 * max(0.0, ANTEBRAZO - claro_del_antebrazo(centro, radio, m["codo"], m["muneca"]))
            if mejor is None or cuesta < mejor[0]:
                mejor = (cuesta, asi)
    return mejor[1]


def mano_en_barra(atras: float) -> tuple:
    """(palma, dedos) de una mano sobre un manubrio, vistos desde él (+x al frente, la barra a lo largo de y, z arriba): la
    palma encima, recorrida `atras` grados hacia quien maneja, y los dedos al frente (levantados eso mismo)."""
    a = math.radians(atras)
    return (-math.sin(a), 0.0, math.cos(a)), (math.cos(a), 0.0, math.sin(a))


ATRAS = (-20.0, -10.0, 0.0, 10.0, 20.0)         # la palma sobre el manubrio: lo que se prueba recorrida hacia quien maneja
CODOS_EN_BARRA = ((0.3, 0.3, -1.0), (0.42, 0.32, -0.88), (0.55, 0.35, -0.75), (0.68, 0.33, -0.62), (0.8, 0.3, -0.5), (1.0, 0.2, -0.3))
MARGEN_GIRO = 3.0                               # grados que el antebrazo se queda antes de su tope al empuñar


def en_la_barra(quien: dict, pasos: dict, radio: float) -> dict:
    """Cómo empuña `quien` (sus medidas) un manubrio con las dos manos: {"manos": {lado: (palma, dedos)}, "polos": {lado:
    hacia dónde va el codo}}, lo mismo de principio a fin y las dos manos iguales. `pasos` = {lado: [(centro, giro)]}: por
    dónde pasa el puño de cada lado, visto desde su torso, con los ejes del manubrio (`mano_en_barra`). El puño cerrado
    sobre un tubo no puede voltearse: con los codos abiertos la muñeca se va hacia el meñique, y con los codos metidos el
    antebrazo tiene que girar hasta su tope; se escoge el punto de en medio que a esa persona le cabe (`EMPUNA`, `GIRO`).
    Antes era un solo agarre, con los dedos levantados 25 grados: a quien actúa la muñeca le quedaba de 58 a 67 grados
    hacia el dorso (lista del 28 dic, 4; control del 29 dic)."""
    giros = {"pronacion": GIRO["pronacion"] - MARGEN_GIRO, "supinacion": GIRO["supinacion"] - MARGEN_GIRO}
    mejor = None
    for atras in ATRAS:
        mano = mano_en_barra(atras)
        for polo in CODOS_EN_BARRA:
            polos = {"l": polo, "r": (-polo[0], polo[1], polo[2])}
            peor = 0.0
            for lado in "lr":
                for centro, rota in pasos[lado]:
                    m = al_sostener(quien, lado, centro, rota, radio, mano, polos[lado])
                    gira = sobra_giro(m["giro"], giros) if m["giro"] is not None else 0.0
                    peor = max(peor, 4.0 * (sobra(m["flexion"], m["desvio"], EMPUNA) + gira) + 2000.0 * m["falta"]
                               + 0.02 * math.hypot(m["flexion"], m["desvio"]))
            if mejor is None or peor < mejor[0]:
                mejor = (peor, mano, polos)
    return {"manos": {"l": mejor[1], "r": mejor[1]}, "polos": mejor[2]}


# ---------------------------------------------------------------- lanzar (control del 29 dic; lista del 28 dic, 4 y 5)
CODO_CERRADO = 35.0          # grados entre el brazo alto y el antebrazo: un codo no se cierra más que esto


def curva(claves: list, t: float) -> list:
    """La curva suave que pasa por todas las `claves` [(t, v1, v2…)], donde cada v es un número o una tupla; fuera de ellas
    se queda en la primera o la última. Es la misma cuenta con la que producción mueve a sus muñecos
    (`personaje3d._curva`), aquí sin Blender para poder revisar un movimiento cuadro por cuadro en las pruebas."""
    def lista(v):
        return list(v) if isinstance(v, (tuple, list)) else [v]

    def como(v, modelo):
        return tuple(v) if isinstance(modelo, (tuple, list)) else v[0]

    if t <= claves[0][0]:
        return [como(lista(v), v) for v in claves[0][1:]]
    if t >= claves[-1][0]:
        return [como(lista(v), v) for v in claves[-1][1:]]
    i = max(k for k in range(len(claves) - 1) if claves[k][0] <= t)
    t0, t1 = claves[i][0], claves[i + 1][0]
    h = t1 - t0
    u = (t - t0) / h
    sale = []
    for n in range(1, len(claves[0])):
        a, b = lista(claves[i][n]), lista(claves[i + 1][n])
        if i > 0:
            m0 = [(y - x) / (t1 - claves[i - 1][0]) for x, y in zip(lista(claves[i - 1][n]), b)]
        else:
            m0 = [(y - x) / h for x, y in zip(a, b)]
        if i + 2 < len(claves):
            m1 = [(y - x) / (claves[i + 2][0] - t0) for x, y in zip(a, lista(claves[i + 2][n]))]
        else:
            m1 = [(y - x) / h for x, y in zip(a, b)]
        v = [a[k] * (2 * u ** 3 - 3 * u ** 2 + 1) + m0[k] * h * (u ** 3 - 2 * u ** 2 + u) + b[k] * (-2 * u ** 3 + 3 * u ** 2)
             + m1[k] * h * (u ** 3 - u ** 2) for k in range(len(a))]
        sale.append(como(v, claves[i][n]))
    return sale


def codo_abierto(hombro, mano, l_alto: float, l_ante: float) -> float:
    """Los grados que queda abierto el codo (180 con el brazo recto) cuando la mano está en ese punto."""
    d = min(_largo(_mas(mano, hombro, -1.0)), l_alto + l_ante)
    return math.degrees(math.acos(max(-1.0, min(1.0, (l_alto ** 2 + l_ante ** 2 - d ** 2) / (2 * l_alto * l_ante)))))


# la mano que lleva la pelota, en segundos respecto a la salida: (giro del antebrazo, flexión, desvío). En la espera va con
# la palma hacia abajo, sobre la pelota; al subirla junto a la cabeza la voltea hacia afuera; antes de soltar la muñeca se
# va hacia atrás, y suelta con la palma al frente
LANZA = [(-1.30, -55.0, 0.0, 0.0), (-0.80, -55.0, 0.0, 0.0), (-0.58, -65.0, -5.0, 0.0), (-0.40, -70.0, -15.0, -4.0),
         (-0.17, -30.0, -38.0, -4.0), (0.00, -5.0, 8.0, 3.0)]


def mano_al_lanzar(t: float) -> tuple:
    """(giro, flexión, desvío) de la mano que lanza, `t` segundos respecto a la salida, siempre dentro de lo que dan un
    antebrazo (`GIRO`) y una muñeca que lleva algo (`EMPUNA`). Antes la palma se orientaba con rumbos del mundo (al frente,
    hacia adentro) sin contar con el brazo: en la espera el antebrazo quedaba 56 grados más girado de lo que puede."""
    gira, flexion, desvio = curva(LANZA, t)
    return (_limitar_giro(gira, GIRO), *limitar(flexion, desvio, EMPUNA))


def revisar_munecas(serie: list, topes: dict = MUNECA, giros: dict = GIRO) -> list:
    """[(regla, cuadro, grados)] de una mano medida cuadro por cuadro: `serie` = [(cuadro, flexión, desvío[, giro])].
    MUNECA_DOBLADA y MUNECA_DESVIADA: pasa de lo que una muñeca puede (se avisa del peor cuadro, con lo que más pesa en
    él); ANTEBRAZO_TORCIDO: el antebrazo gira más de lo que puede; MUNECA_A_SALTOS: de un cuadro al siguiente cambia más
    de lo que una mano se mueve en ese tiempo (cuadros que no van seguidos no se comparan)."""
    out = []
    serie = sorted((m[0], m[1], m[2], m[3] if len(m) > 3 else None) for m in serie)
    peor = max(serie, key=lambda m: sobra(m[1], m[2], topes), default=None)
    if peor is not None and sobra(peor[1], peor[2], topes) > HOLGURA:
        tf, td = _topes(peor[1], peor[2], topes)
        regla = "MUNECA_DOBLADA" if abs(peor[1]) / tf >= abs(peor[2]) / td else "MUNECA_DESVIADA"
        out.append((regla, peor[0], round(sobra(peor[1], peor[2], topes), 1)))
    con_giro = [(sobra_giro(m[3], giros), m[0]) for m in serie if m[3] is not None]
    if con_giro and max(con_giro)[0] > HOLGURA:
        out.append(("ANTEBRAZO_TORCIDO", max(con_giro)[1], round(max(con_giro)[0], 1)))
    saltos = []
    for a, b in zip(serie, serie[1:]):
        if b[0] - a[0] != 1:
            continue
        dobla = math.hypot(b[1] - a[1], b[2] - a[2])
        gira = abs((b[3] - a[3] + 180.0) % 360.0 - 180.0) if a[3] is not None and b[3] is not None else 0.0
        if dobla > MAX_SALTO_MUNECA or gira > MAX_SALTO_GIRO:
            saltos.append((max(dobla / MAX_SALTO_MUNECA, gira / MAX_SALTO_GIRO), b[0], round(max(dobla, gira), 1)))
    if saltos:
        out.append(("MUNECA_A_SALTOS", max(saltos)[1], max(saltos)[2]))
    return out


# ---------------------------------------------------------------- la mano suelta junto a la ropa
# Lista del 28 dic, 114: «Las manos parecen incrustarse parcialmente en la zona superior del pantalón». El actor pone la
# muñeca donde la tiene el muñeco, que es más angosto y no lleva short con vuelo: la mano que cuelga quedaba metida en la
# tela. Todo en metros del actor.
ROPA_LIBRE = 0.005           # lo que la mano suelta se queda separada del pantalón y de la pierna: cerca, casi rozando
ROPA_HONDA = 0.004           # una mano metida más que esto en la tela o en la pierna es MANO_EN_LA_ROPA
ROPA_TOPE = 0.09             # lo más que se corre una muñeca para despegar la mano: no manda el brazo en cruz
ROPA_FRENA = 0.02            # la mano empieza a apartarse esto antes de llegar a ROPA_LIBRE de la tela, y frena poco a poco
ROPA_PASO = 0.01             # un quiebre mayor que esto, sumado por el vestir al camino de una mano de un cuadro al siguiente, es un brinco
QUIEBRE_DE_PASO = 0.5        # si además pasa de esta parte de lo que la mano viaja en esos cuadros: la que va aprisa dobla más sin que se note
QUIEBRE_DE_LA_JUGADA = 1.25  # y si su camino queda quebrando más que esto por lo que quiebra ahí, o en el cuadro de junto, el de la mano del muñeco
GRUESO_DE_DEDO = 0.008       # del hueso de un dedo a su piel, si no se pudo medir en el actor
FALDON = (0.05, 0.8)         # para medir, la tela sigue esto más allá de su orilla (metros del actor) y se cierra esto por metro


def frenada(pide: float, frena: float = ROPA_FRENA) -> float:
    """Lo que se corre la mano que va hacia la tela. `pide` es lo que habría que correrla para dejarla a ROPA_LIBRE más
    `frena`: si no pide nada no se corre; si ya va metida (pide el doble de `frena` o más) se corre lo de siempre,
    `pide − frena`, que la deja a ROPA_LIBRE; y entre uno y otro sale de cero poco a poco, sin escalón ni quiebre (nunca
    queda a menos de ROPA_LIBRE). Parada en seco al llegar a ROPA_LIBRE, la mano que se acerca a 13 mm por cuadro
    quebraba su camino 12 mm de un cuadro al siguiente (el peloteo de tenis, 119, 30 dic); así, a paso `v` el quiebre no
    pasa de v² / (2 · `frena`). Cada cuadro se resuelve solo: no mira a los de junto."""
    if pide <= 0.0:
        return 0.0
    if frena <= 0.0 or pide >= 2.0 * frena:
        return pide - max(frena, 0.0)
    return pide * pide / (4.0 * frena)


def faldon(orilla, base, sigue, largo: float = FALDON[0], cierra: float = FALDON[1]) -> tuple:
    """El punto que le sigue a `orilla` (un punto de la orilla de la tela) `largo` más allá, en el rumbo `sigue` (unitario:
    a lo largo de la pierna hacia abajo, o del tronco hacia arriba) y cerrándose `cierra` por cada metro hacia el eje que
    pasa por `base` con ese rumbo. Al medir, la tela no se acaba de golpe en su orilla: sin esto, un dedo que cruzaba la
    orilla del short hacia abajo dejaba de medirse contra la tela de un cuadro al siguiente, y la mano brincaba. Nunca
    cruza el eje."""
    r = [o - b for o, b in zip(orilla, base)]
    k = sum(x * s for x, s in zip(r, sigue))
    r = [x - k * s for x, s in zip(r, sigue)]                    # de la orilla al eje, sin lo que va a lo largo
    radio = math.sqrt(sum(x * x for x in r))
    mete = min(cierra * largo, 0.9 * radio)
    return tuple(o + s * largo - (x / radio * mete if radio > 1e-9 else 0.0) for o, s, x in zip(orilla, sigue, r))


def a_la_vista(cuadros: list, tomas: list | None) -> list:
    """De `cuadros`, los que caen en alguna de las `tomas` [(primer cuadro, último)] en que ese personaje sale a cuadro
    (`futbol_lab3d.tomas_de`); todos si no tiene tomas (None): sale siempre. Las reglas que miden las manos al final del
    vestir solo cuentan esos: lo que nadie ve no es un error, y el primer cuadro de una toma no se compara con el último
    que estuvo escondido (el portero del tiro libre, que ya espera en su lugar antes de su toma)."""
    if tomas is None:
        return list(cuadros)
    return [f for f in cuadros if any(a <= f <= b for a, b in tomas)]


def brincos(corre: list, viaja: list, paso: float = ROPA_PASO) -> tuple:
    """(el quiebre más grande que el vestir le suma al camino de una mano; en qué cuadro, su posición en la lista), o (0.0,
    None). `corre[k]` es lo que la muñeca de quien actúa se aparta en el cuadro k de donde la pone la jugada (None si no
    se midió) y `viaja[k]`, dónde la pone la jugada: la mano va en `viaja[k] + corre[k]`. Quiebre es lo que cambia el paso
    de un cuadro al siguiente, en tres cuadros seguidos (se anota el de en medio). El del vestir es el de lo que se
    aparta, y cuenta cuando pasa de `paso` y de `QUIEBRE_DE_PASO` por lo que la mano viaja en esos cuadros (la que pasa
    aprisa junto a la cadera dobla más sin que se note), y solo si el camino de la mano queda quebrando más de
    `QUIEBRE_DE_LA_JUGADA` por lo que quiebra ahí mismo, o en el cuadro de junto, el de la mano del muñeco: si queda igual
    o más suave que la jugada, el vestir no le sumó nada que se vea."""
    def quiebre(a, b, c) -> float:
        return _largo(_mas(_mas(c, b, -2.0), a))

    n = min(len(corre), len(viaja))
    mano = [None if corre[k] is None else _mas(viaja[k], corre[k]) for k in range(n)]
    de_la_jugada = [quiebre(viaja[k - 1], viaja[k], viaja[k + 1]) if 0 < k < n - 1 else 0.0 for k in range(n)]
    peor = (0.0, None)
    for k in range(1, n - 1):
        if mano[k - 1] is None or mano[k] is None or mano[k + 1] is None:
            continue
        suma = quiebre(corre[k - 1], corre[k], corre[k + 1])
        viaje = max(_largo(_mas(mano[k], mano[k - 1], -1.0)), _largo(_mas(mano[k + 1], mano[k], -1.0)))
        if suma <= paso or suma <= QUIEBRE_DE_PASO * viaje or suma <= peor[0]:
            continue
        if quiebre(mano[k - 1], mano[k], mano[k + 1]) > QUIEBRE_DE_LA_JUGADA * max(de_la_jugada[k - 1:k + 2]):
            peor = (suma, k)
    return peor


def brincos_de(serie: list, paso: float = ROPA_PASO) -> tuple:
    """(el quiebre más grande que el vestir le suma al camino de una mano, en qué cuadro) con la mano medida ya vestida:
    `serie` = [(cuadro, lo que se aparta de la mano del muñeco, dónde va la mano del muñeco)], en metros del actor. Lo que
    el vestir le suma a la jugada (despegarla del pantalón, cerrar un contacto, colgar de su propio hombro) no le quiebra
    el camino (`brincos`); los cuadros que no van seguidos no se comparan. (0.0, None) si no hay ninguno."""
    serie = sorted(serie)
    peor = (0.0, None)
    desde = 0
    for k in range(1, len(serie) + 1):
        if k == len(serie) or serie[k][0] - serie[k - 1][0] != 1:
            tramo = serie[desde:k]
            cambio, j = brincos([m[1] for m in tramo], [m[2] for m in tramo], paso)
            if j is not None and cambio > peor[0]:
                peor = (cambio, tramo[j][0])
            desde = k
    return peor


# ---------------------------------------------------------------- el brazo que se abre para no chocar, sin escalones

RAMPA_SUELTO = 0.5           # segundos en que un brazo pasa de ir a donde va la mano del muñeco a salir de su propio hombro
TOCAN = 0.15                 # entre las dos muñecas del muñeco, en tamaños suyos: más cerca que esto, sus manos se tocan (miden 0.11)
ENCIMAN = 0.10               # entre las de quien actúa, con sus rumbos y desde sus hombros: más cerca, se le enciman o se le cruzan
COSA_CERCA = 0.10            # metros del actor: lo que va a menos de esto de la muñeca del muñeco, lo lleva en esa mano
COSA_SUELTA = 0.03           # y la mano de quien lo actúa no se le aparta más que esto


def suelto(f: int, libres, rampa: int, primero: int = 1, ultimo: int | None = None) -> float:
    """Cuánto va suelto un brazo en el cuadro `f`: 0, a donde va la mano del muñeco (toca, señala, agarra algo); 1, con los
    rumbos del muñeco pero desde el hombro de quien lo actúa (cuelga, corre, festeja). `libres` son los cuadros de toda la
    escena en que ese brazo va suelto. De una forma a la otra se pasa en `rampa` cuadros, del lado de los que va suelto:
    en el cuadro en que va a un punto está en su punto. Pasar en un solo cuadro era un brinco de hasta 15 cm (29 dic).
    Cuenta la rampa de cada lado (de dónde viene y a dónde va) y las dos se multiplican: con la del lado más cercano
    nada más, en un rato suelto corto el peso cambiaba de subir a bajar de un cuadro al siguiente, a medio camino.
    Solo depende de `libres`, que se sabe de toda la escena: sale igual en cada trozo en que se hace el video."""
    if f not in libres:
        return 0.0
    peso = 1.0
    for paso in (-1, 1):
        for d in range(1, max(0, rampa) + 1):
            g = f + paso * d
            if g >= primero and (ultimo is None or g <= ultimo) and g not in libres:
                peso *= _suave(d / (rampa + 1))
                break
    return peso


def _giro_xyz(e) -> tuple:
    """La matriz (por renglones) de un giro de Euler XYZ, en radianes: primero sobre x, luego sobre y y al final sobre z."""
    (cx, cy, cz), (sx, sy, sz) = (tuple(math.cos(v) for v in e), tuple(math.sin(v) for v in e))
    return ((cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz),
            (cy * sz, sx * sy * sz + cx * cz, cx * sy * sz - sx * cz),
            (-sy, sx * cy, cx * cy))


def muneca_del_muneco(lado: int, hombro, codo) -> tuple:
    """Dónde queda la muñeca del muñeco de producción con esos giros de su hombro y de su codo (Euler XYZ, en radianes, como
    los deja `Personaje.pose`), vista desde su torso y en tamaños suyos. `lado`: 1 la izquierda, -1 la derecha. Sirve para
    saber, de toda la escena, si las dos manos van juntas (`van_juntas`), sin tener que evaluarla en cada cuadro."""
    g1, g2 = _giro_xyz(hombro), _giro_xyz(codo)
    ante = _por(g2, (0.0, 0.0, -0.29))
    return _mas(_mas((lado * 0.22, 0.0, 0.47), _por(g1, (0.0, 0.0, -0.28))), _por(g1, ante))


def van_juntas(quien: dict, izquierdo, derecho) -> bool:
    """Si las dos manos van juntas con esos giros del muñeco: `izquierdo` y `derecho` son (giro del hombro, giro del codo)
    de cada brazo, como los deja `Personaje.pose`, y `quien`, las medidas de quien lo actúa (`escena_lab3d.CUERPO`). Van
    juntas cuando las del muñeco se tocan (sus muñecas, a menos de `TOCAN`: se toman, las junta sobre la cabeza), o cuando
    las de quien actúa, con los rumbos del muñeco y desde sus propios hombros (`con_sus_hombros`), quedarían a menos de
    `ENCIMAN`: a la actriz, de hombros más angostos, se le encimarían o se le cruzarían. En esos cuadros cada mano va a
    donde va la del muñeco. Que las muñecas del muñeco pasen cerca una de otra no basta: los puños junto al pecho, el
    braceo y los brazos que cuelgan echados atrás para tomar impulso (a 0.29; a quien actúa le cuelgan a plomo, cada
    uno de su lado) contaban como juntas con una sola raya de distancia, y el brazo cambiaba de forma sin motivo."""
    suyas, del_muneco = [], []
    for lado, (hombro, codo) in (("l", izquierdo), ("r", derecho)):
        _, _, _, suya, mano = _brazo_suyo(quien, lado, hombro, codo)
        suyas.append(suya)
        del_muneco.append(mano)
    return math.dist(*del_muneco) < TOCAN or math.dist(*suyas) < ENCIMAN


MANO_DEL_MUNECO = 0.07       # de la muñeca a los nudillos del muñeco, en tamaños suyos (el «nudillo» de escena_lab3d.CUERPO[None])


def a_la_caja(punto, menor, mayor) -> float:
    """Del `punto` a una caja derecha, dada por sus dos esquinas (la de las coordenadas menores y la de las mayores), todo en
    las mismas coordenadas: 0 si el punto está dentro."""
    return _largo([max(lo - x, 0.0, x - hi) for x, lo, hi in zip(punto, menor, mayor)])


def tramo_de_agarre(muneca, nudillos, partes: int = 4) -> list:
    """Los puntos de una mano desde los que se mide si lleva algo: de la muñeca a los nudillos, que es donde se agarra (el
    mango cruza la palma; la pelota va en los dedos). Medir solo desde la muñeca daba por suelta la pelota del pitcher: la
    mano de quien actúa mide 102 mm de la muñeca a los nudillos y la del muñeco, 61 (072, 30 dic)."""
    return [_mas(muneca, _mas(nudillos, muneca, -1.0), k / partes) for k in range(partes + 1)]


def nudillos_del_muneco(codo, muneca, talla: float) -> tuple:
    """Hasta dónde llega la mano del muñeco: no tiene muñeca, sigue al antebrazo `MANO_DEL_MUNECO` tamaños."""
    return _mas(muneca, _uni(_mas(muneca, codo, -1.0)), MANO_DEL_MUNECO * talla)


def fuera_de_la_mano(serie: list, cerca: float = COSA_CERCA, suelta: float = COSA_SUELTA) -> tuple:
    """(lo más que la mano de quien actúa se aparta de lo que lleva, en qué cuadro), o (0.0, None). `serie` = [(cuadro, de la
    mano del muñeco a la cosa, de la mano de quien lo actúa a la cosa)], en metros del actor. De la del muñeco se mide todo
    su tramo (`tramo_de_agarre`) a la caja de la cosa: solo dice en qué mano va. De la de quien lo actúa, del centro de su
    palma (`llevado` con radio 0) a la superficie de la cosa. La cosa sigue a la mano del muñeco: si la de quien lo actúa
    se va a otro lado, la cosa se queda flotando (COSA_FUERA_DE_LA_MANO). Lo que se le encaja en la mano no es de aquí:
    eso lo mide MANO_TRASPASA."""
    peor, cuadro = 0.0, None
    for f, del_muneco, suya in serie:
        if del_muneco is None or del_muneco > cerca:
            continue
        if suya - del_muneco > max(suelta, peor):
            peor, cuadro = suya - del_muneco, f
    return round(peor, 4), cuadro


ABRE_AL_COLGAR = (0.3, 1.0)  # qué tanto baja la línea del hombro a la muñeca del muñeco (1 = derecho hacia abajo): de 0.3 para
                             # arriba el brazo de quien actúa empieza a abrirse lo que piden sus hombros y su cadera; colgando, del todo


def cuelga(hombro, muneca, arriba=(0.0, 0.0, 1.0)) -> float:
    """Qué tanto cuelga un brazo, de 0 a 1: 1 con la mano derecho abajo del hombro y 0 cuando la línea del hombro a la muñeca
    baja menos de `ABRE_AL_COLGAR` (de la horizontal para arriba, siempre 0). Entre una cosa y otra cambia parejo."""
    cuerda = _mas(muneca, hombro, -1.0)
    if _largo(cuerda) < 1e-9:
        return 0.0
    desde, del_todo = ABRE_AL_COLGAR
    return _suave((-_punto(_uni(cuerda), _uni(arriba)) - desde) / (del_todo - desde))


def con_sus_hombros(suyo, hombro, muneca, alto, bajo, largo: float, lado: str, arriba=(0.0, 0.0, 1.0), costado=(1.0, 0.0, 0.0),
                    a_plomo: bool = True) -> tuple:
    """(rumbo del brazo alto, rumbo del antebrazo) del brazo `lado` de quien actúa: los del muñeco (`alto`, `bajo`), abiertos
    hacia afuera lo que piden sus hombros y su cadera. `suyo` es su hombro y `largo`, lo que mide su brazo; `hombro` y
    `muneca`, los del muñeco; `arriba`, hacia dónde va la cadera (la raíz del muñeco), y `costado`, la izquierda del
    torso. Todo en el mismo marco.

    El muñeco tiene los hombros más anchos que la cadera y su brazo cuelga inclinado hacia adentro. Con esa inclinación, a
    quien tiene los hombros angostos la mano le quedaba delante de la cadera, a media ingle, y la que lleva la raqueta,
    enterrada en el short (lista de SM, 114; visto de frente y de lado el 29 dic). Y a quien tiene sus hombros, pero
    cadera y short de verdad, le quedaba sobre el short, delante del muslo: el brazo del muñeco va pegado al torso y,
    con el torso ladeado 3 grados, se le iba todavía más hacia la cadera. El brazo gira entero alrededor de la línea
    que va de la espalda al pecho: de lado se ve igual y el codo queda doblado igual. Gira lo que hace falta para que
    una mano que cuelga derecha quede tan lejos del centro como la del muñeco y, con `a_plomo`, por lo menos lo que
    haga falta para que la línea de su hombro a su muñeca no baje inclinada hacia adentro: el brazo cuelga del hombro
    a plomo, derecho respecto a la cadera y no al torso. Solo con la mano abajo (`cuelga`): conforme sube (el braceo, el
    festejo) deja de abrirse, poco a poco. Sin `a_plomo` (el muñeco solo, que no tiene cadera ni short que librar), quien
    tiene los hombros del muñeco no cambia."""
    alto, bajo, arriba = _uni(alto), _uni(bajo), _uni(arriba)
    cuerda = _mas(muneca, hombro, -1.0)
    fuera = _mas(costado, arriba, -_punto(costado, arriba))                   # hacia afuera de ese lado, sin subir ni bajar
    if _largo(cuerda) < 1e-9 or largo < 1e-9 or _largo(fuera) < 1e-6:
        return alto, bajo
    sx = 1.0 if lado == "l" else -1.0
    fuera = _uni((sx * fuera[0], sx * fuera[1], sx * fuera[2]))
    cuerda = _uni(cuerda)
    # lo que su hombro queda más adentro que el del muñeco, en grados de su brazo
    grados = math.degrees(math.asin(max(-0.95, min(0.95, _punto(_mas(hombro, suyo, -1.0), fuera) / largo))))
    if a_plomo:                                                               # y lo que la cuerda del muñeco baja hacia adentro
        grados = max(grados, -math.degrees(math.atan2(_punto(cuerda, fuera), -_punto(cuerda, arriba))))
    grados *= cuelga(hombro, muneca, arriba)
    eje = _cruz(fuera, arriba)                                                # de la espalda al pecho (o al revés, según el lado)
    return _girar(alto, eje, grados), _girar(bajo, eje, grados)


def mano_del_muneco(lado: str) -> tuple:
    """(dedos, palma) de la mano `lado` que no lleva nada, en el marco del antebrazo del muñeco (su pieza `mano_<lado>`: -z
    a lo largo del antebrazo y x hacia su izquierda): los dedos por donde va el antebrazo y la palma hacia adentro, con
    el pulgar al frente. Es la mano con la muñeca derecha y el antebrazo sin girar (`doblez` y `giro` dan 0), igual en
    las dos manos de quien sea que actúe. Producción le suma al giro del muñeco el que el esqueleto de cada actor trae
    de reposo, que sale distinto en cada mano: la izquierda de la actriz quedaba girada 34 grados sobre el antebrazo
    en todos los cuadros (colgando, la palma veía al frente, como quien pide algo; lista de SM, 114 y 147)."""
    return (0.0, 0.0, -1.0), (-1.0 if lado == "l" else 1.0, 0.0, 0.0)


def palma_a_la_pierna(dedos, muneca, cadera, rodilla) -> tuple | None:
    """Hacia dónde ve la palma de la mano que cuelga: de la muñeca al punto más cercano del eje de su muslo (de la cadera a
    la rodilla, sin pasar de ellas), de canto a los `dedos`. None si no hay hacia dónde (la muñeca sobre el eje o los
    dedos apuntándole). Con la palma hacia el centro del cuerpo, la mano que cuelga delante del muslo quedaba de canto
    contra él y el meñique y el anular se le metían hasta 8 cm (lista de SM, 114)."""
    d = _uni(dedos)
    eje = _mas(rodilla, cadera, -1.0)
    largo = _punto(eje, eje)
    k = 0.0 if largo < 1e-12 else max(0.0, min(1.0, _punto(_mas(muneca, cadera, -1.0), eje) / largo))
    hacia = _mas(_mas(cadera, eje, k), muneca, -1.0)
    hacia = _mas(hacia, d, -_punto(hacia, d))
    return None if _largo(hacia) < 1e-6 else _uni(hacia)


PALMA_AL_COLGAR = 60.0       # grados de la palma de la mano que cuelga al rumbo de su pierna: más es PALMA_LEJOS_DE_LA_PIERNA
CUELGA_DEL_TODO = 0.9        # desde cuánto (`cuelga`, ya con lo suelto que va el brazo) cuenta que la mano cuelga


def palma_lejos(serie: list, tope: float = PALMA_AL_COLGAR, cuelga_min: float = CUELGA_DEL_TODO) -> tuple:
    """(grados, cuadro) de la palma que más se aparta del rumbo de su pierna mientras la mano cuelga, si pasa de `tope`;
    (0.0, None) si ninguna pasa. `serie` = [(cuadro, qué tanto cuelga, grados de la palma a su pierna)]."""
    peor, cuadro = 0.0, None
    for f, pende, grados in serie:
        if pende >= cuelga_min and grados > max(tope, peor):
            peor, cuadro = grados, f
    return peor, cuadro


CARA = (0.13, 0.045)         # de quien actúa, en tamaños del muñeco: medio ancho de la cara a la altura de los ojos (0.130 y 0.131 en sus mallas) y medio puño
CARA_ALTO = (-0.134, -0.033) # de la punta de la barbilla para abajo: desde dónde cuenta el puño y desde dónde cuenta del todo (12 y 3 cm)
CARA_FONDO = (0.11, 0.22)    # de la punta de la barbilla hacia atrás: hasta dónde cuenta del todo y dónde deja de contar (por las orejas)
CARA_ORILLA = 0.09           # a lo ancho: desde cuánto antes de la raya empieza a frenarse el puño que viene de fuera (8 cm; con 6
                             # frenaba de lado más fuerte de lo que el brazo que baja de la V acelera por sí solo: 19 mm contra 17.6)
CARA_SIN_PRISA = 0.2         # segundos que se adelanta y que dura de más lo que cuenta un puño ante la cara; entra y sale en el doble
TAPA_SU_CARA = 0.017         # tamaños (15 mm) que a la mano suelta le faltan para dejar libre su cara, ya vestida: más es MANO_TAPA_SU_CARA


def _brazo_suyo(quien: dict, lado: str, hombro, codo) -> tuple:
    """(su hombro, rumbo de su brazo alto, rumbo de su antebrazo, su muñeca, la muñeca del muñeco) del brazo `lado` con esos
    giros del muñeco (`Personaje.pose`) y desde el hombro de quien actúa (`con_sus_hombros`), en tamaños del muñeco y con
    el torso derecho."""
    sx = 1 if lado == "l" else -1
    g1 = _giro_xyz(hombro)
    alto, bajo = _por(g1, (0.0, 0.0, -1.0)), _por(g1, _por(_giro_xyz(codo), (0.0, 0.0, -1.0)))
    mano = muneca_del_muneco(sx, hombro, codo)
    suyo = (sx * quien["hombro"][0], quien["hombro"][1], quien["hombro"][2])
    alto, bajo = con_sus_hombros(suyo, (sx * 0.22, 0.0, 0.47), mano, alto, bajo, quien["brazo"] + quien["antebrazo"], lado,
                                 a_plomo=quien["a_plomo"])
    return suyo, alto, bajo, brazo_con(suyo, alto, bajo, quien["brazo"], quien["antebrazo"]), mano


def rumbos_de_quien_actua(quien: dict, giros: dict, lado: str) -> dict:
    """{cuadro: (rumbo de su brazo alto, rumbo de su antebrazo)} del brazo `lado` de quien actúa en toda la escena, visto
    desde su pecho y con el torso derecho: los del muñeco (`giros`, como los anota escena_lab3d al posar) desde sus
    propios hombros (`_brazo_suyo`). Con ellos se sabe qué giro traía su hombro cuando el brazo se estira
    (`brazos_lab3d.recuerdo_de`)."""
    k = 0 if lado == "l" else 1
    return {f: _brazo_suyo(quien, lado, *par[k])[1:3] for f, par in giros.items()}


def puno_suelto(quien: dict, lado: str, hombro, codo) -> tuple:
    """Dónde queda el centro del puño de un brazo que va suelto, respecto a la punta de la barbilla de quien actúa y con la
    cabeza derecha: (hacia su lado, hacia atrás, hacia arriba), en tamaños del muñeco. `hombro` y `codo` son los giros
    de ese brazo del muñeco y `quien`, las medidas de quien lo actúa (`escena_lab3d.CUERPO`). Sale solo de la pose del
    brazo: no cambia porque la cabeza asienta o voltee."""
    sx = 1 if lado == "l" else -1
    _, _, bajo, muneca, _ = _brazo_suyo(quien, lado, hombro, codo)
    centro = _mas(muneca, _uni(bajo), PALMA * quien["nudillo"])
    bx, by, bz = quien["barbilla"]
    return (sx * centro[0], centro[1] - by, centro[2] - bz)


def ante_la_cara(puno) -> float:
    """Cuánto cuenta, de 0 a 1, un puño (`puno_suelto`) para lo de no tapar la cara: del todo a la altura de la cara y por
    delante de ella; nada del pecho para abajo (`CARA_ALTO`) ni detrás de las orejas (`CARA_FONDO`). Hacia arriba no
    termina: el puño que baja de los brazos en alto ya viene contando."""
    desde, lleno = CARA_ALTO
    hasta, fin = CARA_FONDO
    return _suave((puno[2] - desde) / (lleno - desde)) * (1.0 - _suave((puno[1] - hasta) / (fin - hasta)))


def fuera_de_la_cara(puno, de_lleno: bool = False) -> float:
    """Cuánto hay que correr un puño (`puno_suelto`) hacia su lado para que no quede delante de la cara de su dueño, sin
    contar todavía a qué altura va (`ante_la_cara`): lo que haya de su centro a la raya, que está a medio ancho de cara
    más medio puño (`CARA`) del centro. El que viene de fuera empieza a frenarse `CARA_ORILLA` antes de la raya, para
    no parar en seco. Con `de_lleno`, lo que de verdad le falta y solo si está del todo ante la cara: sirve para medir
    cómo quedó."""
    falta = CARA[0] + CARA[1] - puno[0]
    if de_lleno:
        return max(0.0, falta) if ante_la_cara(puno) >= 1.0 else 0.0
    if falta <= -CARA_ORILLA:
        return 0.0
    return falta if falta >= CARA_ORILLA else (falta + CARA_ORILLA) ** 2 / (4 * CARA_ORILLA)


def sin_prisa(serie: dict, n: int) -> dict:
    """`serie` = {cuadro: valor}, sin prisa: en cada cuadro vale por lo menos lo que la serie, se adelanta `n` cuadros a
    lo que viene, dura `n` cuadros de más y entra y sale poco a poco en `2n`. Es lo más alto de la serie en los `n`
    cuadros de cada lado, promediado con sus vecinos. Antes del primer cuadro y después del último cuenta lo que
    había en ellos: la escena puede empezar con el puño ya en alto."""
    if not serie or n <= 0:
        return dict(serie)
    primero, ultimo = min(serie), max(serie)
    ancha = {f: max(serie.get(min(ultimo, max(primero, g)), 0.0) for g in range(f - n, f + n + 1))
             for f in range(primero - n, ultimo + n + 1)}
    pesos = [0.5 * (1.0 + math.cos(math.pi * j / (n + 1))) for j in range(-n, n + 1)]
    total = sum(pesos)
    return {f: sum(w * ancha[min(ultimo + n, max(primero - n, f + j))] for j, w in zip(range(-n, n + 1), pesos)) / total
            for f in serie}


def libra_la_cara(quien: dict, giros: dict, lado: str, n: int, festeja) -> dict:
    """{cuadro: tamaños que el puño del brazo `lado` se corre hacia su lado} para que la mano que va suelta no quede
    delante de la cara de su dueño mientras festeja. `giros` = {cuadro: (giros del brazo izquierdo, giros del derecho)}
    de toda la escena y `festeja`, los cuadros en que festeja, como los anota escena_lab3d al posar; `quien`, las
    medidas de quien actúa. En cada cuadro es lo que le falta a lo ancho (`fuera_de_la_cara`) por lo que cuenta
    (`ante_la_cara`), y eso último va sin prisa (`sin_prisa`, `n` cuadros): el puño que cruza por delante de la cara
    en cuatro cuadros se abre desde antes y pasa por un lado, y los puños que suben y bajan frente al pecho no van y
    vienen de lado con cada golpe. El brazo que cuelga no se abre (`cuelga`): la mano no se separa del cuerpo antes de
    subir. Fuera del festejo no cuenta: a quien corre de prisa el puño le sube hasta la barbilla, delante de su hombro,
    y eso es su braceo."""
    k, sx = (0, 1) if lado == "l" else (1, -1)
    punos, cuenta, pende = {}, {}, {}
    for f, par in giros.items():
        punos[f] = puno_suelto(quien, lado, *par[k])
        cuenta[f] = ante_la_cara(punos[f]) if f in festeja else 0.0
        pende[f] = cuelga((sx * 0.22, 0.0, 0.47), muneca_del_muneco(sx, *par[k]))
    cuenta = sin_prisa(cuenta, n)
    return {f: cuenta[f] * (1.0 - pende[f]) * fuera_de_la_cara(punos[f]) for f in giros}


def tapan_la_cara(serie: list, tope: float = TAPA_SU_CARA) -> tuple:
    """(tamaños, cuadro) de la mano suelta que más le falta correrse para dejar libre su cara, si pasa de `tope`;
    (0.0, None) si ninguna pasa. `serie` = [(cuadro, lo que le falta)], de `fuera_de_la_cara` con `de_lleno`."""
    peor, cuadro = 0.0, None
    for f, falta in serie:
        if falta > max(tope, peor):
            peor, cuadro = falta, f
    return peor, cuadro


# Lo que ocupa la cadera para la muñeca que pasa junto a ella, visto desde arriba: media elipse de cada lado, en partes de lo ancha
# que es la cadera de quien actúa (su punto de la cintura, `CUERPO[...]["cintura"][0]`): qué tan al lado está su centro, cuánto
# sale de él hacia el lado y hacia el frente, y qué tan al frente está. Medido el 30 dic en la carrera del tiro libre (082,
# escena 2) con el actor alto: por ahí pasa la muñeca que ya no toca el short
CADERA_AL_PASAR = (0.337, 0.675, 0.506, -0.05)
CADERA_ALTO = (0.0, 0.10)    # el centro del puño, sobre la cadera: hasta dónde cuenta del todo y desde dónde ya pasa por arriba
VA_DE_PASO = (0.03, 0.09)    # lo que la muñeca recorre de atrás al frente: menos es la que cuelga y se mece; más, la que va de paso


def por_la_cadera(quien: dict, lado: str, hombro, codo) -> float:
    """Lo que a la muñeca del brazo `lado`, suelta y colgando a plomo de su hombro, le falta hacia afuera para librar la cadera
    y el short de quien actúa (`CADERA_AL_PASAR`), en tamaños del muñeco; 0 si va por delante, por detrás o por arriba.
    `hombro` y `codo` son los giros de ese brazo del muñeco. Sale solo de la pose, con el torso derecho: la muñeca que
    cuelga queda a la altura de la cadera, y ahí lo que el torso se inclina casi no la mueve."""
    sx = 1 if lado == "l" else -1
    _, _, bajo, muneca, _ = _brazo_suyo(quien, lado, hombro, codo)
    puno = muneca[2] + _uni(bajo)[2] * PALMA * quien["nudillo"]
    ancho = quien["cintura"][0]
    al_lado, sale, frente, centro = (k * ancho for k in CADERA_AL_PASAR)
    d = (muneca[1] - centro) / frente
    if abs(d) >= 1.0:
        return 0.0
    libra, pasa = CADERA_ALTO
    return max(0.0, al_lado + sale * math.sqrt(1.0 - d * d) - sx * muneca[0]) * (1.0 - _suave((puno - libra) / (pasa - libra)))


def libra_la_cadera(quien: dict, giros: dict, lado: str, n: int, salvo=()) -> dict:
    """{cuadro: tamaños que la muñeca del brazo `lado` se corre hacia afuera} para que la mano suelta que va de paso junto a la
    cadera la rodee sin frenarse (lista de SM, 114). `giros` = {cuadro: (giros del brazo izquierdo, giros del derecho)} de
    toda la escena, como los anota escena_lab3d al posar, y `quien`, las medidas de quien actúa. En la carrera del tiro
    libre la mano viene de frente, derecho hacia la cadera; `despegar`, que resuelve cada cuadro solo, la sacaba al
    toparla: se paraba en seco dos cuadros y luego rodeaba, con un quiebre de 15 a 22 mm en su camino (medido con los
    actores el 30 dic). Aquí el brazo se abre desde antes, lo que va a hacer falta (`por_la_cadera`) y sin prisa
    (`sin_prisa`, `n` cuadros), y vuelve igual de despacio. Solo la que va de paso (`VA_DE_PASO`, lo que recorre en
    `2n` cuadros de cada lado): la que cuelga quieta, o se mece al respirar, se queda donde la deja `despegar`. Los
    cuadros `salvo` no cuentan: son los de la mano que baja a colgar, que ya aparta `al_ir_a_colgar`. Sale solo de los
    giros de toda la escena: es igual en cada trozo del video."""
    k = 0 if lado == "l" else 1
    frente = {f: _brazo_suyo(quien, lado, *par[k])[3][1] for f, par in giros.items() if f not in salvo}
    if not frente:
        return {f: 0.0 for f in giros}
    primero, ultimo = min(frente), max(frente)
    desde, del_todo = VA_DE_PASO
    pide = {}
    for f, par in giros.items():
        falta = por_la_cadera(quien, lado, *par[k]) if f in frente else 0.0
        if falta > 0.0:
            cerca = [frente[g] for g in (min(ultimo, max(primero, f + j)) for j in range(-2 * n, 2 * n + 1)) if g in frente]
            falta *= _suave((max(cerca) - min(cerca) - desde) / (del_todo - desde))
        pide[f] = falta
    return sin_prisa(pide, n)


DE_SU_LADO = 0.055           # la muñeca de quien nada, lo menos que queda del centro de su cuerpo: las del muñeco se tocan a 0.11
FRENA_AL_CENTRO = 0.06       # y desde cuánto antes empieza a frenar la que viene hacia el centro


def sin_cruzar(al_lado: float) -> float:
    """Lo que se corre hacia su lado la mano de quien nada para no cruzar el centro del cuerpo. `al_lado` es lo que su muñeca
    queda del centro hacia su lado, en tamaños del muñeco (negativo si ya cruzó). En pecho y mariposa las dos manos van
    juntas al frente; con los rumbos del muñeco y desde unos hombros más angostos, a la nadadora se le encimaban."""
    return frenada(DE_SU_LADO + FRENA_AL_CENTRO - al_lado, FRENA_AL_CENTRO)


LLANO_MIN = 0.3              # si de un empuje queda menos de esto al quitarle lo que sube o baja, no se libra de lado


def llano(empuje, arriba, poco: float = LLANO_MIN) -> tuple:
    """El empuje que despega una mano, a lo llano: sin lo que sube o baja respecto a `arriba` (el de la cadera) y más largo
    lo que haga falta para que avance lo mismo hacia donde empujaba. Delante de un muslo inclinado, hacia afuera de lo
    que la mano toca es hacia adelante y hacia arriba; subir la muñeca le acorta el brazo y el codo se doblaba de 17 a
    42 grados (lista de SM, 114 y L21). Si casi todo era subir o bajar (queda menos de `poco`), no hay cómo librarlo de
    lado y se regresa como venía."""
    a = _uni(arriba)
    largo = _largo(empuje)
    plano = _mas(empuje, a, -_punto(empuje, a))
    if largo < 1e-12 or _largo(plano) < poco * largo:
        return tuple(empuje)
    k = largo * largo / _punto(plano, plano)
    return (plano[0] * k, plano[1] * k, plano[2] * k)


def sin_doblar(hombro, muneca, corrida) -> tuple:
    """Dónde queda la muñeca que se corre `corrida` cuando el brazo gira entero desde su hombro, con el codo como iba: hacia
    donde se le pide y a la misma distancia del hombro. Como un péndulo que la pierna aparta."""
    if _largo(corrida) < 1e-12:
        return tuple(muneca)
    cuerda, nueva = _mas(muneca, hombro, -1.0), _mas(_mas(muneca, corrida), hombro, -1.0)
    if _largo(cuerda) < 1e-9 or _largo(nueva) < 1e-9:
        return _mas(muneca, corrida)
    return _mas(hombro, nueva, _largo(cuerda) / _largo(nueva))


def de_paso_a_colgar(hombro, colgada, corrida, k: float) -> tuple:
    """(eje, grados) del giro que se le adelanta al brazo que va de paso a colgar. Ya colgado, su muñeca (`colgada`) va a
    tener que correrse `corrida` para librar el pantalón y la pierna, girando el brazo entero desde el `hombro`
    (`sin_doblar`); de camino gira la parte `k` (de 0 a 1) que la jugada lleva de la bajada. La mano que baja a colgar
    en la pregunta que abre cada video solo tocaba el muslo al llegar: lo que había que apartarla aparecía de golpe (0,
    1, 50, 78 y 84 mm en cinco cuadros) y la mano se frenaba en seco y resbalaba 10 cm (lista de SM, 114; 29 dic).
    Con el giro repartido en toda la bajada llega ya apartada. Sin nada que apartar o sin brazo que girar, 0 grados."""
    k = max(0.0, min(1.0, k))
    antes = _mas(colgada, hombro, -1.0)
    despues = _mas(sin_doblar(hombro, colgada, corrida), hombro, -1.0)
    eje = _cruz(antes, despues)
    if k <= 0.0 or _largo(antes) < 1e-9 or _largo(eje) < 1e-12:
        return (0.0, 0.0, 1.0), 0.0
    grados = math.degrees(math.atan2(_largo(eje), _punto(antes, despues)))
    return _uni(eje), k * grados


ALCANZA = 0.955              # hasta dónde se manda una mano, en partes del largo del brazo: llega con el codo algo doblado


def al_alcance(punto, hombro, largo: float, parte: float = ALCANZA) -> tuple:
    """`punto` si el brazo que sale de `hombro` y mide `largo` lo alcanza con el codo algo doblado (`parte`); si no, el punto
    de esa misma línea al que sí llega. La jugada escribe a dónde va la mano del muñeco; quien lo actúa tiene otros hombros
    y otros brazos, y la mano que tenía que llevar algo (el palo del portero de hockey) no llegaba: iba con el brazo
    estirado del todo y lo que llevaba se quedaba donde va la mano del muñeco (COSA_FUERA_DE_LA_MANO, 29 dic)."""
    va = _mas(punto, hombro, -1.0)
    lejos = _largo(va)
    if lejos <= largo * parte:
        return tuple(punto)
    return _mas(hombro, va, largo * parte / lejos)


MAX_SALTO_DEDO = 30.0        # grados que puede girar una falange de un cuadro al siguiente (DEDOS_A_BRINCOS)


def dedos_a_brincos(serie: list, tope: float = MAX_SALTO_DEDO) -> tuple:
    """(lo más que gira una falange de un cuadro al siguiente, en grados; en qué cuadro; cuál), o (0.0, None, None) si
    ninguna pasa de `tope`. `serie` = [(cuadro, {hueso: giro (w, x, y, z)})], con los dedos como quedaron. La forma de la
    mano que agarra algo delgado se dejaba solo en el primer cuadro y en el último de cada trozo del video, y los dedos
    cambiaban de forma un cuadro cada segundo y medio (29 dic): DEDOS_A_BRINCOS."""
    peor = (0.0, None, None)
    for (f0, antes), (f1, ahora) in zip(serie, serie[1:]):
        if f1 != f0 + 1:
            continue
        for hueso, q in ahora.items():
            p = antes.get(hueso)
            if p is None:
                continue
            grados = 2 * math.degrees(math.acos(min(1.0, abs(sum(a * b for a, b in zip(p, q))))))
            if grados > tope and grados > peor[0]:
                peor = (grados, f1, hueso)
    return peor


ESCALON = 1.5                # grados: el rumbo de un brazo que cambia más que esto en un cuadro, con los de junto quietos, brinca


def sin_escalon(escalon, abre: float, paso: float = 3.0) -> float:
    """Cuánto se abre el brazo del muñeco para no entrar en su cuerpo, sin escalones. `escalon(ab)` es la búsqueda de
    producción (`Personaje._abre_sin_choque`): regresa `ab` si con esa apertura no choca y, si choca, la más cercana que
    libra probando de `paso` en `paso` grados. Con un brazo que se mece, la orilla del choque se mueve poco a poco y esa
    búsqueda saltaba de un escalón a otro: 3 grados de golpe, 2.5 cm en la muñeca (29 dic). Aquí se busca, entre el
    escalón que libra y el anterior, el punto donde deja de chocar: el brazo queda justo ahí y se mueve con la orilla."""
    sale = escalon(abre)
    if sale == abre:
        return abre
    libra, choca = sale, sale - paso * (1 if sale > abre else -1)
    for _ in range(10):
        medio = (libra + choca) / 2
        if escalon(medio) == medio:
            libra = medio
        else:
            choca = medio
    return libra


JUNTO_AL_CUERPO = 12.0       # grados: lo más que piden cerrar el brazo las jugadas de pie (lo lleva la orilla de la cadera)
CRUZA_AL_FRENTE = 30.0       # grados al frente desde los que el brazo de quien patea cruza del todo por delante del pecho


def cruza_al_patear(abre: float, brazo: float) -> float:
    """Lo que la patada le pide cerrar al brazo (grados; con el brazo abajo, abrir es negativo), según vaya al frente
    (`brazo`). La patada de producción pide los dos brazos cruzados hacia adentro todo el golpe (42 y 30 grados). El que
    va al frente cruza por delante del pecho, como se pidió. Al que va atrás ese punto le queda dentro del cuerpo: la
    búsqueda de producción lo dejaba en la orilla de la cadera hasta que, con el brazo 31 grados atrás, el punto pedido
    quedaba libre detrás de la espalda y el brazo saltaba ahí, 22 grados de un cuadro al siguiente (43 cm en la mano),
    y siete cuadros después regresaba igual (BRAZO_A_BRINCOS, 082, 29 dic). Aquí, abajo o atrás pide lo de quien va de
    pie (`JUNTO_AL_CUERPO`: la orilla de la cadera lo lleva sin saltos) y de ahí al frente va cruzando poco a poco, hasta
    lo pedido a los `CRUZA_AL_FRENTE` grados. Lo que ya va junto al cuerpo, o abre hacia afuera, se queda igual."""
    if abre <= JUNTO_AL_CUERPO:
        return abre
    k = min(1.0, max(0.0, brazo / CRUZA_AL_FRENTE))
    return JUNTO_AL_CUERPO + (abre - JUNTO_AL_CUERPO) * k * k * (3 - 2 * k)


def vuelta_corta(grados: float) -> float:
    """Un giro de un cuadro al siguiente, por el camino corto: de 0 a 180 grados. Cuando el giro del torso en el mundo
    pasa de media vuelta, Blender da la diferencia entre dos cuadros por el camino largo: a medio swing del disparo de
    hockey, donde el torso gira 14 grados por cuadro, el control leía 346 y marcaba CUERPO_A_BRINCOS (114, 29 dic)."""
    g = grados % 360.0
    return min(g, 360.0 - g)


def traia(antes, ultimo):
    """Lo que un movimiento traía al llegar al último cuadro de la escena: cuánto cambiaría en ese cuadro si siguiera
    con la aceleración de los dos de antes. `antes` y `ultimo` son los cambios de esos dos cuadros, cada uno con su
    rumbo (tres números, en lo mismo en que se miden los cambios); None si falta alguno. Hace de vecino del lado que
    al último cambio le falta (`escalones`)."""
    if antes is None or ultimo is None:
        return None
    return math.sqrt(sum((2 * b - a) ** 2 for a, b in zip(antes, ultimo)))


def escalones(cambios: list, tope: float = ESCALON, callados=(), sigue=None, venia=None) -> tuple:
    """(el brinco más grande del brazo, en qué posición de la lista) con lo que cambió su rumbo en cada cuadro, en grados
    (BRAZO_A_BRINCOS). Brinco es un cambio de más de `tope` que es más de cuatro veces el de los cuadros de junto: un
    brazo que va aprisa cambia mucho varios cuadros seguidos y no cuenta. (0.0, None) si no hay ninguno. Las posiciones
    de `callados` solo sirven de vecinas, con su medida de verdad, y no se reportan: son los cambios que no salen en el
    video (del cuadro de antes de abrir al primero, el de un corte de cámara y los de quien no se ve). Sin su medida, lo
    que ya venía moviéndose parecía un brinco en el cuadro de junto: quien termina de amortiguar su caída al abrir el
    festejo del voleibol de playa (113) y los ciclistas que pedalean parejo junto a un corte de cámara (125), 29 dic.
    El último cambio solo tiene un cuadro de junto: `sigue` (`traia`) es lo que el movimiento traía y le hace de vecino
    del lado que falta. Sin él, la pierna de quien pedalea parejo parecía brincar en el último cuadro, al pasar por el
    punto muerto, donde su rumbo va y regresa y, medido sin signo, se ve casi quieta (148, 30 dic). `venia` es lo mismo
    al abrir, para el primer cambio que se ve (del cuadro 1 al 2): antes no hay pose, y la pierna de quien abre ya
    corriendo, que ahí llegaba a su tope y regresaba, parecía arrancar de golpe (156, 30 dic)."""
    peor = (0.0, None)
    for k, c in enumerate(cambios):
        vecinos = [cambios[j] for j in (k - 1, k + 1) if 0 <= j < len(cambios)]
        if sigue is not None and k == len(cambios) - 1:
            vecinos.append(sigue)
        if venia is not None and k == 1:
            vecinos.append(venia)
        junto = max(vecinos + [0.2])
        if k not in callados and c > tope and c > 4 * junto and c > peor[0]:
            peor = (c, k)
    return peor


BAJA_ANTES = 0.22            # segundos antes de soltar la pelota en que la mano baja y la impulsa (los de `personaje3d.lanzar_y_atrapar`)
HONDO, SUELTA_A = -0.07, 0.06    # por el alto del muñeco: lo más que baja la mano antes de aventarla y a qué altura la suelta (los de producción)
FRENA = 0.09                 # segundos en que la mano, ya sin la pelota, sigue subiendo mientras frena
REGRESA = 0.4                # segundos, desde que la soltó, en que la mano ya volvió a su sitio (la pelota cae a los 0.5)
CEDE, CEDE_BAJA, CEDE_SUBE = 0.05, 0.08, 0.2      # por el alto: lo que cede la mano al atraparla; segundos en que baja y en que regresa


def avienta(d: float, falta: float, aire: float, vista: bool = True) -> tuple:
    """(lo que sube o baja la mano, por el alto del muñeco; lo que se doblan las rodillas, de 0 a 1) de quien avienta la
    pelota hacia arriba y la atrapa: `d` son los segundos desde que la soltó, `falta` los que faltan para soltarla otra
    vez y `aire` los que pasa en el aire. El impulso es el de `personaje3d.lanzar_y_atrapar` (baja la mano y la sube
    cada vez más aprisa: la pelota sale a la velocidad de la mano). Allá, en el cuadro siguiente a soltarla la mano ya
    venía de regreso (frenaba en seco), y al terminar de ceder con la pelota se quedaba quieta de golpe; medido cuadro a
    cuadro el 29 dic (136). Aquí, al soltarla sigue subiendo mientras frena (`FRENA`), regresa poco a poco a su sitio
    antes de que la pelota caiga (`REGRESA`), cede con el golpe (`CEDE`) y vuelve despacio; las rodillas terminan de
    estirarse sin velocidad. `vista` falso: esa atrapada pasó antes de abrir la escena y no se actúa (la escena abría a
    media atrapada de un lanzamiento que nadie vio, y la mano daba un brinco en los primeros cuadros)."""
    if falta <= BAJA_ANTES:
        w = 1 - falta / BAJA_ANTES
        if w < 0.5:
            return HONDO * _suave(w / 0.5), _suave(w / 0.5)
        x = (w - 0.5) / 0.5
        return HONDO + (SUELTA_A - HONDO) * x * x, 1 - _suave(x)
    v = 2 * (SUELTA_A - HONDO) / (0.5 * BAJA_ANTES)               # la velocidad con que la suelta
    if d < FRENA:
        return SUELTA_A + v * d - v * d * d / (2 * FRENA), 0.0
    if d < REGRESA:
        return (SUELTA_A + 0.5 * v * FRENA) * (1 - _suave((d - FRENA) / (REGRESA - FRENA))), 0.0
    x = d - aire
    if vista and 0 <= x < CEDE_BAJA:
        return -CEDE * math.sin(0.5 * math.pi * x / CEDE_BAJA), 0.0
    if vista and CEDE_BAJA <= x < CEDE_BAJA + CEDE_SUBE:
        return -CEDE * (1 - _suave((x - CEDE_BAJA) / CEDE_SUBE)), 0.0
    return 0.0, 0.0


def suavizada(valores: list, medio: int = 2) -> list:
    """La misma serie, cuadro a cuadro, sin arrancones: cada valor se promedia con sus `medio` vecinos de cada lado (los
    más cercanos pesan más; en las orillas se repite el último). La cabeza de quien sigue la pelota con la mirada copiaba
    su vuelo tal cual: arrancaba a 6.5 grados por cuadro desde quieta y se paraba igual al atraparla (136, 29 dic)."""
    n = len(valores)
    pesos = [medio + 1 - abs(k) for k in range(-medio, medio + 1)]
    return [sum(w * valores[min(n - 1, max(0, i + k))] for k, w in zip(range(-medio, medio + 1), pesos)) / sum(pesos) for i in range(n)]


def visto_del_torso(punto, inclina: float, ladea: float, gira: float) -> tuple:
    """Un punto fijo en la cadera (la raíz del muñeco), visto desde el torso que se inclina, se ladea y gira encima de
    ella (grados, como en `Personaje.pose`: el torso gira sobre la raíz, en el mismo sitio, con Euler XYZ). Las manos se
    le piden al muñeco respecto al torso, y lo que se apoya en la cadera se iba con los hombros: con las manos en la
    cintura, al voltear a ver al de junto (el torso gira de 4 a 17 grados) las muñecas resbalaban por la cadera de 7 a 8
    cm reales (105, 29 dic). Con esto la mano se queda en su punto de la cadera y el torso gira encima."""
    a, b, c = (math.radians(g) for g in (inclina, ladea, gira))
    x, y, z = punto
    x, y = x * math.cos(c) + y * math.sin(c), -x * math.sin(c) + y * math.cos(c)          # se deshace el giro…
    x, z = x * math.cos(b) - z * math.sin(b), x * math.sin(b) + z * math.cos(b)           # …lo que se ladea…
    y, z = y * math.cos(a) + z * math.sin(a), -y * math.sin(a) + z * math.cos(a)          # …y lo que se inclina
    return (x, y, z)


ARRIMA_TOPE = 0.08           # metros del actor: lo más que se acerca una muñeca para apoyar la mano en la cadera
APOYO_LEJOS = 0.012          # el puño que va en la cintura y queda a más que esto del pantalón está en el aire (MANO_LEJOS_DE_LA_CADERA)


def arrimo(hueco: float, peso: float, libre: float = ROPA_LIBRE, tope: float = ARRIMA_TOPE) -> float:
    """Cuánto se acerca a la cadera la mano que va a apoyarse en ella y quedó a `hueco` de la tela (metros del actor: lo
    que le falta a su punto más cercano para tocarla): lo que le sobra sobre `libre`, en la medida en que la pose ya está
    puesta (`peso`, de 0 a 1) y sin pasar de `tope`. La que ya toca o va metida no se acerca: de esa se encarga
    despegarla. Con las manos en la cintura el puño cambia de inclinación con el brazo y ningún punto fijo para la muñeca
    lo deja tocando: quedaba en el aire, de 21 a 49 mm (105, 29 dic)."""
    return max(0.0, min(1.0, peso)) * min(tope, max(0.0, hueco - libre))


def hasta_tocar(sobra, tope: float, fino: float = 1e-4, pasos: int = 12) -> float:
    """Cuánto avanza una mano hacia lo que va a tocar (de 0 a `tope`) sin pasarse. `sobra(c)` dice lo que le queda para
    tocarlo después de avanzar `c` (negativo si ya entró), medido como de verdad se mueve. Avanza lo que le sobra
    mientras no se pase y, si con eso entraría, busca entre el último avance que libra y ese el punto donde toca:
    siempre regresa uno en el que no entra. La mano que se arrima girando el brazo desde el hombro lleva los nudillos
    más lejos que la muñeca: avanzar de un paso lo que le sobraba la metía 5 mm en el pantalón (105, 29 dic)."""
    c, queda = 0.0, sobra(0.0)
    if queda <= fino:
        return 0.0
    for _ in range(pasos):
        hasta = min(tope, c + queda)
        le_queda = sobra(hasta)
        if le_queda < 0.0:                                   # con eso entraría: el punto está entre `c` y `hasta`
            for _ in range(pasos):
                medio = (c + hasta) / 2
                if sobra(medio) >= 0.0:
                    c = medio
                else:
                    hasta = medio
            return c
        c, queda = hasta, le_queda
        if queda <= fino or c >= tope:
            break
    return c


def lejos_de_la_cadera(serie: list, tope: float = APOYO_LEJOS) -> tuple:
    """(lo más lejos que quedó del pantalón una mano que va apoyada en la cadera, en qué cuadro), o (0.0, None). `serie` =
    [(cuadro, lo que le falta a la mano para tocarlo, lo puesta que va la pose)], en metros del actor: solo cuentan los
    cuadros con la pose entera (mientras llega todavía va de camino) y lo que pasa de `tope`."""
    peor = (0.0, None)
    for cuadro, hueco, peso in serie:
        if peso >= 1.0 and hueco > tope and hueco > peor[0]:
            peor = (hueco, cuadro)
    return peor


# ---------------------------------------------------------------- el brazo, al empalmar dos jugadas

HOMBRO = (0.22, 0.0, 0.47)   # el hombro izquierdo del muñeco de producción, visto desde su torso y en tamaños suyos (el derecho, al otro lado)
L_ALTO, L_ANTE = 0.28, 0.29  # lo que miden su brazo alto y su antebrazo
PRUEBA_DE_CHOQUE = ((0.35, 0.046), (0.65, 0.046), (1.0, 0.055))    # dónde, del codo a la mano, y con qué grueso prueba producción si el brazo entra en el cuerpo
ABAJO = (0.0, 0.0, -1.0)     # hacia donde apunta cada parte del brazo del muñeco con sus giros en cero


def _mat(a, b) -> tuple:
    """El giro `a` después del giro `b` (los dos por renglones)."""
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _tras(a) -> tuple:
    """El giro contrario (por renglones)."""
    return tuple(tuple(a[j][i] for j in range(3)) for i in range(3))


def _giro_eje(eje, radianes: float) -> tuple:
    """El giro (por renglones) de esos `radianes` alrededor de `eje` (de largo 1)."""
    return _tras(tuple(_girar(e, eje, math.degrees(radianes)) for e in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))))


def _arco_de(desde, hacia, parte: float) -> tuple:
    """El giro más corto que lleva el rumbo `desde` al rumbo `hacia` (de largo 1), hecho solo en su `parte` (de 0 a 1)."""
    eje = _cruz(desde, hacia)
    seno, coseno = _largo(eje), _punto(desde, hacia)
    if seno < 1e-9:
        if coseno > 0:
            return ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        eje = _de_lado((1.0, 0.0, 0.0) if abs(desde[0]) < 0.9 else (0.0, 1.0, 0.0), desde)     # media vuelta: por cualquier lado
        return _giro_eje(eje, math.pi * parte)
    return _giro_eje(_uni(eje), math.atan2(seno, coseno) * parte)


def brazo_de(hombro, codo) -> tuple:
    """(el giro del brazo alto, el giro del antebrazo) del muñeco de producción, vistos desde su torso y por renglones, con
    esos giros de Euler XYZ (radianes) en su hombro y en su codo. Cada parte apunta hacia donde su giro lleva `ABAJO`."""
    alto = _giro_xyz(hombro)
    return alto, _mat(alto, _giro_xyz(codo))


def _parte_empalmada(quedo, primera, entra, queda: float) -> tuple:
    """Una parte del brazo (su giro visto desde el torso) en un cuadro del empalme: la que pide la jugada que entra, más
    lo que `queda` del arco más corto entre hacia dónde apuntaba en la `primera` pose de esa jugada y hacia dónde quedó
    apuntando, y de lo que además quedó torcida sobre sí misma."""
    de_quedo, de_primera = _por(quedo, ABAJO), _por(primera, ABAJO)
    tuerce = _mat(_tras(_mat(_arco_de(de_primera, de_quedo, 1.0), primera)), quedo)      # ya apuntan igual: lo que falta es sobre su eje
    vuelta = math.atan2(tuerce[1][0], tuerce[0][0])
    return _mat(_mat(_arco_de(de_primera, de_quedo, queda), entra), _giro_xyz((0.0, 0.0, vuelta * queda)))


def brazo_empalmado(quedo, primera, entra, queda: float) -> tuple:
    """El brazo del muñeco (los dos giros de `brazo_de`) en un cuadro del empalme entre dos jugadas. `quedo`, `primera` y
    `entra` son (giros del hombro, giros del codo) de la pose en que quedó la jugada anterior, de la primera de la que
    entra y de la que esta pide en ese cuadro; `queda` (`lab3d.empalme`), cuánto queda de la anterior. Se mezcla hacia
    dónde apunta cada parte del brazo, por el arco más corto, y lo que tuerce sobre sí misma; no sus giros uno por uno.
    El swing del bateador deja el brazo puesto hacia un punto, con 227 grados de vuelta sobre la vertical en el giro del
    hombro: mezclados uno por uno (`lab3d.empalmar`), la vuelta que quedaba torcía hacia adentro el brazo que el festejo
    echa hacia atrás y el antebrazo cruzaba el tronco (087 y 128, BRAZO_ATRAVIESA_CUERPO, 29 dic). Así cada parte se
    aparta de donde la pide la jugada, a lo más, lo que queda de la diferencia entre las dos poses."""
    de_quedo, de_primera, de_entra = brazo_de(*quedo), brazo_de(*primera), brazo_de(*entra)
    return tuple(_parte_empalmada(de_quedo[i], de_primera[i], de_entra[i], queda) for i in (0, 1))


def _euler_xyz(giro, cerca=None) -> tuple:
    """Los giros de Euler XYZ (radianes) de ese giro (por renglones, como `_giro_xyz`). Hay dos formas de escribirlo, cada
    una con sus vueltas completas: regresa la más cercana a `cerca`, para que los números no den la vuelta de un cuadro
    al siguiente (el desenfoque dibujaría un giro completo)."""
    cerca = cerca or (0.0, 0.0, 0.0)
    junto = lambda v, c: v + 2 * math.pi * round((c - v) / (2 * math.pi))
    seno = max(-1.0, min(1.0, -giro[2][0]))
    if abs(seno) > 1 - 1e-9:                                  # de canto: x y z giran sobre el mismo eje; z se queda donde se pide
        z = cerca[2]
        x = z + math.atan2(giro[0][1], giro[0][2]) if seno > 0 else math.atan2(-giro[0][1], -giro[0][2]) - z
        return (junto(x, cerca[0]), junto(math.copysign(math.pi / 2, seno), cerca[1]), z)
    x, y, z = math.atan2(giro[2][1], giro[2][2]), math.asin(seno), math.atan2(giro[1][0], giro[0][0])
    formas = [tuple(junto(v, c) for v, c in zip(forma, cerca)) for forma in ((x, y, z), (x + math.pi, math.pi - y, z + math.pi))]
    return min(formas, key=lambda forma: sum(abs(v - c) for v, c in zip(forma, cerca)))


def giros_del_brazo(alto, ante, cerca=None) -> tuple:
    """(giros del hombro, giros del codo), de Euler XYZ y en radianes, con los que el brazo del muñeco queda con esos dos
    giros (`brazo_de`), escritos en la forma más cercana a `cerca` (otro par igual)."""
    return _euler_xyz(alto, cerca[0] if cerca else None), _euler_xyz(_mat(_tras(alto), ante), cerca[1] if cerca else None)


def abierto(alto, ante, lado: str, grados: float) -> tuple:
    """El brazo (`brazo_de`) abierto `grados` hacia afuera: entero, desde el hombro, girando sobre el eje que va del
    pecho a la espalda. `lado`: "l" o "r"."""
    gira = _giro_xyz((0.0, math.radians(grados if lado == "r" else -grados), 0.0))
    return _mat(gira, alto), _mat(gira, ante)


def puntos_del_brazo(lado: str, alto, ante) -> tuple:
    """(codo, mano, [(punto, grueso)]) del muñeco con ese brazo (`brazo_de`), vistos desde su torso y en tamaños suyos. Los
    puntos y sus gruesos son los que producción prueba contra el tronco y la cadera al posar (`Personaje._abre_sin_choque`):
    dos del antebrazo y la mano."""
    hombro = ((1 if lado == "l" else -1) * HOMBRO[0], HOMBRO[1], HOMBRO[2])
    codo = _mas(hombro, _por(alto, ABAJO), L_ALTO)
    mano = _mas(codo, _por(ante, ABAJO), L_ANTE)
    return codo, mano, [(_mas(codo, _mas(mano, codo, -1.0), k), grueso) for k, grueso in PRUEBA_DE_CHOQUE]


def hasta_librar(choca, tope: float = 45.0, paso: float = 3.0) -> float:
    """Lo menos que hay que abrir un brazo (grados, de 0 a `tope`) para que deje de chocar: `choca(grados)` dice si
    abierto eso todavía entra en el cuerpo. Sin escalones: busca de `paso` en `paso` el primero que libra y, entre ese y
    el anterior, la orilla. Si ya libra, 0; y si no libra ni con todo, también 0: se queda como venía, igual que hace
    producción."""
    if not choca(0.0):
        return 0.0
    antes, abre = 0.0, paso
    while abre <= tope and choca(abre):
        antes, abre = abre, abre + paso
    if abre > tope:
        return 0.0
    for _ in range(12):
        medio = (antes + abre) / 2
        if choca(medio):
            antes = medio
        else:
            abre = medio
    return abre


def abre_al_empalmar(pide: float, pedia: float, queda: float) -> float:
    """Cuánto se abre el brazo en un cuadro del empalme: lo que `pide` para no chocar (`hasta_librar`) menos lo que ya
    `pedia` la pose en que quedó la jugada anterior, en la parte que `queda` de ella. Las jugadas que ponen la mano en un
    punto no prueban el choque y pueden dejarla rozando la cadera (el bateador, 1.5 grados): eso no se le cobra de golpe
    en el primer cuadro, sino conforme suelta esa pose."""
    return max(0.0, pide - pedia * max(0.0, min(1.0, queda)))
