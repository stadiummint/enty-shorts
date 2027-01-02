"""Escenas 3D del laboratorio (ver sports/lab3d.py): actúan el `dibujo` de la escena en vez de la jugada genérica.

Solo corre si la escena trae `visual["dibujo"]` y ENTY_3D_LAB=1: los Shorts de Sports desde el 2 de enero, no los largos.
Regresa lo mismo que escena3d.accion ({"ancho", "puntos", …}) o None si el dibujo pide algo que el laboratorio
todavía no sabe hacer: entonces la escena sale con la jugada de siempre.
"""
from __future__ import annotations

import json
import math
import os
import random
import re
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

import sports.personaje3d as P
from sports import actuacion_lab3d as A
from sports import bateo_lab3d as B
from sports import detalle_lab3d
from sports import brazos_lab3d
from sports import ciclismo_lab3d as C
from sports import velodromo_lab3d as V
from sports import tenis_lab3d as N
from sports import fichas_lab3d as K
from sports import futbol_lab3d as F
from sports import lab3d
from sports import lanzar_lab3d as L
from sports import lluvia_lab3d as Q
from sports import manos_lab3d
from sports import palmas_lab3d
from sports import pelota_lab3d
from sports import piel_lab3d
from sports import piernas_lab3d
from sports import pies_lab3d
from sports import alberca_lab3d as W
from sports import trofeos_lab3d as T
from sports import utiles_lab3d
from sports import hielo_lab3d as HI
from sports import hockey_lab3d as H
from sports import jugadas_lab3d as J
from sports import modelos_lab3d as M
from sports import publico_lab3d as U
from sports import reparto_lab3d as X
from sports import ropa_lab3d as R
from sports import sedes_lab3d
from sports import talla_lab3d
from sports import sets_lab3d as S
from sports import suelo_lab3d as Z

PLATA = (0.75, 0.76, 0.78)
# escena3d corre como `python -m sports.escena3d` (módulo __main__): sus globales (texturas de balones, VERTICAL,
# SUBE_TEXTO…) viven en ese módulo, no en un `import sports.escena3d` nuevo. escena() recibe el módulo que corre.
E = None


# ---------------------------------------------------------------- el muñeco, en el laboratorio

_ABRE_DE_TRES_EN_TRES = P.Personaje._abre_sin_choque
_POSE = P.Personaje.pose


def _abre_sin_escalon(self, sx: int, brazo: float, abre: float, codo: float, inclina: float, ladea: float, gira: float) -> float:
    """Lo que se abre el brazo del muñeco para no entrar en su tronco ni en su cadera, sin escalones. Producción lo abre
    de 3 en 3 grados (`Personaje._abre_sin_choque`): un brazo que cuelga y se mece al respirar cruzaba la orilla del
    choque y saltaba de un escalón a otro, 3 grados de golpe (2.5 cm en la muñeca; visto el 29 dic en la escena de
    Alemania y Austria, al revisar la fila 114). Aquí queda justo donde deja de chocar (`manos_lab3d.sin_escalon`).
    Solo en el laboratorio: este módulo no se carga en producción, y sus videos no cambian."""
    return manos_lab3d.sin_escalon(lambda ab: _ABRE_DE_TRES_EN_TRES(self, sx, brazo, ab, codo, inclina, ladea, gira), abre)


def _pose_anotada(self, f: int, **a):
    """La pose de producción, anotando en `sueltos` los brazos que en este cuadro van sueltos: no van a ningún punto
    (cuelgan, se mecen, corren, festejan con los brazos arriba). Quien los actúa los saca de su propio hombro con los
    rumbos del muñeco (actuacion_lab3d.con_sus_rumbos); los demás van a donde va la mano del muñeco. Lo dice la jugada:
    con `suelto_l` o `suelto_r` en la pose (el brazo que cuelga, `_colgando`), o porque es de las jugadas de producción
    en que los brazos van sueltos (`_de_brazos_sueltos`), si ese brazo no se posó hacia un punto (`eul_hombro`). Y anota
    en `giros`, ya posado, los giros del hombro y del codo de cada brazo: con ellos se sabe en qué cuadros las dos
    manos van juntas (`manos_lab3d.van_juntas`, con las medidas de quien lo actúa); ahí cada una va a donde va la del
    muñeco, porque con otros hombros se encimarían. Se anota aquí, de toda la escena, para pasar de una forma a la otra
    poco a poco: medido en cada cuadro al vestir, las manos de quien baja los brazos de golpe brincaban 6 cm (29 dic).
    Y anota en `festeja` los cuadros que posa el festejo de producción (`_de_brazos_sueltos` deja dicho qué jugada
    corre): solo ahí la mano suelta se aparta de la cara de su dueño (`manos_lab3d.libra_la_cara`); a quien corre de
    prisa el puño le sube hasta la barbilla y ese es su braceo. Y en la patada de producción, el brazo que va atrás no se
    pide cruzado hacia adentro (`manos_lab3d.cruza_al_patear`): saltaba detrás de la espalda. Y anota en `puestas` la
    pose entera de cada cuadro (en `posando`, cuáles posa la jugada que corre, y en `de_jugada`, qué jugada posó cada
    uno): con ellas la jugada que entra suelta poco a poco la pose en que quedó la anterior (`_desde_donde_quedo`) y la
    espera de quien va a disparar se hace ya en su postura de tiro (`_en_guardia`)."""
    anotados = self.__dict__.setdefault("sueltos", {"l": set(), "r": set()})
    de_la_jugada = self.__dict__.get("brazos_sueltos", "")
    for lado in "lr":
        va = a.pop(f"suelto_{lado}", None)
        if va is None:
            va = lado in de_la_jugada and not a.get(f"eul_hombro_{lado}")
        (anotados[lado].add if va else anotados[lado].discard)(f)
    festeja = self.__dict__.setdefault("festeja", set())
    (festeja.add if self.__dict__.get("jugada") == "festejar" else festeja.discard)(f)
    if self.__dict__.get("jugada") == "patear":      # la patada cruza el brazo solo en la medida en que va al frente
        for lado in "lr":
            if f"abre_{lado}" in a and not a.get(f"eul_hombro_{lado}"):
                a[f"abre_{lado}"] = manos_lab3d.cruza_al_patear(a[f"abre_{lado}"], a.get(f"brazo_{lado}", 0.0))
    if self.__dict__.get("jugada") == "festejar":    # el festejo es de todo el cuerpo, no solo de los brazos (24 y 95)
        pone = piernas_lab3d.cuerpo_del_festejo(a.get("brazo_l", 0.0), a.get("brazo_r", 0.0), a.get("ladea", 0.0), a.get("inclina", 0.0))
        for n in ("inclina", "ladea"):
            a[n] = pone[n]
        a["gira"] = a.get("gira", 0.0) + pone["gira"]
        if "pos" in a:                               # la cadera se va de lado y las piernas giran lo mismo: los pies no se mueven
            va = piernas_lab3d.corre_la_cadera(pone["cadera"], self.muslo_l + self.pierna_l)
            mira = a.get("mira", self.mira0)
            a["pos"] = Vector(a["pos"]) + Vector((math.cos(mira), math.sin(mira), 0.0)) * va
            a["abrep_l"], a["abrep_r"] = a.get("abrep_l", 0.0) + pone["cadera"], a.get("abrep_r", 0.0) - pone["cadera"]
    hecho = _POSE(self, f, **a)
    self.__dict__.setdefault("giros", {})[f] = tuple((tuple(self.j[f"hombro_{lado}"].rotation_euler), tuple(self.j[f"codo_{lado}"].rotation_euler))
                                                     for lado in "lr")
    self.__dict__.setdefault("puestas", {})[f] = _puesta(self)
    self.__dict__.setdefault("de_jugada", {})[f] = self.__dict__.get("jugada", "")
    if self.__dict__.get("posando") is not None:
        self.posando.add(f)
    return hecho


def _de_brazos_sueltos(jugada):
    """Una jugada de producción en la que los brazos no van a ningún punto: mientras corre, sus poses quedan anotadas como
    de brazos sueltos (`_pose_anotada`), y queda dicho cuál es (`jugada`: el festejo se anota aparte). Producción no
    cambia: este módulo solo se carga con el laboratorio."""
    def con_brazos_sueltos(p, *a, **k):
        antes, era = p.__dict__.get("brazos_sueltos", ""), p.__dict__.get("jugada", "")
        p.brazos_sueltos, p.jugada = "lr", jugada.__name__
        try:
            return jugada(p, *a, **k)
        finally:
            p.brazos_sueltos, p.jugada = antes, era
    return con_brazos_sueltos


def _a_zancada_pareja(paso):
    """El paso de producción (`personaje3d.paso`) con la altura de la cadera y los pies de `piernas_lab3d.zancada`. El
    de producción saca la altura de la pierna que va hacia atrás hasta la zancada máxima y de la de adelante después, y
    las dos cuentas no coinciden: en cada paso de quien corre la raíz subía de golpe (6.5 cm reales en un cuadro en los
    corredores de 093, medido el 29 dic, después de hundirse 8.4 en los cinco de antes) y los pies giraban 24 y 56
    grados en ese cuadro. Aquí se posa como en producción (muslos, rodillas, brazos y cuerpo no cambian) y encima se
    escriben la altura pareja y los tobillos sin cortes. Producción no cambia: este módulo solo se carga con el
    laboratorio."""
    def pareja(p, f, pos, mira, fase, amp, corre):
        paso(p, f, pos, mira, fase, amp, corre)
        z = piernas_lab3d.zancada(fase, amp, corre, p.s, p.muslo_l, p.pierna_l)
        lugar, giros = _puesta(p)
        tobillos = {id(p.j[f"tobillo_{lado}"]): (-math.radians(z[f"tobillo_{lado}"]), 0.0, 0.0) for lado in "lr"}
        _poner(p, ((lugar[0], lugar[1], pos[2] + z["alto"]), tuple(tobillos.get(id(o), giro) for o, giro in zip(p.todos, giros))), f)
    pareja.__name__ = paso.__name__                   # `_de_brazos_sueltos` deja dicho qué jugada es por su nombre
    return pareja


P.paso = _a_zancada_pareja(P.paso)
P.Personaje._abre_sin_choque = _abre_sin_escalon
P.Personaje.pose = _pose_anotada
for _jugada in ("parado", "correr", "paso", "festejar", "patear", "dominadas"):
    setattr(P, _jugada, _de_brazos_sueltos(getattr(P, _jugada)))


def _puesta(p) -> tuple:
    """La pose que el muñeco tiene puesta ahora: dónde va su raíz y los giros de todas sus articulaciones."""
    return tuple(p.raiz.location), tuple(tuple(o.rotation_euler) for o in p.todos)


def _poner(p, puesta: tuple, f: int | None = None) -> None:
    """Le pone al muñeco esa pose (`_puesta`); con `f`, la deja escrita en ese cuadro, como `Personaje.pose`."""
    p.raiz.location = puesta[0]
    for o, giro in zip(p.todos, puesta[1]):
        o.rotation_euler = giro
    if f is None:
        return
    for o in p.todos:
        o.keyframe_insert("rotation_euler", frame=f)
    p.raiz.keyframe_insert("location", frame=f)
    p.puestas[f] = puesta
    p.giros[f] = tuple((tuple(p.j[f"hombro_{lado}"].rotation_euler), tuple(p.j[f"codo_{lado}"].rotation_euler)) for lado in "lr")


def _anotar_como(p, f: int, f0: int) -> None:
    """Las notas del cuadro `f` (brazos sueltos, festejo y jugada que lo posó), iguales a las del cuadro `f0`."""
    for anotados in (*p.sueltos.values(), p.festeja):
        (anotados.add if f0 in anotados else anotados.discard)(f)
    p.de_jugada[f] = p.de_jugada.get(f0, "")


def _brazos_empalmados(p, quedo: tuple, primera: tuple, cuadros: list) -> None:
    """Los brazos del muñeco en los cuadros del empalme entre dos jugadas. `cuadros` = [[cuadro, la pose que pide en él
    la jugada que entra, cuánto queda de la anterior, sus giros ya mezclados (una lista)]]: aquí se les cambian los del
    hombro y el codo. Del brazo no se mezclan los giros uno por uno, sino hacia dónde apunta cada parte
    (`manos_lab3d.brazo_empalmado`): el swing del bateador deja el brazo puesto hacia un punto, con 227 grados de vuelta
    en el giro del hombro, y mezclada giro por giro esa vuelta torcía hacia adentro el brazo que el festejo echa hacia
    atrás; el antebrazo cruzaba el tronco (087 y 128, BRAZO_ATRAVIESA_CUERPO, 29 dic). Y como de la mano delante de la
    cadera a la mano detrás se pasa junto a la cadera, el brazo se abre desde el hombro lo justo para no entrar en el
    cuerpo (`manos_lab3d.hasta_librar`), con la prueba de choque con que producción posa (`Personaje._dentro` y
    `_en_cadera`, en sus mismos puntos: `manos_lab3d.puntos_del_brazo`), sin cobrarle de golpe lo que ya rozaba la pose
    en que quedó (`manos_lab3d.abre_al_empalmar`). Los giros se escriben del último cuadro hacia atrás, cada uno en la
    forma más cercana al siguiente (`manos_lab3d.giros_del_brazo`), para llegar con los mismos números a los que pide la
    jugada que entra."""
    s = p.s
    de_todos = lambda cual: next(i for i, o in enumerate(p.todos) if o is cual)
    i_torso = de_todos(p.torso)

    def choca_con(lado: str, alto, ante, torso):
        def choca(grados: float) -> bool:
            puntos = manos_lab3d.puntos_del_brazo(lado, *manos_lab3d.abierto(alto, ante, lado, grados))[2]
            return any(p._dentro(Vector(q) * s, grueso * s) or p._en_cadera(Vector(q) * s, torso, grueso * s) for q, grueso in puntos)
        return choca

    del_torso = lambda giros: Euler(giros[i_torso], p.torso.rotation_mode).to_matrix()
    for lado in "lr":
        i_hombro, i_codo = de_todos(p.j[f"hombro_{lado}"]), de_todos(p.j[f"codo_{lado}"])
        del_brazo = lambda giros: (giros[i_hombro], giros[i_codo])
        pedia = manos_lab3d.hasta_librar(choca_con(lado, *manos_lab3d.brazo_de(*del_brazo(quedo[1])), del_torso(quedo[1])))
        cerca = None
        for _, entra, queda, giros in reversed(cuadros):
            if queda <= 0.0:
                continue
            alto, ante = manos_lab3d.brazo_empalmado(del_brazo(quedo[1]), del_brazo(primera[1]), del_brazo(entra[1]), queda)
            pide = manos_lab3d.hasta_librar(choca_con(lado, alto, ante, del_torso(giros)))
            alto, ante = manos_lab3d.abierto(alto, ante, lado, manos_lab3d.abre_al_empalmar(pide, pedia, queda))
            cerca = manos_lab3d.giros_del_brazo(alto, ante, cerca or del_brazo(entra[1]))
            giros[i_hombro], giros[i_codo] = cerca


def _desde_donde_quedo(jugada):
    """Una jugada de producción que se pega detrás de otra (`parado`, `festejar`), arrancando desde donde quedó el
    muñeco. Producción las pega sin paso entre ellas: cada una arranca en su propia pose y toma su lugar de donde esté
    puesto el muñeco cuando se le llama. Medido el 29 dic: al acabar el tiro de básquetbol los brazos bajaban 154 grados
    en un cuadro (120); al acabar la patada las piernas se juntaban en un cuadro (088 y otras cinco escenas), y después
    del tiro libre con espera quien cobró se deslizaba 80 cm de regreso a donde empezó su carrera y festejaba ahí (082).
    Aquí la jugada se llama con el muñeco puesto en el último cuadro posado antes del suyo, así que sigue en ese lugar
    y mirando hacia donde miraba, y en sus primeros cuadros suelta poco a poco la pose en que quedó (`lab3d.empalme`,
    `lab3d.empalmar`; los brazos, por hacia dónde apunta cada parte y sin entrar en el cuerpo: `_brazos_empalmados`),
    contando los cuadros sin posar que haya entre las dos. Si quedó de pie con los dos pies en el
    piso (`piernas_lab3d.de_pie`) y la jugada que entra no mueve las piernas, los pies se quedan donde los plantó. Al
    salir, el cuadro de la escena y la pose puesta quedan como los deja producción. La producción no cambia: esto solo
    se carga con el laboratorio."""
    def empalmada(p, f0, f1, fps, *a, **k):
        antes = [f for f in p.__dict__.get("puestas", ()) if f < f0]
        if p.__dict__.get("posando") is not None or not antes:       # `parado` con ánimo llama a `festejar`; o es su primera jugada
            return jugada(p, f0, f1, fps, *a, **k)
        sc, fa = bpy.context.scene, max(antes)
        era = sc.frame_current
        sc.frame_set(fa)
        quedo = _puesta(p)
        tobillos = tuple(p.j[f"tobillo_{lado}"].matrix_world.translation.z - p.base.z for lado in "lr")
        plantado = piernas_lab3d.de_pie(tobillos, quedo[0][2] - p.base.z, p.alto_cadera, p.s)
        p.posando = set()
        try:
            hecho = jugada(p, f0, f1, fps, *a, **k)
        finally:
            hechos, p.posando = p.posando, None
        cuadros = round(lab3d.EMPALME * fps)
        if f0 in hechos and f0 - fa - 1 < cuadros:
            primera = p.puestas[f0]
            suyas = [p.j[f"{cual}_{lado}"] for cual in ("cadera", "rodilla", "tobillo") for lado in "lr"]
            piernas = [i for i, o in enumerate(p.todos) if any(o is q for q in suyas)]
            fijas = plantado and all(p.puestas[f][0][2] == primera[0][2] and all(p.puestas[f][1][i] == primera[1][i] for i in piernas)
                                     for f in hechos)
            empalmados = []
            for f in range(fa + 1, (max(hechos) if fijas else min(max(hechos), fa + cuadros)) + 1):
                if f >= f0 and f not in hechos:
                    continue
                entra, queda = (p.puestas[f] if f >= f0 else primera), lab3d.empalme(f - fa, cuadros)
                giros = [lab3d.empalmar(q, b, e, 1.0 if fijas and i in piernas else queda)
                         for i, (q, b, e) in enumerate(zip(quedo[1], primera[1], entra[1]))]
                empalmados.append([f, entra, queda, giros])
            _brazos_empalmados(p, quedo, primera, empalmados)       # los brazos, por hacia dónde apuntan y sin entrar en el cuerpo
            for f, entra, queda, giros in empalmados:
                alto = entra[0][2] + (quedo[0][2] - primera[0][2]) * (1.0 if fijas else queda)
                _poner(p, ((entra[0][0], entra[0][1], alto), tuple(giros)), f)
                if f < f0:                           # un cuadro que nadie había posado: va como el primero de la que entra
                    _anotar_como(p, f, f0)
        sc.frame_set(era)
        if hechos:
            _poner(p, p.puestas[max(hechos)])
        return hecho
    return empalmada


for _jugada in ("parado", "festejar"):
    setattr(P, _jugada, _desde_donde_quedo(getattr(P, _jugada)))


def _con_los_pies_a_ras(batear):
    """El golpe bajo de producción (`batear`: quien dispara en hockey) con los pies en el piso. Producción baja la cadera
    0.05 del alto con las piernas a 10 y 20 grados, abiertas 12, y no dobla el tobillo: el tobillo quedaba 0.018 del alto
    abajo de su altura de pie plano y el pie, inclinado 10 grados con la espinilla; la punta de los pies del muñeco iba
    6.5 cm reales bajo el hielo toda la espera y el arranque del golpe (PIE_BAJO_EL_PISO en 114 y 144, control de toda la
    cola del 30 dic). Aquí cada pose que escribe lleva las piernas plantadas (`piernas_lab3d.plantada`), con la misma
    cadera y lo mismo de abiertas: la rodilla dobla lo que pide esa altura y el tobillo deja el pie plano. La producción
    no cambia: esto solo se carga con el laboratorio."""
    def plantado(p, *a, **k):
        posar = p.pose

        def a_ras(f, **pose):
            if "pos" in pose and "abrep_l" in pose and "abrep_r" in pose:
                cadera = pose["pos"][2] - (piernas_lab3d.CADERA + piernas_lab3d.TOBILLO) * p.s - p.base.z
                for lado in "lr":
                    una = piernas_lab3d.plantada(cadera, p.muslo_l, p.pierna_l, 0.0, abre=-pose[f"abrep_{lado}"])
                    pose.update({f"{n}_{lado}": una[n] for n in ("pierna", "rodilla", "tobillo")})
            return posar(f, **pose)

        p.pose = a_ras                                # solo mientras posa esta jugada
        try:
            return batear(p, *a, **k)
        finally:
            del p.pose
    return plantado


P.batear = _con_los_pies_a_ras(P.batear)


def _en_guardia(batear):
    """El swing de producción (`batear`), con la espera corta de antes ya en su postura de arranque. Producción pega
    `parado` y `batear` sin paso entre los dos: quien dispara en hockey esperaba 12 cuadros de pie y en el 13 aparecía
    agachado 40 grados, con las rodillas dobladas y los brazos al frente; las manos se movían 46 cm reales en un cuadro
    (114 y otras cuatro escenas, medido el 29 dic). Aquí, si el muñeco abre con una espera corta (`lab3d.espera_antes`),
    esos cuadros llevan la primera pose del swing: espera como quien va a disparar, con el palo en el hielo. La
    producción no cambia: esto solo se carga con el laboratorio."""
    def con_la_espera_en_guardia(p, f0, fps, *a, **k):
        golpe = batear(p, f0, fps, *a, **k)
        ultima = _puesta(p)
        for f in lab3d.espera_antes(p.de_jugada, f0, fps):
            _poner(p, p.puestas[f0], f)
            _anotar_como(p, f, f0)
        _poner(p, ultima)                             # como queda al salir de producción: con la última pose que escribió
        return golpe
    return con_la_espera_en_guardia


P.batear = _en_guardia(P.batear)

# quien dispara en hockey: el palo con las dos manos (tiro_lab3d), en lugar de colgado de una muñeca
P.batear = H.con_las_dos_manos(P.batear)


def _swing_del_laboratorio(p, f0: int, fps: int, pos, mira: float, bate) -> int:
    """El bateo del laboratorio (`bateo_lab3d`) en lugar del de producción (`personaje3d.swing_bate`), con sus mismos
    cuadros (`tiempos.f_swing`) y regresando lo mismo: el cuadro del golpe, en el que producción manda la pelota al punto
    dulce del bate. Con el de producción las manos de quien actúa no empuñaban el bate: iban abiertas y el mango les pasaba
    por la muñeca; del golpe en adelante sus muñecas no podían seguirlo (les faltaban hasta 54 grados), el bate acababa
    envuelto detrás de la espalda y, al festejar, se quedaba a 12 cm de la mano (128, visto de cerca y medido el 29 dic).
    Aquí el muñeco queda posado hasta el último cuadro de la escena: espera, carga y batea con las dos manos; después del
    golpe la de arriba suelta el bate y la de adelante lo lleva al frente, lo baja y se queda con él a su lado, respirando
    y volteando a la cámara (`bateo_lab3d.asentado`). Con las dos manos hasta el final, la cámara veía los puños o el bate
    junto a su cara (`bateo_lab3d.junto_a_la_cara`).
    El bate ya no cuelga de una mano del muñeco: va por el mundo, por donde lo llevan, y cada mano es un agarre (`agarres`)
    con el codo de cada pose (`codos`): quien actúa lo empuña al vestirse (`actuacion_lab3d.agarrar`) y el control mide lo
    que eso le pide a sus muñecas (`revisar_escena`). El de la mano de adelante dura toda la escena. El de la de arriba
    dice hasta qué cuadro lo lleva y en cuántos lo deja y abre la mano (`suelta`): desde ahí ese brazo va suelto
    (`suelto_r`), como cualquier brazo que no va a ningún punto, y quien lo actúa pasa del mango a eso sin cortes: se
    recoge delante del cuerpo mientras termina el swing y baja a colgar cuando se endereza (`bateo_lab3d.RECOGIDA`). Las
    muñecas del muñeco van a donde el swing pone las de quien lo actúa, con los brazos del muñeco. La producción no
    cambia: esto solo se carga con el laboratorio."""
    sc = bpy.context.scene
    s, mio, nombre = p.s, CUERPO[None], p.raiz.name.removesuffix("_raiz")
    _, golpe = P.T.f_swing(fps, f0)
    p.torso.rotation_mode = "ZYX"                     # primero gira sobre la espalda y luego se inclina (`bateo_lab3d.torso`)
    al_mundo = Matrix.Rotation(mira, 3, "Z")
    costado = Vector((math.cos(mira), math.sin(mira), 0.0))

    def pierna(sx, raiz_x, raiz_z, pie):
        """Los giros de una pierna con su tobillo en `pie`: la cuenta de `personaje3d.swing_bate`."""
        vx, vy, vz = pie[0] - (raiz_x + sx * piernas_lab3d.SEPARA * s), pie[1], pie[2] - (raiz_z - piernas_lab3d.CADERA * s)
        linea, ang, dob = P._ik(p.muslo_l, p.pierna_l, -vy, math.hypot(vx, vz))
        return math.degrees(linea + ang), math.degrees(dob), -math.degrees(math.atan2(sx * vx, -vz))

    bate.parent = None                                # ya no cuelga de la mano derecha del muñeco: va por donde lo llevan
    for o in bate.children_recursive:
        if o.type == "MESH":
            o["en_mano"] = nombre                     # que sus manos lo toquen no es un choque (calidad3d)
    rutas, codos, previo, lleva, giro_previo = {"l": {}, "r": {}}, {"l": {}, "r": {}}, {}, None, None
    hasta, deja, abre = f0, int(round(B.DEJA * fps)), int(round(B.ABRE * fps))
    for f in range(f0, sc.frame_end + 1):
        q = B.pose((f - golpe) / fps)
        if q["suelta"] == 0.0:
            hasta = f                                 # el último cuadro en que la mano de arriba lleva el bate
        b = B.brazos(cuerpo(p), q)                    # con las medidas de quien lo actúa: su mango queda a su alcance
        suyo = B.brazos(mio, q)["r"] if q["suelta"] > 0.0 else None       # y el brazo que ya soltó, con las del muñeco
        pn = B.piernas(q, p.alto_cadera / s)
        raiz_x, raiz_z = pn["raiz"][0] * s, pn["raiz"][1] * s
        ml, rl, al = pierna(1, raiz_x, raiz_z, Vector(pn["pie_l"]) * s)
        mr, rr, ar = pierna(-1, raiz_x, raiz_z, Vector(pn["pie_r"]) * s)
        raiz = Vector((pos[0], pos[1], p.base.z + raiz_z)) + costado * raiz_x
        al_torso = tuple(zip(*B.torso(q["giro"], q["inclina"])))
        eul = {}
        for lado, sx in (("l", 1.0), ("r", -1.0)):   # los brazos del muñeco, con sus medidas, a las muñecas del swing
            hombro = (sx * mio["hombro"][0], mio["hombro"][1], mio["hombro"][2])
            va, polo = manos_lab3d._por(al_torso, b[lado]["muneca"]), manos_lab3d._por(al_torso, b[lado]["polo"])
            if lado == "r" and suyo:
                # Ya suelto, el brazo del muñeco pasa a colgar como cuelga el suyo: de ahí lo cuelga quien lo actúa, por
                # fuera de su cadera (`manos_lab3d.con_sus_hombros`). Yendo a donde colgaría la muñeca de la actriz, que
                # tiene los hombros más angostos que la cadera, la mano le quedaba dentro del short y el vestir la sacaba
                # de golpe: 16 cm en un cuadro (MANO_A_BRINCOS, 128, medido el 29 dic)
                va, polo = (manos_lab3d._mas(manos_lab3d._mas(a, a, -q["suelta"]), manos_lab3d._por(al_torso, suyo[k]), q["suelta"])
                            for a, k in ((va, "muneca"), (polo, "polo")))
            codo, llega, _ = manos_lab3d.codo_de(hombro, va, mio["brazo"], mio["antebrazo"], polo)
            ang = P._angulos_brazo((Vector(codo) - Vector(hombro)).normalized(), (Vector(llega) - Vector(codo)).normalized(),
                                   previo.get(lado))
            previo[lado] = ang
            eul[lado] = ((ang[0], 0.0, ang[1]), (-ang[2], 0.0, ang[3]))
        p.pose(f, pos=raiz, mira=mira, inclina=q["inclina"], gira=q["giro"],
               eul_hombro_l=eul["l"][0], eul_codo_l=eul["l"][1], eul_hombro_r=eul["r"][0], eul_codo_r=eul["r"][1],
               pierna_l=ml, rodilla_l=rl, abrep_l=al, tobillo_l=rl - ml,
               pierna_r=mr, rodilla_r=rr, abrep_r=ar, tobillo_r=rr - mr - pn["talon_r"],
               cabeza=q["cabeza"], cabeza_gira=q["cabeza_gira"], suelto_r=q["suelta"] > 0.0)
        # el bate, del pomo hacia su punta (su eje z apunta al revés); lo que gira sobre sí mismo, lo menos de cuadro a cuadro
        ez = -(al_mundo @ Vector(b["bate"])).normalized()
        ex = lleva - ez * lleva.dot(ez) if lleva is not None else Vector((0.0, 0.0, 1.0)).cross(ez)
        lleva = ex.normalized() if ex.length > 1e-3 else ez.orthogonal().normalized()
        giro = Matrix((lleva, ez.cross(lleva), ez)).transposed().to_quaternion()
        if giro_previo is not None and giro_previo.dot(giro) < 0:
            giro.negate()
        giro_previo = giro.copy()
        bate.location = raiz + al_mundo @ (Vector(b["origen"]) * s)
        bate.rotation_quaternion = giro
        bate.keyframe_insert("location", frame=f)
        bate.keyframe_insert("rotation_quaternion", frame=f)
        for lado in "lr":                             # cada mano, cerrada sobre el mango con el rumbo de su antebrazo
            if lado == "r" and f >= hasta + deja:     # la de arriba ya lo dejó: su brazo va suelto
                continue
            dedos, palma = al_mundo @ Vector(b[lado]["dedos"]), al_mundo @ Vector(b[lado]["palma"])
            rutas[lado][f] = (raiz + al_mundo @ (Vector(b[lado]["centro"]) * s), Matrix((dedos, palma, dedos.cross(palma))).transposed())
            codos[lado][f] = tuple(al_mundo @ Vector(b[lado]["polo"]))
    p.agarres = [*getattr(p, "agarres", []),
                 *({"ruta": rutas[lado], "r": B.R_MANGO * s, "manos": {lado: ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0))},
                    "codos": {lado: codos[lado]}, "dedos": "manubrio",
                    # la de arriba: hasta qué cuadro lo lleva y en cuántos lo deja y abre la mano
                    **({"suelta": (hasta, deja, abre)} if lado == "r" else {})} for lado in "lr")]
    p.lleva = {"l": set(), "r": set()}                # ninguna mano sigue ya a la del muñeco: van al mango
    p.batea = (f0, sc.frame_end, golpe, mira)         # ya posado hasta el final: no festeja (`_con_el_bate_en_la_mano`)
    p.cara_actor = "atento"                           # espera y batea concentrado; ya que le pegó, contento
    p.caras = [(1, "atento"), (golpe + int(0.3 * fps), "feliz")]
    return golpe


P.swing_bate = _swing_del_laboratorio


def _con_el_bate_en_la_mano(parado):
    """`parado` de producción, menos para quien batea con el swing del laboratorio. Al acabar el swing, producción pone al
    bateador a festejar con brincos (`parado` con ánimo) y el bate colgado de una mano: ahí el bate se quedaba a 12 cm de
    la mano de quien lo actúa y esa mano entraba 49 mm en el muslo (128, medido el 29 dic). El swing del laboratorio ya
    lo posó hasta el último cuadro con el bate en la mano de adelante (`_swing_del_laboratorio`): aquí no se le vuelve a
    posar. La producción no cambia: esto solo se carga con el laboratorio."""
    def con_su_bate(p, *a, **k):
        if getattr(p, "batea", None) or getattr(p, "con_palo", None):
            return None
        return parado(p, *a, **k)
    return con_su_bate


P.parado = _con_el_bate_en_la_mano(P.parado)

# El tren superior del tiro en suspensión: (segundo del tiro, brazo, codo, abre, inclina, cabeza), en grados. La primera
# clave, la del segundo 0, es la pose con que el tirador llega de la espera. Sube el balón al agacharse, lo lleva sobre
# la frente al dejar el piso, estira los brazos cerca de lo más alto del brinco (el balón se suelta a los 0.70 segundos,
# `tiempos.f_canasta`) y los deja arriba mientras cae, siguiendo el balón con la mirada.
TIRO = ((0.20, 76.0, 112.0, 7.0, 9.0, -2.0), (0.35, 100.0, 110.0, 8.0, 6.0, -4.0), (0.50, 135.0, 60.0, 8.0, 1.0, -8.0),
        (0.65, 170.0, 8.0, 8.0, -2.0, -12.0), (0.95, 160.0, 10.0, 8.0, 0.0, -14.0), (1.30, 150.0, 10.0, 8.0, 2.0, -15.0),
        (1.90, 150.0, 10.0, 8.0, 0.0, -15.0))


def _tiro_en_suspension(p, f0: int, fps: int, pos, mira=0.0):
    """El tiro de básquetbol de producción (`personaje3d.tirar_canasta`), sin cortes: los mismos cuadros, los mismos
    tiempos y lo mismo que regresa. Producción lo hace en tres tramos que no casan: al despegar la cadera subía 22 cm
    reales en un cuadro y las rodillas pasaban de 73 grados a 15; al caer, los brazos bajaban 20 grados y la cabeza 15
    de golpe, y arrancaba con los codos 30 grados más doblados que en la espera (120, medido el 29 dic). Aquí la cadera
    y las piernas van con `piernas_lab3d.suspension` y el tren superior por una curva que pasa por sus claves (`TIRO`),
    desde la pose con que llega de la espera. La producción no cambia: esto solo se carga con el laboratorio."""
    antes = [f for f in p.__dict__.get("puestas", ()) if f <= f0]      # la espera posa también el cuadro en que arranca el tiro
    viene, llega = 0.0, {"brazo_l": 60.0, "codo_l": 110.0, "abre_l": 8.0, "inclina": 0.0, "cabeza": 0.0}
    if antes:
        _poner(p, p.puestas[max(antes)])
        viene, llega = p.raiz.location.z - p.base.z - p.alto_cadera, P._pose_actual(p)
    claves = [(0.0, llega["brazo_l"], llega["codo_l"], llega["abre_l"], llega["inclina"], llega["cabeza"]), *TIRO]
    for f in range(f0, f0 + int(1.1 * fps) + int(0.8 * fps)):
        t = (f - f0) / fps
        brazo, codo, abre, inclina, cabeza = P._curva(claves, lab3d.desde_quieto(t, TIRO[0][0]))
        cuerpo = piernas_lab3d.suspension(t, p.s, p.muslo_l, p.pierna_l, P.T.G, viene)
        piernas = {f"{n}_{lado}": cuerpo[n] for n in ("pierna", "rodilla", "tobillo") for lado in "lr"}
        p.pose(f, pos=Vector((pos[0], pos[1], p.base.z + p.alto_cadera + cuerpo["alto"])), mira=mira, brazo_l=brazo, brazo_r=brazo,
               codo_l=max(4.0, codo), codo_r=max(4.0, codo), abre_l=abre, abre_r=abre, inclina=inclina, cabeza=cabeza, **piernas)
    return f0 + int(0.62 * fps)


