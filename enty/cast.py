"""Elenco fijo de Enty y sus amigos, dibujado en SVG con el mismo estilo de la marca.

Cada personaje se dibuja con una expresión (feliz, triste, sorpresa, risa, dormido, bostezo) y con ojos
abiertos o cerrados (para parpadear). Los sprites se renderizan a PNG y se animan en render.
"""
from functools import lru_cache
from io import BytesIO

from PIL import Image

INK = "#1F2A44"
CHEEK = "#FF8FA3"
MOUTH = "#FF6B6B"
EXPRESSIONS = ("feliz", "triste", "sorpresa", "risa", "dormido", "bostezo")
OJOS_CERRADOS = ("dormido", "bostezo")   # estas dos expresiones no abren los ojos en toda la escena
TALK = "hablar"  # boca abierta para el lip sync (uso interno)

CAST = {
    "enty": {"es": "Enty, un brotecito turquesa, curioso, amable y valiente",
             "en": "Enty, a curious, kind and brave little turquoise sprout"},
    "lumi": {"es": "Lumi, una luciérnaga tímida cuya pancita brilla; le da pena hablar pero alumbra el camino",
             "en": "Lumi, a shy firefly whose tummy glows"},
    "nubi": {"es": "Nubi, una nubecita esponjosa y sensible; si se pone triste, llueve un poquito",
             "en": "Nubi, a fluffy, sensitive little cloud who rains a bit when sad"},
    "tito": {"es": "Tito, un caracol lento, con lentes, muy sabio y paciente; siempre tiene un buen consejo",
             "en": "Tito, a slow, wise and patient snail with glasses"},
    "kiki": {"es": "Kiki, una colibrí rapidísima e impaciente, muy alegre; a veces se apura demasiado",
             "en": "Kiki, a super-fast, cheerful and impatient hummingbird"},
}


# ---------- piezas comunes ----------

def _eye(cx, cy, rx, ry, closed=False, look=(6, 8), sw=8):
    if closed:
        return (f'<path d="M{cx - rx * 0.8} {cy + 4} Q{cx} {cy + ry * 0.55} {cx + rx * 0.8} {cy + 4}" '
                f'stroke="{INK}" stroke-width="{sw}" fill="none" stroke-linecap="round"/>')
    pr = min(rx, ry) * 0.6
    lx, ly = look
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#fff" stroke="{INK}" stroke-width="{sw}"/>'
            f'<circle cx="{cx + lx}" cy="{cy + ly}" r="{pr}" fill="{INK}"/>'
            f'<circle cx="{cx + lx + pr * 0.35}" cy="{cy + ly - pr * 0.4}" r="{pr * 0.38}" fill="#fff"/>'
            f'<circle cx="{cx + lx - pr * 0.3}" cy="{cy + ly + pr * 0.45}" r="{pr * 0.17}" fill="#fff"/>')


def _mouth(cx, cy, w, expr, sw=8):
    h = w / 2
    if expr == "triste":
        return (f'<path d="M{cx - h * 0.8} {cy + 10} Q{cx} {cy - 12} {cx + h * 0.8} {cy + 10}" '
                f'stroke="{INK}" stroke-width="{sw}" fill="none" stroke-linecap="round"/>')
    if expr == "hablar":
        return (f'<path d="M{cx - h * 0.75} {cy} Q{cx} {cy - 6} {cx + h * 0.75} {cy} Q{cx + h * 0.6} {cy + w * 0.55} {cx} {cy + w * 0.55} '
                f'Q{cx - h * 0.6} {cy + w * 0.55} {cx - h * 0.75} {cy}Z" fill="{MOUTH}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"/>'
                f'<ellipse cx="{cx}" cy="{cy + w * 0.38}" rx="{w * 0.18}" ry="{w * 0.1}" fill="#FF9AA8"/>')
    if expr == "dormido":
        return (f'<path d="M{cx - h * 0.5} {cy + 6} Q{cx} {cy + w * 0.32} {cx + h * 0.5} {cy + 6}" '
                f'stroke="{INK}" stroke-width="{sw}" fill="none" stroke-linecap="round"/>')
    if expr == "bostezo":
        return (f'<ellipse cx="{cx}" cy="{cy + w * 0.2}" rx="{w * 0.3}" ry="{w * 0.38}" fill="{MOUTH}" stroke="{INK}" stroke-width="{sw}"/>'
                f'<ellipse cx="{cx}" cy="{cy + w * 0.42}" rx="{w * 0.17}" ry="{w * 0.1}" fill="#FF9AA8"/>')
    if expr == "sorpresa":
        return f'<ellipse cx="{cx}" cy="{cy + 6}" rx="{w * 0.16}" ry="{w * 0.22}" fill="{MOUTH}" stroke="{INK}" stroke-width="{sw}"/>'
    if expr == "risa":
        return (f'<path d="M{cx - h} {cy - 4} Q{cx} {cy + w * 0.75} {cx + h} {cy - 4} Z" fill="{MOUTH}" '
                f'stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"/>')
    return (f'<path d="M{cx - h} {cy} Q{cx} {cy + w * 0.6} {cx + h} {cy} Q{cx} {cy + w * 0.22} {cx - h} {cy}Z" '
            f'fill="{MOUTH}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"/>')


