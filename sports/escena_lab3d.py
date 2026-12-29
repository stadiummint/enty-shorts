"""Escenas 3D del laboratorio (ver sports/lab3d.py): actúan el `dibujo` de la escena en vez de la jugada genérica.

Solo corre si la escena trae `visual["dibujo"]` y ENTY_3D_LAB=1; la producción no pasa ninguna de las dos cosas.
Regresa lo mismo que escena3d.accion ({"ancho", "puntos", …}) o None si el dibujo pide algo que el laboratorio
todavía no sabe hacer: entonces la escena sale con la jugada de siempre.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

import sports.personaje3d as P
from sports import actuacion_lab3d as A
from sports import ciclismo_lab3d as C
from sports import tenis_lab3d as N
from sports import fichas_lab3d as K
from sports import futbol_lab3d as F
from sports import lab3d
from sports import lanzar_lab3d as L
from sports import lluvia_lab3d as Q
from sports import alberca_lab3d as W
from sports import trofeos_lab3d as T
from sports import hockey_lab3d as H
from sports import modelos_lab3d as M
from sports import reparto_lab3d as X
from sports import ropa_lab3d as R
from sports import sedes_lab3d
from sports import sets_lab3d as S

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


def _estrella(x: float, y: float, z: float, r: float, grueso: float):
    """Estrella de cinco puntas en relieve, de frente a la cámara."""
    pts = [((r if k % 2 == 0 else r * 0.45) * math.sin(math.pi * k / 5), (r if k % 2 == 0 else r * 0.45) * math.cos(math.pi * k / 5))
           for k in range(10)]
    n = len(pts)
    verts = [(a, -grueso, b) for a, b in pts] + [(a, grueso, b) for a, b in pts] + [(0, -grueso * 1.9, 0)]
    caras = [(k, (k + 1) % n, 2 * n) for k in range(n)] + [(k, k + n, (k + 1) % n + n, (k + 1) % n) for k in range(n)]
    m = bpy.data.meshes.new("estrella")
    m.from_pydata(verts, [], caras)
    o = bpy.data.objects.new("estrella", m)
    bpy.context.collection.objects.link(o)
    o.location = (x, y, z)
    return o


def _liston(x: float, y: float, z: float, r: float):
    """Listón cerrado que sale de la argolla, se abre como si colgara de un cuello y se une arriba: una cinta plana,
    de frente, con la franja blanca del centro."""
    ancho, n = r * 0.17, 72
    centro = []
    for k in range(n):
        a = 2 * math.pi * k / n
        abre = 0.5 - 0.5 * math.cos(a)                      # 0 en la argolla, 1 arriba
        centro.append(Vector((0.74 * r * math.sin(a) * (0.35 + 0.65 * abre ** 0.6), 0, r * (1.2 + 1.85 * abre))))
    m = bpy.data.meshes.new("liston")
    verts, caras = [], []
    for k, c in enumerate(centro):
        t = (centro[(k + 1) % n] - centro[k - 1]).normalized()
        lado = Vector((t.z, 0, -t.x))
        verts += [tuple(c + lado * ancho * q) for q in (-1, -0.3, 0.3, 1)]
    for k in range(n):
        a, b = 4 * k, 4 * ((k + 1) % n)
        caras += [(a + q, b + q, b + q + 1, a + q + 1) for q in range(3)]
    m.from_pydata(verts, [], caras)
    m.materials.append(E.material("lab_liston", (0.55, 0.008, 0.012), 0.6))
    m.materials.append(E.material("lab_liston_b", (0.85, 0.85, 0.85), 0.6))
    for q, pol in enumerate(m.polygons):
        pol.material_index = 1 if q % 3 == 1 else 0
    o = bpy.data.objects.new("liston", m)
    bpy.context.collection.objects.link(o)
    o.location = (x, y, z)
    g = o.modifiers.new("grueso", "SOLIDIFY")
    g.thickness, g.offset = r * 0.05, 0
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    o.select_set(False)
    return o


def medalla_suelta(pos, r: float, liston: bool = True):
    """Medalla de oro de frente: canto con borde, estrella en relieve, argolla y su listón rojo completo (antes eran
    dos tiras cortadas en el aire). Sin `liston` cuando va entre las manos: le taparía la cara a quien la enseña."""
    x, y, z = pos
    de_frente = (math.radians(90), 0, 0)
    oro = E.material("lab_medalla", (1.0, 0.62, 0.1), 0.22, 1.0)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=r * 0.14, location=(x, y, z), rotation=de_frente, vertices=64)
    partes = [_con_mat(bpy.context.object, oro)]
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.93, minor_radius=r * 0.09, location=(x, y - r * 0.05, z),
                                     rotation=de_frente, major_segments=64)
    partes.append(_con_mat(bpy.context.object, oro))
    # el campo de esmalte azul: oro sobre oro, la estrella se perdía entre los reflejos
    bpy.ops.mesh.primitive_cylinder_add(radius=r * 0.8, depth=r * 0.02, location=(x, y - r * 0.075, z), rotation=de_frente, vertices=64)
    partes.append(_con_mat(bpy.context.object, E.material("lab_esmalte", (0.008, 0.035, 0.17), 0.35)))
    partes.append(_con_mat(_estrella(x, y - r * 0.1, z, r * 0.7, r * 0.06), E.material("lab_medalla_c", (1.0, 0.66, 0.16), 0.28, 1.0)))
    if liston:
        bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.15, minor_radius=r * 0.045, location=(x, y, z + r * 1.1))
        partes.append(_con_mat(bpy.context.object, oro))
        partes.append(_liston(x, y, z, r))
    return _unir(partes, "medalla")


def _agujetas(balon, r: float) -> None:
    """Las dos cintas blancas y las agujetas del balón de americano (un ovoide de semiejes r, 0.62r, 0.62r)."""
    blanco = E.material("lab_agujeta", (0.92, 0.92, 0.9), 0.6)
    corto = 0.62 * r
    partes = []
    for sx in (1, -1):
        x = sx * 0.66 * r
        bpy.ops.mesh.primitive_torus_add(major_radius=corto * math.sqrt(1 - 0.66 ** 2), minor_radius=0.035 * r,
                                         location=balon.location + Vector((x, 0, 0)), rotation=(0, math.radians(90), 0),
                                         major_segments=48)
        partes.append(_con_mat(bpy.context.object, blanco))
    a = math.radians(38)                                    # en la cara que ve la cámara, arriba del centro
    dir_ = Vector((0, -math.cos(a), math.sin(a)))
    piezas = [(0.0, (0.52, 0.03, 0.03))] + [(k * 0.095, (0.03, 0.03, 0.2)) for k in range(-2, 3)]
    for x, esc in piezas:
        bpy.ops.mesh.primitive_cube_add(size=1, location=balon.location + Vector((x * r, 0, 0))
                                        + dir_ * corto * math.sqrt(1 - x * x) * 1.01, rotation=(-a, 0, 0))
        c = bpy.context.object
        c.scale = tuple(e * r for e in esc)
        partes.append(_con_mat(c, blanco))
    bpy.context.view_layer.update()
    for q in partes:
        q["sin_choque"] = 1
        q.parent = balon
        q.matrix_parent_inverse = balon.matrix_world.inverted()


PINTADO: dict = {}                      # lo que ya trae pintado el plan: la portada del periódico y la tela de la bandera suelta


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
            o.data.materials.append(M.cuero(E))
        if nombre in ("balon_azteca", "balon_tango"):
            o.data.materials.clear()
            o.data.materials.append(E.material(f"m_futbol_{nombre}", rough=0.4, imagen=F.texturas_triadas(E.TEX, nombre == "balon_azteca")))
        if dep == "golf" and r > 0.15:
            S.hoyuelos(o, r)
        if dep == "americano":                 # de lado y con sus cintas y agujetas: liso y parado parecía un huevo
            o.rotation_euler = (0, 0, 0)
            _agujetas(o, r)
            o.rotation_euler = (math.radians(-6), math.radians(-9), math.radians(-12))
        if dep == "hockey":
            o.rotation_euler = (math.radians(70), 0, 0)    # de canto hacia la cámara: se ve que es un disco
        return o
    if nombre == "trofeo":
        return E.trofeo((pos[0], pos[1], pos[2] - alto / 2), alto / 3.2)
    if nombre == "medalla":
        r = alto / 4.25                     # la medalla abajo y el listón arriba: juntos miden `alto`
        return medalla_suelta((pos[0], pos[1], pos[2] - alto / 2 + r), r)
    if nombre == "cronometro":
        return cronometro(pos, alto * 0.42)
    if nombre == "antorcha":
        return antorcha(pos, alto * 0.38)
    if nombre == "silbato":
        return silbato(pos, alto * 0.6)
    if nombre == "guantes_boxeo":
        return S.guantes_boxeo(pos, alto)
    if nombre == "goggles":
        return R.goggles(E, pos, alto)
    if nombre == "home":
        return S.home(pos, alto)
    if nombre == "canasta":
        return S.canasta_chica(pos, alto)
    if nombre in ("camiseta_amarilla", "camiseta_lunares"):
        return S.camiseta(pos, alto, nombre.endswith("lunares"), P.ROPA == "ciclismo")
    if nombre == "raqueta":
        return N.raqueta(alto, pos)
    if nombre == "jabalina":                   # parada en diagonal, con la punta hacia arriba
        o = L.jabalina(alto, pos)
        o.rotation_euler = (0, math.radians(-62), 0)
        return o
    if nombre in M.OBJETOS:
        return M.objeto(nombre, pos, alto)
    if nombre in T.OBJETOS:
        return T.objeto(nombre, pos, alto)
    if nombre == "periodico":
        return T.periodico(pos, alto, PINTADO.get("portada"))
    if nombre.startswith("bandera_"):
        return T.bandera_mesa(pos, alto, PINTADO.get("tela_objeto"))
    return None


# de canto no se reconocen (el balón de americano, de punta, parecía un barril): se mecen de frente en vez de girar
PLANOS = {"cronometro", "medalla", "silbato", "balon_americano", "guantes_boxeo", "goggles", "home", "canasta", "camiseta_amarilla", "camiseta_lunares", "raqueta", "jabalina", "periodico", "bota_oro", "jarra_clarete", *M.OBJETOS}
# cuánto hay del centro a la base, en partes de `alto` (lo demás mide `alto` de arriba a abajo)
MEDIO = {"silbato": 0.3, "balon_americano": 0.33, "guantes_boxeo": 0.48, "goggles": 0.23, "camiseta_amarilla": 0.4, "camiseta_lunares": 0.4, "jabalina": 0.45, **M.MEDIO}


def sobre(nombre: str, x: float, y: float, base: float, alto: float):
    """El objeto apoyado en `base` (una columna, una mesa): ni flota ni se hunde. Regresa (objeto, altura de su centro)."""
    z = base + alto * MEDIO.get(nombre, 0.5) + 0.01
    return objeto3d(nombre, (x, y, z), alto), z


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

def _sostiene_senal(t: float, dura: float) -> float:
    """Cuánto está levantado el brazo que señala (0 a 1): señala, a los dos segundos lo recoge mientras le habla a la cámara
    y vuelve a señalar (cinco segundos con el brazo tieso parecían una foto). Termina siempre señalando."""
    e = _suave(t / 0.4)
    k = 2.3
    while k + 1.5 < dura:
        e *= 1 - 0.62 * _suave((t - k) / 0.35) * (1 - _suave((t - k - 0.8) / 0.4))
        k += 2.9
    return e


def senalar(p, f0: int, f1: int, fps: int, objetivo: Vector, lado: str | None = None, balon: float = 0.0) -> None:
    """Señala `objetivo` (en el mundo) con el brazo estirado, con un pequeño rebote, mira lo que señala y luego a la cámara.
    El otro brazo cuelga relajado o, con `balon` (su radio), lo lleva bajo el brazo."""
    s = p.s
    base = p.raiz.location.copy()
    if lado is None:
        lado = "l" if objetivo.x > base.x else "r"     # de frente a la cámara, su izquierda está a la derecha del cuadro
    sx = 1 if lado == "l" else -1
    p.dedos_actor = {lado: "senala", "r" if lado == "l" else "l": "relajada"}
    p.cara_actor = "amable"
    hombro = Vector((sx * 0.22 * s, 0, 0.47 * s))
    reposo = Vector((sx * 0.27 * s, -0.02 * s, 0.03 * s))
    prev = previo_b = None
    dura = (f1 - f0) / fps
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        e = _sostiene_senal(t, dura)
        # el objetivo en coordenadas del torso (de frente a la cámara: x igual, y igual, z desde la cadera)
        rel = objetivo - Vector((base.x, base.y, base.z))
        hacia = (rel - hombro).normalized()
        punta = hombro + hacia * 0.55 * s + Vector((0, 0, 0.012 * s * math.sin(2 * math.pi * 1.2 * t)))
        prev, (eh, ec) = P._brazo_hacia(s, sx, reposo.lerp(punta, e), prev, polo=(sx * 0.6, 0.6, -0.4))
        mira = 1 - _suave((t - 1.0) / 0.4)                  # mira lo que señala, luego a la cámara, y otra vez
        if t > 3.3:
            mira = _suave((t - 3.3) / 0.35) * (1 - _suave((t - 4.4) / 0.4))
        giro = math.degrees(math.atan2(rel.x, 1.6)) * 0.6 * mira
        alza = -math.degrees(math.atan2(rel.z - 1.7 * s, 2.0)) * 0.4 * mira
        respira = math.sin(2 * math.pi * 0.4 * t)
        kw = {f"eul_hombro_{lado}": eh, f"eul_codo_{lado}": ec}
        otro = "r" if lado == "l" else "l"
        if balon:
            toca = Vector((-sx * (0.165 * s + 2.05 * balon), -0.08 * s, 0.17 * s))
            previo_b, (kw[f"eul_hombro_{otro}"], kw[f"eul_codo_{otro}"]) = P._brazo_hacia(s, -sx, toca, previo_b, polo=(-sx * 0.9, 0.9, -0.1))
        else:
            kw.update({f"brazo_{otro}": 6 + 2 * respira + 14 * (1 - e) * min(1.0, t), f"codo_{otro}": 14 + 30 * (1 - e) * min(1.0, t), f"abre_{otro}": 8})
        p.pose(f, pos=Vector((base.x, base.y, p.base.z + p.alto_cadera)), mira=p.mira0, ladea=-sx * 3 * e,
               inclina=1.5 * respira, cabeza=alza, cabeza_gira=giro, pierna_l=2, pierna_r=-2, abrep_l=-4, abrep_r=-4,
               rodilla_l=4, rodilla_r=4, **kw)


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pensar(p, f0: int, f1: int, fps: int) -> None:
    """La pose de pensar con las medidas del actor: el puño debajo de la barbilla y la otra mano bajo el codo. La de
    personaje3d está medida en el muñeco, que tiene el cuello más alto: al actor la mano le tapaba la boca."""
    s, pos0 = p.s, p.raiz.location.copy()
    bajo = (-0.10 if "prota" in FICHAS else 0.055) * s if P.CON_ACTOR else 0.0      # Snow tiene el cuello más largo que Rain
    pr = pl = None
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        e = _suave(t / 0.45)
        golpe = 0.008 * s * max(0.0, math.sin(2 * math.pi * 2.6 * t)) if 0.9 < t < 1.9 else 0.0
        puno = Vector((-0.035 * s, -0.235 * s, 0.47 * s - bajo + golpe))
        codo = Vector((-0.07 * s, -0.215 * s, 0.17 * s))
        pr, (hr, cr) = P._brazo_hacia(s, -1, Vector((-0.27 * s, -0.02 * s, 0.03 * s)).lerp(puno, e), pr, polo=(-0.35, -0.35, -0.9))
        pl, (hl, cl) = P._brazo_hacia(s, 1, Vector((0.27 * s, -0.02 * s, 0.03 * s)).lerp(codo, e), pl, polo=(0.8, 0.1, -0.6))
        busca, peso = math.sin(2 * math.pi * 0.35 * t), math.sin(2 * math.pi * 0.25 * t)
        p.pose(f, pos=Vector((pos0.x + 0.012 * s * peso, pos0.y, p.base.z + p.alto_cadera - 0.006 * s)),
               eul_hombro_r=hr, eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cl,
               cabeza=(-7 - 4 * busca) * e, cabeza_gira=(12 + 10 * busca) * e, ladea=(3 + 2 * peso) * e,
               inclina=(4 - 4.5 * math.cos(2 * math.pi * 0.28 * t)) * e,          # se acerca y se aleja mientras piensa
               pierna_l=2, pierna_r=-2, abrep_l=-4, abrep_r=-4, rodilla_l=4 + 4 * max(0, peso), rodilla_r=4 + 4 * max(0, -peso))


def coser(p, f0: int, f1: int, fps: int, centro: Vector, radio: float, fase: float, aguja: bool) -> None:
    """Trabaja una pieza que está en la mesa (`centro`, en el mundo): la izquierda la detiene y la derecha cose (jala el
    hilo hacia arriba y regresa) o, sin `aguja`, la pule en círculos. Mira la pieza y de vez en cuando a la cámara."""
    s, base = p.s, p.raiz.location.copy()
    pr = pl = None
    hilo = None
    if aguja:
        hilo = S.tubo("hilo", (0, 0, 0), (0, 0, 1), 0.012, E.material("lab_hilo", (0.75, 0.02, 0.02), 0.6))
        punta = S.tubo("aguja", (0, 0, -0.14), (0, 0, 0.14), 0.016, E.material("lab_aguja_c", PLATA, 0.2, 1.0))
    p.dedos_actor, p.cara_actor = {"l": "agarra", "r": "agarra"}, "amable"
    inc = 9.0
    al_torso = Matrix.Rotation(math.radians(-inc), 3, "X")
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps + fase
        ciclo = (t % 1.5) / 1.5
        jala = _suave(ciclo / 0.4) * (1 - _suave((ciclo - 0.55) / 0.4))
        if aguja:
            mano = centro + Vector((-radio * 0.55 - 0.16 * s * jala, -0.02 * s, radio * 0.55 + (0.05 + 0.17 * jala) * s))
        else:
            mano = centro + Vector((-radio * 0.75 + 0.03 * s * math.cos(5 * t), -0.05 * s, 0.06 * s + 0.035 * s * math.sin(5 * t)))
        detiene = centro + Vector((radio * 0.98 + 0.035 * s, -0.01 * s, 0.03 * s))
        raiz = Vector((base.x, base.y, p.base.z + p.alto_cadera))
        pr, (hr, cr) = P._brazo_hacia(s, -1, al_torso @ (mano - raiz), pr, polo=(-0.8, 0.3, -0.5))
        pl, (hl, cl) = P._brazo_hacia(s, 1, al_torso @ (detiene - raiz), pl, polo=(0.8, 0.3, -0.5))
        alza = _suave((math.sin(2 * math.pi * 0.22 * t + 2.2) - 0.35) / 0.4)          # levanta la vista
        p.pose(f, pos=raiz, mira=p.mira0, inclina=inc, cabeza=18 - 20 * alza, cabeza_gira=-5 + 4 * math.sin(t),
               eul_hombro_r=hr, eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cl, pierna_l=2, pierna_r=2, abrep_l=-4, abrep_r=-4,
               rodilla_l=4, rodilla_r=4)
        if aguja:
            a, b = centro + Vector((-radio * 0.3, -radio * 0.35, radio * 0.45)), mano + Vector((0.0, -0.1 * s, -0.02 * s))
            punta.location = b
            punta.rotation_quaternion = hilo.rotation_quaternion = (b - a).to_track_quat("Z", "Y")
            hilo.location, hilo.scale = (a + b) / 2, (1, 1, max(0.05, (b - a).length))
            for o, que in ((punta, "location"), (punta, "rotation_quaternion"), (hilo, "location"), (hilo, "scale"),
                           (hilo, "rotation_quaternion")):
                o.keyframe_insert(que, frame=f)


# ---------------------------------------------------------------- estadio, playera y superficie (antes de armar la escena)

TORRES = (0.08, 0.29, 0.5, 0.71, 0.92)       # dónde van los reflectores, en partes del ancho del telón
PISO = 1734                                  # fila del telón donde está el piso (z = 0)
LAMPARAS = [True]                            # si el telón de esta escena lleva reflectores (lo decide preparar)
DE_DIA = [False]                             # si la escena es a pleno sol (lo decide preparar)
DE_CIVIL = ("taller", "fabrica", "imprenta")      # cuartos donde la gente va vestida de calle
BAJO_TECHO = {"gimnasio", "alberca", "hielo"}
AL_AIRE = {"golf", "ciclismo"}               # sin gradas: el fondo son lomas y árboles


def preparar(plan: dict, deporte: str, campo_png, modulo):
    """Lo que el dibujo cambia antes de armar la escena: el color de la playera del protagonista, la superficie de la
    cancha de tenis y el fondo. Regresa la imagen de la cancha (la misma, u otra repintada)."""
    global E
    E = S.E = F.E = C.E = N.E = Q.E = W.E = H.E = modulo
    E._TEX["futbol"] = F.texturas_balon(E.TEX)[0]
    if lab3d.es_tiro(plan, deporte) and not (plan.get("cifra") or {}).get("valor") and (plan.get("porteria") or plan.get("desde")):
        campo_png = F.pasto(campo_png)
    color = lab3d.PLAYERAS.get(plan.get("camiseta"))
    if color:
        P.EQUIPOS[:] = [tuple(e) for e in P.EQUIPOS]
        mio = P.PROTA.get(deporte, P.PROTA["general"])[0]
        antes = P.EQUIPOS[mio]
        for k, (playera, short) in enumerate(P.EQUIPOS):     # nadie más lleva la playera del protagonista
            if k != mio and sum(abs(a - b) for a, b in zip(playera, color)) < 0.35:
                P.EQUIPOS[k] = antes
        blanco = plan["camiseta"] == "blanco"         # en tenis, de blanco es de pies a cabeza (Wimbledon)
        P.EQUIPOS[mio] = (color, antes[1] if not blanco else (0.9, 0.9, 0.9) if deporte == "tenis" else (0.02, 0.05, 0.15))
    sede = sedes_lab3d.ficha(plan)
    dentro = sede and (sede["lugar"] in BAJO_TECHO)
    DE_DIA[0] = plan.get("noche", deporte not in AL_AIRE) is False and not dentro and plan.get("lugar") not in {"playa", "lodo", *DE_CIVIL, *BAJO_TECHO}
    # detrás del número (o del signo de pregunta) no va ningún reflector: brillaba más que el dato y se le encimaba
    mojado = plan.get("lugar") == "lodo"
    LAMPARAS[0] = not sede and not mojado and plan.get("noche", True) and not (plan.get("cifra") or plan.get("titulo") or plan.get("marcador") or plan.get("lugar") == "pregunta")
    en_playa = plan.get("lugar") == "playa"
    if en_playa:
        campo_png = M.arena(E.TEX / "arena.png", deporte == "voleibol")
    if mojado and campo_png:
        campo_png = Q.cancha(campo_png, E.TEX)
    fondo = M.fondo_playa(PISO) if en_playa else Q.nublar(fondo_lab("futbol", False)) if mojado else sedes_lab3d.telon(plan["sede"], plan.get("noche")) if sede else fondo_lab(deporte, plan.get("noche", deporte not in AL_AIRE), LAMPARAS[0])
    fondo.save(E.TEX / f"tribuna_{deporte}.png")
    # las carreras se filman con gradas en tira: el mismo fondo y su espejo, para que al repetirse no haya costura
    from PIL import Image, ImageOps
    w = int(E.MOSAICO_GRADAS * 50)
    pedazo = fondo.crop((1000, PISO - int(E.ALTO_GRADAS * 100), 1000 + w, PISO))
    tira = Image.new("RGB", (2 * w, pedazo.height))
    tira.paste(pedazo, (0, 0))
    tira.paste(ImageOps.mirror(pedazo), (w, 0))
    for k in range(3):
        tira.save(E.TEX / f"gradas_{deporte}_{k}.png")
    if campo_png and deporte == "tenis" and plan.get("superficie") in lab3d.SUPERFICIES:
        return _repintar(campo_png, *lab3d.SUPERFICIES[plan["superficie"]])
    return campo_png


def _repintar(campo_png, cancha: tuple, alrededor: tuple) -> Path:
    """La cancha azul de tenis en pasto (Wimbledon) o arcilla; las líneas blancas se quedan."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(campo_png).convert("RGB")).astype("int16")
    blanco = np.array((235, 240, 245))
    out = a.copy()
    azul = a[..., 2] > a[..., 1]
    for zona, viejo, nuevo in ((azul, (40, 90, 170), cancha), (~azul, (40, 120, 90), alrededor)):
        # cuánto de línea blanca tiene cada pixel (el rojo sube de 40 a 235): así las orillas siguen suaves
        k = ((a[..., :1] - viejo[0]) / (235 - viejo[0])).clip(0, 1)
        out[zona] = ((1 - k) * np.array(nuevo) + k * blanco)[zona]
    destino = E.TEX / "cancha_superficie.png"
    Image.fromarray(out.astype("uint8")).save(destino)
    return destino


