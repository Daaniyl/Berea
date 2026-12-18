# Phase 0 – Ergebnisse der Machbarkeitsprüfung

Stand: 18.12.2026 · Getestet mit OpenLP (aktueller Entwicklungsstand, Quellcode identisch mit Release **3.1.8**
in allen hier relevanten Teilen) und faster-whisper 1.2.1.

**Kurzfassung:** Das Vorhaben ist machbar. Die OpenLP-Schnittstelle reicht aus,
die Offline-Spracherkennung ist schnell und genau genug. Es gibt **drei wichtige
Stolpersteine**, die wir jetzt kennen und im Design berücksichtigen.

---

## 1. OpenLP-Schnittstelle

### Testaufbau
OpenLP wurde aus dem offiziellen Quellcode ohne Bildschirm gestartet, mit einer selbst erzeugten
Test-Bibel (66 Bücher, Luther-Buchnamen, Platzhaltertexte – keine echte Übersetzung).
Alle Aufrufe wurden echt über HTTP getestet.

### Bestätigte Funktionen

| Aufruf | Ergebnis |
|---|---|
| `GET /api/v2/core/system` | ✅ liefert API-Version 2, Revision 7, ob Anmeldung nötig ist, WebSocket-Port 4317 |
| `POST /api/v2/core/login` | ✅ mit Benutzer/Passwort → Token; ohne Token bei aktivem Passwort: HTTP 401 |
| `GET /api/v2/plugins/bibles/search-options` | ✅ Liste der installierten Bibeln + aktuell gewählte |
| `POST /api/v2/plugins/bibles/search-options` | ✅ Bibel umschalten |
| `GET /api/v2/plugins/bibles/search?text=…` | ✅ liefert Verstext – **leer bei ungültiger Stelle** (z. B. Johannes 30:1) |
| `POST /api/v2/plugins/bibles/live` | ✅ Stelle erscheint sofort live (geprüft über `/controller/live-items`) |
| `GET /api/v2/service/items`, `/controller/live-items` | ✅ Ablaufplan und Live-Anzeige auslesen |
| `POST /api/v2/plugins/bibles/add` | ⚠️ **bringt OpenLP zum Absturz** – siehe Stolperstein 3 |

### Stolperstein 1: Schreibweise der Stelle
OpenLP versteht als Trenner zwischen Kapitel und Vers **nur den Doppelpunkt** – auch in der deutschen Version.

| Gesendet | OpenLP versteht |
|---|---|
| `Johannes 3:16` | ✅ Johannes 3, Vers 16 |
| `Johannes 3:16-18` | ✅ Verse 16 bis 18 |
| `Römer 8:28,31` | ✅ Vers 28 und Vers 31 |
| `Psalm 23` | ✅ ganzes Kapitel |
| `Johannes 3,16` | ❌ **ganzes Kapitel 3 und ganzes Kapitel 16** |
| `Johannes 3 vers 16` | ❌ nichts |

→ Die Anwendung sendet immer `Buch Kapitel:Vers-Vers`. In der Oberfläche zeigen wir trotzdem
die deutsche Schreibweise „Joh 3,16“ an.

### Stolperstein 2: Buchnamen hängen von der Bibel ab
OpenLP sucht den Buchnamen als **Anfang** des Namens, der in der jeweiligen Bibel gespeichert ist.
„Johannes“ und „Joh“ funktionieren bei einer Luther-Bibel, „1 Korinther“ (ohne Punkt), „1Kor“,
„Genesis“ oder „John“ dagegen nicht. Bei einer anderen Übersetzung kann es genau umgekehrt sein.
Außerdem nimmt OpenLP **alle** passenden Bücher: „Phil“ kann Philipper **und** Philemon liefern.

→ **Lösung (umgesetzt im Prüfwerkzeug):** Beim Verbinden probiert die Anwendung für jedes der 66 Bücher
mehrere Schreibweisen aus (`werkzeuge/buecher.py`), merkt sich die passende und erkennt Mehrdeutigkeiten.
Dauert wenige Sekunden und wird pro Bibel gespeichert. Getestet: 66 von 66 Büchern gefunden,
absichtlich mehrdeutige Namen werden gemeldet.

### Stolperstein 3: „In den Ablaufplan aufnehmen“ stürzt ab (Fehler in OpenLP)
`POST /api/v2/plugins/bibles/add` führte im Test **jedes Mal zum Absturz** von OpenLP (Segmentation fault).

Ursache (im Quellcode gefunden und durch Gegentest bestätigt): Bei „add“ erzeugt OpenLP
Qt-Oberflächenelemente (`QListWidgetItem`) im Thread des Webservers statt im Hauptthread
(`openlp/core/api/versions/v2/plugins.py`, Funktion `add` → `create_item_from_id`).
Bei „live“ passiert dasselbe korrekt über ein Signal im Hauptthread – darum funktioniert „live“.
Mit einer kleinen Korrektur (Aufruf in den Hauptthread verlegt) lief „add“ im Test fehlerfrei:
Römer 8:28 und Psalm 23:1-3 erschienen im Ablaufplan.

