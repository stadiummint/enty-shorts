"""Enty, Lumi, Nubi, Tito y Kiki en 3D, con las medidas, los colores y las caras de `enty/cast.py`.

Cada personaje se arma una vez y en cada cuadro `posar(pose)` mueve sus partes: boca según la voz, párpados, mirada,
hojas, antenas, alas y brazos.
"""
import math

import bpy
import numpy as np

from .base import (TINTA, Frente, bezier, esfera, losa, malla, material, mezcla, piel, pon, pon_pos, rejilla,
                   revolucion, tubo, tubo_datos, une, vacio)

NX, NZ = 33, 13                       # puntos de la boca: a lo ancho y a lo alto
GIRO_CARA = {"enty": 13, "lumi": 16, "nubi": 12, "tito": 0, "kiki": 34}      # grados que voltea el cuerpo hacia donde mira


def X(x):
    return (x - 200) / 100


def Z(y):
    return (420 - y) / 100


# ---------------------------------------------------------------- ojos

class Ojo:
    """Globo del ojo metido en la cara, con pupila que mira, brillos y un párpado del color de la piel."""

    def __init__(self, padre, frente, cx, cy, rx, ry, mirada, mat_parpado, hundido=.34, grosor=.62, tam=.6, aro=None):
        self.rx, self.ry, self.d = rx / 100, ry / 100, min(rx, ry) / 100 * grosor
        x, z = X(cx), Z(cy)
        y = frente.y(x, z)
        n = frente.normal(x, z, self.rx * .5)
        self.e = vacio(padre, (x, y + self.d * hundido, z))
        self.e.rotation_euler = (math.atan2(n.z, -n.y) * -.55, 0, math.atan2(n.x, -n.y) * .55)
        blanco = material("#FFFFFF", .12, capa=.6, emite=.10)
        pon(esfera(self.rx, blanco, 40, self.d, self.ry), self.e)
        if aro:                                # orilla del ojo: en Nubi lo blanco se perdía en la nube
            f = -self.d * hundido * .9
            k = math.sqrt(1 - (hundido * .9) ** 2)
            c = [(self.rx * k * math.cos(a), f, self.ry * k * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 49)]
            pon(tubo(c, .026, aro, 10, False), self.e)
        self.pr = min(rx, ry) / 100 * tam
        self.mira = (mirada[0] / 100, -mirada[1] / 100)
        self.disco = [(0, 0)] + [(k / 7, 2 * math.pi * j / 36) for k in range(1, 8) for j in range(36)]
        self.caras = [(0, 1 + (j + 1) % 36, 1 + j) for j in range(36)] + [
            (1 + (k - 1) * 36 + j, 1 + (k - 1) * 36 + (j + 1) % 36, 1 + k * 36 + (j + 1) % 36, 1 + k * 36 + j) for k in range(1, 7) for j in range(36)]
        self.caras = [c if len(c) == 3 else c for c in self.caras]
        tinta = material("#141B33", .10, capa=1.0)
        brillo = material("#FFFFFF", .3, emite=1.1)
        self.piezas = []      # (malla, dx, dz, radio, alza)
        for dx, dz, r, alza, m in ((0, 0, self.pr, .010, tinta), (self.pr * .35, self.pr * .4, self.pr * .38, .020, brillo),
                                   (-self.pr * .3, -self.pr * .45, self.pr * .17, .020, brillo)):
            me = malla([(0, 0, 0)] * len(self.disco), self.caras, m)
            pon(me, self.e)
            self.piezas.append((me, dx, dz, r, alza))
        # párpado: media cáscara que gira sobre el eje de las esquinas del ojo
        self.nu, self.nv = 29, 15
        self.parpado = malla([(0, 0, 0)] * (self.nu * self.nv), rejilla(self.nu, self.nv), mat_parpado)
        self.op = pon(self.parpado, self.e)
        self.bajo = malla([(0, 0, 0)] * (self.nu * self.nv), rejilla(self.nu, self.nv), mat_parpado)     # el de abajo sube a encontrarlo
        self.ob = pon(self.bajo, self.e)
        v, c = tubo_datos([(k, 0, 0) for k in range(self.nu)], .02, 8)
        self.pestana = malla(v, c, material(TINTA, .5))
        self.oq = pon(self.pestana, self.e)
        self.previo = None

    def _sobre(self, x, z, alza):
        q = np.clip(1 - (x / self.rx) ** 2 - (z / self.ry) ** 2, .0, 1)
        return -self.d * np.sqrt(q) - alza

    def posar(self, abre: float, dx: float, dz: float = 0.0, feliz: bool = False):
        clave = (round(abre, 2), round(dx, 3), round(dz, 3))
        if clave == self.previo:
            return
        self.previo = clave
        mx, mz = self.mira[0] + dx, self.mira[1] + dz
        # la pupila nunca se sale del ojo
        lx, lz = self.rx * .97 - self.pr, self.ry * .97 - self.pr
        k = math.hypot(mx / max(lx, .01), mz / max(lz, .01))
        if k > 1:
            mx, mz = mx / k, mz / k
        for me, ox, oz, r, alza in self.piezas:
            p = np.array([(mx + ox + r * a * math.cos(b), mz + oz + r * a * math.sin(b)) for a, b in self.disco])
            y = self._sobre(p[:, 0], p[:, 1], alza)
            pon_pos(me, np.stack([p[:, 0], y, p[:, 1]], 1))
        ver = abre < .97
        for o in (self.op, self.oq, self.ob):
            o.hide_render = o.hide_viewport = not ver
        if ver:
            # el filo baja desde arriba (82°) hasta cerrar un poco por debajo de la mitad (-34°)
            filo = math.radians(82 - 116 * (1 - max(0.0, abre)))
            u = np.linspace(-1, 1, self.nu)
            ang = np.linspace(math.radians(128), filo, self.nv)
            f, dd = 1.05, self.d * 1.05 + .035          # por encima de los brillos: cerrado no asoma nada
            s = np.sqrt(np.clip(1 - u ** 2, 0, 1))
            sube = math.radians(-112 + 78.5 * (1 - min(1.0, max(0.0, abre) / .55)))
            for me, an in ((self.parpado, ang), (self.bajo, np.linspace(sube, math.radians(-132), self.nv))):
                pon_pos(me, np.stack([np.repeat(u * self.rx * f, self.nv), (-dd * s[:, None] * np.cos(an)[None]).ravel(),
                                      (self.ry * f * s[:, None] * np.sin(an)[None]).ravel()], 1))
            borde = np.stack([u * self.rx * f, -dd * s * math.cos(filo) - .006, self.ry * f * s * math.sin(filo)], 1)[1:-1]
            v, _ = tubo_datos(np.vstack([borde[:1], borde, borde[-1:]]) + np.array([[-.004, 0, 0]] + [[0, 0, 0]] * len(borde) + [[.004, 0, 0]]),
                              [.022 + .016 * math.sin(math.pi * i / (self.nu - 1)) for i in range(self.nu)], 8)
            pon_pos(self.pestana, v)


