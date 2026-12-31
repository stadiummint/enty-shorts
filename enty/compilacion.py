"""Compilación diaria de cuentos (video largo horizontal, 10 a 12 minutos) hecha con los Shorts ya publicados.

Los videos largos suman horas de visualización (lo que pide YouTube para monetizar) y los niños los ven
completos y repetidos. No graba voces nuevas: reacomoda los Shorts en formato horizontal, con Enty a un
lado y el título del cuento al otro, y capítulos con el nombre de cada cuento.

python -m enty.compilacion            # arma la de hoy (y con --publicar la programa a las 18:00)
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from PIL import Image

from salud import limites, programa

from . import config
from .largo import H, W, _actor, _bg, _fit_text, _paste_center, _wrap, text_img

HORA = os.getenv("ENTY_HORA_COMPILACION", "18:00")
HIST = config.DATA / "historial_largos.json"
MIN_CUENTOS, MAX_CUENTOS = programa.MIN_CUENTOS_COMPILACION, 18
VID_H = 1000                       # alto del Short dentro del cuadro horizontal
VID_W = round(VID_H * 9 / 16 / 2) * 2
PANEL_L = (W - VID_W) // 2         # ancho de cada lado

TITULOS = [
    ("Cuentos infantiles para dormir 🌙 | {n} cuentos cortos con Enty y sus amigos", "noche", "¡Cuentos para dormir!"),
    ("{n} cuentos cortos para niños 🌱 | Cuentos infantiles con valores de Enty", "dia", "¡{n} cuentos de Enty!"),
    ("Cuentos para niños con valores 💛 | {n} historias cortas de Enty, Kiki y Lumi", "atardecer", "¡Cuentos con valores!"),
]


def _load(p: Path) -> list[dict]:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def candidatos() -> list[dict]:
    return programa.cuentos_para_compilar(_load(config.HISTORY_FILE))   # la misma regla que usa el chequeo de salud


def elegir(shorts: list[dict], k: int) -> list[dict]:
    """Cada día un grupo distinto: rota el punto de inicio y prefiere los más nuevos."""
    n = min(MAX_CUENTOS, len(shorts))
    start = (k * 7) % len(shorts)
    return [shorts[(start + i) % len(shorts)] for i in range(n)]


def _sin_emoji(t: str) -> str:
    return " ".join("".join(ch for ch in t if ord(ch) < 0x2000).split())


def _side(title: str, hora: str, idx: int, total: int) -> Image.Image:
    im = _bg("jardin" if hora != "noche" else "colina", hora).copy().convert("RGBA")
    # recuadro oscuro detrás del Short
    from PIL import ImageDraw
    d = ImageDraw.Draw(im, "RGBA")
    x0 = PANEL_L - 14
    d.rounded_rectangle((x0, 26, x0 + VID_W + 28, 26 + VID_H + 28), 36, fill=(31, 42, 68, 255))
    _actor(im, "enty", PANEL_L / 2, 0.4, 0, "feliz", "saludar", "derecha", 470)
    logo = _fit_text("Cuentos de Enty", PANEL_L - 60, 78, 7, "#FFD23F")
    _paste_center(im, logo, PANEL_L / 2, 120)
    cx = PANEL_L + VID_W + PANEL_L / 2
    lines = _wrap(_sin_emoji(title), PANEL_L - 70, 74)[:5]
    y = H / 2 - len(lines) * 80 / 2
    for ln in lines:
        t = _fit_text(ln, PANEL_L - 60, 74, 6, "#FFFFFF")
        _paste_center(im, t, cx, y + 40)
        y += 80
    num = text_img(f"{idx}/{total}", 60, "#FFD23F", 5)
    _paste_center(im, num, cx, H - 120)
    return im.convert("RGB")


def _duracion(p: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def armar(sel: list[dict], titulo_portada: str, hora: str, work: Path) -> dict:
    work.mkdir(parents=True, exist_ok=True)
    clips, caps, t = [], [], 0.0
    for i, e in enumerate(sel, 1):
        src = config.OUT / "redes" / f"{e['slug']}.mp4"
        if not src.exists():
            from .redes import download_video
            src = download_video(e["slug"], config.OUT / "redes")
        side = work / f"lado_{i:02d}.png"
        _side(e["title_es"], hora, i, len(sel)).save(side)
        clip = work / f"clip_{i:02d}.mp4"
        fc = (f"[1:v]scale={VID_W}:{VID_H},setsar=1[v];[0:v][v]overlay={PANEL_L}:40:shortest=1,format=yuv420p[o];"
              f"[1:a]aresample=44100,aformat=channel_layouts=stereo[a]")
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-loop", "1", "-framerate", "30",
                        "-i", str(side), "-i", str(src), "-filter_complex", fc, "-map", "[o]", "-map", "[a]",
                        "-shortest", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                        "-c:a", "aac", "-b:a", "192k", str(clip)], check=True)
        caps.append((t, e["title_es"]))
        t += _duracion(clip)
        clips.append(clip)
        print(f"   {i}/{len(sel)} {e['title_es']}", flush=True)
    lst = work / "lista.txt"
    lst.write_text("".join(f"file '{c.name}'\n" for c in clips))
    video = work / "compilacion.mp4"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", "-movflags", "+faststart", str(video)], check=True)
    from .render import cuida_pico
    cuida_pico(video, video, t)      # el audio ya viene mezclado en el propio video (30 dic: salió con un pico de -0.9 dBTP)
    thumb = miniatura(sel, titulo_portada, hora, work / "miniatura.jpg")
    return {"video": video, "thumb": thumb, "seconds": round(t, 1), "caps": caps}


def miniatura(sel: list[dict], texto: str, hora: str, out: Path) -> Path:
    im = _bg("colina" if hora == "noche" else "jardin", hora).copy().convert("RGBA")
    for j, (n, x) in enumerate([("lumi", 1180), ("nubi", 1450), ("kiki", 1700), ("tito", 900)]):
        _actor(im, n, x, 0.3, j + 1, "risa", "quieto", "izquierda", 360)
    _actor(im, "enty", 330, 0.4, 0, "risa", "quieto", "derecha", 760)
    y = 90
    for li, line in enumerate(_wrap(texto.upper(), 1200, 150)[:3]):
        t = _fit_text(line, 1200, 150, 12, ["#FFD23F", "#FFFFFF", "#FF8FC7"][li % 3])
        _paste_center(im, t, 1270, y + t.height / 2)
        y += t.height + 6
    im.convert("RGB").resize((1280, 720), Image.LANCZOS).save(out, quality=92)
    return out


def _slot(taken: set[str]) -> str:
    from zoneinfo import ZoneInfo

    tz = ZoneInfo(config.TIMEZONE)
    now = datetime.now(tz)
    hh, mm = map(int, HORA.split(":"))
    day = now.date()
    for _ in range(30):
        s = datetime(day.year, day.month, day.day, hh, mm, tzinfo=tz)
        iso = s.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if s > now + timedelta(minutes=45) and iso not in taken:
            return iso
        day += timedelta(days=1)
    raise RuntimeError("sin horario libre")


def subir(title: str, desc: str, res: dict, when: str) -> str:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    from .publish import _creds

    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    body = {"snippet": {"title": title[:100], "description": desc[:4900], "categoryId": "1",
                        "defaultLanguage": "es", "defaultAudioLanguage": "es",
                        "tags": ["cuentos infantiles", "cuentos para dormir", "cuentos cortos para niños",
                                 "cuentos con valores", "Enty", "cuentos animados", "historias para niños"]},
            "status": {"privacyStatus": "private", "publishAt": when, "selfDeclaredMadeForKids": True}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(res["video"]), chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk(num_retries=8)  # reintenta solo si YouTube o la red fallan un momento
    try:
        yt.thumbnails().set(videoId=resp["id"], media_body=MediaFileUpload(str(res["thumb"]), mimetype="image/jpeg")).execute()
        res["miniatura"] = {"miniatura_puesta": True, "miniatura_en": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    except Exception as exc:  # noqa: BLE001 — la reintenta enty/portada.py antes de que salga el video
        print(f"   (sin miniatura: {str(exc)[:120]})")
    return resp["id"]


def main() -> None:
    ap = argparse.ArgumentParser(prog="enty.compilacion")
    ap.add_argument("--publicar", action="store_true")
    a = ap.parse_args()
    hist = _load(HIST)
    hoy = date.today().isoformat()
    if limites.en_pausa("stories", fresco=True):
        print(limites.texto_pausa("stories"))
        return
    if any(h.get("compilacion") and h.get("date") == hoy for h in hist):
        print("La compilación de hoy ya está hecha.")
        return
    shorts = candidatos()
    if len(shorts) < MIN_CUENTOS:
        print(f"Todavía hay {len(shorts)} Shorts publicados; la compilación empieza cuando haya {MIN_CUENTOS}.")
        return
    k = sum(1 for h in hist if h.get("compilacion"))
    sel = elegir(shorts, k)
    tpl, hora, portada = TITULOS[k % len(TITULOS)]
    title = tpl.format(n=len(sel))
    slug = f"compilacion-{hoy}"
    print(f"Compilación {k + 1}: {title}")
    res = armar(sel, portada.format(n=len(sel)), hora, config.OUT / "compilacion" / slug)
    final = config.OUT / "compilacion" / "final"
    final.mkdir(parents=True, exist_ok=True)
    video = final / f"{slug}.mp4"
    res["video"].replace(video)
    res["video"] = video
    res["thumb"] = res["thumb"].replace(final / f"{slug}_miniatura.jpg")   # al release, para enty/portada.py
    print(f"Video: {video} ({res['seconds'] / 60:.1f} min)")
    caps = "\n".join(f"{int(s) // 60}:{int(s) % 60:02d} {t}" for s, t in res["caps"])
    desc = (f"{len(sel)} cuentos cortos y originales de Enty y sus amigos, uno tras otro, para ver en familia o "
            f"antes de dormir. Cada cuento deja un valor: compartir, ser paciente, pedir ayuda y cuidar a los demás.\n\n"
            f"Cuentos:\n{caps}\n\n🌱 Enty · Cuentos y Stories: cuentos y videos educativos originales para niños de 2 a 7 años. "
            "¡Suscríbete para un cuento nuevo cada día!\n\n#CuentosInfantiles #CuentosParaDormir #CuentosParaNiños #Enty")
    if a.publicar and os.getenv("GOOGLE_REFRESH_TOKEN"):
        when = _slot({h.get("publicar_en") for h in hist})
        with limites.vigilar("stories"):   # límite diario de subidas: se anota para no insistir
            vid = subir(title, desc, res, when)
        print(f"   YouTube: https://studio.youtube.com/video/{vid}/edit (programado {when})")
        hist.append({"date": hoy, "slug": slug, "title_es": title, "youtube_id": vid, "publicar_en": when,
                     "segundos": res["seconds"], "description_es": desc.split("\n\n")[0], "compilacion": True,
                     **res.get("miniatura", {})})
        HIST.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
