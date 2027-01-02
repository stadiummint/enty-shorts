"""Control de calidad de Enty Stories: mide en cada escena de los Shorts y de los cuentos de los largos, sin renderizar,
los errores de composición que ya se vieron en un video (catálogo en CALIDAD.md).

    python -m enty.calidad --cola        # cuentos y largos que todavía no se publican
    python -m enty.calidad --todos       # todos los cuentos de cuentos/ y los largos en cola
    python -m enty.calidad cuentos/015-*.json

Sale con código 1 si encuentra algún error. Nunca detiene una publicación: se corre en los pull requests y en la
revisión diaria para corregir el código de los siguientes videos.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

from . import config, estudio
from .animate import BASE_HEIGHT, FLYERS, LUGARES_OBJETO, caja_objeto, colocar, colocar_objetos, en_suelo, franja_suelo, tapa_cara
from .cast import OJOS_CERRADOS
from .render import MARCA_ANCHO, MARCA_X, MARCA_Y

ORILLA = 20                         # px mínimos entre un personaje y la orilla del cuadro
TAPA_CARA = 0.05                    # parte de una cara que puede quedar detrás de un objeto
OBJETO_ENCIMADO = 0.35              # parte del ancho de un objeto del suelo que puede quedar sobre otro

# Lo que la voz dice que se ve y el dibujo tiene que mostrar (revisión del 22 dic: el arcoíris de «El regalo de Nubi»,
# el castillo de «Lumi y los celos» y la catarina de «El bichito de la hoja» no aparecían).
VOZ_OBJETO = {r"\bcatarina": "catarina", r"\bcastillo": "castillo", r"\b(rana|ranita)s?\b": "rana",
              # revisión del 25 dic: la concha que camina no tenía cangrejo y la flor «sin color» salía rosa y derecha
              r"cangrej\w+ (tímido|asom\w+|sali\w*|camin\w+)|concha[^.!?]*\b(camin\w+|se movi\w+)": "cangrejo",
              r"flor\w*[^.!?]* (se puso|está|estaba) (tristona|marchita)|agachadita y sin color": "flor_marchita",
              r"mitad para cada": "media_fresa", r"cometa sin cola": "cometa_sin_cola",
              # revisión del 26 dic: Tito mordía la manzana y seguía entera; la flor «a punto de despertar» ya estaba abierta
              r"mordi(ó|eron) (la|una|su) manzana|manzana[^.!?]*\bmordid[ao]": "manzana_mordida",
              r"flor\w*[^.!?]* (a punto de (despertar|abrir)|todavía cerrada|sigue cerrada)|botón de (la )?flor": "flor_cerrada"}
# Lo que la voz dice que se hundió va en el `fondo` del estanque, no en el pasto ni flotando (26 dic)
VOZ_HUNDE = r"\b(piedra|concha|semilla|manzana|pelota)\b[^.?]*\bse (hunde|hundió)\b"
# Una sombra que alguien ve en la pared (revisión del 25 dic, «Sombras en la cueva»): va dibujada
VOZ_SOMBRA = r"\bsombra (gigante|enorme|grande)|propia sombra|a las sombras|en la pared\b"
# La hojita de Enty se ve caída cuando la voz lo dice (27 dic, «El achís de Enty»)
# «Su hojita se cayó» y las escenas que siguen, hasta que se levanta (30 dic, «La hojita caída de Enty»)
VOZ_HOJITA = r"\b(su|la) hojita[^.,!?]*\b(ca[ií]d(a|ita)|se (le )?cay[óo])\b|se le cay[óo] la hojita"
# Tito metido en su concha (29 dic, «Kiki camina como Tito»): «escondió la cabecita» y la cabeza seguía de fuera
# y el que habla «desde su casita» (1 ene, «Tito no quiere despertar»: lo decía con la cabeza de fuera)
VOZ_ESCONDIDO = r"tito[^.!?]*(escond\w+ (la|su) cabe|se meti\w+[^.!?]*(casita|concha))|\bdesde (dentro de |adentro de )?su (casita|concha)\b"
# Lo que la voz dice que se mueve y el objeto estaba quieto (1 ene: la hoja que «subió, subió y subió» no subía y la
# estrella que «crece y se achica» no cambiaba de tamaño): (voz, objetos, `mueve`)
VOZ_MUEVE = [(r"\b(cometa|hoja|hojita|globo)\b[^.!?]*\bsub(e|ió)\b", ("cometa", "hoja"), "sube"),
             (r"\bestrella\b[^.!?]*\b(crec\w+|respira\w*|se achica)|¿ves esa estrella\?[^!]*respirando", ("estrella",), "respira"),
             (r"\bestrella (fugaz )?(cruz[aóo]|pas[oó] volando)", ("estrella",), "cruza"),
             (r"\b(hoja|hojita|barquito)\b[^.!?]* se (fue|va|alej\w+)\b", ("hoja",), "se_va"),
             (r"¡boing", ("pelota",), "salta"),
             (r"\bran(a|ita)\b[^.!?]*\b(dio|da|pegó) [^.!?]*\bsalto", ("rana", "rana_seria"), "salta")]
# Las caras de la ranita (31 dic, «La ranita espera a su mamá»: la voz decía «suspiró» y seguía sonriendo)
VOZ_RANA = {"rana_seria": r"ranita?[^.!?]*(\bseri[ao]\b|\btriste|suspir|enoj|extrañ)", "rana_asustada": r"ranita?[^.!?]*(asust|\bmiedo\b)"}
VOZ_LIBRO_CERRADO = r"cerr(ó|ado|adito|aron|ar) (el|su) (libro|cuento)|libro,? (ya )?cerrad"
VOZ_ARCOIRIS = r"\b(aparec\w*|sale|salió|hay|mir\w*|pint\w*)\b[^.!?]*\barco ?[ií]ris"
VOZ_SIN_LUNA = r"dónde está la luna|luna[^.!?]*no se ve|no se ve[^.!?]*luna"
# Alguien duerme, bosteza o cierra los ojos en esta escena (no «dormido» como adjetivo de otra cosa).
VOZ_OJOS = (r"cierra los oj|cerró los oj|ojitos (bien )?cerrados|ojos (bien )?cerrados|se cierran los ojitos|\bbostez(a|ó|ando)\b"
            r"|quedan? dormid|quedarse dormid|quedó dormid|\bse dur(mió|mieron|men|erme)\b|\bzzz")


def revisar_voz(sc: dict) -> list[str]:
    """Compara lo que dice la voz con lo que pide el dibujo de la escena."""
    voz, esc = sc.get("narration_es", "").lower(), sc.get("escenario", {})
    objetos = {o.get("nombre") for o in sc.get("objetos", [])}
    ranas = {o for o in objetos if str(o).startswith("rana")}
    if ranas:                            # cualquiera de sus caras es la ranita
        objetos.add("rana")
    errores = [f"VOZ_SIN_DIBUJO la voz nombra «{o}» y no está en `objetos`"
               for patron, o in VOZ_OBJETO.items() if re.search(patron, voz) and o not in objetos]
    if re.search(VOZ_SOMBRA, voz) and esc.get("lugar") == "cueva" and not any(str(o).startswith("sombra_") for o in objetos):
        errores.append("VOZ_SIN_DIBUJO la voz habla de una sombra en la pared: pon `sombra_conejo`, `sombra_mariposa` o `sombra_` y el nombre del personaje, en `aire`")
    errores += [f"CARA_DE_RANA la voz dice cómo se siente la ranita y se dibuja sonriendo: usa `{cara}`"
                for cara, patron in VOZ_RANA.items() if ranas and re.search(patron, voz) and cara not in ranas]
    hunde = re.search(VOZ_HUNDE, voz)
    if hunde and esc.get("lugar") == "estanque" and not any(o.get("lugar") == "fondo" for o in sc.get("objetos", []) if o.get("nombre") == hunde.group(1)):
        errores.append(f"NO_SE_HUNDE la voz dice que se hunde «{hunde.group(1)}»: ponlo en `fondo`")
    if re.search(VOZ_HOJITA, voz) and not any(c.get("nombre") == "enty" and c.get("hojita") == "caida" for c in sc.get("personajes", [])):
        errores.append("VOZ_SIN_DIBUJO la voz dice que la hojita de Enty está caída: pon `\"hojita\": \"caida\"` en Enty")
    if re.search(VOZ_ESCONDIDO, voz) and not any(c.get("nombre") == "tito" and c.get("escondido") for c in sc.get("personajes", [])):
        errores.append("VOZ_SIN_DIBUJO la voz dice que Tito se mete en su casita: pon `\"escondido\": true` en Tito")
    errores += [f"SE_QUEDA_QUIETO la voz dice que «{o['nombre']}» se mueve y está quieto: pon `\"mueve\": \"{modo}\"` en ese objeto"
                for patron, cuales, modo in VOZ_MUEVE if re.search(patron, voz)
                for o in sc.get("objetos", []) if o.get("nombre") in cuales and not o.get("mueve") and o.get("lugar") != "cabeza"]
    if re.search(r"mitad para (ti|mí|cada)", voz) and objetos & {"manzana", "manzana_mordida"}:
        errores.append("VOZ_SIN_DIBUJO la voz reparte mitades y la manzana está entera: usa dos `media_manzana`")
    if re.search(VOZ_LIBRO_CERRADO, voz) and "libro" in objetos:
        errores.append("LIBRO_ABIERTO la voz dice que el libro está cerrado y se dibuja abierto: usa `libro_cerrado`")
    if re.search(VOZ_ARCOIRIS, voz) and esc.get("cielo") != "arcoiris":
        errores.append("VOZ_SIN_DIBUJO la voz enseña un arcoíris: pon `\"cielo\": \"arcoiris\"` en el escenario")
    if re.search(VOZ_SIN_LUNA, voz) and esc.get("hora") == "noche" and esc.get("cielo") != "sin_luna":
        errores.append("LUNA_VISIBLE la voz dice que la luna no está: pon `\"cielo\": \"sin_luna\"` en el escenario")
    if re.search(VOZ_OJOS, voz) and not re.search(r"(girasol|flor|estrella)\w* (ya )?bostez", voz) and not any(c.get("expresion") in OJOS_CERRADOS for c in sc.get("personajes", [])):
        errores.append("OJOS_ABIERTOS la voz dice que alguien duerme, bosteza o cierra los ojos: usa «dormido» o «bostezo»")
    return errores


def _cruza(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def revisar_escena(sc: dict, numero: int = 0) -> list[str]:
    chars = [c for c in colocar(sc.get("personajes", [])) if c.get("nombre") in BASE_HEIGHT]
    errores = []

    suelo = [(c["nombre"], franja_suelo(c)) for c in chars if c["nombre"] not in FLYERS]
    for i, (n1, a) in enumerate(suelo):
        for n2, b in suelo[i + 1:]:
            if a[0] < b[1] and b[0] < a[1]:
                errores.append(f"PERSONAJES_ENCIMADOS {n1} y {n2}")

    # En el cuadro del video, con la cámara al empezar y al terminar la escena.
    lado = config.WIDTH * MARCA_ANCHO
    marca = (MARCA_X, MARCA_Y, MARCA_X + lado, MARCA_Y + lado)
    for t in (0, 1):
        cajas, astro = estudio.cajas(sc, numero, t)
        for n, k in cajas:
            if astro and _cruza(astro, k):
                errores.append(f"SOL_TAPA_PERSONAJE {n}")
            if _cruza(marca, k):
                errores.append(f"MARCA_TAPA_PERSONAJE {n}")
            if k[0] < ORILLA or k[2] > config.WIDTH - ORILLA:
                errores.append(f"PERSONAJE_CORTADO {n}")
    errores = list(dict.fromkeys(errores))

    for o in sc.get("objetos", []):
        if o.get("lugar", "suelo") not in LUGARES_OBJETO:
            errores.append(f"OBJETO_SIN_LUGAR {o.get('nombre')} en «{o.get('lugar')}» (se dibujaría en el suelo)")

    # Los objetos del suelo van delante de los personajes; lo que no puede pasar es que uno esconda a otro.
    lugar = sc.get("escenario", {}).get("lugar", "")
    en_su_lugar = [o for o in colocar_objetos(sc.get("objetos", []), chars, lugar) if en_suelo(o)]
    errores += [f"OBJETO_TAPA_CARA {o.get('nombre')} tapa una cara" for o in en_su_lugar if tapa_cara(o, chars) > TAPA_CARA]
    errores += [f"OBJETO_EN_AGUA {o.get('nombre')} está en el suelo y se dibuja dentro del estanque"
                for o in en_su_lugar if lugar == "estanque" and o.get("_frente")]
    puestos = [(o.get("nombre"), caja_objeto(o)) for o in en_su_lugar]
    for i, (n1, a) in enumerate(puestos):
        for n2, b in puestos[i + 1:]:
            if min(a[2], b[2]) - max(a[0], b[0]) > OBJETO_ENCIMADO * min(a[2] - a[0], b[2] - b[0]):
                errores.append(f"OBJETO_TAPADO {n1} y {n2} no caben juntos en el suelo: quita uno")

    errores += [f"OBJETO_AIRE_TAPADO {o['nombre']} flota y un personaje lo esconde: cámbialo de `x` o quita a alguien"
                for o in estudio.en_el_aire(sc) if o.get("_tapa", 0) > 0.35]
    return errores + revisar_voz(sc)


def revisar(path: Path) -> list[str]:
    d = json.loads(path.read_text(encoding="utf-8"))
    return [f"{path.name} escena {i + 1}: {e}" for i, sc in enumerate(d.get("scenes", [])) for e in revisar_escena(sc, i)]


def _cola() -> list[Path]:
    hist = config.HISTORY_FILE
    hechos = {h.get("slug") for h in json.loads(hist.read_text(encoding="utf-8"))} if hist.exists() else set()
    return [p for p in sorted((config.ROOT / "cuentos").glob("*.json"))
            if json.loads(p.read_text(encoding="utf-8")).get("slug") not in hechos]


def _sin_acentos(t: str) -> str:
    return unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode().strip("! ?.")


RELLENO = {r"\bmanos?\b|\bded(o|it)": "mano", r"\bpies?\b": "pie", r"\bboca\b": "boca", r"\bojos?\b": "ojo", r"\bsopa\b": "sopa", r"\btomates?\b": "tomate"}


def _palabra_sin_dibujo(vis: dict, voz: str) -> list[str]:
    """La palabra escrita tiene su propio dibujo y sale sin él o con otro (31 dic, «El abecedario completo»: «Isla» sin
    dibujo y «Jugo» con una naranja). Vale otro dibujo si la voz lo nombra («su dibujo es una naranja»); los nombres
    de color no cuentan, porque ahí manda el color."""
    from .dibujos import COLORES, TODOS
    if vis.get("tipo") == "grande":
        pares = [(vis.get("sub") or "", vis.get("item") or "")]
    else:
        pares = list(zip(vis.get("etiquetas") or [], vis.get("items") or []))
    errores = []
    # el cuerpo y la comida que dan título a una parte, con una estrella de relleno (1 ene: «¡Manos!» y «¡Sopa!»)
    titulo = _sin_acentos(vis.get("texto") or "") if vis.get("tipo") == "titulo" else ""
    for patron, bueno in (RELLENO if titulo else {}).items():
        items = [str(i).partition(":")[0] for i in vis.get("items") or []]
        if re.search(patron, titulo) and bueno not in items and items and not any(re.search(rf"\b{i}", titulo) for i in items):
            errores.append(f"PALABRA_SIN_DIBUJO el título dice «{vis['texto']}» y se dibuja «{items[0]}»: usa `{bueno}`")
    for palabra, item in pares:
        p, dibujo = _sin_acentos(palabra), item.partition(":")[0]
        if p not in TODOS or p in COLORES or p == dibujo or (dibujo and re.search(rf"\b{dibujo}s?\b", _sin_acentos(voz))):
            continue
        errores.append(f"PALABRA_SIN_DIBUJO dice «{palabra}» y se dibuja {f'«{dibujo}»' if dibujo else 'nada'}: usa `{p}`")
    return errores


def revisar_largo(path: Path) -> list[str]:
    """Las escenas de cuento de un video largo: dibujos encima de un personaje y ojos abiertos cuando la voz dice que
    duermen (revisión del 24 dic, «El día y la noche»)."""
    from . import largo
    ep, errores = largo.load(path), []
    for i, p in enumerate(ep["partes"], 1):
        vis, voz = p.get("visual", {}), p.get("texto", "").lower()
        # la nieve y los dientes salían como estrellas blancas (revisión del 29 dic, «El clima»)
        dibujos_ = [o.get("item", "") for o in vis.get("objetos", [])] or vis.get("items") or [vis.get("item", "")]
        for s, etq in zip(dibujos_, (vis.get("etiquetas") or []) + [""] * len(dibujos_)):
            for patron, bueno in ((r"\b(nieve|copitos?|copos?)\b", "copo"), (r"\bdientes?\b", "diente")):
                if s == "estrella:blanco" and re.search(patron, (etq or voz).lower()):
                    errores.append(f"{ep['slug']} parte {i}: VOZ_SIN_DIBUJO dice «{bueno}» y se dibuja una estrella blanca: usa `{bueno}`")
        errores += [f"{ep['slug']} parte {i}: {e}" for e in _palabra_sin_dibujo(vis, voz)]
        if vis.get("tipo") != "escena":
            continue
        errores += [f"{ep['slug']} parte {i}: {e}" for e in largo.gente_mal(vis)]
        errores += [f"{ep['slug']} parte {i}: OBJETO_ENCIMADO {e}" for e in largo.encimados(vis)]
        if re.search(VOZ_OJOS, voz) and not any(c.get("expresion") in OJOS_CERRADOS for c in vis.get("personajes", [])):
            errores.append(f"{ep['slug']} parte {i}: OJOS_ABIERTOS la voz dice que alguien duerme o cierra los ojos: usa «dormido» o «bostezo»")
    return errores


def _cola_largos() -> list[Path]:
    from . import largo
    hechos = {h["slug"] for h in largo.load_history()}
    return [p for p in sorted(largo.LARGOS.glob("*.json")) if largo.load(p)["slug"] not in hechos]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("guiones", nargs="*")
    ap.add_argument("--cola", action="store_true")
    ap.add_argument("--todos", action="store_true")
    a = ap.parse_args(argv)
    paths = [Path(g) for g in a.guiones]
    if a.todos:
        paths += sorted((config.ROOT / "cuentos").glob("*.json"))
    elif a.cola:
        paths += _cola()
    largos = [p for p in paths if p.resolve().parent.name == "largos"] + (_cola_largos() if a.todos or a.cola else [])
    paths = [p for p in paths if p not in largos]
    errores = [e for p in paths for e in revisar(p)] + [e for p in largos for e in revisar_largo(p)]
    for e in errores:
        print(e)
    print(f"{len(paths)} cuentos y {len(largos)} largos revisados, {len(errores)} errores")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
