"""طبقة الكابشن: توقيت كل كلمة من الصوت + محاذاة النص الأصلي + توليد ASS عربي.

نحن نعرف نص التعليق (كتبناه)، فنستعمل whisper لتوقيت الكلمات فقط،
ثم نحاذي كلمات النص الأصلي على كلماته حتى لو أخطأ في التعرف.
"""
from __future__ import annotations

import difflib
import re
from pathlib import Path

_model = None


def _whisper():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        from ..hardware import whisper_model
        _model = WhisperModel(whisper_model(), device="cpu", compute_type="int8")
    return _model


def _norm(w: str) -> str:
    """تطبيع مبسط للمقارنة: إزالة التشكيل وتوحيد الألف والهمزات."""
    w = re.sub(r"[ً-ٰٟ]", "", w.strip())
    return w.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").strip(".,!؟?")


def transcribe_words(wav: str | Path) -> list[dict]:
    """كلمات whisper مع توقيتها من ملف صوتي عربي."""
    segs, _ = _whisper().transcribe(str(wav), language="ar", word_timestamps=True)
    out = []
    for s in segs:
        for w in s.words:
            out.append({"word": w.word, "start": w.start, "end": w.end})
    return out


def align(text: str, heard: list[dict]) -> list[dict]:
    """يحاذي كلمات النص الأصلي على توقيتات كلمات whisper.

    يرجع كلمات النص الأصلي كل واحدة بزمن بداية ونهاية. عند اختلاف العدد
    يوزع الفجوات بالتقسيط بين أقرب مرساتين متطابقتين.
    """
    orig = text.split()
    if not heard:
        return []
    hn = [_norm(h["word"]) for h in heard]
    on = [_norm(o) for o in orig]
    sm = difflib.SequenceMatcher(a=on, b=hn, autojunk=False)
    timed: list[dict | None] = [None] * len(orig)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                h = heard[j1 + k]
                timed[i1 + k] = {"word": orig[i1 + k], "start": h["start"], "end": h["end"]}
    # املأ الفجوات بتقسيم الفترة بين المرساتين بالتساوي
    i = 0
    while i < len(timed):
        if timed[i] is not None:
            i += 1
            continue
        j = i
        while j < len(timed) and timed[j] is None:
            j += 1
        start = timed[i - 1]["end"] if i > 0 else heard[0]["start"]
        end = timed[j]["start"] if j < len(timed) else heard[-1]["end"]
        step = (end - start) / (j - i)
        for k in range(i, j):
            timed[k] = {"word": orig[k], "start": start + (k - i) * step, "end": start + (k - i + 1) * step}
        i = j
    return [t for t in timed if t]


def timed_words(text: str, wav: str | Path) -> list[dict]:
    """كلمات النص الأصلي بتوقيتها: whisper لو متثبت (أدق)، وإلا توزيع على مدة الصوت بحسب طول الكلمات.

    كده الكابشن يشتغل حتى بدون إضافات ML (التثبيت الأساسي).
    """
    try:
        words = align(text, transcribe_words(wav))
        if words:
            return words
    except Exception:  # noqa: BLE001 - نموذج غير مثبت أو بدون إنترنت أول مرة
        pass
    from . import tts
    toks = text.split()
    if not toks:
        return []
    total = max(tts.duration(wav) - 0.25, 0.5)
    weights = [max(len(t), 2) + (3 if re.search(r"[،,.؛!؟?]$", t) else 0) for t in toks]
    unit = total / sum(weights)
    out, t0 = [], 0.1
    for tok, w in zip(toks, weights):
        out.append({"word": tok, "start": t0, "end": t0 + w * unit})
        t0 += w * unit
    return out


def _ass_time(s: float) -> str:
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{sec:05.2f}"


def _ass_color(hex_color: str) -> str:
    """#RRGGBB -> &H00BBGGRR (صيغة ألوان ASS)."""
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return "&H00FFFFFF"
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H00{b}{g}{r}".upper()


def _groups(words: list[dict], chunk: int = 4) -> list[list[dict]]:
    """تقسيم الكلمات إلى مجموعات عرض بدون كسر بعد أدوات الربط."""
    # تقسيم على العبارات أولا (فواصل ونقاط)، ثم بحد أقصى chunk كلمات داخل العبارة
    phrases: list[list[dict]] = [[]]
    for w in words:
        phrases[-1].append(w)
        if re.search(r"[،,.؛!؟?]$", w["word"]) and len(phrases[-1]) >= 2:
            phrases.append([])
    phrases = [p for p in phrases if p]
    groups: list[list[dict]] = []
    for ph in phrases:
        for i in range(0, len(ph), chunk):
            groups.append(ph[i:i + chunk])
    # لا كسر بعد أدوات الربط/حروف الجر: الكلمة تنتقل للسطر التالي حتى تكتمل العبارة
    CONN = {"و", "أو", "او", "ثم", "في", "على", "إلى", "الى", "من", "عن", "مع", "ب", "ل", "ك", "س", "يا", "حتى", "لكن", "قبل", "بعد", "عند", "لو", "إن", "ان", "أن"}
    i = 0
    while i < len(groups) - 1:
        while groups[i] and groups[i][-1]["word"].strip("،,.؛!؟؟?") in CONN:
            groups[i + 1].insert(0, groups[i].pop())
            if not groups[i]:
                break
        if not groups[i]:
            groups.pop(i)
        else:
            i += 1
    return groups


