"""Pruebas del laboratorio 3D (sports/lab3d.py): que nunca entre a producción y que el medidor diga la verdad.

  python -m unittest tests.test_lab3d -v
"""
import ast
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sports import lab3d

ROOT = Path(__file__).resolve().parent.parent
FLUJOS = ROOT / ".github" / "workflows"


class Laboratorio(unittest.TestCase):
    def test_ningun_flujo_que_publica_enciende_el_laboratorio(self):
        """SM (21 dic): «sin ponerlo en los videos». Solo la prueba manual que no publica puede poner ENTY_3D_LAB."""
        for f in FLUJOS.glob("*.yml"):
            if f.name in ("sports-prueba-3d.yml", "sports-calidad.yml"):
                continue
            self.assertNotIn("ENTY_3D_LAB", f.read_text(encoding="utf-8"), f"{f.name} enciende el laboratorio 3D")

    def test_la_prueba_3d_no_publica(self):
        txt = (FLUJOS / "sports-prueba-3d.yml").read_text(encoding="utf-8")
        self.assertNotRegex(txt, r"sports\.publicar|sports\.redes|youtube_upload")

    def test_apagado_por_omision(self):
        if os.getenv("ENTY_3D_LAB") != "1":
            self.assertFalse(lab3d.ACTIVO)

    def test_escena3d_solo_lee_el_dibujo_con_el_laboratorio_encendido(self):
        src = (ROOT / "sports" / "escena3d.py").read_text(encoding="utf-8")
        llamadas = [m.start() for m in re.finditer(r"escena_lab3d\.escena\(", src)]
        self.assertEqual(len(llamadas), 1)
        antes = src[:llamadas[0]].rsplit("\n    if ", 1)[1]
        self.assertIn('os.getenv("ENTY_3D_LAB") == "1"', antes)

    def test_medidor(self):
        self.assertEqual(lab3d.faltantes({"lugar": "pregunta", "accion": "pensar", "objeto": "cronometro"}, "atletismo"), [])
        self.assertEqual(lab3d.faltantes({"lugar": "bandera", "pais": "MEX"}, "futbol"), [])
        self.assertIn("lugar sala_tv", lab3d.faltantes({"lugar": "sala_tv"}, "futbol"))
        self.assertIn("objeto pulpo", lab3d.faltantes({"lugar": "objeto", "objeto": "pulpo"}, "hockey"))
        self.assertEqual(lab3d.faltantes({"lugar": "pista", "accion": "senalar", "camiseta": "azul", "numero": "42",
                                          "cifra": {"valor": "15", "etiqueta": "KM"}}, "atletismo"), [])
        self.assertIn("camiseta rosa", lab3d.faltantes({"lugar": "pista", "camiseta": "rosa"}, "atletismo"))
        self.assertIn("superficie hule", lab3d.faltantes({"lugar": "tenis", "superficie": "hule"}, "tenis"))

    def test_sets_y_acciones_del_22_de_diciembre(self):
        """Taller, fábrica, croquet, guantes y arco ya tienen 3D; el croquet solo existe en la cancha de golf."""
        for plan, dep in (({"lugar": "taller", "objeto": "balon_americano"}, "americano"),
                          ({"lugar": "fabrica", "objeto": "balon_voleibol", "grupo": 2}, "voleibol"),
                          ({"lugar": "golf", "accion": "croquet", "cifra": {"valor": "14", "etiqueta": "PALOS"}}, "golf"),
                          ({"lugar": "pregunta", "accion": "pensar", "objeto": "guantes_boxeo"}, "general"),
                          ({"lugar": "carretera", "arco": True}, "ciclismo")):
            self.assertEqual(lab3d.faltantes(plan, dep), [])
        self.assertIn("acción croquet", lab3d.faltantes({"lugar": "estadio", "accion": "croquet"}, "futbol"))

    def test_ropa_pelo_y_objetos_del_23_de_diciembre(self):
        """Goggles, home, canasta, camisetas, niebla, pelo corto y la comparación de dos números ya tienen 3D."""
        barras = {"lugar": "comparacion", "unidad": "PIES", "items": [{"etiqueta": "1950", "valor": "6"}, {"etiqueta": "1951", "valor": "12"}]}
        for plan, dep in (({"lugar": "alberca", "accion": "senalar", "objeto": "goggles"}, "natacion"),
                          ({"lugar": "objeto", "objeto": "home"}, "beisbol"), ({"lugar": "objeto", "objeto": "canasta"}, "basquet"),
                          ({"lugar": "objeto", "objeto": "camiseta_lunares"}, "ciclismo"),
                          ({"lugar": "estadio", "accion": "senalar", "niebla": True}, "futbol"),
                          ({"lugar": "pista", "accion": "correr", "pelo": "corto"}, "atletismo"), (barras, "basquet")):
            self.assertEqual(lab3d.faltantes(plan, dep), [])
        self.assertIn("pelo chongo", lab3d.faltantes({"lugar": "pista", "pelo": "chongo"}, "atletismo"))
        hoy = {**barras, "items": [{"etiqueta": "1950", "valor": "6"}, {"etiqueta": "HOY", "valor": "12"}]}
        self.assertIn("palabra en la barra (HOY)", lab3d.faltantes(hoy, "basquet"))      # saldría en español en el video en inglés
        self.assertEqual(lab3d.plan_3d({"dibujo": barras}, 0, "basquet")["palabra"], {"es": "PIES", "en": "FEET"})

    def test_playeras_y_superficies_son_las_del_2d(self):
        """Los colores que acepta el `dibujo` son los del 2D: si allá se agrega uno, el laboratorio también lo necesita."""
        from sports import ilustrado
        self.assertEqual(set(lab3d.PLAYERAS), set(ilustrado.CAMISETAS))
        self.assertEqual({"dura", *lab3d.SUPERFICIES}, set(ilustrado.SUPERFICIES_TENIS))

    def test_palabra_de_la_cifra_en_los_dos_idiomas(self):
        p = lab3d.plan_3d({"dibujo": {"lugar": "tenis", "accion": "senalar",
                                      "cifra": {"valor": "643", "etiqueta": "GOLPES", "etiqueta_en": "SHOTS"}}}, 0, "tenis")
        self.assertEqual(p["palabra"], {"es": "GOLPES", "en": "SHOTS"})

    def test_la_palabra_se_escribe_en_su_lugar_y_solo_cuando_entra(self):
        from PIL import Image
        datos = {"palabra": {"es": "AÑO", "en": "YEAR"}, "fps": 30, "entra": 0.4, "cuadros": [[0.5, 0.3, 0.05]] * 60}
        negro = Image.new("RGBA", (1080, 1920), (0, 0, 0, 255))
        self.assertIsNone(lab3d.poner_etiqueta(negro, datos, 0.2).convert("RGB").getbbox())
        caja = {k: lab3d.poner_etiqueta(negro, datos, 1.5, k).convert("RGB").getbbox() for k in ("es", "en")}
        for x0, y0, x1, y1 in caja.values():
            self.assertLess(abs((x0 + x1) / 2 - 540), 12)
            self.assertLess(abs((y0 + y1) / 2 - 576), 40)
        self.assertGreater(caja["en"][2] - caja["en"][0], caja["es"][2] - caja["es"][0])

    def test_la_jugada_lleva_la_cifra_sin_repetir_la_unidad(self):
        v = {"tipo": "numero", "valor": "2", "unidad": "m",
             "dibujo": {"lugar": "alberca", "cifra": {"valor": "2", "etiqueta": "METROS"}}}
        self.assertNotIn("unidad", lab3d.visual_de_jugada(v))

    def test_el_cierre_en_la_cancha_es_su_jugada_y_no_el_festejo_viejo(self):
        self.assertEqual(lab3d.visual_de_jugada({"tipo": "cierre", "dibujo": {"lugar": "carretera", "arco": True}})["tipo"], "icono")
        festejo = {"tipo": "cierre", "dibujo": {"lugar": "estadio", "accion": "festejar"}}
        self.assertIs(lab3d.visual_de_jugada(festejo), festejo)

    def test_el_lugar_manda_sobre_el_deporte_del_guion(self):
        self.assertEqual(lab3d.deporte_de({"lugar": "alberca"}, "general"), "natacion")
        self.assertEqual(lab3d.deporte_de({"lugar": "estadio"}, "americano"), "americano")
        self.assertEqual(lab3d.deporte_de({"lugar": "gimnasio"}, "voleibol"), "voleibol")
        self.assertEqual(lab3d.deporte_de({"lugar": "pregunta"}, "tenis"), "tenis")

    def test_personajes_distintos_en_la_misma_escena(self):
        """SM (24 dic): «tres personajes iguales en la misma escena, eso no es coherente»."""
        reparto, orden = _constantes("reparto_lab3d.py", "REPARTO", "ORDEN")
        self.assertEqual(len(set(orden)), len(orden))
        self.assertGreaterEqual(len(orden), 4)
        self.assertEqual(set(orden), set(reparto))
        aspectos = [repr(reparto[q]) for q in orden]
        self.assertEqual(len(set(aspectos)), len(aspectos))

    def test_porteria_y_balon_de_tamano_real(self):
        """SM (24 dic): «la portería es más chica que el personaje». Una persona de 1.75 m mide 4.2 unidades."""
        metro, r = _constantes("futbol_lab3d.py", "METRO", "R_BALON")
        self.assertGreater(2.44 * metro, 1.3 * 4.2)
        self.assertRegex((ROOT / "sports" / "futbol_lab3d.py").read_text(encoding="utf-8"), r"7\.32 \* METRO, 2\.44 \* METRO")
        self.assertLess(r, 0.085 * 4.2)

    def test_el_tiro_cuenta_lo_que_dice_la_voz(self):
        plan = {"lugar": "estadio", "accion": "patear", "porteria": True, "idx": 0}
        m = lab3d.momentos(plan, 6.0)
        self.assertEqual(sorted(m, key=m.get), ["saque", "contacto", "gol", "linea", "red", "festejo"])
        ev = lab3d.eventos(plan, "futbol", 6.0)
        self.assertEqual([e[0] for e in ev], ["patada", "red", "publico"])
        self.assertEqual((ev[0][1], ev[1][1]), (m["contacto"], m["red"]))        # el sonido cae en su cuadro
        for dur in (1.5, 2.5, 3.2, 4.0, 5.0, 8.0):
            for idx in (0, 2):
                self.assertTrue(all(t <= dur for t in lab3d.momentos({**plan, "idx": idx}, dur).values()), dur)
        self.assertNotIn("gol", lab3d.momentos({**plan, "cifra": {"valor": "3"}}, 6.0))      # con cifra manda el número
        self.assertEqual([e[0] for e in lab3d.eventos({**plan, "porteria": "sin_red"}, "futbol", 6.0)], ["patada", "publico"])
        self.assertIsNone(lab3d.eventos({"lugar": "hielo", "accion": "patinar"}, "hockey", 5.0))

    def test_un_lugar_sin_set_no_saca_la_jugada_vieja_de_futbol(self):
        self.assertTrue(lab3d.es_tiro({"lugar": "parque"}, "futbol"))
        for plan, dep in (({"lugar": "parque"}, "beisbol"), ({"lugar": "imprenta"}, "futbol"), ({"lugar": "pregunta"}, "futbol"), ({}, "futbol"),
                          ({"lugar": "estadio", "accion": "senalar"}, "futbol")):
            self.assertFalse(lab3d.es_tiro(plan, dep), plan)

    def test_si_la_voz_dice_esquina_se_cobra_de_esquina(self):
        d = {"lugar": "estadio", "accion": "patear", "porteria": True}
        self.assertEqual(lab3d.plan_3d({"dibujo": d, "narration_es": "Pateó un tiro de esquina."}, 0, "futbol")["desde"], "esquina")
        self.assertNotEqual(lab3d.plan_3d({"dibujo": d, "narration_es": "Pateó un penal."}, 0, "futbol").get("desde"), "esquina")
        self.assertEqual(lab3d.faltantes(d, "futbol"), [])

    def test_el_credito_nombra_a_todos_los_actores(self):
        """CC-BY 4.0: cada actor que sale en un video va en el crédito de la descripción."""
        src = (ROOT / "sports" / "config.py").read_text(encoding="utf-8")
        siempre, lab = src.split('CREDITO_3D = "')[1:]
        self.assertIn("Rain", siempre.split('"')[0])
        for actor in {d["actor"] for d in _constantes("reparto_lab3d.py", "REPARTO")[0].values()}:
            self.assertIn(actor.capitalize(), lab.split('"')[0])

    def test_los_personajes_se_bajan_una_vez_y_sin_ellos_no_hay_video(self):
        """24 dic: 17 máquinas bajaron a Rain y Snow a la vez, varias fallaron y el portero cambiaba al muñeco viejo a media escena."""
        txt = (FLUJOS / "sports-prueba-3d.yml").read_text(encoding="utf-8")
        trabajos = dict(re.findall(r"^  (\w+):\n(.*?)(?=^  \w+:\n|\Z)", txt.split("\njobs:\n", 1)[1], re.S | re.M))
        self.assertIn("python3 -m sports.actores", trabajos["actores"])
        self.assertNotIn("actions/cache", trabajos["tresd"])
        self.assertIn("name: actores-prueba", trabajos["tresd"])
        self.assertIn("needs.actores.result == 'success'", trabajos["tresd"])
        self.assertIn("needs.tresd.result == 'success'", trabajos["montar"])

    def test_un_personaje_que_no_baja_es_un_error(self):
        from sports import actores
        with tempfile.TemporaryDirectory() as d, mock.patch.object(actores, "CACHE", Path(d)), \
                mock.patch.object(actores.subprocess, "run", side_effect=OSError("sin red")), mock.patch("builtins.print"):
            with self.assertRaises(SystemExit) as e:
                actores.main()
            self.assertIn("ACTOR_FALTA", str(e.exception))
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_los_modelos_nuevos_cuentan_como_listos(self):
        """Cada objeto de modelos_lab3d está en OBJETOS y tiene sus dos tamaños: si falta uno, la escena sale sin él."""
        nombres, chico, grande = _constantes("modelos_lab3d.py", "OBJETOS", "CHICO", "GRANDE")
        self.assertLessEqual(nombres, lab3d.OBJETOS)
        self.assertEqual(nombres, set(chico))
        self.assertEqual(nombres, set(grande))
        for n in nombres:
            self.assertEqual(lab3d.faltantes({"lugar": "pregunta", "accion": "pensar", "objeto": n}, "general"), [])

    def test_la_playa_es_un_lugar_con_su_red(self):
        plan = {"lugar": "playa", "accion": "senalar", "cifra": {"valor": "1996"}}
        self.assertEqual(lab3d.faltantes(plan, "voleibol"), [])
        self.assertEqual(lab3d.deporte_de(plan, "voleibol"), "voleibol")

    def test_lo_que_solo_tiene_el_2d_no_cae_en_la_jugada_vieja(self):
        """El 26 dic, los balones de cada Mundial sacaban la portería chica o tiraban Blender (sin «numero»)."""
        for obj in ("balon_1930", "medalla_1968", "banderitas"):
            plan = {"lugar": "objeto", "objeto": obj}
            self.assertIn(lab3d.parecido(plan)["objeto"], lab3d.OBJETOS)
            self.assertIn(f"objeto {obj}", lab3d.faltantes(plan, "futbol"))      # sigue pendiente en el medidor
        self.assertEqual(lab3d.parecido({"objeto": "playera_ARG-1986-azul"})["tela_playera"]["color"], "#2450ae")

    def test_personas_y_equipos_reales_del_26_de_diciembre(self):
        """La persona y el uniforme salen de las mismas fichas del 2D; lo que el 3D no sabe vestir sigue pendiente."""
        f = lab3d.fichas({"lugar": "pista", "persona": "obadele-thompson"})
        self.assertEqual((f["prota"]["pelo"], f["prota"]["uniforme"]["tipo"]), ("rapado", "tirantes"))
        self.assertEqual(lab3d.faltantes({"lugar": "pista", "accion": "correr", "persona": "obadele-thompson"}, "atletismo"), [])
        juntos = {"lugar": "estadio", "accion": "juntos", "equipo": "ARG", "rival": "GER-1982", "marcador": ["ARG", "GER", 1, 3]}
        self.assertEqual(lab3d.faltantes(juntos, "futbol"), [])
        self.assertEqual(lab3d.fichas(juntos)["rival"][0]["uniforme"]["nombre"], "Alemania Federal, 1982")
        for plan, falta in (({"accion": "juntos", "rival": "49ers-2005"}, "gorro casco_americano"),
                            ({"accion": "patear", "rival": "GER-1982"}, "campo rival"), ({"persona": "nadie"}, "campo persona")):
            self.assertIn(falta, lab3d.faltantes({"lugar": "estadio", **plan}, "futbol"))

    def test_cada_ficha_que_el_medidor_da_por_lista_se_puede_vestir(self):
        """Los nombres que acepta el medidor existen en el código que esculpe el pelo y el gorro."""
        src = (ROOT / "sports" / "fichas_lab3d.py").read_text(encoding="utf-8")
        for nombre in (lab3d.PEINADOS | lab3d.GORROS | lab3d.VESTIDOS) - {"", "playera", "corto"}:
            self.assertIn(f'"{nombre}"', src)

    def test_el_protagonista_es_el_mismo_en_todo_el_short(self):
        guion = {"slug": "x", "deporte": "futbol", "scenes": [
            {"dibujo": {"lugar": "pregunta", "accion": "pensar", "objeto": "balon_cafe", "equipo": "ARG-1958-amarilla"}},
            {"dibujo": {"lugar": "estadio", "accion": "juntos", "rival": "GER-1982"}},
            {"dibujo": {"lugar": "estadio", "accion": "juntos", "equipo": "ARG", "rival": "GER-1982"}}]}
        planes = [lab3d.plan_3d(sc, i, "futbol", "x", lab3d.elenco(guion)[i]) for i, sc in enumerate(guion["scenes"])]
        self.assertEqual([p["fichas"]["prota"]["uniforme"]["color"] for p in planes[:2]], ["#f2c230"] * 2)
        self.assertEqual(planes[2]["fichas"]["prota"]["uniforme"]["nombre"], "Argentina")
        self.assertEqual(planes[1]["balon"], "balon_cafe")

    def test_si_la_voz_habla_del_aparato_del_viento_se_ve(self):
        sc = {"narration_es": "Junto a la pista hay un aparato que mide el viento.", "dibujo": {"lugar": "pista", "accion": "senalar"}}
        self.assertEqual(lab3d.plan_3d(sc, 4, "atletismo")["aparato"], "anemometro")
        self.assertNotIn("aparato", lab3d.plan_3d({**sc, "narration_es": "El viento empuja."}, 4, "atletismo"))

    def test_moto_raqueta_titulo_y_marcador_del_25_de_diciembre(self):
        for plan, dep in (({"lugar": "carretera", "moto": True}, "ciclismo"), ({"lugar": "objeto", "objeto": "raqueta"}, "tenis"),
                          ({"lugar": "diamante", "titulo": "STRUCK"}, "beisbol"),
                          ({"lugar": "estadio", "accion": "senalar", "marcador": ["MEX", "SUI", 1, 2]}, "futbol")):
            self.assertEqual(lab3d.faltantes(plan, dep), [])
        self.assertEqual(lab3d.visual_de_jugada({"tipo": "icono", "dibujo": {"lugar": "diamante", "titulo": "K"}})["valor"], "K")

    def test_el_resultado_va_al_centro_del_marcador(self):
        plan = lab3d.plan_3d({"narration_es": "Suiza ganó.", "dibujo": {"lugar": "estadio", "accion": "senalar", "marcador": ["MEX", "SUI", 1, 2]}}, 4, "futbol")
        self.assertEqual(plan["cifra"]["valor"], "1 - 2")
        self.assertTrue(all(Path(t).exists() for t in plan["telas"]))

    def test_si_la_voz_dice_que_la_moto_se_aparta_se_ve(self):
        def moto(voz):
            return lab3d.plan_3d({"narration_es": voz, "dibujo": {"lugar": "carretera", "moto": True}}, 3, "ciclismo")["moto"]
        self.assertEqual(moto("Cuando faltan tres vueltas, la moto se aparta."), "se aparta")
        self.assertIs(moto("La moto marca el paso."), True)

    def test_cada_sede_con_ficha_tiene_su_telon(self):
        """27 dic: el lugar que nombra la voz es el que se ve; una sede nueva en sedes.json necesita su dibujo en 3D."""
        from sports import sedes_lab3d
        self.assertEqual([k for k in sedes_lab3d.sedes() if not sedes_lab3d.lista(k)], [])
        im = sedes_lab3d.telon("roland-garros")
        self.assertEqual(im.size, (4400, 2244))              # la medida de escena_lab3d.fondo_lab
        self.assertGreater(im.getpixel((2200, 300))[2], 150)       # de día

    def test_la_sede_cuenta_en_el_medidor(self):
        base = {"lugar": "tenis", "accion": "senalar"}
        self.assertEqual(lab3d.faltantes({**base, "sede": "roland-garros"}, "tenis"), [])
        self.assertEqual(lab3d.faltantes({**base, "sede": ""}, "tenis"), [])
        self.assertEqual(lab3d.faltantes({**base, "sede": "no-existe"}, "tenis"), ["sede no-existe"])
        self.assertEqual(lab3d.faltantes({**base, "sede": "azteca"}, "tenis"), ["sede azteca"])       # es de otro lugar

    def test_la_pregunta_se_hace_en_la_cancha_del_short(self):
        """119: la pregunta de Roland Garros salía en una cancha azul de noche."""
        g = {"slug": "x", "deporte": "tenis", "scenes": [
            {"narration_es": "¿De qué son?", "visual": {}, "dibujo": {"lugar": "pregunta", "accion": "pensar"}},
            {"narration_es": "De ladrillo.", "visual": {}, "dibujo": {"lugar": "tenis", "accion": "senalar", "superficie": "arcilla", "sede": "roland-garros"}}]}
        p = lab3d.plan_3d(g["scenes"][0], 0, "tenis", "x", lab3d.elenco(g)[0])
        self.assertEqual((p["sede"], p["superficie"], p["noche"]), ("roland-garros", "arcilla", False))
        g["scenes"].append({"narration_es": "Y en otro.", "visual": {}, "dibujo": {"lugar": "tenis", "accion": "senalar", "superficie": "pasto", "sede": "wimbledon"}})
        self.assertNotIn("sede", lab3d.elenco(g)[0])           # con dos estadios, la pregunta no toma ninguno

    def test_si_la_voz_cuenta_las_capas_se_ven(self):
        sc = {"narration_es": "Debajo hay capas de piedra.", "dibujo": {"lugar": "taller", "objeto": "pelota_tenis"}}
        self.assertEqual(lab3d.plan_3d(sc, 0, "tenis")["aparato"], "capas")

    def test_la_alberca_muestra_de_que_habla_la_voz(self):
        """122: la voz hablaba de tres metros de fondo y los nadadores iban encima de un piso pintado."""
        def plan(voz, **dibujo):
            return lab3d.plan_3d({"narration_es": voz, "dibujo": {"lugar": "alberca", **dibujo}}, 1, "natacion")
        tres = plan("Muchas miden tres metros de fondo: ahí no alcanza a pararse ni un gigante.", cifra={"valor": "3", "etiqueta": "METROS"})
        self.assertEqual((tres["aparato"], tres["hondo"]), ("gigante", 3.0))
        self.assertEqual(plan("La de París medía dos metros con quince.", cifra={"valor": "2.15", "etiqueta": "METROS"})["hondo"], 2.15)
        self.assertEqual(plan("Cada brazada la revuelve, también hacia abajo.", vista="fondo")["aparato"], "revuelve")
        self.assertEqual(plan("Los discos giran con el agua.", vista="fondo")["aparato"], "discos")
        self.assertNotIn("aparato", plan("El centro es un premio."))
        self.assertNotIn("hondo", plan("Nadó cien metros.", cifra={"valor": "100", "etiqueta": "METROS"}))     # la distancia no es el fondo
        self.assertEqual(lab3d.faltantes({"lugar": "alberca", "vista": "fondo"}, "natacion"), [])

    def test_en_el_lodo_se_ven_los_zapatos_de_los_que_habla_la_voz(self):
        def ap(voz, **d):
            return lab3d.plan_3d({"narration_es": voz, "dibujo": {"lugar": "lodo", **d}}, 1, "futbol").get("aparato")
        self.assertEqual(ap("Llevaban tacos que se atornillan."), "tacos")
        self.assertEqual(ap("Con los zapatos mojados."), "zapatos")
        self.assertIsNone(ap("Los tacos ganaron.", cifra={"valor": "3"}))        # con cifra manda el número
        self.assertEqual(lab3d.faltantes({"lugar": "lodo"}, "futbol"), [])

    def test_copas_imprenta_y_portero_del_28_de_diciembre(self):
        for obj in ("copa_mundial", "jules_rimet", "jarra_clarete", "bota_oro", "bandera_USA"):
            self.assertEqual(lab3d.faltantes({"lugar": "pregunta", "accion": "pensar", "objeto": obj}, "futbol"), [], obj)
        self.assertEqual(lab3d.faltantes({"lugar": "objeto", "objeto": "bandera_XYZ"}, "futbol"), ["objeto bandera_XYZ"])
        plan = lab3d.plan_3d({"narration_es": "Se la robaron.", "dibujo": {"lugar": "imprenta", "titulo_periodico": "1983", "objeto": "jules_rimet"}}, 4, "futbol")
        self.assertTrue(Path(plan["portada"]).exists())
        self.assertEqual(lab3d.faltantes({"lugar": "imprenta", "titulo_periodico": "1983", "objeto": "jules_rimet"}, "futbol"), [])
        portero = {"lugar": "hielo", "accion": "patinar", "gorro": "mascara_portero", "rival": "rangers-1959"}
        self.assertTrue(lab3d.de_portero({**portero, "persona": "jacques-plante"}))
        self.assertEqual(lab3d.faltantes({**portero, "persona": "jacques-plante"}, "hockey"), [])
        self.assertIn("campo rival", lab3d.faltantes(portero, "hockey"))        # sin saber quién es el portero no hay a quién ponerle la máscara

    def test_lanzar_solo_donde_se_lanza_y_playeras_de_ficha(self):
        self.assertEqual(lab3d.faltantes({"lugar": "diamante", "accion": "lanzar"}, "beisbol"), [])
        self.assertEqual(lab3d.faltantes({"lugar": "pista", "accion": "lanzar", "objeto": "jabalina"}, "atletismo"), [])
        self.assertIn("acción lanzar", lab3d.faltantes({"lugar": "hielo", "accion": "lanzar"}, "hockey"))
        self.assertEqual(lab3d.faltantes({"lugar": "objeto", "objeto": "playera_ARG-1986-azul"}, "futbol"), [])
        self.assertTrue(lab3d.faltantes({"lugar": "objeto", "objeto": "playera_XYZ"}, "futbol"))



def _constantes(archivo: str, *nombres: str) -> list:
    """Constantes de un módulo que importa Blender, sin importarlo (las pruebas corren sin bpy)."""
    arbol = ast.parse((ROOT / "sports" / archivo).read_text(encoding="utf-8"))
    d = {n.targets[0].id: n.value for n in arbol.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    return [ast.literal_eval(d[n]) for n in nombres]


if __name__ == "__main__":
    unittest.main()
