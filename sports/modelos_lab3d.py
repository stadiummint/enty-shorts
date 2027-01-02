"""Más modelos y lugares del laboratorio 3D (ver sports/lab3d.py): el perro salchicha, la garrocha de bambú y su foso, el
cinturón de campeón, los guantes de béisbol y la playa. Los usa sports/escena_lab3d.py; la producción no lo carga.

Cada modelo recibe `pos` (su centro) y `alto`, igual que los de sports/sets_lab3d.py.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from sports import sets_lab3d as S

OBJETOS = {"perro_salchicha", "garrocha", "cinturon", "guante_beisbol", "guante_ambidiestro", "canasta_duraznos"}
MEDIO = {"cinturon": 0.27}                                       # del centro a la base, en partes de `alto`
CHICO = {"perro_salchicha": 0.9, "garrocha": 1.95, "cinturon": 0.92, "guante_beisbol": 1.25, "guante_ambidiestro": 1.2, "canasta_duraznos": 1.35}
GRANDE = {"perro_salchicha": 1.35, "garrocha": 3.4, "cinturon": 1.42, "guante_beisbol": 2.3, "guante_ambidiestro": 2.3, "canasta_duraznos": 2.2}


# ---------------------------------------------------------------- piezas

def _bola(centro, radios):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=20, location=centro)
    o = bpy.context.object
    o.scale = radios if hasattr(radios, "__len__") else (radios,) * 3
    return o


def _miembro(a, b, r0: float, r1: float) -> list:
    """Cadena de bolas de `a` a `b` que adelgaza de r0 a r1: al fundirse queda una pata, un cuello o un dedo."""
    a, b = Vector(a), Vector(b)
    n = max(2, int((b - a).length / (0.35 * min(r0, r1))) + 1)
    return [_bola(a.lerp(b, k / (n - 1)), r0 + (r1 - r0) * k / (n - 1)) for k in range(n)]


def _piel(bolas: list, h: float, mat, vueltas: int = 8):
    """Funde las bolas en una sola piel lisa, sin costuras."""
    o = S._juntar(bolas, "piel", (0, 0, 0))
    m = o.modifiers.new("piel", "REMESH")
    m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", 0.012 * h, True
    s = o.modifiers.new("suave", "SMOOTH")
    s.factor, s.iterations = 0.6, vueltas
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    o.select_set(False)
    o.data.materials.clear()
    o.data.materials.append(mat)
    return o


def _cuerda(puntos: list, radio: float, mat, cerrada: bool = False):
    """Cordón redondo que pasa por `puntos` (costuras, agujetas, la sonrisa)."""
    c = bpy.data.curves.new("cuerda", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", radio, 3
    sp = c.splines.new("POLY")
    sp.points.add(len(puntos) - 1)
    for q, p in zip(sp.points, puntos):
        q.co = (*p, 1)
    sp.use_cyclic_u = cerrada
    o = bpy.data.objects.new("cuerda", c)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    return o


# ---------------------------------------------------------------- el perro salchicha

CELESTE = (118, 196, 232)
RAYAS = ((250, 206, 60), (92, 184, 92), (244, 138, 46), (118, 196, 232))


def _pelaje() -> Path:
    """Vista de lado: cabeza, patas y cola azul claro y el cuerpo con rayas de colores, como lo cuenta la voz."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 1200, 600                                             # x de -1.2 a 1.2, z de -0.6 a 0.6
    im = Image.new("RGB", (w, h), CELESTE)
    d = ImageDraw.Draw(im)
    x0, paso, n = -0.56, 0.112, 9
    for k in range(n):
        a, b = ((x0 + paso * q + 1.2) * 500 for q in (k, k + 1))
        d.polygon([(a - 14, 150), (b - 14, 150), (b + 14, 430), (a + 14, 430)], fill=RAYAS[k % 4])
    destino = S.E.TEX / "perro_salchicha.png"
    im.filter(ImageFilter.GaussianBlur(1.2)).save(destino)
    return destino


def perro_salchicha(pos, alto: float, frames: int):
    """Perro salchicha de juguete: cuerpo largo, patas cortas, orejas caídas; mueve la cola. Mira a la izquierda del
    cuadro (donde está quien habla) y un poco a la cámara."""
    h = alto
    E = S.E
    q = lambda x, y, z: ((0.12 - x) * h, y * h, z * h)                   # noqa: E731  (se modela mirando a +x y se voltea)
    bolas = _miembro(q(-0.52, 0, -0.1), q(0.42, 0, -0.07), 0.165 * h, 0.2 * h)
    for x in (-0.5, 0.42):
        for y in (-0.105, 0.105):
            bolas += _miembro(q(x, y, -0.16), q(x, y, -0.42), 0.092 * h, 0.066 * h)
            bolas.append(_bola(q(x + 0.045, y, -0.447), (0.1 * h, 0.074 * h, 0.055 * h)))
    bolas += _miembro(q(0.48, 0, 0.0), q(0.68, 0, 0.26), 0.155 * h, 0.12 * h)
    bolas.append(_bola(q(0.72, 0, 0.33), (0.175 * h, 0.16 * h, 0.16 * h)))
    bolas += _miembro(q(0.8, 0, 0.29), q(1.05, 0, 0.245), 0.105 * h, 0.066 * h)
    pelo = E.material("lab_perro", rough=0.55, imagen=_pelaje())
    piel = _piel(bolas, h, pelo)
    uv = piel.data.uv_layers.new(name="lado")
    for lo in piel.data.loops:
        v = piel.data.vertices[lo.vertex_index].co
        uv.data[lo.index].uv = ((0.12 - v.x / h) / 2.4 + 0.5, v.z / h / 1.2 + 0.5)
    nt = pelo.node_tree
    mapa = nt.nodes.new("ShaderNodeUVMap")
    mapa.uv_map = "lado"
    nt.links.new(mapa.outputs["UV"], next(k for k in nt.nodes if k.type == "TEX_IMAGE").inputs["Vector"])
    negro, blanco = E.material("lab_perro_n", (0.01, 0.01, 0.014), 0.18), E.material("lab_perro_b", (0.9, 0.9, 0.9), 0.25)
    oreja, brillo = E.material("lab_perro_o", (0.035, 0.2, 0.42), 0.6), E.material("lab_perro_g", (1, 1, 1), 0.2, emision=3.0)
    partes = [piel, S._pon(_bola(q(1.105, 0, 0.275), (0.045 * h, 0.05 * h, 0.038 * h)), "nariz", negro)]
    for sy in (-1, 1):
        partes.append(S._pon(_bola(q(0.815, sy * 0.105, 0.4), (0.05 * h, 0.05 * h, 0.06 * h)), "ojo", blanco))
        partes.append(S._pon(_bola(q(0.842, sy * 0.123, 0.4), (0.032 * h, 0.036 * h, 0.042 * h)), "pupila", negro))
        partes.append(S._pon(_bola(q(0.862, sy * 0.14, 0.418), 0.011 * h), "brillo", brillo))
        e = _bola(q(0.64, sy * 0.168, 0.25), (0.095 * h, 0.034 * h, 0.19 * h))
        e.rotation_euler = (math.radians(sy * 9), math.radians(-10), 0)
        partes.append(S._pon(e, "oreja", oreja))
        partes.append(_cuerda([q(1.075 - 0.2 * k / 8, sy * (0.052 + 0.048 * k / 8), 0.212 - 0.03 * math.sin(math.pi * k / 8 * 0.9) + 0.022 * k / 8)
                               for k in range(9)], 0.0065 * h, negro))
    o = S._juntar(partes, "perro_salchicha", pos)
    cola = _piel(_miembro((0, 0, 0), (0.2 * h, 0, 0.3 * h), 0.052 * h, 0.022 * h), h,
                 E.material("lab_perro_c", tuple((c / 255) ** 2.2 for c in CELESTE), 0.55), 4)
    cola.name, cola["sin_choque"] = "cola_perro", 1
    cola.parent = o
    cola.location = (0.75 * h, 0, -0.03 * h)
    for f in range(1, frames + 1, 3):
        cola.rotation_euler = (math.radians(24) * math.sin(2 * math.pi * 2.1 * f / 30), 0, 0)
        cola.keyframe_insert("rotation_euler", frame=f)
    o.rotation_euler = (0, 0, math.radians(42))
    return o


