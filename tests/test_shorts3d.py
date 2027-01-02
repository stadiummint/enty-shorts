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
        cuadro, arte = self.out / "cuadro.png", self.out / "x" / portada.nombre_arte("a")
        Image.new("RGB", (108, 192), (200, 0, 0)).save(cuadro)
        self.assertTrue(portada.arte_del_video(cuadro, arte))
        self.assertEqual(Image.open(arte).size, (108, 192))
        self.assertFalse(portada.arte_del_video(self.out / "no-existe.png", self.out / "otro.jpg"))


class Subtitulos(EnCarpeta):
    """El 2 de enero los primeros Shorts en 3D salieron sin los subtítulos que siguen la voz (regla de SM del 18 dic)."""

    class _Escena:
        def frame(self, t):
            return Image.new("RGB", (config.WIDTH, config.HEIGHT), (40, 90, 200))

    def _cuadro(self, video: Path, t: float) -> Image.Image:
        png = self.out / "cuadro.png"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", str(video), "-frames:v", "1", str(png)], check=True)
        return Image.open(png).convert("RGB")

    def _amarillo(self, im: Image.Image) -> int:
        """Cuántos puntos hay del amarillo de la palabra que se está diciendo, en la franja de los subtítulos."""
        franja = im.crop((0, lab3d.SUBT_Y - 20, config.WIDTH, int(config.HEIGHT * lab3d.HUECO_SUBTITULOS))).resize((270, 54))
        return sum(r > 200 and v > 150 and b < 110 for r, v, b in franja.getdata())

    def test_el_short_en_3d_lleva_los_subtitulos_en_su_idioma_y_la_miniatura_no(self):
        g = {"slug": "x", "deporte": "hockey", "scenes": [{"narration_es": "El hockey tiene tres tiempos.", "narration_en": "Hockey.", "visual": {}}]}
        arte = self.out / "arte.png"
        with mock.patch.object(lab3d, "ACTIVO", True), mock.patch.object(graficos, "USAR_3D", True), \
                mock.patch.object(graficos, "escena_3d", lambda *a, **k: self._Escena()):
            graficos.render_video(g, [2.0], self.out / "v.mp4", arte=arte)
        self.assertGreater(self._amarillo(self._cuadro(self.out / "v.mp4", 1.0)), 100)
        self.assertEqual(self._amarillo(Image.open(arte).convert("RGB")), 0)

    def test_los_largos_siguen_sin_subtitulos(self):
        g = {"slug": "x", "deporte": "hockey", "scenes": [{"narration_es": "El hockey tiene tres tiempos.", "visual": {}}]}
        with mock.patch.object(lab3d, "ACTIVO", False), mock.patch.object(graficos, "USAR_3D", True), \
                mock.patch.object(graficos, "escena_3d", lambda *a, **k: self._Escena()):
            graficos.render_video(g, [1.0], self.out / "v.mp4")
        self.assertEqual(self._amarillo(self._cuadro(self.out / "v.mp4", 0.5)), 0)


class HuecoDeSubtitulos(unittest.TestCase):
    """La escena deja libre la franja de los subtítulos: lo primero que se ve (cabeza, número u objeto) empieza debajo."""

    def _queda(self, y, k, baja):
        return 0.5 + k * (y - 0.5) + baja

    def test_si_sobra_piso_la_escena_solo_baja(self):
        k, baja = lab3d.hueco(0.13, [(0.62, 0.958)], False)
        self.assertEqual(k, 1.0)
        self.assertAlmostEqual(self._queda(0.13, k, baja), lab3d.HUECO_SUBTITULOS)

    def test_si_no_cabe_se_aleja_lo_justo_y_los_pies_siguen_adentro(self):
        k, baja = lab3d.hueco(0.10, [(0.95, 0.958)], False)
        self.assertLess(k, 1.0)
        self.assertAlmostEqual(self._queda(0.10, k, baja), lab3d.HUECO_SUBTITULOS)
        self.assertAlmostEqual(self._queda(0.95, k, baja), 0.958)

    def test_el_plano_medio_corta_por_el_mismo_lugar(self):
        k, baja = lab3d.hueco(0.10, [], True)
        self.assertAlmostEqual(self._queda(0.10, k, baja), lab3d.HUECO_SUBTITULOS)
        self.assertAlmostEqual(self._queda(1.0, k, baja), 1.0)

    def test_si_ya_hay_lugar_no_se_mueve(self):
        self.assertEqual(lab3d.hueco(0.26, [(0.9, 0.958)], False), (1.0, 0.0))

    def test_lo_que_ya_estaba_mas_abajo_de_su_limite_no_obliga_a_alejarse_de_mas(self):
        k, baja = lab3d.hueco(0.20, [(0.90, 0.82)], False)
        self.assertLessEqual(self._queda(0.90, k, baja), 0.9001)
        self.assertGreater(k, 0.9)



class LugarQuieto(unittest.TestCase):
    """En un cuarto o ante una bandera nadie corre, aunque el deporte sea de carrera: con el piso que se mueve, el taller del
    guion 116 salía con el piso negro y sin la cámara que encuadra (2 ene)."""

    def test_en_un_cuarto_no_se_viaja(self):
        for deporte in ("ciclismo", "atletismo", "natacion"):
            for lugar in lab3d.SETS:
                self.assertFalse(lab3d.viaja({"tipo": "icono", "dibujo": {"lugar": lugar}}, deporte), (deporte, lugar))

    def test_en_la_carretera_si(self):
        self.assertTrue(lab3d.viaja({"tipo": "icono", "dibujo": {"lugar": "carretera"}}, "ciclismo"))
        self.assertTrue(lab3d.viaja({"tipo": "numero"}, "natacion"))
        self.assertFalse(lab3d.viaja({"tipo": "icono", "dibujo": {"lugar": "estadio"}}, "futbol"))


if __name__ == "__main__":
    unittest.main()