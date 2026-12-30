"""Pruebas del reporte diario de números (enty/analisis.py y sports/analisis.py).

  python -m unittest tests.test_analisis -v

No tocan la red: YouTube Analytics se sustituye por respuestas armadas a mano con la misma forma que las reales.
"""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime, timezone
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

    def test_si_youtube_contesta_algo_que_no_se_puede_sumar_lo_dice_y_no_truena(self):
        # una celda vacía donde va un número: sin el medidor, el resto del reporte de la noche tiene que salir
        m = analisis.meta(Analytics([["2026-12-26", "SHORTS", 7713, None, 1667]]), HOY)
        self.assertEqual(list(m), ["error"])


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


class AnalyticsPorVideo(Analytics):
    """Además contesta lo que se le pida de los videos que vienen en `filters`, como la API real: una columna por
    métrica pedida y, si el filtro trae varios videos y se agrupa por `video`, una fila por video con datos. Agrupar
    por `video` solo se permite cuando el filtro trae varios (reports.query, parámetro `filters`): con uno solo, la
    respuesta es una fila sin la columna del video. `rechaza`: una métrica que YouTube no acepta."""

    POR_VIDEO = {"VA": {"views": 3000, "engagedViews": 2100, "averageViewDuration": 21, "averageViewPercentage": 80.0},
                 "VB": {"views": 700, "engagedViews": 350, "averageViewDuration": 14, "averageViewPercentage": 60.0}}

    def __init__(self, rechaza=None):
        super().__init__([["2026-12-26", "SHORTS", 7713, 4200, 1667]])
        self.rechaza = rechaza

    @staticmethod
    def por_video(pedido) -> bool:
        return pedido.get("filters", "").startswith("video==") and pedido.get("dimensions") in (None, "video")

    def execute(self):
        pedido = self.pedidos[-1]
        if not self.por_video(pedido):
            return super().execute()
        metricas = pedido["metrics"].split(",")
        if self.rechaza in metricas:
            raise RuntimeError(f"<HttpError 400 Unknown identifier ({self.rechaza}) given in field parameters.metrics>")
        pedidos = pedido["filters"].removeprefix("video==").split(",")
        con_datos = [v for v in pedidos if v in self.POR_VIDEO]
        if "dimensions" not in pedido:      # sin agrupar: una sola fila con la suma de los videos del filtro
            filas = [[sum(self.POR_VIDEO[v][m] for v in con_datos) for m in metricas]] if con_datos else []
            return {"kind": "youtubeAnalytics#resultTable", "columnHeaders": [{"name": m} for m in metricas], "rows": filas}
        if len(pedidos) < 2:
            raise RuntimeError("<HttpError 400 The query is not supported. Check the documentation for supported queries>")
        return {"kind": "youtubeAnalytics#resultTable",
                "columnHeaders": [{"name": "video"}] + [{"name": m} for m in metricas],
                "rows": [[v] + [self.POR_VIDEO[v][m] for m in metricas] for v in con_datos]}


