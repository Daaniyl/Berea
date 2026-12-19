"""
The bridge between the worker threads (audio, Whisper, OpenLP) and the Qt interface.

Every callback from a worker thread is turned into a Qt signal; Qt delivers it in the
interface thread. Factories can be replaced for tests (fake audio, fake transcriber).
"""

from __future__ import annotations

import itertools
import threading
import time
from typing import Callable

from PySide6.QtCore import QObject, Signal

from .. import gpu
from ..config import Settings, model_dir
from ..detector import Detection, Detector
from ..openlp import LOST_PREFIX, BibleSetup, OpenLPClient, OpenLPError, calibrate
from ..presenter import DISMISSED, LIVE, SHOWN, Presenter, PresenterCallbacks, Suggestion
from .texts import tr

MODEL_SIZES = {"large-v3-turbo": "1,6 GB", "medium": "1,5 GB", "small": "0,5 GB", "base": "150 MB"}
DETECTED = "erkannt"   # status of a suggestion when OpenLP is not connected
RETRY_SECONDS = 10.0   # while listening without OpenLP: try to connect this often


def default_source(settings: Settings, file: str | None):
    from ..audio import DeviceSource, FileSource, list_input_devices

    if file:
        return FileSource(file, realtime=True)
    device = settings.device
    if device is not None and settings.device_name:
        # Device numbers change when USB devices come and go – find it again by name.
        devices = list_input_devices()
        same = [d for d in devices if d.index == device and d.name == settings.device_name]
        if not same:
            by_name = [d for d in devices if d.name == settings.device_name]
            device = by_name[0].index if by_name else None
    return DeviceSource(device, settings.channel)


def default_transcriber(settings: Settings):
    from ..speech import PROMPT_DE, WhisperTranscriber

    md = model_dir()
    device = "cpu" if gpu.chosen(settings) == "cpu" else "auto"
    return WhisperTranscriber(settings.model, settings.language, device=device, threads=settings.threads,
                              model_dir=str(md) if md else None,
                              prompt=PROMPT_DE if settings.language == "de" else None)


def default_client(settings: Settings) -> OpenLPClient:
    return OpenLPClient(settings.openlp_host, settings.openlp_port, settings.openlp_user,
                        settings.openlp_password, timeout=3.0)


