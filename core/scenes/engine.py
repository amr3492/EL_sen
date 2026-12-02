"""محرك المشاهد: يحوّل مواصفة المشهد إلى إطارات فيديو (SVG -> PNG frames).

الكاميرا مجرد تحويل (scale/translate) على كانفس المشهد:
    اللقطة تحدد مقياس الزوم الأساسي، الحركة تحرّكه مع الزمن.
الإضاءة طبقات شفافة فوق المشهد (تدرجات وفلاتر SVG).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

from ..project import Scene
from . import atmosphere as atm

ASSETS = Path(__file__).resolve().parent.parent.parent / "assets"


NEUTRAL_BG = {"desert_night": "desert", "oasis_day": "oasis"}


def _background(scene: Scene, t_sec: float) -> tuple[str, str]:
    """الخلفية بعد تطبيق وقت اليوم (سماء جديدة) وهز الأشجار بالريح."""
    name = scene.background
    tod = getattr(scene, "time_of_day", "auto")
    if tod in atm.TIMES:
        name = NEUTRAL_BG.get(name, name)
    vb, inner = _load(name, "backgrounds")
    if tod in atm.TIMES and "<!--SKY-->" in inner:
        inner = re.sub(r"<!--SKY-->.*?<!--/SKY-->", lambda m: atm.sky_svg(tod), inner, flags=re.S)
    weather = getattr(scene, "weather", "clear")
    def tree(m):
        px, py = m.group(1).split(",")
        ang = atm.wind_sway(weather, t_sec, phase=float(px) * 0.01)
        return f'<g transform="translate({px} {py}) skewX({ang:.2f}) translate(-{px} -{py})">'
    inner = re.sub(r'<g class="tree" data-pivot="([^"]+)">', tree, inner)
    return vb, inner


def _load(name: str, kind: str) -> tuple[str, str]:
    """يعيد (viewBox, المحتوى الداخلي) لأصل SVG من المكتبة."""
    path = ASSETS / kind / f"{name}.svg"
    if not path.exists():
        return "0 0 1080 1920", ""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"<svg([^>]*)>(.*)</svg>", text, re.S)
    if not m:
        return "0 0 1080 1920", ""
    vb = re.search(r'viewBox="([^"]+)"', m.group(1))
    return (vb.group(1) if vb else "0 0 1080 1920"), m.group(2)

# مقياس الكادر لكل نوع لقطة (1 = المشهد كامل)
SHOT_ZOOM = {"establishing": 0.9, "wide": 1.0, "medium": 1.35, "close": 1.9, "extreme_close": 2.6}
# إزاحة بؤرة الكادر لكل زاوية: (dx, dy) نسبة من المقاس
ANGLE_OFFSET = {"eye_level": (0, 0), "high": (0, 0.12), "low": (0, -0.12), "top": (0, 0.3), "dutch": (0.06, 0)}
ANGLE_ROTATE = {"dutch": 6.0}


@dataclass
class CameraKey:
    """موضع الكاميرا في لحظة t (0..1 داخل المشهد)."""
    zoom: float
    cx: float
    cy: float
    rotate: float = 0.0


def _ease(t: float) -> float:
    """تنعيم حركة الكاميرا (smoothstep): بداية ونهاية هادئة."""
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def camera_at(scene: Scene, t: float) -> CameraKey:
    base = SHOT_ZOOM.get(scene.shot, 1.0)
    ox, oy = ANGLE_OFFSET.get(scene.angle, (0, 0))
    cx, cy = 0.5 + ox, 0.5 + oy
    zoom = base
    t = _ease(t)
    m = scene.move
    if m in ("zoom_in", "push_in"):
        zoom = base * (1 + 0.25 * t)
    elif m in ("zoom_out", "pull_out"):
        zoom = base * (1.25 - 0.25 * t)
    elif m == "pan_right":
        cx = 0.35 + 0.3 * t
    elif m == "pan_left":
        cx = 0.65 - 0.3 * t
    elif m == "tilt_up":
        cy = 0.62 - 0.24 * t
    elif m == "tilt_down":
        cy = 0.38 + 0.24 * t
    elif m == "tracking" and scene.actors:
        a = scene.actors[0]
        cx, cy = a.x, a.y - 0.15
    return CameraKey(zoom=zoom, cx=cx, cy=cy, rotate=ANGLE_ROTATE.get(scene.angle, 0.0))


MOTIONS = ("idle", "walk", "run", "jump", "sit", "nod")


def _animate_character(inner: str, motion: str, t: float) -> str:
    """يحرّك أرجل الشخصية حول محاورها: مشي/جري دوراني، قفز منكمش، جلوس بثني الخلفيتين."""
    def rot(angle_fn):
        def sub(m: re.Match) -> str:
            leg, px, py = m.group(1), float(m.group(2)), float(m.group(3))
            angle = angle_fn(leg, t)
            if abs(angle) < 0.05:
                return m.group(0)
            return f'<g id="{leg}" transform="rotate({angle:.1f} {px} {py})">'
        return re.sub(r'<g id="(leg-[a-z]+)" data-pivot="([\d.]+),([\d.]+)">', sub, inner)
    if motion in ("walk", "run"):
        amp = 10.0 if motion == "walk" else 16.0
        strides = 3 if motion == "walk" else 5
        return rot(lambda leg, tt: amp * math.sin(2 * math.pi * strides * tt + (0.0 if leg in ("leg-bl", "leg-fr") else math.pi)))
    if motion == "jump":
        return rot(lambda leg, tt: -14.0 if leg.startswith("leg-f") else 12.0)
    if motion == "sit":
        return rot(lambda leg, tt: -52.0 if leg.startswith("leg-b") else 0.0)
    return inner


def _strip_faces(inner: str) -> str:
    """وضع بلا ملامح: يحذف مجموعات العناصر المعلّمة face-* من الشخصية."""
    return re.sub(r'<g id="face-[^"]*">.*?</g>', "", inner, flags=re.S)


def scene_to_svg(scene: Scene, width: int, height: int, t: float = 0.0, faceless: bool = False) -> str:
    """يرسم إطارا واحدا SVG كاملا مستقلا (أصول مضمّنة، جاهز للتحويل لصورة)."""
    cam = camera_at(scene, t)
    vw, vh = width / cam.zoom, height / cam.zoom
    # تثبيت الكادر داخل حدود المشهد حتى لا تظهر مناطق فارغة
    vx = min(max(cam.cx * width - vw / 2, 0), max(width - vw, 0))
    vy = cam.cy * height - vh / 2
    # منطقة آمنة للترجمة: أقدام الشخصيات لا تنزل عن 0.82 من ارتفاع الشاشة
    for a in scene.actors:
        vy = max(vy, a.y * height - 0.82 * vh)
    vy = min(max(vy, 0.0), max(height - vh, 0.0))
    dur = scene.duration or 4.0
    t_sec = t * dur
    weather = getattr(scene, "weather", "clear")
    tod = getattr(scene, "time_of_day", "auto")
    bgv = _background(scene, t_sec)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="{vx:.1f} {vy:.1f} {vw:.1f} {vh:.1f}">',
        f'<g transform="rotate({cam.rotate} {cam.cx*width} {cam.cy*height})">',
        f'<svg x="0" y="0" width="{width}" height="{height}" viewBox="{bgv[0]}" preserveAspectRatio="xMidYMid slice">{bgv[1]}</svg>',
    ]
    for a in scene.actors:
        ax, ay = a.x * width, a.y * height
        bob = 0.0
        rot = 0.0
        if a.motion in ("walk", "run"):  # مشي: يتحرك عبر الكادر مع ارتداد خفيف
            span = 0.22 if a.motion == "walk" else 0.38
            ax = (a.x - span / 2 + span * t) * width
            bob = -abs(math.sin(t * (6 if a.motion == "walk" else 10) * 3.14159)) * 8
        elif a.motion == "jump":  # قفزات متتالية بقوس جيبي
            bob = -abs(math.sin(t * 3 * 3.14159)) * 46
        elif a.motion == "sit":  # جلوس: الجسم ينزل قليلا والخلفيتان تنثنيان (في _animate_character)
            bob = 10.0
        elif a.motion == "nod":  # إيماءة: ميل أمامي خفيف متكرر حول الأقدام
            rot = 5.0 * math.sin(2 * 3.14159 * 2 * t)
        elif a.motion == "idle":  # تنفس خفيف
            bob = -2.0 * math.sin(2 * 3.14159 * t)
        rot += atm.wind_sway(weather, t_sec, phase=a.x * 3.0) * 0.8
        flip = " scale(-1 1)" if a.flip else ""
        vb, cinner = _load(a.character, "characters")
        if faceless:
            cinner = _strip_faces(cinner)
        parts.append(
            f'<g transform="translate({ax:.1f} {ay + bob:.1f}){flip} rotate({rot:.1f} 0 -352) scale({a.scale})">'
            f'<svg x="-180" y="-360" width="360" height="360" viewBox="{vb}">{_animate_character(cinner, a.motion, t)}</svg></g>'
        )
    parts.append("</g>")
    if tod in atm.TIMES:
        parts.append(atm.tint_svg(tod, width, height))
    wa = [(a.x * width, a.y * height, a.scale, a.flip) for a in scene.actors]
    ws = atm.weather_svg(weather, width, height, t_sec, wa)
    if ws:
        parts.append(ws)
    for fx in scene.lighting:
        if tod in atm.TIMES and fx in ("day", "night"):
            continue  # وقت اليوم المختار يحل محل إضاءة نهار/ليل القديمة
        fx_vb, fx_inner = _load(fx, "fx")
        parts.append(f'<svg x="0" y="0" width="{width}" height="{height}" viewBox="{fx_vb}" preserveAspectRatio="xMidYMid slice">{fx_inner}</svg>')
    if scene.title:
        # عنوان سينمائي: يظهر تدريجيا في أول ثانية؛ مكانه وخطه قابلان للتحكم الدقيق
        opacity = min(t / 0.15, 1.0) if t < 0.15 else 1.0
        tx = width * scene.title_x / 100 if scene.title_x is not None else width / 2
        ty = height * scene.title_y / 100 if scene.title_y is not None else height * 0.34
        tfont = getattr(scene, "title_font", "") or "Noto Kufi Arabic"
        parts.append(
            f'<text x="{tx:.0f}" y="{ty:.0f}" text-anchor="middle" opacity="{opacity:.2f}" '
            f'font-family="{tfont}" font-weight="700" font-size="{height*0.052:.0f}" fill="#fdf6e3" '
            f'stroke="#1a1430" stroke-width="{height*0.004:.0f}" paint-order="stroke" '
            f'letter-spacing="1">{scene.title}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)
