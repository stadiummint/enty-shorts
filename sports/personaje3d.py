"""Personajes 3D articulados para las escenas de Enty Sports (Blender / bpy).

Son muñecos estilizados (cápsulas redondeadas, sin cara ni marcas) con articulaciones: cadera, torso, cabeza,
hombros, codos, caderas, rodillas y tobillos. Las animaciones se calculan cuadro por cuadro:
correr, tirar a la canasta, patear, nadar, pedalear, batear, raquetazo, swing de golf, festejar, pensar.
"""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Matrix, Vector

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
        """Ángulos en grados. brazo/pierna>0 los mueve hacia el frente; rodilla>0 dobla hacia atrás; inclina>0
        echa el torso hacia adelante (los brazos van respecto al torso); cabeza>0 mira hacia abajo y <0 hacia arriba."""
        r = math.radians
        self.torso.rotation_euler = (r(a.get("inclina", 0)), r(a.get("ladea", 0)), r(a.get("gira", 0)))
        self.cabeza.rotation_euler = (r(a.get("cabeza", 0)), 0, r(a.get("cabeza_gira", 0)))
        for lado, sx in (("l", 1), ("r", -1)):
            self.j[f"hombro_{lado}"].rotation_euler = a.get(f"eul_hombro_{lado}") or (
                r(-a.get(f"brazo_{lado}", 0)), r(sx * a.get(f"abre_{lado}", 8)), 0)
            self.j[f"codo_{lado}"].rotation_euler = a.get(f"eul_codo_{lado}") or (r(-a.get(f"codo_{lado}", 10)), 0, 0)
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
    inc = (5 + 9 * min(1.0, amp / 0.55)) if corre else 3    # el cuerpo se echa hacia adelante al correr
    p.pose(f, pos=Vector((pos[0], pos[1], pos[2] + z)), mira=mira,
           inclina=inc, cabeza=-inc * 0.6,                    # la mirada sigue al frente
           gira=6 * sn * min(1.0, amp / 0.5),
           pierna_l=g * sn, pierna_r=-g * sn,
           rodilla_l=k0 + flex * max(0.0, cs) ** 1.2, rodilla_r=k0 + flex * max(0.0, -cs) ** 1.2,
           brazo_l=inc - brazo * sn, brazo_r=inc + brazo * sn, codo_l=85 if corre else 20, codo_r=85 if corre else 20,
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


def _entre(claves: list, t: float) -> dict:
    """Pose en el instante t a partir de poses clave [(segundo, pose)], pasando suave de una a otra."""
    if t <= claves[0][0]:
        return dict(claves[0][1])
    for (t0, a), (t1, b) in zip(claves, claves[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            k = k * k * (3 - 2 * k)
            return {n: a.get(n, 0.0) + (b.get(n, 0.0) - a.get(n, 0.0)) * k for n in set(a) | set(b)}
    return dict(claves[-1][1])


def rematar(p: Personaje, f0: int, fps: int, pos, mira=0.0) -> int:
    """Remate de voleibol: se agacha con los brazos atrás, salta, arma el brazo derecho detrás de la cabeza y,
    en lo más alto del salto, le pega al balón hacia abajo. Cae amortiguando con las rodillas. El salto es una
    parábola real (0.80 s en el aire, unos 80 cm de salto: la mano pasa bien por encima de la red). Regresa el cuadro del golpe (el mismo de `T.f_remate`)."""
    aire, agacha = 0.80, 0.30
    golpe = f0 + int((agacha + aire / 2) * fps)
    claves = [
        (0.00, dict(codo_l=10, codo_r=10)),
        (agacha, dict(rodilla_l=60, rodilla_r=60, pierna_l=32, pierna_r=32, brazo_l=-45, brazo_r=-45, codo_l=15,
                      codo_r=15, inclina=14)),
        (0.56, dict(rodilla_l=14, rodilla_r=30, pierna_l=4, pierna_r=-8, brazo_l=150, brazo_r=172, codo_l=10,
                    codo_r=100, inclina=-12, tobillo_l=-30, tobillo_r=-30, cabeza=-18)),
        (agacha + aire / 2, dict(rodilla_l=12, rodilla_r=18, pierna_l=6, pierna_r=-4, brazo_l=70, brazo_r=152,
                                 codo_l=30, codo_r=4, inclina=6, tobillo_l=-30, tobillo_r=-30, cabeza=-8)),
        (0.86, dict(rodilla_l=10, rodilla_r=10, pierna_l=8, pierna_r=8, brazo_l=15, brazo_r=35, codo_l=25, codo_r=20,
                    inclina=14, tobillo_l=-25, tobillo_r=-25)),
        (agacha + aire, dict(rodilla_l=20, rodilla_r=20, pierna_l=10, pierna_r=10, brazo_l=15, brazo_r=20, codo_l=25,
                             codo_r=25, inclina=10)),
        (agacha + aire + 0.16, dict(rodilla_l=48, rodilla_r=48, pierna_l=24, pierna_r=24, brazo_l=25, brazo_r=25,
                                    codo_l=30, codo_r=30, inclina=12)),
        (agacha + aire + 0.42, dict(rodilla_l=4, rodilla_r=4, codo_l=10, codo_r=10)),
    ]
    for f in range(f0, f0 + int((agacha + aire + 0.45) * fps) + 1):
        t = (f - f0) / fps
        if t < agacha:
            z = p.alto_cadera - 0.2 * p.s * (t / agacha) ** 2
        elif t < agacha + aire:
            u = t - agacha
            z = p.alto_cadera - 0.2 * p.s * max(0.0, 1 - u / 0.08) + 0.5 * T.G * aire * u - 0.5 * T.G * u * u
        else:
            z = p.alto_cadera - 0.09 * p.s * math.sin(math.pi * min(1.0, (t - agacha - aire) / 0.42))
        p.pose(f, pos=Vector((pos[0], pos[1], z)), mira=mira, **_entre(claves, t))
    return golpe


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


def gafas_de_nado(p: Personaje) -> None:
    """Goggles de natación: dos lentes oscuros y su banda. Los muñecos no tienen cara, así que sin ellos no se
    nota hacia dónde mira el nadador; con los goggles se ve cuando gira la cabeza para respirar."""
    s = p.s
    oscuro = _mat("goggles", (0.04, 0.06, 0.16), 0.22)
    for sx in (-1, 1):
        _esfera(f"{p.raiz.name}_lente{sx}", p.cabeza, 0.036 * s, oscuro, (sx * 0.045 * s, -0.106 * s, 0.085 * s),
                (1.0, 0.5, 0.8))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.119 * s, minor_radius=0.011 * s, major_segments=32, minor_segments=8)
    banda = bpy.context.object
    banda.name = f"{p.raiz.name}_banda"
    for cara in banda.data.polygons:
        cara.use_smooth = True
    banda.data.materials.append(oscuro)
    banda.parent = p.cabeza
    banda.location = (0, 0.002 * s, 0.088 * s)
    banda.scale = (0.97, 1.02, 1.0)


def _avance_brazo(vueltas: float) -> float:
    """Avance del brazo de crol (en vueltas) cuando el ciclo lleva `vueltas`: va lento al entrar y deslizar
    estirado al frente, y rápido al terminar el jalón y sacar la mano. Es continuo: nunca salta de una vuelta
    a la siguiente, así el desenfoque de movimiento no dibuja un giro completo en un solo cuadro."""
    n = math.floor(vueltas)
    u = vueltas - n
    return n + u - 0.5 * math.sin(2 * math.pi * u) / (2 * math.pi)


# Por dónde pasa la mano en un ciclo de crol: (momento del ciclo, hacia afuera, hacia arriba, hacia adelante),
# medido desde el hombro en tallas del muñeco. 0 = la mano entra al agua; 0.5 = sale junto a la cadera.
_MANO_CROL = [
    (0.00, 0.02, -0.02, 0.545),   # entra al frente, casi estirada
    (0.10, 0.02, -0.06, 0.555),   # desliza
    (0.22, 0.04, -0.24, 0.36),    # agarra el agua
    (0.34, -0.10, -0.40, 0.02),   # jala por debajo del cuerpo
    (0.44, 0.00, -0.25, -0.36),   # empuja hacia la cadera
    (0.50, 0.08, -0.03, -0.50),   # sale junto a la cadera
    (0.60, 0.20, 0.10, -0.40),    # se levanta: el codo va por delante
    (0.75, 0.36, 0.13, 0.00),     # regresa por fuera, baja, con el codo arriba
    (0.90, 0.16, 0.12, 0.40),     # se estira hacia el frente
]


def _mano_crol(k: float) -> Vector:
    """Posición de la mano en el momento k del ciclo (curva suave y cerrada que pasa por `_MANO_CROL`)."""
    n = len(_MANO_CROL)
    i = max(j for j in range(n) if _MANO_CROL[j][0] <= k)

    def punto(j):
        q = _MANO_CROL[j % n]
        return q[0] + j // n, Vector(q[1:])

    (k0, p0), (k1, p1), (k2, p2), (k3, p3) = punto(i - 1), punto(i), punto(i + 1), punto(i + 2)
    t = (k - k1) / (k2 - k1)
    m1, m2 = (p2 - p0) * ((k2 - k1) / (k2 - k0)), (p3 - p1) * ((k2 - k1) / (k3 - k1))
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * p1 + (t ** 3 - 2 * t ** 2 + t) * m1
            + (-2 * t ** 3 + 3 * t ** 2) * p2 + (t ** 3 - t ** 2) * m2)


def _cerca(x: float, ref: float) -> float:
    """El mismo ángulo `x`, sumándole las vueltas que hagan falta para quedar junto a `ref`."""
    return x + 2 * math.pi * round((ref - x) / (2 * math.pi))


def _angulos_brazo(u: Vector, f: Vector, previo: tuple | None) -> tuple:
    """Giros de hombro (a, c) y de codo (dobla, tuerce) para que el brazo apunte hacia `u` y el antebrazo hacia
    `f` (direcciones en el torso). Cada dirección tiene dos soluciones; se toma la más cercana a la del cuadro
    anterior para que ningún ángulo dé un salto (un salto se vería como un giro completo en el desenfoque)."""
    def elige(x, y, i):
        if previo is None:
            return x, y
        return min(((_cerca(x, previo[i]), _cerca(y, previo[i + 1])), (_cerca(-x, previo[i]), _cerca(y + math.pi, previo[i + 1]))),
                   key=lambda o: abs(o[0] - previo[i]) + abs(o[1] - previo[i + 1]))

    a = math.acos(max(-1.0, min(1.0, -u.z)))
    c = math.atan2(-u.x, u.y) if math.hypot(u.x, u.y) > 1e-4 else (previo[1] if previo else 0.0)
    a, c = elige(a, c, 0)
    fl = (Matrix.Rotation(c, 3, "Z") @ Matrix.Rotation(a, 3, "X")).transposed() @ f
    dobla = math.acos(max(-1.0, min(1.0, -fl.z)))
    tuerce = math.atan2(fl.x, -fl.y) if math.hypot(fl.x, fl.y) > 1e-4 else (previo[3] if previo else 0.0)
    dobla, tuerce = elige(dobla, tuerce, 2)
    return a, c, dobla, tuerce


def brazada(p: Personaje, f: int, pos, mira: float, fase: float) -> None:
    """Un cuadro de crol. `fase` avanza 2π por ciclo; la mano derecha entra al agua en cada vuelta completa y
    la izquierda media vuelta después (ver `tiempos.entradas_mano`).
    - Brazos: cada mano sigue el recorrido de `_MANO_CROL` (entra al frente y desliza, jala por debajo del
      cuerpo hasta la cadera, sale y regresa por fuera, baja, con el codo arriba). El codo y el hombro se
      resuelven a partir de la mano, así que el brazo nunca queda tieso ni apuntando al cielo.
    - Cuerpo: los hombros ruedan hacia el brazo que jala; la cadera casi no. Medio cuerpo va bajo el agua.
    - Cabeza: mira al fondo y, un ciclo sí y uno no, gira a la derecha para respirar mientras ese brazo regresa.
    - Piernas: patada de seis tiempos, corta, con la rodilla suelta y las puntas estiradas."""
    s = p.s
    v = fase / (2 * math.pi)
    ur = v - math.floor(v)
    rueda = -26 * math.sin(2 * math.pi * (ur - 0.5))           # hombro derecho arriba cuando ese brazo regresa
    g = math.radians(rueda)
    al_torso = Matrix.Rotation(-g, 3, "Z")
    l1, l2 = 0.28 * s, 0.29 * s
    estado = p.__dict__.setdefault("_crol", {})
    eul = {}
    for lado, sx, vl in (("r", -1, v), ("l", 1, v + 0.5)):
        w = _avance_brazo(vl)
        k = w - math.floor(w)                       # 0 entra · 0.5 sale por la cadera · 1 vuelve a entrar
        hombro = Matrix.Rotation(g, 3, "Z") @ Vector((sx * 0.22 * s, 0, 0.47 * s))
        d = _mano_crol(k) * s
        mano = hombro + Vector((sx * d.x, d.y, d.z))
        # el codo: afuera durante el jalón y arriba durante el regreso
        fuera = 0.5 - 0.5 * math.cos(2 * math.pi * (k - 0.25))
        polo = Vector((sx * (1.0 - 0.65 * fuera), 0.25 + 0.75 * fuera, 0.0))
        linea = mano - hombro
        largo = max(abs(l1 - l2) + 1e-4, min(linea.length, (l1 + l2) * 0.999))
        n = linea.normalized()
        m = (polo - n * polo.dot(n)).normalized()
        ca = (l1 * l1 + largo * largo - l2 * l2) / (2 * l1 * largo)
        codo = hombro + n * (l1 * ca) + m * (l1 * math.sqrt(max(0.0, 1 - ca * ca)))
        mano = hombro + n * largo
        ang = _angulos_brazo(al_torso @ (codo - hombro).normalized(), al_torso @ (mano - codo).normalized(),
                             estado.get(lado))
        estado[lado] = ang
        eul[lado] = ((ang[0], 0.0, ang[1]), (-ang[2], 0.0, ang[3]))
    respira = 0.0
    if math.floor(v) % 2 == 0 and 0.46 < ur < 0.98:              # gira la cara a la derecha, toma aire y regresa
        respira = math.sin(math.pi * (ur - 0.46) / 0.52) ** 0.8
    pat = math.sin(fase * 3)
    z = pos[2] + 0.02 * s * math.sin(fase * 2)
    x = pos[0] + 0.035 * s * math.sin(fase * 2 - 0.7)            # cada jalón lo empuja un poco hacia adelante
    p.pose(f, pos=Vector((x, pos[1], z)), mira=mira, acostado=90 + 3 * math.sin(fase * 2),
           eul_hombro_l=eul["l"][0], eul_codo_l=eul["l"][1], eul_hombro_r=eul["r"][0], eul_codo_r=eul["r"][1],
           pierna_l=13 * pat, pierna_r=-13 * pat, abrep_l=4, abrep_r=4,
           rodilla_l=6 + 15 * max(0.0, math.sin(fase * 3 + 2.2)), rodilla_r=6 + 15 * max(0.0, -math.sin(fase * 3 + 2.2)),
           tobillo_l=-32, tobillo_r=-32,
           cabeza=-6 + 4 * respira, cabeza_gira=0.35 * rueda - 62 * respira, gira=rueda)


def nadar(p: Personaje, f0: int, f1: int, fps: int, desde, hasta, z_agua=0.5):
    """Crol en línea recta (mundo fijo)."""
    d = Vector(hasta) - Vector(desde)
    ang = math.atan2(d.y, d.x) + math.pi / 2
    for f in range(f0, f1 + 1):
        k = (f - f0) / max(f1 - f0, 1)
        pos = Vector(desde).lerp(Vector(hasta), k)
        brazada(p, f, (pos.x, pos.y, z_agua), ang, 2 * math.pi * 0.9 * (f - f0) / fps)


# Geometría de la bici (x hacia adelante, z hacia arriba), a la medida de un ciclista de escala 2
EJE_PEDALES = (-0.08, 0.56)
BIELA = 0.34
ASIENTO = (-0.5, 1.8)
MANUBRIO = (0.86, 1.76)
RADIO_RUEDA = 0.68
BICIS: dict = {}   # nombre de la bici -> (eje de los pedales, pedales)


def bicicleta(color=(0.85, 0.1, 0.1)):
    """Bici de ruta: ruedas con rayos, cuadro, asiento, manubrio y pedales que giran. Regresa (padre, ruedas)."""
    padre = _vacio("bici")
    negro = _mat("llanta", (0.03, 0.03, 0.03), 0.6)
    cuadro = _mat("cuadro", color, 0.3, 0.5)
    metal = _mat("rayos", (0.75, 0.77, 0.8), 0.3, 0.9)
    ruedas = []
    for x in (-1.02, 1.02):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.62, minor_radius=0.06, location=(x, 0, RADIO_RUEDA),
                                         rotation=(math.radians(90), 0, 0), major_segments=48)
        r = bpy.context.object; r.data.materials.append(negro); r.parent = padre
        r.rotation_mode = "XYZ"
        ruedas.append(r)
        for k in range(4):   # rayos: hijos de la rueda, giran con ella
            bpy.ops.mesh.primitive_cylinder_add(radius=0.014, depth=1.2, vertices=8,
                                                rotation=(math.radians(90), 0, math.radians(45 * k)))
            ry = bpy.context.object; ry.data.materials.append(metal); ry.parent = r

    def tubo(a, b, radio=0.04, mat=cuadro, y=0.0, papa=padre):
        va, vb = Vector((a[0], y, a[1])), Vector((b[0], y, b[1]))
        bpy.ops.mesh.primitive_cylinder_add(radius=radio, depth=(vb - va).length, location=(va + vb) / 2, vertices=12)
        c = bpy.context.object
        c.rotation_euler = (vb - va).to_track_quat("Z", "Y").to_euler()
        c.data.materials.append(mat); c.parent = papa
        return c

    atras, adelante = (-1.02, RADIO_RUEDA), (1.02, RADIO_RUEDA)
    nudo, arriba, abajo = (-0.42, 1.52), (0.70, 1.62), (0.77, 1.32)   # bajo el asiento y los dos extremos de la tijera
    for a, b in ((nudo, arriba), (abajo, EJE_PEDALES), (EJE_PEDALES, nudo), (nudo, ASIENTO), (EJE_PEDALES, atras),
                 (nudo, atras), (abajo, adelante), (arriba, abajo), (arriba, MANUBRIO)):
        tubo(a, b)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.96, location=(MANUBRIO[0], 0, MANUBRIO[1]), vertices=12,
                                        rotation=(math.radians(90), 0, 0))
    m = bpy.context.object; m.data.materials.append(negro); m.parent = padre
    _esfera("asiento", padre, 1.0, negro, (ASIENTO[0], 0, ASIENTO[1] + 0.03), (0.3, 0.13, 0.06))
    eje = _vacio("eje_pedales", padre, (EJE_PEDALES[0], 0, EJE_PEDALES[1]))
    pedales = []
    for y, sg in ((-0.13, 1), (0.13, -1)):   # el del lado de la cámara empieza arriba
        tubo((0, 0), (0, sg * BIELA), 0.03, metal, y, eje)
        bpy.ops.mesh.primitive_cube_add(size=1)
        ped = bpy.context.object; ped.scale = (0.24, 0.16, 0.04); ped.data.materials.append(negro)
        ped.parent = eje; ped.location = (0, y * 1.75, sg * BIELA)
        pedales.append(ped)
    BICIS[padre.name] = (eje, pedales)
    return padre, ruedas


