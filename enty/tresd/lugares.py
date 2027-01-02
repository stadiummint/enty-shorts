"""Los nueve lugares de los cuentos en 3D, con los colores de `enty/estudio.py` y su hora del día, y el clima."""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector, noise

from ..estudio import (CIELO, CIELO_NUBLADO, COPA, CRISTALES, INK, NIEVE_ATARDECER, PASTO, SIN_PASTO, _mezcla, _tono)
from . import objetos
from .base import (_mix, _nodo, _relieve, bezier, esfera, lineal, losa, malla, material, piel, pon, rejilla, revolucion, tubo, une, vacio)
from .personajes import _hojita

LEJOS = 62.0


# ---------------------------------------------------------------- copiar muchas veces una pieza en una sola malla

def junta(partes) -> bpy.types.Mesh:
    """Una malla con varias piezas [(malla, matriz)], cada una con sus materiales."""
    V, F, L, M, mats, n = [], [], [], [], [], 0
    for me, mt in partes:
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        m = np.array(mt)
        V.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        li = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", li)
        tot = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("loop_total", tot)
        mi = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", mi)
        mapa = []
        for q in me.materials:
            if q not in mats:
                mats.append(q)
            mapa.append(mats.index(q))
        F.append(tot), L.append(li + n), M.append(np.array(mapa or [0])[np.clip(mi, 0, max(0, len(mapa) - 1))])
        n += len(me.vertices)
    return _arma(np.concatenate(V), np.concatenate(L), np.concatenate(F), np.concatenate(M), mats)


def _arma(V, L, F, M, mats):
    me = bpy.data.meshes.new("j")
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(L))
    me.loops.foreach_set("vertex_index", L.astype(np.int32))
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(F)[:-1]]).astype(np.int32))
    me.polygons.foreach_set("loop_total", F.astype(np.int32))
    for q in mats:
        me.materials.append(q)
    me.polygons.foreach_set("material_index", M.astype(np.int32))
    me.update(calc_edges=True)
    me.shade_smooth()
    return me


def siembra(proto, mats4: np.ndarray):
    """Repite `proto` en cada matriz 4×4 de `mats4` y lo pone en la escena como un solo objeto."""
    if not len(mats4):
        return None
    k, nv = len(mats4), len(proto.vertices)
    co = np.empty(nv * 3, np.float32)
    proto.vertices.foreach_get("co", co)
    V = np.einsum("kij,vj->kvi", mats4[:, :3, :3], co.reshape(-1, 3)) + mats4[:, None, :3, 3]
    li = np.empty(len(proto.loops), np.int32)
    proto.loops.foreach_get("vertex_index", li)
    tot = np.empty(len(proto.polygons), np.int32)
    proto.polygons.foreach_get("loop_total", tot)
    mi = np.empty(len(proto.polygons), np.int32)
    proto.polygons.foreach_get("material_index", mi)
    L = (li[None] + (np.arange(k) * nv)[:, None]).ravel()
    return pon(_arma(V.reshape(-1, 3), L, np.tile(tot, k), np.tile(mi, k), list(proto.materials)))


