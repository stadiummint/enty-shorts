"""Gráficos animados de Enty Sports: canchas, balones, marcadores y números grandes, todo dibujado por código.

Nada de fotos de atletas, logos de equipos ni marcas. El texto en pantalla es neutral al idioma
(números, años, siglas de 3 letras), así el mismo video sirve con el audio en español y el doblaje en inglés.
"""
import json
import math
import os
import re
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import config as C, lab3d

W, H = C.WIDTH, C.HEIGHT
DRIFT = 140                     # px de paneo lateral del fondo por escena
CY = int(H * 0.44)              # centro visual (deja libres arriba y abajo para la interfaz de Shorts)
SLIDE_S = 0.22                  # transición entre escenas

DEPORTES = ("futbol", "basquet", "beisbol", "tenis", "atletismo", "natacion", "americano", "ciclismo",
            "golf", "voleibol", "hockey", "general")
OBJETOS = ("balon", "trofeo", "medalla", "cronometro", "silbato", "rueda", "bandera_meta")
TIPOS = ("pregunta", "numero", "marcador", "comparacion", "linea_tiempo", "icono", "cierre")


# ---------------- utilidades ----------------

@lru_cache(maxsize=64)
def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(C.FONT), size)


@lru_cache(maxsize=256)
def text_sprite(text: str, size: int, fill=C.WHITE, stroke: int = 0, stroke_fill=C.NAVY, shadow: bool = True) -> Image.Image:
    f = font(size)
    box = f.getbbox(text, stroke_width=stroke)
    w, h = box[2] - box[0] + 40, box[3] - box[1] + 40
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((20 - box[0] + 6, 20 - box[1] + 10), text, font=f, fill=(0, 0, 0, 150),
                                stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(8)))
        d = ImageDraw.Draw(img)
    d.text((20 - box[0], 20 - box[1]), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return img


def paste_center(canvas: Image.Image, sprite: Image.Image, cx: float, cy: float, scale: float = 1.0,
                 angle: float = 0.0, alpha: float = 1.0) -> None:
    if scale <= 0.01 or alpha <= 0.01:
        return
    s = sprite
    if abs(scale - 1) > 0.005:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BILINEAR)
    if abs(angle) > 0.1:
        s = s.rotate(angle, resample=Image.BILINEAR, expand=True)
    if alpha < 0.999:
        s = s.copy()
        s.putalpha(s.getchannel("A").point(lambda a: int(a * alpha)))
    canvas.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height / 2)))


def ease_out(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def pop(t: float, delay: float = 0.0, dur: float = 0.38) -> float:
    """Escala de entrada con rebote (ease-out-back): 0 → ~1.1 → 1."""
    x = (t - delay) / dur
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    c1 = 1.70158
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


# ---------------- iconos ----------------

def _ss(size: int) -> tuple[Image.Image, ImageDraw.ImageDraw, int]:
    s = size * 2
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img), s


def _done(img: Image.Image, size: int) -> Image.Image:
    return img.resize((size, size), Image.LANCZOS)


