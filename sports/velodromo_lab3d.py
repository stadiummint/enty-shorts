"""El velódromo del laboratorio 3D (ver sports/lab3d.py): la pista de madera con su peralte y sus líneas, la bici fija y las
tomas de cerca de lo que la voz explica.

Crítica del 1 ene (guion 148): el Short de «¿por qué las bicis de velódromo no tienen frenos?» salía en una carretera de
campo, con bicis de ruta que traían sus palancas de freno, y cuando la voz decía «si la rueda gira, los pedales también» no
se veían ni los pedales ni la cadena. Aquí la pista, el público y la bici son los de verdad, y los pedales van amarrados a
la rueda: si la bici frena, las piernas también.

Las medidas son las de la UCI a la escala del mundo (1 m = 2.4 unidades): la línea negra a 20 cm de la orilla de adentro, la
roja a 90 cm y la azul a 2.45 m; la franja azul claro va por dentro de la pista.
"""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

import sports.personaje3d as P
from sports import modelos_lab3d as M
from sports import sets_lab3d as S

E = None                                 # el módulo escena3d que corre (lo pone escena_lab3d)
METRO = 2.4
ORILLA = -2.6                            # y donde empieza la madera (la cámara está del lado de adentro)
NEGRA, ROJA, AZUL = (ORILLA + m * METRO for m in (0.20, 0.90, 2.45))
ALTA = 13.4                              # y donde acaba la pista, arriba
SUBE_DESDE, PERALTE = 1.9, 32.0          # donde ruedan va casi plana; de ahí sube hasta estos grados en la orilla de arriba
Y_GRADAS = 17.0
RELACION = 3.2                           # vueltas de la rueda por cada vuelta del pedal: el plato entre el piñón
RAPIDO = 1.3                             # en la pista se va más rápido que en la carretera
R_PLATO, R_PINON = 0.24, 0.24 / RELACION
LADO_CADENA = -0.085                     # del lado derecho de la bici, el que ve la cámara
DENTRO = (-15.0, 15.0)                   # lo que cubre el dibujo del piso a lo ancho (en la madera, medido sobre su curva)


def _altura(y: float) -> float:
    """La pista vista de canto: casi plana abajo y cada vez más parada hacia arriba."""
    u = max(0.0, y - SUBE_DESDE)
    return 0.5 * math.tan(math.radians(PERALTE)) / (ALTA - SUBE_DESDE) * u * u


