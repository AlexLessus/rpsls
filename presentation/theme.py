"""Cyberpunk/Retro theme system for PySide6."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Literal

from PySide6.QtGui import QColor, QFont, QFontDatabase
from PySide6.QtCore import QSettings

from domain.moves import Move


@dataclass(frozen=True)
class ColorPalette:
    """Color palette for a theme."""
    # Background layers
    bg_primary: str = "#0a0e17"
    bg_secondary: str = "#111827"
    bg_tertiary: str = "#1a2332"
    bg_card: str = "#151d2c"

    # Accent colors
    accent_primary: str = "#00ffc8"      # Cyber teal
    accent_secondary: str = "#ff006e"    # Hot pink
    accent_tertiary: str = "#ffbe0b"     # Amber
    accent_danger: str = "#ff3366"
    accent_success: str = "#00ff88"
    accent_warning: str = "#ffaa00"

    # Text
    text_primary: str = "#e8f0fe"
    text_secondary: str = "#8b9cc3"
    text_muted: str = "#4a5a7a"
    text_on_accent: str = "#0a0e17"

    # Borders & effects
    border_subtle: str = "#233049"
    border_bright: str = "#00ffc8"
    glow_primary: str = "rgba(0, 255, 200, 0.4)"
    glow_secondary: str = "rgba(255, 0, 110, 0.4)"

    # Move colors
    move_rock: str = "#6b7280"
    move_paper: str = "#f5f5f4"
    move_scissors: str = "#f97316"
    move_lizard: str = "#22c55e"
    move_spock: str = "#3b82f6"

    # Chart colors
    chart_grid: str = "#1e2a3e"
    chart_axis: str = "#3d4d6b"


THEMES: dict[str, ColorPalette] = {
    "cyberpunk": ColorPalette(),
    "retro_amber": ColorPalette(
        bg_primary="#1a1308",
        bg_secondary="#2d1f0e",
        bg_tertiary="#3d2b0f",
        bg_card="#2a1d0a",
        accent_primary="#ffb000",
        accent_secondary="#ff6b00",
        accent_tertiary="#ffdd00",
        text_primary="#fff8e7",
        text_secondary="#c9a86a",
        text_muted="#6b4f1a",
        border_subtle="#4a3510",
        border_bright="#ffb000",
        glow_primary="rgba(255, 176, 0, 0.4)",
        glow_secondary="rgba(255, 107, 0, 0.4)",
    ),
    "matrix": ColorPalette(
        bg_primary="#001004",
        bg_secondary="#002008",
        bg_tertiary="#00300c",
        bg_card="#001a06",
        accent_primary="#00ff41",
        accent_secondary="#00cc33",
        accent_tertiary="#80ff80",
        text_primary="#c8ffc8",
        text_secondary="#4ade80",
        text_muted="#1a6b1a",
        border_subtle="#004010",
        border_bright="#00ff41",
        glow_primary="rgba(0, 255, 65, 0.4)",
        glow_secondary="rgba(0, 204, 51, 0.4)",
    ),
    "synthwave": ColorPalette(
        bg_primary="#1a0033",
        bg_secondary="#2d0052",
        bg_tertiary="#3d0066",
        bg_card="#260040",
        accent_primary="#ff00ff",
        accent_secondary="#00ffff",
        accent_tertiary="#ffcc00",
        text_primary="#ffe4ff",
        text_secondary="#cc99cc",
        text_muted="#663366",
        border_subtle="#400060",
        border_bright="#ff00ff",
        glow_primary="rgba(255, 0, 255, 0.4)",
        glow_secondary="rgba(0, 255, 255, 0.4)",
    ),
}


def load_fonts() -> None:
    """Load custom fonts from Qt resources or system."""
    # Try to load Orbitron (cyberpunk) or similar monospace fonts
    font_families = [
        "Orbitron", "JetBrains Mono", "Fira Code", "Consolas",
        "Monospace", "Courier New"
    ]
    for family in font_families:
        if family in QFontDatabase.families():
            return family
    return "Monospace"


def get_stylesheet(theme_name: str = "cyberpunk", font_family: str = "JetBrains Mono") -> str:
    """Generate complete QSS stylesheet for the theme."""
    theme = THEMES.get(theme_name, THEMES["cyberpunk"])
    t = theme

    return f"""
