"""الغلاف الجوي: وقت اليوم (سماء + ضوء) والطقس (مؤثرات بصرية متحركة).

كله SVG بسيط (أشكال + تدرجات + شفافية) عشان يرندر بأي محرك. الأنيميشن دالة في
الزمن بالثواني؛ العشوائية حتمية (نفس الإطار = نفس الشكل) فالفيديو ثابت بين الرندرات.
"""
from __future__ import annotations

import math

# --------------------------------------------------------------------------
# وقت اليوم
# --------------------------------------------------------------------------
# sky: نقاط التدرج من القمة للأفق | body: (نوع، x, y, نصف قطر، لون، لون الهالة) بإحداثيات الخلفية 1080x1920
# stars: شفافية النجوم | tint: (لون، شفافية) فوق المشهد كله | vig: قتامة الأطراف | clouds: كثافة السحب
TIMES = {
    "dawn":      dict(sky=["#1d2548", "#4b4a86", "#c77a94", "#ffc79a"], body=("sun", 300, 1000, 70, "#ffe2b8", "#ffb48a"), stars=0.35, tint=("#ff9eb0", 0.12), vig=0.25, clouds=0.25),
    "sunrise":   dict(sky=["#3a4f94", "#c9748a", "#ff9f66", "#ffd896"], body=("sun", 330, 1030, 100, "#fff0c0", "#ffb15c"), stars=0.0, tint=("#ffa060", 0.16), vig=0.18, clouds=0.35),
    "morning":   dict(sky=["#3f86d0", "#7ab6e6", "#bfe0f4", "#f2ecd2"], body=("sun", 380, 520, 70, "#fff7d8", "#fff0b0"), stars=0.0, tint=("#fff2c8", 0.06), vig=0.10, clouds=0.45),
    "noon":      dict(sky=["#1f68c0", "#4f9be0", "#97cbf0", "#d6ecf8"], body=("sun", 540, 230, 66, "#ffffff", "#fff6c8"), stars=0.0, tint=("#ffffff", 0.0), vig=0.08, clouds=0.4),
    "afternoon": dict(sky=["#2f78c8", "#69a9e0", "#aed3ef", "#eadfbe"], body=("sun", 760, 420, 72, "#fff3c4", "#ffe49a"), stars=0.0, tint=("#ffe2a8", 0.08), vig=0.12, clouds=0.4),
    "golden":    dict(sky=["#496fb0", "#e0a070", "#ffb866", "#ffe09a"], body=("sun", 800, 760, 96, "#fff0b8", "#ffa94a"), stars=0.0, tint=("#ffb347", 0.20), vig=0.22, clouds=0.35),
    "sunset":    dict(sky=["#2e2f6e", "#a2457a", "#f2663f", "#ffb257"], body=("sun", 840, 1000, 122, "#ffd08a", "#ff6a35"), stars=0.05, tint=("#ff6a3d", 0.24), vig=0.30, clouds=0.40),
    "dusk":      dict(sky=["#0f1536", "#3a2f72", "#8a4a86", "#e58a6a"], body=("sun", 860, 1090, 60, "#ffb98a", "#d9608a"), stars=0.45, tint=("#5a4a9a", 0.30), vig=0.38, clouds=0.25),
    "night":     dict(sky=["#050914", "#0c1633", "#1b2552", "#3a3a68"], body=("moon", 800, 300, 90, "#fdf6dc", "#e8e2c0"), stars=0.95, tint=("#0b1440", 0.42), vig=0.45, clouds=0.12),
    "midnight":  dict(sky=["#02040a", "#050a1c", "#0a1230", "#161d42"], body=("moon", 330, 230, 80, "#e8ecff", "#aab8f0"), stars=1.0, tint=("#050a28", 0.55), vig=0.55, clouds=0.06),
    "overcast":  dict(sky=["#6e7782", "#8e98a2", "#aeb6bd", "#c9ced0"], body=None, stars=0.0, tint=("#8a94a0", 0.22), vig=0.20, clouds=0.9),
    "indoor":    dict(sky=["#24160f", "#3b2418", "#5a3822", "#7a4e2c"], body=None, stars=0.0, tint=("#ffb86b", 0.20), vig=0.50, clouds=0.0),
}
TIME_IDS = list(TIMES)


