"""Control de calidad de una escena 3D, sin renderizar: arma la escena, avanza cuadro por cuadro y mide.

Cada regla nació de un error que SM vio en un video. Si la regla falla, el error se vuelve a ver, así que se
corrige el código hasta que pase en todos los deportes y tipos de escena (ver CALIDAD.md).

Reglas:
  CUERPOS_SE_ATRAVIESAN   dos personajes se meten uno dentro del otro
  OBJETO_ATRAVIESA        un personaje atraviesa un objeto sólido (columna, texto, poste, trofeo, podio)
  BALON_ATRAVIESA         el balón se mete en el cuerpo (más de un tercio de su radio; manos y pies tocan, no entran)
  BRAZO_ATRAVIESA_CUERPO  la mano o el antebrazo de un personaje entran en su propio tronco, cadera o cabeza
  PIERNAS_SE_CRUZAN       una pierna atraviesa la otra
  CODO_AL_REVES           el codo se dobla hacia afuera (brazo "chueco")
  RODILLA_AL_REVES        la rodilla se dobla hacia adelante
  PIE_BAJO_EL_PISO        un pie se hunde en el piso
  BALON_ATRAVIESA_RED     el balón pasa a través de la red de la portería
  SALTO_MECANICO          brincos idénticos y periódicos (más de 2 seguidos con el mismo ritmo)
"""
from __future__ import annotations

import json
import math
from collections import defaultdict

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PARTES_CUERPO = {"tronco", "pelvis", "cabeza", "cuellopiel"}
PARTES_BRAZO = {"antebrazo", "manoesf", "pulgar"}
PARTES_MANO_PIE = {"manoesf", "pulgar", "pie", "pierna", "antebrazo"}   # con estas se toca el balón


def _parte(o) -> str:
    n = o.get("parte", "")
    if n.endswith(("_l", "_r")):
        return n[:-2]
    return n.rstrip("-1")


def _lado(o) -> str:
    n = o.get("parte", "")
    return n[-1] if n.endswith(("_l", "_r")) else ""


class _Malla:
    __slots__ = ("o", "bvh", "verts", "min", "max")

    def __init__(self, o, dg, paso: int = 1):
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        mw = o.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        polys = [tuple(p.vertices) for p in me.polygons]
        ev.to_mesh_clear()
        self.o = o
        self.verts = vs[::paso] if vs else []
        self.bvh = BVHTree.FromPolygons(vs, polys) if polys else None
        if vs:
            self.min = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
            self.max = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        else:
            self.min = self.max = Vector()

    def toca(self, otra, margen=0.0) -> bool:
        return all(self.min[i] - margen <= otra.max[i] and otra.min[i] - margen <= self.max[i] for i in range(3))

    def hondura(self, otra) -> float:
        """Lo más hondo que un vértice de esta malla entra en `otra` (malla cerrada). 0 si no entra."""
        if otra.bvh is None:
            return 0.0
        peor = 0.0
        for v in self.verts:
            if not all(otra.min[i] <= v[i] <= otra.max[i] for i in range(3)):
                continue
            loc, nor, _, dist = otra.bvh.find_nearest(v)
            if loc is not None and dist > peor and otra.dentro(v):
                peor = dist
        return peor

    def dentro(self, v: Vector) -> bool:
        """Paridad de cruces de un rayo: no depende de hacia dónde apunten las normales. Un rayo que roza una arista puede
        contar un cruce de menos, así que «dentro» se confirma con otro en otra dirección."""
        return self._impar(v, Vector((0.5773, 0.5774, 0.5775))) and self._impar(v, Vector((0.31, -0.79, 0.53)))

    def _impar(self, v: Vector, d: Vector) -> bool:
        o, n = v.copy(), 0
        for _ in range(12):
            loc, _, _, dist = self.bvh.ray_cast(o, d)
            if loc is None:
                break
            n += 1
            o = loc + d * 1e-4
        return n % 2 == 1


def _cerrada(o) -> bool:
    me = o.data
    if not me.polygons:
        return False
    cuenta = defaultdict(int)
    for p in me.polygons:
        for e in p.edge_keys:
            cuenta[e] += 1
    return all(c == 2 for c in cuenta.values())


