"""Pruebas de la mano que toca una pelota en el laboratorio 3D (sports/palmas_lab3d.py).

  python -m unittest tests.test_palmas -v

SM, 31 dic, con el video de prueba de beisbol (128): «la mano está vertical y debería estar horizontal y hace que se vea mal.
Pero esto hay que corregirlo hacia todos los deportes».
"""
import math
import unittest
from pathlib import Path

from sports import manos_lab3d as M
from sports import palmas_lab3d as Z
from sports.talla_lab3d import CUERPO

ROOT = Path(__file__).resolve().parent.parent


def grados(a, b) -> float:
    p = sum(x * y for x, y in zip(a, b)) / (math.dist(a, (0, 0, 0)) * math.dist(b, (0, 0, 0)))
    return math.degrees(math.acos(max(-1.0, min(1.0, p))))


class Palmas(unittest.TestCase):
    def test_la_mano_que_avienta_la_pelota_va_horizontal(self):
        """La palma quedaba a 119 grados de la pelota: de canto, con el pulgar arriba. Con la palma arriba en todo lo que la
        mano sube y baja, y la muñeca y el antebrazo dentro de lo que dan, para los dos actores y el muñeco."""
        for nombre, quien in CUERPO.items():
            for dz in (-0.07, 0.0, 0.06, 0.11, 0.165):
                m = Z.palma_arriba(quien, "r", Z.centro_al_aventar(dz, 0.05), 0.05)
                con = f"{nombre}, {dz}"
                self.assertLess(grados(m["palma"], (0, 0, 1)), 25.0, con)
                self.assertLess(m["falta"], 0.005, con)
                self.assertLessEqual(M.sobra(m["flexion"], m["desvio"], M.COMODA), M.HOLGURA, con)
                self.assertLessEqual(M.sobra_giro(m["giro"]), 0.0, con)
                # y la pelota descansa en la palma, no en la muñeca
                centro = M.llevado(m["muneca"], m["dedos"], m["palma"], M.PALMA * quien["nudillo"], quien["palma"], 0.05)
                self.assertLess(math.dist(centro, Z.centro_al_aventar(dz, 0.05)), 0.002, con)

    def test_la_pelota_que_se_ensena_va_en_la_palma_y_al_pecho(self):
        """Las pelotas de beisbol y de golf se enseñaban con las dos manos torcidas, abajo del cinturón."""
        for nombre, quien in CUERPO.items():
            for k in range(0, 61):
                t = 6.0 * k / 60
                centro = Z.en_la_palma(t, 0.05, 6.0)
                m = Z.palma_arriba(quien, "r", centro, 0.05)
                con = f"{nombre}, {t:.1f} s"
                self.assertGreater(centro[2], 0.2, con)                # arriba del cinturón
                self.assertLess(grados(m["palma"], (0, 0, 1)), 25.0, con)
                self.assertLess(m["falta"], 0.005, con)
                self.assertLessEqual(M.sobra(m["flexion"], m["desvio"], M.COMODA), M.HOLGURA, con)

    def test_sabe_en_que_cuadros_la_mano_toca_la_pelota(self):
        """De lo que la mano del muñeco se separa de la pelota, cuadro a cuadro: la que va pegada, el toque de un solo cuadro
        (un remate) y la que solo pasa cerca."""
        pegada = {f: (0.05, (0.0, 0.0, 0.1)) for f in range(1, 20)}
        pegada |= {f: (0.05 + 0.04 * (f - 19), (0.0, 0.0, 0.1 + 0.04 * (f - 19))) for f in range(20, 30)}
        self.assertEqual(Z.contactos(pegada), list(range(1, 20)))
        remate = {f: (0.02 + 0.06 * abs(f - 10), (0.2 + 0.06 * abs(f - 10), 0.0, 0.0)) for f in range(1, 20)}
        self.assertEqual(Z.contactos(remate), [10])
        lejos = {f: (0.3, (0.0, 0.0, 0.4)) for f in range(1, 20)}
        self.assertEqual(Z.contactos(lejos), [])

    def test_la_mano_no_se_voltea_entre_un_bote_y_otro(self):
        """El bote deja la mano a cada rato: entre un toque y el siguiente la palma sigue viendo hacia abajo; antes del primero
        y después del último llega y se va poco a poco."""
        hay = [*range(20, 26), *range(38, 44)]
        peso = Z.pesos(hay, 1, 80, 30)
        self.assertTrue(all(peso[f] == 1.0 for f in range(20, 44)))
        self.assertNotIn(5, peso)
        self.assertNotIn(70, peso)
        self.assertLess(max(abs(peso.get(f + 1, 0.0) - peso.get(f, 0.0)) for f in range(1, 80)), 0.35)
        largo = Z.pesos([10, 60], 1, 80, 30)                    # con dos segundos en medio, sí la suelta
        self.assertNotIn(35, largo)

    def test_la_palma_busca_la_pelota_hasta_donde_da_la_muneca(self):
        """El bote de básquet (120): la palma quedaba a 70 grados del balón. La mano que se pide ve de frente al balón y, si la
        muñeca no da, se queda en su tope: nunca se quiebra."""
        for nombre, quien in CUERPO.items():
            hx, hy, hz = quien["hombro"]
            for hacia in ((0.0, 0.0, -1.0), (0.3, -0.2, -0.93)):
                centro = (-hx - 0.08, hy - 0.34, hz - 0.62)
                m = Z.palma_a_la_pelota(quien, "r", centro, hacia, 0.14, (0.0, -1.0, 0.0), (-0.7, 0.5, 0.3))
                self.assertLess(grados(m["palma"], tuple(c - w for c, w in zip(centro, Z.donde_toca(m, quien)))), Z.TOPE_PALMA, nombre)
                self.assertLessEqual(M.sobra(m["flexion"], m["desvio"], M.MUNECA), M.HOLGURA, nombre)

    def test_lo_plano_se_lleva_por_sus_orillas(self):
        """La medalla, la playera y la primera plana: una mano en cada orilla, con la palma hacia adentro y los dedos por delante.
        Las manos del periódico colgaban abiertas sobre la hoja (096) y las de la medalla iban debajo del cinturón (102)."""
        for nombre, quien in CUERPO.items():
            for medio, z in ((0.133, 0.30), (0.24, 0.24), (0.32, 0.20)):
                for lado, sx in (("l", 1.0), ("r", -1.0)):
                    m = Z.en_la_orilla(quien, lado, (sx * medio, -0.36, z))
                    con = f"{nombre}, {lado}, {medio}"
                    self.assertLess(grados(m["palma"], (-sx, 0, 0)), 40.0, con)
                    self.assertLess(m["falta"], 0.005, con)
                    self.assertLessEqual(M.sobra(m["flexion"], m["desvio"], M.MUNECA), M.HOLGURA, con)

    def test_el_balon_que_va_entre_las_dos_manos_lo_llevan_las_dos(self):
        """El tiro de básquet: al subirlo, las manos del muñeco se abren y el balón va en medio sin tocarlas (120)."""
        izq = {f: (0.10 + 0.02 * f, (-0.24 - 0.02 * f, -0.17, 0.04)) for f in range(1, 7)}
        der = {f: (0.10 + 0.02 * f, (0.24 + 0.02 * f, -0.17, 0.04)) for f in range(1, 7)}
        izq[7], der[7] = (0.5, (-0.3, -0.5, 0.3)), (0.5, (0.3, -0.5, 0.3))           # ya la soltó
        self.assertEqual(Z.entre_las_dos(izq, der), [1, 2, 3, 4, 5, 6])
        self.assertEqual(Z.entre_las_dos(izq, {f: (0.9, (0.24, -0.8, 0.0)) for f in der}), [])

    def test_quien_empuja_una_pala_la_empuna_con_las_dos_manos(self):
        """Limpiar el hielo (114): la pala iba de 9 a 14 cm de las manos de quien lo actúa. De cada cuerpo hay una forma de
        cerrar cada mano en el mango a la que llega sin quebrarse la muñeca ni torcer de más el antebrazo."""
        c, s = math.cos(math.radians(17)), math.sin(math.radians(17))
        rota = ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))
        for nombre, quien in CUERPO.items():
            pasos = [(rota, (0.0, 0.0, 0.94), (0.0, -0.9 - e, 0.006), (0.03, -0.42 - e, 1.341)) for e in (-0.03, 0.0, 0.03)]
            for lado, asi in Z.en_el_mango(quien, pasos, 0.017).items():
                for m in Z.manos_en_el_mango(quien, pasos, asi, lado, 0.017):
                    self.assertLessEqual(m["falta"], 0.004, (nombre, lado))
                    self.assertEqual(M.sobra(m["flexion"], m["desvio"]), 0.0, (nombre, lado))
                    self.assertEqual(M.sobra_giro(m["giro"] or 0.0), 0.0, (nombre, lado))

    def test_la_regla_marca_la_mano_de_canto(self):
        self.assertIsNone(Z.de_canto([(1, 12.0), (2, 30.0)])[1])
        self.assertEqual(Z.de_canto([(1, 12.0), (2, 119.0), (3, 80.0)]), (119.0, 2))

    def test_el_vestuario_la_mide_y_esta_en_el_catalogo(self):
        fuente = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for regla in ("PALMA_NO_VE_LA_PELOTA", "PELOTA_SIN_PALMA"):
            self.assertTrue(regla in fuente, f"{regla} no se mide")
            self.assertTrue(regla in calidad, f"{regla} no está en el catálogo")


if __name__ == "__main__":
    unittest.main()
