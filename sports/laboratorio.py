"""Laboratorio de arranque de Enty Sports (SM, 29 dic; opción 1 del análisis del 28 dic).

Cada día la mitad de los Shorts sale como dice la guía (control) y la otra mitad con el cambio de la semana
(variante). Las dos mitades se turnan por horario y por día, para que ninguna se quede siempre con las mejores horas,
y cada noche el reporte de números (`python -m sports.analisis`) arma la tabla de cómo va cada una.

  python -m sports.laboratorio          qué prueba corre, cuál sigue y qué guiones de la cola no traen su variante
  python -m sports --guion guiones-sports/090-x.json --variante afirma --no-publish     cómo queda con su variante

El calendario está en data/sports/laboratorio.json (fechas de publicación, en hora de Ciudad de México). La variante
de cada guion va en su propio archivo, en `variantes` (GUIONISTA-SPORTS.md, «Laboratorio de arranque»). Nada de esto
detiene ni retrasa una publicación: si el calendario o la variante fallan, el Short sale como está escrito.
"""
import copy
import json
import statistics
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from . import config

CALENDARIO = config.DATA / "laboratorio.json"
CAMPOS = ("narration_es", "narration_en", "visual", "dibujo", "sonido")   # lo que una variante puede cambiar de una escena
# Cuándo gana una mitad (umbrales del análisis del 28 dic; YouTube no publica los suyos): un Short arriba de 3,000
# vistas, o 65 % de vistas que cuentan con 75 % del video visto.
UMBRAL_VISTAS, UMBRAL_CUENTAN, UMBRAL_VISTO = 3000, 65.0, 75.0
HORA_LECTURA = "T03:10:00Z"   # los archivos de antes del 30 dic no dicen a qué hora se leyeron: analisis.yml corre a las 9:10 PM


# ---------------------------------------------------------------- calendario y turnos

def pruebas() -> list[dict]:
    try:
        return list(json.loads(CALENDARIO.read_text(encoding="utf-8")).get("pruebas", []))
    except (OSError, ValueError, AttributeError):
        return []


def prueba_del(dia: date) -> dict | None:
    """La prueba que corre ese día (fecha de publicación en Ciudad de México), o None."""
    for p in pruebas():
        try:
            if date.fromisoformat(p["desde"]) <= dia <= date.fromisoformat(p["hasta"]):
                return p
        except (KeyError, TypeError, ValueError):
            continue
    return None


def _utc(cuando: str) -> datetime:
    return datetime.fromisoformat(cuando.replace("Z", "+00:00"))


def _local(cuando: str) -> datetime:
    return _utc(cuando).astimezone(ZoneInfo(config.TIMEZONE))


def brazo(cuando: str) -> str:
    """A cuál mitad le toca ese horario de publicación: «variante» o «control». Se turnan por horario y por día:
    quien hoy sale a las 7 AM con el cambio, mañana a esa hora sale sin él. Cada día quedan cuatro y cuatro."""
    local = _local(cuando)
    hora = f"{local:%H:%M}"
    turno = config.SCHEDULE.index(hora) if hora in config.SCHEDULE else local.hour
    return "variante" if (turno + local.toordinal()) % 2 == 0 else "control"


# ---------------------------------------------------------------- la variante de un guion

def _afirma(g: dict, v: dict, nuevo: dict) -> list[str]:
    """«Apertura que afirma»: la escena 1 dice el dato sin preguntar; todo lo demás queda igual y dura lo mismo."""
    errs = []
    if set(v["scenes"]) != {"1"}:
        errs.append("la apertura que afirma solo cambia la escena 1")
    antes, ahora = g["scenes"][0], nuevo["scenes"][0]
    for k in ("narration_es", "narration_en"):
        if ahora.get(k) == antes.get(k):
            errs.append(f"la escena 1 tiene que cambiar en español y en inglés (falta `{k}`)")
        if "?" in str(ahora.get(k, "")) or "¿" in str(ahora.get(k, "")):
            errs.append(f"la escena 1 afirma: no lleva pregunta (`{k}`)")
    for k in ("narration_es", "narration_en"):      # cada escena dura lo que dura la más larga de sus dos voces
        dif = len(str(ahora.get(k, "")).split()) - len(str(antes.get(k, "")).split())
        if abs(dif) > 3:
            errs.append(f"la escena 1 cambia {dif:+d} palabras en `{k}`: para comparar solo la apertura debe durar "
                        "lo mismo (3 palabras de diferencia como máximo)")
    return errs


