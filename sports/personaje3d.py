"""Personajes 3D articulados para las escenas de Enty Sports (Blender / bpy).

Son muñecos estilizados (cápsulas redondeadas, sin cara ni marcas) con articulaciones: cadera, torso, cabeza,
hombros, codos, caderas, rodillas y tobillos. Las animaciones se calculan cuadro por cuadro:
correr, tirar a la canasta, patear, nadar, pedalear, batear, raquetazo, swing de golf, festejar, pensar.
"""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

from sports import tiempos as T

PIELES = [(0.93, 0.72, 0.56), (0.78, 0.55, 0.38), (0.55, 0.36, 0.22), (0.36, 0.22, 0.13), (0.98, 0.82, 0.68)]
PELO = [(0.05, 0.04, 0.03), (0.25, 0.14, 0.06), (0.6, 0.42, 0.18), (0.02, 0.02, 0.02)]
EQUIPOS = [((0.01, 0.58, 0.46), (0.02, 0.05, 0.15)), ((1.0, 0.58, 0.05), (0.02, 0.05, 0.15)),
           ((0.75, 0.05, 0.05), (0.95, 0.95, 0.95)), ((0.05, 0.25, 0.8), (0.95, 0.95, 0.95)),
           ((0.95, 0.95, 0.95), (0.05, 0.05, 0.08))]

_MATS: dict = {}


def _mat(nombre, color, rough=0.5, metal=0.0):
    key = (nombre, tuple(round(c, 3) for c in color))
    if key not in _MATS:
        m = bpy.data.materials.new(nombre)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*color, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        _MATS[key] = m
    return _MATS[key]


