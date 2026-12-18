# Prüfwerkzeuge / Test tools

*[English below](#english)*

Zwei kleine Programme, mit denen ihr **vor** der eigentlichen Anwendung prüfen könnt,
ob eure Technik passt. Sie verändern nichts an OpenLP (außer beim ausdrücklichen Live-Test).

## Voraussetzung
Python 3.9 oder neuer (Windows: https://www.python.org/downloads/ – bei der Installation
„Add Python to PATH“ ankreuzen). Den Ordner `werkzeuge` herunterladen.

## 1. OpenLP prüfen – `openlp_pruefen.py`
Braucht keine weiteren Pakete.

1. OpenLP starten. Unter **Einstellungen → OpenLP einrichten → Fernsteuerung** (Remote)
   prüfen, dass die Schnittstelle aktiv ist (Port 4316).
2. In einer Eingabeaufforderung im Ordner `werkzeuge`:
   ```
   python openlp_pruefen.py
   ```
   - Läuft OpenLP auf einem anderen Rechner: `--host 192.168.x.y`
   - Ist in OpenLP ein Passwort gesetzt: `--benutzer NAME --passwort PASSWORT`
   - Bestimmte Bibel testen: `--bibel "Name der Bibel"`
   - Zum Schluss eine Stelle live anzeigen: `--live-test`
3. Die Datei `openlp_bericht.json` an uns schicken (enthält kein Passwort).

## 2. Spracherkennung prüfen – `sprache_testen.py`
Einmalig installieren:
```
pip install faster-whisper sounddevice numpy "av<16"
```
Beim ersten Start wird das Sprachmodell geladen (`small` ≈ 0,5 GB, `large-v3-turbo` ≈ 1,6 GB).

- Audioeingänge anzeigen: `python sprache_testen.py --geraete`
- Predigtaufnahme auswerten: `python sprache_testen.py predigt.mp3 --modell large-v3-turbo`
- 2 Minuten direkt vom X32-Eingang (Gerät Nr. 3) testen:
  `python sprache_testen.py --aufnahme 120 --geraet 3`
  (nur rechter Kanal: zusätzlich `--kanal 2`)

Das Programm zeigt den erkannten Text, markiert Bibelbücher mit »…« und sagt,
ob euer Rechner schnell genug ist (Echtzeitfaktor). Es speichert keine Aufnahme,
außer ihr gebt `--speichern datei.wav` an. Ergebnis zusätzlich in `sprache_bericht.json`.

---

## English

Two small programs to check, **before** the actual application exists, whether your setup works.
They do not change anything in OpenLP (except the explicit live test).

**Requirement:** Python 3.9+ (Windows: tick "Add Python to PATH" during installation).

### 1. Check OpenLP – `openlp_pruefen.py` (no extra packages)
1. Start OpenLP and make sure the Remote interface is enabled (Settings → Configure OpenLP → Remote, port 4316).
2. Run `python openlp_pruefen.py` in the `werkzeuge` folder.
   Options: `--host` (OpenLP on another computer), `--benutzer`/`--passwort` (user/password if set in OpenLP),
   `--bibel "Name"` (test a specific bible), `--live-test` (show John 3:16 live at the end).
3. Send us the resulting `openlp_bericht.json` (contains no password).

### 2. Check speech recognition – `sprache_testen.py`
Install once: `pip install faster-whisper sounddevice numpy "av<16"`.
The speech model is downloaded on first use (`small` ≈ 0.5 GB, `large-v3-turbo` ≈ 1.6 GB).

- List audio inputs: `python sprache_testen.py --geraete`
- Analyse a sermon recording: `python sprache_testen.py sermon.mp3 --modell large-v3-turbo --sprache en`
- Record 2 minutes from input no. 3: `python sprache_testen.py --aufnahme 120 --geraet 3` (right channel only: `--kanal 2`)

It prints the recognised text, highlights bible book names and tells whether your computer is fast enough.
No recording is stored unless you pass `--speichern file.wav`.
