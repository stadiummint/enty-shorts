"""La programación de GitHub Actions en un solo lugar.

El Reloj de Enty (reloj.yml) lee este archivo para saber qué flujo lanzar y a qué hora. Es el ÚNICO arrancador:
ningún flujo de producción tiene horario propio (`schedule`) ni arranca al subir guiones (`push`).

Por qué: el 19 dic 2026 el horario propio de GitHub llegó entre 4 y 6 horas tarde y repitió corridas que el Reloj
ya había lanzado a su hora; sumado al arranque por guiones, cada video largo se lanzó 4 veces en un día. Resultado:
largos duplicados, dos producciones peleando por las máquinas y el límite diario de subidas de YouTube gastado.

Para cambiar un horario se cambia AQUÍ (y `--comprobar` avisa si otro archivo quedó con un horario distinto).

  python -m salud.programa --siguiente   # lo usa el Reloj: cuánto falta para el siguiente horario y qué lanza
  python -m salud.programa --tabla       # la programación del día, en Markdown
  python -m salud.programa --comprobar   # revisa las reglas (corre en cada pull request que toque la programación)

Solo usa la biblioteca estándar: el Reloj lo corre sin instalar nada.
"""
import argparse
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
FLUJOS = ROOT / ".github" / "workflows"
TZ = ZoneInfo("America/Mexico_City")

# ---------------------------------------------------------------- horas de publicación (las ve el público)
HORAS_SHORTS = ["07:00", "09:00", "11:00", "15:00", "17:00", "19:00", "21:00"]   # 7 Shorts por canal
# Sports suma un octavo Short a la 1 AM (SM, 28 dic: prueba de una semana, se mide el 4 ene). Se produce en la tanda
# de las 3 AM y sale a la 1 AM del día siguiente. No va a Facebook.
HORAS_SHORTS_SPORTS = ["01:00"] + HORAS_SHORTS
HORA_LARGO = "13:00"                                                             # 1 video largo por canal
HORA_COMPILACION = "18:00"                                                       # compilación de Stories

# ---------------------------------------------------------------- producción (madrugada)
# Se produce primero lo que sale primero: los Shorts (7:00 AM) antes que los largos (1:00 PM). Así, si algo
# falla, el chequeo de las 4:50 AM todavía tiene 2 horas para repetirlo.
# El código se fusiona antes de las 12:30 AM: media hora antes de que arranque la producción.
CIERRE_DE_FUSIONES = "00:30"
PRODUCCION = [
    ("01:00", "short-diario.yml", "Shorts de Stories",
     "Produce hasta 7 cuentos y los programa en los siguientes horarios libres"),
    ("01:10", "sports-diario.yml", "Shorts de Sports, tanda 1",
     "Produce 4 Shorts en 3D (7, 9 y 11 AM y 3 PM), unas 3 horas y media"),
    ("02:40", "largo-diario.yml", "Largo de Stories",
     "Produce 1 video largo y lo programa a la 1 PM del siguiente día libre"),
    ("03:00", "sports-diario.yml", "Shorts de Sports, tanda 2",
     "Espera a que acabe la tanda 1 y produce los 4 que faltan (5, 7 y 9 PM y 1 AM del día siguiente)"),
    ("03:40", "compilacion.yml", "Compilación de Stories",
     "Junta Shorts ya publicados en un video para las 6 PM (con 10 o más)"),
]
# El largo de Sports sale al día siguiente, así que no compite de madrugada con los Shorts en 3D de ese mismo día (SM, 1 ene:
# Shorts en 3D desde el 2 de enero): entre los dos piden más de las 20 máquinas que da GitHub.
PRODUCCION_DE_DIA = [
    ("10:50", "sports-largo.yml", "Largo de Sports",
     "Produce 1 video largo en 3D (unas 6 horas, sin acaparar las máquinas) para la 1 PM del siguiente día libre"),
    ("17:30", "stories-3d.yml", "Shorts de Stories en 3D",
     "Graba y renderiza en 3D los 7 cuentos de mañana, unas 3 horas; no publica"),
    ("23:20", "stories-3d.yml", "Repaso del 3D de Stories",
     "Repite solo los cuentos que se corrigieron en la tarde y los pedazos que hayan faltado"),
]

