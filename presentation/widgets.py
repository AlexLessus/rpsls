"""Custom UI widgets for the game."""
from __future__ import annotations
import math
from typing import Optional
import numpy as np

from PySide6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve, QRectF, QPointF,
    Signal, Property, QSize
)
from PySide6.QtGui import (
    QPainter, QColor, QFont, QPen, QBrush, QLinearGradient,
    QRadialGradient, QPainterPath, QFontMetrics
)
from PySide6.QtWidgets import (
    QWidget, QPushButton, QLabel, QVBoxLayout, QHBoxLayout,
    QFrame, QProgressBar, QGraphicsDropShadowEffect, QSizePolicy
)

from domain.moves import Move, Outcome, get_losing_moves
from presentation.theme import THEMES, MOVE_COLORS


class MoveButton(QPushButton):
    """Animated move selection button with emoji and glow effects."""

    def __init__(self, move: Move, theme_name: str = "cyberpunk", parent=None):
        super().__init__(parent)
        self.move = move
        self.theme_name = theme_name
        self.theme = THEMES[theme_name]
        self.move_colors = MOVE_COLORS[theme_name]

        self.setProperty("move", True)
        self.setText(move.emoji)
        self.setToolTip(f"{move.name_es}\nGana a: {', '.join(m.name_es for m in get_losing_moves(move))}")

        # Animation for selection (backing field MUST exist first:
        # QPropertyAnimation reads the property on creation)
        self._selection_progress = 0.0
        self._selection_anim = QPropertyAnimation(self, b"selection_progress")
        self._selection_anim.setDuration(300)
        self._selection_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._is_selected = False

        # Hover glow effect
        self._glow_effect = QGraphicsDropShadowEffect()
        self._glow_effect.setBlurRadius(0)
        self._glow_effect.setColor(QColor(self.theme.accent_primary))
        self._glow_effect.setOffset(0, 0)
        self.setGraphicsEffect(self._glow_effect)

        self.setFixedSize(108, 108)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def get_selection_progress(self) -> float:
        return self._selection_progress

    def set_selection_progress(self, value: float) -> None:
        self._selection_progress = value
        self.update()
        # Glow effect
        blur = int(20 * value)
        self._glow_effect.setBlurRadius(blur)

    selection_progress = Property(float, get_selection_progress, set_selection_progress)

    def set_selected(self, selected: bool, animated: bool = True) -> None:
        self._is_selected = selected
        self.setProperty("selected", selected)
        self.style().unpolish(self)
        self.style().polish(self)

        if animated:
            self._selection_anim.stop()
            self._selection_anim.setStartValue(self._selection_progress)
            self._selection_anim.setEndValue(1.0 if selected else 0.0)
            self._selection_anim.start()
        else:
            self._selection_progress = 1.0 if selected else 0.0
            self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(4, 4, -4, -4)
        move_color = QColor(self.move_colors[self.move])

        # Background glow when selected
        if self._selection_progress > 0:
            glow_rect = rect.adjusted(-10, -10, 10, 10)
            gradient = QRadialGradient(glow_rect.center(), max(glow_rect.width(), glow_rect.height()) / 2)
            accent = QColor(self.theme.accent_primary)
            accent.setAlphaF(0.3 * self._selection_progress)
            gradient.setColorAt(0, accent)
            gradient.setColorAt(1, QColor(0, 0, 0, 0))
            painter.setBrush(gradient)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(glow_rect)

        # Move color accent ring
        if self._is_selected or self._selection_progress > 0:
            pen = QPen(move_color)
            pen.setWidth(4)
            pen.setColor(QColor(move_color).lighter(150))
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, 12, 12)