def _r(i: int, salt: int = 0) -> float:
    """عشوائية حتمية 0..1."""
    v = math.sin(i * 12.9898 + salt * 78.233) * 43758.5453
    return v - math.floor(v)


def _cloud(cx: float, cy: float, s: float, fill: str, op: float) -> str:
    return (f'<g fill="{fill}" opacity="{op:.2f}"><ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{110*s:.0f}" ry="{30*s:.0f}"/>'
            f'<ellipse cx="{cx+70*s:.0f}" cy="{cy-18*s:.0f}" rx="{80*s:.0f}" ry="{28*s:.0f}"/>'
            f'<ellipse cx="{cx-60*s:.0f}" cy="{cy-12*s:.0f}" rx="{70*s:.0f}" ry="{24*s:.0f}"/></g>')


def sky_svg(tod: str) -> str:
    """سماء كاملة (بإحداثيات الخلفية 1080×1920) لوقت اليوم المطلوب."""
    p = TIMES[tod]
    stops = p["sky"]
    n = len(stops)
    gs = "".join(f'<stop offset="{i/(n-1):.2f}" stop-color="{c}"/>' for i, c in enumerate(stops))
    out = [f'<defs><linearGradient id="tsky" x1="0" y1="0" x2="0" y2="1">{gs}</linearGradient>',
           '<radialGradient id="tglow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#fff" stop-opacity="0.9"/>'
           '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>',
           '<rect width="1080" height="1100" fill="url(#tsky)"/>',
           f'<rect y="1000" width="1080" height="920" fill="{stops[-1]}"/>']
    if p["stars"] > 0:
        out.append(f'<g fill="#ffffff" opacity="{p["stars"]:.2f}">')
        for i in range(90):
            x, y = _r(i, 1) * 1080, _r(i, 2) * 900
            out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{0.8 + _r(i, 3) * 1.8:.1f}" opacity="{0.4 + _r(i, 4) * 0.6:.2f}"/>')
        out.append("</g>")
    b = p["body"]
    if b:
        kind, x, y, r, col, glow = b
        out.append(f'<circle cx="{x}" cy="{y}" r="{r*3.6:.0f}" fill="{glow}" opacity="0.30"/>')
        out.append(f'<circle cx="{x}" cy="{y}" r="{r*2.0:.0f}" fill="{glow}" opacity="0.35"/>')
        out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>')
        if kind == "moon":
            out.append(f'<g fill="#d8cca4" opacity="0.5"><circle cx="{x-r*0.3:.0f}" cy="{y-r*0.2:.0f}" r="{r*0.16:.0f}"/>'
                       f'<circle cx="{x+r*0.28:.0f}" cy="{y+r*0.25:.0f}" r="{r*0.11:.0f}"/></g>')
    cl = p["clouds"]
    if cl > 0:
        cloud_col = "#ffffff" if tod not in ("night", "midnight", "dusk") else "#3a4470"
        if tod in ("sunset", "golden", "sunrise", "dawn"):
            cloud_col = "#ffd0b0"
        if tod == "overcast":
            cloud_col = "#d9dde0"
        for i in range(int(3 + cl * 7)):
            out.append(_cloud(_r(i, 5) * 1080, 160 + _r(i, 6) * 640, 0.8 + _r(i, 7) * 1.4, cloud_col, min(0.28 + cl * 0.5, 0.95) * (0.6 + 0.4 * _r(i, 8))))
    if tod == "indoor":
        out.append('<rect x="120" y="260" width="360" height="460" rx="10" fill="#f3c27a" opacity="0.30"/>'
                   '<rect x="130" y="270" width="340" height="440" rx="6" fill="none" stroke="#2a190f" stroke-width="10"/>'
                   '<line x1="300" y1="270" x2="300" y2="710" stroke="#2a190f" stroke-width="8"/>'
                   '<circle cx="800" cy="260" r="260" fill="#ffc46b" opacity="0.18"/>')
    return "".join(out)