# ---------------------------------------------------------------- la garrocha

def garrocha(pos, alto: float):
    """Garrocha de bambú parada en su base: los nudos, la cinta de donde se agarra y la caña un poco vencida."""
    h = alto
    E = S.E
    cana, nudo = E.material("lab_bambu", (0.6, 0.36, 0.07), 0.42), E.material("lab_bambu_n", (0.2, 0.09, 0.015), 0.6)
    cinta, base = E.material("lab_cinta", (0.02, 0.35, 0.32), 0.7), E.material("lab_base_g", (0.02, 0.035, 0.09), 0.35)
    r = 0.024 * h

    def eje(u):                                                  # u de 0 (abajo) a 1 (arriba)
        return Vector(((0.04 * math.sin(math.pi * u) - 0.02) * h, 0, (u - 0.5) * h))
    partes = [S.caja("base_g", (-0.02 * h, 0, -0.475 * h), (0.34 * h, 0.26 * h, 0.05 * h), base, 0.012 * h),
              _cuerda([eje(k / 40) for k in range(41)], r, cana)]
    for k in range(1, 9):
        u = k / 9 + 0.02
        d = (eje(u + 0.01) - eje(u - 0.01)).normalized()
        partes.append(S.tubo("nudo", eje(u) - d * 0.007 * h, eje(u) + d * 0.007 * h, r * 1.2, nudo))
    partes.append(_cuerda([eje(0.64 + 0.2 * k / 10) for k in range(11)], r * 1.1, cinta))
    partes.append(S.tubo("punta", eje(0.985), eje(1.0), r * 1.05, base))
    return S._juntar(partes, "garrocha", pos)


def foso_garrocha() -> None:
    """Al fondo, donde se salta: los dos postes, la varilla y el colchón. Dice «salto con garrocha» de un vistazo."""
    E = S.E
    y, z = 4.6, 5.0
    lona, orilla = E.material("lab_colchon", (0.02, 0.12, 0.5), 0.6), E.material("lab_colchon_o", (0.9, 0.55, 0.03), 0.6)
    acero, vara = E.material("lab_poste_g", (0.8, 0.82, 0.86), 0.35), E.material("lab_varilla", (0.95, 0.75, 0.03), 0.4)
    S.caja("colchon", (0, y + 1.6, 0.55), (6.4, 2.6, 1.1), lona, 0.16)
    S.caja("colchon_f", (0, y + 0.29, 0.95), (6.2, 0.05, 0.16), orilla, 0.02)
    for sx in (-1, 1):
        S.tubo("poste_g", (sx * 2.75, y, 0), (sx * 2.75, y, z + 0.9), 0.075, acero)
        S.caja("pie_g", (sx * 2.75, y, 0.08), (0.8, 0.8, 0.16), acero, 0.04)
        S.caja("soporte", (sx * 2.62, y - 0.08, z - 0.07), (0.3, 0.1, 0.07), acero, 0.01)
    a, b = Vector((-2.7, y - 0.12, z)), Vector((2.7, y - 0.12, z))
    for k in range(9):                                           # a rayas, para que se vea contra la tribuna
        S.tubo("varilla", a.lerp(b, k / 9), a.lerp(b, (k + 1) / 9), 0.05, vara if k % 2 == 0 else acero)


# ---------------------------------------------------------------- el cinturón

def cinturon(pos, alto: float):
    """Cinturón de campeón cerrado, parado de frente: piel roja con costuras y la hebilla de plata con su centro dorado."""
    h = alto
    E = S.E
    piel, hilo = E.material("lab_cinto", (0.5, 0.01, 0.015), 0.42), E.material("lab_cinto_h", (0.9, 0.62, 0.22), 0.6)
    plata, oro = E.material("lab_hebilla", (0.78, 0.79, 0.82), 0.2, 1.0), E.material("lab_hebilla_o", (1.0, 0.6, 0.1), 0.25, 1.0)
    a, b, alza = 0.72 * h, 0.5 * h, 0.165 * h
    n = 96
    vuelta = [(a * math.cos(2 * math.pi * k / n), b * math.sin(2 * math.pi * k / n)) for k in range(n)]
    m = bpy.data.meshes.new("cinto")
    filas = (-1.0, -0.6, 0.0, 0.6, 1.0)
    m.from_pydata([(x, y, alza * q) for q in filas for x, y in vuelta], [],
                  [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(filas) - 1) for k in range(n)])
    tira = bpy.data.objects.new("cinto", m)
    bpy.context.collection.objects.link(tira)
    m.materials.append(piel)
    g = tira.modifiers.new("grueso", "SOLIDIFY")
    g.thickness, g.offset = 0.04 * h, 0
    v = tira.modifiers.new("bisel", "BEVEL")
    v.width, v.segments = 0.012 * h, 3
    partes = [tira]
    for z in (-0.74, 0.74):                                      # costura punteada, solo por fuera
        for k in range(0, n, 2):
            p0, p1 = (Vector((x * 1.0, y * 1.0, 0)) * (1 + 0.024 * h / Vector((x, y, 0)).length) for x, y in (vuelta[k], vuelta[k + 1]))
            partes.append(S.tubo("puntada", (p0.x, p0.y, z * alza), (p1.x, p1.y, z * alza), 0.0065 * h, hilo))
    de_frente = (math.radians(90), 0, 0)
    for radio, fondo, y, mat in ((0.27, 0.05, -0.53, plata), (0.17, 0.03, -0.565, oro)):
        bpy.ops.mesh.primitive_cylinder_add(radius=radio * h, depth=fondo * h, location=(0, y * h, 0), rotation=de_frente, vertices=72)
        o = S._pon(bpy.context.object, "hebilla", mat)
        o.scale = (1.3, 1, 1)
        bpy.ops.mesh.primitive_torus_add(major_radius=radio * 0.96 * h, minor_radius=0.02 * h, location=(0, (y - fondo / 2) * h, 0),
                                         rotation=de_frente, major_segments=72)
        t = S._pon(bpy.context.object, "hebilla_o", mat)
        t.scale = (1.3, 1, 1)
        partes += [o, t]
    for k in range(20):                                          # perlas de plata alrededor del centro
        ang = 2 * math.pi * k / 20
        partes.append(S._pon(_bola((0.285 * h * math.cos(ang), -0.56 * h, 0.22 * h * math.sin(ang)), 0.013 * h), "perla", plata))
    for ang in (-140, -118, -62, -40):                           # placas a los lados
        t = math.radians(ang)
        c = Vector((a * math.cos(t), b * math.sin(t), 0)) * 1.045
        normal = Vector((math.cos(t) / a, math.sin(t) / b, 0))
        partes.append(S.caja("placa", c, (0.13 * h, 0.03 * h, 0.2 * h), plata, 0.012 * h, rot=(0, 0, math.atan2(normal.y, normal.x) + math.pi / 2)))
    return S._juntar(partes, "cinturon", pos)