class MoveDisplay(QFrame):
    """Large animated display for showing played moves."""

    def __init__(self, label: str, theme_name: str = "cyberpunk", parent=None):
        super().__init__(parent)
        self.setObjectName("MoveDisplay")
        self.theme_name = theme_name
        self.theme = THEMES[theme_name]

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(8)

        self.title_label = QLabel(label)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setProperty("stat-label", True)
        layout.addWidget(self.title_label)

        self.move_label = QLabel("?")
        self.move_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.move_label.setStyleSheet("font-size: 72px;")
        layout.addWidget(self.move_label)

        self.name_label = QLabel("—")
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_label.setProperty("stat", True)
        layout.addWidget(self.name_label)

        self.setFixedSize(180, 180)

        # Animation (backing field first, see MoveButton note)
        self._pop_scale = 1.0
        self._pop_anim = QPropertyAnimation(self, b"pop_scale")
        self._pop_anim.setDuration(200)
        self._pop_anim.setEasingCurve(QEasingCurve.Type.OutBack)

    def get_pop_scale(self) -> float:
        return self._pop_scale

    def set_pop_scale(self, value: float) -> None:
        self._pop_scale = value
        self.update()

    pop_scale = Property(float, get_pop_scale, set_pop_scale)

    def set_move(self, move: Move, animated: bool = True) -> None:
        self.move_label.setText(move.emoji)
        self.name_label.setText(move.name_es)
        self.move = move

        if animated:
            self._pop_anim.stop()
            self._pop_anim.setStartValue(0.5)
            self._pop_anim.setEndValue(1.0)
            self._pop_anim.start()

        # Reset winner/loser styling
        self.setProperty("winner", False)
        self.setProperty("loser", False)
        self.style().unpolish(self)
        self.style().polish(self)

    def set_outcome(self, is_winner: bool, is_loser: bool) -> None:
        self.setProperty("winner", is_winner)
        self.setProperty("loser", is_loser)
        self.style().unpolish(self)
        self.style().polish(self)

        # Shake animation for loser
        if is_loser:
            self._shake()

    def _shake(self) -> None:
        # Simple shake via geometry animation
        from PySide6.QtCore import QPoint
        orig_pos = self.pos()  # QPoint (QPoint + QPointF is invalid in PySide6)
        offsets = [0, -8, 8, -6, 6, -4, 4, -2, 2, 0]
        self._shake_anim = QPropertyAnimation(self, b"pos")
        self._shake_anim.setDuration(400)
        for i, dx in enumerate(offsets):
            self._shake_anim.setKeyValueAt(i / (len(offsets) - 1), QPoint(orig_pos.x() + dx, orig_pos.y()))
        self._shake_anim.setEasingCurve(QEasingCurve.Type.OutQuad)
        self._shake_anim.start()


class StatCard(QFrame):
    """Animated stat display card."""

    def __init__(self, label: str, value: str = "0", theme_name: str = "cyberpunk", parent=None):
        super().__init__(parent)
        self.setObjectName("StatCard")
        self.theme_name = theme_name
        # Fixed height: in a stretching tab layout the card otherwise
        # balloons vertically (value top, label bottom, huge gap).
        self.setFixedHeight(92)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(4)

        self.value_label = QLabel(value)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.value_label.setProperty("stat", True)
        layout.addWidget(self.value_label)

        self.label_label = QLabel(label)
        self.label_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label_label.setProperty("stat-label", True)
        layout.addWidget(self.label_label)

        # Counter animation (backing fields first, see MoveButton note)
        self._target_value = 0
        self._display_value = 0
        self._count_anim = QPropertyAnimation(self, b"display_value")
        self._count_anim.setDuration(500)
        self._count_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def get_display_value(self) -> float:
        return self._display_value

    def set_display_value(self, value: float) -> None:
        self._display_value = value
        self.value_label.setText(str(int(value)))

    display_value = Property(float, get_display_value, set_display_value)

    def set_value(self, value: int, animated: bool = True) -> None:
        self._target_value = value
        if animated:
            self._count_anim.stop()
            self._count_anim.setStartValue(self._display_value)
            self._count_anim.setEndValue(float(value))
            self._count_anim.start()
        else:
            self._display_value = float(value)
            self.value_label.setText(str(value))


