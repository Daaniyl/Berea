"""
Settings, stored as JSON.

Where: in the user's config folder (Windows %APPDATA%, macOS ~/Library/Application Support,
Linux ~/.config), or – for the portable version – in a folder "daten" next to the program
when a file "portable.txt" (or that folder) exists there.

The OpenLP password is stored in plain text in this file (like OpenLP's own settings);
the file lies in the user's profile, or on the stick for the portable version.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

APP_DIR_NAME = "bibleref"


@dataclass
class Settings:
    # audio
    device: int | None = None          # sounddevice index; None = system default
    device_name: str = ""              # to find the device again when indices change
    channel: int = 0                   # 0 = mix, 1 = left/channel 1, ...
    # speech
    model: str = "large-v3-turbo"
    language: str = "de"
    threads: int = 0
    gpu: str = ""                      # cpu | nvidia | amd; "" = as chosen in the installer (else cpu)
    # OpenLP
    openlp_host: str = "127.0.0.1"
    openlp_port: int = 4316
    openlp_user: str = ""
    openlp_password: str = ""
    bible: str = ""                    # "" = the one selected in OpenLP
    online_bible: bool = False         # OpenLP uses an online bible: never search it (OpenLP 3.1 crashes)
    online_names: str = "en"           # book names sent in that mode: "en" (OpenLP default) or "de"
    # behaviour
    mode: str = "pruefen"              # pruefen | live | ablauf
    threshold: float = 0.85
    lock_seconds: float = 8.0
    protect_other_items: bool = True
    allow_service_mode: bool = False   # experimental, OpenLP crashes
    # interface
    ui_language: str = "de"
    theme: str = "auto"                # auto | hell | dunkel
    window_geometry: str = ""
    extra: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict) -> "Settings":
        known = {f.name for f in fields(cls)}
        s = cls(**{k: v for k, v in data.items() if k in known})
        s.extra = {k: v for k, v in data.items() if k not in known} | dict(s.extra or {})
        return s

    def to_dict(self) -> dict:
        return asdict(self)


def program_dir() -> Path:
    """Folder of the program (the executable when frozen, else the project root)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def is_portable(base: Path | None = None) -> bool:
    base = base or program_dir()
    return (base / "portable.txt").exists() or (base / "daten").is_dir()


def data_dir(base: Path | None = None) -> Path:
    """Folder for settings (and, in the portable version, the speech models)."""
    base = base or program_dir()
    if is_portable(base):
        return base / "daten"
    if sys.platform == "win32":
        root = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return root / APP_DIR_NAME


def model_dir(base: Path | None = None) -> Path | None:
    """Where speech models go: inside the portable folder, else the default HF cache (None)."""
    return data_dir(base) / "modelle" if is_portable(base) else None


def settings_path(base: Path | None = None) -> Path:
    return data_dir(base) / "einstellungen.json"


def load(path: Path | None = None) -> Settings:
    path = path or settings_path()
    try:
        return Settings.from_dict(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return Settings()


def save(settings: Settings, path: Path | None = None) -> None:
    path = path or settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(settings.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