# ---------------------------------------------------------------- guantes de béisbol

def guante(pos, alto: float, dos_pulgares: bool = False):
    """Guante de béisbol de piel, con la palma a la cámara: dedos acolchados, red tejida y el hueco donde cae la pelota.
    `dos_pulgares`: el de seis dedos de quien lanza con las dos manos, con un pulgar y su red a cada lado."""
    h = alto
    E = S.E
    cuero, oscuro = E.material("lab_cuero", (0.4, 0.13, 0.03), 0.42), E.material("lab_cuero_o", (0.13, 0.035, 0.01), 0.55)
    cordon = E.material("lab_cordon_g", (0.75, 0.5, 0.24), 0.6)
    q = lambda x, y, z: (x * h, y * h, z * h)                     # noqa: E731
    partes = []
    palma = [_bola(q(0, 0, -0.17), (0.325 * h, 0.15 * h, 0.3 * h)), _bola(q(0, -0.03, -0.33), (0.27 * h, 0.15 * h, 0.15 * h))]
    piel = _piel(palma, h, cuero, 10)
    for v in piel.data.vertices:                                 # el hueco de la palma
        d = math.hypot(v.co.x / (0.23 * h), (v.co.z + 0.1 * h) / (0.22 * h))
        if v.co.y < 0 and d < 1:
            v.co.y += 0.12 * h * (1 - d * d) ** 1.5
    partes.append(piel)
    for x, z in ((-0.27, 0.28), (-0.092, 0.375), (0.092, 0.375), (0.27, 0.28)):          # cada dedo por su lado: se ven las divisiones
        partes.append(_piel(_miembro(q(x * 0.93, 0.03, 0.08), q(x * 1.06, -0.05, z), 0.106 * h, 0.103 * h), h, cuero, 5))
        partes.append(_cuerda([q(x * (0.95 + 0.13 * k / 8), -0.107 - 0.047 * k / 8, 0.06 + (z - 0.06) * k / 8) for k in range(9)], 0.006 * h, oscuro))
    for lado in ((-1, 1) if dos_pulgares else (-1,)):
        partes.append(_piel(_miembro(q(lado * 0.27, -0.01, -0.24), q(lado * 0.49, -0.06, 0.1), 0.12 * h, 0.1 * h), h, cuero, 5))
        for k in range(4):                                       # la red: tiras acostadas y dos cruzadas
            z = -0.02 + 0.075 * k
            partes.append(_cuerda([q(lado * (0.45 + 0.012 * k), -0.1, z - 0.01), q(lado * 0.38, -0.115, z + 0.01), q(lado * 0.3, -0.11, z + 0.03)], 0.024 * h, oscuro))
        for x in (0.35, 0.41):
            partes.append(_cuerda([q(lado * x, -0.135, -0.05), q(lado * (x + 0.006), -0.14, 0.25)], 0.01 * h, oscuro))
    partes.append(_cuerda([q(0.265 * math.cos(a), -0.105 - 0.045 * math.sin(a), -0.16 - 0.2 * math.sin(a))
                           for a in (math.pi * (0.08 + 0.84 * k / 24) for k in range(25))], 0.008 * h, cordon))       # la costura de la palma
    for x, a in ((-0.09, 1), (0.09, -1)):                         # moños de cordón abajo
        partes.append(_cuerda([q(x, -0.16, -0.38), q(x + a * 0.03, -0.18, -0.43), q(x - a * 0.02, -0.17, -0.48)], 0.009 * h, cordon))
    o = S._juntar(partes, "guante", pos)
    if not dos_pulgares:                                         # con su pelota en el hueco (en el de dos pulgares taparía la forma)
        r = 0.135 * h
        b, _ = E.balon("beisbol", (pos[0], pos[1] - 0.12 * h, pos[2] - 0.1 * h), r, nombre="pelota_guante")
        b["sin_choque"] = 1
        bpy.context.view_layer.update()
        b.parent = o
        b.matrix_parent_inverse = o.matrix_world.inverted()
    return o


