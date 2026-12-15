"""Main entry point for RPSLS Pro."""
from __future__ import annotations
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from presentation.main_window import MainWindow
from presentation.theme import apply_theme


def main() -> int:
    # Enable high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("RPSLS Pro")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("IA Practica")

    # Apply default theme
    apply_theme(app, "cyberpunk")

    # Create and show main window
    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())