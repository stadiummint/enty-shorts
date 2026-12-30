"""Reporte de cómo van los videos en YouTube, Facebook e Instagram (solo lee, no publica nada).

python -m enty.analisis   → imprime tablas y guarda data/analisis/AAAA-MM-DD.json
"""
import json
from datetime import date, timedelta
from pathlib import Path

import requests

from . import config
from .redes import GRAPH, IG_ID, PAGE_ID, _token

# Lo que pide el Programa de socios de YouTube a un canal que solicite desde el 1 de febrero de 2027: 1,000
# suscriptores y 20 millones de vistas de Shorts que cuentan en 90 días, u 8,000 horas de videos largos en 365
# (blog de YouTube del 10 ago 2026 y su ayuda, leídos el 28 dic 2026; los enlaces están en «La meta» del documento
# Análisis y plan). Si YouTube cambia la regla, se cambia aquí y en ese documento.
META = {"suscriptores": 1000, "shorts_cuentan_90": 20_000_000, "largos_horas_365": 8000}


def _hist(name: str) -> list[dict]:
    p = config.DATA / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def youtube(ids: list[str], _creds=None, detalle: list[str] | None = None) -> dict:
    """Lo que YouTube dice del canal y de esos videos. `detalle`: los videos de los que además se pide a Analytics,
    uno por uno, cuántas vistas cuentan y cuánto se ve (los del laboratorio de arranque de Sports)."""
    from googleapiclient.discovery import build

    if _creds is None:
        from .publish import _creds

    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    out = {}
    for i in range(0, len(ids), 50):
        res = yt.videos().list(part="statistics,status,contentDetails", id=",".join(ids[i:i + 50])).execute()
        for it in res.get("items", []):
            s = it.get("statistics", {})
            out[it["id"]] = {"vistas": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                             "comentarios": int(s.get("commentCount", 0)),
                             "estado": it["status"].get("privacyStatus"),
                             "programado": it["status"].get("publishAt")}
    ch = yt.channels().list(part="statistics,snippet", mine=True).execute().get("items", [{}])[0]
    out["_canal"] = {k: ch.get("statistics", {}).get(k) for k in ("subscriberCount", "viewCount", "videoCount")}
    # Analytics (retención, minutos vistos): solo si el permiso lo deja
    try:
        ya = build("youtubeAnalytics", "v2", credentials=_creds(), cache_discovery=False)
        rep = ya.reports().query(ids="channel==MINE", startDate="2026-12-01", endDate=date.today().isoformat(),
                                 metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
                                 dimensions="video", sort="-views", maxResults=50).execute()
        out["_analytics"] = {r[0]: dict(zip([h["name"] for h in rep["columnHeaders"][1:]], r[1:]))
                             for r in rep.get("rows", [])}
    except Exception as exc:  # noqa: BLE001
        out["_analytics_error"] = str(exc)[:200]
        return out
    out["_profundo"] = profundo(ya, [i for i in ids if i in out["_analytics"]])
    out["_meta"] = meta(ya)
    if detalle:
        out["_detalle"], errores = por_video(ya, detalle)
        if errores:
            out["_detalle_error"] = "; ".join(errores)
    return out


def por_video(ya, ids: list[str], desde: str = "2026-12-01") -> tuple[dict, list[str]]:
    """Lo que Analytics dice de cada uno de esos videos, pedidos por su nombre: vistas, vistas que cuentan (la persona
    se quedó más allá de los primeros segundos), segundos vistos y porcentaje del video visto. Las listas de «los 50
    más vistos» dejan fuera a los Shorts nuevos. Agrupar por `video` solo se permite cuando el filtro trae varios
    (hasta 500; aquí van de 200 en 200, con `sort`, que es lo que exige un reporte por video); con uno solo, la
    respuesta es una fila de ese video. Cada consulta va aparte: si YouTube rechaza una, las demás salen igual y el
    error se devuelve en la lista."""
    out: dict = {}
    errores: list[str] = []
    hoy = date.today().isoformat()
    for i in range(0, len(ids), 200):
        grupo = ids[i:i + 200]
        agrupa = {"dimensions": "video", "sort": "-views", "maxResults": 200} if len(grupo) > 1 else {}
        for metricas in ("engagedViews,views", "views,averageViewDuration,averageViewPercentage"):
            try:
                rep = ya.reports().query(ids="channel==MINE", startDate=desde, endDate=hoy, metrics=metricas,
                                         filters="video==" + ",".join(grupo), **agrupa).execute()
                columnas = [h["name"] for h in rep["columnHeaders"]]
                filas = [dict(zip(columnas, fila)) for fila in rep.get("rows") or []]
            except Exception as exc:  # noqa: BLE001 — la rechaza o contesta con otra forma
                if str(exc)[:200] not in errores:
                    errores.append(str(exc)[:200])
                continue
            for datos in filas:
                out.setdefault(datos.pop("video", grupo[0]), {}).update(datos)
    return out, errores


