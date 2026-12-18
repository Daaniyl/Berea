# Planung: Automatische Bibelstellen-Erkennung für OpenLP

> Status: **Phase 0 abgeschlossen** – Ergebnisse: [PHASE0-ERGEBNISSE.md](PHASE0-ERGEBNISSE.md). Offene Fragen stehen am Ende.
> Name der Anwendung: **Berea** (nach Apostelgeschichte 17,11).

## 1. Ziel

Während der Predigt hört die Anwendung über das Mischpult (z. B. Behringer X32 per Line-In)
mit, wandelt die Sprache **lokal und offline** in Text um, erkennt darin genannte
Bibelstellen (z. B. „Johannes drei, Vers sechzehn“) und übergibt sie an OpenLP –
entweder zur **Prüfung durch den Techniker** oder **direkt live**.

Damit entfällt das parallele Suchen von Bibelstellen bei Predigern, die ihr Skript
nicht vorab schicken.

## 2. Funktionsumfang

### Version 1.0 (MVP)

| Bereich | Funktion |
|---|---|
| Audio | Auswahl der Audioquelle (alle Eingänge des Rechners, inkl. X32 Line-In / X-USB), Auswahl des Kanals (links/rechts/Kanal N), Pegelanzeige |
| Spracherkennung | Offline mit *faster-whisper* (Whisper-Modelle), Deutsch + Englisch, Modellgröße wählbar (Leistung vs. Genauigkeit) |
| Erkennung | Bibelstellen in gesprochener Sprache: Bücher (inkl. Abkürzungen, Varianten wie „1. Mose“ / „Genesis“ / „erstes Buch Mose“), Zahlwörter, Bereiche („Vers 16 bis 18“), Kontext („und in Vers 20 heißt es…“ → gleiches Kapitel) |
| Modi | **Prüfen**: Vorschlagsliste in der Anwendung, Klick auf „Live“ · **In OpenLP-Ablauf aufnehmen**: nur falls stabil (OpenLP-Fehler, siehe Phase 0) · **Direkt live**: automatisch live (mit Sicherheitsschwelle und Sperrzeit) |
| OpenLP | Verbindung über die offizielle Remote-Schnittstelle (HTTP-API v2), optional mit Passwort; Auswahl der Bibelübersetzung, die in OpenLP installiert ist; Verbindungstest |
| Bedienung | Live-Transkript, Liste erkannter Stellen mit Zeitstempel, Tastenkürzel (z. B. F9 = letzte Stelle live), Not-Aus „Automatik stoppen“ |
| Sprache der Oberfläche | Deutsch und Englisch |
| Datenschutz | Alles läuft lokal, **keine Audioaufnahme wird gespeichert** (außer ausdrücklich für Tests aktiviert), keine Cloud |

### Als Nächstes (nach dem ersten Test im Gottesdienst)

- **Bibel-Anzeige und Bibelwechsel:** Die gewählte Übersetzung steht oben im OpenLP-Feld
  („● OpenLP · Luther 2017“). Berea prüft alle paar Sekunden, ob in OpenLP eine andere Bibel gewählt
  wurde, lernt sie dann automatisch neu kennen und zeigt sie an.
- **Predigt-Notizen (Stufe 1, ohne KI):** Knopf „Predigt-Notizen speichern“. Er erzeugt eine Textdatei
  mit allen gezeigten Bibelstellen samt Uhrzeit und der ganzen Mitschrift. Optional mit YouTube-Kapiteln
  („12:34 Johannes 3,16“), wenn die Startzeit des Streams bekannt ist.
- **Zusammenfassung für YouTube (Stufe 2, mit KI):** Aus der Mitschrift entsteht ein Entwurf mit 3–5
  Sätzen. Wahlweise **lokal** (z. B. Ollama, kostenlos, Daten bleiben im Haus, braucht einen kräftigen PC)
  oder über einen **Online-Dienst** (bessere Qualität, wenige Cent pro Predigt, braucht Internet und einen
  API-Schlüssel). Der Entwurf wird immer in einem Fenster zum Bearbeiten angezeigt und vor dem Veröffentlichen
  von einem Menschen gegengelesen.

### Später (Ideen)

