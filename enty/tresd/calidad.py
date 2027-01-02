"""Control de fallas del 3D de Stories: arma cada escena en Blender, sin renderizarla, y mide con rayos desde la cámara lo que de
verdad se ve. Catálogo en CALIDAD.md («Reglas del 3D de Stories»).

  <python con bpy> -m enty.tresd.calidad --cola            # los cuentos que faltan por salir
  <python con bpy> -m enty.tresd.calidad --planos DIR      # los planos ya preparados (con su voz)
  <python con bpy> -m enty.tresd.calidad cuentos/015-*.json

Sale con código 1 si encuentra algún error.
"""
import argparse
import json
import math
import multiprocessing as mp
import os
import sys
from pathlib import Path

ANCHO, ALTO = 1080, 1920
ORILLA = 8                  # px libres entre un personaje y la orilla del cuadro
CARA = .96                  # parte de ojos y boca que tiene que verse
CUERPO = .72                # parte de un personaje que tiene que verse
OBJETO = .62                # parte de un objeto del cuento que tiene que verse
CHICO = 46                  # px que mide por lo menos un objeto del cuento (alto o ancho)
CUADROS = (.04, .35, .68, .99)


def _raiz(o):
    while o.parent is not None and o.parent.type != "CAMERA":
        o = o.parent
    return o


