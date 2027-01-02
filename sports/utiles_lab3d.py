"""Las cosas de las que trata un Short, en 3D (en 2D son las de sports/utiles.py): la bolsita de brea del pitcher, los dos gorros
de natación, las señas del voleibol de playa, las uñas del cátcher y el balón tricolor de la ABA.

Cada modelo recibe `pos` (su centro) y `alto`, igual que los de sports/modelos_lab3d.py, y mira a la cámara (-y).
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy

from sports import modelos_lab3d as M, sets_lab3d as S

OBJETOS = {"bolsa_brea", "gorros_natacion", "sena_uno", "sena_dos", "mano_unas"}
CHICO = {"bolsa_brea": 0.8, "gorros_natacion": 1.35, "sena_uno": 2.1, "sena_dos": 2.1, "mano_unas": 1.9}
GRANDE = {"bolsa_brea": 2.0, "gorros_natacion": 2.5, "sena_uno": 2.6, "sena_dos": 2.6, "mano_unas": 2.6}
PLANOS = OBJETOS - {"bolsa_brea"}            # se mecen de frente: de canto o de espaldas no se entienden
PIEL = (0.33, 0.145, 0.07)          # la de quien actúa (Rain)
ROJO, AZUL, BLANCO = (0.62, 0.02, 0.03), (0.02, 0.08, 0.42), (0.86, 0.86, 0.84)


def _malla(nombre: str, v: list, caras: list, mat):
    m = bpy.data.meshes.new(nombre)
    m.from_pydata(v, [], caras)
    m.update()
    for p in m.polygons:
        p.use_smooth = True
    m.materials.append(mat)
    o = bpy.data.objects.new(nombre, m)
    bpy.context.collection.objects.link(o)
    return o


def _torno(nombre: str, perfil: list, mat, onda=None, n: int = 96):
    """Gira el perfil [(radio, z)] alrededor de z. `onda(a, k)` ensancha el radio en el ángulo `a` del aro `k`."""
    v, caras = [], []
    for k, (r, z) in enumerate(perfil):
        for j in range(n):
            a = 2 * math.pi * j / n
            q = r * (1 + (onda(a, k / (len(perfil) - 1)) if onda else 0))
            v.append((q * math.cos(a), q * math.sin(a), z))
    for k in range(len(perfil) - 1):
        for j in range(n):
            i = (j + 1) % n
            caras.append((k * n + j, k * n + i, (k + 1) * n + i, (k + 1) * n + j))
    return _malla(nombre, v, caras, mat)


# ---------------------------------------------------------------- la bolsita de brea

def bolsa_brea(pos, alto: float):
    """Saquito de manta amarrado con un cordón, con sus pliegues y el polvo de brea alrededor."""
    E, h = S.E, alto
    manta, cordon = E.material("lab_manta", (0.82, 0.78, 0.68), 0.95), E.material("lab_cordon_b", (0.55, 0.04, 0.03), 0.6)
    polvo = E.material("lab_brea", (0.93, 0.92, 0.88), 1.0)
    perfil = [(0.02, -0.5), (0.24, -0.5), (0.36, -0.46), (0.44, -0.36), (0.47, -0.22), (0.45, -0.06), (0.37, 0.08), (0.25, 0.18), (0.15, 0.24),
              (0.125, 0.28), (0.15, 0.32), (0.22, 0.4), (0.27, 0.48), (0.255, 0.5), (0.2, 0.42), (0.1, 0.33), (0.01, 0.31)]
    fino = []                                               # el perfil, redondeado entre punto y punto
    for a, b in zip(perfil, perfil[1:]):
        fino += [(a[0] + (b[0] - a[0]) * t / 4, a[1] + (b[1] - a[1]) * t / 4) for t in range(4)]
    fino.append(perfil[-1])

    def pliegues(a, u):                                     # nacen en el cordón y se pierden hacia el fondo
        fuerza = 0.11 * max(0.0, min(1.0, (u - 0.12) / 0.45))
        return fuerza * (0.7 * math.sin(11 * a) + 0.3 * math.sin(7 * a + 1.3)) + 0.02 * math.sin(3 * a + 0.6)
    partes = [_torno("saco", [(r * h, z * h) for r, z in fino], manta, pliegues)]
    partes.append(M._cuerda([(0.15 * h * math.cos(a), 0.15 * h * math.sin(a), 0.28 * h) for a in (2 * math.pi * k / 40 for k in range(40))],
                            0.026 * h, cordon, True))
    for s in (-1, 1):                                       # las puntas del moño
        partes.append(M._cuerda([(0.02 * s * h, -0.155 * h, 0.28 * h), (0.09 * s * h, -0.2 * h, 0.22 * h), (0.13 * s * h, -0.27 * h, 0.1 * h)], 0.017 * h, cordon))
    for k in range(13 if alto > 0.5 else 0):                # el polvo que suelta, al pie; en la mano parecía un plato
        a = math.pi * (1.0 + k / 12)
        r = (0.06 + 0.035 * ((k * 7) % 5) / 4) * h
        partes.append(S._pon(M._bola((0.5 * h * math.cos(a), 0.44 * h * math.sin(a), -0.5 * h + 0.45 * r), (r * 1.25, r * 1.1, r * 0.7)), "polvo", polvo))
    return S._juntar(partes, "bolsa_brea", pos)


# ---------------------------------------------------------------- los dos gorros

def _gorro(r: float, z: float, mat, arrugas: float):
    """Gorro de natación vacío: media cúpula alargada con su orilla. `arrugas`: las del látex en el agua."""
    perfil = [(r * math.cos(t) ** 0.8, z + 1.02 * r * math.sin(t)) for t in (math.pi / 2 * k / 26 for k in range(27))]
    perfil = [(r * 0.94, z + 0.012 * r), (r * 0.97, z - 0.03 * r), (r * 1.02, z - 0.02 * r)] + perfil[:-1] + [(0.001, z + 1.02 * r)]

    def onda(a, u):
        return arrugas * math.sin(9 * a + 14 * u) * math.sin(23 * u + 2 * math.sin(3 * a)) * (1 - u) if 0.1 < u < 0.95 else 0
    return _torno("gorro", perfil, mat, onda)


def gorros_natacion(pos, alto: float):
    """El de silicón, liso y brillante, arriba; el de látex, más chico y arrugado, abajo: uno va encima del otro."""
    E, h = S.E, alto
    silicon, latex = E.material("lab_silicon", (0.01, 0.16, 0.72), 0.16), E.material("lab_latex", (0.95, 0.55, 0.03), 0.5)
    r = 0.4 * h
    partes = [_gorro(0.9 * r, -0.5 * h + 0.03 * r, latex, 0.045), _gorro(1.06 * r, 0.06 * h, silicon, 0.0)]
    partes[1].scale.y = partes[0].scale.y = 1.12
    o = S._juntar(partes, "gorros_natacion", pos)
    return o


# ---------------------------------------------------------------- la mano que hace señas

def _mano(pos, alto: float, arriba: int, nombre: str, unas=None):
    """Mano derecha de pie sobre su muñeca, con la palma a la cámara y `arriba` dedos estirados (los demás, doblados con el
    pulgar encima). Con `unas` se ve por el dorso, con las uñas pintadas de ese color."""
    E, h = S.E, alto
    piel = E.material("lab_piel_sena", PIEL, 0.5)
    frente = -1.0                                           # hacia la cámara: la palma
    q = lambda x, y, z: (x * h, y * h, z * h)               # noqa: E731
    bolas = [M._bola(q(0, 0, -0.14), (0.2 * h, 0.085 * h, 0.17 * h)), M._bola(q(0.0, 0, -0.03), (0.2 * h, 0.075 * h, 0.1 * h)),
             M._bola(q(-0.1, 0.03 * frente, -0.18), (0.1 * h, 0.08 * h, 0.13 * h))]
    bolas += M._miembro(q(0, 0.01, -0.44), q(0, 0, -0.24), 0.108 * h, 0.115 * h)
    piezas, unitas = [], []
    largos = ((-0.145, 0.4, 0.048), (-0.05, 0.45, 0.05), (0.047, 0.42, 0.048), (0.138, 0.35, 0.042))      # índice … meñique
    for k, (x, z, r) in enumerate(largos):
        if k < arriba:
            abre = (k - (arriba - 1) / 2) * (0.055 if arriba < 4 else 0.035)
            punta = q(x + abre, 0, z)
            piezas.append(M._miembro(q(x * 0.93, 0, 0.02), punta, r * 1.08 * h, r * 0.92 * h))
            if unas:
                unitas.append((punta[0], -r * 0.86 * h, punta[2] - 0.012 * h, r * 0.66 * h))
        else:                                               # doblado: sube al nudillo, baja por delante y se mete a la palma
            piezas.append(M._miembro(q(x, 0, 0.02), q(x, 0.06 * frente, 0.085), r * 1.1 * h, r * 1.08 * h)
                          + M._miembro(q(x, 0.06 * frente, 0.085), q(x, 0.135 * frente, 0.01), r * 1.08 * h, r * h)
                          + M._miembro(q(x, 0.135 * frente, 0.01), q(x, 0.1 * frente, -0.08), r * h, r * 0.92 * h))
    if arriba < 4:                                          # el pulgar cruza sobre los dedos doblados
        codo, punta = q(-0.19, 0.12 * frente, -0.1), q(0.075, 0.185 * frente, -0.055)
        piezas.append(M._miembro(q(-0.14, 0.05 * frente, -0.24), codo, 0.062 * h, 0.056 * h) + M._miembro(codo, punta, 0.056 * h, 0.047 * h))
    else:
        codo, punta = q(-0.25, -0.02, -0.1), q(-0.33, -0.03, 0.04)
        piezas.append(M._miembro(q(-0.12, 0, -0.24), codo, 0.066 * h, 0.056 * h) + M._miembro(codo, punta, 0.056 * h, 0.048 * h))
        if unas:
            unitas.append((punta[0], punta[1] - 0.041 * h, punta[2] - 0.01 * h, 0.033 * h))
    partes = [M._piel(bolas, h, piel, 8)] + [M._piel(b, 0.8 * h, piel, 3) for b in piezas]       # cada dedo por su lado: se ven las divisiones
    if unas:
        pinta = E.material("lab_una", unas, 0.15)
        partes += [S._pon(M._bola((x, y, z), (r, 0.28 * r, 1.25 * r)), "una", pinta) for x, y, z, r in unitas]
    puno = E.material("lab_puno_sena", (0.02, 0.3, 0.3), 0.7)          # el puño de tela donde termina la muñeca
    partes.append(_torno("puno", [(0.1 * h, -0.5 * h), (0.135 * h, -0.5 * h), (0.145 * h, -0.48 * h), (0.145 * h, -0.39 * h), (0.135 * h, -0.37 * h), (0.1 * h, -0.37 * h)], puno))
    return S._juntar(partes, nombre, pos)


# ---------------------------------------------------------------- el balón de la ABA

def _gajos() -> Path:
    """Los ocho gajos del balón tricolor, en la proyección del balón de básquet: cuatro de ancho por dos de alto."""
    from PIL import Image, ImageDraw
    w, h = 2048, 1024
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    rojo, azul, blanco, raya = (200, 26, 38), (28, 58, 158), (244, 244, 240), (22, 22, 26)
    for fila, colores in enumerate(((rojo, blanco, azul, rojo, blanco, azul, rojo, blanco), (azul, rojo, blanco, azul, rojo, blanco, azul, rojo))):
        for k, c in enumerate(colores):
            d.rectangle((k * w // 8, fila * h // 2, (k + 1) * w // 8, (fila + 1) * h // 2), fill=c)
    for k in range(9):
        d.rectangle((k * w // 8 - 7, 0, k * w // 8 + 7, h), fill=raya)
    d.rectangle((0, h // 2 - 7, w, h // 2 + 7), fill=raya)
    destino = S.E.TEX / "balon_tricolor.png"
    im.save(destino)
    return destino


def tricolor():
    return S.E.material("lab_tricolor", rough=0.55, imagen=_gajos())


def objeto(nombre: str, pos, alto: float):
    if nombre == "bolsa_brea":
        return bolsa_brea(pos, alto)
    if nombre == "gorros_natacion":
        return gorros_natacion(pos, alto)
    if nombre == "mano_unas":
        return _mano(pos, alto, 4, nombre, unas=(0.95, 0.2, 0.01))
    return _mano(pos, alto, {"sena_uno": 1, "sena_dos": 2}[nombre], nombre)
