"""Trofeos y balones con la forma de los de verdad, para el 2D de Enty Sports (pedido de SM, 26 dic).

`OBJETOS` es la lista de nombres que se pueden pedir en `objeto`. Cada uno se dibuja centrado en (x, y) y cabe en un
radio `r`. Van sin letreros, marcas ni logotipos: se reconocen por su forma y sus colores.

El 26 dic se compararon con cuadros de video de YouTube (piezas reales o réplicas). La medalla de 1968 es la de Bob
Beamon (la victoria sentada a la izquierda y el arco del estadio); su listón azul claro, el que lleva Felipe Muñoz.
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
    """La copa del Mundial de 1930 a 1970: la victoria con las alas en alto que sostiene un vaso, en base azul con placas de oro."""
    b = _borde(r)
    for lado in (-1, 1):                                  # las alas suben pegadas al vaso y terminan en punta
        ctx.new_path()
        ctx.move_to(x + lado * r * 0.08, y + r * 0.16)
        ctx.curve_to(x + lado * r * 0.40, y + r * 0.02, x + lado * r * 0.60, y - r * 0.40, x + lado * r * 0.46, y - r * 1.0)
        ctx.line_to(x + lado * r * 0.30, y - r * 0.72)
        ctx.line_to(x + lado * r * 0.08, y - r * 0.30)
        ctx.close_path()
        il.relleno(ctx, ORO, b)
        for k in range(4):                                # plumas
            _linea(ctx, [(x + lado * r * (0.16 + 0.05 * k), y - r * (0.06 + 0.17 * k)), (x + lado * r * (0.33 + 0.045 * k), y - r * (0.14 + 0.19 * k))],
                   ORO_SOMBRA, r * 0.03)
    _simetrica(ctx, x, [(r * 0.12, y - r * 0.30), (r * 0.16, y - r * 0.1, r * 0.10, y, r * 0.12, y + r * 0.12),
                        (r * 0.14, y + r * 0.26, r * 0.14, y + r * 0.34, r * 0.24, y + r * 0.46)])      # la túnica
    il.relleno(ctx, ORO, b)
    for k in (-0.07, 0.03, 0.12):
        _linea(ctx, [(x + r * k * 0.6, y + r * 0.04), (x + r * k * 1.2, y + r * 0.42)], ORO_SOMBRA, r * 0.03)
    _simetrica(ctx, x, [(r * 0.36, y - r * 0.94), (r * 0.33, y - r * 0.72), (r * 0.18, y - r * 0.54)])   # el vaso
    il.relleno(ctx, ORO_CLARO, b)
    for k in (-0.17, 0.0, 0.17):
        _linea(ctx, [(x + r * k * 1.2, y - r * 0.91), (x + r * k * 0.7, y - r * 0.57)], ORO_SOMBRA, r * 0.03)
    for lado in (-1, 1):                                  # los brazos que lo sostienen
        il.miembro(ctx, x + lado * r * 0.10, y - r * 0.24, x + lado * r * 0.20, y - r * 0.56, r * 0.07, ORO, b * 0.7)
    il.circulo(ctx, x, y - r * 0.40, r * 0.12, ORO, b)
    _simetrica(ctx, x, [(r * 0.26, y + r * 0.46), (r * 0.26, y + r * 0.88), (r * 0.32, y + r * 0.92), (r * 0.32, y + r)])
    il.relleno(ctx, (0.16, 0.25, 0.58), b)                                                               # lapislázuli
    for px, an in ((-0.225, 0.07), (-0.11, 0.22), (0.155, 0.07)):                                        # placas de oro
        ctx.rectangle(x + r * px, y + r * 0.54, r * an, r * 0.28)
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
    """La jarra de plata del Open Británico de golf: alta y delgada, con asa de voluta y una base de plata ancha."""
    b = _borde(r)
    for color, g in ((il.TINTA, 0.15), (PLATA, 0.075)):   # asa
        _linea(ctx, [(x + r * 0.10, y - r * 0.80), (x + r * 0.36, y - r * 1.10, x + r * 0.62, y - r * 0.86, x + r * 0.42, y - r * 0.62)], color, r * g)
        _linea(ctx, [(x + r * 0.42, y - r * 0.62), (x + r * 0.30, y - r * 0.48, x + r * 0.50, y - r * 0.36, x + r * 0.28, y - r * 0.24)], color, r * g)
    _simetrica(ctx, x, [(r * 0.13, y - r * 0.88), (r * 0.09, y - r * 0.66, r * 0.09, y - r * 0.52, r * 0.13, y - r * 0.44),
                        (r * 0.34, y - r * 0.36, r * 0.36, y - r * 0.2, r * 0.33, y - r * 0.05), (r * 0.30, y + r * 0.2, r * 0.24, y + r * 0.36, r * 0.12, y + r * 0.44),
                        (r * 0.09, y + r * 0.54), (r * 0.26, y + r * 0.62)])
    il.relleno(ctx, PLATA, b)
    ctx.new_path()                                        # el pico y la tapa
    ctx.move_to(x + r * 0.13, y - r * 0.86)
    ctx.curve_to(x + r * 0.02, y - r * 1.0, x - r * 0.16, y - r * 0.98, x - r * 0.30, y - r * 1.0)
    ctx.curve_to(x - r * 0.22, y - r * 0.84, x - r * 0.14, y - r * 0.78, x - r * 0.10, y - r * 0.70)
    ctx.line_to(x + r * 0.11, y - r * 0.70)
    ctx.close_path()
    il.relleno(ctx, PLATA, b)
    for yy, w in ((-0.30, 0.31), (-0.02, 0.32), (0.22, 0.26)):
        _linea(ctx, [(x - r * w, y + r * yy), (x, y + r * (yy + 0.07), x, y + r * (yy + 0.07), x + r * w, y + r * yy)], PLATA_SOMBRA, r * 0.035)
    il._brillo(ctx, x - r * 0.19, y - r * 0.18, y + r * 0.10, r * 0.06)
    for y0, y1, w in ((0.62, 0.80, 0.34), (0.80, 1.0, 0.42)):                                            # los anillos con los nombres
        _simetrica(ctx, x, [(r * w, y + r * y0), (r * w, y + r * y1)])
        il.relleno(ctx, PLATA, b)
        _linea(ctx, [(x - r * (w - 0.05), y + r * (y0 + y1) / 2), (x + r * (w - 0.05), y + r * (y0 + y1) / 2)], PLATA_SOMBRA, r * 0.03)


def copa_wimbledon(ctx, x, y, r):
    """La copa dorada de Wimbledon: dos asas altas de voluta, franja labrada, tapa con piña y base dorada."""
    b = _borde(r)
    for lado in (-1, 1):
        for color, g in ((il.TINTA, 0.15), (ORO, 0.08)):
            _linea(ctx, [(x + lado * r * 0.42, y - r * 0.02), (x + lado * r * 0.62, y - r * 0.10, x + lado * r * 0.52, y - r * 0.36, x + lado * r * 0.60, y - r * 0.46)], color, r * g)
            _linea(ctx, [(x + lado * r * 0.60, y - r * 0.46), (x + lado * r * 0.84, y - r * 0.64, x + lado * r * 0.70, y - r * 0.80, x + lado * r * 0.50, y - r * 0.54)], color, r * g)
    _simetrica(ctx, x, [(r * 0.46, y - r * 0.46), (r * 0.46, y - r * 0.24), (r * 0.44, y + r * 0.06, r * 0.36, y + r * 0.26, r * 0.12, y + r * 0.36), (r * 0.09, y + r * 0.48), (r * 0.28, y + r * 0.60)])
    il.relleno(ctx, ORO, b)
    ctx.rectangle(x - r * 0.42, y - r * 0.42, r * 0.84, r * 0.15)                                        # la franja labrada
    ctx.set_source_rgb(*ORO_SOMBRA)
    ctx.fill()
    for k in range(7):
        il.circulo(ctx, x + r * (-0.36 + 0.12 * k), y - r * 0.345, r * 0.035, ORO_CLARO, 0)
    for k in range(-3, 4):                                # gajos de la parte baja
        _linea(ctx, [(x + r * 0.11 * k, y + r * 0.08), (x + r * 0.045 * k, y + r * 0.32)], ORO_SOMBRA, r * 0.028)
    _simetrica(ctx, x, [(r * 0.10, y - r * 0.76), (r * 0.18, y - r * 0.66, r * 0.42, y - r * 0.64, r * 0.48, y - r * 0.46)])
    il.relleno(ctx, ORO_CLARO, b)
    il.circulo(ctx, x, y - r * 0.82, r * 0.10, ORO, b)
    for k in (-1, 0, 1):
        il.miembro(ctx, x, y - r * 0.90, x + k * r * 0.08, y - r * 1.0, r * 0.03, ORO, b * 0.6)
    _simetrica(ctx, x, [(r * 0.38, y + r * 0.60), (r * 0.38, y + r)])
    il.relleno(ctx, ORO, b)
    _linea(ctx, [(x - r * 0.34, y + r * 0.68), (x + r * 0.34, y + r * 0.68)], ORO_CLARO, r * 0.05)
    il._brillo(ctx, x - r * 0.28, y - r * 0.18, y + r * 0.02, r * 0.07)


def bota_oro(ctx, x, y, r):
    """La Bota de Oro: un zapato de futbol dorado, con el talón en alto, sobre una base negra."""
    b = _borde(r)
    ctx.save()
    ctx.translate(x, y - r * 0.08)
    ctx.rotate(math.radians(38))
    ctx.scale(0.86, 0.86)
    ox, oy, x, y = x, y, 0.0, 0.0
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
    ctx.restore()
    x, y = ox, oy
    il.miembro(ctx, x + r * 0.22, y + r * 0.58, x + r * 0.22, y + r * 0.72, r * 0.12, ORO, b * 0.8)       # el poste
    _simetrica(ctx, x + r * 0.05, [(r * 0.78, y + r * 0.70), (r * 0.84, y + r * 0.98)])
    il.relleno(ctx, (0.15, 0.15, 0.18), b)


def placa_pitcher(ctx, x, y, r):
    """El premio al mejor pitcher (Cy Young): placa de madera negra con una mano de plata que sostiene la pelota. Sin letras."""
    b = _borde(r)
    negro, plata = (0.15, 0.15, 0.18), PLATA
    ctx.new_path()
    ctx.move_to(x - r * 0.76, y - r * 0.74)               # arriba termina en curva
    ctx.curve_to(x - r * 0.4, y - r * 1.02, x + r * 0.4, y - r * 1.02, x + r * 0.76, y - r * 0.74)
    ctx.line_to(x + r * 0.76, y + r * 0.86)
    ctx.curve_to(x + r * 0.4, y + r * 1.0, x - r * 0.4, y + r * 1.0, x - r * 0.76, y + r * 0.86)
    ctx.close_path()
    il.relleno(ctx, negro, b)
    _linea(ctx, [(x - r * 0.58, y - r * 0.68), (x - r * 0.3, y - r * 0.84, x + r * 0.3, y - r * 0.84, x + r * 0.58, y - r * 0.68)], plata, r * 0.07)
    for lado in (-1, 1):                                  # los dos rayos en V
        ctx.new_path()
        ctx.move_to(x + lado * r * 0.62, y - r * 0.56)
        ctx.line_to(x + lado * r * 0.48, y - r * 0.64)
        ctx.line_to(x + lado * r * 0.10, y + r * 0.34)
        ctx.line_to(x + lado * r * 0.22, y + r * 0.34)
        ctx.close_path()
        il.relleno(ctx, PLATA_SOMBRA, b * 0.6)
    il.miembro(ctx, x, y + r * 0.32, x, y + r * 0.10, r * 0.26, plata, b)
    il.circulo(ctx, x, y - r * 0.28, r * 0.30, PLATA_CLARA, b)                                           # la pelota, también de plata
    for lado in (-1, 1):
        _linea(ctx, [(x + lado * r * 0.10, y - r * 0.54), (x + lado * r * 0.02, y - r * 0.40, x + lado * r * 0.02, y - r * 0.30, x + lado * r * 0.10, y - r * 0.22)], PLATA_SOMBRA, r * 0.03)
    for k in (-0.17, 0.0, 0.17):                          # los dedos sobre la pelota
        il.miembro(ctx, x + r * k * 0.8, y + r * 0.04, x + r * k, y - r * 0.26, r * 0.10, plata, b * 0.7)
    il.miembro(ctx, x - r * 0.12, y + r * 0.10, x - r * 0.32, y - r * 0.12, r * 0.10, plata, b * 0.7)
    _simetrica(ctx, x, [(r * 0.26, y + r * 0.36), (r * 0.44, y + r * 0.52), (r * 0.44, y + r * 0.78)])
    il.relleno(ctx, plata, b * 0.8)
    for k in (0, 1):
        _linea(ctx, [(x - r * (0.32 - 0.06 * k), y + r * (0.60 + 0.09 * k)), (x + r * (0.32 - 0.06 * k), y + r * (0.60 + 0.09 * k))], PLATA_SOMBRA, r * 0.03)


def medalla_1968(ctx, x, y, r):
    """La medalla de oro de México 68: la victoria sentada a la izquierda, con su corona en alto y su palma, el arco del
    estadio abajo a la derecha y el listón azul claro de natación. Sin letras ni aros."""
    b = _borde(r)
    for lado in (-1, 1):
        il.miembro(ctx, x, y - r * 0.80, x + lado * r * 0.34, y - r * 1.25, r * 0.15, (0.55, 0.76, 0.92), b * 0.8)
    ctx.new_path()
    il.rect_r(ctx, x - r * 0.13, y - r * 0.94, r * 0.26, r * 0.30, r * 0.04)                             # la pieza que une
    il.relleno(ctx, ORO, b * 0.8)
    il.circulo(ctx, x, y + r * 0.1, r * 0.80, ORO, b * 1.3)
    il.circulo(ctx, x, y + r * 0.1, r * 0.70, ORO_CLARO, b * 0.5)
    ctx.save()
    ctx.arc(x, y + r * 0.1, r * 0.68, 0, 2 * math.pi)
    ctx.clip()
    ctx.set_source_rgb(*ORO)                              # el estadio
    ctx.new_path()
    ctx.move_to(x - r * 0.05, y + r * 0.86)
    ctx.curve_to(x + r * 0.05, y + r * 0.40, x + r * 0.45, y + r * 0.30, x + r * 0.75, y + r * 0.36)
    ctx.line_to(x + r * 0.75, y + r * 0.9)
    ctx.close_path()
    ctx.fill()
    _linea(ctx, [(x - r * 0.05, y + r * 0.86), (x + r * 0.05, y + r * 0.40, x + r * 0.45, y + r * 0.30, x + r * 0.75, y + r * 0.36)], ORO_SOMBRA, r * 0.04)
    for ax, ay in ((0.16, 0.58), (0.29, 0.50), (0.43, 0.46), (0.57, 0.45)):
        ctx.new_path()
        ctx.arc(x + r * ax, y + r * ay, r * 0.045, math.pi, 2 * math.pi)
        ctx.line_to(x + r * (ax + 0.045), y + r * (ay + 0.13))
        ctx.line_to(x + r * (ax - 0.045), y + r * (ay + 0.13))
        ctx.close_path()
        ctx.set_source_rgb(*ORO_SOMBRA)
        ctx.fill()
    ctx.restore()
    for q, g in ((((-0.24, -0.02), (-0.28, 0.30)), 0.19), (((-0.28, 0.30), (-0.04, 0.40)), 0.16), (((-0.04, 0.40), (-0.10, 0.66)), 0.13),
                 (((-0.22, -0.04), (-0.02, -0.34)), 0.07), (((-0.28, 0.0), (-0.46, 0.18)), 0.07)):
        (ax, ay), (cx, cy) = q
        _linea(ctx, [(x + r * ax, y + r * ay), (x + r * cx, y + r * cy)], ORO_SOMBRA, r * g)
    il.circulo(ctx, x - r * 0.24, y - r * 0.20, r * 0.095, ORO_SOMBRA, 0)
    ctx.new_path()
    ctx.arc(x + r * 0.02, y - r * 0.42, r * 0.085, 0, 2 * math.pi)
    ctx.set_source_rgb(*ORO_SOMBRA)
    ctx.set_line_width(r * 0.04)
    ctx.stroke()
    _linea(ctx, [(x - r * 0.48, y + r * 0.26), (x - r * 0.60, y + r * 0.05, x - r * 0.58, y - r * 0.08, x - r * 0.50, y - r * 0.20)], ORO_SOMBRA, r * 0.05)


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
    """Los balones de 1978 a 1998 vistos de frente: cinco triángulos curvos rodean un círculo blanco."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(giro)
    for i in range(5):
        ctx.save()
        ctx.rotate(i * 2 * math.pi / 5 - math.pi / 2)
        ctx.translate(r * 0.68, 0)
        ctx.scale(0.80, 1.0)                              # hacia la orilla, la esfera los angosta
        dibuja()
        ctx.restore()
    ctx.restore()


