"""Pruebas del reporte diario de números (enty/analisis.py y sports/analisis.py).

  python -m unittest tests.test_analisis -v

No tocan la red: YouTube Analytics se sustituye por respuestas armadas a mano con la misma forma que las reales.
"""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest import mock

from enty import analisis

HOY = date(2026, 12, 29)
COLUMNAS = [{"name": "day", "columnType": "DIMENSION", "dataType": "STRING"},
            {"name": "creatorContentType", "columnType": "DIMENSION", "dataType": "STRING"},
            {"name": "views", "columnType": "METRIC", "dataType": "INTEGER"},
            {"name": "engagedViews", "columnType": "METRIC", "dataType": "INTEGER"},
            {"name": "estimatedMinutesWatched", "columnType": "METRIC", "dataType": "INTEGER"}]


class Analytics:
    """YouTube Analytics de mentira: guarda lo que se le pidió y contesta las filas que se le dieron."""

    def __init__(self, filas=None, error=None):
        self.filas, self.error, self.pedidos = filas or [], error, []

    def reports(self):
        return self

    def query(self, **kw):
        self.pedidos.append(kw)
        return self

    def execute(self):
        if self.error:
            raise RuntimeError(self.error)
        return {"kind": "youtubeAnalytics#resultTable", "columnHeaders": COLUMNAS, "rows": self.filas}


class Meta(unittest.TestCase):
    """El medidor hacia el Programa de socios cuenta lo que YouTube cuenta (opción 4 del análisis del 28 dic):
    las vistas públicas se veían al doble de lo que vale (en Sports contaba el 52 %)."""

    def test_de_los_shorts_solo_suma_las_vistas_que_cuentan(self):
        ya = Analytics([["2026-12-25", "SHORTS", 8525, 4400, 1494],
                        ["2026-12-26", "SHORTS", 7713, 4000, 1667],
                        ["2026-12-26", "VIDEO_ON_DEMAND", 30, 28, 90]])
        m = analisis.meta(ya, HOY)
        self.assertEqual(m["shorts_90"]["vistas"], 16238)     # 8525 + 7713: las vistas de un largo no entran
        self.assertEqual(m["shorts_90"]["cuentan"], 8400)     # 4400 + 4000

    def test_un_short_de_hace_mas_de_90_dias_ya_no_cuenta(self):
        ya = Analytics([["2026-09-30", "SHORTS", 900, 500, 100],     # hace 90 días: fuera de la ventana
                        ["2026-10-01", "SHORTS", 100, 60, 10]])      # hace 89: entra
        m = analisis.meta(ya, HOY)
        self.assertEqual((m["shorts_90"]["desde"], m["shorts_90"]["cuentan"]), ("2026-10-01", 60))

    def test_las_horas_son_las_de_los_videos_largos_y_los_directos(self):
        ya = Analytics([["2026-01-15", "VIDEO_ON_DEMAND", 10, 9, 600],
                        ["2026-12-24", "VIDEO_ON_DEMAND", 300, 280, 3131],
                        ["2026-12-24", "LIVE_STREAM", 5, 5, 69],
                        ["2026-12-24", "SHORTS", 9000, 4700, 1700]])   # lo visto en Shorts no suma horas
        m = analisis.meta(ya, HOY)
        self.assertEqual(m["largos_365"]["horas"], 63.3)      # (600 + 3131 + 69) / 60 = 63.33

    def test_entiende_los_dos_modos_en_que_youtube_escribe_el_tipo(self):
        ya = Analytics([["2026-12-26", "shorts", 100, 52, 20], ["2026-12-26", "videoOnDemand", 10, 9, 120],
                        ["2026-12-26", "liveStream", 1, 1, 60]])
        m = analisis.meta(ya, HOY)
        self.assertEqual((m["shorts_90"]["cuentan"], m["largos_365"]["horas"]), (52, 3.0))

    def test_el_ritmo_es_el_promedio_de_los_ultimos_7_dias_con_datos(self):
        # YouTube entrega los datos con dos o tres días de atraso: el último día con datos es el 26, no hoy.
        # Del 20 al 26 hay tres días con filas; los otros cuatro valen cero.
        ya = Analytics([["2026-12-19", "SHORTS", 9999, 7000, 1],      # fuera de los 7 días
                        ["2026-12-20", "SHORTS", 2000, 700, 1],
                        ["2026-12-24", "SHORTS", 9191, 4900, 1], ["2026-12-24", "VIDEO_ON_DEMAND", 300, 280, 3131],
                        ["2026-12-26", "SHORTS", 7713, 4200, 1], ["2026-12-26", "VIDEO_ON_DEMAND", 80, 70, 784]])
        m = analisis.meta(ya, HOY)
        self.assertEqual(m["hasta"], "2026-12-26")
        self.assertEqual(m["ritmo_7"]["desde"], "2026-12-20")
        self.assertEqual(m["ritmo_7"]["shorts_cuentan_dia"], 1400)    # (700 + 4900 + 4200) / 7
        self.assertEqual(m["ritmo_7"]["largos_horas_dia"], 9.3)       # (3131 + 784) / 60 / 7 = 9.32

    def test_los_dias_que_youtube_aun_no_entrega_no_bajan_el_ritmo(self):
        # YouTube manda en ceros los días que todavía no procesa: no son días malos
        ya = Analytics([["2026-12-26", "SHORTS", 7000, 3500, 1], ["2026-12-27", "SHORTS", 0, 0, 0],
                        ["2026-12-28", "SHORTS", 0, 0, 0]])
        m = analisis.meta(ya, HOY)
        self.assertEqual((m["hasta"], m["ritmo_7"]["shorts_cuentan_dia"]), ("2026-12-26", 500))   # 3500 / 7

    def test_dice_lo_que_pide_youtube_desde_el_1_de_febrero_de_2027(self):
        m = analisis.meta(Analytics([["2026-12-26", "SHORTS", 100, 52, 20]]), HOY)
        self.assertEqual(m["pide"], {"suscriptores": 1000, "shorts_cuentan_90": 20_000_000, "largos_horas_365": 8000,
                                     "shorts_cuentan_dia": 222_222, "largos_horas_dia": 21.9})

    def test_pide_a_youtube_un_ano_por_dia_y_por_tipo_de_video(self):
        ya = Analytics([])
        analisis.meta(ya, HOY)
        (p,) = ya.pedidos
        self.assertEqual((p["ids"], p["startDate"], p["endDate"]), ("channel==MINE", "2025-12-30", "2026-12-29"))
        self.assertEqual(p["dimensions"], "day,creatorContentType")
        self.assertEqual(set(p["metrics"].split(",")), {"views", "engagedViews", "estimatedMinutesWatched"})

    def test_un_canal_sin_datos_sale_en_ceros(self):
        m = analisis.meta(Analytics([]), HOY)
        self.assertIsNone(m["hasta"])
        self.assertEqual((m["shorts_90"]["cuentan"], m["largos_365"]["horas"]), (0, 0.0))
        self.assertEqual((m["ritmo_7"]["shorts_cuentan_dia"], m["ritmo_7"]["largos_horas_dia"]), (0, 0.0))

    def test_si_youtube_rechaza_la_consulta_lo_dice_y_no_truena(self):
        m = analisis.meta(Analytics(error="<HttpError 400 The query is not supported>"), HOY)
        self.assertEqual(list(m), ["error"])
        self.assertIn("not supported", m["error"])


