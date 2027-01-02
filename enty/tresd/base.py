"""Piezas de modelado para el 3D de Enty Stories: mallas, tubos, calcas sobre una superficie y materiales.

Medidas: las del dibujo de `enty/cast.py` (caja de 400×420) divididas entre 100. En cada modelo x=0 es el centro de la
caja, z=0 son los pies y el frente mira hacia -y (a la cámara).
"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TINTA = "#1F2A44"


def lineal(c, k: float = 1.0) -> tuple:
    """Color «#RRGGBB» (sRGB) a los valores lineales que usa Blender."""
    if not isinstance(c, str):
        return tuple(c)[:3]
    v = [int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(k * (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in v)


def mezcla(a, b, k: float) -> tuple:
    return tuple(x + (y - x) * k for x, y in zip(lineal(a), lineal(b)))


# ---------------------------------------------------------------- materiales

_MATS: dict = {}


def olvida() -> None:
    _MATS.clear()


def _nodo(nt, tipo, **vals):
    n = nt.nodes.new(tipo)
    for k, v in vals.items():
        setattr(n, k, v)
    return n


def material(color, rugoso=.5, brillo=0.0, emite=0.0, alfa=1.0, piel=0.0, capa=0.0, grano=0.0, grano_tam=14.0, color2=None,
             tinte_objeto=0.0, metal=0.0, grad=None, borde=0.0):
    """Material de todo lo liso. `grano`: relieve fino; `color2`: manchas suaves de otro tono; `tinte_objeto`: cuánto
    varía el tono entre copias; `grad`: (color abajo, z0, z1) tiñe la parte baja; `piel`: luz que se mete bajo la superficie."""
    llave = (str(color), rugoso, emite, alfa, piel, capa, grano, grano_tam, str(color2), tinte_objeto, metal, str(grad), borde)
    if llave in _MATS:
        return _MATS[llave]
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    c = lineal(color)
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rugoso
    b.inputs["Metallic"].default_value = metal
    b.inputs["Subsurface Weight"].default_value = piel
    b.inputs["Subsurface Radius"].default_value = (.25, .16, .12)
    b.inputs["Subsurface Scale"].default_value = .6
    b.inputs["Coat Weight"].default_value = capa
    b.inputs["Coat Roughness"].default_value = .18
    b.inputs["Alpha"].default_value = alfa
    if borde:
        b.inputs["Sheen Weight"].default_value = borde
        b.inputs["Sheen Roughness"].default_value = .5
    if emite:
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = emite
    sale = None
    coord = None
    if grano or color2 is not None or grad:
        coord = _nodo(nt, "ShaderNodeTexCoord")
    if color2 is not None:
        r = _nodo(nt, "ShaderNodeTexNoise")
        r.inputs["Scale"].default_value = grano_tam * .22
        r.inputs["Detail"].default_value = 2
        nt.links.new(coord.outputs["Object"], r.inputs["Vector"])
        sale = _mix(nt, r.outputs[0], color, color2, .35, .65)
    if grad:
        sep = _nodo(nt, "ShaderNodeSeparateXYZ")
        nt.links.new(coord.outputs["Object"], sep.inputs[0])
        sale = _mix(nt, sep.outputs[2], grad[0], sale or color, grad[1], grad[2])
    if tinte_objeto:
        info = _nodo(nt, "ShaderNodeObjectInfo")
        hsv = _nodo(nt, "ShaderNodeHueSaturation")
        rango = _nodo(nt, "ShaderNodeMapRange")
        rango.inputs[3].default_value, rango.inputs[4].default_value = 1 - tinte_objeto, 1 + tinte_objeto
        nt.links.new(info.outputs["Random"], rango.inputs[0])
        nt.links.new(rango.outputs[0], hsv.inputs["Value"])
        hsv.inputs["Color"].default_value = (*c, 1)
        if sale:
            nt.links.new(sale, hsv.inputs["Color"])
        sale = hsv.outputs[0]
    if sale:
        nt.links.new(sale, b.inputs["Base Color"])
        if emite:
            nt.links.new(sale, b.inputs["Emission Color"])
    if grano:
        r = _nodo(nt, "ShaderNodeTexNoise")
        r.inputs["Scale"].default_value = grano_tam
        r.inputs["Detail"].default_value = 3
        nt.links.new(coord.outputs["Object"], r.inputs["Vector"])
        _relieve(nt, r.outputs[0], b, grano)
    _MATS[llave] = m
    return m


def _relieve(nt, sale, b, fuerza):
    bump = _nodo(nt, "ShaderNodeBump")
    bump.inputs["Strength"].default_value = fuerza
    bump.inputs["Distance"].default_value = .05
    nt.links.new(sale, bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])


def _mix(nt, factor, a, b, x0=0.0, x1=1.0):
    """Mezcla dos colores (o salidas de nodos) según `factor` entre x0 y x1, con orilla suave."""
    r = _nodo(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    r.inputs[1].default_value, r.inputs[2].default_value = x0, x1
    nt.links.new(factor, r.inputs[0])
    m = _nodo(nt, "ShaderNodeMix", data_type="RGBA")
    nt.links.new(r.outputs[0], m.inputs[0])
    for i, v in ((6, a), (7, b)):
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, m.inputs[i])
        else:
            m.inputs[i].default_value = (*lineal(v), 1)
    return m.outputs[2]


def piel(color, manchas=(), rayas=(), rugoso=.42, emite=0.0, oscuro=None):
    """Material de un cuerpo con manchas de color pintadas de frente: (cx, cz, rx, rz, color, suavidad, fuerza) y
    `rayas` [(z0, curva, medio grosor, color, x máx)]. `oscuro`: (color, z0, z1) para la parte de abajo."""
    m = bpy.data.materials.new("piel")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rugoso
    b.inputs["Subsurface Weight"].default_value = .18
    b.inputs["Subsurface Radius"].default_value = (.35, .25, .2)
    b.inputs["Subsurface Scale"].default_value = .35
    b.inputs["Coat Weight"].default_value = .12
    b.inputs["Coat Roughness"].default_value = .25
    coord = _nodo(nt, "ShaderNodeTexCoord")
    sep = _nodo(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["Object"], sep.inputs[0])

    def op(tipo, a, c=None):
        n = _nodo(nt, "ShaderNodeMath", operation=tipo)
        for i, v in enumerate((a, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    sale = color
    if oscuro:
        sale = _mix(nt, sep.outputs[2], oscuro[0], color, oscuro[1], oscuro[2])
    frente = op("LESS_THAN", sep.outputs[1], 0.0)
    for cx, cz, rx, rz, col, suave, fuerza in manchas:
        dx, dz = op("DIVIDE", op("SUBTRACT", sep.outputs[0], cx), rx), op("DIVIDE", op("SUBTRACT", sep.outputs[2], cz), rz)
        d = op("SQRT", op("ADD", op("MULTIPLY", dx, dx), op("MULTIPLY", dz, dz)))
        r = _nodo(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        r.inputs[1].default_value, r.inputs[2].default_value = 1 - suave, 1 + suave * .5
        r.inputs[3].default_value, r.inputs[4].default_value = fuerza, 0
        nt.links.new(d, r.inputs[0])
        k = op("MULTIPLY", r.outputs[0], frente)
        x = _nodo(nt, "ShaderNodeMix", data_type="RGBA")
        nt.links.new(k, x.inputs[0])
        if isinstance(sale, bpy.types.NodeSocket):
            nt.links.new(sale, x.inputs[6])
        else:
            x.inputs[6].default_value = (*lineal(sale), 1)
        x.inputs[7].default_value = (*lineal(col), 1)
        sale = x.outputs[2]
    for z0, curva, medio, col in rayas:
        z = op("SUBTRACT", op("SUBTRACT", sep.outputs[2], z0), op("MULTIPLY", op("MULTIPLY", sep.outputs[0], sep.outputs[0]), curva))
        sale = _mix(nt, op("ABSOLUTE", z), col, sale, medio * .75, medio * 1.15)
    if isinstance(sale, bpy.types.NodeSocket):
        nt.links.new(sale, b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*lineal(sale), 1)
    if emite:
        if isinstance(sale, bpy.types.NodeSocket):
            nt.links.new(sale, b.inputs["Emission Color"])
        else:
            b.inputs["Emission Color"].default_value = (*lineal(sale), 1)
        b.inputs["Emission Strength"].default_value = emite
    r = _nodo(nt, "ShaderNodeTexNoise")            # piel de juguete suave: apenas un grano que atrapa la luz
    r.inputs["Scale"].default_value = 26
    r.inputs["Detail"].default_value = 2
    nt.links.new(coord.outputs["Object"], r.inputs["Vector"])
    _relieve(nt, r.outputs[0], b, .09)
    return m


# ---------------------------------------------------------------- objetos

def vacio(padre=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new("e", None)
    bpy.context.scene.collection.objects.link(o)
    o.parent, o.location = padre, loc
    return o


def pon(malla, padre=None, loc=(0, 0, 0), rot=(0, 0, 0), esc=1.0, nombre="o"):
    o = bpy.data.objects.new(nombre, malla)
    bpy.context.scene.collection.objects.link(o)
    o.parent, o.location, o.rotation_euler = padre, loc, rot
    o.scale = (esc,) * 3 if isinstance(esc, (int, float)) else esc
    return o


def malla(verts, caras, mat=None, suave=True):
    m = bpy.data.meshes.new("m")
    m.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in c) for c in caras])
    m.update()
    if suave:
        m.shade_smooth()
    if mat:
        m.materials.append(mat)
    return m


def rejilla(nu, nv, cierra_u=False):
    """Caras de una rejilla de nu×nv vértices (v corre más rápido)."""
    c = []
    for i in range(nu if cierra_u else nu - 1):
        for j in range(nv - 1):
            a, b = i * nv + j, ((i + 1) % nu) * nv + j
            c.append((a, b, b + 1, a + 1))
    return c


def revolucion(perfil, mat, fondo=1.0, n=56):
    """Cuerpo de revolución: perfil [(radio, z)] de arriba abajo; `fondo` aplasta la profundidad."""
    v = [(r * math.sin(2 * math.pi * i / n), -r * math.cos(2 * math.pi * i / n) * fondo, z) for i in range(n) for r, z in perfil]
    return malla(v, [c[::-1] for c in rejilla(n, len(perfil), True)], mat)


def esfera(r, mat, n=40, fondo=None, alto=None):
    a, b, c = r, fondo or r, alto or r
    perfil = [(a * math.sin(math.pi * k / 24), c * math.cos(math.pi * k / 24)) for k in range(25)]
    return revolucion([(x, z) for x, z in perfil], mat, b / a, n)


def bezier(p, n=14):
    p = [np.array(q, float) for q in p]
    t = np.linspace(0, 1, n)[:, None]
    if len(p) == 4:
        return (1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1] + 3 * (1 - t) * t * t * p[2] + t ** 3 * p[3]
    if len(p) == 3:
        return (1 - t) ** 2 * p[0] + 2 * (1 - t) * t * p[1] + t * t * p[2]
    return (1 - t) * p[0] + t * p[1]


def tubo_datos(puntos, radios, n=14, puntas=True):
    """Vértices y caras de un tubo que sigue `puntos`, con puntas redondas."""
    p = np.array(puntos, float)
    r = np.array(radios if hasattr(radios, "__len__") else [radios] * len(p), float)
    if puntas:
        a, b = p[0] - p[1], p[-1] - p[-2]
        a, b = a / (np.linalg.norm(a) + 1e-9), b / (np.linalg.norm(b) + 1e-9)
        cab = [(math.sin(math.pi / 2 * k / 5), math.cos(math.pi / 2 * k / 5)) for k in range(5)]
        p = np.vstack([[p[0] + a * r[0] * c for _, c in cab], p, [p[-1] + b * r[-1] * c for _, c in cab[::-1]]])
        r = np.concatenate([[r[0] * s + 1e-4 for s, _ in cab], r, [r[-1] * s + 1e-4 for s, _ in cab[::-1]]])
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    u = np.cross(t[0], (0.13, 1.0, 0.07))
    u /= np.linalg.norm(u) + 1e-9
    v = []
    for q, d, k in zip(p, t, r):
        u = u - d * np.dot(u, d)
        u /= np.linalg.norm(u) + 1e-9
        w = np.cross(d, u)
        v += [q + k * (u * math.cos(2 * math.pi * j / n) + w * math.sin(2 * math.pi * j / n)) for j in range(n)]
    c = []
    for i in range(len(p) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            c.append((a, b, b + n, a + n))
    return np.array(v), c


def tubo(puntos, radios, mat, n=14, puntas=True):
    return malla(*tubo_datos(puntos, radios, n, puntas), mat)


def losa(contorno, grosor, mat, bisel=.05, mat_orilla=None):
    """Silueta plana (x, z) con grosor y cantos redondos, de frente a la cámara."""
    cu = bpy.data.curves.new("c", "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = max(0.0, grosor / 2 - bisel), bisel, 4
    cu.offset = -bisel
    for anillo in contorno if isinstance(contorno[0][0], (tuple, list, np.ndarray)) else [contorno]:
        s = cu.splines.new("POLY")
        s.points.add(len(anillo) - 1)
        for q, (x, z) in zip(s.points, anillo):
            q.co = (x, z, 0, 1)
        s.use_cyclic_u = True
    o = bpy.data.objects.new("c", cu)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(cu)
    from mathutils import Matrix
    m.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    m.materials.clear()
    m.materials.append(mat)
    m.shade_smooth()
    m.set_sharp_from_angle(angle=math.radians(50))
    return m


def une(bolas, mat, voxel=.07, suaviza=6, achata=None, ruido=0.0):
    """Una sola masa suave a partir de bolas (x, y, z, radio): nubes, copas y arbustos."""
    import bmesh
    bm = bmesh.new()
    for x, y, z, r in bolas:
        from mathutils import Matrix
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r, matrix=Matrix.Translation((x, y, z)))
    m = bpy.data.meshes.new("u")
    bm.to_mesh(m)
    bm.free()
    o = pon(m)
    q = o.modifiers.new("r", "REMESH")
    q.mode, q.voxel_size = "VOXEL", voxel
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = .5, suaviza
    bpy.context.view_layer.update()
    r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    if achata is not None:                     # base casi plana, con canto redondo
        co = np.empty(len(r.vertices) * 3)
        r.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        d = co[:, 2] - achata
        co[:, 2] = achata + np.where(d < .35, .35 * np.exp(np.clip((d - .35) / .35, -6, 0)) - .12 * 0, d)
        r.vertices.foreach_set("co", co.ravel())
        r.update()
    r.materials.clear()
    r.materials.append(mat)
    r.shade_smooth()
    return r


def copia_pos(m) -> np.ndarray:
    co = np.empty(len(m.vertices) * 3)
    m.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def pon_pos(m, co) -> None:
    m.vertices.foreach_set("co", np.asarray(co, dtype=np.float32).ravel())
    m.update()


# ---------------------------------------------------------------- la cara: piezas pegadas a la superficie

class Frente:
    """Da la profundidad de la superficie de un modelo vista de frente, para pegarle la cara."""

    def __init__(self, *mallas):
        self.t = []
        for m in mallas:
            self.t.append(BVHTree.FromPolygons([v.co.copy() for v in m.vertices], [tuple(p.vertices) for p in m.polygons]))

    def y(self, x: float, z: float) -> float:
        ys = []
        for t in self.t:
            p, *_ = t.ray_cast(Vector((x, -50, z)), Vector((0, 1, 0)))
            if p:
                ys.append(p.y)
        return min(ys) if ys else 0.0

    def normal(self, x, z, d=.05):
        dx, dz = (self.y(x + d, z) - self.y(x - d, z)) / (2 * d), (self.y(x, z + d) - self.y(x, z - d)) / (2 * d)
        v = Vector((dx, -1, dz))
        return v.normalized()

    def mapa(self, x0, x1, z0, z1, n=36):
        """Tabla de profundidades para consultar miles de puntos por cuadro."""
        xs, zs = np.linspace(x0, x1, n), np.linspace(z0, z1, n)
        g = np.array([[self.y(x, z) for z in zs] for x in xs])

        def f(x, z):
            u = np.clip((np.asarray(x) - x0) / (x1 - x0) * (n - 1), 0, n - 1.001)
            v = np.clip((np.asarray(z) - z0) / (z1 - z0) * (n - 1), 0, n - 1.001)
            i, j = u.astype(int), v.astype(int)
            a, b = u - i, v - j
            return g[i, j] * (1 - a) * (1 - b) + g[i + 1, j] * a * (1 - b) + g[i, j + 1] * (1 - a) * b + g[i + 1, j + 1] * a * b
        return f