class WinRateChart(QWidget):
    """Real-time win rate chart with smooth animation."""

    def __init__(self, theme_name: str = "cyberpunk", max_points: int = 50, parent=None):
        super().__init__(parent)
        self.setObjectName("ChartView")
        self.theme_name = theme_name
        self.theme = THEMES[theme_name]
        self.max_points = max_points

        self.player_rates: list[float] = []
        self.ai_rates: list[float] = []
        self.draw_rates: list[float] = []

        self._anim_progress = 0.0
        self._anim_timer = QTimer()
        self._anim_timer.timeout.connect(self._animate)
        self._anim_timer.setInterval(16)  # ~60fps

        self.setMinimumHeight(150)

    def _animate(self) -> None:
        self._anim_progress = min(1.0, self._anim_progress + 0.05)
        self.update()
        if self._anim_progress >= 1.0:
            self._anim_timer.stop()

    def add_point(self, player_rate: float, ai_rate: float, draw_rate: float) -> None:
        self.player_rates.append(player_rate)
        self.ai_rates.append(ai_rate)
        self.draw_rates.append(draw_rate)

        if len(self.player_rates) > self.max_points:
            self.player_rates.pop(0)
            self.ai_rates.pop(0)
            self.draw_rates.pop(0)

        self._anim_progress = 0.0
        self._anim_timer.start()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(10, 10, -10, -10)
        if rect.width() <= 0 or rect.height() <= 0:
            return

        # Grid
        pen = QPen(QColor(self.theme.chart_grid))
        pen.setWidth(1)
        painter.setPen(pen)

        # Horizontal grid lines
        for i in range(5):
            y = rect.top() + rect.height() * i / 4
            painter.drawLine(rect.left(), y, rect.right(), y)

        # Vertical grid lines
        for i in range(6):
            x = rect.left() + rect.width() * i / 5
            painter.drawLine(x, rect.top(), x, rect.bottom())

        if not self.player_rates:
            # Empty state
            painter.setPen(QPen(QColor(self.theme.text_muted)))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "Jugando...")
            return

        # Draw lines
        n = len(self.player_rates)
        x_step = rect.width() / max(1, n - 1) if n > 1 else rect.width()

        def draw_line(rates: list[float], color: str, width: int = 2) -> None:
            if len(rates) < 2:
                return
            pen = QPen(QColor(color))
            pen.setWidth(width)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)

            path = QPainterPath()
            for i, rate in enumerate(rates):
                x = rect.left() + i * x_step
                # Map rate into 5%..95% of height so 0%/100% lines don't
                # sit exactly on the border / legend.
                y = rect.bottom() - (0.05 + 0.9 * rate) * rect.height()
                if i == 0:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)
            painter.drawPath(path)

        # Draw with animation progress
        visible_n = max(2, int(n * self._anim_progress))

        # Draw in order: draws (bottom), AI, player (top)
        if visible_n > 1:
            draw_line(self.draw_rates[:visible_n], self.theme.text_muted, 1)
            draw_line(self.ai_rates[:visible_n], self.theme.accent_danger, 2)
            draw_line(self.player_rates[:visible_n], self.theme.accent_success, 3)

        # Legend
        painter.setFont(QFont("JetBrains Mono", 9))
        legend_items = [
            ("Tú", self.theme.accent_success),
            ("IA", self.theme.accent_danger),
            ("Empate", self.theme.text_muted),
        ]
        x = rect.left() + 8
        y = rect.top() + 14
        for label, color in legend_items:
            painter.setPen(QPen(QColor(color)))
            painter.drawText(x, y, "■")
            painter.setPen(QPen(QColor(self.theme.text_secondary)))
            painter.drawText(x + 14, y, label)
            x += 80


