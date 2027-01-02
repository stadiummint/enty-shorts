"""Sets de interior y modelos del laboratorio 3D (ver sports/lab3d.py): el taller, la fábrica, los guantes de boxeo, el
putter del golpe de croquet y la pelota de golf con hoyuelos. Los usa sports/escena_lab3d.py; la producción no lo carga.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

from sports import detalle_lab3d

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


def placa(nombre: str, contorno: list, pos, grosor: float, mat, bisel: float = 0.012, rot=(0, 0, 0)):
    """Una pieza plana recortada con ese `contorno` (x, z), de cara al cuadro."""
    m = bpy.data.meshes.new(nombre)
    n, g = len(contorno), grosor / 2
    m.from_pydata([(x, -g, z) for x, z in contorno] + [(x, g, z) for x, z in contorno], [],
                  [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, k + n, (k + 1) % n + n, (k + 1) % n) for k in range(n)])
    o = bpy.data.objects.new(nombre, m)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = pos, rot
    _pon(o, nombre, mat)
    import bmesh
    b = bmesh.new()
    b.from_mesh(m)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(m)
    b.free()
    if bisel:
        v = o.modifiers.new("bisel", "BEVEL")
        v.width, v.segments, v.limit_method = bisel, 2, "ANGLE"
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
    """Piso de tablas de madera: cada tabla con su tono, su veta y sus nudos (detalle_lab3d.tablas)."""
    from PIL import Image
    destino = E.TEX / f"{nombre}.png"
    detalle_lab3d.tablas(Image, base, w, h, n).save(destino)
    return destino


JUNTA, LADRILLO = 0.9, (0.94, 1.05)  # qué tan oscura va la junta y entre qué tonos va cada ladrillo, contra el color de base


def _ladrillos(nombre: str, base: tuple, w: int = 2304, h: int = 1536) -> Path:
    """Pared de ladrillo aparejado. La junta va apenas más oscura que el ladrillo: con la de antes (0.78) cada hilada era una
    raya marcada que pasaba por detrás de la cabeza de quien trabaja en la fábrica y competía con su cara (control de la
    cola del 28 dic: «una línea del fondo por la cabeza» en tres escenas). El muro se sigue leyendo de ladrillo por el
    aparejo y porque cada pieza cambia un poco de tono."""
    from PIL import Image, ImageDraw
    rnd = random.Random(5)
    im = Image.new("RGB", (w, h), tuple(int(c * JUNTA) for c in base))
    d = ImageDraw.Draw(im)
    a, b = 96, 40
    for j in range(h // b + 1):
        for i in range(-1, w // a + 1):
            x, y, t = i * a + (j % 2) * a / 2, j * b, rnd.uniform(*LADRILLO)
            d.rounded_rectangle((x + 3, y + 3, x + a - 3, y + b - 3), radius=5, fill=tuple(int(min(255, c * t)) for c in base))
    destino = E.TEX / f"{nombre}.png"
    im.save(destino)
    return destino


def _pizarron(objeto: str | None, medida: str | None = None) -> Path:
    """El plano del objeto en gis: su silueta y sus medidas con flechas. Sin palabras, para que valga en los dos idiomas: lo
    único escrito es la `medida` que el Short dio con su número («2 mm»), junto a la cota de la capa que mide. Los renglones
    de rayitas que imitaban apuntes se leían como letra que no se entiende (lista del 28 dic, 64): ahora es una regla."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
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

    if objeto == "capas":                                  # el corte de la cancha: de arriba abajo, como el bloque de la mesa
        x0, x1, y = 150, 720, 150
        rnd = random.Random(5)
        for alto, que in ((16, "ladrillo"), (120, "caliza"), (130, "grava"), (230, "piedra")):
            if que == "ladrillo":
                d.rectangle((x0, y, x1, y + alto), fill=(226, 120, 84))
            else:
                d.rectangle((x0, y, x1, y + alto), outline=gis, width=8)
            if que == "caliza":
                for k in range(x0 + 40, x1 + alto, 46):                     # rayado: la capa blanca
                    d.line((max(x0, k - alto), y + min(alto, k - x0) - 6, min(x1, k), y + max(0, k - x1) + 6), fill=tenue, width=5)
            for _ in range({"grava": 70, "piedra": 26}.get(que, 0)):
                r = rnd.uniform(9, 16) if que == "grava" else rnd.uniform(26, 50)
                a, b = rnd.uniform(x0 + r + 8, x1 - r - 8), rnd.uniform(y + r + 8, y + alto - r - 8)
                d.ellipse((a - r, b - r * 0.8, a + r, b + r * 0.8), outline=gis if que == "piedra" else tenue, width=6 if que == "piedra" else 5)
            y += alto
        d.line((x1 + 60, 150, x1 + 130, 150), fill=(226, 120, 84), width=7)           # la cota de la capa roja: dos flechas
        d.line((x1 + 60, 166, x1 + 130, 166), fill=(226, 120, 84), width=7)           # que la aprietan (mide milímetros)
        flecha(x1 + 95, 60, x1 + 95, 144)
        flecha(x1 + 95, 172, x1 + 95, 256)
        if medida:
            d.text((x1 + 150, 158), medida, fill=gis, font=ImageFont.truetype(str(E.FONT), 124), anchor="lm")
        for k in range(3):                                                             # el agua baja entre las piedras
            a = 250 + 180 * k
            d.line([(a + 14 * math.sin(q / 26), 170 + q) for q in range(0, 470, 12)], fill=(120, 190, 235), width=7)
            d.polygon([(a - 20, 640), (a + 20, 640), (a, 676)], fill=(120, 190, 235))
    elif objeto == "balon_americano":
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
    elif objeto == "garrocha":                             # la caña doblada, con sus nudos
        eje = [(cx - 300 + 600 * k / 40, cy + 190 - 330 * k / 40 - 130 * math.sin(math.pi * k / 40)) for k in range(41)]
        for dy in (-16, 16):
            d.line([(x, y + dy) for x, y in eje], fill=gis, width=8)
        for x, y in eje[::5]:
            d.line((x - 7, y - 24, x + 7, y + 24), fill=gis, width=9)
        flecha(cx - 300, cy + 270, cx + 300, cy + 270)
    elif objeto == "cinturon":
        d.rounded_rectangle((cx - 330, cy - 62, cx + 330, cy + 62), radius=20, outline=gis, width=9)
        d.ellipse((cx - 150, cy - 118, cx + 150, cy + 118), fill=(30, 70, 60), outline=gis, width=9)
        d.ellipse((cx - 85, cy - 66, cx + 85, cy + 66), outline=gis, width=8)
        flecha(cx - 330, cy + 190, cx + 330, cy + 190)
    elif objeto in ("guante_beisbol", "guante_ambidiestro"):
        for lado in ((-1, 1) if objeto.endswith("ambidiestro") else (-1,)):
            d.line((cx + lado * 120, cy + 90, cx + lado * 215, cy - 70), fill=gis, width=92)
            d.ellipse((cx + lado * 215 - 46, cy - 116, cx + lado * 215 + 46, cy - 24), fill=gis)
            d.line((cx + lado * 120, cy + 90, cx + lado * 215, cy - 70), fill=(30, 70, 60), width=74)
            d.ellipse((cx + lado * 215 - 37, cy - 107, cx + lado * 215 + 37, cy - 33), fill=(30, 70, 60))
        for k, alto in enumerate((190, 225, 225, 190)):
            x = cx + (k - 1.5) * 84
            d.rounded_rectangle((x - 40, cy - alto, x + 40, cy + 40), radius=40, fill=(30, 70, 60), outline=gis, width=9)
        d.ellipse((cx - 175, cy - 70, cx + 175, cy + 220), fill=(30, 70, 60), outline=gis, width=9)
        d.ellipse((cx - 85, cy - 5, cx + 85, cy + 140), outline=tenue, width=7)
        flecha(cx - 230, cy + 285, cx + 230, cy + 285)
    elif objeto == "bolsa_brea":                           # de dónde sale la brea: el abeto y la gota de resina de su tronco
        for ancho, arriba, abajo in ((120, -250, -95), (180, -150, 35), (235, -35, 165)):
            d.polygon([(cx, cy + arriba), (cx + ancho, cy + abajo), (cx - ancho, cy + abajo)], fill=(30, 70, 60))
            d.line([(cx, cy + arriba), (cx + ancho, cy + abajo), (cx - ancho, cy + abajo), (cx, cy + arriba)], fill=gis, width=9, joint="curve")
        d.rectangle((cx - 38, cy + 165, cx + 38, cy + 265), outline=gis, width=9)
        gx, gy = cx + 205, cy + 262
        d.ellipse((gx - 30, gy - 30, gx + 30, gy + 30), outline=gis, width=8)
        d.polygon([(gx - 24, gy - 16), (gx, gy - 78), (gx + 24, gy - 16)], fill=(30, 70, 60))
        d.line([(gx - 27, gy - 14), (gx, gy - 78), (gx + 27, gy - 14)], fill=gis, width=8, joint="curve")
        flecha(cx + 52, cy + 225, gx - 48, cy + 250)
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
    if objeto != "capas":                                   # una regla graduada al lado del plano
        d.line((960, 150, 960, 610), fill=tenue, width=8)
        for k in range(21):
            d.line((960, 150 + 23 * k, 960 + (70 if k % 5 == 0 else 34), 150 + 23 * k), fill=tenue, width=7)
    destino = E.TEX / ("pizarron_capas.png" if objeto == "capas" else "pizarron.png")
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
    # el foco, cálido y sin quemarse a blanco (era un disco plano: lista del 28 dic, 238), y su luz de verdad: alumbra hacia
    # abajo lo que hay en la mesa, que así deja sombra (L27, L30 y 66), y una más chica pinta el resplandor en la pared
    _pon(bpy.context.object, "foco_lampara", E.material("lab_foco", (1.0, 0.62, 0.24), 0.5, emision=2.6))
    E._luz((x, y, z - 0.2), energia, (1.0, 0.82, 0.58), tam=0.9, hacia=(x, y - 0.4, 0))
    bpy.ops.object.light_add(type="POINT", location=(x, y + 0.5, z - 0.05))
    halo = bpy.context.object
    halo.name = "halo_lampara"
    halo.data.energy, halo.data.color, halo.data.shadow_soft_size = energia * 3.2, (1.0, 0.72, 0.4), 0.3