- Protokoll/Export aller Stellen einer Predigt (z. B. für Website, Predigtnotizen)
- Bedienung vom Tablet/Handy (kleine Web-Oberfläche)
- Weitere Sprachen (Russisch, Rumänisch, Spanisch, … – wichtig für Gemeinden mit mehrsprachigen Gottesdiensten)
- Erkennung von Liedtiteln/Liednummern
- Zitat-Erkennung ohne Stellenangabe („Denn also hat Gott die Welt geliebt…“) über Volltextsuche

## 3. Technische Entscheidungen

### Programmiersprache & Oberfläche: Python + Qt (PySide6)

- OpenLP selbst ist in Python/Qt geschrieben → läuft überall dort, wo OpenLP läuft
  (**Windows, macOS, Linux**), und sieht ähnlich aus.
- Python hat die besten Bibliotheken für Offline-Spracherkennung.

### Spracherkennung: faster-whisper (offline)

| Option | Bewertung |
|---|---|
| **faster-whisper** (Whisper, CTranslate2) | ✅ Sehr gute deutsche Erkennung, läuft auf CPU, GPU optional, offline. **Empfehlung.** |
| Vosk | ❌ In Phase 0 getestet: unbrauchbar für Bibelstellen – gestrichen |
| Cloud (Google, Azure, …) | ❌ Kosten, Internet nötig, Datenschutz (DSGVO) – verworfen |

Details:
- Audio wird auf 16 kHz mono gewandelt, eine **Sprachaktivitätserkennung (VAD)** schneidet
  Pausen/Musik ab, erkannt wird in kurzen, überlappenden Abschnitten (ca. 3–6 s Verzögerung).
- Whisper bekommt eine „Vorgabe“ (Prompt) mit Bibelbüchern → bessere Schreibweise der Buchnamen.
- Modelle: **`large-v3-turbo` (Standard, ~1,6 GB)** – in Phase 0 am genauesten und trotzdem schnell; `small` (~0,5 GB) für schwache PCs.
  Download beim ersten Start oder vorab per Knopf; bei der Portable-Version im Programmordner.

### Bibelstellen-Erkennung (Herzstück, eigenes Modul mit vielen Tests)

1. Text normalisieren (Kleinschreibung, Satzzeichen, Zahlwörter → Ziffern:
   „sechzehn“ → 16, „dreiundzwanzig“ → 23, „ersten“ → 1).
2. Buchnamen per Tabelle (deutsch + englisch, alle Varianten/Abkürzungen) und
   Unscharf-Suche (Tippfehler der Spracherkennung, z. B. „Römern“, „Kolosser“/„Kolosserbrief“).
3. Grammatik für Muster wie:
   - „Johannes 3, 16“ · „Johannes Kapitel 3 Vers 16“ · „Johannes 3 ab Vers 16“
   - „Römer 8, Verse 28 bis 30“ · „Psalm 23“ (ganzes Kapitel)
   - „im ersten Korintherbrief, Kapitel 13“ · „1. Mose 1, 1“
   - Kontext: „…und dann Vers 7“ → bezieht sich auf das zuletzt genannte Buch/Kapitel
4. Prüfung gegen die echte Kapitel-/Versanzahl (Johannes hat 21 Kapitel → „Johannes 31“ wird verworfen).
5. Doppelte Treffer innerhalb kurzer Zeit zusammenfassen; „Sicherheitswert“ je Treffer.
6. Ausgabe in OpenLP-Schreibweise **mit Doppelpunkt**, z. B. `Johannes 3:16-18` (OpenLP liest „3,16“ als zwei Kapitel!).
   Buchname so, wie ihn die gewählte Bibel versteht (automatische Kalibrierung, siehe Phase 0).

Fehlerkennungen vermeiden: „Johannes sagte…“ ohne Zahl ist **keine** Stelle;
im Modus „Direkt live“ nur Treffer mit hohem Sicherheitswert.

### OpenLP-Anbindung

OpenLP 3.x bietet über das Plugin **„Remote“** eine HTTP-Schnittstelle (Standard-Port 4316)
und einen WebSocket (Port 4317). Geplant genutzt:

