"""Erkennung gesprochener Bibelstellen / detection of spoken Bible references."""

__version__ = "0.9.0"
# Name shown to users and used for the packages. The program name is not decided yet –
# change it here (and in packaging/build.py, APP_FILE) when it is.
APP_NAME = "Bibelstellen für OpenLP"

from .books import BOOKS, BY_OSIS
from .detector import Detection, Detector, find_references
from .reference import OPEN, Reference

__all__ = ["BOOKS", "BY_OSIS", "Detection", "Detector", "find_references", "OPEN", "Reference"]
