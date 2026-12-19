"""
Speech: cut the live audio into utterances (voice activity detection) and transcribe them with Whisper.

``Segmenter`` gets 16 kHz audio block by block and returns finished utterances: a pause of
``silence_seconds`` ends one; very long speech is cut at the longest pause after ``max_seconds``.
Two VADs: Silero (bundled with faster-whisper, good with music/noise) and a simple energy VAD
(no extra dependencies, used as fallback and in tests).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Callable

import numpy as np

from .audio import TARGET_RATE

log = logging.getLogger(__name__)

SpeechRegions = list[tuple[int, int]]           # (start_sample, end_sample)
Vad = Callable[[np.ndarray], SpeechRegions]


# --------------------------------------------------------------------------- VAD

def energy_vad(audio: np.ndarray, rate: int = TARGET_RATE, frame_ms: int = 30, margin_db: float = 12.0,
               min_speech_ms: int = 150, min_db: float = -50.0, max_db: float = -35.0) -> SpeechRegions:
    """Speech = frames clearly louder than the noise floor (10th percentile).

    The threshold stays between ``min_db`` and ``max_db``: if the buffer holds only speech, its
    10th percentile is speech too, and properly set speech is louder than -35 dBFS anyway."""
    frame = int(rate * frame_ms / 1000)
    n = len(audio) // frame
    if n == 0:
        return []
    frames = audio[: n * frame].reshape(n, frame).astype(np.float64)
    db = 10 * np.log10(np.mean(frames ** 2, axis=1) + 1e-12)
    floor = np.percentile(db, 10)
    active = db > min(max(floor + margin_db, min_db), max_db)
    regions, start = [], None
    for i, a in enumerate(np.append(active, False)):
        if a and start is None:
            start = i
        elif not a and start is not None:
            if (i - start) * frame_ms >= min_speech_ms:
                regions.append((start * frame, i * frame))
            start = None
    # merge gaps shorter than 200 ms
    merged: SpeechRegions = []
    for s, e in regions:
        if merged and s - merged[-1][1] < rate * 0.2:
            merged[-1] = (merged[-1][0], e)
        else:
            merged.append((s, e))
    return merged


def silero_vad(threshold: float = 0.5) -> Vad:
    """Silero VAD shipped with faster-whisper (ONNX, runs on CPU in a few milliseconds)."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    options = VadOptions(threshold=threshold, min_silence_duration_ms=300, speech_pad_ms=100)

    def vad(audio: np.ndarray) -> SpeechRegions:
        return [(t["start"], t["end"]) for t in get_speech_timestamps(audio, options)]

    return vad


def best_vad() -> tuple[Vad, str]:
    try:
        return silero_vad(), "silero"
    except Exception:  # noqa: BLE001 – faster-whisper/onnxruntime missing
        return energy_vad, "energie"


# --------------------------------------------------------------------------- segmenter

@dataclass
class Utterance:
    audio: np.ndarray
    start: float        # seconds since the stream started
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


