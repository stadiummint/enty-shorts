"""Laboratorio 3D de Enty Sports: el 3D que lee el `dibujo` de cada escena, sin entrar a los videos.

Pedido de SM (21 dic): «sigue mejorando el 3D sin ponerlo en los videos, para en un futuro dar el salto cuando esté
100% listo». Los Shorts salen en 2D ilustrado y los largos en el 3D de siempre; nada de este laboratorio corre en
producción. Solo se activa con ENTY_3D_LAB=1, que ningún flujo diario pone (solo la prueba manual
`sports-prueba-3d.yml`, que no publica).

  python -m sports.lab3d --cola                    # qué tan listo está el 3D: escenas de la cola que ya muestra igual que el 2D
  python -m sports.lab3d --muestra guiones-sports/040-*.json --escala 40     # un cuadro por escena en una hoja (JPEG)
  python -m sports.lab3d --revisar guiones-sports/040-*.json                 # el control 3D (calidad3d) sobre las escenas del laboratorio

La regla del 2D es la misma aquí: cada escena muestra lo que dice la voz (lugar, acción, objeto, cifra, bandera).
`LISTO` dice qué partes del `dibujo` ya hace el 3D; lo demás cae en la jugada genérica de antes y el medidor lo
cuenta como pendiente. El 3D está «100% listo» cuando `--cola` da 100% y `--revisar` da 0 errores.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

from . import config

ACTIVO = os.getenv("ENTY_3D_LAB") == "1"

# lugares donde ya hay escenario 3D: la cancha de su deporte (escena3d.escenario) o un set propio del laboratorio
CANCHAS = {"estadio": "futbol", "diamante": "beisbol", "hielo": "hockey", "carretera": "ciclismo", "pista": "atletismo",
           "alberca": "natacion", "gimnasio": "basquet", "golf": "golf", "tenis": "tenis"}
SETS = {"pregunta", "objeto", "bandera"}
# deportes que comparten lugar: en el resto, el lugar manda (natación «en el mar» de un Short de deporte general
# sale en la alberca, no en el estadio de fútbol que tocaría al deporte general)
COMPARTEN = {"estadio": {"futbol", "americano", "general"}, "gimnasio": {"basquet", "voleibol"},
             "pista": {"atletismo", "general"}}


def deporte_de(plan: dict, deporte: str) -> str:
    """El deporte cuya cancha se arma: el del guion, salvo que el lugar del dibujo sea la cancha de otro."""
    lugar = plan.get("lugar")
    if lugar in CANCHAS and deporte not in COMPARTEN.get(lugar, {CANCHAS[lugar]}):
        return CANCHAS[lugar]
    return deporte


# acciones que el laboratorio actúa; None (o patear/correr/patinar…) es la jugada del deporte de siempre
ACCIONES = {"pensar", "senalar", "presentar", "sostiene", "festejar"}
JUGADA = {None, "patear", "correr", "patinar"}
# objetos que ya tienen modelo 3D (los balones y pelotas son los de cada deporte, con su textura)
BALONES = {"balon": "futbol", "balon_cafe": "futbol", "balon_basquet": "basquet", "balon_voleibol": "voleibol",
           "balon_americano": "americano", "pelota_beisbol": "beisbol", "pelota_tenis": "tenis",
           "pelota_tenis_blanca": "tenis", "pelota_tenis_negra": "tenis", "pelota_golf": "golf", "disco": "hockey"}
OBJETOS = set(BALONES) | {"trofeo", "medalla", "cronometro", "antorcha", "silbato"}
# campos del dibujo que el laboratorio ya respeta
CAMPOS = {"lugar", "accion", "objeto", "cifra", "grupo", "pais", "noche"}


def visual_de_jugada(v: dict) -> dict:
    """Cuando el dibujo pide la jugada del deporte (patear, correr, patinar o nada) con una cifra, la escena es la
    jugada con ese número aunque el `visual` viejo diga otra cosa (una comparación de 9 contra 9 encimaba a los dos
    equipos de hockey: CUERPOS_SE_ATRAVIESAN en el control del laboratorio, 21 dic)."""
    d = v.get("dibujo") or {}
    cifra = (d.get("cifra") or {}).get("valor")
    if d.get("lugar") in CANCHAS and d.get("accion") in JUGADA and cifra and v.get("tipo") != "numero":
        return {"tipo": "numero", "valor": str(cifra), "dibujo": d}
    return v


def faltantes(plan: dict, deporte: str) -> list[str]:
    """Lo que el 3D del laboratorio todavía no puede mostrar de este `dibujo` (vacío = la escena está lista)."""
    out = []
    lugar, accion, obj = plan.get("lugar"), plan.get("accion"), plan.get("objeto")
    if lugar not in SETS and lugar not in CANCHAS:
        out.append(f"lugar {lugar}")
    if lugar in CANCHAS and accion not in ACCIONES and accion not in JUGADA:
        out.append(f"acción {accion}")
    if obj and obj not in OBJETOS:
        out.append(f"objeto {obj}")
    if (plan.get("cifra") or {}).get("etiqueta"):
        out.append("etiqueta de la cifra")
    for k in sorted(set(plan) - CAMPOS - {"cifra"}):
        out.append(f"campo {k}")
    return out


def plan_3d(sc: dict, idx: int, deporte: str, slug: str = "") -> dict:
    """El `dibujo` resuelto igual que en el 2D (ilustrado._plan) y lo que Blender necesita y no puede hacer solo:
    la tela de la bandera se pinta aquí con el mismo dibujo del 2D (Blender no tiene cairo)."""
    from . import ilustrado
    plan = ilustrado._plan(sc, idx, deporte)
    if plan.get("lugar") == "bandera" and plan.get("pais"):
        plan["tela"] = str(tela_bandera(plan["pais"]))
    plan["slug"] = slug
    return plan


def tela_bandera(pais: str) -> Path:
    """PNG plano de la bandera (el mismo dibujo del 2D, sin el asta y sin la onda: la onda la hace la tela 3D)."""
    from . import ilustrado
    from PIL import Image
    destino = config.OUT / "lab3d" / "telas" / f"{pais}.png"
    if destino.exists():
        return destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    cairo = ilustrado.cairo
    w = 1200
    h = int(w * 0.66)
    sup = cairo.ImageSurface(cairo.FORMAT_RGB24, w + 200, h + 200)
    ctx = cairo.Context(sup)
    ilustrado.bandera(ctx, (w + 200) / 2, (h + 200) / 2, w, 0.0, pais)
    sup.flush()
    img = Image.frombuffer("RGBA", (sup.get_width(), sup.get_height()), bytes(sup.get_data()), "raw", "BGRA", 0, 1)
    # la onda del 2D mueve las orillas de arriba y abajo hasta 10 px: se recorta por dentro
    x0, y0 = 100 + 4, 100 + 14
    img.convert("RGB").crop((x0, y0, x0 + w - 8, y0 + h - 28)).resize((1024, 680)).save(destino)
    return destino


# ---------------------------------------------------------------- medidor: qué tan listo está el 3D

def _cola() -> list[Path]:
    from .guion import load_history
    hechos = {h["slug"] for h in load_history()}
    return [p for p in sorted(config.GUIONES.glob("*.json"))
            if json.loads(p.read_text(encoding="utf-8")).get("slug") not in hechos]


def _escenas(rutas: list[Path]):
    from . import ilustrado
    for r in rutas:
        g = json.loads(r.read_text(encoding="utf-8"))
        for i, sc in enumerate(g["scenes"]):
            dep = sc.get("deporte", g.get("deporte", "general"))
            yield g, i, sc, dep, ilustrado._plan(sc, i, dep)


def medir(rutas: list[Path]) -> dict:
    total, listas = 0, 0
    pendientes: Counter = Counter()
    por_guion = []
    for g, i, sc, dep, plan in _escenas(rutas):
        total += 1
        f = faltantes(plan, dep)
        listas += not f
        pendientes.update(f)
        por_guion.append({"escena": f"{g['slug']}#{i}", "deporte": dep, "lugar": plan.get("lugar"), "falta": f})
    return {"escenas": total, "listas": listas, "porcentaje": round(100 * listas / max(1, total), 1),
            "pendientes": pendientes.most_common(), "detalle": por_guion}


# ---------------------------------------------------------------- muestras y control (corren Blender)

def _trabajos(rutas: list[Path], base: Path) -> list[dict]:
    out = []
    for g, i, sc, dep, _ in _escenas(rutas):
        palabras = len(sc.get("narration_es", "").split())
        plan = plan_3d(sc, i, dep, g["slug"])
        visual = {**sc.get("visual", {}), "dibujo": plan}
        out.append({"nombre": f"{g['slug']}#{i}", "visual": visual, "deporte": deporte_de(plan, dep), "idx": i,
                    "segundos": max(3.0, palabras / 2.6 + 0.6), "salida": str(base / g["slug"] / f"{i:02d}")})
    return out


def _blender(t: dict, extra: list[str]) -> subprocess.CompletedProcess:
    from .graficos import BLENDER_PY
    cmd = [BLENDER_PY, "-m", "sports.escena3d", json.dumps(t["visual"], ensure_ascii=False), "--deporte", t["deporte"],
           "--segundos", f"{t['segundos']:.2f}", "--idx", str(t["idx"]), "--salida", t["salida"]] + extra
    return subprocess.run(cmd, cwd=str(config.ROOT), capture_output=True, text=True,
                          env={**os.environ, "ENTY_3D_LAB": "1"})


def muestra(rutas: list[Path], escala: int, muestras: int, momento: float) -> Path:
    """Un cuadro de cada escena (al `momento` de su duración, 0 a 1) en una hoja de contactos."""
    from PIL import Image, ImageDraw
    base = config.OUT / "lab3d" / "muestra"
    cuadros = []
    for t in _trabajos(rutas, base):
        f = max(1, int(t["segundos"] * 30 * momento))
        r = _blender(t, ["--escala", str(escala), "--muestras", str(muestras), "--cuadros", str(f)])
        png = Path(t["salida"]) / f"{f:05d}.png"
        if r.returncode or not png.exists():
            print(f"✗ {t['nombre']}: {(r.stderr or r.stdout)[-300:]}")
            continue
        print(f"✓ {t['nombre']}  {t['visual']['dibujo'].get('lugar')} / {t['visual']['dibujo'].get('accion')}")
        cuadros.append((t["nombre"], Image.open(png).convert("RGB")))
    if not cuadros:
        raise SystemExit("No salió ningún cuadro")
    w, h = cuadros[0][1].size
    cols = min(5, len(cuadros))
    filas = (len(cuadros) + cols - 1) // cols
    hoja = Image.new("RGB", (cols * w, filas * (h + 28)), (20, 20, 24))
    d = ImageDraw.Draw(hoja)
    for k, (n, im) in enumerate(cuadros):
        x, y = (k % cols) * w, (k // cols) * (h + 28)
        hoja.paste(im.resize((w, h)), (x, y + 28))
        d.text((x + 6, y + 8), n[-38:], fill=(240, 240, 240))
    salida = base / "hoja.jpg"
    hoja.save(salida, quality=88)
    return salida


def revisar(rutas: list[Path], hilos: int) -> int:
    from concurrent.futures import ThreadPoolExecutor
    base = config.OUT / "lab3d" / "calidad"
    trabajos = _trabajos(rutas, base)

    def una(t):
        r = _blender(t, ["--revisar"])
        rep = Path(t["salida"]) / "calidad.json"
        if r.returncode or not rep.exists():
            return t["nombre"], None, (r.stderr or r.stdout)[-300:]
        return t["nombre"], json.loads(rep.read_text(encoding="utf-8")), ""

    with ThreadPoolExecutor(hilos) as ex:
        res = list(ex.map(una, trabajos))
    malos = 0
    for n, rep, err in res:
        if rep is None:
            malos += 1
            print(f"✗ {n}: Blender falló: {err}")
        elif rep["total"]:
            malos += 1
            print(f"✗ {n}: {rep['total']} errores")
            for e in rep["errores"][:6]:
                print(f"    {e['regla']}: {e['a']} {e['b']} (cuadros {e['desde']}-{e['hasta']}: {e['hondura']:.2f})")
        else:
            print(f"✓ {n}")
    print(f"\nEscenas del laboratorio revisadas: {len(res)} · con errores: {malos}")
    return malos


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.lab3d")
    ap.add_argument("guiones", nargs="*")
    ap.add_argument("--cola", action="store_true", help="los guiones que siguen en cola")
    ap.add_argument("--muestra", action="store_true", help="hoja con un cuadro de cada escena (renderiza)")
    ap.add_argument("--revisar", action="store_true", help="control 3D de las escenas del laboratorio")
    ap.add_argument("--escala", type=int, default=40)
    ap.add_argument("--muestras", type=int, default=8)
    ap.add_argument("--momento", type=float, default=0.6)
    ap.add_argument("--hilos", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--json", help="guarda el medidor completo aquí")
    a = ap.parse_args()
    rutas = [Path(x) for x in a.guiones] + (_cola() if a.cola else [])
    if not rutas:
        ap.error("di qué guiones (o --cola)")
    if a.muestra:
        print(f"Hoja: {muestra(rutas, a.escala, a.muestras, a.momento)}")
        return
    if a.revisar:
        sys.exit(1 if revisar(rutas, a.hilos) else 0)
    m = medir(rutas)
    print(f"Escenas: {m['escenas']} · el 3D ya muestra lo mismo que el 2D en {m['listas']} ({m['porcentaje']}%)")
    print("Lo que falta, de lo que más escenas destraba a lo que menos:")
    for k, n in m["pendientes"]:
        print(f"  {n:4d}  {k}")
    if a.json:
        Path(a.json).write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
