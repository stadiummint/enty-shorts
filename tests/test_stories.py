"""Pruebas de la composición de los Shorts de Enty Stories (errores vistos en la revisión del 21 dic).

  python -m unittest tests.test_stories -v
"""
import importlib.util
import unittest

from enty import animate, calidad, dibujos, scene

CAIRO = importlib.util.find_spec("cairosvg") is not None


def tapa(a, b) -> float:
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0]))


class Movimiento(unittest.TestCase):
    """1 ene: la hoja que «subió, subió y subió» no subía y la estrella que respira no cambiaba de tamaño."""

    def test_lo_que_se_mueve_se_mueve(self):
        casos = (("La hoja subió, subió y subió.", "hoja", "sube"), ("La estrella crece: adentro.", "estrella", "respira"),
                 ("¡Una estrella cruzó el cielo!", "estrella", "cruza"), ("La hojita se fue despacito.", "hoja", "se_va"),
                 ("¡Boing! La ranita se la devolvió.", "pelota", "salta"), ("La ranita dio su salto más alto.", "rana", "salta"))
        for voz, objeto, mueve in casos:
            def mal(**extra):
                sc = {"narration_es": voz, "escenario": {"lugar": "jardin"}, "objetos": [{"nombre": objeto, **extra}]}
                return any("SE_QUEDA_QUIETO" in e for e in calidad.revisar_voz(sc))
            self.assertTrue(mal(), voz)
            self.assertFalse(mal(mueve=mueve), voz)
            self.assertIn(mueve, animate.MUEVES)

    @unittest.skipUnless(CAIRO, "sin cairosvg")
    def test_al_final_queda_en_su_lugar(self):
        from enty import estudio
        for modo in ("sube", "cruza"):
            x, y, k = estudio._mueve({"mueve": modo, "x": .6}, 4.9, 5.0)
            self.assertLess(abs(x) + abs(y), 20, modo)
            self.assertNotEqual(estudio._mueve({"mueve": modo, "x": .6}, .2, 5.0), (x, y, k))
        self.assertEqual(estudio._mueve({"x": .5}, 1.0, 5.0), (0.0, 0.0, 1.0))

    def test_mitades_y_casita(self):
        def voz(texto, **sc):
            return " ".join(calidad.revisar_voz({"narration_es": texto, "escenario": {"lugar": "nieve"}, **sc}))
        self.assertIn("media_manzana", voz("Mitad para ti, mitad para mí.", objetos=[{"nombre": "manzana"}]))
        self.assertEqual(voz("Mitad para ti, mitad para mí.", objetos=[{"nombre": "media_manzana"}]), "")
        dijo = "Cinco minutitos más —dijo desde su casita."
        self.assertIn("escondido", voz(dijo, personajes=[{"nombre": "tito"}]))
        self.assertEqual(voz(dijo, personajes=[{"nombre": "tito", "escondido": True}]), "")

    def test_el_cuerpo_no_es_una_estrella(self):
        for texto, bueno in (("¡Manos!", "mano"), ("¡Pies y panza!", "pie"), ("¡Boca!", "boca"), ("¡Ojos!", "ojo"), ("¡Sopa!", "sopa"), ("¡Tomate!", "tomate")):
            self.assertTrue(calidad._palabra_sin_dibujo({"tipo": "titulo", "texto": texto, "items": ["estrella:rojo"]}, ""), texto)
            self.assertFalse(calidad._palabra_sin_dibujo({"tipo": "titulo", "texto": texto, "items": [bueno]}, ""), texto)
            self.assertTrue(dibujos.valido(bueno), bueno)
        self.assertFalse(calidad._palabra_sin_dibujo({"tipo": "titulo", "texto": "¡Mano de estrella!", "items": ["estrella"]}, ""))


