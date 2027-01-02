"""Escenas 3D con físicas reales para Enty Sports (Blender / bpy, render con Cycles en CPU).

Corre con el Python que tiene `bpy` (3.11):  python -m sports.escena3d '{"tipo": "numero", ...}' --salida /tmp/x
Cada escena actúa lo que dice la narración (su campo "visual"):
  numero        → el número sale del piso mientras se ve la jugada del deporte (tiro, gol, carrera…)
  marcador      → el marcador y la jugada
  comparacion   → dos equipos que llegan corriendo a sus gradas, o dos columnas que crecen
  linea_tiempo  → un caminante pasa junto a pilares que suben con cada año
  icono/pregunta→ la jugada, el campeón con su trofeo o alguien pensando
  cierre        → festejo con la marca
Las carreras (a pie, en bici o nadando) se filman en travelling: los atletas van frente a la cámara y la pista,
las gradas y los banderines pasan hacia atrás a su velocidad real. La gravedad y las velocidades están a la
escala de los personajes (ver sports/tiempos.py) para que nada flote ni patine.
Nada de texto en idioma: solo números, años y siglas, igual que en 2D.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from sports import tiempos as T

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "assets" / "sports" / "fonts" / "Anton-Regular.ttf"
TEX = Path(f"/tmp/enty3d_tex_{os.getpid()}")

NAVY = (0.012, 0.03, 0.09)
TURQ = (0.01, 0.58, 0.46)
YELLOW = (1.0, 0.58, 0.05)
WHITE = (0.72, 0.72, 0.74)
ORANGE = (1.0, 0.2, 0.03)
RED = (0.75, 0.04, 0.04)

BALON = T.BALON
RADIO_BALON = {"tenis": 0.19, "beisbol": 0.19, "golf": 0.14, "hockey": 0.2}   # las chicas, de su tamaño (el resto 0.42-0.45)


# ---------------------------------------------------------------- utilidades de Blender

def curvas(obj) -> list:
    """Las curvas de animación de un objeto, en Blender 4.2 y en 5.x (que guarda las curvas por «slot»)."""
    ad = obj.animation_data
    if not ad or not ad.action:
        return []
    if hasattr(ad.action, "fcurves") and bpy.app.version < (5, 0, 0):
        return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb.fcurves) if cb else []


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


# Cuánto se alarga el telón a cada lado, en anchos de 44. Con 0.5 llegaba a x = ±44 y en los largos (16:9) el paneo
# lateral, de 43 grados, enseñaba la orilla y el vacío de atrás (revisión del 23 dic): hacen falta unos 80.
TELON_LADOS = 1.5


def _ampliar(img: Path, arriba: float = 0.6, lados: float = 0.0) -> Path:
    """Copia del fondo con más cielo arriba (continúa su última fila) y, si se pide, más ancho a los lados
    (reflejado), para que la cámara nunca vea el borde del telón ni el vacío de atrás."""
    from PIL import Image, ImageOps
    out = img.with_name(f"{img.stem}_amp{int(arriba * 100)}_{int(lados * 100)}.png")
    if out.exists():
        return out
    im = Image.open(img).convert("RGB")
    w, h = im.size
    if lados:
        extra = int(w * lados)
        ancho = Image.new("RGB", (w + 2 * extra, h))
        espejo = ImageOps.mirror(im)
        n = math.ceil(lados)
        for k in range(-n, n + 1):       # original al centro y copias que alternan espejo y original a cada lado
            ancho.paste(espejo if k % 2 else im, (extra + k * w, 0))
        im, w = ancho, w + 2 * extra
    alto = int(h * arriba)
    final = Image.new("RGB", (w, h + alto))
    final.paste(im.crop((0, 0, w, 1)).resize((w, alto)), (0, 0))
    final.paste(im, (0, alto))
    final.save(out)
    return out


def _atardecer(deporte: str, idx: int) -> Path:
    """Cielo de atardecer con siluetas de gradas y luces: la escena al aire libre."""
    from PIL import Image, ImageDraw, ImageFilter
    out = TEX / f"atardecer_{idx % 4}.png"
    if out.exists():
        return out
    W, H = 1600, 900
    # ningún cielo es amarillo claro: ahí se perdían los textos amarillos y blancos
    cielos = [((255, 140, 60), (90, 40, 120)), ((232, 118, 70), (38, 66, 150)),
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
    alto_torre = H * 0.58   # torres bajas, apenas sobre las gradas: altas cruzaban por detrás de los números
    for tx in (W * 0.1, W * 0.45, W * 0.85):
        d.rectangle((tx, alto_torre, tx + 14, H), fill=(25, 18, 40))
        for k in range(4):
            d.ellipse((tx - 30 + k * 18, alto_torre - H * 0.02, tx - 18 + k * 18, alto_torre - H * 0.02 + 14), fill=(255, 250, 220))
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
    curve.space_character = 1.1   # con el grosor y la perspectiva, las letras de Anton se encimaban
    curve.space_word = 1.7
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
    o["texto"] = 1   # la cámara se acomoda para que ningún texto quede cortado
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
    # la red frena el balón: una pared invisible detrás del aro le quita el vuelo y lo deja caer derecho
    bpy.ops.mesh.primitive_cube_add(size=1, location=(pos[0], pos[1] + 0.72, pos[2] - 0.75))
    freno = bpy.context.object; freno.scale = (1.9, 0.06, 1.3); freno.hide_render = True
    cuerpo(freno, "PASSIVE", forma="BOX", rebote=0.05, friccion=0.9)
    return aro


def porteria(pos, ancho=7.0, alto=2.6, fondo=1.2):
    """Portería con postes, travesaño y una red de verdad: malla de hilos (fondo y techo) que se deforma cuando
    entra el balón (ver `gol_en_red`). Regresa lo que necesita el gol: la red de fondo y su gancho."""
    poste = material("poste", (0.95, 0.95, 0.95), 0.3)
    for x in (-ancho / 2, ancho / 2):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=alto, location=(pos[0] + x, pos[1], pos[2] + alto / 2))
        p = bpy.context.object; p.data.materials.append(poste); cuerpo(p, "PASSIVE", forma="CYLINDER")
    bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=ancho, location=(pos[0], pos[1], pos[2] + alto),
                                        rotation=(0, math.radians(90), 0))
    p = bpy.context.object; p.data.materials.append(poste); cuerpo(p, "PASSIVE", forma="CYLINDER")
    hilo = material("redp", (1, 1, 1), 0.9)

    def malla(nombre, loc, rot, sx, sy, nx, ny):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=nx, y_subdivisions=ny, size=1, location=loc, rotation=rot)
        r = bpy.context.object
        r.name = nombre
        r.scale = (sx, sy, 1)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        r.data.materials.append(hilo)
        r["sin_choque"] = 1
        return r

    red = malla("red_fondo", (pos[0], pos[1] + fondo, pos[2] + alto / 2), (math.radians(90), 0, 0), ancho, alto,
                int(ancho / 0.16), int(alto / 0.16))
    techo = malla("red_techo", (pos[0], pos[1] + fondo / 2, pos[2] + alto), (0, 0, 0), ancho, fondo,
                  int(ancho / 0.16), int(fondo / 0.16))
    lados = [malla(f"red_lado{k}", (pos[0] + sx * ancho / 2, pos[1] + fondo / 2, pos[2] + alto / 2),
                   (0, math.radians(90), 0), alto, fondo, int(alto / 0.16), int(fondo / 0.16)) for k, sx in ((0, -1), (1, 1))]
    # gancho: arrastra la red alrededor del punto donde pega el balón (se anima en gol_en_red)
    gancho = bpy.data.objects.new("red_gancho", None)
    bpy.context.collection.objects.link(gancho)
    gancho.location = red.location.copy()
    h = red.modifiers.new("gancho", "HOOK")
    h.object = gancho
    h.falloff_type = "SMOOTH"
    h.falloff_radius = 1.5
    h.vertex_indices_set(list(range(len(red.data.vertices))))
    h.center = red.location.copy()
    for r in (red, techo, *lados):
        w = r.modifiers.new("hilos", "WIREFRAME")
        w.thickness = 0.022
        w.use_even_offset = False
    # la física de los demás tiros sigue usando un fondo invisible
    bpy.ops.mesh.primitive_cube_add(size=1, location=(pos[0], pos[1] + fondo + 0.1, pos[2] + alto / 2))
    back = bpy.context.object; back.scale = (ancho, 0.1, alto); back.hide_render = True
    cuerpo(back, "PASSIVE", forma="BOX", rebote=0.1)
    return {"red": red, "gancho": gancho, "y_red": pos[1] + fondo, "y_linea": pos[1], "pos": pos, "ancho": ancho,
            "alto": alto}


def gol_en_red(o, info: dict, desde, hasta, f0: int, vuelo: float, fps: int, frames: int, radio: float) -> int:
    """Gol que se ve real, sin física que lo atraviese: el balón vuela en parábola hasta la línea, entra, empuja la
    red (que se estira y frena el balón), la red regresa con un vaivén que se apaga, y el balón cae dentro de la
    portería y bota hasta quedarse quieto. Regresa el cuadro en que el balón toca la red."""
    n = max(2, int(round(vuelo * fps)))
    f1 = f0 + n
    for f in range(f0, f1 + 1):
        k = (f - f0) / n
        o.location = T.balistica(desde, hasta, (f - f0) / fps, n / fps)
        o.rotation_euler = (k * 9, k * 4, 0)
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    # velocidad al cruzar la línea
    a = Vector(T.balistica(desde, hasta, (n - 1) / fps, n / fps))
    b = Vector(hasta)
    v = (b - a) * fps
    y_toca = info["y_red"] - radio
    t_toca = max(1, int(round(max(0.0, y_toca - b.y) / max(v.y, 1.0) * fps)))
    pos = b.copy()
    gancho, red = info["gancho"], info["red"]
    centro0 = gancho.location.copy()
    gancho.keyframe_insert("location", frame=1)
    gancho.keyframe_insert("location", frame=f1 + t_toca)
    f = f1
    for k in range(1, t_toca + 1):                       # de la línea a la red, con la velocidad que traía
        f = f1 + k
        pos = b + v * (k / fps)
        pos.y = min(pos.y, y_toca)
        pos.z = max(radio, pos.z)
        o.location = pos; o.rotation_euler = (9 + k * 0.4, 4, 0)
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    toca = f
    impacto = Vector((pos.x, info["y_red"], pos.z))
    h = red.modifiers["gancho"]
    h.center = impacto                                   # la red se estira alrededor de donde pegó
    gancho.location = centro0
    estira = min(1.1, 0.12 * v.length)                   # cuánto se embolsa la red
    dur_frena, dur_vaiven = 0.16, 0.9
    nf = int(dur_frena * fps)
    for k in range(1, nf + 1):                           # la red frena el balón (desaceleración suave)
        u = k / nf
        d = estira * (1 - (1 - u) ** 2)
        gancho.location = centro0 + Vector((0, d, 0))
        gancho.keyframe_insert("location", frame=toca + k)
        o.location = Vector((impacto.x, y_toca + d, pos.z - 0.1 * u))
        o.keyframe_insert("location", frame=toca + k)
    fr = toca + nf
    z0, y0 = pos.z - 0.1, y_toca + estira
    vz, vy = 0.0, -0.8 * estira / dur_frena * 0.35       # la red lo devuelve un poco hacia afuera
    z, y = z0, y0
    nv = int(dur_vaiven * fps)
    for k in range(1, frames - fr + 1):                  # la red regresa con vaivén y el balón cae y bota
        ff = fr + k
        if k <= nv:
            u = k / fps
            gancho.location = centro0 + Vector((0, estira * math.exp(-5.0 * u) * math.cos(2 * math.pi * 2.2 * u), 0))
            gancho.keyframe_insert("location", frame=ff)
        vz -= T.G / fps
        z += vz / fps
        y += vy / fps
        vy *= 0.94
        y = max(info["y_linea"] + radio + 0.3, min(y, info["y_red"] - radio * 0.6))
        if z < radio:
            z = radio
            vz = -vz * 0.45 if abs(vz) > 0.6 else 0.0
        o.location = Vector((impacto.x, y, z))
        o.rotation_euler = (9 + 0.4 * t_toca + (ff - toca) * 0.08 * (1 if vz else 0.2), 4, 0)
        o.keyframe_insert("location", frame=ff); o.keyframe_insert("rotation_euler", frame=ff)
        if ff >= frames:
            break
    if fr + nv <= frames:
        gancho.location = centro0
        gancho.keyframe_insert("location", frame=fr + nv + 1)
    return toca


def postes_americano(pos, ancho=5.0, travesano=3.0, alto=7.6):
    """Postes de gol de campo: un pie, el travesaño y dos postes altos. El balón pasa entre ellos, sin red."""
    m = material("postes_americano", (0.93, 0.93, 0.96), 0.3)
    piezas = [((pos[0], pos[1], travesano / 2), travesano, (0, 0, 0), 0.13),
              ((pos[0], pos[1], travesano), ancho, (0, math.radians(90), 0), 0.11)]
    piezas += [((pos[0] + x, pos[1], (travesano + alto) / 2), alto - travesano, (0, 0, 0), 0.1) for x in (-ancho / 2, ancho / 2)]
    for loc, largo, rot, radio in piezas:
        bpy.ops.mesh.primitive_cylinder_add(radius=radio, depth=largo, location=loc, rotation=rot)
        bpy.context.object.data.materials.append(m)


def red_voleibol(x: float, y0: float, y1: float, abajo=2.8, arriba=5.0, sesgo=0.9):
    """Red de voleibol casi de perfil: se aleja de la cámara a lo largo de y, un poco sesgada (la punta de cerca
    más a la izquierda) para que se vea la malla y no solo dos postes. Banda blanca arriba y un poste en cada
    punta. El jugador remata desde la izquierda hacia la derecha."""
    poste = material("poste_voleibol", (0.2, 0.25, 0.4), 0.4)
    puntas = ((x - sesgo, y0), (x + sesgo, y1))
    for px, py in puntas:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=arriba + 0.15, location=(px, py, (arriba + 0.15) / 2))
        bpy.context.object.data.materials.append(poste)
    largo = math.hypot(2 * sesgo, y1 - y0)
    giro = math.atan2(y1 - y0, 2 * sesgo)
    centro = (x, (y0 + y1) / 2)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(*centro, (abajo + arriba) / 2), rotation=(math.radians(90), 0, giro))
    r = bpy.context.object
    r.scale = (largo, arriba - abajo, 1)
    r.data.materials.append(material("red_voleibol", (1, 1, 1), 0.9))
    sub = r.modifiers.new("sub", "SUBSURF"); sub.subdivision_type = "SIMPLE"
    sub.levels = sub.render_levels = 4
    w = r.modifiers.new("red", "WIREFRAME"); w.thickness = 0.03
    bpy.ops.mesh.primitive_cube_add(size=1, location=(*centro, arriba), rotation=(0, 0, giro))
    banda = bpy.context.object
    banda.scale = (largo, 0.05, 0.16)
    banda.data.materials.append(material("banda_voleibol", (0.96, 0.96, 0.96), 0.6))


Y_RED_TENIS = T.Y_RED_TENIS   # la red de tenis cruza la cancha ahí (la línea pintada del piso va en el mismo sitio)


def red_tenis(y: float = Y_RED_TENIS, ancho: float = 24.0, alto: float = 2.0) -> None:
    """Red de tenis de frente a la cámara, de lado a lado de la cancha: malla oscura, banda blanca arriba, la cinta
    del centro y un poste en cada punta. Queda a la cintura de los jugadores, como la de verdad."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=int(ancho / 0.17), y_subdivisions=int(alto / 0.17), size=1,
                                    location=(0, y, alto / 2), rotation=(math.radians(90), 0, 0))
    r = bpy.context.object
    r.data.transform(Matrix.Diagonal((ancho, alto, 1.0, 1.0)))   # en la malla, para que los hilos salgan parejos
    r.data.materials.append(material("red_tenis", (0.03, 0.04, 0.06), 0.8))
    w = r.modifiers.new("red", "WIREFRAME"); w.thickness = 0.022
    blanco = material("banda_tenis", (0.96, 0.96, 0.96), 0.6)
    for pos, escala in (((0, y, alto), (ancho, 0.05, 0.2)), ((0, y, alto / 2), (0.14, 0.04, alto))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
        bpy.context.object.scale = escala
        bpy.context.object.data.materials.append(blanco)
    poste = material("poste_tenis", (0.12, 0.2, 0.16), 0.4)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=alto + 0.25, location=(sx * ancho / 2, y, (alto + 0.25) / 2))
        bpy.context.object.data.materials.append(poste)