def to_ass(words: list[dict], width: int, height: int, offset: float = 0.0,
           chunk: int = 4, style=None) -> str:
    """يحوّل كلمات موقوتة إلى ملف ASS عربي RTL بمجموعات من بضع كلمات.

    style: CaptionStyle اختياري — يتحكم في الخط والحجم واللون والمكان.
    """
    size = max(int(height * 0.048), 34)
    color, pos = "&H00FFFFFF", "bottom"
    font = "Noto Sans Arabic"
    if style is not None:
        font = style.font or font
        size = max(int(style.size * height / 1920), 24)
        color = _ass_color(style.color)
        pos = style.position
    align, margin_v = {"bottom": (2, int(height * 0.075)),
                       "center": (5, 0),
                       "top": (8, int(height * 0.06))}.get(pos, (2, int(height * 0.075)))
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},{size},{color},&H000000FF,&H00141428,&H64000000,0,0,0,0,100,100,0,0,1,{max(size*0.055,1.5):.1f},{size*0.04:.1f},{align},{int(width*0.06)},{int(width*0.06)},{margin_v},178

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    groups = _groups(words, chunk)
    lines = []
    for grp in groups:
        start = offset + grp[0]["start"]
        end = offset + grp[-1]["end"] + 0.15
        text = "\u200f" + " ".join(w["word"] for w in grp)
        if style is not None and style.x is not None and style.y is not None:
            text = "{\\an2\\pos(%d,%d)}" % (int(width * style.x / 100), int(height * style.y / 100)) + text
        lines.append(f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},Cap,,0,0,0,,{text}")
    return header + "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# كابشن كصور شفافة (PIL + raqm): تشكيل عربي صحيح مع أي خط، بدل مرحلة libass
# ---------------------------------------------------------------------------
_FONTS_DIR = Path(__file__).resolve().parent.parent.parent / "assets" / "fonts"
_FAMILY_FILES = {"almarai": "Almarai", "amiri": "Amiri", "cairo": "Cairo", "changa": "Changa",
                 "lalezar": "Lalezar", "noto kufi arabic": "NotoKufiArabic", "reem kufi": "ReemKufi",
                 "tajawal": "Tajawal", "noto sans": "NotoSans"}


def resolve_font(family: str, bold: bool = True) -> str:
    """يرجع مسار ملف الخط: مدمج، أو خط المستخدم (باسم الملف)، أو خط النظام العربي."""
    fam = (family or "").strip()
    stem = _FAMILY_FILES.get(fam.lower())
    cands = []
    if stem:
        cands += [f"{stem}-{700 if bold else 400}.ttf", f"{stem}-400.ttf"]
    cands += [fam + ".ttf", fam + ".otf"]
    for n in cands:
        p = _FONTS_DIR / n
        if p.exists():
            return str(p)
    import subprocess
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}", fam or "Noto Sans Arabic"], capture_output=True, text=True).stdout
        if out and Path(out).exists():
            return out
    except Exception:
        pass
    return str(_FONTS_DIR / "NotoKufiArabic-700.ttf")


def to_overlays(words: list[dict], width: int, height: int, outdir, offset: float = 0.0,
                chunk: int = 4, style=None) -> Path:
    """يرسم كل مجموعة كلمات كصورة PNG شفافة + manifest.json بالأوقات والأماكن."""
    import json
    from PIL import Image, ImageDraw, ImageFont
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    size = max(int(height * 0.048), 34)
    color, pos, family = "#ffffff", "bottom", "Cairo"
    if style is not None:
        family = style.font or family
        size = max(int(style.size * height / 1920), 18)
        color = style.color or color
        pos = style.position
    path = resolve_font(family, bold=True)
    maxw = int(width * 0.88)
    items = []
    for n, grp in enumerate(_groups(words, chunk)):
        text = " ".join(w["word"] for w in grp)
        sz = size
        while True:
            font = ImageFont.truetype(path, sz)
            probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
            box = probe.textbbox((0, 0), text, font=font, direction="rtl", language="ar", stroke_width=max(2, sz // 14))
            if box[2] - box[0] <= maxw or sz <= 18:
                break
            sz -= 2
        sw = max(2, sz // 14)
        pad = sw + 6
        W, H = box[2] - box[0] + pad * 2, box[3] - box[1] + pad * 2
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.text((pad - box[0], pad - box[1]), text, font=font, fill=color, direction="rtl", language="ar",
               stroke_width=sw, stroke_fill=(20, 20, 40, 255))
        if style is not None and style.x is not None and style.y is not None:
            cx, cy = width * style.x / 100, height * style.y / 100
            ox, oy = int(cx - W / 2), int(cy - H / 2)
        else:
            ox = int((width - W) / 2)
            oy = {"bottom": int(height - H - height * 0.075), "center": int((height - H) / 2),
                  "top": int(height * 0.06)}.get(pos, int(height - H - height * 0.075))
        f = outdir / f"cap_{n:03d}.png"
        img.save(f)
        items.append({"png": str(f), "x": ox, "y": oy, "start": round(offset + grp[0]["start"], 3),
                      "end": round(offset + grp[-1]["end"] + 0.15, 3)})
    m = outdir / "captions.json"
    m.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return m
