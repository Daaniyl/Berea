# PyInstaller-Bauplan für alle Systeme. Aufruf: python packaging/build.py
# -*- mode: python -*-
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

ROOT = Path(SPECPATH).parent
sys.path.insert(0, str(ROOT / "src"))
from bibleref import APP_NAME, __version__  # noqa: E402

APP_FILE = "Bibelstellen-OpenLP"   # Dateiname des Programms (ohne Leer- und Sonderzeichen)

datas = collect_data_files("faster_whisper")            # Silero-VAD-Modell
datas += collect_data_files("bibleref", includes=["gui/icon.png"])
datas += collect_data_files("_sounddevice_data")        # PortAudio (Windows/macOS)
binaries = collect_dynamic_libs("ctranslate2") + collect_dynamic_libs("onnxruntime") + \
    collect_dynamic_libs("_sounddevice_data")

a = Analysis(
    [str(ROOT / "packaging" / "start.py")],
    pathex=[str(ROOT / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=["bibleref.gui.selftest", "sounddevice", "_sounddevice_data"],
    excludes=["tkinter", "matplotlib", "IPython", "pytest", "torch", "PyQt5", "PyQt6"],
    noarchive=False,
)
pyz = PYZ(a.pure)
icon = str(ROOT / "packaging" / ("icon.ico" if sys.platform == "win32" else "../src/bibleref/gui/icon.png"))
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name=APP_FILE,
    console=False,
    icon=icon,
    version=str(ROOT / "packaging" / "windows" / "version.txt") if sys.platform == "win32" else None,
)
coll = COLLECT(exe, a.binaries, a.datas, name=APP_FILE)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name=f"{APP_FILE}.app",
        icon=icon,
        bundle_identifier="org.bibleref.openlp",
        version=__version__,
        info_plist={
            "CFBundleDisplayName": APP_NAME,
            "CFBundleShortVersionString": __version__,
            "NSMicrophoneUsageDescription":
                "Das Programm hört die Predigt mit, um Bibelstellen zu erkennen. Es wird nichts gespeichert. / "
                "The program listens to the sermon to detect Bible references. Nothing is recorded.",
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "11.0",
        },
    )
