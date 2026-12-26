"""Personajes 3D articulados para las escenas de Enty Sports (Blender / bpy).

Son muñecos estilizados (cápsulas redondeadas, sin cara ni marcas) con articulaciones: cadera, torso, cabeza,
hombros, codos, caderas, rodillas y tobillos. Las animaciones se calculan cuadro por cuadro:
correr, tirar a la canasta, patear, nadar, pedalear, batear, raquetazo, swing de golf, festejar, pensar.
"""
from __future__ import annotations

import math
import os
import random
import zlib

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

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


def _capsula(nombre, padre, largo, radio, mat, abajo=True, offset=(0, 0, 0), radio2=None, escala=(1, 1, 1)):
    """Cápsula de verdad: un tubo con media esfera en cada punta, centradas en las dos articulaciones que une
    (cuelga de la suya hacia abajo, o sube con abajo=False). Así dos segmentos seguidos se traslapan en la
    articulación y no queda hueco al doblar. `radio2` es el radio en la punta lejana (para afinar el segmento)."""
    r2 = radio if radio2 is None else radio2
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=20, ring_count=12)
    c = bpy.context.object
    c.name = nombre
    sg = -1.0 if abajo else 1.0
    for v in c.data.vertices:
        lejos = v.co.z * sg > 1e-6                     # la mitad que mira hacia la otra articulación
        r = r2 if lejos else radio
        v.co = Vector((v.co.x * r, v.co.y * r, v.co.z * r + (sg * largo if lejos else 0.0)))
    for p in c.data.polygons:
        p.use_smooth = True
    c.data.materials.append(mat)
    c.parent = padre
    c.location = Vector(offset)
    c.scale = escala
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


CABEZA = 1.16
PANTALON_LARGO = ("golf", "beisbol", "hockey")
CALZADO_OSCURO = ("futbol", "general", "beisbol", "americano", "hockey")
CREADOS: list = []   # (nombre, raíz, escala, nada) de cada personaje: el control de calidad los revisa
CON_ACTOR = False   # True si el actor profesional va a doblar a los muñecos (su cuello queda más abajo)
PERSONAJES: list = []   # los muñecos mismos: el actor profesional (sports/actor3d.py) los dobla al final
ROPA = "general"   # deporte de la escena: decide calzado, medias y traje (lo fija `vestir` antes de crear personajes)


def vestir(deporte: str) -> None:
    global ROPA
    ROPA = deporte


# El protagonista de cada deporte, como (equipo, seed): la misma camiseta, piel y pelo en la pregunta, la jugada,
# la comparación, la línea del tiempo y el cierre. Nadie cambia de cara ni de uniforme de una escena a otra.
PROTA = {"futbol": (0, 3), "general": (0, 3), "americano": (0, 3), "voleibol": (0, 4), "basquet": (1, 7),
         "golf": (2, 11), "beisbol": (2, 11), "hockey": (2, 11), "tenis": (2, 11),
         "atletismo": (0, 3), "ciclismo": (0, 3), "natacion": (0, 14)}


def prota(deporte: str | None = None) -> dict:
    """Cómo se construye el protagonista del deporte (el de la escena, si no se dice otro)."""
    equipo, seed = PROTA.get(deporte or ROPA, PROTA["general"])
    return {"equipo": equipo, "seed": seed}


def otro(i: int = 1, deporte: str | None = None) -> dict:
    """El acompañante o rival número `i` (1, 2…): nunca lleva la camiseta del protagonista."""
    mio = prota(deporte)["equipo"]
    libres = [e for e in range(len(EQUIPOS)) if e != mio]
    return {"equipo": libres[(i - 1) % len(libres)], "seed": 50 + i}


def _casquete(nombre, padre, radio, mat, centro, escala, frente=0.5, nuca=-0.5):
    """Pelo (o gorro) como un casquete pegado a la cabeza, cortado en diagonal: deja libre la cara desde la
    frente (`frente` = altura del corte adelante, en radios) y baja por detrás hasta la nuca."""
    import bmesh
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radio, segments=28, ring_count=16)
    o = bpy.context.object
    o.name = nombre
    bm = bmesh.new()
    bm.from_mesh(o.data)
    medio, cae = (frente + nuca) / 2 * radio, (frente - nuca) / 2      # z del corte = medio - cae·y
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, medio),
                           plane_no=Vector((0, cae, 1)).normalized(), clear_inner=True)
    bm.to_mesh(o.data)
    bm.free()
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(mat)
    o.parent = padre
    o.location = centro
    o.scale = escala
    return o


