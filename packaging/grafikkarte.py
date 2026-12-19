"""
Baut die Grafikkarten-Pakete für Windows (siehe src/bibleref/gpu.py). Läuft in der CI auf Windows,
nach dem Bauen des Programms, in derselben Python-Umgebung.

    python packaging/grafikkarte.py nvidia amd              bauen
    python packaging/grafikkarte.py nvidia amd --pruefen    mit dem gebauten Programm prüfen

Ergebnis: dist/pakete/Berea-<version>-grafikkarte-<art>-windows-x64.zip

NVIDIA: cuBLAS (CUDA 12) und die Teile von cuDNN 9 in genau der Version der cudnn64_9.dll,
        die CTranslate2 mitbringt (aus NVIDIAs pip-Paketen).
AMD:    CTranslate2 für ROCm (vom Release-Bereich von CTranslate2, gleiche Version wie eingebaut) und
        AMDs ROCm-Laufzeit (die Python-Räder von repo.radeon.com, die auch CTranslate2s CI nimmt),
        nur die DLLs, die CTranslate2 wirklich braucht.

Requirements: pip install pefile (for the AMD package)
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bibleref import __version__, gpu  # noqa: E402

DIST = ROOT / "dist"
OUT = DIST / "pakete"
WORK = ROOT / "build" / "grafikkarte"
LIMIT = 1_950_000_000          # GitHub: höchstens 2 GiB je Release-Datei
ROCM_FALLBACK = [
    "https://repo.radeon.com/rocm/windows/rocm-rel-7.2/rocm_sdk_core-7.2.0.dev0-py3-none-win_amd64.whl",
    "https://repo.radeon.com/rocm/windows/rocm-rel-7.2/rocm_sdk_libraries_custom-7.2.0.dev0-py3-none-win_amd64.whl",
]

LICENSE_NOTE = """Grafikkarten-Paket für Berea {version} ({kind})

Enthält Bibliotheken von {vendor}. Sie stehen unter deren eigenen Lizenzen (Ordner „lizenzen“)
und werden hier unverändert weitergegeben, damit Berea auf der Grafikkarte rechnen kann.

