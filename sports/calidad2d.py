"""Control de calidad del 2D ilustrado (Shorts de Enty Sports), sin armar el video (segundos, no minutos).

  python -m sports.calidad2d guiones-sports/005-*.json    revisa cada escena de un guion (ES y EN)
  python -m sports.calidad2d --matriz                      todos los deportes × tipos de escena (prueba de PR)
  python -m sports.calidad2d --cola                        los guiones que siguen en cola

Dibuja cada escena en varios momentos, con sus subtítulos, y mide las reglas 2D de CALIDAD.md: textos cortados en
la orilla, subtítulos encima de un número o título, números en la zona que tapa YouTube, siglas sueltas, escenas
vacías, escenas que truenan, un protagonista que cambia de cara entre escenas, una pelota de
otro color del que dice la voz, un protagonista que se sale del cuadro, banderas que no se saben dibujar y escenas de un
guion sin `dibujo`, y personas, uniformes o lugares reales sin ficha o que la voz nombra y no se dibujan. Si el guion
trae variantes del laboratorio de arranque (sports/laboratorio.py), revisa también cómo queda el Short con cada una y
avisa de la que está mal escrita. Sale con código 1 si hay errores. Nunca detiene ni retrasa una publicación.
"""
from __future__ import annotations

import argparse
import inspect
import json
import re
import sys
import traceback
from pathlib import Path

from PIL import ImageStat

from . import config, ilustrado, reales, sedes, trofeos, utiles
from .calidad import DEPORTES

W, H = ilustrado.W, ilustrado.H
ORILLA = 24                 # px que deben quedar libres a cada lado
MARCA = (config.MARCA_X, config.MARCA_Y, config.MARCA_X + config.MARCA_ANCHO, config.MARCA_Y + config.MARCA_ANCHO)
ZONA_UI = H * 0.80          # abajo de aquí YouTube pone título, canal y botones
PALABRAS = set(ilustrado.UNIDADES.values()) | set(ilustrado.EN) | set(ilustrado.EN.values()) | {
    "GOL", "MES", "VEZ", "DÍA", "OLÍMPICO", "TOP", "FIFA"}
TIPOS = [
    {"tipo": "pregunta"},
    {"tipo": "numero", "valor": "1970", "unidad": ""},
    {"tipo": "numero", "valor": "42", "unidad": "km"},
    {"tipo": "numero", "valor": "MEX"},
    {"tipo": "icono"},
    {"tipo": "icono", "objeto": "trofeo"},
    {"tipo": "comparacion", "items": [{"etiqueta": "12", "valor": "12"}, {"etiqueta": "20", "valor": "20"}],
     "unidad": "m"},
    {"tipo": "marcador", "local": "BRA", "visitante": "ITA", "goles_local": 4, "goles_visitante": 1},
    {"tipo": "linea_tiempo", "anios": [1930, 1970]},
    {"tipo": "cierre"},
]
FRASE = "En mil novecientos setenta, millones de personas vieron por primera vez el Mundial a colores en su casa."


def _choca(a, b) -> float:
    """Cuánto se enciman dos cajas, como fracción de la más chica."""
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    menor = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])) or 1
    return w * h / menor


COLOR_DICHO = re.compile(r"pelotas?\s+(?:de\s+tenis\s+)?(blanc|negr|amarill)[oa]s?", re.I)
COLOR_OBJETO = {"pelota_tenis": "amarill", "pelota_tenis_blanca": "blanc", "pelota_tenis_negra": "negr"}


# trofeos con forma propia: con la copa dorada la imagen contradice a la voz (revisión del 21 dic)
TROFEO_DICHO = {r"Copa Stanley|Stanley Cup": "copa_hockey", r"Lombardi|Super Bowl": "trofeo_americano",
                # con forma real desde el 26 dic
                r"Copa del Mundo|World Cup trophy|copa del Mundial": "copa_mundial", r"Jules Rimet": "jules_rimet",
                r"Bota de Oro|Golden (Shoe|Boot)": "bota_oro", r"Cy Young": "placa_pitcher",
                r"Jarra de Clarete|Claret Jug": "jarra_clarete", r"Larry O.Brien": "trofeo_nba"}
