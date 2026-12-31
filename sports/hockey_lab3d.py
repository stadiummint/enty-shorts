"""El hockey del laboratorio 3D (ver sports/lab3d.py). La jugada contada desde la portería: el protagonista va en cuclillas con
sus protecciones, su guante y su palo ancho, y el rival le tira de verdad (sin máscara el disco le pega en la cara; con ella,
lo atrapa). La de siempre (`patinar`): sale de su zona patinando con el disco pegado al palo y un rival detrás. Y quienes
limpian el hielo a mano."""
from __future__ import annotations

import math
import random

import bpy
from mathutils import Matrix, Vector

import sports.personaje3d as P
from sports import bateo_lab3d, golf_lab3d, manos_lab3d, palmas_lab3d, patin_lab3d, piernas_lab3d, tiro_lab3d
from sports import tiempos as T
from sports import modelos_lab3d as M
from sports import sets_lab3d as S

E = None                                 # el módulo escena3d que corre (lo pone escena_lab3d)
cuerpo = None                            # las medidas de quien actúa a cada muñeco (lo pone escena_lab3d)
RADIO = 0.13
CUCHILLA = 0.050                         # lo que miden las cuchillas de los patines, en partes de la escala del personaje


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def calzar(p) -> None:
    """Sube a la persona lo que miden las cuchillas de sus patines (las pone `equipar`, al final)."""
    p.con_patines = True
    p.alto_cadera += CUCHILLA * p.s
    p.raiz.location.z += CUCHILLA * p.s


def _seguir(cosas: list) -> None:
    """Cada cosa va con su articulación, cuadro por cuadro: (objeto, vacío, dónde va en sus coordenadas). No cuelga del muñeco
    porque lo que cuelga de él se esconde cuando entra el actor. Lo que va con una mano queda anotado en `lleva`: quien
    actúa al muñeco deja esa mano donde va la del muñeco (actuacion_lab3d.con_sus_rumbos), o el palo se quedaría flotando."""
    sc = bpy.context.scene
    for q in P.PERSONAJES:
        for lado in "lr":
            if any(j is q.j[f"mano_{lado}"] for _, j, _ in cosas):
                q.__dict__.setdefault("lleva", {"l": set(), "r": set()})[lado].update(range(1, sc.frame_end + 1))
    for f in range(1, sc.frame_end + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        for o, j, lugar in cosas:
            m = j.matrix_world @ Matrix.Translation(lugar)
            o.rotation_mode = "QUATERNION"
            o.location, giro = m.translation, m.to_quaternion()
            o.rotation_quaternion = giro if giro.dot(o.rotation_quaternion) >= 0 else -giro
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_quaternion", frame=f)
    sc.frame_set(1)


def equipar(p, portero: bool = True) -> None:
    """Las cuchillas de los patines y, al portero, las protecciones de las piernas (cuero acolchado, con sus costuras) y el
    guante de atrapar. Va cuando la persona ya se mueve."""
    if getattr(p, "equipado", False):
        return
    p.equipado = True
    s, cosas = p.s, []
    cuero, costura = E.material("lab_proteccion", (0.42, 0.22, 0.09), 0.6), E.material("lab_proteccion_c", (0.20, 0.095, 0.035), 0.65)
    for lado in "lr":
        if getattr(p, "con_patines", False):
            acero, poste = E.material("lab_cuchilla", (0.75, 0.78, 0.82), 0.2, 1.0), E.material("lab_patin", (0.03, 0.03, 0.035), 0.4)
            o = S._juntar([S.caja("cuchilla", (0, 0, -0.032 * s), (0.010 * s, 0.27 * s, 0.034 * s), acero, 0.004 * s),
                           *[S.caja("poste", (0, y * s, 0.001 * s), (0.026 * s, 0.050 * s, 0.038 * s), poste, 0.004 * s) for y in (-0.080, 0.080)]], "patin", (0, 0, 0))
            cosas.append((o, p.j[f"tobillo_{lado}"], (0, -0.055 * s, -0.034 * s)))
        if not portero:
            continue
        largo = 1.10 * p.pierna_l
        partes = [S.caja("proteccion", (0, 0, 0), (0.20 * s, 0.055 * s, largo), cuero, 0.026 * s)]
        for k in range(-2, 3):
            partes.append(S.caja("acolchado", (k * 0.037 * s, -0.030 * s, -0.01 * s), (0.030 * s, 0.030 * s, largo * 0.93), cuero, 0.014 * s))
        for z in (-0.30, 0.0, 0.30):
            partes.append(S.caja("correa", (0, -0.002 * s, z * largo), (0.206 * s, 0.060 * s, 0.022 * s), costura, 0.006 * s))
        cosas.append((S._juntar(partes, "proteccion", (0, 0, 0)), p.j[f"rodilla_{lado}"], (0, -0.092 * s, -0.42 * p.pierna_l)))
    if portero:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=20, location=(0, 0, 0))
        g = S._pon(bpy.context.object, "guante", cuero)
        for v in g.data.vertices:                                # una manopla honda: la palma se hunde
            x, y, z = v.co
            v.co = Vector((x * 0.115, y * 0.050 + (0.040 * (1 - x * x - z * z) if y < 0 else 0.0), z * 0.135)) * s
        for q in g.data.polygons:
            q.use_smooth = True
        cosas.append((g, p.j["mano_l"], (0, -0.02 * s, -0.075 * s)))
    for o, _, _ in cosas:
        o["sin_choque"], o["en_mano"] = 1, p.raiz.name.removesuffix("_raiz")
    _seguir(cosas)


def _palo(s: float):
    """El palo del portero: mango, la parte ancha de abajo y la hoja sobre el hielo. Su origen es el talón de la hoja, el mango va
    hacia +z."""
    madera, cinta = E.material("lab_palo", (0.62, 0.38, 0.16), 0.5), E.material("lab_palo_c", (0.02, 0.02, 0.022), 0.8)
    o = S._juntar([S.caja("mango", (0, 0, 0.52 * s), (0.030 * s, 0.020 * s, 0.62 * s), madera, 0.005 * s),
                   S.caja("ancho", (0, 0, 0.13 * s), (0.075 * s, 0.022 * s, 0.30 * s), madera, 0.006 * s),
                   S.caja("hoja", (0.085 * s, 0, 0.0), (0.24 * s, 0.022 * s, 0.075 * s), cinta, 0.008 * s, rot=(0, math.radians(18), 0)),
                   S.caja("puno", (0, 0, 0.83 * s), (0.034 * s, 0.024 * s, 0.05 * s), cinta, 0.006 * s)], "palo", (0, 0, 0))
    o["sin_choque"] = 1
    return o