class Composicion(unittest.TestCase):
    def test_lluvia_sin_sol_salvo_que_el_guion_lo_pida(self):
        self.assertTrue(animate.sin_sol({"clima": "lluvia"}))
        self.assertFalse(animate.sin_sol({"clima": "lluvia", "sol": True}))
        self.assertFalse(animate.sin_sol({"clima": "despejado"}))

    def test_el_objeto_se_corre_al_hueco_libre(self):
        enty = animate.colocar([{"nombre": "enty", "x": 0.3}])
        farol = animate.colocar_objetos([{"nombre": "farol", "x": 0.3}], enty)[0]
        izq, der = animate.franja_suelo(enty[0])
        self.assertEqual(tapa(animate.caja_objeto(farol), (izq, 0, der, 0)), 0)

    def test_dos_objetos_en_el_mismo_lugar_se_separan(self):
        a, b = animate.colocar_objetos([{"nombre": "manzana", "x": 0.5}, {"nombre": "piedra", "x": 0.5}], [])
        self.assertEqual(tapa(animate.caja_objeto(a), animate.caja_objeto(b)), 0)

    def test_el_objeto_del_aire_no_se_mueve(self):
        o = animate.colocar_objetos([{"nombre": "estrella", "x": 0.3, "lugar": "aire"}], [{"nombre": "enty", "x": 0.3}])[0]
        self.assertEqual(o["x"], 0.3)

    def test_marca_objetos_que_se_esconden(self):
        sc = {"escenario": {}, "personajes": [{"nombre": "enty", "x": 0.28}, {"nombre": "tito", "x": 0.72}],
              "objetos": [{"nombre": "hongo", "x": 0.5, "tamano": "grande"}] * 6}
        self.assertTrue(any("OBJETO_TAPADO" in e for e in calidad.revisar_escena(sc)))

    def test_solo_valen_los_colores_que_se_pintan(self):
        self.assertTrue(dibujos.valido("manzana:verde"))
        self.assertTrue(dibujos.valido("manzana"))
        self.assertFalse(dibujos.valido("farol:verde"))

    @unittest.skipUnless(CAIRO, "sin cairosvg")
    def test_la_manzana_verde_no_sale_roja(self):
        from enty.scene import prop_svg_inline
        self.assertNotEqual(prop_svg_inline("manzana", 0, 0, 1, color="verde"), prop_svg_inline("manzana", 0, 0, 1))

    def test_todo_dibujo_que_acepta_color_cambia_de_color(self):
        """22 dic: «la roja es la grande» y las dos pelotas salían azules."""
        for n in dibujos.TODOS:
            if dibujos.valido(f"{n}:morado"):
                self.assertNotEqual(dibujos.svg(f"{n}:morado"), dibujos.svg(f"{n}:verde"), n)


class Largos(unittest.TestCase):
    """Errores vistos en «El día y la noche» (24 dic)."""

    def test_lo_que_flota_no_tapa_a_nadie(self):
        from enty import largo
        vis = {"tipo": "escena", "personajes": [{"nombre": "lumi", "x": 0.5, "accion": "volar"}, {"nombre": "nubi", "x": 0.7}],
               "objetos": [{"item": "sol", "x": 0.5, "lugar": "aire"}, {"item": "luna", "x": 0.7, "lugar": "aire"}]}
        self.assertEqual(largo.encimados(vis), [])
        self.assertTrue(largo.trae_astro(vis))

    def test_sin_dos_soles(self):
        from enty.scene import background_svg
        for hora, astro in (("dia", '#FFD23F" stroke'), ("noche", '#FFF3C4" stroke')):
            self.assertIn(astro, background_svg("jardin", hora, 7))
            self.assertNotIn(astro, background_svg("jardin", hora, 7, cielo="sin_astro"))

    def test_la_respuesta_conserva_el_color(self):
        from enty import largo
        ep = {"partes": [{"visual": {"tipo": "pregunta", "items": ["luna", "pelota:rojo"]}},
                         {"visual": {"tipo": "grande", "texto": "Día", "item": "pelota"}}]}
        self.assertEqual(largo.heredar_color(ep)["partes"][1]["visual"]["item"], "pelota:rojo")

    @unittest.skipUnless(CAIRO, "sin cairosvg")
    def test_la_pizarra_no_empieza_vacia_y_el_10_cabe(self):
        from enty import largo
        for vis in ({"tipo": "grande", "texto": "A", "item": "abeja", "sub": "Abeja"}, {"tipo": "contar", "item": "manzana", "n": 10}):
            els = largo.plan(vis, None, 8, 6)
            self.assertLessEqual(min(e["t0"] for e in els), 0)
            for e in els:
                if "img" in e:
                    self.assertGreaterEqual(e["x"] - e["img"].width / 2, largo.CARD[0] + 20)


