"""El fútbol del laboratorio 3D (ver sports/lab3d.py) con medidas y jugadas de verdad.

SM (24 dic): «la portería es más chica que el personaje», «el balón en unas partes es blanco por completo sin los
hexágonos». Aquí están el balón con sus 12 pentágonos y 20 hexágonos cosidos, la portería reglamentaria (2.44 m por
7.32 m junto a personajes de 1.75 m) y el tiro contado en varias tomas: el cobro, el balón que entra y el festejo.
Los segundos de cada toma están en lab3d.momentos: los leen Blender y los efectos de sonido.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import convex_hull_2d

import sports.personaje3d as P
from sports import lab3d
from sports import piernas_lab3d
from sports import sets_lab3d as S
from sports import tiempos as T

METRO = 2.4                                  # unidades del mundo por metro (un personaje de 1.75 m mide 4.2)
YARDA = 0.9144 * METRO
ANCHO, ALTO, FONDO = 7.32 * METRO, 2.44 * METRO, 1.3 * METRO
R_BALON = 0.3                                # el reglamentario mide 0.11 m de radio (0.26): un pelo más grande para que se lea
E = None


# ---------------------------------------------------------------- balón

def _caras_balon():
    """Direcciones de las 32 caras de un balón (icosaedro truncado) y qué tan lejos queda cada una del centro."""
    import numpy as np
    g = (1 + 5 ** 0.5) / 2
    pent = [(0, a, b * g) for a in (-1, 1) for b in (-1, 1)]
    pent = pent + [(b, c, a) for a, b, c in pent] + [(c, a, b) for a, b, c in pent]
    hexa = [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    q = [(0, a / g, b * g) for a in (-1, 1) for b in (-1, 1)]
    hexa += q + [(b, c, a) for a, b, c in q] + [(c, a, b) for a, b, c in q]
    n = np.array(pent + hexa, "float32")
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return n, np.array([2.32744] * 12 + [2.26728] * 20, "float32")


def texturas_balon(carpeta: Path) -> tuple[Path, Path]:
    """(color, relieve) del balón: pentágonos oscuros, hexágonos blancos y la costura entre todos. Antes solo se pintaban
    los pentágonos y entre uno y otro quedaban zonas blancas lisas."""
    import numpy as np
    from PIL import Image
    color, relieve = carpeta / "futbol_lab.png", carpeta / "futbol_lab_relieve.png"
    W, H = 2048, 1024
    lon = (np.arange(W, dtype="float32") + 0.5) / W * 2 * math.pi - math.pi
    lat = math.pi / 2 - (np.arange(H, dtype="float32") + 0.5) / H * math.pi
    n, d = _caras_balon()
    a = np.zeros((H, W, 3), "uint8")
    alto = np.zeros((H, W), "uint8")
    for y0 in range(0, H, 128):
        la = lat[y0:y0 + 128, None]
        u = np.stack([np.cos(la) * np.cos(lon), np.cos(la) * np.sin(lon), np.broadcast_to(np.sin(la), (len(la), W))], -1)
        s = (u @ n.T) / d
        i = np.argpartition(-s, 1, axis=-1)[..., :2]
        v = np.take_along_axis(s, i, -1)
        cual = np.where(v[..., 0] >= v[..., 1], i[..., 0], i[..., 1])
        otra = np.where(v[..., 0] >= v[..., 1], i[..., 1], i[..., 0])
        lejos = np.abs(v[..., 0] - v[..., 1]) / np.linalg.norm(n[cual] / d[cual, None] - n[otra] / d[otra, None], axis=-1)
        base = np.where((cual < 12)[..., None], np.array((16, 17, 22), "float32"), np.array((238, 238, 236), "float32"))
        costura = np.clip((lejos - 0.016) / 0.014, 0, 1)[..., None]            # de cada lado, en radianes
        a[y0:y0 + 128] = base * costura + np.array((62, 64, 72), "float32") * (1 - costura)
        alto[y0:y0 + 128] = 255 * (1 - np.exp(-(lejos / 0.05) ** 2))           # los gajos se inflan, la costura se hunde
    Image.fromarray(a).save(color)
    Image.fromarray(alto).save(relieve)
    return color, relieve


def texturas_triadas(carpeta: Path, azteca: bool) -> Path:
    """El balón de los Mundiales de 1978 y 1982 (doce círculos blancos entre triángulos curvos) y el de México 1986, con los
    mismos triángulos llenos de grecas escalonadas. El dibujo, sin marca ni letras."""
    import numpy as np
    from PIL import Image
    color = carpeta / f"futbol_{'azteca' if azteca else 'tango'}_lab.png"
    W, H = 2048, 1024
    lon = (np.arange(W, dtype="float32") + 0.5) / W * 2 * math.pi - math.pi
    lat = math.pi / 2 - (np.arange(H, dtype="float32") + 0.5) / H * math.pi
    n, _ = _caras_balon()
    a = np.zeros((H, W, 3), "uint8")
    blanco, tinta = np.array((240, 240, 237), "float32"), np.array((18, 20, 30), "float32")
    for y0 in range(0, H, 128):
        la = lat[y0:y0 + 128, None]
        u = np.stack([np.cos(la) * np.cos(lon), np.cos(la) * np.sin(lon), np.broadcast_to(np.sin(la), (len(la), W))], -1)
        cerca = -np.partition(-(u @ n[:12].T), 2, axis=-1)
        lejos = np.degrees(np.arccos(np.clip(cerca[..., 0], -1, 1)))                   # del círculo más cercano (37.4 en el centro)
        tercero = np.degrees(np.arccos(np.clip(cerca[..., 2], -1, 1)))                 # las puntas se cortan antes de tocarse
        k = np.clip((lejos - 25.0) / 0.35, 0, 1) * np.clip((51.5 - tercero) / 0.35, 0, 1)
        orilla = np.clip((np.abs(lejos - 26.6) - 0.4) / 0.25, 0, 1)
        k = k * np.maximum(orilla, 0)                                                  # el filete blanco por dentro
        if azteca:
            # el adorno, a un tamaño que se lea en el Short: un filete blanco por dentro de cada triángulo, paralelo a sus
            # tres lados curvos, y un triángulo chico al centro. Las grecas de antes (rombos escalonados de 2.5°) medían 2
            # px en el video: se leían como cuadros concéntricos y rayas, una textura pixelada, y no como el balón de 1986
            # (lista del 28 dic: L60, 151 y 111)
            filete = np.clip((np.abs(lejos - 29.4) - 1.0) / 0.3, 0, 1)
            centro = np.clip((34.3 - lejos) / 0.3, 0, 1)
            k = k * filete * centro
        a[y0:y0 + 128] = blanco * (1 - k[..., None]) + tinta * k[..., None]
    Image.fromarray(a).save(color)
    return color


def coser_balones() -> None:
    """El relieve de las costuras en cada balón de fútbol de la escena (el color lo pone escena3d.balon)."""
    ruta = E.TEX / "futbol_lab_relieve.png"
    for m in bpy.data.materials:
        if not m.name.startswith("m_futbol") or not m.node_tree or m.node_tree.nodes.get("costura") or not ruta.exists():
            continue
        nt = m.node_tree
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.name, tex.image = "costura", bpy.data.images.load(str(ruta), check_existing=True)
        tex.image.colorspace_settings.name = "Non-Color"
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.6, 0.02
        nt.links.new(tex.outputs["Color"], b.inputs["Height"])
        bsdf = nt.nodes["Principled BSDF"]
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
        bsdf.inputs["Roughness"].default_value = 0.38


# ---------------------------------------------------------------- cancha y portería

def pasto(campo_png) -> Path:
    """El pasto a franjas sin la cancha pintada: las líneas de estas tomas (la esquina, la meta) se ponen donde tocan."""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("RGB", (1000, 1600), (38, 118, 52))
    d = ImageDraw.Draw(im)
    for k in range(0, 1600, 160):
        d.rectangle((0, k, 1000, k + 80), fill=(46, 132, 60))
    ruido = Image.effect_noise((1000, 1600), 34).convert("L")
    im = Image.composite(im, im.point(lambda v: int(v * 0.86)), ruido.filter(ImageFilter.GaussianBlur(0.8)))
    destino = Path(campo_png).with_name("pasto_lab.png") if campo_png else E.TEX / "pasto_lab.png"
    im.resize((2000, 3200), Image.BICUBIC).save(destino)
    return destino


def _linea(a, b, ancho: float = 0.26):
    """Línea de cal en el pasto, de `a` a `b`."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    d = b - a
    o = S.caja("linea", ((a.x + b.x) / 2, (a.y + b.y) / 2, 0.006), (d.length, ancho, 0.008), E.material("lab_cal", (0.88, 0.9, 0.88), 0.9), 0)
    o.rotation_euler.z = math.atan2(d.y, d.x)
    o["sin_choque"] = 1
    return o