def matriz(x, y, z, s=1.0, giro=0.0, inclina=0.0, hacia=0.0):
    return np.array(Matrix.Translation((x, y, z)) @ Euler((inclina * math.cos(hacia), inclina * math.sin(hacia), giro), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((s, s, s, 1)))


def mat_isla(color, color2, rugoso=.6, piel_=.15, emite=0.0):
    """Material que cambia de tono en cada pieza suelta de la malla: pasto y hojas."""
    m = bpy.data.materials.new("isla")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rugoso
    b.inputs["Subsurface Weight"].default_value = 0
    g = _nodo(nt, "ShaderNodeNewGeometry")
    c = _mix(nt, g.outputs["Random Per Island"], color, color2)
    nt.links.new(c, b.inputs["Base Color"])
    if emite:
        nt.links.new(c, b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emite
    return m


# ---------------------------------------------------------------- cielo

def cielo(plano: dict, cam) -> None:
    hora, lugar = plano["hora"], plano["lugar"]
    a, b, c = (CIELO_NUBLADO if plano["nublado"] else CIELO)[hora]
    if lugar == "cueva":
        a, b, c = ("#1C1638", "#43356F", "#8069B4") if hora != "noche" else ("#151130", "#352A5E", "#64539A")
    w = bpy.data.worlds.new("cielo")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    # la luz que da el cielo es pareja; el degradado solo lo ve la cámara
    amb = {"dia": ("#CFE8FF", .78), "atardecer": ("#FFE8DC", .74), "noche": ("#93A2F4", .66)}[hora]
    if plano["nublado"]:
        amb = {"dia": ("#DCE6F0", .95), "atardecer": ("#E9D3CF", .8), "noche": ("#93A2F4", .66)}[hora]
    if lugar == "cueva":
        amb = ("#A792E6", .72)
    bg.inputs[0].default_value = (*lineal(amb[0]), 1)
    bg.inputs[1].default_value = amb[1]
    ve = _nodo(nt, "ShaderNodeBackground")
    coord = _nodo(nt, "ShaderNodeTexCoord")
    sep = _nodo(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["Window"], sep.inputs[0])
    bajo = _mix(nt, sep.outputs[1], c, b, .34, .60)
    todo = _mix(nt, sep.outputs[1], bajo, a, .58, 1.0)
    nt.links.new(todo, ve.inputs[0])
    lp, mx = _nodo(nt, "ShaderNodeLightPath"), _nodo(nt, "ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(bg.outputs[0], mx.inputs[1])
    nt.links.new(ve.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs[0])


def _luz_sol(rot, fuerza, color, angulo):
    l = bpy.data.lights.new("s", "SUN")
    l.energy, l.color, l.angle = fuerza, lineal(color), math.radians(angulo)
    o = pon(l)
    o.rotation_euler = [math.radians(q) for q in rot]
    return o


def luces(plano: dict) -> None:
    """Luz principal del lado del sol (arriba a la derecha y al frente), relleno suave y contraluz que despega del fondo."""
    hora = plano["hora"]
    if plano["lugar"] == "cueva":
        _luz_sol((42, 0, 26), 1.9, "#F3E6FF", 30)
        _luz_sol((-62, 0, -28), 1.5, "#9AF0FF", 20)
    elif hora == "noche":
        _luz_sol((44, 0, 30), 2.1, "#E6EAFF", 18)
        _luz_sol((-58, 0, -32), 1.5, "#A9BCFF", 14)
    elif plano["nublado"]:
        _luz_sol((38, 0, 24), 1.5, "#F4F7FF", 50)
        _luz_sol((-60, 0, -30), .7, "#E6EEFF", 30)
    elif hora == "atardecer":
        _luz_sol((50, 0, 36), 2.7, "#FFE6CC", 9)
        _luz_sol((-64, 0, -26), 1.3, "#FFB48C", 30)
    else:
        _luz_sol((46, 0, 32), 3.0, "#FFF0D6", 7)
        _luz_sol((-60, 0, -28), 1.2, "#FFE9C0", 25)


class Lejano:
    """Algo del cielo que el 2D pone en píxeles del fondo: cuelga de la cámara, así nunca lo tapa el paisaje por error."""

    def __init__(self, cam, obj, x, y, fondo, dist, escala):
        self.o, self.x, self.y, self.fondo, self.d, self.s = obj, x, y, fondo, dist, escala
        obj.parent = cam

    def posar(self, plano, f, cam, dx=0.0):
        cx, cz, zoom = plano["camara"][f]
        z = 1 + (zoom - 1) * (1 - .75 * self.fondo)
        px, py = 594 + cx * 100, 1730 - cz * 100                    # centro de la cámara en px del fondo
        px, py = 594 + (px - 594) * (1 - self.fondo), 1056 + (py - 1056) * (1 - self.fondo)
        u, v = (self.x + dx - px) * z / 1188, (py - self.y) * z / 1188     # en anchos de cuadro
        an = self.d * 2 * math.tan(cam.data.angle / 2)
        self.o.location = (u * an, (v + cam.data.shift_y) * an, -self.d)
        k = an / 11.88 * z * self.s
        self.o.scale = (k, k, k)


def _brillo_plano(color, fuerza, caida=2.2):
    """Disco de luz que se desvanece hacia la orilla (halo del sol, de la luna, de Lumi)."""
    m = bpy.data.materials.new("halo")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    co = _nodo(nt, "ShaderNodeTexCoord")
    le = _nodo(nt, "ShaderNodeVectorMath", operation="LENGTH")
    nt.links.new(co.outputs["Object"], le.inputs[0])
    r = _nodo(nt, "ShaderNodeMapRange")
    r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = 0, 1, 1, 0
    nt.links.new(le.outputs["Value"], r.inputs[0])
    p = _nodo(nt, "ShaderNodeMath", operation="POWER")
    p.inputs[1].default_value = caida
    nt.links.new(r.outputs[0], p.inputs[0])
    k = _nodo(nt, "ShaderNodeMath", operation="MULTIPLY")
    k.inputs[1].default_value = fuerza
    nt.links.new(p.outputs[0], k.inputs[0])
    e = _nodo(nt, "ShaderNodeEmission")
    e.inputs[0].default_value = (*lineal(color), 1)
    t = _nodo(nt, "ShaderNodeBsdfTransparent")
    mx = _nodo(nt, "ShaderNodeMixShader")
    nt.links.new(k.outputs[0], mx.inputs[0])
    nt.links.new(t.outputs[0], mx.inputs[1])
    nt.links.new(e.outputs[0], mx.inputs[2])
    sal = _nodo(nt, "ShaderNodeOutputMaterial")
    nt.links.new(mx.outputs[0], sal.inputs[0])
    return m


def disco(mat, n=48):
    v = [(0, 0, 0)] + [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0) for i in range(n)]
    return malla(v, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], mat)


def solo_camara(o):
    """No da ni recibe luz: se ve, pero no cuesta ni ensucia las sombras."""
    o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_transmission = o.visible_volume_scatter = False
    return o


FORMAS_NUBE = [[(-1.05, .44, .44), (-.48, .66, .66), (.34, .78, .78), (1.04, .50, .50), (0, .35, .5)],
               [(-1.0, .40, .40), (-.40, .74, .74), (.42, .60, .60), (1.05, .42, .42), (.05, .3, .5)],
               [(-.95, .36, .36), (-.35, .56, .56), (.30, .72, .72), (.98, .42, .42), (0, .3, .45)],
               [(-1.05, .42, .42), (-.42, .60, .60), (.25, .70, .70), (.90, .55, .55), (0, .3, .5)]]


def astros(plano: dict, cam) -> list:
    """Sol o luna, estrellas, nubes y arcoíris."""
    hora, out = plano["hora"], []
    if hora == "noche" and plano["lugar"] != "cueva":
        rnd = random.Random(plano["semilla"])
        g = vacio()
        m = material("#FFF7D6", .5, emite=1.0)
        punto = esfera(1, m, 8)
        ms = []
        for _ in range(130):
            x, y, r = rnd.uniform(-MARGEN_E, 1188 + MARGEN_E), rnd.uniform(-60, 1180), rnd.choice([1.8, 2.3, 3.0, 4.0])
            if plano["astro"] and math.hypot(x - plano["astro"][0], y - plano["astro"][1]) < 165:
                continue                                                 # ninguna estrella dentro del hueco de la luna
            ms.append(matriz((x - 594) / 100, (1056 - y) / 100, 0, r / 100))
        o = solo_camara(siembra(punto, np.array(ms)))
        o.parent = g
        out.append((Lejano(cam, g, 594, 1056, 1.0, LEJOS + 20, 1.0), 0))
    if plano["astro"]:
        sx, sy = plano["astro"]
        g = vacio()
        halo = solo_camara(pon(disco(_brillo_plano("#FFF0B8" if hora != "noche" else "#BBC8FF", .75 if hora != "noche" else .42)), g, (0, 0, -1.5), esc=5.2 if hora != "noche" else 4.2))
        del halo
        if hora == "noche":
            r1, r2, dx, dz = 1.10, 1.0, .50, .30                       # la misma luna menguante del 2D
            d = math.hypot(dx, dz)
            a = (r1 ** 2 - r2 ** 2 + d * d) / (2 * d)
            h, base = math.sqrt(r1 ** 2 - a * a), math.atan2(dz, dx)
            a1, a2 = math.atan2(h, a), math.atan2(h, a - d)
            fuera = [(r1 * math.cos(base + t), r1 * math.sin(base + t)) for t in np.linspace(a1, 2 * math.pi - a1, 60)]
            dentro = [(dx + r2 * math.cos(base + t), dz + r2 * math.sin(base + t)) for t in np.linspace(2 * math.pi - a2, a2, 44)]
            me = losa(fuera + dentro[1:-1], .20, material("#FFF0B8", .5, emite=.72), .03)
            me.transform(Matrix.Rotation(-math.pi / 2, 4, "X"))
            solo_camara(pon(me, g))
        else:
            solo_camara(pon(esfera(.95, material("#FFCE38" if hora == "dia" else "#FFC04A", .6, emite=.85), 48), g))
        out.append((Lejano(cam, g, sx, sy, 1.0, LEJOS + 14, 1.0), 0))
    if plano["nubes"]:
        luz, som = {"dia": ("#FFFFFF", "#BBD8F2"), "atardecer": ("#FFE9D6", "#F2A08F"), "noche": ("#525DB0", "#343C85")}[hora]
        if plano["nublado"]:
            luz, som = {"dia": ("#D3DDE6", "#98AABA"), "atardecer": ("#D3BDC3", "#9C8596"), "noche": ("#434C93", "#2D346E")}[hora]
        m = material(luz, .95, grad=(som, .0, .62), emite=.55 if hora != "noche" else .7)
        for q in plano["nubes"]:
            me = une([(x, (i % 2) * .12, z, r) for i, (x, z, r) in enumerate(FORMAS_NUBE[q["forma"]])], m, .07, 5, achata=.0)
            g = vacio()
            o = pon(me, g)
            o.rotation_euler = (-math.pi / 2, 0, 0)
            o.rotation_euler = (math.radians(-90), 0, 0)
            solo_camara(o)
            out.append((Lejano(cam, g, q["x"], q["y"], .6, LEJOS, q["s"]), 4))
    if plano["cielo"] == "arcoiris":
        g = vacio()
        for i, c in enumerate(("#FF5A5F", "#FF9F43", "#FFD23F", "#5CC93C", "#4C8DF6", "#A66CFF")):
            r = 5.2 - .30 * i
            pts = [(-r, -3.0, 0)] + [(-r * math.cos(t), r * math.sin(t), 0) for t in np.linspace(0, math.pi, 72)] + [(r, -3.0, 0)]
            solo_camara(pon(tubo(pts, .158, material(c, .6, emite=.62, alfa=.9), 12), g))
        out.append((Lejano(cam, g, 594, 1230, .4, LEJOS + 8, 1.0), 0))
    return out


MARGEN_E = 260


# ---------------------------------------------------------------- suelo

def altura(x: float, y: float, plano: dict) -> float:
    """Relieve del piso: plano donde actúan los personajes, lomas al fondo."""
    lugar = plano["lugar"]
    z = 0.0
    if y > 3:
        k = min(1.0, (y - 3) / 9)
        z += k * .55 * noise.noise((x * .11, y * .13, plano["semilla"] * .01))
    if y < -2.5 or y > 1.5:
        z += .05 * noise.noise((x * .55, y * .55, 2.0)) * min(1, (abs(y + .5) - 2) / 2)
    if lugar == "nieve":
        z += .10 * noise.noise((x * .35, y * .5, 9.0)) * min(1, max(0, (abs(y + .5) - 1.5) / 2))
    if lugar == "playa" and y > 3.2:
        z = -min(1.6, (y - 3.2) * .22)
    e = plano.get("estanque")
    if e:
        d = math.hypot((x - e["x"]) / e["rx"], (y - e["y"]) / e["ry"])
        z += -1.0 * (1 - min(1, max(0, (d - .55) / .47)) ** 2 * (3 - 2 * min(1, max(0, (d - .55) / .47))))
    if lugar == "huerto" and abs(y + .5) < 40:
        z += .07 * math.sin(y * 2.6) * min(1, max(.25, (abs(y + .5) - 1) / 2))
    return z


def _mat_suelo(plano: dict):
    lugar, hora = plano["lugar"], plano["hora"]
    c1, c2 = NIEVE_ATARDECER[:2] if lugar == "nieve" and hora == "atardecer" else (_tono(q, hora) for q in PASTO[lugar])
    m = bpy.data.materials.new("suelo")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = .9 if lugar != "nieve" else .7
    co = _nodo(nt, "ShaderNodeTexCoord")
    sep = _nodo(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(co.outputs["Object"], sep.inputs[0])

    def ruido(esc, det=3):
        r = _nodo(nt, "ShaderNodeTexNoise")
        r.inputs["Scale"].default_value, r.inputs["Detail"].default_value = esc, det
        nt.links.new(co.outputs["Object"], r.inputs["Vector"])
        return r.outputs[0]

    base = _mix(nt, ruido(.35), _mezcla(c2, INK, .06 if lugar != "nieve" else .0), _mezcla(c1, c2, .35), .32, .68)
    grano, fuerza = ruido({"playa": 22, "nieve": 7, "huerto": 4.5, "cueva": 2.2}.get(lugar, 6), 5), {"playa": .5, "nieve": .25, "huerto": .9, "cueva": .7}.get(lugar, .5)
    if lugar == "huerto":
        base = _mix(nt, ruido(5, 4), base, _mezcla(c2, INK, .28), .50, .72)
    if lugar == "cueva":
        base = _mix(nt, ruido(1.3, 4), base, _mezcla(c2, INK, .30), .45, .75)
    if lugar == "playa":                                   # arena mojada junto al agua
        base = _mix(nt, sep.outputs[1], base, _mezcla(c2, INK, .28), 3.2, 4.8)
    if plano.get("estanque"):
        base = _mix(nt, sep.outputs[2], _tono("#4E86A8", hora), base, -.45, -.08)
    nt.links.new(base, b.inputs["Base Color"])
    if lugar == "cueva" or hora == "noche":
        nt.links.new(base, b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = .28 if lugar == "cueva" else .14
    _relieve(nt, grano, b, fuerza)
    return m


def suelo(plano: dict):
    ys = np.concatenate([np.linspace(-15, -1, 64), np.linspace(-.75, 6, 27), np.linspace(6.6, 22, 24)])
    xs = np.linspace(-20, 20, 150)
    v = [(x, y, altura(x, y, plano)) for x in xs for y in ys]
    return pon(malla(v, rejilla(len(xs), len(ys)), _mat_suelo(plano)))


def _libre(plano: dict, x: float, y: float, r: float, frente=True) -> bool:
    """¿Se puede poner un adorno aquí sin pisar ni tapar a un personaje o a un objeto del cuento?"""
    e = plano.get("estanque")
    if e and ((x - e["x"]) / (e["rx"] + r)) ** 2 + ((y - e["y"]) / (e["ry"] + r)) ** 2 < 1.1:
        return False
    for a, b, c, d in plano["_ocupado"]:
        if a - r < x < b + r and c - r < y < d + r:
            return False
    return True


def _tapa(plano: dict, x: float, y: float, alto: float, ancho: float) -> bool:
    """¿Un adorno de este alto, puesto delante, taparía en la pantalla los pies de alguien o un objeto del cuento?"""
    if y > 0:
        return False
    k = 24 / (24 + y)
    punta, px = 4.3 - (4.3 - alto) * k, x * k
    for a, b, c, _ in plano["_ocupado"]:
        base = c + 1.3                                     # el borde de enfrente de sus pies
        q = 24 / (24 + base)
        if a * q - ancho < px < b * q + ancho and punta > 4.3 - 4.3 * q - .12:
            return True
    return False


def ocupado(plano: dict) -> list:
    """Rectángulos del piso (x0, x1, y0, y1) donde no crece nada alto: los pies de todos y los objetos."""
    out = []
    for p in plano["personajes"]:
        xs, h = [q["x"] for q in p["cuadros"]], p["cuadros"][0]["h"] / 100
        m = h * .46
        if not p["vuela"]:
            out.append((min(xs) - m, max(xs) + m, -2.2, 1.9))
    for o in plano["objetos"]:
        if o["modo"] in ("suelo", "casita"):
            m = 3.6 if o["modo"] == "casita" else 1.15 * o["escala"]
            out.append((o["x"] - m, o["x"] + m, o["y"] - 2.4, o["y"] + (3.4 if o["modo"] == "casita" else 1.0)))
    e = plano.get("estanque")
    if e:
        out.append((e["x"] - e["rx"], e["x"] + e["rx"], e["y"] - e["ry"] - 1.6, e["y"]))
    return out


def pasto(plano: dict, rnd) -> None:
    """Miles de matitas; más bajas donde pisan, para que siempre se vean los pies."""
    lugar, hora = plano["lugar"], plano["hora"]
    c1, c2 = (_tono(q, hora) for q in PASTO[lugar])
    if lugar == "huerto":
        c1, c2 = _tono("#8BD862", hora), _tono("#4FA63E", hora)
    m = mat_isla(_mezcla(c2, INK, .10), _mezcla(c1, "#FFF6B0", .12), emite=.14 if hora == "noche" else 0.0)
    protos = []
    for k in range(4):
        r = random.Random(k)
        v, f = [], []
        for _ in range(7):
            a, al, q = r.uniform(0, 2 * math.pi), r.uniform(.6, 1.0), r.uniform(.10, .42)
            px, py, an = r.uniform(-.10, .10), r.uniform(-.10, .10), .030
            n = len(v)
            for u in (0, .4, .75):
                w = an * (1 - u * .55)
                cx, cy, z = px + q * u * u * math.cos(a), py + q * u * u * math.sin(a), al * u
                v += [(cx - w * math.sin(a), cy + w * math.cos(a), z), (cx + w * math.sin(a), cy - w * math.cos(a), z)]
            v.append((px + q * math.cos(a), py + q * math.sin(a), al * .97))
            f += [(n, n + 1, n + 3, n + 2), (n + 2, n + 3, n + 5, n + 4), (n + 4, n + 5, n + 6)]
        protos.append(malla(v, f, m))
    ms = [[] for _ in protos]
    cuantos = 11000 if lugar != "huerto" else 420
    for i in range(cuantos):
        y = -13 + 27 * rnd.random() ** 1.15
        x = rnd.uniform(-1, 1) * (5.2 + (y + 13) * .33)
        e = plano.get("estanque")
        if e and ((x - e["x"]) / e["rx"]) ** 2 + ((y - e["y"]) / e["ry"]) ** 2 < 1.08:
            continue
        bajo = not _libre(plano, x, y, .1)
        if lugar == "huerto" and bajo:
            continue
        s = rnd.uniform(.26, .46) * (.42 if bajo else 1) * (1 + .03 * max(0, y))
        ms[i % 4].append(matriz(x, y, altura(x, y, plano) - .02, s, rnd.uniform(0, 6.28)))
    for p, q in zip(protos, ms):
        if q:
            siembra(p, np.array(q))


# ---------------------------------------------------------------- árboles y plantas

def arbol(hora: str, color: str, semilla: int, alto=1.0):
    """Árbol redondo del 2D hecho de hojas: una copa suave forrada con miles de hojitas."""
    rnd = random.Random(semilla)
    hoja, tronco = _tono(color, hora), _tono("#A0703E", hora)
    bolas = [(0, 0, 4.5, 1.65), (-1.25, .1, 3.5, 1.15), (1.25, -.1, 3.6, 1.2), (0, -.55, 3.3, 1.25), (.1, .7, 3.5, 1.2)]
    bolas = [(x + rnd.uniform(-.15, .15), y, z + rnd.uniform(-.12, .12), r * rnd.uniform(.95, 1.06)) for x, y, z, r in bolas]
    copa = une(bolas, material(_mezcla(hoja, INK, .24), .9), .16, 4)
    partes = [(copa, Matrix.Identity(4))]
    palo = material(tronco, .85, color2=_mezcla(tronco, INK, .25), grano=.9, grano_tam=9)
    partes.append((tubo(bezier([(0, 0, -.3), (.05, 0, .6), (-.05, 0, 1.6), (0, 0, 3.2)], 14), [.50, .44, .37, .33, .31, .29, .28, .27, .26, .25, .24, .22, .2, .18], palo, 16), Matrix.Identity(4)))
    for s, z in ((1, 1.9), (-1, 2.2)):
        partes.append((tubo(bezier([(0, 0, z), (s * .3, 0, z + .5), (s * .8, 0, z + 1.0)], 8), .11, palo, 10), Matrix.Identity(4)))
    m = mat_isla(_mezcla(hoja, INK, .10), _mezcla(hoja, "#FFF6B0", .34), .55)
    f = _hoja_simple(m)
    nv = len(copa.vertices)
    hojas = []
    for _ in range(1500):
        p = copa.vertices[rnd.randrange(nv)]
        n = p.normal
        giro = n.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Euler((rnd.uniform(-.7, .3), rnd.uniform(-.5, .5), rnd.uniform(0, 6.28))).to_matrix().to_4x4()
        s = rnd.uniform(.30, .46)
        hojas.append(np.array(Matrix.Translation(p.co + n * .05) @ giro @ Matrix.Diagonal((s, s, s, 1))))
    o = siembra(f, np.array(hojas))
    partes.append((o.data, Matrix.Identity(4)))
    me = junta(partes)
    bpy.data.objects.remove(o)
    return me


def _hoja_simple(mat):
    v, f = [], []
    for i in range(5):
        u = i / 4
        w = .36 * math.sin(math.pi * (u * .92 + .04)) ** .8
        z = .22 * math.sin(math.pi * u)
        v += [(-.1 + u, -w, z + .07), (-.1 + u, 0, z), (-.1 + u, w, z + .07)]
    for i in range(4):
        for j in range(2):
            a = i * 3 + j
            f.append((a, a + 3, a + 4, a + 1))
    return malla(v, f, mat)


def arbusto(hora: str, color: str, semilla: int):
    rnd = random.Random(semilla)
    c = _tono(color, hora)
    copa = une([(-.8, 0, .25, .58), (-.1, .1, .55, .76), (.74, 0, .3, .64), (0, -.3, .2, .62)], material(_mezcla(c, INK, .30), .9), .12, 3, achata=-.1)
    m = mat_isla(_mezcla(c, INK, .12), _mezcla(c, "#FFF6B0", .30), .55)
    f, hojas = _hoja_simple(m), []
    for _ in range(420):
        p = copa.vertices[rnd.randrange(len(copa.vertices))]
        if p.co.z < .02:
            continue
        giro = p.normal.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Euler((rnd.uniform(-.6, .3), rnd.uniform(-.5, .5), rnd.uniform(0, 6.28))).to_matrix().to_4x4()
        s = rnd.uniform(.22, .34)
        hojas.append(np.array(Matrix.Translation(p.co + p.normal * .03) @ giro @ Matrix.Diagonal((s, s, s, 1))))
    o = siembra(f, np.array(hojas))
    me = junta([(copa, Matrix.Identity(4)), (o.data, Matrix.Identity(4))])
    bpy.data.objects.remove(o)
    return me


def pino(hora: str, semilla: int):
    """Pino de cuatro pisos con nieve en cada uno."""
    hoja, nieve, tronco = _tono("#2E8B57", hora), _tono("#FFFFFF", hora) if hora != "atardecer" else "#FFF1EC", _tono("#A0703E", hora)
    mv, mn = material(hoja, .8, color2=_mezcla(hoja, INK, .25), grano=.8, grano_tam=8), material(nieve, .7, grano=.3, grano_tam=6)
    partes = [(revolucion([(.24, 1.2), (.30, .3), (.38, -.2)], material(tronco, .85, grano=.8), 1, 16), Matrix.Identity(4))]
    for i in range(4):
        R, z0, z1 = 1.62 - .33 * i, .55 + i * 1.12, 2.55 + i * 1.12
        for capa, mat, dz, k0 in ((0, mv, 0, 0), (1, mn, .05, 0)):
            n, v = 48, []
            us = np.linspace(0, 1, 12)
            for j in range(n):
                a = 2 * math.pi * j / n
                pico = .5 + .5 * math.cos(a * 8 + i)
                lim = 1.0 if capa == 0 else .52 + .22 * pico
                for u in us:
                    w = u * lim
                    r = R * w ** 1.22 * (1 + .07 * pico * w)
                    v.append((r * math.cos(a) * (1 + .02 * capa), r * math.sin(a) * (1 + .02 * capa), z1 + dz - (z1 - z0) * w - .16 * pico * w ** 3 + (.0 if capa == 0 else .06 * math.sqrt(max(0, 1 - u ** 4)) - .03)))
            partes.append((malla(v, rejilla(n, 12, True), mat), Matrix.Identity(4)))
        partes.append((revolucion([(.001, z0 + .25), (R * .99, z0 + .02)], material(_mezcla(hoja, INK, .4), .9), 1, 30), Matrix.Identity(4)))
    return junta(partes)


def palmera(hora: str, lado: int, semilla: int):
    rnd = random.Random(semilla)
    tronco, hoja = _tono("#B98350", hora), _tono("#4CB860", hora)
    eje = [np.array((lado * 1.25 * u ** 1.7, 0, 6.3 * u)) for u in np.linspace(0, 1, 40)]
    r = [.36 - .16 * u + .035 * abs(math.sin(u * 40)) for u in np.linspace(0, 1, 40)]
    partes = [(tubo(eje, r, material(tronco, .8, color2=_mezcla(tronco, INK, .2), grano=.5, grano_tam=6), 18), Matrix.Identity(4))]
    fin = Vector(eje[-1])
    m = mat_isla(_mezcla(hoja, INK, .12), _mezcla(hoja, "#FFF6B0", .28), .5)
    for i in range(11):
        a = 2 * math.pi * i / 11 + .2
        cae, lar = rnd.uniform(.75, 1.15), rnd.uniform(2.7, 3.2)
        nerv = [Vector((math.cos(a) * lar * u, math.sin(a) * lar * u, .95 * math.sin(math.pi * u * .62) - cae * 1.25 * u ** 2.3)) + fin for u in np.linspace(0, 1, 16)]
        partes.append((tubo([tuple(q) for q in nerv], [.05 * (1 - .8 * j / 15) for j in range(16)], material(_mezcla(hoja, INK, .2), .6), 6), Matrix.Identity(4)))
        d, v, f = Vector((-math.sin(a), math.cos(a), 0)), [], []
        for j in range(44):
            u = .07 + .91 * j / 43
            k = u * 15
            p = nerv[int(k)].lerp(nerv[min(15, int(k) + 1)], k % 1)
            t = (nerv[min(15, int(k) + 1)] - nerv[int(k)]).normalized()
            largo = .98 * math.sin(math.pi * min(1, u * .9 + .1)) ** .6
            for s in (-1, 1):
                q = d * s * .85 + t * .55
                n = len(v)
                punta = p + q * largo + Vector((0, 0, -.34 * largo))
                med = p + q * largo * .5 + Vector((0, 0, -.06 * largo))
                v += [tuple(p - t * .045), tuple(p + t * .045), tuple(med + t * .06), tuple(med - t * .06), tuple(punta)]
                f += [(n, n + 1, n + 2, n + 3), (n + 3, n + 2, n + 4)]
        partes.append((malla(v, f, m), Matrix.Identity(4)))
    coco = material(_tono("#8A5A34", hora), .7, grano=.5)
    for a in (0, 2.1, 4.2):
        partes.append((esfera(.27, coco, 20), Matrix.Translation(fin + Vector((.3 * math.cos(a - 1.2), .3 * math.sin(a - 1.2), -.22)))))
    return junta(partes)


def girasol(hora: str, semilla: int):
    """El girasol del 2D (260 px de tallo): doce pétalos, centro café con semillas, y dos hojas."""
    c = lambda q: q if hora == "dia" else _tono(q, hora) if hora == "noche" else _mezcla(q, "#F28A4B", .10)  # noqa: E731
    partes = [(tubo(bezier([(0, 0, -.1), (.10, 0, 1.2), (-.05, .05, 2.2), (0, 0, 2.95)], 12), .075, material(c("#5CB83C"), .6), 10), Matrix.Identity(4))]
    cab = Matrix.Translation((0, -.06, 3.0)) @ Matrix.Rotation(math.radians(76), 4, "X")
    pet = _hojita(.66, .31, "", material(c("#FFC93C"), .5, piel=.1), .10, False)
    pet2 = _hojita(.66, .31, "", material(c("#F7AE22"), .5, piel=.1), .06, False)
    for i in range(14):
        a = 2 * math.pi * i / 14
        partes.append((pet, cab @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.34, 0, .05)) @ Matrix.Rotation(-.25, 4, "Y")))
        partes.append((pet2, cab @ Matrix.Rotation(a + .22, 4, "Z") @ Matrix.Translation((.32, 0, .0)) @ Matrix.Rotation(-.05, 4, "Y")))
    partes.append((esfera(.45, material(c("#7A4B25"), .9, color2=_mezcla(c("#7A4B25"), INK, .4), grano=1.0, grano_tam=22), 30, None, .16), cab @ Matrix.Translation((0, 0, .06))))
    partes.append((esfera(.50, material(c("#4FA63E"), .7), 24, None, .14), cab @ Matrix.Translation((0, 0, -.08))))
    for s, z in ((1, .95), (-1, 1.45)):
        partes.append((_hojita(.95, .55, c("#5CB83C")), Matrix.Translation((.04, 0, z)) @ Euler((.3 * s, -.45 if s > 0 else .45, 0 if s > 0 else math.pi)).to_matrix().to_4x4()))
    return junta(partes)


def florecita(color: str, hora: str):
    c = lambda q: _tono(q, hora)  # noqa: E731
    partes = [(tubo(bezier([(0, 0, -.05), (.05, 0, .35), (0, 0, .78)], 8), .03, material(c("#4FA63E"), .6), 8), Matrix.Identity(4))]
    cab = Matrix.Translation((0, -.02, .82)) @ Matrix.Rotation(math.radians(58), 4, "X")
    p = esfera(.16, material(c(color), .5, piel=.1), 16, .13, .06)
    for i in range(5):
        a = 2 * math.pi * i / 5
        partes.append((p, cab @ Matrix.Translation((.185 * math.cos(a), .185 * math.sin(a), 0))))
    partes.append((esfera(.12, material(c("#FFD23F" if color != "#FFD166" else "#F08A2C"), .6), 16, None, .09), cab @ Matrix.Translation((0, 0, .04))))
    partes.append((_hojita(.32, .15, c("#5CC93C")), Matrix.Translation((0, 0, .22)) @ Euler((.4, -.5, 0)).to_matrix().to_4x4()))
    return junta(partes)


def calabaza(hora: str, semilla: int):
    c = _mezcla("#FF9436", "#3A3570", .34) if hora == "noche" else _tono("#FF9436", hora)
    v, n, m = [], 90, 24
    for i in range(n):
        a = 2 * math.pi * i / n
        g = abs(math.cos(a * 5)) ** .55
        for j in range(m):
            t = math.pi * j / (m - 1)
            r = (.60 + .19 * g) * math.sin(t) ** .8
            v.append((r * math.cos(a) + 1e-4, r * math.sin(a), .52 + .50 * math.cos(t) - .13 * math.exp(-(r / .22) ** 2) * (1 if t < 1.5 else -1)))
    partes = [(malla(v, [q[::-1] for q in rejilla(n, m, True)], material(c, .42, capa=.2, piel=.1, grad=(_mezcla(c, "#A33A10", .45), 0, .7))), Matrix.Identity(4))]
    partes.append((tubo(bezier([(0, 0, .85), (.0, 0, 1.1), (.20, 0, 1.24)], 10), [.11, .09, .08, .075, .07, .07, .07, .072, .078, .085], material(_tono("#6B8F3A", hora), .8, grano=.6), 10), Matrix.Identity(4)))
    return junta(partes)


def cristal(color: str, hora: str):
    """Racimo de tres cristales que brillan por dentro."""
    col = _mezcla(color, "#2B3483", .18) if hora == "noche" else color
    m = material(col, .12, capa=1.0, emite=.50, grad=(_mezcla(col, "#3B2A78", .55), 0, 1.5))
    partes = []
    for dx, dy, h, g, r in ((-.42, .05, 1.35, -19, .30), (.46, .08, 1.15, 21, .28), (0, 0, 2.1, 2, .38), (.20, -.34, .75, 14, .2), (-.24, -.30, .62, -16, .18)):
        v = [(r * .86 * math.cos(a), r * .86 * math.sin(a), -.1) for a in np.arange(6) * math.pi / 3]
        v += [(r * math.cos(a), r * math.sin(a), h * .70) for a in np.arange(6) * math.pi / 3] + [(r * .05, 0, h)]
        f = [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)]
        partes.append((malla(v, f, m, False), Matrix.Translation((dx, dy, 0)) @ Matrix.Rotation(math.radians(g), 4, "Y")))
    me = junta(partes)
    me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
    return me