def madera(ruta) -> None:
    """El dibujo del piso (un mosaico de `MOSAICO_PISO` de largo que se repite): listones a lo largo, sus líneas y, por
    dentro, la franja azul claro y el cemento de donde está la cámara."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 1536, 4096
    a, b = DENTRO
    uy, r = H / (b - a), random.Random(148)

    def py(y: float) -> int:
        return int(round(H - (y - a) * uy))
    im = Image.new("RGB", (W, H), (92, 98, 110))
    d = ImageDraw.Draw(im)
    for _ in range(9000):                                # el cemento de adentro, con su grano
        x, y, c = r.randrange(W), r.randrange(py(ORILLA), H), r.choice((84, 88, 97, 102))
        d.rectangle((x, y, x + 2, y + 1), fill=(c, c + 5, c + 16))
    alto, y = 14, 0                             # listones de unos 4 cm
    while y < py(ORILLA):
        x0 = x = -r.randrange(W // 3)
        while x < x0 + W:                                # los listones de una vuelta completa del mosaico
            largo = r.randrange(W // 5, W // 2)
            if x0 + W - x - largo < W // 6:              # el último cierra justo donde empieza el primero
                largo = x0 + W - x
            k = r.uniform(0.90, 1.05)
            col = tuple(int(c * k) for c in r.choice(((214, 166, 106), (208, 158, 98), (220, 174, 116), (202, 152, 96))))
            for corre in (0, W):                         # lo que pasa de la orilla sigue del otro lado: sin costura
                d.rectangle((x + corre, y, x + largo + corre, y + alto), fill=col)
                d.line((x + corre, y, x + corre, y + alto), fill=(140, 96, 54), width=2)
            for _ in range(3):                           # la veta
                vx, vy, vl = x + r.randrange(largo), y + r.randrange(2, alto - 2), r.randrange(40, 160)
                d.line((vx, vy, vx + vl, vy), fill=tuple(int(c * 0.93) for c in col), width=1)
            x += largo
        d.line((0, y, W, y), fill=(168, 122, 74), width=1)
        y += alto
    for k in range(4):                                   # cada tramo de la pista trae su junta: se ve pasar
        d.line((k * W // 4 + 30, 0, k * W // 4 + 30, py(ORILLA)), fill=(128, 88, 50), width=4)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    d = ImageDraw.Draw(im)
    d.rectangle((0, py(ORILLA), W, py(ORILLA - 1.35)), fill=(84, 176, 222))       # la franja azul claro
    d.rectangle((0, py(ORILLA - 1.35), W, py(ORILLA - 1.47)), fill=(236, 238, 240))
    for y, col in ((NEGRA, (26, 26, 32)), (ROJA, (200, 34, 40)), (AZUL, (34, 84, 186))):
        d.rectangle((0, py(y + 0.07), W, py(y - 0.07)), fill=col)
    im.save(ruta)


def fondo(im, techado: bool, piso: int, techo: int):
    """Bajo techo, donde el telón traía cielo de noche va la cubierta con sus armaduras; al aire libre se queda el cielo."""
    if not techado:
        return im
    from PIL import ImageDraw, ImageFilter
    W = im.width
    tapa = im.crop((0, 0, W, techo))
    d = ImageDraw.Draw(tapa)
    for y in range(techo):
        k = y / techo
        d.line((0, y, W, y), fill=(int(58 + 22 * k), int(70 + 26 * k), int(98 + 30 * k)))
    for base, alto, col, paso in ((techo - 250, 92, (118, 132, 162), 110), (techo - 60, 62, (132, 146, 176), 80)):      # dos armaduras a lo largo
        for yy in (base, base + alto):
            d.rectangle((0, yy - 7, W, yy + 7), fill=col)
        for n, x in enumerate(range(0, W, paso)):
            d.line((x, base + (alto if n % 2 else 0), x + paso, base + (0 if n % 2 else alto)), fill=col, width=7)
    im.paste(tapa.filter(ImageFilter.GaussianBlur(4)), (0, 0))
    return im


def pista(al_aire: bool) -> None:
    """Cambia la carretera por la pista: la madera que sube hacia el fondo, su barda de arriba y la tribuna detrás."""
    vieja, mundo, gradas = (bpy.data.objects[n] for n in ("pista", "mundo", "gradas"))
    for o in list(mundo.children):                       # los banderines de la carretera
        if o.name.startswith(("Cylinder", "Cone", "Cilindro", "Cono")):
            bpy.data.objects.remove(o, do_unlink=True)
    largo, cx = vieja.scale.x, vieja.location.x
    ys = [DENTRO[0], ORILLA, SUBE_DESDE] + [SUBE_DESDE + (ALTA - SUBE_DESDE) * k / 24 for k in range(1, 25)]
    mide = [ys[0]]
    for p, q in zip(ys, ys[1:]):
        mide.append(mide[-1] + math.hypot(q - p, _altura(q) - _altura(p)))
    a, b = DENTRO
    m = bpy.data.meshes.new("pista_peralte")
    m.from_pydata([(sx * 0.5, y, _altura(y)) for y in ys for sx in (-1, 1)], [], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(ys) - 1)])
    uv = m.uv_layers.new(name="UVMap")
    for lazo in m.loops:
        uv.data[lazo.index].uv = (lazo.vertex_index % 2, (mide[lazo.vertex_index // 2] - a) / (b - a))
    for pol in m.polygons:
        pol.use_smooth = True
    mat = vieja.data.materials[0]
    m.materials.append(mat)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.42      # barnizada
    vieja.data, vieja.scale, vieja.location = m, (largo, 1, 1), (cx, 0, 0)
    z = _altura(ALTA)
    blanco, azul = E.material("lab_barda", (0.72, 0.75, 0.8), 0.45), E.material("lab_barda_a", (0.02, 0.09, 0.34), 0.45)
    for o in (S.caja("barda", (cx, ALTA + 0.1, z + 0.85), (largo, 0.16, 1.9), blanco, 0), S.caja("barda_f", (cx, ALTA - 0.02, z + 0.25), (largo, 0.14, 0.5), azul, 0),
              S.tubo("barda_t", (cx - largo / 2, ALTA, z + 1.95), (cx + largo / 2, ALTA, z + 1.95), 0.09, azul)):
        o.parent = mundo
    juntas = []
    for k in range(int(70 / 4.0)):                       # los postes de la barda: pasan a lo lejos
        juntas.append(S.caja("barda_p", (cx - 0.0 + (k - 9) * 4.0, ALTA - 0.03, z + 0.95), (0.12, 0.16, 1.9), azul, 0))
    o = S._juntar(juntas, "barda_postes", (0, 0, 0), False)
    o["sin_choque"], o.parent = 1, mundo
    k = (Y_GRADAS + 10.0) / (gradas.location.y + 10.0)     # la tribuna, más lejos y a su tamaño de lejos
    gradas.location = (gradas.location.x, Y_GRADAS, gradas.location.z * k + z * 0.45)
    gradas.scale = (gradas.scale.x, gradas.scale.y * k, 1)


# ---------------------------------------------------------------- la bici de pista

def bici_fija(bici, ruedas) -> None:
    """Lo que hace de pista a la bici de siempre: sin palancas ni cables de freno, rueda lenticular atrás, más rayos adelante
    y el plato con su cadena a un solo piñón fijo."""
    negro, acero = E.material("lab_pista_n", (0.02, 0.021, 0.025), 0.35), E.material("lab_pista_a", (0.62, 0.64, 0.68), 0.28, 1.0)
    disco, marca = E.material("lab_pista_d", (0.035, 0.037, 0.045), 0.3), E.material("lab_pista_m", (0.95, 0.72, 0.05), 0.4)
    eje, _ = P.BICIS[bici.name]

    def cuelga(o, papa):
        o.parent, o["sin_choque"] = papa, 1
        return o
    atras, adelante = sorted(ruedas, key=lambda r: r.location.x)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.585, depth=0.07, vertices=64)
    lente = cuelga(S._pon(bpy.context.object, "lenticular", disco), atras)
    g = lente.modifiers.new("orilla", "BEVEL")
    g.width, g.segments = 0.025, 3
    for k in range(3):                                    # tres marcas: se ve cuánto gira
        a = 2 * math.pi * k / 3
        for sz in (-1, 1):
            cuelga(S.caja("marca", (0.40 * math.cos(a), 0.40 * math.sin(a), sz * 0.036), (0.26, 0.07, 0.016), marca, 0, rot=(0, 0, a)), atras)
    for k in range(14):
        a = math.pi * k / 14
        cuelga(S.tubo("rayo", (-0.6 * math.cos(a), -0.6 * math.sin(a), 0), (0.6 * math.cos(a), 0.6 * math.sin(a), 0), 0.007, acero), adelante)
    # el plato, en los ejes del pedalier (gira con los pedales)
    bpy.ops.mesh.primitive_torus_add(major_radius=R_PLATO - 0.02, minor_radius=0.022, location=(0, LADO_CADENA, 0), rotation=(math.radians(90), 0, 0), major_segments=48, minor_segments=8)
    cuelga(S._pon(bpy.context.object, "plato", acero), eje)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        cuelga(S.tubo("arana", (0, LADO_CADENA, 0), ((R_PLATO - 0.02) * math.cos(a), LADO_CADENA, (R_PLATO - 0.02) * math.sin(a)), 0.02, negro), eje)
    bpy.ops.mesh.primitive_cylinder_add(radius=R_PINON, depth=0.04, location=(0, 0, -LADO_CADENA), vertices=24)
    cuelga(S._pon(bpy.context.object, "pinon", acero), atras)
    # la cadena: rodea el plato y el piñón por sus tangentes
    c0, c1 = Vector((P.EJE_PEDALES[0], P.EJE_PEDALES[1])), Vector((atras.location.x, P.RADIO_RUEDA))
    d = c1 - c0
    rumbo, abre = math.atan2(d.y, d.x), math.acos((R_PLATO - R_PINON) / d.length)
    pts = [(c0.x + R_PLATO * math.cos(rumbo + a), LADO_CADENA, c0.y + R_PLATO * math.sin(rumbo + a))
           for a in (abre + (2 * math.pi - 2 * abre) * k / 28 for k in range(29))]
    pts += [(c1.x + R_PINON * math.cos(rumbo + a), LADO_CADENA, c1.y + R_PINON * math.sin(rumbo + a))
            for a in (-abre + 2 * abre * k / 12 for k in range(13))]
    cuelga(M._cuerda(pts, 0.017, negro, cerrada=True), bici)


def manubrio(bici) -> None:
    """El manubrio de pista: los cuernos curvos con su cinta y nada más. Sin palancas de freno."""
    negro = E.material("lab_cinta_m", (0.02, 0.02, 0.022), 0.7)
    x, z = P.MANUBRIO
    for sy in (-1, 1):
        cuerno = [(x, sy * 0.44, z)] + [(x + 0.12 + 0.16 * math.sin(a), sy * 0.48, z - 0.16 + 0.16 * math.cos(a)) for a in (math.pi * k / 12 for k in range(13))] \
            + [(x - 0.02, sy * 0.48, z - 0.32)]
        for o in (M._cuerda(cuerno, 0.036, negro), S.tubo("puno", (x, sy * 0.28, z), (x, sy * 0.485, z), 0.05, negro)):
            o["sin_choque"] = 1
            o.parent = bici


# ---------------------------------------------------------------- las tomas

def ritmo(plan: dict) -> tuple[float, float]:
    """Cuando la voz cuenta cómo se frena, la escena acaba a menos de la mitad de la velocidad (y las piernas también)."""
    return (1.15 * RAPIDO, 0.42 * RAPIDO) if plan.get("aparato") == "piernas" else (RAPIDO, RAPIDO)


def tomas(toma, plan: dict, quien: tuple, frames: int, fps: int, abierta, cara) -> tuple[list, int | None]:
    """(tomas, primer cuadro de la segunda) según lo que dice la voz. `toma` es ciclismo_lab3d._toma; `abierta` y `cara`, las
    de siempre: arman la toma entre dos cuadros."""
    x, y = quien
    que, n = plan.get("aparato"), frames
    if n < 3.2 * fps:
        return [abierta(1, n)], None
    if que == "sin_frenos":                               # de quién se habla y, de cerca, el manubrio sin palancas
        c = int(0.50 * n)
        return [abierta(1, c), toma(Vector((x + 0.80, y, 1.86)), 0.98, 0.74, 3.1, 2.7, 2.3, 2.15, c + 1, n, 34)], c + 1
    if que == "pedales":                                  # la cadena une la rueda con los pedales; luego, quién pedalea
        c = int(0.62 * n)
        return [toma(Vector((x - 0.50, y, 1.06)), -0.10, 0.16, 3.3, 3.0, 1.2, 1.1, 1, c, 34), cara(c + 1, n)], c + 1
    if que == "piernas":                                  # la cara del esfuerzo y las piernas que aguantan
        c = int(0.40 * n)
        return [cara(1, c), toma(Vector((x - 0.25, y, 1.35)), 0.55, 0.35, 5.2, 4.7, 1.5, 1.35, c + 1, n, 34)], c + 1
    c = int(0.52 * n)
    return [abierta(1, c), cara(c + 1, n)], c + 1
