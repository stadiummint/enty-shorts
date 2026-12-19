"""Mete cada video de Enty Sports ya publicado en su lista de reproducción de YouTube (una por deporte y una de largos).

Por qué: un Short recibe casi todas sus vistas en las 2 primeras horas, mientras YouTube lo prueba en el feed. Las
listas son tráfico que no se apaga: al terminar un video, YouTube sigue con el siguiente de la misma lista, y las
listas aparecen en búsqueda y en la pestaña del canal. Así los videos viejos siguen sumando vistas a cualquier hora.

python -m sports.listas   (lo corre solo el flujo "Sports: copiar a Facebook e Instagram")
El registro de lo que ya está en una lista vive en data/sports/listas.json (slug -> id de la lista).
"""
import json
import time
from datetime import datetime, timezone

from . import config

ESTADO = config.DATA / "listas.json"

LISTAS = {
    "futbol": ("Datos curiosos del fútbol ⚽ | Enty Sports", "fútbol"),
    "basquet": ("Datos curiosos del básquetbol 🏀 | Enty Sports", "básquetbol"),
    "beisbol": ("Datos curiosos del béisbol ⚾ | Enty Sports", "béisbol"),
    "tenis": ("Datos curiosos del tenis 🎾 | Enty Sports", "tenis"),
    "natacion": ("Datos curiosos de la natación 🏊 | Enty Sports", "natación"),
    "atletismo": ("Datos curiosos del atletismo 🏃 | Enty Sports", "atletismo"),
    "golf": ("Datos curiosos del golf ⛳ | Enty Sports", "golf"),
    "_otros": ("Datos curiosos del deporte 🏆 | Enty Sports", "todos los deportes"),
    "_largos": ("10 datos increíbles del deporte 🏆 | Videos largos de Enty Sports", None),
}


def _lista_de(e: dict) -> str:
    if e.get("_tipo") == "largo":
        return "_largos"
    return e.get("deporte") if e.get("deporte") in LISTAS else "_otros"


def _descripcion(clave: str) -> str:
    titulo, deporte = LISTAS[clave]
    if deporte is None:
        return ("Videos largos con los datos, récords e historias más increíbles del deporte. "
                "Uno nuevo cada día en Enty Sports.")
    return (f"Datos e historias curiosas de {deporte} en menos de un minuto. "
            "Un Short nuevo varias veces al día en Enty Sports.")


def _playlist(yt, clave: str, cache: dict) -> str:
    if clave in cache:
        return cache[clave]
    titulo = LISTAS[clave][0]
    if "_todas" not in cache:
        cache["_todas"] = {}
        req = yt.playlists().list(part="snippet", mine=True, maxResults=50)
        while req is not None:
            res = req.execute()
            for it in res.get("items", []):
                cache["_todas"][it["snippet"]["title"]] = it["id"]
            req = yt.playlists().list_next(req, res)
    pid = cache["_todas"].get(titulo)
    if not pid:
        pid = yt.playlists().insert(part="snippet,status", body={
            "snippet": {"title": titulo, "description": _descripcion(clave), "defaultLanguage": "es"},
            "status": {"privacyStatus": "public"}}).execute()["id"]
        print(f"Lista creada: {titulo}")
        time.sleep(5)  # una lista recién creada tarda unos segundos en aceptar videos
    cache[clave] = pid
    return pid


def pendientes(now: str | None = None) -> list[dict]:
    """Videos ya públicos (su hora pasó) que todavía no están en su lista."""
    now = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    hechos = json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {}
    out = []
    for path, tipo in ((config.HISTORY_FILE, "short"), (config.DATA / "historial_largos.json", "largo")):
        if not path.exists():
            continue
        for e in json.loads(path.read_text(encoding="utf-8")):
            if (e.get("youtube_id") and e.get("slug") and e["slug"] not in hechos
                    and (not e.get("publicar_en") or e["publicar_en"] <= now)):
                out.append(dict(e, _tipo=tipo))
    return out


def main() -> None:
    todo = pendientes()
    if not todo:
        print("Todos los videos publicados ya están en su lista.")
        return
    from googleapiclient.discovery import build

    from .publicar import _creds

    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    hechos = json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {}
    cache: dict = {}
    for e in todo:
        pid = None
        try:
            pid = _playlist(yt, _lista_de(e), cache)
            yt.playlistItems().insert(part="snippet", body={"snippet": {
                "playlistId": pid, "position": 0,
                "resourceId": {"kind": "youtube#video", "videoId": e["youtube_id"]}}}).execute()
            hechos[e["slug"]] = pid
            print(f"  ✓ en la lista: {e['title_es']}")
        except Exception as exc:  # noqa: BLE001  (se reintenta en la siguiente corrida)
            print(f"  ✗ lista: {e['title_es']}: {str(exc)[:200]}")
    ESTADO.write_text(json.dumps(hechos, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
