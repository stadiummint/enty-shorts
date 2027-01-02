"""De qué está hecha la pista de hielo, en el laboratorio 3D (ver sports/lab3d.py y lab3d.hielo, que lee la voz).

- `sin_pintar`: el hielo es transparente; sin pintura se ve el concreto, y quien habla lo señala.
- `pintar`: le rocían pintura blanca encima, con una barra de boquillas, y detrás va quedando el blanco.
- `disco_en_el_hielo`: el mismo disco negro sobre el concreto y sobre el blanco.
- `alisar` (`accion: maquina`): la máquina con quien la maneja y, detrás, la capa de agua que va dejando, que brilla sobre
  las rayas pintadas y echa vapor. Sin marca ni letras: es un nombre registrado.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

import sports.personaje3d as P
from sports import modelos_lab3d as M
from sports import sets_lab3d as S

E = None
LARGO, ANCHO = 7.4, 3.5                # unidades: 3.2 m por 1.5 m junto a quien la maneja (una de verdad chica mide 3.6 por 1.9)
RUEDA, EJES, VIA = 0.58, (2.25, -1.75), 1.34
ASIENTO = (-1.55, 2.02)                # (x, z) de donde se sienta
VOLANTE, R_VOLANTE = Vector((-0.62, 0.0, 2.90)), 0.40
R_ARO = 0.045
FIN = -4.28                            # la orilla de atrás de la toalla que extiende el agua


# ---------------------------------------------------------------- el hielo sin pintar

def _hielo_claro(nombre: str = "lab_hielo_claro"):
    """Concreto visto a través de una capa de hielo transparente: el gris con sus manchas y sus juntas abajo, y el brillo arriba."""
    m = E.material(nombre, (0.2, 0.2, 0.2), 0.85)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    co, grande, fino, mezcla, ram, junta, resta = (nt.nodes.new(f"ShaderNode{t}") for t in ("TexCoord", "TexNoise", "TexNoise", "Math", "ValToRGB", "TexBrick", "MixRGB"))
    grande.inputs["Scale"].default_value, grande.inputs["Detail"].default_value = 0.55, 5.0
    fino.inputs["Scale"].default_value, fino.inputs["Detail"].default_value = 16.0, 8.0
    mezcla.operation = "MULTIPLY_ADD"
    mezcla.inputs[1].default_value = 0.45
    ram.color_ramp.elements[0].position, ram.color_ramp.elements[0].color = 0.42, (0.055, 0.062, 0.068, 1)
    ram.color_ramp.elements[1].position, ram.color_ramp.elements[1].color = 0.95, (0.21, 0.225, 0.235, 1)
    junta.offset = 0.0
    junta.inputs["Scale"].default_value = 1.0
    junta.inputs["Brick Width"].default_value, junta.inputs["Row Height"].default_value = 6.4, 6.4
    junta.inputs["Mortar Size"].default_value, junta.inputs["Mortar Smooth"].default_value = 0.02, 0.6
    junta.inputs["Color1"].default_value = junta.inputs["Color2"].default_value = (1, 1, 1, 1)
    junta.inputs["Mortar"].default_value = (0.5, 0.5, 0.5, 1)
    resta.blend_type, resta.inputs[0].default_value = "MULTIPLY", 1.0
    for q in (grande, fino, junta):
        nt.links.new(co.outputs["Object"], q.inputs["Vector"])
    nt.links.new(fino.outputs["Fac"], mezcla.inputs[0])
    nt.links.new(grande.outputs["Fac"], mezcla.inputs[2])
    nt.links.new(mezcla.outputs[0], ram.inputs["Fac"])
    nt.links.new(ram.outputs["Color"], resta.inputs[1])
    nt.links.new(junta.outputs["Color"], resta.inputs[2])
    nt.links.new(resta.outputs[0], b.inputs["Base Color"])
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 1.0, 0.24
    b.inputs["Coat Tint"].default_value = (0.82, 0.93, 1.0, 1)
    return m


def concreto(x0: float, x1: float, y0: float, y1: float, z: float = 0.008):
    """El pedazo de pista sin pintar, de esquina a esquina."""
    malla = bpy.data.meshes.new("sin_pintar")
    malla.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new("sin_pintar", malla)
    bpy.context.collection.objects.link(o)
    S._pon(o, "sin_pintar", _hielo_claro())
    o.visible_shadow = False
    return o


ORILLA_BLANCA = 1.9                    # hasta dónde llega el concreto detrás de quien habla: de ahí en adelante ya está pintado


def sin_pintar(plan: dict, frames: int, fps: int, cifra) -> dict:
    """Quien habla está parado en el hielo sin pintar y señala el concreto que se ve abajo; atrás, la pista ya blanca. La cámara
    va alta para que el piso, que es de lo que habla la voz, ocupe medio cuadro."""
    from sports import escena_lab3d as L
    s = 2.1
    concreto(-16, 16, -16, ORILLA_BLANCA)
    p = P.Personaje("prota", (-0.45, 0.35, 0), s, mira=0.12, **P.prota())
    L.senalar(p, 1, frames, fps, Vector((1.3, -1.7, 0.0)), lado="l")
    p.abrigado = True
    if (plan.get("cifra") or {}).get("valor"):
        cifra(0.0, 5.2)
    tomas = [(1, frames, Vector((1.1, -8.4, 6.3)), Vector((0.5, -7.5, 5.7)), Vector((0.12, -0.55, 1.75)), Vector((0.1, -0.5, 1.75)), 34)]
    return {"tomas": tomas, "ancho": 2.4, "toma": 4, "mira_z": 2.2, "cifra_lista": True, "puntos": []}


# ---------------------------------------------------------------- la pintura

def _rocio(s: float):
    """La niebla blanca que sale de las boquillas: un abanico por boquilla, más denso arriba."""
    m = bpy.data.materials.get("lab_rocio")
    if m is None:
        m = E.material("lab_rocio", (0.96, 0.98, 1.0), 1.0, emision=0.25)
        nt = m.node_tree
        co, sep, ram = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange")
        for n, v in (("From Min", 0.0), ("From Max", 1.0), ("To Min", 0.22), ("To Max", 0.7)):
            ram.inputs[n].default_value = v
        nt.links.new(co.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ram.inputs["Value"])
        nt.links.new(ram.outputs["Result"], nt.nodes["Principled BSDF"].inputs["Alpha"])
    return m


def _barra(s: float):
    """La barra de boquillas con la que se pinta: mide y se agarra igual que la pala de limpiar (hockey_lab3d._raspador)."""
    from sports import hockey_lab3d as H
    acero, negro = E.material("lab_barra_a", (0.55, 0.58, 0.62), 0.3, 0.9), E.material("lab_barra_n", (0.02, 0.025, 0.03), 0.5)
    alto = 0.17 * s
    partes = [S.tubo("barra", (-0.28 * s, 0, alto), (0.28 * s, 0, alto), 0.018 * s, acero), S.tubo("mango", (0, 0, alto), (0, 0, H.LARGO_DE_LA_PALA * s), H.R_PALA * s, negro)]
    for k in range(5):
        x = (-0.24 + 0.12 * k) * s
        partes.append(S.tubo("boquilla", (x, 0, alto - 0.045 * s), (x, 0, alto), 0.014 * s, negro))
        bpy.ops.mesh.primitive_cone_add(radius1=0.085 * s, radius2=0.010 * s, depth=alto - 0.045 * s, location=(x, 0, (alto - 0.045 * s) / 2), vertices=28,
                                        end_fill_type="NOTHING")
        partes.append(S._pon(bpy.context.object, "abanico", _rocio(s)))
    o = S._juntar(partes, "barra_pintura", (0, 0, 0))
    o["sin_choque"] = 1
    return o


def _bruma(ancho: float, k: int):
    """La niebla que se levanta donde pega la pintura."""
    bolas = []
    for j in range(7):
        x = (j - 3) / 6
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=20, ring_count=12, location=(x * ancho, -0.05 * ancho * (j % 2), 0.05 * ancho))
        q = bpy.context.object
        q.scale = (0.13 * ancho, 0.10 * ancho, 0.06 * ancho)
        bolas.append(q)
    m = _tenue("lab_bruma", 0.14)
    for q in bolas:
        q.data.materials.append(m)
    o = S._juntar(bolas, "bruma", (0, 0, 0))
    o["sin_choque"], o.visible_shadow = 1, False
    return o


def _blanco_fresco():
    """La pintura recién rociada: blanca y mojada, con la orilla difuminada."""
    m = E.material("lab_pintura", (0.90, 0.92, 0.94), 0.22)
    nt = m.node_tree
    co, sep, lados, ram = (nt.nodes.new(f"ShaderNode{t}") for t in ("TexCoord", "SeparateXYZ", "Math", "MapRange"))
    lados.operation = "PINGPONG"
    lados.inputs[1].default_value = 0.5
    for n, v in (("From Min", 0.0), ("From Max", 0.07), ("To Min", 0.0), ("To Max", 0.97)):
        ram.inputs[n].default_value = v
    nt.links.new(co.outputs["UV"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], lados.inputs[0])
    nt.links.new(lados.outputs[0], ram.inputs["Value"])
    nt.links.new(ram.outputs["Result"], nt.nodes["Principled BSDF"].inputs["Alpha"])
    return m


def pintar(plan: dict, frames: int, fps: int, cifra) -> dict:
    """«Encima le rocían pintura blanca»: las mismas tres personas que limpian el hielo a mano (hockey_lab3d.limpiar), con la
    barra de boquillas en lugar de la pala, el concreto adelante y el blanco que va quedando detrás de cada una."""
    from sports import hockey_lab3d as H
    cambia = {"_nevar": lambda largo: concreto(-22, 22, -22, 22), "_raspador": _barra, "_monton": _bruma, "_hielo_limpio": _blanco_fresco}
    de_antes = {n: getattr(H, n) for n in cambia}
    try:
        for n, f in cambia.items():
            setattr(H, n, f)
        r = H.limpiar(plan, frames, fps, cifra)
    finally:
        for n, f in de_antes.items():
            setattr(H, n, f)
    if not (plan.get("cifra") or {}).get("valor"):               # más alta: se ve cuánto piso llevan pintado
        r["tomas"] = [(1, frames, Vector((1.6, -9.6, 6.6)), Vector((0.9, -9.3, 5.6)), Vector((0.0, 1.0, 1.55)), Vector((0.0, 0.0, 1.75)), 33)]
    return r


# ---------------------------------------------------------------- el disco sobre el blanco

def _disco(nombre: str, r: float):
    """El disco de hockey: caras planas, orilla redondeada y el grabado del canto (liso y redondeado parecía una bala de cañón)."""
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=r * 0.667, location=(0, 0, 0), vertices=96)
    o = S._pon(bpy.context.object, nombre, E.material("lab_disco", (0.012, 0.012, 0.014), 0.42))
    b = o.modifiers.new("bisel", "BEVEL")
    b.width, b.segments, b.limit_method = 0.07 * r, 4, "ANGLE"
    canto = E.material("lab_disco_canto", (0.022, 0.022, 0.025), 0.75)
    for k in range(72):
        a = 2 * math.pi * k / 72
        q = S.caja("grabado", (1.0 * r * math.cos(a), 1.0 * r * math.sin(a), 0), (0.018 * r, 0.035 * r, 0.36 * r), canto, 0.0,
                   rot=(math.radians(28 if k % 2 else -28), 0, a))
        q.parent = o
    o["a_cuadro"] = "objeto"
    return o


def disco_en_el_hielo(plan: dict, frames: int, fps: int, cifra) -> dict:
    """El mismo disco dos veces: arriba sobre el hielo sin pintar, donde se pierde contra el concreto, y abajo sobre el blanco."""
    r = 0.62
    concreto(-16, 16, -0.55, 20)
    for i, (x, y) in enumerate(((0.55, 0.85), (-0.35, -2.05))):
        o = _disco(f"disco{i}", r)
        lado = 1 if i else -1
        for f in range(1, frames + 1):
            t = (f - 1) / fps
            llega = 1.0 - math.exp(-2.1 * (t + 0.55))            # entra deslizándose, se va frenando y sigue girando
            o.location = (x - lado * 4.2 * (1 - llega) + lado * 0.05 * t, y, 0.334 * r + 0.012)
            o.rotation_euler = (0, 0, lado * (2.6 * llega + 0.35 * t))
            for c in ("location", "rotation_euler"):
                o.keyframe_insert(c, frame=f)
    if (plan.get("cifra") or {}).get("valor"):
        cifra(0.0, 3.2)
    tomas = [(1, frames, Vector((0.7, -7.3, 6.8)), Vector((0.1, -6.3, 6.0)), Vector((0.05, -0.65, 0.0)), Vector((0.05, -0.68, 0.0)), 36)]
    return {"tomas": tomas, "ancho": 2.2, "toma": 4, "mira_z": 1.0, "cifra_lista": True, "puntos": []}


# ---------------------------------------------------------------- la máquina

def _tenue(nombre: str, densa: float):
    """Vapor o niebla: se ve en el centro y se deshace en la orilla."""
    m = bpy.data.materials.get(nombre)
    if m is not None:
        return m
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.9, 0.95, 1.0, 1), 1.0
    capa, ram = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMapRange")
    capa.inputs["Blend"].default_value = 0.35
    for n, v in (("From Min", 0.0), ("From Max", 0.75), ("To Min", densa), ("To Max", 0.0)):
        ram.inputs[n].default_value = v
    nt.links.new(capa.outputs["Facing"], ram.inputs["Value"])
    nt.links.new(ram.outputs["Result"], b.inputs["Alpha"])
    return m


def _lisas(partes: list) -> list:
    for o in partes:
        o["sin_choque"] = 1
    return partes


def modelo():
    """La máquina, con el frente hacia +x y el piso en z = 0. Regresa (padre, ruedas)."""
    papa = bpy.data.objects.new("maquina", None)
    bpy.context.collection.objects.link(papa)
    rojo = E.material("lab_maq_rojo", (0.62, 0.035, 0.02), 0.28, 0.1)
    crema = E.material("lab_maq_crema", (0.86, 0.82, 0.72), 0.35)
    negro, hule = E.material("lab_maq_negro", (0.02, 0.022, 0.026), 0.5), E.material("lab_maq_hule", (0.016, 0.016, 0.018), 0.8)
    acero = E.material("lab_maq_acero", (0.62, 0.65, 0.7), 0.28, 0.9)
    tela = E.material("lab_maq_toalla", (0.05, 0.16, 0.42), 0.95)
    luz = E.material("lab_maq_luz", (1.0, 0.93, 0.76), 0.2, emision=3.0)
    nieve = E.material("lab_maq_nieve", (0.93, 0.96, 1.0), 0.95)
    p = []
    # chasis y la tolva donde guarda la nieve que raspa, con la nariz inclinada
    p.append(S.caja("maq_chasis", (0.0, 0, 0.80), (7.0, 2.1, 0.42), negro, 0.06))
    p.append(S._placa("maq_tolva", [(-0.05, 0.98), (3.28, 0.98), (3.62, 1.35), (3.44, 2.62), (3.2, 2.86), (0.12, 2.86), (-0.05, 2.7)], 2.9, rojo, 0.10))
    p.append(S._placa("maq_franja", [(0.02, 1.62), (3.60, 1.62), (3.56, 1.92), (0.02, 1.92)], 2.93, crema, 0.012))
    p.append(S.caja("maq_boca", (1.62, 0, 2.87), (3.0, 2.62, 0.10), negro, 0.03))
    p.append(M._piel([M._bola((0.7 + 0.62 * k, 0.35 * (-1) ** k, 2.78), (0.62, 0.95, 0.24)) for k in range(4)], 1.2, nieve, 3))
    # parrilla, defensa y faros
    for k in range(5):
        p.append(S.caja("maq_parrilla", (3.60 - 0.018 * k, 0, 1.13 + 0.085 * k), (0.05, 1.25, 0.035), acero, 0.01))
    p.append(S.caja("maq_defensa", (3.62, 0, 0.78), (0.2, 2.7, 0.26), negro, 0.07))
    for sy in (-1, 1):
        for radio, x, mat in ((0.215, 3.50, acero), (0.175, 3.535, luz)):
            bpy.ops.mesh.primitive_cylinder_add(radius=radio, depth=0.1, location=(x, sy * 1.02, 2.26), rotation=(0, math.radians(82), 0), vertices=40)
            p.append(S._pon(bpy.context.object, "maq_faro", mat))
    # atrás: motor, piso de quien maneja, asiento, tablero y barandal
    p.append(S._placa("maq_motor", [(-3.25, 0.98), (-0.02, 0.98), (-0.02, 1.62), (-2.25, 1.62), (-2.42, 1.9), (-3.05, 1.9), (-3.25, 1.7)], 2.7, rojo, 0.08))
    p.append(S.caja("maq_piso", (-1.0, 0, 1.63), (1.9, 2.3, 0.05), negro, 0.015))
    p.append(S.caja("maq_base_asiento", (ASIENTO[0], 0, 1.78), (0.66, 0.72, 0.3), negro, 0.05))
    p.append(S.caja("maq_asiento", (ASIENTO[0], 0, ASIENTO[1] - 0.06), (0.86, 0.9, 0.16), hule, 0.07))
    p.append(S.caja("maq_respaldo", (ASIENTO[0] - 0.47, 0, ASIENTO[1] + 0.42), (0.15, 0.88, 0.8), hule, 0.07, rot=(0, math.radians(-9), 0)))
    p.append(S.caja("maq_tablero", (-0.06, 0, 2.64), (0.24, 1.5, 0.5), negro, 0.06))
    p.append(S.tubo("maq_columna", (-0.1, 0, 2.5), VOLANTE - Vector((0.02, 0, 0.02)), 0.045, acero))
    inclina = Matrix.Rotation(math.radians(-32), 4, "Y")
    bpy.ops.mesh.primitive_torus_add(major_radius=R_VOLANTE, minor_radius=R_ARO, location=VOLANTE, rotation=(0, math.radians(-32), 0),
                                     major_segments=56, minor_segments=14)
    p.append(S._pon(bpy.context.object, "maq_volante", hule))
    for a in (90, 210, 330):
        q = inclina @ Vector((R_VOLANTE * math.cos(math.radians(a)), R_VOLANTE * math.sin(math.radians(a)), 0))
        p.append(S.tubo("maq_rayo", VOLANTE, VOLANTE + q, 0.024, acero))
    for sy in (-1, 1):
        y = sy * 1.18
        p.append(M._cuerda([(-3.0, y, 1.85), (-2.95, y, 2.55), (-2.2, y, 2.62), (-1.95, y, 1.65)], 0.035, acero))
    # el patín de atrás: raspa, extiende el agua con la toalla y lleva sus brazos
    p.append(S._placa("maq_patin", [(-4.05, 0.05), (-2.95, 0.05), (-2.95, 0.42), (-3.2, 0.66), (-3.9, 0.66), (-4.05, 0.5)], ANCHO, acero, 0.05))
    p.append(S.caja("maq_patin_filo", (-3.5, 0, 0.40), (1.16, ANCHO + 0.03, 0.09), rojo, 0.02))
    p.append(S.caja("maq_toalla", (FIN + 0.15, 0, 0.055), (0.42, ANCHO - 0.1, 0.075), tela, 0.03))
    for sy in (-1, 1):
        p.append(S.tubo("maq_brazo", (-2.3, sy * 0.85, 1.0), (-3.45, sy * 0.85, 0.62), 0.06, acero))
    ruedas = []
    for x in EJES:
        for sy in (-1, 1):
            q = []
            bpy.ops.mesh.primitive_cylinder_add(radius=RUEDA, depth=0.42, location=(0, 0, 0), rotation=(math.radians(90), 0, 0), vertices=56)
            llanta = S._pon(bpy.context.object, "llanta", hule)
            b = llanta.modifiers.new("bisel", "BEVEL")
            b.width, b.segments = 0.09, 4
            q.append(llanta)
            for radio, hondo, mat in ((0.34, 0.45, crema), (0.12, 0.49, acero)):
                bpy.ops.mesh.primitive_cylinder_add(radius=radio, depth=hondo, location=(0, 0, 0), rotation=(math.radians(90), 0, 0), vertices=40)
                q.append(S._pon(bpy.context.object, "rin", mat))
            for k in range(6):                                   # tornillos: se ve que gira
                a = math.radians(60 * k)
                bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.485, location=(0.23 * math.cos(a), 0, 0.23 * math.sin(a)),
                                                    rotation=(math.radians(90), 0, 0), vertices=10)
                q.append(S._pon(bpy.context.object, "tornillo", acero))
            r = S._juntar(q, "maq_rueda", (x, sy * VIA, RUEDA), suave=False)
            ruedas.append(r)
            sal = S._placa("maq_salpicadera", [(x + 0.76 * math.cos(math.radians(a)), RUEDA + 0.76 * math.sin(math.radians(a))) for a in range(8, 173, 12)]
                           + [(x + 0.69 * math.cos(math.radians(a)), RUEDA + 0.69 * math.sin(math.radians(a))) for a in range(172, 7, -12)], 0.5, negro, 0.015, sy * VIA)
            p.append(sal)
    for o in _lisas(p) + ruedas:
        o["sin_choque"] = 1
        o.parent = papa
    return papa, ruedas


def _agua():
    """La capa de agua recién puesta: casi un espejo, que deja ver el hielo pintado, y se desvanece en las orillas de los lados."""
    m = E.material("lab_agua_hielo", (0.10, 0.24, 0.34), 0.03)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Alpha"].default_value = 0.42
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = S._pon(bpy.context.object, "agua_hielo", m)
    o.data.transform(Matrix.Translation((-0.5, 0, 0)))           # crece hacia atrás desde la toalla
    o.visible_shadow = False
    return o


def _vapor(papa) -> list:
    """El agua va caliente: sube un vapor tenue de la toalla."""
    m = _tenue("lab_vapor", 0.16)
    out = []
    for k in range(9):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, segments=24, ring_count=16)
        o = S._pon(bpy.context.object, "vapor", m)
        for q in o.data.polygons:
            q.use_smooth = True
        o.parent, o.visible_shadow = papa, False
        out.append(o)
    return out


def _maneja(p, f: int, base: Vector, giro: float, t: float, volante: float) -> dict:
    """Sentado, con las dos manos en el volante; a ratos voltea a ver cómo va quedando y luego a la cámara."""
    s = p.s
    cadera = Vector((ASIENTO[0], 0, ASIENTO[1] + 0.12 * s))
    a = {}
    for lado in "lr":                                            # los pies en el piso de la máquina, frente al asiento
        linea, ab, dob = P._ik(p.muslo_l, p.pierna_l, 0.50 * s, cadera.z - 0.04 * s - (1.66 + 0.035 * s))
        muslo = linea + ab
        a.update({f"pierna_{lado}": math.degrees(muslo), f"rodilla_{lado}": math.degrees(dob), f"tobillo_{lado}": math.degrees(dob - muslo), f"abrep_{lado}": -7})
    inclina = 9 + 0.8 * math.sin(2.1 * t)
    al_torso = (Matrix.Rotation(math.pi / 2, 3, "Z") @ Matrix.Rotation(math.radians(inclina), 3, "X")).transposed()
    puntos = {}
    for lado, sx in (("l", 1), ("r", -1)):
        q = math.radians(sx * 52) + volante                      # a las diez y diez
        c = VOLANTE + Matrix.Rotation(math.radians(-32), 3, "Y") @ Vector((R_VOLANTE * math.cos(q), R_VOLANTE * math.sin(q), 0))
        puntos[lado] = c
        _, (a[f"eul_hombro_{lado}"], a[f"eul_codo_{lado}"]) = P._brazo_hacia(s, sx, al_torso @ (c + Vector((-0.06 * s, 0, 0.03 * s)) - cadera), None,
                                                                               polo=(sx * 0.7, 0.35, -0.6))
    p.pose(f, pos=base + Matrix.Rotation(giro, 3, "Z") @ cadera, mira=giro + math.pi / 2, inclina=inclina, cabeza=2 + 2 * math.sin(1.7 * t),
           cabeza_gira=-22 - 16 * math.sin(0.9 * t), **a)
    return puntos


def alisar(plan: dict, frames: int, fps: int, cifra) -> dict:
    """La máquina viene hacia la cámara y, en la segunda toma, se va y se ve desde atrás la capa de agua que deja sobre el hielo pintado."""
    from sports import futbol_lab3d as F
    from sports import hockey_lab3d as H
    s, dura = 2.1, frames / fps
    H._nevar(40.0)
    papa, ruedas = modelo()
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    corte = int(0.46 * frames) if dura >= 3.6 and not con_cifra else frames
    rapidez = min(2.0, 9.0 / dura)
    p = P.Personaje("maneja", (0, 0, 0), s, mira=0.0, **P.prota())
    p.cara_actor, p.abrigado = "amable", True
    agua, vapor = _agua(), _vapor(papa)
    rutas = {"l": {}, "r": {}}
    donde = {}
    # primero viene hacia la cámara y a la derecha; en la segunda toma se va hacia la tribuna y deja el agua de este lado
    viene, se_va = (-math.pi / 2 + 0.42, Vector((-1.0, 3.6, 0)), 1), (math.pi / 2 - 0.42, Vector((-0.6, 0.6, 0)), corte + 1)
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        giro, sale, desde = viene if f <= corte else se_va
        va = Vector((math.cos(giro), math.sin(giro), 0))
        gira_z = Matrix.Rotation(giro, 3, "Z")
        base = donde[f] = sale + va * rapidez * (f - desde) / fps
        papa.location, papa.rotation_euler = base + Vector((0, 0, 0.006 * math.sin(17 * t))), (0, 0, giro)
        for c in ("location", "rotation_euler"):
            papa.keyframe_insert(c, frame=f)
        for r in ruedas:
            r.rotation_euler = (0, rapidez * t / RUEDA, 0)
            r.keyframe_insert("rotation_euler", frame=f)
        q = _maneja(p, f, base, giro, t, 0.10 * math.sin(1.3 * t))
        for lado in "lr":
            rutas[lado][f] = (base + gira_z @ q[lado], gira_z)
        agua.location, agua.rotation_euler = base + va * (FIN + 0.05) + Vector((0, 0, 0.021)), (0, 0, giro)
        agua.scale = (14.0 + rapidez * t, ANCHO - 0.12, 1)
        for c in ("location", "scale", "rotation_euler"):
            agua.keyframe_insert(c, frame=f)
        for k, v in enumerate(vapor):
            u = (t * 0.55 + k / len(vapor)) % 1.0
            v.location = (FIN - 0.1 - 1.5 * u, (k % 3 - 1) * 1.05 + 0.2 * math.sin(3 * t + k), 0.12 + 1.15 * u)
            v.scale = (0.45 + 1.3 * u,) * 2 + (0.35 + 0.9 * u,) if u < 0.93 else (0.001,) * 3
            for c in ("location", "scale"):
                v.keyframe_insert(c, frame=f)
    p.agarres = [{"ruta": rutas[lado], "r": R_ARO, "manos": {lado: ((-0.42, 0, 0.9), (0.9, 0, 0.42))}, "polos": {lado: (sx * 0.55, 0.35, -0.75)},
                  "dedos": "manubrio"} for lado, sx in (("l", 1), ("r", -1))]
    if con_cifra:
        cifra(0.0, 5.6)

    def toma(f0, f1, ini, fin, mira0, mira1, lente):
        return (f0, f1, donde[f0] + ini, donde[f1] + fin, donde[f0] + mira0, donde[f1] + mira1, lente)
    tomas = [toma(1, corte, Vector((0.9, -12.4, 4.8)), Vector((-0.2, -11.8, 4.1)), Vector((0.45, 0, 2.0)), Vector((0.45, 0, 2.0)), 33)]
    if corte < frames:
        tomas.append(toma(corte + 1, frames, Vector((0.9, -13.4, 4.4)), Vector((0.2, -12.8, 3.9)), Vector((-0.5, -2.2, 1.5)), Vector((-0.5, -2.2, 1.5)), 33))
        F.cortes([corte + 1], frames)
    return {"tomas": tomas, "ancho": 2.7, "toma": 4, "mira_z": 2.4, "cifra_lista": True, "puntos": []}