/* ===== BASE ===== */
QWidget {{
    background-color: {t.bg_primary};
    color: {t.text_primary};
    font-family: '{font_family}', 'Consolas', 'Monospace';
    font-size: 13px;
}}

QMainWindow {{
    background-color: {t.bg_primary};
}}

/* ===== SCROLLBARS ===== */
QScrollBar:vertical {{
    background: {t.bg_secondary};
    width: 8px;
    border: none;
}}
QScrollBar::handle:vertical {{
    background: {t.accent_primary};
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {t.accent_tertiary};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

/* ===== BUTTONS ===== */
QPushButton {{
    background-color: {t.bg_card};
    color: {t.text_primary};
    border: 2px solid {t.border_subtle};
    border-radius: 6px;
    padding: 10px 20px;
    font-weight: 600;
    font-size: 13px;
}}
QPushButton:hover {{
    border-color: {t.accent_primary};
    background-color: {t.bg_tertiary};
}}
QPushButton:pressed {{
    background-color: {t.accent_primary};
    color: {t.text_on_accent};
    border-color: {t.accent_primary};
}}
QPushButton:disabled {{
    background-color: {t.bg_secondary};
    color: {t.text_muted};
    border-color: {t.border_subtle};
}}
QPushButton:focus {{
    outline: none;
    border-color: {t.accent_primary};
}}

/* Primary action button */
QPushButton[primary="true"] {{
    background-color: {t.accent_primary};
    color: {t.text_on_accent};
    border-color: {t.accent_primary};
}}
QPushButton[primary="true"]:hover {{
    background-color: {t.accent_tertiary};
    border-color: {t.accent_tertiary};
}}

/* Danger button */
QPushButton[danger="true"] {{
    background-color: {t.accent_danger};
    color: white;
    border-color: {t.accent_danger};
}}
QPushButton[danger="true"]:hover {{
    background-color: #ff5588;
    border-color: #ff5588;
}}

/* Move buttons */
QPushButton[move="true"] {{
    font-size: 44px;
    padding: 0px;
    min-width: 108px;
    min-height: 108px;
    border-radius: 16px;
    background-color: {t.bg_card};
    border: 3px solid {t.border_subtle};
}}
QPushButton[move="true"]:hover {{
    border-color: {t.accent_primary};
    background-color: {t.bg_tertiary};
}}
QPushButton[move="true"]:pressed {{
    background-color: {t.accent_primary};
    color: {t.text_on_accent};
}}
QPushButton[move="true"][selected="true"] {{
    border-color: {t.accent_secondary};
    background-color: rgba(255, 0, 110, 0.15);
}}

/* ===== LABELS ===== */
QLabel {{
    color: {t.text_primary};
}}
QLabel[title="true"] {{
    font-size: 28px;
    font-weight: 700;
    color: {t.accent_primary};
    letter-spacing: 2px;
}}
QLabel[subtitle="true"] {{
    font-size: 14px;
    color: {t.text_secondary};
    font-weight: 400;
}}
QLabel[stat="true"] {{
    font-size: 18px;
    font-weight: 600;
    color: {t.accent_primary};
}}
QLabel[stat-label="true"] {{
    font-size: 11px;
    color: {t.text_muted};
    text-transform: uppercase;
    letter-spacing: 1px;
}}

/* ===== COMBO BOX ===== */
QComboBox {{
    background-color: {t.bg_card};
    color: {t.text_primary};
    border: 2px solid {t.border_subtle};
    border-radius: 6px;
    padding: 8px 16px;
    min-width: 150px;
}}
QComboBox:hover {{
    border-color: {t.accent_primary};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox::down-arrow {{
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {t.accent_primary};
    margin-right: 8px;
}}
QComboBox QAbstractItemView {{
    background-color: {t.bg_card};
    color: {t.text_primary};
    border: 2px solid {t.border_subtle};
    selection-background-color: {t.accent_primary};
    selection-color: {t.text_on_accent};
    outline: none;
}}

/* ===== SLIDER ===== */
QSlider::groove:horizontal {{
    height: 6px;
    background: {t.bg_secondary};
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    width: 18px;
    height: 18px;
    margin: -6px 0;
    border-radius: 9px;
    background: {t.accent_primary};
    border: 2px solid {t.bg_primary};
}}
QSlider::handle:horizontal:hover {{
    background: {t.accent_tertiary};
}}
QSlider::sub-page:horizontal {{
    background: {t.accent_primary};
    border-radius: 3px;
}}

/* ===== PROGRESS BAR ===== */
QProgressBar {{
    background-color: {t.bg_secondary};
    border: 2px solid {t.border_subtle};
    border-radius: 8px;
    text-align: center;
    color: {t.text_on_accent};
    font-weight: 600;
    height: 20px;
}}
QProgressBar::chunk {{
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {t.accent_primary}, stop:1 {t.accent_tertiary});
    border-radius: 6px;
}}

/* ===== GROUP BOX ===== */
QGroupBox {{
    border: 2px solid {t.border_subtle};
    border-radius: 10px;
    margin-top: 16px;
    padding-top: 16px;
    font-weight: 600;
    color: {t.accent_primary};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 8px;
    background-color: {t.bg_primary};
}}

/* ===== TOOLTIP ===== */
QToolTip {{
    background-color: {t.bg_card};
    color: {t.text_primary};
    border: 1px solid {t.border_subtle};
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 12px;
}}

/* ===== CUSTOM WIDGETS ===== */
#MoveDisplay {{
    background-color: {t.bg_card};
    border: 3px solid {t.border_subtle};
    border-radius: 16px;
}}
#MoveDisplay[winner="true"] {{
    border-color: {t.accent_success};
    background-color: rgba(0, 255, 136, 0.1);
}}
#MoveDisplay[loser="true"] {{
    border-color: {t.accent_danger};
    background-color: rgba(255, 51, 102, 0.1);
}}

