"""Anima cada escena: personajes que respiran, saltan, caminan, vuelan y parpadean, clima y cámara suave."""
import math
import os
import random
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from . import config
from .cast import DRAW, OJOS_CERRADOS, TALK, sprite
from .dibujos import COLORES
from .scene import BG_H, BG_W, GROUND_Y, background, prop

FLYERS = {"lumi", "kiki", "nubi"}
BASE_HEIGHT = {"enty": 680, "lumi": 480, "nubi": 520, "tito": 540, "kiki": 490}
SIZE = {"pequeno": 0.7, "normal": 1.0, "grande": 1.3}
ANCHO_VISIBLE = {"enty": 0.90, "lumi": 0.86, "nubi": 0.84, "tito": 0.86, "kiki": 0.88}  # ancho / alto del dibujo
SEPARACION_MIN = 30   # px de aire entre dos personajes del suelo
BORDE = 50            # px mínimos entre un personaje y la orilla del fondo
FADE_S = 0.35


def _char_layer(canvas: Image.Image, ch: dict, t: float, dur: float, idx: int, focus: bool,
                ground_tops: list[tuple[float, float, float]] = (), talking: bool = False):
    name = ch.get("nombre", "enty").lower()
    if name not in DRAW:
        return
    expr = ch.get("expresion", "feliz")
    if talking and expr != "triste":
        expr = TALK
    action = ch.get("accion", "quieto")
    facing = ch.get("mirar", "derecha")
    h = int(BASE_HEIGHT[name] * SIZE.get(ch.get("tamano", "normal"), 1.0) * ch.get("_k", 1.0))

    # Parpadeo con desfase por personaje
    period = 3.1 + idx * 0.7
    closed = ch.get("expresion") in OJOS_CERRADOS or ((t + idx * 1.3) % period) < 0.13

    x = float(ch.get("x", 0.5)) * BG_W
    if name in FLYERS:
        base_y = GROUND_Y - 260 + (0 if name != "nubi" else -420)
        # Si hay alguien en el suelo justo debajo, vuela por encima de su cabeza.
        for gx, gtop, gw in ground_tops:
            if abs(gx - x) < (gw + h * 0.8) / 2:
                base_y = min(base_y, gtop - 30)
    else:
        base_y = GROUND_Y + 170
    dx = dy = 0.0
    sx = sy = 1.0
    rot = 0.0
    breathe = math.sin(2 * math.pi * (t / 1.7) + idx)
    sy += 0.025 * breathe
    sx -= 0.012 * breathe

    if action == "saltar":
        ph = (t % 1.1) / 1.1
        dy -= 150 * max(0.0, math.sin(math.pi * min(ph / 0.75, 1)))
        if ph > 0.75:
            squash = math.sin(math.pi * (ph - 0.75) / 0.25)
            sy -= 0.10 * squash
            sx += 0.08 * squash
    elif action == "caminar":
        dx += desplazamiento_caminar(ch, t, dur)
        dy -= 22 * abs(math.sin(math.pi * t / 0.38))
        rot = 4 * math.sin(math.pi * t / 0.38)
    elif action == "volar":
        dy += 34 * math.sin(2 * math.pi * t / 1.3 + idx)
        dx += 24 * math.sin(2 * math.pi * t / 2.9 + idx)
    elif action == "temblar":
        dx += 7 * math.sin(t * 60)
    elif action == "bailar":
        rot = 10 * math.sin(2 * math.pi * t / 0.9)
        dy -= 20 * abs(math.sin(2 * math.pi * t / 0.9))
    elif action == "saludar":
        rot = 6 * math.sin(2 * math.pi * t / 0.8)
    if name in FLYERS and action != "volar":
        dy += 18 * math.sin(2 * math.pi * t / 1.6 + idx)  # los voladores nunca están quietos
    if name == "kiki":
        sx += 0.03 * math.sin(t * 40)  # aleteo
    if focus:
        dy -= 10 * abs(math.sin(2 * math.pi * t / 0.6))

    img = sprite(name, expr, closed, h)
    if facing == "izquierda":
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    w2, h2 = max(1, int(img.width * sx)), max(1, int(img.height * sy))
    img = img.resize((w2, h2), Image.BILINEAR)
    if rot:
        img = img.rotate(rot, resample=Image.BILINEAR, expand=True)
    # sombra en el suelo
    if name not in FLYERS or name == "lumi":
        shadow_y = GROUND_Y + 170 if name not in FLYERS else GROUND_Y + 200
        lift = max(0.0, -dy) / 200
        sw = int(w2 * (0.6 - 0.25 * lift))
        ImageDraw.Draw(canvas, "RGBA").ellipse(
            (x + dx - sw / 2, shadow_y - 16, x + dx + sw / 2, shadow_y + 16), fill=(31, 42, 68, int(60 * (1 - lift))))
    canvas.paste(img, (int(x + dx - img.width / 2), int(base_y + dy - img.height)), img)
    return x + dx, base_y + dy - h2 * (1 - CORONILLA[name])   # punto donde se apoya algo que lleva en la cabeza


