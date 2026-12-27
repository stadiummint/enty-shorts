"""Límite diario de subidas de YouTube: cuando YouTube dice «hoy ya no», se espera en vez de insistir.

YouTube limita cuántos videos puede subir un canal en 24 horas, contando Studio, el teléfono y la API. No publica el
número; cambia según el país y el historial del canal, y es más alto en canales con funciones avanzadas
(https://support.google.com/youtube/answer/10383400). El error llega como HTTP 400 `uploadLimitExceeded`:
«The user has exceeded the number of videos they may upload».

El 19 dic 2026 Enty Sports lo alcanzó dos veces en la madrugada. Cada intento producía un video entero, fallaba al
subirlo y seguía con el siguiente guion, que fallaba igual; nada avisaba. Ahora:

  1. Al primer rechazo se anota aquí la hora (data/limites.json) y la corrida se detiene sin marcar error.
  2. Durante la pausa (3 h) ningún flujo de ese canal produce ni sube, y el chequeo de salud no los relanza.
  3. El chequeo de salud lo dice en su reporte y avisa a SM solo si un video ya no va a salir a su hora.

Facebook tiene su propio freno, aparte del de YouTube: si una página publica muy seguido responde código 368
(«Limitamos la frecuencia con la que puedes publicar…») y no dice cuánto dura. El 24 dic 2026, al volver la llave de
Meta, salieron 14 videos por página casi juntos y desde las 7:01 PM rechazó todo. Seguir intentando puede alargarlo
(https://developers.facebook.com/docs/graph-api/overview/rate-limiting/), así que al primer rechazo la copia a
Facebook de ese canal espera 6 h, 12 h si vuelve a frenar y 24 h de ahí en adelante; Instagram y YouTube siguen igual.

  python -m salud.limites                    # muestra las pausas vigentes
  python -m salud.limites --en-pausa sports  # termina en 0 si el canal está en pausa (para usarlo en un flujo)
"""
import argparse
import json
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCHIVO = ROOT / "data" / "limites.json"     # {"sports": {"subidas_en": "2026-12-19T11:24:00Z", "facebook_en": …, "facebook_veces": 1, "facebook_subio_en": …}}
PAUSA_SUBIDAS_H = 3
PAUSAS_FACEBOOK_H = (6, 12, 24)              # tras el primer rechazo, el segundo seguido y los demás
ISO = "%Y-%m-%dT%H:%M:%SZ"
CANALES = ("stories", "sports")


def ahora() -> datetime:
    return datetime.now(timezone.utc)


def es_limite_subidas(exc: BaseException | str) -> bool:
    txt = str(exc)
    return "uploadLimitExceeded" in txt or "exceeded the number of videos" in txt


def _leer_local() -> dict:
    try:
        d = json.loads(ARCHIVO.read_text(encoding="utf-8")) if ARCHIVO.exists() else {}
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def leer(fresco: bool = False) -> dict:
    """Las anotaciones. Con fresco=True suma lo que haya en main (otra corrida pudo anotar mientras esta esperaba)."""
    d = _leer_local()
    if fresco:
        try:
            subprocess.run(["git", "fetch", "-q", "--depth=1", "origin", "main"], cwd=ROOT, capture_output=True,
                           check=True, timeout=120)
            r = subprocess.run(["git", "show", "FETCH_HEAD:data/limites.json"], cwd=ROOT, capture_output=True,
                               text=True, check=True)
            for canal, v in json.loads(r.stdout).items():
                if isinstance(v, dict) and v.get("subidas_en", "") > d.get(canal, {}).get("subidas_en", ""):
                    d[canal] = v
        except Exception:  # noqa: BLE001 — sin red, sin git o sin archivo en main: vale lo local
            pass
    return d


def anotar(canal: str, cuando: datetime | None = None) -> None:
    d = _leer_local()
    d.setdefault(canal, {})["subidas_en"] = (cuando or datetime.now(timezone.utc)).strftime(ISO)
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    ARCHIVO.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"::warning::YouTube ya no deja subir más videos hoy en el canal de {canal} (límite diario). "
          f"No se intenta de nuevo en {PAUSA_SUBIDAS_H} h.", flush=True)


