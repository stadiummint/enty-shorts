"""Genera todas las frases con Chatterbox cargando el modelo una sola vez.

Uso interno: python -m enty.tts_chatterbox trabajos.json
trabajos.json = [{"text": ..., "lang": "es"|"en", "out": "ruta.wav"}, ...]
"""
import json
import os
import re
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


# Pausa que se deja después de cada oración, como la haría un narrador. El modelo suele ignorar el punto
# ("mil novecientos setenta. Millones" salía como "1970 millones"), así que cada oración se graba aparte.
PAUSA = {".": 0.38, "?": 0.45, "!": 0.40, ":": 0.30, ";": 0.30, "…": 0.45}


def oraciones(texto: str) -> list[tuple[str, float]]:
    """Parte el texto en oraciones; regresa (oración, pausa después). No parte números como 42,195 ni 3.5."""
    partes = re.split(r"(?<=[.?!…;:])\s+(?=[¿¡A-ZÁÉÍÓÚÑ\"'(0-9])", texto.strip())
    out = []
    for p in partes:
        p = p.strip()
        if p:
            out.append((p, PAUSA.get(p[-1], 0.3)))
    # Una oración muy corta (≤ 2 palabras) va pegada a la siguiente para que no suene suelta.
    junto: list[tuple[str, float]] = []
    for p, pausa in out:
        if junto and len(junto[-1][0].split()) <= 2:
            junto[-1] = (junto[-1][0] + " " + p, pausa)
        else:
            junto.append((p, pausa))
    return junto or [(texto, 0.0)]


def _recortar(wav, sr: int, umbral: float = 0.012, margen: float = 0.04):
    """Quita el silencio del principio y del final de una oración (deja 40 ms de aire)."""
    import torch

    env = wav.abs().flatten()
    vent = max(1, int(0.01 * sr))
    if env.numel() < vent * 3:
        return wav
    env = torch.nn.functional.avg_pool1d(env[None, None], vent, vent).flatten()
    sobre = (env > umbral).nonzero().flatten()
    if sobre.numel() == 0:
        return wav
    a = max(0, int(sobre[0]) * vent - int(margen * sr))
    b = min(wav.shape[-1], (int(sobre[-1]) + 1) * vent + int(margen * sr * 2))
    return wav[..., a:b]


def _grabar(model, texto: str, lang: str, nombre: str):
    import torch

    limit = max_seconds(texto)
    best = None
    for intento in range(4):
        torch.manual_seed(1234 + intento * 7919)
        ref = VOICES / f"{lang}_ref.wav"
        wav = model.generate(texto, language_id=lang, audio_prompt_path=str(ref) if ref.exists() else None,
                             exaggeration=EXAGGERATION, cfg_weight=CFG_WEIGHT)
        secs = wav.shape[-1] / model.sr
        if best is None or secs < best[1]:
            best = (wav, secs)
        if secs <= limit:
            break
        print(f"   ⚠ {nombre}: duró {secs:.1f} s (máx {limit:.1f}); la vuelvo a grabar", flush=True)
    wav, secs = best
    if secs > limit:  # último recurso: cortar con un desvanecido suave
        n = int(limit * model.sr)
        fade = torch.linspace(1, 0, int(0.25 * model.sr))
        wav = wav[..., :n].clone()
        wav[..., -fade.shape[0]:] *= fade
        print(f"   ✂ {nombre}: recortada a {limit:.1f} s", flush=True)
    return wav


def main(jobs_file: str) -> None:
    import torch

    jobs = json.loads(Path(jobs_file).read_text(encoding="utf-8"))
    model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    for job in jobs:
        nombre = Path(job["out"]).name
        partes = oraciones(job["text"]) if os.getenv("ENTY_TTS_ORACIONES", "1") == "1" else [(job["text"], 0.0)]
        if len(partes) == 1:
            wav = _grabar(model, job["text"], job["lang"], nombre)
        else:
            trozos = []
            for k, (texto, pausa) in enumerate(partes):
                w = _recortar(_grabar(model, texto, job["lang"], nombre), model.sr)
                trozos.append(w)
                if k < len(partes) - 1:
                    trozos.append(torch.zeros(*w.shape[:-1], int(pausa * model.sr), dtype=w.dtype))
            wav = torch.cat(trozos, dim=-1)
        ta.save(job["out"], wav, model.sr)
        print("voz lista:", nombre, f"({len(partes)} oraciones)" if len(partes) > 1 else "", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
