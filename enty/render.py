"""Paso 4: video vertical 1080x1920 con movimiento suave, voz ES dentro del MP4 y pista EN aparte."""
import random
import re
import subprocess
from pathlib import Path

from . import config
from .voice import duration

# Marca de agua de los Shorts: arriba a la izquierda, en el cielo. Abajo a la derecha quedaba a la altura de los
# pies y tapaba a Tito casi en cada cuento (revisión del 18 dic), además de quedar bajo los botones de YouTube.
MARCA_ANCHO = 0.16      # fracción del ancho del video
MARCA_X, MARCA_Y = 40, 170


def _run(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True)


PICO_MAX = -1.0      # dBTP que puede tener el audio ya comprimido; la mezcla sale a -2.5


def pico(archivo: Path) -> float:
    """El pico real (dBTP) del audio de un archivo terminado."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(archivo), "-map", "0:a:0", "-af",
                        "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True)
    vistos = re.findall(r"Peak:\s*(-?[\d.]+|-inf) dBFS", r.stderr)
    if not vistos:
        raise ValueError("no se pudo medir el pico")
    return float(vistos[-1])


def cuida_pico(video: Path, mezcla: Path, total: float) -> float | None:
    """Al comprimir a AAC un golpe corto puede pasarse aunque la mezcla vaya limitada: un largo salió con un pico de +3.2 dBTP
    (28 dic). Si pasa, se comprime otra vez solo el audio, con un tope más bajo; la imagen no se toca. Nunca detiene el
    video: si algo falla, se queda como estaba. Devuelve el pico final."""
    try:
        antes = mejor = pico(video)
        for tope in (-4, -6, -8):
            if mejor <= PICO_MAX:
                break
            nuevo = video.with_name(video.stem + "_pico.mp4")
            _run(["-i", str(video), "-i", str(mezcla), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af",
                  f"aresample=192000,alimiter=limit={10 ** (tope / 20):.4f}:attack=2:release=60:level=disabled,aresample=44100",
                  "-c:a", "aac", "-b:a", "256k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(nuevo)])
            p = pico(nuevo)
            if p < mejor:
                nuevo.replace(video)
                mejor = p
            else:
                nuevo.unlink()
        if antes > PICO_MAX:
            print(f"   pico de volumen: de {antes:+.1f} a {mejor:+.1f} dBTP", flush=True)
        return mejor
    except Exception as e:      # noqa: BLE001 — el control nunca detiene una publicación
        print(f"   no se revisó el pico de volumen: {str(e)[:120]}", flush=True)
        return None


def scene_durations(voices: dict[str, list[Path]]) -> list[float]:
    durs = [max(duration(es), duration(en)) + config.SCENE_PAD_S
            for es, en in zip(voices["es"], voices["en"])]
    durs[0] += 0.3   # pequeño respiro al inicio
    durs[-1] += 0.8  # y al final
    total = sum(durs)
    if total > config.MAX_SECONDS:
        raise ValueError(f"El cuento dura {total:.1f} s; el máximo es {config.MAX_SECONDS} s. Pide un guion más corto.")
    return durs


def _scene_clip(img: Path, secs: float, idx: int, out: Path) -> None:
    frames = int(round(secs * config.FPS))
    step = 0.10 / max(frames, 1)
    if idx % 2 == 0:  # acercar
        z = f"min(1.0+{step}*on,1.10)"
    else:             # alejar
        z = f"max(1.10-{step}*on,1.0)"
    # Pequeño desplazamiento lateral alternado para que no se sienta estático.
    drift = (-1 if idx % 4 in (1, 2) else 1) * 0.04
    x = f"(iw-iw/zoom)/2+{drift}*iw*on/{frames}"
    y = "(ih-ih/zoom)/2"
    vf = (f"scale={config.WIDTH * 2}:{config.HEIGHT * 2},"
          f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={config.WIDTH}x{config.HEIGHT}:fps={config.FPS},"
          f"format=yuv420p")
    _run(["-loop", "1", "-i", str(img), "-vf", vf, "-frames:v", str(frames),
          "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-an", str(out)])


def _narration_track(parts: list[Path], durs: list[float], out: Path) -> None:
    """Cada frase empieza al inicio de su escena y se rellena con silencio hasta su duración."""
    args, filters = [], []
    for i, (p, d) in enumerate(zip(parts, durs)):
        args += ["-i", str(p)]
        lead = 0.3 if i == 0 else 0.0
        filters.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,"
                       f"adelay={int(lead * 1000)}:all=1,apad,atrim=0:{d:.3f}[a{i}]")
    concat = "".join(f"[a{i}]" for i in range(len(parts)))
    filters.append(f"{concat}concat=n={len(parts)}:v=0:a=1[out]")
    _run([*args, "-filter_complex", ";".join(filters), "-map", "[out]", "-c:a", "pcm_s16le", str(out)])


def _umbral_voz(narration: Path) -> float:
    """Nivel a partir del cual se considera que "se está hablando" (un poco por debajo del volumen medio de la
    narración), para que la música baje igual con una voz grabada fuerte que con una suave."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(narration), "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    for linea in r.stderr.splitlines():
        if "mean_volume:" in linea:
            try:
                db = float(linea.split("mean_volume:")[1].split("dB")[0])
                return max(0.003, min(0.12, 10 ** ((db - 8) / 20)))
            except ValueError:
                break
    return 0.02


