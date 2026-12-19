"""
Self-test of the packaged program: are all parts there and do they work?

Used by the build pipeline after packaging (and useful for support):
    Programm --selbsttest bericht.txt [--modell tiny]
Exit code 0 = everything works.
"""

from __future__ import annotations

import platform
import sys
import tempfile
import time
import traceback
import wave
from pathlib import Path


def _checks(model: str | None):
    def detection():
        from .. import find_references
        refs = [r.display() for r in find_references("Wir lesen aus dem Römerbrief, Kapitel 8, die Verse 28 bis 30")]
        assert refs == ["Röm 8,28–30"], refs
        return refs[0]

    def qt():
        from PySide6 import __version__
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from .. import config
        from . import theme
        from .engine import Engine
        from .window import MainWindow
        win = MainWindow(config.Settings(), Engine(), save_settings=False, devices=[])
        for name in ("dunkel", "hell"):              # build and draw the window in both looks
            theme.apply(app, name)
            win.theme_changed()
            assert not win.grab().isNull()
        win.engine.shutdown()
        win.close()
        win.deleteLater()
        app.processEvents()
        return f"PySide6 {__version__}, Plattform {app.platformName()}, Fenster hell und dunkel"

    def audio_devices():
        from ..audio import list_input_devices
        return f"{len(list_input_devices())} Audioeingänge"

    def decode():
        import numpy as np
        from faster_whisper.audio import decode_audio
        path = Path(tempfile.gettempdir()) / "selbsttest.wav"
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(44100)
            w.writeframes((np.sin(np.arange(44100) * 0.05) * 8000).astype("<i2").tobytes())
        audio = decode_audio(str(path), sampling_rate=16000)
        path.unlink(missing_ok=True)
        assert abs(len(audio) - 16000) < 200, len(audio)
        return "Audiodatei gelesen (PyAV)"

    def vad():
        import numpy as np
        from ..speech import best_vad
        fn, name = best_vad()
        assert name == "silero", name
        fn(np.zeros(16000, dtype=np.float32))
        return "Silero-VAD"

    def whisper():
        import ctranslate2
        from ..speech import Utterance, WhisperTranscriber
        from .. import config
        md = config.model_dir()
        t0 = time.monotonic()
        tr = WhisperTranscriber(model, "de", model_dir=str(md) if md else None)
        import numpy as np
        tr.transcribe(Utterance(np.zeros(16000, dtype=np.float32), 0.0, 1.0))
        return f"Modell „{model}“ geladen und gerechnet in {time.monotonic() - t0:.0f} s (CTranslate2 {ctranslate2.__version__})"

    def helper_process():
        # macOS starts multiprocessing helpers with this program's own file. The packaged
        # program must run the helper and quit, not open another window (bug in 0.9.0).
        if not getattr(sys, "frozen", False) or sys.platform == "win32":
            return "nicht nötig"
        import os
        import subprocess
        r, w = os.pipe()
        os.close(w)                                  # helper reads until end of pipe, then quits
        try:
            proc = subprocess.run([sys.executable, "-B", "-S", "-I", "-c",
                                   f"from multiprocessing.resource_tracker import main;main({r})"],
                                  pass_fds=(r,), stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        except subprocess.TimeoutExpired:
            raise AssertionError("Hilfsprozess startet das Programm erneut (Fenster öffnet sich)") from None
        finally:
            os.close(r)
        return f"Hilfsprozess beendet sich sofort (Code {proc.returncode})"

    def folders():
        from .. import config
        kind = "portabel" if config.is_portable() else "installiert"
        return f"{config.data_dir()} ({kind}), Modelle: {config.model_dir() or 'Standard-Cache'}"

    checks = [("Datenordner", folders), ("Erkennung", detection), ("Oberfläche", qt), ("Audiogeräte", audio_devices),
              ("Audiodateien", decode), ("Sprechpausen", vad), ("Hilfsprozesse", helper_process)]
    if model:
        checks.append(("Spracherkennung", whisper))
    return checks


def run(report: str | None = None, model: str | None = None) -> int:
    from .. import APP_NAME, __version__

    lines = [f"{APP_NAME} {__version__} – Selbsttest",
             f"System: {platform.platform()}, Python {platform.python_version()}, "
             f"{'Paket' if getattr(sys, 'frozen', False) else 'Quellcode'}"]
    ok = True
    for name, fn in _checks(model):
        try:
            lines.append(f"✓ {name}: {fn()}")
        except Exception as e:  # noqa: BLE001
            ok = False
            lines.append(f"✗ {name}: {type(e).__name__}: {e}")
            lines.append("  " + traceback.format_exc().replace("\n", "\n  "))
    lines.append("ERGEBNIS: OK" if ok else "ERGEBNIS: FEHLER")
    text = "\n".join(lines) + "\n"
    if report:
        Path(report).write_text(text, encoding="utf-8")
    try:
        sys.stdout.write(text)
        sys.stdout.flush()
    except Exception:  # noqa: BLE001
        pass
    return 0 if ok else 1