# lo que la voz nombra y tiene dibujo propio (revisión del 23 dic): patrón → (cómo se pide, si el plan ya lo trae)
VOZ_PIDE = [
    (r"garrocha", "atletismo", "`objeto: garrocha`", lambda p: p.get("objeto") == "garrocha"),
    (r"en la arena|voleibol de playa", "voleibol", "`lugar: playa`", lambda p: p.get("lugar") == "playa"),
    # revisión del 24 dic: «viste de lunares» con el líder de amarillo y «raquetas» sin ninguna raqueta
    (r"raquet", "tenis", "`objeto: raqueta`", lambda p: p.get("objeto") == "raqueta"),
    (r"\blunares", "ciclismo", "`camiseta: lunares`", lambda p: "lunares" in (p.get("camiseta"), str(p.get("objeto")).split("_")[-1])),
    # revisión del 27 dic, en la cola: las banderitas no salían en ninguna escena y todos nadaban crol
    (r"\bbanderitas", "natacion", "`banderitas: true` en `alberca` u `objeto: banderitas`", lambda p: p.get("banderitas") or p.get("objeto") == "banderitas"),
    (r"nad\w+ de espalda", "natacion", "`estilo: espalda`", lambda p: p.get("lugar") != "alberca" or p.get("estilo") == "espalda"),
    # revisión del 28 dic: la voz decía «sin red» y se veía el aro con red; en la cola, 092 y 079
    (r"\bsin red\b", "basquet", "`lugar: objeto` con `objeto: canasta_sin_red`", lambda p: p.get("objeto") == "canasta_sin_red"),
    (r"durazno|canastas? con fondo|tenía fondo", "basquet", "`objeto: canasta_duraznos`", lambda p: p.get("objeto") == "canasta_duraznos"),
    # revisión del 31 dic: el keirin y las bicis de pista salían en una carretera de campo
    (r"vel[oó]dromo|keirin", "ciclismo", "`velodromo: true` en `carretera` (en todas las escenas de la pista)", lambda p: p.get("lugar") != "carretera" or p.get("velodromo")),
    (r"bajo los ojos", "americano", "`pintura_ojos: true`", lambda p: bool(p.get("pintura_ojos"))),
    # revisión del 29 dic: la media luna, el foso y el pelotón que la voz explica nunca salieron en pantalla
    (r"media luna", "futbol", "`porteria: true` con `area: media_luna`", lambda p: p.get("lugar") != "estadio" or (p.get("porteria") and p.get("area") == "media_luna")),
    (r"punto penal", "futbol", "`porteria: true` (con `area: sin_punto` si todavía no existía)", lambda p: p.get("lugar") != "estadio" or p.get("porteria")),
    (r"foso con agua|salta\w* el (agua|charco)|\bla ría\b", "atletismo", "`foso: true` en `pista`", lambda p: p.get("foso")),
    (r"pelotón|(tan|muy) pegados", "ciclismo", "`peloton: true` en `carretera`", lambda p: p.get("peloton")),
    (r"\b(maroma|voltereta)", "futbol", "`accion: maroma` en `estadio`", lambda p: p.get("lugar") != "estadio" or p.get("accion") == "maroma"),
    (r"\bmoto\b", "ciclismo", "`lugar: carretera` con `moto: true`", lambda p: bool(p.get("moto"))),
]
# aquello de lo que trata el Short: con que una escena lo enseñe basta, pero alguna tiene que enseñarlo (revisión del 1
# ene: las uñas pintadas, la manta plateada, la clavada y el líbero dieron título a un Short y no salieron nunca)


def _obj(*nombres):
    return lambda p: p.get("objeto") in nombres


