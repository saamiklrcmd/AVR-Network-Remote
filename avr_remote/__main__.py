"""Start the app:  python -m avr_remote"""
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from .core.receiver import Receiver
from .core.settings_model import SETUP_PREFIXES
from .ui import style
from .ui.main_window import MainWindow
from .ui.style import QSS


def _install_error_log() -> None:
    """In the windowed exe there is no console: errors go to error.log instead of ending the app."""
    import datetime
    import traceback

    from .core import config
    log = config.config_dir() / "error.log"
    if sys.stderr is None or sys.stdout is None:
        f = open(log, "a", encoding="utf-8", buffering=1)
        if sys.stderr is None:
            sys.stderr = f
        if sys.stdout is None:
            sys.stdout = f

    def hook(t, v, tb):
        try:
            with open(log, "a", encoding="utf-8") as f:
                f.write(f"\n--- {datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n")
                f.write("".join(traceback.format_exception(t, v, tb)))
        except OSError:
            pass

    sys.excepthook = hook


def main() -> int:
    _install_error_log()
    if sys.platform == "win32":
        # own taskbar entry and icon instead of Python's
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AVRNetworkRemote.App")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName("AVR Network Remote")
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)
    app.setWindowIcon(QIcon(style.icon("app.ico")))
    receiver = Receiver()
    for p in SETUP_PREFIXES:
        receiver.state.register(p)
    w = MainWindow(receiver)
    w.show()
    if "--setup" in sys.argv:
        w.open_setup()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
