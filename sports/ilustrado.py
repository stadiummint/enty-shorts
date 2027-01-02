"""Enty Sports en 2D ilustrado: cada escena dibuja lo que cuenta la voz.

Estilo (pedido de SM el 18 dic, con un Short de ejemplo): ilustración plana con contorno oscuro, personajes
sencillos de cabeza grande, un lugar distinto por escena (sala con tele, estadio, taller, espacio…), cifras grandes
con su etiqueta y subtítulos arriba que siguen la voz palabra por palabra.

Cada escena del guion trae `dibujo` (ver GUIONISTA-SPORTS.md):
  {"lugar": "sala_tv", "accion": "mirar_tele", "cifra": {"valor": "1970", "etiqueta": "MUNDIAL"},
   "objeto": "balon_clasico", "camiseta": "verde", "numero": "10"}
Sin `dibujo`, la escena se arma con lo que ya trae `visual` (número, comparación, pregunta, cierre).

Se dibuja con cairo (vectores, antialias) y los textos con Pillow (las fuentes del repo).
Prueba local:  python -m sports.ilustrado guiones-sports/004-...json --salida /tmp/x.mp4
"""
from __future__ import annotations

import math
import random
import re
import subprocess
from functools import lru_cache
from pathlib import Path

try:
    import cairocffi as cairo   # ya viene con cairosvg (requirements): no hay que compilar pycairo
except ImportError:
    import cairo
from PIL import Image, ImageDraw, ImageFont

from . import config

W, H, FPS = config.WIDTH, config.HEIGHT, config.FPS
TINTA = (0.11, 0.10, 0.18)          # contorno de todo
ROOT = Path(__file__).resolve().parent.parent
FUENTE_TITULO = ROOT / "assets/sports/fonts/Anton-Regular.ttf"
FUENTE_TEXTO = ROOT / "assets/fonts/Baloo2.ttf"

PIELES = [(0.98, 0.80, 0.65), (0.87, 0.64, 0.45), (0.65, 0.43, 0.28), (0.45, 0.29, 0.19), (0.94, 0.72, 0.55)]
PELOS = [(0.16, 0.11, 0.08), (0.42, 0.25, 0.12), (0.08, 0.07, 0.07), (0.80, 0.58, 0.25), (0.30, 0.18, 0.10)]
CAMISETAS = {"verde": (0.13, 0.66, 0.42), "rojo": (0.88, 0.20, 0.22), "azul": (0.18, 0.42, 0.85),
             "amarillo": (0.99, 0.78, 0.15), "blanco": (0.96, 0.96, 0.96), "morado": (0.50, 0.30, 0.75),
             "naranja": (0.98, 0.52, 0.16)}


def hx(c: str) -> tuple:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pop(t: float, t0: float, dur: float = 0.35) -> float:
    """0→1 con un pequeño rebote (para que las cosas aparezcan con vida)."""
    x = (t - t0) / dur
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2


# ---------------------------------------------------------------- primitivas

def relleno(ctx, color, contorno: float = 6.0):
    ctx.set_source_rgb(*color)
    if contorno:
        ctx.fill_preserve()
        ctx.set_source_rgb(*TINTA)
        ctx.set_line_width(contorno)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke()
    else:
        ctx.fill()


def rect_r(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def circulo(ctx, x, y, r, color, contorno=6.0):
    ctx.new_path()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    relleno(ctx, color, contorno)


def miembro(ctx, x0, y0, x1, y1, grosor, color, contorno=6.0):
    """Brazo o pierna: trazo grueso redondeado con su contorno."""
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x0, y0)
    ctx.line_to(x1, y1)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(grosor + 2 * contorno)
    ctx.stroke()
    ctx.move_to(x0, y0)
    ctx.line_to(x1, y1)
    ctx.set_source_rgb(*color)
    ctx.set_line_width(grosor)
    ctx.stroke()


def miembro2(ctx, a, b, c, grosor, color, contorno=6.0):
    """Dos segmentos (hombro-codo-mano) dibujados como uno solo."""
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for ancho, col in ((grosor + 2 * contorno, TINTA), (grosor, color)):
        ctx.move_to(*a)
        ctx.line_to(*b)
        ctx.line_to(*c)
        ctx.set_source_rgb(*col)
        ctx.set_line_width(ancho)
        ctx.stroke()


def gradiente_v(ctx, x, y, w, h, arriba, abajo):
    g = cairo.LinearGradient(0, y, 0, y + h)
    g.add_color_stop_rgb(0, *arriba)
    g.add_color_stop_rgb(1, *abajo)
    ctx.rectangle(x, y, w, h)
    ctx.set_source(g)
    ctx.fill()


# ---------------------------------------------------------------- personaje

class Persona:
    """Personaje plano de cabeza grande. Todo se mide con `s` (alto aproximado = 5.2 s)."""

    def __init__(self, semilla: int, camiseta=(0.13, 0.66, 0.42), numero: str = "", pelo: str | None = None,
                 nina: bool | None = None, pantalon=None):
        r = random.Random(semilla)
        self.piel = r.choice(PIELES)
        self.color_pelo = r.choice(PELOS)
        self.nina = r.random() < 0.45 if nina is None else nina
        self.pelo = pelo or (r.choice(["coleta", "chongo", "largo"]) if self.nina else r.choice(["corto", "rizado", "pico"]))
        self.camiseta = camiseta
        self.pantalon = pantalon or (0.12, 0.14, 0.25)
        self.numero = numero
        self.fase = r.random() * 6.28
        self.parpadeo = r.random() * 3
        self.zapato = (0.15, 0.15, 0.18)
        self.descalzo = False
        # lo que cambia un uniforme real (reales.vestir) o un retrato (reales.Retrato)
        self.uniforme: dict = {}
        self.ancho = 1.0                       # complexión: ancho del cuerpo
        self.calceta = (0.97, 0.97, 0.97)
        self.manga = None                      # color de la manga; None = el de la playera
        self.manga_larga = self.sin_mangas = False
        self.pantalon_largo = self.medias_altas = False      # medias altas: las del hockey, que tapan la rodilla
        self.color_numero = self.hombrera = None
        self.casco = None                      # color del casco de fútbol americano; None = sin casco
        self.manta = False                     # la manta plateada del maratón, sobre los hombros
        self.pintura_ojos = False              # las rayas negras bajo los ojos (americano)

    def _silueta(self, ctx, x, hombro_y, cadera_y, s):
        a = self.ancho
        ctx.new_path()
        ctx.move_to(x - 0.78 * a * s, hombro_y + 0.1 * s)
        ctx.curve_to(x - 0.9 * a * s, hombro_y - 0.1 * s, x - 0.4 * a * s, hombro_y - 0.15 * s, x, hombro_y - 0.15 * s)
        ctx.curve_to(x + 0.4 * a * s, hombro_y - 0.15 * s, x + 0.9 * a * s, hombro_y - 0.1 * s, x + 0.78 * a * s, hombro_y + 0.1 * s)
        ctx.line_to(x + 0.68 * a * s, cadera_y + 0.15 * s)
        ctx.line_to(x - 0.68 * a * s, cadera_y + 0.15 * s)
        ctx.close_path()

    def _manta(self, ctx, x, hombro_y, cadera_y, s, t):
        """La manta plateada: cubre hombros y cuerpo, abierta un poco al frente, con arrugas que brillan. Un Short entero
        hablaba de ella y no salía nunca (1 ene)."""
        a, ola = self.ancho, math.sin(t * 2.2 + self.fase) * 0.06 * s
        ctx.new_path()
        ctx.move_to(x - 0.34 * s, hombro_y - 0.24 * s)
        ctx.curve_to(x - 1.15 * a * s, hombro_y - 0.12 * s, x - 1.18 * a * s, hombro_y + 0.9 * s, x - 1.22 * a * s + ola, cadera_y + 0.75 * s)
        ctx.line_to(x - 0.16 * s + ola, cadera_y + 0.85 * s)
        ctx.line_to(x, hombro_y + 0.10 * s)
        ctx.line_to(x + 0.16 * s + ola, cadera_y + 0.85 * s)
        ctx.line_to(x + 1.22 * a * s + ola, cadera_y + 0.75 * s)
        ctx.curve_to(x + 1.18 * a * s, hombro_y + 0.9 * s, x + 1.15 * a * s, hombro_y - 0.12 * s, x + 0.34 * s, hombro_y - 0.24 * s)
        ctx.close_path()
        relleno(ctx, (0.80, 0.84, 0.89))
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for dx, y0, y1, tono in ((-0.85, 0.25, 1.9, 1.0), (-0.58, 0.05, 1.3, 0.60), (-0.38, 0.7, 2.1, 1.0), (0.42, 0.1, 1.6, 1.0),
                                 (0.64, 0.5, 2.1, 0.60), (0.88, 0.3, 1.5, 1.0)):
            ctx.new_path()
            ctx.move_to(x + dx * 0.8 * s, hombro_y + y0 * s)
            ctx.line_to(x + dx * s + ola, hombro_y + y1 * s)
            ctx.set_source_rgba(tono, tono, tono + (0.06 if tono < 1 else 0), 0.85)
            ctx.set_line_width(0.07 * s)
            ctx.stroke()

    def _craneo(self, ctx, x, y, r):
        circulo(ctx, x, y, r, self.piel)
        for lado in (-1, 1):   # orejas
            circulo(ctx, x + lado * r * 0.97, y + r * 0.1, r * 0.2, self.piel, 5)
        circulo(ctx, x, y, r, self.piel)

    def dibujar(self, ctx, x, piso, s, t, pose: dict | None = None):
        """`x`, `piso`: dónde pisa. pose: brazos ('arriba', 'senala', 'cadera', 'pensar', 'abajo', 'aplaude',
        'sostiene'), 'mira' (-1 izquierda, 0 frente, 1 derecha), 'salto' (0..1), 'boca' ('sonrisa','o','abierta'),
        brazos 'corre' (codos doblados al ritmo de 'paso'), 'paso' (caminar: fase), 'patada' (0..1), 'sentado' (bool)."""
        p = pose or {}
        resp = math.sin(t * 2.4 + self.fase) * 0.035 * s          # respira
        salto = p.get("salto", 0.0) * s * 1.1
        sentado = p.get("sentado", False)
        cadera_y = piso - (1.0 if sentado else 2.0) * s - salto
        hombro_y = cadera_y - 1.55 * s + resp
        cuello_y = hombro_y - 0.12 * s
        cab_r = 1.02 * s
        cab_y = cuello_y - cab_r * 0.92
        mira = p.get("mira", 0)
        ropa = self.camiseta
        # piernas
        paso = p.get("paso")
        self._paso = paso or 0.0
        self._tiro = p.get("tiro", 0.0)      # con `brazos: lanza`: de 0 (atrás) a 1 (ya soltó)
        for lado in (-1, 1):
            hx_ = x + lado * 0.34 * self.ancho * s
            if sentado:
                rod = (hx_ + 0.95 * s * (1 if mira >= 0 else -1) * 0 + lado * 0.1 * s, cadera_y + 0.05 * s)
                rod = (hx_ + 0.9 * s * (-1 if mira < 0 else 1) if False else hx_, cadera_y)
                pie = (hx_ + lado * 0.05 * s, piso - 0.12 * s)
                miembro2(ctx, (hx_, cadera_y), (hx_ + 0.75 * s * (1 if lado > 0 else -1) * 0.2, cadera_y + 0.1 * s),
                         pie, 0.5 * s, self.pantalon)
                self._zapato(ctx, pie[0], piso, s, lado)
                continue
            dx = 0.0
            if paso is not None:
                dx = math.sin(paso + (0 if lado < 0 else math.pi)) * 0.45 * s
            if p.get("rabona") is not None and lado < 0:      # la pierna de atrás cruza por detrás de la que apoya (30 dic)
                k = p["rabona"]
                pie = (x + (-1.15 + 2.35 * k) * s, piso - (0.75 - 0.45 * k) * s)
            elif p.get("patada") and lado > 0:
                k = p["patada"]
                ang = -0.6 + 1.9 * k
                pie = (hx_ + math.sin(ang) * 1.9 * s, cadera_y + math.cos(ang) * 1.9 * s)
            else:
                pie = (hx_ + dx, piso - 0.12 * s + (salto * 0.15))
            rod = ((hx_ + pie[0]) / 2 + 0.06 * s, (cadera_y + pie[1]) / 2)
            miembro2(ctx, (hx_, cadera_y), rod, pie, (0.5 if self.pantalon_largo else 0.42) * s,
                     self.pantalon if self.pantalon_largo else self.piel)
            # short
            baja = 0.85 if self.medias_altas else 0.45
            miembro(ctx, hx_, cadera_y, hx_ + (rod[0] - hx_) * baja, cadera_y + (rod[1] - cadera_y) * baja,
                    0.62 * s, self.pantalon)
            if self.descalzo:
                self._pie(ctx, pie[0], pie[1] + 0.12 * s, s)
                continue
            sube = 0.95 if self.medias_altas else 0.42
            if not self.pantalon_largo:   # calceta
                miembro(ctx, pie[0] + (rod[0] - pie[0]) * 0.08, pie[1] - 0.05 * s, pie[0] + (rod[0] - pie[0]) * sube,
                        pie[1] + (rod[1] - pie[1]) * sube, 0.44 * s, self.calceta, 5)
            self._zapato(ctx, pie[0], pie[1] + 0.12 * s, s, lado)
            if p.get("patines"):   # la cuchilla debajo de la bota
                miembro(ctx, pie[0] - 0.3 * s, pie[1] + 0.24 * s, pie[0] + 0.42 * s, pie[1] + 0.24 * s, 0.07 * s,
                        (0.80, 0.84, 0.89), 4)
        if self.pelo == "largo":     # cae por detrás de los hombros: encima de la playera parecía una capucha (23 dic)
            self._pelo_atras(ctx, x, cab_y, cab_r)
        # torso (camiseta)
        self._silueta(ctx, x, hombro_y, cadera_y, s)
        relleno(ctx, ropa)
        if self.uniforme:
            from . import reales
            reales.tela(ctx, self, x, hombro_y, cadera_y, s)
        if self.numero:
            ocupadas = p.get("brazos") == "sostiene"      # las manos van al pecho: el número sube para que no lo tapen
            chico = 0.82 if self.uniforme and len(self.numero) > 1 else 1.0      # con dos cifras se salía del uniforme
            _texto_cairo(ctx, self.numero, x, hombro_y + 0.36 * s if ocupadas else (hombro_y + cadera_y) / 2 + 0.05 * s,
                         (0.6 if ocupadas else 0.85) * chico * s,
                         self.color_numero or ((1, 1, 1) if sum(ropa) < 2.4 else TINTA),
                         ropa if self.uniforme.get("patron") else None)
        # brazos
        brazos = p.get("brazos", "abajo")
        for lado in (-1, 1):
            hom = (x + lado * 0.72 * self.ancho * s, hombro_y + 0.15 * s)
            codo, mano = self._brazo(brazos, lado, hom, s, t, cab_y, x)
            miembro2(ctx, hom, codo, mano, 0.36 * s, (self.manga or ropa) if self.manga_larga else self.piel)
            if not self.sin_mangas:
                miembro(ctx, hom[0], hom[1], hom[0] + (codo[0] - hom[0]) * 0.35, hom[1] + (codo[1] - hom[1]) * 0.35,
                        0.5 * s, (self.hombrera or ropa) if self.manga_larga else (self.manga or ropa))
            circulo(ctx, mano[0], mano[1], 0.24 * s, self.piel, 5)
        self.manos = [self._brazo(brazos, lado, (x + lado * 0.72 * self.ancho * s, hombro_y + 0.15 * s), s, t, cab_y, x)[1]
                      for lado in (-1, 1)]
        if self.manta:
            self._manta(ctx, x, hombro_y, cadera_y, s, t)
        # cuello y cabeza
        miembro(ctx, x, cuello_y + 0.15 * s, x, cab_y + cab_r * 0.6, 0.42 * s, self.piel)
        if self.pelo != "largo":
            self._pelo_atras(ctx, x, cab_y, cab_r)
        self._craneo(ctx, x, cab_y, cab_r)
        self._cara(ctx, x + mira * cab_r * 0.22, cab_y, cab_r, t, p.get("boca", "sonrisa"))
        self._pelo_frente(ctx, x, cab_y, cab_r)
        self.cabeza = (x, cab_y, cab_r)
        _anota((x - cab_r, cab_y - cab_r, x + cab_r, cab_y + cab_r), "cabeza", "")
        k = 1.2 if self.pelo in ("rizado", "chongo") or self.casco else 1.04    # el pelo también cuenta (28 dic)
        _anota((x - k * cab_r, cab_y - k * cab_r, x + k * cab_r, cab_y), "pelo", "")
        if getattr(self, "protagonista", False):   # para que el control vea que es el mismo en todas las escenas
            _anota((x - cab_r, cab_y - cab_r, x + cab_r, cab_y + cab_r), "protagonista", self.rasgos())

    def rasgos(self) -> str:
        """Lo que hace reconocible al personaje: piel, pelo y color de pelo."""
        return f"{self.piel}|{self.pelo}|{self.color_pelo}"

    def _brazo(self, brazos, lado, hom, s, t, cab_y, x):
        ola = math.sin(t * 7 + self.fase) * 0.18
        if brazos == "arriba":
            codo = (hom[0] + lado * 0.45 * s, hom[1] - 0.9 * s)
            mano = (hom[0] + lado * (0.75 + ola * lado) * s, hom[1] - 1.9 * s)
        elif brazos == "alto" and lado > 0:        # un solo brazo arriba, derecho (el árbitro)
            codo = (hom[0] + 0.48 * s, hom[1] - 1.2 * s)
            mano = (hom[0] + 0.50 * s, hom[1] - 2.5 * s)
        elif brazos == "clava" and lado > 0:       # el brazo del balón, estirado hacia el aro
            codo = (hom[0] + 0.45 * s, hom[1] - 0.85 * s)
            mano = (hom[0] + 0.95 * s, hom[1] - 1.75 * s)
        elif brazos == "senala" and lado > 0:
            codo = (hom[0] + 0.7 * s, hom[1] - 0.3 * s)
            mano = (hom[0] + 1.5 * s, hom[1] - 0.75 * s)
        elif brazos == "pensar" and lado > 0:
            codo = (hom[0] + 0.25 * s, hom[1] + 0.9 * s)
            mano = (x + 0.35 * s, cab_y + 0.95 * s)
        elif brazos == "cadera":
            codo = (hom[0] + lado * 0.6 * s, hom[1] + 0.55 * s)
            mano = (hom[0] + lado * 0.05 * s, hom[1] + 1.25 * s)
        elif brazos == "aplaude":
            k = abs(math.sin(t * 9 + self.fase))
            codo = (hom[0] + lado * 0.35 * s, hom[1] + 0.85 * s)
            mano = (x + lado * (0.12 + 0.35 * k) * s, hom[1] + 0.55 * s)
        elif brazos == "lanza":     # un brazo tira (de arriba hacia adelante) y el otro hace equilibrio
            if lado < 0:
                codo = (hom[0] - 0.5 * s, hom[1] + 0.45 * s)
                mano = (hom[0] - 1.05 * s, hom[1] + (0.1 + 0.9 * self._tiro) * s)
            else:
                ang = -1.35 + 1.2 * self._tiro          # 0: en alto, sin tapar la cara; 1: adelante, a la altura del hombro
                codo = (hom[0] + 0.85 * s * math.cos(ang), hom[1] + 0.85 * s * math.sin(ang))
                mano = (codo[0] + 0.95 * s * math.cos(ang + 0.55 - 0.3 * self._tiro),
                        codo[1] + 0.95 * s * math.sin(ang + 0.55 - 0.3 * self._tiro))
        elif brazos == "corre":     # codos a 90 grados y cada brazo al revés que su pierna
            k = math.sin(self._paso + (math.pi if lado < 0 else 0))
            codo = (hom[0] + (lado * 0.22 - 0.35 * k) * s, hom[1] + 0.8 * s)
            mano = (codo[0] + (0.62 + 0.12 * k) * s, codo[1] - (0.1 + 0.45 * max(0.0, k)) * s)
        elif brazos == "sostiene":
            codo = (hom[0] + lado * 0.25 * s, hom[1] + 0.95 * s)
            mano = (x + lado * 0.55 * s, hom[1] + 0.85 * s)
        else:
            codo = (hom[0] + lado * 0.12 * s, hom[1] + 0.85 * s)
            mano = (hom[0] + lado * 0.2 * s, hom[1] + 1.65 * s + math.sin(t * 2.4 + self.fase) * 0.03 * s)
        return codo, mano

    def _zapato(self, ctx, x, y, s, lado):
        ctx.new_path()
        rect_r(ctx, x - 0.32 * s, y - 0.22 * s, 0.7 * s, 0.26 * s, 0.12 * s)
        relleno(ctx, self.zapato, 5)

    def _pie(self, ctx, x, y, s):
        """Pie descalzo, con sus dedos."""
        ctx.new_path()
        rect_r(ctx, x - 0.28 * s, y - 0.2 * s, 0.66 * s, 0.24 * s, 0.12 * s)
        relleno(ctx, self.piel, 5)
        for k in range(3):
            circulo(ctx, x + (0.2 + 0.11 * k) * s, y - (0.06 - 0.03 * k) * s, 0.075 * s, self.piel, 3)

    def _cara(self, ctx, x, y, r, t, boca):
        parp = (t + self.parpadeo) % 3.4 < 0.12
        for lado in (-1, 1):
            ex, ey = x + lado * r * 0.36, y - r * 0.02
            if parp:
                ctx.move_to(ex - r * 0.14, ey)
                ctx.line_to(ex + r * 0.14, ey)
                ctx.set_source_rgb(*TINTA)
                ctx.set_line_width(r * 0.07)
                ctx.stroke()
            else:
                circulo(ctx, ex, ey, r * 0.17, (1, 1, 1), r * 0.045)
                circulo(ctx, ex + r * 0.03, ey + r * 0.02, r * 0.09, TINTA, 0)
                circulo(ctx, ex + r * 0.06, ey - r * 0.02, r * 0.03, (1, 1, 1), 0)
            # ceja
            ctx.move_to(ex - r * 0.16, ey - r * 0.28)
            ctx.curve_to(ex - r * 0.05, ey - r * 0.35, ex + r * 0.08, ey - r * 0.35, ex + r * 0.17, ey - r * 0.27)
            ctx.set_source_rgb(*TINTA)
            ctx.set_line_width(r * 0.07)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
        # mejillas
        for lado in (-1, 1):
            ctx.arc(x + lado * r * 0.55, y + r * 0.3, r * 0.12, 0, 2 * math.pi)
            ctx.set_source_rgba(0.95, 0.45, 0.45, 0.35)
            ctx.fill()
        if self.pintura_ojos:
            for lado in (-1, 1):
                ctx.new_path()
                rect_r(ctx, x + lado * r * 0.38 - r * 0.2, y + r * 0.2, r * 0.4, r * 0.13, r * 0.05)
                ctx.set_source_rgb(0.05, 0.05, 0.07)
                ctx.fill()
        by = y + r * 0.45
        if boca == "o":
            ctx.new_path()
            ctx.save()
            ctx.translate(x, by)
            ctx.scale(1, 1.25)
            ctx.arc(0, 0, r * 0.12, 0, 2 * math.pi)
            ctx.restore()
            relleno(ctx, (0.45, 0.12, 0.15), r * 0.05)
        elif boca == "abierta":
            ctx.new_path()
            ctx.move_to(x - r * 0.25, by - r * 0.05)
            ctx.curve_to(x - r * 0.2, by + r * 0.3, x + r * 0.2, by + r * 0.3, x + r * 0.25, by - r * 0.05)
            ctx.close_path()
            relleno(ctx, (0.45, 0.12, 0.15), r * 0.05)
        else:
            ctx.new_path()
            ctx.arc(x, by - r * 0.12, r * 0.22, 0.2 * math.pi, 0.8 * math.pi)
            ctx.set_source_rgb(*TINTA)
            ctx.set_line_width(r * 0.07)
            ctx.stroke()

    def _pelo_atras(self, ctx, x, y, r):
        c = self.color_pelo
        if self.pelo == "largo":
            ctx.new_path()
            rect_r(ctx, x - r * 1.18, y - r * 0.4, r * 2.36, r * 2.35, r * 0.5)
            relleno(ctx, c)
        elif self.pelo == "coleta":
            circulo(ctx, x + r * 1.05, y - r * 0.2, r * 0.42, c)
            circulo(ctx, x + r * 1.25, y + r * 0.35, r * 0.32, c)

    def _pelo_frente(self, ctx, x, y, r):
        c = self.color_pelo
        if self.casco:                          # el casco va en lugar del pelo de enfrente
            from . import reales
            self.gorro, self.color_gorro, self.ficha = "casco_americano", self.casco, {}
            reales.Retrato._gorro(self, ctx, x, y, r, 1.0)
            return
        ctx.new_path()
        if self.pelo == "rizado":
            for i in range(9):
                a = math.pi * (1.05 + i * 0.112)
                circulo(ctx, x + math.cos(a) * r * 0.92, y + math.sin(a) * r * 0.92, r * 0.3, c, 5)
            return
        ctx.arc(x, y, r * 1.03, math.pi * 1.02, math.pi * 1.98)
        if self.pelo == "pico":
            ctx.line_to(x + r * 0.75, y - r * 0.45)
            ctx.line_to(x + r * 0.35, y - r * 0.75)
            ctx.line_to(x + r * 0.1, y - r * 0.5)
            ctx.line_to(x - r * 0.25, y - r * 0.8)
            ctx.line_to(x - r * 0.75, y - r * 0.4)
        else:
            ctx.curve_to(x + r * 0.6, y - r * 0.45, x - r * 0.2, y - r * 0.7, x - r * 1.02, y - r * 0.1)
        ctx.close_path()
        relleno(ctx, c, 5)
        if self.pelo == "chongo":
            circulo(ctx, x, y - r * 1.15, r * 0.36, c, 5)


