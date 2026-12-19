"""OpenLP client, calibration and presenter modes – against a fake OpenLP server."""

import socket
import time

import pytest

from bibleref import find_references
from bibleref.books import BOOKS
from bibleref.detector import Detection
from bibleref.openlp import BibleSetup, OpenLPClient, OpenLPError, Separators, calibrate
from bibleref.presenter import (INVALID, IN_SERVICE, LIVE, MISSING_BOOK, NEW, REPLACED, SHOWN, Presenter,
                                PresenterCallbacks)
from bibleref.reference import OPEN, Reference

from fake_openlp import FakeOpenLP


def ref(text):
    (r,) = find_references(text)
    return r


def det(text, conf=0.95, replaces=None):
    return Detection(ref(text), conf, "direct", text, 0.0, replaces)


@pytest.fixture
def fake():
    with FakeOpenLP() as f:
        yield f


@pytest.fixture
def client(fake):
    c = OpenLPClient(port=fake.port)
    c.connect()
    return c


@pytest.fixture
def setup(client):
    return calibrate(client)


# --------------------------------------------------------------------------- separators

@pytest.mark.parametrize("r,expected", [
    (Reference("John", 3), "Johannes 3"),
    (Reference("John", 3, ((16, 16),)), "Johannes 3:16"),
    (Reference("John", 3, ((16, 18), (20, 20))), "Johannes 3:16-18,20"),
    (Reference("John", 3, ((16, OPEN),)), "Johannes 3:16-"),
    (Reference("John", 3, ((16, 16),), 4, 2), "Johannes 3:16-4:2"),
])
def test_format_default(r, expected):
    assert Separators().format(r, "Johannes") == expected
    assert r.to_openlp() == expected


def test_format_custom_separators():
    s = Separators(verse=",", range=" bis ", list=".", open_end="")
    assert s.format(Reference("John", 3, ((16, 18), (20, 20))), "Joh") == "Joh 3,16 bis 18.20"
    assert s.format(Reference("John", 3, ((16, OPEN),)), "Joh") == "Joh 3,16 bis 999"


# --------------------------------------------------------------------------- client

def test_connect_and_bibles(client):
    assert client.system["api_revision"] == 7
    assert client.bibles() == (["Luther 2017", "Elberfelder"], "Luther 2017")


def test_no_connection_gives_german_message():
    with socket.socket() as s:          # a free port nobody listens on
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    with pytest.raises(OpenLPError, match="Keine Verbindung"):
        OpenLPClient(port=port, timeout=1).connect()


def test_login_required():
    with FakeOpenLP(password="geheim") as f:
        with pytest.raises(OpenLPError, match="Anmeldung"):
            OpenLPClient(port=f.port).connect()
        with pytest.raises(OpenLPError, match="fehlgeschlagen"):
            OpenLPClient(port=f.port, username="openlp", password="falsch").connect()
        c = OpenLPClient(port=f.port, username="openlp", password="geheim")
        c.connect()
        assert c.search("Johannes 3:16") == "[John 3:16]"


def test_relogin_after_token_expired():
    with FakeOpenLP(password="geheim") as f:
        c = OpenLPClient(port=f.port, username="openlp", password="geheim")
        c.connect()
        c.token = "abgelaufen"                       # e.g. OpenLP was restarted
        assert c.search("Johannes 3:16") == "[John 3:16]"


def test_search(client):
    assert client.search("Johannes 3:16-17") == "[John 3:16] [John 3:17]"
    assert client.search("Johannes 3:31") is None     # verse does not exist
    assert client.search("Hiob 1") is None            # book not in this bible


# --------------------------------------------------------------------------- calibration

def test_calibration_finds_names(setup):
    assert setup.bible == "Luther 2017"
    assert setup.names["John"] == "Johannes"
    assert setup.names["1Cor"] == "1. Korinther"
    assert setup.names["Phil"] == "Philipper"
    assert setup.names["Phlm"] == "Philemon"
    assert "Job" in setup.missing and "John" not in setup.missing
    assert setup.separators == Separators(":", "-", ",", "-")


def test_calibration_rejects_name_that_hits_another_book():
    # The bible spells Philippians "Filipper"; the candidate "Phil" would only find Philemon.
    books = [("Filipper", "Phil", 4), ("Philemon", "Phlm", 1), ("Johannes", "John", 21)]
    with FakeOpenLP(books=books) as f:
        s = calibrate(OpenLPClient(port=f.port))
        assert s.names["Phlm"] == "Philemon"
        assert "Phil" not in s.names and "Phil" in s.missing and "Phil" in s.warnings


def test_calibration_warns_about_name_matching_two_books():
    # The bible has "Phil." and "Philem.": "Phil" selects both books, nothing better exists.
    books = [("Phil.", "Phil", 4), ("Philem.", "Phlm", 1), ("Johannes", "John", 21)]
    with FakeOpenLP(books=books) as f:
        s = calibrate(OpenLPClient(port=f.port))
        assert s.names["Phil"] == "Phil" and "Phlm" in s.warnings["Phil"]
        assert s.separators.verse == ":"