def _puntos(objs, n):
    import numpy as np

    from .base import copia_pos
    out = []
    for o in objs:
        co = copia_pos(o.data)
        if len(co) > 4000:
            co = co[:: len(co) // 4000]
        m = np.array(o.matrix_world)
        out.append(co @ m[:3, :3].T + m[:3, 3])
    p = np.concatenate(out) if out else np.zeros((0, 3))
    return p[np.linspace(0, len(p) - 1, min(n, len(p))).astype(int)] if len(p) else p


def _visibles(sc, dg, ojo, pts, mios, transparentes) -> float:
    from mathutils import Vector
    ve = 0
    for p in pts:
        d = Vector(p) - ojo
        largo, d = d.length, d.normalized()
        o, resta = ojo.copy(), largo - .05
        ok = True
        for _ in range(12):
            hit, donde, _n, _i, quien, _m = sc.ray_cast(dg, o, d, distance=max(resta, .001))
            if not hit:
                break
            if quien.name in mios:
                break
            if quien.name in transparentes:
                paso = (donde - o).length + .01
                o, resta = donde + d * .01, resta - paso
                continue
            ok = False
            break
        ve += ok
    return ve / max(1, len(pts))


def _mallas(g):
    fuera, pila = [], [g]
    while pila:
        o = pila.pop()
        pila += list(o.children)
        if o.type == "MESH" and not o.hide_render and "halo" not in o:
            fuera.append(o)
    return fuera


def revisar_plano(plano: dict) -> list[str]:
    import bpy
    import numpy as np

    from ..render import MARCA_ANCHO, MARCA_X, MARCA_Y
    from . import lugares
    from .escena import Escena
    from .plano import en_cuadro

    e = Escena(plano, 180, 1)
    sc, err = bpy.context.scene, []
    lado = ANCHO * MARCA_ANCHO
    marca = (MARCA_X, MARCA_Y, MARCA_X + lado, MARCA_Y + lado)
    dicho = set()

    def anota(t):
        if t not in dicho:
            dicho.add(t)
            err.append(t)

    for u in CUADROS:
        f = min(plano["total"] - 1, int(u * plano["total"]))
        e.cuadro(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ojo = e.cam.matrix_world.translation.copy()
        transp = {o.name for o in bpy.data.objects if o.type == "MESH" and (not o.visible_shadow or not o.visible_diffuse)}
        transp |= {o.name for o in bpy.data.objects if o.type == "MESH" and any(m and m.name.startswith(("halo", "agua", "burbuja")) for m in o.data.materials)}
        px = lambda p: np.array([en_cuadro(plano, f, *q) for q in p])  # noqa: E731
        astro = None
        if plano["astro"]:
            s = e.vivo["sol"].o.matrix_world
            a, b = s.translation, s @ __import__("mathutils").Vector((1.1, 0, 0))
            c, d = en_cuadro(plano, f, *a), en_cuadro(plano, f, *b)
            astro = (c, math.hypot(c[0] - d[0], c[1] - d[1]))
        cajas = []
        for q, d in zip(e.gente, plano["personajes"]):
            n = d["nombre"]
            ms = _mallas(q.raiz)
            mios = {o.name for o in ms}
            pts = _puntos(ms, 260)
            pp = px(pts)
            cajas.append((n, pp.min(0), pp.max(0), d, pts))
            if (pp[:, 0].min() < ORILLA or pp[:, 0].max() > ANCHO - ORILLA):
                anota(f"PERSONAJE_CORTADO {n} se sale por un lado ({pp[:, 0].min():.0f} a {pp[:, 0].max():.0f})")
            if pp[:, 1].min() < 20:
                anota(f"PERSONAJE_CORTADO {n} se sale por arriba")
            if ((pp[:, 0] > marca[0]) & (pp[:, 0] < marca[2]) & (pp[:, 1] > marca[1]) & (pp[:, 1] < marca[3])).any():
                anota(f"MARCA_TAPA_PERSONAJE {n}")
            if astro and (np.hypot(pp[:, 0] - astro[0][0], pp[:, 1] - astro[0][1]) < astro[1] + 6).any():
                anota(f"SOL_TAPA_PERSONAJE {n}")
            v = _visibles(sc, dg, ojo, pts[::2], mios, transp)
            if v < CUERPO:
                anota(f"PERSONAJE_TAPADO {n}: se ve {v:.0%}")
            cara = [o for o in ms if o.parent in [k.e for k in q.ojos] or (q.boca and o.data in (q.boca.m, q.boca.labio))]
            if not cara:
                anota(f"SIN_CARA {n}")
            else:
                v = _visibles(sc, dg, ojo, _puntos(cara, 90), mios, transp)
                if v < CARA:
                    anota(f"CARA_TAPADA {n}: se ve {v:.0%}")
            if not d["vuela"]:
                z = pts[:, 2].min()
                if z < -.12:
                    anota(f"PERSONAJE_HUNDIDO {n}: {z:.2f}")
                if d["accion"] in ("quieto", "saludar", "temblar") and z > .20:
                    anota(f"PERSONAJE_FLOTA {n}: {z:.2f}")
        for i, (a, a0, a1, da, _p) in enumerate(cajas):
            for b, b0, b1, db, _q in cajas[i + 1:]:
                an = min(a1[0], b1[0]) - max(a0[0], b0[0])
                al = min(a1[1], b1[1]) - max(a0[1], b0[1])
                if da.get("delante") or db.get("delante"):           # uno va adelante: aquí manda que las dos caras se vean
                    continue
                if an > 0 and al > 0 and an * al > .22 * min((a1[0] - a0[0]) * (a1[1] - a0[1]), (b1[0] - b0[0]) * (b1[1] - b0[1])):
                    anota(f"PERSONAJES_ENCIMADOS {a} y {b}")
        for g, o, _k in e.cosas:
            n = o["nombre"]
            if o.get("aparece") and f < 20:
                continue
            ms = _mallas(g)
            mios = {m.name for m in ms}
            if o["modo"] == "cabeza":
                mios |= {m.name for m in _mallas(e.gente[o["de"]].raiz) if 0}
            pts = _puntos(ms, 160)
            if not len(pts):
                anota(f"OBJETO_VACIO {n}")
                continue
            pp = px(pts)
            dentro = ((pp[:, 0] > 0) & (pp[:, 0] < ANCHO) & (pp[:, 1] > 0) & (pp[:, 1] < ALTO)).mean()
            if dentro < .94 and not (u < .3 and o.get("mueve")):          # lo que cruza o sube puede entrar desde la orilla
                anota(f"OBJETO_CORTADO {n}: {dentro:.0%} dentro del cuadro")
            tam = (pp.max(0) - pp.min(0)).max()
            if tam < CHICO and n != "semilla":
                anota(f"OBJETO_CHICO {n}: {tam:.0f} px")
            v = _visibles(sc, dg, ojo, pts, mios, transp)
            if o.get("mueve") and u < .3:
                continue
            if v < (OBJETO if o["modo"] not in ("agua", "fondo") else .40):
                anota(f"OBJETO_TAPADO {n}: se ve {v:.0%}")
            if o["modo"] in ("suelo", "casita") and n not in ("cangrejo",) and not o.get("mueve"):
                z = pts[:, 2].min() - lugares.altura(o["x"], o["y"], plano)
                if not -.30 < z < .10:
                    anota(f"OBJETO_FLOTA {n}: a {z:.2f} del piso")
            if astro and (np.hypot(pp[:, 0] - astro[0][0], pp[:, 1] - astro[0][1]) < astro[1]).any():
                anota(f"SOL_TAPA_OBJETO {n}")
    return err


def _revisa(tarea) -> list[str]:
    nombre, i, sc, dur = tarea
    try:
        if "personajes" in sc and "camara" in sc:
            plano = sc
        else:
            from . import plano as P
            plano = P.escena(sc, dur, i, [.0 if (k // 5) % 2 else .8 for k in range(int(dur * 30))])
        return [f"{nombre} escena {i + 1}: {t}" for t in revisar_plano(plano)]
    except Exception as x:  # noqa: BLE001
        import traceback
        return [f"{nombre} escena {i + 1}: NO_SE_ARMA {type(x).__name__}: {x} {traceback.format_exc()[-300:]}"]


def main() -> None:
    from ..calidad import _cola
    ap = argparse.ArgumentParser(prog="enty.tresd.calidad")
    ap.add_argument("cuentos", nargs="*")
    ap.add_argument("--cola", action="store_true")
    ap.add_argument("--planos", help="carpeta con <slug>/planos/*.json")
    ap.add_argument("--cada", type=int, default=1, help="revisa una de cada N escenas (prueba corta)")
    ap.add_argument("--apartar", action="store_true", help="con --planos: el cuento que tenga un error queda apartado y sale en 2D")
    a = ap.parse_args()
    tareas = []
    if a.planos:
        for p in sorted(Path(a.planos).glob("*/planos/*.json")):
            tareas.append((p.parent.parent.name, int(p.stem), json.loads(p.read_text(encoding="utf-8")), 0))
    for p in [Path(c) for c in a.cuentos] + (_cola() if a.cola else []):
        for i, sc in enumerate(json.loads(p.read_text(encoding="utf-8"))["scenes"]):
            tareas.append((p.name, i, sc, 6.0))
    tareas = tareas[:: a.cada]
    with mp.get_context("spawn").Pool(os.cpu_count() or 1, maxtasksperchild=40) as g:
        malas = [t for r in g.imap(_revisa, tareas, chunksize=2) for t in r]
    for t in malas:
        print(t)
    print(f"{len(tareas)} escenas revisadas en 3D · {len(malas)} errores")
    if a.planos and a.apartar:
        for slug in sorted({t.split(" escena ")[0] for t in malas}):
            (Path(a.planos) / slug / "apartado.txt").write_text("\n".join(t for t in malas if t.startswith(f"{slug} escena ")), encoding="utf-8")
        sys.exit(0)
    sys.exit(1 if malas else 0)


if __name__ == "__main__":
    main()
