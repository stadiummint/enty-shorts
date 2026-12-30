"""Reporte de cómo van los videos en YouTube, Facebook e Instagram (solo lee, no publica nada).

python -m enty.analisis   → imprime tablas y guarda data/analisis/AAAA-MM-DD.json
"""
import json
from datetime import date
from pathlib import Path

import requests

from . import config
from .redes import GRAPH, IG_ID, PAGE_ID, _token


def _hist(name: str) -> list[dict]:
    p = config.DATA / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def youtube(ids: list[str], _creds=None) -> dict:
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
    return out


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
           "meta_error": meta_error, "analytics_error": yt.get("_analytics_error"), "profundo": yt.get("_profundo"), "videos": []}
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
