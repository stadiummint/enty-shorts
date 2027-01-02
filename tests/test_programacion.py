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
        self.assertEqual(veces["sports-diario.yml"], 2)   # dos tandas: 4 y 4 Shorts

    def test_se_produce_antes_de_publicar_y_despues_del_cierre_de_fusiones(self):
        # el largo de Sports sale al día siguiente: se produce de día, cuando los Shorts en 3D ya soltaron las máquinas
        horas = [h for h, *_ in programa.PRODUCCION]
        self.assertEqual([f for _, f, *_ in programa.PRODUCCION_DE_DIA], ["sports-largo.yml", "stories-3d.yml", "stories-3d.yml"])
        self.assertGreater(min(h for h, *_ in programa.PRODUCCION_DE_DIA), programa.HORAS_SHORTS[1])
        self.assertGreater(min(horas), programa.CIERRE_DE_FUSIONES)
        self.assertLess(max(horas), programa.LISTO_DESDE)
        self.assertLess(programa.LISTO_DESDE, programa.HORAS_SHORTS[0])

    def test_cada_video_tiene_dos_intentos_de_miniatura_antes_de_salir(self):
        p = programa.plan()
        for h in programa.HORAS_SHORTS + [programa.HORA_LARGO]:
            for antes in programa.MINIATURA_ANTES_MIN:
                for flujo in ("sports-miniaturas.yml", "stories-miniaturas.yml"):
                    self.assertIn(flujo, p[programa._mas(h, -antes)])

    def test_el_short_de_sports_de_la_1_am_tiene_miniatura(self):
        p = programa.plan()
        for antes in programa.MINIATURA_ANTES_MIN:
            hora = programa._mas("01:00", -antes)
            self.assertIn("sports-miniaturas.yml", p[hora])
            self.assertNotIn("stories-miniaturas.yml", p[hora])   # Stories no tiene Short a esa hora

    def test_el_octavo_short_de_sports_va_a_la_1_am_del_dia_siguiente(self):
        from unittest import mock
        from datetime import datetime
        from zoneinfo import ZoneInfo
        from sports import config, publicar
        tz = ZoneInfo("America/Mexico_City")
        hoy = [datetime(2026, 12, 28, int(h[:2]), int(h[3:]), tzinfo=tz).astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")
               for h in programa.HORAS_SHORTS]
        ahora = datetime(2026, 12, 28, 3, 20, tzinfo=tz)
        with mock.patch.object(config, "SCHEDULE", programa.HORAS_SHORTS_SPORTS), \
                mock.patch.object(publicar, "datetime", wraps=datetime) as dt:
            dt.now.return_value = ahora
            self.assertEqual(publicar.next_slot(set(hoy)), "2026-12-29T07:00:00Z")   # 1:00 AM del 29 dic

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
        from salud import refrescar
        with mock.patch.object(refrescar, "al_dia"), mock.patch.object(limites, "hasta", return_value=datetime.now(UTC) + timedelta(hours=2)), \
                redirect_stdout(io.StringIO()):
            self.assertEqual(preparar.elegidos(), [])


