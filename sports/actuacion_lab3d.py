"""Las manos y la cara de los actores del laboratorio 3D (ver sports/lab3d.py): agarrar de verdad, parpadear y cambiar de
gesto.

SM (24 dic): «las manos no tienen físicas con el balón y lo traspasa». Antes la mano se ponía cerca del balón con una forma
fija. Aquí la palma queda tangente al balón y cada falange se cierra hasta tocarlo (nunca más adentro); el balón, las manos
y los brazos se mueven juntos, y `hondura` mide con la malla del actor cuánto entra la mano en el balón.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

DEDOS = ("Index", "Middle", "Ring", "Pinky", "Thumb")
ABAJO = Vector((0, 0, -1))                       # la palma en reposo (brazos en cruz) ve hacia abajo


class _Mano:
    """Medidas de una mano del actor en reposo (metros del actor)."""

    def __init__(self, act, lado: str):
        self.act, self.L, self.sx = act, lado.upper(), 1 if lado == "l" else -1
        h = act.pb[f"FK-Hand.{self.L}"].bone
        self.reposo = h.matrix_local.to_3x3()
        self.muneca = h.head_local.copy()
        nudillo = act.pb[f"FK-Middle1.{self.L}"].bone.head_local
        self.dir = (nudillo - self.muneca)
        self.largo = self.dir.length * 0.86                    # de la muñeca al centro de la palma
        self.dir.normalize()
        cuerpo = act.malla("body")
        self.piel = BVHTree.FromPolygons([v.co for v in cuerpo.data.vertices], [tuple(p.vertices) for p in cuerpo.data.polygons])
        self.abajo = (ABAJO - self.dir * ABAJO.dot(self.dir)).normalized()
        self.grueso = self._piel(self.muneca + self.dir * self.largo, 0.014)

    def _piel(self, punto: Vector, si_no: float) -> float:
        """Del hueso a la piel de la palma."""
        loc, _, _, dist = self.piel.ray_cast(punto, self.abajo, 0.04)
        return dist if loc is not None else si_no

    def palma(self) -> Vector:
        return self.muneca + self.dir * self.largo + self.abajo * self.grueso

    def cerrar(self, r: float) -> dict:
        """Cuánto gira cada falange para quedar apoyada en una esfera de radio `r` (metros del actor) pegada a la palma."""
        centro = self.palma() + self.abajo * r
        out = {}
        for dedo in DEDOS:
            huesos = [self.act.pb.get(f"FK-{dedo}{k}.{self.L}") for k in (1, 2, 3)]
            huesos = [b for b in huesos if b is not None]
            if not huesos:
                continue
            puntas = [(b.bone.head_local.copy(), b.bone.tail_local.copy()) for b in huesos]
            eje = (puntas[0][1] - puntas[0][0]).cross(self.abajo).normalized()
            gordo = [self._piel((a + b) / 2, 0.009) for a, b in puntas]
            giros = [0.0] * len(huesos)

            def libre(giros_) -> float:
                """Lo que falta para que la falange más cercana toque (negativo = ya está adentro)."""
                m = Matrix.Identity(4)
                peor = 9.0
                for (a, b), g, rad in zip(puntas, giros_, gordo):
                    m = m @ Matrix.Translation(a) @ Matrix.Rotation(g, 4, eje) @ Matrix.Translation(-a)
                    if libre.desde <= puntas.index((a, b)):
                        for k in (0.35, 0.7, 1.0):
                            peor = min(peor, ((m @ a.lerp(b, k)) - centro).length - r - rad * (1.0 if k < 1 else 0.7))
                return peor
            for j in range(len(huesos)):
                libre.desde = j
                lo, hi = math.radians(-22), math.radians(82)
                prueba = giros[:]
                prueba[j] = hi
                if libre(prueba) > 0:                          # ni cerrado del todo alcanza: se queda natural
                    giros[j] = math.radians(38)
                    continue
                for _ in range(22):
                    prueba[j] = (lo + hi) / 2
                    if libre(prueba) > 0:
                        lo = prueba[j]
                    else:
                        hi = prueba[j]
                giros[j] = lo
            for b, g in zip(huesos, giros):
                local = b.bone.matrix_local.to_3x3().inverted() @ eje
                out[b.name] = Quaternion(local.normalized(), g)
        return out


def _brazo(act, lado: str, muneca: Vector, polo: Vector, mano_quiero: Matrix, f: int) -> float:
    """Hombro y codo para que la muñeca quede en `muneca` y la mano con el giro `mano_quiero` (en el rig); la mitad del
    torcimiento de la muñeca la hace el antebrazo, como en un brazo de verdad. Regresa lo que faltó para llegar."""
    L = lado.upper()
    alto, bajo, punta = f"FK-Upperarm.{L}", f"FK-Forearm.{L}", f"FK-Hand.{L}"
    S = act.mundo(alto)
    l1 = (act.mundo(alto, True) - S).length
    l2 = (act.mundo(bajo, True) - act.mundo(bajo)).length
    d = muneca - S
    falta = max(0.0, d.length - (l1 + l2) * 0.998)
    dist = min(d.length, (l1 + l2) * 0.998)
    d.normalize()
    a = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
    h = math.sqrt(max(0.0, 1 - a * a)) * l1
    p = (polo - d * polo.dot(d)).normalized()
    b, m = act.pb[bajo], act.pb[punta]

    def fija(hueso):
        """La clave se pone antes de actualizar: si no, Blender vuelve a leer la animación de antes y borra el cambio."""
        hueso.rotation_mode = "QUATERNION"
        hueso.keyframe_insert("rotation_quaternion", frame=f)
        act._upd()
    act.apuntar(alto, S + d * (a * l1) + p * h, actualizar=False)
    fija(act.pb[alto])
    act.apuntar(bajo, S + d * dist, actualizar=False)
    fija(b)
    F = b.matrix.to_3x3().normalized()
    suelta = F @ b.bone.matrix_local.to_3x3().inverted() @ m.bone.matrix_local.to_3x3()
    q = (mano_quiero @ suelta.inverted()).to_quaternion()
    eje = (F @ Vector((0, 1, 0))).normalized()
    tuerce = 2 * math.atan2(Vector((q.x, q.y, q.z)).dot(eje), q.w)
    tuerce = (tuerce + math.pi) % (2 * math.pi) - math.pi
    nueva = (Matrix.Rotation(0.6 * tuerce, 3, eje) @ F).to_4x4()
    nueva.translation = b.matrix.translation
    b.matrix = nueva
    fija(b)
    nueva = mano_quiero.to_4x4()
    nueva.translation = m.matrix.translation
    m.matrix = nueva
    fija(m)
    return falta


def agarrar(act, ruta: dict, r: float, manos: dict, cuadros: list, polos: dict | None = None) -> None:
    """Las `manos` ({"l": (hacia dónde está la palma vista desde el centro del balón, hacia dónde van los dedos)}) agarran el
    balón de radio `r` en los `cuadros`. `ruta[f]` = (centro, giro 3x3) del balón: las manos van pegadas a él."""
    sc = bpy.context.scene
    listas = {}
    for lado, (u, dedos) in manos.items():
        m = _Mano(act, lado)
        u = Vector(u).normalized()
        d = Vector(dedos)
        d = (d - u * d.dot(u)).normalized()
        listas[lado] = (m, u, d, m.cerrar(r / act.s))
    inv = None
    for f in cuadros:
        if f not in ruta:
            continue
        sc.frame_set(f)
        act._upd()
        centro, giro = ruta[f]
        inv = act.rig.matrix_world.to_3x3().normalized().inverted()
        for lado, (m, u, d, giros) in listas.items():
            uw, dw = giro @ u, giro @ d
            quiere = Matrix((dw, -uw, dw.cross(-uw))).transposed()
            trae = Matrix((m.dir, m.abajo, m.dir.cross(m.abajo))).transposed()
            gira = quiere @ trae.inverted()
            muneca = centro + uw * r - gira @ (m.dir * m.largo + m.abajo * m.grueso) * act.s
            polo = act.rig.matrix_world.to_3x3() @ Vector((polos or {}).get(lado, (m.sx * 0.75, 0.25, -0.6)))
            falta = _brazo(act, lado, muneca, polo, inv @ gira @ m.reposo, f)
            if falta > 0.02:
                print(f"   ✗ MANO_NO_LLEGA {lado} cuadro {f}: {falta:.2f}", flush=True)
            for nombre, q in giros.items():
                b = act.rig.pose.bones[nombre]
                b.rotation_mode = "XYZ"
                b.rotation_euler = q.to_euler("XYZ")
                b.keyframe_insert("rotation_euler", frame=f)


def punto_de_la_cabeza(act, reposo: Vector) -> Vector:
    """Dónde está en este cuadro un punto de la cabeza dado con el actor en reposo (metros del actor)."""
    b = act.pb["FK-Head"]
    return act.rig.matrix_world @ (b.matrix @ (b.bone.matrix_local.inverted() @ reposo))


def barbilla(act) -> Vector:
    """La punta de la barbilla del actor en reposo, leída de su malla (cada actor la tiene a otra altura)."""
    if getattr(act, "_barbilla", None) is None:
        from sports import reparto_lab3d
        alto = reparto_lab3d.CABEZA[act.nombre]["barba"]
        cara = act.malla("head") or act.malla("body")
        frente = [v.co for v in cara.data.vertices if abs(v.co.x) < 0.012 and alto - 0.015 < v.co.z < alto + 0.03]
        act._barbilla = min(frente, key=lambda v: v.y).copy() if frente else Vector((0.0, -0.15, alto + 0.02))
    return act._barbilla


def _mano_a(act, m: _Mano, lado: str, punto: Vector, dedos: Vector, palma: Vector, del_puno: Vector, polo: Vector, f: int) -> float:
    """La mano `lado` con los dedos hacia `dedos` y la palma viendo a `palma` (ejes del mundo), de modo que el punto de
    la mano `del_puno` (medido desde la muñeca, en reposo) quede en `punto`. Regresa lo que faltó para llegar."""
    dedos = dedos.normalized()
    palma = (palma - dedos * palma.dot(dedos)).normalized()
    quiere = Matrix((dedos, palma, dedos.cross(palma))).transposed()
    trae = Matrix((m.dir, m.abajo, m.dir.cross(m.abajo))).transposed()
    gira = quiere @ trae.inverted()
    inv = act.rig.matrix_world.to_3x3().normalized().inverted()
    return _brazo(act, lado, punto - gira @ del_puno * act.s, polo, inv @ gira @ m.reposo, f)


def pensativo(act, cuadros: list) -> list:
    """El puño derecho debajo de la barbilla y la mano izquierda sosteniendo ese codo, medidos en este actor y en cada
    cuadro (la cabeza se mueve mientras piensa). Con las medidas del muñeco el puño quedaba en la clavícula y la otra mano
    en el aire (lista del 28 dic: L10, L11 y L43). Regresa a cuánto quedaron los nudillos de la barbilla en cada cuadro
    (metros del actor)."""
    sc = bpy.context.scene
    md, mi = _Mano(act, "r"), _Mano(act, "l")
    punta = barbilla(act)
    nudillo = act.pb["FK-Middle1.R"].bone.head_local - md.muneca          # de la muñeca a lo alto del puño cerrado
    lejos = []
    for f in cuadros:
        sc.frame_set(f)
        act._upd()
        ejes = act.rig.matrix_world.to_3x3().normalized()               # +x a su izquierda, -y al frente
        barba = punto_de_la_cabeza(act, punta)
        toca = barba + ejes @ Vector((0.0, -0.004, -0.028)) * act.s      # justo debajo de la barbilla
        _mano_a(act, md, "r", toca, ejes @ Vector((0.38, -0.12, 0.92)), ejes @ Vector((-0.25, 1.0, 0.1)), nudillo,
                ejes @ Vector((-0.5, -0.45, -0.75)), f)
        act._upd()
        codo = act.mundo("FK-Forearm.R")
        _mano_a(act, mi, "l", codo + ejes @ Vector((0.012, -0.006, -0.04)) * act.s, ejes @ Vector((-1.0, -0.1, 0.12)),
                ejes @ Vector((0.0, 0.3, 0.95)), mi.dir * mi.largo + mi.abajo * mi.grueso, ejes @ Vector((0.75, -0.2, -0.65)), f)
        act._upd()
        lejos.append((act.mundo("FK-Middle1.R") - barba).length / act.s)
    return lejos


def hondura(act, centro: Vector, r: float) -> tuple[float, int]:
    """(cuánto entra la piel del actor en el balón, cuántos vértices lo tocan) en el cuadro actual, en unidades."""
    o = act.malla("body")
    escondida, o.hide_viewport = o.hide_viewport, False
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    peor, tocan = 0.0, 0
    for v in me.vertices:
        d = r - ((mw @ v.co) - centro).length
        peor = max(peor, d)
        tocan += d > -0.02
    ev.to_mesh_clear()
    o.hide_viewport = escondida
    return peor, tocan


# ---------------------------------------------------------------- cara y dedos que cambian

def gestos(act, cambios: list) -> None:
    """`cambios` = [(f0, f1, {"l": gesto, "r": gesto})]: la forma de cada mano por tramos (Actor.MANOS)."""
    for f0, f1, manos in cambios:
        for lado, gesto in manos.items():
            act.dedos(lado, gesto)
            for dedo in act.MANOS[gesto]:
                for k in (1, 2, 3):
                    b = act.pb.get(f"FK-{dedo}{k}.{lado.upper()}")
                    if b is not None:
                        for f in {f0, f1}:
                            b.keyframe_insert("rotation_euler", frame=f)


# cuánto baja el párpado de arriba y cuánto sube el de abajo para cerrar el ojo (metros del actor)
PARPADO = {"snow": ("MSTR-Eyelid_Upper", "MSTR-Eyelid_Lower", 0.030, 0.005), "rain": ("ACT-Eyelid_Upper", "ACT-Eyelid_Lower", 0.030, 0.004)}
# Las caras del laboratorio parten de una de actor3d y mueven lo que esa deja quieto: cada ceja por su lado (sube y se
# frunce), los párpados, la boca hacia un lado y las mejillas. Con las cinco de actor3d el personaje sonreía igual al
# pensar, al explicar y al concentrarse; la sorpresa y el festejo se parecían; las cejas casi no cambiaban, los ojos iban
# abiertos del todo y las sonrisas eran iguales de los dos lados (lista del 28 dic: 28, 29, 30, 31, 35, 36 y 107).
# nombre: (cara de actor3d de la que parte; cejas: sube la izquierda, sube la derecha (metros del actor), ceño de cada una
# (grados: positivo baja la punta de adentro, negativo la sube); párpados: el de arriba de cada ojo (negativo lo baja) y
# el de abajo (positivo lo sube); boca: se corre a su izquierda, sube la comisura izquierda, sube la derecha; mejillas)
CARAS = {
    "duda": ("", (0.012, -0.005, -8, 10), (-0.003, -0.005, 0.0, 0.002), (0.007, 0.004, 0.0), 0.0),
    "explica": ("sonrisa", (0.006, 0.003, 0, 0), (-0.003, -0.003, 0.0, 0.0), (0.0, -0.004, -0.005), 0.0),
    "atento": ("", (-0.005, -0.005, 9, 9), (-0.004, -0.004, 0.002, 0.002), (0.0, 0.0, 0.0), 0.0),
    "triste": ("", (0.0, 0.0, -12, -12), (-0.005, -0.005, 0.0, 0.0), (0.0, -0.005, -0.005), 0.0),
    "amable": ("amable", (0.003, 0.0, 0, 0), (-0.003, -0.003, 0.003, 0.003), (0.003, 0.004, 0.0), 0.004),
    "sonrisa": ("sonrisa", (0.0, 0.002, 0, 0), (-0.003, -0.003, 0.002, 0.002), (0.0, 0.0, 0.002), 0.003),
    "feliz": ("feliz", (0.002, 0.002, 0, 0), (-0.003, -0.003, 0.003, 0.003), (0.0, 0.0, 0.0), 0.005),
    "risa": ("risa", (0.004, 0.004, 0, 0), (-0.004, -0.004, 0.005, 0.005), (0.0, 0.0, 0.0), 0.006),
    "asombro": ("asombro", (0.008, 0.008, 0, 0), (0.003, 0.003, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0),
}
SIN_GESTO = ((0.0, 0.0, 0, 0), (-0.003, -0.003, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0)
MEJILLA = {"rain": "ACT-Cheek_Outer", "snow": "ACT-CheekPuff"}
CENO = {"rain": 1, "snow": -1}          # hacia dónde gira el control de la ceja de cada actor para fruncirla
CARA = ("MSTR-Jaw", "MSTR-Lip_Bottom", "MSTR-Lip_Top", "ACT-Lips_Corner.L", "ACT-Lips_Corner.R", "MSTR-Eyebrow.L", "MSTR-Eyebrow.R",
        "MSTR-Mouth", *(f"{n}.{s}" for n in ("ACT-Eyelid_Upper", "ACT-Eyelid_Lower", "MSTR-Eyelid_Upper", "MSTR-Eyelid_Lower",
                                             "ACT-Cheek_Outer", "ACT-CheekPuff") for s in "LR"))


def _mas(hueso, x: float, y: float, z: float) -> None:
    """Corre un control esos metros del actor en reposo (x a su izquierda, y hacia atrás, z arriba) desde donde está."""
    hueso.location = hueso.location + hueso.bone.matrix_local.to_3x3().inverted() @ Vector((x, y, z))


def cara(act, gesto: str) -> None:
    """Pone la cara `gesto`: una del laboratorio (`CARAS`) o, si no es de esas, la de actor3d con los párpados en reposo."""
    base, cejas, parpados, boca, mejillas = CARAS.get(gesto, (gesto, *SIN_GESTO))
    act.cara(base)
    arriba, abajo = PARPADO[act.nombre][:2]
    for k, lado in enumerate("LR"):
        ceja = act.pb[f"MSTR-Eyebrow.{lado}"]
        _mas(ceja, 0, 0, cejas[k])
        eje = ceja.bone.matrix_local.to_3x3()
        ceja.rotation_mode = "QUATERNION"
        ceja.rotation_quaternion = (eje.inverted() @ Matrix.Rotation(math.radians(cejas[2 + k] * (1 if lado == "L" else -1) * CENO[act.nombre]), 3, "Y") @ eje).to_quaternion()
        act.mover(f"{arriba}.{lado}", 0, 0, parpados[k])
        act.mover(f"{abajo}.{lado}", 0, 0, max(parpados[2 + k], getattr(act, "entrecierra", 0.0)))
        _mas(act.pb[f"ACT-Lips_Corner.{lado}"], 0, 0, boca[1 + k])
        if act.pb.get(f"{MEJILLA[act.nombre]}.{lado}") is not None:
            act.mover(f"{MEJILLA[act.nombre]}.{lado}", 0, 0, mejillas)
    if act.pb.get("MSTR-Mouth") is not None:
        act.mover("MSTR-Mouth", boca[0], 0, 0)
    act._upd()


def caras(act, cambios: list, fps: int) -> None:
    """`cambios` = [(cuadro, gesto)]: la cara pasa de uno a otro en un cuarto de segundo."""
    dura = max(2, int(0.25 * fps))
    previo = None
    act.caras_puestas = sorted(cambios)
    for f, gesto in act.caras_puestas:
        for g, cuando in ((previo, f), (gesto, f + dura if previo else f)):
            if g is None:
                continue
            cara(act, g)
            for n in CARA:
                b = act.pb.get(n)
                if b is not None:
                    b.keyframe_insert("rotation_euler" if n == "MSTR-Jaw" else "location", frame=cuando)
                    if n.startswith("MSTR-Eyebrow"):
                        b.keyframe_insert("rotation_quaternion", frame=cuando)
        previo = gesto


def _parpados_de(act, f: int) -> tuple:
    """Cómo lleva los párpados la cara que tiene en ese cuadro (arriba izquierdo y derecho, abajo izquierdo y derecho)."""
    gesto = next((g for f0, g in reversed(getattr(act, "caras_puestas", [])) if f0 <= f), None)
    return CARAS.get(gesto, (gesto, *SIN_GESTO))[2] if gesto is not None else (0.0, 0.0, 0.0, 0.0)


def parpadear(act, frames: int, fps: int, fase: float = 0.0) -> None:
    """Un parpadeo cada 2 a 3 segundos (con los ojos siempre abiertos parecían maniquíes). Cierra desde donde la cara de
    ese momento lleva los párpados y regresa ahí."""
    arriba, abajo, baja, sube = PARPADO[act.nombre]
    t, k = 0.9 + fase, 0
    pasos = []
    while t * fps < frames:
        pasos.append(int(t * fps) + 1)
        t += (2.3, 1.7, 2.9)[k % 3]
        k += 1
    for f in pasos:
        for df, cierra in ((0, 0.0), (2, 1.0), (3, 1.0), (7, 0.0)):
            reposo = _parpados_de(act, f + df)
            for i, s in enumerate(("L", "R")):
                act.mover(f"{arriba}.{s}", 0, 0, reposo[i] * (1 - cierra) - baja * cierra)
                act.mover(f"{abajo}.{s}", 0, 0, max(reposo[2 + i] * (1 - cierra) + sube * cierra, getattr(act, "entrecierra", 0.0)))
                for n in (arriba, abajo):
                    act.pb[f"{n}.{s}"].keyframe_insert("location", frame=f + df)


ESPALDAS = math.cos(math.radians(105))       # con la cara a más de 105° de la cámara ya no se le ve


def de_espaldas(act, p, cuadros: list) -> int:
    """Visto de espaldas, la pieza negra de pestañas y cejas del actor asoma fuera del contorno de la cara y se lee como un
    broche o como la pata de unos lentes (lista del 28 dic, 240). En los cuadros en que la cara de `p` ya no se le ve a la
    cámara (o en que el actor no sale), esas piezas no se dibujan. Regresa en cuántos cuadros se quitaron."""
    sc = bpy.context.scene
    piezas = [o for o in (act.malla("eyelashes"), act.malla("eyebrows")) if o is not None]
    cabeza = act.malla("head") or act.malla("body")
    if not piezas or sc.camera is None or cabeza is None:
        return 0
    quitadas = 0
    for f in cuadros:
        sc.frame_set(f)
        frente = (p.cabeza.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
        hacia = (sc.camera.matrix_world.translation - p.cabeza.matrix_world.translation).normalized()
        fuera = cabeza.hide_render or frente.dot(hacia) < ESPALDAS
        quitadas += fuera
        for o in piezas:
            o.hide_render = fuera
            o.keyframe_insert("hide_render", frame=f)
    return quitadas


# ---------------------------------------------------------------- con el balón en las manos

# desde el centro del balón: hacia dónde queda la palma y hacia dónde van los dedos (de frente a la cámara, -y es adelante)
DOS_MANOS = {"l": ((0.96, 0.18, -0.2), (0, -0.7, 0.7)), "r": ((-0.96, 0.18, -0.2), (0, -0.7, 0.7))}


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _ve_el_balon(t: float, dura: float) -> float:
    """Cuánto mira el balón que sostiene (de 0 a 1): al empezar, y otra vez a media escena, justo antes de volver a
    ofrecerlo. Después de la primera mirada ya no lo volvía a ver (lista del 28 dic: 34 y 150)."""
    otra = _suave((t - 2.55) / 0.3) * (1 - _suave((t - 3.15) / 0.35)) if dura > 4.2 else 0.0
    return max(1 - _suave((t - 0.55) / 0.35), otra)


# lo más que el blanco de los ojos se aparta del frente de la cara: el resto lo hace la cabeza. Estos actores giran los
# ojos de más: con el blanco a 14° la pupila ya toca el párpado y a 20° el ojo queda en blanco
OJOS = math.radians(8)


def ojos_a(act, blancos: dict, cuadros: list) -> None:
    """Los ojos van a lo que el personaje mira: `blancos` = {cuadro: (punto del mundo, cuánto lo mira de 0 a 1)}. El doblaje
    deja el blanco de los ojos siempre frente a la cara, así que al bajar la cabeza hacia el balón o voltear hacia el
    número los ojos seguían viendo al frente y la mirada no llegaba a lo que tenía en las manos (lista del 28 dic: 34 y
    150)."""
    mira = act.pb.get("TGT-Eyes")
    if mira is None:
        return
    sc, cab = bpy.context.scene, act.pb["FK-Head"]
    for f in cuadros:
        punto, peso = blancos.get(f, (None, 0.0))
        if punto is None or peso <= 0.01:
            continue
        sc.frame_set(f)
        act._upd()
        ojos = cab.head + (cab.tail - cab.head).normalized() * 0.075
        frente = mira.matrix.translation - ojos                          # donde lo dejó el doblaje: frente a la cara
        hacia = act.rig.matrix_world.inverted() @ Vector(punto) - ojos
        giro = frente.rotation_difference(hacia)
        if giro.angle > OJOS:
            giro = Quaternion(giro.axis, OJOS)
        # a la misma distancia de siempre: con el blanco cerca, bizquea
        mira.matrix = Matrix.Translation(ojos + Quaternion().slerp(giro, peso) @ frente)
        mira.keyframe_insert("location", frame=f)


def sostener(p, f0: int, f1: int, fps: int, pos, radio: float, mira: float = 0.0) -> dict:
    """De frente, con el balón entre las dos manos a la altura del pecho y los codos doblados hacia afuera: lo mira, lo
    ofrece a la cámara (lo adelanta y lo regresa, dos veces) y lo mece como un volante (balón, manos y brazos juntos: antes
    el balón giraba solo con las manos quietas). Regresa la ruta del balón. Antes lo llevaba a la altura del cinturón, con
    los brazos casi estirados hacia abajo y los codos hacia atrás: de frente cada brazo se veía como un tubo recto del
    hombro a la mano, y el balón no se ofrecía (lista del 28 dic: L61, 231 y 5)."""
    import sports.personaje3d as P
    s, sc = p.s, bpy.context.scene
    inc = 4.0

    def centro(f: int) -> Vector:
        t = (f - f0) / fps
        ofrece = sum(_suave((t - t0) / 0.45) * (1 - _suave((t - t0 - 0.95) / 0.55)) for t0 in (0.9, 3.3))
        return Vector((0.012 * s * math.sin(1.1 * t), -(0.14 * s + radio) - 0.15 * s * ofrece - 0.008 * s * math.sin(1.7 * t),
                       0.315 * s + 0.035 * s * ofrece + 0.01 * s * math.sin(2.2 * t)))

    def giro(f: int) -> Matrix:
        t = (f - f0) / fps
        return Matrix.Rotation(math.radians(11 * math.sin(2.1 * t + 0.4)), 3, "Y") @ Matrix.Rotation(math.radians(8 * math.sin(1.5 * t)), 3, "Z")
    previo = {"l": None, "r": None}
    for f in range(f0, f1 + 1):
        c, g = centro(f), giro(f)
        kw = {}
        for lado, sx in (("r", -1), ("l", 1)):
            toca = c + g @ Vector((sx * (radio + 0.045 * s), 0.05 * s, -0.03 * s))
            previo[lado], (kw[f"eul_hombro_{lado}"], kw[f"eul_codo_{lado}"]) = P._brazo_hacia(s, sx, toca, previo[lado], polo=(sx * 1.0, 0.25, -0.45))
        t = (f - f0) / fps
        ve = _ve_el_balon(t, (f1 - f0) / fps)                    # primero mira el balón y luego a la cámara
        peso = math.sin(1.3 * t)
        p.pose(f, pos=Vector((pos[0] + 0.012 * s * peso, pos[1], p.alto_cadera)), mira=mira, inclina=inc, cabeza=16 * ve - 3 * (1 - ve),
               cabeza_gira=7 * ve + 3 * peso, pierna_l=2, pierna_r=2, rodilla_l=5, rodilla_r=5, abrep_l=-5, abrep_r=-5, tobillo_l=3, tobillo_r=3, **kw)
    ruta = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        m = p.torso.matrix_world
        ruta[f] = (m @ centro(f), m.to_3x3().normalized() @ giro(f))
    sc.frame_set(1)
    p.agarre = {"ruta": ruta, "r": radio, "manos": DOS_MANOS}
    p.mirada = {f: (ruta[f][0], _ve_el_balon((f - f0) / fps, (f1 - f0) / fps)) for f in ruta}
    return ruta


def al_costado(p, f0: int, f1: int, lado: str, radio: float) -> dict:
    """El balón bajo el brazo `lado`, apoyado en la cadera: va pegado al cuerpo y la mano lo aprieta por fuera."""
    s, sc = p.s, bpy.context.scene
    sx = 1 if lado == "l" else -1
    c = Vector((sx * (0.165 * s + radio * 0.97), -0.05 * s, 0.11 * s))
    ruta = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        m = p.torso.matrix_world
        ruta[f] = (m @ c, m.to_3x3().normalized())
    sc.frame_set(1)
    p.agarre = {"ruta": ruta, "r": radio, "manos": {lado: ((sx * 0.8, -0.3, 0.22), (sx * 0.1, -0.75, -0.6))}, "polos": {lado: (sx * 0.9, 0.9, -0.1)}}
    return ruta


def llevar(o, ruta: dict, base=(0.35, 0.1, 0.2)) -> None:
    """El balón sigue su ruta (centro y giro) cuadro por cuadro."""
    from mathutils import Euler
    b = Euler(base).to_matrix()
    o.rotation_mode = "QUATERNION"
    previo = None
    for f, (c, g) in ruta.items():
        q = (g @ b).to_quaternion()
        if previo is not None and q.dot(previo) < 0:
            q.negate()
        previo = q
        o.location, o.rotation_quaternion = c, q
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_quaternion", frame=f)
