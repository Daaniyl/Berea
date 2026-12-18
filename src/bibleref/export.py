"""Export of the detected references as a table (CSV) – e.g. to check the detection after a service."""

from __future__ import annotations

import csv
from pathlib import Path

HEADER = ["Nr", "Uhrzeit", "Stelle", "An OpenLP", "Sicherheit", "Art", "Zustand", "Hinweis",
          "Gesagt (Mitschrift)", "Richtig? (ja/nein)", "Bemerkung"]


def write_csv(path: str | Path, rows: list[dict]) -> None:
    """rows: dicts with keys id, clock, suggestion. Semicolons and a BOM so Excel (German) opens it directly."""
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(HEADER)
        for r in rows:
            s = r["suggestion"]
            d = s.detection
            w.writerow([r["id"], r["clock"], d.reference.display(), s.query or "",
                        f"{d.confidence:.2f}".replace(".", ","), "direkt" if d.kind == "direct" else "Kontext",
                        s.status, s.note, d.text, "", ""])
