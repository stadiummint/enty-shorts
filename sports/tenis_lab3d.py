"""El tenis del laboratorio 3D (ver sports/lab3d.py): la raqueta con sus cuerdas, la pelota a su tamaño y quien la bota en
la raqueta.

Crítica del 25 dic (guiones 059 y 080): en un Short de tenis nadie le pegaba a la pelota, las raquetas no se veían y la pelota
era del tamaño de la cabeza.
"""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Matrix, Vector

import sports.personaje3d as P
from sports import modelos_lab3d as M
from sports import sets_lab3d as S
from sports import tiempos as T

E = None                              # el módulo escena3d que corre (lo pone escena_lab3d.escena)
LARGO = 0.66                          # de la raqueta, en partes de la escala del personaje (68.5 cm contra 1.80 m)
MANGO = 0.07                          # del extremo del mango a donde la agarra la mano
RADIO = 0.034                         # la pelota (6.7 cm de verdad serían 0.019; un poco más, para que se vea en el teléfono)


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def raqueta(largo: float, pos=(0, 0, 0), centrada: bool = True):
    """Raqueta de frente a la cámara: aro ovalado, cuerdas tejidas, corazón abierto y mango con cinta. El mango va en -z.
    `centrada`: el origen en medio (para enseñarla); si no, donde la agarra la mano."""
    h = largo
    marco, vivo = E.material("lab_raq", (0.62, 0.012, 0.02), 0.22), E.material("lab_raq_b", (0.93, 0.93, 0.94), 0.3)
    hilo, cinta = E.material("lab_cuerda", (0.93, 0.92, 0.84), 0.45), E.material("lab_grip_t", (0.025, 0.025, 0.03), 0.75)
    a, b, zc = 0.178 * h, 0.235 * h, 0.255 * h                     # medio ancho, medio alto y centro del aro
    o = [Vector((a * math.sin(t), 0, zc + b * math.cos(t))) for t in (2 * math.pi * k / 72 for k in range(72))]
    partes = [M._cuerda(o, 0.0165 * h, marco, cerrada=True)]
    # un vivo blanco por dentro del aro, y el puente que cierra el corazón
    partes.append(M._cuerda([Vector((p.x * 0.925, 0, zc + (p.z - zc) * 0.94)) for p in o], 0.007 * h, vivo, cerrada=True))
    for sx in (-1, 1):
        partes.append(M._cuerda([(sx * 0.125 * h, 0, zc - 0.17 * h), (sx * 0.075 * h, 0, -0.03 * h), (sx * 0.028 * h, 0, -0.11 * h), (sx * 0.012 * h, 0, -0.17 * h)],
                                0.0155 * h, marco))
    r = 0.0027 * h
    for k in range(-8, 9):                                          # de arriba a abajo
        x = k * 0.0195 * h
        dz = 0.93 * b * math.sqrt(max(0.0, 1 - (x / (0.93 * a)) ** 2))
        if dz > 0.02 * h:
            partes.append(M._cuerda([(x, 0.0016 * h * (-1) ** j, zc - dz + 2 * dz * j / 20) for j in range(21)], r, hilo))
    for k in range(-10, 11):                                        # de lado a lado
        z = k * 0.0212 * h
        dx = 0.93 * a * math.sqrt(max(0.0, 1 - (z / (0.93 * b)) ** 2))
        if dx > 0.02 * h:
            partes.append(M._cuerda([(-dx + 2 * dx * j / 16, -0.0016 * h * (-1) ** (j + k), zc + z) for j in range(17)], r, hilo))
    partes.append(S.tubo("cuello", (0, 0, -0.15 * h), (0, 0, -0.27 * h), 0.021 * h, marco))
    partes.append(S.tubo("grip", (0, 0, -0.25 * h), (0, 0, -0.5 * h), 0.0235 * h, cinta))
    partes.append(M._cuerda([(0.0238 * h * math.cos(2.2 * k), 0.0238 * h * math.sin(2.2 * k), (-0.255 - 0.235 * k / 48) * h) for k in range(49)],
                            0.0022 * h, E.material("lab_grip_l", (0.12, 0.12, 0.13), 0.7)))
    partes.append(S.tubo("tapa_g", (0, 0, -0.485 * h), (0, 0, -0.505 * h), 0.029 * h, cinta))
    q = S._juntar(partes, "raqueta", (0, 0, 0))
    if not centrada:
        q.data.transform(Matrix.Translation((0, 0, (0.5 - MANGO / LARGO) * h)))
    q.location = pos
    q["sin_choque"] = 1
    return q