# ---------------------------------------------------------------- escenario

# ---------------------------------------------------------------- mundo móvil (travelling)

CARRILES = (-1.5, 0.7, 2.9)       # y de cada atleta (el más cercano a la cámara primero)
MOSAICO_PISO, ANCHO_PISO = 12.0, 26.0
MOSAICO_GRADAS, ALTO_GRADAS = 32.0, 16.0


def _mosaico_piso(deporte: str) -> Path:
    """Tira de pista / carretera / alberca que se repite a lo largo de la carrera (x = avance, y = ancho)."""
    from PIL import Image, ImageDraw
    out = TEX / f"mosaico_{deporte}.png"
    if out.exists():
        return out
    W, H = 1024, 2048
    ux, uy = W / MOSAICO_PISO, H / ANCHO_PISO
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    rnd = random.Random(deporte)

    def py(y):   # y del mundo (centro del piso en y = -2) → pixel
        return int(H - (y + 2 + ANCHO_PISO / 2) * uy)

    def franja(y0, y1, col):
        d.rectangle((0, py(y1), W, py(y0)), fill=col)

    blanco = (238, 240, 244)
    lineas = [CARRILES[0] - 3.3, CARRILES[0] - 1.1, CARRILES[0] + 1.1, CARRILES[1] + 1.1, CARRILES[2] + 1.1,
              CARRILES[2] + 3.3]
    if deporte == "ciclismo":
        for k in range(4):   # pasto en bandas (se ve pasar)
            d.rectangle((k * W // 4, 0, (k + 1) * W // 4, H), fill=(52, 128, 62) if k % 2 else (60, 142, 70))
        franja(-4.3, 5.3, (72, 76, 86))
        for _ in range(2600):   # grano del asfalto
            x, y = rnd.randrange(W), rnd.randrange(py(5.3), py(-4.3))
            c = rnd.choice((62, 66, 82, 88))
            d.point((x, y), fill=(c, c + 3, c + 10))
        for y in (-4.3, 5.1):
            franja(y, y + 0.2, blanco)
        for x0 in (0, W // 2):   # línea central discontinua
            d.rectangle((x0 + W // 16, py(0.6), x0 + W // 16 + int(3 * ux), py(0.4)), fill=(250, 220, 90))
    elif deporte == "natacion":
        franja(-15, 11, (128, 146, 160))                     # orilla de losetas (el mismo gris de las escenas de pie)
        for x in range(0, W, int(ux)):
            d.line((x, 0, x, H), fill=(98, 116, 130), width=3)
        franja(lineas[0], lineas[-1], (28, 128, 198))        # agua
        for _ in range(140):                                 # reflejos claros
            x, y = rnd.randrange(W), rnd.randrange(py(lineas[-1]), py(lineas[0]))
            l = rnd.randint(30, 90)
            d.line((x, y, x + l, y + rnd.randint(-4, 4)), fill=(70, 168, 226), width=3)
        for yc in CARRILES:                                  # línea del fondo de cada carril
            franja(yc - 0.14, yc + 0.14, (18, 62, 120))
            d.rectangle((0, py(yc + 0.6), int(0.28 * ux), py(yc - 0.6)), fill=(18, 62, 120))
        for y in lineas:                                     # corcheras de boyas
            for k in range(int(MOSAICO_PISO / 0.5)):
                cx = int((k + 0.5) * 0.5 * ux)
                col = (250, 205, 60) if (k // 4) % 2 else (228, 62, 62)
                d.ellipse((cx - 13, py(y) - 13, cx + 13, py(y) + 13), fill=col)
    else:                                                    # pista de atletismo
        franja(-15, 11, (176, 62, 50))
        for k in range(2):                                   # dos tonos por tramo (se ve pasar)
            d.rectangle((k * W // 2, py(lineas[-1]), (k + 1) * W // 2, py(lineas[0])),
                        fill=(194, 72, 56) if k else (186, 67, 53))
        franja(lineas[-1], 11, (44, 132, 66))                # pasto del centro, en bandas
        for k in range(4):
            if k % 2:
                d.rectangle((k * W // 4, py(11), (k + 1) * W // 4, py(lineas[-1])), fill=(52, 146, 74))
        for y in lineas:
            franja(y - 0.07, y + 0.07, blanco)
        for y0, y1 in zip(lineas, lineas[1:]):               # marcas cruzadas en cada carril
            d.rectangle((int(0.4 * ux), py(y1 - 0.55), int(0.62 * ux), py(y0 + 0.55)), fill=blanco)
            d.rectangle((W // 2 + int(0.4 * ux), py(y0 + 0.5), W // 2 + int(0.9 * ux), py(y0 + 0.28)), fill=(250, 220, 90))
    im.save(out)
    return out


def _mosaico_gradas(deporte: str, idx: int) -> Path:
    """Gradas llenas con vallas y torres de luz, sin costuras al repetirse."""
    from PIL import Image, ImageDraw, ImageFilter
    out = TEX / f"gradas_{deporte}_{idx % 3}.png"
    if out.exists():
        return out
    W, H = 2048, 1024
    u = W / MOSAICO_GRADAS
    acento = {"atletismo": (255, 122, 48), "natacion": (40, 170, 230), "ciclismo": (250, 205, 60)}.get(deporte, (25, 200, 180))
    cielos = [((8, 10, 40), (44, 22, 78)), ((70, 40, 110), (250, 140, 80)), ((14, 30, 80), (60, 120, 190))]
    arriba, abajo = cielos[idx % 3]
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = min(1.0, y / (H * 0.62))
        d.line([(0, y), (W, y)], fill=tuple(int(arriba[c] + (abajo[c] - arriba[c]) * k) for c in range(3)))
    luz = Image.new("L", (W, H), 0)
    ld = ImageDraw.Draw(luz)
    for tx in (W // 4, 3 * W // 4):          # torres de luz (dos por mosaico, lejos de los bordes)
        d.rectangle((tx - 5, int(H * 0.16), tx + 5, int(H * 0.66)), fill=(26, 26, 46))
        d.rectangle((tx - 62, int(H * 0.12), tx + 62, int(H * 0.17)), fill=(34, 34, 56))
        for k in range(5):
            cx = tx - 48 + k * 24
            d.ellipse((cx - 9, int(H * 0.125), cx + 9, int(H * 0.165)), fill=(255, 252, 228))
        ld.ellipse((tx - 150, int(H * 0.04), tx + 150, int(H * 0.26)), fill=120)
    im.paste((255, 246, 214), mask=luz.filter(ImageFilter.GaussianBlur(46)))
    d = ImageDraw.Draw(im)
    y_gente, y_valla = int(H * 0.62), int(H * 0.935)
    d.rectangle((0, y_gente - 26, W, y_gente), fill=(30, 30, 52))          # techo de la grada
    d.rectangle((0, y_gente, W, y_valla), fill=(22, 24, 44))
    rnd = random.Random(deporte + "g")
    paso = 32
    for fila in range(9):
        y = y_gente + 10 + fila * 34
        for k in range(W // paso):
            x = k * paso + (paso // 2 if fila % 2 else 0)
            col = rnd.choice([(60, 64, 96), (80, 70, 110), acento, (228, 228, 238), (50, 54, 80), (120, 96, 150)])
            r = 13
            d.ellipse((x - r, y, x + r, y + 2 * r), fill=col)
            if x - r < 0:                    # el que queda en el borde se repite del otro lado
                d.ellipse((x - r + W, y, x + r + W, y + 2 * r), fill=col)
    for k in range(8):                        # vallas lisas (sin marcas) frente a la grada
        col = [(14, 30, 70), acento, (236, 238, 244), (14, 30, 70)][k % 4]
        d.rectangle((k * W // 8 + 4, y_valla, (k + 1) * W // 8 - 4, H), fill=col)
    d.rectangle((0, y_valla - 6, W, y_valla), fill=(236, 238, 244))
    im.save(out)
    return out


def _mundo_movil(deporte: str, avance: float, idx: int) -> None:
    """Piso y gradas en tiras largas que cuelgan de "mundo"; la carrera mueve ese objeto hacia atrás."""
    mundo = bpy.data.objects.new("mundo", None)
    bpy.context.collection.objects.link(mundo)
    largo = avance + 160.0
    cx = avance / 2

    def tira(nombre, img, loc, rot, escala, repite, rough, emision=0.0):
        bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
        o = bpy.context.object
        o.name = nombre
        o.scale = escala
        m = material(nombre, (1, 1, 1), rough, imagen=img)
        nt = m.node_tree
        tex = nt.nodes["Image Texture"]
        mp, co = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexCoord")
        mp.inputs["Scale"].default_value = (repite, 1, 1)
        nt.links.new(co.outputs["UV"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        if emision:
            bsdf = nt.nodes["Principled BSDF"]
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emision
        o.data.materials.append(m)
        o.parent = mundo
        return o

    tira("pista", _mosaico_piso(deporte), (cx, -2, 0), (0, 0, 0), (largo, ANCHO_PISO, 1), largo / MOSAICO_PISO,
         0.6 if deporte == "natacion" else 0.75)
    tira("gradas", _ampliar(_mosaico_gradas(deporte, idx), 0.6), (cx, 9.6, ALTO_GRADAS * 1.6 / 2), (math.radians(90), 0, 0),
         (largo, ALTO_GRADAS * 1.6, 1), largo / MOSAICO_GRADAS, 0.9, emision=0.45 if deporte == "natacion" else 0.6)
    # banderines entre la pista y la grada: pasan a media distancia y dan la sensación de velocidad
    palo = material("palo", (0.9, 0.9, 0.92), 0.4)
    telas = [material(f"tela{k}", c, 0.6) for k, c in enumerate((YELLOW, TURQ, ORANGE, WHITE))]
    x, k = -60.0, 0
    while x < avance + 60:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=3.0, location=(x, 7.6, 1.5), vertices=10)
        o = bpy.context.object; o.data.materials.append(palo); o.parent = mundo
        bpy.ops.mesh.primitive_cone_add(radius1=0.42, radius2=0.0, depth=1.2, vertices=3, location=(x - 0.6, 7.6, 2.6),
                                        rotation=(0, math.radians(-90), 0))
        f = bpy.context.object; f.scale = (1, 0.12, 1); f.data.materials.append(telas[k % 4]); f.parent = mundo
        x += 7.0
        k += 1
    if deporte == "natacion":   # superficie del agua: lo sumergido se ve azulado
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, (CARRILES[0] + CARRILES[-1]) / 2, 0.34))
        agua = bpy.context.object
        agua.scale = (120, CARRILES[-1] - CARRILES[0] + 6.6, 1)
        m = material("agua", (0.03, 0.32, 0.6), 0.3)   # mate: sin manchas blancas de los reflectores
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Alpha"].default_value = 0.68       # lo sumergido se pierde en el azul
        # ondas suaves en la superficie; van con el mundo, así que pasan hacia atrás junto con las corcheras
        co, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
        ruido, relieve = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        co.object = mundo
        mp.inputs["Scale"].default_value = (0.5, 1.7, 1.0)
        ruido.inputs["Scale"].default_value = 1.1
        ruido.inputs["Detail"].default_value = 2.0
        relieve.inputs["Strength"].default_value = 0.22
        nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], ruido.inputs["Vector"])
        nt.links.new(ruido.outputs["Fac"], relieve.inputs["Height"])
        nt.links.new(relieve.outputs["Normal"], bsdf.inputs["Normal"])
        agua.data.materials.append(m)


def meta_movil(x: float) -> None:
    """Arco de meta con banda a cuadros y raya en el piso, clavado al mundo (pasa por la cámara y se queda atrás).
    La banda va más alta que los textos de la escena para no atravesarlos."""
    mundo = bpy.data.objects["mundo"]
    m = material("meta", (0.8, 0.8, 0.82), 0.6)
    y0, y1 = CARRILES[0] - 2.3, CARRILES[-1] + 2.3
    alto = 8.4
    for y in (y0, y1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=alto + 0.5, location=(x, y, (alto + 0.5) / 2), vertices=16)
        o = bpy.context.object; o.data.materials.append(m); o.parent = mundo
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, (y0 + y1) / 2, alto))
    ban = bpy.context.object; ban.scale = (0.12, y1 - y0, 0.9)
    ban.data.materials.append(material("cuadros", (0.05, 0.05, 0.05), 0.6, imagen=_cuadros()))
    ban.parent = mundo
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, (y0 + y1) / 2, 0.012))
    raya = bpy.context.object; raya.scale = (0.32, y1 - y0, 0.02); raya.data.materials.append(m); raya.parent = mundo


LUCES = [((1, 0.95, 0.85), (0.8, 0.9, 1)), ((1, 0.75, 0.5), (0.5, 0.6, 1)), ((0.85, 0.7, 1), (0.4, 1, 0.9)),
         ((1, 0.6, 0.45), (1, 0.85, 0.4))]


def _luz(pos, energia, color, tam=6.0, hacia=(0, 0, 1.5)):
    bpy.ops.object.light_add(type="AREA", location=pos)
    l = bpy.context.object
    l.data.energy, l.data.size, l.data.color = energia, tam, color
    l.rotation_euler = (Vector(hacia) - l.location).to_track_quat("-Z", "Y").to_euler()
    l.visible_camera = False
    return l


def escenario(deporte: str, campo_png: Path | None, vertical: bool, idx: int = 0, movil: float | None = None,
              noche: bool = False):
    """Cancha, gradas, luces y cámara. Con `movil` (unidades que avanzará la carrera) el piso y las gradas son
    tiras largas que cuelgan del objeto "mundo", el que se mueve hacia atrás en las escenas de travelling.
    Con `noche` el fondo es siempre el oscuro (el cierre lo pide: la marca amarilla no se lee sobre el atardecer)."""
    variante = 0 if noche else idx % 3
    sc = bpy.context.scene
    sc.rigidbody_world is None and bpy.ops.rigidbody.world_add()
    sc.rigidbody_world.substeps_per_frame = 20
    sc.rigidbody_world.solver_iterations = 20
    sc.gravity = (0, 0, -T.G)   # gravedad a la escala de los personajes: las caídas duran lo que en la vida real
    if movil is not None:
        _mundo_movil(deporte, movil, idx)
    else:
        # piso con la cancha
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
        piso = bpy.context.object
        piso.scale = (30, 30 * (1920 / 1220 if vertical else 1544 / 2884), 1) if campo_png else (40, 40, 1)
        piso.data.materials.append(material("cancha", (0.1, 0.3, 0.2), 0.7, imagen=campo_png))
        cuerpo(piso, "PASSIVE", forma="BOX", rebote=0.85, friccion=0.7)
        # pared invisible al fondo para que nada se pierda
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 9, 5))
        pared = bpy.context.object; pared.scale = (60, 0.5, 20); pared.hide_render = True
        cuerpo(pared, "PASSIVE", forma="BOX", rebote=0.3)
        # tribuna del estadio al fondo (la misma ilustración de los fondos 2D, como pantalla gigante)
        tribuna = TEX / f"tribuna_{deporte}.png"
        if variante == 2:
            tribuna = _atardecer(deporte, idx)
        if tribuna.exists():
            # telón ampliado: 60% más de cielo y TELON_LADOS más a cada lado (la parte original queda donde estaba)
            bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 8.6, -5 + 22 * 1.6 / 2), rotation=(math.radians(90), 0, 0))
            b = bpy.context.object; b.scale = (44 * (1 + 2 * TELON_LADOS), 22 * 1.6, 1)
            b.data.materials.append(material("tribuna", (1, 1, 1), 0.9, imagen=_ampliar(tribuna, 0.6, TELON_LADOS), emision=0.0))
            nt = b.data.materials[0].node_tree
            bsdf = nt.nodes["Principled BSDF"]
            nt.links.new(nt.nodes["Image Texture"].outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 0.55 if variante != 2 else 0.72
            if variante == 1:  # la misma tribuna con otra luz de color
                tinte = nt.nodes.new("ShaderNodeMix"); tinte.data_type = "RGBA"; tinte.blend_type = "MULTIPLY"
                tinte.inputs["Factor"].default_value = 0.55
                tinte.inputs[7].default_value = (*LUCES[idx % len(LUCES)][1], 1)
                nt.links.new(nt.nodes["Image Texture"].outputs["Color"], tinte.inputs[6])
                nt.links.new(tinte.outputs[2], bsdf.inputs["Emission Color"])
    # luces de estadio: la principal y el relleno son iguales en todo el video (continuidad);
    # lo que cambia de escena a escena es el color del contraluz, que además despega a los personajes del fondo
    w = bpy.data.worlds.new("mundo"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*NAVY, 1); bg.inputs[1].default_value = 0.6
    c1, c2 = LUCES[idx % len(LUCES)]
    lado = 1 if idx % 2 else -1
    _luz((-8 * lado, -8, 12), 2400, (1, 0.96, 0.9))                      # principal, cálida
    _luz((9 * lado, -8, 9), 1300, tuple(0.5 + 0.5 * c for c in c2))       # relleno, apenas teñido
    _luz((0, -8, 4), 1100, (1, 1, 1))                                     # frontal suave para las caras
    _luz((6 * lado, 7.4, 8.5), 2600, c1, tam=5.0, hacia=(0, 0, 2.2))      # contraluz de color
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
    return max(6.2, min(12.5, ancho / 0.34))


def movimiento_camara(cam, frames: int, idx: int, ancho: float = 3.0, foco: list | None = None,
                      travelling: bool = False, mira_z: float | None = None, extra: list | None = None,
                      mira_fija: bool = False, toma: int | None = None, cerca: float | None = None,
                      banda: int | None = None):
    """Cámara viva y cercana, con otra toma en cada escena (o la que pida la jugada con `toma`). Arranca y termina suave (nunca corta a media carrera)
    y mira a un punto que puede moverse con la jugada: `foco` = [(cuadro, (dx, dy, dz))] sigue al balón.
    Antes de fijar cada posición comprueba que los textos y el piso donde pisan los personajes queden dentro
    del cuadro (con margen para la zona segura); si algo se cortaría, se aleja lo justo.
    `banda` (-1 o 1) obliga a que el ángulo más abierto de la toma quede de ese lado de la cancha (x negativo o
    positivo): en voleibol la red tapa al rematador si se le mira desde el campo contrario."""
    d = distancia_camara(ancho) if cerca is None or not VERTICAL else cerca   # `cerca`: plano medio, sin los pies

    def tomas(lado: int) -> list:  # (inicio, final) como (distancia relativa, ángulo, altura)
        return [
            ((1.18, -0.16 * lado, 4.6), (1.0, 0.14 * lado, 3.2)),    # de frente, acercándose
            ((1.08, 0.5 * lado, 1.2), (1.0, 0.22 * lado, 1.8)),      # desde abajo, heroica
            ((1.15, -0.45 * lado, 8.0), (1.02, 0.1 * lado, 5.6)),    # desde arriba, girando
            ((1.06, 0.75 * lado, 3.4), (1.0, -0.25 * lado, 2.8)),    # paneo lateral grande
            ((0.82, 0.3 * lado, 2.4), (0.9, -0.1 * lado, 2.6)),      # toma cerrada, alejándose poco a poco
        ]

    lado = 1 if idx % 2 else -1
    cual = (idx if toma is None else toma) % len(tomas(lado))
    a, b = tomas(lado)[cual]
    if banda and max(a[1], b[1], key=abs) * banda < 0:   # su ángulo más abierto caería del otro lado: se voltea
        a, b = tomas(-lado)[cual]
    base = Vector(OBJETIVO if not VERTICAL else (0, 0.3, 3.3 if cual == 1 else 2.6))
    if mira_z is not None:
        base.z = mira_z
    tan_v = 18 / cam.data.lens * (1.0 if VERTICAL else 9 / 16)
    tan_h = tan_v * (9 / 16 if VERTICAL else 16 / 9)
    puntos = [Vector((x, -1.7 if travelling else -0.6, 0.0)) for x in (-1.3, 1.3)]   # donde pisan
    if cerca is not None and VERTICAL:
        puntos = []                                                                   # plano medio: solo `extra`
    puntos += [Vector(p) for p in extra or []]                                        # el aro, por ejemplo
    textos = _caja_textos()
    if textos:   # los textos mandan: se centra entre el piso y el texto más alto, y la cámara panea menos
        if not mira_fija:
            base.z = max(base.z, min((max(p.z for p in textos) + 0.4) / 2, 3.7))
        puntos += textos
    pan = 0.5 if textos else 1.0
    mira = bpy.data.objects.new("mira", None)
    bpy.context.collection.objects.link(mira)
    claves = {1: Vector((0, 0, 0)), frames: Vector((0, 0, 0))}
    for f, delta in foco or []:
        claves[max(1, min(frames, int(f)))] = Vector(delta) * pan
    for f in sorted(claves):
        mira.location = base + claves[f]
        mira.keyframe_insert("location", frame=f)
    seguir = cam.constraints.new("TRACK_TO")
    seguir.target, seguir.track_axis, seguir.up_axis = mira, "TRACK_NEGATIVE_Z", "UP_Y"

    def cabe(pos: Vector) -> bool:
        for delta in claves.values():
            inv = ((base + delta) - pos).to_track_quat("-Z", "Y").inverted()
            for p in puntos:
                v = inv @ (p - pos)                      # en la cámara: x derecha, y arriba, -z al frente
                if v.z > -0.5 or abs(v.x) > -v.z * tan_h * 0.93 or not -tan_v * 0.96 < v.y / -v.z < tan_v * 0.86:
                    return False
        return True

    def lugar(rel, ang, alt, k):
        if travelling:   # siempre por delante de los atletas: se les ve venir y el mundo pasa detrás
            ang = 0.22 + abs(ang) * 0.75
        return Vector((math.sin(ang) * rel * d * k, -math.cos(ang) * rel * d * k, alt))

    k = 1.0
    for _ in range(45):   # inicio, final y la mitad del camino (la cámara va en línea recta y ahí pasa más cerca)
        pa, pb = lugar(*a, k), lugar(*b, k)
        if cabe(pa) and cabe(pb) and cabe((pa + pb) / 2):
            break
        k *= 1.035
    for f, pos in ((1, pa), (frames, pb)):
        cam.location = pos
        cam.keyframe_insert("location", frame=f)
    for fc in curvas(cam):
        for k in fc.keyframe_points:
            k.interpolation, k.easing = "SINE", "EASE_IN_OUT"


def _caja_textos() -> list:
    """Las cuatro esquinas de cada texto 3D ya colocado (la cámara debe verlas todas)."""
    pts = []
    for o in bpy.data.objects:
        if o.get("texto"):
            x0, x1, z0, z1 = _caja(o)
            pts += [Vector((x, o.location.y, z)) for x in (x0, x1) for z in (z0, z1)]
    return pts


def _caja(o) -> tuple:
    """(x izquierda, x derecha, z abajo, z arriba) de un texto 3D a su tamaño final."""
    if o.get("caja"):
        x0, x1, y0, y1 = o["caja"]
    else:
        x0, x1, y0, y1 = -o.dimensions.x / 2, o.dimensions.x / 2, -o.dimensions.y / 2, o.dimensions.y / 2
    return o.location.x + x0, o.location.x + x1, o.location.z + y0, o.location.z + y1


# ---------------------------------------------------------------- acciones según el visual

def tiro(obj, forma, desde, hasta, f0: int, vuelo: float, fps: int, rebote=0.9, giro0=(0.0, 0.0, 0.0)) -> int:
    """Tiro parabólico real: el balón sale de `desde` en el cuadro f0 y llega a `hasta` tras `vuelo` segundos con
    la gravedad del mundo; ahí lo toma la física (con la velocidad que traía). Regresa el cuadro de llegada."""
    rb = cuerpo(obj, masa=0.6, rebote=rebote, forma=forma)
    rb.kinematic = True
    n = max(2, int(round(vuelo * fps)))
    f1 = f0 + n
    rb.keyframe_insert("kinematic", frame=f1)
    for f in range(f0, f1 + 1):
        k = (f - f0) / n
        obj.location = T.balistica(desde, hasta, (f - f0) / fps, n / fps)
        obj.rotation_euler = (giro0[0] + k * 9, giro0[1] + k * 4, giro0[2])
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_euler", frame=f)
    rb.kinematic = False
    rb.keyframe_insert("kinematic", frame=f1 + 1)
    return f1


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


SUBE_TEXTO = 0.0    # cuánto suben los textos en esta escena (básquet: el aro y el balón ocupan el centro)
FONDO_TEXTO = 0.6   # qué tan atrás van


def _z(z_final: float) -> float:
    """Altura que hay que pedirle a `_texto_pop` para que el texto quede centrado en `z_final`."""
    return (z_final + (0.3 if VERTICAL else 0.0) - SUBE_TEXTO - 3.0) / ESCALA_Z + 3.0


def _texto_pop(txt, pos, tam, color, f0, fps, nombre):
    pos = (pos[0], FONDO_TEXTO if SUBE_TEXTO else min(pos[1], 0.6),
           3.0 + (pos[2] - 3.0) * ESCALA_Z - (0.3 if VERTICAL else 0.0) + SUBE_TEXTO)
    t = texto3d(str(txt), pos, tam * (0.85 if ESCALA_Z < 1 else 1), color, nombre=nombre)
    # su caja real (ancho y alto, respecto a su centro), guardada antes de animarlo: al aparecer crece desde
    # casi nada, y la cámara necesita su tamaño final para no cortarlo
    xs, ys = [c[0] for c in t.bound_box], [c[1] for c in t.bound_box]
    t["caja"] = (min(xs), max(xs), min(ys), max(ys))
    aparecer(t, f0, fps)
    return t


BANDERAS = ROOT / "assets" / "sports" / "banderas"


def _letrero(nombre: str) -> Path:
    """El nombre de un club en letras blancas sobre azul: en letras 3D chicas y con volumen no se leía."""
    from tempfile import gettempdir

    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1080, 330), (16, 24, 58))
    tam = 260
    while True:
        f = ImageFont.truetype(str(FONT), tam)
        caja = f.getbbox(nombre.upper())
        if caja[2] - caja[0] <= 980 or tam < 60:
            break
        tam -= 8
    ImageDraw.Draw(im).text((540 - (caja[0] + caja[2]) / 2, 165 - (caja[1] + caja[3]) / 2), nombre.upper(), font=f, fill=(255, 255, 255))
    out = Path(gettempdir()) / f"letrero_{abs(hash(nombre))}_{os.getpid()}.png"
    im.save(out)
    return out


def _equipo(eq: str, pos, f0: int, fps: int, nombre: str) -> None:
    """El equipo de un lado del marcador: un país va con su bandera (un niño no lee «URU»; regla de SM de no usar siglas
    sueltas) y un club con su nombre completo en un letrero."""
    img = BANDERAS / f"{eq.upper()}.png"
    pais = img.exists()
    ancho, alto = (2.3, 2.3 * 0.66) if pais else (2.9 if VERTICAL else 3.6, 0.89 if VERTICAL else 1.1)
    z = 3.0 + (pos[2] - 3.0) * ESCALA_Z - (0.3 if VERTICAL else 0.0) + SUBE_TEXTO
    y = FONDO_TEXTO if SUBE_TEXTO else min(pos[1], 0.6)
    for borde, atras, mat in ((0.0, 0.0, material(f"equipo_{eq}", (0.9, 0.9, 0.9), 0.7, imagen=img if pais else _letrero(eq))),
                              (0.14, 0.03, material("equipo_marco", WHITE, 0.5))):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(pos[0], y + atras, z), rotation=(math.radians(90), 0, 0))
        o = bpy.context.object
        o.name = f"{nombre}_marco" if borde else nombre
        o.scale = (ancho + borde, alto + borde, 1)
        o["sin_choque"] = 1
        o["caja"] = (-ancho / 2, ancho / 2, -alto / 2, alto / 2)
        o.data.materials.append(mat)
        aparecer(o, f0, fps, giro=False)


def _pegar_a_mano(obj, p, f0: int, f1: int, lado="r", desfase=(0, 0, 0)):
    """El objeto sigue la mano del personaje entre f0 y f1 (para cargar el balón antes de soltarlo)."""
    sc = bpy.context.scene
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        obj.location = p.j[f"mano_{lado}"].matrix_world.translation + Vector(desfase)
        obj.keyframe_insert("location", frame=f)
    sc.frame_set(1)


def _entre_manos(obj, p, f0: int, f1: int, radio: float):
    """El balón va entre las dos manos (no dentro de una): en el punto medio, un poco al frente del cuerpo."""
    sc = bpy.context.scene
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        a, b = p.j["mano_l"].matrix_world.translation, p.j["mano_r"].matrix_world.translation
        frente = p.torso.matrix_world.to_3x3() @ Vector((0, -1, 0))
        loc = (a + b) / 2 + frente.normalized() * radio * 0.35 + Vector((0, 0, radio * 0.25))
        cabeza = p.cabeza.matrix_world.translation + Vector((0, 0, 0.12 * p.s))
        for _ in range(20):                    # al subir para tirar, el balón pasa por delante de la cara
            if (loc - cabeza).length > radio + 0.17 * p.s:
                break
            loc += frente.normalized() * 0.04 * p.s
        obj.location = loc
        obj.keyframe_insert("location", frame=f)
    sc.frame_set(f1)


ESCALA_ATLETA = {"atletismo": 2.3, "natacion": 2.3, "ciclismo": 2.0}


def travelling(deporte: str, frames: int, fps: int, meta: bool = False) -> None:
    """Carrera, natación o ciclismo filmados siguiendo a los atletas: ellos van casi fijos frente a la cámara
    (rebasándose poco a poco) y el mundo pasa hacia atrás a la velocidad real. La zancada, la brazada y el giro
    de las ruedas salen de esa velocidad, así que nada patina. Con `meta` cruzan el arco, frenan y festejan."""
    import sports.personaje3d as P
    mundo = bpy.data.objects["mundo"]
    s = ESCALA_ATLETA[deporte]
    v0 = T.VEL_REAL[deporte] * s
    tm = T.t_meta(frames / fps) if meta else None

    def vel(t: float) -> float:
        if tm is None or t <= tm:
            return v0
        u = min((t - tm) / T.FRENADO_S, 1.0)
        return v0 * (1 - u) ** 2

    dist = [0.0, 0.0]
    for f in range(2, frames + 1):
        dist.append(dist[-1] + vel((f - 1.5) / fps) / fps)
    for f in range(1, frames + 1):
        mundo.location = (-dist[f], 0, 0)
        mundo.keyframe_insert("location", frame=f)
    for fc in curvas(mundo):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    f_para = frames + 1 if tm is None else min(frames + 1, int((tm + T.FRENADO_S) * fps) + 1)
    # (carril, x al empezar, x al terminar): el del carril cercano viene de atrás y rebasa; al final quedan
    # repartidos en triángulo (líder adelante a la derecha, segundo a la izquierda, tercero al fondo)
    plan = [(CARRILES[0], -1.8, 0.7), (CARRILES[1], 0.6, -1.88), (CARRILES[2], 2.2, 1.57)]
    if deporte == "ciclismo":
        plan = [(CARRILES[0] + 0.4, -1.7, 0.9), (CARRILES[2] - 0.2, 1.1, -0.9)]
    if deporte == "natacion":
        # la protagonista nada en el carril cercano y se va despegando poco a poco; su rival va dos carriles
        # más allá y medio cuerpo atrás. Con el carril de en medio libre, ninguno tapa al otro.
        plan = [(CARRILES[0], -0.5, 0.3), (CARRILES[2], -1.6, -2.9)]
    t_carrera = (tm + T.FRENADO_S / 3) if tm is not None else frames / fps   # al frenar todavía derivan un poco
    plan = [(y, xa, (xb - xa) / t_carrera) for y, xa, xb in plan]
    lider = max(range(len(plan)), key=lambda i: plan[i][1] + plan[i][2] * t_carrera)
    if meta:
        x_l = plan[lider][1] + plan[lider][2] * tm
        meta_movil(dist[min(frames, int(tm * fps) + 1)] + x_l + 0.35)
    rumbo = math.pi / 2
    for i, (y, x0, dv) in enumerate(plan):
        p = P.Personaje(f"atleta{i}", (x0, y, 0), s, mira=rumbo, **(P.prota() if i == 0 else P.otro(i)))
        if deporte == "ciclismo":
            bici, ruedas = P.bicicleta([(0.85, 0.1, 0.1), (0.1, 0.3, 0.9)][i % 2])
        if deporte == "natacion":
            P.gafas_de_nado(p)
        fase, x, giro = 1.9 * i, x0, 0.0
        fase0, xs, fases = fase, {}, {}
        for f in range(1, min(frames, f_para) + 1):
            fr = vel((f - 1) / fps) / v0
            if f > 1:
                x += dv * fr / fps
            v = (v0 + dv) * fr
            if deporte == "atletismo":
                c, amp, corre = T.zancada(max(v, 0.05), s)
                fase += 2 * math.pi * c / fps
                mira = rumbo if fr > 0.3 else P._giro_corto(rumbo, 0.0, 1 - fr / 0.3)
                P.paso(p, f, (x, y, 0), mira, fase, amp * min(1.0, fr / 0.12), corre)
            elif deporte == "natacion":
                xs[f], fases[f] = x, fase
                P.brazada(p, f, (x, y, T.Z_NADO), rumbo, fase)
                fase += 2 * math.pi * T.BRAZADAS_S * fr / fps
            else:
                giro += v / fps / P.RADIO_RUEDA
                fase += 2 * math.pi * 1.45 * fr / fps
                P.pedalada(p, bici, ruedas, f, (x, y, 0), 0.0, fase, giro)
        if f_para <= frames and deporte == "atletismo":
            P.parado(p, f_para, frames, fps, mira=0.0, animo=0.85 if i == lider else 0.45)
        if deporte == "natacion":
            _agua_del_nadador(i, y, s, xs, fases, fase0, dist, mundo, fps)


Z_AGUA = 0.34   # superficie del agua de la alberca


def _espuma(forma: str = "mancha"):
    """Material de la espuma, siempre de borde suave para que nada parezca un objeto apoyado en el agua:
    "mancha" = espuma a ras del agua que se desvanece hacia la orilla y tiene huecos irregulares (los huecos
    van con la alberca, así que la espuma se ve quedarse en el agua); "aro" = onda fina que se abre;
    "copo" = bulto de espuma que se pierde en su silueta. Qué tanto se ve lo dice el color del objeto: así
    cada pieza aparece y se apaga por su cuenta."""
    nombre = f"espuma_{forma}"
    m = bpy.data.materials.get(nombre)
    if m is not None:
        return m
    m = material(nombre, (1, 1, 1), 0.8, emision=0.2)
    nt = m.node_tree

    def mate(op, a, b=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, True
        for k, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[k].default_value = x
            else:
                nt.links.new(x, n.inputs[k])
        return n.outputs[0]

    info = nt.nodes.new("ShaderNodeObjectInfo")
    if forma == "copo":
        cara = nt.nodes.new("ShaderNodeLayerWeight")
        cara.inputs["Blend"].default_value = 0.3
        perfil = mate("POWER", mate("SUBTRACT", 1.0, cara.outputs["Facing"]), 1.4)
    else:
        co, grad = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexGradient")
        grad.gradient_type = "SPHERICAL"          # 1 en el centro del disco, 0 en su orilla
        nt.links.new(co.outputs["Object"], grad.inputs["Vector"])
        rampa = nt.nodes.new("ShaderNodeValToRGB")
        rampa.color_ramp.interpolation = "EASE"
        e = rampa.color_ramp.elements
        if forma == "aro":
            e[0].position, e[0].color = 0.0, (0, 0, 0, 1)
            e[1].position, e[1].color = 0.11, (1, 1, 1, 1)
            x = e.new(0.27)
            x.color = (0, 0, 0, 1)
        else:
            e[0].position, e[0].color = 0.0, (0, 0, 0, 1)
            e[1].position, e[1].color = 0.6, (1, 1, 1, 1)
        nt.links.new(grad.outputs["Fac"], rampa.inputs["Fac"])
        perfil = rampa.outputs["Color"]
        if forma == "mancha" and bpy.data.objects.get("mundo"):
            co2, ruido = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise")
            co2.object = bpy.data.objects["mundo"]
            ruido.inputs["Scale"].default_value = 2.6
            ruido.inputs["Detail"].default_value = 3.0
            nt.links.new(co2.outputs["Object"], ruido.inputs["Vector"])
            huecos = mate("MULTIPLY", mate("SUBTRACT", ruido.outputs["Fac"], 0.3), 2.6)
            perfil = mate("MULTIPLY", perfil, huecos)
    nt.links.new(mate("MULTIPLY", perfil, info.outputs["Alpha"]), nt.nodes["Principled BSDF"].inputs["Alpha"])
    return m


_CAPA = [0]   # cada mancha va a una altura distinta por una nada: dos superficies al mismo nivel parpadean


def _mancha(nombre: str, forma: str = "mancha"):
    """Una pieza de espuma: disco a ras del agua ("mancha" y "aro") o bulto pequeño ("copo")."""
    if forma == "copo":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0)
        bpy.ops.object.shade_smooth()
    else:
        bpy.ops.mesh.primitive_circle_add(vertices=32, radius=1.0, fill_type="NGON")
    o = bpy.context.object
    o.name = nombre
    o.data.materials.append(_espuma(forma))
    o.visible_shadow = False
    o["sin_choque"] = 1          # espuma: el agua sí se atraviesa
    _CAPA[0] = (_CAPA[0] + 1) % 24
    o["capa"] = 0.0 if forma == "copo" else _CAPA[0] * 0.0012
    return o


def _claves(o, pasos) -> None:
    """Anima una pieza de espuma: pasos = [(cuadro, (x, y, z), (sx, sy, sz), opacidad)]."""
    for f, pos, esc, alfa in pasos:
        o.location = (pos[0], pos[1], pos[2] + o["capa"])
        o.scale = esc
        o.color = (1, 1, 1, alfa)
        for canal in ("location", "scale", "color"):
            o.keyframe_insert(canal, frame=f)


def _agua_del_nadador(i: int, y: float, s: float, xs: dict, fases: dict, fase0: float, dist: list, mundo, fps: int):
    """El agua responde al nado y nada de eso tapa al nadador (todo va a ras del agua):
    - la patada levanta copos de espuma que laten con cada batida;
    - esa espuma se queda en el agua: cada pocos cuadros nace una mancha donde van los pies, colgada del mundo,
      que se abre y se apaga mientras la alberca se la lleva hacia atrás (eso dibuja la estela);
    - alrededor del cuerpo el agua va revuelta;
    - cada mano, al entrar, levanta una salpicadura corta y deja una onda que se abre y se queda atrás."""
    cuadros = sorted(xs)
    if not cuadros:
        return
    z = Z_AGUA + 0.012
    ultimo = cuadros[-1]
    revuelta = _mancha(f"revuelta{i}")
    _claves(revuelta, [(f, (xs[f] + 0.2 * s, y, z), (1.25 * s, 0.4 * s, 1), 0.3) for f in cuadros])
    # (dx respecto a la cadera, dy, tamaño, opacidad, cuánto late con la patada)
    for k, (dx, dy, tam, alfa, late) in enumerate(((-0.98 * s, 0.08 * s, 0.11 * s, 0.75, 0.5),
                                                    (-1.06 * s, -0.09 * s, 0.1 * s, 0.7, -0.5),
                                                    (-1.2 * s, 0.01 * s, 0.085 * s, 0.5, 0.35))):
        copo = _mancha(f"patada{i}_{k}", "copo")
        pasos = []
        for f in cuadros:
            pulso = 1 + late * math.sin(fases[f] * 3 + k)
            pasos.append((f, (xs[f] + dx, y + dy, z + tam * 0.25 * pulso), (tam * 1.25 * pulso, tam * pulso, tam * 0.55 * pulso),
                          alfa * min(1.0, 0.55 + 0.45 * pulso)))
        _claves(copo, pasos)
    cada, vida = 4, int(1.15 * fps)
    for n, f in enumerate(range(cuadros[0] - vida, ultimo + 1, cada)):   # las primeras ya están atrás al empezar
        fx = min(max(f, cuadros[0]), ultimo)
        x0 = xs[fx] - 1.12 * s + dist[fx] - (fx - f) * (dist[2] - dist[1])   # donde iban los pies, en el mundo
        lado = (0.05 if n % 2 else -0.05) * s
        m = _mancha(f"estela{i}_{n}")
        m.parent = mundo
        _claves(m, [(f - 1, (x0, y + lado, z), (0.05, 0.05, 1), 0.0),
                    (f + 2, (x0, y + lado, z), (0.2 * s, 0.14 * s, 1), 0.6),
                    (f + vida // 2, (x0, y + lado, z), (0.3 * s, 0.2 * s, 1), 0.28),
                    (f + vida, (x0, y + lado, z), (0.36 * s, 0.25 * s, 1), 0.0)])
    for t, mano in T.entradas_mano(ultimo / fps, fase0):
        fe = int(round(t * fps)) + 1
        if fe not in xs or fe < 3:
            continue
        lado = -1 if mano == "r" else 1
        xm, ym = xs[fe] + 1.03 * s + dist[fe], y + lado * 0.27 * s     # donde entra la mano, en el mundo
        aro, gota = _mancha(f"onda{i}_{fe}", "aro"), _mancha(f"salpica{i}_{fe}")
        aro.parent = gota.parent = mundo
        _claves(aro, [(fe - 1, (xm, ym, z), (0.04, 0.04, 1), 0.0), (fe + 1, (xm, ym, z), (0.13 * s, 0.13 * s, 1), 0.55),
                      (fe + 8, (xm, ym, z), (0.3 * s, 0.3 * s, 1), 0.3), (fe + 22, (xm, ym, z), (0.5 * s, 0.5 * s, 1), 0.0)])
        # la salpicadura: un destello de espuma a ras del agua, alargado hacia donde va la mano
        _claves(gota, [(fe - 1, (xm, ym, z), (0.03, 0.03, 1), 0.0), (fe + 1, (xm, ym, z), (0.14 * s, 0.07 * s, 1), 0.9),
                       (fe + 5, (xm - 0.04 * s, ym, z), (0.2 * s, 0.1 * s, 1), 0.5),
                       (fe + 12, (xm - 0.06 * s, ym, z), (0.24 * s, 0.13 * s, 1), 0.0)])


def _peloteo_tenis(deporte: str, frames: int, fps: int, f0: int, x0: float) -> list:
    """Peloteo de tenis visto como en la tele: el protagonista de este lado de la red y el rival del otro, de frente
    a la cámara. La pelota va y viene por encima de la red (cada golpe en el cuadro de `T.golpes_tenis`); el
    último golpe del protagonista es el punto ganador, la pelota se va al rincón y él voltea a festejar."""
    import sports.personaje3d as P
    sc = bpy.context.scene
    red_tenis()
    golpes = T.golpes_tenis((frames - f0 + 1) / fps, fps, f0)
    arma = int(0.55 * fps)                                   # del inicio del swing al golpe (como `P.batear`)
    dura = int(1.4 * fps)                                    # cuadros que ocupa cada swing
    gana = golpes[-1][0]
    donde = []                                               # el punto dulce de cada raqueta en su golpe
    for quien, (sitio, rumbo) in enumerate((((x0 - 1.1, Y_RED_TENIS - 3.6), math.pi),
                                            ((x0 + 2.3, Y_RED_TENIS + 3.5), 0.0))):
        p = P.Personaje("rival" if quien else "jugador", (*sitio, 0), 2.3, mira=rumbo,
                        **(P.otro(1) if quien else P.prota()))
        dulce = P.raqueta(p)
        mios = [f for f, q in golpes if q == quien]
        if mios[0] - arma > f0:
            P.parado(p, f0, mios[0] - arma, fps, mira=rumbo)
        for f in mios:
            P.batear(p, f - arma, fps, sitio, rumbo)
        if quien:                                            # el rival ya no alcanza la última: se queda mirando
            P.parado(p, mios[-1] - arma + dura + 2, frames, fps, mira=rumbo)
        else:
            P.parado(p, gana + int(0.9 * fps), frames, fps, mira=0.0, animo=0.7)
        sc.frame_set(mios[-1])
        bpy.context.view_layer.update()
        donde.append(dulce.matrix_world.translation.copy())
    sc.frame_set(1)
    radio = RADIO_BALON["tenis"]
    o, fo = balon(deporte, tuple(donde[1]), radio)
    for (fa, qa), (fb, qb) in zip(golpes, golpes[1:]):       # de una raqueta a la otra, en parábola real
        for f in range(max(1, fa), fb + 1):
            o.location = T.balistica(tuple(donde[qa]), tuple(donde[qb]), (f - fa) / fps, (fb - fa) / fps)
            o.keyframe_insert("location", frame=f)
    rincon = (x0 - 3.4, Y_RED_TENIS + 5.0, radio + 0.2)      # lejos del rival
    tiro(o, fo, tuple(donde[0]), rincon, gana, 0.7, fps, rebote=0.7)
    foco = [(f, (0.25, 0.7, 0.2) if q else (-0.25, -0.3, 0.0)) for f, q in golpes if f >= f0]
    return foco + [(gana + int(0.7 * fps), (-0.4, 1.0, 0.0)), (gana + int(1.4 * fps), (0, 0, 0))]


def accion_deporte(deporte: str, frames: int, fps: int, f0: int = 1, x0: float = 0.0, variante: str = "") -> list:
    """La jugada típica del deporte, contextual a la historia. Regresa por dónde debe seguirla la cámara:
    [(cuadro, (dx, dy, dz))] respecto al punto al que mira normalmente."""
    import sports.personaje3d as P
    sc = bpy.context.scene
    tipo = BALON.get(deporte, "futbol")
    if tipo == "basquet" and variante == "bote":
        # el balón es el protagonista: el jugador lo bota casi de frente a la cámara, con la canasta al fondo
        canasta((x0 + 0.9, 3.4, 5.2))
        sitio = (x0 + 0.25, -0.3)
        p = P.Personaje("botador", (*sitio, 0), 2.3, mira=0.3, **P.prota())
        cuadros = [f0 + int(round(t * fps)) for t in T.botes(frames / fps)]
        ruta = P.botar(p, f0, frames, fps, sitio, cuadros, 0.42, mira=0.3)
        o, _ = balon(deporte, tuple(ruta[f0][0]), 0.42)
        for f in range(f0, frames + 1):
            o.location, o.rotation_euler = ruta[f]
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
        return [(f0, (0, -0.3, 0.0))]
    if tipo == "basquet":
        canasta((x0, 2.6, 5.2))
        p = P.Personaje("tirador", (x0 - 0.8, -1.2, 0), 2.3, mira=math.pi, **P.prota())
        ini, suelta = T.f_canasta(fps, f0)
        for f in range(f0, ini + 1):     # espera con el balón en las dos manos, frente al pecho
            b = math.sin(2 * math.pi * 0.8 * (f - f0) / fps)
            zr = p.alto_cadera - 0.02 * p.s * (1 + b)
            p.pose(f, pos=Vector((x0 - 0.8, -1.2, zr)), mira=math.pi + 0.25,
                   brazo_l=55, brazo_r=55, codo_l=80, codo_r=80, abre_l=6, abre_r=6, cabeza=-6,
                   **P._piernas_plantadas(p, zr, 0.02 * p.s))
        P.tirar_canasta(p, ini, fps, (x0 - 0.8, -1.2), mira=math.pi + 0.25)
        P.parado(p, suelta + int(1.2 * fps), frames, fps, mira=0.0, animo=1.0)
        o, fo = balon(deporte, (0, 0, 0), 0.42)
        _entre_manos(o, p, 1, suelta, 0.42)
        mano = tuple(o.location)
        sc.frame_set(1)
        llega = tiro(o, fo, mano, (x0, 2.6, 5.75), suelta, T.VUELO_CANASTA, fps)
        return [(suelta, (0, 0, 0)), (llega, (0, 0.5, 1.0)), (llega + int(0.9 * fps), (0, 0.2, 0.2))]
    if variante == "pelota":
        # la pelota es la protagonista: el jugador la avienta y la atrapa de cerca, casi de frente a la cámara
        sitio = (x0 + 0.3, 0.2)
        p = P.Personaje("pelotero", (*sitio, 0), 2.3, mira=0.18, **P.prota())
        radio = RADIO_BALON[tipo]
        sueltas = [f0 + int(round(t * fps)) for t in T.sueltas_pelota(frames / fps)]
        ruta = P.lanzar_y_atrapar(p, f0, frames, fps, sitio, sueltas, radio, mira=0.18)
        o, _ = balon(deporte, tuple(ruta[f0][0]), radio)
        for f in range(f0, frames + 1):
            o.location, o.rotation_euler = ruta[f]
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
        return [(f0, (0, 0, 0))]
    if tipo == "tenis":
        return _peloteo_tenis(deporte, frames, fps, f0, x0)
    if tipo in ("beisbol", "golf", "hockey"):
        # la pelota viaja a lo largo de x.
        # Golf y béisbol: de frente a la cámara, con la línea de tiro hacia la derecha (como se paran el golfista
        # y el bateador: de lado a la pelota).
        # Hockey: el mismo swing bajo del golf pero de perfil, así el disco sale hacia la portería del fondo.
        frente = Vector((1, 0, 0))
        bajo = tipo in ("golf", "hockey")
        de_frente = tipo in ("golf", "beisbol")              # con el pecho a la cámara y el objetivo a su izquierda
        rumbo = 0.0 if de_frente else math.pi / 2
        sitio = (x0 - 0.9, 0.9, 0) if de_frente else (x0 - 1.1, -0.9, 0)
        p = P.Personaje("jugador", sitio, 2.3, mira=rumbo, **P.prota())
        ini, golpe = T.f_swing(fps, f0)
        if tipo == "golf":                                    # swing completo, con su propio palo
            palo, dulce = P.palo_golf(p)
            P.swing_golf(p, f0, fps, sitio[:2], rumbo, palo)
        elif tipo == "beisbol":                               # bateo completo, con las dos manos en el bate
            madero, dulce = P.bate_beisbol(p)
            P.swing_bate(p, f0, fps, sitio[:2], rumbo, madero)
        else:
            dulce = P.bate(p, golf=bajo, hockey=True)
            P.parado(p, f0, ini, fps, mira=rumbo)
            P.batear(p, ini, fps, sitio[:2], rumbo, golf=bajo)
        P.parado(p, golpe + int(0.9 * fps), frames, fps, mira=0.0, animo=0.7)
        sc.frame_set(golpe)
        bpy.context.view_layer.update()
        punto = dulce.matrix_world.translation.copy()        # ahí pega: el balón llega justo a ese punto
        sc.frame_set(1)
        radio = RADIO_BALON[tipo]
        o, fo = balon(deporte, (0, 0, 0), radio)
        if tipo == "hockey":                                  # el disco espera en el hielo y sale raso a la red
            punto.z = radio * 0.3
            o.location = punto
            o.keyframe_insert("location", frame=1)
            porteria((punto.x + 0.3, 4.6, 0), ancho=4.4, alto=2.8)
            llega = tiro(o, fo, tuple(punto), (punto.x + 0.9, 4.5, 0.9), golpe, T.VUELO_DISCO, fps, rebote=0.05)
            return [(golpe, (0, 0, 0)), (llega, (0.3, 0.8, 0.0)), (llega + int(1.0 * fps), (0, 0, 0))]
        if tipo == "golf":
            punto.z = radio
            o.location = punto
            o.keyframe_insert("location", frame=1)
        else:                                                 # viene de frente, con una caída ligera
            viene = int(0.5 * fps)
            origen = punto + frente * 11 + Vector((0, 0, 1.0))
            for f in range(max(1, golpe - viene), golpe + 1):
                k = (f - (golpe - viene)) / viene
                o.location = origen.lerp(punto, k)
                o.keyframe_insert("location", frame=f)
        destino = punto + frente * 13 + Vector((0, 2.0, 0))
        if tipo == "golf":
            bandera_hoyo((x0 + 3.6, 3.2, 0))
        tiro(o, fo, tuple(punto), (destino.x, destino.y, radio + 0.4), golpe, 0.85, fps, rebote=0.7)
        return [(golpe, (0, 0, 0)), (golpe + int(0.5 * fps), (0.9, 0, 0.5)), (golpe + int(1.3 * fps), (0, 0, 0))]
    if tipo == "voleibol":
        # remate de perfil: el balón le llega en globo, salta, le pega arriba de la red y cae del otro lado
        sitio = (x0 - 1.5, 0.4)
        red_voleibol(x0 + 0.45, -1.6, 3.4)
        p = P.Personaje("rematador", (*sitio, 0), 2.3, mira=math.pi / 2, **P.prota())
        ini, golpe = T.f_remate(fps, f0)
        P.parado(p, f0, ini, fps, mira=math.pi / 2)
        P.rematar(p, ini, fps, sitio, mira=math.pi / 2)
        P.parado(p, ini + int(1.66 * fps), frames, fps, mira=0.0, animo=1.0)
        sc.frame_set(golpe)
        bpy.context.view_layer.update()
        punto = p.j["mano_r"].matrix_world.translation + Vector((0.42, 0, 0.12))   # el balón, pegado a la mano
        sc.frame_set(1)
        o, fo = balon(deporte, tuple(punto), 0.42)
        rb = cuerpo(o, masa=0.6, rebote=0.7, forma=fo)
        rb.kinematic = True
        viene = min(golpe - 1, int(0.7 * fps))
        desde = punto + Vector((-4.3, 0.2, -1.0))   # le llega desde fuera de cuadro, como un pase
        for f in range(golpe - viene, golpe + 1):               # la colocación: sube y baja con la gravedad
            o.location = T.balistica(tuple(desde), tuple(punto), (f - (golpe - viene)) / fps, viene / fps)
            o.keyframe_insert("location", frame=f)
        cae = golpe + max(2, int(round(T.VUELO_REMATE * fps)))
        for f in range(golpe, cae + 1):                         # el remate: rápido y hacia abajo
            o.location = T.balistica(tuple(punto), (x0 + 4.0, 0.9, 0.45), (f - golpe) / fps, (cae - golpe) / fps)
            o.keyframe_insert("location", frame=f)
        rb.keyframe_insert("kinematic", frame=cae)
        rb.kinematic = False
        rb.keyframe_insert("kinematic", frame=cae + 1)           # desde el piso sigue la física (rebota)
        return [(golpe, (0, 0, 1.0)), (cae, (1.3, 0, -0.4)), (cae + int(1.0 * fps), (0, 0, 0))]
    if variante == "dominadas":
        # el balón es el protagonista: el jugador lo domina de frente a la cámara, con la portería al fondo
        porteria((x0, 4.6, 0))
        p = P.Personaje("dominador", (x0 - 0.2, -0.3, 0), 2.3, mira=0.5, **P.prota())
        toques = [f0 + int(round(t * fps)) for t in T.toques_dominadas(frames / fps)]
        ruta = P.dominadas(p, f0, frames, fps, (x0 - 0.2, -0.3), toques, 0.42, mira=0.5)
        o, _ = balon(deporte, tuple(ruta[f0][0]), 0.42)
        for f in range(f0, frames + 1):
            o.location, o.rotation_euler = ruta[f]
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
        return [(f0, (0, -0.3, 0.0))]
    # fútbol y americano: patada (a gol o, en americano, entre los postes)
    sale, pelota = (x0 - 1.9, -3.4, 0), (x0 - 0.3, -0.4, 0.42)
    arco = None
    if tipo == "americano":
        postes_americano((x0 + 0.4, 6.2, 0))
    else:
        arco = porteria((x0, 4.6, 0))
    p = P.Personaje("pateador", sale, 2.3, **P.prota())
    o, fo = balon(deporte, pelota, 0.42)
    contacto = P.patear(p, f0, fps, sale, (pelota[0], pelota[1], 0), 0.0)
    P.parado(p, contacto + int(0.8 * fps), frames, fps, animo=1.0, mira=0.0)
    if tipo == "americano":   # gol de campo: el balón espera parado, sube girando de punta a punta y pasa los postes
        o.rotation_mode = "YXZ"
        parado = (0.0, math.radians(82), 0.0)
        o.rotation_euler = parado
        o.keyframe_insert("rotation_euler", frame=1)
        pasa = tiro(o, fo, pelota, (x0 + 0.7, 6.2, 5.0), contacto, T.VUELO_GOL_CAMPO, fps, rebote=0.5, giro0=parado)
        o.rigid_body.linear_damping = 0.55    # cae, bota y se frena atrás de los postes (no regresa rodando al pateador)
        o.rigid_body.angular_damping = 0.5
        return [(contacto, (0, 0, 0)), (pasa, (0.3, 0.8, 1.4)), (pasa + int(1.0 * fps), (0, 0, 0.4))]
    gol = gol_en_red(o, arco, pelota, (x0 + 1.5, 4.6, 1.9), contacto, T.VUELO_GOL, fps, frames, 0.42)
    return [(contacto, (0, 0, 0)), (gol, (0.5, 0.6, 0.0)), (gol + int(1.0 * fps), (0, 0, 0))]


METALES = [((1.0, 0.62, 0.1), "oro"), ((0.78, 0.8, 0.84), "plata"), ((0.72, 0.38, 0.14), "bronce")]


def medalla_al_cuello(p, lugar: int, f0: int, fps: int) -> None:
    """Medalla con su listón, colgada del pecho del personaje (se mueve con él). Aparece en el cuadro f0."""
    s = p.s
    color, nombre = METALES[lugar]
    bpy.ops.mesh.primitive_cylinder_add(radius=0.105 * s, depth=0.03 * s, vertices=40, rotation=(math.radians(90), 0, 0))
    m = bpy.context.object
    m.data.materials.append(material(f"medalla_{nombre}", color, 0.42, 0.85))
    m.parent = p.torso
    m.location = (0, -0.195 * s, 0.27 * s)
    aparecer(m, f0, fps, giro=False)
    liston = material("liston", (0.75, 0.04, 0.04), 0.6)
    for sx in (1, -1):
        a, b = Vector((sx * 0.09 * s, -0.135 * s, 0.53 * s)), Vector((0, -0.185 * s, 0.33 * s))
        bpy.ops.mesh.primitive_cube_add(size=1)
        c = bpy.context.object
        c.data.materials.append(liston)
        c.parent = p.torso
        c.location = (a + b) / 2
        c.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
        c.scale = (0.035 * s, 0.012 * s, (b - a).length)
        aparecer(c, f0, fps, giro=False)


def _orillas(p, animo: float = 0.0) -> list:
    """Las orillas de un personaje que se queda de pie (de los pies a la cabeza, o hasta las manos en lo más alto
    del brinco si festeja). Se le pasan a la cámara como puntos que debe ver, para que no corte a nadie."""
    medio = (0.52 if animo else 0.34) * p.s
    salto = T.G * (0.455 ** 2) * min(animo, 1.0) / 8 if animo else 0.0
    arriba = p.base.z + (2.06 * p.s + salto if animo else 1.78 * p.s)
    return [(p.base.x + sx * medio, p.base.y, z) for sx in (-1, 1) for z in (p.base.z, arriba)]


def podio(frames: int, fps: int) -> dict:
    """Premiación: tres atletas en el podio; las medallas llegan de bronce a oro y el campeón festeja."""
    import sports.personaje3d as P
    blanco = material("podio", (0.9, 0.9, 0.93), 0.5)
    frente = material("podio_frente", TURQ, 0.5)
    puntos = []
    for lugar, (x, h) in enumerate(((0.0, 1.5), (-2.05, 1.0), (2.05, 0.65))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0.6, h / 2))
        c = bpy.context.object; c.scale = (2.0, 1.7, h); c.data.materials.append(blanco)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, -0.26, h / 2))
        fr = bpy.context.object; fr.scale = (1.7, 0.04, max(0.2, h - 0.3)); fr.data.materials.append(frente)
        p = P.Personaje(f"podio{lugar}", (x, 0.5, h), 2.0, **(P.otro(lugar) if lugar else P.prota()))
        P.parado(p, 1, frames, fps, mira=0.0, animo=(0.75, 0.0, 0.0)[lugar])
        medalla_al_cuello(p, lugar, int((0.9, 0.5, 0.15)[lugar] * fps), fps)
        puntos += _orillas(p, (0.75, 0.0, 0.0)[lugar])
    return {"ancho": 2.9, "mira_z": 3.3, "puntos": puntos}


def bandera_hoyo(pos) -> None:
    """La bandera del hoyo de golf, con su hoyo en el pasto."""
    bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=3.4, location=(pos[0], pos[1], 1.7), vertices=12)
    bpy.context.object.name = "asta_hoyo"
    bpy.context.object.data.materials.append(material("asta", (0.95, 0.95, 0.95), 0.4))
    bpy.ops.mesh.primitive_cone_add(radius1=0.5, radius2=0.0, depth=1.1, vertices=3, location=(pos[0] + 0.55, pos[1], 3.0),
                                    rotation=(0, math.radians(90), 0))
    t = bpy.context.object; t.scale = (1, 0.1, 1); t.data.materials.append(material("tela_hoyo", RED, 0.6))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.34, depth=0.02, location=(pos[0], pos[1], 0.012), vertices=32)
    bpy.context.object.data.materials.append(material("hoyo", (0.01, 0.01, 0.01), 0.9))


