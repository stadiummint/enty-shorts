"""Produce y entrega los cuentos de cuentos/ que todavía no están en el historial.

Se producen máximo 7 Shorts al día (ENTY_MAX_DIARIO), uno por horario: 7:00, 9:00, 11:00, 15:00, 17:00, 19:00 y 21:00.
Los demás esperan al día siguiente. (YouTube cobra las subidas en su propia cuota diaria, aparte de las 10,000
unidades del resto de la API.)
"""
import json
import os
from datetime import date
import subprocess
import sys

from . import config
from .story import load_history
from salud import limites
from salud.refrescar import al_dia


def _ya_subido(path) -> bool:
    slug = json.loads(path.read_text(encoding="utf-8")).get("slug")
    return any(h.get("slug") == slug and h.get("youtube_id") for h in load_history())


def en_cola() -> list:
    """Los cuentos que todavía no salen, en orden."""
    done = {h["slug"] for h in load_history()}
    pares = [(p, json.loads(p.read_text(encoding="utf-8")).get("slug")) for p in sorted((config.ROOT / "cuentos").glob("*.json"))]
    return [p for p, slug in pares if slug and slug not in done]


def cupo() -> int:
    """Cuántos Shorts se pueden subir todavía hoy."""
    today = date.today().isoformat()
    return max(0, int(os.getenv("ENTY_MAX_DIARIO", "7")) - sum(1 for h in load_history() if h.get("date") == today and h.get("youtube_id")))


def de_manana() -> list:
    """Los que salen en la siguiente producción (la 1 AM): su 3D se renderiza la tarde anterior, cuando los de hoy ya se subieron."""
    return en_cola()[:int(os.getenv("ENTY_MAX_DIARIO", "7"))]


def main() -> None:
    al_dia(config.HISTORY_FILE)  # otra corrida pudo subir videos mientras esta esperaba en la cola
    if limites.en_pausa("stories", fresco=True):
        print(limites.texto_pausa("stories"))
        return
    room, pending = cupo(), en_cola()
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
            if limites.en_pausa("stories"):   # YouTube ya no deja subir hoy: producir el siguiente sería en vano
                break
        else:
            failed += 1
        if limites.en_pausa("stories"):
            print(f"\n{limites.texto_pausa('stories')} Se subieron {ok}; los demás salen en la siguiente corrida.")
            return
    if failed:
        sys.exit(f"{failed} cuento(s) fallaron; se subieron {ok}")


if __name__ == "__main__":
    main()