def _arco(c, radio: float, a0: float, a1: float, ancho: float = 0.24):
    m = bpy.data.meshes.new("arco")
    n, vs = 24, []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        vs += [(c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, 0.0115) for r in (radio - ancho / 2, radio + ancho / 2)]
    m.from_pydata(vs, [], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)])
    m.materials.append(E.material("lab_cal", (0.88, 0.9, 0.88), 0.9))
    o = bpy.data.objects.new("linea_arco", m)
    bpy.context.collection.objects.link(o)
    o["sin_choque"] = 1
    return o


def banderin(c, frames: int) -> list:
    """El banderín de la esquina: asta blanca y tela que se mueve con el viento."""
    alto = 1.6 * METRO
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=alto, location=(c[0], c[1], alto / 2), vertices=20)
    asta = bpy.context.object
    asta.name = "asta_esquina"
    asta.data.materials.append(E.material("lab_asta_e", (0.92, 0.92, 0.9), 0.4))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=14, y_subdivisions=8, size=1, location=(c[0], c[1], alto - 0.34), rotation=(math.radians(90), 0, 0))
    t = bpy.context.object
    t.name = "tela_esquina"
    for v in t.data.vertices:
        v.co.x, v.co.y = (v.co.x + 0.5) * 0.95 + 0.04, v.co.y * 0.62
    t.data.materials.append(E.material("lab_tela_e", (0.85, 0.04, 0.05), 0.7))
    t["sin_choque"] = 1
    from mathutils import noise
    t.shape_key_add(name="Basis")
    for f0 in range(3):
        k = t.shape_key_add(name=f"viento{f0}")
        for v in t.data.vertices:
            u = v.co.x / 0.95
            k.data[v.index].co = v.co + Vector((-0.05 * u, -0.1 * u * u + 0.05 * u * noise.noise((v.co.x * 2, v.co.y * 2, f0)), 0)) \
                + Vector((0, 0, 0.13 * u * math.sin(u * 5.5 - f0 * 2.09)))
    for f in range(1, frames + 1, 2):
        for f0 in range(3):
            k = t.data.shape_keys.key_blocks[f"viento{f0}"]
            k.value = max(0.0, math.cos(2 * math.pi * f / 22 - f0 * 2.09)) * (0.8 + 0.2 * math.sin(f * 0.13))
            k.keyframe_insert("value", frame=f)
    for q in t.data.polygons:
        q.use_smooth = True
    return [asta, t]


CUELGA_MINIMO = 0.04 * METRO     # lo menos que cuelga el techo de la red entre sus orillas: plano, es una cuadrícula
CUADRO_RED = 0.12 * METRO        # el cuadro de la malla (el reglamentario mide de 10 a 12 cm; era de 15)
# cuánto se vence cada paño de la red hacia afuera o hacia abajo, en el centro (metros): el techo cuelga, los lados y el
# fondo se abomban apenas (el balón del gol se detiene en el plano del fondo: ahí casi no cambia)
CUELGA = {"red_techo": 0.11, "red_fondo": 0.03, "red_lado": 0.05}
SOMBRA_RED, SOMBRA_POSTE = 0.16, 0.34      # qué tan oscuras son en el pasto la sombra de la red y la de los postes (0 a 1)


