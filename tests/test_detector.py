"""Tests for the reference detector – how preachers actually say references, and what must NOT match."""

import pytest

from bibleref import Detector, find_references


def refs(text):
    return [r.display() for r in find_references(text)]


# --------------------------------------------------------------------------- what Whisper writes

@pytest.mark.parametrize("text,expected", [
    # digits as Whisper writes them
    ("Wir lesen aus Johannes 3, 16.", ["Joh 3,16"]),
    ("Johannes 3,16", ["Joh 3,16"]),
    ("Johannes 3:16", ["Joh 3,16"]),
    ("Johannes 3.16", ["Joh 3,16"]),
    ("Johannes 3 16", ["Joh 3,16"]),
    ("Wir lesen aus Johannes Kapitel 3, Vers 16.", ["Joh 3,16"]),
    ("Johannes Kapitel 3 Vers 16", ["Joh 3,16"]),
    ("Johannes im Kapitel 3, Vers 16", ["Joh 3,16"]),
    ("Johannes 3, Verse 16 bis 18", ["Joh 3,16–18"]),
    ("Johannes 3, 16-18", ["Joh 3,16–18"]),
    ("Johannes 3, 16–18", ["Joh 3,16–18"]),
    ("Johannes 3, Vers 16 und 17", ["Joh 3,16–17"]),
    ("Johannes 3, Vers 16 und 18", ["Joh 3,16.18"]),
    ("Johannes 3, Verse 1 bis 3 und Vers 5", ["Joh 3,1–3.5"]),
    ("Johannes 3 ab Vers 16", ["Joh 3,16ff"]),
    ("Johannes 3, Vers 16 ff", ["Joh 3,16ff"]),
    ("Johannes 3, Vers 16 f", ["Joh 3,16–17"]),
    ("Johannes 3, 16 bis 4, 2", ["Joh 3,16–4,2"]),
    ("Paulus schreibt im Römerbrief, Kapitel 8, die Verse 28 bis 30", ["Röm 8,28–30"]),
    ("Römer 8, 28", ["Röm 8,28"]),
    ("im Brief an die Römer, Kapitel 12, Vers 1", ["Röm 12,1"]),
    ("im Brief des Paulus an die Römer Kapitel 12", ["Röm 12"]),
    ("Der Psalm 23 ist vielen bekannt.", ["Ps 23"]),
    ("Psalm 23, Vers 1", ["Ps 23,1"]),
    ("Psalm 119, Vers 105", ["Ps 119,105"]),
    ("Psalm hundertneunzehn, Vers hundertfünf", ["Ps 119,105"]),
    # numbered books
    ("Schlagt mit mir auf den ersten Korintherbrief, Kapitel 13.", ["1Kor 13"]),
    ("1. Korinther 13, 4 bis 7", ["1Kor 13,4–7"]),
    ("1.Korinther 13,4-7", ["1Kor 13,4–7"]),
    ("1 Korinther 13 Vers 4", ["1Kor 13,4"]),
    ("im zweiten Korintherbrief 5, 17", ["2Kor 5,17"]),
    ("der erste Brief des Paulus an die Korinther, Kapitel 13", ["1Kor 13"]),
    ("Am Anfang, im ersten Buch Mose, Kapitel 1, Vers 1.", ["1Mo 1,1"]),
    ("das fünfte Buch Mose 6, 4", ["5Mo 6,4"]),
    ("1. Mose 1, 1", ["1Mo 1,1"]),
    ("Genesis 1, 1", ["1Mo 1,1"]),
    ("zweiter Timotheus 3, 16", ["2Tim 3,16"]),
    ("im ersten Johannesbrief Kapitel 4, Vers 8", ["1Joh 4,8"]),
    ("1. Johannes 4, 8", ["1Joh 4,8"]),
    ("Johannes 4, 8", ["Joh 4,8"]),
    ("im dritten Johannesbrief, Vers 2", ["3Joh 1,2"]),
    ("erste Petrus 5, 7", ["1Petr 5,7"]),
    ("zweite Samuel 7", ["2Sam 7"]),
    ("im ersten Buch der Könige, Kapitel 19", ["1Kön 19"]),
    # gospel / letter forms
    ("im Johannesevangelium Kapitel 1, Vers 1", ["Joh 1,1"]),
    ("im Evangelium nach Matthäus, Kapitel 5", ["Mt 5"]),
    ("Matthäus 28, 19 bis 20", ["Mt 28,19–20"]),
    ("Lukas 15, 11", ["Lk 15,11"]),
    ("Markus 16, 15", ["Mk 16,15"]),
    ("Apostelgeschichte 2, 38", ["Apg 2,38"]),
    ("im Hebräerbrief Kapitel 11, Vers 1", ["Hebr 11,1"]),
    ("Offenbarung 21, 4", ["Offb 21,4"]),
    ("in der Offenbarung des Johannes Kapitel 21, Vers 4", ["Offb 21,4"]),
    ("Jesaja 53, 5", ["Jes 53,5"]),
    ("Sprüche 3, 5 bis 6", ["Spr 3,5–6"]),
    ("Prediger 3, 1", ["Pred 3,1"]),
    ("Klagelieder 3, 22 bis 23", ["Klgl 3,22–23"]),
    ("Hesekiel 36, 26", ["Hes 36,26"]),
    ("Micha 6, 8", ["Mi 6,8"]),
    ("Epheser 2, 8 bis 9", ["Eph 2,8–9"]),
    ("Kolosser 3, 23", ["Kol 3,23"]),
    ("Jakobus 1, 22", ["Jak 1,22"]),
    ("Hohelied 8, 6", ["Hld 8,6"]),
    ("Joel 3, 1", ["Joel 3,1"]),          # German numbering: Joel has 4 chapters
    ("Maleachi 3, 10", ["Mal 3,10"]),
    # single-chapter books
    ("Judas Vers 24", ["Jud 1,24"]),
    ("Judas 24", ["Jud 1,24"]),
    ("Philemon 1, 6", ["Phlm 1,6"]),
    ("Obadja 15", ["Obd 1,15"]),
    # chapter before book
    ("Kapitel 13 im ersten Korintherbrief, Vers 4", ["1Kor 13,4"]),
    ("im dritten Kapitel des Johannesevangeliums, Vers 16", ["Joh 3,16"]),
    ("im dreizehnten Kapitel des ersten Korintherbriefes", ["1Kor 13"]),
    # number words (if Whisper writes them out)
    ("Johannes Kapitel drei, Vers sechzehn", ["Joh 3,16"]),
    ("Römer acht, achtundzwanzig", ["Röm 8,28"]),
    ("Psalm dreiundzwanzig", ["Ps 23"]),
    # several in one segment
    ("Römer 8, 28 und 1. Korinther 13, 4", ["Röm 8,28", "1Kor 13,4"]),
    ("Vergleiche Johannes 3, 16 mit Römer 5, 8.", ["Joh 3,16", "Röm 5,8"]),
])
def test_detects(text, expected):
    assert refs(text) == expected


