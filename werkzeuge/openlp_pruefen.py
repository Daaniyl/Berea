#!/usr/bin/env python3
"""
OpenLP-Prüfwerkzeug (Phase 0)
=============================

Prüft, ob die eigene OpenLP-Installation so funktioniert, wie die spätere
Anwendung es braucht. Benötigt nur Python 3.9+ – keine weiteren Pakete.

Was geprüft wird:
  1. Erreichbarkeit der OpenLP-Schnittstelle (Remote/API, Standard-Port 4316)
  2. Anmeldung (falls in OpenLP ein Passwort gesetzt ist)
  3. Installierte Bibeln und welche gerade ausgewählt ist
  4. Welche Buchnamen die Bibel versteht (alle 66 Bücher)
  5. Einige typische Bibelstellen
  6. Optional: eine Stelle live schalten (--live-test)

Aufruf (Beispiele):
  python openlp_pruefen.py
  python openlp_pruefen.py --host 192.168.1.20 --benutzer openlp --passwort geheim
  python openlp_pruefen.py --bibel "Luther 2017" --live-test

Ergebnis: Ausgabe auf dem Bildschirm + Datei „openlp_bericht.json“.
Bitte diese Datei an das Entwicklerteam schicken (sie enthält keine Passwörter).
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from buecher import BUECHER  # noqa: E402


class OpenLP:
    def __init__(self, host, port, timeout=10):
        self.basis = f"http://{host}:{port}/api/v2"
        self.timeout = timeout
        self.token = None

    def _anfrage(self, pfad, daten=None):
        kopf = {"Content-Type": "application/json"}
        if self.token:
            kopf["Authorization"] = self.token
        req = urllib.request.Request(
            self.basis + pfad,
            data=json.dumps(daten).encode() if daten is not None else None,
            headers=kopf,
            method="POST" if daten is not None else "GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as antwort:
                inhalt = antwort.read()
                return antwort.status, (json.loads(inhalt) if inhalt else None)
        except urllib.error.HTTPError as fehler:
            return fehler.code, None

    def system(self):
        return self._anfrage("/core/system")

    def anmelden(self, benutzer, passwort):
        status, daten = self._anfrage("/core/login", {"username": benutzer, "password": passwort})
        if status == 200 and daten and "token" in daten:
            self.token = daten["token"]
            return True
        return False

    def bibeln(self):
        return self._anfrage("/plugins/bibles/search-options")

    def bibel_waehlen(self, name):
        return self._anfrage("/plugins/bibles/search-options", {"option": "primary bible", "value": name})

    def suchen(self, stelle):
        status, daten = self._anfrage("/plugins/bibles/search?text=" + urllib.parse.quote(stelle))
        if status != 200:
            raise RuntimeError(f"Suche fehlgeschlagen (HTTP {status})")
        return daten[0][1] if daten else None  # Verstext oder None

    def live(self, stelle):
        return self._anfrage("/plugins/bibles/live", {"id": stelle})[0]

    def live_titel(self):
        status, daten = self._anfrage("/controller/live-items")
        return (daten or {}).get("title") if status == 200 else None


def kalibrieren(olp):
    """Findet für jedes Buch eine Schreibweise, die die eingestellte Bibel eindeutig versteht."""
    ergebnisse = {}
    texte = {}
    for osis, _kapitel, kandidaten in BUECHER:
        gefunden = None
        abgelehnt = []
        for name in kandidaten:
            text = olp.suchen(f"{name} 1:1")
            if not text:
                continue
            # Mehrdeutig? Dann enthält der Text den Vers 1:1 eines bereits gefundenen anderen Buchs.
            mehrdeutig = any(t and t != text and t in text for t in texte.values())
            if mehrdeutig:
                abgelehnt.append(name)
                continue
            gefunden = name
            texte[osis] = text
            break
        ergebnisse[osis] = {"name": gefunden, "mehrdeutig_abgelehnt": abgelehnt}
    # Zweiter Durchgang: Namen, die andere Bücher mit einschließen (z. B. „Phil“ → Philipper + Philemon)
    for osis, eintrag in ergebnisse.items():
        if osis in texte and any(t != texte[osis] and t in texte[osis] for o, t in texte.items() if o != osis):
            eintrag["warnung"] = "liefert evtl. mehrere Bücher"
    # Dritter Durchgang: Ist der gefundene Name Anfang einer Schreibweise eines anderen Buchs,
    # das NICHT gefunden wurde (z. B. „Phil“ und Philemon heißt in der Bibel „Philem“)?
    for osis, eintrag in ergebnisse.items():
        name = eintrag["name"]
        if not name:
            continue
        for anderes, _k, kandidaten in BUECHER:
            if anderes != osis and not ergebnisse[anderes]["name"] and \
                    any(k.lower().startswith(name.lower()) for k in kandidaten):
                eintrag["warnung"] = f"liefert evtl. auch {anderes}"
    return ergebnisse


BEISPIELE = [
    ("Johannes", "John", "3:16", "ein Vers"),
    ("Johannes", "John", "3:16-18", "Bereich"),
    ("Römer", "Rom", "8:28,31", "Aufzählung"),
    ("Psalm", "Ps", "23", "ganzes Kapitel"),
    ("1. Korinther", "1Cor", "13:4-7", "Buch mit Nummer"),
    ("Johannes", "John", "3,16", "deutsche Komma-Schreibweise (wird FALSCH verstanden)"),
    ("Johannes", "John", "30:1", "ungültiges Kapitel – muss leer sein"),
]


def main():
    if hasattr(sys.stdout, "reconfigure"):  # Windows-Konsole: Umlaute/Pfeile sicher ausgeben
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description="Prüft die OpenLP-Schnittstelle für die Bibelstellen-Erkennung.")
    p.add_argument("--host", default="127.0.0.1", help="Rechner, auf dem OpenLP läuft (Standard: dieser Rechner)")
    p.add_argument("--port", type=int, default=4316, help="Port der OpenLP-Schnittstelle (Standard: 4316)")
    p.add_argument("--benutzer", default="", help="Benutzername, falls in OpenLP ein Passwort gesetzt ist")
    p.add_argument("--passwort", default="", help="Passwort, falls in OpenLP gesetzt")
    p.add_argument("--bibel", default="", help="Diese Bibel für den Test auswählen (Name wie in OpenLP)")
    p.add_argument("--live-test", action="store_true", help="Zum Schluss Johannes 3:16 live schalten")
    p.add_argument("--bericht", default="openlp_bericht.json", help="Dateiname für den Bericht")
    a = p.parse_args()

    bericht = {"host": a.host, "port": a.port}
    olp = OpenLP(a.host, a.port)

    print(f"1) Verbindung zu OpenLP ({a.host}:{a.port}) …")
    try:
        status, system = olp.system()
    except (urllib.error.URLError, OSError) as fehler:
        print(f"   ✗ Keine Verbindung: {fehler}")
        print("   → Läuft OpenLP? Ist unter Einstellungen → Fernsteuerung/Remote die Schnittstelle aktiv?")
        print("   → Stimmen Rechner-Adresse und Port? Blockiert eine Firewall den Port?")
        return 1
    print(f"   ✓ Verbunden. API-Version {system.get('api_version')}, Revision {system.get('api_revision')}")
    bericht["system"] = system

    print("2) Anmeldung …")
    if system.get("login_required"):
        if not (a.benutzer and a.passwort):
            print("   ✗ OpenLP verlangt eine Anmeldung. Bitte --benutzer und --passwort angeben.")
            return 1
        if not olp.anmelden(a.benutzer, a.passwort):
            print("   ✗ Anmeldung fehlgeschlagen – Benutzer/Passwort prüfen.")
            return 1
        print("   ✓ Angemeldet.")
    else:
        print("   ✓ Keine Anmeldung nötig.")
    bericht["anmeldung_noetig"] = bool(system.get("login_required"))

    print("3) Bibeln …")
    _, optionen = olp.bibeln()
    liste = optionen[0]["list"] if optionen else []
    gewaehlt = optionen[0]["selected"] if optionen else ""
    bericht["bibeln"] = liste
    if not liste:
        print("   ✗ Keine Bibel gefunden. Ist das Bibel-Modul in OpenLP aktiv und eine Bibel importiert?")
        return 1
    for name in liste:
        print(f"   {'→' if name == gewaehlt else ' '} {name}")
    if a.bibel:
        if a.bibel not in liste:
            print(f"   ✗ Bibel „{a.bibel}“ nicht gefunden.")
            return 1
        olp.bibel_waehlen(a.bibel)
        gewaehlt = a.bibel
        print(f"   ✓ „{gewaehlt}“ ausgewählt.")
    bericht["bibel"] = gewaehlt

    print(f"4) Buchnamen der Bibel „{gewaehlt}“ prüfen (66 Bücher, dauert einige Sekunden) …")
    kal = kalibrieren(olp)
    bericht["buchnamen"] = kal
    fehlend = [o for o, e in kal.items() if not e["name"]]
    warnungen = [o for o, e in kal.items() if e.get("warnung")]
    print(f"   ✓ {66 - len(fehlend)} von 66 Büchern gefunden.")
    if fehlend:
        print(f"   ! Nicht gefunden: {', '.join(fehlend)} (evtl. fehlt das Buch in dieser Bibel oder es heißt anders)")
    if warnungen:
        print(f"   ! Mehrdeutig: {', '.join(warnungen)}")

    print("5) Beispielstellen …")
    bericht["beispiele"] = []
    for buch_de, osis, stelle, art in BEISPIELE:
        name = kal.get(osis, {}).get("name") or buch_de
        ref = f"{name} {stelle}"
        text = olp.suchen(ref)
        kurz = (text[:70] + "…") if text and len(text) > 70 else text
        print(f"   {ref:24} [{art}]\n      → {kurz or '(nichts gefunden)'}")
        bericht["beispiele"].append({"stelle": ref, "art": art, "gefunden": bool(text), "laenge": len(text or "")})

    if a.live_test:
        name = kal.get("John", {}).get("name") or "Johannes"
        print(f"6) Live-Test: „{name} 3:16“ wird jetzt auf der Leinwand angezeigt …")
        status = olp.live(f"{name} 3:16")
        titel = None
        for _ in range(10):  # OpenLP schaltet asynchron um – kurz warten
            time.sleep(0.5)
            titel = olp.live_titel()
            if titel and "3:16" in titel:
                break
        ok = status == 204 and titel and "3:16" in titel
        print(f"   {'✓' if ok else '✗'} Antwort {status}, live angezeigt: {titel}")
        bericht["live_test"] = {"status": status, "titel": titel}

    Path(a.bericht).write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nBericht gespeichert: {Path(a.bericht).resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
