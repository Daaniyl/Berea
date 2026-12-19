"""Online-bible mode: never search OpenLP (OpenLP 3.1 crashes), check references ourselves."""

from bibleref.detector import Detection
from bibleref.online import NAMES, VERSE_COUNTS, check, online_setup
from bibleref.openlp import OpenLPClient
from bibleref.presenter import INVALID, LIVE, Presenter
from bibleref.reference import OPEN, Reference
from bibleref.books import BOOKS

from fake_openlp import FakeOpenLP


def test_tables_complete():
    assert len(NAMES["en"]) == len(NAMES["de"]) == len(BOOKS) == len(VERSE_COUNTS) == 66
    assert set(VERSE_COUNTS) == {b.osis for b in BOOKS}


def test_names():
    en, de = online_setup("Luther 2017"), online_setup("Luther 2017", "de")
    assert en.online and en.bible == "Luther 2017"
    assert en.query(Reference("John", 3, ((16, 16),))) == "John 3:16"
    assert en.query(Reference("Song", 2, ((4, 4),))) == "Song of Solomon 2:4"
    assert en.query(Reference("1Kgs", 18)) == "1 Kings 18"
    assert de.query(Reference("John", 3, ((16, 18), (20, 20)))) == "Johannes 3:16-18,20"
    assert de.query(Reference("Gen", 1, ((1, 1),))) == "1. Mose 1:1"
    assert de.query(Reference("Rom", 8, ((28, OPEN),))) == "Römer 8:28-"


def test_check():
    ok = [Reference("John", 3, ((16, 16),)), Reference("Ps", 23), Reference("Ps", 119, ((176, 176),)),
          Reference("Mal", 3, ((24, 24),)),          # German numbering: Mal 3 has 24 verses
          Reference("Neh", 3, ((38, 38),)), Reference("Joel", 4, ((21, 21),)),
          Reference("John", 3, ((16, 4),), 4, 2), Reference("Rom", 8, ((28, OPEN),))]
    for ref in ok:
        assert check(ref) is None, ref
    assert "21 Kapitel" in check(Reference("John", 30, ((16, 16),)))
    assert "Verse" in check(Reference("John", 3, ((160, 160),)))
    assert check(Reference("Ps", 151)) is not None
    assert check(Reference("Mal", 4, ((1, 1),))) is not None   # German bibles have 3 chapters


def det(ref, conf=0.98):
    return Detection(ref, conf, "direct", "", 0.0, None)


def test_presenter_never_searches():
    with FakeOpenLP() as f:
        p = Presenter(OpenLPClient(port=f.port), online_setup("Luther 2017"), "live", lock_seconds=0,
                      protect_other_items=False)
        good = p.process(det(Reference("John", 3, ((16, 16),))))
        bad = p.process(det(Reference("John", 3, ((160, 160),))))
        assert f.searches == []
        assert good.status == LIVE and f.live_calls == ["John 3:16"]
        assert bad.status == INVALID and "Verse" in bad.note