# dónde puede ir un objeto del cuento; «cielo» lo usan los guiones para lo que está arriba (antes caía al suelo)
MUEVES = ("sube", "respira", "salta", "se_va", "cruza")      # campo `mueve` de un objeto (estudio._mueve)
LUGARES_OBJETO = {"suelo": "suelo", "aire": "aire", "cielo": "aire", "arriba": "aire", "arbol": "aire",
                  "cabeza": "cabeza",   # sobre la cabeza del personaje más cercano, y se mueve con él
                  "agua": "agua",       # flota en el estanque
                  "fondo": "fondo"}     # se hundió: en el fondo del estanque, bajo el agua
FONDO_AGUA = 48   # cuánto más abajo que la línea de flotación queda lo que se hundió
FRENTE = 95       # cuánto más cerca va un objeto que no cabe entre dos personajes
FRENTES = (FRENTE, FRENTE + 45, FRENTE + 90)   # si todavía tapa una cara, un poco más al frente
AGUA_Y, AGUA_MEDIO = GROUND_Y + 372, 300   # línea de flotación y medio ancho útil del estanque
CORONILLA = {"enty": 0.075, "tito": 0.30, "lumi": 0.20, "kiki": 0.27, "nubi": 0.31}   # fracción del alto del dibujo


ESCALA_SEMILLA = 1.6
ESCALA_OBJETO = {"pequeno": 0.9, "normal": 1.15, "grande": 1.6}
PISO_OBJETO = GROUND_Y + 210   # donde se apoya un objeto: un poco más cerca que los pies de los personajes
# (medio ancho, alto) de cada objeto a escala 1, en px del fondo
CAJA_OBJETO = {"semilla": (45, 106), "manzana": (60, 142), "pelota": (64, 124), "regalo": (64, 165), "estrella": (62, 134),
               "flor": (64, 210), "hongo": (100, 146), "hoja": (72, 122), "cometa": (74, 264), "piedra": (90, 100),
               "fresa": (54, 130), "concha": (54, 62), "libro": (84, 114), "libro_cerrado": (88, 62), "farol": (60, 185), "corazon": (76, 142),
               "castillo": (150, 280), "catarina": (45, 92), "rana": (72, 125), "rana_seria": (72, 125), "rana_asustada": (72, 125), "casita_hojas": (150, 250),
               "cangrejo": (176, 199), "flor_marchita": (112, 184), "flor_cerrada": (50, 215), "manzana_mordida": (60, 142), "media_manzana": (58, 142), "media_fresa": (54, 130), "cometa_sin_cola": (74, 264),
               **{f"sombra_{n}": (170, 300) for n in ("conejo", "mariposa", "enty", "lumi", "nubi", "tito", "kiki")}}   # con su luz


def en_aire(o: dict) -> bool:
    return LUGARES_OBJETO.get(o.get("lugar", "suelo")) == "aire"


def en_suelo(o: dict) -> bool:
    """La casita de hojas no cuenta: es parte del lugar y va detrás de los personajes."""
    return LUGARES_OBJETO.get(o.get("lugar", "suelo"), "suelo") == "suelo" and o.get("nombre") != "casita_hojas"


def escala_objeto(o: dict) -> float:
    """Una semilla a su tamaño real casi no se veía en el teléfono (revisión del 22 dic): va más grande."""
    return ESCALA_OBJETO.get(o.get("tamano", "normal"), 1.0) * {"semilla": ESCALA_SEMILLA, "cangrejo": 1.4}.get(o.get("nombre"), 1.0)


def _medio_objeto(o: dict) -> float:
    return CAJA_OBJETO.get(o.get("nombre"), (70, 140))[0] * ESCALA_OBJETO.get(o.get("tamano", "normal"), 1.0)


def piso_objeto(o: dict) -> float:
    return PISO_OBJETO + o.get("_frente", 0)


def caja_objeto(o: dict) -> tuple[float, float, float, float]:
    """Caja de un objeto del suelo, ya colocado."""
    medio, x = _medio_objeto(o), float(o.get("x", 0.5)) * BG_W
    alto = CAJA_OBJETO.get(o.get("nombre"), (70, 140))[1] * ESCALA_OBJETO.get(o.get("tamano", "normal"), 1.0)
    y = piso_objeto(o)
    return x - medio, y - alto, x + medio, y


