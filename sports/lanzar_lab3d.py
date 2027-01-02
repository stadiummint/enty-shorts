"""Lanzar en el laboratorio 3D (ver sports/lab3d.py): el pitcher con su guante, el pase del americano y la jabalina.

En producción quien lanza salía bateando o pateando (revisión del 25 dic): aquí carga el brazo, da el paso, suelta y termina
el movimiento, con lo que lanza en la mano hasta el cuadro en que sale.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

import sports.personaje3d as P
from sports import manos_lab3d
from sports import modelos_lab3d as M

E = None                              # el módulo escena3d que corre (lo pone escena_lab3d.escena)
cuerpo = None                         # las medidas de quien actúa a cada muñeco (lo pone escena_lab3d: `cuerpo(p)`)
QUE = {"beisbol": "pelota_beisbol", "americano": "balon_americano", "atletismo": "jabalina"}      # si el guion no dice qué
RADIO = {"pelota_beisbol": 0.05, "balon_americano": 0.085, "jabalina": 0.016}                      # lo que rodea la mano, en partes de la escala
RUMBO = 0.98                          # hacia la derecha del cuadro y un poco a la cámara: se le ve la cara

# segundos respecto a la salida, mano derecha y mano izquierda vistas desde el torso (+x a su izquierda, -y al frente, z sobre la
# cadera), giro e inclinación del torso, y cadera y rodilla de cada pierna (la izquierda es la que da el paso)
_CLAVES = [(-1.30, (-0.07, -0.33, 0.28), (0.09, -0.33, 0.28), 0, 2, 3, 6, 3, 6),
           (-0.80, (-0.12, -0.26, 0.34), (0.08, -0.33, 0.34), -28, -2, 74, 92, 0, 10),
           (-0.42, (-0.40, 0.18, 0.50), (0.34, -0.40, 0.44), -46, -3, 46, 40, -8, 26),
           (-0.17, (-0.40, 0.08, 0.74), (0.36, -0.34, 0.40), -22, 4, 34, 22, -24, 22),
           (0.00, (-0.30, -0.26, 0.84), (0.32, -0.14, 0.26), 16, 12, 34, 32, -30, 18),
           (0.20, (0.02, -0.46, 0.34), (0.30, 0.02, 0.18), 44, 27, 34, 38, -26, 34),
           (0.48, (0.12, -0.36, 0.06), (0.30, 0.04, 0.12), 40, 26, 28, 34, -8, 40),
           (1.05, (-0.30, -0.10, 0.02), (0.30, -0.12, 0.05), 0, 4, 4, 9, 2, 9)]

_POLO = (-0.7, 0.35, -0.5)            # hacia dónde va el codo del brazo que lanza, visto desde el torso
# por dónde va la mano que lanza una pelota (segundos respecto a la salida, y la mano vista desde el torso). De la espera
# sube por delante del hombro hasta junto a la cabeza. Con las claves de arriba iba derecho de la barriga a atrás del hombro y
# pasaba pegada a él: el codo se cerraba a 16 grados y en ese cuadro el brazo daba la vuelta (control del 29 dic)
_QUE_LANZA = [(-1.30, (-0.07, -0.33, 0.28)), (-0.80, (-0.12, -0.26, 0.34)), (-0.58, (-0.33, -0.17, 0.55)), (-0.40, (-0.43, 0.02, 0.70)),
              (-0.17, (-0.40, 0.08, 0.74)), (0.00, (-0.30, -0.26, 0.84)), (0.20, (0.02, -0.46, 0.34)), (0.48, (0.12, -0.36, 0.06)),
              (1.05, (-0.30, -0.10, 0.02))]

# la jabalina se lleva arriba del hombro desde el principio, y el paso es de carrera: sin levantar la rodilla como el pitcher
_CON_JABALINA = [(-1.30, (-0.35, -0.02, 0.60), (0.27, -0.30, 0.22), -8, 1, 5, 8, 0, 8), (-0.80, (-0.38, 0.06, 0.60), (0.30, -0.36, 0.34), -30, -2, 30, 40, -2, 12),
                 (-0.42, (-0.42, 0.22, 0.56), (0.34, -0.40, 0.44), -46, -6, 40, 34, -10, 26)] + _CLAVES[3:]


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def jabalina(largo: float, pos=(0, 0, 0)):
    """La jabalina acostada a lo largo de +x: fuste claro con dos franjas, encordado rojo al centro y punta de metal."""
    blanco, rojo = E.material("lab_jab", (0.9, 0.9, 0.92), 0.35), E.material("lab_jab_r", (0.75, 0.04, 0.05), 0.7)
    metal = E.material("lab_jab_m", (0.4, 0.43, 0.48), 0.25, 0.9)
    r, partes = 0.011 * largo, []

    def tramo(a, b, r0, r1, mat):
        bpy.ops.mesh.primitive_cone_add(radius1=r0 * r, radius2=r1 * r, depth=(b - a) * largo, location=((a + b) / 2 * largo, 0, 0),
                                        rotation=(0, math.radians(90), 0), vertices=20)
        o = bpy.context.object
        o.data.materials.append(mat)
        partes.append(o)
    tramo(-0.5, -0.05, 0.35, 1.0, blanco)
    tramo(-0.05, 0.38, 1.0, 0.75, blanco)
    tramo(0.38, 0.5, 0.75, 0.05, metal)
    tramo(-0.07, 0.07, 1.4, 1.4, rojo)
    for x in (-0.3, 0.24):
        tramo(x, x + 0.025, 1.12, 1.12, rojo)
    bpy.ops.object.select_all(action="DESELECT")
    for o in partes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = partes[0]
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = "jabalina"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    o.location = pos
    o["sin_choque"] = 1
    return o


def _palma(brazo: Vector, frente: Vector, arriba: Vector) -> Vector:
    """Hacia dónde ve la palma que lleva la jabalina, según el antebrazo: hacia arriba, y con el brazo en alto, al frente."""
    k = abs(brazo.dot(arriba))
    ref = arriba * (1 - k) + frente * k
    return (ref - brazo * ref.dot(brazo)).normalized()


def lanzar(plan: dict, deporte: str, frames: int, fps: int, cifra, objeto3d) -> dict:
    sc = bpy.context.scene
    que = plan.get("objeto") if plan.get("objeto") in RADIO else QUE.get(deporte, "pelota_beisbol")
    plana = que == "jabalina"
    x0, y0 = -1.0, 0.0
    p = P.Personaje("lanza", (x0, y0, 0), 2.3, mira=RUMBO, **P.prota())
    s = p.s
    sale = max(1.45, min(0.5 * frames / fps, 3.0))
    f_sale = 1 + int(round(sale * fps))
    pr = pl = None
    poses = {}
    for f in range(1, frames + 1):
        t = (f - 1) / fps - sale
        der, izq, gira, inc, cl, rl, cr_, rr = P._curva(_CON_JABALINA if plana else _CLAVES, t)
        if not plana:                                                       # la pelota sube por delante del hombro
            der = Vector(manos_lab3d.curva(_QUE_LANZA, t)[0])
        vivo = _suave((-1.0 - t) / 0.3) + _suave((t - 0.9) / 0.4)          # antes y después respira y mira a la cámara
        aire = math.sin(2 * math.pi * 0.45 * t)
        der, izq = der + Vector((0, 0, 0.03 * aire * vivo)), izq + Vector((0, 0, 0.03 * aire * vivo))   # con 0.012 quedaba quieto
        pr, (hr, cr) = P._brazo_hacia(s, -1, der * s, pr, polo=_POLO)
        pl, (hl, cdl) = P._brazo_hacia(s, 1, izq * s, pl, polo=(0.7, 0.3, -0.6))
        poses[f] = dict(mira=RUMBO, inclina=inc, gira=gira, cabeza=-0.45 * inc - 2, cabeza_gira=-0.8 * gira - 38 * vivo, eul_hombro_r=hr,
                        eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cdl, pierna_l=cl, rodilla_l=rl, tobillo_l=rl - cl, pierna_r=cr_, rodilla_r=rr,
                        tobillo_r=rr - cr_, abrep_l=-5, abrep_r=-7)
        p.pose(f, pos=Vector((x0, y0, p.alto_cadera)), **poses[f])
    # el pie que carga siempre toca el piso: la cadera baja lo que haga falta en vez de que los pies floten
    pisa = p.alto_cadera - (0.04 * s + p.muslo_l + p.pierna_l)
    for f in range(1, frames + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        bajo = min(p.tobillo(lado).z if hasattr(p, "tobillo") else p.j[f"tobillo_{lado}"].matrix_world.translation.z for lado in "lr")
        avanza = 0.42 * _suave(((f - 1) / fps - sale + 0.6) / 0.55)         # el paso lo lleva hacia adelante
        p.raiz.location = (x0 + avanza * math.sin(RUMBO), y0 - avanza * math.cos(RUMBO), p.alto_cadera + pisa - bajo)
        p.raiz.keyframe_insert("location", frame=f)
    r = RADIO[que] * s
    tira = Vector((math.cos(0.18), -math.sin(0.18), 0.0))                   # hacia dónde va, en el piso
    sube = math.radians(34 if plana else 13 if que == "balon_americano" else 2)
    eje = (tira * math.cos(sube) + Vector((0, 0, 1)) * math.sin(sube)).normalized()
    # lo que lanza va en su mano (lista del 28 dic, 4; control del 29 dic): el brazo ya está puesto y la mano sale de él, con
    # el antebrazo girado y la muñeca doblada lo que dan (`manos_lab3d.mano_al_lanzar`; la jabalina, con la palma hacia donde
    # iba, hasta donde el antebrazo gira). Quien actúa copia los rumbos del brazo y lo que lleva se va con su mano: por eso se
    # pone desde aquí donde va a caer su puño, con sus medidas (`cuerpo`). Antes la mano iba a buscar la pelota, que se dejaba
    # donde el muñeco tenía la suya: con otro brazo la muñeca se doblaba hasta 100 grados de más y al soltar no la alcanzaba
    quien = cuerpo(p)
    hx, hy, hz = quien["hombro"]
    r_puno = r * (0.8 if que == "balon_americano" else 1.0)
    ruta, brazos = {}, {}
    for f in range(1, f_sale + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        codo, mano, hombro = (p.j[k].matrix_world.translation.copy() for k in ("codo_r", "mano_r", "hombro_r"))
        m = p.torso.matrix_world.to_3x3().normalized()
        suyo = p.torso.matrix_world @ (Vector((-hx, hy, hz)) * s)            # el hombro derecho de quien actúa
        # su brazo, con los rumbos del muñeco; con la mano abajo (antes de armar el tiro), abierto lo que piden sus hombros
        # y a plomo respecto a la cadera (el muñeco solo se queda con su brazo como va, y la pelota, en su mano)
        alto, ante = (Vector(v) for v in manos_lab3d.con_sus_hombros(
            tuple(suyo), tuple(hombro), tuple(mano), tuple(codo - hombro), tuple(mano - codo), (quien["brazo"] + quien["antebrazo"]) * s,
            "r", tuple(p.raiz.matrix_world.to_3x3().normalized() @ Vector((0, 0, 1))), tuple(m @ Vector((1, 0, 0))),
            a_plomo=quien["a_plomo"]))
        if plana:
            n = _palma(ante, m @ Vector((0, -1, 0)), Vector((0, 0, 1)))
            cabe = manos_lab3d.acomodar(tuple(alto), tuple(ante), tuple(ante), tuple(n), "r", manos_lab3d.EMPUNA)
            dedos, palma = cabe["dedos"], cabe["palma"]
        else:
            dedos, palma = manos_lab3d.mano_con(tuple(alto), tuple(ante), "r", *manos_lab3d.mano_al_lanzar((f - 1) / fps - sale))
        muneca = manos_lab3d.brazo_con(tuple(suyo), tuple(alto), tuple(ante), quien["brazo"] * s, quien["antebrazo"] * s)
        c = manos_lab3d.llevado(muneca, dedos, palma, manos_lab3d.PALMA * quien["nudillo"] * s, quien["palma"] * s, r_puno)
        dedos, palma = Vector(dedos), Vector(palma)
        ruta[f] = (Vector(c), Matrix((dedos, palma, dedos.cross(palma))).transposed())
        brazos[f] = (alto, ante)
    sc.frame_set(1)
    p.gestos = [(1, frames, {"l": "relajada"})]
    p.soltar = (min(frames, f_sale + 2), frames)
    p.guante_puesto = que == "pelota_beisbol"
    p.cara_actor = "amable"
    # lo que se lanza: en la mano y luego con la gravedad del mundo
    o = jabalina(1.55 * s) if plana else objeto3d(que, (0, 0, 0), 2 * r)
    p.agarres = [{"ruta": ruta, "r": r_puno, "manos": {"r": ((0, -1, 0), (1, 0, 0))}, "brazos": {"r": brazos}, "lleva": o.name,
                  "dedos": "manubrio" if plana else "agarra"}]
    if que == "balon_americano":
        o.rotation_mode = "XYZ"
    o["en_mano"], o["sin_choque"] = "lanza", 1
    o["en_mano_hasta"] = f_sale                                 # después va volando: ya no cuenta para el encuadre
    o.rotation_mode = "QUATERNION"
    largo = Vector((1, 0, 0))
    vel = eje * (11.5 if plana else 13.0 if que == "balon_americano" else 17.0)
    previo = None
    for f in range(1, frames + 1):
        if f <= f_sale:
            c = ruta[f][0]
            lleva = _suave(((f - 1) / fps - sale + 0.9) / 0.5)              # la punta baja a la línea del tiro mientras carga
            d = (tira + Vector((0, 0, 0.22))).lerp(eje, lleva) if plana else (tira * 0.8 + Vector((0, 0, 0.5 * (1 - lleva))))
            vuelta = 0.0
        else:
            t = (f - f_sale) / fps
            c = ruta[f_sale][0] + vel * t + Vector((0, 0, -4.9 * t * t))
            d = vel + Vector((0, 0, -9.8 * t)) if que != "pelota_beisbol" else tira
            vuelta = t * (26.0 if que == "balon_americano" else 14.0 if que == "pelota_beisbol" else 0.0)
        g = (Matrix.Rotation(vuelta, 3, d.normalized()) @ largo.rotation_difference(d).to_matrix()).to_quaternion()
        if previo is not None and g.dot(previo) < 0:
            g.negate()
        previo = g
        o.location, o.rotation_quaternion = c, g
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_quaternion", frame=f)
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    arriba = cifra(0.0, 6.0 if plana else 5.3) if con_cifra else 5.0
    return {"mira_fija": True, "cerca": 4.5, "cifra_lista": True, "ancho": 1.9, "toma": 4, "mira_z": (0.1 + arriba) / 2 if con_cifra else 2.5,
            "puntos": [(x, y0, z) for x in (-1.8, 1.05) for z in (0.05, 4.5)]}


def poner_guante(p, act, cuadros: list) -> None:
    """El guante de béisbol en la mano izquierda del actor, con la palma y los dedos de su mano."""
    from sports import actuacion_lab3d as A
    antes = set(bpy.data.objects)
    h = 0.33 * p.s
    g = M.guante((0, 0, 0), h)
    for o in set(bpy.data.objects) - antes:
        if o.name.startswith("pelota_guante"):                 # la pelota la trae en la otra mano
            bpy.data.objects.remove(o, do_unlink=True)
    m = A._Mano(act, "l")
    hueso = act.pb["FK-Hand.L"]
    sc = bpy.context.scene
    g.rotation_mode = "QUATERNION"
    previo = None
    for f in cuadros:
        sc.frame_set(f)
        act._upd()
        w = act.rig.matrix_world @ hueso.matrix @ hueso.bone.matrix_local.inverted()
        giro = w.to_3x3().normalized()
        z, y = giro @ m.dir, -(giro @ m.abajo)
        q = Matrix((y.cross(z), y, z)).transposed().to_quaternion()
        if previo is not None and q.dot(previo) < 0:
            q.negate()
        previo = q
        g.location, g.rotation_quaternion = w @ m.palma() + z * 0.14 * h - y * 0.02 * h, q
        g.keyframe_insert("location", frame=f)
        g.keyframe_insert("rotation_quaternion", frame=f)
