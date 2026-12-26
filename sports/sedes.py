"""Estadios y lugares reales en el 2D de Enty Sports (pedido de SM, 26 dic: «incluyendo lugares, estadios»).

Las fichas están en `data/sports/sedes.json`. El guion pide el lugar en `dibujo` con `sede`, que va con su `lugar`:

  {"lugar": "estadio", "sede": "azteca", "accion": "patear", "persona": "diego-maradona"}

Un estadio de futbol nuevo se agrega solo con su ficha (niveles de gradas, techo, colores del público e hitos); los
demás lugares llevan además su dibujo en `TIPOS`. Sin anuncios ni marcas.

  python -m sports.sedes --hoja /tmp/sedes.png     dibuja todos los lugares, para revisarlos
  python -m sports.sedes --validar                 revisa las fichas
"""
from __future__ import annotations

import json
import math
import random
from functools import lru_cache
from pathlib import Path

from . import ilustrado as il

W, H = il.W, il.H
RUTA = Path(__file__).resolve().parent.parent / "data" / "sports" / "sedes.json"
FASES = 4                         # cuadros del público brincando; cada uno se dibuja una sola vez
TECHOS = {"", "anillo", "volado", "recto"}
CAMPOS = {"nombre", "alias", "lugar", "noche", "niveles", "curva", "techo", "techo_y", "asientos", "concreto", "publico",
          "sombreros", "hitos", "pista_galgos", "tipo", "referencia"}
PIEDRA, MADERA = (0.80, 0.74, 0.62), (0.62, 0.42, 0.25)


