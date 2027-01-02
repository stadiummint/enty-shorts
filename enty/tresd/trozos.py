"""Un cuento en 3D se hace en tres pasos, para repartirlo entre muchas máquinas de GitHub:

1. preparar: graba las voces, mide cada escena y escribe los planos (no necesita Blender)
     python -m enty.tresd.trozos preparar --cuento cuentos/190-....json      (o --hoy: los que salen hoy)
2. hacer: cada máquina renderiza los pedazos que le tocan
     <python con bpy> -m enty.tresd.trozos hacer --parte 3 --de 20
3. el montaje es el de siempre (`python -m enty --cuento …`): si están todos los pedazos usa el 3D; si falta uno o sale
   mal, el video sale con la imagen 2D y nunca se queda un horario vacío.

Todo vive en out/prep/<slug>/: plan.json, voz_*.wav, planos/NN.json y trozos/NN-DDDDD.mp4.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from .. import config

PREP = config.OUT / "prep"
TROZO = 45                                                        # cuadros por pedazo
# Se renderiza al 75 % y se amplía al armar el video: así cada cuadro tarda la mitad y en el teléfono se ve igual.
ANCHO = int(os.getenv("ENTY_3D_ANCHO", "810"))
MUESTRAS = int(os.getenv("ENTY_3D_MUESTRAS", "8"))


def medidas() -> tuple[int, int]:
    return ANCHO, round(ANCHO * 16 / 9 / 2) * 2


def carpeta(slug: str) -> Path:
    return PREP / slug


def unidades(plan: dict) -> list[tuple[int, int, int]]:
    """(escena, primer cuadro, último cuadro), contando desde 1."""
    return [(i, a, min(a + TROZO - 1, n)) for i, n in enumerate(plan["cuadros"]) for a in range(1, n + 1, TROZO)]


def ruta(slug: str, i: int, a: int) -> Path:
    return carpeta(slug) / "trozos" / f"{i:02d}-{a:05d}.mp4"


# ---------------------------------------------------------------- 1. preparar

def preparar(cuento: Path) -> Path:
    from .. import estudio, render, story, voice
    from . import plano

    st = story.load_story(str(cuento))
    d = carpeta(st["slug"])
    (d / "planos").mkdir(parents=True, exist_ok=True)
    voces = voice.synthesize(st, d)
    durs = render.scene_durations(voces)
    cuadros = []
    for i, (sc, v, dur) in enumerate(zip(st["scenes"], voces["es"], durs)):
        n = int(round(dur * config.FPS))
        boca = estudio.boca(v, 0.3 if i == 0 else 0.0, n, config.FPS) if sc.get("habla") else []
        p = plano.escena(sc, dur, i, boca, config.FPS)
        cuadros.append(p["total"])
        (d / "planos" / f"{i:02d}.json").write_text(json.dumps(p), encoding="utf-8")
    (d / "plan.json").write_text(json.dumps({"slug": st["slug"], "cuento": str(cuento), "durs": durs, "cuadros": cuadros, "medidas": medidas(),
                                             "voces": {k: [p.name for p in v] for k, v in voces.items()}}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"   {st['slug']}: {len(cuadros)} escenas, {sum(cuadros)} cuadros, {len(unidades(json.loads((d / 'plan.json').read_text())))} pedazos", flush=True)
    return d


def voces_listas(st: dict) -> dict | None:
    """Las voces que ya se grabaron al preparar este cuento (las mismas con las que se midió el 3D)."""
    f = carpeta(st["slug"]) / "plan.json"
    if not f.exists():
        return None
    v = {k: [carpeta(st["slug"]) / n for n in lista] for k, lista in json.loads(f.read_text(encoding="utf-8"))["voces"].items()}
    bien = all(len(lista) == len(st["scenes"]) and all(p.exists() and p.stat().st_size > 1000 for p in lista) for lista in v.values())
    return v if bien else None


# ---------------------------------------------------------------- 2. renderizar pedazos

def cuenta(video: Path) -> int:
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True)
    return int(r.stdout.strip().strip(",") or 0) if r.returncode == 0 else 0


def _apagado(png: Path) -> bool:
    """Un cuadro negro, liso o a medio escribir no entra al video."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(png).convert("L").resize((90, 160)), dtype=float)
    return a.mean() < 12 or a.std() < 6


