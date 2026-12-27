"""Tiempos y físicas que comparten la animación 3D (Blender) y el montaje de sonido. No usa bpy.

Los personajes miden unas 2.3 veces lo que una persona, así que el mundo entero está a esa escala: la gravedad
y las velocidades se multiplican igual para que una caída, un tiro o una zancada duren lo mismo que en la vida
real (si no, todo se ve flotando o patinando).
"""
import math

ESCALA_MUNDO = 2.3
G = 9.81 * ESCALA_MUNDO           # unidades/s²

# Velocidad de crucero "de la vida real" (m/s) en las escenas de travelling
VEL_REAL = {"atletismo": 4.6, "natacion": 1.7, "ciclismo": 7.5}
TRAVELLING = tuple(VEL_REAL)

# Qué se usa en cada deporte (balón o, donde no hay balón, medalla)
BALON = {"futbol": "futbol", "general": "medalla", "basquet": "basquet", "tenis": "tenis", "beisbol": "beisbol",
         "voleibol": "voleibol", "americano": "americano", "golf": "golf", "hockey": "hockey",
         "atletismo": "medalla", "natacion": "medalla", "ciclismo": "medalla"}

VUELO_CANASTA = 0.72              # segundos que el balón va en el aire hasta el aro
VUELO_GOL = 0.36                  # disparo a puerta
FRENADO_S = 1.3                   # lo que tarda un corredor en frenar tras la meta


def zancada(v: float, s: float) -> tuple[float, float, bool]:
    """Cadencia (ciclos/s), amplitud del muslo (rad) y si corre o camina, para avanzar a `v` unidades/s sin
    patinar: el pie de apoyo retrocede respecto a la cadera justo a la velocidad del cuerpo."""
    vl = v / s                     # velocidad equivalente de una persona
    corre = vl > 2.0
    c = (0.9 + 0.13 * vl) if corre else (0.5 + 0.28 * vl)
    largo = 0.87 * s               # cadera → tobillo
    a = v / (largo * 2 * math.pi * c)
    return c, max(0.08, min(a, 0.8)), corre


def balistica(desde, hasta, t: float, vuelo: float) -> tuple[float, float, float]:
    """Punto de un tiro parabólico real (con la gravedad del mundo) que sale de `desde` y llega a `hasta`
    exactamente en `vuelo` segundos."""
    vx = (hasta[0] - desde[0]) / vuelo
    vy = (hasta[1] - desde[1]) / vuelo
    vz = (hasta[2] - desde[2] + 0.5 * G * vuelo * vuelo) / vuelo
    return desde[0] + vx * t, desde[1] + vy * t, desde[2] + vz * t - 0.5 * G * t * t


def es_travelling(v: dict, deporte: str) -> bool:
    """¿La escena es una carrera (a pie, en bici o nadando) que se filma siguiendo a los atletas?"""
    tipo = v.get("tipo", "icono")
    obj = v.get("objeto") or v.get("icono") or "balon"
    if tipo in ("numero", "marcador"):
        return deporte in TRAVELLING
    if tipo == "icono" and obj not in ("trofeo", "medalla"):
        # una meta solo es una carrera en los deportes de carrera (en golf, por ejemplo, es la bandera del hoyo)
        return deporte in TRAVELLING or (obj == "bandera_meta" and deporte == "general")
    return False


BRAZADAS_S = 0.85   # ciclos de crol por segundo (cada ciclo son dos entradas de mano al agua)
Z_NADO = 0.30       # altura de la cadera del nadador: medio cuerpo queda bajo el agua (la superficie está en 0.34)


def entradas_mano(dur: float, fase0: float = 0.0) -> list[tuple[float, str]]:
    """(segundo, mano) de cada vez que una mano del nadador entra al agua. La fase avanza 2π por ciclo desde
    `fase0`: la derecha entra en cada vuelta completa y la izquierda media vuelta después. La animación y el
    sonido usan esta misma cuenta, así que el chapoteo cae justo en la brazada."""
    ciclo = 1.0 / BRAZADAS_S
    ev = []
    for mano, desfase in (("r", 0.0), ("l", math.pi)):
        t = ((desfase - fase0) % (2 * math.pi)) / (2 * math.pi) * ciclo
        while t < dur:
            ev.append((round(t, 4), mano))
            t += ciclo
    return sorted(ev)


