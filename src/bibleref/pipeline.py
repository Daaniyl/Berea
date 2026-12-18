"""
Live pipeline: audio source → 16 kHz → utterances → Whisper → reference detector.

Two threads: one reads audio (must never block, or the sound card overflows), one transcribes.
The caller gets everything through callbacks – these run in the pipeline's threads, so a GUI must
hand them over to its own thread (e.g. Qt signals).
"""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Protocol

import numpy as np

from .audio import Level, Resampler, measure
from .detector import Detection, Detector
from .speech import Segmenter, Transcript, Utterance


class Source(Protocol):
    rate: int

    def read(self) -> np.ndarray | None: ...

    def close(self) -> None: ...


class Transcriber(Protocol):
    def transcribe(self, u: Utterance) -> Transcript: ...


@dataclass
class Callbacks:
    level: Callable[[Level], None] = lambda lvl: None
    transcript: Callable[[Transcript], None] = lambda t: None
    detection: Callable[[Detection], None] = lambda d: None
    warning: Callable[[str], None] = lambda msg: None
    finished: Callable[[], None] = lambda: None


@dataclass
class Stats:
    utterances: int = 0
    audio_seconds: float = 0.0
    compute_seconds: float = 0.0
    max_delay: float = 0.0          # end of speech → text available
    delays: list[float] = field(default_factory=list)

    @property
    def realtime_factor(self) -> float:
        return self.compute_seconds / self.audio_seconds if self.audio_seconds else 0.0


class Pipeline:
    def __init__(self, source: Source, transcriber: Transcriber, segmenter: Segmenter | None = None,
                 detector: Detector | None = None, callbacks: Callbacks | None = None, max_backlog: int = 3):
        self.source = source
        self.transcriber = transcriber
        self.segmenter = segmenter or Segmenter()
        self.detector = detector or Detector()
        self.cb = callbacks or Callbacks()
        self.max_backlog = max_backlog
        self.stats = Stats()
        self._q: queue.Queue[Utterance | None] = queue.Queue()
        self._stop = threading.Event()
        self._t0 = 0.0
        self._threads: list[threading.Thread] = []

    # ------------------------------------------------------------------ control

    def start(self) -> None:
        self._t0 = time.monotonic()
        self._threads = [threading.Thread(target=self._read_loop, name="audio", daemon=True),
                         threading.Thread(target=self._work_loop, name="whisper", daemon=True)]
        for t in self._threads:
            t.start()

    def stop(self) -> None:
        self._stop.set()
        try:
            self.source.close()
        except Exception:  # noqa: BLE001
            pass

    def join(self, timeout: float | None = None) -> None:
        for t in self._threads:
            t.join(timeout)

    def run(self) -> Stats:
        """Start and wait until the source ends (file) or ``stop()`` is called."""
        self.start()
        try:
            while any(t.is_alive() for t in self._threads):
                self.join(0.2)
        except KeyboardInterrupt:
            self.stop()
            self.join(30)
        return self.stats

    # ------------------------------------------------------------------ threads

    def _read_loop(self) -> None:
        resampler = Resampler(self.source.rate)
        last_level = 0.0
        try:
            while not self._stop.is_set():
                block = self.source.read()
                if block is None:
                    break
                mono = resampler.process(block)
                now = time.monotonic()
                if now - last_level >= 0.1:
                    self.cb.level(measure(block))
                    last_level = now
                for u in self.segmenter.feed(mono):
                    self._put(u)
            for u in self.segmenter.flush():
                self._put(u)
        except Exception as e:  # noqa: BLE001
            self.cb.warning(f"Audiofehler: {e}")
        finally:
            self._q.put(None)

    def _put(self, u: Utterance) -> None:
        if self._q.qsize() >= self.max_backlog:
            self.cb.warning("Die Spracherkennung kommt nicht hinterher – kleineres Modell wählen "
                            "oder andere Programme schließen.")
        self._q.put(u)

    def _work_loop(self) -> None:
        try:
            while True:
                u = self._q.get()
                if u is None:
                    break
                tr = self.transcriber.transcribe(u)
                self.stats.utterances += 1
                self.stats.audio_seconds += u.duration
                self.stats.compute_seconds += tr.seconds
                delay = (time.monotonic() - self._t0) - u.end
                self.stats.delays.append(delay)
                self.stats.max_delay = max(self.stats.max_delay, delay)
                if not tr.text:
                    continue
                self.cb.transcript(tr)
                for d in self.detector.feed(tr.text, tr.start):
                    self.cb.detection(d)
        except Exception as e:  # noqa: BLE001
            self.cb.warning(f"Fehler in der Spracherkennung: {e}")
        finally:
            self.cb.finished()