# ---------------------------------------------------------------- boca

def _curvas_boca(expr: str, w: float):
    """Curva de arriba y de abajo de la boca (x, z relativos a su centro, en px del dibujo; z hacia arriba)."""
    h, u = w / 2, np.linspace(-1, 1, NX)
    arco = 1 - u ** 2
    fina = .085 * w + 1.2
    if expr == "triste":
        x, c = u * h * .8, -10 + 22 * .78 * arco
        g = fina * np.sqrt(np.clip(arco, 0, 1)) * .5 + .4
        return x, c + g, c - g
    if expr == "hablar":
        x = u * h * .75
        return x, 3 * arco, -w * .55 * np.sqrt(np.clip(1 - np.abs(u) ** 2.6, 0, 1))
    if expr == "dormido":
        x, c = u * h * .55, -4 - w * .17 * arco
        g = fina * np.sqrt(np.clip(arco, 0, 1)) * .5 + .4
        return x, c + g, c - g
    if expr in ("bostezo", "sorpresa"):
        rx, rz, cz = (w * .30, w * .38, -w * .2) if expr == "bostezo" else (w * .17, w * .23, -6)
        u = np.sin(u * math.pi / 2)
        r = np.sqrt(np.clip(1 - u ** 2, 0, 1))
        return u * rx, cz + rz * r, cz - rz * r
    if expr == "risa":
        x = u * h
        return x, 4 - 2.5 * arco, 4 - (w * .44) * np.clip(1 - np.abs(u) ** 2.3, 0, 1) ** .8
    x = u * h                                     # feliz: media luna
    return x, -w * .09 * arco, -w * .30 * arco


