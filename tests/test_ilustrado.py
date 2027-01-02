"""Pruebas del 2D de Enty Sports (errores vistos en la revisión del 21 dic)."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from sports import calidad2d, graficos, ilustrado, tiempos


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
        self.assertIn("OBJETO_SIN_DIBUJO", reglas({"lugar": "objeto", "objeto": "paracaidas"}))
        for o in ("garrocha", "perro_salchicha", "tee", "monton_arena", "trofeo_americano", "copa_hockey", "saco_verde", "pelota_tenis_blanca"):
            self.assertNotIn("OBJETO_SIN_DIBUJO", reglas({"lugar": "objeto", "objeto": o}), o)

    def test_la_t_del_carril_se_ve(self):
        img = ilustrado.dibujar_escena({"lugar": "alberca", "vista": "fondo"}, 0.5, 4.0, 0, 11)
        self.assertLess(sum(img.getpixel((ilustrado.W // 2 + 120, int(ilustrado.H * 0.58)))), 150)

    def test_el_titular_cabe_en_la_hoja(self):
        import cairocffi
        ctx = cairocffi.Context(cairocffi.ImageSurface(cairocffi.FORMAT_ARGB32, 10, 10))
        for titulo in ("RABONA", "SUPER BOWL", "FUTBOLISTA DEL SIGLO"):
            ctx.set_font_size(1)
            alto = ilustrado.alto_titular(ctx, titulo, 600)
            ctx.set_font_size(alto)
            self.assertLessEqual(ctx.text_extents(titulo)[2], 600 * 0.88, titulo)

    def test_el_protagonista_no_sale_del_cuadro(self):
        """23 dic: al correr y al nadar el protagonista salía y se veían otros."""
        for plan in ({"lugar": "pista", "accion": "correr"}, {"lugar": "alberca"}):
            errores = calidad2d.revisar_escena("prueba", plan, "Ganó la carrera.", 9.0, 1, "es")
            self.assertNotIn("PROTAGONISTA_FUERA", {e["regla"] for e in errores}, plan)

    def test_garrocha_y_playa_si_la_voz_las_nombra(self):
        salto = {"lugar": "pista", "accion": "senalar", "_deporte": "atletismo"}
        self.assertIn("VOZ_SIN_DIBUJO", reglas(salto, "La garrocha era de bambú."))
        self.assertNotIn("VOZ_SIN_DIBUJO", reglas({**salto, "objeto": "garrocha"}, "La garrocha era de bambú."))
        arena = {"lugar": "gimnasio", "accion": "festejar", "_deporte": "voleibol"}
        self.assertIn("VOZ_SIN_DIBUJO", reglas(arena, "Se juega en la arena."))
        self.assertNotIn("VOZ_SIN_DIBUJO", reglas({**arena, "lugar": "playa"}, "Se juega en la arena."))

    def test_la_marca_de_agua_se_ve_todo_el_video(self):
        """24 dic: en el 2D la marca desaparecía en el cierre y una nube blanca pasaba detrás."""
        from sports import config
        from sports.__main__ import fin_marca
        g = {"scenes": [{"visual": {"tipo": "pregunta"}}, {"visual": {"tipo": "cierre"}}]}
        with mock.patch.object(config, "ESTILO", "ilustrado"):
            self.assertEqual(fin_marca(g, [4.0, 5.0]), 9.0)
        for plan in ({"lugar": "diamante"}, {"lugar": "carretera"}, {"lugar": "tenis"}, {"lugar": "lodo"}):
            errores = calidad2d.revisar_escena("prueba", plan, "Ganó la carrera.", 30.0, 1, "es")
            self.assertNotIn("MARCA_SOBRE_NUBE", {e["regla"] for e in errores}, plan)

    def test_moto_lunares_y_raqueta_si_la_voz_los_nombra(self):
        for frase, plan, extra in (
                ("Una moto va delante.", {"lugar": "carretera", "_deporte": "ciclismo"}, {"moto": True}),
                ("El mejor escalador viste de lunares.", {"lugar": "carretera", "_deporte": "ciclismo"}, {"camiseta": "lunares"}),
                ("Cada raquetazo gasta el fieltro.", {"lugar": "objeto", "objeto": "pelota_tenis", "_deporte": "tenis"}, {"objeto": "raqueta"})):
            self.assertIn("VOZ_SIN_DIBUJO", reglas(plan, frase), frase)
            self.assertNotIn("VOZ_SIN_DIBUJO", reglas({**plan, **extra}, frase), frase)

    def test_el_largo_de_un_solo_deporte_abre_en_ese_deporte(self):
        """24 dic: el largo de los Mundiales abría con corredores en una pista de atletismo."""
        from sports import largo
        ep = {"intro": [{}], "datos": [{"deporte": "futbol", "scenes": [{}]}] * 2, "cierre": [{}]}
        self.assertEqual({s["deporte"] for s in largo.escenas(ep)}, {"futbol"})
        ep["datos"] = [{"deporte": d, "scenes": [{}]} for d in ("futbol", "tenis")]
        self.assertEqual(largo.escenas(ep)[0]["deporte"], "general")

    def test_cada_bandera_del_2d_esta_para_el_3d(self):
        from sports import config
        for pais in ilustrado.BANDERAS:
            self.assertTrue((config.ASSETS / "banderas" / f"{pais}.png").exists(), pais)

    def test_la_porteria_se_dibuja(self):
        base = {"lugar": "estadio", "accion": "senalar"}
        a, b = (ilustrado.dibujar_escena(p, 1.0, 4.0, 0, 11) for p in (base, {**base, "porteria": True}))
        self.assertNotEqual(a.tobytes(), b.tobytes())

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


    def test_los_cuadros_3d_son_los_que_hace_blender(self):
        """25 dic: con 6.35 s y un pelito se esperaban 191 cuadros, Blender hacía 190 y la escena salía en 2D."""
        for k in range(20000, 90000, 7):
            dur = k / 10000
            blender = max(2, int(round(float(f"{dur:.3f}") * graficos.FPS_3D)))
            self.assertEqual(graficos.cuadros_3d(dur), blender)
            self.assertEqual(graficos.unidades_3d([{"dur": dur}])[-1]["hasta"], blender)

    def test_quien_lanza_no_batea_ni_patea(self):
        plan = {"lugar": "diamante", "_deporte": "beisbol"}
        frase = "El pitcher lanza la primera bola."
        reglas = lambda p: {e["regla"] for e in calidad2d.revisar_escena("x", p, frase, 4.0, 1, "es")}
        self.assertIn("ACCION_CONTRADICE", reglas(plan))
        self.assertEqual(reglas({**plan, "accion": "lanzar"}), set())

    def test_un_dato_de_otro_deporte_no_sale_con_futbol(self):
        """26 dic: el salto de esquí del largo «10 reglas» salía con portería y balón de fútbol."""
        self.assertNotEqual(tiempos.BALON["general"], "futbol")
        for v in ({"tipo": "numero", "valor": "7"}, {"tipo": "icono", "objeto": "rueda"}, {"tipo": "icono"}):
            self.assertFalse({n for n, _, _ in tiempos.eventos(v, "general", 5.0)} & {"patada", "red"})

    def test_antes_de_1930_se_juega_de_dia(self):
        """26 dic: un partido de 1925 salía de noche y con reflectores."""
        def noche(voz, **dibujo):
            return ilustrado.planes({"scenes": [{"narration_es": voz, "dibujo": {"lugar": "estadio", **dibujo}}]})[0].get("noche", True)
        self.assertFalse(noche("En mil novecientos veinticinco bastaron dos."))
        self.assertFalse(noche("Fue en mil novecientos treinta."))
        self.assertTrue(noche("En mil novecientos treinta y ocho."))
        self.assertTrue(noche("En mil novecientos veinticinco.", noche=True))

    def test_espalda_y_banderitas(self):
        """27 dic, en la cola: «¿Para qué sirven las banderitas?» no las enseñaba y todos nadaban crol."""
        plan = {"lugar": "alberca"}
        for voz, campo in (("Quien nada de espalda mira al techo.", {"estilo": "espalda"}), ("Las banderitas cruzan la alberca.", {"banderitas": True})):
            pide = lambda p: {e["regla"] for e in calidad2d.revisar_escena("prueba", {**p, "_deporte": "natacion"}, voz, 3.0, 1, "es")}
            self.assertIn("VOZ_SIN_DIBUJO", pide(plan))
            self.assertNotIn("VOZ_SIN_DIBUJO", pide({**plan, **campo}))
        for p in ({**plan, "estilo": "espalda", "banderitas": True}, {**plan, "vista": "fondo", "estilo": "espalda", "banderitas": True}):
            self.assertNotEqual(ilustrado.dibujar_escena(p, 1.0, 3.0, 1, 1).tobytes(), ilustrado.dibujar_escena({**p, "estilo": ""}, 1.0, 3.0, 1, 1).tobytes())

    def test_una_cifra_lleva_su_palabra(self):
        plan = {"lugar": "estadio", "accion": "senalar"}
        self.assertIn("CIFRA_SIN_PALABRA", reglas({**plan, "cifra": {"valor": "6,373"}}))
        self.assertNotIn("CIFRA_SIN_PALABRA", reglas({**plan, "cifra": {"valor": "6,373", "etiqueta": "GOLES"}}))

    def test_quien_presenta_el_balon_no_queda_debajo_de_la_cifra(self):
        """28 dic, cierre del 111 («1986 MUNDIAL»): quien presenta va al centro y la palabra de la cifra le caía en la cara."""
        plan = {"lugar": "estadio", "accion": "presentar", "objeto": "balon_azteca", "cifra": {"valor": "1986", "etiqueta": "MUNDIAL"}}
        for idioma in ("es", "en"):
            errores = calidad2d.revisar_escena("prueba", plan, "Desde 1986 se juegan a la misma hora.", 5.6, 4, idioma)
            self.assertEqual([e["regla"] for e in errores], [], idioma)

    def test_la_cortinilla_de_un_dato_general_no_trae_balon(self):
        """27 dic, «10 porqués»: ping-pong y esquí entraban con un balón de fútbol girando."""
        import inspect
        from sports import largo
        self.assertIn('else "medalla"', inspect.getsource(largo._stinger))

    def test_todo_objeto_se_dibuja_desde_el_primer_cuadro(self):
        """27 dic: el cinturón (044) y la canasta (068) tiraban el video al entrar con tamaño cero; se saltaban cada noche."""
        for obj in sorted(calidad2d.OBJETOS):
            for lugar in ("objeto", "taller"):
                ilustrado.dibujar_escena({"lugar": lugar, "objeto": obj}, 0.0, 3.0, 1, 1)
        with mock.patch.object(ilustrado, "dibujar_escena", side_effect=lambda p, t, *a, **k: 1 / t):
            self.assertIn("ESCENA_FALLA", reglas({"lugar": "objeto", "objeto": "canasta"}))


    def test_cada_quien_con_la_ropa_de_su_deporte(self):
        """28 dic: el de las agujetas y el de la alberca salían con short y medias de fútbol."""
        def viste(deporte, jugando=False, nina=False):
            p = ilustrado.Persona(3, nina=nina)
            antes = p.rasgos()
            ilustrado.ropa_del_deporte(p, deporte, jugando)
            self.assertEqual(antes, p.rasgos(), deporte)      # la cara no cambia: es el mismo protagonista
            return p
        self.assertTrue(viste("americano").pantalon_largo)
        self.assertIsNone(viste("americano").casco)
        self.assertIsNotNone(viste("americano", jugando=True).casco)
        self.assertTrue(viste("natacion").descalzo and viste("natacion", nina=True).uniforme["tipo"] == "tirantes")
        self.assertTrue(viste("basquet").sin_mangas and viste("golf").pantalon_largo)
        self.assertFalse(viste("futbol").pantalon_largo or viste("futbol").uniforme)

    def test_la_voz_y_la_canasta(self):
        """28 dic: «sin red…» con el aro con red; en la cola, las canastas de duraznos y lo negro bajo los ojos."""
        sin_red = {"lugar": "objeto", "objeto": "canasta", "_deporte": "basquet"}
        self.assertIn("VOZ_SIN_DIBUJO", reglas(sin_red, "Sin red, el balón confunde a cualquiera."))
        self.assertNotIn("VOZ_SIN_DIBUJO", reglas({**sin_red, "objeto": "canasta_sin_red"}, "Sin red, el balón confunde."))
        self.assertIn("VOZ_SIN_DIBUJO", reglas(sin_red, "Colgó dos canastas de duraznos."))
        ojos = {"lugar": "estadio", "accion": "senalar", "_deporte": "americano"}
        self.assertIn("VOZ_SIN_DIBUJO", reglas(ojos, "Lo negro bajo los ojos algo ayuda."))
        self.assertNotIn("VOZ_SIN_DIBUJO", reglas({**ojos, "pintura_ojos": True}, "Lo negro bajo los ojos algo ayuda."))

    def test_la_palabra_no_cae_en_el_pelo_ni_la_torre_en_la_marca(self):
        """28 dic: «SEGUNDOS» sobre los rizos de Mikan y el poste de luz detrás de la marca de agua."""
        for prota in range(1, 9):
            for plan in ({"lugar": "gimnasio", "_deporte": "basquet"}, {"lugar": "estadio", "accion": "senalar", "noche": True}):
                malas = {e["regla"] for e in calidad2d.revisar_escena(
                    "x", {**plan, "cifra": {"valor": "24", "etiqueta": "SEGUNDOS"}}, "Tiró en segundos.", 3.0, 1, "es", 11, prota)}
                self.assertFalse(malas & {"TEXTO_TAPA_PELO", "MARCA_SOBRE_TORRE"}, (prota, plan))

    def test_lo_que_la_voz_explica_se_ve(self):
        """29 dic: la media luna, el foso con agua, el pelotón y la maroma se nombraban y no salían nunca."""
        casos = [("futbol", {"lugar": "estadio", "accion": "senalar", "porteria": True}, {"area": "media_luna"}, "La media luna solo sirve en el penal."),
                 ("futbol", {"lugar": "estadio", "accion": "festejar"}, {"accion": "maroma"}, "Los festejaba con una maroma."),
                 ("atletismo", {"lugar": "pista", "accion": "correr"}, {"foso": True}, "Hoy son vallas y un foso con agua."),
                 ("ciclismo", {"lugar": "carretera"}, {"peloton": True}, "Todos ruedan muy pegados."),
                 ("ciclismo", {"lugar": "carretera", "moto": True}, {"velodromo": True}, "La carrera se llama keirin.")]
        for deporte, plan, pide, voz in casos:
            plan = {**plan, "_deporte": deporte}
            self.assertIn("VOZ_SIN_DIBUJO", reglas(plan, voz), voz)
            self.assertNotIn("VOZ_SIN_DIBUJO", reglas({**plan, **pide}, voz), voz)
            a, b = (ilustrado.dibujar_escena(p, 1.0, 4.0, 0, 11) for p in (plan, {**plan, **pide}))
            self.assertNotEqual(a.tobytes(), b.tobytes(), voz)

    def test_una_jugada_con_nombre_se_ve(self):
        """30 dic: el Short de la rabona enseñaba una patada cualquiera; en la cola, la chilena, la Panenka y la Cuauhtemiña."""
        for accion, voz in (("rabona", "Por eso se llama rabona."), ("chilena", "La gente la llamó «la chilena»."),
                            ("panenka", "Desde entonces se llama Panenka."), ("cuauhtemina", "¿Cómo nació la Cuauhtemiña?")):
            def guion(a):
                return {"slug": "x", "deporte": "futbol", "scenes": [{"narration_es": voz, "visual": {"tipo": "icono"},
                                                                        "dibujo": {"lugar": "estadio", "accion": a}}]}
            def malas(a):
                return {e["regla"] for e in calidad2d._de_todo_el_guion(guion(a), "x", {})}
            self.assertIn("JUGADA_SIN_DIBUJO", malas("patear"), voz)
            self.assertNotIn("JUGADA_SIN_DIBUJO", malas(accion), voz)
            a, b = (ilustrado.dibujar_escena(ilustrado.planes(guion(x))[0], 1.0, 4.0, 0, 11) for x in ("patear", accion))
            self.assertNotEqual(a.tobytes(), b.tobytes(), voz)

    def test_el_tema_del_short_se_ve(self):
        """1 ene: las uñas pintadas, la manta plateada, la clavada y el líbero daban título al Short y no salían nunca."""
        pide = {
            "bolsita blanca": {"lugar": "objeto", "objeto": "bolsa_brea"}, "usan dos gorros": {"lugar": "objeto", "objeto": "gorros_natacion"},
            "Un dedo: la línea": {"lugar": "playa", "objeto": "sena_uno"}, "Dos dedos: la diagonal": {"lugar": "playa", "objeto": "sena_dos"},
            "se pintan las uñas": {"lugar": "objeto", "objeto": "mano_unas"}, "balón rojo, blanco y azul": {"lugar": "objeto", "objeto": "balon_tricolor"},
            "vienen en una lata": {"lugar": "objeto", "objeto": "lata_pelotas"}, "la máscara del cátcher": {"lugar": "taller", "objeto": "mascara_catcher"},
            "los bates son de madera": {"lugar": "objeto", "objeto": "bate"}, "escondía sus guantes": {"lugar": "objeto", "objeto": "guantes_portero"},
            "unos tacos de fútbol": {"lugar": "objeto", "objeto": "zapato_tacos"}, "te sacan amarilla": {"lugar": "objeto", "objeto": "tarjeta_amarilla"},
            "el palo de hockey": {"lugar": "objeto", "objeto": "palo_hockey"}, "la línea azul": {"lugar": "pista", "accion": "correr", "linea": "azul"},
            "una manta plateada": {"lugar": "pista", "accion": "senalar", "manta": True}, "estuvo prohibido clavar": {"lugar": "gimnasio", "accion": "clavar"},
            "el líbero viste distinto": {"lugar": "gimnasio", "accion": "festejar", "grupo": 3, "libero": True},
            "El árbitro deja un brazo en alto": {"lugar": "estadio", "accion": "senalar", "arbitro": True},
            "lleva cuatro estrellas": {"lugar": "objeto", "objeto": "playera_URU"}, "antes eran verdes": {"lugar": "tenis", "accion": "senalar", "superficie": "dura_verde"}}
        self.assertEqual(len(pide), len(calidad2d.TEMAS))
        for (voz, bien), (_, deporte, _, _) in zip(pide.items(), calidad2d.TEMAS):
            def malas(dibujo):
                g = {"slug": "x", "deporte": deporte, "scenes": [{"narration_es": voz, "visual": {"tipo": "icono"}, "dibujo": dibujo}]}
                return {e["regla"] for e in calidad2d._de_todo_el_guion(g, "x", {})}
            self.assertIn("TEMA_SIN_DIBUJO", malas({"lugar": "bandera", "pais": "MEX"}), voz)
            self.assertNotIn("TEMA_SIN_DIBUJO", malas(bien), voz)
            self.assertEqual(reglas({**bien, "_deporte": deporte}, "Así es."), set(), voz)

    def test_el_libero_va_de_otro_color(self):
        plan = {"lugar": "gimnasio", "accion": "festejar", "grupo": 3, "_deporte": "voleibol"}
        a, b = (ilustrado.dibujar_escena(p, 1.0, 4.0, 0, 11) for p in (plan, {**plan, "libero": True}))
        self.assertNotEqual(a.tobytes(), b.tobytes())

    def test_los_del_equipo_visten_igual(self):
        """30 dic: «vestía igual que su equipo» y uno de los tres salía de naranja."""
        vistos = []
        original = ilustrado.Persona.dibujar
        with mock.patch.object(ilustrado.Persona, "dibujar", lambda p, *a, **k: (vistos.append(p.camiseta), original(p, *a, **k))[1]):
            for lugar in ilustrado.DE_EQUIPO:
                vistos.clear()
                ilustrado.dibujar_escena({"lugar": lugar, "accion": "festejar", "grupo": 3, "camiseta": "rojo"}, 1.0, 4.0, 1, 11)
                self.assertGreater(len(vistos), 1, lugar)
                self.assertEqual({ilustrado.CAMISETAS["rojo"]}, set(vistos), lugar)

    def test_el_protagonista_nada_en_el_centro(self):
        """30 dic: «los más rápidos van en el centro» y el protagonista iba en el carril de la orilla."""
        with mock.patch.object(ilustrado, "nadador") as n:
            ilustrado.dibujar_escena({"lugar": "alberca", "_deporte": "natacion"}, 1.0, 4.0, 0, 11)
        y = {bool(getattr(c.args[1], "protagonista", False)): [] for c in n.call_args_list}
        for c in n.call_args_list:
            y[bool(getattr(c.args[1], "protagonista", False))].append(c.args[3])
        self.assertTrue(min(y[False]) < y[True][0] < max(y[False]))

    def test_las_rayas_del_area(self):
        """29 dic: el Short de la media luna nunca enseñó el área. Antes de 1902 no había punto penal."""
        base = {"lugar": "estadio", "accion": "senalar", "porteria": True, "noche": False}
        W, H = ilustrado.W, ilustrado.H
        def ve(**k):
            return ilustrado.dibujar_escena({**base, **k}, 1.0, 4.0, 0, 11).convert("RGB")
        def zona(img):
            return img.crop((int(W * .46), int(H * .77), int(W * .54), int(H * .82)))
        self.assertNotEqual(zona(ve()).tobytes(), zona(ve(area="sin_punto")).tobytes())
        abajo = (int(W * .5), int(H * .86), int(W * .8), int(H * .95))
        amarillos = [c for c in ve(area="media_luna").crop(abajo).getdata() if c[0] > 220 and c[1] > 180 and c[2] < 90]
        self.assertGreater(len(amarillos), 500)

    def test_las_manos_no_tapan_al_vecino_al_festejar(self):
        """29 dic: el que festejaba junto a Hugo Sánchez le ponía la mano sobre el pelo."""
        for n in (2, 3):
            for ancho in (1.0, 1.1, 1.2):
                p = ilustrado.Persona(3)
                p.ancho = ancho
                s, paso = ilustrado._tam_festejo(p, n), ilustrado._lugar_festejo(1, n) - ilustrado._lugar_festejo(0, n)
                self.assertLessEqual(2 * (0.72 * ancho + 1.17) * s, paso)
                self.assertGreater(s, 65)

    def test_la_misma_ropa_en_el_taller(self):
        """29 dic: pantalón largo en todo el Short y short frente al pizarrón; en hockey, las rodillas al aire."""
        self.assertTrue({"taller", "hielo"} <= set(ilustrado.CON_ROPA))
        p = ilustrado.Persona(3)
        ilustrado.ropa_del_deporte(p, "hockey", False)
        self.assertTrue(p.medias_altas)


if __name__ == "__main__":
    unittest.main()
