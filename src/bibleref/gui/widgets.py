"""Small custom widgets: level meter, segmented mode switch, status pills in the table."""

from __future__ import annotations

import time

from PySide6.QtCore import QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath
from PySide6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QPushButton, QSizePolicy, QStyle,
                               QStyledItemDelegate, QWidget)

from . import theme
from .texts import tr

STATUS_ROLE = Qt.ItemDataRole.UserRole + 1     # raw presenter status of a table row


class LevelMeter(QWidget):
    """Level meter, −60 … 0 dB, as a rounded bar. Green up to −12 dB, gold up to −3, red above."""

    LOW, HIGH = -60.0, 0.0

    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = self.LOW
        self.peak_db = self.LOW
        self._peak_time = 0.0
        self.clip_until = 0.0
        self.setMinimumSize(120, 14)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setToolTip(tr("level"))
        self._decay = QTimer(self, interval=100, timeout=self._fall)
        self._decay.start()

    def sizeHint(self) -> QSize:
        return QSize(180, 14)

    def set_level(self, rms_db: float, clipping: bool = False) -> None:
        self.db = max(self.LOW, min(self.HIGH, rms_db))
        now = time.monotonic()
        if self.db >= self.peak_db or now - self._peak_time > 1.5:
            self.peak_db, self._peak_time = self.db, now
        if clipping:
            self.clip_until = now + 2.0
        self.update()

    def _fall(self) -> None:
        if self.db > self.LOW:
            self.db = max(self.LOW, self.db - 1.5)
            self.update()

    def _x(self, db: float, width: float) -> float:
        return (db - self.LOW) / (self.HIGH - self.LOW) * width

    def paintEvent(self, _event) -> None:
        c = theme.current()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        bar = QRectF(0, (h - 10) / 2, w, 10)
        track = QPainterPath()
        track.addRoundedRect(bar, 5, 5)
        p.fillPath(track, QColor(c.chip))
        p.setClipPath(track)
        x = self._x(self.db, w)
        for lo, hi, color in ((self.LOW, -12, theme.GREEN), (-12, -3, theme.GOLD), (-3, 0, theme.RED)):
            a, b = self._x(lo, w), min(self._x(hi, w), x)
            if b > a:
                p.fillRect(QRectF(a, bar.top(), b - a, bar.height()), QColor(color))
        px = self._x(self.peak_db, w)
        if self.peak_db > self.LOW:
            p.fillRect(QRectF(px - 1.5, bar.top(), 3, bar.height()), QColor(c.text))
        p.setClipping(False)
        if time.monotonic() < self.clip_until:
            p.setPen(QColor("#ffffff"))
            p.setBrush(QColor(theme.RED))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(QRectF(0, 0, w, h), h / 2, h / 2)
            p.setPen(QColor("#ffffff"))
            f = p.font()
            f.setBold(True)
            f.setPointSizeF(max(6.0, f.pointSizeF() - 2))
            p.setFont(f)
            p.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, tr("clipping"))
        p.end()


class SegmentedControl(QFrame):
    """A row of buttons of which exactly one is on – used for the mode (check / live / service).

    Offers the parts of the QComboBox interface the window and the tests use.
    """

    currentIndexChanged = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("segments")
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(3, 3, 3, 3)
        self._layout.setSpacing(2)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._group.idClicked.connect(self._clicked)
        self._items: list[tuple[str, object]] = []
        self._index = -1

    def addItem(self, text: str, data=None, tooltip: str = "") -> None:
        btn = QPushButton(text)
        btn.setObjectName("segment")
        btn.setCheckable(True)
        btn.setToolTip(tooltip)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._group.addButton(btn, len(self._items))
        self._layout.addWidget(btn)
        self._items.append((text, data))
        if self._index < 0:
            self.setCurrentIndex(0)

    def clear(self) -> None:
        for btn in self._group.buttons():
            self._group.removeButton(btn)
            btn.deleteLater()
        self._items.clear()
        self._index = -1

    def count(self) -> int:
        return len(self._items)

    def itemText(self, i: int) -> str:
        return self._items[i][0] if 0 <= i < len(self._items) else ""

    def itemData(self, i: int):
        return self._items[i][1] if 0 <= i < len(self._items) else None

    def findData(self, data) -> int:
        return next((i for i, (_t, d) in enumerate(self._items) if d == data), -1)

    def currentIndex(self) -> int:
        return self._index

    def currentData(self):
        return self.itemData(self._index)

    def setCurrentIndex(self, i: int) -> None:
        if not 0 <= i < len(self._items):
            return
        btn = self._group.button(i)
        btn.setChecked(True)
        if i != self._index:
            self._index = i
            if not self.signalsBlocked():
                self.currentIndexChanged.emit(i)

    def _clicked(self, i: int) -> None:
        self.setCurrentIndex(i)


