"""Control de calidad del 2D ilustrado (Shorts de Enty Sports), sin armar el video (segundos, no minutos).

  python -m sports.calidad2d guiones-sports/005-*.json    revisa cada escena de un guion (ES y EN)
  python -m sports.calidad2d --matriz                      todos los deportes × tipos de escena (prueba de PR)
  python -m sports.calidad2d --cola                        los guiones que siguen en cola

Dibuja cada escena en varios momentos, con sus subtítulos, y mide las reglas 2D de CALIDAD.md: textos cortados en
la orilla, subtítulos encima de un número o título, números en la zona que tapa YouTube, siglas sueltas, escenas
vacías y escenas que truenan. Sale con código 1 si hay errores. Nunca detiene ni retrasa una publicación.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

from PIL import ImageStat

from . import config, ilustrado
from .calidad import DEPORTES

W, H = ilustrado.W, ilustrado.H
ORILLA = 24                 # px que deben quedar libres a cada lado
ZONA_UI = H * 0.80          # abajo de aquí YouTube pone título, canal y botones
PALABRAS = set(ilustrado.UNIDADES.values()) | set(ilustrado.EN) | set(ilustrado.EN.values()) | {
    "GOL", "MES", "VEZ", "DÍA", "OLÍMPICO", "TOP", "FIFA"}
TIPOS = [
    {"tipo": "pregunta"},
    {"tipo": "numero", "valor": "1970", "unidad": ""},
    {"tipo": "numero", "valor": "42", "unidad": "km"},
    {"tipo": "numero", "valor": "MEX"},
    {"tipo": "icono"},
    {"tipo": "icono", "objeto": "trofeo"},
    {"tipo": "comparacion", "items": [{"etiqueta": "12", "valor": "12"}, {"etiqueta": "20", "valor": "20"}],
     "unidad": "m"},
    {"tipo": "marcador", "local": "BRA", "visitante": "ITA", "goles_local": 4, "goles_visitante": 1},
    {"tipo": "linea_tiempo", "anios": [1930, 1970]},
    {"tipo": "cierre"},
]
FRASE = "En mil novecientos setenta, millones de personas vieron por primera vez el Mundial a colores en su casa."


def _choca(a, b) -> float:
    """Cuánto se enciman dos cajas, como fracción de la más chica."""
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    menor = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])) or 1
    return w * h / menor


def revisar_escena(nombre: str, plan: dict, frase: str, dur: float, idx: int, idioma: str) -> list[dict]:
    errores: list[dict] = []

    def err(regla, detalle, t):
        if not any(e["regla"] == regla and e["detalle"] == detalle for e in errores):
            errores.append({"escena": nombre, "idioma": idioma, "regla": regla, "detalle": detalle, "segundo": round(t, 2)})

    for etq in [str((plan.get("cifra") or {}).get(k, "")) for k in ("valor", "etiqueta")]:
        if re.fullmatch(r"[A-Z]{2,4}", etq) and etq not in PALABRAS:
            err("SIGLA_SUELTA", f"«{etq}» en la cifra: usa la bandera o la palabra completa", 0)
    dep = plan.get("_deporte", "")
    obj = str(plan.get("objeto", ""))
    estadio_ajeno = plan.get("lugar") == "estadio" and dep not in ("futbol", "americano")   # americano usa la cancha
    if dep and dep != "futbol" and (estadio_ajeno or obj in ("balon", "balon_clasico", "futbol")):
        err("OTRO_DEPORTE", f"{dep} dibujado con {'el estadio' if plan.get('lugar') == 'estadio' else 'el balón'} de fútbol", 0)
    if dep in ("atletismo", "natacion", "ciclismo") and (obj.startswith("balon") or obj.startswith("pelota")):
        err("OTRO_DEPORTE", f"{dep} con {obj}: aquí va medalla o el objeto del deporte", 0)
    habla = max(0.5, dur - config.SCENE_PAD_S)
    momentos = sorted({min(dur - 0.05, x) for x in (1.0, dur * 0.35, dur * 0.6, dur * 0.85, habla - 0.1)})
    for t in momentos:
        ilustrado.CAJAS = []
        try:
            img = ilustrado.dibujar_escena(plan, t, dur, idx, 11 + idx * 7, idioma)
            ilustrado.subtitulos(img, frase, t, habla)
        except Exception:
            err("ESCENA_FALLA", traceback.format_exc(limit=2).strip().splitlines()[-1][:160], t)
            break
        finally:
            cajas, ilustrado.CAJAS = ilustrado.CAJAS, None
        if max(ImageStat.Stat(img.convert("L")).stddev) < 6:
            err("ESCENA_VACIA", "el cuadro es casi de un solo color", t)
        caras = [c for c in cajas if c[4] == "cabeza"]
        cajas = [c for c in cajas if c[4] != "cabeza"]
        for c in cajas:
            if c[4] in ("cifra", "etiqueta", "titulo") and any(_choca(c, k) > 0.05 for k in caras):
                err("TEXTO_TAPA_CARA", f"{c[4]} «{c[5]}» encima de la cara de un personaje", t)
        for c in cajas:
            x0, y0, x1, y1, tipo, txt = c
            if x0 < ORILLA or x1 > W - ORILLA or y0 < 0 or y1 > H:
                err("TEXTO_CORTADO", f"{tipo} «{txt}» sale del cuadro ({x0:.0f}..{x1:.0f}, {y0:.0f}..{y1:.0f})", t)
            if tipo in ("cifra", "etiqueta", "titulo", "marcador") and y1 > ZONA_UI:
                err("TEXTO_EN_ZONA_UI", f"{tipo} «{txt}» abajo, donde lo tapa YouTube (y={y1:.0f})", t)
        subt = [c for c in cajas if c[4] == "subt"]
        otros = [c for c in cajas if c[4] != "subt"]
        for s in subt:
            for o in otros:
                if _choca(s, o) > 0.08:
                    err("SUBTITULO_TAPA_TEXTO", f"subtítulo «{s[5]}» encima de {o[4]} «{o[5]}»", t)
        for i, a in enumerate(otros):
            for b in otros[i + 1:]:
                if _choca(a, b) > 0.15 and {a[4], b[4]} != {"marcador"} and "marcador" not in (a[4], b[4]):
                    err("TEXTOS_ENCIMADOS", f"{a[4]} «{a[5]}» y {b[4]} «{b[5]}»", t)
    return errores


def _escenas_guion(ruta: Path) -> list[tuple]:
    g = json.loads(ruta.read_text(encoding="utf-8"))
    out = []
    for i, sc in enumerate(g["scenes"]):
        dep = sc.get("deporte", g.get("deporte", "futbol"))
        for idioma in ("es", "en"):
            frase = sc.get(f"narration_{idioma}", "")
            dur = max(2.5, len(frase.split()) * 0.36 + config.SCENE_PAD_S)
            out.append((f"{g['slug']}#{i}", {**ilustrado._plan(sc, i, dep), "_deporte": dep}, frase, dur, i, idioma))
    return out


def _matriz() -> list[tuple]:
    out = []
    for d in DEPORTES:
        for k, v in enumerate(TIPOS):
            for idioma in ("es", "en"):
                out.append((f"{d}/{v['tipo']}{k}", {**ilustrado._plan({"visual": v}, k, d), "_deporte": d}, FRASE, 5.0, k,
                            idioma))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.calidad2d")
    ap.add_argument("guiones", nargs="*")
    ap.add_argument("--matriz", action="store_true")
    ap.add_argument("--cola", action="store_true")
    a = ap.parse_args()
    escenas = _matriz() if a.matriz else []
    rutas = [Path(x) for x in a.guiones]
    if a.cola:
        from .guion import load_history
        hechos = {h["slug"] for h in load_history()}
        rutas += [p for p in sorted(config.GUIONES.glob("*.json"))
                  if json.loads(p.read_text(encoding="utf-8")).get("slug") not in hechos]
    for r in rutas:
        escenas += _escenas_guion(r)
    errores = []
    for e in escenas:
        errores += revisar_escena(*e)
    for e in errores:
        print(f"✗ {e['escena']} [{e['idioma']}] {e['regla']}: {e['detalle']} (segundo {e['segundo']})")
    print(f"\nEscenas 2D revisadas: {len(escenas)} (ES y EN) · errores: {len(errores)}")
    base = config.OUT / "calidad"
    base.mkdir(parents=True, exist_ok=True)
    (base / "resumen2d.json").write_text(json.dumps(errores, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
