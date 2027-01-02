"""Dibujos educativos (formas, animales, frutas, cosas) en el mismo estilo de Enty: trazo grueso azul tinta,
colores planos y caritas tiernas. Cada dibujo cabe en una caja de 300x300 centrada en (150, 150).

Un dibujo se pide por nombre, y opcionalmente con color: "triangulo", "triangulo:azul", "globo:rojo", "pez:naranja".
"""
import math
from functools import lru_cache
from io import BytesIO

from PIL import Image

from .cast import INK
from .scene import CON_COLOR, prop_svg_inline

COLORES = {
    "rojo": "#FF5A5F", "azul": "#4C8DF6", "amarillo": "#FFD23F", "verde": "#5CC93C", "naranja": "#FF9F43",
    "morado": "#A66CFF", "rosa": "#FF8FC7", "cafe": "#A0703E", "blanco": "#FFFFFF", "negro": "#3A3F55",
    "gris": "#A8B2C8", "turquesa": "#3DD6C6", "celeste": "#8FD8FF",
}
# Nombres para decirlos en voz alta (con acento) cuando el guion los necesita.
NOMBRE_COLOR = {"cafe": "café"}


def color(c: str | None, default: str = "rojo") -> str:
    if not c:
        c = default
    return c if c.startswith("#") else COLORES.get(c, COLORES[default])


def _eyes(x1, x2, y, r=13, look=(3, 3)):
    return "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{INK}"/><circle cx="{x - r * .35 + look[0] * 0}" cy="{y - r * .4}" r="{r * .38}" fill="#fff"/>'
                   for x in (x1, x2))


def _smile(x, y, w=22, sw=6):
    return f'<path d="M{x - w / 2} {y} Q{x} {y + w * .6} {x + w / 2} {y}" stroke="{INK}" stroke-width="{sw}" fill="none" stroke-linecap="round"/>'


def _cheeks(x1, x2, y, r=10):
    return "".join(f'<ellipse cx="{x}" cy="{y}" rx="{r * 1.3}" ry="{r * .8}" fill="#FF8FA3" opacity=".7"/>' for x in (x1, x2))


S = f'stroke="{INK}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"'


def _star_pts(cx, cy, r1, r2, n=5):
    return " ".join(f"{cx + math.cos(-math.pi / 2 + i * math.pi / n) * (r1 if i % 2 == 0 else r2):.1f},"
                    f"{cy + math.sin(-math.pi / 2 + i * math.pi / n) * (r1 if i % 2 == 0 else r2):.1f}" for i in range(2 * n))


def _shape(name, c):
    if name == "circulo":
        return f'<circle cx="150" cy="150" r="115" fill="{c}" {S}/>'
    if name == "cuadrado":
        return f'<rect x="40" y="40" width="220" height="220" rx="14" fill="{c}" {S}/>'
    if name == "rectangulo":
        return f'<rect x="15" y="80" width="270" height="140" rx="14" fill="{c}" {S}/>'
    if name == "triangulo":
        return f'<path d="M150 30 L270 255 L30 255Z" fill="{c}" {S}/>'
    if name == "ovalo":
        return f'<ellipse cx="150" cy="150" rx="135" ry="90" fill="{c}" {S}/>'
    if name == "rombo":
        return f'<path d="M150 20 L265 150 L150 280 L35 150Z" fill="{c}" {S}/>'
    if name == "estrella":
        return f'<polygon points="{_star_pts(150, 158, 130, 56)}" fill="{c}" {S}/>'
    if name == "corazon":
        return (f'<path d="M150 265 C40 195 20 120 60 80 C100 40 140 60 150 95 C160 60 200 40 240 80 '
                f'C280 120 260 195 150 265Z" fill="{c}" {S}/>')
    if name == "hexagono":
        pts = " ".join(f"{150 + 125 * math.cos(math.pi / 6 + i * math.pi / 3):.1f},{150 + 125 * math.sin(math.pi / 6 + i * math.pi / 3):.1f}" for i in range(6))
        return f'<polygon points="{pts}" fill="{c}" {S}/>'
    return None


SHAPES = ("circulo", "cuadrado", "rectangulo", "triangulo", "ovalo", "rombo", "estrella", "corazon", "hexagono")


