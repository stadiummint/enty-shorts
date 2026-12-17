"""Genera la marca de Enty Sports: logo, foto de perfil, banner y marca de agua.  Uso: python -m sports.marca"""
from PIL import Image, ImageDraw

from . import config as C
from .graficos import icon, text_sprite


def _wordmark(size: int) -> Image.Image:
    a = text_sprite("ENTY", size, C.TURQUOISE, max(2, size // 25))
    b = text_sprite("SPORTS", size, C.YELLOW, max(2, size // 25))
    gap = int(size * 0.08)
    img = Image.new("RGBA", (a.width + b.width + gap, max(a.height, b.height)), (0, 0, 0, 0))
    img.alpha_composite(a, (0, 0))
    img.alpha_composite(b, (a.width + gap, 0))
    return img


def _stripes(img: Image.Image, scale: float = 1.0) -> None:
    d = ImageDraw.Draw(img)
    w, h = img.size
    for k, col in enumerate((C.TURQUOISE, C.YELLOW)):
        o = k * 60 * scale
        d.polygon([(w * 0.62 + o, 0), (w * 0.62 + o + 50 * scale, 0), (w * 0.22 + o + 50 * scale, h), (w * 0.22 + o, h)], fill=(*col, 70))


def logo(size: int = 800) -> Image.Image:
    img = Image.new("RGBA", (size, size), (*C.NAVY, 255))
    _stripes(img, size / 800)
    ball = icon("futbol", int(size * 0.42))
    img.alpha_composite(ball, (int(size * 0.29), int(size * 0.1)))
    small = icon("basquet", int(size * 0.2))
    img.alpha_composite(small, (int(size * 0.64), int(size * 0.33)))
    wm = _wordmark(int(size * 0.2))
    wm = wm.resize((int(size * 0.86), int(wm.height * size * 0.86 / wm.width)), Image.LANCZOS)
    img.alpha_composite(wm, ((size - wm.width) // 2, int(size * 0.58)))
    return img


def banner() -> Image.Image:
    w, h = 2560, 1440
    img = Image.new("RGBA", (w, h), (*C.NAVY, 255))
    _stripes(img, 2.5)
    wm = _wordmark(260)
    img.alpha_composite(wm, ((w - wm.width) // 2, 520))
    sub = text_sprite("DATOS CURIOSOS · FUN SPORTS FACTS", 70, C.WHITE, 2)
    img.alpha_composite(sub, ((w - sub.width) // 2, 830))
    for i, n in enumerate(("futbol", "basquet", "tenis", "beisbol", "voleibol")):
        ic = icon(n, 150)
        img.alpha_composite(ic, (int(w / 2 - 450 + i * 180), 330))
    return img


def watermark() -> Image.Image:
    wm = _wordmark(120)
    return wm


def main() -> None:
    C.ASSETS.mkdir(parents=True, exist_ok=True)
    out = C.ROOT / "out-sports" / "marca"
    out.mkdir(parents=True, exist_ok=True)
    watermark().save(C.WATERMARK_IMAGE)
    logo(800).save(out / "enty-sports-logo-800.png")
    logo(1080).save(out / "enty-sports-perfil-1080.png")
    banner().convert("RGB").save(out / "enty-sports-banner-2560x1440.png")
    print("Marca lista en", out)


if __name__ == "__main__":
    main()
