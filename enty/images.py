"""Paso 2: una ilustración vertical por escena, con Enty siempre igual."""
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

from . import config

STYLE = (
    "Children's picture-book illustration, soft rounded shapes, clean dark-navy outlines, flat pastel colors "
    "with gentle gradients, warm cozy lighting, friendly and calm mood, vertical 9:16 composition with the main "
    "action in the center, plenty of space at the top and bottom. Absolutely no text, letters, numbers, logos or "
    "watermarks in the image. "
    "The main character is Enty, exactly as in the reference image: a round turquoise sprout with a pale-mint "
    "belly, two green leaves on top of its head, big round eyes, pink cheeks, small arms and feet. "
    "Keep Enty's design, colors and proportions identical to the reference."
)


def generate_scene_images(story: dict, out_dir: Path) -> list[Path]:
    from google import genai
    from google.genai import types

    client = genai.Client()  # lee GEMINI_API_KEY
    mascot = Image.open(config.MASCOT_IMAGE)
    paths = []
    previous = None
    for i, scene in enumerate(story["scenes"], 1):
        prompt = f"{STYLE}\n\nScene {i} of {len(story['scenes'])}, setting: {story['setting']}.\n{scene['image_prompt']}"
        contents = [prompt, mascot]
        if previous is not None:
            # La escena anterior ayuda a mantener el mismo lugar, paleta y personajes secundarios.
            contents += ["Previous scene of the same story, for continuity of place, palette and side characters:", previous]
        resp = client.models.generate_content(
            model=config.IMAGE_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE"],
                image_config=types.ImageConfig(aspect_ratio="9:16"),
            ),
        )
        img = None
        for part in resp.candidates[0].content.parts:
            if getattr(part, "inline_data", None) and part.inline_data.data:
                img = Image.open(BytesIO(part.inline_data.data)).convert("RGB")
                break
        if img is None:
            raise RuntimeError(f"El modelo no devolvió imagen para la escena {i}.")
        path = out_dir / f"escena_{i:02d}.png"
        _fit_vertical(img).save(path)
        previous = img
        paths.append(path)
    return paths


def _fit_vertical(img: Image.Image) -> Image.Image:
    """Recorta/escala a 1080x1920 exactos."""
    target = config.WIDTH / config.HEIGHT
    w, h = img.size
    if w / h > target:
        nw = int(h * target)
        img = img.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / target)
        img = img.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    return img.resize((config.WIDTH, config.HEIGHT), Image.LANCZOS)


DEMO_PALETTES = [((255, 236, 210), (196, 240, 228)), ((214, 236, 255), (255, 244, 214)),
                 ((222, 248, 220), (255, 222, 230)), ((255, 248, 220), (210, 232, 255)),
                 ((235, 225, 255), (220, 250, 240)), ((255, 230, 214), (230, 255, 222))]


def demo_scene_images(story: dict, out_dir: Path) -> list[Path]:
    """Imágenes de relleno (degradado + Enty) para probar sin llaves."""
    mascot = Image.open(config.MASCOT_IMAGE).convert("RGBA")
    mascot.thumbnail((720, 720))
    paths = []
    for i, _ in enumerate(story["scenes"]):
        top, bottom = DEMO_PALETTES[i % len(DEMO_PALETTES)]
        bg = Image.new("RGB", (config.WIDTH, config.HEIGHT))
        d = ImageDraw.Draw(bg)
        for y in range(config.HEIGHT):
            t = y / config.HEIGHT
            d.line([(0, y), (config.WIDTH, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
        d.ellipse((-200, 1500, 1280, 2300), fill=(120, 200, 140))
        x = (config.WIDTH - mascot.width) // 2 + (i % 3 - 1) * 120
        bg.paste(mascot, (x, 1650 - mascot.height), mascot)
        path = out_dir / f"escena_{i + 1:02d}.png"
        bg.save(path)
        paths.append(path)
    return paths