class Boca:
    """Boca que se abre con la voz: va de la forma de la expresión a la de hablar sin saltos."""

    def __init__(self, padre, mapa, cx, cy, w, expr, color_labio):
        self.cx, self.cz, self.w, self.mapa, self.expr = X(cx), Z(cy), w, mapa, expr
        self.a = np.stack(_curvas_boca(expr, w))
        b = np.stack(_curvas_boca("hablar", w))
        self.b = b if expr != "triste" else np.stack([b[0] * .74, -8 - b[2] * .62, -8 - 5 * (1 - np.linspace(-1, 1, NX) ** 2) * -1.0])     # triste: abre hacia arriba, nunca sonríe
        self.m = malla([(0, 0, 0)] * (NX * NZ), rejilla(NX, NZ), None)
        self.m.materials.append(self._mat())
        self.col = self.m.color_attributes.new("c", "FLOAT_COLOR", "POINT")
        pon(self.m, padre)
        v, c = tubo_datos([(k, 0, k * .1) for k in range(2 * NX)], .01, 8, False)
        self.labio = malla(v, c, material(color_labio, .45))
        pon(self.labio, padre)
        self.previo = None

    @staticmethod
    def _mat():
        m = bpy.data.materials.get("boca")
        if m:
            return m
        m = bpy.data.materials.new("boca")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = .35
        a = m.node_tree.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "c"
        m.node_tree.links.new(a.outputs[0], b.inputs["Base Color"])
        return m

    def posar(self, voz: float, abre: float = 1.0):
        voz = max(0.0, min(1.0, voz))
        if self.previo == round(voz, 2):
            return
        self.previo = round(voz, 2)
        k = min(1.0, voz * 2.2)                        # forma de hablar
        b = self.b.copy()
        b[1:] *= .25 + .75 * voz
        x, arriba, abajo = self.a * (1 - k) + b * k
        t = np.linspace(0, 1, NZ)
        xs = np.repeat(x, NZ)
        zs = (arriba[:, None] * (1 - t) + abajo[:, None] * t).ravel()
        px, pz = self.cx + xs / 100, self.cz + zs / 100
        pon_pos(self.m, np.stack([px, self.mapa(px, pz) - .014, pz], 1))
        alto = float((arriba - abajo).max())
        dentro, lengua, tinta = (np.array(mezcla(c, c, 0)) for c in ("#8E2440", "#FF8296", "#26304F"))
        ab = np.clip((alto - 7) / 8, 0, 1)             # cerrada es una línea de tinta; abierta se ve por dentro
        fondo = abajo.min()
        cu = np.linspace(-1, 1, NX)
        ll = np.clip(((fondo + alto * .46 * np.sqrt(np.clip(1 - (cu / .74) ** 2, 0, 1)))[:, None] - zs.reshape(NX, NZ)) / (alto * .07 + .01), 0, 1)
        ll[np.abs(cu) > .74] = 0
        sombra = np.clip((arriba[:, None] - zs.reshape(NX, NZ)) / (alto * .45 + .01), 0, 1)[..., None]
        c = (dentro * (.45 + .55 * sombra)) * (1 - ll[..., None]) + lengua * ll[..., None]
        c = tinta * (1 - ab) + c * ab
        self.col.data.foreach_set("color", np.concatenate([c, np.ones((NX, NZ, 1))], 2).astype(np.float32).ravel())
        orilla = np.concatenate([np.stack([x, arriba], 1), np.stack([x, abajo], 1)[::-1]])
        px, pz = self.cx + orilla[:, 0] / 100, self.cz + orilla[:, 1] / 100
        pts = np.stack([px, self.mapa(px, pz) - .012, pz], 1)
        v, _ = tubo_datos(np.roll(pts, 3, 0) * 1.0, .012 + .008 * ab, 8, False)
        v = v.reshape(len(pts), 8, 3)
        v[-1] = v[0]
        pon_pos(self.labio, v.reshape(-1, 3))


def _cejas(padre, mapa, lx, rx, y, expr, ancho=7.0, esc=1.0):
    if expr not in ("triste", "sorpresa"):
        return None
    e = vacio(padre)
    for cx, s in ((lx, 1), (rx, -1)):
        if expr == "triste":
            p = bezier([(cx - 22 * s, y), (cx, y - 9), (cx + 18 * s, y - 12)], 12)
        else:
            p = bezier([(cx - 20, y - 8), (cx, y - 22), (cx + 20, y - 8)], 12)
        px, pz = X(p[:, 0]), Z(p[:, 1])
        r = [ancho / 190 * (.55 + .45 * math.sin(math.pi * k / 11)) for k in range(12)]
        pon(tubo(np.stack([px, mapa(px, pz) - .012, pz], 1), r, material(TINTA, .6), 10), e)
    return e


# ---------------------------------------------------------------- cuerpo común

