"""Trofeos y balones con la forma de los de verdad, para el 2D de Enty Sports (pedido de SM, 26 dic).

`OBJETOS` es la lista de nombres que se pueden pedir en `objeto`. Cada uno se dibuja centrado en (x, y) y cabe en un
radio `r`. Van sin letreros, marcas ni logotipos: se reconocen por su forma y sus colores.
"""
from __future__ import annotations

import math

from . import ilustrado as il

ORO, ORO_CLARO, ORO_SOMBRA = (0.96, 0.76, 0.18), (1.0, 0.90, 0.48), (0.78, 0.55, 0.08)
PLATA, PLATA_CLARA, PLATA_SOMBRA = (0.80, 0.83, 0.88), (0.94, 0.96, 0.99), (0.58, 0.62, 0.70)


def _borde(r):
    return max(3, r * 0.045)


def _simetrica(ctx, x, puntos):
    """Traza una silueta simétrica: `puntos` va de arriba a abajo con (ancho, y) o (ancho1, y1, ancho2, y2, ancho3, y3)."""
    ctx.new_path()
    ctx.move_to(x + puntos[0][0], puntos[0][1])
    for q in puntos[1:]:
        if len(q) == 2:
            ctx.line_to(x + q[0], q[1])
        else:
            ctx.curve_to(x + q[0], q[1], x + q[2], q[3], x + q[4], q[5])
    fin = puntos[-1][-2:]
    ctx.line_to(x - fin[0], fin[1])
    for i in range(len(puntos) - 1, 0, -1):
        q, a = puntos[i], puntos[i - 1][-2:]
        if len(q) == 2:
            ctx.line_to(x - a[0], a[1])
        else:
            ctx.curve_to(x - q[2], q[3], x - q[0], q[1], x - a[0], a[1])
    ctx.close_path()


def _linea(ctx, puntos, color, ancho):
    ctx.new_path()
    ctx.move_to(*puntos[0])
    for q in puntos[1:]:
        ctx.curve_to(*q) if len(q) == 6 else ctx.line_to(*q)
    ctx.set_source_rgb(*color)
    ctx.set_line_width(ancho)
    ctx.set_line_cap(il.cairo.LINE_CAP_ROUND)
    ctx.stroke()


def copa_mundial(ctx, x, y, r):
    """La copa del Mundial de futbol desde 1974: dos figuras en espiral que levantan la Tierra, con dos aros verdes en la base."""
    b = _borde(r)
    _simetrica(ctx, x, [(r * 0.30, y - r * 0.30), (r * 0.30, y, r * 0.17, y + r * 0.22, r * 0.20, y + r * 0.45),
                        (r * 0.26, y + r * 0.6, r * 0.36, y + r * 0.62, r * 0.38, y + r * 0.70), (r * 0.40, y + r)])
    il.relleno(ctx, ORO, b)
    for yy, w in ((0.74, 0.385), (0.88, 0.395)):         # malaquita
        ctx.rectangle(x - r * w, y + r * yy, 2 * r * w, r * 0.07)
        ctx.set_source_rgb(0.10, 0.50, 0.30)
        ctx.fill()
    for lado in (-1, 1):                                  # los brazos de las figuras
        ctx.new_path()
        ctx.move_to(x + lado * r * 0.10, y + r * 0.25)
        ctx.curve_to(x + lado * r * 0.42, y + r * 0.05, x + lado * r * 0.52, y - r * 0.25, x + lado * r * 0.50, y - r * 0.55)
        ctx.curve_to(x + lado * r * 0.42, y - r * 0.40, x + lado * r * 0.30, y - r * 0.22, x + lado * r * 0.12, y - r * 0.15)
        ctx.close_path()
        il.relleno(ctx, ORO, b)
    for k in (-0.10, 0.04, 0.16):                         # la espiral
        _linea(ctx, [(x + r * (k + 0.06), y - r * 0.12), (x + r * (k + 0.1), y + r * 0.1, x + r * (k - 0.1), y + r * 0.25, x + r * (k - 0.04), y + r * 0.56)],
               ORO_SOMBRA, r * 0.035)
    il.circulo(ctx, x, y - r * 0.55, r * 0.46, ORO, b)
    ctx.save()                                            # los continentes, en relieve
    ctx.arc(x, y - r * 0.55, r * 0.43, 0, 2 * math.pi)
    ctx.clip()
    for forma in (((-0.22, -0.80), (0.05, -0.86), (0.10, -0.70), (-0.05, -0.62), (-0.12, -0.52), (-0.26, -0.62)),
                  ((-0.10, -0.50), (0.10, -0.46), (0.12, -0.32), (0.0, -0.14), (-0.08, -0.3)),
                  ((0.24, -0.78), (0.44, -0.7), (0.46, -0.4), (0.30, -0.36), (0.22, -0.56))):
        ctx.new_path()
        for px, py in forma:
            ctx.line_to(x + r * px, y + r * py)
        ctx.close_path()
        ctx.set_source_rgb(*ORO_SOMBRA)
        ctx.fill()
    ctx.restore()
    il._brillo(ctx, x - r * 0.27, y - r * 0.70, y - r * 0.48, r * 0.07)


