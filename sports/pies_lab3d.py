"""Los pies de quien actúa en el laboratorio 3D (ver sports/lab3d.py y sports/talla_lab3d.py): que pise el piso con su suela.

Fila 105 de la lista del 28 dic («Los zapatos del futbolista parecen penetrar el terreno»), medida el 30 dic con las mallas
de los dos actores, cada 6 cuadros, en 15 escenas de 7 deportes: la suela bajaba del piso de 56 a 196 mm de la persona en
todas (y quien va en bici llevaba el zapato hundido en el pedal). Tres causas, las tres en el doblaje de producción
(`actor3d.Actor`), que aquí no se toca:

- `_contactos` pone el tobillo de quien actúa donde el del muñeco, a 3 centésimas de su alto sobre el piso, y su zapato
  mide de 76 a 84 mm del tobillo a la suela.
- el pie del actor alto no gira: `doblar` gira `FK-Foot`, que en su esqueleto es un hueso de ayuda que no mueve la malla
  (al zapato lo mueve `FK-W-Foot`); el pie se le quedaba pegado a la espinilla.
- en la «pose de reposo del muñeco» (`_reposo_muneco`) los dos quedan con la suela inclinada, la punta arriba.

`plantar` envuelve esas tres funciones, solo en el laboratorio (`escena_lab3d._plantar_a_quien_actua`): quien actúa toma su
talla (`talla_lab3d.talla`), el pie que copia al del muñeco es el que mueve el zapato y parte de la suela plana, el tobillo
sube lo que mide su zapato (`talla_lab3d.sube_el_tobillo`) y, contra el piso que se ve bajo cada pie (`piso_bajo`), el pie
se asienta plano aunque el del muñeco vaya ladeado (`talla_lab3d.asienta`; en patines no, se ladea con la cuchilla), la suela
no baja, el pie que flota a ras se posa y los dedos doblan al pararse de puntas (`talla_lab3d.pisa`). `pies_del_muneco` y
`suelas` son lo que miden las reglas PIE_BAJO_EL_PISO (con muñecos, en el control) y ZAPATO_BAJO_EL_PISO y ZAPATO_EN_EL_AIRE
(al vestir).
"""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector

import sports.personaje3d as P
from sports import talla_lab3d

ABAJO = Vector((0.0, 0.0, -1.0))
MUESTRAS = 16                 # cuadros en que se mide la suela de cada quien al vestir


# ---------------------------------------------------------------- el piso

def pisos() -> list:
    """Lo que puede ser el piso bajo un pie en esta escena (`talla_lab3d.es_piso`): las mallas grandes, se vean o no en
    este cuadro. Si salen en el render se mira al pisar, cuadro por cuadro: los cortes entre tomas esconden y enseñan."""
    return [o for o in bpy.context.scene.objects
            if o.type == "MESH" and talla_lab3d.es_piso(o.name, o.dimensions.x, o.dimensions.y)]


def piso_bajo(hay: list, punto, ocultos: bool = False) -> float | None:
    """La altura del piso que se ve bajo `punto` (mundo), en el cuadro en que está la escena: de lo que puede ser piso
    (`pisos`) y sale en el render, lo más alto que un rayo hacia abajo toca en una cara que ve hacia arriba. Va objeto por
    objeto: en el taller la cancha sigue ahí, oculta y a la misma altura que el piso del cuarto, y un solo rayo para toda
    la escena se quedaba a veces en ella. None si no hay piso debajo. Con `ocultos` cuenta también el piso que no sale en
    este cuadro (para lo que va pintado encima de él y sale cuando él). El que no está ni a la vista del programa (la
    cancha de producción bajo la alberca) no tiene malla que medir: no cuenta."""
    dg = bpy.context.evaluated_depsgraph_get()
    punto, alto = Vector(punto), None
    for o in hay:
        if (o.hide_render and not ocultos) or not o.visible_get():
            continue
        al_mundo = o.matrix_world
        al_objeto = al_mundo.inverted()
        toca, donde, normal, _ = o.ray_cast(al_objeto @ punto, (al_objeto.to_3x3() @ ABAJO).normalized(), depsgraph=dg)
        if not toca:
            continue
        arriba = (al_objeto.to_3x3().transposed() @ normal).normalized().z       # la cara, vista en el mundo
        z = (al_mundo @ donde).z
        if arriba >= talla_lab3d.PISO_VE_ARRIBA and (alto is None or z > alto):
            alto = z
    return alto


# ---------------------------------------------------------------- el doblaje

class _Tobillo:
    """El tobillo del muñeco, girado como va el pie de quien lo actúa y corrido a donde va su tobillo: lo que `_contactos`
    lee de una articulación."""

    def __init__(self, girado: Matrix, donde: Vector):
        self.matrix_world = girado.copy()
        self.matrix_world.translation = donde


