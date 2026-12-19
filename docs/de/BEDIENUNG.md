# Bedienung

*English: [../en/USAGE.md](../en/USAGE.md)*

![Hauptfenster](../bilder/hauptfenster.png)

![Hauptfenster im Dunkelmodus](../bilder/hauptfenster-dunkel.png)

## Starten

Installation siehe [Installation](INSTALLATION.md). Danach **Berea** aus dem Startmenü, dem
Programme-Ordner bzw. dem entpackten Ordner starten.

## Das Fenster auf einen Blick

| Bereich | Inhalt |
|---|---|
| **Oben** | **Start/Stopp**, Umschalter **Prüfen / Direkt live**, **Automatik aus** (Not-Aus), Pegel, Verbindung zu OpenLP (grüner oder roter Punkt), **Hell/Dunkel**, ⚙ Einstellungen |
| **Links** | Liste der erkannten Stellen (neueste oben) und darunter die **Mitschrift**. Erkannte Stellen sind in der Mitschrift golden markiert |
| **Rechts oben – Jetzt auf der Leinwand** | Was Berea gerade in OpenLP live geschaltet hat, mit grünem Rahmen |
| **Rechts – Bereit** | Die nächste erkannte Stelle mit Bibeltext (gold gestrichelt). Darunter **Live zeigen (F9)** und **Verwerfen** |
| **Unten** | Audioeingang, Verzögerung, **Rechnet auf** Prozessor oder Grafikkarte ([Installation](INSTALLATION.md#grafikkarte-windows-schneller)), Bibel in OpenLP, **OpenLP neu verbinden**, Versionsnummer (klein, ganz rechts) |

## Erste Einrichtung

**Einstellungen …** öffnen:

| Reiter | Was einstellen |
|---|---|
| Audio | Audioeingang und Kanal, z. B. „Line-In, Kanal 1 (links)“ oder ein X-USB-Kanal. Siehe [Audio & X32](AUDIO.md) |
| Spracherkennung | Modell: `large-v3-turbo` (beste Erkennung) oder `small` für schwache Rechner |
| OpenLP | Adresse (gleicher Rechner: `127.0.0.1`), Port 4316, ggf. Benutzer und Passwort. Mit **Verbindung testen** prüfen. Die Bibel wählt ihr in OpenLP, Berea zeigt an, welche gewählt ist. **Online-Bibel** (z. B. BibleServer): Häkchen setzen, siehe [Online-Bibeln](OPENLP.md#online-bibeln-bibleserver-biblegateway-crosswalk). Siehe [OpenLP-Anbindung](OPENLP.md) |
| Verhalten | Mindest-Sicherheit für die Automatik, Sperrzeit, ob Lieder überblendet werden dürfen, Sprache der Oberfläche |

![Einstellungen](../bilder/einstellungen-audio.png)
![Einstellungen OpenLP](../bilder/einstellungen-openlp.png)
![Einstellungen Verhalten](../bilder/einstellungen-verhalten.png)

Die Einstellungen werden gespeichert:
- Windows: `%APPDATA%\bibleref\einstellungen.json`
- macOS: `~/Library/Application Support/bibleref/`
- Linux: `~/.config/bibleref/`
- Portable Version: im Ordner `daten` neben dem Programm, ebenso die Sprachmodelle

## Im Gottesdienst

1. OpenLP starten, dann Berea.
2. **Start** klicken (der Knopf wird rot und heißt dann **Stopp**). Beim allerersten Mal wird das
   Sprachmodell heruntergeladen (ca. 1,6 GB), danach dauert der Start wenige Sekunden.
3. Der **Pegel** oben rechts sollte beim Sprechen im grünen Bereich ausschlagen. Wird er rot und erscheint
   „ÜBERSTEUERT“: am Mischpult leiser machen.
4. Erkannte Stellen erscheinen in der Liste und rechts unter **Bereit**.

### Modus wählen

| Modus | Verhalten |
|---|---|
| **Prüfen** (ich entscheide) | Nichts wird automatisch gezeigt. **Live zeigen (F9)** schaltet die Stelle unter „Bereit“ live. Eine andere Stelle aus der Liste: auswählen und Enter, Doppelklick oder **Live zeigen (Enter)**. |
| **Direkt live** (automatisch) | Sichere Stellen gehen sofort live. Unsichere bleiben unter „Bereit“ zum Anklicken. |

Der Modus lässt sich jederzeit umschalten, auch während das Programm läuft.

### Falsch erkannt?

**Verwerfen** (oder in der Liste auswählen und **Entf**) streicht die Stelle unter „Bereit“. Sie wird dann
nicht mehr angeboten und auch mit F9 nicht mehr gezeigt. In der Liste bleibt sie durchgestrichen stehen.

### Tastenkürzel

| Taste | Wirkung |
|---|---|
| **F9** | Stelle unter „Bereit“ live zeigen |
| **Enter** / Doppelklick | ausgewählte Stelle der Liste live zeigen |
| **Entf** | ausgewählte Stelle verwerfen |
| **Esc** | Automatik aus bzw. wieder an (Not-Aus) |

**Automatik aus** färbt den Knopf rot. Solange er rot ist, schaltet das Programm nichts
selbst live. Das ist für das Gebet, Zeugnisse oder die Abkündigungen gedacht. Vorschläge erscheinen
weiterhin.

### Zustände in der Liste

| Zustand | Bedeutung |
|---|---|
| **● LIVE** (grün) | wird gerade in OpenLP gezeigt |
| gezeigt (grau) | war live, danach kam eine andere Stelle |
| neu (gold) | Vorschlag, noch nicht gezeigt. Der Zusatz erklärt, warum nicht automatisch („nicht sicher genug“, „wartet“, „In OpenLP läuft gerade …“) |
| verworfen | von euch als falsch markiert |
| ersetzt | eine genauere Angabe folgte („1Kor 13“ → „1Kor 13,7“) |
| ungültig (rot) | die Bibel kennt den Vers nicht, meist ein Hörfehler |
| Buch fehlt (rot) | das Buch ist in der gewählten Bibel nicht enthalten |
| erkannt (gold) | OpenLP war beim Erkennen nicht verbunden. Sobald OpenLP läuft, lässt sich die Stelle trotzdem live zeigen |

### Hell oder dunkel

Der Knopf **☀ Hell / ☾ Dunkel** oben rechts schaltet sofort um. Im dunklen Technikbereich ist der
Dunkelmodus angenehmer. Unter *Einstellungen → Verhalten → Darstellung* lässt sich auch
**Automatisch** wählen: Dann folgt Berea der Einstellung von Windows, macOS bzw. Linux.

### Unten

- **Statuszeile**: Audioeingang, Verzögerung (Satzende bis Erkennung), womit gerechnet wird (Prozessor oder
  Grafikkarte, siehe [Installation](INSTALLATION.md#grafikkarte-windows-schneller)), Verbindung zu OpenLP und
  ganz rechts klein die Versionsnummer.

### Ohne OpenLP

Berea funktioniert auch, wenn OpenLP nicht läuft: Es hört zu, schreibt mit und listet die erkannten Stellen
auf. Das ist praktisch zum Ausprobieren oder wenn ihr die Stellen von Hand in OpenLP eingeben wollt.
Während Berea zuhört, versucht es alle 10 Sekunden, OpenLP zu erreichen. Sobald OpenLP läuft, verbindet es
sich von selbst, auch wenn OpenLP mitten im Gottesdienst geschlossen und wieder geöffnet wurde. Stellen, die
in der Zwischenzeit erkannt wurden, lassen sich dann ganz normal live zeigen. Den Hinweis dazu zeigt Berea
nur einmal an. **OpenLP neu verbinden** unten rechts versucht es sofort.

## Liste speichern

*Datei → Liste speichern (CSV) …* (Strg+S) speichert alle erkannten Stellen als Tabelle, die sich in
Excel oder LibreOffice öffnen lässt. Die Spalten „Richtig?“ und „Bemerkung“ sind zum Ausfüllen gedacht,
siehe [Testplan](TESTPLAN.md).

## Testmodus

*Datei → Testmodus: Audiodatei abspielen …* spielt eine Aufnahme in Echtzeit ab, als ob gerade
gepredigt würde. Damit könnt ihr in Ruhe ausprobieren. Bitte dabei OpenLP im Modus „Prüfen“ lassen
oder eine Test-Leinwand nutzen.

## Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| Pegel bewegt sich nicht | Falscher Eingang oder Kanal. Unter Windows prüfen, ob der Eingang aktiviert ist |
| „OpenLP: nicht verbunden“ | siehe [OpenLP-Anbindung](OPENLP.md#5-probleme) |
| Viele Fehlerkennungen | Kommt Musik oder Hall mit? Eigenen Bus nur mit dem Predigermikrofon verwenden, siehe [Audio](AUDIO.md) |
| „Die Spracherkennung kommt nicht hinterher“ | Unter Spracherkennung das Modell `small` wählen |
| Verzögerung über 10 Sekunden | wie oben, oder andere Programme schließen |

Hinweis: Einige Meldungen aus dem Kern des Programms sind auch bei englischer Oberfläche noch deutsch.
