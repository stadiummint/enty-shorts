"""Entrega de Enty Sports a su propio canal de YouTube (token aparte del de Enty Stories)."""
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from . import config


def _env(name: str) -> str:
    return (os.getenv(f"SPORTS_{name}") or os.environ[name]).strip()  # sin espacios ni saltos pegados


def _creds():
    from google.oauth2.credentials import Credentials

    return Credentials(token=None, refresh_token=os.environ["SPORTS_GOOGLE_REFRESH_TOKEN"].strip(),
                       client_id=_env("GOOGLE_CLIENT_ID"), client_secret=_env("GOOGLE_CLIENT_SECRET"),
                       token_uri="https://oauth2.googleapis.com/token")


def texts(g: dict) -> dict:
    tags = " ".join(f"#{t}" for t in g.get("hashtags", []))
    desc_es = (f"{g['description_es']}\n\n🏆 Enty Sports: datos e historias curiosas del deporte, en español e inglés. "
               f"¡Suscríbete para aprender algo nuevo cada día!\n\n#Shorts #DatosCuriosos #Deportes {tags}\n\n{config.CREDITO_3D}").strip()
    desc_en = (f"{g['description_en']}\n\n🏆 Enty Sports: fun sports facts and stories, in English and Spanish. "
               f"Subscribe to learn something new every day!\n\n#Shorts #SportsFacts #DidYouKnow {tags}\n\n{config.CREDITO_3D}").strip()
    return {"title_es": g["title_es"][:95], "title_en": g["title_en"][:95], "description_es": desc_es,
            "description_en": desc_en}


def notes_file(g: dict, result: dict, path: Path) -> Path:
    t = texts(g)
    path.write_text(
        f"TÍTULO (ES): {t['title_es']}\nTITLE (EN): {t['title_en']}\n\n"
        f"DESCRIPCIÓN (ES):\n{t['description_es']}\n\nDESCRIPTION (EN):\n{t['description_en']}\n\n"
        f"Duración: {result['seconds']} s\n\nFUENTES:\n" + "\n".join(g.get("fuentes", [])) + "\n\n"
        "AL APROBAR EN STUDIO:\n1. Revisa el video (privado o programado).\n"
        "2. Idiomas → Agregar idioma → Inglés → Doblaje: Agregar → sube el archivo _audio_en.mp3.\n"
        "3. Si no te gusta, bórralo antes de su hora.\n\nGUION:\n"
        + "\n".join(f"{i}. {s['narration_es']}\n   {s['narration_en']}" for i, s in enumerate(g["scenes"], 1)),
        encoding="utf-8")
    return path


def upload_youtube(g: dict, video: Path, publish_at: str | None = None) -> str:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    t = texts(g)
    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    body = {
        "snippet": {"title": t["title_es"], "description": t["description_es"],
                    "tags": ["datos curiosos", "deportes", "sports facts", "Enty Sports", g.get("deporte", ""), g.get("tema", "")],
                    "categoryId": config.YOUTUBE_CATEGORY, "defaultLanguage": "es", "defaultAudioLanguage": "es"},
        "localizations": {"en": {"title": t["title_en"], "description": t["description_en"]}},
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "embeddable": True},
    }
    if publish_at:
        body["status"]["publishAt"] = publish_at
    req = yt.videos().insert(part="snippet,status,localizations", body=body,
                             media_body=MediaFileUpload(str(video), chunksize=-1, resumable=True))
    from salud import limites

    resp = None
    with limites.vigilar("sports"):   # si es el límite diario del canal, se anota para no insistir
        while resp is None:
            _, resp = req.next_chunk(num_retries=8)  # reintenta solo si YouTube o la red fallan un momento
    return f"https://studio.youtube.com/video/{resp['id']}/edit"


def next_slot(taken: set[str] | None = None) -> str:
    tz, utc = ZoneInfo(config.TIMEZONE), ZoneInfo("UTC")
    taken = taken or set()
    now = datetime.now(tz)
    day = now.date()
    for _ in range(60):
        for hhmm in config.SCHEDULE:
            hh, mm = map(int, hhmm.split(":"))
            slot = datetime(day.year, day.month, day.day, hh, mm, tzinfo=tz)
            iso = slot.astimezone(utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if slot > now + timedelta(minutes=30) and iso not in taken:
                return iso
        day += timedelta(days=1)
    raise RuntimeError("No encontré horario libre")


def proximos(n: int, taken: set[str] | None = None) -> list[str]:
    """Los `n` horarios libres que siguen, en orden: el que le tocará a cada Short de esta tanda si todos salen. La
    preparación los usa para saber a cuál mitad del laboratorio va cada uno antes de grabar su voz."""
    ocupados, out = set(taken or ()), []
    for _ in range(n):
        out.append(next_slot(ocupados))
        ocupados.add(out[-1])
    return out