def test_calibration_never_switches_bible(fake, client):
    assert calibrate(client, "Luther 2017").bible == "Luther 2017"
    with pytest.raises(OpenLPError, match="Bitte in OpenLP „Elberfelder“ auswählen"):
        calibrate(client, "Elberfelder")
    assert fake.selected == "Luther 2017"                 # OpenLP was not touched
    with pytest.raises(OpenLPError, match="gibt es in OpenLP nicht"):
        calibrate(client, "Schlachter")


def test_requests_never_run_in_parallel():
    # OpenLP 3.1 crashes on parallel searches: the client must send one request at a time,
    # even from several threads and several client objects.
    import threading
    with FakeOpenLP() as f:
        active, peak, lock = [0], [0], threading.Lock()
        original = f.text

        def slow_text(query):
            with lock:
                active[0] += 1
                peak[0] = max(peak[0], active[0])
            time.sleep(0.02)
            with lock:
                active[0] -= 1
            return original(query)
        f.text = slow_text
        clients = [OpenLPClient(port=f.port) for _ in range(4)]
        threads = [threading.Thread(target=lambda c=c: [c.search("Johannes 3:16") for _ in range(5)])
                   for c in clients]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert peak[0] == 1


def test_calibration_custom_separators():
    with FakeOpenLP(verse=",", rng=" bis ", lst=".") as f:
        s = calibrate(OpenLPClient(port=f.port))
        assert s.separators.verse == "," and s.separators.range == " bis " and s.separators.list == "."
        assert s.query(ref("Römer 8, Verse 28 bis 30")) == "Römer 8,28 bis 30"


def test_calibration_without_bible():
    with FakeOpenLP(bibles=("",)) as f:
        f.bibles = []
        with pytest.raises(OpenLPError, match="keine Bibel"):
            calibrate(OpenLPClient(port=f.port))


def test_setup_roundtrip(setup):
    assert BibleSetup.from_json(setup.to_json()) == setup


# --------------------------------------------------------------------------- presenter

class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def make(client, setup, mode, **kw):
    seen, warnings = [], []
    p = Presenter(client, setup, mode, PresenterCallbacks(seen.append, warnings.append), **kw)
    return p, seen, warnings


def test_check_mode_only_suggests(fake, client, setup):
    p, seen, _ = make(client, setup, "pruefen")
    s = p.process(det("Johannes 3, Vers 16"))
    assert s.status == NEW and s.query == "Johannes 3:16" and s.text == "[John 3:16]"
    assert fake.live_calls == [] and seen == [s]
    p.show(s.id)
    assert fake.live_calls == ["Johannes 3:16"] and s.status == LIVE


def test_live_mode_threshold(fake, client, setup):
    p, _, _ = make(client, setup, "live", clock=Clock())
    low = p.process(det("Römer 8", conf=0.75))
    assert low.status == NEW and "nicht sicher" in low.note and fake.live_calls == []
    high = p.process(det("Römer 8, Vers 28", conf=0.95))
    assert high.status == LIVE and fake.live_calls == ["Römer 8:28"]


def test_live_mode_lock_time_and_refinement(fake, client, setup):
    clock = Clock()
    p, _, _ = make(client, setup, "live", clock=clock, lock_seconds=8)
    p.process(det("Psalm 23", conf=0.9))
    clock.t += 3
    waiting = p.process(det("Johannes 3, Vers 16"))
    assert waiting.status == NEW and "wartet" in waiting.note
    clock.t += 1
    finer = p.process(det("Psalm 23, Vers 4", replaces=ref("Psalm 23")))
    assert finer.status == LIVE                       # refining the live reference is allowed at once
    p.tick()
    assert waiting.status == NEW                      # lock time restarted with the refinement
    clock.t += 8
    p.tick()
    assert waiting.status == LIVE and finer.status == SHOWN       # only one is live at a time
    assert fake.live_calls == ["Psalm 23", "Psalm 23:4", "Johannes 3:16"]


def test_lock_time_newest_waiting_reference_wins(fake, client, setup):
    clock = Clock()
    p, _, _ = make(client, setup, "live", clock=clock, lock_seconds=8)
    p.process(det("Psalm 23", conf=0.9))
    first = p.process(det("Johannes 3, Vers 16"))
    second = p.process(det("Römer 8, Vers 28"))
    clock.t += 9
    p.tick()
    assert first.status == NEW and "übersprungen" in first.note
    assert second.status == LIVE and fake.live_calls == ["Psalm 23", "Römer 8:28"]


def test_manual_show_drops_waiting_reference(fake, client, setup):
    clock = Clock()
    p, _, _ = make(client, setup, "live", clock=clock)
    p.process(det("Psalm 23", conf=0.9))
    waiting = p.process(det("Johannes 3, Vers 16"))
    low = p.process(det("Römer 8", conf=0.7))
    p.show(low.id)
    clock.t += 100
    p.tick()
    assert waiting.status == NEW and fake.live_calls == ["Psalm 23", "Römer 8"]


