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

CREDITO = "Personajes 3D: Rain y Snow © Blender Foundation | studio.blender.org (CC-BY 4.0)"  # igual que config.CREDITO_3D
# Personajes de Blender Studio (todos CC-BY 4.0). «playera» y «pantalon»: terminaciones de los materiales que se
# tiñen con los colores del equipo; «quitar»: mallas que no van en una cancha (lentes, cadena, gorra);
# «apagar»: propiedades del rig que se ponen en 0.
ACTORES = {
    "rain": {"url": "https://studio.blender.org/download-source/files/ec/a3/eca33a5611bd4ac174e6e03c4e5f4c7d-4.blend",
             "coleccion": "CH-rain", "rig": "RIG-rain", "alto": 1.65, "nombre": "Rain",
             "playera": (".top",), "pantalon": (".jeans",), "quitar": ("scarf",), "apagar": ("Scarf",)},
    "jay": {"url": "https://studio.blender.org/download-source/files/5f/5fe2b56638e96ce325e47b916524ded5/"
                   "5fe2b56638e96ce325e47b916524ded5.blend",
            "coleccion": "CH-jay", "rig": "RIG-jay", "alto": 1.5, "nombre": "Jay (Sprite Fright)",
            "playera": (".jacket_main",), "pantalon": (".pants_red", ".shorts_red"),
            "quitar": ("shades", "chain", "hat"), "apagar": ("Glasses", "Chain")},
    "snow": {"url": "https://studio.blender.org/download-source/files/ba/0f/ba0fe6d810333b1d73c1c359e4dc03cb-6.zip",
             "zip": "Snow/snow_v4.2.blend", "coleccion": "CH-snow", "rig": "RIG-Snow", "alto": 2.09,
             "nombre": "Snow", "realce": 7.0, "playera": (".shirt",), "pantalon": (".pants",), "quitar": (), "apagar": ()},
}
# nombre de hueso en el rig de Rain → otros nombres que usan los demás rigs
ALIAS = {"Upperarm": ("UpperArm",), "Hand": ("Wrist",), "Shin": ("Knee",), "RibCage": ("RibCage", "Ribcage")}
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
        subprocess.run(["curl", "-sSfL", "--retry", "3", "--max-time", "900", "-o", str(tmp), a["url"]], check=True)
        if tmp.stat().st_size < 1_000_000:
            raise RuntimeError("archivo incompleto")
        if a.get("zip"):        # el personaje viene con sus texturas en un zip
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


REPARTO = [a for a in os.getenv("ENTY_REPARTO", "rain,snow").split(",") if a in ACTORES]