def _poly(cx, cy, r, n, rot=0.0):
    return [(cx + r * math.cos(rot + 2 * math.pi * k / n), cy + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


@lru_cache(maxsize=64)
def icon(name: str, size: int = 560) -> Image.Image:
    img, d, s = _ss(size)
    c, r = s / 2, s * 0.46
    ink = (20, 24, 36, 255)
    lw = max(4, s // 60)
    if name in ("futbol", "balon", "general"):
        d.ellipse((c - r, c - r, c + r, c + r), fill=(250, 250, 250, 255), outline=ink, width=lw)
        d.polygon(_poly(c, c, r * 0.30, 5, -math.pi / 2), fill=ink)
        for k in range(5):
            a = -math.pi / 2 + 2 * math.pi * k / 5
            px, py = c + r * 0.80 * math.cos(a), c + r * 0.80 * math.sin(a)
            d.line((c + r * 0.30 * math.cos(a), c + r * 0.30 * math.sin(a), px, py), fill=ink, width=lw)
            d.polygon(_poly(px, py, r * 0.22, 5, a + math.pi / 5), fill=ink)
        mask = Image.new("L", (s, s), 0)
        ImageDraw.Draw(mask).ellipse((c - r, c - r, c + r, c + r), fill=255)
        clipped = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        clipped.paste(img, (0, 0), mask)
        img = clipped
        ImageDraw.Draw(img).ellipse((c - r, c - r, c + r, c + r), outline=ink, width=lw)
    elif name == "basquet":
        d.ellipse((c - r, c - r, c + r, c + r), fill=(240, 120, 40, 255), outline=ink, width=lw)
        d.line((c, c - r, c, c + r), fill=ink, width=lw)
        d.line((c - r, c, c + r, c), fill=ink, width=lw)
        d.arc((c - r * 1.55, c - r * 0.95, c - r * 0.25, c + r * 0.95), -60, 60, fill=ink, width=lw)
        d.arc((c + r * 0.25, c - r * 0.95, c + r * 1.55, c + r * 0.95), 120, 240, fill=ink, width=lw)
    elif name == "tenis":
        d.ellipse((c - r, c - r, c + r, c + r), fill=(205, 230, 60, 255), outline=ink, width=lw)
        d.arc((c - r * 1.7, c - r * 0.9, c - r * 0.15, c + r * 0.9), -55, 55, fill=(255, 255, 255, 255), width=lw * 2)
        d.arc((c + r * 0.15, c - r * 0.9, c + r * 1.7, c + r * 0.9), 125, 235, fill=(255, 255, 255, 255), width=lw * 2)
    elif name == "beisbol":
        d.ellipse((c - r, c - r, c + r, c + r), fill=(250, 248, 240, 255), outline=ink, width=lw)
        red = (220, 40, 50, 255)
        for box, a0, a1 in (((c - r * 1.6, c - r * 0.95, c - r * 0.2, c + r * 0.95), -55, 55),
                            ((c + r * 0.2, c - r * 0.95, c + r * 1.6, c + r * 0.95), 125, 235)):
            d.arc(box, a0, a1, fill=red, width=lw)
            bx, by = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            rx, ry = (box[2] - box[0]) / 2, (box[3] - box[1]) / 2
            for k in range(9):
                a = math.radians(a0 + (a1 - a0) * (k + 0.5) / 9)
                x, y = bx + rx * math.cos(a), by + ry * math.sin(a)
                d.line((x - s * 0.025, y - s * 0.012, x + s * 0.025, y + s * 0.012), fill=red, width=lw // 2 + 1)
    elif name == "americano":
        d.ellipse((c - r, c - r * 0.6, c + r, c + r * 0.6), fill=(140, 70, 35, 255), outline=ink, width=lw)
        d.line((c - r * 0.35, c, c + r * 0.35, c), fill=(255, 255, 255, 255), width=lw * 2)
        for k in range(-3, 4):
            x = c + k * r * 0.1
            d.line((x, c - r * 0.08, x, c + r * 0.08), fill=(255, 255, 255, 255), width=lw)
        d.arc((c - r * 0.95, c - r * 0.5, c - r * 0.6, c + r * 0.5), 270, 90, fill=(255, 255, 255, 255), width=lw)
        d.arc((c + r * 0.6, c - r * 0.5, c + r * 0.95, c + r * 0.5), 90, 270, fill=(255, 255, 255, 255), width=lw)
    elif name == "voleibol":
        d.ellipse((c - r, c - r, c + r, c + r), fill=(255, 255, 255, 255), outline=ink, width=lw)
        d.pieslice((c - r, c - r, c + r, c + r), 200, 320, fill=(255, 205, 50, 255))
        d.pieslice((c - r, c - r, c + r, c + r), 20, 140, fill=(40, 110, 220, 255))
        for a in (0, 120, 240):
            d.arc((c - r * 0.9, c - r * 0.9, c + r * 0.9, c + r * 0.9), a, a + 90, fill=ink, width=lw)
        d.ellipse((c - r, c - r, c + r, c + r), outline=ink, width=lw)
    elif name == "golf":
        d.ellipse((c - r * 0.75, c - r * 0.95, c + r * 0.75, c + r * 0.55), fill=(255, 255, 255, 255), outline=ink, width=lw)
        for i in range(-3, 4):
            for j in range(-3, 3):
                x, y = c + i * r * 0.2 + (j % 2) * r * 0.1, c - r * 0.2 + j * r * 0.2
                if (x - c) ** 2 / (r * 0.65) ** 2 + (y - (c - r * 0.2)) ** 2 / (r * 0.65) ** 2 < 1:
                    d.ellipse((x - r * 0.04, y - r * 0.04, x + r * 0.04, y + r * 0.04), fill=(210, 214, 222, 255))
        d.polygon([(c - r * 0.35, c + r * 0.55), (c + r * 0.35, c + r * 0.55), (c + r * 0.08, c + r * 0.7),
                   (c + r * 0.08, c + r), (c - r * 0.08, c + r), (c - r * 0.08, c + r * 0.7)], fill=(255, 201, 60, 255))
    elif name == "hockey":
        d.ellipse((c - r, c - r * 0.1, c + r, c + r * 0.45), fill=(15, 15, 20, 255))
        d.rectangle((c - r, c - r * 0.35, c + r, c + r * 0.18), fill=(15, 15, 20, 255))
        d.ellipse((c - r, c - r * 0.62, c + r, c - r * 0.08), fill=(55, 58, 70, 255), outline=(90, 95, 110, 255), width=lw)
    elif name in ("atletismo", "natacion", "cronometro"):
        rr = r * 0.88
        cy = c + r * 0.1
        d.rectangle((c - r * 0.12, cy - rr - r * 0.18, c + r * 0.12, cy - rr + r * 0.02), fill=(90, 98, 120, 255))
        d.rounded_rectangle((c - r * 0.22, cy - rr - r * 0.3, c + r * 0.22, cy - rr - r * 0.14), radius=10, fill=(90, 98, 120, 255))
        d.ellipse((c - rr, cy - rr, c + rr, cy + rr), fill=(90, 98, 120, 255))
        d.ellipse((c - rr * 0.86, cy - rr * 0.86, c + rr * 0.86, cy + rr * 0.86), fill=(255, 255, 255, 255))
        for k in range(12):
            a = 2 * math.pi * k / 12
            d.line((c + rr * 0.72 * math.cos(a), cy + rr * 0.72 * math.sin(a), c + rr * 0.8 * math.cos(a),
                    cy + rr * 0.8 * math.sin(a)), fill=ink, width=lw)
    elif name in ("ciclismo", "rueda"):
        d.ellipse((c - r, c - r, c + r, c + r), outline=(30, 30, 36, 255), width=int(r * 0.14))
        d.ellipse((c - r * 0.82, c - r * 0.82, c + r * 0.82, c + r * 0.82), outline=(190, 196, 210, 255), width=lw)
        for k in range(16):
            a = 2 * math.pi * k / 16
            d.line((c, c, c + r * 0.82 * math.cos(a), c + r * 0.82 * math.sin(a)), fill=(190, 196, 210, 255), width=lw // 2 + 1)
        d.ellipse((c - r * 0.1, c - r * 0.1, c + r * 0.1, c + r * 0.1), fill=(60, 64, 80, 255))
    elif name == "trofeo":
        gold, dark = (255, 196, 40, 255), (200, 140, 20, 255)
        d.arc((c - r * 0.85, c - r * 0.75, c - r * 0.25, c - r * 0.05), 90, 270, fill=dark, width=lw * 3)
        d.arc((c + r * 0.25, c - r * 0.75, c + r * 0.85, c - r * 0.05), 270, 90, fill=dark, width=lw * 3)
        d.pieslice((c - r * 0.55, c - r * 1.3, c + r * 0.55, c + r * 0.1), 0, 180, fill=gold)
        d.rectangle((c - r * 0.55, c - r * 0.9, c + r * 0.55, c - r * 0.6), fill=gold)
        d.rectangle((c - r * 0.1, c + r * 0.05, c + r * 0.1, c + r * 0.5), fill=dark)
        d.rounded_rectangle((c - r * 0.45, c + r * 0.5, c + r * 0.45, c + r * 0.85), radius=12, fill=(60, 40, 30, 255))
        d.polygon(_poly(c, c - r * 0.45, r * 0.16, 5, -math.pi / 2), fill=(255, 240, 170, 255))
    elif name == "medalla":
        d.polygon([(c - r * 0.55, c - r), (c - r * 0.2, c - r), (c + r * 0.05, c - r * 0.1), (c - r * 0.3, c - r * 0.1)], fill=(25, 200, 180, 255))
        d.polygon([(c + r * 0.55, c - r), (c + r * 0.2, c - r), (c - r * 0.05, c - r * 0.1), (c + r * 0.3, c - r * 0.1)], fill=(18, 40, 82, 255))
        d.ellipse((c - r * 0.6, c - r * 0.2, c + r * 0.6, c + r), fill=(255, 196, 40, 255), outline=(200, 140, 20, 255), width=lw * 2)
        star = []
        for k in range(10):
            rad = r * (0.32 if k % 2 == 0 else 0.14)
            a = -math.pi / 2 + math.pi * k / 5
            star.append((c + rad * math.cos(a), c + r * 0.4 + rad * math.sin(a)))
        d.polygon(star, fill=(255, 240, 170, 255))
    elif name == "silbato":
        d.ellipse((c - r * 0.7, c - r * 0.2, c + r * 0.3, c + r * 0.8), fill=(220, 225, 235, 255), outline=ink, width=lw)
        d.rectangle((c - r * 0.1, c - r * 0.2, c + r * 0.95, c + r * 0.15), fill=(220, 225, 235, 255), outline=ink, width=lw)
        d.ellipse((c - r * 0.4, c + r * 0.1, c, c + r * 0.5), fill=(90, 98, 120, 255))
        d.arc((c - r * 0.95, c - r * 0.85, c - r * 0.35, c - r * 0.1), 90, 360, fill=(255, 122, 48, 255), width=lw * 2)
    elif name == "bandera_meta":
        d.rectangle((c - r * 0.75, c - r, c - r * 0.65, c + r), fill=(200, 205, 215, 255))
        n = 6
        cw, ch = r * 1.4 / n, r * 1.0 / 4
        for i in range(n):
            for j in range(4):
                col = (20, 20, 25, 255) if (i + j) % 2 else (255, 255, 255, 255)
                d.rectangle((c - r * 0.65 + i * cw, c - r + j * ch, c - r * 0.65 + (i + 1) * cw, c - r + (j + 1) * ch), fill=col)
    else:
        return icon("general", size)
    return _done(img, size)


def stopwatch_hand(canvas: Image.Image, cx: float, cy: float, size: int, t: float) -> None:
    """Aguja del cronómetro (el ícono se dibuja aparte). cy es el centro del ícono."""
    r = size * 0.46 * 0.88 * 0.7
    ccy = cy + size * 0.046
    a = -math.pi / 2 + t * 2 * math.pi / 2.0
    d = ImageDraw.Draw(canvas)
    d.line((cx, ccy, cx + r * math.cos(a), ccy + r * math.sin(a)), fill=(230, 50, 50), width=max(6, size // 45))
    d.ellipse((cx - size * 0.03, ccy - size * 0.03, cx + size * 0.03, ccy + size * 0.03), fill=(20, 24, 36))


# ---------------- fondos ----------------

def _vgrad(w: int, h: int, top, bottom) -> Image.Image:
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(h - 1, 1)
        col.putpixel((0, y), tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return col.resize((w, h))


@lru_cache(maxsize=48)
def background(deporte: str, variante: int = 0) -> Image.Image:
    """Fondo de una escena. Cada escena usa otra variante para que el video no se vea igual de principio a fin:
    0 cancha vista desde arriba, 1 estadio de noche con reflectores, 2 cancha de cerca y en diagonal, 3 patrón de marca."""
    bw, bh = W + DRIFT, H
    variante %= 4
    if variante == 0:
        return _acabado(_campo(deporte, bw, bh), bw, bh)
    if variante == 1:
        return _acabado(_estadio(deporte, bw, bh), bw, bh, oscuro=0.25)
    if variante == 2:
        f = _campo(deporte, bw, bh)
        big = f.resize((int(bw * 1.9), int(bh * 1.9)), Image.BILINEAR).rotate(28, resample=Image.BILINEAR, expand=False)
        x0, y0 = (big.width - bw) // 2, (big.height - bh) // 2
        f = big.crop((x0, y0, x0 + bw, y0 + bh))
        tint = Image.new("RGB", (bw, bh), _ACENTO.get(deporte, C.TURQUOISE))
        return _acabado(Image.blend(f, tint, 0.18), bw, bh, oscuro=0.5)
    return _acabado(_patron(deporte, bw, bh), bw, bh, oscuro=0.2)


_ACENTO = {"futbol": (30, 190, 90), "basquet": (255, 122, 48), "beisbol": (220, 60, 60), "tenis": (200, 230, 60),
           "atletismo": (230, 70, 60), "natacion": (40, 160, 240), "americano": (150, 90, 40), "ciclismo": (255, 201, 60),
           "golf": (80, 200, 110), "voleibol": (255, 170, 40), "hockey": (90, 160, 255), "general": (25, 200, 180)}


def _estadio(deporte: str, bw: int, bh: int) -> Image.Image:
    """Estadio de noche: cielo, reflectores, tribuna llena y la cancha abajo."""
    acc = _ACENTO.get(deporte, C.TURQUOISE)
    img = _vgrad(bw, bh, (8, 10, 40), (40, 18, 70)).convert("RGBA")
    luz = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    ld = ImageDraw.Draw(luz)
    for k, x in enumerate((bw * 0.12, bw * 0.5, bw * 0.88)):
        ld.polygon([(x - 30, 60), (x + 30, 60), (x + 420 - k * 300, bh * 0.62), (x - 420 - k * 300 + 600, bh * 0.62)],
                   fill=(255, 250, 220, 60))
        ld.ellipse((x - 70, 20, x + 70, 110), fill=(255, 255, 235, 230))
    img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(28)))
    d = ImageDraw.Draw(img)
    top = int(bh * 0.42)
    d.rectangle((0, top, bw, int(bh * 0.66)), fill=(22, 24, 44))
    import random
    rnd = random.Random(deporte)
    for row in range(9):
        y = top + 20 + row * 52
        for x in range(-20, bw + 40, 46):
            col = rnd.choice([(60, 64, 96), (80, 70, 110), (*acc,), (230, 230, 240), (50, 54, 80)])
            d.ellipse((x + rnd.randint(-8, 8), y, x + 34, y + 34), fill=col)
    campo = _campo(deporte, bw, bh).resize((bw, int(bh * 0.36)), Image.BILINEAR)
    img.paste(campo, (0, int(bh * 0.66)))
    d.rectangle((0, int(bh * 0.655), bw, int(bh * 0.67)), fill=(*acc, 255))
    return img.convert("RGB")


def _patron(deporte: str, bw: int, bh: int) -> Image.Image:
    """Degradado de marca con rayos y el balón del deporte repetido de fondo."""
    acc = _ACENTO.get(deporte, C.TURQUOISE)
    img = _vgrad(bw, bh, tuple(int(c * 0.55) for c in acc), (10, 16, 46)).convert("RGBA")
    rays = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    cx, cy = bw / 2, bh * 0.45
    R = bw + bh
    for k in range(14):
        a0, a1 = 2 * math.pi * k / 14, 2 * math.pi * (k + 0.45) / 14
        rd.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)), (cx + R * math.cos(a1), cy + R * math.sin(a1))],
                   fill=(255, 255, 255, 22))
    img.alpha_composite(rays)
    ico = icon(deporte if deporte in DEPORTES else "futbol", 200).copy()
    ico.putalpha(ico.getchannel("A").point(lambda a: a * 0.22))
    for row, y in enumerate(range(-60, bh + 200, 300)):
        for x in range(-100 + (row % 2) * 170, bw + 200, 340):
            r = ico.rotate((x + y) % 360, resample=Image.BILINEAR, expand=True)
            img.alpha_composite(r, (x, y))
    return img.convert("RGB")


def _acabado(field: Image.Image, bw: int, bh: int, oscuro: float = 0.55) -> Image.Image:
    """Oscurece, viñeta y franjas de marca para que el texto siempre resalte."""
    field = field.filter(ImageFilter.GaussianBlur(3))
    shade = Image.new("RGB", (bw, bh), (6, 14, 34))
    field = Image.blend(field, shade, oscuro)
    vign = Image.new("L", (bw, bh), 0)
    vd = ImageDraw.Draw(vign)
    vd.ellipse((-bw * 0.35, -bh * 0.15, bw * 1.35, bh * 1.15), fill=255)
    vign = vign.filter(ImageFilter.GaussianBlur(160))
    dark = Image.new("RGB", (bw, bh), (4, 9, 22))
    field = Image.composite(field, dark, vign)
    fx = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fx)
    for k, col in enumerate((C.TURQUOISE, C.YELLOW)):
        o = k * 70
        fd.polygon([(bw - 420 + o, 0), (bw - 360 + o, 0), (bw - 760 + o, 400), (bw - 820 + o, 400)], fill=(*col, 120))
        fd.polygon([(420 - o, bh), (360 - o, bh), (760 - o, bh - 400), (820 - o, bh - 400)], fill=(*col, 120))
    return Image.alpha_composite(field.convert("RGBA"), fx)


@lru_cache(maxsize=24)
def _campo(deporte: str, bw: int, bh: int, piso: bool = False) -> Image.Image:
    """La cancha de cada deporte, vista desde arriba (sin oscurecer). Con `piso` es el suelo de una escena 3D:
    no lleva nada que deba estar de pie (la bandera del golf se pone aparte, en 3D)."""
    field = Image.new("RGB", (bw, bh), C.NAVY)
    d = ImageDraw.Draw(field)
    white = (235, 240, 245)
    lw = 8
    cx, cy = bw / 2, bh / 2
    if deporte == "futbol" or deporte == "general":
        for i in range(0, bh, 160):
            d.rectangle((0, i, bw, i + 80), fill=(34, 120, 60))
            d.rectangle((0, i + 80, bw, i + 160), fill=(40, 135, 68))
        if deporte == "futbol":      # «general» es para datos de cualquier deporte: pasto liso, sin rayas de fútbol
            d.rectangle((80, 120, bw - 80, bh - 120), outline=white, width=lw)
            d.line((80, cy, bw - 80, cy), fill=white, width=lw)
            d.ellipse((cx - 190, cy - 190, cx + 190, cy + 190), outline=white, width=lw)
            d.rectangle((cx - 330, 120, cx + 330, 420), outline=white, width=lw)
            d.rectangle((cx - 330, bh - 420, cx + 330, bh - 120), outline=white, width=lw)
        else:
            field = Image.blend(field, Image.new("RGB", (bw, bh), C.NAVY_2), 0.6)
    elif deporte == "basquet":
        for i in range(0, bw, 60):
            d.rectangle((i, 0, i + 60, bh), fill=(196, 134, 78) if (i // 60) % 2 else (186, 124, 70))
        d.line((0, cy, bw, cy), fill=white, width=lw)
        d.ellipse((cx - 180, cy - 180, cx + 180, cy + 180), outline=white, width=lw)
        for top in (True, False):
            y0 = 0 if top else bh
            sgn = 1 if top else -1
            d.rectangle((cx - 245, min(y0, y0 + sgn * 580), cx + 245, max(y0, y0 + sgn * 580)), fill=(25, 110, 170), outline=white, width=lw)
            d.arc((cx - 660, y0 - 700 if top else y0 - 700, cx + 660, y0 + 700), 0 if top else 180, 180 if top else 360, fill=white, width=lw)
    elif deporte == "atletismo":
        d.rectangle((0, 0, bw, bh), fill=(190, 70, 55))
        for i in range(9):
            x = 60 + i * (bw - 120) / 8
            d.line((x, 0, x, bh), fill=white, width=lw)
        d.line((0, bh * 0.7, bw, bh * 0.7), fill=white, width=lw * 2)
    elif deporte == "natacion":
        d.rectangle((0, 0, bw, bh), fill=(30, 130, 200))
        for i in range(1, 8):
            x = i * bw / 8
            for y in range(0, bh, 70):
                d.ellipse((x - 16, y, x + 16, y + 50), fill=(255, 210, 60) if (y // 70) % 4 else (230, 60, 60))
            d.rectangle((x - bw / 16 - 12, 200, x - bw / 16 + 12, bh - 200), fill=(20, 60, 110))
    elif deporte == "tenis":
        if piso:   # en 3D la red va más al fondo que el centro (el protagonista juega de este lado): la línea
            from .tiempos import Y_RED_TENIS   # de la red y las de saque se pintan donde va la red (30 unidades = bw)
            cy -= Y_RED_TENIS * bw / 30
        d.rectangle((0, 0, bw, bh), fill=(40, 120, 90))
        d.rectangle((150, 120, bw - 150, bh - 120), fill=(40, 90, 170), outline=white, width=lw)
        d.line((260, 120, 260, bh - 120), fill=white, width=lw)
        d.line((bw - 260, 120, bw - 260, bh - 120), fill=white, width=lw)
        d.line((260, cy - 500, bw - 260, cy - 500), fill=white, width=lw)
        d.line((260, cy + 500, bw - 260, cy + 500), fill=white, width=lw)
        d.line((cx, cy - 500, cx, cy + 500), fill=white, width=lw)
        d.rectangle((120, cy - 10, bw - 120, cy + 10), fill=(230, 230, 230))
    elif deporte == "beisbol":
        for i in range(0, bh, 160):
            d.rectangle((0, i, bw, i + 80), fill=(40, 130, 60))
            d.rectangle((0, i + 80, bw, i + 160), fill=(46, 142, 66))
        dia = [(cx, cy - 420), (cx + 420, cy), (cx, cy + 420), (cx - 420, cy)]
        d.polygon([(x, y + 80) for x, y in dia], fill=(180, 120, 70))
        d.polygon([(cx, cy - 250), (cx + 250, cy + 80), (cx, cy + 330), (cx - 250, cy + 80)], fill=(46, 142, 66))
        for x, y in dia:
            d.rectangle((x - 22, y + 58, x + 22, y + 102), fill=white)
    elif deporte == "americano":
        d.rectangle((0, 0, bw, bh), fill=(40, 128, 62))
        for i in range(11):
            y = 120 + i * (bh - 240) / 10
            d.line((60, y, bw - 60, y), fill=white, width=lw)
            for k in range(1, 4):
                d.line((60 + k * (bw - 120) / 4, y + 40, 60 + k * (bw - 120) / 4, y + 80), fill=white, width=4)
    elif deporte == "ciclismo":
        d.rectangle((0, 0, bw, bh), fill=(70, 74, 84))
        for y in range(0, bh, 180):
            d.rectangle((cx - 14, y, cx + 14, y + 100), fill=(250, 250, 250))
        d.rectangle((60, 0, 80, bh), fill=white)
        d.rectangle((bw - 80, 0, bw - 60, bh), fill=white)
    elif deporte == "golf":
        field.paste(_vgrad(bw, bh, (60, 150, 80), (30, 110, 60)))
        d = ImageDraw.Draw(field)
        if piso:   # el green con su orilla más oscura; la bandera y el hoyo van en 3D (pintados parecían una tabla tirada)
            d.ellipse((cx - 440, cy - 320, cx + 440, cy + 320), fill=(52, 140, 74))
        d.ellipse((cx - 420, cy - 300, cx + 420, cy + 300), fill=(80, 175, 95))
        if not piso:
            d.ellipse((cx + 60, cy - 30, cx + 120, cy + 10), fill=(20, 30, 20))
            d.line((cx + 90, cy - 10, cx + 90, cy - 420), fill=white, width=10)
            d.polygon([(cx + 95, cy - 420), (cx + 300, cy - 360), (cx + 95, cy - 300)], fill=(230, 60, 60))
    elif deporte == "voleibol":
        d.rectangle((0, 0, bw, bh), fill=(225, 190, 130))
        d.rectangle((140, 200, bw - 140, bh - 200), fill=(240, 140, 60), outline=white, width=lw)
        d.line((140, cy - 350, bw - 140, cy - 350), fill=white, width=lw)
        d.line((140, cy + 350, bw - 140, cy + 350), fill=white, width=lw)
        d.rectangle((100, cy - 12, bw - 100, cy + 12), fill=(30, 30, 30))
    elif deporte == "hockey":
        d.rectangle((0, 0, bw, bh), fill=(225, 236, 244))
        d.rectangle((0, cy - 14, bw, cy + 14), fill=(210, 50, 50))
        d.rectangle((0, cy - 520, bw, cy - 500), fill=(40, 80, 190))
        d.rectangle((0, cy + 500, bw, cy + 520), fill=(40, 80, 190))
        d.ellipse((cx - 230, cy - 230, cx + 230, cy + 230), outline=(40, 80, 190), width=lw)
        for y in (cy - 800, cy + 800):
            d.ellipse((cx - 230, y - 230, cx + 230, y + 230), outline=(210, 50, 50), width=lw)
    return field


# ---------------- escenas ----------------

_NUM = re.compile(r"^(\d{1,3}(?:[ ,]\d{3})*|\d+)([.,]\d+)?$")


def _countable(v: dict) -> tuple[float, int, str] | None:
    """Devuelve (valor, decimales, separador) si el número debe contar desde 0."""
    raw = str(v.get("valor", "")).strip()
    m = _NUM.match(raw)
    if not m or v.get("contar") is False:
        return None
    ints = re.sub(r"[ ,]", "", m.group(1))
    dec = m.group(2) or ""
    val = float(ints + ("." + dec[1:] if dec else ""))
    if v.get("contar") is not True and not dec and 1800 <= val <= 2100:  # un año: no se cuenta
        return None
    return val, len(dec) - 1 if dec else 0, (dec[0] if dec else ".")


def _fmt(val: float, decimals: int, sep: str, template: str) -> str:
    """Formatea igual que el valor final: mismos decimales y mismo separador de miles."""
    s = f"{val:,.{decimals}f}"
    thousands = " " if " " in template else ("," if (sep != "," and "," in template) else ("." if sep == "," and "." in template else ""))
    whole, _, frac = s.partition(".")
    whole = whole.replace(",", thousands)
    return whole + (sep + frac if decimals else "")


def _fit_size(text: str, base: int, max_w: int) -> int:
    size = base
    while size > 60 and font(size).getlength(text) > max_w:
        size -= 8
    return size


def _icon_name(v: dict, deporte: str) -> str:
    obj = v.get("objeto")
    if obj == "balon" or not obj:
        return deporte if deporte in DEPORTES else "general"
    return obj


def draw_scene(canvas: Image.Image, v: dict, deporte: str, t: float, dur: float, idx: int) -> None:
    tipo = v.get("tipo", "icono")
    icn = _icon_name(v, deporte)
    if tipo == "pregunta":
        size = 560
        bounce = abs(math.sin(t * math.pi / 0.55)) * 170
        k = pop(t)
        shadow_w = 300 - bounce * 0.6
        sh = Image.new("RGBA", (int(shadow_w * 2) + 4, 56), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((2, 2, sh.width - 2, 54), fill=(0, 0, 0, 90))
        canvas.alpha_composite(sh, (int(W / 2 - sh.width / 2), CY + 330 - 28))
        paste_center(canvas, icon(icn, size), W / 2, CY + 60 - bounce, k, angle=-t * 160 if icn not in ("cronometro", "trofeo", "medalla", "atletismo", "natacion") else 0)
        q = text_sprite("?", 520, C.YELLOW, stroke=10, stroke_fill=C.NAVY)
        paste_center(canvas, q, W / 2 + 250, CY - 300, pop(t, 0.15) * (1 + 0.05 * math.sin(t * 6)), angle=12)
        if v.get("texto"):
            paste_center(canvas, text_sprite(v["texto"], _fit_size(v["texto"], 170, W - 160), C.WHITE, 6), W / 2, CY + 520, pop(t, 0.3))
    elif tipo == "numero":
        if v.get("etiqueta"):
            paste_center(canvas, text_sprite(v["etiqueta"], 120, C.TURQUOISE, 4), W / 2, CY - 400, pop(t))
        ic = icon(icn, 260)
        paste_center(canvas, ic, W / 2, CY - 210 if not v.get("etiqueta") else CY - 650, pop(t, 0.05),
                     angle=math.sin(t * 3) * 8)
        if icn in ("cronometro", "atletismo", "natacion"):
            stopwatch_hand(canvas, W / 2, CY - 210 if not v.get("etiqueta") else CY - 650, int(260 * pop(t, 0.05)), t)
        raw = str(v.get("valor", ""))
        cnt = _countable(v)
        if cnt:
            val, dec, sep = cnt
            frac = ease_out(min(t / 1.1, 1.0))
            shown = _fmt(val * frac, dec, sep, raw) if frac < 1 else raw
            size = _fit_size(raw, 400, W - 120)
            spr = text_sprite(shown, size, C.YELLOW, 10)
            paste_center(canvas, spr, W / 2, CY + 60, 1.0 + (0.12 * (1 - ease_out((t - 1.1) / 0.3)) if t > 1.1 else 0))
        else:
            size = _fit_size(raw, 400, W - 120)
            paste_center(canvas, text_sprite(raw, size, C.YELLOW, 10), W / 2, CY + 60, pop(t, 0.1))
        if v.get("unidad"):
            paste_center(canvas, text_sprite(v["unidad"], 150, C.WHITE, 6), W / 2, CY + 330, pop(t, 0.35))
    elif tipo == "marcador":
        k = pop(t)
        panel = _scoreboard(v)
        paste_center(canvas, panel, W / 2, CY, k)
        if v.get("extra"):
            paste_center(canvas, text_sprite(v["extra"], 100, C.NAVY, 0, shadow=False), W / 2, CY - 207, pop(t, 0.2))
        paste_center(canvas, icon(icn, 230), W / 2, CY + 400, pop(t, 0.3), angle=-t * 90 if icn in DEPORTES else 0)
    elif tipo == "comparacion":
        _comparison(canvas, v, t)
    elif tipo == "linea_tiempo":
        _timeline(canvas, v, t, dur)
    elif tipo == "cierre":
        paste_center(canvas, icon(icn, 420), W / 2, CY - 160, pop(t), angle=-t * 120 if icn in DEPORTES else 0)
        paste_center(canvas, _wordmark(), W / 2, CY + 230, pop(t, 0.2))
        q = text_sprite("?", 300, C.YELLOW, 8)
        paste_center(canvas, q, W / 2 + 260, CY - 360, pop(t, 0.4) * (1 + 0.06 * math.sin(t * 6)), angle=12)
    else:  # icono
        size = 620
        paste_center(canvas, icon(icn, size), W / 2, CY, pop(t) * (1 + 0.03 * math.sin(t * 4)),
                     angle=-t * 70 if icn in DEPORTES and icn not in ("atletismo", "natacion", "americano", "hockey") else math.sin(t * 2.5) * 6)
        if icn in ("cronometro", "atletismo", "natacion"):
            stopwatch_hand(canvas, W / 2, CY, int(size * pop(t)), t)
        if v.get("texto"):
            paste_center(canvas, text_sprite(v["texto"], _fit_size(v["texto"], 230, W - 140), C.YELLOW, 8), W / 2, CY + 470, pop(t, 0.25))


@lru_cache(maxsize=32)
def _scoreboard_cached(a: str, b: str, ga: str, gb: str, has_extra: bool) -> Image.Image:
    pw, ph = 980, 400
    img = Image.new("RGBA", (pw, ph + 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if has_extra:
        d.rounded_rectangle((pw / 2 - 210, 0, pw / 2 + 210, 150), radius=28, fill=C.YELLOW)
    d.rounded_rectangle((0, 100, pw, 100 + ph), radius=40, fill=(*C.NAVY_2, 245), outline=C.TURQUOISE, width=10)
    d.rectangle((pw / 2 - 4, 140, pw / 2 + 4, 60 + ph), fill=(255, 255, 255, 60))
    for txt, x, col, size in ((a, pw * 0.13, C.WHITE, 105), (b, pw * 0.87, C.WHITE, 105),
                              (ga, pw * 0.37, C.YELLOW, 200), (gb, pw * 0.63, C.YELLOW, 200)):
        s = text_sprite(txt, size, col, 0, shadow=False)
        img.alpha_composite(s, (int(x - s.width / 2), int(100 + ph / 2 - s.height / 2)))
    return img


def _scoreboard(v: dict) -> Image.Image:
    return _scoreboard_cached(str(v.get("local", "")), str(v.get("visitante", "")), str(v.get("goles_local", "")),
                              str(v.get("goles_visitante", "")), bool(v.get("extra")))


def _num(x) -> float:
    try:
        return float(str(x).replace(",", "").replace(" ", ""))
    except ValueError:
        return 0.0


def _comparison(canvas: Image.Image, v: dict, t: float) -> None:
    items = v.get("items", [])[:3]
    if not items:
        return
    vals = [_num(it.get("valor")) for it in items]
    top = max(vals) or 1
    n = len(items)
    gap = W / (n + 1)
    base_y = CY + 420
    max_h = 760
    d = ImageDraw.Draw(canvas)
    colors = [C.TURQUOISE, C.YELLOW, C.ORANGE]
    for i, (it, val) in enumerate(zip(items, vals)):
        x = gap * (i + 1)
        grow = ease_out((t - 0.15 - i * 0.25) / 0.8)
        h = max_h * (val / top) * grow
        if h > 2:
            d.rounded_rectangle((x - 120, base_y - h, x + 120, base_y), radius=24, fill=colors[i % 3])
        paste_center(canvas, text_sprite(str(it.get("valor", "")), _fit_size(str(it.get("valor", "")), 130, int(gap) - 10), C.WHITE, 6),
                     x, base_y - h - 90, pop(t, 0.15 + i * 0.25 + 0.6))
        paste_center(canvas, text_sprite(str(it.get("etiqueta", "")), _fit_size(str(it.get("etiqueta", "")), 110, int(gap) - 10), C.WHITE, 5),
                     x, base_y + 90, pop(t, 0.1 + i * 0.2))
    if v.get("unidad"):
        paste_center(canvas, text_sprite(v["unidad"], 120, C.TURQUOISE, 5), W / 2, CY - 520, pop(t))


def _timeline(canvas: Image.Image, v: dict, t: float, dur: float) -> None:
    years = [str(y) for y in v.get("anios", [])][:4]
    if not years:
        return
    d = ImageDraw.Draw(canvas)
    x0, x1, y = 120, W - 120, CY + 80
    grow = ease_out(t / 0.6)
    d.rounded_rectangle((x0, y - 10, x0 + (x1 - x0) * grow, y + 10), radius=10, fill=C.WHITE)
    n = len(years)
    step = max((dur - 0.6) / n, 0.35)
    for i, yr in enumerate(years):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        k = pop(t, 0.4 + i * step)
        if k <= 0:
            continue
        r = 34 * k
        col = C.YELLOW if i == n - 1 else C.TURQUOISE
        d.ellipse((x - r, y - r, x + r, y + r), fill=col, outline=C.NAVY, width=6)
        size = _fit_size(yr, 150 if n <= 3 else 120, int((x1 - x0) / n) - 10)
        paste_center(canvas, text_sprite(yr, size, col, 6), x, y - 170 if i % 2 == 0 else y + 170, k)
    icn = _icon_name(v, v.get("_deporte", "general"))
    paste_center(canvas, icon(icn, 300), W / 2, CY - 420, pop(t), angle=math.sin(t * 3) * 8)


@lru_cache(maxsize=1)
def _wordmark() -> Image.Image:
    a = text_sprite("ENTY", 210, C.TURQUOISE, 8)
    b = text_sprite("SPORTS", 210, C.YELLOW, 8)
    img = Image.new("RGBA", (a.width + b.width - 30, max(a.height, b.height)), (0, 0, 0, 0))
    img.alpha_composite(a, (0, 0))
    img.alpha_composite(b, (a.width - 30, 0))
    return img


# ---------------- render de todo el video ----------------

def camara(canvas: Image.Image, t: float, dur: float, idx: int, out_size: tuple[int, int]) -> Image.Image:
    """Cámara viva: "golpe" de zoom al entrar, acercamiento lento durante la escena y un leve vaivén."""
    cw0, ch0 = canvas.size
    punch = 0.06 * (1 - ease_out(min(t / 0.4, 1.0)))
    z = 1.0 + 0.045 * (t / max(dur, 0.1)) + punch
    cw, ch = cw0 / z, ch0 / z
    x0 = (cw0 - cw) / 2 + math.sin(t * 0.9 + idx) * (cw0 - cw) * 0.25
    y0 = (ch0 - ch) / 2 + math.cos(t * 0.7 + idx) * (ch0 - ch) * 0.2
    return canvas.resize(out_size, Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


def particulas(frame: Image.Image, t_abs: float, n: int = 22) -> None:
    """Chispitas de colores que flotan hacia arriba."""
    w, h = frame.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(n):
        sp = 40 + (i * 37) % 70
        x = (i * 263 + 90 * math.sin(t_abs * 0.5 + i)) % w
        y = h - ((t_abs * sp + i * 149) % (h + 60)) + 30
        r = 3 + (i % 4) * 2
        col = (C.YELLOW, C.TURQUOISE, C.WHITE)[i % 3]
        a = int(70 + 60 * math.sin(t_abs * 2 + i))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(*col, a))
    frame.alpha_composite(layer)


def transicion(prev: Image.Image, cur: Image.Image, k: float, tipo: int) -> Image.Image:
    """0 barrido a la izquierda, 1 barrido hacia arriba, 2 zoom con destello, 3 barrido a la derecha."""
    w, h = cur.size
    frame = Image.new("RGBA", (w, h), (*C.NAVY, 255))
    if tipo == 0:
        frame.paste(prev, (int(-w * k), 0)); frame.paste(cur, (int(w * (1 - k)), 0))
    elif tipo == 3:
        frame.paste(prev, (int(w * k), 0)); frame.paste(cur, (int(-w * (1 - k)), 0))
    elif tipo == 1:
        frame.paste(prev, (0, int(-h * k))); frame.paste(cur, (0, int(h * (1 - k))))
    else:
        if k < 0.5:
            z = 1 + 0.5 * k
            p = prev.resize((int(w * z), int(h * z)), Image.BILINEAR)
            frame.paste(p, (-(p.width - w) // 2, -(p.height - h) // 2))
        else:
            frame = cur.copy().convert("RGBA")
        frame.alpha_composite(Image.new("RGBA", (w, h), (255, 255, 255, int(DESTELLO * (1 - abs(k - 0.5) * 2)))))
    return frame


def tipo_transicion(idx: int) -> int:
    return (0, 1, 3, 2)[idx % 4]


TRANS_S = 0.28
DESTELLO = 110           # opacidad máxima (0-255) del destello de la transición con zoom: un parpadeo, no un flashazo


USAR_3D = os.getenv("SPORTS_3D", "0") == "1"
BLENDER_PY = os.getenv("ENTY_BLENDER_PYTHON", "python3.11")
# La miniatura usa el actor profesional (sports/actor3d.py), que pide Blender 5.2; si no hay, sale con el muñeco.
BLENDER_PY_PORTADA = os.getenv("ENTY_BLENDER_PYTHON_PORTADA") or BLENDER_PY
FPS_3D = 30
INTENTOS_3D = 2         # veces que se intenta un pedazo antes de que la escena caiga a 2D
TROZO_3D = 45            # cuadros por pedazo de trabajo (se reparten entre muchas máquinas)


class Escena3D:
    """Cuadros 3D (Blender) de una escena, ya escalados al tamaño del video y a 30 fps (mezclando cuadros vecinos)."""

    def __init__(self, carpeta: Path, size: tuple[int, int]):
        self.files = sorted(carpeta.glob("*.png"))
        self.size = size
        self._cache: dict[int, Image.Image] = {}

    def _get(self, i: int) -> Image.Image:
        i = max(0, min(i, len(self.files) - 1))
        if i not in self._cache:
            if len(self._cache) > 4:
                self._cache.pop(min(self._cache))
            self._cache[i] = Image.open(self.files[i]).convert("RGBA").resize(self.size, Image.BICUBIC)
        return self._cache[i]

    def frame(self, t: float) -> Image.Image:
        x = t * FPS_3D
        i, k = int(x), x - int(x)
        a = self._get(i)
        return a.copy() if k < 0.25 or i + 1 >= len(self.files) else Image.blend(a, self._get(i + 1), 0.5)


ORILLA_ALBERCA = 3.4   # hasta dónde llega el piso junto a la alberca en las escenas 3D de pie (y del mundo)


def _orilla_alberca(bw: int, bh: int) -> Image.Image:
    """Piso de las escenas 3D de natación donde los personajes están de pie: están en la orilla, sobre losetas,
    y la alberca queda detrás con sus carriles alejándose. (Nadie se para sobre el agua.) El piso 3D mide 30
    unidades de ancho y va centrado, así que aquí se dibuja a esa escala."""
    u = bw / 30.0                                     # pixeles por unidad del mundo
    alto = bh / u

    def px(x: float) -> float:
        return (x + 15.0) * u

    def py(y: float) -> float:
        return (alto / 2 - y) * u

    im = Image.new("RGB", (bw, bh), (128, 146, 160))  # losetas
    d = ImageDraw.Draw(im)
    junta = (98, 116, 130)
    x = -15.0
    while x <= 15.0:
        d.line((px(x), py(ORILLA_ALBERCA), px(x), bh), fill=junta, width=max(2, int(0.04 * u)))
        x += 0.9
    y = ORILLA_ALBERCA - 0.9
    while y > -alto / 2:
        d.line((0, py(y), bw, py(y)), fill=junta, width=max(2, int(0.04 * u)))
        y -= 0.9
    d.rectangle((0, 0, bw, py(ORILLA_ALBERCA)), fill=(30, 130, 200))                               # agua
    for n in range(-7, 8):                                                                          # carriles
        xc = n * 2.2
        d.rectangle((px(xc - 0.13), 0, px(xc + 0.13), py(ORILLA_ALBERCA + 1.2)), fill=(20, 70, 125))   # línea del fondo
        d.rectangle((px(xc - 0.45), py(ORILLA_ALBERCA + 1.2), px(xc + 0.45), py(ORILLA_ALBERCA + 0.95)), fill=(20, 70, 125))
        xr, k, y = xc + 1.1, 0, ORILLA_ALBERCA + 0.25                                               # corchera
        while y < alto / 2:
            d.ellipse((px(xr - 0.11), py(y + 0.3), px(xr + 0.11), py(y)), fill=(230, 60, 60) if k % 4 == 0 else (255, 210, 60))
            y += 0.36
            k += 1
    d.rectangle((0, py(ORILLA_ALBERCA), bw, py(ORILLA_ALBERCA - 0.4)), fill=(214, 222, 230))        # borde de la alberca
    d.line((0, py(ORILLA_ALBERCA - 0.4), bw, py(ORILLA_ALBERCA - 0.4)), fill=junta, width=max(2, int(0.05 * u)))
    return im


def _campo_png(deporte: str, horizontal: bool, out: Path) -> Path:
    """Cancha al doble de resolución (suavizada) para que las líneas no se vean pixeleadas en 3D."""
    bw, bh = (2884, 1544) if horizontal else (1220, 1920)
    im = _orilla_alberca(bw, bh) if deporte == "natacion" else _campo(deporte, bw, bh, piso=True)
    im.resize((im.width * 2, im.height * 2), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2)).save(out)
    return out


def blender_cmd(visual: dict, deporte: str, dur: float, idx: int, campo: Path, salida: Path, horizontal: bool,
                cuadros: str | None = None) -> list[str]:
    escala = os.getenv("SPORTS_3D_ESCALA_LARGO" if horizontal else "SPORTS_3D_ESCALA", "75" if horizontal else "100")
    cmd = [BLENDER_PY, "-m", "sports.escena3d", json.dumps(visual, ensure_ascii=False), "--deporte", deporte,
           "--segundos", f"{dur:.3f}", "--fps", str(FPS_3D), "--salida", str(salida), "--idx", str(idx),
           "--campo", str(campo), "--escala", escala, "--muestras", os.getenv("SPORTS_3D_MUESTRAS", "8")]
    if horizontal:
        cmd.append("--horizontal")
    if cuadros:
        cmd += ["--cuadros", cuadros]
    return cmd


def cuadros_3d(dur: float) -> int:
    """Cuántos cuadros tiene una escena 3D. Blender recibe la duración con tres decimales, así que aquí se cuenta con la
    misma: si no, a veces se esperaba un cuadro de más y la escena entera salía en 2D plano (revisión del 25 dic)."""
    return max(2, int(round(round(dur, 3) * FPS_3D)))


def unidades_3d(escenas: list[dict]) -> list[dict]:
    """Parte cada escena en pedazos de TROZO_3D cuadros. escenas: [{carpeta, visual, deporte, dur, idx, horizontal}]."""
    out = []
    for e in escenas:
        n = cuadros_3d(e["dur"])
        for a in range(1, n + 1, TROZO_3D):
            out.append({**e, "desde": a, "hasta": min(n, a + TROZO_3D - 1)})
    return out


def render_unidad(u: dict) -> bool:
    """Renderiza un pedazo (cuadros desde-hasta) y lo deja como <carpeta>/trozos/NNNNN.mp4."""
    carpeta = Path(u["carpeta"])
    trozo = carpeta / "trozos" / f"{u['desde']:05d}.mp4"
    if trozo.exists():
        return True
    tmp = carpeta / f"tmp_{u['desde']:05d}"
    carpeta.mkdir(parents=True, exist_ok=True)
    campo = _campo_png(u["deporte"], u["horizontal"], carpeta / "campo.png") if not (carpeta / "campo.png").exists() \
        else carpeta / "campo.png"
    # Blender a veces se cae solo, sin mensaje (3 de 390 pedazos el 22 dic), y con un pedazo perdido la escena entera
    # salía en 2D plano: se intenta otra vez antes de darlo por perdido.
    for intento in range(1, INTENTOS_3D + 1):
        r = subprocess.run(blender_cmd(u["visual"], u["deporte"], u["dur"], u["idx"], campo, tmp, u["horizontal"],
                                       f"{u['desde']}-{u['hasta']}"), cwd=str(C.ROOT), capture_output=True, text=True)
        pngs = sorted(tmp.glob("*.png"))
        if r.returncode == 0 and len(pngs) == u["hasta"] - u["desde"] + 1:
            break
        print(f"   (falló el pedazo {u['desde']}-{u['hasta']} de {carpeta.name}, intento {intento} de {INTENTOS_3D}: "
              f"código {r.returncode}, {len(pngs)} cuadros) {r.stderr[-300:]}", flush=True)
        for p in pngs:
            p.unlink()
    else:
        return False
    trozo.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(FPS_3D), "-start_number",
                    str(u["desde"]), "-i", str(tmp / "%05d.png"), "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                    "-pix_fmt", "yuv420p", str(trozo)], check=True)
    if (tmp / "etiqueta.json").exists():     # laboratorio 3D: dónde va la palabra de la cifra (la escribe el montaje)
        (tmp / "etiqueta.json").replace(trozo.parent / "etiqueta.json")
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    return True


def carpeta_3d(slug: str, idx: int) -> Path:
    return C.OUT / "prep" / slug / "3d" / f"{idx:03d}"


def escena_3d(visual: dict, deporte: str, dur: float, idx: int, carpeta: Path, size: tuple[int, int],
              horizontal: bool = False, solo_existente: bool = False) -> "Escena3D | None":
    """Cuadros 3D con físicas de una escena: une los pedazos ya hechos en otras máquinas (trozos/*.mp4) o, si no
    hay y se permite, la renderiza aquí. Si falta algo o Blender falla regresa None y la escena va en 2D."""
    cuadros = carpeta / "cuadros"
    n = cuadros_3d(dur)
    trozos = sorted((carpeta / "trozos").glob("*.mp4"))
    if not any(cuadros.glob("*.png")) and trozos:
        esperados = len(range(1, n + 1, TROZO_3D))
        if len(trozos) < esperados:
            print(f"   (faltan pedazos 3D de la escena {idx + 1}: {len(trozos)}/{esperados}; va en 2D)", flush=True)
            return None
        cuadros.mkdir(parents=True, exist_ok=True)
        lst = carpeta / "trozos.txt"
        lst.write_text("".join(f"file '{t.resolve()}'\n" for t in trozos))
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                        str(cuadros / "%05d.png")], check=True)
    if not any(cuadros.glob("*.png")):
        if solo_existente:
            return None
        carpeta.mkdir(parents=True, exist_ok=True)
        campo = _campo_png(deporte, horizontal, carpeta / "campo.png")
        r = subprocess.run(blender_cmd(visual, deporte, dur, idx, campo, cuadros, horizontal), cwd=str(C.ROOT),
                           capture_output=True, text=True)
        if r.returncode != 0:
            print(f"   (3D falló en la escena {idx + 1}; uso 2D) {r.stderr[-400:]}", flush=True)
            return None
    e = Escena3D(cuadros, size)
    return e if e.files else None


def completo_en_3d(guion: dict, durs: list[float]) -> bool:
    """¿Están todas las escenas del Short en 3D, con todos sus cuadros? Si falta una sola, el Short sale entero en 2D
    ilustrado: mezclar los dos estilos en un video se vería como un error."""
    for idx, (sc, dur) in enumerate(zip(guion["scenes"], durs)):
        e = escena_3d(sc.get("visual", {}), sc.get("deporte", guion.get("deporte", "general")), dur, idx, carpeta_3d(guion["slug"], idx),
                      (W, H), solo_existente=True)
        if e is None or len(e.files) < cuadros_3d(dur):
            print(f"   (la escena {idx + 1} no está completa en 3D)", flush=True)
            return False
    return True


ARTE_S = 1.2          # de qué segundo sale el cuadro de la miniatura


def render_video(guion: dict, durs: list[float], out: Path, idioma: str = "es", arte: Path | None = None) -> list[bool]:
    """Arma el video mudo. Regresa, por escena, si salió en 3D (para sincronizar los efectos de sonido). Los Shorts en 3D llevan
    sus subtítulos; `arte` guarda un cuadro de la primera escena sin ellos, para la miniatura."""
    from . import ilustrado
    deporte = guion.get("deporte", "general")
    en_3d = []
    total_frames = sum(int(round(d * C.FPS)) for d in durs)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(C.FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
         "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    prev_last = None
    done = 0
    t_abs = 0.0
    for idx, (sc, dur) in enumerate(zip(guion["scenes"], durs)):
        v = dict(sc.get("visual", {}))
        v["_deporte"] = deporte
        dep = sc.get("deporte", deporte)
        bg = background(dep, idx)  # cada escena con otro fondo
        frames = int(round(dur * C.FPS))
        e3d = escena_3d(sc.get("visual", {}), dep, dur, idx, carpeta_3d(guion["slug"], idx), (W, H),
                        solo_existente=os.getenv("SPORTS_3D_LOCAL", "0") != "1") if USAR_3D else None
        en_3d.append(e3d is not None)
        etiqueta = None
        if e3d is not None and lab3d.ACTIVO:       # los Shorts en 3D: la palabra de la cifra, en el idioma del video
            etiqueta = lab3d.leer_etiqueta(carpeta_3d(guion["slug"], idx))
        last = None
        for f in range(frames):
            t = f / C.FPS
            if e3d is not None:
                canvas = e3d.frame(t)  # la cámara ya se mueve dentro de la escena 3D
                if etiqueta:
                    canvas = lab3d.poner_etiqueta(canvas, etiqueta, t, idioma)
            else:
                off = int(DRIFT * (f / max(frames - 1, 1)))
                if idx % 2:
                    off = DRIFT - off
                canvas = bg.crop((off, 0, off + W, H))
                draw_scene(canvas, v, dep, t, dur, idx)
                canvas = camara(canvas, t, dur, idx, (W, H))
            if prev_last is not None and t < TRANS_S:
                canvas = transicion(prev_last, canvas, ease_out(t / TRANS_S), tipo_transicion(idx))
            last = canvas
            out_f = canvas
            if e3d is None:   # las chispas son del estilo 2D; sobre una escena 3D solo ensucian la imagen
                out_f = canvas.copy()
                particulas(out_f, t_abs + t, 18)
            if lab3d.ACTIVO:
                if arte is not None and idx == 0 and f == min(frames - 1, int(ARTE_S * C.FPS)):
                    out_f.convert("RGB").save(arte)
                out_f = out_f.convert("RGB")       # una copia: la transición usa el cuadro sin subtítulos
                inicio = 0.3 if idx == 0 else 0.0
                ilustrado.subtitulos(out_f, sc.get(f"narration_{idioma}", ""), t, max(0.5, dur - C.SCENE_PAD_S - inicio), inicio,
                                     lab3d.SUBT_Y)
            proc.stdin.write(out_f.convert("RGB").tobytes())
            done += 1
        prev_last = last
        t_abs += dur
        print(f"   escena {idx + 1}: {frames} cuadros", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falló al armar el video")
    assert done == total_frames
    return en_3d


# ---------- arte 3D de las miniaturas ----------

def ruta_arte_portada(base: Path) -> Path:
    """Dónde queda el arte 3D de la miniatura de un video (base = carpeta de prep del Short o del largo). Va junto
    a los pedazos 3D para que suba y baje con ellos entre máquinas."""
    return base / "3d" / "portada" / "trozos" / "portada3d.png"


def render_arte_portada(deporte: str, horizontal: bool, out: Path) -> bool:
    """Renderiza en Blender el arte de la miniatura (sin letras). Nunca tumba nada: si falla, la miniatura sale
    con el diseño 2D de siempre."""
    from .tiempos import BALON
    dep = deporte if deporte in BALON and deporte != "general" else "futbol"
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        campo = _campo_png(dep, horizontal, out.parent / "campo_portada.png")
        cmd = [BLENDER_PY_PORTADA, "-m", "sports.escena3d", "{}", "--deporte", dep, "--portada", "--salida", str(out),
               "--muestras", os.getenv("SPORTS_PORTADA_MUESTRAS", "64"), "--campo", str(campo)]
        if horizontal:
            cmd.append("--horizontal")
        subprocess.run(cmd, check=True, timeout=1500, stdout=subprocess.DEVNULL)
        (out.parent / "campo_portada.png").unlink(missing_ok=True)
        return out.exists()
    except Exception as exc:  # noqa: BLE001
        print(f"   (sin arte 3D de miniatura: {str(exc)[:200]})", flush=True)
        return False
