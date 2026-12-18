# Testplan für den Einsatz in der Gemeinde

*English: [../en/TEST-PLAN.md](../en/TEST-PLAN.md)*

Ziel: herausfinden, ob das Programm im echten Gottesdienst zuverlässig hilft, und was vor Version 1.0
noch verbessert werden muss. Rechnet mit **drei Schritten über zwei bis drei Wochen**.

## Schritt 1 – Technik prüfen (unter der Woche, ca. 30 Minuten)

| ✔ | Prüfung | Wie |
|---|---|---|
| ☐ | Programm startet | Installer oder portable Version, siehe [Installation](INSTALLATION.md) |
| ☐ | Selbsttest | `Berea --selbsttest bericht.txt` → letzte Zeile „ERGEBNIS: OK“ |
| ☐ | OpenLP verbunden | Einstellungen → OpenLP → **Verbindung testen** → „66 von 66 Büchern“ (oder 27 bei NT) |
| ☐ | Richtige Bibel | Die Bibel, die ihr im Gottesdienst zeigt |
| ☐ | Ton kommt an | Mischpult: eigener Bus nur mit dem Predigermikro (pre-fader), siehe [Audio](AUDIO.md). Beim Sprechen zeigt der Pegel grün, nie „ÜBERSTEUERT“ |
| ☐ | Modell geladen | Einmal **Start** drücken und warten, bis „Höre zu“ erscheint (erster Start: Download ca. 1,6 GB) |
| ☐ | Sprechprobe | Ins Predigermikro sprechen: „Wir lesen Johannes 3, Vers 16“. Die Stelle erscheint nach 3–8 Sekunden |

## Schritt 2 – Mitlaufen lassen, nur „Prüfen“ (1–2 Gottesdienste)

- Modus **Prüfen**. Nichts geht automatisch auf die Leinwand.
- Die Person an OpenLP arbeitet **wie bisher** und schaut nebenbei, ob das Programm die Stelle früher findet.
  Mit **F9** übernimmt sie die Stelle unter „Bereit“, mit Doppelklick eine andere aus der Liste.
  Falsch erkannte Stellen mit **Verwerfen** streichen.
- Nach dem Gottesdienst: **Datei → Liste speichern (CSV)**. In der Tabelle die Spalte „Richtig?“ ausfüllen
  und notieren, **welche genannten Stellen fehlen**.

Fragen, die wir beantworten wollen:

1. Wie viele der genannten Stellen wurden erkannt? Wie viele waren falsch?
2. Wie viele Sekunden nach dem Nennen kam die Stelle? (steht unten in der Statuszeile: „Verzögerung Ø …“)
3. Gab es Stellen, die nur erwähnt und nicht gelesen wurden? (z. B. „wie Paulus im Römerbrief schreibt“)
4. Hat der Rechner mitgehalten? (Warnung „kommt nicht hinterher“?)

## Schritt 3 – „Direkt live“ ausprobieren (wenn Schritt 2 überzeugt)

- Modus **Direkt live**. Die Person an OpenLP bleibt am Platz und hat den Finger auf **Esc**
  (Automatik aus).
- Gut für den Anfang: einen Prediger fragen, der Stellen deutlich nennt.
- Danach wieder die Liste speichern und dieselben Fragen beantworten, dazu:
  5. Ging etwas Falsches oder Störendes auf die Leinwand?
  6. Passt die Sperrzeit (Standard 8 Sekunden)? Passt die Mindest-Sicherheit (Standard 0,85)?

## Rückmeldung an uns

Am meisten hilft uns:

- die **CSV-Liste** mit ausgefüllter Spalte „Richtig?“
- eine kurze Notiz: Betriebssystem, Rechner (Prozessor, Arbeitsspeicher), OpenLP-Version, Name der Bibel
- bei Problemen: `bericht.txt` vom Selbsttest und `protokoll.txt` aus dem Datenordner
- wenn möglich und **mit Einverständnis des Predigers**: eine **Aufnahme** der Predigt
  (MP3 genügt). Damit können wir Fehler genau nachstellen. Das Programm selbst speichert nie Ton.

Fehler und Wünsche könnt ihr auf GitHub unter **Issues** melden. Dafür gibt es Vorlagen.

## Datenschutz im Gottesdienst

Das Programm arbeitet vollständig auf dem eigenen Rechner. Es speichert keine Aufnahme und sendet nichts ins
Internet. Die Mitschrift ist nur im Fenster sichtbar und wird beim Beenden verworfen. Gespeichert wird nur,
was ihr ausdrücklich exportiert (CSV-Liste). Es empfiehlt sich trotzdem, Prediger und Gemeindeleitung
kurz zu informieren.