TEMAS = [
    (r"bolsita blanca|\bbrea\b", "beisbol", "`objeto: bolsa_brea`", _obj("bolsa_brea")),
    (r"\b(dos|ambos) gorros", "natacion", "`objeto: gorros_natacion`", _obj("gorros_natacion")),
    (r"\bun dedo\b", "voleibol", "`objeto: sena_uno`", _obj("sena_uno")),
    (r"\bdos dedos\b", "voleibol", "`objeto: sena_dos`", _obj("sena_dos")),
    (r"\buñas\b", "beisbol", "`objeto: mano_unas`", _obj("mano_unas")),
    (r"rojo, blanco y azul", "basquet", "`objeto: balon_tricolor`", _obj("balon_tricolor")),
    (r"\blatas?\b", "tenis", "`objeto: lata_pelotas`", _obj("lata_pelotas")),
    (r"(máscara|careta) (del|de) (cátcher|receptor|esgrima)", "beisbol", "`objeto: mascara_catcher`", _obj("mascara_catcher")),
    (r"\b(bates?|metal)\b.*\b(madera|aluminio)\b", "beisbol", "`objeto: bate` o `bates_madera_aluminio`", _obj("bate", "bates_madera_aluminio")),
    (r"\bguantes\b", "futbol", "`objeto: guantes_portero`", _obj("guantes_portero")),
    (r"\btacos\b", "futbol", "`objeto: zapato_tacos`", _obj("zapato_tacos")),
    (r"(tarjeta|segunda|sacan|saca) amarilla", "futbol", "`objeto: tarjeta_amarilla`", _obj("tarjeta_amarilla")),
    (r"\bpalos? (de hockey|curv\w+)|dobl\w+ el palo", "hockey", "`objeto: palo_hockey`", _obj("palo_hockey")),
    (r"línea azul", "atletismo", "`linea: azul` en `pista`", lambda p: p.get("lugar") == "pista" and p.get("linea") == "azul"),
    (r"(manta|cobija)s? (platead|de alumin|metálic)", "atletismo", "`manta: true`", lambda p: bool(p.get("manta"))),
    (r"\bclav(ar|aba|aban|an|ó|ada|adas)\b", "basquet", "`accion: clavar` en `gimnasio`", lambda p: p.get("lugar") == "gimnasio" and p.get("accion") == "clavar"),
    (r"\blíbero", "voleibol", "`accion: festejar`, `grupo: 3` y `libero: true` en `gimnasio`", lambda p: bool(p.get("libero")) and p.get("accion") == "festejar"),
    (r"árbitro[^.?!]*(brazo|dedos|mano)", "futbol", "`arbitro: true` con `accion: senalar` en `estadio`", lambda p: p.get("lugar") == "estadio" and p.get("accion") == "senalar" and bool(p.get("arbitro"))),
    (r"(una|dos|tres|cuatro|cinco) estrellas", "futbol", "un `equipo` u `objeto: playera_XXX` cuya ficha lleve `estrellas`",
     lambda p: any(reales.equipos().get(k, {}).get("estrellas") for k in (str(p.get("equipo")), str(p.get("objeto"))[8:]))),
    (r"antes (eran|eran todas|fueron) verdes", "tenis", "`superficie: dura_verde`", lambda p: p.get("superficie") == "dura_verde"),
]
# el dibujo hace otra cosa que la voz (revisión del 25 dic): un pitcher bateando, un pase pateado
QUIETO = ("lanzar", "presentar", "festejar", "senalar")
VOZ_LANZA = [("beisbol", "diamante", r"\bpitcher|\blanzador|\blanz(a|ó|an|aba|ar|ará)\b"),
             ("americano", "estadio", r"\bpases?\b|\blanz\w+")]
LUGARES_VOZ = ("alberca", "pregunta", "pista", "gimnasio", "objeto", "taller", "carretera", "tenis", "estadio")
OBJETOS = set(re.findall(r'"([a-z_]+)"', inspect.getsource(ilustrado.objeto))) | trofeos.OBJETOS | utiles.OBJETOS   # los que se saben dibujar
# lugares donde se ve de cerca a una persona: si la voz la nombra, tiene que ser ella
CON_PERSONA = ("estadio", "diamante", "hielo", "carretera", "pista", "tenis", "golf", "gimnasio", "alberca", "playa",
               "pregunta", "taller", "bandera", "imprenta")