def _brows(lx, rx, y, expr, sw=7):
    if expr == "triste":
        return (f'<path d="M{lx - 22} {y} L{lx + 18} {y - 12}" stroke="{INK}" stroke-width="{sw}" stroke-linecap="round"/>'
                f'<path d="M{rx + 22} {y} L{rx - 18} {y - 12}" stroke="{INK}" stroke-width="{sw}" stroke-linecap="round"/>')
    if expr == "sorpresa":
        return (f'<path d="M{lx - 20} {y - 8} Q{lx} {y - 22} {lx + 20} {y - 8}" stroke="{INK}" stroke-width="{sw}" fill="none" stroke-linecap="round"/>'
                f'<path d="M{rx - 20} {y - 8} Q{rx} {y - 22} {rx + 20} {y - 8}" stroke="{INK}" stroke-width="{sw}" fill="none" stroke-linecap="round"/>')
    return ""


def _cheeks(lx, rx, y, rx_=22, ry_=13):
    return (f'<ellipse cx="{lx}" cy="{y}" rx="{rx_}" ry="{ry_}" fill="{CHEEK}" opacity=".85"/>'
            f'<ellipse cx="{rx}" cy="{y}" rx="{rx_}" ry="{ry_}" fill="{CHEEK}" opacity=".85"/>')


def _arm(d, color, sw=30):
    return (f'<path d="{d}" stroke="{INK}" stroke-width="{sw}" fill="none" stroke-linecap="round"/>'
            f'<path d="{d}" stroke="{color}" stroke-width="{sw - 16}" fill="none" stroke-linecap="round"/>')