def porteria(centro_x: float, y: float, con_red: bool = True, sede: str | None = None) -> dict:
    """Portería reglamentaria. Regresa lo que pide escena3d.gol_en_red (la red de fondo y su gancho) y sus `piezas`.
    Sin red (`porteria: "sin_red"`, la de antes de 1891) son solo los dos postes y el travesaño."""
    blanco = E.material("lab_poste", (0.93, 0.93, 0.93), 0.28)
    hilo = E.material("lab_red", (0.86, 0.88, 0.9), 0.9)
    piezas, r = [], 0.06 * METRO
    forma = lab3d.red_de(sede)                        # la de su época: el fondo puede caer hacia afuera (lista del 28 dic, 226)
    arriba = FONDO * lab3d.hondo_de_red(forma, 1.0)
    for sx in (-1, 1):
        x = centro_x + sx * (ANCHO / 2 + r)
        for nombre, a, b, rad in (("poste", (x, y, 0), (x, y, ALTO + 2 * r), r), ("tubo_red", (x, y + FONDO, 0), (x, y + arriba, ALTO), 0.04),
                                  ("tubo_red", (x, y, ALTO + r), (x, y + arriba, ALTO), 0.04))[:3 if con_red else 1]:
            piezas.append(S.tubo(nombre, a, b, rad, blanco))
    piezas.append(S.tubo("travesano", (centro_x - ANCHO / 2 - 2 * r, y, ALTO + r), (centro_x + ANCHO / 2 + 2 * r, y, ALTO + r), r, blanco))
    info = {"red": None, "y_linea": y, "pos": (centro_x, y, 0), "ancho": ANCHO, "alto": ALTO, "piezas": piezas}
    _sombra_porteria(centro_x, y, con_red, r)
    if not con_red:
        return info
    cuadro = CUADRO_RED
    azar = random.Random(19)

    def malla(nombre, loc, rot, sx, sy, afuera=-1.0):
        """Un paño de la red. No es una cuadrícula tiesa: cuelga de sus orillas (el techo se vence, los lados y el fondo se
        abomban hacia `afuera`) y cada nudo queda un poco fuera de su lugar (lista del 28 dic, 141)."""
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=max(2, round(sx / cuadro)), y_subdivisions=max(2, round(sy / cuadro)), size=1,
                                        location=loc, rotation=rot)
        o = bpy.context.object
        o.name = nombre
        o.scale = (sx, sy, 1)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        cuelga = CUELGA[nombre.rstrip("01")] * METRO
        for v in o.data.vertices:
            adentro = (1 - (2 * v.co.x / sx) ** 2) * (1 - (2 * v.co.y / sy) ** 2)      # 0 en las orillas, 1 en el centro
            if adentro > 1e-6:
                v.co.z += afuera * cuelga * adentro ** 0.7 + azar.uniform(-1, 1) * 0.012 * METRO
                v.co.x += azar.uniform(-1, 1) * 0.008 * METRO
                v.co.y += azar.uniform(-1, 1) * 0.008 * METRO
        o.data.materials.append(hilo)
        o["sin_choque"] = 1
        piezas.append(o)
        return o

    de_pie = math.radians(90)
    cae = FONDO - arriba
    red = malla("red_fondo", (centro_x, y + FONDO - cae / 2, ALTO / 2), (de_pie + math.atan2(cae, ALTO), 0, 0), ANCHO, math.hypot(ALTO, cae))
    redes = [red, malla("red_techo", (centro_x, y + arriba / 2, ALTO), (0, 0, 0), ANCHO, arriba)]
    redes += [malla(f"red_lado{k}", (centro_x + sx * ANCHO / 2, y + FONDO / 2, ALTO / 2), (0, de_pie, 0), ALTO, FONDO, float(sx))
              for k, sx in ((0, -1), (1, 1))]
    if cae > 0:                                       # los lados siguen la caída del fondo
        for o in redes[2:]:
            for v in o.data.vertices:
                v.co.y = (v.co.y + FONDO / 2) * lab3d.hondo_de_red(forma, 0.5 - v.co.x / ALTO) - FONDO / 2
    if forma["cuerda"]:                               # la cuerda a media altura, por los lados y por atrás
        medio = y + FONDO * lab3d.hondo_de_red(forma, 0.5)
        izq, der = centro_x - ANCHO / 2, centro_x + ANCHO / 2
        for a, b in (((izq, y, ALTO / 2), (izq, medio, ALTO / 2)), ((izq, medio, ALTO / 2), (der, medio, ALTO / 2)), ((der, medio, ALTO / 2), (der, y, ALTO / 2))):
            piezas.append(S.tubo("cuerda_red", a, b, 0.035, hilo))
    # el marco que sujeta la red al piso, por los lados y por detrás: sin él, la orilla de abajo de la red se perdía contra
    # la barda del estadio (lista del 28 dic, 228)
    for sx in (-1, 1):
        x = centro_x + sx * (ANCHO / 2 + r)
        piezas.append(S.tubo("base_red", (x, y, 0.04), (x, y + FONDO, 0.04), 0.04, blanco))
    piezas.append(S.tubo("base_red", (centro_x - ANCHO / 2 - r, y + FONDO, 0.04), (centro_x + ANCHO / 2 + r, y + FONDO, 0.04), 0.04, blanco))
    gancho = bpy.data.objects.new("red_gancho", None)
    bpy.context.collection.objects.link(gancho)
    gancho.location = red.location.copy()
    h = red.modifiers.new("gancho", "HOOK")
    h.object, h.falloff_type, h.falloff_radius = gancho, "SMOOTH", 2.6
    h.vertex_indices_set(list(range(len(red.data.vertices))))
    h.center = red.location.copy()
    for o in redes:
        w = o.modifiers.new("hilos", "WIREFRAME")
        w.thickness, w.use_even_offset = 0.034, False
    return {**info, "red": red, "gancho": gancho, "y_red": y + FONDO}


