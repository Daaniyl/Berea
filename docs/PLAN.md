# Projektplan: OpenLP Speech-to-Text (Bibelstellen-Erkennung)

> Status: **Planung** · Stand: 18.12.2026

## 1. Ziel

Eine eigenständige, kostenlose Anwendung, die während des Gottesdienstes der Predigt
zuhört, genannte Bibelstellen erkennt und sie direkt an **OpenLP** übergibt – entweder
zur Prüfung durch die Technik oder (auf Wunsch) direkt live.

Damit entfällt das hektische parallele Suchen, wenn Prediger ihr Skript nicht im
Vorfeld schicken.

**Zielgruppe:** jede Gemeinde/Kirche, die OpenLP nutzt. Deshalb: einfach zu
installieren, offline, datenschutzfreundlich, zweisprachig dokumentiert (DE/EN).

## 2. Funktionsumfang

### 2.1 Pflicht (Version 1.0)

| Bereich | Funktion |
|---|---|
| Audio | Auswahl der **Audioquelle** (Soundkarte/Line-In/USB-Interface) und des **Kanals** (links/rechts/Mono bzw. Kanal X bei Mehrkanal-Interfaces wie X32-USB), Pegelanzeige, Test-Funktion |
| Spracherkennung | Lokal & offline (kein Cloud-Dienst), Deutsch; wählbare Modellgröße je nach Rechenleistung |
| Erkennung | Bibelstellen aus gesprochener Sprache: „Johannes drei Vers sechzehn“, „Römer Kapitel acht, Verse achtundzwanzig bis dreißig“, „erster Korinther dreizehn“, „im Römerbrief“, „1. Mose 1“ … inkl. Folgeangaben wie „und dann Vers 18“ |
| Modi | **Prüfen** (Vorschlagsliste, Bediener entscheidet) · **In Ablauf aufnehmen** (automatisch in den Ablaufplan, nicht live) · **Direkt live** (automatisch auf die Leinwand) |
| OpenLP | Verbindung über die offizielle Remote-API (HTTP + WebSocket), Auswahl der Bibelübersetzung, optional Login, Verbindungsstatus/automatischer Reconnect |
| Bedienung | Vorschlag bearbeiten, verwerfen, live schalten, in Ablauf aufnehmen; manuelle Schnelleingabe („joh 3 16“); Tastenkürzel; **Not-Aus** (Auto-Modus sofort stoppen) |
| Anzeige | Live-Transkript (zur Kontrolle), Verlauf der erkannten Stellen |
| Plattformen | Windows, macOS, Linux (überall, wo OpenLP 3.x läuft) |
| Verteilung | Installer **und** portable Version je Betriebssystem, über GitHub Releases |
| Sprache der Oberfläche | Deutsch und Englisch |
| Dokumentation | Anleitung auf Deutsch und Englisch |

### 2.2 Später (Version 1.x / 2.0)

- **Zitaterkennung ohne Stellenangabe:** Prediger liest einen Vers vor, ohne die Stelle zu nennen → Abgleich des Transkripts mit dem Bibeltext (OpenLP-Textsuche) und Vorschlag.
- **Englisch** (und weitere Sprachen) für die Erkennung, damit auch internationale Gemeinden es nutzen können.
- **Web-Fernbedienung** (Tablet/Handy eines zweiten Technikers bestätigt Vorschläge).
- **Predigt-Protokoll:** Export aller genannten Stellen (z. B. für Website, Predigtnotizen, Kleingruppen).
- Test-/Übungsmodus mit Audiodatei (Predigtaufnahme abspielen und Erkennung prüfen).
- Update-Hinweis bei neuer Version.

## 3. Technische Architektur

```
 ┌─────────────┐   ┌──────────────┐   ┌───────────────────┐   ┌──────────────┐   ┌──────────┐
 │ Audioquelle │──▶│ Audio-Modul  │──▶│ Spracherkennung   │──▶│ Bibelstellen-│──▶│ Entschei-│
 │ (X32 Line-In│   │ Kanal, Pegel,│   │ VAD + Whisper     │   │ Parser       │   │ dungs-   │
 │  / USB)     │   │ 16 kHz Mono  │   │ (lokal, offline)  │   │ + Validierung│   │ logik    │
 └─────────────┘   └──────────────┘   └───────────────────┘   └──────────────┘   │ (Modus)  │
                                                                                  └────┬─────┘
                                       ┌─────────────────────────────┐                 │
                                       │ GUI (Qt): Vorschläge,       │◀────────────────┤
                                       │ Transkript, Einstellungen   │                 │
                                       └─────────────────────────────┘                 ▼
                                                                          ┌──────────────────────┐
                                                                          │ OpenLP-Client        │
                                                                          │ REST /api/v2 + WS    │
                                                                          └──────────┬───────────┘
                                                                                     ▼
                                                                              OpenLP 3.x (lokal
                                                                              oder im Netzwerk)
```

