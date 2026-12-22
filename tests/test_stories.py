"""Pruebas de la composición de los Shorts de Enty Stories (errores vistos en la revisión del 21 dic).

  python -m unittest tests.test_stories -v
"""
import importlib.util
import unittest

from enty import animate, calidad, dibujos

CAIRO = importlib.util.find_spec("cairosvg") is not None


def tapa(a, b) -> float:
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0]))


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


if __name__ == "__main__":
    unittest.main()