def franja_suelo(c: dict) -> tuple[float, float]:
    """De dónde a dónde llega un personaje del suelo (contando lo que camina)."""
    x, medio = float(c.get("x", 0.5)) * BG_W, ancho(c["nombre"], c) / 2
    izq = der = 0.0
    if c.get("accion") == "caminar":
        li, ld = c.get("_libre", (BG_W, BG_W))
        izq, der = min(PASO * BG_W, li), min(PASO * BG_W, ld)
    return x - medio - izq, x + medio + der


def cara(c: dict) -> tuple[float, float, float, float]:
    """Caja de los ojos y la boca de Enty o Tito (los del suelo), en px del fondo: nada del cuento puede taparla."""
    n = c["nombre"]
    h, w, x = BASE_HEIGHT[n] * SIZE.get(c.get("tamano", "normal"), 1.0) * c.get("_k", 1.0), ancho(n, c), float(c.get("x", 0.5)) * BG_W
    a, b, y0, y1 = (0.18, 0.82, 0.66, 0.30) if n == "enty" else (0.05, 0.42, 0.62, 0.22)      # partes del ancho y del alto
    if n == "tito" and c.get("mirar", "derecha") != "izquierda":                            # su cabeza va hacia donde mira
        a, b = 1 - b, 1 - a
    pies = GROUND_Y + 170
    return x - w / 2 + a * w, pies - y0 * h, x - w / 2 + b * w, pies - y1 * h


def tapa_cara(o: dict, chars: list[dict]) -> float:
    """Qué parte de una cara (0 a 1) tapa un objeto del suelo ya colocado. Una flor solo tapa con sus pétalos."""
    x0, y0, x1, y1 = caja_objeto(o)
    if o.get("nombre") in ("flor", "flor_cerrada"):
        y1 = y0 + (y1 - y0) * 0.55
    peor = 0.0
    for c in chars:
        if c.get("nombre") in BASE_HEIGHT and c["nombre"] not in FLYERS:
            a, b, d, e = cara(c)
            peor = max(peor, max(0.0, min(x1, d) - max(x0, a)) * max(0.0, min(y1, e) - max(y0, b)) / ((d - a) * (e - b)))
    return peor


def colocar_objetos(props: list[dict], chars: list[dict], lugar: str = "") -> list[dict]:
    """Los objetos del suelo se corren al hueco libre más cercano para que ni un personaje ni otro objeto los tape
    (revisión del 21 dic: el farol quedaba detrás de Enty justo cuando la voz decía que lo abraza). Si no hay
    hueco se quedan donde menos se encimen: se dibujan delante del personaje, así que siempre se ven. Entre dos
    personajes van en medio y más al frente: pegados a uno le tapaban el cuerpo (revisión del 26 dic). Si ahí tapan
    una cara se corren y se acercan más; en el estanque se quedan en la orilla: más al frente es agua y la manzana
    «flotaba» antes de que la probaran (revisión del 27 dic)."""
    out = [dict(p) for p in props or []]
    franjas = [(*franja_suelo(c), 1) for c in chars if c.get("nombre") in BASE_HEIGHT and c["nombre"] not in FLYERS]
    for p in out:
        if not en_suelo(p):
            continue
        medio, x0 = _medio_objeto(p), float(p.get("x", 0.5)) * BG_W
        orilla = medio + BORDE

        def encima(x: float) -> float:
            return sum(peso * max(0.0, min(x + medio, b) - max(x - medio, a)) for a, b, peso in franjas)

        lugares = [min(max(x0 + d, orilla), BG_W - orilla) for k in range(0, BG_W, 12) for d in (k, -k)]
        x = min(lugares, key=lambda v: (round(encima(v)), abs(v - x0)))
        gente = sorted(f[:2] for f in franjas if f[2] == 1)
        medios = [(a[1] + b[0]) / 2 for a, b in zip(gente, gente[1:])]
        medios = [m for m in medios if not any(pe == 3 and a < m + medio and b > m - medio for a, b, pe in franjas)]
        if round(encima(x)) and medios:
            x, p["_frente"] = min(medios, key=lambda m: abs(m - x0)), 0 if lugar == "estanque" else FRENTE
            pruebas = [(x + d, f) for f in ((0,) if lugar == "estanque" else FRENTES) for k in range(0, 121, 12) for d in (k, -k)]
            tapa = lambda q: round(tapa_cara({**p, "x": q[0] / BG_W, "_frente": q[1]}, chars), 2)
            x, p["_frente"] = next((q for q in pruebas if tapa(q) <= 0.02), None) or min(pruebas, key=tapa)
        p["x"] = x / BG_W
        franjas.append((x - medio, x + medio, 3))   # peor tapar otro objeto que quedar delante de un personaje
    return out


