"""Los detalles que distinguen a un lugar de una maqueta en el laboratorio 3D. Del estadio: muros con uso, techos con sus
piezas, bocas de acceso, banderas y el letrero con su nombre. Del taller: el piso de tablas y la forma de las herramientas. Solo lo usa el laboratorio (ENTY_3D_LAB=1).

Sale de la lista de SM del 28 dic: a los estadios les faltaba con qué reconocerlos (118 y 175), la arquitectura salía demasiado
limpia (174), los muros de la cancha eran de un solo color (177) y la orilla de arriba, una regla (178). Sin Blender: dibuja con
PIL, los del estadio sobre el telón que ya pintaron `sedes_lab3d` y `escena_lab3d.fondo_lab`. Siempre igual para la misma semilla, para que el
estadio no cambie de una escena a otra. `luz(color, k)` es la luz de la escena.
"""
from __future__ import annotations

import math
import random

# el nombre que se lee en el letrero de cada sede. Solo el del lugar: sin escudos, clubes ni patrocinadores (regla de SM)
LETREROS = {"azteca": "ESTADIO AZTECA", "centenario": "ESTADIO CENTENARIO", "maracana-1950": "MARACANÃ", "bernabeu-1990": "SANTIAGO BERNABÉU",
            "stamford-bridge-1937": "STAMFORD BRIDGE", "molinon-1982": "EL MOLINÓN", "wembley-1966": "WEMBLEY", "wembley": "WEMBLEY",
            "bombonera": "LA BOMBONERA", "camp-nou": "CAMP NOU",
            "roland-garros": "ROLAND GARROS", "wimbledon": "WIMBLEDON", "arthur-ashe": "ARTHUR ASHE"}
# las banderas de los países de ese torneo que ondean sobre el techo: las del grupo que jugó ahí y la del anfitrión.
# ("h" a lo ancho o "v" a lo alto, colores)
PAISES = {"ESP": ("h", ((198, 40, 44), (240, 190, 50), (240, 190, 50), (198, 40, 44))), "GER": ("h", ((26, 26, 30), (206, 38, 44), (240, 190, 50))),
          "AUT": ("h", ((206, 38, 44), (240, 240, 236), (206, 38, 44))), "ALG": ("v", ((24, 112, 66), (240, 240, 236))),
          "CHI": ("h", ((240, 240, 236), (206, 38, 44))), "MEX": ("v", ((24, 112, 66), (240, 240, 236), (198, 40, 44))),
          "ARG": ("h", ((120, 178, 224), (240, 240, 236), (120, 178, 224))), "ENG": ("cruz", ((240, 240, 236), (206, 38, 44))),
          "URU": ("h", ((240, 240, 236), (60, 110, 190), (240, 240, 236), (60, 110, 190), (240, 240, 236))),
          "BRA": ("h", ((34, 138, 74),)), "ITA": ("v", ((24, 128, 74), (240, 240, 236), (206, 38, 44))),
          "FRA": ("v", ((38, 66, 150), (240, 240, 236), (206, 38, 44)))}
BANDERAS = {"molinon-1982": ("ESP", "GER", "AUT", "ALG", "CHI"), "azteca": ("MEX", "ARG", "GER", "ENG", "ITA"),
            "centenario": ("URU", "ARG", "CHI", "BRA", "MEX"),
            "maracana-1950": ("BRA", "URU", "ESP", "MEX", "CHI"),
            "roland-garros": ("FRA", "ESP", "ITA", "FRA", "ARG")}
MURO_VIVO = 2.2        # lo menos que varía de tono (de 0 a 255) un muro a lo largo, para no verse de un solo color
TECHO_VIVO = 4         # lo menos que sobresale algo de la orilla del techo en el ancho de un cuadro, en piezas


