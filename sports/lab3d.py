"""El 3D de los Shorts de Enty Sports: lee el `dibujo` de cada escena y lo actúa.

Nació como laboratorio y SM lo pasó a los videos el 2 de enero de 2027 («a partir de mañana se suban los videos en 3D»).
Se activa con ENTY_3D_LAB=1, que solo ponen `sports-diario.yml` (los Shorts que se publican) y las pruebas que no
publican. Los largos siguen en su 3D de siempre, sin este módulo. Un Short que no quede completo en 3D sale en 2D.

  python -m sports.lab3d --cola                    # qué tan listo está el 3D: escenas de la cola que ya muestra igual que el 2D
  python -m sports.lab3d --muestra guiones-sports/040-*.json --escala 40     # una hoja por guion, 4 cuadros por escena (JPEG)
  python -m sports.lab3d --revisar guiones-sports/040-*.json                 # el control 3D (calidad3d) sobre las escenas del laboratorio

La regla del 2D es la misma aquí: cada escena muestra lo que dice la voz (lugar, acción, objeto, cifra, bandera).
`LISTO` dice qué partes del `dibujo` ya hace el 3D; lo demás cae en la jugada genérica de antes y el medidor lo
cuenta como pendiente. El 3D está «100% listo» cuando `--cola` da 100% y `--revisar` da 0 errores.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from pathlib import Path

from . import config, sedes_lab3d

ACTIVO = os.getenv("ENTY_3D_LAB") == "1"

# lugares donde ya hay escenario 3D: la cancha de su deporte (escena3d.escenario) o un set propio del laboratorio
CANCHAS = {"estadio": "futbol", "diamante": "beisbol", "hielo": "hockey", "carretera": "ciclismo", "pista": "atletismo",
           "alberca": "natacion", "gimnasio": "basquet", "golf": "golf", "tenis": "tenis", "playa": "voleibol", "lodo": "futbol", "parque": "golf"}
SETS = {"pregunta", "objeto", "bandera", "taller", "fabrica", "comparacion", "imprenta"}
# deportes que comparten lugar: en el resto, el lugar manda (natación «en el mar» de un Short de deporte general
# sale en la alberca, no en el estadio de fútbol que tocaría al deporte general)
COMPARTEN = {"estadio": {"futbol", "americano", "general"}, "gimnasio": {"basquet", "voleibol"},
             "pista": {"atletismo", "general"},
             "lodo": {"futbol", "basquet", "americano", "voleibol", "general"}}


def deporte_de(plan: dict, deporte: str) -> str:
    """El deporte cuya cancha se arma: el del guion, salvo que el lugar del dibujo sea la cancha de otro."""
    lugar = plan.get("lugar")
    if lugar in CANCHAS and deporte not in COMPARTEN.get(lugar, {CANCHAS[lugar]}):
        return CANCHAS[lugar]
    return deporte


# acciones que el laboratorio actúa; None (o patear/correr/patinar…) es la jugada del deporte de siempre
ACCIONES = {"pensar", "senalar", "presentar", "sostiene", "festejar", "juntos"}
DE_UN_LUGAR = {"croquet": ("golf",), "lanzar": ("diamante", "pista", "estadio"), "trabajar": ("hielo",), "maquina": ("hielo",), "olfatear": ("parque",)}       # acciones que solo tienen sentido en su lugar
JUGADA = {None, "patear", "correr", "patinar"}
CON_NOMBRE = {"cuauhtemina", "panenka", "chilena", "maroma"}       # las jugadas de futbol con nombre propio que ya se ven (sports/jugadas_lab3d.py)
ESTILOS = {"", "crol", "pecho", "espalda", "mariposa"}         # cómo se nada (sports/alberca_lab3d.py); "" es el crol de siempre


def viaja(v: dict, deporte: str) -> bool:
    """¿La escena se filma siguiendo a quien corre, pedalea o nada? En un cuarto, ante una bandera o con un objeto, no: el piso
    que se mueve salía encima del suelo del taller, negro, y la escena se quedaba sin la cámara que encuadra (116, 2 ene)."""
    from . import tiempos
    return tiempos.es_travelling(v, deporte) and (v.get("dibujo") or {}).get("lugar") not in SETS


PATRONES = {"", "rayas", "aros", "mitades", "franja_pecho"}      # los dibujos de playera que sabe pintar sets_lab3d._tela_camiseta


def _playera_lista(obj: str) -> bool:
    """¿La playera suelta de este equipo (`playera_URU`) se pinta en 3D con los colores y el dibujo de su ficha?"""
    q = json.loads((config.ROOT / "data/sports/reparto.json").read_text(encoding="utf-8"))["equipos"]
    return obj.startswith("playera_") and obj[8:] in q and q[obj[8:]].get("tipo", "playera") == "playera" and q[obj[8:]].get("patron", "") in PATRONES


def parecido(plan: dict) -> dict:
    """El plan con lo que el 3D ya sabe hacer en lugar de lo que solo tiene el 2D. Sin esto la escena caía en la jugada
    vieja, con la portería chica y sin el número del marcador (26 dic). `faltantes` lo sigue contando como pendiente."""
    out, obj = dict(plan), str(plan.get("objeto") or "")
    if out.get("accion") == "rabona" or out.get("accion") in CON_NOMBRE and out.get("lugar") not in ("estadio", "lodo"):      # solo la tiene el 2D
        out["accion"] = "patear"
    if obj in PARECIDOS:
        out["objeto"] = PARECIDOS[obj]
    elif obj.startswith("playera_"):               # la playera de un equipo con ficha, en su color
        ficha = json.loads((config.ROOT / "data/sports/reparto.json").read_text(encoding="utf-8"))["equipos"].get(obj[8:], {})
        out["objeto"] = "camiseta_amarilla"
        out["tela_playera"] = {k: ficha[k] for k in ("color", "color2", "cuello", "manga", "patron", "rayas") if ficha.get(k)}
    return out


# lo que las fichas de data/sports/reparto.json ya tienen en 3D (sports/fichas_lab3d.py); lo demás cuenta como pendiente
PEINADOS = {"corto", "raya", "peinado_atras", "rizado", "rizado_largo", "melena", "afro", "rapado", "rasurado", "entradas", "calvo", "cresta"}
GORROS = {"", "gorra", "boina", "sombrero_paja", "mascara_portero"}
VESTIDOS = {"playera", "beisbol", "saco", "sueter", "tirantes", "torso"}
SIN_ELENCO = {"fabrica", "alberca"}             # ahí no va el deportista: los que cosen van de civil y los nadadores son otros


def _sin_acentos(txt: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", txt.upper()) if unicodedata.category(c) != "Mn")


UNIDADES = {"MILIMETROS": "mm", "MILIMETRO": "mm", "CENTIMETROS": "cm", "CENTIMETRO": "cm", "METROS": "m", "METRO": "m",
            "KILOMETROS": "km", "KILOMETRO": "km"}


def elenco(guion: dict) -> list[dict]:
    """El protagonista de cada escena con la misma regla del 2D (ilustrado.planes): la persona, el uniforme, la playera y el
    peinado siguen de principio a fin aunque solo una escena los traiga."""
    from . import ilustrado
    planes = ilustrado.planes(guion)
    balon = next((p["objeto"] for p in planes if p.get("objeto") in BALONES and BALONES[p["objeto"]] == "futbol"), None)
    out = [{k: p[k] for k in ("persona", "equipo", "camiseta", "pelo") if p.get(k)} for p in planes]
    out = [{**d, "balon": balon} if balon else d for d in out]        # en 1958 el balón es de cuero en todas las escenas
    # el estadio de verdad: la regla del 2D lo pasa a las escenas del mismo lugar; la pregunta y la bandera se ven en esa
    # misma cancha (era una azul de noche en el Short de Roland Garros). Si el Short pasa por dos estadios, toman el primero:
    # sin ninguno, la pregunta del Short del Mundial de 1982 salía en un estadio de noche que no era el de la historia y el
    # estadio «cambiaba» dos veces (lista del 28 dic: L1, 108, 152 y 176). La bandera de un Short de futbol es la excepción:
    # habla de un país, no del partido de ese estadio («Argelia terminó un día antes» se jugó en Oviedo y salía en El
    # Molinón: 251), y va al aire libre, sin tribunas (escena_lab3d.bandera_al_aire), a la misma hora del día
    en_sede = [p for p in planes if p.get("sede")]
    for d, p in zip(out, planes):
        if p.get("sede"):
            d["sede"] = p["sede"]
        elif p.get("lugar") in ("pregunta", "bandera") and "sede" not in p and en_sede:
            if not (p["lugar"] == "bandera" and guion.get("deporte", "futbol") == "futbol"):
                for campo in ("sede", "superficie"):
                    if en_sede[0].get(campo):
                        d[campo] = en_sede[0][campo]
            de_noche = en_sede[0].get("noche")        # la hora del estadio: la que dice el guion o, si no, la de su ficha
            if de_noche is None:
                de_noche = (sedes_lab3d.sedes().get(en_sede[0]["sede"]) or {}).get("noche")
            if "noche" not in p and de_noche is False:
                d["noche"] = False
    # la medida que el Short dio con su número («2 MILÍMETROS») se lee en el pizarrón del taller, junto a la cota de lo que
    # mide: lo escrito ahí eran rayitas que no decían nada (lista del 28 dic, 64). La unidad abreviada vale en los dos idiomas
    medida = next((f"{c['valor']} {UNIDADES[u]}" for c in (p.get("cifra") or {} for p in planes)
                   for u in (_sin_acentos(str(c.get("etiqueta", ""))),) if u in UNIDADES and c.get("valor")), None)
    for d, p in zip(out, planes):
        if medida and p.get("lugar") == "taller":
            d["medida"] = medida
    # las escenas seguidas en un mismo lugar van en un mismo bloque: la cámara no brinca al otro lado de la cancha entre una y
    # otra (la raya se inclinaba al revés de una a la siguiente: lista del 28 dic, 224)
    bloque, donde = -1, None
    for d, p in zip(out, planes):
        if (p.get("lugar"), p.get("sede")) != donde:
            bloque, donde = bloque + 1, (p.get("lugar"), p.get("sede"))
        d["bloque"] = bloque
    # «…y Argelia quedó fuera»: el equipo que la voz deja fuera se ve irse. Es el rival del Short que lleva ese nombre
    equipo = next((p["equipo"] for p in planes if isinstance(p.get("equipo"), str) and p["equipo"]), "")
    rivales = {p["rival"] for p in planes if isinstance(p.get("rival"), str) and p["rival"]}
    if "-" in equipo:        # el país de una escena de bandera, con el uniforme de ese mismo torneo (ALG y GER-1982: ALG-1982)
        rivales |= {f"{p['pais']}-{equipo.rsplit('-', 1)[1]}" for p in planes if p.get("lugar") == "bandera" and p.get("pais")}
    for d, sc in zip(out, guion["scenes"]):
        quien = se_va(sc.get("narration_es", ""), rivales)
        if quien:
            d["fuera"] = quien
    cual = dorsal_de_cabeza(guion)
    for d in out if cual else ():
        d["dorsal"], d["de_cabeza"] = cual, True
    return out


def dorsal_de_cabeza(guion: dict) -> str | None:
    """El dorsal que el Short de ciclismo dice que se lleva de cabeza («¿por qué se ponen el trece de cabeza?»). Se ve en la
    espalda del protagonista: el Short hablaba de un dorsal que no salía en ninguna escena (162, crítica del 30 dic)."""
    if guion.get("deporte") != "ciclismo":
        return None
    voz = " ".join(sc.get("narration_es", "") for sc in guion["scenes"]).lower()
    return "13" if "de cabeza" in voz and re.search(r"\b(trece|13)\b", voz) else None


FUERA = r"qued[óo] fuera|quedaron fuera|qued[óo] eliminad|fue eliminad|se qued[óo] sin"


def se_va(voz: str, rivales: set) -> str | None:
    """El equipo rival que la voz deja fuera en esta escena («…y Argelia quedó fuera»), si es uno de los del Short."""
    if not re.search(FUERA, voz.lower()):
        return None
    try:
        equipos = json.loads((config.ROOT / "data/sports/reparto.json").read_text(encoding="utf-8"))["equipos"]
    except (OSError, ValueError, KeyError):
        return None
    for clave in sorted(rivales):
        nombre = str((equipos.get(clave) or {}).get("nombre", "")).split(",")[0].strip().lower()
        if nombre and re.search(rf"\b{re.escape(nombre)}\b", voz.lower()):
            return clave
    return None


SHORT_CORTO = (1962, 1992)          # los años en que el short de futbol se usó corto, a medio muslo o más arriba


def short_de_epoca(equipo: str | None) -> str | None:
    """«corto» si el uniforme es de los años del short corto (la clave del equipo acaba en su año: GER-1982). Todos salían
    con el short a la rodilla, que es el de hoy: los de 1982 eran cortos (lista del 28 dic, L48)."""
    m = re.search(r"-(\d{4})(?:-|$)", str(equipo or ""))
    return "corto" if m and SHORT_CORTO[0] <= int(m.group(1)) <= SHORT_CORTO[1] else None


# Lo que distingue a un uniforme de su época y las fichas del 2D no traen (lista del 28 dic: 112, 117, 122, 123 y 218). Visto
# en cuadros de Alemania-Austria y Alemania-Argelia de 1982 (YouTube, 30 dic): Alemania, franjas negras del cuello a la orilla
# de la manga; Austria, las mismas en blanco y el puño blanco; Argelia, costados blancos con rayitas verdes en la playera y en
# el short. Las franjas van de dos en dos: tres serían las de una marca, y las marcas quedan fuera (regla de SM)
FRANJAS = 2
DETALLES_DE_EPOCA = {
    "GER-1982": {"franjas": "#16161c"},
    "AUT-1982": {"franjas": "#f7f7f5", "puno": "#f7f7f5"},
    "ALG-1982": {"franjas": "#127a45", "costados": "#f7f7f5", "raya_costado": "#127a45", "costado_short": "#f7f7f5"},
}


# la cara y el cuerpo de quien juega sin nombre: ninguno igual a otro de la misma escena (lista del 28 dic, 13 y 14). `ancho`
# es la complexión (complexion_lab3d); `cejas`, su grosor
SIN_NOMBRE = (
    {"ancho": 1.0, "cara": 1.0, "nariz": 1.0, "quijada": 0.62, "cejas": 1.0},
    {"ancho": 0.92, "cara": 0.92, "nariz": 1.35, "quijada": 0.54, "cejas": 0.8},
    {"ancho": 1.10, "cara": 1.06, "nariz": 0.88, "quijada": 0.74, "cejas": 1.35},
    {"ancho": 0.97, "cara": 0.97, "nariz": 1.2, "quijada": 0.70, "cejas": 1.15},
    {"ancho": 1.13, "cara": 1.03, "nariz": 1.4, "quijada": 0.66, "cejas": 1.0},
    {"ancho": 0.94, "cara": 1.04, "nariz": 0.92, "quijada": 0.56, "cejas": 0.9},
    {"ancho": 1.05, "cara": 0.94, "nariz": 1.1, "quijada": 0.76, "cejas": 1.25},
)


# la cara a la que pasa un momento quien lleva mucho con la misma, y de la que regresa
VECINA = {"amable": "explica", "sonrisa": "amable", "explica": "amable", "feliz": "sonrisa", "risa": "feliz"}
MISMA_CARA = 2.8                        # segundos: lo más que alguien se queda con la misma


def rasgos(f: dict) -> dict:
    """Las proporciones de la ficha del 2D (cara, quijada, nariz), medidas en la cara del actor."""
    def entre(v, lo, hi):
        return max(lo, min(hi, v))
    ancho = entre(1 + (f.get("cara", 1.0) - 1) * 1.2, 0.86, 1.12)
    return {"ancho": ancho, "largo": 2 - ancho if ancho < 1 else 1.0,
            "mandibula": entre(1 + (f.get("quijada", 0.62) - 0.62) * 1.5, 0.82, 1.25),
            "nariz": entre(1 + (f.get("nariz", 1.0) - 1) * 0.9, 0.75, 1.45)}


def caras_vivas(cambios: list, frames: int, fps: int) -> list:
    """`cambios` = [(cuadro, cara)]: a quien se queda más de `MISMA_CARA` con la misma, a la mitad le cambia un momento a una
    vecina y regresa (lista de SM del 28 dic, 154: igual en las cuatro capturas). Quien se concentra, piensa o pierde, no."""
    out = []
    for (a, cara), b in zip(cambios, [c[0] for c in cambios[1:]] + [frames + 1]):
        out.append((a, cara))
        if b - a > MISMA_CARA * fps and cara in VECINA:
            va = a + round(0.42 * (b - a))
            out += [(va, VECINA[cara]), (min(va + round(1.2 * fps), b - round(0.7 * fps)), cara)]
    return out


def exagera(alto: float) -> float:
    """Cuánto se exagera la cara de quien sale chico: `alto` es lo que mide su cabeza en partes del alto del cuadro. De lejos
    las cejas y la boca de siempre no se distinguen (lista de SM del 28 dic, 37)."""
    return 1.0 + 0.7 * min(1.0, max(0.0, (0.10 - alto) / 0.06))


def fichas(plan: dict) -> dict:
    """Quién es cada personaje de la escena, ya resuelto para Blender: `prota` y `acompana` (personas con nombre), `suyo` y
    `rival` (gente de un equipo, sin nombre). Las mismas reglas de reales.elenco."""
    datos = json.loads((config.ROOT / "data/sports/reparto.json").read_text(encoding="utf-8"))
    P, Q = datos["personas"], datos["equipos"]
    if plan.get("lugar") in SIN_ELENCO:
        return {}

    def de_epoca(equipo: str | None) -> dict | None:
        u = Q.get(equipo or "")
        return {**u, **DETALLES_DE_EPOCA.get(equipo, {}), "short": u.get("short") or short_de_epoca(equipo)} if u and short_de_epoca(equipo) else u

    def persona(clave: str, equipo: str | None, gorro: str | None = None) -> dict:
        f = dict(P[clave])
        u = de_epoca(equipo or f.get("equipo") or "")
        return _con_gorro({**f, "clave": clave, "uniforme": u}, gorro)

    def _con_gorro(f: dict, gorro: str | None = None) -> dict:
        u = f["uniforme"] or {}
        cual = gorro or f.get("gorro") or u.get("gorro") or ""
        f["gorro"] = "" if cual == "ninguno" else cual
        f["color_gorro"] = f.get("color_gorro") or u.get("color_gorro") or u.get("color", "#1c2a55")
        return f

    def jugador(equipo: str, i: int, lado: str = "suyo") -> dict:
        u, otro_lado = de_epoca(equipo), 3 if lado == "rival" else 0       # el rival no repite ni peinado ni cara
        pieles, pelos = u.get("pieles") or ["#dcaa82", "#8a5a3a", "#efc3a0"], u.get("pelos") or ["#1c1511", "#3c281b"]
        return _con_gorro({"clave": f"{equipo}-{i}", "uniforme": u, "piel": pieles[i % len(pieles)], "color_pelo": pelos[i % len(pelos)],
                           "pelo": ("corto", "raya", "rizado", "peinado_atras")[(i + otro_lado) % 4],
                           **SIN_NOMBRE[(i + otro_lado) % len(SIN_NOMBRE)]})
    quien, otro, eq, rival = (plan.get(k) if isinstance(plan.get(k), str) else None for k in ("persona", "acompana", "equipo", "rival"))
    out = {}
    if quien in P:
        out["prota"] = persona(quien, eq, plan.get("gorro"))
        eq = eq or P[quien].get("equipo")
    elif eq in Q:
        out["prota"] = _con_gorro({**jugador(eq, 0)}, plan.get("gorro"))
    if out and plan.get("numero"):
        out["prota"]["numero"] = str(plan["numero"])
    if eq in Q:
        out["suyo"] = [jugador(eq, i) for i in (1, 2, 3)]
    if rival in Q:
        out["rival"] = [jugador(rival, i, "rival") for i in (1, 2, 3)]
    elif plan.get("fuera") in Q:           # el equipo que la voz deja fuera, aunque esta escena no traiga `rival`
        out["rival"] = [jugador(plan["fuera"], i, "rival") for i in (1, 2, 3)]
    if otro in P:
        out["acompana"] = persona(otro, rival)
    return out


def de_portero(plan: dict) -> bool:
    """La jugada de hockey contada desde la portería: el protagonista es el portero y el rival le tira (sports/hockey_lab3d.py)."""
    return plan.get("lugar") == "hielo" and plan.get("accion") in JUGADA and isinstance(plan.get("rival"), str) and bool(plan.get("persona") or plan.get("equipo"))


def _falta_elenco(plan: dict, deporte: str) -> list[str]:
    """Lo que las personas y uniformes de la escena piden y el 3D todavía no sabe vestir."""
    out = []
    f = fichas(plan)
    papel = {"persona": "prota", "acompana": "acompana", "equipo": "prota", "rival": "rival"}
    for campo, cual in papel.items():
        if campo == "persona" and plan.get(campo) is True and plan.get("lugar") == "parque":
            continue                         # `persona: true`: alguien cualquiera junto al perro
        if plan.get(campo) and cual not in f:
            out.append(f"campo {campo}")
    if plan.get("rival") and plan.get("accion") not in ("juntos", "festejar", "cuauhtemina") and not de_portero(plan):       # solo ahí se ve a los de enfrente
        out.append("campo rival")
    if plan.get("gorro") and plan["gorro"] not in GORROS | {"ninguno"}:
        out.append(f"gorro {plan['gorro']}")
    vistos = [f["prota"]] if "prota" in f and (plan.get("persona") or plan.get("equipo")) else []
    vistos += [f["acompana"]] if "acompana" in f else f.get("rival", [])[:1] if plan.get("accion") == "juntos" else []
    for x in vistos:
        u = x["uniforme"] or {}
        if x["gorro"] not in GORROS:
            out.append(f"gorro {x['gorro']}")
        if x.get("pelo", "corto") not in PEINADOS:
            out.append(f"peinado {x['pelo']}")
        if u.get("tipo", "playera") not in VESTIDOS:
            out.append(f"uniforme {u['tipo']}")
    return sorted(set(out))


# objetos que ya tienen modelo 3D (los balones y pelotas son los de cada deporte, con su textura)
BALONES = {"balon": "futbol", "balon_cafe": "futbol", "balon_azteca": "futbol", "balon_tango": "futbol", "balon_basquet": "basquet", "balon_tricolor": "basquet", "balon_voleibol": "voleibol",
           "balon_americano": "americano", "pelota_beisbol": "beisbol", "pelota_tenis": "tenis",
           "pelota_tenis_blanca": "tenis", "pelota_tenis_negra": "tenis", "pelota_golf": "golf", "disco": "hockey"}
OBJETOS = set(BALONES) | {"trofeo", "medalla", "cronometro", "antorcha", "silbato", "guantes_boxeo", "goggles", "home", "canasta",
                          "camiseta_amarilla", "camiseta_lunares",
                          "perro_salchicha", "garrocha", "cinturon", "guante_beisbol", "guante_ambidiestro", "canasta_duraznos", "raqueta", "jabalina",     # tenis_lab3d y modelos_lab3d
                          "copa_mundial", "jules_rimet", "jarra_clarete", "copa_hockey", "bota_oro", "periodico",      # trofeos_lab3d
                          "bolsa_brea", "gorros_natacion", "sena_uno", "sena_dos", "mano_unas"}      # utiles_lab3d
# objetos del 2D sin modelo 3D que mientras tanto salen con el más parecido (siguen contando como faltantes): sin esto
# la escena caía en la jugada vieja, con las manos dentro de la pelota (BALON_ATRAVIESA en el tee, 21 dic)
PARECIDOS = {"tee": "pelota_golf", "monton_arena": "pelota_golf", "trofeo_americano": "trofeo",
             "balon_1930": "balon_cafe", "medalla_1968": "medalla",
             "banderitas": "goggles", "canasta_sin_red": "canasta",
             # los de sports/utiles.py (1 ene)
             "mascara_catcher": "guante_beisbol", "bate": "pelota_beisbol",
             "bates_madera_aluminio": "pelota_beisbol", "lata_pelotas": "pelota_tenis", "guantes_portero": "balon", "zapato_tacos": "balon_cafe", "tarjeta_amarilla": "silbato",
             "palo_hockey": "disco"}
# playeras del campo `camiseta`, en color lineal (los mismos nombres que ilustrado.CAMISETAS)
PLAYERAS = {"verde": (0.06, 0.6, 0.2), "rojo": (0.75, 0.05, 0.05), "azul": (0.05, 0.25, 0.8), "amarillo": (1.0, 0.62, 0.05),
            "blanco": (0.95, 0.95, 0.95), "morado": (0.3, 0.1, 0.62), "naranja": (1.0, 0.3, 0.03)}
SUPERFICIES = {"dura_verde": ((41, 128, 97), (30, 98, 74)), "pasto": ((58, 134, 58), (40, 104, 46)), "arcilla": ((196, 98, 56), (160, 74, 42))}   # cancha, alrededor
AREAS = {"media_luna", "sin_punto"}    # lo que `area` pide de las rayas de la portería (sports/futbol_lab3d.py)
VELODROMOS = (True, "aire_libre")      # la pista de madera, bajo techo o con cielo (sports/velodromo_lab3d.py)
PELOS = {"corto", "coleta"}            # peinados del protagonista que ya se ven en 3D (sports/ropa_lab3d.py)
# campos del dibujo que el laboratorio ya respeta
CAMPOS = {"lugar", "accion", "objeto", "cifra", "grupo", "pais", "noche", "camiseta", "superficie", "numero", "arco", "pelo", "niebla", "items", "unidad", "porteria", "moto", "titulo", "marcador",
          "persona", "acompana", "equipo", "rival", "gorro", "sede", "vista", "titulo_periodico", "estilo", "area", "peloton", "velodromo", "solo"}


# ---------------------------------------------------------------- el tiro de fútbol, en segundos

def momentos(plan: dict, dur: float) -> dict:
    """Cuándo empieza cada toma del tiro (sports/futbol_lab3d.py) y cuándo pega el balón: lo leen Blender y los efectos de
    sonido, así la patada y la red suenan en su cuadro. La primera escena del video abre con el balón en las manos."""
    gol = bool(plan.get("porteria") or plan.get("desde") == "esquina") and not (plan.get("cifra") or {}).get("valor")
    m, antes = {}, 0.0
    if gol and plan.get("idx", 0) == 0 and dur >= 4.9:
        antes = m["saque"] = 1.3
    elif gol and dur >= 3.2:
        antes = max(0.0, min(1.6, 0.6 * dur - 2.45))       # el gol cae cuando la voz va contándolo
        antes = antes if antes >= 0.5 else 0.0
    m["contacto"] = antes + 1.0
    if gol and dur >= m["contacto"] + 0.45 + 1.0 + 0.6:
        m["gol"] = m["contacto"] + 0.45
        m["linea"] = m["gol"] + 1.0
        m["red"] = m["linea"] + 0.23
        if dur >= m["red"] + 0.85 + 1.0:
            m["festejo"] = m["red"] + 0.85
    return {k: round(v, 3) for k, v in m.items()}


SENA_SUBE, SENA_ARRIBA, SENA_BAJA = 0.45, 0.25, 0.5      # segundos: quien va a cobrar levanta el brazo, lo deja arriba y lo baja
ARRANQUE = 0.33                                          # y en este último tramo de la espera pasa a la primera pose de la carrera


def _poco_a_poco(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def sena(t: float, espera: float) -> float:
    """Cuánto lleva levantado el brazo (0 a 1) quien espera para cobrar, a los `t` segundos de una espera de `espera`: lo
    sube en `SENA_SUBE`, lo deja arriba y lo baja en `SENA_BAJA`, para terminar antes de arrancar (`ARRANQUE`). Si la
    espera no da para eso, no hace la seña (0): subía y bajaba en fracciones de la espera, y con una de 20 cuadros el
    brazo recorría 162 grados en 4 cuadros (082, 29 dic)."""
    baja = espera - ARRANQUE - SENA_BAJA
    if baja < SENA_SUBE + SENA_ARRIBA - 1e-9:
        return 0.0
    return _poco_a_poco(t / SENA_SUBE) * (1 - _poco_a_poco((t - baja) / SENA_BAJA))


def arranque(t: float, espera: float) -> float:
    """Cuánto ha pasado (0 a 1) quien espera de estar de pie a la primera pose de su carrera, a los `t` segundos de una
    espera de `espera`: lo hace en el último tramo (`ARRANQUE`), o en toda la espera si dura menos. La carrera de
    producción empieza ya en plena zancada y la espera terminaba de pie: de un cuadro al siguiente las piernas se abrían
    18 grados y los brazos cambiaban 12 y 13 (082, 29 dic)."""
    tramo = min(ARRANQUE, espera)
    return _poco_a_poco((t - (espera - tramo)) / tramo) if tramo > 1e-9 else 1.0


def sin_claves_dobles(claves: list, junto: float = 1e-9) -> list:
    """Las claves [(segundo, pose)] de un movimiento, sin dos en el mismo instante: de las que coinciden queda la
    última. `personaje3d._entre` pasa suave de una clave a la siguiente, pero con dos en el mismo segundo salta de una
    a otra de un cuadro al siguiente. El festejo de producción deja así la altura de la cadera al terminar de caer de su
    brinco (la última clave de la caída y la primera del vaivén que sigue): quien festejaba bajaba 4.3 cm reales de
    golpe, con las rodillas de 20 a 43 grados (113, 29 dic). Las dos se suman en distinto orden, así que pueden diferir
    en el último decimal: cuentan como el mismo instante las que distan menos de `junto` segundos."""
    limpias: list = []
    for clave in claves:
        if limpias and abs(clave[0] - limpias[-1][0]) <= junto:
            limpias[-1] = clave
        else:
            limpias.append(clave)
    return limpias


EMPALME = 0.4                         # segundos en que la jugada que entra suelta la pose en que quedó la anterior


def empalme(k: int, cuadros: int) -> float:
    """Cuánto queda de la pose anterior (1 a 0) en el cuadro `k` del empalme entre dos jugadas: el 0 es el último cuadro
    de la que acaba y del 1 al `cuadros` van los primeros de la que entra. Baja poco a poco, despacio al salir y al
    llegar. Las jugadas de producción se pegan una tras otra sin paso entre ellas y cada una arranca en su propia pose:
    al acabar el tiro de básquetbol los brazos bajaban 154 grados de un cuadro al siguiente (120), y al acabar la patada
    las piernas se juntaban en un cuadro (088; medidos el 29 dic)."""
    return 1.0 - _poco_a_poco(k / (cuadros + 1))


def empalmar(quedo: tuple, primera: tuple, entra: tuple, queda: float) -> tuple:
    """Los giros (radianes) de una articulación en un cuadro del empalme: los que pide la jugada que entra (`entra`) más
    lo que `queda` (`empalme`) de la diferencia entre la pose en que quedó la anterior (`quedo`) y la `primera` de la que
    entra, por el camino corto. Si ya estaba en esa primera pose, no cambia nada."""
    return tuple(e + ((a - b + math.pi) % (2 * math.pi) - math.pi) * queda for a, b, e in zip(quedo, primera, entra))


def desde_quieto(t: float, tramo: float) -> float:
    """La hora con que se lee la curva de un movimiento que arranca desde quieto, a los `t` segundos de empezar: en su
    primer `tramo` sale sin velocidad y entrega el tramo siguiente a la velocidad de siempre, sin atrasar nada de lo que
    viene después. `personaje3d._curva` sale de su primera clave con la velocidad de todo el tramo: quien esperaba con
    los brazos quietos los ponía a girar 4.7 grados por cuadro desde el primer cuadro del tiro (120, 29 dic)."""
    if tramo <= 1e-9 or t >= tramo:
        return max(0.0, t)
    u = max(0.0, t) / tramo
    return tramo * u * u * (2 - u)


ESPERA_CORTA = 0.5                    # segundos: hasta aquí, la espera con que abre quien va a disparar se hace ya en su postura de tiro


def espera_antes(de_jugada: dict, f0: int, fps: int) -> list:
    """Los cuadros de la espera con que abre el muñeco antes de la jugada que arranca en `f0`, del último al primero:
    los que posó `parado` seguidos hasta `f0`, si son lo primero que hace y no duran más de `ESPERA_CORTA`. Si no,
    ninguno. `de_jugada` dice qué jugada posó cada cuadro. Quien dispara en hockey esperaba 12 cuadros de pie y en el 13
    aparecía agachado 40 grados en la postura del disparo, con las manos 46 cm más allá (114, 29 dic)."""
    espera: list = []
    while de_jugada.get(f0 - 1 - len(espera)) == "parado":
        espera.append(f0 - 1 - len(espera))
    corta = espera and len(espera) <= round(ESPERA_CORTA * fps) and min(de_jugada) == espera[-1]
    return espera if corta else []


# ---------------------------------------------------------------- las jugadas con nombre: su velocidad y su repetición

LENTA = {"cuauhtemina": 0.32, "panenka": 0.5, "chilena": 0.30, "maroma": 0.34}      # a qué velocidad va la cámara lenta de cada una


def reloj_jugada(accion: str, frames: int, fps: int) -> tuple[dict, int]:
    """({cuadro: segundo de la jugada}, primer cuadro de la repetición). La Cuauhtemiña y la Panenka se ven enteras a su
    velocidad y luego se repiten despacio; la chilena es una sola toma que se frena justo en el golpe (el segundo 0 es el
    golpe). Lo leen Blender (sports/jugadas_lab3d.py) y los efectos de sonido."""
    lenta = LENTA[accion]
    if accion == "chilena":
        # frena un poco antes de despegar; si la escena es corta, la cámara lenta dura menos y siempre alcanza a sentarse
        espera, cola = 0.75, 1.9
        despacio = min(0.58 / lenta, max(0.58, frames / fps - espera - cola))
        tramos = [(0.0, -0.36 - espera), (espera, -0.36), (espera + despacio, 0.22), (espera + despacio + 60.0, 60.22)]
        out = {}
        for f in range(1, frames + 1):
            t = (f - 1) / fps
            a, b = next((a, b) for a, b in zip(tramos, tramos[1:]) if t <= b[0])
            out[f] = a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0])
        return out, frames + 1
    entera = {"cuauhtemina": 2.05, "panenka": 2.75, "maroma": 2.75}[accion]
    vuelve = {"cuauhtemina": 0.62, "panenka": 1.30, "maroma": 0.55}[accion]              # desde dónde se repite
    corte = frames + 1 if frames / fps < entera + 1.2 else int(round(entera * fps)) + 1
    return {f: (f - 1) / fps if f < corte else vuelve + (f - corte) / fps * lenta for f in range(1, frames + 1)}, corte


def _suenan(accion: str, dur: float) -> list:
    """Los efectos de las jugadas con nombre: el golpe la primera vez que se ve, la red y el público."""
    fps = 30
    reloj, corte = reloj_jugada(accion, max(2, int(round(dur * fps))), fps)

    def cuando(t):
        return next((round((f - 1) / fps, 3) for f in sorted(reloj) if f < corte and reloj[f] >= t), None)
    pasa = {"cuauhtemina": [("toc", 0.95, 0.25), ("publico", 1.55, 0.25)], "panenka": [("patada", 1.0, 0.25), ("red", 2.4, 0.25), ("publico", 2.4, 0.25)],
            "chilena": [("patada", 0.0, 0.35), ("publico", 0.15, 0.28)],
            "maroma": [("publico", 0.05, 0.25), ("toc", 1.48, 0.3)]}[accion]
    return [(q, cuando(t), v) for q, t, v in pasa if cuando(t) is not None]


SOL = (38.0, -32.0)                   # el giro del sol de las escenas de día (grados): de él salen las sombras
# quiénes más están en la cancha en la escena del marcador: si es del equipo del protagonista, de dónde sale, a dónde llega y en
# cuántos segundos. Llegan a paso vivo desde fuera del cuadro y quedan enteros en él, a los lados. Sin trotar: al frenar,
# el muñeco cambiaba de correr a caminar en un cuadro
EN_LA_CANCHA = ((True, (-5.2, 4.0), (-2.35, 3.2), 1.6), (False, (5.5, 3.3), (2.5, 2.6), 1.7))


# Cuando lo que se ve cabe a lo ancho y sobra cuadro a lo alto, dónde va esa holgura (0 = toda abajo, 1 = toda arriba). Iba casi
# dos tercios arriba y quedaba un cielo vacío de más de un quinto del cuadro, distinto en cada escena; abajo la tapan el título y
# los botones de Shorts (lista del 28 dic: 46, 190 y L8)
ASIENTO_ENTERO = 0.25
MAX_ARRIBA_VACIO = 0.30              # hasta dónde puede bajar lo primero que se ve (cabeza, número u objeto), del alto del cuadro


MAX_CON_SUBTITULOS = 0.345           # y en el cuadro ya corrido, donde los subtítulos llenan esa franja: poco más abajo de ellos


def arriba_vacio(altos: list, tope: float = MAX_ARRIBA_VACIO) -> float:
    """`altos`, en cada cuadro medido, dónde empieza lo primero que la escena enseña (0 = la orilla de arriba). Regresa el peor
    si en más de media toma queda más abajo de `tope`; 0 si pasa."""
    mal = [a for a in altos if a > tope]
    return max(mal) if 2 * len(mal) > len(altos) else 0.0


# Los subtítulos que siguen la voz van arriba (regla de SM, 18 dic), también en 3D. El 2 de enero los primeros cuatro Shorts en
# 3D salieron sin ellos, y arriba tampoco había lugar: ahí van la cabeza y el número. Cada toma deja libre esa franja
SUBT_Y = 240                         # dónde empiezan, en puntos: debajo de la marca
HUECO_SUBTITULOS = 0.225             # hasta dónde llegan sus dos renglones, del alto del cuadro
LEJOS_MINIMO = 0.62                  # lo más que se aleja una toma por dejarles lugar


def hueco(alto: float, bajos: list, medio: bool) -> tuple:
    """Cuánto se aleja y cuánto baja el cuadro de una toma para que lo primero que se ve (`alto`, de 0 a 1 desde arriba) quede
    debajo de los subtítulos. `bajos` son (dónde acaba algo, hasta dónde puede llegar); `medio`, si el cuadro corta a alguien:
    entonces la orilla de abajo no se mueve y el corte pasa por el mismo lugar. Regresa (k, baja): un punto en `y` queda en
    0.5 + k * (y - 0.5) + baja. La cámara no cambia de lugar: lo que tapa a qué, tampoco."""
    if alto >= HUECO_SUBTITULOS:
        return 1.0, 0.0
    if medio:
        k = max(LEJOS_MINIMO, (1 - HUECO_SUBTITULOS) / (1 - alto))
        return k, 0.5 * (1 - k)
    k = min([1.0] + [(max(tope, b) - HUECO_SUBTITULOS) / (b - alto) for b, tope in bajos if b > alto])
    k = max(LEJOS_MINIMO, k)
    return k, HUECO_SUBTITULOS - 0.5 - k * (alto - 0.5)


def vacias(altos: list) -> int:
    """La misma cuenta para la cámara, antes de quedarse con una toma: en cuántos momentos le sobra cielo, con un poco menos
    de margen que el control; 0 si no es más de media toma."""
    n = sum(a > MAX_ARRIBA_VACIO - 0.015 for a in altos)
    return n if 2 * n > len(altos) else 0


# Lo más alto que mide el número grande (en unidades: una persona mide de 4 a 4.6). Producción agranda los cortos hasta 1.45 veces
# para llenar el ancho: el «10» y el «2» salían más altos que «1982» y mandaban sobre la persona y la jugada (lista del 28 dic,
# 142 y 184). Sigue siendo lo más grande después de la gente (regla de SM: cifras grandes con su etiqueta), más chico en la jugada
ALTO_NUMERO, ALTO_NUMERO_JUGADA = 1.9, 1.6
GRUESO_NUMERO = 0.7                  # y su fondo, contra el de producción: «1982» se veía demasiado hondo (119)


QUIETA = {"pensar", "senalar", "presentar", "sostiene", "juntos"}      # quien habla; en lo demás hay una jugada que mirar


ALTO_NUMERO_LEJOS = 2.4              # el que va al fondo, sobre la tribuna: allá, el de una jugada medía el 6 % del cuadro


def talla_del_numero(alto: float, accion: str | None, al_fondo: bool = False) -> float:
    """Por cuánto se achica un número que mide `alto`; nunca lo agranda. `al_fondo`: va lejos, sobre la tribuna."""
    tope = ALTO_NUMERO_LEJOS if al_fondo else ALTO_NUMERO if accion in QUIETA else ALTO_NUMERO_JUGADA
    return min(1.0, tope / max(alto, 1e-6))


# Cómo piensa quien pregunta: «cruzado» (el puño en la barbilla y la otra mano bajo ese codo) o «suelto» (la otra cuelga). El
# tenista y el futbolista pensaban igual (lista del 28 dic, 22)
PIENSA_SUELTO = {"tenis", "beisbol", "natacion", "hockey", "ciclismo"}


def como_piensa(deporte: str) -> str:
    return "suelto" if deporte in PIENSA_SUELTO else "cruzado"


# La columna en que cada deporte enseña sus cosas: (la columna, su aro). Era la misma, blanca con aro turquesa, y el tenis y el
# futbol se veían iguales (lista del 28 dic, 191)
COLUMNA = ((0.9, 0.9, 0.93), (0.05, 0.62, 0.62))
COLUMNAS = {"futbol": ((0.9, 0.9, 0.93), (0.03, 0.03, 0.035)), "tenis": ((0.05, 0.22, 0.13), (0.92, 0.92, 0.88)),
            "basquet": ((0.55, 0.33, 0.16), (0.85, 0.28, 0.05)), "beisbol": ((0.86, 0.8, 0.68), (0.65, 0.05, 0.05)),
            "golf": ((0.88, 0.9, 0.86), (0.1, 0.4, 0.16)), "voleibol": ((0.93, 0.78, 0.3), (0.08, 0.2, 0.55)),
            "natacion": ((0.88, 0.93, 0.97), (0.04, 0.3, 0.7)), "hockey": ((0.8, 0.9, 0.97), (0.7, 0.06, 0.08)),
            "atletismo": ((0.62, 0.2, 0.12), (0.93, 0.93, 0.93)), "ciclismo": ((0.9, 0.9, 0.93), (0.95, 0.72, 0.05))}


def columna(deporte: str) -> tuple:
    return COLUMNAS.get(deporte, COLUMNA)


SE_PESA = {"TONELADAS": "TONS", "KILOS": "KILOS", "GRAMOS": "GRAMS", "LITROS": "LITERS"}
CUANTAS = {"dos": ("two", 2), "tres": ("three", 3), "cuatro": ("four", 4), "diez": ("ten", 10), "doce": ("twelve", 12), "veinte": ("twenty", 20)}


def de_que_son(palabra: dict, sc: dict) -> dict:
    """La palabra de un peso o un volumen, completa con lo que dice la voz: «40 TONELADAS» no decía de qué (lista del 28 dic,
    205). Solo si las dos voces lo dicen; en lo demás, la palabra como viene."""
    es, en = palabra["es"], palabra["en"]
    if es not in SE_PESA:
        return palabra
    a = re.search(rf"\b{es.lower()} de (\w+)", sc.get("narration_es", "").lower())
    b = re.search(rf"\b{en.lower()} of (\w+)", sc.get("narration_en", "").lower())
    return {"es": f"{es} DE {a[1].upper()}", "en": f"{en} OF {b[1].upper()}"} if a and b else palabra


def para_cuantas(sc: dict) -> dict | None:
    """«Para sus veinte canchas»: para cuántas alcanza lo que cuenta el número, en un segundo renglón más chico."""
    m = re.search(r"\bpara (?:sus|las) (\w+) canchas\b", sc.get("narration_es", "").lower())
    n = CUANTAS.get(m[1]) if m else None
    if not n or not re.search(rf"\b{n[0]} courts\b", sc.get("narration_en", "").lower()):
        return None
    return {"es": f"PARA {n[1]} CANCHAS", "en": f"FOR {n[1]} COURTS"}


def medida_chica(cifra: dict | None) -> bool:
    """¿El número es una medida que cabe entre dos dedos? Entonces quien la dice la enseña con la mano: «así de poquito»."""
    c = cifra or {}
    tope = {"MILIMETROS": 30, "CENTIMETROS": 4}.get(_sin_acentos(str(c.get("etiqueta", ""))).upper())
    try:
        return tope is not None and 0 < float(str(c.get("valor", "")).replace(",", ".")) <= tope
    except ValueError:
        return False


# La red de cada estadio de época: cuánto mide su techo (contra lo hondo que es en el piso) y si lleva una cuerda a media altura.
# El Molinón, 1982: en el cuadro del festejo de Argelia contra Alemania (YouTube J1XjrS68EXY, visto el 30 dic) el techo son unas
# cuantas hiladas y la red cae hacia afuera, sin marco de caja; la cuerda la cuenta «The 50 Greatest Goal Posts of All-Time»
RED_DE_HOY = {"techo": 1.0, "cuerda": False}
REDES = {"molinon-1982": {"techo": 0.42, "cuerda": True}}


def red_de(sede: str | None) -> dict:
    return REDES.get(sede or "", RED_DE_HOY)


def hondo_de_red(red: dict, alto: float) -> float:
    """Qué tan atrás va el fondo de la red a esa altura (0 = el piso, 1 = el travesaño), contra lo hondo que es en el piso."""
    return 1.0 + (red["techo"] - 1.0) * max(0.0, min(1.0, alto))


# El gol de Alemania a Austria en El Molinón (111), visto desde atrás de quien lo cuenta. Según la DFB, Littbarski centró desde la
# izquierda y Hrubesch la empujó con cabeza y rodilla (dfb.de, «Sieg gegen Österreich…», leída el 30 dic). De dónde sale el balón,
# dónde lo remata y por dónde cruza la línea: a lo ancho desde el centro de la portería, a lo hondo desde la línea de meta y alto.
# Al segundo poste: el primero lo tapa quien lo cuenta
CENTRO_Y_REMATE = ((-17.0, -9.0, 0.3), (4.2, -4.2, 3.75), (6.4, 0.0, 1.3))
DE_CENTRO_Y_REMATE = {"molinon-1982"}        # solo donde se sabe cómo fue: de otro gol no se inventa la jugada


def postes_del_marcador(ancho: float) -> tuple:
    """A dónde van los dos postes que cargan el marcador, desde su centro: adentro de sus orillas, para que se lean como
    patas de ese tablero, y separados, para que no salgan de la cabeza de nadie que esté al centro."""
    return -0.36 * ancho, 0.36 * ancho


# la mezcla de día: el sol, cuánto queda de las lámparas del estudio y cuánto rellena el cielo. Con el sol a 4.2, las lámparas
# a 0.3 y el cielo a 0.7, la cara salía casi pareja aunque la sombra del piso fuera dura (lista del 28 dic, 156), y en lo blanco
# no se veía la forma (155): la lámpara principal queda del lado contrario al sol y le borraba la sombra
MEZCLA_DE_DIA = {"sol": 6.0, "lamparas": 0.105, "cielo": 0.56}
VUELO_VOLEA = 0.65       # lo que tarda la pelota de una raqueta a la otra en el peloteo de voleas (los dos junto a la red)


def voleas(dur: float) -> list[tuple[float, int]]:
    """El peloteo de tenis del laboratorio: (segundo del golpe, quién), con 0 = el protagonista y 1 = el rival. Lo leen
    Blender (sports/tenis_lab3d.py) y los efectos de sonido, así cada raquetazo suena en su cuadro. La escena abre con la
    pelota ya en el aire (el rival le pegó justo antes) y el último golpe, del protagonista, es el punto: le quedan más de
    dos segundos para verlo botar, festejar y que el rival reaccione."""
    primero = 0.42 if dur >= 3.4 else 0.55
    pares = max(0, int((dur - 2.3 - primero) / (2 * VUELO_VOLEA)))
    out = [(primero - VUELO_VOLEA, 1), (primero, 0)]
    for k in range(pares):
        t = primero + 2 * VUELO_VOLEA * (k + 1)
        out += [(t - VUELO_VOLEA, 1), (t, 0)]
    return [(round(t, 3), q) for t, q in out]


def es_peloteo(plan: dict, deporte: str) -> bool:
    return deporte == "tenis" and plan.get("lugar") == "tenis" and plan.get("accion") in JUGADA


def es_tiro(plan: dict, deporte: str) -> bool:
    """El tiro nuevo. También cuando el lugar todavía no tiene set (uno nuevo en los guiones): la jugada vieja traía la portería chica."""
    return deporte == "futbol" and plan.get("accion") in (None, "patear") and \
        (plan.get("lugar") in ("estadio", "lodo") or plan.get("lugar") not in SETS | set(CANCHAS) | {None})


def eventos(plan: dict, deporte: str, dur: float) -> list | None:
    """Los efectos de sonido de las escenas que el laboratorio cuenta a su manera (None = los de siempre)."""
    if es_tiro(plan, deporte):
        m = momentos(plan, dur)
        ev = [("patada", m["contacto"], 0.3)]
        if "red" in m:
            ev += [("red", m["red"], 0.3)] if plan.get("porteria") != "sin_red" else []
            ev += [("publico", m["red"] + 0.05, 0.25)]
        return ev
    if deporte == "futbol" and plan.get("lugar") in ("estadio", "lodo") and plan.get("accion") in CON_NOMBRE:
        ev = _suenan(plan["accion"], dur)
        return [e for e in ev if e[0] != "red" or plan.get("porteria") != "sin_red"]
    if plan.get("lugar") == "hielo" and plan.get("accion") == "maquina":
        return [("pop", 0.48, 0.3)] if (plan.get("cifra") or {}).get("valor") else []
    if es_peloteo(plan, deporte):      # cada raquetazo (el del rival suena más lejos), el bote del punto y el público
        golpes = voleas(dur)
        gana = golpes[-1][0]
        ev = [("toc", t, 0.55 if quien == 0 else 0.3) for t, quien in golpes if t > 0.1]
        ev += [("pop", 0.48, 0.3)] if (plan.get("cifra") or {}).get("valor") else []
        return ev + [("publico", gana + 0.55, 0.22)]
    if plan.get("lugar") in CANCHAS and plan.get("accion") in ACCIONES:
        return [("pop", 0.48, 0.3)] if (plan.get("cifra") or {}).get("valor") else [("publico", 0.25, 0.22)] if plan["accion"] == "festejar" else []
    return None


def visual_de_jugada(v: dict) -> dict:
    """Cuando el dibujo pide la jugada del deporte (patear, correr, patinar o nada) con una cifra, la escena es la
    jugada con ese número aunque el `visual` viejo diga otra cosa (una comparación de 9 contra 9 encimaba a los dos
    equipos de hockey: CUERPOS_SE_ATRAVIESAN en el control del laboratorio, 21 dic)."""
    d = v.get("dibujo") or {}
    cifra = (d.get("cifra") or {}).get("valor") or d.get("titulo")
    if d.get("lugar") in CANCHAS and d.get("accion") in JUGADA and cifra:    # la unidad («min») sobra: va la palabra
        return {"tipo": "numero", "valor": str(cifra), "dibujo": d}
    if d.get("lugar") in CANCHAS and d.get("accion") in JUGADA and v.get("tipo") in ("cierre", "pregunta", "linea_tiempo", "comparacion"):
        return {"tipo": "icono", "dibujo": d}    # los ciclistas del cierre, no tres personas festejando en la carretera
    return v


def faltantes(plan: dict, deporte: str) -> list[str]:
    """Lo que el 3D del laboratorio todavía no puede mostrar de este `dibujo` (vacío = la escena está lista)."""
    out = []
    lugar, accion, obj = plan.get("lugar"), plan.get("accion"), plan.get("objeto")
    if lugar not in SETS and lugar not in CANCHAS:
        out.append(f"lugar {lugar}")
    if lugar in CANCHAS and accion not in ACCIONES and accion not in JUGADA and lugar not in DE_UN_LUGAR.get(accion, ()) \
            and not (accion in CON_NOMBRE and lugar in ("estadio", "lodo") and deporte == "futbol"):
        out.append(f"acción {accion}")
    if obj and obj not in OBJETOS and not _playera_lista(obj) and not bandera_suelta(obj):
        out.append(f"objeto {obj}")
    if plan.get("camiseta") and plan["camiseta"] not in PLAYERAS:
        out.append(f"camiseta {plan['camiseta']}")
    if lugar == "comparacion":
        its = plan.get("items") or []
        if len(its) != 2 or not all(re.fullmatch(r"[\d.,]+", str(i.get("valor", ""))) for i in its):
            out.append("comparación que no es de dos números")
        for i in its:             # lo que dice la barra va dentro de la escena, que es la misma en español y en inglés
            if re.search(r"[^\d.,\s-]", str(i.get("etiqueta") or "")):
                out.append(f"palabra en la barra ({i['etiqueta']})")
    if plan.get("pelo") and plan["pelo"] not in PELOS:
        out.append(f"pelo {plan['pelo']}")
    if plan.get("estilo", "") not in ESTILOS or plan.get("estilo") and lugar != "alberca":
        out.append(f"estilo {plan['estilo']}")
    if plan.get("superficie", "dura") not in {"dura", *SUPERFICIES}:
        out.append(f"superficie {plan['superficie']}")
    if plan.get("sede") and not (sedes_lab3d.lista(plan["sede"]) and sedes_lab3d.ficha(plan)):
        out.append(f"sede {plan['sede']}")          # sin dibujo todavía, o es de otro lugar
    if plan.get("area") and (plan["area"] not in AREAS or not plan.get("porteria") or deporte != "futbol"):
        out.append(f"área {plan['area']}")
    if plan.get("peloton") and (lugar != "carretera" or plan.get("moto")):
        out.append("campo peloton")
    if plan.get("velodromo") and (lugar != "carretera" or plan["velodromo"] not in VELODROMOS or plan.get("arco") or accion not in JUGADA):
        out.append("campo velodromo")
    if plan.get("solo") and (lugar != "carretera" or plan.get("moto") or plan.get("peloton")):
        out.append("campo solo")
    out += _falta_elenco(plan, deporte)
    for k in sorted(set(plan) - CAMPOS - {"cifra"}):
        out.append(f"campo {k}")
    return out


def alberca(voz: str, cifra: dict) -> dict:
    """De qué habla la voz en la alberca y cuánto mide de hondo (sports/alberca_lab3d.py): si nombra el fondo, la cámara baja
    al agua; si nombra los discos, se acerca a la corchera."""
    metros = re.sub(r"[^\d.]", "", str(cifra.get("valor", ""))) if cifra.get("etiqueta", "").upper() == "METROS" else ""
    es_hondo = bool(metros) and 1 <= float(metros) <= 5
    r = {"hondo": float(metros)} if es_hondo else {}
    for ap, dice in (("gigante", r"\bpararse\b|\bgigante\b"), ("revuelve", r"\brevuelve\b|\bturbulencia\b.*\bbrazada"),
                     ("discos", r"\blos discos\b"), ("hondo", r"\bhond[ao]s?\b|\bel fondo\b|\bde fondo\b|\bprofund")):
        if re.search(dice, voz):
            return {**r, "aparato": ap}
    return {**r, "aparato": "hondo"} if es_hondo else r


def hielo(voz: str, plan: dict) -> str | None:
    """De qué habla la voz en el hielo (sports/hielo_lab3d.py): el concreto que se vería si no lo pintaran, la pintura blanca
    que le rocían o el disco negro sobre el blanco. La escena señalaba al aire, raspaba nieve y enseñaba el disco contra la
    tribuna oscura (crítica del 31 dic, 166)."""
    lugar, accion = plan.get("lugar"), plan.get("accion")
    if lugar == "hielo" and accion == "senalar" and re.search(r"\btransparente\b|\bconcreto\b|\bcemento\b", voz):
        return "concreto"
    if lugar == "hielo" and accion == "trabajar" and re.search(r"\bpintura\b|\bpintan?\b|\broc[ií]an?\b", voz):
        return "pintura"
    if lugar == "objeto" and plan.get("objeto") == "disco" and re.search(r"\bnegro\b.*\bblanco\b|\bblanco\b.*\bnegro\b", voz):
        return "contraste"
    return None


def velodromo(voz: str) -> str | None:
    """De qué habla la voz en el velódromo (sports/velodromo_lab3d.py): el manubrio sin frenos, los pedales que giran con la
    rueda o las piernas que la detienen. Salía la misma carrera en las cinco escenas (crítica del 1 ene, 148)."""
    if re.search(r"\bpiernas\b.*\bpedales\b|\bbajar la velocidad\b", voz):
        return "piernas"
    if re.search(r"\bpedal(?:es|ear)\b.*\brueda\b|\brueda\b.*\bpedal(?:es|ear)\b|\bpiñ[óo]n fijo\b", voz):
        return "pedales"
    if re.search(r"\b(?:no tienen|sin|no llevan) frenos?\b", voz):
        return "sin_frenos"
    return None


def plan_3d(sc: dict, idx: int, deporte: str, slug: str = "", sigue: dict | None = None) -> dict:
    """El `dibujo` resuelto igual que en el 2D (ilustrado._plan) y lo que Blender necesita y no puede hacer solo:
    la tela de la bandera se pinta aquí con el mismo dibujo del 2D (Blender no tiene cairo). `sigue` es lo que el protagonista
    trae de las otras escenas (`elenco`)."""
    from . import ilustrado
    plan = {**(sigue or {}), **ilustrado._plan(sc, idx, deporte)}
    plan["fichas"] = fichas(plan)
    if plan.get("lugar") == "pregunta" and "?" not in sc.get("narration_es", ""):
        plan["signo"] = False              # la escena afirma (laboratorio de arranque): sin el «?» gigante, igual que en el 2D
    f = sedes_lab3d.ficha(plan)
    if f:                              # de día o de noche y la cancha, como son ahí, si el guion no lo dice
        if plan.get("noche") is None:
            plan["noche"] = bool(f.get("noche"))
        if f["lugar"] == "tenis" and plan["sede"] in sedes_lab3d.SUPERFICIE:
            plan.setdefault("superficie", sedes_lab3d.SUPERFICIE[plan["sede"]])
    if re.search(r"\bmide el viento\b|\banem[óo]metro\b", sc.get("narration_es", "").lower()) and plan.get("lugar") == "pista":
        plan["aparato"] = "anemometro"      # la voz habla del aparato que está junto a la pista: se ve y se señala
    if plan.get("lugar") == "bandera" and plan.get("pais"):
        plan["tela"] = str(tela_bandera(plan["pais"]))
    if plan.get("marcador"):          # [local, visita, goles, goles]: el resultado es el dato y va al centro del tablero
        local, visita, a, b = plan["marcador"]
        plan["cifra"] = {"valor": f"{a} - {b}"}
        plan["telas"] = [str(tela_equipo(local)), str(tela_equipo(visita))]
    if plan.get("lugar") == "taller" and re.search(r"\bpiedra\b.*\bcapas?\b|\bcapas?\b.*\bpiedra\b", sc.get("narration_es", "").lower()):
        plan["aparato"] = "capas"           # la voz cuenta qué hay debajo de la cancha: se ve el corte, capa por capa
    if plan.get("porteria") and plan.get("sede") in DE_CENTRO_Y_REMATE and re.search(r"\bel gol (cay[óo]|lleg[óo])\b", sc.get("narration_es", "").lower()):
        plan["gol"] = True                  # la voz cuenta el gol: se ve al fondo, en la portería (225)
    if plan.get("accion") == "senalar" and plan.get("cifra") and not plan.get("objeto") and "ladrillo molido" in sc.get("narration_es", "").lower():
        plan["aparato"] = "ladrillo"        # «lo rojo es ladrillo molido»: ahí está, sobre la losa blanca, y se señala
    if plan.get("lugar") == "tenis" and re.search(RIEGO, sc.get("narration_es", "").lower()):
        plan["riego"] = True                # la voz dice que riegan la cancha: se ve la manguera, el agua y la arcilla mojada
    if deporte == "hockey" and hielo(sc.get("narration_es", "").lower(), plan):
        plan["aparato"] = hielo(sc.get("narration_es", "").lower(), plan)
    if plan.get("lugar") == "carretera" and plan.get("velodromo") and not plan.get("cifra") and velodromo(sc.get("narration_es", "").lower()):
        plan["aparato"] = velodromo(sc.get("narration_es", "").lower())
    if plan.get("lugar") == "lodo" and not plan.get("cifra"):
        voz = sc.get("narration_es", "").lower()
        if re.search(r"\btacos\b", voz):
            plan["aparato"] = "tacos"       # la voz habla de los tacos: se ve el zapato de cerca y cómo entran
        elif re.search(r"\bzapatos\b|\bbotines\b", voz):
            plan["aparato"] = "zapatos"     # o de los zapatos en la cancha mojada: primero los pies, pisando el charco
    if plan.get("lugar") == "alberca" and plan.get("accion") in JUGADA:
        plan.update(alberca(sc.get("narration_es", "").lower(), plan.get("cifra") or {}))
        if re.search(r"\b(otros tres|tres) estilos\b", sc.get("narration_es", "").lower()):
            plan["aparato"] = "estilos"     # «los otros tres estilos»: se ven los tres, uno por carril
    c = plan.get("cifra") or {}
    if c.get("etiqueta"):         # la palabra de la cifra en los dos idiomas, igual que la escribe el 2D
        plan["palabra"] = {"es": c["etiqueta"].upper(),
                           "en": ilustrado._etq(c["etiqueta"], "en", c.get("etiqueta_en")).upper()}
        plan["palabra"] = de_que_son(plan["palabra"], sc)
        plan["palabra_arriba"] = palabra_arriba(c)
        if plan["palabra"]["es"] != c["etiqueta"].upper() and para_cuantas(sc):
            plan["detalle"] = para_cuantas(sc)
    elif plan.get("lugar") == "comparacion" and plan.get("unidad"):
        plan["palabra"] = {i: ilustrado._etq(plan["unidad"], i, plan.get("unidad_en")).upper() for i in ("es", "en")}
    if plan.get("objeto") and bandera_suelta(plan["objeto"]):
        plan["tela_objeto"] = str(tela_bandera(bandera_suelta(plan["objeto"])))
    if plan.get("lugar") == "imprenta" or plan.get("objeto") == "periodico":
        voz, obj = sc.get("narration_es", "").lower(), plan.get("objeto")
        foto = obj if obj not in (None, "periodico") else "persona" if re.search(r"\bretrat|\bperiodista\b", voz) else "medalla" if "ORO" in str(plan.get("titulo_periodico")) \
            else {v: k for k, v in BALONES.items()}.get(deporte, "balon")
        plan["portada"] = str(portada(str(plan.get("titulo_periodico") or "L'AUTO"), foto))
    plan["slug"], plan["idx"] = slug, idx
    if re.search(r"\besquina\b|c[óo]rner", sc.get("narration_es", "").lower()) and plan.get("accion") == "patear":
        plan["desde"] = "esquina"          # la voz dice de dónde se cobra: la escena lo muestra
    if deporte == "futbol" and plan.get("porteria") and plan.get("accion") == "patear" and "desde" not in plan \
            and re.search(r"\bpenal(es|ti)?\b", f"{slug.replace('-', ' ')} {sc.get('narration_es', '').lower()}"):
        plan["penal"] = True               # el Short habla del penal: el balón va sobre su punto
    if plan.get("lugar") == "carretera" and re.search(r"\bse aparta\b", sc.get("narration_es", "").lower()):
        plan["moto"] = "se aparta"         # la voz dice que la moto deja de guiar: se ve cómo sale de la fila
    return plan


RIEGO = r"\brieg(a|an|o|ue|uen)\b|\bregar\b|\bregad[ao]s?\b|\bmanguera\b"
# palabras que nombran al número y se leen antes que él («MINUTO 10», «CARRIL 4»); las que lo cuentan van después («10 MINUTOS»)
NOMBRAN = {"AÑO", "NÚMERO", "MINUTO", "CARRIL", "DORSAL", "RONDA", "JORNADA", "ETAPA", "HOYO", "EMPATE", "LÍMITE"}


def palabra_arriba(cifra: dict) -> bool:
    """¿La palabra de la cifra va arriba del número? Sí cuando lo nombra: un año («MUNDIAL» arriba de «1982» se lee
    «Mundial 1982») o un número de orden («MINUTO 10»). Cuando lo cuenta, va abajo, como siempre («40 TONELADAS»). Con todas
    abajo se leía «1982 Mundial» y «10 minuto» (lista del 28 dic: L46 y L52). Solo cambia el 3D del laboratorio."""
    valor, palabra = str(cifra.get("valor", "")).strip(), str(cifra.get("etiqueta", "")).strip().upper()
    return bool(re.fullmatch(r"(1[89]|20)\d\d", valor)) or palabra in NOMBRAN


# unidades que cuentan algo: con un número distinto de uno van en plural
SINGULARES = {"MINUTO", "SEGUNDO", "HORA", "DÍA", "MES", "METRO", "KILÓMETRO", "CENTÍMETRO", "MILÍMETRO", "KILO", "GRAMO", "TONELADA",
              "GOL", "PUNTO", "PARTIDO", "VUELTA", "JUGADOR", "PERSONA", "VEZ", "YARDA", "GOLPE", "TÍTULO", "MEDALLA", "CAMPEONATO"}


def rotulo_en_singular(cifra: dict) -> bool:
    """«10 MINUTO»: el número cuenta más de uno y la palabra que lleva debajo está en singular (lista del 28 dic: L52 y
    139). Una palabra que nombra al número («MINUTO 10», arriba de él) no cuenta."""
    valor, palabra = str(cifra.get("valor", "")).strip().replace(",", "."), str(cifra.get("etiqueta", "")).strip().upper()
    try:
        cuenta = float(valor)
    except ValueError:
        return False
    return cuenta != 1 and palabra in SINGULARES and not palabra_arriba(cifra)


def errores_del_rotulo(plan: dict) -> list[dict]:
    """Lo que el control del laboratorio mide en el rótulo sin abrir Blender, con la forma de los errores de calidad3d."""
    c = plan.get("cifra") or {}
    if rotulo_en_singular(c):
        return [{"regla": "PALABRA_EN_SINGULAR", "a": str(c.get("valor")), "b": str(c.get("etiqueta")), "desde": 1, "hasta": 1, "hondura": 0.0, "peor": 1}]
    return []


def texto_en_la_cabeza(caja: tuple, cx: float, cy: float, rad: float, aire_minimo: float) -> tuple | None:
    """¿Un texto estorba a una cabeza? Todo en el cuadro, de 0 a 1 desde arriba a la izquierda: `caja` es la del texto
    (izquierda, arriba, derecha, abajo); (cx, cy), el centro de la cara, y `rad`, media cara de alto. La coronilla, con
    pelo, queda 1.75 medias caras arriba del centro. Regresa («cara», qué parte de ella tapa), («pegado», el aire que deja
    sobre la coronilla: negativo cuando le pisa el pelo) o None si no estorba: deja `aire_minimo` o más, va a un lado o
    queda debajo de la barbilla.

    «Pegado» solo contaba hasta media `rad` por debajo de la coronilla y «cara» empieza en 0.85: en medio había una franja
    ciega. El «1935» del green y el «1958» de Pelé le pisaban el pelo a Snow en todos los cuadros (hasta 2.7 % del alto
    del cuadro) y la cámara daba esas tomas por limpias (control de toda la cola con las medidas de los actores, 30 dic)."""
    a, b, c, d = caja
    if min(c, cx + rad * 9 / 8) - max(a, cx - rad * 9 / 8) <= 0:        # la cabeza es más angosta que alta
        return None
    alto = min(d, cy + rad) - max(b, cy - rad)
    if alto > 0.1 * rad:
        return "cara", alto / (2 * rad)
    aire = (cy - 1.75 * rad) - d
    if aire < aire_minimo and b < cy - rad:                             # llega desde arriba: en el aire o sobre el pelo
        return "pegado", aire
    return None


def cuadros_del_texto(frames: int) -> list:
    """Los cuadros en que se mide si un texto queda pegado a una cabeza: los mismos para la cámara y para el control."""
    return list(range(entran_los_textos(frames), frames + 1, 6))


def cuadros_de_las_lineas(frames: int) -> list:
    """Los cuadros en que se mide si una línea del lugar cruza a alguien: los mismos para la cámara y para el control."""
    return sorted({*range(1, frames + 1, 5), frames})


def toca_el_texto(caja: tuple, punta: tuple) -> bool:
    """¿La yema de una mano queda encima de un texto, o a un pelo de él? Los dos vistos en el cuadro, de 0 a 1."""
    (a, b, c, d), (x, y) = caja, punta
    return a - 0.012 < x < c + 0.012 and b - 0.012 < y < d + 0.012


def entran_los_textos(frames: int) -> int:
    """El primer cuadro en que se miden el número y su palabra contra las cabezas: a la quinta parte de la escena, que es
    cuando ya entraron. Lo usan el control (`escena_lab3d.revisar_textos`) y la cámara que escoge la toma
    (`_malas_en_la_toma`): si cada uno contara por su lado, lo que el control mide y la cámara no vio quedaría en medio."""
    return max(1, int(frames * 0.2))


AIRE_DE_SOBRA = 0.8                   # con este aire sobre la coronilla de quien actúa (unidades del mundo), el número ya no sube


def sube_el_numero(fondo: float, cabezas: list, de_sobra: float = AIRE_DE_SOBRA) -> float:
    """Lo que tiene que subir el número grande (con su palabra y su tablero) para dejarle a quien actúa el aire que la
    escena le dejaba al muñeco. `fondo` es la orilla de abajo de esos textos y `cabezas`, de cada quien parado debajo, (la
    altura de la coronilla del muñeco, lo que la de quien lo actúa queda más arriba), todo en unidades del mundo.

    Cada escena pone su número a una altura fija, medida con el muñeco: 4.4 en el green, 5.0 con quien señala. Rain mide
    lo que el muñeco, pero Snow (todas las personas reales del guion) lleva la coronilla 0.43 más arriba: el número le
    pisaba el pelo. Nunca baja, no toca el número que va a un lado de la persona (por debajo de su coronilla) y deja de
    subir cuando a quien actúa ya le sobran `de_sobra` de aire: las escenas que ya lo llevan alto se quedan como están."""
    sube = 0.0
    for del_muneco, extra in cabezas:
        aire = fondo - del_muneco                 # el que la escena le dejó al muñeco
        if extra > 0 and aire > 0:
            sube = max(sube, del_muneco + extra + min(aire, de_sobra) - fondo)
    return sube


def tela_bandera(pais: str) -> Path:
    """PNG plano de la bandera oficial, la misma del 2D (sin asta y sin onda: la onda la hace la tela 3D)."""
    from . import ilustrado
    from PIL import Image
    destino = config.OUT / "lab3d" / "telas" / f"{pais}.png"
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        origen = ilustrado.DIR_BANDERAS / f"{pais}.png"
        img = Image.open(origen).convert("RGB") if origen.exists() else Image.new("RGB", (900, 600), "white")
        img.resize((1024, 680), Image.LANCZOS).save(destino)
    return destino


def bandera_suelta(obj: str | None) -> str | None:
    """El país de un objeto `bandera_USA`, si tiene bandera."""
    pais = (obj or "").removeprefix("bandera_")
    return pais if (obj or "").startswith("bandera_") and (config.ROOT / "assets/sports/banderas_2d" / f"{pais}.png").exists() else None


def portada(titulo: str, foto: str) -> Path:
    """La primera plana del periódico: titular grande, la foto (el mismo dibujo del 2D, en tinta café) y sus columnas. `foto` es
    un objeto del guion o «persona»."""
    from PIL import Image, ImageOps
    from . import ilustrado as il
    destino = config.OUT / "lab3d" / "telas" / (re.sub(r"\W+", "_", f"portada_{titulo}_{foto}") + ".png")
    if destino.exists():
        return destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    w, h = 1000, 1300
    papel, tinta = (0.93, 0.89, 0.78), (0.10, 0.08, 0.07)
    fx, fy, fw, fh = 70, 330, 860, 600                      # la foto

    def lienzo(ancho, alto, fondo):
        sup = il.cairo.ImageSurface(il.cairo.FORMAT_RGB24, ancho, alto)
        ctx = il.cairo.Context(sup)
        ctx.set_source_rgb(*fondo)
        ctx.paint()
        return sup, ctx

    def imagen(sup, ancho, alto):
        return Image.frombuffer("RGB", (ancho, alto), bytes(sup.get_data()), "raw", "BGRX", sup.get_stride(), 1).copy()
    sup, ctx = lienzo(fw, fh, (0.62, 0.72, 0.80))
    for k in range(9):                                       # las gradas, detrás
        ctx.set_source_rgba(0.2, 0.3, 0.4, 0.10 + 0.03 * k)
        ctx.rectangle(0, 40 + k * 44, fw, 20)
        ctx.fill()
    ctx.set_source_rgb(0.45, 0.60, 0.42)
    ctx.rectangle(0, fh * 0.76, fw, fh)
    ctx.fill()
    if foto == "persona":
        quien = il.Persona(11, il.CAMISETAS["blanco"], "", pelo="corto")
        quien.piel = il.PIELES[1]
        quien.dibujar(ctx, fw / 2, fh * 1.42, 150, 0.6, {"brazos": "abajo", "mira": 1})
    else:
        il.objeto(ctx, foto, fw / 2, fh * 0.5, fh * 0.40, 0.0)
    gris = ImageOps.autocontrast(imagen(sup, fw, fh).convert("L"), cutoff=1)
    sepia = ImageOps.colorize(gris, (38, 26, 20), (238, 226, 196), mid=(150, 116, 86))
    sup, ctx = lienzo(w, h, papel)
    ctx.set_source_rgb(*tinta)
    for y, g in ((58, 5), (72, 2), (290, 5)):
        ctx.rectangle(60, y, w - 120, g)
        ctx.fill()
    for x in (300, 500, 700):                                # el renglón de la fecha, sin letras que leer
        ctx.rectangle(x - 70, 40, 140, 7)
        ctx.fill()
    il._texto_cairo(ctx, titulo, w / 2, 185, min(190, il.alto_titular(ctx, titulo, w * 0.92) * 1.15), tinta)
    for c in range(3):
        for k in range(12):
            largo = 0.55 if k == 11 else 1.0 - 0.10 * ((k * 5 + c * 3) % 3) / 2
            ctx.set_source_rgba(*tinta, 0.62)
            ctx.rectangle(70 + c * 297, 975 + k * 23, 266 * largo, 9)
            ctx.fill()
    ctx.set_source_rgb(*tinta)
    ctx.rectangle(fx - 6, fy - 6, fw + 12, fh + 12)
    ctx.fill()
    img = imagen(sup, w, h)
    img.paste(sepia, (fx, fy))
    img.save(destino)
    return destino


def tela_equipo(nombre: str) -> Path:
    """Lo que va a cada lado del marcador: la bandera si es un país (un niño no lee «MEX»; regla de SM) o el nombre completo
    del club, en dos renglones si trae dos palabras."""
    from . import ilustrado
    from PIL import Image
    if nombre.upper() in ilustrado.BANDERAS:
        return tela_bandera(nombre.upper())
    destino = config.OUT / "lab3d" / "telas" / f"equipo_{re.sub(r'[^a-z0-9]+', '_', nombre.lower())}.png"
    destino.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (config.WIDTH, 720), (24, 38, 92))
    renglones = nombre.upper().split() if len(nombre) > 9 else [nombre.upper()]
    tam = min(280, int(1500 / max(map(len, renglones))))
    for k, txt in enumerate(renglones):
        ilustrado.texto_con_borde(img, txt, config.WIDTH / 2, 360 + (k - (len(renglones) - 1) / 2) * tam * 1.15, tam, (255, 255, 255), grosor=4)
    img.save(destino)
    return destino


# ---------------------------------------------------------------- la palabra de la cifra (AÑO / YEAR)

def leer_etiqueta(carpeta: Path) -> dict | None:
    """Lo que dejó Blender (escena_lab3d.guardar_etiqueta) junto a los cuadros o a los pedazos de una escena."""
    for p in (carpeta / "etiqueta.json", carpeta / "cuadros" / "etiqueta.json", carpeta / "trozos" / "etiqueta.json"):
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    return None


def poner_etiqueta(img, datos: dict, t: float, idioma: str = "es"):
    """Escribe la palabra debajo del número 3D, siguiéndolo cuadro por cuadro. Va en el montaje y no en la escena
    para que el español y el inglés salgan del mismo render."""
    from . import ilustrado
    from PIL import Image
    x, y, alto = datos["cuadros"][min(len(datos["cuadros"]) - 1, max(0, int(t * datos["fps"])))]
    k = ilustrado.pop(t, datos["entra"], 0.35)
    if k <= 0.01:
        return img
    capa = Image.new("RGBA", (config.WIDTH, config.HEIGHT), (0, 0, 0, 0))
    ilustrado.texto_con_borde(capa, datos["palabra"][idioma], x * config.WIDTH, y * config.HEIGHT,
                              int(max(64, min(118, alto * config.HEIGHT))), (255, 255, 255), grosor=9, escala=k,
                              tipo="etiqueta")
    if datos.get("detalle"):                          # el segundo renglón (205)
        tam = max(64, min(118, alto * config.HEIGHT))
        ilustrado.texto_con_borde(capa, datos["detalle"][idioma], x * config.WIDTH, y * config.HEIGHT + 0.95 * tam, int(0.72 * tam),
                                  (255, 255, 255), grosor=7, escala=k, tipo="etiqueta")
    base = img.convert("RGBA")
    return Image.alpha_composite(base, capa if capa.size == base.size else capa.resize(base.size, Image.LANCZOS))


# ---------------------------------------------------------------- medidor: qué tan listo está el 3D

def le_falta(g: dict) -> list[str]:
    """Lo que el 3D todavía no sabe mostrar de un guion completo. Si algo le falta, ese Short sale en 2D ilustrado: el 2D sí
    lo dibuja, y una escena genérica no mostraría lo que dice la voz."""
    from . import ilustrado
    out = []
    for i, (sc, sigue) in enumerate(zip(g["scenes"], elenco(g))):
        dep = sc.get("deporte", g.get("deporte", "general"))
        quien = {k: v for k, v in sigue.items() if k in ("persona", "equipo")}
        out += [f"escena {i + 1}: {f}" for f in faltantes({**quien, **ilustrado._plan(sc, i, dep)}, dep)]
    return out


def _cola() -> list[Path]:
    from .guion import load_history
    hechos = {h["slug"] for h in load_history()}
    return [p for p in sorted(config.GUIONES.glob("*.json"))
            if json.loads(p.read_text(encoding="utf-8")).get("slug") not in hechos]


def _escenas(rutas: list[Path]):
    from . import ilustrado
    for r in rutas:
        g = json.loads(r.read_text(encoding="utf-8"))
        for i, sc in enumerate(g["scenes"]):
            dep = sc.get("deporte", g.get("deporte", "general"))
            yield g, i, sc, dep, ilustrado._plan(sc, i, dep)


def medir(rutas: list[Path]) -> dict:
    total, listas = 0, 0
    pendientes: Counter = Counter()
    por_guion, sigue = [], {}
    for g, i, sc, dep, plan in _escenas(rutas):
        total += 1
        if g["slug"] not in sigue:
            sigue[g["slug"]] = elenco(g)
        quien = {k: v for k, v in sigue[g["slug"]][i].items() if k in ("persona", "equipo")}      # el protagonista sigue de principio a fin
        f = faltantes({**quien, **plan}, dep)
        listas += not f
        pendientes.update(f)
        por_guion.append({"escena": f"{g['slug']}#{i}", "deporte": dep, "lugar": plan.get("lugar"), "falta": f})
    return {"escenas": total, "listas": listas, "porcentaje": round(100 * listas / max(1, total), 1),
            "pendientes": pendientes.most_common(), "detalle": por_guion}


# ---------------------------------------------------------------- muestras y control (corren Blender)

def _trabajos(rutas: list[Path], base: Path) -> list[dict]:
    out, sigue = [], {}
    for g, i, sc, dep, _ in _escenas(rutas):
        if g["slug"] not in sigue:
            sigue[g["slug"]] = elenco(g)
        palabras = len(sc.get("narration_es", "").split())
        plan = plan_3d(sc, i, dep, g["slug"], sigue[g["slug"]][i])
        visual = {**sc.get("visual", {}), "dibujo": plan}
        out.append({"nombre": f"{g['slug']}#{i}", "visual": visual, "deporte": deporte_de(plan, dep), "idx": i,
                    "segundos": max(3.0, palabras / 2.6 + 0.6), "salida": str(base / g["slug"] / f"{i:02d}")})
    return out


def _blender(t: dict, extra: list[str]) -> subprocess.CompletedProcess:
    from .graficos import BLENDER_PY
    cmd = [BLENDER_PY, "-m", "sports.escena3d", json.dumps(t["visual"], ensure_ascii=False), "--deporte", t["deporte"],
           "--segundos", f"{t['segundos']:.2f}", "--idx", str(t["idx"]), "--salida", t["salida"]] + extra
    return subprocess.run(cmd, cwd=str(config.ROOT), capture_output=True, text=True,
                          env={**os.environ, "ENTY_3D_LAB": "1"})


def muestra(rutas: list[Path], escala: int, muestras: int, por_escena: int, hilos: int = 3) -> list[Path]:
    """Una hoja por guion con `por_escena` cuadros de cada escena, repartidos de principio a fin: con uno solo no se ve cómo
    se mueve la escena (los fallos que vio SM el 24 dic estaban en cuadros que la hoja no enseñaba)."""
    from concurrent.futures import ThreadPoolExecutor

    from PIL import Image, ImageDraw

    from .graficos import _campo_png
    base = config.OUT / "lab3d" / "muestra"

    def una(t):
        total = int(t["segundos"] * 30)
        fs = sorted({max(1, round(total * (k + 0.5) / por_escena)) for k in range(por_escena)})
        Path(t["salida"]).mkdir(parents=True, exist_ok=True)
        campo = _campo_png(t["deporte"], False, Path(t["salida"]) / "campo.png")     # la cancha, como en el video
        r = _blender(t, ["--campo", str(campo), "--escala", str(escala), "--muestras", str(muestras),
                         "--cuadros", ",".join(map(str, fs))])
        return t, fs, [Path(t["salida"]) / f"{f:05d}.png" for f in fs], r

    hojas = {}
    with ThreadPoolExecutor(min(3, hilos)) as ex:              # tres Blender a la vez: lo lento es cargar y vestir al actor
        res = list(ex.map(una, _trabajos(rutas, base)))
    for t, fs, pngs, r in res:
        if r.returncode or not all(p.exists() for p in pngs):
            print(f"✗ {t['nombre']}: {(r.stderr or r.stdout)[-300:]}")
            continue
        for linea in r.stdout.splitlines():                    # lo que se mide con la malla del actor (MANO_TRASPASA)
            if "✗" in linea:
                print(f"✗ {t['nombre']}: {linea.strip()}")
        print(f"✓ {t['nombre']}  {t['visual']['dibujo'].get('lugar')} / {t['visual']['dibujo'].get('accion')}")
        etq = leer_etiqueta(Path(t["salida"]))
        for f, png in zip(fs, pngs):
            im = Image.open(png).convert("RGB")
            if etq:
                im = poner_etiqueta(im, etq, (f - 1) / 30).convert("RGB")
            hojas.setdefault(t["nombre"].split("#")[0], []).append((f"{t['nombre'][-30:]}  {f / 30:.1f} s", im))
    if not hojas:
        raise SystemExit("No salió ningún cuadro")
    salidas = []
    for slug, cuadros in hojas.items():
        w, h = cuadros[0][1].size
        cols = min(2 * por_escena if por_escena > 1 else 5, len(cuadros))        # dos escenas por renglón
        filas = (len(cuadros) + cols - 1) // cols
        hoja = Image.new("RGB", (cols * w, filas * (h + 28)), (20, 20, 24))
        d = ImageDraw.Draw(hoja)
        for k, (n, im) in enumerate(cuadros):
            x, y = (k % cols) * w, (k // cols) * (h + 28)
            hoja.paste(im.resize((w, h)), (x, y + 28))
            d.text((x + 6, y + 8), n, fill=(240, 240, 240))
        salidas.append(base / f"hoja-{slug}.jpg")
        hoja.save(salidas[-1], quality=88)
    return salidas


def revisar(rutas: list[Path], hilos: int) -> int:
    from concurrent.futures import ThreadPoolExecutor
    base = config.OUT / "lab3d" / "calidad"
    trabajos = _trabajos(rutas, base)

    def una(t):
        r = _blender(t, ["--revisar"])
        rep = Path(t["salida"]) / "calidad.json"
        if r.returncode or not rep.exists():
            return t["nombre"], None, (r.stderr or r.stdout)[-300:]
        informe = json.loads(rep.read_text(encoding="utf-8"))
        del_rotulo = errores_del_rotulo(t["visual"].get("dibujo") or {})      # lo que se mide sin abrir Blender
        informe["errores"] = del_rotulo + informe["errores"]
        informe["total"] += len(del_rotulo)
        return t["nombre"], informe, ""

    with ThreadPoolExecutor(hilos) as ex:
        res = list(ex.map(una, trabajos))
    malos = 0
    for n, rep, err in res:
        if rep is None:
            malos += 1
            print(f"✗ {n}: Blender falló: {err}")
        elif rep["total"]:
            malos += 1
            print(f"✗ {n}: {rep['total']} errores")
            for e in rep["errores"][:6]:
                print(f"    {e['regla']}: {e['a']} {e['b']} (cuadros {e['desde']}-{e['hasta']}: {e['hondura']:.2f})")
        else:
            print(f"✓ {n}")
    print(f"\nEscenas del laboratorio revisadas: {len(res)} · con errores: {malos}")
    return malos


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.lab3d")
    ap.add_argument("guiones", nargs="*")
    ap.add_argument("--cola", action="store_true", help="los guiones que siguen en cola")
    ap.add_argument("--muestra", action="store_true", help="una hoja por guion con varios cuadros de cada escena (renderiza)")
    ap.add_argument("--revisar", action="store_true", help="control 3D de las escenas del laboratorio")
    ap.add_argument("--escala", type=int, default=40)
    ap.add_argument("--muestras", type=int, default=8)
    ap.add_argument("--por-escena", type=int, default=4, help="cuadros de cada escena en la hoja de muestra")
    ap.add_argument("--hilos", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--json", help="guarda el medidor completo aquí")
    a = ap.parse_args()
    rutas = [Path(x) for x in a.guiones] + (_cola() if a.cola else [])
    if not rutas:
        ap.error("di qué guiones (o --cola)")
    if a.muestra:
        for h in muestra(rutas, a.escala, a.muestras, max(1, a.por_escena), a.hilos):
            print(f"Hoja: {h}")
        return
    if a.revisar:
        sys.exit(1 if revisar(rutas, a.hilos) else 0)
    m = medir(rutas)
    print(f"Escenas: {m['escenas']} · el 3D ya muestra lo mismo que el 2D en {m['listas']} ({m['porcentaje']}%)")
    print("Lo que falta, de lo que más escenas destraba a lo que menos:")
    for k, n in m["pendientes"]:
        print(f"  {n:4d}  {k}")
    if a.json:
        Path(a.json).write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
