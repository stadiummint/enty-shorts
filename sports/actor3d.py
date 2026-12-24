"""Personajes profesionales de Blender Studio (piel continua, esqueleto CloudRig y cara con controles), en lugar
de los muñecos de cápsulas. Hoy: Rain (© Blender Foundation, CC-BY 4.0, studio.blender.org).

El archivo .blend se descarga una vez (`descargar()`) y se agrega a la escena con `Actor(...)`. Las poses se
dan apuntando huesos FK hacia puntos del mundo (`apuntar`), sin depender de los ejes propios del esqueleto, y la
cara con `cara("sonrisa" | "asombro" | "feliz")`. Necesita Blender 5.2 (el archivo es de esa versión)."""
from __future__ import annotations

import math
import re
import os
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

CREDITO = "Personaje 3D: Rain © Blender Foundation | studio.blender.org (CC-BY 4.0)"  # igual que config.CREDITO_3D
# «playera», «pantalon»… son las terminaciones de los materiales que se tiñen; «malla» y «partes», cómo se llaman sus
# mallas (`Actor.malla`).
ACTORES = {
    "rain": {"url": "https://studio.blender.org/download-source/files/ec/a3/eca33a5611bd4ac174e6e03c4e5f4c7d-4.blend",
             "coleccion": "CH-rain", "rig": "RIG-rain", "alto": 1.65, "malla": "GEO-rain-",
             "playera": ".top", "pantalon": ".jeans", "pelo": (".hair", ".eyebrows"), "piel": (".body", ".hands"),
             "partes": {"pantalon": "jeans", "playera": "top", "tenis": "shoes"}},
    # Snow solo actúa en el laboratorio 3D (sports/escena_lab3d.py): es el compañero o el rival
    "snow": {"url": "https://studio.blender.org/download-source/files/ba/0f/ba0fe6d810333b1d73c1c359e4dc03cb-6.zip",
             "zip": "Snow/snow_v4.2.blend", "coleccion": "CH-snow", "rig": "RIG-Snow", "alto": 1.86, "malla": "GEO-snow-",
             "realce": 7.0, "playera": ".shirt", "pantalon": ".pants", "pelo": (".hair",), "piel": (".skin", ".skin_darker"),
             "partes": {"pantalon": "pants", "playera": "shirt", "tenis": "shoes_base"}},
}
# nombre del hueso en el rig de Rain → cómo lo llaman los demás
ALIAS = {"Upperarm": "UpperArm", "Hand": "Wrist", "Shin": "Knee", "Toe": "Toes", "Index": "Finger_Index", "Middle": "Finger_Middle",
         "Ring": "Finger_Ring", "Pinky": "Finger_Pinky", "Thumb": "Finger_Thumb"}
CACHE = Path(os.getenv("ENTY_ACTORES", str(Path.home() / ".cache" / "enty-actores")))


def descargar(nombre: str = "rain") -> Path | None:
    """Ruta local del .blend del actor; lo baja si no está. None si no se puede (la escena usa el muñeco de siempre)."""
    a = ACTORES[nombre]
    destino = CACHE / nombre / a["zip"] if a.get("zip") else CACHE / f"{nombre}.blend"
    if destino.exists() and destino.stat().st_size > 1_000_000:
        return destino
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        tmp = CACHE / f"{nombre}.tmp"
        # con curl: el servidor de Blender Studio rechaza al cliente de Python (403)
        import subprocess
        subprocess.run(["curl", "-sSfL", "--retry", "3", "--max-time", "600", "-o", str(tmp), a["url"]], check=True)
        if tmp.stat().st_size < 1_000_000:
            raise RuntimeError("archivo incompleto")
        if a.get("zip"):                 # el personaje viene con sus texturas
            import zipfile
            zipfile.ZipFile(tmp).extractall(CACHE / nombre)
            tmp.unlink()
        else:
            tmp.rename(destino)
        return destino
    except Exception as exc:  # noqa: BLE001
        print(f"   (no se pudo bajar el actor {nombre}: {str(exc)[:120]})", flush=True)
        return None