def muro(d, x0: float, x1: float, y0: float, y1: float, color: tuple, luz, semilla: int, paso: float = 260.0) -> None:
    """Un muro de tramos: cada uno con su tono, su junta, escurrimientos desde arriba, parches de pintura y el pie sucio."""
    r = random.Random(semilla)
    alto, x = y1 - y0, x0
    while x < x1:
        ancho = paso * r.uniform(0.72, 1.3)
        tono = r.uniform(0.86, 1.12)
        d.rectangle((x, y0, x + ancho, y1), fill=luz(color, tono))
        for _ in range(r.randint(0, 2)):                                       # un parche repintado, casi del mismo color
            a, b = x + ancho * r.uniform(0.05, 0.6), y0 + alto * r.uniform(0.1, 0.5)
            d.rectangle((a, b, a + ancho * r.uniform(0.15, 0.35), b + alto * r.uniform(0.2, 0.4)), fill=luz(color, tono * r.choice((0.93, 1.08))))
        for _ in range(r.randint(2, 5)):                                       # el agua que escurre de la orilla
            a, g = x + ancho * r.random(), r.uniform(2, 5)
            d.polygon([(a - g, y0), (a + g, y0), (a + g * 0.3, y0 + alto * r.uniform(0.3, 0.95))], fill=luz(color, tono * 0.84))
        d.rectangle((x, y1 - alto * r.uniform(0.10, 0.2), x + ancho, y1), fill=luz(color, tono * 0.78))
        d.rectangle((x, y0, x + 4, y1), fill=luz(color, 0.55))
        x += ancho


def remates(d, x0: float, x1: float, orilla, luz, semilla: int, base: tuple = (120, 126, 138)) -> list:
    """Lo que asoma sobre la orilla de un techo: ductos, bocinas, casetas, reflectores apagados y antenas, sin un paso parejo.
    `orilla(x)` es la altura de esa orilla. Regresa [(x, qué)]."""
    r, x, hay = random.Random(semilla), x0 + 40, []
    while x < x1:
        y, que = orilla(x), r.choice(("ducto", "caseta", "bocinas", "reflector", "antena", "ducto"))
        k = r.uniform(0.85, 1.1)
        if que == "ducto":
            a, h = r.uniform(16, 34), r.uniform(9, 18)
            d.rectangle((x - a, y - h, x + a, y + 3), fill=luz(base, k))
            d.rectangle((x - a, y - h, x + a, y - h + 3), fill=luz(base, k * 1.2))
        elif que == "caseta":                                                     # la de prensa, con su ventana
            a, h = r.uniform(46, 74), r.uniform(22, 32)
            d.rectangle((x - a, y - h, x + a, y + 3), fill=luz(base, k * 1.05))
            d.rectangle((x - a - 5, y - h - 5, x + a + 5, y - h), fill=luz(base, k * 0.7))
            d.rectangle((x - a + 7, y - h + 7, x + a - 7, y - h * 0.35), fill=luz((66, 84, 104), 1.0))
        elif que == "bocinas":
            d.rectangle((x - 2, y - 26, x + 2, y), fill=luz(base, 0.6))
            for s in (-1, 1):
                d.polygon([(x, y - 24), (x + s * 17, y - 33), (x + s * 17, y - 14)], fill=luz(base, k * 0.8))
        elif que == "reflector":
            d.rectangle((x - 3, y - 34, x + 3, y), fill=luz(base, 0.6))
            d.rectangle((x - 22, y - 48, x + 22, y - 31), fill=luz(base, k * 0.72))
            for j in range(3):
                d.ellipse((x - 18 + j * 13, y - 45, x - 8 + j * 13, y - 35), fill=luz((206, 212, 216), 0.95))
        else:
            d.rectangle((x - 1.5, y - r.uniform(38, 66), x + 1.5, y), fill=luz(base, 0.6))
        hay.append((x, que))
        x += r.uniform(95, 250)
    return hay


def bocas(d, x0: float, x1: float, arriba, abajo, luz, concreto: tuple, semilla: int) -> list:
    """Las bocas por donde el público entra a la grada: un hueco oscuro con su marco de concreto. `arriba(x)` y `abajo(x)`, el
    nivel en que van. Regresa los lugares."""
    r, x, hay = random.Random(semilla), x0 + 180, []
    while x < x1:
        y1 = abajo(x)
        h = min(118.0, (y1 - arriba(x)) * 0.52)                                  # la altura de una puerta, no de media grada
        w = h * 0.62
        d.rectangle((x - w / 2 - 6, y1 - h - 6, x + w / 2 + 6, y1), fill=luz(concreto, 0.92))
        d.rectangle((x - w / 2, y1 - h, x + w / 2, y1), fill=luz((38, 40, 52), 1.0))
        d.rectangle((x - w / 2, y1 - h, x + w / 2, y1 - h * 0.8), fill=luz((22, 23, 32), 1.0))
        hay.append(x)
        x += r.uniform(430, 640)
    return hay


