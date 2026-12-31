"""Video largo diario de Enty Sports (horizontal 1920x1080, 8 a 12 minutos).

Es un "top" de datos curiosos: una intro, de 6 a 12 datos (cada uno con sus escenas, como un Short) y un cierre.
Usa los mismos gráficos que los Shorts, acomodados en horizontal, con un contador "3/10" y barra de avance.
Voz en español en el video y la versión en inglés en mp3 para el doblaje de YouTube.

  python -m sports.largo siguiente                                   # qué guion de largos-sports/ toca
  python -m sports.largo validar [largos-sports/001-x.json]
  python -m sports.largo voces largos-sports/001-x.json --parte 0 --de 8   # una parte de las voces (en paralelo)
  python -m sports.largo montar largos-sports/001-x.json [--publicar] [--demo] [--limite N]
  python -m sports.largo muestra largos-sports/001-x.json            # hoja de cuadros para revisar el diseño
"""
import argparse
import json
import math
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw

from salud import limites

from . import config as C
from . import graficos as G
from . import musica
from .guion import check_scenes
from .pronunciacion import hablado

W, H, FPS = 1920, 1080, C.FPS
VW, VH = 2744, 1544               # lienzo virtual (los gráficos se dibujan a escala de Short y luego se reducen)
LARGOS = C.ROOT / "largos-sports"
HISTORY = C.DATA / "historial_largos.json"
HORA_LARGO = os.getenv("SPORTS_HORA_LARGO", "13:00")
PAD_S = 0.45
DATO_PAUSA_S = 0.5               # respiro extra al terminar cada dato
STINGER_S = 1.7                  # cortinilla "#3" con el balón antes de cada dato (en silencio, con efectos)
TRANS_S = G.TRANS_S              # duración de las transiciones entre escenas


def _horizontal() -> None:
    """Pone los gráficos en modo horizontal (lienzo virtual ancho)."""
    if G.W != VW:
        G.W, G.H, G.CY = VW, VH, 800
        G.background.cache_clear()


# ---------- guion ----------

def load(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def escenas(ep: dict) -> list[dict]:
    """Lista plana de escenas: intro, datos y cierre. Cada una sabe a qué dato pertenece."""
    # si todos los datos son del mismo deporte, la introducción y el cierre también: el largo de los Mundiales abría con
    # corredores en una pista de atletismo (revisión del 24 dic)
    todos = {d.get("deporte") for d in ep.get("datos", [])}
    comun = todos.pop() if len(todos) == 1 else "general"
    out = []
    for sc in ep.get("intro", []):
        out.append({**sc, "_dato": 0, "deporte": sc.get("deporte", comun)})
    for k, d in enumerate(ep.get("datos", []), 1):
        for j, sc in enumerate(d.get("scenes", [])):
            out.append({**sc, "_dato": k, "_inicio": j == 0, "deporte": sc.get("deporte", d.get("deporte", "general"))})
    for sc in ep.get("cierre", []):
        out.append({**sc, "_dato": 0, "deporte": sc.get("deporte", comun)})
    return out


def palabras(ep: dict) -> int:
    return sum(len(s.get("narration_es", "").split()) for s in escenas(ep))


def errores(ep: dict) -> list[str]:
    errs = []
    for k in ("slug", "title_es", "title_en", "description_es", "description_en", "datos"):
        if not ep.get(k):
            errs.append(f"falta «{k}»")
    for t in ("title_es", "title_en"):
        if len(ep.get(t, "")) > 90:
            errs.append(f"{t} pasa de 90 caracteres")
    datos = ep.get("datos", [])
    if not 6 <= len(datos) <= 12:
        errs.append(f"tiene {len(datos)} datos; deben ser de 6 a 12")
    if not ep.get("intro"):
        errs.append("falta la «intro» (1 a 3 escenas)")
    if not ep.get("cierre"):
        errs.append("falta el «cierre» (1 o 2 escenas)")
    errs += check_scenes(ep.get("intro", []), "intro")
    errs += check_scenes(ep.get("cierre", []), "cierre")
    for k, d in enumerate(datos, 1):
        for f in ("capitulo_es", "capitulo_en", "deporte", "scenes"):
            if not d.get(f):
                errs.append(f"dato {k}: falta «{f}»")
        if d.get("deporte") and d["deporte"] not in G.DEPORTES:
            errs.append(f"dato {k}: deporte «{d['deporte']}» no válido")
        if len([s for s in d.get("fuentes", []) if str(s).startswith("http")]) < 2:
            errs.append(f"dato {k}: necesita al menos 2 fuentes (URL)")
        if not 3 <= len(d.get("scenes", [])) <= 8:
            errs.append(f"dato {k}: tiene {len(d.get('scenes', []))} escenas; deben ser de 3 a 8")
        errs += check_scenes(d.get("scenes", []), f"dato {k}, escena")
    words = palabras(ep)
    if words < 1350:
        errs.append(f"solo tiene {words} palabras en español; para pasar de 8 minutos necesita 1,350 o más "
                    "(1,083 palabras dieron 6.9 min)")
    return errs


# ---------- voces ----------

def work_dir(ep: dict) -> Path:
    d = C.OUT / "largos" / ep["slug"]
    (d / "voces").mkdir(parents=True, exist_ok=True)
    return d


def voice_path(ep: dict, lang: str, i: int) -> Path:
    return work_dir(ep) / "voces" / f"{lang}_{i:03d}.wav"


def make_voices(ep: dict, parte: int = 0, de: int = 1, demo: bool = False) -> None:
    from enty.voice import duration

    scs = escenas(ep)
    for i, sc in enumerate(scs):  # voces que se "trabaron" (duran de más): se borran y se vuelven a grabar
        for lang in ("es", "en"):
            vp = voice_path(ep, lang, i)
            if i % de == parte and vp.exists() and duration(vp) > len(hablado(sc[f"narration_{lang}"], lang).split()) / 1.6 + 2.5:
                print(f"   escena {i + 1} ({lang}): la voz dura de más; la vuelvo a grabar", flush=True)
                vp.unlink()
    jobs = [{"text": hablado(sc[f"narration_{lang}"], lang), "lang": lang, "out": str(voice_path(ep, lang, i))}
            for i, sc in enumerate(scs) for lang in ("es", "en")
            if i % de == parte and not voice_path(ep, lang, i).exists()]
    print(f"Voces por grabar en esta parte: {len(jobs)}", flush=True)
    if not jobs:
        return
    if demo or C.TTS_PROVIDER == "demo":
        for j in jobs:
            secs = max(1.5, len(j["text"].split()) / 2.6)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                            f"sine=frequency=330:duration={secs:.2f}", "-af", "volume=0.05", j["out"]], check=True)
        return
    jf = work_dir(ep) / f"voces_{parte}.json"
    jf.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    env = {**os.environ, "ENTY_VOCES_DIR": str(C.VOICES_DIR),
           "ENTY_TTS_EXAGGERATION": C.TTS_EXAGGERATION, "ENTY_TTS_CFG": os.getenv("SPORTS_TTS_CFG", "0.4")}
    subprocess.run([C.CHATTERBOX_PYTHON, "-m", "enty.tts_chatterbox", str(jf)], cwd=C.ROOT, check=True, env=env)


