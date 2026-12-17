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


def main() -> None:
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
    pending = pending[:room]
    failed = 0
    for slot, path in enumerate(pending):
        print(f"\n=== {path.name} ===", flush=True)
        r = subprocess.run([sys.executable, "-m", "enty", "--cuento", str(path), "--slot", str(slot)],
                           cwd=config.ROOT)
        failed += r.returncode != 0
    if failed:
        sys.exit(f"{failed} cuento(s) fallaron")


if __name__ == "__main__":
    main()
