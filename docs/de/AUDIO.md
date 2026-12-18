# Audio & Spracherkennung

*English: [../en/AUDIO.md](../en/AUDIO.md)*

Diese Anleitung beschreibt, wie die Predigt in die Anwendung kommt und wie ihr das testet,
bevor es die grafische Oberfläche gibt (Phase 4).

## 1. Was am Rechner ankommen sollte

Die Erkennung ist **deutlich besser**, wenn nur das Predigermikrofon ankommt.
Musik, Gemeindegesang und Hall sollten nicht im Signal sein.

### Behringer X32 per Line-In (euer jetziger Aufbau)

1. Einen freien **Mix-Bus** (oder eine **Matrix**) wählen.
2. Nur das Kanzel- bzw. Headset-Mikrofon auf diesen Bus schicken, und zwar **Pre-Fader**.
   Dann ändert sich der Pegel nicht, wenn der Tontechniker den Kanal im Raum leiser macht.
3. Den Bus auf den Ausgang legen, der zum Line-In des Rechners führt, zum Beispiel auf einen Aux-Out
   oder einen XLR-Ausgang hinten.
4. Den Pegel so einstellen, dass die Anzeige (siehe unten) beim Sprechen etwa zwischen −30 und −12 dB liegt
   und nie „ÜBERSTEUERT“ erscheint.

Ein Line-In ist meist **stereo**. Liegt der Bus nur auf einer Seite, wählt ihr mit `--kanal 1` (links)
oder `--kanal 2` (rechts) nur diese Seite. Sonst mischt die Anwendung beide Seiten.

### Alternativ: X-USB (USB-Karte des X32)

Über USB stehen bis zu 32 Kanäle zur Verfügung. So wählt ihr direkt den Kanal des Predigermikrofons,
zum Beispiel `--kanal 5`.

- **Windows:** Das gleiche Gerät erscheint mehrfach, nämlich unter MME, DirectSound, WASAPI und WDM-KS.
  **MME und DirectSound liefern nur 2 Kanäle.** Für mehr Kanäle wählt ihr den Eintrag mit
  **WASAPI** oder **WDM-KS**. ASIO wird nicht unterstützt.
- **macOS/Linux:** Das Gerät erscheint einmal mit allen Kanälen.

## 2. Ausprobieren

Voraussetzung ist Python 3.10 oder neuer. Die Pakete für Audio und Spracherkennung werden einmalig installiert:

```
python -m pip install -e ".[live]"
```

### Audioeingänge anzeigen

```
python -m bibleref geraete
```

Die Ausgabe zeigt Nummer, Name, Kanalzahl und Treiber. Der Standardeingang ist mit `*` markiert.

### Live mithören

```
python -m bibleref live --geraet 3 --kanal 1 --pegel
```

- `--geraet` ist die Nummer aus der Liste. Ohne diese Angabe wird der Standardeingang genommen.
- `--kanal`: `0` = alle gemischt (Standard), `1` = links bzw. Kanal 1, `2` = rechts bzw. Kanal 2 usw.
- `--pegel` zeigt jede Sekunde den Pegel an.
- Beim ersten Start wird das Sprachmodell heruntergeladen, das sind etwa 1,6 GB.
- Beenden mit Strg+C.

Die Ausgabe sieht so aus:

```
[02:14.3] Paulus schreibt im Römerbrief, Kapitel 8, die Verse 28 bis 30 ...
        ➜ Röm 8,28–30        → OpenLP: Römer 8:28-30      Sicherheit 0.98 [direkt]
```

### Testmodus mit einer Aufnahme

Nehmt eine Predigt einmal auf (WAV, MP3 oder Ähnliches) und spielt sie ab:

```
python -m bibleref datei predigt.mp3
```

Die Datei läuft **in Echtzeit**, genau wie im Gottesdienst. Mit `--schnell` wird sie so schnell
wie möglich verarbeitet. Ideal ist das, um Einstellungen in Ruhe zu prüfen.

