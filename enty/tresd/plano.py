"""Convierte un cuento en planos para Blender: qué hay en cada escena y dónde está cada cosa en cada cuadro.

Toda la puesta en escena sale de `enty/estudio.py` (la misma que ya revisa `enty/calidad.py`): aquí solo se pasa de píxeles
del fondo a unidades 3D. 100 px = 1 unidad; x=0 es el centro del fondo, z=0 es donde pisan los personajes y el plano y=0
es el de los personajes. En ese plano la cámara encuadra exactamente lo mismo que en 2D.
"""
import math
import random
from types import SimpleNamespace

from .. import config, estudio
from ..animate import (AGUA_MEDIO, AGUA_Y, CORONILLA, FLYERS, FONDO_AGUA, GROUND_Y, LUGARES_OBJETO, colocar, colocar_objetos, en_aire,
                       escala_objeto, piso_objeto, sin_sol)
from ..cast import DRAW
from ..dibujos import COLORES
from ..scene import BG_H, BG_W, sol

PISO = estudio.PISO
DIST, ALTURA = 24.0, 4.3            # distancia de la cámara con zoom 1, y su altura sobre el piso
ALTURA_CUEVA = 4.3


def _u(v: float) -> float:
    return round(v, 4)


def profundidad(y_px: float, zoom: float) -> float:
    """A qué distancia delante de los personajes está el punto del piso que el 2D dibuja a la altura `y_px`."""
    e = (y_px - PISO) / 100
    return DIST / zoom * e / (ALTURA + e)


def acerca(x: float, d: float, cx: float, zoom: float) -> tuple[float, float]:
    """(x, tamaño) que debe tener algo que está `d` más cerca para verse donde y como lo puso el 2D."""
    f = 1 - d * zoom / DIST
    return cx + (x - cx) * f, f


def _nubes(semilla: int, plan, n: int, dur: float, nubi, cielo: str, hora: str) -> list[dict]:
    """Las mismas nubes del 2D (lejos del sol, y ninguna pasa detrás de la marca de agua ni de Nubi)."""
    rnd = random.Random(semilla * 7)
    datos = [(rnd.uniform(90, 330), rnd.uniform(560, 680), rnd.uniform(1.0, 1.25)), (rnd.uniform(800, 1050), rnd.uniform(660, 800), rnd.uniform(.75, .95)),
             (rnd.uniform(330, 400), rnd.uniform(330, 440), rnd.uniform(.6, .75)), (rnd.uniform(-160, -60), rnd.uniform(820, 920), rnd.uniform(.7, .9))]
    capas = [SimpleNamespace(x0=x - 160 * s, y0=y - 165 * s, img=SimpleNamespace(width=320 * s, height=175 * s), escala=1.0, fondo=.6, d=(x, y, s))
             for x, y, s in datos]
    libres = estudio.nubes_libres(capas, plan, n, dur, nubi)
    out = [{"x": _u(c.d[0]), "y": _u(c.d[1]), "s": _u(c.d[2]), "forma": capas.index(c)} for c in libres]
    if cielo == "sin_luna":                       # la nube del cuento que tapa la luna
        sx, sy = sol(hora)
        out.append({"x": sx, "y": sy + 90, "s": 1.7, "forma": 0})
    return out


