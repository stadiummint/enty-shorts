"""Pruebas del laboratorio 3D (sports/lab3d.py): que nunca entre a producción y que el medidor diga la verdad.

  python -m unittest tests.test_lab3d -v
"""
import ast
import math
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

    def test_el_control_de_la_cola_tiene_tiempo_para_terminar(self):
        # 28 dic: con las reglas nuevas del encuadre el control de las 335 escenas de la cola tardó 37 minutos en el pull
        # request y el límite del trabajo era de 40: un día lento lo cortaba y el pull request quedaba en rojo sin error
        txt = (FLUJOS / "sports-calidad.yml").read_text(encoding="utf-8")
        trabajo = txt.split("\n  lab3d:\n")[1].split("\n  portadas:")[0]
        self.assertGreaterEqual(int(re.search(r"timeout-minutes: (\d+)", trabajo)[1]), 60)
        self.assertIn("python -m sports.lab3d --revisar --cola", trabajo)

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
        self.assertTrue(lab3d.es_tiro({"lugar": "museo"}, "futbol"))            # el parque ya tiene su set (29 dic)
        for plan, dep in (({"lugar": "parque"}, "futbol"), ({"lugar": "museo"}, "beisbol"), ({"lugar": "imprenta"}, "futbol"), ({"lugar": "pregunta"}, "futbol"), ({}, "futbol"),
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

    def test_las_jugadas_con_nombre_se_actuan(self):
        """31 dic: el 3D cambiaba la Cuauhtemiña, la Panenka y la chilena por una patada cualquiera (118, 129 y 149)."""
        for accion in lab3d.CON_NOMBRE:
            plan = {"lugar": "estadio", "accion": accion, "porteria": True}
            self.assertEqual(lab3d.parecido(plan)["accion"], accion)
            self.assertEqual(lab3d.faltantes(plan, "futbol"), [])
            self.assertEqual(lab3d.parecido({**plan, "lugar": "playa"})["accion"], "patear")
            for dur in (3.0, 4.2, 5.6, 7.5):
                n = int(dur * 30)
                reloj, corte = lab3d.reloj_jugada(accion, n, 30)
                self.assertEqual(sorted(reloj), list(range(1, n + 1)))
                tramo = [reloj[f] for f in range(1, min(corte, n + 1))]
                self.assertEqual(tramo, sorted(tramo))                       # el tiempo de la jugada nunca va hacia atrás
                ev = lab3d.eventos(plan, "futbol", dur)
                self.assertTrue(ev and all(0 <= t < dur for _, t, _ in ev), (accion, dur, ev))
        self.assertEqual(lab3d.faltantes({"lugar": "estadio", "accion": "cuauhtemina", "rival": "KOR"}, "futbol"), [])
        self.assertEqual(lab3d.parecido({"lugar": "estadio", "accion": "rabona"})["accion"], "patear")
        self.assertIn("acción rabona", lab3d.faltantes({"lugar": "estadio", "accion": "rabona"}, "futbol"))
        self.assertNotIn("red", [e[0] for e in lab3d.eventos({"lugar": "estadio", "accion": "panenka", "porteria": "sin_red"}, "futbol", 5.6)])

    def test_el_hielo_muestra_de_que_habla_la_voz(self):
        """31 dic, 166: señalaba el aire, empujaba nieve y el disco negro salía contra la tribuna oscura."""
        for dibujo, voz, aparato in (({"lugar": "hielo", "accion": "senalar"}, "Sin pintura se vería el concreto gris.", "concreto"),
                                     ({"lugar": "hielo", "accion": "trabajar"}, "Encima le rocían pintura blanca.", "pintura"),
                                     ({"lugar": "hielo", "accion": "trabajar"}, "Limpian el hielo otra vez.", None),
                                     ({"lugar": "objeto", "objeto": "disco"}, "Un disco negro se ve bien sobre hielo blanco.", "contraste"),
                                     ({"lugar": "objeto", "objeto": "disco"}, "El disco pesa 170 gramos.", None)):
            plan = lab3d.plan_3d({"narration_es": voz, "dibujo": dibujo}, 1, "hockey", "x")
            self.assertEqual(plan.get("aparato"), aparato, voz)
        self.assertEqual(lab3d.faltantes({"lugar": "hielo", "accion": "maquina"}, "hockey"), [])
        self.assertIn("acción maquina", lab3d.faltantes({"lugar": "estadio", "accion": "maquina"}, "futbol"))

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
        # con dos estadios toma el primero: sin ninguno, la pregunta salía en un estadio de noche que no era el de la historia
        self.assertEqual(lab3d.elenco(g)[0]["sede"], "roland-garros")

    def test_la_bandera_de_futbol_va_al_aire_libre_y_de_dia(self):
        """111: «Argelia terminó un día antes» salía en El Molinón, donde Argelia no jugó (lista del 28 dic, 251)."""
        g = {"slug": "x", "deporte": "futbol", "scenes": [
            {"narration_es": "Argelia terminó antes.", "visual": {}, "dibujo": {"lugar": "bandera", "pais": "ALG"}},
            {"narration_es": "Alemania ganó.", "visual": {}, "dibujo": {"lugar": "estadio", "accion": "juntos", "equipo": "GER-1982",
                                                                         "rival": "AUT-1982", "sede": "molinon-1982"}}]}
        bandera = lab3d.elenco(g)[0]
        self.assertNotIn("sede", bandera)
        self.assertIs(bandera["noche"], False)            # el estadio del Short es de día (su ficha): la bandera no sale de noche
        g["deporte"] = "tenis"                            # en otro deporte la bandera sí se ve en la cancha del Short
        g["scenes"][1]["dibujo"] = {"lugar": "tenis", "accion": "senalar", "sede": "roland-garros"}
        self.assertEqual(lab3d.elenco(g)[0]["sede"], "roland-garros")

    def test_el_short_de_1982_es_corto(self):
        """L48: todos salían con el short a la rodilla, que es el de hoy."""
        self.assertEqual([lab3d.short_de_epoca(e) for e in ("GER-1982", "ARG-1986-azul", "GER", "ARG-1958-amarilla", "bulls-1996", None)],
                         ["corto", "corto", None, None, None, None])
        f = lab3d.fichas({"lugar": "estadio", "accion": "juntos", "equipo": "GER-1982", "rival": "AUT-1982"})
        self.assertEqual([q["uniforme"]["short"] for q in (f["prota"], f["suyo"][0], f["rival"][0])], ["corto"] * 3)
        hoy = lab3d.fichas({"lugar": "estadio", "accion": "juntos", "equipo": "ARG", "rival": "GER"})
        self.assertEqual([q["uniforme"].get("short") for q in (hoy["prota"], hoy["rival"][0])], [None, None])
        corto, largo = _constantes("ropa_lab3d.py", "CORTO")[0], _constantes("ropa_lab3d.py", "SHORTS")[0]["futbol"]
        self.assertGreater(corto[0], largo[0])            # el corto acaba más arriba del muslo que el de hoy

    def test_el_equipo_que_la_voz_deja_fuera_se_va(self):
        """L53: «…y Argelia quedó fuera» y en la imagen no pasaba nada."""
        rivales = {"AUT-1982", "ALG-1982"}
        self.assertEqual(lab3d.se_va("El gol cayó a los diez minutos, y Argelia quedó fuera.", rivales), "ALG-1982")
        self.assertIsNone(lab3d.se_va("Argelia ganó su partido.", rivales))
        self.assertIsNone(lab3d.se_va("Y Chile quedó fuera.", rivales))            # no es un equipo de este Short
        g = {"slug": "x", "deporte": "futbol", "scenes": [
            {"narration_es": "Argelia terminó antes.", "visual": {}, "dibujo": {"lugar": "bandera", "pais": "ALG"}},
            {"narration_es": "Alemania y Austria.", "visual": {}, "dibujo": {"lugar": "estadio", "accion": "juntos", "equipo": "GER-1982", "rival": "AUT-1982"}},
            {"narration_es": "El gol cayó pronto, y Argelia quedó fuera.", "visual": {}, "dibujo": {"lugar": "estadio", "accion": "senalar"}}]}
        self.assertEqual([e.get("fuera") for e in lab3d.elenco(g)], [None, None, "ALG-1982"])

    def test_la_palabra_va_arriba_cuando_nombra_al_numero(self):
        """L46 y L52: con todas abajo se leía «1982 Mundial» y «10 minuto»."""
        arriba = [{"valor": "1982", "etiqueta": "MUNDIAL"}, {"valor": "1970", "etiqueta": "AÑO"}, {"valor": "10", "etiqueta": "MINUTO"},
                  {"valor": "4", "etiqueta": "CARRIL"}]
        abajo = [{"valor": "40", "etiqueta": "TONELADAS"}, {"valor": "10", "etiqueta": "MINUTOS"}, {"valor": "2", "etiqueta": "MILÍMETROS"},
                 {"valor": "9.58", "etiqueta": "SEGUNDOS"}, {"valor": "3285", "etiqueta": "KILÓMETROS"}]
        self.assertEqual([lab3d.palabra_arriba(c) for c in arriba + abajo], [True] * len(arriba) + [False] * len(abajo))
        plan = lab3d.plan_3d({"narration_es": "Fue en 1982.", "dibujo": {"lugar": "bandera", "pais": "ALG", "cifra": arriba[0]}}, 1, "futbol")
        self.assertIs(plan["palabra_arriba"], True)
        self.assertEqual(plan["palabra"], {"es": "MUNDIAL", "en": "WORLD CUP"})

    def test_un_rotulo_en_singular_es_un_error(self):
        """L52 y 139: «10 MINUTO». Lo que cuenta más de uno va en plural; la palabra que nombra al número va arriba de él."""
        self.assertTrue(lab3d.rotulo_en_singular({"valor": "9.58", "etiqueta": "SEGUNDO"}))
        self.assertTrue(lab3d.rotulo_en_singular({"valor": "40", "etiqueta": "tonelada"}))
        for bien in ({"valor": "10", "etiqueta": "MINUTO"}, {"valor": "10", "etiqueta": "MINUTOS"}, {"valor": "1", "etiqueta": "PERSONA"},
                     {"valor": "1982", "etiqueta": "MUNDIAL"}, {"valor": "2-1", "etiqueta": "GOL"}, {"valor": "7"}, {}):
            self.assertFalse(lab3d.rotulo_en_singular(bien), bien)
        malo = lab3d.errores_del_rotulo({"lugar": "pista", "cifra": {"valor": "9.58", "etiqueta": "SEGUNDO"}})
        self.assertEqual([e["regla"] for e in malo], ["PALABRA_EN_SINGULAR"])
        self.assertEqual(lab3d.errores_del_rotulo({"lugar": "pista", "cifra": {"valor": "9.58", "etiqueta": "SEGUNDOS"}}), [])

    def test_si_la_voz_dice_que_riegan_la_cancha_se_ve(self):
        """L33, 244 y 245: «la riegan todos los días» y nadie regaba."""
        def riego(voz, lugar="tenis"):
            return lab3d.plan_3d({"narration_es": voz, "dibujo": {"lugar": lugar, "accion": "festejar"}}, 4, "tenis").get("riego", False)
        self.assertTrue(riego("Por eso la riegan todos los días."))
        self.assertTrue(riego("Un jardinero la moja con la manguera."))
        self.assertFalse(riego("Por eso la cuidan todos los días."))
        self.assertFalse(riego("La riegan todos los días.", "estadio"))

    def test_el_peloteo_de_tenis_va_y_viene_y_lo_gana_el_protagonista(self):
        """L24 a L31: la pelota no cruzaba la red y los golpes no sonaban en su cuadro."""
        for dur in (3.0, 4.45, 6.0, 8.0):
            golpes = lab3d.voleas(dur)
            self.assertEqual([q for _, q in golpes], [1, 0] * (len(golpes) // 2))          # se la pasan: rival, protagonista…
            self.assertEqual(golpes[-1][1], 0)                                              # y el punto es del protagonista
            self.assertGreaterEqual(dur - golpes[-1][0], 2.0)                               # con tiempo para verlo botar y festejar
            tiempos = [t for t, _ in golpes]
            self.assertTrue(all(abs((b - a) - lab3d.VUELO_VOLEA) < 1e-6 for a, b in zip(tiempos, tiempos[1:])))
        plan = {"lugar": "tenis", "accion": None, "cifra": {"valor": "2"}}
        self.assertTrue(lab3d.es_peloteo(plan, "tenis"))
        self.assertFalse(lab3d.es_peloteo({**plan, "accion": "senalar"}, "tenis"))
        ev = lab3d.eventos(plan, "tenis", 4.45)
        self.assertEqual([t for n, t, _ in ev if n == "toc"], [t for t, _ in lab3d.voleas(4.45) if t > 0.1])       # cada raquetazo suena
        self.assertEqual(ev[-1][0], "publico")

    def test_lo_que_pasa_detras_de_la_cabeza_se_mide_viendo(self):
        """254, L19 y L59: el techo, el frente de un balcón o una raya del piso quedaban detrás de una cara porque la cámara
        solo conocía las líneas que alguien había registrado a mano. Ahora mira el dibujo que de verdad queda detrás: el
        público pintado no cuenta como línea, una franja clara sí, y en el piso basta una raya delgada."""
        import random
        from PIL import Image, ImageDraw
        from sports import sedes_lab3d
        umbral = _constantes("escena_lab3d.py", "SALTO_FONDO")[0]
        self.assertEqual(sedes_lab3d.salto([10, 10, None, 50, 52]), 40)            # sin dato vale lo anterior
        self.assertEqual(sedes_lab3d.salto([10, 20, 30, 40], 3), 30)               # y se compara a `paso` lugares
        self.assertEqual(sedes_lab3d.salto([None, None]), 0.0)
        azar = random.Random(7)
        tribuna = Image.new("RGB", (800, 1200), (70, 74, 90))
        lapiz = ImageDraw.Draw(tribuna)
        for _ in range(9000):                                                     # el público: cabezas claras y oscuras
            x, y, tono = azar.randrange(800), azar.randrange(1200), azar.choice((35, 60, 120, 150))
            lapiz.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(tono, tono, tono))
        lapiz.rectangle([0, 580, 800, 620], fill=(236, 236, 232))                 # el frente de un balcón
        gris, u0, u1 = sedes_lab3d.suave(tribuna, True)
        self.assertEqual((u0, u1), (0.0, 1.0))
        columna = [float(t) for t in gris[:, gris.shape[1] // 2]]
        self.assertLess(sedes_lab3d.salto(columna[20:120], 3), umbral)            # pura gente: detrás de la cabeza no pasa nada
        self.assertGreaterEqual(sedes_lab3d.salto(columna[120:180], 3), umbral)   # el balcón sí es una línea
        ancho = Image.new("RGB", (sedes_lab3d.ANCHO_MEDIDO * 2, 40), (70, 74, 90))
        _gris, u0, u1 = sedes_lab3d.suave(ancho, True)
        self.assertEqual((u0, u1), (0.25, 0.75))                                  # de un telón solo se mide el centro
        piso = Image.new("RGB", (400, 400), (176, 92, 60))
        ImageDraw.Draw(piso).rectangle([0, 200, 400, 203], fill=(240, 240, 235))  # una raya de la cancha, de 4 pixeles
        gris, _u0, _u1 = sedes_lab3d.suave(piso, False)
        self.assertGreaterEqual(sedes_lab3d.salto([float(t) for t in gris[:, 200]], 3), umbral)
        estadio, _u0, _u1 = sedes_lab3d.suave(sedes_lab3d.telon("molinon-1982", False), True)
        centro = [float(t) for t in estadio[:, estadio.shape[1] // 2]]
        self.assertGreaterEqual(sedes_lab3d.salto(centro, 3), umbral)             # el estadio pintado tiene sus franjas
        self.assertLess(sedes_lab3d.salto(centro[:200], 3), umbral)               # y el cielo, ninguna
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        malas = src[src.index("def _lineas_malas"):]
        self.assertIn("_salto_detras(pos, p) >= SALTO_FONDO", malas[:malas.index("\ndef ", 10)])     # la cámara y el control lo usan
        self.assertGreaterEqual(_constantes("escena_lab3d.py", "AIRE_CORONILLA")[0], 0.05)           # y con aire sobre el pelo

    def test_el_cielo_sigue_arriba_del_telon(self):
        """Una toma desde abajo (el cierre del Azteca, con la cabeza contra el cielo) veía dónde acaba el cielo pintado y,
        encima, el vacío gris. El cielo se alarga en toda escena con telón, uno solo por escena, y el control avisa si por
        la orilla de arriba del cuadro no hay nada detrás."""
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("N._cielo(_telon())", src[src.index("\ndef escena("):src.index("\ndef _escena(")])
        revisar = src[src.index("\ndef revisar_escena("):]
        revisar = revisar[:revisar.index("\ndef ", 10)]
        self.assertIn("if _hueco_arriba():", revisar)
        self.assertIn('anota("HUECO_EN_EL_CIELO"', revisar)
        tenis = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8")
        cielo = tenis[tenis.index("\ndef _cielo("):]
        self.assertIn('bpy.data.objects.get("cielo_lab") is not None', cielo[:cielo.index("\ndef ", 10)])

    def test_los_adornos_del_lugar_salen_enteros_o_no_salen(self):
        """La orilla del cuadro partía un frasco de la repisa y el tablero de herramientas del taller (239): cada adorno
        lleva su marca, la cámara descarta la toma que lo corta y el control lo mide."""
        sets = (ROOT / "sports" / "sets_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('bote["adorno"] = 1', sets)
        self.assertIn('tablero["adorno"], tablero["a_cuadro"] = 1, "marco"', sets)
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        toma = src[src.index("\ndef _malas_en_la_toma("):]
        self.assertIn("_adornos_cortados(", toma[:toma.index("\ndef ", 10)])
        encuadre = src[src.index("\ndef _revisar_encuadre("):]
        self.assertIn('"ADORNO_CORTADO"', encuadre[:encuadre.index("\ndef ", 10)])

    def test_la_raqueta_de_quien_habla_da_la_cara_a_la_camara(self):
        """Colgaba con el aro hacia adelante y las cuerdas viendo de lado: de frente se veía de canto, como una línea roja
        (47). Ahora cuelga hacia afuera con las cuerdas hacia la cámara, y el control mide cuánto le da la cara."""
        tenis = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8")
        lado = tenis[tenis.index("\ndef al_lado("):]
        lado = lado[:lado.index("\ndef ", 10)]
        self.assertIn("Vector((0.0, -1.0, 0.12))", lado)                    # las cuerdas ven al frente, hacia la cámara
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        encuadre = src[src.index("\ndef _revisar_encuadre("):]
        encuadre = encuadre[:encuadre.index("\ndef ", 10)]
        self.assertIn("_de_cara(q, sc.camera.matrix_world.translation)", encuadre)
        self.assertIn('"RAQUETA_DE_CANTO"', encuadre)
        self.assertTrue(0.3 <= _constantes("escena_lab3d.py", "CANTO")[0] <= 0.5)

    def test_una_raya_del_piso_no_va_pegada_a_la_orilla_de_abajo(self):
        """La pregunta del tenis salía con una raya de la cancha pegada a la orilla de abajo del cuadro: una tira blanca a lo
        ancho, como un defecto del video. La cámara descarta esa toma y el control la mide (de paso no cuenta)."""
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        toma = src[src.index("\ndef _malas_en_la_toma("):]
        self.assertIn("_raya_en_la_orilla(pos, mira, lente)", toma[:toma.index("\ndef ", 10)])
        encuadre = src[src.index("\ndef _revisar_encuadre("):]
        encuadre = encuadre[:encuadre.index("\ndef ", 10)]
        self.assertIn('"LINEA_EN_LA_ORILLA"', encuadre)
        self.assertIn('regla.startswith("LINEA_")', encuadre)                # se mide como las demás líneas: de paso no cuenta
        raya = src[src.index("\ndef _raya_en_la_orilla("):]
        raya = raya[:raya.index("\ndef ", 10)]
        self.assertIn("orilla - encima >= SALTO_FONDO", raya)                # la orilla, más clara que el piso de encima
        self.assertGreaterEqual(len(_constantes("escena_lab3d.py", "COLUMNAS_ORILLA")[0]), 5)

    def test_el_peloteo_se_ve_desde_arriba_y_del_lado_de_la_raya(self):
        """Desde 6.5 de alto la banda de la red pasaba detrás de la cabeza de la jugadora, y desde su izquierda la raya del
        centro se le perdía detrás de las piernas. La cámara va más alta que 2.03 + 0.441 × 13 (la altura desde la que la
        banda, a 13 de distancia, le queda por arriba de la coronilla) y del lado de la raya; quien espera, sostiene la
        raqueta con las dos manos y no lleva la mano libre abierta sobre el abdomen (241)."""
        import re
        tenis = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8")
        peloteo = tenis[tenis.index("\ndef peloteo("):]
        peloteo = peloteo[:peloteo.index("\ndef ", 10)]
        toma = re.search(r"tomas = \[\(1, frames, Vector\(\(([-\d.]+), red - ([\d.]+), ([\d.]+)\)\), Vector\(\(([-\d.]+), red - ([\d.]+), ([\d.]+)\)\)", peloteo)
        self.assertIsNotNone(toma)
        x0, lejos0, alto0, x1, lejos1, alto1 = map(float, toma.groups())
        ella = float(re.search(r"sitios = \(\(([-\d.]+), red - ([\d.]+)", peloteo).group(1))
        de_la_red = float(re.search(r"sitios = \(\(([-\d.]+), red - ([\d.]+)", peloteo).group(2))
        for x, lejos, alto in ((x0, lejos0, alto0), (x1, lejos1, alto1)):
            banda = 0.914 * 2.2                                              # la red al centro, en unidades
            sobre_ella = alto * de_la_red / lejos + banda * (1 - de_la_red / lejos)      # por dónde le pasa la banda
            self.assertGreater(sobre_ella, 2.3 * 1.95, (x, lejos, alto))     # arriba de su coronilla, con aire
            self.assertGreater(x, ella)                                      # del lado de la raya del centro (x = 0)
        self.assertIn('p.dedos_actor = {"l": "agarra"}', peloteo)
        listo = _constantes("tenis_lab3d.py", "LISTO")[0]
        puno, libre = listo[0], listo[3]
        self.assertLess(sum((a - b) ** 2 for a, b in zip(puno, libre)) ** 0.5, 0.2)      # la mano libre, junto a la raqueta

    def test_de_espaldas_no_asoman_las_pestanas(self):
        """Vista de espaldas, la pieza de pestañas y cejas del actor asomaba fuera del contorno de la cara (240): en los
        cuadros en que la cara ya no se le ve a la cámara, no se dibujan; y no reaparecen cuando el actor está escondido."""
        import math
        act = (ROOT / "sports" / "actuacion_lab3d.py").read_text(encoding="utf-8")
        f = act[act.index("\ndef de_espaldas("):]
        f = f[:f.index("\ndef ", 10)]
        self.assertIn('act.malla("eyelashes"), act.malla("eyebrows")', f)
        self.assertIn("fuera = cabeza.hide_render or frente.dot(hacia) < ESPALDAS", f)
        self.assertIn('o.keyframe_insert("hide_render", frame=f)', f)
        self.assertIn("ESPALDAS = math.cos(math.radians(105))", act)
        self.assertLess(math.cos(math.radians(105)), 0)                      # de perfil todavía se ven
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        vestir = src[src.index("\ndef vestir_actores("):]
        self.assertIn("A.de_espaldas(act, p, cuadros)", vestir[:vestir.index("\ndef ", 10)])

    def test_el_techo_de_la_tribuna_no_es_blanco_de_dia(self):
        """Una camiseta blanca se perdía contra el canto casi blanco del techo, de los hombros para arriba (220 y 254): de
        día el techo y sus postes van a media luz. De noche siguen como estaban."""
        from PIL import ImageStat
        from sports import sedes_lab3d
        fila = int(sedes_lab3d.Telon(False).y(0.340))                       # a media altura del canto del techo de El Molinón
        for noche, tope in ((False, 190), (True, 190)):
            im = sedes_lab3d.telon("molinon-1982", noche).convert("L")
            centro = im.crop((im.width // 2 - 300, fila - 6, im.width // 2 + 300, fila + 6))
            self.assertLess(ImageStat.Stat(centro).mean[0], tope, noche)
        self.assertLess(sedes_lab3d.CANTO_DEL_TECHO[False], 0.75)
        self.assertEqual(sedes_lab3d.CANTO_DEL_TECHO[True], 1.0)
        self.assertLess(max(_constantes("escena_lab3d.py", "CUBIERTA_DE_DIA")[0]), 190)

    def test_la_silla_del_juez_sale_entera_o_no_sale(self):
        # la orilla del cuadro partía la silla del juez cuando la jugadora señala el número (lista del 28 dic, 239): es una
        # sola pieza que puede faltar, y se quita de la toma que la parte en vez de obligar a cambiar de toma
        tenis, escena = ((ROOT / "sports" / f"{n}_lab3d.py").read_text(encoding="utf-8") for n in ("tenis", "escena"))
        self.assertIn('S._juntar(piezas, "silla_juez"', tenis)
        self.assertIn('silla["se_quita"]', tenis)
        camaras = escena.split("def camaras(")[1].split("\ndef ")[0]
        self.assertIn("quitar_lo_que_no_cabe(frames)", camaras)
        self.assertIn("o.hide_render = o.hide_viewport = True", escena.split("def quitar_lo_que_no_cabe(")[1].split("\ndef ")[0])
        self.assertIn("_adornos_cortados(_ver, True)", escena.split("def _revisar_encuadre(")[1])     # el control sí la cuenta
        self.assertNotIn("True", escena.split("def _malas_en_la_toma(")[1].split("\ndef ")[0].split("_adornos_cortados(")[1].split("\n")[0])

    def test_la_pelota_de_tenis_es_de_fieltro_y_se_le_ve_la_costura(self):
        # la costura blanca apenas se distinguía y la pelota brillaba como plástico (lista del 28 dic, 40 y 45)
        from PIL import Image
        fuente = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8")
        medio, = _constantes("tenis_lab3d.py", "MEDIA_COSTURA")
        self.assertGreaterEqual(2 * medio * 33, 3.5)              # en una pelota de 33 mm de radio, 3.5 mm o más de costura
        pinta = next(n for n in ast.parse(fuente).body if isinstance(n, ast.FunctionDef) and n.name == "_dibujo_de_fieltro")
        mundo = {"Path": Path, "MEDIA_COSTURA": medio}
        exec(compile(ast.Module([pinta], []), "tenis_lab3d", "exec"), mundo)
        with tempfile.TemporaryDirectory() as tmp:
            im = Image.open(mundo["_dibujo_de_fieltro"](Path(tmp) / "pelota.png")).convert("RGB")
        ancho, alto = im.size
        blanca = lambda x, y: min(im.getpixel((x, y))) > 225      # noqa: E731
        vueltas = [sum(blanca(x, y) for y in range(alto)) for x in range(0, ancho, 16)]
        self.assertTrue(all(vueltas), "la costura da toda la vuelta: se ve desde cualquier lado")
        self.assertGreater(sum(blanca(x, y) for x in range(0, ancho, 4) for y in range(0, alto, 4)) / (ancho * alto / 16), 0.03)
        ya = fuente.split("def fieltro(")[1].split("\ndef ")[0]
        self.assertIn('b.inputs["Roughness"].default_value = 0.9', ya)
        self.assertIn("ShaderNodeBump", ya)
        self.assertIn("N.fieltro(E.TEX)", (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8").split("def camaras(")[1].split("\ndef ")[0])

    def test_el_pizarron_dice_la_medida_del_guion(self):
        # lo escrito en el pizarrón eran rayitas que no decían nada (lista del 28 dic, 64): ahora lleva la medida que el
        # Short dio con su número, junto a la cota de la capa que mide
        g = {"slug": "x", "deporte": "tenis", "scenes": [
            {"narration_es": "La capa mide apenas unos dos milímetros.", "visual": {"tipo": "numero", "valor": "2"},
             "dibujo": {"lugar": "tenis", "accion": "senalar", "cifra": {"valor": "2", "etiqueta": "MILÍMETROS", "etiqueta_en": "MILLIMETERS"}}},
            {"narration_es": "Debajo hay piedra caliza blanca, y más abajo, capas de piedra.", "visual": {"tipo": "icono", "objeto": "balon"},
             "dibujo": {"lugar": "taller", "objeto": "pelota_tenis"}},
            {"narration_es": "Usan cuarenta toneladas.", "visual": {"tipo": "numero", "valor": "40"},
             "dibujo": {"lugar": "tenis", "cifra": {"valor": "40", "etiqueta": "TONELADAS", "etiqueta_en": "TONS"}}}]}
        self.assertEqual([d.get("medida") for d in lab3d.elenco(g)], [None, "2 mm", None])
        self.assertEqual(lab3d.plan_3d(g["scenes"][1], 1, "tenis", "x", lab3d.elenco(g)[1]).get("medida"), "2 mm")
        sin = {**g, "scenes": g["scenes"][1:]}                       # sin una medida en el Short, el pizarrón no inventa una
        self.assertEqual([d.get("medida") for d in lab3d.elenco(sin)], [None, None])
        sets = (ROOT / "sports" / "sets_lab3d.py").read_text(encoding="utf-8")
        pizarron = sets.split("def _pizarron(")[1].split("\ndef ")[0]
        self.assertIn("d.text(", pizarron)
        self.assertNotIn("renglones de gis", pizarron)
        self.assertIn('plan.get("medida")', (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8").split("S.taller(")[1].split("\n")[0])

    def test_cada_accion_lleva_su_cara(self):
        # sonreía igual al pensar, al explicar y al concentrarse; la sorpresa y el festejo se parecían; las cejas casi no
        # cambiaban, los ojos iban abiertos del todo y las sonrisas eran iguales de los dos lados (lista del 28 dic: 28,
        # 29, 30, 31, 36 y 107)
        caras, = _constantes("actuacion_lab3d.py", "CARAS")
        for gesto in ("duda", "explica", "atento", "triste", "amable", "sonrisa", "feliz", "risa", "asombro"):
            self.assertIn(gesto, caras)
        for gesto in ("duda", "atento", "triste"):                   # sin sonrisa: no parten de una cara que sonríe
            self.assertEqual(caras[gesto][0], "", gesto)
        sube_i, sube_d, ceno_i, ceno_d = caras["duda"][1]
        self.assertGreater(sube_i - sube_d, 0.01)                    # una ceja arriba y la otra abajo
        self.assertLess(ceno_i * ceno_d, 0)
        self.assertGreaterEqual(len({c[1] for c in caras.values()}), 7)       # las cejas cambian de una cara a otra
        for gesto, (_, _, parpados, _, _) in caras.items():          # solo el asombro abre los ojos del todo
            (self.assertGreater if gesto == "asombro" else self.assertLess)(parpados[0], 0, gesto)
        self.assertGreater(caras["risa"][2][2], 0)                   # al reír sube el párpado de abajo; en el asombro, no
        self.assertEqual(caras["asombro"][2][2], 0)
        self.assertNotEqual(caras["amable"][3][1], caras["amable"][3][2])     # la sonrisa no es igual de los dos lados
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        for funcion, cara in (("pensar", "duda"), ("senalar", "explica"), ("se_va", "triste")):
            self.assertIn(f'p.cara_actor = "{cara}"', escena.split(f"def {funcion}(")[1].split("\ndef ")[0].replace(
                'p.dedos_actor, p.cara_actor = {"l": "relajada", "r": "relajada"}, "triste"', 'p.cara_actor = "triste"'), funcion)
        peloteo = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8").split("def peloteo(")[1].split("\ndef ")[0]
        self.assertIn('p.caras = [(1, "atento"), (int((tgana + 0.9) * fps), "triste" if quien else "risa")]', peloteo)
        vestir = escena.split("def vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn('cambios.insert(0, (1, getattr(p, "cara_actor", "sonrisa")))', vestir)      # la cara de arranque también
        actuacion = (ROOT / "sports" / "actuacion_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("reposo = _parpados_de(act, f + df)", actuacion.split("def parpadear(")[1].split("\ndef ")[0])

    def test_los_ojos_van_a_lo_que_mira(self):
        # sostenía el balón con la mirada en otra parte (lista del 28 dic: 34 y 150): lo mira al empezar y otra vez antes de
        # volver a ofrecerlo, y los ojos acompañan a la cabeza sin girar de más (a 20° el ojo de estos actores queda en blanco)
        import math
        fuente = (ROOT / "sports" / "actuacion_lab3d.py").read_text(encoding="utf-8")
        arbol = ast.parse(fuente)
        funciones = [n for n in arbol.body if isinstance(n, ast.FunctionDef) and n.name in ("_suave", "_ve_el_balon")]
        mundo: dict = {}
        exec(compile(ast.Module(funciones, []), "actuacion_lab3d", "exec"), mundo)
        ve = mundo["_ve_el_balon"]
        self.assertEqual(ve(0.0, 5.6), 1.0)
        self.assertEqual(ve(1.5, 5.6), 0.0)                          # a la cámara
        self.assertGreater(ve(3.0, 5.6), 0.9)                        # lo vuelve a ver antes de ofrecerlo otra vez (3.3 s)
        self.assertEqual(ve(4.0, 5.6), 0.0)
        self.assertEqual(ve(3.0, 3.5), 0.0)                          # en una escena corta no alcanza
        tope = next(n.value for n in arbol.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "OJOS")
        self.assertLessEqual(eval(compile(ast.Expression(tope), "OJOS", "eval"), {"math": math}), math.radians(10))
        self.assertIn("p.mirada = ", fuente.split("def sostener(")[1].split("\ndef ")[0])
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("p.mirada = ", escena.split("def senalar(")[1].split("\ndef ")[0])
        self.assertIn("A.ojos_a(act, p.mirada, cuadros)", escena.split("def vestir_actores(")[1].split("\ndef ")[0])

    def test_la_cabeza_se_mide_con_la_de_quien_actua(self):
        """Snow lleva la cabeza más arriba que Rain: con una sola medida, la de ella, un borde de la tribuna, un texto o la
        orilla del cuadro podían quedar en la frente de un futbolista sin que ninguna regla lo midiera."""
        cuerpo, alto = _constantes("escena_lab3d.py", "CUERPO", "ALTO_CABEZA")
        coronilla = {quien: cuerpo[quien]["barbilla"][2] + alto[quien] for quien in cuerpo}
        self.assertGreater(coronilla["snow"] - coronilla["rain"], 0.15)
        self.assertLess(abs(coronilla["rain"] - coronilla[None]), 0.03)        # la del muñeco sirve para ella
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(src.count("_sube_cabeza(p)"), 4)               # textos, cara tapada, cabeza cortada y cuerpo de frente
        self.assertIn("barbilla, coronilla = _cabeza(p)", src)                 # y las líneas del lugar

    def test_el_actor_no_sale_doble_ni_los_digitos_pegados(self):
        """247: el desenfoque de movimiento sacaba dos veces al actor que se deforma; 258: «1982» con los dígitos pegados."""
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        vestir = src[src.index("def vestir_actores"):]
        self.assertIn("sin_barrido_doble", vestir[:vestir.index("\ndef ", 10)])
        self.assertGreaterEqual(_constantes("escena_lab3d.py", "AIRE_CIFRAS")[0], 1.2)
        self.assertIn("modulo.texto3d = _texto_con_aire(modulo.texto3d)", src)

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



    def test_una_nube_o_el_publico_no_son_una_linea_detras_de_la_cabeza(self):
        # el control de toda la cola (28 dic) marcaba «una línea del fondo por la cabeza» en la playa (las nubes), ante el
        # público de quien cobra el penal y en la fábrica (cada hilada de ladrillo): una línea es lo que sigue derecho a
        # los dos lados de la cabeza; lo demás es dibujo del fondo
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        mundo: dict = {}
        for nombre in ("_bordes", "_es_linea"):
            nodo = next(n for n in ast.parse(fuente).body if isinstance(n, ast.FunctionDef) and n.name == nombre)
            exec(compile(ast.Module([nodo], []), "escena_lab3d", "exec"), mundo)
        bordes, es_linea = mundo["_bordes"], mundo["_es_linea"]
        (lugar, salto), = bordes([100.0] * 10 + [160.0] * 10, 3, 30.0)
        self.assertEqual(salto, 60.0)
        self.assertAlmostEqual(lugar, 9.5, delta=1.6)                               # el borde, a media subida
        self.assertEqual(bordes([None, None, 100.0, None, 104.0], 2, 30.0), [])    # sin dato vale lo anterior
        self.assertEqual(bordes([100.0 + 2 * k for k in range(30)], 3, 30.0), [])  # un degradado no es un borde
        self.assertEqual(len(bordes([100.0] * 8 + [160.0] * 8 + [100.0] * 8, 3, 30.0)), 2)      # una franja: sube y baja
        centro = (20.0, 60.0)
        recta = {-2: [(20.0, 50.0)], -1: [(20.5, 55.0)], 1: [(19.5, 52.0)], 2: [(20.0, 48.0)]}
        inclinada = {-2: [(14.0, 50.0)], -1: [(17.0, 55.0)], 1: [(23.0, 52.0)], 2: [(26.0, 48.0)]}
        nube = {-2: [], -1: [(20.0, 55.0)], 1: [(20.0, 52.0)], 2: []}                # acaba a los lados de la cabeza
        publico = {-2: [(3.0, 50.0)], -1: [(11.0, 55.0)], 1: [(36.0, 52.0)], 2: [(8.0, -48.0)]}
        al_reves = {n: [(k, -d) for k, d in v] for n, v in recta.items()}           # una franja que sube aquí y baja allá
        self.assertTrue(es_linea(centro, recta, 3.5))
        self.assertTrue(es_linea(centro, inclinada, 3.5))
        for no in (nube, publico, al_reves):
            self.assertFalse(es_linea(centro, no, 3.5))
        mide = fuente.split("def _salto_detras(")[1].split("\ndef ")[0]
        self.assertIn("_es_linea((k, d), lados", mide)
        self.assertIn("if not bordes:", mide)                                       # a los lados solo se mira si hay borde
        junta, *ladrillo = map(float, re.search(r"JUNTA, LADRILLO = ([0-9.]+), \(([0-9.]+), ([0-9.]+)\)",
                                                (ROOT / "sports" / "sets_lab3d.py").read_text(encoding="utf-8")).groups())
        umbral, = _constantes("escena_lab3d.py", "SALTO_FONDO")
        tono = 0.299 * 206 + 0.587 * 160 + 0.114 * 130                              # el ladrillo de la fábrica
        self.assertLess((max(ladrillo) - junta) * tono, umbral)                     # la junta ya no es una raya

    def test_la_camara_no_pierde_a_quien_habla_ni_lo_corta_a_media_toma(self):
        # ocho escenas de quien habla frente a la portería salían con la persona fuera del cuadro o diminuta a media toma,
        # y otras dos con los pies en la orilla solo a media bajada: la cámara medía las dos puntas y cinco momentos
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        toma = fuente.split("def _malas_en_la_toma(")[1].split("\ndef ")[0]
        self.assertIn("_se_pierde(pts or [], pos, mira, lente)", toma)
        self.assertIn("for k in (i / 24 for i in range(1, 24) if i % 6):", toma)   # el corte, a lo largo de toda la toma
        self.assertIn("_cortes_malos(pos, mira, lente) + _se_pierde(", toma.split("for k in (i / 24")[1])
        talla, fuera = _constantes("escena_lab3d.py", "TALLA", "FUERA")
        self.assertGreaterEqual(talla, 0.18)                                        # quien habla mide un quinto del alto o más
        self.assertIn("*FUERA.values()", fuente.split("def dirigir(")[1].split("\ndef ")[0])       # y no se perdona ni de paso
        self.assertEqual(set(fuera), {"sale", "chico"})

    def test_quien_habla_mucho_no_se_queda_quieto(self):
        # en las escenas de más de siete segundos, quien señala, piensa o espera de pie se quedaba dos segundos sin moverse
        # (ESCENA_QUIETA en seis escenas de la cola, 28 dic): sus acentos siguen hasta el final
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        senalar = fuente.split("def senalar(")[1].split("\ndef ")[0]
        acentos = [float(x) for x in re.search(r"for d in \(([0-9., ]+)\)", senalar).group(1).split(",")]
        self.assertGreaterEqual(max(acentos), 10.0)
        self.assertLess(max(b - a for a, b in zip(acentos, acentos[1:])), 1.6)
        pensar = fuente.split("def pensar(")[1].split("\ndef ")[0]
        self.assertIn("1.5 * j) / 0.2) ** 2) for j in range(6))", pensar)
        self.assertIn("for j in range(4)]", fuente.split("def de_pie(")[1].split("\ndef ")[0])
        # y al soltar el codo, la mano baja rodeando la cadera, no a través de ella (BRAZO_ATRAVIESA_CUERPO en una pregunta larga)
        self.assertIn("codo.lerp(suelta, k) + rodeo", pensar)

    def test_botar_la_pelota_se_ve_y_no_tapa_la_cara(self):
        # quien bota la pelota en la raqueta la llevaba al pecho: desde enfrente la raqueta era una raya y, desde abajo, la
        # pelota le subía a la boca en cada bote (control de la cola y un cuadro del 28 dic)
        tenis, escena = ((ROOT / "sports" / f"{n}_lab3d.py").read_text(encoding="utf-8") for n in ("tenis", "escena"))
        botar = tenis.split("def botar(")[1].split("\ndef ")[0]
        alto = float(re.search(r"alto = ([0-9.]+) \* s", botar).group(1))
        self.assertLessEqual(alto, 0.22)                                            # el bote llega al pecho
        self.assertIn("-0.005 * s + 0.03 * s * golpe", botar)                       # la raqueta, a la cintura
        self.assertIn("BOTES.setdefault(o.name, {})[f]", botar)
        nodo = next(n for n in ast.parse(escena).body if isinstance(n, ast.FunctionDef) and n.name == "_encima")
        import math
        mundo = {"math": math}
        exec(compile(ast.Module([nodo], []), "escena_lab3d", "exec"), mundo)
        encima = mundo["_encima"]
        self.assertTrue(encima(0.5, 0.3, 0.05, 0.5, 0.31, 0.02))                    # la pelota, en plena cara
        self.assertFalse(encima(0.5, 0.3, 0.05, 0.5, 0.3 + 0.05 + 0.018, 0.02))     # rozar la orilla no cuenta
        self.assertFalse(encima(0.5, 0.3, 0.05, 0.7, 0.3, 0.02))
        toma = escena.split("def _malas_en_la_toma(")[1].split("\ndef ")[0]
        self.assertIn("_pelota_en_la_cara(pos, mira, lente, sc.frame_current, 12, 12)", toma)
        self.assertIn('(nombre, "la raqueta", DE_CANTO)', toma)                     # la cámara busca desde dónde se le ven las cuerdas
        self.assertIn('"PELOTA_TAPA_LA_CARA"', escena.split("def _revisar_encuadre(")[1].split("\ndef ")[0])

    def test_la_primera_escena_abre_con_el_objeto_y_el_numero(self):
        # 234: el primer cuadro del Short es el que se ve detenido. Quien señala un objeto y la pregunta con su número
        # abrían sin él (PRIMER_CUADRO_VACIO en tres Shorts de la cola, 28 dic)
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("abrir_completo(fps)", fuente.split("def escena(")[1].split("\ndef ")[0])
        abre = fuente.split("def abrir_completo(")[1].split("\ndef ")[0]
        self.assertIn("if IDX[0] != 0:", abre)
        self.assertIn("k.co.x -= fin", abre)
        self.assertIn('o.get("texto") or o.get("a_cuadro")', abre)
        # y el tablero del marcador, que cuelga más abajo que su número, sube para no pegarse al pelo de quien lo señala
        self.assertIn('if plan.get("marcador"):', fuente.split("def _senala(")[1].split("\ndef ")[0])

    def test_la_alberca_tiene_tribuna_en_las_cabeceras(self):
        # control de toda la cola del 28 dic: la toma a lo largo de la alberca («discos», 133) veía el vacío donde se acaba
        # la tribuna, que corre de un solo lado, y arriba de ella (HUECO_EN_EL_CIELO)
        fuente = (ROOT / "sports" / "alberca_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("    _cabeceras()\n", fuente.split("def _alberca(")[1].split("\ndef ")[0])
        cabeceras = fuente.split("def _cabeceras(")[1].split("\ndef ")[0]
        self.assertIn("tira.copy()", cabeceras)                                   # la misma tribuna, con el mismo dibujo
        self.assertIn("for lado in (-1, 1):", cabeceras)                          # en las dos puntas
        self.assertIn("math.radians(90))", cabeceras)                             # de frente a quien mira a lo largo
        self.assertIn("lazo.uv = (0.5, 0.998)", cabeceras)                        # arriba, el color de su última fila
        self.assertIn("tira.parent", cabeceras)                                   # se mueve con el mundo: la esquina no se despega
        (arriba,) = _constantes("alberca_lab3d.py", "ALTO_ARRIBA")
        # desde 1.3 de alto y a 120 de la cabecera, la orilla de arriba del cuadro sube unos 14° sobre el horizonte: 31 de
        # alto. La tribuna mide 25.6
        self.assertGreaterEqual(25.6 + arriba, 2 * (1.3 + 120 * math.tan(math.radians(14))))

    def test_el_numero_de_quien_senala_un_objeto_deja_usar_la_toma_baja(self):
        # control de toda la cola del 28 dic (082, la Bota de Oro en el Bernabéu): de frente los anillos de la tribuna pasan
        # por la cabeza y desde arriba, el círculo central; la toma baja la deja contra el cielo, pero el número iba 0.6 más
        # atrás que la persona y en 4.75: visto desde abajo se le venía encima de la cabeza y la cámara no podía usarla
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        piso, cuerpo, altos = _constantes("escena_lab3d.py", "CIFRA_SOBRE_OBJETO", "CUERPO", "ALTO_CABEZA")
        senala = fuente.split("def _senala(")[1].split("\ndef ")[0]
        self.assertIn('P.Personaje("senala", (-0.55 if capas else -1.3 if nombre else -0.7, 0.0, 0), 2.3,', senala)
        # la coronilla del muñeco de 2.3 queda en 4.22 (1.836 tamaños); la de Snow, 0.19 tamaños más arriba (`_sube_cabeza`)
        extra = (cuerpo["snow"]["barbilla"][2] + altos["snow"]) - (cuerpo[None]["barbilla"][2] + altos[None])
        self.assertGreaterEqual(piso - (1.836 + extra) * 2.3, 0.75)
        self.assertIn("_cifra(plan, 0.0, CIFRA_SOBRE_OBJETO, fps, maximo=3.8, y=0.0)", senala)       # a la hondura de quien señala
        self.assertIn("if con_cifra and en_mesa:\n            arriba = _cifra(plan, 0.0, 4.75, fps, maximo=3.8)", senala)   # la mesa del taller no cambia

    def test_el_short_no_abre_con_una_raya_del_piso_en_la_orilla(self):
        # crítica de diseño del 28 dic sobre las hojas ya corregidas: en la pregunta del tenis la punta de la raya de fondo,
        # con su marca del centro, asomaba por una esquina de abajo el primer segundo. Tocaba dos columnas de siete, así que
        # ni la cámara ni el control la contaban (pedían más de la mitad), y era de paso
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        raya = fuente.split("\ndef _raya_en_la_orilla(")[1].split("\ndef _oculto(")[0]
        self.assertIn("pegada(x + lado * k * PASO_ORILLA)", raya)            # a la raya hallada se le sigue a los lados
        self.assertIn("2 * len(hay) > len(COLUMNAS_ORILLA)", raya)           # y la de medio cuadro sigue contando
        paso, tramo, al_abrir = _constantes("escena_lab3d.py", "PASO_ORILLA", "TRAMO_ORILLA", "TRAMO_AL_ABRIR")
        self.assertLessEqual(paso, 0.04)
        self.assertTrue(0.08 <= tramo <= 0.15)                               # la punta medía 0.28 del ancho
        self.assertLessEqual(al_abrir, tramo)                                # al abrir, la cámara exige más que el control
        # el control lo cuenta en el cuadro en que abre el Short aunque sea de paso, y la cámara no acepta esa toma
        encuadre = fuente.split("\ndef _revisar_encuadre(")[1].split("\ndef ")[0]
        self.assertIn('regla == "LINEA_EN_LA_ORILLA" and IDX[0] == 0 and fs[0][0] == cuadros[0]', encuadre)
        toma = fuente.split("\ndef _malas_en_la_toma(")[1].split("\ndef ")[0]
        self.assertIn("if k == 0.0 and IDX[0] == 0:", toma)
        self.assertIn("_raya_en_la_orilla(pos, mira, lente, TRAMO_AL_ABRIR)", toma)
        self.assertIn("*FUERA.values(), AL_ABRIR)", fuente.split("\ndef dirigir(")[1].split("\ndef ")[0])
        # y en la pregunta la raya de fondo queda más atrás de quien habla: a 3.4 la veía la única toma baja con la cabeza
        # limpia (la cámara va a unas 5.7 de quien habla y su orilla de abajo mira el piso a unas 3 de ella)
        tenis = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('MEDIA - (FONDO_PREGUNTA if plan.get("lugar") == "pregunta" else 3.4)', tenis)
        self.assertGreaterEqual(_constantes("tenis_lab3d.py", "FONDO_PREGUNTA")[0], 3.4 + 0.8)

    def test_en_el_marcador_manda_el_resultado(self):
        # crítica de diseño del 28 dic: al darle aire al «1 - 0» (lista, 129) había quedado de la mitad del alto de las
        # banderas. Ahora el guion va cerca de sus números y las banderas, que se reconocen más chicas, le dejan el centro
        import re
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('RESULTADO = re.compile(r"\\d+ - \\d+")', fuente)
        resultado = re.compile(r"\d+ - \d+")
        for txt, es in (("1 - 0", True), ("19 - 8", True), ("1982", False), ("40", False), ("2 mm", False), ("10", False)):
            self.assertEqual(bool(resultado.fullmatch(txt)), es, txt)
        self.assertLess(_constantes("escena_lab3d.py", "ESPACIO_RESULTADO")[0], 1.0)
        self.assertIn("ESPACIO_RESULTADO if RESULTADO.fullmatch(str(txt)) else 1.7", fuente.split("\ndef _con_espacio(")[1].split("\ndef ")[0])
        tablero = fuente.split("\ndef _tablero(")[1].split("\ndef ")[0]
        self.assertIn('banderas = bool(telas) and not any(t.name.startswith("equipo_") for t in telas)', tablero)
        self.assertIn("lejos, (w, h) = (1.53, (1.02, 0.68)) if banderas else (1.42, (1.2, 0.8))", tablero)
        self.assertIn("_a_lo_ancho(n, 2 * (lejos - w / 2 - 0.03 - AIRE_RESULTADO), 0.78, 0.5)", tablero)
        aire = _constantes("escena_lab3d.py", "AIRE_RESULTADO")[0]
        centro = {que: 2 * (lejos - w / 2 - 0.03 - aire) for que, lejos, w in (("banderas", 1.53, 1.02), ("nombres", 1.42, 1.2))}
        self.assertAlmostEqual(centro["nombres"], 1.26, places=2)            # el nombre de un club no se achica
        self.assertGreaterEqual(centro["banderas"], 1.3 * centro["nombres"])
        self.assertLessEqual(1.53 + 1.02 / 2 + 0.03, 4.3 / 2 - 0.05)         # la bandera, con su filo, cabe en el tablero
        self.assertGreaterEqual(aire, 0.15)                                  # y el uno ya no toca la bandera
        self.assertAlmostEqual(1.02 / 0.68, 1.2 / 0.8, places=2)             # la bandera conserva su proporción

    def test_el_publico_de_cada_sede_no_es_una_cuadricula_de_munecos_iguales(self):
        """169 a 173 y 179 de la lista del 28 dic: el público era el mismo muñeco en cuadrícula, con los cinco colores de la
        ficha repartidos al azar, del mismo tamaño en todas las filas, sin sombra entre fila y fila y tan vivo como quien
        habla. Cada sede con público pasa las reglas que lo miden sobre la gente que de verdad se pintó."""
        from sports import publico_lab3d, sedes_lab3d
        medidas = 0
        for clave in sedes_lab3d.sedes():
            gente = sedes_lab3d.publico(clave)
            if len(gente) < publico_lab3d.MIN_GENTE:
                continue
            medidas += 1
            self.assertEqual(publico_lab3d.revisar(gente), [], clave)
        self.assertGreaterEqual(medidas, 15)
        m = publico_lab3d.medir(sedes_lab3d.publico("molinon-1982"))
        self.assertGreaterEqual(m["siluetas"], 60)                 # complexión, peinado, prenda y postura
        self.assertGreaterEqual(m["tonos"], 20)                    # cada quien su tono de los colores de la sede
        self.assertLess(m["fondo"], 0.85)                          # la fila del fondo, más chica
        self.assertLess(m["luz_abajo"], 0.7)                       # y cada cuerpo se oscurece hacia la fila de adelante
        self.assertEqual(sedes_lab3d.publico("molinon-1982"), sedes_lab3d.publico("molinon-1982"))     # el mismo en cada escena

    def test_la_tribuna_sin_sede_lleva_el_mismo_publico(self):
        """La tribuna de cuando no hay sede pintaba su propia cuadrícula: ahora sienta y pinta a su gente con el mismo
        módulo, de día y de noche, y la mide con las mismas reglas."""
        from sports import publico_lab3d
        for noche in (False, True):
            gente = publico_lab3d.sin_sede(noche)
            self.assertGreater(len(gente), 600)
            self.assertEqual(publico_lab3d.revisar(gente), [], noche)
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        fondo = fuente.split("\ndef fondo_lab(")[1].split("\ndef ")[0]
        self.assertIn("U.sin_sede(noche, festejo, primera, filas * alto_fila)", fondo)
        self.assertIn("U.pintar(d, p)", fondo)
        self.assertNotIn("rnd.choice(ropa)", fondo)                 # ya no pinta su propio muñeco

    def test_en_el_festejo_el_publico_festeja(self):
        """100: en el festejo el público seguía sentado igual que en las demás escenas. Con `festejar` casi todos alzan los
        brazos o se ponen de pie; es la misma gente, en su mismo asiento y con su misma ropa. Fuera del festejo no se
        alborota: distraería de quien habla."""
        from sports import publico_lab3d, sedes_lab3d
        quieto, fiesta = sedes_lab3d.publico("roland-garros"), sedes_lab3d.publico("roland-garros", festejo=True)
        self.assertEqual(publico_lab3d.revisar(fiesta, True), [])
        self.assertIn("PUBLICO_SIN_FESTEJO", [r for r, _m in publico_lab3d.revisar(quieto, True)])
        self.assertIn("PUBLICO_ALBOROTADO", [r for r, _m in publico_lab3d.revisar(fiesta, False)])
        self.assertEqual([(p.x, p.ropa, p.peinado) for p in quieto], [(p.x, p.ropa, p.peinado) for p in fiesta])
        self.assertGreaterEqual(publico_lab3d.medir(fiesta)["festejan"], 0.6)
        self.assertEqual(publico_lab3d.revisar(publico_lab3d.sin_sede(True, festejo=True), True), [])
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        preparar = fuente.split("\ndef preparar(")[1].split("\ndef ")[0]
        self.assertIn('FESTEJO[0] = plan.get("accion") in ("festejar", "maroma")', preparar)
        self.assertIn('sedes_lab3d.telon(plan["sede"], plan.get("noche"), FESTEJO[0])', preparar)
        control = fuente.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn("for regla, medida in U.revisar(U.ULTIMO, FESTEJO[0]):", control)     # el control mide lo que se pintó

    def test_las_filas_del_publico_no_son_lineas_detras_de_una_cabeza(self):
        """La sombra entre fila y fila da fondo a la grada, pero no puede volverse una raya detrás de quien habla. Se mide
        como lo mide la cámara: sobre el dibujo suavizado (`suave`), con sus mismas funciones (`_bordes` y `_es_linea`), se
        pone una cabeza de tres tamaños por toda una grada llena de gente. El público anterior daba línea hasta en 5 de cada
        100 lugares (por eso el control marcaba al público detrás de quien cobra el penal); el de ahora, apagado, casi nunca."""
        from PIL import ImageFilter
        from sports import publico_lab3d, sedes_lab3d
        fuente = ast.parse((ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8"))
        ns = {}
        for n in fuente.body:
            if isinstance(n, ast.FunctionDef) and n.name in ("_bordes", "_es_linea"):
                exec(compile(ast.Module([n], []), "escena_lab3d", "exec"), ns)       # no tocan Blender
        salto, sigue, lados_en, cuantas = _constantes("escena_lab3d.py", "SALTO_FONDO", "SIGUE", "A_LOS_LADOS", "MUESTRAS_CABEZA")
        paso = max(1, cuantas // 12)

        def lineas(gris, y0, y1, cabeza, talla):
            alto, ancho = gris.shape

            def columna(x, a, b, ks):
                return [float(gris[int(min(alto - 1, max(0, a + (b - a) * k / (cuantas - 1)))), int(min(ancho - 1, max(0, x)))]) for k in ks]
            malas = lugares = 0
            for arriba in range(int(y0), int(y1 - cabeza), max(3, cabeza // 4)):
                for x in range(60, ancho - 60, 23):
                    lugares += 1
                    a, b = arriba + cabeza, arriba                                   # del cuello a la coronilla
                    bordes = ns["_bordes"](columna(x, a, b, range(cuantas)), paso, salto)
                    lados = {}
                    for veces in (-2, -1, 1, 2) if bordes else ():
                        lado = lados_en[abs(veces) - 1] * (1 if veces > 0 else -1) * talla
                        mas = int(abs(lado) / cabeza * (cuantas - 1)) + 1
                        lados[veces] = [(i - mas, d) for i, d in ns["_bordes"](columna(x + lado, a, b, range(-mas, cuantas + mas)), paso, sigue * salto)]
                    malas += any(ns["_es_linea"]((k, d), lados, paso / 2 + 1) for k, d in bordes)
            return malas, lugares
        total = [0, 0]
        for noche in (False, True):
            for tam in (13.0, 17.0, 21.0):
                t = sedes_lab3d.Telon(noche)
                t.banda(0.30, 0.56, 0.0, (168, 30, 40), 0.8, 0.8)
                t.gente(0.31, 0.55, 0.0, [(200, 32, 47), (245, 245, 240), (44, 79, 158), (242, 194, 48)], 5, tam)
                gris, _u0, _u1 = sedes_lab3d.suave(t.im.filter(ImageFilter.GaussianBlur(2.5)), True)
                for cabeza, talla in ((22, 40), (35, 62), (50, 90)):
                    malas, lugares = lineas(gris, t.y(0.335) / 4, t.y(0.525) / 4, cabeza, talla)
                    self.assertGreater(lugares, 100)
                    self.assertLessEqual(malas / lugares, 0.01, (noche, tam, cabeza))
                    total[0], total[1] = total[0] + malas, total[1] + lugares
        self.assertLessEqual(total[0] / total[1], 0.002)
        self.assertGreater(len(publico_lab3d.ULTIMO), 0)             # y lo pintado queda a la vista del control

    def test_el_cielo_de_dia_tiene_fondo(self):
        """167: el cielo era un degradado parejo con una sola franja de nubes del mismo tamaño. Ahora se aclara sobre todo
        cerca del horizonte (la bruma del aire) y las nubes van por capas: grandes las de arriba, chicas y tenues las del
        horizonte. La fila de arriba queda limpia: de ahí toma su color el cielo que sigue encima del telón."""
        from PIL import ImageStat
        from sports import sedes_lab3d
        im, nubes = sedes_lab3d.cielo(False)
        self.assertEqual(im.size, (4400, 2244))
        piso = sedes_lab3d.PISO

        def luz(y):                                   # la mediana de la fila: una nube no cuenta
            return ImageStat.Stat(im.crop((0, int(y), im.size[0], int(y) + 1)).convert("L")).median[0]
        arriba, medio, abajo = luz(0), luz(piso * 0.5), luz(piso - 1)
        self.assertGreater(abajo - medio, 1.8 * (medio - arriba))            # la bruma se junta en el horizonte
        self.assertGreaterEqual(abajo - arriba, 80)
        self.assertEqual(ImageStat.Stat(im.crop((0, 0, im.size[0], 8))).stddev, [0.0, 0.0, 0.0])
        self.assertGreaterEqual(len(nubes), 18)
        altas = [n for n in nubes if n[1] < piso * 0.4]
        bajas = [n for n in nubes if n[1] > piso * 0.6]
        self.assertGreaterEqual(len(altas), 3)
        self.assertGreaterEqual(len(bajas), 8)
        self.assertLess(sum(n[2] for n in bajas) / len(bajas), 0.55 * sum(n[2] for n in altas) / len(altas))     # más chicas
        self.assertLess(max(n[3] for n in bajas), min(n[3] for n in altas))                                      # y más tenues
        self.assertLessEqual(max(n[3] for n in nubes), 150)          # ninguna más marcada que las de antes: no son líneas
        self.assertEqual(sedes_lab3d.cielo(True)[1], [])             # de noche, sin nubes
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("im, _nubes = sedes_lab3d.cielo(noche)", fuente.split("\ndef fondo_lab(")[1].split("\ndef ")[0])
        self.assertIn("self.im, self.nubes = cielo(noche)", (ROOT / "sports" / "sedes_lab3d.py").read_text(encoding="utf-8"))


    def test_la_arcilla_y_el_pasto_llevan_grano_y_sus_rayas_se_gastan(self):
        """162 a 164 de la lista del 28 dic: «la tierra batida parece una superficie lisa pintada», «el césped posee poca
        textura y variación cromática» y «las líneas deportivas tienen una limpieza y uniformidad excesivas». El material
        del piso lleva grano, manchas y relieve, y sus rayas blancas se gastan; la duela, el cemento, el hielo y la alberca
        se quedan como están. Que el material de cada escena lo lleve de verdad lo mide `PISO_LISO` con Blender."""
        from PIL import Image, ImageDraw
        from sports import graficos, suelo_lab3d
        (colores,) = _constantes("tenis_lab3d.py", "COLORES")
        with tempfile.TemporaryDirectory() as tmp:
            def clase(nombre, im):
                im.save(Path(tmp) / f"{nombre}.png")
                return suelo_lab3d.clase(Path(tmp) / f"{nombre}.png")
            for dep, espera in (("futbol", "pasto"), ("americano", "pasto"), ("beisbol", "pasto"), ("golf", "pasto"),
                                ("atletismo", "arcilla"),                   # el tartán de la pista también es de grano
                                ("tenis", None), ("basquet", None), ("voleibol", None), ("hockey", None), ("ciclismo", None)):
                self.assertEqual(clase(dep, graficos._campo(dep, 610, 960, piso=True)), espera, dep)
            for superficie, espera in (("arcilla", "arcilla"), ("pasto", "pasto"), ("dura", None)):
                im = Image.new("RGB", (400, 400), colores[superficie][0])
                d = ImageDraw.Draw(im)
                for x in (60, 200, 340):
                    d.line((x, 0, x, 400), fill=(240, 240, 236), width=6)
                self.assertEqual(clase(superficie, im), espera, superficie)
            blanca = Image.new("RGB", (400, 400), (240, 240, 236))                  # casi toda de rayas: cuenta el suelo que queda
            ImageDraw.Draw(blanca).rectangle((0, 0, 400, 60), fill=colores["arcilla"][0])
            self.assertEqual(clase("rayas", blanca), "arcilla")
            self.assertIsNone(suelo_lab3d.clase(Path(tmp) / "no-hay.png"))          # sin dibujo, el piso se queda como está
        (metro,) = _constantes("futbol_lab3d.py", "METRO")
        self.assertEqual(set(suelo_lab3d.GRANO), {"arcilla", "pasto"})
        for que, g in suelo_lab3d.GRANO.items():
            self.assertGreaterEqual(g["fino"][0], 1 / (0.05 * metro), que)          # el grano mide menos de 5 cm
            self.assertLessEqual(g["manchas"][0], 1 / (0.5 * metro), que)           # y una mancha, más de medio metro
            self.assertTrue(0.08 <= g["fino"][1] + g["manchas"][1] <= 0.25, que)    # se nota sin volverse ruido
            self.assertTrue(0.2 <= g["relieve"] <= 0.6, que)
            self.assertTrue(0.3 <= g["gasta"] <= 0.55, que)                         # la raya se gasta, no se borra
        self.assertGreater(suelo_lab3d.GRANO["pasto"]["matiz"], 0)                  # el pasto, además, cambia de matiz
        self.assertLess(suelo_lab3d.CERCA, suelo_lab3d.LEJOS)                       # el grano fino, solo de cerca: de lejos titila
        piso = (ROOT / "sports" / "suelo_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('"CameraData").outputs["View Distance"]', piso)
        self.assertIn('blend_type="DARKEN"', piso)                                  # bajo la raya gastada, el suelo que tiene junto
        self.assertNotIn("getdata", piso)                                           # Pillow la retira en 2027
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        luz = fuente.split("\ndef iluminar(")[1].split("\ndef ")[0]
        self.assertIn('Z.vestir(m.node_tree) if m.name.startswith("cancha") else None', luz)
        self.assertIn('elif m.name.startswith("lab_cal"):', luz)
        self.assertIn("Z.cal(m)", luz)
        self.assertIn('anota("PISO_LISO", m.name)', fuente.split("\ndef revisar_escena(")[1].split("\ndef ")[0])

    def test_la_red_de_la_porteria_cuelga_y_la_porteria_pisa_el_pasto(self):
        """141, 228, L57 y 135 de la lista del 28 dic: las mallas eran una cuadrícula tiesa, la orilla de abajo de la red se
        perdía contra la barda y a la portería no se le veía sombra. La red cuelga de sus orillas con el cuadro
        reglamentario, lleva su marco al piso y la portería tiene su sombra tendida en el pasto. Con Blender lo miden
        `RED_DE_CUADRICULA`, `RED_SIN_BASE` y `PORTERIA_SIN_SOMBRA`."""
        metro, minimo, cuadro, cuelga, sombra_red, sombra_poste = _cuentas(
            "futbol_lab3d.py", "METRO", "CUELGA_MINIMO", "CUADRO_RED", "CUELGA", "SOMBRA_RED", "SOMBRA_POSTE")
        self.assertTrue(0.10 <= cuadro / metro <= 0.12)                             # el cuadro reglamentario: de 10 a 12 cm
        self.assertGreaterEqual(cuelga["red_techo"] * metro, 2 * minimo)            # el techo cuelga más de lo que pide la regla
        self.assertLessEqual(cuelga["red_fondo"], 0.05)                             # el balón del gol se detiene en ese plano
        self.assertTrue(0 < cuelga["red_fondo"] < cuelga["red_lado"] < cuelga["red_techo"])
        self.assertTrue(0.1 <= sombra_red < sombra_poste <= 0.45)                   # la red da menos sombra que un poste
        fuente = (ROOT / "sports" / "futbol_lab3d.py").read_text(encoding="utf-8")
        porteria = fuente.split("\ndef porteria(")[1].split("\ndef ")[0]
        self.assertEqual(porteria.count('S.tubo("base_red"'), 2)                    # por los dos lados y por detrás
        self.assertLess(porteria.index("_sombra_porteria(centro_x, y, con_red, r)"), porteria.index("if not con_red:"))   # también sin red
        self.assertIn('CUELGA[nombre.rstrip("01")] * METRO', porteria)
        sombra = fuente.split("\ndef _sombra(")[1].split("\ndef ")[0]
        self.assertIn("o.visible_shadow = False", sombra)                           # la hoja de la sombra no da sombra
        self.assertIn('o["sin_choque"] = 1', sombra)
        al_piso = fuente.split("\ndef _sombra_porteria(")[1].split("\ndef ")[0]
        self.assertIn('_sombra("sombra_porteria"', al_piso)
        self.assertIn("lab.DE_DIA[0]", al_piso)                                     # de día se tiende hacia donde va el sol
        control = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        revisa = control.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        for regla in ("RED_DE_CUADRICULA", "RED_SIN_BASE", "PORTERIA_SIN_SOMBRA"):
            self.assertIn(f'anota("{regla}"', revisa)
        self.assertIn('o.name.startswith("sombra")', control.split("\ndef _se_ve_a_traves(")[1].split("\ndef ")[0])   # no tapa a nadie

    def test_lo_que_faltaba_del_29_de_diciembre_ya_se_ve(self):
        """092, 112, 114 y 154: los duraznos, el perro del parque, quienes raspan el hielo y los otros estilos de nado."""
        def falta(deporte, **dibujo):
            return lab3d.faltantes(dibujo, deporte)
        self.assertEqual(falta("basquet", lugar="gimnasio", accion="senalar", objeto="canasta_duraznos"), [])
        self.assertNotIn("canasta_duraznos", lab3d.PARECIDOS)                       # salía la canasta de aro
        self.assertEqual(falta("golf", lugar="parque", accion="olfatear", persona=True, objeto="pelota_golf"), [])
        self.assertIn("campo persona", falta("futbol", lugar="estadio", persona=True))       # fuera del parque sigue pidiendo ficha
        self.assertEqual(falta("hockey", lugar="hielo", accion="trabajar"), [])
        self.assertNotEqual(falta("futbol", lugar="estadio", accion="trabajar"), [])
        for estilo in ("pecho", "espalda", "mariposa"):
            self.assertEqual(falta("natacion", lugar="alberca", estilo=estilo), [])
        self.assertIn("estilo perrito", falta("natacion", lugar="alberca", estilo="perrito"))

    def test_los_tres_estilos_van_cada_uno_en_su_carril(self):
        sc = {"narration_es": "En los otros tres estilos hay reglas.", "dibujo": {"lugar": "alberca", "cifra": {"valor": "3", "etiqueta": "ESTILOS"}}}
        self.assertEqual(lab3d.plan_3d(sc, 3, "natacion")["aparato"], "estilos")
        fuente = (ROOT / "sports" / "alberca_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('("mariposa", "espalda", "pecho") if ap == "estilos"', fuente)
        # quien va en medio nada adelante de los otros dos (que van de -2.9 a 0.3): a la par se rozaban los brazos
        self.assertGreater(min(_constantes("alberca_lab3d.py", "TERCERO")[0]), 0.3 + 1.2)

    def test_las_tomas_del_nado_no_se_repiten(self):
        # crítica del 29 dic: tres escenas del 154 eran la misma toma de lado, con la nadadora chica y un tercio de azulejo
        tomas = _constantes("alberca_lab3d.py", "TOMAS_DE_FRENTE")[0]
        self.assertEqual(len({t[0] for t in tomas}), 3)
        for a, b, _lente in tomas:
            for x, y, _z in (a, b):
                self.assertGreater(x, 1.5 * abs(y))                                # de frente, no de lado

    def test_la_palabra_no_tapa_la_frente_de_quien_sostiene_algo(self):
        # 092, 29 dic: «METROS» iba en 4.75 y la coronilla de Snow llega a 4.66; el control, con el muñeco, no lo veía
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        marco = fuente.split("def _marco_presenta(")[1].split("\ndef ")[0]
        self.assertIn("CIFRA_SOBRE_OBJETO if", marco)

    def test_el_gimnasio_de_1891_no_tiene_la_cancha_de_hoy(self):
        from PIL import Image
        from sports import sedes_lab3d
        with tempfile.TemporaryDirectory() as d:
            im = Image.open(sedes_lab3d.duela(Path(d) / "duela.png")).convert("L")
            self.assertLess(im.getextrema()[1], 170)                                # sin una sola raya blanca
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('sede.get("tipo") == "springfield"', fuente)

    # ---- crítica del 30 dic (162 y 163)

    def test_el_trece_de_cabeza_se_ve_en_la_espalda(self):
        g = {"deporte": "ciclismo", "scenes": [{"narration_es": "¿Por qué se ponen el trece de cabeza?", "dibujo": {"lugar": "carretera"}},
                                                {"narration_es": "Es una costumbre.", "dibujo": {"lugar": "carretera"}}]}
        self.assertEqual([(d.get("dorsal"), d.get("de_cabeza")) for d in lab3d.elenco(g)], [("13", True)] * 2)
        otro = {**g, "scenes": [{"narration_es": "El trece ganó la etapa.", "dibujo": {"lugar": "carretera"}}]}
        self.assertIsNone(lab3d.dorsal_de_cabeza(otro))
        self.assertIsNone(lab3d.dorsal_de_cabeza({**g, "deporte": "futbol"}))

    def test_la_copa_de_hockey_es_la_suya(self):
        self.assertIn("copa_hockey", lab3d.OBJETOS)
        self.assertNotIn("copa_hockey", lab3d.PARECIDOS)                            # salía la copa dorada de siempre

    def test_el_area_antigua_y_el_peloton_se_muestran(self):
        def falta(dep, **d):
            return lab3d.faltantes(d, dep)
        self.assertEqual(falta("futbol", lugar="estadio", accion="patear", porteria=True, area="sin_punto"), [])
        self.assertIn("área redonda", falta("futbol", lugar="estadio", accion="patear", porteria=True, area="redonda"))
        self.assertEqual(falta("ciclismo", lugar="carretera", peloton=True), [])
        self.assertIn("campo peloton", falta("futbol", lugar="estadio", peloton=True))
        self.assertEqual(len(_constantes("ciclismo_lab3d.py", "PELOTON")[0]), 5)
        self.assertGreaterEqual(len(_constantes("reparto_lab3d.py", "ORDEN")[0]), 5)     # nadie se repite en el pelotón

    def test_el_velodromo_es_de_madera_y_sus_bicis_no_llevan_frenos(self):
        # 1 ene, 148 y 116: salían en una carretera de campo, con palancas de freno y siempre la misma carrera
        for d in ({"velodromo": True}, {"velodromo": "aire_libre", "solo": True}, {"velodromo": True, "peloton": True}):
            self.assertEqual(lab3d.faltantes({"lugar": "carretera", **d}, "ciclismo"), [])
        self.assertIn("campo velodromo", lab3d.faltantes({"lugar": "pista", "velodromo": True}, "atletismo"))
        self.assertIn("campo velodromo", lab3d.faltantes({"lugar": "carretera", "accion": "senalar", "velodromo": True}, "ciclismo"))
        self.assertIn("campo solo", lab3d.faltantes({"lugar": "carretera", "solo": True, "peloton": True}, "ciclismo"))
        for voz, que in (("¿por qué las bicis de velódromo no tienen frenos?", "sin_frenos"), ("si la rueda gira, los pedales también.", "pedales"),
                         ("para bajar la velocidad, aguantan con las piernas el empuje de los pedales.", "piernas"), ("todos ruedan muy pegados.", None)):
            self.assertEqual(lab3d.velodromo(voz), que)
        plan = lab3d.plan_3d({"narration_es": "Si la rueda gira, los pedales también.", "dibujo": {"lugar": "carretera", "velodromo": True}}, 2, "ciclismo")
        self.assertEqual(plan["aparato"], "pedales")
        self.assertNotIn("aparato", lab3d.plan_3d({"narration_es": "Si la rueda gira, los pedales también.", "dibujo": {"lugar": "carretera"}}, 2, "ciclismo"))
        codigo = (ROOT / "sports" / "velodromo_lab3d.py").read_text(encoding="utf-8")
        self.assertNotIn('"freno"', codigo)
        self.assertIn("V.RELACION", (ROOT / "sports" / "ciclismo_lab3d.py").read_text(encoding="utf-8"))      # piñón fijo: el pedal va con la rueda

    def test_la_madera_del_velodromo_se_repite_sin_costura(self):
        # el módulo importa Blender: aquí solo se corre la función que pinta el piso
        import random
        arbol = ast.parse((ROOT / "sports" / "velodromo_lab3d.py").read_text(encoding="utf-8"))
        quiero = {"METRO", "ORILLA", "DENTRO", "madera"}
        nodos = [n for n in arbol.body if getattr(n, "name", "") in quiero
                 or isinstance(n, ast.Assign) and (getattr(n.targets[0], "id", "") in quiero or isinstance(n.targets[0], ast.Tuple) and n.targets[0].elts[0].id == "NEGRA")]
        m = {"random": random, "math": math}
        exec(compile(ast.Module(nodos, []), "velodromo", "exec"), m)
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            m["madera"](Path(t) / "piso.png")
            im = Image.open(Path(t) / "piso.png").convert("RGB")
        W, H = im.size
        a, b = m["DENTRO"]

        def tono(y):
            return im.getpixel((W // 2, int(H - (y - a) * H / (b - a))))
        r, g, az = tono(m["ROJA"])
        self.assertTrue(r > 2 * g and r > 2 * az)
        self.assertLess(max(tono(m["NEGRA"])), 70)
        self.assertGreater(tono(m["AZUL"])[2], 2 * tono(m["AZUL"])[0])
        madera = range(0, int(H * 0.5), 3)
        salto = sum(abs(im.getpixel((0, y))[0] - im.getpixel((W - 1, y))[0]) for y in madera) / len(madera)
        self.assertLess(salto, 12)                       # el mosaico se repite a lo largo: la orilla derecha sigue en la izquierda

    def test_en_el_hielo_se_juega_con_palo_disco_y_patines(self):
        # 163: los jugadores bateaban al aire con las manos vacías y los pies hundidos en el hielo
        hockey = (ROOT / "sports" / "hockey_lab3d.py").read_text(encoding="utf-8")
        jugada = hockey.split("\ndef patinar(")[1].split("\ndef ")[0]
        for cosa in ("_palo_de_jugador(", 'E.balon("hockey"', "equipar(", ".agarres"):
            self.assertIn(cosa, jugada)
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("H.patinar(", escena)
        self.assertIn("H.con_patines()", escena)

    def test_la_palabra_viaja_con_su_numero_y_no_lo_pisa(self):
        aire, arriba = _constantes("escena_lab3d.py", "AIRE_ARRIBA", "PISA_NUMERO")
        self.assertGreaterEqual(aire, 0.4)
        self.assertLessEqual(arriba, 0.2)
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertEqual(fuente.count('ETIQUETA["pos"]'), 4)                        # se lee solo en `_sitio_palabra`; las otras lo fijan
        self.assertIn("PALABRA_PISA_NUMERO", fuente)


def _constantes(archivo: str, *nombres: str) -> list:
    """Constantes de un módulo que importa Blender, sin importarlo (las pruebas corren sin bpy)."""
    arbol = ast.parse((ROOT / "sports" / archivo).read_text(encoding="utf-8"))
    d = {n.targets[0].id: n.value for n in arbol.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    return [ast.literal_eval(d[n]) for n in nombres]


def _cuentas(archivo: str, *nombres: str) -> list:
    """Como `_constantes`, para las que se escriben como una cuenta con otras (`0.04 * METRO`)."""
    arbol = ast.parse((ROOT / "sports" / archivo).read_text(encoding="utf-8"))
    d = {}
    for n in arbol.body:
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name):
            d[n.targets[0].id] = n.value
        elif isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Tuple) and isinstance(n.value, ast.Tuple):     # A, B = 1, 2
            d.update({t.id: v for t, v in zip(n.targets[0].elts, n.value.elts) if isinstance(t, ast.Name)})
    cuenta = {ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b, ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b}

    def vale(n):
        if isinstance(n, ast.Name):
            return vale(d[n.id])
        if isinstance(n, ast.BinOp):
            return cuenta[type(n.op)](vale(n.left), vale(n.right))
        return ast.literal_eval(n)
    return [vale(d[n]) for n in nombres]


if __name__ == "__main__":
    unittest.main()
