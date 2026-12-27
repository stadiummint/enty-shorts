"""Copia a Facebook e Instagram los videos que ya salieron en YouTube. Sports usa las mismas funciones (sports/redes.py).

Corre en GitHub Actions a las horas de salud/programa.py:
  python -m enty.redes            # revisa y publica lo que toca
  python -m enty.redes --slug X   # publica ese video ya, sin esperar su hora

En Facebook va un video por corrida (SM, 27 dic): el nuevo a su hora y, después del último horario del día, un atrasado
cada 2 horas. En Instagram van los Shorts, hasta 2 por corrida. Cada video se baja del release "videos" del repositorio
y lo que se publicó se anota en el historial para no repetirlo.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import requests

from salud import limites, programa

from . import config
from .publish import _creds

GRAPH = "https://graph.facebook.com/v27.0"
RUPLOAD = "https://rupload.facebook.com"
PAGE_ID = os.getenv("META_PAGE_ID", "1480647461804664")
IG_ID = os.getenv("META_IG_USER_ID", "17841422678573301")
RELEASE_TAG = "videos"
YT_CANAL = "youtube.com/@EntyStories"


_PAGE_TOKEN: str | None = None


def _token() -> str:
    """Token de la página. Si el secreto trae el token de usuario, saca de ahí el de la página."""
    global _PAGE_TOKEN
    if _PAGE_TOKEN:
        return _PAGE_TOKEN
    tok = _clean_token()
    me = requests.get(f"{GRAPH}/me", params={"fields": "id,name", "access_token": tok}, timeout=60).json()
    if me.get("id") == PAGE_ID:
        print("Token: es de la página (bien).")
        _PAGE_TOKEN = tok
    else:
        print(f"Token: es de usuario ({me.get('name', me.get('error', {}).get('message', '?'))}); saco el de la página.")
        page = _check(requests.get(f"{GRAPH}/{PAGE_ID}", params={"fields": "access_token", "access_token": tok},
                                   timeout=60))
        _PAGE_TOKEN = page["access_token"]
    return _PAGE_TOKEN


def _clean_token() -> str:
    raw = os.getenv("META_PAGE_TOKEN") or ""
    tok = raw.strip()
    if tok.startswith("{"):  # pegaron la respuesta completa del Explorador
        try:
            tok = json.loads(tok).get("access_token", "")
        except ValueError:
            pass
    tok = tok.strip().strip('"').strip("'").strip()
    if tok.lower().startswith("access_token"):
        tok = tok.split(":", 1)[-1].split("=", 1)[-1].strip().strip('",').strip()
    if not tok:
        sys.exit("Falta el secreto META_PAGE_TOKEN.")
    return tok


def bloqueo() -> str:
    """Por qué la llave de Meta no puede publicar en la página ('' si sí puede). Es la misma prueba que hace cada
    subida (actuar como la página), hecha una sola vez por corrida y sin mostrar la llave."""
    try:
        _token()
    except SystemExit as exc:
        return str(exc.code or "falta la llave")
    except Exception as exc:  # noqa: BLE001
        return " ".join(str(exc).split())[:300]
    return ""


AVISO_BLOQUEO = ("::notice::La llave de Meta de {canal} no puede publicar en la página ({motivo}). No se intenta "
                 "ninguna subida; los videos quedan pendientes y salen solos cuando haya llave nueva "
                 "(el chequeo de salud ya lo avisó).")


def token_report() -> None:
    """Diagnóstico sin mostrar el token."""
    raw = os.getenv("META_PAGE_TOKEN") or ""
    tok = _clean_token() if raw else ""
    print(f"Token: largo {len(tok)}, empieza con EAA: {tok.startswith('EAA')}, "
          f"tenía espacios/comillas extra: {raw != tok}, espacios internos: {' ' in tok}")


def _check(r: requests.Response, step: str = "") -> dict:
    try:
        data = r.json()
    except ValueError:
        data = {"raw": r.text[:500]}
    if r.status_code >= 400 or "error" in data:
        err = data.get("error", data)
        # nunca imprimimos el token: la URL de la petición no se muestra
        raise RuntimeError(f"[{step}] Meta respondió {r.status_code}: {json.dumps(err, ensure_ascii=False)[:600]}")
    return data


def caption(entry: dict) -> str:
    desc = entry.get("description_es", "").strip()
    return (f"{entry['title_es']}\n\n{desc}\n\n"
            "🌱 Un cuento nuevo y original cada día con Enty, Lumi, Nubi, Tito y Kiki.\n"
            f"▶️ Más cuentos y videos para aprender en YouTube: {YT_CANAL}\n\n"
            "#CuentosInfantiles #CuentosParaNiños #CuentosCortos #Enty #Reels")


def public_on_youtube(ids: list[str]) -> set[str]:
    from googleapiclient.discovery import build

    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    public = set()
    for i in range(0, len(ids), 50):
        res = yt.videos().list(part="status", id=",".join(ids[i:i + 50])).execute()
        for it in res.get("items", []):
            if it["status"].get("privacyStatus") == "public":
                public.add(it["id"])
    return public


def download_video(slug: str, dest: Path) -> Path:
    """Busca el .mp4 en el release; si no está, en los artefactos recientes (y lo guarda en el release)."""
    dest.mkdir(parents=True, exist_ok=True)
    video = dest / f"{slug}.mp4"
    got = subprocess.run(["gh", "release", "download", RELEASE_TAG, "--pattern", video.name,
                          "--dir", str(dest), "--clobber"])
    if got.returncode == 0 and video.exists():
        return video
    runs = subprocess.run(["gh", "api", "repos/{owner}/{repo}/actions/artifacts?per_page=100",
                           "--jq", '.artifacts[] | select(.name=="shorts-enty" and (.expired|not)) | .workflow_run.id'],
                          capture_output=True, text=True, check=True).stdout.split()
    for run in runs:
        tmp = dest / f"run-{run}"
        if subprocess.run(["gh", "run", "download", run, "-n", "shorts-enty", "-D", str(tmp)]).returncode:
            continue
        found = next(tmp.rglob(video.name), None)
        if found:
            found.replace(video)
            if subprocess.run(["gh", "release", "view", RELEASE_TAG], capture_output=True).returncode:
                subprocess.run(["gh", "release", "create", RELEASE_TAG, "--title", "Videos de Enty",
                                "--notes", "Videos producidos, para copiarlos a Facebook e Instagram."])
            subprocess.run(["gh", "release", "upload", RELEASE_TAG, str(video), "--clobber"])
            return video
    raise FileNotFoundError(video.name)


def facebook_reel(video: Path, text: str) -> str:
    tok = _token()
    start = _check(requests.post(f"{GRAPH}/{PAGE_ID}/video_reels",
                                 data={"upload_phase": "start", "access_token": tok}, timeout=60), "fb inicio")
    vid = start["video_id"]
    size = video.stat().st_size
    _check(requests.post(f"{RUPLOAD}/video-upload/v27.0/{vid}",
                         headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size),
                                  "Content-Type": "application/octet-stream"},
                         data=video.read_bytes(), timeout=600), "fb subir")
    _check(requests.post(f"{GRAPH}/{PAGE_ID}/video_reels",
                         data={"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                               "description": text, "access_token": tok}, timeout=60), "fb publicar")
    return vid


def facebook_video(video: Path, title: str, text: str) -> str:
    """Video normal (horizontal, largo) en la página de Facebook. Se sube por partes (subida reanudable):
    de un solo golpe Meta rechaza los largos de más de 8 min con 413 (archivo demasiado grande)."""
    tok = _token()
    url = f"https://graph-video.facebook.com/v27.0/{PAGE_ID}/videos"
    size = video.stat().st_size
    start = _check(requests.post(url, data={"upload_phase": "start", "file_size": str(size), "access_token": tok},
                                 timeout=60), "fb video inicio")
    sesion, ini, fin = start["upload_session_id"], int(start["start_offset"]), int(start["end_offset"])
    with video.open("rb") as fh:
        while ini < fin:
            fh.seek(ini)
            parte = fh.read(fin - ini)
            for intento in range(3):
                r = requests.post(url, data={"upload_phase": "transfer", "upload_session_id": sesion,
                                             "start_offset": str(ini), "access_token": tok},
                                  files={"video_file_chunk": (video.name, parte, "application/octet-stream")},
                                  timeout=600)
                if r.ok or intento == 2:
                    break
                print(f"   parte en {ini} falló ({r.status_code}); reintento", flush=True)
                time.sleep(10 * (intento + 1))
            sig = _check(r, "fb video parte")
            ini, fin = int(sig["start_offset"]), int(sig["end_offset"])
    fin_r = _check(requests.post(url, data={"upload_phase": "finish", "upload_session_id": sesion, "title": title[:250],
                                            "description": text, "published": "true", "access_token": tok},
                                 timeout=120), "fb video publicar")
    if not fin_r.get("success", True):
        raise RuntimeError(f"[fb video publicar] Meta no confirmó: {fin_r}")
    return start.get("video_id") or fin_r.get("video_id") or fin_r["id"]


def instagram_reel(video: Path, text: str, seconds: float | None = None) -> str:
    """Instagram a veces falla al recibir el archivo ("ProcessingFailedError"); se reintenta con un contenedor nuevo."""
    for intento in range(3):
        try:
            return _instagram_reel(video, text, seconds)
        except RuntimeError as exc:
            if intento == 2 or "ProcessingFailedError" not in str(exc) and "ig subir" not in str(exc):
                raise
            print(f"   Instagram falló al recibir el video; reintento en {30 * (intento + 1)} s", flush=True)
            time.sleep(30 * (intento + 1))


def _instagram_reel(video: Path, text: str, seconds: float | None = None) -> str:
    tok = _token()
    cont = _check(requests.post(f"{GRAPH}/{IG_ID}/media", params={"upload_type": "resumable"},
                                data={"media_type": "REELS", "caption": text, "access_token": tok,
                                      # portada: la escena final, con todos los amigos juntos y felices
                                      "thumb_offset": str(int(max(1.5, (seconds or 4) - 2.5) * 1000))},
                                timeout=60), "ig contenedor")
    cid = cont["id"]
    size = video.stat().st_size
    _check(requests.post(cont.get("uri") or f"{RUPLOAD}/ig-api-upload/v27.0/{cid}",
                         headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size),
                                  "Content-Type": "application/octet-stream"},
                         data=video.read_bytes(), timeout=600), "ig subir")
    return _ig_wait_publish(cid)


def _ig_wait_publish(cid: str) -> str:
    tok = _token()
    for _ in range(60):  # hasta ~10 min procesando
        st = _check(requests.get(f"{GRAPH}/{cid}", params={"fields": "status_code,status", "access_token": tok},
                                 timeout=60), "ig estado")
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram no pudo procesar el video: {st.get('status')}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram tardó demasiado en procesar el video.")
    pub = _check(requests.post(f"{GRAPH}/{IG_ID}/media_publish",
                               data={"creation_id": cid, "access_token": tok}, timeout=60), "ig publicar")
    return pub["id"]


def diagnostico() -> None:
    """Crea contenedores de prueba en Instagram SIN publicarlos (caducan solos en 24 h)."""
    tok = _token()
    info = requests.get(f"{GRAPH}/{IG_ID}", params={"fields": "username,account_type,media_count", "access_token": tok},
                        timeout=60).json()
    print("Cuenta IG:", {k: info.get(k) for k in ("username", "account_type", "media_count", "error")})
    lim = requests.get(f"{GRAPH}/{IG_ID}/content_publishing_limit", params={"fields": "config,quota_usage",
                       "access_token": tok}, timeout=60).json()
    print("Límite:", lim)
    pruebas = {
        "video de muestra": {"media_type": "REELS",
                             "video_url": "https://www.w3schools.com/html/mov_bbb.mp4"},
    }
    hist = json.loads(config.HISTORY_FILE.read_text(encoding="utf-8"))
    pruebas["video de muestra + texto de Kiki"] = {**pruebas["video de muestra"], "caption": caption(hist[0])}
    video = download_video(hist[0]["slug"], config.OUT / "redes")
    for name, data in pruebas.items():
        r = requests.post(f"{GRAPH}/{IG_ID}/media", data={**data, "access_token": tok}, timeout=60).json()
        if "id" not in r:
            print(name, "→ contenedor:", r)
            continue
        for _ in range(30):
            st = requests.get(f"{GRAPH}/{r['id']}", params={"fields": "status_code,status", "access_token": tok},
                              timeout=60).json()
            if st.get("status_code") in ("FINISHED", "ERROR", "EXPIRED"):
                break
            time.sleep(10)
        print(name, "→", st)
    for name, extra in (("Kiki subido directo, sin texto", {}),):
        r = requests.post(f"{GRAPH}/{IG_ID}/media", params={"upload_type": "resumable"},
                          data={"media_type": "REELS", "access_token": tok, **extra}, timeout=60).json()
        print(name, "contenedor:", {k: v for k, v in r.items() if k != "uri"})
        print("archivo:", video, video.stat().st_size, "bytes", "uri:", (r.get("uri") or "")[:45])
        up = requests.post(r.get("uri") or f"{RUPLOAD}/ig-api-upload/{r['id']}",
                           headers={"Authorization": f"OAuth {tok}", "offset": "0",
                                    "file_size": str(video.stat().st_size), "Content-Type": "application/octet-stream"},
                           data=video.read_bytes(), timeout=600)
        print(name, "subida:", up.status_code, up.text[:300])
        for _ in range(30):
            st = requests.get(f"{GRAPH}/{r['id']}", params={"fields": "status_code,status,video_status",
                                                            "access_token": tok}, timeout=60).json()
            if st.get("status_code") in ("FINISHED", "ERROR", "EXPIRED"):
                break
            time.sleep(10)
        print(name, "→", st)
    if False:
        os.system(f"ffprobe -v error -show_format -show_streams {video} | grep -E 'codec_name|profile|width|height|r_frame_rate|sample_rate|duration=|bit_rate|has_b_frames|level|color|field_order'")


# ---------------------------------------------------------------- qué sale en cada corrida (los dos canales)
AL_DIA_HORAS = 36         # Instagram: lo de las últimas 36 h sale primero (lo más nuevo antes)
ATRASADO_CADA_HORAS = 8   # Instagram: lo más viejo sale de uno en uno
POR_CORRIDA = 2           # Instagram
FB_ENTRE_ATRASADOS_MIN = 110   # Facebook: si el chequeo relanza la copia de noche, no sale otro atrasado antes de tiempo
LIMITE_MIN = 20  # GitHub corta la corrida a los 30 min: pasado esto no se empieza otra subida y sigue en la próxima
# Errores de Instagram que son de la cuenta (no la encuentra o la restringe), no del video: no se insiste en la corrida.
IG_CUENTA = ('"error_subcode": 33', '"error_subcode": 2207050', '"error_subcode": 2207051', '"code": 368')


@dataclass
class Video:
    """Un video producido y lo que se sabe de su copia a redes."""
    e: dict                      # su entrada en el historial
    rec: dict                    # donde se anotan facebook_id, instagram_id… (en Stories es la misma entrada)
    largo: bool
    texto: Callable[[dict], str]
    guardar: Callable[[], None]
    hora: str = ""               # cuándo salió en YouTube

    def __post_init__(self) -> None:
        self.hora = self.e.get("publicar_en") or ""

    @property
    def titulo(self) -> str:
        return self.e.get("title_es", self.e["slug"])


def _ya() -> str:
    return limites.ahora().strftime(limites.ISO)


def _hace(horas: float) -> str:
    return (limites.ahora() - timedelta(hours=horas)).strftime(limites.ISO)


def _faltan(cola: list[Video], key: str) -> list[Video]:
    return [v for v in cola if not v.rec.get(key) and programa.ATRASADOS_DESDE <= v.hora <= _ya()]


def _toca_en_facebook(canal: str, cola: list[Video]) -> Video | None:
    """Uno por corrida: el que acaba de salir en YouTube; de noche, el atrasado más viejo. Lo que perdió su hora se
    va a la fila de la noche. El que falla pasa al final de la fila para no atorarla."""
    faltan = _faltan(cola, "facebook_id")
    nuevos = [v for v in faltan if v.hora > _hace(programa.CADA_HORAS)]
    if nuevos:
        return max(nuevos, key=lambda v: v.hora)
    if faltan:
        print(f"{len(faltan)} atrasado(s) en fila para Facebook: salen de uno en uno a las "
              f"{', '.join(programa.HORAS_ATRASADOS)} (Ciudad de México).")
    if not faltan or not programa.es_hora_de_atrasados(limites.ahora()) \
            or limites.ultima_subida_facebook(canal) > _hace(FB_ENTRE_ATRASADOS_MIN / 60):
        return None
    return min(faltan, key=lambda v: (v.rec.get("facebook_fallas", 0), v.hora))


def facebook(canal: str, cola: list[Video], slug: str | None = None) -> int:
    """Shorts como Reel y largos como video normal. Devuelve cuántos fallaron (el freno de Facebook no cuenta)."""
    if slug:
        todo = [v for v in cola if v.e["slug"] == slug and not v.rec.get("facebook_id")]
    elif limites.hasta_facebook(canal):
        print(limites.texto_pausa_facebook(canal))
        return 0
    else:
        v = _toca_en_facebook(canal, cola)
        todo = [v] if v else []
    failed = 0
    for v in todo:
        try:
            mp4 = download_video(v.e["slug"], config.OUT / "redes")
            v.rec["facebook_id"] = facebook_video(mp4, v.titulo, v.texto(v.e)) if v.largo else \
                facebook_reel(mp4, v.texto(v.e))
            limites.facebook_acepto(canal)
            print(f"  ✓ Facebook: {v.titulo} ({v.rec['facebook_id']})")
        except Exception as exc:  # noqa: BLE001 — sigue Instagram
            print(f"  ✗ Facebook: {v.titulo}: {exc}")
            if limites.es_freno_facebook(exc):
                limites.anotar_freno_facebook(canal)   # ya quedó anotado: no es una corrida fallida
            else:
                v.rec["facebook_fallas"] = v.rec.get("facebook_fallas", 0) + 1
                failed += 1
        v.guardar()   # antes de Instagram: si la corrida se corta ahí, lo de Facebook ya quedó anotado
    return failed


def _toca_en_instagram(cola: list[Video]) -> list[Video]:
    """Dos por corrida: lo de las últimas 36 h, lo más nuevo antes, y al final un atrasado si ya pasaron 8 h del último."""
    faltan = _faltan(cola, "instagram_id")
    al_dia = sorted((v for v in faltan if v.hora >= _hace(AL_DIA_HORAS)), key=lambda v: v.hora, reverse=True)
    atras = sorted((v for v in faltan if v.hora < _hace(AL_DIA_HORAS)), key=lambda v: v.hora)
    ultimo = max((v.rec.get("atrasado_en") or "" for v in cola), default="")
    if atras:
        print(f"{len(atras)} atrasado(s) en fila para Instagram; sale uno cada {ATRASADO_CADA_HORAS} h.")
    return (al_dia + (atras[:1] if ultimo <= _hace(ATRASADO_CADA_HORAS) else []))[:POR_CORRIDA]


def instagram(cola: list[Video], inicio: float, slug: str | None = None) -> int:
    """Solo Shorts: ahí no caben los largos."""
    cola = [v for v in cola if not v.largo]
    todo = [v for v in cola if v.e["slug"] == slug and not v.rec.get("instagram_id")] if slug else _toca_en_instagram(cola)
    failed = 0
    for v in todo:
        if _sin_tiempo(inicio):
            print(f"Ya pasaron {LIMITE_MIN} min: lo que falta de Instagram queda para la siguiente corrida.")
            break
        try:
            mp4 = download_video(v.e["slug"], config.OUT / "redes")
            v.rec["instagram_id"] = instagram_reel(mp4, v.texto(v.e), v.e.get("segundos"))
            if v.hora < _hace(AL_DIA_HORAS):
                v.rec["atrasado_en"] = _ya()
            print(f"  ✓ Instagram: {v.titulo} ({v.rec['instagram_id']})")
        except Exception as exc:  # noqa: BLE001
            print(f"  ✗ Instagram: {v.titulo}: {exc}")
            failed += 1
            if any(c in str(exc) for c in IG_CUENTA):
                break
        v.guardar()
    return failed


def _sin_tiempo(inicio: float) -> bool:
    return time.monotonic() - inicio > LIMITE_MIN * 60


# ---------------------------------------------------------------- Enty Stories

def caption_largo(e: dict) -> str:
    return (f"{e['title_es']}\n\n{e.get('description_es', '').strip()}\n\n"
            "🌱 Cuentos y videos educativos de Enty, Lumi, Nubi, Tito y Kiki para niños de 2 a 7 años.\n"
            f"▶️ Más videos en YouTube: {YT_CANAL}\n\n"
            + ("#CuentosInfantiles #CuentosParaDormir #Enty" if e.get("compilacion")
               else "#VideosEducativos #AprendeConEnty #NiñosPreescolar #Enty"))


def _historial(path: Path, largo: bool) -> list[Video]:
    hist = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []

    def guardar() -> None:
        path.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")
    return [Video(e, e, largo, caption_largo if largo else caption, guardar) for e in hist]


def _hora_de_aprobados(cola: list[Video]) -> None:
    """Con la aprobación a mano (ENTY_AUTO_SCHEDULE=0) no hay horario: su hora llega cuando ya es público en YouTube."""
    sin_hora = [v for v in cola if not v.hora and not v.largo and v.e.get("youtube_id")
                and not (v.rec.get("facebook_id") and v.rec.get("instagram_id"))]
    publicos = public_on_youtube([v.e["youtube_id"] for v in sin_hora]) if sin_hora else set()
    for v in sin_hora:
        if v.e["youtube_id"] in publicos:
            v.hora = _ya()


def main() -> None:
    ap = argparse.ArgumentParser(prog="enty.redes")
    ap.add_argument("--slug", help="publicar este video ya, sin esperar su hora")
    ap.add_argument("--diagnostico", action="store_true", help="prueba Instagram sin publicar nada")
    ap.add_argument("--borrar-facebook", help="id de un video de la página que hay que borrar (p. ej. una versión con error)")
    args = ap.parse_args()
    if args.borrar_facebook:
        r = requests.delete(f"{GRAPH}/{args.borrar_facebook}", params={"access_token": _token()}, timeout=60)
        print("Borrado de Facebook:", _check(r, "fb borrar"))
        return
    if args.diagnostico:
        return diagnostico()

    inicio = time.monotonic()
    if not args.slug:
        motivo = bloqueo()
        if motivo:  # una línea y fuera: sin esto cada corrida fallaba video por video (64 corridas rojas al día)
            print(AVISO_BLOQUEO.format(canal="Enty Stories", motivo=motivo))
            return
    token_report()
    cola = _historial(config.HISTORY_FILE, False) + _historial(config.DATA / "historial_largos.json", True)
    if not args.slug:
        _hora_de_aprobados(cola)
    if facebook("stories", cola, args.slug) + instagram(cola, inicio, args.slug):
        sys.exit(1)


if __name__ == "__main__":
    main()
