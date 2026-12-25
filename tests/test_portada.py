"""Pruebas de las miniaturas de Stories (enty/portada.py): qué toca, cada cuánto y qué se anota. No tocan la red."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image

from enty import config
from enty import portada as P

AHORA = datetime(2026, 12, 25, 18, 0, tzinfo=timezone.utc)


def video(slug, minutos, **extra):
    return {"slug": slug, "youtube_id": slug, "publicar_en": (AHORA + timedelta(minutes=minutos)).strftime(P.ISO), **extra}


class Portada(unittest.TestCase):
    def test_orden(self):
        v = [video("viejo", -900), video("nuevo", -60), video("largo", -2000, largo=True), video("sale", 30),
             video("luego", 90), video("lista", -5, miniatura_puesta=True), video("borrado", -5, ya_no_existe=True),
             video("fallo", -10, miniatura_fallos=1)]
        self.assertEqual([h["slug"] for h in P.pendientes(v, AHORA)], ["sale", "largo", "nuevo", "viejo", "fallo"])

    def test_espera_entre_una_y_otra(self):
        hace = lambda m: (AHORA - timedelta(minutes=m)).strftime(P.ISO)  # noqa: E731
        self.assertEqual(P.espera([video("a", 0)], AHORA), 0)
        self.assertEqual(P.espera([video("a", 0, miniatura_en=hace(2))], AHORA), 600)
        self.assertEqual(P.espera([video("a", 0, miniatura_en=hace(20))], AHORA), 0)
        self.assertEqual(P.espera([video("a", 0, miniatura_en=hace(20), miniatura_429_en=hace(20))], AHORA), 2400)

    def test_anotar(self):
        h = video("a", 0, miniatura_fallos=2)
        P.anotar(h, P.PUESTA)
        self.assertTrue(h["miniatura_puesta"])
        self.assertNotIn("miniatura_fallos", h)
        for r, campo in ((P.LIMITE, "miniatura_429_en"), (P.BORRADO, "ya_no_existe"), (P.SIN_PERMISO, "miniatura_fallos")):
            h = video("a", 0)
            P.anotar(h, r)
            self.assertIn(campo, h)
            self.assertNotIn("miniatura_puesta", h)

    def test_dibuja_la_portada(self):
        with tempfile.TemporaryDirectory() as d:
            story = json.loads(next(iter(sorted((config.ROOT / "cuentos").glob("*.json")))).read_text(encoding="utf-8"))
            with Image.open(P.portada_short(story, Path(d) / "x.jpg")) as im:
                self.assertEqual(im.size, (P.W, P.H))

    def test_titulo_sin_emoji(self):
        self.assertEqual(P.titulo({"title_es": "¡No cabemos en la casita de Tito! 🐌"}), "¡NO CABEMOS EN LA CASITA DE TITO!")


if __name__ == "__main__":
    unittest.main()