def reparto(deporte: str, k: int) -> tuple[str, int]:
    """Quién actúa: el protagonista (k=0) cambia de un deporte a otro y los demás (k=1, 2…) son otros actores o
    el mismo actor con otro pelo y piel. Regresa (actor, variante)."""
    import zlib
    base = zlib.crc32(deporte.encode()) % len(REPARTO)
    nombre = REPARTO[(base + k) % len(REPARTO)]
    return nombre, (k // len(REPARTO))


def disponibles() -> list[str]:
    return [a for a in REPARTO if disponible(a)]


class _Huesos:
    """Los huesos del rig con los nombres de Rain, aunque el rig los llame distinto (FK-Wrist = FK-Hand)."""

    def __init__(self, huesos):
        self.h = huesos

    def _n(self, nombre: str) -> str:
        if nombre in self.h:
            return nombre
        for k, otros in ALIAS.items():
            if k in nombre:
                for o in otros:
                    if nombre.replace(k, o) in self.h:
                        return nombre.replace(k, o)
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
        self.realce = a.get("realce", 1.3)   # la tela original es oscura: cuánto se aclara antes de teñir
        self.rig = next(o for o in col.all_objects if o.name.startswith(a["rig"]))
        self.s = alto / a["alto"]
        self.rig.scale = (self.s,) * 3
        self.rig.location = pos
        self.rig.rotation_euler = (0, 0, mira)
        self.pb = _Huesos(self.rig.pose.bones)
        self.datos = a
        self.mallas = [o for o in col.all_objects if o.type == "MESH"]
        for b in self.rig.pose.bones:            # brazos, piernas y espalda en FK: se apuntan hueso por hueso
            for k in list(b.keys()):
                if (k.startswith("ik_") and isinstance(b[k], (int, float)) and not isinstance(b[k], bool)
                        and not any(x in k for x in ("stretch", "parents", "pole"))):
                    b[k] = 0.0
        self._upd()

    def _upd(self):
        self.rig.update_tag()
        bpy.context.view_layer.update()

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

    def cara(self, gesto: str) -> None:
        r = math.radians
        jaw, comisura, ceja = {"sonrisa": (3, 0.009, 0.003), "feliz": (10, 0.010, 0.006),
                               "asombro": (14, 0.002, 0.009)}.get(gesto, (0, 0, 0))
        quijada = self.pb.get("MSTR-Jaw")
        if quijada is not None:
            quijada.rotation_mode = "XYZ"
            quijada.rotation_euler = Euler((r(jaw), 0, 0))
        for s in ("L", "R"):          # cada rig tiene su cara: lo que no exista se deja como viene
            for hueso, loc in ((f"ACT-Lips_Corner.{s}", (0, comisura, 0)), (f"MSTR-Eyebrow.{s}", (0, 0, ceja))):
                b = self.pb.get(hueso)
                if b is not None:
                    b.location = loc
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
        reposo = self._reposo_muneco()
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
        cab0 = self.pb["FK-Head"].matrix.copy()
        miras = [b for b in (self.pb.get("TGT-Eyes"),) if b is not None] or \
            [b for b in (self.pb.get("TGT-Eye.L"), self.pb.get("TGT-Eye.R")) if b is not None]
        miras = [(b, cab0.inverted() @ b.matrix.copy()) for b in miras]   # dónde quedan, visto desde la cabeza
        for b, _ in miras:
            for k in b.constraints:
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
            cab = self.pb["FK-Head"].matrix.copy()
            for b, rel in miras:            # el blanco de los ojos se mueve con la cabeza
                b.matrix = cab @ rel
                b.keyframe_insert("location", frame=f)
        # las mallas se quedan fuera de la vista (no del render): avanzar cuadros no las evalúa de balde
        print(f"   doblaje de {len(lista)} cuadros: {time.time() - t0:.0f} s", flush=True)

    # pelo (matiz, saturación, brillo) y tono de piel (brillo) de cada variante; la 0 es el actor tal cual
    VARIANTES = [((0.5, 1.0, 1.0), 1.0), ((0.5, 0.6, 0.35), 0.72), ((0.53, 1.3, 2.4), 1.12),
                 ((0.47, 1.4, 1.2), 0.9), ((0.5, 0.3, 0.55), 1.05), ((0.52, 1.1, 1.8), 0.62)]

    def variar(self, n: int) -> None:
        """Otra persona con el mismo actor: cambia color de pelo y tono de piel (así el rival no es un clon)."""
        pelo, piel = self.VARIANTES[n % len(self.VARIANTES)]
        if n % len(self.VARIANTES) == 0:
            return
        for o in self.mallas:
            for slot in o.material_slots:
                m = slot.material
                if not m or not m.node_tree:
                    continue
                n_ = _base(m.name)
                if n_.endswith((".hair", ".eyebrows")):
                    hsv = pelo
                elif n_.endswith((".body", ".hands")):
                    hsv = (0.5, 1.0, piel)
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

    def quitar_bufanda(self) -> None:
        """Quita lo que no va en una cancha (bufanda, lentes, cadena, gorra). Muchas de esas piezas las esconde o
        enseña un driver del rig: se apaga la propiedad y se quitan los drivers."""
        for b in self.rig.pose.bones:
            for k in self.datos.get("apagar", ()):
                if k in b.keys():
                    b[k] = 0
        quitar = self.datos.get("quitar", ())
        for o in self.mallas:
            if any(q in o.name.lower() for q in quitar):
                if o.animation_data:
                    for d in list(o.animation_data.drivers):
                        if d.data_path in ("hide_render", "hide_viewport"):
                            o.animation_data.drivers.remove(d)
                o.hide_render = True

    def ropa(self, playera, pantalon) -> None:
        """Tiñe la playera y el pantalón con los colores del equipo sin perder la tela: el color original pasa a
        gris (conserva arrugas y costuras) y se multiplica por el color del equipo."""
        for o in self.mallas:
            for slot in o.material_slots:
                m = slot.material
                if not m or not m.node_tree:
                    continue
                n = _base(m.name)
                color = (playera if n.endswith(self.datos["playera"]) else
                         pantalon if n.endswith(self.datos["pantalon"]) else None)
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