def textura_cuero(carpeta: Path) -> tuple[Path, Path]:
    """(color, relieve) del balón de cuero de antes de los años 60: seis caras de tres tiras cada una, la costura entre todas
    y el corte cerrado con agujetas. Liso y café parecía una pelota de chocolate (crítica del 26 dic, 115)."""
    import numpy as np
    from PIL import Image
    color, relieve = carpeta / "cuero_lab.png", carpeta / "cuero_lab_relieve.png"
    W, H = 2048, 1024
    lon = (np.arange(W, dtype="float32") + 0.5) / W * 2 * math.pi - math.pi
    lat = math.pi / 2 - (np.arange(H, dtype="float32") + 0.5) / H * math.pi
    la = lat[:, None]
    u = np.stack([np.cos(la) * np.cos(lon), np.cos(la) * np.sin(lon), np.broadcast_to(np.sin(la), (H, W))], -1)
    cara = np.abs(u).argmax(-1)
    m = np.take_along_axis(u, cara[..., None], -1)[..., 0]
    a1 = np.arctan(np.take_along_axis(u, ((cara + 1) % 3)[..., None], -1)[..., 0] / np.abs(m)) / (math.pi / 4)     # a lo ancho
    a2 = np.arctan(np.take_along_axis(u, ((cara + 2) % 3)[..., None], -1)[..., 0] / np.abs(m)) / (math.pi / 4)     # a lo largo
    entre = np.abs(np.abs(a1) - 1 / 3)
    borde = np.minimum(1 - np.abs(a1), 1 - np.abs(a2))
    lejos = np.minimum(entre, borde)
    tira = (cara * 2 + (m > 0)) * 3 + np.clip(np.floor((a1 + 1) * 1.5), 0, 2).astype(int)
    azar = np.random.default_rng(7)
    tono = azar.uniform(0.86, 1.1, 18).astype("float32")[tira]
    chico = Image.fromarray(azar.integers(0, 255, (128, 256), "uint8")).resize((W, H), Image.BICUBIC)
    tono = tono * (0.93 + 0.14 * np.asarray(chico, "float32") / 255)                                   # el cuero gastado
    costura = np.clip((lejos - 0.012) / 0.022, 0, 1)
    img = np.array((150, 84, 38), "float32") * tono[..., None]
    img = img * costura[..., None] + np.array((48, 25, 12), "float32") * (1 - costura[..., None])
    alto = 1 - np.exp(-(lejos / 0.05) ** 2)
    for frente in (cara == 1) & (m < 0), (cara == 0) & (m > 0):                                       # las agujetas, en dos caras
        ojal = (np.abs(a1) < 0.012) & (np.abs(a2) < 0.5)
        cruza = (np.abs(a1) < 0.13) & (np.abs((a2 * 7) % 1 - 0.5) < 0.17) & (np.abs(a2) < 0.5)
        img[frente & ojal] = (40, 20, 10)
        img[frente & cruza] = (222, 196, 150)
        alto = np.where(frente & cruza, 1.3, alto)
    Image.fromarray(np.clip(img, 0, 255).astype("uint8")).save(color)
    Image.fromarray(np.clip(alto / 1.3 * 255, 0, 255).astype("uint8")).save(relieve)
    return color, relieve


def cuero(E):
    """El material del balón de cuero, con la costura hundida."""
    m = bpy.data.materials.get("lab_cuero")
    if m:
        return m
    color, relieve = textura_cuero(E.TEX)
    m = E.material("lab_cuero", rough=0.62, imagen=color)
    nt = m.node_tree
    tex, b = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeBump")
    tex.image = bpy.data.images.load(str(relieve))
    tex.image.colorspace_settings.name = "Non-Color"
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.7, 0.03
    nt.links.new(tex.outputs["Color"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def anemometro(E, x: float, y: float, alto: float, frames: int, fps: int) -> None:
    """El aparato que mide el viento junto a la pista: tripié, caja con su pantalla y tres copas que giran con el aire."""
    metal, negro = E.material("lab_ane_metal", (0.62, 0.64, 0.68), 0.35, 0.7), E.material("lab_ane_negro", (0.02, 0.022, 0.03), 0.5)
    rojo = E.material("lab_ane_copa", (0.85, 0.06, 0.04), 0.4)

    def tubo(a: Vector, b: Vector, r: float, mat):
        d = b - a
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(a + b) / 2, vertices=24)
        o = bpy.context.object
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        o.data.materials.append(mat)
        o["sin_choque"] = 1
        for p in o.data.polygons:
            p.use_smooth = len(p.vertices) == 4
        o.name = "anemometro"
        return o
    nudo = Vector((x, y, alto * 0.46))
    for k in range(3):
        g = math.radians(30 + 120 * k)
        tubo(nudo, Vector((x + 0.62 * math.cos(g), y + 0.62 * math.sin(g), 0.03)), 0.04, negro)
    eje = Vector((x, y, alto - 0.12))
    tubo(nudo - Vector((0, 0, 0.12)), eje, 0.045, metal)
    S.caja("anemometro_caja", (x, y - 0.06, alto * 0.56), (0.62, 0.22, 0.42), negro, 0.05)["sin_choque"] = 1
    S.caja("anemometro_luz", (x, y - 0.175, alto * 0.57), (0.48, 0.02, 0.24), E.material("lab_ane_luz", (0.1, 0.75, 0.35), 0.4, emision=1.6), 0.02)["sin_choque"] = 1
    bpy.ops.object.empty_add(location=eje)
    rotor = bpy.context.object
    piezas = [tubo(eje - Vector((0, 0, 0.09)), eje + Vector((0, 0, 0.12)), 0.09, metal)]
    for k in range(3):
        g = math.radians(120 * k)
        fuera, lado = Vector((math.cos(g), math.sin(g), 0)), Vector((-math.sin(g), math.cos(g), 0))
        piezas.append(tubo(eje, eje + fuera * 0.36, 0.025, metal))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, location=(0, 0, 0), segments=32, ring_count=16)
        c = bpy.context.object                                       # media esfera hueca: la copa
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(c.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.005], context="VERTS")
        bm.to_mesh(c.data)
        bm.free()
        c.modifiers.new("grueso", "SOLIDIFY").thickness = 0.025
        c.rotation_euler = lado.to_track_quat("Z", "Y").to_euler()
        c.location = eje + fuera * 0.4
        c.data.materials.append(rojo)
        c.name = "anemometro_copa"
        c["sin_choque"] = 1
        for p in c.data.polygons:
            p.use_smooth = True
        piezas.append(c)
    bpy.context.view_layer.update()
    for q in piezas:
        q.parent, q.matrix_parent_inverse = rotor, rotor.matrix_world.inverted()
    for f in range(1, frames + 1):                                  # ráfagas: gira más rápido y más lento
        t = (f - 1) / fps
        rotor.rotation_euler.z = -(5.5 * t + 1.1 * math.sin(1.3 * t))
        rotor.keyframe_insert("rotation_euler", frame=f)


# ---------------------------------------------------------------- la canasta de duraznos y el parque

