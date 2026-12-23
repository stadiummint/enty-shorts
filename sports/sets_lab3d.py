"""Sets de interior y modelos del laboratorio 3D (ver sports/lab3d.py): el taller, la fábrica, los guantes de boxeo, el
putter del golpe de croquet y la pelota de golf con hoyuelos. Los usa sports/escena_lab3d.py; la producción no lo carga.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

E = None          # el módulo escena3d que corre (lo pone escena_lab3d.escena)
PARED = 3.4       # y de la pared del fondo: los personajes quedan a 3 unidades, con aire para desenfocarla


# ---------------------------------------------------------------- piezas

def _pon(o, nombre: str, mat, choca: bool = False):
    o.name = nombre
    o.data.materials.append(mat)
    if not choca:
        o["sin_choque"] = 1
    return o


def caja(nombre: str, pos, medidas, mat, bisel: float = 0.03, choca: bool = False, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos, rotation=rot)
    o = _pon(bpy.context.object, nombre, mat, choca)
    o.scale = medidas
    if bisel:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        b = o.modifiers.new("bisel", "BEVEL")
        b.width, b.segments = min(bisel, min(medidas) * 0.45), 3
    return o


def tubo(nombre: str, a, b, radio: float, mat, choca: bool = False):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=radio, depth=d.length, location=(a + b) / 2, vertices=20)
    o = _pon(bpy.context.object, nombre, mat, choca)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# ---------------------------------------------------------------- texturas (pintadas con Pillow, sin archivos externos)

def _tablas(nombre: str, base: tuple, w: int = 1536, h: int = 1536, n: int = 12) -> Path:
    """Piso de tablas de madera: cada tabla con su tono y su veta."""
    from PIL import Image, ImageDraw, ImageFilter
    rnd = random.Random(3)
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    ancho = w / n
    for k in range(n):
        y = -rnd.random() * h * 0.5
        while y < h:
            largo = h * rnd.uniform(0.2, 0.4)
            t = rnd.uniform(0.82, 1.1)
            col = tuple(int(min(255, c * t)) for c in base)
            d.rectangle((k * ancho, y, (k + 1) * ancho, y + largo), fill=col)
            for _ in range(9):
                x = k * ancho + rnd.uniform(6, ancho - 6)
                d.line((x, y, x + rnd.uniform(-6, 6), y + largo), fill=tuple(int(c * 0.9) for c in col), width=rnd.choice((1, 2, 3)))
            d.line((k * ancho, y, (k + 1) * ancho, y), fill=tuple(int(c * 0.45) for c in base), width=4)
            y += largo
        d.line((k * ancho, 0, k * ancho, h), fill=tuple(int(c * 0.45) for c in base), width=4)
    destino = E.TEX / f"{nombre}.png"
    im.filter(ImageFilter.GaussianBlur(0.8)).save(destino)
    return destino


def _ladrillos(nombre: str, base: tuple, w: int = 2304, h: int = 1536) -> Path:
    from PIL import Image, ImageDraw
    rnd = random.Random(5)
    im = Image.new("RGB", (w, h), tuple(int(c * 0.78) for c in base))
    d = ImageDraw.Draw(im)
    a, b = 96, 40
    for j in range(h // b + 1):
        for i in range(-1, w // a + 1):
            x, y, t = i * a + (j % 2) * a / 2, j * b, rnd.uniform(0.9, 1.06)
            d.rounded_rectangle((x + 3, y + 3, x + a - 3, y + b - 3), radius=5, fill=tuple(int(min(255, c * t)) for c in base))
    destino = E.TEX / f"{nombre}.png"
    im.save(destino)
    return destino


def _pizarron(objeto: str | None) -> Path:
    """El plano del objeto en gis: su silueta, medidas con flechas y unos renglones (sin letras: vale en los dos idiomas)."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 1200, 760
    im = Image.new("RGB", (w, h), (30, 70, 60))
    d = ImageDraw.Draw(im)
    gis, tenue = (232, 238, 230), (150, 182, 170)
    cx, cy, r = 440, 390, 230

    def flecha(x0, y0, x1, y1):
        d.line((x0, y0, x1, y1), fill=tenue, width=6)
        ang = math.atan2(y1 - y0, x1 - x0)
        for x, y, s in ((x0, y0, 1), (x1, y1, -1)):
            for g in (0.45, -0.45):
                d.line((x, y, x + s * 26 * math.cos(ang + g), y + s * 26 * math.sin(ang + g)), fill=tenue, width=6)

    if objeto == "balon_americano":
        d.ellipse((cx - 300, cy - 175, cx + 300, cy + 175), outline=gis, width=9)
        d.line((cx - 95, cy - 70, cx + 95, cy - 70), fill=gis, width=9)
        for k in range(-3, 4):
            d.line((cx + k * 27, cy - 100, cx + k * 27, cy - 40), fill=gis, width=8)
        for sx in (-1, 1):
            d.arc((cx + sx * 205 - 40, cy - 125, cx + sx * 205 + 40, cy + 125), 90 if sx > 0 else -90, 270 if sx > 0 else 90, fill=gis, width=8)
        flecha(cx - 300, cy + 240, cx + 300, cy + 240)
    elif objeto == "guantes_boxeo":
        d.rounded_rectangle((cx - 150, cy - 230, cx + 150, cy + 90), radius=130, outline=gis, width=9)
        d.rounded_rectangle((cx - 230, cy - 90, cx - 120, cy + 90), radius=52, outline=gis, width=9)
        d.rectangle((cx - 115, cy + 95, cx + 115, cy + 210), outline=gis, width=9)
        flecha(cx + 235, cy - 230, cx + 235, cy + 210)
    else:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=gis, width=9)
        if objeto in ("balon", "balon_cafe"):
            pts = [(cx + 82 * math.sin(2 * math.pi * k / 5), cy - 82 * math.cos(2 * math.pi * k / 5)) for k in range(5)]
            d.line(pts + pts[:1], fill=gis, width=8)
            for x, y in pts:
                d.line((x, y, cx + (x - cx) * 2.1, cy + (y - cy) * 2.1), fill=gis, width=8)
        elif objeto == "medalla":
            pts = [(cx + q * math.sin(math.pi * k / 5), cy - q * math.cos(math.pi * k / 5))
                   for k in range(10) for q in ((150 if k % 2 == 0 else 66),)]
            d.line(pts + pts[:1], fill=gis, width=8)
        else:
            d.arc((cx - 60, cy - r, cx + 60, cy + r), -90, 90, fill=gis, width=7)
            d.line((cx - r, cy, cx + r, cy), fill=gis, width=7)
        flecha(cx - r, cy + 285, cx + r, cy + 285)
    rnd = random.Random(2)
    for k in range(6):                                      # apuntes: renglones de gis
        y = 170 + k * 78
        x = 850
        while x < 850 + (270 if k % 3 else 190):
            a = rnd.uniform(22, 60)
            d.line((x, y + rnd.uniform(-3, 3), x + a, y + rnd.uniform(-3, 3)), fill=tenue, width=9)
            x += a + 16
    destino = E.TEX / "pizarron.png"
    im.filter(ImageFilter.GaussianBlur(1.4)).save(destino)
    return destino


