"""Las manos y las pelotas del laboratorio 3D, en la escena (ver sports/lab3d.py; las cuentas están en palmas_lab3d).

`a_las_manos` recorre la escena ya armada y, en cualquier jugada de cualquier deporte, le da a cada mano que toca una pelota su
agarre: la palma ve a la pelota y la muñeca se queda dentro de lo que da. Quien ya trae el suyo (el pitcher, el bate, el balón
de dos manos) no cambia. `en_una_mano` es quien enseña una pelota chica en la palma.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

import sports.personaje3d as P
from sports import manos_lab3d
from sports import palmas_lab3d as palmas
from sports.suelo_lab3d import PELOTAS

E = None                              # el módulo escena3d que corre (lo pone escena_lab3d)
cuerpo = None                         # las medidas de quien actúa a cada muñeco (lo pone escena_lab3d: `cuerpo(p)`)
DE_SIEMPRE = [False]                  # si la escena sale con la jugada de producción: sus pelotas van aquí a su tamaño

R_BEISBOL = 0.115                     # la que lanza el pitcher (lanzar_lab3d.RADIO): la misma en todas las jugadas
# las pelotas de la jugada de siempre, a la escala de quien juega: {deporte: (lo que miden en producción, a su tamaño)}
DE_SU_TAMANO = {"basquet": (0.42, 0.33), "voleibol": (0.42, 0.29), "beisbol": (0.19, R_BEISBOL)}
# las que se enseñan en una mano. La de golf de verdad mide 0.05 en esta escala y en el teléfono se perdía: va al doble, como la
# de tenis en juego (tenis_lab3d.R_PELOTA)
EN_LA_MANO = {"pelota_beisbol": R_BEISBOL, "pelota_golf": 0.09, "pelota_tenis": 0.115, "pelota_tenis_blanca": 0.115,
              "pelota_tenis_negra": 0.115, "disco": 0.13, "silbato": 0.15, "bolsa_brea": 0.15}
ACOSTADO = {"disco": 0.3}             # el disco de hockey va acostado en la palma: lo que hay de su centro a la palma, por su radio


def de_su_tamano(modulo) -> None:
    """En la jugada de siempre, el balón de básquetbol, el de voleibol y la pelota de beisbol salían de 1.3 a 1.7 veces su
    tamaño: la pelota que se avienta no cabía en la mano (128). La producción no cambia: `modulo` es el escena3d del laboratorio."""
    if getattr(modulo.balon, "a_escala", False):
        return
    balon, entre = modulo.balon, modulo._entre_manos

    def a_escala(deporte, pos, radio=0.6, *a, **k):
        era, mide = DE_SU_TAMANO.get(modulo.BALON.get(deporte, "futbol"), (None, None))
        if not (DE_SIEMPRE[0] and radio == era):
            return balon(deporte, pos, radio, *a, **k)
        o, fo = balon(deporte, pos, mide, *a, **k)
        o["r_de_siempre"] = era                       # su camino está hecho para tocar la mano con este radio (`_al_tocar`)
        return o, fo

    def entre_a_escala(obj, p, f0, f1, radio):
        return entre(obj, p, f0, f1, max(obj.dimensions) / 2 if DE_SIEMPRE[0] else radio)

    a_escala.a_escala, a_escala.disco = True, getattr(balon, "disco", False)
    entre_a_escala.anota = getattr(entre, "anota", False)
    modulo.balon, modulo._entre_manos = a_escala, entre_a_escala


def _giro(dedos, palma) -> Matrix:
    d, p = Vector(dedos), Vector(palma)
    return Matrix((d, p, d.cross(p))).transposed()


def _brazo_del_muneco(p, lado: str, muneca, polo, previo):
    """Los giros del brazo del muñeco para que su muñeca quede en `muneca` (en tamaños suyos, desde su torso)."""
    return P._brazo_hacia(p.s, 1 if lado == "l" else -1, Vector(muneca) * p.s, previo, polo=polo)


def en_la_palma(p, lado: str, centros: dict, radio: float) -> None:
    """La mano `lado` de `p`, palma arriba con la pelota de `radio` encima en cada cuadro de `centros` ({cuadro: centro de la
    pelota desde su torso, en tamaños suyos}): su agarre, con el cuerpo de quien lo actúa y con el torso ya posado."""
    sc, quien = bpy.context.scene, cuerpo(p)
    ruta, codos = {}, {}
    polo = Vector(palmas._de_ese_lado(palmas.CODO, lado))
    for f, centro in centros.items():
        m = palmas.palma_arriba(quien, lado, centro, radio / p.s)
        sc.frame_set(f)
        bpy.context.view_layer.update()
        torso = p.torso.matrix_world
        g = torso.to_3x3().normalized()
        ruta[f] = (torso @ (Vector(centro) * p.s), g @ _giro(m["dedos"], m["palma"]))
        codos[f] = tuple(g @ polo)
    p.agarres = [*getattr(p, "agarres", []), {"ruta": ruta, "r": radio, "manos": {lado: ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0))},
                                              "codos": {lado: codos}, "dedos": "cuenco"}]


def brazo_en_la_palma(p, centro, radio: float, previo, lado: str = "r") -> tuple:
    """(para el cuadro que sigue, giros del hombro y del codo) del brazo del muñeco con la pelota en esa mano."""
    from sports.talla_lab3d import CUERPO
    # (la mano del muñeco es una bola: con una pelota de golf, la palma plana de las cuentas la dejaba un poco adentro)
    m = palmas.palma_arriba(CUERPO[None], lado, centro, radio / p.s + 0.008)
    return _brazo_del_muneco(p, lado, m["muneca"], palmas._de_ese_lado(palmas.CODO, lado), previo)


def en_una_mano(p, f0: int, f1: int, fps: int, pos, radio: float, mira: float = 0.0) -> dict:
    """De frente, con una pelota chica en la palma derecha a la altura del pecho: la mira, la ofrece a la cámara dos veces y
    la hace girar apenas con los dedos; el otro brazo cuelga. Regresa su ruta {cuadro: (centro, giro)}.
    Antes era la pose del balón grande de producción: las dos manos torcidas debajo del cinturón y la pelota del tamaño de
    un melón (096, 100, 112, 117, 151 y 160; SM, 31 dic)."""
    s, sc = p.s, bpy.context.scene
    dura, previo, centros = (f1 - f0) / fps, None, {}
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        centros[f] = palmas.en_la_palma(t, radio / s, dura)
        previo, (hombro, codo) = brazo_en_la_palma(p, centros[f], radio, previo)
        ve, peso = manos_lab3d.ve_el_balon(t, dura), math.sin(1.3 * t)
        p.pose(f, pos=Vector((pos[0] + 0.012 * s * peso, pos[1], p.alto_cadera)), mira=mira, inclina=3.0,
               cabeza=15 * ve - 3 * (1 - ve), cabeza_gira=-14 * ve + 3 * peso, eul_hombro_r=hombro, eul_codo_r=codo,
               brazo_l=5 + 2 * peso, codo_l=14, abre_l=-9, suelto_l=True, pierna_l=2, pierna_r=2, rodilla_l=5, rodilla_r=5,
               abrep_l=-5, abrep_r=-5, tobillo_l=3, tobillo_r=3)
    en_la_palma(p, "r", centros, radio)
    ruta = {f: (c.copy(), (0.25 * math.sin(0.9 * (f - f0) / fps), 0.3 * (f - f0) / fps, 0.4))
            for f, (c, _) in p.agarres[-1]["ruta"].items()}
    sc.frame_set(1)
    p.mirada = {f: (ruta[f][0], manos_lab3d.ve_el_balon((f - f0) / fps, dura)) for f in ruta}
    return ruta


# ---------------------------------------------------------------- lo que no es pelota: copas, guante, medalla, playera, periódico

BAJO_LA_BARBA = 0.12                  # lo que se enseña va más adelante que la cara y se ve más arriba: su punta, esto abajo de
                                      # la barba de quien lo lleva, en tamaños suyos (con 0.03 le tapaba la boca a Rain)
COPA_ABAJO = 0.16                     # y la de una copa, más ancha, un poco más
MANOS_ABAJO = 0.44                    # lo más abajo que van las manos que llevan una copa, de la altura de sus hombros: más abajo la
                                      # muñeca se dobla de más (137, MUNECA_DESVIADA)


def cabe(p, sube: float, arriba: float) -> float:
    """Por cuánto se hace chica la copa para que, con las manos arriba del cinturón de quien la lleva, no le tape la cara: a
    Rain, que es más baja que Snow, la Jules Rimet le llegaba a los ojos. Nunca menos de 0.6."""
    quien = cuerpo(p)
    return max(0.6, min(1.0, (quien["barbilla"][2] - COPA_ABAJO - MANOS_ABAJO * quien["hombro"][2]) * p.s / max(1e-6, sube + arriba)))


def en_las_dos_manos(p, o, frames: int, fps: int, pos, sube: float = 0.0, arriba: float = 0.0) -> None:
    """`p` enseña `o` (una copa, un guante) como el balón de dos manos: a la altura del pecho, las palmas por los lados
    (`actuacion_lab3d.sostener`) y cerradas a lo que mide ahí (`_orilla`). `sube` es lo que su centro va arriba de las manos
    y `arriba` lo que mide de su centro a su punta: si es alta, baja para no tapar la cara. Las copas y el guante iban con la pose de
    producción para el actor, con los brazos estirados y las manos juntas debajo del cinturón (109, 137 y 138; SM, 31 dic)."""
    from sports import actuacion_lab3d as A
    quien = cuerpo(p)
    bpy.context.view_layer.update()
    chueco = _chueco(o, -sube)                   # el guante es más ancho del lado del pulgar: las dos manos, a lo mismo de su centro
    radio = max(0.14, _orilla(o, -sube)[0] - abs(chueco))      # más delgado, las dos manos se encajan una en otra
    tope = quien["barbilla"][2] - COPA_ABAJO - (sube + arriba) / p.s if arriba else 0.35       # lo más arriba que van las manos
    baja = max(0.0, min(0.35 - MANOS_ABAJO * quien["hombro"][2], 0.35 - tope))
    ruta = A.sostener(p, 1, frames, fps, pos, radio, quien, baja=baja)
    o["en_mano"], o.rotation_mode = p.raiz.name.removesuffix("_raiz"), "XYZ"
    base, previo = o.rotation_euler.to_matrix(), None
    for f, (c, g) in ruta.items():
        o.location = c + g @ Vector((-chueco, 0.0, sube))
        o.rotation_euler = previo = (g @ base).to_euler("XYZ", previo) if previo is not None else (g @ base).to_euler("XYZ")
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)


def _puntos(o) -> list:
    """Los puntos de `o` y de lo que lleva pegado, desde su centro."""
    dg, centro, vs = bpy.context.evaluated_depsgraph_get(), o.matrix_world.translation, []
    for q in [o, *o.children_recursive]:
        if q.type == "MESH":
            e = q.evaluated_get(dg)
            vs += [q.matrix_world @ v.co - centro for v in e.to_mesh().vertices]
            e.to_mesh_clear()
    return vs


def _chueco(o, z: float) -> float:
    """Lo que el medio de `o`, a la altura `z` de su centro, queda a un lado de su centro."""
    xs = [v.x for v in _puntos(o) if abs(v.z - z) < 0.05] or [0.0]
    return (max(xs) + min(xs)) / 2


def _orilla(o, z: float) -> tuple:
    """(lo que hay del centro de `o` a su orilla, a la altura `z` de su centro; qué tan atrás o adelante queda esa orilla)."""
    vs = _puntos(o)
    cerca = [v for v in vs if abs(v.z - z) < 0.05] or vs
    medio = max(abs(v.x) for v in cerca)
    filo = [v.y for v in cerca if abs(v.x) > medio - 0.03]
    return medio, sum(filo) / len(filo)


def por_las_orillas(p, o, frames: int, fps: int, pos, abajo: float = 0.0, mira: float = 0.0) -> None:
    """`p` enseña `o`, algo plano (la medalla, la playera, la primera plana), con una mano en cada orilla: los dedos por delante
    y el pulgar por detrás (`palmas_lab3d.en_la_orilla`), `abajo` de su centro para no taparlo. Su punta no llega a la barba.
    Lo mira, lo ofrece a la cámara y se despide como con el balón. Las manos del periódico colgaban abiertas sobre la hoja y las de la medalla iban juntas debajo del cinturón (096 y
    102; SM, 31 dic)."""
    from sports.talla_lab3d import CUERPO
    s, sc, quien = p.s, bpy.context.scene, cuerpo(p)
    bpy.context.view_layer.update()
    centro_z = min(0.30, quien["barbilla"][2] - BAJO_LA_BARBA - 0.035 - max(v.z for v in _puntos(o)) / s)
    mano_z = max(centro_z - abajo / s, 0.17)                      # las manos no bajan del cinturón
    medio, atras = _orilla(o, (mano_z - centro_z) * s)
    dura = (frames - 1) / fps

    def centro(t: float) -> Vector:
        ofrece = manos_lab3d.ofrece_el_balon(t)
        return Vector((0.008 * math.sin(1.1 * t), -0.36 - atras / s - 0.015 * ofrece - 0.005 * math.sin(1.7 * t),
                       centro_z + 0.02 * ofrece + 0.006 * math.sin(2.2 * t)))

    def mano(de_quien: dict, lado: str, c: Vector) -> dict:
        sx = 1.0 if lado == "l" else -1.0
        return palmas.en_la_orilla(de_quien, lado, tuple(c + Vector((sx * medio, atras, (mano_z - centro_z) * s)) / s))
    previo = {"l": None, "r": None}
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        kw = {}
        for lado, sx in (("l", 1.0), ("r", -1.0)):
            m = mano(CUERPO[None], lado, centro(t))
            previo[lado], (kw[f"eul_hombro_{lado}"], kw[f"eul_codo_{lado}"]) = _brazo_del_muneco(p, lado, m["muneca"], (sx * 0.5, 0.6, -0.8), previo[lado])
        ve, peso = manos_lab3d.ve_el_balon(t, dura), math.sin(1.3 * t)
        p.pose(f, pos=Vector((pos[0] + 0.012 * s * peso, pos[1], p.alto_cadera)), mira=mira, inclina=3.0 + 1.5 * math.sin(1.9 * t),
               cabeza=16 * ve - 3 * (1 - ve), cabeza_gira=5 * ve + 3 * peso, pierna_l=2, pierna_r=2, rodilla_l=5, rodilla_r=5,
               abrep_l=-5, abrep_r=-5, tobillo_l=3, tobillo_r=3, **kw)
    r = 0.004 * s
    rutas, codos, medio_de = {"l": {}, "r": {}}, {"l": {}, "r": {}}, {}
    o["en_mano"], o.rotation_mode = p.raiz.name.removesuffix("_raiz"), "XYZ"
    base, giro_previo = o.rotation_euler.to_matrix(), None
    for f in range(1, frames + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        torso = p.torso.matrix_world
        g = torso.to_3x3().normalized()
        c = centro((f - 1) / fps)
        for lado, sx in (("l", 1.0), ("r", -1.0)):
            m = mano(quien, lado, c)
            en = manos_lab3d.llevado(m["muneca"], m["dedos"], m["palma"], manos_lab3d.PALMA * quien["nudillo"], quien["palma"], r / s)
            rutas[lado][f] = (torso @ (Vector(en) * s), g @ _giro(m["dedos"], m["palma"]))
            codos[lado][f] = tuple(g @ Vector((sx * 0.5, 0.6, -0.8)))
        medio_de[f] = torso @ (c * s)
        o.location = medio_de[f]
        o.rotation_euler = giro_previo = (g @ base).to_euler("XYZ", giro_previo) if giro_previo is not None else (g @ base).to_euler("XYZ")
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
    sc.frame_set(1)
    p.agarres = [*getattr(p, "agarres", []), *({"ruta": rutas[lado], "r": r, "manos": {lado: ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0))},
                                                "codos": {lado: codos[lado]}, "dedos": "orilla"} for lado in "lr")]
    p.mirada = {f: (medio_de[f], manos_lab3d.ve_el_balon((f - 1) / fps, dura)) for f in medio_de}


# ---------------------------------------------------------------- cualquier otra jugada

def pelotas() -> list:
    """Las pelotas y los balones de la escena: [(objeto, radio)]."""
    out = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(PELOTAS) and max(o.dimensions) > 0 and min(o.dimensions) > 0.8 * max(o.dimensions):
            out.append((o, max(o.dimensions) / 2))
    return out


def _al_tocar(o, r: float) -> float:
    """El radio con que se ve si una mano toca `o`: el que tenía cuando se trazó su camino. El de voleibol, ya de su tamaño, pasaba
    a 15 cm de la mano que lo remata: se la busca la mano (`_agarre`), que sí usa el de verdad."""
    return max(r, o.get("r_de_siempre", 0.0))


def _manos_libres(p) -> list:
    """Las manos de `p` que nada lleva todavía: sin agarre y sin que la jugada diga que hacen otra cosa (`sin_palma`)."""
    con = set(getattr(p, "sin_palma", ""))
    for ag in [*getattr(p, "agarres", []), *([p.agarre] if getattr(p, "agarre", None) else [])]:
        con |= set(ag["manos"])
    return [lado for lado in "lr" if lado not in con]


def a_las_manos(frames: int, fps: int) -> None:
    """A cada mano libre que toca una pelota, su agarre: la palma la ve (PALMA_NO_VE_LA_PELOTA). La pelota no se mueve de su
    camino: es la mano la que gira y se recarga en ella. Entre un toque y el siguiente la mano sigue viendo hacia ella (quien
    bota no voltea la mano en cada bote) y antes del primero y después del último llega y se va poco a poco (`pesos`)."""
    sc = bpy.context.scene
    balones = pelotas()
    quienes = [(p, _manos_libres(p)) for p in P.PERSONAJES]
    if not balones or not any(lados for _, lados in quienes):
        return
    era = sc.frame_current

    def lee(cuadros) -> dict:
        """{(personaje, lado, pelota): {cuadro: (hueco, de la mano al centro desde el torso, mano, rumbo del antebrazo, codo)}}"""
        out = {}
        for f in cuadros:
            sc.frame_set(f)
            bpy.context.view_layer.update()
            for i, (p, lados) in enumerate(quienes):
                if not lados:
                    continue
                al_torso = p.torso.matrix_world.inverted()
                for lado in lados:
                    hombro, codo, mano = (al_torso @ p.j[f"{k}_{lado}"].matrix_world.translation / p.s for k in ("hombro", "codo", "mano"))
                    for k, (o, r) in enumerate(balones):
                        if o.hide_render:
                            continue
                        va = al_torso @ o.matrix_world.translation / p.s - mano
                        out.setdefault((i, lado, k), {})[f] = (va.length - _al_tocar(o, r) / p.s, tuple(va), tuple(mano), tuple(mano - codo),
                                                               tuple(codo - (hombro + mano) / 2))
        return out

    # primero de lejos, cada tres cuadros: casi ninguna escena tiene una mano cerca de una pelota
    cerca = {k for k, serie in lee(range(1, frames + 1, 3)).items() if min(m[0] for m in serie.values()) < 0.6}
    if cerca:
        quienes = [(p, [lado for lado in lados if any(k[:2] == (i, lado) for k in cerca)]) for i, (p, lados) in enumerate(quienes)]
        series = lee(range(1, frames + 1))
        for (i, lado, k), serie in series.items():
            if (i, lado, k) not in cerca:
                continue
            hay = palmas.contactos({f: m[:2] for f, m in serie.items()})
            otra = series.get((i, "r" if lado == "l" else "l", k), {})
            hay = sorted({*hay, *palmas.entre_las_dos({f: m[:2] for f, m in serie.items()}, {f: m[:2] for f, m in otra.items()})})
            if hay and not any(lado in ag["manos"] for ag in getattr(quienes[i][0], "agarres", [])):
                _agarre(quienes[i][0], lado, *balones[k], serie, hay, frames, fps)
    sc.frame_set(era)


def _a_su_alcance(o, golpe: int, d: Vector, fps: int) -> None:
    """La pelota que se golpea una vez pasa `d` más cerca en el cuadro `golpe`: se desvía poco a poco al llegar y vuelve a su
    camino en cuanto sale. El brazo de Rain es más corto que el del muñeco y el balón que remata le pasaba arriba de la mano."""
    sc, llega, sale = bpy.context.scene, max(2, int(0.4 * fps)), max(2, int(0.07 * fps))
    camino = {}
    for f in range(max(1, golpe - llega), golpe + sale + 1):
        sc.frame_set(f)
        k = 1 - ((golpe - f) / llega if f <= golpe else (f - golpe) / sale)
        camino[f] = o.location + d * manos_lab3d._suave(k)
    for f, lugar in camino.items():
        o.location = lugar
        o.keyframe_insert("location", frame=f)


def _agarre(p, lado: str, o, r: float, serie: dict, hay: list, frames: int, fps: int) -> None:
    sc, quien = bpy.context.scene, cuerpo(p)
    peso = palmas.pesos(hay, min(serie), max(serie), fps)
    ruta, codos, acerca = {}, {}, None
    for f in sorted(peso):
        if f not in serie:
            continue
        antes, despues = max((h for h in hay if h <= f), default=None), min((h for h in hay if h >= f), default=None)
        a, b = Vector(serie[antes if antes is not None else despues][1]), Vector(serie[despues if despues is not None else antes][1])
        k = 0.0 if antes is None or despues is None or antes == despues else manos_lab3d._suave((f - antes) / (despues - antes))
        va = a.lerp(b, k)                             # de la mano a la pelota: la que toca, o la que va de un toque al otro
        _, _, mano, ante, codo = serie[f]
        centro = Vector(mano) + va
        m = palmas.palma_a_la_pelota(quien, lado, tuple(centro), tuple(va), r / p.s, ante, codo)
        if m["falta"] > 0.0:                          # quien la actúa tiene el brazo más corto: hasta donde llega, viéndola
            sx = 1.0 if lado == "l" else -1.0
            hombro = Vector((sx * quien["hombro"][0], quien["hombro"][1], quien["hombro"][2]))
            centro -= (Vector(m["muneca"]) - hombro).normalized() * (m["falta"] + 0.002)
        sc.frame_set(f)
        bpy.context.view_layer.update()
        torso = p.torso.matrix_world
        g = torso.to_3x3().normalized()
        ruta[f] = (torso @ (centro * p.s), g @ _giro(m["dedos"], m["palma"]))
        if hay == [f] and tuple(centro) != tuple(Vector(mano) + va):
            acerca = (f, g @ (centro - Vector(mano) - va) * p.s)
        codos[f] = tuple(g @ Vector(codo))
    if not ruta:
        return
    if acerca:
        _a_su_alcance(o, *acerca, fps)
    p.agarres = [*getattr(p, "agarres", []), {"ruta": ruta, "r": r, "manos": {lado: ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0))},
                                              "codos": {lado: codos}, "pesos": {f: peso[f] for f in ruta}, "toca": sorted(hay)}]
    print(f"   ✓ la mano {lado} de {p.raiz.name.removesuffix('_raiz')} toca la pelota en {len(hay)} cuadros: la palma la ve", flush=True)


def sin_agarre(frames: int) -> list:
    """[(personaje, lado, cuadro, pelota)] de las manos del muñeco que tocan una pelota sin que un agarre diga hacia dónde ve la
    palma (PELOTA_SIN_PALMA). `a_las_manos` se lo da a todas; si una jugada nueva la mueve después, aquí se ve."""
    sc, out = bpy.context.scene, []
    balones = pelotas()
    libres = [(p, _manos_libres(p)) for p in P.PERSONAJES]
    if not balones or not any(lados for _, lados in libres):
        return out
    series = {}
    for f in range(1, frames + 1, 3):
        sc.frame_set(f)
        for p, lados in libres:
            for lado in lados:
                mano = p.j[f"mano_{lado}"].matrix_world.translation
                for o, r in balones:
                    if not o.hide_render:
                        va = o.matrix_world.translation - mano
                        series.setdefault((p, lado, o.name), {})[f] = (va.length - _al_tocar(o, r)) / p.s
    for (p, lado, que), serie in series.items():
        pegada = [f for f in serie if serie[f] <= palmas.TOCA and serie.get(f + 3, 9.0) <= palmas.TOCA]
        if pegada:
            out.append((p, lado, pegada[0], que))
    return out