ARO = 0.755 - MANGO / LARGO                 # de la mano al centro de las cuerdas, en partes del largo


def pelota(r: float, pos=(0, 0, 0)):
    o, _ = E.balon("tenis", pos, r, nombre="pelota_tenis")
    o["sin_choque"] = 1
    o.rotation_mode = "XYZ"
    return o


def pelusa(o, r: float, cuantos: int = 900) -> None:
    """Los pelitos del fieltro, para la pelota vista de cerca."""
    rnd = random.Random(4)
    m = bpy.data.meshes.new("pelusa")
    verts, caras = [], []
    for _ in range(cuantos):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        lado = d.orthogonal().normalized()
        lado = (Matrix.Rotation(rnd.uniform(0, 6.28), 3, d) @ lado)
        base, punta = d * r * 0.99, d * r * rnd.uniform(1.03, 1.075) + lado * r * rnd.uniform(0.01, 0.05)
        w = d.cross(lado) * r * 0.006
        n = len(verts)
        verts += [tuple(base - w), tuple(base + w), tuple(punta)]
        caras.append((n, n + 1, n + 2))
    m.from_pydata(verts, [], caras)
    m.materials.append(E.material("lab_pelusa", (0.7, 0.85, 0.12), 0.9))
    q = bpy.data.objects.new("pelusa", m)
    bpy.context.collection.objects.link(q)
    q["sin_choque"] = 1
    q.parent = o


# ---------------------------------------------------------------- la raqueta en la mano

def llevar(q, ruta: dict) -> None:
    previo = None
    q.rotation_mode = "QUATERNION"
    for f, (c, g) in ruta.items():
        r = g.to_quaternion()
        if previo is not None and r.dot(previo) < 0:
            r.negate()
        previo = r
        q.location, q.rotation_quaternion = c, r
        q.keyframe_insert("location", frame=f)
        q.keyframe_insert("rotation_quaternion", frame=f)


def _ejes(mango: Vector, cara: Vector) -> Matrix:
    """El giro de la raqueta: `mango` es hacia dónde va el aro (su +z) y `cara` hacia dónde ven las cuerdas (su -y)."""
    z = mango.normalized()
    y = -(cara - z * cara.dot(z)).normalized()
    return Matrix((y.cross(z), y, z)).transposed()


def en_mano(p, lado: str, ruta: dict, palma, dedos, polo) -> None:
    """La raqueta sigue la `ruta` (centro del mango y giro, en el mundo) y la mano se cierra sobre el mango. `palma` y
    `dedos`: hacia dónde queda la mano y hacia dónde van los dedos, vistos desde el mango en los ejes de la raqueta."""
    q = raqueta(LARGO * p.s, centrada=False)
    llevar(q, ruta)
    p.agarres = [{"ruta": ruta, "r": 0.0235 * LARGO * p.s, "manos": {lado: (palma, dedos)}, "polos": {lado: polo}, "dedos": "manubrio"}]
    p.dedos_actor = {k: v for k, v in getattr(p, "dedos_actor", {}).items() if k != lado}


