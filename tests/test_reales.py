"""Personas, uniformes, trofeos y lugares reales del 2D de Sports (pedido de SM, 26 dic)."""
import unittest

from sports import calidad2d, ilustrado, reales, sedes, trofeos


def _reglas(plan, frase):
    return {e["regla"] for e in calidad2d._fichas("x", plan, frase, "es")}


class Fichas(unittest.TestCase):
    def test_todas_las_fichas_se_saben_dibujar(self):
        self.assertEqual(reales.validar() + sedes.validar(), [])

    def test_todos_los_lugares_y_trofeos_se_dibujan(self):
        ctx = ilustrado.cairo.Context(ilustrado.cairo.ImageSurface(ilustrado.cairo.FORMAT_RGB24, 300, 300))
        for clave in sedes.sedes():
            sedes.pintar(ctx, clave, 0.5)
        for nombre in trofeos.OBJETOS:
            trofeos.dibujar(ctx, nombre, 150, 150, 100, 0.5)


class Elenco(unittest.TestCase):
    def test_sin_playera_el_pecho_es_del_tono_de_la_piel(self):
        for equipo in ("boxeo-1747", "MEX-natacion-1968"):
            for semilla in range(6):
                j = reales.Jugador(semilla, equipo)
                self.assertEqual(j.camiseta, j.piel)

    def test_el_deportista_sigue_todo_el_short(self):
        g = {"slug": "x", "deporte": "futbol", "scenes": [
            {"dibujo": {"lugar": "pregunta", "persona": "hugo-sanchez"}},
            {"dibujo": {"lugar": "estadio", "sede": "bernabeu-1990"}},
            {"dibujo": {"lugar": "fabrica", "objeto": "balon"}},
            {"dibujo": {"lugar": "estadio", "persona": ""}}]}
        p = ilustrado.planes(g)
        self.assertEqual([q.get("persona") for q in p], ["hugo-sanchez", "hugo-sanchez", None, ""])
        self.assertEqual([q.get("sede") for q in p], [None, "bernabeu-1990", None, "bernabeu-1990"])

    def test_cada_quien_con_su_uniforme(self):
        gente = [ilustrado.Persona(i) for i in range(4)]
        reales.elenco({"persona": "osvaldo-ardiles", "acompana": "diego-maradona", "rival": "ARG-1982"}, gente, 1, 1)
        self.assertEqual([g.clave for g in gente[:2]], ["osvaldo-ardiles", "diego-maradona"])
        self.assertEqual([g.numero for g in gente[:2]], ["1", "10"])
        self.assertIs(gente[1].uniforme, reales.equipos()["ARG-1982"])


class Control(unittest.TestCase):
    def test_persona_nombrada_y_no_dibujada(self):
        frase = "Hugo Sánchez metió treinta y ocho goles."
        self.assertIn("PERSONA_SIN_DIBUJO", _reglas({"lugar": "estadio"}, frase))
        self.assertEqual(_reglas({"lugar": "estadio", "persona": "hugo-sanchez"}, frase), set())
        self.assertEqual(_reglas({"lugar": "objeto", "objeto": "bota_oro"}, frase), set())

    def test_fichas_que_no_existen(self):
        self.assertIn("FICHA_DESCONOCIDA", _reglas({"lugar": "estadio", "persona": "nadie"}, ""))
        self.assertIn("FICHA_DESCONOCIDA", _reglas({"lugar": "objeto", "objeto": "playera_XYZ"}, ""))
        self.assertIn("SEDE_CONTRADICE", _reglas({"lugar": "golf", "sede": "azteca"}, ""))


if __name__ == "__main__":
    unittest.main()
