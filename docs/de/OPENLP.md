# Anbindung an OpenLP

*English: [../en/OPENLP.md](../en/OPENLP.md)*

Die Anwendung steuert OpenLP über dessen offizielle Fernsteuerungs-Schnittstelle.
OpenLP selbst wird nicht verändert und braucht keine Zusatzprogramme.

## 1. In OpenLP einstellen (einmalig)

1. **Fernsteuerung aktivieren:** *Einstellungen → Erweiterungen verwalten → „Fernsteuerung“ (Remote)*
   auf **aktiv** stellen. Ab OpenLP 3 ist sie meist schon aktiv.
2. **Port prüfen:** *Einstellungen → OpenLP konfigurieren → Fernsteuerung*. Standard ist **4316**.
   Dort steht auch die Adresse des Rechners, die ihr für einen zweiten PC braucht.
3. **Passwort (empfohlen, wenn OpenLP im Gemeindenetz erreichbar ist):** Im gleichen Dialog
   „Benutzer-Authentifizierung“ einschalten und Benutzername und Passwort setzen.
4. **Bibel:** Mindestens eine Bibel muss in OpenLP importiert sein. Die Anwendung nimmt die
   Bibel, die in OpenLP als „primäre Bibel“ gewählt ist. Eine andere Übersetzung wählt ihr **in OpenLP**
   (Bereich „Bibeln“). Berea stellt die Bibel nicht selbst um, weil OpenLP dabei abstürzen kann.
   `--bibel` prüft nur, ob die richtige Bibel gewählt ist.
5. Wie die Verse auf der Leinwand aussehen (ein Vers pro Folie, Versnummern, Design), stellt ihr
   wie gewohnt in OpenLP ein. Die Anwendung ändert daran nichts.

**Zweiter Rechner:** Die Anwendung kann auch auf einem anderen PC im selben Netzwerk laufen.
Das entlastet den Präsentationsrechner. Dann `--adresse 192.168.1.20` (Adresse des OpenLP-Rechners)
angeben und in der Firewall des OpenLP-Rechners den Port 4316 freigeben.

## 2. Verbindung testen

```
python -m bibleref openlp
python -m bibleref openlp --adresse 192.168.1.20 --benutzer openlp --passwort geheim --bibel "Luther 2017"
python -m bibleref openlp --live-test
```

Die Anwendung prüft die Verbindung und meldet sich an. Danach **lernt sie die Bibel kennen**:

- **Buchnamen:** OpenLP versteht nur die Buchnamen, die in der jeweiligen Bibel stehen, zum Beispiel
  „Johannes“, „Joh“ oder „John“. Die Anwendung probiert für alle 66 Bücher aus, welche Schreibweise
  **genau ein** Buch findet. Das verhindert zum Beispiel, dass „Phil“ auch den Philemonbrief trifft.
  Eine deutsche Bibel mit **englischen Buchnamen** („John“, „1 Kings“, „Song of Solomon“) geht
  genauso: Der Prediger sagt „Johannes 3,16“, Berea schickt „John 3:16“ an OpenLP.
- **Trennzeichen:** Standard ist „Johannes 3:16-18,20“. Wer in OpenLP unter *Einstellungen → Bibeln*
  eigene Trennzeichen eingestellt hat, wird automatisch erkannt.

Das dauert etwa eine Sekunde. Bücher, die in einer Bibel fehlen (z. B. ein reines Neues Testament),
werden angezeigt.

`--live-test` schaltet zum Schluss Johannes 3,16 live. Achtung: Das erscheint auf der Leinwand!

## Online-Bibeln (BibleServer, BibleGateway, Crosswalk)

Lädt OpenLP die Bibel aus dem Internet (z. B. Luther 2017 über BibleServer), **stürzt OpenLP 3.1 ab**, sobald
ein anderes Programm darin sucht. Das ist ein Fehler in OpenLP (siehe [Fehlerbericht](../openlp-fehlerbericht.md)).
Für solche Bibeln gibt es in Berea den **Online-Bibel-Modus**:

1. *Einstellungen → OpenLP*: Häkchen bei **„Online-Bibel in OpenLP“** setzen.
2. **Probe: Johannes 3,16 live zeigen** klicken. Erscheint der Vers in OpenLP, passt alles.
   Wenn nicht, bei **Buchnamen** „Deutsch“ wählen und die Probe wiederholen. „Deutsch“ braucht ihr nur, wenn in
   OpenLP unter *Einstellungen → Bibeln* die Buchnamen auf „Programmsprache“ stehen.

In diesem Modus sucht Berea nie in OpenLP. Es prüft die Stellen selbst (gibt es das Kapitel, gibt es so viele
Verse?) und schickt sie nur zum Live-Schalten. Das macht OpenLP genauso, als hättet ihr die Stelle selbst eingegeben.
Unterschiede zum normalen Modus:

- Die Prüfung ist etwas großzügiger: Ein Vers, den es knapp nicht gibt (z. B. Vers 20 in einem Kapitel mit
  18 Versen), wird trotzdem gesendet. OpenLP zeigt dann nichts Neues an.
- Den Bibeltext seht ihr in OpenLP, nicht in Berea.
- OpenLP braucht während des Gottesdienstes Internet, um neue Kapitel zu laden.

