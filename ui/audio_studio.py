"""استوديو الصوت — نافذة مستقلة: قص/فيد/تحسين/إيكولايزر/ضغط/سرعة-نبرة/عزل/خلط."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.audio import studio  # noqa: E402

OPS = [
    ("cut", "قص مقطع", [("start", "من ثانية"), ("end", "إلى ثانية")]),
    ("fade", "فيد دخول/خروج", [("fade_in", "دخول (ث)"), ("fade_out", "خروج (ث)")]),
    ("enhance", "تحسين تلقائي (تنقية + توحيد مستوى)", []),
    ("eq", "إيكولايزر", [("bass", "باس dB"), ("mid", "وسط dB"), ("treble", "حدة dB")]),
    ("compress", "ضغط ديناميكي", []),
    ("speed", "سرعة / نبرة", [("speed", "السرعة (1=أصل)"), ("semitones", "نبرة ±")]),
    ("isolate", "عزل الصوت عن الموسيقى (Demucs)", []),
    ("mix", "خلط مع موسيقى خلفية", [("music", "مسار الموسيقى"), ("level", "مستوى الموسيقى 0-1")]),
]


class AudioStudioDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("استوديو الصوت")
        self.setLayoutDirection(__import__('ui.i18n', fromlist=['x']).direction())
        self.resize(560, 480)
        self.last_out: Path | None = None
        v = QVBoxLayout(self)

        v.addWidget(QLabel("ملف الصوت"))
        row = QHBoxLayout()
        self.src = QLineEdit()
        self.src.setPlaceholderText("اختار ملف صوت (wav/mp3)…")
        browse = QPushButton("استعراض…")
        browse.clicked.connect(self._browse)
        row.addWidget(self.src, 1)
        row.addWidget(browse)
        v.addLayout(row)

        v.addWidget(QLabel("العملية"))
        self.op = QComboBox()
        for key, label, _ in OPS:
            self.op.addItem(label, key)
        self.op.currentIndexChanged.connect(self._swap_params)
        v.addWidget(self.op)

        self.stack = QStackedWidget()
        self.params: list[dict[str, QLineEdit]] = []
        for _, _, fields in OPS:
            page = QWidget()
            pv = QVBoxLayout(page)
            row_widgets = {}
            for fkey, flabel in fields:
                pv.addWidget(QLabel(flabel))
                le = QLineEdit()
                pv.addWidget(le)
                row_widgets[fkey] = le
            pv.addStretch(1)
            self.stack.addWidget(page)
            self.params.append(row_widgets)
        v.addWidget(self.stack, 1)

        self.status = QLabel("")
        self.status.setWordWrap(True)
        v.addWidget(self.status)
        run = QPushButton("تنفيذ")
        run.clicked.connect(self._run_op)
        v.addWidget(run)
        self.play = QPushButton("▶ فتح الناتج")
        self.play.setEnabled(False)
        self.play.clicked.connect(lambda: self.last_out and QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.last_out))))
        v.addWidget(self.play)

    def _browse(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "اختار ملف صوت", "", "Audio (*.wav *.mp3 *.m4a *.ogg)")
        if f:
            self.src.setText(f)

    def _swap_params(self, i: int) -> None:
        self.stack.setCurrentIndex(i)

    def _num(self, le: QLineEdit, default: float) -> float:
        try:
            return float(le.text())
        except ValueError:
            return default

    def _run_op(self) -> None:
        src = self.src.text().strip()
        if not src or not Path(src).exists():
            self.status.setText("اختار ملف صوت موجود الأول.")
            return
        key = self.op.currentData()
        prm = self.params[self.op.currentIndex()]
        out_dir = Path(src).parent / "studio_out"
        out_dir.mkdir(exist_ok=True)
        stem = Path(src).stem
        try:
            if key == "cut":
                out = studio.cut(src, out_dir / f"{stem}_cut.wav",
                                 self._num(prm["start"], 0), self._num(prm["end"], studio.duration(src)))
            elif key == "fade":
                out = studio.fade(src, out_dir / f"{stem}_fade.wav",
                                  self._num(prm["fade_in"], 0.5), self._num(prm["fade_out"], 0.5))
            elif key == "enhance":
                out = studio.enhance(src, out_dir / f"{stem}_enhanced.wav")
            elif key == "eq":
                out = studio.equalizer(src, out_dir / f"{stem}_eq.wav",
                                       self._num(prm["bass"], 0), self._num(prm["mid"], 0), self._num(prm["treble"], 0))
            elif key == "compress":
                out = studio.compress(src, out_dir / f"{stem}_comp.wav")
            elif key == "speed":
                out = studio.speed_pitch(src, out_dir / f"{stem}_speed.wav",
                                         self._num(prm["speed"], 1.0), self._num(prm["semitones"], 0))
            elif key == "isolate":
                voc, acc = studio.isolate_vocals(src, out_dir / f"{stem}_isolated")
                out = voc
                self.status.setText(f"تم العزل: الصوت {voc.name} والموسيقى {acc.name}")
            elif key == "mix":
                music = prm["music"].text().strip()
                if not Path(music).exists():
                    self.status.setText("مسار الموسيقى غير موجود.")
                    return
                out = studio.mix_voice_music(src, music, out_dir / f"{stem}_mixed.wav",
                                             music_level=self._num(prm["level"], 0.18))
            else:
                return
            if key != "isolate":
                self.status.setText(f"تم: {out}")
            self.last_out = out
            self.play.setEnabled(True)
        except Exception as e:  # noqa: BLE001
            self.status.setText(f"خطأ: {e}")