class Redes(unittest.TestCase):
    """Si la llave de Meta no puede publicar, la copia a redes termina bien y sin intentar nada."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        p = mock.patch.object(limites, "ARCHIVO", Path(self.dir.name) / "limites.json")
        p.start()
        self.addCleanup(p.stop)

    def test_stories(self):
        from enty import redes
        with mock.patch.object(redes, "_token", side_effect=RuntimeError("[] Meta respondió 400: sin permiso")), \
                mock.patch.object(redes, "download_video") as bajar, \
                mock.patch("sys.argv", ["enty.redes"]), redirect_stdout(io.StringIO()) as out:
            redes.main()   # no lanza SystemExit: la corrida queda en verde
        bajar.assert_not_called()
        self.assertEqual(out.getvalue().count("\n"), 1)
        self.assertIn("no puede publicar", out.getvalue())

    def test_sports(self):
        from enty import redes as R
        from sports import redes
        with mock.patch.object(redes, "_setup", return_value=True), \
                mock.patch.object(R, "_token", side_effect=RuntimeError("sin permiso")), \
                mock.patch.object(R, "facebook") as facebook, \
                mock.patch("sys.argv", ["sports.redes"]), redirect_stdout(io.StringIO()) as out:
            redes.main()
        facebook.assert_not_called()
        self.assertIn("Enty Sports no puede publicar", out.getvalue())

    def test_con_llave_buena_si_publica(self):
        from enty import redes as R
        from sports import redes
        with mock.patch.object(redes, "_setup", return_value=True), mock.patch.object(R, "_token", return_value="x"), \
                mock.patch.object(R, "facebook", return_value=0) as facebook, mock.patch("sys.argv", ["sports.redes"]):
            redes.main()
        facebook.assert_called_once()

    def test_falta_la_llave(self):
        from enty import redes
        with mock.patch.dict(os.environ, {"META_PAGE_TOKEN": ""}), mock.patch.object(redes, "_PAGE_TOKEN", None):
            self.assertIn("META_PAGE_TOKEN", redes.bloqueo())


FRENO = RuntimeError('[fb publicar] Meta respondió 400: {"message": "Limitamos la frecuencia con la que puedes '
                     'publicar", "type": "OAuthException", "code": 368}')


class CopiaARedes(unittest.TestCase):
    """24 dic: al volver la llave salieron 14 videos por página casi juntos y Facebook dejó de aceptar (código 368).
    28 dic: uno cada dos horas tampoco bastó; frenó a Stories tras el quinto del día.
    29 dic, SM: 4 al día por canal (9 AM, 1, 5 y 9 PM), solo videos nuevos."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.d = Path(self.dir.name)
        p = mock.patch.object(limites, "ARCHIVO", self.d / "limites.json")
        p.start()
        self.addCleanup(p.stop)

    @staticmethod
    def _t(hora, dia=28):
        """La hora de Ciudad de México de un día de prueba."""
        h, m, *s = map(int, hora.split(":"))
        return datetime(2026, 12, dia, h, m, *s, tzinfo=TZ)

    def _v(self, slug, hora, dia=28, **extra):
        return {"slug": slug, "title_es": slug, "publicar_en": self._t(hora, dia).astimezone(UTC).strftime(chequeo.ISO), **extra}

    def _pon(self, cortos=(), largos=()):
        """Lo que ya se produjo. Lo que cada corrida anota se queda para la siguiente."""
        (self.d / "historial.json").write_text(json.dumps(list(cortos)), "utf-8")
        (self.d / "historial_largos.json").write_text(json.dumps(list(largos)), "utf-8")
        (self.d / "redes.json").unlink(missing_ok=True)

    def _sube(self, red, errores):
        def f(video, *a):
            self.subidos.append(f"{red}:{video}")
            exc = errores.get(video, errores.get(red))
            if exc:
                raise exc
            return "id"
        return f

    def _corrida(self, canal, cuando, **errores):
        """Una corrida completa de la copia a esa hora, sin tocar la red. Devuelve lo que intentó subir, en orden."""
        from enty import redes as R
        from sports import redes as S
        self.subidos, self.roja = [], False
        cfg = (R if canal == "stories" else S).config
        with mock.patch.object(limites, "ahora", return_value=cuando.astimezone(UTC), create=True), \
                mock.patch.object(R, "bloqueo", return_value=None), mock.patch.object(R, "token_report"), \
                mock.patch.object(S, "_setup", return_value=True), \
                mock.patch.object(R, "download_video", side_effect=lambda slug, d: slug), \
                mock.patch.object(R, "facebook_reel", side_effect=self._sube("fb", errores)), \
                mock.patch.object(R, "facebook_video", side_effect=self._sube("fb", errores)), \
                mock.patch.object(R, "instagram_reel", side_effect=self._sube("ig", errores)), \
                mock.patch.object(cfg, "HISTORY_FILE", self.d / "historial.json"), \
                mock.patch.object(cfg, "DATA", self.d), \
                mock.patch.object(S, "HIST_LARGOS", self.d / "historial_largos.json"), \
                mock.patch.object(S, "ESTADO", self.d / "redes.json"), \
                mock.patch("sys.argv", ["redes"]), redirect_stdout(io.StringIO()):
            try:
                (R if canal == "stories" else S).main()
            except SystemExit:
                self.roja = True
            except KeyboardInterrupt:
                pass
        return self.subidos

    def _fb(self, *a, **k):
        return [x[3:] for x in self._corrida(*a, **k) if x.startswith("fb:")]

    # --- Facebook: qué sale y cuándo

    def _dia(self, canal, flujo):
        """Todas las corridas de un día, desde las 7 AM: lo que intentó subir a Facebook y a qué hora."""
        horas = [h for h, flujos in programa.plan().items() if flujo in flujos]
        horas = [(h, 28) for h in horas if h >= "07:00"] + [(h, 29) for h in horas if h < "07:00"]
        return [(h, x) for h, dia in horas for x in self._fb(canal, self._t(h, dia))]

    def test_a_facebook_van_cuatro_videos_nuevos_al_dia_y_ningun_atrasado(self):
        viejos = [self._v(f"viejo{i}", h, 20 + i) for i in range(6) for h in ("09:00", "11:00")]
        nuevos = [self._v(h, h) for h in programa.HORAS_SHORTS]
        largos = [self._v("largo", programa.HORA_LARGO), self._v("compilación", programa.HORA_COMPILACION)]
        for canal, flujo in (("stories", "redes.yml"), ("sports", "sports-redes.yml")):
            with self.subTest(canal):
                self._pon(viejos + nuevos + [self._v("de-la-1-am", "01:00", 29)], largos)
                self.assertEqual(self._dia(canal, flujo),
                                 [("09:01", "09:00"), ("13:02", "largo"), ("17:01", "17:00"), ("21:01", "21:00")])
                limites.ARCHIVO.unlink()

    def test_una_corrida_de_mas_no_sube_otro_video(self):
        """26 dic: el chequeo relanzó la copia entre dos horarios, Facebook recibió 11 videos en 2 horas y frenó."""
        self._pon([self._v("viejo", "09:00", 27), self._v("7", "07:00"), self._v("9", "09:00"), self._v("11", "11:00")])
        self.assertEqual([self._fb("sports", self._t(h)) for h in ("07:01", "08:46", "09:01", "09:20", "11:01", "12:15")],
                         [[], [], ["9"], [], [], []])

    def test_lo_que_falla_a_su_hora_se_reintenta_en_las_tres_horas_siguientes_y_ya(self):
        """Más tarde quedaría pegado al siguiente video."""
        self._pon([self._v("a", "09:00"), self._v("b", "21:00")])
        corte = RuntimeError("se cortó la conexión")
        self.assertEqual(self._fb("sports", self._t("09:01"), fb=corte), ["a"])
        self.assertTrue(self.roja)
        self.assertEqual(self._fb("sports", self._t("11:01")), ["a"])
        self.assertEqual(self._fb("sports", self._t("21:01"), fb=corte), ["b"])
        self.assertEqual(self._fb("sports", self._t("07:01", 29)), [])

    def test_si_se_corta_en_instagram_lo_de_facebook_queda_anotado(self):
        self._pon([self._v("a", "09:00")])
        self._corrida("stories", self._t("09:01"), ig=KeyboardInterrupt())   # GitHub cancela a media subida
        self.assertEqual(self._corrida("stories", self._t("09:20")), ["ig:a"])   # si no, se repetiría en Facebook

    def test_sin_horario_se_copia_cuando_ya_es_publico_en_youtube(self):
        """Con la aprobación a mano (ENTY_AUTO_SCHEDULE=0) los videos no llevan «publicar_en»."""
        from enty import redes
        self._pon([{"slug": x, "title_es": x, "youtube_id": f"yt-{x}"} for x in ("aprobado", "por-aprobar")])
        with mock.patch.object(redes, "public_on_youtube", return_value={"yt-aprobado"}):
            self.assertEqual(self._corrida("stories", self._t("07:01")), ["ig:aprobado"])
            self.assertEqual(self._corrida("stories", self._t("09:01")), ["fb:aprobado"])

    def test_sin_horario_tambien_va_uno_por_turno(self):
        from enty import redes
        self._pon([{"slug": x, "title_es": x, "youtube_id": x, "instagram_id": "i"} for x in "abc"])
        with mock.patch.object(redes, "public_on_youtube", side_effect=set):
            self.assertEqual([self._fb("stories", self._t(h)) for h in ("09:01", "09:20", "11:01", "13:02")],
                             [["a"], [], [], ["b"]])

    # --- Facebook frena

    def test_reconoce_el_freno_de_facebook(self):
        self.assertTrue(limites.es_freno_facebook(FRENO))
        self.assertFalse(limites.es_freno_facebook('[fb subir] Meta respondió 413: {"code": 1}'))

    def test_si_facebook_frena_espera_sin_marcar_error_e_instagram_sigue(self):
        self._pon([self._v("a", "09:00"), self._v("b", "13:00")])
        self.assertEqual(self._corrida("stories", self._t("09:01"), fb=FRENO), ["fb:a", "ig:a"])
        self.assertFalse(self.roja)
        self.assertEqual(self._corrida("stories", self._t("13:02")), ["ig:b"])

    def test_la_pausa_es_por_canal(self):
        self._pon([self._v("a", "09:00")])
        self._corrida("sports", self._t("09:01"), fb=FRENO)
        self.assertEqual(self._fb("sports", self._t("11:01")), [])
        self.assertEqual(self._fb("stories", self._t("11:01")), ["a"])

    def test_la_pausa_termina_antes_del_horario_en_que_empezo(self):
        """25 dic: la pausa acababa a las 9:01:19 PM, la copia arrancó a las 9:01:15 y no se probó hasta las 11:30."""
        self._pon([self._v("a", "13:00"), self._v("b", "21:00")])
        self._corrida("sports", self._t("15:01:19"), fb=FRENO)
        self.assertEqual(self._fb("sports", self._t("21:01:01")), ["b"])

    def test_la_pausa_crece_si_facebook_sigue_frenando(self):
        def horas():
            return round((limites.hasta_facebook("sports") - limites.ahora()).total_seconds() / 3600, 1)
        with redirect_stdout(io.StringIO()):
            for esperado in (5.8, 11.8, 23.8, 23.8):
                limites.anotar_freno_facebook("sports")
                self.assertEqual(horas(), esperado)
            limites.facebook_acepto("sports")
            self.assertIsNone(limites.hasta_facebook("sports"))
            limites.anotar_freno_facebook("sports")
        self.assertEqual(horas(), 5.8)

    def test_la_pausa_de_facebook_no_detiene_la_produccion_de_youtube(self):
        with redirect_stdout(io.StringIO()):
            limites.anotar_freno_facebook("sports")
        self.assertFalse(limites.en_pausa("sports"))

    # --- Instagram (no cambia con lo de Facebook)

    def _ig(self, *a, **k):
        return [x[3:] for x in self._corrida(*a, **k) if x.startswith("ig:")]

    def test_a_instagram_no_van_mas_de_dos_por_corrida_y_primero_lo_nuevo(self):
        self._pon([self._v("viejo", "07:00", 24)] + [self._v(h, h) for h in ("07:00", "09:00", "11:00")])
        self.assertEqual(self._ig("stories", self._t("11:01")), ["11:00", "09:00"])
        self.assertEqual(self._ig("stories", self._t("13:02")), ["07:00", "viejo"])

    def test_salen_tres_atrasados_de_instagram_al_dia(self):
        self._pon([self._v(f"viejo{i}", "07:00", 20 + i) for i in range(5)])
        horas = [h for h, flujos in programa.plan().items() if "redes.yml" in flujos]
        self.assertEqual([x for h in horas for x in self._ig("stories", self._t(h))], ["viejo0", "viejo1", "viejo2"])

    def test_si_la_cuenta_de_instagram_no_responde_se_intenta_una_vez_por_corrida(self):
        """25 dic, 9:06 AM: Meta dejó de encontrar la cuenta y cada corrida lo intentaba con cada Short."""
        no_existe = RuntimeError('[ig contenedor] Meta respondió 400: {"message": "Unsupported post request. Object with '
                                 'ID does not exist", "code": 100, "error_subcode": 33}')
        self._pon([self._v("a", "07:00"), self._v("b", "09:00")])
        self.assertEqual(self._ig("stories", self._t("09:01"), ig=no_existe), ["b"])
        self.assertTrue(self.roja)   # esto sí hay que mirarlo

    # --- los flujos

    def test_se_detiene_antes_del_limite_de_github(self):
        from enty import redes
        self._pon([self._v("a", "07:00")])
        with mock.patch.object(redes, "LIMITE_MIN", -1):
            self.assertEqual(self._ig("stories", self._t("07:01")), [])
        yml = (Path(__file__).parent.parent / ".github/workflows/redes.yml").read_text("utf-8")
        self.assertGreaterEqual(int(re.search(r"timeout-minutes: (\d+)", yml)[1]) - redes.LIMITE_MIN, 10)

    def test_la_corrida_lee_y_guarda_la_pausa(self):
        for yml in ("redes.yml", "sports-redes.yml"):
            t = (Path(__file__).parent.parent / ".github/workflows" / yml).read_text("utf-8")
            self.assertRegex(t, r"salud\.guardar .*data/limites\.json")
            self.assertRegex(t, r"checkout@v4\n\s+with:\n\s+ref: main")   # en fila de espera, sin esto lee datos viejos