# ---------------------------------------------------------------- cuartos

def _cuarto(piso_img: Path, pared_mat, zoclo) -> None:
    """Quita la cancha y las gradas y levanta un cuarto: piso, pared del fondo, dos paredes laterales y zoclo."""
    for o in list(bpy.data.objects):
        if o.type == "MESH" and any(m and m.name.startswith(("cancha", "tribuna")) for m in o.data.materials):
            o.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -5, 0.0))
    piso = _pon(bpy.context.object, "piso_cuarto", E.material("lab_piso", rough=0.42, imagen=piso_img))
    piso.scale = (22, 17, 1)
    for nombre, pos, rot, esc in (("fondo", (0, PARED, 7), (math.radians(90), 0, 0), (22, 14, 1)),
                                  ("lado_i", (-7, PARED - 2.5, 7), (math.radians(90), 0, math.radians(90)), (5, 14, 1)),
                                  ("lado_d", (7, PARED - 2.5, 7), (math.radians(90), 0, math.radians(-90)), (5, 14, 1))):
        bpy.ops.mesh.primitive_plane_add(size=1, location=pos, rotation=rot)
        _pon(bpy.context.object, f"pared_{nombre}", pared_mat).scale = esc
    caja("zoclo", (0, PARED - 0.06, 0.2), (22, 0.12, 0.4), zoclo)