- `GET  /api/v2/core/system` – Verbindungstest/Version
- `POST /api/v2/core/login` – falls Passwort gesetzt
- `GET/POST /api/v2/plugins/bibles/search-options` – Bibelübersetzung auswählen
- `GET  /api/v2/plugins/bibles/search?text=Joh 3,16` – Stelle prüfen
- `POST /api/v2/plugins/bibles/live` – direkt live schalten
- `POST /api/v2/plugins/bibles/add` – in den Ablaufplan aufnehmen (⚠️ stürzt im Test ab, OpenLP-Fehler – nur nach Prüfung nutzen)

→ **In Phase 0 gegen ein echtes OpenLP getestet** (Quellcode-Stand = 3.1.8). OpenLP 2.4 (alte API)
wird nur unterstützt, falls nötig.

Vorteil: Die Anwendung kann auf **demselben PC** oder auf einem **zweiten Rechner im Netzwerk**
laufen (entlastet den Präsentations-PC).

### Projektstruktur

```
src/bibleref/   (interner Paketname, unabhängig vom späteren Produktnamen)
  audio/        Geräteliste, Aufnahme, Kanalwahl, Pegel, VAD
  stt/          Spracherkennung (Schnittstelle + faster-whisper)
  books.py, numbers_de.py, reference.py, detector.py   ✅ Erkennung (Phase 1)
  openlp/       API-Client, Verbindung, Modi-Logik
  ui/           Hauptfenster, Einstellungen, Übersetzungen
  config/       Einstellungen (normal / portabel)
tests/          Automatische Tests (v. a. für die Erkennung)
docs/           Anleitungen DE + EN
packaging/      Installer-/Build-Skripte
```

## 4. Installation & Verteilung

Automatische Builds über **GitHub Actions** bei jedem Release, Download über GitHub Releases:

| System | Installierbar | Portabel |
|---|---|---|
| Windows 10/11 | Setup-Assistent (`.exe`, Inno Setup) | ZIP – entpacken & starten (Einstellungen im Ordner, ideal für USB-Stick) |
| macOS (Intel + Apple Silicon) | `.dmg` | – (die `.app` ist selbst portabel) |
| Linux | `.deb` (Ubuntu/Mint) | AppImage |

Hinweise:
- Ohne kostenpflichtige Signatur zeigen Windows („SmartScreen“) und macOS („Gatekeeper“)
  beim ersten Start eine Warnung. Die Anleitung erklärt, wie man sie bestätigt.
  Eine Signatur (Apple ca. 99 €/Jahr, Windows-Zertifikat) kann später ergänzt werden.
- Die Whisper-Modelle sind groß; das Programm lädt sie beim ersten Start (einmalig Internet
  nötig). Optional zusätzlich ein Paket „mit Modell“ für Kirchen ohne Internet.

## 5. Audio-Empfehlung für das X32 (wichtig!)

Die Erkennung wird **deutlich besser**, wenn nur das Predigermikrofon ankommt –
nicht die Summe mit Musik, Hall und Gemeindegesang.

- **Empfohlen:** Einen freien **Mix-Bus oder Matrix** am X32 nur mit dem Kanzel-/Headset-Mikrofon
  belegen (**Pre-Fader**, damit Lautstärkeänderungen im Raum nicht stören) und diesen Bus auf
  den Ausgang legen, der zum Line-In des Rechners geht.
- Alternativ über **X-USB** (die USB-Karte des X32): dann kann direkt der Mikrofonkanal als
  eigener USB-Kanal gewählt werden – die Anwendung unterstützt die Kanalwahl.
- Pegel so einstellen, dass die Anzeige in der Anwendung im grünen Bereich bleibt (nicht übersteuern).

## 6. Umsetzungsphasen