# --------------------------------------------------------------------------- speech recognition errors

@pytest.mark.parametrize("text,expected", [
    ("Und zum Schluss noch Philippa 4, Vers 13.", ["Phil 4,13"]),   # real Whisper output from phase 0
    ("Kollosser 3, 23", ["Kol 3,23"]),
    ("Lucas 15, 11", ["Lk 15,11"]),
    ("Hebräa 11, 1", ["Hebr 11,1"]),
    ("Epheserbrief 2, 8", ["Eph 2,8"]),
    ("Römerbriefes Kapitel 8", ["Röm 8"]),
])
def test_tolerates_misspellings(text, expected):
    assert refs(text) == expected


# --------------------------------------------------------------------------- must NOT be detected

@pytest.mark.parametrize("text", [
    "Wie Johannes sagte, sollen wir einander lieben.",
    "Markus hat 2 Kinder.",
    "Paulus war 3 Jahre in Arabien.",
    "Das ist der erste Brief, den ich schreibe.",
    "Im Jahr 2023 waren wir 50 Leute.",
    "Johannes der Täufer taufte im Jordan.",
    "Der Richter sprach ihn frei.",
    "Wir singen Lied 345, Strophe 3.",
    "Johannes 30, 1",                 # Johannes has only 21 chapters
    "Psalm 151",                      # only 150 psalms
    "Daniel ist 12 Jahre alt",        # first name + number, but next word is not a reference word
    "Das erste Mal, dass wir hier sind.",
    "Gott ist Liebe.",
    "Vers 16",                        # no book known yet
    "Johannes 15 Minuten später kam er.",
    "Mose führte das Volk 40 Jahre durch die Wüste.",
    "Wir singen jetzt das Lied 365, die Strophen 1 bis 3.",
    "Petrus hat Jesus 3 mal verleugnet.",
])
def test_rejects(text):
    found = find_references(text)
    # "Daniel 12" alone would be valid – but it must at least not be a confident detection
    if text.startswith("Daniel"):
        d = Detector().feed(text, 0.0)
        assert all(x.confidence < 0.85 for x in d)
        return
    assert found == []