def tint_svg(tod: str, width: int, height: int) -> str:
    """طبقة لون + إظلام أطراف تغطي الكادر (فوق الشخصيات)."""
    p = TIMES[tod]
    col, op = p["tint"]
    s = ""
    if op > 0:
        s += f'<rect width="{width}" height="{height}" fill="{col}" opacity="{op}"/>'
    if p["vig"] > 0:
        s += (f'<defs><radialGradient id="tvig" cx="0.5" cy="0.45" r="0.85"><stop offset="0.5" stop-color="#000" stop-opacity="0"/>'
              f'<stop offset="1" stop-color="#000" stop-opacity="{p["vig"]}"/></radialGradient></defs>'
              f'<rect width="{width}" height="{height}" fill="url(#tvig)"/>')
    return s


# --------------------------------------------------------------------------
# الطقس
# --------------------------------------------------------------------------
WEATHER_IDS = ["clear", "sunny", "hot", "cold", "windy", "rain", "storm", "fog", "snow", "sandstorm", "cloudy"]
# ريح تهز الأشجار والشخصيات
WINDY = {"windy": 1.0, "storm": 1.2, "sandstorm": 1.4, "rain": 0.25}


def wind_sway(weather: str, t_sec: float, phase: float = 0.0) -> float:
    """زاوية ميل (درجات) للأشجار/الشخصيات في الريح."""
    k = WINDY.get(weather, 0.0)
    if not k:
        return 0.0
    return k * (3.2 * math.sin(t_sec * 2.6 + phase) + 1.4 * math.sin(t_sec * 5.1 + phase * 2.0) + 2.0)


def _streaks(n, w, h, t, speed, dx, length, color, op, wid, salt=0):
    out = [f'<g stroke="{color}" stroke-width="{wid}" stroke-linecap="round" opacity="{op}">']
    for i in range(n):
        x0 = _r(i, salt + 1) * (w + abs(dx) * 2) - (abs(dx) if dx > 0 else 0)
        sp = speed * (0.75 + 0.5 * _r(i, salt + 2))
        y = (_r(i, salt + 3) * (h + length) + t * sp) % (h + length) - length
        x = x0 + dx * (y / max(h, 1)) * 0.0 + (y / max(sp, 1)) * 0
        ln = length * (0.6 + 0.8 * _r(i, salt + 4))
        out.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x + dx * ln / length:.0f}" y2="{y + ln:.0f}"/>')
    out.append("</g>")
    return "".join(out)


def _hstreaks(n, w, h, t, speed, length, color, op, wid, y0=0.0, y1=1.0, salt=0):
    out = [f'<g stroke="{color}" stroke-width="{wid}" stroke-linecap="round" opacity="{op}">']
    for i in range(n):
        sp = speed * (0.7 + 0.6 * _r(i, salt + 2))
        x = (_r(i, salt + 1) * (w + length) + t * sp) % (w + length) - length
        y = (y0 + (y1 - y0) * _r(i, salt + 3)) * h
        ln = length * (0.5 + _r(i, salt + 4))
        out.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x + ln:.0f}" y2="{y + (_r(i, salt + 5) - 0.5) * 8:.0f}"/>')
    out.append("</g>")
    return "".join(out)


def _fog_bands(w, h, t, op, color="#e6ebef", n=6):
    s = f'<defs><linearGradient id="fogg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{color}" stop-opacity="0"/><stop offset="0.5" stop-color="{color}" stop-opacity="1"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
    for i in range(n):
        yy = (0.38 + 0.11 * i) * h
        dx = math.sin(t * 0.35 + i * 1.7) * w * 0.06 + (t * 14 * (1 if i % 2 else -1))
        s += f'<rect x="{-w*0.2+dx:.0f}" y="{yy-h*0.07:.0f}" width="{w*1.4:.0f}" height="{h*0.14:.0f}" fill="url(#fogg)" opacity="{op*(0.7+0.3*_r(i,9)):.2f}"/>'
    return s