def al_lado(p, frames: int, lado: str) -> None:
    """La raqueta colgando de la mano que no señala, con el aro hacia adelante y abajo."""
    s, sx, ruta = p.s, 1 if lado == "l" else -1, {}
    sc = bpy.context.scene
    for f in range(1, frames + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        m = p.torso.matrix_world
        t = (f - 1) / 30
        g = m.to_3x3().normalized() @ _ejes(Vector((sx * (0.2 + 0.05 * math.sin(1.7 * t)), -0.62, -0.62)), Vector((sx, -0.5, 0.0)))
        ruta[f] = (m @ Vector((sx * 0.31 * s, -0.09 * s, -0.04 * s)), g)
    sc.frame_set(1)
    # la palma por fuera del mango (hacia el cuerpo) y los dedos hacia abajo, un poco hacia el aro
    en_mano(p, lado, ruta, (0.0, -1.0, 0.0), (-sx * 0.88, 0.0, 0.42), (sx * 0.8, 0.6, -0.2))


def celebrar(p, frames: int) -> None:
    """La raqueta en alto en la mano derecha mientras festeja, con las cuerdas hacia la cámara."""
    ruta, sc = {}, bpy.context.scene
    g = _ejes(Vector((-0.42, -0.12, 1)), Vector((-0.12, -1, 0)))
    for f in range(1, frames + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        hombro, mano = (p.j[k].matrix_world.translation for k in ("hombro_r", "mano_r"))
        v = mano - hombro                                          # con el brazo estirado del todo, la mano del actor no llegaba
        ruta[f] = (hombro + v * min(1.0, 0.37 * p.s / v.length), g)
    sc.frame_set(1)
    en_mano(p, "r", ruta, (0.0, 1.0, 0.0), (0.9, 0.0, 0.35), (-0.8, 0.3, -0.4))


SUYOS = {"raqueta", "pelota_tenis", "pelota_tenis_blanca", "pelota_tenis_negra"}      # lo que se enseña botándolo en la raqueta


# ---------------------------------------------------------------- botar la pelota en la raqueta

def botar(plan: dict, frames: int, fps: int, cifra, objeto3d) -> dict:
    """De frente, con la raqueta acostada delante del pecho, bota la pelota en las cuerdas una y otra vez."""
    p = P.Personaje("tenista", (0.0, -0.2, 0), 2.3, mira=0.0, **P.prota())
    s, sc = p.s, bpy.context.scene
    p.cara_actor = "amable"
    p.dedos_actor = {"l": "relajada"}
    r = RADIO * s
    alto = 0.27 * s                                                 # hasta dónde sube la pelota
    vuelo = 2 * math.sqrt(2 * alto / T.G)
    toque = 0.4
    raiz_z = p.alto_cadera
    rumbo = Vector((0.80, -0.56, 0.06))
    ruta, cuerdas = {}, {}
    pr = pl = None
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        k = ((t - toque) / vuelo) % 1.0                             # 0 = la pelota toca las cuerdas
        golpe = math.exp(-((min(k, 1 - k) * vuelo) / 0.075) ** 2)  # el empujón hacia arriba en cada toque
        mece = math.sin(1.1 * t)
        c = Vector((-0.235 * s + 0.01 * s * mece, -0.27 * s, 0.075 * s + 0.03 * s * golpe))
        cara = Vector((0.05 * math.sin(2.3 * t), 0.06 * math.sin(1.7 * t), 1))
        g = _ejes(rumbo, cara)
        inc = 5.0 + 1.0 * mece
        al = Matrix.Rotation(math.radians(inc), 3, "X")
        raiz = Vector((0.0, -0.2, raiz_z - 0.012 * s * golpe))
        ruta[f] = (raiz + al @ c, al @ g)
        cuerdas[f] = ruta[f][0] + ruta[f][1] @ Vector((0, 0, ARO * LARGO * s))
        muneca = c + Vector((-0.045 * s, 0.045 * s, 0.0))
        pr, (hr, cr) = P._brazo_hacia(s, -1, muneca, pr, polo=(-0.75, 0.45, -0.5))
        libre = Vector((0.45 * s, -0.08 * s + 0.045 * s * math.sin(2.2 * t), 0.17 * s + 0.03 * s * math.sin(2.2 * t + 0.8)))       # el otro brazo hace equilibrio
        pl, (hl, cl) = P._brazo_hacia(s, 1, libre, pl, polo=(0.8, 0.4, -0.4))
        mira = _suave((t - 1.5) / 0.35) * (1 - _suave((t - 3.0) / 0.4)) if t < 4 else _suave((t - 4.4) / 0.35)      # ve la pelota y a ratos a la cámara
        p.pose(f, pos=raiz, mira=0.0, inclina=inc, cabeza=(17 - 5 * math.sin(math.pi * k)) * (1 - mira) - 4 * mira, cabeza_gira=4 * mece,
               eul_hombro_r=hr, eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cl, pierna_l=8 + 3 * golpe, pierna_r=8 + 3 * golpe,
               rodilla_l=16 + 6 * golpe, rodilla_r=16 + 6 * golpe, tobillo_l=8 + 3 * golpe, tobillo_r=8 + 3 * golpe, abrep_l=-7, abrep_r=-7)
    en_mano(p, "r", ruta, (-0.25, 0.97, 0), (0.75, 0.2, 0.62), (-0.75, 0.45, -0.5))
    o = objeto3d(plan["objeto"], (0, 0, 0), 2 * r) if (plan.get("objeto") or "raqueta") != "raqueta" else pelota(r)
    o["sin_choque"], o.rotation_mode = 1, "XYZ"
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        k = ((t - toque) / vuelo) % 1.0
        z = 0.5 * T.G * vuelo ** 2 * k * (1 - k)
        o.location = cuerdas[f] + Vector((0, 0, r + 0.012 + z))
        aplasta = max(0.0, 1 - min(k, 1 - k) * vuelo * fps / 1.2)   # se achata un cuadro al pegar
        o.scale = (1 + 0.1 * aplasta, 1 + 0.1 * aplasta, 1 - 0.2 * aplasta)
        o.rotation_euler = (1.4 * t, 0.9 * t, 0.3)
        for que in ("location", "scale", "rotation_euler"):
            o.keyframe_insert(que, frame=f)
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    arriba = cifra(0.0, 4.75) if con_cifra else 4.75
    abajo = 1.6
    return {"mira_fija": True, "cerca": 4.5, "cifra_lista": True, "ancho": 1.3, "toma": 4, "mira_z": (abajo + arriba) / 2 if con_cifra else 3.15,
            "puntos": [(x, y, z) for x in (-1.15, 1.15) for y in (-0.2,) for z in (abajo, 4.75)]}


# ---------------------------------------------------------------- el peloteo

# El golpe de derecha, clave por clave: segundos respecto al golpe, mano derecha y mano izquierda vistas desde el torso (en
# tamaños del personaje: +x a su izquierda, -y al frente, z sobre la cadera), giro del torso y cuánto se agacha.
_DERECHA = [(-0.78, (-0.20, -0.36, 0.16), (0.10, -0.38, 0.20), 0.0, 0.02), (-0.36, (-0.50, 0.02, 0.26), (0.16, -0.46, 0.30), -52.0, 0.05),
            (-0.14, (-0.52, -0.06, 0.10), (0.26, -0.40, 0.26), -38.0, 0.06), (0.0, (-0.44, -0.30, 0.13), (0.34, -0.20, 0.20), 6.0, 0.045),
            (0.14, (-0.18, -0.46, 0.30), (0.32, -0.12, 0.14), 34.0, 0.03), (0.34, (0.12, -0.38, 0.46), (0.26, -0.20, 0.10), 48.0, 0.02),
            (0.80, (-0.20, -0.36, 0.16), (0.10, -0.38, 0.20), 0.0, 0.02)]


def _claves(golpes: list) -> list:
    """Las claves de todos sus golpes seguidos; entre uno y otro vuelve a esperar con la raqueta al frente."""
    out = []
    for t in golpes:
        out += [(t + c[0], *c[1:]) for c in _DERECHA if not out or t + c[0] > out[-1][0] + 0.1]
    return out


def _empunada(codo: Vector, mano: Vector, frente: Vector) -> tuple:
    """(giro de la raqueta, hacia dónde van los dedos vistos desde ella): sigue la línea del antebrazo, un poco hacia arriba con el
    brazo de lado y hacia el frente con el brazo colgando; así la muñeca casi no se dobla."""
    brazo = (mano - codo).normalized()
    ref = Vector((0, 0, 1)) * (1 - abs(brazo.z)) + frente * (0.25 + abs(brazo.z))
    ref = (ref - brazo * ref.dot(brazo)).normalized()
    g = _ejes(brazo * 0.72 + ref * 0.69, ref.cross(brazo))
    return g, g.transposed() @ brazo


def peloteo(plan: dict, frames: int, fps: int, cifra) -> dict:
    """El protagonista de este lado de la red y su rival del otro, los dos con raqueta: la pelota sale de unas cuerdas y llega a
    las otras. El último golpe es el punto ganador y el protagonista voltea a festejarlo (antes pegaban con la mano vacía)."""
    from sports import tiempos as T
    sc = bpy.context.scene
    E.red_tenis()
    golpes = T.golpes_tenis(frames / fps, fps, 1)
    gana = golpes[-1][0]
    donde, red = {}, E.Y_RED_TENIS
    for quien, (x, y, rumbo) in enumerate(((-1.0, red - 3.5, math.pi), (2.0, red + 3.3, 0.0))):
        p = P.Personaje("rival" if quien else "jugador", (x, y, 0), 2.3, mira=rumbo, **(P.otro(1) if quien else P.prota()))
        s, pr, pl = p.s, None, None
        mios = [f for f, q in golpes if q == quien]
        claves = _claves([(f - 1) / fps for f in mios])
        tgana = (gana - 1) / fps
        for f in range(1, frames + 1):
            t = (f - 1) / fps
            der, izq, gira, baja = P._curva(claves, t)
            voltea = _suave((t - tgana - 0.45) / 0.6) if not quien else 0.0
            puno = _suave((t - tgana - 0.7) / 0.35) if not quien else 0.0
            bombea = 0.035 * math.sin(2 * math.pi * 2.2 * t) * puno
            mece = math.sin(2 * math.pi * 1.1 * t + 2 * quien)
            der = der.lerp(Vector((-0.33, -0.12, 0.02)), puno)                 # festeja con el puño izquierdo y la raqueta abajo
            izq = izq.lerp(Vector((0.27, -0.27, 0.44 + bombea)), puno)
            baja = baja + 0.006 * mece
            gira *= 1 - puno
            raiz = p.alto_cadera - baja * s
            pr, (hr, cr) = P._brazo_hacia(s, -1, der * s, pr, polo=(-0.6, 0.5, -0.6))
            pl, (hl, cl) = P._brazo_hacia(s, 1, izq * s, pl, polo=(0.6, 0.3, -0.7))
            p.pose(f, pos=Vector((x, y, raiz)), mira=rumbo - (math.pi - 0.15) * voltea if not quien else rumbo, inclina=9 * (1 - puno), gira=gira,
                   cabeza=4 - 8 * puno, cabeza_gira=-0.75 * gira, eul_hombro_r=hr, eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cl,
                   abrep_l=-9, abrep_r=-9, **P._piernas_plantadas(p, raiz, 0.02 * s))
        p.dedos_actor, p.cara_actor = {"l": "puno" if not quien else "relajada"}, "sonrisa"
        ruta, dedos = {}, None
        for f in range(1, frames + 1):
            sc.frame_set(f)
            bpy.context.view_layer.update()
            codo, mano = (p.j[k].matrix_world.translation for k in ("codo_r", "mano_r"))
            m = p.torso.matrix_world.to_3x3().normalized()
            g, dedos = _empunada(codo, mano, m @ Vector((0, -1, 0)))
            hombro = p.j["hombro_r"].matrix_world.translation
            v = mano - hombro
            ruta[f] = (hombro + v * min(1.0, 0.45 * s / v.length), g)
            if (f, quien) in golpes:
                donde[f] = ruta[f][0] + g @ Vector((0, -0.09, ARO * LARGO * s))
        en_mano(p, "r", ruta, (0.0, 1.0, 0.0), tuple(dedos), (-0.6, 0.4, -0.6))
    sc.frame_set(1)
    radio = 0.115                                             # más grande que la de verdad: el rival está a siete metros
    o, fo = E.balon("tenis", tuple(donde[golpes[0][0]]), radio)
    for (fa, _), (fb, _) in zip(golpes, golpes[1:]):
        for f in range(max(1, fa), fb + 1):
            o.location = T.balistica(tuple(donde[fa]), tuple(donde[fb]), (f - fa) / fps, (fb - fa) / fps)
            o.keyframe_insert("location", frame=f)
    E.tiro(o, fo, tuple(donde[gana]), (-3.4, red + 5.0, radio + 0.2), gana, 0.7, fps, rebote=0.7)
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    arriba = cifra(0.0, 5.3) if con_cifra else 4.9
    return {"mira_fija": True, "cerca": 4.5, "cifra_lista": True, "ancho": 1.9, "toma": 4, "mira_z": (0.2 + arriba) / 2,
            "puntos": [(-2.0, -0.7, 0.1), (0.6, -0.7, 0.1), (-1.9, -0.5, 4.4), (2.7, red + 3.3, 4.3)]}


# ---------------------------------------------------------------- la raqueta de cerca: «cada raquetazo gasta el fieltro»

def raquetazo(plan: dict, frames: int, fps: int, cifra) -> dict:
    """De cerca: la raqueta recibe la pelota en las cuerdas, una y otra vez, y en cada golpe suelta pelusa."""
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    largo, base = 4.3, 0.15
    q = raqueta(largo)
    q.rotation_mode = "XYZ"
    centro = Vector((0.45, 0.0, base + largo * 0.5))
    vira, ladea = math.radians(-36), math.radians(9)                # de tres cuartos: se ven las cuerdas y por dónde llega la pelota
    pega = [0.75 + 1.25 * k for k in range(int(frames / fps / 1.25) + 2)]
    giro0 = Matrix.Rotation(vira, 3, "Z") @ Matrix.Rotation(ladea, 3, "Y")
    normal = giro0 @ Vector((0, -1, 0))
    dulce = centro + giro0 @ Vector((0, 0, 0.255 * largo))
    r = 0.36
    o = pelota(r)
    pelusa(o, r)
    lejos = dulce + normal * 2.6 + Vector((-0.1, 0.0, 0.35))
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        cerca = min(pega, key=lambda g: abs(t - g))
        u = t - cerca
        empuja = math.exp(-(u / 0.09) ** 2) - 0.35 * math.exp(-((u - 0.2) / 0.1) ** 2)      # la raqueta sale a pegarle y regresa
        carga = math.exp(-((u + 0.28) / 0.14) ** 2)
        q.location = centro + normal * (0.3 * empuja - 0.2 * carga)
        q.rotation_euler = (giro0 @ Matrix.Rotation(math.radians(7 * empuja - 9 * carga), 3, "X")).to_euler()
        toca = dulce + normal * (0.3 + r + 0.03)
        k = min(1.0, abs(u) / 0.6)                                    # viene, pega y se va: sale más rápido de lo que llega
        k = k if u < 0 else 1 - (1 - k) ** 1.5
        o.location = toca.lerp(lejos, k) + Vector((0, 0, 1.0 * k * (1 - k)))
        ap = math.exp(-(u / 0.035) ** 2)
        o.rotation_euler = (0, 0, vira)
        o.scale = (1 + 0.14 * ap, 1 - 0.3 * ap, 1 + 0.14 * ap)
        for z, ques in ((q, ("location", "rotation_euler")), (o, ("location", "rotation_euler", "scale"))):
            for que in ques:
                z.keyframe_insert(que, frame=f)
    rnd = random.Random(9)
    mota = E.material("lab_mota", (0.72, 0.86, 0.1), 0.9)
    for g in pega:                                                   # la pelusa que se suelta
        f0 = int(g * fps) + 1
        if f0 >= frames:
            continue
        for _ in range(16):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.018, 0.038))
            m = S._pon(bpy.context.object, "mota", mota)
            m.scale = (1, 0.4, 1.8)
            sale = dulce + normal * 0.35 + Vector((rnd.uniform(-0.2, 0.2), rnd.uniform(-0.1, 0.1), rnd.uniform(-0.3, 0.3)))
            v = normal * rnd.uniform(0.3, 1.5) + Vector((rnd.uniform(-1.1, 1.1), rnd.uniform(-0.5, 0.2), rnd.uniform(-0.6, 1.4)))
            for j in range(0, 7):
                w = j / 6
                m.location = sale + v * (1 - (1 - w) ** 2.2) * 0.9 - Vector((0, 0, 0.7 * w * w))
                m.rotation_euler = (4 * w * v.x, 3 * w * v.z, w)
                f = f0 + int(w * 0.95 * fps)
                m.keyframe_insert("location", frame=f)
                m.keyframe_insert("rotation_euler", frame=f)
            for f, oculto in ((1, True), (f0 - 1, True), (f0, False), (f0 + int(0.95 * fps), True)):
                m.hide_render = oculto
                m.keyframe_insert("hide_render", frame=max(1, f))
    foco = bpy.data.objects.get("foco")
    if foco:
        foco.location = dulce
    arriba = cifra(0.0, base + largo + 0.35) if con_cifra else base + largo
    return {"mira_fija": True, "cerca": 4.5, "cifra_lista": True, "ancho": 1.9, "toma": 4, "mira_z": (0.5 + arriba) / 2 + 0.35 * (not con_cifra),
            "puntos": [(x, 0.0, z) for x in (-1.6, 1.6) for z in (0.9, base + largo)]}
