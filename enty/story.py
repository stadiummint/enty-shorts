"""Paso 1: Claude escribe un cuento original, bilingüe, dividido en escenas."""
import json
import random
from datetime import date

from . import config

SYSTEM = """Eres el guionista de "Enty · Cuentos y Stories", un canal de YouTube Shorts para niños de 3 a 7 años.
Enty es un brotecito turquesa, redondo, con dos hojitas verdes en la cabeza, ojos grandes y mejillas rosadas. Es curioso, amable y valiente.

Reglas de cada cuento:
- Totalmente original: trama, personajes secundarios y moraleja nuevos. Nunca adaptes cuentos clásicos, películas ni personajes existentes.
- Dura entre 40 y 55 segundos narrado: 6 escenas, 1 o 2 frases cortas por escena (máx. 22 palabras por escena).
- Lenguaje sencillo, cálido y positivo. Nada de miedo intenso, violencia, burlas ni marcas comerciales.
- Inicio con gancho en la primera frase, un pequeño problema, una solución gracias a una buena acción, y un final con una idea bonita.
- La versión en inglés es una adaptación natural (no literal) con la misma duración aproximada.
- No hay texto en pantalla: la historia se entiende solo con la voz y las imágenes.
- image_prompt va en inglés, describe solo lo que se ve en esa escena (lugar, acción, emoción, luz), sin texto ni letras en la imagen."""

SCHEMA = {
    "type": "object",
    "properties": {
        "slug": {"type": "string", "description": "identificador corto en minúsculas con guiones"},
        "theme": {"type": "string", "description": "tema o valor central en 2-4 palabras"},
        "setting": {"type": "string"},
        "moral_es": {"type": "string"},
        "title_es": {"type": "string", "description": "título del Short, máx. 60 caracteres, sin hashtags"},
        "title_en": {"type": "string"},
        "description_es": {"type": "string", "description": "2-3 frases para padres"},
        "description_en": {"type": "string"},
        "scenes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "narration_es": {"type": "string"},
                    "narration_en": {"type": "string"},
                    "image_prompt": {"type": "string"},
                },
                "required": ["narration_es", "narration_en", "image_prompt"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["slug", "theme", "setting", "moral_es", "title_es", "title_en",
                 "description_es", "description_en", "scenes"],
    "additionalProperties": False,
}

# Semillas para variar los cuentos; Claude decide la historia concreta.
SEED_THEMES = [
    "compartir", "pedir ayuda", "decir la verdad", "paciencia", "amistad nueva", "cuidar la naturaleza",
    "miedo a lo nuevo", "esperar el turno", "pedir perdón", "gratitud", "trabajo en equipo",
    "aceptar diferencias", "perder un juego", "cuidar a un animalito", "ordenar", "probar comida nueva",
    "dormir sin miedo", "escuchar", "ser creativo", "ayudar a un abuelo",
]
SEED_SETTINGS = [
    "un jardín al amanecer", "un charco después de la lluvia", "una colmena", "la orilla de un río",
    "un huerto de calabazas", "una noche de luciérnagas", "la nieve", "un mercado de frutas",
    "un árbol muy alto", "una playa con conchas", "un nido de pájaros", "un campo de girasoles",
    "una tormenta de viento", "una cueva con cristales", "un estanque de ranas", "un otoño de hojas",
]


def load_history() -> list[dict]:
    if config.HISTORY_FILE.exists():
        return json.loads(config.HISTORY_FILE.read_text(encoding="utf-8"))
    return []


def save_to_history(story: dict, **extra) -> None:
    hist = load_history()
    hist.append({
        "date": date.today().isoformat(), "slug": story["slug"], "title_es": story["title_es"],
        "theme": story["theme"], "setting": story["setting"], "moral_es": story["moral_es"], **extra,
    })
    config.HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.HISTORY_FILE.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


def _prompt(history: list[dict], idea: str | None) -> str:
    recent = history[-60:]
    used = "\n".join(f"- {h['title_es']} | tema: {h['theme']} | lugar: {h['setting']} | moraleja: {h['moral_es']}"
                     for h in recent) or "(todavía ninguno)"
    if idea:
        brief = f"Idea pedida por el equipo: {idea}"
    else:
        used_themes = {h["theme"] for h in recent[-10:]}
        themes = [t for t in SEED_THEMES if t not in used_themes] or SEED_THEMES
        brief = f"Inspiración sugerida (puedes reinterpretarla): tema «{random.choice(themes)}» en {random.choice(SEED_SETTINGS)}."
    return (f"Cuentos ya publicados (no repitas trama, lugar+tema ni moraleja):\n{used}\n\n{brief}\n\n"
            f"Escribe un cuento nuevo de exactamente {config.SCENES} escenas.")


def load_story(path: str) -> dict:
    story = json.loads(open(path, encoding="utf-8").read())
    for key in ("slug", "title_es", "title_en", "description_es", "description_en", "scenes"):
        if key not in story:
            raise ValueError(f"Al cuento le falta «{key}».")
    slugs = {h["slug"] for h in load_history()}
    if story["slug"] in slugs:
        raise ValueError(f"Ya existe un cuento con slug «{story['slug']}».")
    return story


def write_story(idea: str | None = None) -> dict:
    import anthropic

    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=16000,
        system=SYSTEM,
        messages=[{"role": "user", "content": _prompt(load_history(), idea)}],
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude rechazó la petición del cuento; revisa la idea.")
    text = next(b.text for b in response.content if b.type == "text")
    story = json.loads(text)
    if len(story["scenes"]) != config.SCENES:
        raise ValueError(f"El cuento tiene {len(story['scenes'])} escenas; se esperaban {config.SCENES}.")
    return story


def demo_story() -> dict:
    """Cuento fijo para probar el montaje sin llaves de API."""
    lines = [
        ("Enty encontró una semillita sola en medio del jardín.", "Enty found a tiny seed all alone in the garden."),
        ("—¿Estás perdida? —preguntó, y la semillita tembló de frío.", "\"Are you lost?\" Enty asked. The little seed shivered."),
        ("Enty cavó un huequito suave y la tapó con tierra tibia.", "Enty dug a soft little hole and tucked it in with warm soil."),
        ("Cada mañana le llevaba una gota de rocío.", "Every morning, Enty brought it one drop of dew."),
        ("Un día, ¡pop! Salió una hojita verde que saludaba al sol.", "One day, pop! A green leaf popped out to wave at the sun."),
        ("Ahora Enty tiene una amiga nueva, porque cuidar es querer.", "Now Enty has a brand-new friend, because caring is loving."),
    ]
    return {
        "slug": "demo-semillita", "theme": "cuidar", "setting": "un jardín", "moral_es": "cuidar es querer",
        "title_es": "Enty y la semillita perdida", "title_en": "Enty and the Lost Little Seed",
        "description_es": "Un cuento corto sobre cuidar a los demás.",
        "description_en": "A short story about caring for others.",
        "scenes": [{"narration_es": es, "narration_en": en, "image_prompt": "demo"} for es, en in lines],
    }