def _lampara(x: float, y: float, z: float, color: tuple, energia: float) -> None:
    """Lámpara colgante de taller: cable, campana esmaltada y foco encendido."""
    metal = E.material("lab_campana", color, 0.3, 0.1)
    tubo("cable", (x, y, z + 0.4), (x, y, 14), 0.025, E.material("lab_cable", (0.02, 0.02, 0.02), 0.6))
    bpy.ops.mesh.primitive_cone_add(radius1=0.62, radius2=0.14, depth=0.5, location=(x, y, z + 0.2), vertices=48, end_fill_type="NOTHING")
    c = _pon(bpy.context.object, "campana", metal)
    for p in c.data.polygons:
        p.use_smooth = True
    c.modifiers.new("grueso", "SOLIDIFY").thickness = 0.04
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, location=(x, y, z))
    _pon(bpy.context.object, "foco_lampara", E.material("lab_foco", (1.0, 0.8, 0.5), 0.5, emision=9.0))
    E._luz((x, y, z - 0.2), energia, (1.0, 0.82, 0.58), tam=0.9, hacia=(x, y - 0.4, 0))


def _herramientas(x: float, z: float) -> None:
    """Tablero con martillo, llave, serrucho y desarmadores: dice «taller» de un vistazo."""
    y = PARED - 0.1
    caja("tablero", (x, y, z), (2.7, 0.08, 2.1), E.material("lab_tablero", (0.5, 0.29, 0.13), 0.7))
    acero = E.material("lab_acero", (0.55, 0.57, 0.6), 0.3, 0.9)
    mango = [E.material(f"lab_mango{k}", c, 0.5) for k, c in enumerate(((0.75, 0.08, 0.05), (0.95, 0.5, 0.04), (0.02, 0.35, 0.55)))]
    f = y - 0.12
    tubo("martillo_m", (x - 0.95, f, z - 0.65), (x - 0.95, f, z + 0.5), 0.055, mango[0])          # martillo
    caja("martillo_c", (x - 0.95, f, z + 0.58), (0.5, 0.15, 0.19), acero)
    tubo("llave_m", (x - 0.35, f, z - 0.5), (x - 0.35, f, z + 0.45), 0.055, acero)               # llave
    for q in (-0.6, 0.55):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.05, location=(x - 0.35, f, z + q), rotation=(math.radians(90), 0, 0))
        _pon(bpy.context.object, "llave_a", acero)
    for k in range(3):                                                                          # desarmadores
        a = x + 0.2 + 0.36 * k
        tubo("desarmador_m", (a, f, z + 0.25), (a, f, z + 0.7), 0.085, mango[k])
        tubo("desarmador_p", (a, f, z - 0.3 + 0.1 * k), (a, f, z + 0.25), 0.03, acero)
    caja("serrucho", (x + 0.55, f, z - 0.62), (1.05, 0.04, 0.24), acero, 0.01, rot=(0, math.radians(5), 0))
    caja("serrucho_m", (x + 1.08, f, z - 0.66), (0.22, 0.09, 0.36), mango[1], 0.05)


def _repisa(x: float, z: float, ancho: float, cosas, madera) -> None:
    """Repisa en la pared con cosas encima: `cosas(k, posición)` pone la número k."""
    caja("repisa", (x, PARED - 0.35, z), (ancho, 0.7, 0.1), madera)
    n = max(1, int(ancho / 0.95))
    for k in range(n):
        cosas(k, (x + (k - (n - 1) / 2) * 0.95, PARED - 0.38, z + 0.05))


