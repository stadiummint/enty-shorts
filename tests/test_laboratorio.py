"""Pruebas del laboratorio de arranque de Enty Sports (SM, 29 dic): cada día la mitad de los Shorts sale como dice la
guía y la otra mitad con el cambio de la semana, y cada noche se mide cuál retiene más.

  python -m unittest tests.test_laboratorio -v

No tocan la red ni graban voces: las voces y los horarios se sustituyen en la orilla (voz.synthesize, el reloj).
"""
import copy
import io
import json
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

from sports import calidad2d, config, guion, ilustrado, laboratorio, preparar, publicar

PRUEBA = {"id": "afirma", "nombre": "Apertura que afirma", "desde": "2026-12-31", "hasta": "2027-01-06",
          "cambio": "La primera escena dice el dato como afirmación, sin pregunta."}
# Horarios del 31 de diciembre de 2026 y del 1 de enero de 2027 (Ciudad de México va 6 horas atrás de UTC)
JUE_7AM, JUE_9AM, JUE_9PM, JUE_1AM = ("2026-12-31T13:00:00Z", "2026-12-31T15:00:00Z", "2027-01-01T03:00:00Z",
                                      "2026-12-31T07:00:00Z")
VIE_7AM, MIE_7AM = "2027-01-01T13:00:00Z", "2026-12-30T13:00:00Z"
AFIRMA_ES = "El penal lo inventó un portero: William McCrum, en Irlanda, hace más de un siglo."
AFIRMA_EN = "A goalkeeper invented the penalty kick: William McCrum, in Ireland, over a century ago."
BASE = {
    "slug": "prueba-del-laboratorio", "deporte": "futbol", "tema": "reglas",
    "title_es": "¿Quién inventó el penal? ⚽", "title_en": "Who invented the penalty kick? ⚽",
    "description_es": "El penal lo propuso un portero irlandés en 1890.",
    "description_en": "An Irish goalkeeper proposed the penalty kick in 1890.",
    "fuentes": ["https://example.org/a", "https://example.org/b"],
    "scenes": [
        {"narration_es": "¿Sabías que el penal lo inventó un portero? Fue William McCrum, en Irlanda.",
         "narration_en": "Did you know a goalkeeper invented the penalty kick? It was William McCrum, in Ireland.",
         "visual": {"tipo": "pregunta"}, "dibujo": {"lugar": "pregunta", "accion": "pensar", "objeto": "balon"},
         "sonido": "silbato"},
        {"narration_es": "En mil ochocientos noventa, los defensas paraban goles con la mano y casi no pasaba nada.",
         "narration_en": "In eighteen ninety, defenders stopped goals with their hands and almost nothing happened.",
         "visual": {"tipo": "numero", "valor": "1890"},
         "dibujo": {"lugar": "estadio", "porteria": "sin_red", "cifra": {"valor": "1890", "etiqueta": "AÑO"}},
         "sonido": "golpe"},
        {"narration_es": "McCrum propuso un tiro libre directo, sin barrera, frente al portero.",
         "narration_en": "McCrum proposed a direct free kick, with no wall, facing the goalkeeper.",
         "visual": {"tipo": "icono"}, "dibujo": {"lugar": "estadio", "porteria": True, "accion": "senalar"},
         "sonido": "whoosh"},
        {"narration_es": "Al principio se burlaron de la idea, pero un año después ya era regla.",
         "narration_en": "At first people mocked the idea, but a year later it was already a rule.",
         "visual": {"tipo": "numero", "valor": "1891"},
         "dibujo": {"lugar": "estadio", "porteria": True, "cifra": {"valor": "1891", "etiqueta": "AÑO"}},
         "sonido": "redoble"},
        {"narration_es": "Así que el castigo más temido lo pidió un portero. ¿Tú lo cobrarías? Comenta.",
         "narration_en": "So the most feared punishment was a goalkeeper's idea. Would you take it? Comment below.",
         "visual": {"tipo": "cierre"}, "dibujo": {"lugar": "estadio", "porteria": True, "accion": "festejar"},
         "sonido": "campana"},
    ],
    "variantes": {"afirma": {"scenes": {"1": {"narration_es": AFIRMA_ES, "narration_en": AFIRMA_EN}}}},
}


def con_variante(**cambios) -> dict:
    """El guion de prueba con la escena 1 de su variante cambiada."""
    g = copy.deepcopy(BASE)
    g["variantes"]["afirma"]["scenes"]["1"].update(cambios)
    return g


