"""Los pliegues de la tela del actor en el laboratorio 3D (ver sports/lab3d.py): dónde salen y cuánto.

La ropa de los actores es su malla de reposo (en cruz) doblada con el esqueleto: lisa, sin un pliegue aunque la pierna
suba o el codo se doble (lista del 28 dic: 130, 160 y 161). Aquí está lo que no necesita Blender: cuánto se dobla cada
coyuntura, cuánto pliegue le toca a cada zona con esa flexión y dónde va la zona sobre el cuerpo en reposo. El relieve lo
pone `ropa_lab3d` en el material de cada prenda, con estas mismas medidas.

Todo en metros del actor en reposo: +x su izquierda, -y el frente, z hacia arriba. Las zonas de un lado se escriben para
el izquierdo y valen para los dos (se miden con |x|)."""
from __future__ import annotations

import math

# cada zona: qué coyuntura la manda, entre qué grados sale (de «desde», nada, a «hasta», todo), el ancho de un pliegue
# (`onda`) y lo que levanta (`alto`). La axila va al revés: la tela viene en cruz y se junta cuando el brazo baja.
# Las medidas son las de una tela de verdad (pliegues de tres centímetros y un centímetro de alto): con seis milímetros y
# dos centímetros no se veían en el cuadro
ZONAS = {
    "corva": {"mide": "rodilla", "desde": 25.0, "hasta": 100.0, "onda": 0.036, "alto": 0.012},
    "ingle": {"mide": "cadera", "desde": 20.0, "hasta": 85.0, "onda": 0.038, "alto": 0.011},
    "codo": {"mide": "codo", "desde": 30.0, "hasta": 110.0, "onda": 0.026, "alto": 0.007},
    "axila": {"mide": "brazo", "desde": 70.0, "hasta": 20.0, "onda": 0.030, "alto": 0.007},
    "hombro": {"mide": "brazo", "desde": 105.0, "hasta": 155.0, "onda": 0.028, "alto": 0.006},
    "cintura": {"mide": "tronco", "desde": 8.0, "hasta": 35.0, "onda": 0.040, "alto": 0.009},
}
# la caída de la tela en reposo: pliegues anchos que cuelgan, corridos distinto en cada personaje
# `largo`: cuánto más despacio cambian a lo alto que a lo ancho (un pliegue que cuelga es largo, no una bola)
CAIDA = {"onda": 0.085, "alto": 0.0065, "largo": 3.0}
# qué zonas lleva cada prenda (la manga es la manga larga, que cubre el codo)
PRENDAS = {"pantalon": ("corva", "ingle"), "playera": ("axila", "hombro", "codo", "cintura"), "manga": ("codo",)}
CENTRALES = {"cintura"}                   # las demás van una de cada lado
VUELTA = (-1.4, 0.6)                      # a lo hondo de la zona (en partes de su `sigma`): de nada, donde la tela se estira, a
                                          # entera, donde se junta. En los costados queda en tres cuartos: los pliegues dan la vuelta
SENTADO = (55.0, 110.0)                   # con los dos muslos arriba (el ciclista, quien se agacha) la panza también se pliega


def _resta(a, b) -> tuple:
    return tuple(x - y for x, y in zip(a, b))


def _punto(a, b) -> float:
    return sum(x * y for x, y in zip(a, b))


def _unitario(a) -> tuple:
    n = math.sqrt(_punto(a, a))
    return tuple(x / n for x in a) if n > 1e-12 else (0.0, 0.0, 0.0)


def _cruz(a, b) -> tuple:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _angulo(a, b) -> float:
    a, b = _unitario(a), _unitario(b)
    return math.degrees(math.acos(max(-1.0, min(1.0, _punto(a, b)))))


def flexion(a, b, c) -> float:
    """Grados que se dobla la coyuntura `b` entre `a` y `c` (la rodilla entre la cadera y el tobillo): 0 recta."""
    return 180.0 - _angulo(_resta(a, b), _resta(c, b))


def de_cadera(abajo, frente, muslo) -> float:
    """Grados que el muslo sube hacia el frente (negativo hacia atrás), con `abajo` y `frente` de la cadera. Abrir la
    pierna de lado no cuenta: ahí la tela de la ingle no se junta."""
    return math.degrees(math.atan2(_punto(muslo, _unitario(frente)), _punto(muslo, _unitario(abajo))))


def elevacion(abajo, brazo) -> float:
    """Grados del brazo desde colgando (0) hasta arriba (180); en cruz, como viene la tela, 90."""
    return _angulo(abajo, brazo)


