"""Personas y equipos reales en el 2D de Enty Sports (pedido de SM, 26 dic: «que se parezcan a los de la vida real»).

Las fichas están en `data/sports/reparto.json`: `personas` (cara, pelo, barba, lentes, complexión y uniforme de cada
deportista) y `equipos` (colores y dibujo de cada uniforme, por época). El guion las pide en `dibujo`:

  {"lugar": "estadio", "accion": "patear", "persona": "hugo-sanchez"}
  {"lugar": "estadio", "accion": "festejar", "equipo": "ARG-1986-azul", "rival": "ENG-1986"}

Es una caricatura con el mismo trazo de los demás muñecos, nunca una foto. Los uniformes van sin escudo, marca ni
patrocinador.

  python -m sports.reales --hoja /tmp/reparto.png     dibuja a todas las personas y equipos, para revisarlos
  python -m sports.reales --validar                   revisa las fichas
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from . import ilustrado as il

RUTA = Path(__file__).resolve().parent.parent / "data" / "sports" / "reparto.json"

PELOS = {"corto", "raya", "peinado_atras", "rizado", "rizado_largo", "melena", "afro", "rapado", "entradas", "calvo",
         "cola_baja", "cresta", "rasurado", "pico", "largo", "coleta", "chongo", "trenzas"}
BARBAS = {"", "bigote", "bigote_fino", "barba", "barba_larga", "perilla", "sombra"}
LENTES = {"", "redondos", "cuadrados"}
GORROS = {"", "gorra", "sombrero_paja", "boina", "casco_aero", "casco_americano", "mascara_portero", "banda", "ninguno"}
PATRONES = {"", "rayas", "rayas_finas", "aros", "franja", "franja_pecho", "mitades", "cuadros", "hombros"}
TIPOS = {"playera", "tirantes", "saco", "beisbol", "bano", "sueter", "torso"}
CAMPOS_PERSONA = {"nombre", "alias", "piel", "pelo", "color_pelo", "barba", "color_barba", "lentes", "cejas", "ojos",
                  "nariz", "cara", "quijada", "ancho", "alto", "gorro", "color_gorro", "color_visera", "equipo",
                  "numero", "manga_larga", "referencia", "arrugas"}
CAMPOS_EQUIPO = {"estrellas", "nombre", "tipo", "color", "color2", "patron", "rayas", "manga", "cuello", "puno", "pantalon", "largo",
                 "calceta", "zapato", "numero", "color_gorro", "gorro", "manga_larga", "hombrera", "pieles", "pelos", "referencia"}


@lru_cache(maxsize=1)
def reparto() -> dict:
    return json.loads(RUTA.read_text(encoding="utf-8"))


def personas() -> dict:
    return reparto()["personas"]


def equipos() -> dict:
    return reparto()["equipos"]


def _color(c, si_no=None):
    return il.hx(c) if c else si_no


def _oscuro(c, k=0.72):
    return tuple(v * k for v in c)


# ---------------------------------------------------------------- uniformes

def vestir(p, equipo: str, numero: str = "") -> None:
    """Le pone a un personaje el uniforme de `equipos()[equipo]`."""
    u = equipos().get(equipo)
    if not u:
        return
    p.uniforme = u
    p.camiseta = _color(u.get("color"), p.camiseta)
    p.pantalon = _color(u.get("pantalon"), p.pantalon)
    p.calceta = _color(u.get("calceta"), p.calceta)
    p.zapato = _color(u.get("zapato"), p.zapato)
    p.manga = _color(u.get("manga"))
    p.hombrera = _color(u.get("hombrera"))         # con manga larga, el hombro puede ser de otro color
    p.manga_larga = bool(u.get("manga_larga"))
    p.sin_mangas = u.get("tipo") in ("tirantes", "bano", "torso")
    p.pantalon_largo = bool(u.get("largo"))
    p.color_numero = _color(u.get("numero"))
    p.numero = numero
    if p.sin_mangas and u["tipo"] != "tirantes":
        p.camiseta = p.piel
        p.numero = ""
    if u.get("tipo") == "saco":
        p.numero = ""


def tela(ctx, p, x, hombro_y, cadera_y, s) -> None:
    """El dibujo del uniforme encima de la playera lisa: rayas, cuello, tirantes, saco…"""
    u = p.uniforme
    a, tipo, patron = p.ancho, u.get("tipo", "playera"), u.get("patron", "")
    c2 = _color(u.get("color2"), (1, 1, 1))
    arriba, abajo, medio = hombro_y - 0.2 * s, cadera_y + 0.2 * s, 0.9 * a * s
    ctx.save()
    p._silueta(ctx, x, hombro_y, cadera_y, s)
    ctx.clip()
    ctx.set_source_rgb(*c2)
    if patron == "rayas":            # verticales; con número impar una queda al centro
        n = int(u.get("rayas", 3))
        paso = 1.56 * a * s / (2 * n + 1)
        for k in range(n):
            ctx.rectangle(x - 0.78 * a * s + paso * (2 * k + 1), arriba, paso, abajo - arriba)
        ctx.fill()
    elif patron == "rayas_finas":
        n = int(u.get("rayas", 7))
        for k in range(n):
            ctx.rectangle(x + (k - (n - 1) / 2) * 1.5 * a * s / n - 0.016 * s, arriba, 0.032 * s, abajo - arriba)
        ctx.fill()
    elif patron == "aros":
        n = int(u.get("rayas", 3))
        paso = (abajo - arriba) / (2 * n + 1)
        for k in range(n):
            ctx.rectangle(x - medio, arriba + paso * (2 * k + 1), 2 * medio, paso)
        ctx.fill()
    elif patron == "franja":         # diagonal, de su hombro izquierdo a la cadera
        ctx.move_to(x - medio, hombro_y - 0.1 * s)
        ctx.line_to(x - medio, hombro_y + 0.35 * s)
        ctx.line_to(x + medio, cadera_y + 0.3 * s)
        ctx.line_to(x + medio, cadera_y - 0.2 * s)
        ctx.close_path()
        ctx.fill()
    elif patron == "franja_pecho":
        ctx.rectangle(x - medio, hombro_y + 0.42 * s, 2 * medio, 0.36 * s)
        ctx.fill()
    elif patron == "mitades":
        ctx.rectangle(x, arriba, medio, abajo - arriba)
        ctx.fill()
    elif patron == "hombros":        # canesú: hombros de otro color y dos aros abajo (hockey)
        ctx.rectangle(x - medio, arriba, 2 * medio, 0.42 * s)
        ctx.rectangle(x - medio, cadera_y - 0.28 * s, 2 * medio, 0.2 * s)
        ctx.fill()
    elif patron == "cuadros":
        q = 0.36 * s
        for i in range(-4, 5):
            for j in range(6):
                if (i + j) % 2 == 0:
                    ctx.rectangle(x + i * q - q / 2, arriba + j * q, q, q)
        ctx.fill()
    cuello = _color(u.get("cuello"))
    if tipo == "tirantes":           # escote redondo y sisas: se ve la piel de los hombros
        for color, extra in ((cuello or c2, 0.07), (p.piel, 0.0)):
            for lado in (-1, 1):
                ctx.new_path()
                ctx.arc(x + lado * 0.86 * a * s, hombro_y + 0.12 * s, (0.32 + extra) * s, 0, 2 * math.pi)
                ctx.set_source_rgb(*color)
                ctx.fill()
            ctx.new_path()
            ctx.arc(x, hombro_y - 0.18 * s, (0.42 + extra) * s, 0, 2 * math.pi)
            ctx.fill()
    elif tipo == "saco":
        _saco(ctx, u, x, hombro_y, cadera_y, s, p.camiseta)
    elif tipo == "beisbol":          # abierta al frente, con botones y vivo
        ctx.set_source_rgb(*(cuello or il.TINTA))
        ctx.set_line_width(0.05 * s)
        ctx.move_to(x, hombro_y - 0.05 * s)
        ctx.line_to(x, cadera_y)
        ctx.stroke()
        ctx.rectangle(x - medio, cadera_y - 0.02 * s, 2 * medio, 0.2 * s)      # el cinturón
        ctx.set_source_rgb(*_color(u.get("zapato"), il.TINTA))
        ctx.fill()
    elif tipo == "sueter":           # cuello alto tejido
        ctx.new_path()
        il.rect_r(ctx, x - 0.36 * s, hombro_y - 0.26 * s, 0.72 * s, 0.3 * s, 0.1 * s)
        ctx.set_source_rgb(*_oscuro(p.camiseta))
        ctx.fill()
    elif tipo in ("bano", "torso"):  # sin playera: pecho y ombligo
        ctx.set_source_rgba(*_oscuro(p.piel, 0.7), 0.8)
        ctx.set_line_width(0.045 * s)
        for lado in (-1, 1):
            ctx.new_path()
            ctx.arc(x + lado * 0.32 * a * s, hombro_y + 0.42 * s, 0.26 * s, 0.15 * math.pi, 0.85 * math.pi)
            ctx.stroke()
        ctx.arc(x, cadera_y - 0.22 * s, 0.035 * s, 0, 2 * math.pi)
        ctx.fill()
    if cuello and tipo == "playera":
        ctx.new_path()
        ctx.arc(x, hombro_y - 0.2 * s, 0.42 * s, 0, math.pi)
        ctx.set_source_rgb(*cuello)
        ctx.set_line_width(0.13 * s)
        ctx.stroke()
    n = int(u.get("estrellas", 0))   # las de campeón, en fila del lado del corazón (1 ene: «cuatro estrellas» y no salía ninguna)
    for k in range(n):
        _estrella(ctx, x + (0.36 + (k - (n - 1) / 2) * 0.21) * a * s, hombro_y + (0.34 - 0.03 * (1.5 - abs(k - (n - 1) / 2))) * s, 0.125 * s)
    ctx.restore()
    p._silueta(ctx, x, hombro_y, cadera_y, s)      # el contorno, que el dibujo pudo tapar
    ctx.set_source_rgb(*il.TINTA)
    ctx.set_line_width(6)
    ctx.stroke()


def _estrella(ctx, x, y, r):
    ctx.new_path()
    for k in range(10):
        g, d = -math.pi / 2 + k * math.pi / 5, r if k % 2 == 0 else r * 0.45
        ctx.line_to(x + math.cos(g) * d, y + math.sin(g) * d)
    ctx.close_path()
    ctx.set_source_rgb(0.99, 0.80, 0.16)
    ctx.fill_preserve()
    ctx.set_source_rgb(*il.TINTA)
    ctx.set_line_width(max(1.5, r * 0.16))
    ctx.stroke()


def _saco(ctx, u, x, hombro_y, cadera_y, s, color):
    ctx.move_to(x - 0.34 * s, hombro_y - 0.2 * s)
    ctx.line_to(x + 0.34 * s, hombro_y - 0.2 * s)
    ctx.line_to(x, hombro_y + 0.85 * s)
    ctx.close_path()
    ctx.set_source_rgb(0.97, 0.96, 0.92)
    ctx.fill()
    ctx.move_to(x - 0.08 * s, hombro_y - 0.15 * s)       # corbata
    ctx.line_to(x + 0.08 * s, hombro_y - 0.15 * s)
    ctx.line_to(x + 0.1 * s, hombro_y + 0.5 * s)
    ctx.line_to(x, hombro_y + 0.68 * s)
    ctx.line_to(x - 0.1 * s, hombro_y + 0.5 * s)
    ctx.close_path()
    ctx.set_source_rgb(*_color(u.get("color2"), (0.2, 0.2, 0.25)))
    ctx.fill()
    for lado in (-1, 1):                                    # solapas
        ctx.move_to(x + lado * 0.32 * s, hombro_y - 0.2 * s)
        ctx.line_to(x + lado * 0.6 * s, hombro_y + 0.2 * s)
        ctx.line_to(x + lado * 0.42 * s, hombro_y + 0.3 * s)
        ctx.line_to(x, hombro_y + 0.9 * s)
        ctx.close_path()
        ctx.set_source_rgb(*_oscuro(color, 0.8))
        ctx.fill_preserve()
        ctx.set_source_rgb(*il.TINTA)
        ctx.set_line_width(0.035 * s)
        ctx.stroke()
    ctx.move_to(x, hombro_y + 0.9 * s)
    ctx.line_to(x, cadera_y + 0.2 * s)
    ctx.stroke()


# ---------------------------------------------------------------- retratos

class Retrato(il.Persona):
    """Un personaje con los rasgos de una persona real. Todo sale de su ficha."""

    def __init__(self, clave: str, semilla: int = 1, equipo: str | None = None, numero: str | None = None,
                 gorro: str | None = None):
        f = self.ficha = personas()[clave]
        super().__init__(semilla, nina=False, pelo=f.get("pelo", "corto"))
        self.clave = clave
        self.piel = il.hx(f["piel"])
        self.color_pelo = il.hx(f.get("color_pelo", "#1a1412"))
        self.ancho = f.get("ancho", 1.0)
        self.alto = f.get("alto", 1.0)
        eq = equipo or f.get("equipo", "")
        vestir(self, eq, str(f.get("numero", "")) if numero is None else numero)
        if f.get("manga_larga"):
            self.manga_larga = True
        u = equipos().get(eq, {})
        # la gorra es de la persona (o de la escena) y toma los colores del uniforme
        self.gorro = gorro or f.get("gorro") or u.get("gorro", "")
        if self.gorro == "ninguno":
            self.gorro = ""
        self.color_gorro = _color(f.get("color_gorro") or u.get("color_gorro"), self.camiseta)

    def rasgos(self) -> str:
        return self.clave

    def dibujar(self, ctx, x, piso, s, t, pose=None):
        super().dibujar(ctx, x, piso, s * self.alto, t, pose)

    # la cara, más ancha o larga y con su quijada
    def _craneo(self, ctx, x, y, r):
        a, q = self.ficha.get("cara", 1.0), self.ficha.get("quijada", 0.62)
        for lado in (-1, 1):
            il.circulo(ctx, x + lado * r * a * 0.97, y + r * 0.1, r * 0.2, self.piel, 5)
        ctx.new_path()
        ctx.move_to(x - r * a, y)
        ctx.curve_to(x - r * a, y - r * 1.34, x + r * a, y - r * 1.34, x + r * a, y)
        ctx.curve_to(x + r * a, y + r * 0.45, x + r * (q + 0.18), y + r * 0.8, x + r * q, y + r * 0.95)
        ctx.curve_to(x + r * q * 0.6, y + r * 1.12, x - r * q * 0.6, y + r * 1.12, x - r * q, y + r * 0.95)
        ctx.curve_to(x - r * (q + 0.18), y + r * 0.8, x - r * a, y + r * 0.45, x - r * a, y)
        ctx.close_path()
        il.relleno(ctx, self.piel)

    def _cara(self, ctx, x, y, r, t, boca):
        f = self.ficha
        barba, cb = f.get("barba", ""), il.hx(f.get("color_barba") or f.get("color_pelo", "#1a1412"))
        if self.gorro == "mascara_portero":
            self._mascara(ctx, x, y, r)
            return
        if barba in ("barba", "barba_larga", "sombra"):
            self._barba(ctx, x, y, r, barba, cb)
        parp = (t + self.parpadeo) % 3.4 < 0.12
        iris = _color(f.get("ojos"), (0.28, 0.17, 0.10))
        for lado in (-1, 1):
            ex, ey = x + lado * r * 0.36, y - r * 0.02
            if parp:
                ctx.move_to(ex - r * 0.14, ey)
                ctx.line_to(ex + r * 0.14, ey)
                ctx.set_source_rgb(*il.TINTA)
                ctx.set_line_width(r * 0.07)
                ctx.stroke()
            else:
                il.circulo(ctx, ex, ey, r * 0.17, (1, 1, 1), r * 0.045)
                il.circulo(ctx, ex + r * 0.02, ey + r * 0.01, r * 0.105, iris, 0)
                il.circulo(ctx, ex + r * 0.02, ey + r * 0.01, r * 0.06, il.TINTA, 0)
                il.circulo(ctx, ex + r * 0.055, ey - r * 0.03, r * 0.03, (1, 1, 1), 0)
            ctx.move_to(ex - lado * r * 0.17, ey - r * 0.27)       # la ceja, con su grosor y color
            ctx.curve_to(ex - lado * r * 0.02, ey - r * 0.36, ex + lado * r * 0.12, ey - r * 0.35, ex + lado * r * 0.22, ey - r * 0.24)
            ctx.set_source_rgb(*_oscuro(self.color_pelo, 0.8))
            ctx.set_line_width(r * 0.075 * f.get("cejas", 1.0))
            ctx.set_line_cap(il.cairo.LINE_CAP_ROUND)
            ctx.stroke()
            if f.get("arrugas"):
                ctx.move_to(ex - r * 0.1, ey + r * 0.25)
                ctx.curve_to(ex - r * 0.04, ey + r * 0.3, ex + r * 0.06, ey + r * 0.3, ex + r * 0.12, ey + r * 0.24)
                ctx.set_source_rgba(*_oscuro(self.piel, 0.6), 0.8)
                ctx.set_line_width(r * 0.035)
                ctx.stroke()
        n = f.get("nariz", 1.0)                                     # ancho de la nariz
        ctx.move_to(x - r * 0.04, y + r * 0.08)
        ctx.curve_to(x - r * 0.1 * n, y + r * 0.22, x - r * 0.17 * n, y + r * 0.3, x - r * 0.06 * n, y + r * 0.33)
        ctx.curve_to(x, y + r * 0.36, x + r * 0.06 * n, y + r * 0.35, x + r * 0.13 * n, y + r * 0.29)
        ctx.set_source_rgb(*_oscuro(self.piel, 0.5))
        ctx.set_line_width(r * 0.055)
        ctx.stroke()
        by = y + r * 0.56
        ctx.new_path()
        if boca in ("abierta", "o"):
            k = 0.25 if boca == "abierta" else 0.13
            ctx.move_to(x - r * k, by - r * 0.03)
            ctx.curve_to(x - r * k * 0.8, by + r * 0.26, x + r * k * 0.8, by + r * 0.26, x + r * k, by - r * 0.03)
            ctx.close_path()
            il.relleno(ctx, (0.45, 0.12, 0.15), r * 0.05)
        else:
            ctx.arc(x, by - r * 0.14, r * 0.24, 0.2 * math.pi, 0.8 * math.pi)
            ctx.set_source_rgb(*il.TINTA)
            ctx.set_line_width(r * 0.065)
            ctx.stroke()
        if barba in ("bigote", "barba", "barba_larga", "bigote_fino", "perilla"):
            g = 0.5 if barba in ("bigote_fino", "perilla") else 1.0
            ctx.new_path()
            ctx.move_to(x, y + r * 0.38)
            ctx.curve_to(x + r * 0.18, y + r * 0.34, x + r * 0.34, y + r * 0.42, x + r * 0.4, y + r * (0.5 + 0.1 * g))
            ctx.curve_to(x + r * 0.24, y + r * (0.46 + 0.08 * g), x + r * 0.1, y + r * (0.43 + 0.08 * g), x, y + r * (0.42 + 0.07 * g))
            ctx.curve_to(x - r * 0.1, y + r * (0.43 + 0.08 * g), x - r * 0.24, y + r * (0.46 + 0.08 * g), x - r * 0.4, y + r * (0.5 + 0.1 * g))
            ctx.curve_to(x - r * 0.34, y + r * 0.42, x - r * 0.18, y + r * 0.34, x, y + r * 0.38)
            ctx.close_path()
            il.relleno(ctx, cb, r * 0.03)
        if barba == "perilla":
            ctx.new_path()
            il.rect_r(ctx, x - r * 0.17, y + r * 0.8, r * 0.34, r * 0.24, r * 0.1)
            il.relleno(ctx, cb, r * 0.03)
        if f.get("lentes"):
            for lado in (-1, 1):
                ex, ey = x + lado * r * 0.36, y
                ctx.new_path()
                if f["lentes"] == "redondos":
                    ctx.arc(ex, ey, r * 0.27, 0, 2 * math.pi)
                else:
                    il.rect_r(ctx, ex - r * 0.28, ey - r * 0.2, r * 0.56, r * 0.42, r * 0.08)
                ctx.set_source_rgba(0.85, 0.95, 1, 0.22)
                ctx.fill_preserve()
                ctx.set_source_rgb(*il.TINTA)
                ctx.set_line_width(r * 0.06)
                ctx.stroke()
            ctx.move_to(x - r * 0.1, y - r * 0.02)
            ctx.line_to(x + r * 0.1, y - r * 0.02)
            ctx.stroke()

    def _barba(self, ctx, x, y, r, barba, color):
        a, q = self.ficha.get("cara", 1.0), self.ficha.get("quijada", 0.62)
        baja = {"barba_larga": 1.75, "barba": 1.2, "sombra": 1.06}[barba]
        x -= 0.0
        ctx.new_path()
        ctx.move_to(x - r * a * 0.95, y + r * 0.05)
        ctx.curve_to(x - r * a, y + r * 0.6, x - r * (q + 0.1), y + r * baja, x, y + r * baja)
        ctx.curve_to(x + r * (q + 0.1), y + r * baja, x + r * a, y + r * 0.6, x + r * a * 0.95, y + r * 0.05)
        ctx.curve_to(x + r * 0.72, y + r * 0.42, x + r * 0.5, y + r * 0.42, x + r * 0.3, y + r * 0.4)
        ctx.line_to(x - r * 0.3, y + r * 0.4)
        ctx.curve_to(x - r * 0.5, y + r * 0.42, x - r * 0.72, y + r * 0.42, x - r * a * 0.95, y + r * 0.05)
        ctx.close_path()
        if barba == "sombra":
            ctx.set_source_rgba(*color, 0.28)
            ctx.fill()
        else:
            il.relleno(ctx, color, 5)
            ctx.new_path()                      # el labio de abajo se asoma
            il.rect_r(ctx, x - r * 0.24, y + r * 0.5, r * 0.48, r * 0.24, r * 0.1)
            ctx.set_source_rgb(*self.piel)
            ctx.fill()

    def _pelo_atras(self, ctx, x, y, r):
        c, a = self.color_pelo, self.ficha.get("cara", 1.0)
        if self.pelo in ("largo", "coleta"):
            super()._pelo_atras(ctx, x, y, r)
        elif self.pelo == "melena":              # lacia, cubre las orejas y la nuca
            ctx.new_path()
            il.rect_r(ctx, x - r * (a + 0.16), y - r * 0.6, 2 * r * (a + 0.16), r * 1.62, r * 0.45)
            il.relleno(ctx, c, 5)
        elif self.pelo == "rizado_largo":
            for k in range(13):
                g = math.pi * (0.86 + k * 1.28 / 12)
                il.circulo(ctx, x + math.cos(g) * r * (a + 0.1), y + r * 0.14 + math.sin(g) * r * 1.02, r * 0.32, c, 5)
            for lado in (-1, 1):
                for yy in (0.45, 0.82):
                    il.circulo(ctx, x + lado * r * (a + 0.02 - 0.12 * (yy > 0.5)), y + r * yy, r * 0.3, c, 5)
        elif self.pelo == "afro":
            for k in range(14):
                g = 2 * math.pi * k / 14
                il.circulo(ctx, x + math.cos(g) * r * 1.02 * a, y - r * 0.28 + math.sin(g) * r * 0.92, r * 0.36, c, 5)
            il.circulo(ctx, x, y - r * 0.28, r * 1.1, c, 0)
        elif self.pelo == "cola_baja":           # la cola de caballo se asoma junto al cuello
            ctx.new_path()
            ctx.move_to(x + r * 0.75, y + r * 0.3)
            ctx.curve_to(x + r * 1.5, y + r * 0.35, x + r * 1.55, y + r * 1.1, x + r * 1.2, y + r * 1.55)
            ctx.curve_to(x + r * 1.2, y + r * 1.1, x + r * 0.95, y + r * 0.95, x + r * 0.6, y + r * 0.85)
            ctx.close_path()
            il.relleno(ctx, c, 5)
        elif self.pelo == "trenzas":
            for lado in (-1, 1):
                for k in range(3):
                    il.miembro(ctx, x + lado * r * (0.8 + 0.14 * k), y - r * 0.1, x + lado * r * (0.92 + 0.16 * k), y + r * 1.35,
                               r * 0.14, c, 4)

    def _pelo_frente(self, ctx, x, y, r):
        c, a, p = self.color_pelo, self.ficha.get("cara", 1.0), self.pelo
        if self.gorro != "casco_americano":
            self._pelo_arriba(ctx, x, y, r, c, a, p)
        if self.gorro and self.gorro != "mascara_portero":
            self._gorro(ctx, x, y, r, a)

    def _tapa(self, ctx, x, y, r, a, alto=1.12, baja=0.05):
        """Contorno de la parte de arriba del pelo, de sien a sien; la frente la cierra cada peinado."""
        ctx.new_path()
        ctx.move_to(x - r * (a + 0.04), y + r * baja)
        ctx.curve_to(x - r * (a + 0.08), y - r * (alto + 0.3), x + r * (a + 0.08), y - r * (alto + 0.3), x + r * (a + 0.04), y + r * baja)

    def _pelo_arriba(self, ctx, x, y, r, c, a, p):
        if p == "rasurado":
            return
        if p in ("largo", "coleta", "chongo", "pico"):
            super()._pelo_frente(ctx, x, y, r)
            return
        if p in ("rizado", "rizado_largo", "afro"):
            n = 9
            for k in range(n):
                g = math.pi * (1.06 + k * 0.88 / (n - 1))
                orilla = k in (0, n - 1)         # en las sienes, rizos chicos: los grandes tapaban los ojos
                il.circulo(ctx, x + math.cos(g) * r * (1.0 if orilla else 0.92) * a, y + math.sin(g) * r * 0.95,
                           r * (0.17 if orilla else 0.25 if k in (1, n - 2) else 0.3), c, 5)
            for k in range(5):
                il.circulo(ctx, x + (k - 2) * r * 0.32 * a, y - r * (0.74 - 0.03 * abs(k - 2)), r * 0.22, c, 0)
            return
        if p == "rapado":
            self._tapa(ctx, x, y, r, a, 1.0, -0.12)
            ctx.curve_to(x + r * 0.7, y - r * 0.62, x - r * 0.7, y - r * 0.62, x - r * (a + 0.04), y - r * 0.12)
            ctx.close_path()
            ctx.set_source_rgba(*c, 0.88)
            ctx.fill_preserve()
            ctx.set_source_rgb(*il.TINTA)
            ctx.set_line_width(5)
            ctx.stroke()
            return
        if p in ("calvo", "entradas"):
            for lado in (-1, 1):                 # solo a los lados
                ctx.new_path()
                ctx.move_to(x + lado * r * (a + 0.05), y + r * 0.12)
                ctx.curve_to(x + lado * r * (a + 0.12), y - r * 0.4, x + lado * r * a, y - r * 0.75, x + lado * r * 0.62, y - r * 0.8)
                ctx.curve_to(x + lado * r * 0.8, y - r * 0.5, x + lado * r * 0.86, y - r * 0.2, x + lado * r * 0.86, y + r * 0.1)
                ctx.close_path()
                il.relleno(ctx, c, 5)
            if p == "entradas":                  # frente amplia: el pelo empieza arriba
                ctx.new_path()
                ctx.move_to(x - r * 0.86 * a, y - r * 0.62)
                ctx.curve_to(x - r * 0.6, y - r * 1.2, x + r * 0.6, y - r * 1.2, x + r * 0.86 * a, y - r * 0.62)
                ctx.curve_to(x + r * 0.5, y - r * 0.92, x + r * 0.2, y - r * 0.74, x, y - r * 0.72)
                ctx.curve_to(x - r * 0.2, y - r * 0.74, x - r * 0.5, y - r * 0.92, x - r * 0.86 * a, y - r * 0.62)
                ctx.close_path()
                il.relleno(ctx, c, 5)
            return
        if p == "cresta":                        # a los lados muy corto y arriba con volumen
            self._tapa(ctx, x, y, r, a, 0.98, 0.0)
            ctx.curve_to(x + r * 0.7, y - r * 0.6, x - r * 0.7, y - r * 0.6, x - r * (a + 0.04), y)
            ctx.close_path()
            ctx.set_source_rgba(*c, 0.6)
            ctx.fill()
            ctx.new_path()
            ctx.move_to(x - r * 0.62, y - r * 0.62)
            for k, h in enumerate((0.98, 1.04, 1.16, 1.12, 1.22, 1.13, 1.17, 1.04, 0.98)):
                ctx.line_to(x + (-0.6 + k * 0.15) * r, y - r * h)
            ctx.line_to(x + r * 0.62, y - r * 0.62)
            ctx.curve_to(x + r * 0.3, y - r * 0.72, x - r * 0.3, y - r * 0.72, x - r * 0.62, y - r * 0.62)
            ctx.close_path()
            il.relleno(ctx, c, 5)
            return
        self._tapa(ctx, x, y, r, a, 1.16 if p in ("raya", "peinado_atras") else 1.08, 0.3 if p == "melena" else 0.05)
        if p == "raya":                          # raya a un lado y copete peinado al otro
            ctx.curve_to(x + r * 0.98 * a, y - r * 0.3, x + r * 0.8, y - r * 0.45, x + r * 0.5, y - r * 0.52)
            ctx.curve_to(x + r * 0.1, y - r * 0.6, x - r * 0.3, y - r * 0.62, x - r * 0.48, y - r * 0.86)
            ctx.curve_to(x - r * 0.62, y - r * 0.55, x - r * 0.86, y - r * 0.35, x - r * (a + 0.04), y + r * 0.05)
        elif p in ("peinado_atras", "cola_baja"):
            ctx.curve_to(x + r * 0.84, y - r * 0.4, x + r * 0.62, y - r * 0.76, x, y - r * 0.76)
            ctx.curve_to(x - r * 0.62, y - r * 0.76, x - r * 0.84, y - r * 0.4, x - r * (a + 0.04), y + r * 0.05)
        elif p == "melena":                      # fleco lacio y lados sobre las orejas
            ctx.curve_to(x + r * 0.8, y - r * 0.1, x + r * 0.78, y - r * 0.35, x + r * 0.66, y - r * 0.42)
            ctx.curve_to(x + r * 0.2, y - r * 0.4, x - r * 0.3, y - r * 0.38, x - r * 0.7, y - r * 0.44)
            ctx.curve_to(x - r * 0.8, y - r * 0.3, x - r * 0.8, y - r * 0.1, x - r * (a + 0.04), y + r * 0.3)
        else:                                    # corto, trenzas
            ctx.curve_to(x + r * 0.86, y - r * 0.3, x + r * 0.76, y - r * 0.5, x + r * 0.6, y - r * 0.58)
            ctx.curve_to(x + r * 0.2, y - r * 0.66, x - r * 0.2, y - r * 0.66, x - r * 0.6, y - r * 0.58)
            ctx.curve_to(x - r * 0.76, y - r * 0.5, x - r * 0.86, y - r * 0.3, x - r * (a + 0.04), y + r * 0.05)
        ctx.close_path()
        il.relleno(ctx, c, 5)
        if p in ("peinado_atras", "cola_baja", "raya"):    # el brillo del pelo peinado
            for k in (-0.35, 0.0, 0.35):
                ctx.move_to(x + k * r, y - r * 0.82)
                ctx.curve_to(x + k * r * 1.1, y - r * 0.92, x + k * r * 1.1, y - r * 1.0, x + k * r * 0.9, y - r * 1.04)
            ctx.set_source_rgba(1, 1, 1, 0.22)
            ctx.set_line_width(r * 0.05)
            ctx.stroke()

    def _gorro(self, ctx, x, y, r, a):
        c, g = self.color_gorro, self.gorro
        if g == "banda":
            ctx.new_path()
            il.rect_r(ctx, x - r * (a + 0.02), y - r * 0.62, 2 * r * (a + 0.02), r * 0.24, r * 0.08)
            il.relleno(ctx, c, 5)
        elif g == "gorra":
            ctx.new_path()
            ctx.move_to(x - r * (a + 0.05), y - r * 0.36)
            ctx.curve_to(x - r * (a + 0.02), y - r * 1.55, x + r * (a + 0.02), y - r * 1.55, x + r * (a + 0.05), y - r * 0.36)
            ctx.close_path()
            il.relleno(ctx, c, 6)
            for lado in (-1, 1):                 # costuras de la copa
                ctx.move_to(x, y - r * 1.24)
                ctx.curve_to(x + lado * r * 0.35, y - r * 1.05, x + lado * r * 0.45, y - r * 0.75, x + lado * r * 0.45, y - r * 0.42)
            ctx.set_source_rgba(*_oscuro(c, 0.6), 0.8)
            ctx.set_line_width(r * 0.035)
            ctx.stroke()
            il.circulo(ctx, x, y - r * 1.25, r * 0.07, c, 4)
            ctx.new_path()                       # visera
            ctx.move_to(x - r * 0.92 * a, y - r * 0.42)
            ctx.curve_to(x - r * 0.6, y - r * 0.62, x + r * 0.6, y - r * 0.62, x + r * 0.92 * a, y - r * 0.42)
            ctx.curve_to(x + r * 0.95, y - r * 0.12, x + r * 0.4, y - r * 0.2, x, y - r * 0.2)
            ctx.curve_to(x - r * 0.4, y - r * 0.2, x - r * 0.95, y - r * 0.12, x - r * 0.92 * a, y - r * 0.42)
            ctx.close_path()
            il.relleno(ctx, _color(self.ficha.get("color_visera"), _oscuro(c, 0.85)), 6)
        elif g == "sombrero_paja":
            paja = (0.93, 0.80, 0.52)
            ctx.new_path()                       # ala
            ctx.save()
            ctx.translate(x, y - r * 0.52)
            ctx.scale(1, 0.24)
            ctx.arc(0, 0, r * 1.72, 0, 2 * math.pi)
            ctx.restore()
            il.relleno(ctx, paja, 6)
            ctx.new_path()                       # copa
            ctx.move_to(x - r * 0.95, y - r * 0.6)
            ctx.curve_to(x - r * 0.95, y - r * 1.6, x - r * 0.5, y - r * 1.5, x, y - r * 1.42)
            ctx.curve_to(x + r * 0.5, y - r * 1.5, x + r * 0.95, y - r * 1.6, x + r * 0.95, y - r * 0.6)
            ctx.curve_to(x + r * 0.4, y - r * 0.48, x - r * 0.4, y - r * 0.48, x - r * 0.95, y - r * 0.6)
            ctx.close_path()
            il.relleno(ctx, paja, 6)
            ctx.new_path()                       # la banda de tela
            ctx.move_to(x - r * 0.95, y - r * 0.62)
            ctx.line_to(x - r * 0.93, y - r * 0.9)
            ctx.curve_to(x - r * 0.4, y - r * 0.78, x + r * 0.4, y - r * 0.78, x + r * 0.93, y - r * 0.9)
            ctx.line_to(x + r * 0.95, y - r * 0.62)
            ctx.curve_to(x + r * 0.4, y - r * 0.5, x - r * 0.4, y - r * 0.5, x - r * 0.95, y - r * 0.62)
            ctx.close_path()
            il.relleno(ctx, c, 5)
        elif g == "boina":                       # gorra plana de tweed
            ctx.new_path()
            ctx.move_to(x - r * (a + 0.06), y - r * 0.42)
            ctx.curve_to(x - r * 1.3, y - r * 1.2, x + r * 1.3, y - r * 1.2, x + r * (a + 0.06), y - r * 0.42)
            ctx.close_path()
            il.relleno(ctx, c, 6)
            ctx.new_path()
            ctx.move_to(x - r * 0.8, y - r * 0.46)
            ctx.curve_to(x - r * 0.4, y - r * 0.6, x + r * 0.4, y - r * 0.6, x + r * 0.8, y - r * 0.46)
            ctx.curve_to(x + r * 0.5, y - r * 0.26, x - r * 0.5, y - r * 0.26, x - r * 0.8, y - r * 0.46)
            ctx.close_path()
            il.relleno(ctx, _oscuro(c, 0.8), 5)
        elif g == "casco_aero":                  # de contrarreloj: gota hacia atrás
            ctx.new_path()
            ctx.move_to(x + r * (a + 0.05), y - r * 0.25)
            ctx.curve_to(x + r * 1.05, y - r * 1.35, x - r * 0.3, y - r * 1.5, x - r * 1.0, y - r * 0.95)
            ctx.curve_to(x - r * 1.5, y - r * 0.55, x - r * 1.9, y + r * 0.1, x - r * 2.1, y + r * 0.35)
            ctx.curve_to(x - r * 1.7, y + r * 0.35, x - r * 1.25, y + r * 0.25, x - r * (a + 0.02), y + r * 0.1)
            ctx.curve_to(x - r * 0.9, y - r * 0.35, x + r * 0.3, y - r * 0.55, x + r * (a + 0.05), y - r * 0.25)
            ctx.close_path()
            il.relleno(ctx, c, 6)
        elif g == "casco_americano":
            ctx.new_path()
            ctx.arc(x, y - r * 0.05, r * 1.2, math.pi * 0.86, math.pi * 2.14)
            ctx.curve_to(x + r * 0.9, y + r * 0.35, x + r * 0.78, y - r * 0.2, x + r * 0.72, y - r * 0.38)
            ctx.curve_to(x + r * 0.4, y - r * 0.52, x - r * 0.4, y - r * 0.52, x - r * 0.72, y - r * 0.38)
            ctx.curve_to(x - r * 0.78, y - r * 0.2, x - r * 0.9, y + r * 0.35, x - r * 1.11, y + r * 0.46)
            ctx.close_path()
            il.relleno(ctx, c, 6)
            _barras(ctx, x, y, r)

    def _mascara(self, ctx, x, y, r):
        """La máscara de portero de 1959: de fibra de vidrio, con ojos y boca recortados."""
        ctx.new_path()
        ctx.move_to(x - r * 0.72, y - r * 0.5)
        ctx.curve_to(x - r * 0.4, y - r * 0.78, x + r * 0.4, y - r * 0.78, x + r * 0.72, y - r * 0.5)
        ctx.curve_to(x + r * 0.88, y + r * 0.2, x + r * 0.5, y + r * 0.95, x, y + r * 0.98)
        ctx.curve_to(x - r * 0.5, y + r * 0.95, x - r * 0.88, y + r * 0.2, x - r * 0.72, y - r * 0.5)
        ctx.close_path()
        il.relleno(ctx, (0.93, 0.87, 0.76), 6)
        for lado in (-1, 1):
            ctx.save()
            ctx.translate(x + lado * r * 0.33, y - r * 0.02)
            ctx.scale(1.25, 0.85)
            il.circulo(ctx, 0, 0, r * 0.19, il.TINTA, 0)
            ctx.restore()
            il.circulo(ctx, x + lado * r * 0.33, y - r * 0.01, r * 0.1, (1, 1, 1), 0)
            il.circulo(ctx, x + lado * r * 0.33 + r * 0.02, y, r * 0.055, il.TINTA, 0)
        ctx.new_path()
        il.rect_r(ctx, x - r * 0.24, y + r * 0.52, r * 0.48, r * 0.15, r * 0.07)
        ctx.set_source_rgb(*il.TINTA)
        ctx.fill()
        ctx.move_to(x, y + r * 0.1)
        ctx.line_to(x - r * 0.07, y + r * 0.34)
        ctx.line_to(x + r * 0.07, y + r * 0.34)
        ctx.set_source_rgba(0.45, 0.36, 0.25, 0.8)
        ctx.set_line_width(r * 0.045)
        ctx.stroke()


def _barras(ctx, x, y, r):
    for color, ancho in ((il.TINTA, 0.17), ((0.8, 0.82, 0.86), 0.09)):
        ctx.new_path()
        for yy in (0.34, 0.66):
            ctx.move_to(x - r * 0.98, y + r * (yy - 0.12))
            ctx.curve_to(x - r * 0.5, y + r * (yy + 0.08), x + r * 0.5, y + r * (yy + 0.08), x + r * 0.98, y + r * (yy - 0.12))
        ctx.move_to(x, y + r * 0.42)
        ctx.line_to(x, y + r * 0.72)
        ctx.set_source_rgb(*color)
        ctx.set_line_width(r * ancho)
        ctx.stroke()


class Jugador(il.Persona):
    """Un compañero o rival sin nombre: cara inventada, uniforme real (y casco en fútbol americano)."""

    def __init__(self, semilla: int, equipo: str, numero: str = "", nina: bool = False):
        super().__init__(semilla, nina=nina)
        u = equipos().get(equipo, {})
        if u.get("pieles"):                      # el plantel de esa época; antes de vestir: sin playera, el pecho es del tono de la piel
            self.piel = il.hx(u["pieles"][semilla % len(u["pieles"])])
        vestir(self, equipo, numero)
        if u.get("pelos"):
            self.color_pelo = il.hx(u["pelos"][semilla // 2 % len(u["pelos"])])
        self.gorro, self.color_gorro = u.get("gorro", ""), _color(u.get("color_gorro"), self.camiseta)

    def _pelo_frente(self, ctx, x, y, r):
        if self.gorro != "casco_americano":
            super()._pelo_frente(ctx, x, y, r)
        if self.gorro in ("gorra", "casco_americano", "boina"):
            self.ficha = {}
            Retrato._gorro(self, ctx, x, y, r, 1.0)


# ---------------------------------------------------------------- el elenco de una escena

def elenco(plan: dict, gente: list, semilla: int, prota: int) -> list:
    """Cambia a los personajes genéricos por los que pide el plan: `persona` (protagonista), `acompana` (segunda
    persona), `equipo` (uniforme del protagonista y los suyos) y `rival` (uniforme de los de enfrente, o de `acompana`)."""
    quien, otro = plan.get("persona"), plan.get("acompana")
    eq, rival = plan.get("equipo"), plan.get("rival") if plan.get("accion") != "festejar" else None   # festeja un equipo
    num, nina = plan.get("numero"), plan.get("deporte_femenil", False)
    num = None if num is None else str(num)
    if quien in personas():
        gente[0] = Retrato(quien, prota, eq, num, plan.get("gorro"))
        eq = eq or personas()[quien].get("equipo")
    elif eq in equipos():
        gente[0] = Jugador(prota, eq, num or "", nina)
    gente[0].protagonista = True
    if eq in equipos():
        for i in range(1, len(gente)):
            suyo = rival if rival in equipos() and i % 2 else eq
            gente[i] = Jugador(semilla + i, suyo, "", nina)
    if otro in personas():
        gente[1] = Retrato(otro, semilla + 1, rival if rival in equipos() else None)
    return gente


def playera(ctx, x, y, tam, equipo: str, t: float = 0.0) -> None:
    """La playera sola de un equipo, para enseñarla como objeto."""
    if equipo not in equipos():
        return
    p = Jugador(1, equipo)
    s = tam * 0.92
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.sin(t * 1.4) * 0.04)
    hombro, cadera = -0.85 * s, 0.85 * s
    for lado in (-1, 1):
        if not p.sin_mangas:
            il.miembro(ctx, lado * 0.62 * s, hombro + 0.2 * s, lado * 1.12 * s, hombro + 0.62 * s, 0.56 * s, p.manga or p.camiseta, 7)
    p._silueta(ctx, 0, hombro, cadera, s)
    il.relleno(ctx, p.camiseta, 7)
    p.piel = _oscuro(p.camiseta, 0.45)            # por el cuello se ve el revés de la tela, no un cuello de persona
    tela(ctx, p, 0, hombro, cadera, s)
    ctx.restore()


# ---------------------------------------------------------------- a quién nombra la voz

def _plano(txt: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", txt.lower()) if unicodedata.category(c) != "Mn")


def nombrados(frase: str) -> list[str]:
    """Las personas con ficha que la voz nombra en esa frase."""
    f = _plano(frase)
    return [k for k, p in personas().items()
            if any(re.search(rf"\b{re.escape(_plano(a))}\b", f) for a in p.get("alias", [p["nombre"]]))]


def validar() -> list[str]:
    out = []
    for k, p in personas().items():
        for campo in set(p) - CAMPOS_PERSONA:
            out.append(f"persona {k}: campo «{campo}» desconocido")
        for campo in ("nombre", "piel", "pelo", "equipo", "referencia"):
            if not p.get(campo):
                out.append(f"persona {k}: falta «{campo}»")
        for campo, lista in (("pelo", PELOS), ("barba", BARBAS), ("lentes", LENTES), ("gorro", GORROS)):
            if p.get(campo, "") and p[campo] not in lista:
                out.append(f"persona {k}: {campo} «{p[campo]}» no se sabe dibujar ({', '.join(sorted(lista - {''}))})")
        if p.get("equipo") and p["equipo"] not in equipos():
            out.append(f"persona {k}: el equipo «{p['equipo']}» no tiene ficha")
    for k, u in equipos().items():
        for campo in set(u) - CAMPOS_EQUIPO:
            out.append(f"equipo {k}: campo «{campo}» desconocido")
        for campo in ("nombre", "color", "referencia"):
            if not u.get(campo):
                out.append(f"equipo {k}: falta «{campo}»")
        if u.get("patron", "") not in PATRONES:
            out.append(f"equipo {k}: patrón «{u['patron']}» no se sabe dibujar ({', '.join(sorted(PATRONES - {''}))})")
        if u.get("tipo", "playera") not in TIPOS:
            out.append(f"equipo {k}: tipo «{u['tipo']}» no se sabe dibujar ({', '.join(sorted(TIPOS))})")
    return out


def hoja(salida: Path, claves: list[str] | None = None) -> None:
    """Una hoja con cada persona y cada equipo, para revisarlos de un vistazo."""
    from PIL import Image
    quien = [("p", k) for k in personas()] + [("e", k) for k in equipos()]
    if claves:
        quien = [q for q in quien if q[1] in claves]
    ancho, alto, cols = 300, 460, 8
    filas = -(-len(quien) // cols)
    sup = il.cairo.ImageSurface(il.cairo.FORMAT_RGB24, ancho * cols, alto * filas)
    ctx = il.cairo.Context(sup)
    ctx.set_source_rgb(0.62, 0.80, 0.70)
    ctx.paint()
    for i, (tipo, k) in enumerate(quien):
        x, y = (i % cols + 0.5) * ancho, (i // cols) * alto + alto - 45
        p = Retrato(k) if tipo == "p" else Jugador(40 + i, k, "8")
        p.dibujar(ctx, x, y, 66, 0.9, {"brazos": "abajo"})
        il._texto_cairo(ctx, k, x, y + 26, 17, il.TINTA)
    sup.flush()
    Image.frombuffer("RGBA", (sup.get_width(), sup.get_height()), bytes(sup.get_data()), "raw", "BGRA", 0, 1).convert("RGB").save(salida)


if __name__ == "__main__":
    import argparse
    import sys
    ap = argparse.ArgumentParser(prog="sports.reales")
    ap.add_argument("claves", nargs="*", help="solo estas fichas en la hoja")
    ap.add_argument("--hoja", type=Path)
    ap.add_argument("--validar", action="store_true")
    a = ap.parse_args()
    if a.hoja:
        hoja(a.hoja, a.claves)
    faltas = validar()
    print("\n".join(faltas) or f"✓ {len(personas())} personas y {len(equipos())} equipos")
    sys.exit(1 if faltas else 0)