def _bote(k: int, pos) -> None:
    col = ((0.02, 0.4, 0.38), (0.8, 0.3, 0.05), (0.75, 0.68, 0.5), (0.1, 0.18, 0.4))[k % 4]
    r, h = 0.24, 0.42 + 0.12 * (k % 3)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=(pos[0], pos[1], pos[2] + h / 2), vertices=32)
    _pon(bpy.context.object, "bote", E.material(f"lab_bote{k % 4}", col, 0.45)).modifiers.new("bisel", "BEVEL").width = 0.03


def taller(objeto: str | None) -> None:
    """Taller de inventor: pared azul petróleo, pizarrón con el plano del objeto, tablero de herramientas, repisa y lámpara."""
    madera = E.material("lab_madera", (0.36, 0.18, 0.07), 0.55)
    _cuarto(_tablas("piso_taller", (150, 100, 62), n=30), E.material("lab_pared", (0.05, 0.16, 0.2), 0.85), madera)
    caja("marco_pizarron", (1.0, PARED - 0.08, 4.0), (4.3, 0.14, 2.86), madera)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(1.0, PARED - 0.17, 4.0), rotation=(math.radians(90), 0, 0))
    _pon(bpy.context.object, "pizarron", E.material("lab_pizarron", rough=0.9, imagen=_pizarron(objeto))).scale = (4.0, 2.55, 1)
    _herramientas(-1.75, 6.0)
    _repisa(1.9, 6.2, 3.8, _bote, madera)
    _lampara(0.9, 1.0, 6.6, (0.75, 0.1, 0.05), 160)


def fabrica(nuevo) -> None:
    """Nave de fábrica: ladrillo claro, tres ventanales por donde entra la luz y repisas con piezas ya terminadas.
    `nuevo(k, posición, tamaño)` hace una pieza del producto."""
    madera = E.material("lab_madera", (0.36, 0.18, 0.07), 0.55)
    _cuarto(_tablas("piso_fabrica", (128, 118, 108), n=20), E.material("lab_ladrillo", rough=0.85,
                                                                     imagen=_ladrillos("ladrillo", (206, 160, 130))), madera)
    marco = E.material("lab_marco", (0.03, 0.1, 0.13), 0.5)
    vidrio = E.material("lab_vidrio", (0.55, 0.8, 1.0), 0.4, emision=1.5)
    for k in (-1, 0, 1):
        x, y = k * 2.9, PARED - 0.05
        caja("ventana", (x, y, 6.3), (2.1, 0.1, 2.7), vidrio, 0)
        for dx in (-1.05, -0.35, 0.35, 1.05):
            caja("barrote", (x + dx, y - 0.08, 6.3), (0.09, 0.12, 2.8), marco, 0.01)
        for dz in (-1.38, -0.46, 0.46, 1.38):
            caja("travesano", (x, y - 0.08, 6.3 + dz), (2.2, 0.12, 0.09), marco, 0.01)
    _repisa(0.0, 3.75, 8.6, lambda k, q: nuevo(k, q, 0.62), madera)
    for x in (-1.7, 1.7):
        _lampara(x, 0.6, 7.0, (0.02, 0.3, 0.28), 130)


def mesa(x: float, y: float, alto: float, ancho: float, fondo: float) -> None:
    """Mesa de trabajo de madera con cubierta gruesa; su cara de arriba queda en `alto`."""
    madera, pata = E.material("lab_mesa", (0.5, 0.27, 0.11), 0.5), E.material("lab_pata", (0.05, 0.13, 0.15), 0.5)
    caja("mesa", (x, y, alto - 0.08), (ancho, fondo, 0.16), madera, 0.04, choca=True)
    caja("faldon", (x, y - fondo / 2 + 0.12, alto - 0.3), (ancho - 0.3, 0.07, 0.3), pata)
    for sx in (-1, 1):
        for sy in (-1, 1):
            caja("pata", (x + sx * (ancho / 2 - 0.16), y + sy * (fondo / 2 - 0.14), (alto - 0.16) / 2), (0.16, 0.16, alto - 0.16), pata)


# ---------------------------------------------------------------- modelos

