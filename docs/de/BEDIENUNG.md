# Bedienung

*English: [../en/USAGE.md](../en/USAGE.md)*

![Hauptfenster](../bilder/hauptfenster.png)

## Starten

Bis es fertige Installationspakete gibt (Phase 5), wird das Programm so installiert:

```
python -m pip install -e ".[live,gui]"
python -m bibleref.gui
```

Nach der Installation gibt es auch den Befehl `bibleref`.

## Erste Einrichtung

**Einstellungen …** öffnen:

| Reiter | Was einstellen |
|---|---|
| Audio | Audioeingang und Kanal, z. B. „Line-In, Kanal 1 (links)“ oder ein X-USB-Kanal. Siehe [Audio & X32](AUDIO.md) |
| Spracherkennung | Modell: `large-v3-turbo` (beste Erkennung) oder `small` für schwache Rechner |
| OpenLP | Adresse (gleicher Rechner: `127.0.0.1`), Port 4316, ggf. Benutzer und Passwort. Mit **Verbindung testen** prüfen und dann die Bibel wählen. Siehe [OpenLP-Anbindung](OPENLP.md) |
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

1. OpenLP starten, dann dieses Programm.
2. **Start** klicken. Beim allerersten Mal wird das Sprachmodell heruntergeladen (ca. 1,6 GB),
   danach dauert der Start wenige Sekunden.
3. Der **Pegel** sollte beim Sprechen im grünen Bereich ausschlagen. „ÜBERSTEUERT“ bedeutet:
   am Mischpult leiser machen.
4. Erkannte Stellen erscheinen oben groß und in der Liste. Die neueste steht oben.

### Modus wählen

| Modus | Verhalten |
|---|---|
| **Prüfen – ich entscheide** | Nichts wird automatisch gezeigt. Ihr wählt eine Stelle und klickt **Live zeigen** (oder Doppelklick oder Enter) bzw. **Letzte Stelle live (F9)**. |
| **Direkt live – automatisch** | Sichere Stellen gehen sofort live. Unsichere bleiben in der Liste zum Anklicken. |

Der Modus lässt sich jederzeit umschalten, auch während das Programm läuft.

### Tastenkürzel

| Taste | Wirkung |
|---|---|
| **F9** | neueste gültige Stelle live zeigen |
| **Enter** / Doppelklick | ausgewählte Stelle live zeigen |
| **Esc** | Automatik stoppen bzw. fortsetzen (Not-Aus) |

**Automatik stoppen** färbt den Knopf rot. Solange er rot ist, schaltet das Programm nichts
selbst live. Das ist für das Gebet, Zeugnisse oder die Abkündigungen gedacht. Vorschläge erscheinen
weiterhin.

### Zustände in der Liste

| Zustand | Bedeutung |
|---|---|
| **LIVE** (grün) | wird gerade in OpenLP gezeigt |
| gezeigt (hellgrün) | war live, danach kam eine andere Stelle |
| neu | Vorschlag, noch nicht gezeigt. Der Zusatz erklärt, warum nicht automatisch („nicht sicher genug“, „wartet“, „In OpenLP läuft gerade …“) |
| ersetzt | eine genauere Angabe folgte („1Kor 13“ → „1Kor 13,7“) |
| ungültig | die Bibel kennt den Vers nicht, meist ein Hörfehler |
| Buch fehlt | das Buch ist in der gewählten Bibel nicht enthalten |
| erkannt | OpenLP ist nicht verbunden. Die Stelle wird nur angezeigt |

Fett gedruckte Zeilen sind sichere Erkennungen.

### Unten

- **Mitschrift**: was die Spracherkennung verstanden hat. Damit lässt sich prüfen, ob der Ton gut ankommt.
- **Statuszeile**: Verzögerung (Satzende bis Erkennung), Verbindung zu OpenLP. Ist die Verbindung
  verloren gegangen (z. B. weil OpenLP neu gestartet wurde): **OpenLP neu verbinden** klicken.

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