# ---------- video ----------

def duraciones(ep: dict, scs: list[dict]) -> list[float]:
    from enty.voice import duration

    durs = []
    for i, sc in enumerate(scs):
        d = max(duration(voice_path(ep, "es", i)), duration(voice_path(ep, "en", i))) + PAD_S
        nxt = scs[i + 1] if i + 1 < len(scs) else None
        if nxt is not None and nxt.get("_inicio"):
            d += STINGER_S
        elif nxt is not None and nxt["_dato"] != sc["_dato"]:
            d += DATO_PAUSA_S
        durs.append(d)
    durs[0] += 0.3
    durs[-1] += 1.5
    return durs


def _badge(n: int, total: int) -> Image.Image:
    """Contador "3/10" de la esquina (neutral al idioma)."""
    a = G.text_sprite(str(n), 120, C.YELLOW, 6)
    b = G.text_sprite(f"/{total}", 70, C.WHITE, 4)
    w, h = a.width + b.width + 70, max(a.height, b.height) + 30
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, w - 1, h - 1), radius=30, fill=(*C.NAVY, 215), outline=C.TURQUOISE, width=6)
    img.alpha_composite(a, (30, (h - a.height) // 2))
    img.alpha_composite(b, (30 + a.width, h - b.height - 22))
    return img


def _overlay(frame: Image.Image, sc: dict, n_datos: int, t_abs: float, total: float, t: float,
             badge: bool = True) -> None:
    if sc["_dato"] and badge:
        G.paste_center(frame, _badge(sc["_dato"], n_datos), 170, 105, G.pop(t) if sc.get("_inicio") else 1.0)
    d = ImageDraw.Draw(frame)
    d.rectangle((0, H - 10, W, H), fill=(*C.NAVY, 255))
    d.rectangle((0, H - 10, int(W * t_abs / total), H), fill=C.TURQUOISE)


def _ease_back(x: float) -> float:
    """Entra pasándose un poquito y regresa (efecto rebote)."""
    x = min(max(x, 0.0), 1.0)
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


@lru_cache(maxsize=4)
def _rayos(color_a: tuple, color_b: tuple) -> Image.Image:
    """Rayos de fondo de la cortinilla, en grande para poder girarlos."""
    s = int(math.hypot(W, H)) + 40
    img = Image.new("RGB", (s, s), color_a)
    d = ImageDraw.Draw(img)
    c = s / 2
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 0.5) / 16
        d.polygon([(c, c), (c + s * math.cos(a0), c + s * math.sin(a0)), (c + s * math.cos(a1), c + s * math.sin(a1))],
                  fill=color_b)
    return img


def _stinger(k: int, total: int, deporte: str, t: float) -> Image.Image:
    """Cortinilla antes de cada dato: rayos girando, el objeto del deporte entra girando y el número rebota. Sin texto."""
    pal = [(C.NAVY, (18, 52, 96)), ((60, 20, 70), (98, 34, 104)), ((10, 60, 66), (16, 96, 100))][k % 3]
    rays = _rayos(*pal).rotate(t * 40 * (1 if k % 2 else -1), resample=Image.BILINEAR)
    s = rays.width
    frame = rays.crop(((s - W) // 2, (s - H) // 2, (s - W) // 2 + W, (s - H) // 2 + H)).convert("RGBA")
    ico = deporte if deporte in G.DEPORTES and deporte != "general" else "medalla"   # ping-pong salía con balón de fútbol (27 dic)
    ki = _ease_back(t / 0.45)
    G.paste_center(frame, G.icon(ico, 520), W / 2 - 330 + (1 - ki) * -900, H / 2, ki if ki > 0 else 0.01,
                   angle=(1 - min(t / 0.45, 1)) * 360 + t * 25)
    kn = _ease_back((t - 0.2) / 0.4)
    if t > 0.2:
        G.paste_center(frame, G.text_sprite(f"#{k}", 380, C.YELLOW, 14), W / 2 + 260, H / 2 - 20, max(kn, 0.01))
        G.paste_center(frame, G.text_sprite(f"/{total}", 120, C.WHITE, 6), W / 2 + 560, H / 2 + 150, max(kn, 0.01))
    # destello blanco al arrancar
    if t < 0.16:
        flash = Image.new("RGBA", (W, H), (255, 255, 255, int(255 * (1 - t / 0.16))))
        frame.alpha_composite(flash)
    return frame


def render_video(ep: dict, durs: list[float], out: Path, scs: list[dict]) -> list[bool]:
    """Arma el video mudo. Regresa, por escena, si salió en 3D (para sincronizar los efectos de sonido)."""
    _horizontal()
    en_3d = []
    n_datos = len(ep["datos"])
    total = sum(durs)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    prev_last, t0 = None, 0.0
    for idx, (sc, dur) in enumerate(zip(scs, durs)):
        v = dict(sc.get("visual", {}))
        dep = sc["deporte"]
        v["_deporte"] = dep
        bg = G.background(dep, idx)  # cada escena con otro fondo
        frames = int(round(dur * FPS))
        nxt = scs[idx + 1] if idx + 1 < len(scs) else None
        st_from = dur - STINGER_S if nxt is not None and nxt.get("_inicio") else None
        e3d = G.escena_3d(sc.get("visual", {}), dep, dur - (STINGER_S if st_from is not None else 0), idx,
                          work_dir(ep) / "3d" / f"{idx:03d}", (W, H), horizontal=True, solo_existente=True)
        tipo = 2 if sc.get("_inicio") else G.tipo_transicion(idx)
        en_3d.append(e3d is not None)
        last = None
        for f in range(frames):
            t = f / FPS
            chispas = True
            if st_from is not None and t >= st_from:
                canvas = _stinger(nxt["_dato"], n_datos, nxt["deporte"], t - st_from)
                badge = False
            else:
                chispas = e3d is None   # las chispas son del estilo 2D; sobre el 3D solo ensucian la imagen
                if e3d is not None:
                    canvas = e3d.frame(t)
                else:
                    off = int(G.DRIFT * (f / max(frames - 1, 1)))
                    if idx % 2:
                        off = G.DRIFT - off
                    canvas = bg.crop((off, 0, off + VW, VH)).convert("RGBA")
                    G.draw_scene(canvas, v, dep, t, dur, idx)
                    canvas = G.camara(canvas, t, dur, idx, (W, H))
                if prev_last is not None and t < TRANS_S:
                    canvas = G.transicion(prev_last, canvas, G.ease_out(t / TRANS_S), tipo)
                badge = True
            last = canvas
            out_f = canvas.copy()
            if chispas:
                G.particulas(out_f, t0 + t)
            _overlay(out_f, sc, n_datos, t0 + t, total, t, badge)
            proc.stdin.write(out_f.convert("RGB").tobytes())
        prev_last = last
        t0 += dur
        if idx % 10 == 0:
            print(f"   escena {idx + 1}/{len(scs)} ({t0 / 60:.1f} min)", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falló al armar el video largo")
    return en_3d


def tresd(ep: dict, parte: int, de: int) -> None:
    """Renderiza en 3D los pedazos que le tocan a esta máquina (pedazo % de == parte)."""
    scs = escenas(ep)
    durs = duraciones(ep, scs)
    lista = []
    for idx, (sc, dur) in enumerate(zip(scs, durs)):
        nxt = scs[idx + 1] if idx + 1 < len(scs) else None
        lista.append({"carpeta": str(work_dir(ep) / "3d" / f"{idx:03d}"), "visual": sc.get("visual", {}),
                      "deporte": sc["deporte"], "idx": idx, "horizontal": True,
                      "dur": dur - (STINGER_S if nxt is not None and nxt.get("_inicio") else 0)})
    mias = [u for k, u in enumerate(G.unidades_3d(lista)) if k % de == parte]
    print(f"Pedazos 3D para esta máquina: {len(mias)}", flush=True)
    for k, u in enumerate(mias, 1):
        ok = G.render_unidad(u)
        print(f"   {k}/{len(mias)} escena {u['idx'] + 1} cuadros {u['desde']}-{u['hasta']} {'✓' if ok else '✗'}", flush=True)
    if parte == de - 1:   # el arte 3D de la miniatura, en la última máquina
        ok = G.render_arte_portada(ep["datos"][0].get("deporte", "futbol"), True, G.ruta_arte_portada(work_dir(ep)))
        print(f"   miniatura 3D {'✓' if ok else '✗'}", flush=True)


def efectos_extra(scs: list[dict], durs: list[float]) -> list[tuple[str, float, float]]:
    """Sonidos de la cortinilla: redoble mientras entra el balón y golpe cuando rebota el número."""
    out, t0 = [], 0.0
    for i, d in enumerate(durs):
        nxt = scs[i + 1] if i + 1 < len(scs) else None
        if nxt is not None and nxt.get("_inicio"):
            st = t0 + d - STINGER_S
            out += [("whoosh", st - 0.05, 0.35), ("golpe", st + 0.22, 0.5), ("publico", st + 0.3, 0.18)]
        t0 += d
    return out


def _narration(voices: list[Path], durs: list[float], out: Path) -> None:
    """Junta las voces en una pista, en grupos de 25 para no abrir 100 archivos a la vez."""
    parts = []
    for g in range(0, len(voices), 25):
        chunk = out.with_name(f"{out.stem}_{g:03d}.wav")
        args, filt = [], []
        for k, (v, d) in enumerate(zip(voices[g:g + 25], durs[g:g + 25])):
            lead = 0.3 if g + k == 0 else 0.0
            args += ["-i", str(v)]
            filt.append(f"[{k}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={int(lead * 1000)}:all=1,"
                        f"apad,atrim=0:{d:.3f}[a{k}]")
        n = len(args) // 2
        filt.append("".join(f"[a{k}]" for k in range(n)) + f"concat=n={n}:v=0:a=1[out]")
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args, "-filter_complex", ";".join(filt),
                        "-map", "[out]", "-c:a", "pcm_s16le", str(chunk)], check=True)
        parts.append(chunk)
    lst = out.with_name(f"{out.stem}_lista.txt")
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(out)], check=True)


