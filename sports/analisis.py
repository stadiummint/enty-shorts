"""Reporte de cómo van los videos de Enty Sports en YouTube y Facebook (solo lee, no publica nada).

python -m sports.analisis   → imprime el reporte y guarda data/sports/analisis/AAAA-MM-DD.json
"""
import json
import os
from datetime import date, datetime, timezone

from enty import analisis as A, redes as R

from . import config, laboratorio
from .publicar import _creds
from .redes import HIST_LARGOS, IG_ID, PAGE_ID, _estado


def _hist(p) -> list[dict]:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def main() -> None:
    entries = [dict(e, tipo="short") for e in _hist(config.HISTORY_FILE)] + \
              [dict(e, tipo="largo") for e in _hist(HIST_LARGOS)]
    st = _estado()  # los ids de Facebook de Sports viven aparte, en data/sports/redes.json
    viejos = [v for e in entries for v in e.get("youtube_viejos", [])]
    # los Shorts del laboratorio de arranque: de ellos se pide a Analytics el detalle video por video
    lab = [e for e in entries if e["tipo"] == "short" and e.get("youtube_id") and e.get("publicar_en")
           and isinstance(e.get("laboratorio"), dict)]
    yt = A.youtube([e["youtube_id"] for e in entries if e.get("youtube_id")] + viejos, _creds,
                   detalle=[e["youtube_id"] for e in lab])
    rep = {"fecha": date.today().isoformat(), "leido_en": f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}",
           "canal_youtube": yt.get("_canal"), "cuentas": {},
           "analytics_error": yt.get("_analytics_error"), "meta": yt.get("_meta"), "profundo": yt.get("_profundo"),
           "viejos": {v: yt.get(v) for v in viejos}, "videos": []}
    tok = os.getenv("SPORTS_META_PAGE_TOKEN", "")
    if tok and PAGE_ID:
        os.environ["META_PAGE_TOKEN"] = tok
        R.PAGE_ID, R.IG_ID, R._PAGE_TOKEN = PAGE_ID, IG_ID, None
        A.PAGE_ID, A.IG_ID = PAGE_ID, IG_ID
        try:
            page = A._get(f"{A.GRAPH}/{PAGE_ID}", fields="followers_count,fan_count")
            rep["cuentas"]["facebook"] = {k: page.get(k) for k in ("followers_count", "fan_count")}
        except (SystemExit, Exception) as exc:  # token sin permisos: el reporte de YouTube sale igual
            rep["cuentas"]["facebook_error"] = str(exc)[:200]
            tok = ""
    for e in entries:
        row = {"slug": e["slug"], "titulo": e["title_es"], "tipo": e["tipo"], "deporte": e.get("deporte"),
               "publicar_en": e.get("publicar_en"), "segundos": e.get("segundos")}
        if e.get("youtube_id"):
            row["youtube"] = {**yt.get(e["youtube_id"], {}), **(yt.get("_analytics", {}).get(e["youtube_id"], {}))}
        fid = e.get("facebook_id") or st.get(e["slug"], {}).get("facebook_id")
        if fid and tok:
            row["facebook"] = A.facebook(fid)
        rep["videos"].append(row)
    out = config.DATA / "analisis" / f"{rep['fecha']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    # La tabla del laboratorio de arranque: cómo va cada mitad de cada prueba. Si algo falla, el reporte sale igual.
    try:
        vistas = laboratorio.lecturas(out.parent, rep, {e["slug"] for e in lab},
                                      desde=min((e["publicar_en"][:10] for e in lab), default=None))
        rep["laboratorio"] = laboratorio.resultados(lab, yt.get("_detalle") or {}, vistas)
        if lab and (yt.get("_detalle_error") or yt.get("_analytics_error")):
            rep["laboratorio_error"] = yt.get("_detalle_error") or yt.get("_analytics_error")
    except Exception as exc:  # noqa: BLE001
        rep["laboratorio_error"] = str(exc)[:200]
    out.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
