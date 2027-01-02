"""Enty Sports: convierte un guion en Short.

  python -m sports --guion guiones-sports/001-x.json             # produce y sube (si hay token)
  python -m sports --guion ... --no-publish                       # solo produce
  python -m sports --guion ... --voz-demo --no-publish            # prueba rápida sin modelo de voz
"""
import argparse
import json
import os
import time
import shutil
from datetime import datetime

from enty.render import _mix_music, _narration_track, _run, cuida_pico
from enty.voice import duration

from . import config, graficos, guion as guion_mod, lab3d, laboratorio, musica, publicar, voz


def durations(g: dict, voices: dict) -> list[float]:
    durs = [max(duration(es), duration(en)) + config.SCENE_PAD_S for es, en in zip(voices["es"], voices["en"])]
    durs[0] += 0.3
    durs[-1] += 1.0
    if sum(durs) > config.MAX_SECONDS:
        raise ValueError(f"El Short dura {sum(durs):.1f} s; el máximo es {config.MAX_SECONDS} s. Acorta el guion.")
    return durs


def fin_marca(g: dict, durs: list[float]) -> float:
    """Hasta qué segundo se ve la marca de agua: todo el video. Solo el cierre del 3D de siempre la quita, porque ahí
    «ENTY SPORTS» sale en grande; en el 2D ilustrado no hay letrero y el cierre se quedaba sin marca (24 dic)."""
    cierre_3d = (g["scenes"][-1].get("visual") or {}).get("tipo") == "cierre" and config.ESTILO != "ilustrado"
    return sum(durs) - (durs[-1] if cierre_3d and not lab3d.ACTIVO else 0.0)


