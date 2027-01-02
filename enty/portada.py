"""Miniaturas de Enty Stories: dibuja la de cada Short (1080x1920) y pone en YouTube las que faltan.

  python -m enty.portada                    pone UNA: la del video que está por salir o, si no hay, una atrasada
  python -m enty.portada --muestra cuentos/052-*.json --salida /tmp/portadas   solo las dibuja

La miniatura de un Short es una escena del propio cuento con el título encima; la de un Short en 3D sale de su propio
video y se hace al producirlo (`portada_3d`, guardada en el release `videos`). La de los largos y las compilaciones
es la que se hizo al producirlos, guardada en el release `videos`.

YouTube limita cuántas miniaturas acepta al día por canal: no publica el número, y a Stories le respondió 429
(«demasiadas miniaturas») después de 10 en unas 3 horas y media (24 dic), y seguía 10 horas después. El canal estrena 9 videos al día, así
que esos van primero y de las atrasadas se ponen pocas al día (`cupo_atrasadas`), para no dejar sin miniatura a un
video que está por salir. Entre una y otra pasan PAUSA_S, y una hora tras un 429. La hora de cada una queda en el
historial (`miniatura_en`) para que la respeten todas las corridas.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image

from . import config

W, H = 1080, 1920
TITULO_Y, TITULO_ANCHO, TITULO_AIRE = 90, 980, 30   # px: dónde empieza el título, su ancho y el aire debajo
BAJAR_MAX = 230          # cuánto se puede bajar la escena sin que se corten los objetos del suelo
COLORES = ("#FFD23F", "#FFFFFF", "#FF8FC7")          # los mismos de la miniatura de los largos
_SIN_EMOJI = re.compile(r"[^\u0000-\u24FF\u2C00-\uFFFF]|[\u2600-\u27BF\uFE0F]")

PAUSA_S = 12 * 60
PAUSA_LIMITE_S = 3600    # tras un 429
VENTANA_S = 40 * 60      # desde cuánto antes de publicarse se pone la miniatura
ISO = "%Y-%m-%dT%H:%M:%SZ"
HISTORIALES = ("data/historial.json", "data/historial_largos.json")
PUESTA, LIMITE, BORRADO, SIN_PERMISO, FALLO = "puesta", "limite", "borrado", "sin_permiso", "fallo"


# ---------------------------------------------------------------- dibujo

def titulo(story: dict) -> str:
    return " ".join(_SIN_EMOJI.sub("", story.get("miniatura") or story["title_es"]).split()).upper()


def _renglones(texto: str) -> list[Image.Image]:
    """El título entero en 4 renglones como mucho: si no cabe, baja la letra; nunca se cortan palabras."""
    from .largo import _wrap, text_img

    size = 170
    while True:
        ancho = TITULO_ANCHO - 40
        lineas = _wrap(texto, ancho, size)
        while ancho > 300 and len(parejas := _wrap(texto, ancho - 20, size)) == len(lineas):   # renglones parejos: nada de «¡NO» solo
            lineas, ancho = parejas, ancho - 20
        sprites = [text_img(li, size, COLORES[i % 3], 14) for i, li in enumerate(lineas)]
        if (len(lineas) <= 4 and max(s.width for s in sprites) <= TITULO_ANCHO) or size <= 70:
            return sprites
        size -= 8


def _arriba(sc: dict, i: int) -> float:
    """Hasta dónde llega (px de la miniatura) el personaje más alto de la escena."""
    from .estudio import cajas

    return min((k[1] for _, k in cajas(sc, i, 0)[0]), default=H)


def elegir_escena(story: dict, alto_titulo: float) -> int:
    """Una escena que no sea la del final: con el título libre de personajes, y mejor si sale quien se nombra en
    el título, varios amigos y algún objeto del cuento."""
    palabras = set(re.findall(r"\w+", titulo(story).lower()))

    def nota(i: int) -> float:
        sc = story["scenes"][i]
        tapa = max(0.0, alto_titulo - (_arriba(sc, i) + BAJAR_MAX))
        nombres = {c.get("nombre") for c in sc.get("personajes", [])}
        n = len(nombres)
        return -tapa / 40 + min(n, 3) + (1.5 if sc.get("objetos") else 0) - (3 if n == 0 else 0) - i * 0.4 \
            + 2.5 * len(nombres & palabras)

    return max(range(max(1, len(story["scenes"]) - 1)), key=nota)


def portada_3d(story: dict, out: Path) -> Path:
    """La de un Short en 3D: la escena elegida, tomada de los pedazos con los que se armó el video."""
    from .tresd import trozos

    return portada_short(story, out, lambda i: trozos.cuadro(story["slug"], i, 1.0))


def portada_short(story: dict, out: Path, escena=None) -> Path:
    from .estudio import scene_frame

    sprites = _renglones(titulo(story))
    alto = TITULO_Y + sum(s.height - 22 for s in sprites) + TITULO_AIRE
    i = elegir_escena(story, alto)
    sc = story["scenes"][i]
    im = escena(i) if escena else scene_frame(sc, 1.0, 4.0, i, cerca=False)      # la misma imagen que llevan hoy los videos, sin las hojas de la orilla
    baja = int(max(0, min(BAJAR_MAX, alto - _arriba(sc, i))))
    if baja:    # la escena baja para dejar libre el título; arriba sigue el cielo con el color de su borde
        borde = sorted(im.getpixel((x, 0)) for x in range(0, W, 8))
        lienzo = Image.new("RGB", (W, H), borde[len(borde) // 2])
        union = Image.new("L", (1, H), 255)      # se funden en 200 px para que no se note la unión
        union.putdata([min(255, y * 255 // 200) for y in range(H)])
        lienzo.paste(im, (0, baja), union.resize((W, H)))
        im = lienzo
    y = TITULO_Y
    for s in sprites:
        im.paste(s, ((W - s.width) // 2, y), s)
        y += s.height - 22
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=92)
    return out


# ---------------------------------------------------------------- qué toca

def _t(iso: str) -> datetime:
    return datetime.strptime(iso, ISO).replace(tzinfo=timezone.utc)


def pendientes(entradas: list[dict], ahora: datetime) -> list[dict]:
    """Las que ya se pueden poner, en orden: lo que está por salir, los largos ya publicados y los Shorts ya
    publicados (el más nuevo primero). Las que fallaron van al final para que no estorben a las demás."""
    iso, limite = ahora.strftime(ISO), (ahora + timedelta(seconds=VENTANA_S)).strftime(ISO)
    pend = [h for h in entradas if h.get("youtube_id") and not h.get("miniatura_puesta") and not h.get("ya_no_existe")
            and (h.get("publicar_en") or "") <= limite]
    por_salir = sorted((h for h in pend if (h.get("publicar_en") or "") > iso), key=lambda h: h["publicar_en"])
    salieron = sorted((h for h in pend if (h.get("publicar_en") or "") <= iso),
                      key=lambda h: h.get("publicar_en") or "", reverse=True)
    salieron.sort(key=lambda h: (h.get("miniatura_fallos", 0), not (h.get("largo") or h.get("compilacion"))))
    return por_salir + salieron[:cupo_atrasadas(entradas, ahora)]


def cupo_atrasadas(entradas: list[dict], ahora: datetime) -> int:
    """Cuántas miniaturas de videos ya publicados se pueden poner ahora. Ninguna si YouTube dio un 429 en las últimas
    24 h; si no, una al día y una más por cada 5 días seguidos sin 429, por si el límite del canal ya subió."""
    ultimo = max((h["miniatura_429_en"] for h in entradas if h.get("miniatura_429_en")), default="2026-12-24T00:00:00Z")
    dias = (ahora - _t(ultimo)).total_seconds() / 86400
    if dias < 1:
        return 0
    ayer = (ahora - timedelta(days=1)).strftime(ISO)
    hechas = sum(1 for h in entradas if h.get("miniatura_puesta") and h.get("miniatura_en", "") > ayer
                 and h["miniatura_en"] > (h.get("publicar_en") or ""))
    return max(0, 1 + int(dias // 5) - hechas)


def espera(entradas: list[dict], ahora: datetime) -> float:
    """Segundos que faltan para poder poner otra (0 si ya se puede)."""
    def falta(campo: str, pausa: int) -> float:
        horas = [h[campo] for h in entradas if h.get(campo)]
        return max(0.0, pausa - (ahora - _t(max(horas))).total_seconds()) if horas else 0.0

    return max(falta("miniatura_en", PAUSA_S), falta("miniatura_429_en", PAUSA_LIMITE_S))


def imagen(h: dict) -> Path:
    tmp = Path("/tmp/miniaturas")
    tmp.mkdir(exist_ok=True)
    out = tmp / f"{h['slug']}_miniatura.jpg"
    if h.get("largo") or h.get("compilacion") or h.get("estilo") == "3d":
        r = subprocess.run(["gh", "release", "download", "videos", "-p", out.name, "-D", str(tmp), "--clobber"],
                           capture_output=True, text=True)
        if r.returncode == 0 and out.exists():
            return out
        if h.get("compilacion"):
            raise RuntimeError(f"no está {out.name} en el release videos")
    if h.get("largo"):
        from .largo import LARGOS, load, miniatura
        return miniatura(next(e for e in map(load, LARGOS.glob("*.json")) if e["slug"] == h["slug"]), out)
    for p in (config.ROOT / "cuentos").glob("*.json"):
        story = json.loads(p.read_text(encoding="utf-8"))
        if story.get("slug") == h["slug"]:
            return portada_short(story, out)
    raise RuntimeError(f"no encuentro el guion de {h['slug']}")


def _youtube():
    from googleapiclient.discovery import build

    from .publish import _creds

    return build("youtube", "v3", credentials=_creds(), cache_discovery=False)


def poner(video_id: str, thumb: Path) -> str:
    from googleapiclient.http import MediaFileUpload

    def subir():
        _youtube().thumbnails().set(videoId=video_id,
                                    media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()

    try:
        try:
            subir()
        except OSError as exc:   # se cortó la conexión: no es respuesta de YouTube, se repite una vez
            print(f"   Se cortó la conexión ({exc}); lo repito.")
            subir()
        return PUESTA
    except Exception as exc:  # noqa: BLE001
        txt = str(exc)
        print(f"   YouTube no aceptó la miniatura de {video_id}: {txt[:300]}")
        estado = getattr(getattr(exc, "resp", None), "status", None)
        if str(estado) == "429" or "too many thumbnails" in txt.lower():
            return LIMITE
        if str(estado) == "404":
            return BORRADO
        return SIN_PERMISO if str(estado) == "403" else FALLO


def anotar(h: dict, r: str) -> None:
    """Deja en el historial lo que pasó con la miniatura de este video."""
    h["miniatura_en"] = datetime.now(timezone.utc).strftime(ISO)
    if r == PUESTA:
        h["miniatura_puesta"] = True
        h.pop("miniatura_fallos", None)
    elif r == BORRADO:
        h["ya_no_existe"] = True
    elif r == LIMITE:
        h["miniatura_429_en"] = h["miniatura_en"]
    else:
        h["miniatura_fallos"] = h.get("miniatura_fallos", 0) + 1


def _leer() -> dict[str, list[dict]]:
    return {f: json.loads((config.ROOT / f).read_text(encoding="utf-8")) for f in HISTORIALES}


def una() -> str | None:
    """Pone la que toca y lo anota. None si no hay ninguna o todavía hay que esperar."""
    hist = _leer()
    todas = [h for v in hist.values() for h in v]
    ahora = datetime.now(timezone.utc)
    pend = pendientes(todas, ahora)
    if not pend or espera(todas, ahora) > 0:
        print(f"{len(pend)} miniaturas por poner ahora; espera: {espera(todas, ahora) / 60:.0f} min.")
        return None
    h = pend[0]
    print(f"{len(pend)} por poner; va {h['slug']} ({h['youtube_id']}, sale {h.get('publicar_en')}).", flush=True)
    try:
        r = poner(h["youtube_id"], imagen(h))
    except Exception as exc:  # noqa: BLE001 — una imagen que no se pudo hacer no detiene a las demás
        print(f"   No pude hacer la miniatura: {str(exc)[:300]}")
        r = FALLO
    anotar(h, r)
    print(f"   {r}", flush=True)
    for f, v in hist.items():
        (config.ROOT / f).write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")
    return r


def main() -> None:
    ap = argparse.ArgumentParser(prog="enty.portada")
    ap.add_argument("--muestra", nargs="*", metavar="GUION")
    ap.add_argument("--salida", default="/tmp/portadas")
    a = ap.parse_args()
    if a.muestra is not None:
        for g in a.muestra:
            story = json.loads(Path(g).read_text(encoding="utf-8"))
            print(portada_short(story, Path(a.salida) / f"{story['slug']}.jpg"))
        return
    if una() in (SIN_PERMISO, FALLO):
        sys.exit("La miniatura no se pudo poner (detalle arriba).")


if __name__ == "__main__":
    main()
