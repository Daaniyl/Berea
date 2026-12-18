# OpenLP Speech-to-Text – Bibelstellen-Erkennung für OpenLP

*[English version below](#english)*

> **Status: in Entwicklung** – Phase 5 von 6 ist fertig: Es gibt Installer und portable Versionen für Windows, macOS und Linux ([Installation](docs/de/INSTALLATION.md)). Als Nächstes folgen der Test in einer Gemeinde und Version 1.0.
> Eine installierbare Anwendung gibt es noch nicht. Fortschritt: [docs/PLANUNG.md](docs/PLANUNG.md)

## Worum geht es?

Viele Prediger schicken ihr Skript nicht vorab. Das Technik-Team muss dann während der Predigt
die genannten Bibelstellen in OpenLP suchen – das dauert oft zu lange.

Diese Anwendung hört über das Mischpult mit (z. B. Behringer X32 per Line-In), wandelt die Predigt
**offline auf dem eigenen Rechner** in Text um, erkennt darin Bibelstellen und gibt sie an OpenLP weiter:
zur **Prüfung** durch den Techniker oder **direkt live**.

- Läuft auf Windows, macOS und Linux – überall, wo OpenLP läuft
- Keine Cloud, keine Kosten, keine Audiospeicherung (Datenschutz)
- Für alle Gemeinden frei verfügbar

![Hauptfenster](docs/bilder/hauptfenster.png)

## Was die Erkennung schon kann

Sie versteht, wie Prediger Stellen tatsächlich aussprechen:

| Gesagt | Erkannt | An OpenLP |
|---|---|---|
| „Johannes Kapitel 3, Vers 16“ | Joh 3,16 | `Johannes 3:16` |
| „im Römerbrief, Kapitel 8, die Verse 28 bis 30“ | Röm 8,28–30 | `Römer 8:28-30` |
| „im ersten Korintherbrief, Kapitel 13“ … „und in Vers 7“ | 1Kor 13 … 1Kor 13,7 | `1. Korinther 13:7` |
| „Kapitel 13 im ersten Korintherbrief, Vers 4“ | 1Kor 13,4 | `1. Korinther 13:4` |
| „im ersten Buch Mose, Kapitel 1, Vers 1“ | 1Mo 1,1 | `1. Mose 1:1` |
| „Johannes 3 ab Vers 16“ | Joh 3,16ff | `Johannes 3:16-` |
| „Psalm 23“ | Ps 23 | `Psalm 23` |
| „Philippa 4, 13“ (Fehler der Spracherkennung) | Phil 4,13 | `Philipper 4:13` |

Nicht erkannt werden absichtlich Sätze wie „Wie Johannes sagte …“, „Markus hat 2 Kinder“ oder
„Johannes kam 15 Minuten später“. Jede Erkennung hat einen **Sicherheitswert**; im Modus „Direkt live“
werden nur sehr sichere Stellen automatisch gezeigt.

Mehr dazu: [docs/de/ERKENNUNG.md](docs/de/ERKENNUNG.md)

## Herunterladen

Installer und portable Versionen: [Installation](docs/de/INSTALLATION.md).
Bis zur ersten offiziellen Version gibt es Testpakete unter *Actions → Pakete*.

## Ausprobieren (für Technik-Interessierte)

Voraussetzung: Python 3.10 oder neuer. Die Oberfläche starten:

```
python -m pip install -e ".[live,gui]"
python -m bibleref.gui
```

Bedienung: [docs/de/BEDIENUNG.md](docs/de/BEDIENUNG.md). Für Technik-Interessierte gibt es auch die Kommandozeile:

```
python -m pip install -e .
python -m bibleref "Wir lesen heute aus dem Römerbrief, Kapitel 8, die Verse 28 bis 30"
```

Live vom Mischpult oder mit einer Aufnahme testen (Spracherkennung offline):

```
python -m pip install -e ".[live]"
python -m bibleref geraete
python -m bibleref live --geraet 3 --kanal 1
python -m bibleref datei predigt.mp3
```

Anleitung inklusive X32-Einstellungen: [docs/de/AUDIO.md](docs/de/AUDIO.md)

Mit OpenLP verbinden – erst nur Vorschläge, dann auf Wunsch automatisch live:

```
python -m bibleref openlp
python -m bibleref live --geraet 3 --kanal 1 --openlp --modus pruefen
python -m bibleref live --geraet 3 --kanal 1 --openlp --modus live
```

Anleitung: [docs/de/OPENLP.md](docs/de/OPENLP.md)

Prüfwerkzeuge für eure OpenLP-Installation und eure Audiotechnik: [werkzeuge/LIESMICH.md](werkzeuge/LIESMICH.md)

## Dokumentation

- [Installation](docs/de/INSTALLATION.md) · [Bedienung](docs/de/BEDIENUNG.md) · [Planung](docs/PLANUNG.md) · [Ergebnisse Phase 0](docs/PHASE0-ERGEBNISSE.md) · [Bibelstellen-Erkennung](docs/de/ERKENNUNG.md) · [Audio & Spracherkennung](docs/de/AUDIO.md) · [OpenLP-Anbindung](docs/de/OPENLP.md)

---

## English

**Bible reference detection for OpenLP.** Many preachers do not send their notes in advance, so the
media team has to look up every Bible reference in OpenLP during the sermon. This application listens
to the sermon through the mixing desk, transcribes it **offline on your own computer**, detects Bible
references and hands them to OpenLP – either as suggestions for the operator to confirm or directly live.

> **Status: in development** – phase 5 of 6 is done: installers and portable versions for Windows, macOS and Linux ([installation](docs/en/INSTALLATION.md)).

- Runs on Windows, macOS and Linux – wherever OpenLP runs
- No cloud, no costs, no audio is stored
- Free for every church to use

**Languages:** the detection currently understands **German** sermons (book names, spoken numbers,
"Kapitel"/"Vers"). The design allows adding further languages (English is planned).

**Try it:** `python -m pip install -e ".[live,gui]"`, then `python -m bibleref.gui`. Guide: [docs/en/USAGE.md](docs/en/USAGE.md)

Details: [docs/en/RECOGNITION.md](docs/en/RECOGNITION.md) · Audio & X32 setup: [docs/en/AUDIO.md](docs/en/AUDIO.md) · OpenLP: [docs/en/OPENLP.md](docs/en/OPENLP.md) · Test tools: [werkzeuge/LIESMICH.md](werkzeuge/LIESMICH.md)
