"""Miniaturas de Enty Stories: dibuja la de cada Short (1080x1920) y pone en YouTube las que faltan.

  python -m enty.portada                    pone UNA: la del video que está por salir o, si no hay, una atrasada
  python -m enty.portada --atrasadas 320    pone las que faltan una por una, durante 320 minutos como mucho
  python -m enty.portada --muestra cuentos/052-*.json --salida /tmp/portadas   solo las dibuja

La miniatura de un Short es una escena del propio cuento con el título encima. La de los largos y las compilaciones
es la que se hizo al producirlos, guardada en el release `videos`.

YouTube responde 429 («demasiadas miniaturas») si se suben muchas seguidas: se pone una a la vez, con PAUSA_S entre
una y otra (regla de SM), y una hora de espera tras un 429. La hora de cada una queda en el historial
(`miniatura_en`) para que la respeten todas las corridas. Primero va siempre el video que está por salir.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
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


def _arriba(sc: dict) -> float:
    """Hasta dónde llega (px de la miniatura) el personaje más alto de la escena."""
    from .calidad import _caja_personaje
    from .animate import BASE_HEIGHT, FLYERS, SIZE, colocar
    from .scene import BG_H, BG_W, GROUND_Y

    chars = [c for c in colocar(sc.get("personajes", [])) if c.get("nombre") in BASE_HEIGHT]
    tops = [(float(c.get("x", 0.5)) * BG_W, GROUND_Y + 170 - h, h) for c in chars if c["nombre"] not in FLYERS
            for h in [BASE_HEIGHT[c["nombre"]] * SIZE.get(c.get("tamano", "normal"), 1.0) * c.get("_k", 1.0)]]
    return min((_caja_personaje(c, tops)[1] for c in chars), default=BG_H) * H / BG_H


def elegir_escena(story: dict, alto_titulo: float) -> int:
    """Una escena que no sea la del final: con el título libre de personajes, y mejor si sale quien se nombra en
    el título, varios amigos y algún objeto del cuento."""
    palabras = set(re.findall(r"\w+", titulo(story).lower()))

    def nota(i: int) -> float:
        sc = story["scenes"][i]
        tapa = max(0.0, alto_titulo - (_arriba(sc) + BAJAR_MAX))
        nombres = {c.get("nombre") for c in sc.get("personajes", [])}
        n = len(nombres)
        return -tapa / 40 + min(n, 3) + (1.5 if sc.get("objetos") else 0) - (3 if n == 0 else 0) - i * 0.4 \
            + 2.5 * len(nombres & palabras)

    return max(range(max(1, len(story["scenes"]) - 1)), key=nota)


def portada_short(story: dict, out: Path) -> Path:
    from .animate import scene_frame

    sprites = _renglones(titulo(story))
    alto = TITULO_Y + sum(s.height - 22 for s in sprites) + TITULO_AIRE
    i = elegir_escena(story, alto)
    antes, config.CINE = config.CINE, True      # el mismo acabado que llevan hoy los videos
    try:
        im = scene_frame(story["scenes"][i], 1.0, 4.0, i, None)
    finally:
        config.CINE = antes
    baja = int(max(0, min(BAJAR_MAX, alto - _arriba(story["scenes"][i]))))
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
    return por_salir + salieron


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
    if h.get("largo") or h.get("compilacion"):
        r = subprocess.run(["gh", "release", "download", "videos", "-p", out.name, "-D", str(tmp), "--clobber"],
                           capture_output=True, text=True)
        if r.returncode == 0 and out.exists():
            return out
        if h.get("compilacion"):
            raise RuntimeError(f"no está {out.name} en el release videos")
        from .largo import LARGOS, load, miniatura
        return miniatura(next(e for e in map(load, LARGOS.glob("*.json")) if e["slug"] == h["slug"]), out)
    for p in (config.ROOT / "cuentos").glob("*.json"):
        story = json.loads(p.read_text(encoding="utf-8"))
        if story.get("slug") == h["slug"]:
            return portada_short(story, out)
    raise RuntimeError(f"no encuentro el guion de {h['slug']}")


def poner(yt, video_id: str, thumb: Path) -> str:
    from googleapiclient.http import MediaFileUpload

    try:
        yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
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


def una(yt) -> str | None:
    """Pone la que toca y lo anota. None si no hay ninguna o todavía hay que esperar."""
    hist = _leer()
    todas = [h for v in hist.values() for h in v]
    ahora = datetime.now(timezone.utc)
    pend = pendientes(todas, ahora)
    if not pend or espera(todas, ahora) > 0:
        print(f"{len(pend)} miniaturas por poner; faltan {espera(todas, ahora) / 60:.0f} min para la siguiente.")
        return None
    h = pend[0]
    print(f"{len(pend)} por poner; va {h['slug']} ({h['youtube_id']}, sale {h.get('publicar_en')}).", flush=True)
    try:
        r = poner(yt, h["youtube_id"], imagen(h))
    except Exception as exc:  # noqa: BLE001 — una imagen que no se pudo hacer no detiene a las demás
        print(f"   No pude hacer la miniatura: {str(exc)[:300]}")
        r = FALLO
    anotar(h, r)
    print(f"   {r}", flush=True)
    for f, v in hist.items():
        (config.ROOT / f).write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")
    return r


def _al_dia() -> None:
    subprocess.run(["git", "fetch", "-q", "origin", "main"], cwd=config.ROOT, check=True)
    subprocess.run(["git", "checkout", "-q", "-f", "--detach", "FETCH_HEAD"], cwd=config.ROOT, check=True)


def atrasadas(yt, minutos: int) -> list[str]:
    """Pone las que faltan una por una. Entre una y otra lee el historial de main y guarda ahí lo que puso, para que
    ninguna otra corrida la repita. Se detiene si no queda ninguna o si YouTube no da permiso."""
    from salud.guardar import guardar

    fin, hechas = time.monotonic() + minutos * 60, []
    while True:
        _al_dia()
        todas = [h for v in _leer().values() for h in v]
        ahora = datetime.now(timezone.utc)
        if not pendientes(todas, ahora):
            print("No queda ninguna miniatura por poner.")
            break
        falta = espera(todas, ahora)
        if time.monotonic() + falta >= fin:
            print("Se acabó el tiempo de esta corrida.")
            if PUESTA in hechas and os.getenv("GITHUB_OUTPUT"):   # si no puso ninguna, relanzar sería insistir en vano
                with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
                    fh.write("seguir=si\n")
            break
        if falta:
            time.sleep(falta + 1)
            continue
        r = una(yt)
        guardar("Historial: miniatura de Stories", list(HISTORIALES))
        if r:
            hechas.append(r)
        if r == SIN_PERMISO:
            break
    print(f"Puestas: {hechas.count(PUESTA)} de {len(hechas)} intentos.")
    return hechas


def main() -> None:
    ap = argparse.ArgumentParser(prog="enty.portada")
    ap.add_argument("--atrasadas", type=int, metavar="MINUTOS")
    ap.add_argument("--muestra", nargs="*", metavar="GUION")
    ap.add_argument("--salida", default="/tmp/portadas")
    a = ap.parse_args()
    if a.muestra is not None:
        for g in a.muestra:
            story = json.loads(Path(g).read_text(encoding="utf-8"))
            print(portada_short(story, Path(a.salida) / f"{story['slug']}.jpg"))
        return
    from googleapiclient.discovery import build

    from .publish import _creds

    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    hechas = atrasadas(yt, a.atrasadas) if a.atrasadas else [una(yt)]
    if SIN_PERMISO in hechas or FALLO in hechas:
        sys.exit("Alguna miniatura no se pudo poner (detalle arriba).")


if __name__ == "__main__":
    main()
