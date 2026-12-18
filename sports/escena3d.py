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


def _atardecer(deporte: str, idx: int) -> Path:
    """Cielo de atardecer con siluetas de gradas y luces: la escena al aire libre."""
    from PIL import Image, ImageDraw, ImageFilter
    out = TEX / f"atardecer_{idx % 4}.png"
    if out.exists():
        return out
    W, H = 1600, 900
    cielos = [((255, 140, 60), (90, 40, 120)), ((255, 190, 90), (40, 90, 170)),
              ((250, 110, 120), (50, 30, 90)), ((120, 200, 255), (30, 70, 160))]
    abajo, arriba = cielos[idx % 4]
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(arriba[c] + (abajo[c] - arriba[c]) * k) for c in range(3)))
    sol = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sol).ellipse((W * 0.62, H * 0.5, W * 0.62 + 220, H * 0.5 + 220), fill=255)
    im.paste((255, 235, 180), mask=sol.filter(ImageFilter.GaussianBlur(30)))
    rnd = random.Random(idx)
    x = 0
    while x < W:  # siluetas de gradas y torres de luz
        w = rnd.randint(120, 260); h = rnd.randint(140, 260)
        d.rectangle((x, H - h, x + w, H), fill=(30, 20, 50))
        x += w
    for tx in (W * 0.1, W * 0.45, W * 0.85):
        d.rectangle((tx, H * 0.35, tx + 14, H), fill=(25, 18, 40))
        for k in range(4):
            d.ellipse((tx - 30 + k * 18, H * 0.33, tx - 18 + k * 18, H * 0.33 + 14), fill=(255, 250, 220))
    im.save(out)
    return out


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
    if idx % 3 == 2:
        tribuna = _atardecer(deporte, idx)
    if tribuna.exists():
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 8.6, 6), rotation=(math.radians(90), 0, 0))
        b = bpy.context.object; b.scale = (44, 22, 1)
        b.data.materials.append(material("tribuna", (1, 1, 1), 0.9, imagen=tribuna, emision=0.0))
        nt = b.data.materials[0].node_tree
        bsdf = nt.nodes["Principled BSDF"]
        nt.links.new(nt.nodes["Image Texture"].outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.55 if idx % 3 != 2 else 0.9
        if idx % 3 == 1:  # la misma tribuna con otra luz de color
            tinte = nt.nodes.new("ShaderNodeMix"); tinte.data_type = "RGBA"; tinte.blend_type = "MULTIPLY"
            tinte.inputs["Factor"].default_value = 0.55
            tinte.inputs[7].default_value = (*LUCES[idx % len(LUCES)][1], 1)
            nt.links.new(nt.nodes["Image Texture"].outputs["Color"], tinte.inputs[6])
            nt.links.new(tinte.outputs[2], bsdf.inputs["Emission Color"])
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
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 2.2 if vertical else 3.2
    foco = bpy.data.objects.new("foco", None)
    bpy.context.collection.objects.link(foco)
    foco.location = (0, 0.3, 1.6)
    cam.data.dof.focus_object = foco
    mirar(cam, OBJETIVO)
    return cam


OBJETIVO = (0, 0, 3.0)


def mirar(cam, objetivo):
    cam.rotation_euler = (Vector(objetivo) - cam.location).to_track_quat("-Z", "Y").to_euler()


VERTICAL = True


def distancia_camara(ancho: float) -> float:
    """Lo más cerca posible sin cortar la acción: `ancho` = medio ancho de lo que debe verse."""
    if not VERTICAL:
        return 12.0
    return max(7.0, min(12.5, ancho / 0.34))


def movimiento_camara(cam, frames: int, idx: int, ancho: float = 3.0):
    """Cámara viva y cercana: se acerca girando alrededor de la acción, con otra toma en cada escena."""
    lado = 1 if idx % 2 else -1
    d = distancia_camara(ancho)
    tomas = [  # (inicio, final) como (distancia relativa, ángulo, altura)
        ((1.18, -0.16 * lado, 4.6), (1.0, 0.14 * lado, 3.2)),    # de frente, acercándose
        ((1.08, 0.5 * lado, 1.2), (1.0, 0.22 * lado, 1.8)),      # desde abajo, heroica
        ((1.15, -0.45 * lado, 8.0), (1.02, 0.1 * lado, 5.6)),    # desde arriba, girando
        ((1.06, 0.75 * lado, 3.4), (1.0, -0.25 * lado, 2.8)),    # paneo lateral grande
        ((0.82, 0.3 * lado, 2.4), (0.9, -0.1 * lado, 2.6)),      # toma cerrada, alejándose poco a poco
    ]
    a, b = tomas[idx % len(tomas)]
    obj = OBJETIVO if not VERTICAL else (0, 0.3, 3.3 if idx % len(tomas) == 1 else 2.6)
    for f, (rel, ang, alt) in ((1, a), (frames, b)):
        dist = rel * d
        cam.location = (math.sin(ang) * dist, -math.cos(ang) * dist, alt)
        mirar(cam, obj)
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


def aparecer(obj, f0: int, fps: int, giro=True) -> None:
    """El objeto surge desde el piso creciendo con rebote (nada cae del cielo)."""
    final = obj.scale.copy()
    rz = obj.rotation_euler.z
    for k, (esc, rot) in enumerate(((0.01, -0.9), (1.18, 0.12), (0.94, -0.04), (1.0, 0.0))):
        f = f0 + [0, int(0.28 * fps), int(0.42 * fps), int(0.55 * fps)][k]
        obj.scale = final * esc
        obj.keyframe_insert("scale", frame=f)
        if giro:
            obj.rotation_euler.z = rz + rot
            obj.keyframe_insert("rotation_euler", frame=f)
    obj.scale = final


ESCALA_Z = 1.0   # en horizontal el cuadro es más bajo: los textos van más abajo


def _texto_pop(txt, pos, tam, color, f0, fps, nombre):
    pos = (pos[0], min(pos[1], 0.6), 3.0 + (pos[2] - 3.0) * ESCALA_Z - (0.3 if VERTICAL else 0.0))
    t = texto3d(str(txt), pos, tam * (0.85 if ESCALA_Z < 1 else 1), color, nombre=nombre)
    aparecer(t, f0, fps)
    return t


def _pegar_a_mano(obj, p, f0: int, f1: int, lado="r", desfase=(0, 0, 0)):
    """El objeto sigue la mano del personaje entre f0 y f1 (para cargar el balón antes de soltarlo)."""
    sc = bpy.context.scene
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        obj.location = p.j[f"mano_{lado}"].matrix_world.translation + Vector(desfase)
        obj.keyframe_insert("location", frame=f)
    sc.frame_set(1)


def accion_deporte(deporte: str, frames: int, fps: int, f0: int = 1, x0: float = 0.0, marcar=True):
    """La jugada típica del deporte, contextual a la historia."""
    import sports.personaje3d as P
    tipo = BALON.get(deporte, "futbol")
    rnd = random.Random(deporte)
    if deporte in ("atletismo",):
        for i, x in enumerate((-2.6, 0.0, 2.6)):
            p = P.Personaje(f"corre{i}", (x0 + x, 7, 0), 2.3, equipo=i, seed=i + 3)
            P.correr(p, f0, frames, fps, (x0 + x, 7 - i * 0.6, 0), (x0 + x, -3.5 - (2 - i) * 0.8, 0), cadencia=2.5 + i * 0.12)
        return
    if deporte == "natacion":
        for i, x in enumerate((-2.6, 0.0, 2.6)):
            p = P.Personaje(f"nada{i}", (x0 + x, 6, 0.4), 2.3, equipo=i, seed=i + 5)
            P.nadar(p, f0, frames, fps, (x0 + x, 6 - i * 0.5, 0.4), (x0 + x, -2.5 - i * 0.4, 0.4), z_agua=0.45)
        return
    if deporte == "ciclismo":
        for i, y in enumerate((-1.0, 1.5)):
            p = P.Personaje(f"cicl{i}", (-6, y, 0), 2.0, equipo=i + 1, seed=i)
            bici, ruedas = P.bicicleta([(0.85, 0.1, 0.1), (0.1, 0.3, 0.9)][i])
            P.pedalear(p, bici, ruedas, f0, frames, fps, (-5.5 - i * 1.2, y, 0), (3.5 - i * 1.0, y, 0))
        return
    if tipo == "basquet":
        canasta((x0, 2.6, 5.2))
        p = P.Personaje("tirador", (x0 - 0.8, -1.2, 0), 2.3, equipo=1, seed=7, mira=math.pi)
        P.parado(p, f0, f0 + int(0.3 * fps), fps, mira=math.pi + 0.25)
        suelta = P.tirar_canasta(p, f0 + int(0.3 * fps), fps, (x0 - 0.8, -1.2), mira=math.pi + 0.25)
        P.parado(p, suelta + int(1.2 * fps), frames, fps, mira=math.pi, animo=1.0)
        o, fo = balon(deporte, (0, 0, 0), 0.42)
        _pegar_a_mano(o, p, 1, suelta, "r", (0.0, -0.1, 0.35))
        bpy.context.scene.frame_set(suelta)
        ini = tuple(p.j["mano_r"].matrix_world.translation + Vector((0, -0.1, 0.35)))
        bpy.context.scene.frame_set(1)
        tiro(o, fo, ini, (x0, 2.6, 5.75), suelta, suelta + int(0.75 * fps), 2.2)
        return
    if tipo in ("tenis", "beisbol", "golf"):
        p = P.Personaje("jugador", (x0 - 0.9, 0.2, 0), 2.3, equipo=2, seed=11, mira=-math.pi / 2)
        if tipo == "tenis":
            P.raqueta(p)
        else:
            P.bate(p, golf=tipo == "golf")
        P.parado(p, f0, f0 + int(0.4 * fps), fps, mira=-math.pi / 2)
        golpe = P.batear(p, f0 + int(0.4 * fps), fps, (x0 - 0.9, 0.2), -math.pi / 2)
        P.parado(p, golpe + int(0.9 * fps), frames, fps, mira=-math.pi / 2, animo=0.7)
        o, fo = balon(deporte, (0, 0, 0), 0.3 if tipo != "golf" else 0.2)
        llegada = (x0 + 0.6, -0.4, 1.8 if tipo != "golf" else 0.2)
        if tipo == "golf":
            o.location = llegada
            o.keyframe_insert("location", frame=1)
        else:
            for f in range(1, golpe + 1):
                k = max(0.0, (f - (golpe - int(0.5 * fps))) / (0.5 * fps))
                o.location = Vector((x0 + 9, 3, 2.5)).lerp(Vector(llegada), min(k, 1.0))
                o.keyframe_insert("location", frame=f)
        cuerpo(o, masa=0.3, rebote=0.6, forma="SPHERE")
        o.rigid_body.kinematic = True
        o.rigid_body.keyframe_insert("kinematic", frame=golpe)
        for f in range(golpe, golpe + int(1.2 * fps)):
            k = (f - golpe) / fps
            o.location = Vector(llegada) + Vector((-9 * k, 6 * k, 9 * k - 4.9 * k * k))
            o.keyframe_insert("location", frame=f)
        return
    # fútbol, americano, hockey, voleibol y general: patada a gol
    porteria((x0, 3.4, 0))
    p = P.Personaje("pateador", (x0 - 2.8, -5.5, 0), 2.3, equipo=0, seed=4)
    o, fo = balon(deporte, (x0 - 0.4, -1.6, 0.42), 0.42)
    contacto = P.patear(p, f0, fps, (x0 - 2.8, -5.5, 0), (x0 - 0.4, -1.6, 0), 0.0)
    P.parado(p, contacto + int(0.8 * fps), frames, fps, animo=1.0, mira=math.pi)
    tiro(o, fo, (x0 - 0.4, -1.6, 0.42), (x0 + 1.4, 3.2, 1.9), contacto, contacto + int(0.45 * fps), 0.8)


def accion(v: dict, deporte: str, frames: int, fps: int):
    import sports.personaje3d as P
    tipo = v.get("tipo", "icono")
    ancho_dep = ANCHO_DEPORTE.get(deporte, ANCHO_DEPORTE.get(BALON.get(deporte, ""), 3.0))
    if tipo == "numero":
        _numero_con_unidad(str(v.get("valor", "")), str(v.get("unidad") or ""), (0, 0.6, 8.8), 3.4, fps)
        if v.get("etiqueta"):
            _texto_pop(v["etiqueta"], (0, 0.6, 6.3), 1.9, WHITE, int(0.6 * fps), fps, "etiqueta")
        accion_deporte(deporte, frames, fps)
        return ancho_dep
    elif tipo == "marcador":
        a, b = str(v.get("local", "")), str(v.get("visitante", ""))
        ga, gb = str(v.get("goles_local", "")), str(v.get("goles_visitante", ""))
        for k, (eq, gol) in enumerate(((a, ga), (b, gb))):
            x = -2.6 if k == 0 else 2.6
            _texto_pop(gol, (x, 2.5, 8.6), 3.0, YELLOW, int(0.2 * fps) + k * 5, fps, f"gol{k}")
            if eq:
                _texto_pop(eq, (x, 2.5, 10.7), 1.9, WHITE, int(0.4 * fps) + k * 5, fps, f"eq{k}")
        if v.get("extra"):
            _texto_pop(v["extra"], (0, 2.5, 5.9), 1.8, TURQ, int(0.6 * fps), fps, "extra")
        accion_deporte(deporte, frames, fps)
        return max(ancho_dep, 3.7)
    elif tipo == "comparacion":
        its = (v.get("items") or [{}, {}]) + [{}, {}]
        va, vb = its[0], its[1]
        na, nb = _num(va.get("valor", 5)), _num(vb.get("valor", 3))
        personas = na == int(na) and nb == int(nb) and 0 < na <= 12 and 0 < nb <= 12
        mx = max(na, nb, 1)
        filas = max(math.ceil(na / 3), math.ceil(nb / 3)) if personas else 0
        escalon = material("escalon", (0.85, 0.85, 0.9), 0.5)
        for k, (it, n, col) in enumerate(((va, na, TURQ), (vb, nb, YELLOW))):
            x = (-1.85 if k == 0 else 1.85) if personas else (-2.0 if k == 0 else 2.0)
            if personas:  # equipos de verdad: llegan corriendo y se acomodan en gradas, una fila más alta que otra
                for fila in range(1, math.ceil(n / 3)):
                    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0.6 + fila * 1.0, fila * 0.3))
                    e = bpy.context.object; e.scale = (3.1, 1.0, fila * 0.6)
                    e.data.materials.append(escalon)
                for i in range(int(n)):
                    fila, colu = divmod(i, 3)
                    destino = (x + (colu - 1) * 0.95, 0.6 + fila * 1.0, fila * 0.6)
                    p = P.Personaje(f"eq{k}_{i}", (x * 3, 9, 0), 1.6, equipo=k, seed=i + 10 * k)
                    fi = 1 + i * int(0.12 * fps)
                    P.correr(p, 1, fi + int(0.7 * fps), fps, (x * 2.2, 8, 0), destino)
                    P.parado(p, fi + int(0.7 * fps) + 1, frames, fps, mira=0.0, animo=0.6 if k == 0 else 0.0)
                    if fi > 1:
                        for f in range(1, fi):
                            p.pose(f, pos=Vector((x * 2.2, 9, p.alto_cadera)))
            else:  # columnas que crecen desde el piso
                h = 1 + 6 * n / mx
                bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 1.0, 0))
                c = bpy.context.object
                c.data.materials.append(material(f"col{k}", col, 0.35))
                h = 0.8 + 4.2 * n / mx
                for f, z in ((1, 0.01), (int(1.0 * fps) + k * 6, h * 1.05), (int(1.25 * fps) + k * 6, h)):
                    c.scale = (1.5, 1.5, z); c.location.z = z / 2
                    c.keyframe_insert("scale", frame=f); c.keyframe_insert("location", frame=f)
                p = P.Personaje(f"ve{k}", (x + (-1.25 if k == 0 else 1.25), -0.6, 0), 1.8, equipo=k, seed=k)
                P.parado(p, 1, frames, fps, mira=0.0, animo=0.8 if n >= mx else 0.0)
            arriba = (filas * 0.6 + 2.2) if personas else (0.8 + 4.2 * n / mx)
            zv = max(arriba + 2.9, 8.2)
            _texto_pop(_fmt(it.get("valor", "")), (x, 0.6, zv), 2.8, col, int(0.9 * fps) + k * 6, fps, f"v{k}")
            if it.get("etiqueta"):
                _texto_pop(it["etiqueta"], (x, 0.6, zv - 2.3), 1.8, WHITE, int(1.1 * fps) + k * 6, fps, f"l{k}")
        return 3.4 if personas else 3.0
    elif tipo == "linea_tiempo":
        anios = [str(y) for y in v.get("anios", [])] or [""]
        n = len(anios)
        paso = 2.3 if VERTICAL else 2.8
        xs = [(i - (n - 1) / 2) * paso for i in range(n)]
        p = P.Personaje("viajero", (xs[0] - 4, -1.0, 0), 2.0, equipo=1, seed=2)
        P.correr(p, 1, frames, fps, (xs[0] - 4.5, -1.2, 0), (xs[-1] + 2.5, -1.2, 0), cadencia=2.2)
        for i, (x, yr) in enumerate(zip(xs, anios)):
            llega = int((x - (xs[0] - 4.5)) / ((xs[-1] + 2.5) - (xs[0] - 4.5)) * frames)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.55, depth=1, location=(x, 1.3, 0))
            c = bpy.context.object
            c.data.materials.append(material(f"pil{i}", [TURQ, YELLOW, ORANGE][i % 3], 0.35))
            h = 2.2 + i * 0.9
            for f, z in ((1, 0.01), (max(2, llega - 8), 0.01), (llega + 4, h * 1.08), (llega + 10, h)):
                c.scale = (1, 1, z); c.location.z = z / 2
                c.keyframe_insert("scale", frame=f); c.keyframe_insert("location", frame=f)
            _texto_pop(yr, (x, 1.3, h + 1.8 + 0.8 * (i % 2)), 1.7, YELLOW if i == n - 1 else WHITE, max(1, llega), fps, f"y{i}")
        return (n - 1) / 2 * paso + 1.3
    elif tipo == "cierre":
        for i, x in enumerate((-2.1, 0, 2.1)):
            p = P.Personaje(f"fest{i}", (x, 0.5, 0), 2.1, equipo=i, seed=20 + i)
            P.parado(p, 1, frames, fps, mira=0.0, animo=1.0)
        _texto_pop("ENTY SPORTS", (0, 0.6, 7.6), 1.9, YELLOW, int(0.3 * fps), fps, "marca")
        return 3.0
    else:  # icono / pregunta
        obj = v.get("objeto") or v.get("icono") or "balon"
        if tipo == "pregunta":
            p = P.Personaje("piensa", (-1.2, 0, 0), 2.4, equipo=0, seed=1)
            P.pensar(p, 1, frames, fps)
            _texto_pop("?", (1.5, 1.0, 5.6), 4.2, YELLOW, int(0.3 * fps), fps, "pregunta")
            o, fo = balon(deporte, (1.0, -1.5, 0.45), 0.45)
        elif obj == "trofeo":
            p = P.Personaje("campeon", (0, 0, 0), 2.4, equipo=1, seed=9)
            P.parado(p, 1, frames, fps, mira=0.0, animo=0.8)
            o = trofeo((0, 0, 0), 0.55)
            _pegar_a_mano(o, p, 1, frames, "r", (0.25, 0, 0.2))
            for i, x in enumerate((-2.2, 2.2)):
                q = P.Personaje(f"apl{i}", (x, 1.5, 0), 1.9, equipo=1, seed=30 + i)
                P.parado(q, 1, frames, fps, mira=0.0, animo=0.6)
        elif obj == "bandera_meta" or deporte == "atletismo":
            accion_deporte("atletismo", frames, fps)
            meta = material("meta", (0.95, 0.95, 0.95), 0.6)
            for x in (-3.7, 3.7):
                bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=5.5, location=(x, -2.0, 2.75))
                bpy.context.object.data.materials.append(meta)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -2.0, 5.3))
            ban = bpy.context.object; ban.scale = (7.4, 0.1, 0.7)
            ban.data.materials.append(material("cuadros", (0.05, 0.05, 0.05), 0.6, imagen=_cuadros()))
        else:
            accion_deporte(deporte, frames, fps)
        if v.get("texto"):
            _texto_pop(v["texto"], (0, 0.6, 8.0), 2.6, YELLOW, int(0.4 * fps), fps, "texto")
        if tipo == "pregunta":
            return 2.6
        if obj == "trofeo":
            return 2.8
        if obj == "bandera_meta" or deporte == "atletismo":
            return 3.4
        return ancho_dep