def produce(g: dict, work, final) -> dict:
    prep = config.OUT / "prep" / g["slug"] / "plan.json"
    if prep.exists():  # las voces ya se grabaron en el paso de preparación (Shorts en 3D)
        plan = json.loads(prep.read_text(encoding="utf-8"))
        voices = {k: [prep.parent / n for n in v] for k, v in plan["voces"].items()}
        print("1/4 Voces ya grabadas en la preparación.", flush=True)
    else:
        print("1/4 Grabando voces ES/EN…", flush=True)
        voices = voz.synthesize(g, work)
    durs = durations(g, voices)
    total = sum(durs)
    print(f"2/4 Animando {len(durs)} escenas ({total:.1f} s)…", flush=True)
    silent = work / "video_mudo.mp4"
    if lab3d.ACTIVO and config.ESTILO != "ilustrado" and not graficos.completo_en_3d(g, durs):
        print("   Este Short sale en 2D ilustrado: no está completo en 3D.", flush=True)
        config.ESTILO = "ilustrado"                # cada Short se produce en su propio proceso (sports/pendientes.py)
    if config.ESTILO == "ilustrado":   # 2D ilustrado: cada escena dibuja lo que dice la voz
        from . import ilustrado
        ilustrado.render_video(g, durs, silent)
        en_3d = [False] * len(durs)
        ilustrado.arte_portada(g, graficos.ruta_arte_portada(config.OUT / "prep" / g["slug"]))   # miniatura 2D
    else:
        cuadro = work / "cuadro_miniatura.png"
        en_3d = graficos.render_video(g, durs, silent, arte=cuadro)
        if lab3d.ACTIVO:              # la miniatura es un cuadro del propio video; sports-miniaturas lo toma del release
            from . import portada
            final.mkdir(parents=True, exist_ok=True)
            arte, aqui = final / portada.nombre_arte(g["slug"]), graficos.ruta_arte_portada(config.OUT / "prep" / g["slug"])
            if portada.arte_del_video(cuadro, arte):
                aqui.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(arte, aqui)
    print("3/4 Música, efectos y mezcla…", flush=True)
    music = musica.music(g["slug"], total + 1, work / "musica.wav")
    # los efectos de la acción 3D (patada, red, golpe, textos) caen en el cuadro exacto en que pasan
    accion = musica.eventos_3d(g["scenes"], durs, en_3d, g.get("deporte", "general"))
    sfx = musica.sfx_track(g, durs, work / "efectos.wav", extra=accion)
    from enty import config as enty_cfg
    enty_cfg.MUSIC_VOLUME = config.MUSIC_VOLUME_DUCK
    mixes = {}
    for lang in ("es", "en"):
        narr = work / f"narracion_{lang}.wav"
        _narration_track(voices[lang], durs, narr)
        mixes[lang] = work / f"mezcla_{lang}.wav"
        _mix_music(narr, total, mixes[lang], music, sfx, duck=True)   # la música baja sola cuando se habla
    final.mkdir(parents=True, exist_ok=True)
    video = final / f"{g['slug']}.mp4"
    # La marca va arriba a la izquierda: abajo a la derecha quedaba debajo de los botones de Shorts (me gusta,
    # comentar, compartir).
    fc = (f"[1:v]scale={config.MARCA_ANCHO}:-1,format=rgba,colorchannelmixer=aa=0.6[wm];"
          f"[0:v][wm]overlay={config.MARCA_X}:{config.MARCA_Y}:enable='lt(t,{fin_marca(g, durs):.3f})'[v]")
    _run(["-i", str(silent), "-i", str(config.WATERMARK_IMAGE), "-i", str(mixes["es"]), "-filter_complex", fc,
          "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
          "-r", str(config.FPS), "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(video)])
    cuida_pico(video, mixes["es"], total)
    audio_en = final / f"{g['slug']}_audio_en.mp3"
    _run(["-i", str(mixes["en"]), "-t", f"{total:.3f}", "-c:a", "libmp3lame", "-b:a", "256k", str(audio_en)])
    # Versión en inglés completa (video + voz EN), útil para Facebook/Instagram en inglés o para revisar
    video_en = final / f"{g['slug']}_en.mp4"
    if config.ESTILO == "ilustrado":   # los subtítulos van dibujados: la versión EN lleva los suyos
        from . import ilustrado
        silent_en = work / "video_mudo_en.mp4"
        ilustrado.render_video(g, durs, silent_en, idioma="en")
        _run(["-i", str(silent_en), "-i", str(config.WATERMARK_IMAGE), "-i", str(mixes["en"]), "-filter_complex", fc,
              "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
              "-r", str(config.FPS), "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart",
              str(video_en)])
    elif lab3d.ACTIVO:    # 3D de los Shorts: la palabra de la cifra también va en inglés
        silent_en = work / "video_mudo_en.mp4"
        graficos.render_video(g, durs, silent_en, idioma="en")
        _run(["-i", str(silent_en), "-i", str(config.WATERMARK_IMAGE), "-i", str(mixes["en"]), "-filter_complex", fc,
              "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
              "-r", str(config.FPS), "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart",
              str(video_en)])
    else:
        _run(["-i", str(video), "-i", str(mixes["en"]), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
              "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(video_en)])
    return {"video": video, "video_en": video_en, "audio_en": audio_en, "seconds": round(total, 1)}


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports")
    ap.add_argument("--guion", required=True)
    ap.add_argument("--voz-demo", action="store_true")
    ap.add_argument("--no-publish", action="store_true")
    ap.add_argument("--variante", help="produce con esa variante del laboratorio de arranque (para revisar en local)")
    args = ap.parse_args()
    if args.voz_demo:
        config.TTS_PROVIDER = "demo"
    g = guion_mod.load(args.guion)
    publica = not (args.no_publish or not os.getenv("SPORTS_GOOGLE_REFRESH_TOKEN"))
    # laboratorio de arranque: si las voces ya se grabaron manda lo que se decidió entonces; si no, el horario previsto
    previsto = publicar.next_slot({h.get("publicar_en") for h in guion_mod.load_history()}) if publica and config.AUTO_SCHEDULE else None
    g, marca = laboratorio.para_producir(g, previsto, args.variante)
    print(f"«{g['title_es']}» / «{g['title_en']}»", flush=True)
    if marca:
        print(f"   Laboratorio «{marca['prueba']}»: {marca['brazo']}", flush=True)
    run = config.OUT / f"{datetime.now():%Y%m%d-%H%M}-{g['slug']}"
    work, final = run / "trabajo", run / "final"
    work.mkdir(parents=True, exist_ok=True)
    res = produce(g, work, final)
    notes = publicar.notes_file(g, res, final / f"{g['slug']}_textos.txt")
    print(f"   {res['video']} ({res['seconds']} s)")
    if not publica:
        print("4/4 Sin publicar (modo prueba o falta SPORTS_GOOGLE_REFRESH_TOKEN).")
        return
    when = publicar.next_slot({h.get("publicar_en") for h in guion_mod.load_history()}) if config.AUTO_SCHEDULE else None
    print(f"4/4 Subiendo a YouTube{' programado ' + when + ' UTC' if when else ''}…", flush=True)
    link = publicar.upload_youtube(g, res["video"], when)
    vid = link.split("/video/")[1].split("/")[0]
    extra = {}
    try:
        from googleapiclient.discovery import build

        from . import portada
        espera = portada.falta_para_poner(guion_mod.load_history())
        if when and not portada.ya_toca({"publicar_en": when}):
            # SM (19 dic): la miniatura se pone poco antes de que salga, una por video; la pone sports-miniaturas
            espera = None
            print(f"   La miniatura se pondrá poco antes de publicarse ({when} UTC), con sports-miniaturas.")
        elif 0 < espera <= portada.PAUSA_S:   # una miniatura cada 10 min: se espera aquí (SM: «dale más tiempo»)
            print(f"   Esperando {espera / 60:.1f} min para poner la miniatura (una cada 10 min)…", flush=True)
            time.sleep(espera)
            espera = 0
        if espera is None:
            pass
        elif espera > 0:     # YouTube pidió esperar (429) hace menos de una hora: la pone sports-miniaturas
            print(f"   Miniatura en espera ({espera / 60:.0f} min por el límite de YouTube); la pone sports-miniaturas.")
        else:
            yt = build("youtube", "v3", credentials=publicar._creds(), cache_discovery=False)
            r = portada.poner(yt, vid, g.get("miniatura") or g["title_es"], g.get("deporte") or "futbol", g["slug"])
            extra["miniatura_en"] = portada._ahora()
            if r is True:
                extra["miniatura_puesta"] = True
            elif r is portada.LIMITE:
                extra["miniatura_429_en"] = extra["miniatura_en"]
    except Exception as exc:  # noqa: BLE001 — la miniatura nunca debe tumbar la subida
        print(f"   (sin miniatura: {str(exc)[:200]})")
    if marca:      # de aquí sale la tabla de cada noche (sports/laboratorio.py)
        extra["laboratorio"] = marca
    extra["estilo"] = "2d" if config.ESTILO == "ilustrado" else "3d"      # para comparar cómo les va (Shorts en 3D desde el 2 ene)
    guion_mod.save_to_history(g, youtube_id=vid, publicar_en=when, segundos=res["seconds"], **extra)
    print(f"   Listo para aprobar: {link}")
    shutil.copy(notes, config.OUT / "ultimo.txt")


if __name__ == "__main__":
    main()