def revisar_escena(nombre: str, plan: dict, frase: str, dur: float, idx: int, idioma: str,
                   semilla: int | None = None, prota: int | None = None, rostros: dict | None = None) -> list[dict]:
    """`rostros` junta los rasgos del protagonista de cada escena de un guion (para PROTAGONISTA_CAMBIA)."""
    errores: list[dict] = []
    dichos = {m.group(1).lower() for m in COLOR_DICHO.finditer(frase)} if idioma == "es" else set()

    def err(regla, detalle, t):
        if not any(e["regla"] == regla and e["detalle"] == detalle for e in errores):
            errores.append({"escena": nombre, "idioma": idioma, "regla": regla, "detalle": detalle, "segundo": round(t, 2)})

    for dicho, bueno in TROFEO_DICHO.items():
        if re.search(dicho, frase, re.I) and plan.get("objeto") == "trofeo":
            err("TROFEO_CONTRADICE", f"la voz habla de otro trofeo y se dibuja la copa dorada: usa `{bueno}`", 0)
    cifra = plan.get("cifra") or {}
    if cifra.get("valor") and not cifra.get("etiqueta"):
        err("CIFRA_SIN_PALABRA", f"«{cifra['valor']}» sale sin la palabra que dice qué cuenta: pon `etiqueta`", 0)
    for etq in [str((plan.get("cifra") or {}).get(k, "")) for k in ("valor", "etiqueta")]:
        if re.fullmatch(r"[A-Z]{2,4}", etq) and etq not in PALABRAS:
            err("SIGLA_SUELTA", f"«{etq}» en la cifra: usa la bandera o la palabra completa", 0)
    for eq in (plan.get("marcador") or [])[:2]:
        if re.fullmatch(r"[A-Z]{2,4}", str(eq)) and eq not in ilustrado.BANDERAS:
            err("SIGLA_SUELTA", f"«{eq}» en el marcador: sin bandera dibujada va el nombre completo", 0)
    # lo que la voz dice que se ve y el dibujo contradice (revisión del 22 dic)
    if re.search(r"descalz|sin zapatos|barefoot|without shoes", frase, re.I) and not plan.get("descalzo"):
        err("VOZ_SIN_DIBUJO", "la voz dice descalzo y el corredor sale con tenis: pon `descalzo: true`", 0)
    dep = plan.get("_deporte", "")
    if plan.get("lugar") in LUGARES_VOZ:
        for patron, deporte, pide, cumple in VOZ_PIDE:
            if plan.get("lugar") == "pregunta" and "objeto:" not in pide:
                continue                       # en la pregunta solo se puede cambiar el objeto
            if idioma == "es" and dep == deporte and re.search(patron, frase, re.I) and not cumple(plan):
                err("VOZ_SIN_DIBUJO", f"la voz dice «{re.search(patron, frase, re.I).group(0)}» y no se dibuja: pon {pide}", 0)
    for deporte, lugar, patron in VOZ_LANZA:
        if idioma == "es" and dep == deporte and plan.get("lugar") == lugar and plan.get("accion") not in QUIETO \
                and re.search(patron, frase, re.I):
            err("ACCION_CONTRADICE", "la voz habla de lanzar y el dibujo batea o patea: pon `accion: lanzar`", 0)
    obj = str(plan.get("objeto", ""))
    if obj and not obj.startswith(("bandera_", "pelota_tenis", "playera_")) and obj not in OBJETOS:
        err("OBJETO_SIN_DIBUJO", f"«{obj}» no está en la lista de objetos: no se dibujaría nada", 0)
    errores += _fichas(nombre, plan, frase, idioma)
    paises = [str(plan.get("pais", "")).upper()] if plan.get("lugar") == "bandera" else []
    if obj.startswith("bandera_"):
        paises.append(obj.split("_", 1)[1].upper())
    for pais in paises:
        if pais not in ilustrado.BANDERAS:
            err("BANDERA_EN_BLANCO", f"la bandera de «{pais}» no está dibujada: saldría una tela blanca", 0)
    estadio_ajeno = plan.get("lugar") == "estadio" and dep not in ("futbol", "americano")   # americano usa la cancha
    if dep and dep != "futbol" and (estadio_ajeno or obj in ("balon", "balon_clasico", "futbol")):
        err("OTRO_DEPORTE", f"{dep} dibujado con {'el estadio' if plan.get('lugar') == 'estadio' else 'el balón'} de fútbol", 0)
    if dep in ("atletismo", "natacion", "ciclismo") and (obj.startswith("balon") or obj.startswith("pelota")):
        err("OTRO_DEPORTE", f"{dep} con {obj}: aquí va medalla o el objeto del deporte", 0)
    habla = max(0.5, dur - config.SCENE_PAD_S)
    momentos = sorted({min(dur - 0.05, x) for x in (1.0, dur * 0.35, dur * 0.6, dur * 0.85, habla - 0.1)})
    semilla_t = 11 + idx * 7 if semilla is None else semilla
    try:                                   # el primer cuadro, cuando todo entra desde tamaño cero (27 dic: 044 y 068)
        ilustrado.dibujar_escena(plan, 0.0, dur, idx, semilla_t, idioma, prota=prota)
    except Exception:
        err("ESCENA_FALLA", traceback.format_exc(limit=2).strip().splitlines()[-1][:160], 0)
    for t in momentos:
        ilustrado.CAJAS = []
        try:
            img = ilustrado.dibujar_escena(plan, t, dur, idx, semilla_t, idioma,
                                           prota=prota)
            ilustrado.subtitulos(img, frase, t, habla)
        except Exception:
            err("ESCENA_FALLA", traceback.format_exc(limit=2).strip().splitlines()[-1][:160], t)
            break
        finally:
            cajas, ilustrado.CAJAS = ilustrado.CAJAS, None
        if max(ImageStat.Stat(img.convert("L")).stddev) < 6:
            err("ESCENA_VACIA", "el cuadro es casi de un solo color", t)
        caras = [c for c in cajas if c[4] == "cabeza"]
        pelos = [c for c in cajas if c[4] == "pelo"]
        for c in cajas:
            if c[4] == "nube" and _choca(c, MARCA) > 0:
                err("MARCA_SOBRE_NUBE", "una nube blanca pasa detrás de la marca de agua y no se lee", t)
            if c[4] == "torre" and _choca(c, MARCA) > 0:
                err("MARCA_SOBRE_TORRE", "una torre de luz pasa detrás de la marca de agua", t)
            if c[4] == "protagonista" and rostros is not None:
                rostros.setdefault(c[5], set()).add(idx)
            if c[4] == "protagonista" and (c[0] < 0 or c[2] > W):
                err("PROTAGONISTA_FUERA", f"el protagonista se sale del cuadro ({c[0]:.0f}..{c[2]:.0f})", t)
            if c[4] == "objeto" and dichos and c[5] in COLOR_OBJETO and COLOR_OBJETO[c[5]] not in dichos:
                err("COLOR_CONTRADICE", f"la voz dice pelota {'/'.join(sorted(dichos))}… y se dibuja {c[5]}", t)
        cajas = [c for c in cajas if c[4] not in ("cabeza", "protagonista", "objeto", "nube", "pelo", "torre")]
        for c in cajas:
            if c[4] in ("cifra", "etiqueta", "titulo") and any(_choca(c, k) > 0.05 for k in caras):
                err("TEXTO_TAPA_CARA", f"{c[4]} «{c[5]}» encima de la cara de un personaje", t)
            elif c[4] in ("cifra", "etiqueta", "titulo") and any(_choca(c, k) > 0.05 for k in pelos):
                err("TEXTO_TAPA_PELO", f"{c[4]} «{c[5]}» encima del pelo o el casco de un personaje", t)
        for c in cajas:
            x0, y0, x1, y1, tipo, txt = c
            if x0 < ORILLA or x1 > W - ORILLA or y0 < 0 or y1 > H:
                err("TEXTO_CORTADO", f"{tipo} «{txt}» sale del cuadro ({x0:.0f}..{x1:.0f}, {y0:.0f}..{y1:.0f})", t)
            if tipo in ("cifra", "etiqueta", "titulo", "marcador") and y1 > ZONA_UI:
                err("TEXTO_EN_ZONA_UI", f"{tipo} «{txt}» abajo, donde lo tapa YouTube (y={y1:.0f})", t)
        subt = [c for c in cajas if c[4] == "subt"]
        otros = [c for c in cajas if c[4] != "subt"]
        for s in subt:
            for o in otros:
                if _choca(s, o) > 0.08:
                    err("SUBTITULO_TAPA_TEXTO", f"subtítulo «{s[5]}» encima de {o[4]} «{o[5]}»", t)
        for i, a in enumerate(otros):
            for b in otros[i + 1:]:
                if _choca(a, b) > 0.15 and {a[4], b[4]} != {"marcador"} and "marcador" not in (a[4], b[4]):
                    err("TEXTOS_ENCIMADOS", f"{a[4]} «{a[5]}» y {b[4]} «{b[5]}»", t)
    return errores


