"""Renderiza en 3D los pedazos de los Shorts preparados que le tocan a esta máquina.

  python -m sports.tresd --parte 3 --de 20
"""
import argparse
import json
import sys

from . import config, graficos as G, lab3d, laboratorio
from .guion import load


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.tresd")
    ap.add_argument("--parte", type=int, default=0)
    ap.add_argument("--de", type=int, default=1)
    a = ap.parse_args()
    lista, portadas = [], []
    for plan_p in sorted((config.OUT / "prep").glob("*/plan.json")):
        plan = json.loads(plan_p.read_text(encoding="utf-8"))
        g = laboratorio.del_plan(load(config.ROOT / plan["guion"]), plan)   # con su variante, si así se grabó
        portadas.append((g["slug"], g.get("deporte", "futbol")))
        for idx, (sc, dur) in enumerate(zip(g["scenes"], plan["durs"])):
            visual, deporte = sc.get("visual", {}), sc.get("deporte", g.get("deporte", "general"))
            if lab3d.ACTIVO:   # solo la prueba manual (ENTY_3D_LAB=1): la escena actúa su `dibujo`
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
        if (a.de - 1 - j) % a.de == a.parte:
            ok = G.render_arte_portada(deporte, False, G.ruta_arte_portada(config.OUT / "prep" / slug))
            print(f"   miniatura 3D de {slug} {'✓' if ok else '✗'}", flush=True)
    if lab3d.ACTIVO and perdidos:      # en la prueba, un pedazo perdido no se tapa con 2D: el video no se arma
        sys.exit(f"Faltan {perdidos} pedazos 3D de la prueba")


if __name__ == "__main__":
    main()