def _marcar_personajes() -> None:
    """Marca cada malla que cuelga de un personaje (cuerpo, ropa y lo que trae en la mano)."""
    import sports.personaje3d as P

    for nombre, raiz, s, nada in P.CREADOS:
        pila = list(raiz.children)
        while pila:
            o = pila.pop()
            pila.extend(o.children)
            if o.type == "MESH":
                o["personaje"] = nombre
                o["escala_pj"] = s
                o["nada"] = nada
                n = o.name[len(nombre) + 1:] if o.name.startswith(nombre + "_") else o.name
                o["parte"] = n
                if not o.name.startswith(nombre + "_"):
                    o["objeto_mano"] = 1    # raqueta, bate, palo, medalla: van pegados al cuerpo
            elif o.name.startswith(nombre + "_codo_"):
                o["articulacion"] = "codo"
            elif o.name.startswith(nombre + "_rodilla_"):
                o["articulacion"] = "rodilla"


def _objetos():
    """Partes de personajes y objetos sólidos (mallas cerradas que se ven)."""
    _marcar_personajes()
    gente, solidos = [], []
    for o in bpy.data.objects:
        if o.type != "MESH" or (o.hide_render and not o.get("toma")):      # `toma`: solo se ve en una parte de la escena
            continue
        if o.get("personaje"):
            if not o.get("objeto_mano"):
                gente.append(o)
        elif _cerrada(o) and max(o.dimensions) < 14 and not o.get("sin_choque"):
            solidos.append(o)
    return gente, solidos


