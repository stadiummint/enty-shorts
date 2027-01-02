"""Las jugadas de futbol con nombre propio del laboratorio 3D (ver sports/lab3d.py): la chilena, la Panenka, la Cuauhtemiña y
la maroma con la que se festejaba.

El 2D ya las dibuja (30 dic) y el 3D las cambiaba por una patada cualquiera: el Short contaba la chilena y se veía un tiro.
Cada una se cuenta como en una transmisión: la jugada a su velocidad y la repetición en cámara lenta. El cuerpo, el balón y
el portero se calculan en segundos de la jugada (`lab3d.reloj_jugada` dice cuál toca en cada cuadro), así la repetición es
exactamente la misma jugada, más despacio y desde otro lado.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

import sports.personaje3d as P
from sports import futbol_lab3d as F
from sports import lab3d
from sports import tenis_lab3d as N
from sports import tiempos as T

E = None
R = F.R_BALON


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _clave(o, f: int, *campos) -> None:
    for c in campos:
        o.keyframe_insert(c, frame=f)


def _balon(plan: dict, objeto3d, nombre: str = "balon"):
    """El del Short: de cuero si es de antes, el de siempre si no."""
    o = objeto3d(plan.get("objeto") or plan.get("balon") or "balon", (0, 0, 0), 2 * R)
    o.name, o.rotation_mode = nombre, "XYZ"
    return o


# ---------------------------------------------------------------- la Cuauhtemiña

SALTO, AIRE = 0.95, 0.56               # segundo en que despega y lo que dura en el aire
ANTES, AVANZA = Vector((0.0, 1.05, 0.0)), 2.3       # de dónde salta y cuánto avanza hacia la cámara
SUELTA = 0.80                          # en qué parte del vuelo abre los pies


def _brinco(t: float) -> tuple:
    """(dónde va el cuerpo en el piso, qué tan alto, cuánto encoge las piernas, cuánto abre los pies) en el segundo `t`."""
    u = (t - SALTO) / AIRE
    k = max(0.0, min(1.0, u))
    alto = 0.5 * T.G * AIRE * AIRE * k * (1 - k)
    encoge = 0.42 * math.sin(math.pi * k) ** 0.8 if 0 < k < 1 else 0.0
    return ANTES + Vector((0, -AVANZA * k, 0)), alto, encoge, _suave((k - SUELTA) / 0.14)


def _pies(t: float, s: float) -> tuple:
    """Los dos tobillos y el balón. Los pies lo aprietan por los lados: el tobillo va a un pie de distancia de su centro."""
    q, alto, encoge, abre = _brinco(t)
    z = 0.03 * s + alto + encoge
    aprieta = _suave((t - 0.30) / 0.25)
    ancho = 0.36 + 0.05 * _suave((z - 0.07) / 0.25) + 0.16 * (1 - aprieta) + 0.12 * abre
    atras = 0.05 * s
    medio = q + Vector((0, atras, z))
    sale = SALTO + SUELTA * AIRE
    if t <= sale:
        c = Vector((q.x, q.y - 0.045 * s, max(R, z + 0.10)))
    else:                              # lo suelta: sigue de frente, cae, bota poquito y se va rodando
        c = _pies(sale, s)[2]
        v, d = Vector((0, -AVANZA / AIRE - 1.2, T.G * AIRE * (0.5 - SUELTA))), t - sale
        paso = 1 / 240
        for _ in range(int(d / paso)):
            v.z -= T.G * paso
            c = c + v * paso
            if c.z < R:
                c.z, v.z = R, (-0.42 * v.z if v.z < -1.0 else 0.0)
                v.y *= 0.97
    return medio + Vector((ancho, 0, 0)), medio - Vector((ancho, 0, 0)), c


def cuauhtemina(plan: dict, frames: int, fps: int, cifra, objeto3d) -> dict:
    """Con el balón apretado entre los dos pies salta en medio de los dos que lo encierran; luego, la repetición a ras de
    pasto, donde se ve cómo lo lleva."""
    s = 2.2
    reloj, corte = lab3d.reloj_jugada("cuauhtemina", frames, fps)
    p = P.Personaje("prota", tuple(ANTES), s, mira=0.0, **P.prota())
    p.gestos = [(1, frames, {"l": "relajada", "r": "relajada"})]
    p.cara_actor = "risa"
    rivales = []
    for i, sx in enumerate((-1, 1)):
        mira = math.atan2(-sx, 0.55)
        r = P.Personaje(f"rival{i}", (sx * 1.86, 0.95 + 0.25 * i, 0), s * (1.0, 0.97)[i], mira=mira, **P.otro(1))
        r.gestos, r.cara_actor = [(1, frames, {"l": "relajada", "r": "relajada"})], "asombro"
        rivales.append((r, sx, mira))
    bola = _balon(plan, objeto3d)
    for f in range(1, frames + 1):
        t = reloj[f]
        q, alto, encoge, abre = _brinco(t)
        carga = _suave((t - SALTO + 0.32) / 0.2) * (1 - _suave((t - SALTO + 0.10) / 0.10))
        cae = _suave((t - SALTO - AIRE) / 0.10) * (1 - _suave((t - SALTO - AIRE - 0.12) / 0.35))
        vuela = _suave((t - SALTO + 0.05) / 0.2) * (1 - _suave((t - SALTO - AIRE + 0.05) / 0.25))
        cadera = q + Vector((0, 0.03 * s, p.alto_cadera - 0.012 * s + alto - (0.12 * carga + 0.10 * cae) * s))
        izq, der, c = _pies(t, s)
        a = {}
        for lado, tob in (("l", izq), ("r", der)):
            a.update(N._pierna(p, lado, cadera, 0.0, tob))
            a[f"tobillo_{lado}"] -= 16 * vuela
        toque = math.sin(2 * math.pi * 1.1 * t)
        p.pose(f, pos=cadera, mira=0.0, inclina=6 + 16 * carga + 4 * vuela + 8 * cae, cabeza=16 - 14 * _suave((t - SALTO - 0.3) / 0.3),
               brazo_l=8 - 30 * carga + 42 * vuela + 3 * toque, brazo_r=8 - 30 * carga + 30 * vuela - 3 * toque, abre_l=-22 - 34 * vuela,
               abre_r=-22 - 34 * vuela, codo_l=30 + 12 * vuela, codo_r=30 + 12 * vuela, **a)
        bola.location = c
        bola.rotation_euler = (0.25 - max(0.0, q.y - c.y - 0.1) / R, 0.2, 0.4)
        _clave(bola, f, "location", "rotation_euler")
        for i, (r, sx, mira) in enumerate(rivales):
            _defiende(r, f, t, (f - 1) / fps, sx, mira, i)
    P_f = Vector((0, -0.35, 0))
    tomas = [(1, corte - 1, Vector((-0.9, -8.6, 1.5)), Vector((-0.35, -7.9, 1.25)), Vector((0, 0, 2.35)), Vector((0, 0, 2.3)), 33),
             (corte, frames, P_f + Vector((1.5, -8.0, 0.75)), P_f + Vector((0.6, -8.4, 0.85)), Vector((0, 0.6, 2.05)), Vector((0, -0.7, 2.1)), 33)]
    F.cortes([corte], frames)
    if (plan.get("cifra") or {}).get("valor"):
        cifra(0.0, 5.4)
    return {"tomas": tomas, "ancho": 2.4, "toma": 4, "mira_z": 2.3, "cifra_lista": True, "puntos": []}


def _defiende(r, f: int, t: float, real: float, sx: int, mira: float, i: int) -> None:
    """Agachado y con los brazos abiertos; mete el pie de adelante cuando el otro ya saltó, llega tarde y voltea a verlo."""
    s = r.s
    tarde = _suave((t - SALTO - 0.02 - 0.06 * i) / 0.24) * (1 - _suave((t - SALTO - 0.62) / 0.4))
    sigue = _suave((t - SALTO - 0.12) / 0.45)
    vaiven = math.sin(2 * math.pi * 0.55 * real + 1.7 * i)
    lado, otro = ("l", "r") if sx < 0 else ("r", "l")            # el pie que queda del lado de la cámara
    gira = Matrix.Rotation(mira, 3, "Z")
    base = r.base
    cadera = base + gira @ Vector((0.012 * s * vaiven, -0.05 * s * tarde, 0)) + Vector((0, 0, r.alto_cadera - (0.13 + 0.03 * tarde + 0.006 * vaiven) * s))
    k = 1 if lado == "l" else -1
    a = N._pierna(r, otro, cadera, mira, base + gira @ Vector((-k * 0.17 * s, 0.10 * s, 0.03 * s)))
    a.update(N._pierna(r, lado, cadera, mira, base + gira @ Vector((k * (0.17 - 0.05 * tarde) * s, (-0.10 - 0.27 * tarde) * s, (0.03 + 0.07 * tarde) * s))))
    a[f"tobillo_{lado}"] += 14 * tarde
    ve = -sx * 38 * sigue                                        # hacia la cámara, por donde se fue
    r.pose(f, pos=cadera, mira=mira, inclina=20 - 6 * tarde, cabeza=6 - 8 * sigue, cabeza_gira=ve, gira=0.25 * ve,
           **{f"brazo_{lado}": 28 - 34 * tarde + 5 * vaiven, f"brazo_{otro}": 24 + 26 * tarde - 5 * vaiven},
           abre_l=-44, abre_r=-44, codo_l=38 + 4 * vaiven, codo_r=38 - 4 * vaiven, **a)


# ---------------------------------------------------------------- la Panenka

PENAL = 11.0 * F.METRO
VUELO_PICADO = 1.28                    # lo que tarda el balón picado en llegar a la meta: sube y cae
LANZA = 0.93                           # el portero se avienta antes de que le peguen (el contacto cae en el segundo 1)


def _estirada(q, f: int, t: float, y: float) -> None:
    """El portero en el segundo `t` del cobro: listo, se avienta a su izquierda (a la derecha del cuadro), cae de lado y desde
    el pasto voltea a ver el balón que entra por donde estaba."""
    s = q.s
    u = t - LANZA
    baila = math.sin(2 * math.pi * 1.6 * t) * (1 - _suave((u + 0.35) / 0.2))
    k = max(0.0, min(1.0, u / 0.62))
    x = 0.05 * baila * s + 1.45 * s * (1 - (1 - k) ** 1.6) + 0.10 * s * _suave((u - 0.62) / 0.5)
    rueda = 91 * _suave(u / 0.42)
    piso = 0.185 * s                                             # la cadera de quien ya cayó de lado
    alto = q.alto_cadera - 0.13 * s
    if u > 0:
        v = 0.5 * T.G * 0.62 - (alto - piso) / 0.62
        alto = max(piso, alto + v * min(u, 0.62) - 0.5 * T.G * min(u, 0.62) ** 2)
    ya = _suave((u - 0.72) / 0.45)                               # en el pasto, levanta la cabeza y se apoya
    empuja = _suave((u + 0.16) / 0.12) * (1 - _suave((u - 0.02) / 0.12))
    estira = _suave((u + 0.02) / 0.22)
    a = P._piernas_plantadas(q, q.alto_cadera - (0.13 + 0.08 * empuja) * s) if u <= 0 else None
    if a is None:
        a0 = P._piernas_plantadas(q, q.alto_cadera - 0.13 * s)
        fin = dict(pierna_l=34 - 8 * ya, rodilla_l=62 - 10 * ya, tobillo_l=-20, pierna_r=-6 + 22 * ya, rodilla_r=12 + 26 * ya, tobillo_r=-28)
        a = {n: a0[n] + (fin[n] - a0[n]) * estira for n in fin}
    abrep = -12 + 9 * estira
    q.pose(f, pos=Vector((x, y, alto if u > 0 else alto - 0.08 * s * empuja)), mira=0.0, inclina=16 * (1 - estira) + 6 * ya, cabeza=-12 + 6 * ya,
           cabeza_gira=26 * estira - 74 * ya, gira=-20 * ya, brazo_l=30 + 138 * estira, brazo_r=30 + 126 * estira - 62 * ya, abre_l=-46 + 50 * estira,
           abre_r=-46 + 54 * estira - 8 * ya, codo_l=52 - 44 * estira, codo_r=52 - 40 * estira + 34 * ya, abrep_l=abrep, abrep_r=abrep, **a)
    q.raiz.rotation_euler = (0, math.radians(rueda), 0)
    q.raiz.keyframe_insert("rotation_euler", frame=f)


def panenka(plan: dict, frames: int, fps: int, cifra, objeto3d) -> dict:
    """El penal picado al centro. Primero entero y a su velocidad, desde atrás de quien cobra; luego la repetición en la
    portería: el portero ya está en el pasto y el balón entra despacio por donde estaba."""
    s = 2.2
    con_red = plan.get("porteria") != "sin_red"
    reloj, corte = lab3d.reloj_jugada("panenka", frames, fps)
    F.porteria_lejos(con_red, 0.0)
    meta = F.Y_META
    b = Vector((0.0, meta - PENAL, R))
    d = Vector((0.40, 0.917, 0.0)).normalized()
    sale = b - d * 3.25
    p = P.Personaje("prota", (sale.x, sale.y, 0), s, mira=math.atan2(d.x, -d.y), **P.prota())
    p.gestos, p.cara_actor = [(1, frames, {"l": "relajada", "r": "relajada"})], "amable"
    toca = P.patear(p, 1, fps, (sale.x, sale.y, 0), tuple(b), 0.0, R)
    P.parado(p, toca + int(0.82 * fps) + 1, max(corte, toca + int(0.82 * fps) + 2), fps, mira=math.pi)
    q = P.Personaje("portero", (0.0, meta - 0.45, 0), s * 1.03, mira=0.0, **P.otro(1))
    q.cara_actor, q.guantes, q.dedos_actor = "asombro", True, {"l": "relajada", "r": "relajada"}
    for f in range(1, frames + 1):
        _estirada(q, f, reloj[f], meta - 0.45)
    fin = (0.05, meta, 1.42 * F.METRO)
    bolas = []
    tramos = [(1, corte - 1, 1.0), (corte, frames, lab3d.LENTA["panenka"])]
    for n, (f0, f1, ritmo) in enumerate(tramos):
        o = _balon(plan, objeto3d, "balon_gol" if n else "balon_penal")
        bolas.append(o)
        o.location = b
        _clave(o, f0, "location", "rotation_euler")
        for f in range(f0, f1 + 1):
            t = reloj[f] - (toca - 1) / fps
            k = max(0.0, min(1.0, t / VUELO_PICADO))
            o.location = b if t <= 0 else T.balistica(tuple(b), fin, k * VUELO_PICADO, VUELO_PICADO)
            o.rotation_euler = (4.0 * k * VUELO_PICADO, 0.2, 0.3)       # gira hacia atrás: así se pica
            _clave(o, f, "location", "rotation_euler")
        llega = next((f for f in range(f0, f1 + 1) if reloj[f] - (toca - 1) / fps >= VUELO_PICADO), None)
        if llega and con_red:
            _a_la_red(o, b, fin, llega, f0, f1, fps / ritmo)
    _luces(b.y)
    F.solo_en([p, bolas[0]], 1, corte - 1)
    F.solo_en([bolas[1]], corte, frames)
    tomas = [(1, corte - 1, Vector((1.0, b.y - 11.0, 3.5)), Vector((1.0, b.y - 10.0, 3.3)), Vector((-0.5, meta, 3.0)), Vector((0.1, meta, 3.2)), 36),
             (corte, frames, Vector((-1.6, meta - 14.2, 1.5)), Vector((-0.9, meta - 13.2, 1.7)), Vector((2.1, meta, 2.7)), Vector((2.1, meta, 2.5)), 30)]
    F.cortes([corte], frames)
    if (plan.get("cifra") or {}).get("valor"):
        cifra(0.0, 5.4)
    return {"tomas": tomas, "ancho": 2.4, "toma": 4, "mira_z": 2.6, "cifra_lista": True, "puntos": []}


def _luces(y: float) -> None:
    """Las luces de la escena alumbran el centro; aquí la jugada pasa lejos: un juego va con quien cobra y otro a la portería."""
    for o in [o for o in bpy.context.scene.objects if o.type == "LIGHT" and o.data.type == "AREA"]:
        otra = o.copy()
        otra.data = o.data.copy()
        bpy.context.collection.objects.link(otra)
        otra.location.y += F.Y_META - 2.0
        otra.data.energy *= 0.95
        o.location.y += y


def _a_la_red(o, desde, fin, llega: int, f0: int, f1: int, fps: float) -> None:
    """Del cuadro en que cruza la meta en adelante: empuja la red, cae y bota (escena3d.gol_en_red). A `fps` más alto, más
    despacio: es la repetición."""
    red = bpy.data.objects["red_fondo"]
    gancho = red.modifiers["gancho"]
    casa = red.matrix_world.translation.copy()
    gancho.object.location = casa
    info = {"red": red, "gancho": gancho.object, "y_linea": F.Y_META, "y_red": casa.y, "pos": (0, F.Y_META, 0)}
    n = max(2, int(0.1 * fps))
    ini = T.balistica(tuple(desde), fin, VUELO_PICADO - n / fps, VUELO_PICADO)
    if llega - n <= f0:
        return
    E.gol_en_red(o, info, ini, fin, llega - n, n / fps, fps, f1, R)
    gancho.falloff_radius = 2.6
    gancho.object.location = casa
    if f1 < bpy.context.scene.frame_end:                         # en el corte la red ya está quieta para la repetición
        gancho.object.keyframe_insert("location", frame=f1 + 1)


# ---------------------------------------------------------------- la chilena

MIRA = math.pi / 2 - 0.30              # de perfil a la cámara, con la cara un poco hacia ella
DESPEGA, CAE = -0.34, 0.50             # segundos desde el golpe


def _plano(t: float, p) -> dict:
    """La pose de quien hace la chilena, en segundos desde el golpe: espera el balón, se agacha, sube primero la rodilla
    izquierda, y al bajarla como tijera la derecha le pega por arriba de su cabeza; cae sobre la espalda y se sienta a festejar."""
    listo = dict(acostado=0, pierna_l=6, rodilla_l=12, pierna_r=-6, rodilla_r=12, tobillo_l=6, tobillo_r=18, brazo_l=22, brazo_r=14, abre_l=-24,
                 abre_r=-24, codo_l=35, codo_r=35, inclina=4, cabeza=-22)
    acostado = dict(acostado=-90, pierna_l=48, rodilla_l=92, tobillo_l=44, pierna_r=38, rodilla_r=70, tobillo_r=32, brazo_l=-8, brazo_r=-8,
                    abre_l=-58, abre_r=-58, codo_l=12, codo_r=12, inclina=8, cabeza=14)
    sentado = dict(acostado=-14, pierna_l=62, rodilla_l=48, tobillo_l=-10, pierna_r=74, rodilla_r=26, tobillo_r=-12, brazo_l=158, brazo_r=158,
                   abre_l=20, abre_r=20, codo_l=22, codo_r=22, inclina=6, cabeza=-10)
    return P._entre([
        (-1.30, listo),
        (-0.72, {**listo, "brazo_l": 30, "brazo_r": 26}),
        (-0.46, dict(listo, acostado=-5, pierna_l=52, rodilla_l=86, tobillo_l=34, pierna_r=44, rodilla_r=80, tobillo_r=36, brazo_l=-34, brazo_r=-34, inclina=20)),
        (DESPEGA, dict(listo, acostado=-20, pierna_l=48, rodilla_l=62, tobillo_l=-8, pierna_r=-8, rodilla_r=8, tobillo_r=-16, brazo_l=60, brazo_r=48, inclina=2)),
        (-0.14, dict(acostado=-62, pierna_l=92, rodilla_l=42, tobillo_l=-24, pierna_r=14, rodilla_r=64, tobillo_r=-34, brazo_l=34, brazo_r=28, abre_l=-62,
                     abre_r=-62, codo_l=28, codo_r=28, inclina=8, cabeza=6)),
        (0.0, dict(acostado=-92, pierna_l=34, rodilla_l=46, tobillo_l=-28, pierna_r=94, rodilla_r=6, tobillo_r=-34, brazo_l=4, brazo_r=2, abre_l=-74,
                   abre_r=-74, codo_l=16, codo_r=16, inclina=12, cabeza=24)),
        (0.16, dict(acostado=-104, pierna_l=22, rodilla_l=52, tobillo_l=-26, pierna_r=112, rodilla_r=22, tobillo_r=-30, brazo_l=-14, brazo_r=-14, abre_l=-66,
                    abre_r=-66, codo_l=14, codo_r=14, inclina=14, cabeza=20)),
        (CAE, {**acostado, "pierna_r": 58, "rodilla_r": 60, "cabeza": 22}),
        (0.78, acostado), (1.02, acostado), (1.55, sentado), (6.0, sentado)], t)


def _planta(p) -> float:
    """La altura de lo más bajo de sus pies (punta o talón) sobre el pasto en la pose de ahora; negativa si se hunden."""
    bpy.context.view_layer.update()
    return min((p.j[f"tobillo_{lado}"].matrix_world @ Vector((0, y * p.s, -0.035 * p.s))).z for lado in "lr" for y in (-0.15, 0.05))


def _hundidos(p) -> list:
    """Los lados cuyo pie (la punta o el talón) queda debajo del pasto en la pose de ahora."""
    bpy.context.view_layer.update()
    out = []
    for lado in "lr":
        m = p.j[f"tobillo_{lado}"].matrix_world
        if min((m @ Vector((0, y * p.s, -0.035 * p.s))).z for y in (-0.15, 0.05)) < 0:
            out.append(lado)
    return out


def _altura(t: float, p) -> float:
    """La cadera sobre el pasto: de pie, agachado, en el aire con la gravedad del mundo, de espaldas y sentado."""
    s, de_pie = p.s, p.alto_cadera
    espalda, sentado = 0.17 * s, 0.175 * s
    if t < DESPEGA:
        return de_pie - 0.02 * s - 0.17 * s * math.sin(math.pi * max(0.0, min(1.0, (t + 0.72) / (0.72 + DESPEGA)))) ** 1.5
    if t < CAE:
        dur = CAE - DESPEGA
        return T.balistica((0, 0, de_pie - 0.02 * s), (0, 0, espalda), t - DESPEGA, dur)[2]
    golpe = 0.03 * s * math.exp(-(t - CAE) / 0.08) * math.sin((t - CAE) * 26)
    return espalda + golpe + (sentado - espalda) * _suave((t - 1.02) / 0.5)


def chilena(plan: dict, frames: int, fps: int, cifra, objeto3d) -> dict:
    """De espaldas a donde manda el balón, en el aire y con cámara lenta en el golpe. Cae sobre la espalda y festeja sentado."""
    s = 2.2
    reloj, _ = lab3d.reloj_jugada("chilena", frames, fps)
    frente = Vector((math.sin(MIRA), -math.cos(MIRA), 0))
    x0 = Vector((0.55, 0.0, 0.0))
    p = P.Personaje("prota", tuple(x0), s, mira=MIRA, **P.prota())
    p.gestos = [(1, frames, {"l": "relajada", "r": "relajada"})]
    p.cara_actor = "seria"

    def pon(f: int, t: float) -> None:
        a = _plano(t, p)
        atras = 0.55 * _suave((t - DESPEGA) / (CAE - DESPEGA))
        vivo = math.sin(2 * math.pi * 0.7 * t)
        fiesta = _suave((t - 1.5) / 0.3)
        a["brazo_l"] += (2.5 + 7 * fiesta) * vivo
        a["brazo_r"] += (2.5 + 7 * fiesta) * vivo
        a["cabeza_gira"] = -44 * fiesta
        z = _altura(t, p)
        if t < DESPEGA:                                          # parado o agachado, los pies siguen en el pasto
            k = _suave((t + 0.40) / 0.06)
            planta = P._piernas_plantadas(p, z)
            a.update({n: planta[n] + (a[n] - planta[n]) * k for n in planta})
        for _ in range(30):
            p.pose(f, pos=x0 - frente * atras + Vector((0, 0, z)), mira=MIRA, **a)
            hundidos = _hundidos(p) if t > CAE else []
            if not hundidos:
                break
            for lado in hundidos:                                # en el pasto, los talones se apoyan: no se entierran
                a[f"pierna_{lado}"] += 2.5

    pon(1, 0.0)                                                  # el golpe, para saber dónde está el pie
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    tob = p.j["tobillo_r"].matrix_world
    empeine = tob.to_3x3() @ Vector((0, -0.08 * s, 0.045 * s))
    toque = tob.translation + empeine - frente * (0.80 * R) + Vector((0, 0, 0.45 * R))
    for f in range(1, frames + 1):
        pon(f, reloj[f])
    bola = _balon(plan, objeto3d)
    ini, llega = toque + frente * 9.0 + Vector((0, -1.2, 0.6)), 1.15
    for f in range(1, frames + 1):
        t = reloj[f]
        if t <= 0:
            bola.location = T.balistica(tuple(ini), tuple(toque), max(0.0, t + llega), llega)
        else:
            bola.location = toque - frente * 15.0 * t + Vector((0, 0, 3.4 * t - 0.5 * T.G * t * t))
            bola.location.z = max(R, bola.location.z)
        bola.rotation_euler = (0.3, 5.0 * t if t < 0 else -11.0 * t, 0.4)
        _clave(bola, f, "location", "rotation_euler")
    p.caras = [(1, "seria"), (next((f for f in range(1, frames + 1) if reloj[f] > 1.2), frames), "risa")]
    grande = bool((plan.get("cifra") or {}).get("valor"))
    if grande:
        cifra(0.0, 5.75)
    baja = next((f for f in range(1, frames + 1) if reloj[f] > 0.45), frames)
    lejos, z = (11.6, 3.75) if grande else (9.6, 2.9)
    tomas = [(1, baja, Vector((-0.9, -lejos - 0.5, 1.7)), Vector((0.5, -lejos, 1.35)), Vector((0.0, 0, z)), Vector((0.0, 0, z)), 32),
             (baja + 1, frames, Vector((0.5, -lejos, 1.35)), Vector((0.8, -lejos + 0.5, 1.5)), Vector((0.0, 0, z)), Vector((0.1, 0, z - 0.1)), 32)]
    return {"tomas": tomas, "ancho": 2.6, "toma": 4, "mira_z": z, "cifra_lista": True, "puntos": []}


# ---------------------------------------------------------------- la maroma (el festejo de Hugo Sánchez)

BRINCA, VUELTA = 0.78, 0.70            # segundo en que despega y lo que dura en el aire
CAYO = BRINCA + VUELTA
PUNO = CAYO + 0.62                     # segundo en que ya está de pie, con el puño al aire


def _maroma_pose(t: float) -> dict:
    """La pose en el segundo `t`, sin las piernas de cuando está en el piso: brazos atrás, arriba con el salto, encogido a
    media vuelta, abierto para caer y el puño al aire."""
    firme = dict(inclina=3, cabeza=-4, brazo_l=10, brazo_r=10, abre_l=-20, abre_r=-20, codo_l=24, codo_r=24)
    bajo = dict(inclina=34, cabeza=-22, brazo_l=-52, brazo_r=-52, abre_l=-14, abre_r=-14, codo_l=10, codo_r=10)
    arriba = dict(inclina=-4, cabeza=-10, brazo_l=168, brazo_r=168, abre_l=8, abre_r=8, codo_l=12, codo_r=12)
    bola = dict(inclina=40, cabeza=26, brazo_l=62, brazo_r=62, abre_l=-20, abre_r=-20, codo_l=36, codo_r=36)
    abre = dict(inclina=16, cabeza=8, brazo_l=72, brazo_r=72, abre_l=-34, abre_r=-34, codo_l=14, codo_r=14)
    cae = dict(inclina=34, cabeza=-16, brazo_l=70, brazo_r=70, abre_l=-32, abre_r=-32, codo_l=22, codo_r=22)
    puno = dict(inclina=-3, cabeza=-10, brazo_l=14, brazo_r=160, abre_l=-22, abre_r=24, codo_l=46, codo_r=16)
    dobla = {**puno, "brazo_r": 126, "abre_r": 12, "codo_r": 74}
    return P._entre([(0.0, firme), (0.18, firme), (0.52, bajo), (BRINCA, arriba), (BRINCA + 0.34 * VUELTA, bola), (BRINCA + 0.66 * VUELTA, bola),
                     (BRINCA + 0.90 * VUELTA, abre), (CAYO + 0.13, cae), (CAYO + 0.44, {**dobla, "brazo_r": 70}), (PUNO, puno),
                     (PUNO + 0.24, dobla), (PUNO + 0.46, puno), (PUNO + 0.72, dobla), (PUNO + 0.94, puno), (PUNO + 9.0, puno)], t)


def _maroma_piernas(k: float) -> dict:
    """Las piernas en el aire (`k` de 0 a 1): estiradas al salir, al pecho en la vuelta y buscando el piso al final."""
    estira = dict(pierna_l=-4, pierna_r=-4, rodilla_l=6, rodilla_r=6, tobillo_l=-38, tobillo_r=-38, abrep_l=-3, abrep_r=-3)
    bola = dict(pierna_l=112, pierna_r=108, rodilla_l=122, rodilla_r=118, tobillo_l=-22, tobillo_r=-22, abrep_l=-7, abrep_r=-7)
    busca = dict(pierna_l=34, pierna_r=32, rodilla_l=30, rodilla_r=28, tobillo_l=-4, tobillo_r=-4, abrep_l=-5, abrep_r=-5)
    return P._entre([(0.0, estira), (0.14, estira), (0.36, bola), (0.66, bola), (0.90, busca), (1.0, busca)], k)


def _vuelta(k: float) -> float:
    """Cuánto ha girado (grados, hacia atrás): despacio al salir y al caer, rápido mientras va encogido."""
    return -4 - 348 * (k - 0.48 * math.sin(2 * math.pi * k) / (2 * math.pi))


def maroma(plan: dict, frames: int, fps: int, cifra, objeto3d) -> dict:
    """El gol ya cayó: el balón está en la red. Se agacha, salta girando hacia atrás, cae con las rodillas dobladas y levanta
    el puño; luego, la misma vuelta en cámara lenta y de perfil."""
    s = 2.2
    reloj, corte = lab3d.reloj_jugada("maroma", frames, fps)
    con_red = plan.get("porteria") != "sin_red"
    F.porteria_de_fondo(1, con_red)
    mira = 0.62
    frente = Vector((math.sin(mira), -math.cos(mira), 0))
    sitio = frente * 0.35
    p = P.Personaje("prota", tuple(sitio), s, mira=mira, **P.prota())
    cierra = lambda a: next((f for f in range(1, frames + 1) if reloj[f] >= a), frames)      # noqa: E731
    puno = cierra(CAYO + 0.25)
    p.gestos = [(1, max(1, puno - 1), {"l": "relajada", "r": "relajada"}), (puno, max(puno, min(frames, corte - 1)), {"l": "puno", "r": "puno"})]
    if corte <= frames:
        p.gestos.append((corte, frames, {"l": "relajada", "r": "relajada"}))
    p.caras = [(1, "amable"), (cierra(CAYO + 0.1), "risa")]
    sale, llega = p.alto_cadera + 0.035 * s, p.alto_cadera - 0.10 * s

    def pon(f: int, t: float) -> None:
        a = _maroma_pose(t)
        k = (t - BRINCA) / VUELTA
        vivo = math.sin(2 * math.pi * 0.6 * t)
        atras, giro = 0.0, 0.0
        if k < 0:
            baja = _suave((t - 0.18) / 0.34) * (1 - _suave((t - 0.56) / (BRINCA - 0.56)))
            # se estira hasta la altura con que despega: le faltaba 0.012, y en cámara lenta la cadera daba un brinco (176)
            estira = _suave((t - 0.66) / (BRINCA - 0.66))
            z = p.alto_cadera - (0.012 * (1 - estira) + 0.17 * baja) * s + 0.035 * s * estira
            a.update(P._piernas_plantadas(p, min(z, p.alto_cadera - 0.004 * s)))
            punta = 38 * _suave((t - 0.66) / (BRINCA - 0.66))           # al final empuja con la punta
            a["tobillo_l"] -= punta
            a["tobillo_r"] -= punta
            giro = -4 * _suave((t - 0.62) / (BRINCA - 0.62))
        elif k <= 1:
            z = T.balistica((0, 0, sale), (0, 0, llega), k * VUELTA, VUELTA)[2]
            # ya abierto, las piernas buscan la pose con que pisan: si la tomaban hasta tocar el pasto, daban un brinco de 11
            # grados en un cuadro (176, escenas 0 y 3, 1 ene)
            aire, pisa, j = _maroma_piernas(k), P._piernas_plantadas(p, llega), _suave((k - 0.72) / 0.28)
            a.update({n: v + (pisa.get(n, v) - v) * j for n, v in aire.items()})
            giro, atras = _vuelta(k), 0.55 * k
        else:
            u = t - CAYO
            hondo = 0.10 + 0.09 * math.sin(math.pi * min(1.0, u / 0.24)) if u < 0.12 else 0.19 * (1 - _suave((u - 0.12) / 0.42))
            z = p.alto_cadera - (0.012 + hondo * (1 - 0.012 / 0.19)) * s + 0.006 * s * vivo
            a.update(P._piernas_plantadas(p, min(z, p.alto_cadera - 0.004 * s)))
            a["abrep_l"] = a["abrep_r"] = -5
            giro, atras = -352 - 8 * _suave(u / 0.16), 0.55
        for _ in range(4):                       # los pies nunca entran en el pasto: sube justo lo que falta, sin escalones
            p.pose(f, pos=sitio - frente * atras + Vector((0, 0, z)), mira=mira, acostado=giro, **a)
            falta = -_planta(p)
            if falta <= 1e-4 * s:
                break
            z += falta

    for f in range(1, frames + 1):
        pon(f, reloj[f])
    o = _balon(plan, objeto3d, "balon_en_la_red")
    o.location, o.rotation_euler = (1.5, 6.3, R), (0.4, 0.2, 0.5)
    grande = bool((plan.get("cifra") or {}).get("valor"))
    if grande:
        cifra(0.0, 6.9)
    alto = 2.95 if not grande else 3.8
    c = sitio - frente * 0.3
    d = 7.5 if not grande else 11.0
    perfil = c - Vector((math.cos(mira), math.sin(mira), 0)) * (d - 0.3)      # de perfil: la cámara queda a la derecha de quien salta
    fin = min(frames, corte - 1)
    tomas = [(1, fin, Vector((c.x - 0.7, c.y - d, 1.5)), Vector((c.x - 0.2, c.y - d + 0.7, 1.35)), Vector((c.x, 0, alto)), Vector((c.x, 0, alto - 0.35)), 32)]
    if corte <= frames:
        frente_cam = (perfil - c).normalized()
        perfil = c + (frente_cam + Vector((0, -0.9, 0))).normalized() * d
        tomas.append((corte, frames, perfil + Vector((0, 0, 1.0)), perfil + Vector((0.5, 0, 1.2)), Vector((c.x, c.y, alto)), Vector((c.x, c.y, alto)), 32))
        F.cortes([corte], frames)
    return {"tomas": tomas, "ancho": 2.6, "toma": 4, "mira_z": alto, "cifra_lista": True, "puntos": []}


HACE = {"cuauhtemina": cuauhtemina, "panenka": panenka, "chilena": chilena, "maroma": maroma}
