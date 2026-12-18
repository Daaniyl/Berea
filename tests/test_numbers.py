import pytest

from bibleref.numbers_de import cardinal, ordinal


@pytest.mark.parametrize("word,value", [
    ("eins", 1), ("zwei", 2), ("zwo", 2), ("drei", 3), ("sieben", 7), ("acht", 8), ("zehn", 10), ("elf", 11),
    ("zwölf", 12), ("dreizehn", 13), ("sechzehn", 16), ("siebzehn", 17), ("zwanzig", 20),
    ("einundzwanzig", 21), ("dreiundzwanzig", 23), ("achtundzwanzig", 28), ("dreißig", 30), ("dreissig", 30),
    ("neunundneunzig", 99), ("hundert", 100), ("einhundert", 100), ("hundertneunzehn", 119),
    ("hundertundneunzehn", 119), ("hundertfünfzig", 150), ("hundertsechsundsiebzig", 176), ("hunderteins", 101),
    ("Sechzehn", 16),
])
def test_cardinal(word, value):
    assert cardinal(word) == value


@pytest.mark.parametrize("word", ["ein", "eine", "einen", "und", "vers", "kapitel", "hundertx", "zwanzigacht"])
def test_cardinal_rejects(word):
    assert cardinal(word) is None


@pytest.mark.parametrize("word,value", [
    ("erste", 1), ("ersten", 1), ("erster", 1), ("erstes", 1), ("zweite", 2), ("zweiten", 2), ("dritte", 3),
    ("dritten", 3), ("vierten", 4), ("fünfte", 5), ("siebte", 7), ("siebente", 7), ("achte", 8), ("zehnten", 10),
    ("dreizehnten", 13), ("zwanzigsten", 20), ("dreiundzwanzigste", 23), ("hundertste", 100),
])
def test_ordinal(word, value):
    assert ordinal(word) == value


@pytest.mark.parametrize("word", ["acht", "sieben", "psalmen", "meisten", "christen", "ester", "erst", "versen"])
def test_ordinal_rejects(word):
    assert ordinal(word) is None


@pytest.mark.parametrize("word,value", [
    ("hundertneunzehnte", 119), ("hundertneunzehnten", 119), ("hundertste", 100),
    ("hundertfünfzigsten", 150), ("einhundertdritte", 103), ("hundertunderste", 101),
])
def test_ordinal_hundreds(word, value):
    assert ordinal(word) == value
