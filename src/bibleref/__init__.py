"""Erkennung gesprochener Bibelstellen / detection of spoken Bible references."""

from .books import BOOKS, BY_OSIS
from .detector import Detection, Detector, find_references
from .reference import OPEN, Reference

__all__ = ["BOOKS", "BY_OSIS", "Detection", "Detector", "find_references", "OPEN", "Reference"]