def _fichas(nombre: str, plan: dict, frase: str, idioma: str) -> list[dict]:
    """Personas, uniformes y lugares reales: que existan sus fichas y que se vea a quien la voz nombra (SM, 26 dic)."""
    malas = []
    for campo, lista, donde in (("persona", reales.personas(), "reparto.json"), ("acompana", reales.personas(), "reparto.json"),
                                ("equipo", reales.equipos(), "reparto.json"), ("rival", reales.equipos(), "reparto.json"),
                                ("sede", sedes.sedes(), "sedes.json")):
        v = plan.get(campo)
        if isinstance(v, str) and v and v not in lista:
            malas.append(("FICHA_DESCONOCIDA", f"`{campo}: {v}` no está en data/sports/{donde}: saldría un personaje o lugar genérico"))
    obj = str(plan.get("objeto", ""))
    if obj.startswith("playera_") and obj.split("_", 1)[1] not in reales.equipos():
        malas.append(("FICHA_DESCONOCIDA", f"«{obj}»: ese equipo no está en data/sports/reparto.json"))
    sede = sedes.sedes().get(plan.get("sede") or "")
    if sede and sede["lugar"] != plan.get("lugar"):
        malas.append(("SEDE_CONTRADICE", f"`sede: {plan['sede']}` es para `lugar: {sede['lugar']}` y la escena pide {plan.get('lugar')}"))
    if idioma == "es" and plan.get("lugar") in CON_PERSONA:
        nombradas = reales.nombrados(frase)
        if nombradas and not {plan.get("persona"), plan.get("acompana")} & set(nombradas):
            malas.append(("PERSONA_SIN_DIBUJO", f"la voz nombra a {', '.join(nombradas)} y se dibuja a otro: pon `persona` o `acompana`"))
    return [{"escena": nombre, "idioma": idioma, "regla": r, "detalle": d, "segundo": 0} for r, d in malas]


