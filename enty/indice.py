"""Índice corto de los guiones, para que las tareas de guion no lean cada archivo.

Uso:
    python -m enty.indice cuentos         # Shorts de Enty Stories
    python -m enty.indice largos          # largos de Enty Stories
    python -m enty.indice sports          # Shorts de Enty Sports
    python -m enty.indice largos-sports   # largos de Enty Sports

Imprime cuántos guiones están en cola (escritos y sin publicar) y una línea
por guion con lo necesario para no repetir: título, tema, lugar, protagonista,
moraleja, deporte o datos. Solo usa la biblioteca estándar.
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

TIPOS = {
    "cuentos": ("cuentos", "data/historial.json"),
    "largos": ("largos", "data/historial_largos.json"),
    "sports": ("guiones-sports", "data/sports/historial.json"),
    "largos-sports": ("largos-sports", "data/sports/historial_largos.json"),
}


def _publicados(ruta: Path) -> set:
    if not ruta.exists():
        return set()
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    return {e.get("slug") for e in datos if isinstance(e, dict)}


def _linea(tipo: str, g: dict) -> str:
    t = g.get("title_es", "")
    if tipo == "cuentos":
        escenas = g.get("scenes") or [{}]
        esc = escenas[0].get("escenario", {})
        prot = escenas[0].get("protagonista", "")
        return (f"{t} | tema: {g.get('theme', '')} | lugar: {g.get('setting', '')} | "
                f"hora: {esc.get('hora', '')} | protagonista: {prot} | "
                f"moraleja: {g.get('moral_es', '')}")
    if tipo == "largos":
        return f"{t} | tema: {g.get('tema', '')}"
    if tipo == "sports":
        return f"{t} | deporte: {g.get('deporte', '')} | tema: {g.get('tema', '')}"
    datos = "; ".join(f"{d.get('deporte', '')}: {d.get('capitulo_es', '')}"
                      for d in g.get("datos", []))
    return f"{t} | datos: {datos}"


def indice(tipo: str) -> str:
    carpeta, historial = TIPOS[tipo]
    publicados = _publicados(RAIZ / historial)
    filas, cola = [], 0
    for archivo in sorted((RAIZ / carpeta).glob("*.json")):
        try:
            g = json.loads(archivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            filas.append(f"{archivo.stem} | ERROR: no se pudo leer")
            continue
        publicado = g.get("slug") in publicados
        cola += not publicado
        estado = "publicado" if publicado else "EN COLA"
        filas.append(f"{archivo.stem} | {estado} | {_linea(tipo, g)}")
    encabezado = f"{carpeta}: {len(filas)} guiones, {cola} en cola"
    return "\n".join([encabezado, *filas])


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or argv[0] not in TIPOS:
        print(__doc__)
        return 2
    print(indice(argv[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
