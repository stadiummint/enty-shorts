"""Cómo lleva el palo quien patina con el disco en el laboratorio 3D (`hockey_lab3d.patinar`), sin Blender.

Solo lo usa el laboratorio (ENTY_3D_LAB=1). Nació el 30 dic: el palo iba en el mismo lugar para todos y, con los brazos de quien
actúa (más cortos que los del muñeco), las muñecas se quebraban de lado hasta 10.6 grados más de lo que dan (114, 144 y 163).
Aquí cada cuerpo lleva el palo donde sus manos lo empuñan bien: el lugar se buscó probando miles, con todo el vaivén del disco y
sin acercar las manos a la barbilla. Todo va en tamaños del personaje, visto desde quien patina: +x a su izquierda, -y al frente.
Los codos salen a su lado, hacia atrás y hacia abajo; los pulgares, hacia la punta del mango.
"""
from __future__ import annotations

import math

from sports import manos_lab3d as M, talla_lab3d

R_MANGO = 0.036 / 2.1
# de cada cuerpo (el muñeco, Rain y Snow): lo que mide el palo, dónde van la punta del mango y la hoja, dónde agarra cada mano
# (desde la punta, en partes del palo), los grados que cada puño gira alrededor del mango y hacia dónde sale cada codo
LLEVA = {
    None: {"largo": 1.24, "punta": (0.251, -0.511, 1.104), "hoja": (-0.349, -0.697, 0.035), "manos": {"l": 0.099, "r": 0.19},
           "voltea": {"l": -8.9, "r": -14.0}, "codos": {"l": (0.3, 1.0, -1.0), "r": (-0.648, 0.672, -0.132)}},
    "rain": {"largo": 1.09, "punta": (-0.031, -0.600, 1.049), "hoja": (-0.292, -0.310, 0.035), "manos": {"l": 0.062, "r": 0.17},
             "voltea": {"l": 10.7, "r": -19.3}, "codos": {"l": (0.731, 0.485, -0.860), "r": (-0.3, 1.0, -1.0)}},
    "snow": {"largo": 1.24, "punta": (0.224, -0.507, 1.073), "hoja": (-0.454, -0.483, 0.035), "manos": {"l": 0.05, "r": 0.17},
             "voltea": {"l": -15.6, "r": -21.2}, "codos": {"l": (0.3, 1.0, -1.0), "r": (-0.890, 0.491, -0.981)}},
}
VAIVEN = 0.6      # cuánto sigue el palo al disco de un lado al otro: con más, el codo del más bajo se mete al cuerpo


def de(quien: dict) -> dict:
    """Cómo lo lleva `quien` (sus medidas, de `talla_lab3d.CUERPO`)."""
    return LLEVA[next(k for k, c in talla_lab3d.CUERPO.items() if c is quien or c == quien)]


def brazos(quien: dict, rota, torso, disco: float, sube: float = 0.0) -> dict:
    """El palo y los dos brazos, vistos desde quien patina: `hoja` (el talón de la hoja), `palo` (de la hoja a la punta del
    mango) y de cada lado lo de `manos_lab3d.empuna`. `rota` y `torso`: los ejes y el lugar de su torso; `disco`, de -1 a 1,
    de qué lado de la hoja va el disco; `sube`, lo que la punta sube con la zancada."""
    como = de(quien)
    va = VAIVEN * disco
    punta = M._mas(como["punta"], (0.02 * va, 0.0, sube))
    hoja = M._mas(como["hoja"], (0.13 * va, 0.02 * abs(va), 0.0))
    palo = M._uni(M._mas(punta, hoja, -1.0))
    sale = {"hoja": hoja, "palo": palo}
    hx, hy, hz = quien["hombro"]
    for lado, sx in (("l", 1.0), ("r", -1.0)):
        hombro = M._mas(tuple(sum(fila[k] * v for k, v in enumerate((sx * hx, hy, hz))) for fila in rota), torso)
        centro = M._mas(hoja, palo, como["largo"] * (1 - como["manos"][lado]))
        sale[lado] = M.empuna(hombro, centro, palo, lado, quien, M._uni(como["codos"][lado]), R_MANGO, como["voltea"][lado])
    return sale