def _palo_de_tiro(p, suyo: dict):
    """El palo de quien dispara: más largo y delgado que el del portero, con la hoja al ángulo con que pega plana en el hielo
    (`tiro_lab3d.acuesta`). Su origen es el talón de la hoja, el mango va hacia +z y la punta de la hoja hacia +x."""
    s, acuesta, mide = p.s, math.radians(tiro_lab3d.acuesta(suyo)), tiro_lab3d.largo(suyo) + tiro_lab3d.ASOMA
    madera, cinta = E.material("lab_palo", (0.62, 0.38, 0.16), 0.5), E.material("lab_palo_c", (0.02, 0.02, 0.022), 0.8)
    r, (a, b, c) = tiro_lab3d.R_PALO, tiro_lab3d.HOJA
    medio = 0.42 * a
    o = S._juntar([S.caja("mango", (0, 0, 0.5 * mide * s), (1.9 * r * s, 1.5 * r * s, mide * s), madera, 0.005 * s),
                   S.caja("hoja", (medio * math.cos(acuesta) * s, 0, -medio * math.sin(acuesta) * s), (a * s, b * s, c * s), cinta, 0.008 * s,
                          rot=(0, acuesta, 0)),
                   S.caja("puno", (0, 0, (mide - 0.07) * s), (2.1 * r * s, 1.7 * r * s, 0.14 * s), cinta, 0.006 * s)], "palo", (0, 0, 0))
    o["sin_choque"] = 1
    o.rotation_mode = "QUATERNION"
    return o


def con_su_palo(bate):
    """`personaje3d.bate` de producción, menos el palo de hockey: el del laboratorio no cuelga de una muñeca del muñeco, va por
    el mundo entre las dos manos (`disparar`). Regresa lo mismo: dónde
    queda el disco al pegarle, pegado a la cara de la hoja. La producción no cambia."""
    def armado(p, *a, **k):
        if not k.get("hockey"):
            return bate(p, *a, **k)
        s, nombre = p.s, p.raiz.name.removesuffix("_raiz")
        suyo = cuerpo(p)
        palo = p.palo_de_tiro = _palo_de_tiro(p, suyo)
        palo["utileria"] = palo["en_mano"] = nombre
        if not getattr(p, "con_patines", False):
            calzar(p)
        p.abrigado = True                                                 # en el hielo, con mangas y no de tirantes
        acuesta, lejos = math.radians(tiro_lab3d.acuesta(suyo)), 0.55 * tiro_lab3d.HOJA[0]
        return P._vacio("punto_dulce", palo, (lejos * math.cos(acuesta) * s,
                                                0.5 * tiro_lab3d.HOJA[1] * s + E.RADIO_BALON["hockey"], -lejos * math.sin(acuesta) * s))
    return armado


def con_las_dos_manos(batear):
    """`personaje3d.batear` de producción, menos para quien lleva el palo de hockey del laboratorio (`disparar`)."""
    def tira(p, f0, fps, pos, mira, *a, **k):
        if getattr(p, "palo_de_tiro", None) is None:
            return batear(p, f0, fps, pos, mira, *a, **k)
        return disparar(p, f0, fps, pos, mira)
    return tira


def disparar(p, f0: int, fps: int, pos, mira: float) -> int:
    """El disparo de `tiro_lab3d` en lugar del golpe bajo de producción, con sus mismos cuadros y regresando lo mismo: el
    cuadro del golpe. Las muñecas del muñeco van a donde van las de quien lo actúa, con sus propios brazos."""
    golpe = f0 + int(0.55 * fps)
    # los patines lo suben: la hoja baja eso más para quedar en el hielo
    patin = CUCHILLA if getattr(p, "con_patines", False) else 0.0
    _con_el_palo(p, f0, golpe, fps, pos, mira, tiro_lab3d, p.palo_de_tiro, lambda palos: {f: tiro_lab3d.ejes(d) for f, d in palos.items()}, patin)
    p.cara_actor = "atento"
    p.caras = [(1, "atento"), (golpe + int(0.9 * fps), "feliz")]
    equipar(p, portero=False)
    return golpe


def _con_el_palo(p, f0: int, golpe: int, fps: int, pos, mira: float, jugada, palo, ejes, sube: float = 0.0) -> None:
    """Posa al muñeco en `jugada` (`tiro_lab3d` o `golf_lab3d`), que lleva el `palo` con las dos manos. Queda posado de su primer
    cuadro al último de la escena (`con_palo`: ninguna otra jugada lo vuelve a posar), con los pies en el piso. El palo va por
    el mundo y cada mano es un agarre (`agarres`), como el bate (`escena_lab3d._swing_del_laboratorio`): quien lo actúa lo
    empuña al vestirse y el control mide lo que le pide a sus muñecas. `ejes`, de {cuadro: hacia dónde va el palo} a {cuadro:
    sus tres ejes}, todo visto desde la raíz. `sube`: lo que el calzado lo levanta del piso."""
    sc, s, suyo = bpy.context.scene, p.s, cuerpo(p)
    mio = {"hombro": (0.22, 0.0, 0.47), "brazo": 0.28, "antebrazo": 0.29}
    p.torso.rotation_mode = "ZYX"                                         # primero gira y luego se inclina (`bateo_lab3d.torso`)
    al_mundo = Matrix.Rotation(mira, 3, "Z")
    rutas, codos, previo, giro_previo = {"l": {}, "r": {}}, {"l": {}, "r": {}}, {}, None
    poses = {f: jugada.pose((f - golpe) / fps, not getattr(p, "ve_la_porteria", False))
             for f in range(min([f0, *p.__dict__.get("puestas", ())]), sc.frame_end + 1)}
    brazos = {f: jugada.brazos(suyo, dict(q, alto=q["alto"] + sube)) for f, q in poses.items()}
    ejes = ejes({f: b["palo"] for f, b in brazos.items()})
    for f, q in poses.items():
        rota, b = bateo_lab3d.torso(q["giro"], q["inclina"]), brazos[f]
        cadera, piernas = q["alto"] - piernas_lab3d.CADERA - piernas_lab3d.TOBILLO, {}
        for lado, sx in (("l", 1.0), ("r", -1.0)):                        # cada pie se queda en su sitio
            abre = math.degrees(math.atan2(jugada.ABRE_PIES - sx * q["raiz"] - piernas_lab3d.SEPARA, cadera))
            una = piernas_lab3d.plantada(cadera * s, p.muslo_l, p.pierna_l, 0.0, abre=abre)
            piernas.update({f"{n}_{lado}": una[n] for n in ("pierna", "rodilla", "tobillo")}, **{f"abrep_{lado}": -abre})
        al_torso, eul = tuple(zip(*rota)), {}
        for lado, sx in (("l", 1.0), ("r", -1.0)):
            hombro = (sx * mio["hombro"][0], mio["hombro"][1], mio["hombro"][2])
            codo, llega, _ = manos_lab3d.codo_de(hombro, manos_lab3d._por(al_torso, b[lado]["muneca"]), mio["brazo"], mio["antebrazo"],
                                                 manos_lab3d._por(al_torso, b[lado]["polo"]))
            ang = previo[lado] = P._angulos_brazo((Vector(codo) - Vector(hombro)).normalized(), (Vector(llega) - Vector(codo)).normalized(),
                                                  previo.get(lado))
            eul[lado] = ((ang[0], 0.0, ang[1]), (-ang[2], 0.0, ang[3]))
        raiz = Vector((pos[0], pos[1], p.base.z + (q["alto"] + sube) * s)) + al_mundo @ Vector((q["raiz"] * s, 0.0, 0.0))
        cabeza, cabeza_gira = tiro_lab3d.mirada(rota, q["ve"])
        p.pose(f, pos=raiz, mira=mira, inclina=q["inclina"], gira=q["giro"], cabeza=cabeza, cabeza_gira=cabeza_gira,
               eul_hombro_l=eul["l"][0], eul_codo_l=eul["l"][1], eul_hombro_r=eul["r"][0], eul_codo_r=eul["r"][1], **piernas)
        giro = (al_mundo @ Matrix(ejes[f]).transposed()).to_quaternion()
        if giro_previo is not None and giro_previo.dot(giro) < 0:
            giro.negate()
        giro_previo = giro.copy()
        palo.location, palo.rotation_quaternion = raiz + al_mundo @ (Vector(b["talon"]) * s), giro
        palo.keyframe_insert("location", frame=f)
        palo.keyframe_insert("rotation_quaternion", frame=f)
        for lado in "lr":
            dedos, palma = al_mundo @ Vector(b[lado]["dedos"]), al_mundo @ Vector(b[lado]["palma"])
            rutas[lado][f] = (raiz + al_mundo @ (Vector(b[lado]["centro"]) * s), Matrix((dedos, palma, dedos.cross(palma))).transposed())
            codos[lado][f] = tuple(al_mundo @ Vector(b[lado]["polo"]))
    p.agarres = [{"ruta": rutas[lado], "r": jugada.R_PALO * s, "manos": {lado: ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0))},
                  "codos": {lado: codos[lado]}, "dedos": "manubrio"} for lado in "lr"]
    p.lleva = {"l": set(), "r": set()}                                    # ninguna mano sigue a la del muñeco: van al palo
    p.con_palo = True