def escena(spec: dict, dur: float, n: int, voces: list[float] | None = None, fps: int = 30) -> dict:
    """El plano de la escena `n`. `voces`: cuánto abre la boca en cada cuadro quien está en `habla`."""
    esc = spec.get("escenario", {})
    lugar, hora = esc.get("lugar", "jardin"), esc.get("hora", "dia")
    lugar = lugar if lugar in estudio.LUGARES else "jardin"
    semilla = 1000 + len(lugar) * 31 + sum(map(ord, hora))
    chars = sorted(colocar([c for c in spec.get("personajes", []) if c.get("nombre") in DRAW]), key=lambda c: c["nombre"] in FLYERS)
    casita = [o for o in spec.get("objetos", []) if o.get("nombre") == "casita_hojas"]
    props = colocar_objetos([o for o in spec.get("objetos", []) if o not in casita], chars, lugar)
    bases = estudio._aire_libre(chars, casita)
    props = estudio.objetos_libres(props, chars, bases)
    plan = estudio._plan(spec, chars, props + casita, bases, n)
    total = max(1, int(round(dur * fps)))
    camaras = [estudio._camara(plan, f / fps, dur) for f in range(total)]
    zoom = sum(c[2] for c in camaras) / total
    cx = (camaras[total // 2][0] - BG_W / 2) / 100
    nubi = next(((float(c["x"]) * BG_W - estudio.ancho("nubi", c) / 2 - 30, b - estudio._alto(c) * .76 - 30,
                  float(c["x"]) * BG_W + estudio.ancho("nubi", c) / 2 + 30, b - estudio._alto(c) * .27 + 30)
                 for c, b in zip(chars, bases) if c["nombre"] == "nubi"), None)
    habla = spec.get("habla")
    foco = habla or spec.get("protagonista")
    xs = {c["nombre"]: float(c["x"]) * BG_W for c in chars}
    voces = voces or [0.0] * total
    gente = []
    for i, (c, base) in enumerate(zip(chars, bases)):
        cuadros, voz = [], 0.0
        for f in range(total):
            pide = voces[f] if c["nombre"] == habla and f < len(voces) else 0.0
            voz += (pide - voz) * (.75 if pide > voz else .5)            # la boca abre rápido y cierra suave
            a = estudio.actua(c, base, f / fps, dur, i, voz, xs.get(foco) if c["nombre"] != foco else None)
            p = a["pose"]
            cuadros.append({"x": _u((a["x"] - BG_W / 2) / 100), "z": _u((PISO - a["y"]) / 100), "h": _u(a["h"]), "giro": _u(a["giro"]),
                            "s": _u(a["s"]), "signo": a["signo"], "lado": -1 if c.get("mirar", "derecha") == "izquierda" else 1,
                            **{k: _u(p.get(k, 0.0)) for k in ("ojos", "voz", "vaiven", "hoja", "hombros", "brazo", "ala", "brillo", "gota", "mirada")}})
        gente.append({"nombre": c["nombre"], "expresion": c.get("expresion", "feliz"), "accion": c.get("accion", "quieto"),
                      "escondido": bool(c.get("escondido")), "vuela": c["nombre"] in FLYERS and not estudio.camina(c), "cuadros": cuadros})
    cosas = []
    for i, o in enumerate(props):
        modo = LUGARES_OBJETO.get(o.get("lugar", "suelo"), "suelo")
        x = float(o.get("x", .5)) * BG_W
        d = {"nombre": o["nombre"], "modo": modo, "color": COLORES.get(o.get("color")), "i": i, "escala": _u(escala_objeto(o))}
        if modo == "aire":
            alza = 690 if o["nombre"].startswith("sombra_") else 500 + o.get("_sube", 0)
            d.update(x=_u((x - BG_W / 2) / 100), y=0.35 if not o["nombre"].startswith("sombra_") else 5.0, z=_u((PISO - GROUND_Y + alza) / 100), f=1.0)
            if o["nombre"].startswith("sombra_"):             # en la pared del fondo: más lejos, así que más grande
                f = 1 + 5.0 * zoom / DIST
                cz = ALTURA + (d["z"] - ALTURA) * f
                d.update(x=_u(cx + (d["x"] - cx) * f), z=_u(cz), f=_u(f))
        elif modo == "cabeza" and chars:
            j = min(range(len(chars)), key=lambda q: abs(float(chars[q]["x"]) * BG_W - x))
            d.update(de=j, alto=_u(4.2 * (1 - CORONILLA[chars[j]["nombre"]])))
        else:
            if modo == "cabeza":
                modo = d["modo"] = "suelo"
            if modo in ("agua", "fondo"):
                x = min(max(x, BG_W / 2 - AGUA_MEDIO), BG_W / 2 + AGUA_MEDIO)
            yp = {"agua": AGUA_Y, "fondo": AGUA_Y + FONDO_AGUA}.get(modo) or piso_objeto(o)
            p = profundidad(yp, zoom)
            xx, f = acerca((x - BG_W / 2) / 100, p, cx, zoom)
            d.update(x=_u(xx), y=_u(-p), z=0.0, f=_u(f))
        cosas.append(d)
    for o in casita:
        cosas.append({"nombre": "casita_hojas", "modo": "casita", "color": None, "i": 9, "escala": 1.0, "x": _u((float(o["x"]) * BG_W - BG_W / 2) / 100 * 1.15),
                      "y": 3.6, "z": 0.0, "f": 1.15, "aparece": bool(o.get("aparece"))})
    sx, sy = sol(hora)
    plano = {"lugar": lugar, "hora": hora, "clima": esc.get("clima", "despejado"), "cielo": esc.get("cielo", ""), "nublado": sin_sol(esc),
             "astro": None if sin_sol(esc) or esc.get("cielo") == "sin_luna" or lugar == "cueva" else [sx, sy], "semilla": semilla, "n": n, "fps": fps,
             "total": total, "zoom": _u(zoom), "cx": _u(cx), "personajes": gente, "objetos": cosas,
             "nubes": [] if lugar == "cueva" else _nubes(semilla, plan, n, dur, nubi, esc.get("cielo", ""), hora),
             "camara": [[_u((a - BG_W / 2) / 100), _u((PISO - b) / 100), _u(z)] for a, b, z in camaras]}
    if lugar == "estanque":
        y = GROUND_Y + 330
        cerca, lejos, medio = profundidad(y + 118, zoom), profundidad(y - 112, zoom), profundidad(y, zoom)
        _, f = acerca(0, medio, cx, zoom)
        plano["estanque"] = {"y": _u(-(cerca + lejos) / 2), "ry": _u((cerca - lejos) / 2), "rx": _u(4.25 * f), "x": _u(cx * (1 - f)),
                             "lirios": not any(o.get("nombre") == "hoja" for o in spec.get("objetos", []))}
    return plano


def en_cuadro(plano: dict, f: int, x: float, y: float, z: float) -> tuple[float, float]:
    """Dónde cae un punto 3D en el cuadro (px del video de 1080×1920), con la misma cámara que usa `escena.py`."""
    cx, cz, zoom = plano["camara"][f]
    k = DIST / zoom / (DIST / zoom + y)
    ancho = BG_W / 100 / zoom
    px = (x - cx) * k / ancho + .5
    pz = ((z - ALTURA) * k + ALTURA - cz) / ancho
    return px * config.WIDTH, config.HEIGHT / 2 - pz * config.WIDTH


__all__ = ["escena", "en_cuadro", "DIST", "ALTURA", "BG_H", "math"]
