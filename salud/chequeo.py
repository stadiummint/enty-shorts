"""Chequeo de salud de Enty Stories y Enty Sports: revisa, repara solo lo que puede y avisa solo si hace falta SM.

Corre varias veces al día (lo lanza el Reloj de Enty a las horas de salud/programa.py y, como vigilante
independiente, el reloj de GitHub). No publica nada por sí mismo: para reparar vuelve a lanzar el flujo que
corresponde (producir, copiar a redes, el reloj).

Revisa:
  1. Que el Reloj de Enty siga vivo (si se detuvo, lo arranca) y que la programación se pueda leer.
  2. Que las llaves de YouTube (de cada canal) y de Meta sigan sirviendo y no estén por caducar.
  3. Que cada horario de hoy (Shorts 7:00, 9:00, 11:00, 15:00, 17:00, 19:00, 21:00 y largo 13:00) ya tenga su video programado.
     Si falta y hay guiones en cola, vuelve a lanzar la producción. Si no hay guiones, avisa.
     También la compilación de Stories (18:00), cuando ya hay cuentos suficientes para armarla.
  4. Que YouTube haya aceptado los videos programados (que no estén rechazados ni con error de proceso).
  5. Que lo que ya llegó a su hora esté en Facebook e Instagram. Si no, vuelve a lanzar la copia a redes.
  6. Que haya guiones en cola para los próximos días.

Una alarma conocida se avisa una sola vez: si la llave de Meta no puede publicar, hay un aviso por canal (no uno
por cada video que espera) y no se relanza la copia a redes. Si YouTube alcanzó su límite diario de subidas
(salud/limites.py), no se relanza la producción hasta que pase la pausa. Si Facebook frena por publicar muy seguido,
tampoco se relanza por él durante su pausa; solo se avisa si frena 3 veces seguidas.

Si algo necesita a SM, abre (o actualiza) un issue "Enty necesita tu ayuda" asignado al dueño del repositorio:
GitHub le manda un correo y un aviso en la app. Cuando todo vuelve a estar bien, el issue se cierra solo.

  python -m salud.chequeo              # revisa y repara
  python -m salud.chequeo --solo-ver   # revisa sin lanzar nada ni tocar issues
"""
import argparse
import json
import os
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from . import limites

ROOT = Path(__file__).resolve().parent.parent
TZ = ZoneInfo("America/Mexico_City")
UTC = timezone.utc
GRAPH = "https://graph.facebook.com/v27.0"
ETIQUETA = "salud-enty"
TITULO_ISSUE = "⚠️ Enty necesita tu ayuda"
ISO = "%Y-%m-%dT%H:%M:%SZ"

# Cada línea de producción: qué historial lee, dónde están los guiones, qué flujo la produce, sus horarios
# y a partir de qué hora del día (Ciudad de México) ya deberían estar programados los videos de hoy.
# Las horas son las de salud/programa.py (`python -m salud.programa --comprobar` falla si no coinciden).
# "colchon" es la cola mínima normal: un día de guiones. "tarea" es la tarea programada de Claude que los escribe.
LINEAS = [
    {"nombre": "Enty Stories · Shorts", "canal": "stories", "hist": "data/historial.json", "guiones": "cuentos",
     "flujo": "short-diario.yml", "horas": ["07:00", "09:00", "11:00", "15:00", "17:00", "19:00", "21:00"],
     "listo_desde": "04:45", "colchon": 7, "tarea": "Guiones de Enty Stories"},
    {"nombre": "Enty Stories · video largo", "canal": "stories", "hist": "data/historial_largos.json",
     "guiones": "largos", "flujo": "largo-diario.yml", "horas": ["13:00"],
     "listo_desde": "04:45", "colchon": 1, "tarea": "Guiones de Enty Stories"},
    {"nombre": "Enty Sports · Shorts", "canal": "sports", "hist": "data/sports/historial.json",
     "guiones": "guiones-sports", "flujo": "sports-diario.yml", "horas": ["07:00", "09:00", "11:00", "15:00", "17:00", "19:00", "21:00"],
     "listo_desde": "04:45", "colchon": 7, "tarea": "Guiones de Enty Sports"},
    {"nombre": "Enty Sports · video largo", "canal": "sports", "hist": "data/sports/historial_largos.json",
     "guiones": "largos-sports", "flujo": "sports-largo.yml", "horas": ["13:00"],
     "listo_desde": "04:45", "colchon": 1, "tarea": "Guiones de Enty Sports"},
]