REGLAS = {"afirma": _afirma}    # lo que cada prueba le exige a su variante, además de las reglas de cualquier escena


def _con(g: dict, v: dict) -> dict:
    nuevo = copy.deepcopy({k: x for k, x in g.items() if k != "variantes"})
    for k, cambios in v["scenes"].items():
        nuevo["scenes"][int(k) - 1].update(copy.deepcopy(cambios))
    return nuevo


def errores_variante(g: dict, pid: str) -> list[str]:
    """Por qué la variante `pid` de un guion no se puede usar (lista vacía si está bien)."""
    todas = g.get("variantes")
    v = todas.get(pid) if isinstance(todas, dict) else None
    if not isinstance(v, dict) or not isinstance(v.get("scenes"), dict) or not v["scenes"]:
        return [f"el guion no trae la variante «{pid}» con sus `scenes`"]
    errs = []
    if set(v) - {"scenes"}:
        errs.append("una variante solo lleva `scenes`")
    n = len(g.get("scenes", []))
    for k, cambios in v["scenes"].items():
        if not (str(k).isdigit() and 1 <= int(k) <= n):
            errs.append(f"la escena «{k}» no existe (el guion tiene {n})")
        elif not isinstance(cambios, dict) or not cambios:
            errs.append(f"escena {k}: no dice qué cambia")
        elif set(cambios) - set(CAMPOS):
            errs.append(f"escena {k}: no se puede cambiar {', '.join(sorted(set(cambios) - set(CAMPOS)))} "
                        f"(solo {', '.join(CAMPOS)})")
    if errs:
        return errs
    from .guion import check_scenes

    nuevo = _con(g, v)
    errs += check_scenes(nuevo["scenes"])
    palabras = sum(len(str(sc.get("narration_es", "")).split()) for sc in nuevo["scenes"])
    if not 55 <= palabras <= 115:
        errs.append(f"con la variante, la narración en español queda en {palabras} palabras; deben ser de 55 a 115")
    if pid in REGLAS:
        errs += REGLAS[pid](g, v, nuevo)
    return errs


def aplicar(g: dict, pid: str) -> dict | None:
    """El guion como sale con su variante `pid`, o None si no la trae o está mal escrita. No toca el original."""
    if errores_variante(g, pid):
        return None
    return _con(g, g["variantes"][pid])


# ---------------------------------------------------------------- qué sale en cada horario

def _decidir(g: dict, cuando: str | None) -> tuple[dict, dict | None]:
    if not cuando:
        return g, None
    prueba = prueba_del(_local(cuando).date())
    if not prueba:
        return g, None
    marca = {"prueba": prueba["id"], "brazo": brazo(cuando)}
    if marca["brazo"] == "control":
        return g, marca
    v = aplicar(g, prueba["id"])
    if v is None:
        return g, {**marca, "brazo": "control", "sin_variante": True}
    return v, marca


def decidir(g: dict, cuando: str | None) -> tuple[dict, dict | None]:
    """El guion como va a salir en ese horario y la marca que se anota en el historial (None si ese día no hay
    prueba). Si al guion le toca variante y no la trae, sale como está escrito y la marca lo dice. El laboratorio
    nunca detiene una publicación: ante cualquier error, el Short sale como está escrito y sin marca."""
    try:
        return _decidir(g, cuando)
    except Exception as exc:  # noqa: BLE001
        print(f"   (laboratorio: {str(exc)[:200]}; sale como está escrito)", flush=True)
        return g, None


def del_plan(g: dict, plan: dict) -> dict:
    """El guion tal como se grabó en la preparación: las voces mandan, y el video y los subtítulos las siguen."""
    marca = plan.get("laboratorio") or {}
    if marca.get("brazo") != "variante":
        return g
    v = aplicar(g, marca.get("prueba"))
    if v is None:
        raise ValueError(f"«{g.get('slug')}»: las voces se grabaron con la variante «{marca.get('prueba')}» y el guion "
                         "ya no la trae; producirlo dejaría la voz diciendo una cosa y los subtítulos otra")
    return v


