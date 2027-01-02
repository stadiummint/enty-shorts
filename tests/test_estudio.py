"""Imagen «estudio» de Stories: no cambia el diseño del elenco, nadie sale cortado, y si falla el video sale con la de antes."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from enty import animate, estudio
from enty.animate import BASE_HEIGHT, BG_H, BG_W, FLYERS, ancho, colocar, colocar_objetos
from enty.cast import DRAW, EXPRESSIONS, OJOS_CERRADOS
from enty.scene import PLACES

RAIZ = Path(__file__).resolve().parent.parent


class Estudio(unittest.TestCase):
    def test_encendida_solo_en_los_shorts(self):
        """SM la aprobó para los Shorts (24 dic); los largos siguen con su imagen."""
        con = {f.name for f in (RAIZ / ".github" / "workflows").glob("*.yml") if "ENTY_ESTUDIO" in f.read_text(encoding="utf-8")}
        self.assertEqual(con - {"stories-3d.yml"}, {"short-diario.yml"})   # el 3D usa la misma puesta en escena

    def test_todos_los_lugares_tienen_fondo(self):
        self.assertEqual(set(estudio.LUGARES), set(PLACES))

    def test_si_falla_sale_la_imagen_de_antes(self):
        intentos = []

        def animar(story, durs, out, mouths, con_estudio):
            intentos.append(con_estudio)
            if con_estudio:
                raise RuntimeError("prueba")
            return out

        with mock.patch.object(animate, "_animar", animar), mock.patch.object(animate.config, "ESTUDIO", True):
            self.assertEqual(animate.render_scenes({}, [], Path("x.mp4")), Path("x.mp4"))
        self.assertEqual(intentos, [True, False])

    def test_anima_de_verdad(self):
        """Un cuento cortito de punta a punta: la prueba de humo encontró un error que solo salía al repartir los cuadros."""
        escena = {"escenario": {"lugar": "playa", "hora": "dia"}, "personajes": [{"nombre": "lumi", "x": 0.5}]}
        with tempfile.TemporaryDirectory() as d:
            out = animate._animar({"scenes": [escena, escena]}, [0.2, 0.2], Path(d) / "v.mp4", None, True)
            self.assertGreater(out.stat().st_size, 5000)

    def test_mismo_dibujo_del_elenco(self):
        """En reposo cada trazo de cast.py sigue igual y en el mismo orden: solo se agrupa para poder moverlo."""
        import re
        limpia = lambda s: sorted(re.findall(r"<(?:path|ellipse|circle)[^>]*>", s))  # noqa: E731
        for nombre in DRAW:
            for expr in EXPRESSIONS:
                original = DRAW[nombre](expr, expr in OJOS_CERRADOS)
                self.assertEqual(limpia(original), limpia(estudio.dibujo(nombre, expr, {})), f"{nombre} {expr}")

    def test_nadie_cortado_en_la_cola(self):
        """En todos los cuentos, el encuadre deja a cada personaje dentro del cuadro al empezar y al terminar."""
        for f in sorted((RAIZ / "cuentos").glob("*.json")):
            for n, sc in enumerate(json.loads(f.read_text(encoding="utf-8"))["scenes"]):
                if "escenario" not in sc:
                    continue
                chars = colocar([c for c in sc["personajes"] if c["nombre"] in BASE_HEIGHT])
                props = colocar_objetos(sc.get("objetos", []), chars)
                bases = estudio._aire_libre(chars, [])
                vuelan = [(c, b) for c, b in zip(chars, bases) if c["nombre"] in FLYERS]
                for i, (a, ya) in enumerate(vuelan):
                    for b, yb in vuelan[i + 1:]:
                        self.assertLessEqual(estudio._encimados(a, ya, b, yb), 70, f"{f.name} escena {n + 1}: {a['nombre']} y {b['nombre']}")
                plan = estudio._plan(sc, chars, props, bases, n)
                for t in (0, 1):
                    cx, cy, z = estudio._camara(plan, t, 1)
                    for c, base in zip(chars, bases):
                        x, m, h = float(c["x"]) * BG_W, ancho(c["nombre"], c) / 2, estudio._alto(c)
                        a, b = estudio.VISIBLE[c["nombre"]]
                        donde = f"{f.name} escena {n + 1} {c['nombre']}"
                        self.assertGreaterEqual(x - m, cx - BG_W / z / 2 - 1, donde)
                        self.assertLessEqual(x + m, cx + BG_W / z / 2 + 1, donde)
                        self.assertGreaterEqual(base - h * (1 - a), cy - BG_H / z / 2, donde)
                        self.assertLessEqual(base - h * (1 - b), cy + BG_H / z / 2, donde)

    def test_ninguna_nube_pasa_detras_de_la_marca(self):
        """26 dic: en tomas cercanas la nube blanca borraba «ENTY»."""
        from enty.estudio import Capa, nubes_libres
        from PIL import Image
        nube = lambda x, y: Capa(Image.new("RGBA", (200, 90), "white"), x, y, 1.0, 0.6)  # noqa: E731
        plan = ((1.0, 1.0), estudio.BG_W / 2, (estudio.GROUND_Y - 600, estudio.GROUND_Y + 50))
        k, ox, oy = estudio._proyecta(estudio._camara(plan, 0, 4), 0.6)
        encima, lejos = nube((100 - ox) / k, (250 - oy) / k), nube((700 - ox) / k, (250 - oy) / k)
        self.assertEqual(nubes_libres([encima, lejos], plan, 0, 4.0), [lejos])

    def test_ninguna_nube_detras_de_nubi(self):
        """29 dic: una nube blanca detrás de Nubi se confundía con su cuerpo."""
        from enty.estudio import Capa, nubes_libres
        from PIL import Image
        plan = ((1.0, 1.0), estudio.BG_W / 2, (estudio.GROUND_Y - 600, estudio.GROUND_Y + 50))
        k, ox, oy = estudio._proyecta(estudio._camara(plan, 0, 4), 0.6)
        k1, ox1, oy1 = estudio._proyecta(estudio._camara(plan, 0, 4))
        nube = Capa(Image.new("RGBA", (200, 90), "white"), (700 - ox) / k, (900 - oy) / k, 1.0, 0.6)
        nubi = ((650 - ox1) / k1, (850 - oy1) / k1, (950 - ox1) / k1, (1100 - oy1) / k1)
        self.assertEqual(nubes_libres([nube], plan, 0, 4.0), [nube])
        self.assertEqual(nubes_libres([nube], plan, 0, 4.0, nubi), [])

    def test_lo_que_flota_no_queda_detras_de_nadie(self):
        """29 dic: el corazón del final salía escondido detrás de Lumi."""
        for x in (.2, .5, .8):
            sc = {"personajes": [{"nombre": "enty", "x": .3}, {"nombre": "lumi", "x": .7, "accion": "volar"}],
                  "objetos": [{"nombre": "corazon", "x": x, "lugar": "aire"}]}
            flota = estudio.en_el_aire(sc)
            self.assertEqual(len(flota), 1)
            self.assertLessEqual(flota[0]["_tapa"], .35, x)

    def test_kiki_camina_por_el_suelo(self):
        """29 dic: en «Kiki camina como Tito», Kiki movía las patas en el aire."""
        pisa, vuela = (estudio._bases([{"nombre": "kiki", "x": .5, "accion": a}], [])[0] for a in ("caminar", "volar"))
        self.assertGreaterEqual(pisa, estudio.GROUND_Y)
        self.assertLess(vuela, pisa - 100)
        self.assertFalse(estudio.camina({"nombre": "nubi", "accion": "caminar"}))

    def test_la_nieve_no_es_una_estrella(self):
        """29 dic, «El clima»: los copos salían como estrellas blancas; en la cola, también los dientes."""
        from enty import calidad, largo
        for voz, item in (("¡Cae la nieve! Cuenta los copitos.", "copo"), ("Los dientes se cepillan.", "diente")):
            for s, mal in (("estrella:blanco", True), (item, False)):
                ep = {"slug": "x", "partes": [{"texto": voz, "visual": {"tipo": "contar", "item": s, "n": 3}}]}
                with mock.patch.object(largo, "load", return_value=ep):
                    self.assertEqual(bool(calidad.revisar_largo(Path("x.json"))), mal, (voz, s))

    def test_la_palabra_lleva_su_dibujo(self):
        """31 dic, «El abecedario completo»: «Isla» sin dibujo y «Jugo» con una naranja."""
        from enty import calidad, dibujos, largo
        casos = [({"tipo": "grande", "sub": "Isla"}, "I de isla.", True), ({"tipo": "grande", "sub": "Isla", "item": "isla"}, "I de isla.", False),
                 ({"tipo": "items", "items": ["naranja"], "etiquetas": ["Jugo"]}, "Jota de jugo.", True),
                 ({"tipo": "grande", "sub": "Jugo", "item": "naranja"}, "Su dibujo es una naranja para hacer jugo.", False),
                 ({"tipo": "grande", "sub": "Naranja", "item": "globo:naranja"}, "El color naranja.", False),
                 ({"tipo": "grande", "sub": "León", "item": "leon"}, "Le de león.", False)]
        for vis, voz, mal in casos:
            with mock.patch.object(largo, "load", return_value={"slug": "x", "partes": [{"texto": voz, "visual": vis}]}):
                self.assertEqual(bool(calidad.revisar_largo(Path("x.json"))), mal, vis)
        for n in dibujos.THINGS:
            self.assertGreater(dibujos.imagen(n, 60).getbbox()[2], 20, n)

    def test_la_cara_de_la_ranita(self):
        """31 dic, «La ranita espera a su mamá»: «suspiró» con una sonrisa enorme."""
        from enty import calidad
        for voz, cara in (("La ranita suspiró.", "rana_seria"), ("¡Uy! La ranita se asustó.", "rana_asustada"), ("La ranita saltó.", "rana")):
            for n in ("rana", "rana_seria", "rana_asustada"):
                mal = [e for e in calidad.revisar_voz({"narration_es": voz, "objetos": [{"nombre": n, "x": .7}]}) if "RANA" in e or "rana" in e]
                self.assertEqual(bool(mal), cara != "rana" and n != cara, (voz, n))

    def test_las_hojitas_se_pueden_contar(self):
        """31 dic: las dos hojas de lirio del estanque se sumaban a las hojitas del cuento."""
        args = ("estanque", "dia", 7, False, (), "", .2)
        self.assertNotEqual(estudio._capas(*args)["suelo"].img.tobytes(), estudio._capas(*args, False)["suelo"].img.tobytes())
        with mock.patch.object(estudio, "_capas", wraps=estudio._capas) as capas:
            for objeto, lirios in (("hoja", False), ("pelota", True)):
                estudio.scene_frame({"escenario": {"lugar": "estanque"}, "personajes": [{"nombre": "lumi", "x": .3}],
                                     "objetos": [{"nombre": objeto, "x": .7, "lugar": "suelo"}]}, 1.0, 3.0, 0)
                self.assertEqual(capas.call_args.args[7], lirios, objeto)

    def test_tito_se_mete_en_su_casita(self):
        """29 dic: «Tito escondió la cabecita» con la cabeza de fuera."""
        from enty import calidad
        sc = {"narration_es": "Tito escondió la cabecita.", "lugar": "bosque", "personajes": [{"nombre": "tito", "x": .5}]}
        regla = lambda s: [e for e in calidad.revisar_escena(s) if "casita" in e]  # noqa: E731
        self.assertTrue(regla(sc))
        self.assertFalse(regla({**sc, "personajes": [{"nombre": "tito", "x": .5, "escondido": True}]}))
        self.assertNotEqual(estudio._tito_escondido(True), estudio._tito_escondido(False))


if __name__ == "__main__":
    unittest.main()