def palo_de_golf(p):
    """El palo de golf del laboratorio, en lugar del de producción, y regresando lo mismo: el palo y dónde queda la pelota al
    pegarle, pegada a su cara. Va por el mundo entre las dos manos (`golf_lab3d`), no colgado de una muñeca. Su origen es
    donde la vara entra a la cabeza, el mango va hacia +z y la punta de la cabeza hacia +x."""
    G, s, suyo, nombre = golf_lab3d, p.s, cuerpo(p), p.raiz.name.removesuffix("_raiz")
    acuesta, mide, (a, b, c) = math.radians(G.acuesta(suyo)), G.largo(suyo) + G.ASOMA, G.CABEZA
    acero, negro = E.material("lab_palo_g", (0.62, 0.65, 0.70), 0.28), E.material("lab_palo_c", (0.02, 0.02, 0.022), 0.8)
    medio, mango = 0.38 * a, 0.42
    o = S._juntar([S.caja("vara", (0, 0, 0.5 * (mide - 0.3) * s), (0.017 * s, 0.017 * s, (mide - 0.3) * s), acero, 0.006 * s),
                   S.caja("cabeza", (medio * math.cos(acuesta) * s, 0, -medio * math.sin(acuesta) * s), (a * s, b * s, c * s), acero, 0.016 * s,
                          rot=(0, acuesta, 0)),
                   S.caja("mango", (0, 0, (mide - 0.5 * mango) * s), (2.0 * G.R_PALO * s, 2.0 * G.R_PALO * s, mango * s), negro, 0.008 * s)],
                  "palo", (0, 0, 0))
    o["sin_choque"], o["utileria"], o["en_mano"] = 1, nombre, nombre
    o.rotation_mode = "QUATERNION"
    return o, P._vacio("punto_dulce", o, (medio * math.cos(acuesta) * s, 0.5 * b * s + E.RADIO_BALON["golf"], -medio * math.sin(acuesta) * s))


def golpe_de_golf(p, f0: int, fps: int, pos, mira: float, palo) -> int:
    """El golpe de `golf_lab3d` en lugar del swing de producción, con sus mismos cuadros y regresando lo mismo: el del golpe."""
    golpe = T.f_swing(fps, f0)[1]
    _con_el_palo(p, f0, golpe, fps, pos, mira, golf_lab3d, palo, lambda palos: golf_lab3d.ejes(palos, golpe))
    p.cara_actor = "atento"
    p.caras = [(1, "atento"), (golpe + int(0.9 * fps), "feliz")]
    return golpe


def disco_de_verdad(modulo) -> None:
    """El disco de producción, que se leía como una bola negra: es un cilindro, pero todo él con el sombreado redondeado y
    girado al azar sobre el hielo. Aquí sus dos caras van planas, con la orilla apenas matada, descansa acostado y sale girando
    sobre sí mismo, no dando tumbos. La producción no cambia: `modulo` es el escena3d que corre el laboratorio."""
    if getattr(modulo.balon, "disco", False):
        return
    balon, tiro = modulo.balon, modulo.tiro

    def con_canto(tipo, *a, **k):
        o, forma = balon(tipo, *a, **k)
        if tipo == "hockey":
            for q in o.data.polygons:
                q.use_smooth = False
            b = o.modifiers.new("canto", "BEVEL")
            b.width, b.segments, b.limit_method, b.angle_limit = 0.09 * max(o.dimensions.x, o.dimensions.y), 3, "ANGLE", math.radians(40)
            o.rotation_euler = (0.0, 0.0, 0.0)
            o["disco"] = 1
        return o, forma

    def raso(o, forma, desde, hasta, f0, vuelo, fps, *a, **k):
        f1 = tiro(o, forma, desde, hasta, f0, vuelo, fps, *a, **k)
        if o.get("disco"):
            for f in range(f0, f1 + 1):
                o.rotation_euler = (0.0, 0.0, 14.0 * (f - f0) / fps)
                o.keyframe_insert("rotation_euler", frame=f)
        return f1

    con_canto.disco = True
    modulo.balon, modulo.tiro = con_canto, raso


def _baja(p, f: int, pos, hondo: float, **a) -> None:
    """En cuclillas de portero, con los pies planos en el hielo; `hondo` de 0 (de pie) a 1."""
    m, k, ab = 8 + 34 * hondo, 14 + 52 * hondo, 7 + 11 * hondo
    r = math.radians
    z = (p.muslo_l * math.cos(r(m)) + p.pierna_l * math.cos(r(k - m))) * math.cos(r(ab)) + (0.07 + CUCHILLA) * p.s
    p.pose(f, pos=Vector((pos[0], pos[1], z)), pierna_l=m, pierna_r=m, rodilla_l=k, rodilla_r=k, abrep_l=-ab, abrep_r=-ab, tobillo_l=k - m, tobillo_r=k - m, **a)