def bandera(d, x: float, y: float, pais: str, luz, asta: float = 92.0, w: float = 62.0, h: float = 40.0) -> None:
    """Una bandera en su asta, con la tela apenas caída hacia el lado que vuela."""
    d.rectangle((x - 2, y - asta, x + 2, y), fill=luz((176, 180, 186), 1.0))
    modo, colores = PAISES[pais]
    n, cae = 10, h * 0.16

    def en(u, v):
        return x + 2 + u * w, y - asta + 3 + v * h + cae * u + 2.4 * math.sin(u * 5.2)

    def pieza(u0, u1, v0, v1, c):
        for j in range(n):
            a, b = u0 + (u1 - u0) * j / n, u0 + (u1 - u0) * (j + 1) / n
            d.polygon([en(a, v0), en(b, v0), en(b, v1), en(a, v1)], fill=luz(c, 1.04 - 0.14 * (((a * 3) % 1) > 0.5)))
    m = len(colores)
    if modo == "cruz":
        pieza(0, 1, 0, 1, colores[0])
        pieza(0, 1, 0.4, 0.6, colores[1])
        pieza(0.43, 0.57, 0, 1, colores[1])
    else:
        for k, c in enumerate(colores):
            pieza(*((0, 1, k / m, (k + 1) / m) if modo == "h" else (k / m, (k + 1) / m, 0, 1)), c)
    if pais == "CHI":                                                             # el cuadro azul de arriba
        pieza(0, 0.34, 0, 0.5, (38, 66, 150))
    elif pais == "BRA":
        d.polygon([en(0.12, 0.5), en(0.5, 0.12), en(0.88, 0.5), en(0.5, 0.88)], fill=luz((244, 204, 54), 1.0))
        cx, cy = en(0.5, 0.5)
        d.ellipse((cx - h * 0.18, cy - h * 0.18, cx + h * 0.18, cy + h * 0.18), fill=luz((38, 66, 150), 1.0))
    elif pais == "ALG":                                                           # la media luna, a caballo entre los dos colores
        (cx, cy), q = en(0.5, 0.5), h * 0.24
        d.arc((cx - q, cy - q, cx + q, cy + q), 40, 320, fill=luz((206, 38, 44), 1.0), width=4)


def letrero(im, x: float, y: float, texto: str, luz, fuente: str, alto: float = 62.0, patas: float = 16.0) -> tuple:
    """El nombre del estadio en su tablero, parado sobre el techo en dos patas de alto `patas`. Regresa la caja (x0, y0, x1, y1)."""
    from PIL import ImageDraw, ImageFont
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(fuente, int(alto * 0.86))
    try:
        f.set_variation_by_axes([800])
    except (OSError, ValueError, AttributeError):
        pass
    ancho = d.textlength(texto, font=f) + alto * 0.7
    x0, x1, y1 = x - ancho / 2, x + ancho / 2, y - patas
    for px in (x0 + ancho * 0.18, x1 - ancho * 0.18):
        d.rectangle((px - 4, y1 - 4, px + 4, y + 4), fill=luz((86, 90, 100), 1.0))
    d.rounded_rectangle((x0, y1 - alto, x1, y1), radius=7, fill=luz((28, 38, 66), 1.0), outline=luz((196, 200, 204), 1.0), width=4)
    d.text((x, y1 - alto / 2), texto, font=f, fill=luz((238, 236, 226), 1.0), anchor="mm")
    return x0, y1 - alto, x1, y1


