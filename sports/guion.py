"""Guiones de Enty Sports: cargar, validar y llevar el historial.

Uso:  python -m sports.guion guiones-sports/*.json     # valida antes de subir
"""
import json
import re
import sys
from datetime import date

from . import config
from .graficos import DEPORTES, OBJETOS, TIPOS
from .musica import SFX

UNITS = {"h", "min", "s", "m", "km", "yd", "ft", "kg", "g", "cm", "mm", "km/h", "m/s", "%", "x", "vs", "°"}
ON_SCREEN = ("valor", "unidad", "etiqueta", "texto", "local", "visitante", "goles_local", "goles_visitante", "extra")
NEUTRAL_TOKEN = re.compile(r"^([0-9.,:'\"%+\-–x×/°]+|[A-Z0-9]{1,4}|[0-9]+(h|min|s|m|km|kg|cm|mm|°)|\?)$")


def load_history() -> list[dict]:
    if config.HISTORY_FILE.exists():
        return json.loads(config.HISTORY_FILE.read_text(encoding="utf-8"))
    return []


def save_to_history(g: dict, **extra) -> None:
    hist = load_history()
    hist.append({"date": date.today().isoformat(), "slug": g["slug"], "title_es": g["title_es"],
                 "deporte": g.get("deporte"), "tema": g.get("tema"), **extra})
    config.HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.HISTORY_FILE.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


def _neutral(text: str) -> bool:
    for tok in str(text).split():
        if tok.lower() in UNITS or NEUTRAL_TOKEN.match(tok):
            continue
        return False
    return True


def check(g: dict, seen: set[str] | None = None, al_escribir: bool = False) -> list[str]:
    """Errores del guion. `al_escribir` agrega lo que se le exige al guionista antes de subirlo (la producción
    no se detiene por eso si un guion viejo ya está en cola)."""
    errs = []
    for k in ("slug", "deporte", "tema", "title_es", "title_en", "description_es", "description_en", "fuentes", "scenes"):
        if not g.get(k):
            errs.append(f"falta «{k}»")
    if seen is not None:
        if g.get("slug") in seen:
            errs.append(f"el slug «{g.get('slug')}» ya existe")
        seen.add(g.get("slug"))
    if g.get("deporte") not in DEPORTES:
        errs.append(f"deporte «{g.get('deporte')}» no válido ({', '.join(DEPORTES)})")
    srcs = [s for s in g.get("fuentes", []) if str(s).startswith("http")]
    if len(srcs) < 2:
        errs.append("necesita al menos 2 fuentes (URL) que confirmen el dato")
    for t in ("title_es", "title_en"):
        if len(g.get(t, "")) > 70:
            errs.append(f"{t} pasa de 70 caracteres")
    scenes = g.get("scenes", [])
    if not 5 <= len(scenes) <= 7:
        errs.append(f"tiene {len(scenes)} escenas; deben ser de 5 a 7")
    words = sum(len(sc.get("narration_es", "").split()) for sc in scenes)
    if not 55 <= words <= 115:
        errs.append(f"la narración en español tiene {words} palabras; deben ser de 55 a 115")
    errs += check_scenes(scenes)
    if scenes and scenes[0].get("visual", {}).get("tipo") not in ("pregunta", "numero", "marcador", "icono"):
        errs.append("la escena 1 debe ser un gancho: pregunta, numero, marcador o icono")
    if al_escribir:  # Shorts de 20 a 30 s (Analytics del 20 dic: se van entre el segundo 4 y el 9)
        if len(scenes) != 5:
            errs.append(f"tiene {len(scenes)} escenas; un Short nuevo lleva 5")
        if not 55 <= words <= 70:
            errs.append(f"la narración en español tiene {words} palabras; un Short nuevo lleva de 55 a 70 (22 a 28 s)")
    if al_escribir and scenes:
        es, en = (str(scenes[0].get(k, "")).strip() for k in ("narration_es", "narration_en"))
        if not es.startswith("¿") or "?" not in es or "?" not in en:
            errs.append("la escena 1 debe abrir con una pregunta que presente el tema: en español empieza con «¿» "
                        "(\"¿Te imaginas un partido de tenis que dura tres días?\") y en inglés lleva «?»")
    if al_escribir and g.get("variantes") is not None:   # laboratorio de arranque: la otra mitad de la semana
        from . import laboratorio

        conocidas = {p.get("id") for p in laboratorio.pruebas()}
        for pid in g["variantes"] if isinstance(g["variantes"], dict) else ["?"]:
            if pid not in conocidas:
                errs.append(f"la variante «{pid}» no está en el calendario del laboratorio (data/sports/laboratorio.json)")
            else:
                errs += [f"variante «{pid}»: {e}" for e in laboratorio.errores_variante(g, pid)]
    return errs


