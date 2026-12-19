"""
Talking to OpenLP 3.x over its HTTP API v2 (plugin "Remote", default port 4316).

Only the Python standard library is used. Facts this module relies on (checked
against OpenLP 3.1 in phase 0, see docs/PHASE0-ERGEBNISSE.md):

* ``bibles/search?text=`` returns ``[[text, verse_text]]`` or ``[]``.
* ``bibles/live`` and ``bibles/add`` answer 204 even for references that do not
  exist, so every reference is checked with ``search`` first.
* Book names match the *beginning* of the names stored in the selected bible,
  so the spelling is calibrated per bible (:func:`calibrate`).
* Separators can be changed in OpenLP's settings; :func:`calibrate` finds them.
* ``bibles/add`` crashes OpenLP up to at least 3.1.x (it builds Qt widgets in the
  web server thread), so adding to the service is experimental.
* OpenLP 3.1.x (PyQt5) aborts when two ``search`` requests run at the same time (its
  database session is shared by the web server threads; the resulting exception in a Qt
  slot ends the program). So this module sends **one request at a time**, process-wide.
* Choosing the bible over the API (``search-options``) rebuilds OpenLP's combo boxes in the
  web server thread (Qt warns about it, risky on Windows). So we never switch the bible;
  the operator selects it in OpenLP.
"""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Callable

from .books import BOOKS
from .reference import OPEN, Reference

DEFAULT_PORT = 4316


LOST_PREFIX = "Keine Verbindung zu OpenLP"   # start of the message when OpenLP is not running


class OpenLPError(Exception):
    """A problem talking to OpenLP. The message is meant for the user (German)."""


# --------------------------------------------------------------------------- separators


@dataclass(frozen=True)
class Separators:
    verse: str = ":"
    range: str = "-"
    list: str = ","
    open_end: str = "-"   # "16-" = to the end of the chapter; "" if OpenLP does not accept it

    def format(self, ref: Reference, book_name: str) -> str:
        """OpenLP search text for ``ref``, e.g. "Johannes 3:16-18,20"."""
        if not ref.verses:
            return f"{book_name} {ref.chapter}"
        v, r = self.verse, self.range
        if ref.end_chapter is not None:
            return f"{book_name} {ref.chapter}{v}{ref.verses[0][0]}{r}{ref.end_chapter}{v}{ref.end_verse}"
        parts = []
        for start, end in ref.verses:
            if end == OPEN:
                parts.append(f"{start}{self.open_end}" if self.open_end else f"{start}{r}999")
            elif end == start:
                parts.append(str(start))
            else:
                parts.append(f"{start}{r}{end}")
        return f"{book_name} {ref.chapter}{v}{self.list.join(parts)}"


# --------------------------------------------------------------------------- client


# One request at a time for the whole program (settings dialog, connection watchdog and the
# presenter run in different threads): parallel searches crash OpenLP 3.1.
_REQUEST_LOCK = threading.RLock()