def _tejido(r0: float, r1: float, z0: float, z1: float, varas: int, vueltas: int, h: float, mat_a, mat_b) -> list:
    """La pared de una cesta tejida: tiras paradas y cintas que pasan una vez por fuera y otra por dentro de cada tira."""
    partes = []
    for k in range(varas):
        a = 2 * math.pi * k / varas
        d = Vector((math.cos(a), math.sin(a), 0))
        lado = Vector((-d.y, d.x, 0))
        ancho = 0.62 * math.pi * (r0 + r1) / varas
        verts = [tuple(d * (r + e) + lado * q * ancho / 2 * (r / r1) + Vector((0, 0, z))) for r, z in ((r0, z0), (r1, z1)) for q in (-1, 1) for e in (-0.008 * h, 0.008 * h)]
        m = bpy.data.meshes.new("vara")
        m.from_pydata(verts, [], [(0, 2, 6, 4), (1, 5, 7, 3), (0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6)])
        o = bpy.data.objects.new("vara", m)
        bpy.context.collection.objects.link(o)
        partes.append(S._pon(o, "vara", mat_a))
    n, paso = varas * 6, (z1 - z0) / vueltas
    for j in range(vueltas):
        zc, medio, verts, caras = z0 + paso * (j + 0.5), 0.41 * paso, [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            r = r0 + (r1 - r0) * (zc - z0) / (z1 - z0) + 0.017 * h * math.cos(a * varas / 2 + math.pi * j)
            for e, dz in ((-0.006 * h, -medio), (0.008 * h, -0.8 * medio), (0.008 * h, 0.8 * medio), (-0.006 * h, medio)):
                verts.append(((r + e) * math.cos(a), (r + e) * math.sin(a), zc + dz))
        for i in range(n):
            b, c = 4 * i, 4 * ((i + 1) % n)
            caras += [(b + q, c + q, c + (q + 1) % 4, b + (q + 1) % 4) for q in range(4)]
        m = bpy.data.meshes.new("cinta")
        m.from_pydata(verts, [], caras)
        o = bpy.data.objects.new("cinta", m)
        bpy.context.collection.objects.link(o)
        partes.append(S._pon(o, "cinta", mat_b))
    return partes


def _aro(r: float, z: float, alto: float, grueso: float, mat):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=1.0, location=(0, 0, 0), major_segments=64, minor_segments=12)
    o = S._pon(bpy.context.object, "aro_cesta", mat)
    for v in o.data.vertices:                                    # aplanado: una cinta de madera, no una llanta
        d = Vector((v.co.x, v.co.y, 0)).normalized()
        dentro = Vector((v.co.x, v.co.y, 0)).length - r
        v.co = d * (r + dentro * grueso) + Vector((0, 0, v.co.z * alto))
    o.location.z = z
    return o


def canasta_duraznos(pos, alto: float):
    """La cesta de 1891: tiras de madera tejidas, sus aros, su fondo y los duraznos asomando. Con la fruta se sabe qué
    canasta es; vacía parecía una maceta y con aro y red era la de hoy, que es justo lo que la voz dice que no había."""
    h = alto
    claro, oscuro, aro = (E_mat(n, c) for n, c in (("lab_cesta_a", (0.50, 0.27, 0.10)), ("lab_cesta_b", (0.68, 0.42, 0.17)), ("lab_cesta_c", (0.36, 0.17, 0.055))))
    r0, r1, z0, z1 = 0.30 * h, 0.44 * h, -0.49 * h, 0.17 * h
    partes = _tejido(r0, r1, z0, z1, 22, 7, h, claro, oscuro)
    partes += [_aro(r0 + 0.02 * h, z0 + 0.03 * h, 0.032 * h, 0.022 * h, aro), _aro(r1 + 0.012 * h, z1, 0.045 * h, 0.03 * h, aro)]
    bpy.ops.mesh.primitive_cylinder_add(radius=r0, depth=0.02 * h, location=(0, 0, z0 + 0.012 * h), vertices=48)
    partes.append(S._pon(bpy.context.object, "fondo_cesta", claro))
    durazno, hoja, rabo = S.E.material("lab_durazno", rough=0.62, imagen=_piel_durazno()), E_mat("lab_hoja", (0.05, 0.22, 0.03)), E_mat("lab_rabo", (0.12, 0.06, 0.02))
    rnd, r = random.Random(5), 0.135 * h
    sitios = [(0.28 * h * math.cos(a), 0.28 * h * math.sin(a), z1 - 0.01 * h) for a in (2 * math.pi * (k + 0.25) / 7 for k in range(7))]
    sitios += [(0.145 * h * math.cos(a), 0.145 * h * math.sin(a), z1 + 0.13 * h) for a in (2 * math.pi * k / 3 - 0.5 * math.pi for k in range(3))] + [(0, 0, z1 - 0.05 * h)]
    for k, q in enumerate(sitios):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=20)
        o = S._pon(bpy.context.object, "durazno", durazno)
        for v in o.data.vertices:                                # el surco de un lado y el hoyito del rabo
            surco = math.exp(-(math.atan2(v.co.y, v.co.x) + math.pi / 2) ** 2 / 0.035)
            v.co *= 1 - 0.075 * surco * (1 - abs(v.co.z) ** 6)
            v.co.z -= 0.22 * math.exp(-((v.co.x ** 2 + v.co.y ** 2) / 0.05)) * (1 if v.co.z > 0 else 0)
            v.co *= r
        o.location = q
        o.rotation_euler = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(-0.7, 0.7))
        partes.append(o)
        if k in (1, 5, 7, 8):
            giro = o.rotation_euler.to_matrix()
            punta = Vector(q) + giro @ Vector((0, 0, 0.80 * r))
            partes.append(S.tubo("rabo", punta, punta + giro @ Vector((0.03 * r, 0, 0.34 * r)), 0.05 * r, rabo))
            hj = _bola((0, 0, 0), (0.62 * r, 0.25 * r, 0.035 * r))
            hj.location = punta + giro @ Vector((0.52 * r, 0, 0.24 * r))
            hj.rotation_euler = (giro @ Matrix.Rotation(-0.35, 3, "Y")).to_euler()
            partes.append(S._pon(hj, "hoja", hoja))
    o = S._juntar(partes, "canasta_duraznos", pos)
    return o


def E_mat(nombre: str, color: tuple, rough: float = 0.65):
    return S.E.material(nombre, color, rough)


def _piel_durazno() -> Path:
    """Amarillo que se va a rojo de un lado, con su pelusa."""
    import numpy as np
    from PIL import Image
    w, h = 512, 256
    x, y = np.meshgrid(np.arange(w) / w, np.arange(h) / h)
    chico = np.random.default_rng(3).integers(0, 255, (16, 32), "uint8")
    ruido = np.asarray(Image.fromarray(chico).resize((w, h), Image.BICUBIC), "float32") / 255
    k = np.clip(0.42 + 0.6 * np.cos(2 * math.pi * (x - 0.95)) + 0.6 * (ruido - 0.5), 0, 1)[..., None]
    img = np.array((250, 200, 118.0)) * (1 - k) + np.array((232, 128, 84.0)) * k
    destino = S.E.TEX / "durazno.png"
    Image.fromarray(img.astype("uint8")).save(destino)
    return destino


