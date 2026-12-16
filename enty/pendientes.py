"""Produce y entrega todos los cuentos de cuentos/ que todavía no están en el historial."""
import json
import subprocess
import sys

from . import config
from .story import load_history


def main() -> None:
    done = {h["slug"] for h in load_history()}
    pending = []
    for path in sorted((config.ROOT / "cuentos").glob("*.json")):
        slug = json.loads(path.read_text(encoding="utf-8")).get("slug")
        if slug and slug not in done:
            pending.append(path)
    print(f"Cuentos pendientes: {len(pending)}")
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