def disponible(nombre: str = "rain") -> bool:
    return bpy.app.version >= (5, 2, 0) and descargar(nombre) is not None


def _base(nombre: str) -> str:
    """Nombre del material sin el «.001» que Blender agrega al cargar el actor otra vez."""
    return re.sub(r"(\.\d{3})+$", "", nombre.lower())


class _Huesos:
    """Los huesos del rig con los nombres de Rain, aunque el rig los llame distinto (FK-Wrist es FK-Hand)."""

    def __init__(self, huesos):
        self.h = huesos

    def _n(self, nombre: str) -> str:
        if nombre not in self.h:
            for k, otro in ALIAS.items():
                if k in nombre and nombre.replace(k, otro) in self.h:
                    return nombre.replace(k, otro)
        return nombre

    def __getitem__(self, nombre):
        return self.h[self._n(nombre)]

    def get(self, nombre, defecto=None):
        return self.h.get(self._n(nombre), defecto)

    def __contains__(self, nombre):
        return self._n(nombre) in self.h


class Actor:
    def __init__(self, nombre: str = "rain", pos=(0, 0, 0), alto: float = 2.3, mira: float = 0.0):
        a = ACTORES[nombre]
        ruta = descargar(nombre)
        with bpy.data.libraries.load(str(ruta), link=False) as (src, dst):
            dst.collections = [a["coleccion"]]
        col = dst.collections[0]
        bpy.context.scene.collection.children.link(col)
        self.nombre, self.datos = nombre, a
        self.realce = a.get("realce", 1.3)       # la tela original es oscura: cuánto se aclara antes de teñirla
        self.rig = next(o for o in col.all_objects if o.name.startswith(a["rig"]))
        self.s = alto / a["alto"]
        self.rig.scale = (self.s,) * 3
        self.rig.location = pos
        self.rig.rotation_euler = (0, 0, mira)
        self.pb = _Huesos(self.rig.pose.bones)
        self.mallas = [o for o in col.all_objects if o.type == "MESH"]
        if nombre == "snow":                     # las piernas de la piel buscan los huesos por su nombre viejo: con pantalón no
            for o in self.mallas:                 # se notaba, pero de short se quedaban tiesas mientras el short sí corría
                for g in o.vertex_groups:
                    g.name = re.sub(r"^DEF-(Knee|Thigh)([12])\.", r"DEF-\1_\2.", g.name)
        props = self.pb.get("Properties_IKFK") or self.pb["Properties"]
        for k in list(props.keys()):
            if k.startswith("ik_") and isinstance(props[k], (int, float)):
                # brazos, piernas y espalda en FK: se apuntan hueso por hueso
                props[k] = 0 if "parents" in k and nombre != "rain" else 0.0
        self._upd()

    def _upd(self):
        self.rig.update_tag()
        bpy.context.view_layer.update()

    def malla(self, parte: str):
        """La malla de esa parte del cuerpo o de la ropa ("body", "head", "pantalon", "playera", "tenis"…)."""
        n = self.datos["malla"] + self.datos["partes"].get(parte, parte)
        return next((o for o in self.mallas if o.name.startswith(n) and "nomask" not in o.name), None)

    def mundo(self, hueso: str, cola: bool = False) -> Vector:
        b = self.pb[hueso]
        return self.rig.matrix_world @ (b.tail if cola else b.head)

    def apuntar(self, hueso: str, punto, actualizar: bool = True) -> None:
        """Gira el hueso (FK) para que apunte de su raíz hacia `punto` (coordenadas del mundo)."""
        b = self.pb[hueso]
        m = b.matrix.copy()
        actual = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
        quiero = (self.rig.matrix_world.inverted() @ Vector(punto) - b.head).normalized()
        giro = actual.rotation_difference(quiero).to_matrix().to_4x4()
        nueva = giro @ m.normalized()
        nueva.translation = m.translation
        b.matrix = nueva
        if actualizar:
            self._upd()

    def brazo(self, lado: str, codo, mano) -> None:
        """Brazo en dos tramos: el hombro apunta al codo y el antebrazo a la mano (puntos del mundo)."""
        L = lado.upper()
        self.apuntar(f"FK-Upperarm.{L}", codo)
        self.apuntar(f"FK-Forearm.{L}", mano)

    def brazo_ik(self, lado: str, mano, polo=(0, 0.3, -1), dedos=None) -> None:
        """Pone la muñeca en `mano` (mundo) calculando el codo con la ley de cosenos; el codo sale hacia `polo`
        (dirección del mundo). `dedos`: punto hacia el que apunta la mano."""
        L = lado.upper()
        S = self.mundo(f"FK-Upperarm.{L}")
        l1 = (self.mundo(f"FK-Upperarm.{L}", True) - S).length
        l2 = (self.mundo(f"FK-Forearm.{L}", True) - self.mundo(f"FK-Forearm.{L}")).length
        W = Vector(mano)
        d = W - S
        dist = min(d.length, (l1 + l2) * 0.999)
        d.normalize()
        W = S + d * dist
        a = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
        h = math.sqrt(max(0.0, l1 * l1 - (a * l1) ** 2) if abs(a) <= 1 else 0.0)
        p = Vector(polo)
        p = (p - d * p.dot(d)).normalized()
        codo = S + d * (a * l1) + p * h
        self.apuntar(f"FK-Upperarm.{L}", codo)
        self.apuntar(f"FK-Forearm.{L}", W)
        if dedos is not None:
            self.apuntar(f"FK-Hand.{L}", dedos)

    def girar(self, hueso: str, x=0.0, y=0.0, z=0.0) -> None:
        b = self.pb[hueso]
        b.rotation_mode = "XYZ"
        b.rotation_euler = Euler((math.radians(x), math.radians(y), math.radians(z)))
        self._upd()

    # cuánto se cierra cada falange (grados): los dedos del actor venían siempre abiertos, como de maniquí
    MANOS = {"senala": {"Index": 2, "Middle": 78, "Ring": 82, "Pinky": 84, "Thumb": 38},
             "puno": {"Index": 80, "Middle": 82, "Ring": 84, "Pinky": 84, "Thumb": 40},
             "relajada": {"Index": 14, "Middle": 20, "Ring": 25, "Pinky": 28, "Thumb": 10},
             "agarra": {"Index": 24, "Middle": 24, "Ring": 26, "Pinky": 28, "Thumb": 12}}

    def dedos(self, lado: str, gesto: str) -> None:
        """Forma de la mano (`MANOS`): señalar con el índice, puño, relajada o agarrando algo redondo."""
        for dedo, grados in self.MANOS[gesto].items():
            for k in (1, 2, 3):
                b = self.pb.get(f"FK-{dedo}{k}.{lado.upper()}")
                if b is not None:
                    b.rotation_mode = "XYZ"
                    b.rotation_euler = Euler((math.radians(grados), 0, 0))
        self._upd()

    # Snow no tiene hueso de mandíbula: su boca se abre con los labios. Metros (afuera, atrás, arriba) de cada comisura,
    # cuánto baja el labio de abajo, cuánto sube el de arriba y la ceja.
    BOCA_SNOW = {"sonrisa": ((0.024, 0.013, 0.015), 0.0, 0.0, 0.003), "feliz": ((0.024, 0.012, 0.016), 0.016, 0.0, 0.006),
                 "risa": ((0.036, 0.022, 0.034), 0.020, -0.002, 0.010), "amable": ((0.030, 0.020, 0.020), 0.0, 0.0, 0.004),
                 "asombro": ((-0.004, 0.0, 0.0), 0.024, 0.006, 0.010)}

    def mover(self, hueso: str, x=0.0, y=0.0, z=0.0) -> None:
        """Corre un control de la cara esos metros del actor en reposo (x a su izquierda, y hacia atrás, z arriba)."""
        b = self.pb[hueso]
        b.location = b.bone.matrix_local.to_3x3().inverted() @ Vector((x, y, z))

    def cara(self, gesto: str) -> None:
        if self.nombre == "snow":
            (x, y, z), abre, sube, ceja = self.BOCA_SNOW.get(gesto, ((0, 0, 0), 0, 0, 0))
            for s, k in (("L", 1), ("R", -1)):
                self.mover(f"ACT-Lips_Corner.{s}", k * x, y, z)
                self.mover(f"MSTR-Eyebrow.{s}", 0, 0, ceja)
            self.mover("MSTR-Lip_Bottom", 0, 0, -abre)
            self.mover("MSTR-Lip_Top", 0, 0, sube)
            self.entrecierra = 0.008 if gesto == "risa" else 0.0       # al reír sube el párpado de abajo: si no, parece susto
            for s in ("L", "R"):
                self.mover(f"MSTR-Eyelid_Lower.{s}", 0, 0, self.entrecierra)
            self._upd()
            return
        r = math.radians
        jaw, comisura, ceja = {"sonrisa": (3, 0.009, 0.003), "feliz": (10, 0.010, 0.006),
                               "risa": (9, 0.014, 0.007), "amable": (0, 0.016, 0.004),
                               "asombro": (14, 0.002, 0.009)}.get(gesto, (0, 0, 0))
        if "MSTR-Jaw" in self.pb:
            self.pb["MSTR-Jaw"].rotation_mode = "XYZ"
            self.pb["MSTR-Jaw"].rotation_euler = Euler((r(jaw), 0, 0))
        for s in ("L", "R"):
            # las sonrisas del laboratorio también ensanchan la boca (solo subir la comisura la fruncía) y la sacan un
            # poco: sin eso las comisuras se metían en la cara y los dientes salían por fuera de los labios
            ancho, fuera = {"risa": (0.008, 0.007), "amable": (0.012, 0.014)}.get(gesto, (0.0, 0.0))
            self.pb[f"ACT-Lips_Corner.{s}"].location = (ancho * (1 if s == "L" else -1), comisura, fuera)
            self.pb[f"MSTR-Eyebrow.{s}"].location = (0, 0, ceja)
        self._upd()

    # ------------------------------------------------------------ doblaje de un muñeco animado
    # Cada hueso del actor copia el giro (en el mundo) de la articulación equivalente del muñeco de
    # sports/personaje3d.py. Así todas las jugadas ya hechas (y revisadas por el control de calidad) mueven al actor.
    MAPA = [("FK-Spine", "torso"), ("FK-Head", "cabeza"),
            ("FK-Upperarm.L", "hombro_l"), ("FK-Forearm.L", "codo_l"), ("FK-Hand.L", "mano_l"),
            ("FK-Upperarm.R", "hombro_r"), ("FK-Forearm.R", "codo_r"), ("FK-Hand.R", "mano_r"),
            ("FK-Thigh.L", "cadera_l"), ("FK-Shin.L", "rodilla_l"), ("FK-Foot.L", "tobillo_l"),
            ("FK-Thigh.R", "cadera_r"), ("FK-Shin.R", "rodilla_r"), ("FK-Foot.R", "tobillo_r")]

    NIVELES = [["FK-Spine", "FK-Thigh.L", "FK-Thigh.R"],
               ["FK-Head", "FK-Upperarm.L", "FK-Upperarm.R", "FK-Shin.L", "FK-Shin.R"],
               ["FK-Forearm.L", "FK-Forearm.R", "FK-Foot.L", "FK-Foot.R"],
               ["FK-Hand.L", "FK-Hand.R"]]

    MIEMBROS = [("FK-Upperarm.L", "FK-Forearm.L", "FK-Hand.L", "codo_l", "mano_l"),
                ("FK-Upperarm.R", "FK-Forearm.R", "FK-Hand.R", "codo_r", "mano_r"),
                ("FK-Thigh.L", "FK-Shin.L", "FK-Foot.L", "rodilla_l", "tobillo_l"),
                ("FK-Thigh.R", "FK-Shin.R", "FK-Foot.R", "rodilla_r", "tobillo_r")]

    def _contactos(self, piezas: dict, reposo: dict, inv, f: int) -> None:
        """Muñecas y tobillos del actor exactamente donde los tiene el muñeco (ahí toca el balón, el piso, la
        copa): cinemática inversa de dos tramos, con el codo o la rodilla hacia donde los dobla el muñeco."""
        codos = {}
        for alto, bajo, punta, medio, fin in self.MIEMBROS:
            S = self.mundo(alto)
            l1 = (self.mundo(alto, True) - S).length
            l2 = (self.mundo(bajo, True) - self.mundo(bajo)).length
            W = piezas[fin].matrix_world.translation.copy()
            d = W - S
            dist = max(1e-4, min(d.length, (l1 + l2) * 0.999))
            d.normalize()
            a = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
            h = math.sqrt(max(0.0, 1 - a * a)) * l1 if abs(a) <= 1 else 0.0
            polo = piezas[medio].matrix_world.translation - S
            polo = polo - d * polo.dot(d)
            if polo.length < 1e-5:
                polo = self.mundo(bajo) - S - d * (self.mundo(bajo) - S).dot(d)
            codos[alto] = (S + d * (a * l1) + polo.normalized() * h, S + d * dist)
        for alto, *_ in self.MIEMBROS:
            self.apuntar(alto, codos[alto][0], actualizar=False)
            self.pb[alto].keyframe_insert("rotation_quaternion", frame=f)
        self._upd()
        for alto, bajo, *_ in self.MIEMBROS:
            self.apuntar(bajo, codos[alto][1], actualizar=False)
            self.pb[bajo].keyframe_insert("rotation_quaternion", frame=f)
        self._upd()
        for _, _, punta, _, _ in self.MIEMBROS:        # la mano y el pie conservan el giro del muñeco
            b = self.pb[punta]
            quiero = piezas[dict(self.MAPA)[punta]].matrix_world.to_3x3().normalized().to_quaternion() @ reposo[punta]
            m = b.matrix.copy()
            nueva = (inv @ quiero.to_matrix()).to_4x4()
            nueva.translation = m.translation
            b.matrix = nueva
            b.keyframe_insert("rotation_quaternion", frame=f)
        self._upd()

    def _reposo_muneco(self) -> dict:
        """El actor en la pose de reposo del muñeco (brazos y piernas rectos hacia abajo, espalda y cabeza
        derechas, pies al frente). Regresa el giro de cada hueso en el mundo, con el rig sin girar."""
        self.rig.rotation_euler = (0, 0, 0)
        self._upd()
        for h in ("FK-Foot.L", "FK-Foot.R", "FK-Toe.L", "FK-Toe.R"):    # el archivo trae el pie izquierdo a medio paso:
            if h in self.pb:                                            # se veía la suela en todas las escenas
                self.girar(h)
        for L in ("L", "R"):                                            # y la punta del pie de lado: los dos ven al frente
            punta = self.pb[f"FK-Toe.{L}"]
            d = punta.tail - punta.head
            if math.hypot(d.x, d.y) > 1e-4:
                pie = self.pb[f"FK-Foot.{L}"]
                giro = math.atan2(d.x, -d.y) - math.radians(6 if L == "L" else -6)
                m = pie.matrix.copy()
                nueva = Matrix.Rotation(-giro, 4, "Z") @ m
                nueva.translation = m.translation
                pie.matrix = nueva
                self._upd()
        abajo, arriba = Vector((0, 0, -10)), Vector((0, 0, 10))
        for h in ("FK-Spine", "FK-RibCage", "FK-Chest", "FK-Neck", "FK-Head"):
            if h in self.pb:
                self.apuntar(h, self.mundo(h) + arriba)
        for L, sx in (("L", 1), ("R", -1)):
            for h in (f"FK-Upperarm.{L}", f"FK-Forearm.{L}", f"FK-Hand.{L}", f"FK-Thigh.{L}", f"FK-Shin.{L}"):
                self.apuntar(h, self.mundo(h) + abajo + Vector((sx * 0.4 if "arm" in h or "Hand" in h else 0, 0, 0)))
        return {h: (self.rig.matrix_world.to_3x3().normalized() @ self.pb[h].matrix.to_3x3().normalized()).to_quaternion()
                for h, _ in self.MAPA}

    def doblar(self, p, frames, cara: str = "sonrisa") -> None:
        """El actor hace todo lo que hace el muñeco `p` (sports/personaje3d.Personaje) en los cuadros `frames`
        (un número = 1..frames; o la lista de cuadros que se van a renderizar).
        El muñeco sigue en la escena (las físicas y el control de calidad lo usan) pero ya no se ve."""
        sc = bpy.context.scene
        sc.frame_set(1)
        # el rig de Rain trae controladores que regresan sus huesos a ángulos de Euler cuando se vuelven a evaluar: el brazo
        # dejaba de leer las claves (en cuaterniones) y se quedaba en la pose de otro cuadro
        for d in [d for d in self.rig.animation_data.drivers if d.data_path.endswith("rotation_mode")] if self.rig.animation_data else []:
            self.rig.animation_data.drivers.remove(d)
        reposo = self._reposo_muneco()
        # hacia dónde mira la cara, en las coordenadas del hueso de la cabeza (en reposo ve hacia -y)
        reposo_frente = (self.pb["FK-Head"].matrix.to_3x3().normalized().inverted() @ Vector((0, -1, 0))).normalized()
        piezas = {"torso": p.torso, "cabeza": p.cabeza, **p.j}
        # el actor se escala para que sus piernas midan lo mismo que las del muñeco: los pies quedan en el piso
        pierna = ((self.mundo("FK-Thigh.L") - self.mundo("FK-Shin.L")).length
                  + (self.mundo("FK-Shin.L") - self.mundo("FK-Foot.L")).length)
        self.s *= (p.muslo_l + p.pierna_l) / pierna
        self.rig.scale = (self.s,) * 3
        self.rig.location = (0, 0, 0)
        self._upd()
        cadera0 = (self.mundo("FK-Thigh.L") + self.mundo("FK-Thigh.R")) / 2   # con el rig en el origen y sin girar
        self.cara(cara)
        for o in p.raiz.children_recursive:
            if o.type == "MESH":
                o.hide_render = True
        # los ojos miran a un blanco que el rig deja fijo en el mundo: si la cabeza se mueve, las pupilas se
        # voltean hacia atrás (ojos en blanco). El blanco se lleva frente a la cara en cada cuadro.
        mira = self.pb.get("TGT-Eyes")
        if mira is not None:
            for k in mira.constraints:
                k.mute = True
        import time
        t0 = time.time()
        # mientras se calcula, las mallas del actor no se evalúan (solo los huesos): mucho más rápido
        for o in self.mallas:
            o.hide_viewport = True
        lista = sorted(frames) if not isinstance(frames, int) else range(1, frames + 1)
        for f in lista:
            sc.frame_set(f)
            giro_raiz = p.raiz.matrix_world.to_3x3().normalized()
            cadera = (piezas["cadera_l"].matrix_world.translation + piezas["cadera_r"].matrix_world.translation) / 2
            self.rig.rotation_mode = "QUATERNION"
            self.rig.rotation_quaternion = giro_raiz.to_quaternion()
            self.rig.location = cadera - giro_raiz @ cadera0
            self.rig.keyframe_insert("location", frame=f)
            self.rig.keyframe_insert("rotation_quaternion", frame=f)
            self._upd()
            inv = self.rig.matrix_world.to_3x3().normalized().inverted()
            for nivel in self.NIVELES:      # un nivel a la vez: cada hueso necesita a su papá ya acomodado
                for h in nivel:
                    b = self.pb[h]
                    quiero = piezas[dict(self.MAPA)[h]].matrix_world.to_3x3().normalized().to_quaternion() @ reposo[h]
                    b.rotation_mode = "QUATERNION"
                    m = b.matrix.copy()
                    nueva = (inv @ quiero.to_matrix()).to_4x4()
                    nueva.translation = m.translation
                    b.matrix = nueva
                    b.keyframe_insert("rotation_quaternion", frame=f)
                self._upd()
            self._contactos(piezas, reposo, inv, f)
            if mira is not None:
                cab = self.pb["FK-Head"]
                frente = cab.matrix.to_3x3().normalized() @ reposo_frente
                # a la altura de los ojos: a la del cuello veían hacia abajo y al reír solo se les veía lo blanco
                mira.matrix = Matrix.Translation(cab.head + (cab.tail - cab.head).normalized() * 0.075 + frente * 1.2)
                mira.keyframe_insert("location", frame=f)
        # las mallas se quedan fuera de la vista (no del render): avanzar cuadros no las evalúa de balde
        print(f"   doblaje de {len(lista)} cuadros: {time.time() - t0:.0f} s", flush=True)

    # pelo (matiz, saturación, brillo) y tono de piel (brillo) de cada variante; la 0 es el actor tal cual
    VARIANTES = [((0.5, 1.0, 1.0), 1.0), ((0.5, 0.6, 0.35), 0.72), ((0.53, 1.3, 2.4), 1.12),
                 ((0.47, 1.4, 1.2), 0.9), ((0.5, 0.3, 0.55), 1.05), ((0.52, 1.1, 1.8), 0.62)]

    def variar(self, n: int) -> None:
        """Otra persona con el mismo actor: cambia color de pelo y tono de piel (así el rival no es un clon)."""
        pelo, piel = self.VARIANTES[n % len(self.VARIANTES)]
        if n % len(self.VARIANTES):
            self.tenir(pelo, (0.5, 1.0, piel))

    def tenir(self, pelo, piel) -> None:
        """Pelo y piel de otro color: (matiz, saturación, brillo) sobre el color del actor."""
        for o in self.mallas:
            for slot in o.material_slots:
                m = slot.material
                if not m or not m.node_tree:
                    continue
                n_ = _base(m.name)
                if n_.endswith(self.datos["pelo"]):
                    hsv = pelo
                elif n_.endswith(self.datos["piel"]):
                    hsv = piel
                else:
                    continue
                if m.users > 1 or not m.get("enty_copia"):
                    m = m.copy()
                    m["enty_copia"] = 1
                    slot.material = m
                nt = m.node_tree
                salida = next((nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL" and nd.is_active_output), None)
                enlace = salida.inputs["Surface"].links if salida else ()
                bsdf = enlace[0].from_node if enlace and enlace[0].from_node.type == "BSDF_PRINCIPLED" else None
                if bsdf is None or not bsdf.inputs["Base Color"].is_linked:
                    continue
                entra = bsdf.inputs["Base Color"]
                origen = entra.links[0].from_socket
                nodo = nt.nodes.new("ShaderNodeHueSaturation")
                nodo.inputs["Hue"].default_value, nodo.inputs["Saturation"].default_value, \
                    nodo.inputs["Value"].default_value = hsv
                nt.links.new(origen, nodo.inputs["Color"])
                nt.links.new(nodo.outputs["Color"], entra)

    def colgar_cola(self, frames) -> None:
        """La cola de caballo cae con su peso: rígida, al agachar la cabeza se paraba como una antena."""
        sc = bpy.context.scene
        cola = [b for b in (f"FK-Hair_Ponytail{k}" for k in (2, 3, 4)) if b in self.pb]
        for b in cola:
            self.pb[b].rotation_mode = "QUATERNION"
        for f in frames:
            sc.frame_set(f)
            atras = self.rig.matrix_world.to_3x3() @ Vector((0, 1, 0))
            atras = Vector((atras.x, atras.y, 0)).normalized()
            for b, (lejos, cae) in zip(cola, ((1.0, 0.55), (0.55, 1.0), (0.2, 1.0))):
                self.apuntar(b, self.mundo(b) + (atras * lejos - Vector((0, 0, cae))) * 5)
                self.pb[b].keyframe_insert("rotation_quaternion", frame=f)

    def quitar_bufanda(self) -> None:
        # La bufanda la esconde un driver del rig: hay que apagar la propiedad, no solo el objeto.
        pb = self.rig.pose.bones.get("Properties_Character_Rain")
        if pb is not None and "Scarf" in pb.keys():
            pb["Scarf"] = False
        for o in self.mallas:
            if o.animation_data:
                for d in list(o.animation_data.drivers):
                    if "scarf" in o.name and d.data_path in ("hide_render", "hide_viewport"):
                        o.animation_data.drivers.remove(d)
            if "scarf" in o.name:
                o.hide_render = True

    def de_nadador(self) -> None:
        """Descalzo, sin cola de caballo y con los pies de verdad (los tapaban los tenis): para la alberca."""
        for o in self.mallas:
            if o.name.startswith(("GEO-rain-shoes", "GEO-rain-hair_ponytail", "GEO-rain-hairband", "GEO-rain-hair_strand")):
                o.hide_render = True
            if o.name.startswith("GEO-rain-body") and "nomask" not in o.name:
                for m in o.modifiers:
                    if m.type == "MASK":
                        m.show_render = m.show_viewport = False

    def ropa(self, playera, pantalon) -> None:
        """Tiñe la playera y el pantalón con los colores del equipo sin perder la tela: el color original pasa a
        gris (conserva arrugas y costuras) y se multiplica por el color del equipo."""
        for o in self.mallas:
            for slot in o.material_slots:
                m = slot.material
                if not m or not m.node_tree:
                    continue
                n = _base(m.name)
                color = playera if n.endswith(self.datos["playera"]) else pantalon if n.endswith(self.datos["pantalon"]) else None
                if color is None:
                    continue
                if m.users > 1:
                    m = m.copy()
                    slot.material = m
                nt = m.node_tree
                bsdf = next(nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED")
                entra = bsdf.inputs["Base Color"]
                origen = entra.links[0].from_socket if entra.is_linked else None
                gris = nt.nodes.new("ShaderNodeRGBToBW")
                mezcla = nt.nodes.new("ShaderNodeMix")
                mezcla.data_type, mezcla.blend_type = "RGBA", "MULTIPLY"
                mezcla.inputs["Factor"].default_value = 1.0
                # AgX lava los colores: se sube la saturación del color del equipo antes de teñir
                vivo = tuple(c ** 2.2 for c in color)
                mezcla.inputs[7].default_value = (*vivo, 1)
                if origen is not None:
                    nt.links.new(origen, gris.inputs["Color"])
                else:
                    gris.inputs["Color"].default_value = entra.default_value
                # la tela original es oscura: se normaliza el gris para que el color salga con su brillo
                luz = nt.nodes.new("ShaderNodeMath")
                luz.operation, luz.use_clamp = "MULTIPLY", True
                luz.inputs[1].default_value = self.realce
                nt.links.new(gris.outputs["Val"], luz.inputs[0])
                nt.links.new(luz.outputs[0], mezcla.inputs[6])
                nt.links.new(mezcla.outputs[2], entra)
