"""Videos largos educativos (horizontales, 1920x1080) con Enty como narrador.

Enty está a la izquierda, platicando con los niños, y a la derecha hay una pizarra donde los dibujos van
apareciendo mientras habla: números para contar, letras, formas, colores, animales, preguntas para pensar…
También puede haber partes de cuento con los amigos (tipo "escena").

Uso:
  python -m enty.largo siguiente                       # qué guion de largos/ toca producir
  python -m enty.largo voces largos/001.json --parte 0 --de 8   # una parte de las voces (en paralelo)
  python -m enty.largo montar largos/001.json [--publicar]      # arma el video y lo programa en YouTube
  python -m enty.largo muestra largos/001.json        # cuadros de muestra sin voz (para revisar)

Formato del guion: ver LARGOS.md.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time
from datetime import date
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from salud import limites

from . import config, dibujos
from .cast import DRAW, INK, TALK, sprite
from .scene import BG_H, GROUND_Y, background_svg

W, H, FPS = 1920, 1080, 30
BG_WIDE = round(BG_H * 16 / 9)       # fondo ancho en las mismas unidades que el vertical
K = H / BG_H                         # de unidades del fondo a pixeles del video
FEET_Y = int((GROUND_Y + 170) * K)   # donde pisan los personajes
CARD = (650, 60, 1870, 790)          # pizarra (x0, y0, x1, y1)
ENTY_X, ENTY_H = 330, 540
FONT = config.ASSETS / "fonts" / "Baloo2.ttf"
HISTORY = config.DATA / "historial_largos.json"
LARGOS = config.ROOT / "largos"
HORA_LARGO = os.getenv("ENTY_HORA_LARGO", "13:00")
FADE_S = 0.3
POP_S = 0.42
TIPOS = ("titulo", "grande", "contar", "items", "pregunta", "escena")
ACCIONES = ("quieto", "saltar", "saludar", "bailar", "caminar", "volar", "temblar")
FLYERS = {"lumi", "kiki", "nubi"}
BASE_HEIGHT = {"enty": 560, "lumi": 400, "nubi": 430, "tito": 450, "kiki": 400}


# ---------- utilidades de dibujo ----------

@lru_cache(maxsize=8)
def _font(size: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT), size)
    try:
        f.set_variation_by_name("ExtraBold")
    except Exception:  # noqa: BLE001 — si la fuente no es variable, igual sirve
        pass
    return f


@lru_cache(maxsize=512)
def text_img(text: str, size: int, fill: str = INK, stroke: int = 0) -> Image.Image:
    f = _font(size)
    box = f.getbbox(text, stroke_width=stroke)
    w, h = box[2] - box[0] + 8, box[3] - box[1] + 8
    im = Image.new("RGBA", (max(w, 1), max(h, 1)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - box[0], 4 - box[1]), text, font=f, fill=fill,
                            stroke_width=stroke, stroke_fill=INK if stroke else None)
    return im


def _fit_text(text: str, max_w: int, size: int, stroke: int = 0, fill: str = INK) -> Image.Image:
    im = text_img(text, size, fill, stroke)
    while im.width > max_w and size > 30:
        size = int(size * 0.9)
        im = text_img(text, size, fill, stroke)
    return im


def _wrap(text: str, max_w: int, size: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if text_img(test, size).width <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])


def _ease_back(p: float) -> float:
    c1 = 1.70158 * 1.2
    c3 = c1 + 1
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2


def _pop(t: float, t0: float) -> float | None:
    if t < t0:
        return None
    p = (t - t0) / POP_S
    return 1.0 if p >= 1 else max(0.01, _ease_back(p))


def _paste_center(canvas: Image.Image, img: Image.Image, cx: float, cy: float, k: float = 1.0, alpha: float = 1.0):
    if k != 1.0:
        img = img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.BILINEAR)
    if alpha < 1.0:
        img = img.copy()
        img.putalpha(img.getchannel("A").point(lambda a: int(a * alpha)))
    canvas.paste(img, (int(cx - img.width / 2), int(cy - img.height / 2)), img)


@lru_cache(maxsize=16)
def _bg(lugar: str, hora: str, astro: bool = True) -> Image.Image:
    """`astro=False`: el fondo sin su sol ni su luna, para cuando la escena trae los suyos."""
    import cairosvg

    svg = background_svg(lugar, hora, 7, w=BG_WIDE, cielo="" if astro else "sin_astro")
    png = cairosvg.svg2png(bytestring=svg.encode(),
                           output_width=W, output_height=H)
    return Image.open(BytesIO(png)).convert("RGB")


@lru_cache(maxsize=1)
def _card() -> Image.Image:
    import cairosvg

    x0, y0, x1, y1 = CARD
    w, h = x1 - x0 + 40, y1 - y0 + 40
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">'
           f'<rect x="22" y="28" width="{w - 40}" height="{h - 40}" rx="46" fill="{INK}" opacity=".25"/>'
           f'<rect x="12" y="12" width="{w - 40}" height="{h - 40}" rx="46" fill="#FFF8E7" stroke="{INK}" stroke-width="10"/>'
           f'<rect x="34" y="34" width="{w - 84}" height="{h - 84}" rx="32" fill="none" stroke="#F2D9A7" stroke-width="5" stroke-dasharray="2 18" stroke-linecap="round"/>'
           f'</svg>')
    return Image.open(BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert("RGBA")


@lru_cache(maxsize=24)
def _base(lugar: str, hora: str, card: bool, astro: bool = True) -> Image.Image:
    im = _bg(lugar, hora, astro).copy().convert("RGBA")
    if card:
        c = _card()
        im.paste(c, (CARD[0] - 12, CARD[1] - 12), c)
    return im


# ---------- plan de cada parte: qué elementos aparecen y cuándo ----------

CONTAR_MAX = 20


def cuantos(vis: dict) -> int:
    """Cuántos dibujos lleva una tarjeta `grande`: los que dice su número, de 1 a 20. Al enseñar «doce» se veía un solo
    pez, y «quince mariposas» era una (revisión del 23 dic)."""
    txt = str(vis.get("texto", "")).strip()
    return int(txt) if vis.get("item") and txt.isdigit() and 1 <= int(txt) <= CONTAR_MAX else 1


def _grid(n: int, box: tuple[int, int, int, int], max_cell: int = 300) -> tuple[list[tuple[float, float]], int]:
    x0, y0, x1, y1 = box
    best = None
    for r in (1, 2, 3) if n <= 12 else (3, 4, 5):  # el acomodo que deja los dibujos más grandes
        c = math.ceil(n / r)
        size = min((x1 - x0) / c, (y1 - y0) / r, max_cell)
        if best is None or size > best[0] + 1:
            best = (size, r, c)
    cell, rows, cols = best
    pts = []
    for i in range(n):
        r, c = divmod(i, cols)
        in_row = min(cols, n - r * cols)
        rx0 = (x0 + x1) / 2 - in_row * cell / 2
        ry0 = (y0 + y1) / 2 - rows * cell / 2
        pts.append((rx0 + (c + 0.5) * cell, ry0 + (r + 0.5) * cell))
    return pts, int(cell)


def _stagger(n_new: int, start: float, dur: float, gap_max: float = 0.7) -> list[float]:
    if n_new <= 0:
        return []
    gap = min(gap_max, max(0.18, (dur - start - 0.6) / max(n_new, 1)))
    return [start + i * gap for i in range(n_new)]


def _same_series(a: dict | None, b: dict, key: str) -> bool:
    return bool(a) and a.get("tipo") == b.get("tipo") and a.get(key) == b.get(key)


def plan(vis: dict, prev: dict | None, dur: float, speech: float) -> list[dict]:
    """Lista de elementos con su momento de aparición (t0, segundos dentro de la parte)."""
    tipo = vis.get("tipo", "grande")
    x0, y0, x1, y1 = CARD
    pad = 50
    inner = (x0 + pad, y0 + pad, x1 - pad, y1 - pad)
    els: list[dict] = []

    if tipo == "titulo":
        size = 120
        lines = _wrap(vis.get("texto", ""), inner[2] - inner[0], size)
        has_items = bool(vis.get("items"))
        total_h = len(lines) * size * 1.05
        # con dibujos el título sube y ellos llenan lo que queda: salían chiquitos en un cartel casi vacío (27 dic)
        top = inner[1] + 10 if has_items else (y0 + y1) / 2 - total_h / 2
        t = 0.15
        for li, line in enumerate(lines):
            colors = ["#FF5A5F", "#FF9F43", "#3DD6C6", "#4C8DF6", "#A66CFF", "#5CC93C"]
            words = line.split()
            imgs = [text_img(w, size, colors[(li * 3 + wi) % len(colors)], 7) for wi, w in enumerate(words)]
            space = size * 0.28
            lw = sum(i.width for i in imgs) + space * (len(imgs) - 1)
            cx = (x0 + x1) / 2 - lw / 2
            for im in imgs:
                els.append({"img": im, "x": cx + im.width / 2, "y": top + li * size * 1.05 + size / 2, "t0": t, "bob": 5})
                cx += im.width + space
                t += 0.14
        if has_items:
            pts, cell = _grid(len(vis["items"]), (inner[0], top + total_h + 30, inner[2], y1 - 40), 400)
            for (px, py), spec, t0 in zip(pts, vis["items"], _stagger(len(vis["items"]), t + 0.1, dur, 0.3)):
                els.append({"spec": spec, "size": int(cell * 0.85), "x": px, "y": py, "t0": t0, "sfx": "pop"})

    elif tipo == "grande":
        col = dibujos.color(vis.get("color"), "rojo") if vis.get("color") else "#4C8DF6"
        item, sub = vis.get("item"), vis.get("sub")
        cx = x0 + 330 if item else (x0 + x1) / 2
        big = _fit_text(vis.get("texto", ""), 560 if item else inner[2] - inner[0], 360, 12, col)
        els.append({"img": big, "x": cx, "y": (y0 + y1) / 2 - (40 if sub and not item else 0), "t0": 0.15, "sfx": "pop", "bob": 6})
        if item:
            n = cuantos(vis)
            if n == 1:
                els.append({"spec": item, "size": 400, "x": x1 - 330, "y": (y0 + y1) / 2 - 40, "t0": 0.6, "sfx": "boing"})
            else:
                pts, cell = _grid(n, (x1 - 640, inner[1] - 10, x1 - 30, y1 - (165 if sub else 50)), 300)
                for i, (px, py) in enumerate(pts):
                    els.append({"spec": item, "size": int(cell * 0.88), "x": px, "y": py, "t0": 0.5 + i * min(0.12, 1.2 / n),
                                "bob": 3, "sfx": "boing" if i == 0 else None})
        if sub:
            im = _fit_text(sub, 520 if item else 900, 96, 0, INK)
            els.append({"img": im, "x": x1 - 330 if item else (x0 + x1) / 2, "y": y1 - 95, "t0": 0.95})

    elif tipo in ("contar", "items", "pregunta"):
        if tipo == "contar":
            n = max(1, min(int(vis.get("n", 1)), CONTAR_MAX))
            specs = [vis.get("item", "manzana")] * n
            before = int(prev.get("n", 0)) if _same_series(prev, vis, "item") and int(prev.get("n", 0)) < n else 0
            area = (x0 + 300, inner[1], inner[2], inner[3])
        else:
            specs = list(vis.get("items", []))[:12]
            pv = list(prev.get("items", [])) if prev and prev.get("tipo") == tipo == "items" else []
            before = len(pv) if pv and specs[:len(pv)] == pv and len(pv) < len(specs) else 0
            area = (inner[0], inner[1] + (100 if vis.get("texto") else 0), inner[2], inner[3])
        labels = vis.get("etiquetas") or []
        if labels:
            area = (area[0], area[1], area[2], area[3] - 40)
        pts, cell = _grid(len(specs), area, 340)
        times = [-1.0] * before + _stagger(len(specs) - before, 0.25, speech if tipo != "pregunta" else min(speech, 3.0))
        ans = vis.get("respuesta")
        if isinstance(ans, str):
            ans = specs.index(ans) if ans in specs else None
        for i, ((px, py), spec, t0) in enumerate(zip(pts, specs, times)):
            e = {"spec": spec, "size": int(cell * 0.82), "x": px, "y": py - (20 if labels else 0), "t0": t0,
                 "sfx": "pop" if t0 >= 0 else None, "bob": 4}
            if tipo == "pregunta" and ans is not None:
                if i == ans:
                    e["ring_t"] = speech + 0.25
                else:
                    e["dim_t"] = speech + 0.25
            els.append(e)
            if i < len(labels) and labels[i]:
                im = _fit_text(labels[i], int(cell * 1.0), 56, 0, INK)
                els.append({"img": im, "x": px, "y": py + cell * 0.45, "t0": t0 + 0.2 if t0 >= 0 else -1})
        if tipo == "contar":
            # el número grande cuenta junto con los dibujos
            for k in range(before + 1, n + 1):
                t_show = times[k - 1] if times[k - 1] >= 0 else -1.0
                t_hide = times[k] if k < n else 1e9
                els.append({"img": _fit_text(str(k), 260, 300, 12, "#FF9F43"), "x": x0 + 165, "y": (y0 + y1) / 2,
                            "t0": t_show, "t1": t_hide, "bob": 0})
        if vis.get("texto"):
            im = _fit_text(vis["texto"], inner[2] - inner[0], 90, 6, "#4C8DF6")
            els.append({"img": im, "x": (x0 + x1) / 2, "y": y0 + 95, "t0": 0.1 if before == 0 else -1})
    # la pizarra nunca se queda vacía: lo primero aparece en cuanto cambia la parte (24 dic)
    adelanto = min((e["t0"] for e in els), default=0)
    if adelanto > 0:
        for e in els:
            e["t0"] -= adelanto
            if e.get("t1", 1e9) < 1e9:
                e["t1"] -= adelanto
    return els


def draw_plan(canvas: Image.Image, els: list[dict], t: float):
    d = ImageDraw.Draw(canvas, "RGBA")
    for i, e in enumerate(els):
        if t >= e.get("t1", 1e9):
            continue
        k = 1.0 if e["t0"] < 0 else _pop(t, e["t0"])
        if k is None:
            continue
        img = e.get("img") or dibujos.imagen(e["spec"], e["size"])
        y = e["y"] + e.get("bob", 0) * math.sin(2 * math.pi * t / 1.8 + i * 0.9)
        alpha = 1.0
        if "dim_t" in e and t >= e["dim_t"]:
            alpha = max(0.35, 1 - (t - e["dim_t"]) / 0.4 * 0.65)
        if "ring_t" in e and t >= e["ring_t"]:
            p = min(1.0, (t - e["ring_t"]) / 0.35)
            r = e["size"] * 0.62 * (0.6 + 0.4 * _ease_back(p))
            d.ellipse((e["x"] - r, e["y"] - r, e["x"] + r, e["y"] + r), outline=(92, 201, 60, 255), width=16)
            k *= 1 + 0.08 * abs(math.sin(2 * math.pi * (t - e["ring_t"]) / 0.7))
        _paste_center(canvas, img, e["x"], y, k, alpha)


def plan_sfx(els: list[dict]) -> list[tuple[float, str]]:
    out = [(e["t0"], e["sfx"]) for e in els if e.get("sfx") and e["t0"] >= 0]
    out += [(e["ring_t"], "brillo") for e in els if "ring_t" in e]
    return out


# ---------- personajes ----------

def _actor(canvas: Image.Image, name: str, x: float, t: float, i: int, expr: str = "feliz", accion: str = "quieto",
           mirar: str = "derecha", h: int | None = None, talking: bool = False, dur: float = 5.0):
    if name not in DRAW:
        return
    h = h or BASE_HEIGHT[name]
    if talking and expr != "triste":
        expr = TALK
    closed = ((t + i * 1.3) % (3.1 + i * 0.7)) < 0.13
    breathe = math.sin(2 * math.pi * t / 1.7 + i)
    sx, sy, dx, dy, rot = 1 - 0.012 * breathe, 1 + 0.025 * breathe, 0.0, 0.0, 0.0
    if accion == "saltar":
        ph = (t % 1.1) / 1.1
        dy -= 110 * max(0.0, math.sin(math.pi * min(ph / 0.75, 1)))
    elif accion == "caminar":
        dx += (1 if mirar == "derecha" else -1) * (t / max(dur, 0.1) - 0.5) * 300
        dy -= 16 * abs(math.sin(math.pi * t / 0.38))
        rot = 4 * math.sin(math.pi * t / 0.38)
    elif accion == "volar":
        dy += 24 * math.sin(2 * math.pi * t / 1.3 + i)
        dx += 18 * math.sin(2 * math.pi * t / 2.9 + i)
    elif accion == "temblar":
        dx += 5 * math.sin(t * 60)
    elif accion == "bailar":
        rot = 10 * math.sin(2 * math.pi * t / 0.9)
        dy -= 16 * abs(math.sin(2 * math.pi * t / 0.9))
    elif accion == "saludar":
        rot = 6 * math.sin(2 * math.pi * t / 0.8)
    if name in FLYERS and accion != "volar":
        dy += 14 * math.sin(2 * math.pi * t / 1.6 + i)
    img = sprite(name, expr, closed, h)
    if mirar == "izquierda":
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    img = img.resize((max(1, int(img.width * sx)), max(1, int(img.height * sy))), Image.BILINEAR)
    if rot:
        img = img.rotate(rot, resample=Image.BILINEAR, expand=True)
    base_y = FEET_Y if name not in FLYERS else FEET_Y - (170 if name != "nubi" else 330)
    if name not in FLYERS or name == "lumi":
        lift = max(0.0, -dy) / 150
        sw = int(img.width * (0.6 - 0.25 * lift))
        ImageDraw.Draw(canvas, "RGBA").ellipse((x + dx - sw / 2, FEET_Y - 12, x + dx + sw / 2, FEET_Y + 12),
                                               fill=(31, 42, 68, int(60 * (1 - min(lift, 1)))))
    canvas.paste(img, (int(x + dx - img.width / 2), int(base_y + dy - img.height)), img)


# ---------- objetos de una escena ----------

ASTROS = ("sol", "luna")
ORILLA = 24                         # aire a cada lado de un personaje, en px
AIRE_Y = 330                        # altura normal de lo que flota
VISIBLE = {"enty": .80, "lumi": .80, "nubi": .92, "tito": .92, "kiki": .88}   # parte del ancho del dibujo que ocupa cada uno


def trae_astro(vis: dict) -> bool:
    return any(o.get("item", "").split(":")[0] in ASTROS for o in vis.get("objetos", []))


def colocar_gente(vis: dict) -> list[dict]:
    """Los personajes de la escena, enteros dentro del cuadro y sin que uno del suelo tape a otro (revisión del 25 dic: en
    las despedidas Enty salía cortado en la orilla y encima de Tito). Se corren lo menos posible y guardan su orden."""
    gente = [{**c, "x": float(c.get("x", 0.5))} for c in vis.get("personajes", [])]

    def medio(c):       # medio ancho del dibujo, con lo que se mueve
        a, _, b, _ = caja_personaje(c)
        return ((b - a) / 2 + {"caminar": 150, "volar": 18}.get(c.get("accion"), 0) + ORILLA) / W

    for c in gente:
        c["x"] = min(max(c["x"], medio(c)), 1 - medio(c))
    suelo = sorted((c for c in gente if c.get("nombre", "enty") not in FLYERS), key=lambda c: c["x"])
    if sum(2 * medio(c) for c in suelo) > 1:            # no caben: quedan como los pidió el guion
        return gente
    for a, b in zip(suelo, suelo[1:]):                  # hacia la derecha…
        b["x"] = max(b["x"], a["x"] + medio(a) + medio(b))
    tope = 1.0
    for c in reversed(suelo):                           # …y de regreso, lo que se haya salido
        c["x"] = min(c["x"], tope - medio(c))
        tope = c["x"] - medio(c)
    antes = [float(c.get("x", 0.5)) for c in vis.get("personajes", [])]
    for c, x0 in zip(gente, antes):                     # quien vuela bajito le abre paso al que se corrió a la derecha
        for s, x1 in zip(gente, antes):
            if c.get("nombre") in FLYERS and c["nombre"] != "nubi" and s in suelo and s["x"] > x1 + 0.005 and x1 < x0:
                c["x"] = min(max(c["x"], s["x"] + medio(s) + 0.6 * medio(c)), 1 - medio(c))
    return gente


def gente_mal(vis: dict) -> list[str]:
    """Personajes que, ya colocados, salen cortados por la orilla o encimados en el suelo."""
    cajas = [(c.get("nombre", "enty"), caja_personaje(c)) for c in colocar_gente(vis)]
    out = [f"PERSONAJE_CORTADO {n} sale del cuadro" for n, k in cajas if k[0] < 0 or k[2] > W]
    suelo = [(n, k) for n, k in cajas if n not in FLYERS]
    return out + [f"PERSONAJES_ENCIMADOS {n} y {m}" for i, (n, a) in enumerate(suelo) for m, b in suelo[i + 1:]
                  if min(a[2], b[2]) - max(a[0], b[0]) > 1]


def caja_personaje(c: dict) -> tuple[float, float, float, float]:
    """Dónde queda el personaje, con lo que se mueve al volar o saltar."""
    n = c.get("nombre", "enty")
    h = BASE_HEIGHT.get(n, 400) * {"pequeno": .75, "grande": 1.25}.get(c.get("tamano"), 1.0)
    base = FEET_Y - (0 if n not in FLYERS else 330 if n == "nubi" else 170)
    m, x = h * VISIBLE.get(n, .9) / 2, float(c.get("x", 0.5)) * W
    return (x - m, base - h - (110 if c.get("accion") == "saltar" else 20), x + m, base + 20)


def _tapa(a, b) -> float:
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def acomodar(vis: dict) -> list[tuple[dict, float, float, int]]:
    """(objeto, x, y, lado) de cada dibujo de la escena. El guion dice por dónde va; si ahí taparía a un personaje, lo que
    flota sube y se corre al hueco más cercano (el sol salía en la cabeza de Lumi y la estrella detrás de Nubi) y lo del
    suelo se corre a un lado (revisión del 24 dic)."""
    gente = [caja_personaje(c) for c in colocar_gente(vis)]
    puestos, out = [], []
    for o in vis.get("objetos", []):
        lado = int(220 * {"pequeno": .7, "grande": 1.4}.get(o.get("tamano"), 1.0))
        x0, aire = float(o.get("x", 0.5)) * W, o.get("lugar") == "aire"
        alturas = (AIRE_Y, lado / 2 + 90, lado / 2 + 20) if aire else (FEET_Y - lado / 2,)
        mejor = None
        for y in alturas:
            for dx in range(0, W, 20):
                for x in {x0 - dx, x0 + dx}:
                    if not lado / 2 + 20 <= x <= W - lado / 2 - 20:
                        continue
                    r = lado * .42
                    caja = (x - r, y - r, x + r, y + r)
                    # el suelo admite que se rocen un poco; esconderse no
                    costo = 3 * sum(_tapa(caja, g) for g in gente) + 3 * sum(_tapa(caja, p) for p in puestos)
                    costo += dx * 14 + (AIRE_Y - y if aire else 0) * 3
                    if mejor is None or costo < mejor[0]:
                        mejor = (costo, x, y, caja)
        puestos.append(mejor[3])
        out.append((o, mejor[1], mejor[2], lado))
    return out


def encimados(vis: dict) -> list[str]:
    """Dibujos que, ya acomodados, siguen tapando a un personaje o a otro dibujo."""
    puestos = [(o["item"], (x - l * .42, y - l * .42, x + l * .42, y + l * .42)) for o, x, y, l in acomodar(vis)]
    gente = [(c.get("nombre"), caja_personaje(c)) for c in colocar_gente(vis)]
    out = []
    for i, (n, a) in enumerate(puestos):
        area = (a[2] - a[0]) * (a[3] - a[1])
        out += [f"{n} y {m}" for m, b in gente + puestos[i + 1:] if _tapa(a, b) > 0.35 * area]
    return out


# ---------- guion ----------

def heredar_color(ep: dict) -> dict:
    """Un dibujo sin color toma el que traía el mismo dibujo en la parte anterior: al enseñar la respuesta, la pelota
    roja salía azul y las estrellas amarillas salían rojas (revisión del 24 dic)."""
    antes: list[str] = []
    for p in ep.get("partes", []):
        v = p.get("visual", {})
        if v.get("tipo") == "grande" and v.get("item") and ":" not in v["item"]:
            v["item"] = next((s for s in antes if s.startswith(v["item"] + ":")), v["item"])
        antes = ([v["item"]] if v.get("item") else []) + list(v.get("items") or [])
    return ep


def load(path: str | Path) -> dict:
    ep = heredar_color(json.loads(Path(path).read_text(encoding="utf-8")))
    for key in ("slug", "title_es", "description_es", "partes"):
        if key not in ep:
            raise ValueError(f"Al guion le falta «{key}».")
    return ep


def errores(ep: dict) -> list[str]:
    errs = []
    from .scene import PLACES, TIMES

    esc = ep.get("escenario", {})
    if esc.get("lugar", "jardin") not in PLACES or esc.get("hora", "dia") not in TIMES:
        errs.append("escenario: lugar u hora no válidos")
    words = 0
    for i, p in enumerate(ep["partes"], 1):
        txt = p.get("texto", "").strip()
        if not txt:
            errs.append(f"parte {i}: sin texto")
        if len(txt.split()) > 40:
            errs.append(f"parte {i}: más de 40 palabras (pártela en dos)")
        words += len(txt.split())
        v = p.get("visual", {})
        tipo = v.get("tipo")
        if tipo not in TIPOS:
            errs.append(f"parte {i}: tipo «{tipo}» no existe ({', '.join(TIPOS)})")
            continue
        specs = []
        if tipo == "contar":
            specs = [v.get("item", "")]
            if not 1 <= int(v.get("n", 0)) <= CONTAR_MAX:
                errs.append(f"parte {i}: contar necesita n entre 1 y {CONTAR_MAX}")
        elif tipo in ("items", "pregunta", "titulo"):
            specs = v.get("items", []) or []
            if tipo != "titulo" and not specs:
                errs.append(f"parte {i}: {tipo} necesita items")
            if len(specs) > 12:
                errs.append(f"parte {i}: máximo 12 items")
        elif tipo == "grande":
            specs = [v["item"]] if v.get("item") else []
            if specs and str(v.get("texto", "")).strip() == "0":     # la lección es que no queda nada (28 dic)
                errs.append(f"parte {i}: el cero va sin `item`: con un dibujo al lado se ve uno, no ninguno")
            if not v.get("texto"):
                errs.append(f"parte {i}: grande necesita texto")
            if v.get("color") and v["color"] not in dibujos.COLORES:
                errs.append(f"parte {i}: color «{v['color']}» no existe")
        elif tipo == "escena":
            for ch in v.get("personajes", []):
                if ch.get("nombre") not in DRAW:
                    errs.append(f"parte {i}: personaje «{ch.get('nombre')}» no existe")
            specs = [o.get("item", "") for o in v.get("objetos", [])]
        for s in specs:
            if not dibujos.valido(s):
                errs.append(f"parte {i}: no sé dibujar «{s}»")
        e2 = p.get("escenario")
        if e2 and (e2.get("lugar", "jardin") not in PLACES or e2.get("hora", "dia") not in TIMES):
            errs.append(f"parte {i}: escenario no válido")
    if words < 1250:
        errs.append(f"el guion tiene {words} palabras; para pasar de 8 minutos necesita al menos 1250")
    return errs


def palabras(ep: dict) -> int:
    return sum(len(p.get("texto", "").split()) for p in ep["partes"])


# ---------- voces ----------

def work_dir(ep: dict) -> Path:
    d = config.OUT / "largos" / ep["slug"]
    (d / "voces").mkdir(parents=True, exist_ok=True)
    return d


def voice_path(ep: dict, i: int) -> Path:
    return work_dir(ep) / "voces" / f"parte_{i:03d}.wav"


def make_voices(ep: dict, parte: int = 0, de: int = 1, demo: bool = False) -> None:
    from .voice import duration

    for i, p in enumerate(ep["partes"]):  # voces viejas que se "trabaron": se borran y se vuelven a grabar
        vp = voice_path(ep, i)
        if i % de == parte and vp.exists() and duration(vp) > len(p["texto"].split()) / 1.7 + 2.05:
            print(f"   parte {i + 1}: la voz guardada dura de más; la vuelvo a grabar", flush=True)
            vp.unlink()
    jobs = [{"text": p["texto"], "lang": "es", "out": str(voice_path(ep, i))}
            for i, p in enumerate(ep["partes"]) if i % de == parte and not voice_path(ep, i).exists()]
    print(f"Voces por grabar en esta parte: {len(jobs)}", flush=True)
    if not jobs:
        return
    if demo or config.TTS_PROVIDER == "demo":
        for j in jobs:
            secs = max(1.5, len(j["text"].split()) / 2.4)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                            f"sine=frequency=330:duration={secs:.2f}", "-af", "volume=0.05", j["out"]], check=True)
        return
    jf = work_dir(ep) / f"voces_{parte}.json"
    jf.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    subprocess.run([config.CHATTERBOX_PYTHON, "-m", "enty.tts_chatterbox", str(jf)], cwd=config.ROOT, check=True)


# ---------- montaje ----------

def _timeline(ep: dict) -> list[dict]:
    from .voice import duration

    tl, t = [], 0.0
    for i, p in enumerate(ep["partes"]):
        speech = duration(voice_path(ep, i))
        tipo = p.get("visual", {}).get("tipo")
        pausa = float(p.get("pausa", 2.2 if tipo == "pregunta" else 0.5))
        lead = 0.5 if i == 0 else 0.0
        dur = lead + speech + pausa
        tl.append({"start": t, "dur": dur, "speech": speech, "lead": lead})
        t += dur
    tl[-1]["dur"] += 1.5
    return tl


def _frame(ep: dict, i: int, t: float, seg: dict, els: list[dict], talk: bool) -> Image.Image:
    p = ep["partes"][i]
    vis = p.get("visual", {})
    esc = {**ep.get("escenario", {}), **(p.get("escenario") or {})}
    lugar, hora = esc.get("lugar", "jardin"), esc.get("hora", "dia")
    if vis.get("tipo") == "escena":
        canvas = _base(lugar, hora, False, not trae_astro(vis)).copy()
        for o, ox, oy, lado in acomodar(vis):
            _paste_center(canvas, dibujos.imagen(o["item"], lado), ox, oy + (14 * math.sin(t * 2) if o.get("lugar") == "aire" else 0))
        chars = sorted(colocar_gente(vis), key=lambda c: c.get("nombre") in FLYERS)
        speaker = vis.get("habla") or ("enty" if any(c.get("nombre") == "enty" for c in chars) else None)
        for j, c in enumerate(chars):
            n = c.get("nombre", "enty")
            h = int(BASE_HEIGHT.get(n, 400) * {"pequeno": .75, "grande": 1.25}.get(c.get("tamano"), 1.0))
            _actor(canvas, n, float(c.get("x", 0.5)) * W, t, j, c.get("expresion", "feliz"), c.get("accion", "quieto"),
                   c.get("mirar", "derecha"), h, talk and n == speaker, seg["dur"])
    else:
        canvas = _base(lugar, hora, True).copy()
        draw_plan(canvas, els, t - seg["lead"])
        en = p.get("enty", {})
        _actor(canvas, "enty", ENTY_X, t, 0, en.get("expresion", "feliz"), en.get("accion", "quieto"),
               "derecha", ENTY_H, talk)
    return canvas.convert("RGB")


def _scene_key(ep: dict, i: int) -> str:
    p = ep["partes"][i]
    v = p.get("visual", {})
    esc = json.dumps({**ep.get("escenario", {}), **(p.get("escenario") or {})}, sort_keys=True)
    if v.get("tipo") == "escena":
        return "escena" + esc + json.dumps(v.get("personajes"), sort_keys=True)
    return "pizarra" + esc + str(i)  # cada parte de pizarra cambia de contenido


def render_video(ep: dict, out: Path, limit: int | None = None) -> tuple[list[dict], list[tuple[float, str]]]:
    from .animate import mouth_track

    tl = _timeline(ep)
    partes = ep["partes"][:limit] if limit else ep["partes"]
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
         "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    sfx: list[tuple[float, str]] = []
    last, prev_vis, prev_key = None, None, None
    fade = int(FADE_S * FPS)
    for i, p in enumerate(partes):
        seg = tl[i]
        vis = p.get("visual", {})
        els = plan(vis, prev_vis, seg["dur"] - seg["lead"], seg["speech"]) if vis.get("tipo") != "escena" else []
        sfx += [(seg["start"] + seg["lead"] + t0, name) for t0, name in plan_sfx(els)]
        if p.get("sonido"):
            sfx.append((seg["start"] + seg["lead"] + float(p.get("sonido_t", 0.2)), p["sonido"]))
        key = _scene_key(ep, i)
        frames = int(round(seg["dur"] * FPS))
        mouth = mouth_track(voice_path(ep, i), seg["lead"], frames, FPS)
        blend = last is not None and (prev_key is None or key.split("{")[0] != prev_key.split("{")[0]
                                       or key.startswith("escena") and key != prev_key)
        if last is not None and blend:
            sfx.append((seg["start"], "whoosh"))
        for f in range(frames):
            frame = _frame(ep, i, f / FPS, seg, els, mouth[f])
            if blend and f < fade:
                frame = Image.blend(last, frame, (f + 1) / (fade + 1))
            proc.stdin.write(frame.tobytes())
        last = frame
        prev_vis, prev_key = vis, key
        if i % 10 == 0:
            print(f"   video: parte {i + 1}/{len(partes)}", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falló al codificar el video largo")
    return tl[:len(partes)], sfx


def _sfx_track(sfx: list[tuple[float, str]], total: float, out: Path) -> Path:
    import numpy as np

    from . import audio_gen

    vols = {"pop": 0.22, "boing": 0.25, "brillo": 0.35, "whoosh": 0.12}
    mix = np.zeros(int((total + 1) * audio_gen.SR))
    for at, name in sfx:
        sig = audio_gen.sfx(name)
        i = int(at * audio_gen.SR)
        j = min(len(mix), i + len(sig))
        if 0 <= i < j:
            mix[i:j] += vols.get(name, 0.4) * sig[: j - i]
    return audio_gen._write(out, mix[: int(total * audio_gen.SR)])


def montar(ep: dict, limit: int | None = None) -> dict:
    from . import audio_gen, render

    work = work_dir(ep)
    silent = work / "video_mudo.mp4"
    tl, sfx = render_video(ep, silent, limit)
    total = tl[-1]["start"] + tl[-1]["dur"]
    voices = [voice_path(ep, i) for i in range(len(tl))]
    narr = work / "narracion.wav"
    _narration(voices, tl, narr)
    music = audio_gen.music(ep["slug"], total + 1, work / "musica.wav", calm=ep.get("calma", False))
    efectos = _sfx_track(sfx, total, work / "efectos.wav")
    mix = work / "mezcla.wav"
    old = config.MUSIC_VOLUME
    config.MUSIC_VOLUME = 0.10  # en videos largos la música va más bajita
    try:
        render._mix_music(narr, total, mix, music, efectos)
    finally:
        config.MUSIC_VOLUME = old
    final = config.OUT / "largos" / ep["slug"] / "final"
    final.mkdir(parents=True, exist_ok=True)
    video = final / f"{ep['slug']}.mp4"
    wm_w = int(W * 0.09)
    fc = f"[1:v]scale={wm_w}:-1,format=rgba,colorchannelmixer=aa=0.55[wm];[0:v][wm]overlay=W-w-30:H-h-30[v]"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(silent),
                    "-i", str(config.WATERMARK_IMAGE), "-i", str(mix), "-filter_complex", fc, "-map", "[v]",
                    "-map", "2:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(video)],
                   check=True)
    render.cuida_pico(video, mix, total)
    thumb = miniatura(ep, final / f"{ep['slug']}_miniatura.jpg")
    return {"video": video, "thumb": thumb, "seconds": round(total, 1), "timeline": tl}


def _narration(voices: list[Path], tl: list[dict], out: Path) -> None:
    """Junta las voces en una sola pista, cada una en su momento, en grupos para no abrir 100 archivos a la vez."""
    parts = []
    for g in range(0, len(voices), 25):
        chunk = out.with_name(f"narr_{g:03d}.wav")
        args, filt = [], []
        for k, (v, s) in enumerate(zip(voices[g:g + 25], tl[g:g + 25])):
            args += ["-i", str(v)]
            filt.append(f"[{k}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={int(s['lead'] * 1000)}:all=1,"
                        f"apad,atrim=0:{s['dur']:.3f}[a{k}]")
        n = len(args) // 2
        filt.append("".join(f"[a{k}]" for k in range(n)) + f"concat=n={n}:v=0:a=1[out]")
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args, "-filter_complex", ";".join(filt),
                        "-map", "[out]", "-c:a", "pcm_s16le", str(chunk)], check=True)
        parts.append(chunk)
    lst = out.with_name("narr_lista.txt")
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(out)], check=True)


def miniatura(ep: dict, out: Path) -> Path:
    """Portada 1280x720: fondo, Enty grande y feliz, el título en letras grandes y los dibujos del episodio."""
    esc = ep.get("escenario", {})
    im = _bg(esc.get("lugar", "jardin"), esc.get("hora", "dia")).copy().convert("RGBA")
    specs = []
    for p in ep["partes"]:
        v = p.get("visual", {})
        specs += [v["item"]] if v.get("item") else list(v.get("items", []))
    seen = []
    for s in specs:
        if s not in seen:
            seen.append(s)
    for j, s in enumerate(seen[:5]):
        _paste_center(im, dibujos.imagen(s, 230), 760 + j * 240, 830 - (j % 2) * 60)
    _actor(im, "enty", 330, 0.4, 0, "risa", "quieto", "derecha", 760)
    title = ep.get("miniatura") or ep["title_es"].split("|")[0].split("(")[0].strip()
    lines = _wrap(title.upper(), 1200, 150)[:3]
    y = 90
    for li, line in enumerate(lines):
        t = _fit_text(line, 1200, 150, 12, ["#FFD23F", "#FFFFFF", "#FF8FC7"][li % 3])
        _paste_center(im, t, 1270, y + t.height / 2)
        y += t.height + 6
    im.convert("RGB").resize((1280, 720), Image.LANCZOS).save(out, quality=92)
    return out


# ---------- publicar ----------

def load_history() -> list[dict]:
    return json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []


def save_history(hist: list[dict]) -> None:
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    HISTORY.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


def capitulos(ep: dict, tl: list[dict]) -> str:
    out = []
    for p, s in zip(ep["partes"], tl):
        if p.get("capitulo"):
            sec = int(s["start"]) if out else 0
            out.append(f"{sec // 60}:{sec % 60:02d} {p['capitulo']}")
    return "\n".join(out) if len(out) >= 3 else ""


def descripcion(ep: dict, tl: list[dict]) -> str:
    caps = capitulos(ep, tl)
    return (f"{ep['description_es']}\n\n" + (f"En este video:\n{caps}\n\n" if caps else "")
            + "🌱 Enty · Cuentos y Stories: aprende jugando con Enty, Lumi, Nubi, Tito y Kiki. Videos educativos y "
              "cuentos originales para niños de 2 a 6 años. ¡Suscríbete!\n\n"
            + " ".join(ep.get("hashtags", ["#AprendeConEnty", "#VideosEducativos", "#NiñosPreescolar"])))


def next_slot(taken: set[str]) -> str:
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    tz, utc = ZoneInfo(config.TIMEZONE), ZoneInfo("UTC")
    now = datetime.now(tz)
    hh, mm = map(int, HORA_LARGO.split(":"))
    day = now.date()
    # Un solo largo por día local, aunque cambie la hora (el 19 dic salieron dos: 12 PM y 1 PM).
    dias = set()
    for t in taken:
        try:
            dias.add(datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=utc).astimezone(tz).date())
        except (TypeError, ValueError):
            pass
    for _ in range(90):
        slot = datetime(day.year, day.month, day.day, hh, mm, tzinfo=tz)
        iso = slot.astimezone(utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if slot > now + timedelta(minutes=45) and iso not in taken and day not in dias:
            return iso
        day += timedelta(days=1)
    raise RuntimeError("No encontré día libre para el video largo")


def upload(ep: dict, res: dict, when: str | None) -> str:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    from .publish import _creds

    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    body = {
        "snippet": {
            "title": ep["title_es"][:100],
            "description": descripcion(ep, res["timeline"])[:4900],
            "tags": (ep.get("tags") or []) + ["videos educativos para niños", "aprende con Enty", "preescolar",
                                              "dibujos animados educativos", "Enty"],
            "categoryId": "27",  # Educación
            "defaultLanguage": "es", "defaultAudioLanguage": "es",
        },
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": True, "embeddable": True},
    }
    if when:
        body["status"]["publishAt"] = when
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(res["video"]), chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk(num_retries=8)  # reintenta solo si YouTube o la red fallan un momento
    vid = resp["id"]
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(res["thumb"]), mimetype="image/jpeg")).execute()
        res["miniatura"] = {"miniatura_puesta": True, "miniatura_en": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        print("   Miniatura puesta.")
    except Exception as exc:  # noqa: BLE001 — la reintenta enty/portada.py antes de que salga el video
        print(f"   (No se pudo poner la miniatura: {exc})")
    return vid


def siguiente() -> Path | None:
    done = {h["slug"] for h in load_history()}
    for path in sorted(LARGOS.glob("*.json")):
        try:
            slug = json.loads(path.read_text(encoding="utf-8")).get("slug")
        except ValueError:
            continue
        if slug and slug not in done:
            return path
    return None


def quitar(video_id: str) -> None:
    """Deja en privado y sin fecha un largo que se subió de más (no lo borra). Nunca toca el que está en el historial."""
    from googleapiclient.discovery import build

    from .publish import _creds

    if any(h.get("youtube_id") == video_id for h in load_history()):
        sys.exit(f"{video_id} es el que está en el historial; no lo quito.")
    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    # Solo con «private» YouTube conserva la fecha programada (publishAt). Pasarlo a «no listado» borra la fecha, y
    # luego se regresa a privado: queda privado y sin programar.
    for estado in ("unlisted", "private"):
        yt.videos().update(part="status", body={"id": video_id, "status": {
            "privacyStatus": estado, "selfDeclaredMadeForKids": True}}).execute()
    st = yt.videos().list(part="status,snippet", id=video_id).execute()["items"][0]
    print(f"{video_id} ({st['snippet']['title']}): {st['status']['privacyStatus']}, "
          f"programado: {st['status'].get('publishAt') or 'no'}")
    if st["status"].get("publishAt"):
        sys.exit("Sigue programado; revisa en YouTube Studio.")


def main() -> None:
    ap = argparse.ArgumentParser(prog="enty.largo")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sg = sub.add_parser("siguiente"); sg.add_argument("--slug")
    v = sub.add_parser("voces"); v.add_argument("guion"); v.add_argument("--parte", type=int, default=0)
    v.add_argument("--de", type=int, default=1); v.add_argument("--demo", action="store_true")
    q = sub.add_parser("quitar"); q.add_argument("video_id")
    m = sub.add_parser("montar"); m.add_argument("guion"); m.add_argument("--publicar", action="store_true")
    m.add_argument("--rehacer", action="store_true", help="reemplazar el que ya está en YouTube")
    m.add_argument("--demo", action="store_true"); m.add_argument("--limite", type=int)
    s = sub.add_parser("muestra"); s.add_argument("guion"); s.add_argument("--salida", default="/tmp/muestra_largo.png")
    val = sub.add_parser("validar"); val.add_argument("guiones", nargs="*")
    a = ap.parse_args()

    if a.cmd == "quitar":
        quitar(a.video_id)
        return
    if a.cmd == "siguiente":
        p = next((x for x in sorted(LARGOS.glob("*.json")) if load(x)["slug"] == a.slug), None) if a.slug else siguiente()
        rel = p.relative_to(config.ROOT) if p else ""
        slug = load(p)["slug"] if p else ""
        print(rel, slug)
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
                fh.write(f"guion={rel}\nslug={slug}\n")
        return
    if a.cmd == "validar":
        paths = [Path(g) for g in a.guiones] or sorted(LARGOS.glob("*.json"))
        bad = 0
        for pth in paths:
            ep = load(pth)
            errs = errores(ep)
            print(f"{'✓' if not errs else '✗'} {pth.name}: {palabras(ep)} palabras, {len(ep['partes'])} partes")
            for e in errs:
                print("   -", e)
            bad += bool(errs)
        sys.exit(1 if bad else 0)

    ep = load(a.guion)
    if a.cmd == "voces":
        make_voices(ep, a.parte, a.de, a.demo)
    elif a.cmd == "muestra":
        muestra(ep, a.salida)
    elif a.cmd == "montar":
        errs = errores(ep)
        if errs:
            print("Avisos del guion:\n  - " + "\n  - ".join(errs))
        if a.demo:
            make_voices(ep, demo=True)
        missing = [i + 1 for i in range(len(ep["partes"][:a.limite] if a.limite else ep["partes"])) if not voice_path(ep, i).exists()]
        if missing:
            sys.exit(f"Faltan las voces de las partes {missing}")
        res = montar(ep, a.limite)
        mins = res["seconds"] / 60
        print(f"Video: {res['video']} ({mins:.1f} min)")
        if mins < 8:
            print("   ⚠ Dura menos de 8 minutos: YouTube no le pondrá anuncios a la mitad.")
        if a.publicar and os.getenv("GOOGLE_REFRESH_TOKEN"):
            hist = load_history()
            prev = next((h for h in hist if h["slug"] == ep["slug"]), None)
            if prev and a.rehacer:
                return reemplazar(ep, res, hist, prev)
            if prev:   # otra corrida ya lo subió (p. ej. mientras esta esperaba máquina): no se sube dos veces
                print("   Ya estaba subido; no lo vuelvo a subir (usa rehacer para reemplazarlo).")
                return
            when = next_slot({h.get("publicar_en") for h in hist})
            with limites.vigilar("stories"):   # límite diario de subidas: se anota para no insistir
                vid = upload(ep, res, when)
            print(f"   YouTube: https://studio.youtube.com/video/{vid}/edit (programado {when} UTC)")
            hist.append({"date": date.today().isoformat(), "slug": ep["slug"], "title_es": ep["title_es"],
                         "tema": ep.get("tema", ""), "youtube_id": vid, "publicar_en": when,
                         "segundos": res["seconds"], "description_es": ep["description_es"], "largo": True,
                         **res.get("miniatura", {})})
            save_history(hist)


def reemplazar(ep: dict, res: dict, hist: list[dict], prev: dict) -> None:
    """Sube la versión corregida y deja la anterior en privado (se puede volver a hacer pública en Studio)."""
    from datetime import datetime, timedelta, timezone

    from googleapiclient.discovery import build

    from .publish import _creds

    now = datetime.now(timezone.utc)
    soon = (now + timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    when = prev["publicar_en"] if prev.get("publicar_en", "") > (now + timedelta(minutes=45)).strftime("%Y-%m-%dT%H:%M:%SZ") else soon
    with limites.vigilar("stories"):
        vid = upload(ep, res, when)
    old = prev.get("youtube_id")
    if old:
        yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
        yt.videos().update(part="status", body={"id": old, "status": {
            "privacyStatus": "private", "selfDeclaredMadeForKids": True}}).execute()
        prev.setdefault("youtube_viejos", []).append(old)
    if prev.get("facebook_id"):
        prev.setdefault("facebook_viejos", []).append(prev.pop("facebook_id"))
    for k in ("en_lista", "miniatura_puesta", "miniatura_fallos"):
        prev.pop(k, None)
    prev.update({"youtube_id": vid, "publicar_en": when, "segundos": res["seconds"], **res.get("miniatura", {})})
    save_history(hist)
    print(f"   Reemplazado: nuevo https://studio.youtube.com/video/{vid}/edit ({when} UTC); el anterior ({old}) quedó privado")


def muestra(ep: dict, out: str) -> None:
    """Hoja de contacto: un cuadro de cada tipo de parte, con voces de mentira (para revisar el diseño)."""
    tiles, prev = [], None
    for i, p in enumerate(ep["partes"]):
        vis = p.get("visual", {})
        dur = max(2.0, len(p["texto"].split()) / 2.4) + 0.5
        seg = {"start": 0, "dur": dur, "speech": dur - 0.5, "lead": 0.0}
        els = plan(vis, prev, dur, dur - 0.5) if vis.get("tipo") != "escena" else []
        tiles.append(_frame(ep, i, dur - 0.05, seg, els, False).resize((480, 270)))
        prev = vis
        if len(tiles) >= 24:
            break
    sheet = Image.new("RGB", (480 * 4, 270 * math.ceil(len(tiles) / 4)), "white")
    for k, t in enumerate(tiles):
        sheet.paste(t, ((k % 4) * 480, (k // 4) * 270))
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
