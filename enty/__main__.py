"""Uso:
  python -m enty                 # un Short nuevo con todo real (requiere llaves)
  python -m enty --idea "..."    # con una idea concreta
  python -m enty --demo          # prueba local sin llaves: cuento fijo, imágenes y voz de relleno
  python -m enty --no-publish    # genera pero no sube
"""
import argparse
import json
import os
from datetime import datetime

from . import config, images, publish, render, story as story_mod, voice


def main() -> None:
    ap = argparse.ArgumentParser(prog="enty")
    ap.add_argument("--idea", help="idea del cuento (opcional)")
    ap.add_argument("--cuento", help="ruta a un cuento.json ya escrito (versión gratis: lo escribe Claude)")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--voz-demo", action="store_true", help="tono de prueba en lugar de voz real")
    ap.add_argument("--no-publish", action="store_true")
    ap.add_argument("--slot", type=int, default=0, help="posición del video en el día (0 a 6) para su horario")
    args = ap.parse_args()

    if args.voz_demo:
        config.TTS_PROVIDER = "demo"
    if args.cuento:
        st = story_mod.load_story(args.cuento)
    elif args.demo:
        config.TTS_PROVIDER = "demo"
        st = story_mod.demo_story()
    else:
        print("1/5 Escribiendo el cuento…")
        st = story_mod.write_story(args.idea)
    print(f"   «{st['title_es']}» / «{st['title_en']}»")

    run_id = f"{datetime.now():%Y%m%d-%H%M}-{st['slug']}"
    work = config.OUT / run_id / "trabajo"
    final = config.OUT / run_id / "final"
    work.mkdir(parents=True, exist_ok=True)
    (work / "cuento.json").write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")

    animated = all("escenario" in sc for sc in st["scenes"])
    if animated:
        print("2/5 Escenas animadas (vectores)…")
        imgs = None
    else:
        print("2/5 Ilustrando escenas…")
        imgs = images.demo_scene_images(st, work) if args.demo else images.generate_scene_images(st, work)

    print("3/5 Grabando voces ES/EN…")
    voices = None
    if config.TRESD:                       # el 3D ya se midió con estas voces: no se graban otras
        from .tresd import trozos
        voices = trozos.voces_listas(st)
    voices = voices or voice.synthesize(st, work)

    print("4/5 Montando el video…")
    result = render.render(st, imgs, voices, work, final, st["slug"])
    notes = publish.notes_file(st, result, final / f"{st['slug']}_textos.txt")
    print(f"   {result['video']} ({result['seconds']} s)")
    estilo = result.get("estilo", "2d")
    if estilo == "3d":
        from .portada import portada_3d
        try:
            portada_3d(st, final / f"{st['slug']}_miniatura.jpg")
        except Exception as e:  # noqa: BLE001 — sin ella, enty/portada.py dibuja la miniatura en 2D
            print(f"   la miniatura en 3D no salió: {e}")

    if args.demo or args.no_publish:
        print("5/5 Sin publicar (modo prueba).")
    else:
        print(f"5/5 Entregando por {config.DELIVERY}…")
        when = None
        if config.AUTO_SCHEDULE:
            when = publish.next_slot({h.get("publicar_en") for h in story_mod.load_history()})
            print(f"   Horario: {when} (UTC) — YouTube, Facebook e Instagram")
        if not os.getenv("GOOGLE_REFRESH_TOKEN"):
            link = "(sin conexión con Google todavía: el video queda como artefacto de GitHub Actions)"
        elif config.DELIVERY == "youtube":
            link = publish.upload_youtube(st, result["video"], when)
            if when:
                link += f"  (programado: {when})"
        else:
            link = publish.upload_drive(st, [result["video"], result["audio_en"], notes])
        print(f"   Listo para aprobar: {link}")
        if os.getenv("GOOGLE_REFRESH_TOKEN"):
            vid = link.split("/video/")[1].split("/")[0] if "/video/" in link else None
            story_mod.save_to_history(st, youtube_id=vid, description_es=st.get("description_es", ""),
                                    publicar_en=when, segundos=result["seconds"], estilo=estilo)  # sin entrega real, se vuelve a intentar en la siguiente corrida
        summary = config.OUT / "ultimo.txt"
        summary.write_text(f"{st['title_es']}\n{link}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
