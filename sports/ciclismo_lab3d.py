"""El ciclismo del laboratorio 3D (ver sports/lab3d.py): la moto que guía el keirin, los ciclistas con casco y las manos
cerradas en el manubrio, y las tomas de tres cuartos que los siguen.

Crítica del 25 dic (guion 099): el Short de la moto salía sin moto, las cinco escenas eran la misma toma de lado, las manos
iban abiertas encima del manubrio y nadie llevaba casco. Todo cuelga del mundo que se mueve (escena3d._mundo_movil).
"""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

import sports.personaje3d as P
from sports import futbol_lab3d as F
from sports import manos_lab3d
from sports import modelos_lab3d as M
from sports import sets_lab3d as S
from sports import tiempos as T
from sports import velodromo_lab3d as V

E = None                                 # el módulo escena3d que corre (lo pone escena_lab3d.escena)
cuerpo = None                            # las medidas de quien va a actuar a cada muñeco (lo pone escena_lab3d)
ESCALA = 2.0
RADIO_MOTO = 0.64                        # llanta de la moto
EJES = (-1.4, 1.5)
MANGO = 0.05                             # radio del puño del manubrio
AGARRE_BICI, AGARRE_MOTO = 0.4, 0.56     # a qué distancia del centro va cada mano
MANUBRIO_MOTO = (0.5, 2.28)
ASIENTO_MOTO = (-0.5, 1.74)
ESTRIBO = (0.08, 0.62)
ESPALDA = 64                             # el actor tiene los brazos más cortos que el muñeco: agachado sí llega


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- la moto

def _arco(cx: float, cz: float, r0: float, r1: float, a0: float, a1: float, n: int = 22) -> list:
    """Contorno de una salpicadera: la franja entre dos círculos, de `a0` a `a1` grados."""
    p = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    return [(cx + r1 * math.cos(a), cz + r1 * math.sin(a)) for a in p] + [(cx + r0 * math.cos(a), cz + r0 * math.sin(a)) for a in reversed(p)]