def ocupado_suelo(props: list[dict], chars: list[dict]) -> tuple[tuple[int, int, int, int], ...]:
    """Cajas del suelo donde el fondo no debe poner adornos: los pies de los personajes y los objetos del cuento."""
    cajas = [(*franja_suelo(c), GROUND_Y - 100, GROUND_Y + 200) for c in chars
             if c.get("nombre") in BASE_HEIGHT and c["nombre"] not in FLYERS]
    cajas = [(a, y0, b, y1) for a, b, y0, y1 in cajas]
    for o in props:
        if en_suelo(o):
            x0, y0, x1, y1 = caja_objeto(o)
            cajas.append((x0 - 20, y0 - 20, x1 + 20, y1 + 150))   # +150: que nada crezca delante del objeto
    return tuple(tuple(int(v) for v in k) for k in cajas)


def _props(canvas: Image.Image, props: list[dict], t: float, time: str, aire: bool,
           cabezas: list[tuple[float, float]] = ()):
    """Dibuja los objetos que flotan (`aire`), que van detrás de los personajes, o los demás, que van delante.
    `cabezas`: puntos (x, y) donde cada personaje de la escena lleva algo en la cabeza."""
    for i, p in enumerate(props or []):
        if en_aire(p) != aire:
            continue
        name = p.get("nombre", "")
        img = prop(name, escala_objeto(p), time, COLORES.get(p.get("color")))
        lugar = LUGARES_OBJETO.get(p.get("lugar", "suelo"), "suelo")
        x = float(p.get("x", 0.5)) * BG_W
        if aire:
            y = GROUND_Y - 500 + 20 * math.sin(2 * math.pi * t / 2 + i)
        elif lugar == "cabeza" and cabezas:
            x, y = min(cabezas, key=lambda k: abs(k[0] - x))
        elif lugar == "agua":
            x = min(max(x, BG_W / 2 - AGUA_MEDIO), BG_W / 2 + AGUA_MEDIO)
            y = AGUA_Y + 7 * math.sin(2 * math.pi * t / 1.8 + i)
        elif lugar == "fondo":
            x, y = min(max(x, BG_W / 2 - AGUA_MEDIO), BG_W / 2 + AGUA_MEDIO), AGUA_Y + FONDO_AGUA
        else:
            y = piso_objeto(p)
        canvas.paste(img, (int(x - img.width / 2), int(y - img.height + 20)), img)


AMBIENT = {"luciernagas", "burbujas"}  # van detrás de los personajes para no taparles la cara


def ancho(nombre: str, c: dict) -> float:
    """Ancho visible del personaje en el fondo (px), sin el margen transparente del dibujo."""
    return BASE_HEIGHT[nombre] * ANCHO_VISIBLE[nombre] * SIZE.get(c.get("tamano", "normal"), 1.0) * c.get("_k", 1.0)


def _separar_suelo(chars: list[dict]) -> list[dict]:
    """Enty y Tito caminan por el suelo: si el guion los pone tan cerca que uno tapa al otro (revisión del
    18 dic: Tito delante de Enty), se reparten a los lados conservando quién va a la izquierda."""
    suelo = sorted((c for c in chars if c.get("nombre") in BASE_HEIGHT and c.get("nombre") not in FLYERS),
                   key=lambda c: float(c.get("x", 0.5)))
    if len(suelo) < 2:
        return chars
    for a, b in zip(suelo, suelo[1:]):
        hueco = (float(b.get("x", 0.5)) - float(a.get("x", 0.5))) * BG_W
        if hueco < (ancho(a["nombre"], a) + ancho(b["nombre"], b)) / 2 + SEPARACION_MIN:
            break
    else:
        return chars
    lugares = [0.28, 0.72] if len(suelo) == 2 else [0.2 + 0.6 * i / (len(suelo) - 1) for i in range(len(suelo))]
    for c, x in zip(suelo, lugares):
        c["x"] = x
        c["_k"] = min(c.get("_k", 1.0), 0.88 if len(suelo) == 2 else 0.75)
    return chars


PASO = 0.15   # cuánto avanza (fracción del ancho) quien camina, hacia cada lado del centro de la escena