def con_meta(v: dict, deporte: str) -> bool:
    """¿Los corredores cruzan una meta y frenan dentro de la escena?"""
    obj = v.get("objeto") or v.get("icono") or ""
    return obj == "bandera_meta" and v.get("tipo") in ("icono", "numero") and es_travelling(v, deporte)


def t_meta(dur: float) -> float:
    return max(0.8, min(0.58 * dur, dur - FRENADO_S - 0.5))


# Cuadros clave de cada jugada (los usa la animación y, para el sonido, `eventos`)

def f_patada(fps: int, f0: int = 1) -> tuple[int, int]:
    """(llega al balón, contacto)."""
    llega = f0 + int(0.75 * fps)
    return llega, llega + int(0.25 * fps)


def f_canasta(fps: int, f0: int = 1) -> tuple[int, int]:
    """(empieza el tiro, suelta el balón)."""
    ini = f0 + int(0.3 * fps)
    return ini, ini + int(0.70 * fps)


def f_swing(fps: int, f0: int = 1) -> tuple[int, int]:
    """(empieza el swing, golpe)."""
    ini = f0 + int(0.4 * fps)
    return ini, ini + int(0.55 * fps)


VUELO_TENIS = 0.8        # peloteo de tenis: lo que tarda la pelota de una raqueta a la otra
Y_RED_TENIS = 3.0        # en 3D la red de tenis cruza la cancha a esta distancia: el protagonista juega de este lado


def golpes_tenis(dur: float, fps: int = 30, f0: int = 1) -> list[tuple[int, int]]:
    """Peloteo de tenis: (cuadro del golpe, quién), con 0 = el protagonista y 1 = el rival, del otro lado de la red.
    La escena abre con la pelota ya en el aire (el rival le pegó justo antes) y el último golpe, del protagonista,
    es el punto ganador: después le queda tiempo para festejar."""
    g = f_swing(fps, f0)[1]
    paso = int(round(VUELO_TENIS * fps))
    fin = f0 + int(dur * fps)
    out = [(g - paso, 1), (g, 0)]
    while g + 2 * paso + int(1.2 * fps) <= fin:      # cabe otra ida y vuelta, y el festejo
        out += [(g + paso, 1), (g + 2 * paso, 0)]
        g += 2 * paso
    return out


VUELO_REMATE = 0.38      # remate de voleibol: del golpe al piso del otro lado
VUELO_DISCO = 0.30       # disparo de hockey: del golpe a la red
VUELO_GOL_CAMPO = 0.85   # patada de fútbol americano: del pie a los postes


PASO_DOMINADA = 0.55     # segundos entre un toque y el siguiente


def presenta(v: dict, deporte: str) -> bool:
    """El guion pide que el protagonista enseñe el balón de cerca, con las dos manos (`"accion": "presentar"`):
    para hablar del balón mismo (su dibujo, su historia), sin jugada."""
    return v.get("accion") == "presentar" and v.get("tipo", "icono") in ("icono", "pregunta")


def dominadas(v: dict, deporte: str) -> bool:
    """En fútbol, cuando la escena es el balón solo (icono, sin texto), el jugador hace dominadas en vez de volver
    a tirar a gol: así dos escenas de balón en el mismo video no se ven iguales y el balón se ve de cerca."""
    return (BALON.get(deporte) == "futbol" and v.get("tipo", "icono") == "icono" and not presenta(v, deporte)
            and (v.get("objeto") or v.get("icono") or "balon") == "balon" and not v.get("texto"))