def _escenas_guion(g: dict, nombre: str, solo: set | None = None) -> list[tuple]:
    """Las escenas de un guion listas para `revisar_escena` (`solo`: nada más esas, por número desde 0)."""
    out, todos = [], ilustrado.planes(g)
    for i, sc in enumerate(g["scenes"]):
        if solo is not None and i not in solo:
            continue
        sem, prota = ilustrado.semillas(g.get("slug", "x"), i)     # las mismas que usa render_video
        for idioma in ("es", "en"):
            frase = sc.get(f"narration_{idioma}", "")
            dur = max(2.5, len(frase.split()) * 0.36 + config.SCENE_PAD_S)
            out.append((f"{nombre}#{i}", todos[i], frase, dur, i, idioma,
                        sem, prota))
    return out


def _de_todo_el_guion(g: dict, nombre: str, rostros: dict) -> list[dict]:
    """Lo que se mide con todas las escenas juntas: el lugar real que la voz nombra y que el protagonista no cambie."""
    errores, todos = [], ilustrado.planes(g)
    for juntas in sedes.nombradas(" ".join(sc.get("narration_es", "") for sc in g["scenes"])):
        if not {p.get("sede") for p in todos} & set(juntas):
            errores.append({"escena": nombre, "idioma": "es", "regla": "SEDE_SIN_DIBUJO", "segundo": 0,
                            "detalle": f"la voz nombra un lugar con ficha y ninguna escena lo dibuja: pon `sede: {juntas[0]}`"})
    # una jugada con nombre propio se tiene que ver en alguna escena (30 dic: la rabona era una patada cualquiera)
    dicho = " ".join(sc.get("narration_es", "") for sc in g["scenes"])
    for accion, patron in ilustrado.JUGADAS.items() if g.get("deporte", "futbol") == "futbol" else ():
        if re.search(patron, dicho, re.I) and accion not in {p.get("accion") for p in todos}:
            errores.append({"escena": nombre, "idioma": "es", "regla": "JUGADA_SIN_DIBUJO", "segundo": 0,
                            "detalle": f"el Short habla de esta jugada y ninguna escena la enseña: pon `accion: {accion}` en `estadio`"})
    for patron, deporte, pide, cumple in TEMAS:
        m = re.search(patron, dicho, re.I) if g.get("deporte", "futbol") == deporte else None
        if m and not any(cumple(p) for p in todos):
            errores.append({"escena": nombre, "idioma": "es", "regla": "TEMA_SIN_DIBUJO", "segundo": 0,
                            "detalle": f"el Short habla de «{m.group(0)}» y ninguna escena lo enseña: pon {pide}"})
    if len(rostros) > 1:
        detalle = "; ".join(f"escenas {sorted(v)}: {k}" for k, v in rostros.items())
        errores.append({"escena": nombre, "idioma": "es", "regla": "PROTAGONISTA_CAMBIA",
                        "detalle": f"el protagonista cambia de cara entre escenas ({detalle})", "segundo": 0})
    return errores


