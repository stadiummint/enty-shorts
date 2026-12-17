"""Mete cada video ya publicado en su lista de reproducción de YouTube (Cuentos o Aprende).
Así, al terminar un video, YouTube sigue con el siguiente de la misma lista y el niño se queda en el canal.

python -m enty.listas   (lo corre solo el flujo "Copiar a Facebook e Instagram")
"""
import json
from datetime import datetime, timezone

from . import config

LISTAS = {
    "short": ("Cuentos cortos de Enty 🌱", "Cuentos originales de un minuto con Enty, Lumi, Nubi, Tito y Kiki. "
              "Uno nuevo cada día para niños de 3 a 7 años."),
    "largo": ("Aprende con Enty 🍎 | Videos educativos para niños", "Números, colores, formas, letras y más, "
              "explicados por Enty con dibujos animados. Para niños de 2 a 6 años."),
}


def _playlist(yt, title: str, desc: str) -> str:
    req = yt.playlists().list(part="snippet", mine=True, maxResults=50)
    while req is not None:
        res = req.execute()
        for it in res.get("items", []):
            if it["snippet"]["title"] == title:
                return it["id"]
        req = yt.playlists().list_next(req, res)
    pl = yt.playlists().insert(part="snippet,status", body={
        "snippet": {"title": title, "description": desc, "defaultLanguage": "es"},
        "status": {"privacyStatus": "public"}}).execute()
    print(f"Lista creada: {title}")
    return pl["id"]


def main() -> None:
    from googleapiclient.discovery import build

    from .publish import _creds

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    files = {"short": config.DATA / "historial.json", "largo": config.DATA / "historial_largos.json"}
    yt = None
    for tipo, path in files.items():
        if not path.exists():
            continue
        hist = json.loads(path.read_text(encoding="utf-8"))
        todo = [e for e in hist if e.get("youtube_id") and not e.get("en_lista")
                and (not e.get("publicar_en") or e["publicar_en"] <= now)]
        if not todo:
            continue
        yt = yt or build("youtube", "v3", credentials=_creds(), cache_discovery=False)
        pid = _playlist(yt, *LISTAS[tipo])
        import time

        time.sleep(5)  # una lista recién creada tarda unos segundos en aceptar videos
        for e in todo:
            try:
                yt.playlistItems().insert(part="snippet", body={"snippet": {
                    "playlistId": pid, "position": 0,
                    "resourceId": {"kind": "youtube#video", "videoId": e["youtube_id"]}}}).execute()
                e["en_lista"] = True
                print(f"  ✓ en la lista: {e['title_es']}")
            except Exception as exc:  # noqa: BLE001
                if "409" in str(exc) and e.get("_intento_lista"):
                    e["en_lista"] = True  # YouTube dice que ya está
                    e.pop("_intento_lista", None)
                    continue
                e["_intento_lista"] = True
                print(f"  ✗ lista: {e['title_es']}: {str(exc)[:200]}")
        path.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