class Reporte:
    def __init__(self) -> None:
        self.ok: list[str] = []
        self.reparado: list[str] = []
        self.alertas: list[str] = []
        self.info: list[str] = []

    def markdown(self) -> str:
        partes = []
        for titulo, items in (("🚨 Necesita tu ayuda", self.alertas), ("🔧 Reparado solo", self.reparado),
                              ("ℹ️ Para saber", self.info), ("✅ Bien", self.ok)):
            if items:
                partes.append(f"### {titulo}\n" + "\n".join(f"- {x}" for x in items))
        return "\n\n".join(partes)


# ---------------------------------------------------------------- utilidades

def leer_json(rel: str, defecto):
    p = ROOT / rel
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else defecto
    except ValueError:
        return defecto


def gh_api(path: str, *args: str) -> dict | list | None:
    r = subprocess.run(["gh", "api", path, *args], capture_output=True, text=True)
    if r.returncode:
        print(f"   gh api {path} falló: {r.stderr.strip()[:300]}")
        return None
    return json.loads(r.stdout) if r.stdout.strip() else {}


def repo() -> str:
    return os.environ.get("GITHUB_REPOSITORY", "stadiummint/enty-shorts")


def flujo_activo(flujo: str) -> bool:
    for estado in ("in_progress", "queued", "waiting", "pending", "requested"):
        res = gh_api(f"repos/{repo()}/actions/workflows/{flujo}/runs?status={estado}&per_page=5")
        if res and res.get("total_count"):
            return True
    return False


def lanzar(flujo: str, rep: Reporte, motivo: str, solo_ver: bool, inputs: dict | None = None) -> bool:
    if flujo_activo(flujo):
        rep.info.append(f"{motivo}: «{flujo}» ya está corriendo, no lo lanzo otra vez.")
        return True
    if solo_ver:
        rep.reparado.append(f"{motivo} → lanzaría «{flujo}» (modo solo ver).")
        return True
    args = ["gh", "workflow", "run", flujo, "-R", repo(), "--ref", "main"]
    for k, v in (inputs or {}).items():
        args += ["-f", f"{k}={v}"]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        rep.alertas.append(f"{motivo}, y no pude lanzar «{flujo}»: {r.stderr.strip()[:200]}")
        return False
    rep.reparado.append(f"{motivo} → lancé «{flujo}».")
    return True


def ahora() -> datetime:
    return datetime.now(UTC)


def local(iso: str) -> str:
    return datetime.strptime(iso, ISO).replace(tzinfo=UTC).astimezone(TZ).strftime("%d/%m %H:%M")


# ---------------------------------------------------------------- 1. reloj

RELEVO_S = 40   # lo que se espera al Reloj antes de darlo por detenido


def reloj_activo() -> bool:
    """El Reloj lanza este chequeo y unos segundos después se relanza a sí mismo: entre una corrida y la siguiente
    GitHub no muestra ninguna. Por eso, antes de darlo por detenido, se vuelve a mirar durante RELEVO_S."""
    fin = time.monotonic() + RELEVO_S
    while not flujo_activo("reloj.yml"):
        if time.monotonic() >= fin:
            return False
        time.sleep(10)
    return True


def revisar_reloj(rep: Reporte, solo_ver: bool) -> None:
    if reloj_activo():
        rep.ok.append("El Reloj de Enty está corriendo.")
    else:
        lanzar("reloj.yml", rep, "El Reloj de Enty se había detenido", solo_ver)
    # El Reloj lee sus horarios de salud/programa.py: si no se puede leer, no lanza nada a su hora.
    try:
        from . import programa
        programa.siguiente()
        rep.ok.append(f"La programación se lee bien ({len(programa.plan())} horarios al día).")
    except Exception as exc:  # noqa: BLE001
        rep.alertas.append(f"La programación (salud/programa.py) tiene un error y el Reloj no puede leerla: "
                           f"{str(exc)[:200]}. Pídele a Claude que la corrija; mientras tanto este chequeo lanza "
                           "la producción que falte.")


# ---------------------------------------------------------------- 2. llaves

