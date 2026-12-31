"""El reparto del laboratorio 3D (ver sports/lab3d.py): quién actúa cada personaje de la escena.

SM (24 dic): «tres personajes iguales en la misma escena, eso no es coherente». Antes todos eran la misma actriz con otro
color de pelo y de piel. Aquí cada persona tiene su cuerpo (Rain o Snow, de Blender Studio), su cara (`rasgos`: ancho,
largo, mandíbula y nariz, deformando la malla en reposo), su pelo y su tono de piel.
"""
from __future__ import annotations

import bpy
from mathutils import Vector

from sports import complexion_lab3d
from sports import ropa_lab3d as R

# actor, color de pelo y de piel (matiz, saturación, brillo sobre el del actor), rasgos de la cara y peinado
REPARTO = {
    "rain": {"actor": "rain"},
    "snow": {"actor": "snow", "ancho": 1.04},
    "ada": {"actor": "rain", "ancho": 1.08, "tinte": ((0.49, 1.6, 3.2), (0.5, 0.72, 2.3)), "pelo": "corto",
            "rasgos": {"ancho": 1.10, "largo": 0.92, "mandibula": 0.90, "nariz": 1.35}},
    "leo": {"actor": "snow", "ancho": 0.93, "tinte": ((0.5, 0.8, 1.0), (0.5, 0.85, 1.75)), "pelo": "rapado",
            "rasgos": {"ancho": 0.93, "largo": 1.06, "mandibula": 1.12, "nariz": 0.8}},
    "teo": {"actor": "snow", "tinte": ((0.5, 1.2, 0.35), (0.5, 1.1, 0.62)), "pelo": "rapado",           # el quinto del pelotón
            "rasgos": {"ancho": 1.07, "largo": 0.95, "mandibula": 0.9, "nariz": 1.3}},
}
ORDEN = ("rain", "snow", "ada", "leo", "teo")           # el protagonista, y los demás en el orden en que entran a la escena

# la cabeza de cada actor en reposo (metros): barbilla, ojos, coronilla y punta de la nariz
CABEZA = {"rain": {"barba": 1.355, "ojos": 1.475, "nariz": (-0.128, 1.435)}, "snow": {"barba": 1.475, "ojos": 1.625, "nariz": (-0.14, 1.585)}}


E = None                # sports.escena3d, como lo corre Blender, y el deporte de la escena (los pone escena_lab3d.escena)
DEPORTE = ""


def repartir(personajes: list, fichas: dict | None = None) -> None:
    """A cada muñeco, su persona. Nadie se repite en la escena (hasta cinco). Con `fichas` (lab3d.fichas), el protagonista
    es la persona real del guion, los de su equipo llevan su uniforme y los de enfrente el del rival."""
    fichas = fichas or {}
    if fichas and personajes:
        mio, van = personajes[0].equipo, {"suyo": 0, "rival": 0}
        for i, p in enumerate(personajes):
            if getattr(p, "guantes", False):           # el portero viste distinto a todos
                continue
            lado = "suyo" if p.equipo == mio else "rival"
            f = fichas.get("prota") if i == 0 else fichas.get("acompana") if i == 1 and "acompana" in fichas else None
            if f is None and i and van[lado] < len(fichas.get(lado, ())):
                f = fichas[lado][van[lado]]
                van[lado] += 1
            if f and f.get("uniforme"):
                p.persona = f"ficha:{f['clave']}"
                REPARTO[p.persona] = {"actor": "snow", "ficha": f}
    for i, p in enumerate(personajes):
        if not getattr(p, "persona", None):
            p.persona = ORDEN[i % len(ORDEN)]