def _sombra(nombre: str, puntos, alfa: float, z: float):
    """Una sombra tendida en el pasto: una hoja oscura y translúcida con esos puntos (x, y). La cámara y el control la pasan
    de largo (su nombre empieza con «sombra»)."""
    mat = bpy.data.materials.get(f"lab_{nombre}")
    if mat is None:
        mat = bpy.data.materials.new(f"lab_{nombre}")
        mat.use_nodes = True
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.01, 0.035, 0.015, 1)
        b.inputs["Alpha"].default_value, b.inputs["Roughness"].default_value = alfa, 1.0
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        else:
            mat.blend_method = "BLEND"
    malla = bpy.data.meshes.new(nombre)
    malla.from_pydata([(px, py, z) for px, py in puntos], [], [tuple(range(len(puntos)))])
    o = bpy.data.objects.new(nombre, malla)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    o.visible_shadow = False
    o["sin_choque"] = 1
    return o


def _sombra_porteria(centro_x: float, y: float, con_red: bool, r: float) -> None:
    """La sombra de la portería en el pasto. Los postes son delgados y la red es de hilos: casi no proyectaban nada y la
    portería parecía flotar junto a un jugador que sí tenía sombra (lista del 28 dic: L57 y 135). De día se tiende hacia
    donde va la luz del sol (la de los postes, la del travesaño y, más tenue, la de la red); de noche, con luz de todos
    lados, queda al pie: un apoyo oscuro bajo cada poste y bajo la red."""
    from sports import escena_lab3d as lab
    corre = Vector((0.0, 0.0))
    if lab.DE_DIA[0]:
        a, b = (math.radians(g) for g in lab3d.SOL)
        rayo = Vector((-math.cos(a) * math.sin(b), math.sin(a), -math.cos(a) * math.cos(b)))      # hacia dónde va la luz
        corre = Vector((rayo.x, rayo.y)) * (ALTO / -rayo.z)
    pies = [Vector((centro_x + sx * (ANCHO / 2 + r), y)) for sx in (-1, 1)]
    for pie in pies:                                  # el apoyo de cada poste
        disco = [(pie.x + 2.6 * r * math.cos(k * math.pi / 8), pie.y + 2.6 * r * math.sin(k * math.pi / 8)) for k in range(16)]
        _sombra("sombra_poste", disco, SOMBRA_POSTE, 0.012)
    if corre.length > 1e-3:
        de_lado = Vector((-corre.y, corre.x)).normalized() * 1.2 * r
        for pie in pies:                              # el poste tendido
            _sombra("sombra_poste", [pie - de_lado, pie + de_lado, pie + corre + de_lado, pie + corre - de_lado], SOMBRA_POSTE, 0.0125)
        a0, a1 = pies[0] + corre, pies[1] + corre     # y el travesaño
        ancho = Vector((0.0, 1.2 * r))
        _sombra("sombra_poste", [a0 - ancho, a1 - ancho, a1 + ancho, a0 + ancho], SOMBRA_POSTE, 0.013)
    if con_red:
        huella = [Vector((centro_x + sx * ANCHO / 2, y + q)) for sx in (-1, 1) for q in (0.0, FONDO)]
        puntos = huella + [p + corre for p in huella]
        orilla = [puntos[k] for k in convex_hull_2d(puntos)]
        _sombra("sombra_porteria", orilla, SOMBRA_RED, 0.0135)
    else:
        _sombra("sombra_porteria", [pies[0] + Vector((0, -r)), pies[1] + Vector((0, -r)), pies[1] + Vector((0, r)), pies[0] + Vector((0, r))],
                SOMBRA_RED * 0.5, 0.0135)


def porteria_de_fondo(lado: int = 1, con_red: bool = True) -> None:
    """La portería detrás de quien habla: se ve un poste con su esquina y la red (entera mide más que el cuadro)."""
    y = 4.9
    porteria(lado * (2.5 - ANCHO / 2), y, con_red)
    _linea((-14, y), (14, y))


RAYA_ATRAS = 1.6               # lo que se corre la cancha pintada para que la raya de media cancha no pase bajo los pies
Y_META = 16.5 * METRO + RAYA_ATRAS      # la línea de meta: quien habla del gol está a la entrada del área, con su raya detrás de los talones
Y_TRIBUNA = Y_META + 7.0       # la barda y la tribuna, detrás de la portería


def _piso():
    return next((o for o in bpy.data.objects if o.type == "MESH" and any(m and m.name.startswith("cancha") for m in o.data.materials)), None)


def _telon():
    return next((o for o in bpy.data.objects if o.type == "MESH" and any(m and m.name.startswith("tribuna") for m in o.data.materials)), None)


def raya_atras() -> None:
    """Quien habla en la cancha pintada queda parado delante de la raya de media cancha, no encima: la raya pasaba por debajo
    de las suelas en la pregunta, en «1982» y en el marcador (lista del 28 dic, 250). El círculo central queda al frente,
    lejos del balón y de la columna."""
    piso = _piso()
    if piso is not None:
        piso.location.y = RAYA_ATRAS


def banda() -> None:
    """La línea de banda, detrás de quienes están junto al marcador (`escena_lab3d.lejos_del_saque`)."""
    _linea((-70, 3.4), (70, 3.4))


def rayas_del_area(centro_x: float, meta: float, area: str | None = None) -> list:
    """El área grande, el área chica, el punto penal y la media luna frente a la línea de meta `meta`. `area` es lo que pide el
    guion: «media_luna» la resalta en amarillo; «sin_punto» pinta la cancha de 1891 a 1902: ni punto, ni área, ni media luna,
    solo una raya de lado a lado a 12 yardas de la portería, y se pateaba desde cualquier parte de ella."""
    if area == "sin_punto":
        y = meta - 12 * YARDA
        return [_linea((-70, y), (70, y))]
    piezas = []
    for hondo in (5.5 * METRO, 16.5 * METRO):         # el área chica y el área grande
        medio = ANCHO / 2 + hondo
        piezas.append(_linea((centro_x - medio, meta - hondo), (centro_x + medio, meta - hondo)))
        piezas += [_linea((centro_x + sx * medio, meta - hondo), (centro_x + sx * medio, meta)) for sx in (-1, 1)]
    penal = (centro_x, meta - 11.0 * METRO)
    piezas.append(punto_penal(*penal))
    abre = math.acos(5.5 / 9.15)                      # la media luna: lo que queda fuera del área de un círculo de 9.15 m
    luna = _arco(penal, 9.15 * METRO, -math.pi / 2 - abre, -math.pi / 2 + abre, 0.5 if area == "media_luna" else 0.24)
    if area == "media_luna":
        luna.data.materials.clear()
        luna.data.materials.append(E.material("lab_cal_amarilla", (1.0, 0.62, 0.02), 0.8, emision=0.25))
    return piezas + [luna]


