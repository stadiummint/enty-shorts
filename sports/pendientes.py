"""Produce y sube los guiones de guiones-sports/ que todavía no están en el historial de Enty Sports."""
import json
import subprocess
import sys
from datetime import date

from . import config
from .guion import load_history


def main() -> None:
    hist = load_history()
    done = {h["slug"] for h in hist}
    today = date.today().isoformat()
    room = max(0, config.MAX_DIARIO - sum(1 for h in hist if h.get("date") == today and h.get("youtube_id")))
    pending = [p for p in sorted(config.GUIONES.glob("*.json"))
               if json.loads(p.read_text(encoding="utf-8")).get("slug") not in done]
    print(f"Guiones pendientes: {len(pending)} · hoy se pueden subir {room} más")
    failed = 0
    for path in pending[:room]:
        print(f"\n=== {path.name} ===", flush=True)
        failed += subprocess.run([sys.executable, "-m", "sports", "--guion", str(path)], cwd=config.ROOT).returncode != 0
    if failed:
        sys.exit(f"{failed} guion(es) fallaron")


if __name__ == "__main__":
    main()