def _ik(l1: float, l2: float, dx: float, dz: float) -> tuple[float, float, float]:
    """Dos huesos en un plano. De la articulación al objetivo hay `dx` hacia adelante y `dz` hacia abajo.
    Regresa (ángulo de esa línea respecto a "hacia abajo", ángulo entre la línea y el primer hueso, doblez)."""
    d = max(1e-4, min(math.hypot(dx, dz), (l1 + l2) * 0.995))
    linea = math.atan2(dx, dz)
    a = math.acos(max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    doblez = math.pi - math.acos(max(-1.0, min(1.0, (l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2))))
    return linea, a, doblez


def pedalada(p: Personaje, bici, ruedas, f: int, base, ang: float, fase: float, giro: float) -> None:
    """Un cuadro en la bici: `giro` es el ángulo de las ruedas (distancia recorrida / radio: ruedan sin patinar)
    y `fase` el de los pedales. Las piernas y los brazos se resuelven para que los pies vayan pegados a los
    pedales y las manos al manubrio."""
    base = Vector(base)
    bici.location = base
    bici.rotation_euler = (0, 0, ang)
    bici.keyframe_insert("location", frame=f)
    bici.keyframe_insert("rotation_euler", frame=f)
    for r in ruedas:
        r.rotation_euler = (math.radians(90), giro, 0)
        r.keyframe_insert("rotation_euler", frame=f)
    eje, pedales = BICIS[bici.name]
    eje.rotation_euler = (0, fase, 0)
    eje.keyframe_insert("rotation_euler", frame=f)
    for ped in pedales:   # los pedales siempre van parejos, no dan la vuelta con la biela
        ped.rotation_euler = (0, -fase, 0)
        ped.keyframe_insert("rotation_euler", frame=f)
    s = p.s
    hx, hz = ASIENTO[0], ASIENTO[1] + 0.03 + 0.12 * s          # cadera sentada en el asiento
    inclina = math.radians(50)                                   # postura de ruta
    a = {}
    for lado, desfase in (("r", 0.0), ("l", math.pi)):
        fi = fase + desfase
        tob = (EJE_PEDALES[0] + BIELA * math.sin(fi) - 0.05 * s, EJE_PEDALES[1] + BIELA * math.cos(fi) + 0.085 * s)
        linea, ab, dob = _ik(p.muslo_l, p.pierna_l, tob[0] - hx, (hz - 0.04 * s) - tob[1])
        muslo = linea + ab                                       # la rodilla va hacia adelante
        a[f"pierna_{lado}"] = math.degrees(muslo)
        a[f"rodilla_{lado}"] = math.degrees(dob)
        a[f"tobillo_{lado}"] = math.degrees(dob - muslo) - 10    # pie casi parejo, punta apenas abajo
    hombro = (hx + 0.47 * s * math.sin(inclina), hz + 0.47 * s * math.cos(inclina))
    linea, ab, dob = _ik(0.28 * s, 0.29 * s, MANUBRIO[0] - hombro[0], hombro[1] - (MANUBRIO[1] + 0.04 * s))
    brazo = math.degrees(linea - ab + inclina)                   # el codo queda abajo y atrás
    cadera = base + Vector((hx * math.cos(ang), hx * math.sin(ang), hz))
    p.pose(f, pos=cadera, mira=ang + math.pi / 2, inclina=math.degrees(inclina), cabeza=-38,
           brazo_l=brazo, brazo_r=brazo, codo_l=math.degrees(dob), codo_r=math.degrees(dob), abre_l=0, abre_r=0,
           ladea=2.0 * math.sin(fase), **a)


def pedalear(p: Personaje, bici, ruedas, f0: int, f1: int, fps: int, desde, hasta):
    """Recorre una recta en bici (mundo fijo)."""
    d = Vector(hasta) - Vector(desde)
    ang = math.atan2(d.y, d.x)
    for f in range(f0, f1 + 1):
        k = (f - f0) / max(f1 - f0, 1)
        dist = d.length * k
        pedalada(p, bici, ruedas, f, Vector(desde).lerp(Vector(hasta), k), ang, dist / RADIO_RUEDA / 2.6,
                 dist / RADIO_RUEDA)


GIRO_GOLPE = {"golf": 0.0, "otro": -55.0}   # hacia dónde apunta el bate/raqueta/palo en el momento del golpe


def batear(p: Personaje, f0: int, fps: int, pos, mira, objeto=None, golf=False):
    """Swing (béisbol / golf / tenis): lleva el bate atrás, acelera hasta el golpe y termina el giro frenando.
    En golf el palo pasa por delante de los pies (golpe con el torso de frente); en tenis y béisbol el golpe
    es al costado, con la raqueta o el bate atravesados a la trayectoria de la pelota. Regresa el cuadro del golpe."""
    golpe = f0 + int(0.55 * fps)
    tg = (golpe - f0) / fps
    g_c = GIRO_GOLPE["golf" if golf else "otro"]
    g_atras, g_fin = g_c - 95, g_c + 125
    t_baja = tg - 0.2                                   # empieza a bajar el bate
    for f in range(f0, f0 + int(1.4 * fps)):
        t = (f - f0) / fps
        if t < t_baja:                                  # sube el bate hacia atrás, suave
            u = min(1.0, t / max(t_baja - 0.04, 0.05))
            g = g_c + (g_atras - g_c) * u * u * (3 - 2 * u)
        elif t < tg:                                    # acelera hasta el golpe
            u = (t - t_baja) / 0.2
            g = g_atras + (g_c - g_atras) * u * u
        else:                                           # sigue el movimiento y frena
            w = min(1.0, (t - tg) / 0.32)
            g = g_c + (g_fin - g_c) * (1 - (1 - w) ** 2)
        p.pose(f, pos=Vector((pos[0], pos[1], p.alto_cadera - 0.05 * p.s)), mira=mira, gira=g,
               brazo_l=64 if golf else 95, brazo_r=64 if golf else 95,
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


def bate(p: Personaje, lado="r", golf=False, hockey=False):
    """Bate de béisbol, palo de golf (`golf`) o palo de hockey (`golf` y `hockey`: mango recto y hoja abajo)."""
    m = _mat("bate", (0.75, 0.55, 0.3) if not golf else (0.7, 0.72, 0.75), 0.4, 0.0 if not golf else 0.8)
    if hockey:
        m = _mat("palo_hockey", (0.12, 0.1, 0.1), 0.5)
    h = p.j[f"mano_{lado}"]
    bpy.ops.mesh.primitive_cone_add(radius1=0.025 * p.s, radius2=0.05 * p.s if not golf else (0.02 if hockey else 0.012) * p.s,
                                    depth=0.8 * p.s)
    b = bpy.context.object; b.data.materials.append(m); b.parent = h
    b.location = (0, 0, -0.4 * p.s)
    if hockey:
        bpy.ops.mesh.primitive_cube_add(size=1)
        hoja = bpy.context.object; hoja.data.materials.append(m); hoja.parent = h
        hoja.scale = (0.2 * p.s, 0.035 * p.s, 0.07 * p.s)
        hoja.location = (0.08 * p.s, 0, -0.79 * p.s)
    dulce = _vacio("punto_dulce", h, (0, 0, (-0.76 if golf else -0.62) * p.s))
    return dulce