def motocicleta():
    """Moto ligera, a la escala de los ciclistas (x hacia adelante). Regresa (padre, ruedas)."""
    papa = bpy.data.objects.new("moto", None)
    bpy.context.collection.objects.link(papa)
    pintura = E.material("lab_moto", (0.012, 0.05, 0.2), 0.22, 0.25)
    franja = E.material("lab_moto_f", (1.0, 0.45, 0.01), 0.3)
    hule, piel = E.material("lab_moto_h", (0.018, 0.018, 0.02), 0.75), E.material("lab_moto_p", (0.03, 0.025, 0.025), 0.5)
    acero, motor = E.material("lab_moto_a", (0.72, 0.74, 0.78), 0.22, 1.0), E.material("lab_moto_m", (0.16, 0.165, 0.18), 0.42, 0.7)
    fijas, ruedas = [], []
    de_lado = (math.radians(90), 0, 0)
    for x in EJES:
        bpy.ops.mesh.primitive_torus_add(major_radius=RADIO_MOTO - 0.13, minor_radius=0.13, location=(0, 0, 0), rotation=de_lado,
                                         major_segments=56, minor_segments=18)
        partes = [S._pon(bpy.context.object, "llanta", hule)]
        bpy.ops.mesh.primitive_torus_add(major_radius=0.4, minor_radius=0.04, location=(0, 0, 0), rotation=de_lado, major_segments=48)
        partes.append(S._pon(bpy.context.object, "rin", acero))
        for sy in (-1, 1):                                                  # disco de freno
            bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=0.02, location=(0, sy * 0.1, 0), rotation=de_lado, vertices=40)
            partes.append(S._pon(bpy.context.object, "disco_freno", acero))
        partes.append(S.tubo("maza", (0, -0.15, 0), (0, 0.15, 0), 0.07, motor))
        for k in range(5):
            a = 2 * math.pi * k / 5
            partes.append(S.tubo("rayo", (0, 0, 0), (0.4 * math.cos(a), 0, 0.4 * math.sin(a)), 0.045, motor))
        r = S._juntar(partes, "moto_rueda", (x, 0, RADIO_MOTO))
        r["sin_choque"] = 1
        ruedas.append(r)
        for k in range(10):                                                 # dibujo de la llanta: se ve que gira
            a = 2 * math.pi * k / 10
            t = S.caja("taco", (0.635 * math.cos(a), 0, 0.635 * math.sin(a)), (0.03, 0.17, 0.06), hule, 0.006, rot=(0, -a, 0))
            t.parent = r
    xa, xd = EJES
    z = RADIO_MOTO
    # carrocería: colín, asiento, tanque y tapas laterales
    fijas.append(S._placa("salpicadera", _arco(xd, z, 0.7, 0.76, 35, 150), 0.3, pintura, 0.02))
    fijas.append(S._placa("salpicadera", _arco(xa, z, 0.72, 0.78, 40, 165), 0.3, pintura, 0.02))
    fijas.append(S._placa("colin", [(-0.35, 1.42), (-1.2, 1.46), (-2.0, 1.72), (-2.02, 1.8), (-1.25, 1.66), (-0.35, 1.6)], 0.34, pintura, 0.05))
    fijas.append(S._placa("tapa", [(-0.75, 1.42), (-0.62, 1.0), (-0.1, 0.92), (0.1, 1.42)], 0.42, pintura, 0.05))
    asiento = S._placa("asiento", [(0.02, 1.62), (-0.5, 1.56), (-1.3, 1.64), (-1.62, 1.78), (-1.58, 1.88), (-1.2, 1.8), (-0.55, 1.7), (0.0, 1.76)], 0.44, piel, 0.07)
    fijas.append(asiento)
    tanque = S._juntar([M._bola((0.42, 0, 1.72), (0.52, 0.25, 0.25)), M._bola((0.12, 0, 1.68), (0.3, 0.19, 0.2)), M._bola((0.62, 0, 1.74), (0.34, 0.24, 0.24))],
                       "tanque", (0, 0, 0))
    tanque.data.materials.clear()
    tanque.data.materials.append(pintura)
    fijas.append(tanque)
    for sy in (-1, 1):                                                      # la franja amarilla de la guía
        fijas.append(S._placa("franja", [(0.08, 1.64), (0.8, 1.72), (0.86, 1.8), (0.1, 1.72)], 0.03, franja, 0.008, sy * 0.25))
    # motor, cuadro y escape
    fijas.append(S.caja("carter", (0.05, 0, 0.74), (0.86, 0.44, 0.42), motor, 0.1))
    fijas.append(S.caja("cilindro", (0.3, 0, 1.14), (0.36, 0.36, 0.52), motor, 0.05, rot=(0, math.radians(14), 0)))
    for k in range(5):
        fijas.append(S.caja("aleta", (0.24 + 0.024 * k, 0, 0.98 + 0.085 * k), (0.44, 0.44, 0.025), acero, 0.008, rot=(0, math.radians(14), 0)))
    for sy in (-1, 1):
        fijas.append(S.tubo("tijera", (-0.35, sy * 0.2, 0.75), (xa, sy * 0.2, z), 0.05, motor))
        fijas.append(S.tubo("amortiguador", (-0.72, sy * 0.24, 1.4), (xa + 0.1, sy * 0.24, z + 0.1), 0.05, franja))
        fijas.append(S.tubo("horquilla", (xd, sy * 0.19, z), (0.93, sy * 0.19, 2.08), 0.05, acero))
        fijas.append(S.tubo("horquilla_b", (xd - 0.02, sy * 0.19, z + 0.05), (xd - 0.24, sy * 0.19, z + 0.62), 0.07, motor))
        fijas.append(S.tubo("estribo", (ESTRIBO[0], sy * 0.18, ESTRIBO[1] - 0.05), (ESTRIBO[0], sy * 0.5, ESTRIBO[1] - 0.05), 0.04, hule))
    escape = [(0.45, -0.2, 1.05), (0.66, -0.25, 0.8), (0.5, -0.28, 0.5), (0.0, -0.31, 0.46), (-0.6, -0.33, 0.5)]
    fijas.append(M._cuerda(escape, 0.05, acero))
    fijas.append(S.tubo("mofle", (-0.6, -0.34, 0.5), (-1.75, -0.38, 0.66), 0.115, acero))
    fijas.append(S.tubo("mofle_b", (-1.74, -0.38, 0.66), (-1.78, -0.38, 0.665), 0.075, hule))
    # faro, tablero, manubrio con sus puños y espejos
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(1.1, 0, 1.96), segments=32, ring_count=20)
    faro = S._pon(bpy.context.object, "faro", pintura)
    faro.scale = (0.85, 1, 1)
    fijas.append(faro)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.165, location=(1.2, 0, 1.96), segments=32, ring_count=20)
    luz = S._pon(bpy.context.object, "faro_luz", E.material("lab_moto_luz", (1.0, 0.93, 0.75), 0.2, emision=2.2))
    luz.scale = (0.5, 1, 1)
    fijas.append(luz)
    x, zm = MANUBRIO_MOTO
    fijas.append(M._cuerda([(x, -0.74, zm), (x, -0.42, zm), (0.84, -0.16, zm - 0.12), (0.84, 0.16, zm - 0.12), (x, 0.42, zm), (x, 0.74, zm)], 0.032, acero))
    for sy in (-1, 1):
        fijas.append(S.tubo("puno", (x, sy * 0.44, zm), (x, sy * 0.75, zm), MANGO, hule))
        fijas.append(S.tubo("espejo_v", (x + 0.05, sy * 0.42, zm), (x + 0.12, sy * 0.74, zm + 0.2), 0.016, acero))
        fijas.append(S.caja("espejo", (x + 0.12, sy * 0.8, zm + 0.24), (0.04, 0.24, 0.13), motor, 0.018))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(-2.02, 0, 1.74))
    fijas.append(S._pon(bpy.context.object, "calavera", E.material("lab_moto_roja", (0.9, 0.01, 0.01), 0.3, emision=0.8)))
    for o in fijas:
        o["sin_choque"] = 1
        for pol in o.data.polygons if o.type == "MESH" else ():
            pol.use_smooth = True
    for o in fijas + ruedas:
        o.parent = papa
    return papa, ruedas


