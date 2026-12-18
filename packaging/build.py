"""
Baut das Programm als eigenständiges Paket für das aktuelle System.

    python packaging/build.py            bauen + Pakete schnüren (dist/pakete/)
    python packaging/build.py --pruefen  zusätzlich den Selbsttest des fertigen Programms ausführen
    python packaging/build.py --pruefen --modell tiny   … mit kleinem Sprachmodell (lädt ca. 75 MB)

Ergebnis je System:
    Windows: Ordner für den Installer (Inno Setup, siehe windows/installer.iss) + portable ZIP
    macOS:   .app in einer .dmg
    Linux:   portables .tar.gz (mit Startskript zum Anlegen eines Menüeintrags)

Benötigt: pip install -e ".[live,gui]" pyinstaller pillow
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bibleref import APP_NAME, __version__  # noqa: E402

APP_FILE = "Bibelstellen-OpenLP"
DIST = ROOT / "dist"
OUT = DIST / "pakete"

PORTABLE_NOTE = f"""{APP_NAME} {__version__} – portable Version

Diese Datei sorgt dafür, dass Einstellungen und Sprachmodelle im Ordner „daten“
neben dem Programm gespeichert werden (z. B. auf einem USB-Stick).
Nicht löschen, sonst verhält sich das Programm wie eine normale Installation.

This file makes the program keep its settings and speech models in the folder
"daten" next to it (e.g. on a USB stick). Do not delete it.
"""

README = f"""{APP_NAME} {__version__}

Erkennt Bibelstellen in der Predigt und zeigt sie in OpenLP.
Anleitung: https://github.com/Daaniyl/OpenLP_speech-to-text

Beim ersten Start wird das Sprachmodell heruntergeladen (ca. 1,6 GB, einmalig).
In OpenLP muss die Fernsteuerung (Remote) aktiv sein.

Detects Bible references in the sermon and shows them in OpenLP.
On first start the speech model is downloaded (about 1.6 GB, once).
OpenLP's remote plugin must be enabled.

Lizenz / License: GNU GPL Version 3 oder neuer / or later (siehe/see LIZENZ.txt).
"""


def arch() -> str:
    m = platform.machine().lower()
    return {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(m, m)


def system() -> str:
    return {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")


def windows_version_file() -> None:
    nums = [int(x) for x in __version__.split(".")] + [0]
    t = ", ".join(str(n) for n in nums[:4])
    text = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers=({t}), prodvers=({t}), mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1,
                    subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040704b0', [
      StringStruct('FileDescription', '{APP_NAME}'),
      StringStruct('ProductName', '{APP_NAME}'),
      StringStruct('FileVersion', '{__version__}'),
      StringStruct('ProductVersion', '{__version__}'),
      StringStruct('OriginalFilename', '{APP_FILE}.exe')])]),
    VarFileInfo([VarStruct('Translation', [0x0407, 1200])])])
"""
    (ROOT / "packaging" / "windows").mkdir(exist_ok=True)
    (ROOT / "packaging" / "windows" / "version.txt").write_text(text, encoding="utf-8")


def pyinstaller() -> Path:
    if sys.platform == "win32":
        windows_version_file()
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                    "--distpath", str(DIST), "--workpath", str(ROOT / "build"),
                    str(ROOT / "packaging" / "bibleref.spec")], check=True)
    return DIST / (f"{APP_FILE}.app" if sys.platform == "darwin" else APP_FILE)


def executable(built: Path) -> Path:
    if sys.platform == "darwin":
        return built / "Contents" / "MacOS" / APP_FILE
    return built / (f"{APP_FILE}.exe" if sys.platform == "win32" else APP_FILE)


def portable_copy(built: Path, name: str) -> Path:
    stage = DIST / "stage" / name
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(built, stage, symlinks=True)
    (stage / "portable.txt").write_text(PORTABLE_NOTE, encoding="utf-8")
    (stage / "daten").mkdir(exist_ok=True)
    (stage / "LIESMICH.txt").write_text(README, encoding="utf-8")
    shutil.copyfile(ROOT / "LICENSE", stage / "LIZENZ.txt")
    return stage


def package(built: Path) -> list[Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    base = f"{APP_FILE}-{__version__}-{system()}-{arch()}"
    made = []
    if sys.platform == "win32":
        stage = portable_copy(built, APP_FILE)
        z = OUT / f"{base}-portable.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in stage.rglob("*"):
                zf.write(f, Path(APP_FILE) / f.relative_to(stage))
        made.append(z)
        (built / "LIESMICH.txt").write_text(README, encoding="utf-8")   # for the installer
        shutil.copyfile(ROOT / "LICENSE", built / "LIZENZ.txt")
    elif sys.platform == "darwin":
        stage = DIST / "stage" / "dmg"
        shutil.rmtree(stage, ignore_errors=True)
        stage.mkdir(parents=True)
        subprocess.run(["ditto", str(built), str(stage / built.name)], check=True)
        os.symlink("/Applications", stage / "Programme (Applications)")
        (stage / "LIESMICH.txt").write_text(README, encoding="utf-8")
        shutil.copyfile(ROOT / "LICENSE", stage / "LIZENZ.txt")
        dmg = OUT / f"{base}.dmg"
        dmg.unlink(missing_ok=True)
        subprocess.run(["hdiutil", "create", "-volname", APP_NAME, "-srcfolder", str(stage),
                        "-ov", "-format", "UDZO", str(dmg)], check=True)
        made.append(dmg)
    else:
        stage = portable_copy(built, APP_FILE)
        shutil.copy(ROOT / "packaging" / "linux" / "menueintrag-anlegen.sh", stage)
        shutil.copy(ROOT / "src" / "bibleref" / "gui" / "icon.png", stage / "icon.png")
        t = OUT / f"{base}.tar.gz"
        with tarfile.open(t, "w:gz") as tf:
            tf.add(stage, arcname=APP_FILE)
        made.append(t)
    return made


def selftest(built: Path, model: str | None) -> int:
    report = DIST / "selbsttest.txt"
    cmd = [str(executable(built)), "--selbsttest", str(report)] + (["--modell", model] if model else [])
    code = subprocess.run(cmd, timeout=600).returncode
    print(report.read_text(encoding="utf-8") if report.exists() else "(kein Bericht)")
    return code


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):  # Windows-Konsole: ✓ und Umlaute sicher ausgeben
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser()
    p.add_argument("--pruefen", action="store_true", help="Selbsttest des gebauten Programms")
    p.add_argument("--modell", default=None, help="Sprachmodell für den Selbsttest, z. B. tiny")
    p.add_argument("--nur-pruefen", action="store_true", help="nicht bauen, nur prüfen")
    a = p.parse_args()
    built = DIST / (f"{APP_FILE}.app" if sys.platform == "darwin" else APP_FILE)
    if not a.nur_pruefen:
        built = pyinstaller()
    if a.pruefen or a.nur_pruefen:
        if selftest(built, a.modell) != 0:
            print("Selbsttest FEHLGESCHLAGEN")
            return 1
    if not a.nur_pruefen:
        for f in package(built):
            print(f"Paket: {f} ({f.stat().st_size / 1e6:.0f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
