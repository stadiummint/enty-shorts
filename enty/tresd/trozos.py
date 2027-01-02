"""Los Shorts de Stories en 3D se hacen la tarde anterior, repartidos entre muchas máquinas (stories-3d.yml):

0. elegir: los cuentos de mañana; de la corrida anterior se aprovecha lo que siga igual (traer lo baja de GitHub)
1. preparar: graba las voces, mide cada escena y escribe los planos (no necesita Blender)
     python -m enty.tresd.trozos preparar --cuento cuentos/190-....json
2. hacer: cada máquina renderiza los pedazos que le tocan
     <python con bpy> -m enty.tresd.trozos hacer --parte 3 --de 20
3. el montaje es el de siempre (`python -m enty --cuento …`, a la 1 AM): si están todos los pedazos usa el 3D; si falta uno,
   sale mal o el cuento cambió después, el video sale con la imagen 2D y nunca se queda un horario vacío.

Todo vive en out/prep/<slug>/: plan.json, voz_*.wav, planos/NN.json y trozos/NN-DDDDD.mp4.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .. import config

PREP = config.OUT / "prep"
NUEVOS = config.OUT / "nuevos"                                     # solo lo que renderizó esta máquina: es lo que sube a GitHub
FLUJO, ARTEFACTO = "stories-3d.yml", "stories-3d-listo"
MAX_PARTES, PEDAZOS_POR_PARTE = 40, 5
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


def huella(st: dict) -> str:
    """Cambia si cambia algo del cuento que se oye o se ve: lo hecho antes de una corrección ya no sirve."""
    return hashlib.sha1(json.dumps(st["scenes"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def leer_plan(slug: str) -> dict | None:
    f = carpeta(slug) / "plan.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def apartado(slug: str) -> str:
    """Lo que el control encontró mal en el 3D de este cuento (calidad.py --apartar). Ese cuento sale en 2D."""
    f = carpeta(slug) / "apartado.txt"
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""


def _hechos(slug: str) -> set[str]:
    """Pedazos ya renderizados en la corrida anterior, aunque esta máquina no los haya bajado."""
    f = carpeta(slug) / "hechos.json"
    return set(json.loads(f.read_text(encoding="utf-8"))) if f.exists() else set()


def por_hacer() -> list[tuple[str, int, int, int]]:
    """Los pedazos que faltan, en el orden de la cola: lo que sale primero se renderiza primero."""
    planes = sorted((json.loads(f.read_text(encoding="utf-8")) for f in PREP.glob("*/plan.json")), key=lambda p: Path(p["cuento"]).name)
    return [(p["slug"], i, a, b) for p in planes if not apartado(p["slug"]) for i, a, b in unidades(p)
            if f"{i:02d}-{a:05d}" not in _hechos(p["slug"])]


def parte(todos: list, k: int, de: int) -> list:
    """La rebanada k de `de`, de pedazos seguidos."""
    return todos[len(todos) * k // de: len(todos) * (k + 1) // de]


# ---------------------------------------------------------------- 0. elegir

def traer() -> bool:
    """Baja lo último que dejó el flujo del 3D en main (con `gh`). Sin nada que bajar, los cuentos salen en 2D."""
    repo = os.environ["GITHUB_REPOSITORY"]
    r = subprocess.run(["gh", "api", f"repos/{repo}/actions/workflows/{FLUJO}/runs?event=workflow_dispatch&branch=main&per_page=8", "--jq", ".workflow_runs[].id"],
                       capture_output=True, text=True)
    for corrida in r.stdout.split():
        shutil.rmtree(PREP, ignore_errors=True)
        PREP.mkdir(parents=True)
        b = subprocess.run(["gh", "run", "download", corrida, "-R", repo, "-n", ARTEFACTO, "-D", str(PREP)], capture_output=True, text=True)
        if b.returncode == 0:
            print(f"   3D de la corrida {corrida}: {', '.join(sorted(d.name for d in PREP.iterdir())) or 'vacío'}", flush=True)
            return True
    print(f"   no hay 3D que bajar {r.stderr[-200:]}", flush=True)
    return False


def elegir(cuentos: list[Path]) -> dict:
    """Deja en out/prep solo lo que sirve de la corrida anterior y dice qué cuentos hay que preparar."""
    from .. import story

    faltan, sirven = [], set()
    for c in cuentos:
        st = story.load_story(str(c))
        if voces_listas(st):
            sirven.add(st["slug"])
            plan = leer_plan(st["slug"])
            hechos = [f"{i:02d}-{a:05d}" for i, a, b in unidades(plan) if ruta(st["slug"], i, a).exists() and cuenta(ruta(st["slug"], i, a)) == b - a + 1]
            (carpeta(st["slug"]) / "hechos.json").write_text(json.dumps(hechos), encoding="utf-8")
        else:
            faltan.append({"cuento": str(c.relative_to(config.ROOT)) if c.is_absolute() else str(c), "slug": st["slug"]})
    for d in PREP.glob("*"):
        if d.name not in sirven:
            shutil.rmtree(d)
    pedazos = len(por_hacer()) + 28 * len(faltan)          # 28: los de un cuento de 42 segundos
    partes = min(MAX_PARTES, -(-pedazos // PEDAZOS_POR_PARTE))
    return {"faltan": faltan, "partes": list(range(partes)), "de": partes}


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
    (d / "plan.json").write_text(json.dumps({"slug": st["slug"], "cuento": str(cuento), "huella": huella(st), "durs": durs, "cuadros": cuadros, "medidas": medidas(),
                                             "voces": {k: [p.name for p in v] for k, v in voces.items()}}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"   {st['slug']}: {len(cuadros)} escenas, {sum(cuadros)} cuadros, {len(unidades(json.loads((d / 'plan.json').read_text())))} pedazos", flush=True)
    return d


def voces_listas(st: dict) -> dict | None:
    """Las voces que ya se grabaron al preparar este cuento (las mismas con las que se midió el 3D)."""
    plan = leer_plan(st["slug"])
    if not plan or plan.get("huella") != huella(st):         # no se preparó, o el cuento se corrigió después
        return None
    v = {k: [carpeta(st["slug"]) / n for n in lista] for k, lista in plan["voces"].items()}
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
    plan = leer_plan(slug)
    if not plan:
        return "no se preparó"
    if apartado(slug):
        return f"lo apartó el control: {apartado(slug)[:200]}"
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


def cuadro(slug: str, escena: int, segundo: float):
    """Un cuadro del 3D sin la marca de agua, del tamaño del video (para la miniatura)."""
    from PIL import Image
    plan = leer_plan(slug)
    f = max(1, min(plan["cuadros"][escena], int(segundo * config.FPS)))
    a = (f - 1) // TROZO * TROZO + 1
    w, h = config.WIDTH, config.HEIGHT
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta(slug, escena, a)), "-vf", f"select=eq(n\\,{f - a}),scale={w}:{h}:flags=lanczos,unsharp=5:5:0.35:5:5:0",
                        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    if len(r.stdout) != w * h * 3:
        raise RuntimeError("no salió el cuadro para la miniatura")
    return Image.frombytes("RGB", (w, h), r.stdout)


def main() -> None:
    ap = argparse.ArgumentParser(prog="enty.tresd.trozos")
    sub = ap.add_subparsers(dest="que", required=True)
    sub.add_parser("traer")
    e = sub.add_parser("elegir")
    e.add_argument("--cuentos", default="", help="rutas separadas por espacios; vacío = los de mañana")
    p = sub.add_parser("preparar")
    p.add_argument("--cuento", action="append", required=True)
    h = sub.add_parser("hacer")
    h.add_argument("--parte", type=int, default=0)
    h.add_argument("--de", type=int, default=1)
    sub.add_parser("resumen")
    a = ap.parse_args()
    if a.que == "traer":
        traer()
    elif a.que == "elegir":
        from ..pendientes import de_manana
        sale = elegir([Path(c) for c in a.cuentos.split()] or de_manana())
        for k, v in sale.items():
            print(f"{k}={json.dumps(v)}")
    elif a.que == "preparar":
        for c in a.cuento:
            preparar(Path(c))
    elif a.que == "resumen":
        for d in sorted(PREP.glob("*")):
            plan = leer_plan(d.name)
            print(f"- {d.name}: {listo(d.name, plan['durs']) or 'completo en 3D'}" if plan else f"- {d.name}: sin plan")
    else:
        todos = por_hacer()
        mios = parte(todos, a.parte, a.de)
        print(f"Pedazos para esta máquina: {len(mios)} de {len(todos)}", flush=True)
        perdidos = []
        for u in mios:
            if not hacer(*u):
                perdidos.append(u)
                continue
            donde = NUEVOS / u[0] / "trozos"
            donde.mkdir(parents=True, exist_ok=True)
            shutil.copy(ruta(*u[:3]), donde)
        sys.exit(f"Faltan {len(perdidos)} pedazos" if perdidos else 0)


if __name__ == "__main__":
    main()