def portero(plan: dict, frames: int, fps: int, cifra) -> dict:
    idx, con_mascara = plan.get("idx", 0), plan.get("gorro") == "mascara_portero"
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    sitio, s = Vector((0.0, 0.5, 0.0)), 2.3
    # la toma de cerca de la máscara va antes del tiro, cuando no hay cifra que leer
    corte = int(0.46 * frames) if con_mascara and not con_cifra else 0
    golpe = max(int(0.62 * fps), corte + int(0.20 * (frames - corte)) if corte else int(0.34 * frames))
    llega = golpe + max(5, int(0.34 * fps))
    E.porteria((0.0, 1.75, 0), ancho=4.4, alto=2.9)
    p = P.Personaje("portero", tuple(sitio), s, mira=0.0, **P.prota())
    p.dedos_actor, p.cara_actor = {"r": "puno", "l": "relajada"}, "amable"
    calzar(p)
    palo = _palo(s)
    palo["en_mano"] = "portero"
    # el que tira, de espaldas a la cámara
    va = Vector((1.9, -3.1, 0))
    q = P.Personaje("rival", tuple(va), s, mira=math.radians(112), **P.otro(1))
    q.ve_la_porteria = True                                              # de espaldas a la cámara: no voltea a verla
    dulce = P.bate(q, golf=True, hockey=True)
    ini = max(1, golpe - int(0.55 * fps))
    P.parado(q, 1, ini, fps, mira=math.radians(112))
    P.batear(q, ini, fps, tuple(va)[:2], math.radians(112), golf=True)
    sc = bpy.context.scene
    sc.frame_set(golpe)
    bpy.context.view_layer.update()
    sale = dulce.matrix_world.translation.copy()
    sale -= Matrix.Rotation(math.radians(112), 3, "Z") @ Vector((E.RADIO_BALON["hockey"] - RADIO, 0, 0))     # este disco es más chico
    sale.z = 0.05
    pr = pl = None
    quien = cuerpo(p) if cuerpo else {"hombro": (0.22, 0.0, 0.47), "brazo": 0.28, "antebrazo": 0.29}
    hombros = {sx: Vector((sx * quien["hombro"][0], quien["hombro"][1], quien["hombro"][2])) * s for sx in (1, -1)}     # en su torso
    brazo = (quien["brazo"] + quien["antebrazo"]) * s
    p.lleva = {"l": set(), "r": set(range(1, frames + 1))}                # la mano del palo no va suelta nunca: lo lleva
    for f in range(1, frames + 1):
        t, u = (f - 1) / fps, (f - llega) / fps
        vaiven = math.sin(2 * math.pi * 0.55 * t)
        alerta = _suave((f - golpe + 0.5 * fps) / (0.4 * fps))
        tras = _suave(u / 0.10) if f >= llega else 0.0                    # el golpe, o la atrapada
        hondo = 0.62 + 0.30 * alerta - (0.45 * _suave((u - 0.5) / 0.6) if u > 0 else 0.0)
        pide = Vector((0.40, -0.34, 0.16)) * s                            # el guante listo, abierto al frente
        cab, gira, ladea = -20 - 6 * alerta, 10 * math.sin(0.9 * t) * (1 - alerta), 2.5 * vaiven * (1 - alerta)
        inclina = 24 + 8 * alerta
        if con_mascara:
            pide = pide.lerp(Vector((0.46, -0.30, 0.50)) * s, _suave((f - llega + 7) / 7))
            if u > 0.55:                                                  # la enseña: ahí está
                pide = pide.lerp(Vector((0.42, -0.26, 0.66)) * s, _suave((u - 0.55) / 0.4))
                inclina -= 16 * _suave((u - 0.55) / 0.5)
                cab += 12 * _suave((u - 0.55) / 0.5)
        elif tras:                                                        # se echa hacia atrás y se lleva la mano a la cara
            inclina -= 26 * tras - 16 * _suave((u - 0.35) / 0.5)
            cab -= 16 * tras * (1 - _suave((u - 0.3) / 0.4)) - 26 * _suave((u - 0.3) / 0.5)
            gira += 24 * tras
            pide = pide.lerp(Vector((0.10, -0.24, 0.62)) * s, _suave((u - 0.12) / 0.30))
        if u > 0.5:                                                       # respira: ni un momento congelado
            pide = pide + Vector((0.012 * vaiven, 0, 0.035 * math.sin(2 * math.pi * 0.7 * t))) * s
        # las dos manos, a donde alcanza quien lo actúa: el actor alto tiene los hombros más arriba y no llegaba al punto del
        # palo, junto a la rodilla (le faltaban 7 cm): el palo se quedaba donde va la mano del muñeco, a 36 mm de la suya
        palo_en = manos_lab3d.al_alcance(tuple(Vector((-0.30, -0.36, 0.02 + 0.035 * vaiven)) * s), tuple(hombros[-1]), brazo)
        pide = Vector(manos_lab3d.al_alcance(tuple(pide), tuple(hombros[1]), brazo))
        pr, (hr, cr) = P._brazo_hacia(s, -1, Vector(palo_en), pr, polo=(-0.7, 0.3, -0.4))
        pl, (hl, cl) = P._brazo_hacia(s, 1, pide, pl, polo=(0.7, 0.3, -0.5))
        _baja(p, f, sitio + Vector((0.05 * vaiven, 0, 0)), hondo, inclina=inclina, ladea=ladea, cabeza=cab, cabeza_gira=gira,
              eul_hombro_r=hr, eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cl)
    disco, _ = E.balon("hockey", tuple(sale), RADIO)
    disco["en_mano"] = "portero"
    disco.rotation_mode = "XYZ"
    donde = None
    for f in range(1, frames + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        mano = p.j["mano_r"].matrix_world.translation
        pie = Vector((mano.x + 0.34, min(mano.y - 0.25, sitio.y - 0.62), 0.09))
        palo.location = pie
        palo.rotation_euler = (mano + Vector((0, 0, 0.0)) - pie).to_track_quat("Z", "Y").to_euler()
        palo.keyframe_insert("location", frame=f)
        palo.keyframe_insert("rotation_euler", frame=f)
        if con_mascara:                                                   # la palma del guante
            meta = p.j["mano_l"].matrix_world @ Vector((0, -0.075 * s, -0.08 * s))
        else:
            meta = p.cabeza.matrix_world @ Vector((0.03 * s, -0.17 * s, 0.09 * s))
        if f == llega:
            donde = meta.copy()
        giro = (0.3 + 0.9 * f, 0.4 * f, 0) if golpe < f < llega else (0.0, 0.0, 0.0)
        if f <= golpe:
            lugar = sale
        elif f >= llega and con_mascara:
            lugar, giro = meta, (math.radians(75), 0, 0)
        elif f >= llega:                                                  # rebota y cae al hielo
            t = (f - llega) / fps
            lugar = donde + Vector((-1.5 * t, -1.6 * t, 1.3 * t - 4.9 * t * t))
            if lugar.z < 0.05:
                lugar.z = 0.05
            else:
                giro = (7 * t, 5 * t, 0)
        elif f == (golpe + llega) // 2:                                   # sale raso y se levanta al final
            lugar = sale.lerp(meta, 0.5) - Vector((0, 0, 0.16 * meta.z))
        else:
            lugar = None
        if lugar is not None:
            disco.location, disco.rotation_euler = lugar, giro
            disco.keyframe_insert("location", frame=f)
            disco.keyframe_insert("rotation_euler", frame=f)
    for c in E.curvas(disco):
        for k in c.keyframe_points:
            k.interpolation = "LINEAR"
    equipar(p)
    piso = 4.8
    if con_cifra:
        cifra(0.0, piso)
    c = Vector((0.12, sitio.y, 3.2 if con_cifra else 1.95))
    lejos = 9.7 if con_cifra else 9.2
    juego = (corte + 1 if corte else 1, frames, c + Vector((-0.9, -lejos, 0.5)), c + Vector((-0.5, -lejos * 0.90, 0.3)), c, c + Vector((0.05, 0, 0)), 31)
    r = {"ancho": 2.7, "mira_z": 2.4, "mira_fija": True, "cifra_lista": True, "tomas": [juego]}
    if corte:
        m = Vector((0.03, sitio.y - 0.55, 2.62))
        lado = -1 if idx % 2 else 1
        r["tomas"] = [(1, corte, m + Vector((1.5 * lado, -4.3, -0.15)), m + Vector((0.8 * lado, -3.7, -0.10)), m, m + Vector((0, 0, 0.03)), 46), juego]
    return r


# ---------------------------------------------------------------- patinar con el disco

CADERA = 0.74                            # a qué altura va la cadera de quien patina (de pie son 0.94), en partes de la escala
ZANCADA = 1.30                           # segundos de una zancada completa: empuja con una pierna y luego con la otra


def _palo_de_jugador(s: float, mide: float):
    """El palo de un jugador: mango delgado con su cinta y la hoja curva. Su origen es el talón de la hoja; el mango va hacia +z
    y la hoja hacia -y."""
    madera, cinta = E.material("lab_palo_j", (0.70, 0.45, 0.20), 0.45), E.material("lab_palo_c", (0.02, 0.02, 0.022), 0.8)
    largo = mide * s
    hoja = [S.caja("hoja", (0.010 * s * k * k * 0.25, -(0.03 + 0.055 * k) * s, 0.012 * s), (0.016 * s, 0.062 * s, 0.075 * s), cinta, 0.005 * s, rot=(0, 0, 0.07 * k)) for k in range(5)]
    o = S._juntar([S.caja("mango", (0, 0, 0.5 * largo), (0.024 * s, 0.032 * s, largo), madera, 0.006 * s),
                   S.caja("puno", (0, 0, 0.93 * largo), (0.030 * s, 0.038 * s, 0.15 * largo), cinta, 0.007 * s), *hoja], "palo_j", (0, 0, 0))
    o["sin_choque"] = 1
    return o


def _pie_que_patina(u: float) -> tuple:
    """Dónde va un pie durante la zancada, en partes de la escala: (hacia afuera, hacia adelante, cuánto se levanta). Se desliza
    debajo del cuerpo, empuja hacia afuera y atrás, y regresa por el aire a ras del hielo."""
    u %= 1.0
    if u < 0.46:
        k = _suave(u / 0.46)
        return -0.015 + 0.03 * k, 0.10 - 0.09 * k, 0.0
    if u < 0.76:
        k = _suave((u - 0.46) / 0.30)
        return 0.015 + 0.335 * k, 0.01 - 0.27 * k, 0.0
    k = (u - 0.76) / 0.24
    q = _suave(k)
    return 0.35 - 0.365 * q, -0.26 + 0.36 * q, 0.075 * math.sin(math.pi * k)


def _zancada(p, f: int, pos: Vector, mira: float, u: float, **a) -> None:
    """Un cuadro patinando: las dos piernas se resuelven para que las cuchillas vayan en el hielo."""
    s, h = p.s, CADERA + CUCHILLA
    lado_x = 0.045 * math.sin(2 * math.pi * (u - 0.02))                       # el peso va sobre la pierna que se desliza
    alto = (h + 0.018 * math.cos(4 * math.pi * u)) * s
    for lado, sx, du in (("l", 1, 0.0), ("r", -1, 0.5)):
        fuera, frente, sube = _pie_que_patina(u + du)
        d, z = (fuera - sx * lado_x) * s, alto - (0.07 + CUCHILLA + sube) * s
        linea, ab, dob = P._ik(p.muslo_l, p.pierna_l, frente * s, math.hypot(z, d))
        a.update({f"pierna_{lado}": math.degrees(linea + ab), f"rodilla_{lado}": math.degrees(dob), f"tobillo_{lado}": math.degrees(dob - linea - ab) - 160 * sube,
                  f"abrep_{lado}": -math.degrees(math.atan2(d, z))})
    p.pose(f, pos=pos + Matrix.Rotation(mira, 3, "Z") @ Vector((lado_x * s, 0, 0)) + Vector((0, 0, alto)), mira=mira, **a)


def patinar(plan: dict, frames: int, fps: int, cifra, numero) -> dict:
    """La jugada: el protagonista viene patinando hacia la cámara con el disco en el palo, y un rival lo persigue. La cámara va
    con él; si no hay cifra que leer, a la mitad corta a su cara."""
    idx, s, dura = int(plan.get("idx") or 0), 2.1, frames / fps
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    lado = 1 if idx % 2 == 0 else -1
    mira = 0.34 * lado
    va = Vector((math.sin(mira), -math.cos(mira), 0))
    rapidez = min(2.7, 9.0 / dura)
    sale = Vector((-0.5 * rapidez * dura * va.x, 3.4, 0))
    E.porteria((-1.6 * lado, 6.7, 0), ancho=4.4, alto=2.9)
    donde = {f: sale + va * rapidez * (f - 1) / fps for f in range(1, frames + 1)}
    sc = bpy.context.scene
    for i, (atras, aparte, quien) in enumerate(((0.0, 0.0, P.prota()), (3.1, 1.75 * lado, P.otro(1)))):
        lugar = {f: q - va * atras + Vector((va.y, -va.x, 0)) * aparte for f, q in donde.items()}
        p = P.Personaje("prota" if not i else "rival", tuple(lugar[1]), s, mira=mira, **quien)
        p.jugador_hockey, p.cara_actor, p.de_fondo = True, "amable" if not i else "seria", bool(i)
        p.dedos_actor = {"r": "puno", "l": "puno"}
        p.con_patines = True
        suyo = cuerpo(p)
        palo = _palo_de_jugador(s, patin_lab3d.de(suyo)["largo"])
        palo["en_mano"], palo.rotation_mode = p.raiz.name.removesuffix("_raiz"), "QUATERNION"
        disco = None
        if not i:
            disco, _ = E.balon("hockey", tuple(lugar[1]), RADIO)
            disco["en_mano"], disco.rotation_mode = "prota", "XYZ"
        rutas, codos, previo = {"l": {}, "r": {}}, {"l": {}, "r": {}}, {"l": None, "r": None}
        giro = Matrix.Rotation(mira, 3, "Z")
        for f in range(1, frames + 1):
            t = (f - 1) / fps
            u = t / ZANCADA + 0.37 * i
            lleva = math.sin(2 * math.pi * 1.15 * t + i)                       # el disco de un lado al otro de la hoja
            ve = _suave((t - 0.50 * dura) / 0.4) if not i else 0.0             # levanta la cara y ve a la cámara
            _zancada(p, f, lugar[f], mira, u, inclina=34 - 7 * ve, ladea=5 * math.sin(2 * math.pi * (u - 0.02)), gira=-4 + 5 * lleva,
                     cabeza=-20 - 6 * ve + 8 * (1 - ve) * max(0.0, -lleva), cabeza_gira=(-math.degrees(mira) * 0.8) * ve + 4 * math.sin(1.7 * t))
            bpy.context.view_layer.update()
            # el palo va donde las manos de quien lo actúa lo empuñan sin quebrarse (patin_lab3d), visto desde quien patina
            torso = p.torso.matrix_world
            lugar_torso = giro.transposed() @ (torso.translation - lugar[f]) / s
            b = patin_lab3d.brazos(cuerpo(p), [tuple(fila) for fila in giro.transposed() @ torso.to_3x3()], tuple(lugar_torso), lleva,
                                   0.012 * math.cos(4 * math.pi * u))
            hoja, eje = lugar[f] + giro @ (Vector(b["hoja"]) * s), giro @ Vector(b["palo"])
            al_torso = torso.inverted()
            for q, sx in (("l", 1), ("r", -1)):
                m = b[q]
                previo[q], (h, k) = P._brazo_hacia(s, sx, al_torso @ (lugar[f] + giro @ (Vector(m["muneca"]) * s)), previo[q],
                                                   polo=tuple(torso.to_3x3().transposed() @ (giro @ Vector(m["polo"]))))
                p.j[f"hombro_{q}"].rotation_euler, p.j[f"codo_{q}"].rotation_euler = h, k
                for o in (p.j[f"hombro_{q}"], p.j[f"codo_{q}"]):
                    o.keyframe_insert("rotation_euler", frame=f)
                dedos, palma = giro @ Vector(m["dedos"]), giro @ Vector(m["palma"])
                rutas[q][f] = (lugar[f] + giro @ (Vector(m["centro"]) * s), Matrix((dedos, palma, dedos.cross(palma))).transposed())
                codos[q][f] = tuple(giro @ Vector(m["polo"]))
            de_canto = giro @ Vector((1, 0, 0))
            de_canto = (de_canto - eje * de_canto.dot(eje)).normalized()
            palo.location, palo.rotation_quaternion = hoja, Matrix((de_canto, eje.cross(de_canto), eje)).transposed().to_quaternion()
            for campo in ("location", "rotation_quaternion"):
                palo.keyframe_insert(campo, frame=f)
            if disco:
                disco.location = hoja + giro @ Vector((-0.085 * s * lleva, -0.13 * s, 0)) + Vector((0, 0, 0.045 - hoja.z))
                disco.rotation_euler = (0, 0, 1.4 * t)
                disco.keyframe_insert("location", frame=f)
                disco.keyframe_insert("rotation_euler", frame=f)
        p.agarres = [{"ruta": rutas[q], "r": patin_lab3d.R_MANGO * s, "manos": {q: ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0))},
                      "codos": {q: codos[q]}, "dedos": "manubrio"} for q in "lr"]
        equipar(p, portero=False)
    if con_cifra:
        cifra(donde[1].x, 5.0)
        for o in numero():                                                    # la cifra va con quien patina
            casa = o.location.copy() + Vector((0, donde[1].y, 0))
            for f in (1, frames):
                o.location = casa + (donde[f] - donde[1])
                o.keyframe_insert("location", frame=f)
            for c in E.curvas(o):
                if c.data_path == "location":
                    for k in c.keyframe_points:
                        k.interpolation = "LINEAR"
    sc.frame_set(1)
    c = Vector((0.0, 0.0, 3.35 if con_cifra else 1.85))
    lejos = 10.6 if con_cifra else 7.7
    corte = int(0.52 * frames) if not con_cifra and dura >= 3.6 else frames

    def toma(f0, f1, ini, fin, mira0, lente):
        return (f0, f1, donde[f0] + mira0 + ini, donde[f1] + mira0 + fin, donde[f0] + mira0, donde[f1] + mira0, lente)
    tomas = [toma(1, corte, Vector((-1.6 * lado, -lejos, 0.1)), Vector((0.6 * lado, -lejos * 0.94, 0.4)), c, 31)]
    if corte < frames:                                                        # de cerca: la cara, el uniforme y las manos en el palo
        cara = va * 0.62 + Vector((0, 0, 2.55))
        tomas.append(toma(corte + 1, frames, Vector((0.9 * lado, -5.0, -0.15)), Vector((0.2 * lado, -4.3, -0.05)), cara, 38))
    return {"ancho": 2.7, "mira_z": 2.4, "mira_fija": True, "cifra_lista": True, "cifra_viaja": con_cifra, "tomas": tomas, "corte": corte + 1 if corte < frames else 0}


