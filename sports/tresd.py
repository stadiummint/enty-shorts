"""Renderiza en 3D los pedazos de los Shorts preparados que le tocan a esta máquina.

  python -m sports.tresd --parte 3 --de 20
"""
import argparse
import json
import os
import sys

from . import config, graficos as G, lab3d, laboratorio
from .guion import load


def elegidos() -> list[tuple[dict, dict]]:
    """[(guion con su variante, plan)] de los Shorts preparados que se renderizan, en el orden de la cola. Con el 3D de los
    Shorts van solo los que se van a subir en esta tanda (`config.MAX_CORRIDA`): la preparación graba la voz de uno de más por
    si alguno falla, y cada Short en 3D ocupa unas 11 horas de máquina; si ese hace falta, sale en 2D. Tampoco va el que trae
    algo que el 3D todavía no sabe mostrar."""
    planes = [json.loads(p.read_text(encoding="utf-8")) for p in (config.OUT / "prep").glob("*/plan.json")]
    planes.sort(key=lambda p: p["guion"])
    out = []
    for plan in planes[:config.MAX_CORRIDA] if lab3d.ACTIVO else planes:
        g = laboratorio.del_plan(load(config.ROOT / plan["guion"]), plan)   # con su variante, si así se grabó
        falta = lab3d.le_falta(g) if lab3d.ACTIVO else []
        if falta:
            print(f"   {g['slug']} va en 2D: al 3D le falta {'; '.join(falta)}", flush=True)
            continue
        out.append((g, plan))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.tresd")
    ap.add_argument("--parte", type=int, default=0)
    ap.add_argument("--de", type=int, default=1)
    a = ap.parse_args()
    lista, portadas = [], []
    for g, plan in elegidos():
        portadas.append((g["slug"], g.get("deporte", "futbol")))
        for idx, (sc, dur) in enumerate(zip(g["scenes"], plan["durs"])):
            visual, deporte = sc.get("visual", {}), sc.get("deporte", g.get("deporte", "general"))
            if lab3d.ACTIVO:   # los Shorts desde el 2 ene (ENTY_3D_LAB=1): la escena actúa su `dibujo`
                dibujo = lab3d.plan_3d(sc, idx, deporte, g["slug"], lab3d.elenco(g)[idx])
                visual, deporte = {**visual, "dibujo": dibujo}, lab3d.deporte_de(dibujo, deporte)
            lista.append({"carpeta": str(G.carpeta_3d(g["slug"], idx)), "visual": visual,
                          "deporte": deporte, "idx": idx, "horizontal": False, "dur": dur})
    mias = [u for k, u in enumerate(G.unidades_3d(lista)) if k % a.de == a.parte]
    print(f"Pedazos 3D para esta máquina: {len(mias)}", flush=True)
    perdidos = 0
    for k, u in enumerate(mias, 1):
        ok = G.render_unidad(u)
        perdidos += not ok
        print(f"   {k}/{len(mias)} {u['carpeta']} {u['desde']}-{u['hasta']} {'✓' if ok else '✗'}", flush=True)
    # el arte 3D de cada miniatura lo hacen las últimas máquinas (son las que reciben menos pedazos)
    for j, (slug, deporte) in enumerate(portadas):
        if (a.de - 1 - j) % a.de == a.parte and not lab3d.ACTIVO:      # en los Shorts en 3D es un cuadro del video
            ok = G.render_arte_portada(deporte, False, G.ruta_arte_portada(config.OUT / "prep" / slug))
            print(f"   miniatura 3D de {slug} {'✓' if ok else '✗'}", flush=True)
    # en la prueba, un pedazo perdido no se tapa con 2D: el video no se arma. En la producción sí (SPORTS_3D_RESPALDO): ese
    # Short sale entero en 2D ilustrado a su hora (sports/__main__.py)
    if lab3d.ACTIVO and perdidos and os.getenv("SPORTS_3D_RESPALDO") != "ilustrado":
        sys.exit(f"Faltan {perdidos} pedazos 3D de la prueba")


if __name__ == "__main__":
    main()