def accion(v: dict, deporte: str, frames: int, fps: int) -> dict:
    """Arma la escena. Regresa {"ancho": medio ancho que debe ver la cámara, "foco": puntos que sigue,
    "travelling": si el mundo se mueve}."""
    import sports.personaje3d as P
    global SUBE_TEXTO, FONDO_TEXTO
    tipo = v.get("tipo", "icono")
    obj = v.get("objeto") or v.get("icono") or "balon"
    ancho_dep = ANCHO_DEPORTE.get(deporte, ANCHO_DEPORTE.get(BALON.get(deporte, ""), 3.0))
    # básquet, voleibol y americano juegan arriba (el aro, la red, los postes): los textos suben para dejarles el centro
    con_aro = (BALON.get(deporte) in ("basquet", "voleibol", "americano") and tipo in ("numero", "marcador", "icono")
               and obj not in ("trofeo", "medalla"))
    # En vertical los textos suben por encima del tablero. En horizontal sobra ancho y falta alto: los textos van
    # a un lado de la canasta (o a los dos, en el marcador) y así la cámara puede quedarse cerca del jugador.
    lateral = con_aro and not VERTICAL
    SUBE_TEXTO, FONDO_TEXTO = (2.5 if BALON.get(deporte) == "voleibol" else 1.8, 2.0) if con_aro and VERTICAL else (0.0, 0.6)
    nado = deporte == "natacion" and T.es_travelling(v, deporte)
    if nado and VERTICAL:   # los nadadores van acostados: las cifras bajan para quedar cerca de ellos
        SUBE_TEXTO, FONDO_TEXTO = -1.3, 0.6
    a_un_lado = lateral and (tipo == "numero" or (tipo == "icono" and bool(v.get("texto"))))
    x_jugada, x_texto = (-2.0, 3.9) if a_un_lado else (0.0, 0.0)
    if v.get("dibujo") and os.getenv("ENTY_3D_LAB") == "1":   # laboratorio (sports/lab3d.py): nunca en producción
        from sports import escena_lab3d
        antes = SUBE_TEXTO, FONDO_TEXTO
        r = escena_lab3d.escena(v["dibujo"], deporte, frames, fps, sys.modules[__name__])
        if r is not None:
            return r
        SUBE_TEXTO, FONDO_TEXTO = antes     # lo que el laboratorio aún no hace sale con la jugada de siempre

    def jugada() -> dict:
        if T.es_travelling(v, deporte):
            travelling(deporte if deporte in T.TRAVELLING else "atletismo", frames, fps, meta=T.con_meta(v, deporte))
            if nado:   # plano medio de la protagonista: más cerca, y con la mirada baja para que no quede al fondo
                # y de las rodillas a la punta de los dedos siempre dentro del cuadro (acostada ocupa más ancho
                # que un corredor; con el cuerpo entero la cámara tendría que alejarse y se perdería la brazada)
                y0, z0 = CARRILES[0], T.Z_NADO
                return {"ancho": 2.7, "travelling": True, "mira_z": 2.3 if VERTICAL else None, "mira_fija": VERTICAL,
                        "puntos": [(-1.6, y0, z0), (2.6, y0, z0)] if VERTICAL else None}
            return {"ancho": 3.2, "travelling": True}
        if deporte == "general":   # esquí, rugby, bádminton...: sin jugada 3D propia, el protagonista lo cuenta de cerca
            # (antes salía un tiro a gol con balón de fútbol; revisión del 26 dic)
            p = P.Personaje("cuenta", (x_jugada, 0, 0), 2.4, **P.prota())
            if tipo in ("numero", "marcador"):
                P.parado(p, 1, frames, fps, mira=0.0, animo=0.6)
                return {"ancho": 2.4, "puntos": _orillas(p, 0.6)}
            P.pensar(p, 1, frames, fps)
            return {"ancho": 2.2, "puntos": _orillas(p)}
        domina, pelota, bota = T.dominadas(v, deporte), T.pelota_en_mano(v, deporte), T.bote(v, deporte)
        r = {"ancho": ancho_dep,
             "foco": accion_deporte(deporte, frames, fps, x0=x_jugada,
                                    variante="dominadas" if domina else "pelota" if pelota else "bote" if bota else "")}
        if domina or bota:   # plano medio: el jugador y el balón llenan el cuadro (no hay nada más que ver)
            r.update(ancho=1.7, mira_z=2.0, mira_fija=True, toma=4)   # siempre la toma cerrada
        if pelota:   # de la cintura para arriba: la pelota y la cara llenan el cuadro
            r.update(ancho=1.3, mira_z=3.35, mira_fija=True, toma=4, cerca=4.5,
                     puntos=[(x_jugada - 0.95, 0.0, 2.2), (x_jugada + 1.0, 0.0, 2.2), (x_jugada - 0.2, 0.0, 4.55)])
        if BALON.get(deporte) == "tenis":     # los dos jugadores completos: el de cerca hasta los pies y el rival
            r["puntos"] = [(x_jugada - 2.1, Y_RED_TENIS - 4.1, 0.0), (x_jugada + 0.4, Y_RED_TENIS - 4.1, 0.0),
                           (x_jugada - 1.1, Y_RED_TENIS - 3.6, 4.3), (x_jugada + 2.9, Y_RED_TENIS + 3.5, 4.4)]
            r["sin_paneo"] = True              # de lado, los dos jugadores obligarían a alejar mucho la cámara
        if BALON.get(deporte) == "voleibol":  # desde el lado del rematador: del otro, la red lo tapa
            r["banda"] = -1
        if BALON.get(deporte) == "basquet" and not bota:   # el tablero completo siempre en cuadro
            r["puntos"] = [(x_jugada - 1.6, 3.5, 7.45), (x_jugada + 1.6, 3.5, 7.45)]
            if x_jugada:   # el tirador ya no está al centro: sus pies también deben caber
                r["puntos"] += [(x_jugada - 1.6, -1.6, 0.0), (x_jugada + 0.2, -1.6, 0.0)]
        return r

    if tipo == "numero":
        num, uni = _numero_con_unidad(str(v.get("valor", "")), str(v.get("unidad") or ""), (x_texto, 0.6, 8.8), 3.4, fps,
                                      maximo=5.6 if a_un_lado else 4.0 if nado and VERTICAL else None)
        if v.get("etiqueta"):
            et = _texto_pop(v["etiqueta"], (x_texto, 0.6, 6.3), 1.9, WHITE, int(0.6 * fps), fps, "etiqueta")
            if a_un_lado:   # al lado de la canasta no hay nadie debajo: la etiqueta baja lo justo para no tocar el número
                et.location.z = min(et.location.z, min(_caja(o)[2] for o in (num, uni) if o) - 0.45 - et["caja"][3])
            else:           # debajo van los atletas: suben el número y su unidad hasta dejarle aire a la etiqueta
                arriba = [o for o in (num, uni) if o]
                falta = _caja(et)[3] + 0.3 - min(_caja(o)[2] for o in arriba)
                for o in arriba:
                    o.location.z += max(0.0, falta)
        return jugada()
    if tipo == "marcador":
        a, b = str(v.get("local", "")), str(v.get("visitante", ""))
        ga, gb = str(v.get("goles_local", "")), str(v.get("goles_visitante", ""))
        for k, (eq, gol) in enumerate(((a, ga), (b, gb))):
            x = (-1 if k == 0 else 1) * (4.4 if lateral else 2.15 if VERTICAL else 3.1)
            _texto_pop(gol, (x, 2.5, 8.6), 3.0, YELLOW, int(0.2 * fps) + k * 5, fps, f"gol{k}")
            if eq:
                _equipo(eq, (x, 2.5, 11.3), int(0.4 * fps) + k * 5, fps, f"eq{k}")
        if v.get("extra"):
            _texto_pop(v["extra"], (0, 2.5, 11.4 if not VERTICAL else 13.2), 1.5, TURQ, int(0.6 * fps), fps, "extra")
        r = jugada()
        r["ancho"] = max(r["ancho"], 3.2)
        return r
    if tipo == "comparacion":
        its = [it for it in (v.get("items") or []) if it][:3]
        its += [{}] * (2 - len(its))
        nums = [_num(it.get("valor", d)) for it, d in zip(its, (5, 3, 1))]
        tres = len(its) == 3
        # una medida (6 y 12 pies) no son 6 y 12 personas: con unidad van columnas
        personas = not tres and not v.get("unidad") and all(n == int(n) and 0 < n <= 12 for n in nums)
        mx = max(*nums, 1)
        # Quién festeja lo dice el guion ("gana": "mayor" o "menor"): no siempre gana el número más grande
        # (en un récord de tiempo gana el menor, y a veces solo se comparan dos cantidades). Sin eso, nadie.
        mejor = {"mayor": max(nums), "menor": min(nums)}.get(v.get("gana"))
        paso = 2.3 if tres else (3.7 if personas else 3.5)        # de un grupo al siguiente
        cabe_txt = paso - (0.4 if tres else 0.6)                   # ancho máximo de cada texto: que no choquen
        puntos = []

        def texto(txt, z, tam, color, f0, nombre, x):
            t = _texto_pop(txt, (x, 0.6, _z(z)), tam, color, f0, fps, nombre)
            if t.dimensions.x > cabe_txt:
                tam *= cabe_txt / t.dimensions.x
                bpy.data.objects.remove(t, do_unlink=True)
                t = _texto_pop(txt, (x, 0.6, _z(z)), tam, color, f0, fps, nombre)
            return t

        # quien gana va de verde, el color de la protagonista en el resto del video (el podio, la pregunta)
        tono = [0, 1, 2]
        if mejor is not None and nums.count(mejor) == 1:
            g = nums.index(mejor)
            tono[0], tono[g] = tono[g], tono[0]
        for k, (it, n) in enumerate(zip(its, nums)):
            col = (TURQ, YELLOW, ORANGE)[tono[k]]
            suyos = len(puntos)
            festeja = mejor is not None and n == mejor and nums.count(n) == 1
            escalon = material(f"escalon{k}", tuple(0.22 * c + 0.03 for c in col), 0.6)
            sg = -1 if k == 0 else 1
            x = (k - (len(its) - 1) / 2) * paso
            if personas:
                # equipos de verdad: cada quien llega corriendo desde su lado, frena y se acomoda en su grada.
                # Las gradas son largas (salen del cuadro) para que nadie suba por el aire ni atraviese nada.
                for fila in range(1, math.ceil(n / 3)):
                    x_in, x_out = x - sg * 1.55, sg * 16.0
                    bpy.ops.mesh.primitive_cube_add(size=1, location=((x_in + x_out) / 2, 0.6 + fila * 1.0, fila * 0.3))
                    e = bpy.context.object; e.scale = (abs(x_out - x_in), 1.0, fila * 0.6)
                    e.data.materials.append(escalon)
                for i in range(int(n)):
                    fila, colu = divmod(i, 3)
                    destino = (x + (colu - 1) * 0.95, 0.6 + fila * 1.0, fila * 0.6)
                    orden = fila * 3 + ((2 - colu) if k == 0 else colu)   # primero los que van más al centro
                    fi = 1 + orden * max(1, int(0.09 * fps))
                    ff = fi + int(1.1 * fps)
                    salida = (sg * (11.0 + 1.2 * (orden % 3)), destino[1], destino[2])   # formados, no encimados
                    p = P.Personaje(f"eq{k}_{i}", salida, 1.6, equipo=tono[k], seed=i + 10 * k, mira=-sg * math.pi / 2)
                    for f in range(1, fi):
                        p.pose(f, pos=Vector((salida[0], salida[1], salida[2] + p.alto_cadera)), mira=-sg * math.pi / 2)
                    P.correr(p, fi, ff, fps, salida, destino, frenar=True, fase=i * 1.3)
                    P.parado(p, ff + 1, frames, fps, mira=0.0, animo=0.6 if festeja else 0.0)
                    puntos += _orillas(p, 0.6 if festeja else 0.0)
            else:  # columnas que crecen desde el piso
                lado = 1.2 if tres else 1.4
                bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 1.0, 0))
                c = bpy.context.object
                c.data.materials.append(material(f"col{k}", col, 0.35))
                h = 0.8 + 4.2 * n / mx
                for f, z in ((1, 0.01), (int(1.0 * fps) + k * 6, h * 1.05), (int(1.25 * fps) + k * 6, h)):
                    c.scale = (lado, lado, z); c.location.z = z / 2
                    c.keyframe_insert("scale", frame=f); c.keyframe_insert("location", frame=f)
                # al frente de su columna (con dos, un poco hacia el centro para que la columna se vea completa)
                # el protagonista es quien gana (o, si nadie gana, quien presenta la primera cifra)
                es_prota = festeja if (mejor is not None and nums.count(mejor) == 1) else k == 0
                p = P.Personaje(f"ve{k}", (x if tres else sg * 1.05, -1.3, 0), 1.5 if tres else 1.8,
                                **(P.prota() if es_prota else P.otro(k + 1)))
                P.parado(p, 1, frames, fps, mira=0.0, animo=0.8 if festeja else 0.0)
                puntos += _orillas(p, 0.8 if festeja else 0.0)
            # textos encima de su grupo (o de su columna): primero la etiqueta y arriba el valor
            # (si la columna es más baja que su personaje, por encima de él: nadie tapa su etiqueta)
            tope = max(z for _, _, z in puntos[suyos:])
            arriba = (math.ceil(n / 3) - 1) * 0.6 + 1.6 * 1.8 + 0.9 if personas else max(0.8 + 4.2 * n / mx, tope + 0.1)
            z_et = arriba + 0.75
            valor = _fmt(it.get("valor", "")) + (f" {v['unidad']}" if v.get("unidad") else "")
            etiqueta = str(it.get("etiqueta") or "").strip()
            if etiqueta in (valor, _fmt(it.get("valor", "")), str(it.get("valor", "")).strip()):
                etiqueta = ""                                  # la etiqueta repetía el número: se muestra una sola vez
            z_val = z_et + (1.75 if etiqueta else 0.4)
            texto(valor, z_val, 2.8, col, int(0.9 * fps) + k * 6, f"v{k}", x)
            if etiqueta:
                texto(etiqueta, z_et, 1.7, WHITE, int(1.1 * fps) + k * 6, f"l{k}", x)
        return {"ancho": 3.4 if personas else 3.0, "puntos": puntos}
    if tipo == "linea_tiempo":
        anios = [str(y) for y in v.get("anios", [])] or [""]
        n = len(anios)
        paso = T.PASO_LINEA[0 if VERTICAL else 1]
        xs = [(i - (n - 1) / 2) * paso for i in range(n)]
        xa, xb = T.recorrido_linea(n, paso)
        llega = max(2, int(T.LLEGA_LINEA * frames))
        p = P.Personaje("viajero", (xa, -1.2, 0), 2.0, **P.prota())
        P.correr(p, 1, llega, fps, (xa, -1.2, 0), (xb, -1.2, 0), frenar=True)
        P.parado(p, llega + 1, frames, fps, mira=0.0, animo=0.5)   # se queda en cuadro, presentando el último año
        puntos = _orillas(p, 0.5)
        for i, (x, yr) in enumerate(zip(xs, anios)):
            llega = int(T.k_pilar(i, n, paso) * frames)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.55, depth=1, location=(x, 1.3, 0))
            c = bpy.context.object
            c.data.materials.append(material(f"pil{i}", [TURQ, YELLOW, ORANGE][i % 3], 0.35))
            h = 2.4 + i * 1.2
            for f, z in ((1, 0.01), (max(2, llega - 8), 0.01), (llega + 4, h * 1.08), (llega + 10, h)):
                c.scale = (1, 1, z); c.location.z = z / 2
                c.keyframe_insert("scale", frame=f); c.keyframe_insert("location", frame=f)
            # el año va por encima de la cabeza del caminante (pasa por delante de cada pilar): nunca lo tapa
            z_anio = max(h + 1.8, 5.4) + 0.8 * (i % 2)
            _texto_pop(yr, (x, 1.3, z_anio), 1.7, YELLOW if i == n - 1 else WHITE, max(1, llega), fps, f"y{i}")
        return {"ancho": (n - 1) / 2 * paso + 1.3, "puntos": puntos}
    if tipo == "cierre":
        puntos = []
        for i, x in enumerate((-2.5, 0, 2.5)):
            p = P.Personaje(f"fest{i}", (x, 0.5, 0), 2.1, **(P.prota() if i == 1 else P.otro(i + 1)))   # al centro, el protagonista
            P.parado(p, 1 + i * 4, frames, fps, mira=0.0, animo=1.0)   # no brincan todos al mismo tiempo
            puntos += _orillas(p, 1.0)
        _texto_pop("ENTY SPORTS", (0, 0.6, 7.6), 1.9, YELLOW, int(0.3 * fps), fps, "marca")
        return {"ancho": 3.0, "puntos": puntos}
    # icono / pregunta
    if tipo == "pregunta":
        p = P.Personaje("piensa", (-1.2, 0, 0), 2.4, **P.prota())
        P.pensar(p, 1, frames, fps)
        _texto_pop("?", (1.5, 1.0, 5.6), 4.2, YELLOW, int(0.3 * fps), fps, "pregunta")
        if deporte != "general" and not T.es_travelling({"tipo": "icono"}, deporte):
            rb = RADIO_BALON.get(BALON.get(deporte, ""), 0.45)
            balon(deporte, (1.0, -1.5, rb), rb)
        r = {"ancho": 2.6}
    elif T.presenta(v, deporte):
        # el protagonista enseña el balón de cerca, con las dos manos, y al final lo ofrece a la cámara
        rb = RADIO_BALON.get(BALON.get(deporte, ""), 0.45) * (0.75 if P.CON_ACTOR else 1.0)  # con el actor se ven las manos
        sitio = (0.0, -0.2)
        p = P.Personaje("presenta", (*sitio, 0), 2.3, mira=0.0, **P.prota())
        ruta = P.presentar(p, 1, frames, fps, sitio, rb, mira=0.0)
        o, _ = balon(deporte, tuple(ruta[1][0]), rb)
        o.rotation_mode = "XYZ"
        for f in range(1, frames + 1):
            o.location, o.rotation_euler = ruta[f]
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
        r = {"ancho": 1.3, "mira_z": 3.4, "mira_fija": True, "toma": 4, "cerca": 4.5,
             "puntos": [(-1.1, -0.2, 2.0), (1.1, -0.2, 2.0), (0.0, -0.2, 4.9)]}
    elif obj == "trofeo":
        p = P.Personaje("campeon", (0, 0, 0), 2.4, **P.prota())
        P.festejar(p, 1, frames, fps, 0.0, 0.8, estilo="trofeo")
        o = trofeo((0, 0, 0), 0.55)
        o["en_mano"] = "campeon"       # la mano agarra el tallo: ahí sí se tocan
        _pegar_a_mano(o, p, 1, frames, "r", (0.0, 0, -0.5))
        puntos = _orillas(p, 0.8)
        puntos.append((0.25, 0.0, max(z for _, _, z in puntos) + 1.5))   # la copa, en lo más alto del brinco
        for i, x in enumerate((-2.2, 2.2)):
            q = P.Personaje(f"apl{i}", (x, 1.5, 0), 1.9, **P.otro(i + 1))
            P.parado(q, 1 + 5 * (i + 1), frames, fps, mira=0.0, animo=0.6)
            puntos += _orillas(q, 0.6)
        r = {"ancho": 2.8, "puntos": puntos}
    elif obj == "medalla":
        r = podio(frames, fps)
    else:
        r = jugada()
    if v.get("texto"):
        _texto_pop(v["texto"], (x_texto, 0.6, 8.0), 2.6, YELLOW, int(0.4 * fps), fps, "texto")
    return r