def _vacio(nombre, padre=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(nombre, None)
    bpy.context.collection.objects.link(e)
    e.empty_display_size = 0.1
    if padre is not None:
        e.parent = padre
    e.location = loc
    e.rotation_mode = "XYZ"
    return e


def _capsula(nombre, padre, largo, radio, mat, abajo=True, offset=(0, 0, 0)):
    """Cápsula que cuelga de la articulación (hacia abajo) o sube (abajo=False)."""
    bpy.ops.mesh.primitive_cylinder_add(radius=radio, depth=largo, vertices=20)
    c = bpy.context.object
    c.name = nombre
    for v in c.data.vertices:  # redondear las puntas
        z = v.co.z
        if abs(z) > largo / 2 - 1e-4:
            pass
    sub = c.modifiers.new("suave", "SUBSURF")
    sub.levels = sub.render_levels = 2
    for p in c.data.polygons:
        p.use_smooth = True
    c.data.materials.append(mat)
    c.parent = padre
    c.location = Vector(offset) + Vector((0, 0, -largo / 2 if abajo else largo / 2))
    return c


def _esfera(nombre, padre, radio, mat, loc=(0, 0, 0), escala=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radio, segments=24, ring_count=12)
    s = bpy.context.object
    s.name = nombre
    for p in s.data.polygons:
        p.use_smooth = True
    s.data.materials.append(mat)
    s.parent = padre
    s.location = loc
    s.scale = escala
    return s


class Personaje:
    """Un muñeco con articulaciones. `escala` 1 = 1.8 m de alto."""

    def __init__(self, nombre="p", pos=(0, 0, 0), escala=1.8, equipo=0, seed=0, mira=0.0):
        rnd = random.Random(seed)
        s = self.s = escala
        cam, sho = EQUIPOS[equipo % len(EQUIPOS)]
        piel = _mat("piel", rnd.choice(PIELES), 0.55)
        playera = _mat("playera", cam, 0.6)
        short = _mat("short", sho, 0.6)
        pelo = _mat("pelo", rnd.choice(PELO), 0.7)
        tenis = _mat("tenis", (0.95, 0.95, 0.95), 0.4)
        self.muslo_l, self.pierna_l = 0.44 * s, 0.43 * s
        self.alto_cadera = self.muslo_l + self.pierna_l + 0.07 * s
        self.base = Vector(pos)
        self.raiz = _vacio(f"{nombre}_raiz", loc=(pos[0], pos[1], pos[2] + self.alto_cadera))
        self.raiz.rotation_euler = (0, 0, mira)
        self.mira0 = mira
        self.torso = _vacio(f"{nombre}_torso", self.raiz)
        _capsula(f"{nombre}_tronco", self.torso, 0.5 * s, 0.17 * s, playera, abajo=False, offset=(0, 0, 0.02 * s))
        _esfera(f"{nombre}_pelvis", self.raiz, 0.16 * s, short, (0, 0, -0.02 * s), (1.05, 0.8, 0.7))
        self.cabeza = _vacio(f"{nombre}_cuello", self.torso, (0, 0, 0.58 * s))
        _esfera(f"{nombre}_cabeza", self.cabeza, 0.12 * s, piel, (0, 0, 0.1 * s), (0.95, 1.0, 1.08))
        _esfera(f"{nombre}_pelo", self.cabeza, 0.125 * s, pelo, (0, 0.012 * s, 0.135 * s), (1, 1.02, 0.75))
        self.j = {}
        for lado, sx in (("l", 1), ("r", -1)):
            h = self.j[f"hombro_{lado}"] = _vacio(f"{nombre}_hombro_{lado}", self.torso, (sx * 0.22 * s, 0, 0.47 * s))
            _esfera(f"{nombre}_manga_{lado}", h, 0.075 * s, playera, (0, 0, -0.03 * s))
            _capsula(f"{nombre}_brazo_{lado}", h, 0.28 * s, 0.055 * s, piel)
            c = self.j[f"codo_{lado}"] = _vacio(f"{nombre}_codo_{lado}", h, (0, 0, -0.28 * s))
            _capsula(f"{nombre}_antebrazo_{lado}", c, 0.26 * s, 0.048 * s, piel)
            self.j[f"mano_{lado}"] = _vacio(f"{nombre}_mano_{lado}", c, (0, 0, -0.29 * s))
            _esfera(f"{nombre}_manoesf_{lado}", self.j[f"mano_{lado}"], 0.055 * s, piel)
            k = self.j[f"cadera_{lado}"] = _vacio(f"{nombre}_cadera_{lado}", self.raiz, (sx * 0.1 * s, 0, -0.04 * s))
            _capsula(f"{nombre}_muslo_{lado}", k, self.muslo_l, 0.085 * s, short if True else piel)
            r = self.j[f"rodilla_{lado}"] = _vacio(f"{nombre}_rodilla_{lado}", k, (0, 0, -self.muslo_l))
            _capsula(f"{nombre}_pierna_{lado}", r, self.pierna_l, 0.06 * s, piel)
            t = self.j[f"tobillo_{lado}"] = _vacio(f"{nombre}_tobillo_{lado}", r, (0, 0, -self.pierna_l))
            bpy.ops.mesh.primitive_cube_add(size=1)
            pie = bpy.context.object
            pie.scale = (0.09 * s, 0.22 * s, 0.07 * s)
            pie.data.materials.append(tenis)
            sb = pie.modifiers.new("suave", "SUBSURF"); sb.levels = sb.render_levels = 2
            pie.parent = t
            pie.location = (0, -0.06 * s, -0.035 * s)
        self.todos = [self.raiz, self.torso, self.cabeza, *self.j.values()]

    # ------------------------------------------------------------ pose
    def pose(self, f: int, **a):
        """Ángulos en grados. adelante>0 mueve el brazo/pierna hacia el frente; rodilla>0 dobla hacia atrás."""
        r = math.radians
        self.torso.rotation_euler = (r(-a.get("inclina", 0)), r(a.get("ladea", 0)), r(a.get("gira", 0)))
        self.cabeza.rotation_euler = (r(-a.get("cabeza", 0)), 0, r(a.get("cabeza_gira", 0)))
        for lado, sx in (("l", 1), ("r", -1)):
            self.j[f"hombro_{lado}"].rotation_euler = (r(-a.get(f"brazo_{lado}", 0)), r(sx * a.get(f"abre_{lado}", 8)), 0)
            self.j[f"codo_{lado}"].rotation_euler = (r(-a.get(f"codo_{lado}", 10)), 0, 0)
            self.j[f"cadera_{lado}"].rotation_euler = (r(-a.get(f"pierna_{lado}", 0)), r(sx * a.get(f"abrep_{lado}", 0)), 0)
            self.j[f"rodilla_{lado}"].rotation_euler = (r(a.get(f"rodilla_{lado}", 0)), 0, 0)
            self.j[f"tobillo_{lado}"].rotation_euler = (r(-a.get(f"tobillo_{lado}", 0)), 0, 0)
        if "pos" in a:
            self.raiz.location = a["pos"]
        if "mira" in a or "acostado" in a:
            self.raiz.rotation_euler = (r(a.get("acostado", 0)), 0, a.get("mira", self.mira0))
        for o in self.todos:
            o.keyframe_insert("rotation_euler", frame=f)
        self.raiz.keyframe_insert("location", frame=f)

    def mano(self, lado="r") -> Vector:
        bpy.context.view_layer.update()
        return self.j[f"mano_{lado}"].matrix_world.translation.copy()

    def pie(self, lado="r") -> Vector:
        bpy.context.view_layer.update()
        return self.j[f"tobillo_{lado}"].matrix_world.translation.copy()


# ---------------------------------------------------------------- ciclos de movimiento

def _giro_corto(a0: float, a1: float, k: float) -> float:
    """Interpola un ángulo por el camino más corto."""
    d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    return a0 + d * k


def paso(p: Personaje, f: int, pos, mira: float, fase: float, amp: float, corre: bool) -> None:
    """Un cuadro del ciclo de zancada, a la velocidad que toque. El pie de apoyo se queda en el piso: la cadera
    baja cuando la pierna se inclina y, al correr, hay un momento de vuelo entre apoyos."""
    sn, cs = math.sin(fase), math.cos(fase)
    g = math.degrees(amp)
    k0 = 14.0 if corre else 6.0                       # rodilla de la pierna de apoyo
    flex = (95.0 if corre else 45.0) * min(1.15, amp / (0.55 if corre else 0.3))
    th = amp * sn if cs < 0 else -amp * sn            # la pierna que va hacia atrás es la de apoyo
    z = p.muslo_l * math.cos(th) + p.pierna_l * math.cos(th - math.radians(k0)) + 0.07 * p.s
    if corre:
        z += 0.07 * p.s * min(1.0, amp / 0.55) * abs(sn) ** 3   # vuelo en la máxima zancada
    brazo = (1.15 if corre else 0.8) * g
    p.pose(f, pos=Vector((pos[0], pos[1], pos[2] + z)), mira=mira,
           inclina=(6 + 12 * min(1.0, amp / 0.55)) if corre else 3, cabeza=-6 if corre else -2,
           gira=6 * sn * min(1.0, amp / 0.5),
           pierna_l=g * sn, pierna_r=-g * sn,
           rodilla_l=k0 + flex * max(0.0, cs) ** 1.2, rodilla_r=k0 + flex * max(0.0, -cs) ** 1.2,
           brazo_l=-brazo * sn, brazo_r=brazo * sn, codo_l=85 if corre else 20, codo_r=85 if corre else 20,
           tobillo_l=8, tobillo_r=8)


def correr(p: Personaje, f0: int, f1: int, fps: int, desde, hasta, cadencia=None, mira=None, frenar=False,
           fase: float = 0.0) -> float:
    """Va en línea recta de `desde` a `hasta`. La zancada se calcula con la velocidad real (camina si va despacio,
    corre si va rápido) para que los pies no patinen; con `frenar` llega desacelerando. Regresa la fase final."""
    d = Vector(hasta) - Vector(desde)
    ang = (math.atan2(d.y, d.x) + math.pi / 2) if mira is None else mira
    n = max(f1 - f0, 1)
    dist, dur = d.length, n / fps
    for f in range(f0, f1 + 1):
        k = (f - f0) / n
        if frenar:
            s_, v = 1 - (1 - k) ** 2, 2 * (1 - k) * dist / dur
        else:
            s_, v = k, dist / dur
        c, amp, corre_ = T.zancada(max(v, 0.05), p.s)
        fase += 2 * math.pi * c / fps
        if frenar and k > 0.85:                      # últimos pasos: se va irguiendo
            amp *= max(0.0, (1 - k) / 0.15)
        paso(p, f, Vector(desde).lerp(Vector(hasta), s_), ang, fase, amp, corre_)
    p.base = Vector(hasta)  # queda parado donde llegó (puede ser un escalón)
    return fase


def parado(p: Personaje, f0: int, f1: int, fps: int, mira=None, animo=0.0):
    """De pie respirando; con `animo` salta y festeja con los brazos arriba. Si venía mirando a otro lado,
    gira hacia `mira` en un momento (sin brincos de un cuadro a otro)."""
    pos0 = p.raiz.location.copy()
    m0 = p.raiz.rotation_euler.z
    m1 = mira if mira is not None else p.mira0
    vuelta = abs((m1 - m0 + math.pi) % (2 * math.pi) - math.pi)
    giro = max(1, int((0.3 + 0.3 * vuelta / math.pi) * fps))   # media vuelta tarda un poco más
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        entra = min(1.0, (f - f0) / giro)             # entra poco a poco a la pose
        entra = entra * entra * (3 - 2 * entra)
        m = _giro_corto(m0, m1, entra)
        if animo:
            # brinco con la gravedad del mundo: sube y baja en parábola y flexiona las piernas al caer
            ciclo = 0.91
            aire_s = ciclo * 0.5 * math.sqrt(min(animo, 1.0))
            u = t % ciclo
            if u < aire_s:
                salto = (0.5 * T.G * aire_s * u - 0.5 * T.G * u * u) * entra
                flex, aire = 0.0, 1.0
            else:
                salto, aire = 0.0, 0.0
                flex = math.sin(math.pi * (u - aire_s) / (ciclo - aire_s))
            pos = Vector((pos0.x, pos0.y, p.base.z + p.alto_cadera + salto - 0.07 * p.s * flex * entra))
            arr = (150 + 12 * math.sin(2 * math.pi * t / ciclo)) * entra
            p.pose(f, pos=pos, mira=m, brazo_l=arr, brazo_r=arr, abre_l=25, abre_r=25,
                   codo_l=15, codo_r=15, rodilla_l=8 + 38 * flex * entra, rodilla_r=8 + 38 * flex * entra,
                   pierna_l=4 + 18 * flex * entra, pierna_r=4 + 18 * flex * entra, cabeza=-10 * entra,
                   tobillo_l=-25 * aire, tobillo_r=-25 * aire)
        else:
            b = math.sin(2 * math.pi * 0.5 * t)
            p.pose(f, pos=Vector((pos0.x, pos0.y, p.base.z + p.alto_cadera)), mira=m,
                   brazo_l=5 + 3 * b, brazo_r=5 - 3 * b, codo_l=15, codo_r=15, inclina=2 * b)


def pensar(p: Personaje, f0: int, f1: int, fps: int):
    """Se rasca la cabeza (para las preguntas)."""
    pos0 = p.raiz.location.copy()
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        w = math.sin(2 * math.pi * 1.5 * t)
        p.pose(f, pos=Vector((pos0.x, pos0.y, p.alto_cadera)), brazo_r=150, abre_r=35, codo_r=120 + 15 * w,
               brazo_l=10, codo_l=60, cabeza=12, cabeza_gira=10 * w, ladea=4)


def tirar_canasta(p: Personaje, f0: int, fps: int, pos, mira=0.0):
    """Agacharse, saltar y soltar el balón con los brazos arriba. Regresa el cuadro en que suelta el balón."""
    dur = int(1.1 * fps)
    suelta = f0 + int(0.62 * fps)   # igual que T.f_canasta
    for f in range(f0, f0 + dur + int(0.8 * fps)):
        t = (f - f0) / fps
        if t < 0.35:      # agacharse
            k = t / 0.35
            z = p.alto_cadera - 0.18 * p.s * k
            pose = dict(rodilla_l=55 * k, rodilla_r=55 * k, pierna_l=30 * k, pierna_r=30 * k, brazo_l=60 + 40 * k,
                        brazo_r=60 + 40 * k, codo_l=110, codo_r=110)
        elif t < 0.95:    # salto y tiro (parábola real: 0.6 s en el aire)
            k = (t - 0.35) / 0.6
            u = t - 0.35
            z = p.alto_cadera + 0.5 * T.G * 0.6 * u - 0.5 * T.G * u * u
            arr = 100 + 70 * min(1, k * 2)
            pose = dict(rodilla_l=15, rodilla_r=15, pierna_l=5, pierna_r=5, brazo_l=arr, brazo_r=arr,
                        codo_l=max(5, 110 - 200 * k), codo_r=max(5, 110 - 200 * k), tobillo_l=-30, tobillo_r=-30)
        else:             # aterriza amortiguando con las rodillas y sigue el balón con la mirada
            a = math.sin(math.pi * min(1.0, (t - 0.95) / 0.35))
            z = p.alto_cadera - 0.07 * p.s * a
            pose = dict(brazo_l=150, brazo_r=150, codo_l=10, codo_r=10, cabeza=-15, rodilla_l=8 + 38 * a,
                        rodilla_r=8 + 38 * a, pierna_l=4 + 18 * a, pierna_r=4 + 18 * a)
        p.pose(f, pos=Vector((pos[0], pos[1], z)), mira=mira, **pose)
    return suelta


def patear(p: Personaje, f0: int, fps: int, desde, balon_pos, mira):
    """Carrera corta hacia el balón y patada con la derecha. Regresa el cuadro del contacto."""
    f_llega, contacto = T.f_patada(fps, f0)
    llega = Vector(balon_pos) - (Vector(balon_pos) - Vector(desde)).normalized() * 0.55 * p.s
    correr(p, f0, f_llega, fps, desde, (llega.x, llega.y, 0))
    for f in range(f_llega, f_llega + int(1.0 * fps)):
        t = (f - f_llega) / fps
        if t < 0.25:      # pierna atrás
            k = t / 0.25
            pr, rr, br = -45 * k, 80 * k, -40 * k
        elif t < 0.45:    # golpe
            k = (t - 0.25) / 0.2
            pr, rr, br = -45 + 125 * k, 80 - 80 * k, -40 + 70 * k
        else:             # seguir
            pr, rr, br = 80 - 60 * (t - 0.45), 0, 30
        p.pose(f, pos=Vector((llega.x, llega.y, p.alto_cadera)), mira=p.raiz.rotation_euler.z, pierna_r=pr, rodilla_r=rr,
               pierna_l=-5, rodilla_l=15, brazo_l=br + 20, brazo_r=-br, abre_l=40, abre_r=30, codo_l=30, codo_r=30,
               inclina=-8 if t > 0.25 else 6)
    return contacto


def brazada(p: Personaje, f: int, pos, mira: float, fase: float) -> None:
    """Un cuadro de crol: cuerpo acostado boca abajo, brazos en molino, rolido de hombros y patada corta."""
    z = pos[2] + 0.03 * p.s * math.sin(fase * 2)
    p.pose(f, pos=Vector((pos[0], pos[1], z)), mira=mira, acostado=-90 + 4 * math.sin(fase * 2),
           brazo_l=math.degrees(fase) % 360, brazo_r=(math.degrees(fase) + 180) % 360, codo_l=20, codo_r=20,
           pierna_l=12 * math.sin(fase * 3), pierna_r=-12 * math.sin(fase * 3), rodilla_l=10, rodilla_r=10,
           cabeza=-30, gira=15 * math.sin(fase))


def nadar(p: Personaje, f0: int, f1: int, fps: int, desde, hasta, z_agua=0.5):
    """Crol en línea recta (mundo fijo)."""
    d = Vector(hasta) - Vector(desde)
    ang = math.atan2(d.y, d.x) + math.pi / 2
    for f in range(f0, f1 + 1):
        k = (f - f0) / max(f1 - f0, 1)
        pos = Vector(desde).lerp(Vector(hasta), k)
        brazada(p, f, (pos.x, pos.y, z_agua), ang, 2 * math.pi * 0.9 * (f - f0) / fps)


def bicicleta(color=(0.85, 0.1, 0.1)):
    """Bici sencilla: dos ruedas, cuadro y manubrio. Regresa (objeto padre, ruedas)."""
    padre = _vacio("bici")
    negro = _mat("llanta", (0.03, 0.03, 0.03), 0.6)
    cuadro = _mat("cuadro", color, 0.3, 0.5)
    ruedas = []
    for x in (-1.0, 1.0):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.62, minor_radius=0.06, location=(x, 0, 0.68),
                                         rotation=(math.radians(90), 0, 0), major_segments=48)
        r = bpy.context.object; r.data.materials.append(negro); r.parent = padre
        r.rotation_mode = "XYZ"
        ruedas.append(r)
        metal = _mat("rayos", (0.75, 0.77, 0.8), 0.3, 0.9)
        for k in range(4):   # rayos: hijos de la rueda, giran con ella
            bpy.ops.mesh.primitive_cylinder_add(radius=0.014, depth=1.2, vertices=8,
                                                rotation=(math.radians(90), 0, math.radians(45 * k)))
            ry = bpy.context.object; ry.data.materials.append(metal); ry.parent = r
    for a, b in (((-1.0, 0.68), (-0.05, 1.45)), ((-0.05, 1.45), (0.85, 1.55)), ((0.85, 1.55), (1.0, 0.68)),
                 ((-1.0, 0.68), (0.0, 0.7)), ((0.0, 0.7), (-0.05, 1.45)), ((0.0, 0.7), (0.85, 1.55))):
        va, vb = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1]))
        m = (va + vb) / 2
        bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=(vb - va).length, location=m)
        c = bpy.context.object
        c.rotation_euler = (vb - va).to_track_quat("Z", "Y").to_euler()
        c.data.materials.append(cuadro); c.parent = padre
    return padre, ruedas


