"""Escenas 3D del laboratorio (ver sports/lab3d.py): actúan el `dibujo` de la escena en vez de la jugada genérica.

Solo corre si la escena trae `visual["dibujo"]` y ENTY_3D_LAB=1; la producción no pasa ninguna de las dos cosas.
Regresa lo mismo que escena3d.accion ({"ancho", "puntos", …}) o None si el dibujo pide algo que el laboratorio
todavía no sabe hacer: entonces la escena sale con la jugada de siempre.
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Vector

import sports.personaje3d as P
from sports import lab3d

PLATA = (0.75, 0.76, 0.78)
# escena3d corre como `python -m sports.escena3d` (módulo __main__): sus globales (texturas de balones, VERTICAL,
# SUBE_TEXTO…) viven en ese módulo, no en un `import sports.escena3d` nuevo. escena() recibe el módulo que corre.
E = None


# ---------------------------------------------------------------- objetos

def _unir(partes: list, nombre: str):
    for p in partes:
        p.select_set(True)
    bpy.context.view_layer.objects.active = partes[0]
    bpy.ops.object.join()
    o = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)   # el giro de la primera pieza no se hereda
    o.select_set(False)
    o.name = nombre
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def _con_mat(o, m):
    o.data.materials.append(m)
    return o


def cronometro(pos, r: float):
    """Cronómetro de mano: caja plateada, carátula blanca con marcas, dos manecillas y el botón de arriba."""
    x, y, z = pos
    rot = (math.radians(90), 0, 0)
    plata = E.material("lab_plata", PLATA, 0.25, 1.0)
    negro = E.material("lab_negro", (0.02, 0.02, 0.02), 0.4)
    partes = []
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=r * 0.35, location=(x, y, z), rotation=rot, vertices=64)
    partes.append(_con_mat(bpy.context.object, plata))
    bpy.ops.mesh.primitive_cylinder_add(radius=r * 0.86, depth=r * 0.05, location=(x, y - r * 0.18, z), rotation=rot,
                                        vertices=64)
    partes.append(_con_mat(bpy.context.object, E.material("lab_caratula", (0.95, 0.95, 0.93), 0.3)))
    for k in range(12):
        a = 2 * math.pi * k / 12
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + math.sin(a) * r * 0.72, y - r * 0.21, z + math.cos(a) * r * 0.72))
        m = bpy.context.object
        m.scale = (r * 0.03, r * 0.02, r * (0.12 if k % 3 == 0 else 0.07))
        m.rotation_euler = (0, -a, 0)
        partes.append(_con_mat(m, negro))
    for largo, ang, ancho in ((0.62, 0.9, 0.035), (0.42, -1.9, 0.05)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + math.sin(ang) * r * largo / 2, y - r * 0.23,
                                                          z + math.cos(ang) * r * largo / 2))
        m = bpy.context.object
        m.scale = (r * ancho, r * 0.02, r * largo)
        m.rotation_euler = (0, -ang, 0)
        partes.append(_con_mat(m, E.material("lab_aguja", E.RED, 0.4)))
    bpy.ops.mesh.primitive_cylinder_add(radius=r * 0.14, depth=r * 0.3, location=(x, y, z + r * 1.1), vertices=24)
    partes.append(_con_mat(bpy.context.object, plata))
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.2, minor_radius=r * 0.05, location=(x, y, z + r * 1.32),
                                     rotation=rot)
    partes.append(_con_mat(bpy.context.object, plata))
    return _unir(partes, "cronometro")


def antorcha(pos, r: float):
    """Antorcha: mango dorado que se abre hacia arriba y una llama que se mueve (emite luz)."""
    x, y, z = pos
    oro = E.material("lab_oro", (1.0, 0.62, 0.1), 0.25, 1.0)
    bpy.ops.mesh.primitive_cone_add(radius1=r * 0.12, radius2=r * 0.32, depth=r * 2.2, location=(x, y, z), vertices=40)
    mango = _con_mat(bpy.context.object, oro)
    bpy.ops.mesh.primitive_cylinder_add(radius=r * 0.36, depth=r * 0.14, location=(x, y, z + r * 1.1), vertices=40)
    _unir([mango, _con_mat(bpy.context.object, oro)], "antorcha")
    obj = bpy.context.view_layer.objects.get("antorcha")
    llamas = []
    # llama en forma de gota (punta arriba): una capa naranja por fuera y el centro amarillo
    for k, (rad, col, dz, luz) in enumerate(((0.34, (1.0, 0.22, 0.0), 0.5, 2.2), (0.2, (1.0, 0.72, 0.08), 0.45, 3.0))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r * rad, location=(x, y, z + r * (1.1 + dz)), segments=32, ring_count=16)
        ll = bpy.context.object
        ll.name = f"llama{k}"
        for v in ll.data.vertices:
            h = v.co.z / (r * rad)                       # -1 abajo, 1 arriba
            if h > 0:
                k_ = 1 - 0.85 * h ** 1.3
                v.co.x *= k_
                v.co.y *= k_
                v.co.z *= 1 + 1.6 * h
        for pol in ll.data.polygons:
            pol.use_smooth = True
        ll.data.materials.append(E.material(f"lab_llama{k}", col, 0.5, emision=luz))
        ll["sin_choque"] = 1
        ll.parent = obj
        ll.matrix_parent_inverse = obj.matrix_world.inverted()
        llamas.append(ll)
    for f in range(1, 400, 3):    # la llama se mueve (nada está quieto)
        for k, ll in enumerate(llamas):
            ll.scale = (1 + 0.07 * math.sin(f * 0.7 + k), 1 + 0.07 * math.cos(f * 0.6 + k), 1 + 0.12 * math.sin(f * 0.9 + k * 2))
            ll.rotation_euler = (0.06 * math.sin(f * 0.5 + k), 0.06 * math.cos(f * 0.43 + k), 0)
            ll.keyframe_insert("scale", frame=f)
            ll.keyframe_insert("rotation_euler", frame=f)
    return obj


def silbato(pos, r: float):
    """Silbato de árbitro: cámara redonda plateada de lado, boquilla y una argolla con cordón rojo."""
    x, y, z = pos
    plata = E.material("lab_plata_mate", PLATA, 0.35, 0.7)
    bpy.ops.mesh.primitive_cylinder_add(radius=r * 0.5, depth=r * 0.55, location=(x, y, z),
                                        rotation=(math.radians(90), 0, 0), vertices=48)
    a = _con_mat(bpy.context.object, plata)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x + r * 0.62, y, z + r * 0.3))
    b = bpy.context.object
    b.scale = (r * 0.85, r * 0.45, r * 0.32)
    _con_mat(b, plata)
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.16, minor_radius=r * 0.04, location=(x - r * 0.55, y, z + r * 0.4),
                                     rotation=(math.radians(90), 0, 0))
    c = _con_mat(bpy.context.object, plata)
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.5, minor_radius=r * 0.045, location=(x - r * 0.9, y, z + r * 0.75),
                                     rotation=(math.radians(90), math.radians(40), 0))
    d = _con_mat(bpy.context.object, E.material("lab_cordon", E.RED, 0.6))
    o = _unir([a, b, c, d], "silbato")
    o.rotation_euler = (0, 0, math.radians(-25))
    return o


def medalla_suelta(pos, r: float):
    """Medalla de oro de frente, con su listón rojo."""
    x, y, z = pos
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=r * 0.16, location=(x, y, z), rotation=(math.radians(90), 0, 0),
                                        vertices=64)
    m = _con_mat(bpy.context.object, E.material("lab_medalla", (1.0, 0.62, 0.1), 0.22, 1.0))
    bpy.ops.mesh.primitive_cylinder_add(radius=r * 0.7, depth=r * 0.2, location=(x, y - r * 0.02, z),
                                        rotation=(math.radians(90), 0, 0), vertices=64)
    m2 = _con_mat(bpy.context.object, E.material("lab_medalla_c", (1.0, 0.7, 0.2), 0.35, 1.0))
    partes = [m, m2]
    liston = E.material("lab_liston", (0.75, 0.04, 0.04), 0.6)
    for sx in (1, -1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + sx * r * 0.45, y, z + r * 1.6))
        c = bpy.context.object
        c.scale = (r * 0.38, r * 0.06, r * 1.6)
        c.rotation_euler = (0, sx * math.radians(14), 0)
        partes.append(_con_mat(c, liston))
    return _unir(partes, "medalla")


def objeto3d(nombre: str, pos, alto: float):
    """El objeto del dibujo, de `alto` unidades, centrado en `pos`. None si todavía no tiene modelo."""
    if nombre in lab3d.BALONES:
        dep = lab3d.BALONES[nombre]
        r = alto / 2
        o, _ = E.balon(dep, pos, r, nombre=nombre)
        if nombre in ("pelota_tenis_blanca", "pelota_tenis_negra"):
            col = (0.9, 0.9, 0.88) if nombre.endswith("blanca") else (0.03, 0.03, 0.03)
            o.data.materials.clear()
            o.data.materials.append(E.material(nombre, col, 0.7))
        if nombre == "balon_cafe":
            o.data.materials.clear()
            o.data.materials.append(E.material(nombre, (0.32, 0.16, 0.06), 0.55))
        if dep == "hockey":
            o.rotation_euler = (math.radians(70), 0, 0)    # de canto hacia la cámara: se ve que es un disco
        return o
    if nombre == "trofeo":
        return E.trofeo((pos[0], pos[1], pos[2] - alto / 2), alto / 3.2)
    if nombre == "medalla":
        return medalla_suelta(pos, alto * 0.32)
    if nombre == "cronometro":
        return cronometro(pos, alto * 0.42)
    if nombre == "antorcha":
        return antorcha(pos, alto * 0.38)
    if nombre == "silbato":
        return silbato(pos, alto * 0.6)
    return None


PLANOS = {"cronometro", "medalla", "silbato"}   # de canto no se reconocen: se mecen de frente en vez de girar


def girar(o, frames: int, vueltas: float = 0.35, plano: bool = False) -> None:
    """Gira despacio sobre su eje (se ve de varios lados sin marear). Lo plano solo se mece ±20° de frente."""
    rz = o.rotation_euler.z
    if plano:
        for f in range(1, frames + 1, 6):
            o.rotation_euler.z = rz + math.radians(20) * math.sin(2 * math.pi * 0.25 * (f - 1) / 30)
            o.keyframe_insert("rotation_euler", frame=f, index=2)
        return
    for f in (1, frames):
        o.rotation_euler.z = rz + 2 * math.pi * vueltas * (f - 1) / max(1, frames - 1)
        o.keyframe_insert("rotation_euler", frame=f, index=2)
    if o.animation_data and o.animation_data.action:
        for c in E.curvas(o):
            for k in c.keyframe_points:
                k.interpolation = "LINEAR"


def enfocar(punto) -> None:
    """El foco de la cámara (escena3d.escenario lo deja en los personajes) pasa a lo que importa en la escena."""
    f = bpy.data.objects.get("foco")
    if f:
        f.location = punto


def pedestal(x: float, y: float, alto: float, radio: float = 0.75):
    """Columna blanca con un aro turquesa arriba (el aro va por fuera: nunca comparte cara con la columna)."""
    bpy.ops.mesh.primitive_cylinder_add(radius=radio, depth=alto, location=(x, y, alto / 2), vertices=64)
    c = bpy.context.object
    c.name = "pedestal"
    c.data.materials.append(E.material("lab_pedestal", (0.9, 0.9, 0.93), 0.45))
    bev = c.modifiers.new("bisel", "BEVEL")
    bev.width, bev.segments = 0.04, 3
    bpy.ops.mesh.primitive_torus_add(major_radius=radio + 0.01, minor_radius=0.05, location=(x, y, alto - 0.12))
    aro = bpy.context.object
    aro.name = "pedestal_aro"
    aro.data.materials.append(E.material("lab_pedestal_b", E.TURQ, 0.4))
    aro["sin_choque"] = 1
    return c


# ---------------------------------------------------------------- bandera de tela

def bandera_tela(pais: str, tela: str | None, x: float, y: float, alto_asta: float, ancho: float):
    """Asta y tela que ondea con el viento. La onda crece desde el asta (ahí la tela está amarrada)."""
    bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=alto_asta, location=(x, y, alto_asta / 2), vertices=24)
    bpy.context.object.name = "asta"
    bpy.context.object.data.materials.append(E.material("lab_asta", PLATA, 0.3, 1.0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(x, y, alto_asta + 0.08))
    bpy.context.object.data.materials.append(E.material("lab_oro", (1.0, 0.62, 0.1), 0.25, 1.0))
    bpy.context.object.name = "asta_punta"
    alto = ancho * 0.66
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=24, size=1,
                                    location=(x + ancho / 2 + 0.06, y, alto_asta - alto / 2 - 0.1),
                                    rotation=(math.radians(90), 0, 0))
    t = bpy.context.object
    t.name = "tela"
    t.scale = (ancho, alto, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    t["sin_choque"] = 1
    img = Path(tela) if tela else None
    t.data.materials.append(E.material(f"lab_tela_{pais}", (0.9, 0.9, 0.9), 0.75,
                                       imagen=img if img and img.exists() else None))
    grupo = t.vertex_groups.new(name="viento")
    for v in t.data.vertices:
        u = (v.co.x + ancho / 2) / ancho
        grupo.add([v.index], min(1.0, max(0.0, u) * 1.15) ** 1.4, "REPLACE")
    # dos ondas cruzadas (una lenta y larga, otra corta) para que no se vea un vaivén mecánico
    for k, (alto_o, ancho_o, vel, ang) in enumerate(((0.16, 1.4, 0.16, 0.0), (0.06, 0.55, 0.3, 0.6))):
        w = t.modifiers.new(f"onda{k}", "WAVE")
        w.use_normal = True
        w.use_y = False
        w.height, w.width, w.speed = alto_o, ancho_o, vel
        w.narrowness = 1.5
        w.time_offset = -400
        w.vertex_group = "viento"
        w.start_position_x = x - ancho * ang
    s = t.modifiers.new("suave", "SUBSURF")
    s.levels = s.render_levels = 1
    for p in t.data.polygons:
        p.use_smooth = True
    return t


# ---------------------------------------------------------------- gestos

def senalar(p, f0: int, f1: int, fps: int, objetivo: Vector, lado: str | None = None) -> None:
    """Señala `objetivo` (en el mundo) con el brazo estirado: lo levanta en 0.4 s, lo sostiene con un pequeño
    rebote, mira lo que señala y luego a la cámara. El otro brazo cuelga relajado."""
    s = p.s
    base = p.raiz.location.copy()
    if lado is None:
        lado = "l" if objetivo.x > base.x else "r"     # de frente a la cámara, su izquierda está a la derecha del cuadro
    sx = 1 if lado == "l" else -1
    hombro = Vector((sx * 0.22 * s, 0, 0.47 * s))
    reposo = Vector((sx * 0.27 * s, -0.02 * s, 0.03 * s))
    prev = None
    sube = max(1, int(0.4 * fps))
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        e = min(1.0, (f - f0) / sube)
        e = e * e * (3 - 2 * e)
        # el objetivo en coordenadas del torso (de frente a la cámara: x igual, y igual, z desde la cadera)
        rel = objetivo - Vector((base.x, base.y, base.z))
        hacia = (rel - hombro).normalized()
        punta = hombro + hacia * 0.55 * s + Vector((0, 0, 0.012 * s * math.sin(2 * math.pi * 1.2 * t)))
        prev, (eh, ec) = P._brazo_hacia(s, sx, reposo.lerp(punta, e), prev, polo=(sx * 0.6, 0.6, -0.4))
        mira = 1 - min(1.0, max(0.0, (t - 1.0) / 0.4))      # mira lo que señala y luego a la cámara
        giro = math.degrees(math.atan2(rel.x, 1.6)) * 0.6 * mira
        alza = -math.degrees(math.atan2(rel.z - 1.7 * s, 2.0)) * 0.4 * mira
        respira = math.sin(2 * math.pi * 0.4 * t)
        kw = {f"eul_hombro_{lado}": eh, f"eul_codo_{lado}": ec}
        otro = "r" if lado == "l" else "l"
        kw.update({f"brazo_{otro}": 6 + 2 * respira, f"codo_{otro}": 14, f"abre_{otro}": 8})
        p.pose(f, pos=Vector((base.x, base.y, p.base.z + p.alto_cadera)), mira=p.mira0, ladea=-sx * 3 * e,
               inclina=1.5 * respira, cabeza=alza, cabeza_gira=giro, pierna_l=2, pierna_r=-2, abrep_l=-4, abrep_r=-4,
               rodilla_l=4, rodilla_r=4, **kw)


# ---------------------------------------------------------------- la escena

def _cifra(plan: dict, x: float, z: float, fps: int, maximo: float | None = None) -> None:
    c = plan.get("cifra") or {}
    if c.get("valor"):
        E._numero_con_unidad(str(c["valor"]), "", (x, 0.6, E._z(z)), 3.0, fps, maximo)


def escena(plan: dict, deporte: str, frames: int, fps: int, modulo) -> dict | None:
    global E
    E = modulo
    lugar, accion, obj = plan.get("lugar"), plan.get("accion"), plan.get("objeto")
    E.SUBE_TEXTO, E.FONDO_TEXTO = 0.0, 0.6
    if obj and obj not in lab3d.OBJETOS:
        return None
    if lugar == "bandera":
        return _bandera(plan, frames, fps)
    if lugar == "pregunta":
        return _pregunta(plan, deporte, frames, fps)
    if lugar == "objeto":
        return _objeto(plan, deporte, frames, fps)
    if lugar not in lab3d.CANCHAS:
        return None
    if accion == "festejar":
        return _festejo(plan, frames, fps)
    if accion == "senalar":
        return _senala(plan, deporte, frames, fps)
    if accion in ("presentar", "sostiene"):
        return _presenta(plan, deporte, frames, fps)
    return None      # la jugada del deporte de siempre


def _bandera(plan, frames, fps):
    t = bandera_tela(plan.get("pais", ""), plan.get("tela"), -1.55, 1.2, 6.6, 3.4)
    p = P.Personaje("prota", (-2.4, -0.6, 0), 2.1, **P.prota())
    senalar(p, 1, frames, fps, Vector((0.2, 1.2, 4.6)))
    _cifra(plan, 0.0, 8.0, fps)
    puntos = E._orillas(p) + [(-1.6, 1.2, 0.0), (-1.6, 1.2, 6.8), (2.0, 1.2, 6.8), (2.0, 1.2, 3.8)]
    return {"ancho": 2.8, "puntos": puntos, "mira_z": 3.4}


def _pregunta(plan, deporte, frames, fps):
    p = P.Personaje("piensa", (-1.2, 0, 0), 2.4, **P.prota())
    P.pensar(p, 1, frames, fps)
    E._texto_pop("?", (1.5, 1.0, 5.6), 4.2, E.YELLOW, int(0.3 * fps), fps, "pregunta")
    nombre = plan.get("objeto")
    if nombre:
        alto = 0.9 if nombre in lab3d.BALONES else 1.3
        pedestal(1.25, -1.2, 0.9, 0.62)
        o = objeto3d(nombre, (1.25, -1.2, 0.9 + alto / 2 + 0.02), alto)
        if o:
            E.aparecer(o, int(0.2 * fps), fps)
            girar(o, frames, plano=nombre in PLANOS)
    return {"ancho": 2.6, "puntos": E._orillas(p) + [(1.25, -1.2, 0.0), (1.25, -1.2, 2.4)]}


def _objeto(plan, deporte, frames, fps):
    nombre = plan.get("objeto") or lab3d.BALONES.get(deporte) and next(
        k for k, v in lab3d.BALONES.items() if v == E.BALON.get(deporte))
    alto = 1.9 if nombre in lab3d.BALONES else 1.8 if nombre in PLANOS else 2.8
    pedestal(0.0, 0.0, 1.2, 1.1)
    centro = 1.2 + (alto * 0.3 - 0.03 if nombre == "silbato" else alto / 2) + 0.05   # el silbato es más bajo que ancho
    o = objeto3d(nombre or "medalla", (0.0, 0.0, centro), alto)
    if o is None:
        return None
    E.aparecer(o, int(0.15 * fps), fps)
    girar(o, frames, 0.5, plano=nombre in PLANOS)
    enfocar((0.0, 0.0, centro))
    _cifra(plan, 0.0, 6.4, fps)
    return {"ancho": 1.9, "puntos": [(-1.3, 0.0, 0.0), (1.3, 0.0, 0.0), (0.0, 0.0, 1.2 + alto + 0.2)], "mira_z": 2.6}


def _festejo(plan, frames, fps):
    n = max(1, min(3, int(plan.get("grupo") or 1)))
    xs = {1: (0.0,), 2: (-1.3, 1.3), 3: (-2.5, 0.0, 2.5)}[n]
    centro = len(xs) // 2
    puntos = []
    nombre = plan.get("objeto")
    for i, x in enumerate(xs):
        prota = i == centro
        p = P.Personaje(f"fest{i}", (x, 0.5 if not prota else 0.0, 0), 2.1, **(P.prota() if prota else P.otro(i + 1)))
        if prota and nombre in ("trofeo", "antorcha"):
            P.festejar(p, 1, frames, fps, 0.0, 0.8, estilo="trofeo")
            o = objeto3d(nombre, (x, 0, 0), 1.8)
            o["en_mano"] = p.raiz.name.removesuffix("_raiz")
            E._pegar_a_mano(o, p, 1, frames, "r", (0.0, 0, -0.5 if nombre == "trofeo" else 0.2))
            puntos.append((x + 0.3, 0.0, 5.6))
        else:
            P.parado(p, 1 + i * 4, frames, fps, mira=0.0, animo=1.0)
        puntos += E._orillas(p, 1.0)
    _cifra(plan, 0.0, 7.8, fps)
    return {"ancho": 1.6 + 1.3 * (n - 1), "puntos": puntos}


def _senala(plan, deporte, frames, fps):
    """Señala lo que dice la voz: el objeto en su columna, la cifra, o los dos (la cifra arriba del objeto)."""
    p = P.Personaje("senala", (-1.4, 0.0, 0), 2.3, **P.prota())
    nombre = plan.get("objeto")
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    if nombre:
        pedestal(1.4, -0.4, 1.0, 0.7)
        alto = 1.0 if nombre in lab3d.BALONES else 1.5
        o = objeto3d(nombre, (1.4, -0.4, 1.0 + alto / 2 + 0.02), alto)
        E.aparecer(o, int(0.2 * fps), fps)
        girar(o, frames, plano=nombre in PLANOS)
        objetivo = Vector((1.4, -0.4, 1.4 + alto / 2))
        if con_cifra:
            _cifra(plan, 0.9, 6.3, fps, maximo=3.6)
    elif con_cifra:
        _cifra(plan, 1.35, 5.0, fps, maximo=3.4)
        objetivo = Vector((1.3, 0.6, 4.6))
    else:                       # «mira, ahí»: señala la cancha, a lo lejos, y la cámara la deja ver detrás
        objetivo = Vector((3.0, 6.0, 3.2))
    senalar(p, 1, frames, fps, objetivo)
    return {"ancho": 2.6, "puntos": E._orillas(p) + [(2.4, 0.0, 0.0), (2.4, 0.0, 3.0)], "mira_z": 3.0}


def _presenta(plan, deporte, frames, fps):
    nombre = plan.get("objeto") or next((k for k, v in lab3d.BALONES.items() if v == E.BALON.get(deporte)), None)
    if not nombre:
        return None
    if nombre in ("trofeo", "antorcha"):
        return _festejo({**plan, "grupo": 1, "objeto": nombre}, frames, fps)
    radio = 0.42 if nombre in lab3d.BALONES and nombre not in ("pelota_tenis", "pelota_tenis_blanca",
                                                                 "pelota_tenis_negra", "pelota_golf",
                                                                 "pelota_beisbol", "disco") else 0.22
    sitio = (0.0, -0.2)
    p = P.Personaje("presenta", (*sitio, 0), 2.3, mira=0.0, **P.prota())
    ruta = P.presentar(p, 1, frames, fps, sitio, radio, mira=0.0)
    o = objeto3d(nombre, tuple(ruta[1][0]), radio * 2)
    o["en_mano"] = "presenta"
    o.rotation_mode = "XYZ"
    gira = nombre in lab3d.BALONES and nombre != "disco"
    for f in range(1, frames + 1):
        o.location = ruta[f][0]
        if gira:
            o.rotation_euler = ruta[f][1]
        o.keyframe_insert("location", frame=f)
        if gira:
            o.keyframe_insert("rotation_euler", frame=f)
    _cifra(plan, 0.0, 7.4, fps)
    return {"ancho": 1.3, "mira_z": 3.4, "mira_fija": True, "toma": 4, "cerca": 4.5,
            "puntos": [(-1.1, -0.2, 2.0), (1.1, -0.2, 2.0), (0.0, -0.2, 4.9)]}