def punto_penal(x: float, y: float):
    bpy.ops.mesh.primitive_circle_add(radius=0.11 * METRO, vertices=24, fill_type="NGON", location=(x, y, 0.007))
    punto = S._pon(bpy.context.object, "punto_penal", E.material("lab_cal", (0.88, 0.9, 0.88), 0.9))
    punto["sin_choque"] = 1
    return punto


def porteria_lejos(con_red: bool = True, centro_x: float = 2.0, sede: str | None = None, gol: tuple | None = None,
                   area: str | None = None) -> list:
    """La portería detrás de quien habla del gol: completa y a su medida, lejos, sobre su línea de meta, con el área grande,
    el área chica, el punto penal y la media luna. De cerca medía más que el cuadro (se veía un poste y el travesaño le
    pasaba por detrás de la cabeza), estaba parada sobre la raya de media cancha con el círculo central delante y no tenía
    áreas (lista del 28 dic: L53, L55, 131, 138 y 255). El pasto se alarga y la tribuna se va detrás de la portería, a su
    tamaño de lejos. Con `gol` (cuadros, fps), además cae el gol del que habla (`gol_al_fondo`). Regresa las líneas que la
    cámara debe librar: (punta, punta, nombre, clase)."""
    info = porteria(centro_x, Y_META, con_red, sede)
    for o in info["piezas"]:
        o["a_cuadro"], o["sin_tapar"] = "marco", 1    # la cámara la ve entera en todo el plano, y el número no la tapa
    if gol and con_red:
        gol_al_fondo(info, centro_x, *gol)
    _linea((-70, Y_META), (70, Y_META))               # la línea de meta
    rayas_del_area(centro_x, Y_META, area)
    piso, telon = _piso(), _telon()
    if piso is not None:                              # pasto hasta la tribuna y detrás de la cámara
        piso.scale, piso.location = (130, 130, 1), (0.0, 20.0, 0.0)
    if telon is not None:                             # la misma tribuna, más lejos y a su tamaño de lejos
        k = (Y_TRIBUNA + 12.0) / (telon.location.y + 12.0)
        telon.location = (telon.location.x * k, Y_TRIBUNA, telon.location.z * k)
        telon.scale = (telon.scale.x * k, telon.scale.y * k, 1)
        telon.visible_shadow = False
    for o in bpy.data.objects:                        # la pared invisible que detiene lo que rueda
        if o.type == "MESH" and o.hide_render and abs(o.location.y - 9.0) < 0.01 and abs(o.scale.x - 60.0) < 0.01:
            o.location.y = Y_TRIBUNA + 0.4
    r = 0.06 * METRO
    lineas = [(Vector((centro_x - ANCHO / 2, Y_META, ALTO + r)), Vector((centro_x + ANCHO / 2, Y_META, ALTO + r)), "el travesaño", "cruza")]
    lineas += [(Vector((centro_x + sx * (ANCHO / 2 + r), Y_META, 0)), Vector((centro_x + sx * (ANCHO / 2 + r), Y_META, ALTO)), "un poste", "eje")
               for sx in (-1, 1)]
    return lineas


# ---------------------------------------------------------------- tomas

TOMAS: list = []            # [(cosas, primer cuadro, último)]: lo que solo se ve en su toma


def solo_en(cosas, f0: int, f1: int) -> None:
    """`cosas` (objetos o personajes) solo se ven del cuadro `f0` al `f1`. Se aplica al final, con los actores ya puestos."""
    TOMAS.append((list(cosas), f0, f1))


def tomas_de(cosa) -> list | None:
    """[(primer cuadro, último)] de las tomas en que `cosa` (un objeto o un personaje) se ve, como las anotó `solo_en`; None
    si no tiene ninguna: sale siempre."""
    return [(f0, f1) for cosas, f0, f1 in TOMAS if any(c is cosa for c in cosas)] or None


def aplicar_tomas(frames: int, con_actores: bool) -> None:
    """Prende y apaga cada cosa en su toma, y en el cambio de toma no hay barrido (el corte es limpio)."""
    ventanas: dict = {}
    for cosas, f0, f1 in TOMAS:
        for c in cosas:
            if isinstance(c, P.Personaje):
                act = getattr(c, "actor", None) if con_actores else None
                objs = act.mallas + getattr(act, "puesto", []) if act else [o for o in c.raiz.children_recursive if o.type == "MESH"]
            else:
                objs = [c, *c.children_recursive]
            for o in objs:
                ventanas.setdefault(o.name, (o, []))[1].append((f0, f1))
    for o, vs in ventanas.values():
        if o.hide_render and not o.get("toma"):
            continue                                  # lo que ya iba escondido (el pelo que no toca, la malla del muñeco)
        o["toma"] = 1
        cambios = {1: not any(a <= 1 <= b for a, b in vs)}
        for a, b in vs:
            cambios[max(1, a)] = False
            if b < frames and not any(x <= b + 1 <= y for x, y in vs):
                cambios[b + 1] = True
        for f, oculto in sorted(cambios.items()):
            o.hide_render = oculto
            o.keyframe_insert("hide_render", frame=f)


def cortes(cuadros: list, frames: int) -> None:
    """Sin barrido de movimiento en el último cuadro de una toma y el primero de la siguiente."""
    r = bpy.context.scene.render
    normal = r.motion_blur_shutter
    claves = {1: normal}
    for c in cuadros:                                  # c = primer cuadro de la toma nueva
        claves.update({c - 2: normal, c - 1: 0.01, c: 0.01, c + 1: normal})
    for f, v in sorted(claves.items()):
        if 1 <= f <= frames:
            r.motion_blur_shutter = v
            r.keyframe_insert("motion_blur_shutter", frame=f)