def inclinacion(cadera_arriba, pecho_arriba) -> float:
    """Grados que el pecho se inclina sobre la cadera."""
    return _angulo(cadera_arriba, pecho_arriba)


def _suave(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def fuerza(zona: str, grados: float) -> float:
    """Cuánto pliegue le toca a la zona con esa flexión de su coyuntura: de 0 a 1."""
    z = ZONAS[zona]
    return _suave((grados - z["desde"]) / (z["hasta"] - z["desde"]))


def de_cintura(tronco: float, cadera_l: float, cadera_r: float) -> float:
    """La panza se pliega con el tronco inclinado o con los dos muslos arriba (sentado, agachado, en la bicicleta)."""
    sentado = _suave((min(cadera_l, cadera_r) - SENTADO[0]) / (SENTADO[1] - SENTADO[0]))
    return max(fuerza("cintura", tronco), sentado)


def medidas(pos: dict) -> dict:
    """Lo que mide cada coyuntura de un cuerpo dado por sus puntos (cadera, rodilla, tobillo, hombro, codo y muneca de cada
    lado, con `_l` y `_r`; cintura y cuello): la flexión de rodillas y codos, la de cada cadera, la elevación de cada
    brazo y la inclinación del tronco, en grados. Vale para el reposo y para cualquier cuadro."""
    centro = tuple((a + b) / 2.0 for a, b in zip(pos["cadera_l"], pos["cadera_r"]))
    lado = _unitario(_resta(pos["cadera_l"], pos["cadera_r"]))
    arriba = _resta(pos["cintura"], centro)
    arriba = _unitario(_resta(arriba, tuple(c * _punto(arriba, lado) for c in lado)))
    frente = _cruz(lado, arriba)
    abajo = tuple(-c for c in arriba)
    pecho = _unitario(_resta(pos["cuello"], pos["cintura"]))
    m = {"tronco": inclinacion(arriba, pecho)}
    for s in "lr":
        m["rodilla_" + s] = flexion(pos["cadera_" + s], pos["rodilla_" + s], pos["tobillo_" + s])
        m["cadera_" + s] = de_cadera(abajo, frente, _resta(pos["rodilla_" + s], pos["cadera_" + s]))
        m["codo_" + s] = flexion(pos["hombro_" + s], pos["codo_" + s], pos["muneca_" + s])
        m["brazo_" + s] = elevacion(tuple(-c for c in pecho), _resta(pos["codo_" + s], pos["hombro_" + s]))
    return m


def fuerzas(ahora: dict, reposo: dict) -> dict:
    """La fuerza de cada zona (de 0 a 1) con las medidas de un cuadro y las del reposo, con el nombre de la propiedad que
    lee el material: `plg_<zona>_<l|r>` y `plg_cintura`. Rodillas, caderas, codos y tronco cuentan desde el reposo; el
    brazo, desde colgando (la tela viene en cruz y por eso la axila se junta al bajarlo)."""
    dobla = {k: v - (0.0 if k.startswith("brazo") else reposo[k]) for k, v in ahora.items()}
    f = {"plg_cintura": float(de_cintura(dobla["tronco"], dobla["cadera_l"], dobla["cadera_r"]))}
    for zona, z in ZONAS.items():
        if zona in CENTRALES:
            continue
        for s in "lr":
            f[f"plg_{zona}_{s}"] = float(fuerza(zona, dobla[f"{z['mide']}_{s}"]))
    return f


def donde(zona: str, cuerpo: dict) -> dict:
    """La zona sobre el cuerpo en reposo: centro (en el eje de la coyuntura), ejes (los pliegues corren a lo largo de `v`
    y se cuentan a lo largo de `u`; `n` sale hacia el lado donde la tela se junta) y lo que abarca en cada eje (`sigma`).
    `cuerpo` son las coyunturas izquierdas del actor en reposo (cadera, rodilla, tobillo, hombro, codo, muneca) y la
    cintura."""
    frente, atras, arriba = (0.0, -1.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
    if zona == "corva":                   # detrás de la rodilla y por sus lados: cruzan la pierna
        u = _unitario(_resta(cuerpo["tobillo"], cuerpo["cadera"]))
        return _base(zona, cuerpo["rodilla"], u, atras, (0.075, 0.11, 0.045))
    if zona == "ingle":                   # al frente, donde el muslo sale de la cadera: de la entrepierna al hueso de la cadera
        h = cuerpo["cadera"]
        u = _cruz(_unitario((0.75, 0.0, 0.66)), frente)
        return _base(zona, (h[0] + 0.005, h[1], h[2] - 0.035), u, frente, (0.06, 0.10, 0.05))
    if zona == "codo":                    # por dentro del codo, que en cruz ve al frente: cruzan el brazo
        u = _unitario(_resta(cuerpo["muneca"], cuerpo["hombro"]))
        return _base(zona, cuerpo["codo"], u, frente, (0.06, 0.07, 0.03))
    if zona == "axila":                   # bajo el brazo y hacia el pecho: suben de la axila al cuello
        a = cuerpo["hombro"]
        return _base(zona, (a[0], a[1], a[2] - 0.08), _unitario((0.8, 0.0, 0.6)), frente, (0.045, 0.07, 0.05))
    if zona == "hombro":                  # encima del hombro cuando el brazo sube de la cruz: cruzan el brazo
        a = cuerpo["hombro"]
        u = _unitario(_resta(cuerpo["codo"], cuerpo["hombro"]))
        return _base(zona, (a[0] + 0.02, a[1], a[2]), u, arriba, (0.05, 0.07, 0.04))
    if zona == "cintura":                 # la panza, entre las costillas y la cadera: de lado a lado
        w = cuerpo["cintura"]
        return _base(zona, (0.0, w[1], w[2] + 0.05), arriba, frente, (0.06, 0.16, 0.06))
    raise KeyError(zona)


def _base(zona: str, centro, u, hacia, sigma) -> dict:
    """Los tres ejes en escuadra: `n` es `hacia` sin lo que tenga de `u`."""
    u = _unitario(u)
    n = _unitario(_resta(hacia, tuple(c * _punto(hacia, u) for c in u)))
    return {"zona": zona, "centro": tuple(centro), "u": u, "v": _cruz(n, u), "n": n, "sigma": tuple(sigma),
            "central": zona in CENTRALES}


def en_la_zona(colocada: dict, punto) -> tuple:
    """El punto visto desde la zona, en partes de lo que abarca cada eje (lo mismo que hace el material)."""
    p = punto if colocada["central"] else (abs(punto[0]), punto[1], punto[2])
    d = _resta(p, colocada["centro"])
    return tuple(_punto(d, colocada[e]) / s for e, s in zip("uvn", colocada["sigma"]))


def mascara(colocada: dict, punto) -> float:
    """Cuánto de la zona le toca a ese punto de la tela en reposo: entero del lado de `n` (donde la tela se junta), tres
    cuartos en los costados y nada del otro lado (donde se estira); a lo largo y a lo ancho se apaga con la distancia."""
    qu, qv, qn = en_la_zona(colocada, punto)
    return math.exp(-(qu * qu + qv * qv)) * _suave((qn - VUELTA[0]) / (VUELTA[1] - VUELTA[0]))


def caida(parte: str, cuerpo: dict, z_min: float, z_max: float) -> list:
    """La caída de la tela en reposo de una prenda que va de `z_min` a `z_max`: pliegues que cuelgan alrededor de un eje
    vertical (el tronco en la playera; cada pierna en el pantalón), enteros de `z0` para abajo y apagándose hasta `resto`
    en `z1`. `vueltas` es cuántos caben en una vuelta, entero para que no quede una costura atrás."""
    if parte == "playera":
        una = {"central": True, "eje": (0.0, cuerpo["cintura"][1]), "radio": 0.12, "z0": z_min + 0.05, "z1": z_min + 0.30,
               "resto": 0.12, "alto": 1.0}
    elif parte == "pantalon" and z_min > cuerpo["rodilla"][2]:
        # el short (acaba arriba de la rodilla) es tela suelta: en la orilla cuelga entero y hacia la cadera se alisa
        una = {"central": False, "eje": (cuerpo["cadera"][0], cuerpo["cadera"][1]), "radio": 0.08, "z0": z_min + 0.02,
               "z1": z_min + 0.16, "resto": 0.25, "alto": 1.0}
    elif parte == "pantalon":             # la tela del pantalón largo es más gruesa: cuelga menos
        una = {"central": False, "eje": (cuerpo["cadera"][0], cuerpo["cadera"][1]), "radio": 0.08, "z0": z_min + 0.02,
               "z1": z_min + 0.25, "resto": 0.6, "alto": 0.6}
    else:
        return []
    una["vueltas"] = max(3, round(2.0 * math.pi * una["radio"] / CAIDA["onda"]))
    return [una]


def semilla(i: int) -> tuple:
    """Cuánto se corre el dibujo de la caída de la tela en el personaje `i` de la escena: siempre lo mismo para el mismo,
    y distinto de los demás (130)."""
    return tuple(round(((i + 1) * k) % 1.0 * 0.5, 4) for k in (0.6180339887, 0.3819660113, 0.7548776662))
