"""German number words: "sechzehn" -> 16, "achtundzwanzig" -> 28, "ersten" -> 1 (ordinal)."""

_UNITS = {"ein": 1, "eins": 1, "zwei": 2, "zwo": 2, "drei": 3, "vier": 4, "fünf": 5, "fuenf": 5,
          "sechs": 6, "sieben": 7, "acht": 8, "neun": 9}
_SMALL = {"null": 0, "eins": 1, "zwei": 2, "zwo": 2, "drei": 3, "vier": 4, "fünf": 5, "fuenf": 5,
          "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwölf": 12, "zwoelf": 12,
          "dreizehn": 13, "vierzehn": 14, "fünfzehn": 15, "fuenfzehn": 15, "sechzehn": 16, "siebzehn": 17,
          "achtzehn": 18, "neunzehn": 19}
_TENS = {"zwanzig": 20, "dreißig": 30, "dreissig": 30, "vierzig": 40, "fünfzig": 50, "fuenfzig": 50,
         "sechzig": 60, "siebzig": 70, "achtzig": 80, "neunzig": 90}
_ORD_SMALL = {"erst": 1, "zweit": 2, "dritt": 3, "viert": 4, "fünft": 5, "fuenft": 5, "sechst": 6, "siebt": 7,
              "siebent": 7, "acht": 8, "neunt": 9, "zehnt": 10, "elft": 11, "zwölft": 12, "zwoelft": 12,
              "dreizehnt": 13, "vierzehnt": 14, "fünfzehnt": 15, "fuenfzehnt": 15, "sechzehnt": 16,
              "siebzehnt": 17, "achtzehnt": 18, "neunzehnt": 19}
_ORD_ENDINGS = ("en", "er", "es", "em", "e")


def _below_100(word: str) -> int | None:
    if word in _SMALL:
        return _SMALL[word]
    if word in _TENS:
        return _TENS[word]
    for tens_word, tens in _TENS.items():
        if word.endswith("und" + tens_word):
            unit = _UNITS.get(word[: -len(tens_word) - 3])
            if unit:
                return unit + tens
    return None


def cardinal(word: str) -> int | None:
    """Parse a German cardinal number word (0–999). "ein"/"eine" alone are articles, not numbers."""
    word = word.lower()
    if "hundert" in word:
        head, _, tail = word.partition("hundert")
        hundreds = 1 if head in ("", "ein") else _UNITS.get(head)
        if hundreds is None:
            return None
        rest = 0
        if tail:
            tail = tail.removeprefix("und")
            rest = _below_100(tail) if tail != "eins" else 1
            if rest is None:
                return None
        return hundreds * 100 + rest
    return _below_100(word)


def ordinal(word: str) -> int | None:
    """Parse a German ordinal word ("erste", "dritten", "dreiundzwanzigsten") – an ending is required."""
    word = word.lower()
    if "hundert" in word:   # "hundertneunzehnte" (Psalm 119), "hundertste", "zweihundertsten"
        head, _, tail = word.partition("hundert")
        hundreds = 1 if head in ("", "ein") else cardinal(head)
        if hundreds is None or not 1 <= hundreds <= 9:
            return None
        if tail in ("st" + e for e in _ORD_ENDINGS):
            return hundreds * 100
        rest = ordinal(tail.removeprefix("und"))
        return hundreds * 100 + rest if rest is not None and rest < 100 else None
    for ending in _ORD_ENDINGS:
        if word.endswith(ending) and len(word) > len(ending) + 2:
            stem = word[: -len(ending)]
            if stem in _ORD_SMALL:
                return _ORD_SMALL[stem]
            if stem.endswith("st"):
                value = cardinal(stem[:-2])
                if value is not None and value >= 20:
                    return value
    return None