def _triangulo(ctx, r, k=1.0):
    """Tres puntas cortadas y lados hundidos; el lado que da al centro del balón es el que forma el círculo blanco."""
    ctx.new_path()
    largo, corte, hundido = r * 0.42 * k, 0.17, r * 0.13 * k
    for i in range(3):
        a, s = i * 2 * math.pi / 3, (i + 1) * 2 * math.pi / 3
        m = (a + s) / 2
        (ctx.move_to if i == 0 else ctx.line_to)(math.cos(a + corte) * largo, math.sin(a + corte) * largo)
        ctx.curve_to(math.cos(m) * hundido + math.cos(a) * r * 0.05, math.sin(m) * hundido + math.sin(a) * r * 0.05,
                     math.cos(m) * hundido + math.cos(s) * r * 0.05, math.sin(m) * hundido + math.sin(s) * r * 0.05,
                     math.cos(s - corte) * largo, math.sin(s - corte) * largo)
    ctx.close_path()


def balon_tango(ctx, x, y, r, giro=0.0):
    """El de Argentina 78 y España 82: blanco con triángulos curvos negros."""
    _esfera(ctx, x, y, r, (0.97, 0.97, 0.95))

    def d():
        _triangulo(ctx, r)
        ctx.set_source_rgb(*il.TINTA)
        ctx.fill()
        _triangulo(ctx, r, 0.80)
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
        for i in range(3):                                # escalones y greca en cada punta
            ctx.save()
            ctx.rotate(i * 2 * math.pi / 3)
            for px, ancho in ((0.30, 0.10), (0.265, 0.05), (0.13, 0.11), (0.165, 0.05)):
                ctx.rectangle(r * px, -r * ancho / 2, r * 0.035, r * ancho)
            ctx.fill()
            ctx.restore()
        for i in range(3):                                # el centro, un sol de tres picos
            ctx.save()
            ctx.rotate(math.pi / 3 + i * 2 * math.pi / 3)
            ctx.rectangle(0, -r * 0.018, r * 0.085, r * 0.036)
            ctx.fill()
            ctx.restore()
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