def meta(ya, hoy: date | None = None) -> dict:
    """El medidor hacia el Programa de socios, con lo que YouTube sí cuenta. De los Shorts, solo las vistas en que
    la persona se quedó (`engagedViews`: en Sports eran el 52 % de las vistas públicas el 28 dic), en los últimos
    90 días. De los videos largos y los directos, las horas vistas en los últimos 365; lo visto en Shorts no suma
    horas. El ritmo es el promedio de los 7 días que terminan en el último día con datos: YouTube los entrega con
    dos o tres días de atraso y manda en ceros los que aún no procesa."""
    try:
        return _medidor(ya, hoy or date.today())
    except Exception as exc:  # noqa: BLE001 — sin este dato (YouTube rechaza la consulta o contesta otra cosa) el
        return {"error": str(exc)[:200]}   # resto del reporte sale igual


def _medidor(ya, hoy: date) -> dict:
    rep = ya.reports().query(ids="channel==MINE", startDate=(hoy - timedelta(days=364)).isoformat(),
                             endDate=hoy.isoformat(), metrics="views,engagedViews,estimatedMinutesWatched",
                             dimensions="day,creatorContentType", sort="day").execute()
    cols = [h["name"] for h in rep["columnHeaders"]]
    filas = [dict(zip(cols, r)) for r in rep.get("rows", [])]
    for f in filas:   # YouTube escribe el tipo como SHORTS o shorts, VIDEO_ON_DEMAND o videoOnDemand
        f["tipo"] = str(f["creatorContentType"]).replace("_", "").lower()
    shorts = [f for f in filas if f["tipo"] == "shorts"]
    largos = [f for f in filas if f["tipo"] in ("videoondemand", "livestream")]
    d90 = (hoy - timedelta(days=89)).isoformat()
    en90 = [f for f in shorts if f["day"] >= d90]
    hasta = max((f["day"] for f in filas if f["views"] or f["estimatedMinutesWatched"]), default=None)
    d7 = (date.fromisoformat(hasta) - timedelta(days=6)).isoformat() if hasta else None

    def en7(grupo: list[dict], campo: str) -> float:
        return sum(f[campo] for f in grupo if hasta and d7 <= f["day"] <= hasta) / 7

    return {
        "hasta": hasta,
        "shorts_90": {"desde": d90, "vistas": sum(f["views"] for f in en90),
                      "cuentan": sum(f["engagedViews"] for f in en90)},
        "largos_365": {"desde": (hoy - timedelta(days=364)).isoformat(),
                       "horas": round(sum(f["estimatedMinutesWatched"] for f in largos) / 60, 1)},
        "ritmo_7": {"desde": d7, "hasta": hasta, "shorts_cuentan_dia": round(en7(shorts, "engagedViews")),
                    "largos_horas_dia": round(en7(largos, "estimatedMinutesWatched") / 60, 1)},
        "pide": {**META, "shorts_cuentan_dia": round(META["shorts_cuentan_90"] / 90),
                 "largos_horas_dia": round(META["largos_horas_365"] / 365, 1)},
    }


def profundo(ya, ids: list[str], desde: str = "2026-12-01") -> dict:
    """Lo que dice por qué un video crece o se queda: de dónde llegan las vistas, quién las ve,
    en qué parte del video se va la gente y cuánta gente lo eligió ver en el feed (no lo deslizó).
    Cada consulta va aparte: si YouTube rechaza una, las demás salen igual."""
    hoy = date.today().isoformat()

    def q(**kw):
        try:
            rep = ya.reports().query(ids="channel==MINE", startDate=desde, endDate=hoy, **kw).execute()
            cols = [h["name"] for h in rep["columnHeaders"]]
            return [dict(zip(cols, r)) for r in rep.get("rows", [])]
        except Exception as exc:  # noqa: BLE001
            return {"error": str(exc)[:200]}

    out = {
        "fuentes": q(metrics="views,estimatedMinutesWatched", dimensions="insightTrafficSourceType", sort="-views"),
        "fuentes_por_video": {},
        "paises": q(metrics="views,averageViewPercentage", dimensions="country", sort="-views", maxResults=15),
        "edad_genero": q(metrics="viewerPercentage", dimensions="ageGroup,gender"),
        "dias": q(metrics="views,subscribersGained,estimatedMinutesWatched", dimensions="day", sort="day"),
        "dispositivos": q(metrics="views", dimensions="deviceType", sort="-views"),
        "feed": q(metrics="engagedViews,views", dimensions="video", sort="-views", maxResults=50),
        "interaccion": q(metrics="views,likes,shares,comments,subscribersGained", dimensions="video",
                         sort="-views", maxResults=50),
        "retencion": {},
    }
    for vid in ids[:60]:
        r = q(metrics="audienceWatchRatio,relativeRetentionPerformance", dimensions="elapsedVideoTimeRatio",
              filters=f"video=={vid}")
        if isinstance(r, list):  # 100 puntos; se guardan 20 (cada 5 % del video) para que el JSON no crezca
            r = [x for x in r if round(x["elapsedVideoTimeRatio"] * 100) % 5 == 0]
        out["retencion"][vid] = r
        out["fuentes_por_video"][vid] = q(metrics="views", dimensions="insightTrafficSourceType",
                                          filters=f"video=={vid}", sort="-views")
    return out


