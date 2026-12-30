"""Las personas y los uniformes de la vida real en el laboratorio 3D (ver sports/lab3d.py), con las mismas fichas del 2D
(`data/sports/reparto.json`, que lee sports/reales.py): SM pidió el 26 dic que lo que el guion nombra se vea como fue.

Quien tiene ficha lo actúa Snow: aquí se le cambia el tono de piel, la cara, el peinado, la barba, los lentes, la gorra y el
uniforme (rayas, mangas, cuello, tirantes, suéter, saco…). Todo se arma sobre el actor en reposo y se mueve con su
esqueleto. Sin escudos, marcas ni patrocinadores, igual que en el 2D. No es un retrato exacto: es la misma caricatura.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

from sports import lab3d, pelo_lab3d
from sports import ropa_lab3d as R

CENTRO = Vector((0, 0.0, 1.66))                   # el centro del cráneo de Snow en reposo (metros)
MANGA = 0.163                                     # de aquí hacia afuera, la playera es manga
CINTURA = 0.93
COSTADO = 0.098                                   # de aquí a la manga, el costado de la playera
FRANJA = (0.004, 0.011, 1.345, lab3d.FRANJAS)     # las del hombro: dónde empieza la primera (hacia la espalda), su ancho, de qué altura para arriba y cuántas


def lineal(c: str) -> tuple:
    """«#rrggbb» a color lineal, un poco más vivo: la película AgX lava los colores."""
    c = c.lstrip("#")
    rgb = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    gris = sum(lin) / 3
    return tuple(max(0.004, min(0.93, (gris + (v - gris) * 1.25) * 0.9)) for v in lin)


def _oscuro(c: tuple, k: float = 0.6) -> tuple:
    return tuple(v * k for v in c)


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- materiales

class _Nodos:
    """Cuentas dentro de un material, para dibujar el uniforme con la posición de cada punto de la tela en reposo."""

    def __init__(self, nt):
        self.nt = nt

    def cuenta(self, op: str, a, b=0.0, c=0.0):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for entra, v in zip(n.inputs, (a, b, c)):
            if hasattr(v, "node"):
                self.nt.links.new(v, entra)
            else:
                entra.default_value = v
        return n.outputs[0]

    def menor(self, a, b):
        return self.cuenta("LESS_THAN", a, b)

    def mayor(self, a, b):
        return self.cuenta("GREATER_THAN", a, b)

    def y(self, *partes):
        out = partes[0]
        for p in partes[1:]:
            out = self.cuenta("MULTIPLY", out, p)
        return out

    def o(self, a, b):
        return self.cuenta("MAXIMUM", a, b)

    def atributo(self, nombre: str):
        n = self.nt.nodes.new("ShaderNodeAttribute")
        n.attribute_name = nombre
        return n

    def pinta(self, debajo, color, donde):
        m = self.nt.nodes.new("ShaderNodeMix")
        m.data_type = "RGBA"
        for i, v in ((0, donde), (6, debajo), (7, color)):
            if hasattr(v, "node"):
                self.nt.links.new(v, m.inputs[i])
            else:
                m.inputs[i].default_value = (*v, 1) if i else v
        return m.outputs[2]


def _bsdf(m):
    salida = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    return salida.inputs["Surface"].links[0].from_node


def _propio(o, i: int):
    """Una copia del material de ese hueco: cada persona lleva el suyo."""
    slot = o.material_slots[i]
    slot.material = slot.material.copy()
    return slot.material


def _liso(E, nombre: str, color: tuple, rough: float = 0.6):
    return E.material(f"ficha_{nombre}_" + "_".join(f"{c:.3f}" for c in color), color, rough)


def piel(act, color: tuple) -> None:
    """El tono de piel de la ficha, sin perder lo que trae pintado el actor (labios, mejillas, sombras)."""
    hechos = {}
    for o in act.mallas:
        for i, slot in enumerate(o.material_slots):
            m = slot.material
            if not m or ".skin" not in m.name or not m.node_tree:
                continue
            if m.name in hechos:
                slot.material = hechos[m.name]
                continue
            b = _bsdf(m)
            if b.type != "BSDF_PRINCIPLED" or not b.inputs["Base Color"].is_linked:
                continue
            viejo, m = m.name, _propio(o, i)
            hechos[viejo] = m
            nt = m.node_tree
            entra = _bsdf(m).inputs["Base Color"]
            div = nt.nodes.new("ShaderNodeVectorMath")
            div.operation = "DIVIDE"
            div.inputs[1].default_value = PIEL_SNOW
            nt.links.new(entra.links[0].from_socket, div.inputs[0])
            tope = nt.nodes.new("ShaderNodeVectorMath")
            tope.operation = "MINIMUM"
            tope.inputs[1].default_value = (1.25, 1.2, 1.2)
            nt.links.new(div.outputs[0], tope.inputs[0])
            por = nt.nodes.new("ShaderNodeVectorMath")
            por.operation = "MULTIPLY"
            por.inputs[1].default_value = color
            nt.links.new(tope.outputs[0], por.inputs[0])
            nt.links.new(por.outputs[0], entra)


def labios(act, tono: tuple) -> None:
    """Los labios traen su propio material, del café del actor: a los de piel clara les quedaban casi negros."""
    color = tuple(a * b + c for a, b, c in zip(tono, (0.82, 0.55, 0.55), (0.05, 0.006, 0.008)))
    for o in act.mallas:
        for i, slot in enumerate(o.material_slots):
            if slot.material and "_lip" in slot.material.name:
                m = bpy.data.materials.new("ficha_labio")
                m.use_nodes = True
                b = m.node_tree.nodes["Principled BSDF"]
                b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*color, 1), 0.42
                slot.material = m


PIEL_SNOW = (0.30, 0.13, 0.065)                   # el tono medio de la piel del actor (lineal)


# ---------------------------------------------------------------- uniforme

def _orillas(o) -> list:
    """Las orillas abiertas de una prenda (cuello, puños, bastilla), cada una como lista de puntos."""
    from collections import Counter
    cuantas = Counter(e for p in o.data.polygons for e in p.edge_keys)
    papa = {}

    def raiz(i):
        while papa.setdefault(i, i) != i:
            i = papa[i]
        return i
    for (i, j), n in cuantas.items():
        if n == 1:
            papa[raiz(i)] = raiz(j)
    grupos = {}
    for i in list(papa):
        grupos.setdefault(raiz(i), []).append(o.data.vertices[i].co.copy())
    return list(grupos.values())