def camara(cam, tomas: list) -> None:
    """La cámara de cada toma: (f0, f1, dónde empieza, dónde acaba, qué mira al empezar, qué mira al acabar, lente)."""
    mira = bpy.data.objects["mira"]
    foco = bpy.data.objects["foco"]
    for o in (cam, mira, foco):
        o.animation_data_clear()
    for f0, f1, p0, p1, m0, m1, lente in tomas:
        for f, p_, m in ((f0, p0, m0), (f1, p1, m1)):
            cam.location, mira.location, foco.location = p_, m, m
            cam.data.lens = lente
            for o in (cam, mira, foco):
                o.keyframe_insert("location", frame=f)
            cam.data.keyframe_insert("lens", frame=f)
    for o in (cam, mira, foco):
        for c in E.curvas(o):
            for k in c.keyframe_points:
                k.interpolation, k.easing = "SINE", "EASE_IN_OUT"


# ---------------------------------------------------------------- el tiro

BALON_A = Vector((-0.1, -1.1, R_BALON))      # el balón en la toma del cobro
RUMBO = Vector((0.8, -0.6, 0.0))             # hacia dónde corre y patea
ESQUINA = Vector((-1.25, 0.95, 0.0))


def _esquina(frames: int) -> list:
    """La esquina de la cancha: las dos líneas, el cuarto de círculo, el banderín y las vallas de atrás."""
    g, t = Vector((0.953, -0.303, 0)), Vector((-0.303, -0.953, 0))          # línea de meta y línea de banda
    c = ESQUINA
    fin_g, fin_t = c + g * 16, c + t * 16
    cosas = [_linea(c.xy, fin_g.xy), _linea(c.xy, fin_t.xy)]
    a1, a0 = math.atan2(g.y, g.x), math.atan2(t.y, t.x)
    cosas.append(_arco(c, 1.0 * METRO, a0, a1))
    return cosas + banderin(c, frames)


_SIN_DECIR = {"abre_l": 8.0, "abre_r": 8.0, "codo_l": 10.0, "codo_r": 10.0}      # lo que personaje3d pone si la pose no lo dice


def _espera(p, f0: int, f1: int, fps: int, mira: float, lugar: tuple, arranca: dict | None = None) -> None:
    """Detrás del balón (`lugar`), de pie. Si la espera da tiempo, levanta el brazo (la seña de quien va a cobrar) y lo
    baja sin prisa (`lab3d.sena`). Al final va pasando de estar de pie a la primera pose de su carrera (`arranca`: los
    ángulos de esa pose y dónde va la cadera, "pos"; `lab3d.arranque`): la carrera de producción empieza ya en plena
    zancada. Los brazos van sueltos: cuelgan del hombro de quien lo actúa, como en la carrera que sigue."""
    x, y = lugar
    espera = (f1 + 1 - f0) / fps
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        alto = lab3d.sena(t, espera)
        b = math.sin(2 * math.pi * 0.7 * t)
        pos = Vector((x, y, p.alto_cadera - 0.01 * p.s))
        pose = dict(inclina=2 + 2 * b * 0.5, cabeza=4 - 8 * alto, cabeza_gira=-18 * alto, brazo_l=6 + 162 * alto, abre_l=10, codo_l=12,
                    brazo_r=5 - 3 * b, codo_r=16, pierna_l=3, pierna_r=-3, rodilla_l=5, rodilla_r=5)
        k = lab3d.arranque(t, espera) if arranca else 0.0
        if k > 0:
            hacia = {n: v for n, v in arranca.items() if n != "pos"}
            pose = {n: pose.get(n, _SIN_DECIR.get(n, 0.0)) + (hacia.get(n, _SIN_DECIR.get(n, 0.0)) - pose.get(n, _SIN_DECIR.get(n, 0.0))) * k
                    for n in {*pose, *hacia}}
            pos = pos.lerp(arranca["pos"], k)
        p.pose(f, pos=pos, mira=mira, suelto_l=True, suelto_r=True, **pose)


def _portero(p, f0: int, f1: int, vuela: int, fps: int) -> None:
    """En su línea, listo; ve venir el balón, salta estirado hacia él, no llega, cae y voltea a ver la red."""
    s = p.s
    x0, y0 = p.raiz.location.x, p.raiz.location.y
    t_v = (vuela - f0) / fps
    aire = piernas_lab3d.AIRE                         # segundos en el aire
    claves = [(0.0, dict(brazo_l=26, brazo_r=26, abre_l=-48, abre_r=-48, codo_l=62, codo_r=62, inclina=14, cabeza=-8, ladea=0, gira=-14, cabeza_gira=-26)),
              (t_v - 0.34, dict(brazo_l=28, brazo_r=28, abre_l=-52, abre_r=-52, codo_l=55, codo_r=55, inclina=16, cabeza=-14, ladea=0, gira=-8, cabeza_gira=-20)),
              (t_v - 0.08, dict(brazo_l=-20, brazo_r=-20, abre_l=-30, abre_r=-30, codo_l=30, codo_r=30, inclina=22, cabeza=-22, ladea=4, gira=0, cabeza_gira=-8)),
              (t_v + 0.24, dict(brazo_l=172, brazo_r=164, abre_l=26, abre_r=-4, codo_l=4, codo_r=10, inclina=-4, cabeza=-24, ladea=17, gira=10, cabeza_gira=12)),
              (t_v + 0.42, dict(brazo_l=165, brazo_r=140, abre_l=30, abre_r=6, codo_l=10, codo_r=24, inclina=0, cabeza=-10, ladea=14, gira=16, cabeza_gira=34)),
              (t_v + 0.85, dict(brazo_l=30, brazo_r=24, abre_l=-42, abre_r=-36, codo_l=40, codo_r=40, inclina=16, cabeza=0, ladea=4, gira=34, cabeza_gira=52)),
              (t_v + 1.5, dict(brazo_l=10, brazo_r=8, abre_l=-26, abre_r=-26, codo_l=26, codo_r=26, inclina=10, cabeza=12, ladea=0, gira=30, cabeza_gira=46))]
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps - t_v
        ataja = piernas_lab3d.atajada(t, t_v, s, p.muslo_l, p.pierna_l, T.G, aire)      # la cadera y las piernas: sin cortes y con los pies en el piso
        a = dict(P._entre(claves, t + t_v))
        for lado in "lr":
            a.update({f"pierna_{lado}": ataja[lado]["pierna"], f"rodilla_{lado}": ataja[lado]["rodilla"],
                      f"tobillo_{lado}": ataja[lado]["tobillo"], f"abrep_{lado}": -ataja[lado]["abre"]})
        pos = Vector((x0 + ataja["corre"], y0, p.base.z + p.alto_cadera + ataja["alto"]))
        p.pose(f, pos=pos, mira=0.0, suelto_l=True, suelto_r=True, **a)     # sus brazos no van a ningún punto