class Personaje:
    boca = None
    mapa = None

    def __init__(self, nombre, expr, datos):
        self.nombre, self.expr, self.datos = nombre, expr, datos
        self.raiz = vacio()
        self.giro = vacio(self.raiz)
        self.ojos = []
        self.armar(self.giro)

    def cara(self, padre, frente, mapa, ojos, boca, cejas, parpado, labio, grosor=.62, hundido=.34, aro=None):
        self.ojos = [Ojo(padre, frente, *o, parpado, grosor=grosor, hundido=hundido, aro=aro) for o in ojos]
        self.boca = Boca(padre, mapa, *boca, self.expr, labio)
        self.ceja = _cejas(padre, mapa, *cejas, self.expr)
        self.labio = labio

    def posar(self, p: dict):
        """`p`: lo que calcula plano.py para este cuadro."""
        k = p["h"] / 420
        sx, sz, lado = 1 - p["s"] * .6, 1 + p["s"], p["lado"]
        self.raiz.location = (p["x"], p.get("y", 0), p["z"])
        self.raiz.rotation_euler = (0, math.radians(p["giro"]), 0)
        espejo = -1 if self.nombre == "tito" and lado > 0 else 1        # Tito está modelado viendo a la izquierda
        self.raiz.scale = (k * sx * espejo, k * sx, k * sz)
        self.giro.rotation_euler = (0, 0, math.radians(GIRO_CARA[self.nombre]) * lado)
        mir = 1.5 * p["mirada"] * (lado if self.nombre != "tito" else 1)
        abre = 0.0 if self.expr in ("dormido", "bostezo") else p["ojos"]
        for i, o in enumerate(self.ojos):
            o.posar(abre, mir / 100, p.get("mirada_z", 0) / 100)
        if self.boca:
            self.boca.posar(p["voz"] if self.expr not in ("dormido", "bostezo") else 0)
        self.mover(p)

    def mover(self, p):
        pass


def _hojita(largo, ancho, color, mat=None, curva=.16, nerv=True):
    """Hoja con volumen que sale del origen hacia +x: lomo, canal al centro y punta."""
    nu, nv = 25, 15
    v = []
    for cara in (1, -1):
        for i in range(nu):
            u = i / (nu - 1)
            w = ancho * (math.sin(math.pi * u ** .82) ** .85) * .5 + .002
            for j in range(nv):
                t = -1 + 2 * j / (nv - 1)
                lomo = .055 * (1 - t * t) ** .5 * (w / (ancho * .5 + .001))
                canal = -.030 * math.exp(-(t * 5) ** 2) * math.sin(math.pi * u) if cara > 0 and nerv else 0
                v.append((u * largo, t * w, curva * largo * math.sin(math.pi * u * .9) + .10 * abs(t) ** 1.5 * w + (lomo + canal if cara > 0 else -lomo * .8)))
    n = nu * nv
    c = [q for q in rejilla(nu, nv)] + [tuple(n + i for i in q[::-1]) for q in rejilla(nu, nv)]
    return malla(v, c, mat or material(color, .42, piel=.15, capa=.2))