def _hongo_malla(hora: str):
    g = vacio()
    objetos.hongo("hongo", _tono("#FF5A60", hora), g, 1.0)
    bpy.context.view_layer.update()
    me = junta([(o.data, o.matrix_world.copy()) for o in g.children])
    for o in list(g.children) + [g]:
        bpy.data.objects.remove(o)
    return me


def estrella_mar(hora: str):
    nu, v = 60, [(0, 0, .15)]
    for j in range(1, 8):
        u = j / 7
        for i in range(nu):
            a = 2 * math.pi * i / nu
            f = (1 + math.cos(5 * a)) / 2
            r = (.17 + .30 * f ** 1.5) * u
            v.append((r * math.cos(a), r * math.sin(a), .15 * math.sqrt(max(0, 1 - u ** 2)) * (.55 + .45 * f) + .0))
    f = [(0, 1 + i, 1 + (i + 1) % nu) for i in range(nu)] + [(1 + (j - 1) * nu + i, 1 + j * nu + i, 1 + j * nu + (i + 1) % nu, 1 + (j - 1) * nu + (i + 1) % nu) for j in range(1, 7) for i in range(nu)]
    return malla(v, f, material(_tono("#FF8F5A", hora), .6, grano=1.0, grano_tam=26, color2=_tono("#FFB98F", hora)))


