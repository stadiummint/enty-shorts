"""Revisión técnica de un video en un solo paso, para gastar poco en la revisión diaria.

Uso:
    python -m enty.revision_tecnica video.mp4 [otro.mp4 ...] [--salida carpeta]

Por cada video imprime una línea con resolución, cuadros por segundo, duración,
volumen integrado (LUFS) y pico verdadero (dBTP), y guarda una sola hoja de
contacto (12 cuadros repartidos en todo el video) como <nombre>-hoja.jpg.
Así quien revisa mira una imagen por video en lugar de muchos cuadros sueltos.
Necesita ffmpeg y ffprobe.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CUADROS = 12


def _sonda(video: Path) -> dict:
    salida = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(video)],
        capture_output=True, text=True, check=True).stdout
    d = json.loads(salida)
    s = d["streams"][0]
    num, den = (int(x) for x in s["r_frame_rate"].split("/"))
    return {"ancho": s["width"], "alto": s["height"], "fps": round(num / den, 2),
            "duracion": round(float(d["format"]["duration"]), 1)}


def _volumen(video: Path) -> dict:
    texto = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(video),
         "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    resumen = texto[texto.rfind("Summary:"):]
    lufs = re.search(r"I:\s*(-?[\d.]+) LUFS", resumen)
    pico = re.search(r"Peak:\s*(-?[\d.]+) dBFS", resumen)
    return {"lufs": float(lufs.group(1)) if lufs else None,
            "pico": float(pico.group(1)) if pico else None}


def _hoja(video: Path, duracion: float, destino: Path, vertical: bool) -> None:
    paso = max(duracion / CUADROS, 0.1)
    columnas, filas = (6, 2) if vertical else (4, 3)
    ancho = 270 if vertical else 480
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video),
         "-vf", f"fps=1/{paso:.3f},scale={ancho}:-2,tile={columnas}x{filas}:padding=4",
         "-frames:v", "1", "-q:v", "4", str(destino)],
        check=True)


def revisar(video: Path, salida: Path) -> dict:
    info = _sonda(video)
    info.update(_volumen(video))
    vertical = info["alto"] > info["ancho"]
    hoja = salida / f"{video.stem}-hoja.jpg"
    _hoja(video, info["duracion"], hoja, vertical)
    info["hoja"] = str(hoja)
    info["video"] = video.name
    return info


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("videos", nargs="+", type=Path)
    p.add_argument("--salida", type=Path, default=Path("/tmp/revision"))
    a = p.parse_args(argv)
    a.salida.mkdir(parents=True, exist_ok=True)
    fallos = 0
    for v in a.videos:
        try:
            r = revisar(v, a.salida)
        except (subprocess.CalledProcessError, KeyError, ValueError, OSError) as e:
            print(f"{v.name} | ERROR: {e}")
            fallos += 1
            continue
        print(f"{r['video']} | {r['ancho']}x{r['alto']} a {r['fps']} fps | {r['duracion']} s | "
              f"{r['lufs']} LUFS | pico {r['pico']} dBTP | hoja: {r['hoja']}")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