@lru_cache(maxsize=1)
def sedes() -> dict:
    return json.loads(RUTA.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- piezas

def _oscuro(c, k=0.75):
    return tuple(v * k for v in c)


def _cielo(ctx, noche, hasta=0.6):
    if noche:
        il.gradiente_v(ctx, 0, 0, W, H * hasta, (0.05, 0.07, 0.20), (0.15, 0.17, 0.38))
    else:
        il.gradiente_v(ctx, 0, 0, W, H * hasta, (0.42, 0.70, 0.94), (0.80, 0.90, 0.98))


def _poli(ctx, puntos, color, borde=5):
    ctx.new_path()
    for q in puntos:
        ctx.line_to(*q)
    ctx.close_path()
    il.relleno(ctx, color, borde)


def _caja(ctx, x, y, w, h, color, borde=5, r=0):
    ctx.new_path()
    il.rect_r(ctx, x, y, w, h, r) if r else ctx.rectangle(x, y, w, h)
    il.relleno(ctx, color, borde)


def _raya(ctx, puntos, color, ancho):
    ctx.new_path()
    for q in puntos:
        ctx.line_to(*q)
    ctx.set_source_rgb(*color)
    ctx.set_line_width(ancho)
    ctx.stroke()


def _y(y, x, curva):
    """La orilla de una grada: en las esquinas sube, porque el óvalo se acerca a la cámara."""
    u = (x - W / 2) / (W / 2)
    return y * H - curva * H * u * u


def _banda(ctx, y0, y1, curva, color, borde=5):
    xs = [W * k / 24 for k in range(-1, 26)]
    _poli(ctx, [(x, _y(y0, x, curva)) for x in xs] + [(x, _y(y1, x, curva)) for x in reversed(xs)], color, borde)


def _gente(ctx, y0, y1, curva, colores, fase, semilla, tam=15, sombreros=False, x0=0, x1=W):
    """El público de una grada, en filas que siguen su curva."""
    r = random.Random(semilla)
    paso, fila_h = tam * 2.7, tam * 2.35
    filas = max(1, int((y1 - y0) * H / fila_h))
    for f in range(filas):
        for k in range(int((x1 - x0) / paso) + 1):
            x = x0 + k * paso + (paso / 2 if f % 2 else 0) + r.uniform(-3, 3)
            col, piel, falta = r.choice(colores), r.choice(il.PIELES), r.random() < 0.05
            if falta or not x0 + tam * 0.4 <= x <= x1 - tam * 0.4:
                continue
            brinco = max(0.0, math.sin(2 * math.pi * fase / FASES + k * 0.7 + f)) * tam * 0.4
            y = _y(y0, x, curva) + tam * 1.1 + f * fila_h - brinco
            ctx.new_path()
            il.rect_r(ctx, x - tam * 0.95, y + tam * 0.75, tam * 1.9, tam * 1.6, tam * 0.6)
            ctx.set_source_rgb(*col)
            ctx.fill()
            ctx.arc(x, y, tam * 0.78, 0, 2 * math.pi)
            ctx.set_source_rgb(*piel)
            ctx.fill()
            ctx.arc(x, y - tam * 0.12, tam * 0.8, math.pi, 2 * math.pi)
            ctx.set_source_rgb(*((0.32, 0.28, 0.24) if sombreros else r.choice(il.PELOS)))
            ctx.fill()
            if sombreros:
                ctx.rectangle(x - tam * 1.15, y - tam * 0.25, tam * 2.3, tam * 0.26)
                ctx.fill()


def _pasto(ctx, y0=0.58, color=(0.30, 0.68, 0.35), franjas=True):
    il.gradiente_v(ctx, 0, H * y0, W, H * (1 - y0), color, _oscuro(color, 0.8))
    for k in range(1, 8, 2) if franjas else ():
        ctx.rectangle(0, H * (y0 + k * (1 - y0) / 8), W, H * (1 - y0) / 8)
        ctx.set_source_rgba(1, 1, 1, 0.06)
        ctx.fill()
    _raya(ctx, [(0, H * y0), (W, H * y0)], il.TINTA, 6)


def _palmera(ctx, x, piso, alto):
    for color, g in ((il.TINTA, 17), ((0.55, 0.42, 0.30), 9)):
        ctx.move_to(x, piso)
        ctx.curve_to(x + 8, piso - alto * 0.4, x - 6, piso - alto * 0.7, x + 4, piso - alto)
        ctx.set_source_rgb(*color)
        ctx.set_line_width(g)
        ctx.stroke()
    for k in range(7):
        a = math.pi * (1.0 + k / 6)
        px, py = x + 4 + math.cos(a) * alto * 0.24, piso - alto + math.sin(a) * alto * 0.1 + alto * 0.06
        ctx.new_path()
        ctx.move_to(x + 4, piso - alto)
        ctx.curve_to(x + 4 + (px - x) * 0.5, piso - alto * 1.12, px, py - alto * 0.06, px, py + alto * 0.05)
        ctx.curve_to(px, py, x + 4 + (px - x) * 0.4, piso - alto * 1.0, x + 4, piso - alto)
        ctx.close_path()
        il.relleno(ctx, (0.22, 0.50, 0.26), 4)


def _arbol(ctx, x, piso, r, color=(0.27, 0.56, 0.30)):
    il.miembro(ctx, x, piso, x, piso - r, r * 0.22, (0.45, 0.32, 0.22), 4)
    for dx, dy, k in ((-0.5, -1.2, 0.62), (0.5, -1.2, 0.62), (0, -1.75, 0.75)):
        il.circulo(ctx, x + dx * r, piso + dy * r, r * k, color, 5)
    il.circulo(ctx, x, piso - 1.3 * r, r * 0.62, color, 0)


def _pino(ctx, x, piso, alto):
    il.miembro(ctx, x, piso, x, piso - alto * 0.8, alto * 0.035, (0.45, 0.30, 0.20), 4)
    for k, (yy, w) in enumerate(((0.52, 0.17), (0.68, 0.15), (0.84, 0.11))):
        ctx.new_path()
        ctx.save()
        ctx.translate(x + (k % 2 - 0.5) * alto * 0.03, piso - alto * yy)
        ctx.scale(1, 0.62)
        ctx.arc(0, 0, alto * w, 0, 2 * math.pi)
        ctx.restore()
        il.relleno(ctx, (0.16, 0.42, 0.24), 5)


def _reflector(ctx, x, y, piso, ancho=150):
    il.miembro(ctx, x, piso, x, y, 16, (0.62, 0.64, 0.68), 4)
    _caja(ctx, x - ancho / 2, y - 36, ancho, 72, (0.86, 0.87, 0.88), 5, 8)
    for i in range(5):
        for j in range(2):
            il.circulo(ctx, x - ancho / 2 + ancho * (i + 0.5) / 5, y - 17 + 34 * j, 10, (1.0, 0.98, 0.82), 2)


# ---------------------------------------------------------------- hitos que hacen reconocible a un estadio

def _torre_homenajes(ctx):
    """Centenario: la torre alta y delgada que sale de la tribuna, con dos alas de avión y la proa de un barco."""
    x, b, a = W * 0.71, H * 0.44, H * 0.17
    c = (0.90, 0.85, 0.72)
    _poli(ctx, [(x - 52, b), (x - 34, a), (x + 34, a), (x + 52, b)], c, 6)
    for k in range(9):                          # las ventanas, una por cada franja de la bandera
        y = a + 60 + k * (b - a - 190) / 9
        _caja(ctx, x - 13, y, 26, 24, (0.35, 0.45, 0.58), 3)
    for k in range(3):
        _caja(ctx, x - 46 + k * 9, a - 22 - k * 20, 92 - k * 18, 22, c, 5)
    il.miembro(ctx, x, a - 82, x, a - 170, 7, (0.6, 0.6, 0.62), 3)
    ctx.new_path()
    ctx.rectangle(x + 4, a - 168, 74, 46)
    il.relleno(ctx, (0.98, 0.98, 0.98), 4)
    for k in (1, 3):
        ctx.rectangle(x + 8, a - 168 + k * 10, 66, 8)
        ctx.set_source_rgb(0.20, 0.42, 0.75)
        ctx.fill()
    for lado in (-1, 1):                        # las alas
        _poli(ctx, [(x + lado * 40, b - 110), (x + lado * 178, b - 136), (x + lado * 178, b - 112), (x + lado * 42, b - 62)], c, 5)
    _poli(ctx, [(x - 74, b - 56), (x + 74, b - 56), (x + 26, b + 8), (x - 26, b + 8)], _oscuro(c, 0.88), 5)


def _torres_gemelas(ctx):
    for x in (W * 0.24, W * 0.76):
        c, b = (0.95, 0.94, 0.90), H * 0.36
        _caja(ctx, x - 78, b - 210, 156, 210, c, 6)
        for k in range(3):
            _caja(ctx, x - 52 + k * 40, b - 160, 24, 90, (0.55, 0.62, 0.70), 3, 8)
        _caja(ctx, x - 90, b - 232, 180, 26, c, 5)
        _caja(ctx, x - 56, b - 270, 112, 40, c, 5)
        ctx.new_path()
        ctx.arc(x, b - 270, 50, math.pi, 2 * math.pi)
        ctx.close_path()
        il.relleno(ctx, c, 6)
        il.miembro(ctx, x, b - 320, x, b - 410, 6, (0.75, 0.75, 0.78), 3)
        _poli(ctx, [(x + 3, b - 408), (x + 70, b - 398), (x + 3, b - 366)], (0.85, 0.18, 0.2), 4)


def _arco_wembley(ctx):
    for color, g in ((il.TINTA, 34), ((0.97, 0.97, 0.99), 24)):
        ctx.move_to(-20, H * 0.29)
        ctx.curve_to(W * 0.2, H * 0.04, W * 0.8, H * 0.04, W + 20, H * 0.29)
        ctx.set_source_rgb(*color)
        ctx.set_line_width(g)
        ctx.stroke()
    for k in range(9):                          # los cables que sostienen el techo
        x = W * (0.1 + 0.1 * k)
        u = (x / W - 0.5) * 2
        _raya(ctx, [(x, H * (0.105 + 0.15 * u * u)), (x + (k - 4) * 10, H * 0.28)], (0.85, 0.87, 0.92), 3)


def _tribuna_aguas(ctx):
    """La tribuna principal de los estadios ingleses viejos: techo de lámina a dos aguas con su frontón."""
    y = H * 0.40
    _caja(ctx, W * 0.10, y, W * 0.80, H * 0.075, (0.30, 0.30, 0.34), 5)
    _gente(ctx, 0.408, 0.47, 0, [(0.36, 0.34, 0.36), (0.45, 0.38, 0.32), (0.55, 0.54, 0.52)], 0, 5, 13, True, W * 0.11, W * 0.89)
    _poli(ctx, [(W * 0.05, y + 8), (W * 0.14, y - 92), (W * 0.86, y - 92), (W * 0.95, y + 8)], (0.47, 0.50, 0.50), 6)
    for k in range(1, 16):
        _raya(ctx, [(W * (0.05 + 0.9 * k / 16), y + 4), (W * (0.14 + 0.72 * k / 16), y - 88)], (0.38, 0.41, 0.42), 3)
    _poli(ctx, [(W * 0.40, y + 6), (W * 0.5, y - 130), (W * 0.60, y + 6)], (0.86, 0.84, 0.76), 6)
    il.circulo(ctx, W * 0.5, y - 48, 27, (0.97, 0.96, 0.92), 5)
    _raya(ctx, [(W * 0.5, y - 66), (W * 0.5, y - 48), (W * 0.5 + 13, y - 42)], il.TINTA, 4)
    for k in range(7):
        x = W * (0.13 + 0.74 * k / 6)
        il.miembro(ctx, x, y + 8, x, H * 0.475, 7, (0.80, 0.80, 0.78), 3)


HITOS = {"torre_homenajes": _torre_homenajes, "torres_gemelas": _torres_gemelas, "arco_wembley": _arco_wembley,
         "tribuna_aguas": _tribuna_aguas}


# ---------------------------------------------------------------- estadios de futbol, armados con su ficha

def _estadio(ctx, f, fase, noche):
    curva, concreto, asientos = f.get("curva", 0.03), il.hx(f["concreto"]), il.hx(f["asientos"])
    colores = [il.hx(c) for c in f["publico"]]
    if noche:                                   # de noche las gradas quedan un poco más oscuras que la cancha
        concreto, asientos = _oscuro(concreto, 0.8), _oscuro(asientos, 0.8)
        colores = [_oscuro(c, 0.86) for c in colores]
    _cielo(ctx, noche)
    for h in f.get("hitos", []):
        if h != "tribuna_aguas":
            HITOS[h](ctx)
    niveles = f["niveles"]
    for i in range(len(niveles) - 1, -1, -1):   # del más alto al más bajo
        y0, y1 = niveles[i]
        abajo = niveles[i - 1][0] if i else 0.6
        _banda(ctx, y0 - 0.008, abajo + 0.01, curva, concreto)
        _banda(ctx, y0, y1, curva, asientos, 3)
        _gente(ctx, y0, y1, curva, colores, fase, 11 + i, 17 - 1.6 * i, f.get("sombreros", False))
        if i:                                   # la sombra bajo el balcón y su barda
            _banda(ctx, y1 + 0.012, abajo, curva, (0.15, 0.15, 0.20), 0)
            _banda(ctx, y1, y1 + 0.013, curva, concreto, 4)
    if "tribuna_aguas" in f.get("hitos", []):
        _tribuna_aguas(ctx)
    techo, alto = f.get("techo", ""), niveles[-1][0]
    if techo == "anillo":                       # enorme, oscuro por abajo y con costillas de concreto
        _banda(ctx, alto - 0.085, alto - 0.012, curva * 0.9, (0.30, 0.29, 0.32), 6)
        for k in range(19):
            x = W * k / 18
            x2 = W / 2 + (x - W / 2) * 0.82
            _raya(ctx, [(x2, _y(alto - 0.083, x2, curva * 0.9)), (x, _y(alto - 0.013, x, curva * 0.9))], (0.62, 0.60, 0.57), 7)
        _banda(ctx, alto - 0.094, alto - 0.080, curva * 0.9, (0.78, 0.76, 0.70), 5)
    elif techo in ("volado", "recto"):
        c2, y = 0 if techo == "recto" else curva, f["techo_y"]
        _banda(ctx, y, y + 0.030, c2, _oscuro(concreto, 0.92), 6)
        _banda(ctx, y + 0.030, y + 0.042, c2, _oscuro(concreto, 0.5), 4)
        for k in range(1, 14):
            x = W * k / 14
            _raya(ctx, [(x, _y(y + 0.002, x, c2)), (x, _y(y + 0.028, x, c2))], _oscuro(concreto, 0.72), 4)
        if techo == "recto":
            for k in range(5):
                x = W * (0.1 + 0.2 * k)
                il.miembro(ctx, x, H * (y + 0.042), x, H * niveles[0][0], 9, (0.82, 0.82, 0.80), 3)
    if noche:
        y = f.get("techo_y", alto - 0.02)
        for k in range(9):                      # las lámparas de la orilla del techo
            x = W * (0.06 + 0.11 * k)
            yy = _y(y + (0.036 if techo else -0.02), x, curva)
            g = il.cairo.RadialGradient(x, yy, 4, x, yy, 70)
            g.add_color_stop_rgba(0, 1, 1, 0.9, 0.75)
            g.add_color_stop_rgba(1, 1, 1, 0.9, 0)
            ctx.arc(x, yy, 70, 0, 2 * math.pi)
            ctx.set_source(g)
            ctx.fill()
    if f.get("pista_galgos"):
        _banda(ctx, 0.552, 0.60, 0.0, (0.66, 0.55, 0.40), 5)
        for k in range(28):
            _raya(ctx, [(W * k / 27, H * 0.545), (W * k / 27, H * 0.562)], (0.95, 0.95, 0.92), 5)
        _raya(ctx, [(0, H * 0.546), (W, H * 0.546)], (0.95, 0.95, 0.92), 5)
    else:
        _caja(ctx, -10, H * 0.567, W + 20, H * 0.016, _oscuro(concreto, 0.9), 4)
    _pasto(ctx)


# ---------------------------------------------------------------- beisbol

def _campo_beisbol(ctx):
    """El cuadro de tierra, igual que en `fondo_diamante`."""
    _pasto(ctx, 0.55, (0.36, 0.72, 0.36), False)
    _poli(ctx, [(W / 2, H * 0.6), (W * 1.05, H * 0.8), (W / 2, H * 1.05), (-W * 0.05, H * 0.8)], (0.80, 0.58, 0.38), 6)
    _poli(ctx, [(W / 2, H * 0.66), (W * 0.86, H * 0.8), (W / 2, H * 0.97), (W * 0.14, H * 0.8)], (0.36, 0.72, 0.36), 5)
    for bx, by in ((W / 2, H * 0.66), (W * 0.86, H * 0.8), (W * 0.14, H * 0.8)):
        _caja(ctx, bx - 25, by - 25, 50, 50, (1, 1, 1), 4)


def _dodger(ctx, f, fase, noche):
    _cielo(ctx, noche)
    for color, base, alto, n in (((0.60, 0.66, 0.76), 0.40, 0.085, 5), ((0.55, 0.62, 0.45), 0.42, 0.045, 7)):   # cerros
        ctx.new_path()
        ctx.move_to(-20, H * base)
        for k in range(n * 2 + 1):
            ctx.line_to(W * k / (n * 2), H * (base - alto * (0.95 if k % 2 else 0.45) * (0.75 + 0.25 * math.sin(k * 2.1))))
        ctx.line_to(W + 20, H * base)
        ctx.line_to(W + 20, H * 0.5)
        ctx.line_to(-20, H * 0.5)
        ctx.close_path()
        il.relleno(ctx, color, 5)
    for x, a in ((0.05, 250), (0.13, 300), (0.40, 270), (0.47, 320), (0.54, 280), (0.60, 310), (0.88, 290), (0.96, 250)):
        _palmera(ctx, W * x, H * 0.45, a)
    for x in (W * 0.25, W * 0.75):              # los dos marcadores de seis lados
        for dx in (-70, 70):
            il.miembro(ctx, x + dx, H * 0.45, x + dx, H * 0.36, 14, (0.75, 0.77, 0.80), 4)
        y, w, h = H * 0.335, 180, 82
        _poli(ctx, [(x - w, y), (x - w * 0.72, y - h), (x + w * 0.72, y - h), (x + w, y), (x + w * 0.72, y + h), (x - w * 0.72, y + h)],
              (0.13, 0.27, 0.52), 8)
        for k in range(3):
            _raya(ctx, [(x - w * 0.6, y - 36 + 36 * k), (x + w * 0.6, y - 36 + 36 * k)], (0.95, 0.88, 0.55), 8)
    colores = [il.hx(c) for c in f["publico"]]
    for x0, x1 in ((-10, W * 0.46), (W * 0.54, W + 10)):      # los pabellones con techo en zigzag
        _caja(ctx, x0, H * 0.455, x1 - x0, H * 0.082, (0.92, 0.78, 0.42), 5)
        _gente(ctx, 0.462, 0.535, 0, colores, fase, 3, 14, False, max(x0, 0), min(x1, W))
        n = 6
        paso = (x1 - x0) / n
        arriba = [(x0 + paso * k / 2, H * (0.428 if k % 2 else 0.448)) for k in range(2 * n + 1)]
        _poli(ctx, arriba + [(x, y + 24) for x, y in reversed(arriba)], (0.96, 0.96, 0.95), 5)
        for k in range(n + 1):
            il.miembro(ctx, x0 + paso * k, H * 0.462, x0 + paso * k, H * 0.53, 6, (0.90, 0.90, 0.90), 3)
    _caja(ctx, W * 0.46, H * 0.475, W * 0.08, H * 0.06, (0.12, 0.30, 0.22), 5)
    _caja(ctx, -10, H * 0.532, W + 20, H * 0.022, (0.12, 0.35, 0.66), 5)
    _campo_beisbol(ctx)


def _yankee(ctx, f, fase, noche):
    _cielo(ctx, noche)
    colores = [il.hx(c) for c in f["publico"]]
    for i, (y0, y1) in enumerate(((0.30, 0.375), (0.405, 0.455), (0.482, 0.535))):
        _banda(ctx, y0 - 0.008, 0.56, 0.01, (0.88, 0.89, 0.90))
        _banda(ctx, y0, y1, 0.01, (0.13, 0.22, 0.42), 3)
        _gente(ctx, y0, y1, 0.01, colores, fase, 20 + i, 13 + i)
    _banda(ctx, 0.225, 0.243, 0.01, (0.98, 0.98, 0.98), 6)
    for k in range(-1, 13):                     # el friso: arcos blancos con el cielo atrás
        x, a = W * (k + 0.5) / 12, W / 12
        y = _y(0.243, x, 0.01)
        ctx.new_path()
        ctx.rectangle(x - a / 2, y - 3, a, 62)
        ctx.new_sub_path()
        ctx.arc(x, y + 62, a * 0.40, math.pi, 2 * math.pi)
        ctx.close_path()
        ctx.set_fill_rule(il.cairo.FILL_RULE_EVEN_ODD)
        il.relleno(ctx, (0.98, 0.98, 0.98), 4)
        ctx.set_fill_rule(il.cairo.FILL_RULE_WINDING)
    _caja(ctx, -10, H * 0.532, W + 20, H * 0.022, (0.13, 0.22, 0.42), 5)
    _campo_beisbol(ctx)


def _campo_siglo_xix(ctx, f, fase, noche):
    _cielo(ctx, noche)
    for k in range(9):
        _arbol(ctx, W * (0.02 + 0.12 * k), H * 0.505, 62 + 18 * (k % 3))
    _gente(ctx, 0.485, 0.535, 0, [il.hx(c) for c in f["publico"]], fase, 8, 18, True)
    for k in range(20):                         # la cerca
        _caja(ctx, W * k / 19.5 - 14, H * 0.522, 30, H * 0.032, (0.90, 0.88, 0.80), 4)
    _campo_beisbol(ctx)


# ---------------------------------------------------------------- golf

def _links(ctx, f, fase, noche, mar=True):
    _cielo(ctx, noche)
    if mar:
        il.gradiente_v(ctx, 0, H * 0.50, W, H * 0.06, (0.28, 0.50, 0.68), (0.40, 0.62, 0.76))
        for k, x in enumerate((0.12, 0.40, 0.78)):
            _raya(ctx, [(W * x, H * (0.515 + 0.008 * k)), (W * x + 130, H * (0.515 + 0.008 * k))], (0.85, 0.93, 0.97), 5)
    for k, (x, r) in enumerate(((0.05, 190), (0.34, 150), (0.62, 210), (0.95, 180))):      # dunas con pasto seco
        ctx.new_path()
        ctx.save()
        ctx.translate(W * x, H * 0.585)
        ctx.scale(1, 0.45)
        ctx.arc(0, 0, r, math.pi, 2 * math.pi)
        ctx.restore()
        ctx.close_path()
        il.relleno(ctx, (0.74, 0.70, 0.44) if k % 2 else (0.66, 0.68, 0.42), 5)
        for j in range(-3, 4):
            px = W * x + j * r * 0.2
            _raya(ctx, [(px, H * 0.572), (px + 8, H * 0.572 - 28)], (0.56, 0.54, 0.30), 4)
    _pasto(ctx, 0.58, (0.52, 0.72, 0.38), False)
    _trampa(ctx, W * 0.16, H * 0.655, 120)


def _trampa(ctx, x, y, r):
    ctx.new_path()
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(1, 0.32)
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.restore()
    il.relleno(ctx, (0.93, 0.84, 0.62), 5)


def _edificio(ctx, x, piso, w, alto, color, pisos, ventanas, techo=(0.35, 0.36, 0.42), agua=50):
    _caja(ctx, x, piso - alto, w, alto, color, 5)
    if agua:
        _poli(ctx, [(x - 6, piso - alto), (x + w * 0.12, piso - alto - agua), (x + w * 0.88, piso - alto - agua), (x + w + 6, piso - alto)], techo, 5)
    for i in range(pisos):
        for j in range(ventanas):
            vx, vy = x + w * (j + 0.5) / ventanas, piso - alto + alto * (i + 0.22) / pisos
            _caja(ctx, vx - 9, vy, 18, alto / pisos * 0.5, (0.60, 0.74, 0.86), 3)


def _st_andrews(ctx, f, fase, noche):
    _cielo(ctx, noche)
    piso, gris = H * 0.565, (0.70, 0.66, 0.58)
    il.gradiente_v(ctx, 0, H * 0.53, W * 0.3, H * 0.05, (0.30, 0.52, 0.68), (0.42, 0.62, 0.74))     # la bahía
    _edificio(ctx, W * 0.80, piso, W * 0.24, 170, (0.62, 0.58, 0.52), 3, 5)
    _poli(ctx, [(W * 0.90, piso - 215), (W * 0.93, piso - 340), (W * 0.96, piso - 215)], (0.45, 0.46, 0.50), 5)     # la torre del pueblo
    _edificio(ctx, W * 0.66, piso, W * 0.15, 205, (0.66, 0.60, 0.53), 4, 4)
    _edificio(ctx, W * 0.505, piso, W * 0.15, 265, (0.70, 0.34, 0.26), 5, 5, (0.32, 0.33, 0.38), 34)               # Hamilton, de piedra roja
    ctx.new_path()
    ctx.arc(W * 0.545, piso - 299, 30, math.pi, 2 * math.pi)
    ctx.close_path()
    il.relleno(ctx, (0.55, 0.72, 0.66), 5)
    # la casa club: dos pisos de piedra gris, balaustrada, reloj y el mirador al frente
    _edificio(ctx, W * 0.14, piso, W * 0.34, 165, gris, 2, 9, agua=0)
    _caja(ctx, W * 0.13, piso - 182, W * 0.36, 20, _oscuro(gris, 1.12), 4)
    for k in range(4):
        _caja(ctx, W * (0.17 + 0.09 * k), piso - 226, 26, 44, _oscuro(gris, 0.9), 4)
    _poli(ctx, [(W * 0.27, piso - 180), (W * 0.31, piso - 232), (W * 0.35, piso - 180)], gris, 5)
    il.circulo(ctx, W * 0.31, piso - 200, 14, (0.98, 0.98, 0.95), 3)
    _caja(ctx, W * 0.235, piso - 92, W * 0.15, 92, _oscuro(gris, 1.1), 5)
    for k in range(4):
        _caja(ctx, W * 0.247 + k * W * 0.034, piso - 74, 24, 56, (0.55, 0.70, 0.84), 3)
    for k in range(24):                         # la cerquita blanca
        _raya(ctx, [(W * k / 23, piso - 2), (W * k / 23, piso - 24)], (0.98, 0.98, 0.98), 6)
    _raya(ctx, [(0, piso - 22), (W, piso - 22)], (0.98, 0.98, 0.98), 5)
    _pasto(ctx, 0.565, (0.52, 0.74, 0.36), False)
    # el puente Swilcan, de piedra, sobre el arroyo
    _poli(ctx, [(W * 0.45, H * 0.632), (W + 20, H * 0.655), (W + 20, H * 0.685), (W * 0.45, H * 0.645)], (0.32, 0.55, 0.68), 4)
    x, y, w = W * 0.74, H * 0.655, 190
    ctx.new_path()
    ctx.move_to(x - w, y + 12)
    ctx.curve_to(x - w * 0.5, y - 62, x + w * 0.5, y - 62, x + w, y + 12)
    ctx.line_to(x + w * 0.62, y + 26)
    ctx.curve_to(x + w * 0.4, y - 22, x - w * 0.4, y - 22, x - w * 0.62, y + 26)
    ctx.close_path()
    il.relleno(ctx, (0.68, 0.64, 0.56), 7)
    for k in range(-4, 5):
        px = x + k * w * 0.18
        py = y - 42 + (k * k) * 3.0
        _raya(ctx, [(px, py + 4), (px + k * 1.5, py + 26)], (0.45, 0.42, 0.37), 4)


def _augusta(ctx, f, fase, noche):
    _cielo(ctx, noche)
    for k in range(11):
        _pino(ctx, W * (0.02 + 0.098 * k), H * 0.56, 430 + 90 * ((k * 5) % 4))
    r = random.Random(4)
    for k in range(60):                         # azaleas
        il.circulo(ctx, r.uniform(0, W), H * r.uniform(0.535, 0.572), r.uniform(16, 27),
                   r.choice([(0.93, 0.35, 0.60), (0.98, 0.55, 0.72), (0.85, 0.22, 0.45), (0.98, 0.98, 0.98)]), 3)
    _pasto(ctx, 0.58, (0.33, 0.74, 0.36), False)
    ctx.new_path()                              # el estanque y su puente de piedra
    ctx.save()
    ctx.translate(W * 0.22, H * 0.645)
    ctx.scale(1, 0.24)
    ctx.arc(0, 0, 290, 0, 2 * math.pi)
    ctx.restore()
    il.relleno(ctx, (0.26, 0.48, 0.60), 5)
    ctx.new_path()
    ctx.move_to(W * 0.02, H * 0.64)
    ctx.curve_to(W * 0.1, H * 0.612, W * 0.3, H * 0.612, W * 0.40, H * 0.64)
    ctx.line_to(W * 0.36, H * 0.652)
    ctx.curve_to(W * 0.28, H * 0.63, W * 0.13, H * 0.63, W * 0.06, H * 0.652)
    ctx.close_path()
    il.relleno(ctx, (0.74, 0.70, 0.62), 5)


# ---------------------------------------------------------------- tenis

def _cancha_tenis(ctx, dentro, fuera, y0=0.55):
    il.gradiente_v(ctx, 0, H * y0, W, H * (1 - y0), fuera, _oscuro(fuera, 0.85))
    _raya(ctx, [(0, H * y0), (W, H * y0)], il.TINTA, 6)
    puntos = [(W * 0.1, H * 0.95), (W * 0.3, H * 0.6), (W * 0.7, H * 0.6), (W * 0.9, H * 0.95)]
    _poli(ctx, puntos, dentro, 0)
    _raya(ctx, puntos + [puntos[0]], (1, 1, 1), 8)
    for u in (0.13, 0.87):                      # las líneas de los costados, para individuales
        _raya(ctx, [(W * (0.1 + 0.8 * u), H * 0.95), (W * (0.3 + 0.4 * u), H * 0.6)], (1, 1, 1), 6)
    _raya(ctx, [(W * 0.225, H * 0.80), (W * 0.775, H * 0.80)], (1, 1, 1), 6)
    _raya(ctx, [(W * 0.5, H * 0.80), (W * 0.5, H * 0.66)], (1, 1, 1), 6)
    ctx.rectangle(W * 0.05, H * 0.66, W * 0.9, 90)
    ctx.set_source_rgba(0.08, 0.08, 0.12, 0.28)
    ctx.fill()
    for k in range(0, int(W * 0.9), 26):
        _raya(ctx, [(W * 0.05 + k, H * 0.66), (W * 0.05 + k, H * 0.66 + 90)], (0.25, 0.26, 0.32), 2)
    ctx.rectangle(W * 0.05, H * 0.66 - 8, W * 0.9, 16)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()


def _ashe(ctx, f, fase, noche):
    _cielo(ctx, noche)
    colores = [il.hx(c) for c in f["publico"]]
    for i, (y0, y1) in enumerate(((0.235, 0.35), (0.385, 0.435), (0.462, 0.522))):
        _banda(ctx, y0 - 0.008, 0.56, 0.05, (0.80, 0.83, 0.88))
        _banda(ctx, y0, y1, 0.05, (0.16, 0.34, 0.66), 3)
        _gente(ctx, y0, y1, 0.05, colores, fase, 30 + i, 13 + i)
        _banda(ctx, y1, y1 + 0.012, 0.05, (0.93, 0.94, 0.96), 4)
    _banda(ctx, 0.165, 0.198, 0.05, (0.95, 0.96, 0.98), 6)          # el techo blanco, abierto, con su armadura
    _banda(ctx, 0.198, 0.222, 0.05, (0.72, 0.76, 0.82), 4)
    for k in range(17):
        x, x2 = W * k / 16, W * (k + 0.5) / 16
        _raya(ctx, [(x, _y(0.198, x, 0.05)), (x2, _y(0.222, x2, 0.05)), (x + W / 16, _y(0.198, x + W / 16, 0.05))], (0.97, 0.97, 0.99), 6)
    _caja(ctx, -10, H * 0.52, W + 20, H * 0.032, (0.10, 0.22, 0.44), 5)
    _cancha_tenis(ctx, (0.21, 0.42, 0.72), (0.36, 0.60, 0.40))


def _wimbledon(ctx, f, fase, noche):
    _cielo(ctx, noche)
    colores, verde = [il.hx(c) for c in f["publico"]], (0.10, 0.32, 0.20)
    _banda(ctx, 0.27, 0.56, 0.02, verde)
    for i, (y0, y1) in enumerate(((0.31, 0.405), (0.435, 0.515))):
        _gente(ctx, y0, y1, 0.02, colores, fase, 40 + i, 15 + i)
        _banda(ctx, y1 + 0.003, y1 + 0.016, 0.02, _oscuro(verde, 1.25), 4)
    _banda(ctx, 0.235, 0.29, 0.02, _oscuro(verde, 0.8), 6)
    _banda(ctx, 0.222, 0.238, 0.02, (0.93, 0.94, 0.92), 5)
    _caja(ctx, -10, H * 0.522, W + 20, H * 0.03, verde, 5)
    _cancha_tenis(ctx, (0.42, 0.70, 0.33), (0.38, 0.65, 0.31))


def _roland(ctx, f, fase, noche):
    _cielo(ctx, noche)
    colores = [il.hx(c) for c in f["publico"]]
    for i, (y0, y1) in enumerate(((0.28, 0.375), (0.42, 0.512))):
        _banda(ctx, y0 - 0.01, 0.56, 0.035, (0.86, 0.84, 0.79))
        _banda(ctx, y0, y1, 0.035, (0.62, 0.42, 0.28), 3)
        _gente(ctx, y0, y1, 0.035, colores, fase, 50 + i, 15 + i)
    _caja(ctx, -10, H * 0.518, W + 20, H * 0.034, (0.10, 0.36, 0.28), 5)
    _cancha_tenis(ctx, (0.82, 0.44, 0.25), (0.78, 0.41, 0.23))


# ---------------------------------------------------------------- otros

def _springfield(ctx, f, fase, noche):
    il.gradiente_v(ctx, 0, 0, W, H * 0.6, (0.78, 0.70, 0.56), (0.70, 0.60, 0.46))
    for k in range(5):                          # ladrillo a la vista entre ventanas altas
        x = W * (0.02 + 0.2 * k)
        _caja(ctx, x + 14, H * 0.13, 172, H * 0.19, (0.72, 0.84, 0.92), 6, 60)
        _raya(ctx, [(x + 100, H * 0.13), (x + 100, H * 0.32)], il.TINTA, 5)
        _raya(ctx, [(x + 14, H * 0.225), (x + 186, H * 0.225)], il.TINTA, 5)
    _caja(ctx, -10, H * 0.405, W + 20, H * 0.022, MADERA, 6)                      # el balcón con su barandal
    ctx.rectangle(0, H * 0.427, W, H * 0.018)
    ctx.set_source_rgba(0.2, 0.12, 0.08, 0.35)
    ctx.fill()
    for k in range(28):
        il.miembro(ctx, W * k / 27, H * 0.405, W * k / 27, H * 0.352, 8, (0.80, 0.62, 0.40), 3)
    _caja(ctx, -10, H * 0.342, W + 20, H * 0.012, _oscuro(MADERA, 1.1), 5)
    for k in range(6):                          # espalderas de gimnasia
        _raya(ctx, [(W * 0.04, H * (0.46 + 0.02 * k)), (W * 0.24, H * (0.46 + 0.02 * k))], _oscuro(MADERA, 0.85), 9)
    for x in (0.04, 0.24):
        _raya(ctx, [(W * x, H * 0.445), (W * x, H * 0.6)], _oscuro(MADERA, 0.85), 12)
    x, y = W * 0.80, H * 0.408                  # la canasta de duraznos, clavada en el barandal
    _poli(ctx, [(x - 92, y - 14), (x + 92, y - 14), (x + 66, y + 118), (x - 66, y + 118)], (0.88, 0.68, 0.38), 7)
    for k in range(-3, 4):
        _raya(ctx, [(x + k * 24, y - 10), (x + k * 18, y + 114)], (0.66, 0.46, 0.22), 5)
    for yy, w in ((-20, 100), (44, 84), (104, 72)):
        _caja(ctx, x - w, y + yy, 2 * w, 18, (0.76, 0.54, 0.28), 5, 6)
    il.gradiente_v(ctx, 0, H * 0.6, W, H * 0.4, (0.74, 0.52, 0.31), (0.62, 0.42, 0.24))
    for k in range(-4, 16):
        _raya(ctx, [(W * k / 11, H * 0.6), (W * k / 11 + (k - 5.5) * 60, H)], (0.52, 0.35, 0.20), 4)
    _raya(ctx, [(0, H * 0.6), (W, H * 0.6)], il.TINTA, 6)


def _alberca68(ctx, f, fase, noche):
    il.gradiente_v(ctx, 0, 0, W, H * 0.45, (0.66, 0.68, 0.70), (0.84, 0.84, 0.82))
    for k in range(9):                          # el techo cuelga: más bajo al centro
        yy = 0.02 + 0.022 * k
        ctx.move_to(-10, H * (yy - 0.02))
        ctx.curve_to(W * 0.3, H * (yy + 0.03), W * 0.7, H * (yy + 0.03), W + 10, H * (yy - 0.02))
        ctx.set_source_rgb(0.46, 0.48, 0.52)
        ctx.set_line_width(6)
        ctx.stroke()
    _banda(ctx, 0.155, 0.225, 0.012, (0.62, 0.36, 0.26))                          # la pared de ladrillo
    _banda(ctx, 0.215, 0.41, 0.012, (0.72, 0.71, 0.68))
    _gente(ctx, 0.222, 0.395, 0.012, [il.hx(c) for c in f["publico"]], fase, 60, 15)
    for x in (0.2, 0.5, 0.8):                   # los pasillos de las gradas
        _poli(ctx, [(W * x - 13, H * 0.222), (W * x + 13, H * 0.222), (W * x + 18, H * 0.405), (W * x - 18, H * 0.405)], (0.80, 0.79, 0.76), 3)
    _caja(ctx, -10, H * 0.402, W + 20, H * 0.03, (0.68, 0.40, 0.30), 5)           # el muro
    il.gradiente_v(ctx, 0, H * 0.432, W, H * 0.02, (0.86, 0.84, 0.78), (0.80, 0.78, 0.72))
    il.gradiente_v(ctx, 0, H * 0.45, W, H * 0.55, (0.24, 0.66, 0.86), (0.12, 0.48, 0.74))
    _raya(ctx, [(0, H * 0.45), (W, H * 0.45)], il.TINTA, 7)
    for k in range(1, 5):                       # corcheras azules y blancas
        y = H * 0.45 + k * H * 0.11
        for j in range(0, W + 40, 40):
            _caja(ctx, j - 20, y - 10, 40, 20, (0.16, 0.30, 0.68) if (j // 40) % 3 else (0.98, 0.98, 0.98), 3, 8)
    _raya(ctx, [(0, H * 0.375), (W, H * 0.375)], (0.95, 0.95, 0.95), 4)           # las banderitas de espalda
    for k in range(20):
        x = W * k / 19
        _poli(ctx, [(x - 20, H * 0.375), (x + 20, H * 0.375), (x, H * 0.398)], [(0.88, 0.2, 0.25), (1, 1, 1), (0.15, 0.55, 0.32)][k % 3], 3)


def _paris(ctx, f, fase, noche):
    _cielo(ctx, noche)
    x = W * 0.155                               # la Torre Eiffel, a lo lejos
    ctx.new_path()
    ctx.move_to(x - 88, H * 0.53)
    ctx.curve_to(x - 40, H * 0.44, x - 16, H * 0.36, x - 6, H * 0.255)
    ctx.line_to(x + 6, H * 0.255)
    ctx.curve_to(x + 16, H * 0.36, x + 40, H * 0.44, x + 88, H * 0.53)
    ctx.line_to(x + 44, H * 0.53)
    ctx.curve_to(x + 28, H * 0.488, x - 28, H * 0.488, x - 44, H * 0.53)
    ctx.close_path()
    il.relleno(ctx, (0.60, 0.50, 0.42), 5)
    for y, w in ((0.478, 60), (0.408, 32)):
        _caja(ctx, x - w, H * y, 2 * w, 15, (0.50, 0.41, 0.34), 4)
    for lado in (-1, 1):                        # edificios de piedra con techo gris
        for k in range(2):
            bx = W * 0.5 + lado * W * (0.27 + 0.17 * k) - (W * 0.17 if lado < 0 else 0)
            if lado > 0:              # a la izquierda se ve la torre
                _edificio(ctx, bx, H * 0.56, W * 0.17, 330 + 60 * k, (0.90, 0.85, 0.74), 5, 4, (0.45, 0.50, 0.58), 62)
    il.arco_triunfo(ctx, W * 0.5, H * 0.56, 350)
    for lado in (-1, 1):                        # los árboles de la avenida, más grandes hacia la cámara
        for k in range(5):
            _arbol(ctx, W * 0.5 + lado * W * (0.21 + 0.085 * k), H * (0.572 + 0.011 * k), 40 + 14 * k, (0.24, 0.52, 0.28))
    _caja(ctx, -10, H * 0.61, W + 20, H * 0.1, (0.80, 0.77, 0.70), 5)
    _gente(ctx, 0.60, 0.672, 0, [il.hx(c) for c in f["publico"]], fase, 70, 21)
    _caja(ctx, -10, H * 0.672, W + 20, H * 0.034, (0.90, 0.90, 0.92), 5)          # la valla
    for k in range(30):
        _raya(ctx, [(W * k / 29, H * 0.676), (W * k / 29, H * 0.702)], (0.60, 0.62, 0.68), 4)
    il.gradiente_v(ctx, 0, H * 0.9, W, H * 0.1, (0.74, 0.71, 0.65), (0.66, 0.63, 0.57))


def _pista_roja(ctx, color):
    _pasto(ctx, 0.58, (0.30, 0.66, 0.36), False)
    _caja(ctx, -10, H * 0.62, W + 20, H * 0.3, color, 6)
    for k in range(1, 5):
        _raya(ctx, [(0, H * (0.62 + 0.06 * k)), (W, H * (0.62 + 0.06 * k))], (1, 1, 1), 5)


def _hayward(ctx, f, fase, noche):
    _cielo(ctx, noche)
    colores, c = [il.hx(q) for q in f["publico"]], 0.03
    _caja(ctx, W * 0.80, H * 0.13, 96, H * 0.24, (0.74, 0.76, 0.79), 6)           # la torre, gris
    for k in range(6):
        _raya(ctx, [(W * 0.80, H * (0.15 + 0.035 * k)), (W * 0.80 + 96, H * (0.165 + 0.035 * k))], (0.52, 0.55, 0.60), 5)
    for i, (y0, y1) in enumerate(((0.36, 0.445), (0.475, 0.56))):
        _banda(ctx, y0 - 0.008, 0.60, c, (0.86, 0.87, 0.86))
        _banda(ctx, y0, y1, c, (0.14, 0.42, 0.26), 3)
        _gente(ctx, y0, y1, c, colores, fase, 80 + i, 15 + i)
    _banda(ctx, 0.245, 0.335, c, (0.86, 0.93, 0.97), 6)                           # el techo claro y sus costillas de madera
    for k in range(-1, 11):
        x = W * (k + 0.5) / 10
        ctx.new_path()
        ctx.move_to(x - 13, _y(0.247, x, c))
        ctx.curve_to(x - 13, _y(0.30, x, c), x - 26, _y(0.33, x, c), x - 58, _y(0.336, x, c))
        ctx.line_to(x + 58, _y(0.336, x, c))
        ctx.curve_to(x + 26, _y(0.33, x, c), x + 13, _y(0.30, x, c), x + 13, _y(0.247, x, c))
        ctx.close_path()
        il.relleno(ctx, (0.84, 0.62, 0.38), 4)
    _pista_roja(ctx, (0.72, 0.27, 0.25))


def _jahn(ctx, f, fase, noche):
    _cielo(ctx, noche)
    for x, d in ((0.16, 40), (0.84, -40)):                                        # torres de luz inclinadas hacia la cancha
        il.miembro(ctx, W * x, H * 0.45, W * x + d, H * 0.19, 20, (0.70, 0.72, 0.75), 5)
        _reflector(ctx, W * x + d, H * 0.18, H * 0.2, 180)
    for k in range(10):
        _arbol(ctx, W * (0.02 + 0.107 * k), H * 0.46, 48 + 12 * (k % 3))
    _banda(ctx, 0.445, 0.60, 0.02, (0.80, 0.79, 0.75))
    _gente(ctx, 0.455, 0.56, 0.02, [il.hx(c) for c in f["publico"]], fase, 90, 16)
    _pista_roja(ctx, (0.66, 0.31, 0.24))


TIPOS = {"dodger": _dodger, "yankee": _yankee, "campo_siglo_xix": _campo_siglo_xix, "links": _links,
         "st_andrews": _st_andrews, "augusta": _augusta, "ashe": _ashe, "wimbledon": _wimbledon, "roland_garros": _roland,
         "springfield": _springfield, "alberca68": _alberca68, "paris": _paris, "hayward": _hayward, "jahn": _jahn}


# ---------------------------------------------------------------- uso

@lru_cache(maxsize=2 * FASES)
def _capa(clave: str, noche: bool, fase: int):
    f = sedes()[clave]
    sup = il.cairo.ImageSurface(il.cairo.FORMAT_ARGB32, W, H)
    ctx = il.cairo.Context(sup)
    TIPOS[f["tipo"]](ctx, f, fase, noche) if f.get("tipo") else _estadio(ctx, f, fase, noche)
    sup.flush()
    return sup


def pintar(ctx, clave: str, t: float, noche: bool | None = None, gente: bool = True) -> None:
    """Pinta el lugar encima del fondo genérico. Cada fase del público se dibuja una vez y se reutiliza."""
    f = sedes()[clave]
    ctx.set_source_surface(_capa(clave, f.get("noche", False) if noche is None else bool(noche), int(t * 6) % FASES if gente else 0), 0, 0)
    ctx.paint()
    if f["lugar"] == "carretera":            # el pavimento lo pinta el fondo genérico, que se mueve
        return
    if f["lugar"] == "alberca":
        for k in range(10):
            x, y = (k * 140 + t * 60) % (W + 100) - 50, H * 0.5 + (k * 97) % int(H * 0.45)
            ctx.move_to(x - 40, y)
            ctx.curve_to(x - 20, y - 12, x + 20, y + 12, x + 40, y)
        ctx.set_source_rgba(1, 1, 1, 0.5)
        ctx.set_line_width(5)
        ctx.stroke()


def nombradas(frase: str) -> list[list[str]]:
    """Los lugares con ficha que la voz nombra. Uno con dos épocas (Wembley) cuenta con cualquiera de ellas."""
    from .reales import _plano
    f, out = _plano(frase), []
    for k, s in sedes().items():
        if any(_plano(a) in f for a in s.get("alias", [])):
            out.append([j for j in sedes() if j.split("-19")[0] == k.split("-19")[0]])
    return out


def validar() -> list[str]:
    out = []
    for k, f in sedes().items():
        out += [f"sede {k}: campo «{c}» desconocido" for c in set(f) - CAMPOS]
        out += [f"sede {k}: falta «{c}»" for c in ("nombre", "lugar", "referencia") if not f.get(c)]
        if f.get("tipo"):
            if f["tipo"] not in TIPOS:
                out.append(f"sede {k}: tipo «{f['tipo']}» no se sabe dibujar ({', '.join(sorted(TIPOS))})")
            continue
        out += [f"sede {k}: falta «{c}»" for c in ("niveles", "asientos", "concreto", "publico") if not f.get(c)]
        if f.get("techo", "") not in TECHOS:
            out.append(f"sede {k}: techo «{f['techo']}» no se sabe dibujar ({', '.join(sorted(TECHOS - {''}))})")
        if f.get("techo") in ("volado", "recto") and not f.get("techo_y"):
            out.append(f"sede {k}: ese techo necesita «techo_y»")
        out += [f"sede {k}: hito «{h}» no se sabe dibujar ({', '.join(sorted(HITOS))})" for h in f.get("hitos", []) if h not in HITOS]
    return out


def hoja(salida: Path, claves: list[str] | None = None) -> None:
    from PIL import Image
    quien = claves or list(sedes())
    w, h, cols = 360, 640, 6
    img = Image.new("RGB", (w * cols, h * -(-len(quien) // cols)))
    for i, k in enumerate(quien):
        f = sedes()[k]
        plan = {"lugar": f["lugar"], "sede": k, "accion": "senalar", "_deporte": {"diamante": "beisbol", "gimnasio": "basquet"}.get(f["lugar"], "")}
        c = il.dibujar_escena(plan, 1.2, 4.0, 1, 5).resize((w, h), Image.LANCZOS)
        img.paste(c, (i % cols * w, i // cols * h))
    img.save(salida)


if __name__ == "__main__":
    import argparse
    import sys
    ap = argparse.ArgumentParser(prog="sports.sedes")
    ap.add_argument("claves", nargs="*")
    ap.add_argument("--hoja", type=Path)
    ap.add_argument("--validar", action="store_true")
    a = ap.parse_args()
    if a.hoja:
        hoja(a.hoja, a.claves)
    faltas = validar()
    print("\n".join(faltas) or f"✓ {len(sedes())} lugares")
    sys.exit(1 if faltas else 0)