Ob der Absturz auf einem normalen Windows-/Mac-PC mit Bildschirm genauso auftritt, ist noch offen
(solche Thread-Fehler treten oft nur manchmal auf). **Das ist eine der Fragen an euch** – siehe unten.

→ **Konsequenz für die Planung:**
- Modus „Prüfen“ wird **in unserer Anwendung** umgesetzt: erkannte Stellen landen in einer Vorschlagsliste
  im Programm, ein Klick schaltet sie über das sichere „live“ auf die Leinwand. Das ist ohnehin schneller.
- Modus „In OpenLP-Ablauf aufnehmen“ bieten wir nur an, wenn er bei euch stabil läuft, und melden
  den Fehler an das OpenLP-Team (Entwurf: [openlp-fehlerbericht.md](openlp-fehlerbericht.md)).

### Weitere Beobachtungen
- `live` und `add` antworten **immer** mit „204 OK“, auch wenn die Stelle nicht existiert. Deshalb prüft die
  Anwendung jede Stelle vorher mit `search` – ungültige Stellen werden nie gesendet.
- Die Bibel wird über die in OpenLP gewählte „Hauptbibel“ bestimmt. Die Anwendung kann sie anzeigen und umschalten.
- Die Anwendung kann problemlos auf einem **zweiten Rechner** im Netzwerk laufen.

---

## 2. Spracherkennung

### Testaufbau
Mangels echter Predigtaufnahme: eine künstliche Predigt (53 s, Computerstimme „espeak-ng“) mit
sechs Bibelstellen in typischer gesprochener Form („Johannes Kapitel drei, Vers sechzehn“,
„die Verse achtundzwanzig bis dreißig“, „im ersten Korintherbrief“, „Psalm dreiundzwanzig“, …).
Eine Computerstimme ist **deutlich schwerer** zu verstehen als ein echter Prediger – die echten Werte werden besser sein.
Rechner: Server-CPU mit 4 Kernen, 2,3 GHz, ohne Grafikkarte (vergleichbar mit einem einfachen Büro-PC).

### Ergebnisse

| Modell | Größe | Rechenzeit für 53 s | Zeit pro 8-s-Abschnitt (live) | Qualität |
|---|---|---|---|---|
| Vosk (klein, deutsch) | 45 MB | 4,5 s | – | ❌ unbrauchbar („Römerbrief“ → „in höhe über brief“) |
| Whisper `small` | 0,5 GB | 9,4 s | 1,7 s | ~ gut, einige Fehler („Psalm 23“ → „Verse 23“) |
| Whisper `medium` | 1,5 GB | 23,8 s | – | gut |
| **Whisper `large-v3-turbo`** | 1,6 GB | **10,0 s** | **3,4 s** | ✅ **sehr gut** – 5 von 6 Stellen wörtlich korrekt |

Wichtige Erkenntnisse:
- **Zahlen kommen bereits als Ziffern**: „Kapitel drei, Vers sechzehn“ → „Kapitel 3, Vers 16“;
  „die Verse achtundzwanzig bis dreißig“ → „die Verse 28 bis 30“. Das vereinfacht die Erkennung stark.
- Einziger Fehler bei `large-v3-turbo`: „Philipper“ → „Philippa“ (Aussprache der Computerstimme).
  → Unscharfe Suche bei Buchnamen ist nötig (war ohnehin geplant).
- „Wie Johannes sagte …“ wurde korrekt erkannt – ohne Zahl darf das **keine** Stelle ergeben (wie geplant).
- Verzögerung live: Ein Satz wird nach dem Aussprechen in ca. **2–4 Sekunden** erkannt.

→ **Entscheidungen:**
- Standardmodell **`large-v3-turbo`**, für schwache PCs `small` wählbar.
- **Vosk wird gestrichen** – die Qualität reicht nicht.
- Die Bibelbuch-Vorgabe (Prompt) brachte in diesem Test keinen messbaren Vorteil; wir prüfen das mit echten Aufnahmen erneut.
- Technischer Hinweis: faster-whisper 1.2.1 läuft nur mit PyAV < 16 (neuere Version bricht) → Version festschreiben.

---

## 3. Was wir von euch brauchen

1. **`werkzeuge/openlp_pruefen.py` bei euch laufen lassen** (Anleitung: [werkzeuge/LIESMICH.md](../werkzeuge/LIESMICH.md))
   und den Bericht `openlp_bericht.json` zurückschicken. Damit sehen wir, ob eure Bibeln alle Buchnamen verstehen.
2. **Eine echte Predigtaufnahme** (10–30 Minuten, gern auch nur ein Ausschnitt mit Bibelstellen) –
   oder das Werkzeug `sprache_testen.py` bei euch mit `--aufnahme` direkt am X32-Eingang laufen lassen.
   Daran testen wir Genauigkeit und eure Rechnerleistung.
3. **Optional:** In OpenLP einmal testen, ob „In den Ablaufplan aufnehmen“ über die Fernsteuerung abstürzt
   (z. B. über die Web-Fernbedienung oder Handy-App: Bibelstelle suchen → „Zum Ablauf hinzufügen“).
4. Weiterhin offen aus der Planung: Name, Lizenz, Betriebssystem/OpenLP-Version, Bibelübersetzungen.
