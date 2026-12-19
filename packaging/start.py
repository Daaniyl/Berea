"""Entry point of the packaged program (PyInstaller)."""

import multiprocessing
import sys

if __name__ == "__main__":
    # Must come first. Libraries (e.g. the progress bars of the model download) create
    # multiprocessing locks; on macOS that starts a helper process with this program's own
    # file. Without this line every helper opened another Berea window.
    multiprocessing.freeze_support()

    from bibleref.gui import main

    sys.exit(main())