class ConCalendario(unittest.TestCase):
    """Cada prueba corre con un calendario propio: el del repositorio cambia cada semana."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.calendario = Path(self.tmp.name) / "laboratorio.json"
        self.calendario.write_text(json.dumps({"pruebas": [PRUEBA]}), encoding="utf-8")
        parche = mock.patch.object(laboratorio, "CALENDARIO", self.calendario)
        parche.start()
        self.addCleanup(parche.stop)


class Calendario(ConCalendario):
    def test_la_prueba_activa_es_la_que_cubre_esa_fecha(self):
        self.assertEqual(laboratorio.prueba_del(date(2026, 12, 31))["id"], "afirma")   # el primer día
        self.assertEqual(laboratorio.prueba_del(date(2027, 1, 6))["id"], "afirma")     # el último, incluido
        self.assertIsNone(laboratorio.prueba_del(date(2026, 12, 30)))
        self.assertIsNone(laboratorio.prueba_del(date(2027, 1, 7)))

    def test_sin_calendario_no_hay_prueba(self):
        self.calendario.unlink()
        self.assertIsNone(laboratorio.prueba_del(date(2026, 12, 31)))

    def test_un_calendario_roto_no_tumba_la_produccion(self):
        self.calendario.write_text("{ esto no es JSON", encoding="utf-8")
        self.assertIsNone(laboratorio.prueba_del(date(2026, 12, 31)))

    def test_el_calendario_del_repositorio_se_puede_leer(self):
        with mock.patch.object(laboratorio, "CALENDARIO", config.DATA / "laboratorio.json"):
            pruebas = laboratorio.pruebas()
        self.assertTrue(pruebas)
        for p in pruebas:
            self.assertLessEqual(date.fromisoformat(p["desde"]), date.fromisoformat(p["hasta"]), p["id"])
            self.assertTrue(p["nombre"] and p["cambio"], p["id"])
        dias = [d for p in pruebas for d in range(date.fromisoformat(p["desde"]).toordinal(),
                                                  date.fromisoformat(p["hasta"]).toordinal() + 1)]
        self.assertEqual(len(dias), len(set(dias)), "dos pruebas el mismo día: no se sabría cuál cambio se mide")


class Turno(unittest.TestCase):
    """A cuál mitad le toca un horario: se turnan por horario y por día, para que ninguna mitad se quede siempre
    con las mejores horas."""

    def test_el_mismo_dia_los_horarios_vecinos_van_en_mitades_distintas(self):
        self.assertEqual(laboratorio.brazo(JUE_7AM), "variante")
        self.assertEqual(laboratorio.brazo(JUE_9AM), "control")

    def test_al_dia_siguiente_el_mismo_horario_cambia_de_mitad(self):
        self.assertEqual(laboratorio.brazo(JUE_7AM), "variante")
        self.assertEqual(laboratorio.brazo(VIE_7AM), "control")

    def test_cuenta_el_dia_de_ciudad_de_mexico_no_el_de_utc(self):
        # las 9 PM del jueves ya son viernes en UTC: va con el jueves, turnado contra las 7 PM
        self.assertEqual(laboratorio.brazo(JUE_9PM), "variante")
        self.assertEqual(laboratorio.brazo("2027-01-01T01:00:00Z"), "control")    # 7 PM del jueves

    def test_cada_dia_son_cuatro_y_cuatro(self):
        tz, utc = ZoneInfo("America/Mexico_City"), ZoneInfo("UTC")
        for dia in (30, 31):
            horas = [datetime(2026, 12, dia, int(h[:2]), int(h[3:]), tzinfo=tz).astimezone(utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                     for h in ("01:00", "07:00", "09:00", "11:00", "15:00", "17:00", "19:00", "21:00")]
            self.assertEqual(sorted(laboratorio.brazo(h) for h in horas), ["control"] * 4 + ["variante"] * 4, dia)


class Variante(ConCalendario):
    def test_el_guion_de_prueba_pasa_el_validador(self):
        self.assertEqual(guion.check(copy.deepcopy(BASE), al_escribir=True), [])

    def test_aplicar_cambia_solo_lo_que_trae_la_variante(self):
        v = laboratorio.aplicar(BASE, "afirma")
        self.assertEqual(v["scenes"][0]["narration_es"], AFIRMA_ES)
        self.assertEqual(v["scenes"][0]["narration_en"], AFIRMA_EN)
        self.assertEqual(v["scenes"][0]["dibujo"], BASE["scenes"][0]["dibujo"])     # lo que no trae, se queda
        self.assertEqual(v["scenes"][1:], BASE["scenes"][1:])
        self.assertEqual(v["title_es"], BASE["title_es"])

    def test_aplicar_no_toca_el_guion_original(self):
        antes = copy.deepcopy(BASE)
        laboratorio.aplicar(BASE, "afirma")
        self.assertEqual(BASE, antes)

    def test_sin_variante_escrita_no_hay_nada_que_aplicar(self):
        sin = {k: v for k, v in BASE.items() if k != "variantes"}
        self.assertIsNone(laboratorio.aplicar(sin, "afirma"))
        self.assertIsNone(laboratorio.aplicar(BASE, "otra"))

    def test_la_apertura_que_afirma_no_lleva_pregunta(self):
        mala = con_variante(narration_es="¿Y si te digo que el penal lo inventó un portero? Fue William McCrum.")
        self.assertIn("pregunta", " ".join(laboratorio.errores_variante(mala, "afirma")))
        self.assertIsNone(laboratorio.aplicar(mala, "afirma"))

    def test_la_apertura_que_afirma_cambia_los_dos_idiomas(self):
        mala = con_variante(narration_en=BASE["scenes"][0]["narration_en"])
        self.assertTrue(laboratorio.errores_variante(mala, "afirma"))

    def test_la_apertura_que_afirma_dura_lo_mismo(self):
        # 13 palabras en la escena original; 23 aquí: el Short duraría más y ya no se compararía solo la apertura
        larga = con_variante(narration_es="El penal lo inventó un portero irlandés llamado William McCrum, que lo "
                                          "propuso hace más de un siglo en un pueblo de Irlanda.")
        self.assertIn("palabras", " ".join(laboratorio.errores_variante(larga, "afirma")))

    def test_la_apertura_que_afirma_tambien_dura_lo_mismo_en_ingles(self):
        # cada escena dura lo que dura la voz más larga de las dos: 15 palabras en la original en inglés; 19 aquí
        larga = con_variante(narration_en="A goalkeeper from a small Irish town named William McCrum invented the "
                                          "penalty kick well over a century ago.")
        errores = " ".join(laboratorio.errores_variante(larga, "afirma"))
        self.assertIn("palabras", errores)
        self.assertIn("narration_en", errores)

    def test_la_apertura_que_afirma_solo_cambia_la_primera_escena(self):
        g = copy.deepcopy(BASE)
        g["variantes"]["afirma"]["scenes"]["3"] = {"narration_es": "Otra cosa.", "narration_en": "Something else."}
        self.assertIn("escena 1", " ".join(laboratorio.errores_variante(g, "afirma")))

    def test_una_variante_no_puede_cambiar_campos_fuera_de_la_escena(self):
        self.assertTrue(laboratorio.errores_variante(con_variante(title_es="Otro título"), "afirma"))

    def test_una_variante_no_puede_nombrar_una_escena_que_no_existe(self):
        g = copy.deepcopy(BASE)
        g["variantes"]["afirma"]["scenes"]["9"] = {"sonido": "golpe"}
        self.assertTrue(laboratorio.errores_variante(g, "afirma"))

    def test_la_escena_cambiada_cumple_las_reglas_de_cualquier_escena(self):
        self.assertIn("sonido", " ".join(laboratorio.errores_variante(con_variante(sonido="trompeta"), "afirma")))

    def test_el_validador_avisa_de_una_variante_mal_escrita_al_escribir(self):
        mala = con_variante(narration_es="¿Sabías que el penal lo inventó un portero irlandés? Fue William McCrum.")
        self.assertIn("variante «afirma»", " ".join(guion.check(mala, al_escribir=True)))

    def test_una_variante_mal_escrita_no_detiene_la_produccion(self):
        mala = con_variante(narration_es="¿Sabías que el penal lo inventó un portero irlandés? Fue William McCrum.")
        self.assertEqual(guion.check(mala), [])        # `load` usa esta revisión: el Short sale como está escrito

    def test_el_validador_rechaza_una_variante_que_no_esta_en_el_calendario(self):
        g = copy.deepcopy(BASE)
        g["variantes"]["inventada"] = {"scenes": {"1": {"sonido": "golpe"}}}
        self.assertIn("«inventada»", " ".join(guion.check(g, al_escribir=True)))


class Decision(ConCalendario):
    def test_en_su_turno_sale_con_la_variante_y_queda_anotado(self):
        g, marca = laboratorio.decidir(BASE, JUE_7AM)
        self.assertEqual(g["scenes"][0]["narration_es"], AFIRMA_ES)
        self.assertEqual(marca, {"prueba": "afirma", "brazo": "variante"})

    def test_en_el_otro_turno_sale_como_esta_escrito_y_queda_anotado(self):
        g, marca = laboratorio.decidir(BASE, JUE_9AM)
        self.assertEqual(g["scenes"][0]["narration_es"], BASE["scenes"][0]["narration_es"])
        self.assertEqual(marca, {"prueba": "afirma", "brazo": "control"})

    def test_fuera_de_las_fechas_de_la_prueba_no_se_toca_ni_se_anota(self):
        g, marca = laboratorio.decidir(BASE, MIE_7AM)        # el 30 de diciembre, un día antes de la prueba
        self.assertEqual(g["scenes"][0]["narration_es"], BASE["scenes"][0]["narration_es"])
        self.assertIsNone(marca)

    def test_sin_horario_no_hay_decision(self):
        self.assertEqual(laboratorio.decidir(BASE, None), (BASE, None))

    def test_si_al_guion_le_falta_la_variante_sale_normal_y_se_anota_que_falto(self):
        sin = {k: v for k, v in BASE.items() if k != "variantes"}
        g, marca = laboratorio.decidir(sin, JUE_7AM)
        self.assertEqual(g, sin)
        self.assertEqual(marca, {"prueba": "afirma", "brazo": "control", "sin_variante": True})

    def test_el_short_de_la_1_am_cuenta_en_el_dia_en_que_se_publica(self):
        # la 1 AM del 31 dic se produce el 30, pero se publica dentro de la prueba
        _, marca = laboratorio.decidir(BASE, JUE_1AM)
        self.assertEqual(marca, {"prueba": "afirma", "brazo": "control"})


class Plan(ConCalendario):
    """Las voces se graban antes que el video: lo que se decidió al grabarlas manda en todo lo demás."""

    def setUp(self):
        super().setUp()
        self.out = Path(self.tmp.name) / "out"
        parche = mock.patch.object(config, "OUT", self.out)
        parche.start()
        self.addCleanup(parche.stop)

    def _plan(self, contenido: dict) -> None:
        d = self.out / "prep" / BASE["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "plan.json").write_text(json.dumps(contenido), encoding="utf-8")

    def test_el_guion_del_plan_lleva_la_variante_con_que_se_grabo(self):
        v = laboratorio.del_plan(BASE, {"laboratorio": {"prueba": "afirma", "brazo": "variante"}})
        self.assertEqual(v["scenes"][0]["narration_es"], AFIRMA_ES)

    def test_el_guion_de_un_plan_de_control_o_sin_marca_va_como_esta_escrito(self):
        for plan in ({"laboratorio": {"prueba": "afirma", "brazo": "control"}}, {"laboratorio": None}, {}):
            self.assertEqual(laboratorio.del_plan(BASE, plan), BASE)

    def test_voces_de_la_variante_con_un_guion_que_ya_no_la_trae_es_un_error(self):
        # producirlo así dejaría la voz diciendo una cosa y los subtítulos otra
        sin = {k: v for k, v in BASE.items() if k != "variantes"}
        with self.assertRaises(ValueError):
            laboratorio.del_plan(sin, {"laboratorio": {"prueba": "afirma", "brazo": "variante"}})

    def test_al_producir_manda_lo_que_se_grabo_aunque_el_horario_diga_otra_cosa(self):
        self._plan({"guion": "x.json", "durs": [], "voces": {}, "laboratorio": {"prueba": "afirma", "brazo": "variante"}})
        g, marca = laboratorio.para_producir(BASE, JUE_9AM)       # las 9 AM son de control
        self.assertEqual(g["scenes"][0]["narration_es"], AFIRMA_ES)
        self.assertEqual(marca, {"prueba": "afirma", "brazo": "variante"})

    def test_voces_grabadas_sin_marca_salen_como_esta_escrito(self):
        self._plan({"guion": "x.json", "durs": [], "voces": {}})
        g, marca = laboratorio.para_producir(BASE, JUE_7AM)       # las 7 AM son de variante, pero la voz ya dice otra cosa
        self.assertEqual(g, BASE)
        self.assertIsNone(marca)

    def test_sin_voces_grabadas_se_decide_con_el_horario(self):
        g, marca = laboratorio.para_producir(BASE, JUE_7AM)
        self.assertEqual(g["scenes"][0]["narration_es"], AFIRMA_ES)
        self.assertEqual(marca, {"prueba": "afirma", "brazo": "variante"})

    def test_un_error_del_laboratorio_no_detiene_la_publicacion(self):
        with mock.patch.object(laboratorio, "prueba_del", side_effect=RuntimeError("calendario imposible")), \
                redirect_stdout(io.StringIO()):
            self.assertEqual(laboratorio.decidir(BASE, JUE_7AM), (BASE, None))           # al grabar las voces
            self.assertEqual(laboratorio.para_producir(BASE, JUE_7AM), (BASE, None))     # y al producir

    def test_para_revisar_en_local_se_puede_pedir_la_variante(self):
        g, marca = laboratorio.para_producir(BASE, None, forzar="afirma")
        self.assertEqual(g["scenes"][0]["narration_es"], AFIRMA_ES)
        self.assertEqual(marca, {"prueba": "afirma", "brazo": "variante"})

    def test_pedir_una_variante_que_el_guion_no_trae_lo_dice(self):
        with self.assertRaises(ValueError):
            laboratorio.para_producir(BASE, None, forzar="otra")


class Preparacion(ConCalendario):
    """La preparación graba las voces de cada Short con el texto de la mitad que le toca a su horario."""

    def test_graba_la_variante_en_su_turno_y_lo_deja_en_el_plan(self):
        raiz = Path(self.tmp.name)
        rutas = []
        for n, slug in enumerate(("uno", "dos"), 1):
            g = {**copy.deepcopy(BASE), "slug": slug}
            (raiz / f"00{n}-{slug}.json").write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
            rutas.append(raiz / f"00{n}-{slug}.json")
        dichos = {}

        def voces(g, carpeta):
            dichos[g["slug"]] = g["scenes"][0]["narration_es"]
            return {"es": [carpeta / "voz_es_01.wav"], "en": [carpeta / "voz_en_01.wav"]}

        ahora = datetime(2026, 12, 31, 1, 10, tzinfo=ZoneInfo("America/Mexico_City"))     # la tanda de la 1:10 AM
        with mock.patch.multiple(config, ROOT=raiz, OUT=raiz / "out"), \
                mock.patch.object(preparar, "elegidos", lambda: rutas), \
                mock.patch.object(preparar, "load_history", lambda: []), \
                mock.patch.object(preparar.voz, "synthesize", voces), \
                mock.patch("sports.__main__.durations", lambda g, v: [5.0] * 5), \
                mock.patch.object(publicar, "datetime", wraps=datetime) as reloj, \
                mock.patch("sys.argv", ["sports.preparar"]), redirect_stdout(io.StringIO()):
            reloj.now.return_value = ahora
            preparar.main()
        planes = {s: json.loads((raiz / "out" / "prep" / s / "plan.json").read_text("utf-8")) for s in ("uno", "dos")}
        self.assertEqual(dichos["uno"], AFIRMA_ES)                                   # 7 AM del 31: variante
        self.assertEqual(planes["uno"]["laboratorio"], {"prueba": "afirma", "brazo": "variante"})
        self.assertEqual(dichos["dos"], BASE["scenes"][0]["narration_es"])           # 9 AM del 31: como está escrito
        self.assertEqual(planes["dos"]["laboratorio"], {"prueba": "afirma", "brazo": "control"})


class Produccion(ConCalendario):
    """Al producir: el Short sale con el texto de su mitad y el historial lo anota (de ahí sale la tabla)."""

    def _producir(self, horario: str):
        from sports import __main__ as principal

        raiz = Path(self.tmp.name)
        ruta = raiz / "001-guion.json"
        ruta.write_text(json.dumps(BASE, ensure_ascii=False), encoding="utf-8")
        producidos, anotados = [], []

        def produce(g, work, final):
            producidos.append(g)
            final.mkdir(parents=True, exist_ok=True)
            return {"video": final / "v.mp4", "video_en": final / "v_en.mp4", "audio_en": final / "a.mp3", "seconds": 28.0}

        with mock.patch.object(config, "OUT", raiz / "out"), \
                mock.patch.object(principal, "produce", produce), \
                mock.patch.object(principal.publicar, "next_slot", lambda taken=None: horario), \
                mock.patch.object(principal.publicar, "upload_youtube",
                                  lambda g, video, when: "https://studio.youtube.com/video/VID123/edit"), \
                mock.patch.object(principal.guion_mod, "load_history", lambda: []), \
                mock.patch.object(principal.guion_mod, "save_to_history", lambda g, **extra: anotados.append(extra)), \
                mock.patch.dict("sys.modules", {"googleapiclient": None, "googleapiclient.discovery": None}), \
                mock.patch.dict("os.environ", {"SPORTS_GOOGLE_REFRESH_TOKEN": "de-prueba"}), \
                mock.patch("sys.argv", ["sports", "--guion", str(ruta)]), redirect_stdout(io.StringIO()):
            principal.main()
        return producidos[0], anotados[0]

    def test_en_su_turno_se_produce_la_variante_y_el_historial_lo_anota(self):
        g, anotado = self._producir(JUE_7AM)
        self.assertEqual(g["scenes"][0]["narration_es"], AFIRMA_ES)
        self.assertEqual(anotado["laboratorio"], {"prueba": "afirma", "brazo": "variante"})
        self.assertEqual((anotado["youtube_id"], anotado["publicar_en"]), ("VID123", JUE_7AM))

    def test_en_el_otro_turno_se_produce_como_esta_escrito_y_tambien_se_anota(self):
        g, anotado = self._producir(JUE_9AM)
        self.assertEqual(g["scenes"][0]["narration_es"], BASE["scenes"][0]["narration_es"])
        self.assertEqual(anotado["laboratorio"], {"prueba": "afirma", "brazo": "control"})

    def test_fuera_de_la_prueba_el_historial_no_lleva_marca(self):
        _, anotado = self._producir(MIE_7AM)
        self.assertNotIn("laboratorio", anotado)


class Horarios(unittest.TestCase):
    def test_los_proximos_horarios_libres_van_en_orden_y_sin_repetir(self):
        ahora = datetime(2026, 12, 31, 1, 10, tzinfo=ZoneInfo("America/Mexico_City"))
        with mock.patch.object(config, "SCHEDULE", ["01:00", "07:00", "09:00", "11:00", "15:00", "17:00", "19:00", "21:00"]), \
                mock.patch.object(publicar, "datetime", wraps=datetime) as reloj:
            reloj.now.return_value = ahora
            self.assertEqual(publicar.proximos(3), [JUE_7AM, JUE_9AM, "2026-12-31T17:00:00Z"])      # 7, 9 y 11 AM
            self.assertEqual(publicar.proximos(2, {JUE_7AM}), [JUE_9AM, "2026-12-31T17:00:00Z"])    # las 7 ya tienen video

    def test_el_paso_que_graba_las_voces_recibe_los_mismos_horarios_que_el_que_publica(self):
        # la mitad se decide al grabar la voz, con el horario que le tocará al Short: los dos pasos del flujo tienen
        # que leer los horarios del mismo lugar (también si un día se cambian con una variable del repositorio)
        flujo = (config.ROOT / ".github" / "workflows" / "sports-diario.yml").read_text(encoding="utf-8")
        pasos = {orden: flujo.split(f"run: python -m sports.{orden}")[0].rsplit("- name:", 1)[1]
                 for orden in ("preparar", "pendientes")}
        for variable in ("SPORTS_SCHEDULE", "SPORTS_AUTO_SCHEDULE"):
            valor = {orden: re.findall(rf"^ +{variable}: (.+)$", paso, re.M) for orden, paso in pasos.items()}
            self.assertEqual(len(valor["pendientes"]), 1, variable)
            self.assertEqual(valor["preparar"], valor["pendientes"],
                             f"el paso que graba las voces no recibe {variable} como el que publica")


class Dibujo(unittest.TestCase):
    """El signo «?» gigante de la escena de pregunta solo sale si la voz pregunta."""

    def _textos(self, g: dict) -> set:
        ilustrado.CAJAS = []
        try:
            ilustrado.dibujar_escena(ilustrado.planes(g)[0], 2.0, 4.0, 0, 11)
            return {c[5] for c in ilustrado.CAJAS}
        finally:
            ilustrado.CAJAS = None

    def test_con_pregunta_sale_el_signo(self):
        self.assertIn("?", self._textos(BASE))

    def test_con_la_apertura_que_afirma_no_sale(self):
        self.assertNotIn("?", self._textos(laboratorio.aplicar(BASE, "afirma")))


class Calidad(ConCalendario):
    """El control del 2D revisa también cómo queda el Short con su variante."""

    def _revisar(self, g: dict) -> list[dict]:
        ruta = Path(self.tmp.name) / "001-guion.json"
        ruta.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
        return calidad2d.revisar_guion(ruta)

    def test_una_variante_mal_escrita_sale_en_el_control(self):
        errores = self._revisar(con_variante(narration_es="¿Sabías que el penal lo inventó un portero? Fue McCrum, en Irlanda."))
        self.assertIn("VARIANTE_MAL", {e["regla"] for e in errores})

    def test_lo_que_dice_la_voz_de_la_variante_tambien_se_revisa(self):
        # la variante dice «descalzo» y nadie sale descalzo: la regla que ya existe tiene que verlo en la variante
        errores = self._revisar(con_variante(narration_es="El penal lo inventó un portero descalzo: William McCrum, "
                                                          "en Irlanda, hace un siglo."))
        de_la_variante = {e["regla"] for e in errores if "+afirma" in e["escena"]}
        del_guion = {e["regla"] for e in errores if "+afirma" not in e["escena"]}
        self.assertIn("VOZ_SIN_DIBUJO", de_la_variante)
        self.assertNotIn("VOZ_SIN_DIBUJO", del_guion)

    def test_una_variante_bien_escrita_no_agrega_errores(self):
        errores = self._revisar(copy.deepcopy(BASE))
        self.assertEqual([e for e in errores if "+afirma" in e["escena"] or e["regla"] == "VARIANTE_MAL"], [])


class Medicion(unittest.TestCase):
    """La tabla de cada noche: por prueba y por mitad, cuántas vistas cuentan, cuánto del video se ve y las vistas
    a las 24 horas."""

    def test_las_vistas_a_las_24_horas_salen_entre_las_dos_lecturas_que_las_rodean(self):
        # publicado a las 7 AM; lecturas 14 y 38 horas después con 1,400 y 2,600 vistas: a las 24 h, 1,400 + 10/24 de 1,200
        lecturas = [("2027-01-01T03:00:00Z", 1400), ("2027-01-02T03:00:00Z", 2600)]
        self.assertEqual(laboratorio.vistas_24h(JUE_7AM, lecturas), 1900)

    def test_sin_lectura_antes_de_las_24_horas_se_parte_de_cero_al_publicarse(self):
        # una sola lectura, 36 horas después, con 1,800 vistas: 24/36 de 1,800
        self.assertEqual(laboratorio.vistas_24h(JUE_7AM, [("2027-01-02T01:00:00Z", 1800)]), 1200)

    def test_antes_de_cumplir_24_horas_no_hay_dato(self):
        self.assertIsNone(laboratorio.vistas_24h(JUE_7AM, [("2027-01-01T03:00:00Z", 1400)]))
        self.assertIsNone(laboratorio.vistas_24h(JUE_7AM, []))

    def test_las_lecturas_de_antes_de_publicarse_no_cuentan(self):
        lecturas = [("2026-12-31T03:00:00Z", 0), ("2027-01-01T03:00:00Z", 1400), ("2027-01-02T03:00:00Z", 2600)]
        self.assertEqual(laboratorio.vistas_24h(JUE_7AM, lecturas), 1900)

    def test_las_lecturas_salen_de_los_archivos_de_cada_noche_y_del_reporte_de_hoy(self):
        with tempfile.TemporaryDirectory() as tmp:
            fila = lambda vistas: [{"slug": "a", "youtube": {"vistas": vistas}}, {"slug": "otro", "youtube": {"vistas": 9}},
                                   {"slug": "sin-numeros"}]
            (Path(tmp) / "2027-01-01.json").write_text(json.dumps({"fecha": "2027-01-01", "videos": fila(1400)}))
            (Path(tmp) / "2027-01-02.json").write_text(json.dumps(
                {"fecha": "2027-01-02", "leido_en": "2027-01-02T05:30:00Z", "videos": fila(2600)}))
            hoy = {"fecha": "2027-01-03", "leido_en": "2027-01-03T03:12:00Z", "videos": fila(3100)}
            self.assertEqual(laboratorio.lecturas(Path(tmp), hoy, {"a"}),
                             {"a": [("2027-01-01T03:10:00Z", 1400),      # archivo de antes: la lectura es a las 9:10 PM
                                    ("2027-01-02T05:30:00Z", 2600), ("2027-01-03T03:12:00Z", 3100)]})

    def test_el_archivo_de_hoy_que_ya_estaba_guardado_no_se_cuenta_dos_veces(self):
        with tempfile.TemporaryDirectory() as tmp:
            hoy = {"fecha": "2027-01-03", "leido_en": "2027-01-03T05:30:00Z", "videos": [{"slug": "a", "youtube": {"vistas": 3200}}]}
            (Path(tmp) / "2027-01-03.json").write_text(json.dumps(
                {"fecha": "2027-01-03", "leido_en": "2027-01-03T03:12:00Z", "videos": [{"slug": "a", "youtube": {"vistas": 3100}}]}))
            self.assertEqual(laboratorio.lecturas(Path(tmp), hoy, {"a"}), {"a": [("2027-01-03T05:30:00Z", 3200)]})

    def _tabla(self):
        marca = lambda brazo, **mas: {"prueba": "afirma", "brazo": brazo, **mas}
        entradas = [
            {"slug": "a", "youtube_id": "A", "publicar_en": JUE_7AM, "laboratorio": marca("variante")},
            {"slug": "b", "youtube_id": "B", "publicar_en": JUE_9PM, "laboratorio": marca("variante")},
            {"slug": "c", "youtube_id": "C", "publicar_en": VIE_7AM, "laboratorio": marca("variante")},
            {"slug": "d", "youtube_id": "D", "publicar_en": JUE_9AM, "laboratorio": marca("control")},
            {"slug": "e", "youtube_id": "E", "publicar_en": "2026-12-31T17:00:00Z",
             "laboratorio": marca("control", sin_variante=True)},
            {"slug": "sin-marca", "youtube_id": "Z", "publicar_en": MIE_7AM},
        ]
        detalle = {"A": {"views": 3000, "engagedViews": 1950, "averageViewPercentage": 80.0},
                   "B": {"views": 400, "engagedViews": 100, "averageViewPercentage": 50.0},
                   "D": {"views": 900, "engagedViews": 450, "averageViewPercentage": 60.0}}
        lecturas = {"a": [("2027-01-01T03:00:00Z", 1400), ("2027-01-02T03:00:00Z", 3100)],
                    "b": [("2027-01-02T03:00:00Z", 500)],
                    "c": [("2027-01-02T03:00:00Z", 200)],
                    "d": [("2027-01-01T03:00:00Z", 600), ("2027-01-02T03:00:00Z", 1000)],
                    "e": [("2027-01-02T03:00:00Z", 700)]}
        with mock.patch.object(laboratorio, "pruebas", lambda: [PRUEBA]):
            (tabla,) = laboratorio.resultados(entradas, detalle, lecturas)
        return tabla

    def test_la_tabla_dice_de_que_prueba_es(self):
        tabla = self._tabla()
        self.assertEqual((tabla["prueba"], tabla["nombre"], tabla["desde"], tabla["hasta"]),
                         ("afirma", "Apertura que afirma", "2026-12-31", "2027-01-06"))

    def test_cuenta_los_videos_de_cada_mitad(self):
        brazos = self._tabla()["brazos"]
        self.assertEqual(brazos["variante"]["videos"], 3)
        self.assertEqual(brazos["control"]["videos"], 2)
        self.assertEqual(brazos["control"]["sin_variante"], 1)     # le tocaba variante y el guion no la traía

    def test_las_vistas_son_las_de_la_ultima_lectura(self):
        brazos = self._tabla()["brazos"]
        self.assertEqual(brazos["variante"]["vistas"], 3800)       # 3,100 + 500 + 200
        self.assertEqual((brazos["variante"]["vistas_max"], brazos["variante"]["mejor"]), (3100, "a"))
        self.assertEqual(brazos["control"]["vistas"], 1700)        # 1,000 + 700

    def test_el_porcentaje_de_vistas_que_cuentan_es_de_toda_la_mitad(self):
        brazos = self._tabla()["brazos"]
        self.assertEqual(brazos["variante"]["con_analytics"], 2)   # del tercero YouTube aún no entrega datos
        self.assertEqual(brazos["variante"]["cuentan_pct"], 60.3)  # (1,950 + 100) de (3,000 + 400)
        self.assertEqual(brazos["control"]["cuentan_pct"], 50.0)   # 450 de 900

    def test_el_porcentaje_de_video_visto_pesa_cada_short_por_sus_vistas(self):
        brazos = self._tabla()["brazos"]
        self.assertEqual(brazos["variante"]["visto_pct"], 76.5)    # (80 × 3,000 + 50 × 400) entre 3,400
        self.assertEqual(brazos["control"]["visto_pct"], 60.0)

    def test_las_vistas_a_24_horas_son_la_mediana_de_los_que_ya_las_cumplieron(self):
        brazos = self._tabla()["brazos"]
        # a: 1,400 + 10/24 de 1,700 = 2,108; b: 500 justo a las 24 h; c todavía no cumple 24 h
        self.assertEqual(brazos["variante"]["con_24h"], 2)
        self.assertEqual(brazos["variante"]["vistas_24h"], 1304)   # mediana de 2,108 y 500
        # d: 600 + 12/24 de 400 = 800; e: publicado a las 11 AM, una lectura 34 h después con 700: 24/34 de 700 = 494
        self.assertEqual(brazos["control"]["vistas_24h"], 647)     # mediana de 800 y 494

    def test_dice_si_cada_mitad_llego_a_los_umbrales(self):
        brazos = self._tabla()["brazos"]
        self.assertTrue(brazos["variante"]["short_arriba_de_3000"])
        self.assertFalse(brazos["control"]["short_arriba_de_3000"])
        self.assertFalse(brazos["variante"]["llego_a_65_y_75"])    # 60.3 % de vistas que cuentan: no llega a 65

    def test_sin_datos_de_analytics_los_porcentajes_quedan_vacios(self):
        entradas = [{"slug": "a", "youtube_id": "A", "publicar_en": JUE_7AM,
                     "laboratorio": {"prueba": "afirma", "brazo": "variante"}}]
        with mock.patch.object(laboratorio, "pruebas", lambda: [PRUEBA]):
            (tabla,) = laboratorio.resultados(entradas, {"error": "sin permiso"}, {})
        v = tabla["brazos"]["variante"]
        self.assertEqual((v["videos"], v["con_analytics"], v["cuentan_pct"], v["visto_pct"], v["vistas_24h"]),
                         (1, 0, None, None, None))
        self.assertEqual(tabla["brazos"]["control"]["videos"], 0)


class Cola(ConCalendario):
    """Qué guiones de la cola van a salir durante una prueba y todavía no traen su variante."""

    def test_lista_los_que_saldran_en_la_prueba_y_no_traen_la_variante(self):
        cola = [({**copy.deepcopy(BASE), "slug": f"g{n}"}, f"{n:03d}.json") for n in range(1, 21)]
        for g, _ in cola[:3] + cola[9:]:
            del g["variantes"]                       # del 1 al 3 y del 10 al 20 no la traen
        # el 30 de diciembre ya se produjo lo del día: los 8 primeros de la cola salen el 31, primer día de la prueba
        faltan = laboratorio.faltan(cola, date(2026, 12, 30), por_dia=8)
        self.assertEqual([nombre for nombre, _ in faltan["afirma"]][:3], ["001.json", "002.json", "003.json"])
        self.assertIn("010.json", [nombre for nombre, _ in faltan["afirma"]])
        self.assertNotIn("004.json", [nombre for nombre, _ in faltan["afirma"]])

    def test_los_que_saldran_despues_de_la_prueba_no_la_necesitan(self):
        cola = [({k: v for k, v in BASE.items() if k != "variantes"} | {"slug": f"g{n}"}, f"{n:03d}.json")
                for n in range(1, 101)]
        faltan = laboratorio.faltan(cola, date(2026, 12, 30), por_dia=8)
        nombres = [nombre for nombre, _ in faltan["afirma"]]
        # la prueba dura 7 días: 56 Shorts, y un día de margen por si la cola se adelanta o se atrasa
        self.assertEqual(len(nombres), 64)
        self.assertNotIn("065.json", nombres)


if __name__ == "__main__":
    unittest.main()