def revisar(frames: int, cada: int = 2) -> list[dict]:
    sc = bpy.context.scene
    toda_gente, todo_solido = _objetos()
    alturas = {o["personaje"]: o.get("escala_pj", 2.3) for o in toda_gente}
    hallazgos: list[dict] = []

    def anota(regla, f, a, b="", hondo=0.0):
        hallazgos.append({"regla": regla, "cuadro": f, "a": a, "b": b, "hondura": round(hondo, 3)})

    saltos = defaultdict(list)          # personaje → cuadros en que despega
    en_aire = defaultdict(bool)
    for f in range(1, frames + 1):
        sc.frame_set(f)                 # las físicas avanzan en orden
        if f % cada and f != frames:
            continue
        dg = bpy.context.evaluated_depsgraph_get()
        gente, solidos = ([o for o in objs if not o.hide_render] for objs in (toda_gente, todo_solido))     # lo que se ve en su toma
        por_pj = defaultdict(list)
        for o in gente:
            por_pj[o["personaje"]].append(o)
        m = {o.name: _Malla(o, dg, 2) for o in gente}
        ms = {o.name: _Malla(o, dg, 1) for o in solidos}
        pjs = list(por_pj)
        # 1) personajes entre sí
        for i, a in enumerate(pjs):
            for b in pjs[i + 1:]:
                for oa in por_pj[a]:
                    for ob in por_pj[b]:
                        ma, mb = m[oa.name], m[ob.name]
                        if ma.toca(mb):
                            h = max(ma.hondura(mb), mb.hondura(ma))
                            if h > 0.04 * alturas[a]:
                                anota("CUERPOS_SE_ATRAVIESAN", f, oa.name, ob.name, h)
        # 2) personaje contra objetos sólidos y balón
        for so in solidos:
            mso = ms[so.name]
            es_balon = so.name.startswith(("balon", "pelota")) or so.get("balon")
            radio = max(so.dimensions) / 2
            for o in gente:
                mo = m[o.name]
                if not mo.toca(mso):
                    continue
                if es_balon:
                    if o.get("objeto_mano"):
                        continue
                    c = so.matrix_world.translation
                    if mo.bvh is None:
                        continue
                    loc, nor, _, dist = mo.bvh.find_nearest(c)
                    dentro = loc is not None and mo.dentro(c)
                    hondo = radio + dist if dentro else radio - dist
                    tope = 0.45 * radio if _parte(o) in PARTES_MANO_PIE else 0.3 * radio
                    if hondo > tope:
                        anota("BALON_ATRAVIESA", f, so.name, o.name, hondo)
                else:
                    if so.get("en_mano") == o["personaje"] and _parte(o) in ("manoesf", "pulgar", "antebrazo"):
                        continue
                    h = max(mo.hondura(mso), mso.hondura(mo))
                    if h > 0.05 * alturas[o["personaje"]]:
                        anota("OBJETO_ATRAVIESA", f, o.name, so.name, h)
        # 3) cada personaje consigo mismo
        for pj, partes in por_pj.items():
            s = alturas[pj]
            cuerpo = [o for o in partes if _parte(o) in PARTES_CUERPO]
            for o in partes:
                if _parte(o) not in PARTES_BRAZO:
                    continue
                for c in cuerpo:
                    if m[o.name].toca(m[c.name]):
                        h = m[o.name].hondura(m[c.name])
                        if h > 0.045 * s:
                            anota("BRAZO_ATRAVIESA_CUERPO", f, o.name, c.name, h)
            izq = [o for o in partes if _parte(o) in ("pierna", "pie", "muslo") and _lado(o) == "l"]
            der = [o for o in partes if _parte(o) in ("pierna", "pie", "muslo") and _lado(o) == "r"]
            for a in izq:
                for b in der:
                    if m[a.name].toca(m[b.name]):
                        h = max(m[a.name].hondura(m[b.name]), m[b.name].hondura(m[a.name]))
                        if h > 0.03 * s:
                            anota("PIERNAS_SE_CRUZAN", f, a.name, b.name, h)
            # pies bajo el piso (z = 0) y despegues para medir brincos
            pies = [m[o.name] for o in partes if _parte(o) == "pie"]
            if pies and not any(o.get("nada") for o in partes):
                bajo = min(p.min.z for p in pies)
                if bajo < -0.05 * s and min(p.min.z for p in pies) > -3:
                    anota("PIE_BAJO_EL_PISO", f, pj, "", -bajo)
                aire = bajo > 0.12 * s
                if aire and not en_aire[pj]:
                    saltos[pj].append(f)
                en_aire[pj] = aire
        # 4) articulaciones al revés
        for o in bpy.data.objects:
            j = o.get("articulacion")
            if j and not any(o.name.startswith(f"{pj}_") for pj in por_pj):
                continue
            if j == "rodilla":
                x = math.degrees(o.matrix_basis.to_euler("XYZ").x)
                if x < -8:                       # pose(): rodilla > 0 dobla hacia atrás
                    anota("RODILLA_AL_REVES", f, o.name, "", -x)
            elif j == "codo":
                # el codo debe apuntar hacia afuera, atrás o abajo (como en un brazo de verdad); si apunta hacia
                # adentro y al frente del cuerpo, el brazo se ve "chueco"
                hombro, torso = o.parent, o.parent.parent
                mano = next((c for c in o.children if c.name.split("_")[-2:-1] == ["mano"]), None)
                if mano is None or torso is None:
                    continue
                inv = torso.matrix_world.inverted()
                h = inv @ hombro.matrix_world.translation
                e = inv @ o.matrix_world.translation
                w = inv @ mano.matrix_world.translation
                n = (w - h).normalized()
                m = (e - h) - n * (e - h).dot(n)
                if m.length < 0.04 * (e - h).length * 3:   # brazo casi estirado: no hay hacia dónde apuntar
                    continue
                sx = 1 if h.x > 0 else -1
                mn = m.normalized()
                adentro = -mn.x * sx                 # el codo apunta hacia el otro lado del cuerpo
                arriba = mn.z if n.z < -0.5 else 0.0  # con el brazo abajo, el codo apunta hacia arriba
                if adentro > 0.7 or arriba > 0.7:
                    anota("CODO_AL_REVES", f, o.name, "", round(math.degrees(math.asin(min(1.0, max(adentro, arriba)))), 1))
    # 5) brincos mecánicos: 3 o más despegues con el mismo intervalo (±1 cuadro)
    for pj, fs in saltos.items():
        iv = [b - a for a, b in zip(fs, fs[1:])]
        racha = 1
        for a, b in zip(iv, iv[1:]):
            racha = racha + 1 if abs(a - b) <= cada else 1
            if racha >= 2:
                anota("SALTO_MECANICO", fs[0], pj, "", float(len(fs)))
                break
    return hallazgos


def resumen(hallazgos: list[dict]) -> dict:
    """Agrupa por regla y por pareja: de qué cuadro a qué cuadro y la hondura máxima."""
    g: dict = {}
    for h in hallazgos:
        k = (h["regla"], h["a"], h["b"])
        e = g.setdefault(k, {"regla": h["regla"], "a": h["a"], "b": h["b"], "desde": h["cuadro"], "hasta": h["cuadro"],
                             "hondura": 0.0, "peor": h["cuadro"]})
        e["desde"], e["hasta"] = min(e["desde"], h["cuadro"]), max(e["hasta"], h["cuadro"])
        if h["hondura"] > e["hondura"]:
            e["hondura"], e["peor"] = h["hondura"], h["cuadro"]
    return {"errores": sorted(g.values(), key=lambda e: (e["regla"], e["desde"])), "total": len(g)}


def guardar(hallazgos: list[dict], ruta) -> dict:
    r = resumen(hallazgos)
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(r, fh, ensure_ascii=False, indent=1)
    return r