def _topes_caminar(chars: list[dict]) -> None:
    """Quien camina se detiene antes de chocar con el de al lado o de salirse del cuadro."""
    suelo = sorted((c for c in chars if c.get("nombre") in BASE_HEIGHT and c.get("nombre") not in FLYERS),
                   key=lambda c: float(c.get("x", 0.5)))
    for i, c in enumerate(suelo):
        if c.get("accion") != "caminar":
            continue
        x, medio = float(c.get("x", 0.5)) * BG_W, ancho(c["nombre"], c) / 2

        def libre(j: int, borde: float) -> float:
            if 0 <= j < len(suelo):
                v = suelo[j]
                hueco = abs(float(v.get("x", 0.5)) * BG_W - x) - medio - ancho(v["nombre"], v) / 2 - SEPARACION_MIN
                return hueco / 2 if v.get("accion") == "caminar" else hueco   # si los dos caminan, mitad y mitad
            return abs(borde - x) - medio - BORDE

        c["_libre"] = (max(0.0, libre(i - 1, 0)), max(0.0, libre(i + 1, BG_W)))   # (izquierda, derecha)


def colocar(chars: list[dict]) -> list[dict]:
    """Posiciones finales de una escena: reparto de grupos grandes y nadie encimado en el suelo."""
    out = _crowd(chars) if len(chars) >= 4 else [dict(c) for c in chars]
    for c in out:   # nadie con medio cuerpo fuera del cuadro (la cámara recorta hasta 44 px por lado)
        if c.get("nombre") in BASE_HEIGHT:
            m = (ancho(c["nombre"], c) / 2 + BORDE + (24 if c["nombre"] in FLYERS else 0)) / BG_W   # 24: vaivén al volar
            c["x"] = min(max(float(c.get("x", 0.5)), m), 1 - m)
    out = _separar_suelo(out)
    _topes_caminar(out)
    return out


def desplazamiento_caminar(c: dict, t: float, dur: float) -> float:
    direction = 1 if c.get("mirar", "derecha") == "derecha" else -1
    dx = direction * (t / max(dur, 0.1) - 0.5) * BG_W * PASO * 2
    izq, der = c.get("_libre", (BG_W, BG_W))
    return min(max(dx, -izq), der)


def _crowd(chars: list[dict]) -> list[dict]:
    """Con 4 o 5 personajes: un poco más pequeños y repartidos para que no se encimen.
    Los que caminan (Enty, Tito) quedan a los lados; los que vuelan se reparten arriba."""
    if len(chars) < 4:
        return chars
    out = [dict(c) for c in chars]
    ground = sorted((c for c in out if c.get("nombre") not in FLYERS), key=lambda c: float(c.get("x", 0.5)))
    fly = sorted((c for c in out if c.get("nombre") in FLYERS), key=lambda c: float(c.get("x", 0.5)))
    gx = {1: [0.5], 2: [0.28, 0.72]}.get(len(ground), [0.25 + 0.5 * i / max(len(ground) - 1, 1) for i in range(len(ground))])
    for c, x in zip(ground, gx):
        c["x"], c["_k"] = x, 0.85
    for i, c in enumerate(fly):
        c["x"] = 0.2 + 0.6 * i / max(len(fly) - 1, 1) if len(fly) > 1 else 0.5
        c["_k"] = 0.8
    return out


def _weather(canvas: Image.Image, kind: str, t: float, seed: int):
    if kind in (None, "", "despejado"):
        return
    d = ImageDraw.Draw(canvas, "RGBA")
    rnd = random.Random(seed)
    n = {"lluvia": 70, "nieve": 60, "hojas": 14, "luciernagas": 16, "burbujas": 14}.get(kind, 0)
    for i in range(n):
        x0, y0, sp = rnd.uniform(0, BG_W), rnd.uniform(0, BG_H), rnd.uniform(0.7, 1.3)
        if kind == "lluvia":
            y = (y0 + t * 1500 * sp) % BG_H; x = x0 - (y - y0) * 0.08
            d.line((x, y, x - 6, y + 40), fill=(120, 190, 255, 170), width=5)
        elif kind == "nieve":
            y = (y0 + t * 160 * sp) % BG_H; x = x0 + 30 * math.sin(t * 1.5 + i)
            r = 6 + 6 * sp
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 230))
        elif kind == "hojas":
            y = (y0 + t * 140 * sp) % BG_H; x = x0 + 80 * math.sin(t * 1.2 + i)
            a = t * 2 + i
            r1, r2 = 22, 11 + 6 * math.sin(a)
            d.ellipse((x - r1, y - r2, x + r1, y + r2), fill=(255, 159, 67, 230), outline=(31, 42, 68, 255), width=4)
        elif kind == "luciernagas":
            x = x0 + 40 * math.sin(t * 0.8 + i); y = GROUND_Y - 900 + (y0 % 1100) + 30 * math.sin(t * 1.1 + i * 2)
            glow = 0.5 + 0.5 * math.sin(t * 3 + i)
            r = 26
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 240, 120, int(70 * glow)))
            d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(255, 245, 160, int(255 * (0.4 + 0.6 * glow))))
        elif kind == "burbujas":
            y = BG_H - ((BG_H - y0 + t * 220 * sp) % BG_H); x = x0 + 30 * math.sin(t * 2 + i)
            r = 18 + 14 * sp
            d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, 220), width=5)
            d.ellipse((x - r * .5, y - r * .6, x - r * .1, y - r * .2), fill=(255, 255, 255, 200))