def check_scenes(scenes: list[dict], prefix: str = "escena") -> list[str]:
    """Revisa cada escena (narración, visual, textos en pantalla). La usan los Shorts y los videos largos."""
    errs = []
    for i, sc in enumerate(scenes, 1):
        for k in ("narration_es", "narration_en", "visual"):
            if not sc.get(k):
                errs.append(f"escena {i}: falta «{k}»")
        if len(sc.get("narration_es", "").split()) > 26:
            errs.append(f"escena {i}: más de 26 palabras; pártela")
        v = sc.get("visual", {})
        if v.get("tipo") not in TIPOS:
            errs.append(f"escena {i}: visual.tipo «{v.get('tipo')}» no válido ({', '.join(TIPOS)})")
        if v.get("objeto") and v["objeto"] not in OBJETOS:
            errs.append(f"escena {i}: objeto «{v['objeto']}» no válido ({', '.join(OBJETOS)})")
        if sc.get("deporte") and sc["deporte"] not in DEPORTES:
            errs.append(f"escena {i}: deporte «{sc['deporte']}» no válido")
        if sc.get("sonido") and sc["sonido"] not in SFX:
            errs.append(f"escena {i}: sonido «{sc['sonido']}» no válido ({', '.join(SFX)})")
        shown = [v.get(k) for k in ON_SCREEN if v.get(k) not in (None, "")]
        shown += [x for it in v.get("items", []) for x in (it.get("etiqueta"), it.get("valor"))]
        shown += v.get("anios", [])
        equipos = [v.get("local"), v.get("visitante")] if v.get("tipo") == "marcador" else []   # el nombre de un club no se traduce
        for txt in shown:
            if txt not in equipos and not _neutral(str(txt)):
                errs.append(f"escena {i}: «{txt}» no es neutral al idioma (usa números, años, siglas de 3 letras o unidades)")
            if len(str(txt)) > (14 if txt in equipos else 12):
                errs.append(f"escena {i}: «{txt}» es muy largo para la pantalla (máx. 12 caracteres)")
        if v.get("tipo") == "marcador" and not all(v.get(k) not in (None, "") for k in ("local", "visitante", "goles_local", "goles_visitante")):
            errs.append(f"escena {i}: el marcador necesita local, visitante, goles_local y goles_visitante")
        if v.get("tipo") == "comparacion" and not 2 <= len(v.get("items", [])) <= 3:
            errs.append(f"escena {i}: la comparación necesita 2 o 3 items")
        if v.get("gana") not in (None, "mayor", "menor"):
            errs.append(f"escena {i}: «gana» solo puede ser \"mayor\" o \"menor\" (quién festeja en la comparación)")
        if v.get("tipo") == "linea_tiempo" and not 2 <= len(v.get("anios", [])) <= 4:
            errs.append(f"escena {i}: la línea de tiempo necesita de 2 a 4 años")
    return [e.replace("escena ", f"{prefix} ", 1) if prefix != "escena" else e for e in errs]


def load(path: str) -> dict:
    g = json.loads(open(path, encoding="utf-8").read())
    errs = check(g)
    if errs:
        raise ValueError(f"{path}:\n  - " + "\n  - ".join(errs))
    return g


def main(paths: list[str]) -> None:
    seen = {h["slug"] for h in load_history()}
    bad = 0
    for p in paths:
        errs = check(json.load(open(p, encoding="utf-8")), seen, al_escribir=True)
        print(("✗ " if errs else "✓ ") + p)
        for e in errs:
            print("   -", e)
        bad += bool(errs)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
