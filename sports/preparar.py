"""Primer paso de los Shorts en 3D: elige los guiones que se van a subir hoy, graba sus voces y calcula cuánto dura
cada escena. Deja todo en out-sports/prep/<slug>/ para que muchas máquinas rendericen el 3D en paralelo."""
import json
import os

from . import config, laboratorio, publicar, voz
from .guion import load, load_history


def elegidos() -> list:
    from salud import limites, refrescar

    # la segunda tanda espera en la cola a que acabe la primera, con el historial de cuando la lanzaron
    refrescar.al_dia(config.HISTORY_FILE)
    if limites.en_pausa("sports", fresco=True):   # YouTube ya no deja subir hoy: no se graban voces en vano
        print(limites.texto_pausa("sports"))
        return []
    hist = load_history()
    done = {h["slug"] for h in hist}
    from datetime import date
    today = date.today().isoformat()
    room = max(0, config.MAX_DIARIO - sum(1 for h in hist if h.get("date") == today and h.get("youtube_id")))
    pending = [p for p in sorted(config.GUIONES.glob("*.json"))
               if json.loads(p.read_text(encoding="utf-8")).get("slug") not in done]
    room = min(room, config.MAX_CORRIDA)  # el día se produce en dos tandas para no pasar el límite de tiempo
    return pending[: room + 1]  # uno de más por si alguno falla


def _horarios(n: int) -> list:
    """El horario de publicación que le tocará a cada guion elegido, en orden, si todos salen (None si no se
    programan o no se pudo saber: entonces ese Short sale como está escrito)."""
    if not config.AUTO_SCHEDULE:
        return [None] * n
    try:
        return publicar.proximos(n, {h.get("publicar_en") for h in load_history()})
    except Exception as exc:  # noqa: BLE001 — saber el horario antes de tiempo nunca detiene la preparación
        print(f"   (sin horarios previstos: {str(exc)[:200]})", flush=True)
        return [None] * n


def main() -> None:
    import argparse
    import sys

    from .__main__ import durations

    ap = argparse.ArgumentParser(prog="sports.preparar")
    ap.add_argument("--guion", help="solo este guion (para pruebas)")
    a = ap.parse_args()
    listos = []
    rutas = [config.ROOT / a.guion] if a.guion else elegidos()
    for path, cuando in zip(rutas, _horarios(len(rutas))):
        # laboratorio de arranque: a la mitad de los horarios les toca el cambio de la semana, y la voz ya lo dice
        g, marca = laboratorio.decidir(load(path), cuando)
        d = config.OUT / "prep" / g["slug"]
        d.mkdir(parents=True, exist_ok=True)
        try:
            voices = voz.synthesize(g, d)
            durs = durations(g, voices)
        except Exception as exc:  # noqa: BLE001 — ese guion se hace sin 3D en el paso final
            print(f"   {path.name}: no se pudo preparar ({exc})", flush=True)
            continue
        (d / "plan.json").write_text(json.dumps({"guion": str(path.relative_to(config.ROOT)), "durs": durs,
                                                  "voces": {k: [p.name for p in v] for k, v in voices.items()},
                                                  "laboratorio": marca},
                                                 ensure_ascii=False, indent=2), encoding="utf-8")
        listos.append(g["slug"])
        nota = f" · laboratorio «{marca['prueba']}»: {marca['brazo']}" if marca else ""
        print(f"   {path.name}: {sum(durs):.1f} s listo para 3D{nota}", flush=True)
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write(f"hay={'1' if listos else '0'}\n")


if __name__ == "__main__":
    main()