def perro(frames: int, fps: int, h: float, sitio, rumbo: float, olfatea: bool, meta=None):
    """Perro blanco con manchas negras, como el del 2D, de `h` unidades del piso al lomo, parado en `sitio` y mirando hacia
    `rumbo` (radianes; 0 = a la derecha del cuadro). Con `olfatea` baja el hocico, lo mueve sobre el piso y a ratos alza la
    cara; si no, brinca de gusto. Regresa (raíz, cabeza)."""
    E = S.E
    pelo, negro = E.material("lab_can", rough=0.7, imagen=_manchas()), E.material("lab_can_n", (0.012, 0.012, 0.016), 0.45)
    nariz, blanco = E.material("lab_can_z", (0.008, 0.008, 0.01), 0.15), E.material("lab_can_b", (0.85, 0.84, 0.8), 0.7)
    rojo, brillo = E.material("lab_can_r", (0.62, 0.03, 0.03), 0.45), E.material("lab_can_g", (1, 1, 1), 0.2, emision=3.0)
    raiz = bpy.data.objects.new("perro_raiz", None)
    bpy.context.collection.objects.link(raiz)
    raiz.location, raiz.rotation_euler = (*sitio, 0), (0, 0, rumbo)
    v = lambda x, y, z: Vector((x * h, y * h, z * h))                    # noqa: E731
    # tronco: pecho hondo, vientre recogido y grupa
    bolas = _miembro(v(-0.50, 0, 0.80), v(0.02, 0, 0.77), 0.19 * h, 0.195 * h) + _miembro(v(0.02, 0, 0.77), v(0.38, 0, 0.76), 0.195 * h, 0.235 * h)
    if not olfatea:                                              # si baja la cabeza, ese arranque del cuello quedaba como joroba
        bolas += _miembro(v(0.44, 0, 0.84), v(0.60, 0, 0.98), 0.185 * h, 0.15 * h)
    for y in (-0.115, 0.115):
        bolas += _miembro(v(0.38, y, 0.68), v(0.36, y, 0.36), 0.115 * h, 0.07 * h) + _miembro(v(0.36, y, 0.36), v(0.38, y, 0.08), 0.066 * h, 0.056 * h)
        bolas.append(_bola(v(0.425, y, 0.052), (0.098 * h, 0.07 * h, 0.052 * h)))
        bolas += _miembro(v(-0.50, y, 0.74), v(-0.44, y, 0.46), 0.155 * h, 0.085 * h) + _miembro(v(-0.44, y, 0.46), v(-0.60, y, 0.30), 0.078 * h, 0.055 * h)
        bolas += _miembro(v(-0.60, y, 0.30), v(-0.54, y, 0.07), 0.055 * h, 0.053 * h)
        bolas.append(_bola(v(-0.495, y, 0.052), (0.098 * h, 0.07 * h, 0.052 * h)))
    cuerpo = _piel(bolas, h, pelo)
    uv = cuerpo.data.uv_layers.new(name="lado")
    for lo in cuerpo.data.loops:
        c = cuerpo.data.vertices[lo.vertex_index].co
        uv.data[lo.index].uv = (c.x / h / 1.6 + 0.5, c.z / h / 1.6 + 0.02 + (0.0 if c.y < 0 else 0.03))
    nt = pelo.node_tree
    mapa = nt.nodes.new("ShaderNodeUVMap")
    mapa.uv_map = "lado"
    nt.links.new(mapa.outputs["UV"], next(k for k in nt.nodes if k.type == "TEX_IMAGE").inputs["Vector"])
    cuerpo.name, cuerpo.parent = "perro_cuerpo", raiz
    # cuello y cabeza, con el giro en la base del cuello
    cuello = bpy.data.objects.new("perro_cuello", None)
    bpy.context.collection.objects.link(cuello)
    cuello.parent, cuello.location = raiz, v(0.53, 0, 0.93)
    cb = _piel(_miembro(v(-0.13, 0, -0.17) if olfatea else v(-0.03, 0, -0.03), v(0.17, 0, 0.27), 0.155 * h, 0.125 * h) + [_bola(v(0.21, 0, 0.35), (0.175 * h, 0.155 * h, 0.15 * h))]
               + _miembro(v(0.30, 0, 0.31), v(0.47, 0, 0.275), 0.092 * h, 0.07 * h), h, blanco)
    partes = [cb, S._pon(_bola(v(0.535, 0, 0.30), (0.038 * h, 0.044 * h, 0.034 * h)), "nariz", nariz)]
    for sy in (-1, 1):
        partes.append(S._pon(_bola(v(0.325, sy * 0.103, 0.405), (0.028 * h, 0.026 * h, 0.034 * h)), "ojo", nariz))
        partes.append(S._pon(_bola(v(0.345, sy * 0.122, 0.418), 0.008 * h), "brillo", brillo))
        e = _bola(v(0.135, sy * 0.155, 0.34), (0.085 * h, 0.03 * h, 0.165 * h))
        e.rotation_euler = (math.radians(sy * 14), math.radians(14), 0)
        partes.append(S._pon(e, "oreja", negro))
        partes.append(_cuerda([v(0.52 - 0.2 * k / 8, sy * (0.03 + 0.055 * k / 8), 0.243 - 0.016 * math.sin(math.pi * k / 8) + 0.018 * k / 8) for k in range(9)], 0.006 * h, negro))
    partes.append(S._pon(_bola(v(0.225, -0.075, 0.415), (0.105 * h, 0.088 * h, 0.092 * h)), "mancha", negro))      # la mancha del ojo
    cabeza = S._juntar(partes, "perro_cabeza", (0, 0, 0))
    cabeza.parent = cuello
    bpy.ops.mesh.primitive_torus_add(major_radius=0.158 * h, minor_radius=0.022 * h, location=v(0.02, 0, 0.05), rotation=(0, math.radians(34), 0))
    collar = S._pon(bpy.context.object, "perro_collar", rojo)
    collar.parent = cuello
    cola = _piel(_miembro((0, 0, 0), v(-0.20, 0, 0.17), 0.058 * h, 0.044 * h) + _miembro(v(-0.20, 0, 0.17), v(-0.25, 0, 0.40), 0.044 * h, 0.02 * h), h, blanco, 4)
    cola.name, cola.parent, cola.location = "perro_cola", raiz, v(-0.64, 0, 0.88)
    for o in (cuerpo, cabeza, collar, cola):
        o["sin_choque"] = 1
    for f in range(1, frames + 1, 2):
        t = (f - 1) / fps
        cola.rotation_euler = (math.radians(30) * math.sin(2 * math.pi * 2.3 * t), 0, 0)
        cola.keyframe_insert("rotation_euler", frame=f)
        if olfatea:                                              # baja, husmea de lado a lado y a media escena alza la cara
            alza = _sube(t, 0.52 * frames / fps, 1.5)
            baja = 98 * (1 - alza) + 6 * alza + 2.6 * math.sin(2 * math.pi * 3.1 * t) * (1 - alza)
            lado = 9 * math.sin(2 * math.pi * 0.42 * t) * (1 - alza) - 34 * alza
            cuello.rotation_euler = (0, math.radians(baja), math.radians(lado))
            cuello.location = v(0.53, 0, 0.93).lerp(v(0.60, 0, 0.60), (baja - 6) / 92)      # estira el cuello hacia el pasto
            cuello.keyframe_insert("location", frame=f)
            raiz.location.z = 0.0
        else:
            salto = abs(math.sin(2 * math.pi * 0.95 * t))
            raiz.location.z = 0.26 * h * salto
            cuello.rotation_euler = (0, math.radians(-8 - 10 * salto), math.radians(-24 + 6 * math.sin(2.1 * t)))
        cuello.keyframe_insert("rotation_euler", frame=f)
        raiz.keyframe_insert("location", frame=f)
    return raiz, cabeza


