"""Personajes profesionales de Blender Studio (piel continua, esqueleto CloudRig y cara con controles), en lugar
de los muñecos de cápsulas. Hoy: Rain (© Blender Foundation, CC-BY 4.0, studio.blender.org).

El archivo .blend se descarga una vez (`descargar()`) y se agrega a la escena con `Actor(...)`. Las poses se
dan apuntando huesos FK hacia puntos del mundo (`apuntar`), sin depender de los ejes propios del esqueleto, y la
cara con `cara("sonrisa" | "asombro" | "feliz")`. Necesita Blender 5.2 (el archivo es de esa versión)."""
from __future__ import annotations

import math
import os
import urllib.request
from pathlib import Path

import bpy
from mathutils import Euler, Vector

CREDITO = "Personaje 3D: Rain © Blender Foundation | studio.blender.org (CC-BY 4.0)"  # igual que config.CREDITO_3D
ACTORES = {
    "rain": {"url": "https://studio.blender.org/download-source/files/ec/a3/eca33a5611bd4ac174e6e03c4e5f4c7d-4.blend",
             "coleccion": "CH-rain", "rig": "RIG-rain", "alto": 1.65},
}
CACHE = Path(os.getenv("ENTY_ACTORES", str(Path.home() / ".cache" / "enty-actores")))


def descargar(nombre: str = "rain") -> Path | None:
    """Ruta local del .blend del actor; lo baja si no está. None si no se puede (la escena usa el muñeco de siempre)."""
    a = ACTORES[nombre]
    destino = CACHE / f"{nombre}.blend"
    if destino.exists() and destino.stat().st_size > 1_000_000:
        return destino
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        tmp = destino.with_suffix(".tmp")
        import socket
        socket.setdefaulttimeout(120)
        urllib.request.urlretrieve(a["url"], tmp)
        tmp.rename(destino)
        return destino
    except Exception as exc:  # noqa: BLE001
        print(f"   (no se pudo bajar el actor {nombre}: {str(exc)[:120]})", flush=True)
        return None


def disponible(nombre: str = "rain") -> bool:
    return bpy.app.version >= (5, 2, 0) and descargar(nombre) is not None


class Actor:
    def __init__(self, nombre: str = "rain", pos=(0, 0, 0), alto: float = 2.3, mira: float = 0.0):
        a = ACTORES[nombre]
        ruta = descargar(nombre)
        with bpy.data.libraries.load(str(ruta), link=False) as (src, dst):
            dst.collections = [a["coleccion"]]
        col = dst.collections[0]
        bpy.context.scene.collection.children.link(col)
        self.realce = 1.3
        self.rig = next(o for o in col.all_objects if o.name.startswith(a["rig"]))
        self.s = alto / a["alto"]
        self.rig.scale = (self.s,) * 3
        self.rig.location = pos
        self.rig.rotation_euler = (0, 0, mira)
        self.pb = self.rig.pose.bones
        self.mallas = [o for o in col.all_objects if o.type == "MESH"]
        props = self.pb["Properties_IKFK"]
        for k in ("ik_arm_left", "ik_arm_right"):
            props[k] = 0.0          # brazos en FK: se apuntan hueso por hueso
        self._upd()

    def _upd(self):
        self.rig.update_tag()
        bpy.context.view_layer.update()

    def mundo(self, hueso: str, cola: bool = False) -> Vector:
        b = self.pb[hueso]
        return self.rig.matrix_world @ (b.tail if cola else b.head)

    def apuntar(self, hueso: str, punto) -> None:
        """Gira el hueso (FK) para que apunte de su raíz hacia `punto` (coordenadas del mundo)."""
        b = self.pb[hueso]
        m = b.matrix.copy()
        actual = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
        quiero = (self.rig.matrix_world.inverted() @ Vector(punto) - b.head).normalized()
        giro = actual.rotation_difference(quiero).to_matrix().to_4x4()
        nueva = giro @ m.normalized()
        nueva.translation = m.translation
        b.matrix = nueva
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
        self.pb["MSTR-Jaw"].rotation_mode = "XYZ"
        self.pb["MSTR-Jaw"].rotation_euler = Euler((r(jaw), 0, 0))
        for s in ("L", "R"):
            self.pb[f"ACT-Lips_Corner.{s}"].location = (0, comisura, 0)
            self.pb[f"MSTR-Eyebrow.{s}"].location = (0, 0, ceja)
        self._upd()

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

    def ropa(self, playera, pantalon) -> None:
        """Tiñe la playera y el pantalón con los colores del equipo sin perder la tela: el color original pasa a
        gris (conserva arrugas y costuras) y se multiplica por el color del equipo."""
        for o in self.mallas:
            for slot in o.material_slots:
                m = slot.material
                if not m or not m.node_tree:
                    continue
                n = m.name.lower()
                color = playera if n.endswith(".top") else pantalon if n.endswith(".jeans") else None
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