def _punos(p, bar, cada_lado: float, cuadros) -> None:
    """Las dos manos cierran el puño alrededor del manubrio: se guarda por dónde va cada uno (`bar(f)` = su centro) y el
    actor las pone al final (actuacion_lab3d.agarrar). Cómo lo empuña (dónde va la palma y hacia dónde el codo) se escoge
    con las medidas de quien lo va a actuar (`manos_lab3d.en_la_barra`), viendo el manubrio desde su torso: antes era un
    solo agarre para todos, con los dedos levantados, y a quien actúa la muñeca le quedaba de 58 a 67 grados hacia el
    dorso (lista del 28 dic, 4; control del 29 dic)."""
    sc = bpy.context.scene
    rutas = {lado: {f: (bar(f) + Vector((0, sx * cada_lado, 0)), Matrix.Identity(3)) for f in cuadros} for lado, sx in (("l", 1), ("r", -1))}
    pasos = {"l": [], "r": []}
    for f in list(cuadros)[::6]:
        sc.frame_set(f)
        bpy.context.view_layer.update()
        al_torso = p.torso.matrix_world.inverted()
        visto = [tuple(fila) for fila in al_torso.to_3x3().normalized()]
        for lado in "lr":
            pasos[lado].append((tuple(al_torso @ rutas[lado][f][0] / p.s), visto))
    sc.frame_set(1)
    asi = manos_lab3d.en_la_barra(cuerpo(p), pasos, MANGO / p.s)
    p.agarres = [{"ruta": rutas[lado], "r": MANGO, "manos": {lado: asi["manos"][lado]}, "polos": {lado: asi["polos"][lado]}, "dedos": "manubrio"}
                 for lado in "lr"]


