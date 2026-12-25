"""Música deportiva original y efectos (silbato, público, golpe…), generados por código: nada que licenciar."""
import hashlib
import os
from pathlib import Path

import numpy as np

from enty.audio_gen import _write, SR

SFX = ("silbato", "publico", "golpe", "whoosh", "campana", "redoble", "punto")

# Progresiones (grados en semitonos desde la tónica) con ánimo de estadio
PROGS = [[0, 5, 7, 5], [0, 8, 3, 10], [0, 3, 8, 7], [0, 10, 8, 7], [0, 7, 9, 5]]


def _rng(seed: str) -> np.random.Generator:
    return np.random.default_rng(int(hashlib.md5(seed.encode()).hexdigest()[:8], 16))


def _kick(n=int(0.35 * SR)):
    t = np.arange(n) / SR
    f = 120 * np.exp(-t * 18) + 45
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def _noise(n, rng):
    return rng.uniform(-1, 1, n)


def _lp(x, a):
    """Filtro pasa-bajos de un polo (a cerca de 1 = más oscuro)."""
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = a * acc + (1 - a) * v
        y[i] = acc
    return y


def _hp(x):
    return np.diff(x, prepend=0.0)


def _clap(rng, n=int(0.18 * SR)):
    t = np.arange(n) / SR
    env = np.exp(-t * 28) + 0.6 * np.exp(-np.maximum(t - 0.012, 0) * 30) * (t > 0.012)
    return _hp(_noise(n, rng)) * env * 0.8


def _hat(rng, n=int(0.05 * SR)):
    t = np.arange(n) / SR
    return _hp(_hp(_noise(n, rng))) * np.exp(-t * 90) * 0.5


def _saw(freq, n, detune=0.0):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for d in (-detune, 0, detune):
        ph = (t * freq * (1 + d)) % 1.0
        out += 2 * ph - 1
    return out / 3


def music(slug: str, seconds: float, out: Path) -> Path:
    rng = _rng(slug)
    bpm = float(rng.choice([118, 122, 124, 128]))
    beat = 60 / bpm
    root = 55 * 2 ** (int(rng.integers(0, 7)) / 12)  # La1 a Mi2
    prog = PROGS[int(rng.integers(len(PROGS)))]
    n = int(seconds * SR)
    mix = np.zeros(n + SR)

    def put(sig, at, vol):
        i = int(at * SR)
        j = min(len(mix), i + len(sig))
        if i < j:
            mix[i:j] += vol * sig[: j - i]

    kick, clap = _kick(), _clap(rng)
    bars = int(seconds / (4 * beat)) + 2
    for bar in range(bars):
        deg = prog[bar % len(prog)]
        f = root * 2 ** (deg / 12)
        b0 = bar * 4 * beat
        for k in range(4):
            put(kick, b0 + k * beat, 0.9)
            if k in (1, 3):
                put(clap, b0 + k * beat, 0.45)
            for h in (0.5,):
                put(_hat(rng), b0 + (k + h) * beat, 0.35)
            put(_hat(rng), b0 + k * beat, 0.15)
        # Bajo en corcheas con salto de octava
        for e in range(8):
            ln = int(beat / 2 * SR * 0.9)
            tone = _saw(f * (2 if e % 4 == 3 else 1), ln)
            env = np.exp(-np.arange(ln) / SR * 6)
            put(_lp(tone, 0.82) * env, b0 + e * beat / 2, 0.55)
        # Acorde "stab" de metales sintéticos en el contratiempo
        for k in (0.5, 1.5, 2.5, 3.5) if bar % 2 else (0.5, 2.5):
            ln = int(0.22 * SR)
            ch = sum(_saw(f * 4 * 2 ** (iv / 12), ln, 0.006) for iv in (0, 4 if deg in (0, 5, 7) else 3, 7)) / 3
            env = np.exp(-np.arange(ln) / SR * 10)
            put(_lp(ch, 0.55) * env, b0 + k * beat, 0.32)
    x = mix[:n]
    fade = int(0.6 * SR)
    x[:fade] *= np.linspace(0, 1, fade)
    x /= max(np.abs(x).max(), 1e-6)
    return _write(out, x * 0.8)


