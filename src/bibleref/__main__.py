"""
Kommandozeile / command line

  python -m bibleref geraete                              Audioeingänge auflisten
  python -m bibleref live --geraet 3 --kanal 2            live vom Eingang 3, rechter Kanal
  python -m bibleref datei predigt.mp3                    Testmodus: Aufnahme in Echtzeit abspielen
  python -m bibleref datei predigt.mp3 --schnell          … so schnell wie möglich
  python -m bibleref text "Wir lesen Johannes 3, Vers 16" nur Erkennung, ohne Audio
  python -m bibleref "Johannes 3, 16"                      (Kurzform für text)
"""

from __future__ import annotations

import argparse
import sys
import time

from .detector import Detection, Detector

COMMANDS = {"geraete", "live", "datei", "text"}


def _fmt(d: Detection) -> str:
    extra = f"  (präzisiert {d.replaces.display()})" if d.replaces else ""
    return (f"{d.reference.display():18} → OpenLP: {d.reference.to_openlp():28} "
            f"Sicherheit {d.confidence:.2f} [{'direkt' if d.kind == 'direct' else 'Kontext'}]{extra}")


def cmd_text(args) -> int:
    det = Detector()
    lines = [" ".join(args.text)] if args.text else sys.stdin
    for t, line in enumerate(lines):
        for d in det.feed(line, float(t)):
            print(_fmt(d))
    return 0


def cmd_devices(_args) -> int:
    from .audio import list_input_devices

    devices = list_input_devices()
    if not devices:
        print("Keine Audioeingänge gefunden.")
        return 1
    print("Audioeingänge (* = Standard):")
    for d in devices:
        print(f"  {d}")
    print("\nHinweis Windows: Dasselbe Gerät erscheint mehrfach (MME, DirectSound, WASAPI, WDM-KS).\n"
          "Für einzelne Kanäle der X32-USB-Karte (mehr als 2 Kanäle) den Eintrag mit WASAPI oder WDM-KS wählen.")
    return 0


def _run(source, args) -> int:
    from .pipeline import Callbacks, Pipeline
    from .speech import PROMPT_DE, Segmenter, WhisperTranscriber, best_vad

    vad, vad_name = best_vad()
    print(f"Lade Sprachmodell „{args.modell}“ … (beim ersten Mal wird es heruntergeladen)", flush=True)
    t0 = time.monotonic()
    tr = WhisperTranscriber(args.modell, args.sprache, threads=args.threads, model_dir=args.modell_ordner,
                            prompt=None if args.ohne_vorgabe else PROMPT_DE)
    print(f"Modell geladen in {time.monotonic() - t0:.0f} s. Sprachabschnitte: {vad_name}. Strg+C beendet.\n",
          flush=True)

    meter = {"last": 0.0}

    def level(lvl):
        if args.pegel and time.monotonic() - meter["last"] > 1.0:
            meter["last"] = time.monotonic()
            bar = "█" * max(0, int((lvl.rms_db + 60) / 2))
            print(f"   Pegel {lvl.rms_db:6.1f} dB {bar}{'  ÜBERSTEUERT!' if lvl.clipping else ''}", flush=True)

    def transcript(t):
        print(f"[{int(t.start // 60):02}:{t.start % 60:04.1f}] {t.text}", flush=True)

    def detection(d):
        print(f"        ➜ {_fmt(d)}", flush=True)

    def warning(msg):
        print(f"   ! {msg}", flush=True)

    pipe = Pipeline(source, tr, Segmenter(vad), Detector(),
                    Callbacks(level=level, transcript=transcript, detection=detection, warning=warning))
    stats = pipe.run()
    print(f"\n{stats.utterances} Abschnitte, {stats.audio_seconds:.0f} s Sprache, "
          f"Rechenzeit {stats.compute_seconds:.0f} s (Faktor {stats.realtime_factor:.2f}).")
    if stats.delays and getattr(source, "realtime", True):
        avg = sum(stats.delays) / len(stats.delays)
        print(f"Verzögerung Satzende → Text: Ø {avg:.1f} s, max {stats.max_delay:.1f} s")
    return 0


def cmd_live(args) -> int:
    from .audio import DeviceSource

    source = DeviceSource(args.geraet, args.kanal)
    print(f"Höre auf „{source.name}“, Kanal {args.kanal or 'alle (gemischt)'}, {source.rate} Hz")
    return _run(source, args)


def cmd_file(args) -> int:
    from .audio import FileSource

    return _run(FileSource(args.pfad, realtime=not args.schnell), args)


def _add_model_args(p) -> None:
    p.add_argument("--modell", default="large-v3-turbo", help="small, medium, large-v3-turbo (Standard)")
    p.add_argument("--sprache", default="de")
    p.add_argument("--threads", type=int, default=0, help="CPU-Kerne (0 = automatisch)")
    p.add_argument("--modell-ordner", default=None, help="Ordner für die Sprachmodelle (z. B. für die portable Version)")
    p.add_argument("--ohne-vorgabe", action="store_true", help="Whisper keine Bibelbuch-Vorgabe geben")
    p.add_argument("--pegel", action="store_true", help="Pegel jede Sekunde anzeigen")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # Windows-Konsole: Umlaute/Pfeile sicher ausgeben
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in COMMANDS and not argv[0].startswith("-"):
        argv.insert(0, "text")
    p = argparse.ArgumentParser(prog="python -m bibleref", description="Bibelstellen-Erkennung für OpenLP")
    sub = p.add_subparsers(dest="cmd")
    t = sub.add_parser("text", help="Text prüfen (ohne Audio)")
    t.add_argument("text", nargs="*")
    sub.add_parser("geraete", help="Audioeingänge auflisten")
    live = sub.add_parser("live", help="Live vom Audioeingang")
    live.add_argument("--geraet", type=int, default=None, help="Nummer aus „geraete“ (Standard: Standardeingang)")
    live.add_argument("--kanal", type=int, default=0, help="0 = alle gemischt, 1 = links, 2 = rechts, …")
    _add_model_args(live)
    f = sub.add_parser("datei", help="Testmodus mit Audiodatei")
    f.add_argument("pfad")
    f.add_argument("--schnell", action="store_true", help="nicht in Echtzeit, sondern so schnell wie möglich")
    _add_model_args(f)
    args = p.parse_args(argv)
    if args.cmd is None:
        args = p.parse_args(["text"])
    return {"text": cmd_text, "geraete": cmd_devices, "live": cmd_live, "datei": cmd_file}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