def jules_rimet(ctx, x, y, r):
    """La copa del Mundial de 1930 a 1970: la victoria con alas que sostiene un vaso octagonal, en base azul."""
    b = _borde(r)
    for lado in (-1, 1):                                  # alas
        ctx.new_path()
        ctx.move_to(x + lado * r * 0.08, y + r * 0.10)
        ctx.curve_to(x + lado * r * 0.45, y + r * 0.05, x + lado * r * 0.52, y - r * 0.25, x + lado * r * 0.50, y - r * 0.48)
        ctx.curve_to(x + lado * r * 0.36, y - r * 0.38, x + lado * r * 0.2, y - r * 0.3, x + lado * r * 0.08, y - r * 0.2)
        ctx.close_path()
        il.relleno(ctx, ORO, b)
        for k in (0.0, 0.12):
            _linea(ctx, [(x + lado * r * 0.14, y - r * (0.12 - k)), (x + lado * r * 0.40, y - r * (0.24 - k))], ORO_SOMBRA, r * 0.03)
        il.miembro(ctx, x + lado * r * 0.09, y - r * 0.24, x + lado * r * 0.17, y - r * 0.56, r * 0.07, ORO, b * 0.7)
    _simetrica(ctx, x, [(r * 0.11, y - r * 0.28), (r * 0.14, y - r * 0.1, r * 0.10, y, r * 0.13, y + r * 0.1),
                        (r * 0.18, y + r * 0.3, r * 0.22, y + r * 0.45, r * 0.26, y + r * 0.62)])      # la túnica
    il.relleno(ctx, ORO, b)
    for k in (-0.07, 0.03, 0.12):
        _linea(ctx, [(x + r * k * 0.6, y + r * 0.08), (x + r * k * 1.4, y + r * 0.56)], ORO_SOMBRA, r * 0.03)
    il.circulo(ctx, x, y - r * 0.40, r * 0.12, ORO, b)
    _simetrica(ctx, x, [(r * 0.40, y - r), (r * 0.36, y - r * 0.72), (r * 0.20, y - r * 0.54)])          # el vaso
    il.relleno(ctx, ORO_CLARO, b)
    for k in (-0.17, 0.0, 0.17):
        _linea(ctx, [(x + r * k * 1.3, y - r * 0.97), (x + r * k * 0.7, y - r * 0.57)], ORO_SOMBRA, r * 0.03)
    _simetrica(ctx, x, [(r * 0.30, y + r * 0.62), (r * 0.36, y + r)])                                    # lapislázuli
    il.relleno(ctx, (0.13, 0.22, 0.55), b)
    ctx.rectangle(x - r * 0.2, y + r * 0.72, r * 0.4, r * 0.16)
    ctx.set_source_rgb(*ORO)
    ctx.fill()


def trofeo_nba(ctx, x, y, r):
    """El del campeón de la NBA: un balón de oro a punto de entrar en la canasta."""
    b = _borde(r)
    _simetrica(ctx, x, [(r * 0.36, y - r * 0.30), (r * 0.20, y + r * 0.1, r * 0.17, y + r * 0.35, r * 0.24, y + r * 0.72)])
    il.relleno(ctx, ORO, b)
    for k in (-0.24, -0.08, 0.08, 0.24):                  # la red
        _linea(ctx, [(x + r * k * 1.3, y - r * 0.26), (x - r * k * 0.7, y + r * 0.68)], ORO_SOMBRA, r * 0.035)
    ctx.new_path()
    il.rect_r(ctx, x - r * 0.42, y - r * 0.36, r * 0.84, r * 0.11, r * 0.05)
    il.relleno(ctx, ORO_CLARO, b)
    il.balon_basquet(ctx, x + r * 0.10, y - r * 0.62, r * 0.38, 0.35)
    ctx.arc(x + r * 0.10, y - r * 0.62, r * 0.36, 0, 2 * math.pi)
    ctx.set_source_rgba(1.0, 0.86, 0.25, 0.72)
    ctx.fill()
    _simetrica(ctx, x, [(r * 0.42, y + r * 0.72), (r * 0.42, y + r)])
    il.relleno(ctx, ORO, b)
    il._brillo(ctx, x - r * 0.08, y - r * 0.74, y - r * 0.6, r * 0.07)