#StatCard {{
    background-color: {t.bg_card};
    border: 2px solid {t.border_subtle};
    border-radius: 12px;
}}
#StatCard:hover {{
    border-color: {t.accent_primary};
}}

#ChartView {{
    background-color: {t.bg_secondary};
    border: 1px solid {t.chart_grid};
    border-radius: 8px;
}}

#LogPanel {{
    background-color: {t.bg_secondary};
    border: 1px solid {t.border_subtle};
    border-radius: 8px;
    font-family: '{font_family}', monospace;
    font-size: 11px;
}}
"""


def apply_theme(app, theme_name: str = "cyberpunk") -> None:
    """Apply theme to QApplication."""
    font_family = load_fonts()
    app.setFont(QFont(font_family, 13))
    app.setStyleSheet(get_stylesheet(theme_name, font_family))


# Theme-specific move colors for UI
MOVE_COLORS = {
    "cyberpunk": {
        Move.ROCK: "#6b7280",
        Move.PAPER: "#f5f5f4",
        Move.SCISSORS: "#f97316",
        Move.LIZARD: "#22c55e",
        Move.SPOCK: "#3b82f6",
    },
    "retro_amber": {
        Move.ROCK: "#9ca3af",
        Move.PAPER: "#fef9c3",
        Move.SCISSORS: "#fb923c",
        Move.LIZARD: "#4ade80",
        Move.SPOCK: "#60a5fa",
    },
    "matrix": {
        Move.ROCK: "#4ade80",
        Move.PAPER: "#86efac",
        Move.SCISSORS: "#22c55e",
        Move.LIZARD: "#16a34a",
        Move.SPOCK: "#15803d",
    },
    "synthwave": {
        Move.ROCK: "#f0abfc",
        Move.PAPER: "#fce7f3",
        Move.SCISSORS: "#f472b6",
        Move.LIZARD: "#60a5fa",
        Move.SPOCK: "#a855f7",
    },
}