class Enty(Personaje):
    def armar(self, g):
        izq = np.vstack([bezier([(200, 88), (305, 88), (352, 170), (352, 252)], 24), bezier([(352, 252), (352, 335), (290, 382), (200, 382)], 24)[1:]])
        perfil = [(max(0.0005, X(x)), Z(y)) for x, y in izq]
        mat = piel("#2EC4B6", [(0, Z(302), .95, .69, "#C6F8F0", .07, 1), (X(106), Z(262), .27, .17, "#FF8FA3", .55, .85), (X(294), Z(262), .27, .17, "#FF8FA3", .55, .85)])
        cuerpo = revolucion(perfil, mat, .86, 72)
        self.cuerpo = pon(cuerpo, g)
        fr = Frente(cuerpo)
        self.mapa = fr.mapa(-1.2, 1.2, Z(360), Z(110))
        par = material("#2BB8AB", .45, piel=.1)
        self.cara(g, fr, self.mapa, [(150, 200, 40, 46, (8, 10)), (250, 200, 40, 46, (-8, 10))], (200, 262, 64), (150, 250, 136), par, "#1E8A80")
        pie = material("#1FA093", .45, piel=.15, capa=.15)
        for x in (148, 252):
            pon(esfera(.43, pie, 36, .58, .25), g, (X(x), -.16, Z(387)))
        verde = material("#3F9E3A", .5)
        self.tallo = vacio(g, (0, 0, Z(96)))
        pts = bezier([(0, 0, -.12), (0, 0, .16), (0, 0, .36), (.02, 0, .50)], 12)
        pon(tubo(pts, [.065 - .02 * i / 11 for i in range(12)], verde), self.tallo)
        self.hojas = []
        for lado, col in ((-1, "#8BE05E"), (1, "#5CC93C")):
            e = vacio(self.tallo, (.02, 0, .47))
            h = pon(_hojita(.94, .46, col), e, (0, 0, 0), (math.radians(38), 0, 0) if lado > 0 else (math.radians(-38), 0, math.pi))
            self.hojas.append((e, lado, h))
        brazo = material("#2BBBAE", .45, piel=.15, capa=.12)
        arriba = self.expr in ("sorpresa", "risa")
        rutas = ([(58, 236), (30, 214), (26, 180), (40, 160)], [(342, 236), (370, 214), (374, 180), (360, 160)]) if arriba else \
                ([(60, 260), (40, 280), (38, 310), (50, 326)], [(340, 260), (360, 280), (362, 310), (350, 326)]) if self.expr == "triste" else \
                ([(56, 250), (26, 236), (18, 206), (30, 192)], [(344, 250), (372, 262), (380, 290), (368, 306)])
        self.brazos = []
        for ruta, (px, py) in zip(rutas, ((58, 246), (342, 246))):
            e = vacio(g, (X(px), -.10, Z(py)))
            s = 1 if px > 200 else -1
            q = bezier([(X(a) - X(px) + s * .05, -.10 * i, Z(b) - Z(py)) for i, (a, b) in enumerate(ruta)], 16)
            q = np.vstack([[q[0] - np.array([s * .22, 0, 0])], q])
            r = [.125] + [.118 + .035 * (i / 15) ** 2 for i in range(16)]
            pon(tubo(q, r, brazo, 18), e)
            self.brazos.append(e)

    def mover(self, p):
        self.tallo.rotation_euler = (math.radians(p["vaiven"] * .35), math.radians(p["vaiven"]), 0)
        for e, lado, _ in self.hojas:
            caida = p["hoja"] * lado
            e.rotation_euler = (0, math.radians(-10 * lado + p["vaiven"] * .8 + caida), 0)
        a, b = self.brazos
        a.rotation_euler = (0, math.radians(-p["hombros"]), 0)
        b.rotation_euler = (0, math.radians(p["hombros"] - p["brazo"]), 0)


