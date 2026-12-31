"""Pruebas de cómo se le escriben a la voz las siglas y las palabras en inglés (sports/pronunciacion.py)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sports import config, voz
from sports.pronunciacion import en_cola, hablado, listas


class Siglas(unittest.TestCase):
    def test_se_dicen_letra_por_letra(self):
        self.assertEqual(hablado("La MLB cambió la regla.", "es"), "La eme ele be cambió la regla.")
        self.assertEqual(hablado("¿Irías a ver la NFL?", "es"), "¿Irías a ver la ene efe ele?")
        self.assertEqual(hablado("In the NBA's first year", "en"), "In the enn bee eigh's first year")

    def test_una_sigla_nueva_tambien(self):
        self.assertEqual(hablado("la WNBA y la MLS", "es"), "la doble u ene be a y la eme ele ese")

    def test_las_que_se_leen_como_palabra_no_cambian(self):
        for t in ("La FIFA y la UEFA.", "La NASA estudió el balón.", "El VAR lo revisó.", "¡GOL!"):
            self.assertEqual(hablado(t, "es"), t)

    def test_iniciales_y_letras_sueltas(self):
        self.assertEqual(hablado("Bill Russell y K. C. Jones", "es"), "Bill Russell y ka ce Jones")
        self.assertEqual(hablado("Tomó la última letra: la K. Y ya.", "es"), "Tomó la última letra: la ka. Y ya.")
        self.assertEqual(hablado("It was in the U.S.", "en"), "It was in the you ess.")

    def test_no_toca_letras_dentro_de_una_palabra(self):
        for t in ("Joachim Löw y Mario Götze", "L'Auto", "Y a O'Neal le gustó."):
            self.assertEqual(hablado(t, "es"), t)


class Ingles(unittest.TestCase):
    def test_palabras_en_ingles(self):
        self.assertEqual(hablado("¿Por qué un foul cuenta como strike?", "es"), "¿Por qué un fául cuenta como estráik?")
        self.assertEqual(hablado("Los dos primeros fouls son strikes.", "es"), "Los dos primeros fáuls son estráiks.")
        self.assertIn("iú és oupen", hablado("Las canchas del US Open son azules.", "es").lower())

    def test_en_ingles_se_quedan_igual(self):
        t = "Why does a foul count as a strike?"
        self.assertEqual(hablado(t, "en"), t)

    def test_no_cambia_partes_de_otras_palabras(self):
        for t in ("La hitita", "homenaje", "Hubo un outsider."):
            self.assertEqual(hablado(t, "es"), t)


class EnLosGuiones(unittest.TestCase):
    def test_ninguna_sigla_en_cola_llega_sin_arreglar(self):
        leen = set(listas()["se_leen"])
        import re
        for nombre, lang, texto in en_cola():
            quedan = set(re.findall(r"(?<![\w'’])[A-Z]{2,}(?!\w)", hablado(texto, lang))) - leen
            self.assertFalse(quedan, f"{nombre}: {quedan}")

    def test_la_voz_recibe_el_texto_hablado_y_el_guion_no_cambia(self):
        g = {"scenes": [{"narration_es": "La MLB nació así.", "narration_en": "That is the MLB."}]}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(config, "TTS_PROVIDER", "chatterbox"), \
                mock.patch.object(voz.subprocess, "run"):
            voz.synthesize(g, Path(d))
            jobs = json.loads((Path(d) / "voces.json").read_text(encoding="utf-8"))
        self.assertEqual([j["text"] for j in jobs], ["La eme ele be nació así.", "That is the em el bee."])
        self.assertEqual(g["scenes"][0]["narration_es"], "La MLB nació así.")


if __name__ == "__main__":
    unittest.main()