def colinas(plano: dict, rnd) -> None:
    """Dos filas de lomas al fondo: cuanto más lejos, más del color del cielo."""
    lugar, hora = plano["lugar"], plano["hora"]
    c = (CIELO_NUBLADO if plano["nublado"] else CIELO)[hora][2]
    verde = {"huerto": "#6CC26A", "nieve": "#A9C6F0"}.get(lugar, PASTO[lugar][1])
    bruma = c if lugar != "nieve" or hora == "noche" else "#E6F1FF" if hora == "dia" else "#FFD9CF"
    for k, (y, alto, amp, lejos) in enumerate(((22, 4.9, 1.0, .34), (36, 7.6, 1.9, .60))):
        col = _mezcla(NIEVE_ATARDECER[2] if lugar == "nieve" and hora == "atardecer" else _tono(verde, hora), bruma, lejos)
        f0 = rnd.uniform(0, 6)
        cima = lambda x, f0=f0, k=k, alto=alto, amp=amp: alto + amp * math.sin(x / (4.6 + 2.2 * k) + f0) + .25 * math.sin(x * .7 + f0)  # noqa: E731
        an = 18 + 9 * k
        xs, us = np.linspace(-an, an, 90), np.linspace(0, 1, 16)
        v = [(x, y - 7 * (1 - u) ** 1.0, -1.2 + (cima(x) + 1.2) * math.sin(u * math.pi / 2)) for x in xs for u in us]
        m = material(col, 1.0, color2=_mezcla(col, _mezcla(c, "#FFF6B0", .5), .16), grano=.3, grano_tam=3, emite=.10 + .12 * k)
        pon(malla(v, rejilla(90, 16), m))
        hojas = _mezcla(col, INK, .15)
        mats = []
        if lugar == "nieve":
            t = _mezcla(_mezcla("#3C8A72" if hora == "atardecer" else _tono("#3C8A72", hora), c, lejos * .7), "#FFFFFF", .10)
            proto = junta([(revolucion([(.001, 2.2), (.28, 1.3), (.55, .0)], material(t, .9, grad=(t, 1.0, 1.05) if 0 else None), 1, 12), Matrix.Identity(4)),
                           (revolucion([(.001, 2.28), (.33, 1.30), (.40, 1.02), (.30, 1.06)], material(_mezcla(col, "#FFFFFF", .75), .9), 1, 12), Matrix.Identity(4))])
        else:
            proto = junta([(esfera(.62, material(hojas, 1.0, grano=.9, grano_tam=5, emite=.06), 16, None, .86), Matrix.Translation((0, 0, 1.15))),
                           (revolucion([(.07, .6), (.09, -.3)], material(_mezcla(hojas, INK, .2), 1.0), 1, 8), Matrix.Identity(4))])
        for x in np.arange(-an + 1, an, 1.5 + .7 * k):
            if rnd.random() < .72:
                u, x2 = rnd.uniform(.62, 1.0), x + rnd.uniform(-.5, .5)
                mats.append(matriz(x2, y - 7 * (1 - u), -1.2 + (cima(x2) + 1.2) * math.sin(u * math.pi / 2) - .05, rnd.uniform(.75, 1.25) * (1 + .45 * k), rnd.uniform(0, 6)))
        siembra(proto, np.array(mats))