class Engine(QObject):
    level = Signal(object)            # audio.Level
    transcript = Signal(object)       # speech.Transcript
    suggestion = Signal(object)       # presenter.Suggestion (new or changed)
    warning = Signal(str)
    status = Signal(str)
    openlp_state = Signal(bool, str)  # connected?, text
    running_changed = Signal(bool)
    error = Signal(str)               # could not start – show a dialog
    delay = Signal(float)
    device = Signal(str, str)         # what the speech recognition runs on (gpu.label), why not on the card

    def __init__(self, source_factory: Callable = default_source,
                 transcriber_factory: Callable = default_transcriber,
                 client_factory: Callable = default_client, vad=None, parent=None):
        super().__init__(parent)
        self.vad = vad                     # None = best available (Silero, else energy)
        self.source_factory = source_factory
        self.transcriber_factory = transcriber_factory
        self.client_factory = client_factory
        self.settings = Settings()
        self.presenter: Presenter | None = None
        self.setup: BibleSetup | None = None
        self.pipeline = None
        self.running = False
        self._transcriber = None
        self._transcriber_key = None
        self._ids = itertools.count(1)       # one numbering for all suggestions, with or without OpenLP
        self._local: dict[int, Suggestion] = {}
        self._seen: dict[int, Suggestion] = {}    # every suggestion of every OpenLP connection
        self._paused = False
        self._starter: threading.Thread | None = None
        self._closed = False                 # after shutdown(): worker threads must not touch Qt any more
        self.retry_seconds = RETRY_SECONDS
        self._connect_lock = threading.Lock()
        self._offline_warned = False         # "OpenLP not reachable" is said once, not every retry
        self._watch: threading.Thread | None = None

    # ------------------------------------------------------------------ control (GUI thread)

    def start(self, settings: Settings, file: str | None = None) -> None:
        if self.running or (self._starter and self._starter.is_alive()):
            return                       # still running, or a cancelled start is still loading the model
        self.settings = settings
        self.running = True
        self._offline_warned = False
        self.running_changed.emit(True)
        self._starter = threading.Thread(target=self._startup, args=(file,), name="start", daemon=True)
        self._starter.start()
        if not (self._watch and self._watch.is_alive()):
            self._watch = threading.Thread(target=self._keep_connected, name="openlp-watch", daemon=True)
            self._watch.start()

    def stop(self) -> None:
        if self.pipeline:
            self.pipeline.stop()
        elif self.running:          # still starting up: _startup checks self.running
            self.running = False
            self.running_changed.emit(False)

    def shutdown(self, timeout: float = 5.0) -> None:
        self.stop()
        pipe = self.pipeline
        if pipe:
            pipe.join(timeout)
        if self.presenter:
            self.presenter.stop()
        self._closed = True

    def _safe(self, signal):
        """Emit from a worker thread only while the engine is alive (avoids crashes at exit)."""
        def emit(*args):
            if not self._closed:
                signal.emit(*args)
        return emit

    def reconnect(self) -> None:
        self._offline_warned = False         # the operator asked: report the result again
        threading.Thread(target=self._connect, name="openlp-connect", daemon=True).start()

    def apply_settings(self, settings: Settings) -> None:
        """Mode, threshold etc. take effect at once; audio/model/OpenLP at the next start."""
        self.settings = settings
        p = self.presenter
        if p:
            p.mode = settings.mode
            p.threshold, p.lock_seconds = settings.threshold, settings.lock_seconds
            p.protect_other_items = settings.protect_other_items

    def set_mode(self, mode: str) -> None:
        self.settings.mode = mode
        if self.presenter:
            self.presenter.mode = mode

    def set_paused(self, paused: bool) -> None:
        self._paused = paused
        if self.presenter:
            self.presenter.auto_paused = paused

    def show(self, suggestion_id: int) -> None:
        p = self.presenter
        if not p:
            return
        known = self._local.get(suggestion_id) or self._seen.get(suggestion_id)
        if p.get(suggestion_id) is None and known is not None:
            # Found while OpenLP was off (or before it was restarted): check it in the bible, then show it.
            self._local.pop(suggestion_id, None)
            p.adopt(known.detection, suggestion_id, show=True)
        else:
            p.show(suggestion_id)

    def show_latest(self) -> None:
        if self.presenter:
            self.presenter.show_latest()

    def dismiss(self, suggestion_id: int) -> None:
        if self.presenter and self.presenter.get(suggestion_id):
            self.presenter.dismiss(suggestion_id)
        elif suggestion_id in self._local:
            sug = self._local[suggestion_id]
            sug.status = DISMISSED
            self.suggestion.emit(sug)

    def add(self, suggestion_id: int) -> None:
        if self.presenter:
            self.presenter.add(suggestion_id)

    # ------------------------------------------------------------------ worker side

    def _connect(self, only_if_missing: bool = False) -> bool:
        with self._connect_lock:          # watchdog and "reconnect" button must not race
            if only_if_missing and self.presenter is not None:
                return True
            return self._connect_locked()

    def _connect_locked(self) -> bool:
        s = self.settings
        if not self._offline_warned:
            self._safe(self.status)(tr("st_connecting"))
        old = self.presenter
        try:
            client = self.client_factory(s)
            client.connect()
            if s.online_bible:
                from ..online import online_setup
                setup = online_setup(client.bibles()[1], s.online_names)
            else:
                setup = calibrate(client)
        except OpenLPError as e:
            if old and str(e).startswith(LOST_PREFIX):   # OpenLP is gone: carry on without it
                self.presenter = None
                old.stop()
            self._safe(self.openlp_state)(False, str(e))
            if not self._offline_warned:
                self._offline_warned = True
                self._safe(self.warning)(f"{tr('st_openlp_failed')} {e}")
            return False
        presenter = Presenter(client, setup, s.mode,
                              PresenterCallbacks(self._on_suggestion, self._presenter_warning),
                              threshold=s.threshold, lock_seconds=s.lock_seconds,
                              protect_other_items=s.protect_other_items, ids=self._ids)
        presenter.auto_paused = self._paused
        presenter.start()
        self.setup, self.presenter = setup, presenter
        if old:
            for d in old.stop():          # detections that arrived during the reconnect
                presenter.submit(d)
        if self._offline_warned:
            self._safe(self.warning)(tr("st_openlp_back"))
        self._offline_warned = False
        text = tr("st_openlp_online", bible=setup.bible) if setup.online else \
            tr("st_openlp_ok", bible=setup.bible, books=len(setup.names))
        self._safe(self.openlp_state)(True, text)
        return True

    def _on_suggestion(self, sug: Suggestion) -> None:
        self._seen[sug.id] = sug
        if sug.status == LIVE:          # only one is on screen, also across reconnects
            for other in list(self._seen.values()):
                if other is not sug and other.status == LIVE:
                    other.status = SHOWN
                    self._safe(self.suggestion)(other)
        self._safe(self.suggestion)(sug)

    def _presenter_warning(self, msg: str) -> None:
        """OpenLP was closed during the service: carry on without it and reconnect later."""
        if msg.startswith(LOST_PREFIX):
            if self._offline_warned:
                return
            self._offline_warned = True
            p, self.presenter = self.presenter, None
            if p:
                threading.Thread(target=p.stop, name="openlp-stop", daemon=True).start()
            self._safe(self.openlp_state)(False, msg)
            self._safe(self.warning)(f"{tr('st_openlp_lost')} {msg}")
        else:
            self._safe(self.warning)(msg)

    def _keep_connected(self) -> None:
        """While listening: connect to OpenLP as soon as it is running (also after it was closed)."""
        while not self._closed and self.running:
            deadline = time.monotonic() + self.retry_seconds
            while time.monotonic() < deadline and not self._closed and self.running:
                time.sleep(0.1)
            if self._closed or not self.running:
                return
            if self.presenter is None:
                self._connect(only_if_missing=True)

    def _startup(self, file: str | None) -> None:
        s = self.settings
        try:
            if self.presenter is None:
                self._connect(only_if_missing=True)
            kind = gpu.chosen(s)
            key = (s.model, s.language, s.threads, kind)
            if self._transcriber is None or self._transcriber_key != key:
                if not self._prepare_gpu(kind):
                    return self._fail(None)
                self.status.emit(tr("st_loading_model", model=s.model, size=MODEL_SIZES.get(s.model, "?")))
                try:
                    self._transcriber = self.transcriber_factory(s)
                except ImportError as e:
                    return self._fail(tr("err_missing", err=e))
                except Exception as e:  # noqa: BLE001 – download or model errors
                    return self._fail(tr("err_model", err=e))
                self._transcriber_key = key
                self._report_device(kind)
            if not self.running:
                return self._fail(None)
            try:
                source = self.source_factory(s, file)
            except ImportError as e:
                return self._fail(tr("err_missing", err=e))
            except Exception as e:  # noqa: BLE001 – device busy, wrong channel, …
                return self._fail(tr("err_audio", err=e))
            self._start_pipeline(source)
        except Exception as e:  # noqa: BLE001
            self._fail(str(e))

    def _prepare_gpu(self, kind: str) -> bool:
        """Download the graphics card package if needed and switch it on. False = cancelled by Stop."""
        self._gpu_note = ""
        if kind == "cpu" or not self.gpu_supported():
            return True
        if not self.gpu_installed(kind):
            name = tr(f"gpu_{kind}")

            def progress(done: int, total: int) -> bool:
                pct = f"{done * 100 // total} %" if total else f"{done // 1_000_000} MB"
                self._safe(self.status)(tr("st_gpu_download", name=name, pct=pct, size=gpu.SIZES[kind]))
                return self.running

            try:
                self.gpu_download(kind, progress)
            except gpu.Cancelled:
                return False
            except Exception as e:  # noqa: BLE001 – offline, release not published, disk full …
                self._gpu_note = tr("gpu_download_failed", err=e)
                return self.running
        note = self.gpu_activate(kind)
        self._gpu_note = tr(note) if note else ""
        return self.running

    # replaceable in tests
    gpu_supported = staticmethod(gpu.supported)
    gpu_installed = staticmethod(gpu.installed)
    gpu_download = staticmethod(gpu.download)
    gpu_activate = staticmethod(gpu.activate)

    def _report_device(self, kind: str) -> None:
        t = self._transcriber
        used = gpu.label(kind, getattr(t, "device", "cpu"))
        why = getattr(self, "_gpu_note", "") or ""
        if used == "cpu" and kind != "cpu":
            why = why or getattr(t, "gpu_error", None) or tr("gpu_not_found")
            self._safe(self.warning)(tr("gpu_unusable", why=why))
        self._safe(self.device)(used, why if used == "cpu" and kind != "cpu" else "")

    def _start_pipeline(self, source) -> None:
        from ..pipeline import Callbacks, Pipeline
        from ..speech import Segmenter, best_vad

        vad = self.vad or best_vad()[0]
        self._delays: list[float] = []
        self.pipeline = Pipeline(source, self._transcriber, Segmenter(vad), Detector(),
                                 Callbacks(level=self._safe(self.level), transcript=self._on_transcript,
                                           detection=self._on_detection, warning=self._safe(self.warning),
                                           finished=self._on_finished))
        self.pipeline.start()
        self.status.emit(tr("st_listening", device=getattr(source, "name", "Audio")))

    def _on_transcript(self, t) -> None:
        if self._closed:
            return
        self.transcript.emit(t)
        if self.pipeline and self.pipeline.stats.delays:
            d = self.pipeline.stats.delays[-10:]
            self.delay.emit(sum(d) / len(d))

    def _on_detection(self, d: Detection) -> None:
        if self._closed:
            return
        if self.presenter:
            self.presenter.submit(d)
        else:
            sug = Suggestion(next(self._ids), d, status=DETECTED, query=d.reference.to_openlp())
            self._local[sug.id] = sug
            self.suggestion.emit(sug)

    def _on_finished(self) -> None:
        self.pipeline = None
        self.running = False
        if self._closed:
            return
        self.status.emit(tr("st_stopped"))
        self.running_changed.emit(False)

    def _fail(self, message: str | None) -> None:
        self.running = False
        self.pipeline = None
        if message:
            self.error.emit(message)
        self.status.emit(tr("st_stopped"))
        self.running_changed.emit(False)


def wait_until(predicate: Callable[[], bool], timeout: float = 5.0) -> bool:
    """Helper for tests and scripts."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return True
        time.sleep(0.02)
    return False