Mit einer importierten Bibel (z. B. Luther 1912, Schlachter 1951, Elberfelder 1905) braucht ihr diesen Modus nicht.

## 3. Die drei Modi

Ihr startet sie mit `live` oder `datei` und dem Zusatz `--openlp`:

```
python -m bibleref live --geraet 3 --kanal 1 --openlp --modus pruefen
python -m bibleref live --geraet 3 --kanal 1 --openlp --modus live
```

### Prüfen (Standard)

Jede erkannte Stelle wird in OpenLP nachgeschlagen und als **nummerierter Vorschlag** angezeigt,
zusammen mit dem Anfang des Bibeltextes. Gezeigt wird nur, was ihr auswählt:

| Eingabe | Wirkung |
|---|---|
| `3` + Enter | Vorschlag 3 live schalten |
| Enter | den neuesten Vorschlag live schalten |
| `a 3` + Enter | Vorschlag 3 in den Ablauf aufnehmen (experimentell, siehe unten) |

Das ist der sichere Einstieg: Die Arbeit des Suchens entfällt, aber ein Mensch entscheidet.

### Direkt live

Stellen mit hoher **Sicherheit** (ab 0,85, einstellbar mit `--schwelle`) gehen sofort live.
Damit nichts Falsches oder Unruhiges auf der Leinwand passiert, gelten diese Regeln:

- **Nur gültige Stellen:** Jede Stelle wird zuerst in der Bibel nachgeschlagen. Gibt es den Vers
  nicht (etwa 1Kor 13,23 wegen eines Hörfehlers), wird sie verworfen.
- **Sperrzeit** (Standard 8 Sekunden, `--sperrzeit`): Eine automatisch gezeigte Stelle bleibt mindestens
  so lange stehen. Kommt in dieser Zeit eine neue Stelle, **wartet** sie und erscheint danach.
  Kommen mehrere, gewinnt die neueste. Eine Präzisierung („Psalm 23“ … „Vers 4“) ersetzt sofort.
- **Lieder bleiben stehen:** Läuft in OpenLP gerade ein Lied, eine Präsentation oder ein Bild,
  schaltet die Automatik **nicht** darüber. Die Stelle wird nur vorgeschlagen.
  Wer das nicht will, setzt `--auch-ueber-lieder`.
- **Automatik anhalten:** `p` + Enter hält die Automatik an und lässt sie wieder laufen.
  Das ist zum Beispiel für das Gebet oder die Abkündigungen gedacht.
- Unsichere Stellen (etwa nur „Römer 8“ ohne Vers) bleiben Vorschläge. Ihr könnt sie
  mit der Nummer live schalten.

### In den Ablauf aufnehmen (experimentell)

Gedacht war, erkannte Stellen in den OpenLP-Ablaufplan zu legen. **OpenLP bis mindestens Version 3.1
stürzt dabei ab.** Das ist ein Fehler in OpenLP, siehe [Fehlerbericht](../openlp-fehlerbericht.md).
Der Modus lässt sich deshalb nur mit `--experimentell` starten und ist **nicht für den Gottesdienst gedacht**.

## 4. Was angezeigt wird

```
        ➜ Röm 8,28–30        → OpenLP: Römer 8:28-30      Sicherheit 0.98 [direkt]
        [2] Röm 8,28–30: LIVE  „Wir wissen aber, dass denen, die Gott lieben …“
        [3] 1Kor 13: neu – nicht sicher genug (0.78)
        [3] 1Kor 13: ersetzt
        [4] 1Kor 13,7: LIVE
        [5] Phil 4,13: neu – wartet – vorherige Stelle bleibt noch kurz stehen
        [9] 1Kor 13,23: ungültig – Diese Stelle gibt es in der Bibel nicht.
```

| Zustand | Bedeutung |
|---|---|
| neu | Vorschlag, noch nicht gezeigt |
| LIVE | wird in OpenLP angezeigt |
| ersetzt | eine genauere Stelle folgte („1Kor 13“ → „1Kor 13,7“) |
| ungültig | die Bibel kennt diesen Vers nicht (meist ein Hörfehler) |
| Buch fehlt | das Buch ist in der gewählten Bibel nicht enthalten |

## 5. Probleme

| Meldung | Lösung |
|---|---|
| „Keine Verbindung zu OpenLP“ | Läuft OpenLP? Ist die Fernsteuerung aktiv? Stimmen Adresse und Port? Firewall? |
| „OpenLP verlangt eine Anmeldung“ | `--benutzer` und `--passwort` angeben (wie in OpenLP eingestellt) |
| „Anmeldung fehlgeschlagen“ | Benutzername oder Passwort falsch |
| „OpenLP versteht keine Versangaben …“ | In OpenLP unter *Einstellungen → Bibeln* die Trennzeichen auf Standard zurücksetzen |
| Buch „nicht eindeutig gefunden“ | Die Bibel benennt das Buch ungewöhnlich. Bitte meldet uns den Namen der Bibel |

Die Anbindung wurde mit OpenLP 3.1 (Schnittstelle Version 2) getestet. OpenLP 2.x wird nicht unterstützt.