def _herramientas(x: float, z: float) -> None:
    """Tablero con martillo, llave, serrucho y desarmadores: dice «taller» de un vistazo."""
    y = PARED - 0.1
    # un adorno sale entero o no sale: la orilla del cuadro lo partía a la mitad (escena_lab3d: ADORNO_CORTADO). El tablero
    # va junto al pizarrón y la cámara lo ve entero, como a él
    tablero = caja("tablero", (x, y, z), (2.7, 0.08, 2.1), E.material("lab_tablero", (0.5, 0.29, 0.13), 0.7))
    tablero["adorno"], tablero["a_cuadro"] = 1, "marco"
    acero = E.material("lab_acero", (0.55, 0.57, 0.6), 0.3, 0.9)
    mango = [E.material(f"lab_mango{k}", c, 0.5) for k, c in enumerate(((0.75, 0.08, 0.05), (0.95, 0.5, 0.04), (0.02, 0.35, 0.55)))]
    f = y - 0.12
    palo = E.material("lab_palo", (0.55, 0.32, 0.13), 0.5)
    # con su forma, no cajas y tubos (lista del 28 dic, 68). El martillo: mango de madera que se ensancha abajo, y la uña
    tubo("martillo_m", (x - 0.95, f, z - 0.6), (x - 0.95, f, z + 0.5), 0.045, palo)
    tubo("martillo_g", (x - 0.95, f, z - 0.7), (x - 0.95, f, z - 0.25), 0.07, mango[0])
    placa("martillo_c", detalle_lab3d.perfil_martillo(0.52), (x - 0.95, f, z + 0.6), 0.15, acero, 0.02)
    placa("llave_m", detalle_lab3d.perfil_llave(1.1), (x - 0.35, f, z - 0.42), 0.07, acero, 0.015)                  # llave
    bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.05, location=(x - 0.35, f, z - 0.55), rotation=(math.radians(90), 0, 0))
    _pon(bpy.context.object, "llave_a", acero)
    for k in range(3):                                                    # desarmadores: mango con su anillo, casquillo y punta plana
        a = x + 0.2 + 0.36 * k
        tubo("desarmador_m", (a, f, z + 0.3), (a, f, z + 0.7), 0.085, mango[k])
        tubo("desarmador_n", (a, f, z + 0.42), (a, f, z + 0.5), 0.092, E.material("lab_goma", (0.03, 0.03, 0.035), 0.7))
        tubo("desarmador_v", (a, f, z + 0.22), (a, f, z + 0.3), 0.05, acero)
        tubo("desarmador_p", (a, f, z - 0.22 + 0.1 * k), (a, f, z + 0.25), 0.027, acero)
        caja("desarmador_f", (a, f, z - 0.25 + 0.1 * k), (0.075, 0.02, 0.09), acero, 0.006)
    giro = (0, math.radians(5), 0)
    placa("serrucho", [(-q, w) for q, w in detalle_lab3d.perfil_serrucho(1.05)], (x + 1.02, f, z - 0.8), 0.025, acero, 0.0, giro)
    placa("serrucho_m", [(-0.1, -0.08), (0.02, -0.14), (0.16, -0.12), (0.2, 0.02), (0.15, 0.16), (0.19, 0.3), (0.06, 0.33), (-0.08, 0.27)],
          (x + 1.05, f, z - 0.78), 0.09, palo, 0.03, giro)
    for w in (0.04, 0.19):
        tubo("serrucho_t", (x + 1.0, f - 0.06, z - 0.78 + w), (x + 1.0, f, z - 0.78 + w), 0.02, acero)
    gancho = E.material("lab_gancho", (0.07, 0.07, 0.08), 0.4, 0.8)       # cada una cuelga de su gancho (estaban pegadas a la madera: 204)
    for a, b in ((x - 0.95, z + 0.42), (x - 0.35, z + 0.28), (x + 0.2, z + 0.2), (x + 0.56, z + 0.2), (x + 0.92, z + 0.2), (x + 0.2, z - 0.45), (x + 0.9, z - 0.47)):
        for dx in (-0.1, 0.1):
            tubo("gancho", (a + dx, y - 0.02, b), (a + dx, f - 0.11, b + 0.03), 0.022, gancho)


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
    bote = _pon(bpy.context.object, "bote", E.material(f"lab_bote{k % 4}", col, 0.45))
    bote.modifiers.new("bisel", "BEVEL").width = 0.03
    bote["adorno"] = 1


