"""
Finds Bible references in transcribed German speech.

Handles forms such as
  "Johannes 3, 16"  ·  "Johannes Kapitel drei, Vers sechzehn"  ·  "Römer 8, die Verse 28 bis 30"
  "im ersten Korintherbrief, Kapitel 13"  ·  "Kapitel 13 im ersten Korintherbrief, Vers 4"
  "Psalm 23"  ·  "1. Mose 1, 1"  ·  "Judas Vers 3"  ·  "Johannes 3 ab Vers 16"
and context: after "Johannes 3" a later "in Vers 16" means Johannes 3,16.

``Detector`` is stateful: feed it one transcribed segment after the other.
"""

from __future__ import annotations

import dataclasses

import re
import time as _time
from dataclasses import dataclass

from .books import BY_OSIS, FAMILIES, Book, Family, spoken_aliases
from .numbers_de import cardinal, ordinal
from .reference import OPEN, Reference

MAX_VERSE = 176  # Psalm 119

KAPITEL = {"kapitel", "kap", "kapitels"}
VERS = {"vers", "verse", "versen", "verses", "v", "vv"}
RANGE = {"bis", "-", "–", "—"}
FOLLOWING_ONE = {"f", "folgender"}
FOLLOWING_ALL = {"ff", "folgende", "folgenden"}
SEP = {",", ":", "."}
BEFORE_CHAPTER = {",", ":", "im", "in", "dem", "das", "aus", "kapitel", "kap"}
CONNECT = {",", "im", "des", "aus", "dem", "vom", "von", "in", "der", "den"}
# "Johannes 15 Minuten später" – a number followed by a unit is not a chapter
UNITS = {"minute", "minuten", "sekunden", "stunde", "stunden", "uhr", "tag", "tage", "tagen", "woche", "wochen",
         "monat", "monate", "monaten", "jahr", "jahre", "jahren", "jährige", "mal", "euro", "prozent", "leute",
         "personen", "menschen", "kinder", "stück", "kilometer", "meter", "grad", "punkte"}
MENTION_CONTEXT_SECONDS = 120.0

# Abbreviations that may appear in a transcript. Short German words ("am", "mal", "hi") are left out.
ABBREVIATIONS = {
    "joh": "johannes", "röm": "römer", "kor": "korinther", "gal": "galater", "eph": "epheser",
    "phil": "philipper", "kol": "kolosser", "thess": "thessalonicher", "tim": "timotheus",
    "petr": "petrus", "hebr": "hebräer", "jak": "jakobus", "offb": "offenbarung", "jes": "jesaja",
    "jer": "jeremia", "hes": "hesekiel", "ps": "psalm", "spr": "sprüche", "pred": "prediger",
    "sach": "sacharja", "klgl": "klagelieder", "hld": "hohelied", "mt": "matthäus", "mk": "markus",
    "lk": "lukas", "sam": "samuel", "kön": "könige", "chr": "chronik", "neh": "nehemia",
}

_TOKEN_RE = re.compile(r"\d+|[^\W\d_]+|[,:.;\-–—]")


@dataclass
class Tok:
    text: str
    kind: str            # "num", "ord", "word", "punct"
    value: int | None = None
    digits: bool = False


def tokenize(text: str) -> list[Tok]:
    toks: list[Tok] = []
    for raw in _TOKEN_RE.findall(text.lower()):
        if raw.isdigit():
            toks.append(Tok(raw, "num", int(raw), True))
        elif raw[0].isalpha():
            o = ordinal(raw)
            if o is not None:
                toks.append(Tok(raw, "ord", o))
                continue
            c = cardinal(raw)
            if c is not None:
                # "hundert" + "neunzehn" spoken apart
                if toks and toks[-1].kind == "num" and not toks[-1].digits and toks[-1].value % 100 == 0 \
                        and toks[-1].value and c < 100:
                    toks[-1] = Tok(toks[-1].text + raw, "num", toks[-1].value + c)
                else:
                    toks.append(Tok(raw, "num", c))
            else:
                toks.append(Tok(raw, "word"))
        else:
            toks.append(Tok(raw, "punct"))
    return toks