class OpenLPClient:
    """Minimal client for the parts of the API this application needs."""

    def __init__(self, host: str = "127.0.0.1", port: int = DEFAULT_PORT,
                 username: str = "", password: str = "", timeout: float = 5.0):
        self.host, self.port = host, port
        self.username, self.password = username, password
        self.timeout = timeout
        self.token: str | None = None
        self.system: dict = {}

    @property
    def address(self) -> str:
        return f"{self.host}:{self.port}"

    # -- low level

    def _request(self, path: str, data=None, _retry=True):
        with _REQUEST_LOCK:
            return self._request_locked(path, data, _retry)

    def _request_locked(self, path: str, data=None, _retry=True):
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = self.token
        req = urllib.request.Request(
            f"http://{self.host}:{self.port}/api/v2{path}",
            data=json.dumps(data).encode() if data is not None else None,
            headers=headers,
            method="POST" if data is not None else "GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read()
                return resp.status, (json.loads(body) if body else None)
        except urllib.error.HTTPError as e:
            if e.code == 401 and _retry and self.username:
                self.login()                       # token expired (OpenLP restarted)
                return self._request(path, data, _retry=False)
            if e.code == 401 and path != "/core/login":
                raise OpenLPError("OpenLP verlangt eine Anmeldung – Benutzername und Passwort angeben "
                                  "(OpenLP: Einstellungen → Fernsteuerung).") from None
            return e.code, None
        except (urllib.error.URLError, OSError) as e:
            reason = getattr(e, "reason", e)
            raise OpenLPError(
                f"{LOST_PREFIX} ({self.address}): {reason}. "
                "Läuft OpenLP? Ist unter Einstellungen → Fernsteuerung die Schnittstelle aktiv? "
                "Stimmen Adresse und Port, blockiert eine Firewall?") from None

    # -- API

    def connect(self) -> dict:
        """Check the connection and log in if needed. Returns OpenLP's system info."""
        status, system = self._request("/core/system")
        if status != 200 or not isinstance(system, dict):
            raise OpenLPError(f"OpenLP antwortet unerwartet (HTTP {status}). Ist es OpenLP 3.x?")
        self.system = system
        if system.get("login_required") and not self.token:
            self.login()
        return system

    def login(self) -> None:
        if not (self.username and self.password):
            raise OpenLPError("OpenLP verlangt eine Anmeldung – Benutzername und Passwort angeben.")
        status, data = self._request("/core/login", {"username": self.username, "password": self.password},
                                     _retry=False)
        if status != 200 or not data or "token" not in data:
            raise OpenLPError("Anmeldung bei OpenLP fehlgeschlagen – Benutzername und Passwort prüfen.")
        self.token = data["token"]

    def bibles(self) -> tuple[list[str], str]:
        """Installed bibles and the one currently selected in OpenLP."""
        status, options = self._request("/plugins/bibles/search-options")
        if status != 200 or not options:
            raise OpenLPError("Das Bibel-Modul von OpenLP antwortet nicht. Ist es aktiviert?")
        opt = options[0]
        return list(opt.get("list") or []), opt.get("selected") or ""


    def search(self, text: str) -> str | None:
        """Verse text for an OpenLP reference, or None if OpenLP finds nothing."""
        status, data = self._request("/plugins/bibles/search?text=" + urllib.parse.quote(text))
        if status != 200:
            raise OpenLPError(f"Bibelsuche in OpenLP fehlgeschlagen (HTTP {status}).")
        if data and isinstance(data, list) and len(data[0]) > 1:
            return data[0][1] or None
        return None

    def go_live(self, text: str) -> None:
        status, _ = self._request("/plugins/bibles/live", {"id": text})
        if status not in (200, 204):
            raise OpenLPError(f"OpenLP hat die Stelle nicht live geschaltet (HTTP {status}).")

    def add_to_service(self, text: str) -> None:
        """EXPERIMENTAL – crashes OpenLP up to at least 3.1.x (see docs/openlp-fehlerbericht.md)."""
        status, _ = self._request("/plugins/bibles/add", {"id": text})
        if status not in (200, 204):
            raise OpenLPError(f"OpenLP hat die Stelle nicht in den Ablauf aufgenommen (HTTP {status}).")

    def live_item(self) -> dict:
        """The item currently live ({} if none). 'name' is the plugin, e.g. 'bibles' or 'songs'."""
        status, data = self._request("/controller/live-items")
        return data if status == 200 and isinstance(data, dict) else {}


# --------------------------------------------------------------------------- calibration


@dataclass
class BibleSetup:
    """What we learned about the selected bible."""
    bible: str
    names: dict[str, str] = field(default_factory=dict)       # OSIS -> spelling OpenLP understands
    missing: list[str] = field(default_factory=list)          # books not found in this bible
    warnings: dict[str, str] = field(default_factory=dict)    # OSIS -> note about ambiguous names
    separators: Separators = field(default_factory=Separators)
    online: bool = False        # online bible: never searched over the API (see online.py)

    def query(self, ref: Reference) -> str | None:
        name = self.names.get(ref.book)
        return self.separators.format(ref, name) if name else None

    def to_json(self) -> dict:
        return {"bible": self.bible, "names": self.names, "missing": self.missing, "warnings": self.warnings,
                "separators": self.separators.__dict__, "online": self.online}

    @classmethod
    def from_json(cls, data: dict) -> "BibleSetup":
        return cls(data["bible"], dict(data["names"]), list(data["missing"]), dict(data["warnings"]),
                   Separators(**data["separators"]), bool(data.get("online", False)))


def _find_names(client: OpenLPClient, progress) -> tuple[dict, dict, dict]:
    """Find, for every book, a spelling that selects exactly this book. Uses whole chapter 1,
    so it works whatever verse separator OpenLP is set to."""
    names: dict[str, str] = {}
    texts: dict[str, str] = {}
    rejected: dict[str, list[str]] = {}
    for i, book in enumerate(BOOKS):
        if progress:
            progress(i, len(BOOKS))
        for name in book.openlp:
            text = client.search(f"{name} 1")
            if not text:
                continue
            # Ambiguous if the text also contains chapter 1 of a book found before
            # (e.g. "Phil 1" → Philippians 1 + Philemon 1).
            if any(t != text and t in text for t in texts.values()):
                rejected.setdefault(book.osis, []).append(name)
                continue
            names[book.osis], texts[book.osis] = name, text
            break
    if progress:
        progress(len(BOOKS), len(BOOKS))
    warnings: dict[str, str] = {}
    # Two books with the same text: one name only hit the other book by its beginning
    # (bible has "Filipper", so "Phil" found Philemon). Drop the shorter, prefix name.
    for a in list(names):
        for b in list(names):
            if a != b and a in names and b in names and texts[a] == texts[b] \
                    and names[b].lower().startswith(names[a].lower()):
                warnings[a] = f"„{names[a]}“ findet {b}; Buch nicht eindeutig gefunden"
                del names[a], texts[a]
    for osis, text in texts.items():          # a later book included in this one's text
        for other, t in texts.items():
            if other != osis and t != text and t in text:
                warnings[osis] = f"liefert evtl. auch {other}"
    for osis, name in names.items():          # name is the start of a book we did not find
        for book in BOOKS:
            if book.osis != osis and book.osis not in names and \
                    any(c.lower().startswith(name.lower()) for c in book.openlp):
                warnings[osis] = f"liefert evtl. auch {book.osis}"
    return names, texts, warnings


def _find_separators(client: OpenLPClient, name: str, chapter_text: str) -> Separators:
    def s(text):
        return client.search(f"{name} {text}")

    verse = None
    for sep in (":", ",", ".", " v ", " V ", " Vers ", " verse "):
        t1, t2 = s(f"1{sep}1"), s(f"1{sep}2")
        if t1 and t2 and t1 != t2 and t1 in chapter_text and t2 in chapter_text and len(t1) < len(chapter_text):
            verse, v1, v2 = sep, t1, t2
            break
    if verse is None:
        raise OpenLPError("OpenLP versteht keine Versangaben in der erwarteten Form. Bitte unter "
                          "Einstellungen → Bibeln die Trennzeichen prüfen (Standard: „:“, „-“, „,“).")
    rng = next((r for r in ("-", " bis ", " to ") if s(f"1{verse}1{r}2") == f"{v1} {v2}"), None)
    if rng is None:
        raise OpenLPError("OpenLP versteht keine Versbereiche (z. B. „3:16-18“). Bitte die Trennzeichen "
                          "in OpenLP unter Einstellungen → Bibeln prüfen.")
    v3 = s(f"1{verse}3")
    lst = next((sep for sep in (",", ".", ";", " und ", " and ") if sep != verse and v3
                and s(f"1{verse}1{sep}3") == f"{v1} {v3}"), "")
    rest = chapter_text[len(v1):].strip()
    open_end = next((e for e in (rng, f"{rng}ende", f"{rng}end") if s(f"1{verse}2{e}") == rest), "")
    return Separators(verse, rng, lst or ",", open_end)


def calibrate(client: OpenLPClient, bible: str | None = None,
              progress: Callable[[int, int], None] | None = None) -> BibleSetup:
    """Learn the book names and separators of the bible selected in OpenLP. ``bible``, if given,
    must be the selected one (it is not switched, see the module notes).
    Takes a few seconds (about 70–150 small requests)."""
    available, selected = client.bibles()
    if not available:
        raise OpenLPError("In OpenLP ist keine Bibel installiert.")
    if bible and bible != selected:
        if bible not in available:
            raise OpenLPError(f"Bibel „{bible}“ gibt es in OpenLP nicht. Vorhanden: {', '.join(available)}")
        raise OpenLPError(f"In OpenLP ist die Bibel „{selected}“ gewählt. Bitte in OpenLP „{bible}“ auswählen "
                          "(Berea stellt die Bibel nicht selbst um, weil OpenLP dabei abstürzen kann).")
    names, texts, warnings = _find_names(client, progress)
    if not names:
        raise OpenLPError(f"In der Bibel „{selected}“ wurde kein einziges Buch gefunden.")
    probe = next((o for o in ("John", "Ps", "Gen", *names) if o in names and o not in warnings), next(iter(names)))
    seps = _find_separators(client, names[probe], texts[probe])
    missing = [b.osis for b in BOOKS if b.osis not in names]
    return BibleSetup(selected, names, missing, warnings, seps)
