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
FLUJO = RAIZ / ".github/workflows/stories-3d.yml"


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


class Tarde(unittest.TestCase):
    """Lo que se renderiza la tarde anterior y cuándo deja de servir."""

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        for c, v in (("PREP", Path(self.t.name) / "prep"), ("NUEVOS", Path(self.t.name) / "nuevos")):
            m = mock.patch.object(trozos, c, v)
            m.start()
            self.addCleanup(m.stop)
        m = mock.patch.object(trozos, "cuenta", lambda f: int(f.read_text()))      # sin ffmpeg: el «video» dice cuántos cuadros trae
        m.start()
        self.addCleanup(m.stop)

    def _cuento(self, slug, n="001", voz="hola"):
        f = Path(self.t.name) / f"{n}-{slug}.json"
        f.write_text(json.dumps({"slug": slug, "title_es": "", "title_en": "", "description_es": "", "description_en": "", "scenes": [{"narration_es": voz}]}))
        return f

    def _hecho(self, f, pedazos=2):
        st = json.loads(f.read_text())
        d = trozos.carpeta(st["slug"])
        (d / "trozos").mkdir(parents=True)
        for v in ("a.wav", "b.wav"):
            (d / v).write_bytes(b"0" * 2000)
        (d / "plan.json").write_text(json.dumps({"slug": st["slug"], "cuento": str(f), "huella": trozos.huella(st), "durs": [2.0], "cuadros": [60], "voces": {"es": ["a.wav"], "en": ["b.wav"]}}))
        for (i, a, b) in [(0, 1, 45), (0, 46, 60)][:pedazos]:
            trozos.ruta(st["slug"], i, a).write_text(str(b - a + 1))

    def _elegir(self, *cuentos):
        with mock.patch.object(config, "ROOT", Path(self.t.name)):
            return trozos.elegir(list(cuentos))

    def test_los_de_manana_son_los_primeros_de_la_cola(self):
        from enty import pendientes
        self.assertEqual(pendientes.de_manana(), pendientes.en_cola()[:7])

    def test_lo_que_sigue_igual_no_se_repite(self):
        c = self._cuento("x")
        self._hecho(c)
        self.assertEqual(self._elegir(c), {"faltan": [], "partes": [], "de": 0})
        self.assertEqual(trozos.listo("x", [2.0]), "")

    def test_solo_se_repite_el_pedazo_que_falto(self):
        c = self._cuento("x")
        self._hecho(c, pedazos=1)
        self.assertEqual(self._elegir(c)["partes"], [0])
        trozos.ruta("x", 0, 1).unlink()                       # las máquinas no bajan lo ya hecho, pero saben que existe
        self.assertEqual(trozos.por_hacer(), [("x", 0, 46, 60)])

    def test_un_cuento_corregido_despues_se_vuelve_a_hacer_y_nunca_sale_con_la_voz_vieja(self):
        c = self._cuento("x")
        self._hecho(c)
        c = self._cuento("x", voz="adiós")
        self.assertIsNone(trozos.voces_listas(json.loads(c.read_text())))
        self.assertEqual(self._elegir(c)["faltan"], [{"cuento": c.name, "slug": "x"}])
        self.assertFalse(trozos.carpeta("x").exists())

    def test_lo_que_ya_no_toca_se_quita(self):
        a, b = self._cuento("x"), self._cuento("y", "002")
        self._hecho(a)
        self._hecho(b)
        self._elegir(b)
        self.assertEqual([d.name for d in trozos.PREP.iterdir()], ["y"])

    def test_el_cuento_con_una_falla_sale_en_2d(self):
        c = self._cuento("x")
        self._hecho(c, pedazos=1)
        (trozos.carpeta("x") / "apartado.txt").write_text("CARA_TAPADA")
        self.assertEqual(trozos.por_hacer(), [])
        self.assertIn("CARA_TAPADA", trozos.listo("x", [2.0]))

    def test_las_partes_reparten_todo_una_vez_y_en_orden(self):
        for n in (1, 7, 200):
            for de in (1, 3, 40):
                self.assertEqual([u for k in range(de) for u in trozos.parte(list(range(n)), k, de)], list(range(n)))


class Flujo(unittest.TestCase):
    def test_renderizar_no_publica_ni_toca_cuentas(self):
        txt = FLUJO.read_text(encoding="utf-8")
        self.assertIn("--no-publish", txt)
        self.assertNotIn("secrets.", txt)
        self.assertIn(f"name: {trozos.ARTEFACTO}", txt)

    def test_la_produccion_sigue_aunque_no_haya_3d(self):
        txt = (RAIZ / ".github/workflows/short-diario.yml").read_text(encoding="utf-8")
        paso = txt.split("Traer los cuentos en 3D")[1].split("- name:")[0]
        self.assertIn("continue-on-error: true", paso)
        self.assertNotIn("ENTY_3D_OBLIGADO", txt)


if __name__ == "__main__":
    unittest.main()
