"""Pruebas de las miniaturas de Stories (enty/portada.py): qué toca, cada cuánto y qué se anota. No tocan la red."""
import json
import tempfile
import io
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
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
             video("fallo", -10, miniatura_fallos=1, miniatura_429_en=(AHORA - timedelta(hours=2)).strftime(P.ISO))]
        self.assertEqual([h["slug"] for h in P.pendientes(v, AHORA)], ["sale"])   # hubo 429 hace menos de un día
        for h in v:
            h.pop("miniatura_429_en", None)
        with mock.patch.object(P, "cupo_atrasadas", return_value=9):
            self.assertEqual([h["slug"] for h in P.pendientes(v, AHORA)], ["sale", "largo", "nuevo", "viejo", "fallo"])

    def test_cupo_de_atrasadas(self):
        hace = lambda h: (AHORA - timedelta(hours=h)).strftime(P.ISO)  # noqa: E731
        cupo = lambda *v: P.cupo_atrasadas(list(v), AHORA)  # noqa: E731
        self.assertEqual(cupo(video("a", 0, miniatura_429_en=hace(23))), 0)
        self.assertEqual(cupo(video("a", 0, miniatura_429_en=hace(30))), 1)
        self.assertEqual(cupo(video("a", 0, miniatura_429_en=hace(24 * 11))), 3)
        atrasada = video("b", -3000, miniatura_puesta=True, miniatura_en=hace(2))
        a_tiempo = video("c", -60, miniatura_puesta=True, miniatura_en=hace(2))
        self.assertEqual(cupo(video("a", 0, miniatura_429_en=hace(30)), atrasada, a_tiempo), 0)
        self.assertEqual(cupo(video("a", 0, miniatura_429_en=hace(30)), a_tiempo), 1)   # las de estreno no cuentan

    def test_una_conexion_cortada_se_repite(self):
        yt = mock.MagicMock()
        yt.return_value.thumbnails.return_value.set.return_value.execute.side_effect = [BrokenPipeError(), {}]
        with mock.patch.object(P, "_youtube", yt), mock.patch.dict("sys.modules", {
                "googleapiclient": mock.MagicMock(), "googleapiclient.http": mock.MagicMock()}), \
                redirect_stdout(io.StringIO()):
            self.assertEqual(P.poner("x", Path("x.jpg")), P.PUESTA)
        self.assertEqual(yt.call_count, 2)     # cliente nuevo: la conexión vieja ya no sirve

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