def jarra_clarete(ctx, x, y, r):
    """La jarra de plata del Open Británico de golf."""
    b = _borde(r)
    for color, g in ((il.TINTA, 0.17), (PLATA, 0.09)):   # asa
        _linea(ctx, [(x + r * 0.14, y - r * 0.72), (x + r * 0.75, y - r * 0.80, x + r * 0.70, y - r * 0.1, x + r * 0.34, y + r * 0.12)], color, r * g)
    _simetrica(ctx, x, [(r * 0.17, y - r * 0.88), (r * 0.12, y - r * 0.6, r * 0.13, y - r * 0.4, r * 0.18, y - r * 0.32),
                        (r * 0.46, y - r * 0.18, r * 0.50, y + r * 0.35, r * 0.16, y + r * 0.52), (r * 0.10, y + r * 0.66),
                        (r * 0.30, y + r * 0.72)])
    il.relleno(ctx, PLATA, b)
    ctx.new_path()                                        # el pico y la tapa
    ctx.move_to(x + r * 0.17, y - r * 0.88)
    ctx.line_to(x - r * 0.34, y - r * 0.98)
    ctx.curve_to(x - r * 0.24, y - r * 0.8, x - r * 0.16, y - r * 0.74, x - r * 0.13, y - r * 0.66)
    ctx.line_to(x + r * 0.14, y - r * 0.68)
    ctx.close_path()
    il.relleno(ctx, PLATA, b)
    for yy in (-0.30, 0.02, 0.32):
        w = {-0.30: 0.20, 0.02: 0.40, 0.32: 0.34}[yy]
        _linea(ctx, [(x - r * w, y + r * yy), (x, y + r * (yy + 0.08), x, y + r * (yy + 0.08), x + r * w, y + r * yy)], PLATA_SOMBRA, r * 0.035)
    il._brillo(ctx, x - r * 0.26, y - r * 0.05, y + r * 0.22, r * 0.07)
    _simetrica(ctx, x, [(r * 0.34, y + r * 0.72), (r * 0.40, y + r)])
    il.relleno(ctx, (0.25, 0.16, 0.10), b)
    ctx.rectangle(x - r * 0.36, y + r * 0.81, r * 0.72, r * 0.09)
    ctx.set_source_rgb(*PLATA)
    ctx.fill()


def copa_wimbledon(ctx, x, y, r):
    """La copa dorada de Wimbledon: dos asas, tapa y una piña arriba."""
    b = _borde(r)
    for lado in (-1, 1):
        for color, g in ((il.TINTA, 0.15), (ORO, 0.08)):
            _linea(ctx, [(x + lado * r * 0.40, y - r * 0.36), (x + lado * r * 0.86, y - r * 0.62, x + lado * r * 0.78, y + r * 0.10, x + lado * r * 0.30, y + r * 0.16)], color, r * g)
    _simetrica(ctx, x, [(r * 0.44, y - r * 0.42), (r * 0.48, y, r * 0.30, y + r * 0.28, r * 0.10, y + r * 0.38), (r * 0.09, y + r * 0.56), (r * 0.30, y + r * 0.70)])
    il.relleno(ctx, ORO, b)
    _linea(ctx, [(x - r * 0.42, y - r * 0.12), (x + r * 0.42, y - r * 0.12)], ORO_SOMBRA, r * 0.05)
    _simetrica(ctx, x, [(r * 0.08, y - r * 0.72), (r * 0.34, y - r * 0.68, r * 0.44, y - r * 0.54, r * 0.48, y - r * 0.42)])
    il.relleno(ctx, ORO_CLARO, b)
    il.circulo(ctx, x, y - r * 0.80, r * 0.11, ORO, b)
    for k in (-1, 0, 1):
        il.miembro(ctx, x, y - r * 0.89, x + k * r * 0.09, y - r * 1.0, r * 0.03, ORO, b * 0.6)
    _simetrica(ctx, x, [(r * 0.40, y + r * 0.70), (r * 0.44, y + r)])
    il.relleno(ctx, (0.25, 0.16, 0.10), b)
    il._brillo(ctx, x - r * 0.26, y - r * 0.32, y, r * 0.07)


