"""La cancha con lluvia del laboratorio 3D (ver sports/lab3d.py): el lugar `lodo` del dibujo y los tacos que se atornillan.

Crítica del 28 dic (guion 143): la voz decía «llovía fuerte» y «tacos que se atornillan», y salía una cancha seca, de noche,
con alguien señalando el aire. Aquí hay pasto pelado con charcos que reflejan, cielo gris, gotas que caen y salpican, ropa
manchada de lodo y el zapato de cerca con sus tacos entrando.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

import sports.personaje3d as P
from sports import modelos_lab3d as M
from sports import sets_lab3d as S

E = None                                   # el módulo escena3d que corre (lo pone escena_lab3d)
CHARCOS = ((-1.9, -1.55, 1.15, 0.5), (1.75, -0.75, 1.0, 0.42), (0.3, -2.7, 1.3, 0.5), (-2.9, 1.7, 1.5, 0.6), (2.6, 2.3, 1.7, 0.6),
           (0.2, 3.6, 1.5, 0.5), (-0.2, 1.35, 0.8, 0.3))        # (x, y, medio largo, medio fondo)


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- lo que se pinta antes de armar la escena

def cancha(campo_png, carpeta: Path) -> Path:
    """El pasto de siempre, más oscuro por el agua, pelado a manchas; donde está pelado se ve el lodo."""
    import numpy as np
    from PIL import Image
    im = Image.open(campo_png).convert("RGB")
    w, h = im.size
    r = np.random.default_rng(11)
    ruido = np.zeros((h, w), dtype="float32")
    for celda, peso in ((w // 7, 0.5), (w // 22, 0.3), (w // 90, 0.2), (w // 300 + 1, 0.12)):
        chico = Image.fromarray((r.random((h // celda + 2, w // celda + 2)) * 255).astype("uint8"))
        ruido += peso * np.asarray(chico.resize((w, h), Image.BICUBIC), dtype="float32") / 255
    # el centro del cuadro (donde se juega) es lo más pisado; los charcos siempre están en lodo
    ys, xs = np.mgrid[0:h, 0:w].astype("float32")
    X, Y = (xs / w - 0.5) * 30, (0.5 - ys / h) * 30 * h / w
    pisado = np.exp(-(X / 5.5) ** 2 - ((Y - 0.2) / 3.6) ** 2)
    for cx, cy, a, b in CHARCOS:
        pisado = np.maximum(pisado, 1.25 * np.exp(-(((X - cx) / (a * 1.25)) ** 2 + ((Y - cy) / (b * 1.5)) ** 2) ** 1.4))
    k = ((ruido + 0.62 * pisado - 0.86) / 0.13).clip(0, 1)[..., None]
    pasto = np.asarray(im, dtype="float32") * np.array((0.74, 0.74, 0.62))
    lodo = np.array((92, 64, 40), dtype="float32") * (0.62 + 0.62 * ruido[..., None])
    destino = carpeta / "cancha_lodo.png"
    Image.fromarray((pasto * (1 - k) + lodo * k).clip(0, 255).astype("uint8")).save(destino)
    return destino


def nublar(fondo):
    """El telón de día, bajo un cielo gris de lluvia: sin sol, menos color y nubes pesadas."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    W, H = fondo.size
    gris = ImageEnhance.Brightness(ImageEnhance.Color(fondo).enhance(0.45)).enhance(0.62)
    cielo = Image.new("RGB", (W // 8, H // 8), (112, 122, 136))
    d = ImageDraw.Draw(cielo)
    rnd = random.Random(6)
    for _ in range(95):
        x, y, t = rnd.uniform(0, W / 8), rnd.uniform(0, H / 8 * 0.42), rnd.uniform(16, 46)
        c = rnd.randint(-26, 20)
        d.ellipse((x - t * 1.8, y - t * 0.5, x + t * 1.8, y + t * 0.5), fill=(104 + c, 114 + c, 129 + c))
    cielo = cielo.filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BICUBIC)
    # el cielo es lo azul de arriba: ahí van las nubes, y la grada y la barda se quedan
    import numpy as np
    a = np.asarray(fondo, dtype="int16")
    azul = ((a[..., 2] - a[..., 0] > 25) & (a[..., 2] > 170)).astype("uint8") * 255
    azul[int(H * 0.42):] = 0
    gris.paste(cielo, (0, 0), Image.fromarray(azul).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)))
    return gris


# ---------------------------------------------------------------- la lluvia, los charcos y la luz

