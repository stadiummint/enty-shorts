"""Pruebas del laboratorio 3D (sports/lab3d.py): que nunca entre a producción y que el medidor diga la verdad.

  python -m unittest tests.test_lab3d -v
"""
import ast
import math
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sports import lab3d

ROOT = Path(__file__).resolve().parent.parent
FLUJOS = ROOT / ".github" / "workflows"


class Laboratorio(unittest.TestCase):
    def test_solo_los_shorts_de_sports_publican_con_este_3d(self):
        """SM (1 ene): «a partir de mañana se suban los videos en 3D». Son los Shorts de Sports; los largos y Stories siguen igual."""
        diario = (FLUJOS / "sports-diario.yml").read_text(encoding="utf-8")
        for linea in ('SPORTS_ESTILO: "3d"', 'ENTY_3D_LAB: "1"', 'SPORTS_3D_RESPALDO: "ilustrado"', 'ENTY_ACTOR_JUGADAS: "todos"'):
            self.assertEqual(diario.count(linea), 1, linea)
        self.assertIn("python3 -m sports.actores", diario)
        self.assertIn("trozos/*.json", diario)                       # dónde va la palabra de cada número
        sube = diario[diario.index("- name: Escenas 3D de esta parte"):diario.index("name: tresd-shorts-")]
        self.assertIn("if: always()", sube)                          # lo que sí salió de una máquina no se pierde
        for f in FLUJOS.glob("*.yml"):
            if f.name in ("sports-prueba-3d.yml", "sports-calidad.yml", "sports-diario.yml"):
                continue
            self.assertNotIn("ENTY_3D_LAB", f.read_text(encoding="utf-8"), f"{f.name} enciende el laboratorio 3D")

    def test_el_control_de_la_cola_tiene_tiempo_para_terminar(self):
        # 28 dic: con las reglas nuevas del encuadre el control de las 335 escenas de la cola tardó 37 minutos en el pull
        # request y el límite del trabajo era de 40: un día lento lo cortaba y el pull request quedaba en rojo sin error
        txt = (FLUJOS / "sports-calidad.yml").read_text(encoding="utf-8")
        trabajo = txt.split("\n  lab3d:\n")[1].split("\n  portadas:")[0]
        self.assertGreaterEqual(int(re.search(r"timeout-minutes: (\d+)", trabajo)[1]), 60)
        self.assertIn("python -m sports.lab3d --revisar --cola", trabajo)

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
        self.assertEqual(lab3d.faltantes({"lugar": "pista", "accion": "senalar", "camiseta": "azul", "numero": "42",
                                          "cifra": {"valor": "15", "etiqueta": "KM"}}, "atletismo"), [])
        self.assertIn("camiseta rosa", lab3d.faltantes({"lugar": "pista", "camiseta": "rosa"}, "atletismo"))
        self.assertIn("superficie hule", lab3d.faltantes({"lugar": "tenis", "superficie": "hule"}, "tenis"))

    def test_sets_y_acciones_del_22_de_diciembre(self):
        """Taller, fábrica, croquet, guantes y arco ya tienen 3D; el croquet solo existe en la cancha de golf."""
        for plan, dep in (({"lugar": "taller", "objeto": "balon_americano"}, "americano"),
                          ({"lugar": "fabrica", "objeto": "balon_voleibol", "grupo": 2}, "voleibol"),
                          ({"lugar": "golf", "accion": "croquet", "cifra": {"valor": "14", "etiqueta": "PALOS"}}, "golf"),
                          ({"lugar": "pregunta", "accion": "pensar", "objeto": "guantes_boxeo"}, "general"),
                          ({"lugar": "carretera", "arco": True}, "ciclismo")):
            self.assertEqual(lab3d.faltantes(plan, dep), [])
        self.assertIn("acción croquet", lab3d.faltantes({"lugar": "estadio", "accion": "croquet"}, "futbol"))

    def test_ropa_pelo_y_objetos_del_23_de_diciembre(self):
        """Goggles, home, canasta, camisetas, niebla, pelo corto y la comparación de dos números ya tienen 3D."""
        barras = {"lugar": "comparacion", "unidad": "PIES", "items": [{"etiqueta": "1950", "valor": "6"}, {"etiqueta": "1951", "valor": "12"}]}
        for plan, dep in (({"lugar": "alberca", "accion": "senalar", "objeto": "goggles"}, "natacion"),
                          ({"lugar": "objeto", "objeto": "home"}, "beisbol"), ({"lugar": "objeto", "objeto": "canasta"}, "basquet"),
                          ({"lugar": "objeto", "objeto": "camiseta_lunares"}, "ciclismo"),
                          ({"lugar": "estadio", "accion": "senalar", "niebla": True}, "futbol"),
                          ({"lugar": "pista", "accion": "correr", "pelo": "corto"}, "atletismo"), (barras, "basquet")):
            self.assertEqual(lab3d.faltantes(plan, dep), [])
        self.assertIn("pelo chongo", lab3d.faltantes({"lugar": "pista", "pelo": "chongo"}, "atletismo"))
        hoy = {**barras, "items": [{"etiqueta": "1950", "valor": "6"}, {"etiqueta": "HOY", "valor": "12"}]}
        self.assertIn("palabra en la barra (HOY)", lab3d.faltantes(hoy, "basquet"))      # saldría en español en el video en inglés
        self.assertEqual(lab3d.plan_3d({"dibujo": barras}, 0, "basquet")["palabra"], {"es": "PIES", "en": "FEET"})

    def test_playeras_y_superficies_son_las_del_2d(self):
        """Los colores que acepta el `dibujo` son los del 2D: si allá se agrega uno, el laboratorio también lo necesita."""
        from sports import ilustrado
        self.assertEqual(set(lab3d.PLAYERAS), set(ilustrado.CAMISETAS))
        self.assertEqual({"dura", *lab3d.SUPERFICIES}, set(ilustrado.SUPERFICIES_TENIS))

    def test_palabra_de_la_cifra_en_los_dos_idiomas(self):
        p = lab3d.plan_3d({"dibujo": {"lugar": "tenis", "accion": "senalar",
                                      "cifra": {"valor": "643", "etiqueta": "GOLPES", "etiqueta_en": "SHOTS"}}}, 0, "tenis")
        self.assertEqual(p["palabra"], {"es": "GOLPES", "en": "SHOTS"})

    def test_la_palabra_se_escribe_en_su_lugar_y_solo_cuando_entra(self):
        from PIL import Image
        datos = {"palabra": {"es": "AÑO", "en": "YEAR"}, "fps": 30, "entra": 0.4, "cuadros": [[0.5, 0.3, 0.05]] * 60}
        negro = Image.new("RGBA", (1080, 1920), (0, 0, 0, 255))
        self.assertIsNone(lab3d.poner_etiqueta(negro, datos, 0.2).convert("RGB").getbbox())
        caja = {k: lab3d.poner_etiqueta(negro, datos, 1.5, k).convert("RGB").getbbox() for k in ("es", "en")}
        for x0, y0, x1, y1 in caja.values():
            self.assertLess(abs((x0 + x1) / 2 - 540), 12)
            self.assertLess(abs((y0 + y1) / 2 - 576), 40)
        self.assertGreater(caja["en"][2] - caja["en"][0], caja["es"][2] - caja["es"][0])

    def test_la_jugada_lleva_la_cifra_sin_repetir_la_unidad(self):
        v = {"tipo": "numero", "valor": "2", "unidad": "m",
             "dibujo": {"lugar": "alberca", "cifra": {"valor": "2", "etiqueta": "METROS"}}}
        self.assertNotIn("unidad", lab3d.visual_de_jugada(v))

    def test_el_cierre_en_la_cancha_es_su_jugada_y_no_el_festejo_viejo(self):
        self.assertEqual(lab3d.visual_de_jugada({"tipo": "cierre", "dibujo": {"lugar": "carretera", "arco": True}})["tipo"], "icono")
        festejo = {"tipo": "cierre", "dibujo": {"lugar": "estadio", "accion": "festejar"}}
        self.assertIs(lab3d.visual_de_jugada(festejo), festejo)

    def test_el_lugar_manda_sobre_el_deporte_del_guion(self):
        self.assertEqual(lab3d.deporte_de({"lugar": "alberca"}, "general"), "natacion")
        self.assertEqual(lab3d.deporte_de({"lugar": "estadio"}, "americano"), "americano")
        self.assertEqual(lab3d.deporte_de({"lugar": "gimnasio"}, "voleibol"), "voleibol")
        self.assertEqual(lab3d.deporte_de({"lugar": "pregunta"}, "tenis"), "tenis")

    def test_personajes_distintos_en_la_misma_escena(self):
        """SM (24 dic): «tres personajes iguales en la misma escena, eso no es coherente»."""
        reparto, orden = _constantes("reparto_lab3d.py", "REPARTO", "ORDEN")
        self.assertEqual(len(set(orden)), len(orden))
        self.assertGreaterEqual(len(orden), 4)
        self.assertEqual(set(orden), set(reparto))
        aspectos = [repr(reparto[q]) for q in orden]
        self.assertEqual(len(set(aspectos)), len(aspectos))

    def test_porteria_y_balon_de_tamano_real(self):
        """SM (24 dic): «la portería es más chica que el personaje». Una persona de 1.75 m mide 4.2 unidades."""
        metro, r = _constantes("futbol_lab3d.py", "METRO", "R_BALON")
        self.assertGreater(2.44 * metro, 1.3 * 4.2)
        self.assertRegex((ROOT / "sports" / "futbol_lab3d.py").read_text(encoding="utf-8"), r"7\.32 \* METRO, 2\.44 \* METRO")
        self.assertLess(r, 0.085 * 4.2)

    def test_al_patear_el_brazo_de_atras_no_salta_detras_de_la_espalda(self):
        """29 dic, tiro libre de 082, medido cuadro a cuadro en el muñeco: tres cuadros después de pegarle al balón el brazo
        derecho se abría 22 grados de un cuadro al siguiente (43 cm en la mano) y siete cuadros después se cerraba igual
        (BRAZO_A_BRINCOS, 20.9 grados). La patada de producción pide los dos brazos cruzados hacia adentro todo el golpe
        (42 y 30 grados: con el brazo abajo, abrir es negativo). El que va al frente cruza por delante del pecho; al que
        va atrás ese punto le queda dentro del cuerpo y la búsqueda de producción lo deja en la orilla de la cadera,
        hasta que, con el brazo 31 grados atrás, el punto pedido queda libre detrás de la espalda y el brazo salta ahí.
        En el laboratorio la patada pide cruzar solo en la medida en que el brazo va al frente
        (`manos_lab3d.cruza_al_patear`): abajo o atrás pide lo de quien va de pie, junto al cuerpo, y la orilla de la
        cadera lo va llevando sin saltos."""
        from sports import manos_lab3d as M
        self.assertTrue(8.0 <= M.JUNTO_AL_CUERPO <= 14.0)          # lo más que piden cerrar el brazo las jugadas de pie
        self.assertTrue(20.0 <= M.CRUZA_AL_FRENTE <= 45.0)
        for brazo in (-40.0, -31.6, -25.0, 0.0):                    # atrás o colgando: no cruza
            self.assertEqual(M.cruza_al_patear(30.0, brazo), M.JUNTO_AL_CUERPO)
            self.assertEqual(M.cruza_al_patear(42.0, brazo), M.JUNTO_AL_CUERPO)
        for brazo in (M.CRUZA_AL_FRENTE, 40.0, 55.0):               # al frente: lo que pidió la patada
            self.assertEqual(M.cruza_al_patear(42.0, brazo), 42.0)
            self.assertEqual(M.cruza_al_patear(30.0, brazo), 30.0)
        self.assertEqual(M.cruza_al_patear(8.0, -20.0), 8.0)        # lo que ya va junto al cuerpo se queda igual: la carrera
        self.assertEqual(M.cruza_al_patear(12.0, 15.0), 12.0)       # y el final de la patada, de pie
        self.assertEqual(M.cruza_al_patear(-25.0, -30.0), -25.0)    # y lo que abre hacia afuera
        self.assertEqual(M.cruza_al_patear(-25.0, 50.0), -25.0)
        pasos = [M.cruza_al_patear(42.0, -10.0 + 0.5 * k) for k in range(121)]           # de atrás al frente, cada medio grado
        self.assertTrue(all(b >= a for a, b in zip(pasos, pasos[1:])))                   # va cruzando, sin regresar
        self.assertLess(max(b - a for a, b in zip(pasos, pasos[1:])), 1.0)               # y sin saltos
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        pose = escena.split("\ndef _pose_anotada(")[1].split("\ndef ")[0]
        self.assertIn('self.__dict__.get("jugada") == "patear"', pose)                  # solo en la patada, y solo en el laboratorio
        self.assertIn("manos_lab3d.cruza_al_patear(", pose)
        self.assertLess(pose.index("manos_lab3d.cruza_al_patear("), pose.index("_POSE(self, f, **a)"))    # antes de posar
        self.assertIn("eul_hombro_", pose.split('== "patear"')[1].split("manos_lab3d.cruza_al_patear(")[0])   # el que va a un punto no se toca
        muneco = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")
        self.assertIn("brazos = dict(abre_l=42, abre_r=30, codo_l=30, codo_r=30)", muneco)    # producción no cambia
        self.assertIn("manos_lab3d.cruza_al_patear", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_quien_cobra_hace_la_sena_sin_prisa_y_arranca_sin_brinco(self):
        """29 dic, tiro libre de 082, medido cuadro a cuadro en el muñeco. Quien espera para cobrar levantaba el brazo (la
        seña) y lo bajaba en fracciones de la espera: con una espera de 20 cuadros, 162 grados en 4 cuadros al subir y en
        5 al bajar (la mano, a más de un metro por cuadro). Y la espera terminaba de pie y la carrera de producción empieza
        ya en plena zancada: de un cuadro al siguiente las piernas se abrían 18 grados y los brazos cambiaban 12 y 13. La
        seña dura lo que dura (`lab3d.sena`): si no cabe en la espera, no la hace; y el final de la espera va pasando a
        la primera pose de la carrera (`lab3d.arranque`). Las piernas se miden como los brazos (PIERNA_A_BRINCOS)."""
        fps = 30
        minimo = lab3d.SENA_SUBE + lab3d.SENA_ARRIBA + lab3d.SENA_BAJA + lab3d.ARRANQUE
        self.assertTrue(0.4 <= lab3d.SENA_SUBE <= 0.7 and lab3d.SENA_SUBE <= lab3d.SENA_BAJA <= 0.8)    # un brazo sube y baja en medio segundo
        self.assertTrue(0.2 <= lab3d.SENA_ARRIBA <= 0.5)
        self.assertTrue(0.25 <= lab3d.ARRANQUE <= 0.5)
        for espera in (0.5, 0.67, 1.0, minimo - 0.05):             # no cabe: espera de pie (la de 082 dura 0.67 s)
            self.assertTrue(all(lab3d.sena(k / fps, espera) == 0.0 for k in range(int(espera * fps) + 1)), espera)
        for espera in (minimo, 1.6, 2.5):
            alto = [lab3d.sena(k / fps, espera) for k in range(int(round(espera * fps)) + 1)]
            self.assertEqual(alto[0], 0.0)
            self.assertAlmostEqual(max(alto), 1.0, places=6)       # llega arriba
            self.assertGreaterEqual(sum(1 for a in alto if a > 0.999), int(lab3d.SENA_ARRIBA * fps) - 1)    # y ahí se queda un momento
            self.assertLess(max(abs(b - a) for a, b in zip(alto, alto[1:])), 1.6 / (lab3d.SENA_SUBE * fps))  # sin prisa
            ya = math.ceil((espera - lab3d.ARRANQUE) * fps - 1e-9)            # el primer cuadro del arranque
            self.assertTrue(all(a < 1e-6 for a in alto[ya:]), espera)         # ya lo bajó cuando empieza a arrancar
        for cuadros in (15, 20, 48):                                # el arranque: de estar de pie a la primera pose de la carrera
            espera = cuadros / fps                                  # la espera dura cuadros enteros (20 en 082)
            va = [lab3d.arranque(k / fps, espera) for k in range(cuadros + 1)]
            self.assertEqual(va[0], 0.0)
            self.assertAlmostEqual(va[-1], 1.0, places=6)          # en el cuadro en que arranca ya es la pose de la carrera
            self.assertTrue(all(b >= a for a, b in zip(va, va[1:])))
            self.assertLess(max(b - a for a, b in zip(va, va[1:])), 1.6 / (lab3d.ARRANQUE * fps))
            self.assertTrue(all(v == 0.0 for v in va[:int((espera - lab3d.ARRANQUE) * fps)]))
        self.assertEqual(lab3d.arranque(0.1, 0.0), 1.0)             # sin espera, ya arrancó
        futbol = (ROOT / "sports/futbol_lab3d.py").read_text(encoding="utf-8")
        espera = futbol.split("\ndef _espera(")[1].split("\ndef ")[0]
        self.assertIn("lab3d.sena(", espera)
        self.assertIn("lab3d.arranque(", espera)
        self.assertNotIn("k / 0.22", espera)                        # ya no en fracciones de la espera
        self.assertIn("suelto_l=True, suelto_r=True", espera)       # de pie, los brazos cuelgan del hombro de quien lo actúa
        tiro = futbol.split("\ndef tiro(")[1].split("\ndef ")[0]
        self.assertLess(tiro.index("toca = P.patear("), tiro.index("_espera("))         # primero la carrera: la espera termina en su primera pose
        self.assertIn("P._pose_actual(p)", tiro)
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        revisa = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn("PIERNA_A_BRINCOS", revisa)
        self.assertIn('p.j[f"tobillo_{lado}"].matrix_world.translation - p.j[f"cadera_{lado}"].matrix_world.translation', revisa)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("lab3d.sena", "lab3d.arranque", "PIERNA_A_BRINCOS"):
            self.assertIn(mencion, calidad)

    def test_al_arrancar_la_carrera_el_cuerpo_no_gira_de_golpe(self):
        """29 dic, tiro libre de 082, medido cuadro a cuadro: quien cobra esperaba viendo al balón y la carrera de producción
        va hacia donde planta el pie, a un lado del balón: en el cuadro en que arranca, el cuerpo entero giraba 8.05 grados
        (el rumbo del brazo cambiaba 3.4 grados en el mundo y 0.4 respecto al torso). Ahora espera ya viendo hacia donde va
        a correr, y el control mide el giro del torso cuadro a cuadro igual que el rumbo de brazos y piernas
        (CUERPO_A_BRINCOS)."""
        from sports import manos_lab3d as M
        self.assertEqual(M.escalones([0.0, 0.0, 8.05, 0.0, 0.0]), (8.05, 2))                 # el giro de 082 al arrancar
        self.assertEqual(M.escalones([0.5, 2.0, 4.0, 6.0, 4.0, 2.0, 0.5]), (0.0, None))      # quien voltea aprisa, pero seguido, no brinca
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        revisa = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn('"CUERPO_A_BRINCOS"', revisa)
        self.assertIn("p.torso.matrix_world.to_quaternion()", revisa)      # el giro entero del torso: voltear, inclinarse o ladearse
        self.assertIn(".rotation_difference(", revisa)
        futbol = (ROOT / "sports/futbol_lab3d.py").read_text(encoding="utf-8")
        tiro = futbol.split("\ndef tiro(")[1].split("\ndef ")[0]
        llamada = tiro[tiro.index("_espera("):].split("\n")[0]
        self.assertNotIn("math.atan2(d.x, -d.y)", llamada)                 # ya no espera viendo al balón...
        self.assertIn("p.raiz.rotation_euler.z", tiro[tiro.index("frame_set(arranca)"):tiro.index("_espera(")])     # ...sino hacia donde corre
        self.assertIn("CUERPO_A_BRINCOS", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_la_pierna_plantada_pone_el_pie_en_el_piso(self):
        """29 dic, medido en el muñeco: agachado, el portero del tiro libre de 082 tenía la suela 5 cm reales arriba del
        pasto, y quien festeja en el voleibol de playa (113), 3.7 cm durante todo el festejo.
        `personaje3d._piernas_plantadas` deja el tobillo a 0.07 del alto del muñeco sobre el piso, y de pie (y en
        `_no_hundir`) va a 0.03; tampoco cuenta lo que las piernas se abren a los lados. En el laboratorio la pierna
        plantada se resuelve en `piernas_lab3d.plantada`: el tobillo queda justo a su altura de pie plano, también con la
        pierna abierta, y si la cadera sube más de lo que da la pierna, sube el talón (de puntas) en vez de despegarse."""
        from sports import piernas_lab3d as Q
        s = 2.266
        l1, l2 = 0.44 * s, 0.43 * s

        def tobillo(a: dict, abre: float) -> tuple:        # dónde queda el tobillo con esos ángulos: (al frente, abajo de la cadera)
            p, r = math.radians(a["pierna"]), math.radians(a["rodilla"])
            return (l1 * math.sin(p) + l2 * math.sin(p - r), (l1 * math.cos(p) + l2 * math.cos(p - r)) * math.cos(math.radians(abre)))

        self.assertEqual((Q.CADERA, Q.TOBILLO), (0.04, 0.03))      # las medidas del muñeco de producción: cadera bajo la raíz y tobillo de pie
        for abre in (0.0, 10.0, 18.0):
            for k in range(60, 100):                                # de muy agachado a casi de pie
                cadera = (l1 + l2) * k / 100 * math.cos(math.radians(abre))
                a = Q.plantada(cadera, l1, l2, 0.02 * s, abre)
                frente, abajo = tobillo(a, abre)
                self.assertAlmostEqual(abajo, cadera, places=9)     # el pie, en el piso: ni flota ni se hunde
                self.assertAlmostEqual(frente, 0.02 * s, places=9)
                self.assertAlmostEqual(a["tobillo"], a["rodilla"] - a["pierna"], places=9)      # y plano
                self.assertEqual(a["talon"], 0.0)
        de_pie = Q.plantada(l1 + l2, l1, l2)                        # de pie, la pierna queda recta: sigue con la del aire sin brinco
        self.assertAlmostEqual(de_pie["rodilla"], 0.0, places=4)
        self.assertAlmostEqual(de_pie["pierna"], 0.0, places=4)
        # la cadera sube más de lo que da la pierna con la rodilla a 24 grados: sube el talón y la punta sigue en el piso
        tope = math.sqrt(l1 * l1 + l2 * l2 + 2 * l1 * l2 * math.cos(math.radians(24.0)))
        antes = None
        for k in range(40):
            cadera = tope - 0.2 + 0.01 * k                          # pasa por el tope
            a = Q.plantada(cadera, l1, l2, 0.0, 0.0, rodilla_min=24.0, punta=0.13 * s)
            _, abajo = tobillo(a, 0.0)
            self.assertAlmostEqual(abajo, cadera - a["talon"], places=9)
            self.assertGreaterEqual(a["rodilla"], 24.0 - 1e-6)
            if cadera <= tope:
                self.assertEqual(a["talon"], 0.0)
            else:
                self.assertAlmostEqual(a["talon"], cadera - tope, places=9)
                baja = a["rodilla"] - a["pierna"] - a["tobillo"]    # grados que la punta baja respecto al pie plano
                self.assertAlmostEqual(0.13 * s * math.sin(math.radians(baja)), a["talon"], places=9)
            if antes is not None:
                self.assertLess(abs(a["rodilla"] - antes["rodilla"]), 9.0)      # un centímetro de cadera no la dobla de golpe
            antes = a
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")      # y las jugadas de producción plantan igual en el laboratorio
        self.assertIn("P._piernas_plantadas = _plantadas_a_ras", escena)
        a_ras = escena.split("\ndef _plantadas_a_ras(")[1].split("\ndef ")[0]
        self.assertIn("piernas_lab3d.plantada(", a_ras)
        self.assertIn("(piernas_lab3d.CADERA + piernas_lab3d.TOBILLO) * p.s", a_ras)
        self.assertIn("p.base.z", a_ras)
        self.assertIn("z_raiz - 0.04 * s - p.base.z", (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8"))   # producción no cambia
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("piernas_lab3d.plantada", "_plantadas_a_ras"):
            self.assertIn(mencion, calidad)

    def test_quien_festeja_no_cae_de_golpe_al_terminar_el_brinco(self):
        """29 dic, festejo del voleibol de playa (113), medido cuadro a cuadro: al terminar de caer del brinco, la cadera
        de quien festeja bajaba 9.8 cm del mundo (4.3 reales) de un cuadro al siguiente, con las rodillas de 20 a 43
        grados. `personaje3d.festejar` deja dos claves de altura en el mismo instante: la última del brinco (0.01 del
        alto del muñeco abajo de estar de pie) y la primera del vaivén que sigue (0.06), y `_entre` salta de una a otra.
        En el laboratorio, de dos claves en el mismo instante queda la última (`lab3d.sin_claves_dobles`): la caída se
        endereza directo a la altura del vaivén. Y el control mide también cuánto se mueve la raíz de cada muñeco de un
        cuadro al siguiente (CUERPO_A_BRINCOS)."""
        from sports import manos_lab3d as M
        s, fps = 2.1, 30

        def entre(claves: list, t: float) -> float:              # como `personaje3d._entre`
            if t <= claves[0][0]:
                return claves[0][1]["z"]
            for (t0, a), (t1, b) in zip(claves, claves[1:]):
                if t <= t1:
                    k = (t - t0) / (t1 - t0)
                    return a["z"] + (b["z"] - a["z"]) * k * k * (3 - 2 * k)
            return claves[-1][1]["z"]

        cae = 0.61                                               # como las arma `festejar`: el brinco y luego el vaivén
        suelo = [(0.0, {"z": 0.0}), (0.25, {"z": -0.16 * s}), (0.33, {"z": 0.0}), (cae, {"z": 0.0}), (cae + 0.1, {"z": -0.13 * s}),
                 (cae + 0.38, {"z": -0.01 * s}), (cae + 0.38, {"z": -0.06 * s}), (cae + 0.8, {"z": -0.03 * s}), (cae + 1.2, {"z": -0.06 * s})]
        tiempos = [cae + 0.1 + k / fps for k in range(40)]       # desde el fondo del amortiguado: de ahí solo se endereza
        antes = [entre(suelo, t) for t in tiempos]
        escalon = int(0.28 * fps)                                # el cuadro en que caen las dos claves del mismo instante
        self.assertAlmostEqual(abs(antes[escalon + 1] - antes[escalon]), 0.05 * s, delta=0.004)      # lo que se medía: 0.05 del alto
        self.assertEqual(max(range(39), key=lambda k: abs(antes[k + 1] - antes[k])), escalon)
        limpias = lab3d.sin_claves_dobles(suelo)
        self.assertEqual(limpias, suelo[:5] + suelo[6:])         # de las dos del mismo instante, queda la del vaivén
        despues = [entre(limpias, t) for t in tiempos]
        self.assertLess(max(abs(b - a) for a, b in zip(despues, despues[1:])), 0.035)     # se endereza poco a poco
        casi = [(0.0, {"z": 0.0}), (0.5, {"z": 1.0}), (0.5 + 1e-15, {"z": 2.0}), (1.0, {"z": 3.0})]      # sumadas en otro orden
        self.assertEqual(lab3d.sin_claves_dobles(casi), [casi[0], casi[2], casi[3]])
        sueltas = [(0.0, {"z": 0.0}), (0.5, {"z": 1.0}), (1.0, {"z": 3.0})]
        self.assertEqual(lab3d.sin_claves_dobles(sueltas), sueltas)                       # sin dobles, igual
        self.assertEqual(lab3d.sin_claves_dobles(sueltas[:1]), sueltas[:1])
        # CUERPO_A_BRINCOS: lo que viaja la raíz en cada cuadro, en centésimas del alto del muñeco
        self.assertEqual(M.escalones([100 * abs(b - a) / s for a, b in zip(antes, antes[1:])])[1], escalon)
        self.assertEqual(M.escalones([100 * abs(b - a) / s for a, b in zip(despues, despues[1:])]), (0.0, None))
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("P._entre = _entre_sin_escalon", escena)
        self.assertIn("lab3d.sin_claves_dobles(", escena.split("\ndef _entre_sin_escalon(")[1].split("\ndef ")[0])
        revisa = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn("p.raiz.matrix_world.translation.copy()", revisa)
        self.assertIn("100 * (b - a).length / ", revisa)
        produccion = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")         # producción no cambia
        self.assertIn("cuerpo.append((t, -0.03 * s if k % 2 else -0.06 * s, 0))", produccion)
        self.assertIn("lab3d.sin_claves_dobles", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_lo_que_ya_se_movia_al_abrir_la_escena_no_es_un_brinco(self):
        """29 dic, festejo del voleibol de playa (113): la escena abre con el festejo ya andando y quien festeja termina
        de amortiguar su caída en los cuadros 1 a 3. Del 1 al 2 la cadera baja 5.3 centésimas de su alto y ahí se detiene:
        visto solo desde el cuadro 1 parecía un brinco (CUERPO_A_BRINCOS en el cuadro 2), pero venía bajando igual de
        aprisa desde antes de abrir. El control mide también el cuadro anterior al primero, que solo sirve de vecino: lo
        que cambia del 0 al 1 no sale en el video y no se reporta."""
        from sports import manos_lab3d as M
        visto = [5.27, 0.57, 0.57, 0.9, 1.2]                     # lo medido: del cuadro 1 al 2, del 2 al 3…
        self.assertEqual(M.escalones(visto), (5.27, 0))           # sin saber lo de antes, parece brinco
        self.assertEqual(M.escalones([6.26] + visto, callados={0}), (0.0, None))         # con el cuadro de antes de abrir, no lo es
        self.assertEqual(M.escalones([0.0] + visto, callados={0}), (5.27, 1))            # si antes estaba quieto, sí
        self.assertEqual(M.escalones([9.0, 0.1, 0.1, 6.0, 0.1], callados={0}), (6.0, 3))         # lo del 0 al 1 ni se reporta ni tapa a otro
        self.assertEqual(M.escalones([9.0, 0.1, 0.1], callados={0}), (0.0, None))
        self.assertEqual(M.escalones([0.1, 0.12, 3.0, 0.1, 0.1], callados={0}), (3.0, 2))        # y en medio de la escena, igual que antes
        revisa = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        pasos = revisa.split("rumbos, tomas = ")[1].split("paso, rastro, tapa, huecos")[0]
        self.assertIn("for f in range(0, frames + 1):", pasos)   # el cuadro 0 entra a la medida…
        self.assertIn("mudos = {0} | ", pasos)                   # …pero solo de vecino
        self.assertEqual(pasos.count("manos_lab3d.escalones(cambios, callados=mudos | "), 3)
        self.assertEqual(pasos.count("f=k + 1)"), 3)             # la posición k es el cambio del cuadro k al k + 1
        self.assertNotIn("f=k + 2)", pasos)

    def test_junto_a_un_corte_de_camara_lo_que_se_mueve_parejo_no_es_un_brinco(self):
        """29 dic, ciclistas de 125 (escena 4): la cámara corta del cuadro 99 al 100 y el control marcaba a dos ciclistas
        (PIERNA_A_BRINCOS de 2.2 grados en el cuadro 99 y de 1.9 en el 101) que pedalean parejo. El cambio del corte se
        contaba como cero y el cuadro de junto se quedaba con un vecino quieto que no existe: basta que la pierna vaya
        despacio del otro lado (el punto muerto del pedaleo) para parecer un brinco. El cambio del corte, el de quien no
        se ve y el del cuadro 0 al 1 se quedan de vecinos, con su medida de verdad, y solo no se reportan."""
        from sports import manos_lab3d as M
        izquierda = [2.6, 1.9, 0.9, 0.5, 2.2, 4.0, 5.5, 6.1, 5.5, 3.9]      # ciclista 2, pierna izquierda: lo medido del cuadro 94 al 104
        derecha = [2.4, 4.2, 5.6, 6.1, 5.3, 3.7, 1.9, 0.3, 1.0, 2.0]        # ciclista 1, pierna derecha
        corte = 5                                                            # el cambio del cuadro 99 al 100

        def en_cero(serie: list) -> list:
            return serie[:corte] + [0.0] + serie[corte + 1:]

        self.assertEqual(M.escalones(en_cero(izquierda)), (2.2, 4))           # como se medía: aviso falso en el cuadro 99…
        self.assertEqual(M.escalones(en_cero(derecha)), (1.9, 6))             # …y en el 101
        self.assertEqual(M.escalones(izquierda, callados={corte}), (0.0, None))
        self.assertEqual(M.escalones(derecha, callados={corte}), (0.0, None))
        self.assertEqual(M.escalones([0.3, 0.3, 6.0, 0.4, 0.3], callados={3}), (6.0, 2))         # un brinco de verdad junto a un corte sí se marca
        self.assertEqual(M.escalones([0.3, 0.3, 9.0, 0.3], callados={2}), (0.0, None))           # el del corte mismo no: no se ve
        self.assertEqual(M.escalones([0.3, 9.0, 0.3, 0.3, 6.0, 0.3], callados={1}), (6.0, 4))    # ni tapa al que sí se ve
        self.assertEqual(M.escalones([0.3, 0.3, 6.0, 0.3], callados=()), (6.0, 2))
        revisa = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        pasos = revisa.split("rumbos, tomas = ")[1].split("paso, rastro, tapa, huecos")[0]
        self.assertIn("mudos = {0} | {k for k, corta in enumerate(corte) if corta}", pasos)      # el cuadro 0 y los cortes no se reportan
        self.assertEqual(pasos.count("manos_lab3d.escalones(cambios, callados=mudos | ocultos[quien], "), 3)      # ni quien no se ve
        self.assertNotIn("or corta else", pasos)                 # …pero ninguno se cuenta ya como cero
        self.assertNotIn("None if _oculto(p)", pasos)            # quien no se ve sigue teniendo su pose, que sirve de vecina
        self.assertIn("callados", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_la_camara_ve_la_mano_que_toca_el_numero(self):
        """30 dic, Zamorano (158, escena 2, con muñecos): el director dio por limpia una toma en la que la yema de quien señala
        la bandera acababa encima del «1998». El control lo medía y la cámara no: los dos usan ya la misma cuenta."""
        from sports import lab3d
        caja = (0.3, 0.1, 0.7, 0.2)
        self.assertTrue(lab3d.toca_el_texto(caja, (0.5, 0.15)))
        self.assertTrue(lab3d.toca_el_texto(caja, (0.705, 0.15)))             # a un pelo de la orilla también
        self.assertFalse(lab3d.toca_el_texto(caja, (0.72, 0.15)))
        self.assertFalse(lab3d.toca_el_texto(caja, (0.5, 0.22)))
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        for quien in ("_textos_malos", "revisar_textos"):
            self.assertIn("_mano_en_el_texto(", escena.split(f"\ndef {quien}(")[1].split("\ndef ")[0], quien)
        self.assertIn("lab3d.toca_el_texto(", escena.split("\ndef _mano_en_el_texto(")[1].split("\ndef ")[0])

    def test_al_abrir_lo_que_ya_se_mueve_no_es_un_brinco(self):
        """30 dic, los corredores de 156 (escena 4): PIERNA_A_BRINCOS de 4.31 grados del cuadro 1 al 2. La escena abre ya
        corriendo y antes del cuadro 1 no hay pose (el cambio del 0 al 1 es cero), y justo ahí la pierna de atrás llegaba a su
        tope y regresaba. Al primer cambio que se ve le hace de vecino lo que el movimiento sigue haciendo, hacia atrás."""
        from sports import manos_lab3d as M
        pierna = [0.0, 4.31, 0.97, 6.57, 11.66, 15.58, 17.68]                # lo medido, sin signo: del cuadro 0 al 7
        self.assertEqual(M.escalones(pierna, callados={0}), (4.31, 1))       # como se medía: aviso falso al abrir
        venia = M.traia((6.57, 0.0, 0.0), (0.97, 0.0, 0.0))                  # los dos cambios que siguen, del más lejano al más cercano
        self.assertEqual(M.escalones(pierna, callados={0}, venia=venia), (0.0, None))
        quieto = M.traia((0.3, 0.0, 0.0), (0.3, 0.0, 0.0))
        self.assertEqual(M.escalones([0.0, 5.0, 0.3, 0.3], callados={0}, venia=quieto), (5.0, 1))    # un brinco de verdad al abrir sí se marca
        self.assertEqual(M.escalones([0.0, 0.3, 6.0, 0.3], callados={0}, venia=50.0), (6.0, 2))      # y solo es vecino del primero
        self.assertEqual(M.escalones([0.0, 5.0, 0.3, 0.3], callados={0}, venia=None), (5.0, 1))
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        revisa = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertEqual(revisa.count("venia=_lo_que_venia(serie, "), 3)
        venia = escena.split("\ndef _lo_que_venia(")[1].split("\ndef ")[0]
        self.assertIn("serie[3:5], serie[2:4]", venia)                       # no entra el que se juzga (del cuadro 1 al 2)
        self.assertIn("_lo_que_venia", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_en_las_lomas_no_hay_reflectores_que_esquivar(self):
        """30 dic, golf de 160 (escena 3): MARCA_ENCIMADA avisaba de un reflector detrás de la marca en un campo de golf, donde
        el telón son lomas y árboles y no se pinta ninguno."""
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        prepara = escena.split("LAMPARAS[0] = not sede")[1].split("FESTEJO[0] =")[0]
        self.assertIn("LAMPARAS[0] = LAMPARAS[0] and deporte not in AL_AIRE", prepara)
        fondo = escena.split("\ndef fondo_lab(")[1].split("\ndef ")[0]
        self.assertIn("if deporte in AL_AIRE or al_aire:", fondo)
        self.assertLess(fondo.index("return im"), fondo.index("if noche and lamparas:"))      # las lomas salen antes de los reflectores

    def test_en_el_ultimo_cuadro_lo_que_ya_venia_moviendose_no_es_un_brinco(self):
        """30 dic, ciclistas de pista de 148 (escena 2): el control marcaba PIERNA_A_BRINCOS de 2.25 grados en el último
        cuadro (157) a un ciclista que pedalea parejo. El último cambio de la escena solo tiene un cuadro de junto, y
        justo ahí la pierna pasaba por el punto muerto del pedaleo: su rumbo iba y regresaba (-1.87, -0.83, +0.55 y
        +2.25 grados, ganando cada cuadro 0.3 más que el anterior, sin ningún brinco) y, medido sin signo, parecía que
        de casi quieta saltaba. Del lado que falta va lo que el movimiento traía: el cambio que seguía con la
        aceleración de los dos cuadros de antes (`manos_lab3d.traia`). Un brinco de verdad en el último cuadro se sigue
        marcando."""
        from sports import manos_lab3d as M
        pierna = [3.59, 3.45, 3.13, 2.62, 1.87, 0.83, 0.55, 2.25]            # lo medido, sin signo: del cuadro 149 al 157
        self.assertEqual(M.escalones(pierna), (2.25, 7))                      # como se medía: aviso falso en el último cuadro
        traia = M.traia((-0.83, 0.0, 0.0), (0.55, 0.0, 0.0))                 # los dos cambios de antes del último, con su rumbo
        self.assertAlmostEqual(traia, 1.93, places=2)                         # lo que seguía: 0.55 más los 1.38 que venía ganando
        self.assertEqual(M.escalones(pierna, sigue=traia), (0.0, None))
        self.assertAlmostEqual(M.traia((0.0, 3.0, 4.0), (0.0, 3.0, 4.0)), 5.0)                   # quien va parejo sigue igual
        self.assertAlmostEqual(M.traia((1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), math.sqrt(5.0))        # y el rumbo cuenta: (-1, 2, 0)
        self.assertIsNone(M.traia(None, (0.3, 0.0, 0.0)))                     # sin las dos medidas no hay qué decir
        self.assertIsNone(M.traia((0.3, 0.0, 0.0), None))
        quieto = M.traia((0.3, 0.0, 0.0), (0.3, 0.0, 0.0))
        self.assertEqual(M.escalones([0.3, 0.3, 0.3, 5.0], sigue=quieto), (5.0, 3))              # un brinco de verdad al final sí se marca
        self.assertEqual(M.escalones([2.0, 2.0, 2.0, 9.0], sigue=M.traia((2.0, 0.0, 0.0), (2.0, 0.0, 0.0))), (9.0, 3))
        self.assertEqual(M.escalones([0.3, 6.0, 0.3, 0.3], sigue=50.0), (6.0, 1))                # solo es vecino del último: no tapa a los de en medio
        self.assertEqual(M.escalones([0.3, 0.3, 0.3, 5.0], sigue=None), (5.0, 3))                # sin saber lo que traía, como antes
        self.assertEqual(M.escalones([0.3, 0.3, 0.3, 5.0], callados={3}, sigue=quieto), (0.0, None))
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        revisa = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        pasos = revisa.split("rumbos, tomas = ")[1].split("paso, rastro, tapa, huecos")[0]
        self.assertEqual(pasos.count("manos_lab3d.escalones(cambios, callados=mudos | ocultos[quien], sigue=_lo_que_traia(serie, "), 3)
        for paso in ("_paso_de_rumbo", "_paso_de_giro", "_paso_de_lugar"):  # cada serie, con su cambio y su rumbo
            self.assertIn(f"\ndef {paso}(", escena)
            self.assertIn(paso, pasos)
        traia = escena.split("\ndef _lo_que_traia(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.traia(", traia)
        self.assertIn("serie[-4:-2], serie[-3:-1]", traia)         # los dos cambios de antes del último: no entra el que se juzga
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d.traia", guia)
        self.assertIn("148", guia.split("manos_lab3d.traia")[1][:300])          # con el caso que lo pidió

    def test_el_giro_del_cuerpo_se_mide_por_el_camino_corto(self):
        """29 dic, disparo de hockey (114): con la espera ya corregida, el control marcó CUERPO_A_BRINCOS de 346 grados
        en el cuadro 34, a medio swing, donde el torso gira 14 grados por cuadro. Ahí el giro del torso en el mundo pasa
        de media vuelta y Blender da la diferencia entre los dos cuadros por el camino largo (360 menos 14). El giro de
        un cuadro al siguiente se mide por el camino corto (`manos_lab3d.vuelta_corta`)."""
        from sports import manos_lab3d as M
        self.assertAlmostEqual(M.vuelta_corta(346.165), 13.835, places=6)
        self.assertEqual(M.vuelta_corta(14.0), 14.0)
        self.assertEqual(M.vuelta_corta(180.0), 180.0)
        self.assertEqual(M.vuelta_corta(360.0), 0.0)
        self.assertEqual(M.vuelta_corta(0.0), 0.0)
        swing = [21.9, 19.3, 16.6, 346.165, 11.1, 8.4]            # cuadros 31 a 36: lo que gira el swing de producción, y lo medido en el 34
        self.assertEqual(M.escalones(swing), (346.165, 3))
        self.assertEqual(M.escalones([M.vuelta_corta(g) for g in swing]), (0.0, None))
        revisa = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.vuelta_corta(math.degrees(a.rotation_difference(b).angle))", revisa)
        self.assertIn("vuelta_corta", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_la_cabeza_tampoco_gira_de_golpe(self):
        """29 dic: el control ya medía cuadro a cuadro los brazos, las piernas, el torso y la cadera, y la cabeza no, que
        es lo que más se mira de un personaje. Su giro sobre el torso se mide igual que el del torso (CUERPO_A_BRINCOS,
        «cabeza»): por el camino corto y con los mismos cambios callados (el cuadro de antes de abrir, los cortes de cámara
        y quien no se ve)."""
        from sports import manos_lab3d as M
        voltea = [0.4, 0.5, 0.4, 9.0, 0.5, 0.4]                   # una cabeza que voltea 9 grados en un cuadro, entre cuadros casi quietos
        self.assertEqual(M.escalones(voltea), (9.0, 3))
        self.assertEqual(M.escalones(voltea, callados={3}), (0.0, None))          # si ese cuadro es un corte de cámara, no se ve
        sigue = [0.0, 0.7, 2.1, 3.9, 4.8, 4.7, 3.9]               # la de quien sigue la pelota con la mirada: va aprisa, pero no brinca
        self.assertEqual(M.escalones(sigue), (0.0, None))
        revisa = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn("cabezas[p.raiz.name].append(p.cabeza.matrix_basis.to_quaternion())", revisa)
        self.assertIn('for parte, series in (("cuerpo", giros), ("cabeza", cabezas)):', revisa)
        self.assertIn('anota("CUERPO_A_BRINCOS", quien, parte, hondo=grados, f=k + 1)', revisa)
        self.assertIn("el giro de la cabeza", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_las_manos_en_la_cintura_descansan_en_la_cadera(self):
        """29 dic, los dos de pie junto al balón (105, 108 y 115): al poner las manos en la cintura, la mano llegaba y
        rebotaba hacia afuera (MANO_A_BRINCOS, 14 a 19 mm). Medido cuadro a cuadro con los dos actores: el punto de la
        cintura era el del muñeco (a 0.225 de su alto del centro), que queda dentro del cuerpo de quien lo actúa (la
        muñeca de Snow descansa a 0.289 y la de Rain a 0.249), y el vestir sacaba la mano cuando ya iba entrando. Además
        el punto iba fijo al torso: cuando voltea a ver al de junto, el torso gira de 4 a 17 grados sobre la cadera y las
        manos se iban con los hombros, resbalando por la cadera de 7 a 8 cm reales. Ahora cada quien tiene su punto de la
        cintura (`CUERPO[...]["cintura"]`), fijo en la cadera, y el torso gira encima (`manos_lab3d.visto_del_torso`)."""
        from sports import manos_lab3d as M, talla_lab3d
        cuerpos = _cuerpos()
        muneco, rain, snow = (cuerpos[quien]["cintura"] for quien in (None, "rain", "snow"))
        medido_rain, medido_snow = (talla_lab3d.MEDIDO[quien]["cintura"] for quien in ("rain", "snow"))
        self.assertEqual(muneco, (0.225, -0.045, 0.05))            # el muñeco, con el que ya tenía
        self.assertEqual(medido_rain, (0.249, -0.057, 0.06))       # lo medido: donde descansa la muñeca de cada actor
        self.assertEqual(medido_snow, (0.289, -0.08, 0.06))        # (con la talla de producción)
        self.assertGreater(medido_rain[0] - muneco[0], 0.02)       # el punto del muñeco les queda adentro
        self.assertGreater(medido_snow[0] - muneco[0], 0.06)
        # 30 dic: con su talla del laboratorio (fila 105) el punto de cada quien se acerca a la cadera con todo su cuerpo, 6 y
        # 7 %; el del muñeco les sigue quedando adentro
        for suyo, medido, quien in ((rain, medido_rain, "rain"), (snow, medido_snow, "snow")):
            self.assertAlmostEqual(suyo[0], medido[0] * talla_lab3d.talla(quien))
            self.assertGreater(suyo[0], muneco[0] + 0.005)

        def desde_la_cadera(v: tuple, inclina: float, ladea: float, gira: float) -> tuple:
            """Lo contrario: un punto del torso, visto desde la cadera (el torso gira sobre la raíz con Euler XYZ)."""
            a, b, c = (math.radians(g) for g in (inclina, ladea, gira))
            x, y, z = v
            y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
            x, z = x * math.cos(b) + z * math.sin(b), -x * math.sin(b) + z * math.cos(b)
            x, y = x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c)
            return (x, y, z)

        self.assertEqual(M.visto_del_torso(snow, 0.0, 0.0, 0.0), snow)         # con el torso derecho, el mismo punto
        g = math.radians(17.0)
        solo_gira = (snow[0] * math.cos(g) + snow[1] * math.sin(g), -snow[0] * math.sin(g) + snow[1] * math.cos(g), snow[2])
        for a, b in zip(M.visto_del_torso(snow, 0.0, 0.0, 17.0), solo_gira):
            self.assertAlmostEqual(a, b, places=9)
        # como lo da Blender con el torso inclinado 1.5, ladeado 2.8 y girado 17 (comprobado con mathutils el 29 dic)
        for a, b in zip(M.visto_del_torso(medido_snow, 1.5, 2.8, 17.0), (0.24975, -0.15905, 0.07648)):
            self.assertAlmostEqual(a, b, places=4)
        for angulos in ((1.5, 2.8, 17.0), (-1.5, 1.6, 4.0), (3.0, -2.2, -21.0), (0.0, 0.0, 13.0)):
            for punto in (snow, rain, muneco, (-snow[0], snow[1], snow[2])):
                for a, b in zip(desde_la_cadera(M.visto_del_torso(punto, *angulos), *angulos), punto):
                    self.assertAlmostEqual(a, b, places=9)             # la mano no se mueve de la cadera, gire como gire el torso
        # antes, fija al torso: al voltear de 4 a 17 grados viajaba por la cadera más de 6 centésimas del alto del personaje
        viaje = math.dist(desde_la_cadera(snow, 1.5, 2.8, 4.0), desde_la_cadera(snow, 1.5, 2.8, 17.0))
        self.assertGreater(viaje, 0.06)
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        de_pie = escena.split("\ndef de_pie(")[1].split("\ndef ")[0]
        self.assertIn('cuerpo(p)["cintura"]', de_pie)
        self.assertIn("manos_lab3d.visto_del_torso(", de_pie)
        self.assertIn("inclina=inclina, ladea=ladea, gira=gira", de_pie)       # el mismo giro del torso que lleva la pose
        self.assertNotIn("0.225 * s, -0.045 * s, 0.05 * s", de_pie)            # ya no el punto del muñeco para todos
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d.visto_del_torso", calidad)

    def test_el_puno_en_la_cintura_se_apoya_en_la_cadera(self):
        """29 dic, las mismas escenas, con el punto de la cintura ya fijo en la cadera: visto de cerca y medido contra el
        short, el puño quedaba en el aire (de 21 a 49 mm con Snow y de 7 a 29 con Rain). El puño cambia de inclinación
        con el brazo (cuando el torso voltea, 3 cm más lejos), así que ningún punto fijo para la muñeca lo deja tocando.
        Antes tocaba porque el punto iba dentro del cuerpo y el vestir lo sacaba, con rebote. Ahora la mano que va a
        apoyarse llega por fuera y el vestir la arrima a la cadera lo que le falte para tocarla (`manos_lab3d.arrimo`),
        en la medida en que la pose ya está puesta: llega sin rebote y se queda apoyada. Y se mide al final:
        MANO_LEJOS_DE_LA_CADERA."""
        from sports import manos_lab3d as M
        libre = M.ROPA_LIBRE
        self.assertAlmostEqual(M.arrimo(0.049, 1.0), 0.049 - libre, places=9)      # con la pose puesta: lo que le sobra para tocar
        self.assertEqual(M.arrimo(libre, 1.0), 0.0)                                # la que ya toca no se mueve
        self.assertEqual(M.arrimo(-0.02, 1.0), 0.0)                                # la que va metida no se arrima: se despega
        self.assertEqual(M.arrimo(0.049, 0.0), 0.0)                                # sin la pose, nada
        self.assertAlmostEqual(M.arrimo(0.049, 0.5), 0.5 * (0.049 - libre), places=9)
        self.assertEqual(M.arrimo(0.049, 1.7), M.arrimo(0.049, 1.0))
        self.assertEqual(M.arrimo(0.5, 1.0), M.ARRIMA_TOPE)                        # y no manda el brazo a donde no va
        self.assertTrue(0.05 <= M.ARRIMA_TOPE <= M.ROPA_TOPE)
        pasos = [M.arrimo(0.001 * k, 1.0) for k in range(0, 121)]
        self.assertTrue(all(0.0 <= b - a <= 0.001 + 1e-12 for a, b in zip(pasos, pasos[1:])))       # parejo: sin saltos
        # la llegada: la muñeca del muñeco sube en 15 cuadros a su punto, que queda a 30 mm de la tela; la pose entra igual
        suave = lambda x: max(0.0, min(1.0, x)) ** 2 * (3 - 2 * max(0.0, min(1.0, x)))
        entra = [suave(k / 15) for k in range(0, 22)]
        del_muneco = [0.080 - 0.050 * e for e in entra]                            # lo que le falta a la mano del muñeco para tocar
        queda = [h - M.arrimo(h, e) for h, e in zip(del_muneco, entra)]
        self.assertAlmostEqual(queda[0], 0.080, places=9)
        self.assertTrue(all(abs(q - libre) < 1e-9 for q in queda[15:]))            # llega a tocar y ahí se queda
        self.assertTrue(all(b <= a + 1e-12 for a, b in zip(queda, queda[1:])))     # se acerca sin regresar: no rebota
        cambios = [abs(c - 2 * b + a) for a, b, c in zip(queda, queda[1:], queda[2:])]
        self.assertLess(max(cambios), 0.5 * M.ROPA_PASO)                           # y sin quiebre que se vea
        self.assertLess(queda[14] - queda[15], 0.002)                              # se posa: el último paso es de menos de 2 mm
        # la regla: con la pose entera, el puño no queda en el aire
        medido = [(20, 0.0217, 1.0), (30, 0.0230, 1.0), (45, 0.0267, 1.0), (60, 0.0488, 1.0), (75, 0.0442, 1.0), (120, 0.0273, 1.0)]
        self.assertEqual(M.lejos_de_la_cadera(medido), (0.0488, 60))               # lo medido con Snow el 29 dic
        self.assertEqual(M.lejos_de_la_cadera([(f, libre, 1.0) for f, _, _ in medido]), (0.0, None))
        self.assertEqual(M.lejos_de_la_cadera([(12, 0.0385, 0.3), (14, 0.0211, 0.8), (20, 0.005, 1.0)]), (0.0, None))    # llegando no cuenta
        self.assertEqual(M.lejos_de_la_cadera([(20, M.APOYO_LEJOS, 1.0)]), (0.0, None))
        self.assertEqual(M.lejos_de_la_cadera([(20, M.APOYO_LEJOS + 0.001, 1.0)]), (M.APOYO_LEJOS + 0.001, 20))
        self.assertEqual(M.lejos_de_la_cadera([]), (0.0, None))
        self.assertTrue(2 * libre <= M.APOYO_LEJOS <= 0.015)                       # entre rozar y un dedo de aire
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        despega = actua.split("\ndef despegar(")[1].split("\ndef ")[0]
        self.assertIn("apoyadas: dict | None = None", despega.split('"""')[0])
        self.assertIn("_arrima(", despega)
        arrima = actua.split("\ndef _arrima(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.arrimo(", arrima)
        self.assertIn("manos_lab3d.llano(", arrima)                                # a lo llano, como al despegarla
        self.assertIn("\ndef huecos_de_la_mano(", actua)
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        de_pie = escena.split("\ndef de_pie(")[1].split("\ndef ")[0]
        self.assertIn("p.apoyadas = ", de_pie)
        viste = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn('A.despegar(act, cuadros, ocupadas, llevadas, getattr(p, "apoyadas", None))', viste)
        self.assertIn("MANO_LEJOS_DE_LA_CADERA", viste)
        self.assertIn("manos_lab3d.lejos_de_la_cadera(", viste)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("MANO_LEJOS_DE_LA_CADERA", "manos_lab3d.arrimo"):
            self.assertIn(mencion, calidad)

    def test_la_mano_que_se_arrima_a_la_cadera_no_se_pasa(self):
        """29 dic, 105, ya con el puño arrimándose: medido cuadro a cuadro, la mano derecha quedaba a 1 mm y la izquierda
        entraba 5 mm en el pantalón cuando el personaje voltea (MANO_EN_LA_ROPA, 6 mm). La cuenta de cuánto arrimarla
        movía la mano derecha hacia la cadera, y el vestir la mueve girando el brazo entero desde el hombro: los nudillos,
        que van más lejos del hombro que la muñeca, avanzan más que ella. Medido en tres cuadros con las dos cuentas: a
        la mano que estaba a 48.8 mm, la cuenta le daba 1.7 mm al llegar y girando el brazo quedaba a -5.1, lo mismo que
        se midió ya vestida. Ahora lo que le sobra se mide con el brazo ya girado, igual que como se mueve
        (`_con_el_brazo`), y se busca hasta dónde avanza sin pasarse (`manos_lab3d.hasta_tocar`)."""
        from sports import manos_lab3d as M
        fino = 1e-4
        # los nudillos avanzan 1.2 veces lo que la muñeca: avanzar lo que sobra, de un paso, la metía 9 mm
        de_mas = lambda c: 0.045 - 1.2 * c
        self.assertLess(de_mas(0.045), -0.008)
        llega = M.hasta_tocar(de_mas, 0.08)
        self.assertAlmostEqual(llega, 0.0375, delta=fino)
        self.assertGreaterEqual(de_mas(llega), 0.0)                                # toca, no entra
        # los que avanzan menos que la muñeca: llega igual, en más pasos
        de_menos = lambda c: 0.045 - 0.7 * c
        self.assertAlmostEqual(M.hasta_tocar(de_menos, 0.08), 0.045 / 0.7, delta=fino)
        self.assertGreaterEqual(de_menos(M.hasta_tocar(de_menos, 0.08)), 0.0)
        # lo medido con Snow en el cuadro 60: a 48.8 mm, y al final cada milímetro de la muñeca acerca más los nudillos
        curva = lambda c: 0.0488 - c - 6 * c * c
        raiz = (-1 + math.sqrt(1 + 24 * 0.0488)) / 12
        self.assertAlmostEqual(M.hasta_tocar(curva, 0.08), raiz, delta=fino)
        self.assertGreaterEqual(curva(M.hasta_tocar(curva, 0.08)), 0.0)
        self.assertEqual(M.hasta_tocar(lambda c: 0.2 - c, 0.08), 0.08)             # lo que no alcanza: hasta su tope y no más
        self.assertEqual(M.hasta_tocar(lambda c: -0.003 - c, 0.08), 0.0)           # la que ya va metida no se arrima
        self.assertEqual(M.hasta_tocar(lambda c: 0.00005 - c, 0.08), 0.0)          # ni la que ya toca
        # parejo de un cuadro al siguiente: si lo que sobra cambia poco, lo que avanza cambia poco
        avances = [M.hasta_tocar(lambda c, h=0.02 + 0.0005 * k: h - 1.15 * c, 0.08) for k in range(60)]
        self.assertTrue(all(0.0 <= b - a < 0.0006 for a, b in zip(avances, avances[1:])))
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        arrima = actua.split("\ndef _arrima(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.hasta_tocar(", arrima)
        self.assertIn("_con_el_brazo(", arrima)                                    # se mide con el brazo girado desde el hombro...
        despega = actua.split("\ndef despegar(")[1].split("\ndef ")[0]
        self.assertIn("_con_el_brazo(", despega)                                   # ...igual que como el vestir lo mueve
        con_el_brazo = actua.split("\ndef _con_el_brazo(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.sin_doblar(", con_el_brazo)
        self.assertNotIn("punto + hacia * cabe", arrima)                           # ya no se cuenta moviendo la mano derecho
        self.assertIn("manos_lab3d.hasta_tocar", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_la_jugada_que_entra_deja_poco_a_poco_la_pose_en_que_quedo_la_anterior(self):
        """29 dic, medido cuadro a cuadro en la cola: las jugadas de producción se pegan una tras otra sin paso entre
        ellas. Al acabar el tiro de básquetbol (120) los brazos quedan arriba, a 150 grados, y el festejo que sigue los
        pide desde cero: 154 grados en un cuadro. Al acabar la patada (088 y otras cinco) quien pateó queda con un pie
        adelante y `parado` le junta las piernas en un cuadro (5.3 grados). Y el festejo y `parado` toman su lugar de
        donde esté puesto el muñeco al llamarlos: después del tiro libre con espera, quien cobró se deslizaba 80 cm de
        regreso a donde empezó su carrera (082). En el laboratorio la jugada que entra arranca desde el último cuadro
        de la anterior y suelta esa pose poco a poco (`lab3d.empalme`); quien queda de pie con los dos pies en el piso
        los deja donde los plantó (`piernas_lab3d.de_pie`)."""
        from sports import manos_lab3d as M
        from sports import piernas_lab3d as PL
        fps = 30
        cuadros = round(lab3d.EMPALME * fps)
        self.assertEqual(cuadros, 12)
        queda = [lab3d.empalme(k, cuadros) for k in range(0, cuadros + 2)]        # cuánto queda de la pose anterior
        self.assertEqual((queda[0], queda[-1]), (1.0, 0.0))
        self.assertTrue(all(a > b for a, b in zip(queda, queda[1:])))
        for k in range(0, cuadros + 2):
            self.assertAlmostEqual(queda[k] + queda[cuadros + 1 - k], 1.0)
        self.assertLess(1 - queda[1], 0.02)                       # sale despacio…
        self.assertLess(queda[cuadros], 0.02)                     # …y llega despacio
        self.assertEqual(lab3d.empalme(cuadros + 5, cuadros), 0.0)
        # los brazos de 120: quedaron a 150 grados y la jugada que entra los pide desde 0, y sigue moviéndose
        quedo, primera = (math.radians(-150.0), 0.0, 0.0), (0.0, 0.0, 0.0)
        entra = [(math.radians(-5.0 * k / 3), 0.0, 0.0) for k in range(0, 40)]
        pegada = [quedo] + entra[1:]
        empalmada = [quedo] + [lab3d.empalmar(quedo, primera, entra[k], lab3d.empalme(k, cuadros)) for k in range(1, 40)]

        def pasos(serie: list) -> list:
            return [math.degrees(abs(b[0] - a[0])) for a, b in zip(serie, serie[1:])]

        self.assertEqual(M.escalones(pasos(pegada))[1], 0)        # como estaba: brinco en el primer cuadro
        self.assertGreater(M.escalones(pasos(pegada))[0], 140.0)
        self.assertEqual(M.escalones(pasos(empalmada)), (0.0, None))
        self.assertLess(max(pasos(empalmada)), 20.0)
        self.assertEqual(empalmada[cuadros + 1:], entra[cuadros + 1:])       # pasado el empalme, lo que pide la jugada
        # por el camino corto: de 170 a -170 grados hay 20, no 340
        a_medias = lab3d.empalmar((math.radians(170.0),), (math.radians(-170.0),), (math.radians(-170.0),), 0.5)
        self.assertAlmostEqual(math.degrees(a_medias[0]), -180.0, places=6)
        # si ya estaba en la pose con que arranca la que entra, no cambia nada
        self.assertEqual(lab3d.empalmar((0.3, -0.2), (0.3, -0.2), (0.5, 0.1), 0.7), (0.5, 0.1))
        # quien acaba de patear (088, cuadro 54): los dos tobillos casi a su altura de pie y la cadera a la suya
        s, alto = 2.2, 2.068
        self.assertTrue(PL.de_pie((0.084, 0.070), alto, alto, s))
        self.assertFalse(PL.de_pie((0.084, 0.41), alto, alto, s))            # a media zancada, con un pie en el aire
        self.assertFalse(PL.de_pie((0.066, 0.066), alto - 0.1 * s, alto, s))       # agachado: ahí sí se endereza
        self.assertFalse(PL.de_pie((0.066, 0.066), alto + 0.3, alto, s))     # en el aire
        fuente = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        empalme = fuente.split("\ndef _desde_donde_quedo(")[1].split("\nP._entre")[0]
        self.assertIn("sc.frame_set(fa)", empalme)                # la jugada lee de ahí dónde quedó el muñeco
        self.assertIn("lab3d.empalme(", empalme)
        self.assertIn("lab3d.empalmar(", empalme)
        self.assertIn("piernas_lab3d.de_pie(", empalme)
        self.assertIn('for _jugada in ("parado", "festejar"):', empalme)
        self.assertLess(fuente.index("setattr(P, _jugada, _de_brazos_sueltos(getattr(P, _jugada)))"), fuente.index("\ndef _desde_donde_quedo("))
        produccion = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")         # producción no cambia
        self.assertIn("    pos0 = p.raiz.location.copy()\n    m0 = p.raiz.rotation_euler.z\n    m1 = mira if mira is not None else p.mira0", produccion)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("lab3d.empalme", "piernas_lab3d.de_pie", "_desde_donde_quedo"):
            self.assertIn(mencion, calidad)

    def test_el_brazo_que_se_empalma_no_cruza_el_cuerpo(self):
        """29 dic, toda la cola con el control: las cinco escenas del bateador (087 y 128) marcaban
        BRAZO_ATRAVIESA_CUERPO en los cuadros 62 y 64, al unir el swing con el festejo. Medido cuadro a cuadro: el swing
        deja el brazo derecho puesto hacia un punto (la mano delante de la cadera), con una vuelta de 227 grados en el
        giro del hombro sobre la vertical, y el festejo echa el brazo 25 grados hacia atrás. Mezclando los giros uno
        por uno, la vuelta que quedaba (59 grados en el cuadro 62) torcía ese «hacia atrás» hasta volverlo «hacia
        adentro»: el codo entraba 15 grados en el tronco y el antebrazo lo cruzaba por delante del ombligo. Ahora del
        brazo se mezcla hacia dónde apunta cada parte, por el arco más corto, y lo que tuerce sobre sí misma
        (`manos_lab3d.brazo_empalmado`); y si al pasar junto a la cadera la roza, se abre lo justo para librarla
        (`manos_lab3d.hasta_librar`), con la misma prueba de choque que usa producción al posar."""
        from sports import manos_lab3d as M
        g = lambda *grados: tuple(math.radians(v) for v in grados)

        def angulo(a, b) -> float:
            largo = lambda v: math.sqrt(sum(x * x for x in v))
            return math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)) / (largo(a) * largo(b))))))

        def rumbos(lado, alto, ante) -> tuple:                    # hacia dónde apuntan el brazo alto y el antebrazo
            codo, mano, _ = M.puntos_del_brazo(lado, alto, ante)
            hombro = ((1 if lado == "l" else -1) * 0.22, 0.0, 0.47)
            return tuple(c - h for c, h in zip(codo, hombro)), tuple(m - c for m, c in zip(mano, codo))

        def en_el_tronco(puntos) -> int:                          # como `Personaje._dentro`: con el 85 % de su grueso
            return sum(M.hondo_en_tronco(q, M.TRONCO) + 0.85 * grueso > 0 for q, grueso in puntos)

        def casi(a, b, delta=1e-9) -> None:
            for fila_a, fila_b in zip(a, b):
                for x, y in zip(fila_a, fila_b):
                    self.assertAlmostEqual(x, y, delta=delta)

        # 128, brazo derecho, cuadro 62 (medido): cómo quedó, la primera pose del festejo y la que pide en ese cuadro
        quedo = (g(-27.2375, 0.0, 226.8335), g(-70.6108, 0.0, -185.2338))
        primera = (g(0.0, -1.2617, 0.0), g(0.0, 0.0, 0.0))
        entra = (g(24.9984, -8.0, 0.0), g(-18.4834, 0.0, 0.0))
        queda = 0.442421
        viejo = M.brazo_de(lab3d.empalmar(quedo[0], primera[0], entra[0], queda), lab3d.empalmar(quedo[1], primera[1], entra[1], queda))
        _, mano, puntos = M.puntos_del_brazo("r", *viejo)
        self.assertGreater(mano[0], -0.06)                        # como estaba: la mano, delante del ombligo...
        self.assertLess(mano[1], -0.15)
        self.assertEqual(en_el_tronco(puntos), 2)                 # ...y el antebrazo, dentro del tronco
        nuevo = M.brazo_empalmado(quedo, primera, entra, queda)
        codo, mano, puntos = M.puntos_del_brazo("r", *nuevo)
        self.assertEqual(en_el_tronco(puntos), 0)
        for medido, esperado in zip(codo + mano, (-0.225, 0.154, 0.236, -0.127, 0.114, -0.034)):      # detrás y afuera de la cadera
            self.assertAlmostEqual(medido, esperado, delta=0.002)
        # cada parte del brazo se aparta de donde la pide la jugada que entra, a lo más, lo que queda de la diferencia
        de_quedo, de_primera, de_entra = (rumbos("r", *M.brazo_de(*x)) for x in (quedo, primera, entra))
        for parte in (0, 1):
            self.assertLessEqual(angulo(rumbos("r", *nuevo)[parte], de_entra[parte]), queda * angulo(de_quedo[parte], de_primera[parte]) + 1e-6)
        self.assertGreater(angulo(rumbos("r", *viejo)[1], de_entra[1]), 2 * queda * angulo(de_quedo[1], de_primera[1]))    # antes, más del doble
        # el izquierdo en el cuadro 65: giro por giro, un punto del antebrazo dentro del tronco
        quedo_l, primera_l = (g(21.6044, 0.0, 205.2634), g(-32.1461, 0.0, -3.3534)), (g(0.0, 1.2617, 0.0), g(0.0, 0.0, 0.0))
        entra_l, queda_l = (g(-10.8619, 4.2695, 0.0), g(-20.5266, 0.0, 0.0)), 0.135184
        viejo_l = M.brazo_de(lab3d.empalmar(quedo_l[0], primera_l[0], entra_l[0], queda_l), lab3d.empalmar(quedo_l[1], primera_l[1], entra_l[1], queda_l))
        self.assertEqual(en_el_tronco(M.puntos_del_brazo("l", *viejo_l)[2]), 1)
        self.assertEqual(en_el_tronco(M.puntos_del_brazo("l", *M.brazo_empalmado(quedo_l, primera_l, entra_l, queda_l))[2]), 0)
        # arranca justo en la pose en que quedó y acaba justo en la que pide la jugada, con todo y lo que tuerce
        for a, b in zip(M.brazo_empalmado(quedo, primera, primera, 1.0), M.brazo_de(*quedo)):
            casi(a, b)
        for a, b in zip(M.brazo_empalmado(quedo, primera, entra, 0.0), M.brazo_de(*entra)):
            casi(a, b)
        for a, b in zip(M.brazo_empalmado(primera, primera, entra, 0.7), M.brazo_de(*entra)):         # si ya estaba ahí, no cambia nada
            casi(a, b)
        # y de una a la otra va parejo: sin saltos al soltar la pose
        serie = [M.brazo_empalmado(quedo, primera, entra, 1.0 - k / 200) for k in range(201)]
        for (a0, f0), (a1, f1) in zip(serie, serie[1:]):
            casi(a0, a1, delta=0.03)
            casi(f0, f1, delta=0.03)
        # los giros que se le escriben al muñeco: los mismos del brazo, en la forma más cercana a la que se pide
        hombro, codo_ = M.giros_del_brazo(*nuevo, cerca=entra)
        for a, b in zip(M.brazo_de(hombro, codo_), nuevo):
            casi(a, b)
        for pose in (quedo, primera, entra):                       # la pose que ya estaba escrita vuelve con sus mismos números
            for a, b in zip(M.giros_del_brazo(*M.brazo_de(*pose), cerca=pose), pose):
                for x, y in zip(a, b):
                    self.assertAlmostEqual(x, y, delta=1e-9)
        vuelta = (tuple(v + 2 * math.pi * k for v, k in zip(entra[0], (0, 0, 1))), entra[1])           # y si se pide una vuelta más allá
        self.assertAlmostEqual(M.giros_del_brazo(*M.brazo_de(*entra), cerca=vuelta)[0][2], 2 * math.pi, delta=1e-9)
        atras = [(M.brazo_empalmado(quedo, primera, entra, 1.0 - k / 60)) for k in range(61)]
        escritos, cerca = [], entra
        for brazo in reversed(atras):                               # de la jugada que entra hacia atrás: ningún número da la vuelta
            cerca = M.giros_del_brazo(*brazo, cerca=cerca)
            escritos.append(cerca)
        for a, b in zip(escritos, escritos[1:]):
            self.assertLess(max(abs(x - y) for ja, jb in zip(a, b) for x, y in zip(ja, jb)), 0.35)
        # abrirlo: desde el hombro y hacia afuera, el derecho hacia su lado y el izquierdo hacia el suyo
        self.assertLess(M.puntos_del_brazo("r", *M.abierto(*nuevo, "r", 10.0))[1][0], mano[0] - 0.03)
        nuevo_l = M.brazo_empalmado(quedo_l, primera_l, entra_l, queda_l)
        self.assertGreater(M.puntos_del_brazo("l", *M.abierto(*nuevo_l, "l", 10.0))[1][0], M.puntos_del_brazo("l", *nuevo_l)[1][0] + 0.03)
        for a, b in zip(M.abierto(*nuevo, "r", 0.0), nuevo):
            casi(a, b)
        # cuánto abrirlo: lo menos que libra, sin escalones; si ya libra, nada; y si no libra ni con todo, se queda como venía
        libra = M.hasta_librar(lambda grados: grados < 7.3)
        self.assertGreaterEqual(libra, 7.3)
        self.assertLess(libra, 7.31)
        self.assertEqual(M.hasta_librar(lambda grados: False), 0.0)
        self.assertEqual(M.hasta_librar(lambda grados: True), 0.0)
        anchos = [M.hasta_librar(lambda grados, orilla=0.07 * k: grados < orilla) for k in range(120)]
        self.assertTrue(all(0.0 <= b - a < 0.09 for a, b in zip(anchos, anchos[1:])))                 # la orilla se mueve poco: lo abierto también
        # la pose en que quedó ya rozaba la cadera (1.5 grados, con la mano de quien terminó el swing): eso no se le cobra de golpe
        self.assertEqual(M.abre_al_empalmar(1.5, 1.5, 1.0), 0.0)
        self.assertAlmostEqual(M.abre_al_empalmar(7.5, 1.5, 0.557579), 7.5 - 1.5 * 0.557579)
        self.assertEqual(M.abre_al_empalmar(0.0, 1.5, 0.5), 0.0)
        self.assertEqual(M.abre_al_empalmar(3.0, 1.5, 0.0), 3.0)
        fuente = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        empalme = fuente.split("\ndef _desde_donde_quedo(")[1].split("\nfor _jugada in")[0]
        for pieza in ("manos_lab3d.brazo_empalmado(", "manos_lab3d.hasta_librar(", "manos_lab3d.abre_al_empalmar(", "manos_lab3d.giros_del_brazo(",
                      "manos_lab3d.puntos_del_brazo(", "p._dentro(", "p._en_cadera("):
            self.assertIn(pieza, fuente.split("\ndef _desde_donde_quedo(")[0].split("\ndef _brazos_empalmados(")[1] + empalme)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("manos_lab3d.brazo_empalmado", "manos_lab3d.hasta_librar"):
            self.assertIn(mencion, calidad)

    def test_quien_espera_para_disparar_espera_ya_en_su_postura_de_tiro(self):
        """29 dic, disparo de hockey (114 y otras cuatro escenas), medido cuadro a cuadro: quien dispara espera 12
        cuadros de pie y en el 13 aparece en la postura del disparo, agachado 40 grados, con las rodillas dobladas y los
        brazos al frente: las manos se movían 46 cm reales en un cuadro (BRAZO_A_BRINCOS de 21 y 24 grados y
        PIERNA_A_BRINCOS de 12). Producción pega `parado` y `batear` sin paso entre los dos. En el laboratorio, la
        espera corta con que abre la escena se hace ya en la primera pose del swing (`lab3d.espera_antes`), como espera
        de verdad quien va a disparar: con el palo en el hielo."""
        fps = 30
        swing = {f: "" for f in range(13, 55)}
        abre = {**{f: "parado" for f in range(1, 14)}, **swing}                # `parado` posó del 1 al 13 y el swing, del 13 en adelante
        self.assertEqual(lab3d.espera_antes(abre, 13, fps), list(range(12, 0, -1)))
        self.assertEqual(lab3d.espera_antes(swing, 13, fps), [])               # sin espera
        larga = {**{f: "parado" for f in range(1, 41)}, **{f: "" for f in range(41, 80)}}
        self.assertEqual(lab3d.espera_antes(larga, 41, fps), [])               # una espera larga se queda de pie
        self.assertEqual(len(lab3d.espera_antes(larga, 16, fps)), round(lab3d.ESPERA_CORTA * fps))
        llega = {**{f: "correr" for f in range(1, 6)}, **{f: "parado" for f in range(6, 13)}, **swing}
        self.assertEqual(lab3d.espera_antes(llega, 13, fps), [])               # si antes hizo otra cosa, no es la espera con que abre
        self.assertEqual(lab3d.espera_antes({}, 13, fps), [])
        fuente = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        guardia = fuente.split("\ndef _en_guardia(")[1].split("\ndef ")[0]
        self.assertIn("lab3d.espera_antes(p.de_jugada, f0, fps)", guardia)
        self.assertIn("_poner(p, p.puestas[f0], f)", guardia)     # la espera, en la primera pose del swing
        self.assertIn("P.batear = _en_guardia(P.batear)", fuente)
        produccion = (ROOT / "sports/escena3d.py").read_text(encoding="utf-8")            # producción no cambia
        self.assertIn("            P.parado(p, f0, ini, fps, mira=rumbo)\n            P.batear(p, ini, fps, sitio[:2], rumbo, golf=bajo)", produccion)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("lab3d.espera_antes", "_en_guardia"):
            self.assertIn(mencion, calidad)

    def test_quien_dispara_agachado_tiene_los_pies_en_el_piso(self):
        """30 dic, control de toda la cola con la regla nueva de los pies (PIE_BAJO_EL_PISO): en las 4 escenas de hockey en
        que alguien dispara (114 #1 y #2, 144 #2 y #3) el muñeco tenía la punta de los pies 6.5 cm reales bajo el hielo
        (0.028 de su alto) toda la espera y el arranque del golpe. `personaje3d.batear` baja la cadera 0.05 del alto con
        las piernas a 10 y 20 grados, abiertas 12, y sin doblar el tobillo: el tobillo queda 0.018 del alto por debajo de
        su altura de pie plano (medido: 2.75 cm sobre el hielo y no 6.9) y el pie, inclinado 10 grados con la espinilla.
        En el laboratorio esas piernas se plantan (`piernas_lab3d.plantada`, con lo que abren): la rodilla dobla lo que
        pide esa altura y el tobillo deja el pie plano. Producción no cambia."""
        from sports import piernas_lab3d as Q
        from sports import talla_lab3d as T
        s = 2.3
        muslo, pierna = 1.012, 0.989                                          # las del muñeco de 2.3, medidas en la escena
        de_pie = muslo + pierna + (Q.CADERA + Q.TOBILLO) * s
        raiz = de_pie - 0.05 * s                                              # la cadera de `personaje3d.batear`
        self.assertAlmostEqual(raiz, 2.047, places=3)                         # la que traía en la escena

        def tobillo(pr, rr, abre):                                            # a qué altura queda el tobillo con esos giros
            r = math.radians
            return raiz - Q.CADERA * s - (muslo * math.cos(r(pr)) + pierna * math.cos(r(pr - rr))) * math.cos(r(abre))
        # como lo deja producción: el tobillo, 0.018 del alto abajo de su altura de pie plano, y la punta, 10 grados abajo
        self.assertAlmostEqual(tobillo(10, 20, 12), 0.0275, places=3)
        self.assertAlmostEqual((Q.TOBILLO * s - tobillo(10, 20, 12)) / s, 0.018, places=3)
        self.assertEqual(T.revisar_pies([(1, "l", 0.0284), (1, "r", 0.0284)]),
                         [("PIE_BAJO_EL_PISO", 1, "l", 0.0284), ("PIE_BAJO_EL_PISO", 1, "r", 0.0284)])       # lo que midió el control
        # plantadas: el tobillo a su altura de pie plano y el pie plano, con la misma cadera y lo mismo de abiertas
        una = Q.plantada(raiz - (Q.CADERA + Q.TOBILLO) * s, muslo, pierna, 0.0, abre=12.0)
        self.assertAlmostEqual(tobillo(una["pierna"], una["rodilla"], 12), Q.TOBILLO * s, places=6)
        self.assertAlmostEqual(una["tobillo"], una["rodilla"] - una["pierna"])
        self.assertEqual(una["talon"], 0.0)
        self.assertTrue(28 < una["rodilla"] < 34, una)                        # dobla más que los 20 de producción: lo que pide esa altura
        fuente = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        a_ras = fuente.split("\ndef _con_los_pies_a_ras(")[1].split("\ndef ")[0]
        self.assertIn("piernas_lab3d.plantada(", a_ras)
        self.assertIn("abre=", a_ras)                                         # las piernas siguen abiertas lo que las abre producción
        self.assertIn("del p.pose", a_ras)                                    # solo mientras posa esa jugada
        # primero se plantan y luego la espera copia la primera pose del swing, ya plantada
        self.assertLess(fuente.index("P.batear = _con_los_pies_a_ras(P.batear)"), fuente.index("P.batear = _en_guardia(P.batear)"))
        produccion = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")         # producción no cambia
        self.assertIn("rodilla_l=20, rodilla_r=20,\n               pierna_l=10, pierna_r=10, abrep_l=-12, abrep_r=-12", produccion)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("_con_los_pies_a_ras", calidad)

    def test_el_tiro_en_suspension_despega_y_cae_sin_cortes(self):
        """29 dic, tiro de básquetbol (120), medido cuadro a cuadro en el muñeco: `personaje3d.tirar_canasta` agacha a
        quien tira 0.18 de su alto y arranca el vuelo desde la altura de pie, así que al despegar la cadera subía 22 cm
        reales en un cuadro, las rodillas pasaban de 73 grados a 15 y las piernas cambiaban de rumbo 4.2 grados
        (PIERNA_A_BRINCOS); al caer, los brazos bajaban 20 grados y la cabeza 15 en un cuadro. En el laboratorio la
        cadera y las piernas van sin cortes (`piernas_lab3d.suspension`: se agacha, empuja, vuela y frena con
        `piernas_lab3d.brinco`), con los tiempos de producción: deja el piso a los 0.35 segundos y está 0.6 en el aire."""
        from sports import manos_lab3d as M
        from sports import piernas_lab3d as Q
        s, fps, g = 2.3, 30, 9.81 * 2.3
        l1, l2 = 0.44 * s, 0.43 * s
        despega, aire = Q.T_SUSPENSION, Q.AIRE_SUSPENSION
        self.assertEqual((despega, aire), (0.35, 0.6))
        v0 = 0.5 * g * aire

        def de_produccion(t: float) -> float:                     # la altura de la raíz en `tirar_canasta`, respecto a estar de pie
            if t < 0.35:
                return -0.18 * s * t / 0.35
            if t < 0.95:
                return 0.5 * g * 0.6 * (t - 0.35) - 0.5 * g * (t - 0.35) ** 2
            return -0.07 * s * math.sin(math.pi * min(1.0, (t - 0.95) / 0.35))

        antes = [de_produccion(k / fps) for k in range(0, 57)]   # los 56 cuadros que posa producción
        saltos = [abs(b - a) for a, b in zip(antes, antes[1:])]
        self.assertEqual(saltos.index(max(saltos)), 10)           # del cuadro 10 al 11 del tiro: el despegue
        self.assertGreater(max(saltos), 2.2 * v0 / fps)           # más del doble de lo que da la velocidad del brinco
        viene = -0.031 * s                                        # la altura con que llega de la espera, meciendo el balón
        cuadros = [Q.suspension(k / fps, s, l1, l2, g, viene) for k in range(0, 57)]
        altos = [c["alto"] for c in cuadros]
        self.assertLess(max(abs(b - a) for a, b in zip(altos, altos[1:])), v0 / fps * 1.001)    # nunca más aprisa que al dejar el piso
        self.assertEqual(M.escalones([100 * abs(b - a) / s for a, b in zip(altos, altos[1:])]), (0.0, None))
        self.assertAlmostEqual(altos[0], viene, places=9)         # arranca a la altura con que venía
        self.assertAlmostEqual(altos[-1], 0.0, places=6)          # y termina de pie
        self.assertAlmostEqual(Q.suspension(despega + aire / 2, s, l1, l2, g)["alto"], Q.DESPEGA * s + g * aire * aire / 8, places=9)
        self.assertAlmostEqual(Q.suspension(0.0, s, l1, l2, g)["alto"], 0.0, places=9)          # sin espera, arranca de pie
        rodillas = [c["rodilla"] for c in cuadros]
        self.assertLess(max(abs(b - a) for a, b in zip(rodillas, rodillas[1:])), 35.0)          # antes, 58 grados en un cuadro
        self.assertGreater(max(rodillas), 60.0)                   # se agacha de verdad para empujar

        def pie(c: dict) -> tuple:                                # el tobillo respecto a su cadera: (al frente, abajo)
            p, r = math.radians(c["pierna"]), math.radians(c["rodilla"])
            return l1 * math.sin(p) + l2 * math.sin(p - r), l1 * math.cos(p) + l2 * math.cos(p - r)

        rumbos = [math.degrees(math.atan2(*pie(c))) for c in cuadros]
        self.assertEqual(M.escalones([abs(b - a) for a, b in zip(rumbos, rumbos[1:])]), (0.0, None))          # PIERNA_A_BRINCOS
        for k, c in enumerate(cuadros):
            self.assertEqual(c["en_el_aire"], despega <= k / fps <= despega + aire)
            if not c["en_el_aire"]:                               # en el piso: ni flota ni se hunde, y a lo más de puntas
                self.assertAlmostEqual(pie(c)[1], l1 + l2 + c["alto"] - c["talon"], places=6)
                self.assertLessEqual(c["talon"], Q.PUNTA * s + 1e-9)
        self.assertLess(cuadros[-1]["talon"], 0.001 * s)          # al final, de pie con el pie plano (menos de medio milímetro real)
        self.assertLess(cuadros[-1]["rodilla"], 8.0)
        fuente = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        tiro = fuente.split("\ndef _tiro_en_suspension(")[1].split("\ndef ")[0]
        self.assertIn("piernas_lab3d.suspension(", tiro)
        self.assertIn("P._curva(", tiro)                          # los brazos, por una curva que pasa por sus claves, sin cortes
        self.assertIn("return f0 + int(0.62 * fps)", tiro)        # regresa lo mismo que producción
        self.assertIn("P.tirar_canasta = _tiro_en_suspension", fuente)
        produccion = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")         # producción no cambia
        self.assertIn("            z = p.alto_cadera - 0.18 * p.s * k\n", produccion)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("piernas_lab3d.suspension", "_tiro_en_suspension"):
            self.assertIn(mencion, calidad)

    def test_los_brazos_del_tiro_arrancan_desde_quietos(self):
        """29 dic, tiro de básquetbol (120), medido cuadro a cuadro con el tiro en suspensión ya puesto: la espera deja los
        brazos quietos y el tiro los ponía a girar 4.7 grados por cuadro desde su primer cuadro (la mano pasaba de 1 mm a
        56 por cuadro), porque `personaje3d._curva` sale de su primera clave con la velocidad de todo el tramo. En el
        laboratorio el primer tramo se recorre con `lab3d.desde_quieto`: arranca sin velocidad y entrega el tramo
        siguiente a la velocidad de siempre, sin mover la hora en que suelta el balón."""
        fps, tramo = 30, 0.2
        self.assertEqual(lab3d.desde_quieto(0.0, tramo), 0.0)
        self.assertAlmostEqual(lab3d.desde_quieto(tramo, tramo), tramo, places=12)
        self.assertEqual(lab3d.desde_quieto(0.5, tramo), 0.5)             # pasado el tramo, la hora de siempre
        self.assertEqual(lab3d.desde_quieto(-0.1, tramo), 0.0)            # antes de arrancar, quieto en la primera clave
        horas = [lab3d.desde_quieto(k / fps, tramo) for k in range(0, 13)]
        avances = [b - a for a, b in zip(horas, horas[1:])]
        self.assertTrue(all(a > 0 for a in avances))                      # nunca se regresa ni se detiene
        self.assertLess(avances[0], 0.35 / fps)                           # el primer cuadro, a un tercio de la velocidad de siempre
        self.assertLess(max(avances), 4 / 3 / fps + 1e-9)                 # y nunca más de un tercio más aprisa
        d = 1e-5
        self.assertAlmostEqual((lab3d.desde_quieto(d, tramo) - lab3d.desde_quieto(0.0, tramo)) / d, 0.0, places=3)      # sale sin velocidad
        self.assertAlmostEqual((lab3d.desde_quieto(tramo, tramo) - lab3d.desde_quieto(tramo - d, tramo)) / d, 1.0, places=3)   # y entrega a la de siempre
        self.assertEqual(lab3d.desde_quieto(0.1, 0.0), 0.1)               # sin tramo no hay nada que suavizar
        fuente = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        tiro = fuente.split("\ndef _tiro_en_suspension(")[1].split("\ndef ")[0]
        self.assertIn("P._curva(claves, lab3d.desde_quieto(t, TIRO[0][0]))", tiro)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("lab3d.desde_quieto", calidad)

    def test_la_zancada_no_brinca_al_cambiar_de_pie(self):
        """29 dic, corredores de atletismo (093 y otras 7 escenas), medido cuadro a cuadro en el muñeco: `personaje3d.paso`
        saca la altura de la cadera de la pierna que va hacia atrás hasta la zancada máxima y de la de adelante después, y
        las dos cuentas no coinciden (la rodilla doblada acorta más a la de atrás). En cada paso la raíz subía de golpe: de
        1.972 a 2.121 en un cuadro (6.5 cm reales), después de hundirse 8.4 cm en los cinco cuadros de antes; y en ese
        mismo cuadro los pies giraban de 8 a 64 grados y de -16 a 8, porque el pie plano se le daba a la pierna que va en
        el aire y no a la de apoyo. En el laboratorio la altura sale de una sola cuenta (`piernas_lab3d.zancada`): la
        cadera va pareja, el pie de adelante cae plano, el de atrás empuja de puntas y ninguno cambia de golpe."""
        from sports import manos_lab3d as M
        from sports import piernas_lab3d as Q
        s = 2.3
        l1, l2 = 0.44 * s, 0.43 * s

        def de_produccion(fase: float, amp: float, corre: bool) -> dict:      # `personaje3d.paso`, antes de `_no_hundir`
            sn, cs = math.sin(fase), math.cos(fase)
            g = math.degrees(amp)
            k0 = 14.0 if corre else 6.0
            flex = (95.0 if corre else 45.0) * min(1.15, amp / (0.55 if corre else 0.3))
            th = amp * sn if cs < 0 else -amp * sn
            z = l1 * math.cos(th) + l2 * math.cos(th - math.radians(k0)) + 0.07 * s
            if corre:
                z += 0.07 * s * min(1.0, amp / 0.55) * abs(sn) ** 3
            pl, pr = g * sn, -g * sn
            rl, rr = k0 + flex * max(0.0, cs) ** 1.2, k0 + flex * max(0.0, -cs) ** 1.2
            apoyo_l = 1.0 if cs > 0 else 0.0
            return {"alto": z, "pierna_l": pl, "pierna_r": pr, "rodilla_l": rl, "rodilla_r": rr,
                    "tobillo_l": apoyo_l * (rl - pl) + (1 - apoyo_l) * 8, "tobillo_r": (1 - apoyo_l) * (rr - pr) + apoyo_l * 8}

        amp, d = 0.557, 1e-6                                      # la zancada medida en 093: 31.9 grados
        antes, despues = de_produccion(1.5 * math.pi - d, amp, True), de_produccion(1.5 * math.pi + d, amp, True)
        self.assertAlmostEqual(despues["alto"] - antes["alto"], 2 * l2 * math.sin(amp) * math.sin(math.radians(14)), places=4)
        self.assertGreater((despues["alto"] - antes["alto"]) / s, 0.10)       # 10 centésimas de su alto en un instante
        self.assertGreater(despues["tobillo_l"] - antes["tobillo_l"], 35.0)   # y los dos pies giran de golpe
        self.assertGreater(despues["tobillo_r"] - antes["tobillo_r"], 20.0)

        def suela(z: dict, lado: str) -> list:                    # sobre el piso: la punta, el medio y el talón de ese pie
            p, k, t = (math.radians(z[f"{n}_{lado}"]) for n in ("pierna", "rodilla", "tobillo"))
            tobillo = z["alto"] - Q.CADERA * s - l1 * math.cos(p) - l2 * math.cos(p - k)
            b = p - k + t                                         # lo que el pie levanta la punta
            return [tobillo + a * s * math.sin(b) - Q.TOBILLO * s * math.cos(b) for a in Q.SUELA]

        self.assertEqual(Q.SUELA, (0.15, 0.05, -0.04))            # los puntos que cuida `personaje3d._no_hundir`
        medio = math.radians(0.5)
        for amp, corre in ((0.557, True), (0.31, True), (0.3, False), (0.15, False), (0.08, False)):
            fino = [Q.zancada(k * medio, amp, corre, s, l1, l2) for k in range(0, 1441)]          # dos ciclos, de medio grado en medio grado
            for a, b in zip(fino, fino[1:]):
                self.assertLess(abs(b["alto"] - a["alto"]), 0.003 * s, (amp, corre))
                for n in ("pierna", "rodilla", "tobillo"):
                    for lado in "lr":
                        self.assertLess(abs(b[f"{n}_{lado}"] - a[f"{n}_{lado}"]), 2.0, (amp, corre, n, lado))
            for k, z in enumerate(fino):                          # ningún pie bajo el piso, y piernas y rodillas como en producción
                self.assertGreater(min(suela(z, "l") + suela(z, "r")), -1e-6 * s, (amp, corre, k))
                era = de_produccion(k * medio, amp, corre)
                for n in ("pierna_l", "pierna_r", "rodilla_l", "rodilla_r"):
                    self.assertAlmostEqual(z[n], era[n], places=9)
            de_frente = Q.zancada(math.pi, amp, corre, s, l1, l2)             # a medio apoyo de la izquierda: plana en el piso
            for alto in suela(de_frente, "l"):
                self.assertAlmostEqual(alto, 0.0, places=9)
            for inicio in (0.0, 0.11, 0.2):                       # a 30 cuadros por segundo, desde distintos puntos del ciclo
                avance = math.radians(18.0 if corre else 11.0)
                altos = [Q.zancada(inicio + k * avance, amp, corre, s, l1, l2)["alto"] for k in range(0, 61)]
                pasos = [100 * abs(b - a) / s for a, b in zip(altos, altos[1:])]
                self.assertEqual(M.escalones(pasos), (0.0, None), (amp, corre, inicio))
                self.assertLess(max(pasos), 1.0, (amp, corre, inicio))        # ni una centésima de su alto por cuadro: antes, 6.5
        deja = Q.zancada(1.5 * math.pi - 1e-9, 0.557, True, s, l1, l2)        # la izquierda termina de empujar y la derecha va a caer
        vuelo = 0.07 * s
        self.assertAlmostEqual(min(suela(deja, "r")), vuelo, places=6)        # las dos van igual de arriba a medio vuelo:
        self.assertAlmostEqual(min(suela(deja, "l")), vuelo, places=6)        # la de adelante plana y la de atrás de puntas
        cae = suela(deja, "r")
        self.assertAlmostEqual(max(cae) - min(cae), 0.0, places=6)            # plana
        empuja = suela(deja, "l")
        self.assertGreater(empuja[2] - empuja[0], 0.1 * s)                    # el talón, bien arriba de la punta
        doble = Q.zancada(1.5 * math.pi - 1e-9, 0.3, False, s, l1, l2)        # caminando, en el doble apoyo: los dos pies en el piso
        self.assertAlmostEqual(min(suela(doble, "r")), 0.0, places=6)
        self.assertAlmostEqual(min(suela(doble, "l")), 0.0, places=6)
        fuente = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        pareja = fuente.split("\ndef _a_zancada_pareja(")[1].split("\ndef ")[0]
        self.assertIn("piernas_lab3d.zancada(fase, amp, corre, p.s, p.muslo_l, p.pierna_l)", pareja)
        self.assertIn("\nP.paso = _a_zancada_pareja(P.paso)\n", fuente)
        self.assertLess(fuente.index("\nP.paso = _a_zancada_pareja(P.paso)\n"), fuente.index('\nfor _jugada in ("parado", "correr", "paso", '))
        produccion = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")         # producción no cambia
        self.assertIn("    th = amp * sn if cs < 0 else -amp * sn            # la pierna que va hacia atrás es la de apoyo\n", produccion)
        self.assertIn("    rl, rr = k0 + flex * max(0.0, cs) ** 1.2, k0 + flex * max(0.0, -cs) ** 1.2\n", produccion)
        self.assertIn("    apoyo_l = 1.0 if cs > 0 else 0.0\n", produccion)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("piernas_lab3d.zancada", "_a_zancada_pareja"):
            self.assertIn(mencion, calidad)

    def test_quien_avienta_la_pelota_no_frena_en_seco(self):
        """29 dic, el beisbolista que avienta la pelota y la atrapa (136 y otras 6 escenas), medido cuadro a cuadro en el
        muñeco: `personaje3d.lanzar_y_atrapar` supone que ya venía jugando con ella y abre la escena un cuadro después de
        una atrapada que no se vio, así que en los cuadros 2 a 5 la mano bajaba 1.8 cm reales, subía 4.6 y se quedaba
        quieta de golpe (BRAZO_A_BRINCOS). Y en cada vuelta la mano frenaba en seco dos veces: al soltar la pelota (subía
        6.7 centésimas de su alto en un cuadro y en el siguiente ya venía de regreso) y al terminar de ceder al atraparla
        (2.5 centésimas y, al siguiente, nada). En el laboratorio la mano sigue subiendo mientras frena, regresa a su
        sitio antes de que la pelota caiga, cede al atraparla y vuelve poco a poco (`manos_lab3d.avienta`), y la cabeza
        sigue a la pelota sin arrancar ni parar de golpe (`manos_lab3d.suavizada`)."""
        from sports import manos_lab3d as M
        fps, aire, f0 = 30, 15, 1
        sueltas = [-15, 15, 45, 75, 105, 135]                     # como las arma producción: la de antes de abrir y una por segundo

        def suave(x):
            x = max(0.0, min(1.0, x))
            return x * x * (3 - 2 * x)

        def de_produccion(f: int) -> tuple:                       # `mano_dz` de `personaje3d.lanzar_y_atrapar`, por el alto del muñeco
            k = max(i for i, t in enumerate(sueltas) if t <= f)
            d, falta = (f - sueltas[k]) / fps, (sueltas[k + 1] - f) / fps
            if falta <= 0.22:
                w = 1 - falta / 0.22
                if w < 0.5:
                    return -0.07 * suave(w / 0.5), suave(w / 0.5)
                return -0.07 + 0.13 * ((w - 0.5) / 0.5) ** 2, 1 - ((w - 0.5) / 0.5) ** 2
            if d < 0.18:
                return 0.06 * (1 - suave(d / 0.18)), 0.0
            if aire / fps <= d < aire / fps + 0.16:
                return -0.05 * math.sin(math.pi * (d - aire / fps) / 0.16), 0.0
            return 0.0, 0.0

        def del_laboratorio(f: int) -> tuple:
            k = max(i for i, t in enumerate(sueltas) if t <= f)
            return M.avienta((f - sueltas[k]) / fps, (sueltas[k + 1] - f) / fps, aire / fps, vista=sueltas[k] + aire >= f0)

        era = [de_produccion(f)[0] for f in range(f0, 76)]
        for medido, alto in zip((-0.0304, -0.0483, -0.0462, -0.0250, 0.0, 0.0), era):          # abre a media atrapada
            self.assertAlmostEqual(alto, medido, places=4)
        pasos = [b - a for a, b in zip(era, era[1:])]
        suelta = 15 - f0                                          # el índice del cuadro en que la suelta
        self.assertGreater(pasos[suelta - 1], 0.06)               # sube 6.7 centésimas en el último cuadro del impulso
        self.assertLess(pasos[suelta], 0.0)                       # y al siguiente ya viene de regreso: frenó en seco
        atrapa = 30 - f0
        self.assertGreater(pasos[atrapa + 4], 0.02)               # termina de ceder a 2.5 centésimas por cuadro
        self.assertEqual(pasos[atrapa + 5], 0.0)                  # y al siguiente, quieta
        ya = [del_laboratorio(f)[0] for f in range(f0, 106)]
        self.assertEqual(ya[:8], [0.0] * 8)                       # abre con la mano en su sitio, hasta que empieza a bajarla
        pasos = [b - a for a, b in zip(ya, ya[1:])]
        self.assertGreater(pasos[suelta - 1], 0.06)               # el impulso es el mismo
        self.assertGreater(pasos[suelta], 0.8 * pasos[suelta - 1])                # y después de soltarla la mano sigue subiendo,
        self.assertGreater(pasos[suelta + 1], 0.02)               # cada cuadro menos,
        self.assertGreater(pasos[suelta + 1], pasos[suelta + 2])
        self.assertLess(abs(pasos[suelta + 3]), 0.012)            # hasta quedar arriba sin velocidad
        self.assertAlmostEqual(max(ya), M.SUELTA_A + (M.SUELTA_A - M.HONDO) / (0.5 * M.BAJA_ANTES) * M.FRENA, places=2)
        self.assertLess(max(ya), 0.17)                            # la mano no pasa del pecho
        self.assertAlmostEqual(min(ya), -0.07, places=2)
        for f in range(15, 91, 30):                               # cuando la pelota cae, la mano ya está en su sitio y quieta
            self.assertEqual(ya[f + aire - 1 - f0], 0.0)
            self.assertEqual(ya[f + aire - f0], 0.0)
            cede = pasos[f + aire - f0:f + aire - f0 + 8]         # cede de golpe (el golpe de la pelota) y regresa poco a poco
            self.assertLess(cede[0], -0.025)
            self.assertAlmostEqual(min(ya[f + aire - f0:f + aire - f0 + 9]), -M.CEDE, places=2)
            self.assertLess(max(cede), 0.014)                     # antes regresaba a 0.025 por cuadro y se quedaba quieta de golpe
            self.assertLess(cede[-1], 0.007)                      # llega a su sitio ya casi sin velocidad,
            self.assertLess(abs(ya[f + aire - f0 + 8]), 0.001)    # justo cuando empieza a bajarla para aventarla otra vez
        self.assertLess(max(abs(b - a) for a, b in zip(pasos, pasos[1:])), 0.034)         # lo más que cambia la velocidad de un cuadro al siguiente
        antes = [b - a for a, b in zip(era, era[1:])]
        self.assertGreater(max(abs(b - a) for a, b in zip(antes, antes[1:])), 0.07)       # antes, 0.072 al soltarla
        self.assertEqual(M.avienta(0.55, 0.45, 0.5, vista=False), (0.0, 0.0))             # la atrapada que no se vio no se actúa
        self.assertLess(M.avienta(0.55, 0.45, 0.5)[0], -0.02)
        rodillas = [del_laboratorio(f)[1] for f in range(f0, 46)]
        self.assertAlmostEqual(max(rodillas), 1.0, places=1)
        self.assertEqual(rodillas[suelta], 0.0)
        self.assertLess(rodillas[suelta - 1], 0.25)               # antes soltaba con las rodillas todavía a medio estirar (0.51)
        self.assertGreater(de_produccion(14)[1], 0.5)
        sube = [0.0] * 6 + [4 * (n / 15) * (1 - n / 15) for n in range(0, 16)] + [0.0] * 6    # la pelota, vista desde la mano
        lisa = M.suavizada(sube)
        self.assertEqual(len(lisa), len(sube))
        self.assertEqual(M.suavizada([0.3] * 7), [0.3] * 7)       # lo que no cambia, no cambia
        crudo, liso = [abs(b - a) for a, b in zip(sube, sube[1:])], [abs(b - a) for a, b in zip(lisa, lisa[1:])]
        self.assertGreater(crudo[6], 0.24)                        # la cabeza arrancaba a 6.5 grados por cuadro desde quieta
        self.assertLess(liso[4], 0.04)                            # y ahora arranca poco a poco,
        self.assertLess(max(liso), 0.2)
        self.assertLess(max(abs(b - a) for a, b in zip(liso, liso[1:])), 0.08)    # sin cambiar de velocidad de golpe (antes 0.25)
        self.assertAlmostEqual(max(lisa), 0.96, places=1)         # y sigue llegando arriba con la pelota
        fuente = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        lanza = fuente.split("\ndef _lanza_y_atrapa_sin_cortes(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.avienta(", lanza)
        self.assertIn("vista=sueltas[k] + aire >= f0", lanza)
        self.assertIn("manos_lab3d.suavizada(", lanza)
        self.assertIn("\nP.lanzar_y_atrapar = _lanza_y_atrapa_sin_cortes\n", fuente)
        produccion = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")         # producción no cambia
        self.assertIn("        if aire / fps <= d < aire / fps + 0.16:                # cede al atraparla\n", produccion)
        self.assertIn("            return 0.06 * s * (1 - suave(d / 0.18)), 0.0\n", produccion)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("manos_lab3d.avienta", "manos_lab3d.suavizada", "_lanza_y_atrapa_sin_cortes"):
            self.assertIn(mencion, calidad)

    def test_el_portero_despega_y_cae_sin_brincos(self):
        """29 dic, portero del tiro libre de 082, medido cuadro a cuadro en el muñeco: al despegar, la cadera subía 26 cm
        del mundo en un cuadro (la velocidad del brinco da 24), las rodillas pasaban de 69 grados a rectas, las piernas
        se cerraban 5.2 grados (PIERNA_A_BRINCOS) y los pies bajaban 11 cm; al caer, la cadera bajaba 37 cm en un cuadro
        y las rodillas se doblaban 61 grados. La altura del brinco ya no se corta (`piernas_lab3d.brinco`: empujón, vuelo
        y frenada con la misma velocidad al dejar el piso y al volver a tocarlo) y las piernas van de plantadas a la pose
        del aire y de regreso poco a poco (`piernas_lab3d.atajada`), sin que los pies resbalen mientras empuja."""
        from sports import manos_lab3d as M
        from sports import piernas_lab3d as Q
        s, fps, g, t_v = 2.266, 30, 9.81 * 2.3, 1.4
        aire = Q.AIRE
        l1, l2 = 0.44 * s, 0.43 * s
        v0 = 0.5 * g * aire
        self.assertTrue(0.5 <= aire <= 0.7 and 0.1 <= Q.EMPUJE <= 0.25 and 20.0 <= Q.RODILLA_AL_DESPEGAR <= 30.0)
        fino = [Q.brinco(-0.4 + k / 3000, aire, g, 0.1) for k in range(int(1.6 * 3000))]
        self.assertLess(max(abs(b - a) for a, b in zip(fino, fino[1:])), v0 / 3000 * 1.001)     # nunca va más aprisa que al dejar el piso
        self.assertAlmostEqual(Q.brinco(0.0, aire, g, 0.1), 0.1, places=9)                      # deja el piso a esa altura
        self.assertAlmostEqual(Q.brinco(aire, aire, g, 0.1), 0.1, places=9)                     # y ahí lo vuelve a tocar
        self.assertAlmostEqual(Q.brinco(aire / 2, aire, g, 0.1), 0.1 + g * aire * aire / 8, places=9)
        fondo = 0.1 - 0.5 * v0 * Q.EMPUJE
        for t in (-Q.EMPUJE, -1.0, aire + Q.EMPUJE, aire + 2.0):
            self.assertAlmostEqual(Q.brinco(t, aire, g, 0.1), fondo, places=9)
        d = 1e-5
        for t, v in ((0.0, v0), (aire, -v0), (-Q.EMPUJE, 0.0), (aire + Q.EMPUJE, 0.0)):         # la velocidad no se corta
            antes = (Q.brinco(t, aire, g, 0.1) - Q.brinco(t - d, aire, g, 0.1)) / d
            despues = (Q.brinco(t + d, aire, g, 0.1) - Q.brinco(t, aire, g, 0.1)) / d
            self.assertAlmostEqual(antes, v, delta=0.01 * v0)
            self.assertAlmostEqual(despues, v, delta=0.01 * v0)
        # la atajada entera, cuadro a cuadro, como la mide el control
        tiempos = [k / fps - t_v for k in range(int((t_v + aire + 1.2) * fps))]
        cuadros = [Q.atajada(t, t_v, s, l1, l2, g) for t in tiempos]
        altos = [c["alto"] for c in cuadros]
        self.assertLess(max(abs(b - a) for a, b in zip(altos, altos[1:])), v0 / fps * 1.001)    # la cadera no brinca
        self.assertLess(min(altos), -Q.LISTO * s)                   # se agacha más que cuando espera, para empujar
        self.assertAlmostEqual(altos[-1], -Q.FINAL * s, places=6)   # y termina de pie

        def pie(c: dict, lado: str) -> tuple:                       # el tobillo respecto a su cadera: (hacia su lado, al frente, abajo)
            p, r, b = (math.radians(c[lado][n]) for n in ("pierna", "rodilla", "abre"))
            plano = l1 * math.cos(p) + l2 * math.cos(p - r)
            return plano * math.sin(b), l1 * math.sin(p) + l2 * math.sin(p - r), plano * math.cos(b)

        def angulo(u: tuple, v: tuple) -> float:
            n = math.sqrt(sum(x * x for x in u)) * math.sqrt(sum(x * x for x in v))
            return math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(u, v)) / n))))

        for lado, sx in (("l", 1), ("r", -1)):
            rumbos = [pie(c, lado) for c in cuadros]
            self.assertEqual(M.escalones([angulo(u, v) for u, v in zip(rumbos, rumbos[1:])]), (0.0, None))      # PIERNA_A_BRINCOS
            rodillas = [c[lado]["rodilla"] for c in cuadros]
            self.assertLess(max(abs(b - a) for a, b in zip(rodillas, rodillas[1:])), 35.0)      # antes 69 y 61 grados en un cuadro
            quieto = None
            for t, c in zip(tiempos, cuadros):
                if 0.0 <= t <= aire:
                    self.assertTrue(c["en_el_aire"])
                    continue
                self.assertFalse(c["en_el_aire"])
                afuera, _, abajo = pie(c, lado)
                self.assertAlmostEqual(abajo, l1 + l2 + c["alto"] - c[lado]["talon"], places=6)     # en el piso: ni flota ni se hunde
                self.assertLessEqual(c[lado]["talon"], Q.PUNTA * s + 1e-9)                          # a lo más, de puntas
                if -Q.EMPUJE - Q.BAJA <= t < 0.0 and c[lado]["talon"] == 0.0:                       # se agacha y empuja sin resbalar
                    donde = c["corre"] + sx * (Q.SEPARA * s + afuera)
                    quieto = donde if quieto is None else quieto
                    self.assertAlmostEqual(donde, quieto, places=6)
            self.assertIsNotNone(quieto)
        deja = Q.atajada(-1e-9, t_v, s, l1, l2, g)                              # el instante en que deja el piso: de puntas,
        self.assertGreater(deja["r"]["talon"], deja["l"]["talon"])              # y más la pierna de atrás, que es la que empuja
        self.assertGreater(deja["l"]["talon"], 0.03 * s)
        vuela = Q.atajada(0.0, t_v, s, l1, l2, g)                               # y sigue en el aire con esa misma pose
        for lado in "lr":
            for n in ("pierna", "rodilla", "tobillo", "abre"):
                self.assertAlmostEqual(vuela[lado][n], deja[lado][n], places=4)
        self.assertAlmostEqual(cuadros[-1]["corre"], Q.CORRE, places=6)         # se fue hacia el balón lo que se iba
        for t, c in zip(tiempos, cuadros):                                      # de puntas solo al empujar y al caer: cuando espera y
            if t < -Q.EMPUJE or t > aire + Q.EMPUJE:                            # cuando ya se enderezó, los pies van planos (al final
                for lado in "lr":                                               # quedaba con las rodillas a 24 grados y los talones arriba)
                    self.assertEqual(c[lado]["talon"], 0.0, (t, lado))
        self.assertLess(cuadros[-1]["l"]["rodilla"], 15.0)
        futbol = (ROOT / "sports/futbol_lab3d.py").read_text(encoding="utf-8")
        portero = futbol.split("\ndef _portero(")[1].split("\ndef ")[0]
        self.assertIn("piernas_lab3d.atajada(", portero)
        self.assertNotIn("_piernas_plantadas", portero)
        self.assertNotIn("abs(t + 0.1) / 0.1", portero)             # la bajada y la subida de antes, a saltos
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("piernas_lab3d.brinco", "piernas_lab3d.atajada"):
            self.assertIn(mencion, calidad)

    def test_el_tiro_cuenta_lo_que_dice_la_voz(self):
        plan = {"lugar": "estadio", "accion": "patear", "porteria": True, "idx": 0}
        m = lab3d.momentos(plan, 6.0)
        self.assertEqual(sorted(m, key=m.get), ["saque", "contacto", "gol", "linea", "red", "festejo"])
        ev = lab3d.eventos(plan, "futbol", 6.0)
        self.assertEqual([e[0] for e in ev], ["patada", "red", "publico"])
        self.assertEqual((ev[0][1], ev[1][1]), (m["contacto"], m["red"]))        # el sonido cae en su cuadro
        for dur in (1.5, 2.5, 3.2, 4.0, 5.0, 8.0):
            for idx in (0, 2):
                self.assertTrue(all(t <= dur for t in lab3d.momentos({**plan, "idx": idx}, dur).values()), dur)
        self.assertNotIn("gol", lab3d.momentos({**plan, "cifra": {"valor": "3"}}, 6.0))      # con cifra manda el número
        self.assertEqual([e[0] for e in lab3d.eventos({**plan, "porteria": "sin_red"}, "futbol", 6.0)], ["patada", "publico"])
        self.assertIsNone(lab3d.eventos({"lugar": "hielo", "accion": "patinar"}, "hockey", 5.0))

    def test_un_lugar_sin_set_no_saca_la_jugada_vieja_de_futbol(self):
        self.assertTrue(lab3d.es_tiro({"lugar": "museo"}, "futbol"))            # el parque ya tiene su set (29 dic)
        for plan, dep in (({"lugar": "parque"}, "futbol"), ({"lugar": "museo"}, "beisbol"), ({"lugar": "imprenta"}, "futbol"), ({"lugar": "pregunta"}, "futbol"), ({}, "futbol"),
                          ({"lugar": "estadio", "accion": "senalar"}, "futbol")):
            self.assertFalse(lab3d.es_tiro(plan, dep), plan)

    def test_si_la_voz_dice_esquina_se_cobra_de_esquina(self):
        d = {"lugar": "estadio", "accion": "patear", "porteria": True}
        self.assertEqual(lab3d.plan_3d({"dibujo": d, "narration_es": "Pateó un tiro de esquina."}, 0, "futbol")["desde"], "esquina")
        self.assertNotEqual(lab3d.plan_3d({"dibujo": d, "narration_es": "Pateó un penal."}, 0, "futbol").get("desde"), "esquina")
        self.assertEqual(lab3d.faltantes(d, "futbol"), [])

    def test_el_credito_nombra_a_todos_los_actores(self):
        """CC-BY 4.0: cada actor que sale en un video va en el crédito de la descripción."""
        src = (ROOT / "sports" / "config.py").read_text(encoding="utf-8")
        siempre, lab = src.split('CREDITO_3D = "')[1:]
        self.assertIn("Rain", siempre.split('"')[0])
        for actor in {d["actor"] for d in _constantes("reparto_lab3d.py", "REPARTO")[0].values()}:
            self.assertIn(actor.capitalize(), lab.split('"')[0])

    def test_los_personajes_se_bajan_una_vez_y_sin_ellos_no_hay_video(self):
        """24 dic: 17 máquinas bajaron a Rain y Snow a la vez, varias fallaron y el portero cambiaba al muñeco viejo a media escena."""
        txt = (FLUJOS / "sports-prueba-3d.yml").read_text(encoding="utf-8")
        trabajos = dict(re.findall(r"^  (\w+):\n(.*?)(?=^  \w+:\n|\Z)", txt.split("\njobs:\n", 1)[1], re.S | re.M))
        self.assertIn("python3 -m sports.actores", trabajos["actores"])
        self.assertNotIn("actions/cache", trabajos["tresd"])
        self.assertIn("name: actores-prueba", trabajos["tresd"])
        self.assertIn("needs.actores.result == 'success'", trabajos["tresd"])
        self.assertIn("needs.tresd.result == 'success'", trabajos["montar"])

    def test_un_personaje_que_no_baja_es_un_error(self):
        from sports import actores
        with tempfile.TemporaryDirectory() as d, mock.patch.object(actores, "CACHE", Path(d)), \
                mock.patch.object(actores.subprocess, "run", side_effect=OSError("sin red")), mock.patch("builtins.print"):
            with self.assertRaises(SystemExit) as e:
                actores.main()
            self.assertIn("ACTOR_FALTA", str(e.exception))
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_los_modelos_nuevos_cuentan_como_listos(self):
        """Cada objeto de modelos_lab3d y utiles_lab3d está en OBJETOS y tiene sus dos tamaños: si falta uno, la escena sale sin él."""
        for archivo in ("modelos_lab3d.py", "utiles_lab3d.py"):
            nombres, chico, grande = _constantes(archivo, "OBJETOS", "CHICO", "GRANDE")
            self.assertLessEqual(nombres, lab3d.OBJETOS)
            self.assertEqual(nombres, set(chico))
            self.assertEqual(nombres, set(grande))
            for n in nombres:
                self.assertNotIn(n, lab3d.PARECIDOS)
                self.assertEqual(lab3d.faltantes({"lugar": "pregunta", "accion": "pensar", "objeto": n}, "general"), [])

    def test_la_playa_es_un_lugar_con_su_red(self):
        plan = {"lugar": "playa", "accion": "senalar", "cifra": {"valor": "1996"}}
        self.assertEqual(lab3d.faltantes(plan, "voleibol"), [])
        self.assertEqual(lab3d.deporte_de(plan, "voleibol"), "voleibol")

    def test_lo_que_solo_tiene_el_2d_no_cae_en_la_jugada_vieja(self):
        """El 26 dic, los balones de cada Mundial sacaban la portería chica o tiraban Blender (sin «numero»)."""
        for obj in ("balon_1930", "medalla_1968", "banderitas"):
            plan = {"lugar": "objeto", "objeto": obj}
            self.assertIn(lab3d.parecido(plan)["objeto"], lab3d.OBJETOS)
            self.assertIn(f"objeto {obj}", lab3d.faltantes(plan, "futbol"))      # sigue pendiente en el medidor
        self.assertEqual(lab3d.parecido({"objeto": "playera_ARG-1986-azul"})["tela_playera"]["color"], "#2450ae")

    def test_las_jugadas_con_nombre_se_actuan(self):
        """31 dic: el 3D cambiaba la Cuauhtemiña, la Panenka y la chilena por una patada cualquiera (118, 129 y 149)."""
        for accion in lab3d.CON_NOMBRE:
            plan = {"lugar": "estadio", "accion": accion, "porteria": True}
            self.assertEqual(lab3d.parecido(plan)["accion"], accion)
            self.assertEqual(lab3d.faltantes(plan, "futbol"), [])
            self.assertEqual(lab3d.parecido({**plan, "lugar": "playa"})["accion"], "patear")
            for dur in (3.0, 4.2, 5.6, 7.5):
                n = int(dur * 30)
                reloj, corte = lab3d.reloj_jugada(accion, n, 30)
                self.assertEqual(sorted(reloj), list(range(1, n + 1)))
                tramo = [reloj[f] for f in range(1, min(corte, n + 1))]
                self.assertEqual(tramo, sorted(tramo))                       # el tiempo de la jugada nunca va hacia atrás
                ev = lab3d.eventos(plan, "futbol", dur)
                self.assertTrue(ev and all(0 <= t < dur for _, t, _ in ev), (accion, dur, ev))
        self.assertEqual(lab3d.faltantes({"lugar": "estadio", "accion": "cuauhtemina", "rival": "KOR"}, "futbol"), [])
        self.assertEqual(lab3d.parecido({"lugar": "estadio", "accion": "rabona"})["accion"], "patear")
        self.assertIn("acción rabona", lab3d.faltantes({"lugar": "estadio", "accion": "rabona"}, "futbol"))
        self.assertNotIn("red", [e[0] for e in lab3d.eventos({"lugar": "estadio", "accion": "panenka", "porteria": "sin_red"}, "futbol", 5.6)])

    def test_el_hielo_muestra_de_que_habla_la_voz(self):
        """31 dic, 166: señalaba el aire, empujaba nieve y el disco negro salía contra la tribuna oscura."""
        for dibujo, voz, aparato in (({"lugar": "hielo", "accion": "senalar"}, "Sin pintura se vería el concreto gris.", "concreto"),
                                     ({"lugar": "hielo", "accion": "trabajar"}, "Encima le rocían pintura blanca.", "pintura"),
                                     ({"lugar": "hielo", "accion": "trabajar"}, "Limpian el hielo otra vez.", None),
                                     ({"lugar": "objeto", "objeto": "disco"}, "Un disco negro se ve bien sobre hielo blanco.", "contraste"),
                                     ({"lugar": "objeto", "objeto": "disco"}, "El disco pesa 170 gramos.", None)):
            plan = lab3d.plan_3d({"narration_es": voz, "dibujo": dibujo}, 1, "hockey", "x")
            self.assertEqual(plan.get("aparato"), aparato, voz)
        self.assertEqual(lab3d.faltantes({"lugar": "hielo", "accion": "maquina"}, "hockey"), [])
        self.assertIn("acción maquina", lab3d.faltantes({"lugar": "estadio", "accion": "maquina"}, "futbol"))

    def test_personas_y_equipos_reales_del_26_de_diciembre(self):
        """La persona y el uniforme salen de las mismas fichas del 2D; lo que el 3D no sabe vestir sigue pendiente."""
        f = lab3d.fichas({"lugar": "pista", "persona": "obadele-thompson"})
        self.assertEqual((f["prota"]["pelo"], f["prota"]["uniforme"]["tipo"]), ("rapado", "tirantes"))
        self.assertEqual(lab3d.faltantes({"lugar": "pista", "accion": "correr", "persona": "obadele-thompson"}, "atletismo"), [])
        juntos = {"lugar": "estadio", "accion": "juntos", "equipo": "ARG", "rival": "GER-1982", "marcador": ["ARG", "GER", 1, 3]}
        self.assertEqual(lab3d.faltantes(juntos, "futbol"), [])
        self.assertEqual(lab3d.fichas(juntos)["rival"][0]["uniforme"]["nombre"], "Alemania Federal, 1982")
        for plan, falta in (({"accion": "juntos", "rival": "49ers-2005"}, "gorro casco_americano"),
                            ({"accion": "patear", "rival": "GER-1982"}, "campo rival"), ({"persona": "nadie"}, "campo persona")):
            self.assertIn(falta, lab3d.faltantes({"lugar": "estadio", **plan}, "futbol"))

    def test_cada_ficha_que_el_medidor_da_por_lista_se_puede_vestir(self):
        """Los nombres que acepta el medidor existen en el código que esculpe el pelo y el gorro."""
        src = (ROOT / "sports" / "fichas_lab3d.py").read_text(encoding="utf-8")
        for nombre in (lab3d.PEINADOS | lab3d.GORROS | lab3d.VESTIDOS) - {"", "playera", "corto"}:
            self.assertIn(f'"{nombre}"', src)

    def test_el_protagonista_es_el_mismo_en_todo_el_short(self):
        guion = {"slug": "x", "deporte": "futbol", "scenes": [
            {"dibujo": {"lugar": "pregunta", "accion": "pensar", "objeto": "balon_cafe", "equipo": "ARG-1958-amarilla"}},
            {"dibujo": {"lugar": "estadio", "accion": "juntos", "rival": "GER-1982"}},
            {"dibujo": {"lugar": "estadio", "accion": "juntos", "equipo": "ARG", "rival": "GER-1982"}}]}
        planes = [lab3d.plan_3d(sc, i, "futbol", "x", lab3d.elenco(guion)[i]) for i, sc in enumerate(guion["scenes"])]
        self.assertEqual([p["fichas"]["prota"]["uniforme"]["color"] for p in planes[:2]], ["#f2c230"] * 2)
        self.assertEqual(planes[2]["fichas"]["prota"]["uniforme"]["nombre"], "Argentina")
        self.assertEqual(planes[1]["balon"], "balon_cafe")

    def test_si_la_voz_habla_del_aparato_del_viento_se_ve(self):
        sc = {"narration_es": "Junto a la pista hay un aparato que mide el viento.", "dibujo": {"lugar": "pista", "accion": "senalar"}}
        self.assertEqual(lab3d.plan_3d(sc, 4, "atletismo")["aparato"], "anemometro")
        self.assertNotIn("aparato", lab3d.plan_3d({**sc, "narration_es": "El viento empuja."}, 4, "atletismo"))

    def test_moto_raqueta_titulo_y_marcador_del_25_de_diciembre(self):
        for plan, dep in (({"lugar": "carretera", "moto": True}, "ciclismo"), ({"lugar": "objeto", "objeto": "raqueta"}, "tenis"),
                          ({"lugar": "diamante", "titulo": "STRUCK"}, "beisbol"),
                          ({"lugar": "estadio", "accion": "senalar", "marcador": ["MEX", "SUI", 1, 2]}, "futbol")):
            self.assertEqual(lab3d.faltantes(plan, dep), [])
        self.assertEqual(lab3d.visual_de_jugada({"tipo": "icono", "dibujo": {"lugar": "diamante", "titulo": "K"}})["valor"], "K")

    def test_el_resultado_va_al_centro_del_marcador(self):
        plan = lab3d.plan_3d({"narration_es": "Suiza ganó.", "dibujo": {"lugar": "estadio", "accion": "senalar", "marcador": ["MEX", "SUI", 1, 2]}}, 4, "futbol")
        self.assertEqual(plan["cifra"]["valor"], "1 - 2")
        self.assertTrue(all(Path(t).exists() for t in plan["telas"]))

    def test_si_la_voz_dice_que_la_moto_se_aparta_se_ve(self):
        def moto(voz):
            return lab3d.plan_3d({"narration_es": voz, "dibujo": {"lugar": "carretera", "moto": True}}, 3, "ciclismo")["moto"]
        self.assertEqual(moto("Cuando faltan tres vueltas, la moto se aparta."), "se aparta")
        self.assertIs(moto("La moto marca el paso."), True)

    def test_cada_sede_con_ficha_tiene_su_telon(self):
        """27 dic: el lugar que nombra la voz es el que se ve; una sede nueva en sedes.json necesita su dibujo en 3D."""
        from sports import sedes_lab3d
        self.assertEqual([k for k in sedes_lab3d.sedes() if not sedes_lab3d.lista(k)], [])
        im = sedes_lab3d.telon("roland-garros")
        self.assertEqual(im.size, (4400, 2244))              # la medida de escena_lab3d.fondo_lab
        self.assertGreater(im.getpixel((2200, 300))[2], 150)       # de día

    def test_la_sede_cuenta_en_el_medidor(self):
        base = {"lugar": "tenis", "accion": "senalar"}
        self.assertEqual(lab3d.faltantes({**base, "sede": "roland-garros"}, "tenis"), [])
        self.assertEqual(lab3d.faltantes({**base, "sede": ""}, "tenis"), [])
        self.assertEqual(lab3d.faltantes({**base, "sede": "no-existe"}, "tenis"), ["sede no-existe"])
        self.assertEqual(lab3d.faltantes({**base, "sede": "azteca"}, "tenis"), ["sede azteca"])       # es de otro lugar

    def test_la_pregunta_se_hace_en_la_cancha_del_short(self):
        """119: la pregunta de Roland Garros salía en una cancha azul de noche."""
        g = {"slug": "x", "deporte": "tenis", "scenes": [
            {"narration_es": "¿De qué son?", "visual": {}, "dibujo": {"lugar": "pregunta", "accion": "pensar"}},
            {"narration_es": "De ladrillo.", "visual": {}, "dibujo": {"lugar": "tenis", "accion": "senalar", "superficie": "arcilla", "sede": "roland-garros"}}]}
        p = lab3d.plan_3d(g["scenes"][0], 0, "tenis", "x", lab3d.elenco(g)[0])
        self.assertEqual((p["sede"], p["superficie"], p["noche"]), ("roland-garros", "arcilla", False))
        g["scenes"].append({"narration_es": "Y en otro.", "visual": {}, "dibujo": {"lugar": "tenis", "accion": "senalar", "superficie": "pasto", "sede": "wimbledon"}})
        # con dos estadios toma el primero: sin ninguno, la pregunta salía en un estadio de noche que no era el de la historia
        self.assertEqual(lab3d.elenco(g)[0]["sede"], "roland-garros")

    def test_la_bandera_de_futbol_va_al_aire_libre_y_de_dia(self):
        """111: «Argelia terminó un día antes» salía en El Molinón, donde Argelia no jugó (lista del 28 dic, 251)."""
        g = {"slug": "x", "deporte": "futbol", "scenes": [
            {"narration_es": "Argelia terminó antes.", "visual": {}, "dibujo": {"lugar": "bandera", "pais": "ALG"}},
            {"narration_es": "Alemania ganó.", "visual": {}, "dibujo": {"lugar": "estadio", "accion": "juntos", "equipo": "GER-1982",
                                                                         "rival": "AUT-1982", "sede": "molinon-1982"}}]}
        bandera = lab3d.elenco(g)[0]
        self.assertNotIn("sede", bandera)
        self.assertIs(bandera["noche"], False)            # el estadio del Short es de día (su ficha): la bandera no sale de noche
        g["deporte"] = "tenis"                            # en otro deporte la bandera sí se ve en la cancha del Short
        g["scenes"][1]["dibujo"] = {"lugar": "tenis", "accion": "senalar", "sede": "roland-garros"}
        self.assertEqual(lab3d.elenco(g)[0]["sede"], "roland-garros")

    def test_el_short_de_1982_es_corto(self):
        """L48: todos salían con el short a la rodilla, que es el de hoy."""
        self.assertEqual([lab3d.short_de_epoca(e) for e in ("GER-1982", "ARG-1986-azul", "GER", "ARG-1958-amarilla", "bulls-1996", None)],
                         ["corto", "corto", None, None, None, None])
        f = lab3d.fichas({"lugar": "estadio", "accion": "juntos", "equipo": "GER-1982", "rival": "AUT-1982"})
        self.assertEqual([q["uniforme"]["short"] for q in (f["prota"], f["suyo"][0], f["rival"][0])], ["corto"] * 3)
        hoy = lab3d.fichas({"lugar": "estadio", "accion": "juntos", "equipo": "ARG", "rival": "GER"})
        self.assertEqual([q["uniforme"].get("short") for q in (hoy["prota"], hoy["rival"][0])], [None, None])
        corto, largo = _constantes("ropa_lab3d.py", "CORTO")[0], _constantes("ropa_lab3d.py", "SHORTS")[0]["futbol"]
        self.assertGreater(corto[0], largo[0])            # el corto acaba más arriba del muslo que el de hoy

    def test_el_brazo_del_muneco_se_abre_sin_escalones(self):
        """29 dic, al revisar la fila 114: el brazo que cuelga daba un brinco de 3 grados de un cuadro al siguiente (2.5 cm
        en la muñeca). El muñeco, para no meter el brazo en su cadera, lo abre de 3 en 3 grados
        (`Personaje._abre_sin_choque`, de producción); con el vaivén de la respiración, el brazo cruzaba la orilla del
        choque y saltaba de un escalón a otro. En el laboratorio el brazo se abre justo hasta donde deja de chocar
        (`manos_lab3d.sin_escalon`), y BRAZO_A_BRINCOS mide en el control que ningún brazo cambie de golpe."""
        from sports import manos_lab3d as M

        def de_tres_en_tres(choca):
            """La búsqueda de producción: el ángulo más cercano al pedido, de 3 en 3 grados, que no choca."""
            def escalon(ab):
                for paso in range(31):
                    otro = ab + 3 * ((paso + 1) // 2) * (1 if paso % 2 else -1)
                    if not choca(otro):
                        return otro
                return ab
            return escalon

        def con_orilla(orilla):                                   # el brazo choca si va más cerrado que `orilla`
            return de_tres_en_tres(lambda ab: ab > orilla)
        self.assertEqual(con_orilla(2.3)(7.0), 1.0)                # producción: del 7 pedido brinca al 1
        self.assertEqual(con_orilla(4.2)(7.0), 4.0)
        self.assertEqual(con_orilla(3.9)(7.0), 1.0)                # y con la orilla 0.3 grados más allá, 3 grados de golpe
        self.assertAlmostEqual(M.sin_escalon(con_orilla(2.3), 7.0), 2.3, delta=0.02)      # aquí: justo donde libra
        self.assertLessEqual(M.sin_escalon(con_orilla(2.3), 7.0), 2.3)                    # y del lado que libra
        self.assertEqual(M.sin_escalon(con_orilla(9.0), 7.0), 7.0)                        # si no choca, lo pedido
        sin = [M.sin_escalon(con_orilla(4.5 - 0.05 * k), 7.0) for k in range(21)]
        con = [con_orilla(4.5 - 0.05 * k)(7.0) for k in range(21)]
        self.assertGreater(max(abs(a - b) for a, b in zip(con, con[1:])), 2.9)            # el escalón que se veía
        self.assertLess(max(abs(a - b) for a, b in zip(sin, sin[1:])), 0.1)               # ya no está
        abierto = de_tres_en_tres(lambda ab: ab < -1.2)            # y si lo que libra es cerrar (el brazo cruzado), también
        self.assertAlmostEqual(M.sin_escalon(abierto, -5.0), -1.2, delta=0.02)
        self.assertGreaterEqual(M.sin_escalon(abierto, -5.0), -1.2)
        # BRAZO_A_BRINCOS: lo que cambia el rumbo del brazo en cada cuadro, en grados
        self.assertTrue(1.0 <= M.ESCALON <= 2.5)
        self.assertEqual(M.escalones([0.1, 0.12, 3.0, 0.1, 0.1]), (3.0, 2))
        self.assertEqual(M.escalones([2.5, 3.0, 3.2, 3.0, 2.4]), (0.0, None))             # un brazo que va aprisa no es un brinco
        self.assertEqual(M.escalones([0.1] * 10), (0.0, None))
        self.assertEqual(M.escalones([0.1, 1.0, 0.1]), (0.0, None))                       # un acento chico tampoco
        self.assertEqual(M.escalones([]), (0.0, None))
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("P.Personaje._abre_sin_choque = ", escena)   # solo en el laboratorio: producción no se toca
        self.assertIn("manos_lab3d.sin_escalon(", escena)
        revisa = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn("BRAZO_A_BRINCOS", revisa)
        self.assertIn("manos_lab3d.escalones(", revisa)
        muneco = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")
        self.assertIn("def _abre_sin_choque(self, sx: int, brazo: float, abre: float, codo: float, inclina: float, ladea: float,", muneco)
        self.assertIn("BRAZO_A_BRINCOS", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_el_brazo_suelto_sale_del_hombro_de_quien_lo_actua(self):
        """Producción pone la muñeca de quien actúa donde la tiene el muñeco. Para la mano que va a un punto (toca, señala,
        agarra, aplaude, lleva algo) eso es lo que se quiere. Para el brazo que va suelto (cuelga, se mece, corre, festeja
        con los brazos arriba) no: quien actúa tiene otros hombros y otros brazos, y para alcanzar esa muñeca el brazo
        colgado iba estirado del todo con el codo trabado, o abierto en «pose A» (lista de SM, L21 y 114). El brazo suelto
        copia los rumbos del muñeco y sale del hombro de quien lo actúa (`manos_lab3d.brazo_con`). Siempre que va suelto,
        no solo cuando la muñeca del muñeco le queda fuera de su alcance: así, la mano de la corredora brincaba 11 cm de
        un cuadro al siguiente cada vez que el braceo cruzaba esa raya, y 15 cm en el festejo de voleibol (29 dic). Y de
        una forma a la otra se pasa poco a poco (`manos_lab3d.suelto`), no en un cuadro."""
        from sports import manos_lab3d as M
        cuerpos = _cuerpos()
        muneco, rain = cuerpos[None], cuerpos["rain"]
        aparta, pasa = [], []
        for grados in range(-40, 71, 5):                          # el braceo: el brazo alto va y viene con el codo a 90 grados
            a = math.radians(grados)
            alto = (0.0, -math.sin(a), -math.cos(a))
            bajo = (0.0, -math.cos(a), math.sin(a))
            del_muneco = M.brazo_con(muneco["hombro"], alto, bajo, muneco["brazo"], muneco["antebrazo"])
            suya = M.brazo_con(rain["hombro"], alto, bajo, rain["brazo"], rain["antebrazo"])
            aparta.append(M._mas(suya, del_muneco, -1.0))
            pasa.append(math.dist(del_muneco, rain["hombro"]) / (rain["brazo"] + rain["antebrazo"]))
        self.assertLess(min(pasa), 0.95)                          # a ratos la muñeca del muñeco le queda a su alcance
        self.assertGreater(max(pasa), 1.0)                        # y a ratos no: ahí brincaba
        self.assertLess(max(math.dist(a, b) for a, b in zip(aparta, aparta[1:])), 0.012)      # ya no: cambia parejo
        self.assertGreater(max(M._largo(a) for a in aparta), 0.08)           # aunque se aparte mucho de la del muñeco
        # de ir a donde va la mano del muñeco a ir suelto se pasa poco a poco, y sale igual en cada trozo del video: solo
        # depende de en qué cuadros va suelto el brazo, que se sabe de toda la escena
        libres = set(range(21, 101))
        self.assertEqual(M.suelto(20, libres, 12), 0.0)           # el cuadro en que va a un punto: ahí, a su punto
        self.assertEqual(M.suelto(60, libres, 12), 1.0)
        pesos = [M.suelto(f, libres, 12) for f in range(20, 40)]
        self.assertEqual(pesos, sorted(pesos))
        self.assertLess(max(b - a for a, b in zip(pesos, pesos[1:])), 0.13)
        self.assertGreater(pesos[6], 0.3)
        self.assertEqual(M.suelto(100, libres, 12, 1, 100), 1.0)  # la escena acaba con el brazo suelto: no hay a dónde regresar
        self.assertLess(M.suelto(100, libres, 12, 1, 130), 0.05)  # después va a un punto: llega ya casi en él
        self.assertEqual(M.suelto(1, set(range(1, 50)), 12, 1, 100), 1.0)
        self.assertEqual(M.suelto(5, set(), 12), 0.0)
        self.assertEqual(M.suelto(5, {5}, 0), 1.0)
        self.assertGreaterEqual(M.RAMPA_SUELTO, 0.4)              # segundos: en menos, se ve que la mano se corre sola
        # entre dos ratos en que va a un punto, si el rato suelto es corto, el peso sube y baja sin pico: con la rampa
        # del lado más cercano nada más, a medio camino cambiaba de subir a bajar de un cuadro al siguiente, y la mano
        # de quien festeja con los puños iba hacia un lado 12 mm por cuadro y regresaba de golpe (medido el 29 dic)
        corto = set(range(21, 36))
        pesos = [M.suelto(f, corto, 12) for f in range(20, 37)]
        self.assertEqual((pesos[0], pesos[-1]), (0.0, 0.0))
        for a, b in zip(pesos, reversed(pesos)):
            self.assertAlmostEqual(a, b, places=12)                # sube como baja
        self.assertEqual(max(pesos), pesos[8])
        self.assertGreater(pesos[8], 0.3)
        self.assertLess(max(abs(a - 2 * b + c) for a, b, c in zip(pesos, pesos[1:], pesos[2:])), 0.05)     # sin pico
        # las manos juntas (se toman, llevan algo entre las dos) se quedan donde van las del muñeco: con sus rumbos, las de
        # la actriz, de hombros más angostos, se cruzarían
        u = M._uni((-0.3, -0.8, -0.52))
        bx = -(muneco["hombro"][0] + muneco["brazo"] * u[0]) / muneco["antebrazo"]
        v = (bx, -math.sqrt(1 - bx * bx - 0.04), 0.2)
        self.assertAlmostEqual(M.brazo_con(muneco["hombro"], u, v, muneco["brazo"], muneco["antebrazo"])[0], 0.0, places=9)
        self.assertLess(M.brazo_con(rain["hombro"], u, v, rain["brazo"], rain["antebrazo"])[0], -0.03)
        # cuáles van juntas se sabe al posar, de toda la escena (`manos_lab3d.muneca_del_muneco` da dónde queda cada
        # muñeca del muñeco con los giros de su hombro y de su codo), y cuentan como cuadros en que el brazo va a un punto:
        # medirlo en cada cuadro y pasar de una forma a la otra según lo separadas que fueran hacía brincar 6 cm las manos
        # de quien baja los brazos de golpe para aplaudir (festejo de voleibol, 29 dic)
        cuelga = M.muneca_del_muneco(1, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        for a, b in zip(cuelga, (muneco["hombro"][0], 0.0, muneco["hombro"][2] - muneco["brazo"] - muneco["antebrazo"])):
            self.assertAlmostEqual(a, b, places=9)
        al_frente = M.muneca_del_muneco(-1, (math.radians(-90), 0.0, 0.0), (0.0, 0.0, 0.0))        # brazo=90: al frente (-y)
        for a, b in zip(al_frente, (-muneco["hombro"][0], -(muneco["brazo"] + muneco["antebrazo"]), muneco["hombro"][2])):
            self.assertAlmostEqual(a, b, places=9)
        abierto = M.muneca_del_muneco(1, (0.0, math.radians(30), 0.0), (0.0, 0.0, 0.0))            # abre=30 en el izquierdo
        self.assertNotAlmostEqual(abierto[0], cuelga[0], places=2)
        self.assertAlmostEqual(math.dist(abierto, muneco["hombro"]), muneco["brazo"] + muneco["antebrazo"], places=9)
        doblado = M.muneca_del_muneco(1, (0.0, 0.0, 0.0), (math.radians(-90), 0.0, 0.0))           # codo=90: el antebrazo, al frente
        for a, b in zip(doblado, (muneco["hombro"][0], -muneco["antebrazo"], muneco["hombro"][2] - muneco["brazo"])):
            self.assertAlmostEqual(a, b, places=9)
        # juntas de verdad (`manos_lab3d.van_juntas`, con las medidas de quien actúa): las del muñeco se tocan, o las de
        # quien actúa, con los rumbos del muñeco y desde sus propios hombros, quedarían encimadas o cruzadas. No basta
        # con que las muñecas del muñeco pasen cerca una de otra: con una sola raya de distancia (0.40 tamaños, y 0.30
        # después) contaban como juntas los puños junto al pecho y el braceo, y quien corre o festeja pasaba de una
        # forma del brazo a la otra dos veces por zancada (083 y 113); y con 0.30, los brazos que cuelgan echados atrás
        # para tomar impulso (0.287), que a quien actúa le cuelgan a plomo, cada uno de su lado: dos cuadros así antes
        # de cada brinco le cambiaban la forma del brazo durante un segundo (censo de 73 escenas, 29 dic)
        snow = cuerpos["snow"]

        def giros(brazo, abre, codo, sx):
            return (math.radians(-brazo), math.radians(sx * abre), 0.0), (math.radians(-codo), 0.0, 0.0)

        def juntas(quien, pose, derecha=None):
            return M.van_juntas(quien, giros(*pose, 1), giros(*(derecha or pose), -1))

        def separadas(pose):
            return math.dist(*(M.muneca_del_muneco(sx, *giros(*pose, sx)) for sx in (1, -1)))
        self.assertTrue(0.10 <= M.TOCAN <= 0.18)                  # entre las muñecas del muñeco: sus manos miden 0.11
        self.assertTrue(0.06 <= M.ENCIMAN <= 0.12)                # entre las de quien actúa: lo que miden dos medias manos
        for pose in ((75, -28, 55), (52, -24, 104), (24, -24, 112), (10, 0, 90),      # aplauso, puños arriba y abajo, braceo
                     (5, 7, 17), (0, 8, 10), (-22, 8, 18), (-38, 8, 25)):              # colgando, parado y atrás para brincar
            for quien in (muneco, rain, snow):
                self.assertFalse(juntas(quien, pose), (pose, quien["hombro"]))
        self.assertLess(separadas((-22, 8, 18)), 0.30)            # lo que con la raya en 0.30 contaba como juntas
        for quien in (rain, snow):                                # y un cuadro de paso con las dos manos delante de los muslos (0.267)
            self.assertFalse(juntas(quien, (9.8, 13.3, 30), (5.2, 7.0, 30)))
        for pose in ((15, 18, 18), (25, 22, 20), (160, -25, 10)):                      # tomadas abajo y al frente, y sobre la cabeza
            self.assertLess(separadas(pose), M.TOCAN, pose)       # las del muñeco se tocan: van juntas para quien sea
            for quien in (muneco, rain, snow):
                self.assertTrue(juntas(quien, pose), (pose, quien["hombro"]))
        cerca = (55, 40, 30)                                      # al frente, a la altura del pecho y a 0.20 una de otra: las del muñeco no se tocan
        self.assertGreater(separadas(cerca), M.TOCAN + 0.05)
        self.assertTrue(juntas(rain, cerca))                      # a la actriz, 0.19 más angosta de hombros, se le encimarían
        self.assertFalse(juntas(snow, cerca))                     # al actor alto, con los hombros del muñeco, no
        self.assertFalse(juntas(muneco, cerca))
        self.assertFalse(hasattr(M, "juntas"))                    # ni un peso según la distancia, medido cuadro por cuadro
        self.assertFalse(hasattr(M, "JUNTAS"))                    # ni una sola raya de distancia
        # lo que alguien lleva en la mano no se queda atrás: si la cosa iba junto a la mano del muñeco y la de quien lo
        # actúa se le aparta, es COSA_FUERA_DE_LA_MANO
        self.assertEqual(M.fuera_de_la_mano([(1, 0.02, 0.02), (2, 0.02, 0.03), (3, 0.40, 0.55)]), (0.0, None))
        self.assertEqual(M.fuera_de_la_mano([(1, 0.02, 0.02), (2, 0.03, 0.12), (3, 0.03, 0.09)]), (0.09, 2))
        self.assertEqual(M.fuera_de_la_mano([(4, None, None)]), (0.0, None))
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        rumbos = actua.split("\ndef con_sus_rumbos(")[1].split("\ndef ")[0]
        for pide in ("_libres(muneco, ocupadas, quien)", "manos_lab3d.suelto(", "manos_lab3d.brazo_con(", "_brazo(", "sc.frame_end"):
            self.assertIn(pide, rumbos)
        libres = actua.split("\ndef _libres(muneco, ocupadas")[1].split("\ndef ")[0]      # cuáles van sueltos, en un solo lugar
        for pide in ('"sueltos"', '"giros"', "manos_lab3d.van_juntas(quien, ", "ocupadas"):      # con las medidas de quien actúa
            self.assertIn(pide, libres)
        self.assertNotIn("\nALCANCE", actua)                      # sin raya de alcance
        self.assertNotIn("_a_su_alcance", actua)
        despega = actua.split("\ndef despegar(")[1].split("\ndef ")[0]
        self.assertNotIn("sueltos", despega)                      # despegar la mano de la ropa ya no decide cómo cuelga el brazo
        self.assertNotIn("por_angulos", actua)
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        self.assertNotIn("por_angulos", escena)
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("A.con_sus_rumbos(act, p, cuadros, ocupadas, cuerpo(p))", vestir)
        self.assertLess(vestir.index("ocupadas = "), vestir.index("A.con_sus_rumbos("))
        self.assertLess(vestir.index("A.con_sus_rumbos("), vestir.index("A.munecas("))        # la muñeca se acomoda al antebrazo que queda
        self.assertLess(vestir.index("A.con_sus_rumbos("), vestir.index("A.despegar("))
        self.assertIn("COSA_FUERA_DE_LA_MANO", vestir)
        self.assertIn("manos_lab3d.fuera_de_la_mano(", vestir)
        # va suelto solo el brazo que la jugada dice: el que cuelga (`_colgando`) y los de estar parado, correr, caminar y
        # festejar; el que lleva algo, no (lo anotan quienes pegan una cosa a la mano del muñeco)
        self.assertIn('f"suelto_{lado}": True', escena.split("\ndef _colgando(")[1].split("\ndef ")[0])
        anota = escena.split("\ndef _pose_anotada(")[1].split("\ndef ")[0]
        self.assertIn('a.pop(f"suelto_{lado}", None)', anota)
        self.assertIn('f"eul_hombro_{lado}"', anota)
        self.assertIn('"giros"', anota)                           # y, ya posado, los giros de sus brazos: con ellos se sabe, de toda
        self.assertLess(anota.index("_POSE(self, f, **a)"), anota.index('"giros"'))     # la escena, cuándo van juntas las manos
        self.assertNotIn("JUNTAS", escena)
        self.assertIn('for _jugada in ("parado", "correr", "paso", "festejar", "patear", "dominadas"):', escena)
        portero = (ROOT / "sports/futbol_lab3d.py").read_text(encoding="utf-8").split("\ndef _portero(")[1].split("\ndef ")[0]
        self.assertIn("suelto_l=True, suelto_r=True", portero)    # el portero que se lanza no va a ningún punto: no llega
        self.assertIn('ocupadas[lado].update(getattr(p, "lleva", {}).get(lado, ()))', vestir)     # lo que lleva tampoco se despega
        self.assertIn("setattr(P, _jugada, _de_brazos_sueltos(getattr(P, _jugada)))", escena)
        lleva = escena.split("\ndef _anotar_lo_que_llevan(")[1].split("\ndef ")[0]
        self.assertIn("_pegar_a_mano", lleva)
        self.assertIn("_entre_manos", lleva)
        self.assertIn("_anotar_lo_que_llevan(modulo)", escena.split("\ndef _escena(")[1].split("\ndef ")[0])
        hockey = (ROOT / "sports/hockey_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('"lleva"', hockey.split("\ndef _seguir(")[1].split("\ndef ")[0])
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for pide in ("A.con_sus_rumbos", "manos_lab3d.suelto", "COSA_FUERA_DE_LA_MANO"):
            self.assertIn(pide, calidad)

    def test_el_brazo_que_cuelga_queda_junto_a_la_cadera_de_quien_lo_actua(self):
        """Lista de SM, 114, visto en imágenes de frente y de lado el 29 dic: con los rumbos del muñeco y desde su propio
        hombro, la mano que le cuelga a la actriz quedaba delante de la cadera, a media ingle, y la que lleva la raqueta,
        enterrada en el short con el mango atravesando la tela (MANO_EN_LA_ROPA, 97 mm). El muñeco tiene los hombros más
        anchos que la cadera y su brazo cuelga inclinado hacia adentro; ella tiene los hombros 8 cm más angostos y con
        esa inclinación la mano le llega al centro del cuerpo. Y al actor alto, de hombros como los del muñeco, el brazo
        le colgaba igual de inclinado hacia su cadera, que es más ancha que la del muñeco y lleva short: con el torso
        ladeado 3 grados (Alemania y Austria) la mano le quedaba delante del muslo, y al despegarla de la tela el
        antebrazo se iba 37 grados al frente. Cuando la mano va abajo, el brazo de quien actúa se abre hacia afuera
        (`manos_lab3d.con_sus_hombros`) lo que piden sus hombros, para que la mano le quede tan lejos del centro como al
        muñeco, y por lo menos lo que haga falta para que cuelgue a plomo de su hombro: derecho respecto a la cadera, no
        al torso. Gira entero desde su hombro y de lado se ve igual que el del muñeco. Conforme la mano sube (el
        braceo, el festejo) deja de abrirse y se queda con los rumbos del muñeco: arriba, abrirlo le separaría los
        brazos de más. Se probó primero apuntar el brazo a donde el muñeco tiene la muñeca: de lado el brazo quedaba
        echado hacia adelante 8 grados de más y, al levantarlo de lado, la mano se adelantaba y luego se detenía."""
        from sports import manos_lab3d as M
        cuerpos = _cuerpos()
        muneco, rain, snow = cuerpos[None], cuerpos["rain"], cuerpos["snow"]
        # el muñeco se queda con su brazo como va (no tiene cadera ni short que librar); quien actúa lo cuelga a plomo
        self.assertEqual([cuerpos[k]["a_plomo"] for k in (None, "rain", "snow")], [False, True, True])

        def de(quien, sx):
            return (sx * quien["hombro"][0], quien["hombro"][1], quien["hombro"][2])

        def del_muneco(sx, brazo, codo, abre):
            """Como posa `personaje3d`: (rumbo del brazo alto, rumbo del antebrazo, dónde le queda la muñeca)."""
            hombro, dobla = (math.radians(-brazo), sx * math.radians(abre), 0.0), (math.radians(-codo), 0.0, 0.0)
            g1, g2 = M._giro_xyz(hombro), M._giro_xyz(dobla)
            return M._por(g1, (0.0, 0.0, -1.0)), M._por(g1, M._por(g2, (0.0, 0.0, -1.0))), M.muneca_del_muneco(sx, hombro, dobla)

        def suya(quien, sx, brazo, codo, abre, abre_lo_suyo=True):
            alto, bajo, mano = del_muneco(sx, brazo, codo, abre)
            if abre_lo_suyo:
                alto, bajo = M.con_sus_hombros(de(quien, sx), de(muneco, sx), mano, alto, bajo, quien["brazo"] + quien["antebrazo"],
                                               "l" if sx > 0 else "r", a_plomo=quien["a_plomo"])
            return M.brazo_con(de(quien, sx), alto, bajo, quien["brazo"], quien["antebrazo"]), alto, bajo, mano

        cuelga = (5, 17, 7)                                       # el brazo que cuelga (`escena_lab3d._colgando`)
        copia, alto0, bajo0, mano = suya(rain, 1, *cuelga, abre_lo_suyo=False)
        self.assertLess(copia[0], 0.1)                            # así quedaba: más adentro que la cadera del muñeco (0.1)
        donde, alto, bajo, _ = suya(rain, 1, *cuelga)
        self.assertGreater(donde[0], 0.14)                        # ya no: tan lejos del centro como la del muñeco
        self.assertLess(abs(donde[0] - mano[0]), 0.02)
        abre = math.degrees(math.acos(min(1.0, M._punto(alto, alto0))))
        self.assertTrue(8.0 < abre < 15.0)                        # lo que piden 8 cm menos de hombro en un brazo de 40
        for con, sin in ((alto, alto0), (bajo, bajo0)):
            self.assertAlmostEqual(con[1], sin[1], places=9)      # de lado se ve igual: solo se abre hacia afuera
            self.assertAlmostEqual(M._largo(con), 1.0, places=9)
        self.assertAlmostEqual(donde[1], copia[1], places=9)
        self.assertAlmostEqual(M._punto(alto, bajo), M._punto(alto0, bajo0), places=9)        # y con el codo doblado igual
        # al actor alto la mano le quedaba 6 cm más adentro que su hombro, sobre el short: ahora le cuelga a plomo
        copia_s = suya(snow, 1, *cuelga, abre_lo_suyo=False)[0]
        self.assertGreater(snow["hombro"][0] - copia_s[0], 0.05)
        donde_s, alto_s, _, _ = suya(snow, 1, *cuelga)
        self.assertLess(abs(donde_s[0] - snow["hombro"][0]), 0.005)
        self.assertAlmostEqual(donde_s[1], copia_s[1], places=9)
        self.assertTrue(5.0 < math.degrees(math.acos(min(1.0, M._punto(alto_s, alto0)))) < 9.0)
        for quien, queda in ((rain, donde), (snow, donde_s)):     # el otro brazo, igual del otro lado
            espejo = suya(quien, -1, *cuelga)[0]
            for a, b in zip(espejo, (-queda[0], queda[1], queda[2])):
                self.assertAlmostEqual(a, b, places=9)
        # a plomo respecto a la cadera y no al torso: con el torso ladeado 5 grados hacia su derecha, el hombro derecho sale
        # 4 cm y el brazo, que el muñeco lleva pegado al torso, se le iba 11 cm hacia la cadera
        ladea = math.radians(-5.0)

        def ladeado(v):
            return (v[0] * math.cos(ladea) + v[2] * math.sin(ladea), v[1], -v[0] * math.sin(ladea) + v[2] * math.cos(ladea))
        alto_m, bajo_m, mano_m = (ladeado(v) for v in del_muneco(-1, *cuelga))
        suyo, hombro = ladeado(de(snow, -1)), ladeado(de(muneco, -1))
        largo = snow["brazo"] + snow["antebrazo"]
        sin = M.brazo_con(suyo, alto_m, bajo_m, snow["brazo"], snow["antebrazo"])
        self.assertGreater(sin[0] - suyo[0], 0.09)
        con = M.brazo_con(suyo, *M.con_sus_hombros(suyo, hombro, mano_m, alto_m, bajo_m, largo, "r", (0.0, 0.0, 1.0), ladeado((1.0, 0.0, 0.0))),
                          snow["brazo"], snow["antebrazo"])
        self.assertLess(abs(con[0] - suyo[0]), 0.005)
        self.assertAlmostEqual(con[1], sin[1], places=9)
        # medido contra el torso (como se hacía) seguía inclinado hacia la cadera lo que el torso se ladea
        torcido = M.brazo_con(suyo, *M.con_sus_hombros(suyo, hombro, mano_m, alto_m, bajo_m, largo, "r", ladeado((0.0, 0.0, 1.0)),
                                                       ladeado((1.0, 0.0, 0.0))), snow["brazo"], snow["antebrazo"])
        self.assertGreater(torcido[0] - suyo[0], 0.03)
        # el brazo que el muñeco trae hacia adentro no pasa de colgar derecho: mientras el del muñeco cruza de adentro a
        # plomo, el de quien actúa lo espera a plomo, y de ahí para afuera va con él
        # (30 dic: con su talla del laboratorio el hombro de Snow queda 2 cm más adentro que el del muñeco, y la mano del
        # muñeco pasa su plomada desde que abre 2 grados, no desde 0; hacia adentro sigue sin pasar nunca)
        for g in range(0, 8):
            queda, _, _, del_muneco_ = suya(snow, 1, 5, 17, 7 - g)
            afuera = max(0.0, del_muneco_[0] - snow["hombro"][0])               # lo que la mano del muñeco pasa de su plomada
            self.assertGreater(queda[0] - snow["hombro"][0], -0.006, g)
            self.assertLess(queda[0] - snow["hombro"][0], afuera + 0.006, g)
        self.assertLess(abs(suya(snow, 1, 5, 17, 7)[0][0] - snow["hombro"][0]), 0.006)
        self.assertGreater(suya(snow, 1, 5, 17, -20)[0][0], snow["hombro"][0] + 0.15)
        # sin cadera que librar (el muñeco): lo que piden los hombros y nada más. El muñeco mismo, nada
        for a, b in zip(suya(muneco, 1, *cuelga)[0], mano):
            self.assertAlmostEqual(a, b, places=9)
        casi = M.con_sus_hombros(de(snow, 1), de(muneco, 1), mano, alto0, bajo0, snow["brazo"] + snow["antebrazo"], "l", a_plomo=False)
        pide = math.degrees(math.asin((muneco["hombro"][0] - snow["hombro"][0]) / (snow["brazo"] + snow["antebrazo"])))
        self.assertLess(abs(math.degrees(math.acos(min(1.0, M._punto(casi[0], alto0)))) - pide), 0.5)      # 2.2 grados con su talla
        self.assertLess(pide, 3.0)
        # quien tuviera los hombros más anchos lo cerraría si no hay cadera que librar; a plomo, no se cierra
        derecho = ((0.30, 0.0, 0.47), (0.22, 0.0, 0.47), (0.22, 0.0, -0.1), (0.0, 0.0, -1.0), (0.0, 0.0, -1.0), 0.57, "l")
        self.assertLess(M.con_sus_hombros(*derecho, a_plomo=False)[0][0], -0.1)
        self.assertAlmostEqual(M.con_sus_hombros(*derecho)[0][0], 0.0, places=9)
        # al frente, arriba y abierto en cruz: los rumbos del muñeco, sin tocar
        for pose in ((35, 90, 8), (160, 20, 25), (20, 150, 8), (5, 17, -90)):
            for quien in (rain, snow):
                con, sin = suya(quien, 1, *pose)[0], suya(quien, 1, *pose, abre_lo_suyo=False)[0]
                for a, b in zip(con, sin):
                    self.assertAlmostEqual(a, b, places=9, msg=str(pose))
        self.assertLess(suya(rain, 1, 35, 90, 8)[0][0], rain["hombro"][0])     # al bracear, el puño no pasa por fuera de su hombro
        # atrás en el braceo la mano va abajo, junto a la cadera: ahí sí se abre
        self.assertGreater(suya(rain, 1, -30, 90, 8)[0][0], 0.13)
        self.assertLess(suya(rain, 1, -30, 90, 8, abre_lo_suyo=False)[0][0], 0.1)
        # y de una cosa a la otra se pasa parejo: la mano no se adelanta ni se detiene frente a la que solo copia los
        # rumbos, ni lo que se aparta de la del muñeco da un salto (el braceo, subir el brazo al frente, abrirlo de lado
        # y doblar el codo, de 5 en 5 grados)
        for serie in ([(g, 90, 8) for g in range(-40, 71, 5)], [(g, 17, 7) for g in range(5, 171, 5)],
                      [(5, 17, -g) for g in range(0, 171, 5)], [(5, g, 7) for g in range(0, 151, 5)]):
            for quien in (rain, snow):
                con = [suya(quien, 1, *pose) for pose in serie]
                sin = [suya(quien, 1, *pose, abre_lo_suyo=False)[0] for pose in serie]
                for (a, b), (c, d) in zip(zip(con, con[1:]), zip(sin, sin[1:])):
                    self.assertTrue(0.6 < math.dist(a[0], b[0]) / math.dist(c, d) < 1.1, (serie[0], math.dist(a[0], b[0]), math.dist(c, d)))
                aparta = [M._mas(p[0], p[3], -1.0) for p in con]
                self.assertLess(max(math.dist(a, b) for a, b in zip(aparta, aparta[1:])), 0.025)
        # qué tanto cuelga un brazo (`manos_lab3d.cuelga`): del todo con la mano abajo, nada de la horizontal para arriba
        desde, del_todo = M.ABRE_AL_COLGAR
        self.assertTrue(0.2 <= desde < del_todo <= 1.0)           # qué tanto baja la línea del hombro a la muñeca del muñeco
        self.assertEqual(M.cuelga((0.2, 0.0, 0.5), (0.2, 0.0, -0.1)), 1.0)
        self.assertEqual(M.cuelga((0.2, 0.0, 0.5), (0.8, 0.0, 0.5)), 0.0)
        self.assertEqual(M.cuelga((0.2, 0.0, 0.5), (0.2, 0.0, 1.1)), 0.0)
        self.assertEqual(M.cuelga((0.2, 0.0, 0.5), (0.2, 0.0, 0.5)), 0.0)                    # sin brazo que medir
        self.assertGreater(M.cuelga(de(muneco, 1), mano), 0.98)   # el brazo que cuelga del muñeco
        baja = [M.cuelga((0.0, 0.0, 0.0), (math.cos(math.radians(g)), 0.0, -math.sin(math.radians(g)))) for g in range(0, 91, 5)]
        self.assertEqual(baja, sorted(baja))
        self.assertLess(max(b - a for a, b in zip(baja, baja[1:])), 0.15)
        self.assertEqual(M.cuelga((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)), 1.0)  # con el arriba que se le dé
        hombro = de(rain, 1)
        for sale, entra in zip(M.con_sus_hombros(hombro, hombro, hombro, alto0, bajo0, 0.4, "l"), (alto0, bajo0)):   # sin brazo que medir
            for a, b in zip(sale, entra):
                self.assertAlmostEqual(a, b, places=12)
        self.assertFalse(hasattr(M, "apuntar"))                   # la primera versión, que apuntaba a la muñeca del muñeco
        # lo usan el brazo que va suelto y lo que se lleva en el puño (la raqueta, lo que se lanza): todo sale del mismo
        # hombro, con el arriba de la cadera (la raíz del muñeco) y el costado del torso
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        rumbos = actua.split("\ndef con_sus_rumbos(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.con_sus_hombros(", rumbos)
        self.assertLess(rumbos.index("manos_lab3d.con_sus_hombros("), rumbos.index("manos_lab3d.brazo_con("))
        self.assertIn("muneco.raiz.matrix_world", rumbos)
        tenis = (ROOT / "sports/tenis_lab3d.py").read_text(encoding="utf-8")
        suyo = tenis.split("\ndef _su_brazo(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.con_sus_hombros(", suyo)
        self.assertIn("cuerpo(p)", suyo)
        for usa in ("_con_el_brazo", "_mano_fija"):               # la raqueta se pone y se orienta con el mismo brazo
            self.assertIn("_su_brazo(p, lado)", tenis.split(f"\ndef {usa}(")[1].split("\ndef ")[0], usa)
        lanza = (ROOT / "sports/lanzar_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d.con_sus_hombros(", lanza)
        self.assertLess(lanza.index("manos_lab3d.con_sus_hombros("), lanza.index("manos_lab3d.mano_al_lanzar("))   # la mano sale del brazo ya abierto
        for texto in (suyo, lanza):                               # con el muñeco solo, la raqueta y la pelota siguen en su mano
            self.assertIn('a_plomo=quien["a_plomo"]', texto)
            self.assertIn("p.raiz.matrix_world", texto)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d.con_sus_hombros", calidad)
        self.assertIn("a plomo", calidad)

    def test_la_mano_que_no_lleva_nada_sale_del_antebrazo_sin_torcerse(self):
        """Lista de SM, 114 y 147, medido el 29 dic en los dos actores: producción le da a la mano del actor el giro de la
        del muñeco más el que su esqueleto trae de reposo, y ese reposo sale distinto en cada mano. La derecha de la
        actriz queda bien; la izquierda, girada 34 grados sobre el antebrazo en todos los cuadros de todas las escenas
        (colgando, la palma veía al frente, como quien pide algo), y las del actor alto, 10 grados fuera del antebrazo.
        En el laboratorio la mano que no lleva nada sale del antebrazo del muñeco (`manos_lab3d.mano_del_muneco`): los
        dedos por donde va el antebrazo y la palma hacia adentro, con el pulgar al frente, igual en las dos manos de
        los dos actores. De ahí parten las muñecas (`A.munecas`), los gestos y la mano que cuelga."""
        from sports import manos_lab3d as M
        self.assertEqual(M.mano_del_muneco("l"), ((0.0, 0.0, -1.0), (-1.0, 0.0, 0.0)))
        self.assertEqual(M.mano_del_muneco("r"), ((0.0, 0.0, -1.0), (1.0, 0.0, 0.0)))
        for lado, sx in (("l", 1), ("r", -1)):
            dedos, palma = M.mano_del_muneco(lado)
            for brazo, codo, abre in ((5, 17, 7), (35, 90, 8), (160, 20, 25), (20, 150, 8), (5, 30, -90)):
                g1 = M._giro_xyz((math.radians(-brazo), sx * math.radians(abre), 0.0))        # como posa `personaje3d`
                g2 = M._giro_xyz((math.radians(-codo), 0.0, 0.0))

                def en_el_mundo(v):
                    return M._por(g1, M._por(g2, v))
                alto, bajo = M._por(g1, (0.0, 0.0, -1.0)), en_el_mundo((0.0, 0.0, -1.0))
                flexion, desvio = M.doblez(bajo, en_el_mundo(dedos), en_el_mundo(palma), lado)
                self.assertAlmostEqual(flexion, 0.0, places=6)                   # la muñeca, derecha
                self.assertAlmostEqual(desvio, 0.0, places=6)
                self.assertAlmostEqual(M.giro(alto, bajo, en_el_mundo(dedos), en_el_mundo(palma), lado), 0.0, places=6)   # y el antebrazo, sin girar
                self.assertAlmostEqual(M._punto(M.pulgar(en_el_mundo(dedos), en_el_mundo(palma), lado), en_el_mundo((0.0, -1.0, 0.0))),
                                       1.0, places=9)                            # el pulgar, al frente del antebrazo
        # así dejaba producción la izquierda de la actriz (medido en el marco del antebrazo del muñeco): 34 grados girada
        alto, bajo = (0.0, 0.5, -math.sqrt(0.75)), (0.0, 0.0, -1.0)
        palma, del_pulgar = (-0.830, -0.558, 0.003), (0.557, -0.827, 0.077)
        self.assertTrue(30.0 < M.giro(alto, bajo, M._cruz(del_pulgar, palma), palma, "l") < 38.0)
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        pone = actua.split("\ndef manos_del_muneco(act, muneco, cuadros")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.mano_del_muneco(", pone)
        self.assertIn('muneco.j[f"mano_{lado}"]', pone)
        self.assertIn("for f in cuadros", pone)
        self.assertIn("_girar_mano(", pone)                                      # con su clave en cada cuadro que se viste
        self.assertIn('keyframe_insert("rotation_quaternion"', actua.split("\ndef _girar_mano(")[1].split("\ndef ")[0])
        self.assertIn("_girar_mano(", actua.split("\ndef munecas(")[1].split("\ndef ")[0])     # las muñecas la giran igual
        viste = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("A.manos_del_muneco(act, p, cuadros)", viste)              # antes de que el brazo suelto y las muñecas partan de ella
        self.assertLess(viste.index("A.manos_del_muneco(act, p, cuadros)"), viste.index("A.con_sus_rumbos(act, p, cuadros, ocupadas, cuerpo(p))"))
        self.assertLess(viste.index("A.manos_del_muneco(act, p, cuadros)"), viste.index("A.munecas(act, cuadros)"))
        self.assertIn("manos_lab3d.mano_del_muneco", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_la_mano_que_cuelga_lleva_la_palma_hacia_su_pierna(self):
        """Lista de SM, 114, visto en imágenes de frente y de lado el 29 dic: la mano que cuelga con la palma hacia el
        centro del cuerpo queda de canto contra el muslo cuando cuelga delante de él, y el meñique y el anular se le
        metían hasta 8 cm en la pierna; a la actriz la palma le veía al frente, como quien pide algo. La mano que
        cuelga lleva la palma hacia su propia pierna (`manos_lab3d.palma_a_la_pierna`), con los dedos por donde va el
        antebrazo, en la medida en que el brazo cuelga (`manos_lab3d.cuelga`). Regla: PALMA_LEJOS_DE_LA_PIERNA."""
        from sports import manos_lab3d as M
        cadera, rodilla, abajo = (0.10, 0.0, 0.90), (0.12, -0.14, 0.52), (0.0, 0.0, -1.0)
        al_costado = M.palma_a_la_pierna(abajo, (0.26, -0.03, 0.80), cadera, rodilla)
        self.assertLess(al_costado[0], -0.95)                                    # junto al muslo: la palma hacia adentro
        delante = M.palma_a_la_pierna(abajo, (0.11, -0.22, 0.80), cadera, rodilla)
        self.assertGreater(delante[1], 0.95)                                     # delante del muslo: hacia atrás, hacia el muslo
        inclinada = M.palma_a_la_pierna((0.2, -0.5, -0.84), (0.19, -0.16, 0.88), cadera, rodilla)
        for palma, dedos in ((al_costado, abajo), (delante, abajo), (inclinada, (0.2, -0.5, -0.84))):
            self.assertAlmostEqual(M._largo(palma), 1.0, places=9)
            self.assertAlmostEqual(M._punto(palma, M._uni(dedos)), 0.0, places=9)        # siempre de canto a los dedos
        self.assertLess(inclinada[0], -0.3)                                      # delante y afuera: hacia adentro y hacia atrás
        self.assertGreater(inclinada[1], 0.3)
        # arriba de la cadera se mide contra la cadera, y abajo de la rodilla, contra la rodilla: el eje no sigue de largo
        arriba = M.palma_a_la_pierna(abajo, (0.30, 0.0, 1.10), cadera, rodilla)
        self.assertLess(arriba[0], -0.99)
        self.assertEqual(M.palma_a_la_pierna(abajo, (0.10, 0.0, 1.10), cadera, rodilla), None)   # justo encima: no hay hacia dónde
        self.assertEqual(M.palma_a_la_pierna(abajo, cadera, cadera, cadera), None)
        # la mano que rodea el muslo, del costado al frente: la palma lo sigue sin saltos
        ronda = [M.palma_a_la_pierna(abajo, (0.11 + 0.16 * math.cos(math.radians(g)), -0.06 - 0.16 * math.sin(math.radians(g)), 0.75), cadera, rodilla)
                 for g in range(0, 91, 5)]
        for a, b in zip(ronda, ronda[1:]):
            self.assertLess(math.degrees(math.acos(min(1.0, M._punto(a, b)))), 6.0)
        # la regla: de la palma al rumbo de su pierna, en los cuadros en que el brazo cuelga del todo
        self.assertEqual(M.PALMA_AL_COLGAR, 60.0)
        self.assertEqual(M.palma_lejos([(1, 1.0, 20.0), (2, 1.0, 37.0), (3, 0.99, 12.0)]), (0.0, None))
        self.assertEqual(M.palma_lejos([(1, 1.0, 20.0), (2, 0.95, 85.0), (3, 1.0, 70.0)]), (85.0, 2))   # así colgaba la de la actriz
        self.assertEqual(M.palma_lejos([(1, 0.5, 85.0), (2, 0.0, 170.0)]), (0.0, None))    # la mano que no cuelga no cuenta
        self.assertEqual(M.palma_lejos([]), (0.0, None))
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        rumbos = actua.split("\ndef con_sus_rumbos(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.palma_a_la_pierna(", rumbos)
        self.assertIn("manos_lab3d.cuelga(", rumbos)
        mide = actua.split("\ndef palmas_al_colgar(act, muneco, cuadros")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.palma_a_la_pierna(", mide)
        self.assertIn("manos_lab3d.cuelga(", mide)
        viste = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("A.palmas_al_colgar(act, p, vistos, ocupadas, cuerpo(p))", viste)
        self.assertIn("manos_lab3d.palma_lejos(", viste)
        self.assertIn("PALMA_LEJOS_DE_LA_PIERNA", viste)
        self.assertLess(viste.index("A.despegar(act, cuadros, ocupadas, llevadas, "), viste.index("A.palmas_al_colgar("))   # se mide como quedó
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("PALMA_LEJOS_DE_LA_PIERNA", "manos_lab3d.palma_a_la_pierna"):
            self.assertIn(mencion, calidad)

    def test_la_mano_suelta_no_tapa_su_propia_cara(self):
        """Visto el 29 dic en el festejo de voleibol (113), al comparar la misma imagen antes y después de dejar de contar
        los puños junto al pecho como «manos juntas»: con los rumbos del muñeco y desde sus propios hombros, los dos puños
        de la actriz bajan de los brazos en alto pasando por delante de su cara y se quedan juntos bajo la barbilla, a 6
        cm del centro cada uno. El muñeco tiene los hombros el doble de anchos que la cabeza: sus puños bajan por los
        lados de la cabeza y quedan a los lados del pecho (producción lo dice de ese festejo: «no tapa ninguna cara»). La
        actriz tiene la cabeza más ancha que los hombros (medios anchos medidos en su malla, en tamaños del muñeco: cara
        0.130, cabeza 0.153, hombros 0.126). La mano que va suelta se corre hacia su lado lo que haga falta para no
        quedar delante de su propia cara (`manos_lab3d.libra_la_cara`), y el brazo entero gira desde el hombro con el
        codo como iba (`manos_lab3d.sin_doblar`).

        Cuánto se corre sale solo de la pose del brazo (`puno_suelto`: los giros del muñeco desde el hombro de quien
        actúa, con la cabeza derecha) y entra y sale poco a poco en el tiempo (`sin_prisa`). La primera versión medía
        contra la cabeza como va en cada cuadro y con rampas en el espacio: la cabeza asiente al festejar (la barbilla
        sube y baja 5 cm) y el puño quieto se movía de lado sin motivo, y el brazo que baja por delante de la cara
        cruzaba la zona en 4 cuadros, con un quiebre de 39 mm (medido en cuatro escenas de festejo, 29 dic). Como quedó
        se mide al final contra la cabeza de verdad: MANO_TAPA_SU_CARA."""
        from sports import manos_lab3d as M
        consts = {"CUERPO": _cuerpos()}
        rain, snow = consts["CUERPO"]["rain"], consts["CUERPO"]["snow"]

        def giros(brazo, abre, codo, sx):
            return (math.radians(-brazo), math.radians(sx * abre), 0.0), (math.radians(-codo), 0.0, 0.0)

        def puno(quien, pose, lado="l"):
            return M.puno_suelto(quien, lado, *giros(*pose, 1 if lado == "l" else -1))

        medio, medio_puno = M.CARA
        self.assertTrue(0.12 <= medio <= 0.14)                    # medido en las mallas de los dos actores: 0.130 y 0.131 tamaños
        self.assertTrue(0.035 <= medio_puno <= 0.055)
        raya = medio + medio_puno
        # el puño de cuentas: hacia su lado, hacia atrás y hacia arriba desde la punta de la barbilla, con la cabeza derecha
        arriba, abajo = puno(rain, (52, -24, 104)), puno(rain, (24, -24, 112))        # lo alto y lo bajo de los dos puños
        self.assertAlmostEqual(arriba[0], 0.065, delta=0.006)     # a 6 cm del centro: medido en la escena vestida, 58 a 64 mm
        self.assertTrue(-0.045 < arriba[2] < -0.005)              # apenas bajo la barbilla
        self.assertTrue(-0.16 < abajo[2] < -0.13)
        self.assertLess(arriba[1], -0.09)                         # por delante
        self.assertAlmostEqual(puno(rain, (52, -24, 104), "r")[0], arriba[0], places=9)       # la otra mano, igual hacia su lado
        self.assertEqual(puno(rain, (52, -24, 104), "r")[1:], arriba[1:])
        # al actor alto le queda ya casi a un lado: a 3 centésimas de la raya con su talla del laboratorio (30 dic; a 2 con la
        # de producción). La cara y el puño de cuentas (`CARA`) se dejan con la medida de producción: les quedan 7 % holgados
        self.assertGreater(puno(snow, (52, -24, 104))[0], raya - 0.035)
        # cuánto cuenta: a la altura de la cara y por delante de ella; nada abajo del pecho ni detrás de las orejas
        self.assertEqual(M.ante_la_cara(arriba), 1.0)
        self.assertEqual(M.ante_la_cara(abajo), 0.0)
        self.assertEqual(M.ante_la_cara((0.05, -0.10, 0.30)), 1.0)                    # frente a la frente: también
        self.assertEqual(M.ante_la_cara((0.05, M.CARA_FONDO[1] + 0.01, 0.05)), 0.0)   # detrás de las orejas
        sube = [M.ante_la_cara((0.065, -0.12, -0.16 + 0.005 * k)) for k in range(40)]
        self.assertEqual(sube[0], 0.0)
        self.assertEqual(sube[-1], 1.0)
        self.assertEqual(sube, sorted(sube))
        self.assertLess(max(b - a for a, b in zip(sube, sube[1:])), 0.09)
        # cuánto le falta: lo que haya de su centro a la raya, entrando poco a poco desde antes de llegar a ella
        self.assertAlmostEqual(M.fuera_de_la_cara(arriba), raya - arriba[0], places=9)
        self.assertEqual(M.fuera_de_la_cara((raya + M.CARA_ORILLA, -0.1, 0.0)), 0.0)
        self.assertAlmostEqual(M.fuera_de_la_cara((raya, -0.1, 0.0)), M.CARA_ORILLA / 4, places=9)
        de_lado = [M.fuera_de_la_cara((0.36 - 0.005 * k, -0.1, 0.0)) for k in range(70)]
        self.assertEqual(de_lado, sorted(de_lado))
        queda = [0.36 - 0.005 * k + f for k, f in enumerate(de_lado)]
        self.assertGreaterEqual(min(queda), raya - 1e-9)          # nunca queda más adentro que la raya
        self.assertLess(max(abs(a - 2 * b + c) for a, b, c in zip(queda, queda[1:], queda[2:])), 0.0006)     # y frena sin quiebre
        # para medir cómo quedó: solo el puño que está de lleno ante la cara, y sin la orilla (lo que le falta de verdad)
        self.assertAlmostEqual(M.fuera_de_la_cara(arriba, de_lleno=True), raya - arriba[0], places=9)
        self.assertEqual(M.fuera_de_la_cara((raya, -0.1, 0.0), de_lleno=True), 0.0)
        self.assertEqual(M.fuera_de_la_cara((0.065, -0.12, -0.08), de_lleno=True), 0.0)          # entrando: no la tapa todavía
        self.assertGreater(M.ante_la_cara((0.065, -0.12, -0.08)), 0.2)

        # sin prisa: en cada cuadro vale al menos lo que la serie, se adelanta, y entra y sale sin escalón
        n = 6
        escalon = {f: (1.0 if f >= 40 else 0.0) for f in range(1, 81)}
        sin = M.sin_prisa(escalon, n)
        self.assertEqual(sorted(sin), sorted(escalon))
        self.assertTrue(all(sin[f] >= escalon[f] - 1e-12 for f in escalon))
        self.assertEqual(sin[40 - 2 * n - 1], 0.0)
        self.assertAlmostEqual(sin[40], 1.0, places=12)
        self.assertTrue(0.3 < sin[40 - n] < 0.7)
        valores = [sin[f] for f in sorted(sin)]
        self.assertEqual(valores, sorted(valores))
        self.assertLess(max(abs(a - 2 * b + c) for a, b, c in zip(valores, valores[1:], valores[2:])), 0.04)
        paso = M.sin_prisa({f: (1.0 if 30 <= f <= 33 else 0.0) for f in range(1, 81)}, n)        # lo que cruza en 4 cuadros
        self.assertTrue(all(abs(paso[f] - 1.0) < 1e-12 for f in range(30, 34)))
        self.assertEqual(paso[30 - 2 * n - 1], 0.0)
        self.assertEqual(paso[33 + 2 * n + 1], 0.0)
        parejo = M.sin_prisa({f: 0.37 for f in range(-21, 60)}, n)                               # y lo que no cambia, igual
        self.assertTrue(all(abs(v - 0.37) < 1e-12 for v in parejo.values()))
        self.assertEqual(M.sin_prisa({}, n), {})
        self.assertEqual(M.sin_prisa({1: 0.5, 2: 0.7}, 0), {1: 0.5, 2: 0.7})
        self.assertTrue(0.1 <= M.CARA_SIN_PRISA <= 0.3)

        def escena(claves, cuadros, sx=1):
            """{cuadro: (giros del brazo izquierdo, giros del derecho)} pasando de una pose clave a la siguiente."""
            out = {}
            for f in range(1, cuadros + 1):
                k = min(len(claves) - 2, max(0, [i for i, (c, _) in enumerate(claves) if c <= f][-1]))
                (c0, p0), (c1, p1) = claves[k], claves[k + 1]
                u = min(1.0, max(0.0, (f - c0) / (c1 - c0)))
                u = u * u * (3 - 2 * u)
                pose = tuple(a + (b - a) * u for a, b in zip(p0, p1))
                out[f] = (giros(*pose, 1), giros(*pose, -1))
            return out

        def corrida(quien, g, festeja=None, lado="l"):
            """(lo que se corre el puño, dónde queda a lo ancho, cuadros en que queda brusco, (su pico de cambio de paso a
            lo ancho, el del brazo sin corregir)) con esos giros. Brusco: el puño ya corrido cambia de paso a lo ancho, de
            un cuadro al siguiente, más de 7 mm y más que el propio brazo en los tres cuadros de cada lado (y un cuarto):
            lo que el brazo ya hace por sí solo no se nota como quiebre; lo que se le agrega donde iba parejo, sí."""
            corre = M.libra_la_cara(quien, g, lado, n, set(g) if festeja is None else festeja)
            self.assertEqual(sorted(corre), sorted(g))
            suyo = {f: M.puno_suelto(quien, lado, *g[f][0 if lado == "l" else 1])[0] for f in g}
            donde = {f: suyo[f] + corre[f] for f in g}
            orden = sorted(g)

            def cambia(serie):
                return {m: abs(serie[i] - 2 * serie[m] + serie[k]) for i, m, k in zip(orden, orden[1:], orden[2:])}
            antes, ahora = cambia(suyo), cambia(donde)
            brusco = [f for f in ahora if ahora[f] > max(0.008, 1.25 * max(antes.get(f + j, 0.0) for j in range(-3, 4)))]
            return corre, donde, brusco, (max(ahora.values()), max(antes.values()))

        # los dos puños que suben y bajan: arriba quedan a un lado de la cara y no van y vienen de lado con cada golpe
        alto, bajo = (52, -24, 104), (24, -24, 112)
        golpes = escena([(1 + 12 * i, alto if i % 2 == 0 else bajo) for i in range(10)], 100)
        corre, donde, brusco, (pico, _) = corrida(rain, golpes)
        for f in (1, 25, 49, 73):
            self.assertGreater(donde[f], raya - 0.003)            # en lo alto, a un lado de la cara
        self.assertGreater(min(donde[f] for f in range(1, 100)), raya - 0.03)         # y abajo casi igual: sube y baja derecho
        self.assertLess(max(donde.values()) - min(donde[f] for f in range(1, 100)), 0.03)
        self.assertEqual(brusco, [])
        self.assertLess(pico, 0.002)
        self.assertEqual(M.libra_la_cara(rain, golpes, "r", n, set(golpes)), corre)   # la otra mano, lo mismo hacia su lado
        # el brazo que baja de la V a cerrarse junto al pecho pasando por delante de la cara: baja por un lado, sin quiebre
        corre, donde, brusco, _ = corrida(rain, escena([(1, (137, 21, 34)), (12, (35, -12, 110)), (60, (35, -12, 110))], 60))
        self.assertGreater(min(donde[f] for f in range(1, 13)), raya - 0.004)
        self.assertEqual(brusco, [])
        self.assertAlmostEqual(corre[60], corre[59], delta=0.0005)                    # ya junto al pecho, quieto
        self.assertTrue(0.005 < corre[60] < 0.04)
        # medido en el festejo de voleibol (113, cuadros 1 a 16): el brazo izquierdo del muñeco, que baja de la V a los
        # dos puños. El puño ya corrido no frena de lado más fuerte de lo que el brazo acelera por sí solo (con la orilla
        # de 6 cm frenaba a 19 mm por cuadro; el brazo, a 17.6)
        medido = [(136.6, 21.5, 33.6), (133.7, 21.8, 34.9), (131.7, 21.6, 36.0), (127.5, 19.4, 41.5), (119.7, 14.9, 50.6), (108.3, 8.4, 62.0),
                  (94.9, 0.7, 74.2), (81.2, -7.2, 86.0), (68.8, -14.4, 95.7), (59.2, -19.9, 102.2), (54.1, -22.8, 104.0), (51.6, -23.9, 104.3),
                  (50.1, -24.0, 104.9), (47.7, -24.0, 105.7), (44.6, -24.0, 106.7), (41.0, -24.0, 107.8)]
        baja = {f: (giros(*pose, 1), giros(*pose, -1)) for f, pose in enumerate(medido, 1)}
        corre, donde, brusco, (pico, natural) = corrida(rain, baja)
        self.assertGreater(min(donde[f] for f in range(6, 17)), raya - 0.004)
        self.assertEqual(brusco, [])
        self.assertLessEqual(pico, natural)
        # solo cuenta mientras festeja. A quien corre de prisa el puño le sube hasta la barbilla (el muñeco bracea hasta 67
        # grados con el codo a 85): es su braceo, delante de su hombro, y no se le abren los codos
        braceo = [(1 + 8 * i, (14 + (53 if i % 2 else -53), 8, 85)) for i in range(13)]
        self.assertGreater(max(M.ante_la_cara(M.puno_suelto(rain, "l", *g[0])) for g in escena(braceo, 90).values()), 0.9)
        self.assertEqual(max(M.libra_la_cara(rain, escena(braceo, 90), "l", n, set()).values()), 0.0)
        # y el que llega corriendo y festeja: empieza a abrirse poco antes de festejar, sin quiebre
        llega = escena([*braceo[:6], (49, alto), (61, bajo), (73, alto), (90, alto)], 90)
        corre, donde, brusco, _ = corrida(rain, llega, set(range(41, 91)))
        self.assertEqual(max(corre[f] for f in range(1, 41 - 2 * n)), 0.0)
        self.assertGreater(donde[49], raya - 0.003)
        self.assertEqual(brusco, [])
        cuelga = M.libra_la_cara(rain, escena([(1, (5, 7, 17)), (60, (7, 7, 20))], 60), "l", n, set(range(1, 61)))
        self.assertLess(max(cuelga.values()), 1e-6)
        # del brazo colgado a los puños en alto: mientras cuelga no se abre (la mano no se separa del cuerpo antes de subir)
        corre, donde, brusco, _ = corrida(rain, escena([(1, (5, 7, 17)), (40, (5, 7, 17)), (50, alto), (80, alto)], 80))
        self.assertLess(max(corre[f] for f in range(1, 41)), 0.002)
        self.assertGreater(donde[50], raya - 0.004)
        self.assertEqual(brusco, [])
        # como empieza todo festejo: toma impulso con los brazos atrás, los sube de golpe al brincar y los baja a los puños
        brinco = escena([(1, (10, 0, 20)), (8, (-38, 0, 25)), (18, (168, 18, 12)), (30, (132, 22, 35)), (42, alto), (54, bajo), (66, alto),
                         (80, alto)], 80)
        corre, donde, brusco, _ = corrida(rain, brinco)
        self.assertLess(max(corre[f] for f in range(1, 9)), 0.002)
        self.assertGreater(min(donde[f] for f in range(36, 81)), raya - 0.03)
        self.assertEqual(brusco, [])
        # al actor alto, de hombros anchos, poco: menos de la mitad que a la actriz. Con su talla del laboratorio (30 dic) los
        # hombros le quedan 7 % más juntos y el puño se le corre 4.1 centésimas (3.4 con la talla de producción); la cara de
        # cuentas (`CARA`) sigue con la medida de producción, así que se corre de más y nunca de menos. Tampoco queda brusco
        de_rain = max(corrida(rain, golpes)[0].values())
        corre, _, brusco, _ = corrida(snow, golpes)
        self.assertLess(max(corre.values()), 0.045)
        self.assertLess(max(corre.values()), de_rain / 2)
        self.assertGreater(max(corre.values()), 0.03)
        for g in (golpes, baja, llega, brinco):
            self.assertEqual(corrida(snow, g, set(range(41, 91)) if g is llega else None)[2], [])
        self.assertEqual(M.libra_la_cara(rain, {}, "l", n, set()), {})
        # la regla: lo que a la mano suelta le falta correrse para no tapar su cara, ya vestida
        self.assertTrue(0.01 <= M.TAPA_SU_CARA <= 0.03)
        self.assertEqual(M.tapan_la_cara([(1, 0.0), (2, 0.012), (3, 0.004)]), (0.0, None))
        self.assertEqual(M.tapan_la_cara([(1, 0.0), (2, 0.11), (3, 0.05)]), (0.11, 2))           # así pasaba la actriz
        self.assertEqual(M.tapan_la_cara([]), (0.0, None))
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        rumbos = actua.split("\ndef con_sus_rumbos(")[1].split("\ndef ")[0]
        self.assertIn('manos_lab3d.libra_la_cara(quien, getattr(muneco, "giros", {}), lado, ', rumbos)
        self.assertIn('getattr(muneco, "festeja", ())', rumbos)
        # qué cuadros son de festejo lo anota la pose, por la jugada que la pide
        escena_lab = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        anota = escena_lab.split("\ndef _pose_anotada(self, f: int, **a):")[1].split("\ndef ")[0]
        self.assertIn('"festeja"', anota)
        self.assertIn('== "festejar"', anota)
        suelta = escena_lab.split("\ndef _de_brazos_sueltos(jugada):")[1].split("\ndef _anotar_lo_que_llevan")[0]
        self.assertIn("jugada.__name__", suelta)
        self.assertIn("manos_lab3d.sin_doblar(", rumbos)          # el brazo gira entero desde el hombro, con el codo como iba
        self.assertLess(rumbos.index("manos_lab3d.con_sus_hombros("), rumbos.index("manos_lab3d.sin_doblar("))
        self.assertLess(rumbos.index("manos_lab3d.sin_doblar("), rumbos.index("muneca = ahora.lerp("))       # antes de mezclar las dos formas
        self.assertNotIn("FK-Head", rumbos)                       # no depende de cómo va la cabeza en ese cuadro
        # y la mano gira con el brazo. Medido el 29 dic en el festejo de voleibol de playa, ya vestido: con el brazo girado 21
        # grados y la mano como iba, la muñeca se quebraba y el puño quedaba 19 mm atrás de donde lo calcula
        # `libra_la_cara`; le faltaban 16 mm para librar la cara en el cuadro 10 (el límite es 15)
        self.assertIn("gira @ mundo @ como_va", rumbos)
        self.assertLess(rumbos.index("rotation_difference(libra - S)"), rumbos.index("gira @ mundo @ como_va"))
        self.assertLess(rumbos.index("gira @ mundo @ como_va"), rumbos.index("_brazo(act, lado, muneca, polo, como_va, f)"))
        self.assertIn(".slerp(gira.to_quaternion(), k)", rumbos)  # en la medida en que el brazo ya va suelto
        mide = actua.split("\ndef manos_ante_la_cara(act, muneco, cuadros")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.fuera_de_la_cara(", mide)
        self.assertIn("de_lleno=True", mide)
        self.assertIn('act.pb["FK-Head"]', mide)                  # se mide contra la cabeza de verdad, como va en ese cuadro
        self.assertIn("barbilla(act)", mide)
        self.assertIn("_libres(muneco, ocupadas, quien)", mide)   # solo la mano que va suelta: la que piensa toca su barbilla
        self.assertIn('getattr(muneco, "festeja", ())', mide)     # y solo mientras festeja: el braceo de quien corre no cuenta
        viste = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("A.manos_ante_la_cara(act, p, vistos, ocupadas, cuerpo(p))", viste)
        self.assertIn("manos_lab3d.tapan_la_cara(", viste)
        self.assertIn("MANO_TAPA_SU_CARA", viste)
        self.assertLess(viste.index("A.pensativo("), viste.index("A.manos_ante_la_cara("))       # se mide con todo ya puesto
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("MANO_TAPA_SU_CARA", "manos_lab3d.libra_la_cara", "manos_lab3d.sin_prisa"):
            self.assertIn(mencion, calidad)

    def test_despegar_la_mano_de_la_tela_no_le_dobla_el_codo(self):
        """Lista de SM, 114 y L21, medido el 29 dic: para despegar la mano de la tela, la muñeca se corría hacia afuera de lo
        que tocaba, y delante de un muslo inclinado eso es hacia adelante y hacia arriba. Subir la muñeca le acorta el
        brazo: el codo se doblaba de 17 a 42 grados y el antebrazo quedaba echado 37 grados al frente, con la mano
        levantada delante del muslo. La mano se corre a lo llano, sin subir ni bajar respecto a la cadera
        (`manos_lab3d.llano`), y el brazo entero gira desde su hombro con el codo como iba (`manos_lab3d.sin_doblar`),
        como un péndulo que la pierna aparta. Medido en la escena de Alemania y Austria: el antebrazo queda a 21 grados."""
        from sports import manos_lab3d as M
        arriba = (0.0, 0.0, 1.0)
        corre = M.llano((0.6 * 0.068, -0.72 * 0.068, 0.36 * 0.068), arriba)      # como salía el empuje de la tenista: 68 mm
        self.assertAlmostEqual(corre[2], 0.0, places=12)                         # ya no sube
        self.assertAlmostEqual(corre[0] / corre[1], 0.6 / -0.72, places=9)       # hacia el mismo lado
        self.assertTrue(0.070 < M._largo(corre) < 0.075)                         # y lo que hace falta para librar lo mismo
        self.assertAlmostEqual(M._punto(corre, M._uni((0.6, -0.72, 0.36))), M._largo((0.6 * 0.068, -0.72 * 0.068, 0.36 * 0.068)), places=9)
        ladeado = M.llano((0.05, 0.0, 0.0), M._uni((0.3, 0.0, 1.0)))             # el arriba es el de la cadera, no el del mundo
        self.assertAlmostEqual(M._punto(ladeado, M._uni((0.3, 0.0, 1.0))), 0.0, places=12)
        # lo que empuja casi derecho hacia arriba o hacia abajo no se libra de lado: se queda como venía
        self.assertEqual(M.llano((0.002, 0.0, 0.05), arriba), (0.002, 0.0, 0.05))
        self.assertEqual(M.llano((0.0, 0.0, 0.0), arriba), (0.0, 0.0, 0.0))
        self.assertTrue(0.2 <= M.LLANO_MIN <= 0.5)
        ya_llano = M.llano((0.03, -0.04, 0.0), arriba)
        for a, b in zip(ya_llano, (0.03, -0.04, 0.0)):
            self.assertAlmostEqual(a, b, places=12)
        # el brazo gira desde su hombro: la muñeca queda igual de lejos de él (el codo no se dobla ni se estira)
        hombro, muneca = (0.105, -0.002, 1.254), (0.150, -0.112, 0.860)          # la tenista, en metros suyos
        nueva = M.sin_doblar(hombro, muneca, (0.046, -0.055, 0.0))
        self.assertAlmostEqual(math.dist(hombro, nueva), math.dist(hombro, muneca), places=12)
        for a, b in zip(nueva, (0.191, -0.157, 0.883)):                          # donde se midió con el ensayo
            self.assertAlmostEqual(a, b, places=2)
        derecho = M._uni(M._mas(M._mas(muneca, (0.046, -0.055, 0.0)), hombro, -1.0))
        for a, b in zip(M._uni(M._mas(nueva, hombro, -1.0)), derecho):           # hacia donde se le pidió
            self.assertAlmostEqual(a, b, places=12)
        self.assertEqual(M.sin_doblar(hombro, muneca, (0.0, 0.0, 0.0)), muneca)
        self.assertEqual(M.sin_doblar(hombro, hombro, (0.01, 0.0, 0.0)), (hombro[0] + 0.01, hombro[1], hombro[2]))   # sin brazo que girar
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        falta = actua.split("\ndef _falta(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.llano(", falta)
        despega = actua.split("\ndef despegar(")[1].split("\ndef ")[0]
        con_el_brazo = actua.split("\ndef _con_el_brazo(")[1].split("\ndef ")[0]       # así mueve el vestir la mano que despega
        self.assertIn("manos_lab3d.sin_doblar(", con_el_brazo)
        self.assertIn("_con_el_brazo(S, ahora, falta)", despega)
        self.assertIn("pts = _puntos_de_la_mano(act, lado)", despega)
        self.assertIn("_falta(abajo, hay, pts, libre, arriba)", despega)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("manos_lab3d.llano", "manos_lab3d.sin_doblar"):
            self.assertIn(mencion, calidad)

    def test_la_mano_que_baja_a_colgar_se_aparta_del_muslo_desde_antes(self):
        """Lista de SM, 114, medido el 29 dic en la pregunta que abre cada video (119 y 093): la mano izquierda baja de
        debajo del codo a colgar y, al llegar, lo que hay que apartarla del muslo aparecía de golpe (0, 1, 50, 78 y 84 mm
        en cinco cuadros): llegaba al muslo, se frenaba en seco y resbalaba 10 cm sobre él, con una esquina de 53 grados
        en su camino. `despegar` mide cada cuadro por separado y la mano solo toca al final. La jugada sabe a dónde va
        esa mano (`a_colgar`: los giros del brazo ya colgado y qué parte de la bajada lleva), y quien la actúa mide desde
        el primer cuadro de la bajada cuánto tendrá que apartarse ya colgada (`actuacion_lab3d.al_ir_a_colgar`): el brazo
        gira desde el hombro esa parte (`manos_lab3d.de_paso_a_colgar`) y llega ya apartado, sin esquina. Lo que falte
        al llegar lo sigue cerrando `despegar`."""
        from sports import manos_lab3d as M
        hombro, colgada, corrida = (0.105, -0.002, 1.254), (0.150, -0.060, 0.800), (0.046, -0.055, 0.0)      # metros de la actriz
        eje, grados = M.de_paso_a_colgar(hombro, colgada, corrida, 1.0)
        ya = M._mas(hombro, M._girar(M._mas(colgada, hombro, -1.0), eje, grados))
        for a, b in zip(ya, M.sin_doblar(hombro, colgada, corrida)):           # ya colgada: justo a donde `despegar` la correría
            self.assertAlmostEqual(a, b, places=9)
        self.assertTrue(4.0 < grados < 12.0)
        self.assertAlmostEqual(M._largo(eje), 1.0, places=9)
        self.assertAlmostEqual(M._punto(eje, M._mas(colgada, hombro, -1.0)), 0.0, places=9)   # el brazo gira de lado, no sobre sí mismo
        for k in (0.25, 0.5, 0.75):                                            # de camino, la parte que lleva de la bajada
            e, g = M.de_paso_a_colgar(hombro, colgada, corrida, k)
            self.assertAlmostEqual(g, k * grados, places=9)
            self.assertEqual(e, eje)
        self.assertEqual(M.de_paso_a_colgar(hombro, colgada, corrida, 0.0)[1], 0.0)
        self.assertEqual(M.de_paso_a_colgar(hombro, colgada, corrida, -0.3)[1], 0.0)
        self.assertEqual(M.de_paso_a_colgar(hombro, colgada, corrida, 1.7)[1], grados)
        self.assertEqual(M.de_paso_a_colgar(hombro, colgada, (0.0, 0.0, 0.0), 1.0)[1], 0.0)    # nada que apartar
        self.assertEqual(M.de_paso_a_colgar(hombro, hombro, corrida, 1.0)[1], 0.0)             # sin brazo que girar
        # el mismo giro, en el brazo que todavía viene bajando: lo aparta sin doblarle ni estirarle el codo
        de_paso = (0.02, -0.25, 1.05)
        e, g = M.de_paso_a_colgar(hombro, colgada, corrida, 0.5)
        nueva = M._mas(hombro, M._girar(M._mas(de_paso, hombro, -1.0), e, g))
        self.assertAlmostEqual(math.dist(hombro, nueva), math.dist(hombro, de_paso), places=12)
        self.assertGreater(math.dist(nueva, de_paso), 0.005)
        # la jugada deja dicho a dónde va la mano que baja a colgar y qué parte de la bajada lleva
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        piensa = escena.split("\ndef pensar(")[1].split("\ndef ")[0]
        self.assertIn('setdefault("a_colgar", {"l": {}, "r": {}})["l"][f] = (', piensa)
        self.assertIn('math.radians(-cuelga["brazo_l"]), math.radians(abre), 0.0), (math.radians(-cuelga["codo_l"]), 0.0, 0.0), k)', piensa)
        self.assertIn("if f > p.pensativo[1] and not suelto:", piensa)      # a quien ya la lleva colgando no le baja (22)
        # y quien la actúa se adelanta con eso, antes de despegar lo que falte
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        adelanta = actua.split("\ndef al_ir_a_colgar(act, muneco, cuadros: list")[1].split("\ndef ")[0]
        for pide in ('getattr(muneco, "a_colgar", {})', "_colgado(act, muneco, lado, ", "_falta(abajo, hay, ", "manos_lab3d.ROPA_TOPE",
                     "manos_lab3d.de_paso_a_colgar(", "_brazo(act, lado, ", "abajo.cierra()"):
            self.assertIn(pide, adelanta, pide)
        cuelga = actua.split("\ndef _colgado(act, muneco, lado: str, ")[1].split("\ndef ")[0]
        for pide in ("manos_lab3d.con_sus_hombros(", "manos_lab3d.brazo_con(", "muneco.torso.matrix_world", "manos_lab3d.palma_a_la_pierna("):
            self.assertIn(pide, cuelga, pide)
        viste = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("A.al_ir_a_colgar(act, p, cuadros)", viste)
        self.assertLess(viste.index("A.al_ir_a_colgar(act, p, cuadros)"), viste.index("A.despegar(act, cuadros, ocupadas, llevadas, "))
        self.assertLess(viste.index("A.con_sus_rumbos("), viste.index("A.al_ir_a_colgar(act, p, cuadros)"))
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("manos_lab3d.de_paso_a_colgar", "al_ir_a_colgar"):
            self.assertIn(mencion, calidad)

    def test_mano_a_brincos_mide_el_quiebre_que_el_vestir_le_suma_al_camino_de_la_mano(self):
        """MANO_A_BRINCOS medía cuánto cambia, de un cuadro al siguiente, lo que la mano de quien actúa se aparta de la del
        muñeco. Eso marcaba como brinco un apartarse parejo (la mano que suelta poco a poco el contacto de la barbilla:
        22 mm en 093) y hasta el arranque en que la mano de quien actúa va más suave que la del muñeco (29 mm en 119), y
        dejaba pasar, por «frenar», la mano que llega a la cintura y rebota. Medido el 29 dic con las series de 12
        escenas, ya vestidas: un brinco es un quiebre que el vestir le suma al camino de la mano (lo que cambia, de un
        cuadro al siguiente, el paso de lo que se aparta de la del muñeco). Cuenta cuando pasa de `ROPA_PASO` y de la
        mitad de lo que la mano de quien actúa viaja en esos cuadros (la que va aprisa dobla más sin que se note), y solo
        si su camino queda quebrando más de una vez y cuarto lo que quiebra ahí mismo, o en el cuadro de junto, el de la
        mano del muñeco: si queda igual o más suave que la jugada, el vestir no le sumó nada que se vea (y si la jugada ya
        quiebra, es de la jugada: BRAZO_A_BRINCOS). Medir el quiebre entero de la mano de quien actúa, y no lo que el
        vestir le suma, marcaba la llegada a colgar de la mano que viene de la barbilla: frena como la del muñeco, pero
        desde más lejos (19 mm contra 12 en 093, de los que el vestir suma 8)."""
        from sports import manos_lab3d as M
        self.assertTrue(0.004 <= M.ROPA_PASO <= 0.02)
        self.assertTrue(0.4 <= M.QUIEBRE_DE_PASO <= 0.6)          # medio viaje: un doblez de unos 30 grados en un cuadro
        self.assertTrue(1.1 <= M.QUIEBRE_DE_LA_JUGADA <= 1.5)
        quieta = [(0.0, 0.0, 1.0)] * 5
        escalon = [(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.03, 0.0, 0.0), (0.03, 0.0, 0.0), (0.03, 0.0, 0.0)]
        cambio, k = M.brincos(escalon, quieta)                    # se corre 3 cm de golpe con la mano quieta
        self.assertAlmostEqual(cambio, 0.03, places=9)
        self.assertEqual(k, 1)                                    # el cuadro de en medio de los tres
        de_paso = [(0.08 * i, 0.0, 1.0) for i in range(5)]
        self.assertEqual(M.brincos(escalon, de_paso), (0.0, None))                # la misma, viajando 8 cm por cuadro: va de paso
        poquito = [(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.004, 0.0, 0.0), (0.004, 0.0, 0.0)]
        self.assertEqual(M.brincos(poquito, quieta[:4]), (0.0, None))             # menos de un paso
        self.assertEqual(M.brincos([escalon[0], escalon[1], None, escalon[3], escalon[4]], quieta), (0.0, None))    # sin medir en medio
        self.assertEqual(M.brincos([], []), (0.0, None))
        self.assertEqual(M.brincos(escalon[:2], quieta[:2]), (0.0, None))         # hacen falta tres cuadros seguidos
        # apartarse parejo no es brincar: 6 cm de lado en 8 cuadros, entrando y saliendo poco a poco, con la mano a 15 mm por cuadro
        suave = lambda x: x * x * (3 - 2 * x)
        parejo = [(0.0, 0.06 * suave(i / 8), 0.0) for i in range(9)]
        lenta = [(0.015 * i, 0.0, 1.0) for i in range(9)]
        self.assertGreater(max(M._largo(M._mas(b, a, -1.0)) for a, b in zip(parejo, parejo[1:])), M.ROPA_PASO)   # cambia 11 mm por cuadro
        self.assertEqual(M.brincos(parejo, lenta), (0.0, None))
        # la que llega y se detiene en seco mientras la del muñeco sigue de largo sí quiebra; la que frena poco a poco, no
        sigue = [(0.03 * i, 0.0, 1.0) for i in range(6)]
        en_seco = [(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (-0.03, 0.0, 0.0), (-0.06, 0.0, 0.0), (-0.09, 0.0, 0.0), (-0.12, 0.0, 0.0)]
        cambio, k = M.brincos(en_seco, sigue)
        self.assertAlmostEqual(cambio, 0.03, places=9)
        self.assertEqual(k, 1)
        frenando = [(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (-0.008, 0.0, 0.0), (-0.024, 0.0, 0.0), (-0.048, 0.0, 0.0), (-0.078, 0.0, 0.0)]
        self.assertEqual(M.brincos(frenando, sigue), (0.0, None))                 # su paso baja 8 mm por cuadro: 30, 22, 14, 6, 0
        # si la jugada ya quiebra ahí, no es del vestir: la mano del muñeco cambia de rumbo y la de quien actúa la sigue igual
        esquina = [(0.0, 0.0, 1.0), (0.04, 0.0, 1.0), (0.08, 0.0, 1.0), (0.08, 0.04, 1.0), (0.08, 0.08, 1.0)]
        igual = [(0.02, 0.0, 0.1)] * 5
        self.assertEqual(M.brincos(igual, esquina), (0.0, None))
        # ni cuando la de quien actúa va más suave que la del muñeco, aunque lo que se aparta cambie mucho
        redondea = [(0.02, 0.0, 0.1), (0.02, 0.0, 0.1), (0.005, 0.015, 0.1), (0.02, 0.0, 0.1), (0.02, 0.0, 0.1)]
        self.assertEqual(M.brincos(redondea, esquina), (0.0, None))
        # sí cuando le suma: donde la jugada quiebra 2 cm (frena), el vestir le suma 4 de lado y el camino queda quebrando 4.5
        dobla = [(0.0, 0.0, 1.0), (0.04, 0.0, 1.0), (0.08, 0.0, 1.0), (0.10, 0.0, 1.0), (0.12, 0.0, 1.0)]
        suma = [(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.04, 0.0), (0.0, 0.08, 0.0)]
        cambio, k = M.brincos(suma, dobla)
        self.assertAlmostEqual(cambio, 0.04, places=9)            # lo que el vestir suma, no el quiebre entero
        self.assertEqual(k, 2)
        # y no cuando lo que suma va con la jugada y es poco para lo que la mano viaja: la del muñeco frena 12 mm por cuadro
        # (36, 24, 12, 0) y la de quien actúa, que viene de 3 cm más lejos, frena 20 (60, 40, 20, 0): el vestir suma 8
        frena = [(0.0, 0.0, 1.0), (0.036, 0.0, 1.0), (0.060, 0.0, 1.0), (0.072, 0.0, 1.0), (0.072, 0.0, 1.0)]
        de_lejos = [(-0.048, 0.0, 0.0), (-0.024, 0.0, 0.0), (-0.008, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)]
        self.assertEqual(M.brincos(de_lejos, frena), (0.0, None))

        def medida(filas, por=1000.0):                            # [(cuadro, lo que se aparta, dónde va la del muñeco)] en metros
            return [(f, tuple(c / por for c in aparta), tuple(c / por for c in va)) for f, aparta, va in filas]
        # lo que sí era un brinco, como se midió (mm de quien actúa). La mano que bajaba a colgar y llegaba al muslo con una
        # esquina de 53 grados (093, mano izquierda, antes de `al_ir_a_colgar`)
        llegada = medida([(108, (-47, -8, 80), (120, -207, 944)), (109, (-25, -3, 80), (140, -178, 898)), (110, (-2, -17, 89), (154, -146, 858)),
                          (111, (28, -42, 100), (163, -118, 828)), (112, (55, -53, 108), (169, -100, 810)), (113, (57, -50, 107), (171, -95, 809)),
                          (114, (57, -48, 107), (172, -93, 809)), (115, (58, -51, 109), (172, -92, 809))])
        cambio, cuadro = M.brincos_de(llegada)
        self.assertEqual(cuadro, 112)
        self.assertTrue(0.025 < cambio < 0.035, cambio)
        # la primera regla de la cara, que seguía a la cabeza: el puño del festejo quebraba 4 cm al bajar (113, mano izquierda)
        cara = medida([(3, (-112, 96, -116), (352, -399, 1650)), (4, (-109, 94, -116), (336, -390, 1648)), (5, (-104, 92, -115), (304, -378, 1638)),
                       (6, (-96, 89, -111), (260, -367, 1612)), (7, (-49, 88, -107), (221, -352, 1569)), (8, (-11, 85, -101), (194, -331, 1517)),
                       (9, (8, 82, -94), (184, -310, 1467))])
        cambio, cuadro = M.brincos_de(cara)
        self.assertEqual(cuadro, 6)
        self.assertTrue(0.035 < cambio < 0.045, cambio)           # de los 47 mm que quebraba su camino, 39 eran del vestir
        # las manos que iban y venían entre dos formas en el festejo, casi quietas (113, mano izquierda, antes de `van_juntas`)
        dos_formas = medida([(40, (-12, 13, -9), (181, -349, 1284)), (41, (-19, 20, -12), (188, -350, 1266)), (42, (-26, 27, -15), (193, -350, 1254)),
                             (43, (-33, 35, -19), (195, -349, 1250)), (44, (-26, 27, -15), (196, -347, 1253)), (45, (-19, 20, -12), (197, -346, 1262))])
        cambio, cuadro = M.brincos_de(dos_formas)
        self.assertEqual(cuadro, 43)
        self.assertGreater(cambio, 0.02)
        # y la mano que llega a la cintura y rebota hacia afuera (105, mano derecha; décimas de mm): la regla de antes lo
        # descontaba en parte, por ir en contra del viaje
        cintura = medida([(10, (37, 11, 224), (-2469, -450, 8774)), (11, (24, 8, 158), (-2407, -467, 8834)), (12, (12, 5, 87), (-2339, -484, 8899)),
                          (13, (2, 1, 15), (-2269, -503, 8966)), (14, (-175, -13, 25), (-2199, -521, 9033)), (15, (-300, -60, 46), (-2132, -539, 9097)),
                          (16, (-395, -128, 64), (-2069, -556, 9156)), (17, (-438, -201, 76), (-2014, -571, 9208))], 10000.0)
        cambio, cuadro = M.brincos_de(cintura)
        self.assertEqual(cuadro, 13)
        self.assertTrue(0.017 < cambio < 0.020, cambio)
        # lo que no lo era. La mano que suelta poco a poco el contacto con la barbilla y llega a colgar, viajando hasta 6 cm
        # por cuadro (093, mano derecha): la regla de antes marcaba 22 mm. Al llegar frena 19 mm en un cuadro y la del muñeco
        # 12; el vestir suma 8, menos que un paso
        suelta = medida([(105, (60, -1, -27), (-108, -185, 1442)), (106, (70, 0, -32), (-142, -185, 1459)), (107, (71, 1, -32), (-179, -185, 1477)),
                         (108, (61, 2, -28), (-216, -185, 1495)), (109, (44, 2, -21), (-250, -186, 1514)), (110, (24, 1, -12), (-280, -186, 1531)),
                         (111, (7, 0, -4), (-304, -186, 1547)), (112, (0, 0, 0), (-317, -186, 1559)), (113, (0, 0, 0), (-320, -187, 1567)),
                         (114, (0, 0, 0), (-320, -187, 1572)), (115, (0, 0, 0), (-320, -187, 1576)), (116, (0, 0, 0), (-320, -187, 1578))])
        self.assertEqual(M.brincos_de(suelta), (0.0, None))
        # y el arranque de la mano que deja la pose de pensar (119, mano izquierda, ya con `al_ir_a_colgar`; décimas de mm): la
        # del muñeco arranca de golpe (18 mm) y la de quien actúa, más suave (3 mm); lo que se aparta cambia 15
        arranca = medida([(92, (-121, 269, -179), (-619, -2100, 11019)), (93, (-121, 268, -178), (-620, -2096, 11022)), (94, (-120, 267, -177), (-620, -2092, 11025)),
                          (95, (-132, 269, -158), (-603, -2099, 11013)), (96, (-241, 321, -36), (-464, -2176, 10896)), (97, (-403, 398, 145), (-208, -2312, 10680)),
                          (98, (-536, 452, 328), (127, -2466, 10391)), (99, (-577, 441, 473), (490, -2578, 10055))], 10000.0)
        self.assertEqual(M.brincos_de(arranca), (0.0, None))
        vestir = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.brincos_de([(m[0], m[4], m[5]) for m in serie])", vestir)
        self.assertIn("le suma a su camino un quiebre de", vestir)                # el aviso dice lo que mide
        self.assertNotIn("lo que se aparta de la del muñeco cambia", vestir)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d.QUIEBRE_DE_PASO", calidad)
        self.assertIn("manos_lab3d.QUIEBRE_DE_LA_JUGADA", calidad)

    def test_las_reglas_de_las_manos_solo_miden_a_quien_sale_a_cuadro(self):
        """En el tiro libre (082) cada quien sale en su toma: quien cobra, en los cuadros 1 a 64 y 127 a 156; el portero,
        solo en la del gol (65 a 126). El resto del tiempo van escondidos y acomodándose para la toma que sigue. Las
        reglas que miden las manos al final del vestir contaban todos los cuadros, también esos. Solo cuentan los
        cuadros en que ese personaje sale a cuadro (`futbol_lab3d.tomas_de`, `manos_lab3d.a_la_vista`): lo que nadie ve
        no es un error, y el primer cuadro de una toma no se compara con el último que estuvo escondido."""
        from sports import manos_lab3d as M
        self.assertEqual(M.a_la_vista([1, 2, 3, 4, 5, 6], None), [1, 2, 3, 4, 5, 6])          # quien no tiene tomas sale siempre
        self.assertEqual(M.a_la_vista(list(range(60, 70)), [(65, 126)]), [65, 66, 67, 68, 69])
        self.assertEqual(M.a_la_vista(list(range(60, 70)), [(1, 64), (127, 156)]), [60, 61, 62, 63, 64])
        self.assertEqual(M.a_la_vista(list(range(1, 10)), [(1, 3), (8, 20)]), [1, 2, 3, 8, 9])  # sale, se esconde y vuelve
        self.assertEqual(M.a_la_vista([1, 2, 3], [(10, 20)]), [])                             # en estos cuadros no sale
        self.assertEqual(M.a_la_vista([], [(1, 5)]), [])
        # quien espera su toma escondido y entra ya acomodado: escondido llevaba la mano pegada al muslo (el vestir se la
        # apartaba 7 cm) y en su toma la lleva libre, casi en el mismo lugar. [(cuadro, lo que se aparta la mano de quien
        # actúa, dónde va la del muñeco)], en metros
        serie = [(62, (0.07, 0.01, 0.0), (0.16, -0.1, 0.8)), (63, (0.07, 0.01, 0.0), (0.16, -0.1, 0.8)), (64, (0.07, 0.01, 0.0), (0.16, -0.1, 0.8)),
                 (65, (0.0, 0.0, 0.0), (0.18, -0.1, 0.8)), (66, (0.0, 0.0, 0.0), (0.18, -0.1, 0.8)), (67, (0.0, 0.0, 0.0), (0.18, -0.1, 0.8))]
        cambio, cuadro = M.brincos_de(serie)
        self.assertGreater(cambio, 0.05)                          # medido todo, entrar a su toma parece un brinco
        self.assertIn(cuadro, (64, 65))
        vistos = M.a_la_vista([m[0] for m in serie], [(65, 126)])
        self.assertEqual(M.brincos_de([m for m in serie if m[0] in vistos]), (0.0, None))
        futbol = (ROOT / "sports/futbol_lab3d.py").read_text(encoding="utf-8")
        de = futbol.split("\ndef tomas_de(")[1].split("\ndef ")[0]
        self.assertIn("for cosas, f0, f1 in TOMAS", de)           # las tomas en que esa cosa se ve, como las anotó `solo_en`
        self.assertIn("is cosa", de)                              # esa misma, no una que se le parezca
        self.assertIn("or None", de)                              # quien no tiene tomas sale siempre
        vestir = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("vistos = manos_lab3d.a_la_vista(cuadros, F.tomas_de(p))", vestir)
        for mide in ("A.en_la_ropa(act, vistos)", "A.palmas_al_colgar(act, p, vistos, ocupadas, cuerpo(p))",
                     "A.manos_ante_la_cara(act, p, vistos, ocupadas, cuerpo(p))", "A.medir_munecas(act, vistos, p)",
                     "A.medir_dedos(act, lado, vistos)"):
            self.assertIn(mide, vestir, mide)
            self.assertLess(vestir.index("vistos = manos_lab3d.a_la_vista("), vestir.index(mide), mide)
        self.assertLess(vestir.index("A.pensativo("), vestir.index("vistos = manos_lab3d.a_la_vista("))    # se viste entero; solo se mide lo que sale
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d.a_la_vista", calidad)
        self.assertIn("futbol_lab3d.tomas_de", calidad)

    def test_la_mano_que_lleva_la_raqueta_tambien_se_despega_del_short(self):
        """Lista de SM, 114, medido el 29 dic en la tenista que espera con la raqueta abajo: el puño que la lleva entraba
        37 mm en el short y el mango atravesaba la tela. La mano que lleva algo no se despegaba: lo que lleva se habría
        quedado atrás. Lo que una sola mano lleva en el puño y se va con ella (la raqueta, lo que se lanza: un agarre con
        `brazos`) se despega igual que la mano libre, y la cosa gira con el brazo desde el hombro, con su clave en ese
        cuadro: sigue en el puño como iba. No mientras la otra mano la sostiene por el cuello (en espera): ahí va entre
        las dos."""
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        despega = actua.split("\ndef despegar(")[1].split("\ndef ")[0]
        self.assertIn("llevadas: dict | None = None", despega)
        self.assertIn('f in lleva["cuadros"]', despega)                      # esa mano, en los cuadros en que la lleva sola
        self.assertIn("_girar_cosa(lleva, S, gira, f)", despega)             # con el mismo giro que el brazo, desde el hombro
        self.assertLess(despega.index("_brazo(act, lado, muneca"), despega.index("_girar_cosa(lleva, S, gira, f)"))
        gira = actua.split("\ndef _girar_cosa(")[1].split("\ndef ")[0]
        for pide in ('lleva["ruta"][f] = ', "gira @ (centro - hombro)", "gira @ giro", "matrix_world", 'keyframe_insert("location", frame=f)',
                     'keyframe_insert("rotation_quaternion", frame=f)', "negate()"):
            self.assertIn(pide, gira, pide)
        viste = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        arma = viste.split("llevadas = {}")[1].split("A.despegar(")[0]
        for pide in ('ag.get("brazos")', 'len(ag["manos"]) == 1', 'ag.get("lleva")', '"en_el_cuello"', '"cosa"', '"ruta"', '"cuadros"'):
            self.assertIn(pide, arma, pide)
        self.assertIn("A.despegar(act, cuadros, ocupadas, llevadas, ", viste)
        # lo que se mide con la raqueta ya en su lugar va después: la otra mano en el cuello y la mano en la ropa
        self.assertLess(viste.index("A.despegar(act, cuadros, ocupadas, llevadas, "), viste.index("sostiene_el_cuello(act, p, cuadros)"))
        self.assertLess(viste.index("A.despegar(act, cuadros, ocupadas, llevadas, "), viste.index("A.en_la_ropa(act, vistos)"))
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("lo que lleva gira con el brazo", calidad)

    def test_el_portero_de_hockey_alcanza_su_palo(self):
        """29 dic, con la regla nueva COSA_FUERA_DE_LA_MANO: el palo del portero de hockey quedaba a 36 mm de la mano de
        quien lo actúa. La jugada mandaba la mano del palo a un punto fijo junto a la rodilla, que el muñeco alcanza
        apenas; el actor alto tiene los hombros 8 cm más arriba y su brazo no llega (le faltaban de 71 a 77 mm), así que
        iba estirado del todo hacia un palo que se quedaba donde va la mano del muñeco. Las dos manos del portero van a
        donde alcanza quien lo actúa, con sus medidas (`manos_lab3d.al_alcance`), y el palo y el guante se van con ellas."""
        from sports import manos_lab3d as M
        cuerpos = _cuerpos()
        junto_a_la_rodilla = (-0.30, -0.36, 0.02)                 # a donde iba la mano del palo, en el torso del muñeco
        for quien in (cuerpos["snow"], cuerpos["rain"]):
            hombro = (-quien["hombro"][0], quien["hombro"][1], quien["hombro"][2])
            largo = quien["brazo"] + quien["antebrazo"]
            self.assertGreater(math.dist(junto_a_la_rodilla, hombro), largo)                 # no llegaba
            va = M.al_alcance(junto_a_la_rodilla, hombro, largo)
            self.assertLess(math.dist(va, hombro), 0.97 * largo)                             # ya llega, con el codo algo doblado
            self.assertGreater(math.dist(va, hombro), 0.93 * largo)                          # y sin quedarse corto de más
            en_linea = M._largo(M._cruz(M._uni(M._mas(va, hombro, -1.0)), M._uni(M._mas(junto_a_la_rodilla, hombro, -1.0))))
            self.assertLess(en_linea, 1e-9)                                                  # en la misma línea desde su hombro
            del_muneco = (-cuerpos[None]["hombro"][0], cuerpos[None]["hombro"][1], cuerpos[None]["hombro"][2])
            self.assertLess(math.dist(va, del_muneco), 0.985 * (cuerpos[None]["brazo"] + cuerpos[None]["antebrazo"]))   # y el muñeco también
        cerca = (-0.25, -0.2, 0.3)
        self.assertEqual(M.al_alcance(cerca, (-0.2145, 0.0075, 0.5613), 0.553), cerca)       # lo que ya alcanza no se mueve
        self.assertEqual(M.al_alcance(cerca, cerca, 0.5), cerca)
        self.assertTrue(0.93 <= M.ALCANZA <= 0.97)
        hockey = (ROOT / "sports/hockey_lab3d.py").read_text(encoding="utf-8")
        portero = hockey.split("\ndef portero(")[1]
        self.assertIn("cuerpo(p)", portero)
        self.assertEqual(portero.count("manos_lab3d.al_alcance("), 2)                        # la del palo y la del guante
        self.assertLess(portero.index("manos_lab3d.al_alcance("), portero.index("P._brazo_hacia("))
        self.assertIn('p.lleva = {"l": set(), "r": set(range(1, frames + 1))}', portero)     # la del palo no va suelta nunca
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("H.cuerpo = cuerpo", escena)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d.al_alcance", calidad)

    def test_cada_escena_para_a_su_gente_con_los_pies_distintos(self):
        """Fila 26 de la lista del 28 dic: «la separación entre los pies resulta demasiado uniforme entre distintas escenas»."""
        from sports import piernas_lab3d as L
        self.assertGreaterEqual(len(L.POSTURAS), 4)
        abren = [a["planta"] + a["libre"] for a in L.POSTURAS]
        for i, a in enumerate(abren):
            for b in abren[:i]:
                self.assertGreater(abs(a - b), 0.019)                          # más de 3 cm de una persona de verdad
        for a in L.POSTURAS:                                                 # los pies ni se enciman ni quedan de zancada
            self.assertTrue(0.09 <= a["planta"] <= 0.125 and 0.10 <= a["libre"] <= 0.20 and 0.03 <= a["delante"] <= 0.13, a)
        # dos personas de la misma escena no se paran igual, y dos escenas seguidas del mismo Short tampoco
        for escena in range(20):
            self.assertNotEqual(L.postura("111", escena, 0), L.postura("111", escena, 1))
            self.assertNotEqual(L.postura("111", escena, 0), L.postura("111", escena + 1, 0))

    def test_la_cara_cambia_durante_la_escena_y_de_lejos_se_exagera(self):
        """Filas 154 y 37 de la lista del 28 dic: la misma expresión en las cuatro capturas; la del jugador del fondo no se entiende."""
        from sports import lab3d
        cinco = lab3d.caras_vivas([(1, "amable")], 150, 30)
        self.assertEqual(cinco[0], (1, "amable"))
        self.assertGreater(len({c for _, c in cinco}), 1)
        for (a, x), (b, y) in zip(cinco, cinco[1:]):
            self.assertNotEqual(x, y)
            self.assertGreaterEqual(b - a, 20)                               # ninguna dura menos de dos tercios de segundo
        self.assertEqual(lab3d.caras_vivas([(1, "amable")], 60, 30), [(1, "amable")])       # en dos segundos no hace falta
        for seria in ("atento", "triste", "duda"):                             # quien se concentra, pierde o piensa no sonríe a media jugada
            self.assertNotIn("sonrisa", {c for _, c in lab3d.caras_vivas([(1, seria)], 200, 30)})
        ya = [(1, "atento"), (40, "feliz"), (90, "amable")]
        self.assertEqual(lab3d.caras_vivas(ya, 120, 30), ya)                    # la que ya cambia se queda como estaba
        self.assertEqual(lab3d.exagera(0.14), 1.0)                            # la cabeza grande en el cuadro: la cara de siempre
        self.assertAlmostEqual(lab3d.exagera(0.03), 1.7)
        self.assertTrue(1.0 < lab3d.exagera(0.07) < 1.7)

    def test_de_dia_manda_el_sol(self):
        """Filas 155 y 156 de la lista del 28 dic: lo blanco sin forma y la cara pareja. Medido el 30 dic en 111 y 119: con esta
        mezcla el lado de la cara que da al sol es de 1.8 a 2.8 veces el otro (antes, de 1.45 a 2.1)."""
        from sports import config, lab3d
        m = lab3d.MEZCLA_DE_DIA
        self.assertGreater(m["sol"] / 4.2, 1.3)
        self.assertLess(m["lamparas"] / 0.3, 0.4)
        self.assertLess(m["cielo"], 0.6)
        with open(config.ROOT / "sports/escena_lab3d.py", encoding="utf-8") as f:
            escena = f.read()
        for parte in m:                                                      # y es la que usa la escena
            self.assertIn(f'lab3d.MEZCLA_DE_DIA["{parte}"]', escena)

    def test_los_uniformes_de_1982_llevan_lo_que_los_distingue(self):
        """Filas 112, 117, 122, 123 y 218 de la lista del 28 dic, comparadas el 30 dic con cuadros de los dos partidos."""
        from sports import lab3d
        f = lab3d.fichas({"equipo": "GER-1982", "rival": "AUT-1982"})
        self.assertEqual(f["suyo"][0]["uniforme"]["franjas"], "#16161c")            # Alemania: franjas negras del cuello a la manga
        self.assertEqual(f["rival"][0]["uniforme"]["franjas"], "#f7f7f5")           # Austria: blancas, y el puño blanco
        self.assertEqual(f["rival"][0]["uniforme"]["puno"], "#f7f7f5")
        arg = lab3d.fichas({"equipo": "ALG-1982"})["suyo"][0]["uniforme"]            # Argelia: los costados blancos, también en el short,
        self.assertEqual((arg["costados"], arg["costado_short"]), ("#f7f7f5", "#f7f7f5"))    # que así no se funde con la playera
        self.assertEqual(lab3d.FRANJAS, 2)                                         # dos, no las tres de una marca
        self.assertNotIn("franjas", lab3d.fichas({"equipo": "MEX"})["suyo"][0]["uniforme"])

    def test_en_la_escena_del_marcador_hay_mas_futbolistas(self):
        """Fila 127 de la lista del 28 dic: «la representación del partido carece de otros futbolistas visibles»."""
        from sports import lab3d
        self.assertEqual({suyo for suyo, *_ in lab3d.EN_LA_CANCHA}, {True, False})         # de los dos equipos
        for _, a, b, tarda in lab3d.EN_LA_CANCHA:
            self.assertGreater(math.dist(a, b), 2.5)                                 # llegan de fuera del cuadro
            self.assertLess(2 * math.dist(a, b) / tarda, 2.0 * 2.05)                 # sin pasar de correr a caminar al frenar
            self.assertTrue(2.2 < abs(b[0]) < 2.7, b)                                # a los lados de los de adelante, enteros en el cuadro:
            self.assertTrue(2.0 < b[1] < 3.6, b)                                     # más afuera, la orilla partía a uno por la mitad (30 dic)

    def test_los_estadios_tienen_nombre_uso_y_orillas_con_piezas(self):
        """Filas 118, 174, 175, 177 y 178 de la lista del 28 dic."""
        from sports import detalle_lab3d as Y, sedes_lab3d as SE
        futbol = [k for k, f in SE.sedes().items() if f["lugar"] in ("estadio", "tenis")]
        self.assertEqual([k for k in futbol if k not in Y.LETREROS], [])                # cada estadio, su nombre
        self.assertGreaterEqual(len(Y.BANDERAS["molinon-1982"]), 4)                    # España 82: las banderas de su grupo
        for clave in ("molinon-1982", "azteca", "roland-garros", "camp-nou"):
            im = SE.telon(clave)
            self.assertGreater(Y.variacion(im, SE.PISO - 50, SE.PISO - 6), Y.MURO_VIVO, clave)
            self.assertIn(clave, SE.LETREROS_PUESTOS)
        piezas = SE.REMATES_PUESTOS
        self.assertGreater(len(piezas) * SE.CW / SE.W, Y.TECHO_VIVO)
        self.assertGreater(len({que for _, que in piezas}), 3)
        separa = [b[0] - a[0] for a, b in zip(piezas, piezas[1:])]
        self.assertGreater(max(separa) / min(separa), 1.5)                              # sin un paso parejo

    def test_el_taller_tiene_herramientas_con_forma_y_tablas_distintas(self):
        """Filas 68 y 69 de la lista del 28 dic: herramientas de cajas y tubos, y un piso con todas las tablas iguales."""
        from PIL import Image, ImageStat
        from sports import detalle_lab3d as Y
        sierra, llave, cabeza = Y.perfil_serrucho(1.1), Y.perfil_llave(1.1), Y.perfil_martillo(0.5)
        self.assertGreater(len(sierra), 30)                                   # los dientes
        self.assertGreater(max(z for x, z in sierra if x < 0.05) - min(z for x, z in sierra if x < 0.05),
                           1.5 * (max(z for x, z in sierra if x > 1.0) - min(z for x, z in sierra if x > 1.0)))    # más angosto en la punta
        self.assertGreater(len(llave), 16)                                    # la boca abierta
        self.assertGreater(len(cabeza), 8)                                    # la uña
        im = Y.tablas(Image, (150, 100, 62), 1024, 1024, 20)
        w = 1024 // 20
        tonos = [ImageStat.Stat(im.crop((int(k * 51.2) + 8, 100, int(k * 51.2) + w - 6, 170)).convert("L")).mean[0] for k in range(20)]
        self.assertGreater(max(tonos) - min(tonos), 25)                       # tablas claras y oscuras
        dentro = [ImageStat.Stat(im.crop((int(k * 51.2) + 8, 0, int(k * 51.2) + w - 6, 1024)).convert("L")).stddev[0] for k in range(20)]
        self.assertGreater(min(dentro), 5)                                    # y ninguna lisa

    def test_la_medida_chica_se_ve_en_la_mano_y_en_lo_que_se_mide(self):
        """Filas 56 y 199 de la lista del 28 dic: «2 MILÍMETROS» llenaba el cuadro y nada decía qué se mide ni cuánto es."""
        from sports import lab3d, manos_lab3d as M
        sc = {"narration_es": "Lo rojo es ladrillo molido, y la capa mide apenas unos dos milímetros.",
              "dibujo": {"lugar": "tenis", "accion": "senalar", "cifra": {"valor": "2", "etiqueta": "MILÍMETROS"}}}
        plan = lab3d.plan_3d(sc, 1, "tenis")
        self.assertEqual(plan.get("aparato"), "ladrillo")
        self.assertTrue(lab3d.medida_chica(plan["cifra"]))
        self.assertFalse(lab3d.medida_chica({"valor": "40", "etiqueta": "TONELADAS"}))
        self.assertFalse(lab3d.medida_chica({"valor": "85", "etiqueta": "CENTÍMETROS"}))
        self.assertNotIn("aparato", lab3d.plan_3d({**sc, "narration_es": "La capa mide dos milímetros."}, 1, "tenis"))
        self.assertEqual(M.revisar(M.FORMAS["poquito"]), [])

    def test_el_tercio_de_arriba_no_queda_vacio(self):
        """Filas 46, 190 y L8 de la lista del 28 dic: cielo de sobra arriba, y distinto en cada escena."""
        from sports import lab3d
        self.assertLess(lab3d.ASIENTO_ENTERO, 0.4)                                        # la holgura va abajo, bajo los botones
        self.assertEqual(lab3d.arriba_vacio([0.16, 0.2, 0.24]), 0.0)
        self.assertAlmostEqual(lab3d.arriba_vacio([0.38, 0.4, 0.2]), 0.4)                 # más de media toma
        self.assertEqual(lab3d.arriba_vacio([0.38, 0.2, 0.2]), 0.0)                       # de paso no cuenta
        self.assertEqual(lab3d.arriba_vacio([]), 0.0)
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertTrue('"ARRIBA_VACIO"' in escena)

    def test_dos_escenas_seguidas_en_el_mismo_lugar_se_ven_del_mismo_lado(self):
        """Fila 224 de la lista del 28 dic: la raya del campo se inclinaba al revés de una escena a la siguiente."""
        from sports import lab3d
        guion = {"scenes": [{"dibujo": {"lugar": "pregunta", "accion": "pensar"}}, {"dibujo": {"lugar": "bandera", "pais": "ALG"}},
                            {"dibujo": {"lugar": "estadio", "sede": "molinon-1982", "accion": "juntos"}},
                            {"dibujo": {"lugar": "estadio", "sede": "molinon-1982", "accion": "senalar"}},
                            {"dibujo": {"lugar": "estadio", "sede": "azteca", "accion": "presentar"}}]}
        self.assertEqual([d["bloque"] for d in lab3d.elenco(guion)], [0, 1, 2, 2, 3])
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertTrue('(BLOQUE[0] + salto) % 2' in escena)

    def test_en_el_marcador_nadie_esta_en_el_punto_de_saque(self):
        """Fila 223: con el círculo central debajo parecía un saque con el rival pegado al balón."""
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertTrue('or lejos_del_saque(plan, deporte):\n        campo_png = F.pasto(campo_png)' in escena)

    def test_la_red_de_el_molinon_es_la_de_1982(self):
        """Fila 226: la caja de hoy no es la portería del partido. En el cuadro del Argelia contra Alemania (junio de 1982, el mismo
        estadio) el techo de la red es corto, la de atrás cae hacia afuera y no hay marco de caja; a media altura lleva una cuerda."""
        from sports import lab3d
        vieja, hoy = lab3d.red_de("molinon-1982"), lab3d.red_de(None)
        self.assertLess(vieja["techo"], 0.6 * hoy["techo"])                      # el techo, corto
        self.assertTrue(vieja["cuerda"] and not hoy["cuerda"])
        self.assertAlmostEqual(lab3d.hondo_de_red(vieja, 0.0), 1.0)              # abajo, igual de honda
        self.assertAlmostEqual(lab3d.hondo_de_red(vieja, 1.0), vieja["techo"])
        self.assertAlmostEqual(lab3d.hondo_de_red(hoy, 0.5), 1.0)

    def test_el_numero_no_manda_sobre_la_accion(self):
        """Filas 119, 142 y 184: «10» y «2» crecían hasta 1.45 veces para llenar el ancho y salían más altos que «1982»."""
        from sports import lab3d
        self.assertAlmostEqual(lab3d.talla_del_numero(2.6, "senalar") * 2.6, lab3d.ALTO_NUMERO)
        self.assertLess(lab3d.talla_del_numero(2.6, "peloteo"), lab3d.talla_del_numero(2.6, "senalar"))      # en la jugada, menos
        self.assertEqual(lab3d.talla_del_numero(1.2, "senalar"), 1.0)                                       # nunca lo agranda
        self.assertLess(lab3d.GRUESO_NUMERO, 0.8)
        self.assertGreater(lab3d.ALTO_NUMERO_JUGADA, 1.4)                                                    # la cifra sigue grande (SM)

    def test_el_numero_del_fondo_se_sigue_leyendo(self):
        """SM: «cifras grandes con su etiqueta». Sobre la tribuna, a la talla de los de adelante, «40» medía el 6 % del cuadro."""
        from sports import lab3d
        self.assertGreater(lab3d.talla_del_numero(3.0, "peloteo", al_fondo=True) * 3.0, 1.35 * lab3d.ALTO_NUMERO_JUGADA)
        self.assertEqual(lab3d.talla_del_numero(1.2, "peloteo", al_fondo=True), 1.0)

    def test_no_todos_piensan_igual(self):
        """Fila 22: el tenista y el futbolista pensaban con la misma pose, el puño en la barbilla y el otro brazo cruzado."""
        from sports import lab3d
        self.assertNotEqual(lab3d.como_piensa("futbol"), lab3d.como_piensa("tenis"))
        todos = [lab3d.como_piensa(d) for d in ("futbol", "basquet", "tenis", "beisbol", "golf", "voleibol", "natacion", "ciclismo", "atletismo", "hockey")]
        self.assertEqual({c: todos.count(c) for c in set(todos)}, {"cruzado": 5, "suelto": 5})

    def test_el_festejo_es_de_todo_el_cuerpo(self):
        """Filas 24 y 95: festejaba solo con los brazos. El pecho se abre con el puño arriba y la cadera va al lado contrario."""
        from sports import piernas_lab3d as L
        arriba, abajo = L.cuerpo_del_festejo(35, 165, -5, -4), L.cuerpo_del_festejo(35, 110, -5, 6)
        self.assertLess(arriba["inclina"], -8)                    # se echa atrás con el puño arriba
        self.assertGreater(abajo["inclina"], 6)                   # y se cierra al bajarlo
        self.assertNotAlmostEqual(arriba["gira"], abajo["gira"], delta=4)
        self.assertGreater(arriba["cadera"], 2.0)                 # el torso va a un lado y la cadera al otro
        self.assertLess(L.cuerpo_del_festejo(35, 165, 5, -4)["cadera"], -2.0)
        quieto = L.cuerpo_del_festejo(0, 0, 0, 0)
        self.assertTrue(all(abs(v) < 1e-9 for v in quieto.values()))
        # la cadera se corre y los pies se quedan: lo que se mueve es lo que las piernas giran
        self.assertAlmostEqual(L.corre_la_cadera(3.0, 1.0), math.sin(math.radians(3.0)))

    def test_la_suela_es_lo_de_abajo_del_calzado(self):
        """L37: de espaldas los tenis eran un bloque de un color. Los anillos de la malla de los dos (medidos el 30 dic)."""
        from sports import talla_lab3d as T
        for bajo, dentro, fuera in ((0.0012, 0.0191, 0.0218), (-0.0018, 0.0167, 0.0196)):
            self.assertTrue(T.es_suela(dentro, bajo))
            self.assertFalse(T.es_suela(fuera, bajo))
        self.assertTrue(T.es_talon((0.075, 0.040, 0.05), 0.0467, 0.075))
        self.assertFalse(T.es_talon((0.075, 0.0, 0.05), 0.0467, 0.075))
        self.assertFalse(T.es_talon((0.11, 0.040, 0.05), 0.0467, 0.075))

    def test_el_balon_bajo_el_brazo_se_arrima_a_la_cadera(self):
        """Fila 132: entre el balón y la cadera quedaba un hueco y parecía colgado de la mano, en el aire."""
        from sports import manos_lab3d as M
        self.assertAlmostEqual(M.arrima(0.045), 0.045 - M.PEGADO_A_LA_CADERA)
        self.assertEqual(M.arrima(M.PEGADO_A_LA_CADERA), 0.0)
        self.assertEqual(M.arrima(-0.01), 0.0)                    # si ya la toca, se queda
        self.assertEqual(M.arrima(0.5), M.ARRIMA_LO_MAS)          # un número absurdo no lo manda al otro lado del cuerpo
        texto = open("sports/escena_lab3d.py", encoding="utf-8").read()
        self.assertTrue("BALON_LEJOS_DE_LA_CADERA" in texto)

    def test_quien_juega_golf_lleva_el_palo_con_las_dos_manos(self):
        """30 dic, guion 160 (escena 3), visto en dos cuadros: quien pega iba con las manos abiertas a 41 mm del palo, el palo se
        perdía detrás de su espalda y un zapato se hundía 29 mm. Se recorre cuadro por cuadro con las medidas de cada quien."""
        from sports import golf_lab3d as G, manos_lab3d as M
        angulo = lambda a, b: math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(M._uni(a), M._uni(b)))))))
        fps, golpe = 30, 0
        for nombre, quien in _cuerpos().items():
            antes, cabeza, palos = None, {}, {}
            for k in range(-28, 200):
                p = G.pose(k / fps)
                b = G.brazos(quien, p)
                palos[k] = b["palo"]
                self.assertAlmostEqual(math.dist(b["agarre"], b["talon"]), G.largo(quien), places=6)
                for lado in "lr":
                    m, donde = b[lado], (nombre, k, lado)
                    self.assertLess(m["falta"], 0.008, donde)                                    # la mano alcanza el palo
                    self.assertEqual(M.sobra(m["flexion"], m["desvio"], M.MUNECA), 0.0, donde)
                    self.assertLess(math.hypot(m["flexion"] / 55.0, m["desvio"] / (20.0 if m["desvio"] > 0 else 32.0)), 0.85, donde)
                    self.assertGreater(min(m["giro"] + M.GIRO["pronacion"], M.GIRO["supinacion"] - m["giro"]), 9.0, donde)
                    self.assertGreater(180.0 - angulo(M._mas(m["codo"], m["hombro"], -1.0), M._mas(m["muneca"], m["codo"], -1.0)),
                                       M.CODO_CERRADO, donde)
                    if antes:
                        self.assertLess(math.dist(m["muneca"], antes[lado]["muneca"]), 0.15, donde)
                        self.assertLess(abs(m["giro"] - antes[lado]["giro"]), 12.0, donde)
                cabeza[k] = (b["talon"][0] + p["raiz"], b["talon"][1], b["talon"][2] + p["alto"])      # vista desde sus pies
                self.assertLess(b["agarre"][2] + p["alto"], 1.35, (nombre, k))                   # las manos no pasan del pecho
                antes = b
            for k in (-28, -24, 0):                                                              # en el pasto, junto a la pelota
                self.assertAlmostEqual(cabeza[k][2], G.MEDIA_CABEZA, delta=0.01, msg=(nombre, k))
            self.assertTrue(all(z >= G.MEDIA_CABEZA - 0.01 for _, _, z in cabeza.values()), nombre)
            self.assertLess(min(x for x, _, _ in cabeza.values()), -0.8)
            self.assertGreater(max(x for x, _, _ in cabeza.values()), 0.7)                       # y sigue hacia la bandera
            self.assertTrue(all(y < -0.3 for _, y, _ in cabeza.values()), nombre)                # siempre a la vista, enfrente
            ejes = G.ejes(palos, golpe)
            self.assertLess(angulo(ejes[0][1], (1.0, 0.0, 0.0)), 25.0)                           # la cara, hacia la bandera
            self.assertTrue(all(angulo(ejes[k][0], ejes[k - 1][0]) < 45.0 for k in ejes if k - 1 in ejes), nombre)
            for t0 in (1.7 + 0.1 * k for k in range(40)):                                        # y no se queda de estatua
                poses = [G.pose(t0 + 0.1 * k) for k in range(21)]
                puntos = [[a + b for a, b in zip(G.brazos(quien, q)["agarre"], (q["raiz"], 0.0, q["alto"]))] for q in poses]
                self.assertGreater(max(math.dist(q, puntos[0]) for q in puntos), 0.042, (nombre, t0))
        self.assertLess(G.pose(-0.5)["ve"][2], -0.5)                                             # ve la pelota y luego la bandera
        self.assertGreater(G.pose(1.0)["ve"][0], 0.7)
        self.assertLess(G.pose(3.5)["ve"][1], -0.9)
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("P.swing_golf = ", escena)
        self.assertIn("P.palo_golf = ", escena)

    def test_quien_patina_lleva_el_palo_sin_quebrar_la_muneca(self):
        """30 dic, control con actores de 114, 144 y 163: al juntar la jugada nueva de quien patina con el disco, sus muñecas iban
        hasta 10.6 grados más de lado de lo que dan. El palo iba en el mismo lugar para todos los cuerpos. Se mide con el torso
        de seis momentos de la zancada, sacados de la escena: (ejes, lugar, de qué lado va el disco, lo que sube)."""
        from sports import patin_lab3d as S, manos_lab3d as M
        torsos = (
            (((0.999, 0.027, 0.019), (-0.012, 0.829, -0.559), (-0.031, 0.559, 0.829)), (0.016, 0.0, 0.8), 0.66, 0.007),
            (((0.996, -0.001, -0.092), (-0.051, 0.83, -0.555), (0.077, 0.558, 0.827)), (-0.04, 0.0, 0.777), 0.22, -0.009),
            (((0.992, 0.125, 0.017), (-0.094, 0.821, -0.563), (-0.085, 0.557, 0.826)), (0.044, 0.0, 0.777), -0.28, -0.009),
            (((0.99, 0.083, -0.113), (-0.131, 0.833, -0.538), (0.05, 0.547, 0.836)), (-0.026, 0.0, 0.8), -0.71, 0.007),
            (((0.988, 0.132, -0.078), (-0.153, 0.881, -0.447), (0.01, 0.454, 0.891)), (-0.005, 0.0, 0.806), -0.96, 0.011),
            (((0.986, 0.167, -0.013), (-0.154, 0.876, -0.457), (-0.065, 0.453, 0.889)), (0.034, 0.0, 0.784), -0.98, -0.004))
        for nombre, quien in _cuerpos().items():
            como = S.de(quien)
            self.assertAlmostEqual(math.dist(como["punta"], como["hoja"]), como["largo"], delta=0.02)          # el palo mide lo que dice
            for k, (rota, torso, disco, sube) in enumerate(torsos):
                b = S.brazos(quien, rota, torso, disco, sube)
                barbilla = [sum(r * v for r, v in zip(fila, quien["barbilla"])) + d for fila, d in zip(rota, torso)]
                for lado in "lr":
                    m, donde = b[lado], (nombre, k, lado)
                    self.assertLess(m["falta"], 0.008, donde)
                    self.assertLess(math.hypot(m["flexion"] / 55.0, m["desvio"] / (20.0 if m["desvio"] > 0 else 32.0)), 0.85, donde)
                    self.assertGreater(min(m["giro"] + M.GIRO["pronacion"], M.GIRO["supinacion"] - m["giro"]), 9.0, donde)
                    self.assertGreater(math.dist(m["centro"], barbilla), 0.18, donde)                          # ni junto a la cara
                    alto, ante = (M._uni(M._mas(m[b_], m[a_], -1.0)) for a_, b_ in (("hombro", "codo"), ("codo", "muneca")))
                    self.assertLess(math.degrees(math.acos(M._punto(alto, ante))), 125.0, donde)               # ni doblado de más
                    afuera, abajo = (1 if lado == "l" else -1) * m["polo"][0], -m["polo"][2]
                    self.assertGreater(afuera, 0.15, donde)            # el codo sale a su lado y no sube: ni se mete al cuerpo
                    self.assertGreater(abajo, 0.05, donde)             # ni se dobla al revés (114, con quien es más bajo)
        hockey = (ROOT / "sports/hockey_lab3d.py").read_text(encoding="utf-8")
        jugada = hockey.split("\ndef patinar(")[1].split("\ndef ")[0]
        self.assertIn("patin_lab3d.brazos(cuerpo(p)", jugada)
        self.assertNotIn("def _puno(", hockey)                     # el puño que se atravesaba sin ver la muñeca ya no está

    def test_quien_disparo_en_hockey_sigue_vivo(self):
        """ESCENA_QUIETA en 114 (escenas 1 y 2), 30 dic: después del disparo solo respiraba (0.067 en dos segundos)."""
        from sports import talla_lab3d, tiro_lab3d as T
        for nombre, quien in talla_lab3d.CUERPO.items():             # también con los actores: su brazo es más corto
            for t0 in (1.0 + 0.1 * k for k in range(45)):            # desde cualquier momento, no solo en unos cuantos
                poses = [T.pose(t0 + 0.1 * k) for k in range(21)]
                puntos = [[a + b for a, b in zip(T.brazos(quien, q)["puno"], (q["raiz"], 0.0, q["alto"]))] for q in poses]
                self.assertGreater(max(math.dist(q, puntos[0]) for q in puntos), 0.042, (nombre, t0))      # la regla pide 0.03

    def test_la_camara_busca_una_toma_sin_cielo_de_sobra(self):
        """ARRIBA_VACIO en el cierre de 095 y 096 (30 dic): en plano medio, con el objeto a un lado, el ancho manda y la persona
        quedaba en la mitad de abajo. La cámara tiene que contarlo como una falla de la toma, con menos margen que el control."""
        from sports import lab3d
        self.assertEqual(lab3d.vacias([0.1, 0.2, 0.28, 0.41, 0.29]), 0)            # solo una de cinco: pasa
        self.assertEqual(lab3d.vacias([0.41, 0.40, 0.39, 0.38, 0.36]), 5)
        self.assertEqual(lab3d.vacias([lab3d.MAX_ARRIBA_VACIO - 0.005] * 5), 5)      # al filo ya no la da por limpia
        self.assertEqual(lab3d.vacias([]), 0)

    def test_una_toma_limpia_se_mira_en_todos_los_cuadros_del_control(self):
        """NUMERO_PEGADO_A_LA_CABEZA en 140 (escena 3), con el actor, 30 dic: entre un cuarto de toma y el siguiente la cabeza
        subía y el «11» quedaba a 3.9 % del alto del cuadro. La cámara la daba por limpia: no miraba esos cuadros."""
        from sports import lab3d
        self.assertEqual(lab3d.cuadros_del_texto(100), list(range(lab3d.entran_los_textos(100), 101, 6)))
        texto = open("sports/escena_lab3d.py", encoding="utf-8").read()
        toma = texto.split("\ndef _malas_en_la_toma(")[1].split("\ndef ")[0]
        control = texto.split("\ndef revisar_textos(")[1].split("\ndef ")[0]
        for quien in (toma, control):
            self.assertTrue("lab3d.cuadros_del_texto(frames)" in quien)

    def test_la_pista_y_la_carretera_llevan_grano(self):
        """Lo que faltaba de la 162 y la 164: su piso se mueve bajo los corredores y el grano tiene que ir pegado a él."""
        from sports import suelo_lab3d as Z
        self.assertEqual(Z.del_que_se_mueve("ciclismo", None), "asfalto")
        self.assertEqual(Z.del_que_se_mueve("atletismo", "arcilla"), "arcilla")          # el tartán
        self.assertIsNone(Z.del_que_se_mueve("natacion", None))                          # el fondo de la alberca, no
        self.assertIn("asfalto", Z.GRANO)
        self.assertLess(Z.GRANO["asfalto"]["fino"][1], Z.GRANO["arcilla"]["fino"][1])
        texto = open("sports/escena_lab3d.py", encoding="utf-8").read()
        self.assertTrue('con=bpy.data.objects.get("mundo")' in texto)

    def test_cada_deporte_tiene_su_columna(self):
        """Fila 191: el tenis y el fútbol enseñaban las cosas en la misma columna blanca con aro turquesa."""
        from sports import lab3d
        col = {d: lab3d.columna(d) for d in ("futbol", "tenis", "basquet", "beisbol", "golf", "voleibol")}
        self.assertEqual(len(set(col.values())), 6)
        lejos = lambda a, b: math.dist(a[0], b[0]) + math.dist(a[1], b[1])
        self.assertGreater(lejos(col["futbol"], col["tenis"]), 0.8)
        self.assertEqual(lab3d.columna("otro"), lab3d.COLUMNA)

    def test_el_gol_de_1982_se_ve_en_la_porteria(self):
        """Fila 225. Según la DFB: centro de Littbarski desde la izquierda y Hrubesch la empuja «con cabeza y rodilla»."""
        from sports import lab3d
        sc = {"narration_es": "El gol cayó a los diez minutos, y Argelia quedó fuera.",
              "dibujo": {"lugar": "estadio", "sede": "molinon-1982", "accion": "senalar", "porteria": True, "cifra": {"valor": "10", "etiqueta": "MINUTOS"}}}
        self.assertTrue(lab3d.plan_3d(sc, 3, "futbol").get("gol"))
        self.assertNotIn("gol", lab3d.plan_3d({**sc, "narration_es": "Faltaban diez minutos."}, 3, "futbol"))
        otra = {**sc, "dibujo": {**sc["dibujo"], "sede": "azteca"}}
        self.assertNotIn("gol", lab3d.plan_3d(otra, 3, "futbol"))                # de otro gol no se inventa cómo fue
        centro, remate, entra = lab3d.CENTRO_Y_REMATE
        self.assertLess(centro[0], remate[0] - 8)                                # viene de la izquierda del ataque
        self.assertTrue(3.2 < remate[2] < 4.4 and entra[2] < 2.44 * 2.4 and abs(entra[0]) < 7.32 * 1.2)   # a la cabeza, y entra

    def test_las_toneladas_dicen_de_que_y_para_cuanto(self):
        """Fila 205: «40 TONELADAS» no decía de qué ni que son para las veinte canchas."""
        import json
        from sports import config, lab3d
        g = json.loads(next(config.GUIONES.glob("119-*.json")).read_text(encoding="utf-8"))
        plan = lab3d.plan_3d(g["scenes"][3], 3, "tenis")
        self.assertEqual(plan["palabra"], {"es": "TONELADAS DE LADRILLO", "en": "TONS OF BRICK"})
        self.assertEqual(plan["detalle"], {"es": "PARA 20 CANCHAS", "en": "FOR 20 COURTS"})
        metros = {"narration_es": "Muchas miden tres metros de fondo.", "narration_en": "Many are three meters deep.",
                  "dibujo": {"lugar": "alberca", "cifra": {"valor": "3", "etiqueta": "METROS", "etiqueta_en": "METERS"}}}
        self.assertEqual(lab3d.plan_3d(metros, 1, "natacion")["palabra"]["es"], "METROS")       # solo lo que se pesa o se vierte

    def test_el_marcador_va_parado_en_dos_postes(self):
        """Fila 125 de la lista del 28 dic: «el marcador aparece suspendido sin una integración física clara con el estadio»."""
        from sports import config, lab3d
        izq, der = lab3d.postes_del_marcador(4.3)
        self.assertTrue(-2.15 < izq < -1.0 and der == -izq)
        with open(config.ROOT / "sports/escena_lab3d.py", encoding="utf-8") as f:
            escena = f.read()
        self.assertIn('S.tubo("tablero_poste"', escena)
        self.assertIn('anota("MARCADOR_EN_EL_AIRE"', escena)

    def test_no_hay_dos_futbolistas_sin_nombre_con_la_misma_cara(self):
        """Fila 14 de la lista del 28 dic: «poca diferenciación facial entre los futbolistas»."""
        import json
        from sports import config, lab3d
        caras = [lab3d.rasgos(f) for f in lab3d.SIN_NOMBRE]
        for i, a in enumerate(caras):
            for b in caras[:i]:
                self.assertGreater(sum(abs(a[k] - b[k]) for k in a), 0.20, (a, b))
        # y ninguna ficha del reparto se sale de lo que la cara da sin deformarse
        gente = json.loads((config.ROOT / "data/sports/reparto.json").read_text(encoding="utf-8"))["personas"]
        for quien, f in gente.items():
            r = lab3d.rasgos(f)
            self.assertTrue(0.86 <= r["ancho"] <= 1.12 and 0.82 <= r["mandibula"] <= 1.25 and 0.75 <= r["nariz"] <= 1.45, (quien, r))

    def test_el_cuerpo_tiene_pantorrillas_rodillas_y_complexion(self):
        """Lista de SM del 28 dic: la pantorrilla con una sola curva (10), la rodilla sin huesos (11), el cuello que se funde
        con los hombros (12), todos con el mismo cuerpo (13) y el índice muy delgado (49). El cuerpo se esculpe en reposo, igual
        la piel que la ropa (`complexion_lab3d.mueve`)."""
        from sports import complexion_lab3d as K
        for quien, h in K.HUESOS.items():
            (rx, ry, rz), (tx, ty, tz) = h["rodilla"], h["tobillo"]

            def anillo(z, grados, r=0.045, **k):
                g = math.radians(grados)
                u = min(1.0, max(0.0, (rz - z) / (rz - tz)))
                ex, ey = rx + (tx - rx) * u, ry + (ty - ry) * u
                q = K.mueve((ex + r * math.cos(g), ey + r * math.sin(g), z), quien, **k)
                return math.hypot(q[0] - ex, q[1] - ey) - r
            alturas = [rz - (rz - tz) * i / 60 for i in range(3, 56)]
            adentro = max(alturas, key=lambda z: anillo(z, 160))
            afuera = max(alturas, key=lambda z: anillo(z, 20))
            self.assertGreater(afuera - adentro, 0.02, quien)                        # los dos gemelos no van a la misma altura
            self.assertGreater(anillo(adentro, 130), 0.005)
            self.assertLess(anillo(rz - 0.74 * (rz - tz), 90), -0.003)               # y se adelgaza hacia el tendón
            self.assertGreater(anillo(rz + 0.01, -90), 0.004)                        # la rótula sale
            self.assertLess(anillo(rz - 0.004, -45, r=0.048), -0.001)                # con su hueco al lado
            # nada se mueve de más, y un lado es espejo del otro
            for i in range(400):
                p = (0.9 * ((i * 37) % 100) / 100, -0.12 + 0.2 * ((i * 53) % 100) / 100, 1.5 * ((i * 71) % 100) / 100)
                q, e = K.mueve(p, quien), K.mueve((-p[0], p[1], p[2]), quien)
                self.assertLess(math.dist(p, q), 0.013, p)
                self.assertEqual(tuple(round(v, 9) for v in (-q[0], q[1], q[2])), tuple(round(v, 9) for v in e))
            # sin escalones: dos puntos vecinos de la malla se mueven casi igual
            for i in range(600):
                p = (0.9 * ((i * 37) % 100) / 100, -0.12 + 0.2 * ((i * 53) % 100) / 100, 1.5 * ((i * 71) % 997) / 997)
                for eje in range(3):
                    v = tuple(c + (0.001 if k == eje else 0.0) for k, c in enumerate(p))
                    a, b = K.mueve(p, quien, 1.14), K.mueve(v, quien, 1.14)
                    self.assertLess(math.dist(a, b), 0.0019, (quien, p, eje))
            # la complexión: la cintura y el muslo cambian; las articulaciones, la mano y el pie se quedan en su sitio
            cintura, muslo = (0.12, -0.02, h["axila"] - 0.10), (rx + 0.07, ry, rz + 0.18)
            for p in (cintura, muslo):
                self.assertGreater(K.mueve(p, quien, 1.14)[0] - K.mueve(p, quien, 0.90)[0], 0.012, (quien, p))
            for p in (h["rodilla"], h["tobillo"], h["codo"], h["muneca"], (h["muneca"][0] + 0.03, 0.01, h["muneca"][2]), (tx, ty - 0.08, 0.03)):
                self.assertLess(math.dist(K.mueve(p, quien, 1.14, marca=False), p), 0.002, (quien, p))
            a, b = h["indice"][1:3]
            medio = tuple((u + v) / 2 for u, v in zip(a, b))
            self.assertGreater(K.mueve((medio[0], medio[1], medio[2] + 0.007), quien)[2] - medio[2], 0.0076)       # el índice, más grueso
        self.assertEqual(K.complexion(1.25), K.COMPLEXION[1])
        # y se usa: cada persona de la escena con su complexión y ninguna repetida entre los que no tienen nombre
        from sports import lab3d
        f = lab3d.fichas({"lugar": "estadio", "accion": "juntos", "equipo": "GER-1982", "rival": "AUT-1982"})
        for grupo in ("suyo", "rival"):
            self.assertEqual(len({(q["ancho"], q["cara"], q["nariz"], q["quijada"]) for q in f[grupo]}), len(f[grupo]))
            self.assertGreater(max(q["ancho"] for q in f[grupo]) - min(q["ancho"] for q in f[grupo]), 0.1)
        reparto = (ROOT / "sports/reparto_lab3d.py").read_text(encoding="utf-8")
        caracterizar = reparto.split("\ndef caracterizar(")[1].split("\ndef ")[0]
        self.assertEqual(caracterizar.count("esculpir(act, "), 2)
        self.assertLess(caracterizar.index("esculpir(act, "), caracterizar.index("K.uniforme("))      # antes de la ropa, que sale del cuerpo
        self.assertIn("complexion_lab3d", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_la_raqueta_sube_por_fuera_del_hombro_y_la_mano_libre_sale_del_suyo(self):
        """30 dic, medido con quien la actúa (119, escena 3, cuadros 40 a 43): al subir la raqueta para la volea alta la
        muñeca pasaba a 11 cm del hombro, casi por dentro de él: el codo se cerraba a 22 grados y el brazo giraba 53 grados
        sobre sí mismo en un cuadro (HOMBRO_A_GIROS). Y la mano libre iba a donde la tiene el muñeco, a donde su brazo no
        llega: se estiraba del todo y giraba 55. La raqueta sube por fuera del hombro (`manos_lab3d.rodea_el_hombro`) y la mano libre sale
        del hombro de quien juega."""
        from sports import manos_lab3d as M
        camino = [(0.065, -0.346, -0.270), (0.040, -0.292, -0.230), (0.003, -0.219, -0.174), (-0.041, -0.136, -0.109),
                  (-0.087, -0.052, -0.040), (-0.129, 0.021, 0.028), (-0.163, 0.076, 0.090), (-0.183, 0.103, 0.139),
                  (-0.190, 0.104, 0.180), (-0.190, 0.087, 0.216)]                       # de la 119, visto desde el hombro
        hombro = (-0.22, 0.0, 0.47)
        va = [M._mas(M.rodea_el_hombro(M._mas(hombro, q), hombro, "r"), hombro, -1.0) for q in camino]
        for antes, q in zip(camino, va):
            self.assertGreaterEqual(M._largo(q), M.LEJOS_DEL_HOMBRO - 1e-9)
            if M._largo(antes) >= M.LEJOS_DEL_HOMBRO:
                self.assertEqual(tuple(round(x, 9) for x in q), tuple(round(x, 9) for x in antes))       # lejos, no la toca
            self.assertLessEqual(q[0], antes[0] + 1e-9)                                                  # solo hacia afuera
        self.assertLess(max(math.dist(a, b) for a, b in zip(va, va[1:])), 0.17)                          # sin brincos
        espejo = M.rodea_el_hombro((0.25, -0.05, 0.45), (0.22, 0.0, 0.47), "l")
        self.assertGreater(espejo[0], 0.25)
        tenis = (ROOT / "sports/tenis_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("der = Vector(manos_lab3d.rodea_el_hombro(tuple(der), tuple(HOMBRO_D), \"r\"))", tenis)
        self.assertIn("suelto_l=en_espera <= 0", tenis)
        self.assertIn("rodea_el_hombro", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_quien_dispara_en_hockey_lleva_el_palo_con_las_dos_manos(self):
        """30 dic, visto en cinco cuadros de la 144 (escena 2) y medido: el palo de quien dispara iba suelto en el aire, a 11 cm
        de la mano de quien lo actúa (de 4 a 13 cm en la 114 y la 144), y la otra mano no lo tocaba. El golpe bajo de
        producción (`personaje3d.batear`) es de brazos al frente y el palo cuelga de la muñeca del muñeco, a donde el brazo
        de la actriz no llega. En el laboratorio dispara con las dos manos (`tiro_lab3d`): aquí se recorre cuadro por
        cuadro, con las medidas de cada quien, que las dos alcanzan el palo, que ninguna muñeca pasa de lo que puede ni
        brinca, que el palo mide siempre lo mismo y que la hoja espera en el hielo, va atrás y pasa por el disco."""
        from sports import manos_lab3d as M, tiro_lab3d as D
        angulo = lambda a, b: math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(M._uni(a), M._uni(b)))))))
        fps = 30
        for nombre, quien in _cuerpos().items():
            antes, hojas = None, {}
            alcance = quien["brazo"] + quien["antebrazo"]
            for k in range(-28, 200):
                p = D.pose(k / fps)
                b = D.brazos(quien, p)
                self.assertAlmostEqual(math.dist(b["puno"], b["talon"]), D.largo(quien), places=6)
                self.assertAlmostEqual(math.dist(b["l"]["centro"], b["r"]["centro"]), D.SEPARA * alcance, places=6)
                for lado in "lr":
                    m, donde = b[lado], (nombre, k, lado)
                    self.assertLess(m["falta"], 1e-6, donde)                                          # la mano alcanza el palo
                    self.assertTrue(M.ABRE_MANGO[0] - 1e-3 <= angulo(m["dedos"], b["palo"]) <= M.ABRE_MANGO[1] + 1e-3, donde)
                    self.assertEqual(M.sobra(m["flexion"], m["desvio"], M.MUNECA), 0.0, donde)
                    self.assertLess(math.hypot(m["flexion"] / 55.0, m["desvio"] / (20.0 if m["desvio"] > 0 else 32.0)), 0.85, donde)
                    self.assertGreater(min(m["giro"] + M.GIRO["pronacion"], M.GIRO["supinacion"] - m["giro"]), 12.0, donde)
                    self.assertGreater(180.0 - angulo(M._mas(m["codo"], m["hombro"], -1.0), M._mas(m["muneca"], m["codo"], -1.0)),
                                       M.CODO_CERRADO, donde)
                    if antes:
                        self.assertLess(math.dist(m["muneca"], antes[lado]["muneca"]), 0.10, donde)
                        self.assertLess(abs(m["giro"] - antes[lado]["giro"]), 10.0, donde)
                hojas[k] = (b["talon"][0] + p["raiz"], b["talon"][1], b["talon"][2] + p["alto"])      # vista desde sus pies
                antes = b
            # espera con la hoja en el hielo, detrás del disco; la lleva atrás y arriba; al golpe está otra vez en el hielo
            for k in (-28, -20, 0, 60, 199):
                self.assertAlmostEqual(hojas[k][2], D.MEDIA_HOJA, delta=0.012, msg=(nombre, k))
            self.assertTrue(-0.35 < hojas[-20][0] < -0.08, hojas[-20])
            atras = min(hojas, key=lambda k: hojas[k][0])
            self.assertTrue(-9 <= atras <= -4 and hojas[atras][0] < -0.55 and hojas[atras][2] > 0.25, (nombre, atras, hojas[atras]))
            self.assertAlmostEqual(hojas[0][0], 0.0, delta=0.03)
            self.assertGreater(max(x for x, _, _ in hojas.values()), 0.6)                             # y sigue hacia la portería
            self.assertTrue(all(z >= D.MEDIA_HOJA - 0.012 for _, _, z in hojas.values()))             # nunca bajo el hielo
            pasos = {k: hojas[k][0] - hojas[k - 1][0] for k in hojas if k - 1 in hojas}
            self.assertIn(max(pasos, key=pasos.get), range(-3, 4))                                    # lo más rápido, en el golpe
            # la hoja, acostada en el hielo al pegar, con su cara hacia donde sale el disco
            cara = D.ejes(D.brazos(quien, D.pose(0.0))["palo"])[1]
            self.assertLess(angulo(cara, (1.0, 0.0, 0.0)), 12.0)
            self.assertTrue(35.0 < D.acuesta(quien) < 65.0, (nombre, D.acuesta(quien)))
        # ve el disco hasta que le pega; luego, la portería; y ya que lo vio entrar, a la cámara
        self.assertGreater(D.pose(0.7)["ve"][0], 0.7)
        self.assertLess(D.pose(4.0)["ve"][0], -0.3)
        self.assertGreater(D.pose(4.0, a_camara=False)["ve"][0], 0.7)
        hockey = (ROOT / "sports/hockey_lab3d.py").read_text(encoding="utf-8")
        disparar = hockey.split("\ndef disparar(")[1].split("\ndef ")[0]
        self.assertIn("_con_el_palo(", disparar)
        self.assertIn("p.agarres = ", hockey.split("\ndef _con_el_palo(")[1].split("\ndef ")[0])
        self.assertIn("equipar(p, portero=False)", disparar)                                          # con patines, no en tenis
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("\nP.bate = H.con_su_palo(P.bate)\n", escena)
        self.assertIn("\nP.batear = H.con_las_dos_manos(P.batear)\n", escena)
        self.assertIn("    H.disco_de_verdad(modulo)\n", escena)                                   # el disco, plano y acostado
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("R.botines(act, ", vestir.split('if getattr(p, "con_patines", False)')[1][:200])
        self.assertIn("act.colgar_cola(cuadros)", vestir.split('if getattr(p, "abrigado", False) and')[1][:200])
        self.assertIn("tiro_lab3d", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_lo_que_el_muneco_lleva_en_la_mano_sigue_a_la_vista_con_quien_lo_actua(self):
        """29 dic, visto en 12 cuadros del bateador y medido en la escena: en el laboratorio bateaba SIN BATE. Producción le
        cuelga el bate a la mano del muñeco y, cuando entra quien lo actúa, el muñeco se esconde con todo lo que cuelga de
        él (`actor3d`): las tres piezas del bate salían ocultas. Igual el palo de golf, el de hockey y la raqueta de la
        jugada de siempre. En el laboratorio, lo que producción cuelga de una mano queda marcado al hacerlo, se vuelve a
        enseñar al vestir a quien actúa (y se esconde con él en las tomas en que no sale) y su mano va a donde va la del
        muñeco, que es donde está el mango."""
        produccion = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")
        arbol = ast.parse(produccion)
        cuelgan = set()                                          # lo que producción arma y cuelga de una mano del muñeco
        for n in arbol.body:
            if isinstance(n, ast.FunctionDef):
                cuerpo = ast.get_source_segment(produccion, n)
                if re.search(r'p\.j\[f?"mano_', cuerpo) and re.search(r"primitive_\w+_add|_esfera\(", cuerpo):
                    cuelgan.add(n.name)
        self.assertEqual(cuelgan, {"bate", "bate_beisbol", "palo_golf", "raqueta"})
        marcadas = _constantes("escena_lab3d.py", "UTILERIA_EN_MANO")[0]
        self.assertEqual(set(marcadas), cuelgan)                 # si producción cuelga algo nuevo, aquí se nota
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        marcar = escena.split("\ndef _utileria_a_la_vista(")[1].split("\ndef ")[0]
        self.assertIn('o["utileria"] = ', marcar)                # cada pieza nueva queda marcada
        self.assertIn('"lleva"', marcar)                         # y esa mano ya no va suelta: sigue a la del muñeco
        self.assertIn("setattr(P, _arma, _utileria_a_la_vista(getattr(P, _arma)", escena)
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("_ensenar_utileria(act, p)", vestir)
        self.assertLess(vestir.index("_ensenar_utileria(act, p)"), vestir.index("A.con_sus_rumbos("))
        self.assertLess(vestir.index("_ensenar_utileria(act, p)"), vestir.index("F.aplicar_tomas("))
        ensenar = escena.split("\ndef _ensenar_utileria(")[1].split("\ndef ")[0]
        self.assertIn("o.hide_render = False", ensenar)
        self.assertIn("act.puesto", ensenar)                     # en las tomas en que el actor no sale, tampoco lo que lleva
        # el control (con muñecos) avisa de lo que cuelga de una mano y no quedó marcado: se escondería con el muñeco
        revisar = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn('"UTILERIA_SIN_MARCA"', revisar)
        # y al vestir, de lo marcado que siga oculto mientras quien lo lleva sí sale
        self.assertIn("UTILERIA_OCULTA", vestir)
        # la regla de lo que va fuera de la mano cuenta también lo que producción le colgó (COSA_FUERA_DE_LA_MANO)
        actuacion = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        medir = actuacion.split("\ndef medir_munecas(")[1].split("\ndef ")[0]
        self.assertIn('o.get("utileria")', medir)
        # el palo de hockey del laboratorio no cuelga de una mano (va entre las dos, `tiro_lab3d`), pero es de quien lo lleva:
        # se enseña con él y se esconde con él
        hockey = (ROOT / "sports/hockey_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('palo["utileria"] = palo["en_mano"] = nombre', hockey.split("\ndef con_su_palo(")[1].split("\ndef ")[0])
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("UTILERIA_SIN_MARCA", calidad)
        self.assertIn("UTILERIA_OCULTA", calidad)

    def test_quien_nada_con_goggles_los_lleva_tambien_con_quien_lo_actua(self):
        """Censo de la cola del 29 dic: producción le pone goggles a quien nada (`personaje3d.gafas_de_nado`: sus lentes
        cuelgan de la cabeza del muñeco) y, cuando entra quien lo actúa, el muñeco se esconde con ellos: 46 nadadores de la
        cola nadaban con gorra y sin goggles. Solo se los ponía el Short que habla de goggles. Quien los lleva de muñeco los
        lleva también quien lo actúa, y al vestir se mide (NADADOR_SIN_GOGGLES)."""
        produccion = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")
        gafas = produccion.split("\ndef gafas_de_nado(")[1].split("\ndef ")[0]
        self.assertIn('f"{p.raiz.name}_lente{sx}", p.cabeza', gafas)       # así se reconocen: cuelgan de su cabeza
        for archivo in ("escena3d.py", "alberca_lab3d.py"):               # quienes nadan en la alberca
            self.assertIn("P.gafas_de_nado(p)", (ROOT / "sports" / archivo).read_text(encoding="utf-8"))
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        con = escena.split("\ndef _con_goggles(")[1].split("\ndef ")[0]
        self.assertIn("_lente", con)
        self.assertIn("p.cabeza.children", con)
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertRegex(vestir, r"if [^\n]*_con_goggles\(p\)[^\n]*:\n\s+R\.ponerse_goggles\(E, act\)")
        self.assertIn('plan.get("objeto") == "goggles"', vestir)            # y el Short que habla de ellos, como antes
        self.assertIn("NADADOR_SIN_GOGGLES", vestir)                        # al vestir se mide que sí los lleve
        self.assertIn("NADADOR_SIN_GOGGLES", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_la_piel_de_quien_actua_no_lleva_acabado_de_plastico(self):
        """Lista de SM, 159: «La piel presenta un acabado plástico». Medido el 30 dic: (1) los actores van 2.6 veces más
        grandes que como se hicieron y Cycles mide en unidades del mundo la luz que pasa bajo la piel (dos esferas iguales,
        una hecha a escala 2.5, salen idénticas): su piel dejaba pasar 2.6 veces menos luz de la que el actor trae y se
        veía dura; (2) de cerca, el brillo largo y parejo de brazos, piernas y cara es lo que se ve de plástico. La piel
        de quien actúa lleva la luz del actor a su tamaño, la mitad del brillo, más aspereza y vello fino en la orilla
        (`piel_lab3d.acabar`), y PIEL_DE_PLASTICO lo mide al vestir. Sin relieve de poros: con las 8 muestras con que se
        renderizan los videos parpadearía de un cuadro a otro."""
        from sports import piel_lab3d as PL
        self.assertLessEqual(PL.BRILLO, 0.6)                 # a lo más, seis décimas del brillo que trae el actor
        self.assertGreaterEqual(PL.BRILLO, 0.3)              # sin nada de brillo la piel se ve de barro
        self.assertTrue(0.45 <= PL.ASPERA < 0.8)             # la textura de aspereza del actor se reparte de aquí a 1
        self.assertTrue(0.0 < PL.VELLO <= 0.2)
        rain, snow = 2.568, 2.623                            # la escala con que salen los dos actores
        como_viene = PL.falta(brillo=1.0, aspera=None, luz=1.0, escala=rain, vello=0.0)
        self.assertEqual(len(como_viene), 4)                 # el actor tal cual: brillo, lisura, luz y vello
        self.assertEqual(PL.falta(brillo=PL.BRILLO, aspera=PL.ASPERA, luz=rain, escala=rain, vello=PL.VELLO), [])
        self.assertEqual(PL.falta(brillo=PL.BRILLO, aspera=PL.ASPERA, luz=snow, escala=snow, vello=PL.VELLO), [])
        for mal in (dict(brillo=1.0), dict(aspera=None), dict(aspera=0.2), dict(luz=1.0), dict(vello=0.0)):
            medida = {"brillo": PL.BRILLO, "aspera": PL.ASPERA, "luz": snow, "escala": snow, "vello": PL.VELLO, **mal}
            self.assertEqual(len(PL.falta(**medida)), 1, mal)                  # cada cosa se mide por separado
        self.assertEqual(len(PL.falta(brillo=PL.BRILLO, aspera=PL.ASPERA, luz=rain, escala=snow * 1.2, vello=PL.VELLO)), 1)   # la luz de otro tamaño no sirve
        piel = (ROOT / "sports/piel_lab3d.py").read_text(encoding="utf-8")
        self.assertNotIn("import bpy", piel)                 # se prueba sin Blender
        acabar = piel.split("\ndef acabar(")[1].split("\ndef ")[0]
        self.assertIn("act.rig.matrix_world.to_scale()", acabar)               # la luz bajo la piel, al tamaño con que sale el actor
        for entrada in ('"Subsurface Scale"', '"Specular IOR Level"', '"Roughness"', '"Sheen Weight"'):
            self.assertIn(entrada, piel)
        self.assertIn('act.datos["piel"]', piel)             # la piel de cada actor, por el nombre de sus materiales
        self.assertNotIn("Bump", piel)                       # sin relieve de poros
        self.assertIn("falta(", piel.split("\ndef de_plastico(")[1].split("\ndef ")[0])
        viste = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("piel_lab3d.acabar(act)", viste)
        self.assertIn("piel_lab3d.de_plastico(act)", viste)
        self.assertIn("PIEL_DE_PLASTICO", viste)
        self.assertLess(viste.index("R.arrugar(act, i)"), viste.index("piel_lab3d.acabar(act)"))        # ya vestido: la piel que se ve
        self.assertNotIn("piel_lab3d", (ROOT / "sports/actor3d.py").read_text(encoding="utf-8"))       # producción no cambia
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("PIEL_DE_PLASTICO", guia)
        self.assertIn("piel_lab3d", guia)

    def test_el_pelo_de_las_fichas_lleva_hebras_y_no_es_una_pieza_lisa(self):
        """Lista de SM, 15: «El cabello tiene una apariencia de pieza sólida». Los futbolistas de la lista llevan el peinado
        de su ficha (`fichas_lab3d.peinado`): una cáscara esculpida en mechones, de un solo color liso y con el brillo
        parejo; de cerca, los 12 peinados se veían como una pieza moldeada (30 dic). Cada peinado lleva ahora hebras pintadas
        que corren por donde van sus mechones esculpidos (`pelo_lab3d.rumbo`), el surco entre dos mechones más oscuro y el
        brillo repartido por hebra; los rizados y los que van al ras no tienen rumbo: van mates, con el hueco entre rizos
        oscuro y grano fino (con hebras salían manchados). PELO_DE_UNA_PIEZA lo mide al vestir."""
        from sports import pelo_lab3d as PL
        # cada peinado de las fichas tiene su manera de pintarse: uno nuevo sin ella volvería a salir liso
        for estilo in lab3d.PEINADOS | {"largo"}:
            self.assertIn(PL.familia(estilo), PL.PINTA, estilo)
        self.assertEqual({PL.familia(e) for e in ("corto", "raya", "peinado_atras", "entradas", "melena", "calvo", "cresta")}, {"lacio"})
        self.assertEqual({PL.familia(e) for e in ("rizado", "rizado_largo", "afro")}, {"rizo"})
        self.assertEqual({PL.familia(e) for e in ("rapado", "rasurado")}, {"ras"})
        # las hebras corren por donde van los mechones esculpidos: la misma cuenta que ya daba el grueso de cada peinado
        q = (0.031, -0.052, 0.071)                                       # un punto del cráneo, visto desde su centro (metros)
        g = math.degrees(math.atan2(q[0], -q[1]))                        # su ángulo desde el frente
        de_siempre = {"corto": (math.radians(g) + 5 * q[1], 9), "entradas": (math.radians(g) + 5 * q[1], 9),
                      "melena": (math.radians(g), 15), "largo": (math.radians(g), 15), "calvo": (math.radians(g), 26),
                      "peinado_atras": (math.atan2(q[0], q[2] + 0.03), 11), "raya": (math.atan2(q[1], q[2] + 0.04) + 0.25 * q[0] / 0.1, 10)}
        for estilo, (s, k) in de_siempre.items():
            self.assertAlmostEqual(PL.surco(*PL.rumbo(estilo, g, q)), abs(math.sin(k * s)) ** 0.7, places=12, msg=estilo)
        self.assertAlmostEqual(PL.surco(*PL.rumbo("cresta", g, q)), abs(math.sin(95 * q[1])) ** 0.7, places=9)
        for estilo in ("rizado", "rizado_largo", "afro", "rapado", "rasurado"):
            self.assertIsNone(PL.rumbo(estilo, g, q), estilo)            # los rizos y el pelo al ras no tienen rumbo
        # dónde lee el material la hebra de cada punto: lo mismo a lo largo de la hebra y distinto en la hebra de junto
        arriba, abajo = PL.donde("melena", 40.0, (0.02, -0.03, 0.09)), PL.donde("melena", 40.0, (0.06, -0.07, -0.05))
        self.assertEqual(arriba, abajo)                                  # la misma hebra, de la coronilla a la punta
        junto = PL.donde("melena", 44.0, (0.02, -0.03, 0.09))
        self.assertGreater(math.dist(arriba, junto), 0.05)
        self.assertAlmostEqual(math.hypot(*arriba), 1.0, places=9)       # sobre un círculo: la cuenta no tiene costura
        self.assertLess(math.dist(PL.donde("melena", 179.9, q), PL.donde("melena", -179.9, q)), 0.01)   # ni en la nuca
        self.assertLess(math.dist(PL.donde("peinado_atras", 179.9, (0.0005, 0.09, -0.06)), PL.donde("peinado_atras", -179.9, (-0.0005, 0.09, -0.06))), 0.05)   # a 1 mm uno del otro
        for a, b in zip(PL.donde("afro", 10.0, (0.01, 0.02, 0.03)), (0.1, 0.2, 0.3)):
            self.assertAlmostEqual(a, b, places=12)                      # sin rumbo, el grano va en su lugar (decímetros)
        # los números de la pintura
        for fam, p in PL.PINTA.items():
            self.assertLess(p["oscuro"], 1.0, fam)
            self.assertGreater(p["claro"], 1.0, fam)
            self.assertAlmostEqual((p["oscuro"] + p["claro"]) / 2, 1.0, delta=0.05, msg=fam)   # el pelo conserva el color de su ficha
            self.assertGreaterEqual(p["claro"] / p["oscuro"], 1.4, fam)                        # una hebra se distingue de la de junto
            self.assertGreaterEqual(min(p["aspera"]), 0.5, fam)
            self.assertGreater(p["fina"], p["gruesa"], fam)
        self.assertTrue(3.0 <= PL.milimetros("lacio", "fina") <= 6.0)     # más delgada parpadea con las 8 muestras de los videos
        self.assertTrue(8.0 <= PL.milimetros("lacio", "gruesa") <= 25.0)  # más ancha vuelve a verse lisa
        self.assertGreaterEqual(max(PL.PINTA["lacio"]["aspera"]) - min(PL.PINTA["lacio"]["aspera"]), 0.2)   # el brillo, por hebra
        self.assertGreaterEqual(min(PL.PINTA["rizo"]["aspera"]), 0.7)     # el rizado y el pelo al ras, mates
        self.assertGreaterEqual(min(PL.PINTA["ras"]["aspera"]), 0.7)
        self.assertLessEqual(PL.PINTA["lacio"]["sombra"], 0.6)            # el surco entre dos mechones, más oscuro
        self.assertLessEqual(PL.PINTA["rizo"]["sombra"], 0.5)
        self.assertEqual(PL.PINTA["ras"]["relieve"], 0.0)                 # al ras no hay mechones que levantar
        # la regla: como salía (un color liso, la aspereza igual en todo el pelo) y como sale
        self.assertEqual(len(PL.falta(hebras=False, contraste=1.0, aspera=(0.55, 0.55))), 3)
        for fam, p in PL.PINTA.items():
            self.assertEqual(PL.falta(hebras=True, contraste=p["claro"] / p["oscuro"], aspera=p["aspera"]), [], fam)
        self.assertEqual(len(PL.falta(hebras=True, contraste=1.1, aspera=(0.5, 0.85))), 1)      # hebras que no se distinguen
        self.assertEqual(len(PL.falta(hebras=True, contraste=2.0, aspera=(0.55, 0.55))), 1)     # brillo parejo de plástico
        self.assertEqual(PL.falta(hebras=True, contraste=2.0, aspera=(0.85, 0.85)), [])         # parejo pero mate: no brilla
        self.assertNotIn("import bpy", (ROOT / "sports/pelo_lab3d.py").read_text(encoding="utf-8"))   # se prueba sin Blender
        fichas = (ROOT / "sports/fichas_lab3d.py").read_text(encoding="utf-8")
        peinado = fichas.split("\ndef peinado(")[1].split("\ndef ")[0]
        self.assertIn("pelo_lab3d.rumbo(", peinado)                       # el esculpido y la pintura salen de la misma cuenta
        self.assertIn("pelo_lab3d.donde(", peinado)
        self.assertIn("_material_de_hebras(", peinado)
        self.assertNotIn("_material_pelo(", peinado)                      # ningún peinado sale ya de un color liso
        cascara = fichas.split("\ndef _cascara(")[1].split("\ndef ")[0]
        for atributo in ('"hebra"', '"mechon"'):
            self.assertIn(atributo, cascara)                              # cada punto de la cáscara sabe su hebra y su mechón
        hebras = fichas.split("\ndef _material_de_hebras(")[1].split("\ndef ")[0]
        for pieza in ("pelo_lab3d.PINTA", 'atributo("hebra")', 'atributo("mechon")', '"Base Color"', '"Roughness"'):
            self.assertIn(pieza, hebras)
        self.assertIn("pelo_lab3d.falta(", fichas.split("\ndef pelo_de_una_pieza(")[1].split("\ndef ")[0])
        viste = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("pelo_de_una_pieza(act)", viste)
        self.assertIn("PELO_DE_UNA_PIEZA", viste)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("PELO_DE_UNA_PIEZA", guia)
        self.assertIn("pelo_lab3d", guia)

    def test_bajo_el_peinado_hay_cabeza_y_el_pelo_corto_llega_a_su_linea(self):
        """Visto de atrás (30 dic), todo peinado corto de ficha dejaba una franja negra en la nuca y una orilla dentada
        detrás de la oreja, y al calvo se le veía la coronilla hundida y de color de pelo. La causa, medida: el actor
        esconde con su máscara el cuero cabelludo (194 vértices, de 1.57 m para arriba) porque su propio pelo lo tapa, y
        el peinado de la ficha no lo tapaba entero: su cáscara bajaba 125 grados desde la coronilla y en la nuca la línea
        del pelo se pasa a los 158.5, así que se cortaba 4.5 cm antes, con todo su grueso y a 1 cm de la cabeza. Quien
        lleva peinado de ficha tiene ahora la cabeza entera debajo, y la cáscara de los peinados cortos baja hasta pasar
        su línea. CABEZA_ABIERTA lo mide al vestir."""
        from sports import pelo_lab3d as PL
        # la cáscara baja lo que hace falta en la nuca, y no más de donde el molde de la cabeza se acaba por los lados
        self.assertGreaterEqual(PL.NUCA, 158.5 + 0.5)
        self.assertLess(PL.NUCA, 161.0)
        # con el mismo paso entre anillos que siempre: lo esculpido de la coronilla para abajo no se mueve
        self.assertEqual(PL.anillos(125.0), 90)
        self.assertAlmostEqual((PL.NUCA - 1.0) / PL.anillos(PL.NUCA), 124.0 / 90, places=9)
        self.assertGreater(PL.anillos(PL.NUCA), 90)
        # la piel escondida de la cabeza es la de arriba del cuello: la de la ropa acaba en 1.43 y el cuero empieza en 1.57
        self.assertTrue(1.44 < PL.CUERO < 1.56)
        # la regla: como salía (la orilla a 10.4 mm de la cabeza y 194 vértices de cuero sin dibujar) y como sale
        self.assertEqual(len(PL.abierta(orilla=0.0104, escondidos=194)), 2)
        self.assertEqual(PL.abierta(orilla=-0.012, escondidos=0), [])
        self.assertEqual(len(PL.abierta(orilla=0.0104, escondidos=0)), 1)         # la orilla al aire
        self.assertEqual(len(PL.abierta(orilla=-0.012, escondidos=194)), 1)       # falta cabeza debajo
        self.assertEqual(PL.abierta(orilla=0.0005, escondidos=0), [])              # medio milímetro no es orilla al aire
        self.assertEqual(PL.abierta(orilla=None, escondidos=0), [])                # el pelo largo cuelga suelto
        self.assertIn("10.4 mm", " ".join(PL.abierta(orilla=0.0104, escondidos=0)))
        self.assertIn("194", " ".join(PL.abierta(orilla=None, escondidos=194)))
        # el rasurado no acaba en escalón (su orilla se veía dentada): de su grueso a meterse en la cabeza va de corrido
        self.assertAlmostEqual(PL.al_ras(0.02), 0.0025, places=6)                  # arriba de su línea, 2.5 mm de sombra de pelo
        self.assertAlmostEqual(PL.al_ras(-0.02), -0.012, places=6)                 # abajo, metido en la cabeza
        # y más abajo, hondo: con una quijada ancha, 12 mm no alcanzaban en el pliegue del cuello y asomaba una raya de pelo
        self.assertEqual(PL.hondo(-0.02), 0.0)
        self.assertLess(PL.hondo(-0.08), -0.028)
        self.assertLess(PL.al_ras(-0.08), -0.040)
        pasos = [PL.al_ras(a / 10000) - PL.al_ras((a - 1) / 10000) for a in range(-200, 201)]    # cada décima de milímetro
        self.assertGreaterEqual(min(pasos), 0.0)
        self.assertLess(max(pasos), 0.0005)                                        # antes brincaba 14.5 mm de un punto al de junto
        fichas = (ROOT / "sports/fichas_lab3d.py").read_text(encoding="utf-8")
        peinado = fichas.split("\ndef peinado(")[1].split("\ndef ")[0]
        self.assertIn("pelo_lab3d.al_ras(", peinado)
        self.assertIn("R._tapado(", peinado)                                       # la cabeza entera bajo el peinado
        self.assertIn("pelo_lab3d.CUERO", peinado)
        self.assertIn("pelo_lab3d.NUCA", peinado)
        self.assertIn("pelo_lab3d.anillos(", peinado)
        self.assertNotIn("125.0", peinado)                                         # ningún peinado corto se corta ya a los 125
        abierta = fichas.split("\ndef cabeza_abierta(")[1].split("\ndef ")[0]
        self.assertIn("pelo_lab3d.abierta(", abierta)
        self.assertIn("R._escondidos(", abierta)                                   # medido en la malla como quedó
        viste = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("cabeza_abierta(act)", viste)
        self.assertIn("CABEZA_ABIERTA", viste)
        self.assertIn("CABEZA_ABIERTA", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_los_dedos_de_lo_que_se_agarra_no_cambian_donde_se_unen_los_trozos(self):
        """29 dic, al seguir cuadro por cuadro la mano de la raqueta: la forma de los dedos sobre algo delgado (la raqueta,
        el manubrio, la jabalina) se dejaba solo en el primer cuadro y en el último de los que se visten, y los de en
        medio se quedaban con la forma de agarrar un balón, más abierta. El video se arma en trozos de 45 cuadros
        (graficos.TROZO_3D) que se visten cada uno por su lado: los dedos cambiaban de forma un cuadro cada segundo y
        medio, donde se unen dos trozos (el meñique, de 38 a 72 grados). La forma va en cada cuadro."""
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertNotIn("suyos[0], suyos[-1]", vestir)
        self.assertIn('A.poner(act, lado, ag["dedos"], suyos)', vestir)
        self.assertLess(vestir.index("se_lo_lleva(ag, A.agarrar("), vestir.index('A.poner(act, lado, ag["dedos"], suyos)'))
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        pone = actua.split("\ndef poner(")[1].split("\ndef ")[0]
        self.assertIn("for f in cuadros:", pone)                  # deja la clave en cada cuadro que se le pide
        # y se mide sola, con los dedos como quedaron: ninguna falange gira de golpe de un cuadro al siguiente
        from sports import manos_lab3d as M
        self.assertTrue(20.0 <= M.MAX_SALTO_DEDO <= 35.0)         # un gesto que cambia en 0.2 s gira hasta 22 grados por cuadro
        quieto = (1.0, 0.0, 0.0, 0.0)

        def giro(grados):                                         # un cuaternión que dobla la falange esos grados
            return (math.cos(math.radians(grados) / 2), math.sin(math.radians(grados) / 2), 0.0, 0.0)
        serie = [(10, {"FK-Pinky1.R": giro(72), "FK-Pinky2.R": giro(90)}), (11, {"FK-Pinky1.R": giro(38), "FK-Pinky2.R": giro(38)}),
                 (12, {"FK-Pinky1.R": giro(38), "FK-Pinky2.R": giro(38)})]
        salto, cuadro, hueso = M.dedos_a_brincos(serie)           # como salía: el primer cuadro del trozo, con otra forma
        self.assertAlmostEqual(salto, 52.0, places=6)
        self.assertEqual((cuadro, hueso), (11, "FK-Pinky2.R"))
        poco = [(f, {"FK-Index1.L": giro(90 - 15 * (f - 1))}) for f in range(1, 7)]       # un gesto que cambia poco a poco
        self.assertEqual(M.dedos_a_brincos(poco), (0.0, None, None))
        menos = tuple(-c for c in giro(40))                       # el mismo giro con el signo contrario no es un salto
        self.assertEqual(M.dedos_a_brincos([(1, {"a": giro(40)}), (2, {"a": menos})]), (0.0, None, None))
        self.assertEqual(M.dedos_a_brincos([(1, {"a": quieto}), (3, {"a": giro(80)})]), (0.0, None, None))   # no son cuadros seguidos
        self.assertEqual(M.dedos_a_brincos([]), (0.0, None, None))
        mide = actua.split("\ndef medir_dedos(")[1].split("\ndef ")[0]
        self.assertIn("rotation_quaternion", mide)
        self.assertIn("DEDOS_A_BRINCOS", vestir)
        self.assertIn("manos_lab3d.dedos_a_brincos(A.medir_dedos(act, lado, vistos))", vestir)
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("DEDOS_A_BRINCOS", calidad)

    def test_la_mano_frena_antes_de_llegar_a_la_tela(self):
        """Lista del 28 dic, 114 y L21. MANO_A_BRINCOS en el peloteo de tenis (119, escena 3; visto el 30 dic): la mano
        izquierda del rival quiebra su camino 12 mm en un cuadro junto a la cadera. Medido cuadro por cuadro: la mano se
        acerca al short a unos 13 mm por cuadro y, al llegar a `ROPA_LIBRE` de la tela, `despegar` la paraba en seco (lo
        que la corre pasaba de 0 a 12.2 mm de un cuadro al siguiente). Es el quiebre que también queda en la carrera del
        tiro libre (082, 15 mm). Ahora la mano empieza a apartarse `ROPA_FRENA` antes y frena poco a poco
        (`manos_lab3d.frenada`). Cada cuadro se sigue resolviendo solo, con lo que hay en él."""
        from sports import manos_lab3d as M
        frena = M.ROPA_FRENA
        self.assertTrue(0.015 <= frena <= 0.04)                   # 2 cm antes: una mano no pasa junto a la cadera más pegada
        # lo que se corre: nada si no hace falta; lo de siempre si ya va metida (queda a ROPA_LIBRE, ni un pelo menos), y
        # entre uno y otro sale de cero sin escalón y sin quiebre
        self.assertEqual(M.frenada(0.0), 0.0)
        self.assertEqual(M.frenada(-0.01), 0.0)
        for pide in (2 * frena, 0.05, 0.09):
            self.assertAlmostEqual(M.frenada(pide), pide - frena, places=12)
        self.assertAlmostEqual(M.frenada(0.03, 0.0), 0.03, places=12)           # sin tramo de frenado, de golpe como antes
        paso, antes, cambiaba = 1e-4, 0.0, 0.0
        for n in range(1, 1001):
            pide = n * paso
            corre = M.frenada(pide)
            self.assertGreaterEqual(corre, pide - frena - 1e-12)  # nunca queda a menos de ROPA_LIBRE de la tela
            self.assertLessEqual(corre, pide + 1e-12)
            cambia = corre - antes
            self.assertGreaterEqual(cambia, 0.0)
            self.assertLessEqual(cambia, paso + 1e-12)            # ni se corre más de lo que la mano avanza
            self.assertLessEqual(abs(cambia - cambiaba), paso * paso / (2 * frena) + 1e-12, pide)
            antes, cambiaba = corre, cambia

        def quiebre(serie):
            return max(abs(c - 2 * b + a) for a, b, c in zip(serie, serie[1:], serie[2:]))

        # a paso parejo hacia la tela, el quiebre de un cuadro al siguiente no pasa de v² / (2 · ROPA_FRENA): a 13 mm por
        # cuadro, 4 mm; hasta 20 mm por cuadro no llega a ser un brinco
        for v in (0.005, 0.013, 0.02):
            corre = [M.frenada(n * v - 0.0031) for n in range(0, 14)]
            self.assertLessEqual(quiebre(corre), v * v / (2 * frena) + 1e-9, v)
            self.assertLessEqual(quiebre(corre), M.ROPA_PASO + 1e-9, v)
        # el peloteo de tenis como se midió, en mm de quien actúa, cuadros 93 a 104: lo que `despegar` corría la mano, en
        # seco, y lo que habría que correrla para dejarla a ROPA_LIBRE más 20 mm
        en_seco = [0.0, 0.0, 0.0, 12.2, 25.6, 37.9, 46.4, 52.0, 55.9, 58.4, 59.9, 60.3]
        con_margen = [0.0, 3.2, 18.6, 32.9, 46.3, 58.8, 67.9, 73.5, 77.4, 79.8, 81.6, 82.6]
        self.assertGreater(quiebre(en_seco) / 1000.0, M.ROPA_PASO)               # 12.2 mm: MANO_A_BRINCOS
        frenando = [M.frenada(p / 1000.0, 0.02) * 1000.0 for p in con_margen]
        self.assertLess(quiebre(frenando) / 1000.0, 0.6 * M.ROPA_PASO)           # 5.0 mm
        for a, b in zip(en_seco, frenando):
            self.assertGreaterEqual(b, a)                         # y la mano queda igual de lejos de la tela, o más
        # quien lo aplica: `despegar`, cuadro por cuadro. La mano que va apoyada en la cadera no frena: llega hasta tocarla
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        despega = actua.split("\ndef despegar(")[1].split("\ndef ")[0]
        for clave in ("manos_lab3d.ROPA_FRENA", "manos_lab3d.frenada(", "libre + frena", "(1.0 - peso)", "_arrima("):
            self.assertIn(clave, despega)
        self.assertEqual(despega.count("sc.frame_set("), 1)       # sigue siendo una pasada, cada cuadro por su cuenta
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("ROPA_FRENA", "manos_lab3d.frenada"):
            self.assertIn(clave, calidad)

    def test_la_mano_suelta_no_se_mete_en_el_pantalon(self):
        """Lista del 28 dic, 114: «Las manos parecen incrustarse parcialmente en la zona superior del pantalón». El actor
        pone la muñeca donde la tiene el muñeco, que es más angosto y no lleva short con vuelo: la mano que cuelga quedaba
        metida en la tela y un dedo salía por debajo de la orilla (vista de cerca de Alemania y Austria, 29 dic). La mano
        que no lleva nada se despega: se mide contra el pantalón y la pierna como quedan en cada cuadro, la muñeca se
        corre hacia afuera lo que falte y el brazo entero la acompaña desde el hombro. Cada cuadro se resuelve solo, sin
        mirar a los de junto: los videos se arman en pedazos de 45 cuadros que no se ven entre sí, y una corrección
        suavizada con sus vecinos brincaba donde se unen dos pedazos. Para que tampoco brinque dentro de un pedazo, lo
        que se corre la mano cambia parejo con la pose: la tela no se acaba de golpe al medir (sigue un tramo más allá de
        su orilla, cerrándose: `manos_lab3d.faldon`) y no se busca nada. Buscar en cada cuadro cuánto abrir el brazo
        dejaba bien la mano que cuelga quieta, pero en la carrera y en el voleibol la mano que pasa junto a la cadera
        brincaba de 9 a 14 cm de un cuadro al siguiente (las 18 escenas medidas el 29 dic). Lo que aun así cambie de
        golpe es MANO_A_BRINCOS, y al final se mide cuánto entra cada mano: más de `ROPA_HONDA` es MANO_EN_LA_ROPA."""
        from sports import manos_lab3d as M
        self.assertTrue(0.003 <= M.ROPA_LIBRE <= 0.012)           # se queda cerca: una mano que cuelga roza el short
        self.assertTrue(0.002 <= M.ROPA_HONDA <= 0.008)
        self.assertTrue(0.05 <= M.ROPA_TOPE <= 0.12)              # no manda el brazo en cruz para librar
        self.assertTrue(0.004 <= M.ROPA_PASO <= 0.02)
        largo, cierra = M.FALDON
        self.assertTrue(0.03 <= largo <= 0.08)
        self.assertTrue(0.5 <= cierra <= 1.2)
        # la orilla de una pierna de short: a 10 cm del eje del muslo, que baja derecho
        sigue = M.faldon((0.1, 0.0, 0.5), (0.0, 0.0, 0.9), (0.0, 0.0, -1.0))
        self.assertAlmostEqual(sigue[2], 0.5 - largo)             # sigue hacia abajo
        self.assertAlmostEqual(sigue[0], 0.1 - largo * cierra)    # y se cierra hacia el eje: no es un tubo
        self.assertAlmostEqual(sigue[1], 0.0)
        pegada = M.faldon((0.01, 0.0, 0.5), (0.0, 0.0, 0.9), (0.0, 0.0, -1.0))
        self.assertGreater(pegada[0], 0.0)                        # una orilla pegada a la pierna no cruza el eje
        self.assertEqual(len(M.faldon((0.0, 0.0, 0.5), (0.0, 0.0, 0.9), (0.0, 0.0, -1.0))), 3)   # ni truena en el eje
        self.assertFalse(hasattr(M, "despegar"))                  # ya no hay suavizado entre cuadros
        self.assertFalse(hasattr(M, "abrir"))                     # ni búsqueda de cuánto abrir el brazo: brincaba al ir de paso
        self.assertFalse(hasattr(M, "ABRE_TOPE"))
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        despega = actua.split("\ndef despegar(")[1].split("\ndef ")[0]
        self.assertIn("_brazo(", despega)                         # se corre la muñeca y el brazo se vuelve a resolver
        self.assertIn("ROPA_LIBRE", despega)
        self.assertIn("ROPA_TOPE", despega)
        self.assertNotIn("abrir(", despega)
        con_el_brazo = actua.split("\ndef _con_el_brazo(")[1].split("\ndef ")[0]
        self.assertIn("rotation_difference(", con_el_brazo)       # el brazo entero acompaña a la mano desde el hombro
        self.assertIn("muneca, gira = _con_el_brazo(S, ahora, falta)", despega)
        self.assertIn("polo = gira @ (", despega)                 # con su codo como iba
        self.assertEqual(despega.count("sc.frame_set("), 1)       # cada cuadro se mide y se resuelve solo, en una pasada
        self.assertLess(despega.index("sc.frame_set("), despega.index("_brazo("))
        self.assertLess(despega.index("_brazo("), despega.index("abajo.cierra()"))
        self.assertIn("TROZO_3D", despega)                        # y el porqué queda dicho: los pedazos no se ven entre sí
        mide = actua.split("\ndef en_la_ropa(")[1].split("\ndef ")[0]
        self.assertIn("_Abajo(", mide)                            # contra el pantalón y la pierna como quedan en el cuadro
        abajo = actua.split("\nclass _Abajo")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.faldon(", abajo)               # la tela sigue más allá de su orilla
        self.assertIn('.get("corte")', abajo)                     # la orilla del short, donde se cortó
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("A.despegar(act, cuadros, ocupadas, llevadas, ", vestir)
        self.assertIn("A.en_la_ropa(act, vistos)", vestir)
        self.assertIn("MANO_EN_LA_ROPA", vestir)
        self.assertIn("MANO_A_BRINCOS", vestir)
        self.assertLess(vestir.index("A.munecas("), vestir.index("A.despegar("))         # con la mano ya acomodada a su antebrazo
        self.assertLess(vestir.index("A.despegar("), vestir.index("L.poner_guante("))    # el guante copia la mano como quedó
        self.assertLess(vestir.index("A.despegar("), vestir.index("R.plegar("))          # y antes de medir tela y muñecas
        self.assertLess(vestir.index("A.despegar("), vestir.index("A.medir_munecas("))
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("MANO_EN_LA_ROPA", calidad)
        self.assertIn("MANO_A_BRINCOS", calidad)

    def test_el_short_no_deja_un_hueco_negro_junto_al_muslo(self):
        """Lista del 28 dic, 97: «El borde inferior del pantalón presenta pequeños huecos negros junto a los muslos». La
        pierna del short se abre (`vuelo`) y entre su orilla y el muslo se veía lo de adentro, sin luz: una franja negra
        (29 dic, short de época y piernas abiertas, en el banco de pruebas y en la escena de Alemania y Austria). De la
        orilla sale una vuelta de tela que sube `FONDO` y cierra contra el muslo: el fondo del short. Y había otra causa,
        que el fondo solo no quitaba: la máscara del actor esconde la piel por vértices y una cara solo se dibuja con todos
        los suyos a la vista, así que en el actor alto (un anillo de malla cada 4 o 5 cm en el muslo) la piel dejaba de
        dibujarse 8 mm antes de la orilla del short de época, y justo en la orilla del de voleibol. La piel del muslo se
        ve entera hasta `VISTA` arriba de donde llega el fondo. Al vestir se mide lo que queda abierto entre la orilla
        libre del short y la piel que sí se dibuja (`hueco_del_short`): más de `HUECO` es HUECO_BAJO_EL_SHORT.
        El fondo no puede verse como un tapón ni la orilla como un rollo acolchonado (así salió la primera vez, sentado
        y con el short ancho de básquet): sube más donde la pierna del short queda más abierta (`PENDIENTE` por lo que
        se abre, de `FONDO` a `HONDO`), para que por abajo se vea hacia adentro, y la orilla lleva filo (`FILO`)."""
        ropa = (ROOT / "sports/ropa_lab3d.py").read_text(encoding="utf-8")
        fondo, hondo, pendiente, filo, hueco, vista = _constantes("ropa_lab3d.py", "FONDO", "HONDO", "PENDIENTE", "FILO", "HUECO", "VISTA")
        self.assertTrue(0.005 <= fondo <= 0.012)          # donde el short va pegado sube apenas
        self.assertTrue(0.025 <= hondo <= 0.04)           # donde se abre, hondo: se ve hacia adentro y no un tapón
        self.assertTrue(1.0 <= pendiente <= 2.0)          # más alto que ancho: una pared, no un piso
        self.assertTrue(0.6 <= filo <= 0.95)              # la orilla, de tela delgada: ni rollo ni navaja
        self.assertTrue(0.003 <= hueco <= 0.008)          # sin el fondo medía de 14 a 35 mm; con él, 1
        self.assertTrue(0.005 <= vista <= 0.015)          # la piel llega un poco más arriba que el fondo, no más
        corto = ropa.split("\ndef de_corto(")[1].split("\ndef ")[0]
        self.assertIn("_fondo(bm, corte, vuelo, _piel(cuerpo))", corto)    # en todos los shorts, también en los pegados
        self.assertIn("v in fondo", corto)                                 # el fondo no se abre con el vuelo de la pierna
        self.assertIn("_abre(v.co, corte, vuelo)", corto)                  # la misma cuenta del vuelo que usa el fondo
        fondo_de = ropa.split("\ndef _fondo(")[1].split("\ndef ")[0]
        self.assertIn("extrude_edge_only", fondo_de)
        self.assertIn("_abre(", fondo_de)
        self.assertIn("max(FONDO, min(HONDO, PENDIENTE * ", fondo_de)
        self.assertIn('"crease_edge"', fondo_de)
        self.assertIn("FILO", fondo_de)
        self.assertIn("piel.find_nearest(", fondo_de)                      # va a dar a la piel de verdad
        self.assertIn("normal_flip", fondo_de)            # la vuelta mira hacia el mismo lado que la tela de la que sale
        self.assertIn("[uv].uv", fondo_de)                # y sigue su dibujo: sin él, el tejido pintado salía negro ahí
        piel = ropa.split("\ndef _piel(")[1].split("\ndef ")[0]
        self.assertIn("BVHTree", piel)
        self.assertIn("_escondidos(cuerpo)", piel)        # la que se dibuja: sin los vértices que la máscara esconde
        self.assertIn("_a_la_vista(cuerpo, anillo)", corto)
        self.assertLess(corto.index("_tapado(cuerpo"), corto.index("_a_la_vista(cuerpo"))
        ver = ropa.split("\ndef _a_la_vista(")[1].split("\ndef ")[0]
        self.assertIn("polygons", ver)                    # por caras enteras: con un vértice escondido la cara no se dibuja
        self.assertIn("VISTA", ver)                       # hasta un poco arriba de donde el fondo toca la piel, en cada lado
        medir = ropa.split("\ndef hueco_del_short(")[1].split("\ndef ")[0]
        self.assertIn("_piel(cuerpo, solo_la_que_se_ve=True)", medir)      # contra la piel que sí se dibuja
        self.assertIn("find_nearest(", medir)
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("R.hueco_del_short(act)", vestir)
        self.assertIn("HUECO_BAJO_EL_SHORT", vestir)
        self.assertLess(vestir.index("R.de_corto("), vestir.index("R.hueco_del_short(act)"))
        self.assertIn("HUECO_BAJO_EL_SHORT", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_el_equipo_que_la_voz_deja_fuera_se_va(self):
        """L53: «…y Argelia quedó fuera» y en la imagen no pasaba nada."""
        rivales = {"AUT-1982", "ALG-1982"}
        self.assertEqual(lab3d.se_va("El gol cayó a los diez minutos, y Argelia quedó fuera.", rivales), "ALG-1982")
        self.assertIsNone(lab3d.se_va("Argelia ganó su partido.", rivales))
        self.assertIsNone(lab3d.se_va("Y Chile quedó fuera.", rivales))            # no es un equipo de este Short
        g = {"slug": "x", "deporte": "futbol", "scenes": [
            {"narration_es": "Argelia terminó antes.", "visual": {}, "dibujo": {"lugar": "bandera", "pais": "ALG"}},
            {"narration_es": "Alemania y Austria.", "visual": {}, "dibujo": {"lugar": "estadio", "accion": "juntos", "equipo": "GER-1982", "rival": "AUT-1982"}},
            {"narration_es": "El gol cayó pronto, y Argelia quedó fuera.", "visual": {}, "dibujo": {"lugar": "estadio", "accion": "senalar"}}]}
        self.assertEqual([e.get("fuera") for e in lab3d.elenco(g)], [None, None, "ALG-1982"])

    def test_la_palabra_va_arriba_cuando_nombra_al_numero(self):
        """L46 y L52: con todas abajo se leía «1982 Mundial» y «10 minuto»."""
        arriba = [{"valor": "1982", "etiqueta": "MUNDIAL"}, {"valor": "1970", "etiqueta": "AÑO"}, {"valor": "10", "etiqueta": "MINUTO"},
                  {"valor": "4", "etiqueta": "CARRIL"}]
        abajo = [{"valor": "40", "etiqueta": "TONELADAS"}, {"valor": "10", "etiqueta": "MINUTOS"}, {"valor": "2", "etiqueta": "MILÍMETROS"},
                 {"valor": "9.58", "etiqueta": "SEGUNDOS"}, {"valor": "3285", "etiqueta": "KILÓMETROS"}]
        self.assertEqual([lab3d.palabra_arriba(c) for c in arriba + abajo], [True] * len(arriba) + [False] * len(abajo))
        plan = lab3d.plan_3d({"narration_es": "Fue en 1982.", "dibujo": {"lugar": "bandera", "pais": "ALG", "cifra": arriba[0]}}, 1, "futbol")
        self.assertIs(plan["palabra_arriba"], True)
        self.assertEqual(plan["palabra"], {"es": "MUNDIAL", "en": "WORLD CUP"})

    def test_un_rotulo_en_singular_es_un_error(self):
        """L52 y 139: «10 MINUTO». Lo que cuenta más de uno va en plural; la palabra que nombra al número va arriba de él."""
        self.assertTrue(lab3d.rotulo_en_singular({"valor": "9.58", "etiqueta": "SEGUNDO"}))
        self.assertTrue(lab3d.rotulo_en_singular({"valor": "40", "etiqueta": "tonelada"}))
        for bien in ({"valor": "10", "etiqueta": "MINUTO"}, {"valor": "10", "etiqueta": "MINUTOS"}, {"valor": "1", "etiqueta": "PERSONA"},
                     {"valor": "1982", "etiqueta": "MUNDIAL"}, {"valor": "2-1", "etiqueta": "GOL"}, {"valor": "7"}, {}):
            self.assertFalse(lab3d.rotulo_en_singular(bien), bien)
        malo = lab3d.errores_del_rotulo({"lugar": "pista", "cifra": {"valor": "9.58", "etiqueta": "SEGUNDO"}})
        self.assertEqual([e["regla"] for e in malo], ["PALABRA_EN_SINGULAR"])
        self.assertEqual(lab3d.errores_del_rotulo({"lugar": "pista", "cifra": {"valor": "9.58", "etiqueta": "SEGUNDOS"}}), [])

    def test_si_la_voz_dice_que_riegan_la_cancha_se_ve(self):
        """L33, 244 y 245: «la riegan todos los días» y nadie regaba."""
        def riego(voz, lugar="tenis"):
            return lab3d.plan_3d({"narration_es": voz, "dibujo": {"lugar": lugar, "accion": "festejar"}}, 4, "tenis").get("riego", False)
        self.assertTrue(riego("Por eso la riegan todos los días."))
        self.assertTrue(riego("Un jardinero la moja con la manguera."))
        self.assertFalse(riego("Por eso la cuidan todos los días."))
        self.assertFalse(riego("La riegan todos los días.", "estadio"))

    def test_el_peloteo_de_tenis_va_y_viene_y_lo_gana_el_protagonista(self):
        """L24 a L31: la pelota no cruzaba la red y los golpes no sonaban en su cuadro."""
        for dur in (3.0, 4.45, 6.0, 8.0):
            golpes = lab3d.voleas(dur)
            self.assertEqual([q for _, q in golpes], [1, 0] * (len(golpes) // 2))          # se la pasan: rival, protagonista…
            self.assertEqual(golpes[-1][1], 0)                                              # y el punto es del protagonista
            self.assertGreaterEqual(dur - golpes[-1][0], 2.0)                               # con tiempo para verlo botar y festejar
            tiempos = [t for t, _ in golpes]
            self.assertTrue(all(abs((b - a) - lab3d.VUELO_VOLEA) < 1e-6 for a, b in zip(tiempos, tiempos[1:])))
        plan = {"lugar": "tenis", "accion": None, "cifra": {"valor": "2"}}
        self.assertTrue(lab3d.es_peloteo(plan, "tenis"))
        self.assertFalse(lab3d.es_peloteo({**plan, "accion": "senalar"}, "tenis"))
        ev = lab3d.eventos(plan, "tenis", 4.45)
        self.assertEqual([t for n, t, _ in ev if n == "toc"], [t for t, _ in lab3d.voleas(4.45) if t > 0.1])       # cada raquetazo suena
        self.assertEqual(ev[-1][0], "publico")

    def test_lo_que_pasa_detras_de_la_cabeza_se_mide_viendo(self):
        """254, L19 y L59: el techo, el frente de un balcón o una raya del piso quedaban detrás de una cara porque la cámara
        solo conocía las líneas que alguien había registrado a mano. Ahora mira el dibujo que de verdad queda detrás: el
        público pintado no cuenta como línea, una franja clara sí, y en el piso basta una raya delgada."""
        import random
        from PIL import Image, ImageDraw
        from sports import sedes_lab3d
        umbral = _constantes("escena_lab3d.py", "SALTO_FONDO")[0]
        self.assertEqual(sedes_lab3d.salto([10, 10, None, 50, 52]), 40)            # sin dato vale lo anterior
        self.assertEqual(sedes_lab3d.salto([10, 20, 30, 40], 3), 30)               # y se compara a `paso` lugares
        self.assertEqual(sedes_lab3d.salto([None, None]), 0.0)
        azar = random.Random(7)
        tribuna = Image.new("RGB", (800, 1200), (70, 74, 90))
        lapiz = ImageDraw.Draw(tribuna)
        for _ in range(9000):                                                     # el público: cabezas claras y oscuras
            x, y, tono = azar.randrange(800), azar.randrange(1200), azar.choice((35, 60, 120, 150))
            lapiz.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(tono, tono, tono))
        lapiz.rectangle([0, 580, 800, 620], fill=(236, 236, 232))                 # el frente de un balcón
        gris, u0, u1 = sedes_lab3d.suave(tribuna, True)
        self.assertEqual((u0, u1), (0.0, 1.0))
        columna = [float(t) for t in gris[:, gris.shape[1] // 2]]
        self.assertLess(sedes_lab3d.salto(columna[20:120], 3), umbral)            # pura gente: detrás de la cabeza no pasa nada
        self.assertGreaterEqual(sedes_lab3d.salto(columna[120:180], 3), umbral)   # el balcón sí es una línea
        ancho = Image.new("RGB", (sedes_lab3d.ANCHO_MEDIDO * 2, 40), (70, 74, 90))
        _gris, u0, u1 = sedes_lab3d.suave(ancho, True)
        self.assertEqual((u0, u1), (0.25, 0.75))                                  # de un telón solo se mide el centro
        piso = Image.new("RGB", (400, 400), (176, 92, 60))
        ImageDraw.Draw(piso).rectangle([0, 200, 400, 203], fill=(240, 240, 235))  # una raya de la cancha, de 4 pixeles
        gris, _u0, _u1 = sedes_lab3d.suave(piso, False)
        self.assertGreaterEqual(sedes_lab3d.salto([float(t) for t in gris[:, 200]], 3), umbral)
        estadio, _u0, _u1 = sedes_lab3d.suave(sedes_lab3d.telon("molinon-1982", False), True)
        centro = [float(t) for t in estadio[:, estadio.shape[1] // 2]]
        self.assertGreaterEqual(sedes_lab3d.salto(centro, 3), umbral)             # el estadio pintado tiene sus franjas
        self.assertLess(sedes_lab3d.salto(centro[:200], 3), umbral)               # y el cielo, ninguna
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        malas = src[src.index("def _lineas_malas"):]
        self.assertIn("_salto_detras(pos, p) >= SALTO_FONDO", malas[:malas.index("\ndef ", 10)])     # la cámara y el control lo usan
        self.assertGreaterEqual(_constantes("escena_lab3d.py", "AIRE_CORONILLA")[0], 0.05)           # y con aire sobre el pelo

    def test_el_cielo_sigue_arriba_del_telon(self):
        """Una toma desde abajo (el cierre del Azteca, con la cabeza contra el cielo) veía dónde acaba el cielo pintado y,
        encima, el vacío gris. El cielo se alarga en toda escena con telón, uno solo por escena, y el control avisa si por
        la orilla de arriba del cuadro no hay nada detrás."""
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("N._cielo(_telon())", src[src.index("\ndef escena("):src.index("\ndef _escena(")])
        revisar = src[src.index("\ndef revisar_escena("):]
        revisar = revisar[:revisar.index("\ndef ", 10)]
        self.assertIn("if _hueco_arriba():", revisar)
        self.assertIn('anota("HUECO_EN_EL_CIELO"', revisar)
        tenis = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8")
        cielo = tenis[tenis.index("\ndef _cielo("):]
        self.assertIn('bpy.data.objects.get("cielo_lab") is not None', cielo[:cielo.index("\ndef ", 10)])

    def test_los_adornos_del_lugar_salen_enteros_o_no_salen(self):
        """La orilla del cuadro partía un frasco de la repisa y el tablero de herramientas del taller (239): cada adorno
        lleva su marca, la cámara descarta la toma que lo corta y el control lo mide."""
        sets = (ROOT / "sports" / "sets_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('bote["adorno"] = 1', sets)
        self.assertIn('tablero["adorno"], tablero["a_cuadro"] = 1, "marco"', sets)
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        toma = src[src.index("\ndef _malas_en_la_toma("):]
        self.assertIn("_adornos_cortados(", toma[:toma.index("\ndef ", 10)])
        encuadre = src[src.index("\ndef _revisar_encuadre("):]
        self.assertIn('"ADORNO_CORTADO"', encuadre[:encuadre.index("\ndef ", 10)])

    def test_la_raqueta_de_quien_habla_da_la_cara_a_la_camara(self):
        """Colgaba con el aro hacia adelante y las cuerdas viendo de lado: de frente se veía de canto, como una línea roja
        (47). Ahora cuelga hacia afuera con las cuerdas hacia la cámara, y el control mide cuánto le da la cara."""
        tenis = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8")
        lado = tenis[tenis.index("\ndef al_lado("):]
        lado = lado[:lado.index("\ndef ", 10)]
        self.assertIn("_mano_fija(p, lado, frames, (0.0, -1.0, 0.12), ", lado)  # las cuerdas ven al frente, hacia la cámara
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        encuadre = src[src.index("\ndef _revisar_encuadre("):]
        encuadre = encuadre[:encuadre.index("\ndef ", 10)]
        self.assertIn("_de_cara(q, sc.camera.matrix_world.translation)", encuadre)
        self.assertIn('"RAQUETA_DE_CANTO"', encuadre)
        self.assertTrue(0.3 <= _constantes("escena_lab3d.py", "CANTO")[0] <= 0.5)

    def test_una_raya_del_piso_no_va_pegada_a_la_orilla_de_abajo(self):
        """La pregunta del tenis salía con una raya de la cancha pegada a la orilla de abajo del cuadro: una tira blanca a lo
        ancho, como un defecto del video. La cámara descarta esa toma y el control la mide (de paso no cuenta)."""
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        toma = src[src.index("\ndef _malas_en_la_toma("):]
        self.assertIn("_raya_en_la_orilla(pos, mira, lente)", toma[:toma.index("\ndef ", 10)])
        encuadre = src[src.index("\ndef _revisar_encuadre("):]
        encuadre = encuadre[:encuadre.index("\ndef ", 10)]
        self.assertIn('"LINEA_EN_LA_ORILLA"', encuadre)
        self.assertIn('regla.startswith("LINEA_")', encuadre)                # se mide como las demás líneas: de paso no cuenta
        raya = src[src.index("\ndef _raya_en_la_orilla("):]
        raya = raya[:raya.index("\ndef ", 10)]
        self.assertIn("orilla - encima >= SALTO_FONDO", raya)                # la orilla, más clara que el piso de encima
        self.assertGreaterEqual(len(_constantes("escena_lab3d.py", "COLUMNAS_ORILLA")[0]), 5)

    def test_el_peloteo_se_ve_desde_arriba_y_del_lado_de_la_raya(self):
        """Desde 6.5 de alto la banda de la red pasaba detrás de la cabeza de la jugadora, y desde su izquierda la raya del
        centro se le perdía detrás de las piernas. La cámara va más alta que 2.03 + 0.441 × 13 (la altura desde la que la
        banda, a 13 de distancia, le queda por arriba de la coronilla) y del lado de la raya; quien espera, sostiene la
        raqueta con las dos manos y no lleva la mano libre abierta sobre el abdomen (241)."""
        import re
        tenis = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8")
        peloteo = tenis[tenis.index("\ndef peloteo("):]
        peloteo = peloteo[:peloteo.index("\ndef ", 10)]
        toma = re.search(r"tomas = \[\(1, frames, Vector\(\(([-\d.]+), red - ([\d.]+), ([\d.]+)\)\), Vector\(\(([-\d.]+), red - ([\d.]+), ([\d.]+)\)\)", peloteo)
        self.assertIsNotNone(toma)
        x0, lejos0, alto0, x1, lejos1, alto1 = map(float, toma.groups())
        ella = float(re.search(r"sitios = \(\(([-\d.]+), red - ([\d.]+)", peloteo).group(1))
        de_la_red = float(re.search(r"sitios = \(\(([-\d.]+), red - ([\d.]+)", peloteo).group(2))
        for x, lejos, alto in ((x0, lejos0, alto0), (x1, lejos1, alto1)):
            banda = 0.914 * 2.2                                              # la red al centro, en unidades
            sobre_ella = alto * de_la_red / lejos + banda * (1 - de_la_red / lejos)      # por dónde le pasa la banda
            self.assertGreater(sobre_ella, 2.3 * 1.95, (x, lejos, alto))     # arriba de su coronilla, con aire
            self.assertGreater(x, ella)                                      # del lado de la raya del centro (x = 0)
        self.assertIn('p.dedos_actor = {"l": "agarra"}', peloteo)
        listo = _constantes("tenis_lab3d.py", "LISTO")[0]
        puno, libre = listo[0], listo[3]
        self.assertLess(sum((a - b) ** 2 for a, b in zip(puno, libre)) ** 0.5, 0.2)      # la mano libre, junto a la raqueta

    def test_de_espaldas_no_asoman_las_pestanas(self):
        """Vista de espaldas, la pieza de pestañas y cejas del actor asomaba fuera del contorno de la cara (240): en los
        cuadros en que la cara ya no se le ve a la cámara, no se dibujan; y no reaparecen cuando el actor está escondido."""
        import math
        act = (ROOT / "sports" / "actuacion_lab3d.py").read_text(encoding="utf-8")
        f = act[act.index("\ndef de_espaldas("):]
        f = f[:f.index("\ndef ", 10)]
        self.assertIn('act.malla("eyelashes"), act.malla("eyebrows")', f)
        self.assertIn("fuera = cabeza.hide_render or frente.dot(hacia) < ESPALDAS", f)
        self.assertIn('o.keyframe_insert("hide_render", frame=f)', f)
        self.assertIn("ESPALDAS = math.cos(math.radians(105))", act)
        self.assertLess(math.cos(math.radians(105)), 0)                      # de perfil todavía se ven
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        vestir = src[src.index("\ndef vestir_actores("):]
        self.assertIn("A.de_espaldas(act, p, cuadros)", vestir[:vestir.index("\ndef ", 10)])

    def test_la_maroma_cae_sin_brincos(self):
        """176, escenas 0 y 3: las piernas cambiaban de pose al tocar el pasto y la cadera subía por escalones."""
        fuente = (ROOT / "sports" / "jugadas_lab3d.py").read_text(encoding="utf-8")
        cuerpo = fuente[fuente.index("def maroma("):fuente.index("HACE = ")]
        aire = cuerpo[cuerpo.index("elif k <= 1:"):cuerpo.index("u = t - CAYO")]
        self.assertIn("P._piernas_plantadas(p, llega)", aire)                 # ya en el aire buscan la pose con que pisan
        self.assertIn("falta = -_planta(p)", cuerpo)

    def test_el_signo_solo_sale_si_la_voz_pregunta(self):
        """Laboratorio de arranque: si la escena afirma, el «?» gigante no sale, igual que en el 2D."""
        escena = {"dibujo": {"lugar": "pregunta", "accion": "pensar", "objeto": "cronometro"}}
        for voz, sale in (("¿Por qué el hockey tiene tres tiempos?", True), ("El hockey tiene tres tiempos.", False)):
            plan = lab3d.plan_3d({**escena, "narration_es": voz}, 0, "hockey")
            self.assertEqual(plan.get("signo", True), sale, voz)
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        cuerpo = fuente[fuente.index("def _pregunta("):]
        self.assertIn('if plan.get("signo", True):', cuerpo[:cuerpo.index("\ndef ", 10)])

    def test_el_techo_de_wimbledon_no_raya_la_cabeza(self):
        """170, escena 3: el canto casi blanco del techo cruzaba la cabeza de quien sostiene la raqueta desde cualquier cámara
        (un salto de 118 contra la sombra de abajo). El canto va verde gris y la sombra llega poco a poco."""
        from sports import sedes_lab3d
        umbral = _constantes("escena_lab3d.py", "SALTO_FONDO")[0]
        im = sedes_lab3d.telon("wimbledon", False).convert("L")
        y0, y1 = (int(sedes_lab3d.Telon(False).y(v)) for v in (0.224, 0.262))            # del canto a la sombra, sin lo que asoma arriba
        for x in (int(im.width * k) for k in (0.38, 0.44, 0.555, 0.6)):                 # entre un letrero y otro
            columna = list(im.crop((x - 12, y0, x + 12, y1)).resize((1, y1 - y0), 1).getdata())
            self.assertLess(sedes_lab3d.salto(columna, 10), 1.5 * umbral, x)        # eran 96 a 146; en la escena se ve más lejos y suave

    def test_la_camara_y_el_control_miden_las_lineas_en_los_mismos_cuadros(self):
        """170, escena 3: la toma salía limpia en sus cinco momentos y entre dos de ellos el techo cruzaba la cabeza."""
        self.assertEqual(lab3d.cuadros_de_las_lineas(12), [1, 6, 11, 12])
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        for quien in ("def _malas_en_la_toma(", "def _revisar_encuadre("):
            cuerpo = fuente[fuente.index(quien):]
            self.assertIn("lab3d.cuadros_de_las_lineas(frames)", cuerpo[:cuerpo.index("\ndef ", 10)], quien)

    def test_la_palabra_de_arriba_cuenta_como_lo_primero_que_se_ve(self):
        """171, escena 1: el control daba por vacío lo de arriba de «2004», donde va escrito «AÑO»."""
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        cuerpo = fuente[fuente.index("def _revisar_encuadre("):]
        self.assertIn("_ver(_sitio_palabra()", cuerpo[:cuerpo.index("\ndef ", 10)])

    def test_el_techo_de_la_tribuna_no_es_blanco_de_dia(self):
        """Una camiseta blanca se perdía contra el canto casi blanco del techo, de los hombros para arriba (220 y 254): de
        día el techo y sus postes van a media luz. De noche siguen como estaban."""
        from PIL import ImageStat
        from sports import sedes_lab3d
        fila = int(sedes_lab3d.Telon(False).y(0.340))                       # a media altura del canto del techo de El Molinón
        for noche, tope in ((False, 190), (True, 190)):
            im = sedes_lab3d.telon("molinon-1982", noche).convert("L")
            centro = im.crop((im.width // 2 - 300, fila - 6, im.width // 2 + 300, fila + 6))
            self.assertLess(ImageStat.Stat(centro).mean[0], tope, noche)
        self.assertLess(sedes_lab3d.CANTO_DEL_TECHO[False], 0.75)
        self.assertEqual(sedes_lab3d.CANTO_DEL_TECHO[True], 1.0)
        self.assertLess(max(_constantes("escena_lab3d.py", "CUBIERTA_DE_DIA")[0]), 190)

    def test_la_silla_del_juez_sale_entera_o_no_sale(self):
        # la orilla del cuadro partía la silla del juez cuando la jugadora señala el número (lista del 28 dic, 239): es una
        # sola pieza que puede faltar, y se quita de la toma que la parte en vez de obligar a cambiar de toma
        tenis, escena = ((ROOT / "sports" / f"{n}_lab3d.py").read_text(encoding="utf-8") for n in ("tenis", "escena"))
        self.assertIn('S._juntar(piezas, "silla_juez"', tenis)
        self.assertIn('silla["se_quita"]', tenis)
        camaras = escena.split("def camaras(")[1].split("\ndef ")[0]
        self.assertIn("quitar_lo_que_no_cabe(frames)", camaras)
        self.assertIn("o.hide_render = o.hide_viewport = True", escena.split("def quitar_lo_que_no_cabe(")[1].split("\ndef ")[0])
        self.assertIn("_adornos_cortados(_ver, True)", escena.split("def _revisar_encuadre(")[1])     # el control sí la cuenta
        self.assertNotIn("True", escena.split("def _malas_en_la_toma(")[1].split("\ndef ")[0].split("_adornos_cortados(")[1].split("\n")[0])

    def test_la_pelota_de_tenis_es_de_fieltro_y_se_le_ve_la_costura(self):
        # la costura blanca apenas se distinguía y la pelota brillaba como plástico (lista del 28 dic, 40 y 45)
        from PIL import Image
        fuente = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8")
        medio, = _constantes("tenis_lab3d.py", "MEDIA_COSTURA")
        self.assertGreaterEqual(2 * medio * 33, 3.5)              # en una pelota de 33 mm de radio, 3.5 mm o más de costura
        pinta = next(n for n in ast.parse(fuente).body if isinstance(n, ast.FunctionDef) and n.name == "_dibujo_de_fieltro")
        mundo = {"Path": Path, "MEDIA_COSTURA": medio}
        exec(compile(ast.Module([pinta], []), "tenis_lab3d", "exec"), mundo)
        with tempfile.TemporaryDirectory() as tmp:
            im = Image.open(mundo["_dibujo_de_fieltro"](Path(tmp) / "pelota.png")).convert("RGB")
        ancho, alto = im.size
        blanca = lambda x, y: min(im.getpixel((x, y))) > 225      # noqa: E731
        vueltas = [sum(blanca(x, y) for y in range(alto)) for x in range(0, ancho, 16)]
        self.assertTrue(all(vueltas), "la costura da toda la vuelta: se ve desde cualquier lado")
        self.assertGreater(sum(blanca(x, y) for x in range(0, ancho, 4) for y in range(0, alto, 4)) / (ancho * alto / 16), 0.03)
        ya = fuente.split("def fieltro(")[1].split("\ndef ")[0]
        self.assertIn('b.inputs["Roughness"].default_value = 0.9', ya)
        self.assertIn("ShaderNodeBump", ya)
        self.assertIn("N.fieltro(E.TEX)", (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8").split("def camaras(")[1].split("\ndef ")[0])

    def test_el_pizarron_dice_la_medida_del_guion(self):
        # lo escrito en el pizarrón eran rayitas que no decían nada (lista del 28 dic, 64): ahora lleva la medida que el
        # Short dio con su número, junto a la cota de la capa que mide
        g = {"slug": "x", "deporte": "tenis", "scenes": [
            {"narration_es": "La capa mide apenas unos dos milímetros.", "visual": {"tipo": "numero", "valor": "2"},
             "dibujo": {"lugar": "tenis", "accion": "senalar", "cifra": {"valor": "2", "etiqueta": "MILÍMETROS", "etiqueta_en": "MILLIMETERS"}}},
            {"narration_es": "Debajo hay piedra caliza blanca, y más abajo, capas de piedra.", "visual": {"tipo": "icono", "objeto": "balon"},
             "dibujo": {"lugar": "taller", "objeto": "pelota_tenis"}},
            {"narration_es": "Usan cuarenta toneladas.", "visual": {"tipo": "numero", "valor": "40"},
             "dibujo": {"lugar": "tenis", "cifra": {"valor": "40", "etiqueta": "TONELADAS", "etiqueta_en": "TONS"}}}]}
        self.assertEqual([d.get("medida") for d in lab3d.elenco(g)], [None, "2 mm", None])
        self.assertEqual(lab3d.plan_3d(g["scenes"][1], 1, "tenis", "x", lab3d.elenco(g)[1]).get("medida"), "2 mm")
        sin = {**g, "scenes": g["scenes"][1:]}                       # sin una medida en el Short, el pizarrón no inventa una
        self.assertEqual([d.get("medida") for d in lab3d.elenco(sin)], [None, None])
        sets = (ROOT / "sports" / "sets_lab3d.py").read_text(encoding="utf-8")
        pizarron = sets.split("def _pizarron(")[1].split("\ndef ")[0]
        self.assertIn("d.text(", pizarron)
        self.assertNotIn("renglones de gis", pizarron)
        self.assertIn('plan.get("medida")', (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8").split("S.taller(")[1].split("\n")[0])

    def test_cada_accion_lleva_su_cara(self):
        # sonreía igual al pensar, al explicar y al concentrarse; la sorpresa y el festejo se parecían; las cejas casi no
        # cambiaban, los ojos iban abiertos del todo y las sonrisas eran iguales de los dos lados (lista del 28 dic: 28,
        # 29, 30, 31, 36 y 107)
        caras, = _constantes("actuacion_lab3d.py", "CARAS")
        for gesto in ("duda", "explica", "atento", "triste", "amable", "sonrisa", "feliz", "risa", "asombro"):
            self.assertIn(gesto, caras)
        for gesto in ("duda", "atento", "triste"):                   # sin sonrisa: no parten de una cara que sonríe
            self.assertEqual(caras[gesto][0], "", gesto)
        sube_i, sube_d, ceno_i, ceno_d = caras["duda"][1]
        self.assertGreater(sube_i - sube_d, 0.01)                    # una ceja arriba y la otra abajo
        self.assertLess(ceno_i * ceno_d, 0)
        self.assertGreaterEqual(len({c[1] for c in caras.values()}), 7)       # las cejas cambian de una cara a otra
        for gesto, (_, _, parpados, _, _) in caras.items():          # solo el asombro abre los ojos del todo
            (self.assertGreater if gesto == "asombro" else self.assertLess)(parpados[0], 0, gesto)
        self.assertGreater(caras["risa"][2][2], 0)                   # al reír sube el párpado de abajo; en el asombro, no
        self.assertEqual(caras["asombro"][2][2], 0)
        self.assertNotEqual(caras["amable"][3][1], caras["amable"][3][2])     # la sonrisa no es igual de los dos lados
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        for funcion, cara in (("pensar", "duda"), ("senalar", "explica"), ("se_va", "triste")):
            self.assertIn(f'p.cara_actor = "{cara}"', escena.split(f"def {funcion}(")[1].split("\ndef ")[0].replace(
                'p.dedos_actor, p.cara_actor = {"l": "relajada", "r": "relajada"}, "triste"', 'p.cara_actor = "triste"'), funcion)
        peloteo = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8").split("def peloteo(")[1].split("\ndef ")[0]
        self.assertIn('p.caras = [(1, "atento"), (int((tgana + 0.9) * fps), "triste" if quien else "risa")]', peloteo)
        vestir = escena.split("def vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn('cambios.insert(0, (1, getattr(p, "cara_actor", "sonrisa")))', vestir)      # la cara de arranque también
        actuacion = (ROOT / "sports" / "actuacion_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("reposo = _parpados_de(act, f + df)", actuacion.split("def parpadear(")[1].split("\ndef ")[0])

    def test_los_ojos_van_a_lo_que_mira(self):
        # sostenía el balón con la mirada en otra parte (lista del 28 dic: 34 y 150). Primero se le puso una mirada al empezar
        # y otra a media escena, si la escena era larga: a los 2.6 s, con el balón junto al pecho y girándolo, veía a la
        # cámara (150 seguía igual). Ahora la mirada va con lo que hace: mientras lo tiene junto al pecho y lo gira, lo mira;
        # ve a la cámara cuando se lo ofrece y para despedirse, y entonces lo deja quieto. Los ojos acompañan a la cabeza sin
        # girar de más (a 20° el ojo de estos actores queda en blanco)
        import math
        from sports import manos_lab3d as M
        ve, ofrece = M.ve_el_balon, M.ofrece_el_balon
        self.assertEqual(ve(0.0, 5.6), 1.0)
        self.assertEqual(ve(1.5, 5.6), 0.0)                          # lo ofrece: a la cámara
        self.assertEqual(ve(4.0, 5.6), 0.0)
        self.assertGreater(ve(2.63, 5.6), 0.95)                      # otra vez junto al pecho: lo mira (antes, 0.18)
        self.assertEqual(ve(3.0, 5.6), 1.0)
        self.assertGreater(ve(2.63, 4.3), 0.95)                      # también en una escena corta (antes no lo volvía a ver)
        for dura in (2.4, 3.5, 4.3, 5.6, 6.6):
            for k in range(int(dura * 30) + 1):
                t = k / 30
                self.assertTrue(0.0 <= ve(t, dura) <= 1.0, (dura, t))
                if ofrece(t) > 0.999:                                # ofrecido del todo: a la cámara (la mirada regresa
                    self.assertLess(ve(t, dura), 0.15, (dura, t))    # al balón un instante antes de que las manos lo traigan)
                if ofrece(t) == 0.0 and ofrece(t + M.MIRA_ANTES) == 0.0 and t <= M.se_despide(dura):
                    self.assertEqual(ve(t, dura), 1.0, (dura, t))    # junto al pecho: lo mira
            self.assertEqual(ve(dura, dura), 0.0, dura)              # y la escena termina viendo a la cámara
            self.assertEqual(ve(dura - 0.4, dura), 0.0, dura)
        # se despide un segundo antes de acabar; si para entonces apenas habría bajado la mirada, ya no la baja: en la escena
        # de 5.6 s (el cierre de 111) bajaba a ver el balón a los 4.1 y la subía a los 4.6, un cabeceo
        self.assertAlmostEqual(M.se_despide(6.6), 5.6)
        self.assertAlmostEqual(M.se_despide(4.3), 3.3)
        self.assertLess(M.se_despide(5.6), 3.3 + 0.95 - M.MIRA_ANTES - 0.44)
        self.assertEqual(max(ve(k / 30, 5.6) for k in range(int(3.8 * 30), int(5.6 * 30) + 1)), 0.0)
        self.assertEqual(ve(3.0, 3.5), 0.0)                          # en una escena corta tampoco alcanza
        for d10 in range(20, 91):                                    # dure lo que dure: cada mirada al balón dura lo suyo
            dura = d10 / 10
            abajo = [ve(k / 30, dura) > 0.5 for k in range(int(dura * 30) + 1)] + [False]
            desde = None
            for k, lo_ve in enumerate(abajo):
                if lo_ve and desde is None:
                    desde = k
                if not lo_ve and desde is not None:
                    if desde > 0:                                    # (la primera es con la que abre la escena)
                        self.assertGreaterEqual((k - desde) / 30, 0.8, (dura, desde / 30))
                    desde = None
            tope, dentro = 0.0, False
            for v in [ve(k / 30, dura) for k in range(int(dura * 30) + 1)] + [0.0]:
                if v > 0.0:
                    tope, dentro = max(tope, v), True
                elif dentro:                                         # ni una mirada a medias: si baja a verlo, lo ve
                    self.assertGreater(tope, 0.95, dura)
                    tope, dentro = 0.0, False
        self.assertEqual(ofrece(0.0), 0.0)
        self.assertEqual(ofrece(1.6), 1.0)
        self.assertEqual(ofrece(2.6), 0.0)
        self.assertEqual(ofrece(4.0), 1.0)

        def mecido(t, dura):                                         # los grados que el balón va girado en las manos
            giro = M.balon_al_pecho(t, 0.13, dura)[1]
            return math.degrees(math.acos(max(-1.0, min(1.0, (giro[0][0] + giro[1][1] + giro[2][2] - 1) / 2))))
        for dura in (4.3, 5.6, 6.6):                                 # lo gira mientras lo ve; con la mirada en la cámara, casi quieto
            cuadros = [k / 30 for k in range(int(dura * 30) + 1)]
            self.assertGreater(max(mecido(t, dura) for t in cuadros if ve(t, dura) == 1.0), 8.0, dura)
            self.assertLess(max(mecido(t, dura) for t in cuadros if ve(t, dura) == 0.0), 4.5, dura)
        fuente = (ROOT / "sports" / "actuacion_lab3d.py").read_text(encoding="utf-8")
        arbol = ast.parse(fuente)
        tope = next(n.value for n in arbol.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "OJOS")
        self.assertLessEqual(eval(compile(ast.Expression(tope), "OJOS", "eval"), {"math": math}), math.radians(10))
        self.assertNotIn("_ve_el_balon", fuente)                     # la cuenta es una sola y vive en manos_lab3d
        sostener = fuente.split("def sostener(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.ve_el_balon(", sostener)
        self.assertIn("p.mirada = ", sostener)
        self.assertIn("manos_lab3d.balon_al_pecho((f - f0) / fps, radio / s, dura)", sostener)      # el balón sabe cuánto dura la escena
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("p.mirada = ", escena.split("def senalar(")[1].split("\ndef ")[0])
        self.assertIn("A.ojos_a(act, p.mirada, cuadros)", escena.split("def vestir_actores(")[1].split("\ndef ")[0])
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d.ve_el_balon", guia)

    def test_la_cabeza_se_mide_con_la_de_quien_actua(self):
        """Snow lleva la cabeza más arriba que Rain: con una sola medida, la de ella, un borde de la tribuna, un texto o la
        orilla del cuadro podían quedar en la frente de un futbolista sin que ninguna regla lo midiera."""
        cuerpo, alto = _cuerpos(), _altos()
        coronilla = {quien: cuerpo[quien]["barbilla"][2] + alto[quien] for quien in cuerpo}
        self.assertGreater(coronilla["snow"] - coronilla["rain"], 0.15)
        # la del muñeco sirve para ella: con su talla del laboratorio (30 dic) la coronilla de Rain queda 7 centésimas abajo
        # de la del muñeco, nunca arriba (con la de producción quedaba a 1); a ella no se le sube nada (`_sube_cabeza`)
        self.assertLessEqual(coronilla["rain"], coronilla[None])
        self.assertGreater(coronilla["rain"], coronilla[None] - 0.08)
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(src.count("_sube_cabeza(p)"), 4)               # textos, cara tapada, cabeza cortada y cuerpo de frente
        self.assertIn("barbilla, coronilla = _cabeza(p)", src)                 # y las líneas del lugar

    def test_el_actor_no_sale_doble_ni_los_digitos_pegados(self):
        """247: el desenfoque de movimiento sacaba dos veces al actor que se deforma; 258: «1982» con los dígitos pegados."""
        src = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        vestir = src[src.index("def vestir_actores"):]
        self.assertIn("sin_barrido_doble", vestir[:vestir.index("\ndef ", 10)])
        self.assertGreaterEqual(_constantes("escena_lab3d.py", "AIRE_CIFRAS")[0], 1.2)
        self.assertIn("modulo.texto3d = _texto_con_aire(modulo.texto3d)", src)

    def test_si_la_voz_cuenta_las_capas_se_ven(self):
        sc = {"narration_es": "Debajo hay capas de piedra.", "dibujo": {"lugar": "taller", "objeto": "pelota_tenis"}}
        self.assertEqual(lab3d.plan_3d(sc, 0, "tenis")["aparato"], "capas")

    def test_la_alberca_muestra_de_que_habla_la_voz(self):
        """122: la voz hablaba de tres metros de fondo y los nadadores iban encima de un piso pintado."""
        def plan(voz, **dibujo):
            return lab3d.plan_3d({"narration_es": voz, "dibujo": {"lugar": "alberca", **dibujo}}, 1, "natacion")
        tres = plan("Muchas miden tres metros de fondo: ahí no alcanza a pararse ni un gigante.", cifra={"valor": "3", "etiqueta": "METROS"})
        self.assertEqual((tres["aparato"], tres["hondo"]), ("gigante", 3.0))
        self.assertEqual(plan("La de París medía dos metros con quince.", cifra={"valor": "2.15", "etiqueta": "METROS"})["hondo"], 2.15)
        self.assertEqual(plan("Cada brazada la revuelve, también hacia abajo.", vista="fondo")["aparato"], "revuelve")
        self.assertEqual(plan("Los discos giran con el agua.", vista="fondo")["aparato"], "discos")
        self.assertNotIn("aparato", plan("El centro es un premio."))
        self.assertNotIn("hondo", plan("Nadó cien metros.", cifra={"valor": "100", "etiqueta": "METROS"}))     # la distancia no es el fondo
        self.assertEqual(lab3d.faltantes({"lugar": "alberca", "vista": "fondo"}, "natacion"), [])

    def test_en_el_lodo_se_ven_los_zapatos_de_los_que_habla_la_voz(self):
        def ap(voz, **d):
            return lab3d.plan_3d({"narration_es": voz, "dibujo": {"lugar": "lodo", **d}}, 1, "futbol").get("aparato")
        self.assertEqual(ap("Llevaban tacos que se atornillan."), "tacos")
        self.assertEqual(ap("Con los zapatos mojados."), "zapatos")
        self.assertIsNone(ap("Los tacos ganaron.", cifra={"valor": "3"}))        # con cifra manda el número
        self.assertEqual(lab3d.faltantes({"lugar": "lodo"}, "futbol"), [])

    def test_copas_imprenta_y_portero_del_28_de_diciembre(self):
        for obj in ("copa_mundial", "jules_rimet", "jarra_clarete", "bota_oro", "bandera_USA"):
            self.assertEqual(lab3d.faltantes({"lugar": "pregunta", "accion": "pensar", "objeto": obj}, "futbol"), [], obj)
        self.assertEqual(lab3d.faltantes({"lugar": "objeto", "objeto": "bandera_XYZ"}, "futbol"), ["objeto bandera_XYZ"])
        plan = lab3d.plan_3d({"narration_es": "Se la robaron.", "dibujo": {"lugar": "imprenta", "titulo_periodico": "1983", "objeto": "jules_rimet"}}, 4, "futbol")
        self.assertTrue(Path(plan["portada"]).exists())
        self.assertEqual(lab3d.faltantes({"lugar": "imprenta", "titulo_periodico": "1983", "objeto": "jules_rimet"}, "futbol"), [])
        portero = {"lugar": "hielo", "accion": "patinar", "gorro": "mascara_portero", "rival": "rangers-1959"}
        self.assertTrue(lab3d.de_portero({**portero, "persona": "jacques-plante"}))
        self.assertEqual(lab3d.faltantes({**portero, "persona": "jacques-plante"}, "hockey"), [])
        self.assertIn("campo rival", lab3d.faltantes(portero, "hockey"))        # sin saber quién es el portero no hay a quién ponerle la máscara

    def test_lanzar_solo_donde_se_lanza_y_playeras_de_ficha(self):
        self.assertEqual(lab3d.faltantes({"lugar": "diamante", "accion": "lanzar"}, "beisbol"), [])
        self.assertEqual(lab3d.faltantes({"lugar": "pista", "accion": "lanzar", "objeto": "jabalina"}, "atletismo"), [])
        self.assertIn("acción lanzar", lab3d.faltantes({"lugar": "hielo", "accion": "lanzar"}, "hockey"))
        self.assertEqual(lab3d.faltantes({"lugar": "objeto", "objeto": "playera_ARG-1986-azul"}, "futbol"), [])
        self.assertTrue(lab3d.faltantes({"lugar": "objeto", "objeto": "playera_XYZ"}, "futbol"))



    def test_una_nube_o_el_publico_no_son_una_linea_detras_de_la_cabeza(self):
        # el control de toda la cola (28 dic) marcaba «una línea del fondo por la cabeza» en la playa (las nubes), ante el
        # público de quien cobra el penal y en la fábrica (cada hilada de ladrillo): una línea es lo que sigue derecho a
        # los dos lados de la cabeza; lo demás es dibujo del fondo
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        mundo: dict = {}
        for nombre in ("_bordes", "_es_linea"):
            nodo = next(n for n in ast.parse(fuente).body if isinstance(n, ast.FunctionDef) and n.name == nombre)
            exec(compile(ast.Module([nodo], []), "escena_lab3d", "exec"), mundo)
        bordes, es_linea = mundo["_bordes"], mundo["_es_linea"]
        (lugar, salto), = bordes([100.0] * 10 + [160.0] * 10, 3, 30.0)
        self.assertEqual(salto, 60.0)
        self.assertAlmostEqual(lugar, 9.5, delta=1.6)                               # el borde, a media subida
        self.assertEqual(bordes([None, None, 100.0, None, 104.0], 2, 30.0), [])    # sin dato vale lo anterior
        self.assertEqual(bordes([100.0 + 2 * k for k in range(30)], 3, 30.0), [])  # un degradado no es un borde
        self.assertEqual(len(bordes([100.0] * 8 + [160.0] * 8 + [100.0] * 8, 3, 30.0)), 2)      # una franja: sube y baja
        centro = (20.0, 60.0)
        recta = {-2: [(20.0, 50.0)], -1: [(20.5, 55.0)], 1: [(19.5, 52.0)], 2: [(20.0, 48.0)]}
        inclinada = {-2: [(14.0, 50.0)], -1: [(17.0, 55.0)], 1: [(23.0, 52.0)], 2: [(26.0, 48.0)]}
        nube = {-2: [], -1: [(20.0, 55.0)], 1: [(20.0, 52.0)], 2: []}                # acaba a los lados de la cabeza
        publico = {-2: [(3.0, 50.0)], -1: [(11.0, 55.0)], 1: [(36.0, 52.0)], 2: [(8.0, -48.0)]}
        al_reves = {n: [(k, -d) for k, d in v] for n, v in recta.items()}           # una franja que sube aquí y baja allá
        self.assertTrue(es_linea(centro, recta, 3.5))
        self.assertTrue(es_linea(centro, inclinada, 3.5))
        for no in (nube, publico, al_reves):
            self.assertFalse(es_linea(centro, no, 3.5))
        mide = fuente.split("def _salto_detras(")[1].split("\ndef ")[0]
        self.assertIn("_es_linea((k, d), lados", mide)
        self.assertIn("if not bordes:", mide)                                       # a los lados solo se mira si hay borde
        junta, *ladrillo = map(float, re.search(r"JUNTA, LADRILLO = ([0-9.]+), \(([0-9.]+), ([0-9.]+)\)",
                                                (ROOT / "sports" / "sets_lab3d.py").read_text(encoding="utf-8")).groups())
        umbral, = _constantes("escena_lab3d.py", "SALTO_FONDO")
        tono = 0.299 * 206 + 0.587 * 160 + 0.114 * 130                              # el ladrillo de la fábrica
        self.assertLess((max(ladrillo) - junta) * tono, umbral)                     # la junta ya no es una raya

    def test_la_camara_no_pierde_a_quien_habla_ni_lo_corta_a_media_toma(self):
        # ocho escenas de quien habla frente a la portería salían con la persona fuera del cuadro o diminuta a media toma,
        # y otras dos con los pies en la orilla solo a media bajada: la cámara medía las dos puntas y cinco momentos
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        toma = fuente.split("def _malas_en_la_toma(")[1].split("\ndef ")[0]
        self.assertIn("_se_pierde(pts or [], pos, mira, lente)", toma)
        self.assertIn("for k in (i / 24 for i in range(1, 24) if i % 6):", toma)   # el corte, a lo largo de toda la toma
        self.assertIn("_cortes_malos(pos, mira, lente) + _se_pierde(", toma.split("for k in (i / 24")[1])
        talla, fuera = _constantes("escena_lab3d.py", "TALLA", "FUERA")
        self.assertGreaterEqual(talla, 0.18)                                        # quien habla mide un quinto del alto o más
        self.assertIn("*FUERA.values()", fuente.split("def dirigir(")[1].split("\ndef ")[0])       # y no se perdona ni de paso
        self.assertEqual(set(fuera), {"sale", "chico"})

    def test_quien_habla_mucho_no_se_queda_quieto(self):
        # en las escenas de más de siete segundos, quien señala, piensa o espera de pie se quedaba dos segundos sin moverse
        # (ESCENA_QUIETA en seis escenas de la cola, 28 dic): sus acentos siguen hasta el final
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        senalar = fuente.split("def senalar(")[1].split("\ndef ")[0]
        acentos = [float(x) for x in re.search(r"for d in \(([0-9., ]+)\)", senalar).group(1).split(",")]
        self.assertGreaterEqual(max(acentos), 10.0)
        self.assertLess(max(b - a for a, b in zip(acentos, acentos[1:])), 1.6)
        pensar = fuente.split("def pensar(")[1].split("\ndef ")[0]
        self.assertIn("1.5 * j) / 0.2) ** 2) for j in range(6))", pensar)
        self.assertIn("for j in range(4)]", fuente.split("def de_pie(")[1].split("\ndef ")[0])
        # y al soltar el codo, la mano baja rodeando la cadera, no a través de ella (BRAZO_ATRAVIESA_CUERPO en una pregunta larga)
        self.assertIn("codo.lerp(colgada, baja) + rodeo", pensar)

    def test_botar_la_pelota_se_ve_y_no_tapa_la_cara(self):
        # quien bota la pelota en la raqueta la llevaba al pecho: desde enfrente la raqueta era una raya y, desde abajo, la
        # pelota le subía a la boca en cada bote (control de la cola y un cuadro del 28 dic)
        tenis, escena = ((ROOT / "sports" / f"{n}_lab3d.py").read_text(encoding="utf-8") for n in ("tenis", "escena"))
        botar = tenis.split("def botar(")[1].split("\ndef ")[0]
        alto = float(re.search(r"alto = ([0-9.]+) \* s", botar).group(1))
        self.assertLessEqual(alto, 0.22)                                            # el bote llega al pecho
        donde = ast.literal_eval(re.search(r"donde = (\([-0-9., ]+\))", botar).group(1))
        self.assertLess(abs(donde[2]), 0.08)                                        # la raqueta, a la cintura (el hombro va a 0.47)
        self.assertIn("Vector(donde) * s + Vector((0.01 * s * mece, 0.0, 0.03 * s * golpe))", botar)
        self.assertIn("BOTES.setdefault(o.name, {})[f]", botar)
        nodo = next(n for n in ast.parse(escena).body if isinstance(n, ast.FunctionDef) and n.name == "_encima")
        import math
        mundo = {"math": math}
        exec(compile(ast.Module([nodo], []), "escena_lab3d", "exec"), mundo)
        encima = mundo["_encima"]
        self.assertTrue(encima(0.5, 0.3, 0.05, 0.5, 0.31, 0.02))                    # la pelota, en plena cara
        self.assertFalse(encima(0.5, 0.3, 0.05, 0.5, 0.3 + 0.05 + 0.018, 0.02))     # rozar la orilla no cuenta
        self.assertFalse(encima(0.5, 0.3, 0.05, 0.7, 0.3, 0.02))
        toma = escena.split("def _malas_en_la_toma(")[1].split("\ndef ")[0]
        self.assertIn("_pelota_en_la_cara(pos, mira, lente, sc.frame_current, 12, 12)", toma)
        self.assertIn('(nombre, "la raqueta", DE_CANTO)', toma)                     # la cámara busca desde dónde se le ven las cuerdas
        self.assertIn('"PELOTA_TAPA_LA_CARA"', escena.split("def _revisar_encuadre(")[1].split("\ndef ")[0])

    def test_la_primera_escena_abre_con_el_objeto_y_el_numero(self):
        # 234: el primer cuadro del Short es el que se ve detenido. Quien señala un objeto y la pregunta con su número
        # abrían sin él (PRIMER_CUADRO_VACIO en tres Shorts de la cola, 28 dic)
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("abrir_completo(fps)", fuente.split("def escena(")[1].split("\ndef ")[0])
        abre = fuente.split("def abrir_completo(")[1].split("\ndef ")[0]
        self.assertIn("if IDX[0] != 0:", abre)
        self.assertIn("k.co.x -= fin", abre)
        self.assertIn('o.get("texto") or o.get("a_cuadro")', abre)
        # y el tablero del marcador, que cuelga más abajo que su número, sube para no pegarse al pelo de quien lo señala
        self.assertIn('if plan.get("marcador"):', fuente.split("def _senala(")[1].split("\ndef ")[0])

    def test_la_alberca_tiene_tribuna_en_las_cabeceras(self):
        # control de toda la cola del 28 dic: la toma a lo largo de la alberca («discos», 133) veía el vacío donde se acaba
        # la tribuna, que corre de un solo lado, y arriba de ella (HUECO_EN_EL_CIELO)
        fuente = (ROOT / "sports" / "alberca_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("    _cabeceras()\n", fuente.split("def _alberca(")[1].split("\ndef ")[0])
        cabeceras = fuente.split("def _cabeceras(")[1].split("\ndef ")[0]
        self.assertIn("tira.copy()", cabeceras)                                   # la misma tribuna, con el mismo dibujo
        self.assertIn("for lado in (-1, 1):", cabeceras)                          # en las dos puntas
        self.assertIn("math.radians(90))", cabeceras)                             # de frente a quien mira a lo largo
        self.assertIn("lazo.uv = (0.5, 0.998)", cabeceras)                        # arriba, el color de su última fila
        self.assertIn("tira.parent", cabeceras)                                   # se mueve con el mundo: la esquina no se despega
        (arriba,) = _constantes("alberca_lab3d.py", "ALTO_ARRIBA")
        # desde 1.3 de alto y a 120 de la cabecera, la orilla de arriba del cuadro sube unos 14° sobre el horizonte: 31 de
        # alto. La tribuna mide 25.6
        self.assertGreaterEqual(25.6 + arriba, 2 * (1.3 + 120 * math.tan(math.radians(14))))

    def test_el_numero_de_quien_senala_un_objeto_deja_usar_la_toma_baja(self):
        # control de toda la cola del 28 dic (082, la Bota de Oro en el Bernabéu): de frente los anillos de la tribuna pasan
        # por la cabeza y desde arriba, el círculo central; la toma baja la deja contra el cielo, pero el número iba 0.6 más
        # atrás que la persona y en 4.75: visto desde abajo se le venía encima de la cabeza y la cámara no podía usarla
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        piso, cuerpo, altos = _constantes("escena_lab3d.py", "CIFRA_SOBRE_OBJETO")[0], _cuerpos(), _altos()
        senala = fuente.split("def _senala(")[1].split("\ndef ")[0]
        self.assertIn('P.Personaje("senala", (-0.55 if capas else -1.3 if nombre or ladrillo else -0.7, 0.0, 0), 2.3,', senala)
        # la coronilla del muñeco de 2.3 queda en 4.22 (1.836 tamaños); la de Snow, 0.19 tamaños más arriba (`_sube_cabeza`)
        extra = (cuerpo["snow"]["barbilla"][2] + altos["snow"]) - (cuerpo[None]["barbilla"][2] + altos[None])
        self.assertGreaterEqual(piso - (1.836 + extra) * 2.3, 0.75)
        self.assertIn("_cifra(plan, 0.0, CIFRA_SOBRE_OBJETO, fps, maximo=3.8, y=0.0)", senala)       # a la hondura de quien señala
        self.assertIn("if con_cifra and en_mesa:\n            arriba = _cifra(plan, 0.0, 4.75, fps, maximo=3.8)", senala)   # la mesa del taller no cambia

    def test_el_short_no_abre_con_una_raya_del_piso_en_la_orilla(self):
        # crítica de diseño del 28 dic sobre las hojas ya corregidas: en la pregunta del tenis la punta de la raya de fondo,
        # con su marca del centro, asomaba por una esquina de abajo el primer segundo. Tocaba dos columnas de siete, así que
        # ni la cámara ni el control la contaban (pedían más de la mitad), y era de paso
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        raya = fuente.split("\ndef _raya_en_la_orilla(")[1].split("\ndef _oculto(")[0]
        self.assertIn("pegada(x + lado * k * PASO_ORILLA)", raya)            # a la raya hallada se le sigue a los lados
        self.assertIn("2 * len(hay) > len(COLUMNAS_ORILLA)", raya)           # y la de medio cuadro sigue contando
        paso, tramo, al_abrir = _constantes("escena_lab3d.py", "PASO_ORILLA", "TRAMO_ORILLA", "TRAMO_AL_ABRIR")
        self.assertLessEqual(paso, 0.04)
        self.assertTrue(0.08 <= tramo <= 0.15)                               # la punta medía 0.28 del ancho
        self.assertLessEqual(al_abrir, tramo)                                # al abrir, la cámara exige más que el control
        # el control lo cuenta en el cuadro en que abre el Short aunque sea de paso, y la cámara no acepta esa toma
        encuadre = fuente.split("\ndef _revisar_encuadre(")[1].split("\ndef ")[0]
        self.assertIn('regla == "LINEA_EN_LA_ORILLA" and IDX[0] == 0 and fs[0][0] == cuadros[0]', encuadre)
        toma = fuente.split("\ndef _malas_en_la_toma(")[1].split("\ndef ")[0]
        self.assertIn("if k == 0.0 and IDX[0] == 0:", toma)
        self.assertIn("_raya_en_la_orilla(pos, mira, lente, TRAMO_AL_ABRIR)", toma)
        self.assertIn("*FUERA.values(), AL_ABRIR)", fuente.split("\ndef dirigir(")[1].split("\ndef ")[0])
        # y en la pregunta la raya de fondo queda más atrás de quien habla: a 3.4 la veía la única toma baja con la cabeza
        # limpia (la cámara va a unas 5.7 de quien habla y su orilla de abajo mira el piso a unas 3 de ella)
        tenis = (ROOT / "sports" / "tenis_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('MEDIA - (FONDO_PREGUNTA if plan.get("lugar") == "pregunta" else 3.4)', tenis)
        self.assertGreaterEqual(_constantes("tenis_lab3d.py", "FONDO_PREGUNTA")[0], 3.4 + 0.8)

    def test_en_el_marcador_manda_el_resultado(self):
        # crítica de diseño del 28 dic: al darle aire al «1 - 0» (lista, 129) había quedado de la mitad del alto de las
        # banderas. Ahora el guion va cerca de sus números y las banderas, que se reconocen más chicas, le dejan el centro
        import re
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('RESULTADO = re.compile(r"\\d+ - \\d+")', fuente)
        resultado = re.compile(r"\d+ - \d+")
        for txt, es in (("1 - 0", True), ("19 - 8", True), ("1982", False), ("40", False), ("2 mm", False), ("10", False)):
            self.assertEqual(bool(resultado.fullmatch(txt)), es, txt)
        self.assertLess(_constantes("escena_lab3d.py", "ESPACIO_RESULTADO")[0], 1.0)
        self.assertIn("ESPACIO_RESULTADO if RESULTADO.fullmatch(str(txt)) else 1.7", fuente.split("\ndef _con_espacio(")[1].split("\ndef ")[0])
        tablero = fuente.split("\ndef _tablero(")[1].split("\ndef ")[0]
        self.assertIn('banderas = bool(telas) and not any(t.name.startswith("equipo_") for t in telas)', tablero)
        self.assertIn("lejos, (w, h) = (1.53, (1.02, 0.68)) if banderas else (1.42, (1.2, 0.8))", tablero)
        self.assertIn("_a_lo_ancho(n, 2 * (lejos - w / 2 - 0.03 - AIRE_RESULTADO), 0.78, 0.5)", tablero)
        aire = _constantes("escena_lab3d.py", "AIRE_RESULTADO")[0]
        centro = {que: 2 * (lejos - w / 2 - 0.03 - aire) for que, lejos, w in (("banderas", 1.53, 1.02), ("nombres", 1.42, 1.2))}
        self.assertAlmostEqual(centro["nombres"], 1.26, places=2)            # el nombre de un club no se achica
        self.assertGreaterEqual(centro["banderas"], 1.3 * centro["nombres"])
        self.assertLessEqual(1.53 + 1.02 / 2 + 0.03, 4.3 / 2 - 0.05)         # la bandera, con su filo, cabe en el tablero
        self.assertGreaterEqual(aire, 0.15)                                  # y el uno ya no toca la bandera
        self.assertAlmostEqual(1.02 / 0.68, 1.2 / 0.8, places=2)             # la bandera conserva su proporción

    def test_el_publico_de_cada_sede_no_es_una_cuadricula_de_munecos_iguales(self):
        """169 a 173 y 179 de la lista del 28 dic: el público era el mismo muñeco en cuadrícula, con los cinco colores de la
        ficha repartidos al azar, del mismo tamaño en todas las filas, sin sombra entre fila y fila y tan vivo como quien
        habla. Cada sede con público pasa las reglas que lo miden sobre la gente que de verdad se pintó."""
        from sports import publico_lab3d, sedes_lab3d
        medidas = 0
        for clave in sedes_lab3d.sedes():
            gente = sedes_lab3d.publico(clave)
            if len(gente) < publico_lab3d.MIN_GENTE:
                continue
            medidas += 1
            self.assertEqual(publico_lab3d.revisar(gente), [], clave)
        self.assertGreaterEqual(medidas, 15)
        m = publico_lab3d.medir(sedes_lab3d.publico("molinon-1982"))
        self.assertGreaterEqual(m["siluetas"], 60)                 # complexión, peinado, prenda y postura
        self.assertGreaterEqual(m["tonos"], 20)                    # cada quien su tono de los colores de la sede
        self.assertLess(m["fondo"], 0.85)                          # la fila del fondo, más chica
        self.assertLess(m["luz_abajo"], 0.7)                       # y cada cuerpo se oscurece hacia la fila de adelante
        self.assertEqual(sedes_lab3d.publico("molinon-1982"), sedes_lab3d.publico("molinon-1982"))     # el mismo en cada escena

    def test_la_tribuna_sin_sede_lleva_el_mismo_publico(self):
        """La tribuna de cuando no hay sede pintaba su propia cuadrícula: ahora sienta y pinta a su gente con el mismo
        módulo, de día y de noche, y la mide con las mismas reglas."""
        from sports import publico_lab3d
        for noche in (False, True):
            gente = publico_lab3d.sin_sede(noche)
            self.assertGreater(len(gente), 600)
            self.assertEqual(publico_lab3d.revisar(gente), [], noche)
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        fondo = fuente.split("\ndef fondo_lab(")[1].split("\ndef ")[0]
        self.assertIn("U.sin_sede(noche, festejo, primera, filas * alto_fila)", fondo)
        self.assertIn("U.pintar(d, p)", fondo)
        self.assertNotIn("rnd.choice(ropa)", fondo)                 # ya no pinta su propio muñeco

    def test_en_el_festejo_el_publico_festeja(self):
        """100: en el festejo el público seguía sentado igual que en las demás escenas. Con `festejar` casi todos alzan los
        brazos o se ponen de pie; es la misma gente, en su mismo asiento y con su misma ropa. Fuera del festejo no se
        alborota: distraería de quien habla."""
        from sports import publico_lab3d, sedes_lab3d
        quieto, fiesta = sedes_lab3d.publico("roland-garros"), sedes_lab3d.publico("roland-garros", festejo=True)
        self.assertEqual(publico_lab3d.revisar(fiesta, True), [])
        self.assertIn("PUBLICO_SIN_FESTEJO", [r for r, _m in publico_lab3d.revisar(quieto, True)])
        self.assertIn("PUBLICO_ALBOROTADO", [r for r, _m in publico_lab3d.revisar(fiesta, False)])
        self.assertEqual([(p.x, p.ropa, p.peinado) for p in quieto], [(p.x, p.ropa, p.peinado) for p in fiesta])
        self.assertGreaterEqual(publico_lab3d.medir(fiesta)["festejan"], 0.6)
        self.assertEqual(publico_lab3d.revisar(publico_lab3d.sin_sede(True, festejo=True), True), [])
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        preparar = fuente.split("\ndef preparar(")[1].split("\ndef ")[0]
        self.assertIn('FESTEJO[0] = plan.get("accion") in ("festejar", "maroma")', preparar)
        self.assertIn('sedes_lab3d.telon(plan["sede"], plan.get("noche"), FESTEJO[0])', preparar)
        control = fuente.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn("for regla, medida in U.revisar(U.ULTIMO, FESTEJO[0]):", control)     # el control mide lo que se pintó

    def test_las_filas_del_publico_no_son_lineas_detras_de_una_cabeza(self):
        """La sombra entre fila y fila da fondo a la grada, pero no puede volverse una raya detrás de quien habla. Se mide
        como lo mide la cámara: sobre el dibujo suavizado (`suave`), con sus mismas funciones (`_bordes` y `_es_linea`), se
        pone una cabeza de tres tamaños por toda una grada llena de gente. El público anterior daba línea hasta en 5 de cada
        100 lugares (por eso el control marcaba al público detrás de quien cobra el penal); el de ahora, apagado, casi nunca."""
        from PIL import ImageFilter
        from sports import publico_lab3d, sedes_lab3d
        fuente = ast.parse((ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8"))
        ns = {}
        for n in fuente.body:
            if isinstance(n, ast.FunctionDef) and n.name in ("_bordes", "_es_linea"):
                exec(compile(ast.Module([n], []), "escena_lab3d", "exec"), ns)       # no tocan Blender
        salto, sigue, lados_en, cuantas = _constantes("escena_lab3d.py", "SALTO_FONDO", "SIGUE", "A_LOS_LADOS", "MUESTRAS_CABEZA")
        paso = max(1, cuantas // 12)

        def lineas(gris, y0, y1, cabeza, talla):
            alto, ancho = gris.shape

            def columna(x, a, b, ks):
                return [float(gris[int(min(alto - 1, max(0, a + (b - a) * k / (cuantas - 1)))), int(min(ancho - 1, max(0, x)))]) for k in ks]
            malas = lugares = 0
            for arriba in range(int(y0), int(y1 - cabeza), max(3, cabeza // 4)):
                for x in range(60, ancho - 60, 23):
                    lugares += 1
                    a, b = arriba + cabeza, arriba                                   # del cuello a la coronilla
                    bordes = ns["_bordes"](columna(x, a, b, range(cuantas)), paso, salto)
                    lados = {}
                    for veces in (-2, -1, 1, 2) if bordes else ():
                        lado = lados_en[abs(veces) - 1] * (1 if veces > 0 else -1) * talla
                        mas = int(abs(lado) / cabeza * (cuantas - 1)) + 1
                        lados[veces] = [(i - mas, d) for i, d in ns["_bordes"](columna(x + lado, a, b, range(-mas, cuantas + mas)), paso, sigue * salto)]
                    malas += any(ns["_es_linea"]((k, d), lados, paso / 2 + 1) for k, d in bordes)
            return malas, lugares
        total = [0, 0]
        for noche in (False, True):
            for tam in (13.0, 17.0, 21.0):
                t = sedes_lab3d.Telon(noche)
                t.banda(0.30, 0.56, 0.0, (168, 30, 40), 0.8, 0.8)
                t.gente(0.31, 0.55, 0.0, [(200, 32, 47), (245, 245, 240), (44, 79, 158), (242, 194, 48)], 5, tam)
                gris, _u0, _u1 = sedes_lab3d.suave(t.im.filter(ImageFilter.GaussianBlur(2.5)), True)
                for cabeza, talla in ((22, 40), (35, 62), (50, 90)):
                    malas, lugares = lineas(gris, t.y(0.335) / 4, t.y(0.525) / 4, cabeza, talla)
                    self.assertGreater(lugares, 100)
                    self.assertLessEqual(malas / lugares, 0.01, (noche, tam, cabeza))
                    total[0], total[1] = total[0] + malas, total[1] + lugares
        self.assertLessEqual(total[0] / total[1], 0.002)
        self.assertGreater(len(publico_lab3d.ULTIMO), 0)             # y lo pintado queda a la vista del control

    def test_el_cielo_de_dia_tiene_fondo(self):
        """167: el cielo era un degradado parejo con una sola franja de nubes del mismo tamaño. Ahora se aclara sobre todo
        cerca del horizonte (la bruma del aire) y las nubes van por capas: grandes las de arriba, chicas y tenues las del
        horizonte. La fila de arriba queda limpia: de ahí toma su color el cielo que sigue encima del telón."""
        from PIL import ImageStat
        from sports import sedes_lab3d
        im, nubes = sedes_lab3d.cielo(False)
        self.assertEqual(im.size, (4400, 2244))
        piso = sedes_lab3d.PISO

        def luz(y):                                   # la mediana de la fila: una nube no cuenta
            return ImageStat.Stat(im.crop((0, int(y), im.size[0], int(y) + 1)).convert("L")).median[0]
        arriba, medio, abajo = luz(0), luz(piso * 0.5), luz(piso - 1)
        self.assertGreater(abajo - medio, 1.8 * (medio - arriba))            # la bruma se junta en el horizonte
        self.assertGreaterEqual(abajo - arriba, 80)
        self.assertEqual(ImageStat.Stat(im.crop((0, 0, im.size[0], 8))).stddev, [0.0, 0.0, 0.0])
        self.assertGreaterEqual(len(nubes), 18)
        altas = [n for n in nubes if n[1] < piso * 0.4]
        bajas = [n for n in nubes if n[1] > piso * 0.6]
        self.assertGreaterEqual(len(altas), 3)
        self.assertGreaterEqual(len(bajas), 8)
        self.assertLess(sum(n[2] for n in bajas) / len(bajas), 0.55 * sum(n[2] for n in altas) / len(altas))     # más chicas
        self.assertLess(max(n[3] for n in bajas), min(n[3] for n in altas))                                      # y más tenues
        self.assertLessEqual(max(n[3] for n in nubes), 150)          # ninguna más marcada que las de antes: no son líneas
        self.assertEqual(sedes_lab3d.cielo(True)[1], [])             # de noche, sin nubes
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("im, _nubes = sedes_lab3d.cielo(noche)", fuente.split("\ndef fondo_lab(")[1].split("\ndef ")[0])
        self.assertIn("self.im, self.nubes = cielo(noche)", (ROOT / "sports" / "sedes_lab3d.py").read_text(encoding="utf-8"))


    def test_la_arcilla_y_el_pasto_llevan_grano_y_sus_rayas_se_gastan(self):
        """162 a 164 de la lista del 28 dic: «la tierra batida parece una superficie lisa pintada», «el césped posee poca
        textura y variación cromática» y «las líneas deportivas tienen una limpieza y uniformidad excesivas». El material
        del piso lleva grano, manchas y relieve, y sus rayas blancas se gastan; la duela, el cemento, el hielo y la alberca
        se quedan como están. Que el material de cada escena lo lleve de verdad lo mide `PISO_LISO` con Blender."""
        from PIL import Image, ImageDraw
        from sports import graficos, suelo_lab3d
        (colores,) = _constantes("tenis_lab3d.py", "COLORES")
        with tempfile.TemporaryDirectory() as tmp:
            def clase(nombre, im):
                im.save(Path(tmp) / f"{nombre}.png")
                return suelo_lab3d.clase(Path(tmp) / f"{nombre}.png")
            for dep, espera in (("futbol", "pasto"), ("americano", "pasto"), ("beisbol", "pasto"), ("golf", "pasto"),
                                ("atletismo", "arcilla"),                   # el tartán de la pista también es de grano
                                ("tenis", None), ("basquet", None), ("voleibol", None), ("hockey", None), ("ciclismo", None)):
                self.assertEqual(clase(dep, graficos._campo(dep, 610, 960, piso=True)), espera, dep)
            for superficie, espera in (("arcilla", "arcilla"), ("pasto", "pasto"), ("dura", None)):
                im = Image.new("RGB", (400, 400), colores[superficie][0])
                d = ImageDraw.Draw(im)
                for x in (60, 200, 340):
                    d.line((x, 0, x, 400), fill=(240, 240, 236), width=6)
                self.assertEqual(clase(superficie, im), espera, superficie)
            blanca = Image.new("RGB", (400, 400), (240, 240, 236))                  # casi toda de rayas: cuenta el suelo que queda
            ImageDraw.Draw(blanca).rectangle((0, 0, 400, 60), fill=colores["arcilla"][0])
            self.assertEqual(clase("rayas", blanca), "arcilla")
            self.assertIsNone(suelo_lab3d.clase(Path(tmp) / "no-hay.png"))          # sin dibujo, el piso se queda como está
        (metro,) = _constantes("futbol_lab3d.py", "METRO")
        self.assertEqual(set(suelo_lab3d.GRANO), {"arcilla", "pasto", "asfalto"})
        for que, g in suelo_lab3d.GRANO.items():
            self.assertGreaterEqual(g["fino"][0], 1 / (0.05 * metro), que)          # el grano mide menos de 5 cm
            self.assertLessEqual(g["manchas"][0], 1 / (0.5 * metro), que)           # y una mancha, más de medio metro
            self.assertTrue(0.08 <= g["fino"][1] + g["manchas"][1] <= 0.25, que)    # se nota sin volverse ruido
            self.assertTrue(0.2 <= g["relieve"] <= 0.6, que)
            self.assertTrue(0.3 <= g["gasta"] <= 0.55, que)                         # la raya se gasta, no se borra
        self.assertGreater(suelo_lab3d.GRANO["pasto"]["matiz"], 0)                  # el pasto, además, cambia de matiz
        self.assertLess(suelo_lab3d.CERCA, suelo_lab3d.LEJOS)                       # el grano fino, solo de cerca: de lejos titila
        piso = (ROOT / "sports" / "suelo_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('"CameraData").outputs["View Distance"]', piso)
        self.assertIn('blend_type="DARKEN"', piso)                                  # bajo la raya gastada, el suelo que tiene junto
        self.assertNotIn("getdata", piso)                                           # Pillow la retira en 2027
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        luz = fuente.split("\ndef iluminar(")[1].split("\ndef ")[0]
        self.assertIn('_rebote_gris(m.node_tree, Z.vestir(m.node_tree, que,', luz)
        self.assertIn('elif m.name.startswith("lab_cal"):', luz)
        self.assertIn("Z.cal(m)", luz)
        self.assertIn('anota("PISO_LISO", m.name)', fuente.split("\ndef revisar_escena(")[1].split("\ndef ")[0])

    def test_la_sombra_de_contacto_se_pega_a_lo_que_toca(self):
        """157, 158 y 149 de la lista del 28 dic: «las sombras de contacto de los zapatos son insuficientes», «las de los
        objetos pequeños pierden definición» y «falta profundidad en las sombras de contacto entre los dedos y el balón».
        Las luces del estudio dan una sombra ancha y suave que no llega hasta la suela: lo que sostiene algo (el piso, un
        pedestal, una mesa) y lo que se lleva en la mano se oscurecen junto a lo que los toca, según cuánto cielo les tapa
        de cerca. Que el material de cada escena lo lleve de verdad lo mide `SIN_SOMBRA_DE_CONTACTO` con Blender."""
        from sports import suelo_lab3d as Z
        (metro,) = _constantes("futbol_lab3d.py", "METRO")
        self.assertEqual(set(Z.CONTACTO), {"piso", "en_mano"})
        for que, c in Z.CONTACTO.items():
            self.assertEqual(Z.tono_de_contacto(1.0, que), 1.0, que)                # sin nada cerca, el color no cambia
            self.assertAlmostEqual(Z.tono_de_contacto(0.0, que), 1.0 - c["fuerza"], msg=que)   # todo tapado: lo más oscuro
            tonos = [Z.tono_de_contacto(k / 20, que) for k in range(21)]
            self.assertEqual(tonos, sorted(tonos), que)                             # entre más tapado, más oscuro
            self.assertGreater(Z.tono_de_contacto(0.0, que), 0.0, que)              # nunca negro del todo: no es un hoyo
            self.assertGreaterEqual(c["muestras"], 4, que)                          # con menos, la sombra sale en granos
            self.assertEqual(Z.tono_de_contacto(-0.3, que), Z.tono_de_contacto(0.0, que), que)
            self.assertEqual(Z.tono_de_contacto(1.7, que), 1.0, que)
        piso, mano = Z.CONTACTO["piso"], Z.CONTACTO["en_mano"]
        self.assertTrue(0.10 * metro <= piso["alcance"] <= 0.25 * metro)            # de un palmo: lo que tapa un zapato
        self.assertTrue(0.02 * metro <= mano["alcance"] <= 0.05 * metro)            # de un dedo: entre los dedos y el balón
        # junto a la suela (un zapato tapa cosa de un tercio del cielo) el piso pierde más de la mitad de su color: eso
        # es lo que faltaba; a un palmo (se tapa una vigésima parte) casi nada: la sombra no ensucia el piso
        self.assertLessEqual(Z.tono_de_contacto(0.65), 0.45)
        self.assertGreaterEqual(Z.tono_de_contacto(0.95), 0.8)
        self.assertLessEqual(Z.tono_de_contacto(0.6, "en_mano"), 0.6)
        lo, hi = piso["arriba"]
        self.assertTrue(0.5 <= lo < hi <= 0.95)                                     # solo las caras que ven hacia arriba:
        self.assertIsNone(mano["arriba"])                                           # una pared se ennegrecería junto al piso
        fuente = (ROOT / "sports" / "suelo_lab3d.py").read_text(encoding="utf-8")
        pone = fuente.split("\ndef contacto(")[1].split("\ndef ")[0]
        for pieza in ('"ShaderNodeAmbientOcclusion"', '"contacto_ao"', 'c["alcance"]', 'c["muestras"]', 'operation="POWER"',
                      'c["gama"]', '1.0 - c["fuerza"]', 'blend_type="MULTIPLY"', '"contacto"', '"Normal"',
                      'if nt.nodes.get("contacto_ao")'):
            self.assertIn(pieza, pone, pieza)
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        # se pone al final, cuando ya está todo en la escena (el grano del piso, la lluvia, la red, el fieltro de la pelota):
        # `camaras` es lo último que hace el laboratorio antes de filmar o de revisar
        ultimo = escena.split("\ndef camaras(")[1].split("\ndef ")[0]
        self.assertTrue(ultimo.rstrip().endswith("\n    _sombras_de_contacto(frames)"), ultimo[-200:])
        sombras = escena.split("\ndef _sombras_de_contacto(")[1].split("\ndef ")[0]
        for pieza in ("_reciben_contacto()", "Z.contacto(m, que)"):
            self.assertIn(pieza, sombras, pieza)
        reciben = escena.split("\ndef _reciben_contacto(")[1].split("\ndef ")[0]
        for pieza in ("Z.sostiene(", "Z.PELOTAS", '"en_mano"', '"piso"', "Z.APOYOS"):
            self.assertIn(pieza, reciben, pieza)
        self.assertEqual(set(Z.PELOTAS), {"balon", "pelota"})                       # lo que se carga y se toca con los dedos
        control = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn('anota("SIN_SOMBRA_DE_CONTACTO"', control)
        self.assertIn("_reciben_contacto()", control)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for pieza in ("SIN_SOMBRA_DE_CONTACTO", "suelo_lab3d.contacto", "tono_de_contacto"):
            self.assertIn(pieza, guia, pieza)

    def test_la_sombra_de_contacto_solo_se_mide_para_lo_que_ve_la_camara(self):
        """Medida en todos los rayos, la sombra de contacto alargaba el render de 25 a 49 % al tamaño de los videos (30 dic,
        dos escenas a 1080 × 1920; a 60 % de ese tamaño había medido de 9 a 12 % y lo di por bueno): el piso también se
        sombrea cada vez que un rayo rebota en él, y ahí la sombra no se ve. El material lleva dos sombreados mezclados por
        «Is Camera Ray»: el que ve la cámara, con la sombra, y el de los rebotes, liso, con todo lo demás igual (el dibujo,
        el grano, el relieve, el brillo). Cycles se salta la rama que pesa cero junto con lo que solo ella usa
        (`SVMCompiler::generate_multi_closure`, leído en el código de Blender 4.2 y 5.2), así que la oclusión solo se mide
        en lo que se ve. Y con 4 rayos por muestra: se ve igual que con 8 y no titila más. Que el material de cada escena
        quede así lo mide `SIN_SOMBRA_DE_CONTACTO` con Blender (`lleva_contacto`)."""
        from sports import suelo_lab3d as Z
        for que, c in Z.CONTACTO.items():
            self.assertEqual(c["muestras"], 4, que)
        fuente = (ROOT / "sports" / "suelo_lab3d.py").read_text(encoding="utf-8")
        pone = fuente.split("\ndef contacto(")[1].split("\ndef ")[0]
        self.assertIn("_solo_a_la_camara(nt, bsdf, mezcla)", pone)
        solo = fuente.split("\ndef _solo_a_la_camara(")[1].split("\ndef ")[0]
        for pieza in ('"BsdfPrincipled", "contacto_liso"', '"MixShader", "contacto_camara"', '"Is Camera Ray"',
                      "zip(bsdf.inputs, liso.inputs)",            # el liso es el mismo sombreado, entrada por entrada,
                      'liso.inputs["Base Color"]', "mezcla.inputs[6]",          # menos el color: el de antes de la sombra
                      "camara.inputs[1]", "camara.inputs[2]",     # pesa cero el liso para la cámara y la sombra para lo demás
                      "bsdf.outputs[0].links"):                   # y lo que salía del sombreado ahora sale de la mezcla
            self.assertIn(pieza, solo, pieza)
        self.assertLess(solo.index("liso.outputs[0], camara.inputs[1]"), solo.index("bsdf.outputs[0], camara.inputs[2]"))
        lleva = fuente.split("\ndef lleva_contacto(")[1].split("\ndef ")[0]
        for pieza in ('"contacto_camara"', '"contacto_liso"', '"Is Camera Ray"'):
            self.assertIn(pieza, lleva, pieza)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("Is Camera Ray", guia)

    def test_que_es_piso_para_la_sombra_de_contacto(self):
        """Lo grande y tendido sostiene (la cancha, la pista, el piso de un cuarto, la nieve sobre el hielo); un telón, una
        pared o unas gradas no, aunque midan lo mismo: llevan el público pintado y ocupan media imagen, y medirles la
        sombra a cada punto costaría tiempo de render sin que se vea nada. El agua tampoco: no sostiene."""
        from sports import suelo_lab3d as Z
        self.assertTrue(Z.sostiene("cancha", "Plane", 47.2, 47.2, 0.0))
        self.assertTrue(Z.sostiene("pista", "pista", 239.6, 60.0, 0.0))
        self.assertTrue(Z.sostiene("lab_piso", "piso_cuarto", 22.0, 22.0, 0.0))
        self.assertTrue(Z.sostiene("lab_nieve", "nieve_hielo", 26.0, 11.0, 0.0))
        self.assertTrue(Z.sostiene("cancha", "Plane", 47.2, 47.2, 1.5))             # un montículo sigue siendo piso
        self.assertFalse(Z.sostiene("tribuna", "Plane", 176.0, 0.0, 35.2))          # el telón, de pie
        self.assertFalse(Z.sostiene("tribuna", "Plane", 176.0, 40.0, 0.0))          # y aunque estuviera tendido
        self.assertFalse(Z.sostiene("gradas_lado", "tribuna_lado", 92.0, 70.0, 41.0))
        self.assertFalse(Z.sostiene("gradas_cielo", "cielo_lab", 900.0, 0.0, 160.0))
        self.assertFalse(Z.sostiene("lab_muro_tenis", "muro_fondo", 74.6, 0.3, 4.4))
        self.assertFalse(Z.sostiene("agua.001", "agua", 122.6, 60.0, 0.0))
        self.assertFalse(Z.sostiene("lab_cal", "linea", 12.0, 0.25, 0.008))         # una raya no es piso (va con lo plano)
        self.assertFalse(Z.sostiene("lab_pedestal", "pedestal", 1.5, 1.5, 0.8))     # ni un pedestal: va con los apoyos
        self.assertTrue(all(isinstance(n, str) and n for n in Z.APOYOS) and "lab_pedestal" in Z.APOYOS and "lab_mesa" in Z.APOYOS)

    def test_lo_pintado_sobre_el_piso_no_le_hace_sombra_de_contacto(self):
        """La sombra de contacto la da cualquier cosa que le tape el cielo de cerca al piso, y la cuenta como maciza. Una raya
        de cal, que es una tira de 4 mm de alto puesta encima del pasto, se dibujaría una orilla oscura a los lados; y una
        capa translúcida tendida a ras (el agua de un charco, la nieve raspada, la sombra pintada de una red) ennegrecería
        todo el piso que tiene debajo. Lo plano tendido sobre el piso y lo translúcido no le dan sombra: se apagan para
        los rayos de sombra, que es lo único que mira el nodo (intern/cycles/kernel/svm/ao.h: `scene_intersect_shadow`)."""
        from sports import suelo_lab3d as Z
        alcance = Z.CONTACTO["piso"]["alcance"]
        # (alto de la pieza, su lado más corto, de su base al piso, si deja ver lo de atrás, si los rayos de sombra la ven)
        self.assertEqual(Z.oscurece_de_mas(0.008, 0.25, 0.002, False, True), "plana")      # la raya de cal
        self.assertEqual(Z.oscurece_de_mas(0.008, 0.25, -0.004, False, True), "plana")     # y si va medio metida en el pasto
        self.assertEqual(Z.oscurece_de_mas(0.01, 0.04, 0.0, False, True), "plana")         # un guion de la línea del putt
        self.assertEqual(Z.oscurece_de_mas(0.0, 29.4, 0.01, True, True), "translucida")    # la sombra pintada de la red
        self.assertEqual(Z.oscurece_de_mas(0.25, 0.4, 0.1, True, True), "translucida")     # un vidrio parado cerca del piso
        self.assertEqual(Z.oscurece_de_mas(0.0, 5.0, 0.0, True, True), "translucida")      # un charco a ras
        self.assertIsNone(Z.oscurece_de_mas(0.008, 0.25, 0.002, False, False))             # ya apagada: no da sombra
        self.assertIsNone(Z.oscurece_de_mas(0.0, 29.4, 0.01, True, False))
        self.assertIsNone(Z.oscurece_de_mas(0.9, 0.9, 0.0, False, True))                   # un balón sí le da sombra al piso
        self.assertIsNone(Z.oscurece_de_mas(0.2, 1.2, -0.03, False, True))                 # y un montón de nieve
        # una gota que cae mide lo mismo de alto que de ancho: no es algo pintado, es una cosa chica y da su sombra
        self.assertIsNone(Z.oscurece_de_mas(0.025, 0.025, 0.0, False, True))
        # y la que ya cayó se queda a ras del piso encogida a nada (así la esconde el riego): no mide nada, no es una pieza
        self.assertIsNone(Z.oscurece_de_mas(0.0, 0.0, 0.03, False, True))
        # otro piso a la misma altura (la cancha, oculta bajo el piso del taller) no tiene orilla que dibujar; y un piso no
        # se apaga: dejaría pasar la luz del cielo que llega de abajo
        self.assertIsNone(Z.oscurece_de_mas(0.0, 22.0, 0.0, False, True))
        self.assertIsNone(Z.oscurece_de_mas(0.008, 0.25, alcance + 0.5, False, True))      # una lona en alto queda fuera de alcance
        self.assertIsNone(Z.oscurece_de_mas(0.0, 5.0, alcance + 0.5, True, True))
        self.assertIsNone(Z.oscurece_de_mas(0.008, 0.25, None, False, True))               # sin piso debajo no hay a quién oscurecer
        self.assertTrue(0.2 <= Z.ACHATADA <= 0.7)                                          # lo pintado es mucho más ancho que alto
        self.assertTrue(0.01 <= Z.PLANA <= 0.06)                                    # de 4 mm a 2.5 cm de verdad: lo que es «pintado»
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        sombras = escena.split("\ndef _sombras_de_contacto(")[1].split("\ndef ")[0]
        for pieza in ("_oscurecen_de_mas(", "o.visible_shadow = False"):
            self.assertIn(pieza, sombras, pieza)
        mide = escena.split("\ndef _oscurecen_de_mas(")[1].split("\ndef ")[0]
        for pieza in ("Z.oscurece_de_mas(", "o.visible_shadow", "pies_lab3d.piso_bajo(", "_translucido("):
            self.assertIn(pieza, mide, pieza)
        control = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn('anota("PIEZA_QUE_OSCURECE_EL_PISO"', control)
        self.assertIn("_oscurecen_de_mas(", control)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for pieza in ("PIEZA_QUE_OSCURECE_EL_PISO", "oscurece_de_mas"):
            self.assertIn(pieza, guia, pieza)

    def test_la_red_de_la_porteria_cuelga_y_la_porteria_pisa_el_pasto(self):
        """141, 228, L57 y 135 de la lista del 28 dic: las mallas eran una cuadrícula tiesa, la orilla de abajo de la red se
        perdía contra la barda y a la portería no se le veía sombra. La red cuelga de sus orillas con el cuadro
        reglamentario, lleva su marco al piso y la portería tiene su sombra tendida en el pasto. Con Blender lo miden
        `RED_DE_CUADRICULA`, `RED_SIN_BASE` y `PORTERIA_SIN_SOMBRA`."""
        metro, minimo, cuadro, cuelga, sombra_red, sombra_poste = _cuentas(
            "futbol_lab3d.py", "METRO", "CUELGA_MINIMO", "CUADRO_RED", "CUELGA", "SOMBRA_RED", "SOMBRA_POSTE")
        self.assertTrue(0.10 <= cuadro / metro <= 0.12)                             # el cuadro reglamentario: de 10 a 12 cm
        self.assertGreaterEqual(cuelga["red_techo"] * metro, 2 * minimo)            # el techo cuelga más de lo que pide la regla
        self.assertLessEqual(cuelga["red_fondo"], 0.05)                             # el balón del gol se detiene en ese plano
        self.assertTrue(0 < cuelga["red_fondo"] < cuelga["red_lado"] < cuelga["red_techo"])
        self.assertTrue(0.1 <= sombra_red < sombra_poste <= 0.45)                   # la red da menos sombra que un poste
        fuente = (ROOT / "sports" / "futbol_lab3d.py").read_text(encoding="utf-8")
        porteria = fuente.split("\ndef porteria(")[1].split("\ndef ")[0]
        self.assertEqual(porteria.count('S.tubo("base_red"'), 2)                    # por los dos lados y por detrás
        self.assertLess(porteria.index("_sombra_porteria(centro_x, y, con_red, r)"), porteria.index("if not con_red:"))   # también sin red
        self.assertIn('CUELGA[nombre.rstrip("01")] * METRO', porteria)
        sombra = fuente.split("\ndef _sombra(")[1].split("\ndef ")[0]
        self.assertIn("o.visible_shadow = False", sombra)                           # la hoja de la sombra no da sombra
        self.assertIn('o["sin_choque"] = 1', sombra)
        al_piso = fuente.split("\ndef _sombra_porteria(")[1].split("\ndef ")[0]
        self.assertIn('_sombra("sombra_porteria"', al_piso)
        self.assertIn("lab.DE_DIA[0]", al_piso)                                     # de día se tiende hacia donde va el sol
        control = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        revisa = control.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        for regla in ("RED_DE_CUADRICULA", "RED_SIN_BASE", "PORTERIA_SIN_SOMBRA"):
            self.assertIn(f'anota("{regla}"', revisa)
        self.assertIn('o.name.startswith("sombra")', control.split("\ndef _se_ve_a_traves(")[1].split("\ndef ")[0])   # no tapa a nadie

    def test_las_manos_no_son_de_maniqui(self):
        """Lista de SM del 28 dic (7, 8, 9, 145 y 146): manos tiesas, dedos juntos, paralelos y a la misma distancia, puños
        de bloque y pulgar sin oponerse. Las formas de producción (un solo ángulo por dedo y sin abrir) no pasan las reglas;
        cada gesto que usa el laboratorio tiene aquí su forma, y esa sí."""
        from sports import manos_lab3d as M
        produccion = _de_clase("actor3d.py", "Actor", "MANOS")
        self.assertEqual(set(produccion), {"senala", "puno", "relajada", "agarra", "manubrio"})
        for gesto, tabla in produccion.items():
            vieja = {regla for regla, _ in M.revisar(M.de_actor(tabla))}
            self.assertLessEqual({"DEDOS_PARALELOS", "DEDOS_A_LA_MISMA_DISTANCIA", "MANO_TIESA", "PULGAR_SIN_OPOSICION"}, vieja, gesto)
            self.assertEqual(M.revisar(M.FORMAS[gesto]), [], gesto)
        self.assertIn("PUNO_DE_BLOQUE", {regla for regla, _ in M.revisar(M.de_actor(produccion["puno"]))})
        self.assertEqual(M.revisar(M.FORMAS["balon"]), [])                # la mano abierta sobre el balón (133)
        self.assertEqual(M.revisar_gesto("puno"), [])
        self.assertEqual([regla for regla, _ in M.revisar_gesto("saludo_que_no_existe")], ["MANO_SIN_FORMA"])
        for gesto, forma in M.FORMAS.items():
            for dedo in M.DEDOS:
                nudillo, media, punta, abre = forma[dedo]
                self.assertTrue(-10 <= nudillo <= 95 and 0 <= media <= 110 and 0 <= punta <= 80 and abs(abre) <= 25, (gesto, dedo))
                self.assertGreaterEqual(media, punta, (gesto, dedo))      # la punta nunca se dobla más que la falange media
            opone, abre, cierra2, cierra3 = forma["Thumb"]
            self.assertTrue(0 <= opone <= 60 and abs(abre) <= 45 and 0 <= cierra2 <= 60 and 0 <= cierra3 <= 80, gesto)
        # el índice que señala va derecho y los otros tres cerrados; en el puño el meñique cierra más que el índice
        senala, puno = M.FORMAS["senala"], M.FORMAS["puno"]
        self.assertLess(sum(senala["Index"][:3]), 15)
        self.assertGreater(min(sum(senala[d][:3]) for d in ("Middle", "Ring", "Pinky")), 200)
        self.assertGreater(sum(puno["Pinky"][:3]), sum(puno["Index"][:3]) + 8)
        # y se usan: los gestos y los agarres del laboratorio ya no piden las formas de producción
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d", actua)
        self.assertNotIn("act.dedos(lado, gesto)", actua)
        self.assertNotIn("act.MANOS[", actua)
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        viste = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("dedos_actor", viste)                               # la forma que puso producción al doblar se vuelve a poner con la de aquí
        self.assertIn("MANO_SIN_FORMA", escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0])

    def test_quien_piensa_no_tuerce_las_manos_ni_suelta_la_pose_de_golpe(self):
        """La escena de la pregunta con que abre cada Short, medida con quien la actúa (29 dic). Mientras piensa, las manos
        iban con un giro fijo que el antebrazo no alcanza: el izquierdo, con la palma hacia arriba debajo del otro codo,
        giraba 105 grados de los 85 que puede, y la muñeca derecha se iba 23 grados hacia el pulgar, de 20. Y al
        ocurrírsele la idea los brazos pasaban en un cuadro de la pose pensativa a la siguiente: las muñecas saltaban de 3
        a 5 cm y giraban hasta 116 grados. La mano que toca algo pide lo que su brazo puede (`manos_lab3d.tocar`), la pose
        se suelta poco a poco (`manos_lab3d.soltando`) y, ya vestido, lo que cada mano se aparta de la del muñeco no
        cambia de golpe (MANO_A_BRINCOS). La mano que baja a colgar va a donde cuelga cualquier brazo (`_colgando`) y,
        como él, cuelga del hombro de quien lo actúa: iba a un punto fijo con el codo doblado 40 grados y salido."""
        from sports import manos_lab3d as M

        def muneca_de(punto, dedos, palma, toca):
            d = M._uni(dedos)
            p = M._de_lado(palma, d)
            c = M._cruz(d, p)
            return tuple(punto[i] - d[i] * toca[0] - p[i] * toca[1] - c[i] * toca[2] for i in range(3))

        def como_queda(quien, hombro, polo, muneca, dedos, palma, lado):
            codo, llega, _ = M.codo_de(hombro, muneca, quien["brazo"], quien["antebrazo"], polo, 0.998)
            alto, bajo = M._mas(codo, hombro, -1.0), M._mas(llega, codo, -1.0)
            return M.doblez(bajo, dedos, palma, lado), M.giro(alto, bajo, dedos, palma, lado), codo
        cuerpos = _cuerpos()
        pide_r, polo_r = ((0.38, -0.12, 0.92), (-0.25, 1.0, 0.1)), (-0.5, -0.45, -0.75)
        pide_l, polo_l = ((-1.0, -0.1, 0.12), (0.0, 0.3, 0.95)), (0.75, -0.2, -0.65)
        de_mas = {}
        for actor in ("rain", "snow"):
            quien = cuerpos[actor]
            izquierdo = quien["hombro"]
            derecho = (-izquierdo[0], izquierdo[1], izquierdo[2])
            barba = (quien["barbilla"][0], quien["barbilla"][1] - 0.004, quien["barbilla"][2] - 0.028)
            toca_r, toca_l = (quien["nudillo"], 0.0, 0.0), (M.PALMA * quien["nudillo"], quien["palma"], 0.0)
            # como se pedía: el puño derecho debajo de la barbilla y la izquierda, palma arriba, debajo de ese codo
            (flexion, desvio), gira, codo = como_queda(quien, derecho, polo_r, muneca_de(barba, *pide_r, toca_r), *pide_r, "r")
            bajo_el_codo = (codo[0] + 0.012, codo[1] - 0.006, codo[2] - 0.04)
            _, gira_l, _ = como_queda(quien, izquierdo, polo_l, muneca_de(bajo_el_codo, *pide_l, toca_l), *pide_l, "l")
            de_mas[actor] = (M.sobra(flexion, desvio, M.MUNECA), M.sobra_giro(gira_l))
            # como queda: cada mano toca lo mismo, con lo que su brazo puede
            cabe = M.tocar(derecho, quien["brazo"], quien["antebrazo"], polo_r, barba, *pide_r, toca_r, "r")
            for a, b in zip(cabe["muneca"], muneca_de(barba, cabe["dedos"], cabe["palma"], toca_r)):
                self.assertAlmostEqual(a, b, places=9)            # los nudillos siguen debajo de la barbilla
            (flexion, desvio), gira, codo = como_queda(quien, derecho, polo_r, cabe["muneca"], cabe["dedos"], cabe["palma"], "r")
            self.assertEqual(M.sobra(flexion, desvio, M.MUNECA), 0.0, actor)
            self.assertEqual(M.sobra_giro(gira), 0.0, actor)
            self.assertAlmostEqual(flexion, cabe["flexion"], delta=0.5)      # y lo que dice que mide es lo que mide ese brazo
            self.assertAlmostEqual(desvio, cabe["desvio"], delta=0.5)
            self.assertLess(cabe["movio"], 40.0, actor)           # sigue siendo el puño debajo de la barbilla, no otra pose
            bajo_el_codo = (codo[0] + 0.012, codo[1] - 0.006, codo[2] - 0.04)
            cabe = M.tocar(izquierdo, quien["brazo"], quien["antebrazo"], polo_l, bajo_el_codo, *pide_l, toca_l, "l")
            for a, b in zip(cabe["muneca"], muneca_de(bajo_el_codo, cabe["dedos"], cabe["palma"], toca_l)):
                self.assertAlmostEqual(a, b, places=9)
            (flexion, desvio), gira, _ = como_queda(quien, izquierdo, polo_l, cabe["muneca"], cabe["dedos"], cabe["palma"], "l")
            self.assertEqual(M.sobra(flexion, desvio, M.MUNECA), 0.0, actor)
            self.assertEqual(M.sobra_giro(gira), 0.0, actor)
            self.assertGreater(cabe["movio"], 5.0, actor)         # la palma ya no queda viendo derecho hacia arriba
            self.assertLess(cabe["movio"], 40.0, actor)
            self.assertGreater(cabe["palma"][2], 0.7, actor)      # pero sigue sosteniendo el codo por abajo
        self.assertGreater(de_mas["snow"][0], 2.0)                # lo que se midió: la muñeca derecha del actor alto
        self.assertGreater(min(v[1] for v in de_mas.values()), 10.0)         # y el antebrazo izquierdo de los dos
        # la mano que ya cabía se queda como se pidió
        quien = cuerpos["snow"]
        muneca = (0.30, -0.25, 0.40)
        codo, llega, _ = M.codo_de(quien["hombro"], muneca, quien["brazo"], quien["antebrazo"], (0.5, 0.4, -0.75), 0.998)
        dedos, palma = M.mano_con(M._mas(codo, quien["hombro"], -1.0), M._mas(llega, codo, -1.0), "l", 20.0, 10.0, -5.0)
        toca = (0.1, 0.02, 0.0)
        punto = tuple(muneca[i] + dedos[i] * toca[0] + palma[i] * toca[1] for i in range(3))
        cabe = M.tocar(quien["hombro"], quien["brazo"], quien["antebrazo"], (0.5, 0.4, -0.75), punto, dedos, palma, toca, "l")
        self.assertLess(cabe["movio"], 0.05)
        for a, b in zip(cabe["muneca"], muneca):
            self.assertAlmostEqual(a, b, places=6)
        # la pose se suelta poco a poco: entera hasta que se le ocurre la idea y nada cuando acaba de soltarla
        self.assertEqual(M.soltando(94, 94, 11), 1.0)
        self.assertEqual(M.soltando(1, 94, 11), 1.0)
        self.assertEqual(M.soltando(105, 94, 11), 0.0)
        self.assertEqual(M.soltando(180, 94, 11), 0.0)
        baja = [M.soltando(f, 94, 11) for f in range(94, 106)]
        self.assertTrue(all(a > b for a, b in zip(baja, baja[1:])))
        self.assertLess(max(a - b for a, b in zip(baja, baja[1:])), 0.16)    # sin escalón: lo más, un sexto por cuadro
        self.assertEqual(M.soltando(95, 94, 0), 0.0)              # sin tiempo para soltarla, se suelta de una vez
        # MANO_A_BRINCOS, ya vestido: soltar la pose de golpe le quiebra el camino a la mano; soltarla poco a poco, no
        quieta = (0.0, 0.0, 1.0)
        de_golpe = [(100, (0.05, 0.0, 0.0), quieta), (101, (0.05, 0.0, 0.0), quieta), (102, (0.0, 0.0, 0.0), quieta), (103, (0.0, 0.0, 0.0), quieta)]
        cambio, cuadro = M.brincos_de(de_golpe)
        self.assertAlmostEqual(cambio, 0.05)                      # los 5 cm que la mano se regresa en un cuadro
        self.assertEqual(cuadro, 101)
        poco_a_poco = [(94 + k, (0.05 * M.soltando(94 + k, 94, 11), 0.0, 0.0), (0.002 * k, 0.0, 1.0)) for k in range(14)]
        self.assertEqual(M.brincos_de(poco_a_poco), (0.0, None))
        self.assertEqual(M.brincos_de([de_golpe[0], de_golpe[1], de_golpe[3]]), (0.0, None))     # cuadros que no van seguidos no se comparan
        self.assertEqual(M.brincos_de([]), (0.0, None))
        actua = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        piensa = actua.split("\ndef pensativo(")[1].split("\ndef ")[0]
        self.assertEqual(piensa.count("_toca(act, "), 2)          # cada mano, con lo que su brazo puede
        self.assertIn("manos_lab3d.tocar(", actua.split("\ndef _toca(")[1].split("\ndef ")[0])
        self.assertIn("manos_lab3d.soltando(", piensa)            # y la pose se va soltando hacia lo que hace después
        self.assertIn(".slerp(", piensa)
        mide = actua.split("\ndef medir_munecas(")[1].split("\ndef ")[0]
        self.assertIn('muneco.j[f"mano_{lado}"]', mide)           # lo que se aparta de la mano del muñeco, en cada cuadro
        despega = actua.split("\ndef despegar(")[1].split("\ndef ")[0]
        self.assertNotIn("manos_lab3d.brincos(", despega)         # los brincos se miden al final, con todo puesto
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        pensar = escena.split("\ndef pensar(")[1].split("\ndef ")[0]
        self.assertIn("SUELTA_LA_POSE", pensar)                   # el muñeco y quien lo actúa sueltan la pose en el mismo tiempo
        self.assertIn("_colgando(s, 1, t", pensar)                # la izquierda baja a colgar como cuelga cualquier brazo
        self.assertIn("p._abre_sin_choque(1, ", pensar)           # sin meterse en su cadera
        self.assertIn('suelto_l=suelto or f > p.pensativo[1]', pensar)        # y quien lo actúa la cuelga de su propio hombro
        self.assertNotIn("0.93 * (quien", pensar)                 # ya no va a un punto fijo con el codo doblado
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("A.medir_munecas(act, vistos, p)", vestir)
        self.assertIn("manos_lab3d.brincos_de(", vestir)
        self.assertIn("MANO_A_BRINCOS", vestir)
        self.assertLess(vestir.index("A.pensativo("), vestir.index("manos_lab3d.brincos_de("))       # se mide con todo ya puesto
        self.assertIn("p.pensativo[1] + 1", vestir)               # mientras piensa de lleno, esas manos van ocupadas
        self.assertIn("p.pensativo[1] + p.pensativo[2]", vestir)  # y la pose se sigue soltando unos cuadros más
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d.tocar", calidad)
        self.assertIn("manos_lab3d.soltando", calidad)

    def test_las_munecas_no_se_doblan_de_mas(self):
        """Lista de SM del 28 dic (4, 59, 93 y 147): muñecas con ángulos excesivos, flexión rara al señalar, la de la raqueta
        desviada y saltos de una posición a otra. La muñeca se mide como el doblez entre el antebrazo y la mano (flexión o
        extensión, y desvío hacia el pulgar o el meñique), en cada cuadro."""
        from sports import manos_lab3d as M
        frente, abajo, izq = (0.0, 1.0, 0.0), (0.0, 0.0, -1.0), (-1.0, 0.0, 0.0)
        # mano derecha al frente con la palma hacia abajo: el pulgar queda a la izquierda
        self.assertEqual(tuple(round(v, 3) for v in M.pulgar(frente, abajo, "r")), izq)
        self.assertEqual(tuple(round(v, 3) for v in M.pulgar(frente, abajo, "l")), (1.0, 0.0, 0.0))
        derecha = lambda ant: tuple(round(v, 1) for v in M.doblez(ant, frente, abajo, "r"))
        self.assertEqual(derecha(frente), (0.0, 0.0))                       # la mano sigue al antebrazo: muñeca recta
        c, s = math.cos(math.radians(40)), math.sin(math.radians(40))
        self.assertEqual(derecha((0.0, c, -s)), (-40.0, 0.0))               # el antebrazo viene de arriba: la mano va hacia el dorso (extensión)
        self.assertEqual(derecha((0.0, c, s)), (40.0, 0.0))                 # viene de abajo: flexión hacia la palma
        self.assertEqual(derecha((-s, c, 0.0)), (0.0, -40.0))               # viene del lado del meñique… la mano se va al meñique (cubital)
        self.assertEqual(derecha((s, c, 0.0)), (0.0, 40.0))                 # y al pulgar (radial)
        self.assertEqual(tuple(round(v, 1) for v in M.doblez((s, c, 0.0), frente, abajo, "l")), (0.0, -40.0))     # la izquierda, al revés
        # lo que una muñeca puede: dentro no sobra nada; fuera, sobran grados
        self.assertEqual(M.sobra(-40.0, -10.0), 0.0)
        self.assertEqual(M.sobra(M.MUNECA["flexion"], 0.0), 0.0)
        self.assertGreater(M.sobra(95.0, 0.0), 35.0)
        self.assertGreater(M.sobra(0.0, 75.0), 50.0)
        self.assertGreater(M.sobra(0.8 * M.MUNECA["flexion"], 0.8 * M.MUNECA["radial"]), 0.0)     # las dos cosas a la vez pasan antes
        for nombre in ("flexion", "extension", "radial", "cubital"):
            self.assertLess(M.COMODA[nombre], M.MUNECA[nombre])
        self.assertTrue(M.MUNECA["flexion"] <= 70 and M.MUNECA["extension"] <= 65 and M.MUNECA["radial"] <= 22 and M.MUNECA["cubital"] <= 35)
        # las reglas, con lo que se midió en el peloteo de tenis antes de corregir (extensión de 163, desvío de 75 y saltos de 95)
        rota = [(41, -95.0, -8.0), (42, -100.0, -9.0), (43, -163.0, -10.0)]
        self.assertEqual({r for r, *_ in M.revisar_munecas(rota)}, {"MUNECA_DOBLADA", "MUNECA_A_SALTOS"})
        self.assertEqual({r for r, *_ in M.revisar_munecas([(20, 5.0, 60.0), (21, 6.0, 75.0)])}, {"MUNECA_DESVIADA"})
        regla, cuadro, grados = M.revisar_munecas([(20, 5.0, 60.0), (21, 6.0, 75.0)])[0]
        self.assertEqual(cuadro, 21)                                        # avisa del peor cuadro
        self.assertGreater(grados, 50.0)
        volea = [(f, -38.0 + 2.0 * math.sin(f), -9.0 + 0.5 * f) for f in range(1, 12)]
        self.assertEqual(M.revisar_munecas(volea), [])                      # una volea: muñeca hacia atrás y firme
        self.assertEqual(M.revisar_munecas([(1, -30.0, 0.0), (9, 30.0, 0.0)]), [])      # cuadros que no van seguidos no son un salto
        self.assertEqual([r for r, *_ in M.revisar_munecas([(1, -30.0, 0.0), (2, 30.0, 0.0)])], ["MUNECA_A_SALTOS"])
        # el antebrazo: el brazo derecho con el codo doblado al frente; pulgar arriba = sin girar; palma abajo = pronación
        alto, ante = (0.0, 0.0, -1.0), (0.0, 1.0, 0.0)
        self.assertAlmostEqual(M.giro(alto, ante, ante, (-1.0, 0.0, 0.0), "r"), 0.0, places=6)
        self.assertAlmostEqual(M.giro(alto, ante, ante, (0.0, 0.0, -1.0), "r"), -90.0, places=6)
        self.assertAlmostEqual(M.giro(alto, ante, ante, (0.0, 0.0, 1.0), "r"), 90.0, places=6)
        self.assertAlmostEqual(M.giro(alto, ante, ante, (1.0, 0.0, 0.0), "l"), 0.0, places=6)
        self.assertAlmostEqual(M.giro(alto, ante, ante, (0.0, 0.0, -1.0), "l"), -90.0, places=6)
        self.assertIsNone(M.giro(alto, (0.0, 0.05, -1.0), (0.0, 0.05, -1.0), (-1.0, 0.0, 0.0), "r"))      # con el codo recto no se sabe
        self.assertEqual([r for r, *_ in M.revisar_munecas([(5, -20.0, 0.0, -150.0)])], ["ANTEBRAZO_TORCIDO"])
        self.assertEqual(M.revisar_munecas([(5, -20.0, 0.0, -70.0), (6, -22.0, 1.0, -40.0)]), [])
        self.assertEqual([r for r, *_ in M.revisar_munecas([(5, -20.0, 0.0, -70.0), (6, -22.0, 1.0, 60.0)])], ["MUNECA_A_SALTOS"])
        self.assertTrue(M.GIRO["pronacion"] <= 90 and M.GIRO["supinacion"] <= 90)
        # la mano que se pide y no se puede: queda la más cercana que sí
        cerca = M.acomodar(alto, ante, *M.mano_con(alto, ante, "r", -40.0, -90.0, 0.0), "r")      # la mano de «alto»: 90 grados hacia el dorso
        self.assertAlmostEqual(M.doblez(ante, cerca["dedos"], cerca["palma"], "r")[0], -M.MUNECA["extension"], places=4)
        self.assertAlmostEqual(cerca["movio"], 90.0 - M.MUNECA["extension"], places=4)
        self.assertAlmostEqual(cerca["giro"], -40.0, places=4)
        torcida = M.acomodar(alto, ante, *M.mano_con(alto, ante, "r", -150.0, -20.0, 0.0), "r")   # el antebrazo no gira tanto
        self.assertAlmostEqual(torcida["giro"], -M.GIRO["pronacion"], places=4)
        self.assertAlmostEqual(torcida["movio"], 150.0 - M.GIRO["pronacion"], places=4)
        igual = M.acomodar(alto, ante, (0.0, 0.94, 0.34), (-1.0, 0.0, 0.0), "r")
        self.assertLess(igual["movio"], 1e-4)                                             # la que ya se podía no se toca
        # la mano suelta se lleva a lo cómodo sin cambiarle el rumbo, y lo que ya estaba bien no se toca
        self.assertEqual(M.limitar(10.0, -5.0), (10.0, -5.0))
        f, d = M.limitar(-120.0, 40.0)
        self.assertEqual(M.sobra(f, d, M.COMODA), 0.0)
        self.assertTrue(f < 0 < d)
        self.assertAlmostEqual(f / d, -3.0, places=6)

    def test_la_raqueta_se_empuna_como_puede_una_muneca(self):
        """La raqueta se acomoda al brazo de quien la lleva, y no al revés (93): va fija en el puño, con el aro del lado del
        pulgar, y la mano llega hasta donde la muñeca y el antebrazo pueden. Si la jugada pide más, ceden las cuerdas y no
        la muñeca. Para cualquier brazo y cualquier jugada, lo que queda cabe en lo que una mano hace."""
        from sports import manos_lab3d as M
        import random
        azar = random.Random(93)
        punto = lambda a, b: sum(x * y for x, y in zip(a, b))
        cruz = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
        angulo = lambda a, b: math.degrees(math.acos(max(-1.0, min(1.0, punto(a, b)))))

        def rumbo():
            while True:
                v = tuple(azar.uniform(-1, 1) for _ in range(3))
                n = math.sqrt(punto(v, v))
                if 0.2 < n <= 1:
                    return tuple(c / n for c in v)

        def brazo_doblado():
            while True:
                alto, brazo = rumbo(), rumbo()
                if math.sqrt(punto(cruz(alto, brazo), cruz(alto, brazo))) > 0.5:
                    return alto, brazo
        cedio = 0
        for _ in range(600):
            alto, brazo, cara, alza, lado = rumbo(), rumbo(), rumbo(), rumbo(), azar.choice("lr")
            e = M.empunar(alto, brazo, cara, alza, lado)
            for k in ("mango", "cara", "dedos", "palma"):
                self.assertAlmostEqual(punto(e[k], e[k]), 1.0, places=6)
            self.assertAlmostEqual(punto(e["mango"], e["cara"]), 0.0, places=6)         # el mango va en el plano de las cuerdas
            self.assertAlmostEqual(punto(e["dedos"], e["palma"]), 0.0, places=6)
            self.assertAlmostEqual(punto(e["palma"], e["cara"]), 1.0, places=6)         # la palma, detrás del mango
            self.assertAlmostEqual(angulo(e["dedos"], e["mango"]), M.ABRE_RAQUETA, places=4)
            self.assertGreater(punto(M.pulgar(e["dedos"], e["palma"], lado), e["mango"]), 0.5)      # el aro sale por el lado del pulgar
            en_raqueta = (punto(e["dedos"], cruz(tuple(-c for c in e["cara"]), e["mango"])), punto(e["dedos"], tuple(-c for c in e["cara"])), punto(e["dedos"], e["mango"]))
            for a, b in zip(en_raqueta, M.dedos_en_raqueta(lado)):
                self.assertAlmostEqual(a, b, places=6)                                  # la raqueta no se mueve dentro del puño
            flexion, desvio = M.doblez(brazo, e["dedos"], e["palma"], lado)
            self.assertLess(M.sobra(flexion, desvio, M.EMPUNA), 1e-6, (alto, brazo, cara, alza, lado, flexion, desvio))
            gira = M.giro(alto, brazo, e["dedos"], e["palma"], lado)
            if math.sqrt(punto(cruz(alto, brazo), cruz(alto, brazo))) >= 2 * M.CODO_RECTO:
                self.assertTrue(-M.GIRO["pronacion"] - 1e-6 <= gira <= M.GIRO["supinacion"] + 1e-6, (alto, brazo, cara, alza, lado, gira))
            cedio += e["cede"] > 0.01
        self.assertGreater(cedio, 50)                                                   # el azar sí pasó por jugadas imposibles
        for nombre in ("flexion", "extension", "radial", "cubital"):
            self.assertLessEqual(M.EMPUNA[nombre], M.MUNECA[nombre])
        # si la mano puede, la raqueta queda justo donde pide la jugada; y las medidas son las de la mano que se puso
        for _ in range(300):
            (alto, brazo), lado = brazo_doblado(), azar.choice("lr")
            while True:
                gira, flexion, desvio = azar.uniform(-75, 80), azar.uniform(-48, 23), azar.uniform(-23, 16)
                if M.sobra(flexion, desvio, M.EMPUNA) == 0:
                    break
            dedos, palma = M.mano_con(alto, brazo, lado, gira, flexion, desvio)
            medido = M.doblez(brazo, dedos, palma, lado)
            self.assertAlmostEqual(medido[0], flexion, places=4)
            self.assertAlmostEqual(medido[1], desvio, places=4)
            self.assertAlmostEqual(M.giro(alto, brazo, dedos, palma, lado), gira, places=4)
            mango, cara = M.raqueta_de(dedos, palma, lado)
            e = M.empunar(alto, brazo, cara, mango, lado)
            self.assertLess(e["cede"], 0.01, (alto, brazo, lado, gira, flexion, desvio))
            self.assertLess(angulo(e["mango"], mango), 0.01)
            self.assertLess(angulo(e["cara"], cara), 0.01)
        # una jugada que cambia poco a poco no hace saltar la mano, tampoco cuando llega al tope y se queda ahí (147)
        for _ in range(40):
            (alto, brazo), lado = brazo_doblado(), azar.choice("lr")
            dedos, palma = M.mano_con(alto, brazo, lado, 0.0, -10.0, 0.0)
            mango, cara = M.raqueta_de(dedos, palma, lado)
            eje = rumbo()
            antes = None
            for paso in range(-40, 41):                                                 # la jugada gira 80 grados hacia cada lado
                e = M.empunar(alto, brazo, M._girar(cara, eje, 2.0 * paso), M._girar(mango, eje, 2.0 * paso), lado)
                if antes is not None:
                    self.assertLess(angulo(e["dedos"], antes["dedos"]), 12.0, (alto, brazo, lado, eje, paso))
                    self.assertLess(angulo(e["palma"], antes["palma"]), 12.0, (alto, brazo, lado, eje, paso))
                antes = e
        # una volea de derecha: el antebrazo al frente y a la derecha, las cuerdas al frente, el aro arriba: la muñeca queda
        # hacia atrás y el aro arriba de la mano
        alto, brazo = (0.2, 0.3, -0.93), (0.7, 0.714, 0.0)
        e = M.empunar(alto, brazo, (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), "r")
        flexion, desvio = M.doblez(brazo, e["dedos"], e["palma"], "r")
        self.assertTrue(-M.EMPUNA["extension"] <= flexion < -25.0, flexion)
        self.assertGreater(e["mango"][2], 0.5)
        self.assertGreater(e["cara"][1], 0.85)
        # y se usa: el peloteo ya no pega la mano con el giro de un solo golpe, y el control mide lo que se le pide a la muñeca
        tenis = (ROOT / "sports/tenis_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d.empunar(", tenis)
        self.assertIn("manos_lab3d.mano_con(", tenis)                                   # la raqueta de cada cuadro sale de la mano
        self.assertIn("manos_lab3d.dedos_en_raqueta(", tenis)
        self.assertNotIn("tuple(dedos)", tenis)
        # y el brazo del muñeco con el que se hace la cuenta es el de producción
        mide = re.search(r"l1, l2 = ([\d.]+) \* s, ([\d.]+) \* s\n    h = Vector\(\(sx \* ([\d.]+) \* s, 0, ([\d.]+) \* s\)\)",
                         (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8").split("def _brazo_hacia(")[1])
        hombro, alto, ante = _constantes("tenis_lab3d.py", "HOMBRO_D", "L_ALTO", "L_ANTE")
        self.assertEqual((alto, ante, -hombro[0], hombro[2]), tuple(float(x) for x in mide.groups()))
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("revisar_munecas", escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0])
        self.assertIn("MUNECA_", escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0])

    def test_el_antebrazo_de_la_raqueta_no_entra_al_tronco(self):
        """Control del 29 dic sobre el peloteo de Roland Garros: BRAZO_ATRAVIESA_CUERPO en el cuadro 56, el antebrazo de la
        rival 0.05 tamaños dentro de su tronco. Quien elige dónde va el codo en cada clave medía el tronco como una caja y
        solo desde un quinto del antebrazo: con una clave que la muñeca no podía dar («estira» pedía la raqueta hacia
        arriba), dejó el codo dentro del cuerpo. Ahora mide el tronco con su forma y desde el codo, y «estira» pide la
        raqueta hacia donde pasa la pelota."""
        from sports import manos_lab3d as M
        tronco, libre = _constantes("manos_lab3d.py", "TRONCO", "LIBRE")
        # el tronco es el del muñeco de producción: la cápsula de `personaje3d` (de 0.12 a 0.39, 0.14 abajo y 0.158 arriba,
        # 1.2 de ancho por 0.82 de fondo)
        muneco = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")
        self.assertIn('_capsula(f"{nombre}_tronco", self.torso, 0.27 * s, 0.14 * s, playera, abajo=False, offset=(0, 0, 0.12 * s),', muneco)
        self.assertIn("radio2=0.158 * s, escala=(1.2, 0.82, 1))", muneco)
        self.assertEqual(tronco, {"z": (0.12, 0.39), "radio": (0.14, 0.158), "ancho": 1.2, "fondo": 0.82})
        # dentro: positivo (lo que entra); fuera: negativo (lo que falta para tocarlo)
        self.assertAlmostEqual(M.hondo_en_tronco((0.0, 0.0, 0.12), tronco), 0.14, places=9)
        self.assertAlmostEqual(M.hondo_en_tronco((0.0, 0.0, 0.39), tronco), 0.158, places=9)
        self.assertAlmostEqual(M.hondo_en_tronco((0.0, 0.0, 0.60), tronco), 0.158 - 0.21, places=9)       # arriba de los hombros
        self.assertAlmostEqual(M.hondo_en_tronco((1.2 * 0.14, 0.0, 0.12), tronco), 0.0, places=9)        # en el costado
        self.assertAlmostEqual(M.hondo_en_tronco((0.0, -0.82 * 0.14, 0.12), tronco), 0.0, places=9)       # en la panza
        self.assertLess(M.hondo_en_tronco((0.22, 0.0, 0.47), tronco), 0.0)                                # el hombro va por fuera
        self.assertLess(M.hondo_en_tronco((-0.15, -0.36, 0.19), tronco), -0.2)                            # el puño en espera, lejos
        # el codo de la rival en el cuadro 56, como salió en el control: su eje ya estaba dentro
        self.assertGreater(M.hondo_en_tronco((-0.124, -0.073, 0.217), tronco), 0.0)
        # es más ancho que hondo: lo mismo a un lado que al frente no entra igual
        self.assertGreater(M.hondo_en_tronco((0.13, 0.0, 0.25), tronco), M.hondo_en_tronco((0.0, 0.13, 0.25), tronco))
        # el antebrazo del muñeco mide 0.044 de radio y el control avisa desde 0.045 de malla dentro: con su eje a `LIBRE`
        # del tronco entra, lo más, 0.044 - LIBRE
        self.assertGreaterEqual(libre, 0.02)
        self.assertLessEqual(libre, 0.044)
        self.assertIn('_capsula(f"{nombre}_antebrazo_{lado}", c, 0.27 * s, 0.044 * s, piel, radio2=0.04 * s)', muneco)
        self.assertIn("if h > 0.045 * s:", (ROOT / "sports/calidad3d.py").read_text(encoding="utf-8"))
        tenis = (ROOT / "sports/tenis_lab3d.py").read_text(encoding="utf-8")
        elige = tenis.split("\ndef _empunar_clave(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.hondo_en_tronco(", elige)
        self.assertIn("range(6)", elige)                          # del codo (0) a la muñeca (5): antes empezaba en 1
        # un solo tronco para todos: el de `manos_lab3d` (el tenis traía una copia, y con dos se podía cambiar una sola)
        self.assertIn("manos_lab3d.TRONCO) + manos_lab3d.LIBRE", elige)
        self.assertNotIn("\nTRONCO = ", tenis)
        self.assertNotIn("\nLIBRE = ", tenis)

    def test_en_espera_la_otra_mano_sostiene_la_raqueta(self):
        """Lista del 28 dic, 241, visto de cerca el 29 dic: la mano libre de quien espera la volea iba a un punto escrito a
        mano, que coincidía con el cuello de la raqueta mientras la raqueta iba donde el muñeco tenía la mano. Con la raqueta
        en el puño de quien actúa (que mide distinto), la mano se quedó cerrada en el aire, a un palmo de la raqueta. Ahora
        va al cuello de la raqueta donde de verdad queda, y el control lo mide con la raqueta de la escena."""
        tenis = (ROOT / "sports/tenis_lab3d.py").read_text(encoding="utf-8")
        cuello, largo, mango = _constantes("tenis_lab3d.py", "CUELLO", "LARGO", "MANGO")
        # el cuello de la raqueta va de 0.23 a 0.35 de su largo desde el extremo del mango (`raqueta`): ahí, y no en el mango
        # (donde va el otro puño) ni en las cuerdas
        desde_el_extremo = cuello + mango / largo
        self.assertGreaterEqual(desde_el_extremo, 0.29)
        self.assertLessEqual(desde_el_extremo, 0.36)
        self.assertIn('S.tubo("cuello", (0, 0, -0.15 * h), (0, 0, -0.27 * h)', tenis)       # si cambia la raqueta, cambia esto
        peloteo = tenis.split("\ndef peloteo(")[1].split("\ndef ")[0]
        for clave in ("_en_el_puno(mide, ", "_al_cuello(", "p.en_el_cuello", "cuerpo(p)"):
            self.assertIn(clave, peloteo)
        al_cuello = tenis.split("\ndef _al_cuello(")[1].split("\ndef ")[0]
        for clave in ("manos_lab3d.PALMA", 'quien["nudillo"]', "_brazo_muneco("):
            self.assertIn(clave, al_cuello)
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        control = escena.split("\ndef _revisar_peloteo(")[1].split("\ndef ")[0]
        for clave in ('"MANO_LEJOS_DE_LA_RAQUETA"', "en_el_cuello", "N.CUELLO", "MANO_AL_CUELLO", '["nudillo"]'):
            self.assertIn(clave, control)
        # el tope va en manos de quien actúa (de la muñeca a los nudillos): la palma queda a 0.86 de eso, y el cuello no
        # puede quedar más lejos que la punta de los dedos doblados
        tope, = _constantes("escena_lab3d.py", "MANO_AL_CUELLO")
        from sports import manos_lab3d
        self.assertGreater(tope, manos_lab3d.PALMA)
        self.assertLessEqual(tope, 1.4)
        viste = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("sostiene_el_cuello(", viste)
        self.assertIn("MANO_LEJOS_DE_LA_RAQUETA", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_la_muneca_de_lo_que_se_lleva_se_mide_con_el_brazo_con_que_se_puso(self):
        """Control de la cola con las medidas de los actores, 30 dic: MUNECA_DESVIADA en el peloteo de Roland Garros (119,
        escena 3), 4.1 grados, del cuadro 90 al final. Aviso falso: quien actúa lleva la raqueta con su brazo, que cuelga
        a plomo y más abierto que el del muñeco (`manos_lab3d.con_sus_hombros`), y el control medía su muñeca contra el
        antebrazo del muñeco: leía 33 grados de extensión y 30 de desvío donde la mano va con 25 y 22 (armada como al
        renderizar, la regla del vestir, que mide los huesos de quien actúa, no marcaba nada). La muñeca de lo que se lleva
        se mide con los rumbos del brazo con que se puso (los `brazos` del agarre); sin ellos, con los del muñeco."""
        from sports import manos_lab3d as M
        puestos = {5: ((0.0, 0.0, -1.0), (0.0, -1.0, 0.0))}
        hombro, codo, mano = (0.0, 0.0, 1.0), (0.2, 0.0, 0.7), (0.3, -0.3, 0.6)
        self.assertEqual(M.rumbos_del_brazo(puestos, 5, hombro, codo, mano), ((0.0, 0.0, -1.0), (0.0, -1.0, 0.0)))
        alto, ante = M.rumbos_del_brazo(puestos, 6, hombro, codo, mano)            # ese cuadro no se puso: los del muñeco
        for medido, esperado in zip(alto + ante, (0.2, 0.0, -0.3, 0.1, -0.3, -0.1)):
            self.assertAlmostEqual(medido, esperado, places=12)
        self.assertEqual(M.rumbos_del_brazo(None, 5, hombro, codo, mano), M.rumbos_del_brazo({}, 5, hombro, codo, mano))
        # por qué importa: la misma mano, medida contra un antebrazo que va 12 grados más cerrado, lee otra muñeca
        alto, ante = (0.1, 0.0, -1.0), (0.0, -0.6, -0.8)
        dedos, palma = M.mano_con(alto, ante, "r", 60.0, -24.6, -21.7)
        flexion, desvio = M.doblez(ante, dedos, palma, "r")
        self.assertAlmostEqual(flexion, -24.6, places=6)
        self.assertAlmostEqual(desvio, -21.7, places=6)
        self.assertEqual(M.sobra(flexion, desvio), 0.0)
        c, s = math.cos(math.radians(12)), math.sin(math.radians(12))
        del_muneco = (ante[0] * c + ante[2] * s, ante[1], -ante[0] * s + ante[2] * c)          # girado sobre la línea de la espalda al pecho
        self.assertGreater(math.dist(M.doblez(del_muneco, dedos, palma, "r"), (flexion, desvio)), 5.0)
        control = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef revisar_escena(")[1]
        self.assertIn('manos_lab3d.rumbos_del_brazo(ag.get("brazos", {}).get(lado), f, ', control)
        self.assertNotIn("pide = (tuple(codo - hombro), tuple(mano - codo), tuple(giro @ d), tuple(-(giro @ u)))", control)
        self.assertIn("rumbos_del_brazo", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_lo_que_se_lleva_se_mide_desde_la_palma_de_quien_actua(self):
        """30 dic, 072 escena 1 (el pitcher de los dos brazos, con Snow): COSA_FUERA_DE_LA_MANO decía que la pelota le
        quedaba a 57 mm de la mano en todos los cuadros. Vista de cerca, la lleva en los dedos. La regla medía de la muñeca
        a la cosa, y la mano de quien actúa es más larga que la del muñeco (102 mm de la muñeca a los nudillos contra 61):
        la pelota, puesta donde él la agarra, queda más lejos de su muñeca sin haberse salido de su mano. El primer arreglo
        midió desde todo el tramo de la muñeca a los nudillos hasta la caja de la cosa; comprobado al revés (apartando a
        quien actúa 60 mm de la pelota hacia seis lados), solo lo vio en 2 de 6: una mano de 102 mm, corrida a lo largo,
        sigue junto a la caja de una pelota de 74. Se mide del centro de la palma, que es donde va lo que se lleva
        (`llevado`), a la superficie de la cosa."""
        import math
        from sports import manos_lab3d as M
        # en metros del actor: la muñeca, los dedos hacia +x y la palma viendo hacia -z; sus nudillos, a 102 mm
        muneca, dedos, palma = (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, -1.0)
        largo, grueso, r = 0.102 * M.PALMA, 0.014, 0.037
        pelota = M.llevado(muneca, dedos, palma, largo, grueso, r)             # donde el agarre pone la pelota
        su_palma = M.llevado(muneca, dedos, palma, largo, grueso, 0.0)         # el centro de su palma, en la piel
        caja = (tuple(v - r for v in pelota), tuple(v + r for v in pelota))

        def a_la_pelota(punto):
            return abs(math.dist(punto, pelota) - r)

        self.assertAlmostEqual(a_la_pelota(su_palma), 0.0)                            # la lleva: su palma la toca
        self.assertEqual(M.fuera_de_la_mano([(1, 0.0, a_la_pelota(su_palma))]), (0.0, None))
        self.assertGreater(M.a_la_caja(muneca, *caja), M.COSA_SUELTA)                 # desde la muñeca: el aviso falso
        # la mano se aparta 60 mm de la pelota, hacia cada lado menos hacia dentro de ella (eso lo mide MANO_TRASPASA)
        lados = [(-0.06, 0.0, 0.0), (0.06, 0.0, 0.0), (0.0, 0.06, 0.0), (0.0, -0.06, 0.0), (0.0, 0.0, 0.06)]
        del_tramo = []
        for k, lado in enumerate(lados):
            corrida = tuple(a + b for a, b in zip(su_palma, lado))
            self.assertGreater(a_la_pelota(corrida), M.COSA_SUELTA, lado)             # desde la palma se ve hacia los cinco
            self.assertEqual(M.fuera_de_la_mano([(k, 0.0, a_la_pelota(corrida))])[1], k, lado)
            tramo = [tuple(a + b for a, b in zip(q, lado)) for q in M.tramo_de_agarre(muneca, (0.102, 0.0, 0.0))]
            del_tramo.append(min(M.a_la_caja(q, *caja) for q in tramo))
        self.assertLess(del_tramo[0], M.COSA_SUELTA)                                  # desde el tramo, corrida a lo largo
        self.assertLess(del_tramo[1], M.COSA_SUELTA)                                  # no se veía hacia ningún lado
        # la mano del muñeco no tiene muñeca: sigue al antebrazo 0.07 tamaños (61 mm del actor con el muñeco de 2.3). De
        # ella solo se saca en qué mano va cada cosa, y para eso sí sirve todo su tramo
        codo, del_muneco, talla = (-0.25, 0.0, 0.0), (0.0, 0.0, 0.0), 1.0
        hasta = M.nudillos_del_muneco(codo, del_muneco, talla)
        for medido, esperado in zip(hasta, (M.MANO_DEL_MUNECO, 0.0, 0.0)):
            self.assertAlmostEqual(medido, esperado)
        self.assertAlmostEqual(M.MANO_DEL_MUNECO, _cuerpos()[None]["nudillo"])
        self.assertEqual(len(M.tramo_de_agarre(muneca, (0.102, 0.0, 0.0))), 5)
        self.assertEqual(M.tramo_de_agarre(muneca, (0.102, 0.0, 0.0))[0], muneca)
        self.assertEqual(M.tramo_de_agarre(muneca, (0.102, 0.0, 0.0))[-1], (0.102, 0.0, 0.0))
        # y lo que de verdad se queda atrás se sigue viendo: un palo delgado a 36 mm de la palma
        palo = ((-0.2, -0.01, su_palma[2] - 0.036 - 0.02), (0.4, 0.01, su_palma[2] - 0.036))
        self.assertAlmostEqual(M.a_la_caja(su_palma, *palo), 0.036)
        self.assertEqual(M.fuera_de_la_mano([(7, 0.0, M.a_la_caja(su_palma, *palo))]), (0.036, 7))
        fuente = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        mide = fuente.split("\ndef medir_munecas(")[1].split("\ndef ")[0]
        self.assertEqual(mide.count("manos_lab3d.tramo_de_agarre("), 1)                # solo la del muñeco
        self.assertIn("manos_lab3d.nudillos_del_muneco(", mide)
        self.assertRegex(mide, r"manos_lab3d\.llevado\(del_actor, d, p, [^\n]*, 0\.0\)")   # el centro de su palma
        self.assertIn("_a_la_superficie(o, ", mide)
        self.assertNotIn("FK-Middle1", mide)
        superficie = fuente.split("\ndef _a_la_superficie(")[1].split("\ndef ")[0]
        self.assertIn("closest_point_on_mesh(", superficie)                           # la malla, no su caja
        self.assertIn("_a_la_cosa(o, punto)", superficie)                             # sin caras, su caja
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("_a_la_superficie", guia)
        self.assertIn("centro de la palma", guia)

    def test_el_balon_que_se_ensena_va_despegado_del_pecho(self):
        """Lista del 28 dic, 148: «el balón parece apoyarse contra el abdomen sin una deformación perceptible de la camiseta».
        Medido el 30 dic con quien actúa: no la tocaba, quedaba de 36 a 46 mm de la camiseta cuando lo tenía junto al pecho
        (el camino lo ponía a centímetro y medio del tronco del muñeco, más lo que cada quien lo adelanta), y de frente se
        veía recargado. Quien enseña un balón lo lleva en las manos, separado del cuerpo: ahora va a 8 cm o más, y lo que lo
        ofrece se acorta para que el brazo no se estire más que antes."""
        import math
        from sports import manos_lab3d as M
        grandes, = _constantes("escena_lab3d.py", "GRANDES")
        s = 2.3
        tronco = M.TRONCO
        frente = tronco["fondo"] * (tronco["radio"][0] + (tronco["radio"][1] - tronco["radio"][0]) * (0.315 - tronco["z"][0])
                                    / (tronco["z"][1] - tronco["z"][0]))
        radio = grandes["balon"] / s
        # del balón al frente del tronco, a la altura de su centro; negativo, lo que entra
        self.assertAlmostEqual(M.claro_al_pecho((0.0, -(frente + radio + 0.05), 0.315), radio), 0.05, places=9)
        self.assertAlmostEqual(M.claro_al_pecho((0.0, -(frente + radio - 0.02), 0.315), radio), -0.02, places=9)
        self.assertLess(M.claro_al_pecho((0.0, -(0.14 + radio), 0.315), radio), 0.02)              # donde iba: a centímetro y medio
        self.assertGreaterEqual(M.DESPEGADO, 0.08)
        self.assertLessEqual(M.DESPEGADO, 0.12)
        for nombre, radio_mundo in grandes.items():                    # todo el camino, con cada balón y lo que dure la escena
            radio = radio_mundo / s
            for dura in (2.4, 3.6, 4.3, 5.3, 6.6):
                claros = [M.claro_al_pecho(M.balon_al_pecho(k / 30, radio, dura)[0], radio) for k in range(int(dura * 30) + 1)]
                self.assertGreaterEqual(min(claros), M.DESPEGADO, (nombre, dura))
                self.assertLess(min(claros), 0.10, (nombre, dura))     # junto al pecho, no con los brazos estirados
                if dura > 2.0:
                    self.assertGreater(max(claros), min(claros) + 0.06, (nombre, dura))           # y lo ofrece
                # lo más lejos que llega no pasa de donde llegaba (0.14 + 0.15 del eje del cuerpo a su cara de atrás)
                lejos = max(-M.balon_al_pecho(k / 30, radio, dura)[0][1] - radio for k in range(int(dura * 30) + 1))
                self.assertLessEqual(lejos, 0.14 + 0.15 + 0.008 + 1e-9, (nombre, dura))
        # la regla del control: del balón que alguien enseña, el cuadro en que queda más cerca del pecho, si es de menos
        radio = grandes["balon"] / s
        bien = [(k + 1, M.balon_al_pecho(k / 30, radio, 4.3)[0], radio) for k in range(130)]
        self.assertIsNone(M.pegado_al_pecho(bien))
        mal = [(f, (c[0], c[1] + 0.07 if f == 85 else c[1], c[2]), r) for f, c, r in bien]      # a los 2.8 s, junto al pecho
        claro, cuadro = M.pegado_al_pecho(mal)
        self.assertEqual(cuadro, 85)
        self.assertAlmostEqual(claro, M.claro_al_pecho(mal[84][1], radio), places=9)
        self.assertLess(claro, M.DESPEGADO)
        self.assertIsNone(M.pegado_al_pecho([]))
        # quien sostiene el balón deja dicho que lo lleva al pecho, y el control y el vestir lo miden
        actuacion = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('"al_pecho": True', actuacion.split("\ndef sostener(")[1].split("\ndef ")[0])
        self.assertNotIn('"al_pecho"', actuacion.split("\ndef al_costado(")[1].split("\ndef ")[0])     # bajo el brazo sí va pegado
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        control = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn('ag.get("al_pecho")', control)
        self.assertIn("manos_lab3d.pegado_al_pecho(", control)
        self.assertIn('anota("BALON_PEGADO_AL_PECHO", ', control)
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn('ag.get("al_pecho")', vestir)
        self.assertIn("A.claro_a_la_ropa(act, ", vestir)
        self.assertIn("✗ BALON_PEGADO_A_LA_ROPA", vestir)
        self.assertIn("manos_lab3d.LEJOS_DE_LA_ROPA", vestir)
        self.assertGreaterEqual(M.LEJOS_DE_LA_ROPA, 0.05)              # metros de quien actúa
        mide = actuacion.split("\ndef claro_a_la_ropa(")[1].split("\ndef ")[0]
        self.assertIn('ropa_lab3d._prendas(act) if parte != "manga"', mide)        # el puño de la manga larga va junto a la mano que lo lleva (138 y 155)
        self.assertIn("evaluated_get(", mide)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("BALON_PEGADO_AL_PECHO", "BALON_PEGADO_A_LA_ROPA", "manos_lab3d.claro_al_pecho", "DESPEGADO"):
            self.assertIn(clave, guia)

    def test_las_correcciones_del_brazo_entran_cuando_el_brazo_hace_lo_que_dicen(self):
        """Lista del 28 dic, 6 («los hombros de los futbolistas presentan una forma demasiado redondeada y elevada»), 5 y 153
        (codos). Medido el 30 dic con el actor alto solo, que hace a todas las personas con ficha: las formas con que su
        modelo corrige el hombro, la clavícula y el codo entran al revés. La del hombro (`ShouldersDownExt`) se enciende al
        subir el brazo 90 grados y se queda en 0 con el brazo abajo, que es como sale en todas las escenas; la del codo
        (`ElbowsBend`), al doblarlo hacia atrás y nunca al flexionarlo. La actriz no tiene ese error, ni los dedos ni las
        piernas del actor alto. Cada corrección dice en su nombre qué movimiento arregla: se comprueba contra los ejes del
        hueso que lee y, si responde al lado contrario, se voltea."""
        import math
        from sports import brazos_lab3d as B
        # la fórmula de un controlador, con lo que lee (radianes): solo cuentas
        self.assertAlmostEqual(B.calcula("var/-pi*2", -math.pi / 2), 1.0, places=9)
        self.assertAlmostEqual(B.calcula("(var*180/pi -45) / 45", math.pi / 2), 1.0, places=9)
        self.assertAlmostEqual(B.calcula("(-var*180/pi -45) / 45", -math.pi / 2), 1.0, places=9)
        self.assertAlmostEqual(B.calcula("(var+pi/2)/-0.611", -math.pi / 2 - 0.611), 1.0, places=9)
        self.assertAlmostEqual(B.calcula("pow(max(0.001, -var-0.4), 1.5)", -1.4), 1.0, places=9)
        self.assertAlmostEqual(B.calcula("pow(max(0, var-1.4) , 2)", 2.4), 1.0, places=9)
        self.assertAlmostEqual(B.calcula("var/pi*2.2", math.pi / 2.2), 1.0, places=9)
        self.assertAlmostEqual(B.calcula("min(1, abs(var)) ** 2 + +var", -0.5), -0.25, places=9)
        for trampa in ("__import__('os').system('true')", "var.real", "open('x')", "[var][0]", "var if var else 1", "otra*2",
                       "pow(var, 2, 3, 4) or 1", "lambda: var", "var; var", ""):
            with self.assertRaises(ValueError, msg=trampa):
                B.calcula(trampa, 0.5)
        # lo que cada corrección arregla, por su nombre: bajar el brazo, subir la clavícula o doblar el codo
        for clave, que in (("ShouldersDownExt.L", "abajo"), ("ShouldersDownExt.R", "abajo"), ("Shoulder_Down.L", "abajo"),
                           ("ClaviclesUp.R", "arriba"), ("ElbowsBend.L", "dobla"), ("ElbowsBendExt.R", "dobla"),
                           ("Elbow1.L", "dobla"), ("Elbow2.R", "dobla")):
            self.assertEqual(B.hacia_donde(clave), que, clave)
        for clave in ("ElbowTweak", "FingerBend_Index1.L", "LegsFwd.L", "BendForward_Spine", "XZ_Wrist_Up.L", "Thigh_Fwd.L", "Basis"):
            self.assertIsNone(B.hacia_donde(clave), clave)
        # hacia dónde lleva la punta del hueso un giro positivo sobre uno de sus ejes (los tres, como están en reposo)
        self.assertEqual(B.sentido((0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, -1.0)), -1)      # sube la punta
        self.assertEqual(B.sentido((0.0, -1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0)), 1)      # la baja
        self.assertEqual(B.sentido((0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), 0)        # ni la sube ni la baja
        self.assertEqual(B.sentido((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)), 0)
        # los huesos que leen esas correcciones, como están en reposo en los dos actores (leídos de sus esqueletos el 30 dic):
        # el eje sobre el que el controlador lee el giro, hacia dónde va el hueso y, en el codo, hacia dónde va su padre
        alto = {"L": {"hombro": ((0.0809, -0.9967, -0.0058), (0.9941, 0.0812, -0.0713)),
                      "codo": ((-0.053, 0.0211, -0.9984), (0.996, -0.0703, -0.0543), (0.9941, 0.0812, -0.0713)),
                      "clavicula": ((0.0562, -0.9983, -0.0161), (0.9919, 0.054, 0.1145))},
                "R": {"hombro": ((-0.0809, -0.9967, -0.0058), (-0.9941, 0.0812, -0.0713)),
                      "codo": ((-0.053, -0.0211, 0.9984), (-0.996, -0.0703, -0.0543), (-0.9941, 0.0812, -0.0713)),
                      "clavicula": ((-0.0562, -0.9983, -0.0161), (-0.9919, 0.054, 0.1145))}}
        ella = {"L": {"hombro": ((0.0469, -0.9989, -0.004), (0.9977, 0.0471, -0.0493)),
                      "codo": ((-0.0368, 0.063, -0.9973), (0.9913, -0.1238, -0.0444), (0.9977, 0.0471, -0.0494))},
                "R": {"hombro": ((-0.0469, -0.9989, -0.004), (-0.9977, 0.0471, -0.0493)),
                      "codo": ((-0.0368, -0.063, 0.9973), (-0.9913, -0.1238, -0.0444), (-0.9977, 0.0471, -0.0494))}}
        for lado in ("L", "R"):
            # el actor alto: bajar el brazo es girar en -Z el izquierdo y en +Z el derecho, y su corrección pide lo contrario
            eje, largo = alto[lado]["hombro"]
            baja = B.sentido(eje, largo, B.RUMBOS["abajo"])
            self.assertEqual(baja, -1 if lado == "L" else 1, lado)
            del_hombro = "(var*180/pi -45) / 45" if lado == "L" else "(-var*180/pi -45) / 45"
            self.assertTrue(B.al_reves(del_hombro, baja), lado)
            self.assertFalse(B.al_reves(B.voltear(del_hombro), baja), lado)
            self.assertAlmostEqual(B.calcula(B.voltear(del_hombro), baja * math.pi / 2), 1.0, places=9)     # con el brazo abajo
            # flexionar el codo es girar el antebrazo en +X en los dos brazos, y las dos correcciones entran con -X
            eje, largo, padre = alto[lado]["codo"]
            dobla = B.sentido(eje, largo, B.al_doblar(padre, largo))
            self.assertEqual(dobla, 1, lado)
            for del_codo in ("var/-pi*2", "(var+pi/2)/-0.611"):
                self.assertTrue(B.al_reves(del_codo, dobla), (lado, del_codo))
                self.assertFalse(B.al_reves(B.voltear(del_codo), dobla), (lado, del_codo))
            self.assertAlmostEqual(B.calcula(B.voltear("var/-pi*2"), math.pi / 2), 1.0, places=9)           # a 90 grados de flexión
            self.assertAlmostEqual(B.calcula(B.voltear("(var+pi/2)/-0.611"), math.pi / 2 + 0.611), 1.0, places=9)
            # la clavícula: la corrección de la camiseta para cuando sube entra cuando baja
            eje, largo = alto[lado]["clavicula"]
            sube = B.sentido(eje, largo, B.RUMBOS["arriba"])
            self.assertEqual(sube, 1 if lado == "L" else -1, lado)
            self.assertTrue(B.al_reves("var/-0.5235" if lado == "L" else "var/0.5235", sube), lado)
            # las de la actriz ya entran cuando deben: no se tocan
            eje, largo = ella[lado]["hombro"]
            baja = B.sentido(eje, largo, B.RUMBOS["abajo"])
            self.assertEqual(baja, -1 if lado == "L" else 1, lado)
            self.assertFalse(B.al_reves("pow(max(0.001, -var-0.4), 1.5)" if lado == "L" else "pow(max(0.001, var-0.4), 1.5)", baja), lado)
            eje, largo, padre = ella[lado]["codo"]
            dobla = B.sentido(eje, largo, B.al_doblar(padre, largo))
            self.assertEqual(dobla, 1, lado)
            for del_codo in ("var/pi*2.2", "pow(max(0, var-1.4) , 2)", "var/pi*2"):
                self.assertFalse(B.al_reves(del_codo, dobla), (lado, del_codo))
        # la misma cuenta con una corrección que sí está bien en el actor alto: la del muslo que va al frente
        al_frente = B.sentido((1.0, 0.0002, 0.001), (0.001, -0.003, -1.0), (0.0, -1.0, 0.0))
        self.assertEqual(al_frente, -1)
        self.assertFalse(B.al_reves("var/-pi*4", al_frente))
        self.assertTrue(B.al_reves("var/pi*4", al_frente))
        # un brazo que en reposo va derecho no dice hacia dónde dobla: no se toca
        self.assertEqual(B.sentido((0.0, 0.0, -1.0), (1.0, 0.0, 0.0), B.al_doblar((1.0, 0.0, 0.0), (1.0, 0.0, 0.0))), 0)
        self.assertEqual(B.sentido((0.0, 0.0, -1.0), (1.0, 0.0, 0.0), B.al_doblar((1.0, 0.0, 0.0), (0.9998, -0.0175, 0.0))), 0)
        # una corrección que responde a los dos lados no está al revés
        self.assertFalse(B.al_reves("abs(var)/pi*2", 1))
        self.assertFalse(B.al_reves("otra/pi", 1))               # ni una que no se sabe leer
        # sin saber hacia dónde va (un hueso de ayuda que no dice su reposo), no se toca
        self.assertFalse(B.al_reves("var/-pi*2", 0))
        # voltear cambia solo lo que el controlador lee, y dos veces deja la cuenta como estaba
        for formula in ("var/-pi*2", "(var*180/pi -45) / 45", "(var+pi/2)/-0.611", "pow(max(0.001, -var-0.4), 1.5)", "var/0.5235"):
            for v in (-2.1, -0.7, 0.0, 0.4, 1.9):
                self.assertAlmostEqual(B.calcula(B.voltear(formula), v), B.calcula(formula, -v), places=9)
                self.assertAlmostEqual(B.calcula(B.voltear(B.voltear(formula)), v), B.calcula(formula, v), places=9)
        self.assertEqual(B.voltear("variable + var2"), "variable + var2")
        # al vestir: se voltean antes de medir nada sobre el cuerpo, y se dice cuáles
        actuacion = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        despierta = actuacion.split("\ndef despertar(")[1].split("\ndef ")[0]
        for clave in ("brazos_lab3d.hacia_donde(", "brazos_lab3d.sentido(", "brazos_lab3d.al_reves(", "brazos_lab3d.voltear(",
                      "matrix_local", "brazos_lab3d.al_doblar("):
            self.assertIn(clave, despierta)
        vestir = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("A.despertar(act)", vestir)
        self.assertLess(vestir.index("A.despertar(act)"), vestir.index("R.hueco_del_short(act)"))
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("brazos_lab3d.al_reves", "actuacion_lab3d.despertar", "ShouldersDownExt", "CORRECCION_DORMIDA"):
            self.assertIn(clave, guia)

    def test_el_codo_de_quien_actua_solo_se_dobla(self):
        """Lista del 28 dic, 3 («los antebrazos presentan cambios de grosor poco naturales al flexionarse»), 5 («los codos
        tienen una deformación angular poco orgánica») y 153. Medido el 30 dic en doce escenas de nueve deportes, con los dos
        actores: el doblaje de producción copia al hueso del brazo y al del antebrazo el giro de las piezas del muñeco, que
        son cápsulas y giran sobre su eje como caiga, y con el codo doblado el antebrazo llegaba torcido sobre sí mismo de
        34 a 179 grados respecto al brazo. Un codo solo se dobla: lo que gira es el hombro (el brazo entero sobre su eje) y
        la mano respecto al antebrazo. `brazos_lab3d` pone el eje del codo perpendicular al brazo y al antebrazo."""
        import math
        from sports import brazos_lab3d as B
        from sports import manos_lab3d as M

        def por(m, v):
            return tuple(sum(m[i][j] * v[j] for j in range(3)) for i in range(3))

        def entre(a, b):
            return math.degrees(math.acos(max(-1.0, min(1.0, M._punto(M._uni(a), M._uni(b))))))

        # el brazo izquierdo del actor alto en reposo (hombro, codo y muñeca de su esqueleto): en cruz, con el codo
        # doblado 8.7 grados hacia el frente
        hombro, codo, muneca = (0.1879, 0.0042, 1.3608), (0.4432, 0.025, 1.3425), (0.6703, 0.009, 1.3301)
        brazo0, ante0 = M._uni(M._mas(codo, hombro, -1.0)), M._uni(M._mas(muneca, codo, -1.0))
        self.assertAlmostEqual(B.flexion(brazo0, ante0), 8.7, delta=0.1)
        self.assertAlmostEqual(B.flexion((0, 0, -1), (0, -1, 0)), 90.0, places=6)
        self.assertAlmostEqual(B.flexion((0, 0, -2), (0, 0, -0.3)), 0.0, places=6)
        eje0 = B.bisagra_en_reposo(brazo0, ante0)
        self.assertAlmostEqual(M._largo(eje0), 1.0, places=9)
        self.assertAlmostEqual(M._punto(eje0, brazo0), 0.0, places=9)
        self.assertAlmostEqual(M._punto(eje0, ante0), 0.0, places=9)
        self.assertLess(eje0[2], -0.95)                          # en cruz, el codo se dobla hacia el frente: su eje va de arriba abajo
        self.assertEqual(B.bisagra_en_reposo((1, 0, 0), (1, 0, 0)), (0.0, 0.0, 0.0))        # derecho en reposo: no lo dice
        # el eje del codo, como lo lleva cada hueso (en los dos actores cae a unos grados de su X) y los huesos en reposo
        suyo_alto, suyo_bajo = M._uni((0.99, 0.0, 0.11)), M._uni((0.99, 0.0, 0.13))
        alto0, bajo0 = B.marco(brazo0, eje0, suyo_alto), B.marco(ante0, eje0, suyo_bajo)
        for m, largo, suyo in ((alto0, brazo0, suyo_alto), (bajo0, ante0, suyo_bajo)):
            for a, b in zip(por(m, (0.0, 1.0, 0.0)), largo):
                self.assertAlmostEqual(a, b, places=9)           # el hueso va a lo largo
            for a, b in zip(por(m, suyo), eje0):
                self.assertAlmostEqual(a, b, places=9)           # y su eje del codo, en el eje
            for i in range(3):                                   # es un giro: tres ejes de largo 1, perpendiculares y a derechas
                for j in range(3):
                    self.assertAlmostEqual(sum(m[k][i] * m[k][j] for k in range(3)), 1.0 if i == j else 0.0, places=9)
            self.assertAlmostEqual(M._punto(M._cruz(por(m, (1, 0, 0)), por(m, (0, 1, 0))), por(m, (0, 0, 1))), 1.0, places=9)
        relacion = B.relacion(alto0, bajo0)
        self.assertAlmostEqual(B.torsion(alto0, bajo0, relacion), 0.0, places=6)
        # con el hombro sin girar: el brazo colgando dobla el codo hacia el frente, y levantado, hacia la cabeza (al subir
        # el brazo, el hombro gira hacia afuera: test_el_hombro_gira_hacia_afuera_al_subir_el_brazo). `arriba` es también
        # el arriba del pecho, que es contra lo que se mide la altura del brazo
        abajo, arriba, frente = (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0)
        for brazo in (abajo, arriba, M._uni((0.6, -0.5, -0.6)), brazo0):
            neutro = B.sin_girar(brazo0, eje0, brazo, arriba)
            self.assertAlmostEqual(M._largo(neutro), 1.0, places=9)
            self.assertAlmostEqual(M._punto(neutro, brazo), 0.0, places=9)
        self.assertLess(entre(M._cruz(B.sin_girar(brazo0, eje0, abajo, arriba), abajo), frente), 12.0)
        self.assertLess(entre(M._cruz(B.sin_girar(brazo0, eje0, arriba, arriba), arriba), (-1.0, 0.0, 0.0)), 20.0)
        for a, b in zip(B.sin_girar(brazo0, eje0, brazo0, arriba), eje0):
            self.assertAlmostEqual(a, b, places=9)
        # el brazo colgando con el codo a 90 grados y la mano al frente: el hombro casi no gira. Con la mano en la panza
        # gira un cuarto de vuelta hacia adentro, y con el brazo en cruz y la mano arriba, un cuarto hacia afuera. Con el
        # brazo en alto, las manos arriba ya son lo natural
        neutro = B.sin_girar(brazo0, eje0, abajo, arriba)
        al_frente = B.eje_del_codo(neutro, abajo, frente)
        for a, b in zip(al_frente, (-1.0, 0.0, 0.0)):
            self.assertAlmostEqual(a, b, places=9)
        self.assertLess(abs(B.gira_el_hombro(neutro, al_frente, abajo)), 12.0)
        a_la_panza = B.eje_del_codo(neutro, abajo, (-1.0, 0.0, 0.0))
        self.assertAlmostEqual(B.gira_el_hombro(neutro, a_la_panza, abajo), 90.0, delta=12.0)
        en_cruz = (1.0, 0.0, 0.0)
        neutro_cruz = B.sin_girar(brazo0, eje0, en_cruz, arriba)
        mano_arriba = B.eje_del_codo(neutro_cruz, en_cruz, arriba)
        self.assertAlmostEqual(B.gira_el_hombro(neutro_cruz, mano_arriba, en_cruz), -90.0, delta=12.0)
        en_alto = M._uni((0.5, 0.0, 0.866))
        neutro_alto = B.sin_girar(brazo0, eje0, en_alto, arriba)
        manos_arriba = B.eje_del_codo(neutro_alto, en_alto, M._uni((-0.3, 0.0, 0.954)))
        self.assertLess(abs(B.gira_el_hombro(neutro_alto, manos_arriba, en_alto)), 25.0)
        # en cualquier pose: cada hueso va a lo largo de su tramo, el antebrazo no gira sobre sí mismo respecto al brazo
        # (torsión 0) y, con el codo doblado, los dos llevan su eje en el del codo: lo único que hace el codo es doblarse
        poses = [(abajo, frente), (abajo, (-1.0, 0.0, 0.0)), (en_alto, M._uni((-0.3, 0.0, 0.954))), (brazo0, ante0),
                 (M._uni((0.3, -0.8, -0.5)), M._uni((-0.2, -0.6, 0.77))), (M._uni((0.9, 0.1, -0.4)), M._uni((0.1, -0.99, 0.0))),
                 (M._uni((0.2, -0.3, -0.93)), M._uni((0.25, -0.33, -0.91))), (M._uni((-0.3, -0.7, 0.65)), M._uni((0.6, -0.1, 0.79)))]
        for brazo, antebrazo in poses:
            neutro = B.sin_girar(brazo0, eje0, brazo, arriba)
            eje = B.eje_del_codo(neutro, brazo, antebrazo)
            self.assertAlmostEqual(M._punto(eje, brazo), 0.0, places=9)
            alto = B.marco(brazo, eje, suyo_alto)
            bajo = B.sigue(alto, relacion, antebrazo)
            for a, b in zip(por(alto, (0.0, 1.0, 0.0)), brazo):
                self.assertAlmostEqual(a, b, places=9)
            for a, b in zip(por(bajo, (0.0, 1.0, 0.0)), antebrazo):
                self.assertAlmostEqual(a, b, places=9)
            self.assertAlmostEqual(B.torsion(alto, bajo, relacion), 0.0, places=6, msg=(brazo, antebrazo))
            if B.flexion(brazo, antebrazo) >= B.CODO_DOBLADO:
                plano = M._uni(M._cruz(brazo, antebrazo))
                self.assertLess(entre(por(alto, suyo_alto), plano), 1e-4, (brazo, antebrazo))
                self.assertLess(entre(por(bajo, suyo_bajo), plano), 1e-4, (brazo, antebrazo))
        # en reposo, los huesos quedan como estaban
        alto = B.marco(brazo0, B.eje_del_codo(B.sin_girar(brazo0, eje0, brazo0, arriba), brazo0, ante0), suyo_alto)
        bajo = B.sigue(alto, relacion, ante0)
        for i in range(3):
            for j in range(3):
                self.assertAlmostEqual(alto[i][j], alto0[i][j], places=6)
                self.assertAlmostEqual(bajo[i][j], bajo0[i][j], places=6)
        # la torsión se mide: el antebrazo girado 40 grados sobre su eje, como llegaba del doblaje
        neutro = B.sin_girar(brazo0, eje0, abajo, arriba)
        alto = B.marco(abajo, B.eje_del_codo(neutro, abajo, frente), suyo_alto)
        bajo = B.sigue(alto, relacion, frente)
        c, sn = math.cos(math.radians(40.0)), math.sin(math.radians(40.0))
        girado = tuple(tuple(sum(bajo[i][k] * g[k][j] for k in range(3)) for j in range(3)) for i in range(3)
                       for g in [((c, 0.0, sn), (0.0, 1.0, 0.0), (-sn, 0.0, c))])
        self.assertAlmostEqual(B.torsion(alto, girado, relacion), 40.0, places=6)
        for a, b in zip(por(girado, (0.0, 1.0, 0.0)), frente):
            self.assertAlmostEqual(a, b, places=9)               # girado sobre sí mismo: sigue apuntando igual
        # con el brazo casi derecho no se sabe hacia dónde dobla: el eje es el del hombro sin girar, y de ahí pasa al del
        # plano del brazo sin brincar (de CODO_RECTO a CODO_DOBLADO). Derecho es hasta un poco más de lo que el codo ya
        # trae doblado en reposo (8.7 grados el actor alto), y a 18 grados ya manda el plano: así van los brazos en alto
        # del festejo, y con el eje a medio camino (cuando el plano mandaba desde 30) la mano del actor alto quedaba
        # girada de 62 a 67 grados respecto al hueso del antebrazo (139, escena 4; 117 antes de contar lo que el hombro
        # gira al subir). Con el plano desde 18, 7, que es lo que lleva con el codo bien doblado
        self.assertLess(B.CODO_RECTO, B.CODO_DOBLADO)
        self.assertGreaterEqual(B.CODO_RECTO, 9.5)
        self.assertLessEqual(B.CODO_DOBLADO, 18.0)
        self.assertGreaterEqual(B.CODO_DOBLADO - B.CODO_RECTO, 6.0)             # no de golpe
        neutro = B.sin_girar(brazo0, eje0, abajo, arriba)
        plano = M._girar(neutro, abajo, 70.0)                    # un brazo que dobla con el hombro girado 70 grados
        hacia = M._cruz(plano, abajo)
        antes = None
        for decimas in range(0, 601):
            grados = decimas / 10.0
            antebrazo = M._mas(tuple(x * math.cos(math.radians(grados)) for x in abajo), hacia, math.sin(math.radians(grados)))
            eje = B.eje_del_codo(neutro, abajo, antebrazo)
            gira = B.gira_el_hombro(neutro, eje, abajo)
            if grados <= B.CODO_RECTO:
                self.assertAlmostEqual(gira, 0.0, places=6, msg=grados)
            if grados >= B.CODO_DOBLADO:
                self.assertAlmostEqual(gira, 70.0, places=6, msg=grados)
            if antes is not None:
                self.assertGreaterEqual(gira, antes - 1e-9, grados)
                # ni un brinco: los 70 grados se reparten en el tramo, con vez y media su paso medio cuando más
                self.assertLess(gira - antes, 0.1 * 1.5 * 70.0 / (B.CODO_DOBLADO - B.CODO_RECTO) + 1e-6, grados)
            antes = gira
        # las reglas: el codo torcido, el hombro que gira más de lo que un hombro da y el que gira de golpe
        self.assertLessEqual(B.MAX_TORSION, 10.0)
        self.assertGreaterEqual(B.MAX_GIRO_HOMBRO, 95.0)         # manos arriba y mano a la panza son un cuarto de vuelta
        al_frente, de_lado = (0.0, -1.0, 0.0), (1.0, 0.0, 0.0)       # hacia dónde va el brazo y su eje del codo, vistos desde el pecho
        buena = [{"cuadro": f, "lado": lado, "flexion": 80.0, "torsion": 0.5 * s, "hombro": 30.0 * s + f,
                  "brazo": al_frente, "eje": M._girar(de_lado, al_frente, float(f))}
                 for f in range(1, 31) for lado, s in (("l", 1), ("r", -1))]
        self.assertEqual(B.revisar_codos(buena), [])
        torcida = [dict(q, torsion=-163.0 if q["cuadro"] == 14 and q["lado"] == "l" else q["torsion"]) for q in buena]
        fallas = B.revisar_codos(torcida)
        self.assertEqual([(f["regla"], f["lado"], f["cuadro"]) for f in fallas], [("CODO_TORCIDO", "l", 14)])
        self.assertAlmostEqual(fallas[0]["grados"], 163.0)
        girada = [dict(q, hombro=-150.0, eje=M._girar(q["eje"], q["brazo"], -139.0)) if q["cuadro"] >= 20 and q["lado"] == "r" else q
                  for q in buena]
        reglas = {(f["regla"], f["lado"]) for f in B.revisar_codos(girada)}
        self.assertIn(("HOMBRO_TORCIDO", "r"), reglas)
        self.assertIn(("HOMBRO_A_GIROS", "r"), reglas)           # 139 grados sobre sí mismo de un cuadro al siguiente
        self.assertNotIn(("HOMBRO_TORCIDO", "l"), reglas)
        derecho = [dict(q, flexion=4.0, hombro=-150.0) for q in buena]      # con el brazo derecho no se sabe hacia dónde dobla:
        self.assertEqual(B.revisar_codos(derecho), [])                      # lo que gira el hombro no se revisa
        self.assertIn(("HOMBRO_A_GIROS", "r"), {(f["regla"], f["lado"]) for f in B.revisar_codos([dict(q, flexion=4.0) for q in girada])})
        # y el giro del hombro se revisa desde que el codo se ve doblado (SE_VE_DOBLADO, 30 grados: con las lecturas de
        # ahí en adelante se fijó el límite), no desde que el plano manda
        self.assertGreaterEqual(B.SE_VE_DOBLADO, B.CODO_DOBLADO)
        self.assertEqual(B.SE_VE_DOBLADO, 30.0)
        apenas = [dict(q, flexion=B.SE_VE_DOBLADO - 1.0, hombro=-150.0) for q in buena]
        self.assertEqual(B.revisar_codos(apenas), [])
        self.assertIn(("HOMBRO_TORCIDO", "l"), {(f["regla"], f["lado"]) for f in B.revisar_codos([dict(q, flexion=B.SE_VE_DOBLADO) for q in apenas])})
        a_saltos = [dict(q, cuadro=q["cuadro"] * 12) for q in girada]       # en cuadros salteados no se mide el brinco
        self.assertNotIn("HOMBRO_A_GIROS", {f["regla"] for f in B.revisar_codos(a_saltos)})
        # las correcciones del modelo, ya con el codo de bisagra: encendidas cuando el codo va doblado y cuando el brazo cuelga
        lecturas = [{"cuadro": 10, "lado": "l", "flexion": 95.0, "codo": 0.9, "caida": 70.0, "hombro": None},
                    {"cuadro": 11, "lado": "r", "flexion": 20.0, "codo": 0.1, "caida": 8.0, "hombro": 0.8}]
        self.assertEqual(B.dormidas(lecturas), [])
        lecturas[0]["codo"], lecturas[1]["hombro"] = 0.0, 0.0
        self.assertEqual([(f["cuadro"], f["lado"], f["cual"]) for f in B.dormidas(lecturas)], [(10, "l", "codo"), (11, "r", "hombro")])
        lecturas[0]["codo"], lecturas[1]["hombro"] = None, None             # el actor que no trae esa corrección no falla
        self.assertEqual(B.dormidas(lecturas), [])
        # quien lo aplica: cada brazo que el laboratorio pone, y todos los del doblaje antes de medir nada sobre el cuerpo
        actuacion = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        pone = actuacion.split("\ndef _poner_brazo(")[1].split("\ndef ")[0]
        self.assertIn("_marcos(b, brazo, antebrazo, f)", pone)
        self.assertIn("_fija(act, hueso, f)", pone)
        self.assertIn('"rotation_quaternion"', actuacion.split("\ndef _fija(")[1].split("\ndef ")[0])
        self.assertIn("brazos_lab3d.sin_girar(", actuacion.split("\nclass _Bisagra:")[1].split("\ndef ")[0])
        marcos = actuacion.split("\ndef _marcos(")[1].split("\ndef ")[0]
        for clave in ("b.de_partida(brazo, f)", "brazos_lab3d.eje_del_codo(", "brazos_lab3d.marco(", "brazos_lab3d.sigue("):
            self.assertIn(clave, marcos)
        brazo = actuacion.split("\ndef _brazo(")[1].split("\ndef ")[0]
        self.assertIn("_poner_brazo(", brazo)
        self.assertNotIn("tuerce", brazo)                        # el antebrazo ya no carga parte del giro de la mano
        self.assertNotIn("act.apuntar(", brazo)
        self.assertIn("_poner_brazo(", actuacion.split("\ndef codos_de_bisagra(")[1].split("\ndef ")[0])
        mide = actuacion.split("\ndef medir_codos(")[1].split("\ndef ")[0]
        for clave in ("brazos_lab3d.torsion(", "brazos_lab3d.gira_el_hombro(", "brazos_lab3d.flexion("):
            self.assertIn(clave, mide)
        # que el brazo cuelga se mide contra el pecho, no contra el piso: quien nada va acostada, y el brazo que apunta al
        # fondo de la alberca va al frente de su cuerpo (110, escena 1: CORRECCION_DORMIDA avisaba en falso)
        bisagra = actuacion.split("\nclass _Bisagra:")[1].split("\ndef ")[0]
        self.assertIn("    def caida(", bisagra)
        self.assertIn("lleva @ ABAJO", bisagra.split("    def caida(")[1].split("    def ")[0])
        self.assertIn('"caida": b.caida(brazo)', mide)
        self.assertNotIn("matrix_world", mide)
        vestir = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertLess(vestir.index("A.despertar(act)"), vestir.index("A.codos_de_bisagra(act, cuadros)"))
        self.assertLess(vestir.index("A.codos_de_bisagra(act, cuadros)"), vestir.index("A.manos_del_muneco(act, p, cuadros)"))
        self.assertLess(vestir.index("A.pensativo(act, "), vestir.index("A.medir_codos(act, "))
        for clave in ("brazos_lab3d.revisar_codos(", "brazos_lab3d.dormidas(", "A.correcciones(act, "):
            self.assertIn(clave, vestir)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("CODO_TORCIDO", "HOMBRO_TORCIDO", "HOMBRO_A_GIROS", "brazos_lab3d.eje_del_codo", "actuacion_lab3d.codos_de_bisagra",
                      "del abajo de su pecho"):
            self.assertIn(clave, guia)

    def test_el_hombro_gira_hacia_afuera_al_subir_el_brazo(self):
        """Lista del 28 dic, 5 y 6. El censo del 30 dic, ya con el codo de bisagra, marcó HOMBRO_TORCIDO en el festejo del
        voleibol de playa (113, escena 1): de 148 a 159 grados con los brazos en alto, que es una pose natural. Fallaba el
        punto de partida: el hombro «sin girar» era el de los brazos en cruz llevado al brazo por el giro más corto, y un
        hombro de verdad gira hacia afuera al subir el brazo. Medido con los muñecos en 62 escenas de once deportes (11 739
        lecturas con el codo doblado): con el brazo abajo de la horizontal los codos doblan repartidos alrededor de ese
        punto (de −105 a 95 grados) y con el brazo arriba, más hacia afuera (la mediana, de 55 a 66 grados a cualquier
        altura, y hasta 160 con el brazo al frente); 106 lecturas de poses naturales pasaban de los 120 de la regla. Ese
        punto de partida es además el eje del codo de un brazo casi derecho: al actor alto el brazo en alto le giraba 96
        grados sobre sí mismo en 6 cuadros."""
        import math
        from sports import brazos_lab3d as B
        from sports import manos_lab3d as M

        def entre(a, b):
            return math.degrees(math.acos(max(-1.0, min(1.0, M._punto(M._uni(a), M._uni(b))))))

        ARRIBA = (0.0, 0.0, 1.0)
        # los brazos de los dos actores en reposo, vistos desde su pecho (medidos el 30 dic): en cruz, con el eje del codo
        # de arriba abajo (hacia abajo el del izquierdo y hacia arriba el del derecho)
        reposo = {("rain", "l"): ((1.0, 0.05, -0.05), (-0.05, -0.03, -1.0)), ("rain", "r"): ((-1.0, 0.05, -0.05), (-0.05, 0.03, 1.0)),
                  ("snow", "l"): ((0.99, 0.08, -0.07), (-0.06, -0.11, -0.99)), ("snow", "r"): ((-0.99, 0.08, -0.07), (-0.06, 0.11, 0.99))}
        reposo = {k: (M._uni(b), M._de_lado(e, M._uni(b))) for k, (b, e) in reposo.items()}
        # lo que gira: nada con el brazo en la horizontal o más abajo, todo desde YA_ARRIBA, y entre uno y otro sin brincar
        self.assertGreaterEqual(B.SUBE_GIRANDO, 60.0)
        self.assertLessEqual(B.SUBE_GIRANDO, 100.0)
        self.assertGreaterEqual(B.YA_ARRIBA, 0.3)
        self.assertLessEqual(B.YA_ARRIBA, 0.6)
        for sube in (-1.0, -0.3, 0.0):
            self.assertEqual(B.al_subir(sube), 0.0)
        for sube in (B.YA_ARRIBA, 0.8, 1.0):
            self.assertAlmostEqual(B.al_subir(sube), B.SUBE_GIRANDO, places=9)
        antes = 0.0
        for milesimas in range(0, 1001):
            ahora = B.al_subir(milesimas / 1000.0)
            self.assertGreaterEqual(ahora, antes)
            self.assertLess(ahora - antes, 0.5)                  # medio grado por milésima de altura cuando más
            antes = ahora
        for (quien, lado), (brazo0, eje0) in reposo.items():
            s = 1.0 if lado == "l" else -1.0                     # hacia qué lado sale ese brazo
            # en la horizontal, más abajo y en reposo no cambia nada: es el de los brazos en cruz
            for brazo in ((0.0, 0.0, -1.0), (0.6 * s, -0.5, -0.6), (s, 0.0, 0.0), (0.2 * s, -0.98, 0.0), brazo0):
                brazo = M._uni(brazo)
                for a, b in zip(B.sin_girar(brazo0, eje0, brazo, ARRIBA), B.desde_la_cruz(brazo0, eje0, brazo)):
                    self.assertAlmostEqual(a, b, places=9, msg=(quien, lado, brazo))
            for a, b in zip(B.sin_girar(brazo0, eje0, brazo0, ARRIBA), eje0):
                self.assertAlmostEqual(a, b, places=9)
            # arriba, gira SUBE_GIRANDO hacia afuera (la mano que con el brazo en cruz doblaba al frente, sube)
            for brazo in ((0.0, 0.0, 1.0), (0.5 * s, 0.0, 0.866), (0.2 * s, -0.6, 0.77)):
                brazo = M._uni(brazo)
                cruz, neutro = B.desde_la_cruz(brazo0, eje0, brazo), B.sin_girar(brazo0, eje0, brazo, ARRIBA)
                self.assertAlmostEqual(M._largo(neutro), 1.0, places=9)
                self.assertAlmostEqual(M._punto(neutro, brazo), 0.0, places=9)
                self.assertAlmostEqual(B.gira_el_hombro(cruz, neutro, brazo), -s * B.SUBE_GIRANDO, places=6, msg=(quien, lado, brazo))
            # el brazo derecho hacia arriba dobla hacia la cabeza, y el brazo en cruz con la mano arriba sigue siendo un
            # cuarto de vuelta hacia afuera
            vertical = B.sin_girar(brazo0, eje0, ARRIBA, ARRIBA)
            self.assertLess(entre(M._cruz(vertical, ARRIBA), (-s, 0.0, 0.0)), 20.0, (quien, lado))
            en_cruz = (s, 0.0, 0.0)
            neutro = B.sin_girar(brazo0, eje0, en_cruz, ARRIBA)
            self.assertAlmostEqual(B.gira_el_hombro(neutro, M._cruz(en_cruz, ARRIBA), en_cruz), -s * 90.0, delta=12.0)
        # lo que cuenta es la altura del brazo respecto al pecho: con el cuerpo inclinado da lo mismo, visto desde el pecho
        brazo0, eje0 = reposo[("snow", "l")]

        def inclina(v):
            return M._girar(M._girar(v, (1.0, 0.0, 0.0), 35.0), (0.0, 0.0, 1.0), 70.0)

        for brazo in (M._uni((0.3, -0.5, 0.8)), M._uni((0.5, -0.5, 0.2)), (0.0, 0.0, -1.0)):
            de_pie = B.sin_girar(brazo0, eje0, brazo, ARRIBA)
            inclinado = B.sin_girar(inclina(brazo0), inclina(eje0), inclina(brazo), inclina(ARRIBA))
            for a, b in zip(inclina(de_pie), inclinado):
                self.assertAlmostEqual(a, b, places=9)
        # el festejo del voleibol de playa (113, escena 1) como se midió con los dos actores: brazos al frente y arriba y
        # antebrazos casi a plomo. Desde los brazos en cruz pasaba de lo que da un hombro; contando lo que gira al subir, no
        festejo = [("rain", "l", (0.27, -0.69, 0.68), (0.36, -0.17, 0.92), -148.0), ("rain", "r", (-0.26, -0.65, 0.72), (-0.33, -0.17, 0.93), 149.0),
                   ("snow", "l", (0.28, -0.47, 0.83), (0.35, 0.04, 0.93), -159.0), ("snow", "r", (-0.27, -0.48, 0.84), (-0.34, 0.02, 0.94), 158.0)]
        serie, cruces = [], []
        for n, (quien, lado, brazo, antebrazo, medido) in enumerate(festejo, start=1):
            brazo0, eje0 = reposo[(quien, lado)]
            brazo, antebrazo = M._uni(brazo), M._uni(antebrazo)
            plano = M._uni(M._cruz(brazo, antebrazo))
            cruz = B.gira_el_hombro(B.desde_la_cruz(brazo0, eje0, brazo), plano, brazo)
            self.assertAlmostEqual(cruz, medido, delta=6.0)
            self.assertGreater(abs(cruz), B.MAX_GIRO_HOMBRO)     # el aviso falso
            hombro = B.gira_el_hombro(B.sin_girar(brazo0, eje0, brazo, ARRIBA), plano, brazo)
            self.assertAlmostEqual(hombro, cruz + (1.0 if lado == "l" else -1.0) * B.SUBE_GIRANDO, places=6)
            self.assertLess(abs(hombro), B.MAX_GIRO_HOMBRO - 30.0)
            serie.append({"cuadro": 10 * n, "lado": lado, "flexion": max(B.flexion(brazo, antebrazo), B.SE_VE_DOBLADO), "torsion": 0.0,
                          "hombro": hombro, "brazo": brazo, "eje": plano})
            cruces.append(cruz)
        self.assertEqual(B.revisar_codos(serie), [])
        self.assertEqual({f["regla"] for f in B.revisar_codos([dict(q, hombro=cruz) for q, cruz in zip(serie, cruces)])}, {"HOMBRO_TORCIDO"})
        # lo que un hombro no da se sigue marcando: el brazo en cruz con la mano atrás, el brazo colgando con la mano hacia
        # afuera y atrás, y el brazo en alto doblado al revés de como dobla
        brazo0, eje0 = reposo[("snow", "l")]
        en_alto = M._uni((0.3, -0.4, 0.87))
        natural = M._cruz(B.sin_girar(brazo0, eje0, en_alto, ARRIBA), en_alto)       # hacia donde dobla sin girar el hombro
        for brazo, antebrazo in (((1.0, 0.0, 0.0), (0.3, 1.0, 0.0)), ((0.0, 0.0, -1.0), (0.5, 0.8, -0.5)), (en_alto, M._mas(en_alto, natural, -1.0))):
            brazo, antebrazo = M._uni(brazo), M._uni(antebrazo)
            hombro = B.gira_el_hombro(B.sin_girar(brazo0, eje0, brazo, ARRIBA), M._cruz(brazo, antebrazo), brazo)
            lectura = {"cuadro": 1, "lado": "l", "flexion": B.flexion(brazo, antebrazo), "torsion": 0.0, "hombro": hombro,
                       "brazo": brazo, "eje": M._uni(M._cruz(brazo, antebrazo))}
            self.assertGreaterEqual(lectura["flexion"], B.SE_VE_DOBLADO)
            self.assertEqual([f["regla"] for f in B.revisar_codos([lectura])], ["HOMBRO_TORCIDO"], (brazo, antebrazo, hombro))
        # el brazo en alto y casi derecho (el actor alto en ese festejo: el codo a 30 grados en el cuadro 8 y a 18 del 14
        # en adelante). Con el eje a medio camino entre el punto de partida y el plano (el plano mandaba desde 30 grados
        # de flexión) y el punto de partida en los brazos en cruz, su eje del codo quedaba a 113 grados del plano en que
        # dobla (el codo doblaba de lado y hacia atrás) y del cuadro 8 al 14 el brazo giraba 96 grados sobre sí mismo.
        # Ahora el plano manda desde 18 grados: el eje va en el plano y el brazo solo gira lo que gira la jugada
        c8, c14 = ((0.28, -0.53, 0.8), (0.37, -0.04, 0.93)), ((0.35, -0.2, 0.92), (0.37, 0.11, 0.92))
        lecturas = []
        for brazo, antebrazo in (c8, c14):
            u, v = M._uni(brazo), M._uni(antebrazo)
            eje = B.eje_del_codo(B.sin_girar(brazo0, eje0, u, ARRIBA), u, v)
            lecturas.append((B.gira_el_hombro(B.desde_la_cruz(brazo0, eje0, u), eje, u), entre(eje, M._cruz(u, v))))
        self.assertAlmostEqual(B.flexion(*c14), 18.0, delta=0.5)
        self.assertLess(lecturas[0][1], 2.0)
        self.assertLess(lecturas[1][1], 2.0)
        self.assertLess(abs(lecturas[1][0] - lecturas[0][0]), 20.0)
        # y el brazo en alto derecho del todo (menos de CODO_RECTO), que no dice hacia dónde dobla, lleva el eje de quien
        # sube el brazo: a SUBE_GIRANDO de los brazos en cruz, no a 0
        u = M._uni(c14[0])
        recto = B.eje_del_codo(B.sin_girar(brazo0, eje0, u, ARRIBA), u, M._uni(M._mas(u, (0.0, 0.05, 0.0))))
        self.assertAlmostEqual(B.gira_el_hombro(B.desde_la_cruz(brazo0, eje0, u), recto, u), -B.SUBE_GIRANDO, places=6)
        # el giro de golpe (HOMBRO_A_GIROS) no se mide con «hombro», que cuenta desde un punto que cambia con la altura del
        # brazo: el brazo doblado que pasa de abajo a arriba de la horizontal sin girar sobre sí mismo no cuenta
        # (cómo se mide, en test_el_brazo_que_se_estira_conserva_el_giro_de_su_hombro)
        sube, eje = [], None
        for f, alto in enumerate((-0.3, -0.1, 0.1, 0.3, 0.5, 0.7), start=1):
            brazo = M._uni((0.6, -0.6, alto * math.hypot(0.6, 0.6) / math.sqrt(1.0 - alto * alto)))
            self.assertAlmostEqual(brazo[2], alto, places=9)
            eje = M._arco(sube[-1]["brazo"], brazo, eje) if sube else M._girar(B.sin_girar(brazo0, eje0, brazo, ARRIBA), brazo, -40.0)
            sube.append({"cuadro": f, "lado": "l", "flexion": 60.0, "torsion": 0.0, "brazo": brazo, "eje": eje,
                         "hombro": B.gira_el_hombro(B.sin_girar(brazo0, eje0, brazo, ARRIBA), eje, brazo)})
        self.assertGreater(max(abs(a["hombro"] - b["hombro"]) for a, b in zip(sube, sube[1:])), B.MAX_SALTO_HOMBRO)
        self.assertLess(max(abs(q["hombro"]) for q in sube), B.MAX_GIRO_HOMBRO)
        self.assertEqual(B.revisar_codos(sube), [])
        self.assertAlmostEqual(B.mayor_giro(sube), 0.0, places=6)
        # quien lo aplica: el arriba es el del pecho, y lo que gira el hombro se mide desde ese punto
        actuacion = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        bisagra = actuacion.split("\nclass _Bisagra:")[1].split("\ndef ")[0]
        for clave in ("brazos_lab3d.sin_girar(", "lleva @ ARRIBA"):
            self.assertIn(clave, bisagra)
        mide = actuacion.split("\ndef medir_codos(")[1].split("\ndef ")[0]
        self.assertIn("b.sin_girar(brazo)", mide)
        vestir = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("brazos_lab3d.mayor_giro(", vestir)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("SUBE_GIRANDO", "brazos_lab3d.al_subir", "brazos_lab3d.desde_la_cruz"):
            self.assertIn(clave, guia)

    def test_el_brazo_que_se_estira_conserva_el_giro_de_su_hombro(self):
        """Lista del 28 dic, 3, 5 y 153. Visto el 30 dic en el censo: en el tiro de básquetbol (120, escena 1) el actor alto
        sube los brazos con el codo doblado y al soltar el balón los estira (el codo pasa de 26 grados a 5 en un cuadro).
        Con el codo derecho el plano del brazo no existe y el eje del codo era el del hombro sin girar: en ese cuadro el
        brazo giraba 79 grados sobre sí mismo y así se quedaba el segundo que dura con los brazos en alto; en la brazada
        de natación (110, escena 1), 70. Un brazo de verdad que se estira conserva el giro que traía su hombro. Ahora el
        brazo derecho lleva el giro del cuadro más cercano en que el codo va doblado (antes o después, en toda la escena)
        y de uno a otro pasa poco a poco. Y el giro de un cuadro al siguiente se mide llevando el eje de antes al rumbo de
        ahora por el giro más corto: contado desde los brazos en cruz, el brazo que cruza por delante del pecho sin girar
        se leía girando de 66 a 125 grados."""
        import math
        from sports import brazos_lab3d as B
        from sports import manos_lab3d as M
        from sports import talla_lab3d as T

        ARRIBA = (0.0, 0.0, 1.0)
        brazo0 = M._uni((0.99, 0.08, -0.07))                     # el brazo izquierdo del actor alto en reposo, visto desde su pecho
        eje0 = M._de_lado((-0.06, -0.11, -0.99), brazo0)
        # --- lo que el brazo gira sobre sí mismo de un cuadro al siguiente
        u1 = M._uni((0.3, -0.5, 0.8))
        e1 = M._de_lado((1.0, 0.2, 0.0), u1)
        self.assertAlmostEqual(B.giro_entre(u1, e1, u1, e1), 0.0, places=6)
        self.assertAlmostEqual(B.giro_entre(u1, e1, u1, M._girar(e1, u1, 33.0)), 33.0, places=6)
        u2 = M._uni((0.1, -0.7, 0.7))
        self.assertAlmostEqual(B.giro_entre(u1, e1, u2, M._arco(u1, u2, e1)), 0.0, places=6)      # cambia de rumbo sin girar
        self.assertAlmostEqual(B.giro_entre(u1, e1, u2, M._girar(M._arco(u1, u2, e1), u2, -50.0)), -50.0, places=6)
        # el brazo que barre a la altura del hombro con el codo doblando hacia arriba no gira, por rápido que vaya
        for paso in (10.0, 40.0, 80.0):
            a, b = math.radians(20.0), math.radians(20.0 + paso)
            self.assertAlmostEqual(B.giro_entre((math.cos(a), -math.sin(a), 0.0), ARRIBA, (math.cos(b), -math.sin(b), 0.0), ARRIBA), 0.0, places=6)
        # contado desde los brazos en cruz, el brazo que cruza por delante del pecho sin girar se leía girando
        for desde, hasta, leia in (((-0.75, -0.6, 0.25), (-0.75, -0.6, -0.25), 90.0), ((-0.6, -0.75, 0.3), (-0.6, -0.75, -0.2), 66.0),
                                   ((-0.85, -0.45, 0.25), (-0.85, -0.45, -0.25), 125.0)):
            desde, hasta = M._uni(desde), M._uni(hasta)
            antes = M._uni(M._cruz(desde, (0.3, -0.2, 0.9)))
            ahora = M._arco(desde, hasta, antes)
            cruz = [B.gira_el_hombro(B.desde_la_cruz(brazo0, eje0, u), e, u) for u, e in ((desde, antes), (hasta, ahora))]
            self.assertAlmostEqual(abs((cruz[1] - cruz[0] + 180.0) % 360.0 - 180.0), leia, delta=2.0)
            self.assertAlmostEqual(B.giro_entre(desde, antes, hasta, ahora), 0.0, places=6)

        # --- las reglas, con esa medida y vaya el codo doblado o derecho
        def lectura(f, u, e, flexion=60.0, lado="l"):
            return {"cuadro": f, "lado": lado, "flexion": flexion, "torsion": 0.0, "hombro": 10.0, "brazo": u, "eje": e}

        quieto = [lectura(f, u1, e1) for f in range(1, 7)]
        self.assertEqual(B.revisar_codos(quieto), [])
        self.assertEqual(B.mayor_giro(quieto), 0.0)
        self.assertEqual(B.mayor_giro([]), 0.0)
        gira = [lectura(f, u1, M._girar(e1, u1, 70.0 if f >= 4 else 0.0)) for f in range(1, 7)]
        self.assertEqual([(x["regla"], x["lado"], x["cuadro"]) for x in B.revisar_codos(gira)], [("HOMBRO_A_GIROS", "l", 4)])
        self.assertAlmostEqual(B.revisar_codos(gira)[0]["grados"], 70.0, places=6)
        self.assertAlmostEqual(B.mayor_giro(gira), 70.0, places=6)
        derecho = [dict(q, flexion=5.0) for q in gira]           # antes solo se miraba con el codo doblado 30 grados o más
        self.assertEqual([(x["regla"], x["cuadro"]) for x in B.revisar_codos(derecho)], [("HOMBRO_A_GIROS", 4)])
        self.assertAlmostEqual(B.mayor_giro(derecho), 70.0, places=6)
        salteados = [dict(q, cuadro=3 * q["cuadro"]) for q in gira]                               # no son seguidos: no se sabe
        self.assertEqual(B.revisar_codos(salteados), [])
        self.assertEqual(B.mayor_giro(salteados), 0.0)
        poco = [lectura(f, u1, M._girar(e1, u1, 40.0 * f)) for f in range(1, 7)]                  # 40 grados por cuadro: pasa
        self.assertLess(40.0, B.MAX_SALTO_HOMBRO)
        self.assertEqual(B.revisar_codos(poco), [])
        self.assertAlmostEqual(B.mayor_giro(poco), 40.0, places=6)
        barre = [lectura(f, *((M._uni(d), M._arco(u1, M._uni(d), e1)))) for f, d in enumerate(((0.3, -0.5, 0.8), (0.0, -0.8, 0.6), (-0.3, -0.9, 0.2), (-0.5, -0.8, -0.3)), start=1)]
        self.assertEqual(B.revisar_codos(barre), [])                                              # barre rápido sin girar
        self.assertLess(B.mayor_giro(barre), 12.0)
        self.assertAlmostEqual(B.mayor_giro(gira + [dict(q, lado="r", eje=M._girar(q["eje"], q["brazo"], 20.0 * q["cuadro"])) for q in quieto]), 70.0, places=6)

        # --- el giro que conserva un brazo derecho: el del cuadro doblado más cercano
        self.assertEqual(B.recuerdo({}), {})
        self.assertEqual(B.recuerdo({1: None, 2: None}), {1: 0.0, 2: 0.0})                        # nunca dobla: el del hombro sin girar
        self.assertEqual(B.recuerdo({1: -60.0, 2: -70.0, 3: None, 4: None}), {1: -60.0, 2: -70.0, 3: -70.0, 4: -70.0})
        self.assertEqual(B.recuerdo({4: 35.0, 1: None, 3: 40.0, 2: None}), {1: 40.0, 2: 40.0, 3: 40.0, 4: 35.0})
        entre_dos = B.recuerdo({1: 0.0, 11: 90.0, **{f: None for f in range(2, 11)}})
        self.assertEqual(sorted(entre_dos), list(range(1, 12)))
        self.assertAlmostEqual(entre_dos[6], 45.0, places=6)
        for f in range(1, 11):
            self.assertGreaterEqual(entre_dos[f + 1], entre_dos[f])
            self.assertLess(entre_dos[f + 1] - entre_dos[f], 1.5 * 90.0 / 10.0 + 1e-9)           # poco a poco
        cruza = B.recuerdo({1: -110.0, 21: 110.0, **{f: None for f in range(2, 21)}})             # de un lado al otro pasa por el
        self.assertAlmostEqual(cruza[11], 0.0, places=6)                                          # hombro sin girar, no por la espalda
        self.assertLessEqual(max(abs(v) for v in cruza.values()), 110.0 + 1e-9)
        self.assertEqual(B.recuerdo({5: None, 10: 20.0, 20: None}), {5: 20.0, 10: 20.0, 20: 20.0})    # cuadros salteados

        # --- lo que el hombro va girado en un cuadro se lee del plano del brazo, si el codo dobla lo bastante para verse
        casi = M._uni(M._mas(u1, M._uni(M._cruz(u1, e1)), math.tan(math.radians(B.CODO_DOBLADO - 1.0))))
        self.assertIsNone(B.desvio(brazo0, eje0, u1, casi, ARRIBA))
        self.assertIsNone(B.desvio(brazo0, eje0, u1, u1, ARRIBA))
        doblado = M._uni(M._mas(u1, M._uni(M._cruz(u1, e1)), math.tan(math.radians(B.CODO_DOBLADO + 1.0))))
        esperado = B.gira_el_hombro(B.sin_girar(brazo0, eje0, u1, ARRIBA), M._cruz(u1, doblado), u1)
        self.assertAlmostEqual(B.desvio(brazo0, eje0, u1, doblado, ARRIBA), esperado, places=6)
        # y el punto de partida del brazo derecho es el del hombro sin girar, girado lo que recuerda
        neutro = B.sin_girar(brazo0, eje0, u1, ARRIBA)
        for grados in (-79.0, 0.0, 35.0, 120.0):
            eje = B.de_partida(neutro, u1, grados)
            self.assertAlmostEqual(M._largo(eje), 1.0, places=9)
            self.assertAlmostEqual(M._punto(eje, u1), 0.0, places=9)
            self.assertAlmostEqual(B.gira_el_hombro(neutro, eje, u1), grados, places=6)

        # --- el tiro de básquetbol como se midió con el actor alto (120, escena 1; brazo y antebrazo vistos desde el pecho)
        c26 = (M._uni((0.21, -0.40, 0.89)), M._uni((0.14, 0.34, 0.93)))
        c27 = (M._uni((0.21, -0.22, 0.95)), M._uni((0.15, 0.23, 0.96)))
        c28 = (M._uni((0.20, -0.01, 0.98)), M._uni((0.18, 0.08, 0.98)))
        self.assertAlmostEqual(B.flexion(*c27), 26.0, delta=1.0)
        self.assertLess(B.flexion(*c28), B.CODO_RECTO)
        eje27 = B.eje_del_codo(B.sin_girar(brazo0, eje0, c27[0], ARRIBA), *c27)
        como_estaba = B.eje_del_codo(B.sin_girar(brazo0, eje0, c28[0], ARRIBA), *c28)
        self.assertGreater(abs(B.giro_entre(c27[0], eje27, c28[0], como_estaba)), 70.0)           # el brazo giraba al estirarse
        rumbos = {26: c26, 27: c27, 28: c28, 29: c28, 30: c28}
        recuerda = B.recuerdo_de(rumbos, brazo0, eje0)
        self.assertEqual(sorted(recuerda), [26, 27, 28, 29, 30])
        self.assertAlmostEqual(recuerda[27], B.desvio(brazo0, eje0, *c27, ARRIBA), places=9)
        self.assertAlmostEqual(recuerda[27], -79.0, delta=3.0)
        for f in (28, 29, 30):
            self.assertAlmostEqual(recuerda[f], recuerda[27], places=9)
        ahora = B.eje_del_codo(B.de_partida(B.sin_girar(brazo0, eje0, c28[0], ARRIBA), c28[0], recuerda[28]), *c28)
        self.assertLess(abs(B.giro_entre(c27[0], eje27, c28[0], ahora)), 15.0)
        serie = [lectura(27, c27[0], eje27, B.flexion(*c27)), lectura(28, c28[0], como_estaba, B.flexion(*c28))]
        self.assertEqual([x["regla"] for x in B.revisar_codos(serie)], ["HOMBRO_A_GIROS"])        # la regla ya lo ve
        serie[1] = lectura(28, c28[0], ahora, B.flexion(*c28))
        self.assertEqual(B.revisar_codos(serie), [])

        # --- los rumbos del brazo de quien actúa, de toda la escena, salen de los giros del muñeco y de sus medidas
        giros = {f: (((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)), ((math.radians(-150.0), 0.0, 0.0), (math.radians(-60.0), 0.0, 0.0))) for f in (3, 4)}
        for quien in (T.CUERPO["rain"], T.CUERPO["snow"]):
            for k, lado in enumerate("lr"):
                suyos = M.rumbos_de_quien_actua(quien, giros, lado)
                self.assertEqual(sorted(suyos), [3, 4])
                alto, bajo = suyos[3]
                _, alto2, bajo2, _, _ = M._brazo_suyo(quien, lado, *giros[3][k])
                self.assertEqual((alto, bajo), (alto2, bajo2))
                self.assertAlmostEqual(M._largo(alto), 1.0, places=6)
                self.assertAlmostEqual(M._largo(bajo), 1.0, places=6)
            self.assertGreater(M._punto(M.rumbos_de_quien_actua(quien, giros, "l")[3][0], (0.0, 0.0, -1.0)), 0.9)      # el izquierdo cuelga
            self.assertGreater(B.flexion(*M.rumbos_de_quien_actua(quien, giros, "r")[3]), 45.0)                        # el derecho va doblado
        self.assertEqual(M.rumbos_de_quien_actua(T.CUERPO["snow"], {}, "l"), {})

        # --- quien lo aplica: al vestir se arma el recuerdo de toda la escena antes de poner ningún codo, y cada brazo
        # que el laboratorio pone parte de él
        actuacion = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        recordar = actuacion.split("\ndef recordar_codos(")[1].split("\ndef ")[0]
        for clave in ("brazos_lab3d.recuerdo_de(", "manos_lab3d.rumbos_de_quien_actua(", '"giros"'):
            self.assertIn(clave, recordar)
        bisagra = actuacion.split("\nclass _Bisagra:")[1].split("\ndef ")[0]
        self.assertIn("    def de_partida(", bisagra)
        self.assertIn("brazos_lab3d.de_partida(", bisagra.split("    def de_partida(")[1].split("    def ")[0])
        self.assertIn("self.sin_girar(brazo)", bisagra.split("    def de_partida(")[1].split("    def ")[0])
        marcos = actuacion.split("\ndef _marcos(")[1].split("\ndef ")[0]
        self.assertIn("b.de_partida(brazo, f)", marcos)
        self.assertNotIn("b.sin_girar(brazo)", marcos)
        self.assertIn("_marcos(b, brazo, antebrazo, f)", actuacion.split("\ndef _poner_brazo(")[1].split("\ndef ")[0])
        mide = actuacion.split("\ndef medir_codos(")[1].split("\ndef ")[0]
        for clave in ('"brazo"', '"eje"', "b.sin_girar(brazo)"):
            self.assertIn(clave, mide)
        self.assertNotIn('"cruz"', mide)
        vestir = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertLess(vestir.index("A.recordar_codos(act, p, cuerpo(p))"), vestir.index("A.codos_de_bisagra(act, cuadros)"))
        self.assertIn("brazos_lab3d.mayor_giro(", vestir)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("brazos_lab3d.recuerdo", "brazos_lab3d.giro_entre", "actuacion_lab3d.recordar_codos", "brazos_lab3d.desvio"):
            self.assertIn(clave, guia)

    def test_quien_nada_bracea_desde_su_propio_hombro(self):
        """Lista del 28 dic, 5, 153 y L21. Medido el 30 dic en el crol de la cola (110, escena 1): producción manda la muñeca
        de quien actúa a donde va la del muñeco, y a la nadadora, de brazo más corto y hombros más angostos, esa muñeca le
        queda fuera de su alcance casi toda la brazada. Nadaba con el brazo estirado y el codo trabado (5 grados donde el
        del muñeco dobla de 53 a 97) y, cuando la mano del muñeco por fin le quedaba a su alcance, el codo se le doblaba 50
        grados en un cuadro. Y como el giro que recuerda el hombro sale de los rumbos del muñeco, ese brazo estirado giraba
        sobre sí mismo hasta 66 grados en un cuadro (HOMBRO_A_GIROS). Los brazos de quien nada no van a ningún punto: van
        sueltos, con los rumbos del muñeco y desde su propio hombro, en los cuatro estilos."""
        import math
        from sports import brazos_lab3d as B
        from sports import manos_lab3d as M
        from sports import talla_lab3d as T

        quien = T.CUERPO["rain"]
        mide = quien["brazo"] + quien["antebrazo"]
        # los giros del brazo izquierdo del muñeco en cuatro cuadros de esa brazada: regresa por fuera del agua con el codo
        # arriba (8 y 12), entra (30) y jala por debajo del cuerpo (34)
        crol = {8: ((90.2, 0.0, -45.0), (-96.8, 0.0, 102.9)), 12: ((109.7, 0.0, -57.5), (-82.5, 0.0, 163.6)),
                30: ((124.8, 0.0, -95.6), (-88.7, 0.0, 121.4)), 34: ((53.3, 0.0, -120.7), (-90.3, 0.0, 75.5))}
        fuera = []
        for f, (hombro, codo) in crol.items():
            hombro, codo = tuple(math.radians(x) for x in hombro), tuple(math.radians(x) for x in codo)
            suyo, alto, bajo, muneca, del_muneco = M._brazo_suyo(quien, "l", hombro, codo)
            if M._largo(M._mas(del_muneco, suyo, -1.0)) > mide:                # a la muñeca del muñeco no llega: iba estirada
                fuera.append(f)
            self.assertGreater(B.flexion(alto, bajo), 80.0, f)                 # con sus rumbos dobla el codo como el muñeco
            self.assertLess(M._largo(M._mas(muneca, suyo, -1.0)), 0.8 * mide, f)
        self.assertEqual(fuera, [8, 12, 30])                                   # y en el jalón (34) le quedaba cerca: de ahí el golpe

        # --- pecho: al deslizar, las dos manos van juntas al frente, y ahí cada una iba a donde va la del muñeco (`van_juntas`):
        # a la nadadora la mano se le paraba en seco al llegar a lo que mide su brazo (12 y 21 mm de quiebre en un cuadro;
        # 154, escena 2, medido el 30 dic). Quien nada va siempre con sus rumbos; y como los suyos, desde unos hombros más
        # angostos, le cruzarían las manos, cada una se queda de su lado del centro del cuerpo
        desliza = {42: ((141.6, 0.0, -130.3), (-108.2, 0.0, -237.5)), 43: ((147.4, 0.0, -123.8), (-103.7, 0.0, -230.2)),
                   44: ((151.7, 0.0, -116.4), (-98.2, 0.0, -222.2)), 45: ((155.1, 0.0, -109.3), (-92.0, 0.0, -214.6)),
                   46: ((157.9, 0.0, -103.1), (-85.4, 0.0, -207.9))}
        mm = 1000.0 * 2.3 / T.escala("rain", 2.3)
        topa, suya = {}, {}
        for f, par in desliza.items():
            izq = tuple(tuple(math.radians(x) for x in e) for e in par)
            der = tuple((e[0], -e[1], -e[2]) for e in izq)                      # el otro brazo, su espejo
            self.assertTrue(M.van_juntas(quien, izq, der), f)
            suyo, _, _, muneca, del_muneco = M._brazo_suyo(quien, "l", *izq)
            va = M._mas(del_muneco, suyo, -1.0)
            topa[f] = M._mas(suyo, va, min(1.0, mide / M._largo(va)))
            self.assertLess(muneca[0], 0.01, f)                                 # con sus rumbos, una mano encima de la otra
            suya[f] = (muneca[0] + M.sin_cruzar(muneca[0]), muneca[1], muneca[2])
            self.assertGreaterEqual(suya[f][0], M.DE_SU_LADO - 1e-9, f)

        def quiebra(serie):
            return max(mm * math.dist([serie[f + 1][i] - 2 * serie[f][i] + serie[f - 1][i] for i in range(3)], (0, 0, 0)) for f in (43, 44, 45))
        self.assertGreater(quiebra(topa), 15.0)
        self.assertLess(quiebra(suya), 6.0)
        self.assertEqual(M.sin_cruzar(0.2), 0.0)                                # la mano que va de su lado no se corre
        corre = [x / 100.0 + M.sin_cruzar(x / 100.0) for x in range(-10, 30)]   # y la que viene hacia el centro frena poco a poco
        self.assertTrue(all(b >= a - 1e-9 for a, b in zip(corre, corre[1:])))
        self.assertLess(max(abs(a - 2 * b + c) for a, b, c in zip(corre, corre[1:], corre[2:])), 0.002)

        # --- quien lo aplica: los cuatro estilos posan con los brazos sueltos
        fuente = (ROOT / "sports" / "alberca_lab3d.py").read_text(encoding="utf-8")
        otro = fuente.split("\ndef _otro_estilo(")[1].split("\ndef ")[0]
        self.assertIn("suelto_l=True, suelto_r=True", otro)
        # mariposa: con el codo apuntando poco hacia la espalda, al sacar la mano del agua el brazo giraba sobre sí mismo 49 grados en
        # un cuadro (HOMBRO_A_GIROS; 154, escena 3); con 0.8 o más queda en 23 o menos en todo el ciclo (30 dic)
        self.assertGreaterEqual(float(otro.split('"mariposa": (sx, ')[1].split(",")[0]), 0.8)
        acciones = (ROOT / "sports" / "actuacion_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('getattr(muneco, "nada", False)', acciones.split("\ndef _libres(")[1].split("\ndef ")[0])
        self.assertIn("manos_lab3d.sin_cruzar(", acciones.split("\ndef con_sus_rumbos(")[1].split("\ndef ")[0])
        nadar = fuente.split("\ndef _nadar(")[1].split("\ndef nado(")[0]
        self.assertIn('a["suelto_l"] = a["suelto_r"] = True', nadar.split("def baja(")[1].split("p.pose = baja")[0])
        self.assertIn("p.nada = True", nadar.split("def plano(")[1].split("def baja(")[0])          # los cuatro estilos pasan por ahí
        # y la pose anotada respeta lo que dice la jugada aunque el brazo venga con sus giros (`eul_hombro`)
        anotada = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8").split("\ndef _pose_anotada(")[1].split("\ndef ")[0]
        self.assertIn('va = a.pop(f"suelto_{lado}", None)', anotada)
        self.assertIn("if va is None:", anotada)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("alberca_lab3d._nadar", "alberca_lab3d._otro_estilo", "codo trabado", "manos_lab3d.sin_cruzar"):
            self.assertIn(clave, guia)

    def test_la_mano_que_va_de_paso_rodea_la_cadera_sin_frenarse(self):
        """Lista del 28 dic, 114 («las manos parecen incrustarse parcialmente en la zona superior del pantalón»), en la carrera
        del tiro libre. Medido con los actores el 30 dic (082, escena 2): el brazo suelto cuelga a plomo de su hombro, a 19
        cm del centro del cuerpo, y para librar la cadera con el short la muñeca tiene que pasar a 25 o 26. `despegar` la
        saca cuadro por cuadro: la mano que viene de frente topaba con la cadera como con una pared (su avance se paraba
        en dos cuadros), luego la rodeaba, y su camino quebraba de 15 a 22 mm en un cuadro (MANO_A_BRINCOS). Ahora el
        brazo se abre desde antes y poco a poco, con lo que dicen los giros del muñeco de toda la escena, y la mano pasa por
        fuera. La que cuelga quieta se queda donde estaba: de esa se encarga `despegar`."""
        import math
        from sports import manos_lab3d as M
        from sports import talla_lab3d as T

        n, snow, rain = 6, T.CUERPO["snow"], T.CUERPO["rain"]
        mm = 1000.0 * 2.2 / T.escala("snow", 2.2)                               # de tamaños del muñeco a milímetros del actor
        r = math.radians

        def carrera(cuadros, medio=-3.0, vaiven=12.3, codo=-20.0, abre=3.0):   # los giros de los dos brazos, uno al revés del otro
            sale = {}
            for f in range(1, cuadros + 1):
                va = vaiven * math.cos(2 * math.pi * f / 34)
                sale[f] = (((r(medio + va), r(abre), 0.0), (r(codo), 0.0, 0.0)), ((r(medio - va), r(-abre), 0.0), (r(codo), 0.0, 0.0)))
            return sale

        def falta(quien, giros, lado):
            return {f: M.por_la_cadera(quien, lado, *par[0 if lado == "l" else 1]) for f, par in giros.items()}

        def quiebra(serie):
            return max(abs(serie[f + 1] - 2 * serie[f] + serie[f - 1]) for f in serie if f - 1 in serie and f + 1 in serie)

        # --- el tiro libre: la mano entra de golpe en lo que ocupa la cadera; abierta desde antes, pasa por fuera y no se frena
        giros = carrera(102)
        pide, abre = falta(snow, giros, "l"), M.libra_la_cadera(snow, giros, "l", n)
        self.assertEqual(set(abre), set(giros))
        self.assertGreater(max(pide.values()) * mm, 50.0)                       # al centro de la cadera le faltan de 5 a 6 cm
        self.assertGreater(quiebra(pide) * mm, 15.0)
        self.assertLess(quiebra(abre) * mm, 4.0)
        for f in giros:
            self.assertGreaterEqual(abre[f] + 1e-9, pide[f], f)                 # nunca abre menos de lo que hace falta
        self.assertLess(max(abre.values()) * mm, 75.0)                          # y no manda el brazo en cruz
        self.assertLess(min(abre.values()), 0.5 * max(abre.values()))           # al frente, donde no hay cadera, el brazo vuelve
        # el otro brazo, igual del otro lado: medio paso después
        otro = M.libra_la_cadera(snow, giros, "r", n)
        for f in range(30, 60):
            self.assertAlmostEqual(otro[f + 17], abre[f], places=6)
        # la actriz, de cadera más angosta, también la rodea; y en su medida
        suya = M.libra_la_cadera(rain, giros, "l", n)
        self.assertGreater(max(suya.values()), 0.0)
        for f in giros:
            self.assertGreaterEqual(suya[f] + 1e-9, falta(rain, giros, "l")[f], f)

        # --- la que cuelga quieta, o se mece al respirar, no cambia: ahí manda `despegar`
        for vaiven in (0.0, 1.5):
            self.assertEqual(max(M.libra_la_cadera(snow, carrera(90, vaiven=vaiven), "l", n).values()), 0.0, vaiven)
        # ni la de quien corre con el codo doblado: su mano pasa arriba de la cadera
        self.assertEqual(max(M.libra_la_cadera(snow, carrera(90, medio=0.0, vaiven=25.0, codo=-90.0), "l", n).values()), 0.0)
        # ni la que baja a colgar: de esa se encarga `al_ir_a_colgar`, que ya la aparta desde antes
        baja = {f: (((r(-70.0 * max(0.0, 1 - f / 30)), 0.0, 0.0), (r(-12.0), 0.0, 0.0)),) * 2 for f in range(1, 91)}
        self.assertGreater(max(M.libra_la_cadera(snow, baja, "l", n).values()), 0.0)
        self.assertEqual(max(M.libra_la_cadera(snow, baja, "l", n, set(range(1, 31))).values()), 0.0)
        self.assertEqual(M.libra_la_cadera(snow, {}, "l", n), {})
        # una escena con cuadros sin posar (la jugada que sigue empieza después) no se rompe
        con_huecos = {f: g for f, g in giros.items() if not 40 <= f < 50}
        self.assertEqual(set(M.libra_la_cadera(snow, con_huecos, "l", n)), set(con_huecos))

        # --- quien lo aplica: el brazo suelto, entero y desde su hombro, antes de poner la mano
        rumbos = (ROOT / "sports" / "actuacion_lab3d.py").read_text(encoding="utf-8").split("\ndef con_sus_rumbos(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.libra_la_cadera(", rumbos)
        self.assertIn('getattr(muneco, "a_colgar", {})', rumbos)
        self.assertLess(rumbos.index("manos_lab3d.libra_la_cadera("), rumbos.index("_brazo(act, lado, muneca, polo, como_va, f)"))
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("manos_lab3d.libra_la_cadera", guia)

    def test_el_balon_a_dos_manos_cabe_en_la_muneca(self):
        """Lista del 28 dic, 147 («las muñecas presentan cambios angulares poco naturales», con el balón en las dos manos) y
        4. El control del 29 dic lo midió en las 22 escenas de quien sostiene un balón: MUNECA_DESVIADA, de 47 a 58 grados
        de más en el muñeco, y con los actores la muñeca hacia el dorso de 60 a 85 grados y de 35 a 78 hacia el pulgar. Las
        manos iban planas a los costados del balón con los dedos hacia arriba y el antebrazo llegaba de lado, con los codos
        abiertos. Era un solo agarre para todos; ahora se escoge con las medidas de quien actúa (cada quien tiene el hombro
        y el brazo de otro tamaño), entre los que una muñeca sí da, para cada balón y para lo que dura la escena."""
        from sports import manos_lab3d as M
        cuerpos, grandes = _cuerpos(), _constantes("escena_lab3d.py", "GRANDES")[0]
        r_balon, = _constantes("futbol_lab3d.py", "R_BALON")
        s = 2.3                                                    # el tamaño de quien presenta (`_presenta`)
        # el brazo: el codo queda a lo que miden el brazo y el antebrazo, del lado que se le pide; si no alcanza, se estira
        # hasta donde el muñeco de producción (`_brazo_hacia`)
        codo, llega, falta = M.codo_de((0.0, 0.0, 0.0), (0.0, -0.4, 0.0), 0.25, 0.25, (0.0, 0.0, -1.0))
        self.assertEqual(tuple(round(v, 6) for v in codo), (0.0, -0.2, -0.15))
        self.assertEqual((tuple(round(v, 6) for v in llega), round(falta, 6)), ((0.0, -0.4, 0.0), 0.0))
        codo, llega, falta = M.codo_de((0.0, 0.0, 0.0), (0.0, -0.6, 0.0), 0.25, 0.25, (1.0, 0.0, 0.0))
        self.assertAlmostEqual(falta, 0.6 - 0.5 * M.ALCANCE, places=9)
        self.assertAlmostEqual(-llega[1], 0.5 * M.ALCANCE, places=9)
        self.assertGreater(codo[0], 0.0)
        muneco = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8")
        self.assertIn(f"largo = max(abs(l1 - l2) + 1e-4, min(linea.length, (l1 + l2) * {M.ALCANCE}))", muneco)
        # la mano en el balón: la palma en su costado y los dedos hacia el frente, pegados a él
        self.assertEqual(M.mano_en_balon("l", 0.0, 0.0), ((1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))
        self.assertEqual(M.mano_en_balon("r", 0.0, 0.0), ((-1.0, 0.0, 0.0), (0.0, -1.0, 0.0)))
        palma, dedos = M.mano_en_balon("l", 20.0, 30.0)
        self.assertAlmostEqual(palma[2], -math.sin(math.radians(20)), places=9)             # abajo del ecuador: lo acuna
        self.assertAlmostEqual(sum(a * b for a, b in zip(palma, dedos)), 0.0, places=9)
        self.assertAlmostEqual(dedos[2], math.sin(math.radians(30)) * math.cos(math.radians(20)), places=9)
        self.assertLess(dedos[1], 0.0)
        # el balón de quien lo enseña: a la altura del pecho, lo adelanta hacia la cámara y lo regresa, y lo mece
        radio = grandes["balon"] / s
        c0, g0 = M.balon_al_pecho(0.0, radio, 5.3)
        self.assertEqual(tuple(round(v, 6) for v in c0), (0.0, round(-(0.22 + radio), 6), 0.315))
        self.assertLess(M.balon_al_pecho(1.6, radio, 5.3)[0][1], c0[1] - 0.06)
        self.assertGreater(M.balon_al_pecho(2.6, radio, 5.3)[0][1], c0[1] - 0.03)
        for a in range(3):
            for b in range(3):
                self.assertAlmostEqual(sum(g0[a][k] * g0[b][k] for k in range(3)), 1.0 if a == b else 0.0, places=9)
        self.assertNotEqual(g0, ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)))
        # el agarre de antes, uno para todos (con el codo hacia donde iba): lo que le pedía a cada quien
        viejo = {"l": ((0.96, 0.18, -0.2), (0.0, -0.7, 0.7)), "r": ((-0.96, 0.18, -0.2), (0.0, -0.7, 0.7))}
        for nombre, quien in cuerpos.items():
            antes = 0.0
            for k in range(0, 160, 3):
                centro, giro = M.balon_al_pecho(k / 30, radio, 5.3)
                for lado, sx in (("l", 1), ("r", -1)):
                    m = M.al_sostener(quien, lado, centro, giro, radio, viejo[lado], (sx * 1.0, 0.25, -0.45))
                    antes = max(antes, M.sobra(m["flexion"], m["desvio"]))
            self.assertGreater(antes, 25.0, nombre)
        # el de ahora: para cada quien, cada balón de dos manos y lo que dure la escena, en todos los cuadros
        for nombre, quien in cuerpos.items():
            for radio_mundo in sorted({*grandes.values(), r_balon}):
                for dura in (2.4, 3.6, 5.3, 6.6):
                    radio = radio_mundo / s
                    pasos = [M.balon_al_pecho(k / 30, radio, dura) for k in range(int(dura * 30) + 1)]
                    asi = M.sostener_balon(quien, pasos, radio)
                    caso = (nombre, radio_mundo, dura)
                    # quien tiene la mano y el antebrazo más largos lo lleva un poco más lejos del pecho: si no, el antebrazo
                    # no cabe entre el balón y su cuerpo
                    self.assertIn(asi["adelanta"], M.ADELANTA, caso)
                    self.assertLessEqual(max(M.ADELANTA), 0.08)
                    pasos = [((c[0], c[1] - asi["adelanta"], c[2]), giro) for c, giro in pasos]
                    for k, (centro, giro) in enumerate(pasos):                                    # despegado del pecho (148)
                        self.assertGreaterEqual(M.claro_al_pecho(centro, radio), M.DESPEGADO, (*caso, k))
                    for lado, sx in (("l", 1), ("r", -1)):
                        palma, dedos = asi["manos"][lado]
                        self.assertGreater(sx * palma[0], math.cos(math.radians(35)), caso)      # en el costado: ni debajo ni detrás
                        self.assertLess(dedos[1], -0.5, caso)                                     # los dedos, hacia el frente
                        serie = []
                        for k, (centro, giro) in enumerate(pasos):
                            m = M.al_sostener(quien, lado, centro, giro, radio, asi["manos"][lado], asi["polos"][lado])
                            self.assertLessEqual(M.sobra(m["flexion"], m["desvio"], M.SOSTIENE), M.HOLGURA, (*caso, lado, k))
                            self.assertEqual(m["falta"], 0.0, (*caso, lado, k))                   # la mano llega al balón
                            self.assertLess(m["codo"][2], quien["hombro"][2] - 0.05, (*caso, lado, k))      # el codo, abajo del hombro
                            self.assertLessEqual(m["hondo"], -M.ROZA, (*caso, lado, k))            # y el antebrazo, sin tocar el tronco
                            hombro = (sx * quien["hombro"][0], quien["hombro"][1], quien["hombro"][2])
                            self.assertLess(_angulo(hombro, m["codo"], m["muneca"]), 155.0, (*caso, lado, k))   # el codo, doblado: no un tubo (L61)
                            serie.append((k, m["flexion"], m["desvio"], m["giro"]))
                        self.assertEqual(M.revisar_munecas(serie), [], (*caso, lado))
                    (pl, dl), (pr, dr) = asi["manos"]["l"], asi["manos"]["r"]
                    self.assertEqual((pl[0], pl[1], pl[2], dl[0], dl[1], dl[2]), (-pr[0], pr[1], pr[2], -dr[0], dr[1], dr[2]), caso)     # las dos, iguales
                    self.assertEqual(asi["polos"]["l"][0], -asi["polos"]["r"][0], caso)
        for nombre in ("flexion", "extension", "radial", "cubital"):                              # sostener es más cómodo que el tope
            self.assertLess(M.SOSTIENE[nombre], M.MUNECA[nombre])
        # quien sostiene el balón usa ese agarre, con las medidas de quien lo actúa, y el agarre único ya no existe
        actuacion = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        sostener = actuacion.split("\ndef sostener(")[1].split("\ndef ")[0]
        for clave in ("manos_lab3d.balon_al_pecho(", "manos_lab3d.sostener_balon(quien, ", "manos_lab3d.al_sostener(quien, ", '"polos": ', '["adelanta"]'):
            self.assertIn(clave, sostener)
        self.assertNotIn("DOS_MANOS", actuacion)
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        llamadas = [linea for linea in escena.splitlines() if "A.sostener(" in linea]
        self.assertEqual(len(llamadas), 3)
        for linea in llamadas:
            self.assertIn("cuerpo(p))", linea)
        # y el control mide lo que ese agarre le pide a quien lo va a actuar (con el muñeco, sus propios brazos)
        control = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.al_sostener(cuerpo(p), ", control)
        self.assertIn("SOSTIENE", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_el_balon_bajo_el_brazo_no_le_dobla_la_muneca_a_quien_lo_lleva(self):
        """Lista del 28 dic, 59 y 4 (la muñeca de quien señala). El control del 30 dic, ya con la talla nueva de los actores,
        marcó MUNECA_DOBLADA en 139, escenas 0 y 2: quien señala lleva su balón bajo el otro brazo con un agarre fijo, el
        mismo para todos, hecho a la medida del muñeco. A Rain, de brazo más corto, le pedía doblar esa muñeca 41 grados
        con el balón de básquetbol y de 34 a 36 con los otros dos, sin que nada avisara (visto de cerca: la mano quebrada
        hacia adentro). Ahora la mano se recorre hacia atrás sobre el balón hasta donde alcanza quien lo lleva."""
        from sports import manos_lab3d as M
        cuerpos, grandes = _cuerpos(), _constantes("escena_lab3d.py", "GRANDES")[0]
        s = 2.3                                                    # el tamaño de quien presenta (`_presenta`)
        quieto = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
        basquet = grandes["balon_basquet"] / s
        # el balón: apoyado en la cadera del lado que se pide, visto desde el torso y en tamaños del personaje
        self.assertEqual(M.balon_al_costado("l", basquet), (0.165 + basquet * 0.97, -0.05, 0.11))
        self.assertEqual(M.balon_al_costado("r", basquet), (-(0.165 + basquet * 0.97), -0.05, 0.11))
        # el agarre de siempre: la palma por fuera del balón, los dedos al frente y hacia abajo, y el codo afuera y atrás
        self.assertEqual(M.AL_COSTADO, ((0.8, -0.3, 0.22), (0.1, -0.75, -0.6)))
        self.assertEqual(M.CODOS_AL_COSTADO[0], (0.9, 0.9, -0.1))
        self.assertEqual(M.RODEA[0], 0.0)
        self.assertEqual(sorted(M.RODEA), list(M.RODEA))
        self.assertLessEqual(max(M.RODEA), 60.0)                    # más atrás la mano ya no aprieta el balón contra la cadera
        mano, polo = M.mano_al_costado("r", 0.0), M.CODOS_AL_COSTADO[0]
        self.assertEqual(tuple(round(v, 9) for v in mano[0]), tuple(round(v, 9) for v in M._uni((-0.8, -0.3, 0.22))))
        self.assertAlmostEqual(M._punto(mano[0], mano[1]), 0.0, places=9)          # los dedos, acostados en el balón
        rodea = M.mano_al_costado("l", 45.0)
        self.assertGreater(rodea[0][1], M.mano_al_costado("l", 0.0)[0][1] + 0.5)  # la palma, más atrás (+y)
        self.assertAlmostEqual(rodea[0][2], M.mano_al_costado("l", 0.0)[0][2], places=9)      # y a la misma altura
        self.assertEqual(tuple(round(v, 9) for v in M.mano_al_costado("r", 45.0)[0]), tuple(round(v * k, 9) for v, k in zip(rodea[0], (-1, 1, 1))))
        # el antebrazo fuera del balón: de su eje a la cáscara
        self.assertAlmostEqual(M.claro_del_antebrazo((0.0, 0.0, 0.0), 0.1, (0.15, -0.2, 0.0), (0.15, 0.2, 0.0)), 0.05, places=9)
        self.assertAlmostEqual(M.claro_del_antebrazo((0.0, 0.0, 0.0), 0.1, (0.05, -0.2, 0.0), (0.05, 0.2, 0.0)), -0.05, places=9)
        self.assertAlmostEqual(M.claro_del_antebrazo((0.0, 0.0, 0.0), 0.1, (0.0, 0.3, 0.0), (0.0, 0.2, 0.0)), 0.1, places=9)
        # lo que el agarre de siempre le pedía a cada quien: al muñeco y al actor alto les queda cómodo; a Rain, no
        antes = {}
        for nombre, quien in cuerpos.items():
            for radio_mundo in sorted(set(grandes.values())):
                radio = radio_mundo / s
                m = M.al_sostener(quien, "r", M.balon_al_costado("r", radio), quieto, radio, M.mano_al_costado("r", 0.0), (-polo[0], polo[1], polo[2]))
                antes[nombre, radio_mundo] = m
        self.assertGreater(M.sobra(antes["rain", grandes["balon_basquet"]]["flexion"], antes["rain", grandes["balon_basquet"]]["desvio"]), M.HOLGURA)
        for radio_mundo in sorted(set(grandes.values())):
            self.assertGreater(antes["rain", radio_mundo]["flexion"], 34.0, radio_mundo)
            for nombre in (None, "snow"):
                m = antes[nombre, radio_mundo]
                self.assertEqual(M.sobra(m["flexion"], m["desvio"], M.SOSTIENE), 0.0, (nombre, radio_mundo))
        # el de ahora, para cada quien y cada balón grande, de los dos lados
        for nombre, quien in cuerpos.items():
            for radio_mundo in sorted(set(grandes.values())):
                radio = radio_mundo / s
                asi = {lado: M.sostener_al_costado(quien, lado, radio) for lado in "lr"}
                for lado, sx in (("l", 1), ("r", -1)):
                    caso = (nombre, radio_mundo, lado)
                    centro = M.balon_al_costado(lado, radio)
                    palma, dedos = asi[lado]["mano"]
                    self.assertIn(asi[lado]["rodea"], M.RODEA, caso)
                    self.assertEqual(asi[lado]["mano"], M.mano_al_costado(lado, asi[lado]["rodea"]), caso)
                    self.assertIn((sx * asi[lado]["polo"][0], *asi[lado]["polo"][1:]), M.CODOS_AL_COSTADO, caso)
                    m = M.al_sostener(quien, lado, centro, quieto, radio, asi[lado]["mano"], asi[lado]["polo"])
                    self.assertEqual(M.sobra(m["flexion"], m["desvio"], M.SOSTIENE), 0.0, caso)       # la muñeca, cómoda
                    self.assertLessEqual(abs(m["giro"]), M.GIRO_COMODO, caso)                          # y el antebrazo
                    self.assertEqual(M.revisar_munecas([(1, m["flexion"], m["desvio"], m["giro"])]), [], caso)
                    self.assertEqual(m["falta"], 0.0, caso)                                            # la mano llega
                    self.assertLessEqual(m["hondo"], -M.ROZA, caso)                                    # el antebrazo no toca el tronco
                    self.assertLess(m["codo"][2], quien["hombro"][2] - 0.03, caso)                     # el codo, abajo del hombro
                    self.assertGreaterEqual(M.claro_del_antebrazo(centro, radio, m["codo"], m["muneca"]), M.ANTEBRAZO, caso)
                    # la mano lo aprieta por fuera, contra la cadera, con los dedos hacia el frente y hacia abajo
                    self.assertGreater(sx * palma[0], math.cos(math.radians(40)), caso)
                    self.assertLess(dedos[1], -0.3, caso)
                    self.assertLess(dedos[2], -0.3, caso)
                (pl, dl), (pr, dr) = asi["l"]["mano"], asi["r"]["mano"]                                 # los dos lados, iguales
                self.assertEqual(tuple(round(v, 9) for v in pl + dl), tuple(round(v * k, 9) for v, k in zip(pr + dr, (-1, 1, 1) * 2)), (nombre, radio_mundo))
                self.assertEqual(asi["l"]["polo"][0], -asi["r"]["polo"][0], (nombre, radio_mundo))
        # a quien el agarre de siempre ya le quedaba cómodo lo conserva (el muñeco y el actor alto se ven como se veían)
        for nombre in (None, "snow"):
            for radio_mundo in sorted(set(grandes.values())):
                asi = M.sostener_al_costado(cuerpos[nombre], "l", radio_mundo / s)
                self.assertEqual((asi["rodea"], asi["polo"]), (0.0, M.CODOS_AL_COSTADO[0]), (nombre, radio_mundo))
        # y a Rain la mano se le recorre hacia atrás: lo menos que haga falta
        for radio_mundo in sorted(set(grandes.values())):
            asi = M.sostener_al_costado(cuerpos["rain"], "l", radio_mundo / s)
            self.assertGreater(asi["rodea"], 0.0, radio_mundo)
            for menos in (a for a in M.RODEA if a < asi["rodea"]):
                for polo_ in M.CODOS_AL_COSTADO:
                    m = M.al_sostener(cuerpos["rain"], "l", M.balon_al_costado("l", radio_mundo / s), quieto, radio_mundo / s, M.mano_al_costado("l", menos), polo_)
                    self.assertFalse(M.comodo_al_costado(m, M.balon_al_costado("l", radio_mundo / s), radio_mundo / s), (radio_mundo, menos, polo_))
        # quien lo lleva usa ese agarre, con las medidas de quien lo actúa, y el agarre único ya no está escrito en la jugada
        actuacion = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        al_costado = actuacion.split("\ndef al_costado(")[1].split("\ndef ")[0]
        for clave in ("manos_lab3d.balon_al_costado(lado, radio / s)", "manos_lab3d.sostener_al_costado(quien, lado, radio / s)", '"manos": {lado: asi["mano"]}', '"polos": {lado: asi["polo"]}'):
            self.assertIn(clave, al_costado)
        self.assertNotIn("0.22), (sx * 0.1", actuacion)
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        llamadas = [linea for linea in escena.splitlines() if "A.al_costado(" in linea]
        self.assertEqual(len(llamadas), 1)
        self.assertIn("A.al_costado(p, 1, frames, otro, radio, cuerpo(p))", llamadas[0])
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("manos_lab3d.sostener_al_costado", "bajo el brazo"):
            self.assertIn(clave, calidad)

    def test_el_manubrio_cabe_en_la_muneca(self):
        """Lista del 28 dic, 4, y control del 29 dic: ANTEBRAZO_TORCIDO en los ciclistas y MUNECA_DESVIADA en quien guía la
        moto. Las manos iban sobre el manubrio con los dedos levantados 25 grados y el codo hacia el mismo lado, igual para
        todos: con las medidas de quien actúa, la muñeca quedaba de 58 a 67 grados hacia el dorso. Ahora cada quien lo
        empuña con la palma encima y el codo donde su muñeca y su antebrazo quedan dentro de lo que dan."""
        from sports import manos_lab3d as M
        cuerpos = _cuerpos()
        mango, escala = _constantes("ciclismo_lab3d.py", "MANGO", "ESCALA")
        radio = mango / escala

        def visto(espalda: float) -> tuple:
            """Los ejes del manubrio (al frente, a lo largo y arriba) vistos desde el torso agachado `espalda` grados."""
            c, s = math.cos(math.radians(espalda)), math.sin(math.radians(espalda))
            columnas = ((0.0, -c, s), (1.0, 0.0, 0.0), (0.0, s, c))
            return tuple(tuple(columnas[j][i] for j in range(3)) for i in range(3))

        # la mano sobre el manubrio: la palma arriba y los dedos al frente; `atras` la recorre hacia quien maneja
        self.assertEqual(M.mano_en_barra(0.0), ((0.0, 0.0, 1.0), (1.0, 0.0, 0.0)))
        palma, dedos = M.mano_en_barra(25.0)
        self.assertEqual(tuple(round(v, 2) for v in palma + dedos), (-0.42, 0.0, 0.91, 0.91, 0.0, 0.42))       # el agarre de antes
        # dónde queda el manubrio visto desde el torso de cada quien, medido en la escena de la moto guía el 29 dic: el
        # ciclista va agachado 64 grados y quien guía la moto, 21
        casos = {"ciclista": ((0.200, -0.437, 0.543), 64.0), "guia": ((0.280, -0.417, 0.310), 21.0)}
        vaiven = ((0.0, 0.0, 0.0), (0.005, 0.005, 0.002), (-0.006, -0.007, -0.003))
        for nombre, quien in cuerpos.items():
            centro, espalda = casos["ciclista"]
            antes = max(M.sobra(m["flexion"], m["desvio"]) for lado, sx in (("l", 1), ("r", -1))
                        for m in [M.al_sostener(quien, lado, (sx * centro[0], centro[1], centro[2]), visto(espalda), radio, M.mano_en_barra(25.0), (sx * 0.55, 0.35, -0.75))])
            self.assertGreater(antes, 5.0, nombre)
            for caso, (centro, espalda) in casos.items():
                pasos = {lado: [((sx * centro[0] + dx, centro[1] + dy, centro[2] + dz), visto(espalda)) for dx, dy, dz in vaiven] for lado, sx in (("l", 1), ("r", -1))}
                asi = M.en_la_barra(quien, pasos, radio)
                for lado in "lr":
                    for k, (c, rota) in enumerate(pasos[lado]):
                        m = M.al_sostener(quien, lado, c, rota, radio, asi["manos"][lado], asi["polos"][lado])
                        self.assertLessEqual(M.sobra(m["flexion"], m["desvio"], M.EMPUNA), M.HOLGURA, (nombre, caso, lado, k))
                        self.assertLessEqual(M.sobra_giro(m["giro"]), M.HOLGURA, (nombre, caso, lado, k))
                        self.assertEqual(m["falta"], 0.0, (nombre, caso, lado, k))
                self.assertEqual(asi["manos"]["l"], asi["manos"]["r"], (nombre, caso))          # las dos manos, iguales
                self.assertEqual(asi["polos"]["l"][0], -asi["polos"]["r"][0], (nombre, caso))
                self.assertGreater(asi["manos"]["l"][0][2], math.cos(math.radians(30)), (nombre, caso))     # la palma, encima del manubrio
        ciclismo = (ROOT / "sports/ciclismo_lab3d.py").read_text(encoding="utf-8")
        punos = ciclismo.split("\ndef _punos(")[1].split("\ndef ")[0]
        for clave in ("manos_lab3d.en_la_barra(cuerpo(p), ", '"polos": ', "p.torso.matrix_world"):
            self.assertIn(clave, punos)
        self.assertNotIn("(-0.42, 0, 0.9)", ciclismo)                                             # el agarre único ya no existe
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("C.cuerpo = cuerpo", escena)
        self.assertIn("en_la_barra", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_quien_lanza_no_pliega_el_codo_ni_tuerce_el_antebrazo(self):
        """Control del 29 dic en el pitcher (ANTEBRAZO_TORCIDO, MUNECA_DESVIADA y MUNECA_A_SALTOS; lista del 28 dic, 4 y 5).
        Al llevar la pelota atrás la mano pasaba pegada al hombro: el codo se cerraba a 16 grados y en ese cuadro el brazo
        daba la vuelta. La palma se orientaba con rumbos del mundo (al frente, hacia adentro), sin contar con lo que gira un
        antebrazo: en la espera quedaba 56 grados más girado de lo que da, y medido con la actriz la muñeca se le iba 100
        grados de más. Ahora la mano sube por delante del hombro hasta junto a la cabeza, y la pelota va en la mano."""
        from sports import manos_lab3d as M
        cuerpos = _cuerpos()
        claves, camino, polo = _constantes("lanzar_lab3d.py", "_CLAVES", "_QUE_LANZA", "_POLO")
        mide = cuerpos[None]
        hombro = (-mide["hombro"][0], mide["hombro"][1], mide["hombro"][2])                # el derecho, visto desde el torso

        # la curva pasa por sus claves, con números y con puntos, y fuera de ellas se queda en la primera o la última
        par = [(0.0, 1.0, (0.0, 2.0)), (1.0, 3.0, (4.0, 2.0))]
        self.assertEqual(M.curva(par, 0.5), [2.0, (2.0, 2.0)])
        self.assertEqual(M.curva(par, -1.0), [1.0, (0.0, 2.0)])
        self.assertEqual(M.curva(par, 9.0), [3.0, (4.0, 2.0)])
        for clave in camino:
            for pide, sale in zip(clave[1], M.curva(camino, clave[0])[0]):
                self.assertAlmostEqual(pide, sale, places=9)
        # el codo: recto mide 180 y con la mano a un antebrazo del hombro en un brazo de dos tramos iguales, 60
        self.assertAlmostEqual(M.codo_abierto((0, 0, 0), (0, 0, 2.0), 1.0, 1.0), 180.0, places=4)
        self.assertAlmostEqual(M.codo_abierto((0, 0, 0), (1.0, 0, 0), 1.0, 1.0), 60.0, places=4)

        def abre(mano) -> float:
            return M.codo_abierto(hombro, mano, mide["brazo"], mide["antebrazo"])

        def al_polo(mano) -> float:
            v = [a - b for a, b in zip(mano, hombro)]
            return math.degrees(math.acos(sum(a * b for a, b in zip(v, polo)) / (math.hypot(*v) * math.hypot(*polo))))

        tiempos = [k / 60 for k in range(-78, 1)]                                           # de la espera a la salida
        self.assertLess(min(abre(M.curva(claves, t)[0]) for t in tiempos), 20.0)            # como estaba: plegado
        for t in tiempos:
            mano = M.curva(camino, t)[0]
            self.assertGreaterEqual(abre(mano), M.CODO_CERRADO, t)
            self.assertGreaterEqual(al_polo(mano), 45.0, t)       # lejos del rumbo del codo: si pasa por ahí, el codo da la vuelta
        self.assertGreaterEqual(M.CODO_CERRADO, 35.0)
        # el resto del cuerpo no cambia: la mano sale del mismo sitio y de la salida en adelante hace lo mismo
        self.assertEqual(camino[0], claves[0][:2])
        self.assertEqual([c for c in camino if c[0] >= 0], [c[:2] for c in claves if c[0] >= 0])

        # la mano que lleva la pelota: el giro del antebrazo y la muñeca, dentro de lo que dan y sin saltos
        serie = []
        for k in range(-39, 1):
            gira, flexion, desvio = M.mano_al_lanzar(k / 30)
            self.assertEqual(M.sobra(flexion, desvio, M.EMPUNA), 0.0, k)
            self.assertEqual(M.sobra_giro(gira), 0.0, k)
            serie.append((k, flexion, desvio, gira))
        self.assertEqual(M.revisar_munecas(serie), [])
        self.assertLess(min(s[1] for s in serie), -25.0)                                    # antes de soltar, la muñeca va hacia atrás
        # y al soltar, la palma ve al frente de quien lanza
        codo, llega, _ = M.codo_de(hombro, M.curva(camino, 0.0)[0], mide["brazo"], mide["antebrazo"], polo)
        alto, ante = [a - b for a, b in zip(codo, hombro)], [a - b for a, b in zip(llega, codo)]
        dedos, palma = M.mano_con(alto, ante, "r", *M.mano_al_lanzar(0.0))
        self.assertLess(palma[1], -0.7)

        lanzar = (ROOT / "sports/lanzar_lab3d.py").read_text(encoding="utf-8")
        cuerpo_de = lanzar.split("\ndef lanzar(")[1].split("\ndef ")[0]
        for clave in ("manos_lab3d.curva(_QUE_LANZA, ", "manos_lab3d.mano_al_lanzar(", "manos_lab3d.mano_con(", "manos_lab3d.brazo_con(",
                      "manos_lab3d.llevado(", '"brazos": ', '"lleva": ', "cuerpo(p)", "polo=_POLO"):
            self.assertIn(clave, cuerpo_de)
        self.assertNotIn('"polos"', cuerpo_de)                    # la mano ya no va a buscar la pelota: la lleva
        self.assertIn("L.cuerpo = cuerpo", (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8"))
        self.assertIn("CODO_CERRADO", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_cada_escena_empieza_con_su_carpeta_de_texturas_vacia(self):
        """La carpeta de texturas lleva el número del proceso, y varias texturas se reutilizan si su archivo ya existe (el
        telón ampliado, el atardecer, los mosaicos). Un proceso anterior con el mismo número dejaba ahí las suyas: la
        escena salía con el telón de otra sede y el control elegía otra cámara que el video (29 dic: 3 de 29 corridas de la
        escena de Alemania y Austria, en una máquina que ya había dado la vuelta a los números de proceso). La entrada
        (`main`) vacía la carpeta antes de pintar nada. No se hace al importar el módulo: corre como `__main__` y el
        laboratorio lo vuelve a importar a media escena, cuando ya hay texturas pintadas."""
        src = (ROOT / "sports" / "escena3d.py").read_text(encoding="utf-8")
        self.assertIn('TEX = Path(f"/tmp/enty3d_tex_{os.getpid()}")', src)
        self.assertRegex(src, r"(?m)^import shutil$")
        principal = src.split("\ndef main(")[1].split("\ndef ")[0]
        self.assertIn("shutil.rmtree(TEX, ignore_errors=True)", principal)
        self.assertLess(principal.index("shutil.rmtree(TEX"), principal.index("portada("))
        self.assertLess(principal.index("shutil.rmtree(TEX"), principal.index("render("))
        self.assertEqual(src.count("rmtree("), 1)                           # solo ahí: ni al importar ni entre escenas
        self.assertIn("carpeta de texturas", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_lo_que_ya_se_lanzo_no_jala_la_camara(self):
        """Control del 29 dic, visto en la hoja del pitcher: para encuadrar, la cámara contaba la pelota como algo que quien
        lanza lleva en la mano durante toda la escena, también cuando ya iba volando: se alejaba a 70 pasos para que
        cupiera el vuelo entero y la persona medía el 4% del alto del cuadro. Lo lanzado cuenta hasta el cuadro en que sale,
        y el control mide cuánto ocupa en pantalla quien más se ve (PERSONA_LEJOS)."""
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        a_la_vista = escena.split("\ndef _a_la_vista(")[1].split("\ndef ")[0]
        encuadre = escena.split("\ndef _revisar_encuadre(")[1].split("\ndef ")[0]
        for trozo in (a_la_vista, encuadre):
            self.assertIn("_en_la_mano(o, f)", trozo)
            self.assertNotIn('o.get("en_mano") and o.type', trozo)
        en_la_mano = escena.split("\ndef _en_la_mano(")[1].split("\ndef ")[0]
        self.assertIn('"en_mano_hasta"', en_la_mano)
        self.assertIn('o["en_mano_hasta"] = f_sale', (ROOT / "sports/lanzar_lab3d.py").read_text(encoding="utf-8"))
        # medido en toda la cola el 29 dic (335 escenas, 208 con gente encuadrada): el pitcher medía 0.04 a 0.05 del alto
        # del cuadro y la escena buena más abierta (quien señala en la cancha de futbol), 0.21. El tope va en ese hueco
        minima, = _constantes("escena_lab3d.py", "PERSONA_MINIMA")
        self.assertGreaterEqual(minima, 0.1)
        self.assertLessEqual(minima, 0.16)
        self.assertIn("0.21", escena.split("\nPERSONA_MINIMA = ")[1].split("\n\n")[0])
        self.assertIn('anota("PERSONA_LEJOS"', encuadre)
        self.assertIn("PERSONA_LEJOS", (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))

    def test_la_tela_se_pliega_donde_se_dobla_el_cuerpo(self):
        """Lista del 28 dic, 160 y 161: «la ropa tiene una apariencia excesivamente rígida» y «los pantalones carecen de
        pliegues asociados a la flexión de las piernas». La tela del actor era su malla de reposo, lisa, doblada con el
        esqueleto: al subir la pierna o doblar el codo no salía un solo pliegue. Ahora cada prenda lleva los suyos (corva,
        ingle, codo, axila, hombro y cintura) y cada uno sale lo que se dobla su coyuntura, cuadro por cuadro."""
        from sports import pliegues_lab3d as G
        # cuánto se dobla una coyuntura: 0 recta, 90 en escuadra
        self.assertAlmostEqual(G.flexion((0, 0, 1), (0, 0, 0), (0, 0, -1)), 0.0, places=6)
        self.assertAlmostEqual(G.flexion((0, 0, 1), (0, 0, 0), (0, -1, 0)), 90.0, places=6)
        self.assertAlmostEqual(G.flexion((0, 0, 1), (0, 0, 0), (0, -1, 1)), 135.0, places=6)
        # la cadera: el muslo hacia el frente cuenta; hacia atrás sale negativo y abrirlo de lado no es flexión
        abajo, frente = (0, 0, -1), (0, -1, 0)
        self.assertAlmostEqual(G.de_cadera(abajo, frente, (0, 0, -2)), 0.0, places=6)
        self.assertAlmostEqual(G.de_cadera(abajo, frente, (0, -1, 0)), 90.0, places=6)
        self.assertAlmostEqual(G.de_cadera(abajo, frente, (0, 1, -1)), -45.0, places=6)
        self.assertAlmostEqual(G.de_cadera(abajo, frente, (1, 0, -1)), 0.0, places=6)
        # el brazo: 0 colgando, 90 en cruz (así viene la tela del actor, en reposo) y 180 arriba
        self.assertAlmostEqual(G.elevacion(abajo, (0, 0, -3)), 0.0, places=6)
        self.assertAlmostEqual(G.elevacion(abajo, (1, 0, 0)), 90.0, places=6)
        self.assertAlmostEqual(G.elevacion(abajo, (0, 0, 1)), 180.0, places=6)
        # el tronco: lo que se inclina el pecho sobre la cadera
        self.assertAlmostEqual(G.inclinacion((0, 0, 1), (0, 0, 2)), 0.0, places=6)
        self.assertAlmostEqual(G.inclinacion((0, 0, 1), (0, -1, 1)), 45.0, places=6)
        # cada zona: de «desde» (nada) a «hasta» (todo), sin saltos. El pliegue de una tela mide de dos a cuatro centímetros
        # de ancho y cerca de un centímetro de alto: con seis milímetros y dos centímetros (la primera prueba, 29 dic) en el
        # cuadro no se veía nada, ni levantando la malla
        self.assertEqual(sorted(G.ZONAS), ["axila", "cintura", "codo", "corva", "hombro", "ingle"])
        for zona, z in G.ZONAS.items():
            self.assertEqual(G.fuerza(zona, z["desde"]), 0.0, zona)
            self.assertEqual(G.fuerza(zona, z["hasta"]), 1.0, zona)
            self.assertAlmostEqual(G.fuerza(zona, (z["desde"] + z["hasta"]) / 2), 0.5, places=6, msg=zona)
            pasos = [G.fuerza(zona, z["desde"] + (z["hasta"] - z["desde"]) * k / 50) for k in range(-10, 61)]
            self.assertTrue(all(0.0 <= b - a <= 0.06 for a, b in zip(pasos, pasos[1:])), zona)
            self.assertTrue(0.024 <= z["onda"] <= 0.04, zona)
            self.assertTrue(0.006 <= z["alto"] <= 0.012, zona)
            self.assertLessEqual(z["alto"], 0.34 * z["onda"], zona)             # más empinado, la malla se rasga
            self.assertGreaterEqual(abs(z["hasta"] - z["desde"]), 25.0, zona)
        # de pie y derecho no hay pliegue de rodilla, de cadera ni de codo; con la pierna arriba (el pitcher: la rodilla en
        # escuadra y el muslo horizontal) salen casi enteros
        self.assertEqual(G.fuerza("corva", 8.0), 0.0)
        self.assertEqual(G.fuerza("ingle", 10.0), 0.0)
        self.assertEqual(G.fuerza("codo", 15.0), 0.0)
        self.assertGreater(G.fuerza("corva", 90.0), 0.85)
        self.assertGreater(G.fuerza("ingle", 85.0), 0.85)
        # la axila va al revés: la tela viene en cruz y se junta bajo el brazo cuando el brazo baja
        self.assertEqual(G.fuerza("axila", 90.0), 0.0)
        self.assertGreater(G.fuerza("axila", 15.0), 0.85)
        self.assertEqual(G.fuerza("hombro", 90.0), 0.0)
        self.assertGreater(G.fuerza("hombro", 160.0), 0.85)
        # dónde va cada zona, con las coyunturas de Rain en reposo (metros; +x su izquierda, -y el frente)
        rain = {"cadera": (0.082, -0.022, 0.856), "rodilla": (0.076, -0.025, 0.468), "tobillo": (0.066, -0.004, 0.077),
                "hombro": (0.113, 0.004, 1.251), "codo": (0.318, 0.014, 1.241), "muneca": (0.529, -0.013, 1.231),
                "cintura": (0.0, -0.029, 0.911)}
        corva = G.donde("corva", rain)
        self.assertGreater(G.mascara(corva, (0.076, 0.03, 0.468)), 0.9)        # detrás de la rodilla
        self.assertGreater(G.mascara(corva, (-0.076, 0.03, 0.468)), 0.9)       # y en la otra pierna igual
        self.assertGreater(G.mascara(corva, (0.131, -0.025, 0.468)), 0.5)      # dan la vuelta por los lados (ahí es donde se ven)
        self.assertTrue(0.1 < G.mascara(corva, (0.115, -0.055, 0.468)) < 0.45)   # y se apagan hacia el frente
        self.assertLess(G.mascara(corva, (0.076, -0.085, 0.468)), 0.02)        # en la rótula la tela se estira: no se pliega
        self.assertLess(G.mascara(corva, (0.079, 0.03, 0.70)), 0.05)           # a medio muslo, nada
        ingle = G.donde("ingle", rain)
        self.assertGreater(G.mascara(ingle, (0.09, -0.10, 0.83)), 0.6)         # al frente, donde el muslo sale de la cadera
        self.assertLess(G.mascara(ingle, (0.09, 0.07, 0.83)), 0.1)             # atrás no
        self.assertLess(G.mascara(ingle, (0.08, -0.10, 0.60)), 0.05)
        codo = G.donde("codo", rain)
        self.assertGreater(G.mascara(codo, (0.318, -0.03, 1.241)), 0.6)        # por dentro del codo (en cruz ve al frente)
        self.assertLess(G.mascara(codo, (0.318, 0.06, 1.241)), 0.1)            # por fuera se estira
        axila = G.donde("axila", rain)
        self.assertGreater(G.mascara(axila, (0.115, -0.06, 1.17)), 0.5)
        self.assertLess(G.mascara(axila, (0.0, -0.10, 1.0)), 0.05)             # la panza no es axila
        hombro = G.donde("hombro", rain)
        self.assertGreater(G.mascara(hombro, (0.13, 0.0, 1.30)), 0.5)
        cintura = G.donde("cintura", rain)
        self.assertGreater(G.mascara(cintura, (0.0, -0.11, 0.96)), 0.6)
        self.assertGreater(G.mascara(cintura, (0.08, -0.10, 0.96)), 0.4)       # va de lado a lado
        self.assertLess(G.mascara(cintura, (0.0, 0.06, 0.96)), 0.1)            # la espalda se estira
        # los ejes de cada zona son una base derecha (los pliegues van a lo largo de `v` y se cuentan a lo largo de `u`)
        for z in (corva, ingle, codo, axila, hombro, cintura):
            u, v, n = z["u"], z["v"], z["n"]
            for a in (u, v, n):
                self.assertAlmostEqual(sum(c * c for c in a), 1.0, places=6)
            self.assertAlmostEqual(sum(a * b for a, b in zip(u, v)), 0.0, places=6)
            self.assertAlmostEqual(sum(a * b for a, b in zip(u, n)), 0.0, places=6)
            self.assertAlmostEqual(sum(a * b for a, b in zip(v, n)), 0.0, places=6)
        self.assertGreater(abs(corva["u"][2]), 0.95)                           # los de la corva cruzan la pierna: se cuentan a lo alto
        self.assertGreater(abs(codo["u"][0]), 0.95)                            # los del codo cruzan el brazo
        # 130: «las arrugas inferiores de las camisetas presentan un patrón prácticamente idéntico». Cada personaje lleva
        # su dibujo corrido: dos de la misma escena no comparten arrugas (y siempre el mismo, para que no cambie entre partes)
        semillas = [G.semilla(i) for i in range(8)]
        self.assertEqual(semillas, [G.semilla(i) for i in range(8)])
        for a in range(8):
            for b in range(a + 1, 8):
                self.assertGreater(max(abs(x - y) for x, y in zip(semillas[a], semillas[b])), 0.3 * G.CAIDA["onda"], (a, b))
        self.assertTrue(0.06 <= G.CAIDA["onda"] <= 0.12)
        self.assertTrue(0.004 <= G.CAIDA["alto"] <= 0.008)
        # los pliegues que cuelgan son largos: nacen y mueren a lo alto dos o cuatro veces más despacio que a lo ancho. Con el
        # mismo grano en los dos sentidos salían bolas sueltas, no pliegues (se vio en el pitcher, el 29 dic)
        self.assertTrue(2.0 <= G.CAIDA["largo"] <= 4.0)
        # qué zonas lleva cada prenda
        self.assertEqual(G.PRENDAS["pantalon"], ("corva", "ingle"))
        self.assertEqual(G.PRENDAS["playera"], ("axila", "hombro", "codo", "cintura"))
        self.assertEqual(G.PRENDAS["manga"], ("codo",))

    def test_los_pliegues_se_miden_desde_el_reposo_del_actor(self):
        """La tela del actor viene hecha a su cuerpo en reposo (en cruz, con las piernas casi rectas): lo que cuenta para un
        pliegue es lo que cada coyuntura se dobla desde ahí. En reposo no sale ninguno; con la pierna del pitcher arriba
        salen los de esa pierna y no los de la otra."""
        from sports import pliegues_lab3d as G
        izq = {"cadera": (0.082, -0.022, 0.856), "rodilla": (0.076, -0.025, 0.468), "tobillo": (0.066, -0.004, 0.077),
               "hombro": (0.113, 0.004, 1.251), "codo": (0.318, 0.014, 1.241), "muneca": (0.529, -0.013, 1.231)}
        reposo = {"cintura": (0.0, -0.029, 0.911), "cuello": (0.0, -0.015, 1.291)}
        for k, (x, y, z) in izq.items():
            reposo[k + "_l"], reposo[k + "_r"] = (x, y, z), (-x, y, z)
        r = G.medidas(reposo)
        self.assertEqual(sorted(r), ["brazo_l", "brazo_r", "cadera_l", "cadera_r", "codo_l", "codo_r", "rodilla_l", "rodilla_r", "tronco"])
        self.assertLess(r["rodilla_l"], 6.0)
        self.assertAlmostEqual(r["rodilla_l"], r["rodilla_r"], places=6)
        self.assertTrue(80.0 < r["brazo_l"] < 95.0)                       # en cruz
        self.assertAlmostEqual(r["brazo_l"], r["brazo_r"], places=6)
        self.assertLess(abs(r["cadera_l"]), 12.0)
        en_reposo = G.fuerzas(r, r)
        self.assertEqual(sorted(en_reposo), ["plg_axila_l", "plg_axila_r", "plg_cintura", "plg_codo_l", "plg_codo_r", "plg_corva_l",
                                             "plg_corva_r", "plg_hombro_l", "plg_hombro_r", "plg_ingle_l", "plg_ingle_r"])
        self.assertEqual(set(en_reposo.values()), {0.0})
        # el pitcher con la pierna izquierda arriba: el muslo al frente y la espinilla colgando de la rodilla
        pose = dict(reposo)
        pose["rodilla_l"] = (0.082, -0.022 - 0.388, 0.856 - 0.02)
        pose["tobillo_l"] = (0.082, -0.022 - 0.388 + 0.03, 0.856 - 0.02 - 0.39)
        pose["codo_r"], pose["muneca_r"] = (-0.13, 0.0, 1.05), (-0.13, -0.2, 1.10)          # el brazo derecho abajo y doblado
        f = G.fuerzas(G.medidas(pose), r)
        self.assertGreater(f["plg_corva_l"], 0.85)
        self.assertGreater(f["plg_ingle_l"], 0.85)
        self.assertEqual(f["plg_corva_r"], 0.0)
        self.assertEqual(f["plg_ingle_r"], 0.0)
        self.assertGreater(f["plg_axila_r"], 0.85)                         # el brazo que baja junta tela en la axila
        self.assertEqual(f["plg_axila_l"], 0.0)                            # el otro sigue en cruz
        self.assertGreater(f["plg_codo_r"], 0.5)
        self.assertEqual(f["plg_hombro_r"], 0.0)
        self.assertEqual(f["plg_cintura"], 0.0)
        # en la bicicleta (los dos muslos arriba) la panza se pliega aunque el tronco no se incline sobre la cadera
        for s in "lr":
            x = 0.082 if s == "l" else -0.082
            pose["rodilla_" + s] = (x, -0.022 - 0.37, 0.856 + 0.12)
            pose["tobillo_" + s] = (x, -0.022 - 0.30, 0.856 - 0.27)
        self.assertGreater(G.fuerzas(G.medidas(pose), r)["plg_cintura"], 0.5)
        # un valor por cuadro que el material pueda leer: números de 0 a 1
        self.assertTrue(all(isinstance(v, float) and 0.0 <= v <= 1.0 for v in f.values()))

    def test_cada_prenda_lleva_sus_pliegues_y_el_control_los_mide(self):
        """Los pliegues van en el material de cada prenda (pantalón, playera y manga larga): se miden sobre la posición de
        reposo de la tela, para que no resbalen cuando el cuerpo se mueve, y levantan la malla de verdad (desplazamiento),
        no solo su brillo. La fuerza de cada zona es una propiedad de la prenda con una llave por cuadro. Al terminar de
        vestir, el control avisa si una prenda cubre una coyuntura que se dobla en la toma y no lleva su relieve
        (TELA_SIN_PLIEGUES): pasa si otro paso le cambia el material después."""
        from sports import pliegues_lab3d as G
        ropa = (ROOT / "sports/ropa_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("from sports import pliegues_lab3d", ropa)
        arrugar = ropa.split("\ndef arrugar(")[1].split("\ndef ")[0]
        self.assertIn("add_rest_position_attribute = True", arrugar)
        self.assertIn("pliegues_lab3d.donde(", arrugar)
        self.assertIn("pliegues_lab3d.semilla(i)", arrugar)
        self.assertIn("pliegues_lab3d.caida(", arrugar)
        self.assertIn("_relieve(", arrugar)
        relieve = ropa.split("\ndef _relieve(")[1].split("\ndef ")[0]
        self.assertIn('"rest_position"', relieve)
        self.assertIn("ShaderNodeDisplacement", relieve)
        # solo la malla levantada: con el relieve pintado encima («BOTH») la playera blanca salía con manchas oscuras donde
        # la luz llegaba de lado (se vio en la escena de Alemania y Austria y en el banco de pruebas, el 29 dic)
        self.assertIn('displacement_method = "DISPLACEMENT"', relieve)
        self.assertNotIn('"BOTH"', relieve)
        self.assertIn('attribute_type = "OBJECT"', relieve)
        self.assertIn("pliegues_lab3d.VUELTA", relieve)                    # la misma máscara que mide `pliegues_lab3d.mascara`
        self.assertIn('pliegues_lab3d.CAIDA["largo"]', relieve)            # la caída, con su grano alargado hacia abajo
        plegar = ropa.split("\ndef plegar(")[1].split("\ndef ")[0]
        self.assertIn("pliegues_lab3d.fuerzas(pliegues_lab3d.medidas(", plegar)
        self.assertIn("keyframe_insert(", plegar)
        self.assertIn("frame_set(", plegar)
        self.assertIn("\ndef sin_pliegues(", ropa)
        # se arruga después de vestir (el short se corta, la manga larga se agrega) y se mide al final, con la pose ya hecha
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("R.arrugar(act, i)", vestir)
        self.assertIn("R.plegar(act, cuadros)", vestir)
        self.assertIn("TELA_SIN_PLIEGUES", vestir)
        self.assertLess(vestir.index("R.uniforme_futbol("), vestir.index("R.arrugar(act, i)"))
        self.assertLess(vestir.index("A.agarrar("), vestir.index("R.plegar(act, cuadros)"))
        self.assertLess(vestir.index("L.poner_guante("), vestir.index("R.plegar(act, cuadros)"))
        calidad = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("TELA_SIN_PLIEGUES", calidad)
        self.assertIn("pliegues_lab3d", calidad)
        # la caída de la tela en reposo: alrededor del tronco en la playera (más abajo que arriba) y de cada pierna en el
        # pantalón; la manga, pegada al brazo, no cuelga. Un número entero de pliegues por vuelta: sin costura atrás
        rain = {"cadera": (0.082, -0.022, 0.856), "rodilla": (0.076, -0.025, 0.468), "tobillo": (0.066, -0.004, 0.077),
                "hombro": (0.113, 0.004, 1.251), "codo": (0.318, 0.014, 1.241), "muneca": (0.529, -0.013, 1.231),
                "cintura": (0.0, -0.029, 0.911)}
        playera, = G.caida("playera", rain, 0.846, 1.31)
        self.assertTrue(playera["central"])
        self.assertEqual(playera["eje"], (0.0, -0.029))
        self.assertEqual(playera["vueltas"], int(playera["vueltas"]))
        self.assertTrue(0.75 <= 2 * math.pi * playera["radio"] / (playera["vueltas"] * G.CAIDA["onda"]) <= 1.35)
        self.assertAlmostEqual(playera["z0"], 0.846 + 0.05, places=6)
        self.assertGreater(playera["z1"], playera["z0"] + 0.15)
        self.assertTrue(0.08 <= playera["resto"] <= 0.2)          # en el pecho la playera va lisa: arrugada parecía mojada
        pantalon, = G.caida("pantalon", rain, 0.123, 0.952)
        self.assertFalse(pantalon["central"])
        self.assertEqual(pantalon["eje"], (0.082, -0.022))
        self.assertEqual(pantalon["vueltas"], int(pantalon["vueltas"]))
        # el short (acaba arriba de la rodilla) es tela suelta: en la orilla cuelga entero; el pantalón largo, más grueso,
        # menos. En la escena de Alemania y Austria los shorts salían lisos, como de plástico, junto a playeras con caída
        short, = G.caida("pantalon", rain, 0.672, 0.952)
        self.assertGreaterEqual(short["alto"], 0.9)
        self.assertLessEqual(short["resto"], 0.35)
        self.assertLess(pantalon["alto"], short["alto"])
        self.assertAlmostEqual(short["z0"], 0.672 + 0.02, places=6)
        self.assertEqual(short["vueltas"], int(short["vueltas"]))
        self.assertEqual(G.caida("manga", rain, 1.1, 1.3), [])

    def test_lo_que_la_mano_lleva_se_va_con_ella(self):
        """Lista del 28 dic, 4, 93 y 147, medido el 29 dic con los actores: el brazo de la tenista mide 18% menos que el del
        muñeco y sus hombros van más juntos, así que al llevarle la mano a donde el muñeco tenía la raqueta su antebrazo
        apuntaba a otro lado y la muñeca se doblaba 22 grados de más. Lo que se lleva en una mano (la raqueta) no se queda
        donde lo puso el muñeco: el actor copia los rumbos del brazo con el que se diseñó y la raqueta se va con su mano."""
        import random
        from sports import manos_lab3d as M
        azar = random.Random(29)

        def rumbo():
            while True:
                v = tuple(azar.uniform(-1, 1) for _ in range(3))
                if 0.2 < M._largo(v) <= 1:
                    return M._uni(v)
        for _ in range(200):
            hombro = tuple(azar.uniform(-3, 3) for _ in range(3))
            alto, ante = rumbo(), rumbo()
            l_alto, l_ante = azar.uniform(0.4, 0.7), azar.uniform(0.4, 0.7)
            estira = azar.uniform(0.3, 4.0)
            # la muñeca de un brazo con esos rumbos y esas medidas: no importa cuánto midan los rumbos que se le pasan
            muneca = M.brazo_con(hombro, tuple(estira * x for x in alto), ante, l_alto, l_ante)
            codo = M._mas(hombro, alto, l_alto)
            self.assertAlmostEqual(M._largo(M._mas(muneca, codo, -1.0)), l_ante, places=9)
            self.assertAlmostEqual(M._punto(M._uni(M._mas(muneca, codo, -1.0)), ante), 1.0, places=9)
            # y lo que lleva en el puño: su centro va por delante de la palma, a lo largo de la mano
            dedos = rumbo()
            palma = M._de_lado(rumbo(), dedos)
            largo, grueso, r = azar.uniform(0.1, 0.3), azar.uniform(0.02, 0.07), azar.uniform(0.02, 0.2)
            centro = M.llevado(muneca, dedos, palma, largo, grueso, r)
            v = M._mas(centro, muneca, -1.0)
            self.assertAlmostEqual(M._punto(v, dedos), largo, places=9)
            self.assertAlmostEqual(M._punto(v, palma), grueso + r, places=9)
            self.assertAlmostEqual(M._largo(v), math.hypot(largo, grueso + r), places=9)
            # al revés: dónde va la muñeca de la mano que agarra algo que no se mueve (un manubrio)
            vuelta = M.muneca_de(centro, dedos, palma, largo, grueso, r)
            self.assertLess(M._largo(M._mas(vuelta, muneca, -1.0)), 1e-9)
        # dos brazos de distinto tamaño con los mismos rumbos tienen la misma muñeca: es lo que se copia
        alto, ante = (0.3, -0.2, -0.93), (0.1, -0.95, 0.3)
        dedos, palma = M.mano_con(alto, ante, "r", 20.0, -30.0, 5.0)
        for l_alto, l_ante in ((0.526, 0.547), (0.674, 0.598), (0.644, 0.667)):          # la tenista, su rival y el muñeco
            self.assertLess(M._largo(M._mas(M.brazo_con((0, 0, 0), alto, ante, l_alto, l_ante), M._mas(M._mas((0, 0, 0), M._uni(alto), l_alto), M._uni(ante), l_ante), -1.0)), 1e-9)
            flexion, desvio = M.doblez(ante, dedos, palma, "r")
            self.assertAlmostEqual(flexion, -30.0, places=6)
            self.assertAlmostEqual(desvio, 5.0, places=6)
        # y se usa: quien agarra recibe los rumbos del brazo y regresa a dónde se fue lo que lleva
        actua = ast.parse((ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8"))
        agarrar = next(n for n in actua.body if isinstance(n, ast.FunctionDef) and n.name == "agarrar")
        self.assertIn("brazos", [a.arg for a in agarrar.args.args])
        texto = ast.get_source_segment((ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8"), agarrar)
        self.assertIn("manos_lab3d.brazo_con(", texto)
        self.assertIn("manos_lab3d.llevado(", texto)
        self.assertIn("manos_lab3d.muneca_de(", texto)
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        viste = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn('ag.get("brazos")', viste)
        self.assertIn("se_lo_lleva(", viste)
        # las cuatro escenas con raqueta la ponen con el brazo (ninguna la deja con un giro fijo en el mundo ni pega la mano con
        # un rumbo escrito a mano)
        tenis = (ROOT / "sports/tenis_lab3d.py").read_text(encoding="utf-8")
        for escena_de in ("peloteo", "botar", "celebrar", "al_lado"):
            cuerpo = tenis.split(f"\ndef {escena_de}(")[1].split("\ndef ")[0]
            self.assertIn("_con_el_brazo(", cuerpo, escena_de)
            self.assertNotIn("_ejes(", cuerpo, escena_de)
        en_mano = tenis.split("\ndef en_mano(")[1].split("\ndef ")[0]
        for clave in ('"lleva"', '"brazos"', "manos_lab3d.dedos_en_raqueta("):
            self.assertIn(clave, en_mano)
        self.assertNotIn("ALCANCE", tenis)                       # la raqueta ya no se acorta a ojo: va donde cae el puño
        # dónde cae el puño se calcula con las medidas de quien lo actúa: las del muñeco son las de producción y las de cada
        # actor traen lo que hace falta (el brazo de la tenista mide menos y sus hombros van más juntos)
        con_el_brazo = tenis.split("\ndef _con_el_brazo(")[1].split("\ndef ")[0]
        for clave in ("cuerpo(p)", "_en_el_puno(quien, "):
            self.assertIn(clave, con_el_brazo)
        en_el_puno = tenis.split("\ndef _en_el_puno(")[1].split("\ndef ")[0]
        for clave in ("manos_lab3d.mano_con(", "manos_lab3d.raqueta_de(", "manos_lab3d.brazo_con(", "manos_lab3d.llevado(", 'quien["brazo"]', 'quien["antebrazo"]',
                      'quien["nudillo"]', 'quien["palma"]', "manos_lab3d.EMPUNA", "manos_lab3d.GIRO"):
            self.assertIn(clave, en_el_puno)
        medidas = _cuerpos()
        self.assertEqual(set(medidas), {None, "rain", "snow"})
        for quien, m in medidas.items():
            self.assertEqual(set(m), {"barbilla", "hombro", "brazo", "antebrazo", "nudillo", "palma", "a_plomo", "cintura"}, quien)
            self.assertTrue(0.2 < m["brazo"] < 0.32 and 0.2 < m["antebrazo"] < 0.32 and 0.05 < m["nudillo"] < 0.13 and 0.01 < m["palma"] < 0.03, quien)
        mide = re.search(r"l1, l2 = ([\d.]+) \* s, ([\d.]+) \* s\n    h = Vector\(\(sx \* ([\d.]+) \* s, 0, ([\d.]+) \* s\)\)",
                         (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8").split("def _brazo_hacia(")[1])
        de_produccion = tuple(float(x) for x in mide.groups())
        self.assertEqual((medidas[None]["brazo"], medidas[None]["antebrazo"], medidas[None]["hombro"][0], medidas[None]["hombro"][2]), de_produccion)
        self.assertLess(medidas["rain"]["brazo"] + medidas["rain"]["antebrazo"], 0.85 * (de_produccion[0] + de_produccion[1]))
        self.assertIn("N.cuerpo = cuerpo", escena)

    def test_el_puno_se_cierra_sobre_el_mango_con_el_rumbo_de_su_antebrazo(self):
        """29 dic, visto de cerca en 6 cuadros del bateador: las manos iban abiertas y el bate les pasaba por la muñeca, no
        por la palma. `manos_lab3d.puno_en_mango` da el puño que un antebrazo cierra sobre un mango: el mango cruza la palma
        (queda acostado en ella) y sale por el lado del pulgar, a entre 50 grados del rumbo de la mano (como va la raqueta) y
        90 (como va el manubrio); dentro de eso la mano sigue derecho a su antebrazo y, fuera, la muñeca solo se desvía
        hacia un lado (no se dobla hacia la palma ni hacia el dorso). `manos_lab3d.mango_de` es la cuenta al revés."""
        import random
        from sports import manos_lab3d as M
        punto = lambda a, b: sum(x * y for x, y in zip(a, b))
        angulo = lambda a, b: math.degrees(math.acos(max(-1.0, min(1.0, punto(M._uni(a), M._uni(b))))))
        self.assertEqual(M.ABRE_MANGO, (M.ABRE_RAQUETA, 90.0))
        mango = M._uni((0.2, -0.9, 0.1))
        de_lado = M._de_lado((0.5, 0.3, 0.8), mango)                 # un rumbo cualquiera, a escuadra del mango
        for lado in "lr":
            for entre, abre, desvio in ((70.0, 70.0, 0.0), (50.0, 50.0, 0.0), (90.0, 90.0, 0.0), (30.0, 50.0, -20.0), (100.0, 90.0, 10.0)):
                ante = M._mas(tuple(c * math.cos(math.radians(entre)) for c in mango), de_lado, math.sin(math.radians(entre)))
                p = M.puno_en_mango(ante, mango, lado)
                self.assertAlmostEqual(p["abre"], abre, places=6, msg=(lado, entre))
                self.assertAlmostEqual(p["desvio"], desvio, places=6, msg=(lado, entre))
                self.assertAlmostEqual(angulo(p["dedos"], mango), abre, places=5)              # así cruza el mango la palma
                self.assertAlmostEqual(punto(p["palma"], mango), 0.0, places=6)                # acostado en ella
                self.assertAlmostEqual(punto(p["dedos"], p["palma"]), 0.0, places=6)
                self.assertGreater(punto(M.pulgar(p["dedos"], p["palma"], lado), mango), 0.0)  # sale por el lado del pulgar
                flexion, se_desvia = M.doblez(ante, p["dedos"], p["palma"], lado)
                self.assertAlmostEqual(flexion, 0.0, places=5, msg=(lado, entre))              # la muñeca solo se desvía
                self.assertAlmostEqual(se_desvia, desvio, places=5, msg=(lado, entre))
                if desvio == 0.0:
                    self.assertAlmostEqual(angulo(p["dedos"], ante), 0.0, places=4)            # la mano sigue derecho al antebrazo
                for a, b in zip(M.mango_de(p["dedos"], p["palma"], lado, p["abre"]), mango):
                    self.assertAlmostEqual(a, b, places=6)
        azar = random.Random(29)
        for _ in range(400):
            ante, mango = (M._uni(tuple(azar.uniform(-1, 1) for _ in range(3))) for _ in range(2))
            lado = azar.choice("lr")
            if not 3.0 < angulo(ante, mango) < 177.0:
                continue
            p = M.puno_en_mango(ante, mango, lado)
            self.assertTrue(M.ABRE_MANGO[0] - 1e-9 <= p["abre"] <= M.ABRE_MANGO[1] + 1e-9)
            self.assertAlmostEqual(angulo(p["dedos"], mango), p["abre"], places=5)
            self.assertAlmostEqual(punto(p["palma"], mango), 0.0, places=6)
            self.assertGreater(punto(M.pulgar(p["dedos"], p["palma"], lado), mango), 0.0)
            flexion, se_desvia = M.doblez(ante, p["dedos"], p["palma"], lado)
            self.assertAlmostEqual(flexion, 0.0, places=4)
            self.assertAlmostEqual(se_desvia, angulo(ante, mango) - p["abre"], places=4)
            self.assertAlmostEqual(p["desvio"], se_desvia, places=4)
        for ante in (mango, tuple(-c for c in mango)):               # el antebrazo en línea con el mango: cualquier lado sirve
            p = M.puno_en_mango(ante, mango, "r")
            self.assertAlmostEqual(punto(p["dedos"], p["dedos"]), 1.0, places=6)
            self.assertAlmostEqual(punto(p["palma"], mango), 0.0, places=6)
        dedos, palma = M._uni((0.3, 0.1, -0.9)), M._de_lado((0.2, 0.9, 0.1), M._uni((0.3, 0.1, -0.9)))
        for lado in "lr":                                            # la raqueta es la misma cuenta, con su ángulo fijo
            for a, b in zip(M.raqueta_de(dedos, palma, lado)[0], M.mango_de(dedos, palma, lado, M.ABRE_RAQUETA)):
                self.assertAlmostEqual(a, b, places=9)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("manos_lab3d.puno_en_mango", "manos_lab3d.mango_de"):
            self.assertIn(clave, guia)

    def test_las_munecas_de_quien_batea_pueden_con_el_swing_del_laboratorio(self):
        """29 dic. Con el bate ya a la vista se vio de cerca que nadie lo empuñaba, y se midió por qué no bastaba cerrar las
        manos sobre el swing de producción: del golpe en adelante sus muñecas tendrían que desviarse hasta 54 grados más de
        lo que dan, y al terminar el bate queda envuelto en la espalda, a 135 grados del antebrazo (una muñeca no pasa de
        110). El laboratorio lleva su propio swing (`bateo_lab3d`, sin Blender): aquí se mide, cuadro por cuadro y con las
        medidas del muñeco y de cada actor, que la mano que lleva el bate alcanza el mango, que el mango le pasa por la
        palma, que su muñeca no pasa de lo que puede ni brinca, y que el codo no se cierra de más. Lo llevan las dos manos
        hasta que los brazos van largos; después del golpe la de arriba (la derecha) lo suelta (`suelta`) y lo lleva solo
        la de abajo: con las dos, del golpe en adelante el bate acababa por fuerza junto a la cara (ver
        `test_ni_el_bate_ni_los_punos_se_ven_junto_a_la_cara_de_quien_batea`)."""
        from sports import bateo_lab3d as B, manos_lab3d as M
        punto = lambda a, b: sum(x * y for x, y in zip(a, b))
        resta = lambda a, b: tuple(x - y for x, y in zip(a, b))
        largo = lambda a: math.sqrt(punto(a, a))
        angulo = lambda a, b: math.degrees(math.acos(max(-1.0, min(1.0, punto(M._uni(a), M._uni(b))))))
        medidas = _cuerpos()
        fps = 30
        tiempos = [k / fps for k in range(-28, 260)]        # del primer cuadro (28 antes del golpe, `tiempos.f_swing`) a 8.6 s después
        for nombre, quien in medidas.items():
            antes = None
            for t in tiempos:
                p = B.pose(t)
                b = B.brazos(quien, p)
                self.assertAlmostEqual(largo(b["bate"]), 1.0, places=6)
                llevan = "lr" if p["suelta"] == 0.0 else "l"                # la de arriba lo suelta después del golpe
                for lado in llevan:
                    m, donde = b[lado], (nombre, round(t, 3), lado)
                    self.assertLess(m["falta"], 1e-6, donde)                                  # la mano alcanza el mango
                    self.assertTrue(M.ABRE_MANGO[0] - 1e-6 <= m["abre"] <= M.ABRE_MANGO[1] + 1e-6, donde)
                    self.assertAlmostEqual(angulo(m["dedos"], b["bate"]), m["abre"], places=3, msg=donde)
                    centro = M.llevado(m["muneca"], m["dedos"], m["palma"], M.PALMA * quien["nudillo"], quien["palma"], B.R_MANGO)
                    self.assertLess(largo(resta(centro, m["centro"])), 1e-6, donde)           # el mango le pasa por la palma
                    self.assertLess(abs(m["flexion"]), 1.0, donde)                            # la muñeca solo se desvía
                    self.assertEqual(M.sobra(m["flexion"], m["desvio"], M.MUNECA), 0.0, donde + (round(m["desvio"], 1),))
                    # y no va justa: le sobran 6 grados a la muñeca y 12 al giro del antebrazo (lo que dicen las `CLAVES`)
                    self.assertGreater(min(m["desvio"] + M.MUNECA["cubital"], M.MUNECA["radial"] - m["desvio"]), 6.0, donde)
                    if m["giro"] is not None:
                        self.assertEqual(M.sobra_giro(m["giro"]), 0.0, donde + (round(m["giro"], 1),))
                        self.assertGreater(min(m["giro"] + M.GIRO["pronacion"], M.GIRO["supinacion"] - m["giro"]), 12.0, donde)
                    codo = 180.0 - angulo(resta(m["codo"], m["hombro"]), resta(m["muneca"], m["codo"]))
                    self.assertGreater(codo, M.CODO_CERRADO, donde)
                    if antes is not None and lado in antes["llevan"]:
                        a = antes[lado]
                        gira_el_bate = angulo(antes["bate"], b["bate"])
                        self.assertLess(abs(m["desvio"] - a["desvio"]), M.MAX_SALTO_MUNECA, donde)
                        self.assertLess(M._entre_manos(a["dedos"], a["palma"], m["dedos"], m["palma"], lado), gira_el_bate + 35.0, donde)
                        if m["giro"] is not None and a["giro"] is not None:
                            self.assertLess(abs(m["giro"] - a["giro"]), M.MAX_SALTO_GIRO, donde)
                # mientras lo llevan las dos, las palmas van juntas sobre el mango; el pomo queda siempre detrás de la de
                # abajo (la izquierda)
                if "r" in llevan:
                    entre = resta(b["r"]["centro"], b["l"]["centro"])
                    self.assertAlmostEqual(largo(entre), B.SEPARA * quien["nudillo"], places=6)
                    self.assertLess(angulo(entre, b["bate"]), 0.01)
                self.assertGreater(punto(resta(b["l"]["centro"], b["pomo"]), b["bate"]), 0.4 * B.SEPARA * quien["nudillo"])
                antes = dict(b, llevan=llevan)
        # del pomo al origen del bate de producción (`personaje3d.bate_beisbol`: el pomo va 0.07 detrás de él)
        produccion = (ROOT / "sports/personaje3d.py").read_text(encoding="utf-8").split("\ndef bate_beisbol(")[1].split("\ndef ")[0]
        self.assertIn(f'_pomo", b, 0.03 * s, m, (0, 0, {B.POMO} * s)', produccion)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("bateo_lab3d", "manos_lab3d.puno_en_mango"):
            self.assertIn(clave, guia)

    def test_la_mano_de_arriba_suelta_el_bate_despues_del_golpe(self):
        """29 dic. Con las dos manos en el bate hasta el final, la cámara de la escena (que ve al bateador de perfil, por su
        lado derecho) veía los puños o el bate junto a la cara: se probaron tres finales y tres búsquedas a ciegas, y de
        las posturas que aguantan las muñecas la mejor dejaba el bate a menos de 1 cm de la barbilla en alguna de las
        cinco cámaras. Como muchos bateadores, el del laboratorio suelta la mano de arriba (la derecha) ya que los brazos
        van largos, y la de abajo se lleva el bate. Aquí se mide cómo la suelta: después del golpe, poco a poco y sin
        volver a tomarlo; su muñeca sigue al mango al principio (no se frena en seco al soltar) y se recoge delante del
        cuerpo, con el codo doblado, mientras termina el swing; baja a colgar a su lado hasta que se endereza, todo sin
        tirones; el brazo le alcanza y no se le cierra el codo en ningún cuadro; el bate no le pasa por ese brazo; la
        mano se va con su antebrazo, sin que la muñeca se le quiebre ni dé un brinco al soltar; y en ningún cuadro pasa
        junto a la cadera ni a la panza. Yéndose a colgar en cuanto soltaba, la mano cruzaba por delante de la cadera con
        el codo doblado y los dedos hacia ella: a la actriz, de brazos cortos y hombros angostos, le pasaba hasta 6 cm
        por dentro del pantalón y el vestir se la sacaba de golpe (MANO_A_BRINCOS: 7 cm en un cuadro; 128, cuadros 38 a
        40), y al actor alto le rozaba la orilla de la playera (visto de cerca)."""
        from sports import bateo_lab3d as B, manos_lab3d as M, talla_lab3d
        punto = lambda a, b: sum(x * y for x, y in zip(a, b))
        resta = lambda a, b: tuple(x - y for x, y in zip(a, b))
        angulo = lambda a, b: math.degrees(math.acos(max(-1.0, min(1.0, punto(M._uni(a), M._uni(b))))))

        def entre_segmentos(p1, q1, p2, q2):
            """Lo menos que hay entre dos segmentos, a puro muestreo (basta para medir centímetros)."""
            return min(math.dist(M._mas(p1, resta(q1, p1), i / 24), M._mas(p2, resta(q2, p2), j / 24)) for i in range(25) for j in range(25))

        medidas = _cuerpos()
        fps = 30
        cuadros = list(range(-28, 260))
        sueltas = [B.pose(k / fps)["suelta"] for k in cuadros]
        # cuándo: con las dos manos hasta que los brazos van largos (0.06 s); la suelta enseguida y ya no lo vuelve a tomar
        self.assertTrue(0.06 < B.SUELTA < 0.125, B.SUELTA)
        self.assertEqual(max(v for v, k in zip(sueltas, cuadros) if k / fps <= B.SUELTA), 0.0)
        self.assertEqual(B.pose(0.06)["suelta"], 0.0)
        self.assertEqual(sueltas[-1], 1.0)
        self.assertEqual(B.pose(B.SUELTA + B.SE_VA)["suelta"], 1.0)
        pasos = [b - a for a, b in zip(sueltas, sueltas[1:])]
        self.assertGreaterEqual(min(pasos), 0.0)
        self.assertGreaterEqual(B.SE_VA, 0.3)                                     # sin prisa: tres décimas o más
        self.assertLess(max(pasos), 1.6 / (B.SE_VA * fps))                        # y sin escalones
        for nombre, quien in medidas.items():
            alcance = quien["brazo"] + quien["antebrazo"]
            rastro = {"l": [], "r": []}
            antes = None
            for k in cuadros:
                p = B.pose(k / fps)
                b = B.brazos(quien, p)
                self.assertEqual(b["suelta"], p["suelta"])
                m = b["r"]
                # la mano va con su antebrazo: ni la muñeca ni el giro del antebrazo pasan de lo que pueden, tampoco al
                # soltar, y de un cuadro al siguiente no brincan (del último cuadro en el mango al primero ya suelta, tampoco)
                ante = resta(m["muneca"], m["codo"])
                flexion, desvio = M.doblez(ante, m["dedos"], m["palma"], "r")
                gira = M.giro(resta(m["codo"], m["hombro"]), ante, m["dedos"], m["palma"], "r")
                self.assertEqual(M.sobra(flexion, desvio), 0.0, (nombre, k, flexion, desvio))
                self.assertEqual(M.sobra_giro(gira), 0.0, (nombre, k, gira))
                if antes is not None:
                    self.assertLess(math.hypot(flexion - antes[0], desvio - antes[1]), M.MAX_SALTO_MUNECA, (nombre, k))
                    self.assertLess(abs(gira - antes[2]), M.MAX_SALTO_GIRO, (nombre, k))
                antes = (flexion, desvio, gira)
                if p["suelta"] > 0.0:
                    # y quien lo actúa pone su muñeca donde va esa: el agarre de esos cuadros es el de la mano que se va
                    va = M.muneca_de(m["centro"], m["dedos"], m["palma"], M.PALMA * quien["nudillo"], quien["palma"], B.R_MANGO)
                    self.assertLess(math.dist(va, m["muneca"]), 1e-6, (nombre, k))
                self.assertLess(m["falta"], 1e-6, (nombre, k))                    # su muñeca le queda al alcance
                self.assertAlmostEqual(math.dist(m["hombro"], m["codo"]), quien["brazo"], places=6, msg=(nombre, k))
                self.assertAlmostEqual(math.dist(m["codo"], m["muneca"]), quien["antebrazo"], places=6, msg=(nombre, k))
                codo = 180.0 - angulo(resta(m["codo"], m["hombro"]), resta(m["muneca"], m["codo"]))
                self.assertGreater(codo, M.CODO_CERRADO, (nombre, k))
                for lado in "lr":
                    rastro[lado].append(b[lado]["muneca"])
                # ya que se apartó del mango, el bate no le pasa por ese brazo
                if k / fps > B.SUELTA + 0.1:
                    punta = M._mas(b["pomo"], b["bate"], B.LARGO)
                    cerca = min(entre_segmentos(b["pomo"], punta, m["hombro"], m["codo"]), entre_segmentos(b["pomo"], punta, m["codo"], m["muneca"]))
                    self.assertGreater(cerca, 0.11, (nombre, k))
            # su muñeca no da tirones al soltarlo ni al irse a colgar: de un cuadro al siguiente su paso no cambia más de
            # lo que cambia el de la otra mano, la que lleva el bate, en lo más recio del swing (mientras van las dos en el
            # mango, la de arriba recorre más: eso lo miden las pruebas del swing)
            paso = {lado: [math.dist(a, b) for a, b in zip(v, v[1:])] for lado, v in rastro.items()}
            cambia = {lado: [abs(b - a) for a, b in zip(v, v[1:])] for lado, v in paso.items()}
            ya = [i for i, k in enumerate(cuadros[1:-1]) if k / fps > B.SUELTA - 1 / fps]         # desde el último cuadro en que lo lleva
            self.assertLessEqual(max(cambia["r"][i] for i in ya), 1.2 * max(cambia["l"]), nombre)
            # y al soltar sigue al mango en vez de frenarse en seco: en los cuadros que siguen no pierde, de uno al
            # siguiente, más de la mitad de su paso
            al_soltar = [i for i, k in enumerate(cuadros[:-1]) if B.SUELTA - 1 / fps < k / fps < B.SUELTA + 0.1]
            self.assertEqual(len(al_soltar), 4)
            for i in al_soltar:
                self.assertGreater(paso["r"][i], 0.5 * paso["r"][i - 1], (nombre, cuadros[i]))
            # mientras termina el swing va recogida delante del cuerpo: el brazo alto cuelga del hombro, el codo va doblado
            # (sin cerrarse) y el antebrazo apunta al frente de su pecho, algo hacia abajo
            for t in (B.SUELTA + B.SE_VA, B.ASIENTA[0]):
                p = B.pose(t)
                m = B.brazos(quien, p)["r"]
                alto_r, ante = resta(m["codo"], m["hombro"]), resta(m["muneca"], m["codo"])
                self.assertLess(angulo(alto_r, (0.0, 0.0, -1.0)), 25.0, (nombre, t))
                self.assertTrue(50.0 < angulo(alto_r, ante) < 90.0, (nombre, t, angulo(alto_r, ante)))
                al_frente = M._por(B.torso(p["giro"], 0.0), (0.0, -1.0, 0.0))
                self.assertLess(angulo(ante, al_frente), 45.0, (nombre, t))
                self.assertLess(ante[2], 0.0, (nombre, t))
            # y ya que se enderezó, cuelga a su lado: la muñeca abajo del hombro, casi a plomo, con el codo apenas doblado
            # y la mano derecha a su antebrazo, con la palma hacia la pierna
            for t in (B.ASIENTA[1], 2.0, 5.0):
                p = B.pose(t)
                m = B.brazos(quien, p)["r"]
                baja = resta(m["muneca"], m["hombro"])
                self.assertLess(baja[2], -0.9 * alcance, (nombre, t))
                self.assertLess(math.hypot(baja[0], baja[1]), 0.4 * alcance, (nombre, t))
                self.assertLess(angulo(m["dedos"], resta(m["muneca"], m["codo"])), 15.0, (nombre, t))
                hacia_adentro = M._por(B.torso(p["giro"], 0.0), (1.0, 0.0, 0.0))          # de su costado derecho hacia el cuerpo
                self.assertLess(angulo(m["palma"], hacia_adentro), 50.0, (nombre, t))
        # Y desde que la suelta, la mano no pasa junto a la cadera ni a la panza de nadie: en todo el camino va tan lejos de
        # la cadera como cuando ya cuelga a su lado, o más, y a más de `manos_lab3d.LIBRE` del tronco. Se mide como la
        # lleva cada quien: el brazo del muñeco, con sus medidas, va de donde el swing pone la muñeca de quien lo actúa a
        # donde pone la suya (`_swing_del_laboratorio`), y quien lo actúa pasa de seguir esa muñeca a llevar el brazo con
        # esos rumbos desde su hombro, abierto lo que piden sus hombros (`actuacion_lab3d.con_sus_rumbos`): se prueba de
        # una punta a la otra de ese cambio. De la mano cuentan la muñeca, los nudillos y la punta de los dedos
        propio, alto_cadera = medidas[None], 0.94
        for nombre, quien in medidas.items():
            alcance = quien["brazo"] + quien["antebrazo"]
            libra = {"camino": (math.inf, None), "colgada": (math.inf, None)}
            for k in cuadros:
                p = B.pose(k / fps)
                if p["suelta"] == 0.0:
                    continue
                rota = B.torso(p["giro"], p["inclina"])
                al_torso = tuple(zip(*rota))
                del_muneco, suyo = B.brazos(propio, p)["r"], B.brazos(quien, p)["r"]
                va = M._mas(M._mas(suyo["muneca"], suyo["muneca"], -p["suelta"]), del_muneco["muneca"], p["suelta"])
                polo = M._uni(M._mas(M._mas(suyo["polo"], suyo["polo"], -p["suelta"]), del_muneco["polo"], p["suelta"]))
                codo, va, _ = M.codo_de(del_muneco["hombro"], va, propio["brazo"], propio["antebrazo"], polo)
                alto_m, bajo_m = resta(codo, del_muneco["hombro"]), resta(va, codo)
                alto_s, bajo_s = M.con_sus_hombros(suyo["hombro"], del_muneco["hombro"], va, alto_m, bajo_m, alcance, "r",
                                                   (0.0, 0.0, 1.0), M._por(rota, (1.0, 0.0, 0.0)))
                con_sus_rumbos = M.brazo_con(suyo["hombro"], alto_s, bajo_s, quien["brazo"], quien["antebrazo"])
                sigue = M.codo_de(suyo["hombro"], va, quien["brazo"], quien["antebrazo"], polo)[1]
                for parte in (0.0, 0.25, 0.5, 0.75, 1.0):
                    muneca = M._mas(M._mas(sigue, sigue, -parte), con_sus_rumbos, parte)
                    su_codo, muneca, _ = M.codo_de(suyo["hombro"], muneca, quien["brazo"], quien["antebrazo"], polo)
                    dedos = M._uni(resta(muneca, su_codo))
                    for a_lo_largo in (0.0, 1.0, 2.0):
                        punto = M._mas(muneca, dedos, a_lo_largo * quien["nudillo"])
                        donde = (nombre, k, parte, a_lo_largo)
                        tramo = "camino" if k / fps <= B.ASIENTA[1] else "colgada"
                        libra[tramo] = min(libra[tramo], (B.libra_la_cadera(p, alto_cadera, punto, talla_lab3d.talla(nombre)), donde))
                        self.assertLess(M.hondo_en_tronco(M._por(al_torso, punto), M.TRONCO), -M.LIBRE, donde)
            # 30 dic: la cadera es la de quien lo actúa, a su talla del laboratorio (`libra_la_cadera(..., talla)`). Al muñeco
            # y al actor alto la mano nunca les pasa más cerca que cuando ya cuelga (0.083 y 0.058; 0.092 y 0.069); a la actriz,
            # que ahora lleva el hombro 9 centésimas abajo del del muñeco, le pasa a 0.029 a medio recoger (cuadro 10) y le
            # cuelga a 0.038: libra en todo el camino lo que antes se le pedía al colgar
            self.assertGreater(libra["colgada"][0], 0.02, libra)
            self.assertGreater(libra["camino"][0], 0.02, libra)
            if nombre != "rain":
                self.assertGreaterEqual(libra["camino"][0], libra["colgada"][0], libra)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("bateo_lab3d.SUELTA", "suelta la mano de arriba", "bateo_lab3d.RECOGIDA", "bateo_lab3d.libra_la_cadera"):
            self.assertIn(clave, guia)

    def test_las_piernas_del_bateador_alcanzan_el_piso(self):
        """29 dic. Al medir dónde le quedan las rodillas salió que la pierna de adelante no alcanzaba su pie en 11 cuadros:
        al dar el paso, con la cadera todavía arriba, le faltaban hasta 1.3 cm (4 cuadros) y, al enderezarse, la cadera
        subía antes de que ese pie regresara y le faltaban hasta 2.5 cm (7 cuadros). El muñeco estira la pierna hasta
        donde da (`personaje3d._ik`: 0.995 de su largo) y el pie se queda corto: flota. Es la cuenta de producción
        (`personaje3d.swing_bate`), que aquí ya no se copia: la cadera se hunde al dar el paso y se endereza conforme el
        pie de adelante regresa. Ninguna pierna va nunca más estirada que de pie, con las rodillas sin trabar, y la
        cadera sube y baja sin tirones."""
        from sports import bateo_lab3d as B, piernas_lab3d
        alto = B.MUSLO + B.PIERNA + 0.07                                          # `Personaje.alto_cadera`, en tamaños
        larga = B.MUSLO + B.PIERNA
        de_pie = (alto - B.DESCANSA - piernas_lab3d.CADERA - B.PISO) / larga
        self.assertLess(de_pie, 0.995)                                            # de pie el muñeco sí alcanza el piso
        cuadros = list(range(-28, 260))
        alturas = []
        for k in cuadros:
            pn = B.piernas(B.pose(k / 30), alto)
            alturas.append(pn["raiz"][1])
            for lado, sx in (("l", 1.0), ("r", -1.0)):
                cadera = (pn["raiz"][0] + sx * piernas_lab3d.SEPARA, 0.0, pn["raiz"][1] - piernas_lab3d.CADERA)
                self.assertLessEqual(math.dist(cadera, pn["pie_" + lado]) / larga, de_pie + 2e-4, (k, lado))
        # la cadera: se hunde al dar el paso (la pierna de adelante va larga, no trabada), no sube mientras ese pie sigue
        # plantado lejos y llega a su altura de pie al asentarse; de un cuadro al siguiente su paso cambia poco
        a = dict(zip(cuadros, alturas))
        self.assertLess(a[-5], a[-20] - 0.02)
        self.assertLess(a[int(B.ASIENTA[0] * 30) + 1] - a[9], 0.002)
        self.assertAlmostEqual(alturas[-1], alto - B.DESCANSA, places=6)
        self.assertAlmostEqual(a[int(B.ASIENTA[1] * 30) + 1], alto - B.DESCANSA, places=6)
        pasos = [y - x for x, y in zip(alturas, alturas[1:])]
        self.assertLess(max(abs(x) for x in pasos), 0.012)
        self.assertLess(max(abs(y - x) for x, y in zip(pasos, pasos[1:])), 0.003)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("bateo_lab3d.piernas", "la pierna de adelante no alcanzaba"):
            self.assertIn(clave, guia)

    def test_el_bateador_sabe_donde_tiene_la_cadera_y_los_muslos(self):
        """29 dic. El swing del laboratorio se diseña sin Blender y solo conocía el tronco del muñeco, de la cintura para
        arriba (`manos_lab3d.TRONCO`): nada le decía que la mano que suelta el bate cruzaba por dentro del pantalón de
        quien lo actúa. `bateo_lab3d.rodillas` dice dónde va cada rodilla en cada pose (la cuenta con que el swing posa las
        piernas del muñeco) y `bateo_lab3d.libra_la_cadera`, lo que le falta a un punto para tocar la cadera o un muslo,
        con todo y ropa. Las rodillas de la cuenta quedan donde se midieron las de la actriz al terminar el swing (128,
        cuadros 32 a 44, en Blender)."""
        from sports import bateo_lab3d as B, piernas_lab3d
        produccion = (ROOT / "sports" / "personaje3d.py").read_text(encoding="utf-8")
        self.assertIn("self.muslo_l, self.pierna_l = 0.44 * s, 0.43 * s", produccion)     # las piernas del muñeco
        self.assertIn("self.alto_cadera = self.muslo_l + self.pierna_l + 0.07 * s", produccion)
        self.assertEqual((B.MUSLO, B.PIERNA), (0.44, 0.43))
        alto = B.MUSLO + B.PIERNA + 0.07
        caderas = {"l": (piernas_lab3d.SEPARA, 0.0, -piernas_lab3d.CADERA), "r": (-piernas_lab3d.SEPARA, 0.0, -piernas_lab3d.CADERA)}
        for k in range(-28, 160):
            p = B.pose(k / 30)
            pn, rodillas = B.piernas(p, alto), B.rodillas(p, alto)
            for lado in "lr":
                # cada rodilla, a un muslo de su cadera y a una pierna de su tobillo, y nunca atrás de la línea que los une
                pie = pn["pie_" + lado]
                tobillo = (pie[0] - pn["raiz"][0], pie[1], pie[2] - pn["raiz"][1])
                self.assertAlmostEqual(math.dist(caderas[lado], rodillas[lado]), B.MUSLO, places=6, msg=(k, lado))
                self.assertAlmostEqual(math.dist(rodillas[lado], tobillo), B.PIERNA, places=6, msg=(k, lado))
                medio = tuple(c + (t - c) * B.MUSLO / (B.MUSLO + B.PIERNA) for c, t in zip(caderas[lado], tobillo))
                self.assertLessEqual(rodillas[lado][1], medio[1] + 1e-9, (k, lado))
        fin = B.rodillas(B.pose(0.3), alto)                   # como se midieron en Blender, con el paso dado y el peso adelante
        self.assertLess(math.dist(fin["l"], (0.278, -0.104, -0.417)), 0.02, fin)
        self.assertLess(math.dist(fin["r"], (-0.219, -0.279, -0.347)), 0.02, fin)
        # lo que libra: en la cadera misma y a medio muslo entra todo su grueso; por fuera del muslo falta lo que hay a
        # su eje menos el grueso; y lo que queda arriba de la cintura ya no es cadera (eso lo mide el tronco)
        p = B.pose(0.3)
        self.assertTrue(0.13 <= B.GRUESO_DE_CADERA <= 0.17, B.GRUESO_DE_CADERA)
        self.assertAlmostEqual(B.libra_la_cadera(p, alto, caderas["l"]), -B.GRUESO_DE_CADERA, places=6)
        self.assertAlmostEqual(B.libra_la_cadera(p, alto, (0.0, 0.0, -piernas_lab3d.CADERA)), -B.GRUESO_DE_CADERA, places=6)
        medio_muslo = tuple((a + b) / 2 for a, b in zip(caderas["r"], fin["r"]))
        self.assertAlmostEqual(B.libra_la_cadera(p, alto, medio_muslo), -B.GRUESO_DE_CADERA, places=6)
        self.assertAlmostEqual(B.libra_la_cadera(p, alto, (medio_muslo[0] - 0.4, medio_muslo[1], medio_muslo[2])),
                               0.4 * math.hypot(fin["r"][1] - caderas["r"][1], fin["r"][2] - caderas["r"][2]) / B.MUSLO - B.GRUESO_DE_CADERA,
                               places=6)
        self.assertGreater(B.libra_la_cadera(p, alto, (0.0, -0.1, 0.3)), 0.15)
        # y cuenta la pierna de cada pose: ya de pie, donde tenía la rodilla derecha al terminar el swing no hay nada
        self.assertAlmostEqual(B.libra_la_cadera(p, alto, fin["r"]), -B.GRUESO_DE_CADERA, places=6)
        self.assertGreater(B.libra_la_cadera(B.pose(5.0), alto, fin["r"]), 0.1)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("bateo_lab3d.rodillas", "bateo_lab3d.libra_la_cadera"):
            self.assertIn(clave, guia)

    def test_el_bate_del_laboratorio_no_da_tirones(self):
        """29 dic, medido cuadro a cuadro en el swing de producción (128): al cortar el meneo de la espera el bate daba un
        tirón de 2.9 grados; el swing arrancaba a toda velocidad desde quieto; al terminar se frenaba en seco (de 17 grados
        por cuadro a 0); al bajarlo daba media vuelta de golpe (92 grados y un metro en la punta en un cuadro); y el
        bateador se enderezaba en un cuarto de segundo. En el swing del laboratorio el bate arranca desde quieto, va más
        rápido al cruzar el plato, se frena poco a poco hasta quedar al frente, ya solo en la mano de adelante (la de
        arriba lo suelta después del golpe), y de ahí baja sin prisa hasta quedar a su lado."""
        from sports import bateo_lab3d as B, manos_lab3d as M
        punto = lambda a, b: sum(x * y for x, y in zip(a, b))
        angulo = lambda a, b: math.degrees(math.acos(max(-1.0, min(1.0, punto(M._uni(a), M._uni(b))))))
        fps = 30
        tiempos = [k / fps for k in range(-28, 260)]
        rumbos = [B.pose(t)["bate"] for t in tiempos]
        gira = [angulo(a, b) for a, b in zip(rumbos, rumbos[1:])]                 # grados por cuadro
        self.assertLess(gira[0], 0.5)                                             # arranca desde quieto
        antes_del_swing = [i for i, t in enumerate(tiempos[:-2]) if t < -0.25]
        self.assertLess(max(abs(gira[i + 1] - gira[i]) for i in antes_del_swing), 1.5)      # sin tirón al acabar la espera
        pico = max(range(len(gira)), key=gira.__getitem__)
        self.assertLess(abs(tiempos[pico]), 0.1)                                  # lo más rápido, al cruzar el plato
        self.assertTrue(25.0 < gira[pico] < 60.0, gira[pico])
        golpe = B.pose(0.0)["bate"]
        self.assertLess(golpe[1], -0.9)                                           # atravesado sobre el plato
        self.assertLess(abs(golpe[2]), 0.2)                                       # y acostado
        despues = [i for i, t in enumerate(tiempos[:-2]) if t > 0.03]
        # se frena poco a poco, no en seco. Al bajar las manos del final a la altura del hombro (29 dic) el bate recorre 18
        # grados menos después de pasar derecho hacia arriba y, con el mismo tiempo para llegar, perdía 8.5 grados por cuadro
        # de un cuadro al otro y luego flotaba diez cuadros; con el final más temprano no pierde más de 7
        self.assertLess(max(gira[i] - gira[i + 1] for i in despues), 7.5)
        self.assertGreater(B.ASIENTA[0], B.FINAL)                                 # llega a su final antes de asentarse
        # y llega frenándose parejo, hasta quedar quieto un momento en su final: llegaba con un frenón (de 4.8 grados
        # por cuadro a 0.6) y rebotaba 2 grados en un cuadro (medido en la escena del 128 ya con este swing, 29 dic)
        llegando = [i for i in range(len(tiempos) - 2) if tiempos[i] > 0.25 and tiempos[i + 2] <= B.ASIENTA[0] + 1e-9]
        self.assertLess(max(gira[i] - gira[i + 1] for i in llegando), 2.0)        # sin frenón
        self.assertLess(max(gira[i + 1] - gira[i] for i in llegando), 0.05)       # y sin volver a acelerar: no rebota
        self.assertLess(gira[llegando[-1] + 1], 0.05)                             # quieto antes de empezar a bajarlo
        self.assertLess(max(gira[i] for i, t in enumerate(tiempos[:-1]) if t > B.FINAL), 8.0)    # ya no hay media vuelta de golpe
        asentado = [i for i, t in enumerate(tiempos[:-2]) if t > B.ASIENTA[1]]     # y ya asentado solo acompaña al cuerpo
        self.assertLess(max(gira[i] for i in asentado), 1.5)
        self.assertLess(max(abs(gira[i + 1] - gira[i]) for i in asentado), 0.3)
        self.assertGreaterEqual(B.ASIENTA[1] - B.ASIENTA[0], 0.45)                # se asienta sin prisa (producción: 0.26 s)
        # las manos: aceleran hasta el golpe y se frenan después, sin escalones (producción las corría de 2.5 en 2.5 cm)
        medidas = _cuerpos()
        manos = [B.brazos(medidas[None], B.pose(t))["agarre"] for t in tiempos]   # por dónde pasan, vistas desde la cadera
        paso = [math.dist(a, b) for a, b in zip(manos, manos[1:])]
        cambia = [b - a for a, b in zip(paso, paso[1:])]
        en_el_swing = [c for c, t in zip(cambia, tiempos) if -0.3 < t < 0.3 and abs(c) > 0.002]
        vueltas = sum(1 for a, b in zip(en_el_swing, en_el_swing[1:]) if a * b < 0)
        self.assertLessEqual(vueltas, 3, en_el_swing)
        # el cuerpo: el torso y la cabeza arrancan sin tirón (la cabeza daba uno de 1.8 grados en un cuadro) y siguen sin
        # ninguno mientras espera y carga; de ahí en adelante el torso ya se suelta para el swing
        self.assertLess(B.ESPERA, B.CARGA)
        for canal in ("giro", "cabeza_gira", "inclina"):
            v = [B.pose(t)[canal] for t in tiempos]
            paso = [b - a for a, b in zip(v, v[1:])]
            self.assertLess(abs(paso[0]), 0.2, canal)
            self.assertLess(max(abs(b - a) for (a, b), t in zip(zip(paso, paso[1:]), tiempos[2:]) if t < B.CARGA), 1.0, canal)
        # los pies: cada uno en su sitio mientras apoya, nunca bajo el piso, y al final juntos y de pie
        alto = 0.94
        izq = [B.piernas(B.pose(t), alto) for t in tiempos]
        for a, b, t in zip(izq, izq[1:], tiempos):
            for pie in ("pie_l", "pie_r"):
                self.assertGreaterEqual(b[pie][2], B.PISO - 1e-9, (pie, t))
            if a["pie_l"][2] <= B.PISO + 1e-9 and b["pie_l"][2] <= B.PISO + 1e-9:
                self.assertLess(abs(b["pie_l"][0] - a["pie_l"][0]), 1e-9, t)      # el pie de adelante no resbala
        fin = izq[-1]
        self.assertAlmostEqual(fin["pie_l"][2], B.PISO, places=6)
        self.assertAlmostEqual(fin["pie_r"][2], B.PISO, places=6)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("bateo_lab3d.pose", guia)

    def test_el_bateador_ya_asentado_no_se_queda_tieso(self):
        """29 dic. Después del swing el bateador del laboratorio se queda con el bate en la mano de adelante, abajo y a su
        lado (no brinca con él, como en producción), hasta que acaba la escena, que puede durar cinco segundos más. No se queda de
        estatua: respira, pasa el peso de una pierna a la otra, voltea a la cámara con el cuerpo, asiente y vuelve a
        mirar hacia donde se fue la pelota. Se mide como lo mide el control (ESCENA_QUIETA: dos segundos sin que las manos
        ni la cara se muevan 0.03 tamaños), y queda de pie con las rodillas sin trabar y los pies en su sitio."""
        from sports import bateo_lab3d as B, manos_lab3d as M
        medidas = _cuerpos()
        quien, fps, alto = medidas[None], 30, 0.94
        rastro = []
        for k in range(-28, 260, 5):                                              # cada 5 cuadros, como el control
            p = B.pose(k / fps)
            b, pn = B.brazos(quien, p), B.piernas(p, alto)
            cabeza = M._giro_xyz((math.radians(p["cabeza"]), 0.0, math.radians(p["cabeza_gira"])))
            cara = M._mas((0.0, 0.0, 0.58), M._por(cabeza, (0.0, -0.12 * 1.16, 0.1 * 1.16)))      # el punto que mide el control
            raiz = (pn["raiz"][0], 0.0, pn["raiz"][1])
            rastro.append([M._mas(raiz, q) for q in (b["l"]["muneca"], b["r"]["muneca"], M._por(B.torso(p["giro"], p["inclina"]), cara))])
        n = 12                                                                    # dos segundos de muestras
        for i in range(len(rastro) - n + 1):
            v = rastro[i:i + n]
            mueve = max(max(math.dist(x[j], v[0][j]) for x in v) for j in range(3))
            self.assertGreater(mueve, 0.03 * 1.15, -28 + 5 * i)                   # con margen sobre lo que pide el control
        # voltea a la cámara y regresa: la cabeza, vista desde el mundo, pasa de mirar al campo a mirar al frente, sin tirones
        despues = [B.pose(k / fps) for k in range(int(B.ASIENTA[1] * fps) + 1, 260)]
        al_mundo = [p["giro"] + p["cabeza_gira"] for p in despues]
        self.assertGreater(max(al_mundo), 60.0)
        self.assertLess(min(al_mundo), 15.0)
        pasos = [b - a for a, b in zip(al_mundo, al_mundo[1:])]
        self.assertLess(max(abs(x) for x in pasos), 7.0)                          # no voltea de golpe
        self.assertLess(max(abs(b - a) for a, b in zip(pasos, pasos[1:])), 1.0)   # ni con tirones
        asiente = [p["cabeza"] for p in despues]
        self.assertGreater(max(asiente) - min(asiente), 4.0)                      # y asiente
        # de pie, con las rodillas sin trabar y el peso yendo de un lado al otro; los pies no se mueven de su sitio
        fin = [B.piernas(p, alto) for p in despues]
        muslo, pierna = 0.44, 0.43                                                # las del muñeco (`personaje3d.Personaje`)
        for q in fin[int(0.8 * fps):]:
            for sx, pie in ((1, "pie_l"), (-1, "pie_r")):
                largo = math.dist((q["raiz"][0] + sx * 0.1, 0.0, q["raiz"][1] - 0.04), q[pie])
                dobla = 180.0 - math.degrees(math.acos((muslo ** 2 + pierna ** 2 - largo ** 2) / (2 * muslo * pierna)))
                self.assertTrue(8.0 < dobla < 18.0, dobla)                        # ni trabadas ni agachado
        lados = [q["raiz"][0] for q in fin]
        self.assertGreater(max(lados) - min(lados), 0.01)
        self.assertLess(max(abs(b - a) for a, b in zip(lados, lados[1:])), 0.002)
        for q in fin:
            for pie in ("pie_l", "pie_r"):
                self.assertEqual(q[pie], fin[0][pie])
                self.assertAlmostEqual(q[pie][2], B.PISO, places=9)
        self.assertIn("bateo_lab3d.asentado", guia := (ROOT / "CALIDAD.md").read_text(encoding="utf-8"))
        self.assertIn("ESCENA_QUIETA", guia)

    def test_el_swing_del_laboratorio_no_pasa_por_la_cabeza_ni_mete_los_brazos_en_el_tronco(self):
        """29 dic. Al escribir el swing del laboratorio, medido cuadro por cuadro: el bate que baja del hombro para
        asentarse le pasaba por la cabeza a los tres cuerpos (hasta 35 mm adentro con las medidas de Rain, que tiene la
        cabeza más ancha que los hombros), porque el torso regresa mientras el bate se endereza; ahora baja por el lado
        de afuera. Y los codos salen hacia donde el brazo no entra en el tronco: producción sacaba las manos del pecho a
        empujones de 2.5 cm. Con el final a una mano se mide igual, en todos los cuadros: el bate no pasa por la cabeza ni
        por el tronco, y ni el brazo que lo lleva ni el que lo soltó y baja a colgar entran en el tronco."""
        from sports import bateo_lab3d as B, manos_lab3d as M
        medidas = _cuerpos()
        resta = lambda a, b: tuple(x - y for x, y in zip(a, b))
        for nombre, quien in medidas.items():
            for k in range(-28, 260):
                p = B.pose(k / 30)
                self.assertGreater(B.libra_la_cabeza(quien, p), 0.02, (nombre, k))
                # y el bate, de las manos a la punta, queda a más de 2 cm del tronco
                b = B.brazos(quien, p)
                al_torso = tuple(zip(*B.torso(p["giro"], p["inclina"])))
                libre = 2.5 * B.SEPARA * quien["nudillo"] + 0.1          # hasta aquí lo cubren las manos
                for j in range(33):
                    a_lo_largo = B.LARGO * j / 32
                    if a_lo_largo > libre:
                        grueso = B.GRUESO[0] + (B.GRUESO[1] - B.GRUESO[0]) * j / 32
                        q = M._por(al_torso, M._mas(b["pomo"], b["bate"], a_lo_largo))
                        self.assertLess(M.hondo_en_tronco(q, M.TRONCO), -grueso - 0.02, (nombre, k, j))
        # la cuenta: un bate parado justo bajo la barbilla la atraviesa (negativo) y, lejos, da lo que le falta para tocarla
        quien = medidas[None]
        alcance = quien["brazo"] + quien["antebrazo"]
        p = dict(B.pose(-0.9), bate=(0.0, 0.0, 1.0), giro=0.0, inclina=0.0)
        centro = tuple(a + b for a, b in zip(quien["barbilla"], B.CABEZA[0]))
        bajo = (centro[0], centro[1] - quien["hombro"][1], -0.3 * alcance)
        p["manos"] = tuple(v / alcance for v in bajo)
        self.assertLess(B.libra_la_cabeza(quien, p), -B.CABEZA[1] + 0.01)
        p["manos"] = ((centro[0] + 0.5) / alcance, bajo[1] / alcance, bajo[2] / alcance)
        self.assertAlmostEqual(B.libra_la_cabeza(quien, p), 0.5 - B.CABEZA[1] - 0.05, delta=0.03)       # menos su grueso
        # el tronco del muñeco es el que mide el control (BRAZO_ATRAVIESA_CUERPO): el eje de cada brazo le queda libre
        for k in range(-28, 260):
            p = B.pose(k / 30)
            b = B.brazos(quien, p)
            al_torso = tuple(zip(*B.torso(p["giro"], p["inclina"])))
            for lado in "lr":
                m = b[lado]
                for desde, hasta, partes in ((m["codo"], m["muneca"], range(6)), (m["hombro"], m["codo"], range(2, 6))):
                    for j in partes:
                        q = M._por(al_torso, M._mas(desde, resta(hasta, desde), j / 5))
                        self.assertLess(M.hondo_en_tronco(q, M.TRONCO), -M.LIBRE, (lado, k))
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("bateo_lab3d.libra_la_cabeza", guia)

    def test_ni_el_bate_ni_los_punos_se_ven_junto_a_la_cara_de_quien_batea(self):
        """29 dic. Visto desde la cámara de verdad de la escena del 128 (cuadros recortados sobre la cabeza y cuadros
        enteros): al terminar el swing con las dos manos, los puños quedaban a la altura de la boca y pegados al perfil
        de la cara; al bajarlos frente al hombro, quedaba 1 cm de aire entre el puño de arriba y la barbilla; y al
        bajarlos más, era el bate el que subía pegado al perfil y, ya asentado, el barril quedaba junto a la mejilla.
        Nada tocaba ni tapaba la cara, pero se leía como si tuviera el bate en la boca. La causa: la cámara ve al
        bateador de perfil, por su lado derecho, y lo que queda del otro lado del cuerpo se le encima a la cara en la
        imagen (y una cámara que mira 20 grados hacia abajo ve 7 cm más arriba lo que queda 20 cm más lejos).
        `bateo_lab3d.junto_a_la_cara` mide eso mismo: en la imagen de una cámara, lo menos que hay del perfil de la cara
        a lo que se ve de los puños y del bate. Del golpe en adelante, con el muñeco y con cada actor, desde las cámaras
        de las cinco escenas de bateo de la cola, queda más de lo que pide `LIBRE_DE_LA_CARA`: por eso la mano de arriba
        suelta el bate y la de abajo se lo lleva al frente. Mientras espera el lanzamiento no se mide: ahí las manos van
        junto al hombro de atrás, como en cualquier bateador."""
        from sports import bateo_lab3d as B, manos_lab3d as M
        medidas = _cuerpos()
        self.assertEqual(len(B.CAMARAS), 5)
        self.assertEqual(set(B.LIBRE_DE_LA_CARA), {"puño-barbilla", "puño-cara", "bate-cara", "bate-barbilla"})
        self.assertGreaterEqual(min(B.LIBRE_DE_LA_CARA.values()), 0.05)
        for nombre, quien in medidas.items():
            for k in range(0, 260):
                p = B.pose(k / 30)
                for az, el in B.CAMARAS:
                    for par, claro in B.junto_a_la_cara(quien, p, az, el).items():
                        self.assertGreater(claro, B.LIBRE_DE_LA_CARA[par], (nombre, k, az, el, par))
        # la cuenta, con el torso derecho, la cabeza al frente y el bate parado
        quien = medidas[None]
        alcance = quien["brazo"] + quien["antebrazo"]
        (bx, by, bz), (_, hy, hz) = quien["barbilla"], quien["hombro"]
        derecho = dict(B.pose(-0.9), bate=(0.0, 0.0, 1.0), giro=0.0, inclina=0.0, cabeza=0.0, cabeza_gira=0.0, suelta=0.0)
        con_manos_en = lambda x, y, z: dict(derecho, manos=(x / alcance, (y - hy) / alcance, (z - hz) / alcance))
        media = 0.5 * B.SEPARA * quien["nudillo"]                    # del agarre al centro de cada puño, a lo largo del bate
        # con las manos frente a la boca, la cámara de enfrente ve los puños encimados a la cara
        ve = B.junto_a_la_cara(quien, con_manos_en(bx, by - 0.12, bz + 0.03), 0.0, 0.0)
        self.assertLess(min(ve["puño-cara"], ve["puño-barbilla"]), 0.0)
        # a un lado y a la altura de la barbilla: lo que hay de la barbilla al puño de abajo, menos medio puño
        ve = B.junto_a_la_cara(quien, con_manos_en(bx + 0.5, by - 0.12, bz + media), 0.0, 0.0)
        self.assertAlmostEqual(ve["puño-barbilla"], 0.5 - 0.5 * quien["nudillo"], places=6)
        self.assertGreater(ve["bate-cara"], 0.4)
        # la cámara no ve fondo: lo que queda más cerca de ella se ve más abajo si mira desde arriba y más arriba si mira
        # desde abajo (20 cm más cerca: 7 cm con la cámara 20 grados arriba)
        abajo = con_manos_en(bx, by - 0.2, bz - 0.2)
        de_frente = B.junto_a_la_cara(quien, abajo, 0.0, 0.0)["puño-barbilla"]
        self.assertGreater(B.junto_a_la_cara(quien, abajo, 0.0, 20.0)["puño-barbilla"], de_frente + 0.03)
        self.assertLess(B.junto_a_la_cara(quien, abajo, 0.0, -15.0)["puño-barbilla"], de_frente - 0.03)
        # lo que el cuerpo tapa no cuenta: los puños detrás de la espalda no se ven desde enfrente
        ve = B.junto_a_la_cara(quien, con_manos_en(0.0, 0.25, hz - 0.2), 0.0, 0.0)
        self.assertEqual(ve["puño-cara"], math.inf)
        self.assertEqual(ve["puño-barbilla"], math.inf)
        # ni la cara que la cámara no ve: con los puños junto a la oreja, de lado se ven junto a la cara; por detrás, la
        # cabeza tapa la cara y no hay nada que medir
        junto_a_la_oreja = con_manos_en(bx + 0.25, by + 0.25, bz + 0.05)
        self.assertLess(B.junto_a_la_cara(quien, junto_a_la_oreja, 90.0, 0.0)["puño-cara"], 0.3)
        self.assertEqual(set(B.junto_a_la_cara(quien, junto_a_la_oreja, 180.0, 0.0).values()), {math.inf})
        # y gira con la cabeza: con la cabeza volteada a su izquierda, la cámara que la ve de perfil mide hasta la nariz
        de_perfil = dict(con_manos_en(bx + 0.5, by - 0.12, bz + media), cabeza_gira=90.0)
        self.assertLess(B.junto_a_la_cara(quien, de_perfil, 0.0, 0.0)["puño-cara"], ve_al_frente := B.junto_a_la_cara(
            quien, con_manos_en(bx + 0.5, by - 0.12, bz + media), 0.0, 0.0)["puño-cara"])
        self.assertGreater(ve_al_frente, 0.3)
        # Y sigue en pie la cuenta de antes para las manos que llevan el bate (`manos_lab3d.ante_la_cara`: cuenta del todo
        # a la altura de la cara y nada de 13 cm abajo de la barbilla para abajo): ninguna queda delante de la cara
        for nombre, quien in medidas.items():
            for k in range(-28, 260):
                self.assertEqual(B.punos_ante_la_cara(quien, B.pose(k / 30)), 0.0, (nombre, k))
        quien = medidas[None]
        self.assertEqual(B.punos_ante_la_cara(quien, con_manos_en(bx, by - 0.05, bz + 0.03)), 1.0)
        self.assertEqual(B.punos_ante_la_cara(quien, con_manos_en(bx + M.CARA[0] + M.CARA[1] + 0.01, by - 0.05, bz + 0.03)), 0.0)
        self.assertEqual(B.punos_ante_la_cara(quien, con_manos_en(bx, by - 0.05, bz + M.CARA_ALTO[0] - 0.1)), 0.0)
        girado = dict(con_manos_en(bx, by - 0.05, bz + 0.03), giro=106.0, inclina=14.0)
        girado["bate"] = M._por(B.torso(106.0, 14.0), (0.0, 0.0, 1.0))
        self.assertEqual(B.punos_ante_la_cara(quien, girado), 1.0)
        # la mano que ya soltó el bate no cuenta como puño sobre el mango: con la de abajo fuera de la cuenta (13 cm abajo de
        # la barbilla), la de arriba todavía queda ante la cara y cuenta; ya suelta, no
        abajo = con_manos_en(bx, by - 0.05, bz + M.CARA_ALTO[0] + media - 0.001)
        self.assertGreater(B.punos_ante_la_cara(quien, abajo), 0.3)
        self.assertEqual(B.punos_ante_la_cara(quien, dict(abajo, suelta=1.0)), 0.0)
        # el control mide lo mismo en cada escena, con su cámara de verdad y cuadro por cuadro
        revisar = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8").split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn('"BATE_JUNTO_A_LA_CARA"', revisar)
        self.assertIn("B.junto_a_la_cara(", revisar)
        self.assertIn("B.LIBRE_DE_LA_CARA", revisar)
        self.assertIn("sc.camera.matrix_world", revisar)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for clave in ("bateo_lab3d.punos_ante_la_cara", "bateo_lab3d.junto_a_la_cara", "BATE_JUNTO_A_LA_CARA"):
            self.assertIn(clave, guia)

    def test_el_bateador_del_laboratorio_batea_con_su_swing_y_se_queda_con_el_bate(self):
        """29 dic. El swing del laboratorio (`bateo_lab3d`, el que recorren las pruebas de arriba) entra a la escena en lugar
        del de producción: con los mismos cuadros, el bate suelto de la mano del muñeco (lo llevan las manos de quien
        batea, por el mundo) y un agarre por mano, con el codo saliendo hacia donde lo pide cada pose. La mano de adelante
        lo lleva en todos los cuadros; la de arriba lo suelta después del golpe: su agarre dice hasta qué cuadro lo lleva,
        quien lo actúa abre la mano y su brazo pasa del mango a ir suelto sin cortes (`manos_lab3d.soltando`: la cuenta
        depende solo del cuadro, porque el video se arma en pedazos que no se ven entre sí).
        Después del swing producción lo pone a festejar con brincos y el bate en una mano: ahí el bate se quedaba a 12 cm
        de la mano de quien lo actúa y esa mano entraba 49 mm en el muslo. En el laboratorio se queda con el bate en la
        mano de adelante hasta el final de la escena."""
        from sports import bateo_lab3d as B
        escena = (ROOT / "sports/escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("from sports import bateo_lab3d as B\n", escena)
        self.assertIn("\nP.swing_bate = _swing_del_laboratorio\n", escena)
        swing = escena.split("\ndef _swing_del_laboratorio(")[1].split("\ndef ")[0]
        self.assertIn("P.T.f_swing(fps, f0)", swing)                # los mismos cuadros que producción
        self.assertIn("return golpe", swing)                        # y lo mismo que regresa: ahí se manda la pelota
        for pieza in ("B.pose(", "B.piernas(", "B.brazos(cuerpo(p), "):     # con las medidas de quien lo actúa
            self.assertIn(pieza, swing)
        self.assertIn("sc.frame_end + 1", swing)                    # posa hasta el final: no hay festejo que lo releve
        self.assertIn('p.torso.rotation_mode = "ZYX"', swing)       # el torso gira y luego se inclina, como en la cuenta
        self.assertIn("bate.parent = None", swing)                  # el bate ya no cuelga de una mano del muñeco
        self.assertIn('o["en_mano"] = ', swing)                     # y el control sabe quién lo lleva
        self.assertIn('"codos": {lado: ', swing)                    # cada mano, con su codo de cada cuadro
        self.assertIn('manos_lab3d._por(al_torso, b[lado]["polo"])', swing)     # el del brazo como va en ese cuadro: el que suelta lo cambia
        self.assertIn('"dedos": "manubrio"', swing)                 # y el puño cerrado sobre el mango
        self.assertIn("p.batea = ", swing)
        self.assertIn('p.caras = [(1, "atento"), ', swing)          # espera y batea concentrado; ya que le pegó, contento
        # la mano de arriba lo suelta: su agarre dice hasta qué cuadro lo lleva y en cuántos deja el mango y abre la mano;
        # desde ahí ese brazo va suelto (sale del hombro de quien lo actúa, cuelga y se despega de la ropa como los demás)
        self.assertIn('"suelta": (', swing)
        for pieza in ("B.DEJA", "B.ABRE", 'suelto_r=q["suelta"] > 0.0'):
            self.assertIn(pieza, swing)
        # ya suelto, el brazo del muñeco pasa a colgar como cuelga el suyo: de ahí lo cuelga quien lo actúa, por fuera de
        # su cadera (`manos_lab3d.con_sus_hombros`). Yendo a donde colgaría la muñeca de la actriz, que tiene los hombros más
        # angostos que la cadera, la mano le quedaba dentro del short y el vestir la sacaba de golpe (16 cm en un cuadro)
        self.assertIn('B.brazos(mio, q)["r"]', swing)
        self.assertTrue(0.15 <= B.DEJA <= B.SE_VA, B.DEJA)          # el brazo deja el mango sin prisa, antes de acabar de colgar
        self.assertTrue(0.05 <= B.ABRE <= B.DEJA, B.ABRE)           # y la mano se abre en lo que el mango se le va
        # quien actúa pone cada codo hacia donde se le pide en ese cuadro (antes, uno solo para toda la escena y visto
        # desde su cadera: el torso del bateador gira más de 100 grados)
        actuacion = (ROOT / "sports/actuacion_lab3d.py").read_text(encoding="utf-8")
        agarrar = actuacion.split("\ndef agarrar(")[1].split("\ndef ")[0]
        self.assertIn("codos: dict | None = None", agarrar)
        self.assertIn("(codos or {}).get(lado)", agarrar)
        # y suelta el agarre poco a poco: de como va su brazo ya suelto en ese cuadro al agarre, con lo que queda de él
        self.assertIn("suelta: tuple | None = None", agarrar)
        self.assertIn("manos_lab3d.soltando(f, suelta[0], suelta[1])", agarrar)
        self.assertIn("_como_va(act, lado)", agarrar)
        # la mano se abre con la misma cuenta, con clave en cada cuadro del pedazo
        abrir = actuacion.split("\ndef abrir(")[1].split("\ndef ")[0]
        self.assertIn("manos_lab3d.soltando(", abrir)
        self.assertIn('keyframe_insert("rotation_euler", frame=f)', abrir)
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn('ag.get("codos")', vestir)
        self.assertIn('ag.get("suelta")', vestir)
        self.assertIn("A.abrir(", vestir)
        self.assertIn('f <= ag["suelta"][0]', vestir)               # ya que soltó, esa mano no cuenta como ocupada
        # el control mide lo que ese agarre le pide a la muñeca de quien lo actúa, con el codo de cada cuadro y solo
        # mientras lo lleva
        revisar = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn('ag["codos"][lado][f]', revisar)
        self.assertIn('f <= ag["suelta"][0]', revisar)
        # después del swing no brinca con el bate en una mano
        self.assertIn("\nP.parado = _con_el_bate_en_la_mano(P.parado)\n", escena)
        self.assertGreater(escena.index("P.parado = _con_el_bate_en_la_mano(P.parado)"), escena.index('for _jugada in ("parado", "festejar"):'))
        con_el_bate = escena.split("\ndef _con_el_bate_en_la_mano(")[1].split("\ndef ")[0]
        self.assertIn('getattr(p, "batea", None)', con_el_bate)
        self.assertNotIn("_sin_soltar_el_bate", escena)             # el nombre de antes decía lo que ya no hace
        # y el bate suelto sigue entre lo que quien actúa trae puesto (se esconde con él en las tomas en que no sale)
        ensenar = escena.split("\ndef _ensenar_utileria(")[1].split("\ndef ")[0]
        self.assertIn("bpy.data.objects", ensenar)
        self.assertIn("(*_cuelga_de_la_mano(p), *utileria)", vestir)    # y UTILERIA_OCULTA lo cuenta aunque ya no cuelgue
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("_swing_del_laboratorio", guia)
        self.assertIn("_con_el_bate_en_la_mano", guia)

    def test_lo_que_faltaba_del_29_de_diciembre_ya_se_ve(self):
        """092, 112, 114 y 154: los duraznos, el perro del parque, quienes raspan el hielo y los otros estilos de nado."""
        def falta(deporte, **dibujo):
            return lab3d.faltantes(dibujo, deporte)
        self.assertEqual(falta("basquet", lugar="gimnasio", accion="senalar", objeto="canasta_duraznos"), [])
        self.assertNotIn("canasta_duraznos", lab3d.PARECIDOS)                       # salía la canasta de aro
        self.assertEqual(falta("golf", lugar="parque", accion="olfatear", persona=True, objeto="pelota_golf"), [])
        self.assertIn("campo persona", falta("futbol", lugar="estadio", persona=True))       # fuera del parque sigue pidiendo ficha
        self.assertEqual(falta("hockey", lugar="hielo", accion="trabajar"), [])
        self.assertNotEqual(falta("futbol", lugar="estadio", accion="trabajar"), [])
        for estilo in ("pecho", "espalda", "mariposa"):
            self.assertEqual(falta("natacion", lugar="alberca", estilo=estilo), [])
        self.assertIn("estilo perrito", falta("natacion", lugar="alberca", estilo="perrito"))

    def test_los_tres_estilos_van_cada_uno_en_su_carril(self):
        sc = {"narration_es": "En los otros tres estilos hay reglas.", "dibujo": {"lugar": "alberca", "cifra": {"valor": "3", "etiqueta": "ESTILOS"}}}
        self.assertEqual(lab3d.plan_3d(sc, 3, "natacion")["aparato"], "estilos")
        fuente = (ROOT / "sports" / "alberca_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('("mariposa", "espalda", "pecho") if ap == "estilos"', fuente)
        # quien va en medio nada adelante de los otros dos (que van de -2.9 a 0.3): a la par se rozaban los brazos
        self.assertGreater(min(_constantes("alberca_lab3d.py", "TERCERO")[0]), 0.3 + 1.2)

    def test_las_tomas_del_nado_no_se_repiten(self):
        # crítica del 29 dic: tres escenas del 154 eran la misma toma de lado, con la nadadora chica y un tercio de azulejo
        tomas = _constantes("alberca_lab3d.py", "TOMAS_DE_FRENTE")[0]
        self.assertEqual(len({t[0] for t in tomas}), 3)
        for a, b, _lente in tomas:
            for x, y, _z in (a, b):
                self.assertGreater(x, 1.5 * abs(y))                                # de frente, no de lado

    def test_la_palabra_no_tapa_la_frente_de_quien_sostiene_algo(self):
        # 092, 29 dic: «METROS» iba en 4.75 y la coronilla de Snow llega a 4.66; el control, con el muñeco, no lo veía
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        marco = fuente.split("def _marco_presenta(")[1].split("\ndef ")[0]
        self.assertIn("CIFRA_SOBRE_OBJETO if", marco)

    def test_un_texto_que_pisa_el_pelo_cuenta_como_pegado_a_la_cabeza(self):
        """30 dic, control de toda la cola con las medidas de los actores: el «1935» del green (100, escena 1) le pisaba el
        pelo a quien golpea en todos los cuadros (2.7 % del alto del cuadro) y el «1958» de Pelé (152, escena 1), igual. La
        regla solo decía «pegado» hasta media cara de radio por debajo de la coronilla y «cara» desde 0.85: en medio había
        una franja ciega, la cámara daba esas tomas por limpias y el control solo veía los cuadros de la orilla."""
        aire = _constantes("escena_lab3d.py", "AIRE_CABEZA")[0]
        en = lab3d.texto_en_la_cabeza
        # el green, cuadro 38, con Snow: la caja del número, el centro de su cara y media cara, como los mide el control
        que, cuanto = en((0.168, 0.199, 0.762, 0.335), 0.508, 0.366, 0.033, aire)
        self.assertEqual(que, "pegado")
        self.assertAlmostEqual(cuanto, -0.027, places=3)
        # Pelé, cuadros 42 y 132 (este ya se veía)
        self.assertEqual(en((0.217, 0.184, 0.931, 0.339), 0.328, 0.369, 0.029, aire)[0], "pegado")
        self.assertEqual(en((0.208, 0.199, 0.924, 0.323), 0.349, 0.361, 0.030, aire)[0], "pegado")
        # la misma escena con el muñeco: 8 % de aire sobre la coronilla, limpia
        self.assertIsNone(en((0.130, 0.232, 0.882, 0.387), 0.299, 0.531, 0.034, aire))
        # sin franja ciega: bajando la orilla del texto desde el aire hasta la barbilla, siempre estorba
        cx, cy, rad = 0.5, 0.5, 0.03
        coronilla = cy - 1.75 * rad
        for k in range(0, 200):
            abajo = coronilla - aire + 0.001 + k * (cy + rad - coronilla + aire - 0.002) / 199
            mal = en((0.2, 0.1, 0.8, abajo), cx, cy, rad, aire)
            self.assertIsNotNone(mal, abajo)
            self.assertEqual(mal[0], "cara" if abajo - (cy - rad) > 0.1 * rad else "pegado", abajo)
        for abajo, parte in ((0.49, 1 / 3), (0.7, 1.0)):                                         # un tercio de la cara, y entera
            que, cuanto = en((0.2, 0.3, 0.8, abajo), cx, cy, rad, aire)
            self.assertEqual(que, "cara")
            self.assertAlmostEqual(cuanto, parte)
        que, cuanto = en((0.2, 0.3, 0.8, coronilla - 0.03), cx, cy, rad, aire)                  # 3 % de aire: pegado
        self.assertEqual(que, "pegado")
        self.assertAlmostEqual(cuanto, 0.03)
        self.assertIsNone(en((0.2, 0.3, 0.8, coronilla - 0.05), cx, cy, rad, aire))              # 5 %: libre
        self.assertIsNone(en((0.2, 0.54, 0.8, 0.6), cx, cy, rad, aire))                          # debajo de la barbilla
        self.assertIsNone(en((0.6, 0.3, 0.9, 0.49), cx, cy, rad, aire))                          # a un lado
        # y es la cuenta que usan la cámara y el control
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        regla = fuente.split("def _texto_en_la_cabeza(")[1].split("\ndef ")[0]
        self.assertIn("lab3d.texto_en_la_cabeza(", regla)
        self.assertNotIn("-0.5 * rad", regla)

    def test_el_numero_sube_con_la_cabeza_de_quien_actua(self):
        """30 dic: cada escena pone su número grande a una altura fija pensada para el muñeco (4.4 en el green, 5.0 con
        quien señala) y Snow lleva la coronilla 0.43 más arriba: con ella, el número le pisaba el pelo y la cámara probaba
        116 tomas sin hallar una limpia; con el muñeco la hallaba al tercer intento. Ya se había subido a mano en dos escenas
        (quien señala un objeto y quien lo sostiene); ahora sube solo, en todas, lo que haga falta para dejarle a quien
        actúa el aire que la escena le dejaba al muñeco."""
        sube = lab3d.sube_el_numero
        cuerpo, altos = _cuerpos(), _altos()
        muneco = 1.836 * 2.3                                                    # la coronilla del muñeco de 2.3: 4.22
        extra = ((cuerpo["snow"]["barbilla"][2] + altos["snow"]) - (cuerpo[None]["barbilla"][2] + altos[None])) * 2.3
        self.assertAlmostEqual(extra, 0.25, places=2)                           # 0.43 con la talla de producción (hasta el 30 dic)
        self.assertEqual(sube(4.4, [(muneco, 0.0)]), 0.0)                       # con el muñeco (el control del pull request) y
        self.assertEqual(sube(5.0, [(muneco, 0.0)]), 0.0)                       # con Rain, que mide lo mismo, nada cambia
        self.assertAlmostEqual(sube(4.4, [(muneco, extra)]), extra)             # el green: el mismo aire que al muñeco
        self.assertAlmostEqual(sube(5.0, [(muneco, extra)]), extra)             # quien señala
        self.assertGreaterEqual(lab3d.AIRE_DE_SOBRA, 0.75)                      # con esto sobre la coronilla ya no sube más:
        self.assertAlmostEqual(sube(5.1, [(muneco, extra)]), muneco + extra + lab3d.AIRE_DE_SOBRA - 5.1)
        piso = _constantes("escena_lab3d.py", "CIFRA_SOBRE_OBJETO")[0]
        self.assertEqual(sube(piso, [(muneco, extra)]), 0.0)                    # las que ya se habían subido para Snow
        self.assertEqual(sube(5.7, [(muneco, extra)]), 0.0)                     # y el número que ya va alto, ante la portería
        self.assertEqual(sube(1.75, [(muneco, extra)]), 0.0)                    # a media altura, a un lado: no va sobre la cabeza
        self.assertAlmostEqual(sube(4.7, [(muneco, 0.0), (muneco, extra)]), extra)       # dos personas: manda la más alta
        self.assertAlmostEqual(sube(4.7, [(muneco - 0.9, extra), (muneco, 0.0)]), 0.0)   # agachada, le sobra aire
        self.assertEqual(sube(4.7, []), 0.0)
        # se sube con la escena ya armada y antes de poner la cámara, la palabra y el aire de arriba
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        reserva = fuente.split("def reservar_etiqueta(")[1].split("\ndef ")[0]
        self.assertIn("lab3d.sube_el_numero(", reserva)
        self.assertLess(reserva.index("lab3d.sube_el_numero("), reserva.index('ETIQUETA["pos"] ='))
        bajo = fuente.split("def _cabezas_bajo_el_numero(")[1].split("\ndef ")[0]
        self.assertIn("_sube_cabeza(p)", bajo)
        self.assertIn('P.ROPA == "natacion"', bajo)                             # los nadadores solo están hechos con Rain
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("lab3d.sube_el_numero", guia)
        self.assertIn("lab3d.texto_en_la_cabeza", guia)

    def test_la_camara_mide_los_textos_desde_donde_los_mide_el_control(self):
        """30 dic, al repetir el control con la talla nueva de quien actúa: el «1935» del green le dejaba al golfista 3.8 %
        del alto del cuadro de aire sobre la coronilla (lo menos son 4) en los cuadros 38 y 44 de 191, y la cámara había
        dado la toma por limpia. El control mide los textos desde el 20 % de la escena (ahí ya entraron) y la cámara los
        miraba en el 25, el 50, el 75 y el 100 %: en una toma que se aleja el aire crece de principio a fin (3.8, 3.8, 4.2,
        4.5… 6.2 %) y lo peor caía justo en el hueco. Con la talla de antes daba 4.05 %: pasaba por 5 diezmilésimas. La
        cámara mide los textos también en el primer cuadro en que los mide el control, con la cámara de ese cuadro."""
        from sports import lab3d
        self.assertEqual(lab3d.entran_los_textos(191), 38)
        self.assertEqual(lab3d.entran_los_textos(150), 30)
        self.assertEqual(lab3d.entran_los_textos(3), 1)                         # nunca antes del primer cuadro
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        control = fuente.split("\ndef revisar_textos(")[1].split("\ndef ")[0]
        self.assertIn("for f in lab3d.cuadros_del_texto(frames):", control)
        self.assertNotIn("frames * 0.2", fuente)                                # un solo lugar dice desde cuándo
        toma = fuente.split("\ndef _malas_en_la_toma(")[1].split("\ndef ")[0]
        self.assertIn("primero = lab3d.entran_los_textos(frames)", toma)
        self.assertIn("sc.frame_set(primero)", toma)
        self.assertIn("(primero - 1) / max(1, frames - 1)", toma)               # la cámara de ese cuadro, no la del cuarto de toma
        self.assertEqual(toma.count("_textos_malos("), 3)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("lab3d.entran_los_textos", guia)

    def test_quien_actua_pisa_con_su_suela_y_no_con_el_tobillo_del_muneco(self):
        """30 dic, fila 105 de la lista del 28 dic («Los zapatos del futbolista parecen penetrar el terreno»). Medido con
        los dos actores, con sus mallas como se ven: producción (`actor3d.Actor._contactos`) pone el tobillo de quien actúa
        donde el del muñeco, a 0.03 de su alto sobre el piso (28 mm de Pelé), y su zapato mide 84 mm del tobillo a la suela
        (76 el de Rain): con el pie plantado la suela quedaba de 45 a 83 mm bajo el pasto, en todos los cuadros. En el
        laboratorio su tobillo sube lo que mide su zapato y su talla baja lo justo para que, de pie, la pierna le quede
        derecha: de la cadera a la suela mide lo que el muñeco de la cadera al piso."""
        from sports import piernas_lab3d, talla_lab3d as T
        pierna = 0.44 + 0.43                                    # muslo y espinilla del muñeco, por su alto
        self.assertIn("self.muslo_l, self.pierna_l = 0.44 * s, 0.43 * s", (ROOT / "sports" / "personaje3d.py").read_text(encoding="utf-8"))
        self.assertAlmostEqual(T.PIERNA_MUNECO, pierna)
        for quien, s in (("snow", 2.3), ("rain", 2.4)):
            pie, largo = T.PIE_DE[quien], T.PIERNA_DE[quien]
            de_produccion = pierna * s / largo                  # como lo deja producción: su pierna, la del muñeco
            self.assertLess(piernas_lab3d.TOBILLO * s - pie["suela"] * de_produccion, -0.1)      # la suela, de 5 a 6 cm suyos bajo el piso
            k, e = T.talla(quien), T.escala(quien, s)
            self.assertAlmostEqual(e, k * de_produccion)
            self.assertTrue(0.92 < k < 0.95, k)                 # 7 % menos Snow y 6 % menos Rain
            # de la cadera a la suela, lo mismo que el muñeco de la cadera al piso: la pierna, derecha
            self.assertAlmostEqual((largo + pie["suela"]) * e, (pierna + piernas_lab3d.TOBILLO) * s)
            sube = T.sube_el_tobillo(quien, e, s)
            self.assertGreater(sube, 0.1)
            self.assertAlmostEqual(piernas_lab3d.TOBILLO * s + sube - pie["suela"] * e, 0.0)     # la suela, en el piso
            self.assertAlmostEqual(pierna * s - sube, largo * e)                                # y de la cadera al tobillo, su pierna entera
        self.assertEqual(T.talla(None), 1.0)                    # el muñeco se queda como es
        self.assertAlmostEqual(T.talla("snow", 0.87), T.talla("snow"))
        # las medidas, tomadas el 30 dic en el reposo del esqueleto de cada uno, donde los dos calzan con la suela plana
        self.assertEqual(T.PIERNA_DE, {"rain": 0.7792, "snow": 0.7627})
        self.assertEqual(T.PIE_DE["snow"], {"suela": 0.0840, "tacon": 0.0029, "talon": 0.0521, "dedos": 0.1436, "punta": 0.2285, "ancho": 0.126})
        self.assertEqual(T.PIE_DE["rain"], {"suela": 0.0763, "tacon": 0.0, "talon": 0.0509, "dedos": 0.1044, "punta": 0.1823, "ancho": 0.095})

    def test_el_zapato_de_quien_actua_no_se_clava_al_pararse_de_puntas(self):
        """30 dic, con el ensayo de la fila 105 ya midiendo: el pie plantado quedó a 2 o 3 mm del piso, pero el que descansa
        de puntas (18 grados, `_apoyo`) clavaba la punta 34 mm: el zapato de quien actúa mide 229 mm adelante del tobillo y
        el pie del muñeco, 146 de los suyos. Un pie de verdad dobla los dedos sobre el piso y, si hace falta, sube el
        tobillo: `talla_lab3d.pisa` dice cuánto, para que ni el talón, ni la articulación de los dedos, ni la punta queden
        bajo el piso."""
        from sports import talla_lab3d as T

        def pie(grados: float, ladea: float = 0.0) -> tuple:     # hacia dónde ve el pie con la punta `grados` abajo, y su empeine
            a, b = math.radians(grados), math.radians(ladea)
            return (0.0, -math.cos(a), -math.sin(a)), (math.sin(b), -math.sin(a) * math.cos(b), math.cos(a) * math.cos(b))

        for quien, s in (("snow", 2.3), ("rain", 2.4)):
            e, m = T.escala(quien, s), T.PIE_DE[quien]
            suela, talon, dedos, punta = (m[c] * e for c in ("suela", "talon", "dedos", "punta"))
            hondo = (m["suela"] + m["tacon"]) * e                  # del tobillo a lo más bajo del talón (el del actor alto baja 3 mm más)
            largo = punta - dedos                                  # lo que miden los dedos del zapato
            frente, arriba = pie(0)
            sube, dobla = T.pisa(quien, e, (1.0, 2.0, hondo), frente, arriba, 0.0)                        # plantado: nada que hacer
            self.assertAlmostEqual(sube, 0.0)
            self.assertEqual(dobla, 0.0)
            self.assertEqual(T.pisa(quien, e, (1.0, 2.0, suela + 0.4), *pie(40), 0.0), (0.0, 0.0))        # en el aire, tampoco
            self.assertEqual(T.pisa(quien, e, (1.0, 2.0, suela - 0.5), *pie(40), None), (0.0, 0.0))       # ni sin piso debajo
            sube, dobla = T.pisa(quien, e, (1.0, 2.0, hondo - 0.05), frente, arriba, 0.0)                 # plano y hundido: sube
            self.assertAlmostEqual(sube, 0.05)
            self.assertEqual(dobla, 0.0)
            sube, dobla = T.pisa(quien, e, (1.0, 2.0, 7.0 + hondo - 0.05), frente, arriba, 7.0)           # igual sobre un escalón
            self.assertAlmostEqual(sube, 0.05)
            for grados in (18.0, 40.0, 55.0):                       # de puntas: de `_apoyo` a lo más que empuja la zancada
                frente, arriba = pie(grados)
                a = math.radians(grados)
                en_el_piso = dedos * math.sin(a) + suela * math.cos(a)      # el tobillo, con la articulación de los dedos tocando el piso
                sube, dobla = T.pisa(quien, e, (0.0, 0.0, en_el_piso), frente, arriba, 0.0)
                self.assertAlmostEqual(sube, 0.0)
                self.assertAlmostEqual(dobla, grados)               # los dedos, planos sobre el piso
                sube, dobla = T.pisa(quien, e, (0.0, 0.0, en_el_piso - 0.03), frente, arriba, 0.0)
                self.assertAlmostEqual(sube, 0.03)                  # la articulación no baja del piso
                self.assertAlmostEqual(dobla, grados)
                medio = 0.5 * largo * math.sin(a)                   # a media altura: la punta toca y los dedos doblan solo lo que falta
                sube, dobla = T.pisa(quien, e, (0.0, 0.0, en_el_piso + medio), frente, arriba, 0.0)
                self.assertTrue(-0.25 * medio < sube <= 0.0)        # a 12 o 13 mm suyos del piso (18 grados) ya empieza a posarse
                self.assertTrue(0.0 < dobla < grados)
                self.assertAlmostEqual(medio + sube - largo * math.sin(a - math.radians(dobla)), 0.0)     # la punta, justo en el piso
                self.assertEqual(T.pisa(quien, e, (0.0, 0.0, en_el_piso + 2.01 * medio), frente, arriba, 0.0), (0.0, 0.0))
            # el pie que baja de puntas dobla los dedos poco a poco, sin brincos
            frente, arriba = pie(30)
            serie = [T.pisa(quien, e, (0.0, 0.0, suela + 0.5 - 0.01 * i), frente, arriba, 0.0) for i in range(80)]
            self.assertEqual(serie[0], (0.0, 0.0))
            self.assertAlmostEqual(serie[-1][1], 30.0)
            self.assertLess(max(abs(b[1] - a[1]) for a, b in zip(serie, serie[1:])), 9.0)
            self.assertLess(max(abs(b[0] - a[0]) for a, b in zip(serie, serie[1:])), 0.017)     # al posarse baja hasta 1.6 veces lo que baja el muñeco
            # con la punta arriba (el talón que llega primero), el que no baja del piso es el talón
            frente, arriba = pie(-20)
            a = math.radians(20)
            sube, dobla = T.pisa(quien, e, (0.0, 0.0, talon * math.sin(a) + hondo * math.cos(a) - 0.02), frente, arriba, 0.0)
            self.assertAlmostEqual(sube, 0.02)
            self.assertEqual(dobla, 0.0)
            # ladeado (las piernas abiertas ladean el pie del muñeco 3 grados): la orilla del zapato tampoco baja del piso
            frente, arriba = pie(0, 3.0)
            sube, dobla = T.pisa(quien, e, (0.0, 0.0, hondo * math.cos(math.radians(3))), frente, arriba, 0.0)
            self.assertAlmostEqual(sube, m["ancho"] * e / 2 * math.sin(math.radians(3)))
            self.assertLess(sube, 0.01)
            # y los dedos no doblan más de lo que da un pie
            frente, arriba = pie(80)
            a = math.radians(80)
            self.assertEqual(T.pisa(quien, e, (0.0, 0.0, dedos * math.sin(a) + suela * math.cos(a)), frente, arriba, 0.0)[1], T.DEDOS_DOBLAN)
        self.assertTrue(55.0 <= T.DEDOS_DOBLAN <= 70.0)

    def test_las_medidas_de_quien_actua_siguen_a_su_talla(self):
        """30 dic: con la talla del laboratorio (fila 105) el hombro, la barbilla y la cintura de quien actúa quedan más cerca
        de su cadera, y sus brazos y sus manos miden menos. Las medidas con que se le calculan las manos, el encuadre y el
        aire de los textos se tomaron el 28 y el 29 dic con la talla de producción (`talla_lab3d.MEDIDO`); se pasan a la del
        laboratorio alrededor de la articulación de la cadera, que es lo único que no se mueve (`actor3d.Actor.doblar` la
        pone en la del muñeco, 0.04 abajo de su raíz)."""
        from sports import piernas_lab3d, talla_lab3d as T
        self.assertEqual(T.CUERPO[None], T.MEDIDO[None])            # el muñeco, tal cual
        self.assertEqual(T.ALTO_CABEZA[None], T.ALTO_MEDIDO[None])
        cadera = piernas_lab3d.CADERA
        for quien in ("rain", "snow"):
            k, de, a = T.talla(quien), T.MEDIDO[quien], T.CUERPO[quien]
            for punto in ("barbilla", "hombro", "cintura"):
                self.assertAlmostEqual(a[punto][0], de[punto][0] * k)
                self.assertAlmostEqual(a[punto][1], de[punto][1] * k)
                self.assertAlmostEqual(a[punto][2] + cadera, (de[punto][2] + cadera) * k)      # su altura sobre la cadera
            for largo in ("brazo", "antebrazo", "nudillo", "palma"):
                self.assertAlmostEqual(a[largo], de[largo] * k)
            self.assertIs(a["a_plomo"], True)
            self.assertEqual(set(a), set(de))
            self.assertAlmostEqual(T.ALTO_CABEZA[quien], T.ALTO_MEDIDO[quien] * k)
        # las medidas de producción no se tocan: son lo que se midió
        self.assertEqual(T.MEDIDO["snow"]["hombro"], (0.2145, 0.0075, 0.5613))
        self.assertEqual(T.MEDIDO["rain"]["barbilla"], (0.004, -0.146, 0.567))
        self.assertEqual(T.ALTO_MEDIDO, {None: 0.28, "rain": 0.34, "snow": 0.38})
        # la coronilla de Snow quedaba 0.43 arriba de la del muñeco de 2.3; con su talla, 0.25, y la de Rain, abajo
        corona = {q: T.CUERPO[q]["barbilla"][2] + T.ALTO_CABEZA[q] for q in (None, "rain", "snow")}
        self.assertAlmostEqual((corona["snow"] - corona[None]) * 2.3, 0.25, places=2)
        self.assertLess(corona["rain"], corona[None])
        # la escena y sus jugadas calculan con las de su talla
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("CUERPO, ALTO_CABEZA = talla_lab3d.CUERPO, talla_lab3d.ALTO_CABEZA", fuente)
        self.assertNotIn('"snow": {"barbilla"', fuente)             # una sola tabla, en talla_lab3d
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("talla_lab3d.MEDIDO", "talla_lab3d.pisa", "talla_lab3d.talla"):
            self.assertIn(mencion, guia)

    def test_el_pie_cerca_del_piso_se_asienta_plano(self):
        """30 dic, al medir la fila 105 ya corregida: en el golf (100) el muñeco abre mucho las piernas y su pie, que solo
        dobla hacia adelante, queda ladeado 13 grados. Quien lo actúa copiaba ese ladeo: el zapato quedaba sobre una orilla
        y lo más bajo de la suela, de 6 a 7 mm en el aire (1 a 2 mm con los 5 grados de quien espera la pelota en el
        béisbol). Una persona asienta el pie plano: cerca del piso, el pie de quien actúa pierde el ladeo
        (`talla_lab3d.asienta`). En el aire lo conserva, y también el que va de canto (el de quien está tirado en el pasto)."""
        from sports import talla_lab3d as T

        def pie(grados: float, ladea: float = 0.0) -> tuple:     # hacia dónde ve el pie con la punta `grados` abajo, y su empeine
            a, b = math.radians(grados), math.radians(ladea)
            return (0.0, -math.cos(a), -math.sin(a)), (math.sin(b), -math.sin(a) * math.cos(b), math.cos(a) * math.cos(b))

        def ladeo(frente, arriba) -> float:                      # grados que el costado del pie ve hacia arriba o hacia abajo
            return math.degrees(math.asin(max(-1.0, min(1.0, arriba[0] * frente[1] - arriba[1] * frente[0]))))

        self.assertTrue(0.003 <= T.ASIENTA[0] < T.ASIENTA[1] <= 0.04)       # metros de quien actúa sobre el piso
        self.assertTrue(40.0 <= T.LADEA[0] < T.LADEA[1] <= 70.0)            # grados de ladeo (ver la prueba de las piernas muy abiertas)
        for quien, s in (("snow", 2.3), ("rain", 2.4), ("rain descalza", 2.3)):
            e, m = T.escala(quien, s), T.PIE_DE[quien]
            suela, dedos = m["suela"] * e, m["dedos"] * e
            frente, arriba = pie(0, 13.0)
            self.assertAlmostEqual(abs(ladeo(frente, arriba)), 13.0)
            for z in (suela, suela - 0.02, suela + 0.9 * T.ASIENTA[0] * e):       # plantado, hundido como en el golf, o a ras: plano
                plano = T.asienta(quien, e, (3.0, 4.0, z), frente, arriba, 0.0)
                self.assertAlmostEqual(plano[0], 0.0)
                self.assertAlmostEqual(plano[1], 0.0)
                self.assertAlmostEqual(plano[2], 1.0)
            self.assertEqual(T.asienta(quien, e, (3.0, 4.0, suela + 0.5), frente, arriba, 0.0), arriba)        # en el aire: como lo trae
            self.assertEqual(T.asienta(quien, e, (3.0, 4.0, suela), frente, arriba, None), arriba)             # sin piso debajo, igual
            self.assertEqual(T.asienta(quien, e, (3.0, 4.0, 7.0 + suela + 0.5), frente, arriba, 7.0), arriba)
            self.assertAlmostEqual(T.asienta(quien, e, (3.0, 4.0, 7.0 + suela), frente, arriba, 7.0)[2], 1.0)  # sobre un escalón
            # el pie que baja se asienta poco a poco: sin brincos y sin pasarse
            serie = [abs(ladeo(frente, T.asienta(quien, e, (0.0, 0.0, suela + 0.12 - 0.002 * i), frente, arriba, 0.0))) for i in range(70)]
            self.assertAlmostEqual(serie[0], 13.0)
            self.assertAlmostEqual(serie[-1], 0.0)
            self.assertEqual(serie, sorted(serie, reverse=True))
            self.assertLess(max(a - b for a, b in zip(serie, serie[1:])), 2.5)
            # de puntas y ladeado: pierde el ladeo y la punta sigue igual de abajo; el empeine queda a escuadra con el pie
            frente, arriba = pie(18.0, 5.0)
            a = math.radians(18.0)
            plano = T.asienta(quien, e, (0.0, 0.0, dedos * math.sin(a) + suela * math.cos(a)), frente, arriba, 0.0)
            self.assertAlmostEqual(sum(x * y for x, y in zip(plano, frente)), 0.0)
            self.assertAlmostEqual(ladeo(frente, plano), 0.0)
            self.assertAlmostEqual(plano[2], math.cos(a))
            self.assertAlmostEqual(sum(c * c for c in plano), 1.0)
            # ya asentado, `pisa` no tiene orilla que subir: la suela queda en el piso. Ladeado, lo subía 8 a 12 mm suyos
            frente, arriba = pie(0, 13.0)
            plano = T.asienta(quien, e, (0.0, 0.0, suela), frente, arriba, 0.0)
            sube, dobla = T.pisa(quien, e, (0.0, 0.0, (m["suela"] + m["tacon"]) * e), frente, plano, 0.0)
            self.assertAlmostEqual(sube, 0.0)
            self.assertAlmostEqual(dobla, 0.0)
            self.assertGreater(T.pisa(quien, e, (0.0, 0.0, suela), frente, arriba, 0.0)[0] / e, 0.007)
            # el que va de canto no se toca, y entre los dos límites de `LADEA` se va soltando
            queda = {}
            for grados in (10.0, 20.0, 35.0, sum(T.LADEA) / 2, T.LADEA[1], 80.0):
                frente, arriba = pie(0, grados)
                queda[grados] = abs(ladeo(frente, T.asienta(quien, e, (0.0, 0.0, suela), frente, arriba, 0.0)))
            self.assertAlmostEqual(queda[10.0], 0.0)
            self.assertAlmostEqual(queda[20.0], 0.0)
            self.assertAlmostEqual(queda[35.0], 0.0)
            self.assertTrue(5.0 < queda[sum(T.LADEA) / 2] < sum(T.LADEA) / 2)
            self.assertAlmostEqual(queda[T.LADEA[1]], T.LADEA[1])
            self.assertAlmostEqual(queda[80.0], 80.0)
            # el pie que apunta al piso (la punta casi vertical) no tiene para dónde asentarse: se queda como viene
            frente, arriba = pie(88.0, 13.0)
            self.assertEqual(T.asienta(quien, e, (0.0, 0.0, dedos), frente, arriba, 0.0), arriba)
        self.assertEqual(T.asienta(None, 2.3, (0.0, 0.0, 0.07), *pie(0, 13.0), 0.0), pie(0, 13.0)[1])        # el muñeco, como es
        pies = (ROOT / "sports" / "pies_lab3d.py").read_text(encoding="utf-8")
        planta = pies.split("\ndef plantar(")[1].split("\ndef ")[0]
        self.assertIn("talla_lab3d.asienta(", planta)
        self.assertIn("rotation_difference(", planta)               # el pie gira sobre su largo: del empeine que trae al asentado
        # quien va en patines no asienta el pie: la cuchilla cuelga del tobillo del muñeco y el zapato se ladea con ella
        # (el portero de hockey abre las piernas 14 a 17 grados y va 33 mm suyos sobre el hielo, medido el 30 dic)
        self.assertIn('getattr(self.muneco, "con_patines", False)', planta)
        self.assertIn("p.con_patines = True", (ROOT / "sports" / "hockey_lab3d.py").read_text(encoding="utf-8"))

    def test_el_pie_apoyado_con_las_piernas_muy_abiertas_se_asienta_plano(self):
        """30 dic, censo de la suela con el código de la fila 105: en el peloteo de tenis (119, escena 3) ZAPATO_EN_EL_AIRE
        marcó las dos suelas del rival de 10 a 14 mm suyos en el aire en el cuadro 67. El muñeco abre tanto las piernas que
        trae los pies ladeados 28.4 y 39.2 grados, y `asienta` solo quitaba el ladeo entero hasta 20 y nada desde 35: el
        zapato quedaba de canto (medido: el plano de la suela a 37.8 grados) y `pisa` lo subía como si apoyara la orilla
        más ancha, cuando la que baja es la del talón, más angosta, y además con la punta levantada (la punta va 6 grados
        hacia afuera y, ladeado el pie, eso la sube). Censo del 30 dic con muñecos, 3,470 lecturas de pies apoyados en 88
        escenas de 18 guiones: 3,257 con menos de 10 grados, 174 de 10 a 20, 35 de 20 a 30, 4 de 30 a 40 y ninguna de más
        (lo más: 39.2 el tenis, 28.2 el bateador, 13 el golf). El pie apoyado se asienta plano hasta 45 grados; el que va
        de canto de verdad (tirado en el pasto, una barrida) pasa de 65 y se queda como lo trae el muñeco."""
        from sports import talla_lab3d as T

        def pie(ladea: float) -> tuple:
            b = math.radians(ladea)
            return (0.0, -1.0, 0.0), (math.sin(b), 0.0, math.cos(b))

        def ladeo(frente, arriba) -> float:
            return abs(math.degrees(math.asin(max(-1.0, min(1.0, arriba[0] * frente[1] - arriba[1] * frente[0])))))

        self.assertEqual(T.LADEA, (45.0, 65.0))
        for quien, s in (("snow", 2.3), ("rain", 2.4), ("rain descalza", 2.3)):
            e, m = T.escala(quien, s), T.PIE_DE[quien]
            suela = m["suela"] * e
            sube = T.sube_el_tobillo(quien, e, s)
            for grados in (13.0, 28.2, 28.4, 39.2, 45.0):              # el golf, el bateador y los dos pies del rival de tenis
                frente, arriba = pie(grados)
                # el tobillo de quien actúa va sobre el del muñeco, hacia su empeine ladeado: más abajo que con el pie plano
                tobillo = (0.0, 0.0, 0.03 * s + sube * arriba[2])
                plano = T.asienta(quien, e, tobillo, frente, arriba, 0.0)
                self.assertAlmostEqual(ladeo(frente, plano), 0.0, msg=f"{quien} {grados}")
                self.assertAlmostEqual(plano[2], 1.0)
                alza, dobla = T.pisa(quien, e, tobillo, frente, plano, 0.0)
                # ya plano, la suela llega justo al piso: el talón (lo más hondo del zapato) queda en él y nada flota
                self.assertAlmostEqual(tobillo[2] + alza - (m["suela"] + m["tacon"]) * e, 0.0, msg=f"{quien} {grados}")
                self.assertEqual(dobla, 0.0)
            queda = {}
            for grados in (50.0, 55.0, 60.0, 65.0, 80.0, 90.0):
                frente, arriba = pie(grados)
                queda[grados] = ladeo(frente, T.asienta(quien, e, (0.0, 0.0, suela), frente, arriba, 0.0))
            self.assertTrue(0.0 < queda[50.0] < queda[55.0] < queda[60.0] < 65.0, queda)      # se va soltando, sin brincos
            self.assertLess(queda[50.0], 20.0)
            self.assertAlmostEqual(queda[65.0], 65.0)                   # de canto: como lo trae
            self.assertAlmostEqual(queda[80.0], 80.0)
            self.assertAlmostEqual(queda[90.0], 90.0)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        pies = guia.split("Los pies de quien actúa")[1].split("Lo que `escena_lab3d.py` cambia de producción")[0]
        self.assertIn("39.2 grados", pies)
        self.assertIn("`LADEA`", pies)

    def test_la_media_entra_al_zapato(self):
        """30 dic, cuadros de cerca de los pies ya sobre el piso (fila 105): la media blanca de la tenista bajaba por encima
        del tenis rojo, como una polaina, y en Pelé y en quien corre la lengüeta y las agujetas asomaban a manchas por la
        media. Medido en reposo con las mallas de los dos actores: la media era la piel de la pierna 6 mm hacia afuera con 4
        de tela (su cara de afuera, a 10 mm de la piel) desde 6 cm del piso; el zapato tapa la piel hasta 6 a 7.5 cm a los
        lados y atrás y hasta 9 o 10 con la lengüeta, y su cuero va a 1.4 mm de la piel en el talón y en la lengüeta del
        actor alto (de 6.6 a 13.4 la lengüeta de Rain). La media quedaba por fuera del cuero. Una media entra al zapato:
        en la boca va delgada y, donde el cuero la tapa, por debajo de él (`talla_lab3d.media`)."""
        from sports import talla_lab3d as T
        self.assertTrue(0.008 <= T.MEDIA <= 0.012)                      # como iba: 6 mm y 4 de tela, a lo largo de la espinilla
        self.assertTrue(0.001 <= T.MEDIA_EN_LA_BOCA <= 0.003)
        self.assertTrue(0.02 <= T.MEDIA_AFINA <= 0.05)
        self.assertTrue(0.001 <= T.BAJO_EL_CUERO <= 0.003)
        # sin zapato cerca (descalza, o el pie no lleva nada): la media de siempre
        self.assertEqual(T.media(None, None), T.MEDIA)
        # a la vista: delgada en la boca del zapato y cada vez más gruesa al subir, sin escalón
        self.assertAlmostEqual(T.media(0.0, None), T.MEDIA_EN_LA_BOCA)
        self.assertAlmostEqual(T.media(T.MEDIA_AFINA, None), T.MEDIA)
        self.assertAlmostEqual(T.media(0.3, None), T.MEDIA)
        serie = [T.media(T.MEDIA_AFINA * i / 60, None) for i in range(61)]
        self.assertEqual([round(x, 9) for x in serie], sorted(round(x, 9) for x in serie))
        self.assertLess(max(b - a for a, b in zip(serie, serie[1:])), 0.0004)
        # tapada por el zapato: siempre por debajo del cuero, con su holgura, y nunca más gruesa que en la boca
        for cuero in (0.0134, 0.0066, 0.0047, 0.0023, 0.0014, 0.0003, -0.0012, -0.0029):       # lo medido en los dos actores
            for al_borde in (0.0, 0.004, 0.012, 0.05):
                afuera = T.media(al_borde, cuero)
                self.assertLessEqual(afuera, T.MEDIA_EN_LA_BOCA)
                self.assertLessEqual(afuera, cuero - T.BAJO_EL_CUERO + 1e-12, msg=f"{cuero} {al_borde}")
                self.assertGreaterEqual(afuera, cuero - T.BAJO_EL_CUERO - 1e-12 if cuero - T.BAJO_EL_CUERO < T.MEDIA_EN_LA_BOCA else T.MEDIA_EN_LA_BOCA)
        # dentro del zapato la media sigue hasta abajo: cortada a 2 cm de la boca, a quien corre se le veía la orilla bajo
        # la lengüeta al ponerse de puntas (123, visto muy de cerca el 30 dic)
        self.assertAlmostEqual(T.media(0.08, 0.012), T.MEDIA_EN_LA_BOCA)
        self.assertAlmostEqual(T.media(0.021, 0.005), T.MEDIA_EN_LA_BOCA)
        self.assertFalse(hasattr(T, "MEDIA_ENTRA"))
        # donde la lengüeta del actor alto se mete en la espinilla (su cara de adentro, hasta 8.9 mm bajo la piel, y la de
        # afuera a 2.3 o más por fuera), la media no cabe debajo de todo el cuero: va dentro de su grueso, bajo la cara de afuera
        self.assertAlmostEqual(T.media(0.01, -0.0089, 0.0023), -T.MEDIA_SE_HUNDE)
        self.assertAlmostEqual(T.media(0.01, -0.0066, 0.0101), -T.MEDIA_SE_HUNDE)
        self.assertLessEqual(-T.MEDIA_SE_HUNDE, 0.0023 - T.BAJO_EL_CUERO)
        # y donde ni la cara de afuera la taparía (la piel se sale entera del zapato, y el actor la esconde), no se teje
        self.assertIsNone(T.media(0.01, -0.012, -0.006))
        self.assertIsNone(T.media(0.01, -0.012))
        # la malla de la media es su cara de afuera, la que se ve, y la tela la engruesa hacia adentro. Iba al revés (la
        # malla `TELA` por dentro y el grueso hacia afuera) y la cara que se ve salía por la normal de la malla ya tejida,
        # que junto a la boca del zapato va torcida: ahí la media baja de 2 mm por fuera de la piel a ir bajo el cuero
        ropa = (ROOT / "sports" / "ropa_lab3d.py").read_text(encoding="utf-8")
        medias = ropa.split("\ndef medias(")[1].split("\ndef ")[0]
        self.assertIn("_hasta_el_zapato(", medias)
        self.assertIn("hacia_adentro=True", medias)
        hasta = ropa.split("\ndef _hasta_el_zapato(")[1].split("\ndef ")[0]
        self.assertIn("talla_lab3d.media(", hasta)
        self.assertNotIn("- TELA", hasta)
        capa = ropa.split("\ndef _capa(")[1].split("\ndef ")[0]
        self.assertIn("hacia_adentro: bool = False", capa)                # las demás prendas siguen engrosando hacia afuera
        self.assertIn("b.thickness, b.offset = TELA, -1.0 if hacia_adentro else 1.0", capa)
        self.assertIn("_paredes(", hasta)                                # el cuero que tapa cada punto, por su normal
        self.assertIn("ray_cast(", ropa.split("\ndef _paredes(")[1].split("\ndef ")[0])
        # qué tan cerca queda la boca se mide contra el cuero, no contra el vértice tapado más cercano: la malla del actor
        # alto trae los puntos de la pierna a 2 cm uno de otro y la media salía gruesa (8 mm) a 5 mm de la boca
        self.assertIn("find_nearest(", hasta)
        self.assertIn("TELA = 0.004", ropa)
        # el zapato, sin la calceta que trae cosida (la de Rain): esa se tiñe como la media y no cuenta como cuero
        zapato = ropa.split("\ndef _zapato(")[1].split("\ndef ")[0]
        self.assertIn('".socks"', zapato)
        self.assertIn('"MIRROR"', zapato)                               # el zapato del actor alto es media malla con espejo
        # el zapato se lleva a las medidas del cuerpo con lo que cada malla guarda de su lugar en el esqueleto, no con su
        # lugar en el mundo: en la escena la malla del cuerpo va oculta en pantalla y el suyo se queda viejo. Con la tenista
        # (119, 30 dic) el cuerpo decía estar en (0, 0, 0) y su zapato en (-1.11, 0.06, -0.03): la media no encontraba el
        # zapato, salía entera a 10 mm desde 3.5 cm del piso y tapaba todo el tenis menos la puntera
        self.assertNotIn("matrix_world", zapato)
        self.assertIn("_en_su_esqueleto(", zapato)
        lugar = ropa.split("\ndef _en_su_esqueleto(")[1].split("\ndef ")[0]
        self.assertIn("matrix_parent_inverse", lugar)
        self.assertIn("matrix_basis", lugar)
        self.assertNotIn("matrix_world", lugar)
        self.assertIn("_calceta_del_zapato(", ropa.split("\ndef tenis(")[1].split("\ndef ")[0])
        self.assertIn("_calceta_del_zapato(", ropa.split("\ndef uniforme_futbol(")[1].split("\ndef ")[0])
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("talla_lab3d.media", guia)
        self.assertIn("MEDIA_SOBRE_EL_ZAPATO", guia)

    def test_dentro_del_zapato_la_media_va_con_el_zapato(self):
        """30 dic, quien corre de puntas (123, cuadro 13), visto muy de cerca: con el pie de puntas la lengüeta se separa
        de la espinilla y debajo asomaban la orilla de la media (se cortaba a 2 cm de la boca) y una mancha de piel. Es de
        los actores: su piel se dobla con la espinilla (a 8 o 10 cm del piso, la mitad de su peso) y su zapato, con el pie
        (8 o 9 partes de 10); ellos esconden esa piel bajo el pantalón. La parte de la media que el zapato tapa se mueve
        con el zapato: cada punto toma los huesos del cuero que lo tapa, poco a poco desde la boca (`talla_lab3d.prende`,
        `talla_lab3d.pesos_de_media`). La media que se ve sigue con la piel, como la dobla quien actúa: probé a llevarla
        también con el zapato junto a su orilla y la regla MEDIA_SOBRE_EL_ZAPATO midió lo mismo en las tres poses (0); en
        la estirada de tenis bajaba la medida sin dejarla en 0 (3.2 mm en 2 puntos contra 8.1 en 15), así que no se
        agregó: eso lo resuelve el empujón del zapato (`test_el_zapato_empuja_la_media`). (La primera medida de esto, «13
        puntos de 4 a 10.3 mm por fuera del cuero», contaba la cara de adentro de la lengüeta del actor alto, que ya en
        reposo entra de 6.6 a 8.9 mm en su piel: no medía lo que se ve.)"""
        from sports import talla_lab3d as T
        self.assertTrue(0.008 <= T.MEDIA_PRENDE <= 0.03)
        self.assertEqual(T.prende(0.0), 0.0)                             # en la boca, con la piel: ahí sigue a la pierna
        self.assertEqual(T.prende(T.MEDIA_PRENDE), 1.0)                  # ya adentro, con el zapato
        self.assertEqual(T.prende(0.2), 1.0)
        self.assertEqual(T.prende(None), 1.0)                            # sin boca a la vista cerca: todo adentro
        serie = [T.prende(T.MEDIA_PRENDE * i / 40) for i in range(41)]
        self.assertEqual(serie, sorted(serie))
        self.assertLess(max(b - a for a, b in zip(serie, serie[1:])), 0.05)          # sin escalón
        for sobra in ("MEDIA_SUELTA", "MEDIA_APRIETA"):                  # la prueba que no se quedó no deja nada
            self.assertFalse(hasattr(T, sobra))
        piel = {"DEF-Shin2.L": 0.48, "DEF-Foot.L": 0.52}                 # la piel de Rain a 7 cm del piso
        cuero = {"DEF-Foot.L": 0.92, "DEF-Toe.L": 0.02, "DEF-Shin2.L": 0.02}         # y su zapato ahí (no suma 1: se iguala)
        self.assertEqual(T.pesos_de_media(piel, cuero, 0.0), piel)
        todo = T.pesos_de_media(piel, cuero, 1.0)
        self.assertAlmostEqual(sum(todo.values()), 1.0)
        self.assertAlmostEqual(todo["DEF-Foot.L"], 0.92 / 0.96)
        self.assertNotIn("DEF-Shin2.R", todo)
        media = T.pesos_de_media(piel, cuero, 0.5)
        self.assertAlmostEqual(sum(media.values()), 1.0)
        self.assertAlmostEqual(media["DEF-Foot.L"], (0.52 + 0.92 / 0.96) / 2)
        self.assertAlmostEqual(media["DEF-Shin2.L"], (0.48 + 0.02 / 0.96) / 2)
        self.assertEqual(T.pesos_de_media(piel, {}, 1.0), piel)          # cuero sin huesos (no debería): se queda con la piel
        self.assertEqual(T.pesos_de_media({}, {"DEF-Foot.R": 2.0}, 0.3), {"DEF-Foot.R": 1.0})
        self.assertNotIn("DEF-Toe.L", T.pesos_de_media(piel, {"DEF-Foot.L": 1.0, "DEF-Toe.L": 0.0}, 1.0))
        ropa = (ROOT / "sports" / "ropa_lab3d.py").read_text(encoding="utf-8")
        hasta = ropa.split("\ndef _hasta_el_zapato(")[1].split("\ndef ")[0]
        for pieza in ("talla_lab3d.prende(", "talla_lab3d.pesos_de_media(", "layers.deform", "_huesos_del_cuero("):
            self.assertIn(pieza, hasta)
        huesos = ropa.split("\ndef _huesos_del_cuero(")[1].split("\ndef ")[0]
        self.assertIn("use_deform", huesos)                              # solo huesos que mueven malla: ni máscaras ni lados
        self.assertIn("talla_lab3d.del_otro_lado(", huesos)              # la mitad de espejo del zapato del actor alto
        self.assertEqual(T.del_otro_lado("DEF-Foot.L"), "DEF-Foot.R")
        self.assertEqual(T.del_otro_lado("DEF-Toes.R"), "DEF-Toes.L")
        self.assertEqual(T.del_otro_lado("DEF-Spine"), "DEF-Spine")
        # las formas con que la piel se corrige al doblarse no son del zapato: lo que va con él las deja
        self.assertIn("layers.shape", hasta)
        # y el cuero se busca también por dentro de la piel: la lengüeta del actor alto entra hasta 9 mm en su espinilla
        self.assertIn("METIDO = 0.012", ropa)
        self.assertIn("co - normal * METIDO", ropa.split("\ndef _paredes(")[1].split("\ndef ")[0])
        # la piel bajo la media, junto al zapato, no se dibuja: asomaba entre la media y la lengüeta con el pie de puntas.
        # Va después del short, que es el que enseña la pierna
        self.assertIn("_piel_bajo_la_media(actor)", ropa.split("\ndef medias(")[1].split("\ndef ")[0])
        bajo = ropa.split("\ndef _piel_bajo_la_media(")[1].split("\ndef ")[0]
        self.assertIn("_tapado(", bajo)
        self.assertIn("SOBRE_LA_BOCA", bajo)
        vestir = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertLess(vestir.index("R.de_corto("), vestir.index("R.tenis("))
        self.assertLess(vestir.index("R.de_corto("), vestir.index("R.uniforme_futbol("))
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("talla_lab3d.prende", guia)

    def test_la_media_que_tapa_el_zapato_se_mide_sola(self):
        """MEDIA_SOBRE_EL_ZAPATO, al vestir: la media dibujada sobre el zapato (30 dic: iba toda a 1 cm de la piel y tapaba
        el zapato de los 3.5 cm para arriba). Se mide con las mallas ya dobladas, en los cuadros que se visten: de cada
        punto de la cara de afuera de la media que se ve (sin cuero por fuera), cuánto cuero le queda debajo. Lo más que
        puede tapar es su propio grueso al entrar al zapato. Probada contra la media vieja y la corregida en tres poses
        (123 cuadro 13, 119 cuadro 7 y 152 cuadro 85): la vieja, de 38 a 59 puntos, hasta 8.4 mm; la corregida, 0. Corrida
        después en más escenas encontró lo que esas poses no tenían: con el tobillo muy doblado la media montaba la orilla
        del zapato (`test_el_zapato_empuja_la_media`)."""
        from sports import talla_lab3d as T
        self.assertEqual(T.SOBRE_EL_CUERO, T.MEDIA_EN_LA_BOCA)
        self.assertIsNone(T.revisar_media([]))
        self.assertIsNone(T.revisar_media([(10, "l", 0.0015), (11, "r", T.SOBRE_EL_CUERO)]))
        self.assertEqual(T.revisar_media([(10, "l", 0.0015), (11, "r", 0.0148), (11, "r", 0.006), (12, "l", 0.004)]),
                         (0.0148, 11, "r", 3))                           # lo peor, dónde, y cuántos puntos se pasan
        ropa = (ROOT / "sports" / "ropa_lab3d.py").read_text(encoding="utf-8")
        mide = ropa.split("\ndef media_sobre_el_zapato(")[1].split("\ndef ")[0]
        # no se apoya en cómo se tejió (`_zapato`, en reposo): mide lo que sale en el render, doblado, cuadro por cuadro
        self.assertNotIn("_zapato(", mide)
        self.assertNotIn("_paredes(", mide)
        for pieza in ("frame_set(", "evaluated_get(", "matrix_world", "ray_cast(", '".socks"', "SOLIDIFY"):
            self.assertIn(pieza, mide)
        self.assertEqual(mide.count("ray_cast("), 2)                     # hacia afuera (¿lo tapa el cuero?) y hacia adentro
        # la malla de la media ya es su cara de afuera: se mide desde ella, sin sumarle la tela
        self.assertNotIn("TELA", mide)
        # lo que va del todo con el zapato (dentro de él, lejos de la boca) no se lee: se mueve pegado al cuero que lo
        # tapa y no sale. Sin esto la regla marcaba un punto dentro de la puntera, que no se ve: el cuero de enfrente le
        # queda a más de lo que se busca y el de atrás, a 16.4 mm (30 dic, al cambiar desde dónde se mide)
        self.assertIn('"adentro"', mide)
        # la calceta cosida al zapato de Rain ya va teñida con el material de la media (`_calceta_del_zapato`) y deja de
        # llamarse `.socks`: lo que el zapato lleva del material de la media es media, no cuero (30 dic: la regla la
        # contaba como cuero y marcaba 5 puntos, hasta 3.9 mm, de media sobre media)
        self.assertIn("media.material_slots", mide)
        self.assertIn("hide_viewport = escondida", mide)                 # deja las mallas como estaban
        # si quien actúa se dibuja o no se mira cuadro por cuadro, ya evaluado: hay tomas que lo esconden (las del tiro
        # libre) y, medida con la escena parada en una de esas, la regla no leía nada y lo daba por bueno (30 dic: la
        # patada del 132 marcaba 14.4 mm al vestir y 0 lecturas después)
        self.assertLess(mide.index("frame_set("), mide.index("hide_render"))
        self.assertIn("evaluated_get(dg).hide_render", mide)
        vestir = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8").split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("R.media_sobre_el_zapato(", vestir)
        self.assertIn("talla_lab3d.revisar_media(", vestir)
        self.assertIn("✗ MEDIA_SOBRE_EL_ZAPATO", vestir)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("MEDIA_SOBRE_EL_ZAPATO", guia)
        self.assertIn("talla_lab3d.revisar_media", guia)

    def test_el_zapato_empuja_la_media(self):
        """30 dic, al medir MEDIA_SOBRE_EL_ZAPATO en más escenas que las tres poses: con el tobillo muy doblado, la media
        de quien actúa le montaba la orilla del zapato (al actor alto: patada del 088, por atrás del talón, hasta 16.6 mm
        en 18 puntos; estirada de tenis del 119, sobre la lengüeta, 8.1 mm en 20; tiro de básquet del 120, 6.7 mm en 6. A
        la actriz chica, 14.4 mm en 21 en la patada del 132). La media que se ve sigue a la pierna y el zapato al pie: en
        esas poses el cuello del zapato se mete en la pierna. Ahora el cuero empuja la media en cada cuadro
        (`_el_zapato_empuja`): el punto de la media que tiene cuero debajo queda `BAJO_EL_CUERO` por debajo de él, y la
        orilla del zapato se ve por delante. Lo que va del todo con el zapato (`talla_lab3d.adentro`) no se empuja. Medido
        con la regla en esas cuatro jugadas: sin el empujón, de 12.2 a 14.4 mm en las dos patadas y en el tenis; con él,
        0 (una lectura de 0.2 mm en el tenis). La primera prueba lo empeoraba: empujaba en los dos sentidos de la normal,
        y al punto que ya iba bajo el cuero lo sacaba 5 mm por fuera."""
        from sports import talla_lab3d as T
        # del todo con el zapato: tapado y a más de `MEDIA_PRENDE` de la boca. En la boca, y lo que se ve, no
        self.assertTrue(T.adentro(T.prende(None)))
        self.assertTrue(T.adentro(T.prende(T.MEDIA_PRENDE)))
        self.assertTrue(T.adentro(T.prende(0.2)))
        self.assertFalse(T.adentro(T.prende(T.MEDIA_PRENDE * 0.9)))
        self.assertFalse(T.adentro(T.prende(0.0)))
        self.assertFalse(T.adentro(0.0))
        ropa = (ROOT / "sports" / "ropa_lab3d.py").read_text(encoding="utf-8")
        hasta = ropa.split("\ndef _hasta_el_zapato(")[1].split("\ndef ")[0]
        self.assertIn("talla_lab3d.adentro(", hasta)
        self.assertIn('"adentro"', hasta)
        medias = ropa.split("\ndef medias(")[1].split("\ndef ")[0]
        self.assertIn("_el_zapato_empuja(actor, ", medias)
        empuja = ropa.split("\ndef _el_zapato_empuja(")[1].split("\ndef ")[0]
        for pieza in ('"SHRINKWRAP"', '"PROJECT"', "ALCANCE", "-talla_lab3d.BAJO_EL_CUERO", '"adentro"',
                      "invert_vertex_group", "modifiers.move("):
            self.assertIn(pieza, empuja)
        # solo hacia adentro: por la normal hacia afuera sacaba del zapato lo que ya iba debajo del cuero
        self.assertIn("use_negative_direction, m.use_positive_direction = True, False", empuja)
        # el zapato que trae calceta cosida en la misma malla (el de Rain) empuja con una copia suya sin la calceta
        # (`_solo_el_cuero`): entera, la tomaría por cuero y metería la media debajo de ella. Sin empujón, a la actriz
        # chica la regla le marcó 14.4 mm en 21 puntos en la patada del 132 (30 dic)
        self.assertIn('".socks"', empuja)
        self.assertIn("_solo_el_cuero(", empuja)
        copia = ropa.split("\ndef _solo_el_cuero(")[1].split("\ndef ")[0]
        for pieza in ("bmesh.ops.delete(", 'context="FACES"', "material_index", "hide_render = True", "visible_camera",
                      'f"cuero_{actor.nombre}"'):
            self.assertIn(pieza, copia)
        self.assertNotIn("mallas.append", copia)                         # no es ropa ni cuerpo: nadie más la toca ni la enseña
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        self.assertIn("_el_zapato_empuja", guia)
        self.assertIn("talla_lab3d.adentro", guia)

    def test_el_pie_que_flota_a_ras_se_posa(self):
        """30 dic, con la fila 105 ya corregida y medida en la cola: quien espera la pelota en el béisbol (136) quedaba 5 mm
        arriba del piso en el primer cuadro y el pitcher (072), 3: el muñeco abre las piernas sin bajar la cadera y sus pies
        se despegan unos milímetros (con su zapato, que es una bola, no se nota). El pie de quien actúa que queda a menos de
        `POSA[0]` del piso se posa en él y, de ahí a `POSA[1]`, va alcanzando su altura: el que da el paso o brinca sigue en
        el aire. Y el zapato del actor alto es 3 mm más hondo en el talón que adelante (`tacon`; medido plano en el golf, en
        la pista y con Pelé: talón -2.9, medio -1.9, punta +0.1): con el pie plano el talón bajaba esos 3 mm del piso."""
        from sports import talla_lab3d as T
        self.assertTrue(0.004 <= T.POSA[0] < T.POSA[1] <= 0.02)             # metros de quien actúa
        self.assertEqual([T.PIE_DE[q]["tacon"] for q in ("snow", "rain", "rain descalza")], [0.0029, 0.0, 0.0])
        frente, arriba = (0.0, -1.0, 0.0), (0.0, 0.0, 1.0)
        for quien, s in (("snow", 2.3), ("rain", 2.4), ("rain descalza", 2.3)):
            e, m = T.escala(quien, s), T.PIE_DE[quien]
            hondo = (m["suela"] + m["tacon"]) * e                           # el tobillo, con el pie plano en el piso

            def queda(mm: float) -> float:                                  # dónde acaba (mm suyos) lo más bajo del pie que venía a `mm` del piso
                sube, dobla = T.pisa(quien, e, (0.0, 0.0, hondo + mm / 1000 * e), frente, arriba, 0.0)
                self.assertEqual(dobla, 0.0)
                return mm + sube / e * 1000

            for mm in (0.0, 0.5, 3.0, 5.0, T.POSA[0] * 1000):               # flotando a ras: al piso
                self.assertAlmostEqual(queda(mm), 0.0)
            for mm in (T.POSA[1] * 1000, 20.0, 80.0, 500.0):                # en el aire: como viene
                self.assertAlmostEqual(queda(mm), mm)
            for mm in (-3.0, -20.0, -76.0):                                 # hundido: al piso, como antes
                self.assertAlmostEqual(queda(mm), 0.0)
            serie = [round(queda(0.25 * i), 9) for i in range(100)]         # de 0 a 25 mm: sube parejo, sin brincos y sin bajar del piso
            self.assertEqual(serie, sorted(serie))
            self.assertGreaterEqual(min(serie), 0.0)
            self.assertLess(max(b - a for a, b in zip(serie, serie[1:])), 0.75)
            # con el talón del actor alto: plano en el piso, adelante queda esos 3 mm arriba y nada baja
            sube, _ = T.pisa(quien, e, (0.0, 0.0, m["suela"] * e), frente, arriba, 0.0)
            self.assertAlmostEqual(sube, m["tacon"] * e)
            # de puntas y flotando 3 mm: la articulación de los dedos baja al piso y los dedos doblan sobre él
            a = math.radians(18.0)
            z = m["dedos"] * e * math.sin(a) + m["suela"] * e * math.cos(a) + 0.003 * e
            sube, dobla = T.pisa(quien, e, (0.0, 0.0, z), (0.0, -math.cos(a), -math.sin(a)), (0.0, -math.sin(a), math.cos(a)), 0.0)
            self.assertAlmostEqual(sube, -0.003 * e)
            self.assertAlmostEqual(dobla, 18.0)
            # quien va en patines no se posa: su zapato va sobre la cuchilla, 33 mm arriba del hielo, y ladeado con ella la
            # orilla le queda a menos de 14 (el portero de hockey bajaba 2 mm hacia su cuchilla, medido el 30 dic). Subir, sí sube
            self.assertEqual(T.pisa(quien, e, (0.0, 0.0, hondo + 0.004 * e), frente, arriba, 0.0, posa=False), (0.0, 0.0))
            self.assertAlmostEqual(T.pisa(quien, e, (0.0, 0.0, hondo - 0.01), frente, arriba, 0.0, posa=False)[0], 0.01)
        pies = (ROOT / "sports" / "pies_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("posa=not en_patines", pies.split("\ndef plantar(")[1].split("\ndef ")[0])
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("talla_lab3d.asienta", "POSA", "tacon"):
            self.assertIn(mencion, guia)

    def test_quien_nada_pisa_descalza(self):
        """30 dic, con la fila 105: quienes nadan salen descalzos (`actor3d.Actor.de_nadador` esconde los tenis de Rain) y la
        planta de su pie queda a 72.0 mm del tobillo, no a los 76.3 de su zapato (medido en el reposo del esqueleto, con la
        piel sin la máscara que le quita los pies). Junto a la alberca pisa con la planta: ni hundida ni flotando."""
        from sports import piernas_lab3d, talla_lab3d as T
        self.assertEqual(T.PIE_DE["rain descalza"], {"suela": 0.0720, "tacon": 0.0, "talon": 0.0415, "dedos": 0.1044, "punta": 0.1714, "ancho": 0.088})
        self.assertEqual(T.quien_pisa("rain", "natacion"), "rain descalza")
        self.assertEqual(T.quien_pisa("rain", "futbol"), "rain")
        self.assertEqual(T.quien_pisa("snow", "natacion"), "snow")          # solo nada Rain: de Snow no hay pie descalzo medido
        self.assertEqual(T.quien_pisa("snow", "tenis"), "snow")
        self.assertIn('o.name.startswith(("GEO-rain-shoes"', (ROOT / "sports" / "actor3d.py").read_text(encoding="utf-8"))
        s = 2.3
        e = T.escala("rain descalza", s)
        pie = T.PIE_DE["rain descalza"]
        # de la cadera a la planta, lo que el muñeco de la cadera al piso; y el tobillo sube lo que mide su pie
        self.assertAlmostEqual((T.PIERNA_DE["rain"] + pie["suela"]) * e, (T.PIERNA_MUNECO + piernas_lab3d.TOBILLO) * s)
        self.assertAlmostEqual(piernas_lab3d.TOBILLO * s + T.sube_el_tobillo("rain descalza", e, s) - pie["suela"] * e, 0.0)
        self.assertTrue(0.0 < T.talla("rain descalza") - T.talla("rain") < 0.006)      # medio punto más alta que calzada
        self.assertEqual(T.pisa("rain descalza", e, (0.0, 0.0, pie["suela"] * e), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), 0.0), (0.0, 0.0))
        sube, dobla = T.pisa("rain descalza", e, (0.0, 0.0, pie["suela"] * e - 0.02), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), 0.0)
        self.assertAlmostEqual(sube, 0.02)
        self.assertEqual(T.talla("nadie descalza"), 1.0)                    # quien no tiene medidas se queda como es

    def test_el_piso_de_quien_actua_es_el_que_se_ve(self):
        """30 dic, con la fila 105. Para que el zapato no baje del piso hay que saber dónde está el piso bajo cada pie, y el
        muñeco no lo dice: con el pie de puntas su propia suela baja 11 mm, la jugada del golf lo planta 8 mm bajo el pasto
        y en el hielo hay nieve pintada 6 mm arriba. Se mide: de lo grande que se ve en el render, lo más alto que queda
        bajo el tobillo. Medido en 13 escenas: la cancha (30 por 47), la pista (240 por 26), el piso del taller (22 por 17,
        con la cancha oculta a la misma altura: esa no cuenta) y la nieve del hielo (26 por 26). El agua de la alberca no
        es piso (el pie que patalea sale del agua y vuelve a entrar), ni la franja angosta que deja quien limpia el
        hielo, ni nada del tamaño de un pie."""
        from sports import talla_lab3d as T
        for nombre, ancho, largo in (("Plane", 30.0, 47.2), ("pista", 239.6, 26.0), ("piso_cuarto", 22.0, 17.0), ("nieve_hielo", 26.0, 26.0),
                                     ("fondo_alberca", 100.8, 11.0)):
            self.assertTrue(T.es_piso(nombre, ancho, largo), nombre)
        for nombre, ancho, largo in (("agua", 131.5, 11.0), ("agua.001", 66.1, 11.0), ("franja_limpia", 1.2, 11.1), ("senala_pie_l", 0.3, 0.5),
                                     ("balon", 0.5, 0.5), ("base", 0.9, 0.9)):
            self.assertFalse(T.es_piso(nombre, ancho, largo), nombre)
        self.assertTrue(4.0 <= T.PISO_MIDE <= 10.0)                 # de lado, en el mundo: más que cualquier cosa que se carga o se pisa de paso
        self.assertTrue(0.85 <= T.PISO_VE_ARRIBA < 1.0)             # y ve hacia arriba: una rampa empinada o una pared no son piso
        self.assertEqual(T.SIN_PISO, ("agua",))
        fuente = (ROOT / "sports" / "pies_lab3d.py").read_text(encoding="utf-8")
        busca = fuente.split("\ndef pisos(")[1].split("\ndef ")[0] + fuente.split("\ndef piso_bajo(")[1].split("\ndef ")[0]
        self.assertIn("talla_lab3d.es_piso(o.name, o.dimensions.x, o.dimensions.y)", busca)
        self.assertIn("hide_render", busca)                         # el piso oculto no cuenta, aunque esté a la misma altura
        # ni el que no está ni a la vista del programa (la cancha de producción bajo la alberca): no tiene malla que medir
        # y el rayo truena («Object 'Plane' has no evaluated mesh data», 30 dic, al buscar el piso de lo que va pintado)
        self.assertIn("not o.visible_get()", busca)
        self.assertIn(".ray_cast(", busca)
        self.assertIn("talla_lab3d.PISO_VE_ARRIBA", busca)
        self.assertNotIn("scene.ray_cast", busca)                   # objeto por objeto: el rayo de la escena se queda en el piso oculto

    def test_el_pie_que_baja_del_piso_se_mide_solo(self):
        """30 dic, las reglas de la fila 105. Con muñecos, en el control de cada escena (y del pull request): PIE_BAJO_EL_PISO
        si algún pie del muñeco baja del piso que se ve más de 2 centésimas de su alto (lo de siempre son 4 milésimas con
        el pie de puntas y con la jugada del golf); así no entra a la cola una jugada que entierre un pie ni un piso falso
        que se lo levantaría a quien lo actúa. Y al vestir, con la malla del zapato de quien actúa: ZAPATO_BAJO_EL_PISO si
        la suela baja más de 6 mm suyos (3 pixeles de cuerpo entero) y ZAPATO_EN_EL_AIRE si el pie que el muñeco tiene en
        el piso (plano, de puntas o ladeado) le queda a más de 8 mm."""
        from sports import talla_lab3d as T
        self.assertTrue(0.015 <= T.HUNDIDO <= 0.025)
        self.assertEqual(T.revisar_pies([]), [])
        self.assertEqual(T.revisar_pies([(1, "l", 0.004), (30, "r", -0.2), (60, "l", 0.011)]), [])
        self.assertEqual(T.revisar_pies([(1, "l", 0.004), (30, "r", 0.031), (60, "r", 0.05), (90, "l", 0.022)]),
                         [("PIE_BAJO_EL_PISO", 60, "r", 0.05), ("PIE_BAJO_EL_PISO", 90, "l", 0.022)])        # el peor cuadro de cada pie
        # con quien actúa: (cuadro, lado, lo que su suela queda bajo el piso en metros suyos, ¿el muñeco tiene ese pie en el piso?)
        self.assertTrue(0.004 < T.TOCA <= 0.008)                    # el pie plano del muñeco va 4 milésimas de su alto sobre el piso
        self.assertTrue(0.004 <= T.BAJO_EL_PISO <= 0.008)
        self.assertTrue(0.006 <= T.EN_EL_AIRE <= 0.012)
        self.assertEqual(T.revisar_suelas([]), [])
        self.assertEqual(T.revisar_suelas([(1, "l", 0.002, True), (10, "r", -0.003, True), (20, "l", -0.3, False)]), [])   # en el aire, sin plantar: bien
        self.assertEqual(T.revisar_suelas([(1, "l", 0.045, True), (10, "l", 0.083, True), (20, "r", 0.007, False)]),
                         [("ZAPATO_BAJO_EL_PISO", 10, "l", 0.083), ("ZAPATO_BAJO_EL_PISO", 20, "r", 0.007)])   # así salía Pelé: 45 a 83 mm
        self.assertEqual(T.revisar_suelas([(1, "l", -0.02, True), (10, "l", -0.009, True), (20, "r", -0.02, False)]),
                         [("ZAPATO_EN_EL_AIRE", 1, "l", 0.02)])
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        control = escena.split("\ndef revisar_escena(")[1].split("\ndef ")[0]
        self.assertIn("pies_lab3d.pies_del_muneco(", control)
        self.assertIn("talla_lab3d.revisar_pies(", control)
        vestir = escena.split("\ndef vestir_actores(")[1].split("\ndef ")[0]
        self.assertIn("pies_lab3d.suelas(act, p, ", vestir)
        self.assertIn("talla_lab3d.revisar_suelas(", vestir)
        mide = (ROOT / "sports" / "pies_lab3d.py").read_text(encoding="utf-8").split("\ndef suelas(")[1].split("\ndef ")[0]
        self.assertIn("pies_del_muneco(p, hay)", mide)              # «en el piso» lo dice el pie del muñeco contra el piso que se ve
        self.assertIn("talla_lab3d.TOCA", mide)
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for regla in ("PIE_BAJO_EL_PISO", "ZAPATO_BAJO_EL_PISO", "ZAPATO_EN_EL_AIRE"):
            self.assertIn(regla, guia)

    def test_quien_actua_se_planta_solo_en_el_laboratorio(self):
        """30 dic, fila 105: lo que arregla los pies de quien actúa envuelve tres funciones del doblaje de producción
        (`actor3d.Actor.doblar`, `_reposo_muneco` y `_contactos`) sin tocar su archivo, y solo se carga con el laboratorio
        (`escena_lab3d.preparar`). Producción sigue igual hasta que SM decida pasar el 3D del laboratorio a los videos."""
        produccion = (ROOT / "sports" / "actor3d.py").read_text(encoding="utf-8")
        for linea in ("W = piezas[fin].matrix_world.translation.copy()", "self.s *= (p.muslo_l + p.pierna_l) / pierna",
                      '("FK-Thigh.L", "cadera_l"), ("FK-Shin.L", "rodilla_l"), ("FK-Foot.L", "tobillo_l")',
                      "reposo = self._reposo_muneco()", "self._contactos(piezas, reposo, inv, f)"):
            self.assertIn(linea, produccion)                        # lo que se envuelve sigue como estaba, y con esos nombres
        for archivo in ("actor3d.py", "escena3d.py", "personaje3d.py", "actores.py"):
            fuente = (ROOT / "sports" / archivo).read_text(encoding="utf-8")
            self.assertNotIn("pies_lab3d", fuente)
            self.assertNotIn("talla_lab3d", fuente)
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("from sports import pies_lab3d", escena)
        planta = escena.split("\ndef _plantar_a_quien_actua(")[1].split("\ndef ")[0]
        self.assertIn('os.getenv("ENTY_ACTOR_JUGADAS")', planta)    # sin actores no se carga el doblaje
        self.assertIn("from sports import actor3d", planta)
        self.assertIn("pies_lab3d.plantar(actor3d.Actor)", planta)
        self.assertIn("    _plantar_a_quien_actua()\n", escena.split("\ndef preparar(")[1].split("\ndef ")[0])
        pies = (ROOT / "sports" / "pies_lab3d.py").read_text(encoding="utf-8")
        planta = pies.split("\ndef plantar(")[1].split("\ndef ")[0] if "\ndef plantar(" in pies else ""
        for pieza in ('getattr(clase, "plantada", False)', "clase.plantada = True", "clase.doblar, clase._reposo_muneco, clase._contactos = "):
            self.assertIn(pieza, planta)
        for pieza in ("talla_lab3d.quien_pisa(", "talla_lab3d.talla(", "talla_lab3d.sube_el_tobillo(", "talla_lab3d.pisa(", '"FK-W-Foot.',
                      "matrix_local", 'keyframe_insert("rotation_euler"', "talla_lab3d.escala("):
            self.assertIn(pieza, pies)
        self.assertNotIn("import actor3d", pies)                    # no carga el doblaje: recibe la clase
        guia = (ROOT / "CALIDAD.md").read_text(encoding="utf-8")
        for mencion in ("pies_lab3d.plantar", "FK-W-Foot"):
            self.assertIn(mencion, guia)

    def test_el_gimnasio_de_1891_no_tiene_la_cancha_de_hoy(self):
        from PIL import Image
        from sports import sedes_lab3d
        with tempfile.TemporaryDirectory() as d:
            im = Image.open(sedes_lab3d.duela(Path(d) / "duela.png")).convert("L")
            self.assertLess(im.getextrema()[1], 170)                                # sin una sola raya blanca
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn('sede.get("tipo") == "springfield"', fuente)

    # ---- crítica del 30 dic (162 y 163)

    def test_el_trece_de_cabeza_se_ve_en_la_espalda(self):
        g = {"deporte": "ciclismo", "scenes": [{"narration_es": "¿Por qué se ponen el trece de cabeza?", "dibujo": {"lugar": "carretera"}},
                                                {"narration_es": "Es una costumbre.", "dibujo": {"lugar": "carretera"}}]}
        self.assertEqual([(d.get("dorsal"), d.get("de_cabeza")) for d in lab3d.elenco(g)], [("13", True)] * 2)
        otro = {**g, "scenes": [{"narration_es": "El trece ganó la etapa.", "dibujo": {"lugar": "carretera"}}]}
        self.assertIsNone(lab3d.dorsal_de_cabeza(otro))
        self.assertIsNone(lab3d.dorsal_de_cabeza({**g, "deporte": "futbol"}))

    def test_la_copa_de_hockey_es_la_suya(self):
        self.assertIn("copa_hockey", lab3d.OBJETOS)
        self.assertNotIn("copa_hockey", lab3d.PARECIDOS)                            # salía la copa dorada de siempre

    def test_el_area_antigua_y_el_peloton_se_muestran(self):
        def falta(dep, **d):
            return lab3d.faltantes(d, dep)
        self.assertEqual(falta("futbol", lugar="estadio", accion="patear", porteria=True, area="sin_punto"), [])
        self.assertIn("área redonda", falta("futbol", lugar="estadio", accion="patear", porteria=True, area="redonda"))
        self.assertEqual(falta("ciclismo", lugar="carretera", peloton=True), [])
        self.assertIn("campo peloton", falta("futbol", lugar="estadio", peloton=True))
        self.assertEqual(len(_constantes("ciclismo_lab3d.py", "PELOTON")[0]), 5)
        self.assertGreaterEqual(len(_constantes("reparto_lab3d.py", "ORDEN")[0]), 5)     # nadie se repite en el pelotón

    def test_el_velodromo_es_de_madera_y_sus_bicis_no_llevan_frenos(self):
        # 1 ene, 148 y 116: salían en una carretera de campo, con palancas de freno y siempre la misma carrera
        for d in ({"velodromo": True}, {"velodromo": "aire_libre", "solo": True}, {"velodromo": True, "peloton": True}):
            self.assertEqual(lab3d.faltantes({"lugar": "carretera", **d}, "ciclismo"), [])
        self.assertIn("campo velodromo", lab3d.faltantes({"lugar": "pista", "velodromo": True}, "atletismo"))
        self.assertIn("campo velodromo", lab3d.faltantes({"lugar": "carretera", "accion": "senalar", "velodromo": True}, "ciclismo"))
        self.assertIn("campo solo", lab3d.faltantes({"lugar": "carretera", "solo": True, "peloton": True}, "ciclismo"))
        for voz, que in (("¿por qué las bicis de velódromo no tienen frenos?", "sin_frenos"), ("si la rueda gira, los pedales también.", "pedales"),
                         ("para bajar la velocidad, aguantan con las piernas el empuje de los pedales.", "piernas"), ("todos ruedan muy pegados.", None)):
            self.assertEqual(lab3d.velodromo(voz), que)
        plan = lab3d.plan_3d({"narration_es": "Si la rueda gira, los pedales también.", "dibujo": {"lugar": "carretera", "velodromo": True}}, 2, "ciclismo")
        self.assertEqual(plan["aparato"], "pedales")
        self.assertNotIn("aparato", lab3d.plan_3d({"narration_es": "Si la rueda gira, los pedales también.", "dibujo": {"lugar": "carretera"}}, 2, "ciclismo"))
        codigo = (ROOT / "sports" / "velodromo_lab3d.py").read_text(encoding="utf-8")
        self.assertNotIn('"freno"', codigo)
        self.assertIn("V.RELACION", (ROOT / "sports" / "ciclismo_lab3d.py").read_text(encoding="utf-8"))      # piñón fijo: el pedal va con la rueda

    def test_la_madera_del_velodromo_se_repite_sin_costura(self):
        # el módulo importa Blender: aquí solo se corre la función que pinta el piso
        import random
        arbol = ast.parse((ROOT / "sports" / "velodromo_lab3d.py").read_text(encoding="utf-8"))
        quiero = {"METRO", "ORILLA", "DENTRO", "madera"}
        nodos = [n for n in arbol.body if getattr(n, "name", "") in quiero
                 or isinstance(n, ast.Assign) and (getattr(n.targets[0], "id", "") in quiero or isinstance(n.targets[0], ast.Tuple) and n.targets[0].elts[0].id == "NEGRA")]
        m = {"random": random, "math": math}
        exec(compile(ast.Module(nodos, []), "velodromo", "exec"), m)
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            m["madera"](Path(t) / "piso.png")
            im = Image.open(Path(t) / "piso.png").convert("RGB")
        W, H = im.size
        a, b = m["DENTRO"]

        def tono(y):
            return im.getpixel((W // 2, int(H - (y - a) * H / (b - a))))
        r, g, az = tono(m["ROJA"])
        self.assertTrue(r > 2 * g and r > 2 * az)
        self.assertLess(max(tono(m["NEGRA"])), 70)
        self.assertGreater(tono(m["AZUL"])[2], 2 * tono(m["AZUL"])[0])
        madera = range(0, int(H * 0.5), 3)
        salto = sum(abs(im.getpixel((0, y))[0] - im.getpixel((W - 1, y))[0]) for y in madera) / len(madera)
        self.assertLess(salto, 12)                       # el mosaico se repite a lo largo: la orilla derecha sigue en la izquierda

    def test_en_el_hielo_se_juega_con_palo_disco_y_patines(self):
        # 163: los jugadores bateaban al aire con las manos vacías y los pies hundidos en el hielo
        hockey = (ROOT / "sports" / "hockey_lab3d.py").read_text(encoding="utf-8")
        jugada = hockey.split("\ndef patinar(")[1].split("\ndef ")[0]
        for cosa in ("_palo_de_jugador(", 'E.balon("hockey"', "equipar(", ".agarres"):
            self.assertIn(cosa, jugada)
        escena = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertIn("H.patinar(", escena)
        self.assertIn("H.con_patines()", escena)

    def test_la_palabra_viaja_con_su_numero_y_no_lo_pisa(self):
        aire, arriba = _constantes("escena_lab3d.py", "AIRE_ARRIBA", "PISA_NUMERO")
        self.assertGreaterEqual(aire, 0.4)
        self.assertLessEqual(arriba, 0.2)
        fuente = (ROOT / "sports" / "escena_lab3d.py").read_text(encoding="utf-8")
        self.assertEqual(fuente.count('ETIQUETA["pos"]'), 4)                        # se lee solo en `_sitio_palabra`; las otras lo fijan
        self.assertIn("PALABRA_PISA_NUMERO", fuente)


def _angulo(a, b, c) -> float:
    """Los grados del ángulo en `b` entre los tramos que van a `a` y a `c` (180: en línea recta)."""
    import math
    u, v = [a[i] - b[i] for i in range(3)], [c[i] - b[i] for i in range(3)]
    coseno = sum(x * y for x, y in zip(u, v)) / (math.sqrt(sum(x * x for x in u)) * math.sqrt(sum(x * x for x in v)))
    return math.degrees(math.acos(max(-1.0, min(1.0, coseno))))


def _cuerpos() -> dict:
    """Las medidas de cada quien (el muñeco, Rain y Snow), ya en su talla del laboratorio: las que usan la escena y sus jugadas."""
    from sports import talla_lab3d
    return talla_lab3d.CUERPO


def _altos() -> dict:
    """De la barbilla a la coronilla de cada quien, en su talla del laboratorio."""
    from sports import talla_lab3d
    return talla_lab3d.ALTO_CABEZA


def _constantes(archivo: str, *nombres: str) -> list:
    """Constantes de un módulo que importa Blender, sin importarlo (las pruebas corren sin bpy)."""
    arbol = ast.parse((ROOT / "sports" / archivo).read_text(encoding="utf-8"))
    d = {n.targets[0].id: n.value for n in arbol.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    return [ast.literal_eval(d[n]) for n in nombres]


def _de_clase(archivo: str, clase: str, nombre: str):
    """Una constante escrita dentro de una clase de un módulo que importa Blender (`Actor.MANOS`), sin importarlo."""
    arbol = ast.parse((ROOT / "sports" / archivo).read_text(encoding="utf-8"))
    cuerpo = next(n for n in arbol.body if isinstance(n, ast.ClassDef) and n.name == clase).body
    return next(ast.literal_eval(n.value) for n in cuerpo
                if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id == nombre)


def _cuentas(archivo: str, *nombres: str) -> list:
    """Como `_constantes`, para las que se escriben como una cuenta con otras (`0.04 * METRO`)."""
    arbol = ast.parse((ROOT / "sports" / archivo).read_text(encoding="utf-8"))
    d = {}
    for n in arbol.body:
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name):
            d[n.targets[0].id] = n.value
        elif isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Tuple) and isinstance(n.value, ast.Tuple):     # A, B = 1, 2
            d.update({t.id: v for t, v in zip(n.targets[0].elts, n.value.elts) if isinstance(t, ast.Name)})
    cuenta = {ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b, ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b}

    def vale(n):
        if isinstance(n, ast.Name):
            return vale(d[n.id])
        if isinstance(n, ast.BinOp):
            return cuenta[type(n.op)](vale(n.left), vale(n.right))
        return ast.literal_eval(n)
    return [vale(d[n]) for n in nombres]


if __name__ == "__main__":
    unittest.main()
