"""
Buchliste für openlp_pruefen.py – kommt aus dem Hauptpaket (src/bibleref/books.py),
damit es nur eine Stelle gibt, an der Buchnamen gepflegt werden.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from bibleref.books import BOOKS  # noqa: E402

# (OSIS-Kennung, Kapitelanzahl, [Schreibweisen für OpenLP])
BUECHER = [(b.osis, b.chapters, list(b.openlp)) for b in BOOKS]
