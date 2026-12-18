"""Produce y sube los guiones de guiones-sports/ que todavía no están en el historial de Enty Sports."""
import json
import subprocess
import sys
from datetime import date

from . import config
from .guion import load_history
from salud.refrescar import al_dia


def _ya_subido(path) -> bool:
    slug = json.loads(path.read_text(encoding="utf-8")).get("slug")
    return any(h.get("slug") == slug and h.get("youtube_id") for h in load_history())


def main() -> None:
    al_dia(config.HISTORY_FILE)  # otra corrida pudo subir videos mientras esta esperaba en la cola
    hist = load_history()
    done = {h["slug"] for h in hist}
    today = date.today().isoformat()
    room = max(0, config.MAX_DIARIO - sum(1 for h in hist if h.get("date") == today and h.get("youtube_id")))
    room = min(room, config.MAX_CORRIDA)  # el día se produce en dos tandas (ver config.MAX_CORRIDA)
    pending = [p for p in sorted(config.GUIONES.glob("*.json"))
               if json.loads(p.read_text(encoding="utf-8")).get("slug") not in done]
    print(f"Guiones pendientes: {len(pending)} · hoy se pueden subir {room} más")
    # Si un guion falla se reintenta una vez y, si vuelve a fallar, se pasa al siguiente para no dejar
    # vacío su horario (el que falló se vuelve a intentar en la siguiente corrida).
    ok = failed = 0
    for path in pending:
        if ok >= room or failed >= room + 2:
            break
        for intento in (1, 2):
            if intento == 2 and _ya_subido(path):  # falló después de subir: no lo repito
                ok += 1
                break
            print(f"\n=== {path.name} (intento {intento}) ===", flush=True)
            if subprocess.run([sys.executable, "-m", "sports", "--guion", str(path)], cwd=config.ROOT).returncode == 0:
                ok += 1
                break
        else:
            failed += 1
    if failed:
        sys.exit(f"{failed} guion(es) fallaron; se subieron {ok}")


if __name__ == "__main__":
    main()