# ---------------------------------------------------------------- agua

def _mat_agua(color, hondo, claro_, alfa=1.0, y0=0.0, y1=30.0):
    m = bpy.data.materials.new("agua")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = .10
    b.inputs["Specular IOR Level"].default_value = .6
    b.inputs["Alpha"].default_value = alfa
    co = _nodo(nt, "ShaderNodeTexCoord")
    sep = _nodo(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(co.outputs["Object"], sep.inputs[0])
    c = _mix(nt, sep.outputs[1], claro_, hondo, y0, y1)
    nt.links.new(c, b.inputs["Base Color"])
    nt.links.new(c, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = .22
    mp = _nodo(nt, "ShaderNodeMapping", name="corre")
    mp.inputs["Scale"].default_value = (1.0, 2.4, 1)
    r = _nodo(nt, "ShaderNodeTexNoise", noise_dimensions="4D", name="onda")
    r.inputs["Scale"].default_value, r.inputs["Detail"].default_value = 1.5, 2
    nt.links.new(co.outputs["Object"], mp.inputs[0])
    nt.links.new(mp.outputs[0], r.inputs["Vector"])
    _relieve(nt, r.outputs[0], b, .35)
    return m


def estanque(plano: dict) -> list:
    e, hora = plano["estanque"], plano["hora"]
    agua = _tono("#62CDF5", hora)
    m = _mat_agua(agua, _mezcla(agua, "#FFFFFF", .25), _mezcla(agua, "#2A78B8", .25), .50, e["y"] - e["ry"], e["y"] + e["ry"])
    o = pon(disco(m, 72), None, (0, 0, -.13))
    o.data.transform(Matrix.Translation((e["x"], e["y"], 0)) @ Matrix.Diagonal((e["rx"] * 1.06, e["ry"] * 1.06, 1, 1)))
    o.visible_shadow = False
    # piedritas de la orilla
    rnd = random.Random(4)
    mp = material(_tono("#B9B4C4", hora), .85, tinte_objeto=0, color2=_tono("#8F92AC", hora), grano=.5, grano_tam=5)
    ms = []
    n = 46
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-.05, .05)
        x, y = e["x"] + e["rx"] * 1.03 * math.cos(a), e["y"] + e["ry"] * 1.03 * math.sin(a)
        s = rnd.uniform(.17, .30)
        q = matriz(x, y, -.05, 1, rnd.uniform(0, 6)) @ np.diag([s * 1.25, s, s * .7, 1])
        ms.append(q)
    siembra(esfera(1, mp, 14), np.array(ms))
    flotan = []
    if e["lirios"]:
        for dx, dy, r in ((-.42, .10, .62), (.48, -.16, .54)):
            g = vacio(None, (e["x"] + dx * e["rx"], e["y"] + dy * e["ry"], -.10))
            a = np.linspace(.22, 2 * math.pi - .22, 34)
            v = [(0, 0, .0)] + [(r * math.cos(t), r * math.sin(t), .03 + .02 * math.sin(t * 6)) for t in a]
            k = pon(malla(v, [(0, i, i + 1) for i in range(1, 34)], material(_tono("#4FB93A", hora), .5, color2=_tono("#7ED957", hora))), g)
            k.modifiers.new("g", "SOLIDIFY").thickness = .04
            flotan.append(g)
        fl = flotan[0]
        pet = _hojita(.34, .17, "", material(_tono("#FFB7D5", hora), .5, piel=.15), .25, False)
        for capa, (n, inc) in enumerate(((8, -.55), (6, -1.05))):
            for i in range(n):
                pon(pet, fl, (.05, 0, .06), (0, inc, 2 * math.pi * i / n + capa * .3))
        pon(esfera(.07, material("#FFD23F", .6)), fl, (.05, 0, .16))
    return [m, flotan]


def mar(plano: dict) -> dict:
    hora = plano["hora"]
    c = _tono("#2FB4E4", hora)
    m = _mat_agua(c, _mezcla(c, INK, .10), _mezcla(c, "#C9FFF6", .55 if hora != "noche" else .25), 1.0, 5, 34)
    xs, ys = np.linspace(-46, 46, 60), np.concatenate([np.linspace(4.4, 14, 50), np.linspace(15, 140, 40)])
    me = malla([(x, y, -.25) for x in xs for y in ys], rejilla(60, 90), m)
    pon(me)
    esp = material(_tono("#FFFFFF", hora) if hora != "noche" else "#B9C8F0", .8, emite=.25)
    espumas = []
    for k in range(3):
        v = [(x, 0, 0) for x in np.linspace(-14, 14, 121) for _ in range(6)]
        q = malla(v, rejilla(121, 6), esp)
        pon(q)
        espumas.append(q)
    isla = _mezcla(_tono("#5CB86A", hora), CIELO[hora][2] if not plano["nublado"] else CIELO_NUBLADO[hora][2], .45)
    mi = material(isla, 1.0, grano=.3, emite=.1)
    o = pon(une([(-9, 0, .0, 2.6), (-6, 0, .3, 3.0), (-3.2, 0, -.2, 2.2), (-11.5, 0, -.3, 1.7)], mi, .25, 6), None, (-6, 75, -.4), esc=(1.3, 1, 1.25))
    o.visible_shadow = False
    return {"agua": m, "espumas": espumas, "mar": me, "xs": xs, "ys": ys}


def mueve_mar(q: dict, t: float, n: int) -> None:
    from .base import pon_pos
    X, Y = np.meshgrid(q["xs"], q["ys"], indexing="ij")
    amp = np.clip((Y - 4.4) / 6, 0, 1)
    Z = -.25 + amp * (.13 * np.sin(Y * 1.15 + t * 1.5 + X * .12) + .06 * np.sin(Y * 2.3 - X * .5 + t * 2.1))
    pon_pos(q["mar"], np.stack([X, Y, Z], -1).reshape(-1, 3))
    x = np.linspace(-14, 14, 121)
    for k, me in enumerate(q["espumas"]):
        va = math.sin(2 * math.pi * t / 5.5 + n + k * 1.3)
        y = 4.75 + 1.9 * k + .42 * va * (1 if k == 0 else .6) + .16 * np.sin(x * 1.3 + k * 2) + .10 * np.sin(x * 2.9 + k + t * .6)
        an, al = (.34 - .05 * k) * (1 + .15 * np.sin(x * 4.1 + k)), .11 + .05 * k
        u = np.linspace(-1, 1, 6)
        pts = np.stack([np.repeat(x, 6), (y[:, None] + an[:, None] * u[None]).ravel(), (-.24 + .0 * k + al * np.sqrt(1 - u ** 2)[None] * np.ones_like(y)[:, None] + .06 * (k > 0)).ravel()], 1)
        pon_pos(me, pts)


# ---------------------------------------------------------------- cueva

def cueva(plano: dict, rnd) -> None:
    c = "#8069B4" if plano["hora"] != "noche" else "#64539A"
    roca = lambda k: _mezcla(c, "#2A2147", k)  # noqa: E731
    # pared del fondo, curva, con relieve de roca
    nu, nv, v = 110, 90, []
    for i in range(nu):
        a = math.radians(-100 + 200 * i / (nu - 1))
        for j in range(nv):
            z = -1 + 27 * j / (nv - 1)
            r = 13.0 + 1.6 * noise.noise((a * 2.2, z * .22, 5)) + .7 * noise.noise((a * 6, z * .6, 1)) - .05 * max(0, z - 9) ** 1.65
            v.append((r * math.sin(a) * 1.05, r * math.cos(a) * 1.0 + .5, z))
    pon(malla(v, rejilla(nu, nv), material(roca(.12), .9, color2=roca(.45), grano=.9, grano_tam=1.6, emite=.22)))
    m1, m2 = material(roca(.15), .85, grano=.8, grano_tam=2.2, color2=roca(.4), emite=.2), material(roca(.35), .9, grano=.8, grano_tam=2.2, emite=.15)

    def pico(al, r, mat, sem):
        q = random.Random(sem)
        n, w = 26, []
        for i in range(n):
            a = 2 * math.pi * i / n
            for j in range(14):
                u = j / 13
                rr = r * (u ** 1.15) * (1 + .13 * math.sin(a * 3 + sem) + .06 * math.sin(a * 7 + u * 5)) * (1 + .10 * math.sin(u * 16 + sem)) + .03
                w.append((rr * math.cos(a) + .12 * math.sin(u * 3 + sem), rr * math.sin(a), al * (1 - u)))
        del q
        return malla(w, [f[::-1] for f in rejilla(n, 14, True)], mat)

    for i in range(15):                                   # estalactitas
        x, y = -8.5 + i * 1.22 + rnd.uniform(-.4, .4), rnd.uniform(4, 9.5)
        al = rnd.uniform(3.4, 7.0)
        o = pon(pico(al, al * .24, m1 if i % 2 else m2, i), None, (x, y, 20.5 + rnd.uniform(-.4, 1.2)))
        o.scale = (1, 1, -1)
    for i in range(9):                                    # estalagmitas a los lados
        lado = -1 if i % 2 else 1
        x = lado * rnd.uniform(5.2, 9)
        al = rnd.uniform(1.8, 4.4)
        pon(pico(al, al * .32, m1, 30 + i), None, (x, rnd.uniform(5.5, 10), -.2))
    for i, (x, y, s) in enumerate(((-5.4, 3.6, 1.35), (-3.2, 7.6, .95), (4.0, 7.4, 1.0), (5.7, 3.4, 1.45), (.6, 10.2, .85), (-7.0, 8.8, 1.3), (7.4, 8.6, 1.3))):
        col = CRISTALES[(i * 3 + plano["semilla"]) % 4]
        pon(cristal(col, plano["hora"]), None, (x, y, -.1), (0, 0, rnd.uniform(0, 1)), s)
        l = bpy.data.lights.new("c", "POINT")
        l.energy, l.color, l.shadow_soft_size = 170 * s, lineal(_mezcla(col, "#FFFFFF", .1)), .8
        o = pon(l, None, (x, y - 1.3, 2.0 * s))
        o.visible_camera = False
    piedras = []
    for _ in range(26):
        x, y = rnd.uniform(-7, 7), rnd.uniform(-11, 9)
        if _libre(plano, x, y, .5):
            s = rnd.uniform(.12, .38)
            piedras.append(matriz(x, y, -.02, 1, rnd.uniform(0, 6)) @ np.diag([s * 1.5, s, s * .55, 1]))
    if piedras:
        siembra(esfera(1, m1, 14), np.array(piedras))


# ---------------------------------------------------------------- todo junto

def armar(plano: dict, cam) -> dict:
    lugar, hora = plano["lugar"], plano["hora"]
    rnd = random.Random(plano["semilla"])
    plano["_ocupado"] = ocupado(plano)
    cielo(plano, cam)
    luces(plano)
    vivo = {"cielo": astros(plano, cam)}
    vivo["sol"] = vivo["cielo"][1 if hora == "noche" else 0][0] if plano["astro"] else None
    suelo(plano)
    z = lambda x, y: altura(x, y, plano)  # noqa: E731
    casa = any(o["modo"] == "casita" for o in plano["objetos"])
    if lugar == "cueva":
        cueva(plano, rnd)
    elif lugar == "playa":
        vivo["mar"] = mar(plano)
        pon(palmera(hora, 1, 1), None, (-6.3, 2.2, z(-6.3, 2.2) - .1), esc=1.25)
        pon(palmera(hora, -1, 2), None, (6.9, 2.6, z(6.9, 2.6) - .1), esc=1.08)
    else:
        colinas(plano, rnd)
    if lugar == "nieve":
        for i, (x, y, s) in enumerate(((-6.2, 4.2, 1.15), (6.3, 4.6, 1.25), (-3.9, 9.5, .95), (4.4, 10, .92), (-8.8, 9, 1.35), (9.3, 9.2, 1.3), (.5, 14, .9))):
            pon(pino(hora, i), None, (x, y, z(x, y) - .1), (0, 0, i * 1.1), s)
    elif lugar == "girasoles":
        proto = girasol(hora, 1)
        ms = []
        for fila, (y, n) in enumerate(((3.6, 9), (5.6, 10), (8.0, 12), (11, 14), (14.5, 17))):
            for i in range(n):
                an = 6.4 + y * .30
                x = -an + 2 * an * (i + .5 * (fila % 2)) / (n - .5) + rnd.uniform(-.25, .25)
                if _libre(plano, x, y, .6):
                    ms.append(matriz(x, y, z(x, y), rnd.uniform(1.05, 1.35), rnd.uniform(-.35, .35)))
        siembra(proto, np.array(ms))
    elif lugar not in ("playa", "cueva"):
        color = COPA.get(lugar, "#4CB860")
        sitios = [(-6.4, 5.0, 1.15), (6.9, 5.6, 1.22)]
        if lugar == "bosque":
            sitios += [(-3.8, 9.5, 1.1), (3.9, 10, 1.05), (-8.6, 10, 1.4), (8.9, 10.5, 1.4), (.2, 15, 1.25), (-5.5, 15, 1.3), (5.9, 15.5, 1.35)]
        elif lugar != "colina":
            sitios += [(-9.6, 11.5, 1.2), (9.9, 12.0, 1.2)]
        a = [arbol(hora, color, 11 + i) for i in range(3 if lugar == "bosque" else 2)]
        for i, (x, y, s) in enumerate(sitios):
            if casa and abs(x) < 5 and y < 11:
                continue
            pon(a[i % len(a)], None, (x + rnd.uniform(-.3, .3), y, z(x, y) - .05), (0, 0, i * 1.9), s)
    if lugar not in SIN_PASTO:
        pasto(plano, rnd)
        tono = _mezcla(PASTO[lugar][1] if lugar != "huerto" else "#5DB45C", "#2E8B57", .35)
        b = [arbusto(hora, tono, i) for i in range(2)]
        for i, (x, y) in enumerate(((-4.6, 6.2), (1.0, 8.4), (4.7, 6.8), (-1.9, 10.5), (7.6, 8.8), (-8, 8))):
            x += rnd.uniform(-.5, .5)
            if _libre(plano, x, y, 1.2):
                pon(b[i % 2], None, (x, y, z(x, y) - .08), (0, 0, rnd.uniform(-.5, .5)), rnd.uniform(1.0, 1.4))
    # adornos del suelo, lejos de los pies y de lo que nombra la voz
    que = {"huerto": ("calabaza", 7, .95), "bosque": ("hongo", 7, .75), "playa": ("estrella", 7, 1.0), "cueva": ("cristal", 4, .42), "nieve": None, "girasoles": None}.get(lugar, ("flor", 30, 1.0))
    evita = {o["nombre"] for o in plano["objetos"]}
    if que and not (que[0] == "flor" and evita & {"flor", "flor_cerrada", "flor_marchita"}) and que[0] not in evita:
        puestos = []
        protos = {"calabaza": lambda: [calabaza(hora, 1)], "hongo": lambda: [_hongo_malla(hora)], "estrella": lambda: [estrella_mar(hora)],
                  "cristal": lambda: [cristal(c, hora) for c in CRISTALES], "flor": lambda: [florecita(c, hora) for c in ("#FF8FA3", "#FFD166", "#C77DFF", "#FFFFFF", "#4CC9F0")]}[que[0]]()
        ms = [[] for _ in protos]
        sep = {"flor": .9, "estrella": 1.6}.get(que[0], 2.3)
        alto = {"flor": 1.05, "calabaza": 1.3, "hongo": 1.0, "cristal": .95, "estrella": .2}[que[0]]
        for _ in range(900):
            if len(puestos) >= que[1]:
                break
            atras = rnd.random() < (.5 if que[0] in ("flor", "calabaza", "hongo") else .0)
            y = rnd.uniform(2.6, 7) if atras else rnd.uniform(-8.6, -2.6)
            x = rnd.uniform(-1, 1) * (5.9 + (y if y > 0 else y * .55))
            if _libre(plano, x, y, .75 if que[0] != "flor" else .45) and not _tapa(plano, x, y, alto, .5) and all(math.hypot(x - a, y - b) > sep for a, b in puestos):
                puestos.append((x, y))
                i = rnd.randrange(len(protos))
                ms[i].append(matriz(x, y, z(x, y) - .02, que[2] * rnd.uniform(.8, 1.15), rnd.uniform(-.6, .6) if que[0] != "estrella" else rnd.uniform(0, 6)))
        for p, q in zip(protos, ms):
            if q:
                siembra(p, np.array(q))
    if lugar == "nieve":
        ms = []
        for _ in range(11):
            x, y = rnd.uniform(-6, 6), rnd.choice([rnd.uniform(-9, -3), rnd.uniform(3, 8)])
            if _libre(plano, x, y, .9):
                s = rnd.uniform(.6, 1.2)
                ms.append(matriz(x, y, -.05, 1, rnd.uniform(0, 3)) @ np.diag([s * 1.3, s, s * .26, 1]))
        n = NIEVE_ATARDECER[0] if hora == "atardecer" else _tono("#FFFFFF", hora)
        if ms:
            siembra(esfera(1, material(n, .7, grano=.25, grano_tam=5), 24), np.array(ms))
    if plano.get("estanque"):
        vivo["estanque"] = estanque(plano)
    vivo["clima"] = Clima(plano)
    return vivo


def mover(vivo: dict, plano: dict, f: int, cam) -> None:
    t = f / plano["fps"]
    for q, v in vivo["cielo"]:
        q.posar(plano, f, cam, (plano["n"] * 6 + t) * v)
    if "mar" in vivo:
        mueve_mar(vivo["mar"], t, plano["n"])
        vivo["mar"]["agua"].node_tree.nodes["onda"].inputs["W"].default_value = t * .5
    if "estanque" in vivo:
        m, flotan = vivo["estanque"]
        m.node_tree.nodes["onda"].inputs["W"].default_value = t * .45
        for i, g in enumerate(flotan):
            g.location.z = -.10 + .015 * math.sin(2 * math.pi * t / 2.3 + i * 2)
            g.rotation_euler = (.02 * math.sin(t * 1.3 + i), .02 * math.cos(t * 1.1 + i), .1 * math.sin(t * .4 + i))
    vivo["clima"].mover(t)


# ---------------------------------------------------------------- clima

class Clima:
    """Nieve, lluvia, hojas, burbujas y luciérnagas. Todo pasa por detrás de las caras: nada cruza por delante."""

    def __init__(self, plano: dict):
        self.clase, self.p, self.cosas = plano["clima"], plano, []
        rnd = random.Random(plano["semilla"] + plano["n"] * 13)
        k = self.clase
        n = {"lluvia": 150, "nieve": 130, "hojas": 18, "luciernagas": 24, "burbujas": 18}.get(k, 0)
        if not n:
            return
        if k == "lluvia":
            pz = [tubo([(0, 0, -.28), (.0, 0, .28)], [.016, .008], material("#CFE8FF", .1, alfa=.55, emite=.35), 6)]
        elif k == "nieve":
            pz = [esfera(.10, material("#FFFFFF", .7, emite=.45), 12)]
        elif k == "hojas":
            pz = [_hojita(.62, .34, c) for c in ("#FF9F43", "#E4573D", "#FFC93C", "#C98544")]
        elif k == "burbujas":
            pz = [_burbuja()]
        else:
            pz = [esfera(.055, material("#FFF6B8", .5, emite=3.0), 12)]
        for i in range(n):
            # la profundidad: detrás del elenco (1.6 en adelante); en la nieve y la lluvia, hasta los árboles
            y = rnd.uniform(1.7, 9) if k != "burbujas" else rnd.uniform(1.6, 4)
            an = 6.2 * (1 + y / 24)
            o = pon(pz[i % len(pz)])
            q = {"o": o, "x": rnd.uniform(-an, an), "y": y, "z": rnd.uniform(0, 19), "v": rnd.uniform(.75, 1.25), "f": rnd.uniform(0, 6.28), "s": rnd.uniform(.7, 1.25)}
            if k == "luciernagas":
                q["z"] = rnd.uniform(.9, 9)
                q["halo"] = solo_camara(pon(disco(_HALO.setdefault("h", _brillo_plano("#FFE97A", .75, 2.4)), 24), o, (0, 0, 0), (math.pi / 2, 0, 0), .42))
            if k in ("nieve", "lluvia", "luciernagas", "burbujas"):
                solo_camara(o)
            o.scale = (q["s"],) * 3
            self.cosas.append(q)

    def mover(self, t: float) -> None:
        k, alto = self.clase, 20.0
        for i, q in enumerate(self.cosas):
            o, v, f = q["o"], q["v"], q["f"]
            if k == "lluvia":
                o.location = (q["x"] - .0, q["y"], alto - ((alto - q["z"]) + t * 17 * v) % alto)
            elif k == "nieve":
                o.location = (q["x"] + .35 * math.sin(t * 1.3 * v + f), q["y"], alto - ((alto - q["z"]) + t * 1.7 * v) % alto)
            elif k == "hojas":
                o.location = (q["x"] + .8 * math.sin(t * 1.1 * v + f), q["y"], alto - ((alto - q["z"]) + t * 1.25 * v) % alto)
                o.rotation_euler = (t * 1.6 * v + f, .8 * math.sin(t * 1.2 * v + f), t * .9 * v + f)
            elif k == "burbujas":
                o.location = (q["x"] + .35 * math.sin(t * 1.5 * v + f), q["y"], (q["z"] + t * 1.5 * v) % alto)
                o.scale = (q["s"] * (1 + .03 * math.sin(t * 5 + f)), q["s"], q["s"] * (1 - .03 * math.sin(t * 5 + f)))
            else:
                o.location = (q["x"] + .6 * math.sin(t * .7 * v + f), q["y"], q["z"] + .45 * math.sin(t * .95 * v + f * 2))
                b = .30 + .70 * max(0.0, math.sin(t * 1.7 * v + f)) ** 1.3
                o.scale = (q["s"] * b,) * 3


_HALO: dict = {}


def _burbuja():
    m = bpy.data.materials.new("burbuja")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    lw = _nodo(nt, "ShaderNodeLayerWeight")
    lw.inputs[0].default_value = .25
    e = _nodo(nt, "ShaderNodeEmission")
    e.inputs[0].default_value = (*lineal("#F2FBFF"), 1)
    t, mx, s = _nodo(nt, "ShaderNodeBsdfTransparent"), _nodo(nt, "ShaderNodeMixShader"), _nodo(nt, "ShaderNodeOutputMaterial")
    r = _nodo(nt, "ShaderNodeMapRange")
    r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .0, .9, .06, .95
    nt.links.new(lw.outputs["Facing"], r.inputs[0])
    nt.links.new(r.outputs[0], mx.inputs[0])
    nt.links.new(t.outputs[0], mx.inputs[1])
    nt.links.new(e.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], s.inputs[0])
    b = material("#FFFFFF", .3, emite=1.2)
    return junta([(esfera(.26, m, 28), Matrix.Identity(4)), (esfera(.045, b, 12, .02, .035), Matrix.Translation((-.10, -.215, .11)))])


def olvida() -> None:
    _HALO.clear()


__all__ = ["armar", "mover", "olvida", "altura"]
