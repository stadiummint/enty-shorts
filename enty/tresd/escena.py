"""Arma y renderiza en Blender (Cycles, procesador) los planos que prepara `plano.py`.

  <python con bpy> -m enty.tresd.escena planos/03.json --salida /tmp/x --cuadros 1-45
"""
import argparse
import json
import math
import os
import time
from pathlib import Path

import bpy

from . import base, lugares, objetos, personajes
from .base import pon, vacio

DIST, ALTURA = 24.0, 4.3          # los mismos de plano.py


def prepara(ancho: int, muestras: int) -> None:
    sc = bpy.context.scene
    r, c = sc.render, sc.cycles
    r.engine = "CYCLES"
    c.device = "CPU"
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = muestras, True, .05
    c.use_denoising, c.denoiser, c.denoising_prefilter, c.denoising_input_passes = True, "OPENIMAGEDENOISE", "FAST", "RGB_ALBEDO_NORMAL"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 3, 2, 2, 2, 12
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4
    c.seed = 7
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = ancho, round(ancho * 16 / 9 / 2) * 2, 100
    r.image_settings.file_format = "PNG"
    r.image_settings.compression = 20
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    sc.view_settings.look = "None"


class Escena:
    def __init__(self, plano: dict, ancho=1080, muestras=8):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        base.olvida()
        lugares.olvida()
        prepara(ancho, muestras)
        self.p = plano
        sc = bpy.context.scene
        c = bpy.data.cameras.new("cam")
        self.cam = pon(c)
        sc.camera = self.cam
        c.sensor_fit = "HORIZONTAL"
        c.angle = 2 * math.atan(11.88 / 2 / DIST)
        c.clip_end = 400
        self.cam.rotation_euler = (math.pi / 2, 0, 0)
        self.vivo = lugares.armar(plano, self.cam)
        brillo = {"dia": .75, "atardecer": 1.0, "noche": 1.5}[plano["hora"]]
        luz = {"dia": .25, "atardecer": .6, "noche": 1.5}[plano["hora"]]
        if plano["lugar"] == "cueva":
            brillo, luz = 1.5, 1.6
        self.gente = [personajes.CLASES[q["nombre"]](q["nombre"], q["expresion"], {"escondido": q["escondido"], "brillo": brillo, "luz": luz}) for q in plano["personajes"]]
        if luz >= .6:                                 # el resplandor de Lumi cuando hay poca luz
            for q, d in zip(self.gente, plano["personajes"]):
                if d["nombre"] == "lumi":
                    h = lugares.solo_camara(pon(lugares.disco(lugares._brillo_plano("#FFE55C", .55 if luz > 1 else .35, 1.8)), q.raiz, (0, 1.0, personajes.Z(300)), (math.pi / 2, 0, 0), 2.5))
                    q.halo = h
        self.cosas = []
        for o in plano["objetos"]:
            g = objetos.crear(o["nombre"], o["color"], o["modo"] == "suelo")
            k = o["escala"]
            if o["nombre"] == "farol" and plano["hora"] == "dia" and plano["lugar"] != "cueva":
                for h in objetos._hijos(g):
                    if h.type == "LIGHT":
                        h["base"] = 18
            if o["modo"] == "cabeza":
                q = self.gente[o["de"]]
                g.parent = q.giro
                alto = plano["personajes"][o["de"]]["cuadros"][0]["h"] / 420          # el objeto conserva su tamaño real
                k = k / alto
                self._a_la_cabeza(g, o, q, k)
            else:
                if o["modo"] == "casita":
                    k = o["f"]
                else:
                    k *= o["f"]
                g.scale = (k,) * 3
                g.location = (o["x"], o["y"], o["z"])
            self.cosas.append((g, o, k))

    def _a_la_cabeza(self, g, o, q, k) -> None:
        """Lo que va en la cabeza descansa en ella: se mide la coronilla del modelo."""
        nombre = q.nombre
        z = {"enty": personajes.Z(88), "lumi": personajes.Z(170) + .92, "nubi": personajes.Z(106), "tito": personajes.Z(167), "kiki": personajes.Z(165)}[nombre]
        x = {"tito": personajes.X(112)}.get(nombre, 0)
        y = {"tito": -.34}.get(nombre, 0)
        if o["nombre"] == "hoja":                                 # de gorro: acostada sobre la cabeza, con la punta al frente
            for h in list(g.children):
                h.rotation_euler, h.location = (math.radians(20), math.radians(3), math.radians(-14)), (-.70, 0, .0)
                break
            for h in list(g.children)[1:]:
                bpy.data.objects.remove(h)
            z += .02
            k *= 1.15
        g.scale = (k,) * 3
        g.location = (x, y - .05, z)

    def cuadro(self, f: int) -> None:
        """Acomoda todo en el cuadro `f` (desde 0)."""
        p, t = self.p, f / self.p["fps"]
        cx, cz, zoom = p["camara"][f]
        self.cam.location = (cx, -DIST / zoom, ALTURA)
        self.cam.data.shift_y = (cz - ALTURA) / (11.88 / zoom)
        for q, d in zip(self.gente, p["personajes"]):
            c = d["cuadros"][f]
            q.posar(c)
            # el ángulo desde el que lo ve la cámara no cambia la pose: se descuenta
            q.giro.rotation_euler.z -= math.atan2(c["x"] - cx, DIST / zoom + c.get("y", 0)) * (1 if d["nombre"] != "tito" or c["lado"] < 0 else -1)
            if hasattr(q, "halo"):                    # el resplandor no se corta con el piso
                r = max(.9, min(2.5, c["z"] / (c["h"] / 420) + personajes.Z(300) + .15))
                q.halo.scale = (r, r, r)
        for g, o, k in self.cosas:
            i, u = o["i"], 1.0
            objetos.anima(g, t, i)
            if o["modo"] == "aire" and not o["nombre"].startswith("sombra_"):
                g.location.z = o["z"] + .20 * math.sin(2 * math.pi * t / 2.4 + i)
                g.rotation_euler = (0, .06 * math.sin(2 * math.pi * t / 3.1 + i), .22 * math.sin(2 * math.pi * t / 3.7 + i))
            elif o["modo"] == "agua":
                g.location.z = -.20 + .035 * math.sin(2 * math.pi * t / 1.8 + i)
                g.rotation_euler = (.05 * math.sin(t * 2.1 + i), .05 * math.sin(t * 1.7 + i), 0)
            elif o["modo"] == "fondo":
                g.location = (o["x"], o["y"] + .75, -.66)          # más atrás: si no, la orilla lo tapa
            elif o["nombre"] == "cangrejo":
                g.location.x = o["x"] + .26 * math.sin(2 * math.pi * t / 3.6)
                g.location.z = .05 * abs(math.sin(2 * math.pi * t / .45))
            elif o.get("aparece"):
                u = min(1.0, t / .45)
                u = max(.01, 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2)
            if "late" in g:
                u *= 1 + .045 * max(0, math.sin(2 * math.pi * t / .95)) ** 3
            if o.get("mueve"):
                mx, mz, crece = o["mueve"][f]
                if o["modo"] not in ("aire", "agua"):
                    g.location = (o["x"], o["y"], o["z"])
                g.location.x = o["x"] + mx
                g.location.z += mz - (.55 * k * (crece - 1) if o["modo"] == "aire" else 0)      # en el aire crece desde su centro
                u *= crece
            if u != 1.0 or "late" in g or o.get("mueve") or o.get("aparece"):
                g.scale = (k * u,) * 3
        lugares.mover(self.vivo, p, f, self.cam)

    def render(self, salida: Path) -> None:
        bpy.context.scene.render.filepath = str(salida)
        bpy.ops.render.render(write_still=True)


