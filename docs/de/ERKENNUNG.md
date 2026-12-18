# Wie die Bibelstellen-Erkennung funktioniert

Die Spracherkennung (Whisper) liefert fortlaufend Text, z. B. „Paulus schreibt im Römerbrief,
Kapitel 8, die Verse 28 bis 30“. Die Erkennung sucht darin Bibelstellen.

## Was erkannt wird

**Bücher** – alle 66 Bücher, in den Formen, wie sie gesprochen werden:
- Namen und Kurzformen: „Johannes“, „Römer“, „Psalm“, „Apostelgeschichte“, „Offb“
- Briefe und Evangelien: „Römerbrief“, „Brief an die Römer“, „Brief des Paulus an die Römer“,
  „Johannesevangelium“, „Evangelium nach Matthäus“, „Offenbarung des Johannes“
- Nummerierte Bücher: „1. Korinther“, „erster Korintherbrief“, „der zweite Brief an die Korinther“,
  „im ersten Buch Mose“, „das fünfte Buch Mose“, „im dritten Johannesbrief“
- „Johannes“ ohne Nummer ist das Evangelium, „1. Johannes“ der Brief
- Andere Bezeichnungen: „Genesis“, „Exodus“, „Kohelet“, „Hoheslied“, „Ijob“ …

**Kapitel und Verse**
- „Johannes 3, 16“ · „3:16“ · „Kapitel 3, Vers 16“ · „im Kapitel 3“
- Bereiche: „Verse 16 bis 18“, „16–18“, „Vers 16 und 17“, „16 f“ (16–17), „16 ff“ bzw. „ab Vers 16“ (bis Kapitelende)
- Aufzählungen: „Vers 16 und 18“, „Verse 1 bis 3 und Vers 5“
- Über Kapitelgrenzen: „Johannes 3, 16 bis 4, 2“
- Kapitel vor dem Buch: „Kapitel 13 im ersten Korintherbrief“, „im dritten Kapitel des Johannesevangeliums“
- Ganze Kapitel: „Psalm 23“, „Römer 8“, auch mit Ordnungszahl: „der dreiundzwanzigste Psalm“, „im 23. Psalm“
- Bücher mit nur einem Kapitel: „Judas Vers 24“, „Judas 24“, „Philemon 6“
- Zahlwörter, falls die Spracherkennung sie ausschreibt: „Kapitel drei, Vers sechzehn“, „hundertneunzehn“

**Zusammenhang (Kontext)**
- Nach „Wir lesen Johannes 3“ bedeutet ein späteres „in Vers 16“ → Johannes 3,16
- Nach „Wir schlagen den Römerbrief auf“ bedeutet „Kapitel 8, Vers 28“ → Römer 8,28
  (auch wenn beides in verschiedenen Sätzen kommt)
- Der Zusammenhang gilt 10 Minuten; wird ein anderes Buch genannt, wechselt er

**Fehler der Spracherkennung** werden ausgeglichen:
- Ähnlich klingende Schreibweisen: „Kollosser“, „Lucas“, „Hebräa“, „Philippa“ (das gesprochene „-er“ klingt wie „-a“)
- Solche Treffer bekommen einen etwas niedrigeren Sicherheitswert

## Was absichtlich NICHT erkannt wird
- Buchname ohne Zahl: „Wie Johannes sagte …“
- Zahlen, die nicht direkt folgen: „Markus hat 2 Kinder“
- Zahlen mit Einheit: „Johannes kam 15 Minuten später“, „Mose führte das Volk 40 Jahre“
- Kapitel, die es nicht gibt: „Johannes 30“ (Johannes hat 21 Kapitel), „Psalm 151“
- Wiederholungen: Dieselbe Stelle wird innerhalb von 2 Minuten nur einmal gemeldet

## Der Sicherheitswert

Jede erkannte Stelle bekommt einen Wert zwischen 0 und 1:

| Fall | Wert (ungefähr) |
|---|---|
| Buch + Kapitel + Vers, Buchname eindeutig | 0,95–0,98 |
| „Psalm 23“ (Psalmen werden meist ganz gezeigt) | 0,90 |
| Vers aus dem Zusammenhang („in Vers 16“) | 0,85 |
| Ähnlich klingender Buchname („Philippa 4, 13“) | 0,80–0,83 |
| Nur Kapitel („Römer 8“) | 0,75 |
| Nur Kapitel bei Namen, die auch Vornamen/Wörter sind („Markus 4“, „Richter 5“) | 0,55 |

Geplant: Im Modus **„Direkt live“** werden nur Stellen ab **0,85** automatisch gezeigt (einstellbar).
Alle anderen erscheinen in der Vorschlagsliste zum Anklicken.

## An OpenLP

Die Stelle wird so geschickt, wie OpenLP sie versteht: `Johannes 3:16-18` (mit Doppelpunkt –
„3,16“ würde OpenLP als „Kapitel 3 und Kapitel 16“ lesen). Den Buchnamen passt die Anwendung an die
in OpenLP eingestellte Bibel an.

## Selbst ausprobieren

```
python -m bibleref "Wir lesen heute Johannes 3. Und in Vers 16 heißt es …"
```

Ohne Text liest das Programm zeilenweise von der Eingabe – jede Zeile zählt wie ein neuer Satz der Predigt.

## Grenzen (bekannt)
- Zurzeit nur deutsche Predigten (Englisch ist vorgesehen)
- Sehr ungewöhnliche Formulierungen („der Vers, der vor dem sechzehnten steht“) werden nicht verstanden
- Ob eine Versnummer in der gewählten Bibel existiert, prüft erst OpenLP (die Anwendung fragt vor dem Senden nach)
