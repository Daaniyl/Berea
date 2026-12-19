"""
Graphics cards (Windows): optional packages that let the speech recognition run on the graphics card.

Berea's packages compute on the processor. A graphics card is about three to five times faster, but
needs libraries that are too big to ship to everybody:

- NVIDIA: cuBLAS (CUDA 12) and cuDNN 9, about 1 GB to download. The bundled CTranslate2 already
  supports CUDA, it only loads these DLLs when it first runs on the card. Berea loads them from the
  package folder beforehand.
- AMD (Radeon RX 6000/7000, experimental): a different build of CTranslate2 for ROCm/HIP with AMD's
  runtime (the "rocm-sdk" wheels). It replaces the bundled CTranslate2, so it has to be in place
  before CTranslate2 is first imported. A separate process tries it first: an AMD runtime that does
  not fit the card must not take Berea down.

The packages are attached to the GitHub release of this version and stored in the data folder
(``grafikkarte/nvidia`` or ``grafikkarte/amd``), so the portable version keeps them on the stick.
The installer only writes the choice into ``grafikkarte.txt`` next to the program.
"""

from __future__ import annotations

import importlib.abc
import importlib.machinery
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Callable

from . import __version__, config

KINDS = ("cpu", "nvidia", "amd")
REPO = "Daaniyl/Berea"
MARKER = "paket.txt"                 # first line names the package, so an old one is noticed
CHOICE_FILE = "grafikkarte.txt"      # written by the Windows installer
PROBE_ARG = "--grafikkarte-pruefen"
SIZES = {"nvidia": "1,3 GB", "amd": "0,4 GB"}

_active = "cpu"                      # what activate() switched on in this process
_dll_handles: list = []              # keep os.add_dll_directory() handles alive


def supported() -> bool:
    return sys.platform == "win32"


def asset(kind: str) -> str:
    return f"Berea-{__version__}-grafikkarte-{kind}-windows-x64.zip"


def url(kind: str) -> str:
    return f"https://github.com/{REPO}/releases/download/v{__version__}/{asset(kind)}"


def expected(kind: str) -> str:
    """Content of the marker. NVIDIA's DLLs fit every Berea version with the same CUDA/cuDNN; the AMD
    package contains Python code and must come from the same Berea version."""
    return "nvidia cuda12 cudnn9" if kind == "nvidia" else f"amd {__version__}"


def folder(kind: str, base: Path | None = None) -> Path:
    return config.data_dir(base) / "grafikkarte" / kind


def installed(kind: str, base: Path | None = None) -> bool:
    try:
        lines = (folder(kind, base) / MARKER).read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    if lines[:1] != [expected(kind)]:
        return False
    if kind == "nvidia":
        # cuDNN's parts must have exactly the version of the cudnn64_9.dll that comes with CTranslate2.
        have = next((line.split()[1] for line in lines[1:] if line.startswith("cudnn ")), None)
        need = bundled_cudnn_version()
        return not (have and need) or have == need
    return True


def bundled_cudnn_version() -> str | None:
    try:
        from importlib.util import find_spec
        spec = find_spec("ctranslate2")
        places = list(spec.submodule_search_locations or []) if spec else []
    except Exception:  # noqa: BLE001
        places = []
    if hasattr(sys, "_MEIPASS"):
        places.append(os.path.join(sys._MEIPASS, "ctranslate2"))
    for place in places:
        dll = Path(place) / "cudnn64_9.dll"
        if dll.exists():
            return file_version(dll)
    return None