def vestir(act, playera: tuple, guantes: bool) -> None:
    """El uniforme de hockey encima del actor: la playera y el pantalón holgados, con hombreras debajo, manga larga, la caña del
    patín y, a quien juega, sus guantes acolchados. Pegado a la piel parecía una pijama."""
    from sports import ropa_lab3d as R
    mano = abs(act.pb["FK-Hand.L"].bone.head_local.x)
    clave = "_".join(f"{c:.2f}" for c in playera)
    ficha = getattr(act, "ficha", None)
    if ficha:
        from sports import fichas_lab3d as K
        guante = K.lineal(ficha["uniforme"].get("guante") or ficha["uniforme"].get("color2") or ficha["uniforme"]["color"])
        # el cuello cerrado, del color del vivo: por el escote en pico se le veía el pecho
        R._capa(act, "camiseta_h", [((0, 0, 1.10), (0, 0, 1)), ((0, 0, 1.425), (0, 0, -1)), ((0.09, 0, 0), (-1, 0, 0)), ((-0.09, 0, 0), (1, 0, 0))],
                lambda co: -0.003, E.material("lab_cuello_h_" + "_".join(f"{c:.2f}" for c in guante), guante, 0.85))
    else:
        guante = tuple(0.55 * c for c in playera)
        inicio = R.HOMBRO["rain"]["manga"] - 0.03 if act.nombre == "rain" else 0.236
        for q in (1, -1):
            R._capa(act, f"manga_larga{q}", [((q * inicio, 0, 0), (q, 0, 0)), ((q * (mano - 0.02), 0, 0), (-q, 0, 0))],
                    lambda co: 0.007, E.material(f"lab_manga_h_{clave}", playera, 0.8), q)
    hombro = 1.16 if act.nombre == "rain" else 1.36
    for o in [act.malla("playera"), act.malla("pantalon"), *[m for m in act.mallas if m.name.startswith(("manga", "medias"))]]:
        if o is None or o.hide_render:
            continue
        g = o.vertex_groups.new(name="holgura")
        for v in o.data.vertices:
            x, z = abs(v.co.x), v.co.z
            k = 0.62
            if z > hombro - 0.06:                                               # la hombrera, y pegado en el cuello y en el puño
                k += 0.38 * _suave((x - 0.09) / 0.07) * (1 - _suave((x - 0.26) / 0.12))
                k *= _suave((x - 0.05) / 0.06)
            k *= 1 - 0.75 * _suave((x - (mano - 0.12)) / 0.10)
            if z < 0.5:
                k = 0.42 * _suave((z - 0.12) / 0.12)                            # las espinilleras debajo de la media
            g.add([v.index], k, "REPLACE")
        d = o.modifiers.new("holgura", "DISPLACE")
        d.vertex_group, d.mid_level, d.strength = "holgura", 0.0, 0.042
    negro = E.material("lab_patin", (0.03, 0.03, 0.035), 0.4)
    R.botines(act, (0.03, 0.03, 0.035), (0.03, 0.03, 0.035))
    R._capa(act, "cana_patin", [((0, 0, 0.07), (0, 0, 1)), ((0, 0, 0.205), (0, 0, -1)), ((0.22, 0, 0), (-1, 0, 0)), ((-0.22, 0, 0), (1, 0, 0))], lambda co: 0.022, negro)
    if guantes:
        cuero = E.material("lab_guante_h_" + "_".join(f"{c:.2f}" for c in guante), guante, 0.55)
        for q in (1, -1):
            R._capa(act, f"guante_h{q}", [((q * (mano - 0.01), 0, 0), (q, 0, 0))], lambda co: 0.013, cuero, q)
            R._capa(act, f"puno_h{q}", [((q * (mano - 0.10), 0, 0), (q, 0, 0)), ((q * (mano + 0.03), 0, 0), (-q, 0, 0))],
                    lambda co: 0.030 + 0.10 * max(0.0, mano - 0.02 - abs(co.x)), cuero, q)


