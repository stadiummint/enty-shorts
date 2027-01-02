"""El tenis del laboratorio 3D (ver sports/lab3d.py): la cancha a escala con su red, la raqueta con sus cuerdas, la pelota
a su tamaño, quien la bota en la raqueta y el peloteo de voleas.

Crítica del 25 dic (guiones 059 y 080): en un Short de tenis nadie le pegaba a la pelota, las raquetas no se veían y la pelota
era del tamaño de la cabeza. Lista del 28 dic (guion 119): la cancha era una cruz de líneas sin red, la red llevaba una banda
del doble de ancho, y en el peloteo el golpe no se veía y la pelota iba y venía por la misma curva.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

import sports.personaje3d as P
from sports import futbol_lab3d as F
from sports import lab3d
from sports import manos_lab3d
from sports import modelos_lab3d as M
from sports import sets_lab3d as S
from sports import tiempos as T

E = None                              # el módulo escena3d que corre (lo pone escena_lab3d.escena)
LARGO = 0.66                          # de la raqueta, en partes de la escala del personaje (68.5 cm contra 1.80 m)
MANGO = 0.07                          # del extremo del mango a donde la agarra la mano
RADIO = 0.034                         # la pelota (6.7 cm de verdad serían 0.019; un poco más, para que se vea en el teléfono)

# ---------------------------------------------------------------- la cancha, a escala

METRO = 2.2                                           # unidades por metro: quien mide 1.80 queda de 4 unidades, como los personajes
MEDIA, SAQUE = 11.885 * METRO, 6.40 * METRO           # de la red a la línea de fondo y a la de saque
SENCILLOS, DOBLES = 4.115 * METRO, 5.485 * METRO      # del centro a la línea de sencillos y a la de dobles
POSTE = DOBLES + 0.914 * METRO                        # los postes van fuera de la línea de dobles
ALTO_RED, ALTO_POSTE = 0.914 * METRO, 1.07 * METRO    # la red cuelga: 91.4 cm al centro y 1.07 m en los postes
BANDA = 0.06 * METRO                                  # la banda blanca de arriba (entre 5 y 6.35 cm: menos del 7% del alto)
PISO_ANCHO, PISO_LARGO = 46.0, 84.0                   # el piso con sus salidas (en Roland Garros, también de arcilla)
FONDO = 6.5                                           # de la línea de fondo al muro
PX = 40                                               # pixeles por unidad en la textura del piso
RED_Y = [T.Y_RED_TENIS]                               # dónde cruza la red en esta escena (lo fija `sitio`)
FONDO_PREGUNTA = 4.4                                  # en la pregunta, cuánto queda la línea de fondo detrás de quien habla
COLORES = {"arcilla": ((203, 104, 58), (186, 92, 52)), "pasto": ((66, 140, 62), (48, 112, 50)), "dura": ((44, 96, 172), (40, 122, 92))}


def sitio(plan: dict) -> float:
    """Dónde cruza la red en la escena. En el peloteo los dos juegan pegados a ella (voleas); en las demás quien habla está
    cerca de su línea de fondo y la red queda lejos y chica: de cerca, su banda blanca lo cortaba por la cintura."""
    juegan = plan.get("lugar") == "tenis" and plan.get("accion") in lab3d.JUGADA
    RED_Y[0] = T.Y_RED_TENIS if juegan else MEDIA - (FONDO_PREGUNTA if plan.get("lugar") == "pregunta" else 3.4)
    return RED_Y[0]


def pintar_cancha(destino: Path, superficie: str | None) -> Path:
    """El piso visto desde arriba, con la red al centro de la imagen: las líneas de verdad y a su medida (fondo, bandas de
    sencillos y de dobles, saque y la del centro, que termina en T en las dos líneas de saque). No lleva la red pintada: va
    en 3D. La arcilla trae el barrido de la lona, zonas gastadas junto a las líneas de fondo y marcas de pelota."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    cancha, alrededor = COLORES.get(superficie or "dura", COLORES["dura"])
    SUPERFICIE[0] = superficie if superficie in COLORES else "dura"
    w, h = int(PISO_ANCHO * PX), int(PISO_LARGO * PX)
    rnd = np.random.default_rng(11)

    def ruido(celda: int, fuerza: float):
        chico = rnd.normal(0.0, 1.0, (h // celda + 2, w // celda + 2)).astype("float32")
        im = Image.fromarray(chico).resize((w, h), Image.BICUBIC)
        return np.asarray(im) * fuerza

    def px(x: float, y: float) -> tuple:
        return (w / 2 + x * PX, h / 2 - y * PX)
    base = Image.new("RGB", (w, h), alrededor)
    d = ImageDraw.Draw(base)
    d.rectangle((*px(-DOBLES, MEDIA), *px(DOBLES, -MEDIA)), fill=cancha)
    a = np.asarray(base).astype("float32")
    tono = 1.0 + ruido(90, 0.028) + ruido(14, 0.02) + ruido(3, 0.012)
    if superficie == "arcilla":
        ys = (np.arange(h, dtype="float32")[:, None] - h / 2) / PX
        xs = (np.arange(w, dtype="float32")[None, :] - w / 2) / PX
        tono = tono + 0.022 * np.sin(xs * 5.2 + 0.35 * np.sin(ys * 0.9))          # el barrido de la lona, a lo largo
        for lado in (-1, 1):                                                      # donde más se pisa: detrás de cada línea de fondo
            gasta = np.exp(-((ys - lado * (MEDIA + 0.6)) / 2.6) ** 2) * np.exp(-(xs / 7.5) ** 2)
            tono = tono + 0.07 * gasta * (0.6 + 0.4 * np.clip(ruido(22, 1.0), -1, 1))
    elif superficie == "pasto":
        ys = (np.arange(h, dtype="float32")[:, None] - h / 2) / PX
        tono = tono + 0.035 * np.sign(np.sin(ys * math.pi / (0.9 * METRO)))       # las franjas del corte
    a = (a * tono[..., None]).clip(0, 255)
    capa = Image.fromarray(a.astype("uint8"))
    d = ImageDraw.Draw(capa, "RGBA")
    r = random.Random(7)
    if superficie == "arcilla":                       # marcas de pelota (claras) y resbalones (oscuros, alargados)
        for _ in range(150):
            x, y = r.uniform(-DOBLES, DOBLES), r.uniform(-MEDIA - 1.5, MEDIA + 1.5)
            q = r.uniform(0.05, 0.1) * PX
            cx, cy = px(x, y)
            d.ellipse((cx - q, cy - q * 1.5, cx + q, cy + q * 1.5), fill=(232, 150, 104, r.randint(45, 95)))
        for _ in range(46):
            lado = r.choice((-1, 1))
            x, y = r.uniform(-SENCILLOS, SENCILLOS), lado * (MEDIA + r.uniform(-2.2, 1.6))
            cx, cy = px(x, y)
            largo, giro = r.uniform(0.5, 1.4) * PX, r.uniform(-0.5, 0.5)
            d.line((cx - largo * math.cos(giro), cy - largo * math.sin(giro), cx + largo * math.cos(giro), cy + largo * math.sin(giro)),
                   fill=(132, 60, 34, r.randint(40, 80)), width=max(2, int(0.07 * PX)))
    blanco = (240, 238, 230, 255)
    fina, gruesa = max(3, round(0.05 * METRO * PX)), max(5, round(0.1 * METRO * PX))

    def linea(x0, y0, x1, y1, ancho):
        (a0, b0), (a1, b1) = px(x0, y0), px(x1, y1)
        m = ancho / 2
        d.rectangle((min(a0, a1) - m, min(b0, b1) - m, max(a0, a1) + m, max(b0, b1) + m), fill=blanco)
    for lado in (-1, 1):
        linea(-DOBLES, lado * MEDIA, DOBLES, lado * MEDIA, gruesa)                # fondo
        linea(lado * DOBLES, -MEDIA, lado * DOBLES, MEDIA, fina)                  # dobles
        linea(lado * SENCILLOS, -MEDIA, lado * SENCILLOS, MEDIA, fina)            # sencillos
        linea(-SENCILLOS, lado * SAQUE, SENCILLOS, lado * SAQUE, fina)            # saque
        linea(0, lado * MEDIA, 0, lado * (MEDIA - 0.1 * METRO), fina)             # la marca del centro
    linea(0, -SAQUE, 0, SAQUE, fina)                                              # la del centro: de una T a la otra
    out = capa.convert("RGB")
    if superficie == "arcilla":                       # polvo de ladrillo sobre las líneas: no quedan de un blanco de pintura
        polvo = (np.clip(ruido(5, 0.5) + 0.25, 0, 1) * 70).astype("uint8")
        out.paste(cancha, (0, 0), Image.fromarray(polvo))
    out.filter(ImageFilter.GaussianBlur(0.7)).save(destino)
    return destino


def _piso():
    return next((o for o in bpy.data.objects if o.type == "MESH" and any(m and m.name.startswith("cancha") for m in o.data.materials)), None)


def _telon():
    return next((o for o in bpy.data.objects if o.type == "MESH" and any(m and m.name.startswith("tribuna") for m in o.data.materials)), None)


def y_muro() -> float:
    """Dónde queda el muro del fondo (el telón de la tribuna) en la cancha a escala."""
    return RED_Y[0] + MEDIA + FONDO


def montar(de_dia: bool = True) -> None:
    """La cancha de la escena: el piso a su medida con la red donde toca, el telón y la pared detrás de la línea de fondo
    del otro lado (antes estaban a media cancha: la línea del centro llegaba hasta el muro) y la red con sus postes y la
    silla del juez."""
    red = RED_Y[0]
    piso = _piso()
    if piso is not None:
        piso.scale, piso.location = (PISO_ANCHO, PISO_LARGO, 1), (0.0, red, 0.0)
    telon = _telon()
    if telon is not None:                             # la tribuna, detrás de la línea de fondo del otro lado
        _lejos(telon, LUZ_LEJOS_DE_DIA if de_dia else LUZ_LEJOS)
        _cielo(telon)
    for o in bpy.data.objects:                        # la pared invisible que detiene lo que rueda
        if o.type == "MESH" and o.hide_render and abs(o.location.y - 9.0) < 0.01 and abs(o.scale.x - 60.0) < 0.01:
            o.location.y = y_muro() + 0.4
    muros(red)
    poner_red(red)
    if de_dia:
        _sombra_red(red)
    silla_juez(red)


def _translucido(nombre: str, color, alfa: float):
    mat = bpy.data.materials.get(nombre)
    if mat is None:
        mat = bpy.data.materials.new(nombre)
        mat.use_nodes = True
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*color, 1)
        b.inputs["Alpha"].default_value = alfa
        b.inputs["Roughness"].default_value = 1.0
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        else:
            mat.blend_method = "BLEND"
    return mat


def _sombra_red(red: float) -> None:
    """La sombra de la red en la cancha. La malla es de hilos y casi no la proyectaba: la red parecía flotar."""
    a, b = (math.radians(g) for g in lab3d.SOL)
    rayo = Vector((-math.cos(a) * math.sin(b), math.sin(a), -math.cos(a) * math.cos(b)))          # hacia dónde va la luz
    corre = Vector((rayo.x, rayo.y, 0.0)) * (ALTO_RED / -rayo.z)
    malla = bpy.data.meshes.new("sombra_red")
    malla.from_pydata([(-POSTE, red, 0.014), (POSTE, red, 0.014), (POSTE + corre.x, red + corre.y, 0.014), (-POSTE + corre.x, red + corre.y, 0.014)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new("sombra_red", malla)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(_translucido("lab_sombra_red", (0.10, 0.03, 0.02), 0.2))
    o.visible_shadow = False
    o["sin_choque"] = 1


ALTO_MURO = 2.0 * METRO               # el muro oscuro del fondo: contra él se ve la pelota (y contra el público, no)
MUROS = {"arcilla": (0.012, 0.085, 0.05), "pasto": (0.01, 0.07, 0.035), "dura": (0.015, 0.05, 0.16)}
SUPERFICIE = ["dura"]                 # la de la cancha de esta escena (la fija `pintar_cancha`)


def muros(red: float) -> None:
    """El muro del fondo y los de los lados, del verde oscuro de Roland Garros (azul en cancha dura). Sin letreros ni marcas."""
    mat = E.material("lab_muro_tenis", MUROS[SUPERFICIE[0]], 0.8)
    remate = E.material("lab_muro_remate", tuple(min(1.0, c * 2.4 + 0.02) for c in MUROS[SUPERFICIE[0]]), 0.7)
    medio, y0, y1 = PISO_ANCHO / 2 - 0.4, red - PISO_LARGO / 2, y_muro()
    piezas = [S.caja("muro_fondo", (0, y1 - 0.2, ALTO_MURO / 2), (PISO_ANCHO + 2, 0.3, ALTO_MURO), mat, 0.0),
              S.caja("muro_fondo_remate", (0, y1 - 0.2, ALTO_MURO + 0.06), (PISO_ANCHO + 2, 0.36, 0.12), remate, 0.0)]
    for sx in (-1, 1):
        piezas.append(S.caja("muro_lado", (sx * medio, (y0 + y1) / 2, ALTO_MURO / 2), (0.3, y1 - y0, ALTO_MURO), mat, 0.0))
        piezas.append(S.caja("muro_lado_remate", (sx * medio, (y0 + y1) / 2, ALTO_MURO + 0.06), (0.36, y1 - y0, 0.12), remate, 0.0))
    for o in piezas:
        o["sin_choque"] = 1


def lineas() -> list:
    """Las líneas largas de la cancha que pueden pasar por quien habla: (punta, punta, nombre, clase). La banda de la red y
    el remate del muro cruzan de lado a lado; la raya del centro y la correa de la red se alejan de la cámara."""
    y, red = y_muro() - 0.2, RED_Y[0]
    return [(Vector((-POSTE, red, ALTO_POSTE)), Vector((POSTE, red, ALTO_POSTE)), "la banda de la red", "cruza"),
            (Vector((-PISO_ANCHO / 2, y, ALTO_MURO)), Vector((PISO_ANCHO / 2, y, ALTO_MURO)), "el remate del muro", "cruza"),
            (Vector((0, red - SAQUE, 0)), Vector((0, red + SAQUE, 0)), "la raya del centro", "eje"),
            (Vector((0, red, 0)), Vector((0, red, ALTO_RED)), "la correa de la red", "eje")]


TECHO = 21.0                          # hasta dónde sube la tribuna del fondo (unos 9.5 m): por arriba de la cabeza de quien
#                                       habla y por abajo del número; antes su techo le pasaba justo detrás de la cabeza
BRUMA = 0.4                           # cuánto se va lo lejano hacia el azul del aire: el público acompaña, no compite
LUZ_LEJOS = 0.6                       # de noche (el telón brilla solo: con todo su brillo salía quemado)
LUZ_LEJOS_DE_DIA = 0.94               # de día el brillo del telón ya va medido (escena_lab3d.LUZ_TELON_DE_DIA): con 0.6 la
#                                       tribuna del fondo quedaba en penumbra a pleno sol
AZUL_LEJOS = (92, 126, 180)           # frío al fondo y cálido adelante: la gente de la cancha y el número dorado resaltan
ANCHO_TELON = 4400                    # del dibujo, lo que hace falta ya de lejos (el telón llega 4 veces más ancho)


def _lejos(telon, luz: float = LUZ_LEJOS) -> None:
    """El telón, ya como la tribuna del otro lado de la cancha: a escala (su público queda del tamaño de la gente de la
    cancha y sube hasta `TECHO`), con la bruma de lo lejano para que no compita con quien habla, y con las tribunas de los
    lados, que antes no existían (a los lados de la cancha se veía el vacío)."""
    import numpy as np
    from PIL import Image, ImageFilter
    mat = telon.data.materials[0]
    nodo = next((n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None) if mat.node_tree else None
    k = 3.4
    if nodo is not None:
        ruta = Path(bpy.path.abspath(nodo.image.filepath))
        im = Image.open(ruta).convert("RGB")
        w, h = im.size
        if w > ANCHO_TELON:
            im = im.crop(((w - ANCHO_TELON) // 2, 0, (w + ANCHO_TELON) // 2, h))
            telon.scale.x *= ANCHO_TELON / w
            w = ANCHO_TELON
        tira = np.asarray(im.resize((220, h)), dtype=np.int16)
        cielo = (tira[..., 2] > tira[..., 0] + 20) | (tira.min(axis=2) > 222)            # azul, o nube
        llenas = np.where((~cielo).mean(axis=1) > 0.5)[0]
        techo = int(llenas[0]) if len(llenas) else h // 2                                # la primera fila de tribuna
        piso = telon.location.z - telon.scale.y / 2                                      # la altura de la última fila del dibujo
        alto = piso + (h - techo) * telon.scale.y / h
        k = TECHO / max(2.0, alto)
        cielo_bajo = np.median(tira[max(0, techo - 60)], axis=0)
        color = tuple(int(a * 0.35 + b * 0.65) for a, b in zip(cielo_bajo, AZUL_LEJOS))
        lejos = Image.blend(im.filter(ImageFilter.GaussianBlur(2.2)), Image.new("RGB", im.size, color), BRUMA)
        lejos = lejos.point(lambda v: int(v * luz))
        desde = Image.new("L", (1, h))
        desde.putdata([255 if y >= techo else 0 for y in range(h)])
        im = Image.composite(lejos, im, desde.resize((w, h)))
        destino = ruta.with_name(ruta.stem + "_lejos.png")
        im.save(destino, compress_level=1)
        nodo.image = bpy.data.images.load(str(destino))
    telon.location.y, telon.location.z = y_muro(), telon.location.z * k
    telon.scale = (telon.scale.x * k, telon.scale.y * k, 1)
    telon.visible_shadow = False
    abajo = telon.location.z - telon.scale.y / 2
    v1 = (TECHO + 0.3 - abajo) / telon.scale.y        # del dibujo, solo la tribuna: el cielo de los lados es el del fondo
    largo = PISO_LARGO + 8.0
    for sx in (-1, 1):                                # las tribunas de los lados, con el mismo dibujo
        bpy.ops.mesh.primitive_plane_add(size=1, location=(sx * (PISO_ANCHO / 2 + 0.3), RED_Y[0], (TECHO + 0.3 + abajo) / 2),
                                         rotation=(math.radians(90), 0, -sx * math.radians(90)))
        lado = bpy.context.object
        lado.name, lado.scale = "tribuna_lado", (largo, TECHO + 0.3 - abajo, 1)
        otro = mat.copy()
        otro.name = "gradas_lado"                     # `iluminar` lo trata como al telón (brilla solo, sin luces)
        lado.data.materials.append(otro)
        ancho = largo / telon.scale.x
        for lazo in lado.data.uv_layers.active.data:
            lazo.uv = (0.5 + (lazo.uv[0] - 0.5) * ancho, lazo.uv[1] * v1)
        lado.visible_shadow = False
        lado["sin_choque"] = 1


def _cielo(telon) -> None:
    """Más cielo arriba del telón, del mismo azul de su última fila: de lejos, la cámara alcanzaba a ver dónde termina. Lo
    usa también el estadio (escena_lab3d.escena): una toma desde abajo veía el vacío encima del cielo pintado."""
    if telon is None or telon.hide_render or bpy.data.objects.get("cielo_lab") is not None:
        return
    arriba = telon.location.z + telon.scale.y / 2
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, telon.location.y + 0.3, arriba + 80 - 0.5), rotation=(math.radians(90), 0, 0))
    o = bpy.context.object
    o.name, o.scale, o.visible_shadow = "cielo_lab", (900, 160, 1), False
    mat = telon.data.materials[0].copy()
    mat.name = "gradas_cielo"                         # `iluminar` lo trata igual que al telón (brilla solo, sin luces)
    o.data.materials.append(mat)
    for lazo in o.data.uv_layers.active.data:         # toda la hoja toma el color de arriba del dibujo
        lazo.uv = (0.5, 0.998)
    o["sin_choque"] = 1


def altura_red(x: float) -> float:
    """El borde de arriba de la red en `x`: cuelga de los postes y la correa del centro la baja a 91.4 cm."""
    return ALTO_RED + (ALTO_POSTE - ALTO_RED) * min(1.0, abs(x) / POSTE) ** 1.6


def poner_red(y: float) -> None:
    """La red de verdad: malla oscura que cuelga (más baja al centro), banda blanca solo arriba y de su ancho, la correa
    angosta del centro, el cable y un poste a cada lado, fuera de la línea de dobles. Si la escena ya tenía la red de
    siempre (escena3d.red_tenis, de banda doble y sin caída), no se arma otra."""
    if bpy.data.objects.get("red_lab"):
        return
    n = 96
    hilo = E.material("lab_red_hilo", (0.02, 0.025, 0.03), 0.85)
    blanco = E.material("lab_red_banda", (0.93, 0.93, 0.9), 0.7)
    verts, caras = [], []
    filas = 13
    for i in range(n + 1):
        x = -POSTE + 2 * POSTE * i / n
        tope = altura_red(x) - BANDA
        for j in range(filas + 1):
            verts.append((x, 0.0, 0.03 + (tope - 0.03) * j / filas))
    for i in range(n):
        for j in range(filas):
            a = i * (filas + 1) + j
            caras.append((a, a + filas + 1, a + filas + 2, a + 1))
    m = bpy.data.meshes.new("red_lab")
    m.from_pydata(verts, [], caras)
    red = bpy.data.objects.new("red_lab", m)
    bpy.context.collection.objects.link(red)
    red.location = (0, y, 0)
    m.materials.append(hilo)
    w = red.modifiers.new("red", "WIREFRAME")
    w.thickness = 0.03                     # con 0.02 los hilos se perdían contra el muro verde (89)
    red["sin_choque"] = 1
    # la banda: una cinta que sigue la caída, doblada sobre el cable
    verts, caras = [], []
    for i in range(n + 1):
        x = -POSTE + 2 * POSTE * i / n
        z = altura_red(x)
        verts += [(x, -0.022, z - BANDA), (x, -0.022, z), (x, 0.022, z), (x, 0.022, z - BANDA)]
    for i in range(n):
        a = 4 * i
        caras += [(a, a + 4, a + 5, a + 1), (a + 1, a + 5, a + 6, a + 2), (a + 2, a + 6, a + 7, a + 3)]
    m = bpy.data.meshes.new("red_banda")
    m.from_pydata(verts, [], caras)
    banda = bpy.data.objects.new("red_banda", m)
    bpy.context.collection.objects.link(banda)
    banda.location = (0, y, 0)
    m.materials.append(blanco)
    banda["sin_choque"] = 1
    correa = S.caja("red_correa", (0, y, (ALTO_RED - BANDA) / 2), (0.05 * METRO, 0.03, ALTO_RED - BANDA), blanco, 0.0)
    correa["sin_choque"] = 1
    poste = E.material("lab_red_poste", (0.07, 0.16, 0.12), 0.45)
    for sx in (-1, 1):
        q = S.tubo("red_poste", (sx * POSTE, y, 0), (sx * POSTE, y, ALTO_POSTE + 0.04), 0.085, poste)
        q["sin_choque"] = 1
        t = S.tubo("red_tapa", (sx * POSTE, y, ALTO_POSTE + 0.04), (sx * POSTE, y, ALTO_POSTE + 0.1), 0.1, poste)
        t["sin_choque"] = 1


def silla_juez(y: float) -> None:
    """La silla alta del juez, junto al poste (del lado que la cámara ve menos): escalera, asiento y respaldo."""
    x = -(POSTE + 1.5)
    verde, madera = E.material("lab_silla_juez", (0.06, 0.2, 0.14), 0.5), E.material("lab_silla_madera", (0.5, 0.33, 0.18), 0.6)
    alto = 1.85 * METRO
    piezas = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            piezas.append(S.tubo("silla_pata", (x + sx * 0.75, y + sy * 0.7, 0), (x + sx * 0.5, y + sy * 0.45, alto), 0.05, verde))
    for k in range(1, 5):
        z = alto * k / 5
        ancho = 0.75 - 0.25 * k / 5
        piezas.append(S.tubo("silla_peldano", (x - ancho, y - 0.7 + 0.25 * k / 5, z), (x + ancho, y - 0.7 + 0.25 * k / 5, z), 0.035, verde))
    piezas.append(S.caja("silla_asiento", (x, y, alto), (1.15, 1.05, 0.1), madera, 0.03))
    piezas.append(S.caja("silla_respaldo", (x, y + 0.5, alto + 0.6), (1.15, 0.1, 1.1), verde, 0.03))
    for sx in (-1, 1):
        piezas.append(S.caja("silla_brazo", (x + sx * 0.55, y, alto + 0.42), (0.08, 0.95, 0.08), verde, 0.02))
    # una sola pieza que sale entera o no sale: la orilla del cuadro la partía cuando la jugadora señala el número (el
    # mismo error que la lista del 28 dic anotó con el frasco del taller, 239). Como puede faltar, no obliga a cambiar de
    # toma: se quita de la toma que la parte (escena_lab3d.quitar_lo_que_no_cabe)
    silla = S._juntar(piezas, "silla_juez", (0, 0, 0), suave=False)
    silla["sin_choque"], silla["se_quita"] = 1, 1


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def raqueta(largo: float, pos=(0, 0, 0), centrada: bool = True):
    """Raqueta de frente a la cámara: aro ovalado, cuerdas tejidas, corazón abierto y mango con cinta. El mango va en -z.
    `centrada`: el origen en medio (para enseñarla); si no, donde la agarra la mano."""
    h = largo
    marco, vivo = E.material("lab_raq", (0.62, 0.012, 0.02), 0.22), E.material("lab_raq_b", (0.93, 0.93, 0.94), 0.3)
    hilo, cinta = E.material("lab_cuerda", (0.93, 0.92, 0.84), 0.45), E.material("lab_grip_t", (0.025, 0.025, 0.03), 0.75)
    a, b, zc = 0.178 * h, 0.235 * h, 0.255 * h                     # medio ancho, medio alto y centro del aro
    o = [Vector((a * math.sin(t), 0, zc + b * math.cos(t))) for t in (2 * math.pi * k / 72 for k in range(72))]
    partes = [M._cuerda(o, 0.0165 * h, marco, cerrada=True)]
    # un vivo blanco por dentro del aro, y el puente que cierra el corazón
    partes.append(M._cuerda([Vector((p.x * 0.925, 0, zc + (p.z - zc) * 0.94)) for p in o], 0.007 * h, vivo, cerrada=True))
    for sx in (-1, 1):
        partes.append(M._cuerda([(sx * 0.125 * h, 0, zc - 0.17 * h), (sx * 0.075 * h, 0, -0.03 * h), (sx * 0.028 * h, 0, -0.11 * h), (sx * 0.012 * h, 0, -0.17 * h)],
                                0.0155 * h, marco))
    r = 0.0027 * h
    for k in range(-8, 9):                                          # de arriba a abajo
        x = k * 0.0195 * h
        dz = 0.93 * b * math.sqrt(max(0.0, 1 - (x / (0.93 * a)) ** 2))
        if dz > 0.02 * h:
            partes.append(M._cuerda([(x, 0.0016 * h * (-1) ** j, zc - dz + 2 * dz * j / 20) for j in range(21)], r, hilo))
    for k in range(-10, 11):                                        # de lado a lado
        z = k * 0.0212 * h
        dx = 0.93 * a * math.sqrt(max(0.0, 1 - (z / (0.93 * b)) ** 2))
        if dx > 0.02 * h:
            partes.append(M._cuerda([(-dx + 2 * dx * j / 16, -0.0016 * h * (-1) ** (j + k), zc + z) for j in range(17)], r, hilo))
    partes.append(S.tubo("cuello", (0, 0, -0.15 * h), (0, 0, -0.27 * h), 0.021 * h, marco))
    partes.append(S.tubo("grip", (0, 0, -0.25 * h), (0, 0, -0.5 * h), 0.0235 * h, cinta))
    partes.append(M._cuerda([(0.0238 * h * math.cos(2.2 * k), 0.0238 * h * math.sin(2.2 * k), (-0.255 - 0.235 * k / 48) * h) for k in range(49)],
                            0.0022 * h, E.material("lab_grip_l", (0.12, 0.12, 0.13), 0.7)))
    partes.append(S.tubo("tapa_g", (0, 0, -0.485 * h), (0, 0, -0.505 * h), 0.029 * h, cinta))
    q = S._juntar(partes, "raqueta", (0, 0, 0))
    if not centrada:
        q.data.transform(Matrix.Translation((0, 0, (0.5 - MANGO / LARGO) * h)))
    q.location = pos
    q["sin_choque"] = 1
    _sombra_del_aro(q, a, b, zc + (0.0 if centrada else (0.5 - MANGO / LARGO) * h))
    return q


def _sombra_del_aro(q, a: float, b: float, zc: float) -> None:
    """La sombra de la raqueta en el piso. El aro y las cuerdas son tan delgados que su sombra se perdía al limpiar el grano
    del render y la raqueta parecía flotar junto a la arcilla (lista del 28 dic, 235). Un óvalo del tamaño del encordado que
    la cámara no ve y que deja pasar un poco más de la mitad de la luz: en el piso queda la sombra tenue de las cuerdas."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=1.0, segments=28)
    me = bpy.data.meshes.new("sombra_aro")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("sombra_aro", me)
    bpy.context.collection.objects.link(o)
    mat = bpy.data.materials.get("lab_sombra_aro")
    if mat is None:
        mat = bpy.data.materials.new("lab_sombra_aro")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        sale, mezcla, claro, oscuro = (nt.nodes.new(f"ShaderNode{n}") for n in ("OutputMaterial", "MixShader", "BsdfTransparent", "BsdfDiffuse"))
        mezcla.inputs[0].default_value = 0.42
        oscuro.inputs["Color"].default_value = (0, 0, 0, 1)
        nt.links.new(claro.outputs[0], mezcla.inputs[1])
        nt.links.new(oscuro.outputs[0], mezcla.inputs[2])
        nt.links.new(mezcla.outputs[0], sale.inputs["Surface"])
    me.materials.append(mat)
    o.rotation_euler, o.scale, o.location = (math.radians(90), 0, 0), (0.95 * a, 0.95 * b, 1), (0, 0, zc)
    o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    o["sin_choque"] = 1
    o.parent = q


ARO = 0.755 - MANGO / LARGO                 # de la mano al centro de las cuerdas, en partes del largo


def pelota(r: float, pos=(0, 0, 0)):
    o, _ = E.balon("tenis", pos, r, nombre="pelota_tenis")
    o["sin_choque"] = 1
    o.rotation_mode = "XYZ"
    return o


MEDIA_COSTURA = 0.06                  # medio ancho de la costura, en radianes sobre la pelota (la de verdad mide unos 3.5 mm)


def _dibujo_de_fieltro(destino: Path) -> Path:
    """El dibujo de la pelota con la costura a su ancho de verdad y pareja por todos lados: la de escena3d es una raya de
    22 px sobre el dibujo desenrollado, que hacia los polos se adelgaza hasta casi perderse."""
    import numpy as np
    from PIL import Image
    ancho, alto = 1024, 512
    lon = (np.arange(ancho) + 0.5) / ancho * 2 * np.pi - np.pi           # la misma proyección que escena3d._texturas
    lat = (0.5 - (np.arange(alto) + 0.5) / alto) * np.pi
    t = np.linspace(0, 2 * np.pi, 240, endpoint=False)
    costura = np.stack([0.8 * np.cos(t), 0.8 * np.sin(t), 0.6 * np.sin(2 * t)], 1)
    costura = (costura / np.linalg.norm(costura, axis=1)[:, None]).astype("float32")
    im = np.zeros((alto, ancho, 3), "float32")
    for y0 in range(0, alto, 64):                                         # por franjas: de una vez son 500 MB
        la = lat[y0:y0 + 64, None]
        p = np.stack([np.cos(la) * np.cos(lon)[None, :], np.cos(la) * np.sin(lon)[None, :], np.sin(la) * np.ones(ancho)[None, :]], -1)
        lejos = np.arccos(np.clip((p.reshape(-1, 3).astype("float32") @ costura.T).max(1), -1, 1)).reshape(la.shape[0], ancho)
        blanco = np.clip((MEDIA_COSTURA - lejos) / 0.012, 0, 1)[..., None]
        orilla = np.exp(-((lejos - MEDIA_COSTURA - 0.012) / 0.016) ** 2)[..., None]     # el fieltro se hunde junto a la costura
        im[y0:y0 + 64] = np.array((205, 230, 40), "float32") * (1 - 0.2 * orilla) * (1 - blanco) + np.array((246, 246, 238), "float32") * blanco
    destino.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(im.astype("uint8")).save(destino)
    return destino


def fieltro(carpeta: Path) -> None:
    """Las pelotas de tenis de la escena, de fieltro y con la costura que se distingue: tenían acabado de plástico y la
    costura blanca apenas se veía (lista del 28 dic, 40 y 45). El color y la forma los pone escena3d.balon; el dibujo
    nuevo se guarda en `carpeta`."""
    ruta = carpeta / "tenis_lab.png"
    for m in bpy.data.materials:
        if not m.name.startswith("m_tenis") or not m.node_tree or m.get("fieltro"):
            continue
        tex = next((n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"), None)
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if tex is None or b is None:
            continue
        tex.image = bpy.data.images.load(str(ruta if ruta.exists() else _dibujo_de_fieltro(ruta)), check_existing=True)
        b.inputs["Roughness"].default_value = 0.9
        brillo = b.inputs.get("Specular IOR Level") or b.inputs.get("Specular")
        if brillo is not None:
            brillo.default_value = 0.15
        if not b.inputs["Normal"].is_linked:               # el pelo del fieltro: un grano fino en relieve
            nodos, une = m.node_tree.nodes, m.node_tree.links.new
            grano, relieve = nodos.new("ShaderNodeTexNoise"), nodos.new("ShaderNodeBump")
            grano.inputs["Scale"].default_value, grano.inputs["Detail"].default_value = 70.0, 3.0
            relieve.inputs["Strength"].default_value, relieve.inputs["Distance"].default_value = 0.6, 0.02
            une(grano.outputs[0], relieve.inputs["Height"])
            une(relieve.outputs["Normal"], b.inputs["Normal"])
        m["fieltro"] = 1


def pelusa(o, r: float, cuantos: int = 900) -> None:
    """Los pelitos del fieltro, para la pelota vista de cerca."""
    rnd = random.Random(4)
    m = bpy.data.meshes.new("pelusa")
    verts, caras = [], []
    for _ in range(cuantos):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        lado = d.orthogonal().normalized()
        lado = (Matrix.Rotation(rnd.uniform(0, 6.28), 3, d) @ lado)
        base, punta = d * r * 0.99, d * r * rnd.uniform(1.03, 1.075) + lado * r * rnd.uniform(0.01, 0.05)
        w = d.cross(lado) * r * 0.006
        n = len(verts)
        verts += [tuple(base - w), tuple(base + w), tuple(punta)]
        caras.append((n, n + 1, n + 2))
    m.from_pydata(verts, [], caras)
    m.materials.append(E.material("lab_pelusa", (0.7, 0.85, 0.12), 0.9))
    q = bpy.data.objects.new("pelusa", m)
    bpy.context.collection.objects.link(q)
    q["sin_choque"] = 1
    q.parent = o


# ---------------------------------------------------------------- la raqueta en la mano

def llevar(q, ruta: dict) -> None:
    previo = None
    q.rotation_mode = "QUATERNION"
    for f, (c, g) in ruta.items():
        r = g.to_quaternion()
        if previo is not None and r.dot(previo) < 0:
            r.negate()
        previo = r
        q.location, q.rotation_quaternion = c, r
        q.keyframe_insert("location", frame=f)
        q.keyframe_insert("rotation_quaternion", frame=f)


def _ejes(mango: Vector, cara: Vector) -> Matrix:
    """El giro de la raqueta: `mango` es hacia dónde va el aro (su +z) y `cara` hacia dónde ven las cuerdas (su -y)."""
    z = mango.normalized()
    y = -(cara - z * cara.dot(z)).normalized()
    return Matrix((y.cross(z), y, z)).transposed()


cuerpo = None                         # las medidas de quien actúa a cada muñeco (lo pone escena_lab3d: `cuerpo(p)`)
R_MANGO = 0.0235 * LARGO              # el radio del mango, en tamaños del personaje


def en_mano(p, lado: str, ruta: dict, brazos: dict) -> None:
    """La raqueta sigue la `ruta` (centro del mango y giro, en el mundo) en el puño `lado`, cerrado sobre el mango siempre
    igual: la raqueta no se mueve dentro de la mano (`manos_lab3d.dedos_en_raqueta`). `brazos`: los rumbos del brazo con
    los que se puso en cada cuadro (`_con_el_brazo`); el actor pone así el suyo y la raqueta se va con su mano."""
    q = raqueta(LARGO * p.s, centrada=False)
    llevar(q, ruta)
    p.agarres = [{"ruta": ruta, "r": R_MANGO * p.s, "manos": {lado: ((0.0, 1.0, 0.0), manos_lab3d.dedos_en_raqueta(lado))}, "dedos": "manubrio",
                  "brazos": {lado: brazos}, "lleva": q.name}]
    p.dedos_actor = {k: v for k, v in getattr(p, "dedos_actor", {}).items() if k != lado}
    p.raqueta = q.name


def _en_el_puno(quien: dict, lado: str, hombro, alto, ante, de_mano, s: float = 1.0) -> tuple:
    """(centro del mango, hacia dónde va el aro, hacia dónde ven las cuerdas) de la raqueta fija en el puño `lado` de quien
    actúa (`quien`: sus medidas), con su brazo saliendo de su `hombro` con los rumbos `alto` y `ante`, el antebrazo girado y
    la muñeca doblada lo que dice `de_mano` = (giro, flexión, desvío), dentro de lo que dan (`manos_lab3d.GIRO` y `EMPUNA`).
    Todo en el mismo marco (el mundo o el torso)."""
    gira, flexion, desvio = de_mano
    gira = max(-manos_lab3d.GIRO["pronacion"], min(manos_lab3d.GIRO["supinacion"], gira))
    flexion, desvio = manos_lab3d.limitar(flexion, desvio, manos_lab3d.EMPUNA)
    dedos, palma = manos_lab3d.mano_con(tuple(alto), tuple(ante), lado, gira, flexion, desvio)
    aro, cuerdas = manos_lab3d.raqueta_de(dedos, palma, lado)
    muneca = manos_lab3d.brazo_con(tuple(hombro), tuple(alto), tuple(ante), quien["brazo"] * s, quien["antebrazo"] * s)
    puno = manos_lab3d.llevado(muneca, dedos, palma, manos_lab3d.PALMA * quien["nudillo"] * s, quien["palma"] * s, R_MANGO * s)
    return Vector(puno), Vector(aro), Vector(cuerdas)


def _su_brazo(p, lado: str) -> tuple:
    """(su hombro, rumbo de su brazo alto, rumbo de su antebrazo) de quien actúa a `p`, en el mundo y en este cuadro. Su brazo
    sale de su hombro (`cuerpo(p)`) con los rumbos del brazo del muñeco y, cuando la mano va abajo, abierto hacia afuera lo
    que piden sus hombros y colgando a plomo (`manos_lab3d.con_sus_hombros`; el muñeco solo se queda con su brazo como
    va, y la raqueta, en su mano): con los rumbos tal cual, a la tenista, de hombros 8 cm más
    angostos que los del muñeco, el puño con la raqueta le quedaba delante de la cadera, enterrado en el short y con el
    mango atravesando la tela (lista de SM, 114; MANO_EN_LA_ROPA de 97 mm, visto de frente y de lado el 29 dic)."""
    s, sx = p.s, 1 if lado == "l" else -1
    quien = cuerpo(p)
    hx, hy, hz = quien["hombro"]
    giro = p.torso.matrix_world.to_3x3().normalized()
    hombro, codo, mano = (p.j[f"{k}_{lado}"].matrix_world.translation.copy() for k in ("hombro", "codo", "mano"))
    suyo = hombro + giro @ (Vector((sx * (hx + HOMBRO_D[0]), hy - HOMBRO_D[1], hz - HOMBRO_D[2])) * s)     # del hombro del muñeco al suyo
    arriba = p.raiz.matrix_world.to_3x3().normalized() @ Vector((0, 0, 1))             # el de la cadera, no el del torso
    alto, ante = manos_lab3d.con_sus_hombros(tuple(suyo), tuple(hombro), tuple(mano), tuple(codo - hombro), tuple(mano - codo),
                                             (quien["brazo"] + quien["antebrazo"]) * s, lado, tuple(arriba),
                                             tuple(giro @ Vector((1, 0, 0))), a_plomo=quien["a_plomo"])
    return suyo, Vector(alto), Vector(ante)


def _con_el_brazo(p, lado: str, frames: int, de_mano) -> tuple:
    """La raqueta, fija en el puño `lado` de principio a fin (lista del 28 dic, 4, 93 y 147): en cada cuadro va donde la deja
    el brazo como ya está puesto, con el antebrazo girado y la muñeca doblada lo que diga `de_mano(cuadro)` = (giro, flexión,
    desvío). Regresa (ruta, brazos): dónde va la raqueta y los rumbos del brazo alto y del antebrazo con los que se puso.

    El brazo de quien actúa mide distinto que el del muñeco y sale de otro hombro (`cuerpo`): el actor copia los rumbos, no
    dónde queda la mano, y su muñeca queda doblada igual que aquí. Por eso la raqueta se pone desde ahora donde va a caer
    su puño. Antes se dejaba donde el muñeco tenía la mano (acortada a ojo) y el actor llevaba la suya hasta ahí: con otro
    brazo, su antebrazo apuntaba a otro lado y la muñeca se doblaba hasta 22 grados de más (medido el 29 dic)."""
    sc, s = bpy.context.scene, p.s
    quien = cuerpo(p)
    ruta, brazos = {}, {}
    for f in range(1, frames + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        suyo, alto, ante = _su_brazo(p, lado)
        puno, aro, cuerdas = _en_el_puno(quien, lado, suyo, alto, ante, de_mano(f), s)
        ruta[f] = (puno, _ejes(aro, cuerdas))
        brazos[f] = (alto, ante)
    sc.frame_set(1)
    return ruta, brazos


def _mano_fija(p, lado: str, frames: int, cara, alza) -> tuple:
    """(giro, flexión, desvío) con los que la mano `lado` lleva la raqueta toda la escena, con el brazo como ya está puesto:
    los que, sin que la raqueta se mueva dentro del puño ni pasar de lo que dan la muñeca y el antebrazo, dejan lo más cerca
    las cuerdas viendo hacia `cara` y el aro hacia `alza` (rumbos vistos desde el torso; las cuerdas se ven igual por sus
    dos caras). De un cuadro a otro la raqueta se mece con el brazo, como una de verdad."""
    sc = bpy.context.scene
    brazos = []
    for f in range(1, frames + 1, 3):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        _, alto, ante = _su_brazo(p, lado)
        giro = p.torso.matrix_world.to_3x3().normalized()
        brazos.append((tuple(alto), tuple(ante), giro @ Vector(cara).normalized(), giro @ Vector(alza).normalized()))
    mejor = None
    for alto, ante, c, a in brazos:
        for de_cara in (1, -1):
            e = manos_lab3d.empunar(alto, ante, tuple(de_cara * c), tuple(a), lado)
            asi = (e["giro"] or 0.0, e["flexion"], e["desvio"])
            lejos = 0.0
            for alto2, ante2, c2, a2 in brazos:
                aro, cuerdas = manos_lab3d.raqueta_de(*manos_lab3d.mano_con(alto2, ante2, lado, *asi), lado)
                lejos += Vector(aro).angle(a2) + min(Vector(cuerdas).angle(c2), Vector(cuerdas).angle(-c2))
            if mejor is None or lejos < mejor[0] - 1e-9:
                mejor = (lejos, asi)
    sc.frame_set(1)
    return mejor[1]


def al_lado(p, frames: int, lado: str) -> None:
    """La raqueta en la mano que no señala, colgando hacia afuera y con las cuerdas de cara a la cámara. Iba con el aro hacia
    adelante y las cuerdas viendo de lado: de frente se veía de canto, reducida a una línea roja (lista del 28 dic, 47). Va
    en el puño del brazo que cuelga y se mece con él: antes se dejaba en un punto junto a la cadera, con la mano pegada con
    los dedos escritos a mano, y la muñeca salía torcida (4)."""
    sx = 1 if lado == "l" else -1
    asi = _mano_fija(p, lado, frames, (0.0, -1.0, 0.12), (sx * 0.5, -0.12, -0.86))
    ruta, brazos = _con_el_brazo(p, lado, frames, lambda f: asi)
    en_mano(p, lado, ruta, brazos)


def celebrar(p, frames: int) -> None:
    """La raqueta en la mano derecha mientras festeja: en alto y con las cuerdas hacia la cámara cuando sube el puño, y
    meciéndose con el brazo. Iba con un solo giro en el mundo para toda la escena y la mano pegada a ella con los dedos del
    lado contrario (el aro le salía por el meñique): al subir y bajar el puño la muñeca quedaba desviada (lista del 28
    dic, 93)."""
    asi = _mano_fija(p, "r", frames, (-0.12, -1.0, 0.0), (-0.42, -0.12, 1.0))
    ruta, brazos = _con_el_brazo(p, "r", frames, lambda f: asi)
    en_mano(p, "r", ruta, brazos)


SUYOS = {"raqueta", "pelota_tenis", "pelota_tenis_blanca", "pelota_tenis_negra"}      # lo que se enseña botándolo en la raqueta


# ---------------------------------------------------------------- botar la pelota en la raqueta

BOTES: dict = {}                      # lo que bota en la raqueta: {nombre del objeto: {cuadro: dónde va}}, para la cámara y el control
CUERDAS_A_CAMARA = 14.0               # grados que la raqueta de quien bota la pelota se inclina hacia la cámara: se le ven las cuerdas


def botar(plan: dict, frames: int, fps: int, cifra, objeto3d) -> dict:
    """De frente, con la raqueta acostada delante de la cintura, bota la pelota en las cuerdas una y otra vez. La raqueta iba
    a la altura del pecho y la pelota subía hasta la cara: desde abajo le tapaba la boca en cada bote y, desde enfrente, la
    raqueta era una raya (control del 28 dic sobre toda la cola). A la cintura, con el bote más corto, la cámara la ve un
    poco desde arriba: se le ven las cuerdas y la pelota bota contra la playera, no contra la cara."""
    p = P.Personaje("tenista", (0.0, -0.2, 0), 2.3, mira=0.0, **P.prota())
    s, sc = p.s, bpy.context.scene
    p.cara_actor = "amable"
    p.dedos_actor = {"l": "relajada"}
    r = RADIO * s
    alto = 0.20 * s                                                 # hasta dónde sube la pelota: al pecho, no a la cara
    vuelo = 2 * math.sqrt(2 * alto / T.G)
    toque = 0.4
    raiz_z = p.alto_cadera
    # la raqueta va fija en el puño: con la muñeca donde va, el aro al frente y a su izquierda y las cuerdas hacia arriba,
    # `_empunar_clave` dice dónde va el codo y cómo quedan el antebrazo y la muñeca (la mano iba pegada con el aro saliendo
    # por el meñique: lista del 28 dic, 4). Las cuerdas van un poco hacia la cámara (`CUERDAS_A_CAMARA`): acostada del todo
    # y con el brazo casi estirado hacia abajo, la mano tenía que doblarse 46 grados hacia atrás, y de frente la raqueta
    # era una raya (RAQUETA_DE_CANTO: la cámara no hallaba desde dónde verle las cuerdas sin que una línea del lugar le
    # pasara por la cabeza; control del 29 dic en la cancha del US Open). Así la muñeca se dobla 25
    donde = (-0.28, -0.25, 0.03)
    inclina = math.radians(CUERDAS_A_CAMARA)
    cara = Vector((0.0, -math.sin(inclina), math.cos(inclina)))
    aro = Vector((0.80, -0.56, 0.06))
    asi = _empunar_clave(donde, tuple(cara), tuple((aro - cara * aro.dot(cara)).normalized()))
    pr = pl = None
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        k = ((t - toque) / vuelo) % 1.0                             # 0 = la pelota toca las cuerdas
        golpe = math.exp(-((min(k, 1 - k) * vuelo) / 0.075) ** 2)  # el empujón hacia arriba en cada toque
        mece = math.sin(1.1 * t)
        muneca = Vector(donde) * s + Vector((0.01 * s * mece, 0.0, 0.03 * s * golpe))
        inc = 5.0 + 1.0 * mece
        raiz = Vector((0.0, -0.2, raiz_z - 0.012 * s * golpe))
        pr, (hr, cr) = P._brazo_hacia(s, -1, muneca, pr, polo=asi["polo"])
        libre = Vector((0.45 * s, -0.08 * s + 0.045 * s * math.sin(2.2 * t), 0.17 * s + 0.03 * s * math.sin(2.2 * t + 0.8)))       # el otro brazo hace equilibrio
        pl, (hl, cl) = P._brazo_hacia(s, 1, libre, pl, polo=(0.8, 0.4, -0.4))
        mira = _suave((t - 1.5) / 0.35) * (1 - _suave((t - 3.0) / 0.4)) if t < 4 else _suave((t - 4.4) / 0.35)      # ve la pelota y a ratos a la cámara
        p.pose(f, pos=raiz, mira=0.0, inclina=inc, cabeza=(17 - 5 * math.sin(math.pi * k)) * (1 - mira) - 4 * mira, cabeza_gira=4 * mece,
               eul_hombro_r=hr, eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cl, pierna_l=8 + 3 * golpe, pierna_r=8 + 3 * golpe,
               rodilla_l=16 + 6 * golpe, rodilla_r=16 + 6 * golpe, tobillo_l=8 + 3 * golpe, tobillo_r=8 + 3 * golpe, abrep_l=-7, abrep_r=-7)
    # las cuerdas se mecen un poco, como en una mano de verdad: lo hace la muñeca, no la raqueta dentro del puño
    ruta, brazos = _con_el_brazo(p, "r", frames, lambda f: (asi["giro"] + 2.5 * math.sin(2.3 * (f - 1) / fps),
                                                            asi["flexion"] + 2.0 * math.sin(1.7 * (f - 1) / fps), asi["desvio"]))
    cuerdas = {f: ruta[f][0] + ruta[f][1] @ Vector((0, 0, ARO * LARGO * s)) for f in ruta}
    en_mano(p, "r", ruta, brazos)
    o = objeto3d(plan["objeto"], (0, 0, 0), 2 * r) if (plan.get("objeto") or "raqueta") != "raqueta" else pelota(r)
    o["sin_choque"], o.rotation_mode = 1, "XYZ"
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        k = ((t - toque) / vuelo) % 1.0
        z = 0.5 * T.G * vuelo ** 2 * k * (1 - k)
        o.location = cuerdas[f] + Vector((0, 0, r + 0.012 + z))
        aplasta = max(0.0, 1 - min(k, 1 - k) * vuelo * fps / 1.2)   # se achata un cuadro al pegar
        o.scale = (1 + 0.1 * aplasta, 1 + 0.1 * aplasta, 1 - 0.2 * aplasta)
        o.rotation_euler = (1.4 * t, 0.9 * t, 0.3)
        for que in ("location", "scale", "rotation_euler"):
            o.keyframe_insert(que, frame=f)
        BOTES.setdefault(o.name, {})[f] = (tuple(o.location), r)
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    arriba = cifra(0.0, 4.75) if con_cifra else 4.75
    abajo = 1.6
    return {"mira_fija": True, "cerca": 4.5, "cifra_lista": True, "ancho": 1.3, "toma": 4, "mira_z": (abajo + arriba) / 2 if con_cifra else 3.15,
            "puntos": [(x, y, z) for x in (-1.15, 1.15) for y in (-0.2,) for z in (abajo, 4.75)]}


# ---------------------------------------------------------------- el peloteo: voleas junto a la red

R_PELOTA = 0.15                       # la pelota en juego, al doble de la de verdad: a su tamaño era el 2% del ancho y se perdía

# Cada golpe, clave por clave: (segundos respecto al contacto; el puño de la raqueta visto desde el torso [en tamaños del
# personaje: +x a su izquierda, -y al frente, z sobre la cadera]; hacia dónde ven las cuerdas; hacia dónde sube el aro; la
# mano libre; giro de hombros en grados [negativo, hacia su derecha]; cuánto se agacha; paso de la cadera [a su derecha, al
# frente]; paso del pie izquierdo y del derecho [a su derecha, al frente]).
# En espera, la mano libre sostiene el cuello de la raqueta, como quien espera una volea: iba suelta al frente, abierta
# sobre el abdomen y con los dedos separados (lista del 28 dic, 241)
LISTO = ((-0.15, -0.36, 0.19), (-0.80, -0.55, 0.12), (0.25, -0.25, 0.93), (-0.03, -0.41, 0.31), 0.0, 0.05, (0.0, 0.0), (0.0, 0.0), (0.0, 0.0))
GOLPES = {
    # volea de derecha a la cintura: giro corto de hombros, el puño sale al encuentro de la pelota y se frena en ella
    "volea": ((-0.30, (-0.47, -0.08, 0.29), (0.16, -0.95, 0.26), (-0.25, 0.25, 0.94), (0.26, -0.34, 0.30), -40.0, 0.06, (0.05, 0.0), (0.0, 0.0), (0.06, -0.04)),
              (-0.08, (-0.48, -0.29, 0.25), (0.10, -0.97, 0.21), (-0.30, 0.08, 0.95), (0.30, -0.26, 0.27), -17.0, 0.095, (0.15, 0.14), (0.14, 0.38), (0.06, -0.04)),
              (0.0, (-0.47, -0.36, 0.24), (0.08, -0.98, 0.19), (-0.30, 0.02, 0.95), (0.31, -0.23, 0.26), -9.0, 0.10, (0.16, 0.17), (0.16, 0.44), (0.06, -0.04)),
              (0.10, (-0.43, -0.44, 0.23), (0.12, -0.97, 0.17), (-0.30, -0.04, 0.95), (0.31, -0.21, 0.25), 1.0, 0.095, (0.16, 0.19), (0.16, 0.44), (0.06, -0.04)),
              (0.36, (-0.24, -0.42, 0.21), (-0.80, -0.55, 0.12), (0.25, -0.25, 0.93), (0.20, -0.32, 0.25), 8.0, 0.055, (0.06, 0.08), (0.10, 0.20), (0.04, 0.0))),
    # volea baja, de defensa: rodillas dobladas, la cara de la raqueta abierta: la pelota sale bombeada
    "baja": ((-0.30, (-0.48, -0.06, 0.12), (0.12, -0.88, 0.45), (-0.55, 0.20, 0.80), (0.28, -0.32, 0.26), -34.0, 0.13, (0.08, 0.0), (0.0, 0.0), (0.10, -0.05)),
             (-0.08, (-0.52, -0.27, 0.02), (0.06, -0.84, 0.54), (-0.68, 0.06, 0.72), (0.32, -0.24, 0.22), -14.0, 0.21, (0.20, 0.13), (0.18, 0.40), (0.10, -0.05)),
             (0.0, (-0.52, -0.34, 0.0), (0.05, -0.82, 0.57), (-0.70, 0.0, 0.70), (0.33, -0.22, 0.21), -8.0, 0.23, (0.21, 0.16), (0.20, 0.46), (0.10, -0.05)),
             (0.10, (-0.49, -0.42, 0.03), (0.08, -0.80, 0.58), (-0.66, -0.06, 0.74), (0.33, -0.20, 0.20), 0.0, 0.21, (0.21, 0.18), (0.20, 0.46), (0.10, -0.05)),
             (0.38, (-0.25, -0.42, 0.20), (-0.80, -0.55, 0.12), (0.25, -0.25, 0.93), (0.20, -0.32, 0.25), 6.0, 0.06, (0.08, 0.08), (0.12, 0.22), (0.06, 0.0))),
    # volea alta, la del punto: la raqueta sube atrás de la cabeza, la mano libre señala la pelota y el golpe va hacia abajo
    "alta": ((-0.34, (-0.40, 0.10, 0.60), (0.20, -0.55, 0.80), (-0.10, 0.50, 0.86), (0.20, -0.30, 0.66), -46.0, 0.03, (0.04, -0.04), (0.0, 0.0), (0.05, -0.10)),
             (-0.09, (-0.36, -0.12, 0.84), (0.10, -0.90, 0.38), (-0.08, 0.20, 0.97), (0.24, -0.30, 0.52), -20.0, -0.02, (0.08, 0.10), (0.08, 0.30), (0.05, -0.10)),
             (0.0, (-0.34, -0.24, 0.87), (0.06, -0.95, 0.05), (-0.06, 0.05, 1.0), (0.26, -0.26, 0.40), -6.0, -0.03, (0.09, 0.15), (0.10, 0.40), (0.05, -0.10)),
             (0.10, (-0.26, -0.44, 0.66), (0.04, -0.80, -0.55), (-0.02, -0.45, 0.90), (0.26, -0.20, 0.28), 14.0, 0.04, (0.09, 0.20), (0.10, 0.40), (0.05, -0.02)),
             (0.30, (-0.02, -0.46, 0.20), (-0.30, -0.55, -0.75), (0.30, -0.70, 0.30), (0.24, -0.24, 0.18), 36.0, 0.09, (0.07, 0.22), (0.10, 0.40), (0.07, 0.12)),
             (0.62, (-0.20, -0.36, 0.16), (-0.70, -0.60, -0.10), (0.25, -0.40, 0.85), (0.18, -0.32, 0.22), 10.0, 0.05, (0.05, 0.16), (0.10, 0.36), (0.07, 0.12))),
    # se estira de revés hacia la pelota que ya pasó: no llega
    "estira": ((-0.26, (-0.14, -0.36, 0.16), (-0.20, -0.90, 0.40), (0.80, -0.53, 0.27), (0.16, -0.36, 0.24), 14.0, 0.08, (-0.10, 0.0), (0.0, 0.0), (0.0, 0.0)),
               (-0.04, (-0.10, -0.52, 0.06), (-0.20, -0.90, 0.40), (0.91, -0.37, -0.18), (0.30, -0.10, 0.20), 50.0, 0.20, (-0.36, 0.06), (-0.62, 0.14), (0.0, 0.0)),
               (0.12, (-0.06, -0.54, 0.0), (-0.20, -0.90, 0.40), (0.91, -0.37, -0.18), (0.32, -0.06, 0.18), 58.0, 0.23, (-0.42, 0.07), (-0.66, 0.15), (0.0, 0.0)),
               (0.55, (-0.16, -0.38, 0.06), (-0.20, -0.90, 0.40), (0.81, -0.32, -0.49), (0.20, -0.24, 0.16), 22.0, 0.10, (-0.26, 0.04), (-0.50, 0.10), (-0.10, 0.02))),
}
# después del punto: quien lo perdió baja la raqueta y la cabeza; quien lo ganó aprieta el puño
PIERDE = ((-0.26, -0.10, 0.0), (-0.60, -0.75, 0.25), (0.20, -0.75, -0.60), (0.24, -0.10, 0.06), 6.0, 0.02, (-0.20, 0.02), (-0.40, 0.06), (-0.10, 0.02))
GANA = ((-0.30, -0.16, 0.02), (-0.70, -0.65, 0.25), (0.15, -0.70, -0.65), (0.26, -0.26, 0.42), 4.0, 0.02, (0.05, 0.14), (0.10, 0.30), (0.06, 0.08))


def _claves(golpes: list, final: tuple | None, t_final: float) -> list:
    """Las claves de todos sus golpes seguidos: [(segundo, *pose)]; entre uno y otro vuelve a esperar lista, con la raqueta al
    frente y un saltito para caer con los pies abiertos justo cuando el otro le pega (así nadie se queda parado)."""
    out = [(-9.0, *LISTO)]
    for t, cual in golpes:
        suyas = [(t + c[0], *c[1:]) for c in GOLPES[cual]]
        if suyas[0][0] - out[-1][0] > 0.5:
            out.append((suyas[0][0] - 0.24, *LISTO))
        out += [c for c in suyas if c[0] > out[-1][0] + 0.05]
    if final:
        out.append((max(t_final, out[-1][0] + 0.35), *final))
    else:
        out.append((out[-1][0] + 0.45, *LISTO))
    out.append((out[-1][0] + 30.0, *out[-1][1:]))
    return out


HOMBRO_D = (-0.22, 0.0, 0.47)         # el hombro derecho del muñeco en su torso, en tamaños del personaje (personaje3d._brazo_hacia)
L_ALTO = 0.28                         # del hombro al codo
L_ANTE = 0.29                         # y del codo a la mano
POLO = (-0.6, 0.5, -0.6)              # hacia donde va el codo de la raqueta si nada pide otra cosa: afuera, atrás y abajo
PESO_CODO = 0.15                      # lo que cuesta mover el codo de ahí, en grados de raqueta por grado de codo
TOPE_CODO_ADENTRO = 0.5               # cuánto puede apuntar el codo hacia el otro lado del cuerpo (calidad3d avisa desde 0.7)
CUELLO = 0.22                         # dónde sostiene la raqueta la mano libre mientras espera: a esta parte de su largo, desde el puño
POLO_LIBRE = (0.6, 0.3, -0.7)         # hacia donde va el codo de la mano libre: afuera, atrás y abajo


def _brazo_muneco(mano: Vector, polo: Vector, sx: int = -1) -> tuple:
    """(codo, mano) del brazo del muñeco (`sx`: -1 el derecho, 1 el izquierdo), en su torso y en tamaños del personaje, cuando
    la mano va a `mano` con el codo hacia `polo`: la misma cuenta de `personaje3d._brazo_hacia`."""
    h = Vector((-sx * HOMBRO_D[0], HOMBRO_D[1], HOMBRO_D[2]))
    linea = Vector(mano) - h
    largo = max(abs(L_ALTO - L_ANTE) + 1e-4, min(linea.length, (L_ALTO + L_ANTE) * 0.985))
    n = linea.normalized()
    polo = Vector(polo)
    m = polo - n * polo.dot(n)
    m = m.normalized() if m.length > 1e-4 else Vector((sx, 0, 0))
    ca = (L_ALTO ** 2 + largo ** 2 - L_ANTE ** 2) / (2 * L_ALTO * largo)
    return h + n * (L_ALTO * ca) + m * (L_ALTO * math.sqrt(max(0.0, 1 - ca * ca))), h + n * largo


def _al_cuello(quien: dict, cuello: Vector) -> Vector:
    """Dónde va la muñeca izquierda (en el torso, en tamaños del personaje) para que la palma de quien actúa quede en el
    `cuello` de la raqueta. La mano libre sigue a su antebrazo, y el antebrazo cambia con dónde va la muñeca: se busca en
    tres vueltas (cambia poco de una a otra)."""
    largo = manos_lab3d.PALMA * quien["nudillo"]
    muneca = cuello + Vector((0.7, 0.7, -0.15)).normalized() * largo
    for _ in range(3):
        codo, llega = _brazo_muneco(muneca, POLO_LIBRE, 1)
        muneca = cuello - (llega - codo).normalized() * largo
    return muneca


def _empunar_clave(der, cara, alza) -> dict:
    """Cómo se lleva la raqueta en una clave del peloteo (lista del 28 dic, 93 y 147). La jugada dice dónde va el puño, hacia
    dónde ven las cuerdas y hacia dónde sube el aro; aquí se elige lo que la jugada no dice y un tenista sí decide: con qué
    cara de las cuerdas (la palma queda detrás de una o de la otra) y dónde pone el codo, para que la raqueta quede así sin
    torcer la muñeca ni el antebrazo más de lo que dan (`manos_lab3d.empunar`). Regresa el codo (`polo`), la mano (`giro`
    del antebrazo, `flexion` y `desvio` de la muñeca), `cede` (grados que la raqueta quedó de lo pedido) y `lado` (1: la
    palma detrás de la cara que pide la jugada; -1: detrás de la otra)."""
    h, mano = Vector(HOMBRO_D), Vector(der)
    n = (mano - h).normalized()
    e1 = Vector(POLO) - n * Vector(POLO).dot(n)
    e1.normalize()
    e2 = n.cross(e1)
    mejor = None
    for paso in range(-9, 10):
        fi = math.radians(10 * paso)
        polo = e1 * math.cos(fi) + e2 * math.sin(fi)
        codo, llega = _brazo_muneco(mano, polo)
        # el codo no va dentro del cuerpo, ni tras la espalda, ni en alto; no apunta hacia el otro lado del cuerpo ni, con el
        # brazo abajo, hacia arriba (CODO_AL_REVES), y el antebrazo no entra al tronco (BRAZO_ATRAVIESA_CUERPO): se mide con
        # la forma del tronco y del codo a la muñeca. Se medía con una caja y desde un quinto del antebrazo: con una clave
        # que la muñeca no podía dar, el codo quedó dentro del cuerpo (control del 29 dic, cuadro 56 del peloteo)
        feo = max(0.0, codo.x + 0.13) + max(0.0, codo.y - 0.10) + max(0.0, codo.z - 0.52) + max(0.0, polo.x - TOPE_CODO_ADENTRO)
        feo += max(0.0, polo.z - 0.3) if n.z < -0.5 else 0.0
        feo += sum(max(0.0, manos_lab3d.hondo_en_tronco(tuple(codo + (llega - codo) * (k / 5)), manos_lab3d.TRONCO) + manos_lab3d.LIBRE) for k in range(6))
        feo *= 300
        for lado in (1, -1):
            e = manos_lab3d.empunar(tuple(codo - h), tuple(llega - codo), tuple(lado * Vector(cara)), tuple(alza), "r")
            costo = e["cede"] + feo + PESO_CODO * abs(10 * paso)
            if mejor is None or costo < mejor["costo"] - 1e-6:
                mejor = {"costo": costo, "polo": tuple(polo), "lado": lado, "giro": e["giro"], "flexion": e["flexion"], "desvio": e["desvio"], "cede": e["cede"]}
    return mejor


def _pierna(p, lado: str, raiz: Vector, mira: float, tobillo: Vector) -> dict:
    """Cadera, rodilla y tobillo de una pierna para que, con la cadera en `raiz` y el cuerpo mirando a `mira`, el pie quede
    plano donde va (`tobillo`, en el mundo): el peso pasa de un pie al otro con los pies pegados al piso."""
    s, sx = p.s, 1 if lado == "l" else -1
    d = Matrix.Rotation(-mira, 3, "Z") @ (tobillo - raiz) - Vector((sx * 0.1 * s, 0, -0.04 * s))
    largo = max(1e-4, math.hypot(d.x, d.z))
    beta = math.atan2(-d.x / largo, -d.z / largo)
    linea, ab, dob = P._ik(p.muslo_l, p.pierna_l, -d.y, largo)
    pr, rr = math.degrees(linea + ab), math.degrees(dob)
    return {f"pierna_{lado}": pr, f"rodilla_{lado}": rr, f"tobillo_{lado}": rr - pr, f"abrep_{lado}": math.degrees(beta) / sx}


def _volar(o, desde: Vector, hasta: Vector, f0: int, f1: int, fps: int) -> None:
    """De una raqueta a la otra, con la gravedad del mundo; un cuadro antes y uno después del golpe se achata contra las cuerdas."""
    dur = (f1 - f0) / fps
    for f in range(f0, f1 + 1):
        o.location = T.balistica(tuple(desde), tuple(hasta), (f - f0) / fps, dur)
        o.keyframe_insert("location", frame=f)


def _bote(o, desde: Vector, v: Vector, f0: int, frames: int, fps: int, radio: float, muro: float) -> list:
    """Después del último golpe: baja, bota en la arcilla (pierde fuerza en cada bote) y sigue hasta el muro del fondo.
    Regresa [(cuadro, punto)] de cada bote, para el polvo."""
    pos, vel, botes = desde.copy(), v.copy(), []
    paso = 1.0 / (fps * 4)
    for f in range(f0, frames + 1):
        o.location = pos
        o.keyframe_insert("location", frame=f)
        for _ in range(4):
            pos, vel = pos + vel * paso, vel - Vector((0, 0, T.G * paso))
            if pos.z < radio and vel.z < 0:
                pos.z = radio
                if abs(vel.z) > 2.5:
                    botes.append((f + 1, pos.copy()))
                vel = Vector((vel.x * 0.7, vel.y * 0.7, -vel.z * 0.74 if abs(vel.z) > 2.5 else 0.0))
            if pos.y > muro - radio and vel.y > 0:
                pos.y, vel = muro - radio, Vector((vel.x * 0.4, -vel.y * 0.3, vel.z))
    return botes


def _polvo(punto: Vector, f0: int, fps: int) -> None:
    """La nubecita de ladrillo que levanta la pelota al botar en la arcilla."""
    rnd = random.Random(int(punto.x * 100) + f0)
    mat = E.material("lab_polvo", (0.80, 0.42, 0.24), 0.95)
    for _ in range(9):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.035, 0.08))
        m = S._pon(bpy.context.object, "polvo", mat)
        v = Vector((rnd.uniform(-1.4, 1.4), rnd.uniform(-0.6, 1.6), rnd.uniform(0.9, 2.4)))
        for j in range(0, 6):
            w = j / 5
            m.location = punto + Vector((v.x * w * 0.5, v.y * w * 0.5, 0.03 + v.z * w * (1 - 0.75 * w) * 0.45))
            m.scale = (1 + 1.6 * w,) * 3
            f = f0 + int(w * 0.5 * fps)
            m.keyframe_insert("location", frame=f)
            m.keyframe_insert("scale", frame=f)
        for f, oculto in ((1, True), (f0 - 1, True), (f0, False), (f0 + int(0.5 * fps), True)):
            m.hide_render = oculto
            m.keyframe_insert("hide_render", frame=max(1, f))


def peloteo(plan: dict, frames: int, fps: int, cifra) -> dict:
    """Voleas junto a la red, vistas desde atrás y arriba de la protagonista, como en la tele: ella de este lado y su rival
    del otro, cada golpe distinto (a la cintura, bajo y bombeado, alto) y la pelota de unas cuerdas a las otras. El último es
    el punto: la pelota bota del otro lado y se va; el rival se estira, no llega y baja la cabeza; ella la sigue con la vista
    y aprieta el puño. Antes los dos hacían golpes de fondo pegados a la red, el golpe quedaba tapado por el cuerpo y la
    pelota iba y venía por la misma curva."""
    sc = bpy.context.scene
    dur = frames / fps
    golpes = [(int(round(t * fps)) + 1, q) for t, q in lab3d.voleas(dur)]
    gana = golpes[-1][0]
    tgana = (gana - 1) / fps
    red = RED_Y[0]
    sitios = ((-0.9, red - 5.6, math.pi), (1.3, red + 7.3, 0.0))
    donde, normal, gente = {}, {}, []
    bote_en = Vector((3.3, red + 4.9, R_PELOTA))                      # donde bota el punto: lejos del rival, a su revés
    t_bote = 0.34
    for quien, (x, y, rumbo) in enumerate(sitios):
        p = P.Personaje("rival" if quien else "jugador", (x, y, 0), 2.3, mira=rumbo, **(P.otro(1) if quien else P.prota()))
        gente.append(p)
        s = p.s
        mios = [(f - 1) / fps for f, q in golpes if q == quien]
        if quien:                                                    # el rival: la primera a la cintura, las demás bajas
            lista = [(t, "volea" if k == 0 else "baja") for k, t in enumerate(mios)] + [(tgana + t_bote + 0.04, "estira")]
            claves = _claves(lista, PIERDE, tgana + t_bote + 1.35)
        else:                                                        # ella: a la cintura, y la última, alta y hacia abajo
            lista = [(t, "alta" if k == len(mios) - 1 else "volea") for k, t in enumerate(mios)]
            claves = _claves(lista, GANA, tgana + 1.25)
        # la raqueta, clave por clave: con qué cara, dónde va el codo y cómo quedan la muñeca y el antebrazo
        llevar_asi = [_empunar_clave(c[1], c[2], c[3]) for c in claves]
        codos = [(c[0], k["polo"]) for c, k in zip(claves, llevar_asi)]
        de_mano = [(c[0], k["giro"], k["flexion"], k["desvio"]) for c, k in zip(claves, llevar_asi)]
        al_mundo = Matrix.Rotation(rumbo, 3, "Z")
        mide = cuerpo(p)
        en_el_cuello = []                                            # los cuadros en que la mano libre sostiene la raqueta
        pr = pl = None
        pies0 = {lado: Vector((x, y, 0)) + al_mundo @ Vector((sx * 0.2 * s, 0, 0.03 * s)) for lado, sx in (("l", 1), ("r", -1))}
        for f in range(1, frames + 1):
            t = (f - 1) / fps
            der, cara, alza, izq, gira, baja, paso, pie_l, pie_r = P._curva(claves, t)
            ya = _suave((t - tgana - 1.1) / 0.5)                     # el punto ya se jugó
            if quien:
                cabeza, cabeza_gira = 4 + 24 * _suave((t - tgana - t_bote - 1.3) / 0.6), -0.6 * gira + 50 * _suave((t - tgana - t_bote - 0.25) / 0.3) * (1 - _suave((t - tgana - t_bote - 1.2) / 0.5))
                bombea = 0.0
            else:
                bombea = 0.04 * math.sin(2 * math.pi * 2.4 * (t - tgana - 1.25)) * ya
                cabeza, cabeza_gira = -4 - 6 * ya, -0.6 * gira - 22 * _suave((t - tgana - 0.3) / 0.3)       # sigue la pelota
                izq = izq + Vector((0, 0, bombea))
            mece = math.sin(2 * math.pi * 1.6 * t + 2 * quien)
            # el saltito de espera: cae con los pies abiertos justo cuando el otro le pega
            fase = (t - mios[0] - lab3d.VUELO_VOLEA + 0.1) / (2 * lab3d.VUELO_VOLEA)
            brinco = max(0.0, math.cos(2 * math.pi * fase)) ** 8 if t < tgana - 0.3 else 0.0
            raiz = Vector((x, y, 0)) + al_mundo @ Vector((-paso[0] * s, -paso[1] * s, 0))
            raiz.z = p.alto_cadera - (baja + 0.006 * mece) * s + 0.03 * s * brinco
            codo_r = P._curva(codos, t)[0]
            der = Vector(manos_lab3d.rodea_el_hombro(tuple(der), tuple(HOMBRO_D), "r"))         # la raqueta sube por fuera
            pr, (hr, cr) = P._brazo_hacia(s, -1, der * s, pr, polo=tuple(codo_r))
            # en espera, la mano libre sostiene el cuello de la raqueta, donde de verdad queda (lista del 28 dic, 241): la
            # raqueta va en el puño de quien actúa, que no cae donde el del muñeco, y la mano se quedaba a un palmo de ella
            en_espera = 1 - _suave(((izq - Vector(LISTO[3])).length - 0.02) / 0.10)
            if en_espera > 0:
                codo_m, mano_m = _brazo_muneco(der, codo_r)
                suyo = Vector((-mide["hombro"][0], mide["hombro"][1], mide["hombro"][2]))
                puno, aro, _ = _en_el_puno(mide, "r", suyo, codo_m - Vector(HOMBRO_D), mano_m - codo_m, P._curva(de_mano, t)[:3])
                izq = izq.lerp(_al_cuello(mide, puno + aro * (CUELLO * LARGO)), en_espera)
                if en_espera > 0.999:
                    en_el_cuello.append(f)
            pl, (hl, cl) = P._brazo_hacia(s, 1, izq * s, pl, polo=POLO_LIBRE)
            piernas = {}
            for lado, pie in (("l", pie_l), ("r", pie_r)):
                tob = pies0[lado] + al_mundo @ Vector((-pie[0] * s, -pie[1] * s, 0.03 * s * brinco))
                piernas.update(_pierna(p, lado, raiz, rumbo, tob))
            p.pose(f, pos=raiz, mira=rumbo, inclina=8 - 5 * ya * (1 - quien) + 8 * ya * quien, gira=gira, cabeza=cabeza, cabeza_gira=cabeza_gira,
                   eul_hombro_r=hr, eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cl,
                   suelto_l=en_espera <= 0, **piernas)                # la libre, desde el hombro de quien juega
        p.dedos_actor = {"l": "agarra"}                                 # la mano libre, recogida (no abierta de par en par)
        p.gestos = [] if quien else [(max(1, int((tgana + 1.0) * fps)), frames, {"l": "puno"})]
        # juegan concentrados; al acabar el punto, quien lo gana ríe y quien lo pierde se queda serio (sonreían los dos
        # de principio a fin: lista del 28 dic, 28)
        p.cara_actor = "atento"
        p.caras = [(1, "atento"), (int((tgana + 0.9) * fps), "triste" if quien else "risa")]
        # La raqueta se acomoda al brazo, no al revés (lista del 28 dic, 93 y 147): va fija en el puño, y de una clave a
        # otra lo que cambia es lo que cambia en un brazo de verdad (el giro del antebrazo y el doblez de la muñeca), cada
        # cosa poco a poco. Antes la mano iba pegada a la raqueta con el giro del último golpe para toda la escena: fuera de
        # ese cuadro la muñeca quedaba doblada 95 grados o más, y de un cuadro a otro saltaba hasta 150
        ruta, brazos = _con_el_brazo(p, "r", frames, lambda f: P._curva(de_mano, (f - 1) / fps))
        for f, de_quien in golpes:
            if de_quien != quien or f not in ruta:
                continue
            sc.frame_set(f)
            bpy.context.view_layer.update()
            g = ruta[f][1]
            pide = p.torso.matrix_world.to_3x3().normalized() @ P._curva(claves, (f - 1) / fps)[1]     # hacia donde pide la jugada las cuerdas
            pega = 1 if pide.dot(g @ Vector((0, -1, 0))) > 0 else -1                                  # la cara que recibe la pelota
            normal[f] = g @ Vector((0, -pega, 0))
            donde[f] = ruta[f][0] + g @ Vector((0, -pega * (R_PELOTA + 0.02), ARO * LARGO * s))
            p.empuna = getattr(p, "empuna", []) + [(f, round(math.degrees(pide.angle(normal[f])), 1), pega)]
        en_mano(p, "r", ruta, brazos)
        p.raqueta_ruta = ruta
        p.en_el_cuello = en_el_cuello
    sc.frame_set(1)
    o, _ = E.balon("tenis", tuple(donde[golpes[1][0]]), R_PELOTA, nombre="pelota_tenis")
    o["sin_choque"] = 1
    o.rotation_mode = "XYZ"
    f_a, f_b = golpes[0][0], golpes[1][0]                                 # el primer golpe cae antes de que abra la escena
    primero = donde[f_a] if f_a in donde else Vector((sitios[1][0] - 1.1, sitios[1][1] - 0.9, 2.6))
    for f in range(1, f_b + 1):
        o.location = T.balistica(tuple(primero), tuple(donde[f_b]), (f - f_a) / fps, (f_b - f_a) / fps)
        o.keyframe_insert("location", frame=f)
    for (fa, _), (fb, _) in zip(golpes[1:], golpes[2:]):
        _volar(o, donde[fa], donde[fb], fa, fb, fps)
    sale = donde[gana]
    n_b = max(2, int(round(t_bote * fps)))
    v0 = (bote_en - sale) / (n_b / fps)
    v0.z = (bote_en.z - sale.z + 0.5 * T.G * (n_b / fps) ** 2) / (n_b / fps)
    botes = _bote(o, sale, v0, gana, frames, fps, R_PELOTA, y_muro() - 0.4)
    for f, punto in botes[:2]:
        _polvo(punto, f, fps)
    for f in range(1, frames + 1):                                        # gira en el aire y se achata un cuadro contra las cuerdas
        pega = any(abs(f - g) <= 0 for g, _ in golpes)
        o.rotation_euler = (0.5 * f, 0.31 * f, 0.0)
        o.scale = (1.12, 0.8, 1.12) if pega else (1, 1, 1)
        o.keyframe_insert("rotation_euler", frame=f)
        o.keyframe_insert("scale", frame=f)
    PELOTEO.clear()
    PELOTEO.update(golpes=golpes, donde=donde, normal=normal, pelota=o.name, gente=[p.raiz.name for p in gente], botes=botes, gana=gana,
                   raquetas=[p.raqueta for p in gente])
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    if con_cifra:                                                         # el número, chico y al fondo, sobre la tribuna: manda el juego
        cifra(1.4, 7.3, red + 12.0)
    # la cámara, alta y del lado de la raya del centro: desde 6.5 de alto la banda de la red le pasaba a ella por detrás de la
    # cabeza y el cuello, y desde su izquierda la raya del centro se le perdía detrás de las piernas (los mismos errores que
    # la lista del 28 dic anotó en otras escenas: 233 y 236). Desde aquí la banda queda por arriba de su cabeza y por debajo
    # de los pies del rival, y la raya corre entre los dos
    c = Vector((-0.6, red + 1.0, 2.55))
    tomas = [(1, frames, Vector((1.2, red - 13.0, 8.3)), Vector((0.8, red - 12.0, 7.9)), c, c + Vector((0.15, 0.4, 0.0)), 30)]
    F.cortes([], frames)
    nitido = bpy.context.scene.render
    for f, _ in golpes:                               # el golpe se ve: en esos cuadros casi no hay barrido de movimiento
        for df, v in ((-2, 0.5), (-1, 0.14), (0, 0.14), (1, 0.14), (2, 0.5)):
            if 1 <= f + df <= frames:
                nitido.motion_blur_shutter = v
                nitido.keyframe_insert("motion_blur_shutter", frame=f + df)
    return {"mira_fija": True, "cifra_lista": True, "ancho": 2.4, "toma": 4, "mira_z": 2.5, "puntos": [], "tomas": tomas, "camara_viva": True}


PELOTEO: dict = {}                    # lo que el control mide del peloteo: los golpes, dónde fue cada uno y la pelota


# ---------------------------------------------------------------- la raqueta de cerca: «cada raquetazo gasta el fieltro»

def raquetazo(plan: dict, frames: int, fps: int, cifra) -> dict:
    """De cerca: la raqueta recibe la pelota en las cuerdas, una y otra vez, y en cada golpe suelta pelusa."""
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    largo, base = 4.3, 0.15
    q = raqueta(largo)
    q.rotation_mode = "XYZ"
    centro = Vector((0.45, 0.0, base + largo * 0.5))
    vira, ladea = math.radians(-36), math.radians(9)                # de tres cuartos: se ven las cuerdas y por dónde llega la pelota
    pega = [0.75 + 1.25 * k for k in range(int(frames / fps / 1.25) + 2)]
    giro0 = Matrix.Rotation(vira, 3, "Z") @ Matrix.Rotation(ladea, 3, "Y")
    normal = giro0 @ Vector((0, -1, 0))
    dulce = centro + giro0 @ Vector((0, 0, 0.255 * largo))
    r = 0.36
    o = pelota(r)
    pelusa(o, r)
    lejos = dulce + normal * 2.6 + Vector((-0.1, 0.0, 0.35))
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        cerca = min(pega, key=lambda g: abs(t - g))
        u = t - cerca
        empuja = math.exp(-(u / 0.09) ** 2) - 0.35 * math.exp(-((u - 0.2) / 0.1) ** 2)      # la raqueta sale a pegarle y regresa
        carga = math.exp(-((u + 0.28) / 0.14) ** 2)
        q.location = centro + normal * (0.3 * empuja - 0.2 * carga)
        q.rotation_euler = (giro0 @ Matrix.Rotation(math.radians(7 * empuja - 9 * carga), 3, "X")).to_euler()
        toca = dulce + normal * (0.3 + r + 0.03)
        k = min(1.0, abs(u) / 0.6)                                    # viene, pega y se va: sale más rápido de lo que llega
        k = k if u < 0 else 1 - (1 - k) ** 1.5
        o.location = toca.lerp(lejos, k) + Vector((0, 0, 1.0 * k * (1 - k)))
        ap = math.exp(-(u / 0.035) ** 2)
        o.rotation_euler = (0, 0, vira)
        o.scale = (1 + 0.14 * ap, 1 - 0.3 * ap, 1 + 0.14 * ap)
        for z, ques in ((q, ("location", "rotation_euler")), (o, ("location", "rotation_euler", "scale"))):
            for que in ques:
                z.keyframe_insert(que, frame=f)
    rnd = random.Random(9)
    mota = E.material("lab_mota", (0.72, 0.86, 0.1), 0.9)
    for g in pega:                                                   # la pelusa que se suelta
        f0 = int(g * fps) + 1
        if f0 >= frames:
            continue
        for _ in range(16):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.018, 0.038))
            m = S._pon(bpy.context.object, "mota", mota)
            m.scale = (1, 0.4, 1.8)
            sale = dulce + normal * 0.35 + Vector((rnd.uniform(-0.2, 0.2), rnd.uniform(-0.1, 0.1), rnd.uniform(-0.3, 0.3)))
            v = normal * rnd.uniform(0.3, 1.5) + Vector((rnd.uniform(-1.1, 1.1), rnd.uniform(-0.5, 0.2), rnd.uniform(-0.6, 1.4)))
            for j in range(0, 7):
                w = j / 6
                m.location = sale + v * (1 - (1 - w) ** 2.2) * 0.9 - Vector((0, 0, 0.7 * w * w))
                m.rotation_euler = (4 * w * v.x, 3 * w * v.z, w)
                f = f0 + int(w * 0.95 * fps)
                m.keyframe_insert("location", frame=f)
                m.keyframe_insert("rotation_euler", frame=f)
            for f, oculto in ((1, True), (f0 - 1, True), (f0, False), (f0 + int(0.95 * fps), True)):
                m.hide_render = oculto
                m.keyframe_insert("hide_render", frame=max(1, f))
    foco = bpy.data.objects.get("foco")
    if foco:
        foco.location = dulce
    arriba = cifra(0.0, base + largo + 0.35) if con_cifra else base + largo
    return {"mira_fija": True, "cerca": 4.5, "cifra_lista": True, "ancho": 1.9, "toma": 4, "mira_z": (0.5 + arriba) / 2 + 0.35 * (not con_cifra),
            "puntos": [(x, 0.0, z) for x in (-1.6, 1.6) for z in (0.9, base + largo)]}