def bota_oro(ctx, x, y, r):
    """La Bota de Oro: un zapato de futbol dorado en su base."""
    b = _borde(r)
    ctx.new_path()
    ctx.move_to(x - r * 0.72, y - r * 0.52)
    ctx.curve_to(x - r * 0.50, y - r * 0.62, x - r * 0.30, y - r * 0.60, x - r * 0.16, y - r * 0.50)
    ctx.curve_to(x + r * 0.05, y - r * 0.18, x + r * 0.40, y - r * 0.12, x + r * 0.70, y - r * 0.02)
    ctx.curve_to(x + r * 0.98, y + r * 0.08, x + r * 0.98, y + r * 0.32, x + r * 0.86, y + r * 0.36)
    ctx.line_to(x - r * 0.74, y + r * 0.36)
    ctx.curve_to(x - r * 0.88, y + r * 0.1, x - r * 0.80, y - r * 0.2, x - r * 0.72, y - r * 0.52)
    ctx.close_path()
    il.relleno(ctx, ORO, b)
    _linea(ctx, [(x - r * 0.80, y + r * 0.22), (x + r * 0.92, y + r * 0.22)], ORO_SOMBRA, r * 0.05)
    for k in range(4):                                    # agujetas
        _linea(ctx, [(x + r * (-0.12 + 0.13 * k), y - r * (0.38 - 0.075 * k)), (x + r * (-0.24 + 0.13 * k), y - r * (0.20 - 0.075 * k))], ORO_CLARO, r * 0.055)
    for px in (-0.62, -0.38, 0.28, 0.52, 0.74):           # tacos
        ctx.new_path()
        ctx.rectangle(x + r * px - r * 0.05, y + r * 0.36, r * 0.1, r * 0.12)
        il.relleno(ctx, ORO_SOMBRA, b * 0.8)
    il._brillo(ctx, x - r * 0.56, y - r * 0.36, y - r * 0.05, r * 0.07)
    _simetrica(ctx, x, [(r * 0.62, y + r * 0.52), (r * 0.70, y + r * 0.88)])
    il.relleno(ctx, (0.40, 0.24, 0.14), b)
    ctx.rectangle(x - r * 0.3, y + r * 0.62, r * 0.6, r * 0.14)
    ctx.set_source_rgb(*ORO)
    ctx.fill()


def placa_pitcher(ctx, x, y, r):
    """El premio al mejor pitcher (Cy Young): una placa de madera con una mano que sostiene la pelota."""
    b = _borde(r)
    ctx.new_path()
    il.rect_r(ctx, x - r * 0.72, y - r * 0.95, r * 1.44, r * 1.9, r * 0.12)
    il.relleno(ctx, (0.42, 0.24, 0.13), b)
    ctx.new_path()
    il.rect_r(ctx, x - r * 0.62, y - r * 0.85, r * 1.24, r * 1.7, r * 0.08)
    ctx.set_source_rgb(*ORO_SOMBRA)
    ctx.set_line_width(r * 0.03)
    ctx.stroke()
    plata = (0.86, 0.87, 0.90)
    il.miembro(ctx, x, y + r * 0.34, x, y + r * 0.12, r * 0.30, plata, b)
    il.pelota_beisbol(ctx, x, y - r * 0.32, r * 0.36, 0.3)
    for k in (-0.22, 0.0, 0.2):                           # los dedos sobre la pelota
        il.miembro(ctx, x + r * k * 0.8, y + r * 0.06, x + r * k, y - r * 0.40, r * 0.11, plata, b * 0.7)
    il.miembro(ctx, x - r * 0.14, y + r * 0.12, x - r * 0.38, y - r * 0.14, r * 0.11, plata, b * 0.7)
    ctx.new_path()
    il.rect_r(ctx, x - r * 0.44, y + r * 0.52, r * 0.88, r * 0.24, r * 0.04)
    il.relleno(ctx, ORO, b * 0.8)
    for k in (0, 1):
        _linea(ctx, [(x - r * (0.32 - 0.08 * k), y + r * (0.60 + 0.08 * k)), (x + r * (0.32 - 0.08 * k), y + r * (0.60 + 0.08 * k))], ORO_SOMBRA, r * 0.03)