def _texto_cairo(ctx, txt, x, y, alto, color, borde=None):
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(alto)
    xb, yb, ancho, alto_t = ctx.text_extents(txt)[:4]   # pycairo y cairocffi devuelven lo mismo como tupla
    if borde:                    # sobre rayas, el número lleva su borde para leerse
        ctx.move_to(x - ancho / 2 - xb, y - alto_t / 2 - yb)
        ctx.text_path(txt)
        ctx.set_source_rgb(*borde)
        ctx.set_line_width(alto * 0.22)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke()
    ctx.move_to(x - ancho / 2 - xb, y - alto_t / 2 - yb)
    ctx.set_source_rgb(*color)
    ctx.show_text(txt)


# ---------------------------------------------------------------- objetos

def balon_clasico(ctx, x, y, r, giro=0.0):
    """El balón de 32 gajos, visto de frente: pentágono central y cinco a su alrededor."""
    circulo(ctx, x, y, r, (0.98, 0.98, 0.98), max(4, r * 0.07))
    ctx.save()
    ctx.arc(x, y, r * 0.96, 0, 2 * math.pi)
    ctx.clip()

    def penta(cx, cy, rr, rot):
        ctx.new_path()
        for k in range(5):
            a = rot + k * 2 * math.pi / 5 - math.pi / 2
            ctx.line_to(cx + math.cos(a) * rr, cy + math.sin(a) * rr)
        ctx.close_path()
        ctx.set_source_rgb(*TINTA)
        ctx.fill()

    penta(x, y, r * 0.33, giro)
    for k in range(5):
        a = giro + k * 2 * math.pi / 5 - math.pi / 2
        penta(x + math.cos(a) * r * 0.86, y + math.sin(a) * r * 0.86, r * 0.3, giro + math.pi / 5)
        ctx.move_to(x + math.cos(a) * r * 0.33, y + math.sin(a) * r * 0.33)
        ctx.line_to(x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6)
        ctx.set_source_rgb(*TINTA)
        ctx.set_line_width(r * 0.04)
        ctx.stroke()
    ctx.restore()
    ctx.new_path()
    ctx.arc(x - r * 0.35, y - r * 0.4, r * 0.18, 0, 2 * math.pi)
    ctx.set_source_rgba(1, 1, 1, 0.6)
    ctx.fill()


def balon_cafe(ctx, x, y, r):
    circulo(ctx, x, y, r, (0.62, 0.40, 0.22), max(4, r * 0.07))
    for k in (-1, 0, 1):
        ctx.move_to(x - r * 0.9, y + k * r * 0.45)
        ctx.curve_to(x - r * 0.3, y + k * r * 0.6, x + r * 0.3, y + k * r * 0.6, x + r * 0.9, y + k * r * 0.45)
        ctx.set_source_rgb(*TINTA)
        ctx.set_line_width(r * 0.05)
        ctx.stroke()


def balon_voleibol(ctx, x, y, r, giro=0.0):
    """Balón de voleibol: blanco con tres gajos curvos azul y amarillo."""
    circulo(ctx, x, y, r, (0.98, 0.98, 0.98), max(4, r * 0.07))
    ctx.save()
    ctx.arc(x, y, r * 0.95, 0, 2 * math.pi)
    ctx.clip()
    for k, color in enumerate(((0.16, 0.42, 0.85), (0.99, 0.80, 0.15), (0.16, 0.42, 0.85))):
        a = giro + k * 2 * math.pi / 3
        ctx.new_path()
        ctx.arc(x + math.cos(a) * r * 1.05, y + math.sin(a) * r * 1.05, r * 0.75, 0, 2 * math.pi)
        ctx.set_source_rgb(*color)
        ctx.fill_preserve()
        ctx.set_source_rgb(*TINTA)
        ctx.set_line_width(r * 0.05)
        ctx.stroke()
    ctx.restore()
    ctx.new_path()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(max(4, r * 0.07))
    ctx.stroke()


def balon_basquet(ctx, x, y, r, giro=0.0):
    """Balón de básquet: naranja con sus cuatro costuras negras."""
    circulo(ctx, x, y, r, (0.95, 0.52, 0.16), max(4, r * 0.07))
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(giro)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(r * 0.06)
    ctx.move_to(-r, 0)
    ctx.line_to(r, 0)
    ctx.move_to(0, -r)
    ctx.line_to(0, r)
    ctx.stroke()
    ctx.arc(0, 0, r * 0.97, 0, 2 * math.pi)   # las costuras no se salen de la pelota
    ctx.clip()
    for lado in (-1, 1):
        ctx.new_path()
        ctx.arc(lado * r * 1.25, 0, r * 0.8, math.pi * (0.62 if lado > 0 else -0.38), math.pi * (1.38 if lado > 0 else 0.38))
        ctx.stroke()
    ctx.restore()