class Segmenter:
    def __init__(self, vad: Vad = energy_vad, rate: int = TARGET_RATE, silence_seconds: float = 0.7,
                 max_seconds: float = 12.0, min_seconds: float = 0.4, check_every: float = 0.5,
                 pad_seconds: float = 0.2, soft_seconds: float = 5.0, short_silence_seconds: float = 0.3):
        """Cut after a pause of ``silence_seconds``. Once an utterance is longer than ``soft_seconds``,
        a short sentence pause (``short_silence_seconds``) is enough – this keeps the delay low when
        the preacher hardly pauses. Hard limit ``max_seconds``."""
        self.vad, self.rate = vad, rate
        self.silence = int(silence_seconds * rate)
        self.max = int(max_seconds * rate)
        self.min = int(min_seconds * rate)
        self.every = int(check_every * rate)
        self.pad = int(pad_seconds * rate)
        self.soft = int(soft_seconds * rate)
        self.short_silence = int(short_silence_seconds * rate)
        self._buf = np.zeros(0, dtype=np.float32)
        self._offset = 0          # stream position (samples) of _buf[0]
        self._since_check = 0

    def feed(self, block: np.ndarray) -> list[Utterance]:
        self._buf = np.concatenate([self._buf, block.astype(np.float32, copy=False)])
        self._since_check += len(block)
        if self._since_check < self.every:
            return []
        self._since_check = 0
        return self._check(final=False)

    def flush(self) -> list[Utterance]:
        """End of stream: return what is left."""
        return self._check(final=True)

    def _emit(self, start: int, end: int) -> Utterance | None:
        s, e = max(0, start - self.pad), min(len(self._buf), end + self.pad)
        if e - s < self.min:
            return None
        return Utterance(self._buf[s:e].copy(), (self._offset + s) / self.rate, (self._offset + e) / self.rate)

    def _drop(self, upto: int) -> None:
        upto = max(0, min(upto, len(self._buf)))
        self._buf = self._buf[upto:]
        self._offset += upto

    def _check(self, final: bool) -> list[Utterance]:
        out: list[Utterance] = []
        while True:
            regions = self.vad(self._buf) if len(self._buf) else []
            if not regions:
                if final:
                    self._drop(len(self._buf))
                else:
                    self._drop(len(self._buf) - self.pad)   # keep a little pre-roll
                return out
            first, last_end = regions[0][0], regions[-1][1]
            trailing_silence = len(self._buf) - last_end
            long_enough = last_end - first >= self.soft
            if final or trailing_silence >= self.silence or (long_enough and trailing_silence >= self.short_silence):
                u = self._emit(first, last_end)
                if u:
                    out.append(u)
                self._drop(last_end)
                if final:
                    self._drop(len(self._buf))
                return out
            if long_enough and len(regions) >= 2:
                # a sentence pause inside the speech: cut at the last one
                cut = regions[-2][1]
                gap_end = regions[-1][0]
                if gap_end - cut >= self.short_silence and cut - first >= self.soft // 2:
                    u = self._emit(first, cut)
                    if u:
                        out.append(u)
                    self._drop(cut)
                    continue
            if last_end - first >= self.max:
                # too long without a real pause: cut at the longest gap in the second half, else hard cut
                cut = None
                gaps = [(regions[i + 1][0] - regions[i][1], regions[i][1]) for i in range(len(regions) - 1)
                        if regions[i][1] - first >= self.max // 2]
                if gaps:
                    cut = max(gaps)[1]
                if cut is None:
                    cut = first + self.max
                u = self._emit(first, cut)
                if u:
                    out.append(u)
                self._drop(cut)
                continue
            return out


# --------------------------------------------------------------------------- Whisper

# Phrases Whisper invents on silence, music or noise (it learned them from subtitle files).
HALLUCINATIONS = [
    r"untertitel (im auftrag|der amara|von|des)", r"amara\.org", r"vielen dank fürs zuschauen",
    r"danke fürs zuschauen", r"bis zum nächsten mal", r"abonniert", r"copyright", r"swr \d+",
    r"^\W*(musik|applaus|lachen|stille)\W*$", r"^\W*\.\.\.\W*$", r"thank you for watching",
]
_HALLU = re.compile("|".join(HALLUCINATIONS), re.IGNORECASE)

PROMPT_DE = ("Predigt im Gottesdienst. Wir lesen Johannes 3, Vers 16. Römer 8, Verse 28 bis 30. "
             "Erster Korintherbrief, Kapitel 13. Psalm 23. Philipper, Kolosser, Hebräer, Offenbarung.")


# On the graphics card: half precision is fastest; older cards (GTX 10xx) and some AMD cards lack it.
GPU_COMPUTE_TYPES = ("float16", "int8_float32", "float32")


@dataclass
class Transcript:
    text: str
    start: float
    end: float
    seconds: float       # computing time


class WhisperTranscriber:
    """faster-whisper. ``device="auto"`` uses the graphics card only if it really works: without the
    graphics card package (see gpu.py) the model would load but fail at the first sentence
    ("cublas64_12.dll not found"). A short test run decides; on any error Berea computes on the processor."""

    def __init__(self, model: str = "large-v3-turbo", language: str = "de", device: str = "auto",
                 compute_type: str = "int8", threads: int = 0, model_dir: str | None = None,
                 prompt: str | None = PROMPT_DE, beam_size: int = 5):
        self.language, self.prompt, self.beam_size = language, prompt, beam_size
        self._args = dict(model=model, compute_type=compute_type, threads=threads, model_dir=model_dir)
        self.device = "cpu"
        self.gpu_error: str | None = None          # why the graphics card is not used (for the log)
        if device in ("auto", "cuda") and _cuda_devices() > 0:
            for compute in GPU_COMPUTE_TYPES:
                try:
                    self.model = self._load("cuda", compute)
                    self._warm_up()
                    self.device = "cuda"
                    break
                except ValueError as e:     # this card cannot compute in that precision: try the next one
                    self.gpu_error = f"{type(e).__name__}: {e}"
                except Exception as e:  # noqa: BLE001 – missing CUDA DLLs, driver too old, out of memory …
                    self.gpu_error = f"{type(e).__name__}: {e}"
                    break
            if self.device != "cuda":
                log.warning("Grafikkarte nicht nutzbar, rechne auf dem Prozessor: %s", self.gpu_error)
        if self.device == "cpu":
            self.model = self._load("cpu")
        self._previous = ""

    def _load(self, device: str, compute_type: str | None = None):
        from faster_whisper import WhisperModel
        a = self._args
        return WhisperModel(a["model"], device=device, compute_type=compute_type or a["compute_type"],
                            cpu_threads=a["threads"], download_root=a["model_dir"])

    def _warm_up(self) -> None:
        import numpy as np
        segments, _ = self.model.transcribe(np.zeros(16000, dtype=np.float32), language=self.language,
                                            beam_size=1, without_timestamps=True)
        list(segments)                              # the work (and a CUDA error) happens here

    def _fall_back_to_cpu(self, error: Exception) -> None:
        self.gpu_error = f"{type(error).__name__}: {error}"
        log.warning("Grafikkarte fiel aus, rechne ab jetzt auf dem Prozessor: %s", self.gpu_error)
        self.model, self.device = self._load("cpu"), "cpu"

    def transcribe(self, u: Utterance) -> Transcript:
        import time

        t0 = time.monotonic()
        # The end of the previous sentence helps Whisper continue consistently (names, spelling).
        prompt = " ".join(x for x in (self.prompt, self._previous[-200:]) if x) or None
        try:
            segments = self._segments(u.audio, prompt)
        except Exception as e:  # noqa: BLE001
            if self.device != "cuda":
                raise
            self._fall_back_to_cpu(e)
            segments = self._segments(u.audio, prompt)
        parts = []
        for s in segments:
            if s.no_speech_prob > 0.6 and s.avg_logprob < -1.0:
                continue
            if _HALLU.search(s.text):
                continue
            parts.append(s.text.strip())
        text = " ".join(p for p in parts if p)
        if text:
            self._previous = text
        return Transcript(text, u.start, u.end, time.monotonic() - t0)

    def _segments(self, audio, prompt):
        segments, _info = self.model.transcribe(
            audio, language=self.language, beam_size=self.beam_size, vad_filter=False,
            initial_prompt=prompt, condition_on_previous_text=False, without_timestamps=True)
        return list(segments)                       # compute now, so errors are caught here


def _cuda_devices() -> int:
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count()
    except Exception:  # noqa: BLE001
        return 0
