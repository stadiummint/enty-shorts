"""Objetos de los que trata un Short y que nunca salían en pantalla (revisión del 1 ene), para el 2D de Enty Sports.

El título prometía una cosa (las uñas pintadas del receptor, la bolsita del pitcher) y el dibujo enseñaba otra. `OBJETOS`
es la lista de nombres que se pueden pedir en `objeto`. Cada uno se dibuja centrado en (x, y) y cabe en un radio `r`, sin
letreros, marcas ni logotipos.
"""
from __future__ import annotations

import math

from . import ilustrado as il

TELA, TELA_SOMBRA = (0.97, 0.96, 0.92), (0.85, 0.83, 0.77)
MADERA, MADERA_OSCURA = (0.87, 0.66, 0.40), (0.62, 0.41, 0.22)
PIEL = (0.94, 0.76, 0.60)


def _b(r):
    return max(3, r * 0.045)


def _caja(ctx, x, y, w, h, radio, color, borde):
    ctx.new_path()
    il.rect_r(ctx, x, y, w, h, radio)
    il.relleno(ctx, color, borde)


def _elipse(ctx, x, y, rx, ry, color, borde):
    ctx.new_path()
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(rx, ry)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    il.relleno(ctx, color, borde)


def bolsa_brea(ctx, x, y, r, t):
    """La bolsita de tela del montículo, amarrada arriba, que suelta polvo blanco."""
    b = _b(r)
    for k in range(7):                          # el polvo que levanta al caer
        g = math.pi * (0.05 + 0.15 * k)
        d = r * (0.86 + 0.06 * math.sin(t * 3 + k))
        il.circulo(ctx, x + math.cos(g) * d, y + r * 0.42 + math.sin(g) * r * 0.38, r * (0.13 + 0.05 * (k % 3)), (1, 1, 1), 0)
    ctx.new_path()
    ctx.move_to(x - r * 0.16, y - r * 0.50)
    ctx.curve_to(x - r * 0.95, y - r * 0.25, x - r * 0.90, y + r * 0.72, x - r * 0.38, y + r * 0.74)
    ctx.line_to(x + r * 0.38, y + r * 0.74)
    ctx.curve_to(x + r * 0.90, y + r * 0.72, x + r * 0.95, y - r * 0.25, x + r * 0.16, y - r * 0.50)
    ctx.close_path()
    il.relleno(ctx, TELA, b * 1.5)
    ctx.new_path()                              # el moño de tela que queda arriba del amarre
    ctx.move_to(x - r * 0.14, y - r * 0.50)
    ctx.line_to(x - r * 0.40, y - r * 0.90)
    ctx.line_to(x - r * 0.08, y - r * 0.80)
    ctx.line_to(x + r * 0.10, y - r * 0.94)
    ctx.line_to(x + r * 0.38, y - r * 0.84)
    ctx.line_to(x + r * 0.14, y - r * 0.50)
    ctx.close_path()
    il.relleno(ctx, TELA, b * 1.3)
    il.miembro(ctx, x - r * 0.18, y - r * 0.50, x + r * 0.18, y - r * 0.50, r * 0.11, (0.80, 0.24, 0.20), b)
    for dx, c in ((-0.34, -0.18), (0.0, 0.05), (0.34, 0.18)):      # pliegues
        ctx.new_path()
        ctx.move_to(x + dx * 0.35 * r, y - r * 0.36)
        ctx.curve_to(x + dx * r, y - r * 0.1, x + (dx + c) * r, y + r * 0.2, x + dx * 1.2 * r, y + r * 0.5)
        ctx.set_source_rgb(*TELA_SOMBRA)
        ctx.set_line_width(b * 1.3)
        ctx.stroke()


def _gorro(ctx, x, y, r, color, arrugas: bool):
    b = _b(r) * 1.3
    ctx.new_path()
    ctx.move_to(x - r * 0.62, y + r * 0.34)
    ctx.curve_to(x - r * 0.72, y - r * 0.62, x + r * 0.72, y - r * 0.62, x + r * 0.62, y + r * 0.34)
    ctx.curve_to(x + r * 0.3, y + r * 0.44, x - r * 0.3, y + r * 0.44, x - r * 0.62, y + r * 0.34)
    ctx.close_path()
    il.relleno(ctx, color, b)
    if arrugas:                                 # el de látex se arruga; el de silicón queda liso y brilla
        for k, (dx, dy) in enumerate(((-0.34, 0.02), (-0.05, -0.16), (0.24, 0.0), (0.05, 0.14))):
            ctx.new_path()
            ctx.move_to(x + (dx - 0.11) * r, y + dy * r)
            ctx.curve_to(x + (dx - 0.04) * r, y + (dy - 0.09) * r, x + (dx + 0.05) * r, y + (dy + 0.09) * r, x + (dx + 0.13) * r, y + dy * r)
            ctx.set_source_rgb(*(c * 0.62 for c in color))
            ctx.set_line_width(b * 0.8)
            ctx.stroke()
    else:
        ctx.new_path()
        ctx.arc(x, y + r * 0.1, r * 0.42, math.pi * 1.12, math.pi * 1.45)
        ctx.set_source_rgba(1, 1, 1, 0.75)
        ctx.set_line_width(r * 0.07)
        ctx.stroke()