def variacion(im, y0: int, y1: int) -> float:
    """Cuánto varía de tono un muro a lo largo: la desviación del promedio de cada columna (de 0 a 255), en grises."""
    gris = im.convert("L").crop((0, int(y0), im.width, int(y1))).resize((im.width // 8, 1))
    v = list(gris.tobytes())
    m = sum(v) / len(v)
    return (sum((q - m) ** 2 for q in v) / len(v)) ** 0.5


# ---------------------------------------------------------------- el taller (filas 68 y 69)

def tablas(Image, base: tuple, w: int, h: int, n: int):
    """El piso de madera: cada tabla con su tono (unas claras y otras oscuras, unas más rojas), su veta que se curva, nudos,
    clavos en las puntas y las marcas del uso. Era la misma tabla repetida con rayitas."""
    from PIL import ImageDraw, ImageFilter
    r = random.Random(3)
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    ancho = w / n

    def t(c, k):
        return tuple(max(0, min(255, int(v * k))) for v in c)
    for k in range(n):
        x0, y = k * ancho, -r.random() * h * 0.3
        while y < h:
            largo, tono, rojo = h * r.uniform(0.2, 0.42), r.uniform(0.76, 1.12), r.uniform(0.97, 1.05)
            col = t((base[0] * rojo, base[1], base[2] / rojo), tono)
            d.rectangle((x0, y, x0 + ancho, y + largo), fill=col)
            nudos = [(x0 + ancho * r.uniform(0.3, 0.7), y + largo * r.uniform(0.15, 0.85)) for _ in range(r.choice((0, 1, 1, 2)))]
            for _ in range(13):                                                   # la veta: rodea los nudos
                x, gira, grueso, k_ = x0 + ancho * r.random(), r.uniform(-0.12, 0.12) * ancho, r.choice((1, 2, 2, 3)), r.choice((0.8, 0.86, 1.1))
                linea = []
                for j in range(15):
                    yy = y + largo * j / 14
                    xx = x + gira * j / 14
                    for nx, ny in nudos:
                        cerca = max(0.0, 1 - abs(yy - ny) / (ancho * 1.4))
                        xx += (1 if xx > nx else -1) * cerca * cerca * ancho * 0.16
                    linea.append((max(x0 + 2, min(x0 + ancho - 2, xx)), yy))
                d.line(linea, fill=t(col, k_), width=grueso)
            for nx, ny in nudos:
                q = ancho * r.uniform(0.08, 0.14)
                d.ellipse((nx - q, ny - q * 1.7, nx + q, ny + q * 1.7), fill=t(col, 0.6))
                d.ellipse((nx - q * 0.5, ny - q * 0.9, nx + q * 0.5, ny + q * 0.9), fill=t(col, 0.42))
            for cx in (0.22, 0.78):                                               # los clavos de cada punta
                for cy in (y + 9, y + largo - 9):
                    d.ellipse((x0 + ancho * cx - 2.5, cy - 2.5, x0 + ancho * cx + 2.5, cy + 2.5), fill=t(base, 0.3))
            d.line((x0, y, x0 + ancho, y), fill=t(base, 0.4), width=4)
            y += largo
        d.line((x0, 0, x0, h), fill=t(base, 0.4), width=4)
    for _ in range(26):                                                           # rayones y manchas del uso
        x, y, a, g = r.random() * w, r.random() * h, r.uniform(0, math.pi), r.uniform(20, 70)
        d.line((x, y, x + g * math.cos(a), y + g * math.sin(a)), fill=t(base, r.choice((0.7, 1.2))), width=2)
    return im.filter(ImageFilter.GaussianBlur(0.7))


def perfil_serrucho(largo: float, alto: float = 0.3, dientes: int = 18) -> list:
    """El contorno (x, z) de la hoja de un serrucho: ancha junto al mango (x = 0), angosta en la punta y con dientes abajo."""
    arriba = [(0.0, alto), (largo, alto * 0.62)]
    abajo = []
    for k in range(dientes):
        x = largo * (1 - k / dientes)
        z = alto * 0.22 * x / largo
        abajo += [(x, z), (x - largo / dientes * 0.75, z - 0.03)]
    return arriba + abajo + [(0.0, 0.0)]


def perfil_llave(largo: float, boca: float = 0.2) -> list:
    """El contorno (x, z) de una llave española parada: el cuello angosto y arriba la boca abierta. Centrada en x = 0."""
    w, pts = 0.055, [(-0.055, 0.0), (0.055, 0.0)]
    centro = largo - boca * 0.6
    fuera = [(boca * math.sin(a), centro - boca * math.cos(a)) for a in (math.radians(q) for q in range(28, 153, 12))]
    dentro = [(boca * 0.48, centro + boca * 0.8), (boca * 0.48, centro + boca * 0.1), (0.0, centro - boca * 0.2)]
    lado = [(w, centro - boca * 1.05)] + fuera + dentro
    return pts + lado + [(-x, z) for x, z in reversed(lado[:-1])]


def perfil_martillo(ancho: float) -> list:
    """El contorno (x, z) de la cabeza de un martillo de uña: a un lado la cara de golpear, al otro la uña que cae en curva."""
    a = ancho / 2
    return [(-a, -0.1), (-a, 0.1), (-a * 0.72, 0.1), (-a * 0.6, 0.065), (-a * 0.25, 0.1), (a * 0.3, 0.1), (a * 0.75, 0.05), (a * 1.05, -0.08),
            (a * 1.15, -0.2), (a * 0.85, -0.1), (a * 0.4, -0.05), (-a * 0.25, -0.1), (-a * 0.6, -0.065), (-a * 0.72, -0.1)]