def _sube(t: float, desde: float, dura: float) -> float:
    """0 → 1 → 0: alza la cara en `desde`, la sostiene `dura` segundos y la vuelve a bajar."""
    a, b = (max(0.0, min(1.0, x)) for x in ((t - desde) / 0.4, (t - desde - dura) / 0.45))
    return a * a * (3 - 2 * a) - b * b * (3 - 2 * b)


def _manchas() -> Path:
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("RGB", (800, 800), (238, 235, 226))
    d = ImageDraw.Draw(im)
    for x, y, a, b in ((300, 330, 120, 78), (215, 395, 70, 60), (560, 350, 62, 48), (420, 300, 44, 30)):       # sobre el lomo
        d.ellipse((x - a, y - b, x + a, y + b), fill=(34, 32, 40))
    destino = S.E.TEX / "perro_manchas.png"
    im.filter(ImageFilter.GaussianBlur(5)).save(destino)
    return destino


def picnic(x: float, y: float, ancho: float) -> None:
    """El mantel de cuadros en el pasto con su canasta de fruta."""
    from PIL import Image, ImageDraw
    n, c = 10, 64
    im = Image.new("RGB", (n * c, n * c), (244, 240, 232))
    d = ImageDraw.Draw(im, "RGBA")
    for k in range(0, n, 2):
        d.rectangle((k * c, 0, (k + 1) * c - 1, n * c), fill=(204, 42, 46, 130))
        d.rectangle((0, k * c, n * c, (k + 1) * c - 1), fill=(204, 42, 46, 130))
    img = S.E.TEX / "mantel.png"
    im.save(img)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=40, size=1, location=(x, y, 0.03), rotation=(0, 0, math.radians(14)))
    o = S._pon(bpy.context.object, "mantel", S.E.material("lab_mantel", rough=0.85, imagen=img))
    for q in o.data.vertices:                                    # tela sobre pasto: no queda plana
        q.co.z = 0.022 * (math.sin(9 * q.co.x + 1) * math.cos(8 * q.co.y) + 0.6 * math.sin(17 * q.co.x * q.co.y + 4 * q.co.y))
    for q in o.data.polygons:
        q.use_smooth = True
    o.scale = (ancho, 0.8 * ancho, 1)
    canasta_duraznos((x + 0.12 * ancho, y + 0.06 * ancho, 0.05 + 0.49 * 0.34 * ancho), 0.34 * ancho)


def objeto(nombre: str, pos, alto: float):
    if nombre == "perro_salchicha":
        return perro_salchicha(pos, alto, bpy.context.scene.frame_end)
    if nombre == "garrocha":
        return garrocha(pos, alto)
    if nombre == "cinturon":
        return cinturon(pos, alto)
    if nombre == "canasta_duraznos":
        return canasta_duraznos(pos, alto)
    return guante(pos, alto, nombre == "guante_ambidiestro")


# ---------------------------------------------------------------- la playa