ANCHO_DEPORTE = {'atletismo': 3.3, 'natacion': 3.3, 'ciclismo': 2.8, 'basquet': 2.2, 'tenis': 2.2, 'beisbol': 2.2, 'golf': 2.2}


def _numero_con_unidad(valor: str, unidad: str, pos, tam, fps, maximo: float | None = None):
    """El número grande y su unidad al lado (a 60% del tamaño), centrados juntos. Regresa (número, unidad).
    El dato es lo más importante de la escena: si es corto ("14 h") crece hasta llenar buena parte del ancho,
    y si es largo ("42.195 km") se achica lo justo para caber."""
    MAX = maximo or (4.6 if VERTICAL else 9.0)   # ancho que cabe en el cuadro
    MIN = min(MAX, 3.3 if VERTICAL else 4.2)     # ancho que debe llenar por lo menos

    def crear(t):
        num = _texto_pop(valor, pos, t, YELLOW, int(0.2 * fps), fps, "numero")
        uni = _texto_pop(unidad, pos, t * 0.6, TURQ, int(0.45 * fps), fps, "unidad") if unidad else None
        return num, uni, num.dimensions.x + ((t * 0.18 + uni.dimensions.x) if uni else 0.0)

    num, uni, total = crear(tam)
    k = MAX / total if total > MAX else min(MIN / total, 1.45) if total < MIN else 1.0
    if abs(k - 1.0) > 0.02:
        for o in (num, uni):
            if o:
                bpy.data.objects.remove(o, do_unlink=True)
        tam *= k
        num, uni, total = crear(tam)
    if uni:
        num.location.x = pos[0] - total / 2 + num.dimensions.x / 2
        uni.location.x = pos[0] + total / 2 - uni.dimensions.x / 2
        uni.location.z = num.location.z - tam * 0.2  # alineada con la base del número
    return num, uni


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
           muestras=24, campo_png: Path | None = None, escala=100, cuadros: list[int] | None = None,
           revisar: bool = False) -> None:
    global _TEX
    if v.get("dibujo") and os.getenv("ENTY_3D_LAB") == "1":    # laboratorio: la jugada lleva la cifra del dibujo
        from sports import lab3d
        v = lab3d.visual_de_jugada(v)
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
    sc.cycles.transparent_max_bounces = 16   # la espuma del nado son varias capas transparentes encimadas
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
    lab = None
    if v.get("dibujo") and os.getenv("ENTY_3D_LAB") == "1":    # laboratorio: tribuna, playera y superficie del dibujo
        from sports import escena_lab3d as lab
        campo_png = lab.preparar(v["dibujo"], deporte, campo_png, sys.modules[__name__])
    if lab:
        from sports import lab3d
        viaje = lab3d.viaja(v, deporte)
    else:
        viaje = T.es_travelling(v, deporte)
    dep_viaje = deporte if deporte in T.TRAVELLING else "atletismo"
    avance = T.VEL_REAL[dep_viaje] * ESCALA_ATLETA[dep_viaje] * segundos if viaje else None
    cam = escenario(dep_viaje if viaje else deporte, campo_png, vertical, idx, movil=avance,
                    noche=bool(lab) or v.get("tipo") == "cierre" or bool((v.get("dibujo") or {}).get("noche")))
    import sports.personaje3d as P
    P.vestir(dep_viaje if viaje else deporte)    # calzado, medias y traje del deporte; y quién es el protagonista
    pedidos = os.getenv("ENTY_ACTOR_JUGADAS", "")
    P.CON_ACTOR = bool(pedidos and (pedidos == "todos" or deporte in pedidos.split(","))
                       and bpy.app.version >= (5, 2, 0))
    r = accion(v, deporte, frames, fps)
    if lab:
        lab.reservar_etiqueta(v["dibujo"], r)       # el hueco de la palabra de la cifra (se escribe en el montaje)
    if deporte == "golf" and not any(o.name.startswith("asta_hoyo") for o in bpy.data.objects):
        bandera_hoyo((3.3, 4.6, 0))   # en las escenas sin jugada también hay una bandera de verdad, al fondo
    if deporte == "tenis" and v.get("tipo") in ("pregunta", "cierre"):
        red_tenis()                         # la red también está al fondo cuando nadie juega
    toma = r.get("toma")
    if toma is None and r.get("sin_paneo"):
        toma = (0, 1, 2, 4, 4)[idx % 5]     # en vez del paneo lateral, otra toma cerrada (por el lado contrario)
    movimiento_camara(cam, frames, idx, r.get("ancho") or 3.0, r.get("foco"), bool(r.get("travelling")),
                      r.get("mira_z"), r.get("puntos"), bool(r.get("mira_fija")), toma, r.get("cerca"),
                      r.get("banda"))
    if lab:
        lab.camaras(cam, r, frames)                 # los cortes de cámara y el telón lejos de la marca
    sc.rigidbody_world.point_cache.frame_start = 1
    sc.rigidbody_world.point_cache.frame_end = frames
    salida.mkdir(parents=True, exist_ok=True)
    if not revisar:
        doblar_con_actores(deporte, [f for f in (cuadros or range(1, frames + 1)) if 1 <= f <= frames])
    if revisar:   # control de calidad: no renderiza, mide cuadro por cuadro (ver sports/calidad3d.py)
        from sports import calidad3d
        if lab:
            lab.antes_de_revisar(frames)
        hallazgos = calidad3d.revisar(frames) + (lab.revisar_textos(frames) + lab.revisar_escena(frames) if lab else [])
        r = calidad3d.guardar(hallazgos, salida / "calidad.json")
        print(json.dumps(r, ensure_ascii=False))
        return
    if lab:
        lab.vestir_actores(v["dibujo"], deporte, [f for f in (cuadros or range(1, frames + 1)) if 1 <= f <= frames], salida)
        lab.guardar_etiqueta(v["dibujo"], frames, fps, salida / "etiqueta.json")
    quiero = set(cuadros) if cuadros else None
    ultimo = max(quiero) if quiero else frames
    for f in range(1, min(frames, ultimo) + 1):
        sc.frame_set(f)  # avanza las físicas en orden (también los cuadros que no se renderizan)
        if quiero is None or f in quiero:
            sc.render.filepath = str(salida / f"{f:05d}.png")
            bpy.ops.render.render(write_still=True)