RADIO_RUEDA = 0.68


def pedalada(p: Personaje, bici, ruedas, f: int, base, ang: float, fase: float, giro: float) -> None:
    """Un cuadro en la bici: `giro` es el ángulo de las ruedas (distancia recorrida / radio: ruedan sin patinar)
    y `fase` el de los pedales."""
    base = Vector(base)
    bici.location = base
    bici.rotation_euler = (0, 0, ang)
    bici.keyframe_insert("location", frame=f)
    bici.keyframe_insert("rotation_euler", frame=f)
    for r in ruedas:
        r.rotation_euler = (math.radians(90), giro, 0)
        r.keyframe_insert("rotation_euler", frame=f)
    asiento = base + Vector((-0.05 * math.cos(ang), -0.05 * math.sin(ang), 1.5))
    p.pose(f, pos=Vector((asiento.x, asiento.y, asiento.z + 0.05)), mira=ang + math.pi / 2, inclina=35,
           pierna_l=65 + 25 * math.sin(fase), pierna_r=65 - 25 * math.sin(fase),
           rodilla_l=70 + 30 * math.cos(fase), rodilla_r=70 - 30 * math.cos(fase),
           brazo_l=70, brazo_r=70, codo_l=25, codo_r=25, cabeza=-25, ladea=2.5 * math.sin(fase))