def _charco(k: int, x: float, y: float, a: float, b: float):
    rnd = random.Random(k)
    n, m = 56, bpy.data.meshes.new("charco")
    f1, f2 = rnd.uniform(0, 6), rnd.uniform(0, 6)
    verts = [(0, 0, 0)]
    for i in range(n):
        t = 2 * math.pi * i / n
        r = 1 + 0.13 * math.sin(3 * t + f1) + 0.08 * math.sin(5 * t + f2)
        verts.append((a * r * math.cos(t), b * r * math.sin(t), 0))
    m.from_pydata(verts, [], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)])
    o = bpy.data.objects.new("charco", m)
    bpy.context.collection.objects.link(o)
    o.location, o["sin_choque"] = (x, y, 0.006 + 0.0006 * k), 1
    return o


def _agua():
    """Agua de lodo: café, casi un espejo, con el temblor de las gotas."""
    m = E.material("lab_charco", (0.055, 0.04, 0.028), 0.05)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    ruido, relieve = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ruido.noise_dimensions = "4D"
    ruido.inputs["Scale"].default_value, ruido.inputs["Detail"].default_value = 5.0, 2.0
    co = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(co.outputs["Position"], ruido.inputs["Vector"])
    for f in (1, 400):
        ruido.inputs["W"].default_value = f * 0.06
        ruido.inputs["W"].keyframe_insert("default_value", frame=f)
    relieve.inputs["Strength"].default_value, relieve.inputs["Distance"].default_value = 0.16, 0.05
    nt.links.new(ruido.outputs["Fac"], relieve.inputs["Height"])
    nt.links.new(relieve.outputs["Normal"], b.inputs["Normal"])
    return m


def _gotas(frames: int, fps: int) -> None:
    """Una sola malla de gotas alargadas que baja durante toda la escena (tan alta como lo que va a caer): sin saltos, así el
    barrido de cada gota sale limpio."""
    vel, viento = 15.0, 0.12
    alto = vel * frames / fps + 11
    rnd = random.Random(3)
    verts, caras = [], []
    for _ in range(int(19 * alto)):
        y = rnd.uniform(-5.2, 6.5)
        x, z = rnd.uniform(-5.5, 5.5), rnd.uniform(0, alto)
        l, g = rnd.uniform(0.2, 0.42), rnd.uniform(0.0045, 0.008) * (1 + max(0.0, y + 3) * 0.12)
        i = len(verts)
        verts += [(x - g, y, z), (x + g, y, z), (x + g + viento * l, y, z + l), (x - g + viento * l, y, z + l)]
        caras.append((i, i + 1, i + 2, i + 3))
    m = bpy.data.meshes.new("lluvia")
    m.from_pydata(verts, [], caras)
    o = bpy.data.objects.new("lluvia", m)
    bpy.context.collection.objects.link(o)
    mat = E.material("lab_lluvia", (0.78, 0.86, 0.95), 0.2, emision=0.55)
    mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.42
    m.materials.append(mat)
    o["sin_choque"], o.visible_shadow = 1, False
    for f in (1, frames):
        baja = vel * (f - 1) / fps
        o.location = (-viento * baja, 0, -baja)
        o.keyframe_insert("location", frame=f)
    for c in E.curvas(o):
        for k in c.keyframe_points:
            k.interpolation = "LINEAR"


def _salpicar(frames: int) -> None:
    """Donde cae una gota: una onda que se abre en el charco y una coronita de agua en el pasto."""
    rnd = random.Random(9)
    onda = E.material("lab_onda", (0.5, 0.52, 0.54), 0.15)
    onda.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.38
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.045, major_segments=28, minor_segments=6, location=(0, 0, -5))
    aro = S._pon(bpy.context.object, "onda", onda)
    partes = []
    for k in range(6):
        a = 2 * math.pi * k / 6
        partes.append(S.tubo("gota", (0.25 * math.cos(a), 0.25 * math.sin(a), 0), (0.75 * math.cos(a), 0.75 * math.sin(a), 0.8), 0.07, onda))
    corona = S._juntar(partes, "corona", (0, 0, -5))
    corona["sin_choque"] = 1
    n = max(20, int(frames * 0.42))
    for k in range(n):
        en_charco = k % 5 < 3
        f0 = int(-6 + (frames + 6) * k / n)
        if en_charco:
            cx, cy, a, b = CHARCOS[rnd.randrange(len(CHARCOS))]
            t, r = rnd.uniform(0, 6.28), math.sqrt(rnd.random()) * 0.75
            x, y, z, dura, tam, base = cx + a * r * math.cos(t), cy + b * r * math.sin(t), 0.014, 15, rnd.uniform(0.2, 0.34), aro
        else:
            x, y, z, dura, tam, base = rnd.uniform(-2.8, 2.8), rnd.uniform(-3, 2.5), 0.01, 5, rnd.uniform(0.05, 0.08), corona
        o = base.copy()
        bpy.context.collection.objects.link(o)
        o["sin_choque"], o.location = 1, (x, y, z)
        for f, e in ((f0 - 1, 0.0001), (f0, 0.12), (f0 + dura, 1.0), (f0 + dura + 1, 0.0001)):
            o.scale = (tam * e, tam * e, tam * (e if base is corona else 0.35) if e > 0.001 else 0.0001)
            o.keyframe_insert("scale", frame=f)
    for o in (aro, corona):
        o.hide_render = True


