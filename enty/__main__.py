"""Uso:
  python -m enty                 # un Short nuevo con todo real (requiere llaves)
  python -m enty --idea "..."    # con una idea concreta
  python -m enty --demo          # prueba local sin llaves: cuento fijo, imágenes y voz de relleno
  python -m enty --no-publish    # genera pero no sube
"""
import argparse
import json
from datetime import datetime

from . import config, images, publish, render, story as story_mod, voice


def main() -> None:
    ap = argparse.ArgumentParser(prog="enty")
    ap.add_argument("--idea", help="idea del cuento (opcional)")
    ap.add_argument("--cuento", help="ruta a un cuento.json ya escrito (versión gratis: lo escribe Claude)")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--voz-demo", action="store_true", help="tono de prueba en lugar de voz real")
    ap.add_argument("--no-publish", action="store_true")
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
    voices = voice.synthesize(st, work)

    print("4/5 Montando el video…")
    result = render.render(st, imgs, voices, work, final, st["slug"])
    notes = publish.notes_file(st, result, final / f"{st['slug']}_textos.txt")
    print(f"   {result['video']} ({result['seconds']} s)")

    if args.demo or args.no_publish:
        print("5/5 Sin publicar (modo prueba).")
    else:
        print(f"5/5 Entregando por {config.DELIVERY}…")
        if config.DELIVERY == "youtube":
            link = publish.upload_youtube(st, result["video"])
        else:
            link = publish.upload_drive(st, [result["video"], result["audio_en"], notes])
        print(f"   Listo para aprobar: {link}")
        story_mod.save_to_history(st)
        summary = config.OUT / "ultimo.txt"
        summary.write_text(f"{st['title_es']}\n{link}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