def _medidas(o, cuello: list, punos: list) -> None:
    """Guarda en la tela dónde está cada punto en reposo y qué tan lejos queda del cuello y de los puños."""
    me = o.data
    a = me.attributes.new("reposo", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", [v for p in me.vertices for v in p.co])
    for nombre, pts in (("d_cuello", cuello), ("d_puno", punos)):
        # también a media arista: medido solo a los vértices, el ribete salía en ondas
        pts = pts + [a.lerp(b, k / 5) for i, a in enumerate(pts) for b in pts[:i] if (a - b).length < 0.04 for k in range(1, 5)]
        a = me.attributes.new(nombre, "FLOAT", "POINT")
        a.data.foreach_set("value", [min(((p.co - q).length for q in pts), default=1.0) for p in me.vertices])


def _pintar_playera(m, u: dict) -> None:
    """El uniforme pintado sobre la tela del actor (que conserva su tejido y sus arrugas)."""
    nt = m.node_tree
    N = _Nodos(nt)
    b = _bsdf(m)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(N.atributo("reposo").outputs["Vector"], sep.inputs[0])
    x, y, z = sep.outputs
    ax = N.cuenta("ABSOLUTE", x)
    tronco = N.menor(ax, MANGA)
    col = color = lineal(u["color"])
    c2 = lineal(u.get("color2", "#f7f7f5"))
    patron, tipo, n, w = u.get("patron", ""), u.get("tipo", "playera"), int(u.get("rayas", 3)), 0.152

    def franja(v, a, b_):
        return N.y(N.mayor(v, a), N.menor(v, b_))
    donde = None
    if patron == "rayas":
        paso = 2 * w / (2 * n + 1)
        donde = N.y(tronco, N.mayor(N.cuenta("PINGPONG", N.cuenta("DIVIDE", N.cuenta("ADD", x, w - paso / 2), paso), 1.0), 0.5))
    elif patron == "rayas_finas":
        donde = N.menor(N.cuenta("PINGPONG", N.cuenta("DIVIDE", x, w / n), 1.0), 0.075)
    elif patron == "aros":
        paso = 0.5 / (2 * n + 1)
        donde = N.y(tronco, N.mayor(N.cuenta("PINGPONG", N.cuenta("DIVIDE", N.cuenta("ADD", z, -0.9 - paso / 2), paso), 1.0), 0.5))
    elif patron == "franja":
        donde = N.y(tronco, N.menor(N.cuenta("ABSOLUTE", N.cuenta("MULTIPLY_ADD", x, 1.35, N.cuenta("ADD", z, -1.16))), 0.06))
    elif patron == "franja_pecho":
        donde = N.y(tronco, franja(z, 1.13, 1.25))
    elif patron == "mitades":
        donde = N.y(tronco, N.mayor(x, 0.0))
    elif patron == "hombros":
        donde = N.y(tronco, N.o(N.mayor(z, 1.33), franja(z, 0.93, 0.985)))
    elif patron == "cuadros":
        lados = [N.mayor(N.cuenta("PINGPONG", N.cuenta("DIVIDE", N.cuenta("ADD", v, d), 0.055), 1.0), 0.5) for v, d in ((x, 1.0), (z, 0.0))]
        donde = N.y(tronco, N.cuenta("ABSOLUTE", N.cuenta("SUBTRACT", *lados)))
    if donde is not None:
        col = N.pinta(col, c2, donde)
    if u.get("manga"):
        col = N.pinta(col, lineal(u["manga"]), N.mayor(ax, MANGA))
    if u.get("costados"):                         # los paneles de los costados, de la axila a la cintura, con sus rayitas
        lado = N.y(tronco, N.mayor(ax, COSTADO))
        col = N.pinta(col, lineal(u["costados"]), lado)
        if u.get("raya_costado"):
            for a in (COSTADO + 0.009, COSTADO + 0.019):
                col = N.pinta(col, lineal(u["raya_costado"]), N.y(tronco, franja(ax, a, a + 0.004)))
    if u.get("franjas"):                          # las franjas del hombro: por arriba, del cuello a la orilla de la manga
        arriba = N.y(N.mayor(ax, 0.075), N.mayor(z, FRANJA[2]))
        for k in range(FRANJA[3]):
            a = FRANJA[0] + k * FRANJA[1] * 2
            col = N.pinta(col, lineal(u["franjas"]), N.y(arriba, franja(y, a, a + FRANJA[1])))
    frente = N.menor(y, 0.0)
    if tipo == "beisbol":                         # abierta al frente: el vivo a los lados del cierre y los botones
        vivo = lineal(u.get("cuello") or "#16161c")
        col = N.pinta(col, _oscuro(color, 0.45), N.y(frente, N.menor(ax, 0.0022)))
        col = N.pinta(col, vivo, N.y(frente, franja(ax, 0.013, 0.0165)))
        alto = N.cuenta("PINGPONG", N.cuenta("ADD", z, -1.0), 0.034)
        boton = N.cuenta("SQRT", N.cuenta("ADD", N.cuenta("MULTIPLY", N.cuenta("ADD", x, 0.0065), N.cuenta("ADD", x, 0.0065)), N.cuenta("MULTIPLY", alto, alto)))
        col = N.pinta(col, (0.5, 0.5, 0.48), N.y(frente, N.menor(boton, 0.0048)))
    if tipo == "saco":                            # camisa, corbata y solapas
        abre = N.cuenta("MULTIPLY", N.cuenta("ADD", z, -1.13), 0.23)
        camisa = N.y(frente, N.menor(ax, abre))
        col = N.pinta(col, _oscuro(color, 0.3), N.y(frente, N.menor(N.cuenta("ABSOLUTE", N.cuenta("SUBTRACT", ax, N.cuenta("ADD", abre, 0.034))), 0.0016), N.mayor(z, 1.16)))
        col = N.pinta(col, _oscuro(color, 0.72), N.y(frente, N.menor(ax, N.cuenta("ADD", abre, 0.032)), N.mayor(z, 1.16)))
        col = N.pinta(col, (0.8, 0.79, 0.74), camisa)
        nudo = N.cuenta("MAXIMUM", N.cuenta("MULTIPLY_ADD", z, -0.05, 0.079), 0.0)
        col = N.pinta(col, c2, N.y(camisa, N.menor(ax, N.cuenta("ADD", nudo, 0.0))))
        col = N.pinta(col, _oscuro(color, 0.3), N.y(frente, N.menor(ax, 0.0018), N.menor(z, 1.13)))
        alto = N.cuenta("PINGPONG", N.cuenta("ADD", z, -1.09), 0.06)
        boton = N.cuenta("SQRT", N.cuenta("ADD", N.cuenta("MULTIPLY", N.cuenta("ADD", x, 0.014), N.cuenta("ADD", x, 0.014)), N.cuenta("MULTIPLY", alto, alto)))
        col = N.pinta(col, _oscuro(color, 0.25), N.y(frente, N.menor(boton, 0.007), N.menor(z, 1.12)))
    elif u.get("cuello"):
        ancho = 0.012 if tipo == "beisbol" else 0.017
        col = N.pinta(col, lineal(u["cuello"]), N.menor(N.atributo("d_cuello").outputs["Fac"], ancho))
        if tipo == "tirantes":
            col = N.pinta(col, lineal(u["cuello"]), N.mayor(N.atributo("fuera").outputs["Fac"], -0.011))
    if tipo == "tirantes":
        nt.links.new(N.menor(N.atributo("fuera").outputs["Fac"], 0.0), b.inputs["Alpha"])
    if u.get("puno"):
        # por lo que falta para la punta de la manga: la orilla abierta de la tela queda doblada por dentro, más arriba, y medido
        # desde ahí el puño salía como una mancha a media manga
        col = N.pinta(col, lineal(u["puno"]), N.mayor(ax, u.get("punta_manga", 0.3) - 0.016))
    entra = b.inputs["Base Color"]
    for enlace in list(entra.links):
        nt.links.remove(enlace)
    if hasattr(col, "node"):
        nt.links.new(col, entra)
    else:
        entra.default_value = (*col, 1)


def _de_un_color(o, i: int, color: tuple, rough: float | None = None) -> None:
    m = _propio(o, i)
    b = _bsdf(m)
    for enlace in list(b.inputs["Base Color"].links):
        m.node_tree.links.remove(enlace)
    b.inputs["Base Color"].default_value = (*color, 1)
    if rough is not None:
        for enlace in list(b.inputs["Roughness"].links):
            m.node_tree.links.remove(enlace)
        b.inputs["Roughness"].default_value = rough


def _fuera_de_sisa(co) -> float:
    """Positivo en el hombro y el brazo: el tirante mide unos cuatro dedos arriba y la sisa baja en curva hasta la axila."""
    k = max(0.0, min(1.0, (co.z - 1.20) / 0.22))
    return abs(co.x) - (0.160 - 0.022 * _suave(k * 1.6))


def _sisa(camisa) -> None:
    """La playera del actor como camiseta de tirantes: más allá de la sisa la tela no se ve (`fuera`, en _pintar_playera)."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(camisa.data)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if (e.verts[0].co.z + e.verts[1].co.z) / 2 > 1.12], cuts=2, use_grid_fill=True)
    bm.to_mesh(camisa.data)
    bm.free()
    bm = bmesh.new()                                             # lo que queda lejos de la orilla se quita: tapaba la luz
    bm.from_mesh(camisa.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z > 1.1 and _fuera_de_sisa(v.co) > 0.012 for v in f.verts)], context="FACES")
    bm.to_mesh(camisa.data)
    bm.free()
    a = camisa.data.attributes.new("fuera", "FLOAT", "POINT")
    a.data.foreach_set("value", [_fuera_de_sisa(p.co) if p.co.z > 1.1 else -1.0 for p in camisa.data.vertices])


def _cerrar_cuello(act) -> None:
    """El cuerpo y la cabeza del actor son dos mallas que se tocan en los hombros; al bajar los brazos se abría una rendija
    negra (la tapaba la playera). La orilla del cuerpo se prolonga por debajo de la piel del cuello."""
    import bmesh
    cuerpo, cabeza = act.malla("body"), act.malla("head")
    arbol = BVHTree.FromPolygons([v.co for v in cabeza.data.vertices], [p.vertices for p in cabeza.data.polygons])
    bm = bmesh.new()
    bm.from_mesh(cuerpo.data)
    orilla = [e for e in bm.edges if e.is_boundary and all(1.33 < v.co.z < 1.44 for v in e.verts)]
    formas = list(bm.verts.layers.shape.values())
    for paso in (0.014, 0.016, 0.018):
        nuevas = bmesh.ops.extrude_edge_only(bm, edges=orilla)["geom"]
        for v in [g for g in nuevas if isinstance(g, bmesh.types.BMVert)]:
            hacia = Vector((-v.co.x, -0.01 - v.co.y, 0.05)).normalized()
            p, n, _, _ = arbol.find_nearest(v.co + hacia * paso)
            d = p - n * 0.005 - v.co
            v.co += d
            for capa in formas:
                v[capa] = v[capa] + d
        orilla = [g for g in nuevas if isinstance(g, bmesh.types.BMEdge)]
    bm.to_mesh(cuerpo.data)
    bm.free()


def uniforme(E, act, u: dict, deporte: str) -> None:
    """El uniforme de la ficha completo: playera (o suéter, saco, tirantes, sin playera), pantalón o short, medias y zapatos."""
    tipo = u.get("tipo", "playera")
    color = lineal(u["color"])
    camisa, cuerpo, pantalon = act.malla("playera"), act.malla("body"), act.malla("pantalon")
    if tipo in ("torso", "bano", "tirantes"):
        _cerrar_cuello(act)
    if tipo in ("torso", "bano"):
        camisa.hide_render = True
        act.sin_playera = True
        R._tapado(cuerpo, lambda co, ya: ya and co.z < CINTURA - 0.01)
    else:
        orillas = _orillas(camisa)
        punos = [p for g in orillas if abs(sum(q.x for q in g) / len(g)) > 0.12 for p in g]
        cuello = [p for g in orillas if abs(sum(q.x for q in g) / len(g)) < 0.05 and max(q.z for q in g) > 1.3 for p in g]
        if tipo == "tirantes":
            # los hombros al aire: se quita la manga por la sisa, curva, y se ve la piel
            _sisa(camisa)
            R._tapado(cuerpo, lambda co, ya: ya and not (co.z > 1.17 and _fuera_de_sisa(co) > -0.03 or co.z > 1.30))
            g = camisa.vertex_groups.new(name="tirante")          # el tirante va por fuera de la piel del cuello, que lo mordía
            for v in camisa.data.vertices:
                if v.co.z > 1.24:
                    g.add([v.index], _suave((v.co.z - 1.24) / 0.06), "REPLACE")
            d = camisa.modifiers.new("tirante", "DISPLACE")
            d.vertex_group, d.mid_level, d.strength = "tirante", 0.0, 0.009
        _medidas(camisa, cuello, punos)
        _pintar_playera(_propio(camisa, 0), {**u, "punta_manga": max(abs(v.co.x) for v in camisa.data.vertices)})
    if u.get("manga_larga") and tipo not in ("torso", "bano", "tirantes"):
        tela = _liso(E, "manga", lineal(u.get("manga") or u["color"]), 0.8)
        for lado in (1, -1):
            R._capa(act, f"manga_larga{lado}", [((lado * 0.236, 0, 0), (lado, 0, 0)), ((lado * 0.655, 0, 0), (-lado, 0, 0))],
                    lambda co: 0.0065, tela, lado)
    if tipo == "sueter":                          # cuello alto tejido
        R._capa(act, "cuello_alto", [((0, 0, 1.385), (0, 0, 1)), ((0, 0, 1.455), (0, 0, -1)), ((0.1, 0, 0), (-1, 0, 0)), ((-0.1, 0, 0), (1, 0, 0))],
                lambda co: 0.012, _liso(E, "cuello", _oscuro(color, 0.8), 0.85))
    tono = lineal(u.get("pantalon", "#16161c"))
    for i in range(len(pantalon.material_slots)):
        _de_un_color(pantalon, i, tono)
    if tipo == "saco":                            # el saco sigue por debajo de la cintura
        faldon(act, _liso(E, "faldon", color, 0.8))
    zapato = lineal(u.get("zapato") or "#16161c")
    suela = (0.75, 0.75, 0.73) if sum(zapato) < 1.5 else (0.10, 0.10, 0.12)
    if not u.get("largo"):
        R.de_corto(act, deporte if deporte in R.SHORTS else "basquet" if deporte == "hockey" else "futbol", u.get("short") == "corto")
        if u.get("calceta"):
            media = lineal(u["calceta"])
            if sum(abs(a - b) for a, b in zip(media, zapato)) < 0.15 and sum(zapato) > 1.5:      # calceta y tenis blancos: parecían una sola bota
                media = _oscuro(media, 0.55)
            alto = 0.2 if tipo == "tirantes" else 0.54 if deporte == "hockey" else 0.45          # en hockey la media sube hasta el pantalón
            R.medias(act, _liso(E, "media", media, 0.8), alto)
    if u.get("costado_short"):
        _raya_del_short(pantalon, lineal(u["costado_short"]))
    for o in act.mallas:
        if "shoes" in o.name and "deformer" not in o.name:
            for i, slot in enumerate(o.material_slots):
                if slot.material and slot.material.node_tree:
                    _de_un_color(o, i, suela if "bottom" in o.name else zapato, 0.4)
    # el botín de futbol lleva la suela oscura, un tono más clara que el cuero; los tenis, blanca (o negra si son blancos)
    R.suela_aparte(act, (0.26, 0.26, 0.27) if deporte == "futbol" and sum(zapato) < 0.6 else suela)
    act.uniforme = u


def _raya_del_short(pantalon, color: tuple) -> None:
    """La franja de los costados del short, de la cintura a la orilla. Va con el short ya cortado: se lee dónde quedó cada punto."""
    me = pantalon.data
    a = me.attributes.get("reposo") or me.attributes.new("reposo", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", [v for p in me.vertices for v in p.co])
    for slot in pantalon.material_slots:
        nt, b = slot.material.node_tree, _bsdf(slot.material)
        N = _Nodos(nt)
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(N.atributo("reposo").outputs["Vector"], sep.inputs[0])
        x, y, _ = sep.outputs
        donde = N.y(N.mayor(N.cuenta("ABSOLUTE", x), 0.115), N.mayor(y, -0.034), N.menor(y, 0.020))
        entra = b.inputs["Base Color"]
        nt.links.new(N.pinta(tuple(entra.default_value)[:3], color, donde), entra)


def faldon(act, mat) -> None:
    """La parte del saco que cae sobre la cadera: un tubo abierto al frente, pegado a la cintura del pantalón."""
    pantalon = act.malla("pantalon")
    o = pantalon.copy()
    o.data = pantalon.data.copy()
    o.name = "faldon"
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0.8), plane_no=(0, 0, 1), clear_inner=True)
    bm.normal_update()
    for v, d in [(v, v.normal * (0.014 + 0.05 * _suave((0.93 - v.co.z) / 0.13) * 0.35)) for v in bm.verts]:
        v.co += d
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials.clear()
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.material_index, p.use_smooth = 0, True
    b = o.modifiers.new("grueso", "SOLIDIFY")
    b.thickness, b.offset = 0.005, 1.0
    o.modifiers.move(len(o.modifiers) - 1, o.modifiers.find("Subdivision"))
    bpy.context.collection.objects.link(o)
    o.hide_viewport = pantalon.hide_viewport
    act.mallas.append(o)


# ---------------------------------------------------------------- pelo y gorras: una cáscara alrededor del cráneo

VUELTA = 160                                      # los puntos de cada anillo de una cáscara (el último anillo es su orilla)

def _craneo(act):
    mallas = [o for o in act.mallas if o.name.startswith("GEO-snow_head_helper")]
    return BVHTree.FromPolygons([v.co for v in mallas[0].data.vertices], [p.vertices for p in mallas[0].data.polygons])


def _interpola(tabla: list, x: float) -> float:
    if x <= tabla[0][0]:
        return tabla[0][1]
    for (a, va), (b, vb) in zip(tabla, tabla[1:]):
        if x <= b:
            return va + (vb - va) * _suave((x - a) / (b - a))
    return tabla[-1][1]


def _cascara(act, nombre: str, mat, grueso, largo: float = 150.0, minimo=None, pinta=None, anillos: int = 90):
    """Una malla que envuelve la cabeza: `grueso(ángulo, punto del cráneo)` metros por fuera (negativo = adentro, no se ve).
    El ángulo va de 0 (al frente) a ±180 (la nuca). Baja `largo` grados desde la coronilla, en `anillos` anillos de VUELTA
    puntos. `minimo(ángulo, z)`: qué tan lejos del eje cae el pelo largo. `pinta(ángulo, punto del cráneo)`: dónde lee el
    material la hebra de ese punto y qué tan en el lomo de su mechón está (`pelo_lab3d`); quedan en la malla, en los
    atributos "hebra" y "mechon"."""
    arbol = _craneo(act)
    nf, nt = VUELTA, anillos
    verts, caras, pintado = [], [], []
    for i in range(nt + 1):
        th = math.radians(1.0 + (largo - 1.0) * i / nt)
        for k in range(nf):
            fi = 2 * math.pi * k / nf
            d = Vector((math.sin(th) * math.sin(fi), -math.sin(th) * math.cos(fi), math.cos(th)))
            p = arbol.ray_cast(CENTRO, d)[0] or CENTRO + d * 0.11
            grados = math.degrees(fi if fi <= math.pi else fi - 2 * math.pi)
            v = p + d * grueso(grados, p)
            if minimo:
                v = minimo(grados, p, v)
            if pinta:
                pintado.append(pinta(grados, p))
            verts.append(v)
    for i in range(nt):
        for k in range(nf):
            a, b = i * nf + k, i * nf + (k + 1) % nf
            caras.append((a, a + nf, b + nf, b))
    caras.append(tuple(range(nf)))
    o = _a_la_cabeza(act, R._objeto(nombre, [(verts, caras, mat)]))
    if pinta and len(o.data.vertices) == len(pintado):      # si la malla cambió al armarse, PELO_DE_UNA_PIEZA lo dice
        hebra = o.data.attributes.new("hebra", "FLOAT_VECTOR", "POINT")
        hebra.data.foreach_set("vector", [c for lugar, _ in pintado for c in lugar])
        mechon = o.data.attributes.new("mechon", "FLOAT", "POINT")
        mechon.data.foreach_set("value", [lomo for _, lomo in pintado])
    return o


def _a_la_cabeza(act, o):
    g = o.vertex_groups.new(name="DEF-Head")
    g.add(range(len(o.data.vertices)), 1.0, "REPLACE")
    o.parent = act.rig
    w = o.modifiers.new("esqueleto", "ARMATURE")
    w.object = act.rig
    act.puesto = getattr(act, "puesto", []) + [o]
    return o


# dónde empieza el pelo (altura en metros) según el ángulo desde el frente: frente, sien, patilla, atrás de la oreja, nuca
LINEA = {"corto": [(0, 1.732), (35, 1.728), (58, 1.700), (74, 1.640), (88, 1.625), (110, 1.655), (130, 1.60), (180, 1.545)],
         "entradas": [(0, 1.757), (22, 1.768), (42, 1.772), (60, 1.735), (76, 1.645), (88, 1.628), (110, 1.655), (130, 1.60), (180, 1.545)],
         "largo": [(0, 1.728), (35, 1.715), (55, 1.68), (70, 1.60), (85, 1.50), (110, 1.44), (180, 1.42)]}


def _material_pelo(E, nombre: str, color: tuple, rough: float = 0.55):
    return _liso(E, f"pelo_{nombre}", tuple(max(0.006, c) for c in color), rough)


def _material_de_hebras(E, estilo: str, color: tuple):
    """El material de un peinado (lista de SM, 15: se veía de una pieza): hebras claras y oscuras del color de la ficha, que
    el material lee de la malla (atributo "hebra": lo mismo a lo largo de cada hebra), el surco entre dos mechones más
    oscuro (atributo "mechon") y la aspereza por hebra, para que el brillo no vaya parejo. Los números, por familia de
    peinados, en `pelo_lab3d.PINTA`."""
    p = pelo_lab3d.PINTA[pelo_lab3d.familia(estilo)]
    color = tuple(max(0.006, c) for c in color)
    m = E.material(f"ficha_pelo_{estilo}_" + "_".join(f"{c:.3f}" for c in color), color, max(p["aspera"]))
    nt = m.node_tree
    n, bsdf = _Nodos(nt), _bsdf(m)
    lugar, lomo = n.atributo("hebra").outputs["Vector"], n.atributo("mechon").outputs["Fac"]

    def ruido(escala: float, detalle: float):
        t = nt.nodes.new("ShaderNodeTexNoise")
        t.noise_dimensions = "3D"
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = escala, detalle
        nt.links.new(lugar, t.inputs["Vector"])
        return t.outputs[0]
    revuelto = n.cuenta("ADD", n.cuenta("MULTIPLY", ruido(p["gruesa"], 1.0), 0.5), n.cuenta("MULTIPLY", ruido(p["fina"], 2.0), 0.5))
    corte = nt.nodes.new("ShaderNodeMapRange")           # de la mancha suave del ruido a hebras que se distinguen
    corte.interpolation_type = "SMOOTHSTEP"
    nt.links.new(revuelto, corte.inputs[0])
    corte.inputs[1].default_value, corte.inputs[2].default_value = 0.35, 0.65
    hebra = corte.outputs[0]
    pintado = n.pinta(tuple(c * p["oscuro"] for c in color), tuple(min(0.95, c * p["claro"]) for c in color), hebra)
    pintado.node.name = "hebras_color"
    hondo = nt.nodes.new("ShaderNodeVectorMath")         # el fondo del surco, más oscuro
    hondo.operation = "SCALE"
    nt.links.new(pintado, hondo.inputs[0])
    nt.links.new(n.cuenta("ADD", n.cuenta("MULTIPLY", lomo, 1 - p["sombra"]), p["sombra"]), hondo.inputs["Scale"])
    nt.links.new(hondo.outputs["Vector"], bsdf.inputs["Base Color"])
    aspera = nt.nodes.new("ShaderNodeMapRange")          # la hebra clara brilla más que la oscura
    aspera.name = "hebras_aspera"
    nt.links.new(hebra, aspera.inputs[0])
    aspera.inputs[3].default_value, aspera.inputs[4].default_value = p["aspera"][1], p["aspera"][0]
    nt.links.new(aspera.outputs[0], bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = p["brillo"]
    if p["relieve"]:
        alza = nt.nodes.new("ShaderNodeBump")
        alza.inputs["Strength"].default_value, alza.inputs["Distance"].default_value = p["relieve"], 0.003
        nt.links.new(revuelto, alza.inputs["Height"])
        nt.links.new(alza.outputs[0], bsdf.inputs["Normal"])
    return m


def _viene_de(entrada, nombre: str) -> bool:
    """Si a esa entrada de un material le llega, por donde sea, lo que lee el atributo `nombre` de la malla."""
    vistos, cola = set(), [entrada]
    while cola:
        for liga in cola.pop().links:
            nodo = liga.from_node
            if nodo.as_pointer() in vistos:
                continue
            vistos.add(nodo.as_pointer())
            if nodo.type == "ATTRIBUTE" and nodo.attribute_name == nombre:
                return True
            cola += list(nodo.inputs)
    return False


def pelo_de_una_pieza(act) -> list:
    """`[(peinado, lo que le falta)]` de los peinados de ficha que lleva el actor y se ven de una pieza (PELO_DE_UNA_PIEZA),
    leído de la malla y del material como quedaron, no de lo que se pidió."""
    out = []
    for o in getattr(act, "puesto", []):
        if not o.name.startswith("pelo_ficha"):
            continue
        dato = o.data.attributes.get("hebra")
        m = o.data.materials[0] if o.data.materials else None
        bsdf = _bsdf(m) if m is not None and m.node_tree else None
        hebras, contraste, aspera = False, 1.0, (0.0, 0.0)
        if bsdf is not None:
            lugares = {tuple(round(c, 3) for c in dato.data[i].vector) for i in range(0, len(dato.data), 97)} if dato else set()
            hebras = len(lugares) > 1 and _viene_de(bsdf.inputs["Base Color"], "hebra")
            mezcla = m.node_tree.nodes.get("hebras_color")
            if mezcla is not None and hebras:
                oscuro, claro = (sum(mezcla.inputs[i].default_value[:3]) for i in (6, 7))
                contraste = claro / max(oscuro, 1e-9)
            entra = bsdf.inputs["Roughness"]
            rango = entra.links[0].from_node if entra.links else None
            aspera = (rango.inputs[4].default_value, rango.inputs[3].default_value) if rango is not None and rango.type == "MAP_RANGE" \
                else (entra.default_value, entra.default_value)
        le_falta = pelo_lab3d.falta(hebras, contraste, aspera)
        if le_falta:
            out.append((o.name, le_falta))
    return out


def cabeza_abierta(act) -> list:
    """`[(peinado, lo que le falta)]` de los peinados de ficha que dejan la cabeza abierta (CABEZA_ABIERTA): la orilla de un
    peinado corto al aire, en vez de meterse en la cabeza al pasar su línea de pelo, o cuero cabelludo que el actor sigue
    escondiendo debajo. Medido en las mallas como quedaron (en reposo), no en lo que se pidió."""
    cascaras = [o for o in getattr(act, "puesto", []) if o.name.startswith("pelo_ficha")]
    if not cascaras:
        return []
    cuerpo = act.malla("body")
    escondidos = sum(1 for i in R._escondidos(cuerpo) if cuerpo.data.vertices[i].co.z > pelo_lab3d.CUERO)
    arbol, out = _craneo(act), []
    for o in cascaras:
        orilla = None
        if not o.get("suelto"):
            orilla = -1.0
            for v in list(o.data.vertices)[-VUELTA:]:
                p, n, _, d = arbol.find_nearest(v.co)
                orilla = max(orilla, d if (v.co - p).dot(n) > 0 else -d)
        le_falta = pelo_lab3d.abierta(orilla, escondidos)
        if le_falta:
            out.append((o.name, le_falta))
    return out


def peinado(E, act, estilo: str, color: tuple, bajo_gorra: float | None = None) -> None:
    """El peinado de la ficha (los mismos nombres del 2D), esculpido en mechones como el pelo de los actores y pintado con
    hebras que corren por donde van esos mechones (`pelo_lab3d.rumbo`, la misma cuenta para esculpir y para pintar)."""
    for o in act.mallas:
        if o.name.startswith("GEO-snow-hair"):
            o.hide_render = True
    # la cabeza entera debajo del peinado: el actor esconde el cuero cabelludo porque su propio pelo lo tapa; con el de la
    # ficha, por donde no lo tapaba (la nuca de los cortos, la coronilla del calvo, las entradas) se veía el hueco
    R._tapado(act.malla("body"), lambda co, ya: ya and co.z < pelo_lab3d.CUERO)
    corta = pelo_lab3d.anillos(pelo_lab3d.NUCA)          # la cáscara de un peinado corto baja hasta pasar su línea en la nuca
    rizos = estilo in pelo_lab3d.RIZOS

    def rizo(q: Vector) -> float:                        # el lomo de cada rizo: 1 arriba, 0 en el hueco entre dos
        n = noise.voronoi((q.normalized() * (4.3 if estilo != "afro" else 5)), distance_metric="DISTANCE")[0][0]
        return 1 - min(1.0, n * 1.5) ** 2

    def mechon(g: float, q: Vector) -> float:            # mechones: lomos redondos con su hendidura, por donde corre la hebra
        return pelo_lab3d.surco(*pelo_lab3d.rumbo(estilo, g, tuple(q)))

    def pinta(g: float, p: Vector) -> tuple:
        q = p - CENTRO
        lomo = rizo(q) if rizos else 1.0 if estilo in pelo_lab3d.AL_RAS else mechon(g, q)
        return pelo_lab3d.donde(estilo, g, tuple(q)), lomo
    if estilo == "rasurado":                      # al ras: la sombra del pelo sobre el cráneo
        _cascara(act, "pelo_ficha", _material_de_hebras(E, estilo, color), lambda g, p: pelo_lab3d.al_ras(p.z - _interpola(LINEA["corto"], abs(g))),
                 pelo_lab3d.NUCA, None, pinta, corta)
        return
    largo = estilo in ("melena", "rizado_largo", "largo")
    linea = LINEA["largo" if largo else "entradas" if estilo in ("entradas", "calvo") else "corto"]

    def grueso(g: float, p: Vector) -> float:
        a = abs(g)
        alto = p.z - _interpola(linea, a)
        if estilo == "calvo":
            alto = min(alto, 1.735 - p.z + 0.012 * math.sin(a / 14))
        borde = _suave((alto + 0.002) / 0.02)
        if alto < -0.004:
            return -0.012 + (0.0 if largo else pelo_lab3d.hondo(alto))
        arriba = _suave((p.z - 1.68) / 0.08)
        q = p - CENTRO
        if estilo == "rapado":
            t = 0.0035
        elif estilo == "calvo":
            t = 0.010 + 0.002 * mechon(g, q)
        elif rizos:
            base = {"rizado": 0.014, "rizado_largo": 0.024, "afro": 0.05}[estilo]
            t = base * (0.75 + 0.5 * arriba) + 0.020 * rizo(q)
        elif estilo == "peinado_atras":
            t = 0.007 + 0.014 * arriba + 0.0035 * mechon(g, q) * arriba
        elif estilo == "raya":
            corte = math.atan2(q.x - 0.045, q.z + 0.03)                # la raya, a su izquierda
            t = 0.007 + 0.017 * arriba * _suave(0.15 + abs(corte) / 0.22) + 0.0035 * mechon(g, q) * arriba
            t -= 0.012 * arriba * math.exp(-(corte / 0.05) ** 2)
        elif estilo == "cresta":
            centro = _suave(1.25 - abs(p.x) / 0.05) * arriba
            t = 0.004 + centro * (0.024 + 0.012 * noise.noise(q * 60) + 0.008 * mechon(g, q))
        elif estilo in ("melena", "largo"):
            t = 0.016 + 0.008 * arriba + 0.004 * mechon(g, q)
        else:                                                              # corto, entradas
            t = 0.008 + 0.009 * arriba + 0.0035 * mechon(g, q)
        if bajo_gorra is not None and p.z > bajo_gorra - 0.012:
            t = min(t, 0.004)
        return t * borde - 0.012 * (1 - borde)

    def cae(g: float, p: Vector, v: Vector) -> Vector:
        """El pelo largo baja derecho desde la sien y la nuca, por encima de las orejas, en vez de pegarse al cuello."""
        a = abs(g)
        if a < 66 or p.z > 1.70:
            return v
        baja = _suave((a - 66) / 30)
        eje = Vector((v.x, v.y - 0.0, 0))
        radio = {"rizado_largo": 0.150}.get(estilo, 0.128 if bajo_gorra is None else 0.121)
        punta = _suave((v.z - 1.44) / 0.05)
        onda = 0.010 * noise.noise(v * 34) * punta if rizos else 0.004 * pelo_lab3d.surco(math.radians(g), 15)
        r = max(eje.length, (radio + onda) * (0.72 + 0.28 * punta))
        w = baja * _suave((1.70 - p.z) / 0.03)
        nuevo = eje.normalized() * (eje.length * (1 - w) + r * w)
        return Vector((nuevo.x, nuevo.y, v.z))
    o = _cascara(act, "pelo_ficha", _material_de_hebras(E, estilo, color), grueso, 128.0 if largo else pelo_lab3d.NUCA, cae if largo else None,
                 pinta, 90 if largo else corta)
    o["suelto"] = bool(largo)                            # el pelo largo cuelga suelto: su orilla no se mete en la cabeza


def cejas(E, act, color: tuple, grosor: float) -> None:
    o = act.malla("eyebrows")
    o.data.materials.clear()
    o.data.materials.append(_material_pelo(E, "ceja", _oscuro(color, 0.8), 0.6))
    vs, mueve = o.data.vertices, []
    for lado in (1, -1):
        suyos = [v for v in vs if v.co.x * lado > 0]
        for v in suyos:
            cerca = [q.co.z for q in suyos if abs(q.co.x - v.co.x) < 0.008]
            m = (min(cerca) + max(cerca)) / 2
            mueve.append((v, m + (v.co.z - m) * min(1.6, 0.85 * grosor)))
    for v, z in mueve:
        v.co.z = z


# ---------------------------------------------------------------- barba y bigote: la piel de la cara, engrosada

def _dentro(px: float, pz: float, poli: list) -> float:
    """Distancia (en metros) a la orilla del polígono; positiva adentro."""
    d, dentro = 9.0, False
    n = len(poli)
    for i in range(n):
        (x1, z1), (x2, z2) = poli[i], poli[(i + 1) % n]
        dx, dz = x2 - x1, z2 - z1
        t = max(0.0, min(1.0, ((px - x1) * dx + (pz - z1) * dz) / (dx * dx + dz * dz)))
        d = min(d, math.hypot(px - x1 - t * dx, pz - z1 - t * dz))
        if (z1 > pz) != (z2 > pz) and px < (x2 - x1) * (pz - z1) / (z2 - z1) + x1:
            dentro = not dentro
    return d if dentro else -d


# en la cara desenrollada: x = distancia del centro de la cara (metros), z = altura; la mitad de un lado
BIGOTE = [(-0.01, 1.571), (0.016, 1.573), (0.036, 1.565), (0.052, 1.548), (0.050, 1.538), (0.034, 1.549), (0.014, 1.555), (-0.01, 1.553)]
BIGOTE_FINO = [(-0.01, 1.563), (0.016, 1.564), (0.040, 1.555), (0.041, 1.551), (0.016, 1.556), (-0.01, 1.555)]
BARBA = [(-0.01, 1.576), (0.02, 1.576), (0.046, 1.566), (0.062, 1.562), (0.090, 1.585), (0.106, 1.625), (0.128, 1.625), (0.132, 1.55),
         (0.110, 1.47), (0.06, 1.425), (-0.01, 1.42)]
BOCA = [(-0.02, 1.552), (0.02, 1.552), (0.040, 1.545), (0.043, 1.538), (0.034, 1.527), (0.016, 1.521), (-0.02, 1.520)]
PERILLA = [(-0.01, 1.512), (0.02, 1.512), (0.026, 1.49), (0.018, 1.455), (-0.01, 1.45)]


def barba(E, act, estilo: str, color: tuple, tono_piel: tuple) -> None:
    """Barba, bigote o perilla: una capa de la malla de la cara, así sigue a la boca cuando sonríe o habla."""
    if not estilo:
        return
    zonas = {"bigote": [(BIGOTE, 0.013)], "bigote_fino": [(BIGOTE_FINO, 0.005)], "perilla": [(BIGOTE_FINO, 0.006), (PERILLA, 0.012)],
             "barba": [(BARBA, 0.012)], "barba_larga": [(BARBA, 0.015)], "sombra": [(BARBA, 0.0016)]}[estilo]
    cabeza = act.malla("head")
    o = cabeza.copy()
    o.data = cabeza.data.copy()
    o.name = "barba_ficha"
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)

    def plano(co) -> tuple:
        return abs(math.atan2(co.x, -(co.y - 0.02))) * 0.105, co.z

    def cerca(co) -> float:
        x, z = plano(co)
        m = max(_dentro(x, z, poli) for poli, _ in zonas)
        return min(m, -_dentro(x, z, BOCA)) if estilo in ("barba", "barba_larga", "sombra") else m
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(cerca(v.co) < -0.03 for v in f.verts) or f.calc_center_median().y > 0.05], context="FACES")
    for _ in range(2):
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.004], cuts=1, use_grid_fill=True)
    bm.normal_update()
    formas = list(bm.verts.layers.shape.values())
    mueve = []
    for v in bm.verts:
        x, z = plano(v.co)
        t = max(g * _suave((_dentro(x, z, poli) + 0.001) / (0.004 if g < 0.006 else 0.009)) for poli, g in zonas)
        d = cerca(v.co)
        if d < 0.001:
            t = -0.004
        elif estilo != "sombra":
            t *= 0.82 + 0.3 * abs(math.sin(230 * x + 40 * z))                    # mechones que bajan
        sale = v.normal * t
        if estilo == "barba_larga":                                          # cae hacia el pecho
            k = _suave((1.53 - v.co.z) / 0.06) * _suave((0.075 - x) / 0.05) * (d > 0.001)
            sale += Vector((0, -0.02 * k, -0.085 * k))
        mueve.append((v, sale))
    for v, d in mueve:
        v.co += d
        for capa in formas:
            v[capa] = v[capa] + d
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials.clear()
    o.data.materials.append(_material_pelo(E, "barba", color if estilo != "sombra" else tuple(0.35 * a + 0.65 * b * 0.6 for a, b in zip(color, tono_piel)), 0.7))
    for p in o.data.polygons:
        p.material_index, p.use_smooth = 0, True
    bpy.context.collection.objects.link(o)
    o.hide_viewport = cabeza.hide_viewport
    act.mallas.append(o)


# ---------------------------------------------------------------- lentes y gorras

def lentes(E, act, forma: str) -> None:
    """Armazón delgado con cristales casi transparentes, apoyado en la nariz y en las orejas."""
    ojos = [v.co for v in act.malla("eyes").data.vertices if v.co.x > 0]
    cx = (min(p.x for p in ojos) + max(p.x for p in ojos)) / 2
    cz = (min(p.z for p in ojos) + max(p.z for p in ojos)) / 2
    y = min(p.y for p in ojos) - 0.024
    v, f, n = [], [], 48
    a, b, e = (0.035, 0.034, 1.0) if forma == "redondos" else (0.038, 0.028, 0.55)

    def pt(sx, t, k=1.0):
        c, s_ = math.cos(t), math.sin(t)
        x = sx * cx + a * k * math.copysign(abs(c) ** e, c)
        return Vector((x, y + 0.30 * max(0.0, abs(x) - 0.03) ** 1.3, cz + b * k * math.copysign(abs(s_) ** e, s_)))
    vidrio = []
    for sx in (-1, 1):
        aro = [pt(sx, 2 * math.pi * k / n) for k in range(n)]
        R._tubo_cerrado(v, f, aro, [(p - Vector((sx * cx, p.y, cz))).normalized() for p in aro], 0.0022, 0.0022, [Vector((0, -1, 0))] * n)
        vidrio.append((aro, [tuple(range(n))]))
        lado = [Vector((sx * (cx + a + (0.112 - cx - a) * k / 8), pt(sx, 0 if sx > 0 else math.pi).y + (0.0 - y) * _suave(k / 8), cz + 0.004)) for k in range(9)]
        R._tubo_cerrado(v, f, lado, [Vector((sx, 0, 0))] * 9, 0.0022, 0.0018, [Vector((0, 0, 1))] * 9, cerrado=False)
    puente = [Vector((q * (cx - a * 0.97), y + 0.001 - 0.004 * (1 - q * q), cz + 0.006 + 0.006 * (1 - q * q))) for q in (-1, -0.6, -0.2, 0.2, 0.6, 1)]
    R._tubo_cerrado(v, f, puente, [Vector((0, -1, 0))] * 6, 0.0022, 0.0022, [Vector((0, 0, 1))] * 6, cerrado=False)
    cristal = E.material("ficha_cristal", (0.8, 0.9, 1.0), 0.05)
    cristal.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.04
    _a_la_cabeza(act, R._objeto("lentes", [(v, f, _liso(E, "armazon", (0.03, 0.025, 0.02), 0.3)), *[(p, c, cristal) for p, c in vidrio]]))


def mascara_portero(E, act) -> None:
    """La máscara de portero de 1959: fibra de vidrio pegada a la cara, con los ojos y la boca recortados y sus correas. Es una
    sola cáscara, un poco por fuera de la cara y sin la forma exacta de la nariz (era un molde grueso hecho en casa)."""
    cabeza, ojos = act.malla("head"), [v.co for v in act.malla("eyes").data.vertices]
    arbol = BVHTree.FromPolygons([v.co for v in cabeza.data.vertices], [p.vertices for p in cabeza.data.polygons])
    der = [p for p in ojos if p.x > 0]
    cx, cz = (min(p.x for p in der) + max(p.x for p in der)) / 2, (min(p.z for p in der) + max(p.z for p in der)) / 2
    alto, bajo = cz + 0.072, min(z for _, z in PERILLA) - 0.012
    n, m, rumbo = 120, 130, []
    radios = [[0.0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        z = bajo + (alto - bajo) * i / m
        for k in range(n + 1):
            g = math.radians(-84 + 168 * k / n)
            d = Vector((math.sin(g), -math.cos(g), 0))
            q = arbol.ray_cast(Vector((0, 0.02, z)) + d * 0.3, -d)[0]
            radios[i][k] = (q - Vector((0, 0.02, z))).xy.length if q and (q - Vector((0, 0.02, z))).xy.dot(d.xy) > 0 else 0.07
            if abs(math.sin(g) * 0.1 - math.copysign(cx, g)) < 0.045 and abs(z - cz) < 0.035:       # el ojo sale más que el párpado
                radios[i][k] = max(radios[i][k], 0.098)
    lisos = [f[:] for f in radios]
    for _ in range(26):                                          # el molde no copia cada arruga
        lisos = [[(lisos[max(0, i - 1)][k] + lisos[min(m, i + 1)][k] + lisos[i][max(0, k - 1)] + lisos[i][min(n, k + 1)]) / 4 for k in range(n + 1)] for i in range(m + 1)]
    verts, planos = [], []
    for i in range(m + 1):
        z = bajo + (alto - bajo) * i / m
        for k in range(n + 1):
            g = math.radians(-84 + 168 * k / n)
            r = max(radios[i][k], lisos[i][k]) + 0.009
            verts.append(Vector((r * math.sin(g), 0.02 - r * math.cos(g), z)))
            planos.append((g * 0.105, z))
    medio, al, an = (alto + bajo) / 2, (alto - bajo) / 2, 0.126

    def fuera(x, z):                                             # positivo adentro de la máscara
        t = (z - medio) / al
        lado = an * (1.0 - 0.10 * max(0.0, t) ** 3 - 0.44 * max(0.0, -t) ** 2.2)
        return min(lado - abs(x), al * 0.985 - abs(z - medio) - 0.030 * (abs(x) / lado) ** 4)

    def hoyo(x, z):                                              # negativo adentro de un hoyo
        ox = (abs(x) - cx * 1.06) / 0.0285
        ojo = (math.sqrt(ox * ox + ((z - cz) / 0.0205) ** 2) - 1) * 0.021
        bz = sum(q for _, q in BOCA) / len(BOCA)
        boca = max(abs(x) - 0.026, abs(z - bz) - 0.0055)
        aire = min(math.hypot(abs(x) - 0.010, z - (cz - 0.058)) - 0.0034, *(math.hypot(abs(x) - a, z - (cz + 0.048)) - 0.003 for a in (0.0, 0.02, 0.04)))
        return min(ojo, boca, aire)
    vale = [min(fuera(*p), hoyo(*p)) for p in planos]
    caras = [(a, a + 1, a + n + 2, a + n + 1) for i in range(m) for k in range(n) for a in (i * (n + 1) + k,) if min(vale[a], vale[a + 1], vale[a + n + 2], vale[a + n + 1]) > -0.0009]
    usados = sorted({q for c in caras for q in c})
    cual = {q: i for i, q in enumerate(usados)}
    fibra = _liso(E, "mascara", (0.80, 0.70, 0.52), 0.42)
    o = R._objeto("mascara", [([verts[q] for q in usados], [tuple(cual[q] for q in c) for c in caras], fibra)])
    su = o.modifiers.new("lisa", "CORRECTIVE_SMOOTH")            # la orilla de los recortes, sin escalones
    su.iterations, su.use_only_smooth, su.use_pin_boundary = 8, True, False
    gr = o.modifiers.new("grueso", "SOLIDIFY")
    gr.thickness, gr.offset = 0.006, 1.0
    _a_la_cabeza(act, o)
    correa = _liso(E, "correa", (0.10, 0.05, 0.025), 0.7)
    craneo = _craneo(act)
    for z0, z1 in ((cz + 0.030, cz + 0.045), (cz - 0.045, cz - 0.030)):
        v, f, pts, sale = [], [], [], []
        for k in range(41):
            g = math.radians(74 + 212 * k / 40)
            d = Vector((math.sin(g), -math.cos(g), 0))
            z = z0 + (z1 - z0) * math.sin(math.pi * k / 40)
            q = craneo.ray_cast(Vector((0, 0.02, z)), d)[0] or Vector((0, 0.02, z)) + d * 0.1
            pts.append(q + d * 0.021)
            sale.append(d)
        R._tubo_cerrado(v, f, pts, sale, 0.0025, 0.007, [Vector((0, 0, 1))] * 41, cerrado=False)
        _a_la_cabeza(act, R._objeto("correa", [(v, f, correa)]))


BAJO_GORRA = {"gorra": 1.70, "boina": 1.695, "sombrero_paja": 1.71}


def gorro(E, act, cual: str, color: tuple, visera: tuple | None = None) -> None:
    """La gorra de béisbol, la boina o el sombrero de paja, con su grueso, encima del pelo."""
    tela = _liso(E, "gorro", color, 0.75)
    if cual == "gorra":
        linea = [(0, 1.712), (60, 1.70), (100, 1.69), (180, 1.665)]

        def grueso(g, p):
            alto = p.z - _interpola(linea, abs(g))
            gajo = 0.0016 * math.exp(-(((g + 30) % 60 - 30) / 2.2) ** 2)              # las costuras de los seis gajos
            return (0.017 + 0.022 * _suave((p.z - 1.70) / 0.06) - gajo) if alto > 0 else (-0.012 if alto < -0.006 else 0.017 + (alto / 0.006) * 0.029)
        _visera(E, act, visera or _oscuro(color, 0.7), 0.098, 0.085, 1.714, -0.30)
    elif cual == "boina":
        linea = [(0, 1.715), (60, 1.70), (100, 1.685), (180, 1.665)]

        def grueso(g, p):
            alto = p.z - _interpola(linea, abs(g))
            vuelo = 0.034 * math.sin(math.pi * min(1.0, max(0.0, (p.z - 1.69) / 0.10))) ** 0.8
            return (0.014 + vuelo + 0.012 * _suave((p.z - 1.74) / 0.05)) if alto > 0 else (-0.012 if alto < -0.006 else 0.014 + (alto / 0.006) * 0.026)
        _visera(E, act, _oscuro(color, 0.8), 0.098, 0.062, 1.708, -0.30)
    elif cual == "sombrero_paja":
        paja = _liso(E, "paja", (0.72, 0.52, 0.24), 0.85)

        def copa(g, p):
            if p.z < 1.70:
                return -0.012
            return 0.018 + 0.026 * _suave((p.z - 1.70) / 0.06)

        _cascara(act, "gorro_ficha", paja, copa, 95)
        arbol, v, f, n = _craneo(act), [], [], 96
        fuera = [Vector((math.sin(2 * math.pi * k / n), -math.cos(2 * math.pi * k / n), 0)) for k in range(n)]
        aro = [(arbol.ray_cast(Vector((0, 0, 1.720)), d)[0] or d * 0.1 + Vector((0, 0, 1.72))) + d * 0.026 for d in fuera]
        R._tubo_cerrado(v, f, aro, fuera, 0.014, 0.004, [Vector((0, 0, 1))] * n)
        _a_la_cabeza(act, R._objeto("gorro_banda", [(v, f, tela)]))
        v, f, n, anillos = [], [], 96, 7
        for cara in (0.0, -0.005):
            for i in range(anillos):
                q = i / (anillos - 1)
                for k in range(n):
                    t = 2 * math.pi * k / n
                    r = 0.100 + 0.105 * q
                    v.append(Vector((r * math.sin(t), 0.005 - r * 1.06 * math.cos(t), 1.708 - 0.020 * q * q + 0.022 * q * math.sin(t) ** 2 + cara + 0.0012 * (i % 2))))
        for s_ in (0, 1):
            b = s_ * anillos * n
            for i in range(anillos - 1):
                f += [(b + i * n + k, b + i * n + (k + 1) % n, b + (i + 1) * n + (k + 1) % n, b + (i + 1) * n + k) for k in range(n)]
        u = (anillos - 1) * n
        f += [(u + k, u + (k + 1) % n, anillos * n + u + (k + 1) % n, anillos * n + u + k) for k in range(n)]
        _a_la_cabeza(act, R._objeto("ala", [(v, f, paja)]))
        return
    else:
        return
    _cascara(act, "gorro_ficha", tela, grueso, 95)


def _visera(E, act, color: tuple, medio: float, sale: float, z: float, cae: float) -> None:
    """La visera: una lengüeta curva que sale del frente de la gorra."""
    n, m = 40, 10
    v, f = [], []
    for cara in (0.0, -0.005):
        for i in range(m + 1):
            q = i / m
            for k in range(n + 1):
                t = math.radians(-68 + 136 * k / n)
                r0 = Vector((math.sin(t) * medio * 1.12, -0.012 - math.cos(t) * medio * 1.12, 0))
                fuera = sale * q * max(0.0, math.cos(t * 1.28)) ** 0.75
                v.append(Vector((r0.x, r0.y - fuera, z + cara + cae * fuera - 0.020 * (r0.x / medio) ** 2)))
    N = (n + 1) * (m + 1)
    for s_ in (0, 1):
        for i in range(m):
            f += [(s_ * N + i * (n + 1) + k, s_ * N + i * (n + 1) + k + 1, s_ * N + (i + 1) * (n + 1) + k + 1, s_ * N + (i + 1) * (n + 1) + k) for k in range(n)]
    u = m * (n + 1)
    f += [(u + k, u + k + 1, N + u + k + 1, N + u + k) for k in range(n)]
    _a_la_cabeza(act, R._objeto("visera", [(v, f, _liso(E, "visera", color, 0.7))]))


# ---------------------------------------------------------------- la persona completa

def rasgos(f: dict) -> dict:
    """Las proporciones de la ficha del 2D (cara, quijada, nariz), medidas en la cara del actor."""
    def entre(v, lo, hi):
        return max(lo, min(hi, v))
    ancho = entre(1 + (f.get("cara", 1.0) - 1) * 1.2, 0.86, 1.12)
    return {"ancho": ancho, "largo": 2 - ancho if ancho < 1 else 1.0,
            "mandibula": entre(1 + (f.get("quijada", 0.62) - 0.62) * 1.5, 0.82, 1.25),
            "nariz": entre(1 + (f.get("nariz", 1.0) - 1) * 0.9, 0.75, 1.45)}


def caracterizar(E, act, f: dict) -> None:
    """Snow se vuelve la persona (o el jugador sin nombre) de la ficha. Va después de deformar la cara (reparto_lab3d.rasgos)."""
    tono, pelo = lineal(f["piel"]), lineal(f.get("color_pelo", "#1a1412"))
    piel(act, tuple(min(0.93, v * k) for v, k in zip(tono, (1.12, 0.98, 0.88))))
    labios(act, tono)
    cual = f.get("gorro", "")
    corte = f.get("pelo", "corto")
    peinado(E, act, corte, tuple(0.8 * a + 0.2 * b for a, b in zip(tono, pelo)) if corte == "rasurado" else pelo, BAJO_GORRA.get(cual))
    cejas(E, act, pelo, f.get("cejas", 1.0))
    barba(E, act, f.get("barba", ""), lineal(f.get("color_barba") or f.get("color_pelo", "#1a1412")), tono)
    if f.get("lentes"):
        lentes(E, act, f["lentes"])
    if cual == "mascara_portero":
        mascara_portero(E, act)
    if cual in BAJO_GORRA:
        gorro(E, act, cual, lineal(f["color_gorro"]), lineal(f["color_visera"]) if f.get("color_visera") else None)