def medalla_1968(ctx, x, y, r):
    """La medalla de oro de México 68: la victoria sentada, con su palma y su corona, y el Coliseo atrás. Sin aros."""
    b = _borde(r)
    for lado in (-1, 1):
        il.miembro(ctx, x, y - r * 0.62, x + lado * r * 0.42, y - r * 1.25, r * 0.10, (0.72, 0.60, 0.30), b * 0.8)
    il.circulo(ctx, x, y + r * 0.1, r * 0.80, ORO, b * 1.3)
    il.circulo(ctx, x, y + r * 0.1, r * 0.70, ORO_CLARO, b * 0.5)
    ctx.save()
    ctx.arc(x, y + r * 0.1, r * 0.68, 0, 2 * math.pi)
    ctx.clip()
    for k in range(4):                                    # los arcos del Coliseo
        ctx.new_path()
        ctx.arc(x + r * (0.14 + 0.16 * k), y + r * 0.22, r * 0.055, math.pi, 2 * math.pi)
        ctx.line_to(x + r * (0.195 + 0.16 * k), y + r * 0.38)
        ctx.line_to(x + r * (0.085 + 0.16 * k), y + r * 0.38)
        ctx.close_path()
        ctx.set_source_rgb(*ORO_SOMBRA)
        ctx.fill()
    ctx.restore()
    for q, g in ((((-0.12, -0.02), (-0.16, 0.34)), 0.20), (((-0.16, 0.34), (0.16, 0.42)), 0.17), (((0.16, 0.42), (0.18, 0.66)), 0.11),
                 (((-0.10, -0.02), (0.18, -0.30)), 0.07), (((-0.16, 0.0), (-0.36, 0.18)), 0.07)):
        (ax, ay), (cx, cy) = q
        _linea(ctx, [(x + r * ax, y + r * ay), (x + r * cx, y + r * cy)], ORO_SOMBRA, r * g)
    il.circulo(ctx, x - r * 0.12, y - r * 0.20, r * 0.10, ORO_SOMBRA, 0)
    ctx.arc(x + r * 0.22, y - r * 0.37, r * 0.09, 0, 2 * math.pi)
    ctx.set_source_rgb(*ORO_SOMBRA)
    ctx.set_line_width(r * 0.04)
    ctx.stroke()
    _linea(ctx, [(x - r * 0.40, y + r * 0.22), (x - r * 0.55, y, x - r * 0.52, y - r * 0.15, x - r * 0.42, y - r * 0.28)], ORO_SOMBRA, r * 0.05)


# ---------------------------------------------------------------- balones de los Mundiales

def _esfera(ctx, x, y, r, color):
    il.circulo(ctx, x, y, r, color, max(4, r * 0.07))
    ctx.save()
    ctx.arc(x, y, r * 0.965, 0, 2 * math.pi)
    ctx.clip()


def _fin_esfera(ctx, x, y, r):
    g = il.cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.28)
    g.add_color_stop_rgba(0.55, 1, 1, 1, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.22)
    ctx.set_source(g)
    ctx.paint()
    ctx.restore()


def balon_1930(ctx, x, y, r, giro=0.0):
    """Los balones de la primera final: cuero café en gajos con forma de T y una costura de agujetas."""
    _esfera(ctx, x, y, r, (0.60, 0.37, 0.19))
    ctx.translate(x, y)
    ctx.rotate(giro)
    ctx.set_source_rgb(0.24, 0.13, 0.07)
    ctx.set_line_width(r * 0.045)
    for a in (0, math.pi):
        ctx.save()
        ctx.rotate(a)
        ctx.move_to(-r * 1.0, -r * 0.30)
        ctx.curve_to(-r * 0.4, -r * 0.36, r * 0.4, -r * 0.36, r * 1.0, -r * 0.30)
        for sx in (-0.42, 0.42):
            ctx.move_to(r * sx, -r * 0.34)
            ctx.curve_to(r * sx * 1.05, -r * 0.6, r * sx * 0.95, -r * 0.8, r * sx * 0.7, -r * 1.0)
        ctx.move_to(-r * 0.62, -r * 0.32)
        ctx.curve_to(-r * 0.68, -r * 0.1, -r * 0.68, r * 0.1, -r * 0.62, r * 0.32)
        ctx.stroke()
        ctx.restore()
    ctx.move_to(-r * 0.30, 0)                             # la abertura y sus agujetas
    ctx.line_to(r * 0.30, 0)
    ctx.stroke()
    ctx.set_source_rgb(0.90, 0.80, 0.62)
    ctx.set_line_width(r * 0.05)
    for k in range(-3, 4):
        ctx.move_to(k * r * 0.085, -r * 0.09)
        ctx.line_to(k * r * 0.085, r * 0.09)
    ctx.stroke()
    ctx.rotate(-giro)
    ctx.translate(-x, -y)
    _fin_esfera(ctx, x, y, r)