def balon_americano(ctx, x, y, r, giro=0.0):
    """Balón de fútbol americano: ovoide café con costura blanca."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(-0.5 + 0.15 * math.sin(giro))
    ctx.scale(1.0, 0.62)
    ctx.new_path()
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.restore()
    relleno(ctx, (0.55, 0.30, 0.15), max(4, r * 0.07))
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(-0.5 + 0.15 * math.sin(giro))
    ctx.set_source_rgb(1, 1, 1)
    ctx.set_line_width(r * 0.07)
    ctx.move_to(-r * 0.4, 0)
    ctx.line_to(r * 0.4, 0)
    ctx.stroke()
    for k in range(-3, 4):
        ctx.move_to(k * r * 0.11, -r * 0.1)
        ctx.line_to(k * r * 0.11, r * 0.1)
        ctx.stroke()
    ctx.restore()


def tele_antigua(ctx, x, y, w, t, pantalla="bn_partido"):
    """Televisor de los 70 con patas y antena; en la pantalla un partido en blanco y negro."""
    h = w * 0.78
    for lado in (-1, 1):   # antena
        miembro(ctx, x, y - h / 2, x + lado * w * 0.32, y - h / 2 - w * 0.38, w * 0.018, (0.5, 0.5, 0.55), 3)
        circulo(ctx, x + lado * w * 0.32, y - h / 2 - w * 0.38, w * 0.025, (0.5, 0.5, 0.55), 3)
    for lado in (-1, 1):   # patas
        miembro(ctx, x + lado * w * 0.3, y + h / 2, x + lado * w * 0.36, y + h / 2 + w * 0.22, w * 0.03, (0.35, 0.22, 0.12), 4)
    ctx.new_path()
    rect_r(ctx, x - w / 2, y - h / 2, w, h, w * 0.08)
    relleno(ctx, (0.55, 0.34, 0.18), 7)
    sx, sy, sw, sh = x - w * 0.42, y - h * 0.38, w * 0.62, h * 0.76
    ctx.new_path()
    rect_r(ctx, sx, sy, sw, sh, w * 0.07)
    relleno(ctx, (0.62, 0.64, 0.62), 6)
    ctx.save()
    rect_r(ctx, sx, sy, sw, sh, w * 0.07)
    ctx.clip()
    if pantalla == "bn_partido":
        gradiente_v(ctx, sx, sy, sw, sh, (0.55, 0.56, 0.55), (0.42, 0.43, 0.42))
        for k in range(1, 4):  # líneas de la cancha
            ctx.move_to(sx, sy + sh * k / 4)
            ctx.line_to(sx + sw, sy + sh * k / 4)
            ctx.set_source_rgba(0.75, 0.75, 0.75, 0.5)
            ctx.set_line_width(2)
            ctx.stroke()
        bx = sx + sw * (0.5 + 0.3 * math.sin(t * 1.3))
        by = sy + sh * (0.55 + 0.15 * math.cos(t * 1.9))
        circulo(ctx, bx, by, w * 0.025, (0.6, 0.6, 0.6), 0)   # el balón casi no se ve: ¡ese era el problema!
        for k in range(4):  # jugadores grises
            px = sx + sw * ((0.2 + k * 0.22 + 0.05 * math.sin(t * 2 + k)) % 1)
            circulo(ctx, px, sy + sh * (0.4 + 0.1 * (k % 2)), w * 0.022, (0.25, 0.25, 0.25), 0)
    elif pantalla == "bn_telstar":
        gradiente_v(ctx, sx, sy, sw, sh, (0.55, 0.56, 0.55), (0.42, 0.43, 0.42))
        balon_clasico(ctx, sx + sw / 2, sy + sh / 2, sh * 0.3, t * 1.5)
    # ruido de tele
    r = random.Random(int(t * 24))
    for _ in range(60):
        ctx.rectangle(sx + r.random() * sw, sy + r.random() * sh, 3, 2)
        ctx.set_source_rgba(1, 1, 1, 0.25)
        ctx.fill()
    ctx.restore()
    for k in range(2):  # perillas
        circulo(ctx, x + w * 0.34, y - h * 0.2 + k * h * 0.3, w * 0.045, (0.85, 0.75, 0.5), 4)


def sofa(ctx, x, piso, w):
    h = w * 0.42
    ctx.new_path()
    rect_r(ctx, x - w / 2, piso - h, w, h * 0.75, w * 0.06)
    relleno(ctx, (0.80, 0.42, 0.22))
    ctx.new_path()
    rect_r(ctx, x - w / 2 - w * 0.06, piso - h * 0.75, w * 0.14, h * 0.75, w * 0.05)
    relleno(ctx, (0.74, 0.37, 0.19))
    ctx.new_path()
    rect_r(ctx, x + w / 2 - w * 0.08, piso - h * 0.75, w * 0.14, h * 0.75, w * 0.05)
    relleno(ctx, (0.74, 0.37, 0.19))


def satelite(ctx, x, y, s, t):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.sin(t * 0.8) * 0.15)
    for lado in (-1, 1):
        ctx.new_path()
        ctx.rectangle(lado * s * 0.55 - (s * 0.9 if lado < 0 else 0), -s * 0.22, s * 0.9, s * 0.44)
        relleno(ctx, (0.22, 0.35, 0.75), 5)
        for k in range(1, 4):
            xx = lado * s * 0.55 + (-1 if lado < 0 else 1) * s * 0.9 * k / 4 - (0 if lado > 0 else 0)
            ctx.move_to(xx, -s * 0.22)
            ctx.line_to(xx, s * 0.22)
            ctx.set_source_rgb(*TINTA)
            ctx.set_line_width(3)
            ctx.stroke()
    balon_clasico(ctx, 0, 0, s * 0.5, t * 0.6)   # Telstar se parecía a un balón (de ahí el nombre)
    ctx.restore()


# ---------------------------------------------------------------- lugares

def fondo_sala(ctx, t):
    gradiente_v(ctx, 0, 0, W, H * 0.68, (0.96, 0.86, 0.62), (0.93, 0.78, 0.52))
    for k in range(0, W, 90):   # papel tapiz de los 70
        ctx.new_path()
        for j in range(0, int(H * 0.68), 120):
            ctx.arc(k + 45, j + 60, 22, 0, 2 * math.pi)
            ctx.set_source_rgba(0.85, 0.55, 0.25, 0.25)
            ctx.fill()
    gradiente_v(ctx, 0, H * 0.68, W, H * 0.32, (0.55, 0.35, 0.2), (0.45, 0.28, 0.16))
    ctx.move_to(0, H * 0.68)
    ctx.line_to(W, H * 0.68)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(6)
    ctx.stroke()
    # ventana
    ctx.new_path()
    rect_r(ctx, 70, 560, 220, 300, 14)
    relleno(ctx, (0.55, 0.78, 0.95))
    ctx.move_to(180, 560)
    ctx.line_to(180, 860)
    ctx.move_to(70, 710)
    ctx.line_to(290, 710)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(6)
    ctx.stroke()


def fondo_estadio(ctx, t, noche=True, gente=True, luces=True):
    if noche:
        gradiente_v(ctx, 0, 0, W, H * 0.55, (0.07, 0.08, 0.22), (0.17, 0.16, 0.38))
    else:
        gradiente_v(ctx, 0, 0, W, H * 0.55, (0.45, 0.72, 0.95), (0.75, 0.88, 0.98))
    for lx in (W * 0.36, W - 160) if luces else ():   # torres de luz: la izquierda, a un lado de la marca (28 dic)
        miembro(ctx, lx, H * 0.36, lx, 105, 16, (0.55, 0.55, 0.6), 4)
        _anota((lx - 80, 50, lx + 80, 120), "torre", "")
        _anota((lx - 8, 105, lx + 8, H * 0.36), "torre", "")
        ctx.new_path()
        rect_r(ctx, lx - 80, 50, 160, 70, 10)      # más arriba que la marca de agua, que se perdía encima (23 dic)
        relleno(ctx, (0.9, 0.9, 0.85), 5)
        if noche:
            g = cairo.RadialGradient(lx, 85, 10, lx, 85, 260)
            g.add_color_stop_rgba(0, 1, 1, 0.85, 0.45)
            g.add_color_stop_rgba(1, 1, 1, 0.85, 0)
            ctx.arc(lx, 85, 260, 0, 2 * math.pi)
            ctx.set_source(g)
            ctx.fill()
    # gradas con público
    gradiente_v(ctx, 0, H * 0.33, W, H * 0.25, (0.30, 0.22, 0.45), (0.22, 0.16, 0.35))
    if gente:
        r = random.Random(7)
        for fila in range(6):
            yy = H * 0.355 + fila * 70
            for k in range(-1, W // 62 + 2):
                xx = k * 62 + (31 if fila % 2 else 0)
                brinco = max(0.0, math.sin(t * 6 + k * 0.7 + fila)) * 10
                col = r.choice([(0.95, 0.4, 0.35), (0.3, 0.6, 0.95), (0.98, 0.8, 0.2), (0.4, 0.8, 0.5),
                                (0.95, 0.95, 0.95), (0.7, 0.45, 0.85)])
                piel = r.choice(PIELES)
                ctx.new_path()
                rect_r(ctx, xx - 22, yy + 20 - brinco, 44, 50, 14)
                relleno(ctx, col, 4)
                circulo(ctx, xx, yy - brinco, 19, piel, 4)
    # cancha
    gradiente_v(ctx, 0, H * 0.58, W, H * 0.42, (0.30, 0.68, 0.35), (0.22, 0.55, 0.28))
    for k in range(8):
        if k % 2:
            ctx.rectangle(0, H * 0.58 + k * H * 0.0525, W, H * 0.0525)
            ctx.set_source_rgba(1, 1, 1, 0.05)
            ctx.fill()
    ctx.move_to(0, H * 0.58)
    ctx.line_to(W, H * 0.58)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(6)
    ctx.stroke()


def fondo_espacio(ctx, t):
    gradiente_v(ctx, 0, 0, W, H, (0.03, 0.03, 0.12), (0.08, 0.06, 0.25))
    r = random.Random(3)
    for _ in range(160):
        x, y, rr = r.random() * W, r.random() * H, r.random() * 3 + 1
        brillo = 0.5 + 0.5 * math.sin(t * 3 + x)
        ctx.arc(x, y, rr, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 0.3 + 0.6 * brillo)
        ctx.fill()
    # la Tierra abajo
    ctx.new_path()
    ctx.arc(W / 2, H * 1.25, H * 0.55, 0, 2 * math.pi)
    relleno(ctx, (0.2, 0.45, 0.9), 8)
    ctx.save()
    ctx.arc(W / 2, H * 1.25, H * 0.55, 0, 2 * math.pi)
    ctx.clip()
    for cx, cy, rr in ((W * 0.3, H * 0.78, 160), (W * 0.75, H * 0.84, 210), (W * 0.5, H * 0.95, 180)):
        ctx.arc(cx, cy, rr, 0, 2 * math.pi)
        ctx.set_source_rgb(0.3, 0.7, 0.35)
        ctx.fill()
    ctx.restore()


def fondo_taller(ctx, t):
    gradiente_v(ctx, 0, 0, W, H * 0.66, (0.80, 0.88, 0.92), (0.70, 0.80, 0.86))
    gradiente_v(ctx, 0, H * 0.66, W, H * 0.34, (0.55, 0.55, 0.6), (0.45, 0.45, 0.5))
    ctx.move_to(0, H * 0.66)
    ctx.line_to(W, H * 0.66)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(6)
    ctx.stroke()
    # pizarrón con el dibujo del balón
    ctx.new_path()
    rect_r(ctx, 120, 520, W - 240, 520, 18)
    relleno(ctx, (0.18, 0.32, 0.28), 8)


def fondo_pregunta(ctx, t):
    g = cairo.RadialGradient(W / 2, H * 0.45, 50, W / 2, H * 0.45, H * 0.8)
    g.add_color_stop_rgb(0, 0.20, 0.55, 0.40)
    g.add_color_stop_rgb(1, 0.06, 0.22, 0.18)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source(g)
    ctx.fill()
    ctx.save()   # rayos que giran
    ctx.translate(W / 2, H * 0.45)
    ctx.rotate(t * 0.15)
    for k in range(16):
        ctx.move_to(0, 0)
        ctx.arc(0, 0, H, k * math.pi / 8, k * math.pi / 8 + math.pi / 16)
        ctx.close_path()
        ctx.set_source_rgba(1, 1, 1, 0.05)
        ctx.fill()
    ctx.restore()


# ---------------------------------------------------------------- textos (Pillow)

# Si es una lista, cada texto dibujado deja aquí su caja (x0, y0, x1, y1, tipo, texto) para sports.calidad2d.
CAJAS: list | None = None


def _anota(caja, tipo: str, txt: str) -> None:
    if CAJAS is not None:
        CAJAS.append((*[float(v) for v in caja], tipo, txt))

@lru_cache(maxsize=64)
def _fuente(ruta: str, tam: int):
    return ImageFont.truetype(ruta, tam)


def texto_con_borde(img: Image.Image, txt: str, cx: float, cy: float, tam: int, color, borde=(28, 26, 46),
                    grosor: int = 10, fuente=FUENTE_TITULO, escala: float = 1.0, tipo: str = "texto"):
    if escala <= 0.01:
        return
    tam = max(8, int(tam * escala))
    f = _fuente(str(fuente), tam)
    d = ImageDraw.Draw(img)
    box = d.textbbox((0, 0), txt, font=f, stroke_width=grosor)
    w, h = box[2] - box[0], box[3] - box[1]
    maximo = 2 * min(cx, W - cx) - 60          # nunca se sale del cuadro: si no cabe, la letra se achica
    if w > maximo > 0:
        tam = max(8, int(tam * maximo / w))
        f = _fuente(str(fuente), tam)
        box = d.textbbox((0, 0), txt, font=f, stroke_width=grosor)
        w, h = box[2] - box[0], box[3] - box[1]
    d.text((cx - w / 2 - box[0], cy - h / 2 - box[1]), txt, font=f, fill=color, stroke_width=grosor,
           stroke_fill=borde)
    if escala >= 0.99:          # solo el texto ya crecido: la animación de entrada no cuenta
        _anota((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), tipo, txt)


def cifra(img: Image.Image, valor: str, etiqueta: str, t: float, t0: float, cy: float, cx: float = W / 2):
    """Número grande con su etiqueta debajo (PUNTOS 38 al revés: aquí la etiqueta dice qué es el número)."""
    k = pop(t, t0, 0.4)
    texto_con_borde(img, valor, cx, cy, 260, (255, 205, 40), grosor=14, escala=k, tipo="cifra")
    if etiqueta:
        k2 = pop(t, t0 + 0.15, 0.35)
        texto_con_borde(img, etiqueta.upper(), cx, cy + 175, 96, (255, 255, 255), grosor=10, escala=k2,
                        tipo="etiqueta")


SUBT_Y = 285            # debajo de la marca de agua (arriba a la izquierda, y = 150)


@lru_cache(maxsize=1)
def _fuente_subt():
    f = ImageFont.truetype(str(FUENTE_TEXTO), 74)
    try:
        f.set_variation_by_name("ExtraBold")
    except Exception:
        pass
    return f


def _silabas(p: str) -> int:
    return max(1, len(re.findall(r"[aeiouáéíóúü]+", p.lower())))


def subtitulos(img: Image.Image, frase: str, t: float, habla: float, inicio: float = 0.0, arriba: int = SUBT_Y):
    """Subtítulos arriba que siguen la voz: grupos de 4 palabras, la palabra que se dice va resaltada.
    El tiempo de cada palabra se reparte por sílabas a lo largo de lo que dura la voz (`habla`)."""
    palabras = frase.split()
    if not palabras:
        return
    pesos = [_silabas(p) + (1.5 if p[-1] in ",.?!¿:" else 0) for p in palabras]
    total = sum(pesos)
    tiempos, acc = [], 0.0
    for p_ in pesos:
        tiempos.append(inicio + habla * acc / total)
        acc += p_
    tt = max(inicio, min(t, inicio + habla - 0.01))
    actual = max(i for i, t0 in enumerate(tiempos) if t0 <= tt) if tt >= tiempos[0] else 0
    grupo = actual // 4
    linea = palabras[grupo * 4:(grupo + 1) * 4]
    f = _fuente_subt()
    d = ImageDraw.Draw(img)
    espacio = d.textlength(" ", font=f)
    anchos = [d.textlength(p, font=f) for p in linea]
    renglones, ren, ancho = [], [], 0.0     # dos renglones si no cabe
    for i, a in enumerate(anchos):
        if ren and ancho + espacio + a > W * 0.84:
            renglones.append(ren)
            ren, ancho = [], 0.0
        ren.append(i)
        ancho += a + (espacio if len(ren) > 1 else 0)
    renglones.append(ren)
    y = arriba
    for ren in renglones:
        tot = sum(anchos[i] for i in ren) + espacio * (len(ren) - 1)
        x = W / 2 - tot / 2
        for i in ren:
            idx = grupo * 4 + i
            if idx == actual:
                b = d.textbbox((x, y), linea[i], font=f)
                d.rounded_rectangle((b[0] - 14, b[1] - 10, b[2] + 14, b[3] + 12), radius=16, fill=(255, 205, 40),
                                    outline=(28, 26, 46), width=5)
                d.text((x, y), linea[i], font=f, fill=(28, 26, 46))
                _anota((b[0] - 14, b[1] - 10, b[2] + 14, b[3] + 12), "subt", linea[i])
            else:
                d.text((x, y), linea[i], font=f, fill=(255, 255, 255), stroke_width=7, stroke_fill=(28, 26, 46))
                _anota(d.textbbox((x, y), linea[i], font=f, stroke_width=7), "subt", linea[i])
            x += anchos[i] + espacio
        y += 96


# ---------------------------------------------------------------- más objetos

def pelota_beisbol(ctx, x, y, r, giro=0.0):
    circulo(ctx, x, y, r, (0.98, 0.97, 0.93), max(4, r * 0.07))
    ctx.save()
    ctx.new_path()
    ctx.arc(x, y, r * 0.96, 0, 2 * math.pi)   # las costuras no se salen de la pelota (revisión del 27 dic)
    ctx.clip()
    ctx.translate(x, y)
    ctx.rotate(giro)
    for lado in (-1, 1):   # las dos costuras rojas con sus puntadas
        ctx.new_path()
        ctx.arc(lado * r * 1.25, 0, r * 0.85, math.pi * (0.62 if lado > 0 else -0.38), math.pi * (1.38 if lado > 0 else 0.38))
        ctx.set_source_rgb(0.85, 0.15, 0.15)
        ctx.set_line_width(r * 0.06)
        ctx.stroke()
        for k in range(9):
            a = math.pi * (0.68 + k * 0.08) if lado > 0 else math.pi * (-0.32 + k * 0.08)
            px, py = lado * r * 1.25 + math.cos(a) * r * 0.85, math.sin(a) * r * 0.85
            ctx.move_to(px - r * 0.07, py - r * 0.05)
            ctx.line_to(px + r * 0.07, py + r * 0.05)
            ctx.stroke()
    ctx.restore()


def alto_titular(ctx, titulo: str, w: float) -> float:
    """Tamaño del titular para que quepa en la hoja: «SUPER BOWL» se salía por los dos lados (23 dic)."""
    alto = w * 0.16
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(alto)
    ancho = ctx.text_extents(titulo)[2]
    return alto * min(1.0, w * 0.86 / max(ancho, 1))


def periodico(ctx, x, y, w, t, color=(0.99, 0.86, 0.25), titulo="L'AUTO"):
    h = w * 1.3
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.sin(t * 1.5) * 0.05 - 0.06)
    ctx.new_path()
    rect_r(ctx, -w / 2, -h / 2, w, h, 8)
    relleno(ctx, color, 7)
    _texto_cairo(ctx, titulo, 0, -h * 0.36, alto_titular(ctx, titulo, w), TINTA)
    ctx.move_to(-w * 0.42, -h * 0.26)
    ctx.line_to(w * 0.42, -h * 0.26)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(5)
    ctx.stroke()
    for k in range(9):   # columnas de texto
        for c in (-1, 1):
            ctx.rectangle(c * w * 0.22 - w * 0.19, -h * 0.18 + k * h * 0.07, w * 0.38 * (0.7 + 0.3 * ((k * 7 + c) % 3) / 2), 6)
            ctx.set_source_rgba(*TINTA, 0.55)
            ctx.fill()
    ctx.restore()


def motocicleta(ctx, x, piso, s, t, color=(0.20, 0.24, 0.34)):
    """La moto que guía a los ciclistas en el keirin. Devuelve lo mismo que `bicicleta`: asiento, manubrio y pedal."""
    r = 1.0 * s
    atras, adelante = (x - 1.6 * s, piso - r), (x + 1.7 * s, piso - r)
    for cx, cy in (atras, adelante):
        circulo(ctx, cx, cy, r, (0.16, 0.16, 0.2), 6)
        circulo(ctx, cx, cy, r * 0.58, (0.82, 0.84, 0.88), 5)
        for k in range(3):
            a = t * 9 + k * math.pi / 3
            miembro(ctx, cx - math.cos(a) * r * 0.5, cy - math.sin(a) * r * 0.5, cx + math.cos(a) * r * 0.5,
                    cy + math.sin(a) * r * 0.5, 0.07 * s, (0.45, 0.45, 0.5), 0)
    man = (x + 0.95 * s, piso - 2.75 * s)
    miembro(ctx, adelante[0], adelante[1], man[0], man[1], 0.24 * s, (0.75, 0.77, 0.82), 5)      # horquilla
    ctx.new_path()                                                                                 # motor
    rect_r(ctx, x - 0.65 * s, piso - 1.55 * s, 1.35 * s, 1.0 * s, 0.2 * s)
    relleno(ctx, (0.62, 0.64, 0.70), 6)
    miembro(ctx, x - 0.2 * s, piso - 0.62 * s, x - 2.5 * s, piso - 0.62 * s, 0.26 * s, (0.80, 0.82, 0.86), 5)   # escape
    ctx.new_path()                                                                                 # cuerpo y tanque
    ctx.move_to(x - 2.3 * s, piso - 2.25 * s)
    ctx.curve_to(x - 1.2 * s, piso - 2.35 * s, x - 0.6 * s, piso - 2.0 * s, x - 0.1 * s, piso - 2.45 * s)
    ctx.curve_to(x + 0.5 * s, piso - 2.75 * s, x + 1.1 * s, piso - 2.3 * s, x + 0.95 * s, piso - 1.85 * s)
    ctx.line_to(x - 0.6 * s, piso - 1.45 * s)
    ctx.line_to(x - 1.9 * s, piso - 1.75 * s)
    ctx.close_path()
    relleno(ctx, color, 7)
    circulo(ctx, x + 1.35 * s, piso - 2.35 * s, 0.3 * s, (1.0, 0.92, 0.55), 5)                     # faro
    return (x - 0.75 * s, piso - 2.2 * s), man, (x + 0.1 * s, piso - 0.95 * s)


def bicicleta(ctx, x, piso, s, t, color=(0.85, 0.2, 0.2)):
    r = 1.05 * s
    for dx in (-1.55 * s, 1.55 * s):
        circulo(ctx, x + dx, piso - r, r, (0.97, 0.97, 0.97), 6)
        circulo(ctx, x + dx, piso - r, r * 0.82, (0.88, 0.9, 0.95), 3)
        for k in range(6):
            a = t * 9 + k * math.pi / 3
            ctx.move_to(x + dx, piso - r)
            ctx.line_to(x + dx + math.cos(a) * r * 0.8, piso - r + math.sin(a) * r * 0.8)
            ctx.set_source_rgb(0.55, 0.55, 0.6)
            ctx.set_line_width(3)
            ctx.stroke()
        circulo(ctx, x + dx, piso - r, r * 0.12, (0.4, 0.4, 0.45), 3)
    ped = (x, piso - r)
    sill = (x - 0.4 * s, piso - 2.35 * s)
    man = (x + 1.2 * s, piso - 2.55 * s)
    for a, b in ((( x - 1.55 * s, piso - r), ped), (ped, sill), (sill, (x - 1.55 * s, piso - r)), (sill, (x + 1.05 * s, piso - 2.15 * s)),
                 ((x + 1.05 * s, piso - 2.15 * s), ped), ((x + 1.05 * s, piso - 2.15 * s), (x + 1.55 * s, piso - r)),
                 ((x + 1.05 * s, piso - 2.15 * s), man)):
        miembro(ctx, a[0], a[1], b[0], b[1], 0.2 * s, color, 4)
    return sill, man, ped


def ciclista(ctx, persona, x, piso, s, t, color_bici=(0.85, 0.2, 0.2), moto: bool = False):
    """Persona montada en bici, pedaleando; con `moto`, la que guía a los ciclistas en el keirin."""
    sill, man, ped = motocicleta(ctx, x, piso, s, t) if moto else bicicleta(ctx, x, piso, s, t, color_bici)
    p = persona
    cad = (sill[0], sill[1] - 0.15 * s)
    hom = (cad[0] + 0.95 * s, cad[1] - 1.35 * s)
    for lado in (0, math.pi):   # piernas pedaleando
        a = 0.3 if moto else t * 9 + lado
        pie = (ped[0] + math.cos(a) * 0.5 * s, ped[1] + math.sin(a) * 0.5 * s)
        rod = ((cad[0] + pie[0]) / 2 + 0.55 * s, (cad[1] + pie[1]) / 2 - 0.25 * s)
        miembro2(ctx, cad, rod, pie, 0.4 * s, p.piel)
        miembro(ctx, cad[0], cad[1], (cad[0] + rod[0]) / 2, (cad[1] + rod[1]) / 2, 0.55 * s, p.pantalon)
    ctx.new_path()   # torso inclinado
    ctx.move_to(cad[0] - 0.45 * s, cad[1] + 0.2 * s)
    ctx.line_to(hom[0] - 0.5 * s, hom[1] - 0.15 * s)
    ctx.line_to(hom[0] + 0.45 * s, hom[1] + 0.2 * s)
    ctx.line_to(cad[0] + 0.5 * s, cad[1] + 0.25 * s)
    ctx.close_path()
    if getattr(p, "lunares", False):      # el mejor escalador del Tour: blanca con lunares rojos
        ctx.save()
        torso = ctx.copy_path()
        ctx.clip()
        ctx.set_source_rgb(0.98, 0.98, 0.98)
        ctx.paint()
        for i in range(-4, 8):
            for j in range(-7, 4):
                ctx.new_path()
                ctx.arc(cad[0] + (i + (j % 2) * 0.5) * 0.36 * s, cad[1] + j * 0.31 * s, 0.11 * s, 0, 2 * math.pi)
                ctx.set_source_rgb(0.88, 0.16, 0.18)
                ctx.fill()
        ctx.restore()
        ctx.new_path()
        ctx.append_path(torso)
        ctx.set_source_rgb(*TINTA)
        ctx.set_line_width(7)
        ctx.stroke()
    else:
        relleno(ctx, p.camiseta)
    miembro2(ctx, hom, (hom[0] + 0.3 * s, hom[1] + 0.6 * s), man, 0.34 * s, p.piel)
    circulo(ctx, man[0], man[1], 0.22 * s, p.piel, 5)
    cx, cy, r = hom[0] + 0.55 * s, hom[1] - 0.85 * s, 0.95 * s
    if getattr(p, "protagonista", False):
        _anota((cx - r, cy - r, cx + r, cy + r), "protagonista", p.rasgos())
    if getattr(p, "ficha", None):         # una persona real: su cara, su pelo y su casco
        p._pelo_atras(ctx, cx, cy, r)
        p._craneo(ctx, cx, cy, r)
        p._cara(ctx, cx + r * 0.2, cy, r, t, "sonrisa")
        p._pelo_frente(ctx, cx, cy, r)
        return
    circulo(ctx, cx, cy, r, p.piel)
    p._cara(ctx, cx + r * 0.2, cy, r, t, "sonrisa")
    ctx.new_path()   # casco
    ctx.arc(cx, cy, r * 1.08, math.pi * 1.05, math.pi * 1.95)
    ctx.close_path()
    relleno(ctx, (0.98, 0.98, 0.98), 5)


def maquina_hielo(ctx, x, piso, s, t, persona=None):
    """La máquina que alisa el hielo: caja con ruedas, asiento arriba y una capa brillante detrás."""
    w, h = 6.0 * s, 2.6 * s
    ctx.new_path()   # capa de agua brillante que deja atrás
    rect_r(ctx, x - w * 1.6, piso - 0.2 * s, w * 1.1, 0.3 * s, 0.1 * s)
    ctx.set_source_rgba(0.85, 0.97, 1.0, 0.9)
    ctx.fill()
    ctx.new_path()
    rect_r(ctx, x - w / 2, piso - h - 0.5 * s, w, h, 0.5 * s)
    relleno(ctx, (0.95, 0.35, 0.2))
    ctx.new_path()
    rect_r(ctx, x - w / 2 + 0.3 * s, piso - h - 0.2 * s, w * 0.45, h * 0.45, 0.3 * s)
    relleno(ctx, (0.98, 0.95, 0.9), 5)
    _texto_cairo(ctx, "Z", x - w / 2 + 0.3 * s + w * 0.225, piso - h - 0.2 * s + h * 0.225, h * 0.35, (0.95, 0.35, 0.2))
    for dx in (-w * 0.3, w * 0.3):
        circulo(ctx, x + dx, piso - 0.5 * s, 0.6 * s, (0.15, 0.15, 0.18))
        circulo(ctx, x + dx, piso - 0.5 * s, 0.25 * s, (0.6, 0.6, 0.65), 4)
    if persona:
        persona.dibujar(ctx, x + w * 0.18, piso - h - 0.3 * s, s * 0.75, t, {"sentado": True, "brazos": "sostiene", "mira": -1})


# Las banderas oficiales, con su escudo y sus proporciones (paquete svg-country-flags, dominio público). Antes se
# dibujaban a mano con franjas y la de España, Costa Rica o Argentina salían sin escudo (pedido de SM, 26 dic).
DIR_BANDERAS = ROOT / "assets/sports/banderas_2d"
BANDERAS = {p.stem for p in DIR_BANDERAS.glob("*.png")}


@lru_cache(maxsize=16)
def _tela(pais: str):
    """(superficie de cairo, ancho, alto) de una bandera."""
    img = Image.open(DIR_BANDERAS / f"{pais}.png").convert("RGBA")
    return _superficie(img), img.width, img.height


def _superficie(img: Image.Image):
    """Una imagen de Pillow como superficie de cairo."""
    r, g, b, a = img.convert("RGBA").split()
    datos = bytearray(Image.merge("RGBA", (b, g, r, a)).tobytes())
    return cairo.ImageSurface.create_for_data(datos, cairo.FORMAT_ARGB32, img.width, img.height)


def bandera(ctx, x, y, w, t, pais: str):
    """La bandera de `pais` ondeando en su asta. Un código que no está en `BANDERAS` sale en blanco: el control lo marca
    (`BANDERA_EN_BLANCO`)."""
    tela = _tela(pais) if pais in BANDERAS else None
    h = w * (tela[2] / tela[1] if tela else 0.66)
    if h > w * 0.76:                 # Suiza es cuadrada
        w, h = w * 0.76 * w / h, w * 0.76
    alto_asta = w * 0.66
    miembro(ctx, x - w / 2 - 12, y - h / 2 - 20, x - w / 2 - 12, y + max(h, alto_asta) * 1.6, 14, (0.6, 0.6, 0.65), 4)
    ctx.save()
    ctx.translate(x - w / 2, y - h / 2)
    n = 48

    def onda(u):
        return math.sin(t * 4 + u * 5) * 12 * u

    for k in range(n):               # la tela, en tiras que suben y bajan
        u = k / n
        ctx.save()
        ctx.rectangle(u * w, onda(u) - 1, w / n + 1.2, h + 2)
        ctx.clip()
        if tela:
            ctx.translate(0, onda(u))
            ctx.scale(w / tela[1], h / tela[2])
            ctx.set_source_surface(tela[0], 0, 0)
        else:
            ctx.set_source_rgb(1, 1, 1)
        ctx.paint()
        ctx.restore()
        luz = math.cos(t * 4 + u * 5) * 0.13 * u        # los pliegues
        ctx.rectangle(u * w, onda(u), w / n + 1, h)
        ctx.set_source_rgba(*((1, 1, 1) if luz > 0 else (0, 0, 0)), abs(luz))
        ctx.fill()
    ctx.new_path()
    for k in range(n + 1):
        ctx.line_to(k / n * w, onda(k / n))
    for k in range(n, -1, -1):
        ctx.line_to(k / n * w, h + onda(k / n))
    ctx.close_path()
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(7)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()
    ctx.restore()


def cronometro(ctx, x, y, r, t, vueltas=1.0):
    circulo(ctx, x, y - r * 1.12, r * 0.16, (0.8, 0.8, 0.85), 5)
    circulo(ctx, x, y, r, (0.95, 0.95, 0.97), 8)
    circulo(ctx, x, y, r * 0.84, (1, 1, 1), 3)
    for k in range(12):
        a = k * math.pi / 6
        ctx.move_to(x + math.cos(a) * r * 0.7, y + math.sin(a) * r * 0.7)
        ctx.line_to(x + math.cos(a) * r * 0.8, y + math.sin(a) * r * 0.8)
        ctx.set_source_rgb(*TINTA)
        ctx.set_line_width(5)
        ctx.stroke()
    a = -math.pi / 2 + t * 2 * math.pi * vueltas / 3
    miembro(ctx, x, y, x + math.cos(a) * r * 0.65, y + math.sin(a) * r * 0.65, 8, (0.9, 0.2, 0.2), 0)
    circulo(ctx, x, y, r * 0.07, TINTA, 0)


def medalla(ctx, x, y, r, t, color=(0.98, 0.78, 0.15)):
    largo = 2.6 if r > 90 else 1.55    # en las manos, la cinta corta: la larga le tapaba la boca (22 dic)
    for lado in (-1, 1):
        ctx.new_path()
        ctx.move_to(x + lado * r * 0.2, y - r * 0.9)
        ctx.line_to(x + lado * r * 0.75, y - r * largo)
        ctx.line_to(x + lado * r * 0.25, y - r * largo)
        ctx.line_to(x - lado * r * 0.15, y - r * 0.9)
        ctx.close_path()
        relleno(ctx, (0.85, 0.15, 0.2) if lado < 0 else (0.15, 0.35, 0.8), 5)
    circulo(ctx, x, y, r, color, 8)
    circulo(ctx, x, y, r * 0.7, tuple(min(1, c * 1.1) for c in color), 4)
    brillo = (t * 0.7) % 2.0
    if brillo < 1:
        ctx.save()
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.clip()
        ctx.rectangle(x - r + brillo * 2 * r - r * 0.2, y - r, r * 0.25, 2 * r)
        ctx.set_source_rgba(1, 1, 1, 0.5)
        ctx.fill()
        ctx.restore()


def perro(ctx, x, piso, s, t, mira: int = 1, olfatea: bool = False, salta: float = 0.0):
    """Perro plano blanco con manchas negras (como Pickles): mueve la cola; si olfatea, baja la cabeza y la nariz
    se mueve. `s` es el tamaño (el cuerpo mide unas 2.2 s de largo)."""
    blanco, negro = (0.98, 0.97, 0.94), (0.16, 0.15, 0.2)
    y = piso - 0.95 * s - salta * s
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(mira, 1)
    # cola que se mueve
    ang = -0.9 + 0.45 * math.sin(t * 12)
    miembro(ctx, -1.0 * s, -0.15 * s, -1.0 * s - math.cos(ang) * 0.75 * s, -0.15 * s + math.sin(ang) * 0.75 * s,
            0.18 * s, blanco, max(3, s * 0.06))
    # patas (las de atrás un poco más oscuras para dar fondo)
    for k, px in enumerate((-0.75, -0.45, 0.45, 0.75)):
        paso = math.sin(t * 8 + k * 1.7) * 0.08 * s if salta == 0 and not olfatea else 0.0
        miembro(ctx, px * s, 0.1 * s, px * s + paso, 0.95 * s, 0.2 * s, blanco if k % 2 else (0.9, 0.89, 0.86),
                max(3, s * 0.06))
    # cuerpo y mancha
    ctx.new_path()
    ctx.save()
    ctx.scale(1.15, 0.55)
    ctx.arc(0, 0, s, 0, 2 * math.pi)
    ctx.restore()
    relleno(ctx, blanco, max(4, s * 0.07))
    ctx.new_path()
    ctx.save()
    ctx.translate(-0.25 * s, -0.12 * s)
    ctx.scale(0.55, 0.32)
    ctx.arc(0, 0, s, 0, 2 * math.pi)
    ctx.restore()
    relleno(ctx, negro, 0)
    # cabeza: arriba y contenta, o abajo olfateando
    hx_, hy = (1.15 * s, 0.25 * s + math.sin(t * 10) * 0.04 * s) if olfatea else (1.05 * s, -0.55 * s)
    miembro(ctx, 0.8 * s, -0.15 * s, hx_ - 0.1 * s, hy, 0.42 * s, blanco, max(4, s * 0.07))   # cuello
    circulo(ctx, hx_, hy, 0.42 * s, blanco, max(4, s * 0.07))
    circulo(ctx, hx_ + 0.42 * s, hy + 0.1 * s, 0.22 * s, blanco, max(3, s * 0.06))             # hocico
    circulo(ctx, hx_ + 0.6 * s, hy + 0.05 * s, 0.09 * s, negro, 0)                             # nariz
    ctx.new_path()                                                                             # oreja negra caída
    ctx.move_to(hx_ - 0.25 * s, hy - 0.3 * s)
    ctx.curve_to(hx_ - 0.6 * s, hy - 0.2 * s, hx_ - 0.55 * s, hy + 0.35 * s, hx_ - 0.3 * s, hy + 0.3 * s)
    ctx.close_path()
    relleno(ctx, negro, max(3, s * 0.05))
    circulo(ctx, hx_ + 0.12 * s, hy - 0.08 * s, 0.07 * s, negro, 0)                            # ojo
    if not olfatea:                                                                             # lengua
        ctx.new_path()
        rect_r(ctx, hx_ + 0.3 * s, hy + 0.25 * s, 0.14 * s, 0.22 * s, 0.07 * s)
        relleno(ctx, (0.95, 0.45, 0.5), max(2, s * 0.03))
    ctx.restore()


COLOR_TENIS = {"tenis": (0.85, 0.95, 0.25), "blanca": (0.97, 0.97, 0.95), "negra": (0.16, 0.16, 0.18)}


def jabalina(ctx, x, y, tam, angulo):
    """La jabalina, con su punta de metal y su agarre, inclinada `angulo` radianes."""
    c, s = math.cos(angulo) * tam * 1.9, math.sin(angulo) * tam * 1.9
    miembro(ctx, x - c, y - s, x + c, y + s, max(6, tam * 0.13), (0.96, 0.96, 0.98), 5)
    miembro(ctx, x + c * 0.86, y + s * 0.86, x + c, y + s, max(6, tam * 0.13), (0.45, 0.49, 0.56), 3)
    miembro(ctx, x - c * 0.1, y - s * 0.1, x + c * 0.12, y + s * 0.12, max(8, tam * 0.19), (0.90, 0.22, 0.24), 3)


def objeto(ctx, nombre: str, x, y, tam, t, titulo: str = ""):
    """Un objeto del guion dibujado en (x, y) con ese radio aproximado."""
    if tam < 1:          # al entrar crece desde cero: de tamaño 0, la canasta y el cinturón tiraban el video (27 dic)
        return
    _anota((x - tam, y - tam, x + tam, y + tam), "objeto", nombre)
    if nombre in ("balon", "balon_clasico", "futbol"):
        balon_clasico(ctx, x, y, tam, t * 0.8)
    elif nombre in ("pelota_beisbol", "beisbol"):
        pelota_beisbol(ctx, x, y, tam, t * 0.6)
    elif nombre == "balon_cafe":
        balon_cafe(ctx, x, y, tam)
    elif nombre == "balon_americano":
        balon_americano(ctx, x, y, tam, t)
    elif nombre == "balon_voleibol":
        balon_voleibol(ctx, x, y, tam, t * 0.8)
    elif nombre == "balon_basquet":
        balon_basquet(ctx, x, y, tam, t * 0.8)
    elif nombre == "periodico":   # un periódico cualquiera; el amarillo de L'AUTO es solo de la imprenta del Tour
        periodico(ctx, x, y, tam * 1.8, t, color=(0.96, 0.95, 0.90), titulo=titulo)
    elif nombre == "cronometro":
        cronometro(ctx, x, y, tam, t)
    elif nombre == "medalla":
        medalla(ctx, x, y, tam * 0.8, t)
    elif nombre == "tele":
        tele_antigua(ctx, x, y, tam * 2.4, t)
    elif nombre == "camiseta_amarilla":
        camiseta(ctx, x, y, tam * 2, (0.99, 0.84, 0.1), t)
    elif nombre == "saco_verde":     # el saco verde del campeón del Masters
        saco(ctx, x, y, tam * 2, (0.05, 0.42, 0.22), t)
    elif nombre.startswith("pelota_tenis"):   # pelota_tenis (amarilla), pelota_tenis_blanca, pelota_tenis_negra
        color = COLOR_TENIS.get(nombre.rsplit("_", 1)[-1], COLOR_TENIS["tenis"])
        circulo(ctx, x, y, tam, color, max(4, tam * 0.07))
        # la pelusa: orilla de fieltro y pelitos adentro (31 dic, «¿Por qué tienen pelusa?»)
        pelos = [k * 2 * math.pi / 72 for k in range(72 if tam >= 40 else 0)]
        for desde, hasta, ancho, tono in ((0.99, 1.085, 0.075, TINTA), (0.90, 1.035, 0.040, color)):
            for k, g in enumerate(pelos):
                fin = hasta + 0.025 * (k % 3)
                miembro(ctx, x + math.cos(g) * tam * desde, y + math.sin(g) * tam * desde,
                        x + math.cos(g + 0.07) * tam * fin, y + math.sin(g + 0.07) * tam * fin, tam * ancho, tono, 0)
        for k in range(26 if pelos else 0):
            g, d = k * 2.4, tam * 0.80 * math.sqrt((k + 0.5) / 26)
            px, py = x + math.cos(g) * d, y + math.sin(g) * d
            miembro(ctx, px, py, px + tam * 0.05, py - tam * 0.07, tam * 0.022, tuple(c * 0.80 for c in color), 0)
        for lado in (-1, 1):
            ctx.new_path()
            ctx.arc(x + lado * tam * 1.3, y, tam * 0.95, math.pi * (0.7 if lado > 0 else -0.3), math.pi * (1.3 if lado > 0 else 0.3))
            ctx.set_source_rgb(*((0.55, 0.56, 0.62) if nombre.endswith("blanca") else (1, 1, 1)))
            ctx.set_line_width(tam * 0.09)
            ctx.stroke()
    elif nombre == "raqueta":      # con la pelota rebotando en las cuerdas
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(0.55 + math.sin(t * 5) * 0.10)
        miembro(ctx, 0, tam * 0.35, 0, tam * 1.25, tam * 0.20, (0.20, 0.22, 0.32), max(4, tam * 0.05))
        ctx.save()
        ctx.scale(0.78, 1)
        ctx.new_path()
        ctx.arc(0, -tam * 0.35, tam * 0.72, 0, 2 * math.pi)
        ctx.restore()
        aro = ctx.copy_path()
        ctx.set_source_rgba(1, 1, 1, 0.75)
        ctx.fill_preserve()
        ctx.save()
        ctx.clip()
        for k in range(-5, 6):
            ctx.move_to(k * tam * 0.13, -tam * 1.2)
            ctx.line_to(k * tam * 0.13, tam * 0.5)
            ctx.move_to(-tam, -tam * 0.35 + k * tam * 0.14)
            ctx.line_to(tam, -tam * 0.35 + k * tam * 0.14)
        ctx.set_source_rgb(0.62, 0.64, 0.70)
        ctx.set_line_width(max(2, tam * 0.018))
        ctx.stroke()
        ctx.restore()
        for ancho, color in ((0.20, TINTA), (0.12, (0.88, 0.20, 0.22))):
            ctx.new_path()
            ctx.append_path(aro)
            ctx.set_source_rgb(*color)
            ctx.set_line_width(tam * ancho)
            ctx.stroke()
        ctx.restore()
        rebote = abs(math.sin(t * 5))
        circulo(ctx, x + tam * (0.15 - 0.75 * rebote), y - tam * (0.35 + 0.35 * rebote), tam * 0.2, COLOR_TENIS["tenis"], max(3, tam * 0.04))
    elif nombre == "pelota_golf":
        circulo(ctx, x, y, tam, (0.98, 0.98, 0.98), max(4, tam * 0.07))
        for i in range(-3, 4):
            for j in range(-3, 4):
                px, py = x + i * tam * 0.26 + (j % 2) * tam * 0.13, y + j * tam * 0.24
                if (px - x) ** 2 + (py - y) ** 2 < (tam * 0.85) ** 2:
                    ctx.arc(px, py, tam * 0.07, 0, 2 * math.pi)
                    ctx.set_source_rgba(0.6, 0.6, 0.65, 0.8)
                    ctx.fill()
    elif nombre == "trofeo":
        trofeo(ctx, x, y, tam)
    elif nombre == "trofeo_americano":   # el del Super Bowl: de plata, con un balón arriba
        trofeo_americano(ctx, x, y, tam)
    elif nombre == "copa_hockey":        # la Copa Stanley: de plata, tazón sobre un cuerpo de anillos
        copa_hockey(ctx, x, y, tam)
    elif nombre == "tee":                # la pelota de golf sobre su palito de madera
        miembro(ctx, x, y + tam * 0.15, x, y + tam, tam * 0.16, (0.80, 0.58, 0.34), 5)
        ctx.new_path()
        rect_r(ctx, x - tam * 0.26, y + tam * 0.02, tam * 0.52, tam * 0.16, tam * 0.07)
        relleno(ctx, (0.80, 0.58, 0.34), 5)
        objeto(ctx, "pelota_golf", x, y - tam * 0.45, tam * 0.5, t)
    elif nombre == "monton_arena":       # antes del tee: la pelota sobre un montoncito de arena
        ctx.new_path()
        ctx.move_to(x - tam, y + tam * 0.9)
        ctx.curve_to(x - tam * 0.45, y + tam * 0.75, x - tam * 0.4, y + tam * 0.1, x, y + tam * 0.1)
        ctx.curve_to(x + tam * 0.4, y + tam * 0.1, x + tam * 0.45, y + tam * 0.75, x + tam, y + tam * 0.9)
        ctx.close_path()
        relleno(ctx, (0.90, 0.78, 0.52), 7)
        for k in range(14):   # granitos
            gx = x + math.sin(k * 2.4) * tam * 0.5
            circulo(ctx, gx, y + tam * (0.62 + 0.2 * ((k * 5) % 7) / 7), tam * 0.025, (0.70, 0.56, 0.32), 0)
        objeto(ctx, "pelota_golf", x, y - tam * 0.3, tam * 0.45, t)
    elif nombre == "silbato":
        ctx.new_path()
        ctx.move_to(x + tam * 0.72, y - tam * 0.42)      # el cordón
        ctx.curve_to(x + tam * 1.1, y - tam * 1.1, x + tam * 0.3, y - tam * 1.25, x - tam * 0.1, y - tam * 0.95)
        ctx.set_source_rgb(0.86, 0.2, 0.22)
        ctx.set_line_width(max(4, tam * 0.09))
        ctx.stroke()
        metal = (0.98, 0.78, 0.15)
        circulo(ctx, x + tam * 0.3, y + tam * 0.15, tam * 0.62, metal, 7)
        ctx.new_path()
        rect_r(ctx, x - tam * 1.05, y - tam * 0.47, tam * 1.45, tam * 0.44, tam * 0.08)   # la boquilla
        relleno(ctx, metal, 7)
        ctx.rectangle(x - tam * 0.1, y - tam * 0.41, tam * 0.55, tam * 0.36)              # une boquilla y tambor
        ctx.set_source_rgb(*metal)
        ctx.fill()
        ctx.new_path()                                                                    # la ranura por donde sale el aire
        ctx.move_to(x - tam * 0.38, y - tam * 0.47)
        ctx.line_to(x - tam * 0.02, y - tam * 0.47)
        ctx.line_to(x - tam * 0.2, y - tam * 0.15)
        ctx.close_path()
        ctx.set_source_rgb(*TINTA)
        ctx.fill()
        circulo(ctx, x + tam * 0.3, y + tam * 0.15, tam * 0.27, (0.80, 0.58, 0.08), 5)
        circulo(ctx, x + tam * (0.3 + 0.1 * math.sin(t * 9)), y + tam * 0.22, tam * 0.13, (0.97, 0.95, 0.9), 4)   # la bolita
        circulo(ctx, x + tam * 0.72, y - tam * 0.42, tam * 0.1, (0.75, 0.78, 0.82), 4)
    elif nombre == "garrocha":       # la del salto con garrocha, un poco doblada
        dobla = 0.10 + 0.04 * math.sin(t * 2)
        puntas = ((x - tam * 1.15, y + tam * 0.75), (x + tam * 1.15, y - tam * 0.75))
        medio = (x - tam * dobla * 1.4, y - tam * dobla * 2.4)
        for color, grosor in ((TINTA, 0.27), ((0.86, 0.72, 0.38), 0.19)):
            ctx.move_to(*puntas[0])
            ctx.curve_to(*medio, *medio, *puntas[1])
            ctx.set_source_rgb(*color)
            ctx.set_line_width(max(7, tam * grosor))
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
        for u in (0.12, 0.3, 0.5, 0.7, 0.88):    # los nudos del bambú
            b0, b1, b2 = (1 - u) ** 3, 3 * u * (1 - u), u ** 3
            nx, ny = (b0 * puntas[0][i] + b1 * medio[i] + b2 * puntas[1][i] for i in (0, 1))
            circulo(ctx, nx, ny, max(4, tam * 0.115), (0.70, 0.54, 0.24), 4)
    elif nombre == "jabalina":
        jabalina(ctx, x, y, tam, -0.5)
    elif nombre == "perro_salchicha":
        perro_salchicha(ctx, x, y, tam, t)
    elif nombre == "disco":
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(1, 0.45)
        ctx.new_path()
        ctx.arc(0, tam * 0.5, tam, 0, 2 * math.pi)
        relleno(ctx, (0.12, 0.12, 0.14), 6)
        ctx.new_path()
        ctx.arc(0, 0, tam, 0, 2 * math.pi)
        relleno(ctx, (0.2, 0.2, 0.24), 6)
        ctx.restore()
    elif nombre == "perro":
        perro(ctx, x, y + tam * 0.9, tam * 0.6, t)
    elif nombre == "pulpo":
        pulpo(ctx, x, y, tam, t)
    elif nombre == "cinturon":
        cinturon(ctx, x, y, tam, t)
    elif nombre == "camiseta_lunares":   # la del mejor escalador del Tour: blanca con lunares rojos
        camiseta(ctx, x, y, tam * 2, (0.98, 0.98, 0.97), t, lunares=(0.86, 0.12, 0.15))
    elif nombre == "tabla_surf":
        tabla_surf(ctx, x, y, tam, t)
    elif nombre.startswith("bandera_"):
        bandera(ctx, x, y, tam * 2.4, t, nombre.split("_", 1)[1].upper())
    elif nombre == "antorcha":       # antorcha olímpica: mango dorado y llama que tiembla
        antorcha(ctx, x, y, tam, t)
    elif nombre == "guantes_boxeo":  # el par de guantes rojos, colgados de sus agujetas
        guantes_boxeo(ctx, x, y, tam, t)
    elif nombre == "guante_beisbol":
        guante_beisbol(ctx, x, y, tam)
    elif nombre == "guante_ambidiestro":   # el de Pat Venditte: seis dedos, con pulgar en los dos lados
        guante_beisbol(ctx, x, y, tam, dos_pulgares=True)
    elif nombre == "canasta_sin_red":
        canasta(ctx, x, y, tam, t, red=False)
    elif nombre == "canasta_duraznos":   # la cesta con fondo de 1891
        canasta_duraznos(ctx, x, y, tam, t)
    elif nombre == "canasta":        # el aro con su red, de cerca
        canasta(ctx, x, y, tam, t)
    elif nombre == "home":           # el home del béisbol: cinco lados
        home(ctx, x, y, tam)
    elif nombre == "banderitas":     # los banderines que cruzan la alberca
        banderitas(ctx, x - tam * 1.25, x + tam * 1.25, y - tam * 0.45, tam * 0.75, t, 5)
    elif nombre == "goggles":        # goggles de natación
        goggles(ctx, x, y, tam)
    elif nombre == "draisiana":      # la primera bici (1817): dos ruedas de madera, sin pedales
        draisiana(ctx, x, y, tam, t)
    elif nombre.startswith("playera_"):   # la playera de un equipo con ficha: playera_BRA-1950
        from . import reales
        reales.playera(ctx, x, y, tam, nombre.split("_", 1)[1], t)
    else:                            # trofeos y balones reales
        from . import trofeos, utiles
        if nombre in trofeos.OBJETOS:
            trofeos.dibujar(ctx, nombre, x, y, tam, t)
        elif nombre in utiles.OBJETOS:    # aquello de lo que trata el Short: la bolsa de brea, las señas, los dos gorros (1 ene)
            utiles.dibujar(ctx, nombre, x, y, tam, t)


def home(ctx, x, y, tam):
    """Home del béisbol visto de frente: cinco lados, con el borde negro."""
    for k, color in ((1.0, (0.14, 0.14, 0.18)), (0.86, (0.98, 0.98, 0.96))):
        ctx.new_path()
        for px, py in ((-0.9, -0.85), (0.9, -0.85), (0.9, 0.05), (0, 0.95), (-0.9, 0.05)):
            ctx.line_to(x + px * tam * k, y + py * tam * k)
        ctx.close_path()
        relleno(ctx, color, 6)


def goggles(ctx, x, y, tam):
    """Goggles de natación: dos lentes azules, puente y correa."""
    for lado in (-1, 1):
        miembro(ctx, x + lado * tam * 0.85, y, x + lado * tam * 1.15, y - tam * 0.22, tam * 0.16, (0.16, 0.18, 0.28), 5)
    miembro(ctx, x - tam * 0.15, y - tam * 0.08, x + tam * 0.15, y - tam * 0.08, tam * 0.12, (0.16, 0.18, 0.28), 5)
    for lado in (-1, 1):
        ctx.new_path()
        rect_r(ctx, x + lado * tam * 0.52 - tam * 0.42, y - tam * 0.34, tam * 0.84, tam * 0.68, tam * 0.3)
        relleno(ctx, (0.16, 0.18, 0.28), 6)
        ctx.new_path()
        rect_r(ctx, x + lado * tam * 0.52 - tam * 0.31, y - tam * 0.23, tam * 0.62, tam * 0.46, tam * 0.2)
        relleno(ctx, (0.35, 0.75, 0.95), 4)
        circulo(ctx, x + lado * tam * 0.52 - tam * 0.12, y - tam * 0.08, tam * 0.07, (1, 1, 1), 0)


PLATA, PLATA_SOMBRA = (0.80, 0.84, 0.89), (0.62, 0.67, 0.75)


def _brillo(ctx, x, y0, y1, grosor):
    """Reflejo blanco vertical: hace que el metal se lea como metal."""
    ctx.move_to(x, y0)
    ctx.line_to(x, y1)
    ctx.set_source_rgba(1, 1, 1, 0.65)
    ctx.set_line_width(grosor)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def trofeo(ctx, x, y, tam):
    """Copa dorada con asas (antes era un vaso amarillo sin asas; revisión del 21 dic)."""
    oro = (0.99, 0.80, 0.2)
    for lado in (-1, 1):   # asas
        for grosor, color in ((tam * 0.17 + 8, TINTA), (tam * 0.13, (0.93, 0.70, 0.12))):
            ctx.new_path()
            ctx.move_to(x + lado * tam * 0.6, y - tam * 0.8)
            ctx.curve_to(x + lado * tam * 1.15, y - tam * 0.85, x + lado * tam * 1.05, y - tam * 0.1, x + lado * tam * 0.42, y - tam * 0.12)
            ctx.set_source_rgb(*color)
            ctx.set_line_width(grosor)
            ctx.stroke()
    ctx.new_path()
    ctx.move_to(x - tam * 0.68, y - tam * 0.95)
    ctx.line_to(x + tam * 0.68, y - tam * 0.95)
    ctx.curve_to(x + tam * 0.68, y - tam * 0.05, x + tam * 0.3, y + tam * 0.2, x + tam * 0.12, y + tam * 0.3)
    ctx.line_to(x + tam * 0.12, y + tam * 0.55)
    ctx.line_to(x - tam * 0.12, y + tam * 0.55)
    ctx.line_to(x - tam * 0.12, y + tam * 0.3)
    ctx.curve_to(x - tam * 0.3, y + tam * 0.2, x - tam * 0.68, y - tam * 0.05, x - tam * 0.68, y - tam * 0.95)
    ctx.close_path()
    relleno(ctx, oro, max(3, tam * 0.045))
    ctx.new_path()
    rect_r(ctx, x - tam * 0.76, y - tam * 1.02, tam * 1.52, tam * 0.16, tam * 0.07)
    relleno(ctx, (1.0, 0.88, 0.38), max(3, tam * 0.04))
    _brillo(ctx, x - tam * 0.4, y - tam * 0.68, y - tam * 0.3, tam * 0.1)
    ctx.new_path()
    rect_r(ctx, x - tam * 0.34, y + tam * 0.5, tam * 0.68, tam * 0.14, tam * 0.05)
    relleno(ctx, oro, max(3, tam * 0.04))
    ctx.new_path()
    rect_r(ctx, x - tam * 0.5, y + tam * 0.62, tam, tam * 0.36, tam * 0.07)
    relleno(ctx, (0.45, 0.3, 0.18), max(3, tam * 0.04))


def trofeo_americano(ctx, x, y, tam):
    ctx.new_path()   # pie de tres caras que se adelgaza hacia arriba
    ctx.move_to(x - tam * 0.12, y - tam * 0.3)
    ctx.line_to(x + tam * 0.12, y - tam * 0.3)
    ctx.curve_to(x + tam * 0.14, y + tam * 0.35, x + tam * 0.3, y + tam * 0.7, x + tam * 0.5, y + tam)
    ctx.line_to(x - tam * 0.5, y + tam)
    ctx.curve_to(x - tam * 0.3, y + tam * 0.7, x - tam * 0.14, y + tam * 0.35, x - tam * 0.12, y - tam * 0.3)
    ctx.close_path()
    relleno(ctx, PLATA, max(3, tam * 0.045))
    ctx.new_path()
    ctx.move_to(x + tam * 0.03, y - tam * 0.2)
    ctx.curve_to(x + tam * 0.05, y + tam * 0.4, x + tam * 0.15, y + tam * 0.7, x + tam * 0.22, y + tam * 0.95)
    ctx.set_source_rgb(*PLATA_SOMBRA)
    ctx.set_line_width(max(3, tam * 0.04))
    ctx.stroke()
    ctx.save()   # el balón, de plata y un poco inclinado
    ctx.translate(x, y - tam * 0.58)
    ctx.rotate(-0.35)
    ctx.new_path()
    ctx.move_to(-tam * 0.66, 0)
    ctx.curve_to(-tam * 0.35, -tam * 0.5, tam * 0.35, -tam * 0.5, tam * 0.66, 0)
    ctx.curve_to(tam * 0.35, tam * 0.5, -tam * 0.35, tam * 0.5, -tam * 0.66, 0)
    ctx.close_path()
    relleno(ctx, PLATA, max(3, tam * 0.045))
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(max(2, tam * 0.035))
    ctx.move_to(-tam * 0.24, -tam * 0.08)
    ctx.line_to(tam * 0.24, -tam * 0.08)
    for k in range(-2, 3):
        ctx.move_to(k * tam * 0.1, -tam * 0.16)
        ctx.line_to(k * tam * 0.1, 0)
    ctx.stroke()
    ctx.restore()


def copa_hockey(ctx, x, y, tam):
    borde = max(3, tam * 0.045)
    for ancho_, y0, alto in ((1.0, 0.45, 0.55), (0.72, 0.0, 0.47), (0.44, -0.4, 0.42)):   # cuerpo de anillos
        ctx.new_path()
        rect_r(ctx, x - tam * ancho_ / 2, y + tam * y0, tam * ancho_, tam * alto, tam * 0.05)
        relleno(ctx, PLATA, borde)
        for k in (1, 2):
            yy = y + tam * (y0 + alto * k / 3)
            ctx.move_to(x - tam * ancho_ / 2 + borde, yy)
            ctx.line_to(x + tam * ancho_ / 2 - borde, yy)
        ctx.set_source_rgb(*PLATA_SOMBRA)
        ctx.set_line_width(max(2, tam * 0.03))
        ctx.stroke()
        _brillo(ctx, x - tam * ancho_ * 0.32, y + tam * (y0 + 0.1), y + tam * (y0 + alto - 0.1), tam * 0.06)
    ctx.new_path()   # tazón
    ctx.move_to(x - tam * 0.5, y - tam)
    ctx.line_to(x + tam * 0.5, y - tam)
    ctx.curve_to(x + tam * 0.46, y - tam * 0.6, x + tam * 0.25, y - tam * 0.42, x, y - tam * 0.42)
    ctx.curve_to(x - tam * 0.25, y - tam * 0.42, x - tam * 0.46, y - tam * 0.6, x - tam * 0.5, y - tam)
    ctx.close_path()
    relleno(ctx, PLATA, borde)
    _brillo(ctx, x - tam * 0.28, y - tam * 0.86, y - tam * 0.68, tam * 0.07)


def saco(ctx, x, y, w, color, t):
    """Saco de vestir: mangas largas, solapas, camisa, corbata y botones (antes salía una playera; 21 dic)."""
    h, borde = w * 1.05, max(3, w * 0.022)
    oscuro = tuple(c * 0.72 for c in color)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.sin(t * 1.4) * 0.03)
    for lado in (-1, 1):   # mangas largas
        ctx.new_path()
        ctx.move_to(lado * w * 0.24, -h * 0.42)
        ctx.curve_to(lado * w * 0.42, -h * 0.38, lado * w * 0.46, -h * 0.1, lado * w * 0.5, h * 0.3)
        ctx.line_to(lado * w * 0.34, h * 0.33)
        ctx.line_to(lado * w * 0.26, -h * 0.05)
        ctx.close_path()
        relleno(ctx, color, borde)
    ctx.new_path()   # cuerpo
    ctx.move_to(-w * 0.15, -h * 0.5)
    ctx.line_to(w * 0.15, -h * 0.5)
    ctx.line_to(w * 0.31, -h * 0.42)
    ctx.line_to(w * 0.29, h * 0.5)
    ctx.line_to(-w * 0.29, h * 0.5)
    ctx.line_to(-w * 0.31, -h * 0.42)
    ctx.close_path()
    relleno(ctx, color, borde)
    ctx.new_path()   # camisa
    ctx.move_to(-w * 0.13, -h * 0.5)
    ctx.line_to(w * 0.13, -h * 0.5)
    ctx.line_to(0, h * 0.08)
    ctx.close_path()
    relleno(ctx, (0.98, 0.98, 0.98), borde * 0.8)
    ctx.new_path()   # corbata
    ctx.move_to(-w * 0.035, -h * 0.47)
    ctx.line_to(w * 0.035, -h * 0.47)
    ctx.line_to(w * 0.045, -h * 0.12)
    ctx.line_to(0, h * 0.02)
    ctx.line_to(-w * 0.045, -h * 0.12)
    ctx.close_path()
    relleno(ctx, (0.75, 0.16, 0.2), borde * 0.6)
    for lado in (-1, 1):   # solapas
        ctx.new_path()
        ctx.move_to(lado * w * 0.13, -h * 0.5)
        ctx.line_to(lado * w * 0.23, -h * 0.3)
        ctx.line_to(lado * w * 0.17, -h * 0.25)
        ctx.line_to(0, h * 0.1)
        ctx.close_path()
        relleno(ctx, oscuro, borde * 0.8)
    ctx.move_to(0, h * 0.1)
    ctx.line_to(0, h * 0.49)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(borde * 0.8)
    ctx.stroke()
    for yy in (0.17, 0.32):
        circulo(ctx, w * 0.045, h * yy, w * 0.025, (0.95, 0.80, 0.3), borde * 0.5)
    ctx.restore()


def antorcha(ctx, x, y, tam, t):
    ctx.new_path()
    ctx.move_to(x - tam * 0.32, y - tam * 0.2)
    ctx.line_to(x + tam * 0.32, y - tam * 0.2)
    ctx.line_to(x + tam * 0.1, y + tam)
    ctx.line_to(x - tam * 0.1, y + tam)
    ctx.close_path()
    relleno(ctx, (0.93, 0.74, 0.25), max(4, tam * 0.05))
    vaiven = math.sin(t * 9) * tam * 0.06
    for k, color in ((1.0, (0.98, 0.45, 0.12)), (0.62, (1.0, 0.82, 0.2))):
        ctx.new_path()
        ctx.move_to(x - tam * 0.3 * k, y - tam * 0.22)
        ctx.curve_to(x - tam * 0.4 * k, y - tam * 0.6 * k, x + vaiven, y - tam * 0.75 * k,
                     x + vaiven * 1.5, y - tam * (0.3 + 0.75 * k))
        ctx.curve_to(x + vaiven, y - tam * 0.75 * k, x + tam * 0.4 * k, y - tam * 0.6 * k, x + tam * 0.3 * k, y - tam * 0.22)
        ctx.close_path()
        relleno(ctx, color, max(3, tam * 0.04) if k == 1.0 else 0)


def draisiana(ctx, x, y, tam, t):
    madera = (0.62, 0.40, 0.20)
    for dx in (-0.7, 0.7):
        cx, cy = x + dx * tam, y + tam * 0.3
        circulo(ctx, cx, cy, tam * 0.45, (0.96, 0.92, 0.84), max(5, tam * 0.07))
        for k in range(6):   # rayos de madera que giran
            a = k * math.pi / 3 + t * 1.5
            ctx.move_to(cx, cy)
            ctx.line_to(cx + math.cos(a) * tam * 0.42, cy + math.sin(a) * tam * 0.42)
        ctx.set_source_rgb(*madera)
        ctx.set_line_width(max(3, tam * 0.05))
        ctx.stroke()
    miembro(ctx, x - tam * 0.7, y + tam * 0.3, x + tam * 0.75, y - tam * 0.15, tam * 0.14, madera, 5)
    miembro(ctx, x + tam * 0.7, y + tam * 0.3, x + tam * 0.62, y - tam * 0.55, tam * 0.1, madera, 5)   # horquilla
    miembro(ctx, x + tam * 0.45, y - tam * 0.58, x + tam * 0.85, y - tam * 0.52, tam * 0.08, (0.3, 0.3, 0.32), 4)
    ctx.new_path()
    rect_r(ctx, x - tam * 0.35, y - tam * 0.2, tam * 0.5, tam * 0.16, tam * 0.06)   # asiento
    relleno(ctx, (0.35, 0.22, 0.12), 4)


def perro_salchicha(ctx, x, y, tam, t):
    """Perro salchicha de perfil: cuerpo largo, patas cortas y orejas caídas."""
    cafe, oscuro = (0.72, 0.43, 0.22), (0.50, 0.28, 0.14)
    menea = math.sin(t * 9) * 0.12
    miembro(ctx, x - tam * 0.95, y + tam * 0.05, x - tam * 1.3, y - tam * (0.35 + menea), tam * 0.13, cafe)
    for k, dx in enumerate((-0.72, -0.5, 0.42, 0.64)):
        miembro(ctx, x + tam * dx, y + tam * 0.25, x + tam * dx, y + tam * 0.62, tam * 0.19, oscuro if k % 2 == 0 else cafe)
    ctx.new_path()
    rect_r(ctx, x - tam * 1.05, y - tam * 0.12, tam * 2.0, tam * 0.56, tam * 0.27)
    relleno(ctx, cafe, 7)
    miembro(ctx, x + tam * 0.72, y + tam * 0.05, x + tam * 0.92, y - tam * 0.36, tam * 0.32, cafe)
    ctx.new_path()      # hocico
    rect_r(ctx, x + tam * 0.9, y - tam * 0.52, tam * 0.62, tam * 0.27, tam * 0.13)
    relleno(ctx, cafe, 7)
    circulo(ctx, x + tam * 0.95, y - tam * 0.5, tam * 0.31, cafe, 7)
    circulo(ctx, x + tam * 1.5, y - tam * 0.45, tam * 0.085, TINTA, 0)
    circulo(ctx, x + tam * 1.05, y - tam * 0.58, tam * 0.085, (1, 1, 1), 4)
    circulo(ctx, x + tam * 1.07, y - tam * 0.57, tam * 0.045, TINTA, 0)
    miembro(ctx, x + tam * 0.8, y - tam * 0.6, x + tam * 0.7, y - tam * 0.17, tam * 0.24, oscuro)      # oreja


def pulpo(ctx, x, y, tam, t):
    """Pulpo morado de caricatura: cabeza redonda, ojos grandes y ocho brazos que ondulan."""
    color = (0.62, 0.30, 0.62)
    for i in range(8):
        ang = math.pi * (0.08 + 0.84 * i / 7)          # los ocho brazos abiertos hacia abajo
        ctx.new_path()
        x0, y0 = x + math.cos(ang) * tam * 0.45, y + tam * 0.15
        ctx.move_to(x0, y0)
        for k in range(1, 7):
            d = tam * 0.17 * k
            ola = math.sin(t * 3 + i * 0.9 + k * 0.8) * tam * 0.06 * k / 3
            ctx.line_to(x0 + math.cos(ang) * d * 1.1 - math.sin(ang) * ola,
                        y0 + math.sin(ang) * d * 0.95 + math.cos(ang) * ola)
        ctx.set_source_rgb(*TINTA)
        ctx.set_line_width(tam * 0.2 + 8)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
        ctx.set_source_rgb(*color)
        ctx.set_line_width(tam * 0.2)
        ctx.stroke()
    ctx.new_path()
    ctx.save()
    ctx.translate(x, y - tam * 0.2)
    ctx.scale(1, 1.12)
    ctx.arc(0, 0, tam * 0.62, 0, 2 * math.pi)
    ctx.restore()
    relleno(ctx, color, 8)
    for lado in (-1, 1):
        circulo(ctx, x + lado * tam * 0.24, y - tam * 0.22, tam * 0.15, (1, 1, 1), 5)
        circulo(ctx, x + lado * tam * 0.22, y - tam * 0.2, tam * 0.07, TINTA, 0)
    ctx.new_path()
    ctx.arc(x, y - tam * 0.02, tam * 0.16, 0.15 * math.pi, 0.85 * math.pi)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(max(4, tam * 0.04))
    ctx.stroke()


def guantes_boxeo(ctx, x, y, tam, t):
    """Par de guantes de boxeo rojos, uno junto al otro, que se mecen apenas."""
    for lado in (-1, 1):
        ctx.save()
        ctx.translate(x + lado * tam * 0.52, y)
        ctx.rotate(lado * (0.14 + math.sin(t * 1.6) * 0.04))
        ctx.scale(lado, 1)                   # el pulgar siempre hacia adentro
        ctx.new_path()                       # puño blanco
        rect_r(ctx, -tam * 0.30, tam * 0.42, tam * 0.62, tam * 0.44, tam * 0.08)
        relleno(ctx, (0.96, 0.95, 0.92), max(4, tam * 0.05))
        ctx.new_path()                       # la parte acolchada
        ctx.move_to(-tam * 0.36, tam * 0.46)
        ctx.curve_to(-tam * 0.52, 0, -tam * 0.52, -tam * 0.85, tam * 0.05, -tam * 0.85)
        ctx.curve_to(tam * 0.58, -tam * 0.85, tam * 0.56, 0, tam * 0.38, tam * 0.46)
        ctx.close_path()
        relleno(ctx, (0.85, 0.13, 0.15), max(4, tam * 0.05))
        ctx.new_path()                       # pulgar
        ctx.move_to(-tam * 0.40, tam * 0.24)
        ctx.curve_to(-tam * 0.74, tam * 0.12, -tam * 0.70, -tam * 0.42, -tam * 0.42, -tam * 0.36)
        ctx.curve_to(-tam * 0.24, -tam * 0.30, -tam * 0.22, tam * 0.05, -tam * 0.20, tam * 0.24)
        ctx.close_path()
        relleno(ctx, (0.74, 0.09, 0.12), max(4, tam * 0.05))
        ctx.new_path()                       # brillo del cuero
        ctx.move_to(tam * 0.18, -tam * 0.62)
        ctx.curve_to(tam * 0.34, -tam * 0.54, tam * 0.38, -tam * 0.34, tam * 0.36, -tam * 0.16)
        ctx.set_source_rgba(1, 1, 1, 0.55)
        ctx.set_line_width(tam * 0.07)
        ctx.stroke()
        ctx.restore()


def guante_beisbol(ctx, x, y, tam, dos_pulgares=False):
    """Guante de béisbol de piel café, con la palma al frente. `dos_pulgares`: el de seis dedos de un pitcher que
    lanza con las dos manos (un pulgar a cada lado)."""
    piel, sombra = (0.72, 0.42, 0.20), (0.55, 0.30, 0.13)
    borde = max(4, tam * 0.05)
    dedos = [(-0.42, -0.86), (-0.14, -0.98), (0.14, -0.98), (0.42, -0.86)]
    for dx, dy in dedos:
        miembro(ctx, x + dx * tam * 0.85, y, x + dx * tam, y + dy * tam, tam * 0.25, piel, borde)
    for lado in ((-1, 1) if dos_pulgares else (-1,)):
        miembro(ctx, x + lado * tam * 0.45, y + tam * 0.35, x + lado * tam * 0.92, y - tam * 0.28, tam * 0.29, piel, borde)
        for k in range(3):                   # la red entre el pulgar y el índice
            yy = y - tam * (0.02 + 0.17 * k)
            miembro(ctx, x + lado * tam * (0.68 + 0.07 * k), yy, x + lado * tam * 0.44, yy - tam * 0.06, tam * 0.045, sombra, 0)
    ctx.new_path()
    ctx.save()
    ctx.translate(x, y + tam * 0.28)
    ctx.scale(1, 0.92)
    ctx.arc(0, 0, tam * 0.62, 0, 2 * math.pi)
    ctx.restore()
    relleno(ctx, piel, borde)
    ctx.new_path()                           # el hueco donde cae la pelota
    ctx.arc(x, y + tam * 0.16, tam * 0.34, 0, 2 * math.pi)
    ctx.set_source_rgb(*sombra)
    ctx.fill()


def canasta(ctx, x, y, tam, t, red=True):
    """El aro y la red de básquet de cerca, con el balón que la cruza y la mueve."""
    ancho, alto = tam * 0.95, tam * 1.15
    aro_y = y - tam * 0.35
    ciclo = (t % 2.4) / 2.4
    by = aro_y - tam * 1.0 + ciclo * tam * 3.0
    ctx.new_path()                           # la parte de atrás del aro
    ctx.save()
    ctx.translate(x, aro_y)
    ctx.scale(1, 0.26)
    ctx.arc(0, 0, ancho, math.pi, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgb(0.75, 0.30, 0.08)
    ctx.set_line_width(tam * 0.09)
    ctx.stroke()
    balon_basquet(ctx, x, by, tam * 0.5, t * 0.8)
    jala = max(0.0, 1 - abs(by - (aro_y + alto * 0.6)) / (tam * 0.7)) * tam * 0.12   # la red se abre al pasar el balón
    def punto(k, fila):                      # nudos de la red: angosta abajo
        f = fila / 4
        a = ancho * (1 - 0.42 * f) + jala * f
        return x + (k / 4 - 1) * a, aro_y + math.sqrt(max(0, 1 - (k / 4 - 1) ** 2)) * ancho * 0.26 * (1 - 0.4 * f) + alto * f
    for color, grosor in ((TINTA, tam * 0.085), ((1, 1, 1), tam * 0.045)) if red else ():
        for fila in range(4):
            for k in range(9):
                for d in (-1, 1):
                    if 0 <= k + d <= 8 and (k + fila) % 2 == 0:
                        ctx.move_to(*punto(k, fila))
                        ctx.line_to(*punto(k + d, fila + 1))
        ctx.set_source_rgb(*color)
        ctx.set_line_width(grosor)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
    for color, grosor in ((TINTA, tam * 0.16), ((0.95, 0.42, 0.12), tam * 0.09)):   # el frente del aro
        ctx.new_path()
        ctx.save()
        ctx.translate(x, aro_y)
        ctx.scale(1, 0.26)
        ctx.arc(0, 0, ancho, 0, math.pi)
        ctx.restore()
        ctx.set_source_rgb(*color)
        ctx.set_line_width(grosor)
        ctx.stroke()


def canasta_duraznos(ctx, x, y, tam, t):
    """La cesta de duraznos de 1891, con fondo: el balón entra y se queda adentro."""
    arriba, alto, a, b = y - tam * 0.35, tam * 1.15, tam * 0.95, tam * 0.7
    ciclo = (t % 2.8) / 2.8
    by = arriba - tam * 1.0 + min(1.0, ciclo * 2.2) ** 2 * tam * 1.05
    def elipse(cy, r, desde, hasta):
        ctx.save()
        ctx.translate(x, cy)
        ctx.scale(1, 0.24)
        ctx.arc(0, 0, r, desde, hasta)
        ctx.restore()
    ctx.new_path()                           # el hueco, detrás del balón
    elipse(arriba, a, 0, 2 * math.pi)
    relleno(ctx, (0.42, 0.26, 0.13), 7)
    balon_cafe(ctx, x, by, tam * 0.46)
    ctx.new_path()                           # la pared de enfrente, tejida, y su fondo
    elipse(arriba, a, 0, math.pi)
    ctx.line_to(x - b, arriba + alto)
    ctx.save()
    ctx.translate(x, arriba + alto)
    ctx.scale(1, 0.24)
    ctx.arc_negative(0, 0, b, math.pi, 0)
    ctx.restore()
    ctx.close_path()
    camino = ctx.copy_path()
    relleno(ctx, (0.84, 0.62, 0.34), 8)
    ctx.save()
    ctx.append_path(camino)
    ctx.clip()
    for k in range(-5, 6):                   # varas
        ctx.move_to(x + k * a / 5, arriba)
        ctx.line_to(x + k * b / 5, arriba + alto * 1.3)
    ctx.set_source_rgba(0.45, 0.28, 0.12, 0.8)
    ctx.set_line_width(tam * 0.035)
    ctx.stroke()
    for k in range(1, 4):                    # aros
        ctx.new_path()
        elipse(arriba + alto * k / 4, a - (a - b) * k / 4 + 4, 0, math.pi)
        ctx.set_source_rgb(0.62, 0.41, 0.19)
        ctx.set_line_width(tam * 0.09)
        ctx.stroke()
    ctx.restore()
    for color, grosor in ((TINTA, tam * 0.17), ((0.70, 0.47, 0.22), tam * 0.1)):
        ctx.new_path()
        elipse(arriba, a, 0, math.pi)
        ctx.set_source_rgb(*color)
        ctx.set_line_width(grosor)
        ctx.stroke()


def niebla(ctx, t):
    """Niebla cerrada encima de la cancha: un velo blanco y nubes bajas que se mueven despacio."""
    ctx.rectangle(-W * 0.1, -H * 0.1, W * 1.2, H * 1.2)
    ctx.set_source_rgba(0.86, 0.89, 0.92, 0.66)
    ctx.fill()
    r = random.Random(5)
    for k in range(16):
        x = (r.random() * W * 1.6 + t * (18 + 14 * (k % 3))) % (W * 1.6) - W * 0.3
        y, rr = H * (0.30 + 0.65 * r.random()), 220 + 200 * r.random()
        g = cairo.RadialGradient(x, y, 10, x, y, rr)
        g.add_color_stop_rgba(0, 0.95, 0.96, 0.98, 0.55)
        g.add_color_stop_rgba(1, 0.95, 0.96, 0.98, 0)
        ctx.arc(x, y, rr, 0, 2 * math.pi)
        ctx.set_source(g)
        ctx.fill()


def cinturon(ctx, x, y, tam, t):
    """Cinturón de campeón de piel roja con hebilla de plata (el premio del primer Open, 1860)."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.sin(t * 1.3) * 0.05)
    ctx.new_path()
    rect_r(ctx, -tam * 1.6, -tam * 0.28, tam * 3.2, tam * 0.56, tam * 0.12)
    relleno(ctx, (0.78, 0.12, 0.14), 8)
    for lado in (-1, 1):            # costuras
        ctx.new_path()
        ctx.move_to(-tam * 1.5, lado * tam * 0.18)
        ctx.line_to(tam * 1.5, lado * tam * 0.18)
        ctx.set_source_rgba(1, 0.85, 0.6, 0.8)
        ctx.set_line_width(max(3, tam * 0.025))
        ctx.set_dash([tam * 0.08, tam * 0.06])
        ctx.stroke()
        ctx.set_dash([])
    ctx.new_path()
    ctx.save()
    ctx.scale(1.25, 1)
    ctx.arc(0, 0, tam * 0.55, 0, 2 * math.pi)
    ctx.restore()
    relleno(ctx, (0.82, 0.84, 0.88), 8)
    ctx.new_path()
    ctx.save()
    ctx.scale(1.25, 1)
    ctx.arc(0, 0, tam * 0.32, 0, 2 * math.pi)
    ctx.restore()
    relleno(ctx, (0.93, 0.95, 0.98), 6)      # toda de plata: el centro era dorado y la voz dice «hebilla de plata»
    if math.sin(t * 3) > -0.4:     # destello de la hebilla
        circulo(ctx, -tam * 0.18, -tam * 0.12, tam * 0.06, (1, 1, 1), 0)
    ctx.restore()