class VozYDibujo(unittest.TestCase):
    def test_la_voz_y_el_dibujo_dicen_lo_mismo(self):
        sc = {"narration_es": "¡Y aparece un arcoíris enorme sobre Tito!", "escenario": {"hora": "dia"},
              "personajes": [{"nombre": "tito"}]}
        self.assertTrue(calidad.revisar_voz(sc))
        sc["escenario"]["cielo"] = "arcoiris"
        self.assertEqual(calidad.revisar_voz(sc), [])

    def test_quien_duerme_cierra_los_ojos(self):
        sc = {"narration_es": "Todos se quedan dormiditos.", "personajes": [{"nombre": "enty", "expresion": "feliz"}]}
        self.assertTrue(calidad.revisar_voz(sc))
        sc["personajes"][0]["expresion"] = "dormido"
        self.assertEqual(calidad.revisar_voz(sc), [])

    def test_no_marca_lo_que_no_se_ve(self):
        self.assertEqual(calidad.revisar_voz({"narration_es": "¿Ya tienes sueño? Enty encontró una tortuga dormida.",
                                              "personajes": [{"nombre": "enty"}]}), [])

    def test_lo_que_va_en_la_cabeza_no_ocupa_suelo(self):
        o = [{"nombre": "catarina", "x": 0.5, "lugar": "cabeza"}]
        chars = [{"nombre": "enty", "x": 0.5}]
        self.assertEqual(animate.colocar_objetos(o, chars), o)
        self.assertEqual(len(animate.ocupado_suelo(o, chars)), 1)

    def test_el_libro_que_la_voz_cierra_sale_cerrado(self):
        """23 dic: «cierra el cuento» con el libro abierto."""
        sc = {"narration_es": "Enty cerró el libro.", "personajes": [], "objetos": [{"nombre": "libro"}]}
        self.assertTrue(any("LIBRO_ABIERTO" in e for e in calidad.revisar_voz(sc)))
        sc["objetos"] = [{"nombre": "libro_cerrado"}]
        self.assertFalse(any("LIBRO_ABIERTO" in e for e in calidad.revisar_voz(sc)))

    def test_la_tarjeta_dibuja_tantos_como_dice_el_numero(self):
        """23 dic: «doce» enseñaba un solo pez y «quince mariposas» una."""
        from enty import largo
        self.assertEqual(largo.cuantos({"texto": "A", "item": "abeja"}), 1)
        for n in (1, 2, 12, 15, 20):
            vis = {"tipo": "grande", "texto": str(n), "item": "pez:naranja", "sub": "Peces"}
            self.assertEqual(sum("spec" in e for e in largo.plan(vis, None, 5.0, 4.0)), n)


    def test_cangrejo_flor_y_sombras_se_dibujan(self):
        """25 dic: la concha caminaba sola sin cangrejo, la flor «sin color» era rosa y las sombras no salían."""
        for voz, objeto, lugar in (("¡Una concha que camina sola por la arena!", "cangrejo", "playa"),
                                   ("Su flor favorita se puso tristona.", "flor_marchita", "bosque"),
                                   ("Kiki vio una sombra gigante en la pared de la cueva.", "sombra_kiki", "cueva"),
                                   ("¡Una mitad para cada quien!", "media_fresa", "jardin"),
                                   ("Una cometa sin cola.", "cometa_sin_cola", "colina")):
            sc = {"narration_es": voz, "personajes": [], "escenario": {"lugar": lugar}}
            self.assertTrue(any("VOZ_SIN_DIBUJO" in e for e in calidad.revisar_voz(sc)), voz)
            sc["objetos"] = [{"nombre": objeto}]
            self.assertEqual(calidad.revisar_voz(sc), [])
            self.assertIsNotNone(scene.prop(objeto).getbbox())
        sc = {"narration_es": "El cangrejito se escondió.", "personajes": [], "objetos": [{"nombre": "concha"}]}
        self.assertEqual(calidad.revisar_voz(sc), [])

    def test_en_los_largos_nadie_sale_cortado_ni_encimado(self):
        """25 dic, «Las emociones»: Enty en 0.12 salía cortado y encima de Tito en 0.32."""
        from enty import largo
        gente = [{"nombre": n, "x": x} for n, x in (("enty", .12), ("tito", .32), ("kiki", .51), ("nubi", .69), ("lumi", .88))]
        self.assertEqual(largo.gente_mal({"personajes": gente}), [])
        puestos = [c["x"] for c in largo.colocar_gente({"personajes": gente})]
        self.assertEqual(puestos, sorted(puestos))
        self.assertEqual(largo.gente_mal({"personajes": [{"nombre": "tito", "x": .95}, {"nombre": "enty", "x": .9}]}), [])
        bien = [{"nombre": "enty", "x": .3}, {"nombre": "tito", "x": .7}]
        self.assertEqual(largo.colocar_gente({"personajes": bien}), bien)

    def test_lo_que_se_hunde_se_muerde_o_sigue_cerrado_se_ve_asi(self):
        """26 dic: la piedra «se hundió» en el pasto, la manzana mordida entera y la flor «a punto de despertar» abierta."""
        sc = {"narration_es": "¡Plop! La piedra se hundió.", "personajes": [], "escenario": {"lugar": "estanque"},
              "objetos": [{"nombre": "piedra", "lugar": "suelo"}]}
        self.assertTrue(any("NO_SE_HUNDE" in e for e in calidad.revisar_voz(sc)))
        sc["objetos"][0]["lugar"] = "fondo"
        self.assertEqual(calidad.revisar_voz(sc), [])
        for voz, objeto in (("Tito mordió una manzana roja.", "manzana_mordida"), ("Una florecita está a punto de despertar.", "flor_cerrada")):
            sc = {"narration_es": voz, "personajes": [], "escenario": {}, "objetos": []}
            self.assertTrue(any("VOZ_SIN_DIBUJO" in e for e in calidad.revisar_voz(sc)), voz)
            sc["objetos"] = [{"nombre": objeto}]
            self.assertEqual(calidad.revisar_voz(sc), [])
            self.assertIsNotNone(scene.prop(objeto).getbbox())
        sc = {"narration_es": "Contó con los ojos bien cerrados.", "personajes": [{"nombre": "kiki", "expresion": "sorpresa"}]}
        self.assertTrue(any("OJOS_ABIERTOS" in e for e in calidad.revisar_voz(sc)))

    def test_un_objeto_sin_hueco_va_al_frente_entre_los_dos(self):
        """26 dic: el libro, la flor y el farol tapaban la concha de Tito."""
        from enty import animate
        gente = animate.colocar([{"nombre": "enty", "x": .2}, {"nombre": "tito", "x": .8}])
        o = animate.colocar_objetos([{"nombre": "libro", "x": .6, "tamano": "grande"}], gente)[0]
        (_, fin_enty), (inicio_tito, _) = (animate.franja_suelo(c) for c in gente)
        self.assertAlmostEqual(o["x"] * animate.BG_W, (fin_enty + inicio_tito) / 2, delta=1)
        self.assertEqual(animate.caja_objeto(o)[3], animate.PISO_OBJETO + animate.FRENTE)

    def test_nada_tapa_una_cara_ni_flota_antes_de_tiempo(self):
        """27 dic: la flor abierta tapaba la mejilla de Tito y la manzana salía sobre el agua antes de probarla."""
        gente = animate.colocar([{"nombre": "enty", "x": .3}, {"nombre": "tito", "x": .75, "mirar": "izquierda"}])
        for nombre in ("flor", "libro", "manzana", "pelota"):
            for lugar in ("pradera", "estanque"):
                o = animate.colocar_objetos([{"nombre": nombre, "x": .55}], gente, lugar)[0]
                self.assertLessEqual(animate.tapa_cara(o, gente), calidad.TAPA_CARA, (nombre, lugar))
                if lugar == "estanque":
                    self.assertEqual(animate.caja_objeto(o)[3], animate.PISO_OBJETO)
        encima = {"nombre": "manzana", "x": gente[1]["x"] - 0.12, "tamano": "grande"}
        self.assertGreater(animate.tapa_cara(encima, gente), calidad.TAPA_CARA)       # la medida sí ve una cara tapada

    def test_la_hojita_caida_se_ve(self):
        enty = {"nombre": "enty", "x": .5, "expresion": "triste"}
        sc = {"narration_es": "Su hojita estaba caída.", "escenario": {"lugar": "jardin"}, "personajes": [enty]}
        self.assertTrue(any("hojita" in e for e in calidad.revisar_voz(sc)))
        self.assertFalse(any("hojita" in e for e in calidad.revisar_voz({**sc, "personajes": [{**enty, "hojita": "caida"}]})))
        self.assertTrue(any("hojita" in e for e in calidad.revisar_voz({**sc, "narration_es": "De pronto… fiuuu. Su hojita se cayó y ya no pudo saltar."})))
        self.assertFalse(any("hojita" in e for e in calidad.revisar_voz({**sc, "narration_es": "Una hojita del árbol se cayó al agua."})))

    def test_los_dibujos_del_titulo_llenan_el_cartel(self):
        """27 dic, «Los colores del arcoíris»: dibujos chiquitos en un cartel casi vacío."""
        from enty import largo
        for n, minimo in ((1, 300), (3, 280), (5, 150)):
            els = largo.plan({"tipo": "titulo", "texto": "Rojo", "items": ["corazon"] * n}, None, 5, 4)
            self.assertGreaterEqual(min(e["size"] for e in els if "spec" in e), minimo)
            self.assertLess(max(e["y"] + e["size"] / 2 for e in els if "spec" in e), largo.CARD[3])


    def test_quien_duerme_no_aletea(self):
        """28 dic, «Kiki no puede dormir»: dormida seguía aleteando a toda velocidad."""
        from unittest import mock
        from enty import estudio
        if not CAIRO:
            self.skipTest("sin cairosvg")
        real = estudio.dibujo
        def mayor(expresion):
            alas = []
            with mock.patch.object(estudio, "dibujo", side_effect=lambda n, e, p: alas.append(abs(p["ala"])) or real(n, e, p)):
                for t in (0.24, 0.44, 0.6, 0.77):
                    estudio.scene_frame({"lugar": "bosque", "hora": "noche", "personajes": [
                        {"nombre": "kiki", "x": .5, "expresion": expresion, "accion": "quieto"}], "objetos": []}, t, 3, 1)
            return max(alas)
        self.assertLessEqual(mayor("dormido"), 2)
        self.assertGreater(mayor("feliz"), 4)

    def test_los_lunares_caben_en_el_hongo(self):
        """28 dic, «El gigante de lunares»: solo se veían dos, cortados."""
        self.assertGreaterEqual(len(scene.LUNARES_HONGO), 5)
        for dx, dy, r in scene.LUNARES_HONGO:
            u = (dx + 80) / 160                       # el borde del sombrero, una curva de Bézier
            borde = -60 * (1 - u) ** 2 - 170 * 2 * u * (1 - u) - 60 * u ** 2
            self.assertGreater(dy - r, borde)
            self.assertLess(dy + r, -60)

    def test_el_cero_no_lleva_dibujo(self):
        """28 dic, «Más y menos»: el cero salía junto a un corazón, o sea, uno."""
        from enty import largo
        for ruta in sorted(largo.LARGOS.glob("*.json")):
            self.assertFalse([e for e in largo.errores(largo.load(ruta)) if "cero" in e], ruta.name)


