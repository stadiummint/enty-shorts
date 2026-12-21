"""Pruebas del laboratorio 3D (sports/lab3d.py): que nunca entre a producción y que el medidor diga la verdad.

  python -m unittest tests.test_lab3d -v
"""
import os
import re
import unittest
from pathlib import Path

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
        self.assertIn("etiqueta de la cifra",
                      lab3d.faltantes({"lugar": "pista", "accion": "senalar", "cifra": {"valor": "15", "etiqueta": "KM"}},
                                      "atletismo"))

    def test_el_lugar_manda_sobre_el_deporte_del_guion(self):
        self.assertEqual(lab3d.deporte_de({"lugar": "alberca"}, "general"), "natacion")
        self.assertEqual(lab3d.deporte_de({"lugar": "estadio"}, "americano"), "americano")
        self.assertEqual(lab3d.deporte_de({"lugar": "gimnasio"}, "voleibol"), "voleibol")
        self.assertEqual(lab3d.deporte_de({"lugar": "pregunta"}, "tenis"), "tenis")


if __name__ == "__main__":
    unittest.main()
