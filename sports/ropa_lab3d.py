"""Ropa y pelo del actor en el laboratorio 3D (ver sports/lab3d.py): short del deporte, gorra y goggles de natación y
pelo corto. Todo se corta y se arma sobre la malla en reposo del actor y se mueve con su esqueleto. Lo usa
sports/escena_lab3d.py después del doblaje; la producción no lo carga.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

# short de cada deporte, en metros del actor en reposo (mide 1.65): dónde termina y cuánto se abre la pierna.
# Los que no están (golf, béisbol, hockey, americano) juegan de pantalón largo.
SHORTS = {"futbol": (0.555, 0.022), "general": (0.555, 0.022), "voleibol": (0.62, 0.016), "basquet": (0.515, 0.026),
          "tenis": (0.6, 0.02), "atletismo": (0.63, 0.012), "natacion": (0.6, 0.0), "ciclismo": (0.56, 0.0)}
CADERA = 0.8                                  # de aquí para arriba el short queda como el pantalón
TOBILLO = 0.095                               # lo que tapa el tenis


def _malla(actor, nombre: str):
    return actor.malla(nombre)


def _tapado(o, tapa) -> None:
    """Cambia qué vértices esconde la máscara del actor: `tapa(vértice, escondido)` dice si queda escondido."""
    g = o.vertex_groups.get("mask_modifier") or o.vertex_groups["mask"]
    quita, pone = [], []
    for v in o.data.vertices:
        estaba = any(x.group == g.index and x.weight > 0 for x in v.groups)
        queda = tapa(v.co, estaba)
        if queda != estaba:
            (pone if queda else quita).append(v.index)
    if quita:
        g.remove(quita)
    if pone:
        g.add(pone, 1.0, "REPLACE")


CORTO = (0.672, 0.014)                        # el short de futbol de los años 60 a 90: a medio muslo


def de_corto(actor, deporte: str, corto: bool = False) -> None:
    """El pantalón del actor cortado como short, con la pierna de verdad debajo (antes todos corrían, jugaban y nadaban
    de pantalón largo). Con `corto`, el de futbol de su época (lab3d.short_de_epoca)."""
    if deporte not in SHORTS:
        return
    corte, vuelo = CORTO if corto and deporte == "futbol" else SHORTS[deporte]
    tela, cuerpo = actor.malla("pantalon"), actor.malla("body")
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(tela.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, corte), plane_no=(0, 0, 1),
                           clear_inner=True)
    formas = list(bm.verts.layers.shape.values())
    for v in bm.verts:
        k = max(0.0, min(1.0, (CADERA - v.co.z) / (CADERA - corte)))
        if not vuelo or k <= 0:
            continue
        sx = 1 if v.co.x > 0 else -1
        d = Vector((v.co.x - sx * 0.079, v.co.y + 0.028, 0))      # del centro del muslo hacia afuera
        if d.length < 1e-6:
            continue
        d.normalize()
        if d.x * sx < 0:
            d.x *= 0.2                                               # por dentro casi no: las dos piernas se tocarían
        d *= vuelo * k
        v.co += d
        for capa in formas:
            v[capa] = v[capa] + d
    bm.to_mesh(tela.data)
    bm.free()
    borde = tela.modifiers.new("dobladillo", "SOLIDIFY")            # la tela tiene grueso: no es una orilla de papel
    borde.thickness, borde.offset = 0.005, -1.0
    tela.modifiers.move(len(tela.modifiers) - 1, tela.modifiers.find("Subdivision"))
    descalzo = deporte == "natacion"
    _tapado(cuerpo, lambda co, ya: ya and not (co.z < corte + 0.035 and abs(co.x) < 0.2 and (descalzo or co.z > TOBILLO)))


# ---------------------------------------------------------------- uniforme de fútbol: mangas, medias y botines

HOMBRO = {"rain": {"cuello": (0.052, 1.305), "axila": (0.112, 1.17), "manga": 0.225, "brazo": (0.007, 1.247)}}


def _capa(actor, nombre: str, cortes: list, grueso, mat, lado: int = 0, base=None, afuera=None):
    """Una prenda pegada al cuerpo: la malla del cuerpo recortada con los planos `cortes` (punto, normal hacia lo que se
    queda) y `grueso(vértice)` metros por fuera de la piel. `lado` 1 o -1: solo esa mitad."""
    import bmesh
    cuerpo = base or actor.malla("body")
    o = cuerpo.copy()
    o.data = cuerpo.data.copy()
    o.name = nombre
    bm = bmesh.new()
    bm.from_mesh(o.data)
    if lado:
        cortes = cortes + [((lado * 0.001, 0, 0), (lado, 0, 0))]
    for co, no in cortes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True)
    bm.normal_update()
    if afuera and sum(c.normal.dot(Vector(afuera)) for c in bm.faces) < 0:      # la tela del actor puede traer sus caras hacia adentro
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.normal_update()
    formas = list(bm.verts.layers.shape.values())
    for v, d in [(v, v.normal * grueso(v.co)) for v in bm.verts]:
        v.co += d
        for capa in formas:
            v[capa] = v[capa] + d
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials.clear()
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.material_index, p.use_smooth = 0, True
    for m in list(o.modifiers):
        if m.type in ("MASK", "VERTEX_WEIGHT_MIX", "CORRECTIVE_SMOOTH"):
            o.modifiers.remove(m)
    b = o.modifiers.new("grueso", "SOLIDIFY")
    b.thickness, b.offset = 0.004, 1.0
    o.modifiers.move(len(o.modifiers) - 1, o.modifiers.find("Subdivision"))
    bpy.context.collection.objects.link(o)
    o.hide_viewport = cuerpo.hide_viewport
    actor.mallas.append(o)
    return o


def tela_de_equipo(actor, color) -> None:
    """La playera de un color parejo (con su tejido): teñir la foto de la tela dejaba el blanco gris y las mangas de otro
    tono que el pecho."""
    for o in actor.mallas:
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.node_tree or not m.name.split(".0")[0].endswith(actor.datos["playera"]):
                continue
            b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
            for enlace in list(b.inputs["Base Color"].links):
                m.node_tree.links.remove(enlace)
            b.inputs["Base Color"].default_value = (*color, 1)


def mangas(actor, mat) -> None:
    """La playera sin mangas del actor se vuelve de fútbol: un hombro y una manga corta a cada lado."""
    h = HOMBRO.get(actor.nombre)
    if not h:
        return
    (xc, zc), (xa, za) = h["cuello"], h["axila"]
    y0, z0 = h["brazo"]
    for lado in (1, -1):
        normal = Vector((lado * (zc - za), 0, xa - xc)).normalized()

        def grueso(co):
            k = max(0.0, min(1.0, (abs(co.x) - xa) / (h["manga"] - xa)))       # la manga se abre hacia la orilla
            return 0.007 + 0.014 * k
        _capa(actor, f"manga{lado}", [((lado * xc, 0, zc), normal), ((lado * h["manga"], 0, 0), (-lado, 0, 0))], grueso, mat, lado)
    # la piel de abajo no asoma por la tela cuando dobla el hombro
    _tapado(actor.malla("body"), lambda co, ya: ya or (co.z > 1.1 and xa - 0.01 < abs(co.x) < h["manga"] - 0.04))


def dorsal_de_papel(E, actor, numero: str, de_cabeza: bool) -> None:
    """El dorsal de ciclista: una hoja blanca prendida a la espalda baja, con su número (de cabeza, si así se lleva). Es un
    pedazo de la misma playera, un poco afuera: se dobla con ella."""
    from PIL import Image, ImageDraw, ImageFont
    alto = 1.07 if actor.nombre == "rain" else 1.20
    mw, mh = 0.092, 0.075                                          # medio ancho y medio alto, en metros
    im = Image.new("RGB", (int(5000 * mw), int(5000 * mh)), (244, 244, 240))
    d = ImageDraw.Draw(im)
    letra = ImageFont.truetype(str(E.FONT), int(im.height * 0.86))
    d.text((im.width / 2, im.height / 2), numero, font=letra, fill=(14, 14, 18), anchor="mm")
    for x in (0.05, 0.95):                                         # los seguros de las esquinas
        for y in (0.07, 0.93):
            cx, cy = x * im.width, y * im.height
            d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(120, 124, 130))
    if de_cabeza:
        im = im.rotate(180)
    ruta = E.TEX / f"dorsal_{numero}_{int(de_cabeza)}.png"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    im.save(ruta)
    mat = E.material("lab_dorsal_papel", (0.93, 0.93, 0.90), 0.7)
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image, tex.extension = bpy.data.images.load(str(ruta)), "EXTEND"
    mapa = mat.node_tree.nodes.new("ShaderNodeUVMap")
    mapa.uv_map = "dorsal"
    mat.node_tree.links.new(mapa.outputs["UV"], tex.inputs["Vector"])
    mat.node_tree.links.new(tex.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    o = _capa(actor, "dorsal_papel", [((0, -0.02, 0), (0, 1, 0)), ((mw, 0, 0), (-1, 0, 0)), ((-mw, 0, 0), (1, 0, 0)),
                                      ((0, 0, alto - mh), (0, 0, 1)), ((0, 0, alto + mh), (0, 0, -1))],
              lambda co: 0.007, mat, base=actor.malla("playera"), afuera=(0, 1, 0))
    capa = o.data.uv_layers.new(name="dorsal")
    for lazo in o.data.loops:                                      # visto por detrás: la derecha de la hoja es -x
        co = o.data.vertices[lazo.vertex_index].co
        capa.data[lazo.index].uv = ((mw - co.x) / (2 * mw), (co.z - alto + mh) / (2 * mh))


def medias(actor, mat, alto: float = 0.4) -> None:
    _capa(actor, "medias", [((0, 0, 0.06), (0, 0, 1)), ((0, 0, alto), (0, 0, -1)), ((0.22, 0, 0), (-1, 0, 0)), ((-0.22, 0, 0), (1, 0, 0))],
          lambda co: 0.006, mat)


def botines(actor, color, suela=(0.85, 0.85, 0.85)) -> None:
    """El calzado del actor teñido de botín: cuero de un color, agujetas y suela claras."""
    for o in actor.mallas:
        if "shoes" not in o.name or "deformer" in o.name:
            continue
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.node_tree:
                continue
            n = m.name.lower()
            if ".metal" in n or ".socks" in n:
                continue
            m = m.copy()
            slot.material = m
            b = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
            if b is None:
                continue
            for enlace in list(b.inputs["Base Color"].links):
                m.node_tree.links.remove(enlace)
            claro = ".laces" in n or "bottom" in o.name
            b.inputs["Base Color"].default_value = (*(suela if claro else color), 1)
            b.inputs["Roughness"].default_value = 0.35


DE_TENIS = {"tenis", "basquet", "voleibol", "atletismo", "beisbol", "americano", "golf", "ciclismo"}      # se veían las sandalias del actor


def tenis(E, actor, color, de_largo: bool = False) -> None:
    """Tenis del color de la playera con suela blanca y calceta corta. De blanco (Wimbledon), la calceta va más oscura: con
    todo blanco parecían una sola bota."""
    blanco = sum(color) > 2.2
    if not (de_largo and actor.nombre == "snow"):         # su pantalón va pegado al tobillo: la calceta salía por la tela, a manchas
        medias(actor, E.material(f"lab_calceta{int(blanco)}", (0.42, 0.44, 0.46) if blanco else (0.86, 0.86, 0.84), 0.8), 0.2)
    botines(actor, (0.88, 0.88, 0.87) if blanco else tuple(c * 0.8 for c in color))


def uniforme_futbol(E, actor, color, portero: bool = False) -> None:
    """Mangas, medias del color de la playera y botines; el portero, además, con guantes."""
    clave = "_".join(f"{c:.2f}" for c in color)
    mangas(actor, E.material(f"lab_manga_{clave}", color, 0.6))
    medias(actor, E.material(f"lab_media_{clave}", color, 0.75))
    botines(actor, (0.02, 0.02, 0.025) if sum(color) > 1.6 else (0.92, 0.92, 0.9), (0.9, 0.35, 0.02) if sum(color) <= 1.6 else (0.9, 0.9, 0.9))
    if portero:
        x = abs(actor.pb["FK-Hand.L"].bone.head_local.x) - 0.02
        for lado in (1, -1):
            _capa(actor, f"guante{lado}", [((lado * x, 0, 0), (lado, 0, 0))], lambda co: 0.007, E.material("lab_guante", (0.9, 0.9, 0.92), 0.6), lado)


def pelo_corto(actor) -> None:
    for o in actor.mallas:
        if o.name.startswith(("GEO-rain-hair_ponytail", "GEO-rain-hairband", "GEO-rain-hair_strand")):
            o.hide_render = True


def _copia_de_cabeza(actor, nombre: str, mat, guarda, grueso: float):
    """Una capa pegada a la cabeza (la gorra): la malla de la cabeza recortada donde `guarda(vértice)`, un poco afuera."""
    import bmesh
    cabeza = _malla(actor, "head")
    o = cabeza.copy()
    o.data = cabeza.data.copy()
    o.name = nombre
    o.shape_key_clear()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for co, no in guarda:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * grueso
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials.clear()
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.material_index, p.use_smooth = 0, True
    for m in list(o.modifiers):
        if m.type == "CORRECTIVE_SMOOTH":
            o.modifiers.remove(m)
    b = o.modifiers.new("grueso", "SOLIDIFY")
    b.thickness, b.offset = 0.005, 1.0
    o.modifiers.move(len(o.modifiers) - 1, o.modifiers.find("Subdivision"))
    bpy.context.collection.objects.link(o)
    return o


GORRA = ((0, -0.15, 1.575), (0, 0.42, 1))     # plano del corte: arriba de las cejas adelante, hasta la nuca atrás


def gorra(actor, mat) -> None:
    """Gorra de natación: cubre el pelo y deja libres la cara y las orejas."""
    for o in actor.mallas:
        if o.name.startswith("GEO-rain-hair"):
            o.hide_render = True
    actor.gorra = _copia_de_cabeza(actor, "gorra", mat, [(GORRA[0], Vector(GORRA[1]).normalized())], 0.007)


# ---------------------------------------------------------------- goggles

def _tubo_cerrado(verts: list, caras: list, centro: list, normales: list, medio_alto: float, medio_grueso: float,
                  arribas: list, cerrado: bool = True) -> None:
    """Cinta de sección ovalada que recorre `centro`; agrega sus vértices y caras a las listas."""
    n, m, base = len(centro), 10, len(verts)
    for c, q, u in zip(centro, normales, arribas):
        for j in range(m):
            a = 2 * math.pi * j / m
            verts.append(c + u * medio_alto * math.sin(a) + q * medio_grueso * math.cos(a))
    for i in range(n if cerrado else n - 1):
        for j in range(m):
            k = (i + 1) % n
            caras.append((base + i * m + j, base + k * m + j, base + k * m + (j + 1) % m, base + i * m + (j + 1) % m))


def _lente(verts: list, caras: list, c: Vector, giro: float, a: float, b: float, sale: float, hondo: float) -> tuple:
    """Marco ovalado de un lente (en `verts`/`caras`) y su cristal abombado, de frente a -y y girado `giro` hacia afuera.
    Regresa (vértices, caras) del cristal."""
    lado, frente, z = Vector((math.cos(giro), math.sin(giro), 0)), Vector((math.sin(giro), -math.cos(giro), 0)), Vector((0, 0, 1))
    n = 48

    def ovalo(t, k=1.0):       # más cuadrado que una elipse, como un goggle de verdad
        x, y = math.cos(t), math.sin(t)
        return lado * a * k * math.copysign(abs(x) ** 0.8, x) + z * b * k * math.copysign(abs(y) ** 0.8, y)

    aro = [c + ovalo(2 * math.pi * k / n) for k in range(n)]
    _tubo_cerrado(verts, caras, aro, [(p - c).normalized() for p in aro], hondo, a * 0.13, [frente] * n)
    v, f = [], []
    anillos = 7
    for i in range(1, anillos + 1):
        q = i / anillos
        v += [c + ovalo(2 * math.pi * k / n, q * 0.98) + frente * (sale * (1 - q * q) + hondo * 0.35) for k in range(n)]
    v.append(c + frente * (sale + hondo * 0.35))
    for i in range(anillos - 1):
        f += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    f += [(len(v) - 1, (k + 1) % n, k) for k in range(n)]
    return v, f


def _objeto(nombre: str, partes: list):
    """Un solo objeto con varias piezas, cada una con su material: [(vértices, caras, material)]."""
    m = bpy.data.meshes.new(nombre)
    verts, caras, cual = [], [], []
    for k, (v, f, mat) in enumerate(partes):
        base = len(verts)
        verts += [tuple(p) for p in v]
        caras += [tuple(i + base for i in c) for c in f]
        cual += [k] * len(f)
        m.materials.append(mat)
    m.from_pydata(verts, [], caras)
    for p, k in zip(m.polygons, cual):
        p.material_index, p.use_smooth = k, True
    m.validate()
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new(nombre, m)
    bpy.context.collection.objects.link(o)
    o["sin_choque"] = 1
    return o


def _materiales(E, claro: bool) -> tuple:
    marco = E.material("lab_goggle_marco", (0.012, 0.02, 0.06), 0.3)
    cristal = E.material("lab_goggle_puesto" if claro else "lab_goggle_cristal", (0.03, 0.42, 0.85), 0.06)
    b = cristal.node_tree.nodes["Principled BSDF"]
    if claro:                                   # puestos: se ven los ojos detrás del cristal azul
        b.inputs["Alpha"].default_value = 0.3
    correa = E.material("lab_goggle_correa", (0.02, 0.03, 0.08), 0.55)
    return marco, cristal, correa


def goggles(E, pos, alto: float):
    """Goggles sueltos, de frente: dos lentes azules, el puente y la correa que da la vuelta por atrás con su hebilla.
    De punta a punta miden 1.3 veces `alto`."""
    w = 1.3 * alto
    marco, cristal, correa = _materiales(E, False)
    v, f, partes = [], [], []
    a, b = 0.2 * w, 0.155 * w
    for sx in (-1, 1):
        cv, cf = _lente(v, f, Vector((sx * 0.245 * w, 0, 0)), sx * math.radians(16), a, b, 0.05 * w, 0.045 * w)
        partes.append((cv, cf, cristal))
    n = 9
    puente = [Vector(((k / (n - 1) - 0.5) * 0.12 * w, -0.045 * w, 0.03 * w + 0.018 * w * math.sin(math.pi * k / (n - 1)))) for k in range(n)]
    _tubo_cerrado(v, f, puente, [Vector((0, -1, 0))] * n, 0.022 * w, 0.02 * w, [Vector((0, 0, 1))] * n, cerrado=False)
    cv, cf = [], []
    for dz in (0.028, -0.028):                     # correa doble, como las de competencia
        arco = []
        for k in range(41):
            t = math.pi * k / 40
            arco.append(Vector((0.47 * w * math.cos(t), 0.07 * w + 0.52 * w * math.sin(t), dz * w * (0.4 + 1.8 * math.sin(t)) + 0.06 * w * math.sin(t))))
        fuera = [Vector((math.cos(math.pi * k / 40), math.sin(math.pi * k / 40), 0)) for k in range(41)]
        _tubo_cerrado(cv, cf, arco, fuera, 0.017 * w, 0.008 * w, [Vector((0, 0, 1))] * 41, cerrado=False)
    o = _objeto("goggles", [(v, f, marco), *partes, (cv, cf, correa)])
    o.location = pos
    return o


def ponerse_goggles(E, actor) -> None:
    """Los goggles puestos: la correa rodea la cabeza por encima de la gorra y todo se mueve con el hueso de la cabeza."""
    from mathutils.bvhtree import BVHTree
    cabeza = _malla(actor, "head")
    sobre = getattr(actor, "gorra", None) or cabeza
    arboles = [BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]) for o in {cabeza, sobre}]
    marco, cristal, correa = _materiales(E, True)
    ojos = _malla(actor, "eyes")
    der = [v.co for v in ojos.data.vertices if v.co.x > 0]
    cx, cz = (sum((g(getattr(p, e) for p in der) for g in (min, max))) / 2 for e in ("x", "z"))

    def piel(origen, d):
        golpes = [h for h in (t.ray_cast(origen, d) for t in arboles) if h[0] is not None]
        return min(golpes, key=lambda h: h[3])[0] if golpes else None

    v, f, partes = [], [], []
    a, b, giro = 0.041, 0.033, math.radians(24)
    y_l = min(p.y for p in der) - 0.012
    for sx in (-1, 1):
        cv, cf = _lente(v, f, Vector((sx * cx, y_l, cz)), sx * giro, a, b, 0.008, 0.012)
        partes.append((cv, cf, cristal))
    n = 9
    puente = []
    for k in range(n):
        x = (k / (n - 1) - 0.5) * 2 * (cx - a * 0.9)
        p = piel(Vector((x, -0.5, cz + 0.008)), Vector((0, 1, 0)))
        puente.append(Vector((x, min(y_l - 0.008, p.y - 0.004) if p else y_l, cz + 0.008)))
    _tubo_cerrado(v, f, puente, [Vector((0, -1, 0))] * n, 0.006, 0.005, [Vector((0, 0, 1))] * n, cerrado=False)
    orilla = Vector((cx + a * math.cos(giro), y_l + a * math.sin(giro), cz))
    ang0 = math.atan2(orilla.y, orilla.x)
    centro, fuera = [], []
    m = 64
    for k in range(m + 1):
        t = ang0 + (math.pi - 2 * ang0) * k / m
        d = Vector((math.cos(t), math.sin(t), 0))
        z = cz + 0.022 * max(0.0, math.sin(t)) + 0.012
        p = piel(d * 0.6 + Vector((0, 0, z)), -d)
        centro.append(p + d * 0.004 if p else d * 0.14 + Vector((0, 0, z)))
        fuera.append(d)
    centro[0], centro[-1] = orilla, Vector((-orilla.x, orilla.y, orilla.z))
    for _ in range(3):                                     # las orejas no la hacen brincar
        centro = [centro[0]] + [(centro[k - 1] + centro[k] * 2 + centro[k + 1]) / 4 for k in range(1, m)] + [centro[-1]]
    cv, cf = [], []
    _tubo_cerrado(cv, cf, centro, fuera, 0.009, 0.0035, [Vector((0, 0, 1))] * (m + 1), cerrado=False)
    o = _objeto("goggles_puestos", [(v, f, marco), *partes, (cv, cf, correa)])
    g = o.vertex_groups.new(name="DEF-Head")
    g.add(range(len(o.data.vertices)), 1.0, "REPLACE")
    o.parent = actor.rig
    w = o.modifiers.new("esqueleto", "ARMATURE")
    w.object = actor.rig