def hasta(canal: str, fresco: bool = False) -> datetime | None:
    """Hasta cuándo dura la pausa de subidas del canal, o None si no hay pausa vigente."""
    marca = leer(fresco).get(canal, {}).get("subidas_en")
    if not marca:
        return None
    try:
        fin = datetime.strptime(marca, ISO).replace(tzinfo=timezone.utc) + timedelta(hours=PAUSA_SUBIDAS_H)
    except ValueError:
        return None
    return fin if fin > datetime.now(timezone.utc) else None


def en_pausa(canal: str, fresco: bool = False) -> bool:
    return hasta(canal, fresco) is not None


def texto_pausa(canal: str, fresco: bool = False) -> str:
    """Una línea para el registro, con la hora de Ciudad de México."""
    from zoneinfo import ZoneInfo

    fin = hasta(canal, fresco)
    if not fin:
        return ""
    return (f"YouTube alcanzó el límite diario de subidas del canal de {canal}; no produzco ni subo hasta las "
            f"{fin.astimezone(ZoneInfo('America/Mexico_City')):%H:%M} (Ciudad de México).")


def es_freno_facebook(exc: BaseException | str) -> bool:
    txt = str(exc)
    return '"code": 368' in txt or "Limitamos la frecuencia" in txt


def freno_facebook(canal: str) -> int:
    """Cuántas veces seguidas ha frenado Facebook a este canal (0 = la última subida entró)."""
    return _leer_local().get(canal, {}).get("facebook_veces", 0)


def ultima_subida_facebook(canal: str) -> str:
    """Cuándo entró el último video a Facebook («» si no se sabe)."""
    return _leer_local().get(canal, {}).get("facebook_subio_en", "")


def ultima_respuesta_facebook(canal: str) -> str:
    """Cuándo contestó Facebook por última vez, aceptando un video o frenándolo («» si no se sabe)."""
    return max(ultima_subida_facebook(canal), _leer_local().get(canal, {}).get("facebook_en", ""))


def _anotar_facebook(canal: str, **datos) -> None:
    d = _leer_local()
    d.setdefault(canal, {}).update(datos)
    ARCHIVO.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def anotar_freno_facebook(canal: str) -> None:
    _anotar_facebook(canal, facebook_en=ahora().strftime(ISO),
                     facebook_veces=freno_facebook(canal) + 1)
    print(f"::warning::{texto_pausa_facebook(canal)}", flush=True)


def facebook_acepto(canal: str) -> None:
    _anotar_facebook(canal, facebook_subio_en=ahora().strftime(ISO), facebook_veces=0)


def hasta_facebook(canal: str) -> datetime | None:
    """Hasta cuándo no se intenta publicar en Facebook, o None si no hay pausa vigente. Acaba 10 minutos antes de las
    6, 12 o 24 h justas: si no, terminaba segundos después de que arrancara la copia de ese horario y se lo saltaba."""
    veces, marca = freno_facebook(canal), _leer_local().get(canal, {}).get("facebook_en")
    if not veces or not marca:
        return None
    horas = PAUSAS_FACEBOOK_H[min(veces, len(PAUSAS_FACEBOOK_H)) - 1]
    fin = datetime.strptime(marca, ISO).replace(tzinfo=timezone.utc) + timedelta(hours=horas, minutes=-10)
    return fin if fin > ahora() else None


def texto_pausa_facebook(canal: str) -> str:
    from zoneinfo import ZoneInfo

    fin = hasta_facebook(canal)
    return "" if not fin else (f"Facebook frenó las copias del canal de {canal} por publicar muy seguido; no se intenta "
                               f"hasta las {fin.astimezone(ZoneInfo('America/Mexico_City')):%H:%M} (Ciudad de México).")


@contextmanager
def vigilar(canal: str):
    """Envuelve una subida: si YouTube la rechaza por el límite diario, lo anota (y deja pasar el error)."""
    try:
        yield
    except Exception as exc:
        if es_limite_subidas(exc):
            anotar(canal)
        raise


def main() -> None:
    ap = argparse.ArgumentParser(prog="salud.limites")
    ap.add_argument("--en-pausa", metavar="CANAL", choices=CANALES)
    a = ap.parse_args()
    if a.en_pausa:
        t = texto_pausa(a.en_pausa, fresco=True)
        if t:
            print(t)
        sys.exit(0 if t else 1)
    for canal in CANALES:
        print(f"{canal}: {texto_pausa(canal, fresco=True) or 'sin pausa'} {texto_pausa_facebook(canal)}".rstrip())


if __name__ == "__main__":
    main()