class MoveHeatmap(QWidget):
    """Heatmap showing move frequency distribution."""

    def __init__(self, theme_name: str = "cyberpunk", parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self.theme = THEMES[theme_name]
        self.move_colors = MOVE_COLORS[theme_name]
        self.frequencies = [0.0] * 5
        self.labels = [m.name_es for m in Move]
        self.setMinimumHeight(80)

    def update_frequencies(self, frequencies: list[float]) -> None:
        self.frequencies = frequencies
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Reserve 72px on the left for labels and 58px on the right for %
        # (drawing at rect.left()-60 clipped labels outside the widget).
        rect = self.rect().adjusted(72, 10, -58, -10)
        bar_height = 30
        spacing = 8
        total_height = 5 * bar_height + 4 * spacing
        start_y = rect.center().y() - total_height / 2

        max_freq = max(self.frequencies) if self.frequencies else 1.0
        max_freq = max(max_freq, 0.01)

        font = QFont("JetBrains Mono", 10)
        painter.setFont(font)
        fm = QFontMetrics(font)

        for i, (freq, label) in enumerate(zip(self.frequencies, self.labels)):
            y = start_y + i * (bar_height + spacing)
            bar_rect = QRectF(rect.left(), y, rect.width(), bar_height)

            # Background
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(self.theme.bg_tertiary))
            painter.drawRoundedRect(bar_rect, 4, 4)

            # Fill
            fill_width = (freq / max_freq) * rect.width()
            fill_rect = QRectF(rect.left(), y, fill_width, bar_height)
            move_color = QColor(self.move_colors[Move(i)])
            move_color.setAlpha(200)
            painter.setBrush(move_color)
            painter.drawRoundedRect(fill_rect, 4, 4)

            # Label
            painter.setPen(QPen(QColor(self.theme.text_primary)))
            painter.drawText(
                QRectF(rect.left() - 60, y, 55, bar_height),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                label
            )

            # Percentage
            if freq > 0:
                painter.setPen(QPen(QColor(self.theme.text_secondary)))
                painter.drawText(
                    QRectF(fill_rect.right() + 5, y, 50, bar_height),
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    f"{freq*100:.0f}%"
                )


class ConfidenceMeter(QWidget):
    """AI prediction confidence meter."""

    def __init__(self, theme_name: str = "cyberpunk", parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self.theme = THEMES[theme_name]
        self.confidence = 0.0
        self.predicted_move: Optional[Move] = None
        self.setMinimumHeight(60)

    def update_confidence(self, confidence: float, predicted_move: Optional[Move] = None) -> None:
        self.confidence = max(0.0, min(1.0, confidence))
        self.predicted_move = predicted_move
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(10, 10, -10, -10)

        # Background track
        track_rect = QRectF(rect.left(), rect.center().y() - 8, rect.width(), 16)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.theme.bg_tertiary))
        painter.drawRoundedRect(track_rect, 8, 8)

        # Confidence fill
        fill_width = self.confidence * rect.width()
        fill_rect = QRectF(rect.left(), rect.center().y() - 8, fill_width, 16)

        # Gradient based on confidence
        gradient = QLinearGradient(fill_rect.topLeft(), fill_rect.topRight())
        if self.confidence < 0.3:
            gradient.setColorAt(0, QColor(self.theme.accent_warning))
            gradient.setColorAt(1, QColor(self.theme.accent_warning).lighter(150))
        elif self.confidence < 0.6:
            gradient.setColorAt(0, QColor(self.theme.accent_tertiary))
            gradient.setColorAt(1, QColor(self.theme.accent_tertiary).lighter(150))
        else:
            gradient.setColorAt(0, QColor(self.theme.accent_primary))
            gradient.setColorAt(1, QColor(self.theme.accent_primary).lighter(150))

        painter.setBrush(gradient)
        painter.drawRoundedRect(fill_rect, 8, 8)

        # Labels
        painter.setFont(QFont("JetBrains Mono", 9))
        painter.setPen(QPen(QColor(self.theme.text_secondary)))
        painter.drawText(
            QRectF(rect.left(), rect.top(), rect.width(), 20),
            Qt.AlignmentFlag.AlignLeft,
            f"Confianza IA: {self.confidence*100:.0f}%"
        )

        if self.predicted_move:
            painter.setPen(QPen(QColor(self.theme.accent_primary)))
            painter.drawText(
                QRectF(rect.left(), rect.top(), rect.width(), 20),
                Qt.AlignmentFlag.AlignRight,
                f"Predice: {self.predicted_move.emoji} {self.predicted_move.name_es}"
            )