### 3.1 Technologie-Entscheidungen

| Baustein | Wahl | Begründung |
|---|---|---|
| Sprache | **Python 3.11+** | Gleiche Sprache wie OpenLP, beste Bibliotheken für Spracherkennung |
| GUI | **PySide6 (Qt 6)** | OpenLP nutzt selbst Qt → vertrautes Aussehen, läuft auf allen drei Systemen |
| Audio | **sounddevice** (PortAudio) | Geräte-/Kanalauswahl auf Win (WASAPI/MME), macOS (CoreAudio), Linux (ALSA/PulseAudio/PipeWire) |
| Spracherkennung | **faster-whisper** (Whisper, CTranslate2, int8) | Offline, sehr gutes Deutsch, läuft auf CPU; nutzt NVIDIA-GPU, falls vorhanden |
| Sprachpausen | Silero-VAD (in faster-whisper enthalten) | Nur Sprache wird erkannt → weniger „Halluzinationen“ bei Stille/Musik |
| Alternative für schwache PCs | Vosk (optional, Phase 2) | Sehr leichtgewichtig, aber ungenauer |
| Unscharfe Suche | **rapidfuzz** | Toleriert Erkennungsfehler bei Buchnamen („Philiper“ → Philipper) |
| OpenLP | **httpx** + **websockets** | REST-Aufrufe und Statusempfang |
| Paketierung | **PyInstaller** + Inno Setup (Win), DMG (macOS), AppImage (Linux) | Ein Werkzeug für alle Plattformen |
| Build | **GitHub Actions** (Matrix Win/macOS/Linux) | Automatische Releases bei jedem Versions-Tag |
| Tests | **pytest** | Insbesondere großer Testkatalog für den Parser |

### 3.2 Spracherkennung (Details)

- Audio wird in sprachaktive Abschnitte (VAD) zerlegt, gleitendes Fenster von ca. 5–10 s
  mit Überlappung → Ziel-Latenz **2–4 Sekunden** vom gesprochenen Wort bis zum Vorschlag.
- Modelle wählbar: `tiny` / `base` / `small` (Standard) / `medium` / `large-v3-turbo`.
  Ein Assistent misst beim ersten Start die Rechenleistung und empfiehlt ein Modell.
- **Trick für bessere Trefferquote:** Whisper bekommt als „Initial Prompt“ die
  Bibelbuchnamen mit → die Namen werden korrekt geschrieben.
- Modelle werden beim ersten Start heruntergeladen (mit Fortschrittsanzeige) **oder**
  sind in der „Offline“-Portable-Version bereits enthalten.

### 3.3 Bibelstellen-Parser (Herzstück)

Eigener, gut getesteter Parser (unabhängig von Audio → leicht testbar):

1. **Zahlwörter → Zahlen**: „sechzehn“, „achtundzwanzig“, „hundertneunzehn“, Ordinalzahlen
   („erster“, „zweiten“), Mischformen („Vers 3 bis fünf“).
2. **Buchkatalog** mit allen 66 Büchern (+ optional Apokryphen) und Varianten je Sprache:
   - Lutherisch/ökumenisch: „1. Mose“, „Genesis“, „erstes Buch Mose“
   - Umgangssprachlich: „Römerbrief“, „Apostelgeschichte“/„Apg“, „Offenbarung“, „Psalm“/„Psalmen“
   - Zahlen-Präfixe: „erster/zweiter Korinther“, „1. Korintherbrief“
3. **Muster** u. a.:
   - `<Buch> <Kap> [Vers] <V> [bis|und <V>]`
   - `<Buch> Kapitel <Kap> [, Vers <V> …]`
   - Folgeangaben ohne Buch: „Vers 18“, „und dann Vers 20“, „im nächsten Kapitel“ (Kontext merkt sich die letzte Stelle)
4. **Validierung** gegen Kapitel-/Verszahlen (Versifikation) → unmögliche Stellen
   (z. B. „Judas 5“ als Kapitel) werden verworfen oder korrigiert.