def gorros_natacion(ctx, x, y, r, t):
    """Los dos gorros: el de látex, arrugado, abajo; el de silicón, liso, encima. Se separan y se juntan."""
    abre = 0.10 + 0.05 * math.sin(t * 2.2)
    _gorro(ctx, x, y + r * (0.40 + abre), r * 0.98, (0.98, 0.80, 0.22), True)
    _gorro(ctx, x, y - r * (0.34 + abre), r * 1.08, (0.16, 0.50, 0.86), False)


def _mano(ctx, x, y, r, arriba: int, piel=PIEL, unas=None):
    """Una mano vista por el dorso con `arriba` dedos extendidos (0 a 4) y el pulgar doblado; `unas` las pinta."""
    b = _b(r) * 1.3
    il.miembro(ctx, x, y + r * 0.55, x, y + r * 0.92, r * 0.50, piel, b)                  # muñeca
    dedos = ((-0.33, -0.66), (-0.11, -0.82), (0.11, -0.78), (0.32, -0.58))
    orden = (1, 2, 3, 0) if arriba < 4 else (0, 1, 2, 3)
    libres = set(orden[:arriba])
    for k, (dx, alto) in enumerate(dedos):
        if k in libres:
            il.miembro(ctx, x + dx * r, y + r * 0.1, x + dx * 1.35 * r, y + alto * r, r * 0.20, piel, b)
            if unas:
                _elipse(ctx, x + dx * 1.35 * r, y + (alto - 0.01) * r, r * 0.085, r * 0.12, unas, b * 0.6)
    _caja(ctx, x - r * 0.46, y - r * 0.12, r * 0.92, r * 0.78, r * 0.24, piel, b)
    for k, (dx, _) in enumerate(dedos):
        if k not in libres:                     # dedo doblado: solo se ve el nudillo
            _caja(ctx, x + dx * 1.25 * r - r * 0.12, y - r * 0.17, r * 0.24, r * 0.38, r * 0.11, piel, b * 0.9)
    if arriba == 4:                             # abierta: el pulgar sale a un lado
        il.miembro(ctx, x + r * 0.36, y + r * 0.34, x + r * 0.74, y + r * 0.0, r * 0.22, piel, b)
        _caja(ctx, x + r * 0.10, y + r * 0.14, r * 0.34, r * 0.42, r * 0.14, piel, 0)
        if unas:
            _elipse(ctx, x + r * 0.73, y + r * 0.01, r * 0.10, r * 0.10, unas, b * 0.6)
    else:
        il.miembro(ctx, x + r * 0.34, y + r * 0.44, x - r * 0.06, y + r * 0.30, r * 0.20, piel, b)


def sena_uno(ctx, x, y, r, t):
    """La seña del voleibol de playa: un dedo (la línea)."""
    _mano(ctx, x + math.sin(t * 5) * r * 0.03, y, r, 1)


def sena_dos(ctx, x, y, r, t):
    """Dos dedos (la diagonal)."""
    _mano(ctx, x + math.sin(t * 5) * r * 0.03, y, r, 2)


def mano_unas(ctx, x, y, r, t):
    """La mano del receptor con las uñas pintadas de color vivo, para que el pitcher vea la seña."""
    _mano(ctx, x, y, r, 4, unas=(1.0, 0.45, 0.05))


