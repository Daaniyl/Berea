# Änderungen / Changelog

## 0.9.5 – Beta (Dezember 2026)

- **Grafikkarte (Windows):** Berea kann jetzt auf einer NVIDIA-Grafikkarte rechnen, auf AMD Radeon RX 6000/7000
  *experimentell*. Eine Bibelstelle erscheint dann etwa 1–2 statt 5–8 Sekunden nach dem Aussprechen. Auswahl im
  Installer (erkennt die Karte) oder unter *Einstellungen → Spracherkennung → Rechnen auf*. Das Zusatzpaket
  (NVIDIA ca. 1,3 GB, AMD ca. 0,4 GB) wird beim nächsten Start einmalig geladen. Klappt es nicht, rechnet Berea auf dem Prozessor.
- **Anzeige unten rechts:** „Rechnet auf: Prozessor“ bzw. „Rechnet auf: Grafikkarte (NVIDIA)“, mit dem Grund,
  falls die Grafikkarte nicht nutzbar ist.
- **Versionsnummer** klein unten rechts in der Statuszeile.

## 0.9.4 – Beta (Dezember 2026)

- **Fehler behoben (Windows mit NVIDIA-Grafikkarte):** Die Spracherkennung brach mit „cublas64_12.dll is not found“
  ab. Sie wollte automatisch auf der Grafikkarte rechnen, deren Zusatzdateien (CUDA) aber nicht im Paket sind.
  Berea prüft die Grafikkarte jetzt beim Start mit einem kurzen Probelauf und rechnet sonst auf dem Prozessor,
  auch wenn die Grafikkarte erst später ausfällt.

## 0.9.3 – Beta (Dezember 2026)

- **Online-Bibel-Modus:** Mit einer Online-Bibel in OpenLP (z. B. Luther 2017 über BibleServer) stürzte OpenLP 3.1
  ab, sobald Berea darin suchte (Fehler in OpenLP). In *Einstellungen → OpenLP → Online-Bibel* sucht Berea nicht
  mehr in OpenLP, sondern prüft die Stellen selbst und schaltet sie nur live. Mit Probe-Knopf für die Buchnamen.
  Mit OpenLP 3.1.8 und Online-Bibel nachgestellt und geprüft.
- In der Liste steht immer nur eine Stelle auf „LIVE“, auch nach einem Neu-Verbinden.

## 0.9.2 – Beta (Dezember 2026)

- **Fehler behoben (Windows, OpenLP 3.1):** OpenLP stürzte ab, wenn Berea sich verband. OpenLP 3.1 verträgt
  keine zwei Bibel-Anfragen gleichzeitig (z. B. „Verbindung testen“ in den Einstellungen, während Berea schon
  verbunden war). Berea schickt jetzt immer nur eine Anfrage auf einmal. Mit OpenLP 3.1.8 nachgestellt und geprüft.
- **Bibel wird in OpenLP gewählt:** Berea stellt die Bibel nicht mehr selbst um, weil OpenLP dabei seine
  Auswahllisten aus dem falschen Programmteil ändert. In den Einstellungen steht jetzt, welche Bibel in OpenLP
  gewählt ist.
- Beim Neu-Verbinden geht keine Stelle mehr verloren, die genau in diesem Moment erkannt wurde.

## 0.9.1 – Beta (Dezember 2026)

- **Fehler behoben (macOS):** Berea öffnete beim Start immer neue Fenster, sobald das Sprachmodell geladen
  wurde. Der Selbsttest jedes Pakets prüft das jetzt mit.
- **Ohne OpenLP:** Berea hört zu und listet die Stellen auf, auch wenn OpenLP nicht läuft. Es verbindet sich
  von selbst, sobald OpenLP gestartet wird, auch nachdem OpenLP mitten im Gottesdienst geschlossen wurde.
  Stellen von vorher lassen sich danach live zeigen. Der Hinweis „nicht erreichbar“ erscheint nur einmal.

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
- **Neues Aussehen** im Stil eines Regiepults: links Liste und Mitschrift, rechts „Jetzt auf der Leinwand“
  und die nächste Stelle unter „Bereit“ mit großem Knopf „Live zeigen (F9)“.
- **Hell- und Dunkelmodus**, umschaltbar oben rechts oder automatisch wie das Betriebssystem.
- **Verwerfen** für falsch erkannte Stellen (Knopf oder Entf-Taste).
- Erkannte Stellen werden in der Mitschrift golden markiert. Farbige Kennzeichen für den Zustand.

### Bekannte Grenzen

- Nur deutsche Predigten.
- Eine Stelle erscheint einige Sekunden nach dem Nennen (Standardmodell im Schnitt etwa 6 Sekunden).
- Falsch verstandene Buchnamen können zu falschen Stellen führen. Die Prüfung in der Bibel fängt
  nicht existierende Verse ab.
- Ohne kostenpflichtige Signatur zeigen Windows und macOS beim ersten Start eine Warnung.
