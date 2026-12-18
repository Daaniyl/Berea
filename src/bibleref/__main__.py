"""
Kommandozeile / command line

  python -m bibleref geraete                              Audioeingänge auflisten
  python -m bibleref live --geraet 3 --kanal 2            live vom Eingang 3, rechter Kanal
  python -m bibleref datei predigt.mp3                    Testmodus: Aufnahme in Echtzeit abspielen
  python -m bibleref datei predigt.mp3 --schnell          … so schnell wie möglich
  python -m bibleref openlp --bibel "Luther 2017"          Verbindung zu OpenLP prüfen, Buchnamen lernen
  python -m bibleref live --geraet 3 --openlp --modus live  erkannte Stellen automatisch live schalten
  python -m bibleref text "Wir lesen Johannes 3, Vers 16" nur Erkennung, ohne Audio
  python -m bibleref "Johannes 3, 16"                      (Kurzform für text)
"""

from __future__ import annotations

import argparse
import sys
import time

from .detector import Detection, Detector
from .reference import Reference

COMMANDS = {"geraete", "live", "datei", "text", "openlp"}
_JOHN = Reference("John", 3, ((16, 16),))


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


def _client(args):
    from .openlp import DEFAULT_PORT, OpenLPClient

    host, _, port = (args.adresse or "127.0.0.1").partition(":")
    return OpenLPClient(host, int(port or DEFAULT_PORT), args.benutzer, args.passwort)


def _connect(args):
    """Connect and calibrate. Returns (client, setup) or raises OpenLPError."""
    from .openlp import calibrate

    client = _client(args)
    print(f"Verbinde mit OpenLP ({client.address}) …", flush=True)
    system = client.connect()
    print(f"   ✓ Verbunden (API {system.get('api_version')}, Revision {system.get('api_revision')})"
          f"{', angemeldet' if client.token else ''}.")
    setup = calibrate(client, args.bibel or None)
    sep = setup.separators
    print(f"   ✓ Bibel „{setup.bible}“: {len(setup.names)} von 66 Büchern gefunden, "
          f"Schreibweise z. B. „{setup.query(_JOHN)}“ (Trennzeichen {sep.verse!r} {sep.range!r} {sep.list!r}).")
    if setup.missing:
        print(f"   ! Nicht in dieser Bibel: {', '.join(setup.missing)}")
    for osis, note in setup.warnings.items():
        print(f"   ! {osis}: {note}")
    return client, setup


def cmd_openlp(args) -> int:
    from .openlp import OpenLPError

    try:
        client, setup = _connect(args)
        bibles, _ = client.bibles()
        print(f"   Installierte Bibeln: {', '.join(bibles)}")
        query = setup.query(_JOHN)
        text = client.search(query) if query else None
        print(f"   Probe „{query}“: {(text or '(nichts gefunden)')[:80]}")
        if args.live_test and query:
            client.go_live(query)
            time.sleep(1.0)
            print(f"   Live-Test: in OpenLP live ist jetzt „{client.live_item().get('title', '?')}“")
    except OpenLPError as e:
        print(f"   ✗ {e}")
        return 1
    return 0


def _presenter(args, say):
    """Set up the OpenLP side for live/datei, or None without --openlp."""
    if not args.openlp:
        return None
    from .presenter import Presenter, PresenterCallbacks

    if args.modus == "ablauf" and not args.experimentell:
        raise SystemExit("Der Modus „ablauf“ lässt OpenLP bis mindestens Version 3.1 abstürzen "
                         "(OpenLP-Fehler, siehe docs/openlp-fehlerbericht.md).\n"
                         "Nur zum Testen mit --experimentell starten – nicht im Gottesdienst!")
    client, setup = _connect(args)

    def suggestion(s):
        state = {"live": "LIVE", "im Ablauf": "IM ABLAUF"}.get(s.status, s.status)
        note = f" – {s.note}" if s.note else ""
        preview = f"  „{s.text[:50]}…“" if s.text and s.status in ("neu", "live") else ""
        say(f"        [{s.id}] {s.detection.reference.display()}: {state}{note}{preview}")

    pres = Presenter(client, setup, args.modus, PresenterCallbacks(suggestion, lambda m: say(f"   ! {m}")),
                     threshold=args.schwelle, lock_seconds=args.sperrzeit,
                     protect_other_items=not args.auch_ueber_lieder)
    names = {"pruefen": "Prüfen (Vorschläge, ihr entscheidet)", "live": "Direkt live",
             "ablauf": "In den Ablauf aufnehmen (experimentell)"}
    print(f"Modus: {names[args.modus]}. Eingabe: Nummer + Enter = live schalten, "
          f"Enter = letzte Stelle live, p + Enter = Automatik an/aus.\n", flush=True)
    return pres


