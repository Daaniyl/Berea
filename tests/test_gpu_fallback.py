"""NVIDIA card without CUDA libraries: Berea must compute on the processor instead of failing."""

import sys
import types

import numpy as np

from bibleref import speech
from bibleref.speech import Utterance, WhisperTranscriber


class Seg:
    text, no_speech_prob, avg_logprob = " Johannes drei sechzehn", 0.0, -0.1


def fake_whisper(monkeypatch, cuda_fails_at):
    loaded = []

    class Model:
        def __init__(self, name, device, **kw):
            self.device, self.calls = device, 0
            loaded.append(device)

        def transcribe(self, audio, **kw):
            self.calls += 1
            if self.device == "cuda" and self.calls >= cuda_fails_at:
                def boom():
                    raise RuntimeError("Library cublas64_12.dll is not found or cannot be loaded")
                    yield
                return boom(), None
            return iter([Seg()]), None

    monkeypatch.setitem(sys.modules, "faster_whisper", types.SimpleNamespace(WhisperModel=Model))
    monkeypatch.setattr(speech, "_cuda_devices", lambda: 1)
    return loaded


def utt():
    return Utterance(np.zeros(16000, dtype=np.float32), 0.0, 1.0)


def test_missing_cuda_dll_falls_back_at_start(monkeypatch):
    loaded = fake_whisper(monkeypatch, cuda_fails_at=1)          # the test run already fails
    t = WhisperTranscriber("small")
    assert t.device == "cpu" and loaded == ["cuda", "cpu"] and "cublas" in t.gpu_error
    assert t.transcribe(utt()).text == "Johannes drei sechzehn"


def test_cuda_failing_later_falls_back(monkeypatch):
    loaded = fake_whisper(monkeypatch, cuda_fails_at=2)          # test run works, first sentence fails
    t = WhisperTranscriber("small")
    assert t.device == "cuda"
    assert t.transcribe(utt()).text == "Johannes drei sechzehn"  # same sentence, recomputed on the CPU
    assert t.device == "cpu" and loaded == ["cuda", "cpu"]


def test_no_nvidia_card(monkeypatch):
    loaded = fake_whisper(monkeypatch, cuda_fails_at=1)
    monkeypatch.setattr(speech, "_cuda_devices", lambda: 0)
    t = WhisperTranscriber("small")
    assert t.device == "cpu" and loaded == ["cpu"] and t.gpu_error is None


def test_card_without_half_precision_tries_next(monkeypatch):
    tried = []

    class Model:
        def __init__(self, name, device, compute_type, **kw):
            tried.append((device, compute_type))
            if device == "cuda" and compute_type == "float16":
                raise ValueError("Requested float16 compute type, but the target device does not support it")
            self.device = device

        def transcribe(self, audio, **kw):
            return iter([Seg()]), None

    monkeypatch.setitem(sys.modules, "faster_whisper", types.SimpleNamespace(WhisperModel=Model))
    monkeypatch.setattr(speech, "_cuda_devices", lambda: 1)
    t = WhisperTranscriber("small")
    assert t.device == "cuda" and tried == [("cuda", "float16"), ("cuda", "int8_float32")]


def test_processor_choice_never_touches_the_card(monkeypatch):
    loaded = fake_whisper(monkeypatch, cuda_fails_at=99)
    t = WhisperTranscriber("small", device="cpu")
    assert t.device == "cpu" and loaded == ["cpu"]