def file_version(path: Path) -> str | None:
    """Version resource of a Windows DLL, e.g. "9.10.2.21"."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes
    api = ctypes.windll.version
    size = api.GetFileVersionInfoSizeW(str(path), None)
    if not size:
        return None
    buf = ctypes.create_string_buffer(size)
    ptr, length = ctypes.c_void_p(), wintypes.UINT()
    if not api.GetFileVersionInfoW(str(path), 0, size, buf) or \
            not api.VerQueryValueW(buf, "\\", ctypes.byref(ptr), ctypes.byref(length)):
        return None
    info = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_uint32 * 4)).contents   # signature, struct, MS, LS
    ms, ls = info[2], info[3]
    return f"{ms >> 16}.{ms & 0xFFFF}.{ls >> 16}.{ls & 0xFFFF}"


def installer_choice(base: Path | None = None) -> str:
    try:
        kind = (base or config.program_dir()).joinpath(CHOICE_FILE).read_text(encoding="utf-8").strip().lower()
    except OSError:
        return ""
    return kind if kind in KINDS else ""


def chosen(settings, base: Path | None = None) -> str:
    """The operator's choice in the settings, else the installer's, else the processor."""
    kind = getattr(settings, "gpu", "") or installer_choice(base) or "cpu"
    return kind if kind in KINDS else "cpu"


def active() -> str:
    return _active


# --------------------------------------------------------------------------- download

class Cancelled(Exception):
    pass


def download(kind: str, progress: Callable[[int, int], bool | None] | None = None, base: Path | None = None,
             opener=None) -> Path:
    """Download and unpack the package. ``progress(done, total)`` may return False to cancel."""
    import urllib.request

    target = folder(kind, base)
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.parent / f"{kind}.zip.part"
    opener = opener or (lambda u: urllib.request.urlopen(u, timeout=30))  # noqa: S310 – fixed https URL
    try:
        with opener(url(kind)) as response, open(part, "wb") as out:
            total = int(response.headers.get("Content-Length") or 0)
            done = 0
            while chunk := response.read(1 << 20):
                out.write(chunk)
                done += len(chunk)
                if progress and progress(done, total) is False:
                    raise Cancelled()
        fresh = target.parent / f"{kind}.neu"
        shutil.rmtree(fresh, ignore_errors=True)
        with zipfile.ZipFile(part) as z:
            z.extractall(fresh)                 # zipfile drops ".." and absolute paths
        if (fresh / MARKER).read_text(encoding="utf-8").splitlines()[:1] != [expected(kind)]:
            raise ValueError(f"{asset(kind)} passt nicht zu Berea {__version__}")
        shutil.rmtree(target, ignore_errors=True)
        fresh.rename(target)
    finally:
        part.unlink(missing_ok=True)
        shutil.rmtree(target.parent / f"{kind}.neu", ignore_errors=True)
    return target


# --------------------------------------------------------------------------- switching on

def activate(kind: str, base: Path | None = None, probe: Callable[[str], str | None] | None = None) -> str | None:
    """Make the package usable in this process. Returns None if it is, else the reason (a text key)."""
    global _active
    if kind == "cpu" or kind == _active:
        return None
    if not supported():
        return "gpu_why_windows"
    if not installed(kind, base):
        return "gpu_why_missing"
    path = folder(kind, base)
    if kind == "nvidia":
        _load_nvidia(path)
    else:
        if "ctranslate2" in sys.modules:
            return "gpu_why_restart"
        reason = (probe or probe_in_subprocess)(kind)
        if reason:
            return reason
        _use_ctranslate2_from(path)
    _active = kind
    return None


def _load_nvidia(path: Path) -> None:
    """CTranslate2 loads cuBLAS/cuDNN by name when it first runs on the card: put them on the search path
    and load the main ones now (a DLL that is already loaded is found by its name)."""
    os.environ["PATH"] = str(path) + os.pathsep + os.environ.get("PATH", "")
    if hasattr(os, "add_dll_directory"):
        _dll_handles.append(os.add_dll_directory(str(path)))
    import ctypes
    first = ("cublasLt64_12.dll", "cublas64_12.dll")
    for dll in [path / n for n in first] + sorted(p for p in path.glob("*.dll") if p.name not in first):
        try:
            ctypes.WinDLL(str(dll))             # full path: its neighbours are found as dependencies
        except OSError:
            pass                                # the warm-up on the card will tell


class _Redirect(importlib.abc.MetaPathFinder):
    """Import ``ctranslate2`` (and its submodules) from the AMD package instead of the bundled one."""

    def __init__(self, root: Path):
        self.root = str(root)

    def find_spec(self, name, path=None, target=None):
        if name == "ctranslate2":
            return importlib.machinery.PathFinder.find_spec(name, [self.root])
        if name.startswith("ctranslate2."):
            return importlib.machinery.PathFinder.find_spec(name, path)
        return None


def _use_ctranslate2_from(path: Path) -> None:
    sys.meta_path.insert(0, _Redirect(path))


def own_command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable]
    return [sys.executable, "-m", "bibleref.gui"]


def probe_in_subprocess(kind: str, timeout: float = 120.0) -> str | None:
    """Try the package in a separate process: a crash there does not hurt."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        code = subprocess.run(own_command() + [PROBE_ARG, kind], timeout=timeout, creationflags=flags,
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode
    except (OSError, subprocess.TimeoutExpired) as e:
        return "gpu_why_probe"
    return {0: None, 2: "gpu_not_found", 3: "gpu_why_load"}.get(code, "gpu_why_probe")


def probe_main(kind: str, report: str | None = None) -> int:
    """Runs in the test process: 0 = usable, 2 = no card, 3 = cannot load. ``report``: file for details
    (used by the build check, which has no graphics card)."""
    lines, code = [f"Paket: {kind}, installiert: {installed(kind)}"], 3
    try:
        if kind == "amd":
            _use_ctranslate2_from(folder(kind))
        elif kind == "nvidia":
            _load_nvidia(folder(kind))
        import ctranslate2
        lines.append(f"ctranslate2 {ctranslate2.__version__} aus {ctranslate2.__file__}")
        count = ctranslate2.get_cuda_device_count()
        lines.append(f"Grafikkarten: {count}")
        code = 0 if count > 0 else 2
    except BaseException as e:  # noqa: BLE001
        lines.append(f"Fehler: {type(e).__name__}: {e}")
    if report:
        Path(report).write_text("\n".join(lines) + f"\nErgebnis: {code}\n", encoding="utf-8")
    return code


def label(kind: str, device: str) -> str:
    """Short text for the status bar: what the speech recognition runs on."""
    if device != "cuda":
        return "cpu"
    return _active if _active != "cpu" else (kind if kind != "cpu" else "nvidia")