def para_producir(g: dict, cuando: str | None, forzar: str | None = None) -> tuple[dict, dict | None]:
    """El guion como se va a producir y su marca para el historial. Si las voces ya se grabaron, manda lo que se
    decidió entonces; si no, se decide con el horario previsto. `forzar` es para revisar una variante en local."""
    plan = config.OUT / "prep" / g["slug"] / "plan.json"
    if plan.exists():
        datos = json.loads(plan.read_text(encoding="utf-8"))
        return del_plan(g, datos), datos.get("laboratorio") or None
    if forzar:
        v = aplicar(g, forzar)
        if v is None:
            raise ValueError(f"«{g.get('slug')}»: " + "; ".join(errores_variante(g, forzar)))
        return v, {"prueba": forzar, "brazo": "variante"}
    return decidir(g, cuando)


def faltan(cola: list[tuple[dict, str]], hoy: date, por_dia: int | None = None) -> dict[str, list[tuple[str, str]]]:
    """Por prueba que no ha terminado, los guiones de la cola (en orden, con su nombre de archivo) que saldrán en sus
    fechas y no traen la variante: nombre y día en que se espera que salgan. La cola sale a partir de mañana, `por_dia`
    cada día, y se cuenta un día de margen antes y después de la prueba por si se adelanta o se atrasa."""
    por_dia = por_dia or config.MAX_DIARIO
    out: dict[str, list[tuple[str, str]]] = {}
    for p in pruebas():
        try:
            desde = date.fromisoformat(p["desde"]) - timedelta(days=1)
            hasta = date.fromisoformat(p["hasta"]) + timedelta(days=1)
        except (KeyError, TypeError, ValueError):
            continue
        if hasta < hoy:
            continue
        out[p["id"]] = []
        for k, (g, nombre) in enumerate(cola):
            dia = hoy + timedelta(days=1 + k // por_dia)
            if desde <= dia <= hasta and aplicar(g, p["id"]) is None:
                out[p["id"]].append((nombre, dia.isoformat()))
    return out


# ---------------------------------------------------------------- la tabla de cada noche

def vistas_24h(publicar_en: str, lecturas: list[tuple[str, int]]) -> int | None:
    """Las vistas que llevaba el Short 24 horas después de publicarse, sacadas entre las dos lecturas que rodean ese
    momento (las lecturas son una por noche; al publicarse llevaba cero). None si aún no cumple 24 horas leídas."""
    pub = _utc(publicar_en)
    meta = pub + timedelta(hours=24)
    puntos = [(pub, 0)] + sorted((_utc(t), v) for t, v in lecturas if _utc(t) > pub)
    for (t0, v0), (t1, v1) in zip(puntos, puntos[1:]):
        if t0 <= meta <= t1:
            return round(v0 + (v1 - v0) * ((meta - t0) / (t1 - t0)))
    return None


def lecturas(carpeta: Path, hoy: dict, slugs: set[str], desde: str | None = None) -> dict[str, list[tuple[str, int]]]:
    """Las vistas de cada Short en cada lectura nocturna: las de los archivos ya guardados en `carpeta` (desde la
    fecha `desde`) más la del reporte de hoy, que todavía está en memoria."""
    reportes = []
    for archivo in sorted(Path(carpeta).glob("*.json")):
        if archivo.stem == hoy.get("fecha") or (desde and archivo.stem < desde):
            continue
        try:
            reportes.append(json.loads(archivo.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    out: dict[str, list[tuple[str, int]]] = {}
    for rep in reportes + [hoy]:
        cuando = rep.get("leido_en") or f"{rep.get('fecha')}{HORA_LECTURA}"
        for fila in rep.get("videos", []):
            vistas = (fila.get("youtube") or {}).get("vistas")
            if fila.get("slug") in slugs and vistas is not None:
                out.setdefault(fila["slug"], []).append((cuando, vistas))
    return {slug: sorted(v) for slug, v in out.items()}


def _mitad(videos: list[dict], detalle: dict, lect: dict) -> dict:
    ahora = {e["slug"]: (lect.get(e["slug"]) or [("", 0)])[-1][1] for e in videos}
    datos = [detalle.get(e.get("youtube_id")) or {} for e in videos] if isinstance(detalle, dict) else []
    datos = [d for d in datos if isinstance(d, dict) and d.get("views")]
    cuentan = [d for d in datos if d.get("engagedViews") is not None]
    visto = [d for d in datos if d.get("averageViewPercentage") is not None]
    a24 = [x for x in (vistas_24h(e["publicar_en"], lect.get(e["slug"]) or []) for e in videos if e.get("publicar_en"))
           if x is not None]
    mejor = max(videos, key=lambda e: ahora[e["slug"]], default=None)
    cuentan_pct = round(100 * sum(d["engagedViews"] for d in cuentan) / sum(d["views"] for d in cuentan), 1) if cuentan else None
    visto_pct = round(sum(d["averageViewPercentage"] * d["views"] for d in visto) / sum(d["views"] for d in visto), 1) if visto else None
    maximo = ahora[mejor["slug"]] if mejor else 0
    return {"videos": len(videos), "sin_variante": sum(1 for e in videos if e["laboratorio"].get("sin_variante")),
            "vistas": sum(ahora.values()), "vistas_max": maximo, "mejor": mejor["slug"] if mejor else None,
            "con_24h": len(a24), "vistas_24h": round(statistics.median(a24)) if a24 else None,
            "con_analytics": len(cuentan), "cuentan_pct": cuentan_pct, "visto_pct": visto_pct,
            "short_arriba_de_3000": maximo > UMBRAL_VISTAS,
            "llego_a_65_y_75": bool(cuentan_pct is not None and visto_pct is not None
                                    and cuentan_pct >= UMBRAL_CUENTAN and visto_pct >= UMBRAL_VISTO)}


def resultados(entradas: list[dict], detalle: dict, lect: dict) -> list[dict]:
    """La tabla del laboratorio: por prueba y por mitad, cuántos Shorts salieron, sus vistas (última lectura), las
    vistas a 24 horas (mediana), qué porcentaje de las vistas cuenta y cuánto del video se ve. `entradas` es el
    historial; `detalle`, lo que YouTube Analytics dice de cada video (llega con dos o tres días de atraso); `lect`,
    las lecturas nocturnas de vistas por slug."""
    marcados = [e for e in entradas if isinstance(e.get("laboratorio"), dict) and e["laboratorio"].get("prueba")]
    calendario = {p.get("id"): p for p in pruebas()}
    ids = [i for i in calendario if i] + sorted({e["laboratorio"]["prueba"] for e in marcados} - set(calendario))
    tabla = []
    for pid in ids:
        suyos = [e for e in marcados if e["laboratorio"]["prueba"] == pid]
        if not suyos:
            continue
        p = calendario.get(pid) or {}
        tabla.append({"prueba": pid, "nombre": p.get("nombre"), "desde": p.get("desde"), "hasta": p.get("hasta"),
                      "brazos": {b: _mitad([e for e in suyos if e["laboratorio"].get("brazo") == b], detalle, lect)
                                 for b in ("variante", "control")}})
    return tabla


# ---------------------------------------------------------------- para la tarea de guiones

def main() -> None:
    from .guion import load_history

    hoy = datetime.now(ZoneInfo(config.TIMEZONE)).date()
    lista = pruebas()
    if not lista:
        print("El laboratorio no tiene pruebas en el calendario (data/sports/laboratorio.json).")
        return
    for p in lista:
        desde, hasta = date.fromisoformat(p["desde"]), date.fromisoformat(p["hasta"])
        estado = "ya terminó" if hasta < hoy else "en curso" if desde <= hoy else f"empieza en {(desde - hoy).days} día(s)"
        print(f"«{p['id']}» · {p.get('nombre', '')} · del {p['desde']} al {p['hasta']} ({estado})\n   {p.get('cambio', '')}")
    hechos = {h["slug"] for h in load_history()}
    cola = []
    for ruta in sorted(config.GUIONES.glob("*.json")):
        g = json.loads(ruta.read_text(encoding="utf-8"))
        if g.get("slug") not in hechos:
            cola.append((g, ruta.name))
    print(f"\nGuiones en cola: {len(cola)} (unos {len(cola) / config.MAX_DIARIO:.1f} días)")
    por_nombre = {nombre: g for g, nombre in cola}
    for pid, lista_f in faltan(cola, hoy).items():
        print(f"\nSaldrán durante «{pid}» y no traen su variante bien escrita: {len(lista_f)}")
        for nombre, dia in lista_f:
            print(f"   {nombre} (hacia el {dia}): " + "; ".join(errores_variante(por_nombre[nombre], pid)))


if __name__ == "__main__":
    main()