def _vuelo_a_gol(o, info: dict, f0: int, linea: int, fin, fps: int, frames: int) -> None:
    """Del costado (de donde se cobró) a la red del segundo palo: sale hacia el campo, dobla de regreso con el efecto y
    entra. El último tramo y la red los hace escena3d.gol_en_red."""
    ini = Vector((-10.5, info["y_linea"] - 0.4, 2.2)) if info.get("esquina", True) else Vector((-3.0, -9.0, 1.2))
    fin = Vector(fin)
    # cruza la meta casi derecho hacia la red: si entraba de lado se salía por el costado de la portería
    medio = Vector((fin.x - 0.7, info["y_linea"] - 5.8, 0)) if info.get("esquina", True) else Vector((fin.x - 0.5, info["y_linea"] - 7, 0))
    dur = (linea - f0) / fps
    vz = (fin.z - ini.z + 0.5 * T.G * dur * dur) / dur

    def punto(f):
        k = (f - f0) / (linea - f0)
        t = k * dur
        xy = ini * (1 - k) ** 2 + medio * 2 * k * (1 - k) + fin * k * k
        return Vector((xy.x, xy.y, ini.z + vz * t - 0.5 * T.G * t * t))
    ultimo = linea - max(3, int(0.12 * fps))
    for f in range(f0, ultimo + 1):
        o.location = punto(f)
        o.rotation_euler = (0.3, 0, (f - ultimo) * 0.55)
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
    if info["red"] is None:                           # no hay quién lo detenga: pasa, bota atrás y se va rodando
        pos, v = punto(ultimo), (punto(ultimo) - punto(ultimo - 1)) * fps
        for f in range(ultimo + 1, frames + 1):
            pos, v = pos + v / fps, v - Vector((0, 0, T.G / fps))
            if pos.z < R_BALON:
                pos.z, v = R_BALON, Vector((v.x * 0.75, v.y * 0.75, abs(v.z) * 0.5 if abs(v.z) > 1.2 else 0.0))
            o.location = pos
            o.rotation_euler = (0.3, 0, (f - ultimo) * 0.55)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
        return
    E.gol_en_red(o, info, tuple(punto(ultimo)), tuple(fin), ultimo, (linea - ultimo) / fps, fps, frames, R_BALON)
    info["red"].modifiers["gancho"].falloff_radius = 2.6


def gol_al_fondo(info: dict, centro_x: float, frames: int, fps: int) -> None:
    """El gol del que habla la voz, en la portería del fondo: el centro desde la izquierda, el remate de cabeza y la red que lo
    recibe (`lab3d.CENTRO_Y_REMATE`); quien lo mete llega caminando y festeja. Antes solo se veía la portería vacía (225)."""
    sale, remata, entra = (Vector((centro_x + x, Y_META + y, z)) for x, y, z in lab3d.CENTRO_Y_REMATE)
    f0, golpe = 1 + int(0.15 * fps), 1 + int(1.35 * fps)
    b, _ = E.balon("futbol", tuple(sale), R_BALON, nombre="balon_gol")
    for f in range(1, golpe + 1):
        k = max(0, f - f0)
        b.location = T.balistica(tuple(sale), tuple(remata), k / fps, (golpe - f0) / fps)
        b.rotation_euler = (0.2 * k, 0.1 * k, 0)
        b.keyframe_insert("location", frame=f)
        b.keyframe_insert("rotation_euler", frame=f)
    E.gol_en_red(b, info, tuple(remata), tuple(entra), golpe, 0.34, fps, frames, R_BALON)
    pies, desde = Vector((remata.x + 0.1, remata.y - 0.75, 0.0)), Vector((remata.x - 0.9, remata.y - 3.6, 0.0))
    d = pies - desde
    p = P.Personaje("rematador", tuple(desde), 2.05, mira=math.atan2(d.y, d.x) + math.pi / 2, **P.prota())
    p.de_fondo = True
    p.dedos_actor, p.cara_actor = {"l": "relajada", "r": "relajada"}, "feliz"
    P.correr(p, 1, golpe, fps, desde, pies)
    if golpe < frames:
        P.festejar(p, golpe + 1, frames, fps, p.mira0, 0.8)


def volar(bola, f0: int, toca: int, f1: int, fps: int, v0: Vector) -> None:
    """Quieto en el pasto hasta que lo patean (`toca`) y de ahí en parábola, girando."""
    ini, rot = bola.location.copy(), bola.rotation_euler.copy()
    for f in [f0, *range(toca, f1 + 1)]:
        t = max(0.0, (f - toca) / fps)
        bola.location = ini + v0 * t - Vector((0, 0, 0.5 * T.G * t * t))
        bola.location.z = max(ini.z, bola.location.z)
        bola.rotation_euler = (rot.x - 14 * t, rot.y, rot.z + 9 * t)
        bola.keyframe_insert("location", frame=f)
        bola.keyframe_insert("rotation_euler", frame=f)


