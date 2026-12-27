"""Control de calidad 3D de Enty Sports, sin renderizar (minutos, no horas).

  python -m sports.calidad guiones-sports/005-*.json     revisa cada escena de un guion
  python -m sports.calidad --matriz                       revisa todos los deportes × tipos de escena (prueba de PR)
  python -m sports.calidad --cola                         revisa los guiones que siguen en cola

Escribe salida/calidad/<nombre>.json y un resumen. Sale con código 1 si hay errores, para que la prueba del pull
request no deje pasar un cambio que regrese un error ya corregido. Las reglas y su historia están en CALIDAD.md.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import config
from .graficos import BLENDER_PY

DEPORTES = ["futbol", "basquet", "tenis", "beisbol", "voleibol", "americano", "golf", "hockey", "atletismo",
            "natacion", "ciclismo", "general"]
TIPOS = [
    {"tipo": "pregunta"},
    {"tipo": "numero", "valor": "1970", "unidad": "MEX"},
    {"tipo": "icono"},
    {"tipo": "icono", "objeto": "trofeo"},
    {"tipo": "icono", "objeto": "medalla"},
    {"tipo": "comparacion", "items": [{"etiqueta": "12", "valor": "12"}, {"etiqueta": "20", "valor": "20"}]},
    {"tipo": "marcador", "local": "URU", "visitante": "San Lorenzo", "goles_local": 4, "goles_visitante": 2, "extra": "1930"},
    {"tipo": "cierre"},
]
SEGUNDOS = 5.0


def _una(trabajo: dict) -> dict:
    out = Path(trabajo["salida"])
    out.mkdir(parents=True, exist_ok=True)
    if trabajo.get("portada"):      # la pose del arte 3D de la miniatura
        cmd = [BLENDER_PY, "-m", "sports.escena3d", "{}", "--deporte", trabajo["deporte"], "--portada", "--revisar",
               "--salida", str(out / "portada.png")] + (["--horizontal"] if trabajo["portada"] == "h" else [])
    else:
        cmd = [BLENDER_PY, "-m", "sports.escena3d", json.dumps(trabajo["visual"], ensure_ascii=False),
               "--deporte", trabajo["deporte"], "--segundos", f"{trabajo['segundos']:.2f}", "--idx", str(trabajo["idx"]),
               "--salida", str(out), "--revisar"]
    r = subprocess.run(cmd, cwd=str(config.ROOT), capture_output=True, text=True)
    rep = out / "calidad.json"
    if r.returncode != 0 or not rep.exists():
        return {**trabajo, "falla": (r.stderr or r.stdout)[-600:], "errores": [], "total": 1}
    return {**trabajo, **json.loads(rep.read_text(encoding="utf-8"))}


def _trabajos_guion(ruta: Path, base: Path) -> list[dict]:
    g = json.loads(ruta.read_text(encoding="utf-8"))
    out = []
    for i, sc in enumerate(g["scenes"]):
        palabras = len(sc.get("narration_es", "").split())
        out.append({"nombre": f"{g['slug']}#{i}", "visual": sc.get("visual", {}),
                    "deporte": sc.get("deporte", g.get("deporte", "general")), "idx": i,
                    "segundos": max(3.0, palabras / 2.6 + 0.6), "salida": str(base / g["slug"] / f"{i:02d}")})
    return out


def _matriz(base: Path) -> list[dict]:
    out = []
    for d in DEPORTES:
        for k, v in enumerate(TIPOS):
            out.append({"nombre": f"{d}/{v['tipo']}{k}", "visual": v, "deporte": d, "idx": k, "segundos": SEGUNDOS,
                        "salida": str(base / "matriz" / d / f"{k:02d}")})
        out.append({"nombre": f"{d}/miniatura", "visual": {}, "deporte": d, "idx": 0, "segundos": 2.0,
                    "portada": "v", "salida": str(base / "matriz" / d / "miniatura")})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.calidad")
    ap.add_argument("guiones", nargs="*")
    ap.add_argument("--matriz", action="store_true")
    ap.add_argument("--cola", action="store_true")
    ap.add_argument("--hilos", type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()
    base = config.OUT / "calidad"
    trabajos: list[dict] = []
    if a.matriz:
        trabajos += _matriz(base)
    rutas = [Path(x) for x in a.guiones]
    if a.cola and config.ESTILO == "ilustrado":
        print("Los Shorts salen en 2D ilustrado: la cola de Shorts no se revisa en 3D.")
    elif a.cola:
        from .guion import load_history
        hechos = {h["slug"] for h in load_history()}
        rutas += [p for p in sorted(config.GUIONES.glob("*.json"))
                  if json.loads(p.read_text(encoding="utf-8")).get("slug") not in hechos]
    for r in rutas:
        trabajos += _trabajos_guion(r, base)
    with ThreadPoolExecutor(a.hilos) as ex:
        res = list(ex.map(_una, trabajos))
    malos = 0
    lineas = []
    for r in res:
        if r.get("falla"):
            malos += 1
            lineas.append(f"✗ {r['nombre']}: Blender falló: {r['falla'][-200:]}")
            continue
        if r["total"]:
            malos += 1
            lineas.append(f"✗ {r['nombre']}: {r['total']} errores")
            for e in r["errores"][:8]:
                lineas.append(f"    {e['regla']}: {e['a']} {e['b']} (cuadros {e['desde']}-{e['hasta']}, "
                              f"peor {e.get('peor')}: {e['hondura']:.2f})")
        else:
            lineas.append(f"✓ {r['nombre']}")
    print("\n".join(lineas))
    print(f"\nEscenas revisadas: {len(res)} · con errores: {malos}")
    (base / "resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if malos else 0)


if __name__ == "__main__":
    main()
