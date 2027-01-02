"""La alberca del laboratorio 3D (ver sports/lab3d.py): agua con fondo de verdad, corcheras de discos y las tomas de abajo.

Crítica del 28 dic (guion 122): la voz hablaba de tres metros de hondo y los nadadores iban acostados encima de un piso
pintado, con las piernas al aire; las cinco escenas eran la misma toma. Aquí la alberca tiene su piso de losetas a la
profundidad que dice la voz, la cámara baja al agua cuando se habla del fondo, y desde arriba se ve la línea del carril que
termina en T (`vista: fondo`). Todo lo que pasa hacia atrás cuelga del mundo que se mueve (escena3d._mundo_movil).
"""
from __future__ import annotations

import math
import random

import bmesh
import bpy
from mathutils import Vector

import sports.personaje3d as P
from sports import futbol_lab3d as F
from sports import sets_lab3d as S

E = None                                 # el módulo escena3d que corre (lo pone escena_lab3d)
METRO = 2.4                              # unidades del mundo por metro (el mismo de futbol_lab3d)
AGUA = 0.34                              # la superficie (escena3d.Z_AGUA)
HONDO = 3.0                              # metros, si la voz no dice otra cosa
AZUL = (0.012, 0.20, 0.42)               # hacia dónde se pierde lo lejano debajo del agua


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _entra(que, campo: str, fuera, dentro, desde: int) -> None:
    """Un valor que cambia de golpe cuando la cámara se mete al agua (en el cuadro `desde`; 0: toda la escena va dentro)."""
    setattr(que, campo, dentro)
    if desde:
        for f, v in ((desde - 1, fuera), (desde, dentro)):
            setattr(que, campo, v)
            que.keyframe_insert(campo, frame=f)


# ---------------------------------------------------------------- materiales

def en_el_agua(m, k: float, desde: int = 0) -> None:
    """Debajo del agua lo lejano se va perdiendo en azul: el material se mezcla con el color del agua según la distancia."""
    nt = m.node_tree
    sale = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if m.get("en_agua") or sale is None or not sale.inputs["Surface"].links:
        return
    m["en_agua"] = 1
    antes = sale.inputs["Surface"].links[0].from_socket
    cam, mul, exp, resta, emi, mez, rayo, solo = (nt.nodes.new(f"ShaderNode{t}") for t in (
        "CameraData", "Math", "Math", "Math", "Emission", "MixShader", "LightPath", "Math"))
    mul.operation, exp.operation, resta.operation, solo.operation = "MULTIPLY", "EXPONENT", "SUBTRACT", "MULTIPLY"
    mul.inputs[1].default_value, resta.inputs[0].default_value = -k, 1.0
    _entra(mul.inputs[1], "default_value", 0.0, -k, desde)
    emi.inputs["Color"].default_value = (*AZUL, 1)
    nt.links.new(cam.outputs["View Distance"], mul.inputs[0])
    nt.links.new(mul.outputs[0], exp.inputs[0])
    nt.links.new(exp.outputs[0], resta.inputs[1])
    nt.links.new(resta.outputs[0], solo.inputs[0])
    nt.links.new(rayo.outputs["Is Camera Ray"], solo.inputs[1])
    nt.links.new(solo.outputs[0], mez.inputs["Fac"])
    nt.links.new(antes, mez.inputs[1])
    nt.links.new(emi.outputs[0], mez.inputs[2])
    nt.links.new(mez.outputs[0], sale.inputs["Surface"])


def _losetas(nombre: str, claro: tuple, junta: tuple, lado: float, mundo, caustica: float = 0.0, plano: str = "xy"):
    """Losetas cuadradas de `lado` unidades, pegadas al mundo; con `caustica`, la red de luz que baila en el fondo."""
    m = E.material(nombre, claro, 0.35)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    co, mp, lad = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexBrick")
    co.object = mundo
    if plano == "xz":
        mp.inputs["Rotation"].default_value = (math.radians(-90), 0, 0)
    mp.inputs["Scale"].default_value = (1 / lado,) * 3
    lad.offset, lad.squash = 0.0, 1.0
    for n, v in (("Scale", 1.0), ("Mortar Size", 0.03), ("Mortar Smooth", 0.2), ("Brick Width", 1.0), ("Row Height", 1.0), ("Bias", 0.0)):
        lad.inputs[n].default_value = v
    lad.inputs["Color1"].default_value, lad.inputs["Color2"].default_value = (*claro, 1), (*(c * 0.93 for c in claro), 1)
    lad.inputs["Mortar"].default_value = (*junta, 1)
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], lad.inputs["Vector"])
    nt.links.new(lad.outputs["Color"], b.inputs["Base Color"])
    if caustica:
        vor, ram, dis, mez = (nt.nodes.new(f"ShaderNode{t}") for t in ("TexVoronoi", "MapRange", "TexNoise", "VectorMath"))
        vor.voronoi_dimensions, vor.feature = "4D", "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 0.85
        dis.inputs["Scale"].default_value = 0.9
        mez.operation = "MULTIPLY_ADD"
        mez.inputs[1].default_value = (0.9, 0.9, 0.9)
        nt.links.new(co.outputs["Object"], dis.inputs["Vector"])
        nt.links.new(dis.outputs["Color"], mez.inputs[0])
        nt.links.new(co.outputs["Object"], mez.inputs[2])
        nt.links.new(mez.outputs[0], vor.inputs["Vector"])
        for f in (1, 400):
            vor.inputs["W"].default_value = f * 0.035
            vor.inputs["W"].keyframe_insert("default_value", frame=f)
        nt.links.new(vor.outputs["Distance"], ram.inputs["Value"])
        ram.interpolation_type = "SMOOTHERSTEP"
        for n, v in (("From Min", 0.0), ("From Max", 0.17), ("To Min", caustica), ("To Max", 0.0)):
            ram.inputs[n].default_value = v
        b.inputs["Emission Color"].default_value = (0.55, 0.95, 1.0, 1)
        nt.links.new(ram.outputs["Result"], b.inputs["Emission Strength"])
    return m


