"""Genera todas las frases con Chatterbox cargando el modelo una sola vez.

Uso interno: python -m enty.tts_chatterbox trabajos.json
trabajos.json = [{"text": ..., "lang": "es"|"en", "out": "ruta.wav"}, ...]
"""
import json
import sys
from pathlib import Path

import perth

if perth.PerthImplicitWatermarker is None:  # el marcador de agua opcional no siempre instala bien
    perth.PerthImplicitWatermarker = perth.DummyWatermarker

import torchaudio as ta  # noqa: E402
from chatterbox.mtl_tts import ChatterboxMultilingualTTS  # noqa: E402

VOICES = Path(__file__).resolve().parent.parent / "assets" / "voces"


def main(jobs_file: str) -> None:
    jobs = json.loads(Path(jobs_file).read_text(encoding="utf-8"))
    model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    for job in jobs:
        wav = model.generate(job["text"], language_id=job["lang"],
                             audio_prompt_path=str(VOICES / f"{job['lang']}_ref.wav"),
                             exaggeration=0.65, cfg_weight=0.45)
        ta.save(job["out"], wav, model.sr)
        print("voz lista:", Path(job["out"]).name, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