def sin_sol(esc: dict) -> bool:
    """Si llueve, el cielo está nublado. `"sol": true` en el escenario deja el sol (para un arcoíris)."""
    return esc.get("clima") == "lluvia" and not esc.get("sol")


def scene_frame(spec: dict, t: float, dur: float, scene_idx: int, focus: str | None,
                talking: bool = False) -> Image.Image:
    esc = spec.get("escenario", {})
    place, time, weather = esc.get("lugar", "jardin"), esc.get("hora", "dia"), esc.get("clima", "despejado")
    seed = 1000 + scene_idx * 17 + len(place)
    chars = sorted(colocar(spec.get("personajes", [])), key=lambda c: c.get("nombre") in FLYERS)
    props = colocar_objetos(spec.get("objetos", []), chars, spec.get("escenario", {}).get("lugar", ""))
    nublado, ocupado, cielo = sin_sol(esc), ocupado_suelo(props, chars), esc.get("cielo", "")
    if config.CINE:   # fondo con profundidad: lo lejano más suave y moviéndose menos que lo cercano
        canvas = _paralaje(_fondo_cine(place, time, seed, nublado, ocupado, cielo), *_camara_cine(spec, t, dur, scene_idx)[:3])
    else:
        canvas = background(place, time, seed, nublado, ocupado, cielo).copy().convert("RGBA")
    _props(canvas, props, t, time, aire=True)
    if weather in AMBIENT:
        _weather(canvas, weather, t, seed)
    ground_tops, cabezas = [], []
    for c in chars:
        n = c.get("nombre")
        if n in DRAW and n not in FLYERS:
            hh = BASE_HEIGHT[n] * SIZE.get(c.get("tamano", "normal"), 1.0) * c.get("_k", 1.0)
            ground_tops.append((float(c.get("x", 0.5)) * BG_W, GROUND_Y + 170 - hh, hh))
    for i, ch in enumerate(chars):
        speaker = talking and ch.get("nombre") == spec.get("habla")
        cabezas.append(_char_layer(canvas, ch, t, dur, i, focus is not None and ch.get("nombre") == focus,
                                   ground_tops, speaker))
    _props(canvas, props, t, time, aire=False, cabezas=[k for k in cabezas if k])
    if weather not in AMBIENT:
        _weather(canvas, weather, t, seed)

    if config.CINE:
        return _encuadre_cine(canvas, spec, t, dur, scene_idx, time)
    # cámara: acercamiento lento alternado
    k0, k1 = (1.0, 1.06) if scene_idx % 2 == 0 else (1.06, 1.0)
    k = k0 + (k1 - k0) * (t / max(dur, 0.1))
    cw, ch_ = BG_W / k, BG_H / k
    cx = BG_W / 2 + (BG_W - cw) / 2 * (0.4 if scene_idx % 2 else -0.4)
    cy = BG_H / 2 + (BG_H - ch_) / 2 * 0.3
    box = (cx - cw / 2, cy - ch_ / 2, cx + cw / 2, cy + ch_ / 2)
    return canvas.convert("RGB").resize((config.WIDTH, config.HEIGHT), Image.BILINEAR, box=box)


# ---------------- acabado "de cine" (solo con ENTY_CINE=1) ----------------
# Sutil y cálido: nada oscuro ni recargado. Los personajes, sus sombras y los objetos no cambian; lo que cambia
# es cómo se ve el fondo detrás de ellos, cómo se mueve la cámara y la luz que baña la escena.

ZOOM_CINE = 1.08          # acercamiento máximo de la cámara
LEJOS = 0.35              # cuánto menos se mueve lo más lejano del fondo (0 = igual que lo cercano)
HORIZONTE = GROUND_Y - 120
DESENFOQUE_LEJOS = 0.9    # px sobre el fondo de 1188: apenas suaviza el borde, sin que se vea "fuera de foco"
BRUMA_LEJOS = 0.05        # cuánto se aclara lo más lejano (las nubes siguen blancas)
BRUMA = {"dia": (232, 247, 255), "atardecer": (255, 227, 179), "noche": (59, 63, 135)}
LUZ = {"dia": ((255, 240, 200), 0.10, 1), "atardecer": ((255, 200, 140), 0.12, 1), "noche": ((190, 205, 255), 0.08, 1)}


