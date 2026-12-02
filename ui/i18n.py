"""ترجمة واجهة EL_sen: عربي (RTL) / English (LTR) مع حفظ الاختيار.

الفكرة: كود الواجهة مكتوب بالعربي (المرجع)، وعند اختيار English تمر كل نصوص
Qt (تسميات، أزرار، تلميحات، رسائل الحالة، حوارات الملفات) عبر tr() قبل ما تظهر.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from PySide6.QtCore import Qt

SETTINGS = Path.home() / ".el_sen" / "settings.json"
_state = {"lang": "ar", "theme": "dark"}


def load() -> dict:
    try:
        _state.update(json.loads(SETTINGS.read_text(encoding="utf-8")))
    except Exception:
        pass
    return _state


def save() -> None:
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(_state), encoding="utf-8")


def lang() -> str:
    return _state["lang"]


def set_lang(v: str) -> None:
    _state["lang"] = v if v in ("ar", "en") else "ar"
    save()


def theme() -> str:
    return _state["theme"]


def set_theme(v: str) -> None:
    _state["theme"] = "light" if v == "light" else "dark"
    save()


def direction():
    return Qt.RightToLeft if lang() == "ar" else Qt.LeftToRight


EN = {
    # --- الرأس والمشروع ---
    "EL_sen — استوديو الحكايات": "EL_sen — Story Studio",
    "استوديو الحكايات": "Story Studio",
    "مشروع جديد": "New project", "فتح مشروع…": "Open project…", "حفظ المشروع": "Save project",
    "🎚 استوديو الصوت": "🎚 Audio Studio", "🎞 أدوات الفيديو": "🎞 Video Tools", "🎭 استوديو الشخصيات": "🎭 Character Studio",
    "المشاهد": "Scenes", "المعاينة": "Preview", "+ مشهد جديد": "+ New scene",
    "معاينة سريعة 540×960": "Quick preview 540×960", "تصدير كامل 1080×1920": "Full export 1080×1920",
    "🎬 رندر الفيديو": "🎬 Render video", "🖼 معاينة المشهد الحالي": "🖼 Preview current scene",
    "لا معاينة بعد": "No preview yet", "▶ فتح الفيديو": "▶ Open video",
    # --- محرر المشهد ---
    "السكريبت — كلام الراوي في المشهد": "Script — narrator text for this scene",
    "اكتب كلام المشهد هنا بالمصري…": "Write the scene narration here…",
    "صوت المشهد (اختياري — الافتراضي صوت المشروع)": "Scene voice (optional — default is the project voice)",
    "افتراضي (صوت المشروع)": "Default (project voice)",
    "الكاميرا": "Camera", "اللقطة": "Shot", "الزاوية": "Angle", "الحركة": "Movement",
    "الخلفية والإضاءة والانتقال": "Background, lighting and transition",
    "الخلفية": "Background", "الإضاءة": "Lighting", "الانتقال": "Transition", "المدة": "Duration",
    "المدة ثواني (فارغ = تلقائي من الصوت)": "Duration in seconds (empty = auto from audio)",
    "الشخصيات في المشهد": "Characters in scene", "الحجم": "Size", "تطبيق": "Apply",
    "العنوان الظاهر على المشهد": "On-screen scene title",
    "مكان العنوان x %": "Title position x %", "y %": "y %",
    "مقطع خارجي (اختياري)": "External clip (optional)",
    "مسار فيديو مولّد أو مستورد يحل محل الرسم…": "Path of a generated or imported video that replaces the drawing…",
    "حفظ المشهد": "Save scene",
    "وضع بلا ملامح (شخصيات بلا وجه)": "Faceless mode (characters without faces)",
    "🌙 ليل / ☀ نهار": "🌙 Night / ☀ Day", "تبديل المشهد بين نهار وليل (الإضاءة والسماء)": "Switch this scene between day and night (lighting and sky)",
    # --- اللقطات والزوايا ---
    "تأسيسية": "Establishing", "واسعة": "Wide", "متوسطة": "Medium", "قريبة": "Close", "قريبة جدا": "Extreme close",
    "مستوى النظر": "Eye level", "علوية": "High", "سفلية": "Low", "من فوق": "Top-down", "مائلة": "Dutch tilt",
    "ثابتة": "Static", "تقريب": "Push in", "إبعاد": "Pull out", "مسح يمين": "Pan right", "مسح يسار": "Pan left",
    "إمالة لفوق": "Tilt up", "إمالة لتحت": "Tilt down", "تتبع": "Tracking",
    "نهار": "Day", "ليل": "Night", "ذهبي": "Golden hour", "نور": "Light rays", "ضباب": "Fog", "غبار": "Dust",
    "توهج": "Glow", "عمق ميدان": "Depth of field",
    "قص مباشر": "Cut", "تلاشي": "Fade", "ذوبان": "Dissolve", "مسح": "Wipe", "انزلاق": "Slide", "إيريس": "Iris", "تلاشي أسود": "Fade to black",
    "تلقائي": "Auto", "سينمائي": "Cinematic", "كرتوني": "Cartoon", "وثائقي": "Documentary", "حكواتي": "Storyteller",
    "ليلي درامي": "Dramatic night", "مخصص": "Custom",
    "وقوف": "Stand", "مشي": "Walk", "جري": "Run", "قفز": "Jump", "جلوس": "Sit", "إيماءة": "Nod",
    # --- الإعدادات ---
    "صوت الراوي": "Narrator voice", "أوفلاين": "offline", "أونلاين": "online",
    "إعدادات المشروع": "Project settings", "ستايل التصوير": "Visual style", "أبعاد الفيديو": "Video size",
    "معدل الإطارات": "Frame rate", "موسيقى خلفية (اختياري)": "Background music (optional)",
    "مسار ملف موسيقى…": "Music file path…", "شكل الترجمة": "Caption style", "إظهار الترجمة": "Show captions",
    "حجم الخط (64 افتراضي)": "Font size (64 default)", "لون الخط #FFFFFF": "Font color #FFFFFF",
    "تحميل خط…": "Load font…", "x % (فارغ=تلقائي)": "x % (empty = auto)", "y % (فارغ=تلقائي)": "y % (empty = auto)",
    "أسفل": "Bottom", "وسط": "Center", "أعلى": "Top",
    "المساعدة التلقائية": "Auto assist", "تشغيل المساعدة التلقائية كلها": "Turn on all auto assists",
    "تحسين تلقائي للصورة": "Auto image enhance", "تنقية الصوت من الضوضاء": "Audio noise removal",
    "كابشن تلقائي": "Auto captions", "موازنة الألوان والصوت": "Color and audio balance",
    "فحوص جودة قبل التصدير": "Quality checks before export",
    "اختار ملف خط": "Choose a font file", "خطوط (*.ttf *.otf)": "Fonts (*.ttf *.otf)",
    "اختار ملف موسيقى": "Choose a music file", "صوت (*.mp3 *.wav *.m4a *.ogg)": "Audio (*.mp3 *.wav *.m4a *.ogg)",
    "اختار فولدر المشروع": "Choose the project folder",
    # --- رسائل الحالة ---
    "بدء الرندر…": "Starting render…", "مشروع جديد جاهز.": "New project ready.", "تم تحديث الشخصية.": "Character updated.",
    "معاينة إطار من منتصف المشهد.": "Preview frame from the middle of the scene.",
    "الرندر لم يكتمل — راجع الرسائل.": "Render did not finish — check the messages.",
    "دمج المشاهد…": "Merging scenes…", "مزج الموسيقى الخلفية…": "Mixing background music…",
    "معالجة لونية وتصدير…": "Color grading and exporting…", "فحوص الجودة…": "Quality checks…",
    "قيم مكان/حجم الشخصية غير صالحة.": "Invalid character position/size values.",
    "تم حفظ المشهد ": "Scene saved: ", "تم حفظ المشروع: ": "Project saved: ", "تم فتح المشروع: ": "Project opened: ",
    "تم الرندر: ": "Render done: ", "أُضيف الخط: ": "Font added: ", "فشلت المعاينة: ": "Preview failed: ",
    "جاري رسم المشهد ": "Drawing scene ", "جاري توليد صوت المشهد ": "Generating voice for scene ",
    "خطأ في الرندر: ": "Render error: ", "مشروع غير صالح: ": "Invalid project: ",
    "الترخيص: ": "License: ", "الجودة: ": "Quality: ", " إطار/ث": " fps", "حكاية جديدة": "New story", "مشهد ": "Scene ",
    "تم تقسيم المشهد ": "Scene split: ", "تم قص المدة بالسحب.": "Duration trimmed by dragging.",
    "الإجمالي: ": "Total: ", " ثانية": " s",
    # --- شريط الزمن ---
    "شريط الزمن — المشاهد والانتقالات": "Timeline — scenes and transitions",
    "✂ تقسيم المشهد": "✂ Split scene", "⬅ نقل يسارا": "⬅ Move left", "نقل يمينا ➡": "Move right ➡", "🗑 حذف المشهد": "🗑 Delete scene",
    # --- استوديو الشخصيات ---
    "استوديو الشخصيات": "Character Studio", "توليد شخصية من نص": "Generate a character from text",
    "مثال: أرنب أبيض صغير / جمل بني كبير / قطة برتقالي": "Example: small white rabbit / big brown camel / orange cat",
    "اسم الشخصية (اختياري — يُشتق من الوصف)": "Character name (optional — derived from the description)",
    "🔍 معاينة": "🔍 Preview", "المعاينة تظهر هنا": "Preview appears here", "➕ حفظ في المكتبة": "➕ Save to library",
    "الأنواع: حمار، جمل، أرنب، قطة، كلب، حصان — بنسب تشريحية مرجعية.\nالشخصيات المولدة تدعم حركة المشي والوضع بلا ملامح تلقائيا.":
        "Types: donkey, camel, rabbit, cat, dog, horse — with reference anatomical proportions.\nGenerated characters support walking and faceless mode automatically.",
    "مكتبة الشخصيات": "Character library", "النوع: ": "Type: ", " · اللون: ": " · Color: ", " · الحجم: ": " · Size: ",
    "✅ حُفظت في المكتبة: ": "✅ Saved to library: ",
    # --- استوديو الصوت ---
    "استوديو الصوت": "Audio Studio", "قص مقطع": "Trim clip", "فيد دخول/خروج": "Fade in/out",
    "تحسين تلقائي (تنقية + توحيد مستوى)": "Auto enhance (denoise + level)", "إيكولايزر": "Equalizer",
    "ضغط ديناميكي": "Dynamic compression", "سرعة / نبرة": "Speed / pitch",
    "عزل الصوت عن الموسيقى (Demucs)": "Separate voice from music (Demucs)", "خلط مع موسيقى خلفية": "Mix with background music",
    "اختار ملف صوت (wav/mp3)…": "Choose an audio file (wav/mp3)…", "استعراض…": "Browse…", "تنفيذ": "Run",
    "▶ فتح الناتج": "▶ Open result", "اختار ملف صوت": "Choose an audio file", "من ثانية": "From second", "إلى ثانية": "To second",
    "دخول (ث)": "Fade in (s)", "خروج (ث)": "Fade out (s)", "باس dB": "Bass dB", "وسط dB": "Mid dB", "حدة dB": "Treble dB",
    "السرعة (1=أصل)": "Speed (1 = original)", "نبرة ±": "Pitch ±", "مسار الموسيقى": "Music path",
    "مستوى الموسيقى 0-1": "Music level 0-1", "ملف الصوت": "Audio file", "العملية": "Operation",
    "اختار ملف صوت موجود الأول.": "Choose an existing audio file first.", "تم: ": "Done: ", "خطأ: ": "Error: ",
    "تم العزل: الصوت ": "Separated: voice ", " والموسيقى ": " and music ", "مسار الموسيقى غير موجود.": "Music path does not exist.",
    # --- أدوات الفيديو ---
    "أدوات الفيديو": "Video Tools", "تغيير السرعة": "Change speed", "نص على الفيديو": "Text on video", "فلتر لوني": "Color filter",
    "تغيير المقاس": "Resize", "مزج موسيقى خلفية": "Mix background music", "اختار فيديو (mp4)…": "Choose a video (mp4)…",
    "اختار فيديو": "Choose a video", "المعامل (1=أصل، 0.5..4)": "Factor (1 = original, 0.5..4)", "النص": "Text",
    "المكان: bottom/center/top": "Position: bottom/center/top", "العرض": "Width", "الارتفاع": "Height",
    "المستوى 0-1": "Level 0-1", "ملف الفيديو": "Video file", "اختار ملف فيديو موجود الأول.": "Choose an existing video file first.",
    "الفلتر": "Filter", "نص": "Text",
    "وقت اليوم والطقس": "Time of day and weather", "وقت اليوم": "Time of day", "الطقس": "Weather",
    "تلقائي (حسب الخلفية)": "Auto (from background)", "الفجر": "Dawn", "الشروق": "Sunrise", "الصباح": "Morning", "الظهر": "Noon",
    "العصر": "Afternoon", "الساعة الذهبية": "Golden hour", "الغروب": "Sunset", "الغسق": "Dusk", "الليل": "Night",
    "منتصف الليل": "Midnight", "سماء ملبدة": "Overcast", "داخلي (إضاءة مصباح)": "Indoor (lamp light)",
    "بدون طقس خاص": "No special weather", "مشمس": "Sunny", "حار (سراب حراري)": "Hot (heat haze)", "بارد (بخار وصقيع)": "Cold (breath and frost)",
    "رياح": "Windy", "مطر": "Rain", "عاصفة رعدية": "Thunderstorm", "ثلج": "Snow", "عاصفة رملية": "Sandstorm", "غائم": "Cloudy",
    "صوت الجو (يُولَّد أوفلاين)": "Ambient sound (generated offline)",
    "تم تبديل المشهد إلى نهار.": "Scene switched to day.", "تم تبديل المشهد إلى ليل.": "Scene switched to night.",
    "☀ وضع نهاري": "☀ Light mode", "🌙 وضع ليلي": "🌙 Dark mode",
    "أردني": "Jordanian", "إماراتي": "Emirati", "بحريني": "Bahraini", "تونسي": "Tunisian", "جزائري": "Algerian", "سعودي": "Saudi",
    "سوري": "Syrian", "عراقي": "Iraqi", "عماني": "Omani", "قطري": "Qatari", "كويتي": "Kuwaiti", "لبناني": "Lebanese", "ليبي": "Libyan",
    "مصري": "Egyptian", "مغربي": "Moroccan", "يمني": "Yemeni", "أنثى": "female", "ذكر": "male", "غير محدد": "unspecified", "متعدد": "multi",
    "مجاني بالكامل — استخدام غير رسمي لواجهة أصوات مايكروسوفت؛ مناسب للاستخدام الشخصي، وللنشر التجاري يُفضّل حساب Azure الرسمي بنفس الأصوات":
        "Fully free — unofficial use of the Microsoft voices interface; fine for personal use, for commercial publishing prefer an official Azure account with the same voices",
    "مجاني مفتوح المصدر — رخص الأصوات تتفاوت (غالبا CC-BY أو ملك عام): يُنسب الصوت عند النشر التجاري":
        "Free and open source — voice licenses vary (mostly CC-BY or public domain): credit the voice when publishing commercially",
    "مجاني ومفتوح المصدر (MIT) — يعمل أوفلاين 100%": "Free and open source (MIT) — works 100% offline",
    "عصبي عالي الجودة": "High-quality neural", "متوسط — احتياطي أوفلاين": "Medium — offline fallback",
    "الصوت العربي الوحيد المتاح أوفلاين حاليا في محرك بايبر": "The only Arabic voice available offline in the Piper engine right now",
    "ث": "s", "، ": ", ", "؟": "?",
}
# تلميحات الأزرار الجديدة تُضاف هنا لو احتاجت
_SORTED = sorted(EN, key=len, reverse=True)
_RX: dict = {}
_AR = "\u0600-\u06ff"
_AL = "\u0621-\u064a\u0671-\u06d3"  # حروف فقط (بدون الفاصلة العربية والعلامات) لحدود الكلمات


def _rx(k):
    r = _RX.get(k)
    if r is None:
        right = f"(?![{_AL}])" if re.search(f"[{_AL}]$", k) else ""
        r = _RX[k] = re.compile(f"(?<![{_AL}])" + re.escape(k) + right)
    return r


def tr(s):
    """يترجم نصا عربيا إلى الإنجليزية لو اللغة English؛ غير ذلك يرجعه كما هو."""
    if not isinstance(s, str) or lang() == "ar" or not re.search(f"[{_AR}]", s):
        return s
    if s in EN:
        return EN[s]
    out = s
    for k in _SORTED:
        if k in out:
            out = _rx(k).sub(lambda m, k=k: EN[k], out)
            if not re.search(f"[{_AR}]", out):
                break
    return out


def install() -> None:
    """يلف setters/constructors في Qt بحيث تمر النصوص على tr()."""
    import PySide6.QtWidgets as W

    def wrap_method(cls, name, argidx=0):
        orig = getattr(cls, name)

        def fn(self, *a, **k):
            a = list(a)
            if len(a) > argidx:
                a[argidx] = tr(a[argidx])
            return orig(self, *a, **k)
        fn.__name__ = name
        setattr(cls, name, fn)

    for cls, name in ((W.QLabel, "setText"), (W.QPushButton, "setText"), (W.QCheckBox, "setText"),
                      (W.QGroupBox, "setTitle"), (W.QWidget, "setWindowTitle"), (W.QWidget, "setToolTip"),
                      (W.QLineEdit, "setPlaceholderText"), (W.QPlainTextEdit, "setPlaceholderText"),
                      (W.QListWidgetItem, "setText"), (W.QStatusBar, "showMessage"), (W.QComboBox, "setItemText")):
        try:
            wrap_method(cls, name, 1 if name == "setItemText" else 0)
        except Exception:
            pass
    for cls, name in ((W.QComboBox, "addItem"), (W.QListWidget, "addItem")):
        orig = getattr(cls, name)

        def fn(self, *a, _o=orig, **k):
            a = [tr(x) if isinstance(x, str) and i == 0 else x for i, x in enumerate(a)]
            return _o(self, *a, **k)
        setattr(cls, name, fn)

    def sub(base):
        class S(base):
            def __init__(self, *a, **k):
                a = [tr(x) if isinstance(x, str) else x for x in a]
                super().__init__(*a, **k)
        S.__name__ = base.__name__
        return S
    for n in ("QLabel", "QPushButton", "QCheckBox", "QGroupBox", "QListWidgetItem"):
        setattr(W, n, sub(getattr(W, n)))

    from PySide6.QtGui import QPainter
    _dt = QPainter.drawText

    def draw_text(self, *a, **k):
        a = [tr(x) if isinstance(x, str) else x for x in a]
        return _dt(self, *a, **k)
    QPainter.drawText = draw_text

    for name in ("getOpenFileName", "getExistingDirectory", "getSaveFileName"):
        orig = getattr(W.QFileDialog, name)

        def fn(*a, _o=orig, **k):
            return _o(*[tr(x) if isinstance(x, str) else x for x in a], **k)
        setattr(W.QFileDialog, name, staticmethod(fn))


# ---------- الثيمات: ليلي (الافتراضي) / نهاري ----------
_LIGHT_MAP = {
    "#17191f": "#f3f4f7", "#e8eaf0": "#1d2330", "#1f2229": "#ffffff", "#1b1d23": "#ffffff", "#2c3038": "#dcdfe6",
    "#f2f4f8": "#10151f", "#6b7280": "#7a8190", "#12141a": "#e8ebf1", "#333845": "#cfd4de", "#9aa1ad": "#586071",
    "#262a32": "#eceef3", "#d6dae2": "#2a3040", "#2e333d": "#e0e4eb", "#3f4552": "#bcc3d0", "#23262d": "#dde1e8",
    "#5c626d": "#9aa1ad", "#402528": "#fde9e9", "#6b363c": "#f2b8b8", "#e89a9a": "#b3261e", "#4d2a2e": "#fbd8d8",
    "#7d4047": "#e69a9a", "#ffb3b3": "#8f1d16", "#1a1d23": "#ffffff", "#2f343e": "#cfd4de", "#2f4a7a": "#3b82f6",
    "#3a3f49": "#bfc5d1", "#4a505c": "#a3abba",
}


def stylesheet(dark_qss: str) -> str:
    if theme() == "dark":
        return dark_qss
    return re.sub(r"#[0-9a-fA-F]{6}", lambda m: _LIGHT_MAP.get(m.group(0).lower(), m.group(0)), dark_qss)
