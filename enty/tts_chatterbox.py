"""Genera todas las frases con Chatterbox cargando el modelo una sola vez.

Uso interno: python -m enty.tts_chatterbox trabajos.json
trabajos.json = [{"text": ..., "lang": "es"|"en", "out": "ruta.wav"}, ...]
"""
import json
import os
import sys
from pathlib import Path

import perth

if perth.PerthImplicitWatermarker is None:  # el marcador de agua opcional no siempre instala bien
    perth.PerthImplicitWatermarker = perth.DummyWatermarker

import torchaudio as ta  # noqa: E402
from chatterbox.mtl_tts import ChatterboxMultilingualTTS  # noqa: E402

# Enty Sports usa sus propias voces de referencia y más energía (ver sports/voz.py).
VOICES = Path(os.getenv("ENTY_VOCES_DIR") or Path(__file__).resolve().parent.parent / "assets" / "voces")
EXAGGERATION = float(os.getenv("ENTY_TTS_EXAGGERATION", "0.65"))
CFG_WEIGHT = float(os.getenv("ENTY_TTS_CFG", "0.45"))


def max_seconds(text: str) -> float:
    """Lo más que puede durar una frase bien dicha. Si dura más, el modelo se "trabó" y balbuceó de más."""
    return len(text.split()) / 1.7 + 2.0


def main(jobs_file: str) -> None:
    import torch

    jobs = json.loads(Path(jobs_file).read_text(encoding="utf-8"))
    model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    for job in jobs:
        limit = max_seconds(job["text"])
        best = None
        for intento in range(4):
            torch.manual_seed(1234 + intento * 7919)
            ref = VOICES / f"{job['lang']}_ref.wav"
            wav = model.generate(job["text"], language_id=job["lang"],
                                 audio_prompt_path=str(ref) if ref.exists() else None,
                                 exaggeration=EXAGGERATION, cfg_weight=CFG_WEIGHT)
            secs = wav.shape[-1] / model.sr
            if best is None or secs < best[1]:
                best = (wav, secs)
            if secs <= limit:
                break
            print(f"   ⚠ {Path(job['out']).name}: duró {secs:.1f} s (máx {limit:.1f}); la vuelvo a grabar", flush=True)
        wav, secs = best
        if secs > limit:  # último recurso: cortar con un desvanecido suave
            n = int(limit * model.sr)
            fade = torch.linspace(1, 0, int(0.25 * model.sr))
            wav = wav[..., :n].clone()
            wav[..., -fade.shape[0]:] *= fade
            print(f"   ✂ {Path(job['out']).name}: recortada a {limit:.1f} s", flush=True)
        ta.save(job["out"], wav, model.sr)
        print("voz lista:", Path(job["out"]).name, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