def balon_tricolor(ctx, x, y, r, t):
    """El balón rojo, blanco y azul de la ABA: los ocho gajos del de básquet, en tres colores."""
    rojo, blanco, azul = (0.84, 0.15, 0.20), (0.97, 0.97, 0.97), (0.14, 0.27, 0.66)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.sin(t * 0.8) * 0.25)
    ctx.new_path()
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.clip()
    cols = ((rojo, blanco, azul, rojo), (azul, rojo, blanco, azul))
    bordes = (-1.0, -0.52, 0.0, 0.52, 1.0)
    for fila in (0, 1):
        ctx.save()
        ctx.rectangle(-r, -r if fila == 0 else 0, 2 * r, r)
        ctx.clip()
        for k in range(3, -1, -1):              # cada gajo llega hasta su costura curva
            ctx.new_path()
            f = bordes[k + 1]
            ctx.move_to(-r * 1.1, -r * 1.1)
            ctx.line_to(f * r * 0.62, -r * 1.1)
            ctx.curve_to(f * r * 1.15, -r * 0.45, f * r * 1.15, r * 0.45, f * r * 0.62, r * 1.1)
            ctx.line_to(-r * 1.1, r * 1.1)
            ctx.close_path()
            ctx.set_source_rgb(*(cols[fila][k]))
            if k == 3:
                ctx.new_path()
                ctx.rectangle(-r, -r, 2 * r, 2 * r)
            ctx.fill()
        ctx.restore()
    ctx.set_source_rgb(*il.TINTA)
    ctx.set_line_width(max(3, r * 0.05))
    for f in bordes[1:4]:
        ctx.new_path()
        ctx.move_to(f * r * 0.62, -r * 1.1)
        ctx.curve_to(f * r * 1.15, -r * 0.45, f * r * 1.15, r * 0.45, f * r * 0.62, r * 1.1)
        ctx.stroke()
    ctx.move_to(-r, 0)
    ctx.line_to(r, 0)
    ctx.stroke()
    ctx.restore()
    ctx.new_path()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source_rgb(*il.TINTA)
    ctx.set_line_width(max(4, r * 0.07))
    ctx.stroke()


def lata_pelotas(ctx, x, y, r, t):
    """La lata transparente con tres pelotas de tenis, recién abierta: la tapa sube con el aire."""
    b = _b(r) * 1.2
    w, arriba, abajo = r * 0.40, y - r * 0.62, y + r * 0.92
    sube = r * (0.14 + 0.05 * math.sin(t * 3))
    ctx.new_path()
    il.rect_r(ctx, x - w, arriba, 2 * w, abajo - arriba, r * 0.08)
    il.relleno(ctx, (0.80, 0.92, 0.97), b)
    for k in range(3):
        il.objeto(ctx, "pelota_tenis", x, abajo - r * (0.27 + 0.47 * k), r * 0.225, 0.0)
    _caja(ctx, x - w * 1.06, abajo - r * 0.10, 2.12 * w, r * 0.16, r * 0.05, il.PLATA, b)
    il._brillo(ctx, x - w * 0.72, arriba + r * 0.16, abajo - r * 0.24, r * 0.05)
    _elipse(ctx, x, arriba, w * 1.04, r * 0.10, il.PLATA_SOMBRA, b)
    _elipse(ctx, x + r * 0.10, arriba - sube - r * 0.05, w * 1.04, r * 0.10, il.PLATA, b)       # la tapa
    il.miembro(ctx, x + r * 0.02, arriba - sube - r * 0.06, x + r * 0.18, arriba - sube - r * 0.06, r * 0.05, il.PLATA_SOMBRA, b * 0.6)
    for lado in (-1, 1):                        # el «pssst» del aire que sale
        for k in (0, 1):
            x0 = x + lado * w * (1.25 + 0.35 * k)
            il.miembro(ctx, x0, arriba - r * 0.05 * k, x0 + lado * r * 0.14, arriba - r * (0.12 + 0.10 * k), r * 0.045, (1, 1, 1), b * 0.5)


def mascara_catcher(ctx, x, y, r, t):
    """La careta del cátcher: orilla acolchada, rejilla de alambre y sus correas."""
    b = _b(r) * 1.3
    for lado in (-1, 1):
        il.miembro(ctx, x + lado * r * 0.60, y - r * 0.24, x + lado * r * 0.94, y - r * 0.34, r * 0.13, (0.34, 0.22, 0.14), b)
        il.miembro(ctx, x + lado * r * 0.56, y + r * 0.26, x + lado * r * 0.90, y + r * 0.24, r * 0.13, (0.34, 0.22, 0.14), b)
    _elipse(ctx, x, y, r * 0.72, r * 0.94, (0.50, 0.30, 0.17), b * 1.3)
    _elipse(ctx, x, y, r * 0.52, r * 0.74, (0.99, 0.91, 0.80), b)
    for dx in (-0.26, 0.0, 0.26):
        alto = 0.70 * math.sqrt(1 - (dx / 0.53) ** 2)
        il.miembro(ctx, x + dx * r, y - alto * r, x + dx * r, y + alto * r, r * 0.055, il.PLATA, b * 0.8)
    for dy in (-0.46, -0.16, 0.16, 0.46):
        ancho = 0.50 * math.sqrt(1 - (dy / 0.76) ** 2)
        il.miembro(ctx, x - ancho * r, y + dy * r, x + ancho * r, y + dy * r, r * 0.055, il.PLATA, b * 0.8)