class RowDelegate(QStyledItemDelegate):
    """Normal cell with a thin line below each row."""

    def paint(self, painter, option, index) -> None:
        super().paint(painter, option, index)
        painter.save()
        painter.setPen(QColor(theme.current().border))
        painter.drawLine(option.rect.bottomLeft(), option.rect.bottomRight())
        painter.restore()


class StatusDelegate(QStyledItemDelegate):
    """Draws the status column as a coloured pill, followed by an optional note in grey."""

    def _colours(self, status: str):
        c = theme.current()
        from ..presenter import IN_SERVICE, INVALID, LIVE, MISSING_BOOK, NEW, SHOWN
        from .engine import DETECTED
        if status == LIVE:
            return c.live_bg, c.live_text
        if status in (NEW, DETECTED):
            return c.new_bg, c.new_text
        if status in (INVALID, MISSING_BOOK):
            return c.warn_bg, c.warn_text
        if status in (SHOWN, IN_SERVICE):
            return c.shown_bg, c.shown_text
        return "transparent", c.muted

    def paint(self, painter, option, index) -> None:
        status = index.data(STATUS_ROLE)
        if status is None:
            return super().paint(painter, option, index)
        from .texts import tr_status
        c = theme.current()
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, QColor(c.row_sel))
        painter.setPen(QColor(c.border))
        painter.drawLine(option.rect.bottomLeft(), option.rect.bottomRight())
        label = tr_status(status)
        if status == "live":
            label = "● " + label
        f = QFont(option.font)
        f.setBold(True)
        f.setPointSizeF(max(7.0, f.pointSizeF() - 1))
        fm = QFontMetrics(f)
        bg, fg = self._colours(status)
        h = fm.height() + 6
        w = fm.horizontalAdvance(label) + 18
        r = option.rect
        pill = QRectF(r.left() + 8, r.top() + (r.height() - h) / 2, w, h)
        if bg != "transparent":
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(bg))
            painter.drawRoundedRect(pill, h / 2, h / 2)
        painter.setFont(f)
        painter.setPen(QColor(fg))
        painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, label)
        note = index.data(Qt.ItemDataRole.UserRole + 2) or ""
        if note:
            painter.setFont(option.font)
            painter.setPen(QColor(c.muted))
            rest = QRectF(pill.right() + 8, r.top(), r.right() - pill.right() - 12, r.height())
            text = QFontMetrics(option.font).elidedText(note, Qt.TextElideMode.ElideRight, int(rest.width()))
            painter.drawText(rest, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
        painter.restore()

    def sizeHint(self, option, index) -> QSize:
        size = super().sizeHint(option, index)
        status = index.data(STATUS_ROLE)
        if status is None:
            return size
        from .texts import tr_status
        f = QFont(option.font)
        f.setBold(True)
        extra = QFontMetrics(option.font).horizontalAdvance(index.data(Qt.ItemDataRole.UserRole + 2) or "")
        w = QFontMetrics(f).horizontalAdvance("● " + tr_status(status)) + 40 + min(extra, 260)
        return QSize(max(size.width(), w), max(size.height(), 40))
