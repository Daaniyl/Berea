"""Small custom widgets."""

from __future__ import annotations

import time

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QSizePolicy, QWidget

from .texts import tr


class LevelMeter(QWidget):
    """Horizontal level meter, −60 … 0 dB. Green up to −12 dB, yellow up to −3, red above."""

    LOW, HIGH = -60.0, 0.0

    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = self.LOW
        self.peak_db = self.LOW
        self._peak_time = 0.0
        self.clip_until = 0.0
        self.setMinimumSize(180, 22)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._decay = QTimer(self, interval=100, timeout=self._fall)
        self._decay.start()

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
        p = QPainter(self)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, QColor("#1e1e1e"))
        x = self._x(self.db, w)
        for lo, hi, color in ((self.LOW, -12, "#2ecc71"), (-12, -3, "#f1c40f"), (-3, 0, "#e74c3c")):
            a, b = self._x(lo, w), min(self._x(hi, w), x)
            if b > a:
                p.fillRect(QRectF(a, 2, b - a, h - 4), QColor(color))
        px = self._x(self.peak_db, w)
        p.fillRect(QRectF(px - 1, 2, 2, h - 4), QColor("#ffffff"))
        p.setPen(QColor("#888888"))
        for db in (-48, -36, -24, -12, -6):
            gx = self._x(db, w)
            p.drawLine(int(gx), h - 5, int(gx), h - 1)
        if time.monotonic() < self.clip_until:
            p.setPen(QColor("#ffffff"))
            p.fillRect(QRectF(w - 110, 0, 110, h), QColor("#c0392b"))
            p.drawText(QRectF(w - 110, 0, 110, h), Qt.AlignmentFlag.AlignCenter, tr("clipping"))
        p.end()