ANCHO_DEPORTE = {'atletismo': 3.3, 'natacion': 3.3, 'ciclismo': 2.8, 'basquet': 2.2, 'tenis': 2.2, 'beisbol': 2.2, 'golf': 2.2}


def _numero_con_unidad(valor: str, unidad: str, pos, tam, fps):
    """El número grande y su unidad al lado (a 60% del tamaño), centrados juntos."""
    MAX = 4.6 if VERTICAL else 9.0  # ancho que cabe en el cuadro
    num = _texto_pop(valor, pos, tam, YELLOW, int(0.2 * fps), fps, "numero")
    if num.dimensions.x > MAX:  # número muy largo: más chico para que no se corte
        tam *= MAX / num.dimensions.x
        bpy.data.objects.remove(num, do_unlink=True)
        num = _texto_pop(valor, pos, tam, YELLOW, int(0.2 * fps), fps, "numero")
    if not unidad:
        return
    uni = _texto_pop(unidad, pos, tam * 0.6, TURQ, int(0.45 * fps), fps, "unidad")
    wn, wu, sep = num.dimensions.x, uni.dimensions.x, tam * 0.18
    total = wn + sep + wu
    if total > MAX:  # no cabe al lado: todo un poco más chico, pero siempre juntos
        k = MAX / total
        for o in (num, uni):
            bpy.data.objects.remove(o, do_unlink=True)
        tam *= k
        num = _texto_pop(valor, pos, tam, YELLOW, int(0.2 * fps), fps, "numero")
        uni = _texto_pop(unidad, pos, tam * 0.6, TURQ, int(0.45 * fps), fps, "unidad")
        wn, wu, sep = num.dimensions.x, uni.dimensions.x, tam * 0.18
        total = wn + sep + wu
    num.location.x = pos[0] - total / 2 + wn / 2
    uni.location.x = pos[0] + total / 2 - wu / 2
    uni.location.z = num.location.z - tam * 0.2  # alineada con la base del número


def _cuadros() -> Path:
    from PIL import Image, ImageDraw
    p = TEX / "cuadros.png"
    if not p.exists():
        im = Image.new("RGB", (640, 64), "white"); d = ImageDraw.Draw(im)
        for i in range(20):
            for j in range(2):
                if (i + j) % 2:
                    d.rectangle((i * 32, j * 32, i * 32 + 31, j * 32 + 31), fill="black")
        im.save(p)
    return p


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
    global ESCALA_Z
    ESCALA_Z = 0.62
    global VERTICAL
    VERTICAL = vertical
    cam = escenario(deporte, campo_png, vertical, idx)
    ancho = accion(v, deporte, frames, fps)
    movimiento_camara(cam, frames, idx, ancho or 3.0)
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
