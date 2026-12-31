"""Narración de Enty Sports: Chatterbox con las voces de referencia de assets/sports/voces y más energía."""
import json
import os
import subprocess
from pathlib import Path

from enty.voice import _demo_tone

from . import config
from .pronunciacion import hablado


def synthesize(guion: dict, out_dir: Path) -> dict[str, list[Path]]:
    result: dict[str, list[Path]] = {"es": [], "en": []}
    if config.TTS_PROVIDER == "demo":
        for lang in ("es", "en"):
            for i, sc in enumerate(guion["scenes"], 1):
                p = out_dir / f"voz_{lang}_{i:02d}.mp3"
                _demo_tone(sc[f"narration_{lang}"], p)
                result[lang].append(p)
        return result
    jobs = []
    for lang in ("es", "en"):
        for i, sc in enumerate(guion["scenes"], 1):
            p = out_dir / f"voz_{lang}_{i:02d}.wav"
            jobs.append({"text": hablado(sc[f"narration_{lang}"], lang), "lang": lang, "out": str(p)})
            result[lang].append(p)
    jobs_file = out_dir / "voces.json"
    jobs_file.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    env = {**os.environ, "ENTY_VOCES_DIR": str(config.VOICES_DIR),
           "ENTY_TTS_EXAGGERATION": config.TTS_EXAGGERATION, "ENTY_TTS_CFG": os.getenv("SPORTS_TTS_CFG", "0.4")}
    subprocess.run([config.CHATTERBOX_PYTHON, "-m", "enty.tts_chatterbox", str(jobs_file)],
                   cwd=config.ROOT, check=True, env=env)
    return result