def llover(frames: int, fps: int) -> None:
    """La cancha mojada: charcos, gotas, salpicaduras y la luz pareja y fría de un día nublado."""
    fondo = bpy.context.scene.world.node_tree.nodes["Background"]
    fondo.inputs[0].default_value, fondo.inputs[1].default_value = (0.52, 0.6, 0.7, 1), 0.85
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.data.energy *= 0.62
            o.data.color = tuple(0.55 * a + 0.45 * b for a, b in zip(o.data.color, (0.86, 0.93, 1.0)))
        for m in (o.data.materials if o.type == "MESH" else ()):
            if m and m.name.startswith("cancha"):
                m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.42       # pasto mojado: brilla
    agua = _agua()
    for k, c in enumerate(CHARCOS):
        _charco(k, *c).data.materials.append(agua)
    _gotas(frames, fps)
    _salpicar(frames)


def embarrar(act) -> None:
    """Salpicaduras de lodo en medias, short y playera: muchas abajo y casi ninguna arriba. Van pegadas a la tela porque se
    calculan en las coordenadas de la prenda en reposo."""
    for o in act.mallas:
        if o.hide_render or not any(t in o.name for t in ("media", "shoes", "caña", "pants", "jeans", "shirt", "top")):
            continue
        for slot in o.material_slots:
            m = slot.material
            b = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None) if m and m.node_tree else None
            if b is None or m.get("lodo"):
                continue
            m = slot.material = m.copy()
            m["lodo"] = 1
            nt = m.node_tree
            b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
            co, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
            ruido, alto, suma, corte, mezcla = (nt.nodes.new(f"ShaderNode{t}") for t in ("TexNoise", "MapRange", "Math", "MapRange", "Mix"))
            ruido.inputs["Scale"].default_value, ruido.inputs["Detail"].default_value = 42.0, 3.0
            nt.links.new(co.outputs["Object"], ruido.inputs["Vector"])
            nt.links.new(co.outputs["Object"], sep.inputs["Vector"])
            nt.links.new(sep.outputs["Z"], alto.inputs["Value"])
            for n, v in (("From Min", 0.02), ("From Max", 1.15), ("To Min", 0.2), ("To Max", -0.16)):      # metros del actor en reposo
                alto.inputs[n].default_value = v
            nt.links.new(ruido.outputs["Fac"], suma.inputs[0])
            nt.links.new(alto.outputs["Result"], suma.inputs[1])
            nt.links.new(suma.outputs[0], corte.inputs["Value"])
            for n, v in (("From Min", 0.70), ("From Max", 0.73), ("To Min", 0.0), ("To Max", 0.92)):
                corte.inputs[n].default_value = v
            mezcla.data_type = "RGBA"
            nt.links.new(corte.outputs["Result"], mezcla.inputs["Factor"])
            viejo = b.inputs["Base Color"]
            if viejo.links:
                nt.links.new(viejo.links[0].from_socket, mezcla.inputs[6])
            else:
                mezcla.inputs[6].default_value = viejo.default_value
            mezcla.inputs[7].default_value = (0.1, 0.055, 0.026, 1)
            nt.links.new(mezcla.outputs[2], viejo)


# ---------------------------------------------------------------- el zapato y sus tacos

# el perfil de la horma, del talón a la punta: (x, medio ancho, alto del cuero)
HORMA = ((-0.50, 0.075, 0.30), (-0.47, 0.125, 0.40), (-0.40, 0.150, 0.455), (-0.30, 0.158, 0.46), (-0.20, 0.155, 0.43), (-0.10, 0.152, 0.365),
         (0.0, 0.158, 0.305), (0.10, 0.175, 0.255), (0.20, 0.190, 0.222), (0.30, 0.188, 0.198), (0.39, 0.160, 0.172), (0.46, 0.108, 0.135),
         (0.50, 0.045, 0.085))
