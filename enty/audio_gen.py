"""Música original y efectos de sonido generados por código: nada que descargar ni licenciar.

Cada video tiene su propia melodía (semilla = slug), en estilo cajita musical / ukelele suave.
"""
import hashlib
import wave
from pathlib import Path

import numpy as np

SR = 44100
SFX = ("boing", "whoosh", "brillo", "pop", "campanita", "gota", "zum", "tambor")


def _write(path: Path, x: np.ndarray) -> Path:
    x = np.clip(x, -1, 1)
    stereo = np.stack([x, x], axis=1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((stereo * 32767).astype(np.int16).tobytes())
    return path


def _env(n: int, attack: float = 0.005, decay: float = 0.4) -> np.ndarray:
    t = np.arange(n) / SR
    a = np.minimum(t / attack, 1.0)
    return a * np.exp(-t / decay)


def _pluck(freq: float, dur: float, bright: float = 0.35) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * freq * t) + bright * np.sin(2 * np.pi * 2 * freq * t) + 0.12 * np.sin(2 * np.pi * 3 * freq * t)
    return tone * _env(n, 0.004, dur * 0.45)


# ---------- música ----------

PENTA = [0, 2, 4, 7, 9]          # escala pentatónica mayor
PROGRESSIONS = [[0, 7, 9, 5], [0, 5, 7, 0], [0, 9, 5, 7], [0, 4, 5, 7]]  # I-V-vi-IV y parientes


def music(slug: str, seconds: float, out: Path, calm: bool = False) -> Path:
    rnd = np.random.default_rng(int(hashlib.md5(slug.encode()).hexdigest()[:8], 16))
    root = 261.63 * 2 ** (rnd.choice([0, 2, 5, 7]) / 12)  # Do, Re, Fa o Sol
    bpm = rnd.uniform(70, 80) if calm else rnd.uniform(92, 108)
    beat = 60 / bpm
    prog = PROGRESSIONS[rnd.integers(len(PROGRESSIONS))]
    n = int((seconds + 2) * SR)
    mix = np.zeros(n)

    def put(sig, at):
        i = int(at * SR)
        if i >= n:
            return
        j = min(n, i + len(sig))
        mix[i:j] += sig[: j - i]

    # motivo de 2 compases que se repite con variaciones: suena a canción, no a ruido aleatorio
    motif = [(rnd.choice(PENTA) + 12 * rnd.integers(1, 2), rnd.random() < 0.8) for _ in range(16)]
    t, bar = 0.0, 0
    while t < seconds + 1:
        chord = prog[bar % 4]
        # bajo y acorde suave
        put(0.32 * _pluck(root / 2 * 2 ** (chord / 12), beat * 2, 0.2), t)
        put(0.32 * _pluck(root / 2 * 2 ** (chord / 12), beat * 2, 0.2), t + 2 * beat)
        for k, iv in enumerate((0, 4, 7)):
            put(0.10 * _pluck(root * 2 ** ((chord + iv) / 12), beat * 3, 0.1), t + k * 0.02)
        # melodía en corcheas
        for step in range(8):
            deg, play = motif[(bar % 2) * 8 + step]
            if bar % 4 == 3 and step >= 6:
                play = False  # respiro al final de la frase
            if play:
                semis = chord % 12 + deg if rnd.random() < 0.25 else deg
                put(0.22 * _pluck(root * 2 ** (semis / 12), beat * 1.2), t + step * beat / 2)
        t += 4 * beat
        bar += 1
    mix = mix[: int(seconds * SR)]
    fade = int(1.5 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix /= max(np.abs(mix).max(), 1e-6)
    return _write(out, 0.8 * mix)


# ---------- efectos ----------

def sfx(name: str) -> np.ndarray:
    rnd = np.random.default_rng(7)
    if name == "boing":
        d = 0.55; t = np.arange(int(d * SR)) / SR
        f = 140 + 520 * (1 - np.exp(-t * 9)) + 25 * np.sin(2 * np.pi * 14 * t)
        return 0.8 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.003, 0.22)
    if name == "whoosh":
        d = 0.6; n = int(d * SR)
        noise = rnd.standard_normal(n)
        k = 60
        smooth = np.convolve(noise, np.ones(k) / k, mode="same")
        shape = np.sin(np.pi * np.arange(n) / n) ** 2
        return 2.2 * smooth * shape
    if name == "brillo":
        out = np.zeros(int(0.9 * SR))
        for i, semi in enumerate([0, 4, 7, 12, 16, 19]):
            s = 0.35 * np.sin(2 * np.pi * 1046.5 * 2 ** (semi / 12) * np.arange(int(0.45 * SR)) / SR) * _env(int(0.45 * SR), 0.002, 0.12)
            i0 = int(i * 0.07 * SR)
            out[i0:i0 + len(s)] += s[: len(out) - i0]
        return out
    if name == "pop":
        d = 0.12; t = np.arange(int(d * SR)) / SR
        f = 900 - 500 * t / d
        return 0.8 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.001, 0.03)
    if name == "campanita":
        d = 1.4; t = np.arange(int(d * SR)) / SR
        return 0.5 * (np.sin(2 * np.pi * 1318.5 * t) + 0.6 * np.sin(2 * np.pi * 1975.5 * t)) * _env(len(t), 0.002, 0.45)
    if name == "gota":
        d = 0.25; t = np.arange(int(d * SR)) / SR
        f = 1400 * np.exp(-t * 14) + 350
        return 0.7 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.001, 0.07)
    if name == "zum":
        d = 0.45; t = np.arange(int(d * SR)) / SR
        f = 300 + 1500 * (t / d) ** 2
        return 0.45 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d)
    if name == "tambor":
        d = 0.35; t = np.arange(int(d * SR)) / SR
        f = 120 * np.exp(-t * 6) + 55
        return 0.9 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.001, 0.12)
    return np.zeros(1)


def sfx_track(story: dict, durs: list[float], out: Path) -> Path:
    total = sum(durs)
    mix = np.zeros(int((total + 1) * SR))

    def put(sig, at, vol):
        i = int(at * SR)
        j = min(len(mix), i + len(sig))
        if i < j:
            mix[i:j] += vol * sig[: j - i]

    start = 0.0
    for i, (sc, d) in enumerate(zip(story["scenes"], durs)):
        if i > 0:
            put(sfx("whoosh"), start - 0.25, 0.18)  # transición suave entre escenas
        name = sc.get("sonido")
        if name in SFX:
            put(sfx(name), start + float(sc.get("sonido_t", 0.15)), 0.5)
        start += d
    return _write(out, mix[: int(total * SR)])
