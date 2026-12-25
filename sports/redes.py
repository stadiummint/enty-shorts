"""Copia los videos de Enty Sports a su página de Facebook y a su Instagram, a la misma hora que salen en YouTube.

  python -m sports.redes             # publica lo que ya llegó a su hora (Shorts como Reel en FB e IG; largos en FB)
  python -m sports.redes --slug X    # fuerza un video

Usa las mismas funciones que Enty Stories (enty/redes.py), pero con la página, el Instagram, el token,
el historial y el release de Enty Sports. Si todavía no hay token o ids, avisa y no hace nada.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

from enty import redes as R
from salud import limites

from . import config

PAGE_ID = os.getenv("SPORTS_META_PAGE_ID") or "1505959255937461"  # página de Facebook "Enty Sports"
IG_ID = os.getenv("SPORTS_META_IG_USER_ID") or ""  # sin Instagram por ahora
YT_CANAL = "youtube.com/@EntySportsFacts"
HIST_LARGOS = config.DATA / "historial_largos.json"
ESTADO = config.DATA / "redes.json"  # {slug: {facebook_id, instagram_id}}: archivo aparte para no chocar con la producción


def _estado() -> dict:
    return json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {}


def _guardar(st: dict) -> None:
    ESTADO.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def _setup() -> bool:
    tok = os.getenv("SPORTS_META_PAGE_TOKEN", "")
    if not (tok and PAGE_ID):
        print("Enty Sports todavía no tiene Facebook configurado (falta SPORTS_META_PAGE_TOKEN o SPORTS_META_PAGE_ID).")
        return False
    os.environ["META_PAGE_TOKEN"] = tok
    R.PAGE_ID, R.IG_ID, R.RELEASE_TAG, R._PAGE_TOKEN = PAGE_ID, IG_ID, "videos-sports", None
    return True


def caption(e: dict) -> str:
    return (f"{e['title_es']}\n\n{e.get('description_es', '').strip()}\n\n"
            "🏆 Un dato curioso del deporte cada día, en español e inglés.\n"
            f"▶️ Más en YouTube: {YT_CANAL}\n\n#DatosCuriosos #Deportes #SportsFacts #EntySports #Reels")


def _due(e: dict, now: str, slug: str | None) -> bool:
    """Le toca si ya llegó su hora. Lo de más de 36 h solo entra si es de ATRASADOS_DESDE en adelante, y
    luego `_repartir` lo deja salir de uno en uno (así, al volver las redes, no se sube todo de golpe)."""
    if slug:
        return e.get("slug") == slug
    return bool(e.get("publicar_en") and e["publicar_en"] <= now
                and (not R.es_atrasado(e, now) or e["publicar_en"] >= R.ATRASADOS_DESDE))


def _repartir(todo: list[dict], now: str, slug: str | None) -> list[dict]:
    if slug:
        return todo
    return R.repartir(todo, now, max((v.get("atrasado_en") or "" for v in _estado().values()), default=""))


def _marcar(rec: dict, e: dict, now: str, slug: str | None) -> None:
    if not slug and R.es_atrasado(e, now):
        rec["atrasado_en"] = now


def shorts(slug: str | None, now: str, fb: R.TurnoFacebook) -> int:
    hist = json.loads(config.HISTORY_FILE.read_text(encoding="utf-8")) if config.HISTORY_FILE.exists() else []
    nets = [("Facebook", "facebook_id")] + ([("Instagram", "instagram_id")] if IG_ID else [])
    st = _estado()
    turnos = {"facebook_id": fb, "instagram_id": (ig := R.TurnoInstagram())}

    def faltan(e: dict) -> list[tuple[str, str]]:
        return [(net, k) for net, k in nets
                if not st.get(e["slug"], {}).get(k) and turnos[k].quedan]

    todo = _repartir([e for e in hist if _due(e, now, slug) and faltan(e)], now, slug)
    print(f"{len(todo)} Short(s) por publicar en {' e '.join(n for n, _ in nets)}.")
    failed = 0
    for e in todo:
        if not faltan(e):
            continue
        try:
            video = R.download_video(e["slug"], config.OUT / "redes")
        except Exception as exc:  # noqa: BLE001
            print(f"  ✗ {e['slug']}: no encontré el .mp4 ({exc})")
            failed += 1
            continue
        pend = faltan(e)
        rec = st.setdefault(e["slug"], {})
        for net, key in pend:
            try:
                rec[key] = fb.subir(R.facebook_reel, video, caption(e)) if key == "facebook_id" else \
                    ig.subir(video, caption(e), e.get("segundos"))
                print(f"  ✓ {net}: {e['title_es']} ({rec[key]})")
                _marcar(rec, e, now, slug)
            except Exception as exc:  # noqa: BLE001 — seguimos con la otra red
                print(f"  ✗ {net}: {e['title_es']}: {exc}")
                failed += not limites.es_freno_facebook(exc)
            _guardar(st)
    return failed


def largos(slug: str | None, now: str, fb: R.TurnoFacebook) -> int:
    hist = json.loads(HIST_LARGOS.read_text(encoding="utf-8")) if HIST_LARGOS.exists() else []
    st = _estado()
    todo = _repartir([e for e in hist if _due(e, now, slug) and not st.get(e["slug"], {}).get("facebook_id")],
                     now, slug)
    print(f"{len(todo)} video(s) largo(s) por publicar en Facebook.")
    failed = 0
    for e in todo:
        if not fb.quedan:
            break
        try:
            video = R.download_video(e["slug"], config.OUT / "redes")
            fid = fb.subir(R.facebook_video, video, e["title_es"], caption(e).replace(" #Reels", ""))
            st = _estado()  # releer: shorts/largos comparten la marca del último atrasado
            st.setdefault(e["slug"], {})["facebook_id"] = fid
            _marcar(st[e["slug"]], e, now, slug)
            _guardar(st)
            print(f"  ✓ Facebook (largo): {e['title_es']} ({fid})")
        except Exception as exc:  # noqa: BLE001
            print(f"  ✗ Facebook (largo): {e['title_es']}: {exc}")
            failed += not limites.es_freno_facebook(exc)
    return failed


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.redes")
    ap.add_argument("--slug")
    ap.add_argument("--verificar", action="store_true", help="solo revisa que el token sirva (no publica nada)")
    a = ap.parse_args()
    if not _setup():
        return
    if a.verificar:
        R.token_report()
        info = R._check(R.requests.get(f"{R.GRAPH}/{PAGE_ID}", params={"fields": "name", "access_token": R._token()},
                                       timeout=60), "verificar")
        dbg = R.requests.get(f"{R.GRAPH}/debug_token", params={"input_token": R._token(), "access_token": R._token()},
                             timeout=60).json().get("data", {})
        exp = dbg.get("expires_at")
        print(f"Token OK para la página «{info.get('name')}». Caduca: {'nunca' if exp == 0 else exp}")
        return
    if not a.slug:
        motivo = R.bloqueo()
        if motivo:
            print(R.AVISO_BLOQUEO.format(canal="Enty Sports", motivo=motivo))
            return
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    fb = R.TurnoFacebook("sports", forzado=bool(a.slug))
    failed = shorts(a.slug, now, fb) + largos(a.slug, now, fb)   # primero los Shorts del día
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