class RoundLogPanel(QWidget):
    """Scrolling log of round results."""

    def __init__(self, theme_name: str = "cyberpunk", max_lines: int = 20, parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self.theme = THEMES[theme_name]
        self.max_lines = max_lines
        self.lines: list[tuple[str, str]] = []  # (text, color)

        self.setObjectName("LogPanel")
        self.setMinimumWidth(250)

    def add_entry(self, text: str, color: str = None) -> None:
        if color is None:
            color = self.theme.text_primary
        self.lines.append((text, color))
        if len(self.lines) > self.max_lines:
            self.lines.pop(0)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(10, 10, -10, -10)

        # Background
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.theme.bg_secondary))
        painter.drawRoundedRect(rect, 8, 8)

        # Draw lines from bottom up
        font = QFont("JetBrains Mono", 10)
        painter.setFont(font)
        fm = QFontMetrics(font)
        line_height = fm.height() + 2

        y = rect.bottom() - 5
        for text, color in reversed(self.lines):
            y -= line_height
            if y < rect.top():
                break
            painter.setPen(QPen(QColor(color)))
            painter.drawText(rect.left() + 5, y + fm.ascent(), text)

    def sizeHint(self):
        from PySide6.QtCore import QSize
        return QSize(250, 300)


class EloDisplay(QWidget):
    """ELO rating display with tier badge."""

    TIERS = [
        (0, "Hierro", "#797d7f"),
        (800, "Bronce", "#cd7f32"),
        (1000, "Plata", "#c0c0c0"),
        (1200, "Oro", "#ffd700"),
        (1400, "Platino", "#00ffff"),
        (1600, "Diamante", "#b9f2ff"),
        (1800, "Maestro", "#ff6b6b"),
        (2000, "Gran Maestro", "#ff00ff"),
    ]

    def __init__(self, theme_name: str = "cyberpunk", parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self.theme = THEMES[theme_name]
        self.elo = 1000
        self.setFixedSize(132, 80)

    def set_elo(self, elo: int) -> None:
        self.elo = elo
        self.update()

    def _get_tier(self) -> tuple[str, str]:
        for threshold, name, color in reversed(self.TIERS):
            if self.elo >= threshold:
                return name, color
        return "Hierro", "#797d7f"

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(10, 10, -10, -10)
        tier_name, tier_color = self._get_tier()

        # Background card
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.theme.bg_card))
        painter.drawRoundedRect(rect, 12, 12)

        # Tier badge
        badge_rect = QRectF(rect.left() + 10, rect.top() + 10, 100, 28)
        color = QColor(tier_color)
        color.setAlpha(200)
        painter.setBrush(color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(badge_rect, 14, 14)

        painter.setFont(QFont("JetBrains Mono", 9, QFont.Weight.Bold))
        painter.setPen(QPen(QColor(self.theme.text_on_accent)))
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, tier_name)

        # ELO number
        painter.setFont(QFont("JetBrains Mono", 28, QFont.Weight.Bold))
        painter.setPen(QPen(QColor(self.theme.accent_primary)))
        painter.drawText(
            QRectF(rect.left(), rect.top() + 35, rect.width(), 40),
            Qt.AlignmentFlag.AlignHCenter,
            str(self.elo)
        )

        painter.setFont(QFont("JetBrains Mono", 9))
        painter.setPen(QPen(QColor(self.theme.text_muted)))
        painter.drawText(
            QRectF(rect.left(), rect.top() + 65, rect.width(), 20),
            Qt.AlignmentFlag.AlignHCenter,
            "ELO Rating"
        )
