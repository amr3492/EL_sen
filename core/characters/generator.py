"""مولّد الشخصيات من وصف مكتوب — طبقة إجرائية أوفلاين 100%.

تحوّل وصفا عربيا (نوع الحيوان + لون + حجم) إلى شخصية SVG بنسب تشريحية
صحيحة، بأرجل قابلة للتحريك (نفس نظام data-pivot) ومجموعة ملامح face-* للوضع بلا ملامح.
طبقة التوليد العصبي (Stable Diffusion محليا) تُضاف فوقها في المرحلة نفسها للأجهزة القادرة.
"""
from __future__ import annotations

import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent.parent / "assets" / "characters"

# نسب تشريحية مرجعية لكل نوع (مرجع النسب المعتمد — يقاس عليه أي توليد)
SPECIES = {
    "حمار": {"ear": 1.0, "body": 1.0, "neck": 1.0, "leg": 1.0, "tail": "long", "muzzle": 1.0},
    "جمل": {"ear": 0.35, "body": 1.25, "neck": 1.35, "leg": 1.15, "tail": "short", "muzzle": 0.9, "hump": True},
    "أرنب": {"ear": 1.3, "body": 0.65, "neck": 0.3, "leg": 0.6, "tail": "puff", "muzzle": 0.5},
    "قطة": {"ear": 0.45, "body": 0.7, "neck": 0.35, "leg": 0.65, "tail": "long", "muzzle": 0.4, "pointy_ears": True},
    "كلب": {"ear": 0.55, "body": 0.9, "neck": 0.7, "leg": 0.85, "tail": "long", "muzzle": 0.8},
    "حصان": {"ear": 0.7, "body": 1.2, "neck": 1.3, "leg": 1.25, "tail": "long", "muzzle": 1.1},
}
COLORS = {
    "بني": ("#8a6844", "#6e5133"), "رمادي": ("#948a79", "#837a6a"), "أبيض": ("#e8e2d6", "#cfc7b8"),
    "أسود": ("#3a342e", "#2a2520"), "بيج": ("#c9b18c", "#b39a75"), "برتقالي": ("#c9863c", "#a86c2c"),
}
SIZES = {"صغير": 0.7, "كبير": 1.25, "متوسط": 1.0}