def manejar(p, f: int, base: Vector, t: float) -> None:
    """Quien guía: sentado, con los pies en los estribos y las manos en el manubrio; voltea a ver al grupo de vez en cuando."""
    s = p.s
    hx, hz = ASIENTO_MOTO[0], ASIENTO_MOTO[1] + 0.13 * s
    inclina = 21 + 0.8 * math.sin(2.3 * t)
    a = {}
    for lado in "lr":
        linea, ab, dob = P._ik(p.muslo_l, p.pierna_l, ESTRIBO[0] - 0.05 * s - hx, (hz - 0.04 * s) - (ESTRIBO[1] + 0.085 * s))
        muslo = linea + ab
        a.update({f"pierna_{lado}": math.degrees(muslo), f"rodilla_{lado}": math.degrees(dob), f"tobillo_{lado}": math.degrees(dob - muslo),
                  f"abrep_{lado}": -9})
    raiz = Vector((hx, 0, hz))
    al_torso = (Matrix.Rotation(math.radians(90), 3, "Z") @ Matrix.Rotation(math.radians(inclina), 3, "X")).transposed()
    for lado, sx in (("l", 1), ("r", -1)):
        mano = Vector((MANUBRIO_MOTO[0] - 0.07 * s, sx * AGARRE_MOTO, MANUBRIO_MOTO[1] + 0.035 * s))
        _, (a[f"eul_hombro_{lado}"], a[f"eul_codo_{lado}"]) = P._brazo_hacia(s, sx, al_torso @ (mano - raiz), None, polo=(sx * 0.8, 0.3, -0.5))
    ve = math.exp(-((t - 1.7) / 0.5) ** 2) + math.exp(-((t - 4.6) / 0.5) ** 2)
    p.pose(f, pos=base + raiz, mira=math.pi / 2, inclina=inclina, cabeza=-15 + 2 * math.sin(1.9 * t), cabeza_gira=-48 * ve - 6, **a)


# ---------------------------------------------------------------- el grupo

# (x, y) de cada quien: la moto adelante y los demás en fila, cada uno un poco a un lado para que se le vea la cara
CON_MOTO = ((-1.75, -0.75), (-4.1, 0.75))
SIN_MOTO = ((0.55, -0.85), (-1.75, 1.15), (-3.6, -1.0))
SOLO = ((-0.35, -0.85),)
# «muy pegados»: la rueda de cada quien a un palmo de la de adelante y los hombros casi juntos, con gente adelante, atrás y al lado
PELOTON = ((0.30, -0.95), (1.75, 0.35), (-1.45, 0.25), (-3.15, -0.95), (0.10, 1.65))


def _toma(c: Vector, ang0: float, ang1: float, d0: float, d1: float, alto0: float, alto1: float, f0: int, f1: int, lente: float = 30):
    """Una toma que sigue al grupo: `ang` es cuánto se adelanta la cámara (0 = de lado, 1.57 = de frente)."""
    def donde(a, d, z):
        return Vector((c.x + d * math.sin(a), c.y - d * math.cos(a), z))
    return (f0, f1, donde(ang0, d0, alto0), donde(ang1, d1, alto1), c, c + Vector((0, 0, 0.05)), lente)