class DatosApi:
    """YouTube Data API de mentira: un canal con 56 suscriptores y los videos que se le pidan, en ceros."""

    def videos(self):
        return self

    def channels(self):
        return self

    def list(self, **kw):
        self.pedido = kw
        return self

    def execute(self):
        if "mine" in self.pedido:
            return {"items": [{"statistics": {"subscriberCount": "56", "viewCount": "76764", "videoCount": "88"},
                               "snippet": {"title": "Enty Sports"}}]}
        return {"items": [{"id": i, "statistics": {"viewCount": "0"}, "status": {"privacyStatus": "public"},
                           "contentDetails": {}} for i in self.pedido["id"].split(",")]}


class LecturaDeYouTube(unittest.TestCase):
    def test_la_lectura_del_canal_trae_el_medidor(self):
        ya = Analytics([["2026-12-26", "SHORTS", 7713, 4200, 1667]])
        cliente = mock.Mock(build=lambda api, version, **kw: ya if api == "youtubeAnalytics" else DatosApi())
        with mock.patch.dict("sys.modules", {"googleapiclient": mock.Mock(discovery=cliente),
                                             "googleapiclient.discovery": cliente}):
            yt = analisis.youtube(["abc"], _creds=lambda: None)
        self.assertEqual(yt["_canal"]["subscriberCount"], "56")
        self.assertEqual(yt["_meta"]["shorts_90"]["cuentan"], 4200)


class Reporte(unittest.TestCase):
    """El archivo del día trae el medidor, para que la actualización de las 11:23 PM lo copie sin hacer cuentas."""

    YT = {"_canal": {"subscriberCount": "56", "viewCount": "76764", "videoCount": "88"},
          "_meta": {"hasta": "2026-12-26", "shorts_90": {"desde": "2026-10-01", "vistas": 66929, "cuentan": 34800}}}

    def _correr(self, modulo, parches):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(modulo.config, "DATA", Path(tmp)):
            with mock.patch.multiple(modulo, **parches), redirect_stdout(io.StringIO()):
                modulo.main()
            (archivo,) = (Path(tmp) / "analisis").glob("*.json")
            return json.loads(archivo.read_text("utf-8"))

    def test_stories(self):
        rep = self._correr(analisis, {"_hist": lambda nombre: [], "youtube": lambda ids, _creds=None: self.YT,
                                      "cuentas": lambda: {}})
        self.assertEqual(rep["meta"], self.YT["_meta"])

    def test_sports(self):
        from sports import analisis as sports_analisis

        with mock.patch.object(analisis, "youtube", lambda ids, _creds=None: self.YT):
            rep = self._correr(sports_analisis, {"_hist": lambda p: [], "_estado": lambda: {}})
        self.assertEqual(rep["meta"], self.YT["_meta"])


if __name__ == "__main__":
    unittest.main()