class InstagramRecibe(unittest.TestCase):
    """Cómo le llega el video a Instagram, con una Meta de mentira que responde como la de verdad."""

    def _publica(self, *, enlace="FINISHED", subida=400, publicar=200):
        """Devuelve el id publicado (o el error) y por dónde se intentó cada vez."""
        from enty import redes as R
        self.pasos = []

        def resp(codigo, datos):
            return mock.Mock(status_code=codigo, json=lambda: datos)

        def post(url, params=None, data=None, **k):
            if url.endswith("/media_publish"):
                self.pasos.append("publicar")
                return resp(publicar, {"id": "reel"} if publicar == 200 else {"error": {"message": "falla"}})
            if url.endswith("/media"):
                if "video_url" in data:
                    self.pasos.append(data["video_url"])
                    return resp(200, {"id": "por-enlace"})
                return resp(200, {"id": "por-archivo", "uri": "https://rupload/x"})
            self.pasos.append("archivo")
            return resp(subida, {"success": True} if subida == 200 else {"debug_info": {"type": "ProcessingFailedError"}})

        def get(url, **k):
            return resp(200, {"status_code": enlace if url.endswith("por-enlace") else "FINISHED", "status": "x"})

        with tempfile.TemporaryDirectory() as d, mock.patch.object(R, "_token", return_value="t"), \
                mock.patch.object(R.requests, "post", side_effect=post), \
                mock.patch.object(R.requests, "get", side_effect=get), \
                mock.patch.object(R.time, "sleep"), redirect_stdout(io.StringIO()):
            video = Path(d) / "un-cuento.mp4"
            video.write_bytes(b"x")
            try:
                return R.instagram_reel(video, "texto", 30)
            except RuntimeError as exc:
                return exc

    ENLACE = "https://github.com/stadiummint/enty-shorts/releases/download/videos/un-cuento.mp4"

    def test_instagram_baja_el_video_del_release(self):
        # 31 dic: Meta rechazó el archivo de dos Shorts en 5 y 3 corridas seguidas y por enlace los aceptó a la primera.
        self.assertEqual(self._publica(), "reel")
        self.assertEqual(self.pasos, [self.ENLACE, "publicar"])

    def test_si_el_enlace_falla_se_sube_el_archivo(self):
        self.assertEqual(self._publica(enlace="ERROR", subida=200), "reel")
        self.assertEqual(self.pasos, [self.ENLACE, self.ENLACE, "archivo", "publicar"])

    def test_si_falla_al_publicar_no_se_repite(self):
        # Repetirlo podría dejar el mismo Reel dos veces.
        self.assertIsInstance(self._publica(publicar=500), RuntimeError)
        self.assertEqual(self.pasos, [self.ENLACE, "publicar"])