PASO_PELOTA = 1.0      # cada cuánto avienta la pelota el beisbolista que la muestra de cerca (s)
AIRE_PELOTA = 0.5      # lo que la pelota pasa en el aire en cada lanzamiento (s): sube de la mano a los ojos


def pelota_en_mano(v: dict, deporte: str) -> bool:
    """En béisbol, cuando la escena es la pelota sola (icono, sin texto), el jugador la avienta y la atrapa de
    cerca en vez de volver a batear: la pelota se ve grande, con sus costuras, y el video no repite el swing."""
    return (BALON.get(deporte) == "beisbol" and v.get("tipo", "icono") == "icono"
            and (v.get("objeto") or v.get("icono") or "balon") == "balon" and not v.get("texto"))


PASO_BOTE = 0.62       # cada cuánto toca el piso el balón que bota el basquetbolista (s)


def bote(v: dict, deporte: str) -> bool:
    """En básquet, cuando la escena es el balón solo (icono, sin texto), el jugador lo bota de cerca en vez de
    volver a tirar a la canasta: el balón se ve grande y el video no repite el mismo tiro."""
    return (BALON.get(deporte) == "basquet" and v.get("tipo", "icono") == "icono"
            and (v.get("objeto") or v.get("icono") or "balon") == "balon" and not v.get("texto"))


def botes(dur: float) -> list[float]:
    """Segundo de cada bote: el balón toca el piso justo ahí (y ahí suena)."""
    return [0.4 + k * PASO_BOTE for k in range(int((dur + 0.1) / PASO_BOTE) + 1)]


def sueltas_pelota(dur: float) -> list[float]:
    """Segundo en que suelta la pelota cada vez; la atrapa `AIRE_PELOTA` después (y ahí suena)."""
    return [0.45 + k * PASO_PELOTA for k in range(int((dur + 0.1) / PASO_PELOTA) + 1)]


def toques_dominadas(dur: float) -> list[float]:
    """Segundo de cada toque: el pie y el balón se encuentran justo ahí (y ahí suena)."""
    return [0.5 + k * PASO_DOMINADA for k in range(int((dur + 0.1) / PASO_DOMINADA) + 1)]


def f_remate(fps: int, f0: int = 1) -> tuple[int, int]:
    """(empieza a agacharse, le pega al balón en lo más alto del salto)."""
    ini = f0 + int(0.35 * fps)
    return ini, ini + int(0.70 * fps)


PASO_LINEA = (2.0, 2.8)   # separación entre pilares de la línea del tiempo (vertical, horizontal)
LLEGA_LINEA = 0.85   # fracción de la escena en la que el caminante de la línea del tiempo termina su recorrido


def recorrido_linea(n: int, paso: float) -> tuple[float, float]:
    """(x de salida, x de llegada) del caminante: entra por la izquierda y se queda frente al último pilar."""
    return -(n - 1) / 2 * paso - 1.6, (n - 1) / 2 * paso + 0.2


def k_pilar(i: int, n: int, paso: float) -> float:
    """Fracción de la escena en la que el caminante llega al pilar `i` de la línea del tiempo (va frenando:
    recorre la fracción u del camino cuando ha pasado 1 - raíz(1 - u) del tiempo)."""
    xa, xb = recorrido_linea(n, paso)
    u = ((i - (n - 1) / 2) * paso - xa) / (xb - xa)
    return LLEGA_LINEA * (1 - math.sqrt(max(0.0, 1 - u)))