def test_live_mode_does_not_cover_a_song(fake, client, setup):
    fake.live = {"name": "songs", "title": "Großer Gott, wir loben dich"}
    p, _, _ = make(client, setup, "live")
    s = p.process(det("Johannes 3, Vers 16"))
    assert s.status == NEW and "Großer Gott" in s.note and fake.live_calls == []
    p2, _, _ = make(client, setup, "live", protect_other_items=False)
    assert p2.process(det("Johannes 3, Vers 16")).status == LIVE


def test_invalid_verse_and_missing_book(fake, client, setup):
    p, _, _ = make(client, setup, "live")
    bad = p.process(det("1. Korinther 13, Vers 31"))
    assert bad.status == INVALID and not bad.usable
    missing = p.process(det("Hiob 19, Vers 25"))
    assert missing.status == MISSING_BOOK and missing.query is None
    assert fake.live_calls == []


def test_refinement_marks_old_suggestion(client, setup):
    p, _, _ = make(client, setup, "pruefen")
    first = p.process(det("1. Korinther 13", conf=0.75))
    p.process(det("1. Korinther 13, Vers 7", conf=0.85, replaces=first.detection.reference))
    assert first.status == REPLACED


def test_service_mode(fake, client, setup):
    p, _, _ = make(client, setup, "ablauf")
    s = p.process(det("Epheser 2, Verse 8 bis 10"))
    assert s.status == IN_SERVICE and fake.add_calls == ["Epheser 2:8-10"] and fake.live_calls == []


def test_pause_automatic(fake, client, setup):
    p, _, _ = make(client, setup, "live")
    p.auto_paused = True
    assert p.process(det("Johannes 3, Vers 16")).status == NEW
    assert fake.live_calls == []


def test_show_latest(fake, client, setup):
    p, _, _ = make(client, setup, "pruefen")
    p.process(det("Johannes 3, Vers 16"))
    p.process(det("Römer 8, Vers 28"))
    p.process(det("Hiob 1, Vers 1"))                  # not usable, skipped
    p.show_latest()
    assert fake.live_calls == ["Römer 8:28"]


def test_threaded_and_errors_reported(fake, client, setup):
    p, seen, warnings = make(client, setup, "live")
    p.start()
    fake.fail_live = True
    p.submit(det("Johannes 3, Vers 16"))
    p.submit(det("Römer 8, Vers 28"))
    deadline = time.monotonic() + 5
    while len(warnings) < 1 and time.monotonic() < deadline:
        time.sleep(0.02)
    p.stop()
    assert warnings and "nicht live" in warnings[0]
    assert len(p.suggestions) == 2                   # the worker survived the error


def test_end_to_end_with_detector(fake, client, setup):
    from bibleref import Detector
    detector = Detector()
    p, _, _ = make(client, setup, "live", clock=Clock(), lock_seconds=0)
    for t, text in enumerate(["Schlagt mit mir auf den ersten Korintherbrief, Kapitel 13.",
                              "Dort geht es um die Liebe. Und in Vers 7 heißt es: Sie erträgt alles."]):
        for d in detector.feed(text, t * 10):
            p.process(d)
    assert fake.live_calls[-1] == "1. Korinther 13:7"


def test_calibration_english_book_names():
    # A German bible text installed with English book names ("John", "1 Kings", "Song of Solomon"):
    # the German sermon is still matched, every book must be found without ambiguity.
    names = ("Genesis;Exodus;Leviticus;Numbers;Deuteronomy;Joshua;Judges;Ruth;1 Samuel;2 Samuel;1 Kings;"
             "2 Kings;1 Chronicles;2 Chronicles;Ezra;Nehemiah;Esther;Job;Psalms;Proverbs;Ecclesiastes;"
             "Song of Solomon;Isaiah;Jeremiah;Lamentations;Ezekiel;Daniel;Hosea;Joel;Amos;Obadiah;Jonah;"
             "Micah;Nahum;Habakkuk;Zephaniah;Haggai;Zechariah;Malachi;Matthew;Mark;Luke;John;Acts;Romans;"
             "1 Corinthians;2 Corinthians;Galatians;Ephesians;Philippians;Colossians;1 Thessalonians;"
             "2 Thessalonians;1 Timothy;2 Timothy;Titus;Philemon;Hebrews;James;1 Peter;2 Peter;1 John;"
             "2 John;3 John;Jude;Revelation").split(";")
    assert len(names) == 66
    books = [(n, b.osis, b.chapters) for n, b in zip(names, BOOKS)]
    with FakeOpenLP(books=books) as f:
        s = calibrate(OpenLPClient(port=f.port))
    assert s.missing == [] and s.warnings == {}
    assert s.names["John"] == "John" and s.names["1John"] == "1 John" and s.names["Jude"] == "Jude"
    assert s.query(Reference("Song", 2, ((4, 4),))) == "Song of Solomon 2:4"


def test_stop_hands_back_waiting_detections(setup, client):
    # Reconnect: a detection that reached the old presenter too late is handed over, not lost.
    p = Presenter(client, setup)
    p.start()
    p.stop()
    p._jobs.put((p.process, (det("Johannes 3, 16"),)))
    left = p.stop()
    assert [d.reference.display() for d in left] == ["Joh 3,16"]