def fondo_lab(deporte: str, noche: bool = True, lamparas: bool = True):
    """Telón del laboratorio. Las gradas de siempre eran filas de puntos de colores (la crítica del 21 dic: «parece papel
    tapiz»); aquí hay público con cabeza, hombros y brazos, barandal, techo y reflectores. 100 px = 1 unidad del
    mundo y el piso queda en la fila `PISO` (escena3d.escenario cuelga la imagen de z = -5 a z = 17)."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 4400, 2244
    rnd = random.Random(7)                          # el mismo público en todas las escenas del video
    arriba, abajo = ((7, 12, 34), (30, 44, 92)) if noche else ((70, 140, 215), (190, 222, 240))
    im = Image.new("RGB", (1, H))
    for y in range(H):
        k = min(1.0, y / PISO)
        im.putpixel((0, y), tuple(int(a + (b - a) * k) for a, b in zip(arriba, abajo)))
    im = im.resize((W, H))
    d = ImageDraw.Draw(im)
    if deporte in AL_AIRE:
        lomas = (((24, 50, 66), (20, 58, 52), (18, 66, 44)) if noche else ((120, 170, 160), (86, 150, 104), (62, 128, 74)))
        for n, col in enumerate(lomas):
            base, amp = PISO - 520 + n * 170, 110 - 25 * n
            d.polygon([(0, H)] + [(x, base + amp * math.sin(x / (430 + 90 * n) + n * 2) + 30 * math.sin(x / 170 + n))
                                  for x in range(0, W + 40, 40)] + [(W, H)], fill=col)
            for _ in range(46):                     # árboles redondos, más grandes los de adelante
                x, r = rnd.randint(0, W), rnd.randint(28, 46) + 16 * n
                y = base + amp * math.sin(x / (430 + 90 * n) + n * 2) + 30 * math.sin(x / 170 + n)
                d.rectangle((x - r * 0.12, y - r * 0.4, x + r * 0.12, y + r * 0.6), fill=(52, 36, 30))
                hoja = tuple(int(c * (0.72 + 0.3 * rnd.random())) for c in col)
                for dx, dy, e in ((-0.5, -0.8, 0.8), (0.5, -0.8, 0.8), (0, -1.3, 0.95)):
                    d.ellipse((x + dx * r - r * e, y + dy * r - r * e, x + dx * r + r * e, y + dy * r + r * e), fill=hoja)
        return im
    ropa = [(214, 76, 66), (236, 178, 60), (52, 150, 128), (70, 112, 200), (225, 225, 228), (130, 88, 170), (232, 128, 58),
            (60, 66, 92)]
    piel = [(238, 190, 150), (205, 150, 108), (150, 100, 66), (98, 64, 42), (246, 210, 176)]
    pelo = [(30, 24, 22), (70, 44, 26), (150, 104, 50), (20, 18, 20)]
    filas, alto_fila, primera = 13, 58, PISO - 135
    for n in reversed(range(filas)):                # de atrás hacia adelante: cada fila tapa las piernas de la otra
        y = primera - n * alto_fila
        luz = (0.62 if noche else 0.92) - 0.03 * n
        d.rectangle((0, y - 6, W, y + alto_fila + 20), fill=tuple(int(c * luz) for c in (44, 50, 84)))
        x = -30 + (n % 2) * 27
        while x < W + 30:
            if rnd.random() < 0.93:
                cx, r = x + rnd.uniform(-5, 5), 14.5
                cy = y - 44 + rnd.uniform(-5, 4)
                gris = lambda c: sum(c) / 3                         # noqa: E731
                # apagados y hacia el azul de la noche: el público acompaña, no compite con el protagonista
                tono = lambda c: tuple(int((v * 0.55 + gris(c) * 0.3 + az * 0.15) * luz) for v, az in zip(c, (60, 80, 150)))  # noqa: E731
                r_, p_ = tono(rnd.choice(ropa)), tono(rnd.choice(piel))
                if rnd.random() < 0.16:              # unos cuantos con los brazos arriba
                    for sx in (-1, 1):
                        d.line((cx + sx * 17, cy + 28, cx + sx * 25, cy - 24), fill=r_, width=9)
                        d.ellipse((cx + sx * 25 - 6, cy - 34, cx + sx * 25 + 6, cy - 22), fill=p_)
                d.rounded_rectangle((cx - 22, cy + 15, cx + 22, cy + 80), radius=14, fill=r_)
                d.ellipse((cx - r, cy - r * 1.15, cx + r, cy + r * 1.15), fill=tono(rnd.choice(pelo)))
                d.ellipse((cx - r * 0.82, cy - r * 0.6, cx + r * 0.82, cy + r * 1.12), fill=p_)
            x += 54
    d.rectangle((0, PISO - 128, W, PISO + 40), fill=(20, 28, 62) if noche else (34, 52, 104))      # barda de la cancha
    d.rectangle((0, PISO - 128, W, PISO - 114), fill=(30, 178, 150))
    for x in range(0, W, 400):
        d.rectangle((x, PISO - 114, x + 5, PISO + 40), fill=(12, 18, 44))
    techo = primera - filas * alto_fila - 40
    d.rectangle((0, techo - 34, W, techo + 10), fill=(16, 20, 44) if noche else (92, 104, 132))    # visera del techo
    im = im.filter(ImageFilter.GaussianBlur(5))
    if noche and lamparas:
        brillo = Image.new("RGB", (W // 8, H // 8))                                                # halo de los reflectores
        b = ImageDraw.Draw(brillo)
        torres = [W * k for k in TORRES]
        for x in torres:
            b.ellipse((x / 8 - 42, (techo - 290) / 8 - 18, x / 8 + 42, (techo - 290) / 8 + 18), fill=(120, 140, 190))
        from PIL import ImageChops
        im = ImageChops.screen(im, brillo.filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.BICUBIC))
        d = ImageDraw.Draw(im)
        for x in torres:
            d.rectangle((x - 9, techo - 250, x + 9, techo - 30), fill=(24, 30, 58))
            d.rounded_rectangle((x - 150, techo - 350, x + 150, techo - 230), radius=12, fill=(24, 30, 58))
            for i in range(6):
                for j in range(2):
                    d.ellipse((x - 140 + i * 48, techo - 340 + j * 52, x - 100 + i * 48, techo - 296 + j * 52), fill=(255, 250, 232))
    return im


def vestir_actores(plan: dict, deporte: str, cuadros: list, salida: Path) -> None:
    """Lo que se viste y se actúa cuando los personajes ya están armados: el uniforme del deporte, el pelo, la gorra y los
    goggles de los nadadores, el número, las manos que agarran, los gestos y el parpadeo."""
    con_actor = [p for p in P.PERSONAJES if getattr(p, "actor", None)]
    sc = bpy.context.scene
    frames, fps = sc.frame_end, sc.render.fps
    if plan.get("lugar") in DE_CIVIL:       # quien trabaja va de pantalón, no con el uniforme del deporte
        deporte = "general"
    corriendo = bool(bpy.data.objects.get("mundo"))
    medido = []
    for i, p in enumerate(con_actor):
        act = p.actor
        playera = P.EQUIPOS[p.equipo % len(P.EQUIPOS)][0]
        ficha = getattr(act, "ficha", None)                    # con ficha ya viene vestido (fichas_lab3d.uniforme)
        if not ficha:
            if not getattr(p, "traje_entero", False):
                R.tela_de_equipo(act, playera)
            if plan.get("lugar") not in DE_CIVIL and not getattr(p, "de_largo", False):
                R.de_corto(act, deporte)
            if deporte in R.DE_TENIS or plan.get("lugar") in DE_CIVIL:
                R.tenis(E, act, playera, plan.get("lugar") in DE_CIVIL or deporte not in R.SHORTS)
            if deporte == "futbol" or plan.get("lugar") == "estadio" and deporte != "americano":
                R.uniforme_futbol(E, act, playera, getattr(p, "guantes", False))
        if deporte == "natacion":
            act.de_nadador()
            R.gorra(act, E.material(f"lab_gorra{min(i, 1)}", ((0.72, 0.03, 0.05), (0.9, 0.9, 0.92))[min(i, 1)], 0.35))
            if plan.get("objeto") == "goggles" and plan.get("lugar") == "alberca":
                R.ponerse_goggles(E, act)
        elif getattr(p, "casco", False):
            C.casco(act, playera, E.material("lab_casco_c", (0.012, 0.013, 0.016), 0.6))
            R.mangas(act, E.material("lab_manga_" + "_".join(f"{c:.2f}" for c in playera), playera, 0.6))
        elif ficha:
            pass
        elif i == 0 and plan.get("pelo") == "corto":
            R.pelo_corto(act)
        elif not corriendo and act.nombre == "rain":      # en las carreras el viento la lleva estirada hacia atrás
            act.colgar_cola(cuadros)
        if corriendo and plan.get("accion") in lab3d.JUGADA and deporte in ("atletismo", "general") and not getattr(p, "gestos", None):
            A.gestos(act, [(1, frames, {"l": "puno", "r": "puno"})])        # corría con las manos abiertas, como quien pide algo
        if plan.get("lugar") == "lodo":
            Q.embarrar(act)
        A.gestos(act, getattr(p, "gestos", []))
        for ag in getattr(p, "agarres", []):                 # algo delgado (manubrio, raqueta): la mano se cierra sobre él
            suyos = [f for f in cuadros if f in ag["ruta"]]
            A.agarrar(act, ag["ruta"], ag["r"], ag["manos"], suyos, ag.get("polos"))
            A.gestos(act, [(suyos[0], suyos[-1], {lado: ag["dedos"] for lado in ag["manos"]})] if suyos else [])
        if getattr(p, "soltar", None):                       # después de lanzar, la mano se abre
            A.gestos(act, [(*p.soltar, {"r": "relajada"})])
        if getattr(p, "guante_puesto", False):
            L.poner_guante(p, act, cuadros)
        ag = getattr(p, "agarre", None)
        if ag:
            suyos = [f for f in cuadros if f in ag["ruta"]]
            A.agarrar(act, ag["ruta"], ag["r"], ag["manos"], suyos, ag.get("polos"))
            for f in sorted({suyos[0], suyos[len(suyos) // 2], suyos[-1]} if suyos else ()):
                sc.frame_set(f)
                hondo, tocan = A.hondura(act, ag["ruta"][f][0], ag["r"])
                medido.append({"cuadro": f, "hondura": round(hondo / ag["r"], 3), "vertices_que_tocan": tocan})
        A.caras(act, getattr(p, "caras", []), fps)
        if deporte != "natacion":
            A.parpadear(act, frames, fps, 0.6 * i)
    poner_numero(plan)
    if bpy.data.objects.get("haz"):                       # la cámara va dentro del agua
        W.teñir(frames)
    F.aplicar_tomas(frames, True)
    if medido:                                            # la mano toca el balón y no entra (MANO_TRASPASA en CALIDAD.md)
        salida.mkdir(parents=True, exist_ok=True)
        (salida / "agarre.json").write_text(json.dumps(medido), encoding="utf-8")
        for m in medido:
            if m["hondura"] > TOPE_MANO or not m["vertices_que_tocan"]:
                print(f"   ✗ MANO_TRASPASA {m}", flush=True)
            else:
                print(f"   ✓ la mano toca el balón sin entrar {m}", flush=True)


TOPE_MANO = 0.06                        # lo que puede hundirse la yema en el balón, en partes de su radio


def antes_de_revisar(frames: int) -> None:
    F.aplicar_tomas(frames, False)


def camaras(cam, r: dict, frames: int) -> None:
    """Los cortes de la escena, si trae `tomas`, y el telón corrido para que ninguna lámpara quede detrás de la marca."""
    if r.get("tomas"):
        F.camara(cam, r["tomas"])
    F.coser_balones()
    if P.ROPA != "natacion":                     # los nadadores (gorra, goggles, sin tenis) solo están hechos con Rain
        X.repartir(P.PERSONAJES, FICHAS)
    despejar_marca(frames, [t[:2] for t in r.get("tomas") or [(1, frames)]])


MARCA = (0.03, 0.05, 0.24, 0.115)       # dónde va la marca Enty Sports en el cuadro (de 0 a 1: izquierda, arriba, derecha, abajo)


def _lamparas(dx: float = 0.0) -> list:
    """Las cajas de los reflectores pintados en el telón (fondo_lab), en el mundo: (x0, x1, z0, z1)."""
    if not LAMPARAS[0]:
        return []
    techo = PISO - 135 - 13 * 58 - 40
    return [(4400 * k / 100 - 22 - 1.6 + dx, 4400 * k / 100 - 22 + 1.6 + dx, (PISO - techo + 220) / 100, (PISO - techo + 360) / 100)
            for k in TORRES]


def _tapa_marca_en(dx: float) -> bool:
    for x0, x1, z0, z1 in _lamparas(dx):
        esq = [_ver((x, 8.6, z)) for x in (x0, x1) for z in (z0, z1)]
        xs, ys = [e[0] for e in esq], [e[1] for e in esq]
        if min(xs) < MARCA[2] and max(xs) > MARCA[0] and min(ys) < MARCA[3] and max(ys) > MARCA[1]:
            return True
    return False


def _tapa_marca(dx: float | None, cuadros: list) -> bool:
    """¿Alguna lámpara queda detrás de la marca con el telón corrido `dx`? (None = donde está en cada cuadro)."""
    for f in cuadros:
        bpy.context.scene.frame_set(f)
        if _tapa_marca_en(_telon().location.x if dx is None else dx):
            return True
    return False


def _telon():
    return next((o for o in bpy.data.objects if o.type == "MESH" and any(m and m.name.startswith("tribuna") for m in o.data.materials)), None)


def _muestras(f0: int, f1: int) -> list:
    return sorted({*range(f0, f1 + 1, max(1, (f1 - f0) // 10)), f1})


def despejar_marca(frames: int, tomas: list) -> None:
    """Corre el telón de cada toma lo menos posible para que ninguna lámpara quede detrás de la marca. Si la cámara se mueve
    tanto que no hay un lugar fijo, el telón va de uno a otro durante la toma (está lejos y desenfocado: no se nota)."""
    telon = _telon()
    if telon is None or not E.VERTICAL:
        return
    sc, paso, lejos = bpy.context.scene, 0.4, 13                    # hasta 5.2: media separación entre lámparas
    for f0, f1 in tomas:
        cuadros = _muestras(f0, f1)
        libre = {}
        for f in cuadros:
            sc.frame_set(f)
            libre[f] = {k for k in range(-lejos, lejos + 1) if not _tapa_marca_en(k * paso)}

        costo, viene = {k: 0.05 * abs(k) for k in libre[cuadros[0]]}, []      # el camino que menos mueve el telón
        for f in cuadros[1:]:
            sig = {k: min(((c + abs(k - j), j) for j, c in costo.items() if abs(k - j) <= 3), default=None) for k in libre[f]}
            sig = {k: v for k, v in sig.items() if v}
            viene.append({k: j for k, (_, j) in sig.items()})
            costo = {k: c for k, (c, _) in sig.items()}
        if not costo:                                               # no hay por dónde: donde menos tiempo la tape
            quieto = max(range(-lejos, lejos + 1), key=lambda k: (sum(k in v for v in libre.values()), -abs(k)))
            camino = [quieto] * len(cuadros)
        else:
            camino = [min(costo, key=costo.get)]
            for v in reversed(viene):
                camino.insert(0, v[camino[0]])
        for f, k in zip(cuadros, camino):
            telon.location.x = k * paso
            telon.keyframe_insert("location", frame=f)
    if telon.animation_data:
        for c in E.curvas(telon):
            for k in c.keyframe_points:
                k.interpolation = "LINEAR"
    sc.frame_set(1)


def poner_numero(plan: dict) -> None:
    """El número de la playera (campo `numero`) en el pecho y la espalda del protagonista, pegado a la tela del actor
    (o del muñeco) para que siga su forma."""
    for i, p in enumerate(P.PERSONAJES):
        f = getattr(getattr(p, "actor", None), "ficha", None)
        if f:                                    # el de su ficha, del color de su uniforme (hay equipos sin número)
            u = f["uniforme"]
            if f.get("numero") and u.get("numero") and u.get("tipo", "playera") in ("playera", "beisbol", "tirantes"):
                _dorsal(p, str(f["numero"]), K.lineal(u["numero"]), 1.45)
        elif i == 0 and plan.get("numero"):
            claro = sum(P.EQUIPOS[p.equipo % len(P.EQUIPOS)][0]) > 1.6
            _dorsal(p, str(plan["numero"]), (0.02, 0.04, 0.12) if claro else (0.95, 0.95, 0.95))


def _dorsal(p, txt: str, color: tuple, grande: float = 1.0) -> None:
    import bmesh
    s = p.s
    actor = getattr(p, "actor", None)
    tela = actor.malla("playera") if actor else None
    tela = tela or bpy.data.objects[f"{p.raiz.name.removesuffix('_raiz')}_tronco"]
    mat = E.material("lab_dorsal", color, 0.6)
    for lado, atras in (("pecho", 0), ("espalda", 1)):
        c = bpy.data.curves.new(f"dorsal_{lado}", "FONT")
        c.body, c.font, c.size = txt, bpy.data.fonts.load(str(E.FONT)), (0.2 if atras else 0.15) * s * grande
        c.align_x = c.align_y = "CENTER"
        o = bpy.data.objects.new(f"dorsal_{lado}", c)
        bpy.context.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.convert(target="MESH")
        o.select_set(False)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        for _ in range(3):                                      # más vértices: se acomoda a la curva del pecho
            bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.02 * s], cuts=1)
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(o.data)
        bm.free()
        o.data.materials.append(mat)
        o["sin_choque"] = 1
        o.parent = p.torso
        o.location = (0, (0.32 if atras else -0.32) * s, (0.3 if atras else 0.29) * s)
        o.rotation_euler = (math.radians(90), 0, math.pi * atras)
        w = o.modifiers.new("tela", "SHRINKWRAP")
        w.target, w.wrap_method = tela, "PROJECT"
        w.use_project_z, w.use_negative_direction, w.use_positive_direction = True, True, False
        w.offset, w.project_limit = 0.006 * s, 0.6 * s


# ---------------------------------------------------------------- la palabra de la cifra

ALTO_PALABRA, AIRE = 0.62, 0.2        # alto del renglón y su separación del número, en unidades del mundo
ETIQUETA: dict = {}                   # dónde quedó el renglón: {"pos": Vector, "abajo": z}


def _numero_abajo() -> tuple | None:
    """(objetos, x del centro, y, z de abajo, z de arriba) del número grande ya colocado, con su unidad si trae."""
    objs = [o for o in bpy.data.objects if o.get("texto") and o.name.split(".")[0] in ("numero", "unidad", "tablero")]
    if not objs:
        return None
    cajas = [E._caja(o) for o in objs]
    return (objs, (min(c[0] for c in cajas) + max(c[1] for c in cajas)) / 2, objs[0].location.y,
            min(c[2] for c in cajas), max(c[3] for c in cajas))


def _dorar(o) -> None:
    """Dorado de verdad: el amarillo de siempre salía beige con las luces del estadio."""
    b = o.data.materials[0].node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (1.0, 0.4, 0.0, 1)
    b.inputs["Metallic"].default_value = 0.35


def iluminar() -> None:
    """Luz de estudio del laboratorio. El telón solo brilla por sí mismo: ninguna luz lo toca (el contraluz, que cuelga
    pegado a él, le pintaba una cuña de luz con orilla dura en todas las escenas). La luz de frente baja un tercio: con las
    tres casi iguales, caras y ropa salían planas y lavadas."""
    if DE_DIA[0]:
        _sol()
    fondo = bpy.data.collections.new("sin_luces")
    for o in bpy.data.objects:
        for m in (o.data.materials if o.type == "MESH" else ()):
            if not m or not m.node_tree:
                continue
            if m.name.startswith(("tribuna", "gradas")):
                fondo.objects.link(o)         # con el color de base en negro el denoiser dejaba grano en lo desenfocado
                m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.25
            elif m.name.startswith(("cancha", "pista")) and m.node_tree.nodes.get("Image Texture"):
                _rebote_gris(m.node_tree)
    for enlace in fondo.collection_objects:
        enlace.light_linking.link_state = "EXCLUDE"
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.light_linking.receiver_collection = fondo
            if abs(o.location.x) < 0.01 and abs(o.location.y + 8) < 0.01:
                o.data.energy *= 0.7


def _sol() -> None:
    """Escena de día: el sol pone la luz y la sombra en el piso, y el cielo rellena de azul. Las lámparas del estudio, que son
    de noche de estadio, bajan y pierden su color: con ellas al parejo la piel salía gris y nadie tenía sombra."""
    cielo = bpy.context.scene.world.node_tree.nodes["Background"]
    cielo.inputs[0].default_value, cielo.inputs[1].default_value = (0.55, 0.74, 1.0, 1), 0.7
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.data.energy *= 0.3
            o.data.color = (1.0, 0.97, 0.92)
    bpy.ops.object.light_add(type="SUN", location=(-6, -6, 12), rotation=(math.radians(38), math.radians(-32), 0))
    sol = bpy.context.object.data
    sol.energy, sol.angle, sol.color = 4.2, math.radians(2), (1.0, 0.9, 0.74)


def _rebote_gris(nt) -> None:
    """El pasto se ve verde, pero la luz que le rebota a la gente es casi gris: pintaba de verde las caras."""
    rayo, gris, mezcla = (nt.nodes.new(f"ShaderNode{n}") for n in ("LightPath", "HueSaturation", "Mix"))
    color = nt.nodes["Image Texture"].outputs["Color"]
    gris.inputs["Saturation"].default_value, gris.inputs["Value"].default_value = 0.15, 0.8
    mezcla.data_type = "RGBA"
    nt.links.new(color, gris.inputs["Color"])
    nt.links.new(rayo.outputs["Is Diffuse Ray"], mezcla.inputs["Factor"])
    nt.links.new(color, mezcla.inputs[6])
    nt.links.new(gris.outputs["Color"], mezcla.inputs[7])
    nt.links.new(mezcla.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])


def reservar_etiqueta(plan: dict, r: dict) -> None:
    """Deja el hueco de la palabra debajo del número y le pide a la cámara que lo vea. En la jugada de siempre el número
    está pegado a los atletas: ahí sube lo que ocupa el renglón. La palabra se escribe en el montaje (ES y EN)."""
    ETIQUETA.clear()
    iluminar()
    if plan.get("niebla"):
        S.niebla(bpy.context.scene.frame_end)
    if plan.get("lugar") == "lodo":
        Q.llover(bpy.context.scene.frame_end, bpy.context.scene.render.fps)
    if plan.get("gorro") == "mascara_portero" and P.PERSONAJES:
        H.equipar(P.PERSONAJES[0])
    if plan.get("arco") and plan.get("lugar") == "carretera":
        S.arco_triunfo(-2.6, 8.4, 6.6, bpy.context.scene.frame_end)
    for p in P.PERSONAJES:                     # en la alberca el actor nadaba con pantalón y tenis
        p.traje_entero = P.ROPA == "natacion"
        p.cara_actor = getattr(p, "cara_actor", "amable")
    # (la jugada vieja trae su propio marcador y no tiene «numero»)
    if plan.get("marcador") and bpy.data.objects.get("numero") and not bpy.data.objects.get("tablero"):
        _tablero(plan, bpy.context.scene.render.fps)
    n = _numero_abajo()
    if P.ROPA == "atletismo" and r.get("travelling"):
        _seguir_carrera(r, bool(n))
    if not n:
        return
    objs, x, y, abajo, arriba = n
    for o in objs:
        if r.get("travelling") or r.get("giro"):     # la carrera se filma de lado: el número voltea hacia la cámara
            for c in E.curvas(o):                 # (`aparecer` ya le puso movimiento: se corre toda la curva)
                if c.data_path == "rotation_euler" and c.array_index == 2:
                    for k in c.keyframe_points:
                        for q in (k.co, k.handle_left, k.handle_right):
                            q.y += r.get("giro") or GIRO_CARRERA
        if o.name.startswith("numero"):
            _dorar(o)
    if r.get("palabra_en"):                    # en la comparación la palabra (METROS) va arriba de las dos barras
        ETIQUETA["pos"] = r["palabra_en"]
    elif plan.get("palabra"):
        if not r.get("cifra_lista"):
            for o in objs:
                o.location.z += ALTO_PALABRA + AIRE
            abajo, arriba = abajo + ALTO_PALABRA + AIRE, arriba + ALTO_PALABRA + AIRE
        ETIQUETA["pos"] = Vector((x, y, abajo - AIRE - ALTO_PALABRA / 2))
    # aire arriba del número: que no quede pegado a la orilla ni debajo de la marca de agua
    r["puntos"] = list(r.get("puntos") or []) + [(x, y, arriba + 0.45)]


GIRO_CARRERA = 0.37                   # el ángulo medio de la toma cerrada en una carrera (movimiento_camara, toma 4)


def _seguir_carrera(r: dict, con_cifra: bool) -> None:
    """La cámara sigue a la protagonista de la carrera: a los tres corredores de siempre los veía desde tan lejos que
    salían chicos y pegados a una orilla, con medio cuadro de pura tribuna."""
    sc, raiz = bpy.context.scene, P.PERSONAJES[0].raiz
    fin, xs = sc.frame_end, []
    for f in range(1, fin + 1, max(1, fin // 6)):
        sc.frame_set(f)
        xs.append((f, raiz.matrix_world.translation.x))
    sc.frame_set(1)
    r["toma"] = 4                                     # la toma cerrada, a la altura del pecho
    k = 2.0 if con_cifra else 1.0                     # con textos la cámara panea la mitad (movimiento_camara)
    r["foco"] = [(f, ((x + 0.25) * 0.85 * k, 0, 0)) for f, x in xs]
    if not con_cifra:
        r.update(ancho=2.0, mira_z=2.15, mira_fija=True)


def _ver(punto):
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    v = world_to_camera_view(sc, sc.camera, Vector(punto))
    return v.x, 1 - v.y


def _renglon() -> tuple:
    """(x, y, alto) del renglón en el cuadro actual, de 0 a 1 desde arriba a la izquierda."""
    p = ETIQUETA["pos"]
    x, y = _ver(p)
    return x, y, abs(_ver(p + Vector((0, 0, ALTO_PALABRA / 2)))[1] - _ver(p - Vector((0, 0, ALTO_PALABRA / 2)))[1])


def guardar_etiqueta(plan: dict, frames: int, fps: int, destino: Path) -> None:
    """Dónde va la palabra en cada cuadro (la cámara se mueve): lo lee lab3d.poner_etiqueta al montar el video."""
    destino.unlink(missing_ok=True)
    if not ETIQUETA:
        return
    sc = bpy.context.scene
    cuadros = []
    for f in range(1, frames + 1):
        sc.frame_set(f)
        cuadros.append([round(v, 5) for v in _renglon()])
    sc.frame_set(1)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps({"palabra": plan["palabra"], "fps": fps, "entra": 0.4, "cuadros": cuadros}), encoding="utf-8")


def revisar_textos(frames: int) -> list[dict]:
    """Control del laboratorio: ni el número ni su palabra tapan una cara, y los dos quedan dentro del cuadro y arriba de
    la zona donde YouTube pone sus botones (80% de la altura)."""
    out = []
    n = _numero_abajo()
    if not n:
        return out
    objs, sc = n[0], bpy.context.scene
    for f in range(max(1, int(frames * 0.2)), frames + 1, 6):
        sc.frame_set(f)
        cajas = {}
        x0, x1, z0, z1 = (g(E._caja(o)[k] for o in objs) for k, g in ((0, min), (1, max), (2, min), (3, max)))
        esq = [_ver((x, n[2], z)) for x in (x0, x1) for z in (z0, z1)]
        cajas["NUMERO"] = (min(e[0] for e in esq), min(e[1] for e in esq), max(e[0] for e in esq), max(e[1] for e in esq))
        if ETIQUETA:
            x, y, alto = _renglon()
            medio = min(0.47, 0.5 * max(cajas["NUMERO"][2] - cajas["NUMERO"][0], 6 * alto * 0.5 * 16 / 9))
            cajas["PALABRA"] = (x - medio, y - alto / 2, x + medio, y + alto / 2)
        for nombre, (a, b, c, d) in cajas.items():
            fuera = max(-b, d - 0.8, (-a if nombre == "NUMERO" else 0), (c - 1 if nombre == "NUMERO" else 0))
            if fuera > 0.005:
                out.append({"regla": f"{nombre}_FUERA", "cuadro": f, "a": nombre.lower(), "b": "", "hondura": round(fuera, 3)})
            for p in P.PERSONAJES:
                centro = p.cabeza.matrix_world @ Vector((0, 0, 0.1 * p.s))
                cx, cy = _ver(centro)
                rad = abs(_ver(centro + Vector((0, 0, 0.13 * p.s)))[1] - cy)
                ancho = min(c, cx + rad * 9 / 8) - max(a, cx - rad * 9 / 8)      # la cabeza es más angosta que alta
                alto_ = min(d, cy + rad) - max(b, cy - rad)
                if ancho > 0 and alto_ > 0.1 * rad:
                    out.append({"regla": f"{nombre}_TAPA_CARA", "cuadro": f, "a": nombre.lower(), "b": p.raiz.name,
                                "hondura": round(alto_ / (2 * rad), 3)})
    sc.frame_set(1)
    return out


DEPORTE = ""
FICHAS: dict = {}                     # las personas y uniformes reales de la escena (lab3d.fichas)


def _guante(p, lado: str) -> list:
    """Dónde se ve la mano en el cuadro, de la muñeca a la punta de los dedos."""
    codo, mano = (p.j[f"{n}_{lado}"].matrix_world.translation for n in ("codo", "mano"))
    punta = mano + (mano - codo).normalized() * 0.1 * p.s
    return [_ver(mano.lerp(punta, k / 3)) for k in range(4)]


def revisar_escena(frames: int) -> list[dict]:
    """Lo que SM vio el 24 dic, medido: PORTERIA_CHICA (la real mide 1.36 veces a una persona), BALON_GRANDE, PERSONAJES_IGUALES,
    MARCA_ENCIMADA (una lámpara detrás de la marca), BRAZO_TAPA_CARA (de un compañero) y ESCENA_QUIETA (dos segundos sin que
    nadie mueva las manos ni la cabeza). MANO_TRASPASA se mide al renderizar, con la malla del actor (vestir_actores)."""
    out = []
    sc = bpy.context.scene
    fps = sc.render.fps

    def anota(regla, a, b="", hondo=0.0, f=1):
        out.append({"regla": regla, "cuadro": f, "a": a, "b": b, "hondura": round(hondo, 3)})
    alto = max((1.8 * p.s for p in P.PERSONAJES), default=4.0)
    for o in bpy.data.objects:
        if o.name.startswith("red_fondo") and DEPORTE in ("futbol", "general"):          # la de hockey sí mide menos que una persona
            zs = [(o.matrix_world @ Vector(c)).z for c in o.bound_box]
            if max(zs) - min(zs) < 1.25 * alto:
                anota("PORTERIA_CHICA", o.name, hondo=(max(zs) - min(zs)) / alto)
        if o.type == "MESH" and o.name.startswith("balon") and any(m and m.name.startswith("m_futbol") for m in o.data.materials) \
                and P.PERSONAJES and o.get("en_mano") and max(o.dimensions) / 2 > 0.085 * alto:
            anota("BALON_GRANDE", o.name, hondo=max(o.dimensions) / 2)
    quienes = [getattr(p, "persona", None) for p in P.PERSONAJES]
    for p, q in zip(P.PERSONAJES, quienes):
        if q and quienes.count(q) > 1:
            anota("PERSONAJES_IGUALES", p.raiz.name, q)
    if _telon() is not None and E.VERTICAL and sum(_tapa_marca(None, [f]) for f in _muestras(1, frames)) >= 3:    # de paso no cuenta
        anota("MARCA_ENCIMADA", "lampara", "marca")
    paso, rastro, tapa = 5, {p.raiz.name: [] for p in P.PERSONAJES}, {}
    for f in range(1, frames + 1, paso):
        sc.frame_set(f)
        cam = sc.camera.matrix_world.translation
        visibles = [p for p in P.PERSONAJES if not next(o for o in p.torso.children if o.type == "MESH").hide_render]
        for p in P.PERSONAJES:
            if p not in visibles:
                rastro[p.raiz.name].append(None)
                continue
            cara = p.cabeza.matrix_world @ Vector((0, -0.12 * p.s, 0.1 * p.s))
            rastro[p.raiz.name].append([p.j["mano_l"].matrix_world.translation.copy(), p.j["mano_r"].matrix_world.translation.copy(), cara])
            cx, cy = _ver(cara)
            rad = abs(_ver(cara + Vector((0, 0, 0.1 * p.s)))[1] - cy)
            for q in visibles:
                if q is p or (q.raiz.matrix_world.translation - cam).length > (p.raiz.matrix_world.translation - cam).length:
                    continue
                for lado in "lr":
                    codo, mano = (q.j[f"{n}_{lado}"].matrix_world.translation for n in ("codo", "mano"))
                    cerca = min(math.hypot((x - cx) * 9 / 16, y - cy) for x, y in (_ver(codo.lerp(mano, k / 4)) for k in range(5)))
                    if cerca < 0.7 * rad:
                        tapa.setdefault((q.raiz.name, p.raiz.name), []).append(f)
    gol = bpy.data.objects.get("balon_gol")
    for p in P.PERSONAJES if gol else []:
        if not getattr(p, "guantes", False):
            continue
        for f in range(1, frames + 1):
            sc.frame_set(f)
            if gol.hide_render:
                continue
            der = sc.camera.matrix_world.to_3x3() @ Vector((1, 0, 0))
            bx, by = _ver(gol.matrix_world.translation)
            cerca = min(math.hypot((x - bx) * 9 / 16, y - by) for lado in "lr" for x, y in _guante(p, lado))
            tope = abs(_ver(gol.matrix_world.translation + der * (max(gol.dimensions) / 2 + 0.045 * p.s))[0] - bx) * 9 / 16
            if cerca < tope and gol.matrix_world.translation.z > 0.5 * p.s:       # ya en la red, abajo, no engaña a nadie
                anota("BALON_CRUZA_MANO", p.raiz.name, "balon_gol", tope - cerca, f)
                break
    for (q, p), fs in tapa.items():
        if len(fs) * paso > 0.3 * frames:
            anota("BRAZO_TAPA_CARA", q, p, len(fs) * paso / frames, fs[0])
    n = max(2, int(2.0 * fps / paso))
    for p in P.PERSONAJES:
        r = rastro[p.raiz.name]
        for i in range(0, len(r) - n + 1):
            v = r[i:i + n]
            if any(x is None for x in v):
                continue
            mueve = max(max((x[k] - v[0][k]).length for x in v) for k in range(3))
            if mueve < 0.03 * p.s:
                anota("ESCENA_QUIETA", p.raiz.name, hondo=mueve, f=1 + i * paso)
                break
    sc.frame_set(1)
    return out


# ---------------------------------------------------------------- la escena

PLANO_MEDIO = {"mira_fija": True, "cerca": 4.5, "cifra_lista": True}      # la cámara tan cerca como quepan los puntos


def _cifra(plan: dict, x: float, piso: float, fps: int, maximo: float | None = None) -> float:
    """El número grande con su palabra debajo; todo queda arriba de `piso`. Regresa la altura de arriba (o `piso`)."""
    c = plan.get("cifra") or {}
    if not c.get("valor"):
        return piso
    E._numero_con_unidad(str(c["valor"]), "", (x, 0.6, E._z(piso + 2)), 3.0, fps, maximo)
    if plan.get("marcador"):
        _tablero(plan, fps)
    objs, _, _, abajo, arriba = _numero_abajo()
    sube = piso + (ALTO_PALABRA + AIRE if plan.get("palabra") else 0.0) - abajo
    for o in objs:
        o.location.z += sube
    return arriba + sube


def _tablero(plan: dict, fps: int) -> None:
    """El marcador del partido: el número grande («1 - 2») se achica y queda al centro de un tablero oscuro de orilla
    dorada, con la bandera o el nombre de cada equipo a su lado (los pinta lab3d.tela_equipo)."""
    n = bpy.data.objects["numero"]
    x0, x1, z0, z1 = E._caja(n)
    x, z, y = (x0 + x1) / 2, (z0 + z1) / 2, n.location.y
    ancho, alto = 4.3, 1.42
    _a_lo_ancho(n, 1.42, 0.78, 0.5)
    o = S.caja("tablero", (x, y + 0.2, z), (ancho, 0.24, alto), E.material("lab_tablero", (0.012, 0.014, 0.035), 0.45), 0.1)
    o["texto"], o["caja"], o["sin_choque"] = 1, (-ancho / 2 - 0.07, ancho / 2 + 0.07, -alto / 2 - 0.07, alto / 2 + 0.07), 1
    piezas = [S.caja("tablero_orilla", (x, y + 0.27, z), (ancho + 0.14, 0.2, alto + 0.14), E.material("lab_oro_t", (1.0, 0.5, 0.05), 0.3, 0.6), 0.14)]
    for lado, tela in zip((-1, 1), plan.get("telas") or ()):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x + lado * 1.42, y + 0.06, z), rotation=(math.radians(90), 0, 0))
        q = bpy.context.object
        q.name, q.scale = "tablero_equipo", (1.2, 0.8, 1)
        q.data.materials.append(E.material(f"lab_equipo{lado}", (0.9, 0.9, 0.9), 0.6, imagen=Path(tela)))
        piezas.append(q)
    bpy.context.view_layer.update()
    for q in piezas:
        q["sin_choque"] = 1
        q.parent, q.matrix_parent_inverse = o, o.matrix_world.inverted()
    E.aparecer(o, int(0.1 * fps), fps, giro=False)


def _marco(x0: float, x1: float, z0: float, z1: float, y: float = 0.0) -> list:
    return [(x, y, z) for x in (x0, x1) for z in (z0, z1)]


def escena(plan: dict, deporte: str, frames: int, fps: int, modulo) -> dict | None:
    global E, DEPORTE, FICHAS
    E = S.E = F.E = C.E = N.E = X.E = L.E = Q.E = W.E = H.E = modulo
    DEPORTE = X.DEPORTE = deporte
    FICHAS = plan.get("fichas") or {}
    F.TOMAS.clear()
    plan = lab3d.parecido(plan)
    S.PLAYERA = plan.get("tela_playera")
    PINTADO.update({k: plan.get(k) for k in ("portada", "tela_objeto")})
    lugar, accion, obj = plan.get("lugar"), plan.get("accion"), plan.get("objeto")
    E.SUBE_TEXTO, E.FONDO_TEXTO = 0.0, 0.6
    if obj and obj not in lab3d.OBJETOS and not lab3d.bandera_suelta(obj):         # sin modelo todavía: se actúa lo demás; la jugada vieja no viene al caso
        if lugar == "objeto" or lugar != "pregunta" and not accion:
            return None
        plan, obj = {**plan, "objeto": None}, None
    if plan.get("titulo") and not plan.get("cifra"):
        plan = {**plan, "cifra": {"valor": plan["titulo"]}}
    if lugar == "bandera":
        return _bandera(plan, frames, fps)
    if lugar == "pregunta":
        return _pregunta(plan, deporte, frames, fps)
    if lugar == "objeto":
        if obj == "raqueta":
            return N.raquetazo(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.4))
        return _objeto(plan, deporte, frames, fps)
    if lugar == "comparacion":
        return _comparacion(plan, frames, fps)
    if lugar == "taller":
        S.taller(obj)
        return _senala({**plan, "objeto": obj or "balon"}, deporte, frames, fps, en_mesa=True)
    if lugar == "fabrica":
        return _fabrica(plan, deporte, frames, fps)
    if lugar == "imprenta":
        return _imprenta(plan, frames, fps)
    if lugar == "playa":
        M.playa(deporte == "voleibol")
    if obj == "garrocha" and lugar == "pista":
        M.foso_garrocha()
    if plan.get("sede") == "st-andrews" and lugar == "golf":      # el puente Swilcan, de piedra y con volumen, detrás de quien habla
        sedes_lab3d.puente(E, S, 0.6, 4.4, 5.2)
        E.bandera_hoyo((-3.4, 6.8, 0))
    if lab3d.es_tiro(plan, deporte):
        return _tiro(plan, frames, fps)
    if lugar not in lab3d.CANCHAS and accion not in lab3d.ACCIONES:     # playa, lodo…: sin su set, la acción en la cancha del deporte
        return None
    if lugar == "carretera" and accion in lab3d.JUGADA and bpy.data.objects.get("mundo"):
        return C.carrera(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.8))
    if plan.get("porteria") and deporte == "futbol":
        F.porteria_de_fondo(1 if accion == "senalar" else -1, plan["porteria"] != "sin_red")
    if accion == "croquet" and lugar == "golf":
        return _croquet(plan, frames, fps)
    if accion == "lanzar":
        return L.lanzar(plan, deporte, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.8), objeto3d)
    if plan.get("aparato") == "tacos":
        return _tacos(plan, deporte, frames, fps)
    if plan.get("aparato") == "zapatos":
        return _pies_y_balon(plan, deporte, frames, fps)
    if accion == "festejar":
        return _festejo(plan, frames, fps)
    if accion == "juntos":
        return _juntos(plan, deporte, frames, fps)
    if accion == "senalar":
        return _senala(plan, deporte, frames, fps)
    if lab3d.de_portero(plan):
        return H.portero(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.6))
    if lugar == "alberca" and accion in lab3d.JUGADA and bpy.data.objects.get("mundo"):
        return W.nado(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.4))
    if lugar == "tenis" and accion in lab3d.JUGADA:
        return N.peloteo(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.6))
    if lugar == "tenis" and accion in ("presentar", "sostiene") and (obj or "pelota_tenis") in N.SUYOS:
        return N.botar(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.4), objeto3d)
    if plan.get("titulo") and accion is None:         # sola a media cancha salía del tamaño de un dedo: mejor señala la palabra
        return _senala(plan, deporte, frames, fps)
    if accion in ("presentar", "sostiene"):
        return _presenta(plan, deporte, frames, fps)
    return None      # la jugada del deporte de siempre


def _bandera(plan, frames, fps):
    bandera_tela(plan.get("pais", ""), plan.get("tela"), -1.0, 1.2, 6.5, 3.1)
    p = P.Personaje("prota", (-1.55, -0.9, 0), 2.1, **P.prota())
    senalar(p, 1, frames, fps, Vector((0.4, -0.5, 5.0)))
    arriba = _cifra(plan, 0.0, 7.0, fps)
    return {**PLANO_MEDIO, "ancho": 2.4, "toma": 4, "mira_z": (0.8 + max(6.9, arriba)) / 2,
            "puntos": _marco(-2.2, -0.9, 0.8, 4.0, -0.9) + _marco(-1.1, 2.15, 4.2, 6.9, 1.2)}


# cuánto mide de ancho lo que se enseña con las dos manos, en partes de `alto`: las manos van en sus orillas, no encima
ANCHO = {"cronometro": 0.84, "periodico": 0.77, "camiseta_amarilla": 0.62, "camiseta_lunares": 0.62}
ALTO_CHICO = {"balon_americano": 1.25, "guantes_boxeo": 1.15, "goggles": 1.05, "raqueta": 2.0, "jabalina": 2.7, **M.CHICO, **T.CHICO, "periodico": 1.5}      # en la columna que comparte cuadro con una persona


# las que caben en una mano: del tamaño de la cabeza no se creía que fueran pelotas de verdad (crítica del 25 dic, 080)
PELOTAS = {"pelota_tenis", "pelota_tenis_blanca", "pelota_tenis_negra", "pelota_golf", "pelota_beisbol"}


def _pregunta(plan, deporte, frames, fps):
    p = P.Personaje("piensa", (-0.95, 0, 0), 2.4, **P.prota())
    p.dedos_actor = {"r": "puno", "l": "relajada"}
    pensar(p, 1, frames, fps)
    _dorar(E._texto_pop("?", (1.25, 0.8, 5.2), 4.2, E.YELLOW, int(0.3 * fps), fps, "pregunta"))
    nombre = plan.get("objeto")
    if nombre:
        base, alto = (1.5, 0.62) if nombre in PELOTAS else (0.9, ALTO_CHICO.get(nombre, 1.0 if nombre in lab3d.BALONES else 1.4))
        pedestal(1.2, -1.0, base, 0.42 if nombre in PELOTAS else 0.62)
        o, _ = sobre(nombre, 1.2, -1.0, base, alto)
        if o:
            E.aparecer(o, int(0.2 * fps), fps)
            girar(o, frames, plano=nombre in PLANOS)
    return {**PLANO_MEDIO, "ancho": 2.2, "toma": 4, "mira_z": 2.9, "puntos": _marco(-1.8, 1.9, 0.3, 4.7) + _marco(0.55, 1.85, 0.3, 2.4, -1.0)}


def _objeto(plan, deporte, frames, fps):
    nombre = plan.get("objeto") or lab3d.BALONES.get(deporte) and next(
        k for k, v in lab3d.BALONES.items() if v == E.BALON.get(deporte))
    alto = 1.9 if nombre in lab3d.BALONES else 1.8 if nombre in PLANOS - {"medalla", "canasta", "camiseta_amarilla", "camiseta_lunares"} else 2.8
    base = 0.8
    pedestal(0.0, 0.0, base, 1.05)
    if nombre in ("balon_americano", "guantes_boxeo"):
        alto = 2.3 if nombre == "guantes_boxeo" else 2.4
    alto = {**M.GRANDE, **T.GRANDE}.get(nombre, alto)
    o, centro = sobre(nombre or "medalla", 0.0, 0.0, base, alto)
    if o is None:
        return None
    E.aparecer(o, int(0.15 * fps), fps)
    girar(o, frames, 0.5, plano=nombre in PLANOS)
    enfocar((0.0, 0.0, centro))
    tope = base + alto * 2 * MEDIO.get(nombre, 0.5) + 0.35
    arriba = _cifra(plan, 0.0, tope, fps, maximo=3.4)
    return {**PLANO_MEDIO, "ancho": 1.9, "toma": 4, "puntos": _marco(-1.35, 1.35, 0.1, tope), "mira_z": (0.1 + arriba) / 2}


DE_EQUIPO = {"futbol", "general", "basquet", "voleibol", "beisbol", "hockey", "americano"}


def _festejo(plan, frames, fps):
    """Uno, dos o tres festejando. En grupo, el protagonista va adelante y los demás un paso atrás: así caben juntos y
    grandes en el cuadro vertical (en fila la cámara tenía que irse hasta que se veían del tamaño de un dedo)."""
    n = max(1, min(3, int(plan.get("grupo") or 1)))
    sitios = {1: ((0.0, 0.0),), 2: ((-0.95, -0.4), (1.0, 0.9)), 3: ((0.0, -0.7), (-1.5, 0.9), (1.5, 0.9))}[n]
    puntos = []
    nombre = plan.get("objeto")
    piso = 5.0
    for i, (x, y) in enumerate(sitios):
        prota = i == 0
        quien = P.prota() if prota else P.otro(i)
        if P.ROPA in DE_EQUIPO:                       # festejan los del mismo equipo: otra persona, la misma playera
            quien["equipo"] = P.prota()["equipo"]
        p = P.Personaje(f"fest{i}", (x, y, 0), 2.1, **quien)
        p.cara_actor = "risa"
        if prota and nombre in ("trofeo", "antorcha"):
            P.festejar(p, 1, frames, fps, 0.0, 0.8, estilo="trofeo")
            p.dedos_actor = {"r": "puno", "l": "puno"}
            o = objeto3d(nombre, (x, y, 0), 1.8)
            o["en_mano"] = p.raiz.name.removesuffix("_raiz")
            E._pegar_a_mano(o, p, 1, frames, "r", (0.0, 0, -0.5 if nombre == "trofeo" else 0.2))
            puntos.append((x + 0.3, y, 5.6))
            piso = 5.9
        else:
            # el de adelante no levanta los brazos: le tapaba la cara a los de atrás (BRAZO_TAPA_CARA)
            estilo = ("punos", "brinco", "puno")[i] if n > 1 else "puno"
            p.dedos_actor = {"r": "relajada", "l": "relajada"} if estilo == "brinco" else {"r": "puno", "l": "puno"}
            P.festejar(p, 1, frames, fps, 0.0, 1.0, estilo=estilo)
            if n == 1 and plan.get("lugar") == "tenis":
                N.celebrar(p, frames)
                puntos.append((x - 1.2, y, 5.9))
                piso = 6.1
        puntos += [(x + (a - x) * 0.7, b, max(c, 0.25)) for a, b, c in E._orillas(p, 1.0)]
    if n > 1 and not nombre and not (plan.get("cifra") or {}).get("valor"):       # de frente: de lado, unos tapaban a otros
        c = Vector((0.0, 0.0, 2.55))
        return {**PLANO_MEDIO, "ancho": 2.4, "puntos": [], "mira_z": 2.55, "toma": 4,
                "tomas": [(1, frames, c + Vector((0.5, -7.6, -0.5)), c + Vector((-0.15, -6.5, -0.1)), c, c + Vector((0, 0, 0.1)), 30)]}
    arriba = _cifra(plan, 0.0, piso, fps, maximo=3.8)
    return {**PLANO_MEDIO, "ancho": 1.6 + 0.6 * (n - 1), "puntos": puntos, "toma": 4,
            "mira_z": (0.25 + max(arriba, 4.9)) / 2}


def de_pie(p, f0: int, f1: int, fps: int, hacia: float, fase: float = 0.0) -> None:
    """Parado con las manos en la cintura: se voltea a ver al de junto (`hacia`: 1 a la derecha del cuadro, -1 a la
    izquierda), mira a la cámara y otra vez; pasa el peso de una pierna a la otra."""
    s, pos0 = p.s, p.raiz.location.copy()
    previo = {"l": None, "r": None}
    p.dedos_actor, p.cara_actor = {"l": "puno", "r": "puno"}, "amable"
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        e = _suave((t - 0.15 - 0.2 * fase) / 0.5)
        ve = (1 - _suave((t - 1.5 - 0.3 * fase) / 0.4)) + _suave((t - 3.4 - 0.3 * fase) / 0.4) * (1 - _suave((t - 4.8) / 0.4))
        peso = math.sin(2 * math.pi * 0.3 * t + fase)
        kw = {}
        for lado, sx in (("l", 1), ("r", -1)):
            cintura = Vector((sx * 0.225 * s, -0.045 * s, 0.05 * s))
            previo[lado], (kw[f"eul_hombro_{lado}"], kw[f"eul_codo_{lado}"]) = P._brazo_hacia(
                s, sx, Vector((sx * 0.30 * s, -0.02 * s, -0.03 * s)).lerp(cintura, e), previo[lado], polo=(sx, 0.35, -0.1))
        p.pose(f, pos=Vector((pos0.x + 0.022 * s * peso, pos0.y, p.base.z + p.alto_cadera - 0.004 * s)), mira=p.mira0,
               cabeza=2 - 3 * ve + 2 * math.sin(2 * math.pi * 0.45 * t + fase), cabeza_gira=hacia * (34 * ve - 8 * (1 - ve)),
               ladea=1.8 * peso, inclina=1.5 * math.sin(2 * math.pi * 0.4 * t + fase), gira=hacia * 5 * ve, pierna_l=2, pierna_r=-2,
               abrep_l=-7, abrep_r=-7, rodilla_l=4 + 5 * max(0, peso), rodilla_r=4 + 5 * max(0, -peso), **kw)


def _juntos(plan, deporte, frames, fps):
    """El protagonista y su rival (o `acompana`) de pie, de cuerpo entero, con el balón entre los dos."""
    x = 1.02
    for i, (sx, quien) in enumerate(((-1, P.prota()), (1, P.otro(1)))):
        p = P.Personaje(f"juntos{i}", (sx * x, 0.0, 0), 2.1, mira=sx * -0.22, **quien)
        de_pie(p, 1, frames, fps, -sx, 1.3 * i)
    puntos = _marco(-1.95, 1.95, 0.05, 4.1)
    nombre = plan.get("objeto") or plan.get("balon") or {"futbol": "balon", "basquet": "balon_basquet", "americano": "balon_americano", "voleibol": "balon_voleibol"}.get(deporte)
    if nombre in GRANDES or nombre == "balon_americano":
        r = GRANDES.get(nombre, 0.3)
        o = objeto3d(nombre, (0.0, -0.75, r if nombre in GRANDES else 0.62 * r + 0.04), 2 * r)
        o["en_mano"] = "juntos0"
        puntos.append((0.0, -0.75, 0.0))
    elif nombre:
        pedestal(0.0, -0.9, 0.7, 0.5)
        o, _ = sobre(nombre, 0.0, -0.9, 0.7, ALTO_CHICO.get(nombre, 1.0))
        if o:
            E.aparecer(o, int(0.2 * fps), fps)
            girar(o, frames, plano=nombre in PLANOS)
    arriba = _cifra(plan, 0.0, 4.7, fps, maximo=3.9)
    return {**PLANO_MEDIO, "ancho": 2.4, "toma": 4, "puntos": puntos, "mira_z": (0.05 + arriba) / 2}


def _senala(plan, deporte, frames, fps, en_mesa=False):
    """Señala lo que dice la voz: el objeto en su columna, la cifra, o los dos (la cifra arriba de todo). La cifra va
    arriba y la persona debajo, de la rodilla para arriba: al lado, cada uno ocupaba la mitad del ancho y salía chico."""
    nombre = plan.get("objeto")
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    p = P.Personaje("senala", (-1.3 if nombre else -0.7, 0.0, 0), 2.3, **P.prota())
    arriba = 4.4
    if nombre:
        chica = nombre in PELOTAS and not en_mesa
        base, alto = (1.6, 0.62) if chica else (1.0, ALTO_CHICO.get(nombre, 1.0 if nombre in lab3d.BALONES else 1.5))
        if en_mesa:
            S.mesa(1.5, -0.35, 1.0, 2.5, 1.3)
            if plan.get("aparato") == "capas":
                base = S.capas(1.4, -0.4, 1.0)
            if nombre in PELOTAS:
                alto = 0.42
        else:
            pedestal(1.4, -0.4, base, 0.45 if chica else 0.7)
        o, _ = sobre(nombre, 1.4, -0.4, base, alto)
        E.aparecer(o, int(0.2 * fps), fps)
        girar(o, frames, plano=nombre in PLANOS)
        objetivo = Vector((1.4, -0.4, base + (0.4 if plan.get("aparato") != "capas" else -0.4) + alto / 2))
        if con_cifra:
            arriba = _cifra(plan, 0.0, 4.75, fps, maximo=3.8)
        marco = _marco(-2.0, 2.05 if plan.get("aparato") != "capas" else 2.3, 0.5, 4.4)
    elif con_cifra:
        arriba = _cifra(plan, 0.15, 5.0, fps, maximo=3.8)
        objetivo = Vector((0.95, 0.2, 5.0))
        marco = _marco(-1.6, 1.3, 1.0, 4.4)
    elif plan.get("aparato") == "anemometro":      # la voz habla del aparato que mide el viento: ahí está
        p.raiz.location.x = p.base.x = -1.2
        M.anemometro(E, 1.65, -0.2, 3.3, frames, fps)
        objetivo = Vector((1.65, -0.2, 2.9))
        marco = _marco(-2.0, 2.25, 0.1, 4.5)
    else:                       # «mira, ahí»: hacia un lado; hacia el fondo, el brazo se veía de punta, como un muñón
        objetivo = Vector((3.4, 0.9, 3.7))
        marco = _marco(-1.6, 1.3, 0.6, 4.6)
    radio = GRANDES.get({"futbol": "balon", "basquet": "balon_basquet", "voleibol": "balon_voleibol"}.get(deporte), 0.0) if not nombre and not en_mesa else 0.0
    senalar(p, 1, frames, fps, objetivo, balon=radio)
    if plan.get("lugar") == "tenis" and nombre != "raqueta":      # y quien habla de tenis, su raqueta
        N.al_lado(p, frames, "r" if objetivo.x > p.raiz.location.x else "l")
        marco.append((p.raiz.location.x - 1.35, -0.6, 1.6))
    if radio:                       # quien habla de fútbol lleva su balón bajo el brazo que no señala
        otro = "r" if objetivo.x > p.raiz.location.x else "l"
        p.dedos_actor = {k: v for k, v in p.dedos_actor.items() if k != otro}
        ruta = A.al_costado(p, 1, frames, otro, radio)
        o = objeto3d(plan["balon"], tuple(ruta[1][0]), radio * 2) if plan.get("balon") in GRANDES else E.balon(deporte, tuple(ruta[1][0]), radio)[0]
        o["en_mano"] = p.raiz.name.removesuffix("_raiz")
        A.llevar(o, ruta)
    return {**PLANO_MEDIO, "ancho": 2.0, "toma": 4, "puntos": marco, "mira_z": (marco[0][2] + arriba) / 2}


def _tacos(plan, deporte, frames, fps):
    """«Traían algo nuevo: tacos que se atornillan»: quien lo cuenta bajo la lluvia y, con corte, el zapato de cerca con sus
    tacos entrando."""
    corte = max(2, int(frames * 0.36))
    r = _senala({**plan, "aparato": None}, deporte, corte, fps)
    antes = set(bpy.data.objects)
    centro = Q.atornillar(frames, fps, corte)["centro"]
    F.solo_en(P.PERSONAJES + [o for o in antes if o.get("en_mano")], 1, corte)
    F.solo_en([o for o in set(bpy.data.objects) - antes if o.type in ("MESH", "CURVE")], corte + 1, frames)
    c = Vector((-0.1, 0.0, 2.75))
    r["tomas"] = [(1, corte, c + Vector((0.6, -7.2, 0.1)), c + Vector((0.2, -6.3, 0.2)), c, c, 30),
                  (corte + 1, frames, centro + Vector((-0.7, -6.6, -0.5)), centro + Vector((0.5, -5.9, -0.7)), centro, centro + Vector((0, 0, 0.05)), 32)]
    return r


def _pies_y_balon(plan, deporte, frames, fps):
    """«Así ajustaron sus zapatos a la cancha mojada»: primero los pies de cerca, que prueban el charco, y luego quién es."""
    corte = max(2, int(frames * 0.5))
    p = P.Personaje("presenta", (0.0, -0.2, 0), 2.3, mira=0.0, **P.prota())
    pos0 = p.raiz.location.copy()
    for f in range(1, corte + 1):
        t = (f - 1) / fps
        u = 2 * math.pi * 0.95 * t
        l, r_ = max(0.0, math.sin(u)), max(0.0, -math.sin(u))
        p.pose(f, pos=Vector((pos0.x + 0.03 * p.s * math.sin(u), pos0.y, p.base.z + p.alto_cadera - 0.004 * p.s)), mira=0.0, cabeza=20,
               pierna_l=30 * l, pierna_r=30 * r_, rodilla_l=48 * l + 4, rodilla_r=48 * r_ + 4, abrep_l=-6, abrep_r=-6,
               brazo_l=8 - 10 * r_, brazo_r=8 - 10 * l, abre_l=10, abre_r=10, codo_l=20, codo_r=20)
    nombre = plan.get("objeto") if plan.get("objeto") in GRANDES else "balon"
    radio = GRANDES[nombre]
    p.cara_actor = "amable"
    ruta = A.sostener(p, corte + 1, frames, fps, (0.0, -0.2), radio)
    o = objeto3d(nombre, tuple(ruta[corte + 1][0]), radio * 2)
    o["en_mano"] = "presenta"
    A.llevar(o, ruta)
    F.solo_en([o], corte + 1, frames)
    pies, c = Vector((0.0, -0.45, 0.5)), Vector((0.0, -0.2, 3.0))
    return {**_marco_presenta(plan, fps), "tomas": [
        (1, corte, pies + Vector((1.5, -3.6, 0.0)), pies + Vector((0.7, -3.3, -0.15)), pies, pies + Vector((0, 0, 0.05)), 62),
        (corte + 1, frames, c + Vector((0.5, -6.0, -0.2)), c + Vector((-0.2, -5.3, 0.0)), c, c, 32)]}


def _tiro(plan, frames, fps):
    """El tiro de fútbol: con portería, contado en varias tomas (futbol_lab3d.tiro); con una cifra, el puro golpe y el
    número arriba."""
    if (plan.get("porteria") or plan.get("desde")) and not (plan.get("cifra") or {}).get("valor"):
        def con_balon(p, f0, f1):
            ruta = A.sostener(p, f0, f1, fps, (-0.75, 0.1), F.R_BALON)
            o, _ = E.balon("futbol", tuple(ruta[f0][0]), F.R_BALON, nombre="balon_mano")
            o["en_mano"] = p.raiz.name.removesuffix("_raiz")
            A.llevar(o, ruta)
            F.solo_en([o], f0, f1)
        return F.tiro(plan, frames, fps, con_balon)
    d = F.RUMBO
    b = F.BALON_A
    p = P.Personaje("prota", (b.x - d.x * 3.25, b.y - d.y * 3.25, 0), 2.2, mira=math.atan2(d.x, -d.y), **P.prota())
    p.gestos = [(1, frames, {"l": "relajada", "r": "relajada"})]
    p.cara_actor = "amable"
    if plan.get("porteria"):
        F.porteria_de_fondo(1, plan["porteria"] != "sin_red")
    toca = P.patear(p, 1, fps, (p.base.x, p.base.y, 0), tuple(b), 0.0, F.R_BALON)
    F.volar(E.balon("futbol", tuple(b), F.R_BALON)[0], 1, toca, frames, fps, d * 15 + Vector((0, 0, 5)))
    P.parado(p, toca + int(0.82 * fps) + 1, frames, fps, mira=0.2)
    arriba = _cifra(plan, -0.4, 4.7, fps, maximo=3.8)
    return {**PLANO_MEDIO, "ancho": 2.2, "toma": 4, "puntos": _marco(-2.3, 0.9, 0.1, 4.4), "mira_z": (0.1 + arriba) / 2}


def _presenta(plan, deporte, frames, fps):
    nombre = plan.get("objeto") or next((k for k, v in lab3d.BALONES.items() if v == E.BALON.get(deporte)), None)
    if not nombre:
        return None
    if nombre in ("trofeo", "antorcha"):
        return _festejo({**plan, "grupo": 1, "objeto": nombre}, frames, fps)
    chicos = ("pelota_tenis", "pelota_tenis_blanca", "pelota_tenis_negra", "pelota_golf", "pelota_beisbol", "disco")
    radio = 0.42 if nombre in lab3d.BALONES and nombre not in chicos else 0.36 if nombre in ANCHO else 0.3 if nombre == "medalla" else 0.22
    sitio = (0.0, -0.2)
    p = P.Personaje("presenta", (*sitio, 0), 2.3, mira=0.0, **P.prota())
    if nombre in T.MANO:                       # una copa se agarra de su base o de la panza, no del centro
        return _con_copa(p, plan, nombre, sitio, frames, fps)
    if nombre in GRANDES:
        radio = GRANDES[nombre]
        p.cara_actor = "amable"
        ruta = A.sostener(p, 1, frames, fps, sitio, radio)
        o = objeto3d(nombre, tuple(ruta[1][0]), radio * 2)
        o["en_mano"] = "presenta"
        A.llevar(o, ruta)
        return _marco_presenta(plan, fps)
    p.dedos_actor, p.cara_actor = {"r": "agarra", "l": "agarra"}, "amable"
    ruta = mecer(p, P.presentar(p, 1, frames, fps, sitio, radio, mira=0.0), fps)
    o = medalla_suelta(tuple(ruta[1][0]), radio, liston=False) if nombre == "medalla" \
        else objeto3d(nombre, tuple(ruta[1][0]), radio * 2 / ANCHO.get(nombre, 1.0))
    o["en_mano"] = "presenta"
    o.rotation_mode = "XYZ"
    gira = nombre in lab3d.BALONES and nombre != "disco"
    for f in range(1, frames + 1):
        o.location = ruta[f][0]
        if gira:
            t = (f - 1) / fps          # el ovoide se mece acostado, con las agujetas hacia la cámara
            o.rotation_euler = (0.2 * math.sin(t * 1.3), 0.16 * math.sin(t * 0.9), 0.25 * math.sin(t * 0.7)) \
                if nombre == "balon_americano" else ruta[f][1]
        o.keyframe_insert("location", frame=f)
        if gira:
            o.keyframe_insert("rotation_euler", frame=f)
    return _marco_presenta(plan, fps)


def _con_copa(p, plan, nombre: str, sitio, frames: int, fps: int) -> dict:
    """La copa de verdad en las dos manos, a la altura del pecho y sin tapar la cara: se mece un poco para que el metal brille."""
    radio, alto, sube = T.MANO[nombre]
    p.dedos_actor, p.cara_actor = {"r": "agarra", "l": "agarra"}, "sonrisa"
    ruta = mecer(p, P.presentar(p, 1, frames, fps, sitio, radio, mira=0.0), fps)
    o = objeto3d(nombre, tuple(ruta[1][0]), alto)
    o["en_mano"] = "presenta"
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        o.location = Vector(ruta[f][0]) + Vector((0, 0, sube * alto))
        o.rotation_euler = (0, 0, 0.30 * math.sin(1.3 * t))
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
    return _marco_presenta(plan, fps)


def _imprenta(plan, frames, fps):
    """En la imprenta, con la rotativa andando, el protagonista enseña la primera plana: el titular se lee y la foto dice de
    qué se trata."""
    T.imprenta(frames, fps, plan.get("portada"))
    sitio, alto = (0.0, -0.5), 1.9
    p = P.Personaje("presenta", (*sitio, 0), 2.3, mira=0.0, **P.prota())
    p.dedos_actor, p.cara_actor = {"r": "agarra", "l": "agarra"}, "amable"
    ruta = mecer(p, P.presentar(p, 1, frames, fps, sitio, alto / 1.3 / 2 - 0.02, mira=0.0), fps)
    o = objeto3d("periodico", tuple(ruta[1][0]), alto)
    o["en_mano"] = "presenta"
    lejos = Vector((0, 0.42, -0.30))                 # pegado al cuerpo y abajo de la barba
    for f in range(1, frames + 1):
        o.location, o.rotation_euler = Vector(ruta[f][0]) + lejos, (math.radians(-9), 0, 0.03 * math.sin(1.1 * (f - 1) / fps))
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
    enfocar((0.0, -1.2, 2.8))
    arriba = _cifra(plan, 0.0, 5.1, fps, maximo=3.2)
    return {**PLANO_MEDIO, "ancho": 1.4, "toma": 4, "mira_z": max(3.0, (1.35 + arriba) / 2), "puntos": _marco(-1.25, 1.25, 1.35, 4.75, -0.9)}


def mecer(p, ruta: dict, fps: int) -> dict:
    """Se inclina un poco hacia la cámara y regresa mientras enseña algo chico: quieto parecía una foto. Lo que lleva en
    las manos va con el torso. Regresa la `ruta` ya movida."""
    sc, nueva = bpy.context.scene, {}
    for f, (punto, giro) in ruta.items():
        sc.frame_set(f)
        bpy.context.view_layer.update()
        en_torso = p.torso.matrix_world.inverted() @ Vector(punto)
        p.torso.rotation_euler.x += math.radians(3.5 * math.sin(2 * math.pi * 0.3 * (f - 1) / fps))
        p.torso.keyframe_insert("rotation_euler", frame=f)
        bpy.context.view_layer.update()
        nueva[f] = (p.torso.matrix_world @ en_torso, giro)
    sc.frame_set(1)
    return nueva


GRANDES = {"balon": 0.3, "balon_cafe": 0.3, "balon_azteca": 0.3, "balon_tango": 0.3, "balon_voleibol": 0.29, "balon_basquet": 0.33}     # balones de dos manos, de su tamaño


def _marco_presenta(plan, fps):
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    # sin palabra debajo, el número y el título bajaban hasta la frente de quien habla
    arriba = _cifra(plan, 0.0, 4.75 if plan.get("palabra") else 5.2, fps, maximo=3.4)
    return {**PLANO_MEDIO, "ancho": 1.3, "toma": 4, "mira_z": (1.9 + arriba) / 2 if con_cifra else 3.4,
            "puntos": _marco(-1.1, 1.1, 1.9 if con_cifra else 2.0, 4.9, -0.2)}


def _comparacion(plan, frames, fps):
    """Dos barras del tamaño de su dato, con el número arriba y lo que es cada una (el año) al frente; el protagonista
    señala la mayor. La unidad va una sola vez, arriba de las dos."""
    items = (plan.get("items") or [])[:2]
    valores = [float(str(i["valor"]).replace(",", "")) for i in items]
    if len(items) < 2 or max(valores) <= 0:
        return None
    ancho, tope = 1.12, 3.3
    p = P.Personaje("compara", (-1.42, 0.0, 0), 2.1, **P.prota())
    mayor = valores.index(max(valores))
    altos = [max(0.75, tope * v / max(valores)) for v in valores]
    arriba = 0.0
    for k, (it, alto) in enumerate(zip(items, altos)):
        x = 0.12 + 1.3 * k
        color = (0.02, 0.3, 0.27) if k != mayor else (0.8, 0.17, 0.02)
        b = S.caja(f"barra{k}", (0, 0, 0), (ancho, ancho * 0.8, alto), E.material(f"lab_barra{k}", color, 0.4), 0.06)
        b.data.transform(Matrix.Translation((0, 0, alto / 2)))
        b.location = (x, 0.25, 0)
        for f, e in ((1, 0.02), (int((0.15 + 0.25 * k) * fps) + 1, 0.02), (int((0.75 + 0.25 * k) * fps) + 1, 1.0)):     # crece desde el piso
            b.scale = (1, 1, e)
            b.keyframe_insert("scale", frame=f)
        n = E._texto_pop(str(it["valor"]), (x, 0.25, 3), 1.25, E.YELLOW, int((0.7 + 0.25 * k) * fps), fps, "numero")
        _a_lo_ancho(n, 1.16, 0.95, 0.6)
        n.location = (x, 0.1, 0)
        n.location.z = alto + 0.14 - E._caja(n)[2]
        arriba = max(arriba, E._caja(n)[3])
        if it.get("etiqueta"):
            _letrero(str(it["etiqueta"]), (x, 0.25 - ancho * 0.4 - 0.02, max(0.4, alto - 0.42)), 0.9, 0.5, int((0.8 + 0.25 * k) * fps), fps)
    senalar(p, 1, frames, fps, Vector((0.12 + 1.3 * mayor, 0.0, altos[mayor] + 0.3)), lado="l")
    r = {**PLANO_MEDIO, "ancho": 2.0, "toma": 4, "puntos": _marco(-1.95, 2.0, 0.25, 4.0), "mira_z": 2.6}
    if plan.get("palabra"):
        r["palabra_en"] = Vector((0.0, 0.1, max(arriba, 4.1) + AIRE + ALTO_PALABRA / 2))
        r["puntos"].append((0.0, 0.1, r["palabra_en"].z + 0.6))
    return r


def _a_lo_ancho(o, ancho: float, alto: float, grueso: float) -> None:
    """Ajusta el tamaño de un texto 3D para que quepa en `ancho` por `alto` y adelgaza su fondo a `grueso` partes (el
    texto ya trae animada su escala)."""
    c = E._caja(o)
    k = min(ancho / (c[1] - c[0]), alto / (c[3] - c[2]))
    o.data.transform(Matrix.Diagonal((k, k, k * grueso, 1)))
    o["caja"] = [v * k for v in o["caja"]]


def _letrero(txt: str, pos, ancho: float, alto: float, f0: int, fps: int):
    """Texto plano pegado a una cara, para lo chico (el año de una barra): con el bisel y el fondo de los números grandes
    los huecos de las letras se cerraban y no se leía."""
    c = bpy.data.curves.new("letrero", "FONT")
    c.body, c.font, c.size, c.extrude = txt, bpy.data.fonts.load(str(E.FONT)), 0.5, 0.012
    c.align_x = c.align_y = "CENTER"
    c.space_character = 1.08
    o = bpy.data.objects.new("letrero", c)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.update()
    k = min(ancho / o.dimensions.x, alto / o.dimensions.y)
    c.size *= k
    o.location, o.rotation_euler = pos, (math.radians(90), 0, 0)
    c.materials.append(E.material("lab_letrero", (0.95, 0.95, 0.95), 0.6))
    E.aparecer(o, f0, fps, giro=False)
    o["sin_choque"] = 1
    return o


def _fabrica(plan, deporte, frames, fps):
    """La gente de la fábrica cosiendo (o puliendo) el producto en su mesa, y repisas llenas de piezas iguales. Dos
    personas de cerca: con las tres del 2D cada una salía del tamaño de un dedo."""
    nombre = plan.get("objeto") or "pelota_beisbol"
    S.fabrica(lambda k, q, tam: _marcar_libre(sobre(nombre, q[0], q[1], q[2], tam)[0]))
    n = max(1, min(2, int(plan.get("grupo") or 2)))
    alto_mesa, y_mesa = 1.95, -0.95
    S.mesa(0.0, y_mesa, alto_mesa, 4.4, 1.15)
    alto = 2 * GRANDES[nombre] if nombre in GRANDES else 0.86 if nombre == "balon_americano" else 0.7 if nombre in lab3d.BALONES else 0.8
    for i in range(n):
        x = 0.0 if n == 1 else (-0.98, 0.98)[i]
        p = P.Personaje(f"obrero{i}", (x, 0.12, 0), 2.1, **(P.prota() if i == 0 else P.otro(1)))
        o, z = sobre(nombre, x, y_mesa + 0.12, alto_mesa, alto)
        o["en_mano"] = p.raiz.name.removesuffix("_raiz")
        coser(p, 1, frames, fps, Vector((x, y_mesa + 0.12, z)), alto / 2, 0.62 * i, aguja=nombre in lab3d.BALONES and nombre != "disco")
    enfocar((0.0, -0.4, 2.6))
    arriba = _cifra(plan, 0.0, 4.4, fps, maximo=3.6)
    return {**PLANO_MEDIO, "ancho": 1.8, "toma": 4, "puntos": _marco(-1.95, 1.95, 1.2, 4.1), "mira_z": (1.9 + max(arriba, 4.9)) / 2}


def _marcar_libre(o):
    for q in [o, *o.children_recursive]:           # adorno del fondo: nadie lo toca
        q["sin_choque"] = 1
    return o


def _croquet(plan, frames, fps):
    """El golpe prohibido: de frente al hoyo, un pie a cada lado de la línea y el putter como péndulo entre las piernas.
    La pelota rueda hacia la cámara y cae en el hoyo; entonces levanta la cara."""
    from mathutils import Quaternion
    p = P.Personaje("croquet", (0.0, 0.0, 0), 2.3, **P.prota())
    p.dedos_actor, p.cara_actor = {"r": "puno", "l": "puno"}, "amable"
    s, inc, abre = p.s, 27.0, 13.0
    r_bola, y0, y_hoyo = 0.13, -0.5 * s, -2.75
    blanco = E.material("lab_linea", (0.9, 0.9, 0.9), 0.8)
    for k in range(9):                              # la línea del tiro, a rayas, entre los dos pies
        y = 0.35 - k * 0.36
        if y - 0.1 > y_hoyo + 0.25:
            S.caja("linea_tiro", (0, y, 0.006), (0.05, 0.2, 0.008), blanco, 0)
    for radio, alto, col in ((0.27, 0.004, (0.85, 0.85, 0.85)), (0.235, 0.008, (0.004, 0.006, 0.005))):
        bpy.ops.mesh.primitive_cylinder_add(radius=radio, depth=0.004, location=(0, y_hoyo, alto), vertices=48)
        S._pon(bpy.context.object, "hoyo", E.material("lab_hoyo", col, 0.9))
    bola, _ = E.balon("golf", (0, y0, r_bola), r_bola, nombre="pelota_golf")
    S.hoyuelos(bola, r_bola)
    bola.rotation_mode = "XYZ"
    raiz_z = (p.muslo_l + p.pierna_l) * math.cos(math.radians(abre)) * 0.985 + 0.07 * s
    agarre = Vector((0.0, -0.3 * s, 0.02 * s))                       # el mango, en el torso
    giro = Matrix.Rotation(math.radians(inc), 3, "X")
    raiz = Vector((0, 0, raiz_z))
    G = raiz + giro @ agarre
    cabeza0 = Vector((0, y0 + r_bola + 0.05 * s, 0.045 * s))
    largo = (G - cabeza0).length
    palo = S.putter(largo, s)
    golpe = max(int(1.1 * fps), int(frames * 0.42))
    rueda = min(int(1.35 * fps), max(8, frames - golpe - 6))
    ang0 = math.atan2(G.y - cabeza0.y, G.z - cabeza0.z)               # el putter en reposo, un poco inclinado
    pr = pl = None
    for f in range(1, frames + 1):
        t = (f - golpe) / fps
        if t < -0.95:
            a = 3.0 * math.sin(2 * math.pi * 0.8 * (t + 0.95))          # mide el tiro
        elif t < 0:                                                  # atrás despacio y adelante acelerando
            a = 17 * _suave((t + 0.95) / 0.55) if t < -0.4 else 17 * math.cos(math.pi / 2 * (t + 0.4) / 0.4)
        else:
            a = -13 * math.sin(min(1.0, t / 0.3) * math.pi / 2) * (1 - 0.75 * _suave((t - 0.7) / 0.6))
        # a > 0 echa la cabeza del palo hacia atrás (+y)
        ang = ang0 - math.radians(a)
        d = Vector((0, -math.sin(ang), -math.cos(ang)))
        palo.location = G
        palo.rotation_quaternion = Quaternion((1, 0, 0), -ang)
        palo.keyframe_insert("location", frame=f)
        palo.keyframe_insert("rotation_quaternion", frame=f)
        manos = {}
        for lado, sx, baja in (("l", 1, -0.03), ("r", -1, 0.09)):     # la izquierda arriba y la derecha abajo
            punto = giro.transposed() @ (G + d * baja * s - raiz) + Vector((sx * 0.032 * s, 0.03 * s, 0.05 * s))
            previo = pl if lado == "l" else pr
            q, manos[lado] = P._brazo_hacia(s, sx, punto, previo, polo=(sx * 0.9, 0.15, -0.35))
            if lado == "l":
                pl = q
            else:
                pr = q
        sigue = _suave(t / 0.8)                                      # la mirada va con la pelota y luego a la cámara
        fin = _suave((t - rueda / fps - 0.1) / 0.4)
        ve = max(math.exp(-((f - c) / (0.24 * fps)) ** 2) for c in (0.45 * fps, golpe - 1.25 * fps))     # mide: mira el hoyo y regresa
        p.pose(f, pos=raiz, mira=0.0, inclina=inc, cabeza=12 * (1 - sigue) - 14 * sigue - (8 + 12 * math.sin(2 * math.pi * 0.7 * t)) * fin - 26 * ve,
               cabeza_gira=14 * fin * math.sin(2 * math.pi * 0.35 * t),
               eul_hombro_l=manos["l"][0], eul_codo_l=manos["l"][1], eul_hombro_r=manos["r"][0], eul_codo_r=manos["r"][1],
               pierna_l=6, pierna_r=6, rodilla_l=12, rodilla_r=12, tobillo_l=6, tobillo_r=6, abrep_l=-abre, abrep_r=-abre)
        k = max(0.0, min(1.0, (f - golpe) / rueda))
        y = y0 + (y_hoyo - y0) * (1 - (1 - k) ** 1.7)                 # rueda frenándose y cae al llegar
        cae = max(0.0, (f - golpe - rueda) / 4)
        bola.location = (0, y, r_bola - min(1.0, cae) * 3 * r_bola)
        bola.rotation_euler = ((y0 - y) / r_bola, 0, 0)
        bola.keyframe_insert("location", frame=f)
        bola.keyframe_insert("rotation_euler", frame=f)
    enfocar((0, -0.8, 1.6))
    arriba = _cifra(plan, 0.0, 4.6, fps, maximo=3.6)
    return {**PLANO_MEDIO, "ancho": 1.6, "toma": 4, "puntos": _marco(-0.95, 0.95, 0.05, 4.1) + [(-0.4, y_hoyo - 0.3, 0), (0.4, y_hoyo - 0.3, 0)],
            "mira_z": max(arriba, 4.2) / 2}
