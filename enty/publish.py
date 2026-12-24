"""Paso 5: entrega. "youtube" sube como privado y hecho para niños; "drive" deja todo en una carpeta."""
import os
from pathlib import Path

from . import config

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube",
          "https://www.googleapis.com/auth/drive.file"]


def _creds():
    from google.oauth2.credentials import Credentials

    return Credentials(
        token=None,
        refresh_token=os.environ["GOOGLE_REFRESH_TOKEN"].strip(),
        client_id=os.environ["GOOGLE_CLIENT_ID"].strip(),  # .strip(): un espacio o salto de línea pegado en el secreto rompe la llave
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"].strip(),
        token_uri="https://oauth2.googleapis.com/token",
    )  # sin scopes: se usan los que se autorizaron al crear el token


def texts(story: dict) -> dict:
    desc_es = (f"{story['description_es']}\n\n🌱 Enty · Cuentos y Stories: un cuento nuevo y original cada día con Enty, Lumi, Nubi, Tito y Kiki. "
               "¡Suscríbete para no perderte el próximo!\n\n#Shorts #CuentosInfantiles #CuentosParaNiños #CuentosCortos #Enty")
    desc_en = (f"{story['description_en']}\n\n🌱 Enty · Stories: a brand-new original story every day with Enty, Lumi, Nubi, Tito and Kiki. "
               "Subscribe so you don't miss the next one!\n\n#Shorts #KidsStories #BedtimeStories #StoriesForKids #Enty")
    return {"title_es": story["title_es"][:95], "title_en": story["title_en"][:95],
            "description_es": desc_es, "description_en": desc_en}


def notes_file(story: dict, result: dict, path: Path) -> Path:
    t = texts(story)
    path.write_text(
        f"TÍTULO (ES): {t['title_es']}\nTITLE (EN): {t['title_en']}\n\n"
        f"DESCRIPCIÓN (ES):\n{t['description_es']}\n\nDESCRIPTION (EN):\n{t['description_en']}\n\n"
        f"Duración: {result['seconds']} s · Música: {result['music'] or 'sin música'}\n\n"
        "AL APROBAR EN STUDIO:\n"
        "1. Revisa el video (está en privado y marcado como hecho para niños).\n"
        "2. Idiomas → Agregar idioma → Inglés → Doblaje: Agregar → sube el archivo _audio_en.mp3.\n"
        "3. Cambia la visibilidad a Pública (o prográmala).\n\n"
        "GUION:\n" + "\n".join(f"{i}. {s['narration_es']}\n   {s['narration_en']}"
                                for i, s in enumerate(story["scenes"], 1)),
        encoding="utf-8")
    return path


def upload_youtube(story: dict, video: Path, publish_at: str | None = None) -> str:
    from salud import limites

    try:
        return _upload_youtube(story, video, publish_at)
    except Exception as exc:
        if limites.es_limite_subidas(exc):   # límite diario del canal: se anota y no se insiste (también es un 400)
            limites.anotar("stories")
            raise
        # solo si YouTube rechazó la fecha (error 400); si fue la red o la cuota, no se reintenta aquí
        if not publish_at or getattr(getattr(exc, "resp", None), "status", None) != 400:
            raise
        print(f"   YouTube no aceptó la programación ({exc}); lo subo en privado sin programar.")
        return _upload_youtube(story, video, None)


def _upload_youtube(story: dict, video: Path, publish_at: str | None = None) -> str:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    t = texts(story)
    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    body = {
        "snippet": {
            "title": t["title_es"],
            "description": t["description_es"],
            "tags": ["cuentos infantiles", "cuentos para niños", "cuentos cortos", "cuentos para dormir",
                     "kids stories", "bedtime stories", "Enty", story.get("theme", ""), "animación infantil"],
            "categoryId": config.YOUTUBE_CATEGORY,
            "defaultLanguage": "es",
            "defaultAudioLanguage": "es",
        },
        "localizations": {"en": {"title": t["title_en"], "description": t["description_en"]}},
        "status": {
            "privacyStatus": "private",          # tú lo apruebas y lo haces público
            "selfDeclaredMadeForKids": True,     # COPPA: hecho para niños
            "embeddable": True,
        },
    }
    if publish_at:
        body["status"]["publishAt"] = publish_at  # queda "Programado"; se publica solo a esa hora
    req = yt.videos().insert(part="snippet,status,localizations", body=body,
                             media_body=MediaFileUpload(str(video), chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk(num_retries=8)  # reintenta solo si YouTube o la red fallan un momento
    return f"https://studio.youtube.com/video/{resp['id']}/edit"


def upload_drive(story: dict, files: list[Path]) -> str:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    if not config.DRIVE_FOLDER_ID:
        raise RuntimeError("Falta ENTY_DRIVE_FOLDER_ID (id de la carpeta de Drive donde dejar los videos).")
    drive = build("drive", "v3", credentials=_creds(), cache_discovery=False)
    folder = drive.files().create(body={
        "name": f"{story['slug']} · {story['title_es']}",
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [config.DRIVE_FOLDER_ID],
    }, fields="id,webViewLink").execute()
    for f in files:
        drive.files().create(body={"name": f.name, "parents": [folder["id"]]},
                             media_body=MediaFileUpload(str(f), resumable=True), fields="id").execute()
    return folder["webViewLink"]


def next_slot(taken: set[str] | None = None) -> str:
    """Primer horario libre (7:00, 9:00, 11:00, 15:00, 17:00, 19:00, 21:00 de Ciudad de México) a partir de ahora + 30 min,
    saltando los que ya ocupa otro video del historial. ISO UTC para la API de YouTube."""
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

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
