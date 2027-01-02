"""Revisa que un cuento cumpla el formato antes de subirlo.  Uso: python -m enty.validar cuentos/*.json"""
import json
import sys

from .audio_gen import SFX
from .cast import DRAW, EXPRESSIONS
from .animate import LUGARES_OBJETO, MUEVES
from .dibujos import COLORES
from .scene import CIELOS, CON_COLOR, PLACES, PROPS, TIMES, WEATHER
from .story import load_history

ACTIONS = {"quieto", "saltar", "caminar", "volar", "temblar", "bailar", "saludar"}


def check(path: str, seen: set[str]) -> list[str]:
    errs = []
    st = json.load(open(path, encoding="utf-8"))
    for k in ("slug", "theme", "setting", "moral_es", "title_es", "title_en", "description_es", "description_en", "scenes"):
        if not st.get(k):
            errs.append(f"falta «{k}»")
    if st.get("slug") in seen:
        errs.append(f"el slug «{st.get('slug')}» ya existe")
    seen.add(st.get("slug"))
    for t in ("title_es", "title_en"):
        if len(st.get(t, "")) > 60:
            errs.append(f"{t} pasa de 60 caracteres")
    scenes = st.get("scenes", [])
    if len(scenes) not in (5, 6):
        errs.append(f"tiene {len(scenes)} escenas; deben ser 5 o 6")
    words = 0
    for i, sc in enumerate(scenes, 1):
        n = len(sc.get("narration_es", "").split())
        words += n
        if not 5 <= n <= 18:
            errs.append(f"escena {i}: {n} palabras en español (usa 8-14)")
        if sc.get("sonido") and sc["sonido"] not in SFX:
            errs.append(f"escena {i}: sonido «{sc['sonido']}» no existe")
        if sc.get("habla") and sc["habla"] not in {c.get("nombre") for c in sc.get("personajes", [])}:
            errs.append(f"escena {i}: «habla» debe ser un personaje de la escena")
        if not sc.get("narration_en"):
            errs.append(f"escena {i}: falta narration_en")
        esc = sc.get("escenario", {})
        if esc.get("lugar") not in PLACES:
            errs.append(f"escena {i}: lugar «{esc.get('lugar')}» no existe")
        if esc.get("hora") not in TIMES:
            errs.append(f"escena {i}: hora «{esc.get('hora')}» no existe")
        if esc.get("clima", "despejado") not in WEATHER:
            errs.append(f"escena {i}: clima «{esc.get('clima')}» no existe")
        if esc.get("cielo", "") not in CIELOS:
            errs.append(f"escena {i}: cielo «{esc.get('cielo')}» no existe")
        chars = sc.get("personajes", [])
        if not chars:
            errs.append(f"escena {i}: no hay personajes")
        if len(chars) > (5 if i == len(scenes) else 3):
            errs.append(f"escena {i}: demasiados personajes")
        for c in chars:
            if c.get("nombre") not in DRAW:
                errs.append(f"escena {i}: personaje «{c.get('nombre')}» no existe")
            if c.get("expresion", "feliz") not in EXPRESSIONS:
                errs.append(f"escena {i}: expresión «{c.get('expresion')}» no existe")
            if c.get("accion", "quieto") not in ACTIONS:
                errs.append(f"escena {i}: acción «{c.get('accion')}» no existe")
            if not 0.1 <= float(c.get("x", 0.5)) <= 0.9:
                errs.append(f"escena {i}: x de {c.get('nombre')} fuera de 0.15-0.85")
        for o in sc.get("objetos", []):
            if o.get("nombre") not in PROPS:
                errs.append(f"escena {i}: objeto «{o.get('nombre')}» no existe")
            if o.get("lugar", "suelo") not in LUGARES_OBJETO:
                errs.append(f"escena {i}: lugar de objeto «{o.get('lugar')}» no existe")
            if o.get("mueve") and o["mueve"] not in MUEVES:
                errs.append(f"escena {i}: mueve «{o['mueve']}» no existe (usa {', '.join(MUEVES)})")
            if o.get("lugar") in ("agua", "fondo") and esc.get("lugar") != "estanque":
                errs.append(f"escena {i}: «agua» solo sirve en el estanque")
            if o.get("color") and (o["color"] not in COLORES or o.get("nombre") not in CON_COLOR):
                errs.append(f"escena {i}: {o.get('nombre')} no se puede pintar de «{o['color']}»")
    if not 45 <= words <= 90:
        errs.append(f"el cuento tiene {words} palabras en español; apunta a 55-80 (30-38 s)")
    return errs


def main() -> None:
    seen = {h["slug"] for h in load_history()}
    bad = 0
    for path in sys.argv[1:]:
        errs = check(path, seen)
        print(("OK  " if not errs else "MAL ") + path)
        for e in errs:
            print("   -", e)
        bad += bool(errs)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