class Lumi(Personaje):
    def armar(self, g):
        cab = piel("#6A5AE0", [(X(138), Z(206), .19, .125, "#FF8FA3", .55, .9), (X(262), Z(206), .19, .125, "#FF8FA3", .55, .9)])
        cabeza = esfera(.92, cab, 64, .88)
        self.cab = vacio(g, (0, 0, 0))
        from mathutils import Matrix
        cabeza.transform(Matrix.Translation((0, 0, Z(170))))
        pon(cabeza, self.cab)
        fr = Frente(cabeza)
        mapa = fr.mapa(-.75, .75, Z(245), Z(95))
        par = material("#6354D6", .45, piel=.1)
        self.cara(self.cab, fr, mapa, [(166, 160, 28, 32, (4, 7)), (234, 160, 28, 32, (-4, 7))], (200, 206, 40), (166, 234, 114), par, "#40339B")
        # pancita que brilla, con sus dos rayas
        self.brilla = piel("#FFE55C", rayas=[(Z(311) - 2.0 + 1.02 - .98, .0, 0, "#F4B400")][:0], emite=.55)
        pan = esfera(.88, self.brilla, 56, .82, .78)
        self.panza = pon(pan, g, (0, .06, Z(318)))
        raya = material("#F2A900", .4, emite=.25)
        for dz in (.10, -.30):
            zz = dz
            r = .88 * math.sqrt(1 - (zz / .78) ** 2)
            aro = [(r * math.sin(a), -r * math.cos(a) * .82 / .88, zz - .10 * math.cos(a) * 1.0) for a in np.linspace(-1.75, 1.75, 40)]
            pon(tubo(aro, .034, raya, 10), self.panza)
        ant = material("#3A3180", .5)
        self.antenas = []
        for s in (-1, 1):
            e = vacio(self.cab, (s * .30, 0, Z(92)))
            pts = bezier([(0, 0, -.14), (s * .10, 0, .32), (s * .28, 0, .50), (s * .53, 0, .58)], 14)
            pon(tubo(pts, [.05 - .014 * i / 13 for i in range(14)], ant), e)
            pon(esfera(.15, material("#FFE55C", .3, emite=1.3, capa=.4)), e, (s * .55, 0, .60))
            self.antenas.append(e)
        ala = material("#D9F0FF", .12, alfa=.62, capa=.8, emite=.10)
        nervio = material("#A9D4F2", .3, alfa=.8)
        self.alas = []
        for s in (-1, 1):
            e = vacio(g, (s * .48, .32, Z(238)))
            h = vacio(e, (0, 0, 0), )
            h.rotation_euler = (0, math.radians(-28) if s > 0 else math.radians(180 + 28), 0)
            pts = [(.76 + .80 * math.cos(a), .47 * math.sin(a) * (1 + .12 * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)]
            pon(losa(pts, .07, ala, .034), h)
            for dz in (-.20, 0, .20):
                pon(tubo(bezier([(.15, -.04, dz * .3), (.7, -.045, dz * 1.1), (1.30, -.04, dz)], 12), .012, nervio, 8), h)
            self.alas.append((e, s))
        bpy.ops.object.light_add(type="POINT", location=(0, 0, 0))
        self.luz = bpy.context.object
        self.luz.parent, self.luz.location = g, (0, -1.25, Z(330))
        self.luz.data.color, self.luz.data.shadow_soft_size = (1, .80, .28), .6
        self.luz.visible_camera = False

    def mover(self, p):
        for e in self.antenas:
            e.rotation_euler = (math.radians(p["vaiven"] * .5), math.radians(p["vaiven"]), 0)
        for e, s in self.alas:
            e.rotation_euler = (0, 0, math.radians(p["ala"] * 2.2 * s + 12 * s))
        b = p["brillo"]
        self.panza.scale = (1 + .015 * b,) * 3
        self.brilla.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = (.62 + .22 * b) * self.datos.get("brillo", 1)
        self.luz.data.energy = (26 + 9 * b) * self.datos.get("luz", 1) * (p["h"] / 480) ** 2


class Nubi(Personaje):
    def armar(self, g):
        bolas = [(-1.28, .05, Z(256), .50), (-.78, .02, Z(212), .66), (-.02, .05, Z(186), .80), (.78, .02, Z(204), .68), (1.24, .05, Z(252), .52),
                 (-.45, -.10, Z(238), .74), (.42, -.10, Z(238), .76), (0, -.16, Z(240), .78), (-1.0, 0, Z(262), .46), (1.0, 0, Z(262), .46),
                 (-.5, .40, Z(215), .6), (.5, .40, Z(212), .62)]
        mat = piel("#FBFCFF", [(X(130), Z(246), .22, .135, "#FF8FA3", .55, .85), (X(274), Z(246), .22, .135, "#FF8FA3", .55, .85)],
                   rugoso=.75, oscuro=("#B9CCF2", Z(302), Z(262)), emite=.10)
        cuerpo = une(bolas, mat, .055, 5, achata=Z(304))
        pon(cuerpo, g)
        fr = Frente(cuerpo)
        mapa = fr.mapa(-.95, .95, Z(292), Z(140))
        par = material("#EEF2FF", .7)
        self.cara(g, fr, mapa, [(168, 206, 26, 30, (3, 7)), (236, 206, 26, 30, (-3, 7))], (202, 246, 40), (168, 236, 162), par, "#8C9AC6", aro=material("#7F90C4", .5))
        self.gotas = []
        if self.expr == "triste":
            agua = material("#5DB8FF", .08, capa=1, emite=.15)
            perfil = [(.001, .17)] + [(.085 * math.sin(math.pi * (k / 12) ** .7) ** 1.0 + .002, .17 - .34 * k / 12) for k in range(1, 12)] + [(.001, -.17)]
            gota = revolucion(perfil, agua, 1, 20)
            for x, y in [(130, 330), (190, 352), (250, 334), (300, 356), (160, 382), (230, 388)]:
                self.gotas.append((pon(gota, g, (X(x), 0, Z(y))), X(x), Z(y)))

    def mover(self, p):
        for i, (o, x, z) in enumerate(self.gotas):
            u = (p["gota"] + i * .37) % 1
            o.location = (x, -.05, z + .14 - .62 * u)
            o.scale = (max(.01, math.sin(math.pi * u) ** .5),) * 3


class Tito(Personaje):
    def armar(self, g):
        lila = "#C7B3FF"
        esc = self.datos.get("escondido")
        pie_mat = piel(lila, rugoso=.4, oscuro=("#A78FEC", -.05, .45))
        # el pie: babosa pareja y gordita, con la cola redonda
        xs = -1.70 + 3.48 * (1 - np.cos(np.linspace(0, math.pi, 48))) / 2
        v, c = [], []
        for x in xs:
            u = (x + 1.70) / 3.48
            r = .335 * max(0, 1 - abs(2 * u - 1) ** 5) ** .5 * (1.0 - .22 * max(0, u - .45)) + .001
            for j in range(32):
                q = 2 * math.pi * j / 32
                v.append((x, 1.75 * r * math.cos(q), .31 + r * (.95 if math.sin(q) > 0 else .82) * math.copysign(abs(math.sin(q)) ** .8, math.sin(q))))
        c = [(i * 32 + j, i * 32 + (j + 1) % 32, (i + 1) * 32 + (j + 1) % 32, (i + 1) * 32 + j) for i in range(47) for j in range(32)]
        pon(malla(v, [q[::-1] for q in c], pie_mat), g)
        # la concha: caracol de verdad, un tubo que se enrolla y engorda
        naranja = piel("#FF9F43", rugoso=.32, oscuro=("#E87A22", -1.0, .3))
        k = 1.16 if esc else 1.0
        cx, cz = (X(222), Z(250)) if esc else (X(262), Z(222))
        e = vacio(g, (cx, .12, cz))
        self.concha = e
        R, vueltas, N = 1.12 * k, 2.55, 150
        pts, rad = [], []
        for i in range(N):
            u = i / (N - 1)
            th = 2 * math.pi * vueltas * u
            b = math.exp(-1.02 * math.log(2.05) * vueltas * (1 - u))
            rt = .40 * R * b * 1.04
            rc = R * b - rt
            a = math.radians(-62) - (2 * math.pi * vueltas - th)
            pts.append((-rc * math.cos(a), -.46 * (1 - b) * R * .62, rc * math.sin(a)))
            rad.append(rt)
        pon(tubo(pts, rad, naranja, 30), e)
        raya = material("#FFC98F", .35)
        # franja clara que corre por el lomo de la espiral
        p = np.array(pts)
        pon(tubo([q + np.array([0, -r * .985, 0]) for q, r in zip(p, rad)][10:-3], [r * .075 + .004 for r in rad][10:-3], raya, 8), e)
        pon(esfera(R * .84, piel("#F08A2C", rugoso=.4), 40, R * .40, R * .84), e, (.0, .16, .0))
        mat = piel(lila, [(X(66), Z(287), .16, .10, "#FF8FA3", .55, .9), (X(162), Z(287), .16, .10, "#FF8FA3", .55, .9)], oscuro=("#A78FEC", -.05, .6))
        self.ant = []
        if esc:
            boca = esfera(.66, piel(lila, rugoso=.4), 48, .40, .52)
            o = pon(boca, g, (X(128), -.42, Z(322)))
            from mathutils import Matrix
            boca.transform(Matrix.Translation((X(128), -.42, Z(322))))
            o.location = (0, 0, 0)
            fr = Frente(boca)
            self.ojos = [Ojo(g, fr, x, 320, 19, 19, (-2, 3), material("#BBA5F8", .45), grosor=.7) for x in (106, 150)]
            return
        # cabeza y cuello en una pieza
        zs = np.concatenate([np.linspace(Z(385), Z(215), 30), Z(215) + (Z(166) - Z(215)) * np.sin(np.linspace(0, math.pi / 2, 14))[1:]])
        perfil = [(.64 * math.sqrt(max(0, 1 - max(0, (z - Z(228)) / (Z(165) - Z(228))) ** 2)) + .001 if z > Z(228) else .64 + .03 * ((Z(228) - z) / 1.44) ** 2 + .21 * max(0, (.72 - z) / .42) ** 2.2, z) for z in zs]
        cabeza = revolucion(perfil[::-1], mat, .80, 56)
        from mathutils import Matrix
        cabeza.transform(Matrix.Translation((X(112), 0, 0)))
        # la piel mide las mejillas en coordenadas del objeto: la cabeza queda en el origen
        self.cab = vacio(g, (0, -.34, 0))
        pon(cabeza, self.cab)
        fr = Frente(cabeza)
        mapa = fr.mapa(X(60), X(166), Z(330), Z(178))
        par = material("#BDA8FA", .45, piel=.1)
        self.cara(self.cab, fr, mapa, [(88, 236, 22, 26, (3, 5)), (140, 236, 22, 26, (-3, 5))], (114, 292, 36), (88, 140, 196), par, "#8C74CF")
        aro = material("#2A3352", .22, capa=.8)
        yl = min(fr.y(X(88), Z(236)), fr.y(X(140), Z(236))) - .17
        for x in (88, 140):
            c = [(X(x) + .275 * math.cos(a), yl + .10 * abs(X(x) + .275 * math.cos(a) - X(114)) ** 2, Z(236) + .315 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 41)]
            pon(tubo(c, .034, aro, 12, False), self.cab)
        pon(tubo(bezier([(X(109), yl, Z(232)), (X(114), yl - .02, Z(225)), (X(119), yl, Z(232))], 8), .032, aro, 10), self.cab)
        for x, s in ((88, -1), (140, 1)):                 # patillas
            pon(tubo([(X(x) + s * .27, yl + .03, Z(234)), (X(x) + s * .37, yl + .32, Z(234)), (X(x) + s * .36, yl + .62, Z(236))], .026, aro, 8), self.cab)
        lmat = material(lila, .4, piel=.15)
        for px, ruta in ((92, [(92, 178), (84, 130), (70, 108), (56, 98)]), (132, [(132, 178), (140, 130), (154, 108), (168, 98)])):
            e = vacio(self.cab, (X(px), 0, Z(172)))
            q = bezier([(X(a) - X(px), 0, Z(b) - Z(172)) for a, b in ruta], 14)
            pon(tubo(q, [.075 - .025 * i / 13 for i in range(14)], lmat), e)
            pon(esfera(.155, lmat), e, tuple(q[-1]))
            self.ant.append(e)

    def mover(self, p):
        for i, e in enumerate(self.ant):
            e.rotation_euler = (0, math.radians(p["vaiven"] * (1 if i == 0 else .8)), 0)


class Kiki(Personaje):
    def armar(self, g):
        mat = piel("#F72585", [(0, Z(306), .60, .60, "#FFC9E2", .07, 1), (X(140), Z(264), .17, .11, "#FF9FB4", .55, .95), (X(260), Z(264), .17, .11, "#FF9FB4", .55, .95)])
        cuerpo = esfera(.98, mat, 64, .92, 1.05)
        from mathutils import Matrix
        cuerpo.transform(Matrix.Translation((0, 0, Z(270))))
        pon(cuerpo, g)
        fr = Frente(cuerpo)
        mapa = fr.mapa(-.72, .72, Z(345), Z(178))
        par = material("#E81E7B", .45, piel=.1)
        self.cara(g, fr, mapa, [(163, 224, 25, 29, (3, 5)), (237, 224, 25, 29, (-3, 5))], (200, 288, 34), (163, 237, 182), par, "#A3175C")
        pico = material("#2A3352", .28, capa=.6)
        y0 = fr.y(0, Z(252))
        n = 16
        q = bezier([(0, y0 + .22, Z(252)), (0, y0 - .4, Z(250)), (0, y0 - 1.02, Z(246))], n)
        pon(tubo(q, [.115 * (1 - i / (n - 1)) ** .75 + .016 for i in range(n)], pico, 18), g)
        mor, mor2 = material("#B5179E", .42, piel=.15, capa=.15), material("#8F1284", .42, piel=.15)
        for dx, gz, lar in ((-.10, 22, .44), (.06, -8, .58), (.16, -38, .40)):         # copete de tres plumas
            o = pon(_hojita(lar, .22, "#B5179E", mor, .22, False), g, (dx, -.05, Z(174)))
            o.rotation_euler = (math.radians(0), math.radians(-90 + gz * -1), 0)
        for gz, lar in ((-30, .62), (0, .72), (30, .62)):                               # cola en abanico
            o = pon(_hojita(lar, .34, "#B5179E", mor if gz else mor2, .10, False), g, (math.sin(math.radians(gz)) * .2, .42, Z(352)))
            o.rotation_euler = (0, math.radians(90 - gz), 0)
        for s in (-1, 1):                                                               # patitas
            pon(esfera(.10, pico, 20, .17, .075), g, (s * .24, -.18, Z(378)))
        self.alas = []
        for s, cs in ((-1, ("#4CC9F0", "#7FDCF7", "#2FA9DC")), (1, ("#3AA8E0", "#66C6F0", "#2A8CC8"))):
            e = vacio(g, (s * .62, .30, Z(232)))
            a0 = 42 if s > 0 else 42
            for i, (ga, lar, an) in enumerate(((0, 1.62, .56), (-20, 1.36, .50), (-40, 1.06, .44))):    # plumas encimadas
                h = vacio(e, (0, .05 * i, 0))
                h.rotation_euler = (0, math.radians(-(a0 + 20 + ga)) if s > 0 else math.radians(180 + a0 + 20 + ga), 0)
                o = pon(_hojita(lar, an, cs[i], material(cs[i], .38, piel=.1, capa=.3), .0), h)
                o.rotation_euler = (math.radians(90), 0, 0)
            self.alas.append((e, s))

    def mover(self, p):
        for e, s in self.alas:
            e.rotation_euler = (0, math.radians(p["ala"] * .9 * -s), math.radians(s * (18 + p["ala"] * 1.5)))


CLASES = {"enty": Enty, "lumi": Lumi, "nubi": Nubi, "tito": Tito, "kiki": Kiki}
