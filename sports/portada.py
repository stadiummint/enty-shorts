"""Miniaturas verticales de los Shorts de Enty Sports (1080x1920): cancha del deporte, balón y el título grande.

  python -m sports.portada            pone la miniatura a los Shorts ya subidos que aún no la tienen
  python -m sports.portada --muestra  solo dibuja la del primer Short en /tmp/portada_short.jpg
"""
import argparse
import json
import re
import sys
from pathlib import Path

from PIL import Image

from . import config as C
from . import graficos as G

_SIN_EMOJI = re.compile(r"[^\u0000-\u24FF\u2C00-\uFFFF]|[\u2600-\u27BF\uFE0F]")


def portada(titulo: str, deporte: str, out: Path) -> Path:
    W, H = 1080, 1920
    dep = deporte if deporte in G.DEPORTES else "futbol"
    im = G.background(deporte or "futbol").crop((0, 0, W, H)).convert("RGBA")
    im.alpha_composite(Image.new("RGBA", (W, H), (*C.NAVY, 140)))
    G.paste_center(im, G.icon(dep, 640), W / 2, 1300, angle=-12)
    texto = " ".join(_SIN_EMOJI.sub("", titulo).split()).upper()
    lines, cur = [], ""
    for w in texto.split():
        test = f"{cur} {w}".strip()
        if G.text_sprite(test, 120, C.WHITE, 8).width <= 980 or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines = (lines + [cur])[:5]
    y = 230
    for li, line in enumerate(lines):
        s = G.text_sprite(line, G._fit_size(line, 120, 980), [C.WHITE, C.YELLOW, C.TURQUOISE][li % 3], 8)
        im.alpha_composite(s, (int((W - s.width) / 2), int(y)))
        y += s.height + 6
    wm = G._wordmark()
    G.paste_center(im, wm.resize((wm.width * 2 // 3, wm.height * 2 // 3)), W / 2, H - 170)
    im.convert("RGB").save(out, quality=90)
    return out


def poner(yt, video_id: str, titulo: str, deporte: str) -> bool:
    from googleapiclient.http import MediaFileUpload

    thumb = portada(titulo, deporte, Path("/tmp") / f"portada_{video_id}.jpg")
    try:
        yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
        print(f"   Miniatura puesta a {video_id}.")
        return True
    except Exception as exc:  # noqa: BLE001 — sin canal verificado YouTube no deja poner miniaturas
        print(f"   (No se pudo poner la miniatura a {video_id}: {str(exc)[:200]})")
        return False


def pendientes() -> None:
    from googleapiclient.discovery import build

    from .publicar import _creds

    path = C.HISTORY_FILE
    hist = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    pend = [h for h in hist if h.get("youtube_id") and not h.get("miniatura_puesta")]
    if not pend:
        print("Todos los Shorts ya tienen miniatura.")
        return
    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    fallos = 0
    for h in pend:
        if poner(yt, h["youtube_id"], h.get("title_es", ""), h.get("deporte") or "futbol"):
            h["miniatura_puesta"] = True
        else:
            fallos += 1
    path.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")
    if fallos:
        sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.portada")
    ap.add_argument("--muestra", action="store_true")
    a = ap.parse_args()
    if a.muestra:
        g = json.loads(sorted((C.ROOT / "guiones-sports").glob("*.json"))[0].read_text(encoding="utf-8"))
        print(portada(g["title_es"], g.get("deporte", "futbol"), Path("/tmp/portada_short.jpg")))
    else:
        pendientes()


if __name__ == "__main__":
    main()
