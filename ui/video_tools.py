"""أدوات الفيديو — نافذة: قص/دمج/سرعة/نص/فلاتر/مقاس/مزج موسيقى."""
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
from core.video import edit as vedit  # noqa: E402

OPS = [
    ("trim", "قص مقطع", [("start", "من ثانية"), ("end", "إلى ثانية")]),
    ("speed", "تغيير السرعة", [("factor", "المعامل (1=أصل، 0.5..4)")]),
    ("text", "نص على الفيديو", [("text", "النص"), ("position", "المكان: bottom/center/top")]),
    ("filter", "فلتر لوني", []),
    ("resize", "تغيير المقاس", [("width", "العرض"), ("height", "الارتفاع")]),
    ("music", "مزج موسيقى خلفية", [("music", "مسار الموسيقى"), ("level", "المستوى 0-1")]),
]


class VideoToolsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("أدوات الفيديو")
        self.setLayoutDirection(__import__('ui.i18n', fromlist=['x']).direction())
        self.resize(560, 480)
        self.last_out: Path | None = None
        v = QVBoxLayout(self)

        v.addWidget(QLabel("ملف الفيديو"))
        row = QHBoxLayout()
        self.src = QLineEdit()
        self.src.setPlaceholderText("اختار فيديو (mp4)…")
        browse = QPushButton("استعراض…")
        browse.clicked.connect(self._browse)
        row.addWidget(self.src, 1)
        row.addWidget(browse)
        v.addLayout(row)

        v.addWidget(QLabel("العملية"))
        self.op = QComboBox()
        for key, label, _ in OPS:
            self.op.addItem(label, key)
        self.op.currentIndexChanged.connect(self._swap)
        v.addWidget(self.op)

        self.stack = QStackedWidget()
        self.params: list[dict] = []
        for key, _, fields in OPS:
            page = QWidget()
            pv = QVBoxLayout(page)
            widgets = {}
            if key == "filter":
                cb = QComboBox()
                for f in vedit.FILTERS:
                    cb.addItem(f, f)
                pv.addWidget(QLabel("الفلتر"))
                pv.addWidget(cb)
                widgets["filter"] = cb
            for fkey, flabel in fields:
                pv.addWidget(QLabel(flabel))
                le = QLineEdit()
                pv.addWidget(le)
                widgets[fkey] = le
            pv.addStretch(1)
            self.stack.addWidget(page)
            self.params.append(widgets)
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
        f, _ = QFileDialog.getOpenFileName(self, "اختار فيديو", "", "Video (*.mp4 *.mov *.mkv *.webm)")
        if f:
            self.src.setText(f)

    def _swap(self, i: int) -> None:
        self.stack.setCurrentIndex(i)

    def _num(self, le: QLineEdit, default: float) -> float:
        try:
            return float(le.text())
        except ValueError:
            return default

    def _run_op(self) -> None:
        src = self.src.text().strip()
        if not src or not Path(src).exists():
            self.status.setText("اختار ملف فيديو موجود الأول.")
            return
        key = self.op.currentData()
        prm = self.params[self.op.currentIndex()]
        out_dir = Path(src).parent / "video_out"
        out_dir.mkdir(exist_ok=True)
        stem = Path(src).stem
        out = out_dir / f"{stem}_{key}.mp4"
        try:
            if key == "trim":
                vedit.trim(src, out, self._num(prm["start"], 0), self._num(prm["end"], 10**6))
            elif key == "speed":
                vedit.change_speed(src, out, self._num(prm["factor"], 1.0))
            elif key == "text":
                vedit.add_text(src, out, prm["text"].text() or "نص", position=prm["position"].text() or "bottom")
            elif key == "filter":
                vedit.apply_filter(src, out, prm["filter"].currentData())
            elif key == "resize":
                vedit.resize_video(src, out, int(self._num(prm["width"], 1080)), int(self._num(prm["height"], 1920)))
            elif key == "music":
                music = prm["music"].text().strip()
                if not Path(music).exists():
                    self.status.setText("مسار الموسيقى غير موجود.")
                    return
                vedit.mix_music(src, music, out, level=self._num(prm["level"], 0.18))
            self.status.setText(f"تم: {out}")
            self.last_out = out
            self.play.setEnabled(True)
        except Exception as e:  # noqa: BLE001
            self.status.setText(f"خطأ: {e}")
