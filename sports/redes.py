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
import time

from enty import redes as R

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


def caption_largo(e: dict) -> str:
    return caption(e).replace(" #Reels", "")


def _cola() -> list[R.Video]:
    """Shorts y largos ya producidos. Lo copiado se anota en redes.json, no en el historial."""
    st = _estado()
    cola = []
    for path, largo in ((config.HISTORY_FILE, False), (HIST_LARGOS, True)):
        for e in json.loads(path.read_text(encoding="utf-8")) if path.exists() else []:
            rec = st.get(e["slug"], {})

            def guardar(slug: str = e["slug"], rec: dict = rec) -> None:
                st[slug] = rec
                _guardar(st)
            cola.append(R.Video(e, rec, largo, caption_largo if largo else caption, guardar))
    return cola


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.redes")
    ap.add_argument("--slug")
    ap.add_argument("--verificar", action="store_true", help="solo revisa que el token sirva (no publica nada)")
    a = ap.parse_args()
    inicio = time.monotonic()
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
    cola = _cola()
    if R.facebook("sports", cola, a.slug) + (R.instagram(cola, inicio, a.slug) if IG_ID else 0):
        sys.exit(1)


if __name__ == "__main__":
    main()