def _revisar_variante(g: dict, pid: str, nombre: str, rostros: dict, del_guion: list[dict]) -> list[dict]:
    """Cómo queda el Short con una variante del laboratorio de arranque (sports/laboratorio.py): las escenas que la
    variante cambia se revisan como las demás, y lo que se mide con todo el guion se vuelve a medir. Una variante mal
    escrita no sale (ese Short va como está escrito y la prueba pierde un video): se avisa con VARIANTE_MAL."""
    from . import laboratorio

    nombre = f"{nombre}+{pid}"
    malos = laboratorio.errores_variante(g, pid)
    if malos:
        return [{"escena": nombre, "idioma": "es", "regla": "VARIANTE_MAL", "segundo": 0,
                 "detalle": "; ".join(malos) + " (así no sale: ese Short va como está escrito)"}]
    v = laboratorio.aplicar(g, pid)
    antes, ahora = ilustrado.planes(g), ilustrado.planes(v)
    cambia = {i for i in range(len(ahora)) if antes[i] != ahora[i] or g["scenes"][i] != v["scenes"][i]}
    caras = {k: e - cambia for k, e in rostros.items() if e - cambia}     # las de las escenas que no cambian
    errores = []
    for e in _escenas_guion(v, nombre, cambia):
        errores += revisar_escena(*e, rostros=caras)
    ya = {(e["regla"], e["detalle"]) for e in del_guion}                  # lo que ya se dijo del guion no se repite
    return errores + [e for e in _de_todo_el_guion(v, nombre, caras) if (e["regla"], e["detalle"]) not in ya]


def revisar_guion(ruta: Path) -> list[dict]:
    """Todas las escenas de un guion y, además, que el protagonista sea el mismo en todas. Si el guion trae variantes
    del laboratorio de arranque, también cómo queda el Short con cada una."""
    rostros: dict = {}
    errores = []
    g = json.loads(ruta.read_text(encoding="utf-8"))
    nombre = g.get("slug", ruta.stem)
    for i, sc in enumerate(g["scenes"]):   # obligatorio desde el 19 dic: sin él la escena sale genérica
        if not sc.get("dibujo"):
            errores.append({"escena": f"{nombre}#{i}", "idioma": "es", "regla": "ESCENA_SIN_DIBUJO",
                            "detalle": "la escena no trae `dibujo`: se arma uno genérico que no muestra lo que dice la voz",
                            "segundo": 0})
    for e in _escenas_guion(g, nombre):
        errores += revisar_escena(*e, rostros=rostros)
    errores += _de_todo_el_guion(g, nombre, rostros)
    variantes = g.get("variantes")
    for pid in variantes if isinstance(variantes, dict) else ():
        errores += _revisar_variante(g, pid, nombre, rostros, errores)
    return errores