def doblar_con_actores(deporte: str, frames: list) -> None:
    """En los deportes de ENTY_ACTOR_JUGADAS («futbol,basquet» o «todos»), cada muñeco lo actúa el personaje
    profesional con la ropa de su equipo. Si el actor no está (Blender viejo, sin internet), se ven los muñecos; en el
    laboratorio el pedazo falla, para que un video no mezcle personajes nuevos y muñecos (24 dic)."""
    pedidos = os.getenv("ENTY_ACTOR_JUGADAS", "")
    if not pedidos or (pedidos != "todos" and deporte not in pedidos.split(",")):
        return
    from sports import actor3d
    import sports.personaje3d as P
    nombre = os.getenv("ENTY_ACTOR", "rain")
    if not P.PERSONAJES:
        return
    if os.getenv("ENTY_3D_LAB") == "1":     # el laboratorio enseña a los personajes nuevos: sin ellos, el pedazo falla
        from sports import reparto_lab3d
        quienes = {reparto_lab3d.REPARTO[p.persona]["actor"] if getattr(p, "persona", None) else nombre for p in P.PERSONAJES}
        faltan = sorted(q for q in quienes if not actor3d.disponible(q))
        if faltan:
            raise SystemExit(f"ACTOR_FALTA: {', '.join(faltan)}; el laboratorio no sigue con el muñeco viejo")
    elif not actor3d.disponible(nombre):
        return
    mio = P.prota(deporte)["equipo"]
    otros = 0
    for i, p in enumerate(P.PERSONAJES):
        persona = getattr(p, "persona", None)         # solo el laboratorio reparte papeles (sports/reparto_lab3d.py)
        if persona:
            from sports import reparto_lab3d
        act = actor3d.Actor(reparto_lab3d.REPARTO[persona]["actor"] if persona else nombre, (0, 0, 0), 1.65)
        playera, short = P.EQUIPOS[p.equipo % len(P.EQUIPOS)]
        act.ropa(playera, playera if getattr(p, "traje_entero", False) else short)
        act.quitar_bufanda()
        if persona:
            reparto_lab3d.caracterizar(act, persona)
        elif p.equipo != mio or i > 0:     # el protagonista es siempre el mismo; los demás, otras personas
            otros += 1
            act.variar(otros)
        p.actor = act
        act.doblar(p, frames, getattr(p, "cara_actor", "sonrisa"))
        for lado, gesto in getattr(p, "dedos_actor", {}).items():    # solo el laboratorio pide manos (escena_lab3d)
            act.dedos(lado, gesto)
        print(f"   actor {persona or nombre} dobla a {p.raiz.name}", flush=True)