def ritmo(plan: dict) -> tuple[float, float]:
    """Con qué velocidad empieza y acaba la escena, en partes de la de siempre: si la cifra es una velocidad, se nota."""
    c = plan.get("cifra") or {}
    try:
        kmh = float(str(c.get("valor", "")).replace(",", "."))
    except ValueError:
        kmh = 0
    if "KM/H" not in str(c.get("etiqueta", "")).upper() or not kmh:
        return 1.0, 1.0
    if plan.get("moto") and kmh > 40:                 # «va acelerando poco a poco»
        return 0.75, 1.4
    k = max(0.75, min(1.4, kmh / 38))
    return k, k


def carrera(plan: dict, frames: int, fps: int, cifra) -> dict:
    """El grupo en marcha. `plan["moto"]`: True, la moto va adelante y nadie la rebasa; «se aparta», sale de la fila y los
    ciclistas aceleran. `cifra(x, piso)` pone el número y regresa la altura de arriba."""
    moto = plan.get("moto")
    mundo = bpy.data.objects["mundo"]
    v0 = T.VEL_REAL["ciclismo"] * ESCALA
    en_pista = plan.get("velodromo")
    ka, kb = V.ritmo(plan) if en_pista and not moto else ritmo(plan)
    dist = [0.0, 0.0]
    for f in range(2, frames + 1):
        dist.append(dist[-1] + v0 * (ka + (kb - ka) * _suave(f / frames)) / fps)
    for f in range(1, frames + 1):
        mundo.location = (-dist[f], 0, 0)
        mundo.keyframe_insert("location", frame=f)
    for c in E.curvas(mundo):
        for k in c.keyframe_points:
            k.interpolation = "LINEAR"
    if en_pista:
        V.pista(en_pista == "aire_libre")
    _cielo()
    todos = range(1, frames + 1)
    juntos = bool(plan.get("peloton")) and not moto
    sitios = CON_MOTO if moto is True else SIN_MOTO[:2] if moto else PELOTON if juntos else SOLO if plan.get("solo") else SIN_MOTO
    if moto:                                          # al apartarse la moto, los ciclistas se le van encima a la cámara
        sitios = [(x - 0.05, y) for x, y in sitios] if moto == "se aparta" else sitios
    for i, (x0, y0) in enumerate(sitios):
        p = P.Personaje(f"ciclista{i}", (x0, y0, 0), ESCALA, mira=math.pi / 2, **(P.prota() if i == 0 else P.otro(i)))
        p.casco = True
        p.cara_actor = "amable" if i == 0 else "sonrisa"
        bici, ruedas = P.bicicleta(((0.85, 0.1, 0.1), (0.1, 0.3, 0.9), (0.95, 0.6, 0.05), (0.75, 0.77, 0.8), (0.05, 0.42, 0.25))[i % 5])
        if en_pista:
            V.manubrio(bici)
            V.bici_fija(bici, ruedas)
        else:
            _manubrio_de_ruta(bici)
        lugar = {}
        for f in todos:
            t = (f - 1) / fps
            suelto = 0.85 if juntos else 1.0           # pegados, nadie se mueve mucho: van en bloque
            x = x0 + suelto * (0.13 * math.sin(0.9 * t + 2.1 * i) + 0.11 * math.sin(2.4 * t + i))       # el vaivén de cada pedalazo
            if moto == "se aparta":
                x += (1.1 if i == 0 else 0.75) * _suave((t - 0.9) / (frames / fps - 0.9))
            lugar[f] = Vector((x, y0 + suelto * 0.05 * math.sin(1.3 * t + i), 0))
            P.pedalada(p, bici, ruedas, f, lugar[f], 0.0, 1.9 * i + (dist[f] / P.RADIO_RUEDA / V.RELACION if en_pista else 2 * math.pi * 1.45 * t * (ka + kb) / 2),
                       dist[f] / P.RADIO_RUEDA, ESPALDA)
        _punos(p, lambda f, q=lugar: q[f] + Vector((P.MANUBRIO[0], 0, P.MANUBRIO[1])), AGARRE_BICI, todos)
    if moto:
        p = P.Personaje("guia", (1.9, 0, 0), ESCALA, mira=math.pi / 2, **P.otro(2))
        p.casco, p.de_largo, p.cara_actor = True, True, "amable"
        papa, ruedas = motocicleta()
        lugar = {}
        for f in todos:
            t = (f - 1) / fps
            q = Vector((1.75 + 0.45 * (moto == "se aparta") + 0.05 * math.sin(1.1 * t), 0.0, 0.0))
            if moto == "se aparta":                   # se abre hacia el fondo y se queda atrás
                u = max(0.0, t - 0.5)
                q += Vector((0.35 * _suave(u / 0.8) - 1.5 * max(0.0, u - 0.9) ** 1.5, 3.3 * _suave(u / 1.7), 0))
            lugar[f] = q
            papa.location = q
            papa.keyframe_insert("location", frame=f)
            for r in ruedas:
                r.rotation_euler = (0, dist[f] / RADIO_MOTO, 0)
                r.keyframe_insert("rotation_euler", frame=f)
            manejar(p, f, q, t)
        _punos(p, lambda f, q=lugar: q[f] + Vector((MANUBRIO_MOTO[0], 0, MANUBRIO_MOTO[1])), AGARRE_MOTO, todos)
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    x_c = 0.45 if moto is True else 0.7 if moto else sitios[0][0] if plan.get("solo") else -0.7
    if con_cifra:
        ang = 0.78
        arriba = cifra(x_c, 4.75)
        if plan.get("de_cabeza") and str(plan["cifra"]["valor"]) == str(plan.get("dorsal")):
            _voltear_cifra(frames, fps)
        c = Vector((x_c, 0.0, (0.05 + arriba) / 2))
        d = max(10.0 if moto else 9.0, (arriba + 1.3) / 1.2)
        return {"ancho": 3.0, "giro": ang, "cifra_lista": True, "mira_z": c.z,
                "tomas": [_toma(c, ang + 0.1, ang - 0.08, d * 1.06, d, 2.3, 2.7, 1, frames)]}
    if plan.get("arco"):                              # el arco está al fondo: de lado, para que se vea entero
        c = Vector((-0.9, 0.0, 2.9))
        return {"ancho": 3.0, "tomas": [_toma(c, 0.45, 0.3, 10.5, 9.8, 2.2, 2.4, 1, frames)]}
    c, idx = Vector((x_c, 0.0, 1.95)), int(plan.get("idx") or 0)
    if frames < 3.6 * fps:
        return {"ancho": 3.0, "tomas": [_toma(c, 0.95, 0.8, 9.2, 8.6, 1.5, 1.9, 1, frames)]}
    corte = int(frames * 0.52)
    abierta = _toma(c, 0.98, 0.84, 9.6, 8.9, 1.3, 1.8, 1, corte) if idx % 2 == 0 else _toma(c, 0.66, 0.8, 9.8, 9.2, 3.6, 3.0, 1, corte)
    if plan.get("dorsal"):                            # de cerca y desde atrás: el papel de la espalda se lee
        papel = Vector((sitios[0][0] - 0.25, sitios[0][1], 2.45))
        cerca = _toma(papel, -0.95, -0.72, 4.9, 3.9, 3.6, 3.4, corte + 1, frames, 34)
        F.cortes([corte + 1], frames)
        return {"ancho": 3.0, "tomas": [abierta, cerca]}
    if en_pista and not moto:
        cara = Vector((sitios[0][0] + 0.55, sitios[0][1], 2.5))
        k = 0.8 if plan.get("solo") else 1.22 if juntos else 1.0       # los cinco del grupo caben en la toma abierta
        c = c + Vector((0.35, 0, 0.65)) if juntos else c
        baja = c + Vector((0, 0, 0.35))                  # desde más arriba: más madera y menos techo vacío
        tomas, otra = V.tomas(_toma, plan, sitios[0], frames, fps,
                              lambda a, b: _toma(baja, 0.92, 0.78, 8.9 * k, 8.3 * k, 2.9, 2.6, a, b) if idx % 2 == 0 else _toma(c, 0.60, 0.76, 9.8 * k, 9.2 * k, 3.2, 2.7, a, b),
                              lambda a, b: _toma(cara, 0.72, 0.58, 5.0, 4.5, 2.7, 2.6, a, b, 32))
        if otra:
            F.cortes([otra], frames)
        return {"ancho": 3.0, "tomas": tomas}
    cara = Vector((sitios[0][0] + 0.55, sitios[0][1], 2.55))          # de cerca: la protagonista, con la moto (o el rival) en cuadro
    cerca = _toma(cara, 0.72, 0.58, 5.0, 4.5, 2.7, 2.6, corte + 1, frames, 32)
    F.cortes([corte + 1], frames)
    return {"ancho": 3.0, "tomas": [abierta, cerca]}


