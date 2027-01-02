"""Pruebas del 3D de Stories que no necesitan Blender (lo demás lo mide `python -m enty.tresd.calidad`).

  python -m unittest tests.test_stories_3d -v
"""
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from enty import config, estudio, render
from enty.animate import FLYERS, LUGARES_OBJETO
from enty.cast import DRAW
from enty.dibujos import COLORES
from enty.tresd import plano, trozos

RAIZ = Path(__file__).resolve().parent.parent
FLUJO = RAIZ / ".github/workflows/stories-prueba-3d.yml"


def _escena(**k):
    return {"escenario": {"lugar": "jardin", "hora": "dia"}, "protagonista": "enty", "objetos": [],
            "personajes": [{"nombre": "enty", "x": .3, "accion": "saludar"}, {"nombre": "lumi", "x": .75, "accion": "volar"}], **k}


class Planos(unittest.TestCase):
    def test_la_camara_3d_encuadra_lo_mismo_que_el_2d(self):
        p = plano.escena(_escena(), 3.0, 0)
        for f in (0, 45, 89):
            cx, cz, zoom = p["camara"][f]
            x, y = plano.en_cuadro(p, f, cx, 0, cz)
            self.assertAlmostEqual(x, 540, delta=.5)
            self.assertAlmostEqual(y, 960, delta=.5)
            x, _ = plano.en_cuadro(p, f, cx + 5.94 / zoom, 0, cz)
            self.assertAlmostEqual(x, 1080, delta=.5)

    def test_nadie_toca_la_orilla(self):
        for xs in ((.05, .95), (.2, .8), (.5, .55)):
            p = plano.escena(_escena(personajes=[{"nombre": "enty", "x": xs[0], "accion": "bailar"}, {"nombre": "kiki", "x": xs[1], "accion": "volar"}]), 3.0, 0)
            for g in p["personajes"]:
                for f in range(0, p["total"], 9):
                    a, b, _, _ = plano._bulto(g, f)
                    y = g["cuadros"][f]["y"]
                    self.assertGreater(plano.en_cuadro(p, f, a, y, 2)[0], 0)
                    self.assertLess(plano.en_cuadro(p, f, b, y, 2)[0], 1080)

    def test_quien_vuela_junto_a_otro_pasa_por_delante(self):
        p = plano.escena(_escena(personajes=[{"nombre": "enty", "x": .34, "accion": "quieto"}, {"nombre": "lumi", "x": .64, "accion": "caminar", "mirar": "izquierda"}]), 5.0, 0)
        lumi = next(g for g in p["personajes"] if g["nombre"] == "lumi")
        self.assertTrue(lumi["delante"])
        self.assertLess(lumi["cuadros"][0]["y"], 0)

    def test_todo_lo_que_un_cuento_puede_pedir_existe_en_3d(self):
        txt = (RAIZ / "enty/tresd/objetos.py").read_text(encoding="utf-8")
        hay = set(re.findall(r'"([a-z_]+)"', " ".join(re.findall(r"@objeto\((.*?)\)", txt))))
        usados = {o["nombre"] for c in (RAIZ / "cuentos").glob("*.json") for s in json.loads(c.read_text(encoding="utf-8"))["scenes"]
                  for o in s.get("objetos", []) if not o["nombre"].startswith("sombra_")}
        self.assertEqual(usados - hay, set(), "objetos de los cuentos sin modelo 3D")
        gente = (RAIZ / "enty/tresd/personajes.py").read_text(encoding="utf-8")
        for n in DRAW:
            self.assertIn(f"class {n.capitalize()}(Personaje)", gente)
        self.assertTrue(set(FLYERS) <= set(plano.BULTO))
        self.assertTrue(COLORES and LUGARES_OBJETO and estudio.LUGARES)


class Pedazos(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        m = mock.patch.object(trozos, "PREP", Path(self.t.name))
        m.start()
        self.addCleanup(m.stop)

    def _plan(self, cuadros):
        d = trozos.carpeta("x")
        (d / "trozos").mkdir(parents=True)
        (d / "plan.json").write_text(json.dumps({"slug": "x", "durs": [c / 30 for c in cuadros], "cuadros": cuadros, "voces": {"es": ["a.wav"], "en": ["b.wav"]}}))

    def test_los_pedazos_cubren_cada_cuadro_una_vez(self):
        plan = {"cuadros": [1, 45, 46, 200]}
        for i, n in enumerate(plan["cuadros"]):
            c = [f for j, a, b in trozos.unidades(plan) if j == i for f in range(a, b + 1)]
            self.assertEqual(c, list(range(1, n + 1)))

    def test_si_falta_un_pedazo_sale_en_2d(self):
        self._plan([60])
        self.assertIn("faltan 2 pedazos", trozos.listo("x", [2.0]))
        self.assertIn("voces", trozos.listo("x", [2.5]))
        with mock.patch.object(config, "TRESD_OBLIGADO", False):
            self.assertFalse(render._en_3d("x", [2.0], Path(self.t.name) / "m.mp4", .35))
            self.assertFalse(render._en_3d("otro", [2.0], Path(self.t.name) / "m.mp4", .35))

    def test_voces_incompletas_se_vuelven_a_grabar(self):
        self._plan([60])
        self.assertIsNone(trozos.voces_listas({"slug": "x", "scenes": [1]}))
        self.assertIsNone(trozos.voces_listas({"slug": "otro", "scenes": [1]}))


class Cola(unittest.TestCase):
    def test_los_de_hoy_son_los_primeros_de_la_cola(self):
        from enty import pendientes
        cola = pendientes.en_cola()
        with mock.patch.object(pendientes.limites, "en_pausa", return_value=False), mock.patch.object(pendientes, "cupo", return_value=3):
            self.assertEqual(pendientes.de_hoy(), cola[:3])
        with mock.patch.object(pendientes.limites, "en_pausa", return_value=True):
            self.assertEqual(pendientes.de_hoy(), [])


class Flujo(unittest.TestCase):
    def test_la_prueba_no_publica_ni_toca_cuentas(self):
        txt = FLUJO.read_text(encoding="utf-8")
        self.assertIn("--no-publish", txt)
        self.assertNotIn("secrets.", txt)


if __name__ == "__main__":
    unittest.main()