def fondo_playa(piso: int):
    """Telón de playa: cielo con nubes, el mar hasta el horizonte, la espuma de la orilla, lomas y palmeras. Mismas medidas
    que escena_lab3d.fondo_lab (100 px = 1 unidad; el piso en la fila `piso`)."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 4400, 2244
    rnd = random.Random(4)
    horizonte, orilla = piso - 250, piso - 42
    col = Image.new("RGB", (1, H))
    for y in range(H):
        if y < horizonte:
            k = (y / horizonte) ** 1.4
            c = [a + (b - a) * k for a, b in zip((10, 66, 158), (120, 184, 226))]
        elif y < orilla:
            k = (y - horizonte) / (orilla - horizonte)
            c = [a + (b - a) * k for a, b in zip((6, 60, 118), (44, 164, 176))]
        else:
            c = (222, 186, 128)
        col.putpixel((0, y), tuple(int(v) for v in c))
    im = col.resize((W, H))
    nubes = Image.new("L", (W // 4, H // 4))
    n = ImageDraw.Draw(nubes)
    for _ in range(15):
        x, y, t = rnd.uniform(0, W / 4), rnd.uniform(130, horizonte / 4 - 40), rnd.uniform(14, 30)
        for k in range(7):
            dx, r = (k - 3) * t * 0.8, t * rnd.uniform(0.75, 1.0) * (1.15 - abs(k - 3) / 4)
            n.ellipse((x + dx - r, y - r * 0.8, x + dx + r, y + r * 0.5), fill=205)
    im.paste((255, 255, 255), (0, 0), nubes.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BICUBIC))
    d = ImageDraw.Draw(im)
    for n_, c in enumerate(((104, 150, 170), (62, 124, 116))):      # lomas que entran al mar por los lados
        for lado in (0, 1):
            pts = [(W * lado, horizonte + 2)]
            for k in range(41):
                x = k / 40 * (1000 - 260 * n_)
                pts.append((W * lado + (x if not lado else -x), horizonte - (150 - 40 * n_) * (1 - k / 40) ** 0.8 * (0.8 + 0.2 * math.sin(k * 0.7 + n_))))
            pts.append((pts[-1][0], horizonte + 2))
            d.polygon(pts, fill=c)
    for _ in range(420):                                            # brillos del agua: más largos cerca de la orilla
        y = horizonte + (orilla - horizonte) * rnd.random() ** 1.3
        k = (y - horizonte) / (orilla - horizonte)
        x, largo = rnd.uniform(0, W), 20 + 90 * k * rnd.random()
        d.line((x, y, x + largo, y), fill=tuple(int(v + (255 - v) * 0.4) for v in (60, 160, 190)), width=int(2 + 4 * k))
    for base, alto, c in ((-34, 15, (236, 250, 250)), (4, 20, (250, 254, 254))):               # espuma
        pts = [(x, orilla + base + 9 * math.sin(x / 130) + 5 * math.sin(x / 47)) for x in range(0, W + 20, 20)]
        d.line(pts, fill=c, width=alto)
    im = im.filter(ImageFilter.GaussianBlur(3))
    d = ImageDraw.Draw(im)
    for x, alto, incl in ((1290, 700, 70), (1690, 640, -60), (2790, 720, 80), (3150, 620, -70)):       # palmeras
        tronco = [(x + incl * (k / 20) ** 2, piso + 10 - alto * k / 20) for k in range(21)]
        for k in range(20):
            d.line((tronco[k], tronco[k + 1]), fill=(122 - 14 * (k % 2), 84 - 10 * (k % 2), 52), width=int(34 - 14 * k / 20))
        cx, cy = tronco[-1]
        for j in range(9):
            ang = math.radians(-200 + 27.5 * j)
            largo = 250 + 24 * (j % 3)
            hoja = [(cx + largo * u * math.cos(ang), cy + largo * u * math.sin(ang) * 0.75 + 190 * u * u) for u in (k / 12 for k in range(13))]
            verde = ((26, 104, 58), (38, 132, 66), (20, 88, 54))[j % 3]
            for u, (hx, hy) in enumerate(hoja):
                ancho = 62 * math.sin(math.pi * min(1, (u + 1) / 14)) + 6
                for s in (-1, 1):
                    d.line((hx, hy, hx + 26 * math.cos(ang) + s * 8, hy + ancho * 0.9), fill=verde, width=13)
            d.line(hoja, fill=tuple(int(v * 0.8) for v in verde), width=12)
    return im.filter(ImageFilter.GaussianBlur(3.5))


def arena(destino: Path, con_lineas: bool) -> Path:
    """Piso de arena: ondas del viento, huellas y, en voleibol, la cinta azul que marca la cancha."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 1536, 2416                                             # el piso mide 30 por 47 unidades
    r = np.random.default_rng(3)
    suma = np.zeros((h, w), dtype="float32")
    for celda, peso in ((220, 0.45), (60, 0.35), (14, 0.35), (2, 0.35)):
        chico = Image.fromarray((r.random((h // celda + 2, w // celda + 2)) * 255).astype("uint8"))
        suma += peso * (np.asarray(chico.resize((w, h), Image.BICUBIC), dtype="float32") / 255 - 0.5)
    y = np.arange(h, dtype="float32")[:, None]
    x = np.arange(w, dtype="float32")[None]
    suma += 0.16 * np.sin(y / 5.2 + 2.6 * np.sin(x / 90) + 7 * suma)
    base = np.array((224, 184, 122), dtype="float32")
    im = Image.fromarray((base * (1 + 0.2 * suma[..., None])).clip(0, 255).astype("uint8"))
    capa = Image.new("L", (w, h))
    d = ImageDraw.Draw(capa)
    rnd = random.Random(8)
    for _ in range(420):
        a, b = rnd.uniform(0, w), rnd.uniform(0, h)
        d.ellipse((a - 5, b - 8, a + 5, b + 8), fill=70)
    im.paste((150, 108, 62), (0, 0), capa.filter(ImageFilter.GaussianBlur(2.5)))
    if con_lineas:
        d = ImageDraw.Draw(im)
        px = w / 30
        y1 = h / 2 - 3.0 * px                                      # la línea del fondo, detrás de quien habla
        d.line((0, y1, w, y1), fill=(24, 70, 170), width=6)
    im.save(destino)
    return destino


def playa(con_red: bool) -> None:
    """Lo que está parado en la arena: la red de voleibol de lado a lado, una sombrilla y la luz del día."""
    E = S.E
    fondo = bpy.context.scene.world.node_tree.nodes["Background"]
    fondo.inputs[0].default_value, fondo.inputs[1].default_value = (0.5, 0.72, 1.0, 1), 0.75
    bpy.ops.object.light_add(type="SUN", location=(-6, -6, 12), rotation=(math.radians(38), math.radians(-32), 0))
    bpy.context.object.data.energy, bpy.context.object.data.angle = 2.2, math.radians(2)
    bpy.context.object.data.color = (1.0, 0.93, 0.8)
    if con_red:
        # la altura de la red femenil (2.24 m) junto a una persona; más atrás y un poco más baja, su orilla de abajo ya no cruza
        # la cabeza de quien señala (113, LINEA_EN_COYUNTURA)
        y, z0, z1, medio = 5.5, 3.1, 5.4, 5.2
        negro, blanco = E.material("lab_red_p", (0.03, 0.05, 0.09), 0.8), E.material("lab_red_b", (0.95, 0.72, 0.03), 0.6)
        paso = 0.23
        partes = [S.tubo("hilo", (-medio + paso * k, y, z0), (-medio + paso * k, y, z1), 0.013, negro) for k in range(int(2 * medio / paso) + 1)]
        partes += [S.tubo("hilo", (-medio, y, z0 + paso * k), (medio, y, z0 + paso * k), 0.013, negro) for k in range(1, int((z1 - z0) / paso))]
        S._juntar(partes, "red_playa", (0, 0, 0))["sin_choque"] = 1
        for z in (z0, z1):
            S.caja("banda_playa", (0, y, z), (2 * medio, 0.05, 0.17), blanco, 0.01)
        for sx in (-1, 1):
            S.tubo("poste_playa", (sx * (medio + 0.1), y, 0), (sx * (medio + 0.1), y, z1 + 0.15), 0.13, E.material("lab_poste_p", (0.02, 0.16, 0.42), 0.5))
    x, y, alto, r = 2.6, 6.3, 3.0, 1.7                               # la sombrilla, detrás de la red
    S.tubo("palo_s", (x, y, 0), (x + 0.25, y, alto + 0.1), 0.05, E.material("lab_palo_s", (0.9, 0.9, 0.9), 0.4))
    n, verts, caras = 8, [(0, 0, 0.75)], []
    for k in range(n * 4):
        a = 2 * math.pi * k / (n * 4)
        rr = r * (1 - 0.05 * math.sin(math.pi * (k % 4) / 4))
        verts += [(rr * 0.6 * math.cos(a), rr * 0.6 * math.sin(a), 0.52), (rr * math.cos(a), rr * math.sin(a), 0.0)]
    m = bpy.data.meshes.new("sombrilla")
    for k in range(n * 4):
        a, b = 1 + 2 * k, 1 + 2 * ((k + 1) % (n * 4))
        caras += [(0, a, b), (a, a + 1, b + 1, b)]
    m.from_pydata(verts, [], caras)
    m.materials.append(E.material("lab_sombrilla", (0.8, 0.05, 0.05), 0.7))
    m.materials.append(E.material("lab_sombrilla_b", (0.92, 0.9, 0.85), 0.7))
    for k, p in enumerate(m.polygons):
        p.material_index = (k // 2 // 4) % 2
    o = bpy.data.objects.new("sombrilla", m)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler, o["sin_choque"] = (x + 0.2, y, alto - 0.6), (math.radians(12), math.radians(6), 0), 1