def guantes_portero(ctx, x, y, r, t):
    """El par de guantes de portero: dedos anchos, palma clara y muñequera."""
    b = _b(r) * 1.2
    for lado in (-1, 1):
        ctx.save()
        ctx.translate(x + lado * r * 0.50, y)
        ctx.rotate(lado * (0.10 + 0.03 * math.sin(t * 2)))
        ctx.scale(lado, 1)                      # el pulgar de cada uno mira hacia adentro
        verde, claro = (0.14, 0.60, 0.36), (0.96, 0.96, 0.93)
        il.miembro(ctx, -r * 0.20, r * 0.22, -r * 0.43, -r * 0.08, r * 0.21, verde, b)
        for dx, alto in ((-0.24, -0.58), (-0.05, -0.74), (0.14, -0.70), (0.32, -0.50)):
            il.miembro(ctx, dx * r, 0, dx * 1.08 * r, alto * r, r * 0.19, verde, b)
        _caja(ctx, -r * 0.33, -r * 0.18, r * 0.74, r * 0.68, r * 0.14, verde, b)
        _caja(ctx, -r * 0.22, -r * 0.06, r * 0.52, r * 0.42, r * 0.12, claro, b * 0.7)
        _caja(ctx, -r * 0.27, r * 0.48, r * 0.62, r * 0.28, r * 0.07, (0.16, 0.18, 0.26), b)
        ctx.restore()


def zapato_tacos(ctx, x, y, r, t):
    """El zapato de fútbol de cuero visto de lado, con los tacos que se atornillan: uno va entrando."""
    b = _b(r) * 1.3
    negro = (0.20, 0.17, 0.17)
    gira = 0.5 + 0.5 * math.sin(t * 2.4)
    for k, dx in enumerate((-0.68, -0.34, 0.26, 0.62)):
        baja = r * 0.16 * gira if k == 2 else 0.0
        if k == 2:                              # el tornillo, a la vista
            il.miembro(ctx, x + dx * r, y + r * 0.30, x + dx * r, y + r * 0.48 + baja, r * 0.07, il.PLATA, b * 0.7)
        ctx.new_path()
        ctx.move_to(x + (dx - 0.10) * r, y + r * 0.40 + baja)
        ctx.line_to(x + (dx + 0.10) * r, y + r * 0.40 + baja)
        ctx.line_to(x + (dx + 0.07) * r, y + r * 0.66 + baja)
        ctx.line_to(x + (dx - 0.07) * r, y + r * 0.66 + baja)
        ctx.close_path()
        il.relleno(ctx, il.PLATA, b)
    ctx.new_path()
    ctx.move_to(x - r * 0.84, y + r * 0.30)
    ctx.line_to(x - r * 0.80, y - r * 0.52)
    ctx.curve_to(x - r * 0.60, y - r * 0.66, x - r * 0.34, y - r * 0.62, x - r * 0.20, y - r * 0.50)
    ctx.curve_to(x - r * 0.05, y - r * 0.16, x + r * 0.25, y - r * 0.10, x + r * 0.55, y - r * 0.06)
    ctx.curve_to(x + r * 0.90, y - r * 0.02, x + r * 0.96, y + r * 0.16, x + r * 0.92, y + r * 0.30)
    ctx.close_path()
    il.relleno(ctx, negro, b * 1.3)
    _caja(ctx, x - r * 0.90, y + r * 0.26, r * 1.86, r * 0.17, r * 0.07, (0.90, 0.86, 0.78), b)
    for k in range(4):                          # agujetas
        x0, y0 = x + (-0.20 + 0.14 * k) * r, y + (-0.34 + 0.085 * k) * r
        il.miembro(ctx, x0 - r * 0.10, y0 + r * 0.10, x0 + r * 0.05, y0 - r * 0.03, r * 0.06, (0.97, 0.97, 0.95), b * 0.5)