def _get(url: str, **params) -> dict:
    params["access_token"] = _token()
    r = requests.get(url, params=params, timeout=60)
    try:
        return r.json()
    except ValueError:
        return {"error": r.text[:200]}


def facebook(fid: str) -> dict:
    campos = "views,length,permalink_url,likes.summary(true)"
    d = _get(f"{GRAPH}/{fid}", fields=f"{campos},comments.summary(true)")
    if "error" in d:   # con comentarios de otros, Meta niega todo si la llave no puede leerlos
        d = _get(f"{GRAPH}/{fid}", fields=campos)
    ins = _get(f"{GRAPH}/{fid}/video_insights")
    m = {}
    for it in ins.get("data", []):
        v = it.get("values", [{}])[0].get("value")
        if isinstance(v, (int, float)):
            m[it["name"]] = v
    return {"vistas": d.get("views"), "likes": d.get("likes", {}).get("summary", {}).get("total_count"),
            "comentarios": d.get("comments", {}).get("summary", {}).get("total_count"), "metricas": m,
            "error": d.get("error", {}).get("message") if "error" in d else None}


def instagram(iid: str) -> dict:
    d = _get(f"{GRAPH}/{iid}", fields="like_count,comments_count,permalink")
    ins = _get(f"{GRAPH}/{iid}/insights", metric="views,reach,saved,shares,total_interactions,ig_reels_avg_watch_time")
    m = {it["name"]: it.get("values", [{}])[0].get("value") for it in ins.get("data", [])}
    if "error" in ins:
        m["_error"] = ins["error"].get("message")
    return {"likes": d.get("like_count"), "comentarios": d.get("comments_count"), "metricas": m}


def cuentas() -> dict:
    page = _get(f"{GRAPH}/{PAGE_ID}", fields="followers_count,fan_count")
    ig = _get(f"{GRAPH}/{IG_ID}", fields="followers_count,media_count")
    return {"facebook": {k: page.get(k) for k in ("followers_count", "fan_count")},
            "instagram": {k: ig.get(k) for k in ("followers_count", "media_count")}}


def main() -> None:
    entries = [dict(e, tipo="short") for e in _hist("historial.json")] + \
              [dict(e, tipo="largo") for e in _hist("historial_largos.json")]
    viejos = [v for e in entries for v in e.get("youtube_viejos", [])]
    yt = youtube([e["youtube_id"] for e in entries if e.get("youtube_id")] + viejos)
    meta_error = None
    try:  # si el token de Meta falla, el reporte de YouTube sale igual
        cts = cuentas()
    except (SystemExit, Exception) as exc:  # noqa: BLE001
        cts, meta_error = {}, str(exc)[:300]
    rep = {"viejos": {v: yt.get(v) for v in viejos}, "fecha": date.today().isoformat(), "canal_youtube": yt.get("_canal"), "cuentas": cts,
           "meta_error": meta_error, "analytics_error": yt.get("_analytics_error"), "meta": yt.get("_meta"), "profundo": yt.get("_profundo"), "videos": []}
    for e in entries:
        row = {"slug": e["slug"], "titulo": e["title_es"], "tipo": e["tipo"], "publicar_en": e.get("publicar_en"),
               "segundos": e.get("segundos")}
        if e.get("youtube_id"):
            row["youtube"] = {**yt.get(e["youtube_id"], {}), **(yt.get("_analytics", {}).get(e["youtube_id"], {}))}
        if e.get("facebook_id") and not meta_error:
            row["facebook"] = facebook(e["facebook_id"])
        if e.get("instagram_id") and not meta_error:
            row["instagram"] = instagram(e["instagram_id"])
        rep["videos"].append(row)
    out = config.DATA / "analisis" / f"{rep['fecha']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
