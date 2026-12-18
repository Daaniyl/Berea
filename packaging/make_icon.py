"""Creates the program icon.

    python packaging/make_icon.py              draws the built-in icon (open book, right page golden)
    python packaging/make_icon.py bild.png     uses your own square picture (e.g. 1024 x 1024)

Output: src/bibleref/gui/icon.png (512 px) and packaging/icon.ico (Windows, 16-256 px).
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPainterPath  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def draw(size: int = 512) -> QImage:
    """Open book on a blue rounded square; the right page is golden ("the verse lights up")."""
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 512, size / 512)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#1F4E79"))
    p.drawRoundedRect(QRectF(16, 16, 480, 480), 100, 100)
    cy, w, h, gap = 268, 168, 160, 10
    for side in (-1, 1):
        x = 256 + side * gap
        path = QPainterPath(QPointF(x, cy - h / 2 + 18))
        path.cubicTo(QPointF(x + side * w * 0.35, cy - h / 2 - 16), QPointF(x + side * w * 0.7, cy - h / 2 - 16),
                     QPointF(x + side * w, cy - h / 2 + 6))
        path.lineTo(QPointF(x + side * w, cy + h / 2 - 10))
        path.cubicTo(QPointF(x + side * w * 0.7, cy + h / 2 - 34), QPointF(x + side * w * 0.35, cy + h / 2 - 34),
                     QPointF(x, cy + h / 2 + 8))
        path.closeSubpath()
        p.setBrush(QColor("#FFFFFF" if side < 0 else "#F5B041"))
        p.drawPath(path)
    p.end()
    return img


def main() -> int:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)  # noqa: F841
    png = ROOT / "src" / "bibleref" / "gui" / "icon.png"
    if len(sys.argv) > 1:
        src = QImage(sys.argv[1])
        if src.isNull():
            print(f"Bild nicht lesbar: {sys.argv[1]}")
            return 1
        if src.width() != src.height():
            side = min(src.width(), src.height())   # crop to a centred square
            src = src.copy((src.width() - side) // 2, (src.height() - side) // 2, side, side)
        img = src.convertToFormat(QImage.Format.Format_ARGB32).scaled(
            512, 512, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    else:
        img = draw(512)
    img.save(str(png))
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