Graphics card package for Berea {version} ({kind}). Contains libraries by {vendor}, under their own
licenses (folder "lizenzen"), redistributed unchanged so that Berea can compute on the graphics card.
"""


def fetch(url: str, target: Path) -> Path:
    if not target.exists():
        print(f"lade {url}")
        tmp = target.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:  # noqa: S310
            shutil.copyfileobj(r, f, 1 << 20)
        tmp.rename(target)
    return target


def pip_download(spec: str, dest: Path) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "pip", "download", spec, "--no-deps", "--only-binary=:all:",
                    "--platform", "win_amd64", "-d", str(dest)], check=True)
    name = re.split(r"[=<>!~]", spec)[0].replace("-", "_")
    return max(dest.glob(f"{name}-*.whl"), key=lambda p: p.stat().st_mtime)


def ctranslate2_dir() -> Path:
    import ctranslate2
    return Path(ctranslate2.__file__).parent


def write_zip(stage: Path, kind: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / gpu.asset(kind)
    target.unlink(missing_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in sorted(stage.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(stage).as_posix())
    size = target.stat().st_size
    print(f"Paket: {target} ({size / 1e6:.0f} MB)")
    if size > LIMIT:
        raise SystemExit(f"{target.name} ist zu groß für GitHub ({size / 1e9:.2f} GB)")
    return target


def licenses_from(wheel: zipfile.ZipFile, stage: Path, prefix: str) -> None:
    for name in wheel.namelist():
        base = name.rsplit("/", 1)[-1]
        if ".dist-info/" in name and re.match(r"(LICEN[CS]E|COPYING|NOTICE)", base, re.I) or \
                re.search(r"/share/doc/.*(licen[cs]e|copying|notice)", name, re.I):
            target = stage / "lizenzen" / f"{prefix}-{base}"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(wheel.read(name))


# --------------------------------------------------------------------------- NVIDIA

def build_nvidia() -> Path:
    cudnn = gpu.file_version(ctranslate2_dir() / "cudnn64_9.dll")
    if not cudnn:
        raise SystemExit("cudnn64_9.dll von CTranslate2 nicht gefunden")
    print(f"cuDNN in CTranslate2: {cudnn}")
    dl = WORK / "nvidia-raeder"
    try:
        cudnn_wheel = pip_download(f"nvidia-cudnn-cu12=={cudnn}", dl)
    except subprocess.CalledProcessError:
        major_minor = ".".join(cudnn.split(".")[:2])
        cudnn_wheel = pip_download(f"nvidia-cudnn-cu12=={major_minor}.*", dl)
    cublas_wheel = pip_download("nvidia-cublas-cu12", dl)
    stage = WORK / "nvidia"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    for wheel, keep in ((cublas_wheel, {"cublas64_12.dll", "cublasLt64_12.dll"}), (cudnn_wheel, None)):
        with zipfile.ZipFile(wheel) as z:
            for name in z.namelist():
                base = name.rsplit("/", 1)[-1]
                if not base.lower().endswith(".dll") or "/bin/" not in name:
                    continue
                if base == "cudnn64_9.dll" or (keep is not None and base not in keep):
                    continue      # the cudnn64_9.dll of CTranslate2 is used; nvblas is not needed
                (stage / base).write_bytes(z.read(name))
            licenses_from(z, stage, wheel.name.split("-")[0])
    got = sorted(p.name for p in stage.glob("*.dll"))
    print("DLLs:", ", ".join(got))
    for needed in ("cublas64_12.dll", "cublasLt64_12.dll", "cudnn_cnn64_9.dll", "cudnn_ops64_9.dll"):
        if needed not in got:
            raise SystemExit(f"{needed} fehlt")
    have = gpu.file_version(stage / "cudnn_ops64_9.dll")
    print(f"cuDNN im Paket: {have}")
    (stage / gpu.MARKER).write_text(f"{gpu.expected('nvidia')}\ncudnn {have or cudnn}\n", encoding="utf-8")
    (stage / "LIESMICH.txt").write_text(LICENSE_NOTE.format(version=__version__, kind="NVIDIA",
                                                            vendor="NVIDIA (cuBLAS, cuDNN)"), encoding="utf-8")
    return write_zip(stage, "nvidia")


# --------------------------------------------------------------------------- AMD

def rocm_wheel_urls(tag: str) -> list[str]:
    """The ROCm runtime that CTranslate2's own CI tests its Windows ROCm wheels with."""
    try:
        url = f"https://raw.githubusercontent.com/OpenNMT/CTranslate2/{tag}/.github/workflows/ci.yml"
        text = urllib.request.urlopen(url, timeout=60).read().decode()  # noqa: S310
        found = re.findall(r"https://repo\.radeon\.com/rocm/windows/\S+?/(?:rocm_sdk_core|rocm_sdk_libraries_custom)"
                           r"-[^\s\\]+?win_amd64\.whl", text)
        core = [u for u in found if "rocm_sdk_core" in u]
        libs = [u for u in found if "rocm_sdk_libraries" in u]
        if core and libs:
            return [core[0], libs[0]]
    except Exception as e:  # noqa: BLE001
        print(f"CI-Datei von CTranslate2 nicht lesbar ({e}), nehme ROCm 7.2")
    return ROCM_FALLBACK