def cara_de_asombro(p) -> None:
    """Ojos grandes, cejas arriba y boca abierta en «O»: la cara que hace que alguien se detenga en una miniatura."""
    s = p.s
    nombre = p.raiz.name[:-5]
    for sx in (1, -1):
        ojo, pup, ceja = (bpy.data.objects[f"{nombre}_{k}{sx}"] for k in ("ojo", "pupila", "ceja"))
        ojo.scale = (0.95, 0.5, 1.3)
        pup.scale = (1.0, 0.5, 1.12)
        pup.location.y -= 0.004 * s
        brillo = bpy.data.objects.new(f"{nombre}_brillo{sx}", bpy.data.objects[f"{nombre}_pupila{sx}"].data.copy())
        bpy.context.collection.objects.link(brillo)
        brillo.data.materials.clear()
        brillo.data.materials.append(material("brillo_ojo", (1, 1, 1), 0.2, emision=6.0))
        brillo.parent = p.cabeza
        brillo.location = pup.location + Vector((sx * 0.009 * s, -0.008 * s, 0.012 * s))
        brillo.scale = (0.3, 0.3, 0.3)
        ceja.location.z += 0.022 * s
        ceja.rotation_euler = (0, math.radians(sx * 9), 0)
    boca = bpy.data.objects[f"{nombre}_boca"]
    boca.scale = (0.72, 0.42, 0.95)
    boca.location.z -= 0.004 * s