def guantes_boxeo(pos, alto: float):
    """Par de guantes de boxeo de cuero rojo, parados sobre el puño blanco y con el pulgar hacia adentro."""
    cuero = E.material("lab_guante", (0.62, 0.012, 0.012), 0.28)
    blanco = E.material("lab_puno", (0.85, 0.83, 0.78), 0.55)
    h = alto
    piezas = []
    for lado in (-1, 1):
        bolas = []
        for (x, y, z), (a, b, c) in (((0, 0, 0.17), (0.25, 0.215, 0.31)), ((0.0, -0.03, 0.27), (0.27, 0.235, 0.22)),
                                     ((0, 0.01, -0.08), (0.185, 0.17, 0.2)),
                                     ((-lado * 0.235, -0.07, 0.07), (0.092, 0.105, 0.2))):    # el último es el pulgar
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=40, ring_count=24, location=(x * h, y * h, z * h))
            o = bpy.context.object
            o.scale = (a * h, b * h, c * h)
            bolas.append(o)
        for o in bolas:
            o.select_set(True)
        bpy.context.view_layer.objects.active = bolas[0]
        bpy.ops.object.join()
        g = bpy.context.object
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        m = g.modifiers.new("piel", "REMESH")                 # una sola piel: palma, dedos y pulgar se funden
        m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", 0.016 * h, True
        s = g.modifiers.new("suave", "SMOOTH")
        s.factor, s.iterations = 0.6, 6
        bpy.ops.object.convert(target="MESH")
        g.data.materials.clear()
        g.data.materials.append(cuero)
        partes = [g]
        for z, r, alto_p, mat in ((-0.32, 0.17, 0.3, blanco), (-0.28, 0.176, 0.06, cuero)):
            bpy.ops.mesh.primitive_cylinder_add(radius=r * h, depth=alto_p * h, location=(0, 0.01 * h, z * h), vertices=48)
            c = bpy.context.object
            c.data.materials.append(mat)
            v = c.modifiers.new("bisel", "BEVEL")
            v.width, v.segments = 0.022 * h, 3
            bpy.ops.object.convert(target="MESH")
            partes.append(c)
        bpy.ops.object.select_all(action="DESELECT")
        for o in partes:
            o.select_set(True)
        bpy.context.view_layer.objects.active = g
        bpy.ops.object.join()
        g.rotation_euler = (0, math.radians(lado * 5), math.radians(-lado * 14))
        g.location = (lado * 0.33 * h, 0, 0)
        piezas.append(g)
    bpy.ops.object.select_all(action="DESELECT")
    for o in piezas:
        o.select_set(True)
    bpy.context.view_layer.objects.active = piezas[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = "guantes_boxeo"
    for p in o.data.polygons:
        p.use_smooth = True
    o.select_set(False)
    o.location = pos
    return o


def hoyuelos(o, r: float, cuantos: int = 330) -> None:
    """La pelota de golf con sus hoyuelos de verdad (lisa parecía un huevo): se hunde la malla alrededor de `cuantos`
    puntos repartidos parejo en la esfera."""
    import bmesh
    from mathutils.kdtree import KDTree
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=288, v_segments=144, radius=r)
    kd = KDTree(cuantos)
    oro = math.pi * (3 - math.sqrt(5))
    for k in range(cuantos):
        z = 1 - 2 * (k + 0.5) / cuantos
        q = math.sqrt(1 - z * z)
        kd.insert((q * math.cos(k * oro), q * math.sin(k * oro), z), k)
    kd.balance()
    ancho = 0.82 * math.sqrt(4 / cuantos)                     # radio de cada hoyuelo, en radios de la pelota
    for v in bm.verts:
        n = v.co.normalized()
        d = kd.find(n)[2] / ancho
        if d < 1:
            v.co = n * r * (1 - 0.03 * (1 - d * d) ** 1.0)
    bm.to_mesh(o.data)
    bm.free()
    for p in o.data.polygons:
        p.use_smooth = True


