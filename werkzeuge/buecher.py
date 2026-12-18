"""
Liste der 66 Bücher der Bibel (protestantischer Kanon) mit Schreibweisen,
die in OpenLP-Bibeln vorkommen können.

Jede Bibel in OpenLP hat ihre eigenen Buchnamen (z. B. „1. Mose“ in Luther,
„Genesis“ in anderen Übersetzungen). OpenLP sucht den Buchnamen als Anfang des
gespeicherten Namens. Deshalb probieren wir mehrere Schreibweisen aus und merken
uns, welche bei der eingestellten Bibel funktioniert.

Reihenfolge der Kandidaten: die wahrscheinlichste Schreibweise zuerst.
"""

# (OSIS-Kennung, Kapitelanzahl, [Schreibweisen für OpenLP])
BUECHER = [
    ("Gen", 50, ["1. Mose", "1.Mose", "1 Mose", "Genesis", "1Mo", "Gen"]),
    ("Exod", 40, ["2. Mose", "2.Mose", "2 Mose", "Exodus", "2Mo", "Ex"]),
    ("Lev", 27, ["3. Mose", "3.Mose", "3 Mose", "Levitikus", "Leviticus", "3Mo", "Lev"]),
    ("Num", 36, ["4. Mose", "4.Mose", "4 Mose", "Numeri", "Numbers", "4Mo", "Num"]),
    ("Deut", 34, ["5. Mose", "5.Mose", "5 Mose", "Deuteronomium", "Deuteronomy", "5Mo", "Dtn", "Deut"]),
    ("Josh", 24, ["Josua", "Joshua", "Jos"]),
    ("Judg", 21, ["Richter", "Judges", "Ri"]),
    ("Ruth", 4, ["Rut", "Ruth"]),
    ("1Sam", 31, ["1. Samuel", "1.Samuel", "1 Samuel", "1Sam", "1Sa"]),
    ("2Sam", 24, ["2. Samuel", "2.Samuel", "2 Samuel", "2Sam", "2Sa"]),
    ("1Kgs", 22, ["1. Könige", "1.Könige", "1 Könige", "1. Koenige", "1 Kings", "1Kön", "1Kö"]),
    ("2Kgs", 25, ["2. Könige", "2.Könige", "2 Könige", "2. Koenige", "2 Kings", "2Kön", "2Kö"]),
    ("1Chr", 29, ["1. Chronik", "1.Chronik", "1 Chronik", "1 Chronicles", "1Chr"]),
    ("2Chr", 36, ["2. Chronik", "2.Chronik", "2 Chronik", "2 Chronicles", "2Chr"]),
    ("Ezra", 10, ["Esra", "Ezra", "Esr"]),
    ("Neh", 13, ["Nehemia", "Nehemiah", "Neh"]),
    ("Esth", 10, ["Ester", "Esther", "Est"]),
    ("Job", 42, ["Hiob", "Ijob", "Job", "Hi"]),
    ("Ps", 150, ["Psalm", "Psalmen", "Psalms", "Ps"]),
    ("Prov", 31, ["Sprüche", "Sprichwörter", "Sprueche", "Proverbs", "Spr"]),
    ("Eccl", 12, ["Prediger", "Kohelet", "Ecclesiastes", "Pred", "Koh"]),
    ("Song", 8, ["Hoheslied", "Hohelied", "Lied der Lieder", "Song of Solomon", "Hld"]),
    ("Isa", 66, ["Jesaja", "Isaiah", "Jes"]),
    ("Jer", 52, ["Jeremia", "Jeremiah", "Jer"]),
    ("Lam", 5, ["Klagelieder", "Lamentations", "Klgl"]),
    ("Ezek", 48, ["Hesekiel", "Ezechiel", "Ezekiel", "Hes", "Ez"]),
    ("Dan", 12, ["Daniel", "Dan", "Da"]),
    ("Hos", 14, ["Hosea", "Hos"]),
    ("Joel", 4, ["Joel"]),  # deutsche Zählung: 4 Kapitel (englisch: 3)
    ("Amos", 9, ["Amos", "Am"]),
    ("Obad", 1, ["Obadja", "Obadiah", "Obd", "Ob"]),
    ("Jonah", 4, ["Jona", "Jonah", "Jon"]),
    ("Mic", 7, ["Micha", "Micah", "Mi"]),
    ("Nah", 3, ["Nahum", "Nah"]),
    ("Hab", 3, ["Habakuk", "Habakkuk", "Hab"]),
    ("Zeph", 3, ["Zefanja", "Zephanja", "Zefania", "Zephaniah", "Zef"]),
    ("Hag", 2, ["Haggai", "Hag"]),
    ("Zech", 14, ["Sacharja", "Zechariah", "Sach"]),
    ("Mal", 3, ["Maleachi", "Malachi", "Mal"]),  # deutsche Zählung: 3 Kapitel (englisch: 4)
    ("Matt", 28, ["Matthäus", "Matthaeus", "Matthew", "Mt"]),
    ("Mark", 16, ["Markus", "Mark", "Mk"]),
    ("Luke", 24, ["Lukas", "Luke", "Lk"]),
    ("John", 21, ["Johannes", "John", "Joh"]),
    ("Acts", 28, ["Apostelgeschichte", "Acts", "Apg"]),
    ("Rom", 16, ["Römer", "Roemer", "Romans", "Röm"]),
    ("1Cor", 16, ["1. Korinther", "1.Korinther", "1 Korinther", "1 Corinthians", "1Kor"]),
    ("2Cor", 13, ["2. Korinther", "2.Korinther", "2 Korinther", "2 Corinthians", "2Kor"]),
    ("Gal", 6, ["Galater", "Galatians", "Gal"]),
    ("Eph", 6, ["Epheser", "Ephesians", "Eph"]),
    ("Phil", 4, ["Philipper", "Philippians", "Phil"]),
    ("Col", 4, ["Kolosser", "Colossians", "Kol"]),
    ("1Thess", 5, ["1. Thessalonicher", "1.Thessalonicher", "1 Thessalonicher", "1 Thessalonians", "1Thess"]),
    ("2Thess", 3, ["2. Thessalonicher", "2.Thessalonicher", "2 Thessalonicher", "2 Thessalonians", "2Thess"]),
    ("1Tim", 6, ["1. Timotheus", "1.Timotheus", "1 Timotheus", "1 Timothy", "1Tim"]),
    ("2Tim", 4, ["2. Timotheus", "2.Timotheus", "2 Timotheus", "2 Timothy", "2Tim"]),
    ("Titus", 3, ["Titus", "Tit"]),
    ("Phlm", 1, ["Philemon", "Phlm"]),
    ("Heb", 13, ["Hebräer", "Hebraeer", "Hebrews", "Hebr"]),
    ("Jas", 5, ["Jakobus", "James", "Jak"]),
    ("1Pet", 5, ["1. Petrus", "1.Petrus", "1 Petrus", "1 Peter", "1Petr"]),
    ("2Pet", 3, ["2. Petrus", "2.Petrus", "2 Petrus", "2 Peter", "2Petr"]),
    ("1John", 5, ["1. Johannes", "1.Johannes", "1 Johannes", "1 John", "1Joh"]),
    ("2John", 1, ["2. Johannes", "2.Johannes", "2 Johannes", "2 John", "2Joh"]),
    ("3John", 1, ["3. Johannes", "3.Johannes", "3 Johannes", "3 John", "3Joh"]),
    ("Jude", 1, ["Judas", "Jude", "Jud"]),
    ("Rev", 22, ["Offenbarung", "Revelation", "Offb"]),
]

assert len(BUECHER) == 66
