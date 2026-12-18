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

def correr(p: Personaje, f0: int, f1: int, fps: int, desde, hasta, cadencia=2.6, mira=None):
    """Corre en línea recta de `desde` a `hasta` (en el piso)."""
    d = Vector(hasta) - Vector(desde)
    ang = math.atan2(d.y, d.x) - math.pi / 2 if mira is None else mira
    for f in range(f0, f1 + 1):
        k = (f - f0) / max(f1 - f0, 1)
        ph = 2 * math.pi * cadencia * (f - f0) / fps
        sn = math.sin(ph)
        pos = Vector(desde).lerp(Vector(hasta), k)
        pos.z = pos.z + p.alto_cadera + 0.05 * p.s * abs(math.cos(ph))
        p.pose(f, pos=pos, mira=ang + math.pi, inclina=14, cabeza=-8,
               pierna_l=40 * sn, pierna_r=-40 * sn,
               rodilla_l=20 + 55 * max(0, -sn), rodilla_r=20 + 55 * max(0, sn),
               brazo_l=-45 * sn, brazo_r=45 * sn, codo_l=85, codo_r=85, tobillo_l=10, tobillo_r=10)
    p.base = Vector(hasta)  # queda parado donde llegó (puede ser un escalón)


def parado(p: Personaje, f0: int, f1: int, fps: int, mira=None, animo=0.0):
    """De pie respirando; con `animo` salta y festeja con los brazos arriba."""
    pos0 = p.raiz.location.copy()
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        if animo:
            ph = 2 * math.pi * 1.6 * t
            salto = max(0.0, math.sin(ph)) * 0.35 * p.s * animo
            pos = Vector((pos0.x, pos0.y, p.base.z + p.alto_cadera + salto))
            arr = 150 + 15 * math.sin(ph * 2)
            p.pose(f, pos=pos, mira=mira if mira is not None else p.mira0, brazo_l=arr, brazo_r=arr, abre_l=25, abre_r=25,
                   codo_l=15, codo_r=15, rodilla_l=10 + 25 * (1 - max(0, math.sin(ph))),
                   rodilla_r=10 + 25 * (1 - max(0, math.sin(ph))), pierna_l=8, pierna_r=8, cabeza=-10)
        else:
            b = math.sin(2 * math.pi * 0.5 * t)
            p.pose(f, pos=Vector((pos0.x, pos0.y, p.base.z + p.alto_cadera)), mira=mira if mira is not None else p.mira0,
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
    suelta = f0 + int(0.62 * fps)
    for f in range(f0, f0 + dur + int(0.8 * fps)):
        t = (f - f0) / fps
        if t < 0.35:      # agacharse
            k = t / 0.35
            z = p.alto_cadera - 0.18 * p.s * k
            pose = dict(rodilla_l=55 * k, rodilla_r=55 * k, pierna_l=30 * k, pierna_r=30 * k, brazo_l=60 + 40 * k,
                        brazo_r=60 + 40 * k, codo_l=110, codo_r=110)
        elif t < 1.1:     # salto y tiro
            k = (t - 0.35) / 0.75
            z = p.alto_cadera + 0.45 * p.s * math.sin(math.pi * k)
            arr = 100 + 70 * min(1, k * 2)
            pose = dict(rodilla_l=15, rodilla_r=15, pierna_l=5, pierna_r=5, brazo_l=arr, brazo_r=arr,
                        codo_l=max(5, 110 - 200 * k), codo_r=max(5, 110 - 200 * k), tobillo_l=-30, tobillo_r=-30)
        else:             # aterriza y mira
            z = p.alto_cadera
            pose = dict(brazo_l=150, brazo_r=150, codo_l=10, codo_r=10, cabeza=-15)
        p.pose(f, pos=Vector((pos[0], pos[1], z)), mira=mira, **pose)
    return suelta


def patear(p: Personaje, f0: int, fps: int, desde, balon_pos, mira):
    """Carrera corta hacia el balón y patada con la derecha. Regresa el cuadro del contacto."""
    f_llega = f0 + int(0.75 * fps)
    plant = Vector(balon_pos) + Vector((0.35 * p.s * math.cos(mira), 0.35 * p.s * math.sin(mira), 0)) * 0
    llega = Vector(balon_pos) - (Vector(balon_pos) - Vector(desde)).normalized() * 0.55 * p.s
    correr(p, f0, f_llega, fps, desde, (llega.x, llega.y, 0), cadencia=2.4)
    contacto = f_llega + int(0.25 * fps)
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


def nadar(p: Personaje, f0: int, f1: int, fps: int, desde, hasta, z_agua=0.5):
    """Crol: cuerpo acostado boca abajo, brazos en molino y patada corta."""
    for f in range(f0, f1 + 1):
        k = (f - f0) / max(f1 - f0, 1)
        ph = 2 * math.pi * 0.9 * (f - f0) / fps
        pos = Vector(desde).lerp(Vector(hasta), k)
        d = Vector(hasta) - Vector(desde)
        ang = math.atan2(d.y, d.x) - math.pi / 2
        pos.z = z_agua + 0.03 * p.s * math.sin(ph * 2)
        p.pose(f, pos=pos, mira=ang + math.pi, acostado=-90 + 4 * math.sin(ph * 2),
               brazo_l=(math.degrees(ph) % 360) + 0, brazo_r=(math.degrees(ph) + 180) % 360, codo_l=20, codo_r=20,
               pierna_l=12 * math.sin(ph * 3), pierna_r=-12 * math.sin(ph * 3), rodilla_l=10, rodilla_r=10,
               cabeza=-30, gira=15 * math.sin(ph))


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
    for a, b in (((-1.0, 0.68), (-0.05, 1.45)), ((-0.05, 1.45), (0.85, 1.55)), ((0.85, 1.55), (1.0, 0.68)),
                 ((-1.0, 0.68), (0.0, 0.7)), ((0.0, 0.7), (-0.05, 1.45)), ((0.0, 0.7), (0.85, 1.55))):
        va, vb = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1]))
        m = (va + vb) / 2
        bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=(vb - va).length, location=m)
        c = bpy.context.object
        c.rotation_euler = (vb - va).to_track_quat("Z", "Y").to_euler()
        c.data.materials.append(cuadro); c.parent = padre
    return padre, ruedas