def taller(objeto: str | None, medida: str | None = None) -> None:
    """Taller de inventor: pared azul petróleo, pizarrón con el plano de lo que se estudia, tablero de herramientas, repisa
    y lámpara. Cada cosa tiene su lugar en la pared, por arriba de la cabeza de quien explica: el tablero se encimaba en la
    esquina del pizarrón y parecía descansar en su cabeza, y el último frasco de la repisa se salía del cuadro (lista del 28
    dic: L26, L29, 67, 203 y 239)."""
    madera = E.material("lab_madera", (0.36, 0.18, 0.07), 0.55)
    _cuarto(_tablas("piso_taller", (150, 100, 62), n=30), E.material("lab_pared", (0.05, 0.16, 0.2), 0.85), madera)
    marco = caja("marco_pizarron", (-0.1, PARED - 0.08, 6.3), (4.3, 0.14, 2.86), madera)
    marco["a_cuadro"] = "marco"
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-0.1, PARED - 0.17, 6.3), rotation=(math.radians(90), 0, 0))
    _pon(bpy.context.object, "pizarron", E.material("lab_pizarron_" + str(objeto), rough=0.9, imagen=_pizarron(objeto, medida))).scale = (4.0, 2.55, 1)
    _herramientas(3.85, 6.35)
    _repisa(-4.2, 5.3, 1.9, _bote, madera)
    _lampara(1.6, 0.3, 7.3, (0.75, 0.1, 0.05), 130)


