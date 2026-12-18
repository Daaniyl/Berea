"""Grafische Oberfläche (PySide6) / graphical interface – also the entry point of the packaged program.

    Programm                    Oberfläche starten
    Programm --selbsttest DATEI  prüfen, ob alle Bestandteile im Paket laufen (für die Paket-Prüfung)
"""

from __future__ import annotations

import os
import sys


def _log_to_file() -> None:
    """A packaged windowed program has no console (sys.stdout is None on Windows). Downloads and
    libraries write progress to stderr, so send it to a log file in the data folder instead."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    from .. import config

    try:
        folder = config.data_dir()
        folder.mkdir(parents=True, exist_ok=True)
        log = open(folder / "protokoll.txt", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
    except OSError:
        log = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115
    sys.stdout = sys.stdout or log
    sys.stderr = sys.stderr or log


def _portable_models() -> None:
    """Portable version: keep the Hugging Face download cache inside the portable folder."""
    from .. import config

    md = config.model_dir()
    if md is not None:
        os.environ.setdefault("HF_HOME", str(md / "hf"))


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    _log_to_file()
    _portable_models()
    if "--selbsttest" in argv:
        from .selftest import run
        i = argv.index("--selbsttest")
        report = argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else None
        model = argv[argv.index("--modell") + 1] if "--modell" in argv else None
        return run(report, model)
    try:
        from PySide6.QtGui import QIcon
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print("Für die Oberfläche fehlt PySide6. Installation: pip install \"bibleref[gui]\"\n"
              "PySide6 is missing. Install: pip install \"bibleref[gui]\"")
        return 1
    from .. import APP_NAME, config
    from .texts import set_language
    from .window import MainWindow

    settings = config.load()
    set_language(settings.ui_language)
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    icon = os.path.join(os.path.dirname(__file__), "icon.png")
    if os.path.exists(icon):
        app.setWindowIcon(QIcon(icon))
    win = MainWindow(settings)
    win.show()
    return app.exec()