| Phase | Inhalt | Ergebnis |
|---|---|---|
| 0 – Machbarkeit ✅ | OpenLP-API getestet; Whisper mit Testaufnahme getestet; Prüfwerkzeuge in `werkzeuge/` | Bestätigte Technik |
| 1 – Erkennung ✅ | Bücherliste, Zahlwörter, Parser, Kontext – 179 automatische Tests ([Details](de/ERKENNUNG.md)) | Erkennung ohne Audio testbar |
| 2 – Audio & Sprache ✅ | Geräteauswahl, Kanalwahl, Umrechnung, Pegel, VAD, Whisper-Anbindung; Testmodus mit Audiodatei – 204 Tests ([Anleitung](de/AUDIO.md)) | Live-Transkript |
| 3 – OpenLP ✅ | API-Client, Anmeldung, Bibelauswahl, Buchnamen und Trennzeichen lernen, Prüfung jeder Stelle, Modi Prüfen/Live (Ablauf nur experimentell) – 235 Tests ([Anleitung](de/OPENLP.md)) | Stellen erscheinen in OpenLP |
| 4 – Oberfläche ✅ | Hauptfenster, Einstellungen, Pegel, Tastenkürzel (F9, Esc), Testmodus, DE/EN, portable Einstellungen – 245 Tests ([Bedienung](de/BEDIENUNG.md)) | Bedienbare Anwendung |
| 5 – Pakete ✅ | GitHub Actions: Windows-Installer + portable ZIP, macOS-DMG (Apple-Chip und Intel), Linux portabel; Selbsttest jedes Pakets ([Installation](de/INSTALLATION.md)) | Download-fertige Releases |
| 6 – Doku & Test ⏳ | Beta 0.9: Testplan, CSV-Export zur Auswertung, Fehler-Vorlagen auf GitHub, weitere Formulierungen (Psalm mit Ordnungszahl) – 266 Tests. Lizenz: GPL-3.0, Name: Berea. **Offen:** Test in eurer Gemeinde, neues Icon, Fehlerbehebung | Version 1.0 |

Die Anleitung (`docs/de/`, `docs/en/`) wird ab Phase 1 laufend mitgeführt.
Commits erfolgen auf Deutsch.

## 7. Was ihr vielleicht übersehen habt

1. **Nur das Predigermikro zuführen** (siehe Abschnitt 5) – größter Einfluss auf die Qualität.
2. **Rechnerleistung:** Whisper braucht CPU. Ein 4-Kern-PC der letzten ~6 Jahre reicht für `small`.
   Läuft OpenLP auf einem schwachen PC, kann die Anwendung auf einem zweiten Laptop laufen.
3. **Bibelübersetzung:** Angezeigt wird die Übersetzung, die in OpenLP installiert ist
   (z. B. Luther 2017, Schlachter, Elberfelder). Die Anwendung sendet nur die Stelle –
   dadurch keine Lizenzfragen für uns.
4. **„Direkt live“ ist riskant:** Fehlerkennungen landen sofort auf der Leinwand.
   Empfehlung: Standard ist „Prüfen“; „Direkt live“ mit Sicherheitsschwelle und Not-Aus.
5. **Datenschutz:** Offline-Verarbeitung, keine Speicherung – wichtig für die Weitergabe
   an andere Gemeinden (DSGVO). Wird in der Anleitung erklärt.
6. **Testen ohne Gottesdienst:** Eine Predigtaufnahme als Audiodatei abspielen lassen,
   um Einstellungen zu proben.
7. **Lizenz der Anwendung:** Für die freie Weitergabe an Gemeinden eine Open-Source-Lizenz
   (Vorschlag: GPL-3.0, wie OpenLP).
8. **Name:** „OpenLP“ ist ein Projektname; besser einen eigenen Namen wählen und
   „für OpenLP“ dazuschreiben.
9. **Prediger in anderen Sprachen / Übersetzung im Gottesdienst:** Sprache in der Anwendung umschaltbar.

## 8. Offene Fragen

1. ~~**Name** der Anwendung?~~ ✅ **Berea**
2. ~~**Lizenz:** GPL-3.0 einverstanden?~~ ✅ Ja, GPL-3.0 oder neuer.
3. Welches **Betriebssystem** und welche **OpenLP-Version** nutzt ihr? Läuft die Anwendung auf
   demselben PC wie OpenLP?
4. Welche **Bibelübersetzungen** sind in OpenLP installiert?
5. Gibt es eine **Predigtaufnahme** (MP3/WAV), die wir zum Testen verwenden dürfen?
6. Ist während des Gottesdienstes **Internet** vorhanden (nur für den einmaligen Modell-Download relevant)?
7. Soll „Direkt live“ die angezeigte Stelle auch **automatisch wieder ausblenden**
   (z. B. bei der nächsten Stelle) oder bleibt das manuell?