def _jugada(deporte: str, fps: int, dur: float = 4.5) -> list[tuple[str, float, float]]:
    tipo = BALON.get(deporte, "futbol")
    if deporte in TRAVELLING or deporte == "general":   # un dato de otro deporte no se ilustra con una patada
        return []
    if tipo == "basquet":
        suelta = f_canasta(fps)[1] / fps
        return [("red", suelta + VUELO_CANASTA, 0.5), ("publico", suelta + VUELO_CANASTA + 0.1, 0.22)]
    if tipo == "tenis":        # cada raquetazo del peloteo (el del rival suena más lejos) y el público con el punto
        golpes = golpes_tenis(dur, fps)
        return ([("toc", f / fps, 0.55 if quien == 0 else 0.3) for f, quien in golpes if f / fps > 0.3]
                + [("publico", golpes[-1][0] / fps + 0.55, 0.22)])
    if tipo in ("beisbol", "golf"):
        return [("toc", f_swing(fps)[1] / fps, 0.55)]
    if tipo == "hockey":       # golpe del palo, el disco entra a la red
        g = f_swing(fps)[1] / fps
        return [("toc", g, 0.55), ("red", g + VUELO_DISCO, 0.4), ("publico", g + VUELO_DISCO + 0.1, 0.22)]
    if tipo == "voleibol":     # remate: suena la mano en el balón y el público cuando cae del otro lado
        g = f_remate(fps)[1] / fps
        return [("patada", g, 0.6), ("publico", g + VUELO_REMATE + 0.15, 0.22)]
    contacto = f_patada(fps)[1] / fps
    if tipo == "americano":    # gol de campo: no hay red, el balón pasa entre los postes
        return [("patada", contacto, 0.6), ("publico", contacto + VUELO_GOL_CAMPO, 0.22)]
    return [("patada", contacto, 0.6), ("red", contacto + VUELO_GOL, 0.4), ("publico", contacto + VUELO_GOL + 0.1, 0.22)]


def eventos(v: dict, deporte: str, dur: float, fps: int = 30, vertical: bool = True) -> list[tuple[str, float, float]]:
    """Sonidos que deben caer justo cuando pasa algo en la escena 3D: (efecto, segundo, volumen)."""
    tipo = v.get("tipo", "icono")
    obj = v.get("objeto") or v.get("icono") or "balon"
    ev: list[tuple[str, float, float]] = []
    if deporte == "natacion" and es_travelling(v, deporte):   # la mano de la protagonista entrando al agua
        ev += [("chapoteo", t, 0.16 if mano == "r" else 0.12) for t, mano in entradas_mano(dur) if t > 0.15]
    if tipo == "numero":
        ev.append(("pop", 0.2 + 0.28, 0.3))
        if con_meta(v, deporte):
            ev.append(("publico", t_meta(dur), 0.25))
        elif not es_travelling(v, deporte):
            ev += _jugada(deporte, fps, dur)
    elif tipo == "marcador":
        ev.append(("pop", 0.2 + 0.28, 0.3))
        ev += _jugada(deporte, fps, dur)
    elif tipo == "comparacion":
        ev += [("pop", 0.9 + 0.28, 0.3), ("pop", 0.9 + 0.2 + 0.28, 0.3)]
    elif tipo == "linea_tiempo":
        n = max(1, len(v.get("anios", [])))
        ev += [("pop", k_pilar(i, n, PASO_LINEA[0 if vertical else 1]) * dur + 0.1, 0.3) for i in range(n)]
    elif tipo == "cierre":
        ev.append(("publico", 0.25, 0.22))
    elif tipo == "pregunta":
        ev.append(("pop", 0.3 + 0.28, 0.3))
    elif obj in ("trofeo", "medalla"):
        ev.append(("publico", 0.3, 0.25))
    elif con_meta(v, deporte):
        ev.append(("publico", t_meta(dur), 0.25))
    elif presenta(v, deporte):
        pass                                      # lo sostiene: no hay golpe que suene
    elif not es_travelling(v, deporte):
        if dominadas(v, deporte):
            ev += [("patada", t, 0.3) for t in toques_dominadas(dur)]
        elif bote(v, deporte):                    # el balón contra la duela
            ev += [("patada", t, 0.28) for t in botes(dur)]
        elif pelota_en_mano(v, deporte):          # la palmada de la pelota al caer en la mano
            ev += [("toc", t + AIRE_PELOTA, 0.22) for t in sueltas_pelota(dur)]
        else:
            ev += _jugada(deporte, fps, dur)
    return [(n, t, vol) for n, t, vol in ev if 0 <= t < dur - 0.25]