### Weitere Einstellungen

| Option | Bedeutung |
|---|---|
| `--modell small` | Kleineres, schnelleres Modell für schwache Rechner (siehe unten) |
| `--threads 4` | Anzahl CPU-Kerne (Standard: automatisch) |
| `--modell-ordner PFAD` | Wo die Sprachmodelle liegen, z. B. für die portable Version |
| `--ohne-vorgabe` | Whisper keine Liste der Bibelbücher vorgeben (nur zum Vergleichen) |

## 3. Wie es funktioniert

1. **Aufnahme:** Der Ton wird in kleinen Blöcken gelesen, auf einen Kanal reduziert und auf 16 kHz umgerechnet.
2. **Sprechabschnitte:** Eine Spracherkennung für Pausen (Silero-VAD) schneidet die Predigt an Atempausen
   in Abschnitte von etwa 5 bis 12 Sekunden. Stille und Musik werden gar nicht erst an Whisper geschickt.
3. **Spracherkennung:** [faster-whisper](https://github.com/SYSTRAN/faster-whisper) wandelt jeden Abschnitt
   **offline** in Text um. Whisper bekommt dazu die Namen der Bibelbücher als Vorgabe, damit es
   „Philipper“ statt „Philippa“ schreibt.
4. **Typische Whisper-Fehler** wie „Untertitel im Auftrag des ZDF“ bei Stille werden herausgefiltert.
5. **Erkennung:** Der Text geht an die [Bibelstellen-Erkennung](ERKENNUNG.md).

**Datenschutz:** Es wird nichts gespeichert und nichts ins Internet geschickt. Nur beim ersten Start
wird das Modell heruntergeladen.

## 4. Welches Modell, welcher Rechner?

Gemessen mit einer 107 Sekunden langen Test-Predigt mit 10 Bibelstellen, Pausen und Musik,
auf einem Rechner mit 4 CPU-Kernen und ohne Grafikkarte:

| Modell | Download | Richtig erkannt | Verzögerung (Satzende → Stelle) | CPU-Last |
|---|---|---|---|---|
| `large-v3-turbo` (Standard) | ca. 1,6 GB | 10 von 10 | Ø 5,7 s, max. 9 s | etwa 50 % |
| `small` | ca. 0,5 GB | 9 von 10, dazu 1 falsche Stelle | Ø 3,9 s, max. 7,6 s | etwa 20 % |

- **Empfehlung:** `large-v3-turbo` ab etwa 4 Kernen und 8 GB RAM. Auf schwächeren Rechnern nehmt ihr `small`.
- Mit einer NVIDIA-Grafikkarte (CUDA) ist alles deutlich schneller. Sie wird automatisch genutzt.
- Wenn der Rechner nicht hinterherkommt, erscheint die Warnung
  „Die Spracherkennung kommt nicht hinterher“. Dann nehmt ihr ein kleineres Modell.

Die Test-Predigt wurde mit einer Computerstimme erzeugt. Mit einer echten Aufnahme aus eurem
Gottesdienst können die Zahlen besser oder schlechter ausfallen. **Bitte schickt uns, wenn möglich,
eine Aufnahme.**

## 5. Bekannte Grenzen

- Falsch verstandene Buchnamen können zu einer falschen Stelle führen. Ein Beispiel: Aus „Psalm 23“
  wurde „Verse 23“, und daraus entstand 1Kor 13,23. Diesen Vers gibt es nicht. Ab Phase 3 wird
  jede Stelle vor dem Anzeigen in OpenLP geprüft, und solche Stellen fallen dann heraus.
- Die Verzögerung kommt vor allem daher, dass Whisper ganze Sätze braucht. Eine Stelle erscheint
  deshalb ein paar Sekunden, nachdem der Prediger sie genannt hat. Das ist meist immer noch schneller
  als manuelles Suchen.