# --------------------------------------------------------------------------- context across segments

def test_verse_refers_to_last_chapter():
    det = Detector()
    first = det.feed("Wir lesen heute Johannes 3.", 0)
    assert [d.reference.display() for d in first] == ["Joh 3"]
    second = det.feed("Und in Vers 16 heißt es: Denn also hat Gott die Welt geliebt.", 20)
    assert [d.reference.display() for d in second] == ["Joh 3,16"]
    assert second[0].kind == "context"
    assert second[0].replaces.display() == "Joh 3"


def test_reference_split_over_two_segments():
    det = Detector()
    assert det.feed("Wir schlagen auf den Römerbrief.", 0) == []
    out = det.feed("Kapitel 8, Vers 28.", 5)
    assert [d.reference.display() for d in out] == ["Röm 8,28"]


def test_chapter_context():
    det = Detector()
    det.feed("Johannes 3, 16", 0)
    out = det.feed("Und dann in Kapitel 4, Vers 14", 30)
    assert [d.reference.display() for d in out] == ["Joh 4,14"]


def test_context_expires():
    det = Detector(context_seconds=600)
    det.feed("Johannes 3", 0)
    assert det.feed("in Vers 16", 1000) == []


def test_context_switches_book():
    det = Detector()
    det.feed("Johannes 3, 16", 0)
    det.feed("Paulus sagt im Römerbrief", 10)     # book named without numbers: chapter unknown
    assert det.feed("in Vers 8", 20) == []


def test_mentioning_same_book_keeps_chapter():
    det = Detector()
    det.feed("Johannes 3", 0)
    det.feed("Johannes der Täufer sagt dort", 10)
    assert [d.reference.display() for d in det.feed("in Vers 30", 20)] == ["Joh 3,30"]


@pytest.mark.parametrize("text,expected", [
    ("Wir lesen den dreiundzwanzigsten Psalm.", ["Ps 23"]),
    ("Im 23. Psalm heißt es", ["Ps 23"]),
    ("Der hundertneunzehnte Psalm, Vers 105", ["Ps 119,105"]),
    ("Im ersten Psalm", ["Ps 1"]),
])
def test_psalm_with_ordinal(text, expected):
    assert refs(text) == expected


@pytest.mark.parametrize("text,expected", [
    ("Lukas 15 ab Vers 11", ["Lk 15,11ff"]),
    ("im Johannesevangelium Kapitel 3, Vers 16", ["Joh 3,16"]),
    ("im ersten Johannesbrief, Kapitel 4, Vers 8", ["1Joh 4,8"]),
    ("in der Apostelgeschichte im zweiten Kapitel", ["Apg 2"]),
    ("zweiter Timotheus 3, 16", ["2Tim 3,16"]),
    ("Psalm einhundertneunzehn, Vers hundertfünf", ["Ps 119,105"]),
    ("Römer acht achtundzwanzig", ["Röm 8,28"]),
    ("das fünfte Buch Mose, Kapitel 6, Vers 4", ["5Mo 6,4"]),
    ("Deuteronomium 6, 4", ["5Mo 6,4"]),
    ("Johannes 3, 16 bis 4, 2", ["Joh 3,16–4,2"]),
    ("Klagelieder 3, Verse 22 und 23", ["Klgl 3,22–23"]),
])
def test_more_sermon_phrasings(text, expected):
    assert refs(text) == expected


def test_joined_multiword_name():
    # Whisper (small) wrote "Buchmose" as one word.
    assert refs("Wir lesen im ersten Buchmose, Kapitel 1, Vers 1.") == ["1Mo 1,1"]


def test_invalid_context_chapter_swallows_verse():
    # "Propheten Jesus" (misheard "Jesaja") gave no book; chapter 40 does not exist in
    # Ephesians, so "Verse 31" must not become Eph 4,31.
    det = Detector()
    det.feed("Epheser 4, Vers 2", 0)
    assert det.feed("Beim Propheten Jesus, Kapitel 40, Verse 31.", 30) == []


def test_duplicates_suppressed():
    det = Detector(dedupe_seconds=120)
    assert len(det.feed("Johannes 3, 16", 0)) == 1
    assert det.feed("noch einmal Johannes 3, 16", 30) == []
    assert len(det.feed("Johannes 3, 16", 200)) == 1        # after the window it is new again