def con_patines() -> None:
    """Quien habla o festeja en el hielo también lleva patines: se le suben los pies lo que miden las cuchillas."""
    for p in P.PERSONAJES:
        if getattr(p, "con_patines", False) or getattr(p, "agarres", None) or getattr(p, "agarre", None):
            continue
        p.con_patines = True
        sube = CUCHILLA * p.s
        p.alto_cadera += sube
        p.raiz.location.z += sube
        for c in E.curvas(p.raiz) if p.raiz.animation_data else ():
            if c.data_path == "location" and c.array_index == 2:
                for k in c.keyframe_points:
                    k.co.y += sube
                    k.handle_left.y += sube
                    k.handle_right.y += sube
        equipar(p, portero=False)


# ---------------------------------------------------------------- limpiar el hielo a mano

LARGO_DE_LA_PALA = 1.42       # de la orilla de la hoja a la punta del mango, en tamaños de quien la lleva: más largo le tapa la boca
R_PALA = 0.017


def _raspador(s: float):
    """La pala ancha con la que se limpiaba el hielo a mano: hoja, travesaño y mango. Su origen es la orilla de la hoja, el mango
    va hacia +z y la hoja a lo largo de x."""
    madera, acero = E.material("lab_raspa_m", (0.55, 0.32, 0.13), 0.5), E.material("lab_raspa_h", (0.05, 0.10, 0.20), 0.35, 0.3)
    partes = [S.caja("hoja", (0, 0, 0.075 * s), (0.56 * s, 0.016 * s, 0.15 * s), acero, 0.005 * s),
              S.caja("travesano", (0, 0.004 * s, 0.16 * s), (0.34 * s, 0.032 * s, 0.036 * s), madera, 0.008 * s),
              S.tubo("mango", (0, 0, 0.14 * s), (0, 0, LARGO_DE_LA_PALA * s), R_PALA * s, madera)]
    o = S._juntar(partes, "raspador", (0, 0, 0))
    o["sin_choque"] = 1
    return o


