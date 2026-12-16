"""Paso 3: narración en español e inglés, un archivo por escena y por idioma."""
import subprocess
from pathlib import Path

import requests

from . import config


def synthesize(story: dict, out_dir: Path) -> dict[str, list[Path]]:
    if config.TTS_PROVIDER == "chatterbox":
        return _chatterbox(story, out_dir)
    result: dict[str, list[Path]] = {"es": [], "en": []}
    for lang in ("es", "en"):
        for i, scene in enumerate(story["scenes"], 1):
            text = scene[f"narration_{lang}"]
            path = out_dir / f"voz_{lang}_{i:02d}.mp3"
            if config.TTS_PROVIDER == "elevenlabs":
                _elevenlabs(text, lang, path)
            else:
                _demo_tone(text, path)
            result[lang].append(path)
    return result


def _chatterbox(story: dict, out_dir: Path) -> dict[str, list[Path]]:
    import json

    result: dict[str, list[Path]] = {"es": [], "en": []}
    jobs = []
    for lang in ("es", "en"):
        for i, scene in enumerate(story["scenes"], 1):
            path = out_dir / f"voz_{lang}_{i:02d}.wav"
            jobs.append({"text": scene[f"narration_{lang}"], "lang": lang, "out": str(path)})
            result[lang].append(path)
    jobs_file = out_dir / "voces.json"
    jobs_file.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    subprocess.run([config.CHATTERBOX_PYTHON, "-m", "enty.tts_chatterbox", str(jobs_file)],
                   cwd=config.ROOT, check=True)
    return result


def _elevenlabs(text: str, lang: str, path: Path) -> None:
    import os

    voice = config.VOICE_ES if lang == "es" else config.VOICE_EN
    if not voice:
        raise RuntimeError(f"Falta ENTY_VOICE_{lang.upper()} (id de voz de ElevenLabs).")
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
        params={"output_format": "mp3_44100_128"},
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]},
        json={
            "text": text,
            "model_id": config.ELEVEN_MODEL,
            "language_code": lang,
            "voice_settings": {"stability": 0.55, "similarity_boost": 0.8, "style": 0.35, "speed": 0.92},
        },
        timeout=120,
    )
    r.raise_for_status()
    path.write_bytes(r.content)


def _demo_tone(text: str, path: Path) -> None:
    """Sin llaves: un tono suave con la duración aproximada de la frase (≈2.6 palabras/s)."""
    secs = max(2.0, len(text.split()) / 2.6)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                    "-i", f"sine=frequency=440:duration={secs:.2f}", "-af", "volume=0.08",
                    str(path)], check=True)


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())
