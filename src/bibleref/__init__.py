"""Erkennung gesprochener Bibelstellen / detection of spoken Bible references."""

__version__ = "0.9.2"
# Name shown to users and used for the packages (file name: APP_FILE in packaging/build.py
# and packaging/bibleref.spec). After Acts 17:11: the Bereans "examined the Scriptures daily".
APP_NAME = "Berea"

from .books import BOOKS, BY_OSIS
from .detector import Detection, Detector, find_references
from .reference import OPEN, Reference

__all__ = ["BOOKS", "BY_OSIS", "Detection", "Detector", "find_references", "OPEN", "Reference"]