def _olas(m, mundo, fuerza: float) -> tuple:
    """Relieve de olas chicas en el material; regresa (árbol, ruido)."""
    nt = m.node_tree
    co, mp, ruido, rel = (nt.nodes.new(f"ShaderNode{t}") for t in ("TexCoord", "Mapping", "TexNoise", "Bump"))
    co.object = mundo
    mp.inputs["Scale"].default_value = (1.0, 2.2, 1.0)
    ruido.noise_dimensions = "4D"
    ruido.inputs["Scale"].default_value, ruido.inputs["Detail"].default_value = 1.3, 2.5
    for f in (1, 400):
        ruido.inputs["W"].default_value = f * 0.02
        ruido.inputs["W"].keyframe_insert("default_value", frame=f)
    rel.inputs["Strength"].default_value = fuerza
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ruido.inputs["Vector"])
    nt.links.new(ruido.outputs["Fac"], rel.inputs["Height"])
    nt.links.new(rel.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    return nt, ruido


# ---------------------------------------------------------------- la alberca

def _corchera(y: float, x0: float, x1: float, mundo, fps: int, frames: int):
    """Una línea de discos con su cable: rojos y amarillos por tramos. Los discos giran con el agua."""
    paso, r, g, n = 0.21, 0.155, 0.065, 14
    verts, caras, mats = [], [], []
    for k in range(int((x1 - x0) / paso)):
        x, i = x0 + k * paso, len(verts)
        for dx in (-g, g):
            for j in range(n):
                a = 2 * math.pi * j / n
                rr = r * (0.80 if j % 7 == 0 else 1.0)          # la muesca deja ver que gira
                verts.append((x + dx, rr * math.cos(a), rr * math.sin(a)))
        caras += [tuple(range(i, i + n)), tuple(reversed(range(i + n, i + 2 * n)))] + [(i + j, i + n + j, i + n + (j + 1) % n, i + (j + 1) % n) for j in range(n)]
        mats += [(k // 9) % 2] * (n + 2)
    m = bpy.data.meshes.new("corchera")
    m.from_pydata(verts, [], caras)
    m.materials.append(E.material("lab_corchera_r", (0.72, 0.03, 0.03), 0.35))
    m.materials.append(E.material("lab_corchera_a", (0.95, 0.62, 0.03), 0.35))
    m.polygons.foreach_set("material_index", mats)
    o = bpy.data.objects.new("corchera", m)
    bpy.context.collection.objects.link(o)
    o.location, o.parent, o["sin_choque"] = (0, y, AGUA + 0.02), mundo, 1
    for f in range(1, frames + 1, 4):
        t = (f - 1) / fps
        o.rotation_euler.x = 2.4 * t + 0.5 * math.sin(2.1 * t + y)
        o.location.z = AGUA + 0.02 + 0.02 * math.sin(2.6 * t + y)
        o.keyframe_insert("rotation_euler", frame=f)
        o.keyframe_insert("location", frame=f)
    return o


def _plano(nombre: str, pos, medidas, mat, mundo=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=pos, rotation=rot)
    o = S._pon(bpy.context.object, nombre, mat)
    o.scale = (*medidas, 1)
    o.parent = mundo
    return o


def _alberca(hondo: float, abajo: bool, avance: float, frames: int, fps: int, x_pared: float | None) -> None:
    """Cambia el piso pintado de escena3d por una alberca de `hondo` metros. `abajo`: la cámara va dentro del agua."""
    mundo = bpy.data.objects["mundo"]
    for o in bpy.data.objects:
        if o.name.startswith(("pista", "Cylinder", "Cone")) or o.type == "MESH" and any(m and m.name.startswith(("agua", "palo", "tela", "pista")) for m in o.data.materials):
            o.hide_render = o.hide_viewport = True               # el piso pintado y los banderines, que en una alberca no hay
    y0, y1 = E.CARRILES[0] - 3.3, E.CARRILES[-1] + 3.3
    medio, ancho, z = (y0 + y1) / 2, y1 - y0, AGUA - hondo * METRO
    x0, x1 = -30.0, (x_pared if x_pared is not None else avance + 40.0)
    largo, cx = x1 - x0, (x0 + x1) / 2
    piso = _losetas("lab_fondo", (0.13, 0.47, 0.66), (0.05, 0.27, 0.45), 0.6, mundo, 0.62 if abajo else 0.4)
    muro = _losetas("lab_muro", (0.13, 0.46, 0.66), (0.05, 0.27, 0.45), 0.6, mundo, 0.35 if abajo else 0.0, "xz")
    raya = E.material("lab_raya", (0.012, 0.03, 0.09), 0.4)
    _plano("fondo_alberca", (cx, medio, z), (largo, ancho), piso, mundo)
    _plano("muro_alberca", (cx, y1, (z + AGUA + 0.4) / 2), (largo, AGUA + 0.4 - z), muro, mundo, (math.radians(90), 0, 0))
    if not abajo:
        _plano("muro_alberca", (cx, y0, (z + AGUA + 0.4) / 2), (largo, AGUA + 0.4 - z), muro, mundo, (math.radians(90), 0, 0))
    losa = _losetas("lab_orilla", (0.62, 0.66, 0.70), (0.42, 0.46, 0.5), 1.1, mundo)
    for ya, yb in ((y1, y1 + 5.0), (y0 - 6.0, y0)):
        _plano("orilla", (cx, (ya + yb) / 2, AGUA + 0.4), (largo + 30, yb - ya), losa, mundo)
    if x_pared is not None:                                      # la pared de la vuelta, con su orilla
        _plano("pared_vuelta", (x1, medio, (z + AGUA + 0.4) / 2), (AGUA + 0.4 - z, ancho), muro, mundo, (0, math.radians(-90), 0))
        _plano("orilla", (x1 + 6, medio, AGUA + 0.4), (12, ancho), losa, mundo)
    for y in E.CARRILES:                                         # la línea de cada carril; a dos metros de la pared termina en T
        fin = x1 - 2.0 * METRO * 0.6 if x_pared is not None else x1
        _plano("linea_carril", ((x0 + fin) / 2, y, z + 0.012), (fin - x0, 0.34), raya, mundo)
        if x_pared is not None:
            _plano("linea_t", (fin, y, z + 0.014), (0.34, 1.25), raya, mundo)
    for y in (E.CARRILES[0] - 1.1, E.CARRILES[0] + 1.1, E.CARRILES[1] + 1.1, E.CARRILES[2] + 1.1):
        if not (abajo and y < E.CARRILES[0]):                    # la de enfrente taparía al nadador
            _corchera(y, -14.0, min(x1, avance + 14.0), mundo, fps, frames)
    # la superficie
    m = E.material("agua", (0.02, 0.30, 0.52), 0.06)
    nt, ruido = _olas(m, mundo, 0.35 if abajo else 0.28)
    b = nt.nodes["Principled BSDF"]
    if abajo:                                                    # desde abajo es un techo de luz que tiembla
        b.inputs["Alpha"].default_value = 1.0
        ram = nt.nodes.new("ShaderNodeMapRange")
        ram.interpolation_type = "SMOOTHSTEP"
        for n, v in (("From Min", 0.47), ("From Max", 0.64), ("To Min", 0.12), ("To Max", 1.5)):
            ram.inputs[n].default_value = v
        nt.links.new(ruido.outputs["Fac"], ram.inputs["Value"])
        nt.links.new(ram.outputs["Result"], b.inputs["Emission Strength"])
        b.inputs["Emission Color"].default_value = (0.22, 0.72, 0.92, 1)
    else:
        b.inputs["Alpha"].default_value = 0.42
    o = _plano("agua", (cx - avance / 2, medio, AGUA), (largo + avance, ancho), m)
    if abajo:                                                    # el techo de agua llega hasta detrás de la cámara
        o.location.y, o.scale.y = medio - 7.0, ancho + 14.0
    if x_pared is not None:
        o.parent, o.location.x = mundo, cx
    o.visible_shadow = False
    _cabeceras()


ALTO_ARRIBA = 80.0                   # lo que sigue la pared de la nave arriba de la tribuna


def _cabeceras() -> None:
    """La tribuna de la carrera es una tira de un solo lado (escena3d._mundo_movil) y encima de ella no hay nada: la toma que
    mira a lo largo de la alberca («discos») veía el vacío donde la tira se acaba y, al subir, arriba de ella (control de
    toda la cola del 28 dic: HUECO_EN_EL_CIELO en las dos escenas de los carriles que flotan). La misma tribuna da la vuelta
    por las dos cabeceras, como en una alberca de verdad, y las tres siguen hacia arriba con el color de su última fila
    (igual que el cielo del estadio: tenis_lab3d._cielo). Todo cuelga del mundo: la esquina no se despega al avanzar."""
    tira = bpy.data.objects.get("gradas")
    if tira is None or tira.hide_render or not tira.data.materials or bpy.data.objects.get("gradas_cabecera") is not None:
        return
    largo, alto = tira.scale.x, tira.scale.y
    lados = [tira]
    for lado in (-1, 1):
        o = tira.copy()                                          # la misma malla con el mismo dibujo
        for c in tira.users_collection:
            c.objects.link(o)
        o.name = "gradas_cabecera"
        o.location = (tira.location.x + lado * largo / 2, tira.location.y - largo / 2, tira.location.z)
        o.rotation_euler = (tira.rotation_euler.x, 0.0, math.radians(90))
        lados.append(o)
    mat = tira.data.materials[0].copy()
    mat.name = "gradas_cielo"                                    # `teñir` e `iluminar` lo tratan como a la tribuna
    for base in lados:
        bpy.ops.mesh.primitive_plane_add(size=1, location=tuple(base.location), rotation=tuple(base.rotation_euler))
        o = bpy.context.object
        o.name, o.scale, o.parent, o.visible_shadow = "gradas_arriba", (largo, ALTO_ARRIBA, 1), tira.parent, False
        o.location.z = tira.location.z + alto / 2 + ALTO_ARRIBA / 2 - 0.05
        o.data.materials.append(mat)
        for lazo in o.data.uv_layers.active.data:                # toda la hoja toma el color de arriba del dibujo
            lazo.uv = (0.5, 0.998)
        o["sin_choque"] = 1


def _luz_de_abajo(desde: int) -> None:
    """Debajo del agua todo recibe luz azul pareja y un sol que baja desde la superficie; se apagan los reflectores."""
    f = bpy.context.scene.world.node_tree.nodes["Background"]
    for q, v in zip(f.inputs, ((0.05, 0.36, 0.62, 1), 0.7)):
        _entra(q, "default_value", tuple(q.default_value) if q.type == "RGBA" else q.default_value, v, desde)
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            _entra(o.data, "color", tuple(o.data.color), (0.75, 0.95, 1.0), desde)
    bpy.ops.object.light_add(type="SUN", location=(0, 0, 20), rotation=(math.radians(24), math.radians(18), 0))
    sol = bpy.context.object.data
    _entra(sol, "energy", 0.0, 3.0, desde)
    sol.angle, sol.color = math.radians(6), (0.80, 0.97, 1.0)


def _rayos(frames: int, z: float) -> None:
    """Haces de luz que bajan desde la superficie y se deshacen a media agua."""
    rnd = random.Random(4)
    for k in range(7):
        m = bpy.data.materials.new(f"lab_haz{k}")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        n = {q: nt.nodes.new(f"ShaderNode{q}") for q in ("OutputMaterial", "MixShader", "BsdfTransparent", "Emission", "TexCoord", "SeparateXYZ")}
        n["Emission"].inputs["Color"].default_value = (0.5, 0.92, 1.0, 1)
        n["Emission"].inputs["Strength"].default_value = 0.9
        lados, alto, por = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
        nt.links.new(n["TexCoord"].outputs["UV"], n["SeparateXYZ"].inputs["Vector"])
        lados.operation, alto.operation, por.operation = "PINGPONG", "POWER", "MULTIPLY"
        lados.inputs[1].default_value, alto.inputs[1].default_value = 0.5, 1.8
        nt.links.new(n["SeparateXYZ"].outputs["X"], lados.inputs[0])
        nt.links.new(n["SeparateXYZ"].outputs["Y"], alto.inputs[0])
        nt.links.new(lados.outputs[0], por.inputs[0])
        nt.links.new(alto.outputs[0], por.inputs[1])
        fza = nt.nodes.new("ShaderNodeMath")
        fza.operation = "MULTIPLY"
        nt.links.new(por.outputs[0], fza.inputs[0])
        nt.links.new(fza.outputs[0], n["MixShader"].inputs["Fac"])
        nt.links.new(n["BsdfTransparent"].outputs[0], n["MixShader"].inputs[1])
        nt.links.new(n["Emission"].outputs[0], n["MixShader"].inputs[2])
        nt.links.new(n["MixShader"].outputs[0], n["OutputMaterial"].inputs["Surface"])
        fase = rnd.uniform(0, 6)
        for f in range(1, frames + 1, 10):
            fza.inputs[1].default_value = 0.34 + 0.16 * math.sin(f * 0.055 + fase)
            fza.inputs[1].keyframe_insert("default_value", frame=f)
        alto_h = abs(z) * rnd.uniform(0.7, 1.0)
        o = _plano("haz", (-4.2 + 1.45 * k + rnd.uniform(-0.4, 0.4), rnd.uniform(1.4, 4.6), AGUA - alto_h / 2), (rnd.uniform(0.5, 1.1), alto_h), m, rot=(math.radians(90), math.radians(14), 0))
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def _burbujas(p, frames: int, fps: int, mundo, remolino: bool) -> None:
    """Cada mano que jala deja burbujas que suben; con `remolino`, además, aros de agua revuelta que bajan y se deshacen."""
    sc, rnd = bpy.context.scene, random.Random(2)
    mat = E.material("lab_burbuja", (0.75, 0.95, 1.0), 0.05, emision=0.25)
    mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.6
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=14, ring_count=8, location=(0, 0, -60))
    bola = S._pon(bpy.context.object, "burbuja", mat)
    for q in bola.data.polygons:
        q.use_smooth = True
    espiral = None
    if remolino:                                                 # miles de burbujitas en tres vueltas que se abren hacia abajo
        n = 420
        verts, caras = [], []
        base = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
        lados = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
        for k in range(n):
            t, a, r, i = k / n, 2 * math.pi * 3 * k / n, rnd.uniform(0.010, 0.034), len(verts)
            ancho = 0.14 + 0.40 * t
            c = Vector((ancho * math.cos(a), ancho * math.sin(a), -1.25 * t)) + Vector([rnd.gauss(0, 0.028 + 0.03 * t) for _ in range(3)])
            verts += [tuple(c + r * Vector(v)) for v in base]
            caras += [tuple(i + j for j in q) for q in lados]
        m = bpy.data.meshes.new("remolino")
        m.from_pydata(verts, [], caras)
        m.materials.append(E.material("lab_remolino", (0.85, 0.98, 1.0), 0.15, emision=0.5))
        espiral = bpy.data.objects.new("remolino", m)
        bpy.context.collection.objects.link(espiral)
        espiral["sin_choque"], espiral.hide_render = 1, True
        su = espiral.modifiers.new("redondas", "SUBSURF")
        su.levels, su.render_levels = 0, 1
    for f0 in range(-16, frames, 3):
        sc.frame_set(max(1, f0))
        lado = "l" if (f0 // 3) % 2 else "r"
        c = p.j[f"mano_{lado}"].matrix_world.translation
        if c.z > AGUA - 0.12:
            continue
        for _ in range(2):
            o = bola.copy()
            bpy.context.collection.objects.link(o)
            o.parent, o["sin_choque"] = mundo, 1
            x = c.x - mundo.location.x + rnd.uniform(-0.12, 0.12)
            y, z, r = c.y + rnd.uniform(-0.12, 0.12), c.z + rnd.uniform(-0.1, 0.05), rnd.uniform(0.018, 0.05)
            dura = max(6, int((AGUA - z) / 1.5 * fps))
            for f, zz, e in ((f0 - 1, z, 0.0), (f0, z, 1.0), (f0 + dura, AGUA - 0.03, 1.15), (f0 + dura + 1, AGUA - 0.03, 0.0)):
                o.location, o.scale = (x + 0.05 * math.sin(f), y, zz), (r * e,) * 3
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
        if espiral and f0 % 9 == 2 and c.z < AGUA - 0.35:
            o = espiral.copy()
            bpy.context.collection.objects.link(o)
            o.parent, o["sin_choque"], o.hide_render = mundo, 1, False
            x = c.x - mundo.location.x
            for f, baja, e in ((f0 - 1, 0.0, 0.0), (f0 + 3, 0.1, 0.7), (f0 + int(1.1 * fps), 1.3, 1.5), (f0 + int(1.7 * fps), 2.1, 0.0)):
                o.location, o.scale, o.rotation_euler = (x, c.y, c.z - baja), (e, e, e), (0, 0, 0.32 * f)
                for q in ("location", "scale", "rotation_euler"):
                    o.keyframe_insert(q, frame=f)
    bola.hide_render = True
    sc.frame_set(1)


def _regla(hondo: float, z: float) -> None:
    """La marca de cada metro en la pared del fondo, del agua hacia abajo: de un vistazo se ve qué tan hondo es."""
    blanco = E.material("lab_regla", (0.95, 0.97, 1.0), 0.5, emision=0.55)
    y = E.CARRILES[-1] + 3.3 - 0.06
    _plano("regla", (2.75, y, (AGUA + z) / 2), (0.09, AGUA - z), blanco, rot=(math.radians(90), 0, 0))
    for k in range(int(hondo * 2) + 1):
        _plano("regla", (2.75 - (0.3 if k % 2 == 0 else 0.16), y, AGUA - k * METRO / 2 - 0.045), (0.6 if k % 2 == 0 else 0.32, 0.09), blanco, rot=(math.radians(90), 0, 0))


def _hundido(z: float, frames: int, fps: int):
    """Alguien parado en el fondo que estira el brazo: ni así llega a la superficie."""
    s = 2.3
    p = P.Personaje("fondo", (0.75, 1.5, z), s, mira=0.0, **P.otro(2))
    pr = None
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        e = _suave((t - 0.3) / 0.6)
        flota = math.sin(2 * math.pi * 0.4 * t)
        alto = Vector((-0.10 * s, -0.10 * s, (0.98 + 0.03 * math.sin(2 * math.pi * 0.9 * t)) * s))
        pr, (eh, ec) = P._brazo_hacia(s, -1, Vector((-0.3 * s, -0.05 * s, 0.05 * s)).lerp(alto, e), pr, polo=(-0.6, 0.5, -0.3))
        p.pose(f, pos=Vector((0.75, 1.5, z + p.alto_cadera + 0.02 + 0.03 * s * max(0, flota) * e)), mira=0.12, cabeza=-22 * e, ladea=2 * flota,
               eul_hombro_r=eh, eul_codo_r=ec, brazo_l=5 + 4 * flota, abre_l=30 + 6 * flota, codo_l=14, pierna_l=5, pierna_r=-4,
               abrep_l=-6, abrep_r=-6, rodilla_l=8, rodilla_r=8, tobillo_l=-14 * max(0, flota) * e, tobillo_r=-14 * max(0, flota) * e)
    return p


# ---------------------------------------------------------------- los otros tres estilos

# Por dónde pasa cada mano en un ciclo, medido desde su hombro en tallas del muñeco: (momento, hacia afuera, hacia la espalda,
# hacia adelante). La espalda es «arriba» en pecho y mariposa y «abajo» en dorso, donde se nada boca arriba.
_MANOS = {
    "pecho": [(0.00, -0.15, 0.00, 0.545), (0.24, -0.15, -0.01, 0.55), (0.38, 0.17, -0.05, 0.46), (0.50, 0.24, -0.17, 0.24),
              (0.60, 0.02, -0.29, 0.10), (0.68, -0.13, -0.22, 0.17), (0.82, -0.15, -0.08, 0.42)],
    "mariposa": [(0.00, 0.03, 0.02, 0.55), (0.12, 0.08, -0.08, 0.53), (0.26, 0.05, -0.33, 0.30), (0.38, -0.08, -0.42, 0.00),
                 (0.50, 0.08, -0.12, -0.46), (0.60, 0.34, 0.12, -0.34), (0.74, 0.52, 0.17, 0.02), (0.88, 0.34, 0.13, 0.38)],
    "espalda": [(0.00, 0.02, 0.05, 0.55), (0.12, 0.16, 0.20, 0.44), (0.26, 0.34, 0.18, 0.12), (0.40, 0.24, 0.10, -0.28),
                (0.50, 0.07, 0.02, -0.52), (0.62, 0.05, -0.34, -0.42), (0.75, 0.05, -0.55, 0.00), (0.88, 0.04, -0.38, 0.38)],
}
# las piernas de pecho: (momento, muslo hacia abajo, rodilla, qué tanto se abren, punta del pie)
_RANA = [(0.00, 0, 4, 3, -34), (0.44, 0, 6, 3, -32), (0.66, 34, 112, 17, 30), (0.76, 24, 84, 36, 48), (0.86, 6, 22, 27, 6), (0.94, 0, 5, 5, -28)]
RITMO = {"pecho": 0.62, "mariposa": 0.72, "espalda": 0.85}     # ciclos por cada ciclo de crol


def _por(claves: list, k: float) -> Vector:
    """Curva suave y cerrada que pasa por `claves` [(momento, valores…)], en el momento k (0 a 1)."""
    n = len(claves)
    k = k % 1.0
    i = max(j for j in range(n) if claves[j][0] <= k)

    def punto(j):
        q = claves[j % n]
        return q[0] + j // n, Vector(q[1:])
    (k0, p0), (k1, p1), (k2, p2), (k3, p3) = (punto(i + d) for d in (-1, 0, 1, 2))
    t = (k - k1) / (k2 - k1)
    m1, m2 = (p2 - p0) * ((k2 - k1) / (k2 - k0)), (p3 - p1) * ((k2 - k1) / (k3 - k1))
    return (2 * t ** 3 - 3 * t ** 2 + 1) * p1 + (t ** 3 - 2 * t ** 2 + t) * m1 + (-2 * t ** 3 + 3 * t ** 2) * p2 + (t ** 3 - t ** 2) * m2


def _otro_estilo(p, f: int, pos, mira: float, fase: float, cual: str) -> None:
    """Un cuadro de pecho, mariposa o espalda. Pecho: las dos manos se abren, juntan el agua bajo la barbilla y salen al
    frente mientras las piernas hacen la patada de rana; respira en cada ciclo y luego desliza estirado. Mariposa: los dos
    brazos a la vez por encima del agua y el cuerpo en onda, con dos patadas juntas por ciclo. Espalda: boca arriba, un brazo
    y luego el otro, con patada corta."""
    s, r = p.s, math.radians
    v = fase / (2 * math.pi) * RITMO[cual]
    u = v - math.floor(v)
    previo = p.__dict__.setdefault("_brazos_estilo", {})
    a, tuerce = {}, 0.0
    if cual == "espalda":
        tuerce = 24 * math.sin(2 * math.pi * (u - 0.02))
    for lado, sx, des in (("r", -1, 0.0), ("l", 1, 0.5 if cual == "espalda" else 0.0)):
        d = _por(_MANOS[cual], v + des) * s
        mano = Vector((sx * (0.22 * s + d.x), d.y, 0.47 * s + d.z))
        polo = {"pecho": (sx, 0.25, -0.1), "mariposa": (sx, 0.9, 0.0), "espalda": (sx, 0.8, -0.3)}[cual]
        polo = (polo[0], polo[1], polo[2] - 0.8 * _suave((0.12 - d.z / s) / 0.4))        # atrás, el codo mira a los pies
        previo[lado], (a[f"eul_hombro_{lado}"], a[f"eul_codo_{lado}"]) = P._brazo_hacia(s, sx, mano, previo.get(lado), polo=polo)
    x, y, z = pos
    if cual == "pecho":
        muslo, rodilla, abre, punta = _por(_RANA, u)
        aire = _suave((u - 0.40) / 0.18) * (1 - _suave((u - 0.68) / 0.16))              # sube a respirar con el jalón
        x += 0.10 * s * math.sin(2 * math.pi * (u - 0.95))                              # la patada lo empuja y luego desliza
        a.update(pierna_l=muslo, pierna_r=muslo, rodilla_l=max(2.0, rodilla), rodilla_r=max(2.0, rodilla), abrep_l=-abre, abrep_r=-abre,
                 tobillo_l=punta, tobillo_r=punta, inclina=-15 * aire, cabeza=2 - 34 * aire, acostado=86 - 7 * aire)
        z += -0.03 * s + 0.02 * s * aire
    elif cual == "mariposa":
        onda = math.sin(4 * math.pi * u - 0.6)
        aire = _suave((u - 0.36) / 0.16) * (1 - _suave((u - 0.66) / 0.18))
        pat = 13 * math.sin(4 * math.pi * u + 0.9)
        rod = 8 + 24 * max(0.0, math.sin(4 * math.pi * u + 2.6))
        a.update(pierna_l=pat, pierna_r=pat, rodilla_l=rod, rodilla_r=rod, abrep_l=-2, abrep_r=-2, tobillo_l=-34, tobillo_r=-34,
                 inclina=7 * onda - 12 * aire, cabeza=6 - 34 * aire, acostado=86 + 5 * onda)
        z += 0.025 * s * onda
    else:
        pat = math.sin(6 * math.pi * v)
        mira += math.pi
        a.update(pierna_l=5 + 11 * pat, pierna_r=5 - 11 * pat, rodilla_l=8 + 14 * max(0.0, pat), rodilla_r=8 + 14 * max(0.0, -pat), abrep_l=-3, abrep_r=-3,
                 tobillo_l=-30, tobillo_r=-30, gira=tuerce, cabeza=9, cabeza_gira=-0.9 * tuerce, acostado=-84)
        z += -0.01 * s
    a["mira"] = mira
    p.pose(f, pos=Vector((x, y, z)), suelto_l=True, suelto_r=True, **a)       # sus brazos no van a ningún punto (ver `_nadar`)


TERCERO = (1.95, 1.75)                # la x de quien va en medio, al empezar y al acabar: adelante de los otros dos y sin rozarlos


def _tercero(frames: int, fps: int) -> None:
    """Quien nada en el carril de en medio (escena3d.travelling solo pone a dos en la alberca)."""
    s, y = E.ESCALA_ATLETA["natacion"], E.CARRILES[1]
    avanza = E.T.VEL_REAL["natacion"] * s / fps
    p = P.Personaje("atleta2", (TERCERO[0], y, 0), s, mira=math.pi / 2, **P.otro(2))
    P.gafas_de_nado(p)
    xs, fases, dist = {}, {}, [0.0, 0.0]
    for f in range(1, frames + 1):
        xs[f], fases[f] = TERCERO[0] + (TERCERO[1] - TERCERO[0]) * (f - 1) / frames, 0.9 + 2 * math.pi * E.T.BRAZADAS_S * (f - 1) / fps
        P.brazada(p, f, (xs[f], y, E.T.Z_NADO), math.pi / 2, fases[f])
        dist.append(dist[-1] + avanza)
    E._agua_del_nadador(2, y, s, xs, fases, fases[1], dist, bpy.data.objects["mundo"], fps)


def _deshacer(copo, semilla: int) -> None:
    """La espuma de la patada era de tres bolas lisas: desde arriba parecían huevos. Se deshace en gotas y grumos de
    tamaños distintos, con el mismo movimiento."""
    rnd = random.Random(semilla)
    vs, cs = [], []
    ico = bpy.data.meshes.new("gota")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bm.to_mesh(ico)
    bm.free()
    for j in range(46):
        a, d = rnd.uniform(0, 2 * math.pi), rnd.random() ** 0.6
        r = rnd.uniform(0.10, 0.36) * (1.15 - 0.75 * d)
        c = Vector((1.75 * d * math.cos(a), 1.35 * d * math.sin(a), rnd.uniform(-0.2, 1.3) * (1.1 - d)))
        n = len(vs)
        vs += [c + v.co * r for v in ico.vertices]
        cs += [tuple(n + q for q in p.vertices) for p in ico.polygons]
    malla = bpy.data.meshes.new("espuma_rota")
    malla.from_pydata(vs, [], cs)
    for p in malla.polygons:
        p.use_smooth = True
    for m in copo.data.materials:
        malla.materials.append(m)
    copo.data = malla


def _entradas(cual: str, dur: float, fase0: float) -> list:
    """Cuándo entran las manos al agua: en mariposa las dos juntas, en espalda una y luego la otra; en pecho no salen de ella."""
    if cual == "pecho":
        return []
    ritmo, v0 = E.T.BRAZADAS_S * RITMO[cual], fase0 / (2 * math.pi) * RITMO[cual]
    out = []
    for mano, des in (("r", 0.0), ("l", 0.5 if cual == "espalda" else 0.0)):
        t = ((-des - v0) % 1.0) / ritmo
        while t < dur:
            out.append((t, mano))
            t += 1.0 / ritmo
    return sorted(out)


def _nadar(frames: int, fps: int, estilos: tuple = ()) -> None:
    """El crol de escena3d con el cuerpo a ras del agua: al actor las piernas le salían al aire. `estilos` dice cómo nada cada
    quien, en orden (la protagonista, el rival y, si son tres, el del carril de en medio); sin él, todos van de crol.

    Los brazos de quien nada van sueltos (`suelto_l`, `suelto_r`: no van a ningún punto), en los cuatro estilos: quien lo
    actúa bracea con los rumbos del muñeco desde su propio hombro (actuacion_lab3d.con_sus_rumbos). Producción manda su
    muñeca a donde va la del muñeco, y a la nadadora, de brazo más corto y hombros más angostos, le queda fuera de su
    alcance casi toda la brazada: nadaba con el brazo estirado y el codo trabado (5 grados donde el del muñeco dobla de 53 a
    97), el codo se le doblaba 50 grados en un cuadro cuando por fin la alcanzaba, y ese brazo estirado giraba sobre sí
    mismo hasta 66 grados en un cuadro (HOMBRO_A_GIROS; medido el 30 dic en la 110, escena 1; lista de SM, 5, 153 y L21).
    Tampoco cuando las dos manos van juntas al frente (`nada`): en pecho, al deslizar, la mano se le paraba en seco al llegar
    a lo que mide su brazo (12 y 21 mm de quiebre en un cuadro; 154, escena 2). Van de su lado, sin encimarse
    (`manos_lab3d.sin_cruzar`)."""
    crol, agua, entradas = P.brazada, E._agua_del_nadador, E.T.entradas_mano

    def de(quien: int) -> str:
        return estilos[quien] if quien < len(estilos) else "crol"

    def su_agua(i, *a):
        if de(i) != "crol":
            E.T.entradas_mano = lambda dur, fase0=0.0: _entradas(de(i), dur, fase0)
        try:
            agua(i, *a)
        finally:
            E.T.entradas_mano = entradas
        for k in range(3):
            _deshacer(bpy.data.objects[f"patada{i}_{k}"], 10 * i + k)

    def plano(p, f, pos, mira, fase):
        pose = p.pose
        p.nada = True                                    # va siempre con sus rumbos, también con las manos juntas al frente
        cual = de(int(p.raiz.name.removesuffix("_raiz")[-1]))
        if cual != "crol":
            _otro_estilo(p, f, pos, mira, fase, cual)
            return

        def baja(f, **a):
            a["suelto_l"] = a["suelto_r"] = True
            a["acostado"] = a["acostado"] - 7.0
            a["rodilla_l"], a["rodilla_r"] = 0.55 * a["rodilla_l"], 0.55 * a["rodilla_r"]
            a["cabeza"] = a["cabeza"] - 7.0
            pose(f, **a)
        p.pose = baja
        crol(p, f, (pos[0], pos[1], pos[2] - 0.05), mira, fase)
        del p.pose
    P.brazada, E._agua_del_nadador = plano, su_agua
    try:
        E.travelling("natacion", frames, fps)
        if len(estilos) > 2:
            _tercero(frames, fps)
    finally:
        P.brazada, E._agua_del_nadador = crol, agua


# (cámara al empezar, al acabar, lente), desde quien nada: alta para abrir, a ras del agua y del otro lado para lo demás
TOMAS_DE_FRENTE = (((5.4, -2.5, 3.0), (4.7, -2.1, 2.5), 36), ((6.4, -2.6, 1.7), (5.9, -2.2, 1.45), 36), ((5.6, 1.7, 2.8), (5.1, 1.35, 2.4), 36))


def nado(plan: dict, frames: int, fps: int, cifra) -> dict:
    """La carrera en la alberca. `aparato` (lab3d.plan_3d) dice de qué habla la voz: «hondo» baja la cámara al agua, «revuelve»
    enseña el agua que mueve cada brazada, «gigante» para a alguien en el fondo y «discos» se acerca a la corchera."""
    ap, idx = plan.get("aparato") or "", plan.get("idx", 0)
    hondo = float(plan.get("hondo") or HONDO)
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    abajo = ap in ("hondo", "revuelve", "gigante")
    arriba_t = plan.get("vista") == "fondo" and not abajo and ap != "discos"
    corte = int(frames * 0.42) if ap == "hondo" and idx == 0 else 0      # la primera: por fuera y, de golpe, todo lo que hay abajo
    estilo = plan.get("estilo") or "crol"
    if estilo == "pecho" and not ap and not con_cifra and not arriba_t:      # la patada de rana pasa bajo el agua: ahí se ve
        ap, abajo, corte = "estilo", True, int(frames * 0.45)
    _nadar(frames, fps, ("mariposa", "espalda", "pecho") if ap == "estilos" else (estilo, estilo))
    mundo, sc = bpy.data.objects["mundo"], bpy.context.scene
    sc.frame_set(frames)
    avance = -mundo.location.x
    sc.frame_set(1)
    _alberca(hondo, abajo, avance, frames, fps, avance + 4.6 if arriba_t else None)
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.visible_glossy = False                             # el reflector salía en el agua como un vidrio cuadrado
    yo = P.PERSONAJES[0]
    y, z = E.CARRILES[0], AGUA - hondo * METRO
    r = {"ancho": 2.7, "travelling": True, "mira_z": 2.3, "mira_fija": True, "cifra_lista": True}
    if arriba_t:
        a, b = Vector((-1.1, y - 0.02, 10.2)), Vector((0.1, y - 0.02, 9.4))
        r["tomas"] = [(1, frames, a, b, Vector((0.9, y, 0)), Vector((1.7, y, 0)), 30)]
        return r
    if ap == "discos":
        bpy.context.scene["sin_cara"] = 1                         # lo que se ve es la corchera: quien nada pasa por la orilla
        yc = E.CARRILES[0] + 1.1
        c = Vector((1.45, yc, AGUA + 0.05))                       # adelante de quien nada: viene hacia la cámara y no la tapa
        r["tomas"] = [(1, frames, c + Vector((2.5, -0.75, 1.25)), c + Vector((1.9, -1.0, 0.8)), c + Vector((-0.8, 0.1, 0)), c + Vector((-0.6, 0.1, 0)), 32)]
        return r
    if not abajo:
        piso = 2.5
        if ap == "estilos":
            cifra(-3.9, 1.5, 5.4)
        elif con_cifra:
            cifra(0.35, piso)
        if ap == "estilos":                                      # de frente y desde arriba: un carril y un estilo para cada quien
            c = Vector((0.85, 0.9, 0.9))
            r["tomas"] = [(1, frames, c + Vector((6.6, -5.6, 5.6)), c + Vector((6.0, -5.7, 5.2)), c, c, 32)]
            return r
        if con_cifra:
            c = Vector((0.45, y + 0.5, 1.35))
            lado = 1 if idx % 2 else -1
            r["tomas"] = [(1, frames, c + Vector((3.2 + 0.4 * lado, -7.74, 1.6)), c + Vector((2.3 + 0.6 * lado, -7.38, 1.2)), c, c + Vector((0.2, 0, 0)), 30)]
            return r
        # de frente: el cuerpo se va hacia el fondo y llena el cuadro parado. De lado quedaba chico, entre la tribuna y un
        # tercio de azulejo vacío, y tres escenas del mismo Short eran la misma toma (crítica del 29 dic)
        a, b, lente = TOMAS_DE_FRENTE[0 if idx == 0 else 1 + idx % 2]
        c = Vector((-0.35, y + 0.15, 0.45))
        r["tomas"] = [(1, frames, c + Vector(a), c + Vector(b), c, c + Vector((0.5, 0, 0)), lente)]
        return r
    desde = corte + 1 if corte else 0
    _luz_de_abajo(desde)
    if ap == "estilo":                                           # a contraluz el cuerpo quedaba casi negro
        bpy.ops.object.light_add(type="AREA", location=(-3.0, y - 1.5, -3.4))
        o = bpy.context.object
        o.rotation_euler = (Vector((-0.3, y, 0)) - o.location).to_track_quat("-Z", "Y").to_euler()
        o.data.size, o.data.color, o.visible_glossy = 3.0, (0.8, 0.95, 1.0), False
        _entra(o.data, "energy", 0.0, 420.0, desde)
    _rayos(frames, z)
    if corte:
        F.solo_en([o for o in bpy.data.objects if o.name.startswith("haz")], desde, frames)
    _burbujas(yo, frames, fps, mundo, ap == "revuelve")
    medio = (AGUA + z) / 2
    if ap == "gigante":
        _hundido(z, frames, fps)
    if con_cifra:
        _regla(hondo, z)
        cifra(0.1 if ap != "gigante" else -1.0, medio - 0.9 if ap != "gigante" else medio - 0.5)
        for o in bpy.data.objects:                               # con la luz azul el oro se veía café
            if o.name.startswith("numero") and o.data.materials:
                b = o.data.materials[0].node_tree.nodes["Principled BSDF"]
                b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (1.0, 0.30, 0.0, 1), 0.30
    if ap == "gigante" or con_cifra:                             # de lado, del agua al fondo: se ve cuánto hay
        c = Vector((0.4, 0.5, medio + 0.2))
        d = max(6.6, 1.02 * (AGUA - z) + 3.6)
        r["tomas"] = [(1, frames, c + Vector((0.9, -d, 0.2)), c + Vector((0.2, -d * 0.93, 0.0)), c, c, 30)]
    elif ap == "revuelve":                                       # de abajo y de cerca: la mano jala y el agua se arremolina
        c = Vector((0.7, y, -0.75))
        r["tomas"] = [(1, frames, c + Vector((3.3, -4.6, -1.5)), c + Vector((2.2, -4.7, -1.0)), c, c + Vector((0.1, 0, -0.1)), 30)]
    elif ap == "estilo":
        # por fuera, de frente: los brazos se abren y sale a respirar. Por dentro, desde atrás y abajo: la patada de rana
        c, q = Vector((-0.2, y, 0.35)), Vector((-0.45, y, 0.0))
        r["tomas"] = [(1, corte, c + Vector((5.0, -1.3, 2.3)), c + Vector((4.6, -1.0, 2.0)), c, c, 34),
                      (corte + 1, frames, q + Vector((-3.9, -1.7, -2.9)), q + Vector((-3.2, -1.2, -2.9)), q, q + Vector((0.3, 0, 0)), 30)]
    elif corte:
        c, q = Vector((0.45, y + 0.5, 0.45)), Vector((0.3, y + 0.4, -2.0))
        r["tomas"] = [(1, corte, c + Vector((3.4, -6.0, 2.9)), c + Vector((2.9, -5.6, 2.3)), c, c, 30),
                      (corte + 1, frames, q + Vector((1.6, -8.2, -1.2)), q + Vector((0.4, -7.6, -0.8)), q, q + Vector((0, 0, -0.5)), 30)]
    else:                                                        # desde el fondo hacia la luz
        c = Vector((0.3, y + 0.6, -0.4))
        r["tomas"] = [(1, frames, c + Vector((2.6, -4.4, z * 0.62)), c + Vector((0.9, -5.0, z * 0.5)), c, c, 28)]
    return r


def teñir(frames: int) -> None:
    """Al final, con todos ya vestidos: lo que está dentro del agua se pierde en azul con la distancia."""
    f = bpy.context.scene.world.node_tree
    curvas = E.curvas(f) if f.animation_data else []
    desde = max((int(k.co.x) for c in curvas for k in c.keyframe_points), default=0)
    for m in bpy.data.materials:
        if m.node_tree and not m.name.startswith(("lab_haz", "tribuna", "gradas", "lab_regla", "lab_oro", "m_numero")):
            en_el_agua(m, 0.045, desde)