def miniatura(ep: dict, out: Path) -> Path:
    """Portada 1280x720. Con el arte 3D (protagonista de cerca, ver `escena3d.portada`): título enorme a la
    izquierda y «TOP n». Sin él: cancha, balón grande, número del top y el título en letras grandes."""
    arte = G.ruta_arte_portada(work_dir(ep))
    if arte.exists():
        try:
            from .portada import componer
            componer(Image.open(arte), ep.get("miniatura") or ep["title_es"], False, str(len(ep["datos"]))) \
                .resize((1280, 720), Image.LANCZOS).save(out, quality=92)
            return out
        except Exception as exc:  # noqa: BLE001 — si algo falla, sale la de siempre
            print(f"   (miniatura 3D falló, va la 2D: {str(exc)[:160]})")
    _horizontal()
    dep = ep["datos"][0].get("deporte", "futbol")
    im = G.background(dep).crop((0, 0, VW, VH)).convert("RGBA").resize((W, H), Image.BILINEAR)
    shade = Image.new("RGBA", (W, H), (*C.NAVY, 150))
    im.alpha_composite(shade)
    G.paste_center(im, G.icon(dep if dep in G.DEPORTES else "futbol", 520), 1480, 560, angle=-15)
    G.paste_center(im, G.text_sprite(str(len(ep["datos"])), 420, C.YELLOW, 14), 1480, 560)
    title = (ep.get("miniatura") or ep["title_es"]).upper()
    words, lines, cur = title.split(), [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if G.text_sprite(test, 130, C.WHITE, 8).width <= 1050 or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines = (lines + [cur])[:4]
    y = 140
    for li, line in enumerate(lines):
        s = G.text_sprite(line, G._fit_size(line, 130, 1050), [C.WHITE, C.YELLOW, C.TURQUOISE][li % 3], 8)
        im.alpha_composite(s, (70, int(y)))
        y += s.height + 10
    G.paste_center(im, G._wordmark().resize((G._wordmark().width // 2, G._wordmark().height // 2)), 330, H - 110)
    im.convert("RGB").resize((1280, 720), Image.LANCZOS).save(out, quality=92)
    return out


def montar(ep: dict, limit: int | None = None) -> dict:
    from enty import config as enty_cfg
    from enty.render import _mix_music, cuida_pico

    scs = escenas(ep)[:limit] if limit else escenas(ep)
    work = work_dir(ep)
    durs = duraciones(ep, scs)
    total = sum(durs)
    print(f"Animando {len(scs)} escenas ({total / 60:.1f} min)…", flush=True)
    silent = work / "video_mudo.mp4"
    en_3d = render_video(ep, durs, silent, scs)
    print("Música, efectos y mezcla…", flush=True)
    music = musica.music(ep["slug"], 64, work / "musica.wav")
    # efectos de la acción 3D en el cuadro exacto (la cortinilla del final de algunas escenas no es 3D)
    corte = [STINGER_S if i + 1 < len(scs) and scs[i + 1].get("_inicio") else 0.0 for i in range(len(scs))]
    accion = musica.eventos_3d(scs, durs, en_3d, vertical=False, recorte=corte)
    sfx = musica.sfx_track({"scenes": scs}, durs, work / "efectos.wav", extra=efectos_extra(scs, durs) + accion)
    old = enty_cfg.MUSIC_VOLUME
    enty_cfg.MUSIC_VOLUME = 0.15  # en el largo la música va más bajita; además baja sola cuando se habla
    mixes = {}
    try:
        for lang in ("es", "en"):
            narr = work / f"narracion_{lang}.wav"
            _narration([voice_path(ep, lang, i) for i in range(len(scs))], durs, narr)
            mixes[lang] = work / f"mezcla_{lang}.wav"
            _mix_music(narr, total, mixes[lang], music, sfx, duck=True)
    finally:
        enty_cfg.MUSIC_VOLUME = old
    final = C.OUT / "largos" / ep["slug"] / "final"
    final.mkdir(parents=True, exist_ok=True)
    video = final / f"{ep['slug']}.mp4"
    wm_w = int(W * 0.1)
    fc = f"[1:v]scale={wm_w}:-1,format=rgba,colorchannelmixer=aa=0.6[wm];[0:v][wm]overlay=W-w-30:30[v]"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(silent), "-i", str(C.WATERMARK_IMAGE),
                    "-i", str(mixes["es"]), "-filter_complex", fc, "-map", "[v]", "-map", "2:a", "-c:v", "libx264",
                    "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{total:.3f}", "-movflags", "+faststart", str(video)], check=True)
    cuida_pico(video, mixes["es"], total)
    audio_en = final / f"{ep['slug']}_audio_en.mp3"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(mixes["en"]), "-t", f"{total:.3f}",
                    "-c:a", "libmp3lame", "-b:a", "192k", str(audio_en)], check=True)
    thumb = miniatura(ep, final / f"{ep['slug']}_miniatura.jpg")
    return {"video": video, "audio_en": audio_en, "thumb": thumb, "seconds": round(total, 1), "durs": durs, "scenes": scs}