5. **Konfidenzwert** pro Treffer (Unschärfe des Buchnamens, Vollständigkeit, Kontext).
6. **Duplikat-Schutz**: dieselbe Stelle wird innerhalb eines Zeitfensters nicht erneut vorgeschlagen.
7. Ausgabe im OpenLP-Format, z. B. `Joh 3,16-18` (Trennzeichen passend zur OpenLP-Sprache).

### 3.4 OpenLP-Anbindung

Geprüft im OpenLP-Quellcode (`openlp/core/api/versions/v2/`). Voraussetzung: **OpenLP ≥ 3.0**
mit aktivierter Fernsteuerung (Einstellungen → Fernsteuerung; Standard-Port 4316, WebSocket 4317).

| Aktion | Endpunkt |
|---|---|
| Verbindung/Version prüfen | `GET /api/v2/core/system` |
| Login (falls in OpenLP aktiviert) | `POST /api/v2/core/login` `{"username","password"}` → Token |
| Stelle suchen/prüfen | `GET /api/v2/plugins/bibles/search?text=Joh 3,16` |
| In Ablauf aufnehmen | `POST /api/v2/plugins/bibles/add` `{"id": "Joh 3,16"}` |
| Direkt live | `POST /api/v2/plugins/bibles/live` `{"id": "Joh 3,16"}` |
| Bibelübersetzung wählen | `GET/POST /api/v2/plugins/bibles/search-options` (`primary bible`) |
| Status (was ist live?) | WebSocket Port 4317 |

OpenLP kann auf **demselben PC** oder auf einem **anderen PC im Netzwerk** laufen
(z. B. Spracherkennung auf einem stärkeren Rechner).

### 3.5 Die drei Modi

| Modus | Verhalten | Empfohlen für |
|---|---|---|
| **Prüfen** (Standard) | Erkannte Stelle erscheint als Vorschlag mit Vorschau des Verstextes. Buttons: *Live* · *In Ablauf* · *Bearbeiten* · *Verwerfen* | Normalbetrieb, Einstieg |
| **In Ablauf aufnehmen** | Stelle wird automatisch in den Ablaufplan gelegt; live geschaltet wird manuell | Techniker will nur noch klicken |
| **Direkt live** | Ab einem einstellbaren Konfidenzwert sofort live; Mindestabstand zwischen Wechseln; Not-Aus | Eingespielte Teams, kleine Gemeinden ohne Techniker |

## 4. Einbindung des Behringer X32

Aktuell: X32 per Line-In am Rechner. Empfehlungen (kommen auch in die Anleitung):

- **Nur die Predigt-Mikrofone** auf den Line-Ausgang legen (eigener Mix-Bus oder Matrix),
  **nicht** die Summe. Musik, Band und Gesang verschlechtern die Erkennung und erzeugen
  Fehltreffer.
- **Pre- oder Post-Fader?** Post-Fader ist meist sinnvoll: Wenn das Mikro zu ist, wird
  auch nichts erkannt.
- Pegel so einstellen, dass die Pegelanzeige in der App im grünen/gelben Bereich bleibt
  (nicht übersteuern).
- **Alternative:** X32 per **USB** (X-USB-Karte, 32 Kanäle) anschließen und in der App
  direkt den Kanal des Predigt-Mikros wählen – dann braucht man kein Kabel und keinen
  extra Bus. Die App unterstützt die Kanalauswahl bei Mehrkanal-Interfaces.

## 5. Installation & Verteilung

| System | Installer | Portable |
|---|---|---|
| Windows 10/11 (64 bit) | `Setup.exe` (Inno Setup, Startmenü-Eintrag, Deinstallation) | ZIP entpacken & starten |
| macOS 12+ (Intel & Apple Silicon) | `.dmg` (App in „Programme“ ziehen) | `.app` als ZIP |
| Linux (x86_64) | AppImage (ausführbar machen & starten) | `tar.gz` |

- **Portabler Modus:** Liegt neben der Programmdatei eine Datei `portable.ini`, werden
  Einstellungen, Logs und Modelle im Programmordner gespeichert (USB-Stick-tauglich).
- Zwei Varianten pro System: **„Standard“** (klein, lädt Modell beim ersten Start) und
  **„Offline“** (Modell `small` bereits enthalten, ca. +500 MB).
- Releases automatisch über GitHub Actions bei jedem Tag `vX.Y.Z`.

## 6. Datenschutz

- Alle Verarbeitung **lokal**, kein Cloud-Dienst, keine Telemetrie.
- Audio wird **nicht gespeichert** (optional abschaltbares Transkript-Log zur Fehlersuche).
- Für Gemeinden in der EU wichtig (DSGVO), wird in der Anleitung erläutert.

## 7. Projektstruktur (geplant)