def weather_svg(weather: str, width: int, height: int, t_sec: float, actors=None) -> str:
    """مؤثرات الطقس فوق المشهد (إحداثيات الشاشة). actors: قائمة (x, y, scale, flip) لبخار النفس."""
    w, h, t = width, height, t_sec
    k = h / 1920.0
    if weather in ("", "clear"):
        return ""
    s = ""
    if weather == "sunny":
        s += f'<rect width="{w}" height="{h}" fill="#fff2b0" opacity="0.07"/>'
        s += '<g fill="#fff6c8">'
        for i in range(5):
            a = 0.2 + i * 0.12 + 0.02 * math.sin(t * 0.8 + i)
            x0 = w * 0.85
            s += f'<polygon points="{x0:.0f},0 {x0 - w*(a+0.09):.0f},{h*0.9:.0f} {x0 - w*a:.0f},{h*0.9:.0f}" opacity="{0.05 + 0.025 * math.sin(t * 1.3 + i):.3f}"/>'
        s += "</g>"
        s += f'<circle cx="{w*0.85:.0f}" cy="0" r="{w*0.3:.0f}" fill="#fff6c8" opacity="0.18"/>'
    elif weather == "hot":
        s += f'<rect width="{w}" height="{h}" fill="#ffa43a" opacity="0.13"/>'
        for i in range(9):
            yy = (0.48 + i * 0.035) * h
            amp = 5 * k + 3 * k * i / 9
            d = f"M0 {yy:.0f} " + " ".join(
                f"L{x:.0f} {yy + amp * math.sin(x / (60 * k + 1) + t * 4.0 + i):.1f}" for x in range(0, int(w) + 40, 40))
            s += f'<path d="{d}" fill="none" stroke="#fff4d6" stroke-width="{3*k+1:.1f}" opacity="{0.20 - i * 0.012:.2f}"/>'
        s += f'<rect y="{h*0.46:.0f}" width="{w}" height="{h*0.3:.0f}" fill="#ffe8b0" opacity="{0.07 + 0.03 * math.sin(t * 3):.3f}"/>'
    elif weather == "cold":
        s += f'<rect width="{w}" height="{h}" fill="#b8dcff" opacity="0.16"/>'
        s += (f'<defs><radialGradient id="frost" cx="0.5" cy="0.5" r="0.75"><stop offset="0.55" stop-color="#e8f4ff" stop-opacity="0"/>'
              f'<stop offset="1" stop-color="#e8f4ff" stop-opacity="0.55"/></radialGradient></defs><rect width="{w}" height="{h}" fill="url(#frost)"/>')
        for i in range(40):
            x = _r(i, 31) * w
            y = ((_r(i, 32) * h) - t * 12 * k * (0.5 + _r(i, 33))) % h
            s += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{(1 + 2 * _r(i, 34)) * k + 0.6:.1f}" fill="#ffffff" opacity="{0.25 + 0.5 * abs(math.sin(t * 2 + i)):.2f}"/>'
        for (ax, ay, sc, flip) in (actors or []):
            hx = ax + (-1 if flip else 1) * 95 * sc * k * (w / (1080 * k))  # قرب الفم
            hy = ay - 262 * sc * (h / 1920) * 1.0
            for j in range(4):
                ph = (t * 0.9 + j / 4.0) % 1.0
                rr = (10 + 34 * ph) * sc * (h / 1920) * 1.6
                px = hx + (-1 if flip else 1) * ph * 70 * sc * (h / 1920) * 1.6
                py = hy - ph * 36 * sc * (h / 1920) * 1.6
                s += f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{rr:.0f}" fill="#ffffff" opacity="{0.42 * (1 - ph):.2f}"/>'
    elif weather == "windy":
        s += f'<rect width="{w}" height="{h}" fill="#d8d4c0" opacity="0.05"/>'
        s += _hstreaks(26, w, h, t, 900 * k + 200, 260 * k + 60, "#ffffff", 0.35, 2 * k + 1, 0.15, 0.85, salt=40)
        s += _hstreaks(40, w, h, t, 1300 * k + 300, 18 * k + 8, "#d9c394", 0.55, 3 * k + 1.2, 0.55, 0.95, salt=60)
    elif weather in ("rain", "storm"):
        heavy = weather == "storm"
        s += f'<rect width="{w}" height="{h}" fill="{"#1b2233" if heavy else "#4a5b70"}" opacity="{0.38 if heavy else 0.22}"/>'
        s += (f'<defs><linearGradient id="stormclouds" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#10131c" stop-opacity="{0.85 if heavy else 0.55}"/>'
              f'<stop offset="1" stop-color="#10131c" stop-opacity="0"/></linearGradient></defs><rect width="{w}" height="{h*0.4:.0f}" fill="url(#stormclouds)"/>')
        n = 150 if heavy else 90
        sl = -(60 if heavy else 28) * k
        s += _streaks(n, w, h, t, (2600 if heavy else 1800) * k, sl, 70 * k + 14, "#cfe0f5", 0.5 if heavy else 0.42, 2 * k + 0.8, salt=70)
        s += _streaks(n // 2, w, h, t, (2000 if heavy else 1400) * k, sl, 40 * k + 10, "#e8f1ff", 0.30, 1.5 * k + 0.6, salt=90)
        s += f'<rect y="{h*0.82:.0f}" width="{w}" height="{h*0.18:.0f}" fill="#9fb4c8" opacity="0.10"/>'
        if heavy:
            # برق: ومضة كل ~2.7 ثانية
            ph = (t % 2.7)
            if ph < 0.22:
                a = 0.55 * (1 - ph / 0.22) * (1 if ph < 0.08 or ph > 0.12 else 0.5)
                s += f'<rect width="{w}" height="{h}" fill="#e8f0ff" opacity="{a:.2f}"/>'
                bx = (0.25 + 0.5 * _r(int(t / 2.7), 5)) * w
                pts = [(bx, 0)]
                for j in range(1, 7):
                    pts.append((pts[-1][0] + (_r(j + int(t / 2.7) * 7, 6) - 0.5) * 120 * k, j * h * 0.075))
                d = " ".join(f"{x:.0f},{y:.0f}" for x, y in pts)
                s += f'<polyline points="{d}" fill="none" stroke="#ffffff" stroke-width="{5*k+1.5:.1f}" opacity="{min(1.0, a * 2):.2f}" stroke-linejoin="round"/>'
    elif weather == "fog":
        s += f'<rect width="{w}" height="{h}" fill="#cfd6dc" opacity="0.30"/>'
        s += _fog_bands(w, h, t, 0.55)
    elif weather == "snow":
        s += f'<rect width="{w}" height="{h}" fill="#dbe8ff" opacity="0.18"/>'
        s += (f'<defs><linearGradient id="snowg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/>'
              f'<stop offset="1" stop-color="#ffffff" stop-opacity="0.55"/></linearGradient></defs><rect y="{h*0.45:.0f}" width="{w}" height="{h*0.55:.0f}" fill="url(#snowg)"/>')
        for i in range(150):
            r0 = _r(i, 11)
            sz = (1.5 + 4.5 * r0) * k + 0.8
            sp = (70 + 160 * r0) * k
            x = (_r(i, 12) * w + math.sin(t * (0.8 + r0) + i) * 28 * k) % w
            y = (_r(i, 13) * (h + 40) + t * sp) % (h + 40) - 20
            s += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{sz:.1f}" fill="#ffffff" opacity="{0.55 + 0.4 * r0:.2f}"/>'
    elif weather == "sandstorm":
        s += f'<rect width="{w}" height="{h}" fill="#c98a35" opacity="0.46"/>'
        s += f'<rect y="{h*0.35:.0f}" width="{w}" height="{h*0.65:.0f}" fill="#b5772a" opacity="0.22"/>'
        s += _hstreaks(60, w, h, t, 2200 * k + 500, 160 * k + 40, "#e9c27a", 0.55, 3 * k + 1.2, 0.0, 1.0, salt=110)
        s += _hstreaks(90, w, h, t, 3000 * k + 700, 22 * k + 8, "#f3d9a0", 0.6, 2.4 * k + 1, 0.0, 1.0, salt=130)
        s += _fog_bands(w, h, t * 3, 0.35, "#d9a860", n=5)
    elif weather == "cloudy":
        s += f'<rect width="{w}" height="{h}" fill="#9aa3ad" opacity="0.18"/>'
        for i in range(7):
            cx = ((_r(i, 21) * (w + 500)) + t * (14 + 9 * _r(i, 22)) * k * 3) % (w + 500) - 250
            cy = (0.06 + 0.3 * _r(i, 23)) * h
            sc = (0.9 + 1.5 * _r(i, 24)) * w / 1080
            s += _cloud(cx, cy, sc * 1.4, "#e9edf0" if i % 2 else "#c3cad1", 0.8)
    return s