def portada(deporte: str, salida: Path, vertical: bool = True, muestras: int = 96, escala: int = 100,
            campo_png: Path | None = None, revisar: bool = False) -> Path:
    """Arte 3D de la miniatura (sin letras): el protagonista del deporte de cerca, con cara de asombro, enseñando
    el balón (o con la medalla de oro en los deportes sin balón), contraluz de color y la tribuna desenfocada.
    En vertical deja libre el tercio de arriba para el título; en horizontal, la mitad izquierda."""
    global _TEX, VERTICAL
    limpiar()
    _TEX = _texturas()
    _tribuna(deporte)
    VERTICAL = vertical
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = muestras
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = (1080, 1920) if vertical else (1920, 1080)
    sc.render.resolution_percentage = escala
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = os.getenv("PORTADA_VISTA", "Standard")
    sc.view_settings.look = "AgX - Punchy" if sc.view_settings.view_transform == "AgX" else "None"
    sc.view_settings.exposure = float(os.getenv('PORTADA_EXPO', '-1.1'))
    cam = escenario(deporte, campo_png, vertical, idx=1)
    import sports.personaje3d as P
    P.vestir(deporte)
    fps, fin = 30, 60
    from sports import actor3d
    if not revisar and os.getenv("ENTY_ACTOR", "rain") and actor3d.disponible(os.getenv("ENTY_ACTOR", "rain")):
        print(f"   portada con actor: {os.getenv('ENTY_ACTOR', 'rain')}", flush=True)
        cabeza = _portada_actor(deporte, os.getenv("ENTY_ACTOR", "rain"), fps)
        return _portada_toma(cam, cabeza, vertical, salida, actor=True)
    p = P.Personaje("estrella", (0, -0.2, 0), 2.3, mira=0.0, **P.prota())
    if BALON.get(deporte) == "medalla":
        r = math.radians
        # puños de festejo a la altura de la cabeza (en vertical las manos no deben subir hasta el título)
        p.pose(fin, pos=Vector((0, -0.2, p.alto_cadera)), inclina=-4, cabeza=-6, brazo_l=150, abre_l=30, codo_l=28,
               brazo_r=150, abre_r=30, codo_r=28, pierna_l=2, pierna_r=2, abrep_l=-7, abrep_r=-7)
        medalla_al_cuello(p, 0, 1, fps)
        oro = bpy.data.materials["medalla_oro"].node_tree.nodes["Principled BSDF"]
        oro.inputs["Base Color"].default_value = (1.0, 0.5, 0.02, 1)
        oro.inputs["Roughness"].default_value = 0.3
        oro.inputs["Emission Color"].default_value = (1.0, 0.45, 0.0, 1)
        oro.inputs["Emission Strength"].default_value = 0.15
        oro.inputs["Metallic"].default_value = 0.6
    else:
        rb = RADIO_BALON.get(BALON.get(deporte, ""), 0.45) * (1.3 if deporte in RADIO_BALON else 0.85)
        ruta = P.presentar(p, 1, fin, fps, (0, -0.2), rb, mira=0.0)
        o, _ = balon(deporte, tuple(ruta[fin][0]), rb)
        o.rotation_mode = "XYZ"
        o.location, o.rotation_euler = ruta[fin]
    cara_de_asombro(p)
    if revisar:   # el mismo control de calidad que las escenas (brazos, balón y cuerpo que no se atraviesen)
        from sports import calidad3d
        salida.parent.mkdir(parents=True, exist_ok=True)
        print(json.dumps(calidad3d.guardar(calidad3d.revisar(fin), salida.parent / "calidad.json"), ensure_ascii=False))
        return salida
    sc.frame_set(fin)
    bpy.context.view_layer.update()
    return _portada_toma(cam, p.cabeza.matrix_world.translation.copy(), vertical, salida)


