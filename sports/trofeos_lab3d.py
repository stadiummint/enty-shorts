"""Las copas y premios de verdad en el laboratorio 3D (ver sports/lab3d.py): la del Mundial, la Jules Rimet, la Jarra de
Clarete, la copa del hockey y la Bota de Oro, con la forma y las proporciones de las reales (las mismas referencias de sports/trofeos.py, que las
dibuja en 2D). Sin letreros ni marcas. También la bandera de mesa. Cada una es una sola pieza con su origen al centro.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from sports import lluvia_lab3d as Q
from sports import modelos_lab3d as M
from sports import sets_lab3d as S

OBJETOS = {"copa_mundial", "jules_rimet", "jarra_clarete", "copa_hockey", "bota_oro"}
CHICO = {"copa_mundial": 1.5, "jules_rimet": 1.5, "jarra_clarete": 1.6, "copa_hockey": 1.7, "bota_oro": 1.25}
GRANDE = {"copa_mundial": 3.0, "jules_rimet": 3.0, "jarra_clarete": 3.1, "copa_hockey": 3.0, "bota_oro": 2.5}
MANO = {"copa_mundial": (0.25, 1.15, 0.12), "jules_rimet": (0.26, 1.15, 0.27), "jarra_clarete": (0.33, 1.35, -0.05), "copa_hockey": (0.36, 1.45, 0.10)}      # (radio de las manos, alto, cuánto sube la pieza) al sostenerla


def _oro(claro: bool = False):
    return S.E.material("lab_oro_copa", (1.0, 0.56, 0.08), 0.24, 1.0) if not claro else S.E.material("lab_oro_mate", (0.95, 0.50, 0.07), 0.42, 1.0)


def _malla(nombre: str, verts: list, caras: list, mat):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(v) for v in verts], [], caras)
    me.materials.append(mat)
    o = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    for p in me.polygons:
        p.use_smooth = True
    return o


def torno(nombre: str, perfil: list, h: float, mat, forma=None, lados: int = 96, pasos: int = 5):
    """Pieza de torno: `perfil` va de abajo a arriba con (radio, altura) en partes de `h` (base en 0). Entre puntos la curva es
    suave; un punto repetido hace arista. `forma(giro, altura, radio)` regresa el radio ya labrado."""
    pts = []
    for i in range(len(perfil) - 1):
        p0, p1, p2, p3 = (Vector(perfil[max(0, min(len(perfil) - 1, j))]) for j in (i - 1, i, i + 1, i + 2))
        for k in range(pasos):
            t = k / pasos
            pts.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    pts.append(Vector(perfil[-1]))
    verts, caras = [], []
    for r, z in pts:
        for k in range(lados):
            a = 2 * math.pi * k / lados
            q = max(0.0005, forma(a, z, r) if forma else r)
            verts.append((q * h * math.cos(a), q * h * math.sin(a), (z - 0.5) * h))
    for i in range(len(pts) - 1):
        caras += [(i * lados + k, i * lados + (k + 1) % lados, (i + 1) * lados + (k + 1) % lados, (i + 1) * lados + k) for k in range(lados)]
    caras += [tuple(reversed(range(lados))), tuple(range((len(pts) - 1) * lados, len(pts) * lados))]
    return _malla(nombre, verts, caras, mat)


# ---------------------------------------------------------------- la copa del Mundial

CONTINENTES = (                                                  # (longitud, latitud), a grandes rasgos
    ((-165, 65), (-125, 72), (-80, 74), (-58, 52), (-75, 38), (-82, 26), (-98, 20), (-84, 9), (-106, 22), (-124, 40), (-135, 58)),
    ((-80, 8), (-60, 10), (-36, -6), (-42, -23), (-62, -40), (-70, -54), (-75, -40), (-71, -18), (-81, -4)),
    ((-16, 14), (-8, 34), (12, 36), (32, 31), (44, 12), (51, 11), (40, -6), (35, -24), (20, -35), (12, -16), (8, 4), (-8, 5)),
    ((-9, 38), (-2, 48), (8, 56), (6, 62), (25, 71), (60, 70), (100, 77), (140, 73), (178, 67), (142, 54), (130, 42), (121, 30),
     (108, 18), (100, 8), (92, 22), (78, 9), (68, 24), (56, 26), (44, 14), (35, 30), (28, 38), (14, 40)),
    ((114, -22), (131, -12), (143, -13), (153, -27), (146, -39), (130, -32), (115, -34)))


def _en_tierra(lon: float, lat: float) -> bool:
    for forma in CONTINENTES:
        dentro, n = False, len(forma)
        for i in range(n):
            (x0, y0), (x1, y1) = forma[i], forma[(i + 1) % n]
            if (y0 > lat) != (y1 > lat) and lon < (x1 - x0) * (lat - y0) / (y1 - y0) + x0:
                dentro = not dentro
        if dentro:
            return True
    return False


def copa_mundial(pos, h: float):
    """Dos figuras que suben en espiral desde la base y levantan la Tierra, con sus dos aros verdes de malaquita."""
    oro = _oro()

    def espiral(a, z, r):
        if z < 0.125:
            return r
        k = min(1.0, (z - 0.125) / 0.14)
        g = a - 5.2 * (z - 0.125)
        return r * (1 + k * (0.20 * math.cos(2 * g) + 0.055 * math.cos(6 * g + 0.8) + 0.022 * math.cos(16 * g)))
    cuerpo = torno("copa", [(0.178, 0.0), (0.178, 0.0), (0.180, 0.03), (0.176, 0.105), (0.170, 0.118), (0.128, 0.16), (0.104, 0.25), (0.094, 0.36),
                            (0.100, 0.46), (0.122, 0.56), (0.150, 0.64), (0.166, 0.71), (0.160, 0.745), (0.10, 0.76)], h, oro, espiral, 160, 8)
    verde = S.E.material("lab_malaquita", (0.01, 0.20, 0.085), 0.22)
    piezas = [cuerpo]
    for z in (0.034, 0.082):
        piezas.append(torno("aro_verde", [(0.176, z - 0.013), (0.1845, z - 0.0125), (0.1845, z + 0.0125), (0.176, z + 0.013)], h, verde, None, 96, 3))
    n, m, verts, caras = 180, 90, [], []                          # la Tierra, con los continentes en relieve
    for i in range(m + 1):
        lat = -90 + 180 * i / m
        for k in range(n):
            lon = -180 + 360 * k / n
            alto = sum(_en_tierra(lon + dx, lat + dy) for dx, dy in ((0, 0), (1.6, 0), (-1.6, 0), (0, 1.6), (0, -1.6))) / 5
            r = 0.168 * (1 + 0.035 * alto) * h
            a, b = math.radians(lon - 40), math.radians(lat)
            verts.append((r * math.cos(b) * math.cos(a), r * math.cos(b) * math.sin(a), 0.325 * h + r * math.sin(b)))
    caras = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(m) for k in range(n)]
    piezas.append(_malla("tierra", verts, caras, oro))
    for lado in (0, math.pi):                                    # los brazos en alto que la abrazan
        pts = []
        for k in range(25):
            t = k / 24
            a, z = lado + 0.25 + 1.7 * t, 0.62 + 0.27 * t                      # empiezan dentro del cuerpo y se funden con la Tierra
            r = max(0.150, math.sqrt(max(0.0, 0.168 ** 2 - (z - 0.825) ** 2))) - 0.020 + 0.026 * math.sin(math.pi * t) ** 0.6
            pts.append((r * h * math.cos(a), r * h * math.sin(a), (z - 0.5) * h))
        piezas.append(M._cuerda(pts, 0.019 * h, oro))
    return S._juntar(piezas, "copa_mundial", pos)


# ---------------------------------------------------------------- la Jules Rimet

def _pluma(base, punta, ancho: float, grueso: float, mat):
    """Una pluma: hoja alargada y plana de `base` a `punta`, con la punta redonda."""
    base, punta = Vector(base), Vector(punta)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=20, ring_count=12, location=(0, 0, 0))
    o = S._pon(bpy.context.object, "pluma", mat)
    largo = (punta - base).length
    z = (punta - base) / largo
    fuera = Vector((0, 1, 0))
    x = fuera.cross(z).normalized()
    y = z.cross(x)
    giro = Matrix((x, y, z)).transposed().to_4x4()
    o.data.transform(Matrix.Translation((base + punta) / 2) @ giro @ Matrix.Diagonal((ancho, grueso, largo / 2, 1)))
    return o


def jules_rimet(pos, h: float):
    """La victoria con las alas en alto que levanta un vaso de diez lados, en su base azul de lapislázuli con placas de oro."""
    oro, mate = _oro(), _oro(True)
    azul = S.E.material("lab_lapis", (0.012, 0.035, 0.22), 0.2)

    def ocho(a, z, r):
        g = (a + math.pi / 8) % (math.pi / 4) - math.pi / 8
        return r * math.cos(math.pi / 8) / math.cos(g)
    piezas = [torno("base", [(0.150, 0.0), (0.150, 0.0), (0.150, 0.035), (0.150, 0.035), (0.132, 0.05), (0.122, 0.055), (0.122, 0.055), (0.118, 0.225), (0.118, 0.225)], h, azul, ocho, 160, 4),
              torno("tapa", [(0.126, 0.222), (0.126, 0.222), (0.126, 0.238), (0.126, 0.238), (0.07, 0.25)], h, oro, ocho, 160, 3)]
    for k in range(8):                                            # las placas de oro, una en cada cara
        a = k * math.pi / 4
        r = 0.1205 * math.cos(math.pi / 8) * h
        piezas.append(S.caja("placa", (r * math.cos(a), r * math.sin(a), (0.140 - 0.5) * h), (0.010 * h, 0.064 * h, 0.105 * h), oro, 0.004 * h, rot=(0, 0, a)))

    def tunica(a, z, r):
        k = max(0.0, min(1.0, (0.52 - z) / 0.12))
        return r * (1 + k * 0.10 * math.cos(9 * a + 14 * z) + k * 0.03 * math.cos(17 * a)) * (1 - 0.18 * abs(math.sin(a)) * (1 - k))
    piezas.append(torno("tunica", [(0.088, 0.245), (0.080, 0.27), (0.064, 0.34), (0.054, 0.41), (0.046, 0.47), (0.042, 0.51), (0.052, 0.56), (0.056, 0.595), (0.044, 0.625),
                                   (0.018, 0.64), (0.016, 0.655)], h, oro, tunica, 144, 6))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.030 * h, segments=32, ring_count=20, location=(0, -0.004 * h, 0.178 * h))
    cabeza = S._pon(bpy.context.object, "cabeza", oro)
    cabeza.scale = (0.85, 0.95, 1.12)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.017 * h, segments=20, ring_count=12, location=(0, 0.026 * h, 0.186 * h))
    piezas += [cabeza, S._pon(bpy.context.object, "chongo", mate)]
    for lado in (-1, 1):
        # los brazos suben junto a la cabeza hasta el vaso
        piezas.append(M._cuerda([(lado * 0.050 * h, 0, 0.098 * h), (lado * 0.066 * h, -0.004 * h, 0.150 * h), (lado * 0.056 * h, -0.004 * h, 0.205 * h), (lado * 0.040 * h, 0, 0.245 * h)], 0.0125 * h, oro))
        # las alas: plumas en dos filas, de la espalda hacia arriba, cada vez más abiertas y más cortas
        for fila, (cuantas, largo, y, mat) in enumerate(((8, 0.44, 0.040, oro), (6, 0.27, 0.030, mate))):
            for k in range(cuantas):
                u = k / (cuantas - 1)
                a = math.radians(9 + 47 * u)
                l_ = largo * (1 - 0.52 * u ** 1.2)
                b = Vector((lado * (0.028 + 0.012 * u), y, 0.075 - 0.055 * u)) * h
                p = b + Vector((lado * math.sin(a) * l_, 0.006 * u - 0.03 * (1 - u), math.cos(a) * l_)) * h
                piezas.append(_pluma(b, p, 0.026 * h, 0.0075 * h, mat))

    def vaso(a, z, r):
        g = (a + math.pi / 10) % (math.pi / 5) - math.pi / 10
        return r * math.cos(math.pi / 10) / math.cos(g)
    piezas.append(torno("vaso", [(0.020, 0.728), (0.052, 0.738), (0.066, 0.76), (0.088, 0.85), (0.116, 0.955), (0.122, 0.985), (0.122, 0.985), (0.112, 0.985), (0.080, 0.85), (0.03, 0.80)], h, oro, vaso, 160, 6))
    return S._juntar(piezas, "jules_rimet", pos)


# ---------------------------------------------------------------- la Jarra de Clarete

def jarra_clarete(pos, h: float):
    """Jarra de plata alta y panzona, con pico, asa de voluta, franjas labradas y dos anillos anchos en la base."""
    plata = S.E.material("lab_plata", (0.80, 0.82, 0.86), 0.2, 1.0)
    labrada = S.E.material("lab_plata_l", (0.62, 0.64, 0.68), 0.38, 1.0)

    def cuerpo(a, z, r):
        for z0, z1 in ((0.355, 0.40), (0.505, 0.60), (0.665, 0.70)):               # las franjas: hojas repujadas
            if z0 < z < z1:
                r *= 1 + 0.020 * math.cos(20 * a + (40 * z if z1 - z0 > 0.06 else 0)) * math.sin(math.pi * (z - z0) / (z1 - z0))
        if z < 0.355 and z > 0.26:
            r *= 1 + 0.025 * abs(math.cos(8 * a))                                  # gajos de abajo
        if z > 0.86:                                                               # el pico, hacia la izquierda
            k = (z - 0.86) / 0.10
            r *= 1 + 1.25 * k * max(0.0, -math.cos(a)) ** 7
        return r
    piezas = [torno("jarra", [(0.055, 0.205), (0.095, 0.21), (0.098, 0.222), (0.055, 0.238), (0.040, 0.256), (0.062, 0.275), (0.112, 0.33), (0.142, 0.40), (0.158, 0.48), (0.166, 0.56), (0.162, 0.64),
                              (0.138, 0.695), (0.082, 0.735), (0.056, 0.765), (0.050, 0.81), (0.053, 0.86), (0.060, 0.92), (0.066, 0.95), (0.066, 0.95), (0.056, 0.95)], h, plata, cuerpo, 160, 7)]
    for z in (0.35, 0.405, 0.50, 0.605, 0.66, 0.705, 0.83):
        r = 0.0515 if z > 0.8 else {0.35: 0.127, 0.405: 0.144, 0.50: 0.1605, 0.605: 0.166, 0.66: 0.157, 0.705: 0.130}[z]
        piezas.append(torno("cordon", [(r - 0.004, z - 0.006), (r + 0.004, z), (r - 0.004, z + 0.006)], h, plata, None, 96, 4))
    # la tapa con su perilla
    piezas.append(torno("tapa", [(0.062, 0.948), (0.056, 0.962), (0.030, 0.975), (0.010, 0.98), (0.013, 0.99), (0.010, 0.998), (0.002, 1.0)], h, plata, None, 64, 5))
    asa = []                                                       # el asa: sale de la boca, hace la curva y baja a la panza
    for (x0, z0), (x1, z1), (x2, z2), (x3, z3) in (((0.055, 0.925), (0.13, 1.02), (0.235, 0.93), (0.205, 0.83)), ((0.205, 0.83), (0.185, 0.76), (0.215, 0.70), (0.145, 0.665))):
        for k in range(16):
            t, u = k / 15, 1 - k / 15
            asa.append(((u ** 3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x3) * h, 0, (u ** 3 * z0 + 3 * u * u * t * z1 + 3 * u * t * t * z2 + t ** 3 * z3 - 0.5) * h))
    piezas.append(M._cuerda(asa, 0.0125 * h, plata))
    piezas.append(M._cuerda([((0.205 + 0.03 * math.sin(t)) * h, 0, (0.80 + 0.03 * math.cos(t) - 0.5) * h) for t in (0.3 * k for k in range(14))], 0.008 * h, plata))
    for z0, z1, r in ((0.0, 0.105, 0.200), (0.105, 0.205, 0.162)):      # los anillos donde van los nombres de quien gana
        piezas.append(torno("anillo", [(r, z0), (r, z0), (r + 0.006, z0 + 0.008), (r - 0.002, z0 + 0.018), (r - 0.004, z1 - 0.016), (r + 0.002, z1 - 0.006), (r - 0.006, z1), (r - 0.006, z1), (0.05, z1)], h, plata, None, 128, 4))
        for k in range(12):                                         # placas lisas alrededor
            a = 2 * math.pi * k / 12
            q = (r - 0.001) * h
            piezas.append(S.caja("placa", (q * math.cos(a), q * math.sin(a), ((z0 + z1) / 2 - 0.5) * h), (0.006 * h, r * 0.40 * h, 0.05 * h), labrada, 0.002 * h, rot=(0, 0, a)))
    return S._juntar(piezas, "jarra_clarete", pos)


# ---------------------------------------------------------------- la copa del hockey

BARRIL = (0.030, 0.415)                  # de dónde a dónde van las cinco franjas anchas de abajo, en partes de `h`


def copa_hockey(pos, h: float):
    """La Copa Stanley: un tazón de plata sobre un cuello de anillos que se ensancha hasta el barril de cinco franjas, donde se
    graba a cada campeón. Los nombres son renglones de rayitas grabadas: se ve que hay algo escrito y no dice nada."""
    plata = S.E.material("lab_plata", (0.80, 0.82, 0.86), 0.2, 1.0)
    grabado = S.E.material("lab_plata_g", (0.30, 0.32, 0.36), 0.5, 1.0)
    z0, z1 = BARRIL
    alto = (z1 - z0) / 5
    piezas = [torno("pie", [(0.236, 0.0), (0.236, 0.0), (0.246, 0.006), (0.246, 0.022), (0.238, z0), (0.238, z0), (0.05, z0)], h, plata, None, 128, 4)]
    franjas = [(z0 + k * alto, z0 + (k + 1) * alto, 0.240) for k in range(5)]
    franjas += [(0.470, 0.535, 0.168), (0.535, 0.595, 0.154), (0.595, 0.650, 0.140), (0.650, 0.700, 0.126), (0.700, 0.742, 0.112)]        # el cuello
    for a, b, r in franjas:                                        # cada anillo, con su cordón arriba y abajo y su orilla hundida
        g = min(0.007, (b - a) * 0.14)
        piezas.append(torno("anillo", [(r - 0.012, a), (r - 0.012, a), (r + 0.003, a + 0.2 * g), (r + 0.003, a + g), (r - 0.002, a + 1.5 * g), (r - 0.002, a + 1.5 * g),
                                       (r - 0.002, b - 1.5 * g), (r - 0.002, b - 1.5 * g), (r + 0.003, b - g), (r + 0.003, b - 0.2 * g), (r - 0.012, b), (r - 0.012, b),
                                       (0.03, b)], h, plata, None, 128, 3))
    piezas.append(torno("hombro", [(0.236, z1 - 0.002), (0.236, z1 - 0.002), (0.232, z1 + 0.012), (0.205, z1 + 0.030), (0.176, z1 + 0.042), (0.166, 0.470), (0.166, 0.470), (0.05, 0.470)],
                        h, plata, None, 128, 5))
    # el tazón: la panza, el labio que se abre y el hueco de adentro
    piezas.append(torno("tazon", [(0.110, 0.740), (0.110, 0.740), (0.088, 0.752), (0.072, 0.764), (0.070, 0.774), (0.086, 0.788), (0.124, 0.812), (0.150, 0.848), (0.160, 0.890), (0.163, 0.940),
                                  (0.170, 0.980), (0.180, 0.996), (0.180, 1.0), (0.174, 1.0), (0.162, 0.980), (0.155, 0.940), (0.151, 0.892), (0.138, 0.852), (0.105, 0.822), (0.04, 0.806)],
                        h, plata, None, 128, 6))
    for z, r in ((0.774, 0.071), (0.893, 0.1605)):
        piezas.append(torno("cordon", [(r - 0.003, z - 0.006), (r + 0.004, z), (r - 0.003, z + 0.006)], h, plata, None, 96, 4))
    rnd, verts, caras = random.Random(1893), [], []
    for a, b, r in franjas:                                        # lo grabado: columnas de renglones que giran con la copa
        renglones = max(2, round((b - a) / 0.017))
        columnas = round(2 * math.pi * r / 0.115)
        for c in range(columnas):
            for k in range(renglones):
                z = a + (b - a) * (0.24 + 0.52 * (k / max(1, renglones - 1)))
                medio = 0.036 / r * rnd.uniform(0.62, 1.0)
                centro = 2 * math.pi * (c + 0.5) / columnas
                q, i0 = (r - 0.0012) * h, len(verts)
                for j in range(5):
                    g = centro + medio * (j / 2 - 1)
                    verts += [(q * math.cos(g), q * math.sin(g), (z + dz - 0.5) * h) for dz in (-0.0022, 0.0022)]
                caras += [(i0 + 2 * j, i0 + 2 * j + 2, i0 + 2 * j + 3, i0 + 2 * j + 1) for j in range(4)]
    piezas.append(_malla("grabado", verts, caras, grabado))
    return S._juntar(piezas, "copa_hockey", pos)


# ---------------------------------------------------------------- la Bota de Oro

def bota_oro(pos, h: float):
    """El zapato de futbol del laboratorio, de oro, con el talón en alto sobre su base negra."""
    oro, mate = _oro(), _oro(True)
    antes = set(bpy.data.objects)
    papa, _ = Q.zapato(0.86 * h, oro, mate, mate, mate, S.E.material("lab_oro_hondo", (0.30, 0.13, 0.01), 0.6, 1.0))
    papa.rotation_euler = (0, math.radians(26), math.radians(-14))
    papa.location = (-0.02 * h, 0, -0.06 * h)
    bpy.context.view_layer.update()
    partes = [o for o in bpy.data.objects if o not in antes and o.type in ("MESH", "CURVE")]
    for o in partes:
        m = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = m
    bpy.data.objects.remove(papa)
    negro = S.E.material("lab_base_negra", (0.012, 0.012, 0.016), 0.18)
    partes += [S.caja("base", (0, 0, -0.43 * h), (0.92 * h, 0.50 * h, 0.14 * h), negro, 0.018 * h),
               S.caja("placa", (0, -0.252 * h, -0.43 * h), (0.34 * h, 0.012 * h, 0.075 * h), oro, 0.004 * h),
               S.tubo("poste", (-0.10 * h, 0, -0.37 * h), (-0.06 * h, 0, -0.02 * h), 0.035 * h, oro),
               S.tubo("poste", (0.30 * h, -0.04 * h, -0.37 * h), (0.30 * h, -0.04 * h, -0.21 * h), 0.03 * h, oro)]
    return S._juntar(partes, "bota_oro", pos)


def objeto(nombre: str, pos, alto: float):
    return globals()[nombre](pos, alto)


# ---------------------------------------------------------------- la bandera de mesa

def bandera_mesa(pos, h: float, tela: str | None):
    """Bandera chica en su asta con base: lo que cabe en la columna de «¿te imaginas…?»."""
    metal, oro = S.E.material("lab_asta", (0.75, 0.77, 0.8), 0.3, 1.0), S.E.material("lab_oro_copa", (1.0, 0.56, 0.08), 0.24, 1.0)
    x = -0.40 * h
    asta = S._juntar([torno("pie", [(0.13, 0.0), (0.13, 0.0), (0.13, 0.025), (0.05, 0.045), (0.02, 0.06)], h, metal, None, 64, 4),
                      S.tubo("asta", (0, 0, -0.47 * h), (0, 0, 0.48 * h), 0.012 * h, metal),
                      torno("punta", [(0.004, 0.97), (0.024, 0.985), (0.004, 1.0)], h, oro, None, 32, 5)], "bandera_mesa", pos)
    asta.data.transform(Matrix.Translation((x, 0, 0)))
    ancho, alto = 0.86 * h, 0.86 * h * 0.62
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=20, size=1, location=(0, 0, 0))
    t = bpy.context.object
    t.name = "tela"
    t.data.transform(Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((ancho, alto, 1, 1)))
    t.data.materials.append(S.E.material("lab_tela_mesa", (0.9, 0.9, 0.9), 0.75, imagen=Path(tela) if tela else None))
    t.parent, t.location, t["sin_choque"], asta["sin_choque"] = asta, (x + ancho / 2 + 0.012 * h, 0, 0.46 * h - alto / 2), 1, 1
    for p in t.data.polygons:
        p.use_smooth = True
    g = t.vertex_groups.new(name="viento")
    for v in t.data.vertices:
        g.add([v.index], max(0.0, v.co.x / ancho + 0.5) ** 1.2, "REPLACE")
    w = t.modifiers.new("onda", "WAVE")
    w.use_normal, w.use_y, w.vertex_group = True, False, "viento"
    w.height, w.width, w.narrowness, w.speed, w.time_offset = 0.10 * h, 0.42 * h, 3.2 / h, 0.018 * h, -200
    return asta


# ---------------------------------------------------------------- el periódico y la imprenta

def periodico(pos, h: float, portada: str | None):
    """La primera plana, abierta de frente: el papel con su doblez a la mitad y un poco vencido."""
    ancho = h / 1.3
    n, m, verts, caras = 24, 32, [], []
    for i in range(m + 1):
        v = i / m - 0.5
        for k in range(n + 1):
            u = k / n - 0.5
            y = 0.05 * h * (2 * u) ** 2 - 0.02 * h * math.exp(-(v / 0.03) ** 2) - 0.014 * h * math.cos(3 * math.pi * u) * abs(v)
            verts.append((u * ancho, y, v * h))
    caras = [(i * (n + 1) + k, i * (n + 1) + k + 1, (i + 1) * (n + 1) + k + 1, (i + 1) * (n + 1) + k) for i in range(m) for k in range(n)]
    o = _malla("periodico", verts, caras, S.E.material("lab_portada", (0.85, 0.82, 0.72), 0.85, imagen=Path(portada) if portada else None))
    uv = o.data.uv_layers.new(name="UVMap")
    for lazo in o.data.loops:
        p = o.data.vertices[lazo.vertex_index].co
        uv.data[lazo.index].uv = (p.x / ancho + 0.5, p.z / h + 0.5)
    g = o.modifiers.new("grueso", "SOLIDIFY")
    g.thickness, g.offset = 0.012 * h, 1.0
    o.location = pos
    return o


def _engrane(x: float, y: float, z: float, r: float, dientes: int, mat, frames: int, fps: int, sentido: int) -> None:
    pts = []
    for k in range(dientes * 4):
        a = 2 * math.pi * k / (dientes * 4)
        q = r * (1.0 if k % 4 in (0, 1) else 0.86)
        pts.append((q * math.cos(a), q * math.sin(a)))
    o = S._placa("engrane", pts, 0.10, mat, 0.012)
    cubo = S.tubo("cubo", (0, -0.10, 0), (0, 0.10, 0), r * 0.26, mat)
    rayos = [S.caja("rayo", (0, -0.055, 0), (r * 1.5, 0.03, r * 0.12), S.E.material("lab_engrane_c", (0.30, 0.16, 0.04), 0.4, 0.9), 0.01, rot=(0, a, 0)) for a in (0, math.pi / 3, 2 * math.pi / 3)]
    o = S._juntar([o, cubo, *rayos], "engrane", (x, y, z), suave=False)
    for f in (1, frames):
        o.rotation_euler.y = sentido * 1.1 * (0.5 / r) * (f - 1) / fps
        o.keyframe_insert("rotation_euler", frame=f, index=1)
    for c in S.E.curvas(o):
        for k in c.keyframe_points:
            k.interpolation = "LINEAR"


def imprenta(frames: int, fps: int, portada: str | None) -> None:
    """El taller donde se imprime el periódico: la rotativa con la tira de papel que sube llena de portadas, engranes que
    giran, y pilas de periódicos amarrados."""
    E = S.E
    madera = E.material("lab_madera", (0.36, 0.18, 0.07), 0.55)
    S._cuarto(S._tablas("piso_imprenta", (112, 86, 66), n=24), E.material("lab_ladrillo_i", rough=0.85, imagen=S._ladrillos("ladrillo_i", (150, 92, 76))), madera)
    hierro, acero = E.material("lab_hierro", (0.012, 0.075, 0.065), 0.35, 0.5), E.material("lab_acero", (0.62, 0.64, 0.68), 0.25, 1.0)
    laton = E.material("lab_laton", (0.72, 0.42, 0.10), 0.3, 1.0)
    medio = 1.42
    rodillos = ((2.55, 1.15, 0.52), (2.05, 2.55, 0.36), (2.6, 3.75, 0.36), (2.05, 4.95, 0.36), (2.6, 6.25, 0.46))
    for y, z, r in rodillos:
        S.tubo("rodillo", (-medio, y, z), (medio, y, z), r, acero)
    for lado in (-1, 1):
        x = lado * (medio + 0.12)
        S.caja("bastidor", (x, 2.35, 3.5), (0.2, 1.05, 7.0), hierro, 0.05)
        for z in (0.9, 2.6, 4.3, 6.0):                             # remaches
            for y in (1.98, 2.7):
                S.tubo("remache", (x + lado * 0.09, y, z), (x + lado * 0.14, y, z), 0.05, laton)
        xe = lado * (medio + 0.62)
        for k, (z, r, d) in enumerate(((1.9, 0.62, 18), (3.05, 0.5, 14), (4.35, 0.76, 22))):
            _engrane(xe, 1.75 + 0.02 * k, z, r, d, laton if k % 2 else acero, frames, fps, lado * (1 if k % 2 else -1))
    # la tira de papel: da vuelta por los rodillos y corre hacia arriba
    camino = []
    for i, (y, z, r) in enumerate(rodillos):
        atras = i % 2 == 0
        for k in range(9):
            a = math.radians(-50 + 100 * k / 8)
            camino.append((y + (1 if atras else -1) * (r + 0.012) * math.cos(a) * (-1 if atras and i == 0 else 1), z + (r + 0.012) * math.sin(a)))
    largo, d = [0.0], 0.0
    for a, b in zip(camino, camino[1:]):
        d += math.dist(a, b)
        largo.append(d)
    ancho = 2 * medio - 0.5
    verts = [(s * ancho / 2, y, z) for y, z in camino for s in (-1, 1)]
    caras = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(camino) - 1)]
    mat = E.material("lab_tira", (0.85, 0.82, 0.72), 0.8, imagen=Path(portada) if portada else None)
    o = _malla("tira", verts, caras, mat)
    uv = o.data.uv_layers.new(name="UVMap")
    hoja = ancho / 2 * 1.3
    for lazo in o.data.loops:
        i, s = divmod(lazo.vertex_index, 2)
        uv.data[lazo.index].uv = (2 * s, largo[i] / hoja)
    nt = mat.node_tree
    img = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
    if img:
        img.extension = "REPEAT"
        co, mp = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeMapping")
        nt.links.new(co.outputs[0], mp.inputs["Vector"])
        nt.links.new(mp.outputs[0], img.inputs["Vector"])
        for f in (1, frames):
            mp.inputs["Location"].default_value = (0, -0.75 * (f - 1) / fps, 0)
            mp.inputs["Location"].keyframe_insert("default_value", frame=f)
        for c in E.curvas(nt):
            for k in c.keyframe_points:
                k.interpolation = "LINEAR"
    rnd = random.Random(3)
    papel, cordel = E.material("lab_papel", (0.72, 0.67, 0.54), 0.9), E.material("lab_cordel", (0.35, 0.2, 0.08), 0.8)
    for x, y, cuantos in ((-2.75, 0.55, 17), (2.85, 0.7, 24), (2.5, 1.0, 9)):      # las pilas amarradas
        for k in range(cuantos):
            S.caja("fardo", (x + rnd.uniform(-0.03, 0.03), y + rnd.uniform(-0.03, 0.03), 0.05 + 0.1 * k), (1.05, 0.8, 0.09), papel, 0.02, rot=(0, 0, rnd.uniform(-0.05, 0.05)))
        for m in range(0, cuantos, 8):
            S.caja("cordel", (x, y, 0.1 * min(cuantos, m + 8) + 0.005), (0.035, 0.9, 0.02), cordel, 0)
    S._lampara(-1.2, 0.9, 7.0, (0.02, 0.3, 0.28), 150)
    S._lampara(1.9, 0.9, 7.2, (0.02, 0.3, 0.28), 120)