def _mix_music(narration: Path, total: float, out: Path, music: Path | None, sfx: Path | None = None,
               duck: bool = False) -> None:
    """Mezcla voz + música + efectos. Con `duck` la música baja sola mientras se habla y sube en las pausas
    (compresor suave gobernado por la voz), para que la narración siempre se entienda."""
    inputs = ["-i", str(narration)]
    chains, labels = [], ["[0:a]"]
    duck = duck and music is not None
    if duck:
        chains.append("[0:a]asplit=2[voz][llave]")
        labels = ["[voz]"]
        umbral = _umbral_voz(narration)
    if music is not None:
        fade_start = max(total - 1.5, 0)
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        chains.append(f"[1:a]aresample=44100,aformat=channel_layouts=stereo,volume={config.MUSIC_VOLUME},"
                      f"atrim=0:{total:.3f},afade=t=in:d=0.8,afade=t=out:st={fade_start:.3f}:d=1.5[m]")
        if duck:
            chains.append(f"[m][llave]sidechaincompress=threshold={umbral:.4f}:ratio=1.7:attack=40:release=600[md]")
            labels.append("[md]")
        else:
            labels.append("[m]")
    if sfx is not None:
        inputs += ["-i", str(sfx)]
        chains.append(f"[{2 if music is not None else 1}:a]aresample=44100,aformat=channel_layouts=stereo[s]")
        labels.append("[s]")
    # TP -2.5: al comprimir a AAC el pico sube hasta 1.6 dB (el 22 dic un Short salió en +0.1 dBTP y podía tronar)
    chains.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,"
                  f"loudnorm=I=-14:TP=-2.5:LRA=11[out]")
    _run([*inputs, "-filter_complex", ";".join(chains), "-map", "[out]", "-ar", "44100", str(out)])


def pick_music() -> Path | None:
    tracks = sorted(p for p in config.MUSIC_DIR.glob("*") if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".ogg"})
    return random.choice(tracks) if tracks else None


def render(story: dict, images: list[Path] | None, voices: dict[str, list[Path]], work: Path,
           final_dir: Path, slug: str) -> dict:
    durs = scene_durations(voices)
    total = sum(durs)
    silent = work / "video_mudo.mp4"
    if images is None:
        from .animate import FADE_S, mouth_track, render_scenes
        if config.TRESD and _en_3d(slug, durs, silent, FADE_S):
            return {**_finish(silent, voices, durs, total, work, final_dir, slug, story), "estilo": "3d"}
        if config.ESTUDIO:
            from .estudio import boca as mouth_track
        mouths = [mouth_track(v, 0.3 if i == 0 else 0.0, int(round(d * config.FPS)), config.FPS)
                  if sc.get("habla") else []
                  for i, (sc, v, d) in enumerate(zip(story["scenes"], voices["es"], durs))]
        render_scenes(story, durs, silent, mouths)
    else:
        _ken_burns(images, durs, work, silent)
    return _finish(silent, voices, durs, total, work, final_dir, slug, story)