def hacer(slug: str, i: int, a: int, b: int) -> bool:
    """Un pedazo, en un proceso aparte: si Blender se cae, se cae solo ese y se repite una vez."""
    d, final = carpeta(slug), ruta(slug, i, a)
    if final.exists() and cuenta(final) == b - a + 1:
        return True
    tmp = d / "tmp" / f"{i:02d}-{a:05d}"
    final.parent.mkdir(parents=True, exist_ok=True)
    for intento in (1, 2):
        t = time.time()
        r = subprocess.run([sys.executable, "-m", "enty.tresd.escena", str(d / "planos" / f"{i:02d}.json"), "--salida", str(tmp.resolve()), "--cuadros", f"{a}-{b}",
                            "--ancho", str(ANCHO), "--muestras", str(MUESTRAS)], cwd=config.ROOT, capture_output=True, text=True)
        pngs = [tmp / f"{f:05d}.png" for f in range(a, b + 1)]
        mal = [p.name for p in pngs if not p.exists() or _apagado(p)]
        if r.returncode == 0 and not mal:
            listo = final.with_suffix(".parcial.mp4")
            e = subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(config.FPS), "-start_number", str(a), "-i", str(tmp / "%05d.png"), "-frames:v", str(b - a + 1),
                                "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv444p", str(listo)], capture_output=True, text=True)
            if e.returncode == 0 and cuenta(listo) == b - a + 1:
                listo.rename(final)
                for p in pngs:
                    p.unlink()
                print(f"   {slug} {i:02d}-{a:05d} ✓ {(time.time() - t) / (b - a + 1):.1f} s por cuadro", flush=True)
                return True
            r = e
        print(f"   {slug} {i:02d}-{a:05d} falló (intento {intento}) {mal[:3]} {r.stderr[-400:]}", flush=True)
    return False


# ---------------------------------------------------------------- 3. usar el 3D al montar

def listo(slug: str, durs: list[float]) -> str:
    """Vacío si el cuento tiene todo su 3D y cuadra con estas voces; si no, lo que falta."""
    f = carpeta(slug) / "plan.json"
    if not f.exists():
        return "no se preparó"
    plan = json.loads(f.read_text(encoding="utf-8"))
    if len(durs) != len(plan["durs"]) or max(abs(x - y) for x, y in zip(durs, plan["durs"])) > .02:
        return "las voces no son las mismas que se midieron"
    faltan = [f"{i:02d}-{a:05d}" for i, a, b in unidades(plan) if not ruta(slug, i, a).exists() or cuenta(ruta(slug, i, a)) != b - a + 1]
    return f"faltan {len(faltan)} pedazos ({', '.join(faltan[:4])})" if faltan else ""


def montar(slug: str, out: Path, fundido: float) -> Path:
    """Une los pedazos en el video mudo, con el mismo fundido entre escenas que el 2D."""
    import numpy as np

    plan = json.loads((carpeta(slug) / "plan.json").read_text(encoding="utf-8"))
    w, h, fps = config.WIDTH, config.HEIGHT, config.FPS
    sale = subprocess.Popen(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    k, ultimo, puestos = int(fundido * fps), None, 0
    try:
        for i, n in enumerate(plan["cuadros"]):
            f = 0
            for j, a, b in unidades(plan):
                if j != i:
                    continue
                entra = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(ruta(slug, i, a)), "-vf", f"scale={w}:{h}:flags=lanczos,unsharp=5:5:0.35:5:5:0", "-f", "rawvideo",
                                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
                for _ in range(b - a + 1):
                    q = entra.stdout.read(w * h * 3)
                    if len(q) != w * h * 3:
                        raise RuntimeError(f"el pedazo {i:02d}-{a:05d} está incompleto")
                    c = np.frombuffer(q, np.uint8)
                    if ultimo is not None and f < k:
                        u = (f + 1) / (k + 1)
                        c = (ultimo * (1 - u) + c * u + .5).astype(np.uint8)
                    sale.stdin.write(c.tobytes())
                    f, puestos = f + 1, puestos + 1
                entra.stdout.close()
                entra.wait()
            ultimo = c.astype(np.float32)
        sale.stdin.close()
    except BaseException:
        sale.kill()
        sale.wait()
        raise
    if sale.wait() != 0 or puestos != sum(plan["cuadros"]):
        raise RuntimeError("no se pudo armar el video con los pedazos 3D")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(prog="enty.tresd.trozos")
    sub = ap.add_subparsers(dest="que", required=True)
    p = sub.add_parser("preparar")
    p.add_argument("--cuento", action="append", default=[])
    p.add_argument("--hoy", action="store_true", help="los cuentos que se van a subir hoy")
    h = sub.add_parser("hacer")
    h.add_argument("--parte", type=int, default=0)
    h.add_argument("--de", type=int, default=1)
    a = ap.parse_args()
    if a.que == "preparar":
        cuentos = [Path(c) for c in a.cuento]
        if a.hoy:
            from ..pendientes import de_hoy
            cuentos += de_hoy()
        mal = 0
        for c in cuentos:
            try:
                preparar(c)
            except Exception as x:  # noqa: BLE001 — ese cuento sale en 2D
                mal += 1
                print(f"   {c.name}: no se pudo preparar ({type(x).__name__}: {x}); sale en 2D", flush=True)
        sys.exit(1 if mal and not a.hoy else 0)
    todas = [(json.loads(f.read_text(encoding="utf-8"))["slug"], *u) for f in sorted(PREP.glob("*/plan.json")) for u in unidades(json.loads(f.read_text(encoding="utf-8")))]
    mias = [u for k, u in enumerate(todas) if k % a.de == a.parte]
    print(f"Pedazos para esta máquina: {len(mias)} de {len(todas)}", flush=True)
    perdidos = [u for u in mias if not hacer(*u)]
    sys.exit(f"Faltan {len(perdidos)} pedazos" if perdidos else 0)


if __name__ == "__main__":
    main()
