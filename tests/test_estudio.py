"""Imagen «estudio» de Stories: no cambia el diseño del elenco, nadie sale cortado y ningún flujo la enciende."""
import json
import unittest
from pathlib import Path

from enty import estudio
from enty.animate import BASE_HEIGHT, BG_H, BG_W, FLYERS, ancho, colocar, colocar_objetos
from enty.cast import DRAW, EXPRESSIONS, OJOS_CERRADOS

RAIZ = Path(__file__).resolve().parent.parent


class Estudio(unittest.TestCase):
    def test_apagado_en_los_flujos(self):
        for f in (RAIZ / ".github" / "workflows").glob("*.yml"):
            self.assertNotIn("ENTY_ESTUDIO", f.read_text(encoding="utf-8"), f.name)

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
                bases = estudio._bases(chars, [])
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


if __name__ == "__main__":
    unittest.main()