def _voltear_cifra(frames: int, fps: int) -> None:
    """El número grande da media vuelta y se queda de cabeza cuando la voz lo dice."""
    a, dura = 0.40 * frames, 0.5 * fps
    for o in bpy.data.objects:
        if not (o.get("texto") and o.name.startswith("numero")):
            continue
        for f in range(int(a), int(a + dura) + 2):
            u = min(1.0, max(0.0, (f - a) / dura))
            o.rotation_euler.y = math.pi * (1 - (1 - u) ** 3 * math.cos(1.5 * math.pi * u))      # se pasa un poco y regresa
            o.keyframe_insert("rotation_euler", index=1, frame=f)


def _cielo() -> None:
    """Más cielo arriba del telón: en las tomas de tres cuartos se le veía la orilla, una esquina azul marino."""
    from PIL import Image
    gradas = bpy.data.objects["gradas"]
    r, g, b = Image.open(bpy.path.abspath(gradas.data.materials[0].node_tree.nodes["Image Texture"].image.filepath)).convert("RGB").getpixel((3, 0))
    lineal = tuple(((c / 255 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 3294 for c in (r, g, b))
    alto = gradas.scale.y
    bpy.ops.mesh.primitive_plane_add(size=1, location=(gradas.location.x, gradas.location.y, alto + 24.9), rotation=(math.radians(90), 0, 0))
    o = bpy.context.object
    o.name, o.scale = "cielo_extra", (gradas.scale.x, 50, 1)
    o.data.materials.append(E.material("gradas_cielo", lineal, 0.9, emision=1.25))
    o.parent = gradas.parent
    o["sin_choque"] = 1


def _manubrio_de_ruta(bici) -> None:
    """Los cuernos del manubrio de ruta y sus frenos: con el puro tubo recto parecía un palo de escoba."""
    negro = E.material("lab_cinta_m", (0.02, 0.02, 0.022), 0.7)
    x, z = P.MANUBRIO
    for sy in (-1, 1):
        cuerno = [(x, sy * 0.47, z)] + [(x + 0.1 + 0.13 * math.sin(a), sy * 0.48, z - 0.12 + 0.12 * math.cos(a)) for a in (math.pi * k / 12 for k in range(13))] \
            + [(x + 0.02, sy * 0.48, z - 0.24)]
        for o in (M._cuerda(cuerno, 0.032, negro), S.tubo("puno", (x, sy * 0.28, z), (x, sy * 0.485, z), MANGO, negro),
                  S.caja("freno", (x + 0.24, sy * 0.48, z - 0.05), (0.045, 0.05, 0.17), negro, 0.015, rot=(0, math.radians(-14), 0))):
            o["sin_choque"] = 1
            o.parent = bici


# ---------------------------------------------------------------- el casco

def casco(actor, color, mate) -> None:
    """Casco de ruta: cascarón con canales, en reposo sobre la cabeza y pegado a su hueso."""
    from sports import reparto_lab3d as X
    e = X.CABEZA[actor.nombre]["ojos"]
    yc, rx, ry0, ry1, rz = -0.02, 0.152, 0.168, 0.2, 0.182         # medio ancho, hacia la frente, hacia la nuca y alto
    cz = e + 0.012
    na, nb = 61, 72
    verts, caras, oscuras = [], [], set()
    for i in range(na):
        a = math.radians(-84 + 168 * i / (na - 1))                    # de una oreja a la otra
        for j in range(nb):
            b = 2 * math.pi * j / nb                                  # 0 = la frente, 90° = la coronilla
            u = abs(a)
            canal = any(abs(u - math.radians(g)) < math.radians(5.2) for g in (0, 21, 43)) and \
                (math.radians(28) < b < math.radians(78) or math.radians(92) < b < math.radians(150))
            k = 0.93 if canal else 1.0
            y = -math.cos(b)
            verts.append((k * rx * math.sin(a), yc + k * (ry0 if y < 0 else ry1) * y * math.cos(a), cz + k * rz * math.sin(b) * math.cos(a) ** 0.8))
            if canal:
                oscuras.add(len(verts) - 1)
    borde = lambda y: e + (0.082 if y < -0.05 else 0.082 - 0.32 * (y + 0.05) if y < 0.2 else 0.0)      # noqa: E731  libre la ceja, baja a la nuca
    for i in range(na - 1):
        for j in range(nb):
            q = (i * nb + j, i * nb + (j + 1) % nb, (i + 1) * nb + (j + 1) % nb, (i + 1) * nb + j)
            if all(verts[v][2] > borde(verts[v][1]) - 0.004 for v in q):
                caras.append(q)
    m = bpy.data.meshes.new("casco")
    m.from_pydata(verts, [], caras)
    m.materials.append(E.material("lab_casco_" + "_".join(f"{c:.2f}" for c in color), color, 0.25))
    m.materials.append(mate)
    for pol in m.polygons:
        pol.use_smooth = True
        pol.material_index = 1 if sum(v in oscuras for v in pol.vertices) >= 3 else 0
    o = bpy.data.objects.new("casco", m)
    bpy.context.collection.objects.link(o)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(m)
    for v in bm.verts:                                                # la orilla de abajo, pareja (no en escalera)
        if v.is_boundary and v.link_faces:
            v.co.z = borde(v.co.y)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(m)
    bm.free()
    g = o.modifiers.new("grueso", "SOLIDIFY")
    g.thickness, g.offset = 0.014, -1.0
    s = o.modifiers.new("suave", "SUBSURF")
    s.levels = s.render_levels = 1
    # se mueve con el hueso que lleva la coronilla de la malla (el de la cabeza de cada esqueleto se llama distinto)
    piel = actor.malla("head") if actor.nombre == "rain" else actor.malla("body")
    alto = max(piel.data.vertices, key=lambda v: v.co.z)
    pesos = {piel.vertex_groups[x.group].name: x.weight for x in alto.groups}
    grupo = max((n for n in pesos if n in actor.rig.data.bones), key=pesos.get)
    o.vertex_groups.new(name=grupo).add(range(len(m.vertices)), 1.0, "REPLACE")
    a = o.modifiers.new("esqueleto", "ARMATURE")
    a.object = actor.rig
    o.modifiers.move(len(o.modifiers) - 1, 0)
    o.matrix_world = actor.rig.matrix_world
    o.parent = actor.rig
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = Matrix.Identity(4)
    o["sin_choque"] = 1
    actor.mallas.append(o)
    for q in actor.mallas:                                            # lo que saldría por arriba del casco
        if q.name.startswith(("GEO-rain-hair_ponytail", "GEO-rain-hairband", "GEO-rain-hair_strand")):
            q.hide_render = True
    if actor.nombre == "snow":
        X.rapado(actor)
