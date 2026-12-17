"""Renderiza en 3D los pedazos de los Shorts preparados que le tocan a esta máquina.

  python -m sports.tresd --parte 3 --de 20
"""
import argparse
import json

from . import config, graficos as G
from .guion import load


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.tresd")
    ap.add_argument("--parte", type=int, default=0)
    ap.add_argument("--de", type=int, default=1)
    a = ap.parse_args()
    lista = []
    for plan_p in sorted((config.OUT / "prep").glob("*/plan.json")):
        plan = json.loads(plan_p.read_text(encoding="utf-8"))
        g = load(config.ROOT / plan["guion"])
        for idx, (sc, dur) in enumerate(zip(g["scenes"], plan["durs"])):
            lista.append({"carpeta": str(G.carpeta_3d(g["slug"], idx)), "visual": sc.get("visual", {}),
                          "deporte": sc.get("deporte", g.get("deporte", "general")), "idx": idx,
                          "horizontal": False, "dur": dur})
    mias = [u for k, u in enumerate(G.unidades_3d(lista)) if k % a.de == a.parte]
    print(f"Pedazos 3D para esta máquina: {len(mias)}", flush=True)
    for k, u in enumerate(mias, 1):
        ok = G.render_unidad(u)
        print(f"   {k}/{len(mias)} {u['carpeta']} {u['desde']}-{u['hasta']} {'✓' if ok else '✗'}", flush=True)


if __name__ == "__main__":
    main()
