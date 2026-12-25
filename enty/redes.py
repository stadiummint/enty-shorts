"""Copia a Facebook e Instagram los Shorts que ya están públicos en YouTube.

Corre en GitHub Actions varias veces al día:
  python -m enty.redes            # revisa y publica lo pendiente
  python -m enty.redes --slug X   # fuerza un video aunque no esté público en YouTube

Para cada video del historial con youtube_id:
  1. Pregunta a YouTube si ya es público (SM lo aprobó en Studio).
  2. Descarga el .mp4 del release "videos" del repositorio.
  3. Lo sube como Reel a la página de Facebook y a Instagram.
  4. Guarda en el historial que ya se publicó, para no repetirlo.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import requests

from salud import limites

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


# ---------------------------------------------------------------- atrasados
# Si las redes se caen unos días (p. ej. Meta bloquea la cuenta), al volver no subimos todo de golpe:
# lo de las últimas 36 h sale primero (lo más nuevo antes) y lo atrasado de uno en uno, cada 8 h, el más viejo antes.
# A cada red van como mucho 2 videos por corrida: el 24 dic salieron 14 casi juntos y Facebook frenó (código 368).
AL_DIA_HORAS = 36
ATRASADO_CADA_HORAS = 8
POR_CORRIDA = 2
LIMITE_MIN = 20  # GitHub corta la corrida a los 30 min: pasado esto no se empieza otra subida y sigue en la próxima
ATRASADOS_DESDE = os.getenv("ENTY_ATRASADOS_DESDE") or "2026-12-17T00:00:00Z"  # lo anterior a esto ya no se sube


def _hace(now: str, horas: float) -> str:
    from datetime import datetime, timedelta
    return (datetime.strptime(now, "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=horas)).strftime("%Y-%m-%dT%H:%M:%SZ")


def es_atrasado(e: dict, now: str) -> bool:
    return bool(e.get("publicar_en")) and e["publicar_en"] < _hace(now, AL_DIA_HORAS)


def repartir(due: list[dict], now: str, ultimo_atrasado: str) -> list[dict]:
    """De lo que ya llegó a su hora: lo reciente y, al final, un atrasado si ya pasaron 8 h del último."""
    al_dia = sorted((e for e in due if not es_atrasado(e, now)), key=lambda e: e["publicar_en"], reverse=True)
    atras = sorted((e for e in due if es_atrasado(e, now) and e["publicar_en"] >= ATRASADOS_DESDE),
                   key=lambda e: e["publicar_en"])
    if not atras:
        return al_dia
    if ultimo_atrasado and ultimo_atrasado > _hace(now, ATRASADO_CADA_HORAS):
        print(f"{len(atras)} atrasado(s) en cola; el siguiente sale {ATRASADO_CADA_HORAS} h después del último ({ultimo_atrasado}).")
        return al_dia
    print(f"{len(atras)} atrasado(s) en cola; esta vez sale: {atras[0].get('title_es', atras[0]['slug'])}.")
    return al_dia + atras[:1]


def _ultimo_atrasado_stories() -> str:
    marcas = []
    for f in (config.HISTORY_FILE, config.DATA / "historial_largos.json"):
        if f.exists():
            marcas += [e.get("atrasado_en") or "" for e in json.loads(f.read_text(encoding="utf-8"))]
    return max(marcas, default="")


class TurnoFacebook:
    """Lo que Facebook acepta en una corrida: pocos videos, y ninguno más desde que frena (código 368)."""

    def __init__(self, canal: str, forzado: bool = False):
        self.canal = canal
        self.quedan = POR_CORRIDA
        if not forzado and limites.hasta_facebook(canal):
            print(limites.texto_pausa_facebook(canal))
            self.quedan = 0

    def subir(self, funcion, *args) -> str:
        self.quedan -= 1
        try:
            fid = funcion(*args)
        except Exception as exc:
            if limites.es_freno_facebook(exc):
                limites.anotar_freno_facebook(self.canal)
                self.quedan = 0
            raise
        limites.facebook_acepto(self.canal)
        return fid


class TurnoInstagram:
    """Igual de pocos videos por corrida, y ninguno más si Meta no deja usar la cuenta (no la encuentra o la restringe)."""
    CUENTA = ('"error_subcode": 33', '"error_subcode": 2207050', '"error_subcode": 2207051', '"code": 368')

    def __init__(self):
        self.quedan = POR_CORRIDA

    def subir(self, *args) -> str:
        self.quedan -= 1
        try:
            return instagram_reel(*args)
        except Exception as exc:
            if any(c in str(exc) for c in self.CUENTA):
                self.quedan = 0
            raise


def largos(slug: str | None, fb: TurnoFacebook, inicio: float) -> None:
    """Videos largos: a su hora (1:00 pm) se suben a Facebook como video normal. Instagram no, porque ahí
    solo caben Reels cortos."""
    from datetime import datetime, timezone

    path = config.DATA / "historial_largos.json"  # (sin importar enty.largo: aquí no hay Pillow)
    hist = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    todo = [e for e in hist if not e.get("facebook_id") and
            (e.get("slug") == slug if slug else (e.get("publicar_en") and e["publicar_en"] <= now))]
    if not slug:
        todo = repartir(todo, now, _ultimo_atrasado_stories())
    print(f"{len(todo)} video(s) largo(s) por publicar en Facebook.")
    for e in todo:
        if not fb.quedan or _sin_tiempo(inicio):
            break
        try:
            video = download_video(e["slug"], config.OUT / "redes")
            text = (f"{e['title_es']}\n\n{e.get('description_es', '').strip()}\n\n"
                    "🌱 Cuentos y videos educativos de Enty, Lumi, Nubi, Tito y Kiki para niños de 2 a 7 años.\n"
                    f"▶️ Más videos en YouTube: {YT_CANAL}\n\n"
                    + ("#CuentosInfantiles #CuentosParaDormir #Enty" if e.get("compilacion")
                       else "#VideosEducativos #AprendeConEnty #NiñosPreescolar #Enty"))
            e["facebook_id"] = fb.subir(facebook_video, video, e["title_es"], text)
            if not slug and es_atrasado(e, now):
                e["atrasado_en"] = now
            print(f"  ✓ Facebook (largo): {e['title_es']} ({e['facebook_id']})")
        except Exception as exc:  # noqa: BLE001
            print(f"  ✗ Facebook (largo): {e['title_es']}: {exc}")
        path.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


def _sin_tiempo(inicio: float) -> bool:
    return time.monotonic() - inicio > LIMITE_MIN * 60


def main() -> None:
    ap = argparse.ArgumentParser(prog="enty.redes")
    ap.add_argument("--slug", help="publicar este video aunque no esté público en YouTube")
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
    fb = TurnoFacebook("stories", forzado=bool(args.slug))
    failed = cortos(args.slug, fb, inicio)   # primero los Shorts del día; los largos, con lo que quede del turno
    largos(args.slug, fb, inicio)
    if failed:
        sys.exit(1)


def cortos(slug: str | None, fb: TurnoFacebook, inicio: float) -> int:
    from datetime import datetime, timezone

    hist = json.loads(config.HISTORY_FILE.read_text(encoding="utf-8")) if config.HISTORY_FILE.exists() else []
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    turnos = {"facebook_id": fb, "instagram_id": (ig := TurnoInstagram())}

    def faltan(e: dict) -> list[tuple[str, str]]:
        return [(net, key) for net, key in (("Facebook", "facebook_id"), ("Instagram", "instagram_id"))
                if not e.get(key) and turnos[key].quedan]

    if slug:
        todo = [e for e in hist if e.get("slug") == slug]
    else:
        pend = [e for e in hist if faltan(e)]
        # con horario: se publica cuando llega su hora; sin horario: cuando ya está público en YouTube
        todo = repartir([e for e in pend if e.get("publicar_en") and e["publicar_en"] <= now], now,
                        _ultimo_atrasado_stories())
        legacy = [e for e in pend if not e.get("publicar_en") and e.get("youtube_id")]
        if legacy:
            public = public_on_youtube([e["youtube_id"] for e in legacy])
            todo += [e for e in legacy if e["youtube_id"] in public]
    print(f"{len(todo)} video(s) por publicar en Facebook e Instagram.")
    if todo:
        token_report()

    failed = 0
    for i, e in enumerate(todo):
        if _sin_tiempo(inicio):
            print(f"Ya pasaron {LIMITE_MIN} min: {len(todo) - i} video(s) quedan para la siguiente corrida.")
            break
        if not faltan(e):
            continue
        try:
            video = download_video(e["slug"], config.OUT / "redes")
        except (FileNotFoundError, subprocess.CalledProcessError):
            print(f"  ✗ {e['slug']}: no encontré el .mp4 (ni en el release ni en los artefactos).")
            failed += 1
            continue
        text = caption(e)
        for net, key in faltan(e):
            if _sin_tiempo(inicio):
                break
            try:
                if key == "facebook_id":
                    e[key] = fb.subir(facebook_reel, video, text)
                else:
                    e[key] = ig.subir(video, text, e.get("segundos"))
                print(f"  ✓ {net}: {e['title_es']} ({e[key]})")
                if not slug and es_atrasado(e, now):
                    e["atrasado_en"] = now
            except Exception as exc:  # seguimos con la otra red
                print(f"  ✗ {net}: {e['title_es']}: {exc}")
                failed += not limites.es_freno_facebook(exc)   # el freno ya quedó anotado: no es una corrida fallida
            # tras cada red, no al final del video: si la corrida se corta en Instagram, lo de Facebook ya quedó anotado
            config.HISTORY_FILE.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")
    return failed


if __name__ == "__main__":
    main()