def _lejania(y: float) -> float:
    """0 en el suelo (cerca) y hasta 1 en lo más alto del fondo (lejos)."""
    return max(0.0, min(1.0, (HORIZONTE - y) / 900))


@lru_cache(maxsize=16)
def _fondo_cine(place: str, time: str, seed: int, nublado: bool = False,
                ocupado: tuple[tuple[int, int, int, int], ...] = (), cielo: str = "") -> Image.Image:
    """Perspectiva aérea: lo lejano se ve un poco más claro y suave, y los personajes resaltan."""
    bg = background(place, time, seed, nublado, ocupado, cielo).convert("RGB")
    lejos = Image.blend(bg.filter(ImageFilter.GaussianBlur(DESENFOQUE_LEJOS)), Image.new("RGB", bg.size, BRUMA.get(time, BRUMA["dia"])), BRUMA_LEJOS)
    col = Image.new("L", (1, BG_H))
    col.putdata([int(255 * _lejania(y)) for y in range(BG_H)])
    return Image.composite(lejos, bg, col.resize(bg.size)).convert("RGBA")


def _camara_cine(spec: dict, t: float, dur: float, scene_idx: int) -> tuple[float, float, float]:
    """(paneo en px, zoom, centro x). Arranca y termina suave, y se acerca hacia quien habla o protagoniza."""
    k = max(0.0, min(1.0, t / max(dur, 0.1)))
    e = k * k * (3 - 2 * k)
    z0, z1 = (1.0, ZOOM_CINE) if scene_idx % 2 == 0 else (ZOOM_CINE, 1.0)
    z = z0 + (z1 - z0) * e
    quien = spec.get("habla") or spec.get("protagonista")
    x = next((float(c.get("x", 0.5)) for c in spec.get("personajes", []) if c.get("nombre") == quien), 0.5)
    lado = max(-1.0, min(1.0, (x - 0.5) / 0.25))
    if abs(lado) < 0.2:
        lado = 0.4 if scene_idx % 2 else -0.4
    pan = (BG_W - BG_W / z) / 2 * 0.8 * lado
    return pan, z, BG_W / 2 + pan


def _paralaje(fondo: Image.Image, pan: float, z: float, cx: float) -> Image.Image:
    """Cada franja del fondo por encima del suelo se desplaza y se acerca una fracción de lo que hace la cámara
    (más arriba = más lejos = se mueve menos). El suelo queda intacto: nadie patina ni flota."""
    if abs(pan) < 0.01 and abs(z - 1) < 1e-4:
        return fondo.copy()

    def origen(x: float, y: float) -> float:
        f = LEJOS * _lejania(y)
        s = (1 + (z - 1) * (1 - f)) / z
        return cx + (x - f * pan - cx) / s

    malla = []
    ys = list(range(0, HORIZONTE, 120)) + [HORIZONTE, BG_H]
    for y0, y1 in zip(ys, ys[1:]):
        malla.append(((0, y0, BG_W, y1), (origen(0, y0), y0, origen(0, y1), y1, origen(BG_W, y1), y1, origen(BG_W, y0), y0)))
    return fondo.transform(fondo.size, Image.MESH, malla, Image.BILINEAR)


@lru_cache(maxsize=8)
def _luz_cine(time: str):
    """Luz que entra por la esquina donde está el sol (o la luna) y viñeta muy suave: máximo 9% en las esquinas.
    Devuelve (ganancia, suma) para aplicar cuadro = cuadro * ganancia + suma. Se calcula con decimales y con un
    grano fijo de medio nivel, para que el degradado no deje franjas ni rayas en el cielo."""
    import numpy as np

    color, fuerza, lado = LUZ.get(time, LUZ["dia"])
    w, h = config.WIDTH // 4, config.HEIGHT // 4          # es puro degradado: se calcula chico y se amplía
    v, u = np.mgrid[0:h, 0:w]
    u, v = u / w, v / h
    luz = np.clip(1 - np.hypot(u - (0.9 if lado > 0 else 0.1), (v - 0.05) * 1.1) / 1.05, 0, 1) ** 2 * fuerza
    vin = np.clip((np.hypot(u - 0.5, v - 0.5) / 0.707 - 0.6) / 0.4, 0, 1) ** 2 * 0.09

    def amplia(a):
        return np.asarray(Image.fromarray(a.astype("float32"), "F").resize((config.WIDTH, config.HEIGHT), Image.BICUBIC))[..., None]

    luz, vin = amplia(luz).clip(0, 1), amplia(vin).clip(0, 1)
    ganancia = (1 - luz) * (1 - vin)
    suma = np.array(color, dtype="float32") * luz * (1 - vin) + np.array((31, 42, 68), dtype="float32") * vin
    grano = np.random.default_rng(7).random((config.HEIGHT, config.WIDTH, 1), dtype="float32")   # 0..1, fijo
    return ganancia.astype("float32"), (suma + grano).astype("float32")