def fabrica(nuevo) -> None:
    """Nave de fábrica: ladrillo claro, tres ventanales por donde entra la luz y repisas con piezas ya terminadas.
    `nuevo(k, posición, tamaño)` hace una pieza del producto."""
    madera = E.material("lab_madera", (0.36, 0.18, 0.07), 0.55)
    _cuarto(_tablas("piso_fabrica", (128, 118, 108), n=20), E.material("lab_ladrillo", rough=0.85,
                                                                     imagen=_ladrillos("ladrillo", (206, 160, 130))), madera)
    marco = E.material("lab_marco", (0.03, 0.1, 0.13), 0.5)
    vidrio = E.material("lab_vidrio", (0.55, 0.8, 1.0), 0.4, emision=1.5)
    # arriba de las cabezas: con el ventanal más abajo (6.3), detrás de quien cose pasaba un barrote desde cualquier toma
    # (guion 094, control del 30 dic); entre la repisa y él queda ladrillo liso
    alto = 7.4
    for k in (-1, 0, 1):
        x, y = k * 2.9, PARED - 0.05
        caja("ventana", (x, y, alto), (2.1, 0.1, 2.7), vidrio, 0)
        for dx in (-1.05, -0.35, 0.35, 1.05):
            caja("barrote", (x + dx, y - 0.08, alto), (0.09, 0.12, 2.8), marco, 0.01)
        for dz in (-1.38, -0.46, 0.46, 1.38):
            caja("travesano", (x, y - 0.08, alto + dz), (2.2, 0.12, 0.09), marco, 0.01)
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


ESCALA_CAPAS = 0.04       # unidades del mundo por centímetro de cancha en el bloque de la mesa
# de abajo arriba, en centímetros de verdad (ceramics.org y la página de Roland Garros, vistas el 28 dic): piedra y grava que
# dejan pasar el agua, 30 o más; escoria, 7 a 8; piedra caliza blanca, 6 a 7; y ladrillo molido, de 1 a 2 milímetros
CAPAS = (("piedra", 30.0), ("escoria", 7.5), ("caliza", 6.5), ("ladrillo", 0.15))
PIEL = 0.02               # lo menos que mide una capa en el bloque: el ladrillo, a escala, no se vería (0.006)


def capas(x: float, y: float, z: float) -> float:
    """El corte de una cancha de arcilla sobre la mesa, a escala: abajo las piedras grandes, luego la escoria oscura, la
    caliza blanca y, arriba, el ladrillo molido como una piel roja. Antes la tapa roja se leía casi tan gruesa como la caliza
    y las piedras eran bolas en fila (lista del 28 dic: L25, 61, 62 y 63). Regresa la altura de su cara de arriba."""
    r = random.Random(12)
    ancho, fondo = 1.5, 1.0
    mats = {"piedra": [E.material(f"lab_roca{k}", c, 0.9) for k, c in enumerate(((0.2, 0.2, 0.22), (0.31, 0.3, 0.29), (0.12, 0.125, 0.14)))],
            "escoria": [E.material(f"lab_escoria{k}", c, 0.95) for k, c in enumerate(((0.05, 0.045, 0.05), (0.1, 0.07, 0.06)))]}
    tierra = E.material("lab_tierra", (0.06, 0.055, 0.055), 0.95)
    piezas = []
    for nombre, cm in CAPAS:
        alto = max(PIEL, cm * ESCALA_CAPAS)
        if nombre in mats:
            piezas.append(caja("capa", (x, y, z + alto / 2), (ancho - 0.08, fondo - 0.08, alto), tierra, 0.0))
            chico, grande = (0.07, 0.2) if nombre == "piedra" else (0.028, 0.05)
            for lado, largo in (("frente", ancho), ("izq", fondo), ("der", fondo), ("atras", ancho)):
                puestas = []
                for _ in range(int(60 * largo * alto / (chico + grande) ** 2)):       # al azar y sin encimarse: ni fila ni cuadrícula
                    tam = r.uniform(chico, grande) * (1.0 if r.random() < 0.7 else 0.6)
                    a, h = r.uniform(-largo / 2 + tam, largo / 2 - tam), r.uniform(tam * 0.75, alto - tam * 0.75)
                    if any(math.hypot(a - a2, h - h2) < 0.8 * (tam + t2) for a2, h2, t2 in puestas):
                        continue
                    puestas.append((a, h, tam))
                    sy = fondo / 2 - 0.04
                    pos = {"frente": (x + a, y - sy, z + h), "atras": (x + a, y + sy, z + h),
                           "izq": (x - ancho / 2 + 0.04, y + a, z + h), "der": (x + ancho / 2 - 0.04, y + a, z + h)}[lado]
                    bpy.ops.mesh.primitive_ico_sphere_add(radius=tam, subdivisions=2, location=pos,
                                                          rotation=(r.random() * 3, r.random() * 3, r.random() * 3))
                    o = bpy.context.object
                    o.scale = (r.uniform(0.75, 1.0), r.uniform(0.55, 0.9), r.uniform(0.6, 0.95))
                    o.data.materials.append(r.choice(mats[nombre]))
                    o["sin_choque"] = 1
        elif nombre == "caliza":
            piezas.append(caja("capa", (x, y, z + alto / 2), (ancho, fondo, alto), E.material("lab_caliza", (0.86, 0.85, 0.8), 0.95), 0.008))
            for _ in range(46):                                    # sus granos: no es una barra lisa
                a, h = r.uniform(-ancho / 2 + 0.05, ancho / 2 - 0.05), r.uniform(0.03, alto - 0.03)
                bpy.ops.mesh.primitive_ico_sphere_add(radius=r.uniform(0.012, 0.024), subdivisions=1, location=(x + a, y - fondo / 2, z + h))
                _pon(bpy.context.object, "grano", E.material("lab_caliza_g", (0.6, 0.6, 0.57), 0.95))
        else:
            piezas.append(caja("capa", (x, y, z + alto / 2), (ancho + 0.004, fondo + 0.004, alto), E.material("lab_ladrillo_m", (0.62, 0.13, 0.04), 0.95), 0.0))
        z += alto
    for o in piezas:
        o["a_cuadro"] = "objeto"
    return z