def pedalear(p: Personaje, bici, ruedas, f0: int, f1: int, fps: int, desde, hasta):
    """Recorre una recta en bici (mundo fijo)."""
    d = Vector(hasta) - Vector(desde)
    ang = math.atan2(d.y, d.x)
    for f in range(f0, f1 + 1):
        k = (f - f0) / max(f1 - f0, 1)
        dist = d.length * k
        pedalada(p, bici, ruedas, f, Vector(desde).lerp(Vector(hasta), k), ang, dist / RADIO_RUEDA / 2.6,
                 dist / RADIO_RUEDA)


def batear(p: Personaje, f0: int, fps: int, pos, mira, objeto=None, golf=False):
    """Swing (béisbol / golf / tenis): gira el torso con los brazos juntos. Regresa el cuadro del golpe."""
    golpe = f0 + int(0.55 * fps)
    for f in range(f0, f0 + int(1.4 * fps)):
        t = (f - f0) / fps
        if t < 0.4:
            g = -70 * (t / 0.4)
        elif t < 0.7:
            g = -70 + 200 * ((t - 0.4) / 0.3)
        else:
            g = 130
        p.pose(f, pos=Vector((pos[0], pos[1], p.alto_cadera - 0.05 * p.s)), mira=mira, gira=g,
               brazo_l=2 if golf else 80, brazo_r=2 if golf else 80,
               abre_l=-25, abre_r=-25, codo_l=6 if golf else 20, codo_r=6 if golf else 20, rodilla_l=20, rodilla_r=20,
               pierna_l=10, pierna_r=10, abrep_l=12, abrep_r=12, inclina=40 if golf else 15,
               cabeza=20 if golf else 0)
    return golpe