TACOS = ((0.33, 0.095), (0.33, -0.095), (0.13, 0.11), (0.13, -0.11), (-0.34, 0.085), (-0.34, -0.085))


def zapato(largo: float, cuero, suela, agujeta, tacos_mat=None, boca=None):
    """Zapato de futbol de los cincuenta, con caña al tobillo, puntera cosida y agujetas. La punta va hacia +x y la planta en
    z = 0. Regresa (zapato, tacos): los tacos son piezas aparte para poder atornillarlos."""
    n = 28
    verts, caras = [], []
    for x, a, h in HORMA:
        for k in range(n):
            t = 2 * math.pi * k / n
            c, s = math.cos(t), math.sin(t)
            arriba = max(0.0, s)
            y = a * math.copysign(abs(c) ** 0.72, c) * (1 - 0.42 * arriba ** 1.5 * min(1.0, h / 0.36))
            z = 0.5 * h + 0.5 * h * math.copysign(abs(s) ** (0.85 if s > 0 else 0.5), s)
            verts.append((x * largo, y * largo, z * largo))
    m = len(HORMA)
    for i in range(m - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            caras.append((a, a + n, b + n, b))
    caras += [tuple(range(n)), tuple(reversed(range((m - 1) * n, m * n)))]
    me = bpy.data.meshes.new("zapato")
    me.from_pydata(verts, [], caras)
    me.materials.append(cuero)
    o = bpy.data.objects.new("zapato", me)
    bpy.context.collection.objects.link(o)
    s_ = o.modifiers.new("suave", "SUBSURF")
    s_.levels = s_.render_levels = 2
    for p in me.polygons:
        p.use_smooth = True
    partes = [o]
    L = largo

    def alto_en(x: float) -> float:
        for (x0, _, h0), (x1, _, h1) in zip(HORMA, HORMA[1:]):
            if x0 <= x <= x1:
                return h0 + (h1 - h0) * (x - x0) / (x1 - x0)
        return HORMA[-1][2]
    # la boca del zapato: el borde acolchado y lo oscuro de adentro
    boca_c = [((-0.29 + 0.155 * math.cos(t)) * L, 0.098 * math.sin(t) * L, (0.468 - 0.055 * math.cos(t)) * L) for t in (2 * math.pi * k / 40 for k in range(40))]
    partes.append(M._cuerda(boca_c, 0.02 * L, cuero, cerrada=True))
    bm = bpy.data.meshes.new("boca")
    bm.from_pydata(boca_c, [], [tuple(range(40))])
    bm.materials.append(boca or E.material("lab_boca", (0.02, 0.014, 0.01), 0.9))
    q = bpy.data.objects.new("boca", bm)
    bpy.context.collection.objects.link(q)
    partes.append(q)
    # lengüeta y agujetas en zigzag, sobre el empeine
    for k in range(5):
        x = -0.11 + 0.062 * k
        z, ancho = alto_en(x) + 0.004, 0.062 + 0.006 * k
        partes.append(M._cuerda([(x * L, -ancho * L, (z - 0.022) * L), ((x + 0.012) * L, 0, (z + 0.014) * L), (x * L, ancho * L, (z - 0.022) * L)], 0.0115 * L, agujeta))
    for lado in (-1, 1):                                   # el moño
        lazo = [((-0.125 + 0.05 * math.sin(t)) * L, lado * (0.012 + 0.06 * (1 - math.cos(t))) * L, (0.40 - 0.018 * (1 - math.cos(t))) * L) for t in (2 * math.pi * k / 20 for k in range(21))]
        partes.append(M._cuerda(lazo, 0.010 * L, agujeta))
    # costuras de la puntera
    for x0 in (0.255, 0.275):
        i = next(j for j in range(len(HORMA) - 1) if HORMA[j][0] <= x0 <= HORMA[j + 1][0])
        f = (x0 - HORMA[i][0]) / (HORMA[i + 1][0] - HORMA[i][0])
        a, h = (HORMA[i][q] + (HORMA[i + 1][q] - HORMA[i][q]) * f for q in (1, 2))
        pts = []
        for k in range(21):
            t = math.pi * k / 20
            c, s = math.cos(t), math.sin(t)
            pts.append((x0 * L, (a * math.copysign(abs(c) ** 0.72, c) * (1 - 0.42 * s ** 1.5 * h / 0.36) * 0.985) * L, (0.5 * h + 0.5 * h * s ** 0.85) * 0.985 * L))
        partes.append(M._cuerda(pts, 0.0042 * L, agujeta))
    # la suela: sigue la horma, un poco más ancha
    borde = [(x, a * 1.0) for x, a, _ in HORMA]
    contorno = [(x * L, a * L) for x, a in borde] + [(x * L, -a * L) for x, a in reversed(borde)]
    placa = S._placa("suela", [(x, y) for x, y in contorno], 0.045 * L, suela, 0.012 * L)
    placa.data.transform(__import__("mathutils").Matrix.Rotation(math.radians(-90), 4, "X"))       # de parada a acostada
    placa.location = (0, 0, 0.012 * L)
    partes.append(placa)
    papa = bpy.data.objects.new("zapato_eje", None)
    bpy.context.collection.objects.link(papa)
    for p in partes:
        p.parent, p["sin_choque"] = papa, 1
    lista = []
    if tacos_mat:
        for x, y in TACOS:
            lista.append(taco(L, tacos_mat))
            lista[-1].parent = papa
            lista[-1].location = (x * L, y * L, -0.01 * L)
        for x, y in TACOS:                                   # el casquillo de metal donde entra cada uno
            bpy.ops.mesh.primitive_cylinder_add(radius=0.043 * L, depth=0.014 * L, location=(x * L, y * L, -0.014 * L), vertices=32)
            c = S._pon(bpy.context.object, "casquillo", tacos_mat)
            c.parent = papa
    return papa, lista


def taco(L: float, mat):
    """Un taco con su tornillo: cono de punta plana y, arriba, la rosca que entra en la suela. Su origen es la base."""
    partes = []
    bpy.ops.mesh.primitive_cone_add(radius1=0.026 * L, radius2=0.038 * L, depth=0.085 * L, location=(0, 0, -0.0425 * L), vertices=32)
    partes.append(S._pon(bpy.context.object, "taco", mat))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.041 * L, depth=0.016 * L, location=(0, 0, 0), vertices=6)       # la tuerca
    partes.append(S._pon(bpy.context.object, "tuerca", mat))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012 * L, depth=0.075 * L, location=(0, 0, 0.04 * L), vertices=20)
    partes.append(S._pon(bpy.context.object, "tornillo", mat))
    for k in range(6):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0125 * L, minor_radius=0.003 * L, major_segments=20, minor_segments=6,
                                         location=(0, 0, (0.018 + 0.0105 * k) * L), rotation=(0.1, 0, 0))
        partes.append(S._pon(bpy.context.object, "rosca", mat))
    o = S._juntar(partes, "taco", (0, 0, 0))
    o["sin_choque"] = 1
    return o