def _triadas(ctx, x, y, r, giro, dibuja):
    """Los balones de 1978 a 1998: veinte triángulos curvos que forman doce círculos blancos."""
    ctx.translate(x, y)
    ctx.rotate(giro)
    centros = [(0.0, 0.0, 1.0, math.pi / 2)]
    centros += [(math.cos(a) * r * 0.80, math.sin(a) * r * 0.80, 0.62, a + math.pi)
                for a in (math.pi / 2 + k * 2 * math.pi / 3 + math.pi / 3 for k in range(3))]
    for cx, cy, k, a in centros:
        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(a)
        ctx.scale(k, k)
        dibuja()
        ctx.restore()
    ctx.rotate(-giro)
    ctx.translate(-x, -y)


def _triangulo(ctx, r, k=1.0):
    ctx.new_path()
    for i in range(3):
        a, s = i * 2 * math.pi / 3, (i + 1) * 2 * math.pi / 3
        if i == 0:
            ctx.move_to(math.cos(a) * r * 0.52 * k, math.sin(a) * r * 0.52 * k)
        m = (a + s) / 2
        ctx.curve_to(math.cos(m) * r * 0.10 * k, math.sin(m) * r * 0.10 * k, math.cos(m) * r * 0.10 * k, math.sin(m) * r * 0.10 * k,
                     math.cos(s) * r * 0.52 * k, math.sin(s) * r * 0.52 * k)
    ctx.close_path()


def balon_tango(ctx, x, y, r, giro=0.0):
    """El de Argentina 78 y España 82: blanco con triángulos curvos negros."""
    _esfera(ctx, x, y, r, (0.97, 0.97, 0.95))

    def d():
        _triangulo(ctx, r)
        ctx.set_source_rgb(*il.TINTA)
        ctx.fill()
        _triangulo(ctx, r, 0.62)
        ctx.set_source_rgb(0.97, 0.97, 0.95)
        ctx.set_line_width(r * 0.03)
        ctx.stroke()
    _triadas(ctx, x, y, r, giro, d)
    _fin_esfera(ctx, x, y, r)


def balon_azteca(ctx, x, y, r, giro=0.0):
    """El de México 86: los mismos triángulos, con grecas y escalones de los templos aztecas adentro."""
    _esfera(ctx, x, y, r, (0.97, 0.97, 0.95))

    def d():
        _triangulo(ctx, r, 1.08)
        ctx.set_source_rgb(*il.TINTA)
        ctx.fill()
        ctx.set_source_rgb(0.97, 0.97, 0.95)
        for i in range(3):                                # una greca escalonada en cada punta
            ctx.save()
            ctx.rotate(i * 2 * math.pi / 3)
            for px, ancho in ((0.14, 0.13), (0.20, 0.09), (0.26, 0.05)):
                ctx.rectangle(r * px, -r * ancho / 2, r * 0.035, r * ancho)
            ctx.rectangle(r * 0.33, -r * 0.012, r * 0.10, r * 0.024)
            ctx.fill()
            ctx.restore()
        ctx.arc(0, 0, r * 0.075, 0, 2 * math.pi)          # el sol del centro
        ctx.set_line_width(r * 0.025)
        ctx.stroke()
        ctx.arc(0, 0, r * 0.03, 0, 2 * math.pi)
        ctx.fill()
    _triadas(ctx, x, y, r, giro, d)
    _fin_esfera(ctx, x, y, r)


GIRAN = {"balon_1930": balon_1930, "balon_tango": balon_tango, "balon_azteca": balon_azteca}
QUIETOS = {"copa_mundial": copa_mundial, "jules_rimet": jules_rimet, "trofeo_nba": trofeo_nba, "jarra_clarete": jarra_clarete,
           "copa_wimbledon": copa_wimbledon, "bota_oro": bota_oro, "placa_pitcher": placa_pitcher, "medalla_1968": medalla_1968}
OBJETOS = set(GIRAN) | set(QUIETOS)


def dibujar(ctx, nombre: str, x, y, r, t) -> None:
    if nombre in GIRAN:
        GIRAN[nombre](ctx, x, y, r, t * 0.8)
    else:
        QUIETOS[nombre](ctx, x, y, r)
