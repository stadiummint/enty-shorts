"""Pone al día un historial con lo que hay en main antes de producir.

El 18 dic una corrida de Sports que esperó horas en la cola (concurrency) arrancó con el historial de cuando se
disparó, sin los 3 Shorts que otra corrida ya había subido esa mañana: los volvió a producir y subir (videos
duplicados) y el historial quedó con los ids de las copias. Por eso, justo antes de decidir qué falta, se trae el
historial de main y se le suman las entradas locales que main todavía no tenga.
"""
import json
import subprocess
from pathlib import Path


def al_dia(ruta: Path) -> int:
    """Fusiona en `ruta` el historial de origin/main. Devuelve cuántas entradas nuevas llegaron de main."""
    ruta = Path(ruta)
    try:
        raiz = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=ruta.parent, capture_output=True,
                                   text=True, check=True).stdout.strip())
        rel = ruta.resolve().relative_to(raiz.resolve()).as_posix()
        subprocess.run(["git", "fetch", "-q", "--depth=1", "origin", "main"], cwd=raiz, capture_output=True,
                       check=True, timeout=120)
        r = subprocess.run(["git", "show", f"FETCH_HEAD:{rel}"], cwd=raiz, capture_output=True, text=True,
                           check=True)
        remoto = json.loads(r.stdout)
    except Exception as e:  # sin red o sin git: se sigue con el historial local, como antes
        print(f"(No pude traer el historial de main: {str(e)[:150]}; sigo con el local)")
        return 0
    if not isinstance(remoto, list):
        return 0
    local = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    slugs_locales = {e.get("slug") for e in local if isinstance(e, dict)}
    slugs_remotos = {e.get("slug") for e in remoto if isinstance(e, dict)}
    nuevas = len(slugs_remotos - slugs_locales)
    fusion = remoto + [e for e in local if isinstance(e, dict) and e.get("slug") not in slugs_remotos]
    if fusion != local:
        ruta.write_text(json.dumps(fusion, ensure_ascii=False, indent=2), encoding="utf-8")
    if nuevas:
        print(f"Historial al día con main: {nuevas} entrada(s) que esta corrida no tenía.")
    return nuevas
