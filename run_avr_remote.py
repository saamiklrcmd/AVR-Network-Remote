"""Entry point for the exe build (PyInstaller needs a script outside the package)."""
import sys

from avr_remote.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
