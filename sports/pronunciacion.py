"""Cómo se le escribe a la voz lo que no se lee como está escrito: siglas (MLB → «eme ele be») y palabras en inglés
dentro de la narración en español (strike → «estráik»).

La voz (Chatterbox) pasa todo a minúsculas y lee letra por letra del idioma: «NBA» salía «namba». Aquí se cambia solo
el texto que se manda a grabar; los subtítulos, los títulos y el guion se quedan con la palabra bien escrita.

Las listas están en data/sports/pronunciacion.json. Para corregir una palabra se agrega ahí.

    python -m sports.pronunciacion "La MLB cambió la zona de strike"     # cómo se le manda a la voz
    python -m sports.pronunciacion --cola                                # qué cambia en los guiones que siguen
"""
import json
import re
from functools import lru_cache

from . import config

ARCHIVO = config.ROOT / "data" / "sports" / "pronunciacion.json"
MAY = "A-ZÁÉÍÓÚÑÜ"
VOCAL = "AEIOU"
# Una sigla se puede leer como palabra (FIFA, VAR) si va alternando consonante y vocal; si no (NBA, UFC), se deletrea.
SE_LEE = re.compile(rf"(?:[BCFGPT][LR]|[^{VOCAL}])?[{VOCAL}]+(?:[^{VOCAL}][{VOCAL}]+)*[^{VOCAL}]?")


@lru_cache(maxsize=1)
def listas() -> dict:
    return json.loads(ARCHIVO.read_text(encoding="utf-8"))


def _letras(sigla: str, lang: str) -> str:
    nombres = listas()["letras"][lang]
    return " ".join(nombres[c] for c in sigla)


def _sigla(m: re.Match, lang: str) -> str:
    s, plural = m.group(1), m.group(2) or ""
    d = listas()
    if s in d["siglas"][lang]:
        return d["siglas"][lang][s] + plural
    if s in d["se_leen"] or (s not in d["se_deletrean"] and SE_LEE.fullmatch(s)):
        return m.group(0)
    return _letras(s, lang) + plural


@lru_cache(maxsize=4)
def _palabras(lang: str):
    """Una sola expresión con todas las palabras de la lista, las más largas primero («hat-trick» antes que «hat»)."""
    d = listas()["palabras"][lang]
    if not d:
        return None, {}
    alt = "|".join(re.escape(k) for k in sorted(d, key=len, reverse=True))
    return re.compile(rf"(?<!\w)(?:{alt})(?!\w)", re.IGNORECASE), {k.lower(): (k, v) for k, v in d.items()}


def _palabra(m: re.Match, tabla: dict) -> str:
    vista = m.group(0)
    k, v = tabla[vista.lower()]
    if k != k.lower() and vista != k:      # nombre propio (Open, Giants): solo si viene escrito igual
        return vista
    return v[0].upper() + v[1:] if vista[0].isupper() else v


def hablado(texto: str, lang: str) -> str:
    """El texto como se le manda a la voz."""
    expr, tabla = _palabras(lang)
    if expr:
        texto = expr.sub(lambda m: _palabra(m, tabla), texto)
    # iniciales de un nombre: «K. C. Jones» y «U.S.»; sin los puntos, que la voz toma como fin de oración
    texto = re.sub(rf"(?<!\w)(?:[A-Z]\.\s?){{2,}}(?=(\s*[{MAY}])?)",
                   lambda m: _letras(re.sub(r"[^A-Z]", "", m.group(0)), lang)
                   + (" " if m.group(1) else "." if m.end() == len(texto) else " "), texto)
    texto = re.sub(rf"(?<![\w'’])([A-Z]{{2,}})(s)?(?!\w)", lambda m: _sigla(m, lang), texto)
    # letra suelta («una K», «la T»); en español A, E, O, U e Y también son palabras y se leen bien solas
    if lang == "es":
        texto = re.sub(rf"(?<![\w'’])([B-DF-NP-TV-XZ])(?![\w'’])", lambda m: _letras(m.group(1), lang), texto)
    return texto


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(prog="sports.pronunciacion")
    ap.add_argument("texto", nargs="?")
    ap.add_argument("--lang", default="es", choices=("es", "en"))
    ap.add_argument("--cola", action="store_true", help="lo que cambia en los guiones que todavía no salen")
    a = ap.parse_args()
    if a.texto:
        print(hablado(a.texto, a.lang))
    if a.cola:
        for nombre, lang, texto in en_cola():
            dicho = hablado(texto, lang)
            if dicho != texto:
                print(f"{nombre} [{lang}] {texto}\n    → {dicho}")


def en_cola():
    from . import largo
    from .guion import load_history

    hechos = {h["slug"] for h in load_history()}
    for p in sorted(config.GUIONES.glob("*.json")):
        g = json.loads(p.read_text(encoding="utf-8"))
        if g.get("slug") in hechos:
            continue
        for sc in g["scenes"] + [s for v in g.get("variantes", {}).values() for s in v.get("scenes", {}).values()]:
            for lang in ("es", "en"):
                if sc.get(f"narration_{lang}"):
                    yield p.stem, lang, sc[f"narration_{lang}"]
    ya = {h["slug"] for h in json.loads((config.ROOT / "data/sports/historial_largos.json").read_text(encoding="utf-8"))}
    for p in sorted((config.ROOT / "largos-sports").glob("*.json")):
        ep = json.loads(p.read_text(encoding="utf-8"))
        if ep.get("slug") in ya:
            continue
        for sc in largo.escenas(ep):
            for lang in ("es", "en"):
                yield p.stem, lang, sc[f"narration_{lang}"]


if __name__ == "__main__":
    main()
