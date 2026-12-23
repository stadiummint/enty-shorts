"""Pruebas del 2D de Enty Sports (errores vistos en la revisión del 21 dic)."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from sports import calidad2d, graficos, ilustrado


def reglas(plan, frase="El equipo ganó el partido."):
    return {e["regla"] for e in calidad2d.revisar_escena("prueba", plan, frase, 3.0, 1, "es")}


class Dibujo2D(unittest.TestCase):
    def test_siglas_en_el_marcador(self):
        base = {"lugar": "estadio", "accion": "festejar", "grupo": 2}
        self.assertIn("SIGLA_SUELTA", reglas({**base, "marcador": ["RUT", "PRI", "6", "4"]}))
        self.assertNotIn("SIGLA_SUELTA", reglas({**base, "marcador": ["RUTGERS", "PRINCETON", "6", "4"]}))
        self.assertNotIn("SIGLA_SUELTA", reglas({**base, "marcador": ["USA", "CAN", "19", "8"]}))

    def test_el_trofeo_es_el_que_dice_la_voz(self):
        plan = {"lugar": "objeto", "objeto": "trofeo"}
        self.assertIn("TROFEO_CONTRADICE", reglas(plan, "Un día con la Copa Stanley."))
        self.assertNotIn("TROFEO_CONTRADICE", reglas({**plan, "objeto": "copa_hockey"}, "Un día con la Copa Stanley."))

    def test_objeto_que_no_se_sabe_dibujar(self):
        self.assertIn("OBJETO_SIN_DIBUJO", reglas({"lugar": "objeto", "objeto": "garrocha"}))
        for o in ("tee", "monton_arena", "trofeo_americano", "copa_hockey", "saco_verde", "pelota_tenis_blanca"):
            self.assertNotIn("OBJETO_SIN_DIBUJO", reglas({"lugar": "objeto", "objeto": o}), o)

    def test_la_t_del_carril_se_ve(self):
        img = ilustrado.dibujar_escena({"lugar": "alberca", "vista": "fondo"}, 0.5, 4.0, 0, 11)
        self.assertLess(sum(img.getpixel((ilustrado.W // 2 + 120, int(ilustrado.H * 0.58)))), 150)

    def test_descalzo_si_la_voz_lo_dice(self):
        plan = {"lugar": "pista", "accion": "correr"}
        self.assertIn("VOZ_SIN_DIBUJO", reglas(plan, "Ganó corriendo descalzo."))
        self.assertNotIn("VOZ_SIN_DIBUJO", reglas({**plan, "descalzo": True}, "Ganó corriendo descalzo."))

    def test_la_misma_ropa_en_todo_el_short(self):
        g = {"deporte": "tenis", "scenes": [{"dibujo": {"lugar": "bandera", "pais": "ENG"}},
                                            {"dibujo": {"lugar": "tenis", "camiseta": "blanco"}}]}
        self.assertEqual([p["camiseta"] for p in ilustrado.planes(g)], ["blanco", "blanco"])

    def test_cada_barra_dice_que_es(self):
        plan = {"lugar": "comparacion", "items": [{"etiqueta": "1869", "valor": "25"}, {"etiqueta": "HOY", "valor": "11"}],
                "unidad": "JUGADORES"}
        ilustrado.CAJAS = []
        try:
            ilustrado.dibujar_escena(plan, 2.0, 4.0, 0, 11, "en")
            textos = {c[5] for c in ilustrado.CAJAS}
        finally:
            ilustrado.CAJAS = None
        self.assertLessEqual({"1869", "TODAY"}, textos)


class Reintento3D(unittest.TestCase):
    def test_un_pedazo_que_falla_se_intenta_otra_vez(self):
        """22 dic: Blender se cayó una vez en 3 de 390 pedazos y esas escenas salieron en 2D plano."""
        intentos = []

        def corre(cmd, **_):
            if cmd[0] == "ffmpeg":
                Path(cmd[-1]).touch()
                return SimpleNamespace(returncode=0, stderr="")
            intentos.append(1)
            if len(intentos) == 1:
                return SimpleNamespace(returncode=-11, stderr="")
            tmp = Path(cmd[cmd.index("--salida") + 1])
            tmp.mkdir(parents=True, exist_ok=True)
            for k in range(1, 4):
                (tmp / f"{k:05d}.png").touch()
            return SimpleNamespace(returncode=0, stderr="")

        with tempfile.TemporaryDirectory() as d, mock.patch.object(graficos.subprocess, "run", corre):
            (Path(d) / "campo.png").touch()
            u = {"carpeta": d, "visual": {}, "deporte": "tenis", "dur": 1, "idx": 0, "horizontal": True, "desde": 1, "hasta": 3}
            self.assertTrue(graficos.render_unidad(u))
        self.assertEqual(len(intentos), 2)


if __name__ == "__main__":
    unittest.main()
