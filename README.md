# Berea – Bibelstellen für OpenLP

*[English version below](#english)*

> **Status: Beta (Version 0.9)** – alle Funktionen sind fertig und automatisch getestet.
> Jetzt folgt der Test in echten Gottesdiensten ([Testplan](docs/de/TESTPLAN.md)), danach Version 1.0.

## Worum geht es?

Viele Prediger schicken ihr Skript nicht vorab. Das Technik-Team muss dann während der Predigt
die genannten Bibelstellen in OpenLP suchen. Das dauert oft zu lange.

Dieses Programm hört über das Mischpult mit (z. B. Behringer X32 per Line-In). Es wandelt die Predigt
**offline auf dem eigenen Rechner** in Text um, erkennt darin Bibelstellen und gibt sie an OpenLP weiter:
zur **Prüfung** durch die Person an der Technik oder **direkt live**.

- Läuft auf Windows, macOS und Linux, also überall, wo OpenLP läuft
- Installer und **portable Version** (USB-Stick)
- Keine Cloud, keine Kosten, keine Tonaufnahme (Datenschutz)
- Oberfläche auf Deutsch und Englisch
- Für alle Gemeinden frei verfügbar

![Hauptfenster](docs/bilder/hauptfenster.png)

<details><summary>Dunkelmodus</summary>

![Hauptfenster im Dunkelmodus](docs/bilder/hauptfenster-dunkel.png)

</details>

## Was die Erkennung kann

Sie versteht, wie Prediger Stellen tatsächlich aussprechen:

| Gesagt | Erkannt | An OpenLP |
|---|---|---|
| „Johannes Kapitel 3, Vers 16“ | Joh 3,16 | `Johannes 3:16` |
| „im Römerbrief, Kapitel 8, die Verse 28 bis 30“ | Röm 8,28–30 | `Römer 8:28-30` |
| „im ersten Korintherbrief, Kapitel 13“ … „und in Vers 7“ | 1Kor 13 … 1Kor 13,7 | `1. Korinther 13:7` |
| „Kapitel 13 im ersten Korintherbrief, Vers 4“ | 1Kor 13,4 | `1. Korinther 13:4` |
| „im ersten Buch Mose, Kapitel 1, Vers 1“ | 1Mo 1,1 | `1. Mose 1:1` |
| „Johannes 3 ab Vers 16“ | Joh 3,16ff | `Johannes 3:16-` |
| „der dreiundzwanzigste Psalm“ | Ps 23 | `Psalm 23` |
| „Philippa 4, 13“ (Hörfehler der Spracherkennung) | Phil 4,13 | `Philipper 4:13` |

Absichtlich **nicht** erkannt werden Sätze wie „Wie Johannes sagte …“, „Markus hat 2 Kinder“ oder
„Johannes kam 15 Minuten später“. Jede Erkennung hat einen **Sicherheitswert**. Im Modus „Direkt live“
gehen nur sehr sichere Stellen automatisch auf die Leinwand, und jede Stelle wird vorher in der Bibel
nachgeschlagen. Mehr dazu: [Bibelstellen-Erkennung](docs/de/ERKENNUNG.md)

## Anleitungen

| | |
|---|---|
| [Installation](docs/de/INSTALLATION.md) | Download, Windows/macOS/Linux, portable Version, erster Start |
| [Audio & X32](docs/de/AUDIO.md) | Mischpult einrichten, Kanalwahl, welches Sprachmodell für welchen Rechner |
| [OpenLP-Anbindung](docs/de/OPENLP.md) | Fernsteuerung in OpenLP aktivieren, Modi Prüfen und Direkt live |
| [Bedienung](docs/de/BEDIENUNG.md) | Hauptfenster, Tastenkürzel (F9, Esc), Liste speichern |
| [Testplan](docs/de/TESTPLAN.md) | So testet ihr das Programm in eurem Gottesdienst |
| [Änderungen](AENDERUNGEN.md) | Was sich in welcher Version geändert hat |

Fehler und Wünsche bitte auf GitHub unter **Issues** melden.

## Für Entwickler

Voraussetzung ist Python 3.10 oder neuer.

```
python -m pip install -e ".[live,gui,dev]"
python -m bibleref.gui                # Oberfläche
python -m bibleref "Römer 8, Verse 28 bis 30"   # nur Erkennung, Kommandozeile
python -m pytest                      # automatische Tests
python packaging/build.py --pruefen   # Paket für dieses System bauen
python packaging/make_icon.py bild.png # eigenes Icon übernehmen (quadratisch, z. B. 1024 px)
```

Die Kommandozeile (`python -m bibleref live|datei|openlp …`) ist in [Audio](docs/de/AUDIO.md) und
[OpenLP](docs/de/OPENLP.md) beschrieben. Prüfwerkzeuge: [werkzeuge/LIESMICH.md](werkzeuge/LIESMICH.md).
Planung und Hintergründe: [PLANUNG.md](docs/PLANUNG.md), [Ergebnisse Phase 0](docs/PHASE0-ERGEBNISSE.md).

## Name

**Berea** erinnert an die Christen in Beröa, die „täglich in der Schrift forschten, ob sich’s so verhielte“
(Apostelgeschichte 17,11). Genau dabei hilft das Programm: Die genannte Stelle steht sofort auf der Leinwand.

## Entstehung

Dieses Programm wurde mit **Claude** (Anthropic) programmiert. Den Anstoß gab eine Gemeinde, deren
Technik-Team die Bibelstellen bisher während der Predigt von Hand suchen musste.

Es nutzt [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (Spracherkennung,
Whisper-Modelle von OpenAI), [Silero VAD](https://github.com/snakers4/silero-vad),
[Qt for Python](https://www.qt.io/qt-for-python) und die Fernsteuerung von [OpenLP](https://openlp.org).

**Lizenz:** [GNU GPL Version 3](LICENSE) oder neuer, wie OpenLP. Das Programm darf frei genutzt,
weitergegeben und verändert werden. Veränderte Fassungen müssen unter derselben Lizenz frei bleiben.
Es gibt keine Gewährleistung.

---

## English

**Berea – Bible references for OpenLP.** The name recalls the Bereans, who "examined the Scriptures
every day to see if these things were so" (Acts 17:11). Many preachers do not send their notes in advance, so the media team
has to look up every Bible reference in OpenLP during the sermon. This program listens to the sermon
through the mixing desk, transcribes it **offline on your own computer**, detects Bible references and
hands them to OpenLP, either as suggestions for the operator to confirm or directly live.

> **Status: beta (version 0.9)** – all features are done and tested automatically. Next: testing in real
> services ([test plan](docs/en/TEST-PLAN.md)), then version 1.0.

- Windows, macOS and Linux, wherever OpenLP runs. Installer and **portable version**
- No cloud, no costs, no audio is stored
- Interface in German and English. Free for every church

**Languages:** the detection currently understands **German** sermons (book names, spoken numbers,
"Kapitel"/"Vers"). The design allows adding further languages.

**Guides:** [Installation](docs/en/INSTALLATION.md) · [Audio & X32](docs/en/AUDIO.md) ·
[OpenLP](docs/en/OPENLP.md) · [Usage](docs/en/USAGE.md) · [Test plan](docs/en/TEST-PLAN.md) ·
[Detection](docs/en/RECOGNITION.md)

**Credits:** this program was written with **Claude** (Anthropic). It builds on faster-whisper,
Silero VAD, Qt for Python and OpenLP's remote API. **License:** [GNU GPL version 3](LICENSE) or later, like OpenLP.
You may use, share and change it freely; changed versions must stay free under the same license.
There is no warranty.