def _encuadre_cine(canvas: Image.Image, spec: dict, t: float, dur: float, scene_idx: int, time: str) -> Image.Image:
    import numpy as np

    _, z, cx = _camara_cine(spec, t, dur, scene_idx)
    cw, ch_ = BG_W / z, BG_H / z
    cy = BG_H / 2 + (BG_H - ch_) / 2 * 0.3
    box = (cx - cw / 2, cy - ch_ / 2, cx + cw / 2, cy + ch_ / 2)
    frame = canvas.convert("RGB").resize((config.WIDTH, config.HEIGHT), Image.BICUBIC, box=box)   # RGB antes de escalar: el alfa del lienzo no significa nada
    ganancia, suma = _luz_cine(time if time in LUZ else "dia")
    px = np.asarray(frame, dtype="float32") * ganancia + suma
    return Image.fromarray(px.clip(0, 255).astype("uint8"), "RGB")


def _cuadro(tarea: tuple) -> Image.Image:
    """Un cuadro (para repartirlos entre los núcleos). `estudio`: la imagen de los Shorts; si no, la de antes."""
    con_estudio, spec, t, dur, si, boca = tarea
    if con_estudio:
        from . import estudio
        return estudio.scene_frame(spec, t, dur, si, float(boca))
    return scene_frame(spec, t, dur, si, spec.get("protagonista"), bool(boca))


def render_scenes(story: dict, durs: list[float], out: Path, mouths: list[list[bool]] | None = None) -> Path:
    """Anima el cuento. Si la imagen «estudio» falla, el video sale con la de antes: nunca se queda un horario vacío."""
    if config.ESTUDIO:
        try:
            return _animar(story, durs, out, mouths, True)
        except Exception as e:  # noqa: BLE001
            print(f"La imagen «estudio» falló ({type(e).__name__}: {e}); este video sale con la imagen anterior", flush=True)
    return _animar(story, durs, out, mouths, False)


def _animar(story: dict, durs: list[float], out: Path, mouths: list[list[bool]] | None, con_estudio: bool) -> Path:
    import multiprocessing as mp

    fps = config.FPS
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{config.WIDTH}x{config.HEIGHT}", "-r", str(fps), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", str(out)],
        stdin=subprocess.PIPE)
    fade_frames = int(FADE_S * fps)
    cuadros = [int(round(d * fps)) for d in durs]
    tareas = ((con_estudio, spec, f / fps, dur, si, mouths[si][f] if mouths and f < len(mouths[si]) else 0)
              for si, (spec, dur) in enumerate(zip(story["scenes"], durs)) for f in range(cuadros[si]))
    # Los cuadros se reparten entre los núcleos. `spawn`: la voz ya cargó PyTorch con sus hilos y un `fork` podría
    # quedarse trabado. La imagen de antes, que es el respaldo, va en un solo proceso para no depender de esto.
    grupo = mp.get_context("spawn").Pool(os.cpu_count() or 1) if con_estudio else None
    try:
        listos = grupo.imap(_cuadro, tareas) if grupo else map(_cuadro, tareas)
        last = frame = None
        for n in cuadros:
            for f in range(n):
                frame = listos.next(timeout=300) if grupo else next(listos)
                if last is not None and f < fade_frames:
                    frame = Image.blend(last, frame, (f + 1) / (fade_frames + 1))
                proc.stdin.write(frame.tobytes())
            last = frame
        proc.stdin.close()
    except BaseException:
        proc.kill()
        proc.wait()
        raise
    finally:
        if grupo:
            grupo.terminate()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falló al codificar la animación")
    return out


def mouth_track(voice_file: Path, lead: float, frames: int, fps: int) -> list[bool]:
    """Abre la boca cuando hay voz: volumen por cuadro, alternando para que se vea natural."""
    import numpy as np

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(voice_file), "-ac", "1", "-ar", "8000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    hop = 8000 // fps
    n = len(pcm) // hop
    rms = np.sqrt((pcm[: n * hop].reshape(n, hop) ** 2).mean(axis=1)) if n else np.zeros(0)
    thr = max(rms.max() * 0.12, 250) if n else 1
    offset = int(lead * fps)
    out = []
    for f in range(frames):
        k = f - offset
        on = 0 <= k < n and rms[k] > thr
        out.append(bool(on and (f // 3) % 2 == 0))  # abre y cierra cada 3 cuadros
    return out