def _levenshtein(a: str, b: str, limit: int) -> int:
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > limit:
            return limit + 1
        prev = cur
    return prev[-1]


@dataclass
class BookMatch:
    book: Book
    start: int          # first token incl. a spoken number ("ersten")
    end: int            # token after the name
    fuzzy: bool
    common: bool


@dataclass
class Detection:
    reference: Reference
    confidence: float   # 0..1
    kind: str           # "direct" (book named) or "context" (book/chapter from earlier)
    text: str           # the words it was found in
    time: float
    replaces: Reference | None = None   # a less precise earlier detection this one refines

    def __str__(self) -> str:
        return f"{self.reference.display()} ({self.confidence:.2f}, {self.kind}): {self.text}"


class _Aliases:
    def __init__(self):
        table = spoken_aliases()
        for abbr, full in ABBREVIATIONS.items():
            target = table.get((full,))
            if target is not None:
                table[(abbr,)] = target
        self.by_first: dict[str, list[tuple[tuple[str, ...], object]]] = {}
        for words, target in table.items():
            self.by_first.setdefault(words[0], []).append((words, target))
        for lst in self.by_first.values():
            lst.sort(key=lambda x: -len(x[0]))
        self.single = [(w[0], t) for w, t in table.items() if len(w) == 1 and len(w[0]) >= 5]


_ALIASES = _Aliases()