P.tirar_canasta = _tiro_en_suspension


def _lanza_y_atrapa_sin_cortes(p, f0: int, f1: int, fps: int, pos, sueltas: list, radio: float = 0.19, mira: float = 0.0) -> dict:
    """El beisbolista que avienta la pelota y la atrapa (`personaje3d.lanzar_y_atrapar`), sin sus frenadas en seco: la
    misma jugada, con los mismos tiempos y la misma pelota, pero la mano sube, baja y cede con `manos_lab3d.avienta` y
    la cabeza sigue a la pelota con `manos_lab3d.suavizada`. La de producción abre la escena un cuadro después de una
    atrapada que no se vio (la mano daba un brinco en los cuadros 2 a 5: BRAZO_A_BRINCOS en 7 escenas), frena la mano en
    seco al soltar la pelota y al terminar de ceder con ella, y arranca y para la cabeza de golpe (136, medido el 29
    dic). Y la mano va horizontal, con la palma arriba y la pelota de su tamaño en ella (`palmas_lab3d.palma_arriba`): iba
    de canto, con el pulgar arriba, y la pelota caía en la muñeca (SM, 31 dic: «la mano está vertical y debería estar
    horizontal»). Regresa lo mismo: {cuadro: (posición de la pelota, giro de la pelota)}. Producción no cambia: este módulo solo
    se carga con el laboratorio."""
    s = p.s
    paso = (sueltas[1] - sueltas[0]) if len(sueltas) > 1 else int(P.T.PASO_PELOTA * fps)
    sueltas = [sueltas[0] - paso] + list(sueltas)              # ya venía jugando con ella
    while sueltas[-1] < f1 + paso:
        sueltas.append(sueltas[-1] + paso)
    aire = max(2, int(round(P.T.AIRE_PELOTA * fps)))
    alto = P.T.G * (aire / fps) ** 2 / 8                       # lo que sube la pelota
    radio = pelota_lab3d.R_BEISBOL                             # la misma que lanza el pitcher: la de producción mide 1.7 veces más

    def tanda(f: int) -> int:
        return max(i for i, t in enumerate(sueltas) if t <= f) if f >= sueltas[0] else 0

    previo, centros = None, {}
    for f in range(f0, f1 + 1):
        k = tanda(f)
        dz, flex = manos_lab3d.avienta((f - sueltas[k]) / fps, (sueltas[k + 1] - f) / fps, aire / fps, vista=sueltas[k] + aire >= f0)
        centros[f] = palmas_lab3d.centro_al_aventar(dz, radio / s)
        previo, (hombro, codo) = pelota_lab3d.brazo_en_la_palma(p, centros[f], radio, previo)
        vaiven = math.sin(2 * math.pi * 0.5 * (f - f0) / fps)
        p.pose(f, pos=Vector((pos[0], pos[1], p.alto_cadera - 0.012 * s * flex)), mira=mira, inclina=3,
               eul_hombro_r=hombro, eul_codo_r=codo, brazo_l=5 + 3 * vaiven, codo_l=16, abre_l=-9,
               pierna_l=3 + 5 * flex, pierna_r=3 + 5 * flex, rodilla_l=6 + 10 * flex, rodilla_r=6 + 10 * flex,
               abrep_l=-5, abrep_r=-5, tobillo_l=3 + 5 * flex, tobillo_r=3 + 5 * flex)
    sc = bpy.context.scene                                     # segunda pasada, con el brazo ya puesto: la pelota y la mirada
    pelota_lab3d.en_la_palma(p, "r", centros, radio)           # la mano, palma arriba toda la escena; la pelota, en la palma
    manos = {f: c for f, (c, _) in p.agarres[-1]["ruta"].items()}
    ruta, sube = {}, []
    for f in range(f0, f1 + 1):
        k = tanda(f)
        n = f - sueltas[k]
        if 0 <= n <= aire:                                     # en el aire: de donde la soltó a donde la atrapa
            u = n / aire
            pelota = manos[max(f0, min(f1, sueltas[k]))].lerp(manos[max(f0, min(f1, sueltas[k] + aire))], u)
            pelota.z += 4 * alto * u * (1 - u)
        else:
            pelota = manos[f].copy()
        t = (f - f0) / fps
        ruta[f] = (pelota, (t * 1.9, t * 0.8, 0.4))            # gira despacio: se le ven las costuras
        sube.append(max(0.0, min(1.0, (pelota.z - manos[f].z) / alto)) if alto > 0 else 0.0)
    de_la_cabeza = next(i for i, o in enumerate(p.todos) if o is p.cabeza)
    for f, mira_arriba in zip(range(f0, f1 + 1), manos_lab3d.suavizada(sube)):
        giro = (math.radians(24 - 26 * mira_arriba), 0.0, math.radians(-14 * (1 - mira_arriba)))
        p.cabeza.rotation_euler = giro
        p.cabeza.keyframe_insert("rotation_euler", frame=f)
        lugar, giros = p.puestas[f]                            # la pose anotada de ese cuadro, con la cabeza como quedó
        p.puestas[f] = (lugar, giros[:de_la_cabeza] + (giro,) + giros[de_la_cabeza + 1:])
    sc.frame_set(1)
    return ruta


P.lanzar_y_atrapar = _lanza_y_atrapa_sin_cortes


def _plantadas_a_ras(p, z_raiz: float, adelante: float = 0.0) -> dict:
    """Las piernas de quien se agacha con los pies en el piso, para las jugadas de producción que corren en el
    laboratorio (`festejar`, `rematar`, `tirar_canasta`): `personaje3d._piernas_plantadas` deja el tobillo a 0.07 del
    alto del muñeco sobre el piso y de pie va a 0.03, así que agachado flotaba (3.7 cm reales todo el festejo del
    voleibol de playa, 113, medido el 29 dic) y al despegar los pies bajaban de golpe. Aquí el tobillo queda a su altura
    de pie plano (`piernas_lab3d.plantada`). La producción no cambia: esto solo se carga con el laboratorio."""
    cadera = max(0.3 * p.s, z_raiz - (piernas_lab3d.CADERA + piernas_lab3d.TOBILLO) * p.s - p.base.z)
    una = piernas_lab3d.plantada(cadera, p.muslo_l, p.pierna_l, adelante)
    return {f"{n}_{lado}": una[n] for n in ("pierna", "rodilla", "tobillo") for lado in "lr"}


P._piernas_plantadas = _plantadas_a_ras
_entre_de_produccion = P._entre


def _entre_sin_escalon(claves: list, t: float) -> dict:
    """La pose entre dos claves, como `personaje3d._entre`, pero sin escalón cuando dos claves caen en el mismo
    instante: `personaje3d.festejar` deja así la altura de la cadera al terminar de caer de su brinco y quien festejaba
    bajaba 4.3 cm reales de un cuadro al siguiente (113, medido el 29 dic). De las dos queda la última
    (`lab3d.sin_claves_dobles`): la caída se endereza directo a la altura del vaivén que sigue. La producción no cambia:
    esto solo se carga con el laboratorio."""
    return _entre_de_produccion(lab3d.sin_claves_dobles(claves), t)


P._entre = _entre_sin_escalon

# Lo que producción arma y le cuelga de una mano al muñeco: el bate, el palo de golf, el de hockey y la raqueta de la
# jugada de siempre. Cuando entra quien actúa al muñeco, `actor3d` esconde al muñeco con todo lo que cuelga de él: en el
# laboratorio el bateador bateaba SIN BATE (128, visto en 12 cuadros y medido el 29 dic: sus tres piezas salían ocultas).
UTILERIA_EN_MANO = ("bate", "bate_beisbol", "palo_golf", "raqueta")


def _utileria_a_la_vista(arma):
    """Lo que producción le cuelga de la mano al muñeco (`UTILERIA_EN_MANO`), marcado al armarlo: cada pieza nueva lleva en
    `utileria` el nombre de quien la lleva, para volver a enseñarla cuando entre quien lo actúa (`_ensenar_utileria`), y
    esa mano queda anotada en `lleva` toda la escena: quien actúa la deja donde va la del muñeco, que es donde está el
    mango (actuacion_lab3d.con_sus_rumbos), o lo que lleva se quedaría flotando. La producción no cambia: esto solo se
    carga con el laboratorio."""
    def armada(p, *a, **k):
        antes = {o.name for o in bpy.data.objects}
        hecho = arma(p, *a, **k)
        lado = k.get("lado", a[0] if a and a[0] in ("l", "r") else "r")
        for o in bpy.data.objects:
            if o.type == "MESH" and o.name not in antes:
                o["utileria"] = p.raiz.name.removesuffix("_raiz")
        p.__dict__.setdefault("lleva", {"l": set(), "r": set()})[lado].update(range(1, bpy.context.scene.frame_end + 1))
        return hecho
    return armada


for _arma in UTILERIA_EN_MANO:
    setattr(P, _arma, _utileria_a_la_vista(getattr(P, _arma)))

P.bate = H.con_su_palo(P.bate)
# y quien juega golf, también con las dos manos (golf_lab3d)
P.palo_golf = H.palo_de_golf
P.swing_golf = H.golpe_de_golf


def _ensenar_utileria(act, p) -> list:
    """Lo que producción le colgó de la mano al muñeco `p` (`_utileria_a_la_vista`), otra vez a la vista ahora que lo
    actúa `act`: sigue colgado de la mano del muñeco, que no se ve, y va a donde va ella. Queda entre lo que `act` trae
    puesto (`puesto`): en las tomas en que quien lo lleva no sale, tampoco sale lo que lleva (futbol_lab3d.aplicar_tomas).
    Regresa las piezas."""
    nombre = p.raiz.name.removesuffix("_raiz")
    # lo que sigue colgado de su mano y lo que el laboratorio soltó de ella (el bate que llevan las dos manos)
    suyas = [o for o in bpy.data.objects if o.type == "MESH" and o.get("utileria") == nombre]
    for o in suyas:
        o.hide_render = False
    act.puesto = getattr(act, "puesto", []) + [o for o in suyas if o not in getattr(act, "puesto", [])]
    return suyas


def _cuelga_de_la_mano(p) -> list:
    """Las piezas que cuelgan de una mano del muñeco `p` y no son de su cuerpo (la mano y el pulgar): lo que lleva."""
    propias = {f"{p.raiz.name.removesuffix('_raiz')}_{parte}_{lado}" for parte in ("manoesf", "pulgar") for lado in "lr"}
    return [o for lado in "lr" for o in p.j[f"mano_{lado}"].children_recursive if o.type == "MESH" and o.name not in propias]


def _con_goggles(p) -> bool:
    """¿El muñeco `p` nada con goggles? Producción se los pone a quien nada (`personaje3d.gafas_de_nado`): dos lentes y su
    banda, que cuelgan de su cabeza y se esconden con él cuando entra quien lo actúa."""
    return any(o.name.startswith(f"{p.raiz.name}_lente") for o in p.cabeza.children)


def _anotar_lo_que_llevan(modulo) -> None:
    """Lo que producción le pega a una mano del muñeco (`_pegar_a_mano`: el trofeo que levanta, el balón que carga) o le
    pone entre las dos (`_entre_manos`) sigue a esas manos: queda anotado en `lleva` para que quien lo actúa no saque
    ese brazo de su propio hombro y la cosa se quede flotando (actuacion_lab3d.con_sus_rumbos). Solo en el laboratorio."""
    if getattr(modulo._pegar_a_mano, "anota", False):
        return
    pegar, entre = modulo._pegar_a_mano, modulo._entre_manos

    def lleva(p, lados: str, f0: int, f1: int) -> None:
        for lado in lados:
            p.__dict__.setdefault("lleva", {"l": set(), "r": set()})[lado].update(range(f0, f1 + 1))

    def pegar_anotado(obj, p, f0: int, f1: int, lado="r", desfase=(0, 0, 0)):
        lleva(p, lado, f0, f1)
        return pegar(obj, p, f0, f1, lado, desfase)

    def entre_anotado(obj, p, f0: int, f1: int, radio: float):
        lleva(p, "lr", f0, f1)
        return entre(obj, p, f0, f1, radio)
    pegar_anotado.anota = entre_anotado.anota = True
    modulo._pegar_a_mano, modulo._entre_manos = pegar_anotado, entre_anotado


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
    plata = E.material("lab_plata_reloj", PLATA, 0.38, 0.6)       # menos espejo: reflejaba el pasto y se veía verdoso (109)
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
        m.scale = (r * (0.05 if k % 3 == 0 else 0.035), r * 0.02, r * (0.14 if k % 3 == 0 else 0.08))
        m.rotation_euler = (0, a, 0)             # hacia el centro (giraban al revés y solo las de las 12, 3, 6 y 9 apuntaban bien)
        partes.append(_con_mat(m, negro))
    # las dos manecillas salen del mismo eje: giraban al revés de donde estaban puestas y quedaban sueltas, separadas del
    # centro (lista del 28 dic: 101 y 102); y el eje se ve, con su tapa (103)
    for largo, ang, ancho in ((0.62, 0.9, 0.04), (0.42, -1.9, 0.06)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + math.sin(ang) * r * largo * 0.42, y - r * 0.23,
                                                          z + math.cos(ang) * r * largo * 0.42))
        m = bpy.context.object
        m.scale = (r * ancho, r * 0.02, r * largo)
        m.rotation_euler = (0, ang, 0)
        partes.append(_con_mat(m, E.material("lab_aguja", (0.62, 0.02, 0.02), 0.4)))
    bpy.ops.mesh.primitive_cylinder_add(radius=r * 0.075, depth=r * 0.07, location=(x, y - r * 0.25, z), rotation=rot, vertices=24)
    partes.append(_con_mat(bpy.context.object, negro))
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
        if nombre == "balon_tricolor":         # el de la ABA
            o.data.materials.clear()
            o.data.materials.append(utiles_lab3d.tricolor())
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
    if nombre in utiles_lab3d.OBJETOS:
        return utiles_lab3d.objeto(nombre, pos, alto)
    if nombre == "periodico":
        return T.periodico(pos, alto, PINTADO.get("portada"))
    if nombre.startswith("bandera_"):
        return T.bandera_mesa(pos, alto, PINTADO.get("tela_objeto"))
    return None


# de canto no se reconocen (el balón de americano, de punta, parecía un barril): se mecen de frente en vez de girar
PLANOS = {"cronometro", "medalla", "silbato", "balon_americano", "guantes_boxeo", "goggles", "home", "canasta", "camiseta_amarilla", "camiseta_lunares", "raqueta", "jabalina", "periodico", "bota_oro", "jarra_clarete", *M.OBJETOS, *utiles_lab3d.PLANOS}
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
    """Columna con los colores del deporte (`lab3d.columna`) y un aro arriba (el aro va por fuera: nunca comparte cara con la columna)."""
    bpy.ops.mesh.primitive_cylinder_add(radius=radio, depth=alto, location=(x, y, alto / 2), vertices=64)
    c = bpy.context.object
    c.name = "pedestal"
    c.data.materials.append(E.material("lab_pedestal", lab3d.columna(DEPORTE)[0], 0.45))
    bev = c.modifiers.new("bisel", "BEVEL")
    bev.width, bev.segments = 0.04, 3
    bpy.ops.mesh.primitive_torus_add(major_radius=radio + 0.01, minor_radius=0.05, location=(x, y, alto - 0.12))
    aro = bpy.context.object
    aro.name = "pedestal_aro"
    aro.data.materials.append(E.material("lab_pedestal_b", lab3d.columna(DEPORTE)[1], 0.4))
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

def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _actor(p) -> str | None:
    """Quién va a actuar a este muñeco (rain o snow), o None si se queda el muñeco. Cada uno tiene el cuello y los brazos
    de otro tamaño: una mano puesta con las medidas del muñeco no cae en el mismo lugar de su cuerpo."""
    if not P.CON_ACTOR:
        return None
    if not getattr(p, "persona", None):
        X.repartir(P.PERSONAJES, FICHAS)
    return X.REPARTO[p.persona]["actor"]


# Las medidas de cada quien (dónde le quedan la barbilla, el hombro y la cintura, y lo que miden su brazo y su mano), ya en
# su talla del laboratorio. Se tomaron con la talla de producción (`talla_lab3d.MEDIDO`); desde el 30 dic quien actúa pisa
# con su suela y mide 7 % menos (fila 105 de la lista del 28 dic), y sus medidas lo siguen (`talla_lab3d.a_su_talla`).
CUERPO, ALTO_CABEZA = talla_lab3d.CUERPO, talla_lab3d.ALTO_CABEZA       # ALTO_CABEZA: de la barbilla a la coronilla, con pelo


def cuerpo(p) -> dict:
    """Las medidas de quien va a actuar a este muñeco (las del muñeco, si se queda él)."""
    return CUERPO[_actor(p)]


N.cuerpo = cuerpo                         # el tenis calcula con ellas dónde cae el puño que lleva la raqueta
C.cuerpo = cuerpo                         # y el ciclismo, cómo empuña cada quien el manubrio
pelota_lab3d.cuerpo = cuerpo              # y quien toca una pelota, hacia dónde ve su palma
L.cuerpo = cuerpo                         # y quien lanza, dónde le queda en la mano lo que lanza
H.cuerpo = cuerpo                         # y el portero de hockey, hasta dónde alcanza la mano que lleva el palo


def _cabeza(p) -> tuple:
    """De dónde a dónde llega la cabeza de quien actúa a este muñeco, en tamaños del personaje sobre el piso: (barbilla,
    coronilla). Snow lleva la cabeza más arriba que Rain (su barbilla queda en 1.67 y la de ella en 1.51): con una sola
    medida, la de ella, los bordes de la tribuna pasaban por la frente de los futbolistas sin que nada lo midiera."""
    quien = _actor(p)
    barbilla = p.alto_cadera / p.s + CUERPO[quien]["barbilla"][2]
    return barbilla - 0.04, barbilla + ALTO_CABEZA[quien]


def _sube_cabeza(p) -> Vector:
    """Lo que la coronilla de quien actúa queda más arriba que la del muñeco, en el mundo. El control medía la cabeza del
    muñeco, que coincide con la de Rain; la de Snow queda 0.19 tamaños más arriba (0.44 unidades): un texto podía quedarle
    en la frente, o el cuadro cortarle el pelo, sin que ninguna regla lo viera."""
    quien = _actor(p)
    extra = (CUERPO[quien]["barbilla"][2] + ALTO_CABEZA[quien]) - (CUERPO[None]["barbilla"][2] + ALTO_CABEZA[None])
    return Vector((0, 0, max(0.0, extra) * p.s))


def _apoyo(p, t: float, peso: int = 1, fase: float = 0.0, baja: float = 0.0, paso: float = 1.0, quieto: bool = False) -> dict:
    """Parado con el peso en una pierna (`peso`: 1 en su izquierda, -1 en su derecha): la cadera se recarga de ese lado, la
    otra rodilla se dobla y ese pie descansa medio paso adelante, con el talón apenas levantado. Los pies no se mueven del
    piso. Antes todos se paraban con las piernas abiertas iguales y las rodillas trabadas (lista del 28 dic: L6, 17, 25 y
    48). Regresa lo que `pose` necesita: `pos` y las dos piernas."""
    s = p.s
    al_mundo = Matrix.Rotation(p.mira0, 3, "Z")
    base = Vector((p.base.x, p.base.y, p.base.z))
    vaiven = 0.0 if quieto else math.sin(2 * math.pi * 0.21 * t + fase)
    cadera = base + al_mundo @ Vector((peso * (0.042 + 0.007 * vaiven) * s, 0.004 * vaiven * s, 0.0))
    cadera.z = p.base.z + p.alto_cadera - (0.012 + baja + 0.003 * vaiven) * s
    libre = "r" if peso > 0 else "l"
    para = piernas_lab3d.postura(SLUG[0], IDX[0], P.PERSONAJES.index(p) if p in P.PERSONAJES else 0)
    pies = {lado: Vector((sx * para["planta"] * s, 0.02 * s, 0.03 * s)) for lado, sx in (("l", 1), ("r", -1))}
    pies[libre] = Vector((-peso * (para["libre"] + 0.02 * (paso - 1)) * s, -para["delante"] * paso * s, 0.06 * s))
    kw = {"pos": cadera}
    for lado in "lr":
        kw.update(N._pierna(p, lado, cadera, p.mira0, base + al_mundo @ pies[lado]))
    kw[f"tobillo_{libre}"] -= 17.0                    # la punta de ese pie toca el piso; el talón queda arriba
    return kw


def _colgando(s: float, sx: int, t: float, fase: float = 0.0) -> dict:
    """El brazo que no hace nada: cuelga junto al cuerpo con el codo apenas doblado y se mece al respirar. (En «pose A»,
    separado del cuerpo y con la muñeca colgando, se leía como muñeco sin animar: L21.) Va suelto (`suelto_l`, `suelto_r`):
    quien lo actúa lo cuelga de su propio hombro (`_pose_anotada`)."""
    lado = "l" if sx > 0 else "r"
    mece = math.sin(2 * math.pi * 0.4 * t + fase)
    return {f"brazo_{lado}": 5 + 2.5 * mece, f"codo_{lado}": 17 + 3 * mece, f"abre_{lado}": 7, f"suelto_{lado}": True}


def senalar(p, f0: int, f1: int, fps: int, objetivo: Vector, lado: str | None = None, balon: float = 0.0, peso: int | None = None,
            abre: float = 0.47, muestra: str = "relajada", estira: float = 1.0) -> None:
    """Señala `objetivo` (en el mundo) y lo explica, de corrido: ya llega con el brazo arriba, lo estira con un pequeño rebote
    (el codo no se traba), mira lo que señala y luego a la cámara; después baja a media altura con la mano abierta hacia el
    dato, como quien dice «esto», y lo remarca con dos acentos. Antes el brazo se soltaba y volvía a subir igual cada tres
    segundos: se leía como un ciclo que se reinicia (lista del 28 dic, 248). El otro brazo cuelga relajado o, con `balon`
    (su radio), lo lleva bajo el brazo; el peso va en una pierna. `abre` dice cuánto sale hacia un lado la mano abierta: con
    alguien parado junto, menos, para que no parezca que lo toca. `muestra` es la forma de esa mano: con una medida que cabe
    entre dos dedos, «poquito» (56 y 199). `estira`: con el dato pegado, el brazo se
    dobla para señalarlo sin tocarlo (168)."""
    s = p.s
    base = p.raiz.location.copy()
    if lado is None:
        lado = "l" if objetivo.x > base.x else "r"     # de frente a la cámara, su izquierda está a la derecha del cuadro
    sx = 1 if lado == "l" else -1
    otro = "r" if lado == "l" else "l"
    quien = CUERPO[_actor(p)]
    alcance = (quien["brazo"] + quien["antebrazo"]) * 0.955 * estira        # el codo queda un poco doblado
    hombro = Vector((sx * quien["hombro"][0] * s, quien["hombro"][1] * s, quien["hombro"][2] * s))
    dura = (f1 - f0) / fps
    explica = min(2.7, 0.46 * dura) if dura > 3.4 else 99.0        # cuándo pasa de señalar a explicar
    p.dedos_actor = {lado: "senala", otro: "relajada"}
    p.gestos = list(getattr(p, "gestos", [])) + ([(f0, f0 + int(explica * fps), {lado: "senala"}),
                                                  (f0 + int((explica + 0.4) * fps), f1, {lado: muestra})] if explica < 90 else [])
    # explica con cara de explicar y sonríe al cerrar: sonreía igual de principio a fin (lista del 28 dic, 28)
    ojos = {}
    p.cara_actor = "explica"
    p.caras = list(getattr(p, "caras", [])) + ([(f0, "explica"), (max(f0 + 1, f1 - int(1.0 * fps)), "amable")] if dura > 3.4 else [])
    prev = previo_b = None
    peso = -sx if peso is None else peso
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        rel = objetivo - Vector((base.x, base.y, p.base.z + p.alto_cadera))
        hacia = (rel - hombro).normalized()
        sube = 0.72 + 0.28 * _suave(t / 0.3) + 0.06 * math.sin(math.pi * min(1.0, t / 0.45)) * (1 - _suave((t - 0.3) / 0.3))
        toca = 0.014 * s * math.sin(2 * math.pi * 1.25 * t) * (1 - _suave((t - 1.6) / 0.5))
        punta = hombro + hacia * alcance * s * min(1.0, sube) + Vector((0, 0, toca))
        # la mano abierta a la altura del hombro, hacia el dato; dos acentos: baja un poco y regresa
        k = _suave((t - explica) / 0.45)
        # los acentos siguen hasta que acaba la escena: en las de más de ocho segundos, después del tercero se quedaba
        # quieto (ESCENA_QUIETA en el control de toda la cola del 28 dic)
        acento = sum(math.exp(-((t - explica - d) / 0.16) ** 2) for d in (1.15, 2.25, 3.6, 4.85, 6.2, 7.45, 8.8, 10.1))
        # la mano abierta sale hacia un lado y al frente, a la altura del pecho, con el codo despegado del cuerpo (pegada
        # al hombro, con el codo cerrado, parecía que se tocaba la oreja)
        # con la medida entre los dedos, la mano sube junto a la cara: a la altura del pecho y de punta no se leía
        fuera = (sx * 0.52, -0.5, 0.2 - 0.06 * acento) if muestra == "poquito" else (sx * abre, -0.66, -0.26 - 0.1 * acento)
        abierta = hombro + Vector(fuera) * alcance * s
        polo = Vector((sx * 0.6, 0.6, -0.4)).lerp(Vector((sx * 0.3, 0.45, -1.0)), k)       # al explicar, el codo abajo
        prev, (eh, ec) = P._brazo_hacia(s, sx, punta.lerp(abierta, k), prev, polo=tuple(polo))
        # mira lo que señala, luego a la cámara; cuando abre la mano vuelve a ver el dato un momento
        mira = (1 - _suave((t - 0.9) / 0.4)) + _suave((t - explica + 0.1) / 0.3) * (1 - _suave((t - explica - 0.75) / 0.4))
        giro = math.degrees(math.atan2(rel.x, 1.6)) * 0.6 * mira
        alza = -math.degrees(math.atan2(rel.z - 0.72 * s, 2.0)) * 0.42 * mira
        respira = math.sin(2 * math.pi * 0.4 * t)
        kw = {f"eul_hombro_{lado}": eh, f"eul_codo_{lado}": ec}
        if balon:
            pegado = Vector((-sx * (0.165 * s + 2.05 * balon), -0.08 * s, 0.17 * s))
            previo_b, (kw[f"eul_hombro_{otro}"], kw[f"eul_codo_{otro}"]) = P._brazo_hacia(s, -sx, pegado, previo_b, polo=(-sx * 0.9, 0.9, -0.1))
        else:
            kw.update(_colgando(s, -sx, t, 1.3))
        p.pose(f, mira=p.mira0, ladea=-sx * (3.2 - 1.2 * k) + 0.6 * respira, gira=sx * (5 - 3 * k), inclina=1.5 * respira + 1.5 * acento,
               cabeza=alza + 2.5 * acento, cabeza_gira=giro, **_apoyo(p, t, peso, 0.7), **kw)
        ojos[f] = (objetivo.copy(), mira)           # la cabeza voltea una parte; los ojos llegan a lo que señala (150)
    p.mirada = {**getattr(p, "mirada", {}), **ojos}


SUELTA_LA_POSE = 0.38                   # segundos en que quien piensa suelta la pose cuando se le ocurre la idea


def pensar(p, f0: int, f1: int, fps: int, peso: int = -1) -> None:
    """Pensando, desde el primer cuadro: el puño debajo de la barbilla y la otra mano bajo ese codo, con el peso en una
    pierna. Las medidas son las de quien lo actúa (`CUERPO`): con las del muñeco, el puño de Rain quedaba en la clavícula
    (lista del 28 dic, L10, L11 y L43). El contacto exacto con la barbilla y con el codo lo cierra el actor al vestirse
    (actuacion_lab3d.pensativo); aquí queda la pose. Pasada la mitad se le ocurre algo: suelta la barbilla, levanta el dedo y
    voltea a ver de qué trata la pregunta. Todo el plano en la misma pose se leía como una foto (L3, 79 y 116). La suelta
    en `SUELTA_LA_POSE` segundos, y en ese mismo tiempo la suelta quien lo actúa (`p.pensativo` lleva hasta qué cuadro la
    sostiene y en cuántos la suelta). La mano izquierda baja a colgar como cuelga cualquier brazo (`_colgando`): va a donde
    ese brazo la deja, con el codo hacia donde ese brazo lo lleva, y desde que suelta la pose va suelta (`suelto_l`) para
    que quien lo actúa la cuelgue de su propio hombro. Iba a un punto fijo junto al muslo, con el codo doblado 40 grados
    y salido. En `a_colgar` queda dicho, de cada cuadro de la bajada, cómo va a ir el brazo ya colgado y qué parte de la
    bajada lleva: con eso quien lo actúa se aparta del muslo desde antes de llegar (actuacion_lab3d.al_ir_a_colgar)."""
    s = p.s
    quien = CUERPO[_actor(p)]
    bx, by, bz = quien["barbilla"]
    hx, hy, hz = quien["hombro"]
    n = quien["nudillo"]
    dura = (f1 - f0) / fps
    idea = max(2.3, 0.56 * dura) if dura > 3.3 else 99.0
    p.pensativo = (f0, min(f1, f0 + int(idea * fps)), int(round(SUELTA_LA_POSE * fps)) if idea < 90 else 0)
    p.piensa_suelto = suelto = lab3d.como_piensa(DEPORTE) == "suelto"      # la otra mano cuelga en vez de sostener el codo (22)
    p.cara_actor = "duda"                           # piensa con cara de duda: sonreía, y no se leía que no sabe (28 y 107)
    if idea < 90:
        fi = f0 + int(idea * fps)
        p.gestos = list(getattr(p, "gestos", [])) + [(f0, fi, {"r": "puno"}), (fi + int(0.2 * fps), f1, {"r": "senala", "l": "relajada"})]
        p.caras = list(getattr(p, "caras", [])) + [(fi + int(0.1 * fps), "asombro"), (fi + int(1.1 * fps), "sonrisa")]
    pr = pl = None
    hombro = Vector((0.22 * s, 0.0, 0.47 * s))          # el hombro izquierdo del muñeco y sus brazos (personaje3d._brazo_hacia)
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        k = _suave((t - idea) / SUELTA_LA_POSE)
        golpe = 0.006 * s * max(0.0, math.sin(2 * math.pi * 2.4 * t)) if 1.1 < t < 1.95 else 0.0      # se da dos toquecitos
        puno = Vector(((bx - 0.55 * n) * s, (by - 0.012) * s, (bz - 0.035 - 0.72 * n) * s + golpe))
        codo = Vector((-0.075 * s, -0.20 * s, (bz - 0.035 - 0.72 * n - quien["antebrazo"] * 0.95) * s))
        # ya con la idea, la sigue marcando con el dedo cada segundo y medio: en las preguntas de más de siete segundos
        # se quedaba quieto con el dedo arriba (ESCENA_QUIETA en el control de toda la cola del 28 dic)
        acento = sum(math.exp(-((t - idea - 0.5 - 1.5 * j) / 0.2) ** 2) for j in range(6))
        dedo = Vector((-(hx + 0.13) * s, (hy - 0.2) * s, (hz + 0.2 + 0.05 * acento) * s))        # el dedo arriba, junto a la cara
        pr, (hr, cr) = P._brazo_hacia(s, -1, puno.lerp(dedo, k), pr, polo=tuple(Vector((-0.35, -0.35, -0.9)).lerp(Vector((-0.5, 0.4, -0.8)), k)))
        busca, duda = math.sin(2 * math.pi * 0.33 * t), math.sin(2 * math.pi * 0.19 * t + 0.6)
        ladea = (2.5 + 1.2 * duda) * (1 - k) - 1.5 * k
        if suelto:                                       # sin el codo sostenido se ladea hacia el otro lado y más erguido
            ladea = (-3.0 + 1.2 * duda) * (1 - k) - 1.5 * k
        inclina = (3.0 - 2.0 * math.cos(2 * math.pi * 0.26 * t)) * (1 - k) + 1.0 * k          # se acerca y se aleja mientras piensa
        # la izquierda, de debajo del codo a colgar: va a donde la deja el brazo que cuelga (`_colgando`, abierto lo justo
        # para no entrar en su cadera), con el codo hacia donde ese brazo lo lleva. Baja por delante y por fuera: en línea
        # recta cruzaba la cadera (BRAZO_ATRAVIESA_CUERPO en una pregunta larga, control del 28 dic sobre toda la cola)
        cuelga = _colgando(s, 1, t, 0.9)
        abre = p._abre_sin_choque(1, cuelga["brazo_l"], cuelga["abre_l"], cuelga["codo_l"], inclina, ladea, 0.0)
        alto = Euler((math.radians(-cuelga["brazo_l"]), math.radians(abre), 0.0), "XYZ").to_matrix()
        codo_c = hombro + alto @ Vector((0.0, 0.0, -0.28 * s))
        colgada = codo_c + alto @ Euler((math.radians(-cuelga["codo_l"]), 0.0, 0.0), "XYZ").to_matrix() @ Vector((0.0, 0.0, -0.29 * s))
        baja = 1.0 if suelto else k
        rodeo = Vector((0.05 * s, -0.09 * s, 0.0)) * math.sin(math.pi * baja)
        pl, (hl, cl) = P._brazo_hacia(s, 1, codo.lerp(colgada, baja) + rodeo, pl,
                                      polo=tuple(Vector((0.8, 0.1, -0.6)).lerp((codo_c - hombro).normalized(), baja)))
        if f > p.pensativo[1] and not suelto:                          # a dónde va esa mano (los giros del brazo ya colgado) y qué parte de la
            p.__dict__.setdefault("a_colgar", {"l": {}, "r": {}})["l"][f] = (             # bajada lleva: actuacion_lab3d.al_ir_a_colgar
                (math.radians(-cuelga["brazo_l"]), math.radians(abre), 0.0), (math.radians(-cuelga["codo_l"]), 0.0, 0.0), k)
        ve = k * (1 - _suave((t - idea - 1.3) / 0.4))                  # voltea a ver el objeto y regresa a la cámara
        # la izquierda ya baja a colgar, o cuelga: va suelta, como cualquier brazo que cuelga
        p.pose(f, mira=p.mira0, eul_hombro_r=hr, eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cl, suelto_l=suelto or f > p.pensativo[1],
               cabeza=(-5 - 2.5 * busca) * (1 - k) - 3 * k + 3.5 * acento * k, cabeza_gira=(11 + 6 * duda) * (1 - k) + 24 * ve + 3 * k,
               ladea=ladea, inclina=inclina, **_apoyo(p, t, peso, 0.3))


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
    p.sin_palma = "r"                                  # la derecha lleva la aguja (o pule con los dedos)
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
FESTEJO = [False]                            # si en esta escena se festeja: el público del telón también (lo decide preparar)
DE_DIA = [False]                             # si la escena es a pleno sol (lo decide preparar)
DE_CIVIL = ("taller", "fabrica", "imprenta")      # cuartos donde la gente va vestida de calle
BAJO_TECHO = {"gimnasio", "alberca", "hielo"}
AL_AIRE = {"golf", "ciclismo"}               # sin gradas: el fondo son lomas y árboles


