"""Pruebas de la programación: el Reloj, el límite de subidas de YouTube y el silencio cuando Meta no deja publicar.

  python -m unittest discover -s tests -v

No tocan la red ni GitHub: todo lo de fuera se sustituye. Corren en cada pull request que toque la programación
(.github/workflows/programacion-calidad.yml), junto con `python -m salud.programa --comprobar`.
"""
import io
import json
import os
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from salud import chequeo, limites, programa

TZ = programa.TZ
UTC = timezone.utc


def cadena(inicio: datetime, horas: float, retrasos: list[int], con_marca: bool = True) -> list[tuple[str, tuple]]:
    """Simula el Reloj: cada corrida espera, lanza y arranca la siguiente `retraso` segundos después."""
    now, fin, marca, lanzados, i = inicio, inicio + timedelta(hours=horas), None, [], 0
    while True:
        secs, flujos, hora, m = programa.siguiente(now, desde=marca if con_marca else None)
        now += timedelta(seconds=secs)
        if now >= fin:
            return lanzados
        if flujos:
            lanzados.append((hora, tuple(flujos)))
        marca = datetime.fromtimestamp(m, TZ) if m else None
        now += timedelta(seconds=retrasos[i % len(retrasos)])
        i += 1


class Programa(unittest.TestCase):
    def test_las_reglas_se_cumplen(self):
        self.assertEqual(programa.errores(), [])

    def test_un_dia_completo_lanza_cada_horario_una_sola_vez(self):
        esperado = [(h, tuple(f)) for h, f in programa.plan().items()]
        inicio = datetime(2026, 12, 20, 0, 0, 10, tzinfo=TZ)
        self.assertEqual(cadena(inicio, 24, [20]), esperado)

    def test_sin_marca_tambien_lanza_cada_horario_una_sola_vez(self):
        # arranque a mano, respaldo de cada hora o chequeo de salud: no hay marca del horario anterior
        esperado = [(h, tuple(f)) for h, f in programa.plan().items()]
        inicio = datetime(2026, 12, 20, 0, 0, 10, tzinfo=TZ)
        self.assertEqual(cadena(inicio, 24, [20], con_marca=False), esperado)

    def test_si_la_corrida_nueva_tarda_no_se_pierde_ningun_horario(self):
        # la corrida siguiente consigue máquina hasta 15 minutos tarde: los horarios que pasaron se lanzan al arrancar
        esperado = [(h, tuple(f)) for h, f in programa.plan().items()]
        inicio = datetime(2026, 12, 20, 0, 0, 10, tzinfo=TZ)
        self.assertEqual(cadena(inicio, 24, [20, 290, 600, 45, 900, 5, 330]), esperado)

    def test_un_horario_recien_lanzado_no_se_repite(self):
        justo_despues = datetime(2026, 12, 20, 1, 0, 3, tzinfo=TZ)
        marca = datetime(2026, 12, 20, 1, 0, tzinfo=TZ)
        for desde in (None, marca):
            secs, flujos, hora, _ = programa.siguiente(justo_despues, desde=desde)
            self.assertEqual((hora, flujos), ("01:10", ["sports-diario.yml"]))
            self.assertEqual(secs, 9 * 60 + 57)

    def test_lo_muy_atrasado_no_se_lanza_tarde(self):
        # el Reloj estuvo parado 3 horas: lo viejo lo repara el chequeo de salud, no se lanza todo de golpe
        now = datetime(2026, 12, 20, 4, 0, 30, tzinfo=TZ)
        secs, flujos, hora, _ = programa.siguiente(now, desde=datetime(2026, 12, 20, 1, 0, tzinfo=TZ))
        self.assertEqual(hora, "04:50")
        self.assertGreater(secs, 0)

    def test_si_falta_mucho_solo_se_relanza(self):
        with mock.patch.object(programa, "plan", return_value={"01:00": ["short-diario.yml"]}):
            secs, flujos, hora, marca = programa.siguiente(datetime(2026, 12, 20, 2, 0, tzinfo=TZ))
        self.assertEqual((secs, flujos, hora, marca), (5 * 3600 + 40 * 60, [], "", 0))

    def test_cada_produccion_se_lanza_una_vez_al_dia(self):
        veces: dict[str, int] = {}
        for flujos in programa.plan().values():
            for f in flujos:
                veces[f] = veces.get(f, 0) + 1
        self.assertEqual(veces["short-diario.yml"], 1)
        self.assertEqual(veces["largo-diario.yml"], 1)
        self.assertEqual(veces["sports-largo.yml"], 1)
        self.assertEqual(veces["compilacion.yml"], 1)
        self.assertEqual(veces["sports-diario.yml"], 2)   # dos tandas: 4 y 3 Shorts

    def test_se_produce_antes_de_publicar_y_despues_del_cierre_de_fusiones(self):
        horas = [h for h, *_ in programa.PRODUCCION]
        self.assertGreater(min(horas), programa.CIERRE_DE_FUSIONES)
        self.assertLess(max(horas), programa.LISTO_DESDE)
        self.assertLess(programa.LISTO_DESDE, programa.HORAS_SHORTS[0])

    def test_cada_video_tiene_dos_intentos_de_miniatura_antes_de_salir(self):
        p = programa.plan()
        for h in programa.HORAS_SHORTS + [programa.HORA_LARGO]:
            for antes in programa.MINIATURA_ANTES_MIN:
                for flujo in ("sports-miniaturas.yml", "stories-miniaturas.yml"):
                    self.assertIn(flujo, p[programa._mas(h, -antes)])

    def test_disparadores(self):
        texto = "name: x\n# on: no\non:\n  workflow_dispatch:\n    inputs:\n      a:\n  schedule:\n    - cron: '1 * * * *'\njobs:\n  push:\n"
        self.assertEqual(programa.disparadores(texto), {"workflow_dispatch", "schedule"})

    def test_la_regla_detecta_un_horario_propio_y_un_arranque_por_push(self):
        with tempfile.TemporaryDirectory() as d:
            for f in programa.FLUJOS.glob("*.yml"):
                (Path(d) / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
            malo = Path(d) / "sports-largo.yml"
            malo.write_text(malo.read_text(encoding="utf-8").replace(
                "on:\n  workflow_dispatch:", "on:\n  schedule:\n    - cron: '40 7 * * *'\n  push:\n    paths: ['largos-sports/**']\n  workflow_dispatch:", 1),
                encoding="utf-8")
            with mock.patch.object(programa, "FLUJOS", Path(d)):
                err = "\n".join(programa.errores())
        self.assertIn("«sports-largo.yml» tiene horario propio", err)
        self.assertIn("«sports-largo.yml» arranca con un push", err)

    def test_la_regla_detecta_un_flujo_que_github_no_puede_leer(self):
        with tempfile.TemporaryDirectory() as d:
            for f in programa.FLUJOS.glob("*.yml"):
                (Path(d) / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
            malo = Path(d) / "salud.yml"
            malo.write_text(malo.read_text(encoding="utf-8") + '\n        run: python x.py "Historial: algo"\n', encoding="utf-8")
            with mock.patch.object(programa, "FLUJOS", Path(d)):
                self.assertIn("GitHub no puede leer el flujo", "\n".join(programa.errores()))

    def test_la_tabla_trae_todos_los_flujos(self):
        t = programa.tabla()
        for nombre in ("Shorts de Stories", "Largo de Sports", "Chequeo de salud", "Miniatura de Sports", "Análisis de redes"):
            self.assertIn(nombre, t)


class Limites(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        p = mock.patch.object(limites, "ARCHIVO", Path(self.dir.name) / "limites.json")
        p.start()
        self.addCleanup(p.stop)

    def test_reconoce_el_error_de_youtube(self):
        self.assertTrue(limites.es_limite_subidas(
            '<HttpError 400 "The user has exceeded the number of videos they may upload." reason: uploadLimitExceeded>'))
        self.assertFalse(limites.es_limite_subidas("HttpError 403 quotaExceeded"))
        self.assertFalse(limites.es_limite_subidas(RuntimeError("timeout")))

    def test_vigilar_anota_el_limite_y_deja_pasar_el_error(self):
        with redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
            with limites.vigilar("sports"):
                raise RuntimeError("uploadLimitExceeded")
        self.assertTrue(limites.en_pausa("sports"))
        self.assertFalse(limites.en_pausa("stories"))   # cada canal tiene su propio límite

    def test_vigilar_no_anota_otros_errores(self):
        with self.assertRaises(ValueError):
            with limites.vigilar("sports"):
                raise ValueError("otra cosa")
        self.assertFalse(limites.en_pausa("sports"))

    def test_la_pausa_dura_tres_horas(self):
        now = datetime.now(UTC)
        with redirect_stdout(io.StringIO()):
            limites.anotar("stories", now - timedelta(hours=2, minutes=50))
        self.assertTrue(limites.en_pausa("stories"))
        self.assertIn("límite diario", limites.texto_pausa("stories"))
        with redirect_stdout(io.StringIO()):
            limites.anotar("stories", now - timedelta(hours=3, minutes=1))
        self.assertFalse(limites.en_pausa("stories"))
        self.assertEqual(limites.texto_pausa("stories"), "")

    def test_un_archivo_roto_no_detiene_nada(self):
        limites.ARCHIVO.write_text("{esto no es json", encoding="utf-8")
        self.assertFalse(limites.en_pausa("sports"))


class Pendientes(unittest.TestCase):
    """En pausa por el límite de YouTube no se produce nada (antes se producía y fallaba video por video)."""

    def _en_pausa(self, modulo, canal):
        hasta = datetime.now(UTC) + timedelta(hours=2)
        with mock.patch.object(modulo, "al_dia"), mock.patch.object(limites, "hasta", return_value=hasta), \
                mock.patch.object(modulo.subprocess, "run") as run, redirect_stdout(io.StringIO()) as out:
            modulo.main()
        run.assert_not_called()
        self.assertIn("límite diario", out.getvalue())
        self.assertIn(canal, out.getvalue())

    def test_stories(self):
        from enty import pendientes
        self._en_pausa(pendientes, "stories")

    def test_sports(self):
        from sports import pendientes
        self._en_pausa(pendientes, "sports")

    def test_sports_no_graba_voces(self):
        from sports import preparar
        with mock.patch.object(limites, "hasta", return_value=datetime.now(UTC) + timedelta(hours=2)), \
                redirect_stdout(io.StringIO()):
            self.assertEqual(preparar.elegidos(), [])


class Redes(unittest.TestCase):
    """Si la llave de Meta no puede publicar, la copia a redes termina bien y sin intentar nada."""

    def test_stories(self):
        from enty import redes
        with mock.patch.object(redes, "_token", side_effect=RuntimeError("[] Meta respondió 400: sin permiso")), \
                mock.patch.object(redes, "largos") as largos, mock.patch.object(redes, "download_video") as bajar, \
                mock.patch("sys.argv", ["enty.redes"]), redirect_stdout(io.StringIO()) as out:
            redes.main()   # no lanza SystemExit: la corrida queda en verde
        largos.assert_not_called()
        bajar.assert_not_called()
        self.assertEqual(out.getvalue().count("\n"), 1)
        self.assertIn("no puede publicar", out.getvalue())

    def test_sports(self):
        from enty import redes as R
        from sports import redes
        with mock.patch.object(redes, "_setup", return_value=True), \
                mock.patch.object(R, "_token", side_effect=RuntimeError("sin permiso")), \
                mock.patch.object(redes, "largos") as largos, mock.patch.object(redes, "shorts") as shorts, \
                mock.patch("sys.argv", ["sports.redes"]), redirect_stdout(io.StringIO()) as out:
            redes.main()
        largos.assert_not_called()
        shorts.assert_not_called()
        self.assertIn("Enty Sports no puede publicar", out.getvalue())

    def test_con_llave_buena_si_publica(self):
        from enty import redes as R
        from sports import redes
        with mock.patch.object(redes, "_setup", return_value=True), mock.patch.object(R, "_token", return_value="x"), \
                mock.patch.object(redes, "largos", return_value=0) as largos, \
                mock.patch.object(redes, "shorts", return_value=0) as shorts, mock.patch("sys.argv", ["sports.redes"]):
            redes.main()
        largos.assert_called_once()
        shorts.assert_called_once()

    def _corrida(self, reel_ig, limite=20):
        """Corre la copia de Stories con dos Shorts pendientes, sin tocar la red. Devuelve lo que quedó guardado."""
        from enty import redes
        t = (datetime.now(UTC) - timedelta(hours=2)).strftime(chequeo.ISO)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "historial.json"
            f.write_text(json.dumps([{"slug": s, "title_es": s, "publicar_en": t} for s in ("a", "b")]), "utf-8")
            with mock.patch.object(redes, "bloqueo", return_value=None), mock.patch.object(redes, "largos"), \
                    mock.patch.object(redes, "_ultimo_atrasado_stories", return_value=""), \
                    mock.patch.object(redes, "token_report"), mock.patch.object(redes, "caption", return_value=""), \
                    mock.patch.object(redes, "download_video"), mock.patch.object(redes.config, "HISTORY_FILE", f), \
                    mock.patch.object(redes, "facebook_reel", side_effect=lambda v, t: "fb"), \
                    mock.patch.object(redes, "instagram_reel", side_effect=reel_ig), \
                    mock.patch.object(redes, "LIMITE_MIN", limite, create=True), \
                    mock.patch("sys.argv", ["enty.redes"]), redirect_stdout(io.StringIO()):
                try:
                    redes.main()
                except KeyboardInterrupt:
                    pass
            return json.loads(f.read_text("utf-8"))

    def test_si_se_corta_en_instagram_lo_de_facebook_queda_anotado(self):
        a, b = self._corrida(KeyboardInterrupt)   # GitHub cancela la corrida a media subida a Instagram
        self.assertEqual(a.get("facebook_id"), "fb")   # si no, la siguiente corrida lo sube otra vez
        self.assertNotIn("facebook_id", b)

    def test_se_detiene_antes_del_limite_de_github(self):
        a, b = self._corrida(lambda *x: "ig", limite=-1)
        self.assertNotIn("facebook_id", a)
        a, b = self._corrida(lambda *x: "ig")
        self.assertEqual((b.get("facebook_id"), b.get("instagram_id")), ("fb", "ig"))
        yml = (Path(__file__).parent.parent / ".github/workflows/redes.yml").read_text("utf-8")
        from enty import redes
        self.assertGreaterEqual(int(re.search(r"timeout-minutes: (\d+)", yml)[1]) - redes.LIMITE_MIN, 10)

    def test_falta_la_llave(self):
        from enty import redes
        with mock.patch.dict(os.environ, {"META_PAGE_TOKEN": ""}), mock.patch.object(redes, "_PAGE_TOKEN", None):
            self.assertIn("META_PAGE_TOKEN", redes.bloqueo())


class Chequeo(unittest.TestCase):
    AHORA = datetime(2026, 12, 20, 16, 0, tzinfo=UTC)   # 10:00 AM de Ciudad de México

    def _hist(self, horas_atras: float, **extra) -> dict:
        t = (self.AHORA - timedelta(hours=horas_atras)).strftime(chequeo.ISO)
        return {"slug": f"v{horas_atras}", "title_es": "Video", "youtube_id": "y", "publicar_en": t, **extra}

    def _redes(self, meta_ok):
        datos = {"data/historial.json": [self._hist(5), self._hist(1)], "data/historial_largos.json": [],
                 "data/sports/historial.json": [self._hist(5), self._hist(4)], "data/sports/historial_largos.json": [],
                 "data/sports/redes.json": {}}
        rep = chequeo.Reporte()
        env = {"META_PAGE_TOKEN": "x", "SPORTS_META_PAGE_TOKEN": "x"}
        with mock.patch.object(chequeo, "ahora", return_value=self.AHORA), mock.patch.dict(os.environ, env), \
                mock.patch.object(chequeo, "leer_json", side_effect=lambda rel, d: datos.get(rel, d)), \
                mock.patch.object(chequeo, "lanzar") as lanzar:
            chequeo.revisar_redes(rep, False, meta_ok)
        return rep, lanzar

    def test_llave_de_meta_bloqueada_un_aviso_por_canal_y_sin_relanzar(self):
        rep, lanzar = self._redes({"stories": False, "sports": False})
        lanzar.assert_not_called()
        self.assertEqual(rep.alertas, [])          # la alerta de la llave la pone revisar_meta, una sola vez
        self.assertEqual(len(rep.info), 2)
        self.assertTrue(all("esperan la llave nueva" in x for x in rep.info))

    def test_llave_de_meta_buena_relanza_y_avisa_lo_atrasado(self):
        rep, lanzar = self._redes({"stories": True, "sports": True})
        self.assertEqual([c.args[0] for c in lanzar.call_args_list], ["redes.yml", "sports-redes.yml"])
        self.assertEqual(len(rep.alertas), 3)      # los tres videos con más de 3 h de atraso

    def _horarios(self, pausa):
        linea = chequeo.LINEAS[2]                  # Shorts de Sports
        rep = chequeo.Reporte()
        with mock.patch.object(chequeo, "ahora", return_value=self.AHORA), \
                mock.patch.object(chequeo, "leer_json", return_value=[]), \
                mock.patch.object(chequeo, "pendientes", return_value=9), \
                mock.patch.object(limites, "hasta", return_value=pausa), \
                mock.patch.object(chequeo, "lanzar") as lanzar:
            chequeo.revisar_horarios(linea, rep, False)
        return rep, lanzar

    def test_en_pausa_por_el_limite_de_youtube_no_relanza_la_produccion(self):
        rep, lanzar = self._horarios(self.AHORA + timedelta(hours=2))
        lanzar.assert_not_called()
        self.assertTrue(any("límite diario de subidas" in x for x in rep.info))
        self.assertTrue(any("funciones avanzadas" in x for x in rep.alertas))   # el de las 11 ya no alcanza

    def test_sin_pausa_relanza_la_produccion_que_falta(self):
        rep, lanzar = self._horarios(None)
        lanzar.assert_called_once()
        self.assertEqual(lanzar.call_args.args[0], "sports-diario.yml")

    def test_las_lineas_usan_las_horas_de_la_programacion(self):
        for linea in chequeo.LINEAS:
            self.assertEqual(linea["listo_desde"], programa.LISTO_DESDE)
            self.assertIn(linea["horas"], (programa.HORAS_SHORTS, [programa.HORA_LARGO]))
            self.assertIn(linea["tarea"], ("Guiones de Enty Stories", "Guiones de Enty Sports"))

    def test_si_la_programacion_no_se_puede_leer_avisa(self):
        rep = chequeo.Reporte()
        with mock.patch.object(chequeo, "flujo_activo", return_value=True), \
                mock.patch.object(programa, "siguiente", side_effect=ValueError("hora mal escrita")):
            chequeo.revisar_reloj(rep, True)
        self.assertTrue(any("salud/programa.py" in x for x in rep.alertas))

    # --- el relevo del Reloj (20 dic: el chequeo de las 6:15 AM dijo «el Reloj se había detenido» y no era cierto)

    def _reloj(self, vistas):
        rep = chequeo.Reporte()
        with mock.patch.object(chequeo, "flujo_activo", side_effect=vistas) as activo, \
                mock.patch.object(chequeo.time, "sleep") as dormir, \
                mock.patch.object(chequeo.time, "monotonic", side_effect=range(0, 1000, 10)), \
                mock.patch.object(chequeo, "lanzar") as lanzar:
            chequeo.revisar_reloj(rep, False)
        return rep, lanzar, activo, dormir

    def test_el_relevo_del_reloj_no_es_un_reloj_detenido(self):
        rep, lanzar, _, dormir = self._reloj([False, True])   # entre una corrida y la siguiente no se ve ninguna
        lanzar.assert_not_called()
        dormir.assert_called_once()
        self.assertIn("El Reloj de Enty está corriendo.", rep.ok)
        self.assertEqual(rep.info, [])

    def test_si_el_reloj_no_aparece_tras_la_espera_se_lanza(self):
        rep, lanzar, activo, _ = self._reloj([False] * 20)
        lanzar.assert_called_once()
        self.assertEqual(lanzar.call_args.args[0], "reloj.yml")
        self.assertGreaterEqual(activo.call_count, 3)          # miró varias veces antes de darlo por detenido

    # --- la compilación (20 dic: la pausa por el límite de YouTube la frenó a las 3:40 AM y nadie la retomaba)

    def _compilacion(self, cuentos=12, hecha=False, pausa=None, ahora=None):
        ahora = ahora or self.AHORA
        shorts = [self._hist(30 + i, facebook_id="f") for i in range(cuentos)]
        largos = [{"compilacion": True, "date": "2026-12-20", "youtube_id": "y",
                   "publicar_en": "2026-12-21T00:00:00Z"}] if hecha else []
        datos = {"data/historial.json": shorts, "data/historial_largos.json": largos}
        rep = chequeo.Reporte()
        with mock.patch.object(chequeo, "ahora", return_value=ahora), \
                mock.patch.object(chequeo, "leer_json", side_effect=lambda rel, d: datos.get(rel, d)), \
                mock.patch.object(limites, "hasta", return_value=pausa), \
                mock.patch.object(chequeo, "lanzar") as lanzar:
            chequeo.revisar_compilacion(rep, False)
        return rep, lanzar

    def test_la_compilacion_que_falta_se_vuelve_a_lanzar(self):
        rep, lanzar = self._compilacion()
        lanzar.assert_called_once()
        self.assertEqual(lanzar.call_args.args[0], "compilacion.yml")

    def test_la_compilacion_no_se_lanza_durante_la_pausa_de_youtube(self):
        rep, lanzar = self._compilacion(pausa=self.AHORA + timedelta(hours=1))
        lanzar.assert_not_called()
        self.assertTrue(any("límite diario de subidas" in x for x in rep.info))

    def test_la_compilacion_ya_hecha_no_se_repite(self):
        rep, lanzar = self._compilacion(hecha=True)
        lanzar.assert_not_called()
        self.assertTrue(any("compilación" in x for x in rep.ok))

    def test_sin_cuentos_suficientes_no_hay_compilacion_que_retomar_ni_ruido(self):
        rep, lanzar = self._compilacion(cuentos=programa.MIN_CUENTOS_COMPILACION - 1)
        lanzar.assert_not_called()
        self.assertEqual((rep.ok, rep.info, rep.alertas, rep.reparado), ([], [], [], []))

    def test_la_compilacion_no_se_lanza_si_ya_no_alcanza_a_salir(self):
        tarde = datetime(2026, 12, 20, 23, 0, tzinfo=UTC)      # 5:00 PM: sale a las 6:00 PM
        temprano = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)    # 3:00 AM: todavía no se produce
        for cuando in (tarde, temprano):
            rep, lanzar = self._compilacion(ahora=cuando)
            lanzar.assert_not_called()

    def test_cuentos_para_compilar_ya_publicados_y_copiados_a_facebook(self):
        hist = [self._hist(5, facebook_id="f"), self._hist(4), self._hist(-3, facebook_id="f"),
                {"slug": "sin-subir", "publicar_en": "2026-12-01T00:00:00Z", "facebook_id": "f"}]
        self.assertEqual([e["slug"] for e in programa.cuentos_para_compilar(hist, self.AHORA)], ["v5"])

    def test_cada_flujo_de_produccion_tiene_quien_lo_retome(self):
        """Un flujo que la pausa de YouTube (o un fallo) deja sin hacer lo vuelve a lanzar el chequeo de salud."""
        retoma = {linea["flujo"] for linea in chequeo.LINEAS} | {chequeo.COMPILACION["flujo"]}
        self.assertEqual({flujo for _, flujo, *_ in programa.PRODUCCION} - retoma, set())


if __name__ == "__main__":
    unittest.main()