class Personaje:
    """Un muñeco con articulaciones. `escala` 1 = 1.8 m de alto. Tiene cara (ojos, cejas, nariz, boca y orejas),
    cuello, manos con pulgar y calzado; brazos y piernas son cápsulas que se traslapan en cada articulación."""

    def __init__(self, nombre="p", pos=(0, 0, 0), escala=1.8, equipo=0, seed=0, mira=0.0):
        rnd = random.Random(seed)
        s = self.s = escala
        cam, sho = EQUIPOS[equipo % len(EQUIPOS)]
        tono_piel = rnd.choice(PIELES)
        piel = _mat("piel", tono_piel, 0.55)
        playera = _mat("playera", cam, 0.6)
        short = _mat("short", sho, 0.6)
        tono_pelo = rnd.choice(PELO)
        pelo = _mat("pelo", tono_pelo, 0.7)
        nado = ROPA == "natacion"
        futbol = ROPA in ("futbol", "general")
        largo = ROPA in PANTALON_LARGO
        # calzado, medias y traje según el deporte
        zapato = (piel if nado else _mat("botin", (0.05, 0.05, 0.06), 0.45) if ROPA in CALZADO_OSCURO
                  else _mat("tenis", (0.95, 0.95, 0.95), 0.4))
        media = _mat("media", (0.93, 0.9, 0.8), 0.7) if futbol else short if largo else piel
        cadera = playera if nado else short            # traje de baño de una pieza
        self.muslo_l, self.pierna_l = 0.44 * s, 0.43 * s
        self.alto_cadera = self.muslo_l + self.pierna_l + 0.07 * s
        self.base = Vector(pos)
        self.raiz = _vacio(f"{nombre}_raiz", loc=(pos[0], pos[1], pos[2] + self.alto_cadera))
        self.raiz.rotation_euler = (0, 0, mira)
        self.mira0 = mira
        self.torso = _vacio(f"{nombre}_torso", self.raiz)
        # tronco: de la cintura a los hombros, más ancho que hondo, y ensanchando hacia arriba
        _capsula(f"{nombre}_tronco", self.torso, 0.27 * s, 0.14 * s, playera, abajo=False, offset=(0, 0, 0.12 * s),
                 radio2=0.158 * s, escala=(1.2, 0.82, 1))
        _esfera(f"{nombre}_pelvis", self.raiz, 0.16 * s, cadera, (0, 0, -0.02 * s), (1.05, 0.8, 0.7))
        self.cabeza = _vacio(f"{nombre}_cuello", self.torso, (0, 0, 0.58 * s))
        self.cabeza.scale = (CABEZA,) * 3              # cabeza un poco grande: la cara se lee a tamaño de teléfono
        _capsula(f"{nombre}_cuellopiel", self.torso, 0.1 * s, 0.058 * s, piel, abajo=False, offset=(0, 0, 0.5 * s))
        _esfera(f"{nombre}_cabeza", self.cabeza, 0.12 * s, piel, (0, 0, 0.1 * s), (0.95, 1.0, 1.08))
        gorro = _mat("gorro", (0.93, 0.93, 0.9), 0.5)
        _casquete(f"{nombre}_pelo", self.cabeza, 0.126 * s, gorro if nado else pelo, (0, 0.004 * s, 0.104 * s),
                  (0.97, 1.03, 1.1), frente=0.62 if nado else 0.44, nuca=-0.35 if nado else -0.55)
        if not nado:                                   # copete: le da volumen y silueta al peinado
            cp = _esfera(f"{nombre}_copete", self.cabeza, 0.07 * s, pelo, (0.02 * s, -0.06 * s, 0.205 * s), (1.35, 0.95, 0.5))
            cp.rotation_euler = (math.radians(-18), math.radians(8), 0)
        # cara: ojos con pupila, cejas, nariz, boca y orejas (se leen a tamaño de teléfono; miran hacia -y)
        blanco = _mat("ojo", (0.97, 0.97, 0.95), 0.3)
        pupila = _mat("pupila", (0.05, 0.035, 0.03), 0.25)
        ceja = _mat("ceja", tuple(c * 0.6 for c in tono_pelo), 0.7)
        boca = _mat("boca", (0.42, 0.1, 0.09), 0.5)
        self.ojos = []
        for sx in (1, -1):
            self.ojos.append(_esfera(f"{nombre}_ojo{sx}", self.cabeza, 0.031 * s, blanco,
                                     (sx * 0.044 * s, -0.098 * s, 0.092 * s), (0.85, 0.5, 1.12)))
            self.ojos.append(_esfera(f"{nombre}_pupila{sx}", self.cabeza, 0.0185 * s, pupila,
                                     (sx * 0.042 * s, -0.111 * s, 0.09 * s), (0.9, 0.5, 1.1)))
            cj = _esfera(f"{nombre}_ceja{sx}", self.cabeza, 0.03 * s, ceja, (sx * 0.046 * s, -0.106 * s, 0.14 * s),
                         (1.0, 0.35, 0.24))
            cj.rotation_euler = (0, math.radians(-sx * 7), 0)
            _esfera(f"{nombre}_oreja{sx}", self.cabeza, 0.03 * s, piel, (sx * 0.112 * s, 0.008 * s, 0.092 * s), (0.45, 0.8, 1.0))
        _esfera(f"{nombre}_nariz", self.cabeza, 0.019 * s, piel, (0, -0.122 * s, 0.068 * s), (0.9, 1.0, 1.0))
        _esfera(f"{nombre}_boca", self.cabeza, 0.03 * s, boca, (0, -0.105 * s, 0.03 * s), (1.0, 0.4, 0.28))
        self.j = {}
        for lado, sx in (("l", 1), ("r", -1)):
            h = self.j[f"hombro_{lado}"] = _vacio(f"{nombre}_hombro_{lado}", self.torso, (sx * 0.22 * s, 0, 0.47 * s))
            _esfera(f"{nombre}_manga_{lado}", h, 0.074 * s, playera, (0, 0, -0.025 * s), (1, 1, 1.3))
            _capsula(f"{nombre}_brazo_{lado}", h, 0.28 * s, 0.056 * s, piel, radio2=0.048 * s)
            c = self.j[f"codo_{lado}"] = _vacio(f"{nombre}_codo_{lado}", h, (0, 0, -0.28 * s))
            _capsula(f"{nombre}_antebrazo_{lado}", c, 0.27 * s, 0.044 * s, piel, radio2=0.04 * s)
            m = self.j[f"mano_{lado}"] = _vacio(f"{nombre}_mano_{lado}", c, (0, 0, -0.29 * s))
            _esfera(f"{nombre}_manoesf_{lado}", m, 0.055 * s, piel, (0, 0, -0.005 * s), (0.8, 1.0, 1.15))
            _esfera(f"{nombre}_pulgar_{lado}", m, 0.024 * s, piel, (-sx * 0.012 * s, -0.05 * s, 0.012 * s), (0.9, 1.3, 0.9))
            k = self.j[f"cadera_{lado}"] = _vacio(f"{nombre}_cadera_{lado}", self.raiz, (sx * 0.1 * s, 0, -0.04 * s))
            _capsula(f"{nombre}_muslo_{lado}", k, self.muslo_l, 0.086 * s, short if largo else piel, radio2=0.07 * s)
            if not nado and not largo:                 # short: cubre el muslo hasta arriba de la rodilla
                _capsula(f"{nombre}_pernera_{lado}", k, self.muslo_l * 0.5, 0.094 * s, short, radio2=0.088 * s)
            r = self.j[f"rodilla_{lado}"] = _vacio(f"{nombre}_rodilla_{lado}", k, (0, 0, -self.muslo_l))
            _capsula(f"{nombre}_pierna_{lado}", r, self.pierna_l, 0.06 * s, media, radio2=0.044 * s)
            t = self.j[f"tobillo_{lado}"] = _vacio(f"{nombre}_tobillo_{lado}", r, (0, 0, -self.pierna_l))
            # zapato: el tobillo queda dentro, a la altura del talón; suela casi plana a ras del piso
            pie = _esfera(f"{nombre}_pie_{lado}", t, 1.0, zapato, (0, -0.055 * s, 0.008 * s))
            for v in pie.data.vertices:
                v.co = Vector((v.co.x * 0.058 * s, v.co.y * 0.1 * s, v.co.z * (0.048 if v.co.z > 0 else 0.034) * s))
        self.todos = [self.raiz, self.torso, self.cabeza, *self.j.values()]
        CREADOS.append((nombre, self.raiz, s, nado))
        PERSONAJES.append(self)
        self.equipo = equipo

    # ------------------------------------------------------------ pose
    def pose(self, f: int, **a):
        """Ángulos en grados. brazo/pierna>0 los mueve hacia el frente; rodilla>0 dobla hacia atrás; inclina>0
        echa el torso hacia adelante (los brazos van respecto al torso); cabeza>0 mira hacia abajo y <0 hacia arriba.
        abrep<0 separa las piernas y abrep>0 las junta hasta cruzarlas (igual que `abre` con el brazo colgando)."""
        r = math.radians
        self.torso.rotation_euler = (r(a.get("inclina", 0)), r(a.get("ladea", 0)), r(a.get("gira", 0)))
        self.cabeza.rotation_euler = (r(a.get("cabeza", 0)), 0, r(a.get("cabeza_gira", 0)))
        for lado, sx in (("l", 1), ("r", -1)):
            abre = a.get(f"abre_{lado}", 8)
            if not a.get(f"eul_hombro_{lado}"):    # el brazo nunca entra en el cuerpo: se abre lo justo
                abre = self._abre_sin_choque(sx, a.get(f"brazo_{lado}", 0), abre, a.get(f"codo_{lado}", 10),
                                             a.get("inclina", 0), a.get("ladea", 0), a.get("gira", 0))
            self.j[f"hombro_{lado}"].rotation_euler = a.get(f"eul_hombro_{lado}") or (
                r(-a.get(f"brazo_{lado}", 0)), r(sx * abre), 0)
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

    def _dentro(self, q: Vector, margen: float) -> bool:
        """¿El punto q (en coordenadas del torso) entra en el tronco? margen = grosor de lo que se revisa."""
        s = self.s
        z = min(max(q.z, 0.12 * s), 0.39 * s)
        k = (z - 0.12 * s) / (0.27 * s)
        rad = 0.14 * s + (0.158 * s - 0.14 * s) * k
        d = Vector((q.x / 1.2, q.y / 0.82, (q.z - z)))
        return d.length < rad + margen * 0.85

    def _en_cadera(self, q: Vector, torso_m, margen: float) -> bool:
        s = self.s
        w = torso_m @ q                                  # del torso a la raíz (la pelvis cuelga de la raíz)
        d = Vector((w.x / 1.05, w.y / 0.8, (w.z + 0.02 * s) / 0.7))
        return d.length < 0.16 * s + margen * 0.85

    def _abre_sin_choque(self, sx: int, brazo: float, abre: float, codo: float, inclina: float, ladea: float,
                         gira: float) -> float:
        """Si con esta pose el antebrazo o la mano quedan dentro del tronco o la cadera, abre el brazo de 3 en 3
        grados hacia el lado que salgan antes (máximo 45). Así ninguna animación mete el brazo en el cuerpo."""
        from mathutils import Euler
        s = self.s
        r = math.radians
        torso_m = Euler((r(inclina), r(ladea), r(gira)), "XYZ").to_matrix()
        h = Vector((sx * 0.22 * s, 0, 0.47 * s))
        for paso_ in range(31):     # 0, +3, -3, +6, -6...: lo más cerca de la pose pedida que no choque
            ab = abre + 3 * ((paso_ + 1) // 2) * (1 if paso_ % 2 else -1)
            m1 = Euler((r(-brazo), r(sx * ab), 0), "XYZ").to_matrix()
            m2 = m1 @ Euler((r(-codo), 0, 0), "XYZ").to_matrix()
            codo_p = h + m1 @ Vector((0, 0, -0.28 * s))
            mano_p = codo_p + m2 @ Vector((0, 0, -0.29 * s))
            puntos = [(codo_p.lerp(mano_p, t), 0.046 * s) for t in (0.35, 0.65)] + [(mano_p, 0.055 * s)]
            if not any(self._dentro(q, g) or self._en_cadera(q, torso_m, g) for q, g in puntos):
                return ab
        return abre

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
    pl, pr_ = g * sn, -g * sn
    rl, rr = k0 + flex * max(0.0, cs) ** 1.2, k0 + flex * max(0.0, -cs) ** 1.2
    # el pie de apoyo va plano en el piso (sin hundir la punta); el que va en el aire lleva la punta un poco abajo
    apoyo_l = 1.0 if cs > 0 else 0.0
    tl = apoyo_l * (rl - pl) + (1 - apoyo_l) * 8
    tr = (1 - apoyo_l) * (rr - pr_) + apoyo_l * 8
    p.pose(f, pos=Vector((pos[0], pos[1], pos[2] + z)), mira=mira,
           inclina=inc, cabeza=-inc * 0.6,                    # la mirada sigue al frente
           gira=6 * sn * min(1.0, amp / 0.5),
           pierna_l=pl, pierna_r=pr_, rodilla_l=rl, rodilla_r=rr,
           brazo_l=inc - brazo * sn, brazo_r=inc + brazo * sn, codo_l=85 if corre else 20, codo_r=85 if corre else 20,
           tobillo_l=tl, tobillo_r=tr)
    _no_hundir(p, f, pos[2])


def _no_hundir(p: Personaje, f: int, piso: float) -> None:
    """Si en este cuadro algún pie queda por debajo del piso, sube todo el cuerpo lo justo (nunca lo hunde)."""
    bpy.context.view_layer.update()
    bajo = min((p.j[f"tobillo_{l}"].matrix_world @ Vector((0, d, -0.03 * p.s))).z
               for l in ("l", "r") for d in (-0.15 * p.s, -0.05 * p.s, 0.04 * p.s))
    if bajo < piso:
        p.raiz.location.z += piso - bajo
        p.raiz.keyframe_insert("location", frame=f)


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
    if animo and FESTEJO_NUEVO:
        festejar(p, f0, f1, fps, m1, animo)
        return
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


FESTEJO_NUEVO = True


def _piernas_plantadas(p: Personaje, z_raiz: float, adelante: float = 0.0) -> dict:
    """Ángulos de cadera, rodilla y tobillo para que, con la raíz a `z_raiz` sobre el piso, los pies sigan
    plantados (planos) debajo de la cadera: al agacharse se doblan las rodillas, no se hunden los pies."""
    s = p.s
    hip = z_raiz - 0.04 * s - p.base.z
    linea, ab, dob = _ik(p.muslo_l, p.pierna_l, adelante, max(0.3 * s, hip - 0.07 * s))
    pr, rr = math.degrees(linea + ab), math.degrees(dob)
    return {"pierna_l": pr, "pierna_r": pr, "rodilla_l": rr, "rodilla_r": rr, "tobillo_l": rr - pr, "tobillo_r": rr - pr}


def festejar(p: Personaje, f0: int, f1: int, fps: int, mira: float, animo: float = 1.0, estilo: str | None = None):
    """Festejo actuado, no mecánico: cada personaje tiene su manera (brinco con impulso, puño arriba, aplauso,
    brazos en V) y su propio ritmo. Los brincos llevan anticipación (se agacha y echa los brazos atrás), vuelo
    con la gravedad del mundo, caída que amortigua con las rodillas y brazos que llegan un instante después del
    cuerpo. Después de uno o dos brincos ya no salta en bucle: festeja en su lugar con el peso de un pie al otro."""
    s = p.s
    # semilla estable entre corridas (hash() de Python cambia en cada proceso y hacía que el control fallara al azar)
    rnd = random.Random(zlib.crc32(f"{p.raiz.name}:{f0}:{os.environ.get('ENTY_SEMILLA_FESTEJO', '')}".encode()))
    estilos = ["brinco", "puno", "aplauso", "brazos"]
    if estilo is None:
        estilo = estilos[sum(map(ord, p.raiz.name)) % 4] if animo < 0.9 else rnd.choice(["brinco", "brinco", "puno"])
    pos0 = p.raiz.location.copy()
    m0 = p.raiz.rotation_euler.z
    alto = p.alto_cadera + p.base.z
    vel = 0.85 + 0.3 * rnd.random()                # cada quien a su ritmo
    claves: list = []                              # (segundo, pose) del tren superior
    cuerpo: list = []                              # (segundo, caída de la raíz o altura de brinco, aire?)
    t = 0.0

    def brinco(alt):
        nonlocal t
        an, imp = 0.24 / vel, 0.08
        aire = 2 * math.sqrt(2 * alt / T.G)
        claves.extend([(t, dict(brazo_l=10, brazo_r=10, codo_l=20, codo_r=20, inclina=2)),
                       (t + an, dict(brazo_l=-38, brazo_r=-38, codo_l=25, codo_r=25, inclina=20, cabeza=8)),
                       (t + an + imp + aire * 0.45, dict(brazo_l=168, brazo_r=158, abre_l=18, abre_r=20, codo_l=12,
                                                       codo_r=18, inclina=-6, cabeza=-14)),
                       (t + an + imp + aire + 0.1, dict(brazo_l=132, brazo_r=140, abre_l=22, abre_r=20, codo_l=35,
                                                      codo_r=30, inclina=10, cabeza=-4))])
        cuerpo.extend([(t, 0.0, 0), (t + an, -0.16 * s, 0), (t + an + imp, 0.0, 0), ("aire", t + an + imp, aire, alt),
                       (t + an + imp + aire, 0.0, 0), (t + an + imp + aire + 0.1, -0.13 * s, 0),
                       (t + an + imp + aire + 0.38, -0.01 * s, 0)])
        t += an + imp + aire + 0.38

    alt = 0.32 * s * min(1.0, animo) * (0.85 + 0.3 * rnd.random())
    if estilo == "brinco":
        brinco(alt)
        if animo >= 0.9 and rnd.random() < 0.6:
            t += 0.12 + 0.2 * rnd.random()
            brinco(alt * 0.7)
    elif estilo in ("puno", "punos"):
        brinco(alt * 0.6)
    elif estilo == "trofeo":                       # levanta la copa con el brazo estirado al lado de la cabeza
        claves.extend([(0.0, dict(brazo_r=150, abre_r=24, codo_r=30, brazo_l=30, abre_l=-6, codo_l=90, cabeza=-8)),
                       (0.45 / vel, dict(brazo_r=170, abre_r=24, codo_r=8, brazo_l=40, abre_l=-6, codo_l=100,
                                         cabeza=-16, inclina=-4))])
        cuerpo.extend([(0.0, -0.02 * s, 0), (0.25, -0.08 * s, 0), (0.45 / vel, 0.0, 0)])
        t = 0.45 / vel + 0.2
    # festejo en su lugar, sin brincos: puños, aplauso o brazos en V, con el peso de un pie al otro
    fin = (f1 - f0) / fps
    k = 0
    while t < fin + 0.5:
        d = (0.36 + 0.12 * rnd.random()) / vel
        if estilo in ("brinco", "brazos"):
            a = dict(brazo_l=150 + 10 * rnd.random(), brazo_r=150 + 10 * rnd.random(), abre_l=22 + 6 * (k % 2),
                     abre_r=22 + 6 * ((k + 1) % 2), codo_l=18, codo_r=18, ladea=4 * (1 if k % 2 else -1),
                     cabeza=-10, cabeza_gira=6 * (1 if k % 2 else -1))
        elif estilo == "trofeo":                   # copa en alto, se balancea con el peso de un pie al otro
            a = dict(brazo_r=165 + 6 * (k % 2), abre_r=22 + 4 * (k % 2), codo_r=10, brazo_l=45 + 10 * (k % 2),
                     abre_l=-6, codo_l=100, cabeza=-16, ladea=3 * (1 if k % 2 else -1), cabeza_gira=8 * (1 if k % 2 else -1))
        elif estilo == "puno":                     # puño derecho que sube y baja, el otro brazo cerrado
            arriba_ = k % 2 == 0
            a = dict(brazo_r=165 if arriba_ else 110, abre_r=18, codo_r=10 if arriba_ else 95, brazo_l=35, abre_l=-12,
                     codo_l=110, inclina=-4 if arriba_ else 6, cabeza=-12 if arriba_ else 0, ladea=-5)
        elif estilo == "punos":                    # los dos puños a los lados del pecho: no tapa ninguna cara (laboratorio)
            arriba_ = k % 2 == 0
            a = dict(brazo_l=52 if arriba_ else 24, brazo_r=52 if arriba_ else 24, abre_l=-24, abre_r=-24, codo_l=104 if arriba_ else 112,
                     codo_r=104 if arriba_ else 112, inclina=-3 if arriba_ else 7, cabeza=-8 if arriba_ else 2, ladea=3 * (1 if k % 4 < 2 else -1))
        else:                                      # aplauso a la altura del pecho
            junta = k % 2 == 0
            a = dict(brazo_l=75, brazo_r=75, abre_l=-28 if junta else -8, abre_r=-28 if junta else -8,
                     codo_l=55 if junta else 70, codo_r=55 if junta else 70, inclina=8 if junta else 3, cabeza=-6)
        claves.append((t, a))
        cuerpo.append((t, -0.03 * s if k % 2 else -0.06 * s, 0))
        t += d
        k += 1
    claves.sort(key=lambda c: c[0])
    aires = [c for c in cuerpo if c[0] == "aire"]
    suelo = sorted([c for c in cuerpo if c[0] != "aire"], key=lambda c: c[0])
    for f in range(f0, f1 + 1):
        tt = (f - f0) / fps
        entra = min(1.0, (f - f0) / max(1, int(0.3 * fps))) if estilo != "trofeo" else 1.0   # la copa ya está en alto
        entra = entra * entra * (3 - 2 * entra)
        z = None
        for _, ta, dur, h in aires:                 # en el aire: parábola con la gravedad del mundo
            if ta <= tt <= ta + dur:
                u = tt - ta
                z = alto + (0.5 * T.G * dur * u - 0.5 * T.G * u * u)
                break
        sup = _entre([(c[0], {"z": c[1]}) for c in suelo], tt)
        pose = _entre(claves, tt)
        # los brazos llegan un instante tarde (se arrastran con el cuerpo)
        tarde = _entre(claves, max(0.0, tt - 0.05))
        for n in ("brazo_l", "brazo_r", "abre_l", "abre_r"):
            if n in tarde:
                pose[n] = 0.6 * pose.get(n, 0) + 0.4 * tarde[n]
        if z is None:
            zr = alto + sup["z"]
            pose.update(_piernas_plantadas(p, zr, 0.02 * s))
        else:
            zr = z
            punta = min(1.0, max(0.0, (z - alto) / (0.12 * s)))   # estira las puntas solo ya en el aire
            pose.update(dict(pierna_l=6 * punta, pierna_r=10 * punta, rodilla_l=12 * punta, rodilla_r=18 * punta,
                             tobillo_l=-28 * punta, tobillo_r=-24 * punta))
        for n, v_ in list(pose.items()):
            if n not in ("pierna_l", "pierna_r", "rodilla_l", "rodilla_r", "tobillo_l", "tobillo_r"):
                pose[n] = v_ * entra + (8 if n.startswith("abre") else 0) * (1 - entra)
        m = _giro_corto(m0, mira, entra)
        p.pose(f, pos=Vector((pos0.x, pos0.y, zr)), mira=m, **pose)


def pensar(p: Personaje, f0: int, f1: int, fps: int):
    """Pose de pensador (para las preguntas): la mano derecha en la barbilla, el brazo izquierdo cruzado
    sosteniendo el codo, la cabeza que se ladea y mira arriba buscando la respuesta, y el peso que pasa de un
    pie al otro. Las manos se colocan con cinemática inversa: llegan justo a la barbilla y al codo."""
    s = p.s
    pos0 = p.raiz.location.copy()
    entra_f = max(1, int(0.45 * fps))
    pr = pl = None
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        e = min(1.0, (f - f0) / entra_f)
        e = e * e * (3 - 2 * e)
        golpe = 0.008 * s * max(0.0, math.sin(2 * math.pi * 2.6 * t)) if 0.9 < t < 1.9 else 0.0   # tamborilea
        reposo_r = Vector((-0.27 * s, -0.02 * s, 0.03 * s))
        reposo_l = Vector((0.27 * s, -0.02 * s, 0.03 * s))
        barbilla = Vector((-0.015 * s, -0.215 * s, 0.53 * s + golpe))
        codo_der = Vector((-0.12 * s, -0.24 * s, 0.29 * s))
        pr, (hr, cr) = _brazo_hacia(s, -1, reposo_r.lerp(barbilla, e), pr, polo=(-0.25, -0.75, -0.6))
        pl, (hl, cl) = _brazo_hacia(s, 1, reposo_l.lerp(codo_der, e), pl, polo=(0.6, -0.3, -0.75))
        busca = math.sin(2 * math.pi * 0.35 * t)
        peso = math.sin(2 * math.pi * 0.25 * t)
        p.pose(f, pos=Vector((pos0.x + 0.012 * s * peso, pos0.y, p.base.z + p.alto_cadera - 0.006 * s)),
               eul_hombro_r=hr, eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cl,
               cabeza=(-12 - 6 * busca) * e, cabeza_gira=14 * busca * e, ladea=(3 + 2 * peso) * e, inclina=3 * e,
               pierna_l=2, pierna_r=-2, abrep_l=-4, abrep_r=-4, rodilla_l=4 + 4 * max(0, peso), rodilla_r=4 + 4 * max(0, -peso))


def tirar_canasta(p: Personaje, f0: int, fps: int, pos, mira=0.0):
    """Agacharse, saltar y soltar el balón con los brazos arriba. Regresa el cuadro en que suelta el balón."""
    dur = int(1.1 * fps)
    suelta = f0 + int(0.62 * fps)   # igual que T.f_canasta
    for f in range(f0, f0 + dur + int(0.8 * fps)):
        t = (f - f0) / fps
        if t < 0.35:      # agacharse
            k = t / 0.35
            z = p.alto_cadera - 0.18 * p.s * k
            pose = dict(brazo_l=60 + 40 * k, brazo_r=60 + 40 * k, codo_l=110, codo_r=110, inclina=8 * k,
                        **_piernas_plantadas(p, z, 0.02 * p.s))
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
            pose = dict(brazo_l=150, brazo_r=150, codo_l=10, codo_r=10, cabeza=-15,
                        **_piernas_plantadas(p, z, 0.02 * p.s))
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
        pose = _entre(claves, t)
        if z <= p.alto_cadera + 0.02 * p.s:          # con los pies en el piso: plantados, no hundidos
            pose.update(_piernas_plantadas(p, z, 0.02 * p.s))
        p.pose(f, pos=Vector((pos[0], pos[1], z)), mira=mira, **pose)
    return golpe


def _pose_actual(p: Personaje) -> dict:
    """Los ángulos que el muñeco tiene puestos ahora (para arrancar un movimiento desde donde quedó el anterior)."""
    g = math.degrees
    a = {"inclina": g(p.torso.rotation_euler.x), "gira": g(p.torso.rotation_euler.z), "cabeza": g(p.cabeza.rotation_euler.x)}
    for lado, sx in (("l", 1), ("r", -1)):
        a[f"brazo_{lado}"] = -g(p.j[f"hombro_{lado}"].rotation_euler.x)
        a[f"abre_{lado}"] = sx * g(p.j[f"hombro_{lado}"].rotation_euler.y)
        a[f"codo_{lado}"] = -g(p.j[f"codo_{lado}"].rotation_euler.x)
        a[f"pierna_{lado}"] = -g(p.j[f"cadera_{lado}"].rotation_euler.x)
        a[f"rodilla_{lado}"] = g(p.j[f"rodilla_{lado}"].rotation_euler.x)
        a[f"tobillo_{lado}"] = -g(p.j[f"tobillo_{lado}"].rotation_euler.x)
    return a


def patear(p: Personaje, f0: int, fps: int, desde, balon_pos, mira, radio: float = 0.42):
    """Carrera corta hacia el balón y patada de empeine con la derecha, como se patea de verdad:
    la última zancada cae sobre el pie de apoyo, que se planta a un lado del balón y ya no se mueve (la pierna
    se resuelve para que el pie se quede en su sitio mientras el cuerpo avanza); la pierna derecha se arma atrás
    con la rodilla doblada, da el latigazo y el empeine está EN el balón justo en el cuadro del contacto (esa
    pose se resuelve con el balón como objetivo). Después del golpe la pierna sigue de largo más despacio de lo
    que sale el balón. Regresa el cuadro del contacto."""
    contacto = T.f_patada(fps, f0)[1]
    s = p.s
    toma = max(f0 + 2, contacto - int(0.40 * fps))       # aquí empieza la última zancada
    b = Vector((balon_pos[0], balon_pos[1], 0.0))
    d = b - Vector((desde[0], desde[1], 0.0))
    d.normalize()
    izq = Vector((-d.y, d.x, 0.0))                       # a la izquierda de quien corre
    atras = 0.5 * s                                      # la cadera queda a esta distancia del balón
    fin = b - d * atras + izq * 0.1 * s                  # la cadera derecha, en la línea del balón
    ult = 0.27 * s                                       # lo que avanza el cuerpo en la última zancada
    a_ = fin - d * ult
    # la carrera termina con la pierna izquierda adelante (a punto de caer) y la derecha atrás
    dfase = correr(p, f0, toma, fps, desde, (a_.x, a_.y, 0))
    correr(p, f0, toma, fps, desde, (a_.x, a_.y, 0), fase=math.pi / 2 - dfase)
    ang = p.raiz.rotation_euler.z
    ini = _pose_actual(p)
    z_ini = p.raiz.location.z
    bpy.context.view_layer.update()
    apoyo0 = p.j["tobillo_l"].matrix_world.translation.copy()
    apoyo1 = fin + izq * 0.1 * s + d * 0.13 * s          # donde se planta el pie de apoyo
    apoyo1.z = 0.03 * s
    planta = toma + max(2, int(0.1 * fps))
    z_pat = p.alto_cadera - 0.03 * s                     # altura de la cadera en el golpe
    # contacto: el tobillo detrás y abajo del centro del balón, con el pie apuntando 45° hacia abajo
    dx = atras - (radio * 0.87 + 0.09 * s)
    dz = (z_pat - 0.04 * s) - max(0.13 * s, radio * 0.8)
    linea, ab, dob = _ik(p.muslo_l, p.pierna_l, dx, dz)
    pc, rc = math.degrees(linea + ab), math.degrees(dob)
    w0 = ini["pierna_r"] - ini["rodilla_r"] + ini["tobillo_r"]     # hacia dónde apunta el pie al tomar la carrera
    arma, sigue, fin_d = (-38.0, 105.0), (74.0, 10.0), (0.0, 5.0)     # (muslo, rodilla) de la pierna que patea
    t0 = (toma - contacto) / fps
    t_arma, t_sigue, t_baja = -0.14, 0.22, 0.62
    alturas = [(t0, {"z": z_ini}), (t0 * 0.6, {"z": z_pat - 0.06 * s}), (0.0, {"z": z_pat}),
               (0.3, {"z": z_pat + 0.02 * s}), (0.8, {"z": p.alto_cadera})]
    brazos = dict(abre_l=42, abre_r=30, codo_l=30, codo_r=30)
    cuerpo = [
        (t0, {k: v for k, v in ini.items() if "pierna" not in k and "rodilla" not in k and "tobillo" not in k}),
        (t_arma, dict(brazo_l=-25, brazo_r=40, inclina=9, gira=-14, cabeza=14, **brazos)),
        (0.0, dict(brazo_l=40, brazo_r=-25, inclina=-2, gira=8, cabeza=16, **brazos)),
        (t_sigue, dict(brazo_l=55, brazo_r=-35, inclina=-10, gira=16, cabeza=0, **brazos)),
        (0.8, dict(brazo_l=5, brazo_r=5, inclina=0, gira=0, cabeza=0, abre_l=12, abre_r=12, codo_l=15, codo_r=15)),
    ]
    for f in range(toma, contacto + int(0.82 * fps) + 1):
        t = (f - contacto) / fps
        k = min(1.0, (f - toma) / max(contacto - toma, 1))
        sigue_k = min(1.0, max(0.0, t / 0.3))
        raiz = fin - d * ult * (1 - k) ** 2 + d * 0.05 * s * (1 - (1 - sigue_k) ** 2)   # frena y se deja ir tantito
        raiz.z = _entre(alturas, t)["z"]
        # pie de apoyo: cae en su sitio y ahí se queda
        ka = min(1.0, (f - toma) / max(planta - toma, 1))
        ka = ka * ka * (3 - 2 * ka)
        tob = apoyo0.lerp(apoyo1, ka)
        cad = raiz + izq * 0.1 * s
        linea, ab, dob = _ik(p.muslo_l, p.pierna_l, (tob - cad).dot(d), (raiz.z - 0.04 * s) - tob.z)
        pl, rl = math.degrees(linea + ab), math.degrees(dob)
        # pierna que patea
        if t < t_arma:
            u = (t - t0) / (t_arma - t0)
            u = u * u * (3 - 2 * u)
            pr, rr = ini["pierna_r"] + (arma[0] - ini["pierna_r"]) * u, ini["rodilla_r"] + (arma[1] - ini["rodilla_r"]) * u
            punta = w0 + (-45.0 - w0) * u
        elif t < 0:                                      # latigazo: acelera hasta el balón
            punta = -45.0
            u = ((t - t_arma) / -t_arma) ** 2
            pr, rr = arma[0] + (pc - arma[0]) * u, arma[1] + (rc - arma[1]) * u
        elif t < t_sigue:                                # sigue de largo, frenando
            punta = -45.0
            u = 1 - (1 - t / t_sigue) ** 2
            pr, rr = pc + (sigue[0] - pc) * u, rc + (sigue[1] - rc) * u
        else:                                            # baja la pierna y queda de pie
            u = min(1.0, (t - t_sigue) / (t_baja - t_sigue))
            u = u * u * (3 - 2 * u)
            pr, rr = sigue[0] + (fin_d[0] - sigue[0]) * u, sigue[1] + (fin_d[1] - sigue[1]) * u
            punta = -45.0 * (1 - u)
        p.pose(f, pos=raiz, mira=ang, pierna_l=pl, rodilla_l=rl, tobillo_l=rl - pl, pierna_r=pr, rodilla_r=rr,
               tobillo_r=max(-75.0, min(30.0, punta - (pr - rr))), **_entre(cuerpo, t))
    p.base = Vector((raiz.x, raiz.y, 0.0))
    return contacto


def dominadas(p: Personaje, f0: int, f1: int, fps: int, pos, toques: list, radio: float = 0.42, mira: float = 0.0) -> dict:
    """Dominadas casi de frente a la cámara (`mira` lo gira un poco para que se vea el pie debajo del balón): el balón sube y baja con la gravedad del mundo y cada pie sube a
    encontrarlo justo en su cuadro de `toques` (derecho, izquierdo, derecho...). El pie se resuelve para estar
    debajo del balón en el toque; la otra pierna aguanta el peso y el cuerpo se carga hacia ella. Los brazos se
    abren para el equilibrio y la mirada va al balón. Regresa {cuadro: (posición del balón, giro del balón)}."""
    s = p.s
    paso = (toques[1] - toques[0]) if len(toques) > 1 else int(0.55 * fps)
    toques = [toques[0] - paso] + list(toques)                 # ya venía dominando: hay un toque antes de empezar
    while toques[-1] < f1 + paso:
        toques.append(toques[-1] + paso)
    sube, baja = 0.2, 0.22                                     # lo que tarda el pie en subir y en regresar al piso
    arriba = (0.38 * s, 0.15 * s)                              # tobillo en el toque: (al frente, altura)
    cad_z = p.alto_cadera - 0.04 * s
    alto = T.G * (paso / fps) ** 2 / 8                         # lo que sube el balón entre dos toques
    frente, izq = Vector((math.sin(mira), -math.cos(mira), 0)), Vector((math.cos(mira), math.sin(mira), 0))
    aqui = Vector((pos[0], pos[1], 0))

    def punto(k: int) -> Vector:                               # dónde está el balón en el toque k
        sx = -1 if k % 2 == 1 else 1                           # el toque 1 (el primero que se ve) es con la derecha
        return aqui + izq * (sx * 0.1 * s) + frente * (arriba[0] + 0.17 * s) + Vector((0, 0, arriba[1] + radio + 0.02 * s))

    def pierna(lado: str, f: int) -> tuple:
        mios = [(k, t) for k, t in enumerate(toques) if (k % 2 == 1) == (lado == "r")]
        k, t = min(mios, key=lambda kt: abs(f - kt[1]))
        d = (f - t) / fps
        if d < -sube or d > baja:
            a = 0.0
        elif d <= 0:
            a = ((d + sube) / sube) ** 1.5                     # llega al balón todavía subiendo
        else:
            a = 1 - (d / baja)
            a = a * a * (3 - 2 * a)
        tob = (arriba[0] * a, 0.03 * s + (arriba[1] - 0.03 * s) * a + (0.04 * s * math.sin(math.pi * min(1.0, d / 0.08)) if 0 < d < 0.08 else 0.0))
        linea, ab, dob = _ik(p.muslo_l, p.pierna_l, tob[0], cad_z - tob[1])
        pr, rr = math.degrees(linea + ab), math.degrees(dob)
        return pr, rr, rr - pr + 14 * a, a

    ruta = {}
    for f in range(f0, f1 + 1):
        k = max(i for i, t in enumerate(toques) if t <= f) if f >= toques[0] else 0
        u = (f - toques[k]) / paso
        b = punto(k).lerp(punto(k + 1), u)
        b.z += 4 * alto * u * (1 - u)
        ruta[f] = (b, ((f - f0) / fps * -5.0, 0.0, 0.3 * math.sin(k)))
        pr, rr, tr, ar_ = pierna("r", f)
        pl, rl, tl, al_ = pierna("l", f)
        carga = (ar_ - al_)                                    # +1 pie derecho arriba: el peso va al izquierdo
        vaiven = math.sin(2 * math.pi * (f - f0) / (2 * paso))
        raiz = aqui + izq * (0.035 * s * carga) + Vector((0, 0, p.alto_cadera - 0.012 * s * (ar_ + al_)))
        p.pose(f, pos=raiz, mira=mira, inclina=7, ladea=3 * carga, cabeza=26, gira=4 * carga,
               pierna_r=pr, rodilla_r=rr + 6 * (1 - ar_), tobillo_r=tr, pierna_l=pl, rodilla_l=rl + 6 * (1 - al_), tobillo_l=tl,
               abrep_r=-7, abrep_l=-7, brazo_l=8 + 10 * vaiven, brazo_r=8 - 10 * vaiven, abre_l=-(32 + 10 * al_),
               abre_r=-(32 + 10 * ar_), codo_l=28, codo_r=28)   # brazos abiertos (con el brazo abajo, abrir es negativo)
    return ruta


def gafas_de_nado(p: Personaje) -> None:
    """Goggles de natación: dos lentes oscuros y su banda. Los muñecos no tienen cara, así que sin ellos no se
    nota hacia dónde mira el nadador; con los goggles se ve cuando gira la cabeza para respirar."""
    s = p.s
    for o in getattr(p, "ojos", []):     # los lentes van encima de los ojos
        o.hide_render = o.hide_viewport = True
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
           pierna_l=13 * pat, pierna_r=-13 * pat, abrep_l=-3, abrep_r=-3,   # pies juntos pero sin chocar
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
    _esfera("asiento", padre, 1.0, negro, (ASIENTO[0], 0, ASIENTO[1] + 0.03), (0.3, 0.13, 0.06))["sin_choque"] = 1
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


def pedalada(p: Personaje, bici, ruedas, f: int, base, ang: float, fase: float, giro: float, espalda: float = 50.0) -> None:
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
    inclina = math.radians(espalda)                              # postura de ruta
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
    p.pose(f, pos=cadera, mira=ang + math.pi / 2, inclina=math.degrees(inclina), cabeza=12 - espalda,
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
               pierna_l=10, pierna_r=10, abrep_l=-12, abrep_r=-12, inclina=40 if golf else 15,
               cabeza=20 if golf else 0)
    return golpe


# ---------------------------------------------------------------- golf

def _curva(claves: list, t: float) -> list:
    """Curva suave que pasa por todas las claves [(t, v1, v2, ...)], donde cada v es un número o una tupla.
    Fuera del rango se queda en la primera o la última."""
    def vec(v):
        return Vector(v) if isinstance(v, (tuple, list)) else v

    if t <= claves[0][0]:
        return [vec(v) for v in claves[0][1:]]
    if t >= claves[-1][0]:
        return [vec(v) for v in claves[-1][1:]]
    i = max(k for k in range(len(claves) - 1) if claves[k][0] <= t)
    t0, t1 = claves[i][0], claves[i + 1][0]
    u = (t - t0) / (t1 - t0)
    sale = []
    for n in range(1, len(claves[0])):
        a, b = vec(claves[i][n]), vec(claves[i + 1][n])
        antes = vec(claves[i - 1][n]) if i > 0 else None
        despues = vec(claves[i + 2][n]) if i + 2 < len(claves) else None
        m0 = (b - antes) * (1 / (t1 - claves[i - 1][0])) if antes is not None else (b - a) * (1 / (t1 - t0))
        m1 = (despues - a) * (1 / (claves[i + 2][0] - t0)) if despues is not None else (b - a) * (1 / (t1 - t0))
        h = t1 - t0
        sale.append(a * (2 * u ** 3 - 3 * u ** 2 + 1) + m0 * (h * (u ** 3 - 2 * u ** 2 + u))
                    + b * (-2 * u ** 3 + 3 * u ** 2) + m1 * (h * (u ** 3 - u ** 2)))
    return sale


# El swing de golf, clave por clave: (segundos respecto al golpe, manos respecto al centro de los hombros en el
# torso [x hacia el objetivo, -y al frente del pecho, z a lo largo de la espalda; en tamaños del muñeco], giro de
# hombros alrededor de la espalda en grados [negativo se aleja del objetivo], hacia dónde apunta el palo visto
# desde la cadera [x al objetivo, -y hacia la pelota, z arriba]).
_GOLF = [
    (-0.533, (0.02, -0.30, -0.40), 0.0, (0.02, -0.59, -0.81)),     # postura: palo detrás de la pelota
    (-0.40, (-0.14, -0.32, -0.36), -25.0, (-0.85, -0.35, -0.40)),  # arranque: el palo se va bajo, lejos del objetivo
    (-0.31, (-0.22, -0.36, -0.12), -52.0, (-0.75, 0.10, 0.65)),    # media subida: brazo izquierdo horizontal, palo arriba
    (-0.20, (-0.16, -0.34, 0.22), -82.0, (0.78, 0.45, 0.42)),      # tope: manos sobre el hombro derecho, palo al objetivo
    (-0.11, (-0.20, -0.36, -0.02), -46.0, (-0.60, 0.25, 0.76)),    # baja: las manos primero, el palo se queda atrás
    (-0.045, (-0.10, -0.32, -0.36), -10.0, (-0.82, -0.42, -0.38)),
    (0.0, (0.06, -0.30, -0.40), 20.0, (0.06, -0.59, -0.80)),       # impacto: manos apenas adelante de la pelota
    (0.07, (0.18, -0.34, -0.34), 46.0, (0.85, -0.40, -0.30)),      # el palo persigue a la pelota
    (0.16, (0.22, -0.36, -0.06), 76.0, (0.70, 0.05, 0.70)),
    (0.33, (0.15, -0.33, 0.24), 100.0, (-0.80, 0.50, -0.30)),      # final: pecho al objetivo, palo detrás del cuello
]
_PLANO_GOLF = Vector((0.0, 0.81, -0.59))   # normal del plano del swing (para que el palo no gire sobre su eje)


def palo_golf(p: Personaje):
    """Palo de golf largo, con su cabeza. Va en la mano derecha, pero su postura la anima `swing_golf` cuadro por
    cuadro para que haga el recorrido de un swing de verdad. Regresa (palo, punto dulce)."""
    s = p.s
    largo = 1.0 * s
    palo = _vacio(f"{p.raiz.name}_palo", p.j["mano_r"])
    palo.rotation_mode = "QUATERNION"
    bpy.ops.mesh.primitive_cone_add(radius1=0.011 * s, radius2=0.02 * s, depth=largo)
    vara = bpy.context.object; vara.data.materials.append(_mat("palo_golf", (0.7, 0.72, 0.75), 0.4, 0.8)); vara.parent = palo
    vara.location = (0, 0, -largo / 2 + 0.07 * s)
    bpy.ops.mesh.primitive_cube_add(size=1)
    cab = bpy.context.object; cab.data.materials.append(_mat("cabeza_palo", (0.12, 0.12, 0.14), 0.35, 0.6)); cab.parent = palo
    cab.scale = (0.11 * s, 0.05 * s, 0.07 * s)
    sb = cab.modifiers.new("suave", "SUBSURF"); sb.levels = sb.render_levels = 2
    cab.location = (0.035 * s, 0, -largo + 0.09 * s)
    dulce = _vacio("punto_dulce", palo, (0.04 * s, 0, -largo + 0.09 * s))
    return palo, dulce


def swing_golf(p: Personaje, f0: int, fps: int, pos, mira: float, palo) -> int:
    """Swing completo de golf (diestro, de frente a la cámara, objetivo a su izquierda):
    postura sobre la pelota con los pies separados y la espalda inclinada; sube el palo girando los hombros
    alrededor de la espalda hasta dejar las manos sobre el hombro derecho con el brazo izquierdo estirado; baja
    con las manos por delante y el palo retrasado; pega con las manos apenas adelante de la pelota; y termina alto,
    con el pecho hacia el objetivo, el palo detrás del cuello y el talón derecho levantado. Los ojos se quedan en
    la pelota hasta el golpe. Las manos van en `_GOLF` y los brazos se resuelven a partir de ellas.
    Regresa el cuadro del golpe (el mismo de `T.f_swing`)."""
    s = p.s
    ini, golpe = T.f_swing(fps, f0)
    f_fin = golpe + int(0.9 * fps)
    p.torso.rotation_mode = "ZYX"                     # primero gira sobre la espalda y luego se inclina
    l1, l2 = 0.28 * s, 0.29 * s
    alcance = (l1 + l2) * 0.985
    centro = Vector((0, 0, 0.47 * s))
    ap, ar = 9.0, 18.0                                # muslo y rodilla en la postura
    abre = 11.0                                       # cada pierna, hacia afuera: pies al ancho de un swing
    z_post = (p.muslo_l * math.cos(math.radians(ap)) + p.pierna_l * math.cos(math.radians(ap - ar))) \
        * math.cos(math.radians(abre)) + 0.07 * s
    estado: dict = {}
    dirs = {}

    def suave(x):
        x = max(0.0, min(1.0, x))
        return x * x * (3 - 2 * x)

    for f in range(f0, f_fin + 1):
        t = (f - golpe) / fps
        manos, giro, d = _curva(_GOLF, t)
        fin = suave(t / 0.33)                         # 0 hasta el golpe, 1 en el final alto
        rec = suave((t - 0.62) / 0.26)                # al final se endereza y baja el palo
        vaiven = 0.012 * math.sin(2 * math.pi * 1.6 * (f - f0) / fps) if f < ini else 0.0   # se acomoda antes de pegar
        inc = (32.0 - 22.0 * fin) * (1 - rec)
        giro *= 1 - rec
        agarre = centro + Vector((manos.x + vaiven, manos.y, manos.z)) * s
        hombros = {"l": Vector((0.22 * s, 0, 0.47 * s)), "r": Vector((-0.22 * s, 0, 0.47 * s))}
        for _ in range(4):                            # que las dos manos alcancen el mango
            for h in hombros.values():
                v = agarre - h
                if v.length > alcance:
                    agarre = h + v.normalized() * alcance
        rt = Euler((math.radians(inc), 0.0, math.radians(giro)), "ZYX").to_matrix()
        d = Vector(d).normalized()
        dirs[f] = (d, rec)
        d_t = rt.transposed() @ d
        eul = {}
        for lado, sx in (("l", 1), ("r", -1)):
            obj = agarre - d_t * (0.07 * s if lado == "l" else 0.0)      # la izquierda agarra más arriba
            reposo = Vector((sx * 0.25 * s, -0.04 * s, (0.47 - 0.55) * s))
            obj = obj.lerp(reposo, rec if lado == "l" else rec * 0.85)
            h = hombros[lado]
            linea = obj - h
            largo = max(abs(l1 - l2) + 1e-4, min(linea.length, alcance))
            n = linea.normalized()
            polo = Vector((sx * 0.55, 0.35, -0.75))                       # codos hacia abajo y un poco afuera
            m = polo - n * polo.dot(n)
            m = m.normalized() if m.length > 1e-4 else Vector((sx, 0, 0))
            ca = (l1 * l1 + largo * largo - l2 * l2) / (2 * l1 * largo)
            codo = h + n * (l1 * ca) + m * (l1 * math.sqrt(max(0.0, 1 - ca * ca)))
            mano = h + n * largo
            ang = _angulos_brazo((codo - h).normalized(), (mano - codo).normalized(), estado.get(lado))
            estado[lado] = ang
            eul[lado] = ((ang[0], 0.0, ang[1]), (-ang[2], 0.0, ang[3]))
        mira_pelota = 1 - suave((t - 0.03) / 0.22)    # la cabeza sigue en la pelota hasta el golpe; luego la suelta
        de_pie = 1 - rec
        raiz = Vector((pos[0], pos[1], z_post + (0.02 * s * fin) + (p.alto_cadera - z_post - 0.02 * s) * rec))
        carga = 0.03 * s * math.sin(math.pi * suave((t + 0.533) / 0.45)) if t < 0 else 0.0   # peso al pie de atrás
        lado_x = (0.06 * s * fin - carga) * de_pie
        raiz += Vector((math.cos(mira) * lado_x, math.sin(mira) * lado_x, 0))
        p.pose(f, pos=raiz, mira=mira, inclina=inc, gira=giro,
               eul_hombro_l=eul["l"][0], eul_codo_l=eul["l"][1], eul_hombro_r=eul["r"][0], eul_codo_r=eul["r"][1],
               pierna_l=(ap - 5 * fin) * de_pie, rodilla_l=(ar - 12 * fin) * de_pie + 4 * rec, abrep_l=-abre * de_pie,
               pierna_r=(ap - 3 * fin) * de_pie, rodilla_r=(ar + 26 * fin) * de_pie + 4 * rec,
               abrep_r=-(abre - 4 * fin) * de_pie, tobillo_r=-42 * fin * de_pie,
               cabeza=(24 * mira_pelota - 4 * (1 - mira_pelota)) * de_pie, cabeza_gira=-0.8 * giro * mira_pelota)
    # el palo: del mango (la mano derecha) hacia donde toca en cada cuadro
    sc = bpy.context.scene
    previo = None
    for f in range(f0, f_fin + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        d, rec = dirs[f]
        mano = p.j["mano_r"].matrix_world
        dm = (p.raiz.matrix_world.to_3x3() @ d).normalized()
        nm = (p.raiz.matrix_world.to_3x3() @ _PLANO_GOLF).normalized()
        ez = -dm
        ex = nm.cross(ez)
        ex = ex.normalized() if ex.length > 1e-4 else Vector((1, 0, 0))
        ey = ez.cross(ex)
        giro_m = Matrix((ex, ey, ez)).transposed().to_4x4()
        local = mano.inverted() @ (Matrix.Translation(mano.translation) @ giro_m)
        q = local.to_quaternion()
        if rec > 0:
            q = q.slerp(Quaternion(), rec)
        if previo is not None and previo.dot(q) < 0:
            q.negate()
        previo = q.copy()
        palo.rotation_quaternion = q
        palo.keyframe_insert("rotation_quaternion", frame=f)
    sc.frame_set(1)
    return golpe


# ---------------------------------------------------------------- béisbol

def _brazo_hacia(s: float, sx: int, obj: Vector, previo, polo=None):
    """Hombro y codo para que la mano del lado `sx` (1 izquierda, -1 derecha) llegue a `obj` (en el torso).
    Regresa (ángulos para seguir sin saltos en el siguiente cuadro, (euler del hombro, euler del codo))."""
    l1, l2 = 0.28 * s, 0.29 * s
    h = Vector((sx * 0.22 * s, 0, 0.47 * s))
    linea = obj - h
    largo = max(abs(l1 - l2) + 1e-4, min(linea.length, (l1 + l2) * 0.985))
    n = linea.normalized()
    polo = Vector(polo or (sx * 0.45, 0.45, -0.75))            # codo hacia abajo y un poco atrás
    m = polo - n * polo.dot(n)
    m = m.normalized() if m.length > 1e-4 else Vector((sx, 0, 0))
    ca = (l1 * l1 + largo * largo - l2 * l2) / (2 * l1 * largo)
    codo = h + n * (l1 * ca) + m * (l1 * math.sqrt(max(0.0, 1 - ca * ca)))
    mano = h + n * largo
    ang = _angulos_brazo((codo - h).normalized(), (mano - codo).normalized(), previo)
    return ang, ((ang[0], 0.0, ang[1]), (-ang[2], 0.0, ang[3]))


def lanzar_y_atrapar(p: Personaje, f0: int, f1: int, fps: int, pos, sueltas: list, radio: float = 0.19,
                     mira: float = 0.0) -> dict:
    """De pie, casi de frente a la cámara: avienta la pelota hacia arriba con la mano derecha y la vuelve a
    atrapar, una y otra vez. La pelota sube y baja con la gravedad del mundo (de la mano a la altura de los ojos),
    la mano baja antes de aventarla, la acompaña al soltarla y cede al atraparla; las rodillas ayudan y la mirada
    sigue a la pelota. Regresa {cuadro: (posición de la pelota, giro de la pelota)}."""
    s = p.s
    paso = (sueltas[1] - sueltas[0]) if len(sueltas) > 1 else int(T.PASO_PELOTA * fps)
    sueltas = [sueltas[0] - paso] + list(sueltas)              # ya venía jugando con ella
    while sueltas[-1] < f1 + paso:
        sueltas.append(sueltas[-1] + paso)
    aire = max(2, int(round(T.AIRE_PELOTA * fps)))
    alto = T.G * (aire / fps) ** 2 / 8                         # lo que sube la pelota
    reposo = Vector((-0.31 * s, -0.30 * s, 0.27 * s))          # la mano que la sostiene, en el torso (a un lado de la cara)
    sobre = Vector((0, 0, 0.05 * s + radio * 0.9))             # el centro de la pelota, encima de la mano

    def suave(x):
        x = max(0.0, min(1.0, x))
        return x * x * (3 - 2 * x)

    def mano_dz(f: int) -> tuple:
        """(cuánto sube o baja la mano, cuánto se preparan las rodillas) en el cuadro `f`."""
        k = max(i for i, t in enumerate(sueltas) if t <= f) if f >= sueltas[0] else 0
        d = (f - sueltas[k]) / fps                             # desde que la soltó
        falta = (sueltas[k + 1] - f) / fps                     # para soltarla otra vez
        if falta <= 0.22:                                      # baja la mano y la impulsa hacia arriba
            w = 1 - falta / 0.22
            if w < 0.5:
                return -0.07 * s * suave(w / 0.5), suave(w / 0.5)
            return (-0.07 + 0.13 * ((w - 0.5) / 0.5) ** 2) * s, 1 - ((w - 0.5) / 0.5) ** 2
        if d < 0.18:                                           # la acompaña un momento y regresa
            return 0.06 * s * (1 - suave(d / 0.18)), 0.0
        if aire / fps <= d < aire / fps + 0.16:                # cede al atraparla
            return -0.05 * s * math.sin(math.pi * (d - aire / fps) / 0.16), 0.0
        return 0.0, 0.0

    previo = None
    for f in range(f0, f1 + 1):
        dz, flex = mano_dz(f)
        previo, (hombro, codo) = _brazo_hacia(s, -1, reposo + Vector((0, 0, dz)), previo)
        vaiven = math.sin(2 * math.pi * 0.5 * (f - f0) / fps)
        p.pose(f, pos=Vector((pos[0], pos[1], p.alto_cadera - 0.012 * s * flex)), mira=mira, inclina=3,
               eul_hombro_r=hombro, eul_codo_r=codo, brazo_l=5 + 3 * vaiven, codo_l=16, abre_l=-9,
               pierna_l=3 + 5 * flex, pierna_r=3 + 5 * flex, rodilla_l=6 + 10 * flex, rodilla_r=6 + 10 * flex,
               abrep_l=-5, abrep_r=-5, tobillo_l=3 + 5 * flex, tobillo_r=3 + 5 * flex)
    # segunda pasada, con el brazo ya puesto: la pelota va en la mano o en el aire, y la cabeza la sigue
    sc = bpy.context.scene
    manos = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        manos[f] = p.j["mano_r"].matrix_world.translation.copy() + sobre
    ruta = {}
    r = math.radians
    for f in range(f0, f1 + 1):
        k = max(i for i, t in enumerate(sueltas) if t <= f) if f >= sueltas[0] else 0
        n = f - sueltas[k]
        if 0 <= n <= aire:                                     # en el aire: de donde la soltó a donde la atrapa
            u = n / aire
            a = manos[max(f0, min(f1, sueltas[k]))]
            b = manos[max(f0, min(f1, sueltas[k] + aire))]
            pelota = a.lerp(b, u)
            pelota.z += 4 * alto * u * (1 - u)
        else:
            pelota = manos[f].copy()
        t = (f - f0) / fps
        ruta[f] = (pelota, (t * 1.9, t * 0.8, 0.4))            # gira despacio: se le ven las costuras
        sube = max(0.0, min(1.0, (pelota.z - manos[f].z) / alto)) if alto > 0 else 0.0
        p.cabeza.rotation_euler = (r(24 - 26 * sube), 0, r(-14 * (1 - sube)))
        p.cabeza.keyframe_insert("rotation_euler", frame=f)
    sc.frame_set(1)
    return ruta


def presentar(p: Personaje, f0: int, f1: int, fps: int, pos, radio: float = 0.42, mira: float = 0.0) -> dict:
    """De frente a la cámara, sostiene el balón con las dos manos a la altura del pecho y lo gira despacio para
    enseñar su dibujo; primero lo mira, luego mira a la cámara, y al final lo ofrece hacia el frente.
    Regresa {cuadro: (posición del balón, giro del balón)}."""
    s = p.s
    sc = bpy.context.scene
    r = math.radians
    dur = max(1, f1 - f0)

    def suave(x):
        x = max(0.0, min(1.0, x))
        return x * x * (3 - 2 * x)

    def centro(f: int) -> Vector:                     # el balón, en coordenadas del torso
        ofrece = suave((f - (f1 - int(1.3 * fps))) / (0.9 * fps))
        sube = 0.012 * s * math.sin(2 * math.pi * 0.35 * (f - f0) / fps)
        alto = 0.17 * s if CON_ACTOR else 0.32 * s     # el actor tiene el cuello más bajo: el balón no le tapa la cara
        return Vector((0.0, -(0.25 * s + radio) - 0.16 * s * ofrece, alto + sube - 0.03 * s * ofrece))

    pr = pl = None
    for f in range(f0, f1 + 1):
        c = centro(f)
        lado = radio * 0.92 + 0.03 * s
        pr, (hr, cr) = _brazo_hacia(s, -1, c + Vector((-lado, 0.02 * s, -0.01 * s)), pr, polo=(-0.6, 0.3, -0.7))
        pl, (hl, cl) = _brazo_hacia(s, 1, c + Vector((lado, 0.02 * s, -0.01 * s)), pl, polo=(0.6, 0.3, -0.7))
        t = (f - f0) / dur
        mira_bal = 1 - suave((t - 0.3) / 0.2)               # al principio mira el balón; luego, a la cámara
        p.pose(f, pos=Vector((pos[0], pos[1], p.alto_cadera)), mira=mira, inclina=4,
               eul_hombro_r=hr, eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cl,
               cabeza=26 * mira_bal - 4 * (1 - mira_bal), cabeza_gira=8 * mira_bal,
               pierna_l=2, pierna_r=2, rodilla_l=5, rodilla_r=5, abrep_l=-5, abrep_r=-5, tobillo_l=3, tobillo_r=3)
    ruta = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        mundo = p.torso.matrix_world @ centro(f)
        t = (f - f0) / fps
        ruta[f] = (mundo, (0.25 * math.sin(t * 0.9), t * 0.55, t * 0.35))   # gira despacio: se ven los gajos
    sc.frame_set(1)
    return ruta


def botar(p: Personaje, f0: int, f1: int, fps: int, pos, botes: list, radio: float = 0.42, mira: float = 0.0) -> dict:
    """De pie, casi de frente a la cámara, bota el balón con la mano derecha. La mano lo empuja hacia el piso y lo
    sigue un tramo; el balón baja, toca el piso justo en su cuadro de `botes` (ahí suena) y sube frenándose con la
    gravedad del mundo hasta la mano, que lo recibe subiendo con él antes de volver a empujarlo. Las rodillas van
    flexionadas y el otro brazo se abre para el equilibrio. Regresa {cuadro: (posición del balón, giro del balón)}."""
    s = p.s
    paso = (botes[1] - botes[0]) if len(botes) > 1 else int(T.PASO_BOTE * fps)
    botes = [botes[0] - paso] + list(botes)                    # ya venía botándolo
    while botes[-1] < f1 + 2 * paso:
        botes.append(botes[-1] + paso)
    baja, sube = max(2, int(round(0.20 * fps))), max(2, int(round(0.26 * fps)))   # de la mano al piso, y de regreso
    mano_s = paso - baja - sube                                # cuadros que el balón pasa pegado a la mano
    reposo = Vector((-0.30 * s, -0.33 * s, 0.03 * s))          # la mano al recibirlo, en el torso: a la cintura, al frente
    bajo = Vector((0, 0, 0.05 * s + radio))                    # del centro de la mano al centro del balón
    sc = bpy.context.scene

    def cuerpo_en(f: int, dz: float, flex: float, previo):
        previo, (hombro, codo) = _brazo_hacia(s, -1, reposo + Vector((0, 0, dz)), previo, polo=(-0.7, 0.5, 0.3))
        p.pose(f, pos=Vector((pos[0], pos[1], p.alto_cadera - (0.02 + 0.012 * flex) * s)), mira=mira, inclina=11 + 2 * flex,
               eul_hombro_r=hombro, eul_codo_r=codo, brazo_l=12, abre_l=-26, codo_l=38, cabeza=6,
               pierna_l=13 + 4 * flex, pierna_r=13 + 4 * flex, rodilla_l=26 + 8 * flex, rodilla_r=26 + 8 * flex,
               tobillo_l=13 + 4 * flex, tobillo_r=13 + 4 * flex, abrep_l=-9, abrep_r=-9)
        return previo

    cuerpo_en(f0, 0.0, 0.0, None)                              # para medir a qué altura queda la mano
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    alto = p.j["mano_r"].matrix_world.translation.z - bajo.z - radio          # lo que recorre el balón
    td, ts, tm = baja / fps, sube / fps, mano_s / fps
    v_baja = (alto - 0.5 * T.G * td * td) / td                 # velocidad con que lo suelta hacia abajo
    v_llega = (alto + 0.5 * T.G * ts * ts) / ts - T.G * ts     # velocidad con que le llega subiendo

    def hermite(u: float, m0: float, m1: float, dur: float) -> float:   # sale y llega a 0, con esas velocidades
        return dur * (m0 * (u ** 3 - 2 * u * u + u) + m1 * (u ** 3 - u * u))

    def mano_dz(f: int) -> tuple:
        k = max(i for i, t in enumerate(botes) if t - baja <= f)   # el último bote que ya soltó
        n = f - (botes[k] - baja)                              # cuadros desde que lo soltó
        if n <= baja + sube:                                   # el balón va solo: la mano lo sigue, espera y sube a recibirlo
            return hermite(n / (baja + sube), -v_baja, v_llega, td + ts), n / (baja + sube)
        return hermite((n - baja - sube) / mano_s, v_llega, -v_baja, tm), 1.0   # lo trae pegado: sube poquito y empuja

    previo = None
    for f in range(f0, f1 + 1):
        dz, fase = mano_dz(f)
        previo = cuerpo_en(f, dz, math.sin(math.pi * min(1.0, fase)) ** 2, previo)
    manos = {}
    for f in range(f0, f1 + 1):                                # segunda pasada, con el brazo ya puesto
        sc.frame_set(f)
        bpy.context.view_layer.update()
        manos[f] = p.j["mano_r"].matrix_world.translation.copy() - bajo
    ruta = {}
    for f in range(f0, f1 + 1):
        k = max(i for i, t in enumerate(botes) if t - baja <= f)
        b = botes[k]
        suelta, recibe = manos[max(f0, min(f1, b - baja))], manos[max(f0, min(f1, b + sube))]
        if f <= b:                                             # bajando: sale de la mano y llega al piso en su cuadro
            u = (f - (b - baja)) / fps
            v = (suelta.z - radio - 0.5 * T.G * td * td) / td
            balon = Vector((suelta.x, suelta.y, suelta.z - v * u - 0.5 * T.G * u * u))
        elif f <= b + sube:                                    # subiendo, frenado por la gravedad, hasta la mano
            u = (f - b) / fps
            v = (recibe.z - radio + 0.5 * T.G * ts * ts) / ts
            k_xy = (f - b) / sube
            balon = Vector((suelta.x + (recibe.x - suelta.x) * k_xy, suelta.y + (recibe.y - suelta.y) * k_xy,
                            radio + v * u - 0.5 * T.G * u * u))
        else:
            balon = manos[f].copy()
        ruta[f] = (balon, ((f - f0) / fps * 1.2, 0.0, 0.5))
    sc.frame_set(1)
    return ruta


# El bateo, clave por clave: (segundos respecto al golpe, manos vistas desde la cadera [x hacia el lanzador,
# -y hacia el plato, z arriba desde la cintura; en tamaños del muñeco], giro de hombros en grados [negativo se
# aleja del lanzador], hacia dónde apunta el bate [mismos ejes]). El bate da casi vuelta y media: arriba junto al
# hombro de atrás, se acuesta, cruza el plato de lleno en el golpe y termina envuelto en la espalda.
_BATEO = [
    (-0.60, (-0.20, -0.22, 0.40), -12.0, (-0.28, 0.22, 0.93)),    # postura: bate arriba, junto al hombro de atrás
    (-0.36, (-0.27, -0.20, 0.43), -24.0, (-0.10, 0.42, 0.90)),    # carga: manos atrás, el peso al pie de atrás
    (-0.18, (-0.25, -0.22, 0.38), -20.0, (-0.45, 0.55, 0.70)),    # arranca: el bate se acuesta
    (-0.10, (-0.14, -0.30, 0.27), 5.0, (-0.85, 0.42, 0.32)),      # las manos por delante, el bate retrasado
    (-0.045, (0.02, -0.35, 0.18), 30.0, (-0.80, -0.58, 0.06)),
    (0.0, (0.14, -0.32, 0.14), 52.0, (0.12, -0.99, -0.06)),       # contacto: brazos casi estirados, bate atravesado
    (0.06, (0.26, -0.25, 0.20), 75.0, (0.90, -0.42, 0.06)),       # el bate sigue de largo hacia el lanzador
    (0.14, (0.26, -0.10, 0.34), 95.0, (0.70, 0.62, 0.35)),
    (0.30, (0.16, -0.08, 0.50), 105.0, (-0.60, 0.65, -0.45)),     # final: manos al hombro de adelante, bate a la espalda
]


def bate_beisbol(p: Personaje):
    """Bate de béisbol con su pomo, el mango delgado y el barril grueso en la punta. Va en la mano derecha, pero
    su postura la anima `swing_bate` cuadro por cuadro. Regresa (bate, punto dulce)."""
    s = p.s
    largo = 0.8 * s
    m = _mat("bate", (0.75, 0.55, 0.3), 0.4)
    b = _vacio(f"{p.raiz.name}_bate", p.j["mano_r"])
    b.rotation_mode = "QUATERNION"
    bpy.ops.mesh.primitive_cone_add(radius1=0.05 * s, radius2=0.02 * s, depth=largo, vertices=24)
    palo = bpy.context.object; palo.data.materials.append(m); palo.parent = b
    bpy.ops.object.shade_smooth()
    palo.location = (0, 0, -largo / 2 + 0.07 * s)
    _esfera(f"{p.raiz.name}_pomo", b, 0.03 * s, m, (0, 0, 0.07 * s), (1, 1, 0.6))
    _esfera(f"{p.raiz.name}_punta", b, 0.05 * s, m, (0, 0, -largo + 0.07 * s), (1, 1, 0.5))
    dulce = _vacio("punto_dulce", b, (0, 0, -0.60 * s))
    return b, dulce


def swing_bate(p: Personaje, f0: int, fps: int, pos, mira: float, bate) -> int:
    """Bateo completo de béisbol (diestro, con el pecho hacia el plato y el lanzador a su izquierda):
    espera con las rodillas dobladas, los pies bien separados y el bate arriba; carga el peso atrás y da un paso
    corto hacia el lanzador; gira la cadera y los hombros con las manos por delante y el bate retrasado; pega con
    los brazos casi estirados y el bate atravesado sobre el plato; y termina con el pecho hacia el lanzador, el
    bate envuelto en la espalda y el pie de atrás girado sobre la punta. Mira la pelota hasta el golpe.
    Las dos manos van en el mango (`_BATEO`) y los brazos se resuelven a partir de ellas; cada pie tiene su
    sitio en el piso y las piernas se resuelven hacia él (no resbalan ni se hunden).
    Regresa el cuadro del golpe (el mismo de `T.f_swing`)."""
    s = p.s
    _, golpe = T.f_swing(fps, f0)
    f_fin = golpe + int(0.9 * fps)
    p.torso.rotation_mode = "ZYX"                     # primero gira sobre la espalda y luego se inclina
    l1, l2 = 0.28 * s, 0.29 * s
    alcance = (l1 + l2) * 0.985
    estado: dict = {}

    def pierna(sx, raiz_x, raiz_z, pie):
        """Ángulos de una pierna para que su tobillo quede en `pie` (x a su izquierda, y atrás, z arriba; todo
        respecto a su sitio en el piso): (muslo, rodilla, apertura)."""
        vx, vy, vz = pie[0] - (raiz_x + sx * 0.1 * s), pie[1], pie[2] - (raiz_z - 0.04 * s)
        linea, ang, dob = _ik(p.muslo_l, p.pierna_l, -vy, math.hypot(vx, vz))
        return math.degrees(linea + ang), math.degrees(dob), -math.degrees(math.atan2(sx * vx, -vz))   # negativo abre
    dirs = {}

    def suave(x):
        x = max(0.0, min(1.0, x))
        return x * x * (3 - 2 * x)

    for f in range(f0, f_fin + 1):
        t = (f - golpe) / fps
        manos, giro, d = _curva(_BATEO, t)
        gira = suave((t + 0.14) / 0.26)               # la cadera abre: 0 antes de arrancar, 1 justo después del golpe
        rec = suave((t - 0.62) / 0.26)                # al final se endereza y baja el bate
        paso = math.sin(math.pi * suave((t + 0.44) / 0.28)) if t < -0.16 else 0.0   # el pie de adelante se levanta y pisa
        dado = suave((t + 0.44) / 0.28)               # 0 antes del paso, 1 con el pie ya plantado
        espera = t < -0.60
        vaiven = math.sin(2 * math.pi * 1.5 * (f - f0) / fps) if espera else 0.0     # menea el bate mientras espera
        inc = (14.0 - 6.0 * gira) * (1 - rec)
        giro *= 1 - rec
        rt = Euler((math.radians(inc), 0.0, math.radians(giro)), "ZYX").to_matrix()
        d = Vector(d)
        if espera:
            d = d + Vector((0.07 * vaiven, 0.05 * math.cos(2 * math.pi * 1.5 * (f - f0) / fps), 0))
        d = d.normalized()
        dirs[f] = (d, rec)
        agarre = rt.transposed() @ (Vector(manos) * s + Vector((0.006 * s * vaiven, 0, 0)))   # en el torso
        d_t = rt.transposed() @ d
        hombros = {"l": Vector((0.22 * s, 0, 0.47 * s)), "r": Vector((-0.22 * s, 0, 0.47 * s))}
        for _ in range(4):                            # que las dos manos alcancen el mango
            for lado, h in hombros.items():
                obj = agarre - d_t * (0.07 * s if lado == "l" else 0.0)
                v = obj - h
                if v.length > alcance:
                    agarre = agarre + v.normalized() * (alcance - v.length)
        for _ in range(12):                           # las manos y el antebrazo van por delante del pecho, no dentro
            pts = [agarre, agarre.lerp(hombros["l"], 0.3), agarre.lerp(hombros["r"], 0.3)]
            if not any(p._dentro(q, 0.05 * s) for q in pts):
                break
            agarre = agarre + Vector((0, -0.025 * s, 0))
        eul = {}
        for lado, sx in (("l", 1), ("r", -1)):
            obj = agarre - d_t * (0.07 * s if lado == "l" else 0.0)      # la izquierda agarra junto al pomo
            reposo = Vector((sx * 0.25 * s, -0.04 * s, (0.47 - 0.55) * s))
            obj = obj.lerp(reposo, rec if lado == "l" else rec * 0.85)
            h = hombros[lado]
            linea = obj - h
            largo = max(abs(l1 - l2) + 1e-4, min(linea.length, alcance))
            n = linea.normalized()
            # codos hacia abajo; el de adelante (izquierdo) cruza por delante del pecho, no por dentro
            polo = Vector((sx * 0.45, 0.45, -0.75)) if lado == "r" else Vector((0.3, -0.7, -0.65))
            m = polo - n * polo.dot(n)
            m = m.normalized() if m.length > 1e-4 else Vector((sx, 0, 0))
            ca = (l1 * l1 + largo * largo - l2 * l2) / (2 * l1 * largo)
            codo = h + n * (l1 * ca) + m * (l1 * math.sqrt(max(0.0, 1 - ca * ca)))
            mano = h + n * largo
            ang = _angulos_brazo((codo - h).normalized(), (mano - codo).normalized(), estado.get(lado))
            estado[lado] = ang
            eul[lado] = ((ang[0], 0.0, ang[1]), (-ang[2], 0.0, ang[3]))
        ve = 1 - suave((t - 0.02) / 0.22)             # los ojos en la pelota hasta el golpe; luego la siguen
        de_pie = 1 - rec
        carga = math.sin(math.pi * suave((t + 0.60) / 0.50)) if t < -0.10 else 0.0   # el peso va atrás y regresa
        # los pies no resbalan: cada tobillo tiene su sitio en el piso y las piernas se resuelven hacia él.
        # Al terminar junta los pies con dos pasos cortos (primero el de atrás) y queda de pie.
        piso = 0.03 * s                               # altura del tobillo con el pie apoyado (la de estar de pie)
        ur, ul = suave(rec / 0.55), suave((rec - 0.45) / 0.55)
        raiz_x = (0.04 * gira - 0.04 * carga) * s * (1 - rec)
        raiz_z = (0.85 - 0.02 * gira) * s
        raiz_z += (p.alto_cadera - raiz_z) * rec
        pie_l = Vector(((0.34 + 0.16 * dado) * s, 0.0, piso + 0.10 * s * paso)).lerp(Vector((0.1 * s, 0, piso)), ul)
        pie_r = Vector(((-0.34 + 0.04 * gira) * s, 0.0, piso + 0.14 * s * gira)).lerp(Vector((-0.1 * s, 0, piso)), ur)
        pie_l.z += 0.05 * s * math.sin(math.pi * ul)
        pie_r.z += 0.05 * s * math.sin(math.pi * ur)
        ml, rl, al = pierna(1, raiz_x, raiz_z, pie_l)
        mr, rr, ar = pierna(-1, raiz_x, raiz_z, pie_r)
        raiz = Vector((pos[0] + math.cos(mira) * raiz_x, pos[1] + math.sin(mira) * raiz_x, raiz_z))
        p.pose(f, pos=raiz, mira=mira, inclina=inc, gira=giro,
               eul_hombro_l=eul["l"][0], eul_codo_l=eul["l"][1], eul_hombro_r=eul["r"][0], eul_codo_r=eul["r"][1],
               pierna_l=ml, rodilla_l=rl, abrep_l=al, tobillo_l=rl - ml,
               pierna_r=mr, rodilla_r=rr, abrep_r=ar, tobillo_r=rr - mr - 50 * gira * (1 - ur),
               cabeza=(8 * ve - 2) * de_pie, cabeza_gira=max(-80.0, min(80.0, 66.0 - giro)) * ve * de_pie)
    # segunda pasada, ya con la pose puesta: el bate, del mango (la mano derecha) hacia donde toca en cada cuadro
    sc = bpy.context.scene
    previo = None
    plano = Vector((0, 0, 1))
    for f in range(f0, f_fin + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        d, rec = dirs[f]
        mano = p.j["mano_r"].matrix_world
        dm = (p.raiz.matrix_world.to_3x3() @ d).normalized()
        ez = -dm
        ex = plano.cross(ez)
        ex = ex.normalized() if ex.length > 1e-3 else Vector((1, 0, 0))
        ey = ez.cross(ex)
        giro_m = Matrix((ex, ey, ez)).transposed().to_4x4()
        local = mano.inverted() @ (Matrix.Translation(mano.translation) @ giro_m)
        q = local.to_quaternion()
        if rec > 0:
            q = q.slerp(Quaternion(), rec)
        if previo is not None and previo.dot(q) < 0:
            q.negate()
        previo = q.copy()
        bate.rotation_quaternion = q
        bate.keyframe_insert("rotation_quaternion", frame=f)
    sc.frame_set(1)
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
