#!/usr/bin/env python3
"""
Spracherkennungs-Test (Phase 0)
===============================

Testet die Offline-Spracherkennung (Whisper) mit einer echten Predigt –
entweder aus einer Audiodatei oder live vom Audioeingang (z. B. X32 per Line-In).

Installation (einmalig):
  pip install faster-whisper sounddevice numpy "av<16"

Aufruf (Beispiele):
  python sprache_testen.py --geraete                       # Audioeingänge auflisten
  python sprache_testen.py predigt.mp3                     # Datei auswerten
  python sprache_testen.py predigt.mp3 --modell medium     # genaueres Modell
  python sprache_testen.py --aufnahme 60 --geraet 3        # 60 s vom Eingang Nr. 3 aufnehmen und auswerten
  python sprache_testen.py --aufnahme 60 --geraet 3 --kanal 2   # nur rechter Kanal

Beim ersten Start wird das Modell aus dem Internet geladen (small ≈ 0,5 GB).

Ausgabe: Text mit Zeitangaben, Geschwindigkeit und die erkannten Bibelstellen
(mit derselben Erkennung wie die spätere Anwendung). Ergebnis zusätzlich in „sprache_bericht.json“.
Es wird KEINE Aufnahme gespeichert, außer mit --speichern.
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from bibleref import Detector  # noqa: E402

ABTASTRATE = 16000

# Hinweis für Whisper: typische Wörter einer Predigt mit Bibelstellen.
# Hilft bei der Schreibweise von Buchnamen (z. B. „Philipper“ statt „Filipper“).
VORGABE = (
    "Predigt im Gottesdienst. Wir lesen aus Johannes Kapitel 3, Vers 16. "
    "Römer 8, Verse 28 bis 30. Erster Korinther 13. Psalm 23. 1. Mose 1, 1. "
    "Matthäus, Markus, Lukas, Apostelgeschichte, Epheser, Philipper, Kolosser, "
    "Hebräer, Jakobus, Petrus, Offenbarung, Jesaja, Jeremia, Hesekiel, Sprüche."
)


def geraete_auflisten():
    import sounddevice as sd
    print("Audioeingänge:")
    for nr, g in enumerate(sd.query_devices()):
        if g["max_input_channels"] > 0:
            api = sd.query_hostapis(g["hostapi"])["name"]
            print(f"  [{nr:2}] {g['name']}  ({g['max_input_channels']} Kanäle, {api})")


def aufnehmen(sekunden, geraet, kanal):
    import numpy as np
    import sounddevice as sd
    info = sd.query_devices(geraet, "input")
    kanaele = int(info["max_input_channels"])
    rate = int(info["default_samplerate"])
    if kanal and kanal > kanaele:
        sys.exit(f"Gerät hat nur {kanaele} Kanäle.")
    print(f"Aufnahme {sekunden} s von „{info['name']}“ ({rate} Hz, Kanal {kanal or 'alle (gemischt)'}) …")
    daten = sd.rec(int(sekunden * rate), samplerate=rate, channels=kanaele, dtype="float32", device=geraet)
    for rest in range(sekunden, 0, -1):
        pegel = float(np.abs(daten[: max(1, int((sekunden - rest) * rate))]).max()) if rest < sekunden else 0.0
        print(f"\r  noch {rest:3} s   Spitzenpegel bisher: {pegel:4.2f} {'(ÜBERSTEUERT!)' if pegel >= 0.99 else ''}   ",
              end="", flush=True)
        time.sleep(1)
    sd.wait()
    print()
    mono = daten[:, kanal - 1] if kanal else daten.mean(axis=1)
    if rate != ABTASTRATE:  # einfache Umrechnung auf 16 kHz
        x_alt = np.linspace(0, 1, len(mono), endpoint=False)
        x_neu = np.linspace(0, 1, int(len(mono) * ABTASTRATE / rate), endpoint=False)
        mono = np.interp(x_neu, x_alt, mono).astype("float32")
    spitze = float(np.abs(mono).max())
    print(f"Spitzenpegel: {spitze:.2f}" + ("  → zu leise, Pegel am Pult erhöhen" if spitze < 0.05 else ""))
    return mono


def main():
    if hasattr(sys.stdout, "reconfigure"):  # Windows-Konsole: Umlaute/Pfeile sicher ausgeben
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description="Testet die Offline-Spracherkennung mit einer Predigt.")
    p.add_argument("datei", nargs="?", help="Audiodatei (mp3, wav, m4a, …)")
    p.add_argument("--geraete", action="store_true", help="Audioeingänge auflisten und beenden")
    p.add_argument("--aufnahme", type=int, metavar="SEK", help="So viele Sekunden vom Audioeingang aufnehmen")
    p.add_argument("--geraet", type=int, help="Nummer des Audioeingangs (siehe --geraete)")
    p.add_argument("--kanal", type=int, default=0, help="Nur diesen Kanal verwenden (1 = links, 2 = rechts, …)")
    p.add_argument("--speichern", metavar="WAV", help="Aufnahme zusätzlich als WAV-Datei speichern")
    p.add_argument("--modell", default="small",
                   help="tiny, base, small (Standard), medium, large-v3-turbo, large-v3")
    p.add_argument("--sprache", default="de", help="Sprache der Predigt (de, en, ru, …)")
    p.add_argument("--threads", type=int, default=0, help="CPU-Kerne (0 = automatisch)")
    p.add_argument("--ohne-vorgabe", action="store_true", help="Whisper keine Bibelbuch-Vorgabe geben (Vergleich)")
    p.add_argument("--bericht", default="sprache_bericht.json")
    a = p.parse_args()

    if a.geraete:
        geraete_auflisten()
        return 0
    if not a.datei and not a.aufnahme:
        p.print_help()
        return 1

    if a.aufnahme:
        audio = aufnehmen(a.aufnahme, a.geraet, a.kanal)
        dauer = len(audio) / ABTASTRATE
        if a.speichern:
            import wave
            import numpy as np
            with wave.open(a.speichern, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(ABTASTRATE)
                w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
            print(f"Gespeichert: {a.speichern}")
    else:
        from faster_whisper.audio import decode_audio
        audio = decode_audio(a.datei, sampling_rate=ABTASTRATE)
        dauer = len(audio) / ABTASTRATE

    from faster_whisper import WhisperModel
    print(f"Lade Modell „{a.modell}“ (beim ersten Mal Download) …")
    t0 = time.time()
    modell = WhisperModel(a.modell, device="auto", compute_type="int8", cpu_threads=a.threads)
    ladezeit = time.time() - t0

    print(f"Erkenne {dauer:.0f} s Audio …\n")
    t0 = time.time()
    segmente, info = modell.transcribe(
        audio, language=a.sprache, vad_filter=True, beam_size=5,
        initial_prompt=None if a.ohne_vorgabe else VORGABE,
    )
    erkennung = Detector()
    zeilen, treffer = [], []
    for s in segmente:
        text = s.text.strip()
        print(f"[{int(s.start // 60):02}:{s.start % 60:04.1f}] {text}")
        zeilen.append({"start": round(s.start, 1), "ende": round(s.end, 1), "text": text})
        for d in erkennung.feed(text, s.start):
            art = "direkt" if d.kind == "direct" else "Kontext"
            print(f"        ➜ {d.reference.display():16} OpenLP: {d.reference.to_openlp():26} "
                  f"Sicherheit {d.confidence:.2f} [{art}]")
            treffer.append({"zeit": round(s.start, 1), "stelle": d.reference.display(),
                            "openlp": d.reference.to_openlp(), "sicherheit": d.confidence, "art": d.kind,
                            "text": text})
    rechenzeit = time.time() - t0
    faktor = rechenzeit / dauer if dauer else 0

    print("\n" + "=" * 70)
    print(f"Modell: {a.modell}   Ladezeit: {ladezeit:.1f} s   Audio: {dauer:.0f} s   Rechenzeit: {rechenzeit:.1f} s")
    print(f"Echtzeitfaktor: {faktor:.2f}  " + ("✓ schnell genug für live" if faktor < 0.5 else
          "~ knapp – evtl. kleineres Modell" if faktor < 1 else "✗ zu langsam für live – kleineres Modell wählen"))
    print(f"Erkannte Bibelstellen: {len(treffer)}")
    for t in treffer:
        print(f"  [{int(t['zeit'] // 60):02}:{t['zeit'] % 60:04.1f}] {t['stelle']:16} ({t['sicherheit']:.2f})")

    Path(a.bericht).write_text(json.dumps({
        "modell": a.modell, "sprache": a.sprache, "audio_sekunden": round(dauer, 1),
        "rechenzeit_sekunden": round(rechenzeit, 1), "echtzeitfaktor": round(faktor, 3),
        "mit_vorgabe": not a.ohne_vorgabe, "treffer": treffer, "text": zeilen,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nBericht gespeichert: {Path(a.bericht).resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