def raqueta(p: Personaje, lado="r"):
    m = _mat("raqueta", (0.1, 0.1, 0.12), 0.4)
    cuerdas = _mat("cuerdas", (0.95, 0.95, 0.9), 0.6)
    h = p.j[f"mano_{lado}"]
    bpy.ops.mesh.primitive_cylinder_add(radius=0.025 * p.s, depth=0.3 * p.s)
    mango = bpy.context.object; mango.data.materials.append(m); mango.parent = h
    mango.location = (0, 0, -0.15 * p.s)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.15 * p.s, minor_radius=0.015 * p.s, location=(0, 0, -0.45 * p.s),
                                     rotation=(0, math.radians(90), 0))
    aro = bpy.context.object; aro.data.materials.append(m); aro.parent = h
    bpy.ops.mesh.primitive_cylinder_add(radius=0.14 * p.s, depth=0.005, location=(0, 0, -0.45 * p.s),
                                        rotation=(0, math.radians(90), 0))
    red = bpy.context.object; red.data.materials.append(cuerdas); red.parent = h
    return red


def bate(p: Personaje, lado="r", golf=False):
    m = _mat("bate", (0.75, 0.55, 0.3) if not golf else (0.7, 0.72, 0.75), 0.4, 0.0 if not golf else 0.8)
    h = p.j[f"mano_{lado}"]
    bpy.ops.mesh.primitive_cone_add(radius1=0.025 * p.s, radius2=0.05 * p.s if not golf else 0.012 * p.s,
                                    depth=0.8 * p.s)
    b = bpy.context.object; b.data.materials.append(m); b.parent = h
    b.location = (0, 0, -0.4 * p.s)
    dulce = _vacio("punto_dulce", h, (0, 0, (-0.76 if golf else -0.62) * p.s))
    return dulce
