"""Los Shorts de Sports en 3D (SM, 1 ene): qué va en 3D y qué sale en 2D ilustrado de respaldo.

  python -m unittest tests.test_shorts3d -v
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

from sports import config, graficos, lab3d, portada, tresd

ESCENA = {"narration_es": "El hockey tiene tres tiempos.", "dibujo": {"lugar": "objeto", "objeto": "cronometro"}}


def _guion(slug: str, **dibujo) -> dict:
    return {"slug": slug, "deporte": "hockey", "scenes": [{**ESCENA, "dibujo": {**ESCENA["dibujo"], **dibujo}}]}


class EnCarpeta(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        p = mock.patch.object(config, "OUT", self.out)
        p.start()
        self.addCleanup(p.stop)


class Reparto(EnCarpeta):
    def _elegidos(self, guiones: dict, activo: bool) -> list:
        for ruta, g in guiones.items():
            d = self.out / "prep" / g["slug"]
            d.mkdir(parents=True, exist_ok=True)
            (d / "plan.json").write_text(json.dumps({"guion": ruta, "durs": [2.0], "voces": {}}), encoding="utf-8")
        with mock.patch.object(lab3d, "ACTIVO", activo), mock.patch.object(tresd, "load", lambda r: guiones[str(Path(r).relative_to(config.ROOT))]):
            return [g["slug"] for g, _ in tresd.elegidos()]

    def test_solo_van_los_de_la_tanda_en_el_orden_de_la_cola(self):
        # la preparación graba la voz de uno de más por si alguno falla: no se le gastan 11 horas de máquina
        guiones = {f"guiones-sports/{n}-x.json": _guion(s) for n, s in ((110, "zeta"), (111, "eco"), (112, "alfa"), (113, "beta"), (114, "casa"))}
        self.assertEqual(self._elegidos(guiones, True), ["zeta", "eco", "alfa", "beta"])
        self.assertEqual(len(self._elegidos(guiones, False)), 5)

    def test_lo_que_el_3d_no_sabe_mostrar_va_en_2d(self):
        guiones = {"guiones-sports/110-x.json": _guion("bueno"), "guiones-sports/111-x.json": _guion("raro", objeto="pulpo")}
        self.assertEqual(lab3d.le_falta(guiones["guiones-sports/111-x.json"]), ["escena 1: objeto pulpo"])
        self.assertEqual(self._elegidos(guiones, True), ["bueno"])


class SegundaTanda(EnCarpeta):
    def test_elige_con_el_historial_de_main_y_no_con_el_de_cuando_la_lanzaron(self):
        """La tanda de las 3 AM espera a que acabe la primera, pero su copia del repositorio es de las 3 AM: sin traer el historial
        volvía a preparar y renderizar los Shorts de la primera, y los suyos salían en 2D."""
        from sports import preparar
        guiones = self.out / "guiones"
        guiones.mkdir()
        for n in range(110, 120):
            (guiones / f"{n}-x.json").write_text(json.dumps({"slug": f"s{n}"}), encoding="utf-8")
        historial = self.out / "historial.json"
        historial.write_text("[]", encoding="utf-8")

        def de_main(ruta):                    # lo que subió la primera tanda mientras esta esperaba
            ruta.write_text(json.dumps([{"slug": f"s{n}", "youtube_id": "x", "date": "2027-01-01"} for n in range(110, 114)]), encoding="utf-8")
        from salud import limites, refrescar
        with mock.patch.object(config, "GUIONES", guiones), mock.patch.object(config, "HISTORY_FILE", historial), \
                mock.patch.object(limites, "en_pausa", return_value=False), mock.patch.object(refrescar, "al_dia", de_main):
            self.assertEqual([p.name[:3] for p in preparar.elegidos()], ["114", "115", "116", "117", "118"])


class Respaldo(EnCarpeta):
    def _trozos(self, slug: str, cuadros: list[int]) -> None:
        d = graficos.carpeta_3d(slug, 0) / "trozos"
        d.mkdir(parents=True)
        desde = 1
        for n in cuadros:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=red:s=54x96:r=30", "-frames:v", str(n),
                            "-pix_fmt", "yuv420p", str(d / f"{desde:05d}.mp4")], check=True)
            desde += graficos.TROZO_3D

    def test_un_short_con_un_pedazo_perdido_o_corto_no_sale_a_medias(self):
        for slug, cuadros, completo in (("todo", [45, 15], True), ("perdido", [45], False), ("corto", [45, 9], False)):
            self._trozos(slug, cuadros)
            self.assertEqual(graficos.completo_en_3d(_guion(slug), [2.0]), completo, slug)
        self.assertFalse(graficos.completo_en_3d(_guion("nada"), [2.0]))

    def test_la_produccion_cambia_ese_short_a_2d_antes_de_animar(self):
        fuente = (config.ROOT / "sports" / "__main__.py").read_text(encoding="utf-8")
        cambia = fuente.index('config.ESTILO = "ilustrado"')
        self.assertLess(fuente.index("not graficos.completo_en_3d(g, durs)"), cambia)
        self.assertLess(cambia, fuente.index('if config.ESTILO == "ilustrado":   # 2D ilustrado'))


class Miniatura(EnCarpeta):
    def test_es_un_cuadro_del_video_con_lugar_para_el_titulo(self):
        video, arte = self.out / "mudo.mp4", self.out / "x" / portada.nombre_arte("a")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=red:s=108x192:r=30", "-frames:v", "60",
                        "-pix_fmt", "yuv420p", str(video)], check=True)
        self.assertTrue(portada.arte_del_video(video, arte))
        self.assertEqual(Image.open(arte).size, (108, 192))
        self.assertFalse(portada.arte_del_video(self.out / "no-existe.mp4", self.out / "otro.jpg"))


if __name__ == "__main__":
    unittest.main()
