"""Draws the program icon (open book with sound waves) with Qt.

    python packaging/make_icon.py   ->  src/bibleref/gui/icon.png (512 px), packaging/icon.ico
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPainterPath, QPen  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def draw(size: int = 512) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = size / 512
    p.scale(s, s)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#1f4e79"))
    p.drawRoundedRect(QRectF(16, 16, 480, 480), 96, 96)
    # open book
    p.setBrush(QColor("#ffffff"))
    for side in (-1, 1):
        path = QPainterPath(QPointF(256, 300))
        path.cubicTo(QPointF(256 + side * 60, 270), QPointF(256 + side * 130, 270), QPointF(256 + side * 170, 290))
        path.lineTo(QPointF(256 + side * 170, 430))
        path.cubicTo(QPointF(256 + side * 130, 410), QPointF(256 + side * 60, 410), QPointF(256, 440))
        path.closeSubpath()
        p.drawPath(path)
    p.setPen(QPen(QColor("#1f4e79"), 8))
    p.drawLine(QPointF(256, 300), QPointF(256, 440))
    # sound waves above the book
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i, r in enumerate((50, 100, 150)):
        p.setPen(QPen(QColor("#f5b041" if i == 0 else "#ffffff"), 26, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(256 - r, 250 - r, 2 * r, 2 * r), 50 * 16, 80 * 16)
    p.end()
    return img


def main() -> int:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)  # noqa: F841
    png = ROOT / "src" / "bibleref" / "gui" / "icon.png"
    draw(512).save(str(png))
    try:
        from PIL import Image
        Image.open(png).save(ROOT / "packaging" / "icon.ico",
                             sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    except ImportError:
        print("Pillow fehlt – icon.ico nicht erzeugt")
    print(f"gespeichert: {png}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