def _mueve_el_zapato(act, lado: str) -> str:
    """El hueso que mueve el zapato de ese lado: `FK-W-Foot` en el esqueleto del actor alto (su `FK-Foot` cuelga de él y
    no mueve la malla: girarlo 20 grados no movía el zapato ni una décima de mm, medido el 30 dic) y `FK-Foot` en el de
    Rain."""
    return f"FK-W-Foot.{lado}" if f"FK-W-Foot.{lado}" in act.rig.pose.bones else f"FK-Foot.{lado}"


def plantar(clase) -> None:
    """Envuelve el doblaje de `clase` (`actor3d.Actor`) para que quien actúa pise con su suela. Una sola vez; quien no
    tiene medidas en `talla_lab3d.PIE_DE` se dobla como siempre."""
    if getattr(clase, "plantada", False):
        return
    doblar, reposo_muneco, contactos = clase.doblar, clase._reposo_muneco, clase._contactos

    def doblar_a_su_talla(self, p, frames, cara: str = "sonrisa") -> None:
        quien = talla_lab3d.quien_pisa(self.nombre, P.ROPA)
        if quien not in talla_lab3d.PIE_DE:
            return doblar(self, p, frames, cara)
        # el pie que copia al del muñeco es el que mueve el zapato: se cambia en las listas de este actor, no en la clase
        cambia = {f"FK-Foot.{lado}": _mueve_el_zapato(self, lado) for lado in "LR"}
        self.MAPA = [(cambia.get(h, h), de) for h, de in clase.MAPA]
        self.NIVELES = [[cambia.get(h, h) for h in nivel] for nivel in clase.NIVELES]
        self.MIEMBROS = [tuple(cambia.get(h, h) for h in miembro) for miembro in clase.MIEMBROS]
        self.pisa, self.muneco, self.pisos, self.alzas = quien, p, pisos(), []
        pierna = (p.muslo_l + p.pierna_l) / p.s
        # producción le da la talla por lo que su pierna mide en el mundo con la que ya trae puesta: la que lleva anotada
        # (`self.s`) se multiplica aquí sin ponérsela, y su cuenta sale multiplicada por lo mismo
        self.s *= talla_lab3d.talla(quien, pierna)
        doblar(self, p, frames, cara)
        debe = talla_lab3d.escala(quien, p.s, pierna)
        if abs(self.s - debe) > 0.002 * debe:
            print(f"   ✗ TALLA_FUERA_DE_MEDIDA {self.nombre}: quedó en {self.s:.4f} por metro y debía quedar en {debe:.4f}", flush=True)

    def reposo_de_suela_plana(self) -> dict:
        reposo = reposo_muneco(self)
        if getattr(self, "pisa", None) is None:
            return reposo
        for lado in "LR":                                   # el pie, como está en el reposo del esqueleto: ahí la suela es plana
            mueve = self.rig.pose.bones[_mueve_el_zapato(self, lado)]
            dedos = self.pb[f"FK-Toe.{lado}"].bone
            d = dedos.tail_local - dedos.head_local
            giro = math.atan2(d.x, -d.y) - math.radians(6 if lado == "L" else -6)       # la punta, 6 grados hacia afuera
            reposo[mueve.name] = (Matrix.Rotation(-giro, 3, "Z") @ mueve.bone.matrix_local.to_3x3().normalized()).to_quaternion()
        return reposo

    def contactos_con_suela(self, piezas: dict, reposo: dict, inv, f: int) -> None:
        quien = getattr(self, "pisa", None)
        if quien is None:
            return contactos(self, piezas, reposo, inv, f)
        sube = talla_lab3d.sube_el_tobillo(quien, self.s, self.muneco.s)
        suyas, doblan = dict(piezas), {}
        en_patines = getattr(self.muneco, "con_patines", False)
        for lado in "lr":
            m = piezas[f"tobillo_{lado}"].matrix_world
            giro = m.to_3x3().normalized()
            frente, arriba = -giro.col[1], giro.col[2]
            tobillo = m.translation + arriba * sube
            piso = piso_bajo(self.pisos, tobillo)
            # en el piso el pie se asienta: gira sobre su largo, del empeine que trae el muñeco (ladeado como su pierna) al
            # plano. En patines no, ni se posa: la cuchilla cuelga del tobillo del muñeco y el zapato va sobre ella y con su ladeo
            plano = arriba if en_patines else Vector(talla_lab3d.asienta(quien, self.s, tuple(tobillo), tuple(frente), tuple(arriba), piso))
            asentado = arriba.rotation_difference(plano).to_matrix().to_4x4() @ m
            alza, doblan[lado] = talla_lab3d.pisa(quien, self.s, tuple(tobillo), tuple(frente), tuple(plano), piso, posa=not en_patines)
            suyas[f"tobillo_{lado}"] = _Tobillo(asentado, tobillo + Vector((0.0, 0.0, alza)))
            self.alzas.append(alza)
        contactos(self, suyas, reposo, inv, f)
        for lado, grados in doblan.items():                 # los dedos doblan hacia el empeine: hacia donde ve su eje z
            dedos = self.pb[f"FK-Toe.{lado.upper()}"]
            hacia_arriba = 1.0 if dedos.bone.matrix_local.col[2].z > 0 else -1.0
            dedos.rotation_mode = "XYZ"
            dedos.rotation_euler = (hacia_arriba * math.radians(grados), 0.0, 0.0)
            dedos.keyframe_insert("rotation_euler", frame=f)

    clase.doblar, clase._reposo_muneco, clase._contactos = doblar_a_su_talla, reposo_de_suela_plana, contactos_con_suela
    clase.plantada = True


