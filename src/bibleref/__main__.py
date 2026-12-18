"""Kommandozeilen-Test: python -m bibleref "Wir lesen Johannes 3, Vers 16"  (ohne Text: Eingabe zeilenweise)."""

import sys

from .detector import Detector


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):  # Windows-Konsole: Umlaute/Pfeile sicher ausgeben
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    det = Detector()
    lines = [" ".join(sys.argv[1:])] if len(sys.argv) > 1 else sys.stdin
    for t, line in enumerate(lines):
        for d in det.feed(line, float(t)):
            extra = f"  (präzisiert {d.replaces.display()})" if d.replaces else ""
            print(f"{d.reference.display():18} → OpenLP: {d.reference.to_openlp():28} "
                  f"Sicherheit {d.confidence:.2f} [{'direkt' if d.kind == 'direct' else 'Kontext'}]{extra}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