```
OpenLP_speech-to-text/
├── src/openlp_stt/
│   ├── audio/          # Geräte, Kanalauswahl, Pegel, Resampling
│   ├── stt/            # Whisper-Engine, VAD, Modellverwaltung
│   ├── bible/          # Parser, Zahlwörter, Buchkatalog (de/en), Versifikation
│   ├── openlp/         # REST- und WebSocket-Client
│   ├── core/           # Pipeline, Modi, Einstellungen, portabler Modus
│   └── gui/            # Qt-Oberfläche, Übersetzungen (de/en)
├── tests/              # pytest (Parser-Testkatalog, OpenLP-Mock, Audio-Dateien)
├── packaging/          # PyInstaller-Spec, Inno Setup, DMG, AppImage
├── docs/
│   ├── de/             # Anleitung Deutsch
│   └── en/             # Guide English
└── .github/workflows/  # CI + Release-Builds
```

## 8. Meilensteine

| # | Meilenstein | Ergebnis |
|---|---|---|
| M0 | Grundgerüst | Projektstruktur, Lizenz, CI (Tests auf Win/macOS/Linux), Doku-Gerüst DE/EN |
| M1 | Bibelstellen-Parser DE | Parser + Buchkatalog + Validierung, > 300 Testsätze |
| M2 | OpenLP-Client | Kommandozeilen-Prototyp: Stelle eintippen → erscheint in OpenLP (Ablauf/live) |
| M3 | Audio + Spracherkennung | Prototyp: Live-Audio bzw. Predigtaufnahme → erkannte Stellen in der Konsole |
| M4 | GUI | Oberfläche mit Quellen-/Kanalauswahl, Pegel, 3 Modi, Vorschlagsliste, Transkript, Einstellungen |
| M5 | Paketierung | Installer + Portable für alle 3 Systeme als GitHub Release |
| M6 | Anleitung DE/EN | Installation, OpenLP-Einrichtung, X32-Routing, Bedienung, Fehlerbehebung |
| M7 | Praxistest | Test mit echten Predigtaufnahmen eurer Gemeinde, Feinschliff, Version 1.0 |
| M8 | Erweiterungen | Englisch, Zitaterkennung, Web-Fernbedienung, Predigt-Protokoll |

## 9. Risiken & Gegenmaßnahmen

| Risiko | Gegenmaßnahme |
|---|---|
| Fehltreffer (Prediger erwähnt eine Stelle nur nebenbei) | Standard-Modus „Prüfen“; Konfidenz-Schwelle; Not-Aus |
| Schwacher Präsentations-PC | Kleine Modelle, Benchmark-Assistent, Betrieb auf separatem PC im Netzwerk möglich |
| Dialekt/Akzent/schlechte Akustik | Größeres Modell wählbar, sauberes Mikrofon-Signal (siehe X32), unscharfe Buchsuche |
| Musik/Stille erzeugt Phantomtext | VAD, eigener Predigt-Bus |
| macOS blockiert unsignierte Apps | Anleitung („Rechtsklick → Öffnen“); optional später Signierung (Apple-Entwicklerkonto, ca. 99 €/Jahr) |
| Bibelübersetzung fehlt in OpenLP | Verbindungsprüfung zeigt verfügbare Übersetzungen; Hinweis in der Anleitung |
| Änderungen an der OpenLP-API | Versionsprüfung beim Verbinden, Tests gegen OpenLP 3.x |

## 10. Offene Fragen an euch

1. Welche **OpenLP-Version** und welches **Betriebssystem** nutzt ihr auf dem Präsentations-PC?
2. Läuft die neue App auf **demselben PC** wie OpenLP oder steht ein zweiter Rechner zur Verfügung? Hat einer eine NVIDIA-Grafikkarte?
3. Welche **Bibelübersetzung(en)** habt ihr in OpenLP (Luther 2017, Elberfelder, Schlachter, …)?
4. Welcher **Standard-Modus** soll beim Start aktiv sein (Vorschlag: „Prüfen“)?
5. **Lizenz:** Vorschlag **GPL-3.0** (wie OpenLP: frei, Weiterentwicklungen bleiben frei). Einverstanden?
6. **Name** der App: Arbeitstitel „OpenLP Speech-to-Text“ – oder etwas Eigenes (z. B. „Bibelstellen-Assistent“ / „VerseListener“)?
7. Soll **Englisch** für die Erkennung schon in Version 1.0 dabei sein?
8. Habt ihr eine **Aufnahme einer Predigt**, die wir (nur lokal) zum Testen verwenden dürfen?