def tabla_surf(ctx, x, y, tam, t):
    """Tabla de surf de madera larga (como la de Duke Kahanamoku), inclinada y meciéndose."""
    ctx.save()
    ctx.translate(x, y + math.sin(t * 2) * tam * 0.05)
    ctx.rotate(-0.35 + math.sin(t * 1.5) * 0.04)
    ctx.new_path()
    L, A = tam * 1.9, tam * 0.42
    ctx.move_to(-L, 0)
    ctx.curve_to(-L * 0.6, -A, L * 0.6, -A, L, 0)
    ctx.curve_to(L * 0.6, A, -L * 0.6, A, -L, 0)
    ctx.close_path()
    relleno(ctx, (0.80, 0.56, 0.30), 8)
    ctx.new_path()
    ctx.move_to(-L * 0.9, 0)
    ctx.line_to(L * 0.9, 0)
    ctx.set_source_rgb(0.55, 0.33, 0.15)
    ctx.set_line_width(max(4, tam * 0.05))
    ctx.stroke()
    ctx.restore()


def camiseta(ctx, x, y, w, color, t, numero="", lunares=None):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.sin(t * 1.4) * 0.04)
    h = w * 0.95
    ctx.new_path()
    ctx.move_to(-w * 0.22, -h / 2)
    ctx.curve_to(-w * 0.1, -h * 0.38, w * 0.1, -h * 0.38, w * 0.22, -h / 2)
    ctx.line_to(w * 0.5, -h * 0.38)
    ctx.line_to(w * 0.42, -h * 0.12)
    ctx.line_to(w * 0.3, -h * 0.17)
    ctx.line_to(w * 0.3, h / 2)
    ctx.line_to(-w * 0.3, h / 2)
    ctx.line_to(-w * 0.3, -h * 0.17)
    ctx.line_to(-w * 0.42, -h * 0.12)
    ctx.line_to(-w * 0.5, -h * 0.38)
    ctx.close_path()
    if lunares:   # lunares recortados a la forma de la camiseta
        ctx.save()
        ctx.clip_preserve()
        ctx.set_source_rgb(*color)
        ctx.paint()
        for i in range(-5, 6):
            for j in range(-5, 6):
                ctx.new_path()
                ctx.arc(i * w * 0.14 + (j % 2) * w * 0.07, j * h * 0.13, w * 0.045, 0, 2 * math.pi)
                ctx.set_source_rgb(*lunares)
                ctx.fill()
        ctx.restore()
        ctx.new_path()
        ctx.move_to(-w * 0.22, -h / 2)
        ctx.curve_to(-w * 0.1, -h * 0.38, w * 0.1, -h * 0.38, w * 0.22, -h / 2)
        ctx.line_to(w * 0.5, -h * 0.38)
        ctx.line_to(w * 0.42, -h * 0.12)
        ctx.line_to(w * 0.3, -h * 0.17)
        ctx.line_to(w * 0.3, h / 2)
        ctx.line_to(-w * 0.3, h / 2)
        ctx.line_to(-w * 0.3, -h * 0.17)
        ctx.line_to(-w * 0.42, -h * 0.12)
        ctx.line_to(-w * 0.5, -h * 0.38)
        ctx.close_path()
        ctx.set_source_rgb(*TINTA)
        ctx.set_line_width(8)
        ctx.stroke()
    else:
        relleno(ctx, color, 8)
    if numero:
        _texto_cairo(ctx, numero, 0, h * 0.08, h * 0.38, TINTA)
    ctx.restore()