class Detector:
    def __init__(self, dedupe_seconds: float = 120.0, context_seconds: float = 600.0, fuzzy: bool = True):
        self.dedupe_seconds = dedupe_seconds
        self.context_seconds = context_seconds
        self.fuzzy = fuzzy
        self._ctx_book: str | None = None
        self._ctx_chapter: int | None = None
        self._ctx_time: float = 0.0
        self._history: list[tuple[Reference, float]] = []

    # ------------------------------------------------------------------ public

    def feed(self, text: str, t: float | None = None) -> list[Detection]:
        """Analyse one transcribed segment; returns new detections (repeats are suppressed)."""
        now = _time.monotonic() if t is None else t
        toks = tokenize(text)
        found: list[Detection] = []
        i, floor = 0, 0
        while i < len(toks):
            result = self._at(toks, i, floor, now)
            if result is None:
                i += 1
                continue
            det, end = result
            floor = i = max(end, i + 1)
            if det is None:
                continue
            self._ctx_book, self._ctx_chapter = det.reference.book, (det.reference.end_chapter or det.reference.chapter)
            self._ctx_time = now
            det = self._dedupe(det, now)
            if det:
                found.append(det)
        return found

    def reset(self) -> None:
        self.__init__(self.dedupe_seconds, self.context_seconds, self.fuzzy)

    # ----------------------------------------------------------------- parsing

    def _at(self, toks, i, floor, now):
        """Try to read a reference starting at token i. Returns (Detection|None, end) or None."""
        match = self._book_at(toks, i, floor)
        if match:
            return self._after_book(toks, match, floor, now)
        if toks[i].text in KAPITEL or (toks[i].kind == "ord" and i + 1 < len(toks) and toks[i + 1].text in KAPITEL):
            if self._book_ahead(toks, i, 7):
                return None  # "Kapitel 13 im ersten Korintherbrief" – handled when the book is reached
            return self._context_chapter(toks, i, now)
        if toks[i].text in VERS or (toks[i].text == "ab" and i + 1 < len(toks) and toks[i + 1].text in VERS):
            return self._context_verse(toks, i, now)
        return None

    def _book_at(self, toks, i, floor) -> BookMatch | None:
        tok = toks[i]
        if tok.kind != "word":
            return None
        target, end, fuzzy = None, i, False
        for words, cand in _ALIASES.by_first.get(tok.text, ()):
            if tuple(t.text for t in toks[i:i + len(words)]) == words:
                target, end = cand, i + len(words)
                break
        if target is None and self.fuzzy and tok.text.endswith("a") and len(tok.text) >= 5:
            # spoken German "-er" sounds like "-a": "Philippa" → Philipper, "Hebräa" → Hebräer
            for words, cand in _ALIASES.by_first.get(tok.text[:-1] + "er", ()):
                if len(words) == 1:
                    target, end, fuzzy = cand, i + 1, True
                    break
        if target is None and self.fuzzy and len(tok.text) >= 5:
            limit = 1 if len(tok.text) < 8 else 2
            best = None
            for word, cand in _ALIASES.single:
                d = _levenshtein(tok.text, word, limit)
                if d <= limit and (best is None or d < best[0]):
                    best = (d, cand)
            if best:
                target, end, fuzzy = best[1], i + 1, True
        if target is None:
            return None
        start = i
        if isinstance(target, Family):
            number, start = self._ordinal_before(toks, i, floor)
            osis = target.members.get(number if number is not None else 0)
            if osis is None:
                return None
            return BookMatch(BY_OSIS[osis], start, end, fuzzy, target.common_word and number is None)
        return BookMatch(target, start, end, fuzzy, target.common_word)

    @staticmethod
    def _ordinal_before(toks, i, floor):
        if i - 1 >= floor and toks[i - 1].kind == "ord":
            return toks[i - 1].value, i - 1
        if i - 2 >= floor and toks[i - 1].text == "." and toks[i - 2].digits:
            return toks[i - 2].value, i - 2
        if i - 1 >= floor and toks[i - 1].digits and toks[i - 1].value <= 5:
            return toks[i - 1].value, i - 1
        return None, i

    def _book_ahead(self, toks, i, window) -> bool:
        for k in range(i + 1, min(len(toks), i + window)):
            if toks[k].kind == "word" and toks[k].text not in CONNECT and toks[k].text not in KAPITEL:
                return self._book_at(toks, k, i) is not None
        return False

    def _after_book(self, toks, m: BookMatch, floor, now):
        book = m.book
        n = len(toks)
        k, saw_kap, skipped = m.end, False, 0
        while k < n and skipped < 3 and toks[k].text in BEFORE_CHAPTER:
            saw_kap |= toks[k].text in KAPITEL
            k += 1
            skipped += 1

        chapter = None
        if k < n and toks[k].kind == "num":
            chapter, k = toks[k].value, k + 1
        elif k + 1 < n and toks[k].kind == "ord" and toks[k + 1].text in KAPITEL:
            chapter, k, saw_kap = toks[k].value, k + 2, True

        if chapter is None and book.osis == "Ps":
            # "der dreiundzwanzigste Psalm", "im 23. Psalm"
            if m.start - 1 >= floor and toks[m.start - 1].kind == "ord":
                chapter, m = toks[m.start - 1].value, dataclasses.replace(m, start=m.start - 1)
            elif m.start - 2 >= floor and toks[m.start - 1].text == "." and toks[m.start - 2].digits:
                chapter, m = toks[m.start - 2].value, dataclasses.replace(m, start=m.start - 2)
            if chapter is not None:
                saw_kap = True
                k = m.end

        if chapter is None:
            back = self._chapter_before(toks, m.start, floor)
            verses = self._verse_tail(toks, m.end, book, require_keyword=book.chapters > 1)
            if back:
                chapter = back
                saw_kap = True
                if verses:
                    vs, end_ch, end_v, k, info = verses
                    return self._make(toks, m, chapter, vs, end_ch, end_v, True, info, now, k), k
                return self._make(toks, m, chapter, (), None, None, True, {}, now, m.end), m.end
            if book.chapters == 1 and verses:   # "Judas Vers 3"
                vs, end_ch, end_v, k, info = verses
                return self._make(toks, m, 1, vs, end_ch, end_v, False, info, now, k), k
            self._mention(book, m.fuzzy, now)
            return None, m.end

        verses = self._verse_tail(toks, k, book, require_keyword=False, chapter=chapter)
        if verses:
            vs, end_ch, end_v, k, info = verses
        else:
            vs, end_ch, end_v, info = (), None, None, {}
        if not vs and k < n and toks[k].text in UNITS:
            return None, k
        if book.chapters == 1 and not vs and not saw_kap and chapter > 1:   # "Judas 3" = verse 3
            chapter, vs = 1, ((chapter, chapter),)
        if not 1 <= chapter <= book.chapters:
            return None, m.end
        return self._make(toks, m, chapter, vs, end_ch, end_v, saw_kap, info, now, k), k

    @staticmethod
    def _chapter_before(toks, start, floor):
        k, steps = start - 1, 0
        while k >= floor and steps < 4 and toks[k].text in CONNECT:
            k -= 1
            steps += 1
        if k - 1 >= floor and toks[k].kind == "num" and toks[k - 1].text in KAPITEL:
            return toks[k].value
        if k - 1 >= floor and toks[k].text in KAPITEL and toks[k - 1].kind == "ord":
            return toks[k - 1].value
        return None

    def _verse_tail(self, toks, k, book, require_keyword, chapter=None):
        """Read ", Vers 16 bis 18 und 20" starting at k. Returns (verses, end_ch, end_v, next_k, info) or None."""
        n = len(toks)
        info = {"sep": None, "keyword": False}
        if k < n and toks[k].text in SEP:
            info["sep"] = toks[k].text
            k += 1
        open_end = False
        if k < n and toks[k].text == "ab":
            open_end, k = True, k + 1
        if k < n and toks[k].text in {"die", "den", "dem"} and k + 1 < n and toks[k + 1].text in VERS:
            k += 1
        if k < n and toks[k].text in VERS:
            info["keyword"], k = True, k + 1
        if k < n and toks[k].text == "ab":
            open_end, k = True, k + 1
        if k >= n or toks[k].kind != "num":
            return None
        if require_keyword and not info["keyword"]:
            return None
        if not (info["keyword"] or open_end or info["sep"] in (",", ":") or (info["sep"] == "." and toks[k].digits)
                or (info["sep"] is None and chapter is not None)):
            return None
        if self._book_follows_number(toks, k):
            return None
        verses: list[list[int]] = []
        end_ch = end_v = None
        while True:
            start = toks[k].value
            end = start
            k += 1
            if k + 1 < n and toks[k].text in RANGE and toks[k + 1].kind == "num":
                end = toks[k + 1].value
                k += 2
                if (chapter is not None and k + 1 < n and toks[k].text in (",", ":") and toks[k + 1].kind == "num"
                        and chapter < end <= book.chapters and not verses):
                    end_ch, end_v = end, toks[k + 1].value
                    k += 2
                    end = start
            elif k < n and toks[k].text in FOLLOWING_ONE:
                end, k = start + 1, k + 1
            elif k < n and toks[k].text in FOLLOWING_ALL:
                end, k = OPEN, k + 1
            verses.append([start, end])
            if end_ch is not None:
                break
            if k + 1 < n and toks[k].text == "und":
                j = k + 1
                if toks[j].text in VERS:
                    j += 1
                if j < n and toks[j].kind == "num" and not self._book_follows_number(toks, j):
                    k = j
                    continue
            break
        if open_end and len(verses) == 1 and verses[0][1] == verses[0][0]:
            verses[0][1] = OPEN
        # validate and merge "16 und 17" -> 16-17
        merged: list[tuple[int, int]] = []
        for s, e in verses:
            if not 1 <= s <= MAX_VERSE or (e != OPEN and not s <= e <= MAX_VERSE):
                return None
            if merged and merged[-1][1] != OPEN and s == merged[-1][1] + 1:
                merged[-1] = (merged[-1][0], e)
            else:
                merged.append((s, e))
        if end_v is not None and not 1 <= end_v <= MAX_VERSE:
            return None
        return tuple(merged), end_ch, end_v, k, info

    def _book_follows_number(self, toks, k) -> bool:
        """True for "… und 1. Korinther": the number belongs to the next book."""
        j = k + 1
        if j < len(toks) and toks[j].text == ".":
            j += 1
        return j < len(toks) and toks[j].kind == "word" and self._book_at(toks, j, k) is not None \
            and isinstance(self._family_of(toks[j].text), Family)

    @staticmethod
    def _family_of(word):
        for words, target in _ALIASES.by_first.get(word, ()):
            return target
        return None

    # ----------------------------------------------------------------- context

    def _ctx_valid(self, now) -> bool:
        return self._ctx_book is not None and now - self._ctx_time <= self.context_seconds

    def _mention(self, book: Book, fuzzy: bool, now) -> None:
        """A book was named without numbers ("Wir lesen im Römerbrief.") – remember it for "Kapitel 8"."""
        if fuzzy:
            return
        if book.osis != self._ctx_book:
            self._ctx_book, self._ctx_chapter = book.osis, None
        self._ctx_time = now

    def _context_chapter(self, toks, i, now):
        n = len(toks)
        if toks[i].kind == "ord":
            chapter, k = toks[i].value, i + 2
        elif i + 1 < n and toks[i + 1].kind == "num":
            chapter, k = toks[i + 1].value, i + 2
        else:
            return None
        if not self._ctx_valid(now):
            return None, k
        if self._ctx_chapter is None and now - self._ctx_time > MENTION_CONTEXT_SECONDS:
            return None, k
        if k < n and toks[k].text in UNITS:
            return None, k
        book = BY_OSIS[self._ctx_book]
        if not 1 <= chapter <= book.chapters:
            # The chapter does not fit the context book (probably a misheard book name):
            # swallow a following "Vers 31" so it is not attached to the old context.
            tail = self._verse_tail(toks, k, book, require_keyword=True)
            return None, (tail[3] if tail else k)
        verses = self._verse_tail(toks, k, book, require_keyword=False, chapter=chapter)
        vs, end_ch, end_v, info = (), None, None, {}
        if verses:
            vs, end_ch, end_v, k, info = verses
        ref = Reference(book.osis, chapter, vs, end_ch, end_v)
        conf = (0.8 if vs else 0.65)
        return Detection(ref, conf, "context", _join(toks[i:k]), now), k

    def _context_verse(self, toks, i, now):
        if not self._ctx_valid(now) or self._ctx_chapter is None:
            return None
        book = BY_OSIS[self._ctx_book]
        verses = self._verse_tail(toks, i, book, require_keyword=True, chapter=self._ctx_chapter)
        if not verses:
            return None
        vs, end_ch, end_v, k, _info = verses
        ref = Reference(book.osis, self._ctx_chapter, vs, end_ch, end_v)
        conf = 0.85 if now - self._ctx_time <= 180 else 0.75
        return Detection(ref, conf, "context", _join(toks[i:k]), now), k

    # -------------------------------------------------------------- confidence

    def _make(self, toks, m: BookMatch, chapter, verses, end_ch, end_v, saw_kap, info, now, end) -> Detection:
        ref = Reference(m.book.osis, chapter, tuple(verses), end_ch, end_v)
        if verses:
            conf = 0.95
            if info.get("sep") == "." and not info.get("keyword"):
                conf -= 0.15
            if m.common and not (saw_kap or info.get("keyword") or info.get("sep")):
                conf -= 0.1
        else:
            conf = 0.9 if m.book.osis == "Ps" else 0.75
            if m.common and not saw_kap:
                conf -= 0.2
        if m.fuzzy:
            conf -= 0.15
        if saw_kap or info.get("keyword"):
            conf += 0.03
        conf = round(max(0.05, min(conf, 0.99)), 2)
        return Detection(ref, conf, "direct", _join(toks[m.start:max(end, m.end)]), now)

    def _dedupe(self, det: Detection, now) -> Detection | None:
        self._history = [(r, t) for r, t in self._history if now - t <= self.dedupe_seconds]
        for ref, _t in self._history:
            if ref.covers(det.reference):
                return None
        for ref, _t in reversed(self._history):
            if ref.book == det.reference.book and ref.chapter == det.reference.chapter and ref.whole_chapter:
                det.replaces = ref
                break
        self._history.append((det.reference, now))
        return det


def _join(toks) -> str:
    out = ""
    for t in toks:
        if t.kind == "punct" and t.text in ",.:;":
            out += t.text
        else:
            out += (" " if out else "") + t.text
    return out


def find_references(text: str) -> list[Reference]:
    """Convenience: all references in one piece of text (no context from earlier calls)."""
    return [d.reference for d in Detector(dedupe_seconds=0).feed(text, 0.0)]
