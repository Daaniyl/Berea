"""
What happens with a detected reference: check it in OpenLP, then show it, add it to the
service or just offer it, depending on the mode.

Modes
-----
* ``pruefen`` (check) – every valid reference becomes a suggestion; the operator decides.
* ``live``    – sure references (confidence >= threshold) go live automatically, with a
                lock time so the screen does not flicker, and never over a song or other
                item the operator put live. Everything else stays a suggestion.
* ``ablauf``  – sure references are added to OpenLP's service. EXPERIMENTAL: this crashes
                OpenLP up to at least 3.1.x (see docs/openlp-fehlerbericht.md).

All OpenLP calls run in one worker thread, so a slow or unreachable OpenLP never holds
up the speech recognition.
"""

from __future__ import annotations

import itertools
import queue
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

from .detector import Detection
from .openlp import BibleSetup, OpenLPClient, OpenLPError

MODES = ("pruefen", "live", "ablauf")
AUTO_THRESHOLD = 0.85

# Suggestion states (shown to the user, therefore German)
NEW = "neu"
LIVE = "live"
IN_SERVICE = "im Ablauf"
INVALID = "ungültig"        # OpenLP does not know this verse (e.g. misheard number)
MISSING_BOOK = "Buch fehlt"  # the selected bible does not contain the book
REPLACED = "ersetzt"         # a more precise reference followed ("Joh 3" -> "Joh 3,16")
SHOWN = "gezeigt"            # was live, another reference followed
DISMISSED = "verworfen"      # the operator discarded it (wrong detection)


@dataclass
class Suggestion:
    id: int
    detection: Detection
    query: str | None = None          # what we send to OpenLP, e.g. "Johannes 3:16"
    text: str = ""                    # verse text from OpenLP (preview)
    status: str = NEW
    note: str = ""                    # why it was not shown automatically, etc.
    created: float = field(default_factory=time.monotonic)

    @property
    def usable(self) -> bool:
        return self.query is not None and self.status not in (INVALID, MISSING_BOOK)


@dataclass
class PresenterCallbacks:
    suggestion: Callable[[Suggestion], None] = lambda s: None   # new or changed suggestion
    warning: Callable[[str], None] = lambda msg: None


