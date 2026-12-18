# Änderungen / Changelog

## 0.9.0 – Beta (Dezember 2026)

Erste vollständige Version für den Test in Gemeinden.

- **Erkennung** gesprochener Bibelstellen in deutschen Predigten: alle 66 Bücher mit Varianten
  („erstes Buch Mose“, „Römerbrief“, „Genesis“), Zahlwörter, Bereiche, Aufzählungen, „ab Vers“,
  Angaben über Kapitelgrenzen, Kontext („und in Vers 7“), Ordnungszahlen („der dreiundzwanzigste Psalm“),
  typische Hörfehler („Philippa“). Sicherheitswert für jede Erkennung.
- **Audio:** jeder Eingang des Rechners, Kanalwahl (z. B. X32 über X-USB), Pegelanzeige,
  Sprechpausen-Erkennung (Silero), Spracherkennung offline mit faster-whisper.
- **OpenLP:** Verbindung über die Fernsteuerung (API v2), Anmeldung, Bibelauswahl, automatisches
  Lernen der Buchnamen und Trennzeichen, Prüfung jeder Stelle in der Bibel.
  Modi „Prüfen“ und „Direkt live“ (mit Sicherheitsschwelle, Sperrzeit, Schutz für laufende Lieder,
  Not-Aus). „In den Ablauf“ nur experimentell, weil OpenLP dabei abstürzt.
- **Oberfläche** auf Deutsch und Englisch, Tastenkürzel F9 und Esc, Testmodus mit Audiodatei,
  Liste als CSV speichern.
- **Pakete:** Windows-Installer und portable ZIP, macOS (Apple-Chip und Intel), Linux portabel.
  Selbsttest (`--selbsttest`).
- **Lizenz:** GNU GPL Version 3 oder neuer (wie OpenLP).
- **Name:** Das Programm heißt jetzt **Berea** (Apostelgeschichte 17,11).

### Bekannte Grenzen

- Nur deutsche Predigten.
- Eine Stelle erscheint einige Sekunden nach dem Nennen (Standardmodell im Schnitt etwa 6 Sekunden).
- Falsch verstandene Buchnamen können zu falschen Stellen führen. Die Prüfung in der Bibel fängt
  nicht existierende Verse ab.
- Ohne kostenpflichtige Signatur zeigen Windows und macOS beim ersten Start eine Warnung.