def tarjeta_amarilla(ctx, x, y, r, t):
    """Una mano que levanta la tarjeta amarilla."""
    b = _b(r) * 1.3
    sube = math.sin(t * 2.5) * r * 0.04
    ctx.save()
    ctx.translate(x + r * 0.05, y - r * 0.34 + sube)
    ctx.rotate(0.10)
    _caja(ctx, -r * 0.36, -r * 0.56, r * 0.72, r * 1.02, r * 0.07, (1.0, 0.85, 0.10), b * 1.2)
    il._brillo(ctx, -r * 0.20, -r * 0.40, r * 0.05, r * 0.05)
    ctx.restore()
    il.miembro(ctx, x, y + r * 0.50 + sube, x, y + r * 0.92, r * 0.34, PIEL, b)
    _caja(ctx, x - r * 0.30, y + r * 0.10 + sube, r * 0.60, r * 0.44, r * 0.18, PIEL, b)
    for k in range(3):
        _caja(ctx, x + (-0.27 + 0.18 * k) * r, y + r * 0.04 + sube, r * 0.18, r * 0.30, r * 0.08, PIEL, b * 0.8)


def _bate(ctx, r, cuerpo, sombra, brillo):
    """Acostado sobre el eje x, del pomo (-r) a la punta (r)."""
    b = _b(r) * 1.3
    ctx.new_path()
    ctx.move_to(-r * 0.88, -r * 0.055)
    ctx.curve_to(-r * 0.2, -r * 0.06, r * 0.0, -r * 0.16, r * 0.45, -r * 0.17)
    ctx.line_to(r * 0.82, -r * 0.17)
    ctx.curve_to(r * 1.0, -r * 0.16, r * 1.0, r * 0.16, r * 0.82, r * 0.17)
    ctx.line_to(r * 0.45, r * 0.17)
    ctx.curve_to(r * 0.0, r * 0.16, -r * 0.2, r * 0.06, -r * 0.88, r * 0.055)
    ctx.close_path()
    il.relleno(ctx, cuerpo, b)
    il.circulo(ctx, -r * 0.90, 0, r * 0.09, sombra, b)
    if brillo:
        il.miembro(ctx, -r * 0.84, 0, -r * 0.44, 0, r * 0.11, (0.18, 0.20, 0.28), b * 0.7)      # empuñadura
        il.miembro(ctx, r * 0.30, -r * 0.06, r * 0.78, -r * 0.07, r * 0.035, (1, 1, 1), 0)
    else:
        for dy in (-0.06, 0.03):                # la veta
            il.miembro(ctx, r * 0.12, dy * r, r * 0.84, dy * 1.2 * r, r * 0.018, sombra, 0)


def bate(ctx, x, y, r, t):
    """El bate de madera, de una sola pieza, con su veta."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(-0.85 + math.sin(t * 1.4) * 0.05)
    _bate(ctx, r, MADERA, MADERA_OSCURA, False)
    ctx.restore()


def bates_madera_aluminio(ctx, x, y, r, t):
    """Los dos bates cruzados: el de madera y el de aluminio."""
    for giro, args in ((-2.25, (il.PLATA, (0.45, 0.49, 0.56), True)), (-0.89, (MADERA, MADERA_OSCURA, False))):
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(giro + math.sin(t * 1.4) * 0.03)
        _bate(ctx, r, *args)
        ctx.restore()


def palo_hockey(ctx, x, y, r, t):
    """El palo de hockey con la hoja curva y la cinta negra."""
    b = _b(r) * 1.3
    il.miembro(ctx, x + r * 0.60, y - r * 0.92, x - r * 0.22, y + r * 0.66, r * 0.13, MADERA, b)
    il.miembro(ctx, x + r * 0.60, y - r * 0.92, x + r * 0.46, y - r * 0.65, r * 0.14, (0.18, 0.18, 0.24), b * 0.8)
    ctx.new_path()                              # la hoja, curvada
    ctx.move_to(x - r * 0.12, y + r * 0.62)
    ctx.curve_to(x - r * 0.38, y + r * 0.66, x - r * 0.62, y + r * 0.62, x - r * 0.90, y + r * 0.38)
    ctx.line_to(x - r * 0.96, y + r * 0.58)
    ctx.curve_to(x - r * 0.72, y + r * 0.90, x - r * 0.40, y + r * 0.92, x - r * 0.18, y + r * 0.84)
    ctx.close_path()
    il.relleno(ctx, (0.20, 0.20, 0.26), b)


DIBUJOS = {f.__name__: f for f in (
    bolsa_brea, gorros_natacion, sena_uno, sena_dos, mano_unas, balon_tricolor, lata_pelotas, mascara_catcher, guantes_portero,
    zapato_tacos, tarjeta_amarilla, bate, bates_madera_aluminio, palo_hockey)}
OBJETOS = set(DIBUJOS)


def dibujar(ctx, nombre: str, x, y, r, t) -> None:
    DIBUJOS[nombre](ctx, x, y, r, t)
