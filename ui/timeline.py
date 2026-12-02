"""شريط الزمن: المشاهد كبلوكات بعرض مدتها، مع انتقالات، تحديد، تقسيم، إعادة ترتيب."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

BLOCK_H = 56
MIN_W = 64
PX_PER_SEC = 26

COLORS = ["#3b82f6", "#2e9e6f", "#c98a2e", "#b04a5e", "#7a6cf0", "#3aa4b8"]


class TimelineWidget(QWidget):
    scene_selected = Signal(int)

    def __init__(self, window):
        super().__init__()
        self.win = window
        self.selected = 0
        self.setMinimumHeight(BLOCK_H + 70)
        v = QVBoxLayout(self)
        v.setContentsMargins(8, 6, 8, 6)
        v.addWidget(QLabel("شريط الزمن — المشاهد والانتقالات", objectName="section"))
        self.strip = _Strip(self)
        v.addWidget(self.strip)
        row = QHBoxLayout()
        for text, fn in (("✂ تقسيم المشهد", self._split),
                         ("⬅ نقل يسارا", lambda: self._move(-1)),
                         ("نقل يمينا ➡", lambda: self._move(1)),
                         ("🗑 حذف المشهد", self._delete)):
            b = QPushButton(text, objectName="ghost")
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)

    @property
    def project(self):
        return self.win.project

    def refresh(self) -> None:
        self.strip.update()

    def select(self, i: int) -> None:
        if 0 <= i < len(self.project.scenes):
            self.selected = i
            self.scene_selected.emit(i)
            self.strip.update()

    def _split(self) -> None:
        scenes = self.project.scenes
        if not (0 <= self.selected < len(scenes)):
            return
        s = scenes[self.selected]
        import copy
        s2 = copy.deepcopy(s)
        s2.id = f"{s.id}b"
        s2.title = ""
        if s.duration:
            s.duration = round(s.duration / 2, 2)
            s2.duration = s.duration
        scenes.insert(self.selected + 1, s2)
        self.win._refresh_scenes()
        self.refresh()
        self.win.statusBar().showMessage(f"تم تقسيم المشهد {s.id}.", 6000)

    def _move(self, d: int) -> None:
        scenes = self.project.scenes
        j = self.selected + d
        if 0 <= self.selected < len(scenes) and 0 <= j < len(scenes):
            scenes[self.selected], scenes[j] = scenes[j], scenes[self.selected]
            self.selected = j
            self.win._refresh_scenes()
            self.win.scene_list.setCurrentRow(j)
            self.refresh()

    def _delete(self) -> None:
        scenes = self.project.scenes
        if 0 <= self.selected < len(scenes) and len(scenes) > 1:
            scenes.pop(self.selected)
            self.selected = min(self.selected, len(scenes) - 1)
            self.win._refresh_scenes()
            self.refresh()


class _Strip(QWidget):
    """البلوكات المرسومة: كل مشهد بعرض مدته وبين كل اثنين علامة الانتقال.

    سحب جسم البلوك يعيد ترتيبه، وسحب حافته اليمنى/اليسرى يقص مدته.
    """

    EDGE = 10

    def __init__(self, tl: TimelineWidget):
        super().__init__()
        self.tl = tl
        self.setMinimumHeight(BLOCK_H + 26)
        self.setMouseTracking(True)
        self._drag = None  # (kind, index, start_x, orig)

    def _blocks(self) -> list[tuple[int, int, int]]:
        """يعيد (index, x, width) لكل بلوك."""
        out, x = [], 6
        scenes = self.tl.project.scenes
        for i, s in enumerate(scenes):
            w = max(int((s.duration or 4.0) * PX_PER_SEC), MIN_W)
            out.append((i, x, w))
            x += w + (74 if i + 1 < len(scenes) else 0)
        return out

    def paintEvent(self, e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        scenes = self.tl.project.scenes
        x, t = 6, 0.0
        fm = QFontMetrics(self.font())
        for i, s in enumerate(scenes):
            dur = s.duration or 4.0
            w = max(int(dur * PX_PER_SEC), MIN_W)
            color = QColor(COLORS[i % len(COLORS)])
            if i == self.tl.selected:
                color = color.lighter(125)
            p.setBrush(color)
            p.setPen(QPen(QColor("#ffffff") if i == self.tl.selected else QColor("#00000000"), 2))
            p.drawRoundedRect(x, 18, w, BLOCK_H, 8, 8)
            p.setPen(QColor("#ffffff"))
            label = f"{s.id} · {dur:.0f}ث"
            p.drawText(x + 8, 18 + 22, fm.elidedText(label, Qt.ElideRight, w - 14))
            p.setPen(QColor("#e8e6f0"))
            p.drawText(x + 8, 18 + 42, fm.elidedText(s.title or s.narration[:24] or "—", Qt.ElideRight, w - 14))
            if i + 1 < len(scenes):
                nxt = scenes[i + 1]
                p.setPen(QColor("#ffd666"))
                p.drawText(x + w + 2, 18 + 34, f"⇄ {nxt.transition}")
                x += w + 74
            t += dur
        p.setPen(QColor("#8a8f9c"))
        p.drawText(6, 12, f"الإجمالي: {t:.0f} ثانية")
        # مسطرة زمنية بعلامات كل 5 ثوان
        p.setPen(QColor("#2c3038"))
        sec = 0.0
        x_tick = 6
        while x_tick < self.width() - 20:
            p.drawLine(x_tick, 16, x_tick, 18)
            if int(sec) % 5 == 0:
                p.setPen(QColor("#5c626d"))
                p.drawText(x_tick + 2, 14, f"{int(sec)}ث")
                p.setPen(QColor("#2c3038"))
            sec += 1
            x_tick += PX_PER_SEC
        p.end()

    def mousePressEvent(self, e) -> None:  # noqa: N802
        px = e.position().x()
        for i, x, w in self._blocks():
            if x <= px <= x + w:
                self.tl.select(i)
                s = self.tl.project.scenes[i]
                kind = "move"
                if px <= x + self.EDGE:
                    kind = "trim_start"
                elif px >= x + w - self.EDGE:
                    kind = "trim_end"
                self._drag = (kind, i, px, s.duration or 4.0)
                return

    def mouseMoveEvent(self, e) -> None:  # noqa: N802
        px = e.position().x()
        if not self._drag:
            cursor = Qt.ArrowCursor
            for i, x, w in self._blocks():
                if x <= px <= x + w:
                    cursor = Qt.SizeHorCursor if (px <= x + self.EDGE or px >= x + w - self.EDGE) else Qt.OpenHandCursor
                    break
            self.setCursor(cursor)
            return
        kind, i, x0, orig = self._drag
        scenes = self.tl.project.scenes
        if kind == "move":
            # ترتيب حسب موضع السحب: لو عدّينا منتصف بلوك مجاور نبدّل
            blocks = self._blocks()
            center_targets = [(j, x + w / 2) for j, x, w in blocks if j != i]
            for j, c in center_targets:
                if (j < i and px < c) or (j > i and px > c):
                    scenes[i], scenes[j] = scenes[j], scenes[i]
                    self._drag = (kind, j, px, orig)
                    self.tl.selected = j
                    self.tl.win._refresh_scenes()
                    self.tl.win.scene_list.setCurrentRow(j)
                    self.update()
                    return
        else:
            delta = (px - x0) / PX_PER_SEC
            s = scenes[i]
            new_d = max(0.5, round(orig + delta, 1))
            if new_d != s.duration:
                s.duration = new_d
                self.update()

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802
        if self._drag and self._drag[0] != "move":
            self.tl.win.statusBar().showMessage("تم قص المدة بالسحب.", 5000)
        self._drag = None
        self.tl.win._refresh_scenes()
