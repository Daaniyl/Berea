"""Grafische Oberfläche (PySide6) / graphical interface."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print("Für die Oberfläche fehlt PySide6. Installation: pip install \"bibleref[gui]\"\n"
              "PySide6 is missing. Install: pip install \"bibleref[gui]\"")
        return 1
    from .. import config
    from .texts import set_language, tr
    from .window import MainWindow

    settings = config.load()
    set_language(settings.ui_language)
    app = QApplication(sys.argv if argv is None else argv)
    app.setApplicationName(tr("app_title"))
    win = MainWindow(settings)
    win.show()
    return app.exec()