def caracterizar(act, quien: str) -> None:
    d = REPARTO[quien]
    if d.get("ficha"):
        from sports import fichas_lab3d as K, lab3d
        f = d["ficha"]
        rasgos(act, **lab3d.rasgos(f))
        esculpir(act, f.get("ancho", 1.0))
        K.caracterizar(E, act, f)
        K.uniforme(E, act, f["uniforme"], DEPORTE)
        act.ficha = f
        return
    if d.get("tinte"):
        act.tenir(*d["tinte"])
    if d.get("rasgos"):
        rasgos(act, **d["rasgos"])
    esculpir(act, d.get("ancho", 1.0))
    if d.get("pelo") == "corto":
        R.pelo_corto(act)
    elif d.get("pelo") == "rapado":
        rapado(act)


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def rasgos(act, ancho=1.0, largo=1.0, mandibula=1.0, nariz=1.0) -> None:
    """Otra cara con la misma malla: se mueve cada vértice de la cabeza (y sus formas) en reposo; el esqueleto de la cara
    sigue sirviendo igual porque los cambios son de milímetros."""
    c = CABEZA[act.nombre]
    barba, ojos, (yn, zn) = c["barba"], c["ojos"], c["nariz"]

    def f(co: Vector) -> Vector:
        w = _suave((co.z - (barba - 0.07)) / 0.07)                     # el cuello no cambia
        if w <= 0 or abs(co.x) > 0.2:
            return co
        abajo = _suave((ojos - co.z) / (ojos - barba))
        kx = 1 + (ancho * (1 + (mandibula - 1) * abajo) - 1) * w
        z = co.z + (co.z - ojos) * (largo - 1) * w
        d = Vector((co.x, co.y - yn, co.z - zn)).length
        g = _suave(1 - d / 0.055) * (nariz - 1)
        return Vector((co.x * (kx + 0.6 * g), co.y + (co.y - (yn + 0.05)) * 0.45 * g, z + (co.z - zn) * 0.3 * g))

    _mover_en_reposo(act, f, barba - 0.07)


def esculpir(act, ancho: float = 1.0) -> None:
    """El cuerpo de esta persona (`complexion_lab3d`): su complexión, sus pantorrillas, sus rodillas, sus clavículas y su
    dedo índice. Va antes de vestirla: la media, el short y los pliegues salen de la piel ya esculpida."""
    _mover_en_reposo(act, lambda co: Vector(complexion_lab3d.mueve(tuple(co), act.nombre, ancho)), 0.0)


def _mover_en_reposo(act, f, desde: float) -> None:
    """Cada punto de las mallas del actor en reposo a donde diga `f`, con sus formas. `desde`: las mallas que no llegan a esa
    altura no se tocan."""
    for o in act.mallas:
        if o.name.startswith("WGT") or any(m.type == "SURFACE_DEFORM" for m in o.modifiers):
            continue
        me = o.data
        base = [v.co.copy() for v in me.vertices]
        if not base or max(v.z for v in base) < desde:
            continue
        nuevo = [f(v) for v in base]
        if me.shape_keys:
            for k in me.shape_keys.key_blocks:
                for i, (a, b) in enumerate(zip(base, nuevo)):
                    if a != b:
                        k.data[i].co = k.data[i].co + (b - a)
        for v, b in zip(me.vertices, nuevo):
            v.co = b


def rapado(act) -> None:
    """Pelo al ras: la capa del pelo se pega al cráneo."""
    o = act.malla("hair_base")
    if o is None:
        return
    centro = Vector((0, 0.0, CABEZA[act.nombre]["ojos"] + 0.02))
    me = o.data
    from mathutils.bvhtree import BVHTree
    cabeza = act.malla("body")
    arbol = BVHTree.FromPolygons([v.co for v in cabeza.data.vertices], [p.vertices for p in cabeza.data.polygons])
    llaves = me.shape_keys.key_blocks if me.shape_keys else ()
    for i, v in enumerate(me.vertices):
        loc, nor, _, _ = arbol.find_nearest(v.co)
        if loc is None:
            continue
        fuera = (loc - centro).normalized()
        d = loc + fuera * min(0.007, (v.co - loc).length) - v.co
        v.co += d
        for k in llaves:
            k.data[i].co = k.data[i].co + d