def ladrillo_molido(x: float, y: float, z: float) -> float:
    """De qué está hecho lo rojo y cuánto mide: una losa de caliza blanca con su capita de ladrillo molido encima, medio
    ladrillo roto y el montón de polvo que sale de él. El número solo no decía qué se medía (lista del 28 dic, 56 y 199).
    Regresa la altura de lo más alto."""
    r = random.Random(5)
    rojo, polvo = E.material("lab_ladrillo_e", (0.5, 0.12, 0.05), 0.9), E.material("lab_ladrillo_m", (0.62, 0.13, 0.04), 0.95)
    piezas = [caja("losa", (x, y, z + 0.13), (1.3, 1.0, 0.26), E.material("lab_caliza", (0.86, 0.85, 0.8), 0.95), 0.012),
              caja("losa_capa", (x, y, z + 0.28), (1.304, 1.004, 0.04), polvo, 0.0)]
    alto = z + 0.3
    # medio ladrillo: entero por fuera y mordido por donde se rompió, con dos de sus hoyos
    b = 0.46
    borde = [(0.0, 0.0), (0.62, 0.0), (0.55, 0.1), (0.66, 0.19), (0.52, 0.29), (0.6, 0.37), (0.5, b), (0.0, b)]
    piezas.append(placa("ladrillo_roto", borde, (x - 0.58, y + 0.18, alto), 0.42, rojo, 0.02, (0, 0, math.radians(-14))))
    # el montón: un cono bajo con su falda, y granos sueltos alrededor
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=24, location=(x + 0.27, y - 0.1, alto - 0.05))
    monton = _pon(bpy.context.object, "polvo", polvo)
    for v in monton.data.vertices:                    # una falda que se abre abajo, sin aristas
        q = max(0.0, v.co.z)
        ancho = 0.3 * (1.12 - 0.5 * q * q) * (1 + 0.05 * math.sin(3 * math.atan2(v.co.y, v.co.x)))
        v.co = (v.co.x * ancho, v.co.y * ancho, max(0.1, v.co.z) * 0.33)      # lo de abajo, plano: queda dentro de la losa
    for c in monton.data.polygons:
        c.use_smooth = True
    piezas.append(monton)
    for _ in range(90):                               # y su grano, para que se lea molido
        a, q = r.uniform(0, 2 * math.pi), math.radians(r.uniform(12, 80))
        ancho = 0.3 * (1.12 - 0.5 * math.sin(q) ** 2) * math.cos(q)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=r.uniform(0.012, 0.026), subdivisions=1, rotation=(r.random() * 3, r.random() * 3, 0),
                                              location=(x + 0.27 + ancho * math.cos(a), y - 0.1 + ancho * math.sin(a), alto - 0.05 + 0.33 * math.sin(q)))
        _pon(bpy.context.object, "grano_rojo", rojo if r.random() < 0.6 else polvo)
    for _ in range(70):
        a, q = r.uniform(0, 2 * math.pi), 0.2 + 0.36 * r.random() ** 0.7
        px, py, g = x + 0.24 + q * math.cos(a), y - 0.1 + 0.8 * q * math.sin(a), r.uniform(0.012, 0.036)
        if abs(px - x) < 0.62 and abs(py - y) < 0.47:
            bpy.ops.mesh.primitive_ico_sphere_add(radius=g, subdivisions=1, location=(px, py, alto + g * 0.6), rotation=(r.random() * 3, r.random() * 3, 0))
            _pon(bpy.context.object, "grano_rojo", rojo if r.random() < 0.5 else polvo)
    for o in piezas:
        o["a_cuadro"] = "objeto"
    return alto + b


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