def main() -> None:
    ap = argparse.ArgumentParser(prog="enty.tresd.escena")
    ap.add_argument("plano")
    ap.add_argument("--salida", required=True)
    ap.add_argument("--cuadros", default="", help="«1-45» o «1,30,60»; vacío = todos")
    ap.add_argument("--ancho", type=int, default=int(os.getenv("ENTY_3D_ANCHO", "1080")))
    ap.add_argument("--muestras", type=int, default=int(os.getenv("ENTY_3D_MUESTRAS", "8")))
    a = ap.parse_args()
    plano = json.loads(Path(a.plano).read_text(encoding="utf-8"))
    t = time.time()
    e = Escena(plano, a.ancho, a.muestras)
    print(f"armada en {time.time() - t:.1f} s", flush=True)
    if "-" in a.cuadros:
        x, y = map(int, a.cuadros.split("-"))
        lista = range(x, y + 1)
    else:
        lista = [int(q) for q in a.cuadros.split(",") if q] or range(1, plano["total"] + 1)
    Path(a.salida).mkdir(parents=True, exist_ok=True)
    for f in lista:
        t = time.time()
        e.cuadro(f - 1)
        e.render(Path(a.salida) / f"{f:05d}.png")
        print(f"cuadro {f}: {time.time() - t:.1f} s", flush=True)


if __name__ == "__main__":
    main()
    _ = vacio