def materiales_zapato() -> tuple:
    return (E.material("lab_zapato", (0.022, 0.018, 0.016), 0.3), E.material("lab_zapato_s", (0.30, 0.155, 0.065), 0.5),
            E.material("lab_zapato_a", (0.88, 0.86, 0.8), 0.7), E.material("lab_taco", (0.72, 0.74, 0.78), 0.24, 1.0))


def atornillar(frames: int, fps: int, desde: int = 0) -> dict:
    """De cerca: el zapato de lado, con la planta hacia la cámara, y los tacos que entran girando uno tras otro."""
    L = 3.5
    papa, tacos = zapato(L, *materiales_zapato()[:3], tacos_mat=materiales_zapato()[3])
    base = Vector((0.0, -0.4, 2.75))
    papa.rotation_mode = "XYZ"
    for f in range(1, frames + 1, 3):                        # nada está quieto: se mece
        t = (f - 1) / fps
        papa.location = base + Vector((0, 0, 0.05 * math.sin(1.6 * t)))
        papa.rotation_euler = (math.radians(-48 + 3 * math.sin(0.9 * t)), math.radians(-24 + 3 * math.sin(0.7 * t + 1)), math.radians(6 * math.sin(0.6 * t)))
        for q in ("location", "rotation_euler"):
            papa.keyframe_insert(q, frame=f)
    seg = ((frames - desde) / fps - 0.4) / (len(tacos) + 0.8)
    for k, o in enumerate(tacos):
        pos = o.location.copy()
        f0, f1 = desde + int((0.05 + seg * k) * fps), desde + int((0.05 + seg * (k + 1.7)) * fps)
        for f in range(1, frames + 1, 1):
            if not (f == 1 or f0 - 1 <= f <= f1 + 1):
                continue
            u = _suave((f - f0) / max(1, f1 - f0))
            o.location = pos + Vector((0, 0, -0.30 * L * (1 - u)))
            o.rotation_euler.z = -2 * math.pi * 3.0 * u
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    f = bpy.data.objects.get("foco")
    if f:
        f.location = base
    return {"centro": base}