class Presenter:
    def __init__(self, client: OpenLPClient, setup: BibleSetup, mode: str = "pruefen",
                 callbacks: PresenterCallbacks | None = None, threshold: float = AUTO_THRESHOLD,
                 lock_seconds: float = 8.0, protect_other_items: bool = True,
                 clock: Callable[[], float] = time.monotonic, ids=None):
        if mode not in MODES:
            raise ValueError(f"unknown mode {mode!r}")
        self.client, self.setup, self.mode = client, setup, mode
        self.cb = callbacks or PresenterCallbacks()
        self.threshold, self.lock_seconds = threshold, lock_seconds
        self.protect_other_items = protect_other_items
        self.clock = clock
        self.auto_paused = False
        self.suggestions: list[Suggestion] = []
        self._ids = ids if ids is not None else itertools.count(1)   # shared after a reconnect
        self._lock = threading.Lock()
        self._last_auto: float | None = None
        self._last_auto_ref = None
        self._pending: Suggestion | None = None   # waits for the lock time to end
        self._jobs: queue.Queue = queue.Queue()
        self._thread: threading.Thread | None = None

    # ------------------------------------------------------------------ thread handling

    def start(self) -> None:
        self._thread = threading.Thread(target=self._work, name="openlp", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> list:
        """Stop the worker. Returns the detections that were still waiting (submitted too late),
        so a new connection can take them over instead of losing them."""
        if self._thread:
            self._jobs.put(None)
            self._thread.join(timeout)
            self._thread = None
        left = []
        while True:
            try:
                job = self._jobs.get_nowait()
            except queue.Empty:
                return left
            if job and job[0] == self.process:
                left.append(job[1][0])

    def submit(self, detection: Detection) -> None:
        """Hand over a detection (thread-safe; returns immediately when started)."""
        self._call(self.process, detection)

    def adopt(self, detection: Detection, suggestion_id: int, show: bool = False) -> None:
        """Take over a detection made while OpenLP was not connected, keeping its id
        (so the interface updates the same row); optionally put it live."""
        def job():
            sug = self.process(detection, suggestion_id)
            if show and sug.usable and sug.status != LIVE:
                self._manual(sug.id, "live")
        self._call(job)

    def show(self, suggestion_id: int) -> None:
        """Operator: put this suggestion live now."""
        self._call(self._manual, suggestion_id, "live")

    def add(self, suggestion_id: int) -> None:
        """Operator: add this suggestion to the OpenLP service (experimental)."""
        self._call(self._manual, suggestion_id, "ablauf")

    def dismiss(self, suggestion_id: int) -> None:
        """Operator: discard a (wrong) suggestion – it is no longer offered and will not go live."""
        self._call(self._dismiss, suggestion_id)

    def _dismiss(self, suggestion_id: int) -> None:
        sug = self.get(suggestion_id)
        if sug is None or sug.status == LIVE:
            return
        if self._pending is sug:
            self._pending = None
        sug.status, sug.note = DISMISSED, ""
        self.cb.suggestion(sug)

    def show_latest(self) -> None:
        """Operator: put the newest usable suggestion live (hotkey F9)."""
        def latest():
            with self._lock:
                usable = [s for s in self.suggestions if s.usable and s.status not in (REPLACED, DISMISSED)]
            if usable:
                self._manual(usable[-1].id, "live")
        self._call(latest)

    def _call(self, fn, *args) -> None:
        if self._thread:
            self._jobs.put((fn, args))
        else:
            fn(*args)

    def _work(self) -> None:
        while True:
            try:
                job = self._jobs.get(timeout=0.25)
            except queue.Empty:
                job = (self.tick, ())
            if job is None:
                return
            fn, args = job
            try:
                fn(*args)
            except OpenLPError as e:
                self.cb.warning(str(e))
            except Exception as e:  # never let the worker die during a service
                self.cb.warning(f"Unerwarteter Fehler bei der OpenLP-Anbindung: {e}")

    # ------------------------------------------------------------------ core logic

    def get(self, suggestion_id: int) -> Suggestion | None:
        with self._lock:
            return next((s for s in self.suggestions if s.id == suggestion_id), None)

    def process(self, d: Detection, suggestion_id: int | None = None) -> Suggestion:
        sug = Suggestion(next(self._ids) if suggestion_id is None else suggestion_id, d)
        sug.query = self.setup.query(d.reference)
        if sug.query is None:
            sug.status, sug.note = MISSING_BOOK, f"Das Buch gibt es in der Bibel „{self.setup.bible}“ nicht."
        elif self.setup.online:
            # Online bible: searching it crashes OpenLP 3.1, so check the reference ourselves.
            from .online import check
            reason = check(d.reference)
            if reason:
                sug.status, sug.note = INVALID, reason
        else:
            text = self.client.search(sug.query)
            if not text:
                sug.status, sug.note = INVALID, "Diese Stelle gibt es in der Bibel nicht."
            else:
                sug.text = text
        if d.replaces is not None and sug.usable:
            self._mark_replaced(d.replaces)
        with self._lock:
            self.suggestions.append(sug)
        if sug.usable and self.mode != "pruefen":
            self._auto(sug)
        self.cb.suggestion(sug)
        return sug

    def _mark_replaced(self, old_ref) -> None:
        with self._lock:
            for s in reversed(self.suggestions):
                if s.detection.reference == old_ref and s.status in (NEW, LIVE, SHOWN, IN_SERVICE):
                    if s.status == NEW:
                        s.status = REPLACED
                        self.cb.suggestion(s)
                    break

    def _auto(self, sug: Suggestion) -> None:
        d = sug.detection
        if self.auto_paused:
            sug.note = "Automatik angehalten"
            return
        if d.confidence < self.threshold:
            sug.note = f"nicht sicher genug ({d.confidence:.2f})"
            return
        if self.mode == "ablauf":
            self.client.add_to_service(sug.query)
            sug.status = IN_SERVICE
            return
        now = self.clock()
        refines = d.replaces is not None and d.replaces == self._last_auto_ref
        if self._last_auto is not None and now - self._last_auto < self.lock_seconds and not refines:
            if self._pending is not None:
                self._pending.note = "übersprungen – neuere Stelle folgt"
                self.cb.suggestion(self._pending)
            self._pending = sug
            sug.note = "wartet – vorherige Stelle bleibt noch kurz stehen"
            return
        if not refines:
            self._pending = None                   # newer reference wins over a waiting one
        self._go_live_auto(sug, now)

    def _go_live_auto(self, sug: Suggestion, now: float) -> bool:
        if self.protect_other_items:
            current = self.client.live_item()
            if current and current.get("name") not in (None, "bibles"):
                sug.note = f"Nicht live geschaltet: In OpenLP läuft gerade „{current.get('title', '')}“."
                return False
        self.client.go_live(sug.query)
        self._mark_live(sug)
        sug.note = ""
        self._last_auto, self._last_auto_ref = now, sug.detection.reference
        return True

    def _mark_live(self, sug: Suggestion) -> None:
        """Only one suggestion is LIVE: the one shown before becomes SHOWN."""
        with self._lock:
            before = [s for s in self.suggestions if s.status == LIVE and s is not sug]
        for s in before:
            s.status = SHOWN
            self.cb.suggestion(s)
        sug.status = LIVE

    def tick(self) -> None:
        """Show a reference that waited for the lock time (called regularly by the worker)."""
        sug = self._pending
        if sug is None or self.auto_paused:
            return
        now = self.clock()
        if self._last_auto is not None and now - self._last_auto < self.lock_seconds:
            return
        self._pending = None
        if sug.status == NEW:
            self._go_live_auto(sug, now)
            self.cb.suggestion(sug)

    def _manual(self, suggestion_id: int, action: str) -> None:
        sug = self.get(suggestion_id)
        if sug is None or not sug.usable:
            self.cb.warning(f"Vorschlag {suggestion_id} kann nicht gezeigt werden.")
            return
        if action == "live":
            self._pending = None                   # the operator decides; drop what was waiting
            self.client.go_live(sug.query)
            self._mark_live(sug)
            self._last_auto, self._last_auto_ref = self.clock(), sug.detection.reference
        else:
            self.client.add_to_service(sug.query)
            sug.status = IN_SERVICE
        sug.note = ""
        self.cb.suggestion(sug)