AIRE_CIFRAS = 1.3                    # separación entre caracteres de un texto con cifras (la de escena3d.texto3d es 1.1)
# El resultado del marcador («1 - 0») lleva el guion cerca de sus números: con el espacio de los demás textos (1.7) el letrero
# salía tan ancho que, para caber entre las dos banderas con aire, los números quedaban de la mitad del alto de ellas
RESULTADO = re.compile(r"\d+ - \d+")
ESPACIO_RESULTADO = 0.5


def _texto_con_aire(original):
    """El texto 3D de escena3d con más aire entre los caracteres cuando lleva cifras: con el grosor y la perspectiva los
    dígitos se encimaban (en «10» el cero tapaba el pie del uno, en «40» el brazo del cuatro tocaba el cero y en «1982» el
    uno y el nueve se montaban: lista del 28 dic, 258). El aire se da al crear la curva, antes de volverla malla."""
    def texto3d(txt, pos, *a, **k):
        if not any(c.isdigit() for c in str(txt)):
            return original(txt, pos, *a, **k)
        return _con_espacio(original, txt, pos, a, k)
    texto3d.original = original
    return texto3d


def _con_espacio(original, txt, pos, a, k):
    """Crea el texto con `original` y lo rehace con `AIRE_CIFRAS`: la función de escena3d fija el espacio en 1.1 y vuelve
    la curva malla en el mismo paso, así que aquí se arma la curva otra vez con sus mismas medidas y se cambia la malla."""
    o = original(txt, pos, *a, **k)
    tam = a[0] if a else k.get("tam", 2.5)
    grosor = a[2] if len(a) > 2 else k.get("grosor", 0.35)
    curva = bpy.data.curves.new("cifras_con_aire", "FONT")
    curva.body, curva.font, curva.size, curva.extrude, curva.bevel_depth = str(txt), bpy.data.fonts.load(str(E.FONT)), tam, grosor, 0.04
    curva.align_x = curva.align_y = "CENTER"
    curva.space_character, curva.space_word = AIRE_CIFRAS, ESPACIO_RESULTADO if RESULTADO.fullmatch(str(txt)) else 1.7
    molde = bpy.data.objects.new("cifras_con_aire", curva)
    bpy.context.collection.objects.link(molde)
    bpy.context.view_layer.update()
    malla = bpy.data.meshes.new_from_object(molde.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for m in o.data.materials:
        malla.materials.append(m)
    vieja = o.data
    o.data = malla
    bpy.data.objects.remove(molde, do_unlink=True)
    bpy.data.curves.remove(curva)
    bpy.data.meshes.remove(vieja)
    bpy.context.view_layer.update()               # quien lo pidió mide enseguida su ancho (`dimensions`)
    return o


def _plantar_a_quien_actua() -> None:
    """Quien actúa pisa el piso con su suela y a su talla (fila 105 de la lista del 28 dic): `pies_lab3d.plantar` envuelve
    el doblaje de producción (`actor3d.Actor.doblar`, `_reposo_muneco` y `_contactos`) sin tocar su archivo. Solo con el
    laboratorio y solo si en esta escena actúan; la producción no cambia."""
    if os.getenv("ENTY_ACTOR_JUGADAS"):
        from sports import actor3d
        pies_lab3d.plantar(actor3d.Actor)


def preparar(plan: dict, deporte: str, campo_png, modulo):
    """Lo que el dibujo cambia antes de armar la escena: el color de la playera del protagonista, la superficie de la
    cancha de tenis y el fondo. Regresa la imagen de la cancha (la misma, u otra repintada)."""
    global E
    E = S.E = F.E = C.E = V.E = N.E = Q.E = W.E = H.E = HI.E = J.E = modulo
    _plantar_a_quien_actua()
    if not hasattr(modulo.texto3d, "original"):
        modulo.texto3d = _texto_con_aire(modulo.texto3d)
    E._TEX["futbol"] = F.texturas_balon(E.TEX)[0]
    if lab3d.es_tiro(plan, deporte) and not (plan.get("cifra") or {}).get("valor") and (plan.get("porteria") or plan.get("desde")):
        campo_png = F.pasto(campo_png)
    if habla_ante_la_porteria(plan, deporte) or bandera_al_aire(plan, deporte) or lejos_del_saque(plan, deporte):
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
    if campo_png and sede and sede.get("tipo") == "springfield":
        campo_png = sedes_lab3d.duela(E.TEX / "duela_1891.png")
    dentro = sede and (sede["lugar"] in BAJO_TECHO) or plan.get("velodromo") is True
    DE_DIA[0] = plan.get("noche", deporte not in AL_AIRE) is False and not dentro and plan.get("lugar") not in {"playa", "lodo", *DE_CIVIL, *BAJO_TECHO}
    # detrás del número (o del signo de pregunta) no va ningún reflector: brillaba más que el dato y se le encimaba
    mojado = plan.get("lugar") == "lodo"
    LAMPARAS[0] = not sede and not mojado and plan.get("noche", True) and not (plan.get("cifra") or plan.get("titulo") or plan.get("marcador") or plan.get("lugar") == "pregunta")
    LAMPARAS[0] = LAMPARAS[0] and not en_cancha_de_tenis(plan, deporte)        # la tribuna del tenis va lejos, sin torres pintadas
    LAMPARAS[0] = LAMPARAS[0] and deporte not in AL_AIRE                       # ni en las lomas: `fondo_lab` no los pinta
    en_playa = plan.get("lugar") == "playa"
    if en_playa:
        campo_png = M.arena(E.TEX / "arena.png", deporte == "voleibol")
    if mojado and campo_png:
        campo_png = Q.cancha(campo_png, E.TEX)
    sedes_lab3d.RECTA[0] = en_cancha_de_tenis(plan, deporte)
    LAMPARAS[0] = LAMPARAS[0] and not bandera_al_aire(plan, deporte) and plan.get("accion") != "maroma"     # en el aire, quien salta se cruzaba con uno
    # en el festejo el público festeja (lista del 28 dic, 100): es la misma gente, con los brazos arriba o de pie
    FESTEJO[0] = plan.get("accion") in ("festejar", "maroma")
    U.ULTIMO.clear()
    fondo = M.fondo_playa(PISO) if en_playa else Q.nublar(fondo_lab("futbol", False, festejo=FESTEJO[0])) if mojado \
        else sedes_lab3d.telon(plan["sede"], plan.get("noche"), FESTEJO[0]) if sede \
        else V.fondo(fondo_lab("futbol", not DE_DIA[0], False, festejo=FESTEJO[0]), bool(dentro), PISO, TECHO_LAB) if plan.get("velodromo") \
        else fondo_lab(deporte, plan.get("noche", deporte not in AL_AIRE), LAMPARAS[0], bandera_al_aire(plan, deporte), FESTEJO[0])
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
    if plan.get("velodromo"):                      # la madera, en lugar de la carretera (la sube velodromo_lab3d.pista)
        V.madera(E.TEX / "mosaico_ciclismo.png")
    if campo_png and en_cancha_de_tenis(plan, deporte):
        # la cancha del laboratorio va a escala y sin la red pintada en el piso (sin red en 3D, las líneas se leían como una
        # cruz que llegaba hasta el muro); la red, con su caída y su banda de verdad, la pone tenis_lab3d.montar
        modulo.red_tenis = lambda *a, **k: None
        return N.pintar_cancha(E.TEX / "cancha_lab.png", plan.get("superficie"))
    return campo_png


SIN_CANCHA = {"taller", "fabrica", "playa", "sala_tv", "parque"}       # ahí el piso no es el de la cancha
HABLAN = {"senalar", "presentar", "pensar"}                            # quien lo hace está de pie, hablándole a la cámara


def lejos_del_saque(plan: dict, deporte: str) -> bool:
    """El marcador con los dos rivales y su balón va junto a la banda, sin el círculo central: ahí parecía un saque de centro
    con el rival encima del balón (lista del 28 dic, 223; la regla pide 9.15 m)."""
    return bool(plan.get("marcador")) and deporte == "futbol"


def habla_ante_la_porteria(plan: dict, deporte: str) -> bool:
    """Quien habla del gol con la portería detrás: ahí la portería va lejos y completa (futbol_lab3d.porteria_lejos)."""
    return deporte == "futbol" and bool(plan.get("porteria")) and plan.get("accion") in HABLAN and plan.get("lugar") not in SIN_CANCHA


def en_cancha_de_tenis(plan: dict, deporte: str) -> bool:
    return deporte == "tenis" and plan.get("lugar") not in SIN_CANCHA


def bandera_al_aire(plan: dict, deporte: str) -> bool:
    """La bandera de un Short de futbol que no trae estadio propio: va al aire libre, con cielo, lomas y pasto sin rayas, como
    en el 2D. En un estadio se leía como la sede de un partido que la voz no nombra (lista del 28 dic, 251)."""
    return deporte == "futbol" and plan.get("lugar") == "bandera" and not plan.get("sede")


FILAS_LAB, ALTO_FILA_LAB = 13, 58                     # las filas de la tribuna sin sede y lo que mide cada una (pixeles)
TECHO_LAB = PISO - 135 - FILAS_LAB * ALTO_FILA_LAB - 40      # la fila donde acaba su cubierta (y de donde cuelgan los reflectores)


CUBIERTA_DE_DIA = (146, 152, 164)    # el techo de la tribuna de día


def fondo_lab(deporte: str, noche: bool = True, lamparas: bool = True, al_aire: bool = False, festejo: bool = False):
    """Telón del laboratorio. Las gradas de siempre eran filas de puntos de colores (la crítica del 21 dic: «parece papel
    tapiz»); aquí hay público con cabeza, hombros y brazos, barandal, techo y reflectores. 100 px = 1 unidad del
    mundo y el piso queda en la fila `PISO` (escena3d.escenario cuelga la imagen de z = -5 a z = 17)."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 4400, 2244
    rnd = random.Random(7)                          # los mismos árboles en todas las escenas del video
    im, _nubes = sedes_lab3d.cielo(noche)           # el mismo cielo de las sedes: con bruma y, de día, nubes por capas
    d = ImageDraw.Draw(im)
    if deporte in AL_AIRE or al_aire:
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
    filas, alto_fila, primera = FILAS_LAB, ALTO_FILA_LAB, PISO - 135
    techo = TECHO_LAB
    # de día la tribuna conservaba la paleta de noche (gradas azul marino y público hacia el azul) y la visera era una viga
    # gris flotando en el cielo, sin techo ni soportes (lista del 28 dic: L41 y L42): gradas de concreto, público con sus
    # colores, y el techo pegado a la tribuna, con su muro del fondo en sombra y sus postes
    gradas = (44, 50, 84) if noche else (168, 166, 158)
    if not noche:
        d.rectangle((0, techo + 10, W, primera - (filas - 1) * alto_fila), fill=(84, 88, 98))
    # el público lo sienta y lo pinta publico_lab3d, el mismo de las sedes (lista del 28 dic: 100, 169 a 173 y 179): aquí
    # solo va el escalón de cada fila, de atrás hacia adelante, para que cada una tape las piernas de la otra
    gente = U.sin_sede(noche, festejo, primera, filas * alto_fila)
    U.ULTIMO[:] = gente
    escalones, luces = U.escalones_sin_sede(primera, filas * alto_fila), U.luces_sin_sede(noche)
    for f, y in enumerate(escalones):
        d.rectangle((0, y - 6, W, y + alto_fila + 20), fill=tuple(int(c * luces[f]) for c in gradas))
        for p in gente:
            if p.fila == f:
                U.pintar(d, p)
    d.rectangle((0, PISO - 128, W, PISO + 40), fill=(20, 28, 62) if noche else (44, 84, 150))      # barda de la cancha
    d.rectangle((0, PISO - 128, W, PISO - 114), fill=(30, 178, 150))
    def luz(c, k=1.0):                              # la luz de esta tribuna, para los detalles
        return tuple(max(0, min(255, int(v * k * (0.42 if noche else 1.0)))) for v in c)
    # el muro, con uso (era de un solo color: 177), y las bocas de la tribuna (174)
    detalle_lab3d.muro(d, 0, W, PISO - 114, PISO + 40, (48, 66, 148) if noche else (44, 84, 150), luz, 43, 330)
    if noche:
        d.rectangle((0, techo - 34, W, techo + 10), fill=(16, 20, 44))                              # visera del techo
    else:
        # la cubierta y sus postes, a media luz: casi blancos, una camiseta blanca se perdía contra ellos (220 y 254)
        for x in range(260, W, 520):                                                                # postes que la cargan
            d.rectangle((x - 5, techo + 10, x + 5, PISO - 128), fill=(138, 143, 152))
        d.rectangle((0, techo - 34, W, techo + 10), fill=CUBIERTA_DE_DIA)
        d.rectangle((0, techo, W, techo + 10), fill=(96, 100, 112))                                 # y su canto en sombra
    detalle_lab3d.remates(d, 0, W, lambda x: techo - 34, luz, 67, (104, 110, 122))              # y lo que asoma del techo (178)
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


def _alto_de_la_cabeza(act, tamano: float, cuadros: list) -> float:
    """Lo que mide la cabeza de quien actúa en partes del alto del cuadro, lo más de tres momentos de la escena; `tamano`, el del
    muñeco al que dobla."""
    from bpy_extras.object_utils import world_to_camera_view
    sc, mide = bpy.context.scene, 0.0
    for f in {cuadros[0], cuadros[len(cuadros) // 2], cuadros[-1]}:
        sc.frame_set(f)
        abajo = act.mundo("FK-Head")
        a, b = (world_to_camera_view(sc, sc.camera, q) for q in (abajo, abajo + Vector((0, 0, ALTO_CABEZA[act.nombre] * tamano))))
        if a.z > 0:
            mide = max(mide, abs(b.y - a.y))
    return mide or 1.0


def vestir_actores(plan: dict, deporte: str, cuadros: list, salida: Path) -> None:
    """Lo que se viste y se actúa cuando los personajes ya están armados: el uniforme del deporte, el pelo, la gorra y los
    goggles de los nadadores, el número, las manos que agarran, los gestos y el parpadeo."""
    con_actor = [p for p in P.PERSONAJES if getattr(p, "actor", None)]
    sc = bpy.context.scene
    frames, fps = sc.frame_end, sc.render.fps
    # quienes trabajan en la fábrica o en la imprenta van de pantalón. En el taller explica la misma deportista del Short,
    # con su ropa: salía de mallas grises largas en esa sola escena (lista del 28 dic, L20)
    obreros = plan.get("lugar") in DE_CIVIL and plan.get("lugar") != "taller"
    if obreros:
        deporte = "general"
    corriendo = bool(bpy.data.objects.get("mundo"))
    medido, munecas = [], []
    for i, p in enumerate(con_actor):
        act = p.actor
        # los brazos, antes de medir o vestir nada sobre el cuerpo (lista del 28 dic: 3, 5, 6 y 153). Las formas con que el
        # modelo corrige el hombro, la clavícula y el codo, cuando entran al revés (el actor alto), se voltean; y el codo
        # queda de bisagra: el doblaje copia el giro de las piezas del muñeco y el antebrazo llegaba torcido respecto al brazo.
        # El brazo derecho, que no dice hacia dónde dobla, parte del giro que su hombro traía en el cuadro doblado más
        # cercano de toda la escena (`recordar_codos`): partiendo siempre del hombro sin girar, giraba al estirarse
        volteadas = A.despertar(act)
        if volteadas:
            print(f"   ✓ {act.nombre}: {len(volteadas)} correcciones del hombro, la clavícula y el codo entraban al revés y ya "
                  f"entran al derecho", flush=True)
        A.recordar_codos(act, p, cuerpo(p))
        A.codos_de_bisagra(act, cuadros)
        # las manos, con las formas del laboratorio (manos_lab3d): producción las deja con un solo ángulo por dedo, y la que
        # no pedía forma salía abierta y plana, de maniquí (lista del 28 dic: 7, 8, 9, 145 y 146)
        pedidas = getattr(p, "dedos_actor", {})
        for lado in ("l", "r"):
            A.poner(act, lado, pedidas.get(lado, "relajada"))
        # el brazo que no va a ningún punto (cuelga, se mece, corre, festeja) copia los rumbos del muñeco y sale del hombro
        # de quien lo actúa: con la muñeca donde la tiene el muñeco iba estirado con el codo trabado, o abierto (L21)
        # la mano que lleva algo o sostiene una pose: esas se ponen después, con lo suyo
        ocupadas = {"l": set(getattr(p, "en_el_cuello", ())), "r": set()}
        for ag in [*getattr(p, "agarres", []), *([p.agarre] if getattr(p, "agarre", None) else [])]:
            for lado in ag["manos"]:                             # la que suelta lo que lleva (quien batea): hasta que lo suelta
                ocupadas[lado].update(f for f in ag["ruta"] if ("suelta" not in ag or f <= ag["suelta"][0])
                                      and ag.get("pesos", {}).get(f, 1.0) >= 1.0)
        for lado in ocupadas:                                    # y lo que sigue a la mano del muñeco (el palo, el trofeo)
            ocupadas[lado].update(getattr(p, "lleva", {}).get(lado, ()))
            if getattr(p, "pensativo", False) and not (lado == "l" and getattr(p, "piensa_suelto", False)):
                ocupadas[lado].update(range(p.pensativo[0], p.pensativo[1] + 1))
        # lo que producción le colgó de la mano al muñeco (el bate, el palo) se escondió con él: otra vez a la vista
        utileria = _ensenar_utileria(act, p)
        # la mano parte del antebrazo del muñeco, sin el giro que el esqueleto de cada actor trae de reposo: la izquierda de
        # la actriz salía girada 34 grados en todos los cuadros (114 y 147)
        A.manos_del_muneco(act, p, cuadros)
        A.con_sus_rumbos(act, p, cuadros, ocupadas, cuerpo(p))
        # y las muñecas: la mano copia el giro de la del muñeco, que no tiene muñeca, y con el brazo del actor quedaba
        # doblada. Cada mano se acomoda a su antebrazo; las que agarran algo se ponen después, con su objeto (4, 59 y 147)
        A.munecas(act, cuadros)
        playera = P.EQUIPOS[p.equipo % len(P.EQUIPOS)][0]
        ficha = getattr(act, "ficha", None)                    # con ficha ya viene vestido (fichas_lab3d.uniforme)
        if not ficha:
            if not getattr(p, "traje_entero", False):
                R.tela_de_equipo(act, playera)
            if not obreros and not getattr(p, "de_largo", False):
                R.de_corto(act, deporte)
            if deporte in R.DE_TENIS or obreros:
                R.tenis(E, act, playera, obreros or deporte not in R.SHORTS)
            if deporte == "futbol" or plan.get("lugar") == "estadio" and deporte != "americano":
                R.uniforme_futbol(E, act, playera, getattr(p, "guantes", False))
        if deporte == "natacion":
            act.de_nadador()
            R.gorra(act, E.material(f"lab_gorra{min(i, 1)}", ((0.72, 0.03, 0.05), (0.9, 0.9, 0.92))[min(i, 1)], 0.35))
            # los goggles: el Short que habla de ellos y quien nada con ellos de muñeco (46 nadadores de la cola del 29 dic
            # nadaban sin goggles: los del muñeco se esconden con él)
            if plan.get("objeto") == "goggles" and plan.get("lugar") == "alberca" or _con_goggles(p):
                R.ponerse_goggles(E, act)
        elif getattr(p, "casco", False):
            C.casco(act, playera, E.material("lab_casco_c", (0.012, 0.013, 0.016), 0.6))
            R.mangas(act, E.material("lab_manga_" + "_".join(f"{c:.2f}" for c in playera), playera, 0.6))
        elif deporte == "ciclismo" and not ficha:            # de pie, con la misma ropa: en la bandera salía de tirantes
            R.mangas(act, E.material("lab_manga_" + "_".join(f"{c:.2f}" for c in playera), playera, 0.6))
        elif deporte == "hockey" and getattr(p, "con_patines", False):
            H.vestir(act, playera, getattr(p, "jugador_hockey", False))
        elif ficha:
            pass
        elif getattr(p, "abrigado", False):                  # en el hielo, con mangas y no de tirantes
            R.mangas(act, E.material(f"lab_manga_{i}", playera, 0.7))
        elif i == 0 and plan.get("pelo") == "corto":
            R.pelo_corto(act)
        elif not corriendo and act.nombre == "rain":      # en las carreras el viento la lleva estirada hacia atrás
            act.colgar_cola(cuadros)
        if getattr(p, "abrigado", False) and not ficha and act.nombre == "rain":     # agachada sobre el hielo, se paraba como antena
            act.colgar_cola(cuadros)
        if getattr(p, "con_patines", False) and not ficha:                           # la bota del patín, no un tenis con cuchilla
            R.botines(act, (0.02, 0.02, 0.024), aparte=False)
        # el short, ya cortado: entre su orilla y el muslo no queda un hueco por el que se vea lo de adentro, negro (97)
        hueco = R.hueco_del_short(act)
        if hueco is not None and hueco > R.HUECO:
            print(f"   ✗ HUECO_BAJO_EL_SHORT {act.nombre}: entre la orilla del short y el muslo quedan {hueco * 1000:.0f} mm abiertos", flush=True)
        # la tela, ya vestido: cada prenda con los pliegues de sus zonas y su caída, distinta en cada personaje (130, 160 y 161)
        R.arrugar(act, i)
        # la piel, ya vestido: la luz del actor bajo la piel a su tamaño, menos brillo, más aspereza y vello fino (159)
        piel_lab3d.acabar(act)
        for material, le_falta in piel_lab3d.de_plastico(act):
            print(f"   ✗ PIEL_DE_PLASTICO {act.nombre}: {material}, {'; '.join(le_falta)}", flush=True)
        # el peinado de la ficha: con hebras que corren por sus mechones, no de un solo color liso y de brillo parejo (15)
        for cosa, le_falta in K.pelo_de_una_pieza(act):
            print(f"   ✗ PELO_DE_UNA_PIEZA {act.nombre}: {cosa}, {'; '.join(le_falta)}", flush=True)
        # y con la cabeza entera debajo: sin la orilla del peinado al aire ni el hueco de la cabeza a la vista
        for cosa, le_falta in K.cabeza_abierta(act):
            print(f"   ✗ CABEZA_ABIERTA {act.nombre}: {cosa}, {'; '.join(le_falta)}", flush=True)
        if corriendo and plan.get("accion") in lab3d.JUGADA and deporte in ("atletismo", "general") and not getattr(p, "gestos", None):
            A.gestos(act, [(1, frames, {"l": "puno", "r": "puno"})])        # corría con las manos abiertas, como quien pide algo
        if plan.get("lugar") == "lodo":
            Q.embarrar(act)
        A.gestos(act, getattr(p, "gestos", []))
        for ag in getattr(p, "agarres", []):                 # algo delgado (manubrio, raqueta): la mano se cierra sobre él
            suyos = [f for f in cuadros if f in ag["ruta"]]
            deja = ag.get("suelta")                          # (hasta qué cuadro lo lleva, en cuántos lo deja, en cuántos abre la mano)
            se_lo_lleva(ag, A.agarrar(act, ag["ruta"], ag["r"], ag["manos"], suyos, ag.get("polos"), ag.get("brazos"), ag.get("codos"),
                                      deja and deja[:2], ag.get("pesos")), act, p)
            for lado in ag["manos"] if not ag.get("pesos") else ():                         # su forma, en cada cuadro: solo en el primero y en el último de
                if deja:                                     # los que se visten, los dedos brincaban donde se unen dos trozos
                    A.abrir(act, lado, ag["dedos"], pedidas.get(lado, "relajada"), cuadros, deja[0], deja[2])
                else:
                    A.poner(act, lado, ag["dedos"], suyos)
            if ag.get("pesos"):                              # la que solo toca una pelota: los dedos se amoldan a ella y se van
                for lado in ag["manos"]:
                    A.amoldar(act, lado, ag["r"], pedidas.get(lado, "relajada"), ag["pesos"], cuadros)
        if getattr(p, "soltar", None):                       # después de lanzar, la mano se abre
            A.gestos(act, [(*p.soltar, {"r": "relajada"})])
        # la mano que no lleva nada, despegada del pantalón y de la pierna: el muñeco es más angosto que quien lo actúa (114).
        # Y la que lleva en el puño algo que se va con ella (la raqueta, lo que se lanza): se despega igual y lo que lleva
        # gira con el brazo. No mientras la otra mano lo sostiene por el cuello (en espera): ahí va entre las dos
        A.al_ir_a_colgar(act, p, cuadros)                    # la que baja a colgar llega ya apartada del muslo, sin esquina
        llevadas = {}
        for ag in getattr(p, "agarres", []):
            if len(ag["manos"]) == 1 and ag.get("brazos") and ag.get("lleva"):
                (lado,) = ag["manos"]
                llevadas[lado] = {"cosa": bpy.data.objects.get(ag["lleva"]), "ruta": ag["ruta"],
                                  "cuadros": set(ag["ruta"]) - set(getattr(p, "en_el_cuello", ()))}
        A.despegar(act, cuadros, ocupadas, llevadas, getattr(p, "apoyadas", None))
        sostiene_el_cuello(act, p, cuadros)                  # medido con la raqueta ya en su lugar
        if getattr(p, "guante_puesto", False):
            L.poner_guante(p, act, cuadros)
        ag = getattr(p, "agarre", None)
        if ag:
            suyos = [f for f in cuadros if f in ag["ruta"]]
            if ag.get("al_costado") and suyos:               # el balón bajo el brazo descansa en su cadera (132)
                va = A.arrimar(act, ag, suyos)
                claro, cuadro = A.claro_a_la_ropa(act, ag["ruta"], ag["r"], suyos)
                if cuadro is not None:
                    print(f"   {'✗ BALON_LEJOS_DE_LA_CADERA' if claro > 0.02 else '✓ el balón descansa en la cadera:'} {act.nombre} cuadro {cuadro}: "
                          f"se arrimó {va * 1000:.0f} mm y queda a {claro * 1000:.0f} mm suyos de su ropa", flush=True)
            A.agarrar(act, ag["ruta"], ag["r"], ag["manos"], suyos, ag.get("polos"))
            for f in sorted({suyos[0], suyos[len(suyos) // 2], suyos[-1]} if suyos else ()):
                sc.frame_set(f)
                hondo, tocan = A.hondura(act, ag["ruta"][f][0], ag["r"])
                medido.append({"cuadro": f, "hondura": round(hondo / ag["r"], 3), "vertices_que_tocan": tocan})
            if ag.get("al_pecho"):                           # y el que enseña, despegado de su ropa, con sus prendas ya dobladas (148)
                claro, cuadro = A.claro_a_la_ropa(act, ag["ruta"], ag["r"], suyos)
                if cuadro is not None:
                    print(f"   {'✗ BALON_PEGADO_A_LA_ROPA' if claro < manos_lab3d.LEJOS_DE_LA_ROPA else '✓ el balón va despegado de la ropa:'} "
                          f"{act.nombre} cuadro {cuadro}: lo más cerca, a {claro * 1000:.0f} mm suyos de su ropa", flush=True)
        if getattr(p, "pensativo", False):                   # el puño toca la barbilla y la otra mano sostiene el codo, medidos
            lejos = A.pensativo(act, [f for f in cuadros if p.pensativo[0] <= f < p.pensativo[1] + p.pensativo[2]], *p.pensativo[1:],
                                sostiene=not getattr(p, "piensa_suelto", False))
            peor = max(lejos, default=0.0)
            print(f"   {'✗ MANO_LEJOS_DE_LA_BARBILLA' if peor > TOPE_BARBILLA else '✓ el puño toca la barbilla'}: {peor * 100:.1f} cm del actor", flush=True)
        if getattr(p, "mirada", None):                       # los ojos van a lo que mira (el balón que sostiene, lo que señala)
            A.ojos_a(act, p.mirada, cuadros)
        cambios = sorted(getattr(p, "caras", []))
        if not cambios or cambios[0][0] > 1:               # la cara con la que abre la escena también es de las de aquí
            cambios.insert(0, (1, getattr(p, "cara_actor", "sonrisa")))
        alto = _alto_de_la_cabeza(act, p.s, cuadros)
        act.exagera = lab3d.exagera(alto)
        print(f"   ✓ la cara de {act.nombre}: la cabeza mide {alto:.3f} del cuadro; se exagera por {act.exagera:.2f}", flush=True)
        A.caras(act, lab3d.caras_vivas(cambios, frames, fps), fps)
        if deporte != "natacion":
            A.parpadear(act, frames, fps, 0.6 * i)
        sin = A.de_espaldas(act, p, cuadros)                 # de espaldas no asoman las pestañas (240)
        if sin:
            print(f"   ✓ {act.nombre} sale de espaldas en {sin} de {len(cuadros)} cuadros: ahí no lleva pestañas ni cejas", flush=True)
        sin_barrido_doble(act)
        # los pliegues, con la pose de cada cuadro ya hecha: lo que se dobla cada coyuntura es lo que sale el suyo
        tope = R.plegar(act, cuadros)
        faltan = R.sin_pliegues(act, tope)
        for prenda, zona in faltan:
            print(f"   ✗ TELA_SIN_PLIEGUES {act.nombre}: {prenda} se dobla en {zona} y no lleva pliegues", flush=True)
        if tope and not faltan:
            mas = max(tope, key=tope.get)
            print(f"   ✓ la tela de {act.nombre} se pliega con el cuerpo ({len(act.tela)} prendas; lo más, {mas[4:]}: {tope[mas]:.2f})", flush=True)
        # lo que el muñeco lleva en la mano se ve con quien lo actúa (UTILERIA_OCULTA): el bateador salía sin bate (128)
        ocultas = sorted({o.name for o in (*_cuelga_de_la_mano(p), *utileria) if o.hide_render})
        if ocultas:
            print(f"   ✗ UTILERIA_OCULTA {act.nombre}: lo que {p.raiz.name.removesuffix('_raiz')} lleva en la mano no se ve "
                  f"({', '.join(ocultas)})", flush=True)
        # y quien nada con goggles de muñeco los lleva puestos (NADADOR_SIN_GOGGLES)
        if _con_goggles(p) and not any(o.name.startswith("goggles_puestos") for o in act.rig.children):
            print(f"   ✗ NADADOR_SIN_GOGGLES {act.nombre}: {p.raiz.name.removesuffix('_raiz')} nada con goggles y quien lo actúa no "
                  f"los lleva", flush=True)
        # las manos se miden solo en los cuadros en que sale a cuadro: quien espera su toma escondido no cuenta (082)
        vistos = manos_lab3d.a_la_vista(cuadros, F.tomas_de(p))
        # contra el pantalón y la pierna: ninguna va metida en la tela (MANO_EN_LA_ROPA, 114)
        for lado, (hondo, cuadro) in A.en_la_ropa(act, vistos).items():
            if hondo > manos_lab3d.ROPA_HONDA:
                print(f"   ✗ MANO_EN_LA_ROPA {act.nombre} mano {lado} cuadro {cuadro}: entra {hondo * 1000:.0f} mm en el pantalón o en la pierna", flush=True)
        # el puño que va en la cintura se apoya en la cadera: no queda en el aire (MANO_LEJOS_DE_LA_CADERA)
        for lado, serie in A.huecos_de_la_mano(act, getattr(p, "apoyadas", {}), vistos).items():
            lejos, cuadro = manos_lab3d.lejos_de_la_cadera(serie)
            if cuadro is not None:
                print(f"   ✗ MANO_LEJOS_DE_LA_CADERA {act.nombre} mano {lado} cuadro {cuadro}: el puño que va en la cintura queda a "
                      f"{lejos * 1000:.0f} mm de la cadera", flush=True)
        # la mano que cuelga lleva la palma hacia su pierna, no al frente como quien pide algo (PALMA_LEJOS_DE_LA_PIERNA, 114)
        for lado, serie in A.palmas_al_colgar(act, p, vistos, ocupadas, cuerpo(p)).items():
            grados, cuadro = manos_lab3d.palma_lejos(serie)
            if cuadro is not None:
                print(f"   ✗ PALMA_LEJOS_DE_LA_PIERNA {act.nombre} mano {lado} cuadro {cuadro}: la palma de la mano que cuelga queda a "
                      f"{grados:.0f} grados del rumbo de su pierna", flush=True)
        # la mano que va suelta no queda delante de la cara de su dueño (MANO_TAPA_SU_CARA): los puños del festejo de la actriz
        for lado, serie in A.manos_ante_la_cara(act, p, vistos, ocupadas, cuerpo(p)).items():
            falta, cuadro = manos_lab3d.tapan_la_cara(serie)
            if cuadro is not None:
                print(f"   ✗ MANO_TAPA_SU_CARA {act.nombre} mano {lado} cuadro {cuadro}: el puño queda delante de su cara; "
                      f"le faltan {falta * p.s / act.s * 1000:.0f} mm hacia su lado", flush=True)
        # las muñecas, medidas como quedaron (MUNECA_DOBLADA, MUNECA_DESVIADA, ANTEBRAZO_TORCIDO y MUNECA_A_SALTOS en CALIDAD.md)
        # y lo que cada mano se aparta de la del muñeco (despegada de la ropa, cerrando un contacto): no le quiebra el camino
        for lado, serie in A.medir_munecas(act, vistos, p).items() if vistos else ():
            mal = manos_lab3d.revisar_munecas(serie)
            for regla, cuadro, grados in mal:
                print(f"   ✗ {regla} {act.nombre} mano {lado} cuadro {cuadro}: {grados} grados de más", flush=True)
            cambio, cuadro = manos_lab3d.brincos_de([(m[0], m[4], m[5]) for m in serie])
            if cuadro is not None:
                mal = [*mal, ("MANO_A_BRINCOS", cuadro, round(cambio * 1000, 1))]
                print(f"   ✗ MANO_A_BRINCOS {act.nombre} mano {lado} cuadro {cuadro}: el vestir le suma a su camino un quiebre de "
                      f"{cambio * 1000:.0f} mm de un cuadro al siguiente", flush=True)
            # (la que lleva la aguja junto al balón no lo lleva a él: `sin_palma`)
            lejos, cuadro = manos_lab3d.fuera_de_la_mano([] if lado in getattr(p, "sin_palma", "") else [(m[0], *m[6]) for m in serie])
            if cuadro is not None:                               # lo que lleva en esa mano se quedó donde va la del muñeco
                mal = [*mal, ("COSA_FUERA_DE_LA_MANO", cuadro, round(lejos * 1000, 1))]
                print(f"   ✗ COSA_FUERA_DE_LA_MANO {act.nombre} mano {lado} cuadro {cuadro}: lo que lleva queda a {lejos * 1000:.0f} mm "
                      f"más de su mano que de la del muñeco", flush=True)
            salto, cuadro, hueso = manos_lab3d.dedos_a_brincos(A.medir_dedos(act, lado, vistos))
            if cuadro is not None:                               # los dedos cambian de forma de golpe
                mal = [*mal, ("DEDOS_A_BRINCOS", cuadro, round(salto, 1))]
                print(f"   ✗ DEDOS_A_BRINCOS {act.nombre} mano {lado} cuadro {cuadro}: {hueso} gira {salto:.0f} grados de un cuadro al siguiente", flush=True)
            munecas.append({"actor": act.nombre, "mano": lado, "reglas": [list(m) for m in mal],
                            "flexion": round(max(m[1] for m in serie), 1), "extension": round(-min(m[1] for m in serie), 1),
                            "radial": round(max(m[2] for m in serie), 1), "cubital": round(-min(m[2] for m in serie), 1)})
        # la palma ve a la pelota que toca: ni de canto ni por el dorso (PALMA_NO_VE_LA_PELOTA; SM, 31 dic, 128)
        toques = 0
        for (lado, cosa), serie in A.palmas_y_pelotas(act, p, vistos).items():
            toques += len(serie)
            grados, cuadro = palmas_lab3d.de_canto(serie)
            if cuadro is not None:
                print(f"   ✗ PALMA_NO_VE_LA_PELOTA {act.nombre} mano {lado} cuadro {cuadro}: la palma queda a {grados:.0f} grados de "
                      f"{cosa}", flush=True)
        if toques:
            print(f"   ✓ {act.nombre} toca la pelota con la palma en {toques} lecturas", flush=True)
        # los brazos, como quedaron: el codo solo se dobla (CODO_TORCIDO), el hombro no gira más de lo que un hombro da ni
        # de golpe (HOMBRO_TORCIDO y HOMBRO_A_GIROS) y las correcciones del modelo van encendidas (CORRECCION_DORMIDA)
        codos = A.medir_codos(act, vistos)
        mal = brazos_lab3d.revisar_codos(codos)
        for falla in mal:
            print(f"   ✗ {falla['regla']} {act.nombre} brazo {falla['lado']} cuadro {falla['cuadro']}: {falla['grados']:.0f} grados", flush=True)
        apagadas = brazos_lab3d.dormidas(A.correcciones(act, codos))
        for falla in apagadas:
            print(f"   ✗ CORRECCION_DORMIDA {act.nombre} brazo {falla['lado']} cuadro {falla['cuadro']}: la corrección del "
                  f"{falla['cual']} vale {falla['vale']:.2f}", flush=True)
        if codos and not mal and not apagadas:
            doblado = max(codos, key=lambda q: q["flexion"])
            print(f"   ✓ los codos de {act.nombre} solo se doblan: lo más que el antebrazo gira respecto al brazo, "
                  f"{max(abs(q['torsion']) for q in codos):.1f} grados; el hombro, hasta "
                  f"{max((abs(q['hombro']) for q in codos if q['flexion'] >= brazos_lab3d.SE_VE_DOBLADO), default=0.0):.0f} "
                  f"(el codo dobla hasta {doblado['flexion']:.0f}); de un cuadro al siguiente el brazo gira sobre sí mismo "
                  f"hasta {brazos_lab3d.mayor_giro(codos):.0f}", flush=True)
        # la suela sobre el piso que se ve, medida con la malla de su calzado (ZAPATO_BAJO_EL_PISO y ZAPATO_EN_EL_AIRE, 105)
        pisa = pies_lab3d.suelas(act, p, vistos)
        mal = talla_lab3d.revisar_suelas(pisa)
        for regla, cuadro, lado, cuanto in mal:
            print(f"   ✗ {regla} {act.nombre} pie {lado} cuadro {cuadro}: la suela queda {cuanto * 1000:.0f} mm suyos "
                  f"{'bajo el' if regla == 'ZAPATO_BAJO_EL_PISO' else 'arriba del'} piso", flush=True)
        if pisa and not mal:
            hondo = max(0.0, max(z for _, _, z, _ in pisa))
            print(f"   ✓ {act.nombre} pisa con su suela: lo más que baja del piso, {hondo * 1000:.1f} mm suyos en {len(pisa)} lecturas", flush=True)
        # la media dentro del zapato, medida con las mallas ya dobladas (MEDIA_SOBRE_EL_ZAPATO)
        tapa = R.media_sobre_el_zapato(act, vistos)
        mal = talla_lab3d.revisar_media(tapa)
        if mal:
            print(f"   ✗ MEDIA_SOBRE_EL_ZAPATO {act.nombre} pie {mal[2]} cuadro {mal[1]}: la media tapa el cuero del zapato "
                  f"{mal[0] * 1000:.1f} mm suyos, en {mal[3]} puntos", flush=True)
        elif any(o.name.split(".")[0] == "medias" for o in act.mallas):
            print(f"   ✓ {act.nombre} lleva la media dentro del zapato: lo más que lo tapa, "
                  f"{max((x[2] for x in tapa), default=0.0) * 1000:.1f} mm suyos en {len(tapa)} lecturas", flush=True)
    poner_numero(plan)
    if bpy.data.objects.get("haz"):                       # la cámara va dentro del agua
        W.teñir(frames)
    F.aplicar_tomas(frames, True)
    if munecas:
        salida.mkdir(parents=True, exist_ok=True)
        (salida / "munecas.json").write_text(json.dumps(munecas), encoding="utf-8")
        if not any(m["reglas"] for m in munecas):
            peor = max(munecas, key=lambda m: max(m["flexion"], m["extension"]))
            print(f"   ✓ muñecas dentro de lo que una muñeca puede (la que más se dobla: {peor['actor']} {peor['mano']}, "
                  f"{max(peor['flexion'], peor['extension'])} grados)", flush=True)
    if medido:                                            # la mano toca el balón y no entra (MANO_TRASPASA en CALIDAD.md)
        salida.mkdir(parents=True, exist_ok=True)
        (salida / "agarre.json").write_text(json.dumps(medido), encoding="utf-8")
        for m in medido:
            if m["hondura"] > TOPE_MANO or not m["vertices_que_tocan"]:
                print(f"   ✗ MANO_TRASPASA {m}", flush=True)
            else:
                print(f"   ✓ la mano toca el balón sin entrar {m}", flush=True)


LEJOS_DEL_PUNO = 0.035                  # lo que el puño del actor puede quedar de donde se calculó, en tamaños del personaje
MANO_AL_CUELLO = 1.25                   # lo más que la muñeca de la mano libre queda del cuello de la raqueta que sostiene, en manos
                                        # suyas (de la muñeca a los nudillos): la palma va a 0.86 y los dedos lo rodean


def sostiene_el_cuello(act, p, cuadros: list) -> None:
    """En espera, la mano libre de quien juega sostiene el cuello de la raqueta (lista del 28 dic, 241). Se mide con el actor y
    la raqueta como quedaron: de su muñeca al cuello, en manos suyas, y de qué lado de la mano queda (el de la palma).
    MANO_LEJOS_DE_LA_RAQUETA."""
    en_espera = set(getattr(p, "en_el_cuello", ()))
    suyos = [f for f in cuadros if f in en_espera]
    q = bpy.data.objects.get(getattr(p, "raqueta", None) or "")
    if not suyos or q is None:
        return
    sc = bpy.context.scene
    nudillo = A._mano(act, "l").largo / manos_lab3d.PALMA * act.s      # de su muñeca a sus nudillos, en el mundo
    lejos, peor, de_palma = 0.0, suyos[0], 0
    for f in suyos:
        sc.frame_set(f)
        act._upd()
        cuello = q.matrix_world @ Vector((0, 0, N.CUELLO * N.LARGO * p.s))
        muneca = act.mundo("FK-Hand.L")
        _, _, dedos, palma = A.brazo_y_mano(act, "l")
        centro = muneca + Vector(dedos).normalized() * (manos_lab3d.PALMA * nudillo)
        de_palma += (cuello - centro).dot(Vector(palma).normalized()) > -0.25 * nudillo
        dist = (cuello - muneca).length / nudillo
        if dist > lejos:
            lejos, peor = dist, f
    if lejos > MANO_AL_CUELLO:
        print(f"   ✗ MANO_LEJOS_DE_LA_RAQUETA {act.nombre} cuadro {peor}: la muñeca a {lejos:.2f} manos del cuello de la raqueta", flush=True)
    else:
        print(f"   ✓ {act.nombre} sostiene el cuello de la raqueta con la otra mano en {len(suyos)} cuadros (la muñeca, a {lejos:.2f} manos lo más; "
              f"el cuello del lado de la palma en {de_palma})", flush=True)


def se_lo_lleva(ag: dict, movido: dict, act, p) -> None:
    """Lo que el actor lleva en la mano (la raqueta) se va a donde quedó su puño: `movido` = {cuadro: centro} (ver
    `actuacion_lab3d.agarrar`). La jugada ya lo había puesto ahí con las medidas de quien lo actúa (`CUERPO`), así que se
    mueve apenas; si se va lejos, esas medidas ya no son las del actor y lo que dependa de la raqueta (la pelota que llega
    a sus cuerdas) no va a coincidir: PUNO_FUERA_DE_SU_LUGAR."""
    if not movido:
        return
    o = bpy.data.objects.get(ag.get("lleva") or "")
    lejos = max((c - ag["ruta"][f][0]).length for f, c in movido.items()) / p.s
    for f, c in sorted(movido.items()):
        ag["ruta"][f] = (c, ag["ruta"][f][1])
        if o is not None:
            o.location = c
            o.keyframe_insert("location", frame=f)
    if lejos > LEJOS_DEL_PUNO:
        print(f"   ✗ PUNO_FUERA_DE_SU_LUGAR {act.nombre}: {lejos:.3f} tamaños del personaje de donde se calculó", flush=True)
    else:
        print(f"   ✓ {act.nombre} lleva lo suyo en el puño (a {lejos:.3f} de donde se calculó)", flush=True)


def sin_barrido_doble(act) -> None:
    """El barrido de movimiento del actor va solo por lo que se mueve su cuerpo entero. Con el barrido de deformación (el de
    cada malla al doblarse), Cycles sacaba la cara en dos copias con una costura a media nariz: el arranque del festejo de
    tenis se veía con dos pares de ojos (lista del 28 dic, 247; reproducido en 6 cuadros seguidos y comprobado que sin él
    el barrido sale continuo)."""
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.find_armature() is act.rig:
            o.cycles.use_deform_motion = False


TOPE_MANO = 0.06                        # lo que puede hundirse la yema en el balón, en partes de su radio
TOPE_BARBILLA = 0.05                    # de los nudillos a la barbilla al pensar, en metros del actor


def antes_de_revisar(frames: int) -> None:
    F.aplicar_tomas(frames, False)


def camaras(cam, r: dict, frames: int) -> None:
    """Los cortes de la escena, si trae `tomas`; si es una escena de quien habla o enseña algo, la cámara del laboratorio
    (`dirigir`); y el telón corrido para que ninguna lámpara quede detrás de la marca."""
    DIRIGIDA[0] = False
    if not r.get("tomas") and r.get("cerca") and r.get("toma") == 4 and E.VERTICAL and not r.get("travelling") \
            and not bpy.data.objects.get("mundo"):
        r["tomas"] = dirigir(r, frames)
        DIRIGIDA[0] = bool(r["tomas"])
    if r.get("tomas"):
        F.camara(cam, r["tomas"])
    _camara_sin_freno(cam)
    F.coser_balones()
    N.fieltro(E.TEX)
    if P.ROPA != "natacion":                     # los nadadores (gorra, goggles, sin tenis) solo están hechos con Rain
        X.repartir(P.PERSONAJES, FICHAS)
    tomas = [t[:2] for t in r.get("tomas") or [(1, frames)]]
    lugar_para_subtitulos(cam, frames, tomas)
    quitar_lo_que_no_cabe(frames)
    despejar_marca(frames, tomas)
    _sombras_de_contacto(frames)


def _lo_que_se_ve(f: int) -> tuple:
    """(dónde empieza lo primero que la escena enseña, [(dónde acaba cada cosa, hasta dónde puede llegar)], si el cuadro corta a
    alguien) en el cuadro `f`, de 0 a 1 desde arriba. Cuentan quien actúa (no quien pasa al fondo), lo que lleva en la mano, lo
    que la escena enseña, el número y su palabra."""
    sc = bpy.context.scene
    sc.frame_set(f)
    bpy.context.view_layer.update()
    alto, bajos, medio = 1.0, [], False
    for p in P.PERSONAJES:
        if _oculto(p) or getattr(p, "de_fondo", False):
            continue
        x, y = _ver(p.cabeza.matrix_world @ Vector((0, 0, 0.3 * p.s)) + _sube_cabeza(p))
        if not (-0.05 <= x <= 1.05 and -0.3 <= y <= 1.0):
            continue                                        # fuera de esta toma
        pies = max(_ver((p.pie(lado).x, p.pie(lado).y, p.base.z))[1] for lado in "lr")
        alto = min(alto, y)
        bajos.append((pies, ZONAS["pie"][3]))
        medio = medio or pies > 1.0
    for o in bpy.data.objects:
        if o.hide_render or not (o.get("a_cuadro") or o.get("texto") or _en_la_mano(o, f)):
            continue
        vistas = [(x, y) for x, y in map(_ver, _esquinas(o)) if 0 <= x <= 1 and y <= 1.0]
        if vistas:
            alto = min(alto, max(0.0, min(y for _, y in vistas)))
            zona = "texto" if o.get("texto") else o.get("a_cuadro") if o.get("a_cuadro") in ZONAS else "objeto" if o.get("a_cuadro") else "mano"
            bajos.append((max(y for _, y in vistas), ZONAS[zona][3]))
    if ETIQUETA.get("pos") is not None:
        mitad = Vector((0, 0, ALTO_PALABRA / 2))
        alto = min(alto, _ver(_sitio_palabra() + mitad)[1])
        bajos.append((_ver(_sitio_palabra() - mitad)[1], ZONAS["texto"][3]))
    return alto, bajos, medio


ALEJADO: list = []                      # (desde, hasta, k) de cada toma: cuánto se abrió el lente para dejarles lugar


def _alejado(f: int) -> float:
    return next((k for f0, f1, k in ALEJADO if f0 <= f <= f1), 1.0)


def lugar_para_subtitulos(cam, frames: int, tomas: list) -> None:
    """Deja libre la franja de arriba, donde van los subtítulos que siguen la voz (`lab3d.hueco`). La cámara se queda donde
    está: se abre el lente y se corre el cuadro, así que lo que tapa a qué, las líneas y las miradas siguen igual."""
    if not E.VERTICAL:
        return
    sc, ajustes = bpy.context.scene, []
    for f0, f1 in tomas:
        vistos = [_lo_que_se_ve(f) for f in _muestras(f0, f1)]
        altos = sorted(a for a, _, _ in vistos)
        alto = altos[len(altos) // 7]                        # de paso (un salto, un brazo en alto) sí puede asomarse
        bajos = [b for _, bs, _ in vistos for b in bs]
        if os.getenv("ENTY_LAB_TECHO"):
            print("   arriba en la toma:", [round(a, 3) for a, _, _ in vistos], flush=True)
        ajustes.append((f0, f1, *lab3d.hueco(alto, bajos, 2 * sum(m for _, _, m in vistos) > len(vistos))))
    ALEJADO[:] = [(f0, f1, k) for f0, f1, k, _ in ajustes]
    if all(k == 1.0 and baja == 0.0 for _, _, k, baja in ajustes):
        sc.frame_set(1)
        return
    grada = next((o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and any(m and m.name == "gradas" for m in o.data.materials)), None)
    N._cielo(_telon() or grada)                              # el cuadro bajó: que arriba siga habiendo cielo (123, 2 ene)
    lentes = {}
    for f0, f1, k, baja in ajustes:
        for f in {f0, f1}:
            sc.frame_set(f)
            lentes[f] = (cam.data.lens * k, baja)
    for f, (lente, baja) in sorted(lentes.items()):
        cam.data.lens, cam.data.shift_y = lente, baja
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.keyframe_insert("shift_y", frame=f)
    for c in E.curvas(cam.data):
        for q in c.keyframe_points:
            q.interpolation = "LINEAR"
    sc.frame_set(1)
    if os.getenv("ENTY_LAB_TECHO"):
        print("   lugar para subtítulos:", [(f0, f1, round(k, 3), round(b, 3)) for f0, f1, k, b in ajustes], flush=True)


def _camara_sin_freno(cam) -> None:
    """La cámara va al mismo paso de principio a fin de cada toma. Con arranque y freno suaves se detenía de 3 a 8 cuadros
    antes de cada corte y el video se sentía en pausas (lista del 28 dic, 249)."""
    for o in (cam, bpy.data.objects.get("mira"), bpy.data.objects.get("foco")):
        for c in (E.curvas(o) if o is not None and o.animation_data else ()):
            for k in c.keyframe_points:
                k.interpolation = "LINEAR"


# ---------------------------------------------------------------- la cámara del laboratorio

BLOQUE = [0]                            # y en qué lugar seguido va (lab3d.elenco): en el mismo, la cámara no cambia de lado
IDX = [0]                               # qué escena del Short es: de una a otra cambian el ángulo, la altura y el movimiento
SLUG = [""]
DIRIGIDA = [False]                      # si a esta escena la encuadró `dirigir` (a esas se les miden las reglas de encuadre)
PLANO = ["entero"]
CORTE = (0.60, 0.84)                    # por dónde puede cortar el cuadro a una persona, en partes de su tamaño: a medio
#                                         muslo (la rodilla queda en 0.50 y la cadera en 0.94). Si no, se le ven los pies
AIRE_PIES = 0.03                        # el piso que se ve debajo de los pies, en partes del alto del cuadro
ZONAS = {                               # hasta dónde llega cada cosa en el cuadro (izquierda, arriba, derecha, abajo; de 0 a 1)
    "texto": (0.06, 0.125, 0.94, 0.775),        # arriba, sin tocar la marca; abajo, lejos de los botones de YouTube
    "cara": (0.07, 0.10, 0.93, 0.80),
    "objeto": (0.06, 0.10, 0.885, 0.82),        # a la derecha van los botones de Shorts y abajo el título (187 y 188)
    "mano": (0.035, 0.07, 0.965, 0.955),
    "pie": (0.04, 0.07, 0.96, 1.0 - AIRE_PIES - 0.012),
    "marco": (0.03, 0.06, 0.97, 0.985),
    "corte": (-1.0, -1.0, 2.0, 1.0),            # el punto del muslo por donde pasa la orilla de abajo
}
# cómo se mueve la cámara: (nombre, lente, de dónde sale, a dónde llega); cada punta es (giro alrededor de quien habla, en
# radianes y con 0 de frente; altura del tiro, positiva desde arriba; qué tanto más lejos que lo justo). Seis distintas: en
# las diez escenas de muestra era siempre la misma órbita lenta que se aleja (lista del 28 dic: L2, 180, 181 y 183)
MOVIMIENTOS = (
    ("se acerca", 34, (-0.12, 0.07, 1.15), (0.06, 0.05, 1.0)),
    ("pasa de lado", 30, (-0.36, 0.06, 1.04), (0.14, 0.04, 1.0)),
    ("sube", 28, (0.22, -0.04, 1.03), (0.10, 0.17, 1.0)),
    ("desde abajo", 26, (0.20, -0.12, 1.0), (-0.08, -0.08, 1.06)),
    ("se aleja", 32, (0.08, 0.10, 1.0), (-0.14, 0.15, 1.14)),
    ("baja de lado", 36, (0.34, 0.20, 1.05), (-0.10, 0.06, 1.0)),
    ("desde arriba", 32, (0.18, 0.34, 1.05), (-0.06, 0.29, 1.0)),
    ("a ras del piso", 24, (-0.22, -0.2, 1.0), (0.06, -0.17, 1.05)),
    ("grúa alta", 30, (-0.3, 0.28, 1.0), (0.12, 0.37, 1.06)),
)
# líneas largas del lugar: [(punta, punta, nombre, clase)]. Las de clase «cruza» (la banda de la red, el remate del muro, el
# travesaño) no deben pasar por una persona a la altura de su cara, de su cintura ni de sus rodillas (en partes de su
# tamaño): la partían justo en las coyunturas o parecían salirle de la cabeza (lista del 28 dic: 233, 242, L55). Las de
# clase «eje» (la raya del centro, la correa de la red, un poste) no deben quedar detrás del cuerpo a lo largo: se leían
# como otra pierna o como una raya entre las piernas (236 y L39).
LINEAS: list = []
COYUNTURAS = ((0.92, 1.02, "la cintura"), (0.46, 0.56, "las rodillas"))        # la cabeza se mide en cada quien (`_cabeza`)
HOMBROS = 0.06                       # con la cabeza se mide un poco del cuello, debajo de la barbilla (en tamaños del personaje)
# Lo que no es una línea registrada (lo pintado en el telón y en el piso, la orilla de la cancha, un muro, un tablero) se
# mide viendo: desde la cámara y pasando por la cabeza de cada quien, del cuello a la coronilla, se mira qué hay detrás, y
# si de una muestra a otra cambia de claro a oscuro, ahí pasa una línea. El techo blanco quedaba detrás de las caras, el
# remate de la tribuna pasaba por la boca y la raya de saque, por la frente (lista del 28 dic: 254, L19 y L59). Registrar
# a mano el techo y los balcones no alcanzaba: faltaban la tribuna del tenis, las rayas del piso y la barda.
SALTO_FONDO = 30.0                   # de 0 a 255: el cambio de tono que ya se ve como una línea detrás de la cabeza
MEDIA_CABEZA = 0.24                  # del centro de la cara al cuello y a la coronilla, en tamaños del personaje
AIRE_CORONILLA = 0.08                # y un poco de aire encima: una orilla que roza el pelo se lee como sombrero
MUESTRAS_CABEZA = 64                 # miradas por cabeza; sobre el piso, las que hagan falta para no saltarse una raya
TOPE = 2.1                           # hasta dónde se mide a una persona (la coronilla más alta queda en 2.05)
EJE_TAPADO = 0.2                     # cuánto del alto del cuerpo puede llevar detrás una línea que se aleja


def _a_cuadro(pos: Vector, mira: Vector, lente: float, q: Vector) -> tuple:
    """Dónde cae el punto `q` en el cuadro de una cámara puesta en `pos` que mira a `mira` (de 0 a 1, desde arriba a la
    izquierda) y a qué distancia queda."""
    adelante = (mira - pos).normalized()
    derecha = adelante.cross(Vector((0, 0, 1))).normalized()
    arriba = derecha.cross(adelante)
    v = q - pos
    hondo = max(1e-6, v.dot(adelante))
    return 0.5 + v.dot(derecha) / hondo / (2 * 18.0 / lente * 9 / 16), 0.5 - v.dot(arriba) / hondo / (2 * 18.0 / lente), hondo


def _lineas_malas(pos: Vector, mira: Vector, lente: float) -> list:
    """[(persona, línea, dónde)] de las líneas del lugar que, vistas desde esa cámara, cruzan a alguien justo a la altura de
    una coyuntura («la cabeza», «la cintura», «las rodillas») o se alejan por detrás de su cuerpo («el eje»)."""
    out = []
    derecha = (mira - pos).cross(Vector((0, 0, 1))).normalized()
    for p in P.PERSONAJES:
        if _oculto(p) or getattr(p, "de_fondo", False):
            continue
        raiz = p.raiz.matrix_world.translation
        pie = Vector((raiz.x, raiz.y, p.base.z))
        px, y_pie, hondo = _a_cuadro(pos, mira, lente, pie)
        y_tope = _a_cuadro(pos, mira, lente, pie + Vector((0, 0, TOPE * p.s)))[1]
        barbilla, coronilla = _cabeza(p)
        ancho = abs(_a_cuadro(pos, mira, lente, pie + derecha * 0.17 * p.s)[0] - px)
        if not 0 <= px <= 1 or y_pie <= y_tope:
            continue
        if _salto_detras(pos, p) >= SALTO_FONDO:
            out.append((p.raiz.name, "una línea del fondo", "la cabeza"))
        for a, b, nombre, clase in LINEAS:
            pts = [_a_cuadro(pos, mira, lente, a.lerp(b, k / 60)) for k in range(61)]
            if clase == "eje":
                en_columna = [q for q in pts if y_tope <= q[1] <= y_pie and abs(q[0] - px) < ancho]
                detras = [q[1] for q in en_columna if q[2] > hondo]
                if detras and max(detras) - min(detras) >= EJE_TAPADO * (y_pie - y_tope):
                    out.append((p.raiz.name, nombre, "el eje"))
                continue
            # dónde cruza la línea la columna de la persona: entre las dos muestras que la dejan en medio (las líneas de la
            # tribuna miden 176 unidades y una muestra cada 3 se saltaba el cuerpo, de menos de una de ancho)
            cruce = next((q0[1] + (q1[1] - q0[1]) * (px - q0[0]) / (q1[0] - q0[0]) for q0, q1 in zip(pts, pts[1:])
                          if (q0[0] - px) * (q1[0] - px) <= 0 and q0[0] != q1[0]), None)
            if cruce is None or not y_tope <= cruce <= y_pie:
                continue
            alto = TOPE * (y_pie - cruce) / (y_pie - y_tope)
            # la cabeza, a la medida de quien actúa, y las coyunturas
            out += [(p.raiz.name, nombre, parte) for z0, z1, parte in ((barbilla, coronilla, "la cabeza"),) + COYUNTURAS if z0 <= alto <= z1]
    return out


_DIBUJOS: dict = {}                   # el dibujo suavizado de cada plano pintado, por objeto
_TONOS: dict = {}                     # el tono de cada material liso


def _dibujo(o) -> tuple | None:
    """(arreglo gris, u0, u1, de (x, y) del plano a (u, v) del dibujo) si `o` es un plano pintado: una sola cara con una
    imagen (el telón, el piso, las tribunas de los lados). None si no lo es."""
    if o.name not in _DIBUJOS:
        _DIBUJOS[o.name] = None
        mat = next((m for m in o.data.materials if m and m.node_tree), None) if o.type == "MESH" and len(o.data.polygons) == 1 else None
        nodo = next((n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.filepath), None) if mat else None
        ruta = Path(bpy.path.abspath(nodo.image.filepath)) if nodo else None
        if ruta is not None and ruta.exists() and o.data.uv_layers.active:
            import numpy as np
            from PIL import Image
            Image.MAX_IMAGE_PIXELS = None
            gris, u0, u1 = sedes_lab3d.suave(Image.open(ruta), mat.name.startswith(("tribuna", "gradas")))
            esquinas = np.array([[*o.data.vertices[lazo.vertex_index].co[:2], 1.0] for lazo in o.data.loops])
            uv = np.array([o.data.uv_layers.active.data[k].uv[:] for k in range(len(o.data.loops))])
            a_uv = np.linalg.lstsq(esquinas, uv, rcond=None)[0]          # (x, y, 1) del plano → (u, v) del dibujo
            _DIBUJOS[o.name] = (gris, u0, u1, a_uv)
    return _DIBUJOS[o.name]


def _tono(o, donde: Vector) -> float | None:
    """El tono (0 a 255) de `o` en el punto `donde` (del mundo): el de su dibujo si es un plano pintado y, si no, el de su
    color. None cuando no tiene."""
    d = _dibujo(o)
    if d:
        gris, u0, u1, a_uv = d
        local = o.matrix_world.inverted() @ donde
        u, v = (local.x * a_uv[0][0] + local.y * a_uv[1][0] + a_uv[2][0], local.x * a_uv[0][1] + local.y * a_uv[1][1] + a_uv[2][1])
        alto, ancho = gris.shape
        col = min(ancho - 1, max(0, int((min(max(u, u0), u1) - u0) / (u1 - u0) * (ancho - 1))))
        return float(gris[min(alto - 1, max(0, int((1 - min(max(v, 0.0), 1.0)) * (alto - 1)))), col])
    mat = next((m for m in o.data.materials if m), None) if o.type == "MESH" else None
    if mat is None:
        return None
    if mat.name not in _TONOS:
        b = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
        c = b.inputs["Base Color"].default_value[:3] if b else mat.diffuse_color[:3]
        _TONOS[mat.name] = 255 * (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) ** (1 / 2.2)
    return _TONOS[mat.name]


def _se_ve_a_traves(o, gente: set) -> bool:
    """Lo que la mirada pasa de largo: lo que no se renderiza, la gente y lo que trae, los textos, las sombras de apoyo y lo
    calado (la malla de la red)."""
    return (o.hide_render or o.name in gente or bool(o.get("texto")) or bool(o.get("en_mano")) or o.name.startswith("sombra")
            or any(m.type == "WIREFRAME" for m in o.modifiers))


A_LOS_LADOS = (0.3, 0.6)             # a qué distancia del centro de la cabeza se mira si la línea sigue (partes de la talla)
SIGUE = 0.7                          # el salto que basta a los lados, contra el del centro (allá se ve más de lado)


def _bordes(tonos: list, paso: int, tope: float) -> list:
    """[(lugar, salto)] de los bordes de una columna de tonos: cada tramo seguido donde el tono cambia `tope` o más entre dos
    muestras separadas `paso` lugares, con el lugar de su mayor cambio (y medio paso más: el borde queda a la mitad) y ese
    cambio con su signo. Una muestra sin dato vale lo que la anterior, como en `sedes_lab3d.salto`."""
    llenos, antes = [], None
    for t in tonos:
        antes = t if t is not None else antes
        llenos.append(antes)
    out, tramo = [], []
    for i in range(len(llenos) - paso + 1):
        a, b = llenos[i], llenos[min(i + paso, len(llenos) - 1)]
        d = 0.0 if a is None or b is None or i + paso >= len(llenos) else b - a
        if abs(d) >= tope and (not tramo or (d > 0) == (tramo[-1][1] > 0)):
            tramo.append((i, d))
            continue
        if tramo:
            out.append(max(tramo, key=lambda x: abs(x[1])))
        tramo = [(i, d)] if abs(d) >= tope else []
    if tramo:
        out.append(max(tramo, key=lambda x: abs(x[1])))
    return [(i + paso / 2, d) for i, d in out]


def _es_linea(centro: tuple, lados: dict, cerca: float) -> bool:
    """¿El borde `centro` (lugar, salto) de la columna de la cabeza sigue derecho a los dos lados? `lados` trae los bordes de
    las columnas de -2, -1, 1 y 2 pasos a los lados, con el lugar contado igual que en la del centro. Una línea (el
    horizonte, la banda de una red, la orilla de una tribuna) asoma por los dos lados de la cabeza y en fila; el borde de
    una nube, una persona del público o una palmera, no: eso es dibujo del fondo, no una línea que cruce la cabeza."""
    k, d = centro
    for kl, dl in lados[-1]:
        for kr, dr in lados[1]:
            if (dl > 0) != (d > 0) or (dr > 0) != (d > 0) or abs((kl + kr) / 2 - k) > cerca:
                continue
            m = (kr - kl) / 2
            if all(any((dq > 0) == (d > 0) and abs(kq - (k + n * m)) <= 2 * cerca for kq, dq in lados[n]) for n in (-2, 2)):
                return True
    return False


def _salto_detras(pos: Vector, p) -> float:
    """Cuánto cambia de claro a oscuro, en una línea, lo que se ve detrás de la cabeza de `p` desde una cámara puesta en
    `pos`: se mira, del cuello a la coronilla, qué hay detrás (el dibujo del telón o del piso, o el color de lo que esté en
    medio) y, donde el tono salta, se mira a los dos lados de la cabeza si ese borde sigue derecho (`_es_linea`). Lo que no
    sigue (una nube, el público, los ladrillos de distinto tono) no cuenta: el control de la cola del 28 dic marcaba como
    línea las nubes de la playa y el público detrás de quien cobra el penal. Devuelve el mayor salto que sí es una línea."""
    sc, dg = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    gente = {o.name for q in P.PERSONAJES for o in (q.raiz, *q.raiz.children_recursive)}
    gente |= {o.name for q in P.PERSONAJES for o in (getattr(getattr(q, "actor", None), "mallas", None) or ())}
    centro = p.cabeza.matrix_world @ Vector((0, 0, 0.1 * p.s)) + _sube_cabeza(p)
    abajo, alto = -MEDIA_CABEZA * p.s, (2 * MEDIA_CABEZA + AIRE_CORONILLA) * p.s
    derecha = (centro - pos).cross(Vector((0, 0, 1)))
    derecha = derecha.normalized() if derecha.length > 1e-6 else Vector((1, 0, 0))

    def detras(k: float, lado: float = 0.0):
        """(tono, objeto, punto) de lo primero que se ve detrás de la cabeza a la altura `k` (0 = el cuello, 1 = el aire
        de encima de la coronilla), `lado` partes de la talla a su derecha."""
        q = centro + derecha * lado * p.s + Vector((0, 0, abajo + k * alto))
        rumbo = (q - pos).normalized()
        desde = q + rumbo * 0.45 * p.s                # ya detrás de su propia cabeza
        for _ in range(10):
            ok, donde, _n, _i, o, _m = sc.ray_cast(dg, desde, rumbo)
            if not ok:
                return None, None, None
            o = o.original or o
            if not _se_ve_a_traves(o, gente):
                return _tono(o, donde), o, donde
            desde = donde + rumbo * 0.02
        return None, None, None
    (_t0, o0, d0), (_t1, o1, d1) = detras(0.0), detras(1.0)
    n = MUESTRAS_CABEZA
    if o0 is not None and o0 is o1 and abs((o0.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized().z) > 0.9:
        n = int(min(320, max(n, (d1 - d0).length / 0.05)))           # sobre el piso la mirada se alarga: una raya mide 0.1
    paso = max(1, n // 12)
    bordes = _bordes([detras(k / (n - 1))[0] for k in range(n)], paso, SALTO_FONDO)
    if not bordes:
        return 0.0
    lados = {}
    for veces in (-2, -1, 1, 2):                      # la línea puede ir inclinada: a los lados se mira más arriba y más abajo
        lado = A_LOS_LADOS[abs(veces) - 1] * (1 if veces > 0 else -1)
        de_mas = int(abs(lado) * p.s / alto * (n - 1)) + 1
        lados[veces] = [(i - de_mas, d) for i, d in _bordes([detras(k / (n - 1), lado)[0] for k in range(-de_mas, n + de_mas)],
                                                           paso, SIGUE * SALTO_FONDO)]
    return max((abs(d) for k, d in bordes if _es_linea((k, d), lados, paso / 2 + 1)), default=0.0)


COLUMNAS_ORILLA = (0.1, 0.24, 0.38, 0.5, 0.62, 0.76, 0.9)        # por dónde se mira la orilla de abajo del cuadro
PASO_ORILLA = 0.03                   # hallada la raya en una columna, se le sigue a los lados de 0.03 en 0.03 del ancho
TRAMO_ORILLA = 0.12                  # el tramo de raya pegada a la orilla que ya se ve, en partes del ancho del cuadro
AL_ABRIR = "la orilla de abajo al abrir el Short"       # en el cuadro en que el Short se ve detenido no se perdona ni de paso
TRAMO_AL_ABRIR = 0.06                # y ahí la cámara es más exigente que el control: la marca del centro de la raya también cuenta


def _raya_en_la_orilla(pos: Vector, mira: Vector, lente: float, tramo: float | None = None) -> list:
    """[(«el cuadro», «una raya del piso», «la orilla de abajo del cuadro»)] si una raya pintada en el piso corre pegada a la orilla de
    abajo del cuadro: se ve una tira blanca a lo ancho, como un defecto del video, y no una raya de la cancha. Se mira el
    piso por la orilla y un poco más arriba, en varias columnas: si en la mayoría la orilla es más clara, o lo es de corrido
    en un tramo de `tramo` del ancho (`TRAMO_ORILLA` si no se dice), ahí va la raya."""
    sc, dg = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    gente = {o.name for q in P.PERSONAJES for o in (q.raiz, *q.raiz.children_recursive)}
    gente |= {o.name for q in P.PERSONAJES for o in (getattr(getattr(q, "actor", None), "mallas", None) or ())}
    adelante = (mira - pos).normalized()
    derecha = adelante.cross(Vector((0, 0, 1))).normalized()
    arriba = derecha.cross(adelante)

    def piso(x: float, y: float) -> float | None:
        """El tono del piso pintado que se ve por ese punto del cuadro; None si ahí no hay piso pintado."""
        rumbo = (adelante + derecha * (x - 0.5) * 2 * 18.0 / lente * 9 / 16 + arriba * (0.5 - y + sc.camera.data.shift_y) * 2 * 18.0 / lente).normalized()
        desde = pos + rumbo * 0.2
        for _ in range(10):
            ok, donde, _n, _i, o, _m = sc.ray_cast(dg, desde, rumbo)
            if not ok:
                return None
            o = o.original or o
            if not _se_ve_a_traves(o, gente):
                acostado = abs((o.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized().z) > 0.9
                return _tono(o, donde) if acostado and _dibujo(o) else None
            desde = donde + rumbo * 0.02
        return None

    def pegada(x: float) -> bool:
        orilla, encima = piso(x, 0.994), piso(x, 0.95)
        return orilla is not None and encima is not None and orilla - encima >= SALTO_FONDO
    hay = [x for x in COLUMNAS_ORILLA if pegada(x)]
    visto = 2 * len(hay) > len(COLUMNAS_ORILLA)
    # y basta un tramo, aunque no llegue a medio cuadro: la punta de la raya de fondo asomaba por una esquina el primer
    # segundo del Short (la pregunta del tenis, crítica de diseño del 28 dic) y, como solo tocaba dos columnas de siete, ni la
    # cámara ni el control la contaban. A la raya que se halla en una columna se le sigue a los lados; la que cruza la orilla
    # de frente no pasa de un paso o dos
    pasos = max(1, int(round((tramo or TRAMO_ORILLA) / PASO_ORILLA)))
    for x in () if visto else hay:
        largo = 0
        for lado in (-1, 1):
            k = 1
            while largo < pasos and 0.01 <= x + lado * k * PASO_ORILLA <= 0.99 and pegada(x + lado * k * PASO_ORILLA):
                largo, k = largo + 1, k + 1
        if largo >= pasos:
            visto = True
            break
    return [("el cuadro", "una raya del piso", "la orilla de abajo del cuadro")] if visto else []


def _oculto(p) -> bool:
    """¿No se ve en este cuadro? Ni el muñeco ni el actor que lo dobla (los cortes entre tomas esconden a quien no sale)."""
    suyas = [o for o in p.raiz.children_recursive if o.type == "MESH"]
    suyas += list(getattr(getattr(p, "actor", None), "mallas", None) or ())
    return bool(suyas) and all(o.hide_render for o in suyas)


def _esquinas(o) -> list:
    """Las esquinas de la caja de un objeto y de sus piezas, en el mundo (sin las sombras de apoyo que cuelgan de él)."""
    piezas = [q for q in (o, *o.children_recursive) if q.type in ("MESH", "CURVE", "FONT") and not q.name.startswith("sombra")]
    return [q.matrix_world @ Vector(c) for q in piezas for c in q.bound_box] or [o.matrix_world.translation.copy()]


CORTE_MEDIO = (CORTE[0] + CORTE[1]) / 2      # el plano medio corta a medio muslo


def _en_la_mano(o, f: int) -> bool:
    """¿Alguien lleva eso en la mano en el cuadro `f`? Lo que se lanza deja de contar cuando sale (`en_mano_hasta`): la cámara
    se queda con quien lanza. Contaba toda la escena, y para que cupiera el vuelo entero de la pelota la cámara se iba a 70
    pasos: la persona medía el 4% del alto del cuadro (control del 29 dic)."""
    return bool(o.get("en_mano")) and o.type == "MESH" and f <= o.get("en_mano_hasta", f)


def _a_la_vista(r: dict, frames: int, plano: str) -> list:
    """Lo que tiene que caber en el cuadro, medido en la escena ya armada y a lo largo de toda la toma: [(punto, zona)]. De
    cada persona, la cabeza, los hombros, los codos, las manos y los pies (de cuerpo entero) o el punto del muslo por donde
    corta el cuadro (plano medio); su raqueta y lo que lleva en la mano; lo que la escena enseña (`a_cuadro` dice en qué zona
    va: lo que está en el piso, «pie», no cuenta en el plano medio); los textos a su tamaño final y el renglón de la palabra;
    y lo que la escena pide ver (`puntos`, y `ver` con su zona). Los de fondo (`de_fondo`) no cuentan."""
    sc = bpy.context.scene
    medio = plano != "entero"
    pts = [(Vector(q), "marco") for q in r.get("puntos") or []] + [(Vector(q), zona) for q, zona in r.get("ver") or []]
    for f in _muestras(1, frames):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        for p in P.PERSONAJES:
            if _oculto(p) or getattr(p, "de_fondo", False):
                continue
            s, raiz = p.s, p.raiz.matrix_world.translation
            pts += [(p.cabeza.matrix_world @ Vector((x * s, 0, z * s)), "cara") for x, z in ((0, 0.3), (-0.15, 0.12), (0.15, 0.12))]
            pts.append((Vector((raiz.x, raiz.y, p.base.z + _cabeza(p)[1] * s)), "cara"))          # la coronilla de quien lo actúa
            for lado in "lr":
                pts += [(p.j[f"{parte}_{lado}"].matrix_world.translation.copy(), "marco") for parte in ("hombro", "codo")]
                pts.append((p.mano(lado), "mano"))
                if not medio:
                    pie = p.pie(lado)
                    pts.append((Vector((pie.x, pie.y, p.base.z)), "pie"))
            if medio:
                pts.append((Vector((raiz.x, raiz.y, p.base.z + CORTE_MEDIO * s)), "corte"))
            q = bpy.data.objects.get(getattr(p, "raqueta", "") or "")
            if q is not None and not q.hide_render:
                pts += [(c, "mano") for c in _esquinas(q)]
        for o in bpy.data.objects:
            zona = o.get("a_cuadro") or ("mano" if _en_la_mano(o, f) else None)
            if zona and not o.hide_render and not (medio and zona == "pie"):
                pts += [(c, zona if zona in ZONAS else "objeto") for c in _esquinas(o)]
    sc.frame_set(frames)
    bpy.context.view_layer.update()
    pts += [(q, "texto") for q in E._caja_textos()]
    if ETIQUETA.get("pos") is not None:
        c, m = _sitio_palabra(), ETIQUETA.get("medio", 1.0)
        pts += [(c + Vector((sx * m, 0, sz * ALTO_PALABRA / 2)), "texto") for sx in (-1, 1) for sz in (-1, 1)]
    sc.frame_set(1)
    return pts


def _encuadrar(pts: list, az: float, el: float, lente: float, lejos: float = 1.0, abajo: float = 0.65, centro: float = 0.5):
    """Dónde va la cámara para que cada punto quede dentro de su zona del cuadro, viendo desde el giro `az` (0 = de frente,
    en radianes) y la altura `el` (positiva desde arriba) con ese lente: lo más cerca que se puede, por `lejos`. Con el
    rumbo fijo, cada punto deja libre un tramo exacto de corrimiento a lo ancho y a lo alto, que crece con la distancia: se
    busca la menor distancia en que todos los tramos se tocan. `abajo` dice dónde queda lo de abajo dentro de su holgura
    (1 = pegado a su límite: el corte del plano medio) y `centro`, lo mismo a lo ancho. Regresa (cámara, a dónde mira)."""
    if not pts:
        return None
    hacia = Vector((-math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), -math.sin(el)))
    derecha = hacia.cross(Vector((0, 0, 1))).normalized()
    arriba = derecha.cross(hacia)
    tv = 18.0 / lente
    th = tv * 9 / 16
    c0 = sum((q for q, _ in pts), Vector()) / len(pts)
    suyos = [((q - c0).dot(derecha), (q - c0).dot(arriba), (q - c0).dot(hacia), ZONAS[zona]) for q, zona in pts]
    cerca = -min(z for _, _, z, _ in suyos) + 0.6

    def tramos(d: float):
        a0, a1, b0, b1 = -1e9, 1e9, -1e9, 1e9
        for x, y, z, (izq, alto, der, bajo) in suyos:
            w = z + d
            a0, a1 = max(a0, x - (der - 0.5) * 2 * th * w), min(a1, x - (izq - 0.5) * 2 * th * w)
            b0, b1 = max(b0, y - (0.5 - alto) * 2 * tv * w), min(b1, y - (0.5 - bajo) * 2 * tv * w)
        return a0, a1, b0, b1

    def cabe(d: float) -> bool:
        a0, a1, b0, b1 = tramos(d)
        return a0 <= a1 and b0 <= b1
    lo, hi = cerca, max(cerca * 2, 4.0)
    while not cabe(hi):
        hi *= 1.6
        if hi > 400:
            return None
    if cabe(lo):
        hi = lo
    for _ in range(40):
        if hi - lo < 1e-3:
            break
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if cabe(mid) else (mid, hi)
    if os.getenv("ENTY_LAB_CAMARA") == "2":           # qué aprieta el encuadre: lo que fija cada orilla a la distancia justa
        orillas = {}
        for (q, zona), (x, y, z, (izq, alto, der, bajo)) in zip(pts, suyos):
            w = z + hi
            for nombre, v, mayor in (("derecha", x - (der - 0.5) * 2 * th * w, True), ("izquierda", x - (izq - 0.5) * 2 * th * w, False),
                                     ("arriba", y - (0.5 - alto) * 2 * tv * w, True), ("abajo", y - (0.5 - bajo) * 2 * tv * w, False)):
                if nombre not in orillas or (v > orillas[nombre][0]) == mayor:
                    orillas[nombre] = (v, zona, [round(c, 1) for c in q])
        print(f"   encuadre a {hi:.1f}: " + "; ".join(f"{k}: {z} {q}" for k, (_, z, q) in orillas.items()), flush=True)
    d = hi + (lejos - 1) * (hi - cerca + 0.6)         # «más lejos» se cuenta desde lo más cercano, no desde el centro de todo
    a0, a1, b0, b1 = tramos(d)
    a, b = a0 + (1 - centro) * (a1 - a0), b0 + abajo * (b1 - b0)
    pos = c0 - hacia * d + derecha * a + arriba * b
    return pos, pos + hacia * d


TAPADO = 0.08                        # cuánto de lo que la escena enseña puede quedar detrás del número


def _tapados(pos: Vector, mira: Vector, lente: float) -> list:
    """[(«el número», qué, «tapado»)] si el número o su palabra quedan encima de lo que la escena enseña al fondo y no debe
    taparse (`sin_tapar`: la portería del plano que habla del gol), vistos desde esa cámara."""
    cosas = [o for o in bpy.data.objects if o.get("sin_tapar") and not o.hide_render]
    textos = E._caja_textos()
    if ETIQUETA.get("pos") is not None:
        c, m = _sitio_palabra(), ETIQUETA.get("medio", 1.0)
        textos += [c + Vector((sx * m, 0, sz * ALTO_PALABRA / 2)) for sx in (-1, 1) for sz in (-1, 1)]
    if not cosas or not textos:
        return []

    def caja(puntos):
        vistos = [_a_cuadro(pos, mira, lente, q) for q in puntos]
        return min(v[0] for v in vistos), min(v[1] for v in vistos), max(v[0] for v in vistos), max(v[1] for v in vistos)
    a, b = caja(textos), caja([q for o in cosas for q in _esquinas(o)])
    ancho, alto = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    area = (b[2] - b[0]) * (b[3] - b[1])
    return [("el número", "lo que la escena enseña", "tapado")] if ancho > 0 and alto > 0 and area > 0 and ancho * alto > TAPADO * area else []


def _cajas_de_textos(ver) -> dict:
    """Las cajas del número («NUMERO») y de su palabra («PALABRA») en el cuadro, de 0 a 1 desde arriba a la izquierda y a su
    tamaño final. `ver` es la cámara: lleva un punto del mundo a (x, y) del cuadro."""
    n = _numero_abajo()
    if not n:
        return {}
    x0, x1, z0, z1 = (g(E._caja(o)[k] for o in n[0]) for k, g in ((0, min), (1, max), (2, min), (3, max)))
    esq = [ver(Vector((x, n[2], z))) for x in (x0, x1) for z in (z0, z1)]
    cajas = {"NUMERO": (min(e[0] for e in esq), min(e[1] for e in esq), max(e[0] for e in esq), max(e[1] for e in esq))}
    if ETIQUETA.get("pos") is not None:
        p = _sitio_palabra()
        x, y = ver(p)[:2]
        alto = abs(ver(p + Vector((0, 0, ALTO_PALABRA / 2)))[1] - ver(p - Vector((0, 0, ALTO_PALABRA / 2)))[1])
        medio = min(0.47, 0.5 * max(cajas["NUMERO"][2] - cajas["NUMERO"][0], 6 * alto * 0.5 * 16 / 9))
        cajas["PALABRA"] = (x - medio, y - alto / 2, x + medio, y + alto / 2)
    return cajas


def _texto_en_la_cabeza(caja: tuple, p, ver, k: float = 1.0) -> tuple | None:
    """(«cara», qué parte de ella tapa) si la caja de un texto cae sobre la cara de `p`; («pegado», el aire que deja) si
    queda a menos de AIRE_CABEZA de su coronilla o le pisa el pelo; None si no estorba. La cabeza es la de quien lo actúa
    (`_sube_cabeza`) y la cuenta, la de `lab3d.texto_en_la_cabeza`. `k`, lo que se abrió el lente después de escoger la toma
    (`lugar_para_subtitulos`): todo el cuadro se encoge por igual, y el aire también."""
    centro = p.cabeza.matrix_world @ Vector((0, 0, 0.1 * p.s)) + _sube_cabeza(p)
    cx, cy = ver(centro)[:2]
    rad = abs(ver(centro + Vector((0, 0, 0.13 * p.s)))[1] - cy)
    return lab3d.texto_en_la_cabeza(caja, cx, cy, rad, AIRE_CABEZA * k)


TEXTO_EN_CABEZA = {"cara": "la cara", "pegado": "encima de la cabeza"}


def _mano_en_el_texto(caja: tuple, p, ver) -> int:
    """Cuántas manos de `p` tocan ese texto con la yema de los dedos (`lab3d.toca_el_texto`)."""
    tocan = 0
    for lado in "lr":
        codo, mano = (p.j[f"{n}_{lado}"].matrix_world.translation for n in ("codo", "mano"))
        tocan += lab3d.toca_el_texto(caja, tuple(ver(mano + (mano - codo).normalized() * 0.16 * p.s))[:2])
    return tocan


def _textos_malos(pos: Vector, mira: Vector, lente: float) -> list:
    """[(quién, «el número» o «la palabra», dónde)] si desde esa cámara un texto tapa una cara o queda pegado a una coronilla:
    la misma cuenta del control (`revisar_textos`), o si su mano lo toca (158, 30 dic). La palabra «MILÍMETROS» quedaba a 3.7 % del alto del cuadro de la
    cabeza de quien señala en una toma que el director daba por limpia."""
    def ver(q):
        return _a_cuadro(pos, mira, lente, Vector(q))
    out = []
    for nombre, caja in _cajas_de_textos(ver).items():
        for p in P.PERSONAJES:
            if _oculto(p) or getattr(p, "de_fondo", False):
                continue
            mal = _texto_en_la_cabeza(caja, p, ver)
            if mal:
                out.append((p.raiz.name, "el número" if nombre == "NUMERO" else "la palabra", TEXTO_EN_CABEZA[mal[0]]))
            if _mano_en_el_texto(caja, p, ver):
                out.append((p.raiz.name, "el número" if nombre == "NUMERO" else "la palabra", "la mano"))
    return out


def _cortes_malos(pos: Vector, mira: Vector, lente: float) -> list:
    """[(quién, «la orilla de abajo», «la pierna»)] si desde esa cámara el cuadro corta a alguien fuera de donde se puede: ni
    se le ven los pies con piso debajo ni el corte cae a medio muslo (`CORTE`). Las dos puntas de una toma pueden cortar
    bien y el camino entre ellas no: la que se aleja en plano medio pasaba por la rodilla a media toma."""
    out = []
    for p in P.PERSONAJES:
        if _oculto(p) or getattr(p, "de_fondo", False):
            continue
        s, raiz = p.s, p.raiz.matrix_world.translation
        if max(_a_cuadro(pos, mira, lente, Vector((p.pie(lado).x, p.pie(lado).y, p.base.z)))[1] for lado in "lr") <= 1 - AIRE_PIES:
            continue
        corte = next((k / 50 for k in range(0, 60) if _a_cuadro(pos, mira, lente, Vector((raiz.x, raiz.y, p.base.z + k / 50 * s)))[1] <= 1.0), 1.2)
        if corte < 0.92 and not CORTE[0] - 0.02 <= corte <= CORTE[1] + 0.02:
            out.append((p.raiz.name, "la orilla de abajo", "la pierna"))
    return out


def _adornos_cortados(ver, sueltos: bool = False) -> list:
    """[(qué, «la orilla del cuadro», «un adorno»)] por cada adorno del lugar (el tablero de herramientas, un frasco de la
    repisa) que la orilla del cuadro parte: sale entero o no sale. `ver` lleva un punto del mundo al cuadro (de 0 a 1). El
    último frasco de la repisa se veía a la mitad, y al mudar la repisa le pasó lo mismo al tablero (lista del 28 dic, 239).
    Con `sueltos` cuenta también lo que puede faltar en el lugar (`se_quita`: la silla del juez), que no obliga a cambiar
    de toma porque `quitar_lo_que_no_cabe` lo saca de la que lo parte."""
    out = []
    for o in bpy.data.objects:
        if o.hide_render or not (o.get("adorno") or sueltos and o.get("se_quita")):
            continue
        vistas = [ver(c)[:2] for c in _esquinas(o)]
        if any(_dentro(q) for q in vistas) and any(max(-x, x - 1, -y, y - 1) > 0.004 for x, y in vistas):
            out.append((o.name, "la orilla del cuadro", "un adorno"))
    return out


def quitar_lo_que_no_cabe(frames: int) -> None:
    """Lo que adorna el lugar y puede faltar (`se_quita`) no sale en la toma cuya orilla lo parte: entero o nada. Se mide
    con la cámara ya puesta, en los mismos cuadros que el control."""
    sc = bpy.context.scene
    for f in sorted({*range(1, frames + 1, 5), frames}):
        if not any(o.get("se_quita") and not o.hide_render for o in bpy.data.objects):
            break
        sc.frame_set(f)
        bpy.context.view_layer.update()
        for nombre, _orilla, _que in _adornos_cortados(_ver, True):
            o = bpy.data.objects[nombre]
            if o.get("se_quita"):
                o.hide_render = o.hide_viewport = True
                print(f"   la orilla del cuadro parte «{nombre}» en el cuadro {f}: no sale en esta toma", flush=True)
    sc.frame_set(1)


TALLA = 0.2                          # lo menos que mide en el cuadro quien habla, de la coronilla a los pies (partes del alto)
FUERA = {"sale": "lo que debe verse", "chico": "muy chico"}


def _se_pierde(pts: list, pos: Vector, mira: Vector, lente: float) -> list:
    """[(«el cuadro», «la orilla», «lo que debe verse»)] si desde esa cámara algo de lo que tiene que caber (`_a_la_vista`)
    queda fuera de su zona, y [(quién, «el cuadro», «muy chico»)] si quien habla mide menos de `TALLA`. La cámara se
    encuadra en las dos puntas de la toma, pero entre una y otra va en línea recta: con las puntas lejos (la portería
    completa y quien habla frente a ella, vistos de lado), a media toma la persona se salía por la orilla o quedaba del
    tamaño de un dedo, con el número cortado (control del 28 dic sobre toda la cola: ocho escenas ante la portería)."""
    out = []
    for q, zona in pts:
        x, y, _ = _a_cuadro(pos, mira, lente, q)
        izq, alto, der, bajo = ZONAS[zona]
        if max(izq - x, x - der, alto - y, y - bajo) > 0.02:
            out.append(("el cuadro", "la orilla", FUERA["sale"]))
            break
    p = next((p for p in P.PERSONAJES if not _oculto(p) and not getattr(p, "de_fondo", False)), None)
    if p is not None:
        raiz = p.raiz.matrix_world.translation
        arriba = _a_cuadro(pos, mira, lente, Vector((raiz.x, raiz.y, p.base.z + _cabeza(p)[1] * p.s)))[1]
        if _a_cuadro(pos, mira, lente, Vector((raiz.x, raiz.y, p.base.z)))[1] - arriba < TALLA:
            out.append((p.raiz.name, "el cuadro", FUERA["chico"]))
    return out


def _malas_en_la_toma(frames: int, p0: Vector, p1: Vector, m0: Vector, m1: Vector, lente: float, pts: list | None = None) -> list:
    """Las veces que, en cinco momentos de la toma, una línea del lugar pasa por una coyuntura o por el eje de alguien, el
    número tapa lo que la escena enseña al fondo, el cuadro corta a alguien por donde no se debe o un texto queda en la cara
    de alguien o pegado a su cabeza, la orilla del cuadro parte un adorno, o algo de lo que debe verse (`pts`) se sale del
    cuadro o quien habla queda muy chico."""
    sc, out, canto = bpy.context.scene, [], {}
    momentos = (0.0, 0.25, 0.5, 0.75, 1.0)
    altos = [min((_a_cuadro(p0.lerp(p1, k), m0.lerp(m1, k), lente, q)[1] for q, zona in pts or [] if zona in ("cara", "texto", "objeto", "mano")),
                 default=0.0) for k in momentos]
    out += [("lo que la escena enseña", "la orilla de arriba", "mucho cielo")] * lab3d.vacias(altos)      # (46, 190 y L8)
    for k in momentos:
        sc.frame_set(int(round(1 + k * (frames - 1))))
        bpy.context.view_layer.update()
        pos, mira = p0.lerp(p1, k), m0.lerp(m1, k)
        out += _se_pierde(pts or [], pos, mira, lente)
        out += _lineas_malas(pos, mira, lente) + _tapados(pos, mira, lente) + _cortes_malos(pos, mira, lente)
        out += _adornos_cortados(lambda q: _a_cuadro(pos, mira, lente, Vector(q)))
        if k == 0.0 and IDX[0] == 0:                 # el cuadro en que abre el Short: se ve detenido antes de correr
            out += [(q, x, AL_ABRIR) for q, x, _ in _raya_en_la_orilla(pos, mira, lente, TRAMO_AL_ABRIR)]
        else:
            out += _raya_en_la_orilla(pos, mira, lente)
        out += _textos_malos(pos, mira, lente) if k >= 0.2 else []       # los textos entran después: el control los mide desde ahí
        for q, _quien in _raquetas():
            canto[q.name] = canto.get(q.name, 0) + (_de_cara(q, pos) < CANTO)
        out += _pelota_en_la_cara(pos, mira, lente, sc.frame_current, 12, 12)       # un bote entero alrededor de ese momento
        if k == 0.0:
            # los textos, además, en el primer cuadro en que los mide el control y con la cámara de ese cuadro: entre ese
            # (el 20 % de la escena) y el cuarto de toma había un hueco, y en una toma que se aleja lo peor cae ahí (el
            # «1935» del green le dejaba a quien actúa 3.8 % de aire sobre la coronilla, y lo menos son 4; 30 dic)
            primero = lab3d.entran_los_textos(frames)
            sc.frame_set(primero)
            bpy.context.view_layer.update()
            q = (primero - 1) / max(1, frames - 1)
            out += _textos_malos(p0.lerp(p1, q), m0.lerp(m1, q), lente)
    # entre un momento y otro la cámara sigue en línea recta, y lo que no pide mover la escena (dónde corta el cuadro y si
    # algo se sale) se mide también ahí: una toma que bajaba de lado dejaba los pies en la orilla solo a media bajada
    for k in (i / 24 for i in range(1, 24) if i % 6):
        pos, mira = p0.lerp(p1, k), m0.lerp(m1, k)
        out += _cortes_malos(pos, mira, lente) + _se_pierde(pts or [], pos, mira, lente)
    # la raqueta de canto más de media toma (quien bota la pelota la lleva acostada: desde abajo era una raya y la pelota
    # botaba en el aire; control del 28 dic sobre toda la cola): la cámara busca desde dónde se le ven las cuerdas
    for nombre, veces in canto.items():
        out += [(nombre, "la raqueta", DE_CANTO)] * (veces if 2 * veces > len(momentos) else 0)
    # la que salió limpia se mira otra vez, ahora en todos los cuadros en que el control mide los textos: la cabeza de quien
    # actúa se mueve entre un cuarto de toma y el siguiente (140, escena 3: el «11» quedaba a 3.9 %, y lo menos son 4)
    if not out:
        for f in lab3d.cuadros_del_texto(frames):
            sc.frame_set(f)
            bpy.context.view_layer.update()
            q = (f - 1) / max(1, frames - 1)
            out += _textos_malos(p0.lerp(p1, q), m0.lerp(m1, q), lente)
    # y en los cuadros en que el control mide las líneas: entre un momento y otro, el canto del techo de Wimbledon cruzaba la
    # cabeza (170, escena 3, con muñecos)
    for f in lab3d.cuadros_de_las_lineas(frames) if not out else ():
        sc.frame_set(f)
        bpy.context.view_layer.update()
        q = (f - 1) / max(1, frames - 1)
        out += _lineas_malas(p0.lerp(p1, q), m0.lerp(m1, q), lente)
    return out


def dirigir(r: dict, frames: int) -> list:
    """La toma de una escena de quien habla o enseña algo: [(f0, f1, cámara al empezar y al acabar, mira al empezar y al
    acabar, lente)]. El movimiento cambia con la escena del Short (o lo pide ella con `movimiento`); el encuadre sale de
    medir la escena: de cuerpo entero, con piso debajo de los pies, o plano medio cortado a medio muslo (`plano`), nunca
    por el tobillo, la espinilla o la rodilla (L16, L38, L54, L58 y 186), con la raqueta, la portería o el bloque completos
    (L17, L22 y 255) y nada importante debajo de los botones de Shorts (L4, 187 y 188)."""
    nombres = [m[0] for m in MOVIMIENTOS]
    salto = sum(map(ord, SLUG[0])) % 6
    cual = nombres.index(r["movimiento"]) if r.get("movimiento") in nombres else (IDX[0] * 5 + salto) % 6
    lado = r.get("lado") or (1 if (BLOQUE[0] + salto) % 2 else -1)
    # el movimiento que le toca a la escena; si desde ahí una línea del lugar pasa por una coyuntura o por el eje de alguien,
    # el mismo movimiento un poco más arriba o más abajo o por el otro lado, y solo si ninguno queda limpio, el siguiente
    orden = [(cual, lado), (cual, -lado)] + [((cual + k) % len(MOVIMIENTOS), q) for k in range(1, len(MOVIMIENTOS)) for q in (lado, -lado)]
    mejor = None
    for plano in dict.fromkeys((r.get("plano", "entero"), "entero")):
        pts = _a_la_vista(r, frames, plano)
        if not pts:
            return []
        for i, q in orden:
            nombre, lente, a, b = MOVIMIENTOS[i]
            for alza in ALZAS:
                puntas = []
                for az, el, lejos in (a, b):
                    for sube in range(12):                       # la cámara nunca queda al ras del piso ni debajo de él
                        c = _encuadrar(pts, az * q, el + alza + 0.03 * sube, lente, lejos, 1.0 if plano != "entero" else lab3d.ASIENTO_ENTERO, r.get("centro", 0.5))
                        if c is None or c[0].z >= 0.55:
                            break
                    puntas.append(c)
                if not all(puntas):
                    continue
                (p0, m0), (p1, m1) = puntas
                lineas = _malas_en_la_toma(frames, p0, p1, m0, m1, lente, pts)
                if os.getenv("ENTY_LAB_CAMARA"):
                    print(f"   cámara, probando «{nombre}» por {'la derecha' if q > 0 else 'la izquierda'} {alza:+.2f}: "
                          f"{sorted({f'{x} por {y}' for _, x, y in lineas}) or 'limpia'}; de {[round(v, 1) for v in p0]} a "
                          f"{[round(v, 1) for v in p1]}", flush=True)
                # el corte por la pierna, el texto en la cabeza y la raya del piso en el cuadro en que abre el Short no se
                # perdonan ni de paso (duran varios cuadros, o es el cuadro que se ve detenido): cuentan como toda una toma sucia
                fijo = any(x == "la orilla de abajo" or y in (*TEXTO_EN_CABEZA.values(), *FUERA.values(), AL_ABRIR) for _, x, y in lineas)
                peso = len(lineas) + (len(MOVIMIENTOS) if fijo else 0)
                if mejor is None or peso < mejor[0]:
                    mejor = (peso, plano, [(1, frames, p0, p1, m0, m1, lente)], nombre)
                if not peso:
                    break
            if mejor and not mejor[0]:
                break
        # se queda con la primera toma limpia del todo. Si en plano medio no hay, se prueba de cuerpo entero; y solo cuando
        # ninguna de las dos lo está, con la que menos veces deje pasar una línea (antes bastaba que pasara una sola vez y se
        # dejaba de buscar: el cierre del Azteca salía con el balcón detrás de la cabeza habiendo una toma limpia más arriba)
        if mejor and not mejor[0]:
            break
    if not mejor:
        return []
    PLANO[0] = mejor[1]
    print(f"   cámara: {mejor[3]}, plano {mejor[1]}" + (f", {mejor[0]} veces una línea por una coyuntura" if mejor[0] > DE_PASO else ""), flush=True)
    return mejor[2]


DE_PASO = 1                          # en cuántos de los cinco momentos medidos puede cruzar una línea (la cámara va pasando)
# lo que se sube o se baja un movimiento para librar las líneas (en radianes de altura del tiro)
ALZAS = (0.0, 0.025, -0.025, 0.05, -0.05, 0.075, -0.075, 0.1, -0.1, 0.125, -0.125, 0.15, -0.15, -0.2, 0.2, -0.25, -0.3)
MARCA = (0.03, 0.05, 0.24, 0.115)       # dónde va la marca Enty Sports en el cuadro (de 0 a 1: izquierda, arriba, derecha, abajo)


def _lamparas(dx: float = 0.0) -> list:
    """Las cajas de los reflectores pintados en el telón (fondo_lab), en el mundo: (x0, x1, z0, z1)."""
    if not LAMPARAS[0]:
        return []
    techo = TECHO_LAB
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
        if i == 0 and plan.get("dorsal"):         # el dorsal del ciclista: un papel en la espalda, y de cabeza si de eso trata
            if getattr(p, "actor", None):
                R.dorsal_de_papel(E, p.actor, str(plan["dorsal"]), bool(plan.get("de_cabeza")))
            continue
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
AIRE_ARRIBA = 0.42                    # la de la palabra que va encima: la cámara ve el número desde abajo y sus letras, con borde, lo pisaban
ETIQUETA: dict = {}                   # dónde quedó el renglón: {"pos": Vector, "abajo": z}


def _sitio_palabra() -> Vector:
    """Dónde va el centro del renglón en el cuadro actual: si la cifra viaja con quien juega, la palabra va con ella (la de
    «AÑO» se quedaba en su sitio y acababa encima del 1980)."""
    guia = ETIQUETA.get("guia")
    return ETIQUETA["pos"] + (guia[0].location - guia[1] if guia else Vector((0, 0, 0)))


def _numero_abajo() -> tuple | None:
    """(objetos, x del centro, y, z de abajo, z de arriba) del número grande ya colocado, con su unidad si trae."""
    objs = [o for o in bpy.data.objects if o.get("texto") and o.name.split(".")[0] in ("numero", "unidad", "tablero")]
    if not objs:
        return None
    cajas = [E._caja(o) for o in objs]
    return (objs, (min(c[0] for c in cajas) + max(c[1] for c in cajas)) / 2, objs[0].location.y,
            min(c[2] for c in cajas), max(c[3] for c in cajas))


def _cabezas_bajo_el_numero(objs: list) -> list:
    """De cada quien parado bajo el número grande en algún momento de la escena, (la altura de la coronilla del muñeco, lo
    que la de quien lo actúa queda más arriba): lo que pide `lab3d.sube_el_numero`. La cabeza se mide como en la regla del
    texto pegado a la cabeza (`_texto_en_la_cabeza`); los de fondo no cuentan."""
    if not P.CON_ACTOR or P.ROPA == "natacion":      # los nadadores solo están hechos con Rain, que mide lo que el muñeco
        return []
    cajas = [E._caja(o) for o in objs]
    x0, x1 = min(c[0] for c in cajas), max(c[1] for c in cajas)
    sc, out = bpy.context.scene, []
    for f in _muestras(1, sc.frame_end):
        sc.frame_set(f)
        for p in P.PERSONAJES:
            if _oculto(p) or getattr(p, "de_fondo", False):
                continue
            centro = p.cabeza.matrix_world @ Vector((0, 0, 0.1 * p.s))
            if x0 - 0.15 * p.s < centro.x < x1 + 0.15 * p.s:
                out.append((centro.z + 1.75 * 0.13 * p.s, _sube_cabeza(p).z))
    sc.frame_set(1)
    return out


def _dorar(o) -> None:
    """Dorado de verdad: el amarillo de siempre salía beige con las luces del estadio. Mate: con brillo de metal, los cantos
    del número sacaban reflejos blancos iguales en cualquier escena (lista del 28 dic: 55 y 165); así toma la luz del lugar."""
    b = o.data.materials[0].node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (1.0, 0.4, 0.0, 1)
    b.inputs["Metallic"].default_value = 0.12
    b.inputs["Roughness"].default_value = 0.55
    for nombre in ("Specular IOR Level", "Specular"):          # se llama distinto en Blender 4 y en el 5
        if nombre in b.inputs:
            b.inputs[nombre].default_value = 0.22
            break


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
                m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = \
                    LUZ_TELON_DE_DIA * 2 ** -EXPOSICION_DE_DIA if DE_DIA[0] else 1.25
            elif m.name.startswith(("cancha", "pista")) and m.node_tree.nodes.get("Image Texture"):
                # la arcilla y el pasto, con grano, manchas y rayas gastadas (lista del 28 dic: 162 a 164)
                que = Z.clase(bpy.path.abspath(m.node_tree.nodes["Image Texture"].image.filepath))
                if m.name.startswith("pista"):           # la que corre bajo los que compiten: el grano va pegado a ella
                    que = Z.del_que_se_mueve(DEPORTE, que)
                _rebote_gris(m.node_tree, Z.vestir(m.node_tree, que, con=bpy.data.objects.get("mundo") if m.name.startswith("pista") else None)
                             if que else None)
            elif m.name.startswith("lab_cal"):
                Z.cal(m)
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
    cielo.inputs[0].default_value, cielo.inputs[1].default_value = (0.55, 0.74, 1.0, 1), lab3d.MEZCLA_DE_DIA["cielo"]
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.data.energy *= lab3d.MEZCLA_DE_DIA["lamparas"]
            o.data.color = (1.0, 0.97, 0.92)
    bpy.ops.object.light_add(type="SUN", location=(-6, -6, 12), rotation=(math.radians(lab3d.SOL[0]), math.radians(lab3d.SOL[1]), 0))
    sol = bpy.context.object.data
    sol.energy, sol.angle, sol.color = lab3d.MEZCLA_DE_DIA["sol"], math.radians(2), (1.0, 0.9, 0.74)
    # de día los colores salen como en las fichas. Con la curva de cine (AgX) y la exposición de las escenas de noche, el
    # rojo de Austria medía #D44A3B (coral) y la bandera alemana salía salmón, beige y gris; así la playera mide #C92928 y
    # la ficha pide #CF2032 (lista del 28 dic, 253; medido en el mismo cuadro guardado de las dos maneras)
    vista = bpy.context.scene.view_settings
    vista.view_transform, vista.look, vista.exposure = "Standard", "None", EXPOSICION_DE_DIA


EXPOSICION_DE_DIA = -0.9
LUZ_TELON_DE_DIA = 0.86              # cuánto de su color pintado enseña el telón de día: un poco menos que la gente de adelante


def _de_luz_propia(mat) -> None:
    """Un material con imagen que se ve con sus colores tal cual, sin que la luz de la escena lo lave ni le ponga brillo: las
    banderas del marcador (el negro salía gris y el rojo, salmón: lista del 28 dic, 253 y L50)."""
    nt = mat.node_tree
    bsdf, imagen = nt.nodes["Principled BSDF"], nt.nodes.get("Image Texture")
    if imagen is None:
        return
    for enlace in list(bsdf.inputs["Base Color"].links):
        nt.links.remove(enlace)
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    for nombre in ("Specular IOR Level", "Specular"):
        if nombre in bsdf.inputs:
            bsdf.inputs[nombre].default_value = 0.0
    nt.links.new(imagen.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2 ** -EXPOSICION_DE_DIA if DE_DIA[0] else 0.9


def _rebote_gris(nt, a_la_vista=None) -> None:
    """El pasto se ve verde, pero la luz que le rebota a la gente es casi gris: pintaba de verde las caras. `a_la_vista` es
    el color que ve la cámara si no es el del dibujo tal cual (el piso con su grano: suelo_lab3d.vestir)."""
    rayo, gris, mezcla = (nt.nodes.new(f"ShaderNode{n}") for n in ("LightPath", "HueSaturation", "Mix"))
    color = nt.nodes["Image Texture"].outputs["Color"]
    gris.inputs["Saturation"].default_value, gris.inputs["Value"].default_value = 0.15, 0.8
    mezcla.data_type = "RGBA"
    nt.links.new(color, gris.inputs["Color"])
    nt.links.new(rayo.outputs["Is Diffuse Ray"], mezcla.inputs["Factor"])
    nt.links.new(a_la_vista or color, mezcla.inputs[6])
    nt.links.new(gris.outputs["Color"], mezcla.inputs[7])
    nt.links.new(mezcla.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])


def _medidas(o) -> tuple:
    """Lo que mide una malla en el mundo, dónde tiene el centro y a qué altura empieza y acaba, en este cuadro."""
    esquinas = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo, hi = [min(e[k] for e in esquinas) for k in range(3)], [max(e[k] for e in esquinas) for k in range(3)]
    return tuple(hi[k] - lo[k] for k in range(3)), ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2), lo[2], hi[2]


def _translucido(o) -> bool:
    """Si la pieza deja ver lo que tiene detrás: algún material suyo con la opacidad por debajo de 1 o conectada, con
    transmisión, o armado a mano con un nodo transparente (la sombra pintada del aro)."""
    for m in o.data.materials:
        nt = m.node_tree if m else None
        if nt is None:
            continue
        if any(n.type == "BSDF_TRANSPARENT" for n in nt.nodes):
            return True
        b = nt.nodes.get("Principled BSDF")
        if b is None:
            continue
        paso = next((b.inputs[k] for k in ("Transmission Weight", "Transmission") if k in b.inputs), None)
        if b.inputs["Alpha"].is_linked or b.inputs["Alpha"].default_value < 0.999 \
                or (paso is not None and (paso.is_linked or paso.default_value > 0.001)):
            return True
    return False


def _reciben_contacto() -> list:
    """Lo que se oscurece junto a lo que lo toca: (pieza, material, clase de `suelo_lab3d.CONTACTO`). «piso» es lo que
    sostiene: lo grande y tendido (`Z.sostiene`) y los apoyos (`Z.APOYOS`: el pedestal, la mesa, la repisa); «en_mano», los
    balones y las pelotas (`Z.PELOTAS`), que se cargan y se tocan con los dedos. Se vean o no en este cuadro: un corte
    entre tomas enseña después lo que ahora está escondido."""
    bpy.context.view_layer.update()
    out = []
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        dx, dy, dz = _medidas(o)[0]
        for m in o.data.materials:
            if m is None or m.node_tree is None:
                continue
            if o.name.startswith(Z.PELOTAS):
                out.append((o, m, "en_mano"))
            elif m.name.startswith(Z.APOYOS) or Z.sostiene(m.name, o.name, dx, dy, dz):
                out.append((o, m, "piso"))
    return out


def _oscurecen_de_mas(reciben: list, cuadros: list) -> list:
    """Lo que le daría al piso una sombra de contacto que no es (`suelo_lab3d.oscurece_de_mas`): (pieza, por qué). Lo
    pintado sobre lo que sostiene y lo translúcido que le queda al alcance, si los rayos de sombra todavía lo ven. Se mira
    en varios cuadros: la onda de una gota espera bajo el piso y sube al charco cuando la gota cae."""
    sc = bpy.context.scene
    sostienen = list({o.name: o for o, _, que in reciben if que == "piso"}.values())
    piezas = [(o, _translucido(o)) for o in sc.objects if o.type == "MESH" and o.visible_shadow and o.data.materials]
    antes, out = sc.frame_current, {}
    for f in cuadros:
        sc.frame_set(f)
        for o, deja_ver in piezas:
            if o.name in out:
                continue
            (dx, dy, alto), (x, y), abajo, arriba = _medidas(o)
            if not deja_ver and alto > Z.PLANA:
                continue
            piso = pies_lab3d.piso_bajo([q for q in sostienen if q is not o], (x, y, arriba + 0.01), ocultos=True)
            por = Z.oscurece_de_mas(alto, min(dx, dy), None if piso is None else abajo - piso, deja_ver, o.visible_shadow)
            if por:
                out[o.name] = (o, por)
    sc.frame_set(antes)
    return list(out.values())


def _sombras_de_contacto(frames: int) -> None:
    """La sombra de contacto de la escena (lista del 28 dic: 157, 158 y 149; `suelo_lab3d.contacto`). Lo que sostiene y lo
    que se carga se oscurecen junto a lo que los toca, y lo pintado sobre el piso y lo translúcido dejan de darle sombra,
    que para el nodo sería la de algo macizo. Lo pintado es piso también: quien lo pisa le da su sombra. Va al final,
    cuando ya está todo lo de la escena y cada material tiene armado su color."""
    reciben = _reciben_contacto()
    for o, por in _oscurecen_de_mas(reciben, _muestras(1, frames)):
        o.visible_shadow = False
        if por == "plana":
            reciben += [(o, m, "piso") for m in o.data.materials if m is not None and m.node_tree is not None]
    for _, m, que in reciben:
        Z.contacto(m, que)


def reservar_etiqueta(plan: dict, r: dict) -> None:
    """Deja el hueco de la palabra debajo del número y le pide a la cámara que lo vea. En la jugada de siempre el número
    está pegado a los atletas: ahí sube lo que ocupa el renglón. La palabra se escribe en el montaje (ES y EN)."""
    ETIQUETA.clear()
    pelota_lab3d.a_las_manos(bpy.context.scene.frame_end, bpy.context.scene.render.fps)      # la jugada ya está armada (128)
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
        _sin_sombra_los_textos()
        return
    objs, x, y, abajo, arriba = n
    # el número, sobre la cabeza de quien actúa: cada escena lo pone a una altura fija medida con el muñeco, y a Snow, que
    # lleva la coronilla más arriba, le pisaba el pelo (el «1935» del green y el «1958» de Pelé, control de toda la cola con
    # las medidas de los actores, 30 dic). Sube con su tablero antes de que se pongan la palabra y la cámara
    palabra_abajo = bool(plan.get("palabra")) and not plan.get("palabra_arriba") and bool(r.get("cifra_lista"))
    sube = 0.0 if r.get("palabra_en") else lab3d.sube_el_numero(abajo - (ALTO_PALABRA + AIRE if palabra_abajo else 0.0),
                                                                _cabezas_bajo_el_numero(objs))
    if sube > 0.005:
        for o in objs:
            o.location.z += sube
        abajo, arriba = abajo + sube, arriba + sube
        if r.get("mira_z") is not None:
            r["mira_z"] += sube / 2
        print(f"   el número sube {sube:.2f}: quien actúa lleva la coronilla más arriba que el muñeco", flush=True)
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
    elif plan.get("palabra") and plan.get("palabra_arriba"):      # la palabra nombra al número: «MUNDIAL» arriba de «1982»
        ETIQUETA["pos"] = Vector((x, y, arriba + AIRE_ARRIBA + ALTO_PALABRA / 2))
        arriba += AIRE_ARRIBA + ALTO_PALABRA
    elif plan.get("palabra"):
        if not r.get("cifra_lista"):
            for o in objs:
                o.location.z += ALTO_PALABRA + AIRE
            abajo, arriba = abajo + ALTO_PALABRA + AIRE, arriba + ALTO_PALABRA + AIRE
        ETIQUETA["pos"] = Vector((x, y, abajo - AIRE - ALTO_PALABRA / 2))
    if ETIQUETA and plan.get("palabra"):       # medio ancho de la palabra más larga (ES o EN), para que la cámara la vea entera
        ETIQUETA["medio"] = 0.27 * ALTO_PALABRA * max(len(str(v)) for v in plan["palabra"].values()) + 0.12
    if ETIQUETA and r.get("cifra_viaja"):
        ETIQUETA["guia"] = (objs[0], objs[0].location.copy())
    # el número mira siempre a la cámara: de lado se desalineaba de su palabra (192). El marcador no: es un tablero con sus
    # banderas, y al girar cada pieza por su lado quedaba chueco y con los equipos al revés
    if r.get("cerca") and r.get("toma") == 4 and not bpy.data.objects.get("tablero"):
        for o in objs:
            if o.type == "MESH" and abs(o.rotation_euler.x - math.radians(90)) < 0.02:
                _de_frente(o)
    _sin_sombra_los_textos()
    # aire arriba del número: que no quede pegado a la orilla ni debajo de la marca de agua
    r["puntos"] = list(r.get("puntos") or []) + [(x, y, arriba + 0.45)]


def _sin_sombra_los_textos() -> None:
    """Los rótulos flotan en el aire y no son cosas de la cancha: no dejan sombra en el piso. La del número caía a un lado,
    lejos de él, como una mancha sin dueño, y la del marcador, detrás del rival (lista del 28 dic: L5, 53 y 222)."""
    for o in bpy.data.objects:
        if o.get("texto"):
            for q in (o, *o.children_recursive):
                q.visible_shadow = False


def _de_frente(o) -> None:
    """El texto gira sobre su eje para dar siempre la cara a la cámara."""
    cam = bpy.context.scene.camera
    if cam is None or any(c.type == "LOCKED_TRACK" for c in o.constraints):
        return
    c = o.constraints.new("LOCKED_TRACK")
    c.target, c.track_axis, c.lock_axis = cam, "TRACK_Z", "LOCK_Y"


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
    p = _sitio_palabra()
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
    destino.write_text(json.dumps({"palabra": plan["palabra"], **({"detalle": plan["detalle"]} if plan.get("detalle") else {}), "fps": fps, "entra": 0.4, "cuadros": cuadros}), encoding="utf-8")


def revisar_textos(frames: int) -> list[dict]:
    """Control del laboratorio: ni el número ni su palabra tapan una cara, y los dos quedan dentro del cuadro y arriba de
    la zona donde YouTube pone sus botones (80% de la altura)."""
    out = []
    if not _numero_abajo():
        return out
    sc = bpy.context.scene
    pegados: dict = {}
    for f in lab3d.cuadros_del_texto(frames):
        sc.frame_set(f)
        cajas = _cajas_de_textos(_ver)
        if "PALABRA" in cajas:                     # la palabra no pisa al número (en el 163 «AÑO» acababa encima del 1980)
            objs, cx, cy, z0, z1 = _numero_abajo()     # a media cifra, donde va la palabra: de lado, la caja entera mide de más
            alto, bajo, q = _ver((cx, cy, z1))[1], _ver((cx, cy, z0))[1], cajas["PALABRA"]
            pisa = min(bajo, q[3]) - max(alto, q[1])
            if pisa > PISA_NUMERO * (q[3] - q[1]):
                pegados.setdefault(("PALABRA_PISA_NUMERO", "palabra", "numero"), []).append((f, pisa / (q[3] - q[1])))
        for nombre, (a, b, c, d) in cajas.items():
            fuera = max(-b, d - 0.8, (-a if nombre == "NUMERO" else 0), (c - 1 if nombre == "NUMERO" else 0))
            if fuera > 0.005:
                out.append({"regla": f"{nombre}_FUERA", "cuadro": f, "a": nombre.lower(), "b": "", "hondura": round(fuera, 3)})
            for p in P.PERSONAJES:
                mal = _texto_en_la_cabeza((a, b, c, d), p, _ver, _alejado(f))
                if mal and mal[0] == "cara":
                    out.append({"regla": f"{nombre}_TAPA_CARA", "cuadro": f, "a": nombre.lower(), "b": p.raiz.name, "hondura": round(mal[1], 3)})
                elif DIRIGIDA[0] and not _oculto(p) and not getattr(p, "de_fondo", False):
                    # aire entre el texto y la coronilla: «MUNDIAL» quedaba a 3 % del alto de las cabezas y el marcador,
                    # pegado a la del alemán (L45 y L51); y la yema del dedo no toca el texto (L56 y 137)
                    if mal:
                        pegados.setdefault((f"{nombre}_PEGADO_A_LA_CABEZA", nombre.lower(), p.raiz.name), []).append((f, mal[1]))
                    for _ in range(_mano_en_el_texto((a, b, c, d), p, _ver)):
                        pegados.setdefault((f"MANO_TOCA_{nombre}", nombre.lower(), p.raiz.name), []).append((f, 0.0))
    for (regla, a, b), fs in pegados.items():
        if len(fs) >= 2:
            out.append({"regla": regla, "cuadro": fs[0][0], "a": a, "b": b, "hondura": round(min(h for _, h in fs), 3)})
    sc.frame_set(1)
    return out


PISA_NUMERO = 0.15                    # lo más que la palabra se encima con el número, en partes de su propio alto
AIRE_CABEZA = 0.04                    # lo menos que se separa un texto de la coronilla de alguien, en partes del alto del cuadro


DEPORTE = ""
FICHAS: dict = {}                     # las personas y uniformes reales de la escena (lab3d.fichas)


def _guante(p, lado: str) -> list:
    """Dónde se ve la mano en el cuadro, de la muñeca a la punta de los dedos."""
    codo, mano = (p.j[f"{n}_{lado}"].matrix_world.translation for n in ("codo", "mano"))
    punta = mano + (mano - codo).normalized() * 0.1 * p.s
    return [_ver(mano.lerp(punta, k / 3)) for k in range(4)]


def _hueco_arriba() -> bool:
    """¿Por la orilla de arriba del cuadro se ve el vacío? Desde la cámara se mira por las dos esquinas de arriba y por en
    medio: si detrás no hay nada que se renderice (ni el telón, ni su cielo, ni una pared), ahí asoma el fondo gris."""
    sc = bpy.context.scene
    cam, dg = sc.camera, bpy.context.evaluated_depsgraph_get()
    desde = cam.matrix_world.translation
    arriba = sorted(cam.data.view_frame(scene=sc), key=lambda v: v.y)[2:]             # las dos esquinas de arriba, en la cámara
    for k in (0.02, 0.5, 0.98):
        rumbo = (cam.matrix_world @ arriba[0].lerp(arriba[1], k) - desde).normalized()
        punto = desde + rumbo * 0.2
        for _ in range(12):
            ok, donde, _n, _i, o, _m = sc.ray_cast(dg, punto, rumbo)
            if not ok:
                return True
            if not (o.original or o).hide_render:
                break
            punto = donde + rumbo * 0.02
    return False


def _paso_de_rumbo(a, b):
    """Lo que cambió un rumbo (un vector de largo 1) de un cuadro al siguiente: los grados, hacia donde cambió."""
    if a is None or b is None:
        return None
    return tuple(math.degrees(a.angle(b)) * (b - a).normalized()) if (b - a).length > 1e-9 else (0.0, 0.0, 0.0)


def _paso_de_giro(a, b):
    """Lo que giró algo de un cuadro al siguiente (dos cuaterniones): los grados, alrededor de su eje, por la vuelta corta."""
    q = a.rotation_difference(b)
    if q.w < 0:
        q.negate()
    return tuple(math.degrees(x) for x in q.to_exponential_map())


def _paso_de_lugar(a, b, alto: float):
    """Lo que viajó un punto de un cuadro al siguiente, en centésimas del alto del muñeco."""
    return tuple(100 * (b - a) / alto)


def _lo_que_traia(serie: list, paso):
    """Lo que una serie traía al llegar al último cuadro de la escena (`manos_lab3d.traia`), con los dos cambios de antes
    del último: `paso(a, b)` da el cambio de una muestra a la siguiente con su rumbo. El último cambio solo tiene un
    cuadro de junto y esto le hace de vecino del otro lado (148, 30 dic)."""
    if len(serie) < 4:
        return None
    return manos_lab3d.traia(*(paso(a, b) for a, b in zip(serie[-4:-2], serie[-3:-1])))


def _lo_que_venia(serie: list, paso):
    """Lo mismo al abrir: lo que una serie venía haciendo antes del cuadro 1, sacado de los dos cambios que siguen al
    primero que se ve. Del cuadro 0 al 1 no hay medida: antes de abrir no hay pose (156, 30 dic)."""
    if len(serie) < 5:
        return None
    return manos_lab3d.traia(*(paso(*par) for par in (serie[3:5], serie[2:4])))


def revisar_escena(frames: int) -> list[dict]:
    """Lo que SM vio el 24 dic, medido: PORTERIA_CHICA (la real mide 1.36 veces a una persona), BALON_GRANDE, PERSONAJES_IGUALES,
    MARCA_ENCIMADA (una lámpara detrás de la marca), BRAZO_TAPA_CARA (de un compañero) y ESCENA_QUIETA (dos segundos sin que
    nadie mueva las manos ni la cabeza). MANO_TRASPASA se mide al renderizar, con la malla del actor (vestir_actores). Y de la
    lista del 28 dic, HUECO_EN_EL_CIELO: una toma desde abajo que ve más arriba de donde acaba el cielo pintado."""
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
    if (bpy.data.objects.get("tablero") or {}).get("texto"):      # el marcador, parado en el piso (125)
        sc.frame_set(max(1, frames // 2))
        bajan = [min((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in bpy.data.objects if o.name.startswith("tablero_poste")]
        if len(bajan) < 2 or max(bajan) > 0.02:
            anota("MARCADOR_EN_EL_AIRE", "tablero", hondo=max(bajan, default=9.9))
    if _telon() is not None and E.VERTICAL and sum(_tapa_marca(None, [f]) for f in _muestras(1, frames)) >= 3:    # de paso no cuenta
        anota("MARCA_ENCIMADA", "lampara", "marca")
    if _telon() is not None:                          # el público que se pintó en el telón de esta escena (publico_lab3d)
        for regla, medida in U.revisar(U.ULTIMO, FESTEJO[0]):
            anota(regla, "publico", hondo=medida)
    hay, pies = pies_lab3d.pisos(), {}                # los pies sobre el piso que se ve: ni una jugada que entierre un pie ni
    for f in _muestras(1, frames):                    # algo grande y plano que no sea el piso y se lo alce a quien lo actúa (105)
        sc.frame_set(f)
        for p in P.PERSONAJES:
            if not _oculto(p):
                for lado, hundido in pies_lab3d.pies_del_muneco(p, hay):
                    pies.setdefault(p.raiz.name, []).append((f, lado, hundido))
    for nombre, lecturas in pies.items():
        for regla, cuadro, lado, hundido in talla_lab3d.revisar_pies(lecturas):
            anota(regla, nombre, f"pie {lado}", hondo=hundido, f=cuadro)
    for p in P.PERSONAJES:                            # lo que cuelga de una mano del muñeco y nadie marcó se escondería con él
        for o in _cuelga_de_la_mano(p):               # cuando entre quien lo actúa (el bateador sin bate, 128)
            if not o.hide_render and o.get("utileria") != p.raiz.name.removesuffix("_raiz"):
                anota("UTILERIA_SIN_MARCA", p.raiz.name, o.name)
    for p in P.PERSONAJES:                            # las manos que pide la escena: cada gesto con su forma (manos_lab3d)
        pedidos = set(getattr(p, "dedos_actor", {}).values()) | {ag["dedos"] for ag in getattr(p, "agarres", []) if ag.get("dedos")}
        pedidos |= {g for _, _, manos in getattr(p, "gestos", []) for g in manos.values()}
        for gesto in sorted(pedidos | {"relajada", "balon"}):
            for regla, medida in manos_lab3d.revisar_gesto(gesto):      # MANO_SIN_FORMA, DEDOS_PARALELOS, PUNO_DE_BLOQUE…
                anota(regla, p.raiz.name, gesto, hondo=medida if isinstance(medida, float) else 0.0)
    for p in P.PERSONAJES:                            # lo que cada agarre le pide a la muñeca de quien lo lleva (manos_lab3d)
        for ag in list(getattr(p, "agarres", [])) + ([p.agarre] if getattr(p, "agarre", None) else []):
            for lado, (palma, dedos) in ag["manos"].items():
                u = Vector(palma).normalized()
                d = Vector(dedos)
                d = (d - u * d.dot(u)).normalized()
                serie = []
                # la mano que va a buscar algo (un balón, el manubrio) la pone al final quien actúa, con su hombro y sus brazos,
                # que miden distinto que los del muñeco: se mide lo que ese agarre le pide a él (con el muñeco, a sus medidas).
                # Lo que se lleva en la mano (la raqueta) copia los rumbos del brazo del muñeco: ahí se miden sus brazos
                suyo = ("polos" in ag or "codos" in ag) and "brazos" not in ag
                for f in sorted(f for f in ag["ruta"] if ("suelta" not in ag or f <= ag["suelta"][0])      # mientras lo lleva
                                and ag.get("pesos", {}).get(f, 1.0) >= 1.0):
                    sc.frame_set(f)
                    giro = ag["ruta"][f][1]
                    if suyo:
                        al_torso = p.torso.matrix_world.inverted()
                        visto = al_torso.to_3x3().normalized()
                        # el codo: el de toda la escena, o el de este cuadro (va en el mundo: aquí, visto desde su torso)
                        polo = tuple(visto @ Vector(ag["codos"][lado][f])) if "codos" in ag else ag["polos"][lado]
                        m = manos_lab3d.al_sostener(cuerpo(p), lado, tuple(al_torso @ ag["ruta"][f][0] / p.s),
                                                    [tuple(fila) for fila in visto @ giro], ag["r"] / p.s, (palma, dedos), polo)
                        serie.append((f, m["flexion"], m["desvio"], m["giro"]))
                        continue
                    hombro, codo, mano = (tuple(p.j[f"{k}_{lado}"].matrix_world.translation) for k in ("hombro", "codo", "mano"))
                    # contra el brazo con que se puso lo que lleva: el de quien actúa cuelga a plomo y más abierto que el
                    # del muñeco, y contra el antebrazo del muñeco su muñeca se leía de más (aviso falso en 119, 30 dic)
                    alto, ante = manos_lab3d.rumbos_del_brazo(ag.get("brazos", {}).get(lado), f, hombro, codo, mano)
                    pide = (alto, ante, tuple(giro @ d), tuple(-(giro @ u)))
                    serie.append((f, *manos_lab3d.doblez(*pide[1:], lado), manos_lab3d.giro(*pide, lado)))
                for regla, cuadro, grados in manos_lab3d.revisar_munecas(serie):      # MUNECA_DOBLADA, MUNECA_DESVIADA, ANTEBRAZO_TORCIDO…
                    anota(regla, p.raiz.name, f"mano {lado}", hondo=grados, f=cuadro)
    for p, lado, f, que in pelota_lab3d.sin_agarre(frames):       # una mano que toca una pelota sin que nada diga hacia dónde ve
        anota("PELOTA_SIN_PALMA", p.raiz.name, f"mano {lado}, {que}", f=f)      # su palma: quien lo actúa la pondría de canto
    for p in P.PERSONAJES:                            # el balón que alguien enseña con las dos manos va despegado de su pecho:
        ag = getattr(p, "agarre", None)               # junto a la camiseta, de frente se veía recargado en ella (148)
        if not (ag and ag.get("al_pecho")):
            continue
        lecturas = []
        for f in sorted(ag["ruta"])[::3]:
            sc.frame_set(f)
            lecturas.append((f, tuple(p.torso.matrix_world.inverted() @ ag["ruta"][f][0] / p.s), ag["r"] / p.s))
        pegado = manos_lab3d.pegado_al_pecho(lecturas)
        if pegado:
            anota("BALON_PEGADO_AL_PECHO", p.raiz.name, hondo=pegado[0], f=pegado[1])
    for p in P.PERSONAJES:                            # quien batea: ni el bate ni los puños junto a su cara (bateo_lab3d)
        if not getattr(p, "batea", None):
            continue
        _, fin, golpe, mira = p.batea
        al_bateador, peor = Matrix.Rotation(-mira, 3, "Z"), None
        for f in range(golpe, min(frames, fin) + 1):  # con la cámara de verdad de cada cuadro: desde dónde lo ve
            sc.frame_set(f)
            cabeza = p.cabeza.matrix_world @ Vector((0, 0, 0.1 * p.s)) + _sube_cabeza(p)
            ve = al_bateador @ (sc.camera.matrix_world.translation - cabeza).normalized()
            junto = B.junto_a_la_cara(cuerpo(p), B.pose((f - golpe) / fps), math.degrees(math.atan2(ve.x, -ve.y)),
                                      math.degrees(math.asin(max(-1.0, min(1.0, ve.z)))))
            for par, libre in B.LIBRE_DE_LA_CARA.items():
                if junto[par] < libre and (peor is None or libre - junto[par] > peor[0]):
                    peor = (libre - junto[par], par, f)
        if peor:
            anota("BATE_JUNTO_A_LA_CARA", p.raiz.name, peor[1], hondo=peor[0], f=peor[2])
    if bpy.data.objects.get("red_fondo") is not None and DEPORTE in ("futbol", "general"):       # la portería de futbol
        techo = bpy.data.objects.get("red_techo")
        zs = [(techo.matrix_world @ v.co).z for v in techo.data.vertices] if techo is not None else []
        if zs and max(zs) - min(zs) < F.CUELGA_MINIMO:
            anota("RED_DE_CUADRICULA", "red_techo", hondo=max(zs) - min(zs))
        if not any(o.name.startswith("base_red") for o in bpy.data.objects):
            anota("RED_SIN_BASE", "red_fondo")
        if not any(o.name.startswith("sombra_porteria") for o in bpy.data.objects):
            anota("PORTERIA_SIN_SOMBRA", "red_fondo")
    for m in bpy.data.materials:                      # la pista y la carretera, el suyo, pegado al piso que corre
        nodos = m.node_tree.nodes if m.node_tree and m.users and m.name.startswith("pista") and DEPORTE in ("atletismo", "ciclismo") else None
        if nodos and nodos.get("Image Texture") and not (nodos.get("grano_fino") and nodos.get("grano_pegado")):
            anota("PISO_LISO", m.name)
    for m in bpy.data.materials:                      # la arcilla y el pasto llevan su grano y su relieve (suelo_lab3d)
        nodos = m.node_tree.nodes if m.node_tree and m.users and m.name.startswith("cancha") else None
        imagen = nodos.get("Image Texture") if nodos else None
        if imagen is not None and imagen.image and Z.clase(bpy.path.abspath(imagen.image.filepath)) in Z.GRANO \
                and not (nodos.get("grano_fino") and nodos["Principled BSDF"].inputs["Normal"].is_linked):
            anota("PISO_LISO", m.name)
    reciben = _reciben_contacto()                     # la sombra de contacto (157, 158 y 149): la lleva lo que sostiene y lo
    for nombre in sorted({m.name for _, m, _ in reciben if not Z.lleva_contacto(m)}):    # que se carga, y lo pintado sobre el
        anota("SIN_SOMBRA_DE_CONTACTO", nombre)                                         # piso no le da una que no es
    for o, por in _oscurecen_de_mas(reciben, _muestras(1, frames)):
        anota("PIEZA_QUE_OSCURECE_EL_PISO", o.name, por)
    # el rumbo de cada brazo y de cada pierna y el giro del torso, cuadro por cuadro: ninguno cambia de golpe
    # (BRAZO_A_BRINCOS, PIERNA_A_BRINCOS y CUERPO_A_BRINCOS, 29 dic). Hay cambios que no salen en el video y no se
    # reportan: el del cuadro 0 (el de antes de abrir) al 1, el de un corte de cámara, que acomoda a quien sale en la toma
    # que sigue, y los de quien no se ve. Pero se miden igual y sirven de vecinos: lo que ya venía moviéndose al abrir la
    # escena o al cortar la cámara no es un brinco (el festejo de 113 y los ciclistas de 125)
    rumbos, tomas = {(p.raiz.name, cual, lado): [] for p in P.PERSONAJES for cual in ("brazo", "pierna") for lado in "lr"}, []
    giros, lugares = {p.raiz.name: [] for p in P.PERSONAJES}, {p.raiz.name: [] for p in P.PERSONAJES}
    vistos, cabezas = {p.raiz.name: [] for p in P.PERSONAJES}, {p.raiz.name: [] for p in P.PERSONAJES}
    for f in range(0, frames + 1):
        sc.frame_set(f)
        tomas.append((sc.camera.matrix_world.translation.copy(), sc.camera.matrix_world.to_3x3() @ Vector((0, 0, -1))))
        for p in P.PERSONAJES:
            vistos[p.raiz.name].append(not _oculto(p))
            giros[p.raiz.name].append(p.torso.matrix_world.to_quaternion())
            cabezas[p.raiz.name].append(p.cabeza.matrix_basis.to_quaternion())
            lugares[p.raiz.name].append(p.raiz.matrix_world.translation.copy())
            for lado in "lr":
                brazo = p.j[f"mano_{lado}"].matrix_world.translation - p.j[f"hombro_{lado}"].matrix_world.translation
                pierna = p.j[f"tobillo_{lado}"].matrix_world.translation - p.j[f"cadera_{lado}"].matrix_world.translation
                for cual, d in (("brazo", brazo), ("pierna", pierna)):
                    rumbos[p.raiz.name, cual, lado].append(None if d.length < 1e-6 else d.normalized())
    corte = [(b[0] - a[0]).length > 0.6 or a[1].angle(b[1]) > math.radians(8) for a, b in zip(tomas, tomas[1:])]
    mudos = {0} | {k for k, corta in enumerate(corte) if corta}
    ocultos = {quien: {k for k, (a, b) in enumerate(zip(serie, serie[1:])) if not (a and b)} for quien, serie in vistos.items()}
    for (quien, cual, lado), serie in rumbos.items():
        cambios = [0.0 if a is None or b is None else math.degrees(a.angle(b)) for a, b in zip(serie, serie[1:])]
        grados, k = manos_lab3d.escalones(cambios, callados=mudos | ocultos[quien], sigue=_lo_que_traia(serie, _paso_de_rumbo), venia=_lo_que_venia(serie, _paso_de_rumbo))
        if k is not None:
            anota(f"{cual.upper()}_A_BRINCOS", quien, f"{cual} {lado}", hondo=grados, f=k + 1)
    for parte, series in (("cuerpo", giros), ("cabeza", cabezas)):
        for quien, serie in series.items():           # el cuerpo entero (voltear, inclinarse o ladearse) y la cabeza sobre el torso, de un cuadro al siguiente
            cambios = [manos_lab3d.vuelta_corta(math.degrees(a.rotation_difference(b).angle)) for a, b in zip(serie, serie[1:])]
            grados, k = manos_lab3d.escalones(cambios, callados=mudos | ocultos[quien], sigue=_lo_que_traia(serie, _paso_de_giro), venia=_lo_que_venia(serie, _paso_de_giro))
            if k is not None:
                anota("CUERPO_A_BRINCOS", quien, parte, hondo=grados, f=k + 1)
    altos = {p.raiz.name: p.s for p in P.PERSONAJES}
    for quien, serie in lugares.items():              # ni cambia de sitio de golpe: lo que viaja la cadera en cada cuadro, en centésimas del alto del muñeco
        cambios = [100 * (b - a).length / altos[quien] for a, b in zip(serie, serie[1:])]
        de_lugar = lambda a, b: _paso_de_lugar(a, b, altos[quien])
        viaje, k = manos_lab3d.escalones(cambios, callados=mudos | ocultos[quien], sigue=_lo_que_traia(serie, de_lugar), venia=_lo_que_venia(serie, de_lugar))
        if k is not None:
            anota("CUERPO_A_BRINCOS", quien, "cadera", hondo=viaje, f=k + 1)
    paso, rastro, tapa, huecos = 5, {p.raiz.name: [] for p in P.PERSONAJES}, {}, []
    for f in range(1, frames + 1, paso):
        sc.frame_set(f)
        if _hueco_arriba():
            huecos.append(f)
        cam = sc.camera.matrix_world.translation
        visibles = [p for p in P.PERSONAJES if not next(o for o in p.torso.children if o.type == "MESH").hide_render]
        for p in P.PERSONAJES:
            if p not in visibles:
                rastro[p.raiz.name].append(None)
                continue
            cara = p.cabeza.matrix_world @ Vector((0, -0.12 * p.s, 0.1 * p.s)) + _sube_cabeza(p)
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
    if len(huecos) >= 2:                               # un cuadro suelto puede ser el corte entre dos tomas
        anota("HUECO_EN_EL_CIELO", "la orilla de arriba", "el vacío", len(huecos) * paso / frames, huecos[0])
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
    _revisar_peloteo(anota)
    _revisar_subtitulos(anota, frames)
    if DIRIGIDA[0]:
        _revisar_encuadre(anota, frames)
    else:
        _revisar_cabeza(anota, frames)
    sc.frame_set(1)
    return out


def _revisar_subtitulos(anota, frames: int) -> None:
    """SUBTITULO_TAPA: la cabeza, el número o lo que la escena enseña se mete en la franja de arriba, donde van los subtítulos
    que siguen la voz. De paso (un salto, una mano arriba) no cuenta: una quinta parte de la escena, sí."""
    if not E.VERTICAL:
        return
    cuadros = lab3d.cuadros_de_las_lineas(frames)
    mal = [(f, lab3d.HUECO_SUBTITULOS - alto) for f, alto in ((f, _lo_que_se_ve(f)[0]) for f in cuadros) if alto < lab3d.HUECO_SUBTITULOS - 0.02]
    if len(mal) >= max(2, 0.2 * len(cuadros)):
        anota("SUBTITULO_TAPA", "la franja de los subtítulos", hondo=max(h for _, h in mal), f=mal[0][0])


def _revisar_cabeza(anota, frames: int) -> None:
    """CABEZA_CORTADA también donde no encuadra `dirigir`: que ninguna cabeza esté completa en el cuadro no pasa de una quinta
    parte de la escena (en una carrera, los rivales sí entran y salen). Esas escenas no se medían y la del taller del 116
    salió con media cara fuera (2 ene)."""
    gente = [q for q in P.PERSONAJES if not _oculto(q) and not getattr(q, "de_fondo", False)]
    if not gente or bpy.context.scene.get("sin_cara"):      # la toma va a otra cosa: los discos de la corchera (133), los pies (143)
        return
    sc, mal, cuadros = bpy.context.scene, [], lab3d.cuadros_de_las_lineas(frames)
    for f in cuadros:
        sc.frame_set(f)
        bpy.context.view_layer.update()
        if not any(_dentro(_ver(p.cabeza.matrix_world @ Vector((0, 0, 0.3 * p.s)) + _sube_cabeza(p)), 0.01) for p in gente):
            mal.append(f)
    if len(mal) >= max(2, 0.2 * len(cuadros)):
        anota("CABEZA_CORTADA", gente[0].raiz.name, hondo=len(mal) / len(cuadros), f=mal[0])


def _dentro(q: tuple, aire: float = 0.0) -> bool:
    return aire <= q[0] <= 1 - aire and aire <= q[1] <= 1 - aire


CANTO = 0.4                           # con las cuerdas a más de unos 66° de la cámara, la raqueta ya es una línea
DE_CANTO = "de canto"


MEDIA_CARA = 0.13                     # del centro de la cara a su orilla, en tamaños del personaje
EN_LA_CARA = "la cara"


def _encima(cx: float, cy: float, cr: float, bx: float, by: float, br: float) -> bool:
    """¿El círculo de centro (bx, by) y radio br tapa parte del círculo de centro (cx, cy) y radio cr? Todo en partes del
    alto del cuadro. Rozar la orilla no cuenta: tiene que meterse la mitad de su radio."""
    return math.hypot(bx - cx, by - cy) < cr + 0.5 * br


def _pelota_en_la_cara(pos: Vector, mira: Vector, lente: float, f: int, antes: int, despues: int) -> list:
    """[(pelota, «la pelota», «la cara»)] si lo que alguien bota en la raqueta (`tenis_lab3d.BOTES`) pasa por delante de su
    cara, visto desde esa cámara, en alguno de los cuadros de `f - antes` a `f + despues`. Con la cámara baja y del lado de
    la raqueta, la pelota subía justo a la barbilla y le tapaba la boca en cada bote (visto el 28 dic en un cuadro de «por
    qué los tenistas cambian de lado»)."""
    out = []
    caras = []
    for p in P.PERSONAJES:
        if _oculto(p) or getattr(p, "de_fondo", False):
            continue
        centro = p.cabeza.matrix_world @ Vector((0, 0, 0.1 * p.s)) + _sube_cabeza(p)
        cx, cy, hondo = _a_cuadro(pos, mira, lente, centro)
        cr = abs(_a_cuadro(pos, mira, lente, centro + Vector((0, 0, MEDIA_CARA * p.s)))[1] - cy)
        caras.append((cx * 9 / 16, cy, cr, hondo))
    for nombre, camino in N.BOTES.items():
        o = bpy.data.objects.get(nombre)
        if o is None or o.hide_render:
            continue
        for g in range(f - antes, f + despues + 1):
            if g not in camino:
                continue
            donde, r = Vector(camino[g][0]), camino[g][1]
            bx, by, lejos = _a_cuadro(pos, mira, lente, donde)
            br = abs(_a_cuadro(pos, mira, lente, donde + Vector((0, 0, r)))[1] - by)
            if any(lejos < hondo and _encima(cx, cy, cr, bx * 9 / 16, by, br) for cx, cy, cr, hondo in caras):
                out.append((nombre, "la pelota", EN_LA_CARA))
                break
    return out


def _raquetas() -> list:
    """[(raqueta, de quién)] de las raquetas que se ven: la de cada quien que no esté escondido."""
    out = []
    for p in P.PERSONAJES:
        q = bpy.data.objects.get(getattr(p, "raqueta", "") or "")
        if q is not None and not q.hide_render and not _oculto(p):
            out.append((q, p))
    return out


def _de_cara(q, desde: Vector) -> float:
    """Cuánto le da la cara la raqueta `q` a quien la mira `desde` ahí: 1 de frente, 0 de canto. Las cuerdas ven por su eje y."""
    m = q.matrix_world
    centro = sum((m @ Vector(c) for c in q.bound_box), Vector()) / 8
    return abs((m.to_3x3().normalized() @ Vector((0.0, 1.0, 0.0))).dot((centro - desde).normalized()))


PERSONA_MINIMA = 0.12                   # del alto del cuadro: lo menos que mide en pantalla quien más se ve en la toma
                                        # (medido en toda la cola el 29 dic: el pitcher perdido medía 0.04 a 0.05 y la
                                        # escena buena más abierta, 0.21)


def _revisar_encuadre(anota, frames: int) -> None:
    """Lo que la lista del 28 dic encontró en los encuadres, medido en cada escena que encuadra `dirigir`:
    PIES_AL_BORDE (los pies tocan la orilla de abajo o quedan cortados: L16 y L38), CORTE_EN_LA_PIERNA (el cuadro corta por el
    tobillo, la espinilla o la rodilla y no a medio muslo: L54, L58 y 186), OBJETO_CORTADO (la raqueta, lo que lleva en la
    mano o lo que la escena enseña, como la portería o el bloque de capas, se sale del cuadro: L17, L22, L35, 239 y 255),
    CABEZA_CORTADA y PRIMER_CUADRO_VACIO (el Short abre sin el objeto o sin el signo: 234). Y lo que salió al corregirla:
    ADORNO_CORTADO (239), RAQUETA_DE_CANTO (47), LINEA_EN_LA_ORILLA (una raya del piso pegada a la orilla de abajo del
    cuadro durante buena parte de la toma, o en el cuadro en que abre el Short aunque sea de paso) y PELOTA_TAPA_LA_CARA
    (lo que bota en la raqueta pasa por delante de la cara)."""
    sc = bpy.context.scene
    veces: dict = {}
    altos: dict = {}
    techo: dict = {}                                        # en cada cuadro, dónde empieza lo primero que la escena enseña
    cuadros = lab3d.cuadros_de_las_lineas(frames)
    for f in cuadros:
        sc.frame_set(f)
        bpy.context.view_layer.update()
        for p in P.PERSONAJES:
            if _oculto(p) or getattr(p, "de_fondo", False):
                continue
            s, raiz = p.s, p.raiz.matrix_world.translation
            coronilla = _ver(p.cabeza.matrix_world @ Vector((0, 0, 0.3 * s)) + _sube_cabeza(p))
            if not _dentro(coronilla, 0.01):
                veces.setdefault(("CABEZA_CORTADA", p.raiz.name, ""), []).append((f, 0.0))
                continue
            pies = max(_ver((p.pie(lado).x, p.pie(lado).y, p.base.z))[1] for lado in "lr")
            altos.setdefault(f, []).append(pies - coronilla[1])
            techo[f] = min(techo.get(f, 1.0), coronilla[1])
            if pies <= 1 - AIRE_PIES:
                continue                                    # de cuerpo entero, con piso debajo
            corte = next((k / 50 for k in range(0, 60) if _ver((raiz.x, raiz.y, p.base.z + k / 50 * s))[1] <= 1.0), 1.2)
            if corte < 0.16:
                veces.setdefault(("PIES_AL_BORDE", p.raiz.name, ""), []).append((f, pies))
            elif not CORTE[0] - 0.03 <= corte <= CORTE[1] + 0.03 and corte < 0.92:
                veces.setdefault(("CORTE_EN_LA_PIERNA", p.raiz.name, ""), []).append((f, corte))
        cosas = [o for o in bpy.data.objects if not o.hide_render and (o.get("a_cuadro") or _en_la_mano(o, f))]
        cosas += [q for q in (bpy.data.objects.get(getattr(p, "raqueta", "") or "") for p in P.PERSONAJES) if q is not None and not q.hide_render]
        for o in cosas + [o for o in bpy.data.objects if o.get("texto") and not o.hide_render]:
            techo[f] = min([techo.get(f, 1.0)] + [y for x, y in map(_ver, _esquinas(o)) if 0 <= x <= 1])
        if ETIQUETA.get("pos") is not None and f >= lab3d.entran_los_textos(frames):
            # la palabra del número va en la escena aunque se escriba después: arriba de «2004», es lo primero que se ve (171)
            techo[f] = min(techo.get(f, 1.0), _ver(_sitio_palabra() + Vector((0, 0, ALTO_PALABRA / 2)))[1])
        for o in cosas:
            if PLANO[0] != "entero" and o.get("a_cuadro") == "pie":
                continue
            vistas = [_ver(c) for c in _esquinas(o)]
            fuera = max(max(-x, x - 1, -y, y - 1) for x, y in vistas)
            if fuera > 0.004 and (o.get("a_cuadro") or any(_dentro(q) for q in vistas)):
                veces.setdefault(("OBJETO_CORTADO", o.name, ""), []).append((f, fuera))
        for nombre, _orilla, _que in _adornos_cortados(_ver, True):
            veces.setdefault(("ADORNO_CORTADO", nombre, ""), []).append((f, 0.0))
        for q, quien in _raquetas():                        # la raqueta de quien habla da la cara a la cámara (47)
            de_frente = _de_cara(q, sc.camera.matrix_world.translation)
            if de_frente < CANTO:
                veces.setdefault(("RAQUETA_DE_CANTO", q.name, quien.raiz.name), []).append((f, de_frente))
        mira = bpy.data.objects.get("mira")
        if mira is not None:
            cam = sc.camera
            for quien, linea, parte in _lineas_malas(cam.matrix_world.translation, mira.matrix_world.translation, cam.data.lens):
                veces.setdefault(("LINEA_EN_EL_EJE" if parte == "el eje" else "LINEA_EN_COYUNTURA", f"{linea} por {parte}", quien), []).append((f, 0.0))
            if _tapados(cam.matrix_world.translation, mira.matrix_world.translation, cam.data.lens):
                veces.setdefault(("LINEA_NUMERO_TAPA_OBJETO", "numero", "porteria"), []).append((f, 0.0))
            if _raya_en_la_orilla(cam.matrix_world.translation, mira.matrix_world.translation, cam.data.lens):
                veces.setdefault(("LINEA_EN_LA_ORILLA", "una raya del piso", "la orilla de abajo"), []).append((f, 0.0))
            for nombre, _que, _donde in _pelota_en_la_cara(cam.matrix_world.translation, mira.matrix_world.translation, cam.data.lens, f, 2, 2):
                veces.setdefault(("PELOTA_TAPA_LA_CARA", nombre, ""), []).append((f, 0.0))
    vacio = lab3d.arriba_vacio([max(0.0, y) for _, y in sorted(techo.items())], lab3d.MAX_CON_SUBTITULOS)
    if vacio:                                               # cielo de sobra arriba (lista del 28 dic: 46, 190 y L8)
        anota("ARRIBA_VACIO", "la orilla de arriba", hondo=vacio, f=1)
    if os.getenv("ENTY_LAB_TECHO") and techo:
        print("   techo:", round(sum(techo.values()) / len(techo), 3), flush=True)
    # la gente, a un tamaño que se vea: quien más ocupa del cuadro, de la coronilla a los pies (control del 29 dic)
    chicos = [(f, max(v)) for f, v in sorted(altos.items()) if max(v) < PERSONA_MINIMA]
    if altos and 2 * len(chicos) >= len(altos):
        anota("PERSONA_LEJOS", P.PERSONAJES[0].raiz.name, hondo=min(v for _, v in chicos), f=chicos[0][0])
    for (regla, a, b), fs in veces.items():
        if regla == "RAQUETA_DE_CANTO":                     # un momento de canto al moverla no cuenta: la mitad de la toma sí
            if 2 * len(fs) >= len(cuadros):
                anota(regla, a, b, min(h for _, h in fs), fs[0][0])
        elif regla == "LINEA_EN_LA_ORILLA" and IDX[0] == 0 and fs[0][0] == cuadros[0]:
            anota(regla, a, b, 0.0, fs[0][0])               # el Short abre detenido en ese cuadro: ahí sí cuenta
        elif len(fs) >= (2 if not regla.startswith("LINEA_") else max(3, int(0.4 * len(cuadros)))):      # de paso no cuenta
            anota(regla, a, b, max(h for _, h in fs), fs[0][0])
    if IDX[0] == 0:                                         # el cuadro que se ve detenido antes de que el Short empiece a correr
        sc.frame_set(frames)
        final = {o.name: max(o.scale) for o in bpy.data.objects if o.get("texto") or o.get("a_cuadro")}
        sc.frame_set(1)
        for o in bpy.data.objects:
            if o.name in final and final[o.name] > 1e-6 and max(o.scale) < 0.9 * final[o.name]:
                anota("PRIMER_CUADRO_VACIO", o.name, hondo=max(o.scale) / final[o.name])


def _tapado(punto, gente: list) -> str | None:
    """¿Quién tapa ese punto? Alguien que esté más cerca de la cámara y cuyo cuerpo (de la cadera a la coronilla) pase por
    delante de él en el cuadro."""
    cam = bpy.context.scene.camera.matrix_world.translation
    px, py = _ver(punto)
    for p in gente:
        cadera = p.raiz.matrix_world.translation
        if (cadera - cam).length >= (Vector(punto) - cam).length:
            continue
        arriba = p.cabeza.matrix_world @ Vector((0, 0, 0.22 * p.s)) + _sube_cabeza(p)
        medio = abs(_ver(cadera + bpy.context.scene.camera.matrix_world.to_3x3() @ Vector((0.2 * p.s, 0, 0)))[0] - _ver(cadera)[0]) * 9 / 16
        (ax, ay), (bx, by) = _ver(cadera), _ver(arriba)
        ax, bx, qx = ax * 9 / 16, bx * 9 / 16, px * 9 / 16
        largo2 = (bx - ax) ** 2 + (by - ay) ** 2
        k = max(0.0, min(1.0, ((qx - ax) * (bx - ax) + (py - ay) * (by - ay)) / largo2)) if largo2 else 0.0
        if math.hypot(qx - ax - k * (bx - ax), py - ay - k * (by - ay)) < medio:
            return p.raiz.name
    return None


def _revisar_peloteo(anota) -> None:
    """El peloteo de tenis, medido (lista del 28 dic, 243, 244 y 72 a 88): en cada golpe la pelota está en las cuerdas
    (GOLPE_SIN_CONTACTO) y el golpe no queda detrás de un cuerpo (GOLPE_TAPADO); la pelota en juego no se pega a la orilla
    del cuadro (PELOTA_EN_LA_ORILLA) y se alcanza a ver (PELOTA_CHICA); nadie le quita la vista mientras está en juego
    (NO_SIGUE_LA_PELOTA) y la pelota no va y viene por la misma curva (PELOTEO_EN_PENDULO)."""
    d = N.PELOTEO
    if not d:
        return
    sc = bpy.context.scene
    fps = sc.render.fps
    pelota = bpy.data.objects.get(d["pelota"])
    gente = [p for p in P.PERSONAJES if p.raiz.name in d["gente"]]
    if pelota is None or len(gente) != len(d["gente"]):
        return
    cimas = []
    for (f, quien), (f2, _) in zip(d["golpes"], d["golpes"][1:] + [(d["gana"], 0)]):
        if f < 1:
            continue
        sc.frame_set(f)
        p, q = gente[quien], bpy.data.objects.get(d["raquetas"][quien])
        b = pelota.matrix_world.translation.copy()
        centro = q.matrix_world @ Vector((0, 0, N.ARO * N.LARGO * p.s))
        n = (q.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
        v = b - centro
        de_lado, de_frente = (v - n * v.dot(n)).length, abs(v.dot(n))
        if de_lado > 0.75 * 0.178 * N.LARGO * p.s or de_frente > N.R_PELOTA + 0.12:
            anota("GOLPE_SIN_CONTACTO", q.name, pelota.name, max(de_lado, de_frente), f)
        tapa = _tapado(b, gente) or _tapado(centro, gente)
        if tapa:
            anota("GOLPE_TAPADO", tapa, pelota.name, f=f)
        der = sc.camera.matrix_world.to_3x3() @ Vector((1, 0, 0))
        ancho = abs(_ver(b + der * N.R_PELOTA)[0] - _ver(b - der * N.R_PELOTA)[0])
        if ancho < 0.014:
            anota("PELOTA_CHICA", pelota.name, hondo=ancho, f=f)
        if f2 > f:                                   # la cima de ese vuelo
            alto = 0.0
            for g in range(f, f2 + 1):
                sc.frame_set(g)
                alto = max(alto, pelota.matrix_world.translation.z)
            cimas.append(alto)
    if len(cimas) >= 3 and max(cimas) - min(cimas) < 0.25:
        anota("PELOTEO_EN_PENDULO", pelota.name, hondo=max(cimas) - min(cimas))
    # en espera, la mano libre sostiene el cuello de la raqueta donde de verdad queda (241): iba a un punto escrito a mano y,
    # al cambiar por dónde va la raqueta, se quedó cerrada en el aire a un palmo de ella (29 dic)
    for p, nombre in zip(gente, d["raquetas"]):
        q = bpy.data.objects.get(nombre)
        lejos, peor = 0.0, None
        for f in getattr(p, "en_el_cuello", []) if q is not None else []:
            sc.frame_set(f)
            cuello = q.matrix_world @ Vector((0, 0, N.CUELLO * N.LARGO * p.s))
            dist = (p.j["mano_l"].matrix_world.translation - cuello).length / (N.cuerpo(p)["nudillo"] * p.s)
            if dist > lejos:
                lejos, peor = dist, f
        if lejos > MANO_AL_CUELLO:
            anota("MANO_LEJOS_DE_LA_RAQUETA", p.raiz.name, nombre, lejos, peor)
    fin = min(sc.frame_end, d["gana"] + int(0.3 * fps))
    orilla, sin_ver = None, {p.raiz.name: [] for p in gente}
    for f in range(1, fin + 1, 2):
        sc.frame_set(f)
        b = pelota.matrix_world.translation
        x, y = _ver(b)
        fuera = max(0.05 - x, x - 0.95, 0.06 - y, y - 0.88)
        if fuera > 0 and orilla is None:
            orilla = (fuera, f)
        for p in gente:
            frente = (p.cabeza.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
            hacia = (b - p.cabeza.matrix_world.translation).normalized()
            if frente.dot(hacia) < math.cos(math.radians(75)):
                sin_ver[p.raiz.name].append(f)
    if orilla:
        anota("PELOTA_EN_LA_ORILLA", pelota.name, hondo=orilla[0], f=orilla[1])
    for nombre, fs in sin_ver.items():
        if len(fs) * 2 / fps > 0.4:
            anota("NO_SIGUE_LA_PELOTA", nombre, pelota.name, len(fs) * 2 / fps, fs[0])


# ---------------------------------------------------------------- la escena

PLANO_MEDIO = {"mira_fija": True, "cerca": 4.5, "cifra_lista": True}      # la cámara tan cerca como quepan los puntos


def _cifra(plan: dict, x: float, piso: float, fps: int, maximo: float | None = None, y: float | None = None) -> float:
    """El número grande con su palabra; todo queda arriba de `piso`. Con `y`, a esa hondura de la escena (el peloteo lo lleva
    al fondo, sobre la tribuna, para que mande el juego; quien presenta y los dos del marcador lo llevan a su altura: más
    atrás, visto desde abajo se les venía encima de la cabeza). Regresa la altura de arriba (o `piso`)."""
    c = plan.get("cifra") or {}
    if not c.get("valor"):
        return piso
    E._numero_con_unidad(str(c["valor"]), "", (x, Y_CIFRA, E._z(piso + 2)), 3.0, fps, maximo)
    if plan.get("marcador"):
        _tablero(plan, fps)
    else:
        n = next(o for o in reversed(bpy.data.objects) if o.get("texto") and o.name.split(".")[0] == "numero")
        x0, x1, z0, z1 = E._caja(n)
        k = lab3d.talla_del_numero(z1 - z0, plan.get("accion"), (y or 0.0) > 5.0)
        _a_lo_ancho(n, (x1 - x0) * k, (z1 - z0) * k, lab3d.GRUESO_NUMERO)
    objs, _, _, abajo, arriba = _numero_abajo()
    va_arriba = bool(plan.get("palabra")) and bool(plan.get("palabra_arriba"))      # la palabra nombra al número (lab3d.palabra_arriba)
    piso += 0.12 if va_arriba else 0.0                # con la palabra encima la cámara se aleja y el número se acercaba a la cabeza (100 y 140)
    sube = piso + (ALTO_PALABRA + AIRE if plan.get("palabra") and not va_arriba else 0.0) - abajo
    for o in objs:
        o.location.z += sube
        if y is not None:
            o.location.y += y - Y_CIFRA               # el tablero va 0.2 detrás de su número: se corren juntos
    return arriba + sube + (ALTO_PALABRA + AIRE_ARRIBA if va_arriba else 0.0)


Y_CIFRA = 0.6                         # la hondura a la que escena3d pone el número grande
# El piso del número de quien señala un objeto en su pedestal. Iba en 4.75 y 0.6 más atrás que la persona: visto desde abajo
# se le venía encima de la cabeza (a 0.17 de la coronilla del muñeco y sobre la cara de Snow, que la lleva 0.44 más arriba),
# así que la cámara no podía usar sus tomas bajas. En el Bernabéu son las únicas con la cabeza limpia, contra el cielo: de
# frente la cruzan los anillos de la tribuna y desde arriba el círculo central (control de toda la cola del 28 dic, la
# Bota de Oro de Hugo Sánchez). Ahora va a la hondura de quien señala y deja 0.8 sobre la coronilla de Snow (4.66).
CIFRA_SOBRE_OBJETO = 5.5


AIRE_RESULTADO = 0.16                # entre el resultado y el filo de cada bandera, en el tablero del marcador


def _tablero(plan: dict, fps: int) -> None:
    """El marcador del partido: el número grande («1 - 2») se achica y queda al centro de un tablero oscuro de orilla
    dorada, con la bandera o el nombre de cada equipo a su lado (los pinta lab3d.tela_equipo)."""
    n = bpy.data.objects["numero"]
    x0, x1, z0, z1 = E._caja(n)
    x, z, y = (x0 + x1) / 2, (z0 + z1) / 2, n.location.y
    ancho, alto = 4.3, 1.42
    # el resultado es el dato y va al centro con aire a cada lado (el uno casi tocaba la bandera: 129). Con ese aire había
    # quedado de la mitad del alto de las banderas y mandaban ellas (crítica de diseño del 28 dic): una bandera se reconoce
    # más chica que un nombre escrito, así que se achica y se orilla para dejarle el centro; el nombre de un club no
    telas = [Path(t) for t in plan.get("telas") or ()]
    banderas = bool(telas) and not any(t.name.startswith("equipo_") for t in telas)
    lejos, (w, h) = (1.53, (1.02, 0.68)) if banderas else (1.42, (1.2, 0.8))
    _a_lo_ancho(n, 2 * (lejos - w / 2 - 0.03 - AIRE_RESULTADO), 0.78, 0.5)
    o = S.caja("tablero", (x, y + 0.2, z), (ancho, 0.24, alto), E.material("lab_tablero", (0.012, 0.014, 0.035), 0.45), 0.1)
    o["texto"], o["caja"], o["sin_choque"] = 1, (-ancho / 2 - 0.07, ancho / 2 + 0.07, -alto / 2 - 0.07, alto / 2 + 0.07), 1
    piezas = [S.caja("tablero_orilla", (x, y + 0.27, z), (ancho + 0.14, 0.2, alto + 0.14), E.material("lab_oro_t", (1.0, 0.5, 0.05), 0.3, 0.6), 0.14)]
    for lado, tela in zip((-1, 1), telas):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x + lado * lejos, y + 0.06, z), rotation=(math.radians(90), 0, 0))
        q = bpy.context.object
        q.name, q.scale = "tablero_equipo", (w, h, 1)
        q.data.materials.append(E.material(f"lab_equipo{lado}", (0.9, 0.9, 0.9), 0.6, imagen=Path(tela)))
        _de_luz_propia(q.data.materials[0])
        piezas.append(q)
        # un filo claro alrededor: la franja negra de la bandera alemana se perdía contra el tablero oscuro (L50 y 124)
        filo = S.caja("tablero_filo", (x + lado * lejos, y + 0.075, z), (w + 0.06, 0.02, h + 0.06), E.material("lab_filo_bandera", (0.82, 0.82, 0.8), 0.6), 0.0)
        piezas.append(filo)
    # su estructura: dos postes que bajan al piso y un travesaño atrás; colgado del aire no se entendía qué era (lista del 28
    # dic, 125). Bajan de más, por debajo del piso, porque la toma puede correr el tablero para que quepa
    acero = E.material("lab_poste", (0.16, 0.18, 0.22), 0.35, 0.7)
    for px in lab3d.postes_del_marcador(ancho):
        piezas.append(S.tubo("tablero_poste", (x + px, y + 0.44, z + alto / 2 - 0.1), (x + px, y + 0.44, -1.0), 0.075, acero))
    piezas.append(S.tubo("tablero_travesano", (x - ancho / 2 + 0.3, y + 0.44, z - alto / 2 + 0.2), (x + ancho / 2 - 0.3, y + 0.44, z - alto / 2 + 0.2), 0.05, acero))
    bpy.context.view_layer.update()
    for q in piezas:
        q["sin_choque"] = 1
        q.parent, q.matrix_parent_inverse = o, o.matrix_world.inverted()
    E.aparecer(o, int(0.1 * fps), fps, giro=False)


def _marco(x0: float, x1: float, z0: float, z1: float, y: float = 0.0) -> list:
    return [(x, y, z) for x in (x0, x1) for z in (z0, z1)]


def escena(plan: dict, deporte: str, frames: int, fps: int, modulo) -> dict | None:
    """La escena del laboratorio (o None: la jugada de siempre) y, alrededor, lo que es igual en todas: la cancha de tenis a
    escala con su red."""
    tenis = en_cancha_de_tenis(plan, deporte)
    N.PELOTEO.clear()
    LINEAS.clear()
    if tenis:
        N.sitio(plan)
    pelota_lab3d.DE_SIEMPRE[0] = False
    r = _escena(plan, deporte, frames, fps, modulo)
    pelota_lab3d.DE_SIEMPRE[0] = r is None
    if r is not None:
        abrir_completo(fps)
        if deporte == "hockey" and plan.get("lugar") in ("hielo", "bandera", "pregunta") and plan.get("accion") not in ("trabajar", "maquina"):
            H.con_patines()
    if tenis:
        if r is None:                              # la jugada de siempre juega pegada a la red
            N.RED_Y[0] = N.T.Y_RED_TENIS
        N.montar(DE_DIA[0])
        LINEAS.extend(N.lineas())
    elif r is not None and r.get("cerca") and r.get("toma") == 4:
        if lejos_del_saque(plan, deporte):
            F.banda()
        elif deporte == "futbol" and not habla_ante_la_porteria(plan, deporte) and plan.get("lugar") not in SIN_CANCHA | {"bandera"}:
            F.raya_atras()
    if not tenis:                                  # el cielo sigue arriba del telón (el tenis ya lo trae, en `montar`)
        N._cielo(_telon())
    return r


def abrir_completo(fps: int) -> None:
    """La primera escena del Short abre con lo que enseña ya en su lugar. En las demás, el objeto, el signo y el número
    surgen del piso al quinto de segundo; pero el primer cuadro del Short es el que se ve detenido antes de que el video
    corra (lista del 28 dic, 234). La escena de la pregunta ya lo hacía; quien señala un objeto y la pregunta que trae su
    número abrían sin él (PRIMER_CUADRO_VACIO en tres Shorts, control del 28 dic sobre toda la cola). Aquí se adelantan los
    cuadros clave de esa entrada para que acabe antes del primero."""
    if IDX[0] != 0:
        return
    for o in bpy.data.objects:
        if not (o.get("texto") or o.get("a_cuadro")):
            continue
        curvas = [c for c in E.curvas(o) if c.data_path in ("scale", "rotation_euler")]
        entrada = [k.co.x for c in curvas if c.data_path == "scale" for k in c.keyframe_points]
        if not entrada or max(entrada) <= 1 or max(entrada) > 2.5 * fps:      # ya está, o su tamaño cambia toda la escena
            continue
        fin = max(entrada)
        for c in curvas:
            for k in c.keyframe_points:
                if k.co.x <= fin:
                    k.co.x -= fin
                    k.handle_left.x -= fin
                    k.handle_right.x -= fin
            c.update()


def _escena(plan: dict, deporte: str, frames: int, fps: int, modulo) -> dict | None:
    global E, DEPORTE, FICHAS
    E = S.E = F.E = C.E = V.E = N.E = X.E = L.E = Q.E = W.E = H.E = HI.E = J.E = modulo
    pelota_lab3d.E = modulo
    H.disco_de_verdad(modulo)
    _anotar_lo_que_llevan(modulo)
    pelota_lab3d.de_su_tamano(modulo)
    DEPORTE = X.DEPORTE = deporte
    FICHAS = plan.get("fichas") or {}
    IDX[0], SLUG[0] = int(plan.get("idx") or 0), str(plan.get("slug") or "")
    BLOQUE[0] = int(plan.get("bloque", IDX[0]))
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
    if lugar == "objeto" and plan.get("aparato") == "contraste":
        return HI.disco_en_el_hielo(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.6))
    if lugar == "objeto":
        if obj == "raqueta":
            return N.raquetazo(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.4))
        return _objeto(plan, deporte, frames, fps)
    if lugar == "comparacion":
        return _comparacion(plan, frames, fps)
    if lugar == "taller":
        # en el pizarrón, lo que se explica (L23, 65 y 201), con la medida que el Short dio con su número (64)
        S.taller("capas" if plan.get("aparato") == "capas" else obj, plan.get("medida"))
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
    if accion in lab3d.CON_NOMBRE and deporte == "futbol":
        return J.HACE[accion](plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.8), objeto3d)
    if lab3d.es_tiro(plan, deporte):
        return _tiro(plan, frames, fps)
    if lugar not in lab3d.CANCHAS and accion not in lab3d.ACCIONES:     # playa, lodo…: sin su set, la acción en la cancha del deporte
        return None
    if lugar == "carretera" and accion in lab3d.JUGADA and bpy.data.objects.get("mundo"):
        return C.carrera(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.8))
    if habla_ante_la_porteria(plan, deporte):
        LINEAS.extend(F.porteria_lejos(plan["porteria"] != "sin_red", sede=plan.get("sede"), gol=(frames, fps) if plan.get("gol") else None,
                                      area=plan.get("area")))
    elif plan.get("porteria") and deporte == "futbol":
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
    if plan.get("aparato") == "concreto":
        return HI.sin_pintar(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.6))
    if accion == "senalar":
        return _senala(plan, deporte, frames, fps)
    if accion == "maquina" and lugar == "hielo":
        return HI.alisar(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.6))
    if plan.get("aparato") == "pintura":
        return HI.pintar(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.6))
    if accion == "trabajar" and lugar == "hielo":
        return H.limpiar(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.6))
    if lugar == "parque":
        return _parque(plan, frames, fps)
    if lab3d.de_portero(plan):
        return H.portero(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.6))
    if lugar == "hielo" and accion in lab3d.JUGADA:
        r = H.patinar(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.6), lambda: _numero_abajo()[0])
        if r["corte"]:
            F.cortes([r["corte"]], frames)
        return r
    if lugar == "alberca" and accion in lab3d.JUGADA and bpy.data.objects.get("mundo"):
        return W.nado(plan, frames, fps, lambda x, piso, y=None: _cifra(plan, x, piso, fps, maximo=3.4, y=y))
    if lugar == "tenis" and accion in lab3d.JUGADA:
        return N.peloteo(plan, frames, fps, lambda x, piso, y=None: _cifra(plan, x, piso, fps, maximo=4.2, y=y))
    if lugar == "tenis" and accion in ("presentar", "sostiene") and (obj or "pelota_tenis") in N.SUYOS:
        return N.botar(plan, frames, fps, lambda x, piso: _cifra(plan, x, piso, fps, maximo=3.4), objeto3d)
    if plan.get("titulo") and accion is None:         # sola a media cancha salía del tamaño de un dedo: mejor señala la palabra
        return _senala(plan, deporte, frames, fps)
    if accion in ("presentar", "sostiene"):
        return _presenta(plan, deporte, frames, fps)
    return None      # la jugada del deporte de siempre


def _bandera(plan, frames, fps):
    """Quien cuenta la historia señala la bandera del país del que habla la voz, con el número y su palabra debajo de la
    tela. Antes el número iba arriba del asta: la columna persona, bandera y número medía tres veces el alto de la persona
    y esta salía chica; con el número junto a ella, debajo de la bandera, todo cabe en el cuadro vertical."""
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    tela = bandera_tela(plan.get("pais", ""), plan.get("tela"), -0.68, 1.2, 6.9 if con_cifra else 6.3, 3.1)
    for nombre in ("asta", "asta_punta"):
        bpy.data.objects[nombre]["a_cuadro"] = "marco"
    tela["a_cuadro"] = "objeto"
    p = P.Personaje("prota", (-1.62, -0.9, 0), 2.1, **P.prota())
    abajo_tela = (6.9 if con_cifra else 6.3) - 0.1 - 3.1 * 0.66
    senalar(p, 1, frames, fps, Vector((0.9, -0.4, abajo_tela + 1.0)))
    if con_cifra:
        _cifra(plan, 1.07, 1.75, fps, maximo=2.38)          # con aire para la mano que lo presenta (171)
    return {**PLANO_MEDIO, "ancho": 2.4, "toma": 4, "mira_z": 3.4, "puntos": _marco(-2.2, -1.0, 0.05, 3.9, -0.9)}


# cuánto mide de ancho lo que se enseña con las dos manos, en partes de `alto`: las manos van en sus orillas, no encima
ANCHO = {"cronometro": 0.84, "periodico": 0.77, "camiseta_amarilla": 0.62, "camiseta_lunares": 0.62}
ALTO_CHICO = {"balon_americano": 1.25, "guantes_boxeo": 1.15, "goggles": 1.05, "raqueta": 2.0, "jabalina": 2.7, **M.CHICO, **T.CHICO, **utiles_lab3d.CHICO, "periodico": 1.5}      # en la columna que comparte cuadro con una persona


# las que caben en una mano: del tamaño de la cabeza no se creía que fueran pelotas de verdad (crítica del 25 dic, 080)
PELOTAS = {"pelota_tenis", "pelota_tenis_blanca", "pelota_tenis_negra", "pelota_golf", "pelota_beisbol"}
# y miden lo mismo en todo el Short: la de la columna era del tamaño de la cabeza, la del taller dos tercios y la del peloteo
# la mitad (lista del 28 dic: L12, 39, 58 y 185). La que está en juego mide 0.30 (tenis_lab3d.R_PELOTA)
PELOTA_CHICA = 0.36


def _soporte(x: float, y: float, base: float, ancho: float) -> None:
    """La cuna donde descansa lo que no se sostiene solo de canto (el cronómetro, una medalla): sobre la columna, a secas,
    su apoyo no convencía (lista del 28 dic, 104)."""
    mat = E.material("lab_soporte", (0.03, 0.035, 0.05), 0.5)
    for sx in (-1, 1):
        o = S.caja("soporte", (x + sx * ancho * 0.3, y, base + 0.07), (ancho * 0.16, ancho * 0.5, 0.14), mat, 0.02)
        o.rotation_euler.y = sx * math.radians(24)


def _pregunta(plan, deporte, frames, fps):
    """Quien piensa, el signo y de qué trata el Short, los tres desde el primer cuadro: es el que se ve detenido antes de
    que el video corra, y abría con la columna vacía (lista del 28 dic, 234)."""
    p = P.Personaje("piensa", (-1.0, 0, 0), 2.4, **P.prota())
    p.dedos_actor = {"r": "puno", "l": "relajada"}
    pensar(p, 1, frames, fps)
    antes = 1 - int(0.8 * fps) if IDX[0] == 0 else int(0.3 * fps)
    if plan.get("signo", True):            # si la voz afirma (laboratorio de arranque), no sale
        _dorar(E._texto_pop("?", (1.25, 0.8, 5.2), 4.2, E.YELLOW, antes, fps, "pregunta"))
    nombre = plan.get("objeto")
    puntos = []
    if nombre:
        chica = nombre in PELOTAS
        base, alto = (1.55, PELOTA_CHICA) if chica else (0.9, ALTO_CHICO.get(nombre, 1.0 if nombre in lab3d.BALONES else 1.4))
        radio = 0.3 if chica else 0.62
        pedestal(1.2, -1.0, base, radio)
        puntos = [(1.2 - radio, -1.0, 0.0), (1.2 + radio, -1.0, 0.0)]
        if nombre in PLANOS and nombre not in lab3d.BALONES:
            _soporte(1.2, -1.0, base, min(1.0, alto))
        o, _ = sobre(nombre, 1.2, -1.0, base, alto)
        if o:
            E.aparecer(o, antes - 3 if IDX[0] == 0 else int(0.2 * fps), fps)
            girar(o, frames, plano=nombre in PLANOS)
            o["a_cuadro"] = "objeto"
    return {**PLANO_MEDIO, "ancho": 2.2, "toma": 4, "mira_z": 2.9, "ver": [(q, "pie") for q in puntos]}


def _objeto(plan, deporte, frames, fps):
    nombre = plan.get("objeto") or lab3d.BALONES.get(deporte) and next(
        k for k, v in lab3d.BALONES.items() if v == E.BALON.get(deporte))
    alto = 1.9 if nombre in lab3d.BALONES else 1.8 if nombre in PLANOS - {"medalla", "canasta", "camiseta_amarilla", "camiseta_lunares"} else 2.8
    base = 0.8
    pedestal(0.0, 0.0, base, 1.05)
    if nombre in ("balon_americano", "guantes_boxeo"):
        alto = 2.3 if nombre == "guantes_boxeo" else 2.4
    alto = {**M.GRANDE, **T.GRANDE, **utiles_lab3d.GRANDE}.get(nombre, alto)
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
    if plan.get("riego") and plan.get("lugar") == "tenis":
        return _riego(plan, frames, fps)
    n = max(1, min(3, int(plan.get("grupo") or 1)))
    sitios = {1: ((0.0, 0.0),), 2: ((-0.95, -0.4), (1.0, 0.9)), 3: ((0.0, -0.7), (-1.5, 0.9), (1.5, 0.9))}[n]
    puntos = []
    nombre = plan.get("objeto")
    piso = 5.0
    # ya viene festejando: el plano abría con la pose de parado y saltaba al festejo en 0.2 s, con la cara doble por el
    # barrido (lista del 28 dic: 246 y 247)
    desde = 1 - int(0.75 * fps)
    for i, (x, y) in enumerate(sitios):
        prota = i == 0
        quien = P.prota() if prota else P.otro(i)
        if P.ROPA in DE_EQUIPO:                       # festejan los del mismo equipo: otra persona, la misma playera
            quien["equipo"] = P.prota()["equipo"]
        p = P.Personaje(f"fest{i}", (x, y, 0), 2.1, **quien)
        p.cara_actor = "risa"
        if prota and nombre in ("trofeo", "antorcha"):
            P.festejar(p, desde, frames, fps, 0.0, 0.8, estilo="trofeo")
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
            P.festejar(p, desde, frames, fps, 0.0, 1.0, estilo=estilo)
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


def _parque(plan, frames, fps):
    """El campo hecho parque: el perro olfatea el objeto en el pasto, su dueño lo mira de pie y atrás está el picnic. Con
    `festejar`, el perro brinca y el dueño también."""
    olfatea = plan.get("accion") != "festejar"
    M.picnic(-1.0, 3.2, 3.0)
    h, sitio, rumbo = 1.2, Vector((0.35, -0.95, 0)), math.radians(-14)
    raiz, _ = M.perro(frames, fps, h, sitio[:2], rumbo, olfatea)
    puntos = []
    for q in ((-1.0, 0, 0.05), (-0.95, 0, 1.3), (0.95, 0, 0.05), (0.8, 0, 1.4)):
        d = Matrix.Rotation(rumbo, 3, "Z") @ Vector((q[0] * h, 0, q[2] * h))
        puntos.append(tuple(sitio + d))
    nombre = plan.get("objeto")
    if nombre:
        r = 0.15 if nombre in PELOTAS else 0.3
        donde = sitio + Matrix.Rotation(rumbo, 3, "Z") @ Vector((1.17 * h, 0.0, 0))
        o = objeto3d(nombre, (donde.x, donde.y, r if nombre in lab3d.BALONES else 0.5), 2 * r if nombre in lab3d.BALONES else 1.0)
        o["a_cuadro"] = "pie"
    if plan.get("persona"):
        p = P.Personaje("dueno", (-1.15, 0.55, 0), 2.1, mira=0.25, **P.prota())
        if olfatea:
            de_pie(p, 1, frames, fps, 1, 0.4, "jarras")
        else:
            p.dedos_actor, p.cara_actor = {"r": "puno", "l": "puno"}, "risa"
            P.festejar(p, 1 - int(0.75 * fps), frames, fps, 0.0, 1.0, estilo="puno")
        ojos = sitio + Vector((0.5, 0, 1.0))                      # mira a su perro y luego a la cámara
        p.mirada = {f: (ojos.copy(), 1 - _suave(((f - 1) / fps - 1.1) / 0.4)) for f in range(1, frames + 1)}
    arriba = _cifra(plan, 0.0, 4.7, fps, maximo=3.6)
    return {**PLANO_MEDIO, "ancho": 2.4, "toma": 4, "puntos": puntos, "mira_z": max(arriba, 4.4) / 2}


def _riego(plan, frames, fps):
    """«Las riegan después de cada partido para que no se vuele»: la protagonista riega la arcilla con la manguera; el chorro
    sale en arco, cae y deja la arcilla mojada, más oscura. Cuando la voz pregunta «¿pasto, dura o ladrillo?» aparecen las
    tres canchas en chico y ella voltea a verlas. Aquí había un festejo que no tenía que ver con la voz, y la pregunta de las
    tres superficies no tenía imagen (lista del 28 dic, 245)."""
    s = 2.3
    p = P.Personaje("riega", (-1.35, 0.1, 0), s, mira=0.5, **P.prota())
    p.dedos_actor, p.cara_actor = {"r": "agarra", "l": "agarra"}, "sonrisa"
    quien = CUERPO[_actor(p)]
    k = (quien["brazo"] + quien["antebrazo"]) / 0.57
    sc = bpy.context.scene
    al_mundo = Matrix.Rotation(p.mira0, 3, "Z")
    pregunta = 0.58 * frames / fps                         # cuando la voz pasa a «¿pasto, dura o ladrillo?»
    pr = pl = None
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        vaiven = math.sin(2 * math.pi * 0.3 * t)
        ve = _suave((t - pregunta - 0.15) / 0.35) * (1 - _suave((t - pregunta - 1.5) / 0.4))      # voltea a ver las tres canchas
        mano_r = Vector((-0.07 * s + 0.03 * s * vaiven, -0.33 * s * k, 0.21 * s))
        mano_l = Vector((0.13 * s + 0.02 * s * vaiven, -0.2 * s * k, 0.15 * s))
        pr, (hr, cr) = P._brazo_hacia(s, -1, mano_r, pr, polo=(-0.6, 0.5, -0.8))
        pl, (hl, cl) = P._brazo_hacia(s, 1, mano_l, pl, polo=(0.7, 0.5, -0.7))
        p.pose(f, mira=p.mira0, eul_hombro_r=hr, eul_codo_r=cr, eul_hombro_l=hl, eul_codo_l=cl, gira=7 * vaiven,
               inclina=4 + 1.5 * math.sin(2 * math.pi * 0.4 * t), ladea=1.5 * vaiven,
               cabeza=(13 - 4 * vaiven) * (1 - ve) - 16 * ve, cabeza_gira=(12 * vaiven - 6) * (1 - ve) - 34 * ve,
               **_apoyo(p, t, 1, 0.4, paso=1.4))
    # la boquilla va en la mano derecha y apunta a donde riega; la manguera baja al piso y se va por detrás
    laton = E.material("lab_laton", (0.72, 0.5, 0.16), 0.3, 0.8)
    goma = E.material("lab_manguera", (0.05, 0.3, 0.12), 0.55)
    bpy.ops.mesh.primitive_cone_add(radius1=0.05, radius2=0.032, depth=0.42, vertices=20)
    boquilla = S._pon(bpy.context.object, "boquilla", laton)
    boquilla.rotation_mode = "QUATERNION"
    G = N.T.G
    rapidez, salidas = 6.1, {}
    for f in range(1, frames + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        t = (f - 1) / fps
        mano = p.j["mano_r"].matrix_world.translation.copy()
        rumbo = (al_mundo @ Matrix.Rotation(0.3 * math.sin(2 * math.pi * 0.3 * t) - 0.1, 3, "Z") @ Vector((0.15, -0.88, 0.45))).normalized()
        boquilla.location = mano + rumbo * 0.2
        boquilla.rotation_quaternion = rumbo.to_track_quat("Z", "Y")
        boquilla.keyframe_insert("location", frame=f)
        boquilla.keyframe_insert("rotation_quaternion", frame=f)
        salidas[f] = (mano + rumbo * 0.42, rumbo)
    sc.frame_set(1)
    mano0 = salidas[1][0] - salidas[1][1] * 0.45
    atras = al_mundo @ Vector((0.0, 1.0, 0.0))
    ruta = [mano0, mano0 + atras * 0.35 + Vector((0, 0, -0.5)), mano0 + atras * 0.75 + Vector((0, 0, -1.5)),
            Vector((mano0.x + atras.x * 1.0, mano0.y + atras.y * 1.0, 0.07))]
    ruta += [Vector((ruta[-1].x - 0.9 * q, ruta[-1].y + 0.5 * q + 0.45 * math.sin(1.3 * q), 0.07)) for q in range(1, 12)]
    suave = [ruta[0]] + [(ruta[i - 1] + ruta[i] * 2 + ruta[i + 1]) / 4 for i in range(1, len(ruta) - 1)] + [ruta[-1]]
    M._cuerda(suave, 0.055, goma)["sin_choque"] = 1
    # el agua: gotas que salen de la boquilla y caen con la gravedad del mundo; donde caen, la arcilla se oscurece
    agua = E.material("lab_agua", (0.72, 0.9, 1.0), 0.12, emision=0.5)
    vida, por_cuadro, caen = 22, 2, []
    gotas = []
    for _ in range(vida * por_cuadro):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0)
        gotas.append(S._pon(bpy.context.object, "gota", agua))
    rnd = random.Random(4)
    for sale in range(1 - vida, frames + 1):
        boca, rumbo = salidas[max(1, sale)]
        for j in range(por_cuadro):
            g = gotas[(sale % vida) * por_cuadro + j]
            v = rumbo * rapidez * rnd.uniform(0.93, 1.06) + Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), rnd.uniform(-0.2, 0.2)))
            tam = rnd.uniform(0.035, 0.06)
            for q in range(vida):
                f = sale + q
                if not 1 <= f <= frames:
                    continue
                u = (q + j / por_cuadro) / fps
                pos = boca + v * u + Vector((0, 0, -G / 2 * u * u))
                cayo = pos.z <= 0.03
                if cayo and not any(c[0] == sale and c[2] == j for c in caen):
                    caen.append((sale, Vector((pos.x, pos.y, 0.0)), j, f))
                g.location = pos if not cayo else Vector((pos.x, pos.y, 0.03))
                g.scale = (0.0, 0.0, 0.0) if q in (0, vida - 1) or cayo else (tam, tam, tam * (1.0 + 0.9 * min(1.0, u * 3)))
                g.keyframe_insert("location", frame=f)
                g.keyframe_insert("scale", frame=f)
    mojado = N._translucido("lab_mojado", (0.2, 0.045, 0.02), 0.42)
    puestos = []
    for sale, punto, j, f in caen:
        if j or any((punto - q).length < 0.42 for q in puestos):
            continue
        puestos.append(punto)
        bpy.ops.mesh.primitive_circle_add(radius=1.0, vertices=20, fill_type="NGON", location=(punto.x, punto.y, 0.012 + 0.0004 * len(puestos)))
        o = S._pon(bpy.context.object, "mojado", mojado)
        o.visible_shadow = False
        o.rotation_euler.z = rnd.uniform(0, 3)
        for cuadro, tam in ((max(1, f), 0.02), (max(1, f) + int(0.5 * fps), rnd.uniform(0.5, 0.72))):
            o.scale = (tam, tam * rnd.uniform(0.7, 0.95), 1)
            o.keyframe_insert("scale", frame=cuadro)
    if puestos:
        r_ver = [(tuple(q), "pie") for q in puestos]
    else:
        r_ver = []
    # «¿pasto, dura o ladrillo?»: las tres canchas en chico, arriba, del color de cada una
    antes = N.SUPERFICIE[0]
    f0 = int(pregunta * fps)
    for i, sup in enumerate(("pasto", "dura", "arcilla")):
        img = N.pintar_cancha(E.TEX / f"cancha_chica_{sup}.png", sup)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(-1.55 + 1.55 * i + 0.3, 0.6, 5.75), rotation=(math.radians(90), 0, 0))
        o = S._pon(bpy.context.object, "muestra_cancha", E.material(f"lab_muestra_{sup}", (0.9, 0.9, 0.9), 0.7, imagen=img))
        o.scale = (1.25, 1.25 * N.PISO_LARGO / N.PISO_ANCHO, 1)
        o["texto"], o["caja"] = 1, (-0.63, 0.63, -1.15, 1.15)
        E.aparecer(o, f0 + 5 * i, fps, giro=False)
    N.SUPERFICIE[0] = antes
    return {**PLANO_MEDIO, "ancho": 2.4, "toma": 4, "mira_z": 3.0, "ver": r_ver, "cifra_lista": True}


def de_pie(p, f0: int, f1: int, fps: int, hacia: float, fase: float = 0.0, pose: str = "jarras", tablero: Vector | None = None) -> None:
    """Parado junto a otro, con el peso en una pierna. `pose` dice qué hacen los brazos: «jarras» (las manos en la cintura),
    «suelto» (cuelgan relajados) o «senala» (señala el `tablero` y luego lo explica). Con `tablero`, los dos empiezan
    mirándolo; después se voltea a ver al de junto (`hacia`: 1 a la derecha del cuadro, -1 a la izquierda) con todo el
    cuerpo, no solo con la cabeza, y al final mira a la cámara. Antes los dos compartían la misma pose, de frente y con las
    manos en la cintura, y solo giraban la cabeza (lista del 28 dic: L44, L49, 21, 113 y 121)."""
    s = p.s
    previo = {"l": None, "r": None}
    peso = 1 if hacia > 0 else -1                   # el peso, en la pierna de afuera: la cadera se abre hacia el otro
    if pose == "senala":
        senalar(p, f0, f1, fps, tablero, peso=peso, abre=0.12)
        return
    p.dedos_actor = {"l": "puno", "r": "puno"} if pose == "jarras" else {"l": "relajada", "r": "relajada"}
    p.cara_actor = "amable"
    if pose == "jarras":                # los puños van apoyados en la cadera: qué tan puesta va la pose en cada cuadro, para
        p.apoyadas = {"l": {}, "r": {}}     # que quien lo actúa los arrime a la suya (`actuacion_lab3d.despegar`)
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps
        e = _suave((t - 0.15 - 0.2 * fase) / 0.5)
        if pose == "jarras":
            p.apoyadas["l"][f] = p.apoyadas["r"][f] = e
        sube = (1 - _suave((t - 1.15 - 0.2 * fase) / 0.4)) if tablero is not None else 0.0          # mira el marcador
        # mira al de junto, asiente y regresa a la cámara; en las escenas largas lo repite cada tres segundos y medio (con
        # una sola vez, del segundo cuatro en adelante se quedaba quieto: ESCENA_QUIETA en el control de toda la cola)
        vueltas = [t - 0.3 * fase - 3.6 * j for j in range(4)]
        ve = max(_suave((v - 1.5) / 0.45) * (1 - _suave((v - 3.3) / 0.45)) for v in vueltas)
        asiente = sum(math.exp(-((v - 2.5) / 0.22) ** 2) for v in vueltas)
        respira = math.sin(2 * math.pi * 0.4 * t + fase)
        inclina, ladea = 1.5 * respira + 1.5 * asiente, peso * 2.2 + 0.6 * respira
        gira = hacia * (4 + 13 * ve + 4 * sube)
        kw = {}
        for lado, sx in (("l", 1), ("r", -1)):
            if pose == "jarras":            # la mano descansa en su punto de la cadera; el torso respira y voltea encima
                x, y, z = cuerpo(p)["cintura"]
                cintura = Vector(manos_lab3d.visto_del_torso((sx * x * s, y * s, z * s), inclina, ladea, gira))
                previo[lado], (kw[f"eul_hombro_{lado}"], kw[f"eul_codo_{lado}"]) = P._brazo_hacia(
                    s, sx, Vector((sx * 0.30 * s, -0.02 * s, -0.03 * s)).lerp(cintura, e), previo[lado], polo=(sx, 0.35, -0.1))
            else:               # los brazos cuelgan a los lados, un poco abiertos: al frente parecía taparse con las manos
                kw.update(_colgando(s, sx, t, fase + (0.0 if sx > 0 else 1.1)))
                kw[f"brazo_{lado}"] -= 6.0
                kw[f"abre_{lado}"] = 12.0
        arriba = -math.degrees(math.atan2(tablero.z - 0.9 * 1.8 * s, 2.4)) * 0.5 if tablero is not None else 0.0
        p.pose(f, mira=p.mira0, cabeza=arriba * sube + (2 - 3 * ve) * (1 - sube) + 5 * asiente + 1.2 * respira,
               cabeza_gira=hacia * (10 * sube + 22 * ve - 4 * (1 - ve) * (1 - sube)),
               inclina=inclina, ladea=ladea, gira=gira, **_apoyo(p, t, peso, fase), **kw)


def _juntos(plan, deporte, frames, fps):
    """El protagonista y su rival (o `acompana`) de pie, de cuerpo entero, con el balón entre los dos. Cada uno con su pose:
    el protagonista con las manos en la cintura (o señalando el marcador, si la escena lo trae) y el otro con los brazos
    sueltos, un paso atrás y medio vuelto hacia él."""
    x = 1.02
    con_tablero = bool(plan.get("marcador"))
    arriba = _cifra(plan, 0.0, 4.9 if con_tablero else 4.7, fps, maximo=3.9, y=0.15)      # a la hondura de los dos
    tablero = Vector((0.0, 0.15, (4.9 + arriba) / 2)) if con_tablero else None
    for i, (sx, quien) in enumerate(((-1, P.prota()), (1, P.otro(1)))):
        p = P.Personaje(f"juntos{i}", (sx * (x + 0.06 * i), 0.3 * i, 0), 2.1 - 0.06 * i, mira=sx * -(0.2 + 0.16 * i), **quien)
        de_pie(p, 1, frames, fps, -sx, 1.3 * i, ("senala" if con_tablero else "jarras") if i == 0 else "suelto", tablero)
    puntos = _marco(-1.95, 2.0, 0.05, 4.1)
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
    if con_tablero and deporte == "futbol":
        _en_la_cancha(frames, fps)
    return {**PLANO_MEDIO, "ancho": 2.4, "toma": 4, "puntos": puntos, "mira_z": (0.05 + arriba) / 2}


def _en_la_cancha(frames: int, fps: int) -> None:
    """El partido sigue: un compañero y un rival llegan a los lados del marcador y se quedan viendo la jugada. Con solo
    dos personas en todo el campo no se entendía que se jugaba un partido (lista del 28 dic, 127)."""
    for i, (suyo, desde, hasta, tarda) in enumerate(lab3d.EN_LA_CANCHA):
        a, b = Vector((*desde, 0)), Vector((*hasta, 0))
        mira = math.atan2((b - a).y, (b - a).x) + math.pi / 2
        p = P.Personaje(f"cancha{i}", tuple(a), 2.05, mira=mira, **(P.prota() if suyo else P.otro(1)))
        p.de_fondo = True
        p.dedos_actor, p.cara_actor = {"l": "relajada", "r": "relajada"}, "atento"
        llega = min(frames, 1 + round(tarda * fps))
        P.correr(p, 1, llega, fps, a, b, frenar=True, fase=0.9 * i)
        if llega < frames:
            P.parado(p, llega + 1, frames, fps, mira=mira)


def _senala(plan, deporte, frames, fps, en_mesa=False):
    """Señala lo que dice la voz: el objeto en su columna, la cifra, o los dos (la cifra arriba de todo). La cifra va
    arriba y la persona debajo, de la rodilla para arriba: al lado, cada uno ocupaba la mitad del ancho y salía chico."""
    nombre = plan.get("objeto")
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    capas = en_mesa and plan.get("aparato") == "capas"
    ladrillo = not nombre and plan.get("aparato") == "ladrillo"
    p = P.Personaje("senala", (-0.55 if capas else -1.3 if nombre or ladrillo else -0.7, 0.0, 0), 2.3, **P.prota())
    arriba = 4.4
    if nombre:
        chica = nombre in PELOTAS and not en_mesa
        base, alto = (1.6, PELOTA_CHICA) if chica else (1.0, ALTO_CHICO.get(nombre, 1.0 if nombre in lab3d.BALONES else 1.5))
        if en_mesa:
            # el bloque de capas es lo que se explica: va a la altura de la mano, en una mesa más alta, y completo en el
            # cuadro (salía cortado por la orilla y arrinconado abajo: L22 y 70)
            base = 1.55 if capas else 1.0
            S.mesa(1.55, -0.35, base, 2.5, 1.3)
            for q in bpy.data.objects:
                if q.name.split(".")[0] == "mesa":
                    q["a_cuadro"] = "pie"
            if capas:
                base = S.capas(1.5, -0.4, base)
            if nombre in PELOTAS:
                alto = PELOTA_CHICA
        else:
            pedestal(1.4, -0.4, base, 0.3 if chica else 0.7)
        o, _ = sobre(nombre, 1.5 if capas else 1.4, -0.4, base, alto)
        E.aparecer(o, int(0.2 * fps), fps)
        girar(o, frames, plano=nombre in PLANOS)
        o["a_cuadro"] = "objeto"
        # a qué apunta: a la capa blanca del bloque, por su cara de enfrente (la mano quedaba sobre el marco del pizarrón y
        # no se sabía qué señalaba: L24, 60 y 202); o al objeto de la columna
        objetivo = Vector((0.72, -0.95, base - 0.2)) if capas else Vector((1.4, -0.4, base + 0.4 + alto / 2))
        if con_cifra and en_mesa:
            arriba = _cifra(plan, 0.0, 4.75, fps, maximo=3.8)
        elif con_cifra:                # junto al pedestal: a la hondura de quien señala y con aire sobre su coronilla
            arriba = _cifra(plan, 0.0, CIFRA_SOBRE_OBJETO, fps, maximo=3.8, y=0.0)
        marco = [] if en_mesa else _marco(-2.0, 2.05, 0.5, 4.4)
    elif ladrillo and con_cifra:                   # lo que se mide, en su columna, y la medida arriba
        pedestal(1.4, -0.4, 1.9, 0.78)
        alto = S.ladrillo_molido(1.4, -0.4, 1.9)
        arriba = _cifra(plan, 0.0, CIFRA_SOBRE_OBJETO, fps, maximo=3.2, y=0.0)
        objetivo, marco = Vector((1.4, -0.4, alto + 0.1)), _marco(-2.0, 2.15, 0.5, 4.4)
    elif con_cifra:
        # con la portería al fondo la cámara se aleja para verla entera: el número sube para no quedar pegado a la cabeza
        piso = 5.7 if habla_ante_la_porteria(plan, deporte) else 5.0
        if plan.get("marcador"):                   # el tablero cuelga más abajo que su número: al alejarse la cámara le
            piso += 0.35                           # quedaba pegado al pelo (NUMERO_PEGADO_A_LA_CABEZA, control del 28 dic)
        arriba = _cifra(plan, 0.15, piso, fps, maximo=3.8)
        objetivo = Vector((0.95, 0.2, piso))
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
    senalar(p, 1, frames, fps, objetivo, balon=radio, muestra="poquito" if lab3d.medida_chica(plan.get("cifra")) else "relajada")
    if plan.get("lugar") == "tenis" and nombre != "raqueta":      # y quien habla de tenis, su raqueta
        con = "r" if objetivo.x > p.raiz.location.x else "l"
        N.al_lado(p, frames, con)
        marco.append((p.raiz.location.x + (1.45 if con == "l" else -1.45), -0.3, 1.1))      # hasta la punta del aro
    if radio:                       # quien habla de fútbol lleva su balón bajo el brazo que no señala
        otro = "r" if objetivo.x > p.raiz.location.x else "l"
        p.dedos_actor = {k: v for k, v in p.dedos_actor.items() if k != otro}
        ruta = A.al_costado(p, 1, frames, otro, radio, cuerpo(p))
        o = objeto3d(plan["balon"], tuple(ruta[1][0]), radio * 2) if plan.get("balon") in GRANDES else E.balon(deporte, tuple(ruta[1][0]), radio)[0]
        o["en_mano"] = p.raiz.name.removesuffix("_raiz")
        p.agarre["balon"] = o.name
        A.llevar(o, ruta)
    r = {**PLANO_MEDIO, "ancho": 2.0, "toma": 4, "puntos": marco, "mira_z": ((marco[0][2] if marco else 0.5) + arriba) / 2}
    if plan.get("fuera") and not en_mesa:
        lejos = habla_ante_la_porteria(plan, deporte)
        r["ver"] = se_va(frames, fps, (3.4, 5.5) if lejos else (3.3, 2.6), (5.6, 13.5) if lejos else (5.4, 6.6))
    return r


def se_va(frames: int, fps: int, desde: tuple, hasta: tuple) -> list:
    """«…y Argelia quedó fuera»: al fondo, un jugador del equipo que la voz deja fuera se va caminando despacio, de espaldas,
    con la cabeza baja y los hombros caídos. La consecuencia no tenía imagen: solo se veía a quien señalaba la cifra (lista
    del 28 dic, 256). Su uniforme es el del equipo eliminado (lab3d.fichas lo pone de rival). Regresa lo que la cámara debe
    ver de él."""
    a, b = Vector((*desde, 0)), Vector((*hasta, 0))
    d = b - a
    p = P.Personaje("eliminado", tuple(a), 2.1, mira=math.atan2(d.y, d.x) + math.pi / 2, **P.otro(1))
    p.de_fondo = True
    p.dedos_actor, p.cara_actor = {"l": "relajada", "r": "relajada"}, "triste"       # se va eliminado: no sonríe (28)
    rapidez, fase = d.length / max(0.1, frames / fps), 0.0
    cadencia, zancada, _ = N.T.zancada(max(rapidez, 0.05), p.s)
    for f in range(1, frames + 1):
        fase += 2 * math.pi * cadencia / fps
        P.paso(p, f, a.lerp(b, (f - 1) / max(1, frames - 1)), p.mira0, fase, zancada, False)
        p.cabeza.rotation_euler.x, p.torso.rotation_euler.x = math.radians(27), math.radians(9)
        for lado in "lr":                            # los brazos cuelgan casi quietos: no va braceando
            p.j[f"hombro_{lado}"].rotation_euler.x *= 0.35
        for o in (p.cabeza, p.torso, p.j["hombro_l"], p.j["hombro_r"]):
            o.keyframe_insert("rotation_euler", frame=f)
    p.base = b
    return [((q.x, q.y, z), "marco") for q in (a, b) for z in (0.3, 3.6)]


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
    ruta = A.sostener(p, corte + 1, frames, fps, (0.0, -0.2), radio, cuerpo(p))
    o = objeto3d(nombre, tuple(ruta[corte + 1][0]), radio * 2)
    o["en_mano"] = "presenta"
    A.llevar(o, ruta)
    F.solo_en([o], corte + 1, frames)
    bpy.context.scene["sin_cara"] = 1                        # la primera mitad son los pies, a propósito
    pies, c = Vector((0.0, -0.45, 0.5)), Vector((0.0, -0.2, 3.0))
    return {**_marco_presenta(plan, fps), "tomas": [
        (1, corte, pies + Vector((1.5, -3.6, 0.0)), pies + Vector((0.7, -3.3, -0.15)), pies, pies + Vector((0, 0, 0.05)), 62),
        (corte + 1, frames, c + Vector((0.5, -6.0, -0.2)), c + Vector((-0.2, -5.3, 0.0)), c, c, 32)]}


def _tiro(plan, frames, fps):
    """El tiro de fútbol: con portería, contado en varias tomas (futbol_lab3d.tiro); con una cifra, el puro golpe y el
    número arriba."""
    if (plan.get("porteria") or plan.get("desde")) and not (plan.get("cifra") or {}).get("valor"):
        def con_balon(p, f0, f1):
            ruta = A.sostener(p, f0, f1, fps, (-0.75, 0.1), F.R_BALON, cuerpo(p))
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
    radio = 0.36 if nombre in ANCHO and nombre != "cronometro" else 0.3 if nombre in ("medalla", "balon_americano") else 0.25 if nombre == "cronometro" else 0.22
    sitio = (0.0, -0.2)
    p = P.Personaje("presenta", (*sitio, 0), 2.3, mira=0.0, **P.prota())
    if nombre in T.MANO:                       # una copa se agarra de su base o de la panza, no del centro
        return _con_copa(p, plan, nombre, sitio, frames, fps)
    if nombre in GRANDES:
        radio = GRANDES[nombre]
        p.cara_actor = "amable"
        ruta = A.sostener(p, 1, frames, fps, sitio, radio, cuerpo(p))
        o = objeto3d(nombre, tuple(ruta[1][0]), radio * 2)
        o["en_mano"] = "presenta"
        A.llevar(o, ruta)
        return _marco_presenta(plan, fps)
    if nombre in pelota_lab3d.EN_LA_MANO:            # la que cabe en una mano, en la palma y a la altura del pecho (SM, 31 dic)
        radio = pelota_lab3d.EN_LA_MANO[nombre]
        p.cara_actor = "amable"
        ruta = pelota_lab3d.en_una_mano(p, 1, frames, fps, sitio, radio * pelota_lab3d.ACOSTADO.get(nombre, 1.0))
        o = objeto3d(nombre, tuple(ruta[1][0]), radio * 2)
        o["en_mano"], o.rotation_mode = "presenta", "XYZ"
        for f in range(1, frames + 1):
            o.location, o.rotation_euler = ruta[f]
            if nombre in pelota_lab3d.ACOSTADO:
                o.rotation_euler = (0.0, 0.0, o.rotation_euler.y)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
        return _marco_presenta(plan, fps)
    p.cara_actor = "amable"
    o = medalla_suelta((0.0, 0.0, 0.0), radio, liston=False) if nombre == "medalla" \
        else objeto3d(nombre, (0.0, 0.0, 0.0), radio * 2 / ANCHO.get(nombre, 1.0))
    bpy.context.view_layer.update()
    if nombre in POR_LA_ORILLA or nombre.startswith("playera_"):
        pelota_lab3d.por_las_orillas(p, o, frames, fps, sitio, 0.55 * radio if nombre in REDONDAS else 0.0)
    else:
        pelota_lab3d.en_las_dos_manos(p, o, frames, fps, sitio)
    return _marco_presenta(plan, fps)


POR_LA_ORILLA = {"medalla", "cronometro", "camiseta_amarilla", "camiseta_lunares", "periodico"}      # lo plano que se enseña con una mano en cada orilla
REDONDAS = {"medalla", "cronometro"}      # y a estas, por abajo de su centro, para no taparles la cara


def _con_copa(p, plan, nombre: str, sitio, frames: int, fps: int) -> dict:
    """La copa de verdad en las dos manos, a la altura del pecho y sin tapar la cara: se mece un poco para que el metal brille."""
    alto, sube = T.MANO[nombre]
    alto *= pelota_lab3d.cabe(p, sube * alto, alto / 2)
    p.cara_actor = "sonrisa"
    pelota_lab3d.en_las_dos_manos(p, objeto3d(nombre, (0.0, 0.0, 0.0), alto), frames, fps, sitio, sube * alto, alto / 2)
    return _marco_presenta(plan, fps)


def _imprenta(plan, frames, fps):
    """En la imprenta, con la rotativa andando, el protagonista enseña la primera plana: el titular se lee y la foto dice de
    qué se trata."""
    T.imprenta(frames, fps, plan.get("portada"))
    sitio, alto = (0.0, -0.5), 1.9
    p = P.Personaje("presenta", (*sitio, 0), 2.3, mira=0.0, **P.prota())
    p.cara_actor = "amable"
    pelota_lab3d.por_las_orillas(p, objeto3d("periodico", (0.0, 0.0, 0.0), alto), frames, fps, sitio)
    enfocar((0.0, -1.2, 2.8))
    arriba = _cifra(plan, 0.0, 5.1, fps, maximo=3.2)
    return {**PLANO_MEDIO, "ancho": 1.4, "toma": 4, "mira_z": max(3.0, (1.35 + arriba) / 2), "puntos": _marco(-1.25, 1.25, 1.35, 4.75, -0.9)}


GRANDES = {"balon": 0.3, "balon_cafe": 0.3, "balon_azteca": 0.3, "balon_tango": 0.3, "balon_voleibol": 0.29, "balon_basquet": 0.33, "balon_tricolor": 0.33}     # balones de dos manos, de su tamaño


def _marco_presenta(plan, fps):
    con_cifra = bool((plan.get("cifra") or {}).get("valor"))
    # sin palabra debajo, el número y el título bajaban hasta la frente de quien habla
    # (y con la palabra arriba del número, tampoco queda renglón entre la cabeza y la cifra)
    # el 4.75 de antes dejaba la palabra a 0.09 de la coronilla de Snow: «METROS» le tapaba la frente a Naismith (092, 29 dic)
    arriba = _cifra(plan, 0.0, CIFRA_SOBRE_OBJETO if plan.get("palabra") and not plan.get("palabra_arriba") else 5.9, fps, maximo=3.4, y=0.0)
    # de cerca: plano medio, cortado a medio muslo (de cuerpo entero el balón se perdía, y el corte de antes caía justo en
    # las rodillas: L58 y 186)
    return {**PLANO_MEDIO, "ancho": 1.3, "toma": 4, "mira_z": (1.9 + arriba) / 2 if con_cifra else 3.4, "plano": "medio",
            "puntos": _marco(-1.1, 1.1, 1.9 if con_cifra else 2.0, 4.9, -0.2)}


def _comparacion(plan, frames, fps):
    """Dos barras del tamaño de su dato, con el número arriba y lo que es cada una (el año) al frente; el protagonista
    señala la mayor. La unidad va una sola vez, arriba de las dos."""
    items = (plan.get("items") or [])[:2]
    valores = [float(str(i["valor"]).replace(",", "")) for i in items]
    if len(items) < 2 or max(valores) <= 0:
        return None
    ancho, tope = 1.12, 3.3
    p = P.Personaje("compara", (-1.72, 0.0, 0), 2.1, **P.prota())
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
    senalar(p, 1, frames, fps, Vector((0.12 + 1.3 * mayor, 0.0, altos[mayor] + 0.3)), lado="l", estira=0.72)
    r = {**PLANO_MEDIO, "ancho": 2.0, "toma": 4, "puntos": _marco(-2.22, 2.0, 0.25, 4.0), "mira_z": 2.6}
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