class LecturaDeYouTube(unittest.TestCase):
    def _leer(self, ya, ids, **kw):
        cliente = mock.Mock(build=lambda api, version, **_: ya if api == "youtubeAnalytics" else DatosApi())
        with mock.patch.dict("sys.modules", {"googleapiclient": mock.Mock(discovery=cliente),
                                             "googleapiclient.discovery": cliente}):
            return analisis.youtube(ids, _creds=lambda: None, **kw)

    def test_la_lectura_del_canal_trae_el_medidor(self):
        yt = self._leer(Analytics([["2026-12-26", "SHORTS", 7713, 4200, 1667]]), ["abc"])
        self.assertEqual(yt["_canal"]["subscriberCount"], "56")
        self.assertEqual(yt["_meta"]["shorts_90"]["cuentan"], 4200)

    # Los Shorts del laboratorio de arranque son nuevos y casi nunca entran a «los 50 más vistos», que es lo único
    # que se le pedía a Analytics por video: sin pedirlos por su nombre, la tabla del laboratorio saldría vacía.

    def test_de_los_videos_que_se_le_piden_trae_lo_que_cuenta_y_cuanto_se_ve(self):
        ya = AnalyticsPorVideo()
        yt = self._leer(ya, ["VA", "VB", "VC"], detalle=["VA", "VB", "VC"])
        self.assertEqual(yt["_detalle"], {       # VC todavía no tiene datos en Analytics: no sale
            "VA": {"views": 3000, "engagedViews": 2100, "averageViewDuration": 21, "averageViewPercentage": 80.0},
            "VB": {"views": 700, "engagedViews": 350, "averageViewDuration": 14, "averageViewPercentage": 60.0}})
        self.assertNotIn("_detalle_error", yt)

    def test_los_pide_por_su_nombre_y_como_exige_youtube(self):
        ya = AnalyticsPorVideo()
        self._leer(ya, ["VA", "VB", "VC"], detalle=["VA", "VB"])
        suyos = [p for p in ya.pedidos if ya.por_video(p)]
        self.assertTrue(suyos)
        for p in suyos:
            self.assertEqual((p["ids"], p["filters"], p["startDate"]), ("channel==MINE", "video==VA,VB", "2026-12-01"))
            self.assertEqual(p["sort"], "-views")        # un reporte por video sin `sort` y `maxResults` se rechaza
            self.assertLessEqual(p["maxResults"], 200)   # y no admite más de 200

    def test_un_solo_video_se_pide_sin_agrupar(self):
        # la primera noche del laboratorio solo hay un Short suyo en el historial
        ya = AnalyticsPorVideo()
        yt = self._leer(ya, ["VA"], detalle=["VA"])
        self.assertEqual(yt["_detalle"], {
            "VA": {"views": 3000, "engagedViews": 2100, "averageViewDuration": 21, "averageViewPercentage": 80.0}})
        self.assertNotIn("_detalle_error", yt)

    def test_un_video_sin_datos_todavia_no_sale_ni_es_error(self):
        yt = self._leer(AnalyticsPorVideo(), ["VC"], detalle=["VC"])
        self.assertEqual(yt["_detalle"], {})
        self.assertNotIn("_detalle_error", yt)

    def test_de_mas_de_200_videos_pide_de_200_en_200(self):
        ya = AnalyticsPorVideo()
        self._leer(ya, ["VA"], detalle=[f"V{i:03d}" for i in range(450)])
        por_metricas: dict = {}
        for p in ya.pedidos:
            if ya.por_video(p):
                por_metricas.setdefault(p["metrics"], []).append(len(p["filters"].removeprefix("video==").split(",")))
        self.assertTrue(por_metricas)
        for tandas in por_metricas.values():
            self.assertEqual(tandas, [200, 200, 50])

    def test_si_youtube_rechaza_una_metrica_lo_demas_sale_y_queda_dicho(self):
        yt = self._leer(AnalyticsPorVideo(rechaza="engagedViews"), ["VA"], detalle=["VA"])
        self.assertEqual(yt["_detalle"], {"VA": {"views": 3000, "averageViewDuration": 21, "averageViewPercentage": 80.0}})
        self.assertIn("engagedViews", yt["_detalle_error"])

    def test_si_el_detalle_llega_con_otra_forma_lo_demas_sale_y_queda_dicho(self):
        class SinEncabezados(AnalyticsPorVideo):
            def execute(self):
                if self.por_video(self.pedidos[-1]):
                    return {"kind": "youtubeAnalytics#resultTable", "rows": [["VA", 3000, 2100]]}
                return super().execute()

        yt = self._leer(SinEncabezados(), ["VA", "VB"], detalle=["VA", "VB"])
        self.assertEqual(yt["_detalle"], {})
        self.assertIn("columnHeaders", yt["_detalle_error"])
        self.assertEqual(yt["_meta"]["shorts_90"]["cuentan"], 4200)     # el medidor del canal sale igual

    def test_si_no_se_le_piden_videos_no_hace_consultas_de_mas(self):
        ya = AnalyticsPorVideo()
        yt = self._leer(ya, ["VA"])
        self.assertEqual([p for p in ya.pedidos if ya.por_video(p)], [])
        self.assertNotIn("_detalle", yt)


