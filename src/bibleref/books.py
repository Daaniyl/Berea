"""
The 66 books of the Protestant canon with everything the detector needs.

* ``chapters``  – number of chapters in German versification (Joel 4, Malachi 3).
* ``name_de`` / ``abbr_de`` – display names (Loccumer Richtlinien style abbreviations).
* ``openlp``    – spellings an OpenLP bible may use, most likely first. OpenLP matches
                  the *beginning* of the book name stored in the bible, so the right
                  spelling depends on the bible and is calibrated at runtime.
* ``spoken``    – how the book is said in a sermon (lower case, may be several words).

Numbered books (1./2. Korinther, 1.–5. Mose, …) are grouped in ``FAMILIES``: the number
("erste", "zweiten", "1.") is spoken separately before the name.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Book:
    osis: str
    chapters: int
    name_de: str
    abbr_de: str
    openlp: tuple[str, ...]
    spoken: tuple[str, ...] = ()
    common_word: bool = False  # also an ordinary word or first name ("Markus", "Richter")


@dataclass(frozen=True)
class Family:
    """Books that share a name and are told apart by a spoken number."""
    spoken: tuple[str, ...]
    members: dict = field(hash=False)  # ordinal -> osis; key 0 = book meant when no number is said
    common_word: bool = False


def _b(osis, chapters, name, abbr, openlp, spoken=(), common=False):
    return Book(osis, chapters, name, abbr, tuple(openlp), tuple(spoken), common)


BOOKS: tuple[Book, ...] = (
    _b("Gen", 50, "1. Mose", "1Mo", ["1. Mose", "1.Mose", "1 Mose", "Genesis", "1Mo", "Gen"], ["genesis"]),
    _b("Exod", 40, "2. Mose", "2Mo", ["2. Mose", "2.Mose", "2 Mose", "Exodus", "2Mo", "Ex"], ["exodus"]),
    _b("Lev", 27, "3. Mose", "3Mo", ["3. Mose", "3.Mose", "3 Mose", "Levitikus", "Leviticus", "3Mo", "Lev"],
       ["levitikus", "leviticus"]),
    _b("Num", 36, "4. Mose", "4Mo", ["4. Mose", "4.Mose", "4 Mose", "Numeri", "Numbers", "4Mo", "Num"], ["numeri"]),
    _b("Deut", 34, "5. Mose", "5Mo", ["5. Mose", "5.Mose", "5 Mose", "Deuteronomium", "Deuteronomy", "5Mo", "Dtn"],
       ["deuteronomium"]),
    _b("Josh", 24, "Josua", "Jos", ["Josua", "Joshua", "Jos"], ["josua", "buch josua"], True),
    _b("Judg", 21, "Richter", "Ri", ["Richter", "Judges", "Ri"], ["richter", "buch der richter"], True),
    _b("Ruth", 4, "Rut", "Rut", ["Rut", "Ruth"], ["rut", "ruth", "buch rut", "buch ruth"], True),
    _b("1Sam", 31, "1. Samuel", "1Sam", ["1. Samuel", "1.Samuel", "1 Samuel", "1Sam", "1Sa"]),
    _b("2Sam", 24, "2. Samuel", "2Sam", ["2. Samuel", "2.Samuel", "2 Samuel", "2Sam", "2Sa"]),
    _b("1Kgs", 22, "1. Könige", "1Kön", ["1. Könige", "1.Könige", "1 Könige", "1. Koenige", "1 Kings", "1Kön", "1Kö"]),
    _b("2Kgs", 25, "2. Könige", "2Kön", ["2. Könige", "2.Könige", "2 Könige", "2. Koenige", "2 Kings", "2Kön", "2Kö"]),
    _b("1Chr", 29, "1. Chronik", "1Chr", ["1. Chronik", "1.Chronik", "1 Chronik", "1 Chronicles", "1Chr"]),
    _b("2Chr", 36, "2. Chronik", "2Chr", ["2. Chronik", "2.Chronik", "2 Chronik", "2 Chronicles", "2Chr"]),
    _b("Ezra", 10, "Esra", "Esr", ["Esra", "Ezra", "Esr"], ["esra", "buch esra"]),
    _b("Neh", 13, "Nehemia", "Neh", ["Nehemia", "Nehemiah", "Neh"], ["nehemia", "buch nehemia"]),
    _b("Esth", 10, "Ester", "Est", ["Ester", "Esther", "Est"], ["ester", "esther", "buch ester", "buch esther"], True),
    _b("Job", 42, "Hiob", "Hi", ["Hiob", "Ijob", "Job", "Hi"], ["hiob", "ijob", "buch hiob"], True),
    _b("Ps", 150, "Psalm", "Ps", ["Psalm", "Psalmen", "Psalms", "Ps"], ["psalm", "psalmen", "psalms", "psalter"]),
    _b("Prov", 31, "Sprüche", "Spr", ["Sprüche", "Sprichwörter", "Sprueche", "Proverbs", "Spr"],
       ["sprüche", "sprueche", "sprüchen", "buch der sprüche", "sprüche salomos", "sprichwörter"], True),
    _b("Eccl", 12, "Prediger", "Pred", ["Prediger", "Kohelet", "Ecclesiastes", "Pred", "Koh"],
       ["prediger", "kohelet", "prediger salomo", "buch prediger", "buch kohelet"], True),
    _b("Song", 8, "Hohelied", "Hld", ["Hoheslied", "Hohelied", "Lied der Lieder", "Song of Solomon", "Hld"],
       ["hohelied", "hoheslied", "hohenlied", "hohe lied", "hohen lied", "lied der lieder"]),
    _b("Isa", 66, "Jesaja", "Jes", ["Jesaja", "Isaiah", "Jes"], ["jesaja", "isaias", "buch jesaja", "prophet jesaja"]),
    _b("Jer", 52, "Jeremia", "Jer", ["Jeremia", "Jeremiah", "Jer"], ["jeremia", "jeremias", "buch jeremia",
                                                                       "prophet jeremia"]),
    _b("Lam", 5, "Klagelieder", "Klgl", ["Klagelieder", "Lamentations", "Klgl"],
       ["klagelieder", "klageliedern", "klagelied", "klagelieder jeremias"], True),
    _b("Ezek", 48, "Hesekiel", "Hes", ["Hesekiel", "Ezechiel", "Ezekiel", "Hes", "Ez"],
       ["hesekiel", "ezechiel", "buch hesekiel", "prophet hesekiel"]),
    _b("Dan", 12, "Daniel", "Dan", ["Daniel", "Dan", "Da"], ["daniel", "buch daniel"], True),
    _b("Hos", 14, "Hosea", "Hos", ["Hosea", "Hos"], ["hosea", "prophet hosea"]),
    _b("Joel", 4, "Joel", "Joel", ["Joel"], ["joel", "prophet joel"], True),
    _b("Amos", 9, "Amos", "Am", ["Amos", "Am"], ["amos", "prophet amos"], True),
    _b("Obad", 1, "Obadja", "Obd", ["Obadja", "Obadiah", "Obd", "Ob"], ["obadja", "prophet obadja"]),
    _b("Jonah", 4, "Jona", "Jona", ["Jona", "Jonah", "Jon"], ["jona", "jonas", "buch jona", "prophet jona"], True),
    _b("Mic", 7, "Micha", "Mi", ["Micha", "Micah", "Mi"], ["micha", "prophet micha"], True),
    _b("Nah", 3, "Nahum", "Nah", ["Nahum", "Nah"], ["nahum", "prophet nahum"]),
    _b("Hab", 3, "Habakuk", "Hab", ["Habakuk", "Habakkuk", "Hab"], ["habakuk", "prophet habakuk"]),
    _b("Zeph", 3, "Zefanja", "Zef", ["Zefanja", "Zephanja", "Zefania", "Zephaniah", "Zef"],
       ["zefanja", "zephanja", "prophet zefanja"]),
    _b("Hag", 2, "Haggai", "Hag", ["Haggai", "Hag"], ["haggai", "prophet haggai"]),
    _b("Zech", 14, "Sacharja", "Sach", ["Sacharja", "Zechariah", "Sach"], ["sacharja", "prophet sacharja"]),
    _b("Mal", 3, "Maleachi", "Mal", ["Maleachi", "Malachi", "Mal"], ["maleachi", "prophet maleachi"]),
    _b("Matt", 28, "Matthäus", "Mt", ["Matthäus", "Matthaeus", "Matthew", "Mt"],
       ["matthäus", "matthaeus", "matthäusevangelium", "evangelium nach matthäus"]),
    _b("Mark", 16, "Markus", "Mk", ["Markus", "Mark", "Mk"],
       ["markus", "markusevangelium", "evangelium nach markus"], True),
    _b("Luke", 24, "Lukas", "Lk", ["Lukas", "Luke", "Lk"],
       ["lukas", "lukasevangelium", "evangelium nach lukas"], True),
    _b("John", 21, "Johannes", "Joh", ["Johannes", "John", "Joh"],
       ["johannesevangelium", "evangelium nach johannes"], True),
    _b("Acts", 28, "Apostelgeschichte", "Apg", ["Apostelgeschichte", "Acts", "Apg"],
       ["apostelgeschichte", "apg"]),
    _b("Rom", 16, "Römer", "Röm", ["Römer", "Roemer", "Romans", "Röm"],
       ["römer", "roemer", "römern", "römerbrief", "brief an die römer"]),
    _b("1Cor", 16, "1. Korinther", "1Kor", ["1. Korinther", "1.Korinther", "1 Korinther", "1 Corinthians", "1Kor"]),
    _b("2Cor", 13, "2. Korinther", "2Kor", ["2. Korinther", "2.Korinther", "2 Korinther", "2 Corinthians", "2Kor"]),
    _b("Gal", 6, "Galater", "Gal", ["Galater", "Galatians", "Gal"],
       ["galater", "galatern", "galaterbrief", "brief an die galater"]),
    _b("Eph", 6, "Epheser", "Eph", ["Epheser", "Ephesians", "Eph"],
       ["epheser", "ephesern", "epheserbrief", "brief an die epheser"]),
    _b("Phil", 4, "Philipper", "Phil", ["Philipper", "Philippians", "Phil"],
       ["philipper", "philippern", "philipperbrief", "brief an die philipper"]),
    _b("Col", 4, "Kolosser", "Kol", ["Kolosser", "Colossians", "Kol"],
       ["kolosser", "kolossern", "kolosserbrief", "brief an die kolosser"]),
    _b("1Thess", 5, "1. Thessalonicher", "1Thess",
       ["1. Thessalonicher", "1.Thessalonicher", "1 Thessalonicher", "1 Thessalonians", "1Thess"]),
    _b("2Thess", 3, "2. Thessalonicher", "2Thess",
       ["2. Thessalonicher", "2.Thessalonicher", "2 Thessalonicher", "2 Thessalonians", "2Thess"]),
    _b("1Tim", 6, "1. Timotheus", "1Tim", ["1. Timotheus", "1.Timotheus", "1 Timotheus", "1 Timothy", "1Tim"]),
    _b("2Tim", 4, "2. Timotheus", "2Tim", ["2. Timotheus", "2.Timotheus", "2 Timotheus", "2 Timothy", "2Tim"]),
    _b("Titus", 3, "Titus", "Tit", ["Titus", "Tit"], ["titus", "titusbrief", "brief an titus"], True),
    _b("Phlm", 1, "Philemon", "Phlm", ["Philemon", "Phlm"], ["philemon", "philemonbrief", "brief an philemon"]),
    _b("Heb", 13, "Hebräer", "Hebr", ["Hebräer", "Hebraeer", "Hebrews", "Hebr"],
       ["hebräer", "hebraeer", "hebräern", "hebräerbrief", "brief an die hebräer"]),
    _b("Jas", 5, "Jakobus", "Jak", ["Jakobus", "James", "Jak"], ["jakobus", "jakobusbrief", "brief des jakobus"], True),
    _b("1Pet", 5, "1. Petrus", "1Petr", ["1. Petrus", "1.Petrus", "1 Petrus", "1 Peter", "1Petr"]),
    _b("2Pet", 3, "2. Petrus", "2Petr", ["2. Petrus", "2.Petrus", "2 Petrus", "2 Peter", "2Petr"]),
    _b("1John", 5, "1. Johannes", "1Joh", ["1. Johannes", "1.Johannes", "1 Johannes", "1 John", "1Joh"]),
    _b("2John", 1, "2. Johannes", "2Joh", ["2. Johannes", "2.Johannes", "2 Johannes", "2 John", "2Joh"]),
    _b("3John", 1, "3. Johannes", "3Joh", ["3. Johannes", "3.Johannes", "3 Johannes", "3 John", "3Joh"]),
    _b("Jude", 1, "Judas", "Jud", ["Judas", "Jude", "Jud"], ["judas", "judasbrief", "brief des judas"], True),
    _b("Rev", 22, "Offenbarung", "Offb", ["Offenbarung", "Revelation", "Offb"],
       ["offenbarung", "offenbarung des johannes", "johannesoffenbarung", "apokalypse"], True),
)

FAMILIES: tuple[Family, ...] = (
    Family(("mose", "moses", "buch mose", "buch moses", "mosebuch"),
           {1: "Gen", 2: "Exod", 3: "Lev", 4: "Num", 5: "Deut"}, True),
    Family(("samuel", "samuelbuch", "buch samuel"), {1: "1Sam", 2: "2Sam"}, True),
    Family(("könige", "koenige", "königen", "buch der könige", "buch könige"), {1: "1Kgs", 2: "2Kgs"}, True),
    Family(("chronik", "chroniken", "buch der chronik", "chronikbuch"), {1: "1Chr", 2: "2Chr"}, True),
    Family(("korinther", "korinthern", "korintherbrief", "brief an die korinther"), {1: "1Cor", 2: "2Cor"}),
    Family(("thessalonicher", "thessalonichern", "thessalonicherbrief", "brief an die thessalonicher"),
           {1: "1Thess", 2: "2Thess"}),
    Family(("timotheus", "timotheusbrief", "brief an timotheus"), {1: "1Tim", 2: "2Tim"}, True),
    Family(("petrus", "petrusbrief", "brief des petrus"), {1: "1Pet", 2: "2Pet"}, True),
    # "Johannes" without a number is the gospel, with a number one of the letters.
    Family(("johannes",), {0: "John", 1: "1John", 2: "2John", 3: "3John"}, True),
    Family(("johannesbrief", "brief des johannes"), {1: "1John", 2: "2John", 3: "3John"}),
)

BY_OSIS: dict[str, Book] = {b.osis: b for b in BOOKS}
ORDER: dict[str, int] = {b.osis: i for i, b in enumerate(BOOKS)}

assert len(BOOKS) == 66


def _variants(alias: str) -> set[str]:
    """Add genitive endings and the "Brief des Paulus an …" forms."""
    out = {alias}
    if alias.endswith("brief"):
        out |= {alias + "es", alias + "s"}
    if alias.endswith("evangelium"):
        out.add(alias + "s")
    if alias.startswith("brief an "):
        rest = alias[len("brief "):]
        out |= {f"brief des paulus {rest}", f"briefes an {rest[3:]}", f"briefs an {rest[3:]}",
                f"paulusbrief {rest}"}
    # Whisper sometimes writes multi-word names as one word ("Buchmose").
    out |= {v.replace(" ", "") for v in out if " " in v}
    return out


def spoken_aliases() -> dict[tuple[str, ...], object]:
    """Map of spoken word sequence -> Book or Family."""
    table: dict[tuple[str, ...], object] = {}
    for book in BOOKS:
        for alias in book.spoken:
            for v in _variants(alias):
                table[tuple(v.split())] = book
    for fam in FAMILIES:
        for alias in fam.spoken:
            for v in _variants(alias):
                table[tuple(v.split())] = fam
    return table