# ---------- publicar ----------

def load_history() -> list[dict]:
    return json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []


def save_history(hist: list[dict]) -> None:
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    HISTORY.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


def capitulos(ep: dict, res: dict, lang: str) -> str:
    out, t = [], 0.0
    intro = "Intro" if lang == "en" else "Inicio"
    out.append(f"0:00 {intro}")
    for sc, d in zip(res["scenes"], res["durs"]):
        if sc.get("_inicio"):
            dato = ep["datos"][sc["_dato"] - 1]
            s = int(t)
            out.append(f"{s // 60}:{s % 60:02d} {sc['_dato']}. {dato[f'capitulo_{lang}']}")
        t += d
    return "\n".join(out)


def textos(ep: dict, res: dict) -> dict:
    tags = " ".join(f"#{t}" for t in ep.get("hashtags", []))
    es = (f"{ep['description_es']}\n\nEn este video:\n{capitulos(ep, res, 'es')}\n\n"
          f"🏆 Enty Sports: datos e historias curiosas del deporte, en español e inglés. ¡Suscríbete!\n\n"
          f"#DatosCuriosos #Deportes {tags}\n\n{C.CREDITO_3D}").strip()
    en = (f"{ep['description_en']}\n\nIn this video:\n{capitulos(ep, res, 'en')}\n\n"
          f"🏆 Enty Sports: fun sports facts and stories, in English and Spanish. Subscribe!\n\n"
          f"#SportsFacts #DidYouKnow {tags}\n\n{C.CREDITO_3D}").strip()
    return {"title_es": ep["title_es"][:100], "title_en": ep["title_en"][:100], "description_es": es[:4900],
            "description_en": en[:4900]}


