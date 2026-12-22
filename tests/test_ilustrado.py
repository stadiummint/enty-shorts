"""Pruebas del 2D de Enty Sports (errores vistos en la revisión del 21 dic)."""
import unittest

from sports import calidad2d, ilustrado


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


if __name__ == "__main__":
    unittest.main()
