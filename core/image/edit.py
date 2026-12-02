"""عدة تعديل الصور: قص/مقاس/فلاتر/نصوص/طبقات/إزالة خلفية محليا — PIL + rembg."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

FONT = str(Path(__file__).resolve().parent.parent.parent / "assets" / "fonts" / "NotoKufiArabic-700.ttf")


def crop(src: str | Path, dst: str | Path, box: tuple[int, int, int, int]) -> Path:
    Image.open(src).crop(box).save(dst)
    return Path(dst)


def resize(src: str | Path, dst: str | Path, width: int, height: int, keep_ratio: bool = True) -> Path:
    im = Image.open(src)
    if keep_ratio:
        im.thumbnail((width, height), Image.LANCZOS)
    else:
        im = im.resize((width, height), Image.LANCZOS)
    im.save(dst)
    return Path(dst)


IMAGE_FILTERS = {
    "sharpen": lambda im: im.filter(ImageFilter.UnsharpMask(4, 120, 2)),
    "soft": lambda im: im.filter(ImageFilter.GaussianBlur(2)),
    "vivid": lambda im: ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.08)).enhance(1.3),
    "bw": lambda im: im.convert("L").convert("RGB"),
    "warm": lambda im: ImageEnhance.Color(im).enhance(1.15).point(lambda p: min(255, int(p * 1.04)) if True else p),
}


def apply_filter(src: str | Path, dst: str | Path, name: str) -> Path:
    fn = IMAGE_FILTERS.get(name)
    if not fn:
        raise ValueError(f"فلتر غير معروف: {name} — المتاح: {list(IMAGE_FILTERS)}")
    fn(Image.open(src).convert("RGB")).save(dst)
    return Path(dst)


def add_text(src: str | Path, dst: str | Path, text: str, position: str = "bottom",
             size_ratio: float = 0.06, color: str = "#FFFFFF") -> Path:
    """نص عربي على الصورة (يُعالج التشكيل RTL عبر arabic-reshaper لو متاح، وإلا النص كما هو)."""
    im = Image.open(src).convert("RGB")
    draw = ImageDraw.Draw(im)
    size = max(int(im.height * size_ratio), 16)
    font = ImageFont.truetype(FONT, size)
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        shown = get_display(arabic_reshaper.reshape(text))
    except ImportError:
        shown = text
    bbox = draw.textbbox((0, 0), shown, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (im.width - tw) / 2
    y = {"bottom": im.height - th - im.height * 0.07, "center": (im.height - th) / 2,
         "top": im.height * 0.06}.get(position, im.height - th - im.height * 0.07)
    draw.text((x, y), shown, font=font, fill=color, stroke_width=max(size // 18, 1), stroke_fill="#000000")
    im.save(dst)
    return Path(dst)


def overlay(base: str | Path, layer: str | Path, dst: str | Path,
            x: int = 0, y: int = 0, scale: float = 1.0) -> Path:
    """طبقة صورة فوق أخرى (PNG بشفافية)."""
    im = Image.open(base).convert("RGBA")
    lay = Image.open(layer).convert("RGBA")
    if scale != 1.0:
        lay = lay.resize((int(lay.width * scale), int(lay.height * scale)), Image.LANCZOS)
    im.paste(lay, (x, y), lay)
    im.convert("RGB").save(dst)
    return Path(dst)


def remove_background(src: str | Path, dst: str | Path) -> Path:
    """إزالة الخلفية محليا بنموذج u2net (rembg) — أوفلاين بعد أول تحميل."""
    from rembg import remove
    im = Image.open(src)
    remove(im).save(dst)
    return Path(dst)
