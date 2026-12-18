# How Bible reference detection works

The speech recogniser (Whisper) continuously produces text such as "Paulus schreibt im Römerbrief,
Kapitel 8, die Verse 28 bis 30". The detector finds Bible references in it.

> The detector currently understands **German** sermons. Adding a language means adding book names,
> number words and keywords (see `src/bibleref/books.py` and `src/bibleref/numbers_de.py`).

## What is detected
- **All 66 books** in their spoken forms: names and abbreviations ("Johannes", "Römer", "Offb"),
  letter/gospel phrases ("Römerbrief", "Brief an die Römer", "Johannesevangelium",
  "Offenbarung des Johannes"), numbered books ("1. Korinther", "erster Korintherbrief",
  "im ersten Buch Mose"), alternative names ("Genesis", "Kohelet").
- **Chapters and verses:** "3, 16", "3:16", "Kapitel 3, Vers 16"; ranges ("16 bis 18", "16 f", "16 ff",
  "ab Vers 16"), lists ("16 und 18"), ranges across chapters ("3, 16 bis 4, 2"), chapter before book
  ("Kapitel 13 im ersten Korintherbrief"), whole chapters ("Psalm 23", also "der dreiundzwanzigste Psalm"), single-chapter books
  ("Judas 24"), and spelled-out numbers ("Kapitel drei, Vers sechzehn").
- **Context:** after "Johannes 3", a later "in Vers 16" means John 3:16; after the book is named,
  "Kapitel 8, Vers 28" in the next sentence uses that book. Context lasts 10 minutes.
- **Recognition errors:** similar spellings ("Kollosser", "Lucas") and the German "-er" pronounced as "-a"
  ("Philippa" → Philipper) are accepted with a lower confidence.

## What is deliberately NOT detected
- A book name without numbers ("Wie Johannes sagte …")
- Numbers that do not directly follow ("Markus hat 2 Kinder")
- Numbers with a unit ("15 Minuten", "40 Jahre")
- Chapters that do not exist ("Johannes 30", "Psalm 151")
- Repeats of the same reference within 2 minutes

## Confidence
Every detection has a confidence between 0 and 1 – about 0.95 for book + chapter + verse, 0.90 for a
whole psalm, 0.85 for a verse taken from context, 0.80 for a misheard book name, 0.75 for a whole chapter
and 0.55 for a whole chapter of a book whose name is also a first name or common word ("Markus 4").
The planned "direct live" mode only shows references with confidence ≥ 0.85 automatically (adjustable).

## Sent to OpenLP
References are sent the way OpenLP parses them, e.g. `Johannes 3:16-18` – OpenLP reads "3,16" as
chapters 3 and 16. The book name is adapted to the bible selected in OpenLP.

## Try it
```
python -m bibleref "Wir lesen heute Johannes 3. Und in Vers 16 heißt es …"
```
