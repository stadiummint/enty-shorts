"""Control de calidad de los Shorts de Enty Stories: mide en cada escena, sin renderizar, los errores de
composición que ya se vieron en un video (catálogo en CALIDAD.md).

    python -m enty.calidad --cola        # cuentos que todavía no se publican
    python -m enty.calidad --todos       # todos los cuentos de cuentos/
    python -m enty.calidad cuentos/015-*.json

Sale con código 1 si encuentra algún error. Nunca detiene una publicación: se corre en los pull requests y en la
revisión diaria para corregir el código de los siguientes videos.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from . import config
from .animate import (BASE_HEIGHT, BORDE, FLYERS, LUGARES_OBJETO, PASO, SIZE, ancho, caja_objeto, colocar, colocar_objetos,
                      en_suelo, sin_sol)
from .cast import OJOS_CERRADOS
from .render import MARCA_ANCHO, MARCA_X, MARCA_Y
from .scene import BG_W, GROUND_Y, sol

ESCALA = BG_W / config.WIDTH        # px del fondo por px del video
RADIO_SOL = 130                     # con el halo
OBJETO_ENCIMADO = 0.35              # parte del ancho de un objeto del suelo que puede quedar sobre otro
# Parte del dibujo (de arriba abajo, en fracción del alto) que de verdad tiene trazo: el resto es transparente.
ALTO_VISIBLE = {"enty": (0.02, 0.98), "tito": (0.19, 0.94), "lumi": (0.03, 1.0), "kiki": (0.17, 0.97),
                "nubi": (0.24, 0.73)}

# Lo que la voz dice que se ve y el dibujo tiene que mostrar (revisión del 22 dic: el arcoíris de «El regalo de Nubi»,
# el castillo de «Lumi y los celos» y la catarina de «El bichito de la hoja» no aparecían).
VOZ_OBJETO = {r"\bcatarina": "catarina", r"\bcastillo": "castillo", r"\b(rana|ranita)s?\b": "rana"}
VOZ_LIBRO_CERRADO = r"cerr(ó|ado|adito|aron|ar) (el|su) (libro|cuento)|libro,? (ya )?cerrad"
VOZ_ARCOIRIS = r"\b(aparec\w*|sale|salió|hay|mir\w*|pint\w*)\b[^.!?]*\barco ?[ií]ris"
VOZ_SIN_LUNA = r"dónde está la luna|luna[^.!?]*no se ve|no se ve[^.!?]*luna"
# Alguien duerme, bosteza o cierra los ojos en esta escena (no «dormido» como adjetivo de otra cosa).
VOZ_OJOS = (r"cierra los oj|cerró los oj|ojitos cerrados|ojos cerrados|se cierran los ojitos|\bbostez(a|ó|ando)\b"
            r"|quedan? dormid|quedarse dormid|quedó dormid|\bse dur(mió|mieron|men|erme)\b|\bzzz")


def revisar_voz(sc: dict) -> list[str]:
    """Compara lo que dice la voz con lo que pide el dibujo de la escena."""
    voz, esc = sc.get("narration_es", "").lower(), sc.get("escenario", {})
    objetos = {o.get("nombre") for o in sc.get("objetos", [])}
    errores = [f"VOZ_SIN_DIBUJO la voz nombra «{o}» y no está en `objetos`"
               for patron, o in VOZ_OBJETO.items() if re.search(patron, voz) and o not in objetos]
    if re.search(VOZ_LIBRO_CERRADO, voz) and "libro" in objetos:
        errores.append("LIBRO_ABIERTO la voz dice que el libro está cerrado y se dibuja abierto: usa `libro_cerrado`")
    if re.search(VOZ_ARCOIRIS, voz) and esc.get("cielo") != "arcoiris":
        errores.append("VOZ_SIN_DIBUJO la voz enseña un arcoíris: pon `\"cielo\": \"arcoiris\"` en el escenario")
    if re.search(VOZ_SIN_LUNA, voz) and esc.get("hora") == "noche" and esc.get("cielo") != "sin_luna":
        errores.append("LUNA_VISIBLE la voz dice que la luna no está: pon `\"cielo\": \"sin_luna\"` en el escenario")
    if re.search(VOZ_OJOS, voz) and not re.search(r"(girasol|flor|estrella)\w* (ya )?bostez", voz) and not any(c.get("expresion") in OJOS_CERRADOS for c in sc.get("personajes", [])):
        errores.append("OJOS_ABIERTOS la voz dice que alguien duerme, bosteza o cierra los ojos: usa «dormido» o «bostezo»")
    return errores


def _caja_personaje(c: dict, tops: list[tuple[float, float, float]]) -> tuple[float, float, float, float]:
    n = c["nombre"]
    h = BASE_HEIGHT[n] * SIZE.get(c.get("tamano", "normal"), 1.0) * c.get("_k", 1.0)
    medio = ancho(n, c) / 2
    x = float(c.get("x", 0.5)) * BG_W
    izq, der = x - medio, x + medio
    if c.get("accion") == "caminar":
        li, ld = c.get("_libre", (BG_W, BG_W))
        izq -= min(PASO * BG_W, li)
        der += min(PASO * BG_W, ld)
    if n in FLYERS:
        base = GROUND_Y - 260 + (0 if n != "nubi" else -420)
        for gx, gtop, gw in tops:
            if abs(gx - x) < (gw + h * 0.8) / 2:
                base = min(base, gtop - 30)
        izq, der = izq - 24, der + 24
        arriba, abajo = ALTO_VISIBLE[n]
        return izq, base - h * (1 - arriba) - 52, der, base - h * (1 - abajo) + 52
    base = GROUND_Y + 170
    salto = 150 if c.get("accion") == "saltar" else 22 if c.get("accion") == "caminar" else 0
    arriba, abajo = ALTO_VISIBLE[n]
    return izq, base - h * (1 - arriba) - salto, der, base - h * (1 - abajo)


def _cruza(a, b, margen: float = 0.0) -> bool:
    return a[0] + margen < b[2] and b[0] + margen < a[2] and a[1] + margen < b[3] and b[1] + margen < a[3]


def revisar_escena(sc: dict) -> list[str]:
    esc = sc.get("escenario", {})
    chars = [c for c in colocar(sc.get("personajes", [])) if c.get("nombre") in BASE_HEIGHT]
    tops = []
    for c in chars:
        if c["nombre"] not in FLYERS:
            h = BASE_HEIGHT[c["nombre"]] * SIZE.get(c.get("tamano", "normal"), 1.0) * c.get("_k", 1.0)
            tops.append((float(c.get("x", 0.5)) * BG_W, GROUND_Y + 170 - h, h))
    cajas = [(c["nombre"], _caja_personaje(c, tops)) for c in chars]
    errores = []

    suelo = [(n, k) for n, k in cajas if n not in FLYERS]
    for i, (n1, k1) in enumerate(suelo):
        for n2, k2 in suelo[i + 1:]:
            if _cruza(k1, k2):
                errores.append(f"PERSONAJES_ENCIMADOS {n1} y {n2}")

    if esc.get("lugar") != "cueva" and not sin_sol(esc):
        sx, sy = sol(esc.get("hora", "dia"))
        caja_sol = (sx - RADIO_SOL, sy - RADIO_SOL, sx + RADIO_SOL, sy + RADIO_SOL)
        for n, k in cajas:
            if _cruza(caja_sol, k):
                errores.append(f"SOL_TAPA_PERSONAJE {n}")

    for n, k in cajas:
        if k[0] < BORDE - 1 or k[2] > BG_W - BORDE + 1:
            errores.append(f"PERSONAJE_CORTADO {n}")

    for o in sc.get("objetos", []):
        if o.get("lugar", "suelo") not in LUGARES_OBJETO:
            errores.append(f"OBJETO_SIN_LUGAR {o.get('nombre')} en «{o.get('lugar')}» (se dibujaría en el suelo)")

    # Los objetos del suelo van delante de los personajes; lo que no puede pasar es que uno esconda a otro.
    puestos = [(o.get("nombre"), caja_objeto(o)) for o in colocar_objetos(sc.get("objetos", []), chars) if en_suelo(o)]
    for i, (n1, a) in enumerate(puestos):
        for n2, b in puestos[i + 1:]:
            if min(a[2], b[2]) - max(a[0], b[0]) > OBJETO_ENCIMADO * min(a[2] - a[0], b[2] - b[0]):
                errores.append(f"OBJETO_TAPADO {n1} y {n2} no caben juntos en el suelo: quita uno")

    lado = config.WIDTH * MARCA_ANCHO
    marca = (MARCA_X * ESCALA, MARCA_Y * ESCALA, (MARCA_X + lado) * ESCALA, (MARCA_Y + lado) * ESCALA)
    for n, k in cajas:
        if _cruza(marca, k):
            errores.append(f"MARCA_TAPA_PERSONAJE {n}")
    return errores + revisar_voz(sc)


def revisar(path: Path) -> list[str]:
    d = json.loads(path.read_text(encoding="utf-8"))
    return [f"{path.name} escena {i + 1}: {e}" for i, sc in enumerate(d.get("scenes", [])) for e in revisar_escena(sc)]


def _cola() -> list[Path]:
    hist = config.HISTORY_FILE
    hechos = {h.get("slug") for h in json.loads(hist.read_text(encoding="utf-8"))} if hist.exists() else set()
    return [p for p in sorted((config.ROOT / "cuentos").glob("*.json"))
            if json.loads(p.read_text(encoding="utf-8")).get("slug") not in hechos]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("guiones", nargs="*")
    ap.add_argument("--cola", action="store_true")
    ap.add_argument("--todos", action="store_true")
    a = ap.parse_args(argv)
    paths = [Path(g) for g in a.guiones]
    if a.todos:
        paths += sorted((config.ROOT / "cuentos").glob("*.json"))
    elif a.cola:
        paths += _cola()
    errores = [e for p in paths for e in revisar(p)]
    for e in errores:
        print(e)
    print(f"{len(paths)} cuentos revisados, {len(errores)} errores")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