def next_slot(taken: set[str]) -> str:
    tz, utc = ZoneInfo(C.TIMEZONE), ZoneInfo("UTC")
    now = datetime.now(tz)
    hh, mm = map(int, HORA_LARGO.split(":"))
    day = now.date()
    # Un solo largo por día local, aunque cambie la hora (el 19 dic salieron dos: 12 PM y 1 PM).
    dias = set()
    for t in taken:
        try:
            dias.add(datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=utc).astimezone(tz).date())
        except (TypeError, ValueError):
            pass
    for _ in range(90):
        slot = datetime(day.year, day.month, day.day, hh, mm, tzinfo=tz)
        iso = slot.astimezone(utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if slot > now + timedelta(minutes=45) and iso not in taken and day not in dias:
            return iso
        day += timedelta(days=1)
    raise RuntimeError("No encontré día libre para el video largo")


def upload(ep: dict, res: dict, when: str | None) -> str:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    from .publicar import _creds

    t = textos(ep, res)
    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    body = {
        "snippet": {"title": t["title_es"], "description": t["description_es"],
                    "tags": (ep.get("tags") or []) + ["datos curiosos", "deportes", "sports facts", "Enty Sports"],
                    "categoryId": C.YOUTUBE_CATEGORY, "defaultLanguage": "es", "defaultAudioLanguage": "es"},
        "localizations": {"en": {"title": t["title_en"], "description": t["description_en"]}},
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "embeddable": True},
    }
    if when:
        body["status"]["publishAt"] = when
    req = yt.videos().insert(part="snippet,status,localizations", body=body,
                             media_body=MediaFileUpload(str(res["video"]), chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk(num_retries=8)  # reintenta solo si YouTube o la red fallan un momento
    vid = resp["id"]
    from .portada import ya_toca
    if when and not ya_toca({"publicar_en": when}):
        # SM (19 dic): la miniatura se pone poco antes de que salga; la pone sports-miniaturas desde el release
        print("   La miniatura se pondrá poco antes de publicarse, con sports-miniaturas.")
        return vid
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(res["thumb"]), mimetype="image/jpeg")).execute()
        res["miniatura_puesta"] = True
        res["miniatura_en"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        print("   Miniatura puesta.")
    except Exception as exc:  # noqa: BLE001 — sin canal verificado YouTube no deja poner miniaturas; elige una sola
        print(f"   (No se pudo poner la miniatura: {exc})")
    return vid


def poner_miniaturas() -> None:
    """Para cuando el canal se verifica después: pone la portada a los largos que se subieron sin ella."""
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    from .publicar import _creds

    hist = load_history()
    pend = [h for h in hist if h.get("youtube_id") and not h.get("miniatura_puesta") and not h.get("ya_no_existe")]
    if not pend:
        print("Todos los largos ya tienen miniatura.")
        return
    from .portada import falta_para_poner, ya_toca
    luego = [h for h in pend if not ya_toca(h)]
    pend = sorted((h for h in pend if ya_toca(h)), key=lambda h: h.get("publicar_en") or "", reverse=True)
    if not pend:
        sig = min(luego, key=lambda h: h.get("publicar_en") or "")
        print(f"{len(luego)} largos sin miniatura; la siguiente es {sig['slug']} (sale {sig.get('publicar_en')}).")
        return
    from .guion import load_history as historial_shorts
    espera = falta_para_poner(historial_shorts())
    if espera > 0:      # una miniatura cada 10 min entre Shorts y largos, para que YouTube no responda 429
        print(f"{len(pend)} largos sin miniatura; la siguiente en {espera / 60:.0f} min.")
        return
    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    guiones = {load(p).get("slug"): p for p in LARGOS.glob("*.json")}
    fallos = 0
    for h in pend[:1]:
        if h["slug"] not in guiones:
            print(f"   Sin guion para {h['slug']}; lo salto.")
            continue
        thumb = Path("/tmp") / f"{h['slug']}_miniatura.jpg"
        # la misma portada que se hizo al producir el largo (con su arte 3D), guardada en el release
        r = subprocess.run(["gh", "release", "download", "videos-sports", "-p", thumb.name, "-D", "/tmp", "--clobber"],
                           capture_output=True, text=True)
        if r.returncode != 0 or not thumb.exists():
            thumb = miniatura(load(guiones[h["slug"]]), thumb)
        try:
            yt.thumbnails().set(videoId=h["youtube_id"], media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
            h["miniatura_puesta"] = True
            h["miniatura_en"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            print(f"   Miniatura puesta a {h['youtube_id']} ({h['slug']}).")
        except Exception as exc:  # noqa: BLE001
            h["miniatura_en"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if "404" in str(exc) or "videoNotFound" in str(exc):
                h["ya_no_existe"] = True   # lo borraron de YouTube: no se vuelve a intentar
                print(f"   ({h['youtube_id']} ya no está en YouTube; se deja de intentar su miniatura)")
            elif "429" in str(exc) or "RateLimit" in str(exc):
                h["miniatura_429_en"] = h["miniatura_en"]   # YouTube pidió esperar: la siguiente, en una hora
                print(f"   (YouTube pidió esperar para {h['youtube_id']}; se reintenta en una hora)")
            else:
                fallos += 1
                print(f"   (No se pudo poner la miniatura a {h['youtube_id']}: {exc})")
    save_history(hist)
    if fallos:
        sys.exit(1)


def quitar(video_id: str) -> None:
    """Deja en privado y sin fecha un largo que se subió de más (no lo borra). Nunca toca el que está en el historial."""
    from googleapiclient.discovery import build

    from .publicar import _creds

    hist = load_history()
    if any(h.get("youtube_id") == video_id for h in hist):
        sys.exit(f"{video_id} es el que está en el historial; no lo quito.")
    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    # Solo con «private» YouTube conserva la fecha programada (publishAt). Pasarlo a «no listado» borra la fecha, y
    # luego se regresa a privado: queda privado y sin programar.
    for estado in ("unlisted", "private"):
        yt.videos().update(part="status", body={"id": video_id, "status": {
            "privacyStatus": estado, "selfDeclaredMadeForKids": False}}).execute()
    st = yt.videos().list(part="status,snippet", id=video_id).execute()["items"][0]
    print(f"{video_id} ({st['snippet']['title']}): {st['status']['privacyStatus']}, "
          f"programado: {st['status'].get('publishAt') or 'no'}")
    if st["status"].get("publishAt"):
        sys.exit("Sigue programado; revisa en YouTube Studio.")


def siguiente() -> Path | None:
    done = {h["slug"] for h in load_history()}
    for path in sorted(LARGOS.glob("*.json")):
        try:
            slug = load(path).get("slug")
        except ValueError:
            continue
        if slug and slug not in done:
            return path
    return None


def muestra(ep: dict, out: str) -> None:
    _horizontal()
    scs = escenas(ep)
    tiles = []
    for idx, sc in enumerate(scs[:24]):
        v = dict(sc.get("visual", {}))
        v["_deporte"] = sc["deporte"]
        canvas = G.background(sc["deporte"], idx).crop((0, 0, VW, VH)).convert("RGBA")
        G.draw_scene(canvas, v, sc["deporte"], 2.5, 3.0, idx)
        fr = canvas.resize((W, H), Image.BILINEAR)
        _overlay(fr, sc, len(ep["datos"]), idx, len(scs), 2.5)
        tiles.append(fr.convert("RGB").resize((480, 270)))
    sheet = Image.new("RGB", (480 * 4, 270 * math.ceil(len(tiles) / 4)), "white")
    for k, t in enumerate(tiles):
        sheet.paste(t, ((k % 4) * 480, (k // 4) * 270))
    sheet.save(out)
    print(out)


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.largo")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sg = sub.add_parser("siguiente"); sg.add_argument("--slug", help="este guion aunque ya se haya subido (para rehacerlo)")
    v = sub.add_parser("voces"); v.add_argument("guion"); v.add_argument("--parte", type=int, default=0)
    v.add_argument("--de", type=int, default=1); v.add_argument("--demo", action="store_true")
    m = sub.add_parser("montar"); m.add_argument("guion"); m.add_argument("--publicar", action="store_true")
    m.add_argument("--demo", action="store_true"); m.add_argument("--limite", type=int)
    m.add_argument("--rehacer", action="store_true", help="si ya estaba subido, sube la versión nueva y deja la vieja en privado")
    s = sub.add_parser("muestra"); s.add_argument("guion"); s.add_argument("--salida", default="/tmp/muestra_largo_sports.png")
    val = sub.add_parser("validar"); val.add_argument("guiones", nargs="*")
    td = sub.add_parser("tresd"); td.add_argument("guion"); td.add_argument("--parte", type=int, default=0)
    td.add_argument("--de", type=int, default=1)
    sub.add_parser("miniaturas", help="pone la miniatura a los largos ya subidos que aún no la tienen")
    q = sub.add_parser("quitar", help="deja en privado (sin programar) un largo duplicado, por su id de YouTube")
    q.add_argument("video_id")
    a = ap.parse_args()

    if a.cmd == "miniaturas":
        poner_miniaturas()
        return
    if a.cmd == "quitar":
        quitar(a.video_id)
        return

    if a.cmd == "siguiente":
        p = next((x for x in sorted(LARGOS.glob("*.json")) if load(x).get("slug") == a.slug), None) if a.slug else siguiente()
        rel = p.relative_to(C.ROOT) if p else ""
        slug = load(p)["slug"] if p else ""
        print(rel, slug)
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
                fh.write(f"guion={rel}\nslug={slug}\n")
        return
    if a.cmd == "validar":
        paths = [Path(g) for g in a.guiones] or sorted(LARGOS.glob("*.json"))
        bad = 0
        for pth in paths:
            ep = load(pth)
            errs = errores(ep)
            print(f"{'✓' if not errs else '✗'} {pth.name}: {palabras(ep)} palabras, {len(ep.get('datos', []))} datos")
            for e in errs:
                print("   -", e)
            bad += bool(errs)
        sys.exit(1 if bad else 0)

    ep = load(a.guion)
    if a.cmd == "tresd":
        tresd(ep, a.parte, a.de)
        return
    if a.cmd == "voces":
        make_voices(ep, a.parte, a.de, a.demo)
    elif a.cmd == "muestra":
        muestra(ep, a.salida)
    elif a.cmd == "montar":
        errs = errores(ep)
        if errs:
            print("Avisos del guion:\n  - " + "\n  - ".join(errs))
        if a.demo:
            make_voices(ep, demo=True)
        n = len(escenas(ep)[:a.limite] if a.limite else escenas(ep))
        missing = [i + 1 for i in range(n) for lang in ("es", "en") if not voice_path(ep, lang, i).exists()]
        if missing:
            sys.exit(f"Faltan voces de las escenas {sorted(set(missing))}")
        res = montar(ep, a.limite)
        mins = res["seconds"] / 60
        print(f"Video: {res['video']} ({mins:.1f} min)")
        if mins < 8:
            print("   ⚠ Dura menos de 8 minutos: YouTube no le pondrá anuncios a la mitad.")
        if a.publicar and os.getenv("SPORTS_GOOGLE_REFRESH_TOKEN"):
            hist = load_history()
            prev = next((h for h in hist if h["slug"] == ep["slug"]), None)
            if prev and a.rehacer:
                return reemplazar(ep, res, hist, prev)
            if prev:
                print("   Ya estaba subido; no lo vuelvo a subir (usa --rehacer para reemplazarlo).")
                return
            when = next_slot({h.get("publicar_en") for h in hist})
            with limites.vigilar("sports"):   # límite diario de subidas: se anota para no insistir
                vid = upload(ep, res, when)
            print(f"   YouTube: https://studio.youtube.com/video/{vid}/edit (programado {when} UTC)")
            hist.append({"date": date.today().isoformat(), "slug": ep["slug"], "title_es": ep["title_es"],
                         "youtube_id": vid, "publicar_en": when, "segundos": res["seconds"],
                         "description_es": ep["description_es"], "largo": True,
                         **({"miniatura_puesta": True, "miniatura_en": res["miniatura_en"]}
                            if res.get("miniatura_puesta") else {})})
            save_history(hist)


def reemplazar(ep: dict, res: dict, hist: list[dict], prev: dict) -> None:
    """Sube la versión corregida a la misma hora (si todavía no pasa) y deja la anterior en privado."""
    from datetime import timezone

    from googleapiclient.discovery import build

    from .publicar import _creds

    now = datetime.now(timezone.utc)
    soon = (now + timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    limite = (now + timedelta(minutes=45)).strftime("%Y-%m-%dT%H:%M:%SZ")
    when = prev["publicar_en"] if prev.get("publicar_en", "") > limite else soon
    with limites.vigilar("sports"):
        vid = upload(ep, res, when)
    old = prev.get("youtube_id")
    if old:
        yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
        yt.videos().update(part="status", body={"id": old, "status": {
            "privacyStatus": "private", "selfDeclaredMadeForKids": False}}).execute()
        prev.setdefault("youtube_viejos", []).append(old)
    prev.update({"youtube_id": vid, "publicar_en": when, "segundos": res["seconds"],
                 "miniatura_puesta": bool(res.get("miniatura_puesta"))})
    save_history(hist)
    print(f"   Reemplazado: nuevo https://studio.youtube.com/video/{vid}/edit ({when} UTC); el anterior ({old}) quedó privado")


if __name__ == "__main__":
    main()
