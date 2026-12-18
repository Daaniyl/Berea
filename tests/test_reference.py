from bibleref import OPEN, Reference


def test_openlp_format_uses_colon():
    assert Reference("John", 3, ((16, 16),)).to_openlp() == "Johannes 3:16"
    assert Reference("John", 3, ((16, 18),)).to_openlp() == "Johannes 3:16-18"
    assert Reference("Rom", 8, ((28, 28), (31, 31))).to_openlp() == "Römer 8:28,31"
    assert Reference("Ps", 23).to_openlp() == "Psalm 23"
    assert Reference("John", 3, ((16, OPEN),)).to_openlp() == "Johannes 3:16-"
    assert Reference("John", 3, ((16, 16),), 4, 2).to_openlp() == "Johannes 3:16-4:2"


def test_openlp_format_with_calibrated_name():
    assert Reference("1Cor", 13, ((4, 7),)).to_openlp("1Kor") == "1Kor 13:4-7"


def test_display_german():
    assert Reference("John", 3, ((16, 18), (20, 20))).display() == "Joh 3,16–18.20"
    assert Reference("Ps", 23).display() == "Ps 23"
    assert Reference("John", 3, ((16, OPEN),)).display() == "Joh 3,16ff"
    assert Reference("John", 3, ((16, 16),), 4, 2).display() == "Joh 3,16–4,2"
    assert Reference("1Cor", 13, ((4, 7),)).display() == "1Kor 13,4–7"


def test_covers():
    whole = Reference("John", 3)
    v16 = Reference("John", 3, ((16, 16),))
    v16_18 = Reference("John", 3, ((16, 18),))
    assert whole.covers(whole)
    assert not whole.covers(v16)
    assert v16_18.covers(v16)
    assert not v16.covers(v16_18)
    assert Reference("John", 3, ((16, OPEN),)).covers(v16_18)
    assert not v16.covers(Reference("John", 4, ((16, 16),)))