def revisar_largo(ruta: Path) -> list[dict]:
    """Marcadores de los largos (3D): un país va con su bandera y un club con su nombre completo, nunca una sigla."""
    from . import largo
    ep, out = largo.load(ruta), []
    for i, sc in enumerate(largo.escenas(ep)):
        v = sc.get("visual") or {}
        for eq in (v.get("local"), v.get("visitante")) if v.get("tipo") == "marcador" else ():
            if re.fullmatch(r"[A-Z]{2,4}", str(eq)) and not (config.ASSETS / "banderas" / f"{eq}.png").exists():
                out.append({"escena": f"{ep['slug']}#{i}", "idioma": "es", "regla": "SIGLA_SUELTA", "segundo": 0,
                            "detalle": f"«{eq}» en el marcador: usa el nombre completo del club o un país con bandera"})
    return out


def _matriz() -> list[tuple]:
    out = []
    for d in DEPORTES:
        for lugar in ("diamante", "estadio", "pista"):
            if {"diamante": "beisbol", "estadio": "americano", "pista": "atletismo"}[lugar] == d:
                for accion, extra in (("lanzar", {}), ("festejar", {"grupo": 3})):
                    out += [(f"{d}/{accion}", {"lugar": lugar, "accion": accion, "_deporte": d, **extra,
                                               "cifra": {"valor": "42", "etiqueta": "METROS"}}, FRASE, 5.0, 1, i)
                            for i in ("es", "en")]
        for k, v in enumerate(TIPOS):
            for idioma in ("es", "en"):
                out.append((f"{d}/{v['tipo']}{k}", {**ilustrado._plan({"visual": v}, k, d), "_deporte": d}, FRASE, 5.0, k,
                            idioma))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(prog="sports.calidad2d")
    ap.add_argument("guiones", nargs="*")
    ap.add_argument("--matriz", action="store_true")
    ap.add_argument("--cola", action="store_true")
    a = ap.parse_args()
    escenas = _matriz() if a.matriz else []
    rutas = [Path(x) for x in a.guiones]
    largos = [r for r in rutas if r.resolve().parent.name == "largos-sports"]
    rutas = [r for r in rutas if r not in largos]
    if a.cola:
        from .guion import load_history
        hechos = {h["slug"] for h in load_history()}
        rutas += [p for p in sorted(config.GUIONES.glob("*.json"))
                  if json.loads(p.read_text(encoding="utf-8")).get("slug") not in hechos]
        from . import largo
        hechos = {h["slug"] for h in largo.load_history()}
        largos += [p for p in sorted(largo.LARGOS.glob("*.json")) if largo.load(p).get("slug") not in hechos]
    errores = [{"escena": "fichas", "idioma": "es", "regla": "FICHA_MAL", "detalle": d, "segundo": 0}
               for d in reales.validar() + sedes.validar()]
    errores += [e for r in largos for e in revisar_largo(r)]
    for e in escenas:
        errores += revisar_escena(*e)
    for r in rutas:
        errores += revisar_guion(r)
    total = len(escenas) + sum(len(json.loads(r.read_text(encoding="utf-8"))["scenes"]) * 2 for r in rutas)
    variantes = sum(len(json.loads(r.read_text(encoding="utf-8")).get("variantes") or ()) for r in rutas)
    for e in errores:
        print(f"✗ {e['escena']} [{e['idioma']}] {e['regla']}: {e['detalle']} (segundo {e['segundo']})")
    print(f"\nEscenas 2D revisadas: {total} (ES y EN) · variantes del laboratorio: {variantes} · errores: {len(errores)}")
    base = config.OUT / "calidad"
    base.mkdir(parents=True, exist_ok=True)
    (base / "resumen2d.json").write_text(json.dumps(errores, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
