"""Escenas 3D con físicas reales para Enty Sports (Blender / bpy, render con Cycles en CPU).

Corre con el Python que tiene `bpy` (3.11):  python -m sports.escena3d prueba --salida /tmp/x
Cada escena se arma según lo que dice la narración (su campo "visual"):
  numero        → el número en 3D cae, rebota en la cancha y le llueven balones alrededor
  marcador      → marcador 3D y balones que entran a la canasta / portería
  comparacion   → dos montones de balones que caen en columnas (la cantidad se ve de verdad)
  linea_tiempo  → años en bloques que caen como dominó
  icono/pregunta→ el objeto del deporte (balón, trofeo, cronómetro…) cae, rebota y gira
  cierre        → lluvia de balones y confeti
Nada de texto en idioma: solo números, años y siglas, igual que en 2D.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "assets" / "sports" / "fonts" / "Anton-Regular.ttf"
TEX = Path(f"/tmp/enty3d_tex_{os.getpid()}")

NAVY = (0.012, 0.03, 0.09)
TURQ = (0.01, 0.58, 0.46)
YELLOW = (1.0, 0.58, 0.05)
WHITE = (0.9, 0.9, 0.9)
ORANGE = (1.0, 0.2, 0.03)
RED = (0.75, 0.04, 0.04)

BALON = {"futbol": "futbol", "general": "futbol", "basquet": "basquet", "tenis": "tenis", "beisbol": "beisbol",
         "voleibol": "voleibol", "americano": "americano", "golf": "golf", "hockey": "hockey",
         "atletismo": "medalla", "natacion": "medalla", "ciclismo": "medalla"}


# ---------------------------------------------------------------- utilidades de Blender

def limpiar() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(nombre: str, color=(1, 1, 1), rough=0.45, metal=0.0, imagen: Path | None = None, emision=0.0):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emision:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emision
    if imagen:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(imagen))
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def cuerpo(obj, tipo="ACTIVE", masa=1.0, rebote=0.6, friccion=0.5, forma="SPHERE"):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.rigidbody.object_add()
    rb = obj.rigid_body
    rb.type = tipo
    rb.mass = masa
    rb.restitution = rebote
    rb.friction = friccion
    rb.collision_shape = forma
    rb.linear_damping = 0.04
    rb.angular_damping = 0.08
    obj.select_set(False)
    return rb


def suave(obj, nivel=2):
    m = obj.modifiers.new("suave", "SUBSURF")
    m.levels = m.render_levels = nivel
    for p in obj.data.polygons:
        p.use_smooth = True


# ---------------------------------------------------------------- texturas de balones (PIL)

def _texturas() -> dict[str, Path]:
    from PIL import Image, ImageDraw

    TEX.mkdir(parents=True, exist_ok=True)
    out = {}
    W, H = 2048, 1024

    def lon_lat(v):
        x, y, z = v
        return (math.atan2(y, x) / (2 * math.pi) + 0.5) * W, (0.5 - math.asin(max(-1, min(1, z))) / math.pi) * H

    def curva(d, pts, color, ancho):
        segs = [lon_lat(p) for p in pts]
        for a, b in zip(segs, segs[1:]):
            if abs(a[0] - b[0]) < W / 2:
                d.line([a, b], fill=color, width=ancho)

    # básquet: naranja con 4 líneas negras
    im = Image.new("RGB", (W, H), (226, 104, 30)); d = ImageDraw.Draw(im)
    n = 400
    curva(d, [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0) for i in range(n + 1)], (20, 15, 10), 18)
    curva(d, [(math.cos(2 * math.pi * i / n), 0, math.sin(2 * math.pi * i / n)) for i in range(n + 1)], (20, 15, 10), 18)
    for s in (1, -1):
        pts = []
        for i in range(n + 1):
            a = 2 * math.pi * i / n
            v = Vector((0.55 * s, math.cos(a), math.sin(a))).normalized()
            pts.append(tuple(v))
        curva(d, pts, (20, 15, 10), 18)
    for y in range(0, H, 6):  # textura de "granito"
        for x in range((y * 7) % 11, W, 11):
            im.putpixel((x, y), (200, 90, 25))
    out["basquet"] = TEX / "basquet.png"; im.save(out["basquet"])

    # fútbol: blanco con 12 pentágonos negros (vértices de un icosaedro)
    im = Image.new("RGB", (W, H), (240, 240, 240)); d = ImageDraw.Draw(im)
    g = (1 + 5 ** 0.5) / 2
    verts = [Vector(v).normalized() for v in [(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g),
                                               (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]]
    for v in verts:
        ref = Vector((0, 0, 1)) if abs(v.z) < 0.9 else Vector((1, 0, 0))
        u = v.cross(ref).normalized(); w = v.cross(u)
        for r in [k / 40 * 0.36 for k in range(41)]:
            ring = []
            for i in range(6):
                a = 2 * math.pi * i / 5 + 0.3
                p = (v + (u * math.cos(a) + w * math.sin(a)) * r).normalized()
                ring.append(lon_lat(p))
            if max(p[0] for p in ring) - min(p[0] for p in ring) < W / 2:
                d.polygon(ring, fill=(18, 18, 22))
    out["futbol"] = TEX / "futbol.png"; im.save(out["futbol"])

    # tenis: verde amarillo con curva blanca
    im = Image.new("RGB", (W, H), (205, 230, 40)); d = ImageDraw.Draw(im)
    pts = [(math.cos(t) * 0.8, math.sin(t) * 0.8, 0.6 * math.sin(2 * t)) for t in [2 * math.pi * i / n for i in range(n + 1)]]
    curva(d, [tuple(Vector(p).normalized()) for p in pts], (250, 250, 250), 22)
    out["tenis"] = TEX / "tenis.png"; im.save(out["tenis"])

    # béisbol: blanco con costura roja
    im = Image.new("RGB", (W, H), (245, 242, 232)); d = ImageDraw.Draw(im)
    curva(d, [tuple(Vector(p).normalized()) for p in pts], (200, 30, 30), 14)
    out["beisbol"] = TEX / "beisbol.png"; im.save(out["beisbol"])

    # voleibol: gajos azul / amarillo / blanco
    im = Image.new("RGB", (W, H), (245, 245, 245)); d = ImageDraw.Draw(im)
    for k in range(6):
        d.rectangle((k * W / 6, 0, (k + 1) * W / 6, H), fill=[(30, 90, 200), (250, 200, 40), (245, 245, 245)][k % 3])
    out["voleibol"] = TEX / "voleibol.png"; im.save(out["voleibol"])

    # golf: blanco (los hoyuelos van con relieve)
    im = Image.new("RGB", (W, H), (248, 248, 248)); out["golf"] = TEX / "golf.png"; im.save(out["golf"])
    return out


_TEX: dict[str, Path] = {}


def _tribuna(deporte: str) -> None:
    """Tribuna llena con reflectores (mismo estilo que el fondo 2D "estadio"), sin la cancha."""
    import sys as _s
    _s.path.insert(0, str(ROOT))
    try:
        from sports import graficos as G2  # noqa: E402
        im = G2._estadio(deporte, 2200, 1700).crop((0, 0, 2200, int(1700 * 0.66)))
        im.save(TEX / f"tribuna_{deporte}.png")
    except Exception as exc:  # noqa: BLE001 — sin tribuna el fondo queda liso
        print("sin tribuna:", exc)


def balon(deporte: str, pos, radio=0.6, nombre="balon"):
    tipo = BALON.get(deporte, "futbol")
    if tipo == "americano":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=radio, location=pos, segments=48, ring_count=24)
        o = bpy.context.object
        o.scale = (1.0, 0.62, 0.62)
        o.data.materials.append(material("americano", (0.35, 0.12, 0.04), 0.6))
        forma = "CONVEX_HULL"
    elif tipo == "medalla":
        bpy.ops.mesh.primitive_cylinder_add(radius=radio, depth=radio * 0.18, location=pos, vertices=48)
        o = bpy.context.object
        o.data.materials.append(material("oro_medalla", (1.0, 0.62, 0.1), 0.22, 1.0))
        forma = "CYLINDER"
    elif tipo == "hockey":
        bpy.ops.mesh.primitive_cylinder_add(radius=radio, depth=radio * 0.6, location=pos, vertices=48)
        o = bpy.context.object
        o.data.materials.append(material("disco", (0.02, 0.02, 0.02), 0.35))
        forma = "CYLINDER"
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=radio, location=pos, segments=64, ring_count=32)
        o = bpy.context.object
        o.data.materials.append(material(f"m_{tipo}", rough=0.5 if tipo != "golf" else 0.25, imagen=_TEX.get(tipo)))
        forma = "SPHERE"
    for p in o.data.polygons:
        p.use_smooth = True
    o.name = nombre
    o.rotation_euler = (random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6))
    return o, forma


def texto3d(txt: str, pos, tam=2.5, color=YELLOW, grosor=0.35, nombre="texto"):
    curve = bpy.data.curves.new(nombre, "FONT")
    curve.body = txt
    curve.font = bpy.data.fonts.load(str(FONT))
    curve.size = tam
    curve.extrude = grosor
    curve.bevel_depth = 0.04
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    o = bpy.data.objects.new(nombre, curve)
    bpy.context.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (math.radians(90), 0, 0)  # de pie, mirando a la cámara
    o.data.materials.append(material(f"m_{nombre}", color, 0.3, 0.2))
    # convertir a malla para que tenga físicas
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    o.select_set(False)
    return o


def trofeo(pos, escala=1.0):
    oro = material("oro", (1.0, 0.62, 0.1), 0.22, 1.0)
    partes = []
    bpy.ops.mesh.primitive_cylinder_add(radius=0.9 * escala, depth=0.35 * escala, location=(pos[0], pos[1], pos[2]))
    partes.append(bpy.context.object)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.18 * escala, depth=1.2 * escala, location=(pos[0], pos[1], pos[2] + 0.75 * escala))
    partes.append(bpy.context.object)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0 * escala, location=(pos[0], pos[1], pos[2] + 2.0 * escala))
    copa = bpy.context.object
    copa.scale = (1, 1, 1.1)
    partes.append(copa)
    for s in (1, -1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.45 * escala, minor_radius=0.09 * escala,
                                         location=(pos[0] + s * 1.0 * escala, pos[1], pos[2] + 2.2 * escala),
                                         rotation=(math.radians(90), 0, 0))
        partes.append(bpy.context.object)
    for p in partes:
        p.data.materials.append(oro)
        p.select_set(True)
    bpy.context.view_layer.objects.active = partes[0]
    bpy.ops.object.join()
    o = bpy.context.object
    for p in o.data.polygons:
        p.use_smooth = True
    o.select_set(False)
    return o


def canasta(pos):
    """Aro con red y tablero (estático) para el básquet."""
    tablero = material("tablero", (0.92, 0.92, 0.95), 0.2)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(pos[0], pos[1] + 0.9, pos[2] + 1.1))
    t = bpy.context.object; t.scale = (3.2, 0.12, 2.1); t.data.materials.append(tablero)
    cuerpo(t, "PASSIVE", forma="BOX", rebote=0.5)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.95, minor_radius=0.06, location=pos, major_segments=64)
    aro = bpy.context.object; aro.data.materials.append(material("aro", ORANGE, 0.3, 0.6))
    cuerpo(aro, "PASSIVE", forma="MESH", rebote=0.4)
    bpy.ops.mesh.primitive_cone_add(radius1=0.95, radius2=0.6, depth=1.2, location=(pos[0], pos[1], pos[2] - 0.6), vertices=24,
                                    end_fill_type="NOTHING")
    red = bpy.context.object
    red.data.materials.append(material("red", (1, 1, 1), 0.8))
    w = red.modifiers.new("red", "WIREFRAME"); w.thickness = 0.03
    return aro


def porteria(pos, ancho=7.0, alto=2.6):
    poste = material("poste", (0.95, 0.95, 0.95), 0.3)
    for x in (-ancho / 2, ancho / 2):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=alto, location=(pos[0] + x, pos[1], pos[2] + alto / 2))
        p = bpy.context.object; p.data.materials.append(poste); cuerpo(p, "PASSIVE", forma="CYLINDER")
    bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=ancho, location=(pos[0], pos[1], pos[2] + alto),
                                        rotation=(0, math.radians(90), 0))
    p = bpy.context.object; p.data.materials.append(poste); cuerpo(p, "PASSIVE", forma="CYLINDER")
    bpy.ops.mesh.primitive_plane_add(size=1, location=(pos[0], pos[1] + 1.2, pos[2] + alto / 2), rotation=(math.radians(90), 0, 0))
    r = bpy.context.object; r.scale = (ancho, alto, 1)
    r.data.materials.append(material("redp", (1, 1, 1), 0.9))
    w = r.modifiers.new("red", "WIREFRAME"); w.thickness = 0.02
    sub = r.modifiers.new("sub", "SUBSURF"); sub.subdivision_type = "SIMPLE"
    r.modifiers.move(1, 0)
    sub.levels = sub.render_levels = 4
    bpy.ops.mesh.primitive_cube_add(size=1, location=(pos[0], pos[1] + 1.3, pos[2] + alto / 2))
    back = bpy.context.object; back.scale = (ancho, 0.1, alto); back.hide_render = True
    cuerpo(back, "PASSIVE", forma="BOX", rebote=0.1)


# ---------------------------------------------------------------- escenario

LUCES = [((1, 0.95, 0.85), (0.8, 0.9, 1)), ((1, 0.75, 0.5), (0.5, 0.6, 1)), ((0.85, 0.7, 1), (0.4, 1, 0.9)),
         ((1, 0.6, 0.45), (1, 0.85, 0.4))]


def escenario(deporte: str, campo_png: Path | None, vertical: bool, idx: int = 0):
    sc = bpy.context.scene
    sc.rigidbody_world is None and bpy.ops.rigidbody.world_add()
    sc.rigidbody_world.substeps_per_frame = 20
    sc.rigidbody_world.solver_iterations = 20
    # piso con la cancha
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    piso = bpy.context.object
    piso.scale = (30, 30 * (1920 / 1220 if vertical else 1544 / 2884), 1) if campo_png else (40, 40, 1)
    piso.data.materials.append(material("cancha", (0.1, 0.3, 0.2), 0.7, imagen=campo_png))
    cuerpo(piso, "PASSIVE", forma="BOX", rebote=0.55, friccion=0.7)
    # pared invisible al fondo para que nada se pierda
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 9, 5))
    pared = bpy.context.object; pared.scale = (60, 0.5, 20); pared.hide_render = True
    cuerpo(pared, "PASSIVE", forma="BOX", rebote=0.3)
    # tribuna del estadio al fondo (la misma ilustración de los fondos 2D, como pantalla gigante)
    tribuna = TEX / f"tribuna_{deporte}.png"
    if tribuna.exists():
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 8.6, 6), rotation=(math.radians(90), 0, 0))
        b = bpy.context.object; b.scale = (44, 22, 1)
        b.data.materials.append(material("tribuna", (1, 1, 1), 0.9, imagen=tribuna, emision=0.0))
        nt = b.data.materials[0].node_tree
        bsdf = nt.nodes["Principled BSDF"]
        nt.links.new(nt.nodes["Image Texture"].outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.55
    # luces de estadio
    w = bpy.data.worlds.new("mundo"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*NAVY, 1); bg.inputs[1].default_value = 0.6
    c1, c2 = LUCES[idx % len(LUCES)]
    for x, z, e, col in ((-8, 12, 2500, c1), (9, 10, 1600, c2), (0, 4, 1300, (1, 1, 1))):
        bpy.ops.object.light_add(type="AREA", location=(x, -8, z))
        l = bpy.context.object; l.data.energy = e; l.data.size = 6; l.data.color = col
        l.rotation_euler = (Vector((0, 0, 1.5)) - l.location).to_track_quat("-Z", "Y").to_euler()
    # cámara
    bpy.ops.object.camera_add(location=(0, -13, 4.5))
    cam = bpy.context.object
    sc.camera = cam
    cam.data.lens = 30 if vertical else 26
    mirar(cam, OBJETIVO)
    return cam


OBJETIVO = (0, 0, 3.0)


def mirar(cam, objetivo):
    cam.rotation_euler = (Vector(objetivo) - cam.location).to_track_quat("-Z", "Y").to_euler()


def movimiento_camara(cam, frames: int, idx: int):
    """Cámara viva: arranca un poco más lejos y se acerca girando lentamente alrededor de la acción."""
    lado = 1 if idx % 2 else -1
    tomas = [  # (inicio, final) como (distancia, ángulo, altura): cada escena con otra toma
        ((15.0, -0.16 * lado, 5.4), (12.0, 0.14 * lado, 4.0)),   # de frente, acercándose
        ((12.5, 0.55 * lado, 1.6), (11.5, 0.25 * lado, 2.2)),    # desde abajo, heroica
        ((14.0, -0.5 * lado, 10.0), (12.5, 0.1 * lado, 7.0)),    # desde arriba, girando
        ((13.0, 0.7 * lado, 4.0), (12.0, -0.2 * lado, 3.4)),     # paneo lateral grande
    ]
    a, b = tomas[idx % len(tomas)]
    for f, (dist, ang, alt) in ((1, a), (frames, b)):
        cam.location = (math.sin(ang) * dist, -math.cos(ang) * dist, alt)
        mirar(cam, OBJETIVO)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    for fc in (cam.animation_data.action.fcurves if cam.animation_data else []):
        for k in fc.keyframe_points:
            k.interpolation = "SINE"


# ---------------------------------------------------------------- acciones según el visual

def _caer(obj, forma, masa=1.0, rebote=0.65, empuje=(0, 0, 0)):
    rb = cuerpo(obj, masa=masa, rebote=rebote, forma=forma)
    if any(empuje):
        # velocidad inicial: animamos los primeros cuadros como "kinemático" y luego soltamos
        rb.kinematic = True
        obj.keyframe_insert("location", frame=1)
        obj.location = Vector(obj.location) + Vector(empuje)
        obj.keyframe_insert("location", frame=3)
        rb.keyframe_insert("kinematic", frame=3)
        rb.kinematic = False
        rb.keyframe_insert("kinematic", frame=4)
    return rb


def caida(obj, z_final: float, f0: int, fps: int, altura: float = 9.0) -> None:
    """El objeto cae con gravedad, rebota dos veces y se queda de pie (animado, para que siempre se lea).
    Es un cuerpo "animado": los balones que traen física chocan con él."""
    x, y = obj.location.x, obj.location.y
    g = 9.8
    pts = []
    t_fall = math.sqrt(2 * altura / g)
    for k in range(0, int(t_fall * fps) + 1, 1):
        t = k / fps
        pts.append((f0 + k, z_final + altura - 0.5 * g * t * t))
    f = f0 + int(t_fall * fps)
    for h in (altura * 0.12, altura * 0.03):
        tb = 2 * math.sqrt(2 * h / g)
        for k in range(1, int(tb * fps) + 1):
            t = k / fps
            pts.append((f + k, z_final + max(0.0, math.sqrt(2 * g * h) * t - 0.5 * g * t * t)))
        f += int(tb * fps)
    pts.append((f + 1, z_final))
    for fr, z in pts:
        obj.location = (x, y, z)
        obj.keyframe_insert("location", frame=fr)
    cuerpo(obj, "PASSIVE", forma="CONVEX_HULL")
    obj.rigid_body.kinematic = True


def tiro(obj, forma, desde, hasta, f0: int, f1: int, altura=3.0):
    """Lleva el balón en parábola de `desde` a `hasta` (cuadros f0→f1) y ahí lo suelta a la física."""
    rb = cuerpo(obj, masa=0.6, rebote=0.6, forma=forma)
    rb.kinematic = True
    rb.keyframe_insert("kinematic", frame=f1)
    for f in range(f0, f1 + 1, 2):
        k = (f - f0) / max(f1 - f0, 1)
        p = Vector(desde).lerp(Vector(hasta), k)
        p.z += altura * 4 * k * (1 - k)
        obj.location = p
        obj.rotation_euler = (k * 9, k * 4, 0)
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_euler", frame=f)
    rb.kinematic = False
    rb.keyframe_insert("kinematic", frame=f1 + 1)


def accion(v: dict, deporte: str, frames: int, fps: int):
    tipo = v.get("tipo", "icono")
    rnd = random.Random(json.dumps(v, sort_keys=True))
    def lluvia(n, x=(-6, 6), z=(8, 16), y=(-1, 4), radio=0.55):
        for i in range(n):
            o, f = balon(deporte, (rnd.uniform(*x), rnd.uniform(*y), rnd.uniform(*z)), radio, f"b{i}")
            _caer(o, f, rebote=0.7)

    if tipo == "numero":
        t = texto3d(str(v.get("valor", "")), (0, -1.5, 3.4), 3.6)
        caida(t, 3.4, 1, fps, 10)
        sub = " ".join(str(x) for x in (v.get("unidad"), v.get("etiqueta")) if x)
        if sub:
            e = texto3d(sub, (0, -1.5, 1.2), 1.5, TURQ, nombre="etiqueta")
            caida(e, 1.2, int(1.5 * fps), fps, 8)
        lluvia(12, z=(12, 24), y=(-1, 3))
    elif tipo == "marcador":
        a, b = str(v.get("local", "")), str(v.get("visitante", ""))
        ga, gb = str(v.get("goles_local", "")), str(v.get("goles_visitante", ""))
        y = 4.0
        for k, (eq, gol) in enumerate(((a, ga), (b, gb))):
            x = -2.4 if k == 0 else 2.4
            g = texto3d(gol, (x, y, 7.2 + k * 1.5), 2.6, YELLOW, nombre=f"gol{k}")
            cuerpo(g, "PASSIVE", forma="CONVEX_HULL")
            g.rigid_body.kinematic = True
            g.keyframe_insert("location", frame=1)
            g.location = (x, y, 7.2)
            g.keyframe_insert("location", frame=int(0.5 * fps) + k * 4)
            if eq:
                texto3d(eq, (x, y, 9.1), 1.2, WHITE, nombre=f"eq{k}")
        if v.get("extra"):
            texto3d(str(v["extra"]), (0, y, 10.4), 1.1, TURQ, nombre="extra")
        if BALON.get(deporte) == "basquet":
            canasta((0, 1.6, 3.6))
            o, f = balon(deporte, (-4.5, -4, 1.2), 0.45)
            tiro(o, f, (-4.5, -4, 1.2), (0, 1.6, 4.25), int(0.35 * fps), int(1.25 * fps), 4.0)
        else:
            porteria((0, 2.5, 0))
            o, f = balon(deporte, (-2.5, -5, 0.45), 0.45)
            tiro(o, f, (-2.5, -5, 0.45), (0.8, 2.9, 1.6), int(0.35 * fps), int(1.05 * fps), 1.2)
    elif tipo == "comparacion":
        its = (v.get("items") or [{}, {}]) + [{}, {}]
        va, vb = its[0], its[1]
        na, nb = _num(va.get("valor", 5)), _num(vb.get("valor", 3))
        mx = max(na, nb, 1)
        for k, (n, col, lab) in enumerate(((na, TURQ, va.get("etiqueta", "")), (nb, YELLOW, vb.get("etiqueta", "")))):
            x = -2.2 if k == 0 else 2.2
            cuantos = max(1, min(9, round(9 * n / mx))) if mx > 12 else max(1, int(n))
            # tubo de vidrio invisible para que los balones se apilen en columna
            for dx, dy in ((-1.0, 0), (1.0, 0), (0, -1.0), (0, 1.0)):
                bpy.ops.mesh.primitive_cube_add(size=1, location=(x + dx * 0.62, dy * 0.62, 8))
                w = bpy.context.object; w.scale = (0.1 if dx else 1.3, 0.1 if dy else 1.3, 16); w.hide_render = True
                cuerpo(w, "PASSIVE", forma="BOX", rebote=0.1)
            for i in range(cuantos):
                o, f = balon(deporte, (x + rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 3 + i * 1.6 + k * 0.8), 0.45, f"c{k}{i}")
                _caer(o, f, rebote=0.3)
            t = texto3d(_fmt(va.get("valor") if k == 0 else vb.get("valor")), (x, -2.4, 2.3), 2.4, col, nombre=f"v{k}")
            caida(t, 2.3, int(1.0 * fps) + k * 5, fps, 7)
            if lab:
                e = texto3d(str(lab), (x, -2.4, 0.55), 1.0, WHITE, nombre=f"l{k}")
                cuerpo(e, "PASSIVE", forma="CONVEX_HULL")
    elif tipo == "linea_tiempo":
        hitos = [{"año": y} for y in v.get("anios", [])] or [{"año": ""}]
        n = len(hitos)
        for i, h in enumerate(hitos):
            x = (i - (n - 1) / 2) * 2.5
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, 1.6))
            d = bpy.context.object; d.scale = (0.5, 1.4, 3.2)
            d.data.materials.append(material(f"dom{i}", [TURQ, YELLOW, ORANGE][i % 3], 0.35))
            cuerpo(d, masa=2, rebote=0.1, friccion=0.6, forma="BOX")
            yr = h.get("año") or h.get("anio") or h.get("year") or ""
            t = texto3d(str(yr), (x, -1.2, 5.0), 1.1, YELLOW if i == n - 1 else WHITE, nombre=f"y{i}")
            caida(t, 5.0, 1 + i * int(0.35 * fps), fps, 6)
        o, f = balon(deporte, ((-(n - 1) / 2) * 2.5 - 4, 0, 3.5), 0.55)
        _caer(o, f, masa=3, rebote=0.4, empuje=(0.5, 0, 0.1))
    elif tipo == "cierre":
        lluvia(24, z=(6, 22), x=(-7, 7))
        texto3d("ENTY SPORTS", (0, 1.5, 3.2), 2.2, TURQ, nombre="marca")
    else:  # icono / pregunta
        obj = v.get("objeto") or v.get("icono") or "balon"
        if obj == "trofeo":
            o = trofeo((0, 0.5, 9)); cuerpo(o, masa=4, rebote=0.35, forma="CONVEX_HULL")
        else:
            o, f = balon(deporte, (0, 0.5, 10), 1.6)
            _caer(o, f, masa=2, rebote=0.72)
        if tipo == "pregunta":
            q = texto3d("?", (2.6, 0.5, 4.5), 5, YELLOW, nombre="pregunta")
            caida(q, 4.5, int(0.4 * fps), fps, 9)
        if v.get("texto"):
            tx = texto3d(str(v["texto"]), (0, -1.5, 6.2), 2.2, YELLOW, nombre="texto")
            caida(tx, 6.2, int(0.5 * fps), fps, 8)
        lluvia(6, z=(14, 22))


def _num(x) -> float:
    try:
        return float(str(x).replace(",", "").replace(" ", "").rstrip("%"))
    except ValueError:
        return 1.0


def _fmt(x) -> str:
    return str(x)


# ---------------------------------------------------------------- render

def render(v: dict, deporte: str, segundos: float, salida: Path, idx: int = 0, vertical=True, fps=30,
           muestras=24, campo_png: Path | None = None, escala=100, cuadros: list[int] | None = None) -> None:
    global _TEX
    limpiar()
    _TEX = _texturas()
    _tribuna(deporte)
    random.seed(idx)
    sc = bpy.context.scene
    sc.render.engine = os.getenv("ENTY3D_MOTOR", "CYCLES")
    sc.cycles.device = "CPU"
    sc.cycles.samples = muestras
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.use_motion_blur = os.getenv("ENTY3D_MBLUR", "1") == "1"
    sc.render.motion_blur_shutter = 0.5
    sc.cycles.diffuse_bounces = sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.06
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_prefilter = "FAST"
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = (1080, 1920) if vertical else (1920, 1080)
    sc.render.resolution_percentage = escala
    sc.render.fps = fps
    frames = max(2, int(round(segundos * fps)))
    sc.frame_start, sc.frame_end = 1, frames
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = 0.5
    cam = escenario(deporte, campo_png, vertical, idx)
    accion(v, deporte, frames, fps)
    movimiento_camara(cam, frames, idx)
    sc.rigidbody_world.point_cache.frame_start = 1
    sc.rigidbody_world.point_cache.frame_end = frames
    salida.mkdir(parents=True, exist_ok=True)
    quiero = set(cuadros) if cuadros else None
    ultimo = max(quiero) if quiero else frames
    for f in range(1, min(frames, ultimo) + 1):
        sc.frame_set(f)  # avanza las físicas en orden (también los cuadros que no se renderizan)
        if quiero is None or f in quiero:
            sc.render.filepath = str(salida / f"{f:05d}.png")
            bpy.ops.render.render(write_still=True)


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.escena3d")
    ap.add_argument("visual", help="JSON del visual de la escena")
    ap.add_argument("--deporte", default="futbol")
    ap.add_argument("--segundos", type=float, default=3.0)
    ap.add_argument("--salida", default="/tmp/escena3d")
    ap.add_argument("--idx", type=int, default=0)
    ap.add_argument("--horizontal", action="store_true")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--muestras", type=int, default=24)
    ap.add_argument("--escala", type=int, default=100)
    ap.add_argument("--campo")
    ap.add_argument("--cuadros", help="solo estos cuadros: 1,30,60 o un rango 31-75")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    render(json.loads(a.visual), a.deporte, a.segundos, Path(a.salida), a.idx, not a.horizontal, a.fps, a.muestras,
           Path(a.campo) if a.campo else None, a.escala,
           _lista(a.cuadros) if a.cuadros else None)


def _lista(txt: str) -> list[int]:
    if "-" in txt:
        a, b = map(int, txt.split("-"))
        return list(range(a, b + 1))
    return [int(x) for x in txt.split(",")]


if __name__ == "__main__":
    main()