def _portada_actor(deporte: str, nombre: str, fps: int) -> Vector:
    """El actor profesional (ver sports/actor3d.py) con la ropa del equipo: enseña el balón con las dos manos y
    sonríe; en los deportes sin balón festeja con los puños arriba y la medalla de oro. Regresa dónde quedó la cabeza."""
    from sports import actor3d
    import sports.personaje3d as P
    act = actor3d.Actor(nombre, (0, -0.2, 0), 2.3)
    playera, short = P.EQUIPOS[P.prota(deporte)["equipo"] % len(P.EQUIPOS)]
    act.ropa(playera, short)
    act.quitar_bufanda()
    s = act.s
    pecho = act.mundo("FK-Chest")
    if BALON.get(deporte) == "medalla":
        for L, sx in (("L", 1), ("R", -1)):
            hombro = act.mundo(f"FK-Upperarm.{L}")
            act.brazo_ik(L, hombro + Vector((sx * 0.30 * s, -0.08 * s, 0.30 * s)), polo=(sx, 0.2, -0.3),
                         dedos=hombro + Vector((sx * 0.42 * s, -0.12 * s, 0.55 * s)))
        act.girar("FK-Head", -8, 0, 4)
        act.cara("feliz")
        medalla_actor(act, pecho, s)
    else:
        rb = {"tenis": 0.035, "beisbol": 0.037, "golf": 0.03, "hockey": 0.04}.get(BALON.get(deporte, ""), 0.11) * s * 1.25
        rb = max(rb, 0.06 * s)                       # las pelotas chicas, un poco más grandes para que se lean
        bola = Vector((0, pecho.y - 0.30 * s, pecho.z - 0.12 * s))
        for L, sx in (("L", 1), ("R", -1)):
            act.brazo_ik(L, bola + Vector((sx * (rb + 0.045 * s), 0.05 * s, -0.03 * s)), polo=(sx * 0.8, 0.2, -1),
                         dedos=bola + Vector((sx * rb * 0.6, -0.06 * s, 0.02 * s)))
        balon(deporte, tuple(bola), rb)
        act.girar("FK-Head", -4, 0, 5)
        act.cara("sonrisa")
    return act.mundo("FK-Head")


def medalla_actor(act, pecho: Vector, s: float) -> None:
    """Medalla de oro con su listón, colgada del cuello del actor."""
    cuello = act.mundo("FK-Neck")
    centro = Vector((pecho.x, pecho.y - 0.16 * s, pecho.z - 0.16 * s))
    oro = material("medalla_oro", (1.0, 0.55, 0.08), 0.22, 1.0)
    liston = material("medalla_liston", (0.45, 0.0, 0.01), 0.55)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.075 * s, depth=0.014 * s, vertices=64, location=centro,
                                        rotation=(math.radians(90), 0, 0))
    disco = bpy.context.object
    disco.data.materials.append(oro)
    bisel = disco.modifiers.new("bisel", "BEVEL")
    bisel.width, bisel.segments = 0.004 * s, 3
    bpy.ops.mesh.primitive_torus_add(major_radius=0.06 * s, minor_radius=0.006 * s,
                                     location=(centro.x, centro.y - 0.008 * s, centro.z), rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(oro)
    for sx in (1, -1):   # dos tiras del listón, del aro de la medalla a los lados del cuello
        arriba = Vector((cuello.x + sx * 0.075 * s, cuello.y - 0.06 * s, cuello.z - 0.02 * s))
        abajo = Vector((centro.x + sx * 0.012 * s, centro.y + 0.004 * s, centro.z + 0.07 * s))
        d = arriba - abajo
        bpy.ops.mesh.primitive_cube_add(location=(abajo + arriba) / 2)
        t = bpy.context.object
        t.scale = (0.022 * s, 0.003 * s, d.length / 2)
        t.rotation_mode = "QUATERNION"
        t.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
        t.data.materials.append(liston)


def _portada_toma(cam, cabeza: Vector, vertical: bool, salida: Path, actor: bool = False) -> Path:
    sc = bpy.context.scene
    if actor:   # el actor tiene piel y tela de verdad: luz de cine (AgX) y la cámara a la altura de la cara
        sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Punchy"
        sc.view_settings.exposure = -0.3
        if vertical:
            cam.location, cam.data.lens = (0.45, -3.0, cabeza.z - 0.1), 42
            mirar(cam, (0.0, 0.0, cabeza.z + 0.2))   # la cabeza baja a media altura: el título va arriba
        else:
            cam.location, cam.data.lens = (-0.75, -2.3, cabeza.z - 0.15), 35
            mirar(cam, (-0.6, 0.0, cabeza.z - 0.12))
    # cámara: de cerca, un poco desde abajo (heroico) y con el fondo muy desenfocado
    elif vertical:
        cam.location = (0.7, -4.6, cabeza.z - 0.5)
        cam.data.lens = 40
        mirar(cam, (0.0, 0.0, cabeza.z + 0.4))
    else:
        cam.location = (-1.8, -6.2, cabeza.z - 0.45)
        cam.data.lens = 34
        mirar(cam, (-1.4, 0.0, cabeza.z - 0.5))
    if cam.animation_data:
        cam.animation_data.action = None
    cam.data.dof.aperture_fstop = 1.8 if actor else 1.6
    bpy.data.objects["foco"].location = (0, -0.45 if actor else -0.55, cabeza.z)
    # contraluz doble que recorta la silueta y luz suave en la cara
    _luz((-2.6, 2.2, cabeza.z + 2.0), 2600, (0.25, 0.85, 1.0), tam=2.0, hacia=tuple(cabeza))
    _luz((2.6, 2.2, cabeza.z + 2.0), 2600, (1.0, 0.55, 0.15), tam=2.0, hacia=tuple(cabeza))
    _luz((0.8, -3.0, cabeza.z + 0.8), 300 if actor else 160, (1, 0.95, 0.88), tam=2.5, hacia=tuple(cabeza))
    salida.parent.mkdir(parents=True, exist_ok=True)
    sc.render.filepath = str(salida)
    bpy.ops.render.render(write_still=True)
    return salida


def main() -> None:
    # la carpeta de texturas lleva el número del proceso, y otro proceso con ese número pudo dejar ahí las suyas: las que se
    # reutilizan si su archivo ya existe (el telón ampliado, el atardecer, los mosaicos) salían de otra escena
    shutil.rmtree(TEX, ignore_errors=True)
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
    ap.add_argument("--revisar", action="store_true", help="control de calidad sin renderizar")
    ap.add_argument("--portada", action="store_true", help="arte 3D de la miniatura en --salida (un PNG)")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    if a.portada:
        portada(a.deporte, Path(a.salida), not a.horizontal, a.muestras, a.escala, Path(a.campo) if a.campo else None,
                a.revisar)
        return
    render(json.loads(a.visual), a.deporte, a.segundos, Path(a.salida), a.idx, not a.horizontal, a.fps, a.muestras,
           Path(a.campo) if a.campo else None, a.escala,
           _lista(a.cuadros) if a.cuadros else None, a.revisar)


def _lista(txt: str) -> list[int]:
    if "-" in txt:
        a, b = map(int, txt.split("-"))
        return list(range(a, b + 1))
    return [int(x) for x in txt.split(",")]


if __name__ == "__main__":
    main()