def pe_imports(path: Path) -> set[str]:
    import pefile
    pe = pefile.PE(str(path), fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                                           pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
    names = set()
    for attr in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
        for entry in getattr(pe, attr, []):
            names.add(entry.dll.decode(errors="replace").lower())
    pe.close()
    return names


def build_amd() -> Path:
    import ctranslate2
    version = ctranslate2.__version__
    tag = f"v{version}"
    py = f"cp{sys.version_info.major}{sys.version_info.minor}"
    WORK.mkdir(parents=True, exist_ok=True)
    bundle = fetch(f"https://github.com/OpenNMT/CTranslate2/releases/download/{tag}/rocm-python-wheels-Windows.zip",
                   WORK / f"rocm-ctranslate2-{version}.zip")
    stage = WORK / "amd"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    with zipfile.ZipFile(bundle) as outer:
        inner = [n for n in outer.namelist() if re.search(rf"ctranslate2-{re.escape(version)}-{py}-{py}-win_amd64\.whl$", n)]
        if not inner:
            raise SystemExit(f"kein ROCm-Rad für {py} in {bundle.name}: {outer.namelist()}")
        (WORK / "ct2-rocm.whl").write_bytes(outer.read(inner[0]))
    with zipfile.ZipFile(WORK / "ct2-rocm.whl") as z:
        for name in z.namelist():
            if name.startswith("ctranslate2/") and not name.endswith("/"):
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(name))
        licenses_from(z, stage, "ctranslate2")

    # AMD's runtime: all DLLs that CTranslate2 needs (followed through the import tables), plus the
    # kernel libraries of rocBLAS/hipBLASLt and what HIP loads at run time (comgr, hiprtc).
    available: dict[str, tuple[zipfile.ZipFile, str]] = {}
    wheels = []
    for url in rocm_wheel_urls(tag):
        wheel = zipfile.ZipFile(fetch(url, WORK / url.rsplit("/", 1)[-1]))
        wheels.append(wheel)
        for name in wheel.namelist():
            parts = name.split("/")
            if len(parts) == 3 and parts[0].startswith("_rocm_sdk") and parts[1] == "bin" and name.lower().endswith(".dll"):
                available[parts[2].lower()] = (wheel, name)
        licenses_from(wheel, stage, url.rsplit("/", 1)[-1].split("-")[0])
    todo = {d for d in pe_imports(stage / "ctranslate2" / "ctranslate2.dll") if d in available}
    todo |= {d for d in available if d.startswith(("amd_comgr", "hiprtc"))}
    taken: set[str] = set()
    while todo:
        dll = todo.pop()
        if dll in taken:
            continue
        taken.add(dll)
        wheel, name = available[dll]
        target = stage / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(wheel.read(name))
        todo |= {d for d in pe_imports(target) if d in available and d not in taken}
    for wheel in wheels:
        for name in wheel.namelist():
            parts = name.split("/")
            if len(parts) > 3 and parts[0].startswith("_rocm_sdk") and parts[1] == "bin" and \
                    parts[2] in ("rocblas", "hipblaslt") and not name.endswith("/"):
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(wheel.read(name))
    print("ROCm-DLLs:", ", ".join(sorted(taken)))
    for needed in ("amdhip64_7.dll", "hipblas.dll"):
        if needed not in taken:
            raise SystemExit(f"{needed} fehlt im AMD-Paket")
    (stage / gpu.MARKER).write_text(f"{gpu.expected('amd')}\nctranslate2 {version} rocm {py}\n", encoding="utf-8")
    (stage / "LIESMICH.txt").write_text(LICENSE_NOTE.format(version=__version__, kind="AMD",
                                                            vendor="AMD (ROCm) und OpenNMT (CTranslate2)"),
                                        encoding="utf-8")
    return write_zip(stage, "amd")


def check(kind: str) -> bool:
    """Test the package with the built program (no graphics card in the CI): it must load or say
    clearly that it cannot, and never crash. The AMD package must replace the bundled CTranslate2."""
    app = DIST / "stage" / "Berea"
    exe = app / "Berea.exe"
    target = app / "daten" / "grafikkarte" / kind
    shutil.rmtree(target, ignore_errors=True)
    with zipfile.ZipFile(OUT / gpu.asset(kind)) as z:
        z.extractall(target)
    report = DIST / f"grafikkarte-{kind}.txt"
    report.unlink(missing_ok=True)
    code = subprocess.run([str(exe), gpu.PROBE_ARG, kind, str(report)], timeout=300).returncode
    text = report.read_text(encoding="utf-8") if report.exists() else "(kein Bericht – abgestürzt?)"
    print(f"== {kind}: Code {code}\n{text}")
    ok = report.exists() and code in (0, 2, 3)
    if ok and kind == "amd" and "aus " in text:
        ok = "grafikkarte" in text.split("aus ", 1)[1].lower()
    if ok and kind == "nvidia":
        ok = "installiert: True" in text and code in (0, 2)
    return ok


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser()
    p.add_argument("arten", nargs="+", choices=["nvidia", "amd"])
    p.add_argument("--pruefen", action="store_true", help="nur prüfen (mit dem gebauten Programm)")
    a = p.parse_args()
    if sys.platform != "win32":
        print("Grafikkarten-Pakete werden nur unter Windows gebaut.")
        return 1
    if a.pruefen:
        bad = [k for k in a.arten if not check(k)]
        if bad:
            print("Prüfung FEHLGESCHLAGEN:", ", ".join(bad))
        return 1 if bad else 0
    for kind in a.arten:
        {"nvidia": build_nvidia, "amd": build_amd}[kind]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
