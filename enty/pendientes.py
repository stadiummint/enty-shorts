"""Produce y entrega los cuentos de cuentos/ que todavía no están en el historial.

YouTube deja subir unos 6 videos al día con la cuota gratis (10,000 unidades, 1,600 por video),
y cada día también sube 1 video largo y 1 compilación, así que se producen máximo 3 Shorts al día (ENTY_MAX_DIARIO). Los demás esperan al día siguiente.
"""
import json
import os
from datetime import date
import subprocess
import sys

from . import config
from .story import load_history
from salud.refrescar import al_dia


def _ya_subido(path) -> bool:
    slug = json.loads(path.read_text(encoding="utf-8")).get("slug")
    return any(h.get("slug") == slug and h.get("youtube_id") for h in load_history())


def main() -> None:
    al_dia(config.HISTORY_FILE)  # otra corrida pudo subir videos mientras esta esperaba en la cola
    hist = load_history()
    done = {h["slug"] for h in hist}
    cap = int(os.getenv("ENTY_MAX_DIARIO", "3"))
    today = date.today().isoformat()
    room = max(0, cap - sum(1 for h in hist if h.get("date") == today and h.get("youtube_id")))
    pending = []
    for path in sorted((config.ROOT / "cuentos").glob("*.json")):
        slug = json.loads(path.read_text(encoding="utf-8")).get("slug")
        if slug and slug not in done:
            pending.append(path)
    print(f"Cuentos pendientes: {len(pending)} · hoy se pueden subir {room} más")
    # Si un cuento falla se reintenta una vez y, si vuelve a fallar, se pasa al siguiente para no dejar
    # vacío su horario (el que falló se vuelve a intentar mañana).
    ok = failed = 0
    for path in pending:
        if ok >= room or failed >= room + 2:
            break
        for intento in (1, 2):
            if intento == 2 and _ya_subido(path):  # falló después de subir: no lo repito
                ok += 1
                break
            print(f"\n=== {path.name} (intento {intento}) ===", flush=True)
            r = subprocess.run([sys.executable, "-m", "enty", "--cuento", str(path), "--slot", str(ok)],
                               cwd=config.ROOT)
            if r.returncode == 0:
                ok += 1
                break
        else:
            failed += 1
    if failed:
        sys.exit(f"{failed} cuento(s) fallaron; se subieron {ok}")


if __name__ == "__main__":
    main()