# ---------------------------------------------------------------- lo que miden las reglas

def pies_del_muneco(p, hay: list) -> list:
    """`[(lado, lo que ese pie del muñeco baja del piso que se ve, en altos suyos)]` en el cuadro en que está la escena
    (negativo: en el aire). Lo que mide PIE_BAJO_EL_PISO; sin piso debajo no hay lectura."""
    out = []
    for lado in "lr":
        tobillo = p.j[f"tobillo_{lado}"]
        pie = next((o for o in tobillo.children if o.type == "MESH" and "_pie_" in o.name), None)
        piso = piso_bajo(hay, tobillo.matrix_world.translation)
        if pie is None or piso is None:
            continue
        bajo = min((pie.matrix_world @ v.co).z for v in pie.data.vertices)
        out.append((lado, (piso - bajo) / p.s))
    return out


def _calzado(act) -> list:
    """Las mallas con que pisa: sus zapatos, si salen en el render; si no (quien nada), la piel."""
    zapatos = [o for o in act.mallas if "shoe" in o.name.lower() and "deformer" not in o.name.lower() and not o.hide_render]
    return zapatos or [o for o in (act.malla("body"),) if o is not None and not o.hide_render]


def suelas(act, p, cuadros: list) -> list:
    """`[(cuadro, lado, lo que la suela de quien actúa baja del piso que se ve en metros suyos, ¿el muñeco tiene ese pie
    en el piso?)]` en `MUESTRAS` de los cuadros que se visten: lo que miden ZAPATO_BAJO_EL_PISO y ZAPATO_EN_EL_AIRE. La
    suela es lo más bajo de la malla de su calzado en la mitad del cuerpo de cada pie, del tobillo para abajo: la malla ya
    doblada y sin subdividir (subdividida queda apenas por dentro de esta). El pie del muñeco está en el piso si lo más
    bajo de su malla lo toca (`talla_lab3d.TOCA`): plano, de puntas o ladeado. Mientras se mide, las mallas del calzado y
    las que las deforman se evalúan; al terminar quedan como estaban."""
    sc = bpy.context.scene
    hay = getattr(act, "pisos", None) or pisos()
    calza = _calzado(act)
    evaluar = calza + [o for o in act.mallas if "shoe" in o.name.lower() and o not in calza]
    antes = [(o, o.hide_viewport, [(m, m.show_viewport) for m in o.modifiers]) for o in evaluar]
    for o in evaluar:
        o.hide_viewport = False
        for m in o.modifiers:
            m.show_viewport = m.show_render and m.type != "SUBSURF"
    out, cuadro0 = [], sc.frame_current
    paso = max(1, len(cuadros) // MUESTRAS)
    for f in sorted(cuadros)[::paso]:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        puntos = []
        for o in calza:
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            puntos += [ev.matrix_world @ v.co for v in me.vertices]
            ev.to_mesh_clear()
        tobillos = {lado: act.mundo(f"FK-Foot.{lado.upper()}") for lado in "lr"}
        del_muneco = dict(pies_del_muneco(p, hay))
        for lado, otro in (("l", "r"), ("r", "l")):
            suyos = [q.z for q in puntos if q.z < tobillos[lado].z + 0.02 * act.s
                     and (q - tobillos[lado]).length < min((q - tobillos[otro]).length, 0.3 * act.s)]
            piso = piso_bajo(hay, p.j[f"tobillo_{lado}"].matrix_world.translation)
            if not suyos or piso is None or lado not in del_muneco:
                continue
            out.append((f, lado, (piso - min(suyos)) / act.s, del_muneco[lado] >= -talla_lab3d.TOCA))
    for o, escondida, mods in antes:
        o.hide_viewport = escondida
        for m, se_ve in mods:
            m.show_viewport = se_ve
    sc.frame_set(cuadro0)
    return out
