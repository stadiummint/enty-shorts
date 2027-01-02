"""Ropa y pelo del actor en el laboratorio 3D (ver sports/lab3d.py): short del deporte, gorra y goggles de natación y
pelo corto. Todo se corta y se arma sobre la malla en reposo del actor y se mueve con su esqueleto. Lo usa
sports/escena_lab3d.py después del doblaje; la producción no lo carga.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

from sports import pliegues_lab3d, talla_lab3d

# short de cada deporte, en metros del actor en reposo (mide 1.65): dónde termina y cuánto se abre la pierna.
# Los que no están (golf, béisbol, hockey, americano) juegan de pantalón largo.
SHORTS = {"futbol": (0.555, 0.022), "general": (0.555, 0.022), "voleibol": (0.62, 0.016), "basquet": (0.515, 0.026),
          "tenis": (0.6, 0.02), "atletismo": (0.63, 0.012), "natacion": (0.6, 0.0), "ciclismo": (0.56, 0.0)}
CADERA = 0.8                                  # de aquí para arriba el short queda como el pantalón
TOBILLO = 0.095                               # lo que tapa el tenis


def _malla(actor, nombre: str):
    return actor.malla(nombre)


def _mascara(o):
    """El grupo de vértices con el que el actor esconde la piel que va debajo de la ropa."""
    return o.vertex_groups.get("mask_modifier") or o.vertex_groups["mask"]


def _escondidos(o) -> set:
    """Los vértices de la piel que la máscara del actor esconde: no se dibujan, ni las caras que los tocan."""
    g = _mascara(o).index
    return {v.index for v in o.data.vertices if any(x.group == g and x.weight > 0 for x in v.groups)}


def _tapado(o, tapa) -> None:
    """Cambia qué vértices esconde la máscara del actor: `tapa(vértice, escondido)` dice si queda escondido."""
    g = _mascara(o)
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
# el fondo del short: la vuelta de tela que sale de la orilla de cada pierna y va a dar a la piel del muslo
FONDO = 0.008                                 # lo menos que sube, donde el short va pegado a la pierna
HONDO = 0.032                                 # lo más: donde la pierna del short se abre, por abajo se ve hacia adentro
PENDIENTE = 1.5                               # lo que sube por lo que se abre la orilla: más alto que ancho, pared y no tapón
FILO = 0.8                                    # el doblez de la orilla (0 redondo, 1 de navaja): tela delgada, no un rollo
METE = 0.001                                  # lo que se mete en la piel, para que siga cerrada cuando la pierna se mueve
HUECO = 0.005                                 # lo más que puede quedar abierto entre la orilla libre del short y la piel
VISTA = 0.008                                 # la piel se dibuja entera hasta aquí arriba de donde el fondo la toca
MUSLO = (0.079, -0.028)                       # por dónde pasa el eje del muslo en reposo (x de la pierna izquierda, y)


def _a_la_vista(cuerpo, anillo: list) -> None:
    """La piel de la pierna se dibuja entera hasta `VISTA` arriba de donde el fondo del short la toca (`anillo`: los puntos
    del fondo sobre la piel, en reposo). La máscara esconde vértices y una cara solo se dibuja con todos los suyos a la
    vista: en el actor alto, de malla más abierta en el muslo (un anillo cada 4 o 5 cm), la piel dejaba de dibujarse
    antes de llegar a la orilla del short (8 mm antes en el de época, justo en la orilla en el de voleibol) y por ese
    anillo se veía lo de adentro, negro (lista del 28 dic, 97). Se destapan enteras las caras que bajan de ahí; del lado
    de adentro del muslo, donde el fondo sube poco, la piel también se queda más abajo."""
    from mathutils.kdtree import KDTree
    if not anillo:
        return
    cerca = KDTree(len(anillo))
    for k, co in enumerate(anillo):
        cerca.insert(co, k)
    cerca.balance()
    me = cuerpo.data
    fuera = _escondidos(cuerpo)
    bajo, alto = min(co.z for co in anillo) - 0.1, max(co.z for co in anillo) + VISTA
    destapa = set()
    for q in me.polygons:
        if not fuera.intersection(q.vertices):
            continue
        cos = [me.vertices[i].co for i in q.vertices]
        z = min(co.z for co in cos)
        if not bajo < z < alto or any(abs(co.x) > 0.2 for co in cos):
            continue
        if z < cerca.find(q.center)[0].z + VISTA:
            destapa.update(i for i in q.vertices if i in fuera)
    if destapa:
        _mascara(cuerpo).remove(sorted(destapa))


def _piel(cuerpo, solo_la_que_se_ve: bool = False):
    """La piel del actor en reposo, para medir contra ella. Con `solo_la_que_se_ve`, sin las caras que la máscara esconde
    debajo de la ropa (una cara se dibuja solo con todos sus vértices a la vista)."""
    from mathutils.bvhtree import BVHTree
    fuera = _escondidos(cuerpo) if solo_la_que_se_ve else set()
    return BVHTree.FromPolygons([v.co.copy() for v in cuerpo.data.vertices],
                                [tuple(q.vertices) for q in cuerpo.data.polygons if not fuera.intersection(q.vertices)])


def _abre(co, corte: float, vuelo: float):
    """Lo que el vuelo del short corre un punto de la tela en reposo: nada en la cadera, entero en la orilla, y del lado
    de adentro del muslo casi nada (las dos piernas se tocarían)."""
    k = max(0.0, min(1.0, (CADERA - co.z) / (CADERA - corte)))
    sx = 1 if co.x > 0 else -1
    d = Vector((co.x - sx * MUSLO[0], co.y - MUSLO[1], 0))             # del centro del muslo hacia afuera
    if not vuelo or k <= 0 or d.length < 1e-6:
        return Vector((0, 0, 0))
    d.normalize()
    if d.x * sx < 0:
        d.x *= 0.2
    return d * (vuelo * k)


def _fondo(bm, corte: float, vuelo: float, piel) -> set:
    """El fondo del short recién cortado en `corte` (lista del 28 dic, 97): de la orilla de cada pierna sale una vuelta de
    tela que sube y va a dar a la piel del muslo (`piel`), mientras la orilla se abre con el vuelo. Sin ella, entre la
    orilla y la piel se veía lo de adentro del short, sin luz: una franja negra junto al muslo. Sube más donde la orilla
    queda más abierta (`PENDIENTE` por lo que se abre, de `FONDO` a `HONDO`): bajito y parejo se veía como un tapón, y
    con la orilla redonda, como un rollo acolchonado; así, por abajo se ve hacia adentro de la pierna del short, y la
    orilla lleva filo (`FILO`). Devuelve sus vértices, que ya no se abren. La vuelta mira hacia el mismo lado que la tela
    de la que sale y sigue su dibujo (uv): con el dibujo encimado en un punto, el tejido pintado no tiene hacia dónde ir
    y sale negro."""
    import bmesh
    uv = bm.loops.layers.uv.active
    formas = list(bm.verts.layers.shape.values())
    orilla = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - corte) < 1e-4 for v in e.verts)]
    sube = {}
    for v in {v for e in orilla for v in e.verts}:
        abierta = (v.co + _abre(v.co, corte, vuelo) - piel.find_nearest(v.co)[0]).length
        sube[v] = max(FONDO, min(HONDO, PENDIENTE * abierta))
    filo = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
    for e in orilla:
        e[filo] = FILO
    viejas = {e: e.link_faces[0] for e in orilla}
    nuevo = bmesh.ops.extrude_edge_only(bm, edges=orilla)["geom"]
    vuelta = {g for g in nuevo if isinstance(g, bmesh.types.BMVert)}
    alto = {}
    for e, vieja in viejas.items():
        cara = next(f for f in e.link_faces if f is not vieja)
        cara.smooth, cara.material_index = vieja.smooth, vieja.material_index
        de_vieja = {l.vert: l for l in vieja.loops}
        if next(l for l in cara.loops if l.edge is e).vert is next(l for l in vieja.loops if l.edge is e).vert:
            cara.normal_flip()
        for l in cara.loops:
            if l.vert not in vuelta:
                if uv is not None:
                    l[uv].uv = de_vieja[l.vert][uv].uv
                continue
            abajo = next(q.vert for q in (l.link_loop_next, l.link_loop_prev) if q.vert not in vuelta)
            alto[l.vert] = sube[abajo]
            if uv is None:
                continue
            # el dibujo sigue de largo, más allá de la orilla: lo que avanza hacia arriba en la cara vieja, hacia el otro lado
            la = de_vieja[abajo]
            arriba = max((q for q in (la.link_loop_next, la.link_loop_prev)), key=lambda q: q.vert.co.z)
            largo = (arriba.vert.co - abajo.co).length
            l[uv].uv = la[uv].uv + (la[uv].uv - arriba[uv].uv) * (sube[abajo] / largo if largo > 1e-6 else 0.0)
    for e in bm.edges:
        if e[filo] and not all(v in sube for v in e.verts):               # el filo es solo de la orilla: lo nuevo no lo hereda
            e[filo] = 0.0
    for v in vuelta:
        donde, normal, _cara, _lejos = piel.find_nearest(v.co + Vector((0, 0, alto.get(v, FONDO))))
        d = donde - normal * METE - v.co
        v.co += d
        for capa in formas:
            v[capa] = v[capa] + d
    return vuelta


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
    fondo = _fondo(bm, corte, vuelo, _piel(cuerpo))                 # el fondo no se abre: cierra contra el muslo
    anillo = [v.co.copy() for v in fondo]
    for v in bm.verts:
        if v in fondo:
            continue
        d = _abre(v.co, corte, vuelo)
        if d.length:
            v.co += d
            for capa in formas:
                v[capa] = v[capa] + d
    bm.to_mesh(tela.data)
    bm.free()
    tela["corte"] = corte
    borde = tela.modifiers.new("dobladillo", "SOLIDIFY")            # la tela tiene grueso: no es una orilla de papel
    borde.thickness, borde.offset = 0.005, -1.0
    tela.modifiers.move(len(tela.modifiers) - 1, tela.modifiers.find("Subdivision"))
    descalzo = deporte == "natacion"
    _tapado(cuerpo, lambda co, ya: ya and not (co.z < corte + 0.035 and abs(co.x) < 0.2 and (descalzo or co.z > TOBILLO)))
    _a_la_vista(cuerpo, anillo)                                     # y completa hasta donde el fondo la toca, en cualquier malla


def hueco_del_short(act) -> float | None:
    """Lo que queda abierto, en metros del actor en reposo, entre la orilla libre de abajo del short y la piel del muslo: lo
    más lejos que queda un punto de esa orilla de la piel que sí se dibuja (HUECO_BAJO_EL_SHORT si pasa de `HUECO`). None
    si no lleva short. Se mide en las mallas: contra la piel escondida debajo de la ropa daba 1 mm con el hueco a la vista."""
    from collections import Counter
    tela, cuerpo = act.malla("pantalon"), act.malla("body")
    corte = tela.get("corte") if tela is not None else None
    if corte is None or tela.hide_render:
        return None
    piel = _piel(cuerpo, solo_la_que_se_ve=True)
    cuantas = Counter(e for p in tela.data.polygons for e in p.edge_keys)
    orilla = {i for e, n in cuantas.items() if n == 1 for i in e if tela.data.vertices[i].co.z < corte + 0.05}
    return max((piel.find_nearest(tela.data.vertices[i].co)[3] for i in orilla), default=None)


# ---------------------------------------------------------------- uniforme de fútbol: mangas, medias y botines

HOMBRO = {"rain": {"cuello": (0.052, 1.305), "axila": (0.112, 1.17), "manga": 0.225, "brazo": (0.007, 1.247)}}
TELA = 0.004                                  # lo que engruesa una prenda pegada al cuerpo (`_capa`)


def _capa(actor, nombre: str, cortes: list, grueso, mat, lado: int = 0, teje=None, hacia_adentro: bool = False, base=None, afuera=None):
    """Una prenda pegada al cuerpo: la malla del cuerpo recortada con los planos `cortes` (punto, normal hacia lo que se
    queda) y `grueso(vértice)` metros por fuera de la piel. `lado` 1 o -1: solo esa mitad. `teje(malla, prenda)`, si se
    da, dice en vez de `grueso` cuánto sale cada punto (un dict por vértice); puede quitar los que no van y cambiarles los
    huesos con que se mueven. La tela engruesa la malla hacia afuera; con `hacia_adentro`, hacia la piel: la malla es
    entonces la cara que se ve, justo donde se pidió."""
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
    sale = teje(bm, o) if teje else {v: grueso(v.co) for v in bm.verts}
    formas = list(bm.verts.layers.shape.values())
    for v, d in [(v, v.normal * sale[v]) for v in bm.verts]:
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
    b.thickness, b.offset = TELA, -1.0 if hacia_adentro else 1.0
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


BAJO_LA_BOCA = 0.035                          # la media se corta aquí (metros del actor en reposo): adentro del zapato
ALCANCE = 0.02                                # hasta dónde se busca, desde la piel y por su normal, el cuero que la tapa
METIDO = 0.012                                # y desde cuánto por dentro de la piel: hay cuero que se mete en ella (hasta 9 mm)
SOBRE_LA_BOCA = 0.01                          # la piel bajo la media no se dibuja hasta aquí arriba de donde el zapato la tapa


def _en_su_esqueleto(o):
    """Dónde va la malla de quien actúa en las medidas de su esqueleto, del que cuelga: lo que ella misma guarda. Su lugar
    en el mundo no sirve para comparar dos mallas del mismo actor: el de la que va oculta en pantalla se queda viejo."""
    return o.matrix_parent_inverse @ o.matrix_basis


def _zapato(actor):
    """El calzado de quien actúa, en el reposo de su esqueleto y en las medidas de su cuerpo: `(árbol, caras, puntos, de)`,
    un árbol con sus caras para buscarlo desde la piel y, de cada punto, de qué malla y vértice salió y si es de la mitad
    de espejo (el zapato del actor alto es media malla con espejo: van las dos mitades). Sin la calceta que algunos traen
    cosida (la de Rain, material `.socks`): no es cuero, y se tiñe como la media (`_calceta_del_zapato`). None si no
    lleva zapato."""
    from mathutils.bvhtree import BVHTree
    al_cuerpo = _en_su_esqueleto(actor.malla("body")).inverted()
    puntos, caras, de = [], [], []
    for o in actor.mallas:
        if "shoes" not in o.name or "deformer" in o.name or o.hide_render:
            continue
        a = al_cuerpo @ _en_su_esqueleto(o)
        mat = [slot.material.name.lower() if slot.material else "" for slot in o.material_slots] or [""]
        for signo in (1, -1) if any(m.type == "MIRROR" for m in o.modifiers) else (1,):
            base = len(puntos)
            puntos += [a @ Vector((signo * v.co.x, v.co.y, v.co.z)) for v in o.data.vertices]
            de += [(o, v.index, signo < 0) for v in o.data.vertices]
            caras += [tuple(base + i for i in c.vertices) for c in o.data.polygons if ".socks" not in mat[c.material_index]]
    return (BVHTree.FromPolygons(puntos, caras), caras, puntos, de) if caras else None


def _paredes(arbol, co, normal):
    """El cuero que tapa un punto de la piel, por su normal y desde `METIDO` por dentro de ella: `(a qué distancia de la
    piel va la primera pared, a cuál la última, la cara de la primera, dónde la toca)`; las distancias, negativas si el
    cuero se mete en la piel. None si no lo tapa."""
    desde, falta, hallado = co - normal * METIDO, ALCANCE + METIDO, []
    while falta > 0 and len(hallado) < 12:
        donde, _normal, cara, lejos = arbol.ray_cast(desde, normal, falta)
        if donde is None:
            break
        hallado.append((ALCANCE - falta + lejos, cara, donde))
        desde, falta = donde + normal * 1e-5, falta - lejos - 1e-5
    return (hallado[0][0], hallado[-1][0], hallado[0][1], hallado[0][2]) if hallado else None


def _huesos_del_cuero(actor, zapato, cara: int, donde) -> dict:
    """Los huesos con que se mueve el cuero en ese punto, `{hueso: peso}`: los del vértice más cercano de esa cara. Solo
    huesos que mueven malla (`use_deform`): el zapato trae además grupos de máscaras y de lados. En la mitad de espejo, los
    del otro lado."""
    _arbol, caras, puntos, de = zapato
    o, indice, espejo = de[min(caras[cara], key=lambda i: (puntos[i] - donde).length_squared)]
    mueven = {b.name for b in actor.rig.data.bones if b.use_deform}
    nombres = {g.index: g.name for g in o.vertex_groups}
    pesos = {nombres[g.group]: g.weight for g in o.data.vertices[indice].groups if nombres[g.group] in mueven and g.weight > 0}
    return {talla_lab3d.del_otro_lado(h): w for h, w in pesos.items()} if espejo else pesos


def _hasta_el_zapato(actor, bm, media) -> dict:
    """Cuánto sale de la piel cada punto de la media para que entre al zapato (`talla_lab3d.media`): a la vista adelgaza
    hacia la boca; bajo el cuero va por debajo de él, hasta abajo. La malla es la cara de afuera de la media, la que se
    ve (la tela la engruesa hacia adentro). Iba toda a 6 mm y por fuera del zapato. Y lo que el zapato tapa se mueve con
    el zapato y no con la piel (`talla_lab3d.prende`): cada punto toma los huesos del cuero que lo tapa, poco a poco
    desde la boca, y deja las formas con que la piel se corrige al doblarse. `media` es la prenda: ahí van sus huesos y,
    en el grupo `adentro`, los puntos que van del todo con el zapato (`talla_lab3d.adentro`): a esos el zapato no los
    empuja (`_el_zapato_empuja`) ni los lee la regla (`media_sobre_el_zapato`)."""
    import bmesh
    zapato = _zapato(actor)
    arbol = zapato[0] if zapato else None
    cuero = {v: _paredes(arbol, v.co, v.normal) if arbol else None for v in bm.verts}
    cerca = max((v.co.z for v in bm.verts if cuero[v] is not None), default=-1.0) + talla_lab3d.MEDIA_AFINA
    # lo que se ve de la media es una sola pieza, de arriba hasta la boca del zapato: lo que el rayo no encontró tapado
    # pero no se une con eso (el empeine y los dedos, donde el cuero va más lejos de lo que se busca) va adentro del zapato
    vista = {v for v in bm.verts if cuero[v] is None and v.co.z > cerca}
    cola = list(vista)
    while cola:
        v = cola.pop()
        for orilla in v.link_edges:
            otro = orilla.other_vert(v)
            if otro not in vista and cuero[otro] is None:
                vista.add(otro)
                cola.append(otro)
    if not vista:                                       # una media que no pasa de la boca: todo lo que no va tapado
        vista = {v for v in bm.verts if cuero[v] is None}
    vistos = [v for v in vista if v.co.z <= cerca]
    pesos = bm.verts.layers.deform.verify()
    formas = list(bm.verts.layers.shape.values())
    mueven = {b.name for b in actor.rig.data.bones if b.use_deform}
    adentro = (media.vertex_groups.get("adentro") or media.vertex_groups.new(name="adentro")).index
    nombres = {g.index: g.name for g in media.vertex_groups}
    sale, sobran = {}, []
    for v in bm.verts:
        if v in vista:                                  # a la vista: lo que hay de ese punto de la piel al cuero
            al_borde = arbol.find_nearest(v.co, talla_lab3d.MEDIA_AFINA)[3] if arbol else None
            sale[v] = talla_lab3d.media(al_borde, None)
            continue
        if cuero[v] is None:                            # adentro, con el cuero más lejos de lo que se busca
            donde, _normal, cara, lejos = arbol.find_nearest(v.co)
            cuero[v] = (lejos, lejos, cara, donde)
        primera, ultima, cara, donde = cuero[v]
        afuera = talla_lab3d.media(None, primera, ultima)
        if afuera is None:
            sobran.append(v)
            continue
        sale[v] = afuera
        # tapado: al punto a la vista más cercano, en su pierna; de ahí, cuánto va ya con el zapato
        va = talla_lab3d.prende(min(((o.co - v.co).length for o in vistos if o.co.x * v.co.x > 0), default=None))
        if talla_lab3d.adentro(va):
            v[pesos][adentro] = 1.0
        suyos = talla_lab3d.pesos_de_media({nombres[g]: w for g, w in v[pesos].items() if nombres[g] in mueven},
                                           _huesos_del_cuero(actor, zapato, cara, donde), va)
        for g in [g for g in v[pesos].keys() if nombres[g] in mueven]:
            del v[pesos][g]
        for hueso, peso in suyos.items():
            v[pesos][(media.vertex_groups.get(hueso) or media.vertex_groups.new(name=hueso)).index] = peso
        for forma in formas:                            # lo que la piel se corrige al doblarse no es del zapato
            v[forma] = v.co + (v[forma] - v.co) * (1.0 - va)
    bmesh.ops.delete(bm, geom=sobran, context="VERTS")
    return sale


def _solo_el_cuero(actor, zapato, cosida: list):
    """Una copia del zapato sin la calceta que trae cosida (las caras de los materiales `cosida`), para que a la media
    la empuje solo el cuero. Cuelga del mismo esqueleto y lleva los mismos modificadores y formas, así que se dobla igual
    que el zapato; no se dibuja ni la ve ningún rayo, y no entra a las mallas de quien actúa (no es ropa ni cuerpo)."""
    import bmesh
    copia = zapato.copy()
    copia.data = zapato.data.copy()
    copia.name = f"cuero_{actor.nombre}"
    bm = bmesh.new()
    bm.from_mesh(copia.data)
    bmesh.ops.delete(bm, geom=[c for c in bm.faces if c.material_index in cosida], context="FACES")
    bm.to_mesh(copia.data)
    bm.free()
    bpy.context.collection.objects.link(copia)
    copia.hide_viewport = zapato.hide_viewport
    copia.hide_render = True
    copia.visible_camera = copia.visible_diffuse = copia.visible_glossy = False
    copia.visible_transmission = copia.visible_volume_scatter = copia.visible_shadow = False
    return copia


def _el_zapato_empuja(actor, media) -> None:
    """El cuero empuja la media en cada cuadro: el punto de la media que tiene cuero debajo (por su normal, hacia
    adentro, a `ALCANCE` o menos) queda `BAJO_EL_CUERO` por debajo de él. La media que se ve sigue a la pierna y el zapato
    al pie: con el tobillo muy doblado el cuello del zapato se mete en la pierna, y la media le montaba la orilla (30 dic:
    al actor alto, hasta 16.6 mm por atrás del talón en la patada; a la actriz chica, 14.4). Solo hacia adentro: empujando
    también por la normal hacia afuera, el punto que ya iba bajo el cuero salía por encima. No se empuja lo que va del todo
    con el zapato (grupo `adentro`). El zapato que trae calceta cosida en la misma malla (`.socks`, o ya teñida como la
    media: el de Rain) empuja con una copia sin ella (`_solo_el_cuero`): entera, la tomaría por cuero y metería la media
    debajo de la calceta."""
    de_media = {slot.material for slot in media.material_slots if slot.material}
    for o in list(actor.mallas):
        if "shoes" not in o.name or "deformer" in o.name or o.hide_render:
            continue
        cosida = [i for i, slot in enumerate(o.material_slots)
                  if slot.material and (slot.material in de_media or ".socks" in slot.material.name.lower())]
        m = media.modifiers.new(f"empuja_{o.name}", "SHRINKWRAP")
        m.target, m.wrap_method = _solo_el_cuero(actor, o, cosida) if cosida else o, "PROJECT"
        m.use_negative_direction, m.use_positive_direction = True, False
        m.use_project_x = m.use_project_y = m.use_project_z = False       # por la normal de cada punto
        m.project_limit, m.offset, m.cull_face = ALCANCE, -talla_lab3d.BAJO_EL_CUERO, "OFF"
        m.vertex_group, m.invert_vertex_group = "adentro", True
        media.modifiers.move(len(media.modifiers) - 1, media.modifiers.find("grueso"))   # ya doblada y antes de engrosar


def _piel_bajo_la_media(actor) -> None:
    """La piel que la media tapa junto al zapato no se dibuja: hasta `SOBRE_LA_BOCA` arriba de donde el zapato la tapa.
    Ahí la media va delgada o por debajo del cuero, y la piel, que se dobla con la espinilla, asomaba entre la media y la
    lengüeta con el pie de puntas (una mancha de piel, vista muy de cerca el 30 dic). Va después del short, que la enseña."""
    zapato, cuerpo = _zapato(actor), actor.malla("body")
    if not zapato:
        return
    tapada = [v.co.z for v in cuerpo.data.vertices
              if BAJO_LA_BOCA < v.co.z < 0.2 and abs(v.co.x) < 0.22 and _paredes(zapato[0], v.co, v.normal) is not None]
    if tapada:
        tope = max(tapada) + SOBRE_LA_BOCA
        _tapado(cuerpo, lambda co, ya: ya or (co.z < tope and abs(co.x) < 0.22))


def media_sobre_el_zapato(actor, cuadros: list, muestras: int = 16) -> list:
    """Lo que mide MEDIA_SOBRE_EL_ZAPATO (`talla_lab3d.revisar_media`): `[(cuadro, lado, metros de quien actúa)]`, por
    cada punto de la cara de afuera de su media que se ve (sin cuero por fuera) y tiene cuero debajo, cuánto. Con las
    mallas como salen en el render, ya dobladas y con la media ya empujada por el zapato, en `muestras` de los cuadros
    que se visten: la media sin engrosar (su malla es la cara de afuera) y el calzado sin la calceta que algunos traen
    cosida (`.socks`, o ya teñida con el material de la media: es media, no cuero), los dos sin subdividir. No se leen
    los puntos que van del todo con el zapato (grupo `adentro`): se mueven pegados al cuero que los tapa; si al vestir no
    se halló el zapato, ninguno va marcado y se leen todos. Tampoco los cuadros en que la media o el zapato no se dibujan
    (hay tomas que esconden a quien actúa): se mira en cada cuadro, ya evaluado. Mientras se mide, esas mallas se
    evalúan; al terminar quedan como estaban. Sin media o sin zapato, nada."""
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene
    media = next((o for o in actor.mallas if o.name.split(".")[0] == "medias"), None)
    calza = [o for o in actor.mallas if "shoes" in o.name and "deformer" not in o.name]
    if media is None or not calza or not cuadros:
        return []
    de_media = {slot.material for slot in media.material_slots if slot.material}
    adentro = media.vertex_groups.get("adentro")
    empujan = [m.target for m in media.modifiers if m.type == "SHRINKWRAP" and m.target is not None]
    evaluar = list(dict.fromkeys([media] + [o for o in actor.mallas if "shoe" in o.name.lower()] + empujan))
    antes = [(o, o.hide_viewport, [(m, m.show_viewport) for m in o.modifiers]) for o in evaluar]
    for o in evaluar:
        o.hide_viewport = False
        for m in o.modifiers:
            m.show_viewport = m.show_render and m.type != "SUBSURF" and not (o is media and m.type == "SOLIDIFY")
    out, cuadro0 = [], sc.frame_current
    for f in sorted(cuadros)[::max(1, len(cuadros) // muestras)]:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        if media.evaluated_get(dg).hide_render:
            continue                                    # en este cuadro no se dibuja: hay tomas que esconden a quien actúa
        puntos, caras = [], []
        for o in calza:
            if o.evaluated_get(dg).hide_render:
                continue
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            es_media = [bool(slot.material) and (slot.material in de_media or ".socks" in slot.material.name.lower())
                        for slot in o.material_slots] or [False]
            base = len(puntos)
            puntos += [ev.matrix_world @ v.co for v in me.vertices]
            caras += [tuple(base + i for i in c.vertices) for c in me.polygons if not es_media[c.material_index]]
            ev.to_mesh_clear()
        if not caras:
            continue
        cuero = BVHTree.FromPolygons(puntos, caras)
        tobillos = {lado: actor.mundo(f"FK-Foot.{lado.upper()}") for lado in "lr"}
        ev = media.evaluated_get(dg)
        me = ev.to_mesh()
        giro = ev.matrix_world.to_3x3()
        for v in me.vertices:
            if adentro is not None and any(g.group == adentro.index and g.weight > 0 for g in v.groups):
                continue                                # va del todo con el zapato, dentro de él
            n = (giro @ v.normal).normalized()
            afuera = ev.matrix_world @ v.co
            if cuero.ray_cast(afuera, n, ALCANCE * actor.s)[0] is not None:
                continue                                # el cuero lo tapa: no se ve
            debajo = cuero.ray_cast(afuera, -n, ALCANCE * actor.s)
            if debajo[0] is not None:
                lado = min("lr", key=lambda x: (afuera - tobillos[x]).length_squared)
                out.append((f, lado, debajo[3] / actor.s))
        ev.to_mesh_clear()
    for o, escondida, mods in antes:
        o.hide_viewport = escondida
        for m, se_ve in mods:
            m.show_viewport = se_ve
    sc.frame_set(cuadro0)
    return out


def _calceta_del_zapato(actor, mat) -> None:
    """La calceta que el zapato trae cosida (la de Rain), del material de la media: asoma por la boca del zapato y la
    media, que ahí va delgada, sigue en ella. De otro color se vería una calceta bajo la otra."""
    for o in actor.mallas:
        if "shoes" not in o.name or "deformer" in o.name:
            continue
        for slot in o.material_slots:
            if slot.material and ".socks" in slot.material.name.lower():
                slot.material = mat


def medias(actor, mat, alto: float = 0.4) -> None:
    """La media, de adentro del zapato hasta `alto` (metros del actor en reposo): la piel de la pierna hacia afuera."""
    tejida = _capa(actor, "medias", [((0, 0, BAJO_LA_BOCA), (0, 0, 1)), ((0, 0, alto), (0, 0, -1)), ((0.22, 0, 0), (-1, 0, 0)), ((-0.22, 0, 0), (1, 0, 0))],
                   None, mat, teje=lambda bm, prenda: _hasta_el_zapato(actor, bm, prenda), hacia_adentro=True)
    _el_zapato_empuja(actor, tejida)
    _piel_bajo_la_media(actor)


def suela_aparte(actor, color) -> None:
    """La suela y la tira del talón, del color `color`: en la malla de los dos el cuero y la suela son una sola pieza de un
    color, y de espaldas los tenis se veían como un bloque sin suela ni detalle (lista del 28 dic, L37)."""
    for o in actor.mallas:
        if o.name.split(".")[0] not in ("GEO-rain-shoes", "GEO-snow-shoes_base") or not o.material_slots:
            continue
        me = o.data
        if me.get("suela_aparte") is None:
            base = o.material_slots[0].material
            if base is None or not base.node_tree:
                continue
            m = base.copy()
            m.name = "lab_suela"
            me.materials.append(m)
            i = len(me.materials) - 1
            cuero = [q for q in me.polygons if q.material_index == 0]
            bajo = min(v.co.z for v in me.vertices)
            atras = max(v.co.y for v in me.vertices)
            tira = [v.co for v in me.vertices if v.co.x > 0 and v.co.y > atras - 0.02]
            medio = (min(c.x for c in tira) + max(c.x for c in tira)) / 2
            for q in cuero:
                if talla_lab3d.es_suela(q.center.z, bajo) or talla_lab3d.es_talon(q.center, atras, medio):
                    q.material_index = i
            me["suela_aparte"] = i
        m = o.material_slots[me["suela_aparte"]].material
        b = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
        for enlace in list(b.inputs["Base Color"].links):
            m.node_tree.links.remove(enlace)
        b.inputs["Base Color"].default_value = (*color, 1)


def botines(actor, color, suela=(0.85, 0.85, 0.85), aparte: bool = True) -> None:
    """El calzado del actor teñido de botín: cuero de un color, agujetas y suela claras (`aparte`: `suela_aparte`)."""
    for o in actor.mallas:
        if "shoes" not in o.name or "deformer" in o.name:
            continue
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.node_tree:
                continue
            n = m.name.lower()
            if ".metal" in n or ".socks" in n or n.startswith(("lab_suela", "lab_calceta", "lab_media")):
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
    if aparte:
        suela_aparte(actor, suela)


DE_TENIS = {"tenis", "basquet", "voleibol", "atletismo", "beisbol", "americano", "golf", "ciclismo"}      # se veían las sandalias del actor


def tenis(E, actor, color, de_largo: bool = False) -> None:
    """Tenis del color de la playera con suela blanca y calceta corta. De blanco (Wimbledon), la calceta va más oscura: con
    todo blanco parecían una sola bota."""
    blanco = sum(color) > 2.2
    calceta = E.material(f"lab_calceta{int(blanco)}", (0.42, 0.44, 0.46) if blanco else (0.86, 0.86, 0.84), 0.8)
    con_media = not (de_largo and actor.nombre == "snow")  # su pantalón va pegado al tobillo: la calceta salía por la tela, a manchas
    if con_media:
        medias(actor, calceta, 0.2)
    botines(actor, (0.88, 0.88, 0.87) if blanco else tuple(c * 0.8 for c in color))
    if con_media:
        _calceta_del_zapato(actor, calceta)


def uniforme_futbol(E, actor, color, portero: bool = False) -> None:
    """Mangas, medias del color de la playera y botines; el portero, además, con guantes."""
    clave = "_".join(f"{c:.2f}" for c in color)
    mangas(actor, E.material(f"lab_manga_{clave}", color, 0.6))
    media = E.material(f"lab_media_{clave}", color, 0.75)
    medias(actor, media)
    botines(actor, (0.02, 0.02, 0.025) if sum(color) > 1.6 else (0.92, 0.92, 0.9), (0.9, 0.35, 0.02) if sum(color) <= 1.6 else (0.9, 0.9, 0.9))
    _calceta_del_zapato(actor, media)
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


# ---------------------------------------------------------------- pliegues de la tela (pliegues_lab3d)

HUESOS_TELA = (("cadera", "FK-Thigh"), ("rodilla", "FK-Shin"), ("tobillo", "FK-Foot"), ("hombro", "FK-Upperarm"),
               ("codo", "FK-Forearm"), ("muneca", "FK-Hand"))
DEFORMA = 2.4                 # cuánto se tuerce cada pliegue (radianes de su onda): sin esto salían rayas de persiana
GRANO_DEFORMA = 24.0          # por metro: lo que mide el ruido que los tuerce
GRANO_ALTO = 11.0             # y el que los hace nacer y morir a lo largo
GRANO_CAIDA = 9.0             # el que tuerce los que cuelgan: más grande que su onda, para que ondulen sin romperse
CRESTA = 1.6                  # las crestas, más angostas que los valles


def _coyunturas(act, reposo: bool = False) -> dict:
    """Los puntos del cuerpo del actor con los que se miden los pliegues: en reposo (metros del actor) o como están en
    el cuadro (en el mundo; los ángulos salen igual)."""
    pos = {}
    for nombre, hueso in HUESOS_TELA:
        for s in "lr":
            b = f"{hueso}.{s.upper()}"
            pos[f"{nombre}_{s}"] = tuple(act.pb[b].bone.head_local) if reposo else tuple(act.mundo(b))
    for nombre, b in (("cintura", "FK-Spine"), ("cuello", "FK-Neck")):
        pos[nombre] = tuple(act.pb[b].bone.head_local) if reposo else tuple(act.mundo(b))
    return pos


def _prendas(act) -> list:
    """(qué es, malla) de cada prenda suelta que se ve: el pantalón, la playera y las mangas largas."""
    prendas = [(parte, act.malla(parte)) for parte in ("pantalon", "playera")]
    prendas += [("manga", o) for o in act.mallas if o.name.startswith("manga_larga")]
    return [(parte, o) for parte, o in prendas if o is not None and not o.hide_render]


def _relieve(m, zonas: list, caidas: list, semilla: tuple) -> None:
    """Los pliegues en el material de una prenda. El alto de la tela en cada punto es la suma de sus zonas (la máscara de
    la zona por sus crestas por su fuerza, que es una propiedad de la prenda: `plg_<zona>_<l|r>`) más la caída, y sale
    por el desplazamiento: levanta la malla (como relieve pintado casi no se veía en tela oscura). Todo se mide en la
    posición de reposo de la tela, para que los pliegues vayan pegados a ella y no resbalen al moverse el cuerpo."""
    nt = m.node_tree
    N, L = nt.nodes, nt.links

    def mate(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for k, v in enumerate((a, b, c)):
            if v is None:
                continue
            if hasattr(v, "node"):
                L.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = v
        return n.outputs[0]

    def vec(op, a, b):
        n = N.new("ShaderNodeVectorMath")
        n.operation = op
        for k, v in enumerate((a, b)):
            if hasattr(v, "node"):
                L.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = v
        return n.outputs["Value"] if op == "DOT_PRODUCT" else n.outputs[0]

    def fuerza(nombre):
        n = N.new("ShaderNodeAttribute")
        n.attribute_type = "OBJECT"
        n.attribute_name = nombre
        return n.outputs["Fac"] if "Fac" in n.outputs else n.outputs["Factor"]

    def ruido(donde, grano):
        n = N.new("ShaderNodeTexNoise")
        n.noise_dimensions = "3D"
        n.inputs["Scale"].default_value = grano
        n.inputs["Detail"].default_value = 1.0
        L.new(donde, n.inputs["Vector"])
        return n.outputs["Fac"] if "Fac" in n.outputs else n.outputs["Factor"]

    def crestas(vueltas, tuerce, corre):
        """De 0 a 1: la onda de `vueltas` (ya en vueltas enteras), torcida por el ruido y corrida `corre`."""
        base = mate("MULTIPLY_ADD", vueltas, 2.0 * math.pi, corre - DEFORMA)
        return mate("MULTIPLY_ADD", mate("SINE", mate("MULTIPLY_ADD", tuerce, 2.0 * DEFORMA, base)), 0.5, 0.5)

    reposo = N.new("ShaderNodeAttribute")
    reposo.attribute_type, reposo.attribute_name = "GEOMETRY", "rest_position"
    aqui = reposo.outputs["Vector"]
    xyz = N.new("ShaderNodeSeparateXYZ")
    L.new(aqui, xyz.inputs[0])
    espejo = N.new("ShaderNodeCombineXYZ")
    L.new(mate("ABSOLUTE", xyz.outputs["X"]), espejo.inputs["X"])
    L.new(xyz.outputs["Y"], espejo.inputs["Y"])
    L.new(xyz.outputs["Z"], espejo.inputs["Z"])
    izquierda = mate("GREATER_THAN", xyz.outputs["X"], 0.0)
    corrido = vec("ADD", aqui, tuple(semilla))                        # cada personaje, su dibujo (130)
    tuerce = ruido(corrido, GRANO_DEFORMA)
    # la caída se mide con la altura encogida: sus pliegues cambian despacio hacia abajo (largos) y aprisa a lo ancho
    colgado = vec("MULTIPLY", corrido, (1.0, 1.0, 1.0 / pliegues_lab3d.CAIDA["largo"]))
    ondula = ruido(colgado, GRANO_CAIDA)
    nace = mate("MULTIPLY_ADD", ruido(colgado, GRANO_ALTO), 1.1, 0.25)
    total = None
    for k, z in enumerate(zonas):
        medida = pliegues_lab3d.ZONAS[z["zona"]]
        d = vec("SUBTRACT", aqui if z["central"] else espejo.outputs[0], z["centro"])
        q = N.new("ShaderNodeCombineXYZ")
        for eje, e, sigma in zip("XYZ", "uvn", z["sigma"]):
            L.new(vec("DOT_PRODUCT", d, tuple(c / sigma for c in z[e])), q.inputs[eje])
        en = N.new("ShaderNodeSeparateXYZ")
        L.new(q.outputs[0], en.inputs[0])
        # la máscara de `pliegues_lab3d.mascara`: entera del lado donde la tela se junta y nada donde se estira
        junta = N.new("ShaderNodeMapRange")
        junta.interpolation_type = "SMOOTHSTEP"
        L.new(en.outputs["Z"], junta.inputs[0])
        for j, v in enumerate((*pliegues_lab3d.VUELTA, 0.0, 1.0), 1):
            junta.inputs[j].default_value = v
        cerca = mate("EXPONENT", mate("MULTIPLY", mate("ADD", mate("MULTIPLY", en.outputs["X"], en.outputs["X"]),
                                                       mate("MULTIPLY", en.outputs["Y"], en.outputs["Y"])), -1.0))
        mascara = mate("MULTIPLY", cerca, junta.outputs[0])
        cresta = mate("POWER", crestas(mate("MULTIPLY", en.outputs["X"], z["sigma"][0] / medida["onda"]), tuerce,
                                       2.0 * math.pi * semilla[k % 3] + 1.7 * k), CRESTA)
        if z["central"]:
            cuanta = fuerza(f"plg_{z['zona']}")
        else:
            de_l, de_r = fuerza(f"plg_{z['zona']}_l"), fuerza(f"plg_{z['zona']}_r")
            cuanta = mate("MULTIPLY_ADD", izquierda, mate("SUBTRACT", de_l, de_r), de_r)
        alto = mate("MULTIPLY", mate("MULTIPLY", mascara, cresta), mate("MULTIPLY", cuanta, medida["alto"]))
        total = alto if total is None else mate("ADD", total, alto)
    for c in caidas:
        d = N.new("ShaderNodeSeparateXYZ")
        L.new(vec("SUBTRACT", aqui if c["central"] else espejo.outputs[0], (c["eje"][0], c["eje"][1], 0.0)), d.inputs[0])
        vuelta = mate("MULTIPLY", mate("ARCTAN2", d.outputs["X"], mate("MULTIPLY", d.outputs["Y"], -1.0)), c["vueltas"] / (2.0 * math.pi))
        cuelga = N.new("ShaderNodeMapRange")
        cuelga.interpolation_type = "SMOOTHSTEP"
        L.new(d.outputs["Z"], cuelga.inputs[0])
        for k, v in enumerate((c["z0"], c["z1"], 1.0, c["resto"]), 1):
            cuelga.inputs[k].default_value = v
        alto = mate("MULTIPLY", mate("MULTIPLY", crestas(vuelta, ondula, 2.0 * math.pi * semilla[0]), cuelga.outputs[0]),
                    mate("MULTIPLY", nace, pliegues_lab3d.CAIDA["alto"] * c["alto"]))
        total = alto if total is None else mate("ADD", total, alto)
    if total is None:
        return
    sube = N.new("ShaderNodeDisplacement")
    sube.inputs["Midlevel"].default_value = 0.0                       # solo hacia afuera: hacia adentro está la piel
    sube.inputs["Scale"].default_value = 1.0
    L.new(total, sube.inputs["Height"])
    sale = next(n for n in N if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    if sale.inputs["Displacement"].is_linked:
        L.new(vec("ADD", sale.inputs["Displacement"].links[0].from_socket, sube.outputs[0]), sale.inputs["Displacement"])
    else:
        L.new(sube.outputs[0], sale.inputs["Displacement"])
    # solo la malla: con el relieve pintado encima de la malla ya levantada (los dos a la vez), la luz de lado dejaba manchas
    # oscuras en la tela clara, donde lo pintado y lo levantado no coincidían
    m.displacement_method = "DISPLACEMENT"
    m["pliegues"] = 1


def arrugar(act, i: int) -> list:
    """Los pliegues de la ropa del actor `i` de la escena (lista del 28 dic: 130, 160 y 161): cada prenda suelta lleva en
    su material los de sus zonas y la caída de la tela, corrida distinto en cada personaje. Va después de vestirlo (el
    short ya cortado, la manga larga ya puesta). Las fuerzas las pone `plegar`, con la pose de cada cuadro."""
    reposo = _coyunturas(act, True)
    cuerpo = {k[:-2]: v for k, v in reposo.items() if k.endswith("_l")}
    cuerpo["cintura"] = reposo["cintura"]
    act.tela_reposo = pliegues_lab3d.medidas(reposo)
    semilla = pliegues_lab3d.semilla(i)
    act.tela = []
    for parte, o in _prendas(act):
        zonas = [pliegues_lab3d.donde(z, cuerpo) for z in pliegues_lab3d.PRENDAS[parte]]
        # solo las zonas que la prenda cubre: el short no llega a la corva ni la camiseta sin mangas al codo
        zonas = [z for z in zonas if any(pliegues_lab3d.mascara(z, v.co) > 0.5 for v in o.data.vertices)]
        alto = [v.co.z for v in o.data.vertices]
        caidas = pliegues_lab3d.caida(parte, cuerpo, min(alto), max(alto))
        o.add_rest_position_attribute = True
        for z in zonas:
            for nombre in ([f"plg_{z['zona']}"] if z["central"] else [f"plg_{z['zona']}_l", f"plg_{z['zona']}_r"]):
                o[nombre] = 0.0
        for slot in o.material_slots:
            m = slot.material
            if m and m.node_tree and not m.get("pliegues") and any(n.type == "BSDF_PRINCIPLED" for n in m.node_tree.nodes):
                _relieve(m, zonas, caidas, semilla)
        act.tela.append({"parte": parte, "malla": o, "zonas": [z["zona"] for z in zonas]})
    return act.tela


def plegar(act, cuadros: list) -> dict:
    """La fuerza de cada pliegue, cuadro por cuadro, con el cuerpo como quedó: una llave por cuadro en las propiedades de
    cada prenda. Devuelve lo más que llegó cada una en la toma."""
    sc = bpy.context.scene
    tope = {}
    for f in cuadros:
        sc.frame_set(f)
        act._upd()
        fuerzas = pliegues_lab3d.fuerzas(pliegues_lab3d.medidas(_coyunturas(act)), act.tela_reposo)
        for nombre, v in fuerzas.items():
            tope[nombre] = max(tope.get(nombre, 0.0), v)
        for prenda in act.tela:
            o = prenda["malla"]
            for nombre, v in fuerzas.items():
                if nombre in o.keys():
                    o[nombre] = v
                    o.keyframe_insert(f'["{nombre}"]', frame=f)
    return tope


def sin_pliegues(act, tope: dict, desde: float = 0.5) -> list:
    """(prenda, zona) de cada zona que se dobla en la toma (su fuerza pasa de `desde`) sobre una prenda que la cubre y
    que no quedó con su relieve: otro paso le cambió el material, o la propiedad no llegó. TELA_SIN_PLIEGUES."""
    faltan = []
    for prenda in act.tela:
        o = prenda["malla"]
        con_relieve = all(s.material is None or not s.material.node_tree or s.material.get("pliegues") for s in o.material_slots)
        for zona in prenda["zonas"]:
            nombres = [n for n in tope if n == f"plg_{zona}" or n.startswith(f"plg_{zona}_")]
            if max((tope[n] for n in nombres), default=0.0) < desde:
                continue
            animada = o.animation_data is not None and all(n in o.keys() for n in nombres)
            if not (con_relieve and animada and o.add_rest_position_attribute):
                faltan.append((prenda["parte"], zona))
    return faltan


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
