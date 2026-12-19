"""Graphics card packages: choice, download, switching on (without a real graphics card)."""

import io
import sys
import zipfile

import pytest

from bibleref import __version__, config, gpu


@pytest.fixture
def portable(tmp_path):
    """A portable folder: packages go to tmp/daten/grafikkarte."""
    (tmp_path / "portable.txt").write_text("x")
    return tmp_path


@pytest.fixture(autouse=True)
def fresh_state(monkeypatch):
    monkeypatch.setattr(gpu, "_active", "cpu")
    finders = list(sys.meta_path)
    yield
    sys.meta_path[:] = finders


def package(kind, marker=None, files=None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(gpu.MARKER, (marker or gpu.expected(kind)) + "\n")
        for name, text in (files or {}).items():
            z.writestr(name, text)
    return buf.getvalue()


class Response(io.BytesIO):
    def __init__(self, data):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data))}


FAKE_CT2 = {"ctranslate2/__init__.py": "__version__ = '9.9-amd'\ndef get_cuda_device_count():\n    return 1\n",
            "ctranslate2/models.py": "WHO = 'amd'\n"}


def test_choice_settings_installer_default(tmp_path):
    s = config.Settings()
    assert gpu.chosen(s, tmp_path) == "cpu"
    (tmp_path / gpu.CHOICE_FILE).write_text("NVIDIA\n")
    assert gpu.chosen(s, tmp_path) == "nvidia"                 # installer's choice
    s.gpu = "cpu"
    assert gpu.chosen(s, tmp_path) == "cpu"                    # the operator's choice wins
    (tmp_path / gpu.CHOICE_FILE).write_text("intel")
    assert gpu.chosen(config.Settings(), tmp_path) == "cpu"


def test_asset_names_match_release():
    assert gpu.asset("nvidia") == f"Berea-{__version__}-grafikkarte-nvidia-windows-x64.zip"
    assert gpu.url("amd").endswith(f"/releases/download/v{__version__}/{gpu.asset('amd')}")


def test_download_unpacks_and_marks(portable):
    seen = []
    target = gpu.download("nvidia", progress=lambda d, t: seen.append((d, t)), base=portable,
                          opener=lambda u: Response(package("nvidia", files={"cublas64_12.dll": "x"})))
    assert target == portable / "daten" / "grafikkarte" / "nvidia"
    assert (target / "cublas64_12.dll").exists() and gpu.installed("nvidia", portable)
    assert seen and seen[-1][0] == seen[-1][1]
    assert not list(target.parent.glob("*.part")) and not (target.parent / "nvidia.neu").exists()


def test_download_wrong_package_is_rejected(portable):
    with pytest.raises(ValueError):
        gpu.download("amd", base=portable, opener=lambda u: Response(package("amd", marker="amd 0.0.1")))
    assert not gpu.installed("amd", portable) and not (portable / "daten" / "grafikkarte" / "amd").exists()


def test_download_can_be_cancelled(portable):
    with pytest.raises(gpu.Cancelled):
        gpu.download("nvidia", progress=lambda d, t: False, base=portable,
                     opener=lambda u: Response(package("nvidia")))
    assert not gpu.installed("nvidia", portable)


def test_amd_package_of_other_version_is_not_installed(portable):
    folder = gpu.folder("amd", portable)
    folder.mkdir(parents=True)
    (folder / gpu.MARKER).write_text("amd 0.0.1\n")
    assert not gpu.installed("amd", portable)


def test_nvidia_cudnn_must_match(portable, monkeypatch):
    folder = gpu.folder("nvidia", portable)
    folder.mkdir(parents=True)
    (folder / gpu.MARKER).write_text(f"{gpu.expected('nvidia')}\ncudnn 9.10.2.21\n")
    monkeypatch.setattr(gpu, "bundled_cudnn_version", lambda: "9.10.2.21")
    assert gpu.installed("nvidia", portable)
    monkeypatch.setattr(gpu, "bundled_cudnn_version", lambda: "9.11.0.1")
    assert not gpu.installed("nvidia", portable)
    monkeypatch.setattr(gpu, "bundled_cudnn_version", lambda: None)   # unknown: accept
    assert gpu.installed("nvidia", portable)