class Reporte(unittest.TestCase):
    """El archivo del día trae el medidor, para que la actualización de las 11:23 PM lo copie sin hacer cuentas."""

    YT = {"_canal": {"subscriberCount": "56", "viewCount": "76764", "videoCount": "88"},
          "_meta": {"hasta": "2026-12-26", "shorts_90": {"desde": "2026-10-01", "vistas": 66929, "cuentan": 34800}}}

    def _correr(self, modulo, parches, antes=None):
        """Corre el reporte con la carpeta de datos en un lugar temporal y devuelve el archivo que guardó.
        `antes`: los reportes de noches anteriores que ya estaban guardados (nombre de archivo y contenido)."""
        antes = antes or {}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(modulo.config, "DATA", Path(tmp)):
            carpeta = Path(tmp) / "analisis"
            for nombre, rep in antes.items():
                carpeta.mkdir(exist_ok=True)
                (carpeta / nombre).write_text(json.dumps(rep), encoding="utf-8")
            with mock.patch.multiple(modulo, **parches), redirect_stdout(io.StringIO()):
                modulo.main()
            (archivo,) = [a for a in carpeta.glob("*.json") if a.name not in antes]
            return json.loads(archivo.read_text("utf-8"))

    def test_stories(self):
        rep = self._correr(analisis, {"_hist": lambda nombre: [], "youtube": lambda ids, _creds=None: self.YT,
                                      "cuentas": lambda: {}})
        self.assertEqual(rep["meta"], self.YT["_meta"])

    def test_sports(self):
        from sports import analisis as sports_analisis

        with mock.patch.object(analisis, "youtube", lambda ids, _creds=None, detalle=None: self.YT):
            rep = self._correr(sports_analisis, {"_hist": lambda p: [], "_estado": lambda: {}})
        self.assertEqual(rep["meta"], self.YT["_meta"])
        self.assertEqual(rep["laboratorio"], [])          # sin Shorts del laboratorio, la tabla sale vacía