def putter(largo: float, s: float):
    """Putter con el origen en el mango (arriba) y la cabeza a `largo` hacia -z, atravesada a la línea de tiro."""
    acero = E.material("lab_putter", (0.6, 0.62, 0.66), 0.25, 0.9)
    goma = E.material("lab_grip", (0.03, 0.03, 0.035), 0.7)
    papa = bpy.data.objects.new("putter", None)
    bpy.context.collection.objects.link(papa)
    papa.rotation_mode = "QUATERNION"
    for o in (tubo("putter_vara", (0, 0, 0), (0, 0, -largo), 0.012 * s, acero),
              tubo("putter_grip", (0, 0, 0.11 * s), (0, 0, -0.2 * s), 0.02 * s, goma),
              caja("putter_cabeza", (0, -0.01 * s, -largo), (0.19 * s, 0.075 * s, 0.05 * s), acero, 0.012 * s)):
        o.parent = papa
    return papa


def arco_triunfo(x: float, y: float, ancho: float, frames: int) -> None:
    """El Arco del Triunfo al fondo de la avenida: bloque de piedra con su bóveda, cornisas y relieves. Está lejos, así
    que no se va con los banderines: solo se recorre un poco (paralaje)."""
    piedra = E.material("lab_piedra", (0.66, 0.55, 0.4), 0.8)
    sombra = E.material("lab_piedra_s", (0.47, 0.37, 0.25), 0.85)
    w, h, fondo = ancho, ancho * 0.98, ancho * 0.24
    r, alto = w * 0.17, h * 0.42
    papa = bpy.data.objects.new("arco_triunfo", None)
    bpy.context.collection.objects.link(papa)
    perfil = [(-w / 2, 0), (-r, 0), (-r, alto)] + [(-r * math.cos(math.pi * k / 24), alto + r * math.sin(math.pi * k / 24)) for k in range(1, 24)] \
        + [(r, alto), (r, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
    c = bpy.data.curves.new("arco_perfil", "CURVE")
    c.dimensions, c.fill_mode, c.extrude = "2D", "BOTH", fondo / 2
    sp = c.splines.new("POLY")
    sp.points.add(len(perfil) - 1)
    for q, (a, b) in zip(sp.points, perfil):
        q.co = (a, b, 0, 1)
    sp.use_cyclic_u = True
    o = bpy.data.objects.new("arco_bloque", c)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.radians(90), 0, 0)
    c.materials.append(piedra)
    partes = [o]
    for z, grueso, sobra in ((1.0, 0.05, 0.07), (0.8, 0.035, 0.05), (0.42, 0.02, 0.015)):       # cornisas
        if z > 0.5:
            partes.append(caja("arco_cornisa", (0, 0, h * z), (w * (1 + sobra), fondo * (1 + 4 * sobra), h * grueso), sombra, 0.03))
        else:                                                                                   # la imposta no cruza el hueco
            for lado in (-1, 1):
                partes.append(caja("arco_imposta", (lado * (w / 2 + r) / 2, 0, h * z), (w / 2 - r, fondo * 1.08, h * grueso), sombra, 0.02))
    partes.append(caja("arco_atico", (0, 0, h * 1.055), (w * 0.94, fondo * 0.9, h * 0.07), piedra, 0.03))
    for lado in (-1, 1):
        partes.append(caja("arco_relieve", (lado * w * 0.335, -fondo / 2, h * 0.235), (w * 0.19, 0.16, h * 0.25), sombra, 0.06))
        partes.append(caja("arco_relieve", (lado * w * 0.335, -fondo / 2, h * 0.61), (w * 0.21, 0.1, h * 0.16), sombra, 0.04))
        partes.append(caja("arco_base", (lado * w * 0.335, 0, h * 0.03), (w * 0.35, fondo * 1.14, h * 0.06), sombra, 0.03))
    for k in range(9):                                                                          # escudos del ático
        partes.append(caja("arco_escudo", ((k - 4) * w * 0.1, -fondo / 2, h * 0.9), (w * 0.05, 0.12, h * 0.07), sombra, 0.03))
    for q in partes:
        q["sin_choque"] = 1
        q.parent = papa
    for f, dx in ((1, 0.5), (frames, -0.5)):
        papa.location = (x + dx, y, 0)
        papa.keyframe_insert("location", frame=f)
    for fc in E.curvas(papa):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
