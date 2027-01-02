"""Miniaturas verticales de los Shorts de Enty Sports (1080x1920): cancha del deporte, balón y el título grande.

  python -m sports.portada            pone la miniatura a los Shorts ya subidos que aún no la tienen
  python -m sports.portada --muestra  solo dibuja la del primer Short en /tmp/portada_short.jpg
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

from . import config as C
from . import graficos as G

_SIN_EMOJI = re.compile(r"[^\u0000-\u24FF\u2C00-\uFFFF]|[\u2600-\u27BF\uFE0F]")


def _lineas_que_caben(texto: str, base: int, ancho: int, maximo: int) -> tuple[list[str], int]:
    """Parte el título en renglones sin cortar nunca palabras del final: si no cabe en `maximo` renglones,
    baja el tamaño de letra hasta que quepa entero."""
    size = base
    while True:
        lines = _lineas(texto, size, ancho, 99)
        if len(lines) <= maximo or size <= 70:
            return lines, size
        size -= 8


def _lineas(texto: str, base: int, ancho: int, maximo: int) -> list[str]:
    lines, cur = [], ""
    for w in texto.split():
        test = f"{cur} {w}".strip()
        if G.text_sprite(test, base, C.WHITE, 8).width <= ancho or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    return (lines + [cur])[:maximo]


def _degradado(W: int, H: int, desde: float, hasta: float, alfa: int, vertical: bool = True) -> Image.Image:
    """Sombra que va de `alfa` (en `desde`) a nada (en `hasta`), como fracción del alto (o del ancho)."""
    largo = H if vertical else W
    tira = Image.new("L", (1, largo) if vertical else (largo, 1))
    for i in range(largo):
        u = (i / largo - desde) / (hasta - desde)
        tira.putpixel((0, i) if vertical else (i, 0), int(alfa * max(0.0, min(1.0, 1 - u)) ** 1.6))
    capa = Image.new("RGBA", (W, H), (*C.NAVY, 0))
    capa.putalpha(tira.resize((W, H)))
    return capa


def componer(arte: Image.Image, titulo: str, vertical: bool, numero: str | None = None) -> Image.Image:
    """Miniatura de cine: el arte 3D de fondo con color más vivo, sombra donde van las letras, el título en
    letras enormes con contorno (la última línea en amarillo) y la marca."""
    W, H = (1080, 1920) if vertical else (1920, 1080)
    im = arte.convert("RGB").resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.06).convert("RGBA")
    texto = " ".join(_SIN_EMOJI.sub("", titulo).split()).upper()
    if vertical:
        im.alpha_composite(_degradado(W, H, 0.0, 0.42, 225))
        im.alpha_composite(_degradado(W, H, 1.0, 0.86, 200))
        lines, size = _lineas_que_caben(texto, 150, 960, 3)
        y = 120
        for li, line in enumerate(lines):
            col = C.YELLOW if li == len(lines) - 1 and len(lines) > 1 else C.WHITE
            sp = G.text_sprite(line, G._fit_size(line, size, 960), col, 10)
            im.alpha_composite(sp, (int((W - sp.width) / 2), int(y)))
            y += sp.height - 14
        wm = G._wordmark()
        G.paste_center(im, wm.resize((wm.width * 2 // 3, wm.height * 2 // 3)), W / 2, H - 140)
    else:
        im.alpha_composite(_degradado(W, H, 0.0, 0.62, 235, vertical=False))
        wm = G._wordmark()
        wm = wm.resize((wm.width // 2, wm.height // 2))
        tope = H - wm.height - 50                      # las letras nunca pisan la marca
        top = G.text_sprite(f"TOP {numero}", 130, C.TURQUOISE, 12) if numero else None
        lines, size = _lineas_que_caben(texto, 160, 1050, 3)
        sprites = [G.text_sprite(line, G._fit_size(line, size, 1050),
                                 C.YELLOW if li == len(lines) - 1 and len(lines) > 1 else C.WHITE, 12)
                   for li, line in enumerate(lines)]
        alto = sum(sp.height - 16 for sp in sprites) + (top.height - 10 if top else 0)
        y = max(40, min(100, (tope - alto) / 2))
        for sp in sprites:
            im.alpha_composite(sp, (60, int(y)))
            y += sp.height - 16
        if top:
            im.alpha_composite(top, (60, int(y)))
        im.alpha_composite(wm, (80, H - wm.height - 30))
    return im.convert("RGB")


BAJA = 0.17                              # cuánto baja el cuadro del video para dejarle su lugar al título (partes del alto)


def nombre_arte(slug: str) -> str:
    """El arte de la miniatura de un Short en 3D, junto a su video en el release «videos-sports»."""
    return f"{slug}_portada.jpg"


def arte_del_video(mudo: Path, out: Path, segundo: float = 1.2) -> bool:
    """El arte de la miniatura de un Short en 3D es un cuadro de su primera escena, sin letras ni marca y un poco más abajo:
    el título va arriba y tapaba la cara. Así la miniatura enseña el mismo video que se abre."""
    import subprocess
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".cuadro.png")
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(segundo), "-i", str(mudo), "-frames:v", "1", str(tmp)], check=True)
        im = Image.open(tmp).convert("RGB")
        W, H = im.size
        baja = int(H * BAJA)
        lienzo = Image.new("RGB", (W, H))
        lienzo.paste(im.crop((0, 0, W, 8)).resize((W, baja + 2)), (0, 0))
        lienzo.paste(im, (0, baja))
        lienzo.save(out, format="JPEG", quality=95)
        tmp.unlink(missing_ok=True)
        return True
    except Exception as exc:  # noqa: BLE001 — la miniatura nunca detiene un video
        print(f"   (sin arte 3D de la miniatura: {str(exc)[:160]})", flush=True)
        return False


def _baja_arte(slug: str) -> bool:
    """Trae del release el arte que dejó la producción de un Short en 3D; si no está, la miniatura lleva el arte 2D."""
    import subprocess
    arte = G.ruta_arte_portada(C.OUT / "prep" / slug)
    arte.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["gh", "release", "download", "videos-sports", "-p", nombre_arte(slug), "-O", str(arte), "--clobber"],
                       cwd=str(C.ROOT), capture_output=True, text=True)
    if r.returncode or not arte.exists():
        arte.unlink(missing_ok=True)
        print(f"   (no está el arte 3D de {slug}, va el 2D: {r.stderr.strip()[:160]})")
        return False
    return True


def portada(titulo: str, deporte: str, out: Path, arte: Path | None = None) -> Path:
    W, H = 1080, 1920
    if arte and arte.exists():
        try:
            componer(Image.open(arte), titulo, True).save(out, quality=92)
            return out
        except Exception as exc:  # noqa: BLE001 — si algo falla, sale la de siempre
            print(f"   (miniatura 3D falló, va la 2D: {str(exc)[:160]})")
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


# YouTube responde 429 («demasiadas miniaturas recientes») si se suben muchas seguidas. Por eso se pone una a la
# vez y nunca antes de SPORTS_MINIATURA_PAUSA (10 min) desde la anterior; la hora de cada una queda en el
# historial (`miniatura_en`) para que la respeten todos los flujos. Lo que quede pendiente lo pone
# sports-miniaturas, que el Reloj de Enty lanza 35 y 20 minutos antes de cada publicación de Sports
# (salud/programa.py), siempre antes de que el video se publique.
PAUSA_S = int(os.getenv("SPORTS_MINIATURA_PAUSA", "600"))
PAUSA_LIMITE_S = int(os.getenv("SPORTS_MINIATURA_PAUSA_429", "3600"))   # tras un 429, una hora sin intentar
LIMITE = "limite"
BORRADO = "borrado"
# La miniatura se pone poco antes de que salga cada video (SM, 19 dic): una por video, espaciadas por el horario
# de publicación (~2 h), para que YouTube no limite. Ventana: desde 40 min antes de publicarse.
VENTANA_S = int(os.getenv("SPORTS_MINIATURA_ANTES", "2400"))


def _ahora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ya_toca(h: dict) -> bool:
    """True si el video sale en menos de VENTANA_S (o ya salió): es momento de ponerle la miniatura."""
    limite = (datetime.now(timezone.utc) + timedelta(seconds=VENTANA_S)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return (h.get("publicar_en") or "") <= limite


def falta_para_poner(hist: list[dict]) -> float:
    """Segundos que faltan para poder poner otra miniatura (0 si ya se puede)."""
    todos = list(hist)
    try:
        from .largo import load_history as cargar_historial_largos
        todos += cargar_historial_largos()
    except Exception:  # noqa: BLE001
        pass
    ahora = datetime.now(timezone.utc)

    def falta(campo: str, pausa: int) -> float:
        horas = [h[campo] for h in todos if h.get(campo)]
        if not horas:
            return 0.0
        ultima = datetime.strptime(max(horas), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        return max(0.0, pausa - (ahora - ultima).total_seconds())

    return max(falta("miniatura_en", PAUSA_S), falta("miniatura_429_en", PAUSA_LIMITE_S))


def poner(yt, video_id: str, titulo: str, deporte: str, slug: str | None = None):
    """Pone la miniatura. Devuelve True si quedó, LIMITE si YouTube pidió esperar (429) y False si falló."""
    from googleapiclient.http import MediaFileUpload

    arte = G.ruta_arte_portada(C.OUT / "prep" / slug) if slug else None
    thumb = portada(titulo, deporte, Path("/tmp") / f"portada_{video_id}.jpg", arte)
    try:
        yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
        print(f"   Miniatura puesta a {video_id}.")
        return True
    except Exception as exc:  # noqa: BLE001 — sin canal verificado YouTube no deja poner miniaturas
        texto = str(exc)
        print(f"   (No se pudo poner la miniatura a {video_id}: {texto[:200]})")
        if "404" in texto or "videoNotFound" in texto:
            print("   El video ya no está en YouTube: se deja de intentar.")
            return BORRADO
        if "429" in texto or "too many thumbnails" in texto.lower():
            print("   YouTube pidió esperar: queda pendiente para la siguiente corrida.")
            return LIMITE
        return False


def pendientes() -> None:
    from googleapiclient.discovery import build

    from .publicar import _creds

    path = C.HISTORY_FILE
    hist = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    pend = [h for h in hist if h.get("youtube_id") and not h.get("miniatura_puesta") and not h.get("ya_no_existe")]
    if not pend:
        print("Todos los Shorts ya tienen miniatura.")
        return
    luego = [h for h in pend if not ya_toca(h)]
    pend = [h for h in pend if ya_toca(h)]
    if not pend:
        sig = min(luego, key=lambda h: h.get("publicar_en") or "")
        print(f"{len(luego)} Shorts sin miniatura, ninguno sale en los próximos {VENTANA_S // 60} min; "
              f"la siguiente es {sig['slug']} (sale {sig.get('publicar_en')}).")
        return
    espera = falta_para_poner(hist)
    if espera > 0:
        print(f"{len(pend)} Shorts sin miniatura; la anterior se puso hace poco, la siguiente en {espera / 60:.0f} min.")
        return
    # una por corrida: primero las que todavía no se publican (la más próxima primero); las ya publicadas al final,
    # para que un video viejo atorado (429) nunca deje sin miniatura a uno que está por salir
    ahora = _ahora()
    por_salir = sorted((h for h in pend if (h.get("publicar_en") or "") > ahora), key=lambda h: h["publicar_en"])
    ya_salieron = sorted((h for h in pend if (h.get("publicar_en") or "") <= ahora),
                         key=lambda h: h.get("publicar_en") or "", reverse=True)
    pend = por_salir + ya_salieron
    h = pend[0]
    print(f"{len(pend)} Shorts sin miniatura; va la de {h['slug']} (sale {h.get('publicar_en')}).")
    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    fallos = 0
    slug = None
    if h.get("estilo") == "3d" and _baja_arte(h["slug"]):        # un cuadro de su propio video
        slug = h["slug"]
    elif C.ESTILO == "ilustrado":       # el mismo arte 2D que habría puesto la producción
        gp = next((q for q in C.GUIONES.glob("*.json")
                   if json.loads(q.read_text(encoding="utf-8")).get("slug") == h["slug"]), None)
        if gp:
            from . import ilustrado
            g = json.loads(gp.read_text(encoding="utf-8"))
            ilustrado.arte_portada(g, G.ruta_arte_portada(C.OUT / "prep" / h["slug"]))
            slug = h["slug"]
    r = poner(yt, h["youtube_id"], h.get("miniatura") or h.get("title_es", ""), h.get("deporte") or "futbol", slug)
    h["miniatura_en"] = _ahora()
    if r is True:
        h["miniatura_puesta"] = True
    elif r is BORRADO:
        h["ya_no_existe"] = True
    elif r is LIMITE:
        h["miniatura_429_en"] = _ahora()   # YouTube pidió esperar: la siguiente, en una hora
    else:
        fallos += 1
    path.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")
    if fallos:
        sys.exit(1)


def ya(slug: str) -> None:
    """Hace el arte 3D y pone (o reemplaza) la miniatura de un Short ya subido, por su slug."""
    from googleapiclient.discovery import build

    from .publicar import _creds

    path = C.HISTORY_FILE
    hist = json.loads(path.read_text(encoding="utf-8"))
    h = next(x for x in hist if x["slug"] == slug and x.get("youtube_id"))
    gp = next(p for p in (C.ROOT / "guiones-sports").glob("*.json")
              if json.loads(p.read_text(encoding="utf-8")).get("slug") == slug)
    g = json.loads(gp.read_text(encoding="utf-8"))
    dep = g.get("deporte") or "futbol"
    G.render_arte_portada(dep, False, G.ruta_arte_portada(C.OUT / "prep" / slug))
    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    if poner(yt, h["youtube_id"], g.get("miniatura") or g["title_es"], dep, slug) is not True:
        sys.exit(1)
    h["miniatura_puesta"] = True
    path.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.portada")
    ap.add_argument("--ya", help="slug de un Short ya subido: le pone ahora la miniatura 3D")
    ap.add_argument("--muestra", action="store_true")
    ap.add_argument("--arte", help="con --muestra: PNG del arte 3D")
    ap.add_argument("--guion", help="con --muestra: guion a usar")
    a = ap.parse_args()
    if a.ya:
        ya(a.ya)
    elif a.muestra:
        gp = Path(a.guion) if a.guion else sorted((C.ROOT / "guiones-sports").glob("*.json"))[0]
        g = json.loads(gp.read_text(encoding="utf-8"))
        print(portada(g["title_es"], g.get("deporte", "futbol"), Path("/tmp/portada_short.jpg"),
                      Path(a.arte) if a.arte else None))
    else:
        pendientes()


if __name__ == "__main__":
    main()
