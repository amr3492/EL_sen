"""فحوص EL_sen الآلية: python tests/run_checks.py  (تشتغل أوفلاين، بدون صوت أونلاين)."""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["HOME"] = tempfile.mkdtemp()

FAILS = []


def check(name, fn):
    try:
        fn()
        print("PASS", name)
    except Exception as e:  # noqa: BLE001
        FAILS.append(name)
        print("FAIL", name, "->", repr(e)[:300])


def t_project_roundtrip():
    from core.project import Project, Scene
    p = Project(name="t", scenes=[Scene(id="a", time_of_day="dusk", weather="snow", ambient=False, title_x=40.0, title_y=10.0)])
    q = Project.from_json(p.to_json())
    s = q.scenes[0]
    assert (s.time_of_day, s.weather, s.ambient, s.title_x) == ("dusk", "snow", False, 40.0)


def t_all_time_weather_render():
    from core.project import Scene, Actor
    from core.scenes import atmosphere as atm
    from core.scenes.engine import scene_to_svg
    for tod in ["auto"] + atm.TIME_IDS:
        for wx in atm.WEATHER_IDS:
            sc = Scene(id="t", background="oasis", time_of_day=tod, weather=wx, duration=2.0,
                       actors=[Actor(character="donkey", x=0.5, y=0.8, scale=0.6)])
            svg = scene_to_svg(sc, 270, 480, 0.4)
            assert "<svg" in svg
    sc = Scene(id="t", background="desert", time_of_day="night", weather="storm", duration=2.0)
    out = Path(tempfile.mkdtemp()) / "x.png"
    (out.parent / "x.svg").write_text(scene_to_svg(sc, 270, 480, 0.1), encoding="utf-8")
    from core.render.renderer import rasterize
    rasterize(out.parent / "x.svg", out)
    assert out.stat().st_size > 2000
    import resvg_py
    data = resvg_py.svg_to_bytes(svg_path=str(out.parent / "x.svg"))
    assert len(data) > 2000  # مسار resvg (ويندوز) شغال


def t_ambience():
    from core.audio import ambience
    d = Path(tempfile.mkdtemp())
    for k in ambience.supported():
        f = ambience.make(k, d / f"{k}.wav", 2.0)
        assert f.exists() and f.stat().st_size > 20000, k


def t_caption_shaping():
    from core.audio.captions import to_overlays
    from core.project import CaptionStyle
    from PIL import Image
    words = [{"word": w, "start": i * 0.4, "end": i * 0.4 + 0.35} for i, w in enumerate("كان يا ما كان حمار شاطر".split())]
    for font in ("Cairo", "Tajawal", "Almarai", "Amiri", "Lalezar", "Changa", "Reem Kufi", "Noto Kufi Arabic"):
        m = to_overlays(words, 540, 960, Path(tempfile.mkdtemp()), style=CaptionStyle(font=font, size=64, x=50, y=60))
        import json
        items = json.loads(m.read_text(encoding="utf-8"))
        assert items, font
        im = Image.open(items[0]["png"])
        assert im.getbbox() is not None, font


def t_i18n_complete():
    from ui import i18n
    i18n.set_lang("en")
    bad = [k for k, v in i18n.EN.items() if re.search("[\u0600-\u06ff]", v)]
    assert not bad, bad[:5]
    ar_strings = ["إعدادات المشروع", "حفظ المشهد", "مشهد s1", "تم حفظ المشروع: /x"]
    for s in ar_strings:
        assert not re.search("[\u0600-\u06ff]", i18n.tr(s).replace("s1", "")), (s, i18n.tr(s))
    i18n.set_lang("ar")
    assert i18n.tr("حفظ المشهد") == "حفظ المشهد"


def t_ui_both_languages():
    from PySide6.QtWidgets import QApplication
    from ui import i18n
    from ui import app as A
    qa = QApplication.instance() or QApplication([])
    for lang in ("ar", "en"):
        for theme in ("dark", "light"):
            i18n.set_lang(lang)
            i18n.set_theme(theme)
            qa.setStyleSheet(i18n.stylesheet(A.STYLE))
            w = A.StudioWindow(A.demo_project())
            w.show()
            qa.processEvents()
            assert (w.layoutDirection() == i18n.direction())
            w.close()
    i18n.set_lang("ar")
    i18n.set_theme("dark")


def t_caption_fallback_without_whisper():
    """التثبيت الأساسي بدون faster-whisper: الكابشن لازم يشتغل بتوزيع على مدة الصوت."""
    import subprocess
    from core.audio import captions
    wav = Path(tempfile.mkdtemp()) / "s.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono", "-t", "3", str(wav)], check=True)
    sys.modules["faster_whisper"] = None  # يحاكي عدم التثبيت
    captions._model = None
    words = captions.timed_words("كان يا ما كان في حمار شاطر", wav)
    assert [w["word"] for w in words] == "كان يا ما كان في حمار شاطر".split()
    assert all(b["start"] >= a["end"] - 1e-6 for a, b in zip(words, words[1:])) and words[-1]["end"] <= 3.0
    del sys.modules["faster_whisper"]


def t_installers():
    for f in ("installer/install.sh", "EL_sen.sh"):
        assert subprocess.run(["bash", "-n", str(ROOT / f)]).returncode == 0, f
    bat = (ROOT / "installer/install.bat").read_text(encoding="utf-8")
    assert "chcp 65001" in bat and "requirements.txt" in bat


def t_fonts_present():
    names = {p.name for p in (ROOT / "assets/fonts").glob("*.ttf")}
    for need in ("Cairo-400.ttf", "Tajawal-700.ttf", "Almarai-400.ttf", "Amiri-400.ttf", "Lalezar-400.ttf", "Changa-400.ttf", "ReemKufi-400.ttf", "NotoKufiArabic-400.ttf"):
        assert need in names, need


for n, f in list(globals().items()):
    if n.startswith("t_") and callable(f):
        check(n, f)
print("\nFAILED:" if FAILS else "\nALL PASSED", FAILS or "")
sys.exit(1 if FAILS else 0)
