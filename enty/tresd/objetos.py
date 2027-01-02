"""Los objetos que nombra la voz, en 3D, con la forma, el color y el tamaño de `enty/scene.py` y `enty/dibujos.py`.

Cada función devuelve un vacío con el objeto apoyado en z=0 y centrado en x=0 (100 px del dibujo = 1 unidad).
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .base import (TINTA, Frente, bezier, copia_pos, esfera, lineal, losa, malla, material, mezcla, piel, pon, rejilla, revolucion, tubo, une, vacio)
from .personajes import X as _X, _hojita

OBJETOS = {}


def objeto(*nombres):
    def f(fn):
        for n in nombres:
            OBJETOS[n] = fn
        return fn
    return f


def _hex(c):
    return c


def oscuro(c, k=.25):
    return mezcla(c, TINTA, k)


def claro(c, k=.3):
    return mezcla(c, "#FFFFFF", k)


def plastico(c, rugoso=.35, **kw):
    return material(c, rugoso, capa=.3, piel=.08, **kw)


# ---------------------------------------------------------------- frutas y semillas

@objeto("semilla")
def semilla(nombre, c, g):
    perfil = [(.25 * math.sin(math.pi * k / 20) ** .9 * (1 - .18 * math.cos(math.pi * k / 20)) + .001, .32 * math.cos(math.pi * k / 20) + .32) for k in range(21)]
    o = pon(revolucion(perfil, material("#C68B59", .35, capa=.5, color2="#A96F40", grano=.25, grano_tam=18), .8, 32), g)
    o.rotation_euler = (0, math.radians(8), 0)


def _perfil_manzana():
    p = []
    for k in range(33):
        a = math.pi * k / 32
        r = .58 * math.sin(a) ** .82 * (1 + .05 * math.cos(a))
        z = .55 + .53 * math.cos(a) - .16 * math.exp(-(r / .17) ** 2) * (1 if k < 16 else -.6)
        p.append((max(.001, r), z))
    return p


def _rabito(g, z, r=.035):
    pon(tubo(bezier([(0, 0, z - .14), (.02, 0, z + .05), (.13, 0, z + .22)], 10), [r * (1 + .5 * i / 9) for i in range(10)], material("#7A4B2A", .6), 10), g)
    o = pon(_hojita(.50, .30, "#6CC94A"), g, (.05, -.02, z + .05))
    o.rotation_euler = (math.radians(50), math.radians(-24), 0)


@objeto("manzana", "manzana_mordida")
def manzana(nombre, c, g):
    rojo = piel(c or "#FF4A50", rugoso=.22, oscuro=(mezcla(c or "#FF4A50", "#8E1030", .35), .0, .6))
    cuerpo = revolucion(_perfil_manzana(), rojo, 1, 56)
    if nombre == "manzana_mordida":
        o = pon(cuerpo, g)
        pulpa = material("#FFF1CF", .55, piel=.2)
        cuerpo.materials.append(pulpa)
        corte = une([(.44, -.50, .80, .24), (.50, -.54, .52, .25), (.42, -.50, .25, .22), (.62, -.72, .53, .36)], pulpa, .035, 1)
        q = pon(corte)
        m = o.modifiers.new("b", "BOOLEAN")
        m.object, m.operation, m.solver, m.material_mode = q, "DIFFERENCE", "EXACT", "TRANSFER"
        bpy.context.view_layer.update()
        nueva = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(q)
        o.modifiers.clear()
        o.data = nueva
    else:
        pon(cuerpo, g)
    _rabito(g, 1.0)


@objeto("media_manzana")
def media_manzana(nombre, c, g):
    """Partida a lo largo y vista por dentro: cáscara, pulpa clara y el corazón con sus dos semillas."""
    col = c or "#FF4A50"
    per = _perfil_manzana()
    v, n, m = [], 29, len(per)
    for i in range(n):
        a = math.pi * i / (n - 1)
        v += [(r * math.cos(a), r * math.sin(a), z) for r, z in per]
    pon(malla(v, [q[::-1] for q in rejilla(n, m)], piel(col, rugoso=.22, oscuro=(mezcla(col, "#8E1030", .35), .0, .6))), g)
    cont = [(r, z) for r, z in per[1:-1]] + [(-r, z) for r, z in per[1:-1][::-1]]
    pon(losa(cont, .10, material(col, .3), .03), g, (0, -.03, 0))
    pon(losa([(x * .88, .55 + (z - .55) * .88) for x, z in cont], .05, material("#FFF1CF", .55, piel=.2), .015), g, (0, -.085, 0))
    pon(losa([(x * .36, .55 + (z - .55) * .42) for x, z in cont], .03, material("#F3D99B", .55), .01), g, (0, -.115, 0))
    for s in (-1, 1):
        pon(esfera(.05, material("#6B3A1E", .35, capa=.4), 16, .03, .085), g, (s * .085, -.14, .55), (0, s * .25, 0))
    _rabito(g, 1.0)


def _fresa_cuerpo(mat):
    p = []
    for k in range(33):
        u = k / 32
        z = 1.06 * (1 - u)
        r = .56 * (math.sin(math.pi * min(1, .5 * (u / .24))) ** .6 if u < .24 else max(0, 1 - ((u - .24) / .76) ** 1.75) ** .78)
        p.append((max(.001, r), z))
    return revolucion(p, mat, .88, 48), p


def _corona(g, z):
    verde = material("#4FBF36", .45, piel=.12)
    for i in range(7):
        o = pon(_hojita(.54, .27, "", verde, .05), g, (0, 0, z + .05))
        a = 2 * math.pi * i / 7 + .2
        o.rotation_euler = (0, math.radians(13), a)
    pon(tubo(bezier([(0, 0, z), (.01, 0, z + .14), (.05, 0, z + .24)], 6), .045, material("#3F9E3A", .5), 10), g)


@objeto("fresa", "media_fresa")
def fresa(nombre, c, g):
    cuerpo, perfil = _fresa_cuerpo(piel("#FF2F4F", rugoso=.25, oscuro=("#E0153A", 0, .5)))
    pon(cuerpo, g)
    pepita = material("#FFE27A", .4)
    sem = esfera(.034, pepita, 10, .02, .056)
    zs, rs = [z for _, z in perfil][::-1], [r for r, _ in perfil][::-1]
    for fila, z in enumerate((.18, .36, .54, .72, .88)):
        r = float(np.interp(z, zs, rs))
        n = max(4, round(r * 17))
        for j in range(n):
            a = 2 * math.pi * (j + .5 * (fila % 2)) / n
            if nombre == "media_fresa" and math.cos(a) > .15:
                continue
            o = pon(sem, g, (r * math.sin(a), -r * .88 * math.cos(a), z))
            o.rotation_euler = (0, 0, a)
    if nombre == "media_fresa":
        cont = [(r * .97, z) for r, z in perfil[1:-1]]
        cont = cont + [(-r, z) for r, z in cont[::-1]]
        pon(losa(cont, .16, material("#FF4B66", .35), .03), g, (0, -.42, 0))
        pon(losa([(x * .80, .12 + z * .82) for x, z in cont], .04, material("#FFC2CC", .4), .015), g, (0, -.515, 0))
        pon(losa([(x * .26, .34 + z * .5) for x, z in cont], .04, material("#FFF1F3", .4), .015), g, (0, -.545, 0))
    _corona(g, 1.03)


# ---------------------------------------------------------------- juguetes y regalos

@objeto("pelota")
def pelota(nombre, c, g):
    a = c or "#4CC9F0"
    m = piel(a, rugoso=.2)
    o = pon(esfera(.60, m, 56), g, (0, 0, .60))
    franja = plastico("#FFD166", .25)
    for s in (0,):
        aro = [(.585 * math.cos(t), .585 * math.sin(t), 0) for t in np.linspace(0, 2 * math.pi, 64)]
        v, n = [], 64
        for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
            for z in np.linspace(-.13, .13, 7):
                r = math.sqrt(.606 ** 2 - z * z)
                v.append((r * math.cos(t), r * math.sin(t), z))
        b = pon(malla(v, rejilla(n, 7, True), franja), o)
        b.rotation_euler = (math.radians(24), math.radians(-14), 0)
    for s in (1, -1):
        tapa = esfera(.17, plastico("#FFFFFF", .25), 30, .17, .03)
        k = pon(tapa, o)
        q = Matrix.Rotation(math.radians(-14), 4, "Y") @ Matrix.Rotation(math.radians(24), 4, "X")
        k.matrix_basis = q @ Matrix.Translation((0, 0, s * .588)) if s else q
    g["rueda"] = .60


@objeto("regalo")
def regalo(nombre, c, g):
    col = c or "#C77DFF"
    lazo = plastico("#FFD166" if col.upper() not in ("#FFD23F",) else "#FF5A5F", .25)
    papel = plastico(col, .4)
    bpy_caja = lambda a, b, h, m, bis=.05: losa([(-a / 2, 0), (a / 2, 0), (a / 2, h), (-a / 2, h)], b, m, bis)  # noqa: E731
    pon(bpy_caja(1.16, 1.16, .86, papel), g)
    pon(bpy_caja(1.28, 1.28, .28, plastico(claro(col, .12), .4)), g, (0, 0, .82))
    pon(bpy_caja(.25, 1.20, .84, lazo, .02), g, (0, 0, .0))
    pon(bpy_caja(.25, 1.32, .30, lazo, .02), g, (0, 0, .82))
    for m in (bpy_caja(.25, 1.20, .84, lazo, .02),):
        pon(m, g, (0, 0, 0), (0, 0, math.pi / 2))
    pon(bpy_caja(.25, 1.32, .30, lazo, .02), g, (0, 0, .82), (0, 0, math.pi / 2))
    for s in (-1, 1):                                  # moño de dos lazadas gorditas y dos puntas
        lz = [(s * .27 * (1 - math.cos(t)), 0, .05 + .19 * math.sin(t) * math.sin(t / 2) ** .6 * (1 if t < math.pi else .8) + .30 * .27 * (1 - math.cos(t))) for t in np.linspace(.05, 2 * math.pi - .05, 30)]
        pon(tubo(lz, .062, lazo, 12), g, (0, -.05, 1.12), esc=(1, 2.0, 1))
        o = pon(_hojita(.50, .22, "", lazo, .12, False), g, (0, -.1, 1.14))
        o.rotation_euler = (math.radians(35), math.radians(22), 0) if s > 0 else (math.radians(-35), math.radians(-22), math.pi)
    pon(esfera(.12, lazo, 24), g, (0, -.08, 1.18))


@objeto("cometa", "cometa_sin_cola")
def cometa(nombre, c, g):
    col = c or "#FF6B6B"
    pts = [(0, 2.6), (.72, 1.7), (0, .6), (-.72, 1.7)]
    cen = (0, 1.7)
    tonos = (col, mezcla(col, "#FFFFFF", .28), mezcla(col, "#FFFFFF", .10), mezcla(col, TINTA, .12))
    e = vacio(g)
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        n = 10
        v, f = [], []
        for p in range(n + 1):
            for q in range(n + 1 - p):
                u, w = p / n, q / n
                x, z = cen[0] + (a[0] - cen[0]) * u + (b[0] - cen[0]) * w, cen[1] + (a[1] - cen[1]) * u + (b[1] - cen[1]) * w
                v.append((x, .22 * (abs(x) / .72) ** 1.5 - .28 * u * w * 1.6, z))
        idx = {}
        k = 0
        for p in range(n + 1):
            for q in range(n + 1 - p):
                idx[p, q] = k
                k += 1
        for p in range(n):
            for q in range(n - p):
                f.append((idx[p, q], idx[p + 1, q], idx[p, q + 1]))
                if p + q < n - 1:
                    f.append((idx[p + 1, q], idx[p + 1, q + 1], idx[p, q + 1]))
        o = pon(malla(v, f, material(tonos[i], .55, piel=.1, emite=.28)), e)
        o.modifiers.new("g", "SOLIDIFY").thickness = .025
    palo = material("#8A5A34", .6)
    pon(tubo([(0, -.03, 2.66), (0, -.03, 1.6), (0, -.03, .54)], .032, palo, 10), e)
    pon(tubo([(x, .22 * (abs(x) / .72) ** 1.5 - .035, 1.7) for x in np.linspace(-.76, .76, 13)], .032, palo, 10), e)
    g["cometa"] = 1
    if nombre == "cometa":
        cola = bezier([(0, 0, .6), (-.55, 0, .15), (.55, 0, -.45), (0, 0, -1.0)], 24)
        pon(tubo(cola, .022, material(TINTA, .6), 8), e)
        for i, t in ((6, "#FFD23F"), (12, "#5CC93C"), (18, "#4C8DF6")):
            for s in (-1, 1):
                o = pon(_hojita(.24, .20, "", plastico(t, .4), .1, False), e, tuple(cola[i]))
                o.rotation_euler = (math.radians(70), 0 if s > 0 else math.pi, 0)


# ---------------------------------------------------------------- plantas

def _tallo(g, puntos, r=.06, col="#4DB33A"):
    pon(tubo(puntos, r, material(col, .5, piel=.1), 12), g)


@objeto("flor")
def flor(nombre, c, g):
    """Misma altura que en 2D (1.6 × 112 px): cinco pétalos y su centro amarillo."""
    k = 1.6
    _tallo(g, bezier([(0, 0, 0), (.08 * k, 0, .45 * k), (0, 0, .90 * k)], 14), .055)
    e = vacio(g, (0, -.05, .92 * k), )
    e.rotation_euler = (math.radians(-12), 0, 0)
    pet = plastico(c or "#FF8FA3", .45)
    for i in range(5):
        a = 2 * math.pi * i / 5 + math.pi / 2
        o = pon(esfera(.27, pet, 30, .12, .245), e, (.33 * math.cos(a), .03, .33 * math.sin(a)))
        o.rotation_euler = (0, -a, 0)
    pon(esfera(.21, material("#FFD23F", .6, grano=.9, grano_tam=16), 30, .17), e, (0, -.06, 0))
    for s, z in ((1, .45), (-1, .62)):
        o = pon(_hojita(.48, .24, "#5CC93C"), g, (.05, 0, z))
        o.rotation_euler = (math.radians(40), math.radians(-32), 0) if s > 0 else (math.radians(-40), math.radians(32), math.pi)


@objeto("flor_cerrada")
def flor_cerrada(nombre, c, g):
    k = 1.6
    _tallo(g, bezier([(0, 0, 0), (.08 * k, 0, .45 * k), (0, 0, .76 * k)], 14), .055)
    z0 = .92 * k
    col = c or "#FF8FA3"
    perfil = [(.25 * math.sin(math.pi * (1 - u) ** .75) ** 1.0 + .001, z0 + .64 - 1.02 * u) for u in np.linspace(0, 1, 24)]
    pon(revolucion(perfil, plastico(col, .45), 1, 36), g)
    for i in range(3):                                    # los pétalos todavía enrollados
        a0 = 2 * math.pi * i / 3 + .5
        pts = []
        for u in np.linspace(.04, .72, 16):
            r = .25 * math.sin(math.pi * (1 - u) ** .75) + .008
            a = a0 - 1.5 * u
            pts.append((r * math.sin(a), -r * math.cos(a), z0 + .64 - 1.02 * u))
        pon(tubo(pts, .018, material(oscuro(col, .22), .5), 8), g)
    verde = material("#5CC93C", .45, piel=.12)
    for i in range(5):
        a = 2 * math.pi * i / 5 + .3
        o = pon(_hojita(.52, .26, "", verde, -.16), g, (.07 * math.cos(a), .07 * math.sin(a), z0 - .36))
        o.rotation_euler = (0, math.radians(-68), a)
    o = pon(_hojita(.48, .24, "#5CC93C"), g, (.05, 0, .45))
    o.rotation_euler = (math.radians(40), math.radians(-32), 0)


@objeto("flor_marchita")
def flor_marchita(nombre, c, g):
    q = np.vstack([bezier([(0, 0, 0), (-.14, 0, .9), (-.06, 0, 1.76), (.32, 0, 1.72)], 18), bezier([(.32, 0, 1.72), (.62, 0, 1.68), (.62, 0, 1.06)], 10)[1:]])
    _tallo(g, q, .075, "#9AA86B")
    o = pon(_hojita(.62, .30, "#A9AF7A"), g, (-.05, 0, .5))
    o.rotation_euler = (math.radians(-50), math.radians(-38), math.pi)
    gris = material("#CFC3B8", .65, piel=.1)
    e = vacio(g, (.62, -.02, .98))
    for i in range(7):
        a = 2 * math.pi * i / 7
        o = pon(_hojita(.52, .32, "", gris, .18, False), e, (.10 * math.cos(a), .10 * math.sin(a), 0))
        o.rotation_euler = (0, math.radians(62), a)
    pon(esfera(.24, material("#B79A63", .7, grano=.8), 28, None, .19), e)


@objeto("hongo")
def hongo(nombre, c, g, k=1.2):
    pie = revolucion([(.001, .78), (.16, .76), (.19, .5), (.20, .25), (.26, .06), (.22, 0), (.001, 0)], material("#FFF4E0", .6, piel=.2), 1, 30)
    pon(pie, g, esc=k)
    p = [(.80 * math.sin(a), .58 + .56 * math.cos(a)) for a in np.linspace(.001, math.pi / 2, 18)] + [(.79, .53), (.70, .51), (.4, .57), (.16, .60), (.001, .6)]
    som = revolucion(p, piel(c or "#FF5A60", rugoso=.25), 1, 48)
    pon(som, g, esc=k)
    for a, b, r in ((.0, 12, .10), (.5, 42, .13), (-.55, 40, .12), (.05, 62, .11), (1.15, 64, .10), (-1.2, 66, .10), (2.4, 45, .13), (3.6, 50, .12), (-.45, 76, .07), (.62, 75, .07)):
        t = math.radians(b)
        d = Vector((math.sin(t) * math.sin(a), -math.sin(t) * math.cos(a), math.cos(t)))
        o = pon(esfera(r, material("#FFFFFF", .5), 20, None, .03), g, (d.x * .80 * k, d.y * .80 * k, (.58 + .56 * d.z) * k), esc=k)
        o.rotation_euler = Vector((d.x / .8, d.y / .8, d.z / .56)).to_track_quat("Z", "Y").to_euler()


@objeto("hoja")
def hoja(nombre, c, g):
    o = pon(_hojita(1.44, .82, c or "#FF9F43", None, .10), g, (-.66, 0, .22))
    o.rotation_euler = (math.radians(62), math.radians(-25), 0)
    pon(tubo([(-.64, 0, .23), (-.74, .0, .16), (-.82, 0, .10)], .03, material(oscuro(c or "#FF9F43", .3), .5), 8), g)


@objeto("piedra")
def piedra(nombre, c, g):
    rnd = random.Random(3)
    bolas = [(-.42, 0, .30, .46), (.02, .05, .44, .52), (.44, 0, .28, .44), (-.15, -.12, .25, .5), (.25, -.1, .25, .48)]
    m = une(bolas, material("#A3ADC6", .8, color2="#8C97B4", grano=.55, grano_tam=7), .05, 2, achata=.0)
    for v in m.vertices:                                     # facetas suaves de roca
        n = v.co
        v.co = n + Vector((math.sin(n.z * 7 + 1) * .03, math.sin(n.x * 6) * .03, (math.sin(n.x * 5 + 2) + math.cos(n.y * 6)) * .022))
    pon(m, g)
    liquen = material("#8FCB6B", .9, grano=.8, grano_tam=20)
    fr = Frente(m)
    for x, z, r in ((-.5, .42, .10), (-.36, .52, .07), (.52, .26, .08)):
        o = pon(esfera(r, liquen, 16, .025, r * .8), g, (x, fr.y(x, z) + .005, z))
        n = fr.normal(x, z)
        o.rotation_euler = (0, 0, math.atan2(n.x, -n.y))


# ---------------------------------------------------------------- mar

def _concha(c, mat=None):
    """Concha de abanico con sus costillas, parada de frente."""
    nu, nv, v = 65, 18, []
    for cara in (-1, 1):
        for i in range(nu):
            a = math.radians(-74 + 148 * i / (nu - 1))
            orilla = 1 + .035 * abs(math.cos(a * 9))
            for j in range(nv):
                u = j / (nv - 1)
                r = (.06 + .78 * u) * (orilla if u > .7 else 1)
                comba = .25 * math.sin(math.pi * min(1, u * .96 + .04)) ** .8 * math.cos(a * .9)
                v.append((r * math.sin(a) * .74, cara * (comba + .022 * math.cos(a * 18) * u * math.sin(math.pi * u) ** .3 + .012), r * math.cos(a) * .92))
    n = nu * nv
    car = [q[::-1] for q in rejilla(nu, nv)] + [tuple(n + k for k in q) for q in rejilla(nu, nv)]
    b = lambda i, j, s: s * n + i * nv + j  # noqa: E731
    car += [(b(i, nv - 1, 0), b(i + 1, nv - 1, 0), b(i + 1, nv - 1, 1), b(i, nv - 1, 1)) for i in range(nu - 1)]
    for i in (0, nu - 1):
        car += [(b(i, j, 0), b(i, j + 1, 0), b(i, j + 1, 1), b(i, j, 1)) for j in range(nv - 1)]
    return malla(v, car, mat or material(c, .28, capa=.5, piel=.15, grad=(oscuro(c, .10), .0, .9)))


@objeto("concha")
def concha(nombre, c, g, k=.85):
    o = pon(_concha(c or "#FFB3C6"), g, (0, 0, .02), (math.radians(-14), 0, 0), k)
    for s in (-1, 1):
        pon(esfera(.10, plastico(oscuro(c or "#FFB3C6", .12), .3), 20, .07, .08), g, (s * .10, 0, .07))
    return o


@objeto("cangrejo")
def cangrejo(nombre, c, g):
    """El ermitaño: la concha a cuestas, patitas, pinza y ojos en sus tallos. Camina a la derecha."""
    nar = piel("#FF8A3D", rugoso=.3)
    o = pon(_concha(c or "#FFB3C6"), g, (-.14, .05, .12), (0, math.radians(-8), 0), 1.05)
    pon(esfera(.27, nar, 36, .25, .21), g, (.52, -.05, .27))
    g["patas"] = 1
    for i, (a, b, x) in enumerate(((-.22, -.30, -.42), (0, -.04, -.12), (.22, .24, .20), (.46, .60, .54))):
        for lado in (-1, 1):
            e = vacio(g, (a, lado * .12, .22))
            pon(tubo(bezier([(0, 0, 0), (b - a, lado * .20, .12), (x - a, lado * .30, -.20)], 10), [.055 - .002 * q for q in range(10)], nar, 12), e)
            e["pata"] = i + (4 if lado > 0 else 0)
    for lado, k in ((-1, 1.0), (1, .8)):
        pon(tubo(bezier([(.62, lado * .18, .28), (.84, lado * .30, .26), (.94, lado * .28, .36)], 8), .065 * k, nar, 12), g)
        p = vacio(g, (.94, lado * .28, .36))
        p.scale = (k,) * 3
        p.rotation_euler = (0, math.radians(18), 0)
        pinza = [(-.10, 0), (-.15, .22), (-.02, .42), (.16, .46), (.09, .30), (.13, .24), (.27, .36), (.28, .16), (.14, .0), (0, -.06)]
        m = losa(pinza, .16, nar, .05)
        pon(m, p)
    blanco, tinta = material("#FFFFFF", .15, capa=.5, emite=.1), material("#141B33", .15, capa=.8)
    for x, y in ((.46, -.12), (.70, -.14)):
        pon(tubo([(x + .03, y + .04, .40), (x, y, .66)], .032, nar, 10), g)
        pon(esfera(.13, blanco, 28), g, (x, y, .74))
        pon(esfera(.065, tinta, 20, .03), g, (x + .025, y - .118, .745))
        pon(esfera(.02, material("#FFFFFF", .3, emite=1), 10), g, (x + .05, y - .145, .775))
    pon(tubo(bezier([(.44, -.285, .25), (.52, -.315, .20), (.62, -.275, .255)], 9), .018, material("#8E3B1A", .5), 8), g)


@objeto("estrella")
def estrella(nombre, c, g):
    nu, v = 80, [(0, -.24, .70), (0, .24, .70)]
    an = 10
    for s in (-1, 1):
        for j in range(1, an + 1):
            u = j / an
            for i in range(nu):
                a = math.pi / 2 + 2 * math.pi * i / nu
                f = (1 + math.cos(5 * (a - math.pi / 2))) / 2
                r = (.34 + .31 * f ** 1.35) * u
                v.append((r * math.cos(a), s * .24 * math.sqrt(max(0, 1 - u ** 2.2)) * (1 - .35 * (1 - f) * u), .70 + r * math.sin(a)))
    ix = lambda s, j, i: 2 + s * an * nu + (j - 1) * nu + i % nu  # noqa: E731
    f = []
    for s in (0, 1):
        for i in range(nu):
            t = (s, ix(s, 1, i), ix(s, 1, i + 1))
            f.append(t if s == 0 else t[::-1])
            for j in range(1, an):
                q = (ix(s, j, i), ix(s, j + 1, i), ix(s, j + 1, i + 1), ix(s, j, i + 1))
                f.append(q if s == 0 else q[::-1])
    for i in range(nu):
        f.append((ix(0, an, i), ix(1, an, i), ix(1, an, i + 1), ix(0, an, i + 1)))
    m = malla(v, [q[::-1] for q in f], material(c or "#FFD23F", .3, capa=.4, emite=.45))
    pon(m, g)
    g["gira"] = 1


@objeto("corazon")
def corazon(nombre, c, g):
    nu, an, v = 72, 10, [(0, -.30, .78), (0, .30, .78)]
    def borde(i):
        t = 2 * math.pi * i / nu
        x, z = 16 * math.sin(t) ** 3, 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        return x * .0455, .78 + (z + 2.2) * .0415
    for s in (-1, 1):
        for j in range(1, an + 1):
            u = j / an
            for i in range(nu):
                x, z = borde(i)
                v.append((x * u, s * .30 * math.sqrt(max(0, 1 - u ** 2.4)), .78 + (z - .78) * u))
    ix = lambda s, j, i: 2 + s * an * nu + (j - 1) * nu + i % nu  # noqa: E731
    f = []
    for s in (0, 1):
        for i in range(nu):
            t = (s, ix(s, 1, i), ix(s, 1, i + 1))
            f.append(t if s == 0 else t[::-1])
            for j in range(1, an):
                q = (ix(s, j, i), ix(s, j + 1, i), ix(s, j + 1, i + 1), ix(s, j, i + 1))
                f.append(q if s == 0 else q[::-1])
    for i in range(nu):
        f.append((ix(0, an, i), ix(1, an, i), ix(1, an, i + 1), ix(0, an, i + 1)))
    pon(malla(v, f, material(c or "#FF5C80", .22, capa=.6, piel=.15, emite=.12)), g)
    g["late"] = 1


# ---------------------------------------------------------------- libros, farol, castillo

@objeto("libro")
def libro(nombre, c, g):
    """Abierto y de pie, con sus hojas y renglones de garabato (sin letras)."""
    tapa, hoja_m = plastico(c or "#4C8DF6", .45), material("#FFFDF6", .7)
    linea = material("#B9C3D9", .8)
    e = vacio(g, (0, 0, .03), )
    e.rotation_euler = (math.radians(-14), 0, 0)
    for s in (-1, 1):
        h = vacio(e)
        h.rotation_euler = (0, 0, math.radians(-16 * s))
        pon(losa([(0, 0), (s * .88, 0), (s * .88, 1.10), (0, 1.10)][::s], .05, tapa, .02), h, (0, .09, 0))
        v = []
        for i in range(13):
            u = i / 12
            for z in (.05, 1.05):
                v.append((s * u * .82, .05 - .12 * math.sin(math.pi * min(1, u * 1.25) ** .6) * (1 - u * .5), z))
        m = malla(v, rejilla(13, 2), hoja_m)
        o = pon(m, h)
        o.modifiers.new("g", "SOLIDIFY").thickness = .06 * s
        for k in range(5):
            z = .86 - .16 * k
            u = np.linspace(.18, .86 if k % 2 else .74, 10)
            pon(tubo([(s * q * .82, .045 - .12 * math.sin(math.pi * min(1, q * 1.25) ** .6) * (1 - q * .5) - .006, z) for q in u], .014, linea, 6), h)


@objeto("libro_cerrado")
def libro_cerrado(nombre, c, g):
    tapa, hoja_m = plastico(c or "#4C8DF6", .4), material("#FFF9EC", .75)
    caja = lambda a, b, h, m, bis=.03: losa([(-a / 2, 0), (a / 2, 0), (a / 2, h), (-a / 2, h)], b, m, bis)  # noqa: E731
    e = vacio(g)
    e.rotation_euler = (0, 0, math.radians(-10))
    pon(caja(1.68, 1.2, .09, tapa), e)
    pon(caja(1.68, 1.2, .09, tapa), e, (0, 0, .49))
    pon(caja(1.56, 1.1, .42, hoja_m, .01), e, (.03, 0, .08))
    pon(caja(.09, 1.2, .56, tapa), e, (-.81, 0, .01))
    for z in (.18, .26, .34, .42):
        pon(tubo([(-.72, -.553, z), (.78, -.553, z)], .006, material("#D8CDB6", .8), 6), e)
    o = pon(losa([(.19 * math.cos(a), .19 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 30, endpoint=False)], .03, plastico("#FFD166", .35), .01), e, (0, 0, .585))
    o.rotation_euler = (math.pi / 2, 0, 0)


@objeto("farol")
def farol(nombre, c, g):
    rojo = plastico("#E4572E", .3)
    pon(revolucion([(.001, .26), (.44, .26), (.50, .20), (.50, .05), (.46, 0), (.001, 0)], rojo, 1, 36), g)
    vidrio = material("#FFF0B0", .05, alfa=.10, capa=1, emite=.1)
    o = pon(revolucion([(.33, 1.12), (.36, .9), (.39, .6), (.41, .24)], vidrio, 1, 36), g)
    o.visible_shadow = False
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        pon(tubo([(.40 * math.cos(a), .40 * math.sin(a), .2), (.35 * math.cos(a), .35 * math.sin(a), 1.14)], .032, rojo, 10), g)
    pon(revolucion([(.001, 1.44), (.16, 1.43), (.22, 1.38), (.47, 1.13), (.49, 1.08), (.43, 1.06), (.001, 1.08)], rojo, 1, 36), g)
    pon(tubo([(.28 * math.cos(a), 0, 1.38 + .42 * math.sin(a)) for a in np.linspace(0, math.pi, 20)], .035, material("#3A3F55", .35, metal=.6), 10), g)
    fl = vacio(g, (0, 0, .28))
    g["flama"] = 1
    fl["flama"] = 1
    fuego = [(.22 * math.sin(math.pi * u ** .62) + .001, .62 * (1 - u)) for u in np.linspace(0, 1, 20)]
    pon(revolucion(fuego, material("#FF8A10", .5, emite=2.0), 1, 24), fl)
    pon(revolucion([(r * .55, z * .58 + .02) for r, z in fuego], material("#FFF0A0", .5, emite=3.2), 1, 20), fl, (0, -.10, 0))
    bpy.ops.object.light_add(type="POINT")
    l = bpy.context.object
    l.parent, l.location = g, (0, -.9, .8)
    l.data.energy, l.data.color, l.data.shadow_soft_size = 70, (1, .66, .28), .35
    l.visible_camera = False
    l["farol"] = 1


@objeto("castillo")
def castillo(nombre, c, g, k=1.0):
    arena = material(c or "#F2C572", .95, color2="#DDAB5B", grano=1.0, grano_tam=30)
    osc, tinta = material("#8C6230", .95), None
    def torre(x, y, r, h):
        pon(revolucion([(.001, h), (r * .94, h), (r, h - .03), (r * 1.06, h * .4), (r * 1.14, 0)], arena, 1, 36), g, (x, y, 0))
        for i in range(8):
            a = 2 * math.pi * (i + .5) / 8
            o = pon(losa([(-r * .24, 0), (r * .24, 0), (r * .22, .17), (-r * .22, .17)], .16, arena, .035), g, (x + r * .84 * math.sin(a), y - r * .84 * math.cos(a), h - .01))
            o.rotation_euler = (0, 0, a)
    torre(0, .10, .47, 1.86)
    torre(-.92, -.05, .41, 1.28)
    torre(.92, -.05, .41, 1.28)
    for x in (-.50, .50):
        pon(losa([(-.5, 0), (.5, 0), (.5, .86), (-.5, .86)], .46, arena, .05), g, (x, .05, 0))
    pu = [(-.25, 0), (.25, 0), (.25, .5)] + [(.25 * math.cos(a), .5 + .25 * math.sin(a)) for a in np.linspace(0, math.pi, 14)[1:]]
    pon(losa(pu, .08, osc, .02), g, (0, -.405, 0))
    for x, y, z in ((-.92, -.475, .72), (.92, -.475, .72), (0, -.385, 1.28)):
        v = [(-.08, 0), (.08, 0), (.08, .16)] + [(.08 * math.cos(a), .16 + .08 * math.sin(a)) for a in np.linspace(0, math.pi, 10)[1:]]
        pon(losa(v, .05, osc, .012), g, (x, y, z))
    pon(tubo([(0, .1, 1.8), (0, .1, 2.62)], .028, material("#7A4B2A", .6), 8), g)
    b = []
    for i in range(12):
        u = i / 11
        for s in (1, -1):
            b.append((.56 * u, .1 + .05 * math.sin(u * 5), 2.40 + s * .20 * (1 - u) + .001 * s))
    o = pon(malla(b, rejilla(12, 2), plastico("#FF5A5F", .5)), g)
    o.modifiers.new("g", "SOLIDIFY").thickness = .025


# ---------------------------------------------------------------- animalitos

def _ojo(g, x, y, z, r, mir=(.0, .0), tam=.58):
    pon(esfera(r, material("#FFFFFF", .12, capa=.6, emite=.1), 32), g, (x, y, z))
    d = Vector((mir[0], -1, mir[1])).normalized()
    p = vacio(g, (x + d.x * r * .62, y + d.y * r * .62, z + d.z * r * .62))
    p.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
    pon(esfera(r * tam, material("#141B33", .1, capa=1), 28, r * .42), p)
    pon(esfera(r * .17, material("#FFFFFF", .3, emite=1.1), 12), p, (r * .2, -r * .36, r * .24))


@objeto("rana", "rana_seria", "rana_asustada")
def rana(nombre, c, g, k=.55):
    """La ranita, con la cara que pide la voz."""
    G = lambda x: (x - 150) / 100  # noqa: E731
    H = lambda y: (275 - y) / 100  # noqa: E731
    e = vacio(g, esc := (0, 0, 0))
    e.scale = (k,) * 3
    verde = c or "#5CC93C"
    mat = piel(verde, [(G(60), H(165), .20, .13, "#FF8FA3", .5, .85), (G(240), H(165), .20, .13, "#FF8FA3", .5, .85), (0, H(262), .95, .42, "#C9F2A8", .25, 1)], rugoso=.3)
    cuerpo = une([(0, 0, H(185), .88), (-.50, 0, H(190), .76), (.50, 0, H(190), .76), (0, .2, H(185), .85), (-.55, 0, H(108), .40), (.55, 0, H(108), .40)], mat, .05, 4, achata=.03)
    pon(cuerpo, e)
    pata = piel(verde, rugoso=.3)
    for s in (-1, 1):
        pon(esfera(.40, pata, 30, .55, .30), e, (s * 1.02, .15, .30))
        for a in (-26, 0, 26):
            q = math.radians(a)
            pon(tubo([(s * .78, -.55, .10), (s * .78 + .34 * math.sin(q), -.55 - .34 * math.cos(q), .07)], [.10, .085], pata, 12), e)
        _ojo(e, s * .55, -.20, H(97), .29, (-.10 * s, -.06))
    fr = Frente(cuerpo)
    mapa = fr.mapa(-.95, .95, H(255), H(160))
    tinta = material("#2B4A2A", .5)
    if nombre == "rana":
        from .personajes import _curvas_boca  # misma boca de risa del elenco
        t = np.linspace(-1, 1, 33)
        arriba, abajo = H(185) - .05 * (1 - t ** 2), H(185) - .33 * (1 - t ** 2)
        v = [(x * .68, float(mapa(x * .68, a + (b - a) * u)) - .012, a + (b - a) * u) for x, a, b in zip(t, arriba, abajo) for u in np.linspace(0, 1, 9)]
        pon(malla(v, rejilla(33, 9), material("#F0708C", .4)), e)
        for curva in (arriba, abajo):
            pon(tubo([(x * .68, float(mapa(x * .68, z)) - .014, z) for x, z in zip(t, curva)], .026, tinta, 8), e)
        del _curvas_boca
    elif nombre == "rana_seria":
        q = bezier([(-.48, H(214)), (0, H(184)), (.48, H(214))], 18)
        pon(tubo([(x, float(mapa(x, z)) - .014, z) for x, z in q], .032, tinta, 8), e)
        for s in (-1, 1):
            pon(tubo([(s * .86, -.34, H(62)), (s * .60, -.50, H(70)), (s * .34, -.44, H(80))], .042, tinta, 10), e)
    else:
        rx, rz, cz = .26, .29, H(208)
        v = [(x * rx, float(mapa(x * rx, cz + z * rz)) - .012, cz + z * rz) for x, z in [(0, 0)] + [(u * math.cos(a), u * math.sin(a)) for u in (.33, .66, 1) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)]]
        f = [(0, 1 + (i + 1) % 32, 1 + i) for i in range(32)] + [(1 + j * 32 + i, 1 + j * 32 + (i + 1) % 32, 1 + (j + 1) * 32 + (i + 1) % 32, 1 + (j + 1) * 32 + i) for j in range(2) for i in range(32)]
        pon(malla(v, f, material("#A83A5C", .5)), e)
        pon(tubo([v[65 + i % 32] for i in range(33)], .028, tinta, 8, False), e)
        for s in (-1, 1):
            q = bezier([(s * .34, H(46)), (s * .55, H(30)), (s * .78, H(50))], 10)
            pon(tubo([(x, -.34, z) for x, z in q], .036, tinta, 8), e)
    g["respira"] = 1


@objeto("catarina")
def catarina(nombre, c, g, k=.42):
    """Vista de tres cuartos: su casquito rojo con puntos, cabeza negra y antenas."""
    e = vacio(g)
    e.scale = (k,) * 3
    negro = plastico("#2A3050", .3)
    casco = [(1.12 * math.sin(a), .98 * math.cos(a)) for a in np.linspace(.001, math.pi / 2, 22)] + [(1.05, -.06), (.001, -.08)]
    pon(revolucion(casco, piel(c or "#FF4A50", rugoso=.18), .95, 56), e, (0, .1, .18))
    pon(tubo([(0, .1 - 1.085 * math.sin(a) * .98, .20 + .995 * math.cos(a)) for a in np.linspace(0, math.pi / 2.05, 18)], .035, negro, 8), e)
    for a, b, r in ((.55, 40, .17), (-.55, 40, .17), (.95, 68, .17), (-.95, 68, .17), (.38, 72, .14), (-.38, 72, .14), (2.2, 45, .2), (-2.2, 45, .2)):
        t = math.radians(b)
        d = Vector((math.sin(t) * math.sin(a), -math.sin(t) * math.cos(a), math.cos(t)))
        o = pon(esfera(r, negro, 20, None, .035), e, (d.x * 1.12, .1 + d.y * 1.064, .18 + d.z * .98))
        o.rotation_euler = Vector((d.x / 1.12, d.y / 1.06, d.z / .98)).to_track_quat("Z", "Y").to_euler()
    pon(esfera(.52, negro, 36, .42, .46), e, (0, -1.05, .50))
    for s in (-1, 1):
        _ojo(e, s * .21, -1.36, .62, .17, (0, 0))
        pon(tubo(bezier([(s * .16, -1.1, .88), (s * .22, -1.2, 1.18), (s * .44, -1.28, 1.30)], 10), .035, negro, 8), e)
        pon(esfera(.08, negro, 16), e, (s * .45, -1.28, 1.31))
        for y in (-.5, .1, .7):
            pon(tubo(bezier([(s * .9, y, .22), (s * 1.25, y, .26), (s * 1.32, y - .06, .02)], 8), .06, negro, 8), e)
    pon(tubo(bezier([(-.13, -1.455, .42), (0, -1.475, .35), (.13, -1.455, .42)], 8), .022, material("#FFFFFF", .5), 8), e)
    e.rotation_euler = (0, 0, math.radians(20))
    g["respira"] = 1


# ---------------------------------------------------------------- casita de hojas y sombras en la pared

@objeto("casita_hojas")
def casita(nombre, c, g):
    """De 860×720 en el 2D: cúpula de hojas de otoño con su puerta encendida."""
    rnd = random.Random(5)
    R, Hh = 2.85, 5.5
    radio = lambda z: R * math.sqrt(max(0.0, 1 - (z / Hh) ** 1.9))  # noqa: E731
    pon(revolucion([(radio(Hh * u) * .93 + .001, Hh * u * .97) for u in np.linspace(1, 0, 24)], material("#8A5A34", .9), .85, 48), g)
    mats = [material(c, .5, piel=.15, tinte_objeto=.12) for c in ("#E4573D", "#FFC93C", "#A9713F", "#FF9F43")]
    hojas = [_hojita(1.45, .86, "", m, .14) for m in mats]
    for fila in range(8):
        z = .95 + fila * .66
        r = radio(min(z - .35, Hh * .985))
        n = max(5, round(r * 2 * math.pi / .62))
        for i in range(n):
            a = 2 * math.pi * (i + .5 * (fila % 2)) / n
            x, y = r * math.sin(a), -r * .85 * math.cos(a)
            if y < 0 and abs(x) < 1.18 and z < 2.9:
                continue
            o = pon(hojas[(i * 3 + fila * 2 + rnd.randint(0, 1)) % 4], g, (x * .97, y * .97, z))
            cae = 62 + 26 * (1 - z / Hh) if z < Hh * .9 else 40
            o.rotation_euler = (rnd.uniform(-.15, .15), math.radians(cae), math.atan2(y / .85, x) + rnd.uniform(-.12, .12))
    arco = lambda m, h: [(-m, 0), (m, 0), (m, h)] + [(m * math.cos(a), h + m * math.sin(a)) for a in np.linspace(0, math.pi, 20)[1:]]  # noqa: E731
    pon(losa(arco(1.05, 1.4), 1.6, material("#5A3A28", .8), .08), g, (0, -1.85, 0))
    pon(losa(arco(.80, 1.36), .10, material("#FFCF70", .6, emite=1.0), .02), g, (0, -2.64, 0))
    pon(losa(arco(.52, 1.22), .10, material("#FFF0C0", .6, emite=1.5), .02), g, (0, -2.68, 0))
    for s, col in ((-1, "#7ED957"), (1, "#5CC93C")):
        o = pon(_hojita(1.0, .55, col), g, (0, 0, Hh * .97))
        o.rotation_euler = (math.radians(40), math.radians(-38), 0) if s > 0 else (math.radians(-40), math.radians(38), math.pi)


SOMBRA_MAT = "#16143A"


def sombra(nombre, g, k):
    """La sombra que alguien ve en la pared: silueta plana, con un círculo de luz cálida detrás."""
    from .personajes import CLASES
    from .lugares import _brillo_plano, disco, solo_camara
    oscura = material(SOMBRA_MAT, 1.0)
    solo_camara(pon(disco(_brillo_plano("#FFC26B", 1.6, 1.0)), g, (0, .35, 1.1), (math.pi / 2, 0, 0), 2.15))
    q = nombre.split("_")[1]
    if q == "conejo":
        pon(losa([(.62 * math.cos(a), .62 + .56 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], .03, oscura, .01), g)
        for x, r in ((-.30, -11), (.32, 15)):
            o = pon(losa([(.19 * math.cos(a), .62 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], .03, oscura, .01), g, (x, 0, 1.57))
            o.rotation_euler = (0, math.radians(r), 0)
    elif q == "mariposa":
        pon(losa([(.11 * math.cos(a), 1.05 + .58 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], .03, oscura, .01), g)
        for s in (-1, 1):
            up = np.vstack([bezier([(0, 1.12), (s * .30, 2.26), (s * 1.28, 2.14), (s * 1.16, 1.38)], 24), bezier([(s * 1.16, 1.38), (s * 1.06, .98), (0, 1.04)], 12)[1:-1]])
            ab = np.vstack([bezier([(0, 1.04), (s * .74, 1.04), (s * 1.06, .62), (s * .70, .26)], 24), bezier([(s * .70, .26), (s * .26, .08), (0, .84)], 12)[1:-1]])
            for p in (up, ab):
                p = [tuple(v) for v in p]
                pon(losa(p if s < 0 else p[::-1], .03, oscura, .01), g)
            pon(tubo([(x, 0, z) for x, z in bezier([(0, 1.58), (s * .08, 1.96), (s * .30, 2.06)], 10)], .03, oscura, 8), g)
    elif q in CLASES:                     # la silueta del propio personaje: su modelo, aplanado y oscuro
        p = CLASES[q](q, "feliz", {"luz": 0, "brillo": 0})
        p.posar(dict(h=230, s=0, lado=1, x=0, z=0, giro=0, mirada=0, ojos=1, voz=0, vaiven=0, hoja=0, hombros=0, brazo=0, ala=0, brillo=0, gota=0))
        aplana = vacio(g)
        aplana.scale = (1, .012, 1)
        p.raiz.parent = aplana
        pila = [p.raiz]
        while pila:
            o = pila.pop()
            pila += list(o.children)
            if o.type == "LIGHT":
                o.data.energy = 0
            if o.type == "MESH":
                o.data = o.data.copy()
                o.data.materials.clear()
                o.data.materials.append(oscura)


def crear(nombre: str, color: str | None, en_piso: bool = False):
    """(vacío, alto) del objeto, apoyado en z=0."""
    g = vacio()
    if nombre.startswith("sombra_"):
        sombra(nombre, g, 1)
        return g
    OBJETOS[nombre](nombre, color, g)
    bpy.context.view_layer.update()
    bajo = 1e9
    for o in _hijos(g):
        if o.type == "MESH":
            m = np.array(o.matrix_world)
            bajo = min(bajo, float((copia_pos(o.data) @ m[2, :3] + m[2, 3]).min()))
    if (en_piso or nombre != "cometa") and bajo < 1e8 and abs(bajo) > .005:
        for o in g.children:
            o.location.z -= bajo
    return g


def _hijos(g):
    pila, out = list(g.children), []
    while pila:
        o = pila.pop()
        out.append(o)
        pila += list(o.children)
    return out


def anima(g, t: float, i: int) -> None:
    """Lo que se mueve solo: patitas del cangrejo, flama, latido, cometa."""
    if "patas" in g:
        for o in g.children:
            if "pata" in o:
                o.rotation_euler = (math.radians(12 * math.sin(2 * math.pi * t / .45 + o["pata"] * 2.1)), math.radians(14 * math.sin(2 * math.pi * t / .45 + o["pata"] * 1.7)), 0)
    if "flama" in g:
        for o in g.children:
            if "flama" in o:
                o.scale = (1 + .05 * math.sin(t * 17), 1, 1 + .07 * math.sin(t * 11 + 1) + .04 * math.sin(t * 23))
                o.rotation_euler = (0, .07 * math.sin(t * 5.3), 0)
            elif o.type == "LIGHT":
                o.data.energy = o.get("base", 70) * (1 + .05 * math.sin(t * 9) + .03 * math.sin(t * 21))


__all__ = ["crear", "anima", "OBJETOS", "lineal", "_X"]