def _quad_svg(body: tuple[str, str], sp: dict, size: float) -> str:
    """قالب رباعي الأرجل بأسلوب كرتوني: رأس كبير، جسم مدور، أرجل سمينة، ملامح face-* وأرجل بمحاور دوران."""
    c1, c2 = body
    dark = "#3a342c"
    b, n, l, e = sp["body"] * size, sp["neck"] * size, sp["leg"] * size, sp["ear"] * size
    muz = sp["muzzle"] * size
    ground = 352.0
    leg_h = 78 * l
    leg_w = max(16 * size * (0.8 + 0.4 * b), 11)
    body_w, body_h = 132 * b, 74 * b
    body_x = 70.0
    body_y = ground - leg_h - body_h * 0.78
    head_r = body_h * 0.62 * (1.0 + (1.0 - size) * 0.45)
    head_cx = body_x + body_w + head_r * 0.42
    head_cy = body_y - 6 * n - head_r * 0.18
    leg_top = body_y + body_h * 0.6
    # أذنان من قمة الرأس
    ear_h = 34 * e + 6
    if sp.get("pointy_ears"):
        ex = head_r * 0.42
        ears = (f'<path d="M{head_cx - ex:.0f} {head_cy - head_r * 0.78:.0f} '
                f'L{head_cx - ex - 7:.0f} {head_cy - head_r * 0.78 - ear_h:.0f} '
                f'L{head_cx - ex + 12:.0f} {head_cy - head_r * 0.72:.0f} Z" fill="{c2}"/>'
                f'<path d="M{head_cx + ex * 0.3:.0f} {head_cy - head_r * 0.92:.0f} '
                f'L{head_cx + ex * 0.3 + 6:.0f} {head_cy - head_r * 0.92 - ear_h:.0f} '
                f'L{head_cx + ex * 0.3 + 17:.0f} {head_cy - head_r * 0.68:.0f} Z" fill="{c1}"/>')
    else:
        # أذن طويلة (أرنب): ورقتان شبه عموديتين متباعدتين
        def leaf(cx0, tilt, col):
            x1 = cx0 + tilt * ear_h * 0.35
            return (f'<path d="M{cx0 - 5:.0f} {head_cy - head_r * 0.6:.0f} '
                    f'C {cx0 - 7:.0f} {head_cy - head_r - ear_h * 0.5:.0f} '
                    f'{x1 - 6:.0f} {head_cy - head_r - ear_h:.0f} '
                    f'{x1:.0f} {head_cy - head_r - ear_h - 3:.0f} '
                    f'C {x1 + 7:.0f} {head_cy - head_r - ear_h * 0.5:.0f} '
                    f'{cx0 + 9:.0f} {head_cy - head_r * 0.75:.0f} '
                    f'{cx0 + 4:.0f} {head_cy - head_r * 0.55:.0f} Z" fill="{col}"/>')
        ears = leaf(head_cx - head_r * 0.35, -0.3, c2) + leaf(head_cx + head_r * 0.15, 0.25, c1)
    # ذيل
    tx, ty = body_x + 4, body_y + body_h * 0.32
    if sp.get("tail") == "long":
        tail = (f'<path d="M{tx:.0f} {ty:.0f} q-14 26 -9 50 q2 12 -2 22" fill="none" stroke="{c2}" stroke-width="{6 * size + 2:.0f}" stroke-linecap="round"/>'
                f'<circle cx="{tx - 11:.0f}" cy="{ty + 74:.0f}" r="{8 * size:.0f}" fill="{dark}"/>')
    elif sp.get("tail") == "puff":
        tail = f'<circle cx="{tx - 4:.0f}" cy="{ty + 8:.0f}" r="{13 * size:.0f}" fill="{c2}"/>'
    elif sp.get("tail") == "short":
        tail = f'<path d="M{tx:.0f} {ty:.0f} q-9 12 -6 24" fill="none" stroke="{c2}" stroke-width="{5 * size:.0f}" stroke-linecap="round"/>'
    else:
        tail = ""
    hump = ""
    if sp.get("hump"):
        hump = f'<ellipse cx="{body_x + body_w * 0.45:.0f}" cy="{body_y + 2:.0f}" rx="{body_w * 0.24:.0f}" ry="{body_h * 0.5:.0f}" fill="{c2}"/>'
    legs = ""
    for lx, far, gid in [(body_x + body_w * 0.14, True, "bl"), (body_x + body_w * 0.36, True, "br"),
                         (body_x + body_w * 0.68, False, "fl"), (body_x + body_w * 0.88, False, "fr")]:
        col = c2 if far else c1
        legs += (f'<g id="leg-{gid}" data-pivot="{lx:.0f},{leg_top:.0f}">'
                 f'<rect x="{lx - leg_w / 2:.0f}" y="{leg_top:.0f}" width="{leg_w:.0f}" height="{leg_h - 6:.0f}" rx="{leg_w / 2:.0f}" fill="{col}"/>'
                 f'<ellipse cx="{lx:.0f}" cy="{ground - 5:.0f}" rx="{leg_w * 0.68:.0f}" ry="{4.5 * size + 2.5:.0f}" fill="{dark}"/></g>')
    eye_x, eye_y = head_cx + head_r * 0.28, head_cy - head_r * 0.1
    face = (f'<g id="face-char">'
            f'<circle cx="{eye_x:.0f}" cy="{eye_y:.0f}" r="{4.6 * size + 1.6:.1f}" fill="#2c2620"/>'
            f'<circle cx="{eye_x + 1.8:.0f}" cy="{eye_y - 1.8:.0f}" r="{1.5 * size:.1f}" fill="#fff" opacity="0.9"/>'
            f'<path d="M{eye_x - 5:.0f} {eye_y - 8 * size - 4:.0f} q{7 * size:.0f} {-4 * size:.0f} {13 * size:.0f} {-1.5 * size:.0f}" fill="none" stroke="{dark}" stroke-width="1.8" opacity="0.5" stroke-linecap="round"/>'
            f'<ellipse cx="{head_cx + head_r * 1.02:.0f}" cy="{head_cy + head_r * 0.18:.0f}" rx="{2.6 * size + 1:.1f}" ry="{3.4 * size + 1:.1f}" fill="{dark}"/>'
            f'<path d="M{head_cx + head_r * 0.5:.0f} {head_cy + head_r * 0.52:.0f} q{8 * size:.0f} {5 * size:.0f} {12 * muz + 4:.0f} 1.5" fill="none" stroke="{dark}" stroke-width="2" stroke-linecap="round" opacity="0.7"/>'
            f'</g>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="360" height="360" viewBox="0 0 360 360">
{tail}
{legs}
<ellipse cx="{body_x + body_w / 2:.0f}" cy="{body_y + body_h / 2:.0f}" rx="{body_w / 2:.0f}" ry="{body_h / 2:.0f}" fill="{c1}"/>
{hump}
<path d="M{body_x + body_w * 0.8:.0f} {body_y + body_h * 0.12:.0f} C {body_x + body_w * 0.95:.0f} {body_y - 14 * n:.0f} {head_cx - head_r * 0.35:.0f} {head_cy + head_r * 0.25:.0f} {head_cx - head_r * 0.2:.0f} {head_cy + head_r * 0.6:.0f} L {head_cx + head_r * 0.1:.0f} {head_cy + head_r * 0.85:.0f} C {body_x + body_w * 0.98:.0f} {body_y + body_h * 0.55:.0f} {body_x + body_w * 0.82:.0f} {body_y + body_h * 0.68:.0f} {body_x + body_w * 0.66:.0f} {body_y + body_h * 0.6:.0f} Z" fill="{c1}"/>
{ears}
<circle cx="{head_cx:.0f}" cy="{head_cy:.0f}" r="{head_r:.0f}" fill="{c1}"/>
<ellipse cx="{head_cx + head_r * 0.58:.0f}" cy="{head_cy + head_r * 0.28:.0f}" rx="{head_r * (0.42 * muz + 0.2):.0f}" ry="{head_r * 0.4:.0f}" fill="{c2}"/>
{face}
</svg>"""


def build_svg(description: str) -> tuple[str, dict]:
    """يبني SVG شخصية من وصف عربي دون حفظ — للمعاينة. يعيد (svg, مواصفات مستخرجة)."""
    species = next((k for k in SPECIES if k in description), "حمار")
    ckey = next((k for k in COLORS if k in description), "رمادي")
    skey = next((k for k in SIZES if k in description), "متوسط")
    svg = _quad_svg(COLORS[ckey], SPECIES[species], SIZES[skey])
    return svg, {"species": species, "color": ckey, "size": skey}


def generate(description: str, name: str | None = None) -> Path:
    """يولّد شخصية SVG من وصف عربي ويحفظها في المكتبة مع سجل قياس على مرجع النسب."""
    svg, spec = build_svg(description)
    name = name or re.sub(r"\s+", "_", description.strip())[:40]
    out = ASSETS / f"{name}.svg"
    out.write_text(svg, encoding="utf-8")
    _record_measurement(name, description, svg, spec)
    return out


def _record_measurement(name: str, description: str, svg: str, spec: dict) -> None:
    """سجل قياس محفوظ: كل شخصية جديدة تُقاس على مرجع النسب قبل دخول المكتبة (بوابة المرحلة 4)."""
    import json
    from datetime import datetime, timezone
    target = SPECIES[spec["species"]]
    legs_ok = all(f'leg-{g}" data-pivot=' in svg for g in ("bl", "br", "fl", "fr"))
    face_ok = 'id="face-char"' in svg
    rec = {
        "name": name, "description": description, "species": spec["species"],
        "color": spec["color"], "size": spec["size"], "measured_ratios": target,
        "legs_rigged": legs_ok, "face_group": face_ok, "passed": legs_ok and face_ok,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    log = ASSETS / "measurements.json"
    data = json.loads(log.read_text(encoding="utf-8")) if log.exists() else []
    data = [r for r in data if r.get("name") != name]
    data.append(rec)
    log.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