def sfx(name: str) -> np.ndarray:
    rng = _rng(name)
    if name == "silbato":
        n = int(0.55 * SR)
        t = np.arange(n) / SR
        trill = 1 + 0.5 * (np.sin(2 * np.pi * 28 * t) > 0)
        tone = np.sin(2 * np.pi * np.cumsum(2900 + 60 * np.sin(2 * np.pi * 28 * t)) / SR)
        env = np.minimum(t / 0.02, 1) * np.minimum((t[-1] - t) / 0.05, 1)
        return (tone * 0.6 + 0.15 * _hp(_noise(n, rng))) * env * trill / 1.5
    if name == "publico":
        n = int(1.8 * SR)
        t = np.arange(n) / SR
        x = _lp(_noise(n, rng), 0.93) * 4
        env = np.sin(np.pi * t / t[-1]) ** 0.7
        return x * env
    if name == "golpe":
        k = _kick() * 1.2
        c = _clap(rng)
        k[: len(c)] += 0.3 * c
        return k
    if name == "whoosh":
        n = int(0.45 * SR)
        t = np.arange(n) / SR
        x = _noise(n, rng)
        a = 0.97 - 0.25 * np.sin(np.pi * t / t[-1])
        y = np.empty(n)
        acc = 0.0
        for i in range(n):
            acc = a[i] * acc + (1 - a[i]) * x[i]
            y[i] = acc
        return y * np.sin(np.pi * t / t[-1]) * 3
    if name == "campana":
        n = int(1.4 * SR)
        t = np.arange(n) / SR
        return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) * a
                   for f, d, a in ((880, 2.5, 0.6), (1760 * 1.01, 4, 0.3), (2640 * 0.99, 6, 0.2))) * 0.8
    if name == "redoble":
        out = np.zeros(int(1.0 * SR))
        for k in range(24):
            hit = _clap(rng)[: int(0.06 * SR)] * (0.3 + 0.7 * k / 24)
            i = int(k * 0.04 * SR)
            out[i:i + len(hit)] += hit[: len(out) - i]
        return out
    if name == "punto":
        n = int(0.5 * SR)
        t = np.arange(n) / SR
        f = np.where(t < 0.12, 988, 1319)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5) * 0.6
    # --- efectos de la acción 3D (los coloca `tiempos.eventos` en el cuadro exacto en que pasa algo)
    if name == "pop":      # un texto o un pilar que brota del piso
        n = int(0.11 * SR)
        t = np.arange(n) / SR
        f = 420 + 520 * (t / t[-1]) ** 0.5
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 26) * np.minimum(t / 0.004, 1) * 0.7
    if name == "patada":   # el pie (o la mano) contra el balón
        k = _kick(int(0.22 * SR)) * 1.1
        c = _hp(_noise(int(0.02 * SR), rng)) * np.exp(-np.arange(int(0.02 * SR)) / SR * 160) * 0.5
        k[: len(c)] += c
        return k
    if name == "red":      # el balón entra y roza la red
        n = int(0.32 * SR)
        t = np.arange(n) / SR
        x = _hp(_lp(_noise(n, rng), 0.55))
        return x * np.minimum(t / 0.012, 1) * np.exp(-t * 11) * 1.6
    if name == "toc":      # raqueta, bate o palo contra la pelota
        n = int(0.09 * SR)
        t = np.arange(n) / SR
        y = np.sin(2 * np.pi * 820 * t) * np.exp(-t * 55) + 0.5 * np.sin(2 * np.pi * 1730 * t) * np.exp(-t * 80)
        y[: int(0.004 * SR)] += _hp(_noise(int(0.004 * SR), rng)) * 0.6
        return y * 0.8
    if name == "chapoteo":   # una mano entrando al agua: soplo corto de agua, sin golpe
        n = int(0.34 * SR)
        t = np.arange(n) / SR
        x = _hp(_lp(_noise(n, rng), 0.72)) + 0.5 * _lp(_noise(n, rng), 0.9)
        env = np.minimum(t / 0.018, 1) * np.exp(-t * 13)
        return x * env * 1.4
    return np.zeros(1)


def eventos_3d(escenas: list[dict], durs: list[float], en_3d: list[bool], deporte: str = "general",
               vertical: bool = True, recorte: list[float] | None = None) -> list[tuple[str, float, float]]:
    """Efectos sincronizados con la animación 3D: (efecto, segundo del video, volumen) de cada escena que sí se
    hizo en 3D. `recorte` = segundos del final de cada escena que no son 3D (cortinillas del video largo)."""
    from . import tiempos
    ev, t0 = [], 0.0
    for i, (sc, d) in enumerate(zip(escenas, durs)):
        if i < len(en_3d) and en_3d[i]:
            dur = d - (recorte[i] if recorte else 0.0)
            propio, dep = sc.get("sonido"), sc.get("deporte", deporte)
            del_lab = None
            if vertical and os.getenv("ENTY_3D_LAB") == "1" and sc.get("dibujo"):     # laboratorio 3D: sus tomas, sus sonidos
                from . import lab3d
                del_lab = lab3d.eventos(lab3d.plan_3d(sc, i, dep), dep, dur)
            for nombre, t, vol in tiempos.eventos(sc.get("visual", {}), dep, dur, vertical=vertical) if del_lab is None else del_lab:
                if nombre != propio:   # la escena ya trae ese sonido al entrar
                    ev.append((nombre, t0 + t, vol))
        t0 += d
    return ev


def sfx_track(guion: dict, durs: list[float], out: Path, extra: list | None = None) -> Path:
    total = sum(durs)
    mix = np.zeros(int((total + 2) * SR))

    def put(sig, at, vol):
        i = max(int(at * SR), 0)
        j = min(len(mix), i + len(sig))
        if i < j:
            mix[i:j] += vol * sig[: j - i]

    start = 0.0
    for i, (sc, d) in enumerate(zip(guion["scenes"], durs)):
        if i > 0:
            put(sfx("whoosh"), start - 0.1, 0.11)  # transición entre escenas: 6 dB abajo, que no tape la voz
        name = sc.get("sonido")
        if name in SFX:
            # el sonido de entrada de la escena cae donde empieza a hablar la voz: va unos 6 dB abajo
            put(sfx(name), start + 0.12, {"publico": 0.3, "silbato": 0.2, "whoosh": 0.12}.get(name, 0.25))
        start += d
    for name, at, vol in extra or []:
        put(sfx(name), at, vol)
    pico = np.abs(mix).max()
    if pico > 0.98:   # varios efectos a la vez nunca saturan
        mix *= 0.98 / pico
    return _write(out, mix[: int(total * SR)])