def _thing(name, c):
    """Animales, frutas y cosas. `c` es el color pedido (o None para el color natural)."""
    if name == "copo":          # la nieve salía como una estrella blanca (revisión del 29 dic, «El clima»)
        brazo = '<path d="M150 150 V28 M150 62 L122 38 M150 62 L178 38 M150 100 L116 72 M150 100 L184 72"/>'
        copo = "".join(f'<g transform="rotate({60 * i} 150 150)">{brazo}</g>' for i in range(6))
        return "".join(f'<g fill="none" stroke="{c_}" stroke-width="{w}" stroke-linecap="round">{copo}</g>' for c_, w in ((INK, 30), ("#A9E3FF", 16)))
    if name == "diente":        # los dientes también (en cola, «Hábitos saludables»)
        return (f'<path d="M150 74 C112 40 48 52 48 120 C48 172 76 190 84 246 C90 284 118 280 124 240 C130 204 170 204 176 240 '
                f'C182 280 210 284 216 246 C224 190 252 172 252 120 C252 52 188 40 150 74Z" fill="#FFFFFF" {S}/>'
                f'<path d="M80 116 C82 96 92 86 106 84" fill="none" stroke="#BFE6FF" stroke-width="14" stroke-linecap="round"/>')
    if name == "globo":
        c = c or COLORES["rojo"]
        return (f'<path d="M150 228 Q140 260 160 285" stroke="{INK}" stroke-width="5" fill="none"/>'
                f'<ellipse cx="150" cy="120" rx="88" ry="105" fill="{c}" {S}/>'
                f'<path d="M140 222 L160 222 L150 236Z" fill="{c}" {S}/>'
                f'<ellipse cx="115" cy="80" rx="18" ry="30" fill="#fff" opacity=".45"/>')
    if name == "sol":
        rays = "".join(f'<path d="M{150 + 92 * math.cos(a):.0f} {150 + 92 * math.sin(a):.0f} L{150 + 135 * math.cos(a):.0f} {150 + 135 * math.sin(a):.0f}" stroke="{INK}" stroke-width="22" stroke-linecap="round"/>'
                       f'<path d="M{150 + 92 * math.cos(a):.0f} {150 + 92 * math.sin(a):.0f} L{150 + 135 * math.cos(a):.0f} {150 + 135 * math.sin(a):.0f}" stroke="#FFB627" stroke-width="10" stroke-linecap="round"/>'
                       for a in [i * math.pi / 4 for i in range(8)])
        return rays + f'<circle cx="150" cy="150" r="80" fill="{c or "#FFD23F"}" {S}/>' + _eyes(122, 178, 140, 10) + _smile(150, 170) + _cheeks(108, 192, 168)
    if name == "luna":
        return (f'<path d="M190 40 A115 115 0 1 0 250 215 A95 95 0 1 1 190 40Z" fill="{c or "#FFF3B0"}" {S}/>'
                + f'<circle cx="120" cy="150" r="9" fill="{INK}"/>' + _smile(130, 185, 18))
    if name == "nube":
        return (f'<path d="M60 220 C15 220 15 150 65 145 C65 85 145 65 165 115 C195 85 260 105 250 160 C290 170 285 220 240 220Z" fill="{c or "#FFFFFF"}" {S}/>'
                + _eyes(125, 185, 175, 10) + _smile(155, 195, 18))
    if name == "gota":
        return (f'<path d="M150 25 C150 25 60 140 60 190 C60 245 100 275 150 275 C200 275 240 245 240 190 C240 140 150 25 150 25Z" fill="{c or "#6FD3F7"}" {S}/>'
                + _eyes(120, 180, 190, 11) + _smile(150, 220, 20))
    if name == "arcoiris":
        cols = ["#FF5A5F", "#FF9F43", "#FFD23F", "#5CC93C", "#4C8DF6", "#A66CFF"]
        arcs = "".join(f'<path d="M{20 + i * 18} 240 A{130 - i * 18} {130 - i * 18} 0 0 1 {280 - i * 18} 240" stroke="{col}" stroke-width="18" fill="none"/>'
                       for i, col in enumerate(cols))
        return (f'<path d="M11 240 A139 139 0 0 1 289 240" stroke="{INK}" stroke-width="6" fill="none"/>' + arcs
                + f'<ellipse cx="45" cy="245" rx="45" ry="28" fill="#fff" {S}/><ellipse cx="255" cy="245" rx="45" ry="28" fill="#fff" {S}/>')
    if name == "pez":
        c = c or COLORES["naranja"]
        return (f'<path d="M215 150 L285 95 L285 205Z" fill="{c}" {S}/>'
                f'<ellipse cx="140" cy="150" rx="105" ry="75" fill="{c}" {S}/>'
                f'<path d="M150 80 Q170 45 205 95" fill="{c}" {S}/>'
                f'<circle cx="85" cy="135" r="15" fill="{INK}"/><circle cx="80" cy="129" r="6" fill="#fff"/>'
                + _smile(70, 170, 20) + f'<path d="M150 110 Q170 150 150 190" stroke="{INK}" stroke-width="6" fill="none" opacity=".5"/>')
    if name == "mariposa":
        c = c or COLORES["morado"]
        wings = (f'<ellipse cx="90" cy="105" rx="70" ry="60" fill="{c}" {S}/><ellipse cx="210" cy="105" rx="70" ry="60" fill="{c}" {S}/>'
                 f'<ellipse cx="100" cy="200" rx="52" ry="45" fill="{c}" {S}/><ellipse cx="200" cy="200" rx="52" ry="45" fill="{c}" {S}/>'
                 f'<circle cx="85" cy="105" r="20" fill="#FFD23F"/><circle cx="215" cy="105" r="20" fill="#FFD23F"/>')
        return (wings + f'<rect x="132" y="80" width="36" height="160" rx="18" fill="{INK}"/>'
                f'<path d="M142 85 Q120 40 105 35 M158 85 Q180 40 195 35" stroke="{INK}" stroke-width="6" fill="none"/>'
                f'<circle cx="142" cy="100" r="5" fill="#fff"/><circle cx="158" cy="100" r="5" fill="#fff"/>')
    if name == "abeja":
        return (f'<ellipse cx="125" cy="85" rx="45" ry="35" fill="#E8F7FF" {S} opacity=".95"/><ellipse cx="185" cy="80" rx="45" ry="35" fill="#E8F7FF" {S}/>'
                f'<ellipse cx="150" cy="170" rx="110" ry="80" fill="{c or "#FFD23F"}" {S}/>'
                f'<path d="M140 95 Q125 170 140 245" stroke="{INK}" stroke-width="24" fill="none"/>'
                f'<path d="M195 105 Q180 170 195 238" stroke="{INK}" stroke-width="24" fill="none"/>'
                f'<path d="M258 170 L285 170" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>'
                + _eyes(70, 105, 155, 11) + _smile(88, 190, 20) + _cheeks(60, 118, 180, 8))
    if name == "mariquita":
        c = c or COLORES["rojo"]
        return (f'<circle cx="150" cy="80" r="45" fill="{INK}"/>'
                f'<ellipse cx="150" cy="170" rx="115" ry="100" fill="{c}" {S}/>'
                f'<path d="M150 72 L150 270" stroke="{INK}" stroke-width="8"/>'
                + "".join(f'<circle cx="{x}" cy="{y}" r="18" fill="{INK}"/>' for x, y in [(95, 140), (205, 140), (85, 205), (215, 205), (125, 240), (175, 240)])
                + '<circle cx="135" cy="70" r="9" fill="#fff"/><circle cx="165" cy="70" r="9" fill="#fff"/>')
    if name == "caracol":
        return (f'<path d="M20 250 Q20 200 70 200 L230 200 Q275 200 280 250Z" fill="#B5E48C" {S}/>'
                f'<path d="M40 200 Q30 130 70 120 Q60 70 70 50" stroke="{INK}" stroke-width="8" fill="none"/>'
                f'<circle cx="175" cy="150" r="95" fill="{c or "#FF9F43"}" {S}/>'
                f'<path d="M175 150 m-15 0 a15 15 0 1 1 30 0 a35 35 0 1 1 -70 0 a55 55 0 1 1 110 0 a72 72 0 1 1 -144 0" stroke="{INK}" stroke-width="7" fill="none"/>'
                f'<circle cx="70" cy="50" r="10" fill="{INK}"/>' + _smile(70, 225, 18))
    if name == "pollito":
        return (f'<path d="M110 255 L105 285 M190 255 L195 285" stroke="#FF9F43" stroke-width="10" stroke-linecap="round"/>'
                f'<ellipse cx="150" cy="185" rx="105" ry="85" fill="{c or "#FFE14D"}" {S}/>'
                f'<circle cx="150" cy="105" r="70" fill="{c or "#FFE14D"}" {S}/>'
                f'<path d="M140 35 Q150 10 160 35" stroke="{INK}" stroke-width="7" fill="none"/>'
                f'<path d="M132 122 L168 122 L150 145Z" fill="#FF9F43" {S}/>' + _eyes(122, 178, 95, 11) + _cheeks(105, 195, 125, 9)
                + f'<path d="M70 185 Q40 175 50 215" stroke="{INK}" stroke-width="8" fill="none"/>')
    if name in ("rana", "rana_seria", "rana_asustada"):   # la voz decía «suspiró» y la ranita seguía sonriendo (31 dic)
        c = c or COLORES["verde"]
        boca = {"rana": f'<path d="M80 185 Q150 240 220 185" stroke="{INK}" stroke-width="8" fill="#FF8FA3"/>',
                "rana_seria": f'<path d="M100 212 Q150 184 200 212" stroke="{INK}" stroke-width="9" fill="none" stroke-linecap="round"/>'
                              f'<path d="M62 52 L120 74 M238 52 L180 74" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>',
                "rana_asustada": f'<ellipse cx="150" cy="208" rx="30" ry="34" fill="#C2476A" {S}/>'}[name]
        return (f'<ellipse cx="150" cy="185" rx="125" ry="90" fill="{c}" {S}/>'
                f'<circle cx="95" cy="95" r="42" fill="{c}" {S}/><circle cx="205" cy="95" r="42" fill="{c}" {S}/>'
                f'<circle cx="95" cy="95" r="22" fill="#fff"/><circle cx="205" cy="95" r="22" fill="#fff"/>'
                f'<circle cx="98" cy="100" r="12" fill="{INK}"/><circle cx="208" cy="100" r="12" fill="{INK}"/>'
                + boca + _cheeks(60, 240, 165, 12))
    if name in ("gato", "perro", "conejo", "oso"):
        base = {"gato": "#FFB86B", "perro": "#C8955F", "conejo": "#F2F2F7", "oso": "#A0703E"}[name]
        c = c or base
        ears = {
            "gato": f'<path d="M60 110 L70 20 L135 75Z" fill="{c}" {S}/><path d="M240 110 L230 20 L165 75Z" fill="{c}" {S}/>',
            "perro": f'<ellipse cx="55" cy="140" rx="35" ry="75" fill="#8B5A2B" {S} transform="rotate(20 55 140)"/><ellipse cx="245" cy="140" rx="35" ry="75" fill="#8B5A2B" {S} transform="rotate(-20 245 140)"/>',
            "conejo": f'<ellipse cx="110" cy="55" rx="28" ry="70" fill="{c}" {S}/><ellipse cx="190" cy="55" rx="28" ry="70" fill="{c}" {S}/><ellipse cx="110" cy="60" rx="12" ry="45" fill="#FF8FA3"/><ellipse cx="190" cy="60" rx="12" ry="45" fill="#FF8FA3"/>',
            "oso": f'<circle cx="75" cy="80" r="38" fill="{c}" {S}/><circle cx="225" cy="80" r="38" fill="{c}" {S}/>',
        }[name]
        snout = (f'<ellipse cx="150" cy="200" rx="45" ry="32" fill="#FFF4E0" {S}/>' if name in ("perro", "oso") else "")
        whisk = (f'<path d="M95 200 L40 190 M95 212 L40 220 M205 200 L260 190 M205 212 L260 220" stroke="{INK}" stroke-width="5"/>' if name == "gato" else "")
        return (ears + f'<circle cx="150" cy="160" r="110" fill="{c}" {S}/>' + snout + whisk
                + _eyes(110, 190, 145, 14) + f'<ellipse cx="150" cy="185" rx="14" ry="10" fill="{INK}"/>'
                + _smile(150, 205, 30) + _cheeks(85, 215, 190, 11))
    if name == "castillo":   # castillo de arena
        a, sombra = c or "#F2C572", "#D9A650"
        torre = lambda x, y, an: (f'<path d="M{x} 275 L{x} {y} h{an / 5} v16 h{an / 5} v-16 h{an / 5} v16 h{an / 5} v-16 h{an / 5} L{x + an} 275Z" fill="{a}" {S}/>')  # noqa: E731
        return (torre(105, 95, 90) + torre(20, 150, 80) + torre(200, 150, 80)
                + f'<path d="M125 275 V225 a25 25 0 0 1 50 0 V275Z" fill="{sombra}" {S}/>'
                f'<path d="M150 95 V25" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
                f'<path d="M150 25 L205 45 L150 65Z" fill="#FF5A5F" {S}/>'
                + "".join(f'<rect x="{x}" y="{y}" width="16" height="26" rx="8" fill="{INK}"/>' for x, y in ((52, 195), (232, 195), (142, 140))))
    if name == "pato":
        return (f'<ellipse cx="160" cy="200" rx="120" ry="70" fill="{c or "#FFE14D"}" {S}/>'
                f'<circle cx="100" cy="105" r="60" fill="{c or "#FFE14D"}" {S}/>'
                f'<path d="M45 110 Q10 115 20 135 Q45 140 70 125Z" fill="#FF9F43" {S}/>'
                f'<circle cx="95" cy="95" r="11" fill="{INK}"/><circle cx="92" cy="90" r="4" fill="#fff"/>'
                f'<path d="M150 190 Q200 160 230 200" stroke="{INK}" stroke-width="7" fill="none"/>')
    if name == "platano":
        return (f'<path d="M50 90 Q70 250 250 220 Q270 215 260 200 Q120 210 90 80 Q75 60 50 90Z" fill="{c or "#FFE14D"}" {S}/>'
                f'<path d="M55 85 L45 60" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>')
    if name == "uva":
        c = c or COLORES["morado"]
        pts = [(150, 95), (110, 120), (190, 120), (90, 160), (150, 160), (210, 160), (115, 200), (185, 200), (150, 240)]
        return (f'<path d="M150 75 L160 30" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>'
                f'<path d="M160 45 Q200 20 225 50 Q195 70 160 45Z" fill="#5CC93C" {S}/>'
                + "".join(f'<circle cx="{x}" cy="{y}" r="32" fill="{c}" {S}/><circle cx="{x - 10}" cy="{y - 10}" r="7" fill="#fff" opacity=".5"/>' for x, y in pts))
    if name == "naranja":
        return (f'<circle cx="150" cy="160" r="110" fill="{c or "#FF9F43"}" {S}/>'
                f'<path d="M150 50 Q190 15 225 45 Q190 75 150 50Z" fill="#5CC93C" {S}/>'
                f'<circle cx="110" cy="120" r="18" fill="#fff" opacity=".4"/>')
    if name == "pera":
        return (f'<path d="M150 50 C110 50 115 120 85 160 C50 210 80 275 150 275 C220 275 250 210 215 160 C185 120 190 50 150 50Z" fill="{c or "#B5E48C"}" {S}/>'
                f'<path d="M150 52 L158 20" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>')
    if name == "sandia":
        return (f'<path d="M20 110 A130 130 0 0 0 280 110Z" fill="#5CC93C" {S}/>'
                f'<path d="M42 110 A108 108 0 0 0 258 110Z" fill="{c or "#FF5A5F"}"/>'
                + "".join(f'<ellipse cx="{x}" cy="{y}" rx="6" ry="10" fill="{INK}"/>' for x, y in [(100, 140), (150, 160), (200, 140), (125, 190), (175, 190)]))
    if name == "zanahoria":
        return (f'<path d="M110 70 L190 70 L155 280 Q150 290 145 280Z" fill="{c or "#FF9F43"}" {S}/>'
                f'<path d="M150 70 Q120 20 100 30 M150 70 Q150 10 150 15 M150 70 Q180 20 200 30" stroke="#3E9C4A" stroke-width="14" fill="none" stroke-linecap="round"/>'
                f'<path d="M125 120 L145 120 M135 170 L155 170 M140 220 L152 220" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>')
    if name == "casa":
        return (f'<rect x="55" y="130" width="190" height="145" fill="{c or "#FFD166"}" {S}/>'
                f'<path d="M30 140 L150 30 L270 140Z" fill="#FF5A5F" {S}/>'
                f'<rect x="125" y="195" width="50" height="80" rx="8" fill="#A0703E" {S}/>'
                f'<rect x="75" y="160" width="40" height="40" fill="#8FD8FF" {S}/><rect x="185" y="160" width="40" height="40" fill="#8FD8FF" {S}/>')
    if name == "carro":
        c = c or COLORES["azul"]
        return (f'<path d="M30 200 L30 150 Q30 135 50 135 L80 135 L110 80 L200 80 L235 135 L260 135 Q275 135 275 155 L275 200Z" fill="{c}" {S}/>'
                f'<path d="M122 95 L150 95 L150 135 L100 135Z" fill="#8FD8FF" {S}/><path d="M165 95 L192 95 L215 135 L165 135Z" fill="#8FD8FF" {S}/>'
                f'<circle cx="85" cy="210" r="32" fill="{INK}"/><circle cx="85" cy="210" r="12" fill="#ddd"/>'
                f'<circle cx="220" cy="210" r="32" fill="{INK}"/><circle cx="220" cy="210" r="12" fill="#ddd"/>')
    if name == "arbol":
        return (f'<path d="M130 280 L135 170 L165 170 L170 280Z" fill="#A0703E" {S}/>'
                f'<circle cx="150" cy="115" r="90" fill="{c or "#5CC93C"}" {S}/>'
                f'<circle cx="80" cy="160" r="50" fill="{c or "#5CC93C"}" {S}/><circle cx="220" cy="160" r="50" fill="{c or "#5CC93C"}" {S}/>')
    if name == "lapiz":
        c = c or COLORES["amarillo"]
        return (f'<g transform="rotate(-40 150 150)"><rect x="40" y="120" width="190" height="60" fill="{c}" {S}/>'
                f'<path d="M230 120 L285 150 L230 180Z" fill="#FFE0A3" {S}/><path d="M268 140 L285 150 L268 160Z" fill="{INK}"/>'
                f'<rect x="15" y="120" width="30" height="60" rx="8" fill="#FF8FA3" {S}/></g>')
    if name == "pastel":
        return (f'<rect x="50" y="140" width="200" height="120" rx="14" fill="{c or "#FFB3C6"}" {S}/>'
                f'<path d="M50 175 Q75 195 100 175 Q125 195 150 175 Q175 195 200 175 Q225 195 250 175" stroke="#fff" stroke-width="14" fill="none"/>'
                f'<rect x="140" y="80" width="20" height="60" rx="5" fill="#8FD8FF" {S}/>'
                f'<path d="M150 40 Q165 60 150 78 Q135 60 150 40Z" fill="#FFB627" {S}/>')
    # palabras de las letras que salían sin dibujo o con otro en su lugar (revisión del 31 dic, «El abecedario completo»)
    if name == "isla":
        return (f'<circle cx="150" cy="150" r="125" fill="#DDF4FF" {S}/><path d="M28 178 A125 125 0 0 0 272 178Z" fill="#4CC9F0" {S}/>'
                f'<path d="M62 205 Q150 120 238 205 Q150 232 62 205Z" fill="{c or "#F2C572"}" {S}/>'
                f'<path d="M142 172 Q138 120 162 84 L176 90 Q156 124 160 172Z" fill="#A0703E" {S}/>'
                + "".join(f'<path d="M168 86 Q{a} {b} {x} {y} Q{d} {e} 168 86Z" fill="#5CC93C" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
                          for a, b, x, y, d, e in ((120, 50, 88, 92, 128, 76), (140, 28, 108, 50, 148, 58), (200, 30, 228, 54, 190, 60), (222, 58, 242, 100, 206, 80)))
                + '<path d="M70 236 q14 -12 28 0 t28 0 M170 246 q14 -12 28 0" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round"/>')
    if name == "jugo":
        return (f'<path d="M168 110 L196 22 L232 22" stroke="{INK}" stroke-width="24" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="M168 110 L196 22 L232 22" stroke="#FF5A5F" stroke-width="10" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<path d="M70 80 L230 80 L208 280 L92 280Z" fill="#EAF8FF" {S}/><path d="M80 122 L220 122 L204 270 L97 270Z" fill="{c or "#FF9F43"}"/><path d="M70 80 L230 80 L208 280 L92 280Z" fill="none" {S}/>'
                f'<circle cx="76" cy="84" r="44" fill="#FF9F43" {S}/><circle cx="76" cy="84" r="30" fill="#FFD9A0"/><path d="M76 56 V112 M50 70 L102 98 M102 70 L50 98" stroke="#FF9F43" stroke-width="6"/>'
                + _eyes(128, 176, 180, 11) + _smile(152, 202, 26))
    if name == "mano":       # la palma abierta con sus cinco dedos (1 ene: «¡Manos!» salía con una estrella)
        piel, dedos = c or "#F6C59A", ((88, 72, 108, 160), (128, 46, 134, 150), (168, 44, 160, 150), (206, 68, 186, 160), (250, 152, 196, 202))
        linea = lambda color, w: "".join(f'<path d="M{a} {b} L{d} {e}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round"/>' for a, b, d, e in dedos)
        palma = '<path d="M94 150 Q148 130 204 156 Q214 214 186 262 Q148 280 112 262 Q86 214 94 150Z" '
        return linea(INK, 46) + f'{palma}fill="{piel}" {S}/>' + linea(piel, 29) + (f'{palma}fill="{piel}" stroke="none"/>'
                f'<path d="M116 196 Q150 178 184 194 M122 226 Q150 214 178 224" stroke="{INK}" stroke-width="6" fill="none" stroke-linecap="round" opacity=".45"/>')
    if name == "pie":        # los dos piecitos vistos desde arriba, con sus dedos
        piel = c or "#F6C59A"
        uno = (f'<path d="M-34 -40 Q-44 30 -24 96 Q0 122 24 96 Q40 30 36 -36 Q2 -58 -34 -40Z" fill="{piel}" {S}/>'
               + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{piel}" stroke="{INK}" stroke-width="7"/>' for x, y, r in ((-30, -66, 19), (-4, -80, 14), (18, -76, 12), (35, -64, 11), (47, -48, 9))))
        return f'<g transform="translate(88 168) scale(-1 1) rotate(-6)">{uno}</g><g transform="translate(212 168) rotate(-6)">{uno}</g>'
    if name == "boca":       # una sonrisa abierta con dientes y lengua
        return (f'<path d="M36 112 Q150 62 264 112 Q246 244 150 250 Q54 244 36 112Z" fill="{c or "#E8505B"}" {S}/><path d="M62 124 Q150 92 238 124 Q222 220 150 226 Q78 220 62 124Z" fill="#7A2233"/>'
                f'<path d="M62 124 Q150 92 238 124 Q236 142 230 152 Q150 132 70 152 Q64 142 62 124Z" fill="#fff"/><path d="M96 200 Q150 158 204 200 Q184 224 150 226 Q116 224 96 200Z" fill="#FF9BAA"/>')
    if name == "ojo":        # los dos ojos bien abiertos
        return "".join(f'<ellipse cx="{x}" cy="150" rx="60" ry="74" fill="#fff" {S}/><circle cx="{x + d}" cy="156" r="38" fill="{c or "#4C8BF5"}"/><circle cx="{x + d}" cy="156" r="21" fill="{INK}"/><circle cx="{x + d + 11}" cy="141" r="10" fill="#fff"/>'
                       f'<path d="M{x - 52} 56 Q{x} 26 {x + 52} 56" stroke="{INK}" stroke-width="11" fill="none" stroke-linecap="round"/>' for x, d in ((82, 8), (218, -8)))
    if name == "sopa":       # el plato hondo que humea, con su cuchara
        return ("".join(f'<path d="M{x} 92 q-16 -20 0 -38 q16 -18 0 -36" stroke="#B8C4D6" stroke-width="10" fill="none" stroke-linecap="round"/>' for x in (106, 148, 190))
                + f'<path d="M214 136 L272 62" stroke="{INK}" stroke-width="24" stroke-linecap="round"/><path d="M214 136 L272 62" stroke="#C9D3E2" stroke-width="10" stroke-linecap="round"/>'
                f'<path d="M30 140 Q40 262 150 266 Q260 262 270 140Z" fill="#4CC9F0" {S}/><ellipse cx="150" cy="140" rx="120" ry="34" fill="#EAF8FF" {S}/><ellipse cx="150" cy="142" rx="98" ry="23" fill="{c or "#FF9F43"}"/>'
                f'<circle cx="112" cy="140" r="10" fill="#FF6B35"/><circle cx="164" cy="148" r="10" fill="#7ED957"/><circle cx="194" cy="137" r="8" fill="#FF6B35"/>')
    if name == "tomate":
        return (f'<path d="M150 88 Q232 62 264 140 Q276 236 196 264 Q150 276 104 264 Q24 236 36 140 Q68 62 150 88Z" fill="{c or "#FF4B3E"}" {S}/><path d="M62 150 Q64 118 92 106" stroke="#fff" stroke-width="12" fill="none" stroke-linecap="round" opacity=".6"/>'
                f'<path d="M150 92 Q118 74 84 96 Q112 108 120 124 Q138 108 150 132 Q162 108 180 124 Q188 108 216 96 Q182 74 150 92Z" fill="#5CC93C" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/><path d="M150 92 Q148 62 164 46" stroke="{INK}" stroke-width="12" fill="none" stroke-linecap="round"/>'
                + _eyes(112, 188, 176, 12) + _smile(150, 204, 30))
    if name == "nariz":      # una carita con la nariz grande: sola no se entiende
        piel = c or "#F6C59A"
        return (f'<circle cx="150" cy="155" r="122" fill="{piel}" {S}/><path d="M44 110 Q70 20 150 24 Q232 20 256 110 Q200 58 150 66 Q98 58 44 110Z" fill="#6B4226" {S}/>'
                + _eyes(96, 204, 128, 13) + f'<path d="M138 138 Q150 126 162 138 Q164 162 184 176 Q196 206 166 207 Q150 217 134 207 Q104 206 116 176 Q136 162 138 138Z" fill="#FF8F7A" {S}/>'
                f'<path d="M130 196 h3 M167 196 h3" {S}/>' + _smile(150, 232, 40) + _cheeks(72, 228, 188, 11))
    if name == "tambor":
        a = c or COLORES["rojo"]
        return (f'<path d="M40 30 L150 100 M260 30 L170 105" stroke="{INK}" stroke-width="22" stroke-linecap="round"/><path d="M40 30 L150 100 M260 30 L170 105" stroke="#E0A060" stroke-width="9" stroke-linecap="round"/>'
                f'<path d="M40 130 V225 A110 46 0 0 0 260 225 V130Z" fill="{a}" {S}/><path d="M42 145 L78 258 L114 168 L150 270 L186 168 L222 258 L258 145" stroke="#FFD23F" stroke-width="9" fill="none" stroke-linejoin="round"/>'
                f'<ellipse cx="150" cy="130" rx="110" ry="46" fill="#FFF4E0" {S}/><circle cx="152" cy="106" r="15" fill="#E0A060" {S}/><circle cx="168" cy="112" r="15" fill="#E0A060" {S}/>')
    if name == "tren":
        a = c or COLORES["rojo"]
        return (f'<circle cx="92" cy="28" r="17" fill="#fff" {S}/><circle cx="52" cy="20" r="11" fill="#fff" {S}/><path d="M72 120 L64 62 H112 L104 120Z" fill="#FFD23F" {S}/>'
                f'<rect x="38" y="112" width="140" height="100" rx="22" fill="{a}" {S}/><rect x="160" y="48" width="112" height="164" rx="12" fill="{COLORES["azul"] if a != COLORES["azul"] else COLORES["verde"]}" {S}/>'
                f'<rect x="184" y="74" width="64" height="58" rx="8" fill="#DDF4FF" {S}/><path d="M146 42 H286" stroke="{INK}" stroke-width="18" stroke-linecap="round"/>'
                f'<path d="M36 200 L10 240 H60Z" fill="#FFD23F" {S}/>'
                + "".join(f'<circle cx="{x}" cy="236" r="{r}" fill="{INK}"/><circle cx="{x}" cy="236" r="{r * .45:.0f}" fill="#FFD23F"/>' for x, r in ((88, 30), (152, 30), (226, 42)))
                + _eyes(76, 116, 152, 11) + _smile(96, 174, 24))
    if name == "hormiga":
        a = c or "#B5523B"
        return (f'<path d="M150 175 L118 250 M165 178 L165 258 M180 175 L214 250" stroke="{INK}" stroke-width="10" stroke-linecap="round"/><path d="M62 92 Q50 44 24 38 M92 86 Q98 42 122 32" stroke="{INK}" stroke-width="8" fill="none" stroke-linecap="round"/>'
                f'<ellipse cx="234" cy="158" rx="56" ry="46" fill="{a}" {S}/><ellipse cx="162" cy="160" rx="34" ry="28" fill="{a}" {S}/><circle cx="82" cy="138" r="58" fill="{a}" {S}/>'
                f'<circle cx="24" cy="38" r="9" fill="{INK}"/><circle cx="122" cy="32" r="9" fill="{INK}"/>' + _eyes(60, 102, 128, 12) + _smile(80, 156, 26) + _cheeks(42, 120, 152, 8))
    if name == "jirafa":
        a, m = c or "#FFD166", "#B5743A"
        return (f'<path d="M176 290 L160 120 L232 120 L262 290Z" fill="{a}" {S}/>' + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{m}"/>' for x, y, r in ((204, 168, 13), (190, 210, 12), (228, 216, 15), (206, 258, 14), (242, 268, 11)))
                + f'<path d="M140 52 V16 M186 46 V12" stroke="{INK}" stroke-width="10" stroke-linecap="round"/><circle cx="140" cy="14" r="11" fill="{m}" {S}/><circle cx="186" cy="12" r="11" fill="{m}" {S}/>'
                f'<path d="M228 74 Q270 50 282 74 Q264 102 226 96Z" fill="{a}" {S}/><path d="M110 60 Q170 20 226 62 Q250 112 206 140 Q160 160 90 158 Q44 156 42 124 Q46 96 84 94 Q96 90 110 60Z" fill="{a}" {S}/>'
                f'<path d="M84 94 Q46 96 42 124 Q44 156 90 158 Q112 158 120 128 Q112 94 84 94Z" fill="#FFF0CC" {S}/><circle cx="64" cy="114" r="5" fill="{INK}"/><circle cx="88" cy="112" r="5" fill="{INK}"/>'
                + _eyes(140, 190, 88, 13) + _smile(80, 134, 26) + _cheeks(168, 210, 122, 9))
    if name == "vaca":
        a = c or "#FFFFFF"
        return (f'<path d="M84 66 Q60 50 66 18 Q96 26 112 52Z M216 66 Q240 50 234 18 Q204 26 188 52Z" fill="#FFF0CC" {S}/>'
                f'<ellipse cx="42" cy="104" rx="38" ry="22" fill="{a}" {S} transform="rotate(14 42 104)"/><ellipse cx="258" cy="104" rx="38" ry="22" fill="{a}" {S} transform="rotate(-14 258 104)"/>'
                f'<path d="M70 110 Q72 44 150 44 Q228 44 230 110 L222 210 Q150 260 78 210Z" fill="{a}" {S}/><path d="M160 48 Q224 50 226 112 L222 152 Q166 150 160 48Z" fill="#4A4E69"/><path d="M70 110 Q72 44 150 44 Q228 44 230 110 L222 210 Q150 260 78 210Z" fill="none" {S}/>'
                f'<ellipse cx="150" cy="222" rx="92" ry="58" fill="#FFB3C6" {S}/><ellipse cx="118" cy="206" rx="9" ry="12" fill="{INK}"/><ellipse cx="182" cy="206" rx="9" ry="12" fill="{INK}"/>'
                f'<circle cx="196" cy="128" r="22" fill="#fff"/>' + _eyes(106, 196, 128, 14) + _smile(150, 240, 50))
    if name == "zapato":
        a = c or COLORES["rojo"]
        return (f'<path d="M50 70 L140 62 Q150 130 214 146 Q282 160 282 218 L282 232 L36 232 Q44 150 50 70Z" fill="{a}" {S}/><path d="M232 152 Q284 168 282 226 L222 226 Q212 182 232 152Z" fill="#fff" {S}/>'
                f'<rect x="26" y="222" width="264" height="34" rx="17" fill="#fff" {S}/><path d="M50 70 L140 62 L142 88 L48 96Z" fill="#FFD23F" {S}/>'
                f'<path d="M132 116 L172 100 M146 142 L188 122 M168 162 L206 142" stroke="{INK}" stroke-width="18" stroke-linecap="round"/><path d="M132 116 L172 100 M146 142 L188 122 M168 162 L206 142" stroke="#fff" stroke-width="7" stroke-linecap="round"/>')
    if name in ("zorro", "lobo"):
        a = c or {"zorro": "#FF8A3D", "lobo": "#8E9AB5"}[name]
        oreja = {"zorro": "#FFF4E0", "lobo": "#5C6784"}[name]
        return (f'<path d="M44 140 L42 18 L134 74Z M256 140 L258 18 L166 74Z" fill="{a}" {S}/><path d="M66 96 L64 54 L98 76Z M234 96 L236 54 L202 76Z" fill="{oreja}"/>'
                f'<path d="M40 138 Q60 62 150 62 Q240 62 260 138 Q262 170 232 188 Q196 212 150 272 Q104 212 68 188 Q38 170 40 138Z" fill="{a}" {S}/>'
                f'<path d="M48 160 Q104 150 150 204 Q196 150 252 160 Q246 180 232 188 Q196 212 150 272 Q104 212 68 188 Q54 180 48 160Z" fill="#FFF8EC"/><path d="M40 138 Q60 62 150 62 Q240 62 260 138 Q262 170 232 188 Q196 212 150 272 Q104 212 68 188 Q38 170 40 138Z" fill="none" {S}/>'
                + _eyes(104, 196, 138, 14) + f'<ellipse cx="150" cy="252" rx="19" ry="14" fill="{INK}"/>'
                + (f'<path d="M118 106 L84 100 M182 106 L216 100" stroke="{INK}" stroke-width="7" stroke-linecap="round"/><ellipse cx="150" cy="222" rx="13" ry="16" fill="{INK}"/>' if name == "lobo" else _smile(150, 222, 30)) + _cheeks(74, 226, 176, 10))
    if name == "mesa":
        a = c or "#C98B52"
        return (f'<path d="M62 130 L50 282 M238 130 L250 282" stroke="{INK}" stroke-width="34" stroke-linecap="round"/><path d="M62 130 L50 282 M238 130 L250 282" stroke="{a}" stroke-width="17" stroke-linecap="round"/>'
                f'<rect x="46" y="128" width="208" height="38" fill="{a}" {S}/><rect x="14" y="92" width="272" height="42" rx="16" fill="{a}" {S}/><path d="M44 112 H150 M180 112 H220" stroke="{INK}" stroke-width="5" opacity=".35" stroke-linecap="round"/>'
                f'<path d="M122 92 L132 44 H168 L178 92Z" fill="#8FD8FF" {S}/><path d="M150 44 Q142 18 150 6" stroke="#3E9C4A" stroke-width="9" fill="none"/><circle cx="150" cy="14" r="17" fill="#FF8FC7" {S}/>')
    if name == "silla":
        a = c or "#C98B52"
        return (f'<path d="M92 190 V284 M222 190 V284" stroke="{INK}" stroke-width="32" stroke-linecap="round"/><path d="M92 190 V284 M222 190 V284" stroke="{a}" stroke-width="15" stroke-linecap="round"/>'
                f'<path d="M84 22 V180 M196 22 V160" stroke="{INK}" stroke-width="34" stroke-linecap="round"/><path d="M84 22 V180 M196 22 V160" stroke="{a}" stroke-width="17" stroke-linecap="round"/>'
                f'<rect x="76" y="36" width="128" height="32" rx="8" fill="{a}" {S}/><rect x="76" y="92" width="128" height="32" rx="8" fill="{a}" {S}/><path d="M70 160 H206 L246 200 H76Z" fill="#FF8FA3" {S}/><rect x="68" y="196" width="184" height="24" rx="10" fill="{a}" {S}/>')
    if name == "pulpo":
        a = c or "#B98CFF"
        pies = ((70, 190, 20, 230, 44, 272), (104, 200, 76, 250, 98, 282), (150, 205, 136, 260, 154, 286), (196, 200, 224, 250, 202, 282), (230, 190, 280, 230, 256, 272))
        d = " ".join(f"M{x1} {y1} Q{x2} {y2} {x3} {y3}" for x1, y1, x2, y2, x3, y3 in pies)
        return (f'<path d="{d}" stroke="{INK}" stroke-width="46" fill="none" stroke-linecap="round"/><path d="{d}" stroke="{a}" stroke-width="28" fill="none" stroke-linecap="round"/>'
                f'<path d="M44 190 Q30 24 150 24 Q270 24 256 190 Q150 236 44 190Z" fill="{a}" {S}/>' + _eyes(108, 192, 120, 16) + _smile(150, 150, 40) + _cheeks(78, 222, 156, 12))
    if name == "leon":
        melena = "".join(f'<circle cx="{150 + 92 * math.cos(k * math.pi / 6):.0f}" cy="{150 + 92 * math.sin(k * math.pi / 6):.0f}" r="40" fill="#C8692B" {S}/>' for k in range(12))
        a = c or "#FFC65C"
        return (melena + '<circle cx="150" cy="150" r="104" fill="#C8692B"/>' + f'<circle cx="92" cy="84" r="22" fill="{a}" {S}/><circle cx="208" cy="84" r="22" fill="{a}" {S}/><circle cx="150" cy="156" r="86" fill="{a}" {S}/>'
                + _eyes(114, 186, 140, 13) + f'<ellipse cx="150" cy="196" rx="40" ry="28" fill="#FFF4E0"/><path d="M134 172 H166 L150 190Z" fill="{INK}" {S}/><path d="M150 190 V202 M124 200 Q138 216 150 202 Q162 216 176 200" stroke="{INK}" stroke-width="6" fill="none" stroke-linecap="round"/>' + _cheeks(88, 212, 178, 10))
    if name == "pelota":
        return prop_svg_inline("pelota", 150, 265, 2.0, color=c)
    return None


THINGS = ("pelota", "globo", "sol", "luna", "nube", "gota", "arcoiris", "pez", "mariposa", "abeja", "mariquita", "caracol",
          "pollito", "rana", "gato", "perro", "conejo", "oso", "pato", "platano", "uva", "naranja", "pera", "sandia",
          "zanahoria", "copo", "diente", "casa", "carro", "arbol", "lapiz", "pastel", "castillo",
          "isla", "jugo", "nariz", "tambor", "tren", "hormiga", "jirafa", "vaca", "zapato", "zorro", "lobo", "mesa", "silla",
          "pulpo", "leon", "rana_seria", "rana_asustada", "mano", "pie", "boca", "ojo", "sopa", "tomate")
SIN_COLOR = ("arcoiris", "copo", "diente")   # piden color y no lo toman
# Los objetos de los Shorts también sirven (manzana, fresa, estrella, flor, hongo, hoja, regalo, libro…).
PROPS_OK = ("semilla", "manzana", "regalo", "flor", "hongo", "hoja", "cometa", "piedra", "fresa", "concha", "libro", "farol")
PROP_SCALE = {"semilla": 3.5, "flor": 0.95, "hongo": 1.15, "concha": 2.6, "cometa": 1.0, "farol": 1.3, "libro": 1.7}
TODOS = SHAPES + THINGS + PROPS_OK


def svg(spec: str) -> str:
    name, _, col = spec.partition(":")
    c = color(col, "rojo") if col else None
    body = None
    if name in SHAPES:
        body = _shape(name, c or COLORES["amarillo" if name == "estrella" else "rojo"])
    elif name in THINGS:
        body = _thing(name, c)
    elif name in PROPS_OK:
        body = prop_svg_inline(name, 150, 270, PROP_SCALE.get(name, 1.6), color=c)
    if body is None:
        raise ValueError(f"No sé dibujar «{spec}». Opciones: {', '.join(TODOS)}")
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300" viewBox="-12 -12 324 324">{body}</svg>'


def valido(spec: str) -> bool:
    """El dibujo existe y, si pide color, de verdad se pinta de ese color («manzana:verde» salía roja; 21 dic)."""
    name, _, col = spec.partition(":")
    if name not in TODOS or (col and col not in COLORES):
        return False
    return not col or (name not in SIN_COLOR and (name not in PROPS_OK or name in CON_COLOR))


@lru_cache(maxsize=256)
def imagen(spec: str, size: int) -> Image.Image:
    import cairosvg

    png = cairosvg.svg2png(bytestring=svg(spec).encode(), output_width=size, output_height=size)
    return Image.open(BytesIO(png)).convert("RGBA")