def _placa(nombre: str, contorno: list, grueso: float, mat, bisel: float, y: float = 0.0):
    """Una placa con la forma de `contorno` (puntos x, z), de frente a la cámara y con las orillas redondeadas."""
    c = bpy.data.curves.new(nombre, "CURVE")
    c.dimensions, c.fill_mode, c.extrude, c.bevel_depth, c.bevel_resolution = "2D", "BOTH", grueso / 2 - bisel, bisel, 4
    sp = c.splines.new("POLY")
    sp.points.add(len(contorno) - 1)
    for q, (a, b) in zip(sp.points, contorno):
        q.co = (a, b, 0, 1)
    sp.use_cyclic_u = True
    o = bpy.data.objects.new(nombre, c)
    bpy.context.collection.objects.link(o)
    o.rotation_euler, o.location = (math.radians(90), 0, 0), (0, y, 0)
    c.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.select_set(False)
    return o


def _juntar(partes: list, nombre: str, pos, suave: bool = True):
    bpy.ops.object.select_all(action="DESELECT")
    for q in partes:
        q.select_set(True)
        bpy.context.view_layer.objects.active = q
        bpy.ops.object.convert(target="MESH")            # aplica biseles y demás antes de unir
    bpy.context.view_layer.objects.active = partes[0]
    bpy.ops.object.join()
    o = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.select_set(False)
    o.name, o.location = nombre, pos
    if suave:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def home(pos, alto: float):
    """El home del béisbol parado de frente: goma blanca de cinco lados, con la punta abajo y su orilla negra."""
    h = alto / 2
    forma = [(-0.92, 1.0), (0.92, 1.0), (0.92, 0.0), (0.0, -1.0), (-0.92, 0.0)]
    negro = _placa("home_n", [(x * h, z * h) for x, z in forma], 0.26 * h, E.material("lab_home_n", (0.012, 0.012, 0.015), 0.6), 0.05 * h)
    blanco = _placa("home_b", [(x * h * 0.86, z * h * 0.86 + 0.012 * h) for x, z in forma], 0.12 * h,
                    E.material("lab_home_b", (0.86, 0.86, 0.83), 0.5), 0.035 * h, y=-0.13 * h)
    return _juntar([negro, blanco], "home", pos, suave=False)


def canasta_chica(pos, alto: float):
    """Una canasta completa en chico: poste, tablero con su cuadro, aro naranja y la red tejida, abierta por abajo."""
    h = alto
    blanco, naranja = E.material("lab_tablero_b", (0.88, 0.9, 0.93), 0.25), E.material("lab_aro", (0.9, 0.16, 0.01), 0.35)
    oscuro, hilo = E.material("lab_poste", (0.02, 0.05, 0.12), 0.4), E.material("lab_red", (0.92, 0.92, 0.9), 0.8)
    z_t, z_aro, r = 0.2 * h, 0.06 * h, 0.2 * h
    y_t = 0.2 * h
    partes = [caja("tab", (0, y_t, z_t), (0.86 * h, 0.05 * h, 0.58 * h), blanco, 0.015 * h)]
    for x, z, a, b in ((0, 0.47, 0.88, 0.03), (0, -0.09, 0.88, 0.03), (0.43, 0.19, 0.03, 0.58), (-0.43, 0.19, 0.03, 0.58),
                       (0, 0.31, 0.32, 0.025), (0, 0.1, 0.32, 0.025), (0.15, 0.205, 0.025, 0.22), (-0.15, 0.205, 0.025, 0.22)):
        partes.append(caja("tab_l", (x * h, y_t - 0.027 * h, z * h), (a * h, 0.02 * h, b * h), naranja, 0.004 * h))
    y_aro = y_t - 0.06 * h - r
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.016 * h, location=(0, y_aro, z_aro), major_segments=64)
    partes.append(_pon(bpy.context.object, "aro", naranja))
    partes.append(caja("aro_b", (0, y_t - 0.045 * h, z_aro), (0.14 * h, 0.07 * h, 0.05 * h), naranja, 0.008 * h))
    partes.append(tubo("poste", (0, y_t + 0.06 * h, -0.47 * h), (0, y_t + 0.06 * h, 0.2 * h), 0.032 * h, oscuro))
    partes.append(caja("base", (0, 0.08 * h, -0.475 * h), (0.5 * h, 0.46 * h, 0.05 * h), oscuro, 0.02 * h))
    n, filas, largo = 12, 5, 0.34 * h                     # la red: rombos que se angostan y no se cierran abajo

    def nudo(k, j):
        q = j / filas
        a = 2 * math.pi * (k + 0.5 * (j % 2)) / n
        rr = r * (1 - 0.42 * math.sin(q * math.pi * 0.5) + 0.05 * q * q)
        return Vector((rr * math.cos(a), y_aro + rr * math.sin(a), z_aro - largo * q))
    for j in range(filas):
        for k in range(n):
            for d in ((0, 1) if j % 2 else (-1, 0)):
                partes.append(tubo("hilo_red", nudo(k, j), nudo(k + d, j + 1), 0.0062 * h, hilo))
    return _juntar(partes, "canasta", pos)


PLAYERA = None      # colores y dibujo de su ficha cuando la playera es la de un equipo (lab3d.parecido); None = la del líder