def pedalear(p: Personaje, bici, ruedas, f0: int, f1: int, fps: int, desde, hasta):
    d = Vector(hasta) - Vector(desde)
    ang = math.atan2(d.y, d.x)
    for f in range(f0, f1 + 1):
        k = (f - f0) / max(f1 - f0, 1)
        ph = 2 * math.pi * 1.4 * (f - f0) / fps
        base = Vector(desde).lerp(Vector(hasta), k)
        bici.location = base
        bici.rotation_euler = (0, 0, ang)
        bici.keyframe_insert("location", frame=f)
        bici.keyframe_insert("rotation_euler", frame=f)
        for r in ruedas:
            r.rotation_euler = (math.radians(90), -ph * 1.6, 0)
            r.keyframe_insert("rotation_euler", frame=f)
        asiento = base + Vector((-0.05 * math.cos(ang), -0.05 * math.sin(ang), 1.5))
        p.pose(f, pos=Vector((asiento.x, asiento.y, asiento.z + 0.05)), mira=ang - math.pi / 2 + math.pi, inclina=35,
               pierna_l=65 + 25 * math.sin(ph), pierna_r=65 - 25 * math.sin(ph),
               rodilla_l=70 + 30 * math.cos(ph), rodilla_r=70 - 30 * math.cos(ph),
               brazo_l=70, brazo_r=70, codo_l=25, codo_r=25, cabeza=-25)


def batear(p: Personaje, f0: int, fps: int, pos, mira, objeto=None):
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
        p.pose(f, pos=Vector((pos[0], pos[1], p.alto_cadera - 0.05 * p.s)), mira=mira, gira=g, brazo_l=80, brazo_r=80,
               abre_l=-25, abre_r=-25, codo_l=20, codo_r=20, rodilla_l=20, rodilla_r=20, pierna_l=10, pierna_r=10,
               abrep_l=12, abrep_r=12, inclina=15)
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


def bate(p: Personaje, lado="r", golf=False):
    m = _mat("bate", (0.75, 0.55, 0.3) if not golf else (0.7, 0.72, 0.75), 0.4, 0.0 if not golf else 0.8)
    h = p.j[f"mano_{lado}"]
    bpy.ops.mesh.primitive_cone_add(radius1=0.025 * p.s, radius2=0.05 * p.s if not golf else 0.012 * p.s,
                                    depth=0.8 * p.s)
    b = bpy.context.object; b.data.materials.append(m); b.parent = h
    b.location = (0, 0, -0.4 * p.s)