def test_more_verses_is_not_a_duplicate():
    det = Detector()
    det.feed("Johannes 3, 16", 0)
    assert [d.reference.display() for d in det.feed("Johannes 3, 16 bis 18", 10)] == ["Joh 3,16–18"]


def test_smaller_part_is_duplicate():
    det = Detector()
    det.feed("Johannes 3, 16 bis 18", 0)
    assert det.feed("Vers 17", 10) == []


# --------------------------------------------------------------------------- confidence

def conf(text):
    d = Detector().feed(text, 0.0)
    assert len(d) == 1, d
    return d[0].confidence


def test_confidence_order():
    full = conf("Johannes 3, Vers 16")
    fuzzy = conf("Philippa 4, Vers 13")
    chapter_only = conf("Römer 8")
    common_chapter_only = conf("Markus 4")
    assert full >= 0.9
    assert fuzzy < full
    assert chapter_only < full
    assert common_chapter_only < chapter_only
    assert conf("Psalm 23") >= 0.85                         # psalms are shown whole


def test_auto_live_threshold_examples():
    # default threshold for "direkt live" is planned at 0.85
    assert conf("Römer 8, 28") >= 0.85
    assert conf("im ersten Korintherbrief, Kapitel 13, Vers 4") >= 0.85
    assert conf("Lukas 15") < 0.85
    assert conf("Philippa 4, 13") < 0.85


# --------------------------------------------------------------------------- phase 0 transcript

PHASE0 = """Liebe Gemeinde, heute schauen wir uns einen bekannten Text an. Wir lesen aus Johannes Kapitel 3, Vers 16.
Denn also hat Gott die Welt geliebt. Paulus schreibt im Römerbrief, Kapitel 8, die Verse 28 bis 30,
dass denen, die Gott lieben, alle Dinge zum Besten dienen. Schlagt mit mir auf den ersten Korintherbrief, Kapitel 13.
Dort geht es um die Liebe. Und in Vers 7 heißt es, Sie erträgt alles. Der Psalm 23 ist vielen von euch bekannt.
Der Herr ist mein Hirte. Wie Johannes sagte, sollen wir einander lieben.
Am Anfang, im ersten Buch Mose, Kapitel 1, Vers 1, schuf Gott Himmel und Erde.
Und zum Schluss noch Philippa 4, Vers 13. Ich vermag alles, durch den, wer mich mächtig macht. Amen."""


def test_phase0_whisper_transcript():
    det = Detector()
    out = []
    for t, line in enumerate(PHASE0.splitlines()):
        out += [d.reference.display() for d in det.feed(line, t * 8.0)]
    assert out == ["Joh 3,16", "Röm 8,28–30", "1Kor 13", "1Kor 13,7", "Ps 23", "1Mo 1,1", "Phil 4,13"]


EVERYDAY = """Herzlich willkommen zum Gottesdienst am 3. Advent.
Nächste Woche Sonntag um 10 Uhr feiern wir Abendmahl.
Die Kollekte ist für die Mission in Kenia bestimmt, letzte Woche kamen 450 Euro zusammen.
Unser Bruder Markus hat am 12. Dezember Geburtstag, er wird 40.
Lukas und Johannes aus der Jugend fahren am 5. Januar zur Freizeit.
Daniel, kannst du bitte die 2 Mikrofone holen?
Der Richter am Amtsgericht hat 3 Fälle verhandelt.
Wie der Prediger letzte Woche gesagt hat, sind es 7 Schritte.
Jona war 3 Tage im Bauch des Fisches.
Jakobus und Johannes waren die Söhne des Zebedäus.
Das Buch Hiob hat 42 Kapitel.
Die Offenbarung wurde vor fast 2000 Jahren geschrieben.
Wir treffen uns im Raum 2, Ebene 1.
Ruth, bring bitte die 3 Kisten.
Titus war ein Mitarbeiter von Paulus, etwa 20 Jahre jünger.
Das zweite Mal haben wir das 2019 gemacht.
Die erste Lesung ist aus dem ersten Kapitel.
Esther hat 2 Kinder und Thomas 3.
Wir beten für die 12 Missionare in 4 Ländern."""


def test_announcements_give_no_confident_detection():
    det = Detector()
    for i, line in enumerate(EVERYDAY.splitlines()):
        for d in det.feed(line, i * 300.0):
            assert d.confidence < 0.85, (line, d)