# ---------------------------------------------------------------- más lugares

def fondo_cielo_campo(ctx, t, pasto=(0.36, 0.72, 0.36), horizonte=0.6, nublado: bool = False):
    cielo = ((0.40, 0.46, 0.54), (0.66, 0.71, 0.77)) if nublado else ((0.45, 0.72, 0.95), (0.80, 0.90, 0.98))
    gradiente_v(ctx, 0, 0, W, H * horizonte, *cielo)
    # nubes: la alta va y viene a la derecha y la baja cruza por debajo de la marca de agua. Antes una pasaba justo
    # detrás de «ENTY» (blanco sobre blanco) y no se leía (revisión del 24 dic)
    for cx, cy in ((W * 0.62 + math.sin(t * 0.25) * 60, H * 0.15), ((W * 0.75 + t * 30) % (W + 300) - 150, H * 0.265)):
        x0, y0 = ctx.user_to_device(cx - 60, cy - 85)
        x1, y1 = ctx.user_to_device(cx + 160, cy + 70)
        _anota((x0, y0, x1, y1), "nube", "")
        for dx, dy, rr in ((0, 0, 60), (55, -25, 55), (110, 0, 50), (55, 10, 60)):
            ctx.arc(cx + dx, cy + dy, rr, 0, 2 * math.pi)
            ctx.set_source_rgb(*((0.56, 0.61, 0.68) if nublado else (1, 1, 1)))
            ctx.fill()
    gradiente_v(ctx, 0, H * horizonte, W, H * (1 - horizonte), pasto, tuple(c * 0.85 for c in pasto))
    ctx.move_to(0, H * horizonte)
    ctx.line_to(W, H * horizonte)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(6)
    ctx.stroke()


def fondo_diamante(ctx, t):
    fondo_cielo_campo(ctx, t, horizonte=0.55)
    ctx.new_path()   # tierra del diamante
    ctx.move_to(W / 2, H * 0.6)
    ctx.line_to(W * 1.05, H * 0.8)
    ctx.line_to(W / 2, H * 1.05)
    ctx.line_to(-W * 0.05, H * 0.8)
    ctx.close_path()
    relleno(ctx, (0.80, 0.58, 0.38), 6)
    ctx.new_path()
    ctx.move_to(W / 2, H * 0.66)
    ctx.line_to(W * 0.86, H * 0.8)
    ctx.line_to(W / 2, H * 0.97)
    ctx.line_to(W * 0.14, H * 0.8)
    ctx.close_path()
    relleno(ctx, (0.36, 0.72, 0.36), 5)
    for bx, by in ((W / 2, H * 0.66), (W * 0.86, H * 0.8), (W * 0.14, H * 0.8)):
        ctx.new_path()
        ctx.rectangle(bx - 25, by - 25, 50, 50)
        relleno(ctx, (1, 1, 1), 4)


