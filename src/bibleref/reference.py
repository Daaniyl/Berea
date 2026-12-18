"""A detected Bible reference and how to write it for OpenLP and for people."""

from dataclasses import dataclass

from .books import BY_OSIS

OPEN = -1  # "bis Kapitelende" – OpenLP understands "3:16-"


@dataclass(frozen=True)
class Reference:
    book: str                                   # OSIS id, e.g. "John"
    chapter: int
    verses: tuple[tuple[int, int], ...] = ()    # ((16, 18), (20, 20)); empty = whole chapter; end OPEN = to chapter end
    end_chapter: int | None = None              # for ranges across chapters: "3:16-4:2"
    end_verse: int | None = None

    @property
    def whole_chapter(self) -> bool:
        return not self.verses

    def to_openlp(self, book_name: str | None = None) -> str:
        """OpenLP search text, e.g. "Johannes 3:16-18,20". OpenLP needs ':' – "3,16" would mean chapters 3 and 16."""
        name = book_name or BY_OSIS[self.book].name_de
        if not self.verses:
            return f"{name} {self.chapter}"
        if self.end_chapter is not None:
            start = self.verses[0][0]
            return f"{name} {self.chapter}:{start}-{self.end_chapter}:{self.end_verse}"
        parts = []
        for start, end in self.verses:
            if end == OPEN:
                parts.append(f"{start}-")
            elif end == start:
                parts.append(str(start))
            else:
                parts.append(f"{start}-{end}")
        return f"{name} {self.chapter}:{','.join(parts)}"

    def display(self) -> str:
        """German style for people: "Joh 3,16–18.20", "Ps 23", "Joh 3,16–4,2"."""
        book = BY_OSIS[self.book]
        if not self.verses:
            return f"{book.abbr_de} {self.chapter}"
        if self.end_chapter is not None:
            return f"{book.abbr_de} {self.chapter},{self.verses[0][0]}–{self.end_chapter},{self.end_verse}"
        parts = []
        for start, end in self.verses:
            if end == OPEN:
                parts.append(f"{start}ff")
            elif end == start:
                parts.append(str(start))
            else:
                parts.append(f"{start}–{end}")
        return f"{book.abbr_de} {self.chapter},{'.'.join(parts)}"

    def covers(self, other: "Reference") -> bool:
        """True if ``other`` is the same chapter and adds no verses (used to suppress repeats)."""
        if other.book != self.book or other.chapter != self.chapter or self.end_chapter or other.end_chapter:
            return False
        if self.whole_chapter:
            return other.whole_chapter
        if other.whole_chapter:
            return False
        for s, e in other.verses:
            if not any(a <= s and (b == OPEN or (e != OPEN and e <= b)) for a, b in self.verses):
                return False
        return True

    def __str__(self) -> str:
        return self.display()
