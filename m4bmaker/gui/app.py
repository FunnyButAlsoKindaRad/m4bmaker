"""GUI entry point — run with ``m4bmaker-gui`` or ``python -m m4bmaker.gui``."""

from __future__ import annotations

import os
import sys

# In PyInstaller frozen bundle, ensure SSL certificate bundle is located
try:
    import certifi

    ca_path = certifi.where()
    if os.path.isfile(ca_path):
        os.environ.setdefault("SSL_CERT_FILE", ca_path)
        os.environ.setdefault("REQUESTS_CA_BUNDLE", ca_path)
except Exception:
    pass

from PySide6.QtWidgets import QApplication

from m4bmaker.gui.icons import app_icon
from m4bmaker.gui.styles import get_stylesheet
from m4bmaker.gui.window import MainWindow
from m4bmaker.logging_config import setup_logging


def main() -> None:
    setup_logging()
    if sys.platform == "win32":
        # Give Windows a distinct AppUserModelID so the taskbar displays our
        # app icon instead of grouping under python.exe during dev runs.
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "sageframe.m4bookmaker"
            )
        except Exception:  # noqa: BLE001
            pass

    app = QApplication(sys.argv)
    app.setApplicationName("m4bmaker")
    icon = app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)
    app.setStyleSheet(get_stylesheet())

    window = MainWindow()
    if not icon.isNull():
        window.setWindowIcon(icon)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