def _wrap(vb, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{body}</svg>'


# ---------- personajes ----------

def enty(expr="feliz", closed=False):
    look = (8, 10) if expr != "triste" else (0, 14)
    arms = (_arm("M56 250 C26 236 18 206 30 192", "#2EC4B6") + _arm("M344 250 C372 262 380 290 368 306", "#2EC4B6"))
    if expr in ("sorpresa", "risa"):
        arms = (_arm("M58 236 C30 214 26 180 40 160", "#2EC4B6") + _arm("M342 236 C370 214 374 180 360 160", "#2EC4B6"))
    if expr == "triste":
        arms = (_arm("M60 260 C40 280 38 310 50 326", "#2EC4B6") + _arm("M340 260 C360 280 362 310 350 326", "#2EC4B6"))
    body = f"""
<path d="M200 92 C200 70 200 55 202 40" stroke="{INK}" stroke-width="9" fill="none" stroke-linecap="round"/>
<path d="M202 46 C175 10 128 14 120 30 C140 56 182 60 202 46Z" fill="#7ED957" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>
<path d="M202 46 C222 6 272 4 282 22 C266 52 222 62 202 46Z" fill="#5CC93C" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>
<ellipse cx="148" cy="384" rx="42" ry="24" fill="#22A89B" stroke="{INK}" stroke-width="9"/>
<ellipse cx="252" cy="384" rx="42" ry="24" fill="#22A89B" stroke="{INK}" stroke-width="9"/>
{arms}
<path d="M200 88 C305 88 352 170 352 252 C352 335 290 382 200 382 C110 382 48 335 48 252 C48 170 95 88 200 88Z" fill="#2EC4B6" stroke="{INK}" stroke-width="10"/>
<ellipse cx="200" cy="300" rx="92" ry="66" fill="#BDF4EC"/>
{_eye(150, 200, 40, 46, closed, look)}{_eye(250, 200, 40, 46, closed, (-look[0], look[1]))}
{_brows(150, 250, 140, expr)}
{_cheeks(108, 292, 262)}
{_mouth(200, 262, 64, expr)}"""
    return _wrap("0 0 400 420", body)


def lumi(expr="feliz", closed=False):
    body = f"""
<defs><radialGradient id="g"><stop offset="0" stop-color="#FFF7B0" stop-opacity=".95"/><stop offset=".55" stop-color="#FFE55C" stop-opacity=".45"/><stop offset="1" stop-color="#FFE55C" stop-opacity="0"/></radialGradient></defs>
<ellipse cx="200" cy="290" rx="180" ry="128" fill="url(#g)"/>
<path d="M170 92 C160 60 140 40 118 34" stroke="{INK}" stroke-width="8" fill="none" stroke-linecap="round"/>
<path d="M230 92 C240 60 260 40 282 34" stroke="{INK}" stroke-width="8" fill="none" stroke-linecap="round"/>
<circle cx="116" cy="32" r="14" fill="#FFE55C" stroke="{INK}" stroke-width="7"/>
<circle cx="284" cy="32" r="14" fill="#FFE55C" stroke="{INK}" stroke-width="7"/>
<ellipse cx="96" cy="210" rx="78" ry="46" transform="rotate(-28 96 210)" fill="#E3F4FF" fill-opacity=".85" stroke="{INK}" stroke-width="7"/>
<ellipse cx="304" cy="210" rx="78" ry="46" transform="rotate(28 304 210)" fill="#E3F4FF" fill-opacity=".85" stroke="{INK}" stroke-width="7"/>
<ellipse cx="200" cy="318" rx="88" ry="78" fill="#FFE55C" stroke="{INK}" stroke-width="9"/>
<path d="M128 300 Q200 322 272 300" stroke="#F4B400" stroke-width="7" fill="none" stroke-linecap="round"/>
<path d="M136 340 Q200 362 264 340" stroke="#F4B400" stroke-width="7" fill="none" stroke-linecap="round"/>
<circle cx="200" cy="170" r="92" fill="#6A5AE0" stroke="{INK}" stroke-width="9"/>
{_eye(166, 160, 28, 32, closed, (4, 7))}{_eye(234, 160, 28, 32, closed, (-4, 7))}
{_brows(166, 234, 116, expr)}
{_cheeks(138, 262, 206, 16, 10)}
{_mouth(200, 206, 40, expr, 7)}"""
    return _wrap("0 0 400 420", body)


def nubi(expr="feliz", closed=False):
    rain = ""
    if expr == "triste":
        rain = "".join(f'<path d="M{x} {y} q-9 18 0 24 q9-6 0-24Z" fill="#7CC6FE" stroke="{INK}" stroke-width="5"/>'
                       for x, y in [(130, 330), (190, 352), (250, 334), (300, 356), (160, 382), (230, 388)])
    body = f"""{rain}
<path d="M80 300 C30 300 20 230 70 214 C60 160 120 130 160 150 C175 100 245 92 268 140 C310 120 362 150 350 204 C392 214 392 300 330 300 Z" fill="#F7F9FF" stroke="{INK}" stroke-width="10" stroke-linejoin="round"/>
<path d="M92 284 C150 300 260 300 330 284" stroke="#C9D8F5" stroke-width="14" fill="none" stroke-linecap="round"/>
{_eye(168, 206, 26, 30, closed, (3, 7))}{_eye(236, 206, 26, 30, closed, (-3, 7))}
{_brows(168, 236, 164, expr)}
{_cheeks(130, 274, 246, 18, 11)}
{_mouth(202, 246, 40, expr, 7)}"""
    return _wrap("0 0 400 420", body)


def tito(expr="feliz", closed=False):
    body = f"""
<path d="M30 372 C30 340 70 326 120 326 L336 326 C376 326 390 356 378 374 C370 386 346 388 326 388 L52 388 C38 388 30 382 30 372Z" fill="#C7B3FF" stroke="{INK}" stroke-width="9" stroke-linejoin="round"/>
<circle cx="262" cy="222" r="112" fill="#FF9F43" stroke="{INK}" stroke-width="10"/>
<path d="M262 222 m0 0 a18 18 0 1 1 18 18 a40 40 0 1 1 -48 -44 a64 64 0 1 1 86 72 a86 86 0 0 1 -136 -40" stroke="{INK}" stroke-width="8" fill="none" stroke-linecap="round"/>
<path d="M162 222 a100 100 0 0 1 52 -84" stroke="#FFC98F" stroke-width="12" fill="none" stroke-linecap="round"/>
<path d="M92 170 C84 130 70 108 56 98" stroke="{INK}" stroke-width="8" fill="none" stroke-linecap="round"/>
<path d="M132 170 C140 130 154 108 168 98" stroke="{INK}" stroke-width="8" fill="none" stroke-linecap="round"/>
<circle cx="54" cy="96" r="13" fill="#C7B3FF" stroke="{INK}" stroke-width="7"/>
<circle cx="170" cy="96" r="13" fill="#C7B3FF" stroke="{INK}" stroke-width="7"/>
<path d="M48 360 C38 280 48 168 112 166 C176 168 186 280 176 360Z" fill="#C7B3FF" stroke="{INK}" stroke-width="9" stroke-linejoin="round"/>
{_eye(88, 236, 22, 26, closed, (3, 5), 7)}{_eye(140, 236, 22, 26, closed, (-3, 5), 7)}
<circle cx="88" cy="236" r="31" fill="#ffffff" fill-opacity=".18" stroke="{INK}" stroke-width="6"/>
<circle cx="140" cy="236" r="31" fill="#ffffff" fill-opacity=".18" stroke="{INK}" stroke-width="6"/>
<path d="M119 232 Q114 226 109 232" stroke="{INK}" stroke-width="6" fill="none"/>
{_brows(88, 140, 196, expr, 6)}
{_cheeks(66, 162, 286, 13, 8)}
{_mouth(114, 292, 36, expr, 7)}"""
    return _wrap("0 0 400 420", body)


def kiki(expr="feliz", closed=False):
    body = f"""
<path d="M140 250 C70 240 20 180 30 140 C90 150 150 190 180 230Z" fill="#4CC9F0" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>
<path d="M250 230 C300 180 350 120 340 76 C290 100 240 150 214 210Z" fill="#3AA8E0" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>
<path d="M170 360 L150 404 L200 384 L250 404 L230 360Z" fill="#B5179E" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>
<ellipse cx="200" cy="270" rx="96" ry="104" fill="#F72585" stroke="{INK}" stroke-width="10"/>
<ellipse cx="200" cy="304" rx="58" ry="58" fill="#FFC2DE"/>
<path d="M190 168 C182 136 196 120 212 128 C204 140 206 152 214 166" fill="#B5179E" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>
<path d="M290 236 L388 222 L292 252Z" fill="{INK}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
{_eye(178, 226, 24, 28, closed, (6, 6))}{_eye(244, 226, 24, 28, closed, (8, 6))}
{_brows(178, 244, 184, expr)}
{_cheeks(146, 270, 266, 15, 9)}
{_mouth(212, 284, 34, expr, 7)}"""
    return _wrap("0 0 400 420", body)


MIRAN_IZQUIERDA = {"tito"}   # personajes cuyo dibujo original mira a la izquierda
DRAW = {"enty": enty, "lumi": lumi, "nubi": nubi, "tito": tito, "kiki": kiki}


@lru_cache(maxsize=128)
def sprite(name: str, expr: str = "feliz", closed: bool = False, height: int = 420) -> Image.Image:
    import cairosvg

    if expr not in EXPRESSIONS and expr != TALK:
        expr = "feliz"
    svg = DRAW[name](expr, closed or expr in OJOS_CERRADOS)
    png = cairosvg.svg2png(bytestring=svg.encode(), output_height=height)
    img = Image.open(BytesIO(png)).convert("RGBA")
    # Todos miran a la derecha si no se voltean. Tito está dibujado hacia la izquierda: sin esto caminaba de
    # espaldas y le daba la espalda a quien le hablaba (revisión del 21 dic).
    return img.transpose(Image.FLIP_LEFT_RIGHT) if name in MIRAN_IZQUIERDA else img