class Volumen(unittest.TestCase):
    def test_un_pico_se_corrige_y_nada_detiene_el_video(self):
        """28 dic: un largo de Sports salió con un pico de +3.2 dBTP al comprimir el audio."""
        import shutil
        import tempfile
        from pathlib import Path
        from enty import render
        self.assertIsNone(render.cuida_pico(Path("/no/existe.mp4"), Path("/no/existe.wav"), 1))
        if not shutil.which("ffmpeg"):
            self.skipTest("sin ffmpeg")
        with tempfile.TemporaryDirectory() as d:
            v, m = Path(d) / "v.mp4", Path(d) / "m.wav"
            render._run(["-f", "lavfi", "-i", "sine=f=900:d=2,volume=18dB", "-c:a", "pcm_f32le", str(m)])
            render._run(["-f", "lavfi", "-i", "color=c=red:s=64x64:d=2", "-i", str(m), "-c:v", "libx264", "-c:a", "aac", str(v)])
            self.assertGreater(render.pico(v), render.PICO_MAX)
            self.assertLessEqual(render.cuida_pico(v, m, 2), render.PICO_MAX)
            self.assertLessEqual(render.pico(v), render.PICO_MAX)
            # la compilación trae el audio ya mezclado en el propio video (30 dic: -0.9 dBTP)
            c = Path(d) / "c.mp4"
            render._run(["-f", "lavfi", "-i", "color=c=red:s=64x64:d=2", "-i", str(m), "-c:v", "libx264", "-c:a", "aac", str(c)])
            self.assertLessEqual(render.cuida_pico(c, c, 2), render.PICO_MAX)
            self.assertLessEqual(render.pico(c), render.PICO_MAX)


if __name__ == "__main__":
    unittest.main()
