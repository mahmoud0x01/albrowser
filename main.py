"""Modern Browser — entry point."""

import sys

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWebEngineCore import QWebEngineProfile

from browser.config import (
    APP_NAME, BG_DARK, BG_INPUT, BG_TOOLBAR,
    ACCENT, TEXT_PRIMARY,
)
from browser import FigmaBrowser


def main():
    # Pass command-line flags to Chromium to uncap FPS and improve performance
    sys.argv.extend([
        "--disable-frame-rate-limit",
        "--disable-gpu-vsync",
        "--enable-gpu-rasterization",
        "--enable-zero-copy",
        "--ignore-gpu-blocklist"
    ])
    
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")

    # Dark palette for any unstyled widgets
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(BG_DARK))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(TEXT_PRIMARY))
    palette.setColor(QPalette.ColorRole.Base, QColor(BG_INPUT))
    palette.setColor(QPalette.ColorRole.Text, QColor(TEXT_PRIMARY))
    palette.setColor(QPalette.ColorRole.Button, QColor(BG_TOOLBAR))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(TEXT_PRIMARY))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(ACCENT))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(TEXT_PRIMARY))
    app.setPalette(palette)

    window = FigmaBrowser()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