def test_activate_reasons(portable, monkeypatch):
    assert gpu.activate("cpu", portable) is None
    monkeypatch.setattr(gpu, "supported", lambda: False)
    assert gpu.activate("nvidia", portable) == "gpu_why_windows"
    monkeypatch.setattr(gpu, "supported", lambda: True)
    assert gpu.activate("nvidia", portable) == "gpu_why_missing"


def install_fake_amd(portable):
    with zipfile.ZipFile(io.BytesIO(package("amd", files=FAKE_CT2))) as z:
        z.extractall(gpu.folder("amd", portable))


def without_ctranslate2(monkeypatch):
    for name in [n for n in sys.modules if n == "ctranslate2" or n.startswith("ctranslate2.")]:
        monkeypatch.delitem(sys.modules, name)


def test_amd_replaces_ctranslate2(portable, monkeypatch):
    install_fake_amd(portable)
    monkeypatch.setattr(gpu, "supported", lambda: True)
    without_ctranslate2(monkeypatch)
    asked = []
    assert gpu.activate("amd", portable, probe=lambda k: asked.append(k)) is None
    assert asked == ["amd"] and gpu.active() == "amd"
    import ctranslate2
    import ctranslate2.models
    assert ctranslate2.__version__ == "9.9-amd" and ctranslate2.models.WHO == "amd"
    assert str(gpu.folder("amd", portable)) in ctranslate2.__file__
    without_ctranslate2(monkeypatch)


def test_amd_not_switched_on_when_probe_fails(portable, monkeypatch):
    install_fake_amd(portable)
    monkeypatch.setattr(gpu, "supported", lambda: True)
    without_ctranslate2(monkeypatch)
    finders = len(sys.meta_path)
    assert gpu.activate("amd", portable, probe=lambda k: "gpu_why_load") == "gpu_why_load"
    assert gpu.active() == "cpu" and len(sys.meta_path) == finders


def test_amd_needs_restart_once_ctranslate2_is_loaded(portable, monkeypatch):
    install_fake_amd(portable)
    monkeypatch.setattr(gpu, "supported", lambda: True)
    monkeypatch.setitem(sys.modules, "ctranslate2", object())
    assert gpu.activate("amd", portable, probe=lambda k: None) == "gpu_why_restart"


def test_probe_reports_which_ctranslate2(portable, monkeypatch, tmp_path):
    install_fake_amd(portable)
    monkeypatch.setattr(config, "program_dir", lambda: portable)
    without_ctranslate2(monkeypatch)
    report = tmp_path / "bericht.txt"
    assert gpu.probe_main("amd", str(report)) == 0
    text = report.read_text(encoding="utf-8")
    assert "9.9-amd" in text and "grafikkarte" in text and "Ergebnis: 0" in text
    without_ctranslate2(monkeypatch)


def test_probe_command_exit_codes(monkeypatch):
    class Done:
        def __init__(self, code):
            self.returncode = code
    for code, reason in ((0, None), (2, "gpu_not_found"), (3, "gpu_why_load"), (-11, "gpu_why_probe")):
        monkeypatch.setattr(gpu.subprocess, "run", lambda *a, c=code, **k: Done(c))
        assert gpu.probe_in_subprocess("amd") == reason


def test_label(monkeypatch):
    assert gpu.label("nvidia", "cpu") == "cpu"
    assert gpu.label("cpu", "cuda") == "nvidia"          # CUDA installed on the PC itself
    monkeypatch.setattr(gpu, "_active", "amd")
    assert gpu.label("amd", "cuda") == "amd"