def _tela_camiseta(lunares: bool, cierre: bool) -> Path:
    """La tela vista de frente: amarilla (la del líder) o blanca con lunares rojos (la del mejor escalador), con cuello,
    puños y cierre. El dibujo se proyecta sobre el modelo."""
    from PIL import Image, ImageDraw
    n = 1024
    im = Image.new("RGB", (n, n), (246, 246, 243) if lunares else PLAYERA.get("color", "#f8d62b") if PLAYERA else (255, 192, 0))
    d = ImageDraw.Draw(im)
    if PLAYERA and not lunares:                    # el dibujo de la playera va en el tronco (del 25% al 75% del ancho)
        patron, otro, k = PLAYERA.get("patron"), PLAYERA.get("color2", "#ffffff"), int(PLAYERA.get("rayas", 3))
        a, b = n * 0.24, n * 0.76
        if patron == "rayas":                      # k rayas repartidas, con una al centro
            w = (b - a) / (2 * k + 1)
            for i in range(k):
                d.rectangle((a + (2 * i + 1) * w, 0, a + (2 * i + 2) * w, n), fill=otro)
        elif patron == "aros":
            for i in range(k):
                d.rectangle((0, n * (0.2 + 0.7 * (2 * i + 1) / (2 * k + 1)), n, n * (0.2 + 0.7 * (2 * i + 2) / (2 * k + 1))), fill=otro)
        elif patron == "mitades":
            d.rectangle((n / 2, 0, n, n), fill=otro)
        elif patron == "franja_pecho":
            d.rectangle((a, n * 0.36, b, n * 0.48), fill=otro)
        if PLAYERA.get("manga"):
            d.rectangle((0, 0, n * 0.225, n), fill=PLAYERA["manga"])
            d.rectangle((n * 0.775, 0, n, n), fill=PLAYERA["manga"])
    if lunares:
        paso = n / 8.5
        for j in range(-1, 12):
            for i in range(-1, 11):
                x, y, r = (i + 0.5 * (j % 2)) * paso, j * paso * 0.86, paso * 0.3
                d.ellipse((x - r, y - r, x + r, y + r), fill=(206, 16, 26))
    raya = (150, 150, 152) if lunares else (178, 112, 0)
    if cierre:                                     # el de las camisetas de ciclista; la de fútbol va lisa
        d.rectangle((n / 2 - 5, 0, n / 2 + 5, n * 0.52), fill=raya)
        d.rounded_rectangle((n / 2 - 11, n * 0.2, n / 2 + 11, n * 0.245), radius=8, fill=(90, 90, 94))
    destino = E.TEX / f"camiseta_{'lunares' if lunares else 'amarilla'}.png"
    im.save(destino)
    return destino


def camiseta(pos, alto: float, lunares: bool, cierre: bool = True):
    """Camiseta con cuerpo, como puesta en un maniquí invisible: hombros, mangas, cuello y pliegues."""
    h = alto
    piezas = []
    for (x, y, z), (a, b, c), giro in (((0, 0, 0.17), (0.27, 0.135, 0.27), 0), ((0, 0, -0.06), (0.245, 0.125, 0.33), 0),
                                       ((0, 0.01, -0.2), (0.25, 0.13, 0.27), 0),
                                       ((0.25, 0.01, 0.27), (0.13, 0.105, 0.14), 0), ((-0.25, 0.01, 0.27), (0.13, 0.105, 0.14), 0),
                                       ((0.355, 0.0, 0.16), (0.105, 0.1, 0.19), -28), ((-0.355, 0.0, 0.16), (0.105, 0.1, 0.19), 28)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=40, ring_count=24, location=(x * h, y * h, z * h),
                                             rotation=(0, math.radians(giro), 0))
        o = bpy.context.object
        o.scale = (a * h, b * h, c * h)
        piezas.append(o)
    cuerpo = _juntar(piezas, "cam", (0, 0, 0))
    m = cuerpo.modifiers.new("piel", "REMESH")
    m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", 0.014 * h, True
    s = cuerpo.modifiers.new("suave", "SMOOTH")
    s.factor, s.iterations = 0.6, 10
    bpy.context.view_layer.objects.active = cuerpo
    cuerpo.select_set(True)
    bpy.ops.object.convert(target="MESH")
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(cuerpo.data)

    def corta(co, no, lado=0):                                # aquí termina la tela: queda abierta
        caras = [f for f in bm.faces if not lado or all(v.co.x * lado > 0.285 * h for v in f.verts)]     # la manga, sin el tronco
        geom = {g for f in caras for g in (*f.verts, *f.edges, f)}
        bmesh.ops.bisect_plane(bm, geom=list(geom), plane_co=co, plane_no=no, clear_outer=True)
    corta((0, 0, -0.4 * h), (0, 0, -1))
    for sx in (-1, 1):
        a = math.radians(28)
        corta((sx * 0.42 * h, 0, 0.055 * h), (sx * math.sin(a), 0, -math.cos(a)), sx)
    fuera = [v for v in bm.verts if (v.co.x / (0.105 * h)) ** 2 + ((v.co.z - 0.46 * h) / (0.1 * h)) ** 2 < 1 and v.co.z > 0.3 * h]
    bmesh.ops.delete(bm, geom=fuera, context="VERTS")
    for v in bm.verts:                                        # pliegues suaves que bajan de las axilas a la cintura
        q = max(0.0, min(1.0, (0.2 * h - v.co.z) / (0.5 * h)))
        v.co.y += 0.007 * h * q * math.sin(v.co.x / h * 34 + v.co.z / h * 9) * (1 if v.co.y < 0 else -1)
    uv = bm.loops.layers.uv.new("frente")
    for f in bm.faces:
        for lo in f.loops:
            lo[uv].uv = (lo.vert.co.x / h + 0.5, lo.vert.co.z / h + 0.5)
        f.smooth = True
    bm.to_mesh(cuerpo.data)
    bm.free()
    cuerpo.data.materials.clear()
    mat = E.material(f"lab_camiseta_{int(lunares)}", rough=0.7, imagen=_tela_camiseta(lunares, cierre))
    nt = mat.node_tree
    mapa = nt.nodes.new("ShaderNodeUVMap")
    mapa.uv_map = "frente"
    nt.links.new(mapa.outputs["UV"], next(q for q in nt.nodes if q.type == "TEX_IMAGE").inputs["Vector"])
    cuerpo.data.materials.append(mat)
    borde = cuerpo.modifiers.new("grueso", "SOLIDIFY")
    borde.thickness, borde.offset = 0.012 * h, -1.0
    bpy.ops.mesh.primitive_torus_add(major_radius=0.102 * h, minor_radius=0.017 * h, location=(0, 0.0, 0.372 * h),
                                     rotation=(math.radians(14), 0, 0), major_segments=48)
    cinta = (PLAYERA or {}).get("cuello") or (PLAYERA or {}).get("color", "#f8d62b")
    tono = (0.6, 0.012, 0.02) if lunares else tuple((int(cinta[k:k + 2], 16) / 255) ** 2.2 for k in (1, 3, 5)) if PLAYERA else (0.72, 0.36, 0.0)
    cuello = _pon(bpy.context.object, "cuello", E.material(f"lab_cuello_{int(lunares)}", tono, 0.7))
    cuello.scale = (1.0, 0.8, 1.6)
    return _juntar([cuerpo, cuello], "camiseta", pos)