def _en_3d(slug: str, durs: list[float], silent: Path, fundido: float) -> bool:
    """Arma la imagen con los pedazos 3D ya renderizados. Si falta uno o algo sale mal, el video sale en 2D."""
    try:
        from .tresd import trozos
        falta = trozos.listo(slug, durs)
        if not falta:
            trozos.montar(slug, silent, fundido)
            print("   imagen en 3D", flush=True)
            return True
    except Exception as e:  # noqa: BLE001
        falta = f"{type(e).__name__}: {e}"
    if config.TRESD_OBLIGADO:
        raise RuntimeError(f"La prueba en 3D no se arma: {falta}")
    print(f"   sin 3D ({falta}); este video sale en 2D", flush=True)
    return False


def _ken_burns(images: list[Path], durs: list[float], work: Path, silent: Path) -> None:
    clips = []
    for i, (img, d) in enumerate(zip(images, durs)):
        clip = work / f"clip_{i + 1:02d}.mp4"
        _scene_clip(img, d, i, clip)
        clips.append(clip)
    listfile = work / "clips.txt"
    listfile.write_text("".join(f"file '{c.name}'\n" for c in clips))
    _run(["-f", "concat", "-safe", "0", "-i", str(listfile), "-c", "copy", str(silent)])


def _finish(silent: Path, voices: dict[str, list[Path]], durs: list[float], total: float, work: Path,
            final_dir: Path, slug: str, story: dict | None = None) -> dict:
    from . import audio_gen

    music = pick_music()
    if music is None:  # sin pistas propias: melodía original generada para este video
        calm = bool(story) and story["scenes"][-1].get("escenario", {}).get("hora") == "noche"
        music = audio_gen.music(slug, total + 1, work / "musica.wav", calm=calm)
    sfx = audio_gen.sfx_track(story, durs, work / "efectos.wav") if story else None
    mixes = {}
    for lang in ("es", "en"):
        narr = work / f"narracion_{lang}.wav"
        _narration_track(voices[lang], durs, narr)
        mix = work / f"mezcla_{lang}.wav"
        if config.CINE:   # la música acompaña más en las pausas y se hace a un lado cuando se narra
            normal, config.MUSIC_VOLUME = config.MUSIC_VOLUME, config.MUSIC_VOLUME_CINE
            try:
                _mix_music(narr, total, mix, music, sfx, duck=True)
            finally:
                config.MUSIC_VOLUME = normal
        else:
            _mix_music(narr, total, mix, music, sfx)
        mixes[lang] = mix

    final_dir.mkdir(parents=True, exist_ok=True)
    video = final_dir / f"{slug}.mp4"
    wm_w = int(config.WIDTH * MARCA_ANCHO)
    fc = (f"[1:v]scale={wm_w}:-1,format=rgba,colorchannelmixer=aa=0.55[wm];"
          f"[0:v][wm]overlay={MARCA_X}:{MARCA_Y}[v]")
    _run(["-i", str(silent), "-i", str(config.WATERMARK_IMAGE), "-i", str(mixes["es"]),
          "-filter_complex", fc, "-map", "[v]", "-map", "2:a",
          "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(config.FPS),
          "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(video)])
    cuida_pico(video, mixes["es"], total)

    # Pista en inglés para "Studio → Idiomas → Doblaje". Mismo largo que el video.
    audio_en = final_dir / f"{slug}_audio_en.mp3"
    _run(["-i", str(mixes["en"]), "-t", f"{total:.3f}", "-c:a", "libmp3lame", "-b:a", "256k", str(audio_en)])

    return {"video": video, "audio_en": audio_en, "seconds": round(total, 1),
            "music": music.name if music else None}