def fondo_hielo(ctx, t):
    gradiente_v(ctx, 0, 0, W, H * 0.5, (0.22, 0.30, 0.52), (0.35, 0.45, 0.68))
    gradiente_v(ctx, 0, H * 0.38, W, H * 0.14, (0.30, 0.25, 0.45), (0.25, 0.20, 0.38))
    r = random.Random(5)
    for k in range(-1, W // 60 + 2):   # público pequeño
        for fila in range(3):
            xx, yy = k * 60 + fila * 20, H * 0.4 + fila * 50
            circulo(ctx, xx, yy, 16, r.choice(PIELES), 3)
    ctx.new_path()   # valla
    ctx.rectangle(0, H * 0.5, W, 70)
    relleno(ctx, (0.98, 0.98, 1.0), 6)
    ctx.rectangle(0, H * 0.5 + 45, W, 16)
    ctx.set_source_rgb(0.85, 0.2, 0.25)
    ctx.fill()
    gradiente_v(ctx, 0, H * 0.5 + 70, W, H * 0.5, (0.88, 0.95, 1.0), (0.78, 0.88, 0.97))
    for k in range(6):   # brillo del hielo
        ctx.move_to(k * 220 - 100 + (t * 40) % 220, H)
        ctx.line_to(k * 220 + (t * 40) % 220, H * 0.58)
        ctx.set_source_rgba(1, 1, 1, 0.6)
        ctx.set_line_width(14)
        ctx.stroke()
    ctx.move_to(0, H * 0.75)
    ctx.line_to(W, H * 0.75)
    ctx.set_source_rgba(0.85, 0.2, 0.25, 0.7)
    ctx.set_line_width(12)
    ctx.stroke()


def fondo_carretera(ctx, t):
    fondo_cielo_campo(ctx, t, pasto=(0.50, 0.75, 0.35), horizonte=0.5)
    for k in range(5):   # cerros
        ctx.arc(k * 300 - 50, H * 0.52, 220, math.pi, 2 * math.pi)
        ctx.set_source_rgb(0.42, 0.66, 0.32)
        ctx.fill()
    ctx.new_path()
    ctx.rectangle(0, H * 0.7, W, H * 0.2)
    relleno(ctx, (0.35, 0.35, 0.4), 6)
    off = (t * 700) % 200
    for k in range(-1, W // 200 + 2):
        ctx.rectangle(k * 200 - off, H * 0.8 - 6, 110, 12)
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()


def fondo_velodromo(ctx, t, al_aire_libre: bool = False):
    """La pista de madera, bajo techo o al aire libre (la de Ciudad de México en 1972): el keirin y las bicis sin frenos salían en una carretera de campo (31 dic)."""
    arriba = ((0.42, 0.74, 0.96), (0.80, 0.93, 0.99)) if al_aire_libre else ((0.20, 0.30, 0.52), (0.36, 0.50, 0.74))
    gradiente_v(ctx, 0, 0, W, H * 0.5, *arriba)
    for k in range(0 if al_aire_libre else 4):             # lámparas del techo
        ctx.new_path()
        rect_r(ctx, 70 + k * 260, H * 0.245, 160, 20, 10)
        relleno(ctx, (1.0, 0.97, 0.80), 5)
    r = random.Random(8)
    for fila in range(3):                                  # gradas con público, quietas al fondo
        y = H * (0.445 + 0.042 * fila)
        ctx.rectangle(0, y, W, H * 0.045)
        ctx.set_source_rgb(0.24 + 0.05 * fila, 0.30 + 0.05 * fila, 0.48 + 0.05 * fila)
        ctx.fill()
        for k in range(15):
            x = 10 + k * 76 + 38 * (fila % 2)
            circulo(ctx, x, y + 26 + math.sin(t * 5 + k * 1.7 + fila) * 4, 21, r.choice(PIELES), 4)
    ctx.rectangle(0, H * 0.565, W, H * 0.03)
    ctx.set_source_rgb(0.34, 0.40, 0.58)
    ctx.fill()
    ctx.new_path()                                         # la pista sube al fondo: es la curva con peralte
    ctx.move_to(-20, H * 0.585)
    ctx.curve_to(W * 0.3, H * 0.572, W * 0.7, H * 0.572, W + 20, H * 0.585)
    ctx.line_to(W + 20, H * 0.925)
    ctx.line_to(-20, H * 0.925)
    ctx.close_path()
    relleno(ctx, (0.89, 0.70, 0.44), 7)
    off = (t * 700) % 190                                  # las tablas pasan: se ve que van rápido
    for k in range(-1, W // 190 + 3):
        for j, y in enumerate((0.605, 0.66, 0.72, 0.785, 0.85)):
            x = k * 190 - off + 80 * (j % 2)
            ctx.move_to(x, H * y)
            ctx.line_to(x + 105, H * y)
            ctx.set_source_rgba(0.60, 0.42, 0.22, 0.45)
            ctx.set_line_width(5)
            ctx.stroke()
    for y, color, grosor in ((0.69, (0.16, 0.36, 0.78), 12), (0.872, (0.82, 0.16, 0.18), 12), (0.902, (0.10, 0.10, 0.14), 12)):
        ctx.move_to(0, H * y)                              # línea azul, roja (sprint) y negra (la que mide la vuelta)
        ctx.line_to(W, H * y)
        ctx.set_source_rgb(*color)
        ctx.set_line_width(grosor)
        ctx.stroke()
    ctx.rectangle(0, H * 0.925, W, H * 0.03)               # la franja azul de la orilla
    relleno(ctx, (0.30, 0.66, 0.92), 6)
    gradiente_v(ctx, 0, H * 0.958, W, H * 0.042, (0.62, 0.66, 0.74), (0.52, 0.56, 0.64))


def arco_triunfo(ctx, x, piso, w):
    """Un arco de piedra al fondo de la avenida (la meta del Tour en París)."""
    piedra, sombra, h = (0.90, 0.84, 0.72), (0.76, 0.69, 0.56), w * 1.0
    ctx.new_path()
    ctx.rectangle(x - w / 2, piso - h, w, h)
    relleno(ctx, piedra, 7)
    ctx.new_path()   # el hueco
    ctx.move_to(x - w * 0.18, piso)
    ctx.line_to(x - w * 0.18, piso - h * 0.45)
    ctx.arc(x, piso - h * 0.45, w * 0.18, math.pi, 2 * math.pi)
    ctx.line_to(x + w * 0.18, piso)
    ctx.close_path()
    relleno(ctx, (0.62, 0.80, 0.93), 6)
    for yy, alto, sobra in ((1.0, 0.07, 0.05), (0.78, 0.045, 0.03)):   # cornisas
        ctx.new_path()
        ctx.rectangle(x - w * (0.5 + sobra), piso - h * yy, w * (1 + 2 * sobra), h * alto)
        relleno(ctx, sombra, 6)
    for lado in (-1, 1):   # relieves
        ctx.new_path()
        rect_r(ctx, x + lado * w * 0.34 - w * 0.09, piso - h * 0.62, w * 0.18, h * 0.3, 8)
        relleno(ctx, sombra, 5)


def fondo_fabrica(ctx, t):
    gradiente_v(ctx, 0, 0, W, H * 0.62, (0.90, 0.88, 0.82), (0.82, 0.80, 0.74))
    for k in range(3):   # ventanas altas
        ctx.new_path()
        rect_r(ctx, 90 + k * 330, 510, 240, 260, 12)       # debajo del subtítulo de dos renglones (29 dic)
        relleno(ctx, (0.65, 0.85, 0.98), 6)
    gradiente_v(ctx, 0, H * 0.62, W, H * 0.38, (0.62, 0.55, 0.48), (0.52, 0.46, 0.40))
    ctx.move_to(0, H * 0.62)
    ctx.line_to(W, H * 0.62)
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(6)
    ctx.stroke()
    ctx.new_path()   # mesa de trabajo
    rect_r(ctx, 60, H * 0.74, W - 120, 60, 10)
    relleno(ctx, (0.65, 0.42, 0.25))


def fondo_imprenta(ctx, t):
    gradiente_v(ctx, 0, 0, W, H, (0.98, 0.90, 0.55), (0.95, 0.80, 0.35))
    for k in range(7):   # hojas amarillas volando
        x = (k * 190 + t * 160 * (1 + k % 3)) % (W + 200) - 100
        y = 450 + (k * 233) % 900 + math.sin(t * 2 + k) * 40
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(t + k)
        ctx.new_path()
        ctx.rectangle(-60, -80, 120, 160)
        relleno(ctx, (0.99, 0.88, 0.3), 5)
        ctx.restore()


# ---------------------------------------------------------------- canchas de cada deporte

LINEAS_RUTA = {"azul": (0.10, 0.36, 0.85), "verde": (0.10, 0.58, 0.28)}


def ruta_maraton(ctx, t, linea: str, corre: bool) -> None:
    """La calle con la línea pintada que marca la ruta más corta: «la línea azul» se explicaba en una pista roja, sin
    ninguna línea (1 ene, en la cola). Los corredores van encima de ella."""
    ctx.new_path()
    ctx.rectangle(0, H * 0.62, W, H * 0.40)
    relleno(ctx, (0.47, 0.49, 0.54), 6)
    ctx.rectangle(0, H * 0.62, W, H * 0.022)
    ctx.set_source_rgb(0.80, 0.81, 0.83)            # la banqueta
    ctx.fill()
    avance = t * 620 if corre else 0.0
    y, alto, largo, hueco = H * 0.872, 26, 250, 90
    for j in range(-1, 5):                          # trazos largos: así se ve que avanzan
        x = j * (largo + hueco) + (largo + hueco) - avance % (largo + hueco)
        ctx.new_path()
        ctx.move_to(x + 14, y)
        ctx.line_to(x + largo, y)
        ctx.line_to(x + largo - 14, y + alto)
        ctx.line_to(x, y + alto)
        ctx.close_path()
        ctx.set_source_rgb(*LINEAS_RUTA.get(linea, LINEAS_RUTA["azul"]))
        ctx.fill()


def fondo_pista(ctx, t):
    fondo_estadio(ctx, t, noche=False)
    ctx.new_path()
    ctx.rectangle(0, H * 0.62, W, H * 0.3)
    relleno(ctx, (0.80, 0.33, 0.25), 6)
    for k in range(1, 5):
        y = H * 0.62 + k * H * 0.06
        ctx.move_to(0, y)
        ctx.line_to(W, y)
        ctx.set_source_rgb(1, 1, 1)
        ctx.set_line_width(5)
        ctx.stroke()


def fondo_lodo(ctx, t):
    """Cancha de tierra al aire libre, con charcos y lluvia (la final de básquet de 1936)."""
    fondo_cielo_campo(ctx, t, pasto=(0.52, 0.38, 0.24), horizonte=0.55, nublado=True)
    for cx, cy, rx in ((0.22, 0.72, 150), (0.7, 0.8, 190), (0.45, 0.93, 130)):   # charcos
        ctx.save()
        ctx.translate(W * cx, H * cy)
        ctx.scale(1, 0.28)
        ctx.arc(0, 0, rx, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(0.40, 0.30, 0.22, 0.9)
        ctx.fill()
    ctx.new_path()
    lluvia(ctx, t)


def lluvia(ctx, t, n: int = 110):
    """Gotas gruesas que sí se ven en el teléfono (con 3 px casi no se notaban; revisión del 22 dic)."""
    r = random.Random(5)
    ctx.new_path()
    for _ in range(n):
        px = (r.random() * W - t * 60) % W
        py = (r.random() * H + t * 1300 * r.uniform(0.85, 1.15)) % (H + 80) - 80
        ctx.move_to(px, py)
        ctx.line_to(px - 12, py + 62)
    ctx.set_source_rgba(0.82, 0.92, 1.0, 0.75)
    ctx.set_line_width(6)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


SUPERFICIES_TENIS = {"dura": (0.25, 0.55, 0.80), "dura_verde": (0.16, 0.50, 0.38), "pasto": (0.36, 0.68, 0.33), "arcilla": (0.80, 0.45, 0.28)}


def fondo_tenis(ctx, t, superficie: str = "dura"):
    """Cancha dura azul (`dura_verde`: las de antes de 2005); `superficie: pasto` (Wimbledon) es verde y `arcilla` (Roland Garros) naranja.
    Revisión del 20 dic: «el pasto de Wimbledon» se dibujaba en una cancha azul."""
    fondo_cielo_campo(ctx, t, pasto=SUPERFICIES_TENIS.get(superficie, SUPERFICIES_TENIS["dura"]), horizonte=0.55)
    ctx.move_to(W * 0.1, H * 0.95)
    ctx.line_to(W * 0.3, H * 0.6)
    ctx.line_to(W * 0.7, H * 0.6)
    ctx.line_to(W * 0.9, H * 0.95)
    ctx.set_source_rgb(1, 1, 1)
    ctx.set_line_width(7)
    ctx.stroke()
    ctx.new_path()   # red
    ctx.rectangle(W * 0.05, H * 0.66, W * 0.9, 90)
    ctx.set_source_rgba(1, 1, 1, 0.35)
    ctx.fill()
    for k in range(0, int(W * 0.9), 26):
        ctx.move_to(W * 0.05 + k, H * 0.66)
        ctx.line_to(W * 0.05 + k, H * 0.66 + 90)
    ctx.set_source_rgba(*TINTA, 0.6)
    ctx.set_line_width(2)
    ctx.stroke()
    ctx.rectangle(W * 0.05, H * 0.66 - 8, W * 0.9, 14)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()


def fondo_golf(ctx, t, hoyo: bool = True):
    fondo_cielo_campo(ctx, t, pasto=(0.45, 0.78, 0.40), horizonte=0.58)
    if hoyo:          # si se señala un objeto va ahí mismo: el palo de la bandera lo atravesaba (22 dic)
        hoyo_golf(ctx, t)


def hoyo_golf(ctx, t):
    ctx.save()
    ctx.translate(W * 0.68, H * 0.72)
    ctx.scale(1, 0.3)
    ctx.arc(0, 0, 260, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgb(0.55, 0.88, 0.48)
    ctx.fill()
    ctx.save()
    ctx.translate(W * 0.68, H * 0.72)
    ctx.scale(1, 0.35)
    ctx.arc(0, 0, 34, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgb(*TINTA)
    ctx.fill()
    miembro(ctx, W * 0.68, H * 0.72, W * 0.68, H * 0.5, 10, (0.95, 0.95, 0.95), 4)
    ctx.new_path()
    ctx.move_to(W * 0.68, H * 0.5)
    ctx.line_to(W * 0.68 + 120 + math.sin(t * 4) * 12, H * 0.53)
    ctx.line_to(W * 0.68, H * 0.56)
    ctx.close_path()
    relleno(ctx, (0.95, 0.25, 0.25), 5)


def tablero(ctx, x, y, w):
    """Tablero, aro y red de básquet vistos de frente."""
    miembro(ctx, x, y, x, H * 0.62, 20, (0.45, 0.47, 0.52), 4)
    ctx.new_path()
    rect_r(ctx, x - w / 2, y - w * 0.36, w, w * 0.68, 10)
    relleno(ctx, (0.97, 0.97, 0.98), 6)
    ctx.rectangle(x - w * 0.16, y - w * 0.12, w * 0.32, w * 0.26)
    ctx.set_source_rgb(0.85, 0.25, 0.2)
    ctx.set_line_width(6)
    ctx.stroke()
    for k in range(5):   # red
        ctx.move_to(x + (k - 2) * w * 0.085, y + w * 0.18)
        ctx.line_to(x + (k - 2) * w * 0.055, y + w * 0.46)
    ctx.set_source_rgb(1, 1, 1)
    ctx.set_line_width(5)
    ctx.stroke()
    miembro(ctx, x - w * 0.18, y + w * 0.18, x + w * 0.18, y + w * 0.18, 11, (0.95, 0.42, 0.12), 4)


def red_voleibol(ctx):
    """La red de lado a lado, detrás de los jugadores (antes era un poste solo en medio de la cancha)."""
    y0, y1 = H * 0.5, H * 0.585
    for x in (W * 0.04, W * 0.96):
        miembro(ctx, x, H * 0.66, x, y0 - 14, 18, (0.5, 0.5, 0.55), 4)
    for k in range(0, 27):
        x = W * 0.04 + k * W * 0.92 / 26
        ctx.move_to(x, y0)
        ctx.line_to(x, y1)
    for k in range(5):
        ctx.move_to(W * 0.04, y0 + (y1 - y0) * k / 4)
        ctx.line_to(W * 0.96, y0 + (y1 - y0) * k / 4)
    ctx.set_source_rgba(0.25, 0.25, 0.32, 0.55)
    ctx.set_line_width(3)
    ctx.stroke()
    miembro(ctx, W * 0.04, y0, W * 0.96, y0, 16, (1, 1, 1), 4)


def fondo_gimnasio(ctx, t, deporte: str = "voleibol"):
    gradiente_v(ctx, 0, 0, W, H * 0.6, (0.88, 0.84, 0.76), (0.80, 0.75, 0.66))
    for k in range(4):
        ctx.new_path()
        rect_r(ctx, 60 + k * 260, 520, 200, 190, 10)      # más abajo que los dos renglones del subtítulo (28 dic)
        relleno(ctx, (0.68, 0.84, 0.96), 5)
    gradiente_v(ctx, 0, H * 0.6, W, H * 0.4, (0.86, 0.66, 0.40), (0.78, 0.58, 0.34))
    for k in range(0, W, 120):
        ctx.move_to(k, H * 0.6)
        ctx.line_to(k - 80, H)
        ctx.set_source_rgba(0.6, 0.42, 0.22, 0.4)
        ctx.set_line_width(3)
        ctx.stroke()
    if deporte == "basquet":
        tablero(ctx, W * 0.84, H * 0.51, 250)
    elif deporte == "voleibol":
        red_voleibol(ctx)


def fondo_playa(ctx, t, con_red: bool = False):
    """Voleibol de playa: arena, mar y, si se pide, la red."""
    gradiente_v(ctx, 0, 0, W, H * 0.46, (0.42, 0.74, 0.96), (0.80, 0.93, 0.99))
    circulo(ctx, W * 0.17, H * 0.27, 78, (1.0, 0.86, 0.35), 6)
    gradiente_v(ctx, 0, H * 0.46, W, H * 0.13, (0.16, 0.60, 0.82), (0.28, 0.76, 0.88))
    for k in range(3):      # olas
        y = H * (0.485 + 0.032 * k)
        for j in range(-1, 6):
            x = j * 240 + (t * 30 * (1 if k % 2 else -1) + k * 90) % 240
            ctx.move_to(x - 55, y)
            ctx.curve_to(x - 25, y - 13, x + 25, y + 13, x + 55, y)
            ctx.set_source_rgba(1, 1, 1, 0.7)
            ctx.set_line_width(6)
            ctx.stroke()
    ctx.new_path()
    ctx.move_to(-20, H * 0.585)
    ctx.curve_to(W * 0.3, H * 0.572, W * 0.7, H * 0.598, W + 20, H * 0.582)
    ctx.line_to(W + 20, H + 20)
    ctx.line_to(-20, H + 20)
    ctx.close_path()
    relleno(ctx, (0.96, 0.84, 0.58), 6)
    r = random.Random(5)
    for _ in range(70):     # granitos y huellas
        ctx.arc(r.uniform(0, W), r.uniform(H * 0.62, H), r.uniform(3, 7), 0, 2 * math.pi)
        ctx.set_source_rgba(0.78, 0.62, 0.36, 0.55)
        ctx.fill()
    if con_red:
        red_voleibol(ctx)


def area_penal(ctx, punto: bool = True, resalta: bool = False):
    """Las rayas frente a la portería: área chica, punto penal, área grande y la media luna. Sin ellas, el Short que
    explica la media luna nunca la enseñó (revisión del 29 dic). `resalta`: la media luna en amarillo."""
    def raya(color=(1, 1, 1, 0.85), ancho=9):
        ctx.set_source_rgba(*color)
        ctx.set_line_width(ancho)
        ctx.stroke()

    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.new_path()
    ctx.move_to(-40, H * 0.665)            # línea de meta
    ctx.line_to(W + 40, H * 0.665)
    raya()
    ctx.move_to(W * 0.05, H * 0.665)       # área chica
    ctx.line_to(-W * 0.03, H * 0.715)
    ctx.line_to(W * 1.03, H * 0.715)
    ctx.line_to(W * 0.95, H * 0.665)
    raya()
    ctx.move_to(-40, H * 0.85)             # frente del área grande
    ctx.line_to(W + 40, H * 0.85)
    raya(ancho=11)
    ctx.save()                             # la media luna: solo lo que sale del área
    ctx.rectangle(-40, H * 0.85, W + 80, H * 0.2)
    ctx.clip()
    ctx.new_path()
    ctx.save()
    ctx.translate(W * 0.5, H * 0.79)
    ctx.scale(1, 0.42)
    ctx.arc(0, 0, W * 0.37, 0, 2 * math.pi)
    ctx.restore()
    raya((1.0, 0.85, 0.15, 1.0) if resalta else (1, 1, 1, 0.85), 18 if resalta else 11)
    ctx.restore()
    if punto:
        ctx.new_path()
        ctx.save()
        ctx.translate(W * 0.5, H * 0.79)
        ctx.scale(1, 0.45)
        ctx.arc(0, 0, 25, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()
    ctx.new_path()
    ctx.restore()


def foso(ctx, x: float, t: float, s: float = 1.0):
    """La ría de los tres mil metros con obstáculos: la valla fija y el foso con agua detrás (29 dic)."""
    y = H * 0.80
    lejos, cerca = (x + 150 * s, y - 130 * s), (x, y + 130 * s)      # dónde apoya la valla, atravesada en los carriles
    ctx.new_path()                         # el agua, en perspectiva
    for px, py in ((lejos[0] + 20 * s, lejos[1]), (lejos[0] + 330 * s, lejos[1]), (cerca[0] + 380 * s, cerca[1]), (cerca[0] + 30 * s, cerca[1])):
        ctx.line_to(px, py)
    ctx.close_path()
    relleno(ctx, (0.30, 0.66, 0.92), 7)
    for k in range(4):                     # brillos que se mueven
        yy = y + (-85 + 55 * k) * s
        xx = x + (215 - 32 * k + 18 * math.sin(t * 2.2 + k)) * s
        miembro(ctx, xx, yy, xx + 110 * s, yy, 7, (0.80, 0.93, 1.0), 0)
    for px, py in (lejos, cerca):          # patas de la valla
        miembro(ctx, px, py, px, py - 90 * s, 22 * s, (0.95, 0.95, 0.95), 5)
    alto, viga = 125 * s, 58 * s
    for k in range(5):                     # la viga, a franjas rojas y blancas
        p, q = ((lejos[0] + (cerca[0] - lejos[0]) * v, lejos[1] + (cerca[1] - lejos[1]) * v) for v in (k / 5, (k + 1) / 5))
        ctx.new_path()
        for px, py in ((p[0], p[1] - alto), (q[0], q[1] - alto), (q[0], q[1] - alto + viga), (p[0], p[1] - alto + viga)):
            ctx.line_to(px, py)
        ctx.close_path()
        relleno(ctx, (0.98, 0.98, 0.98) if k % 2 else (0.88, 0.20, 0.20), 6)


def porteria(ctx, con_red: bool = True):
    """La portería de fútbol, de frente y detrás de los jugadores."""
    x0, x1, y0, y1 = W * 0.14, W * 0.86, H * 0.455, H * 0.665
    if con_red:
        for k in range(25):
            x = x0 + (x1 - x0) * k / 24
            ctx.move_to(x, y0)
            ctx.line_to(x, y1 - 10)
        for k in range(1, 12):
            y = y0 + (y1 - y0) * k / 12
            ctx.move_to(x0, y)
            ctx.line_to(x1, y)
        ctx.set_source_rgba(1, 1, 1, 0.6)
        ctx.set_line_width(3)
        ctx.stroke()
    for a, b in (((x0, y1), (x0, y0)), ((x1, y1), (x1, y0)), ((x0, y0), (x1, y0))):
        miembro(ctx, *a, *b, 22, (0.98, 0.98, 0.98), 5)


def fondo_alberca(ctx, t):
    gradiente_v(ctx, 0, 0, W, H * 0.45, (0.85, 0.92, 0.98), (0.75, 0.85, 0.95))
    gradiente_v(ctx, 0, H * 0.45, W, H * 0.55, (0.20, 0.62, 0.90), (0.10, 0.45, 0.78))
    for k in range(1, 5):
        y = H * 0.45 + k * H * 0.11
        for j in range(0, W, 50):
            ctx.arc(j + (k % 2) * 25, y, 12, 0, 2 * math.pi)
            ctx.set_source_rgb(*((0.95, 0.3, 0.3) if (j // 50) % 2 else (1, 1, 1)))
            ctx.fill()
    for k in range(10):   # ondas
        x = (k * 140 + t * 60) % (W + 100) - 50
        y = H * 0.5 + (k * 97) % int(H * 0.45)
        ctx.move_to(x - 40, y)
        ctx.curve_to(x - 20, y - 12, x + 20, y + 12, x + 40, y)
        ctx.set_source_rgba(1, 1, 1, 0.5)
        ctx.set_line_width(5)
        ctx.stroke()


def fondo_carril(ctx, t):
    """Un carril visto desde arriba: la pared, la línea negra del fondo que termina en T y las corcheras."""
    pared = H * 0.47
    gradiente_v(ctx, 0, 0, W, pared, (0.90, 0.92, 0.94), (0.80, 0.84, 0.88))   # orilla de losetas
    for k in range(0, W, 135):
        ctx.move_to(k, 0)
        ctx.line_to(k, pared)
    for k in range(0, int(pared), 135):
        ctx.move_to(0, k)
        ctx.line_to(W, k)
    ctx.set_source_rgba(0.6, 0.66, 0.72, 0.5)
    ctx.set_line_width(4)
    ctx.stroke()
    gradiente_v(ctx, 0, pared, W, H - pared, (0.45, 0.82, 0.96), (0.25, 0.66, 0.90))
    ctx.rectangle(0, pared - 12, W, 24)
    ctx.set_source_rgb(*TINTA)
    ctx.fill()
    ctx.set_source_rgb(0.08, 0.10, 0.20)   # la T: la línea del carril y su travesaño antes de la pared
    ctx.rectangle(W * 0.5 - 34, H * 0.56, 68, H)
    ctx.rectangle(W * 0.5 - 170, H * 0.56, 340, 62)
    ctx.fill()
    for x in (W * 0.1, W * 0.9):   # corcheras
        for j in range(int(pared) + 40, H, 50):
            circulo(ctx, x, j, 17, (0.95, 0.3, 0.3) if (j // 50) % 2 else (1, 1, 1), 3)
    for k in range(9):   # luz en el agua
        x, y = W * (0.18 + 0.08 * k), pared + 70 + (k * 211) % int(H - pared - 120)
        ctx.move_to(x - 45, y)
        ctx.curve_to(x - 20, y - 14 + math.sin(t * 2 + k) * 8, x + 20, y + 14, x + 45, y)
        ctx.set_source_rgba(1, 1, 1, 0.45)
        ctx.set_line_width(6)
        ctx.stroke()


def banderitas(ctx, x0, x1, y, alto, t, n=11):
    """La cuerda de banderines que cruza la alberca a cinco metros de la pared y avisa a quien nada de espalda."""
    def cuerda(u):
        return y + alto * 0.55 * 4 * u * (1 - u)
    ctx.new_path()
    ctx.move_to(x0, y)
    for k in range(1, 41):
        ctx.line_to(x0 + (x1 - x0) * k / 40, cuerda(k / 40))
    ctx.set_source_rgb(*TINTA)
    ctx.set_line_width(max(4, alto * 0.07))
    ctx.stroke()
    ancho = (x1 - x0) / n
    for k in range(n):
        u = (k + 0.5) / n
        cx, cy, mece = x0 + (x1 - x0) * u, cuerda(u), math.sin(t * 3 + k * 0.7) * ancho * 0.12
        ctx.new_path()
        ctx.move_to(cx - ancho * 0.38, cy)
        ctx.line_to(cx + ancho * 0.38, cy)
        ctx.line_to(cx + mece, cy + alto)
        ctx.close_path()
        relleno(ctx, ((0.93, 0.26, 0.28), (1.0, 0.80, 0.20), (0.20, 0.45, 0.88))[k % 3], max(3, alto * 0.05))


def nadador_arriba(ctx, persona, x, y, s, t, espalda: bool = False):
    """Nadador visto desde arriba, hacia la pared: brazos que alternan, patada y gorro. De `espalda` se le ve la cara."""
    for lado in (-1, 1):
        patea = math.sin(t * 12 + (0 if lado > 0 else math.pi)) * 0.25 * s
        miembro(ctx, x + lado * 0.32 * s, y + 2.0 * s, x + lado * 0.4 * s, y + 3.9 * s + patea, 0.42 * s, persona.piel)
        a = math.sin(t * 5 + (0 if lado > 0 else math.pi))      # 1 = brazo estirado al frente, -1 = atrás
        miembro2(ctx, (x + lado * 0.6 * s, y + 0.2 * s), (x + lado * 1.15 * s, y - 0.5 * a * s),
                 (x + lado * 0.8 * s, y - 1.7 * a * s), 0.36 * s, persona.piel)
        circulo(ctx, x + lado * 0.45 * s, y + 4.4 * s, 0.28 * s, (1, 1, 1), 0)
    ctx.new_path()
    rect_r(ctx, x - 0.75 * s, y - 0.1 * s, 1.5 * s, 2.3 * s, 0.6 * s)
    relleno(ctx, persona.camiseta)
    if espalda:                               # boca arriba: la cara al techo y el gorro hacia la pared
        circulo(ctx, x, y - 0.65 * s, 0.78 * s, persona.piel)
        ctx.new_path()
        ctx.arc(x, y - 0.75 * s, 0.76 * s, math.pi, 2 * math.pi)
        ctx.close_path()
        relleno(ctx, (0.95, 0.25, 0.3), 5)
        persona._cara(ctx, x, y - 0.5 * s, 0.72 * s, t, "o")
        return
    circulo(ctx, x, y - 0.65 * s, 0.72 * s, (0.95, 0.25, 0.3))
    ctx.move_to(x, y - 1.3 * s)
    ctx.line_to(x, y - 0.05 * s)
    ctx.set_source_rgba(1, 1, 1, 0.7)
    ctx.set_line_width(0.12 * s)
    ctx.stroke()


def nadador(ctx, persona, x, y, s, t, con_goggles: bool = False, pecho: bool = False,
            espalda: bool = False):
    """Nadador de lado: cuerpo en el agua, brazo que da la vuelta (o de `pecho`, que sube y se estira; o de `espalda`,
    con la cara hacia el techo) y gorro. Una
    persona real va con su pelo y sin playera."""
    real = getattr(persona, "ficha", None) or persona.uniforme
    if pecho:
        ciclo = math.sin(t * 3.4)
        y -= max(0.0, ciclo) * 0.45 * s                   # sale a respirar
        adelante = max(0.0, -ciclo)
        for d in (0.0, 0.28):
            miembro(ctx, x + 0.5 * s, y + (0.1 + d) * s, x + (1.5 + 1.1 * adelante) * s, y + (0.65 - 0.35 * adelante + d) * s,
                    0.32 * s, persona.piel)
    ctx.new_path()
    rect_r(ctx, x - 2.6 * s, y - 0.35 * s, 3.4 * s, 0.7 * s, 0.35 * s)
    relleno(ctx, persona.piel if real else persona.camiseta)
    if real:                                              # el traje de baño
        ctx.new_path()
        rect_r(ctx, x - 1.75 * s, y - 0.37 * s, 0.75 * s, 0.74 * s, 0.1 * s)
        relleno(ctx, persona.pantalon, 5)
    if not pecho:
        a = t * 6
        hom = (x + 0.6 * s, y - 0.1 * s)
        mano = (hom[0] + math.cos(a) * 1.6 * s, hom[1] + math.sin(a) * 1.3 * s)
        miembro(ctx, hom[0], hom[1], mano[0], mano[1], 0.34 * s, persona.piel)
    cx, cy, r = x + 1.35 * s, y - (0.4 if pecho else 0.2) * s, (0.9 if getattr(persona, "ficha", None) else 0.75) * s
    if espalda:            # acostado: la coronilla va hacia donde nada y la cara hacia arriba
        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(math.radians(62))
        ctx.translate(-cx, -cy)
    if getattr(persona, "ficha", None):
        persona._pelo_atras(ctx, cx, cy, r)
        persona._craneo(ctx, cx, cy, r)
        persona._cara(ctx, cx + 0.12 * s, cy, r, t, "o")
        persona._pelo_frente(ctx, cx, cy, r)
    else:
        circulo(ctx, cx, cy, r, persona.piel)
        ctx.new_path()
        ctx.arc(cx, cy, 0.8 * s, math.pi, 2 * math.pi)
        ctx.close_path()
        relleno(ctx, (0.95, 0.25, 0.3), 5)
        persona._cara(ctx, cx + (0 if espalda else 0.15 * s), cy + (0.18 if espalda else 0.1) * s, r, t, "o")
    if espalda:
        ctx.restore()
    if getattr(persona, "protagonista", False):
        _anota((cx - r, cy - r, cx + r, cy + r), "protagonista", persona.rasgos())
    if con_goggles:
        goggles(ctx, x + 1.5 * s, cy + 0.08 * s, 0.5 * s)
    for k in range(3):   # espuma
        circulo(ctx, x - 2.6 * s - k * 0.5 * s, y + math.sin(t * 9 + k) * 0.2 * s, 0.25 * s, (1, 1, 1), 0)


def _bandera_chica(pais: str, w: int) -> Image.Image:
    """La bandera sola, sin asta, para el marcador."""
    img = Image.open(DIR_BANDERAS / f"{pais}.png").convert("RGB")
    k = min(w / img.width, w * 0.72 / img.height)
    return img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS)


def marcador(img: Image.Image, local: str, visita: str, gl: str, gv: str, t: float, cy: float):
    d = ImageDraw.Draw(img)
    k = pop(t, 0.2, 0.4)
    if k <= 0.01:
        return
    w, h = int(820 * k), int(300 * k)
    x0, y0 = W // 2 - w // 2, int(cy - h // 2)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=int(36 * k), fill=(28, 26, 46), outline=(255, 205, 40),
                        width=max(2, int(10 * k)))
    if k >= 0.99:
        _anota((x0, y0, x0 + w, y0 + h), "marcador", f"{local} {gl}-{gv} {visita}")
    texto_con_borde(img, f"{gl} - {gv}", W / 2, cy + 20 * k, 150, (255, 205, 40), grosor=6, escala=k)
    for nombre, lado in ((local, -1), (visita, 1)):
        if nombre.upper() in BANDERAS:     # un país va con su bandera, no con la sigla (regla de SM; 21 dic)
            b = _bandera_chica(nombre.upper(), max(8, int(190 * k)))
            img.paste(b, (int(W / 2 + lado * 275 * k - b.width / 2), int(cy + 10 * k - b.height / 2)))
        else:
            texto_con_borde(img, nombre, W / 2 + lado * 250 * k, cy - 95 * k, 60, (255, 255, 255), grosor=4, escala=k)


# ---------------------------------------------------------------- escenas

OBJETO_DEPORTE = {"beisbol": "pelota_beisbol", "hockey": "disco", "ciclismo": "camiseta_amarilla",
                  "voleibol": "balon_voleibol", "basquet": "balon_basquet", "americano": "balon_americano",
                  "general": "medalla",
                  "tenis": "pelota_tenis", "golf": "pelota_golf", "atletismo": "cronometro", "natacion": "medalla"}
LUGAR_DEPORTE = {"beisbol": "diamante", "hockey": "hielo", "ciclismo": "carretera", "atletismo": "pista",
                 "tenis": "tenis", "golf": "golf", "voleibol": "gimnasio", "basquet": "gimnasio",
                 "natacion": "alberca", "general": "pista"}
UNIDADES = {"g": "GRAMOS", "kg": "KILOS", "min": "MINUTOS", "s": "SEGUNDOS", "h": "HORAS", "km": "KILÓMETROS",
            "m": "METROS", "%": "%", "cm": "CENTÍMETROS"}


def _plan(sc: dict, idx: int, deporte: str = "futbol") -> dict:
    """El `dibujo` de la escena; si el guion no lo trae, se arma uno con lo que dice `visual`."""
    if sc.get("dibujo"):
        return dict(sc["dibujo"])
    v = sc.get("visual") or {}
    tipo = v.get("tipo")
    base = LUGAR_DEPORTE.get(deporte, "estadio")
    if tipo == "pregunta":
        return {"lugar": "pregunta", "accion": "pensar", "objeto": OBJETO_DEPORTE.get(deporte, "balon")}
    if tipo == "cierre":   # cada deporte festeja en su lugar (antes todos en el estadio de fútbol)
        return {"lugar": base, "accion": "festejar", "grupo": 3}
    if tipo == "numero":
        val = str(v.get("valor", ""))
        if re.fullmatch(r"[A-Z]{3}", val):          # un país: su bandera, no la sigla
            return {"lugar": "bandera", "pais": val}
        u = str(v.get("unidad") or "")
        return {"lugar": base, "accion": "senalar", "cifra": {"valor": val, "etiqueta": UNIDADES.get(u, u) or ("AÑO" if re.fullmatch(r"(1[89]|20)\d\d", val) else "")}}
    if tipo == "marcador":
        return {"lugar": "estadio" if base == "estadio" else base, "accion": "festejar", "grupo": 2,
                "marcador": [v.get("local", ""), v.get("visitante", ""), str(v.get("goles_local", "")),
                             str(v.get("goles_visitante", ""))]}
    if tipo == "linea_tiempo":
        an = [str(x) for x in (v.get("anios") or [])]
        return {"lugar": base, "accion": "senalar", "cifra": {"valor": an[-1] if an else "", "etiqueta": "AÑO"}}
    if tipo == "comparacion":
        its = v.get("items") or []
        return {"lugar": "comparacion", "items": its, "unidad": UNIDADES.get(v.get("unidad") or "", v.get("unidad") or "")}
    if tipo == "icono":
        obj = OBJETO_DEPORTE.get(deporte, "balon") if v.get("objeto") in (None, "balon") else v["objeto"]
        return {"lugar": base, "accion": "presentar", "objeto": obj}
    return {"lugar": base, "accion": "presentar", "objeto": OBJETO_DEPORTE.get(deporte, "balon")}


EN = {"PUNTADAS": "STITCHES", "GRAMOS": "GRAMS", "DÍAS": "DAYS", "MINUTOS": "MINUTES", "PERSONA": "PERSON",
      "AÑO": "YEAR", "MUNDIAL": "WORLD CUP", "GAJOS": "PANELS", "KILÓMETROS": "KILOMETERS", "HORAS": "HOURS",
      "SEGUNDOS": "SECONDS", "METROS": "METERS", "KILOS": "KILOS", "PUNTOS": "POINTS", "GOLES": "GOALS",
      "PERSONAS": "PEOPLE", "RIVALES": "OPPONENTS", "PIES": "FEET", "AÑOS": "YEARS", "VECES": "TIMES", "HOYOS": "HOLES", "CENTÍMETROS": "CENTIMETERS",
      "JUGADORES": "PLAYERS", "CORREDORES": "RUNNERS", "MESES": "MONTHS", "DELANTEROS": "FORWARDS",
      "NÚMERO": "NUMBER", "ABRIL": "APRIL", "SEGUNDO": "SECOND", "HOY": "TODAY", "ANTES": "BEFORE", "SET PERDIDO": "SET LOST"}


def _etq(texto: str, idioma: str, en: str | None = None) -> str:
    if idioma != "en" or not texto:
        return texto
    return en or EN.get(texto.upper(), texto)


def semillas(slug: str, idx: int) -> tuple[int, int]:
    """(semilla de la escena, semilla del protagonista). La escena cambia a los demás personajes; el protagonista es
    el mismo en todo el Short (regla de SM: «el mismo protagonista de principio a fin»)."""
    base = sum(map(ord, slug or "x"))
    return base + idx * 7, base


def _lanza(ctx, p, plan: dict, piso: float, t: float) -> None:
    """El protagonista lanza: carga el brazo, suelta y el objeto cruza el cuadro. Un pitcher salía bateando y un pase,
    pateado (revisión del 25 dic)."""
    ciclo = (t % 2.4) / 2.4
    suelta = 0.42                      # en qué parte del ciclo sale de la mano
    tiro = ease(min(1.0, max(0.0, (ciclo - 0.28) / 0.2)))
    pose = {"brazos": "lanza", "tiro": tiro, "mira": 1, "boca": "abierta" if ciclo > suelta else "sonrisa"}
    p.dibujar(ctx, W * 0.3, piso, 125, t, pose)
    obj = plan.get("objeto") or {"beisbol": "pelota_beisbol", "americano": "balon_americano",
                                 "atletismo": "jabalina"}.get(plan.get("_deporte"), "balon")
    tam = {"pelota_beisbol": 40, "jabalina": 125}.get(obj, 72)
    x, y, sube = p.manos[1][0], p.manos[1][1], -0.42
    if ciclo > suelta:                 # en el aire: sube y baja, y sale por la derecha
        k = (ciclo - suelta) / (1 - suelta)
        alto = 200 if obj == "pelota_beisbol" else 520
        x, y = x + k * W * 0.6, y - alto * 4 * k * (1 - k) * 0.55
        sube = -0.55 + 1.1 * k
    if obj == "jabalina":
        _anota((x - tam, y - tam, x + tam, y + tam), "objeto", obj)
        jabalina(ctx, x, y, tam, sube)
        if ciclo <= suelta:            # la lleva junto a la cabeza: pasa por detrás de él
            p.dibujar(ctx, W * 0.3, piso, 125, t, pose)
    else:
        objeto(ctx, obj, x, y, tam, t * (3 if ciclo > suelta else 0.2))


def _arbitro(ctx, semilla: int, piso: float, t: float) -> None:
    """El árbitro con un brazo en alto, el mismo en todo el Short: dos guiones explicaban ese brazo y no salía nadie."""
    p = Persona(semilla + 70, (0.16, 0.17, 0.22), "", pelo="corto", nina=False)
    p.dibujar(ctx, W * 0.72, piso, 112, t, {"brazos": "alto", "mira": -1})
    my = p.cabeza[1] + p.cabeza[2] + 95
    miembro(ctx, W * 0.72 - 14, my, W * 0.72 + 14, my, 24, (0.99, 0.84, 0.16), 4)      # el silbato, colgado al pecho


def _clava(ctx, p, piso: float, t: float) -> None:
    """La clavada: corre, salta hasta el aro y el balón baja por la red. El Short de cuando estuvo prohibido clavar no
    enseñaba ninguna (1 ene)."""
    ciclo = (t % 2.6) / 2.6
    aro_x, aro_y = W * 0.84, H * 0.51 + 250 * 0.18
    llega = ease(min(1.0, ciclo / 0.42))
    x = W * 0.22 + (aro_x - 1.75 * 112 - W * 0.22) * llega
    salto = max(0.0, math.sin(min(1.0, max(0.0, (ciclo - 0.16) / 0.66)) * math.pi)) ** 0.7
    p.dibujar(ctx, x, piso, 112, t, {"brazos": "clava", "salto": salto * 1.45, "mira": 1, "boca": "abierta",
                                     **({"paso": t * 11} if salto < 0.05 and ciclo < 0.42 else {})})
    if ciclo < 0.50:                   # en la mano, hasta que llega al aro
        bx, by = p.manos[1][0] + 18, p.manos[1][1] - 46
    else:                              # baja por la red y rebota en el piso
        k = (ciclo - 0.50) / 0.50
        bx, by = aro_x, aro_y + 30 + (piso - 60 - aro_y) * min(1.0, (k * 1.5) ** 2) - (max(0.0, k - 0.67) * 330)
    objeto(ctx, "balon_basquet", bx, by, 52, t * 2)
    miembro(ctx, aro_x - 45, aro_y, aro_x + 45, aro_y, 11, (0.95, 0.42, 0.12), 4)      # el aro, por delante del balón


def _bateo(ctx, p, plan: dict, piso: float, t: float) -> None:
    """El protagonista batea; con `objeto` no vuela otra pelota encima de él."""
    ciclo = (t % 2.4) / 2.4
    giro = -0.95 + 1.35 * ease(max(0, (ciclo - 0.45) * 4)) if ciclo > 0.45 else -0.95   # al hombro: cruzado tapaba el número
    chico = bool((plan.get("cifra") or {}).get("valor"))      # la palabra larga le caía en el pelo (28 dic)
    p.dibujar(ctx, W * (0.31 if chico else 0.36), piso, 120 if chico else 130, t, {"brazos": "sostiene", "mira": 1, "boca": "abierta" if ciclo > 0.5 else "sonrisa"})
    mx, my = p.manos[1]
    bx, by = mx + math.cos(giro) * 330, my + math.sin(giro) * 330
    miembro(ctx, mx, my, bx, by, 34, (0.78, 0.55, 0.30), 6)   # el bate
    if plan.get("objeto"):
        pass      # con un objeto en la escena no vuela otra pelota encima de él
    elif ciclo < 0.55:
        k = ciclo / 0.55
        pelota_beisbol(ctx, W * 1.05 - k * W * 0.5, piso - 420 + k * 60, 34, t * 6)
    else:
        k = (ciclo - 0.55) / 0.45
        pelota_beisbol(ctx, W * 0.6 + k * W * 0.6, piso - 380 - k * 700, 34, t * 6)
    if plan.get("objeto"):
        objeto(ctx, plan["objeto"], W * 0.72, H * 0.47, 120, t)


# donde la gente va vestida de su deporte (en la fábrica y la sala van de civil; el nadador ya trae lo suyo). En el taller
# también: el protagonista llevaba pantalón largo en todo el Short y short frente al pizarrón (revisión del 29 dic)
CON_ROPA = ("estadio", "pregunta", "gimnasio", "golf", "pista", "bandera", "taller", "hielo")


DE_EQUIPO = ("estadio", "diamante", "hielo", "gimnasio", "lodo", "playa")      # donde quienes festejan juntos son compañeros


def _lugar_festejo(i: int, n: int) -> float:
    return W * (0.5 + (i - (n - 1) / 2) * (0.36 if n == 2 else 0.29))


def _tam_festejo(p: Persona, n: int) -> float:
    """El tamaño con el que los brazos en alto no llegan a los del vecino: las manos quedaban encima de su cabeza
    (revisión del 29 dic). La mano llega a 0.72 de la complexión más 0.93 y mide 0.24."""
    paso = W * (0.36 if n == 2 else 0.29)
    return min(110 if n == 2 else 94, (paso / 2 - 4) / (0.72 * p.ancho + 1.17), (W / 2 - paso * (n - 1) / 2) / (0.72 * p.ancho + 1.17))


def _maroma(ctx, p: Persona, piso: float, t: float) -> None:
    """La voltereta con la que se festejaba un gol: salta girando hacia atrás, cae y levanta los brazos (29 dic)."""
    ciclo = (t % 2.0) / 2.0
    k = min(1.0, max(0.0, (ciclo - 0.12) / 0.5))
    s, x = 105, W * 0.5
    centro = piso - 2.4 * s - 330 * 4 * k * (1 - k)
    ctx.save()
    ctx.translate(x, centro)
    ctx.rotate(-2 * math.pi * ease(k))
    ctx.translate(-x, -(piso - 2.4 * s))
    p.dibujar(ctx, x, piso, s, t, {"brazos": "arriba" if k in (0.0, 1.0) else "sostiene", "boca": "abierta"})
    ctx.restore()


def _chilena(ctx, p: Persona, plan: dict, piso: float, t: float) -> None:
    """La patada de espaldas en el aire: salta, se acuesta hacia atrás y le pega al balón por encima de su cabeza (30 dic)."""
    ciclo = (t % 2.4) / 2.4
    k = min(1.0, max(0.0, (ciclo - 0.10) / 0.62))
    s, x = 112, W * 0.56
    alto = 4 * k * (1 - k)
    cadera, giro = piso - 2.0 * s, -math.radians(105) * ease(min(1.0, alto * 1.25))
    ctx.save()
    ctx.translate(x, cadera - 90 * alto)
    ctx.rotate(giro)
    ctx.translate(-x, -cadera)
    p.dibujar(ctx, x, piso, s, t, {"brazos": "sostiene" if alto < 0.2 else "abajo", "boca": "abierta", "patada": ease(min(1.0, k * 2)) if k < 1 else 0})
    ctx.restore()
    golpe = 0.41                                          # el pie está arriba: de ahí el balón sale hacia atrás
    pie = (x + 60, cadera - 90 - 1.9 * s - 62)
    if ciclo < golpe:
        u = ciclo / golpe
        bx, by = W * 0.98 + (pie[0] - W * 0.98) * u, pie[1] + 120 * (1 - u) - 160 * 4 * u * (1 - u) * 0.5
    else:
        u = (ciclo - golpe) / (1 - golpe)
        bx, by = pie[0] - W * 1.15 * u, pie[1] + 90 * u
    objeto(ctx, plan.get("objeto", "balon"), bx, by, 58, t * 8)


def _panenka(ctx, gente: list, plan: dict, piso: float, t: float) -> None:
    """El penal picado al centro: el portero se lanza a un lado y el balón entra despacio por donde estaba (30 dic)."""
    ciclo = (t % 3.0) / 3.0
    vuela = min(1.0, max(0.0, (ciclo - 0.30) / 0.55))
    suelo, s = H * 0.675, 58
    tira = ease(min(1.0, max(0.0, (ciclo - 0.30) / 0.28)))
    gx, gy = W * (0.60 + 0.13 * tira), suelo - 2.0 * s
    portero = gente[1]
    if not plan.get("rival"):
        portero.uniforme, portero.numero = {}, ""
        portero.camiseta, portero.pantalon = CAMISETAS["amarillo"], (0.12, 0.14, 0.25)
    ctx.save()
    ctx.translate(gx, gy + 34 * tira)
    ctx.rotate(math.radians(80) * tira)
    ctx.translate(-gx, -gy)
    portero.dibujar(ctx, gx, suelo, s, t, {"brazos": "arriba" if tira > 0.05 else "abajo", "boca": "o"})
    ctx.restore()
    x0, y0, x1, y1 = W * 0.45, piso - 60, W * 0.56, H * 0.60
    balon = (x0 + (x1 - x0) * vuela, y0 + (y1 - y0) * vuela - 300 * 4 * vuela * (1 - vuela), 66 - 30 * vuela)
    if vuela > 0.5:                                       # ya va lejos: detrás de quien cobra
        objeto(ctx, plan.get("objeto", "balon"), *balon, t * 3)
    gente[0].dibujar(ctx, W * 0.24, piso, 122, t, {"patada": 0.75 * ease(min(1.0, max(0.0, (ciclo - 0.12) / 0.2))), "mira": 1,
                                                 "brazos": "abajo", "boca": "sonrisa"})
    if vuela <= 0.5:
        objeto(ctx, plan.get("objeto", "balon"), *balon, t * 3)


def _cuauhtemina(ctx, gente: list, plan: dict, piso: float, t: float) -> None:
    """Con el balón entre los dos pies, salta en medio de dos rivales (30 dic)."""
    ciclo = (t % 2.0) / 2.0
    k = min(1.0, max(0.0, (ciclo - 0.2) / 0.6))
    alto = 4 * k * (1 - k)
    for i, x, mira in ((1, 0.17, 1), (3, 0.83, -1)):
        gente[i].dibujar(ctx, W * x, piso - 70, 90, t + i, {"brazos": "abajo", "mira": mira, "boca": "o"})
    s = 112
    ctx.new_path()                                        # su sombra, que se achica al subir
    ctx.save()
    ctx.translate(W * 0.5, piso + 16)
    ctx.scale(1, 0.16)
    ctx.arc(0, 0, 130 - 50 * alto, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(0, 0, 0, 0.22)
    ctx.fill()
    sube = 170 * alto
    gente[0].dibujar(ctx, W * 0.5, piso - sube, s, t, {"brazos": "abajo", "boca": "abierta"})
    objeto(ctx, plan.get("objeto", "balon"), W * 0.5, piso - sube - 34, 46, t * 0.6)


# jugadas con nombre propio: si el Short cuenta una, alguna escena la enseña (calidad2d.JUGADA_SIN_DIBUJO)
JUGADAS = {"chilena": r"\bchilena\b|patada de espaldas", "rabona": r"\brabona\b", "panenka": r"\bpanenka\b",
           "cuauhtemina": r"cuauhtemi(ñ|n)a", "maroma": r"\bmaroma"}


def _festejan(ctx, gente: list, plan: dict, piso: float, t: float) -> None:
    """Dos personas con los brazos arriba, o las que pida `grupo` (antes fuera del estadio siempre eran dos; 25 dic)."""
    n = min(3, max(2, int(plan.get("grupo", 2))))
    for i in range(n):
        x = _lugar_festejo(i, n)
        gente[i].dibujar(ctx, x, piso - (i % 2) * 20 * (n > 2), _tam_festejo(gente[i], n), t + i,
                         {"brazos": "arriba", "salto": abs(math.sin(t * 4 + i)) * 0.4, "boca": "abierta"})


def _juntos(ctx, gente: list, plan: dict, piso: float, t: float) -> None:
    """Dos personas frente a frente, de cuerpo entero: el protagonista y `acompana`, o su rival."""
    for i, mira in ((0, 1), (1, -1)):
        gente[i].dibujar(ctx, W * (0.29 + 0.42 * i), piso, 112, t + i, {"brazos": "abajo", "mira": mira})
    if plan.get("objeto"):
        objeto(ctx, plan["objeto"], W * 0.5, piso - 70, 70, t * 0.5)


def ropa_del_deporte(p: Persona, deporte: str, jugando: bool = False) -> None:
    """La ropa del deporte para quien no lleva uniforme con ficha: todos salían con short y medias de fútbol, también el de
    americano y el nadador (revisión del 28 dic). `jugando`: en americano, con el casco puesto."""
    if deporte == "americano":              # hombreras anchas, pantalón largo claro y, si juega, casco
        p.ancho, p.pantalon_largo, p.pantalon = 1.18, True, (0.93, 0.93, 0.95)
        p.casco = p.camiseta if jugando else None
    elif deporte == "natacion":             # traje de baño, sin zapatos ni medias
        p.pantalon, p.sin_mangas, p.descalzo, p.numero = p.camiseta, True, True, ""
        p.uniforme = {"tipo": "tirantes"} if p.nina else {"tipo": "bano"}
        if not p.nina:
            p.camiseta = p.piel
    elif deporte == "basquet":              # playera sin mangas
        p.uniforme, p.sin_mangas = {"tipo": "tirantes"}, True
    elif deporte == "hockey":               # calzón largo y medias hasta la rodilla: jugaban con las piernas al aire (29 dic)
        p.medias_altas = True
    elif deporte == "golf":                 # pantalón largo
        p.pantalon_largo, p.pantalon = True, (0.80, 0.72, 0.56)


def dibujar_escena(plan: dict, t: float, dur: float, idx: int, semilla: int, idioma: str = "es",
                   prota: int | None = None) -> Image.Image:
    sup = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(sup)
    # cámara: un acercamiento lento (y en escenas pares se aleja) para que nada esté quieto
    k = ease(t / max(dur, 0.1))
    zoom = 1.0 + (0.07 * k if idx % 2 == 0 else 0.07 * (1 - k))
    ctx.translate(W / 2, H * 0.55)
    ctx.scale(zoom, zoom)
    ctx.translate(-W / 2, -H * 0.55)
    lugar = plan.get("lugar", "estadio")
    accion = plan.get("accion", "")
    # con el saco verde en las manos, playera blanca: verde sobre verde no se distinguía (21 dic)
    cam = CAMISETAS.get(plan.get("camiseta", "blanco" if plan.get("objeto") == "saco_verde" else "verde"), CAMISETAS["verde"])
    num = str(plan.get("numero", ""))
    gente = [Persona(semilla + i, cam if i == 0 else list(CAMISETAS.values())[(semilla + i) % 7], num if i == 0 else "")
             for i in range(4)]
    if lugar in ("pista", "alberca"):     # rivales: nadie lleva la playera del protagonista (23 dic)
        otras = [c for c in CAMISETAS.values() if c != cam]
        for i in range(1, 4):
            gente[i].camiseta = otras[(semilla + i) % len(otras)]
    gente[0] = Persona(semilla if prota is None else prota, cam, num, pelo=plan.get("pelo"))
    gente[0].protagonista = not plan.get("_ajenos")
    for i in range(1, 4):   # nadie más se parece al protagonista (misma piel y mismo pelo)
        k = 0
        while gente[i].rasgos() == gente[0].rasgos() or (gente[i].piel, gente[i].pelo) == (gente[0].piel, gente[0].pelo):
            k += 1
            gente[i] = Persona(semilla + i + 100 * k, gente[i].camiseta)
    if plan.get("persona") or plan.get("equipo"):      # personas y uniformes de la vida real (SM, 26 dic)
        from . import reales
        reales.elenco(plan, gente, semilla, semilla if prota is None else prota)
    elif accion == "festejar" and lugar in DE_EQUIPO:    # festejan juntos: son del mismo equipo (30 dic: «vestía igual que
        for p in gente[1:]:                              # su equipo» con uno de naranja entre los de verde)
            p.camiseta = cam
        if plan.get("libero"):                           # el líbero, de otro color que los demás (1 ene: todos iban iguales)
            for p in gente[1:]:
                p.camiseta = CAMISETAS["azul" if cam != CAMISETAS["azul"] else "amarillo"]
    gente[0].manta = bool(plan.get("manta"))
    real = bool(gente[0].uniforme)
    gente[0].descalzo = bool(plan.get("descalzo"))
    if not real and plan.get("_deporte") == "tenis" and plan.get("camiseta") == "blanco":
        for p in gente:      # Wimbledon: todos de blanco, hasta los zapatos (22 dic)
            p.camiseta, p.pantalon, p.zapato = CAMISETAS["blanco"], (0.93, 0.93, 0.95), (0.98, 0.98, 0.98)
    if not real and lugar in CON_ROPA:
        for p in gente:
            if not p.uniforme and not getattr(p, "ficha", None):
                ropa_del_deporte(p, plan.get("_deporte", ""), accion in ("patear", "lanzar"))
    for p in gente[:1]:
        p.pintura_ojos = bool(plan.get("pintura_ojos"))
    piso = H * 0.86
    cifra_y, cifra_x = H * 0.36, W / 2

    def lugar_real() -> bool:
        """Pinta encima del fondo genérico el estadio o lugar que pide `sede`, si es de este `lugar`."""
        from . import sedes
        f = sedes.sedes().get(plan.get("sede") or "")
        if not f or f["lugar"] != lugar:
            return False
        sedes.pintar(ctx, plan["sede"], t, plan.get("noche"))
        return True

    if lugar == "sala_tv":
        fondo_sala(ctx, t)
        tele_antigua(ctx, W * 0.5, H * 0.62, 520, t, plan.get("pantalla", "bn_partido"))
        sofa(ctx, W * 0.5, H * 0.93, 820)
        for i, (x, pose) in enumerate(((W * 0.3, {"brazos": "aplaude", "boca": "abierta", "sentado": True}),
                                       (W * 0.52, {"brazos": "abajo", "sentado": True, "boca": "o"}),
                                       (W * 0.73, {"brazos": "arriba" if math.sin(t * 2) > 0 else "abajo",
                                                    "sentado": True}))):
            Persona(semilla + 10 + i, list(CAMISETAS.values())[i + 2]).dibujar(ctx, x, H * 0.95, 74, t, pose)
        cifra_y = H * 0.33
    elif lugar == "espacio":
        fondo_espacio(ctx, t)
        satelite(ctx, W * 0.5 + math.sin(t * 0.5) * 60, H * 0.5, 360, t)
        cifra_y = H * 0.34
    elif lugar == "taller":
        fondo_taller(ctx, t)
        objeto(ctx, plan.get("objeto", "balon"), W * 0.66, 780, 170 * pop(t, 0.2, 0.5), t * 0.3)   # lo que se estudia
        p = gente[0]
        p.dibujar(ctx, W * 0.28, piso, 135, t, {"brazos": "senala", "mira": 1, "boca": "sonrisa"})
        if plan.get("objeto", "balon") in ("balon", "balon_cafe"):   # el balón viejo de cuero solo va con fútbol
            balon_cafe(ctx, W * 0.78, H * 0.79, 85)
        cifra_y, cifra_x = H * 0.36, W * 0.33
    elif lugar == "pregunta":
        fondo_pregunta(ctx, t)
        gente[0].dibujar(ctx, W * 0.34, piso, 150, t, {"brazos": "pensar", "mira": 1, "boca": "o"})
        rebote = abs(math.sin(t * 3.2)) * 60
        objeto(ctx, plan.get("objeto", "balon"), W * 0.74, H * 0.62 - rebote, 130, t * 2)
    elif lugar == "diamante":
        fondo_diamante(ctx, t)
        lugar_real()
        cifra_x = W * 0.66
        p = gente[0]
        if accion == "lanzar":
            _lanza(ctx, p, plan, piso, t)
        elif accion == "juntos":
            _juntos(ctx, gente, plan, piso, t)
        elif accion in ("presentar", "festejar"):      # antes toda escena del diamante era un bateo (23 dic)
            if accion == "festejar":
                _festejan(ctx, gente, plan, piso, t)
            else:
                p.dibujar(ctx, W * 0.32, piso, 130, t, {"brazos": "sostiene", "mira": 1})
                mx, my = (sum(m[k] for m in p.manos) / 2 for k in (0, 1))
                objeto(ctx, plan.get("objeto") or "pelota_beisbol", mx, my - 50, 85, t)
        else:
            _bateo(ctx, p, plan, piso, t)
    elif lugar == "hielo":
        fondo_hielo(ctx, t)
        if accion == "maquina":
            x = W * 0.25 + (t / max(dur, 0.1)) * W * 0.5
            maquina_hielo(ctx, x, H * 0.86, 95, t, gente[0])
        elif accion == "trabajar":   # varias personas raspando el hielo a mano
            for i in range(3):
                x = W * (0.22 + i * 0.28)
                gente[i].dibujar(ctx, x, H * 0.88 - (i % 2) * 40, 88, t + i, {"brazos": "sostiene", "mira": 1})
                mx, my = gente[i].manos[1]
                miembro(ctx, mx, my, mx + 110 + math.sin(t * 5 + i) * 30, H * 0.88 - (i % 2) * 40, 14, (0.6, 0.45, 0.3), 4)
        else:
            for i in range(2):
                x = W * (0.24 + 0.52 * i) + math.sin(t * 1.1 + i) * 50   # siempre dentro del cuadro
                lado = -1 if i else 1      # hacia dónde patina
                gente[i].dibujar(ctx, x, H * 0.88, 95, t, {"brazos": "sostiene", "paso": t * 5, "mira": lado,
                                                           "patines": True})
                mx, my = gente[i].manos[1 if lado > 0 else 0]     # el palo de hockey, de las manos al hielo
                px, py = mx + lado * 120, H * 0.885
                miembro(ctx, mx - lado * 50, my - 70, px, py, 15, (0.78, 0.55, 0.30), 4)
                miembro(ctx, px, py, px + lado * 62, py + 4, 20, (0.78, 0.55, 0.30), 4)
                if i == 0:
                    objeto(ctx, "disco", px + lado * 100, py + 6, 30, t)
    elif lugar == "carretera":
        if plan.get("velodromo") and not lugar_real():
            fondo_velodromo(ctx, t, plan["velodromo"] == "aire_libre")
        else:
            fondo_carretera(ctx, t)
        if not lugar_real() and plan.get("arco"):
            arco_triunfo(ctx, W * 0.5, H * 0.7, 430)
        # el protagonista del Short: de amarillo, o con la camiseta que diga el guion (`lunares`: el mejor escalador)
        lider = Persona(semilla if prota is None else prota, CAMISETAS.get(plan.get("camiseta"), CAMISETAS["amarillo"]), "")
        lider.lunares = plan.get("camiseta") == "lunares"
        lider.protagonista = True
        if real:                           # el ciclista de la vida real, y su rival (`acompana`) pegado atrás
            lider = gente[0]
        moto = bool(plan.get("moto"))      # keirin: la moto va adelante y todos la siguen
        otras = [c for c in ("azul", "rojo", "blanco", "morado") if c != plan.get("camiseta")]
        if plan.get("peloton"):            # muy pegados, con gente adelante, atrás y a los lados del protagonista (29 dic)
            for i in range(9):
                fila = i // 5
                g = Persona(semilla + 200 + i, CAMISETAS[otras[i % 3]])
                ciclista(ctx, g, W * (0.02 + 0.215 * (i % 5) + 0.10 * fila) + math.sin(t * 1.5 + i) * 8,
                         H * (0.745 + 0.05 * fila), 56 + 5 * fila, t + i * 0.3, list(CAMISETAS.values())[i % 7])
        for i, dx in enumerate((-0.55, 0.15, -0.2) if not (plan.get("peloton") or plan.get("solo")) else ()):   # el grupo atrás y el de amarillo adelante
            x = W * (0.5 + dx) + math.sin(t * 1.5 + i) * 20
            if plan.get("acompana") and i == 1:            # el rival con nombre se dibuja aparte, más cerca
                continue
            g = (gente[1], gente[2], gente[3])[i] if not plan.get("acompana") else (gente[2], gente[1], gente[3])[i]
            if real:                                       # los demás del pelotón son inventados
                g = Persona(semilla + 60 + i)
            g.camiseta = CAMISETAS[otras[i]]               # nadie más lleva la del líder
            ciclista(ctx, g, x - 160, H * 0.78, 62, t + i * 0.3, list(CAMISETAS.values())[i])
        if plan.get("acompana"):
            ciclista(ctx, gente[1], W * 0.29 + math.sin(t * 1.3) * 18, H * 0.84, 72, t + 0.4, (0.2, 0.35, 0.8))
        ciclista(ctx, lider, W * (0.30 if moto else 0.46 if plan.get("peloton") else 0.68) + math.sin(t) * (12 if moto else 25), H * 0.9, 78, t)
        if moto:
            # quien maneja la moto es la misma persona en todo el Short (31 dic: cambiaba de piel de una escena a otra)
            ciclista(ctx, Persona((semilla if prota is None else prota) + 50, CAMISETAS["naranja"], ""), W * 0.74 + math.sin(t * 0.8) * 12, H * 0.9, 74, t, moto=True)
    elif lugar == "fabrica":
        fondo_fabrica(ctx, t)
        n = int(plan.get("grupo", 3))
        for i in range(n):
            x = W * (0.5 + (i - (n - 1) / 2) * 0.3)
            gente[i].dibujar(ctx, x, H * 0.74, 95, t + i, {"brazos": "sostiene", "mira": 0, "sentado": True})
            mx = sum(m[0] for m in gente[i].manos) / 2
            my = sum(m[1] for m in gente[i].manos) / 2
            objeto(ctx, plan.get("objeto", "pelota_beisbol"), mx, my - 30, 52, t * 0.3 + i)
            hilo_y = my - 30 - 52 * math.sin(t * 6 + i)   # la aguja sube y baja
            miembro(ctx, mx + 40, my - 20, mx + 90, hilo_y - 40, 5, (0.85, 0.15, 0.15), 0)
        cifra_y = H * 0.36   # a 0.3 el subtítulo de dos renglones la tapaba (revisión del 20 dic)
    elif lugar == "imprenta":
        fondo_imprenta(ctx, t)
        periodico(ctx, W * 0.55, H * (0.64 if plan.get("cifra") else 0.56), (460 if plan.get("cifra") else 560) * pop(t, 0.1, 0.5), t, titulo=plan.get("titulo_periodico", "L'AUTO"))
        gente[0].dibujar(ctx, W * 0.22, piso + 60, 110, t, {"brazos": "senala", "mira": 1, "boca": "abierta"})
    elif lugar == "bandera":
        fondo_cielo_campo(ctx, t)
        bandera(ctx, W * 0.55, H * 0.5, 560, t, str(plan.get("pais", "")).upper())
        gente[0].dibujar(ctx, W * 0.25, piso + 40, 112, t, {"brazos": "arriba", "boca": "abierta"})   # la mano cabe
    elif lugar in ("pista", "tenis", "golf", "gimnasio", "alberca", "lodo", "playa"):
        if lugar == "tenis":
            fondo_tenis(ctx, t, plan.get("superficie", "dura"))
        elif lugar == "lodo":
            fondo_lodo(ctx, t)
        elif lugar == "playa":
            fondo_playa(ctx, t, con_red=plan.get("_deporte") == "voleibol")
        else:
            if lugar == "gimnasio":
                fondo_gimnasio(ctx, t, plan.get("_deporte") or ("basquet" if plan.get("objeto") == "balon_basquet" else "voleibol"))
            elif lugar == "alberca" and plan.get("vista") == "fondo":
                fondo_carril(ctx, t)
            else:
                # ahí va lo que señala; y al festejar la bandera le salía de la cabeza al compañero (28 dic)
                con_hoyo = accion not in ("senalar", "festejar", "juntos")
                {"pista": fondo_pista, "golf": lambda c, s: fondo_golf(c, s, con_hoyo), "alberca": fondo_alberca}[lugar](ctx, t)
        if not (lugar == "alberca" and plan.get("vista") == "fondo") and lugar_real() and lugar == "golf" \
                and con_hoyo and plan["sede"] != "st-andrews":      # ahí se ve el puente
            hoyo_golf(ctx, t)
        if lugar == "pista" and plan.get("linea"):
            ruta_maraton(ctx, t, plan["linea"], accion in ("correr", "presentar", ""))
        if lugar == "pista" and plan.get("foso"):
            foso(ctx, W * 0.50 if accion != "correr" else W * 1.1 - (t * 420) % (W * 1.9), t)
        if accion not in ("festejar", "correr") and lugar != "alberca":   # quien señala o sostiene va a la izquierda:
            cifra_x = W * 0.64                                             # la cifra al centro le tapaba la cara (18 dic)
        if lugar == "alberca" and plan.get("vista") == "fondo":
            nadador_arriba(ctx, gente[0], W * 0.5, H * (1.0 - 0.07 * (idx % 5) - 0.12 * ease(min(1, t / max(dur, 0.1)))), 66, t,
                           plan.get("estilo") == "espalda")
            if plan.get("banderitas"):          # cruzan por encima del carril, antes de la T
                banderitas(ctx, -20, W + 20, H * 0.63, 78, t)
        elif lugar == "alberca":
            if plan.get("banderitas"):
                for px in (W * 0.05, W * 0.95):
                    miembro(ctx, px, H * 0.255, px, H * 0.47, 16, (0.78, 0.80, 0.85), 5)
                banderitas(ctx, W * 0.05, W * 0.95, H * 0.255, 84, t)   # entre los subtítulos y la cifra
            for i in range(3):
                # la cámara va con ellos: el protagonista avanza hasta quedar adelante y nunca sale del cuadro (23 dic)
                x = W * ((0.36, 0.52, 0.44)[i] + (0.26, 0.04, 0.08)[i] * ease(t / max(dur, 0.1))) + math.sin(t * 1.3 + i * 2) * 24
                nadador(ctx, gente[i], x, H * (0.56 + (1, 0, 2)[i] * 0.11) + 40,   # el protagonista, en el carril de en medio
                        62, t + i, plan.get("objeto") == "goggles",
                        plan.get("estilo") == "pecho", plan.get("estilo") == "espalda")
        elif lugar == "pista" and accion in ("correr", "presentar", ""):
            for y in range(0 if plan.get("linea") else 6):      # la pista pasa bajo sus pies: la cámara corre con ellos
                for j in range(-1, 5):
                    mx = j * 300 + 300 - (t * 620 + y * 130) % 300
                    ctx.rectangle(mx, H * (0.65 + 0.045 * y), 90, 7)
                    ctx.set_source_rgba(1, 1, 1, 0.45)
                    ctx.fill()
            for i in range(3):      # el protagonista va adelante y siempre en cuadro (23 dic: salía y se veían otros)
                x = W * ((0.42, 0.26, 0.62)[i] + (0.22, 0.05, -0.12)[i] * ease(t / max(dur, 0.1))) + math.sin(t * 1.4 + i * 2) * 18
                salta = 0.0
                if plan.get("foso"):         # cada quien salta cuando le pasa por debajo
                    k_ = (x - (W * 1.1 - (t * 420) % (W * 1.9)) + 170) / 640
                    salta = 210 * 4 * k_ * (1 - k_) if 0 < k_ < 1 else 0.0
                gente[i].dibujar(ctx, x, H * (0.76 + 0.06 * i) - salta, 78, t, {"paso": t * 11 + i, "brazos": "corre", "mira": 1,
                                                                        "boca": "abierta"})
        elif accion == "trapear":     # dos personas secan el piso con toallas, de rodillas
            for i in range(2):
                x, suelo = W * (0.30 + 0.42 * i), H * (0.86 - 0.06 * i)
                gente[i].dibujar(ctx, x, suelo, 105, t + i, {"brazos": "sostiene", "sentado": True, "mira": 1})
                tx, ty = x + 60 + math.sin(t * 6 + i * 2) * 75, suelo + 45
                for m in gente[i].manos:
                    miembro(ctx, m[0], m[1], tx + (m[0] - x) * 0.5, ty - 12, 36, gente[i].piel, 6)
                ctx.new_path()
                rect_r(ctx, tx - 120, ty - 24, 240, 56, 20)
                relleno(ctx, (0.97, 0.98, 1.0), 6)
        elif accion == "croquet":     # el golpe prohibido: un pie a cada lado de la línea y el palo al centro
            p = gente[0]
            x = W * 0.36
            p.dibujar(ctx, x, piso, 135, t, {"brazos": "sostiene", "mira": 0})
            vaiven = math.sin(t * 2.6)
            ctx.move_to(x, piso + 20)         # la línea del tiro, entre los pies
            ctx.line_to(x, H * 0.97)
            ctx.set_source_rgba(1, 1, 1, 0.85)
            ctx.set_line_width(8)
            ctx.set_dash([26, 20])
            ctx.stroke()
            ctx.set_dash([])
            my = sum(m[1] for m in p.manos) / 2
            cx, cy = x + vaiven * 12, piso + 10 + vaiven * 26
            miembro(ctx, x, my - 40, cx, cy, 14, (0.78, 0.80, 0.85), 5)
            for m in p.manos:
                miembro(ctx, m[0], m[1], x, my, 40, p.piel, 6)
            ctx.new_path()
            rect_r(ctx, cx - 52, cy - 16, 104, 38, 10)
            relleno(ctx, (0.45, 0.47, 0.54), 6)
            objeto(ctx, "pelota_golf", x, H * 0.905, 30, t)
        elif accion == "festejar":
            _festejan(ctx, gente, plan, piso, t)
        elif accion == "juntos":
            _juntos(ctx, gente, plan, piso, t)
        elif accion == "lanzar":
            _lanza(ctx, gente[0], plan, piso, t)
        elif accion == "clavar":
            _clava(ctx, gente[0], piso, t)
        else:
            p = gente[0]
            antorcha_en_alto = plan.get("objeto") == "antorcha" and accion != "senalar"   # se lleva en alto, no en el pecho
            # con cifra, un poco más a la izquierda y más chico: la palabra larga le caía en el pelo (28 dic)
            con_cifra = bool((plan.get("cifra") or {}).get("valor"))
            p.dibujar(ctx, W * (0.27 if con_cifra else 0.32), piso, 118 if con_cifra else 135, t,
                      {"brazos": "senala" if accion == "senalar" or antorcha_en_alto else "sostiene", "mira": 1})
            obj = plan.get("objeto") or OBJETO_DEPORTE.get({"tenis": "tenis", "golf": "golf"}.get(lugar, ""), "")
            if antorcha_en_alto:
                antorcha(ctx, p.manos[1][0], p.manos[1][1] - 60, 130, t)
            elif obj and accion != "senalar":
                mx = sum(m[0] for m in p.manos) / 2
                my = sum(m[1] for m in p.manos) / 2
                objeto(ctx, obj, mx, my - 50, 150 if obj == "garrocha" else 70, t)   # una garrocha es más alta que quien la lleva
            elif obj:
                objeto(ctx, obj, W * (0.70 if obj == "garrocha" else 0.72), H * 0.62, 165 if obj == "garrocha" else 110, t)
    elif lugar == "comparacion":
        fondo_pregunta(ctx, t)
        its = (plan.get("items") or [])[:2]
        vals = [float(re.sub(r"[^0-9.]", "", str(i.get("valor", 0))) or 0) for i in its] or [1]
        mx = max(vals + [1])
        for i, (it, vv) in enumerate(zip(its, vals)):
            x = W * (0.3 + 0.4 * i)
            alto = 760 * vv / mx * ease((t - 0.2 - i * 0.25) / 0.6)
            ctx.new_path()
            rect_r(ctx, x - 130, H * 0.86 - alto, 260, max(alto, 1), 22)
            relleno(ctx, (0.13, 0.78, 0.65) if i == 0 else (0.99, 0.78, 0.15), 8)
        cifra_y = H
    elif lugar == "parque":   # un perro en el pasto: olfatea el objeto o celebra junto a él
        fondo_cielo_campo(ctx, t)
        obj = plan.get("objeto")
        if accion == "olfatear":
            perro(ctx, W * 0.36, H * 0.86, 120, t, mira=1, olfatea=True)
            if obj:
                objeto(ctx, obj, W * 0.74, H * 0.77, 110, t * 0.2, titulo=plan.get("titulo_periodico", ""))
        else:
            if plan.get("persona"):
                gente[0].dibujar(ctx, W * 0.8, piso + 40, 110, t, {"brazos": "arriba", "boca": "abierta"})
            if obj:
                objeto(ctx, obj, W * 0.5, H * 0.56, 170 * pop(t, 0.1, 0.5), t)
            perro(ctx, W * 0.26, H * 0.88, 120, t, mira=1, salta=abs(math.sin(t * 4)) * 0.35)
        cifra_y = H * 0.36
    elif lugar == "objeto":   # el objeto del guion, grande y al centro, girando
        fondo_pregunta(ctx, t)
        objeto(ctx, plan.get("objeto", "balon"), W / 2, H * 0.6, 260 * pop(t, 0.1, 0.5), t,
               titulo=plan.get("titulo_periodico", ""))
        cifra_y = H * 0.33
    else:   # estadio
        fondo_estadio(ctx, t, noche=plan.get("noche", True), luces=plan.get("noche", True), gente=not plan.get("niebla") and not plan.get("sede"))
        lugar_real()
        if plan.get("niebla"):       # la niebla va detrás del personaje: él se ve, la cancha no
            niebla(ctx, t)
        elif plan.get("porteria"):   # `true`, o "sin_red" para la época en que no la tenía
            if plan.get("area", True):               # "sin_punto": antes de que existiera; "media_luna": se resalta
                area_penal(ctx, plan.get("area") != "sin_punto", plan.get("area") == "media_luna")
            porteria(ctx, con_red=plan["porteria"] != "sin_red")
        if accion == "senalar":
            cifra_x = W * 0.64
        # quien enseña el balón se hace a un lado cuando la escena lleva cifra: al centro, la palabra le caía en la cara
        # (TEXTO_TAPA_CARA; 28 dic, el cierre «1986 MUNDIAL» del Short de los partidos a la misma hora)
        presenta_con_cifra = accion == "presentar" and bool((plan.get("cifra") or {}).get("valor"))
        if presenta_con_cifra:
            cifra_x = W * 0.68
        if accion == "lanzar":
            cifra_x = W * 0.64
            _lanza(ctx, gente[0], plan, piso, t)
        elif accion == "juntos":
            _juntos(ctx, gente, plan, piso, t)
        elif accion == "patear":
            ciclo = (t % 2.2) / 2.2
            gente[0].dibujar(ctx, W * 0.3, piso, 135, t, {"patada": ease(min(1, ciclo * 2.5)), "mira": 1,
                                                          "brazos": "abajo", "boca": "abierta"})
            bx = W * 0.5 + max(0, ciclo - 0.4) * W * 1.2
            objeto(ctx, plan.get("objeto", "balon"), bx, piso - 60 - max(0, ciclo - 0.4) * 500, 68, t * 8)
        elif accion == "maroma":
            _maroma(ctx, gente[0], piso, t)
        elif accion == "chilena":
            _chilena(ctx, gente[0], plan, piso, t)
        elif accion == "panenka":
            _panenka(ctx, gente, plan, piso, t)
        elif accion == "cuauhtemina":
            _cuauhtemina(ctx, gente, plan, piso, t)
        elif accion == "rabona":
            ciclo = (t % 2.2) / 2.2
            gente[0].dibujar(ctx, W * 0.36, piso, 128, t, {"rabona": ease(min(1, ciclo * 2.5)), "mira": 1, "brazos": "abajo", "boca": "abierta"})
            lejos = max(0, ciclo - 0.38)
            objeto(ctx, plan.get("objeto", "balon"), W * 0.55 + lejos * W * 1.1, piso - 60 - lejos * 500, 66, t * 8)
        elif accion == "festejar":
            n = max(1, int(plan.get("grupo", 3)))
            for i in range(n):
                gente[i].dibujar(ctx, _lugar_festejo(i, n), piso - (i % 2) * 20, _tam_festejo(gente[i], n), t + i * 0.3,
                                 {"brazos": "arriba", "salto": abs(math.sin(t * 4 + i)) * 0.4, "boca": "abierta"})
            if plan.get("perro"):     # el perro festeja adelante, brincando
                perro(ctx, W * 0.5, H * 0.94, 105, t, mira=1, salta=abs(math.sin(t * 5)) * 0.4)
        else:
            p = gente[0]
            pose = {"brazos": "sostiene" if accion == "presentar" else "cadera" if plan.get("arbitro") else "senala",
                    "mira": 1 if plan.get("arbitro") else 0, "boca": "sonrisa"}
            aparta = bool((plan.get("cifra") or {}).get("valor"))      # igual que en el gimnasio: lejos de la palabra
            p.dibujar(ctx, W * 0.27 if aparta else W * 0.5 if accion == "presentar" else W * 0.32, piso, 122 if aparta else 140, t, pose)
            if accion == "presentar":
                mx = sum(m[0] for m in p.manos) / 2
                my = sum(m[1] for m in p.manos) / 2
                objeto(ctx, plan.get("objeto", "balon"), mx, my - 60, 95, t * 0.8)
            elif accion == "senalar" and plan.get("arbitro"):     # el árbitro, de negro y con el brazo en alto (1 ene)
                _arbitro(ctx, semilla if prota is None else prota, piso, t)
            elif accion == "senalar" and plan.get("objeto"):      # lo que señala, a su lado (antes no se dibujaba)
                objeto(ctx, plan["objeto"], W * 0.74, H * 0.62, 120, t)
    sup.flush()
    img = Image.frombuffer("RGBA", (W, H), bytes(sup.get_data()), "raw", "BGRA", 0, 1).convert("RGB")
    if plan.get("marcador"):
        a_, b_, ga, gb = (list(plan["marcador"]) + ["", "", "", ""])[:4]
        marcador(img, a_, b_, ga, gb, t, H * 0.34)
    if lugar == "comparacion":
        its = (plan.get("items") or [])[:2]
        for i, it in enumerate(its):
            x = W * (0.3 + 0.4 * i)
            texto_con_borde(img, str(it.get("valor", "")), x, H * 0.4 - (100 if plan.get("unidad") else 0), 170, (255, 255, 255), grosor=12,
                            escala=pop(t, 0.3 + i * 0.25))
            if plan.get("unidad"):
                texto_con_borde(img, _etq(str(plan["unidad"]).upper(), idioma), x, H * 0.4 + 14, 70, (255, 205, 40), grosor=8,
                                escala=pop(t, 0.4 + i * 0.25))
            if it.get("etiqueta"):      # qué es cada barra (1869, HOY): sin esto solo se leían dos números
                texto_con_borde(img, _etq(str(it["etiqueta"]).upper(), idioma), x, H * 0.755, 84, (255, 255, 255),
                                grosor=10, escala=pop(t, 0.5 + i * 0.25), tipo="etiqueta")
    if plan.get("cifra") and lugar != "comparacion":     # en la comparación los números ya van en las barras
        c = plan["cifra"]
        cifra(img, str(c.get("valor", "")), _etq(str(c.get("etiqueta", "")), idioma, c.get("etiqueta_en")), t, 0.35,
              cifra_y, cifra_x)
    if lugar == "pregunta" and plan.get("signo", True):
        texto_con_borde(img, "?", W * 0.72, H * 0.4, 330, (255, 205, 40), grosor=14, escala=pop(t, 0.3, 0.4))
    if plan.get("titulo"):
        texto_con_borde(img, plan["titulo"], W / 2, cifra_y, 150, (255, 255, 255), grosor=12, escala=pop(t, 0.25),
                        tipo="titulo")
    return img


ANTES_DE_LA_LUZ = r"\bmil ochocientos|\bmil novecientos (uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|catorce|quince|dieci\w+|veint\w+|treinta(?! y))\b"


def planes(guion: dict) -> list[dict]:
    """El plan de dibujo de cada escena. El protagonista viste igual en todo el Short: si solo unas escenas traen
    `camiseta`, las demás usan la misma (en Wimbledon salía de verde a media historia; 22 dic). Igual con `descalzo`
    y `pelo`."""
    escenas, deporte = guion["scenes"], guion.get("deporte", "futbol")
    out = [{**_plan(sc, i, sc.get("deporte", deporte)), "_deporte": sc.get("deporte", deporte)} for i, sc in enumerate(escenas)]
    # el signo «?» gigante acompaña a una voz que pregunta: si la escena afirma (laboratorio de arranque), no sale
    for p, sc in zip(out, escenas):
        if p.get("lugar") == "pregunta" and "?" not in sc.get("narration_es", ""):
            p["signo"] = False
    for campo in ("camiseta", "descalzo", "pelo", "pintura_ojos"):
        valor = next((p[campo] for p in out if p.get(campo)), None)
        if valor:
            for p in out:
                p.setdefault(campo, valor)
    # el deportista real y su uniforme siguen todo el Short, y el estadio en cada escena de ese mismo lugar. Una escena
    # se sale con `persona: ""`, `equipo: ""` o `sede: ""`; en la fábrica y la sala nadie va de uniforme.
    for campo in ("persona", "equipo"):
        valor = next((p[campo] for p in out if isinstance(p.get(campo), str) and p[campo]), None)
        for p in out if valor else ():
            if p.get("lugar") not in ("fabrica", "sala_tv", "parque"):
                p.setdefault(campo, valor)
            else:
                p["_ajenos"] = True        # los que cosen no son el deportista: no cuentan como otro protagonista
    for lugar in {p.get("lugar") for p in out if p.get("sede")}:
        valor = next(p["sede"] for p in out if p.get("sede") and p.get("lugar") == lugar)
        for p in out:
            if p.get("lugar") == lugar:
                p.setdefault("sede", valor)
    # una historia de antes de 1930 se jugaba de día: casi ningún estadio tenía reflectores (revisión del 26 dic)
    if re.search(ANTES_DE_LA_LUZ, " ".join(sc.get("narration_es", "") for sc in escenas).lower()):
        for p in out:
            if p.get("lugar") == "estadio":
                p.setdefault("noche", False)
    return out


def arte_portada(guion: dict, out: Path) -> Path:
    """Arte de la miniatura (sin letras: el título lo pone sports.portada): la escena más ilustrativa del guion,
    la primera que no es la pregunta ni el cierre, sin subtítulos."""
    todos = planes(guion)
    i = next((k for k, p in enumerate(todos) if p.get("lugar") not in ("pregunta", "comparacion")
              and 0 < k < len(todos) - 1), 0)
    p = dict(todos[i])
    p.pop("cifra", None)                    # en la miniatura el número grande lo pone el título
    sem, prota = semillas(guion.get("slug", "x"), i)
    img = dibujar_escena(p, 1.6, 4.0, i, sem, prota=prota)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def render_video(guion: dict, durs: list[float], out: Path, idioma: str = "es", subt: bool = True) -> None:
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
         "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    todos = planes(guion)
    for idx, (sc, dur) in enumerate(zip(guion["scenes"], durs)):
        sem, prota = semillas(guion.get("slug", "x"), idx)
        plan = todos[idx]
        frase = sc.get(f"narration_{idioma}", "")
        inicio = 0.3 if idx == 0 else 0.0
        habla = max(0.5, dur - config.SCENE_PAD_S - inicio)
        for f in range(int(round(dur * FPS))):
            t = f / FPS
            img = dibujar_escena(plan, t, dur, idx, sem, idioma, prota=prota)
            if subt:
                subtitulos(img, frase, t, habla, inicio)
            proc.stdin.write(img.tobytes())
        print(f"   escena {idx + 1} ({plan.get('lugar')}): {dur:.1f} s", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falló al armar el video ilustrado")


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser()
    ap.add_argument("guion")
    ap.add_argument("--salida", default="/tmp/ilustrado.mp4")
    ap.add_argument("--cuadro", type=float, help="solo un cuadro (segundo) de cada escena, en PNG")
    a = ap.parse_args()
    g = json.loads(Path(a.guion).read_text(encoding="utf-8"))
    durs = [max(2.5, len(s.get("narration_es", "").split()) * 0.36 + config.SCENE_PAD_S) for s in g["scenes"]]
    if a.cuadro is not None:
        base = Path(a.salida).with_suffix("")
        for i, s in enumerate(g["scenes"]):
            sem, prota = semillas(g.get("slug", "x"), i)
            img = dibujar_escena(planes(g)[i], a.cuadro, durs[i], i, sem, prota=prota)
            subtitulos(img, s.get("narration_es", ""), a.cuadro, durs[i] - 0.4)
            img.save(f"{base}_{i}.png")
        print("listo")
    else:
        render_video(g, durs, Path(a.salida))
