"""واجهة استوديو الحكايات — عربي RTL بالكامل.

الهيكل: قائمة مشاهد يمين، محرر المشهد في النص، إعدادات الصوت والمساعدة التلقائية شمال.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import subprocess

from PySide6.QtCore import Qt, QThread, Signal, QUrl
import sys as _s
from pathlib import Path as _P
_s.path.insert(0, str(_P(__file__).resolve().parent.parent))
from ui import i18n  # noqa: E402
i18n.load()
i18n.install()
from PySide6.QtGui import QDesktopServices, QFont, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QPushButton,
    QPlainTextEdit, QScrollArea, QVBoxLayout, QWidget,
)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.project import (  # noqa: E402
    LIGHTING, STYLES, TRANSITIONS, ASPECTS, Project, Scene, Actor,
)

SHOTS = ["establishing", "wide", "medium", "close", "extreme_close"]
ANGLES = ["eye_level", "high", "low", "top", "dutch"]
MOVES = ["static", "push_in", "pull_out", "pan_right", "pan_left", "tilt_up", "tilt_down", "tracking"]
AR_SHOT = {"establishing": "تأسيسية", "wide": "واسعة", "medium": "متوسطة", "close": "قريبة", "extreme_close": "قريبة جدا"}
AR_ANGLE = {"eye_level": "مستوى النظر", "high": "علوية", "low": "سفلية", "top": "من فوق", "dutch": "مائلة"}
AR_MOVE = {"static": "ثابتة", "push_in": "تقريب", "pull_out": "إبعاد", "pan_right": "مسح يمين", "pan_left": "مسح يسار", "tilt_up": "إمالة لفوق", "tilt_down": "إمالة لتحت", "tracking": "تتبع"}
AR_LIGHT = {"day": "نهار", "night": "ليل", "golden": "ذهبي", "noor": "نور", "fog": "ضباب", "dust": "غبار", "glow": "توهج", "depth_of_field": "عمق ميدان"}
AR_TRANS = {"cut": "قص مباشر", "fade": "تلاشي", "dissolve": "ذوبان", "wipe": "مسح", "slide": "انزلاق", "iris": "إيريس", "fade_black": "تلاشي أسود", "smart": "تلقائي"}
AR_TOD = {"auto": "تلقائي (حسب الخلفية)", "dawn": "الفجر", "sunrise": "الشروق", "morning": "الصباح", "noon": "الظهر", "afternoon": "العصر",
          "golden": "الساعة الذهبية", "sunset": "الغروب", "dusk": "الغسق", "night": "الليل", "midnight": "منتصف الليل",
          "overcast": "سماء ملبدة", "indoor": "داخلي (إضاءة مصباح)"}
AR_WEATHER = {"clear": "بدون طقس خاص", "sunny": "مشمس", "hot": "حار (سراب حراري)", "cold": "بارد (بخار وصقيع)", "windy": "رياح",
              "rain": "مطر", "storm": "عاصفة رعدية", "fog": "ضباب", "snow": "ثلج", "sandstorm": "عاصفة رملية", "cloudy": "غائم"}
AR_STYLE = {"cinematic": "سينمائي", "cartoon": "كرتوني", "documentary": "وثائقي", "hakawati": "حكواتي", "night_drama": "ليلي درامي", "custom": "مخصص"}
AR_MOTION = {"idle": "وقوف", "walk": "مشي", "run": "جري", "jump": "قفز", "sit": "جلوس", "nod": "إيماءة"}

AUTO_TOOLS = [
    ("enhance", "تحسين تلقائي للصورة"),
    ("denoise", "تنقية الصوت من الضوضاء"),
    ("captions", "كابشن تلقائي"),
    ("color_balance", "موازنة الألوان والصوت"),
    ("quality_checks", "فحوص جودة قبل التصدير"),
]

STYLE = """
/* EL_sen — الهوية البصرية الحديثة: جرافيت محايد + لكنة زرقاء واحدة */
* { font-family: "Noto Kufi Arabic", "Segoe UI", "Tahoma", sans-serif; }
QMainWindow, QWidget { background: #17191f; color: #e8eaf0; font-size: 13px; }
QDialog { background: #17191f; }

/* البطاقات واللوحات */
#card { background: #1f2229; border: 1px solid #2c3038; border-radius: 12px; }
#header { background: #1b1d23; border-bottom: 1px solid #2c3038; }
#appTitle { color: #f2f4f8; font-size: 19px; font-weight: bold; padding: 0 6px; letter-spacing: 1px; }
#appSubtitle { color: #6b7280; font-size: 10px; padding: 0 8px; }
#preview { background: #12141a; border: 1px dashed #333845; border-radius: 10px; color: #6b7280; font-size: 12px; }
QLabel#section { color: #9aa1ad; font-weight: bold; font-size: 12px; padding-top: 12px; padding-bottom: 2px; }

/* الأزرار */
QPushButton {
  background: #3b82f6; border: 1px solid #3b82f6; border-radius: 8px;
  padding: 9px 16px; font-weight: bold; color: #ffffff;
}
QPushButton:hover { background: #4f8fff; border-color: #4f8fff; }
QPushButton:pressed { background: #2f6de0; border-color: #2f6de0; }
QPushButton:disabled { background: #262a32; border-color: #2c3038; color: #5c626d; }
QPushButton#ghost { background: #262a32; border: 1px solid #333845; color: #d6dae2; font-weight: normal; }
QPushButton#ghost:hover { background: #2e333d; border-color: #3f4552; color: #ffffff; }
QPushButton#ghost:pressed { background: #23262d; }
QPushButton#danger { background: #402528; border: 1px solid #6b363c; color: #e89a9a; font-weight: normal; }
QPushButton#danger:hover { background: #4d2a2e; border-color: #7d4047; color: #ffb3b3; }

/* حقول الإدخال */
QPlainTextEdit, QLineEdit, QListWidget, QComboBox {
  background: #1a1d23; border: 1px solid #2f343e; border-radius: 8px;
  padding: 8px 10px; color: #e8eaf0; selection-background-color: #2f4a7a;
}
QPlainTextEdit:focus, QLineEdit:focus, QListWidget:focus, QComboBox:focus {
  border: 1px solid #3b82f6;
}
QLineEdit:disabled, QPlainTextEdit:disabled { color: #5c626d; }

/* القوائم */
QListWidget { padding: 4px; }
QListWidget::item { padding: 7px 10px; border-radius: 6px; color: #d6dae2; }
QListWidget::item:hover { background: #262a32; }
QListWidget::item:selected { background: #2f4a7a; color: #ffffff; }

/* القوائم المنسدلة */
QComboBox { padding-right: 10px; }
QComboBox:hover { border-color: #3f4552; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox QAbstractItemView { background: #1f2229; border: 1px solid #333845; border-radius: 8px; padding: 4px; outline: none; }
QComboBox QAbstractItemView::item { padding: 7px 10px; border-radius: 6px; }
QComboBox QAbstractItemView::item:selected { background: #2f4a7a; }

/* مربعات الاختيار */
QCheckBox { spacing: 8px; color: #d6dae2; padding: 3px 0; }
QCheckBox::indicator { width: 16px; height: 16px; border-radius: 5px; border: 1px solid #3f4552; background: #1a1d23; }
QCheckBox::indicator:hover { border-color: #3b82f6; }
QCheckBox::indicator:checked { background: #3b82f6; border-color: #3b82f6; image: none; }

/* أشرطة التمرير */
QScrollBar:vertical { background: transparent; width: 10px; margin: 4px 2px; }
QScrollBar::handle:vertical { background: #3a3f49; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #4a505c; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px 4px; }
QScrollBar::handle:horizontal { background: #3a3f49; border-radius: 5px; min-width: 30px; }
QScrollBar::handle:horizontal:hover { background: #4a505c; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

/* متفرقات */
QStatusBar { background: #1b1d23; color: #9aa1ad; border-top: 1px solid #2c3038; font-size: 12px; }
QToolTip { background: #262a32; color: #e8eaf0; border: 1px solid #3f4552; border-radius: 6px; padding: 6px 8px; }
QSplitter::handle { background: #2c3038; }
QProgressBar { background: #1a1d23; border: 1px solid #2f343e; border-radius: 6px; text-align: center; color: #9aa1ad; }
QProgressBar::chunk { background: #3b82f6; border-radius: 5px; }
"""
SECTION = "section"


class RenderThread(QThread):
    """رندر المشروع في الخلفية. مفاتيح المساعدة التلقائية لها أثر حقيقي هنا:
    captions -> حرق الكابشن، enhance/color_balance -> المعالجة اللونية السينمائية،
    denoise -> تنقية الصوت، quality_checks -> تحقق ffprobe بعد التصدير."""
    progress = Signal(str)
    done = Signal(str)

    def __init__(self, project: Project, toggles: dict, full: bool):
        super().__init__()
        self.p, self.t, self.full = project, toggles, full

    def _say(self, msg: str) -> None:
        self.progress.emit(msg)

    def run(self) -> None:
        from core.audio import tts, captions
        from core.render import renderer
        bw, bh = self.p.resolution
        sc = 1.0 if self.full else 0.5
        w, h = int(bw * sc) - int(bw * sc) % 2, int(bh * sc) - int(bh * sc) % 2
        out = ROOT / "out"
        tmp = out / "tmp_ui"
        tmp.mkdir(parents=True, exist_ok=True)
        try:
            clips, audios, all_words, off = [], [], [], 0.0
            for s in self.p.scenes:
                wav = None
                words = []
                if s.narration.strip():
                    self._say(f"جاري توليد صوت المشهد {s.id}…")
                    wav = tmp / f"narr_{s.id}.wav"
                    tts.synthesize(s.narration, wav, engine=self.p.voice.engine, voice=s.voice or self.p.voice.voice)
                    if self.t.get("denoise"):
                        clean = tmp / f"narr_{s.id}_clean.wav"
                        subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-af", "afftdn=nf=-25", "-y", str(clean)], check=True)
                        wav = clean
                    # المدة المدخلة يدويا تُنفذ حرفيا؛ التلقائي من الصوت فقط عندما تكون فارغة
                    if s.duration is None:
                        s.duration = tts.duration(wav) + 0.5
                    if self.t.get("captions") and self.p.caption.enabled:
                        words = captions.timed_words(s.narration, wav)
                if s.duration is None:
                    s.duration = 4.0  # مشهد بلا كلام: مدة افتراضية ما لم يدخلها المستخدم
                all_words += [{**x, "start": x["start"] + off, "end": x["end"] + off} for x in words]
                self._say(f"جاري رسم المشهد {s.id}…")
                clips.append(renderer.render_scene(s, w, h, self.p.fps, tmp, faceless=self.p.faceless))
                audios.append(renderer.scene_audio_with_ambience(s, wav, tmp))
                off += s.duration
            if not clips:
                self.done.emit("")
                return
            self._say("دمج المشاهد…")
            merged = tmp / "merged.mp4"
            renderer.concat_scenes(clips, audios, self.p.scenes, merged, self.p.fps)
            if self.p.music and Path(self.p.music).exists():
                self._say("مزج الموسيقى الخلفية…")
                mixed = tmp / "merged_music.mp4"
                subprocess.run(["ffmpeg", "-y", "-i", str(merged), "-stream_loop", "-1", "-i", self.p.music,
                                "-filter_complex", "[1:a]volume=0.18[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=2[a]",
                                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", str(mixed)], check=True)
                merged = mixed
            final = out / f"{self.p.name}.mp4"
            ass = None
            if self.t.get("captions"):
                ass = captions.to_overlays(all_words, w, h, tmp / "caps", style=self.p.caption)
            if self.t.get("enhance") or self.t.get("color_balance"):
                self._say("معالجة لونية وتصدير…")
                renderer.grade_video(merged, str(final), self.p.fps, ass, style=self.p.style)
            elif ass:
                renderer.grade_video(merged, str(final), self.p.fps, ass, style="none")
            else:
                subprocess.run(["ffmpeg", "-v", "error", "-i", str(merged), "-c", "copy", "-y", str(final)], check=True)
            msg = str(final)
            if self.t.get("quality_checks"):
                self._say("فحوص الجودة…")
                probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                        "stream=width,height,r_frame_rate:format=duration",
                                        "-of", "csv=p=0", str(final)], capture_output=True, text=True)
                msg += "\nffprobe: " + probe.stdout.strip().replace("\n", " | ")
            self.done.emit(msg)
        except Exception as e:  # noqa: BLE001
            self._say(f"خطأ في الرندر: {e}")
            self.done.emit("")


class StudioWindow(QMainWindow):
    def __init__(self, project: Project):
        super().__init__()
        self.project = project
        self.setWindowTitle("EL_sen — استوديو الحكايات")
        self.setLayoutDirection(__import__('ui.i18n', fromlist=['x']).direction())
        self.resize(1280, 800)

        body = QHBoxLayout()
        body.setContentsMargins(10, 10, 10, 10)
        body.setSpacing(10)
        body.addWidget(self._scenes_panel(), 1)
        body.addWidget(self._editor_panel(), 2)
        body.addWidget(self._settings_panel(), 1)
        root = QVBoxLayout()
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._header())
        root.addLayout(body, 1)
        from ui.timeline import TimelineWidget
        self.timeline = TimelineWidget(self)
        self.timeline.scene_selected.connect(lambda i: self.scene_list.setCurrentRow(i))
        root.addWidget(self.timeline)
        host = QWidget()
        host.setLayout(root)
        self.setCentralWidget(host)
        self.last_render = None
        self._load_scene(0)

    def _header(self) -> QWidget:
        bar = QWidget(objectName="header")
        h = QHBoxLayout(bar)
        h.setContentsMargins(16, 8, 16, 8)
        logo = QLabel()
        logo.setPixmap(QPixmap(str(ROOT / "assets" / "brand" / "logo-64.png")).scaledToHeight(34, Qt.SmoothTransformation))
        h.addWidget(logo)
        title = QLabel("EL_sen", objectName="appTitle")
        subtitle = QLabel("استوديو الحكايات", objectName="appSubtitle")
        tw = QVBoxLayout(); tw.setSpacing(0); tw.addWidget(title); tw.addWidget(subtitle)
        h.addLayout(tw)
        h.addWidget(title)
        h.addStretch(1)
        for text, fn in (("مشروع جديد", self._new_project),
                         ("فتح مشروع…", self._open_project),
                         ("حفظ المشروع", self._save_project),
                         ("🎚 استوديو الصوت", self._audio_studio),
                         ("🎞 أدوات الفيديو", self._video_tools),
                         ("🎭 استوديو الشخصيات", self._character_studio)):
            b = QPushButton(text, objectName="ghost")
            b.clicked.connect(fn)
            h.addWidget(b)
        self.theme_btn = QPushButton("☀ وضع نهاري" if i18n.theme() == "dark" else "🌙 وضع ليلي", objectName="ghost")
        self.theme_btn.clicked.connect(self._toggle_theme)
        h.addWidget(self.theme_btn)
        self.lang_btn = QPushButton("English" if i18n.lang() == "ar" else "العربية", objectName="ghost")
        self.lang_btn.clicked.connect(self._toggle_lang)
        h.addWidget(self.lang_btn)
        return bar

    # ---- قائمة المشاهد ----
    def _sec(self, text: str) -> QLabel:
        return QLabel(text, objectName=SECTION)

    def _scenes_panel(self) -> QWidget:
        w = QWidget(objectName="card")
        v = QVBoxLayout(w)
        v.setContentsMargins(12, 12, 12, 12)
        v.addWidget(self._sec("المشاهد"))
        self.scene_list = QListWidget()
        for s in self.project.scenes:
            QListWidgetItem(f"مشهد {s.id}", self.scene_list)
        self.scene_list.currentRowChanged.connect(self._load_scene)
        v.addWidget(self.scene_list)
        add = QPushButton("+ مشهد جديد")
        add.clicked.connect(self._add_scene)
        v.addWidget(add)
        self.quality = QComboBox()
        self.quality.addItem("معاينة سريعة 540×960", False)
        self.quality.addItem("تصدير كامل 1080×1920", True)
        v.addWidget(self.quality)
        self.render_btn = QPushButton("🎬 رندر الفيديو")
        self.render_btn.clicked.connect(self._render)
        v.addWidget(self.render_btn)
        v.addWidget(self._sec("المعاينة"))
        frame_btn = QPushButton("🖼 معاينة المشهد الحالي", objectName="ghost")
        frame_btn.clicked.connect(self._preview_frame)
        v.addWidget(frame_btn)
        self.preview = QLabel("لا معاينة بعد", objectName="preview")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumHeight(200)
        v.addWidget(self.preview, 1)
        self.open_btn = QPushButton("▶ فتح الفيديو", objectName="ghost")
        self.open_btn.setEnabled(False)
        self.open_btn.clicked.connect(self._open_video)
        v.addWidget(self.open_btn)
        return w

    # ---- محرر المشهد ----
    def _editor_panel(self) -> QWidget:
        w = QWidget(objectName="card")
        v = QVBoxLayout(w)
        v.setContentsMargins(12, 12, 12, 12)
        v.addWidget(self._sec("السكريبت — كلام الراوي في المشهد"))
        self.narration = QPlainTextEdit()
        self.narration.setPlaceholderText("اكتب كلام المشهد هنا بالمصري…")
        v.addWidget(self.narration, 2)

        v.addWidget(self._sec("صوت المشهد (اختياري — الافتراضي صوت المشروع)"))
        self.scene_voice = QComboBox()
        self.scene_voice.addItem("افتراضي (صوت المشروع)", "")
        try:
            cat = json.loads((ROOT / "assets" / "voices" / "catalog.json").read_text(encoding="utf-8"))
            for v_ in cat.get("voices", []):
                if v_.get("engine") == self.project.voice.engine and v_.get("language") == "ar":
                    tag = "أوفلاين" if v_.get("offline") else "أونلاين"
                    self.scene_voice.addItem(f"{v_['id']} — {v_.get('gender', '')} ({tag})", v_["id"])
        except Exception:
            pass
        v.addWidget(self.scene_voice)

        v.addWidget(self._sec("الكاميرا"))
        row = QHBoxLayout()
        self.shot = self._combo(SHOTS, AR_SHOT)
        self.angle = self._combo(ANGLES, AR_ANGLE)
        self.move = self._combo(MOVES, AR_MOVE)
        for lbl, cb in (("اللقطة", self.shot), ("الزاوية", self.angle), ("الحركة", self.move)):
            col = QVBoxLayout()
            col.addWidget(QLabel(lbl))
            col.addWidget(cb)
            row.addLayout(col)
        v.addLayout(row)

        v.addWidget(self._sec("الخلفية والإضاءة والانتقال"))
        row2 = QHBoxLayout()
        bg_dir = ROOT / "assets" / "backgrounds"
        self.bg = QComboBox()
        for f in sorted(bg_dir.glob("*.svg")):
            self.bg.addItem(f.stem, f.stem)
        self.light = QComboBox()
        for k in LIGHTING:
            self.light.addItem(AR_LIGHT.get(k, k), k)
        self.trans = QComboBox()
        for k in TRANSITIONS + ["iris", "fade_black"]:
            self.trans.addItem(AR_TRANS.get(k, k), k)
        self.duration = QLineEdit()
        self.duration.setPlaceholderText("المدة ثواني (فارغ = تلقائي من الصوت)")
        for lbl, wd in (("الخلفية", self.bg), ("الإضاءة", self.light), ("الانتقال", self.trans), ("المدة", self.duration)):
            col = QVBoxLayout()
            col.addWidget(QLabel(lbl))
            col.addWidget(wd)
            row2.addLayout(col)
        v.addLayout(row2)

        v.addWidget(self._sec("وقت اليوم والطقس"))
        row3 = QHBoxLayout()
        from core.scenes import atmosphere as _atm
        self.tod = QComboBox()
        self.tod.addItem(AR_TOD["auto"], "auto")
        for k in _atm.TIME_IDS:
            self.tod.addItem(AR_TOD[k], k)
        self.weather = QComboBox()
        for k in _atm.WEATHER_IDS:
            self.weather.addItem(AR_WEATHER[k], k)
        self.ambient = QCheckBox("صوت الجو (يُولَّد أوفلاين)")
        self.ambient.setChecked(True)
        self.daynight = QPushButton("🌙 ليل / ☀ نهار", objectName="ghost")
        self.daynight.setToolTip("تبديل المشهد بين نهار وليل (الإضاءة والسماء)")
        self.daynight.clicked.connect(self._toggle_day_night)
        for lbl, wd in (("وقت اليوم", self.tod), ("الطقس", self.weather)):
            col = QVBoxLayout()
            col.addWidget(QLabel(lbl))
            col.addWidget(wd)
            row3.addLayout(col)
        col = QVBoxLayout()
        col.addWidget(self.ambient)
        col.addWidget(self.daynight)
        row3.addLayout(col)
        v.addLayout(row3)

        v.addWidget(self._sec("الشخصيات في المشهد"))
        arow = QHBoxLayout()
        self.actor_list = QListWidget()
        self.actor_list.setMaximumHeight(90)
        self.actor_list.currentRowChanged.connect(self._load_actor)
        arow.addWidget(self.actor_list, 1)
        aform = QVBoxLayout()
        ch_dir = ROOT / "assets" / "characters"
        self.a_char = QComboBox()
        for f in sorted(ch_dir.glob("*.svg")):
            self.a_char.addItem(f.stem, f.stem)
        self.a_motion = QComboBox()
        for k, lbl in AR_MOTION.items():
            self.a_motion.addItem(lbl, k)
        self.a_x = QLineEdit(); self.a_x.setPlaceholderText("x (0-1)")
        self.a_y = QLineEdit(); self.a_y.setPlaceholderText("y (0-1)")
        self.a_scale = QLineEdit(); self.a_scale.setPlaceholderText("الحجم")
        for wd in (self.a_char, self.a_motion, self.a_x, self.a_y, self.a_scale):
            aform.addWidget(wd)
        abtns = QHBoxLayout()
        add_a = QPushButton("+", objectName="ghost"); add_a.clicked.connect(self._add_actor)
        del_a = QPushButton("−", objectName="ghost"); del_a.clicked.connect(self._del_actor)
        apply_a = QPushButton("تطبيق", objectName="ghost"); apply_a.clicked.connect(self._apply_actor)
        for b in (add_a, del_a, apply_a):
            abtns.addWidget(b)
        aform.addLayout(abtns)
        arow.addLayout(aform, 1)
        v.addLayout(arow)

        v.addWidget(self._sec("العنوان الظاهر على المشهد"))
        self.title = QLineEdit()
        v.addWidget(self.title)
        tpos = QHBoxLayout()
        self.title_x = QLineEdit(); self.title_x.setPlaceholderText("مكان العنوان x %")
        self.title_y = QLineEdit(); self.title_y.setPlaceholderText("y %")
        tpos.addWidget(self.title_x); tpos.addWidget(self.title_y)
        v.addLayout(tpos)
        v.addWidget(self._sec("مقطع خارجي (اختياري)"))
        self.clip = QLineEdit()
        self.clip.setPlaceholderText("مسار فيديو مولّد أو مستورد يحل محل الرسم…")
        v.addWidget(self.clip)

        save = QPushButton("حفظ المشهد")
        save.clicked.connect(self._save_scene)
        v.addWidget(save)
        v.addStretch(1)
        return w

    # ---- الصوت + المساعدة التلقائية ----
    def _settings_panel(self) -> QWidget:
        w = QWidget(objectName="card")
        v = QVBoxLayout(w)
        v.setContentsMargins(12, 12, 12, 12)
        v.addWidget(self._sec("صوت الراوي"))
        self.voice = QComboBox()
        catalog = json.loads((ROOT / "assets/voices/catalog.json").read_text(encoding="utf-8"))
        arabic = [x for x in catalog["voices"] if x["language"] == "ar"]
        for x in sorted(arabic, key=lambda x: (x.get("dialect", ""), x["gender"])):
            tag = "أوفلاين" if x["offline"] else "أونلاين"
            self.voice.addItem(f"{x.get('dialect','؟')} — {x['id'].split('-')[-1].replace('Neural','')} ({x['gender']}، {tag})", x["id"])
        idx = self.voice.findData(self.project.voice.voice)
        self.voice.setCurrentIndex(max(idx, 0))
        v.addWidget(self.voice)
        self.voice_license = QLabel()
        self.voice_license.setWordWrap(True)
        self._update_license()
        self.voice.currentIndexChanged.connect(self._update_license)
        v.addWidget(self.voice_license)

        v.addWidget(self._sec("إعدادات المشروع"))
        self.style = QComboBox()
        for k in STYLES:
            self.style.addItem(AR_STYLE.get(k, k), k)
        self.style.setCurrentIndex(STYLES.index(self.project.style) if self.project.style in STYLES else 0)
        self.aspect = QComboBox()
        for k in ASPECTS:
            self.aspect.addItem(k, k)
        self.aspect.setCurrentText(self.project.aspect)
        self.fps = QComboBox()
        for f in (30, 60):
            self.fps.addItem(f"{f} إطار/ث", f)
        self.fps.setCurrentIndex(0 if self.project.fps == 30 else 1)
        self.faceless = QCheckBox("وضع بلا ملامح (شخصيات بلا وجه)")
        self.faceless.setChecked(self.project.faceless)
        for lbl, wd in (("ستايل التصوير", self.style), ("أبعاد الفيديو", self.aspect), ("معدل الإطارات", self.fps)):
            v.addWidget(QLabel(lbl))
            v.addWidget(wd)
        v.addWidget(self.faceless)

        v.addWidget(self._sec("موسيقى خلفية (اختياري)"))
        mrow = QHBoxLayout()
        self.music_path = QLineEdit(self.project.music)
        self.music_path.setPlaceholderText("مسار ملف موسيقى…")
        mbrowse = QPushButton("…", objectName="ghost")
        mbrowse.setMaximumWidth(36)
        mbrowse.clicked.connect(self._pick_music)
        mrow.addWidget(self.music_path, 1)
        mrow.addWidget(mbrowse)
        v.addLayout(mrow)

        v.addWidget(self._sec("شكل الترجمة"))
        self.cap_enabled = QCheckBox("إظهار الترجمة")
        self.cap_enabled.setChecked(self.project.caption.enabled)
        self.cap_size = QLineEdit(str(self.project.caption.size))
        self.cap_size.setPlaceholderText("حجم الخط (64 افتراضي)")
        self.cap_color = QLineEdit(self.project.caption.color)
        self.cap_color.setPlaceholderText("لون الخط #FFFFFF")
        self.cap_font = QComboBox()
        self.cap_font.setEditable(True)
        self._refresh_fonts()
        self.cap_font.setCurrentText(self.project.caption.font)
        font_row = QHBoxLayout()
        font_row.addWidget(self.cap_font, 1)
        load_font = QPushButton("تحميل خط…", objectName="ghost")
        load_font.clicked.connect(self._load_custom_font)
        font_row.addWidget(load_font)
        self.cap_pos = QComboBox()
        for k, lbl in (("bottom", "أسفل"), ("center", "وسط"), ("top", "أعلى")):
            self.cap_pos.addItem(lbl, k)
        self.cap_pos.setCurrentIndex({"bottom": 0, "center": 1, "top": 2}.get(self.project.caption.position, 0))
        for wd in (self.cap_enabled, self.cap_size, self.cap_color, self.cap_pos):
            v.addWidget(wd)
        v.addLayout(font_row)
        xy = QHBoxLayout()
        self.cap_x = QLineEdit(); self.cap_x.setPlaceholderText("x % (فارغ=تلقائي)")
        self.cap_y = QLineEdit(); self.cap_y.setPlaceholderText("y % (فارغ=تلقائي)")
        if self.project.caption.x is not None:
            self.cap_x.setText(str(self.project.caption.x))
        if self.project.caption.y is not None:
            self.cap_y.setText(str(self.project.caption.y))
        for wd in (self.cap_x, self.cap_y):
            xy.addWidget(wd)
        v.addLayout(xy)

        v.addWidget(self._sec("المساعدة التلقائية"))
        self.auto_global = QCheckBox("تشغيل المساعدة التلقائية كلها")
        self.auto_global.setChecked(True)
        self.auto_global.toggled.connect(self._toggle_all)
        v.addWidget(self.auto_global)
        self.auto_tools = {}
        for key, label in AUTO_TOOLS:
            cb = QCheckBox(label)
            cb.setChecked(True)
            self.auto_tools[key] = cb
            v.addWidget(cb)
        v.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidget(w)
        scroll.setWidgetResizable(True)
        return scroll

    # ---- منطق ----
    def _combo(self, keys: list[str], ar: dict[str, str]) -> QComboBox:
        cb = QComboBox()
        for k in keys:
            cb.addItem(ar[k], k)
        return cb

    def _update_license(self) -> None:
        catalog = json.loads((ROOT / "assets/voices/catalog.json").read_text(encoding="utf-8"))
        vid = self.voice.currentData()
        x = next((v for v in catalog["voices"] if v["id"] == vid), None)
        if x:
            self.voice_license.setText(f"الترخيص: {x['license']}\nالجودة: {x['quality']}")

    def _toggle_all(self, on: bool) -> None:
        for cb in self.auto_tools.values():
            cb.setChecked(on)

    def _toggle_day_night(self) -> None:
        """زر سريع: نهار <-> ليل (السماء والإضاءة وخلفية مناسبة)."""
        cur = self.tod.currentData()
        dark = cur in ("dusk", "night", "midnight") or (cur == "auto" and self.bg.currentData() == "desert_night")
        self.tod.setCurrentIndex(self.tod.findData("noon" if dark else "night"))
        self._save_scene()
        self.statusBar().showMessage("تم تبديل المشهد إلى نهار." if dark else "تم تبديل المشهد إلى ليل.", 6000)
        if hasattr(self, "_preview_frame"):
            self._preview_frame()

    def _toggle_theme(self) -> None:
        i18n.set_theme("light" if i18n.theme() == "dark" else "dark")
        QApplication.instance().setStyleSheet(i18n.stylesheet(STYLE))
        self.theme_btn.setText("☀ وضع نهاري" if i18n.theme() == "dark" else "🌙 وضع ليلي")

    def _toggle_lang(self) -> None:
        self._save_scene()
        i18n.set_lang("en" if i18n.lang() == "ar" else "ar")
        app = QApplication.instance()
        app.setLayoutDirection(i18n.direction())
        new = StudioWindow(self.project)
        new.resize(self.size())
        app._win = new
        new.show()
        self.close()

    def _refresh_fonts(self) -> None:
        """قائمة الخطوط: المدمجة في assets/fonts + الشائعة على النظام."""
        BUNDLED = {"Almarai": "Almarai", "Amiri": "Amiri", "Cairo": "Cairo", "Changa": "Changa",
                   "Lalezar": "Lalezar", "NotoKufiArabic": "Noto Kufi Arabic", "NotoSans": "Noto Sans",
                   "ReemKufi": "Reem Kufi", "Tajawal": "Tajawal"}
        fams = set(BUNDLED.values()) | {"Tahoma", "Arial", "Traditional Arabic"}
        fdir = ROOT / "assets" / "fonts"
        self.cap_font.clear()
        for f in sorted(fams):
            self.cap_font.addItem(f)

    def _load_custom_font(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "اختار ملف خط", "", "خطوط (*.ttf *.otf)")
        if f:
            import shutil as _sh
            dst = ROOT / "assets" / "fonts" / Path(f).name
            _sh.copy(f, dst)
            self._refresh_fonts()
            self.cap_font.addItem(Path(f).stem)
            self.cap_font.setCurrentText(Path(f).stem)
            self.statusBar().showMessage(f"أُضيف الخط: {Path(f).name}", 8000)

    def _pick_music(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "اختار ملف موسيقى", "", "صوت (*.mp3 *.wav *.m4a *.ogg)")
        if f:
            self.music_path.setText(f)

    def _load_scene(self, row: int) -> None:
        if not (0 <= row < len(self.project.scenes)):
            return
        s = self.project.scenes[row]
        self.current = s
        self.narration.setPlainText(s.narration)
        self.title.setText(s.title)
        self.title_x.setText("" if s.title_x is None else str(s.title_x))
        self.title_y.setText("" if s.title_y is None else str(s.title_y))
        vi = self.scene_voice.findData(s.voice or "")
        self.scene_voice.setCurrentIndex(max(vi, 0))
        self.clip.setText(s.clip)
        self.shot.setCurrentIndex(SHOTS.index(s.shot) if s.shot in SHOTS else 0)
        self.angle.setCurrentIndex(ANGLES.index(s.angle) if s.angle in ANGLES else 0)
        self.move.setCurrentIndex(MOVES.index(s.move) if s.move in MOVES else 0)
        i = self.bg.findData(s.background)
        self.bg.setCurrentIndex(max(i, 0))
        i = self.light.findData(s.lighting[0] if s.lighting else "day")
        self.light.setCurrentIndex(max(i, 0))
        i = self.trans.findData(s.transition)
        self.trans.setCurrentIndex(max(i, 0))
        self.tod.setCurrentIndex(max(self.tod.findData(getattr(s, "time_of_day", "auto")), 0))
        self.weather.setCurrentIndex(max(self.weather.findData(getattr(s, "weather", "clear")), 0))
        self.ambient.setChecked(getattr(s, "ambient", True))
        self.duration.setText("" if s.duration is None else str(s.duration))
        self._actors_refresh()
        if hasattr(self, "timeline"):
            self.timeline.selected = row
            self.timeline.refresh()

    def _save_scene(self) -> None:
        s = self.current
        s.narration = self.narration.toPlainText().strip()
        s.title = self.title.text().strip()
        s.voice = self.scene_voice.currentData() or ""
        try:
            s.title_x = float(self.title_x.text()) if self.title_x.text().strip() else None
            s.title_y = float(self.title_y.text()) if self.title_y.text().strip() else None
        except ValueError:
            s.title_x = s.title_y = None
        s.clip = self.clip.text().strip()
        s.shot = self.shot.currentData()
        s.angle = self.angle.currentData()
        s.move = self.move.currentData()
        s.background = self.bg.currentData()
        s.lighting = [self.light.currentData()] if self.light.currentData() != "day" else []
        s.transition = self.trans.currentData()
        s.time_of_day = self.tod.currentData() or "auto"
        s.weather = self.weather.currentData() or "clear"
        s.ambient = self.ambient.isChecked()
        try:
            s.duration = float(self.duration.text()) if self.duration.text().strip() else None
        except ValueError:
            s.duration = None
        self.project.voice.voice = self.voice.currentData()
        self.project.style = self.style.currentData()
        self.project.aspect = self.aspect.currentData()
        self.project.fps = self.fps.currentData()
        self.project.faceless = self.faceless.isChecked()
        self.project.caption.enabled = self.cap_enabled.isChecked()
        self.project.music = self.music_path.text().strip()
        self.project.caption.font = self.cap_font.currentText().strip() or "Cairo"
        try:
            self.project.caption.x = float(self.cap_x.text()) if self.cap_x.text().strip() else None
            self.project.caption.y = float(self.cap_y.text()) if self.cap_y.text().strip() else None
        except ValueError:
            self.project.caption.x = self.project.caption.y = None
        self.project.caption.color = self.cap_color.text().strip() or "#FFFFFF"
        self.project.caption.position = self.cap_pos.currentData()
        try:
            self.project.caption.size = int(self.cap_size.text() or 64)
        except ValueError:
            self.project.caption.size = 64
        self.statusBar().showMessage(f"تم حفظ المشهد {s.id}.", 8000)
        if hasattr(self, "timeline"):
            self.timeline.refresh()

    def _render(self) -> None:
        self._save_scene()
        toggles = {k: cb.isChecked() and self.auto_global.isChecked() for k, cb in self.auto_tools.items()}
        self.render_btn.setEnabled(False)
        self.statusBar().showMessage("بدء الرندر…")
        self.thread = RenderThread(self.project, toggles, self.quality.currentData())
        self.thread.progress.connect(lambda m: self.statusBar().showMessage(m))
        self.thread.done.connect(self._render_done)
        self.thread.start()

    def _render_done(self, path: str) -> None:
        self.render_btn.setEnabled(True)
        if path:
            first = path.split("\n")[0]
            self.statusBar().showMessage(f"تم الرندر: {first}", 30000)
            self.last_render = first
            thumb = ROOT / "out" / "preview.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-ss", "1", "-i", first,
                            "-frames:v", "1", "-y", str(thumb)])
            if thumb.exists():
                pm = QPixmap(str(thumb)).scaled(self.preview.size(),
                                                Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.preview.setPixmap(pm)
            self.open_btn.setEnabled(True)
            self.timeline.refresh()
        else:
            self.statusBar().showMessage("الرندر لم يكتمل — راجع الرسائل.", 15000)

    def _open_video(self) -> None:
        if self.last_render:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.last_render))

    def _refresh_scenes(self) -> None:
        self.scene_list.clear()
        for s in self.project.scenes:
            QListWidgetItem(f"مشهد {s.id}", self.scene_list)
        if self.project.scenes:
            self.scene_list.setCurrentRow(0)
        if hasattr(self, "timeline"):
            self.timeline.refresh()

    def _video_tools(self) -> None:
        from ui.video_tools import VideoToolsDialog
        VideoToolsDialog(self).exec()

    def _character_studio(self) -> None:
        from ui.character_studio import CharacterStudioDialog
        dlg = CharacterStudioDialog(self)
        dlg.exec()
        ch_dir = ROOT / "assets" / "characters"
        current = self.a_char.currentData()
        self.a_char.clear()
        for f in sorted(ch_dir.glob("*.svg")):
            self.a_char.addItem(f.stem, f.stem)
        i = self.a_char.findData(current)
        if i >= 0:
            self.a_char.setCurrentIndex(i)

    def _audio_studio(self) -> None:
        from ui.audio_studio import AudioStudioDialog
        AudioStudioDialog(self).exec()

    def _new_project(self) -> None:
        self.project = Project(name="حكاية جديدة", fps=30)
        self.project.scenes = [Scene(id="s1")]
        self._refresh_scenes()
        self.statusBar().showMessage("مشروع جديد جاهز.", 8000)

    def _save_project(self) -> None:
        self._save_scene()
        folder = QFileDialog.getExistingDirectory(self, "اختار فولدر المشروع")
        if folder:
            path = self.project.save(folder)
            self.statusBar().showMessage(f"تم حفظ المشروع: {path}", 15000)

    def _open_project(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "اختار فولدر المشروع")
        if not folder:
            return
        try:
            self.project = Project.load(folder)
        except Exception as e:  # noqa: BLE001
            self.statusBar().showMessage(f"مشروع غير صالح: {e}", 15000)
            return
        self._refresh_scenes()
        self.statusBar().showMessage(f"تم فتح المشروع: {self.project.name}", 10000)

    def _actors_refresh(self) -> None:
        self.actor_list.clear()
        for i, a in enumerate(self.current.actors):
            QListWidgetItem(f"{i + 1}. {a.character} — {AR_MOTION.get(a.motion, a.motion)}", self.actor_list)
        if self.current.actors:
            self.actor_list.setCurrentRow(0)

    def _load_actor(self, row: int) -> None:
        if not (0 <= row < len(self.current.actors)):
            return
        a = self.current.actors[row]
        self.a_char.setCurrentText(a.character)
        idx = self.a_motion.findData(a.motion)
        self.a_motion.setCurrentIndex(max(idx, 0))
        self.a_x.setText(str(a.x)); self.a_y.setText(str(a.y)); self.a_scale.setText(str(a.scale))

    def _apply_actor(self) -> None:
        row = self.actor_list.currentRow()
        if not (0 <= row < len(self.current.actors)):
            return
        a = self.current.actors[row]
        a.character = self.a_char.currentData()
        a.motion = self.a_motion.currentData()
        try:
            a.x = float(self.a_x.text() or a.x)
            a.y = float(self.a_y.text() or a.y)
            a.scale = float(self.a_scale.text() or a.scale)
        except ValueError:
            self.statusBar().showMessage("قيم مكان/حجم الشخصية غير صالحة.", 8000)
            return
        self._actors_refresh()
        self.statusBar().showMessage("تم تحديث الشخصية.", 5000)

    def _add_actor(self) -> None:
        self.current.actors.append(Actor(character=self.a_char.currentData() or "donkey", y=0.8, scale=0.8))
        self._actors_refresh()

    def _del_actor(self) -> None:
        row = self.actor_list.currentRow()
        if 0 <= row < len(self.current.actors):
            self.current.actors.pop(row)
            self._actors_refresh()

    def _preview_frame(self) -> None:
        self._save_scene()
        from core.scenes.engine import scene_to_svg
        w, h = self.project.resolution
        svg = scene_to_svg(self.current, w, h, 0.5, faceless=self.faceless.isChecked())
        tmp = ROOT / "out" / "frame_preview"
        tmp.parent.mkdir(exist_ok=True)
        sp = tmp.with_suffix(".svg")
        sp.write_text(svg, encoding="utf-8")
        png = tmp.with_suffix(".png")
        from core.render import renderer as _rr
        try:
            _rr.rasterize(sp, png)
        except Exception as e:  # noqa: BLE001
            self.statusBar().showMessage(f"فشلت المعاينة: {str(e)[-200:]}", 12000)
            return
        pm = QPixmap(str(png)).scaled(self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pm)
        self.statusBar().showMessage("معاينة إطار من منتصف المشهد.", 6000)

    def _add_scene(self) -> None:
        s = Scene(id=f"s{len(self.project.scenes) + 1}")
        self.project.scenes.append(s)
        QListWidgetItem(f"مشهد {s.id}", self.scene_list)


def demo_project() -> Project:
    p = Project(name="حكاية الحمار", fps=30)
    p.scenes = [
        Scene(id="s1", narration="كان ياما كان، من زمااان أوي، كان في حمار شاطر عايش في الصحرا.",
              background="desert_night", actors=[Actor(character="donkey", x=0.55, y=0.80, scale=0.8)],
              shot="wide", angle="low", move="push_in", lighting=["night"], transition="fade", title="حكاية الحمار"),
        Scene(id="s2", narration="وفي ليلة مقمرة، قرر يطلع يدور على الواحة.",
              background="desert_night", actors=[Actor(character="donkey", x=0.5, y=0.82, scale=1.0, motion="walk")],
              shot="medium", move="tracking", lighting=["night"], transition="fade"),
    ]
    return p


def main() -> None:
    app = QApplication(sys.argv)
    app.setFont(QFont("Noto Sans Arabic", 11))
    app.setStyleSheet(i18n.stylesheet(STYLE))
    app.setLayoutDirection(i18n.direction())
    win = StudioWindow(demo_project())
    app._win = win
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