def tiro(plan: dict, frames: int, fps: int, presenta) -> dict:
    """El tiro como en una transmisión: (si hay tiempo) con el balón en las manos, el cobro, el balón que entra a una
    portería de tamaño real con su portero, y el festejo de quien lo metió. `presenta(p, f0, f1)` hace la primera toma."""
    TOMAS.clear()
    m = {k: int(round(v * fps)) + 1 for k, v in lab3d.momentos(plan, frames / fps).items()}
    esquina, gol = plan.get("desde") == "esquina", "gol" in m
    s, d = 2.2, RUMBO
    saque, cobro = m.get("saque", 1), m.get("gol", frames + 1) - 1
    salida = BALON_A - d * 3.25
    p = P.Personaje("prota", (salida.x, salida.y, 0), s, mira=math.atan2(d.x, -d.y), **P.prota())
    p.cara_actor, p.caras = "amable", [(1, "amable")]
    p.gestos = [(saque, cobro, {"l": "relajada", "r": "relajada"})]
    tomas, cortes_ = [], []
    if saque > 1:                                     # 1) lo tiene en las manos
        presenta(p, 1, saque - 1)
        c = Vector((-0.75, 0.1, 3.05))
        tomas.append((1, saque - 1, c + Vector((-0.5, -5.4, 0.25)), c + Vector((0.15, -4.7, 0.05)), c, c, 38))
        cortes_.append(saque)
    p.raiz.location = Vector((salida.x, salida.y, p.alto_cadera))
    arranca = m["contacto"] - int(1.0 * fps)          # personaje3d.patear: el pie llega al balón un segundo después
    toca = P.patear(p, arranca, fps, (salida.x, salida.y, 0), tuple(BALON_A), 0.0, R_BALON)
    if arranca > saque + 2:                           # la espera, ya con la carrera puesta: termina en su primera pose
        bpy.context.scene.frame_set(arranca)
        primera = {**P._pose_actual(p), "pos": p.raiz.location.copy()}
        hacia = p.raiz.rotation_euler.z               # y espera viendo hacia donde corre (a donde planta el pie), no al balón
        _espera(p, saque, arranca - 1, fps, hacia, (salida.x, salida.y), primera)
    bola, _ = E.balon("futbol", tuple(BALON_A), R_BALON)
    bola.rotation_euler = (0.3, 0.2, 0.5)
    v0 = d * (13.0 if esquina else 15.0) + Vector((0, 0, 7.5 if esquina else 5.0))
    volar(bola, saque, toca, min(cobro, toca + int(1.6 * fps)), fps, v0)
    lugar_a = _esquina(frames) if esquina else []
    if plan.get("area") == "sin_punto":               # 1891: se pateaba desde cualquier parte de una raya de lado a lado
        de_lado = Vector((-d.y, d.x, 0))
        lugar_a = [*lugar_a, _linea((BALON_A - de_lado * 40)[:2], (BALON_A + de_lado * 40)[:2])]
    elif plan.get("penal"):                           # el balón va sobre su punto
        lugar_a = [*lugar_a, punto_penal(BALON_A.x, BALON_A.y)]
    if plan.get("idx", 0) % 2 == 0 and saque > 1 or not esquina:
        mira0, mira1 = Vector((-1.15, 0, 2.05)), Vector((0.0, -0.3, 2.0))
        tomas.append((saque, cobro, Vector((-0.6, -7.2, 1.5)), Vector((0.3, -6.3, 1.2)), mira0, mira1, 32))
    else:                                             # bajita y del otro lado: no es la misma toma del principio
        mira0, mira1 = Vector((-1.3, 0, 2.0)), Vector((-0.1, -0.5, 1.8))
        tomas.append((saque, cobro, Vector((-3.0, -6.0, 0.8)), Vector((-1.7, -6.2, 0.75)), mira0, mira1, 32))
    final = m.get("festejo", frames + 1)
    solo_en([bola], saque, cobro)
    if gol:                                           # 3) la portería
        f_gol, linea = m["gol"], m["linea"]
        fin_gol = final - 1
        cortes_.append(f_gol)
        y = 4.4
        info = porteria(2.75 - ANCHO / 2, y, plan.get("porteria") != "sin_red")
        info["esquina"] = esquina
        cal = _linea((-16, y), (16, y))
        fin = (1.9, y, ALTO - 0.8)
        b2, _ = E.balon("futbol", (0, 0, 5), R_BALON, nombre="balon_gol")
        _vuelo_a_gol(b2, info, f_gol, linea, fin, fps, frames)
        q = P.Personaje("portero", (-1.2, y - 0.55, 0), s * 1.03, mira=0.0, **P.otro(1))
        q.cara_actor, q.dedos_actor, q.guantes = "asombro", {"l": "relajada", "r": "relajada"}, True
        _portero(q, f_gol, fin_gol, linea - int(0.3 * fps), fps)
        solo_en([*info["piezas"], cal, b2, q], f_gol, fin_gol)
        x = 0.25 if plan.get("idx", 0) % 2 == 0 else 0.9
        tomas.append((f_gol, fin_gol, Vector((x, -7.6, 2.5)), Vector((x + 0.35, -5.6, 2.8)), Vector((-0.1, y, 3.3)), Vector((0.55, y, 3.5)), 30))
    solo_en([p, *lugar_a], 1, cobro)
    termina = toca + int(0.82 * fps)
    if "festejo" in m:                                # 4) quien lo metió, festejando junto al banderín
        cortes_.append(final)
        P.festejar(p, max(termina, final - int(0.25 * fps)), frames, fps, 0.0, 1.0, estilo="puno")
        solo_en([p, *lugar_a], final, frames)
        c = Vector((p.base.x, p.base.y, 3.0))
        tomas.append((final, frames, c + Vector((0.9, -6.2, -0.9)), c + Vector((0.2, -5.0, -0.6)), c + Vector((0, 0, 0.25)), c + Vector((0, 0, 0.35)), 34))
        p.caras.append((final, "risa"))
        p.gestos.append((final, frames, {"l": "puno", "r": "puno"}))
    elif termina < cobro:
        P.parado(p, termina + 1, cobro, fps, mira=0.35)
    cortes(cortes_, frames)
    return {"tomas": tomas, "ancho": 2.4, "toma": 4, "mira_z": 2.4, "puntos": []}
