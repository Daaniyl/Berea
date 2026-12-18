"""Entry point of the packaged program (PyInstaller)."""

import sys

from bibleref.gui import main

if __name__ == "__main__":
    sys.exit(main())
