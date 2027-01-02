"""La piel de quien actúa, en el laboratorio 3D (ver sports/lab3d.py).

Lista de SM del 28 dic, 159: «La piel presenta un acabado plástico». Dos cosas, medidas el 30 dic:

1. Los actores (Rain y Snow, de Blender Studio) salen 2.6 veces más grandes que como se hicieron, y Cycles mide en unidades
   del mundo la luz que pasa bajo la piel: no la agranda con el actor (dos esferas del mismo tamaño en el mundo, una de radio
   1 y otra de radio 0.4 a escala 2.5, con el mismo material, salen idénticas). Su piel dejaba pasar 2.6 veces menos luz de
   la que el actor trae y se veía dura.
2. De cerca (las preguntas de 119 y de 147), lo que se ve de plástico es el brillo largo y parejo de brazos, piernas y cara.

Aquí la piel lleva la luz del actor a su tamaño, menos brillo, más aspereza y vello fino en la orilla. No lleva relieve de
poros: con las 8 muestras con que se renderizan los videos parpadearía de un cuadro a otro. Enrojecer lo que sobresale
(nariz, nudillos) se probó y casi no se nota: no va.

No importa Blender: trabaja con los nodos de los materiales del actor que recibe.
"""
from __future__ import annotations

import re

BRILLO = 0.5          # cuánto se queda del brillo que trae la piel del actor
ASPERA = 0.5          # lo más lisa que queda la piel (0 espejo, 1 mate): la aspereza del actor se reparte de aquí a 1
VELLO = 0.1           # el vello fino que suaviza la orilla del brazo y de la cara (de 0 a 1)
HOLGURA = 0.05        # cuánto puede diferir la luz bajo la piel del tamaño con que sale el actor


def falta(brillo: float, aspera, luz: float, escala: float, vello: float) -> list:
    """Lo que le falta a una piel para no verse de plástico (PIEL_DE_PLASTICO), en palabras. `brillo` es cuánto se queda
    del brillo del actor (1 = tal cual); `aspera`, lo más lisa que puede quedar (None = como venga); `luz`, por cuánto va
    multiplicada la luz que pasa bajo la piel, y `escala`, el tamaño con que sale el actor; `vello`, el vello fino."""
    out = []
    if brillo > BRILLO + 1e-6:
        out.append(f"brilla {brillo:.2f} de lo que trae el actor (lo más, {BRILLO})")
    if aspera is None or aspera < ASPERA - 1e-6:
        out.append("su aspereza va como la trae el actor" if aspera is None else f"puede quedar lisa hasta {aspera:.2f} (lo menos, {ASPERA})")
    if abs(luz - escala) > HOLGURA * escala:
        out.append(f"deja pasar bajo la piel {luz / escala:.2f} de la luz que el actor trae a su tamaño")
    if vello < VELLO - 1e-6:
        out.append("no lleva vello fino")
    return out


def _base(nombre: str) -> str:
    """Nombre del material sin el «.001» que Blender agrega al cargar el actor otra vez (como `actor3d._base`)."""
    return re.sub(r"(\.\d{3})+$", "", nombre.lower())


def _pieles(act, propio: bool = False) -> list:
    """(material, árbol de nodos, nodo de la superficie) de cada pedazo de piel de `act`: los materiales de piel del
    actor (`act.datos["piel"]`) y, dentro de ellos, los grupos de nodos que traen su propia superficie (la cara de Snow).
    Con `propio`, cada material de piel se queda con su copia del grupo: los labios de Snow comparten grupo con la piel
    y no cambian."""
    out, vistos = [], set()
    for o in act.mallas:
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.node_tree or m.as_pointer() in vistos or not _base(m.name).endswith(tuple(act.datos["piel"])):
                continue
            vistos.add(m.as_pointer())
            pila = [m.node_tree]
            while pila:
                arbol = pila.pop()
                for n in arbol.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        out.append((m, arbol, n))
                    elif n.type == "GROUP" and n.node_tree:
                        if propio and n.node_tree.users > 1:
                            n.node_tree = n.node_tree.copy()
                        pila.append(n.node_tree)
    return out


def _de_donde(entrada, marca: str):
    """El nodo del laboratorio (`marca`) del que viene esa entrada, o None si viene como la trae el actor."""
    nodo = entrada.links[0].from_node if entrada.is_linked else None
    return nodo if nodo is not None and nodo.name.startswith(marca) else None


def _intercalar(arbol, entrada, tipo: str, marca: str, por: str):
    """Un nodo nuevo entre esa entrada y lo que la alimentaba (un valor fijo o lo que traiga conectado)."""
    nodo = arbol.nodes.new(tipo)
    nodo.name = nodo.label = marca
    if entrada.is_linked:
        arbol.links.new(entrada.links[0].from_socket, nodo.inputs[por])
    else:
        nodo.inputs[por].default_value = entrada.default_value
    arbol.links.new(nodo.outputs[0], entrada)
    return nodo


def acabar(act) -> int:
    """El acabado de la piel de `act`, ya vestido: la luz que pasa bajo la piel, al tamaño con que sale (Cycles no la
    agranda con el actor); `BRILLO` del brillo que trae; su aspereza, de `ASPERA` a 1; y `VELLO` de vello fino. Cuántos
    pedazos de piel cambió: lo ya acabado no se toca otra vez (dos mallas comparten material)."""
    escala = max(act.rig.matrix_world.to_scale())
    hechos = 0
    for _m, arbol, piel in _pieles(act, propio=True):
        if _de_donde(piel.inputs["Specular IOR Level"], "piel_brillo") is not None:
            continue
        brillo = _intercalar(arbol, piel.inputs["Specular IOR Level"], "ShaderNodeMath", "piel_brillo", 0)
        brillo.operation = "MULTIPLY"
        brillo.inputs[1].default_value = BRILLO
        aspera = _intercalar(arbol, piel.inputs["Roughness"], "ShaderNodeMapRange", "piel_aspera", "Value")
        aspera.inputs["To Min"].default_value, aspera.inputs["To Max"].default_value = ASPERA, 1.0
        luz = _intercalar(arbol, piel.inputs["Subsurface Scale"], "ShaderNodeMath", "piel_luz", 0)
        luz.operation = "MULTIPLY"
        luz.inputs[1].default_value = escala
        piel.inputs["Sheen Weight"].default_value = VELLO
        hechos += 1
    return hechos


def de_plastico(act) -> list:
    """(material, lo que le falta) de cada pedazo de piel de `act` que sigue con el acabado de plástico (PIEL_DE_PLASTICO)."""
    escala = max(act.rig.matrix_world.to_scale())
    out = []
    for m, _arbol, piel in _pieles(act):
        brillo = _de_donde(piel.inputs["Specular IOR Level"], "piel_brillo")
        aspera = _de_donde(piel.inputs["Roughness"], "piel_aspera")
        luz = _de_donde(piel.inputs["Subsurface Scale"], "piel_luz")
        le_falta = falta(brillo.inputs[1].default_value if brillo is not None else 1.0,
                         aspera.inputs["To Min"].default_value if aspera is not None else None,
                         luz.inputs[1].default_value if luz is not None else 1.0, escala,
                         piel.inputs["Sheen Weight"].default_value)
        if le_falta:
            out.append((m.name, le_falta))
    return out