class Analisis(unittest.TestCase):
    def test_un_video_con_comentarios_no_pierde_sus_vistas(self):
        """27 dic: a dos Reels de Sports los comentaron, la llave no puede leer comentarios y Meta negó todo el dato."""
        from enty import analisis

        def meta(url, **q):
            if "comments" in q.get("fields", ""):
                return {"error": {"message": "(#200) Missing Permissions"}}
            return {"data": []} if "insights" in url else {"views": 7441, "likes": {"summary": {"total_count": 9}}}
        with mock.patch.object(analisis, "_get", side_effect=meta):
            r = analisis.facebook("1")
        self.assertEqual((r["vistas"], r["likes"], r["comentarios"], r["error"]), (7441, 9, None, None))


class Chequeo(unittest.TestCase):
    AHORA = datetime(2026, 12, 20, 16, 0, tzinfo=UTC)   # 10:00 AM de Ciudad de México

    def setUp(self):   # sin esto, una pausa de verdad anotada en main cambiaría el resultado de las pruebas
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        p = mock.patch.object(limites, "ARCHIVO", Path(self.dir.name) / "limites.json")
        p.start()
        self.addCleanup(p.stop)

    def _hist(self, horas_atras: float, **extra) -> dict:
        t = (self.AHORA - timedelta(hours=horas_atras)).strftime(chequeo.ISO)
        return {"slug": f"v{horas_atras}", "title_es": "Video", "youtube_id": "y", "publicar_en": t, **extra}

    def _redes(self, meta_ok, sports_redes=None, horas=(5, 1)):   # Sports no tiene Instagram: solo le falta Facebook
        cortos = [self._hist(h) for h in horas]
        datos = {"data/historial.json": cortos, "data/historial_largos.json": [],
                 "data/sports/historial.json": cortos, "data/sports/historial_largos.json": [],
                 "data/sports/redes.json": sports_redes or {}}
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

    def _lanzados(self, lanzar):
        return [c.args[0] for c in lanzar.call_args_list]

    def test_relanza_por_instagram_pero_no_por_la_fila_de_facebook(self):
        rep, lanzar = self._redes({"stories": True, "sports": True})
        self.assertEqual(self._lanzados(lanzar), ["redes.yml"])
        self.assertEqual(len(rep.alertas), 1)      # el Short de Stories de hace 5 h, por Instagram
        self.assertIn("a Instagram", rep.alertas[0])
        self.assertTrue(any("Enty Sports: 1 video(s)" in x and "no entraron a Facebook" in x for x in rep.info))
        self.assertFalse(any("todo lo que le toca" in x for x in rep.ok))

    def test_lo_que_no_va_a_facebook_no_cuenta_como_faltante(self):
        """Desde el 29 dic solo van los de las 9 AM, 1, 5 y 9 PM; el de las 9 PM de ayer entró."""
        self.AHORA = datetime(2026, 12, 20, 14, 0, tzinfo=UTC)   # 8:00 AM
        rep, _ = self._redes({"stories": False, "sports": True}, {"v11": {"facebook_id": "f"}}, horas=(11, 1, 35))
        self.assertTrue(any("Enty Sports: todo lo que le toca" in x for x in rep.ok))

    def _facebook(self, **datos):
        limites.ARCHIVO.write_text(json.dumps({"stories": datos, "sports": datos}), "utf-8")
        with mock.patch.object(limites, "ahora", return_value=self.AHORA, create=True):
            return self._redes({"stories": True, "sports": True})

    def _hace(self, horas):
        return (self.AHORA - timedelta(hours=horas)).strftime(chequeo.ISO)

    def test_si_facebook_frena_no_relanza_por_facebook(self):
        rep, lanzar = self._facebook(facebook_en=self._hace(1), facebook_veces=1)
        self.assertEqual(self._lanzados(lanzar), ["redes.yml"])   # por Instagram, que sí acepta
        self.assertEqual(sum("Facebook frenó" in x for x in rep.info), 2)   # hasta cuándo es la pausa
        self.assertFalse(any("Facebook" in x.replace("a Facebook e Instagram»", "") for x in rep.alertas))

    def test_si_facebook_sigue_frenando_a_la_tercera_avisa_una_vez_por_canal(self):
        rep, _ = self._facebook(facebook_en=self._hace(1), facebook_veces=3)
        self.assertEqual(sum("restricción" in x for x in rep.alertas), 2)

    def test_avisa_si_facebook_lleva_mas_de_un_dia_sin_recibir_nada_y_no_es_el_freno(self):
        for horas, avisos in ((20, 0), (27, 2)):
            rep, _ = self._facebook(facebook_subio_en=self._hace(horas), facebook_veces=0)
            self.assertEqual(sum("más de un día" in x for x in rep.alertas), avisos)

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
            self.assertIn(linea["horas"], (programa.HORAS_SHORTS, programa.HORAS_SHORTS_SPORTS, [programa.HORA_LARGO]))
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
        shorts = [self._hist(30 + i) for i in range(cuentos)]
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

    def test_se_compilan_todos_los_cuentos_publicados_en_youtube_esten_o_no_en_facebook(self):
        """29 dic, SM: a Facebook van solo 4 al día; si contaran solo esos, a la compilación no le entrarían cuentos."""
        hist = [self._hist(5, facebook_id="f"), self._hist(4), self._hist(-3),
                {"slug": "sin-subir", "publicar_en": "2026-12-01T00:00:00Z"}]
        self.assertEqual([e["slug"] for e in programa.cuentos_para_compilar(hist, self.AHORA)], ["v5", "v4"])

    def test_cada_flujo_de_produccion_tiene_quien_lo_retome(self):
        """Un flujo que la pausa de YouTube (o un fallo) deja sin hacer lo vuelve a lanzar el chequeo de salud."""
        retoma = {linea["flujo"] for linea in chequeo.LINEAS} | {chequeo.COMPILACION["flujo"]}
        # el 3D de Stories no publica: lo retoma su repaso de las 11:20 PM y, si aun así falta, el cuento sale en 2D
        self.assertEqual({flujo for _, flujo, *_ in programa.PRODUCCION + programa.PRODUCCION_DE_DIA} - retoma, {"stories-3d.yml"})


if __name__ == "__main__":
    unittest.main()
