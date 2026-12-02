"""استوديو الشخصيات — توليد من نص عربي + مكتبة الشخصيات."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QByteArray, QRectF
from PySide6.QtGui import QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QPushButton, QVBoxLayout, QWidget,
)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.characters import generator  # noqa: E402

CH_DIR = ROOT / "assets" / "characters"


def svg_pixmap(svg_text: str, w: int = 260) -> QPixmap:
    r = QSvgRenderer(QByteArray(svg_text.encode("utf-8")))
    vb = r.viewBoxF()
    h = max(1, int(w * vb.height() / max(vb.width(), 1)))
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    r.render(p, QRectF(0, 0, w, h))
    p.end()
    return QPixmap.fromImage(img)


class CharacterStudioDialog(QDialog):
    """توليد شخصية من وصف مكتوب + تصفح مكتبة الشخصيات."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("استوديو الشخصيات")
        self.setLayoutDirection(__import__('ui.i18n', fromlist=['x']).direction())
        self.resize(640, 480)
        self._pending: tuple[str, dict] | None = None
        root = QHBoxLayout(self)

        # يمين: المولد
        gen = QWidget()
        gv = QVBoxLayout(gen)
        gv.addWidget(QLabel("توليد شخصية من نص"))
        self.desc = QLineEdit()
        self.desc.setPlaceholderText("مثال: أرنب أبيض صغير / جمل بني كبير / قطة برتقالي")
        gv.addWidget(self.desc)
        self.name = QLineEdit()
        self.name.setPlaceholderText("اسم الشخصية (اختياري — يُشتق من الوصف)")
        gv.addWidget(self.name)
        pbtn = QPushButton("🔍 معاينة")
        pbtn.clicked.connect(self._preview)
        gv.addWidget(pbtn)
        self.preview = QLabel("المعاينة تظهر هنا")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        self.preview.setStyleSheet("background:#12141a;border:1px dashed #333845;border-radius:10px;color:#6b7280;")
        gv.addWidget(self.preview, 1)
        self.info = QLabel("")
        self.info.setWordWrap(True)
        gv.addWidget(self.info)
        self.save_btn = QPushButton("➕ حفظ في المكتبة")
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self._save)
        gv.addWidget(self.save_btn)
        note = QLabel("الأنواع: حمار، جمل، أرنب، قطة، كلب، حصان — بنسب تشريحية مرجعية.\n"
                      "الشخصيات المولدة تدعم حركة المشي والوضع بلا ملامح تلقائيا.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#6b7280;font-size:11px;")
        gv.addWidget(note)
        root.addWidget(gen, 3)

        # يسار: المكتبة
        lib = QWidget()
        lv = QVBoxLayout(lib)
        lv.addWidget(QLabel("مكتبة الشخصيات"))
        self.lib_list = QListWidget()
        self.lib_list.currentRowChanged.connect(self._show_lib)
        lv.addWidget(self.lib_list, 1)
        self.lib_preview = QLabel("")
        self.lib_preview.setAlignment(Qt.AlignCenter)
        self.lib_preview.setMinimumSize(180, 180)
        self.lib_preview.setStyleSheet("background:#12141a;border:1px dashed #333845;border-radius:10px;color:#6b7280;")
        lv.addWidget(self.lib_preview)
        root.addWidget(lib, 2)
        self.refresh_library()

    def refresh_library(self) -> None:
        self.lib_list.clear()
        for f in sorted(CH_DIR.glob("*.svg")):
            QListWidgetItem(f.stem, self.lib_list)

    def _preview(self) -> None:
        text = self.desc.text().strip()
        if not text:
            return
        svg, spec = generator.build_svg(text)
        self._pending = (svg, spec)
        self.preview.setPixmap(svg_pixmap(svg))
        self.info.setText(f"النوع: {spec['species']} · اللون: {spec['color']} · الحجم: {spec['size']}")
        self.save_btn.setEnabled(True)

    def _save(self) -> None:
        if not self._pending:
            return
        out = generator.generate(self.desc.text().strip(), self.name.text().strip() or None)
        self.refresh_library()
        self.info.setText(f"✅ حُفظت في المكتبة: {out.stem}")
        self.save_btn.setEnabled(False)

    def _show_lib(self, row: int) -> None:
        if row < 0:
            return
        f = CH_DIR / f"{self.lib_list.item(row).text()}.svg"
        if f.exists():
            self.lib_preview.setPixmap(svg_pixmap(f.read_text(encoding="utf-8"), 170))