def _read_commands(pres, say) -> None:
    import threading

    def loop():
        for line in sys.stdin:
            cmd = line.strip().lower()
            if cmd == "":
                pres.show_latest()
            elif cmd.isdigit():
                pres.show(int(cmd))
            elif cmd == "p":
                pres.auto_paused = not pres.auto_paused
                say(f"   Automatik {'ANGEHALTEN' if pres.auto_paused else 'läuft wieder'}.")
            elif cmd == "a" or cmd.startswith("a "):
                if pres.suggestions:
                    pres.add(int(cmd[2:]) if cmd[2:].strip().isdigit() else pres.suggestions[-1].id)

    threading.Thread(target=loop, name="eingabe", daemon=True).start()


def _run(source, args) -> int:
    from .openlp import OpenLPError
    from .pipeline import Callbacks, Pipeline
    from .speech import PROMPT_DE, Segmenter, WhisperTranscriber, best_vad

    def say(msg):
        print(msg, flush=True)

    try:
        pres = _presenter(args, say)
    except OpenLPError as e:
        print(f"   ✗ {e}")
        return 1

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
        if pres:
            pres.submit(d)

    def warning(msg):
        print(f"   ! {msg}", flush=True)

    pipe = Pipeline(source, tr, Segmenter(vad), Detector(),
                    Callbacks(level=level, transcript=transcript, detection=detection, warning=warning))
    if pres:
        pres.start()
        if sys.stdin and sys.stdin.isatty():
            _read_commands(pres, say)
    try:
        stats = pipe.run()
    finally:
        if pres:
            pres.stop()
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


def _add_openlp_args(p, optional: bool) -> None:
    g = p.add_argument_group("OpenLP")
    if optional:
        g.add_argument("--openlp", action="store_true", help="erkannte Stellen an OpenLP weitergeben")
    g.add_argument("--adresse", default="127.0.0.1", help="OpenLP-Rechner[:Port] (Standard: dieser Rechner, Port 4316)")
    g.add_argument("--benutzer", default="", help="falls in OpenLP ein Passwort gesetzt ist")
    g.add_argument("--passwort", default="")
    g.add_argument("--bibel", default="", help="Bibelübersetzung wie in OpenLP (Standard: die dort gewählte)")
    if optional:
        g.add_argument("--modus", choices=("pruefen", "live", "ablauf"), default="pruefen",
                       help="pruefen = nur vorschlagen (Standard), live = sichere Stellen sofort zeigen, "
                            "ablauf = in den Ablaufplan aufnehmen (experimentell)")
        g.add_argument("--schwelle", type=float, default=0.85, help="Mindest-Sicherheit für Automatik (Standard 0.85)")
        g.add_argument("--sperrzeit", type=float, default=8.0,
                       help="Sekunden, die eine automatisch gezeigte Stelle mindestens stehen bleibt (Standard 8)")
        g.add_argument("--auch-ueber-lieder", action="store_true",
                       help="Automatik darf auch ein laufendes Lied o. Ä. ersetzen")
        g.add_argument("--experimentell", action="store_true", help="Modus „ablauf“ trotz Absturzgefahr erlauben")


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
    _add_openlp_args(live, True)
    f = sub.add_parser("datei", help="Testmodus mit Audiodatei")
    f.add_argument("pfad")
    f.add_argument("--schnell", action="store_true", help="nicht in Echtzeit, sondern so schnell wie möglich")
    _add_model_args(f)
    _add_openlp_args(f, True)
    o = sub.add_parser("openlp", help="Verbindung zu OpenLP prüfen")
    _add_openlp_args(o, False)
    o.add_argument("--live-test", action="store_true", help="Johannes 3,16 live schalten")
    args = p.parse_args(argv)
    if args.cmd is None:
        args = p.parse_args(["text"])
    return {"text": cmd_text, "geraete": cmd_devices, "live": cmd_live, "datei": cmd_file,
            "openlp": cmd_openlp}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