def youtube(canal: str):
    """Cliente de YouTube del canal, o None si no hay llaves."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    if canal == "sports":
        tok = os.getenv("SPORTS_GOOGLE_REFRESH_TOKEN")
        cid = os.getenv("SPORTS_GOOGLE_CLIENT_ID") or os.getenv("GOOGLE_CLIENT_ID")
        sec = os.getenv("SPORTS_GOOGLE_CLIENT_SECRET") or os.getenv("GOOGLE_CLIENT_SECRET")
    else:
        tok, cid, sec = (os.getenv(k) for k in ("GOOGLE_REFRESH_TOKEN", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"))
    if not (tok and cid and sec):
        return None
    cred = Credentials(token=None, refresh_token=tok.strip(), client_id=cid.strip(), client_secret=sec.strip(),
                       token_uri="https://oauth2.googleapis.com/token")
    return build("youtube", "v3", credentials=cred, cache_discovery=False)


PERMISOS = {"https://www.googleapis.com/auth/youtube.upload": "subir videos",
            "https://www.googleapis.com/auth/youtube": "programar, poner miniaturas y listas",
            "https://www.googleapis.com/auth/yt-analytics.readonly": "leer retención y fuentes de tráfico"}


def revisar_permisos(yt, nombre: str, rep: Reporte) -> None:
    """Qué permisos tiene la llave (sin publicar nada): Google los dice para el token de acceso de la sesión."""
    import requests

    cred = yt._http.credentials
    try:
        if not cred.token:
            from google.auth.transport.requests import Request
            cred.refresh(Request())
        info = requests.get("https://oauth2.googleapis.com/tokeninfo", params={"access_token": cred.token},
                            timeout=30).json()
    except Exception as exc:  # noqa: BLE001
        rep.info.append(f"No pude leer los permisos de la llave de {nombre}: {str(exc)[:150]}")
        return
    tiene = set(info.get("scope", "").split())
    faltan = [f"{desc} (`{p.rsplit('/', 1)[1]}`)" for p, desc in PERMISOS.items() if p not in tiene]
    if faltan:
        rep.alertas.append(f"A la llave de {nombre} le faltan permisos: {', '.join(faltan)}. Hay que volver a "
                           "autorizarla con los tres permisos del README.")
    else:
        rep.ok.append(f"La llave de {nombre} tiene los permisos para subir, programar y leer Analytics.")


def forma_cliente(cid: str, sec: str) -> str:
    """Cómo se ve lo guardado, sin mostrar ningún valor: largo, espacios y si tiene la forma de un id de cliente."""
    partes = [f"Lo guardado como id tiene {len(cid)} caracteres"]
    if cid != cid.strip() or any(c.isspace() for c in cid):
        partes.append("y tiene espacios o saltos de línea")
    partes.append("y sí termina en .apps.googleusercontent.com" if cid.strip().endswith(".apps.googleusercontent.com")
                  else "y NO termina en .apps.googleusercontent.com (no es un id de cliente)")
    if cid.strip().startswith("GOCSPX-"):
        partes.append("; parece el secreto, no el id")
    partes.append(f"; el secreto tiene {len(sec)} caracteres"
                  + (" y empieza como un secreto de Google." if sec.strip().startswith("GOCSPX-") else
                     " y NO empieza con GOCSPX-."))
    return " ".join(partes)


def revisar_google(canal: str, rep: Reporte) -> object | None:
    nombre = "Enty Sports" if canal == "sports" else "Enty Stories"
    secreto = "SPORTS_GOOGLE_REFRESH_TOKEN" if canal == "sports" else "GOOGLE_REFRESH_TOKEN"
    yt = youtube(canal)
    if yt is None:
        rep.alertas.append(f"Falta la llave de YouTube de {nombre} (secreto `{secreto}`): no se puede subir nada.")
        return None
    try:
        res = yt.channels().list(part="snippet,status", mine=True).execute(num_retries=3)
        item = (res.get("items") or [{}])[0]
        titulo = item.get("snippet", {}).get("title", "?")
        rep.ok.append(f"Llave de YouTube de {nombre} funciona (canal «{titulo}»).")
        if "sports" in titulo.lower() and canal != "sports" or canal == "sports" and "sports" not in titulo.lower():
            rep.alertas.append(f"La llave de {nombre} abre el canal «{titulo}», que no es el suyo: los videos se "
                               f"subirían al canal equivocado. Hay que volver a autorizarla eligiendo {nombre}.")
        revisar_permisos(yt, nombre, rep)
        # Miniaturas propias: YouTube solo las deja poner en canales verificados por teléfono (el mismo
        # requisito que los videos de más de 15 min, que es lo que dice longUploadsStatus).
        if item.get("status", {}).get("longUploadsStatus") not in (None, "allowed"):
            rep.info.append(f"{nombre} aún no está verificado por teléfono "
                            f"(longUploadsStatus={item['status']['longUploadsStatus']}): YouTube no acepta miniaturas "
                            "propias. Se verifica en youtube.com/verify con la cuenta del canal.")
        return yt
    except Exception as exc:  # noqa: BLE001
        txt = str(exc)
        if "invalid_client" in txt:
            pref = "SPORTS_" if canal == "sports" else ""
            rep.alertas.append(
                f"Google no reconoce el cliente de {nombre} (`invalid_client`): el secreto `{pref}GOOGLE_CLIENT_ID` "
                f"no es el id de un cliente que exista (o `{pref}GOOGLE_CLIENT_SECRET` no es el suyo). Hay que "
                "copiar de nuevo los dos valores del cliente con el que se sacó el token, sin espacios ni comillas. "
                + forma_cliente(os.getenv(f"{pref}GOOGLE_CLIENT_ID") or "", os.getenv(f"{pref}GOOGLE_CLIENT_SECRET") or ""))
        elif "invalid_grant" in txt or "RefreshError" in type(exc).__name__:
            rep.alertas.append(
                f"La conexión de {nombre} con YouTube caducó o fue revocada (`invalid_grant`). Hay que volver a "
                f"autorizarla: README → «Conexión con YouTube», paso 5, y guardar el token nuevo en el secreto "
                f"`{secreto}`. Revisa también que la app de Google esté «En producción» (si está en «Prueba», "
                "caduca cada 7 días).")
        elif "quota" in txt.lower():
            rep.info.append(f"La cuota de YouTube de {nombre} está agotada por hoy (se reinicia a la 1-2 am).")
            return yt
        else:
            rep.info.append(f"No pude revisar la llave de YouTube de {nombre}: {txt[:200]}")
            return yt
    return None


def _acceso_pagina(tok: str, page_id: str) -> str | None:
    """Prueba lo mismo que hace la copia a redes: actuar como la página. Devuelve el error o None si sirve."""
    me = requests.get(f"{GRAPH}/me", params={"fields": "id", "access_token": tok}, timeout=60).json()
    if me.get("id") == page_id:
        return None
    r = requests.get(f"{GRAPH}/{page_id}", params={"fields": "access_token", "access_token": tok}, timeout=60).json()
    if r.get("access_token"):
        return None
    return " ".join((r.get("error", {}).get("message") or me.get("error", {}).get("message")
                     or "no da el token de la página").split())


def revisar_meta(env: str, nombre: str, rep: Reporte, obligatorio: bool, page_id: str = "") -> bool:
    """Devuelve False si se sabe que la llave no puede publicar (entonces no tiene caso relanzar la copia a redes)."""
    tok = (os.getenv(env) or "").strip().strip('"').strip("'")
    if tok.startswith("{"):
        try:
            tok = json.loads(tok).get("access_token", "")
        except ValueError:
            pass
    if not tok:
        (rep.alertas if obligatorio else rep.info).append(
            f"No está el token de Meta de {nombre} (secreto `{env}`): no se copia a Facebook/Instagram.")
        return False
    try:
        d = requests.get(f"{GRAPH}/debug_token", params={"input_token": tok, "access_token": tok},
                         timeout=60).json().get("data", {})
    except Exception as exc:  # noqa: BLE001
        rep.info.append(f"No pude revisar el token de Meta de {nombre}: {exc}")
        return True
    if not d.get("is_valid"):
        msg = d.get("error", {}).get("message", "no es válido")
        rep.alertas.append(
            f"El token de Meta de {nombre} ya no sirve ({msg}). Saca uno nuevo de página en el Explorador de la "
            f"API Graph y guárdalo en el secreto `{env}` (README → «Facebook e Instagram»).")
        return False
    # Un token puede seguir «válido» y aun así haber perdido los permisos de la página (pasó el 17/12).
    if page_id:
        try:
            err = _acceso_pagina(tok, page_id)
        except Exception as exc:  # noqa: BLE001
            err = None
            rep.info.append(f"No pude probar el acceso a la página de {nombre}: {exc}")
        if err:
            rep.alertas.append(
                f"El token de Meta de {nombre} ya no puede publicar en la página ({err}). Vuelve a generarlo en el "
                f"Explorador de la API Graph con los permisos de páginas e Instagram y guárdalo en `{env}` "
                f"(README → «Facebook e Instagram»).")
            return False
    lim = ahora() + timedelta(days=10)
    exp = d.get("expires_at") or 0
    datos = d.get("data_access_expires_at") or 0
    if exp and datetime.fromtimestamp(exp, UTC) < lim:
        rep.alertas.append(
            f"El token de Meta de {nombre} caduca el {datetime.fromtimestamp(exp, TZ):%d/%m}. Cámbialo por el "
            f"token de la página que no caduca (secreto `{env}`).")
    elif datos and datetime.fromtimestamp(datos, UTC) < lim:
        rep.alertas.append(
            f"Meta pide renovar el permiso de datos de {nombre} antes del {datetime.fromtimestamp(datos, TZ):%d/%m}: "
            f"abre el Explorador de la API Graph con tu cuenta, vuelve a generar el token de la página y guárdalo "
            f"en `{env}`.")
    else:
        rep.ok.append(f"Token de Meta de {nombre} válido ({'no caduca' if not exp else 'caduca ' + datetime.fromtimestamp(exp, TZ).strftime('%d/%m')}).")
    return True


# ---------------------------------------------------------------- 3 y 6. horarios y cola de guiones

def pendientes(linea: dict, hist: list[dict]) -> int:
    hechos = {h.get("slug") for h in hist if h.get("youtube_id")}
    n = 0
    for p in sorted((ROOT / linea["guiones"]).glob("*.json")):
        try:
            slug = json.loads(p.read_text(encoding="utf-8")).get("slug")
        except ValueError:
            continue
        n += bool(slug) and slug not in hechos
    return n


def horarios_de_hoy(linea: dict, now: datetime) -> list[str]:
    hoy = now.astimezone(TZ).date()
    out = []
    for hhmm in linea["horas"]:
        h, m = map(int, hhmm.split(":"))
        t = datetime(hoy.year, hoy.month, hoy.day, h, m, tzinfo=TZ)
        if t > now + timedelta(minutes=35):  # el que ya casi sale no se puede volver a programar
            out.append(t.astimezone(UTC).strftime(ISO))
    return out


def revisar_horarios(linea: dict, rep: Reporte, solo_ver: bool) -> None:
    now = ahora()
    hist = leer_json(linea["hist"], [])
    cola = pendientes(linea, hist)
    h, m = map(int, linea["listo_desde"].split(":"))
    loc = now.astimezone(TZ)
    if (loc.hour, loc.minute) < (h, m):
        rep.ok.append(f"{linea['nombre']}: todavía es temprano para revisar los horarios de hoy ({cola} guion(es) en cola).")
        return
    programados = {e.get("publicar_en") for e in hist if e.get("youtube_id")}
    faltan = [t for t in horarios_de_hoy(linea, now) if t not in programados]
    if not faltan:
        rep.ok.append(f"{linea['nombre']}: los horarios de hoy ya tienen video · {cola} guion(es) en cola.")
    elif cola:
        motivo = f"{linea['nombre']}: faltaba video para {', '.join(local(t) for t in faltan)}"
        fin = limites.hasta(linea["canal"])
        if fin:   # YouTube alcanzó su límite diario de subidas: relanzar ahora sería producir en vano
            rep.info.append(f"{motivo}, pero YouTube alcanzó el límite diario de subidas de este canal. No lanzo la "
                            f"producción hasta las {fin.astimezone(TZ):%H:%M}; el siguiente chequeo la retoma.")
        else:
            lanzar(linea["flujo"], rep, motivo, solo_ver)
        urgentes = [t for t in faltan if datetime.strptime(t, ISO).replace(tzinfo=UTC) < now + timedelta(minutes=75)]
        if urgentes:
            rep.alertas.append(f"{linea['nombre']}: el video de las {', '.join(local(t) for t in urgentes)} no está "
                               "listo y quizá no alcance a salir a su hora ("
                               + ("YouTube alcanzó el límite diario de subidas del canal; para subirlo, activa las "
                                  "funciones avanzadas del canal en YouTube Studio o espera a que pase el límite"
                                  if fin else "ya lancé la producción; si sale, se programa en el siguiente horario libre")
                               + ").")
    else:
        rep.alertas.append(
            f"{linea['nombre']}: no hay guiones en cola y falta video para {', '.join(local(t) for t in faltan)}. "
            f"La tarea programada de Claude «{linea['tarea']}» no escribió los guiones; ábrela en Claude y pulsa "
            "«Ejecutar ahora».")
    if cola < linea["colchon"] and not faltan:
        rep.info.append(f"{linea['nombre']}: quedan {cola} guion(es) en cola (lo normal es {linea['colchon']} o más).")


# ---------------------------------------------------------------- 3b. compilación de Stories

COMPILACION = {"nombre": "Enty Stories · compilación", "canal": "stories", "flujo": "compilacion.yml",
               "hist": "data/historial_largos.json", "cuentos": "data/historial.json"}
MARGEN_COMPILACION_MIN = 90   # el tope de tiempo del flujo: con menos margen ya no alcanza a salir hoy


def revisar_compilacion(rep: Reporte, solo_ver: bool) -> None:
    """La compilación se arma una vez al día. Si a esa hora el canal está en pausa por el límite de subidas de
    YouTube, la corrida termina sin hacer nada y nadie más la lanza: aquí se retoma cuando pasa la pausa."""
    from . import programa
    c, now = COMPILACION, ahora()
    loc = now.astimezone(TZ)
    if loc.strftime("%H:%M") < programa.LISTO_DESDE:
        return
    h, m = map(int, programa.HORA_COMPILACION.split(":"))
    sale = loc.replace(hour=h, minute=m, second=0, microsecond=0)
    if sale < now + timedelta(minutes=MARGEN_COMPILACION_MIN):
        return
    hoy, iso = loc.date().isoformat(), sale.astimezone(UTC).strftime(ISO)
    if any(e.get("compilacion") and (e.get("publicar_en") == iso or e.get("date") == hoy)
           for e in leer_json(c["hist"], [])):
        rep.ok.append(f"{c['nombre']}: la de hoy ya está programada.")
        return
    if len(programa.cuentos_para_compilar(leer_json(c["cuentos"], []), now)) < programa.MIN_CUENTOS_COMPILACION:
        return   # todavía no empieza: no hay nada que retomar ni que decir
    motivo = f"{c['nombre']}: faltaba la de hoy ({programa.HORA_COMPILACION})"
    fin = limites.hasta(c["canal"])
    if fin:
        rep.info.append(f"{motivo}, pero YouTube alcanzó el límite diario de subidas de este canal. No la lanzo "
                        f"hasta las {fin.astimezone(TZ):%H:%M}; el siguiente chequeo la retoma.")
    else:
        lanzar(c["flujo"], rep, motivo, solo_ver)


# ---------------------------------------------------------------- 4. estado en YouTube

def revisar_youtube(linea: dict, yt, rep: Reporte) -> None:
    if yt is None:
        return
    now = ahora()
    desde, hasta = (now - timedelta(hours=30)).strftime(ISO), (now + timedelta(hours=40)).strftime(ISO)
    hist = [e for e in leer_json(linea["hist"], []) if e.get("youtube_id") and desde <= (e.get("publicar_en") or "") <= hasta]
    if not hist:
        return
    try:
        items = {}
        ids = [e["youtube_id"] for e in hist]
        for i in range(0, len(ids), 50):
            res = yt.videos().list(part="status,processingDetails", id=",".join(ids[i:i + 50])).execute(num_retries=3)
            items.update({it["id"]: it for it in res.get("items", [])})
    except Exception as exc:  # noqa: BLE001
        rep.info.append(f"{linea['nombre']}: no pude consultar YouTube ({str(exc)[:150]}).")
        return
    malos = 0
    for e in hist:
        it = items.get(e["youtube_id"])
        cuando = local(e["publicar_en"])
        if not it:
            rep.info.append(f"{linea['nombre']}: «{e.get('title_es', e['slug'])}» ({cuando}) ya no está en YouTube "
                            "(¿lo borraste tú?).")
            continue
        st = it.get("status", {})
        if st.get("uploadStatus") in ("failed", "rejected"):
            malos += 1
            rep.alertas.append(
                f"{linea['nombre']}: YouTube {('rechazó' if st['uploadStatus'] == 'rejected' else 'no pudo procesar')} "
                f"«{e.get('title_es', e['slug'])}» ({cuando}): {st.get('rejectionReason') or st.get('failureReason') or ''}. "
                f"Revísalo en https://studio.youtube.com/video/{e['youtube_id']}/edit")
            continue
        salio = e["publicar_en"] <= now.strftime(ISO)
        if salio and st.get("privacyStatus") != "public" and e["publicar_en"] <= (now - timedelta(minutes=20)).strftime(ISO):
            if not st.get("publishAt"):
                rep.info.append(f"{linea['nombre']}: «{e.get('title_es', e['slug'])}» ({cuando}) sigue en "
                                f"{st.get('privacyStatus')} y sin programar (si lo quitaste tú, todo bien).")
            elif st["publishAt"] > now.strftime(ISO):
                rep.info.append(f"{linea['nombre']}: «{e.get('title_es', e['slug'])}» se reprogramó para "
                                f"{local(st['publishAt'][:19] + 'Z')}.")
            else:
                malos += 1
                rep.alertas.append(
                    f"{linea['nombre']}: «{e.get('title_es', e['slug'])}» debía salir el {cuando} y YouTube lo dejó en "
                    f"privado. Ábrelo en Studio y ponlo en público: https://studio.youtube.com/video/{e['youtube_id']}/edit "
                    "(si pasa con todos, YouTube todavía no aprueba la auditoría de la app).")
        elif not salio and st.get("privacyStatus") == "private" and not st.get("publishAt"):
            rep.info.append(f"{linea['nombre']}: «{e.get('title_es', e['slug'])}» ({cuando}) está en privado sin "
                            "programar (si lo quitaste tú, todo bien).")
    if not malos:
        rep.ok.append(f"{linea['nombre']}: YouTube tiene bien los {len(hist)} video(s) de ayer, hoy y mañana.")


# ---------------------------------------------------------------- 5. Facebook e Instagram

def revisar_redes(rep: Reporte, solo_ver: bool, meta_ok: dict[str, bool] | None = None) -> None:
    """meta_ok dice, por canal, si la llave de Meta puede publicar. Si no puede, ya hay UNA alerta de la llave:
    aquí no se relanza la copia ni se avisa video por video (el 19 dic eso fueron 64 corridas fallidas y 19 avisos)."""
    meta_ok = meta_ok or {}
    now = ahora()
    reciente = (now - timedelta(hours=30)).strftime(ISO)
    ya = (now - timedelta(minutes=20)).strftime(ISO)
    tarde = (now - timedelta(hours=3)).strftime(ISO)

    def huecos(entradas, falta):
        pend = [e for e in entradas if reciente <= (e.get("publicar_en") or "") <= ya and falta(e)]
        return pend, [e for e in pend if e["publicar_en"] <= tarde]

    def freno(canal, nombre, sin_fb):
        """Facebook frenó por publicar muy seguido: los videos esperan en fila, no es algo que SM tenga que arreglar."""
        veces, n = limites.freno_facebook(canal), len(sin_fb)
        if not (n and limites.facebook_en_fila(canal)):
            return
        rep.info.append(f"{nombre}: Facebook frenó las copias por publicar muy seguido; {n} video(s) de las últimas 30 h "
                        "esperan y salen solos, de 2 en 2. " + limites.texto_pausa_facebook(canal))
        if veces >= 3:
            rep.alertas.append(f"{nombre}: Facebook lleva {veces} intentos seguidos sin dejar publicar en la página. Mira "
                               "en Meta Business Suite si la página tiene una restricción.")

    # Stories: los ids de Facebook e Instagram se guardan en el mismo historial
    hay_meta = bool(os.getenv("META_PAGE_TOKEN"))
    if hay_meta:
        cortos = leer_json("data/historial.json", [])
        largos = leer_json("data/historial_largos.json", [])
        frenado = limites.facebook_en_fila("stories")
        pausa = limites.hasta_facebook("stories")    # en pausa no se relanza por Facebook, solo por Instagram
        p1, t1 = huecos(cortos, lambda e: not e.get("instagram_id") or not (e.get("facebook_id") or pausa))
        p2, t2 = huecos(largos, lambda e: not (e.get("facebook_id") or pausa))
        sin_fb = huecos(cortos + largos, lambda e: not e.get("facebook_id"))[0]
        if (p1 or p2) and meta_ok.get("stories") is False:
            rep.info.append(f"Enty Stories: {len(p1) + len(p2)} video(s) de las últimas 30 h esperan la llave nueva de "
                            "Meta para copiarse a Facebook/Instagram. Salen solos al guardarla.")
            p1 = p2 = t1 = t2 = sin_fb = []
            hay_meta = False
        freno("stories", "Enty Stories", sin_fb)
        if p1 or p2:
            lanzar("redes.yml", rep, f"Enty Stories: {len(p1) + len(p2)} video(s) ya salieron en YouTube y faltan en "
                                     "Facebook/Instagram", solo_ver)
        for e in t1 + t2:
            redes = [n for n, k in (("Facebook", "facebook_id"), ("Instagram", "instagram_id"))
                     if not e.get(k) and (not frenado if k == "facebook_id" else e in t1)]
            if not redes:
                continue
            rep.alertas.append(f"Enty Stories: «{e.get('title_es', e['slug'])}» ({local(e['publicar_en'])}) lleva más de "
                               f"3 h sin poder subirse a {' ni '.join(redes)}. Mira el último «Stories · Copiar a "
                               "Facebook e Instagram» en Actions.")
        if hay_meta and not (p1 or p2 or sin_fb):
            rep.ok.append("Enty Stories: todo lo que ya salió está en Facebook e Instagram.")

    # Sports: los ids se guardan aparte en data/sports/redes.json
    if os.getenv("SPORTS_META_PAGE_TOKEN"):
        st = leer_json("data/sports/redes.json", {})
        con_ig = bool(os.getenv("SPORTS_META_IG_USER_ID"))
        cortos = leer_json("data/sports/historial.json", [])
        largos = leer_json("data/sports/historial_largos.json", [])
        frenado = limites.facebook_en_fila("sports")
        pausa = limites.hasta_facebook("sports")
        sin_ig = lambda e: con_ig and not st.get(e["slug"], {}).get("instagram_id")  # noqa: E731
        p1, t1 = huecos(cortos, lambda e: sin_ig(e) or not (st.get(e["slug"], {}).get("facebook_id") or pausa))
        p2, t2 = huecos(largos, lambda e: not (st.get(e["slug"], {}).get("facebook_id") or pausa))
        sin_fb = huecos(cortos + largos, lambda e: not st.get(e["slug"], {}).get("facebook_id"))[0]
        espera_llave = bool(p1 or p2) and meta_ok.get("sports") is False
        if espera_llave:
            rep.info.append(f"Enty Sports: {len(p1) + len(p2)} video(s) de las últimas 30 h esperan la llave nueva de "
                            "Meta para copiarse a Facebook/Instagram. Salen solos al guardarla.")
            p1 = p2 = t1 = t2 = sin_fb = []
        freno("sports", "Enty Sports", sin_fb)
        if p1 or p2:
            lanzar("sports-redes.yml", rep, f"Enty Sports: {len(p1) + len(p2)} video(s) ya salieron en YouTube y "
                                            "faltan en Facebook/Instagram", solo_ver)
        for e in [x for x in t1 if not frenado or sin_ig(x)] + ([] if frenado else t2):
            rep.alertas.append(f"Enty Sports: «{e.get('title_es', e['slug'])}» ({local(e['publicar_en'])}) lleva más de "
                               "3 h sin poder subirse a Facebook/Instagram. Mira el último «Sports · Copiar a "
                               "Facebook e Instagram» en Actions.")
        if not (p1 or p2 or sin_fb) and not espera_llave:
            rep.ok.append("Enty Sports: todo lo que ya salió está en Facebook.")


# ---------------------------------------------------------------- avisos

def avisar(rep: Reporte, solo_ver: bool) -> None:
    abiertos = gh_api(f"repos/{repo()}/issues?labels={ETIQUETA}&state=open&per_page=5") or []
    issue = abiertos[0] if abiertos else None
    if solo_ver:
        return
    if rep.alertas:
        cuerpo = ("Hola 👋 El chequeo automático encontró algo que no puedo arreglar solo:\n\n"
                  + "\n".join(f"- [ ] {a}" for a in rep.alertas)
                  + "\n\nCuando lo arregles no tienes que hacer nada más: en el siguiente chequeo este aviso se "
                    "cierra solo.\n\n<details><summary>Reporte completo</summary>\n\n" + rep.markdown() + "\n</details>")
        if not issue:
            subprocess.run(["gh", "label", "create", ETIQUETA, "-R", repo(), "--color", "E11D48",
                            "--description", "Avisos del chequeo de salud de Enty"], capture_output=True)
            dueno = os.getenv("GITHUB_REPOSITORY_OWNER", repo().split("/")[0])
            subprocess.run(["gh", "issue", "create", "-R", repo(), "--title", TITULO_ISSUE, "--body", cuerpo,
                            "--label", ETIQUETA, "--assignee", dueno], check=False)
            print("Abrí un aviso para SM.")
        else:
            previas = issue.get("body") or ""
            nuevas = [a for a in rep.alertas if a not in previas]
            subprocess.run(["gh", "issue", "edit", str(issue["number"]), "-R", repo(), "--body", cuerpo], check=False)
            if nuevas:  # solo se comenta (y llega aviso) si hay algo nuevo
                subprocess.run(["gh", "issue", "comment", str(issue["number"]), "-R", repo(), "--body",
                                "Algo nuevo:\n\n" + "\n".join(f"- {a}" for a in nuevas)], check=False)
    elif issue:
        subprocess.run(["gh", "issue", "close", str(issue["number"]), "-R", repo(), "--comment",
                        "✅ Todo volvió a la normalidad. Cierro el aviso."], check=False)
        print("Todo bien otra vez: cerré el aviso.")


def main() -> None:
    ap = argparse.ArgumentParser(prog="salud.chequeo")
    ap.add_argument("--solo-ver", action="store_true", help="no lanza flujos ni abre avisos")
    a = ap.parse_args()
    rep = Reporte()

    revisar_reloj(rep, a.solo_ver)
    yts = {c: revisar_google(c, rep) for c in ("stories", "sports")}
    meta_ok = {
        "stories": revisar_meta("META_PAGE_TOKEN", "Enty Stories", rep, obligatorio=True,
                                page_id=os.getenv("META_PAGE_ID") or "1480647461804664"),
        "sports": revisar_meta("SPORTS_META_PAGE_TOKEN", "Enty Sports", rep, obligatorio=False,
                               page_id=os.getenv("SPORTS_META_PAGE_ID") or "1505959255937461"),
    }
    for linea in LINEAS:
        try:
            revisar_horarios(linea, rep, a.solo_ver)
            revisar_youtube(linea, yts.get(linea["canal"]), rep)
        except Exception as exc:  # noqa: BLE001 — un error del chequeo no debe tapar lo demás
            rep.info.append(f"{linea['nombre']}: el chequeo tuvo un error ({exc}).")
    try:
        revisar_compilacion(rep, a.solo_ver)
    except Exception as exc:  # noqa: BLE001
        rep.info.append(f"Compilación: el chequeo tuvo un error ({exc}).")
    try:
        revisar_redes(rep, a.solo_ver, meta_ok)
    except Exception as exc:  # noqa: BLE001
        rep.info.append(f"Redes: el chequeo tuvo un error ({exc}).")

    md = f"## Chequeo de Enty · {ahora().astimezone(TZ):%d/%m %H:%M} (Ciudad de México)\n\n" + rep.markdown()
    print(md)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(md + "\n")
    avisar(rep, a.solo_ver)


if __name__ == "__main__":
    main()