def _nevar(largo: float) -> None:
    """El hielo como queda tras jugar: polvo de nieve disparejo y surcos de patín."""
    m = E.material("lab_nieve", (0.93, 0.96, 1.0), 0.95)
    nt = m.node_tree
    co, ruido, ram, surco, onda, suma = (nt.nodes.new(f"ShaderNode{t}") for t in ("TexCoord", "TexNoise", "MapRange", "MapRange", "TexWave", "Math"))
    ruido.inputs["Scale"].default_value, ruido.inputs["Detail"].default_value = 0.9, 6.0
    onda.inputs["Scale"].default_value, onda.inputs["Distortion"].default_value, onda.inputs["Detail Scale"].default_value = 0.55, 14.0, 0.35
    for q, valores in ((ram, (0.36, 0.62, 0.25, 0.92)), (surco, (0.0, 0.06, -0.7, 0.0))):
        for n, v in zip(("From Min", "From Max", "To Min", "To Max"), valores):
            q.inputs[n].default_value = v
    suma.operation, suma.use_clamp = "ADD", True
    nt.links.new(co.outputs["Object"], ruido.inputs["Vector"])
    nt.links.new(co.outputs["Object"], onda.inputs["Vector"])
    nt.links.new(ruido.outputs["Fac"], ram.inputs["Value"])
    nt.links.new(onda.outputs["Fac"], surco.inputs["Value"])
    nt.links.new(ram.outputs["Result"], suma.inputs[0])
    nt.links.new(surco.outputs["Result"], suma.inputs[1])
    nt.links.new(suma.outputs[0], nt.nodes["Principled BSDF"].inputs["Alpha"])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.012))
    o = S._pon(bpy.context.object, "nieve_hielo", m)
    o.scale = (largo, largo, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.visible_shadow = False


def _monton(ancho: float, k: int):
    """La nieve que la hoja va juntando adelante: grumos fundidos en una sola pila."""
    rnd = random.Random(k)
    bolas = []
    for j in range(26):
        x = rnd.uniform(-0.5, 0.5)
        r = ancho * rnd.uniform(0.09, 0.16) * (1.15 - 1.1 * abs(x))
        bolas.append(M._bola((x * ancho, -r * rnd.uniform(0.4, 1.5), r * rnd.uniform(0.35, 1.0)), (r * 1.25, r, r * 0.85)))
    o = M._piel(bolas, 1.4 * ancho, E.material("lab_nieve_m", (0.92, 0.95, 1.0), 0.9), 3)
    o.name, o["sin_choque"] = "monton_nieve", 1
    return o


def _hielo_limpio():
    """El hielo recién raspado: liso, con brillo y con la orilla desvanecida (con la orilla dura parecía una tabla)."""
    m = E.material("lab_hielo_limpio", (0.46, 0.68, 0.84), 0.07)
    nt = m.node_tree
    co, sep, lados, ram = (nt.nodes.new(f"ShaderNode{t}") for t in ("TexCoord", "SeparateXYZ", "Math", "MapRange"))
    lados.operation = "PINGPONG"
    lados.inputs[1].default_value = 0.5
    for n, v in (("From Min", 0.0), ("From Max", 0.16), ("To Min", 0.0), ("To Max", 0.72)):
        ram.inputs[n].default_value = v
    nt.links.new(co.outputs["UV"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], lados.inputs[0])
    nt.links.new(lados.outputs[0], ram.inputs["Value"])
    nt.links.new(ram.outputs["Result"], nt.nodes["Principled BSDF"].inputs["Alpha"])
    return m


def _empunar_la_pala(p, pasos: dict) -> None:
    """Los dos brazos de `p` a la pala en cada cuadro de `pasos` ({cuadro: (su torso, el paso de `palmas_lab3d.en_el_mango`)}),
    cada mano como un agarre: quien lo actúa la empuña al vestirse y el control mide lo que le pide a sus muñecas."""
    s, quien, cuadros = p.s, cuerpo(p), sorted(pasos)
    algunos = [pasos[f][1] for f in cuadros[::max(1, len(cuadros) // 9)]]
    p.agarres = []
    for lado, asi in palmas_lab3d.en_el_mango(quien, algunos, R_PALA).items():
        ruta, codos, previo = {}, {}, None
        for f, m in zip(cuadros, palmas_lab3d.manos_en_el_mango(quien, [pasos[f][1] for f in cuadros], asi, lado, R_PALA)):
            torso = pasos[f][0]
            previo, (h, c) = P._brazo_hacia(s, 1 if lado == "l" else -1, torso.inverted() @ (Vector(m["muneca"]) * s), previo,
                                            polo=tuple(torso.to_3x3().transposed() @ Vector(m["polo"])))
            for q, giro in ((p.j[f"hombro_{lado}"], h), (p.j[f"codo_{lado}"], c)):
                q.rotation_euler = giro
                q.keyframe_insert("rotation_euler", frame=f)
            dedos, palma = Vector(m["dedos"]), Vector(m["palma"])
            ruta[f] = (Vector(m["centro"]) * s, Matrix((dedos, palma, dedos.cross(palma))).transposed())
            codos[f] = m["polo"]
        p.agarres.append({"ruta": ruta, "r": R_PALA * s, "manos": {lado: ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0))}, "codos": {lado: codos},
                          "dedos": "manubrio"})


def limpiar(plan: dict, frames: int, fps: int, cifra) -> dict:
    """«Una limpieza más»: tres personas raspan el hielo a mano, como antes de las máquinas. Avanzan hacia la cámara en
    diagonal, empujan la nieve con la pala y detrás de cada una queda la franja limpia. La pala va por el mundo y cada mano la
    empuña donde el cuerpo de quien lo actúa llega (`palmas_lab3d.en_el_mango`): iba de 9 a 14 cm de sus manos (114, 31 dic)."""
    s = 2.1
    _nevar(26.0)
    limpio = _hielo_limpio()
    dura = frames / fps
    rapidez = min(0.62, 2.3 / dura)
    adelante = Vector((0.0, -1.0, 0.0))
    for i, (x, y, quien) in enumerate(((0.0, 0.9, P.prota()), (-1.62, 2.7, P.otro(1)), (1.62, 3.1, P.otro(2)))):
        if P.ROPA == "hockey":
            quien["equipo"] = P.prota()["equipo"]
        a = Vector((x, y, 0))
        p = P.Personaje(f"limpia{i}", tuple(a), s, mira=0.0, **quien)
        p.dedos_actor, p.cara_actor = {"r": "puno", "l": "puno"}, "amable"
        p.abrigado = True
        pala, nieve = _raspador(s), _monton(0.56 * s, i)
        pala["en_mano"] = p.raiz.name.removesuffix("_raiz")
        pala.rotation_mode = "QUATERNION"
        cadencia, zancada, _ = E.T.zancada(rapidez, s)
        fase, pasos = 1.7 * i, {}
        bpy.ops.mesh.primitive_plane_add(size=1)
        franja = S._pon(bpy.context.object, "franja_limpia", limpio)
        franja.data.transform(Matrix.Translation((0, 0.5, 0)) @ Matrix.Scale(0.58 * s, 4, (1, 0, 0)))    # crece desde la hoja hacia atrás
        franja.visible_shadow = False
        for f in range(1, frames + 1):
            t = (f - 1) / fps
            fase += 2 * math.pi * cadencia / fps
            pos = a + adelante * rapidez * t
            P.paso(p, f, pos, 0.0, fase, zancada, False)
            alza = _suave((math.sin(2 * math.pi * 0.26 * t + 1.9 * i) - 0.35) / 0.5)        # ve la nieve y a ratos a la cámara
            p.torso.rotation_euler = (math.radians(17), 0, math.radians(2.0 * math.sin(fase)))
            p.cabeza.rotation_euler = (math.radians(12 - 24 * alza), 0, math.radians(5 * math.sin(0.9 * t + i)))
            bpy.context.view_layer.update()
            empuja = 0.03 * s * math.sin(2 * fase)
            hoja = pos + Vector((0.0, -0.9 * s - empuja, 0.012))
            eje = Vector((0.02, 0.34, 0.94)).normalized()         # parada: con el mango más tendido, las muñecas se quiebran
            torso = p.torso.matrix_world.copy()
            pasos[f] = (torso, ([tuple(fila) for fila in torso.to_3x3()], tuple(torso.translation / s), tuple(hoja / s),
                                tuple((hoja + eje * LARGO_DE_LA_PALA * s) / s)))
            for o in (p.torso, p.cabeza):
                o.keyframe_insert("rotation_euler", frame=f)
            pala.location, pala.rotation_quaternion = hoja, Matrix((Vector((1, 0, 0)), eje.cross(Vector((1, 0, 0))), eje)).transposed().to_quaternion()
            nieve.location = hoja + Vector((0, -0.01 * s, 0))
            crece = 0.62 + 0.5 * t / dura
            nieve.scale = (0.8 + 0.2 * crece, crece, crece * (1 + 0.05 * math.sin(2 * fase)))
            franja.location, franja.scale = (x, hoja.y, 0.018 + 0.001 * i), (1, max(0.01, a.y + 9.0 - hoja.y), 1)
            for o, campos in ((pala, ("location", "rotation_quaternion")), (nieve, ("location", "scale")), (franja, ("location", "scale"))):
                for c in campos:
                    o.keyframe_insert(c, frame=f)
        _empunar_la_pala(p, pasos)
    piso = 5.0
    if (plan.get("cifra") or {}).get("valor"):
        cifra(0.0, piso)
    return {"mira_fija": True, "cerca": 4.5, "cifra_lista": True, "ancho": 2.7, "toma": 4, "mira_z": 3.0}