class TablaDelLaboratorio(unittest.TestCase):
    """El reporte de Sports arma cada noche la tabla del laboratorio de arranque (opción 1 del análisis del 28 dic):
    reemplaza la comparación a mano de los lunes, así que la actualización de las 11:23 PM solo la copia."""

    A = {"slug": "a", "title_es": "A", "youtube_id": "VA", "publicar_en": "2026-12-31T13:00:00Z",      # jue 7 AM
         "laboratorio": {"prueba": "afirma", "brazo": "variante"}}
    B = {"slug": "b", "title_es": "B", "youtube_id": "VB", "publicar_en": "2026-12-31T15:00:00Z",      # jue 9 AM
         "laboratorio": {"prueba": "afirma", "brazo": "control"}}
    C = {"slug": "c", "title_es": "C", "youtube_id": "VC", "publicar_en": "2026-12-30T15:00:00Z"}      # antes de la prueba
    AYER = {"fecha": "2027-01-01", "leido_en": "2027-01-01T03:10:00Z",
            "videos": [{"slug": "a", "youtube": {"vistas": 1000}}, {"slug": "b", "youtube": {"vistas": 300}}]}

    def _reporte(self, historial, yt, antes=None):
        from sports import analisis as sports_analisis, config, laboratorio

        self.pedido = {}

        def youtube(ids, _creds=None, detalle=None):
            self.pedido = {"ids": ids, "detalle": detalle}
            return yt

        with tempfile.TemporaryDirectory() as tmp:
            calendario = Path(tmp) / "laboratorio.json"
            calendario.write_text(json.dumps({"pruebas": [{"id": "afirma", "nombre": "Apertura que afirma",
                                                            "desde": "2026-12-31", "hasta": "2027-01-06"}]}), "utf-8")
            # la lectura de esta noche: 1 de enero a las 9:10 PM de Ciudad de México
            ahora = mock.Mock(now=lambda tz=None: datetime(2027, 1, 2, 3, 10, tzinfo=timezone.utc))
            with mock.patch.object(laboratorio, "CALENDARIO", calendario), \
                    mock.patch.object(analisis, "youtube", youtube), \
                    mock.patch.object(sports_analisis, "datetime", ahora), \
                    mock.patch.object(sports_analisis, "date", mock.Mock(today=lambda: date(2027, 1, 2))):
                return Reporte()._correr(sports_analisis, {
                    "_hist": lambda p: historial if p == config.HISTORY_FILE else [], "_estado": lambda: {}}, antes)

    YT = {"_canal": {}, "VA": {"vistas": 3100}, "VB": {"vistas": 800}, "VC": {"vistas": 50},
          "_detalle": {"VA": {"views": 3000, "engagedViews": 2100, "averageViewPercentage": 80.0},
                       "VB": {"views": 700, "engagedViews": 350, "averageViewPercentage": 60.0}}}

    def test_cada_mitad_sale_con_sus_numeros(self):
        (tabla,) = self._reporte([self.A, self.B, self.C], self.YT, {"2027-01-01.json": self.AYER})["laboratorio"]
        self.assertEqual((tabla["prueba"], tabla["nombre"], tabla["desde"], tabla["hasta"]),
                         ("afirma", "Apertura que afirma", "2026-12-31", "2027-01-06"))
        variante, control = tabla["brazos"]["variante"], tabla["brazos"]["control"]
        self.assertEqual((variante["videos"], variante["vistas"], variante["mejor"]), (1, 3100, "a"))
        self.assertEqual((control["videos"], control["vistas"], control["mejor"]), (1, 800, "b"))
        self.assertEqual((variante["cuentan_pct"], variante["visto_pct"]), (70.0, 80.0))    # 2100 de 3000
        self.assertEqual((control["cuentan_pct"], control["visto_pct"]), (50.0, 60.0))      # 350 de 700
        self.assertEqual((variante["short_arriba_de_3000"], variante["llego_a_65_y_75"]), (True, True))
        self.assertEqual((control["short_arriba_de_3000"], control["llego_a_65_y_75"]), (False, False))

    def test_las_vistas_a_24_horas_salen_de_las_lecturas_de_cada_noche(self):
        (tabla,) = self._reporte([self.A, self.B], self.YT, {"2027-01-01.json": self.AYER})["laboratorio"]
        # «a» salió el 31 a las 7 AM (13:00 UTC): cumple 24 horas el 1 a las 13:00 UTC, entre la lectura de anoche
        # (03:10 UTC, 1,000 vistas) y la de hoy (3,100): 1000 + 2100 × 590 min / 1440 min = 1860.4
        self.assertEqual(tabla["brazos"]["variante"]["vistas_24h"], 1860)
        # «b» salió a las 9 AM (15:00 UTC): 300 + 500 × 710 / 1440 = 546.5
        self.assertEqual(tabla["brazos"]["control"]["vistas_24h"], 547)

    def test_pide_a_youtube_el_detalle_de_los_shorts_del_laboratorio_y_de_nadie_mas(self):
        self._reporte([self.A, self.B, self.C], self.YT)
        self.assertEqual(self.pedido["detalle"], ["VA", "VB"])
        self.assertEqual(self.pedido["ids"], ["VA", "VB", "VC"])          # lo de siempre no cambia

    def test_el_archivo_dice_a_que_hora_se_leyo(self):
        # sin la hora, las vistas a 24 horas no se pueden sacar entre dos lecturas
        self.assertEqual(self._reporte([self.A], self.YT)["leido_en"], "2027-01-02T03:10:00Z")

    def test_si_la_tabla_falla_el_reporte_de_siempre_sale_igual(self):
        from sports import laboratorio

        with mock.patch.object(laboratorio, "resultados", side_effect=RuntimeError("historial imposible")):
            rep = self._reporte([self.A, self.B], self.YT)
        self.assertEqual([v["slug"] for v in rep["videos"]], ["a", "b"])
        self.assertIn("historial imposible", rep["laboratorio_error"])

    def test_si_youtube_no_dio_el_detalle_queda_dicho_junto_a_la_tabla(self):
        yt = {**self.YT, "_detalle": {}, "_detalle_error": "<HttpError 400 The query is not supported>"}
        rep = self._reporte([self.A, self.B], yt)
        self.assertIn("not supported", rep["laboratorio_error"])
        self.assertIsNone(rep["laboratorio"][0]["brazos"]["variante"]["cuentan_pct"])


if __name__ == "__main__":
    unittest.main()