def niebla(frames: int) -> None:
    """Niebla cerrada: velos blancos entre la persona y la tribuna (casi no se ven la cancha ni la gente) y uno bajo, a la
    altura de los pies, que pasa por delante. Se mueven despacio, cada uno a su paso."""
    for k, (y, tapa, alto) in enumerate(((5.0, 0.8, 30.0), (3.4, 0.5, 14.0), (1.7, 0.42, 7.0), (-1.3, 0.5, 1.5))):
        m = bpy.data.materials.new(f"lab_niebla{k}")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        n = {q: nt.nodes.new(f"ShaderNode{q}") for q in ("OutputMaterial", "MixShader", "BsdfTransparent", "Emission", "TexCoord",
                                                         "Mapping", "TexNoise", "MapRange", "SeparateXYZ", "Math")}
        n["Emission"].inputs["Color"].default_value, n["Emission"].inputs["Strength"].default_value = (0.5, 0.58, 0.68, 1), 0.62
        n["TexNoise"].inputs["Scale"].default_value, n["TexNoise"].inputs["Detail"].default_value = 0.32, 3.0
        n["MapRange"].inputs["From Min"].default_value, n["MapRange"].inputs["From Max"].default_value = 0.3, 0.7
        n["MapRange"].inputs["To Min"].default_value, n["MapRange"].inputs["To Max"].default_value = tapa * 0.55, min(1.0, tapa * 1.2)
        subida = nt.nodes.new("ShaderNodeMapRange")                  # se deshace hacia arriba
        subida.interpolation_type = "SMOOTHSTEP"
        subida.inputs["From Min"].default_value, subida.inputs["From Max"].default_value = alto * 0.25, alto
        subida.inputs["To Min"].default_value, subida.inputs["To Max"].default_value = 1.0, 0.0
        n["Math"].operation = "MULTIPLY"
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        for a, b in ((geo.outputs["Position"], n["Mapping"].inputs["Vector"]), (n["Mapping"].outputs["Vector"], n["TexNoise"].inputs["Vector"]),
                     (n["TexNoise"].outputs[0], n["MapRange"].inputs["Value"]), (geo.outputs["Position"], n["SeparateXYZ"].inputs["Vector"]),
                     (n["SeparateXYZ"].outputs["Z"], subida.inputs["Value"]), (n["MapRange"].outputs["Result"], n["Math"].inputs[0]),
                     (subida.outputs["Result"], n["Math"].inputs[1]), (n["Math"].outputs["Value"], n["MixShader"].inputs["Fac"]),
                     (n["BsdfTransparent"].outputs[0], n["MixShader"].inputs[1]), (n["Emission"].outputs[0], n["MixShader"].inputs[2]),
                     (n["MixShader"].outputs[0], n["OutputMaterial"].inputs["Surface"])):
            nt.links.new(a, b)
        nt.nodes.remove(n["TexCoord"])
        lugar = n["Mapping"].inputs["Location"]
        for f in (1, frames):
            lugar.default_value = (3.7 * k + (0.012 + 0.006 * k) * f * (1 if k % 2 else -1), 0, 1.3 * k)
            lugar.keyframe_insert("default_value", frame=f)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, y, alto / 2 - 0.02), rotation=(math.radians(90), 0, 0))
        o = _pon(bpy.context.object, f"niebla{k}", m)
        o.scale = (40, alto, 1)
        o.visible_diffuse = o.visible_glossy = o.visible_shadow = False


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