# ---------------------------------------------------------------- compilación de Stories
# No graba nada nuevo: junta cuentos que ya salieron en YouTube, estén o no en Facebook. Con menos de estos no
# hay compilación que producir ni que retomar. Lo usan enty/compilacion.py (para armarla) y el chequeo de salud
# (para volver a lanzarla si la pausa por el límite de subidas de YouTube la frenó a las 3:40 AM).
MIN_CUENTOS_COMPILACION = 10


def cuentos_para_compilar(hist: list[dict], now: datetime | None = None) -> list[dict]:
    iso = (now or datetime.now(TZ)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return [e for e in hist if e.get("youtube_id") and e.get("publicar_en", "") <= iso]


# ---------------------------------------------------------------- chequeo de salud
# Desde esta hora el chequeo exige que los videos de hoy ya estén programados (antes, todavía se están haciendo).
LISTO_DESDE = "04:45"
SALUD = [
    ("04:50", "Después de producir los Shorts: si falta alguno lo vuelve a lanzar, con 2 horas de margen"),
    ("06:15", "Última revisión antes del primer Short de las 7 AM"),
    ("08:45", "Que YouTube haya aceptado y publicado los primeros videos"),
    ("10:20", "Que el largo de la 1 PM ya esté programado en los dos canales"),
    ("14:20", "Después del largo: publicado y sin rechazos"),
    ("19:20", "Tarde: publicaciones y copias a redes"),
    ("23:45", "Antes de producir: llaves vigentes y guiones en cola para la madrugada"),
]

# ---------------------------------------------------------------- lo que acompaña a cada publicación
MINIATURA_ANTES_MIN = (35, 20)   # dos intentos antes de cada video (YouTube deja poner una cada 10 min por canal)
REDES_DESPUES_MIN = 1            # copia a Facebook e Instagram un minuto después de publicarse en YouTube
# A Facebook van solo los videos nuevos de estas horas, 4 al día por canal (SM, 29 dic): con más, frena la página.
HORAS_FACEBOOK = ["09:00", "13:00", "17:00", "21:00"]
FACEBOOK_REINTENTO_H = 3         # si falla a su hora se reintenta hasta aquí: más tarde se juntaría con el siguiente
ANALISIS = "21:10"               # números del día, antes de la revisión diaria de Claude


def _mas(hhmm: str, minutos: int) -> str:
    h, m = map(int, hhmm.split(":"))
    t = (h * 60 + m + minutos) % (24 * 60)
    return f"{t // 60:02d}:{t % 60:02d}"


def turno_facebook(now: datetime) -> str:
    """A qué hora salió en YouTube el video que le toca ahora a Facebook (como «publicar_en»), o «» si no toca ninguno."""
    for atras in range(FACEBOOK_REINTENTO_H):
        t = (now.astimezone(TZ) - timedelta(hours=atras)).replace(minute=0, second=0, microsecond=0)
        if f"{t:%H:%M}" in HORAS_FACEBOOK:
            return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return ""


def entradas() -> list[tuple[str, str, str, str]]:
    """Todo lo que lanza el Reloj en un día: (hora, flujo, nombre, qué hace), ordenado por hora."""
    out = PRODUCCION + PRODUCCION_DE_DIA
    out += [(h, "salud.yml", "Chequeo de salud", que) for h, que in SALUD]
    for h in HORAS_SHORTS + [HORA_LARGO]:
        cual = "el largo" if h == HORA_LARGO else "el Short"
        for antes in MINIATURA_ANTES_MIN:
            for flujo, canal in (("stories-miniaturas.yml", "Stories"), ("sports-miniaturas.yml", "Sports")):
                out.append((_mas(h, -antes), flujo, f"Miniatura de {canal}",
                            f"Pone la miniatura del video que está por salir ({cual} de las {h}); una por corrida"))
        # el largo se copia un minuto después que los Shorts para no subir dos videos a la vez
        despues = REDES_DESPUES_MIN + (1 if h == HORA_LARGO else 0)
        for flujo, canal in (("redes.yml", "Stories"), ("sports-redes.yml", "Sports")):
            out.append((_mas(h, despues), flujo, f"Copia a Facebook e Instagram ({canal})",
                        f"Copia lo que acaba de salir ({cual} de las {h}) y lo mete en su lista de YouTube"
                        + ("" if h in HORAS_FACEBOOK else "; este no va a Facebook")))
    # las horas que solo tiene Sports: solo su miniatura (no va a Facebook; en su lista lo mete la corrida de las 7)
    for h in [h for h in HORAS_SHORTS_SPORTS if h not in HORAS_SHORTS]:
        for antes in MINIATURA_ANTES_MIN:
            out.append((_mas(h, -antes), "sports-miniaturas.yml", "Miniatura de Sports",
                        f"Pone la miniatura del video que está por salir (el Short de las {h}); una por corrida"))
    out.append((_mas(HORA_COMPILACION, REDES_DESPUES_MIN + 1), "redes.yml", "Copia a Facebook e Instagram (Stories)",
                f"Mete en su lista de YouTube la compilación de las {HORA_COMPILACION} y repasa Instagram"))
    out.append((ANALISIS, "analisis.yml", "Análisis de redes", "Guarda los números del día de YouTube, Facebook e Instagram"))
    return sorted(out, key=lambda e: (e[0], e[1]))


def plan() -> dict[str, list[str]]:
    """{hora: [flujos]} — lo que el Reloj lanza en cada horario."""
    out: dict[str, list[str]] = {}
    for hora, flujo, _, _ in entradas():
        if flujo not in out.setdefault(hora, []):
            out[hora].append(flujo)
    return dict(sorted(out.items()))


ATRASO_MAX_MIN = 20   # un horario que se pasó por menos de esto todavía se lanza; más viejo, lo repara el chequeo


def siguiente(now: datetime | None = None, limite_s: int = 5 * 3600 + 40 * 60,
              desde: datetime | None = None) -> tuple[int, list[str], str, int]:
    """(segundos que faltan, flujos a lanzar, hora, marca). Si falta más de lo que dura una corrida, no lanza nada.

    `desde` es la marca del último horario que el Reloj ya lanzó (se la pasa a su siguiente corrida). Con ella no
    se pierde un horario si la corrida nueva tardó en conseguir máquina: lo que quedó entre `desde` y ahora se
    lanza de inmediato (hasta ATRASO_MAX_MIN de atraso). Sin ella (arranque a mano, respaldo de cada hora o
    chequeo de salud) solo cuenta lo que viene, con 30 s de margen para no repetir el horario recién lanzado."""
    now = now or datetime.now(TZ)
    piso = now + timedelta(seconds=30)
    if desde and now - timedelta(hours=6) <= desde <= now + timedelta(minutes=1):
        piso = max(desde, now - timedelta(minutes=ATRASO_MAX_MIN))
    mejor = None
    for d in (-1, 0, 1):
        for hhmm, flujos in plan().items():
            h, m = map(int, hhmm.split(":"))
            t = (now + timedelta(days=d)).replace(hour=h, minute=m, second=0, microsecond=0)
            if t > piso and (mejor is None or t < mejor[0]):
                mejor = (t, flujos, hhmm)
    secs = max(0, int((mejor[0] - now).total_seconds()))
    if secs > limite_s:      # una corrida de GitHub dura máximo 6 h: si falta más, el Reloj solo se relanza
        return limite_s, [], "", 0
    return secs, mejor[1], mejor[2], int(mejor[0].timestamp())


# ---------------------------------------------------------------- tabla

def _ampm(hhmm: str) -> str:
    h, m = map(int, hhmm.split(":"))
    return f"{(h - 1) % 12 + 1}:{m:02d} {'AM' if h < 12 else 'PM'}"


def tabla() -> str:
    filas = ["| Hora | Qué corre | Qué hace |", "| --- | --- | --- |"]
    vistos: dict[tuple[str, str], list[str]] = {}
    for hora, _, nombre, que in entradas():
        base = re.sub(r" \((Stories|Sports)\)$", "", nombre)
        generico = re.sub(r" \([^)]*de las \d\d:\d\d\)", "", que)
        vistos.setdefault((base, generico), []).append(hora)
    orden = sorted(vistos.items(), key=lambda kv: min(kv[1]))
    for (nombre, que), horas in orden:
        horas = sorted(set(horas))
        filas.append(f"| {', '.join(_ampm(h) for h in horas)} | {nombre} | {que} |")
    return "\n".join(filas)


# ---------------------------------------------------------------- reglas (para que un error no regrese)

MAX_MAQUINAS_LARGO = 14
MAX_MAQUINAS_SHORTS = 17
CON_HORARIO_PROPIO = {"reloj.yml": "respaldo de cada hora: si la cadena del Reloj se rompe, la vuelve a arrancar",
                      "salud.yml": "vigilante independiente: si el Reloj falla, el chequeo todavía corre y lo repara"}
CON_PUSH = {"reloj.yml": "se relanza cuando cambia su propio archivo",
            "sports-calidad.yml": "control de calidad: no publica", "stories-calidad.yml": "control de calidad: no publica",
            "programacion-calidad.yml": "revisa estas reglas: no publica"}


def disparadores(texto: str) -> set[str]:
    """Las llaves del bloque `on:` de un flujo (schedule, push, workflow_dispatch, pull_request…)."""
    out, dentro = set(), False
    for linea in texto.splitlines():
        if re.match(r"^on:\s*(#.*)?$", linea):
            dentro = True
            continue
        if dentro:
            if re.match(r"^\S", linea) and not linea.startswith("#"):
                break
            m = re.match(r"^  ([a-z_]+):", linea)
            if m:
                out.add(m.group(1))
    return out


def errores() -> list[str]:
    err = []
    p = plan()
    horas = sorted(p)
    # 1. cada flujo del plan existe y se puede lanzar a mano (así lo lanza el Reloj)
    for flujo in sorted({f for fs in p.values() for f in fs}):
        ruta = FLUJOS / flujo
        if not ruta.exists():
            err.append(f"El plan lanza «{flujo}», que no existe en .github/workflows/.")
        elif "workflow_dispatch" not in disparadores(ruta.read_text(encoding="utf-8")):
            err.append(f"«{flujo}» no tiene workflow_dispatch: el Reloj no lo puede lanzar.")
    # 2. un solo arrancador: nadie más tiene horario propio ni arranca al subir guiones
    for ruta in sorted(FLUJOS.glob("*.yml")):
        d = disparadores(ruta.read_text(encoding="utf-8"))
        if "schedule" in d and ruta.name not in CON_HORARIO_PROPIO:
            err.append(f"«{ruta.name}» tiene horario propio (schedule). Quítalo y agrégalo a salud/programa.py: el "
                       "horario de GitHub llega horas tarde y duplica lo que el Reloj ya lanzó.")
        if "push" in d and ruta.name not in CON_PUSH:
            err.append(f"«{ruta.name}» arranca con un push. Subir guiones solo llena la cola; la producción la "
                       "arranca el Reloj a su hora (si no, se producen videos de más y se gasta el límite de YouTube).")
    # 2b. un `run:` de un renglón con «: » adentro no es YAML válido: GitHub no puede leer el flujo ni lanzarlo
    for ruta in sorted(FLUJOS.glob("*.yml")):
        for n, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
            m = re.match(r"^\s*(?:- )?run: (?![|>\"'])(.*)", linea)
            if m and ": " in m.group(1).split(" #")[0]:
                err.append(f"«{ruta.name}» renglón {n}: el `run:` lleva «: » y GitHub no puede leer el flujo. Usa `run: >-` "
                           "y pon la orden en el renglón de abajo.")
    # 3. los horarios no se pisan: el Reloj necesita tiempo para lanzar y volver a empezar
    mins = [int(h[:2]) * 60 + int(h[3:]) for h in horas]
    for a, b in zip(mins, mins[1:]):
        if b - a < 5:
            err.append(f"Hay dos horarios a menos de 5 minutos ({a // 60:02d}:{a % 60:02d} y {b // 60:02d}:{b % 60:02d}): "
                       "el Reloj podría saltarse el segundo.")
    # 4. las horas de publicación son las mismas en todos los archivos que las usan
    lista, lista_sp = ",".join(HORAS_SHORTS), ",".join(HORAS_SHORTS_SPORTS)
    donde = {"enty/config.py": rf'"ENTY_SCHEDULE", "{lista}"', "sports/config.py": rf'"SPORTS_SCHEDULE", "{lista_sp}"',
             ".github/workflows/sports-diario.yml": rf"vars\.SPORTS_SCHEDULE \|\| '{lista_sp}'",
             "enty/largo.py": rf'HORA_LARGO = (os\.getenv\("[A-Z_]+", )?"{HORA_LARGO}"',
             "sports/largo.py": rf'HORA_LARGO = (os\.getenv\("[A-Z_]+", )?"{HORA_LARGO}"'}
    for rel, patron in donde.items():
        f = ROOT / rel
        if f.exists() and not re.search(patron, f.read_text(encoding="utf-8")):
            err.append(f"«{rel}» tiene horas de publicación distintas a las de salud/programa.py "
                       f"(Shorts {lista}; Shorts de Sports {lista_sp}; largo {HORA_LARGO}).")
    chequeo = (ROOT / "salud" / "chequeo.py").read_text(encoding="utf-8")
    if chequeo.count(str(HORAS_SHORTS).replace("'", '"')) != 1 or str(HORAS_SHORTS_SPORTS).replace("'", '"') not in chequeo or f'"horas": ["{HORA_LARGO}"]' not in chequeo:
        err.append("salud/chequeo.py revisa horas de publicación distintas a las de salud/programa.py.")
    if chequeo.count(f'"listo_desde": "{LISTO_DESDE}"') != 4:
        err.append(f"salud/chequeo.py debe exigir los videos de hoy desde las {LISTO_DESDE} en sus 4 líneas.")
    # 5. hay chequeo después de producir y antes del primer Short
    if not any(LISTO_DESDE <= h < HORAS_SHORTS[0] for h, _ in SALUD):
        err.append("Falta un chequeo de salud entre el fin de la producción y el primer Short del día.")
    # 6. ni el largo ni los Shorts de Sports acaparan las máquinas (GitHub da 20 a la vez para todo el repositorio)
    for nombre, tope in (("sports-largo.yml", MAX_MAQUINAS_LARGO), ("sports-diario.yml", MAX_MAQUINAS_SHORTS),
                         ("stories-3d.yml", MAX_MAQUINAS_LARGO)):
        ruta = FLUJOS / nombre
        if not ruta.exists():
            continue
        m = re.search(r"^\s+max-parallel:\s*(\d+)", ruta.read_text(encoding="utf-8"), re.M)
        if not m or int(m.group(1)) > tope:
            err.append(f"«{nombre}» debe renderizar con `max-parallel` de {tope} o menos: con más, "
                       "los Shorts, el chequeo y la copia a redes se quedan esperando máquina.")
    return err


def main() -> None:
    ap = argparse.ArgumentParser(prog="salud.programa")
    ap.add_argument("--siguiente", action="store_true")
    ap.add_argument("--desde", default="", help="marca (segundos Unix) del último horario ya lanzado")
    ap.add_argument("--tabla", action="store_true")
    ap.add_argument("--comprobar", action="store_true")
    a = ap.parse_args()
    if a.siguiente:
        desde = datetime.fromtimestamp(int(a.desde), TZ) if a.desde.strip().isdigit() else None
        secs, flujos, hora, marca = siguiente(desde=desde)
        print(f"segundos={secs}\nflujos={' '.join(flujos)}\nhora={hora}\nmarca={marca or ''}")
    elif a.comprobar:
        err = errores()
        for e in err:
            print("✗", e)
        if err:
            sys.exit(1)
        print(f"✓ Programación en orden: {len(plan())} horarios, {sum(len(v) for v in plan().values())} lanzamientos al día.")
    else:
        print(tabla())


if __name__ == "__main__":
    main()
