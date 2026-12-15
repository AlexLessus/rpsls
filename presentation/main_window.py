"""Main application window."""
from __future__ import annotations
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QTimer, QSettings, QSize
from PySide6.QtGui import QIcon, QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QComboBox, QGroupBox, QMessageBox,
    QTabWidget, QSplitter, QStackedWidget, QDialog, QDialogButtonBox,
    QFormLayout, QSpinBox, QCheckBox, QSlider, QFileDialog, QSizePolicy
)

from domain.moves import Move, Outcome
from domain.ai import AIEngine, DifficultyLevel
from domain.game import (
    GameStats, PlayerProfile, TournamentConfig, TournamentState, GameMode,
    EloCalculator, ACHIEVEMENTS
)
from application.game_use_case import GameUseCase, create_game
from infrastructure.persistence import (
    JsonStorage, ProfileRepository, SettingsRepository, HistoryRepository
)
from presentation.theme import apply_theme, THEMES
from presentation.widgets import (
    MoveButton, MoveDisplay, StatCard, WinRateChart,
    MoveHeatmap, ConfidenceMeter, RoundLogPanel, EloDisplay
)


class SettingsDialog(QDialog):
    """Settings configuration dialog."""

    def __init__(self, settings_repo: SettingsRepository, parent=None):
        super().__init__(parent)
        self.settings_repo = settings_repo
        self.setWindowTitle("Configuración")
        self.setModal(True)
        self.resize(400, 500)

        layout = QVBoxLayout(self)
        settings = settings_repo.load()

        # Theme
        form = QFormLayout()
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(list(THEMES.keys()))
        self.theme_combo.setCurrentText(settings.get("theme", "cyberpunk"))
        form.addRow("Tema:", self.theme_combo)

        # Difficulty
        self.difficulty_combo = QComboBox()
        self.difficulty_combo.addItems([
            DifficultyLevel.EASY, DifficultyLevel.NORMAL,
            DifficultyLevel.HARD, DifficultyLevel.EXPERT, DifficultyLevel.ADAPTIVE
        ])
        self.difficulty_combo.setCurrentText(settings.get("difficulty", "normal"))
        form.addRow("Dificultad IA:", self.difficulty_combo)

        # Player name
        self.name_edit = QComboBox()
        self.name_edit.setEditable(True)
        self.name_edit.setCurrentText(settings.get("player_name", "Jugador"))
        form.addRow("Nombre:", self.name_edit)

        # Sound
        self.sound_check = QCheckBox("Sonidos activados")
        self.sound_check.setChecked(settings.get("sound_enabled", True))
        form.addRow(self.sound_check)

        self.music_slider = QSlider(Qt.Orientation.Horizontal)
        self.music_slider.setRange(0, 100)
        self.music_slider.setValue(int(settings.get("music_volume", 0.5) * 100))
        form.addRow("Volumen música:", self.music_slider)

        self.sfx_slider = QSlider(Qt.Orientation.Horizontal)
        self.sfx_slider.setRange(0, 100)
        self.sfx_slider.setValue(int(settings.get("sfx_volume", 0.7) * 100))
        form.addRow("Volumen efectos:", self.sfx_slider)

        # Animations
        self.anim_check = QCheckBox("Animaciones activadas")
        self.anim_check.setChecked(settings.get("animations_enabled", True))
        form.addRow(self.anim_check)

        # AI thoughts
        self.thoughts_check = QCheckBox("Mostrar pensamientos de IA")
        self.thoughts_check.setChecked(settings.get("show_ai_thoughts", True))
        form.addRow(self.thoughts_check)

        layout.addLayout(form)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_settings(self) -> dict:
        return {
            "theme": self.theme_combo.currentText(),
            "difficulty": self.difficulty_combo.currentText(),
            "player_name": self.name_edit.currentText(),
            "sound_enabled": self.sound_check.isChecked(),
            "music_volume": self.music_slider.value() / 100,
            "sfx_volume": self.sfx_slider.value() / 100,
            "animations_enabled": self.anim_check.isChecked(),
            "show_ai_thoughts": self.thoughts_check.isChecked(),
        }


class TournamentSetupDialog(QDialog):
    """Dialog to configure tournament."""

    def __init__(self, settings_repo: SettingsRepository, parent=None):
        super().__init__(parent)
        self.settings_repo = settings_repo
        self.setWindowTitle("Nuevo Torneo")
        self.setModal(True)
        self.resize(350, 300)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        settings = settings_repo.load()

        self.name_edit = QComboBox()
        self.name_edit.setEditable(True)
        self.name_edit.setCurrentText(settings.get("player_name", "Jugador"))
        form.addRow("Tu nombre:", self.name_edit)

        self.best_of_spin = QSpinBox()
        self.best_of_spin.setRange(3, 9)
        self.best_of_spin.setSingleStep(2)
        self.best_of_spin.setValue(5)
        form.addRow("Mejor de:", self.best_of_spin)

        self.difficulty_combo = QComboBox()
        self.difficulty_combo.addItems([
            DifficultyLevel.EASY, DifficultyLevel.NORMAL,
            DifficultyLevel.HARD, DifficultyLevel.EXPERT
        ])
        self.difficulty_combo.setCurrentText(settings.get("difficulty", "normal"))
        form.addRow("Dificultad:", self.difficulty_combo)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_config(self) -> TournamentConfig:
        return TournamentConfig(
            mode=GameMode.TOURNAMENT,
            best_of=self.best_of_spin.value(),
            difficulty=self.difficulty_combo.currentText(),
            player_name=self.name_edit.currentText(),
        )


class AchievementDialog(QDialog):
    """Show unlocked achievements."""

    def __init__(self, achievements: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("¡Logros Desbloqueados!")
        self.setModal(True)
        self.resize(400, 300)

        layout = QVBoxLayout(self)

        title = QLabel("🏆 ¡Nuevos Logros!")
        title.setProperty("title", True)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        for ach_id in achievements:
            name, desc = ACHIEVEMENTS.get(ach_id, (ach_id, ""))
            ach_widget = QWidget()
            ach_layout = QHBoxLayout(ach_widget)
            ach_layout.setContentsMargins(10, 10, 10, 10)

            icon = QLabel("🏅")
            icon.setStyleSheet("font-size: 24px;")
            ach_layout.addWidget(icon)

            text_layout = QVBoxLayout()
            name_label = QLabel(name)
            name_label.setStyleSheet("font-weight: bold; font-size: 14px; color: #ffbe0b;")
            text_layout.addWidget(name_label)

            desc_label = QLabel(desc)
            desc_label.setStyleSheet("color: #8b9cc3; font-size: 12px;")
            text_layout.addWidget(desc_label)

            ach_layout.addLayout(text_layout)
            ach_layout.addStretch()
            layout.addWidget(ach_widget)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)


class MainWindow(QMainWindow):
    """Main game window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Piedra-Papel-Tijera-Lagarto-Spock Pro")
        self.resize(1200, 800)
        self.setMinimumSize(1000, 700)

        # Initialize infrastructure
        data_dir = Path.home() / ".rpsls_pro"
        self.storage = JsonStorage(data_dir)
        self.profile_repo = ProfileRepository(self.storage)
        self.settings_repo = SettingsRepository(self.storage)
        self.history_repo = HistoryRepository(self.storage)

        # Load settings
        self.settings = self.settings_repo.load()
        self.current_theme = self.settings.get("theme", "cyberpunk")

        # Apply theme to the application
        from PySide6.QtWidgets import QApplication
        apply_theme(QApplication.instance(), self.current_theme)

        # Game state
        self.game_use_case: Optional[GameUseCase] = None
        self.profile: Optional[PlayerProfile] = None
        self.tournament: Optional[TournamentState] = None
        self.is_tournament = False

        # Move buttons
        self.move_buttons: dict[Move, MoveButton] = {}

        # Setup UI
        self._setup_ui()
        self._setup_shortcuts()
        self._load_profile()
        self._new_game()

    def _setup_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)

        # Left panel - Game area
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setSpacing(16)

        # Title bar
        title_bar = QHBoxLayout()
        title = QLabel("RPSLS Pro")
        title.setProperty("title", True)
        title_bar.addWidget(title)
        title_bar.addStretch()

        # ELO display
        self.elo_display = EloDisplay(self.current_theme)
        title_bar.addWidget(self.elo_display)

        # Menu button
        menu_btn = QPushButton("☰")
        menu_btn.setFixedSize(40, 40)
        menu_btn.clicked.connect(self._show_menu)
        title_bar.addWidget(menu_btn)

        left_layout.addLayout(title_bar)

        # Move displays
        displays_layout = QHBoxLayout()
        displays_layout.setSpacing(20)

        self.ai_display = MoveDisplay("COMPUTADORA", self.current_theme)
        self.player_display = MoveDisplay("TÚ", self.current_theme)

        displays_layout.addWidget(self.ai_display)
        displays_layout.addWidget(self.player_display)
        left_layout.addLayout(displays_layout)

        # Result label
        self.result_label = QLabel("Elige tu movimiento")
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_label.setStyleSheet("font-size: 18px; font-weight: 600; color: #00ffc8; padding: 10px;")
        left_layout.addWidget(self.result_label)

        # Explanation label
        self.explanation_label = QLabel("")
        self.explanation_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.explanation_label.setStyleSheet("font-size: 13px; color: #8b9cc3; padding: 5px;")
        self.explanation_label.setWordWrap(True)
        left_layout.addWidget(self.explanation_label)

        # Move buttons: single centered row of 5 fixed-size buttons.
        # (A 2-row grid overflowed vertically and overlapped; fixed size
        # buttons in one row fit the left panel at 1200px and scale fine.)
        moves_row = QHBoxLayout()
        moves_row.setSpacing(12)
        moves_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for move in Move:
            btn = MoveButton(move, self.current_theme)
            btn.clicked.connect(lambda checked, m=move: self._on_move_clicked(m))
            self.move_buttons[move] = btn
            moves_row.addWidget(btn)

        moves_container = QWidget()
        moves_container.setLayout(moves_row)
        moves_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        left_layout.addWidget(moves_container)

        # Confidence meter
        self.confidence_meter = ConfidenceMeter(self.current_theme)
        left_layout.addWidget(self.confidence_meter)

        # End game button
        self.end_game_btn = QPushButton("🛑  Fin de Juego")
        self.end_game_btn.setProperty("danger", True)
        self.end_game_btn.setMinimumHeight(50)
        self.end_game_btn.clicked.connect(self._end_game)
        left_layout.addWidget(self.end_game_btn)

        main_layout.addWidget(left_panel, stretch=2)

        # Right panel - Stats & Dashboard
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setSpacing(16)

        # Tabs for different views
        self.tabs = QTabWidget()
        right_layout.addWidget(self.tabs, stretch=1)

        # --- Stats Tab ---
        stats_tab = QWidget()
        stats_layout = QVBoxLayout(stats_tab)
        stats_layout.setSpacing(12)

        # Stat cards row
        cards_layout = QHBoxLayout()
        self.stat_wins = StatCard("VICTORIAS", "0", self.current_theme)
        self.stat_losses = StatCard("DERROTAS", "0", self.current_theme)
        self.stat_draws = StatCard("EMPATES", "0", self.current_theme)
        self.stat_streak = StatCard("RACHA", "0", self.current_theme)
        self.stat_winrate = StatCard("WIN RATE", "0%", self.current_theme)

        for card in [self.stat_wins, self.stat_losses, self.stat_draws, self.stat_streak, self.stat_winrate]:
            cards_layout.addWidget(card)

        stats_layout.addLayout(cards_layout)

        # Win rate chart
        chart_group = QGroupBox("📈  Evolución de Partida")
        chart_layout = QVBoxLayout(chart_group)
        self.winrate_chart = WinRateChart(self.current_theme)
        chart_layout.addWidget(self.winrate_chart)
        stats_layout.addWidget(chart_group)

        # Move heatmap
        heatmap_group = QGroupBox("🔥  Tus Patrones de Juego")
        heatmap_layout = QVBoxLayout(heatmap_group)
        self.move_heatmap = MoveHeatmap(self.current_theme)
        heatmap_layout.addWidget(self.move_heatmap)
        stats_layout.addWidget(heatmap_group)

        self.tabs.addTab(stats_tab, "📊  Estadísticas")

        # --- Log Tab ---
        log_tab = QWidget()
        log_layout = QVBoxLayout(log_tab)
        self.round_log = RoundLogPanel(self.current_theme)
        log_layout.addWidget(self.round_log)
        self.tabs.addTab(log_tab, "📜  Historial")

        # --- Profile Tab ---
        profile_tab = QWidget()
        profile_layout = QVBoxLayout(profile_tab)

        self.profile_elo = EloDisplay(self.current_theme)
        profile_layout.addWidget(self.profile_elo)

        # Achievements
        ach_group = QGroupBox("🏆  Logros")
        ach_layout = QVBoxLayout(ach_group)
        self.achievements_container = QWidget()
        self.achievements_layout = QVBoxLayout(self.achievements_container)
        self.achievements_layout.setSpacing(8)
        ach_layout.addWidget(self.achievements_container)
        profile_layout.addWidget(ach_group)

        profile_layout.addStretch()
        self.tabs.addTab(profile_tab, "👤  Perfil")

        main_layout.addWidget(right_panel, stretch=1)

        # Menu bar
        self._setup_menu_bar()

        # Status bar
        self.statusBar().showMessage("Listo - Elige tu movimiento para empezar")

    def _setup_menu_bar(self) -> None:
        menubar = self.menuBar()

        # Game menu
        game_menu = menubar.addMenu("🎮  Juego")

        new_game_action = QAction("Nueva Partida", self)
        new_game_action.setShortcut(QKeySequence("Ctrl+N"))
        new_game_action.triggered.connect(self._new_game)
        game_menu.addAction(new_game_action)

        tournament_action = QAction("Nuevo Torneo...", self)
        tournament_action.setShortcut(QKeySequence("Ctrl+T"))
        tournament_action.triggered.connect(self._start_tournament)
        game_menu.addAction(tournament_action)

        game_menu.addSeparator()

        settings_action = QAction("Configuración...", self)
        settings_action.setShortcut(QKeySequence("Ctrl+,"))
        settings_action.triggered.connect(self._show_settings)
        game_menu.addAction(settings_action)

        game_menu.addSeparator()

        export_action = QAction("Exportar Partida...", self)
        export_action.triggered.connect(self._export_game)
        game_menu.addAction(export_action)

        quit_action = QAction("Salir", self)
        quit_action.setShortcut(QKeySequence("Ctrl+Q"))
        quit_action.triggered.connect(self.close)
        game_menu.addAction(quit_action)

        # View menu
        view_menu = menubar.addMenu("👁  Ver")

        for theme_name in THEMES.keys():
            action = QAction(theme_name.capitalize(), self)
            action.setCheckable(True)
            action.setChecked(theme_name == self.current_theme)
            action.triggered.connect(lambda checked, t=theme_name: self._change_theme(t))
            view_menu.addAction(action)

        # Help menu
        help_menu = menubar.addMenu("❓  Ayuda")

        rules_action = QAction("Reglas del Juego", self)
        rules_action.triggered.connect(self._show_rules)
        help_menu.addAction(rules_action)

        about_action = QAction("Acerca de", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _setup_shortcuts(self) -> None:
        # Number keys 1-5 for moves
        for i, move in enumerate(Move):
            shortcut = QShortcut(QKeySequence(str(i + 1)), self)
            shortcut.activated.connect(lambda m=move: self._on_move_clicked(m))

        # Space for random move
        space_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Space), self)
        space_shortcut.activated.connect(self._random_move)

    def _load_profile(self) -> None:
        name = self.settings.get("player_name", "Jugador")
        self.profile = self.profile_repo.load_or_create(name)
        self._update_profile_display()

    def _update_profile_display(self) -> None:
        if self.profile:
            self.profile_elo.set_elo(self.profile.elo)
            self._render_achievements()

    def _render_achievements(self) -> None:
        # Clear existing
        while self.achievements_layout.count():
            item = self.achievements_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for ach_id in sorted(self.profile.achievements):
            name, desc = ACHIEVEMENTS.get(ach_id, (ach_id, ""))
            widget = QWidget()
            layout = QHBoxLayout(widget)
            layout.setContentsMargins(8, 8, 8, 8)

            icon = QLabel("🏅")
            icon.setStyleSheet("font-size: 20px;")
            layout.addWidget(icon)

            text_layout = QVBoxLayout()
            name_label = QLabel(name)
            name_label.setStyleSheet("font-weight: bold; color: #ffbe0b;")
            text_layout.addWidget(name_label)

            desc_label = QLabel(desc)
            desc_label.setStyleSheet("color: #8b9cc3; font-size: 11px;")
            text_layout.addWidget(desc_label)

            layout.addLayout(text_layout)
            layout.addStretch()
            self.achievements_layout.addWidget(widget)

        # Locked achievements (grayed out)
        for ach_id, (name, desc) in ACHIEVEMENTS.items():
            if ach_id not in self.profile.achievements:
                widget = QWidget()
                layout = QHBoxLayout(widget)
                layout.setContentsMargins(8, 8, 8, 8)

                icon = QLabel("🔒")
                icon.setStyleSheet("font-size: 20px; opacity: 0.4;")
                layout.addWidget(icon)

                text_layout = QVBoxLayout()
                name_label = QLabel(f"{name} (?)")
                name_label.setStyleSheet("color: #4a5a7a;")
                text_layout.addWidget(name_label)

                desc_label = QLabel(desc)
                desc_label.setStyleSheet("color: #4a5a7a; font-size: 11px;")
                text_layout.addWidget(desc_label)

                layout.addLayout(text_layout)
                layout.addStretch()
                self.achievements_layout.addWidget(widget)

    def _new_game(self) -> None:
        """Start a new single game."""
        self.is_tournament = False
        difficulty = self.settings.get("difficulty", "normal")
        player_name = self.settings.get("player_name", "Jugador")

        self.game_use_case, self.profile, self.tournament = create_game(
            difficulty=difficulty,
            player_name=player_name,
        )
        self._reset_ui_for_new_game()

    def _start_tournament(self) -> None:
        """Start a new tournament."""
        dialog = TournamentSetupDialog(self.settings_repo, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            config = dialog.get_config()
            self.is_tournament = True

            self.game_use_case, self.profile, self.tournament = create_game(
                difficulty=config.difficulty,
                player_name=config.player_name,
                tournament_config=config,
            )
            self._reset_ui_for_new_game()
            self._update_tournament_ui()

    def _reset_ui_for_new_game(self) -> None:
        """Reset UI state for new game."""
        # Reset displays
        self.ai_display.set_move(Move.ROCK, animated=False)
        self.ai_display.move_label.setText("?")
        self.ai_display.name_label.setText("—")
        self.player_display.set_move(Move.ROCK, animated=False)
        self.player_display.move_label.setText("?")
        self.player_display.name_label.setText("—")

        # Reset result
        self.result_label.setText("Elige tu movimiento")
        self.explanation_label.setText("")

        # Reset stats
        for card in [self.stat_wins, self.stat_losses, self.stat_draws, self.stat_streak, self.stat_winrate]:
            card.set_value(0, animated=False)

        # Reset charts
        self.winrate_chart.player_rates.clear()
        self.winrate_chart.ai_rates.clear()
        self.winrate_chart.draw_rates.clear()
        self.winrate_chart.update()

        self.move_heatmap.frequencies = [0.0] * 5
        self.move_heatmap.update()

        self.confidence_meter.confidence = 0.0
        self.confidence_meter.predicted_move = None
        self.confidence_meter.update()

        self.round_log.lines.clear()
        self.round_log.update()

        # Enable all move buttons
        for btn in self.move_buttons.values():
            btn.setEnabled(True)
            btn.set_selected(False)

        self.statusBar().showMessage("Nueva partida - ¡Tu turno!")

    def _update_tournament_ui(self) -> None:
        if self.tournament:
            self.result_label.setText(
                f"Torneo: Mejor de {self.tournament.config.best_of}  |  "
                f"Partida {self.tournament.current_game}  |  "
                f"Tú {self.tournament.player_game_wins} - {self.tournament.ai_game_wins} IA"
            )

    def _on_move_clicked(self, move: Move) -> None:
        """Handle player move selection."""
        if not self.game_use_case:
            return

        # Disable buttons during processing
        for btn in self.move_buttons.values():
            btn.setEnabled(False)

        # Highlight selected
        for m, btn in self.move_buttons.items():
            btn.set_selected(m == move)

        # Play round
        result = self.game_use_case.play_round(move)

        # Update displays with animation
        self.player_display.set_move(result.match_result.player_move)
        self.ai_display.set_move(result.match_result.ai_move)

        # Set winner/loser styling
        is_player_win = result.match_result.outcome == Outcome.PLAYER_WIN
        is_ai_win = result.match_result.outcome == Outcome.AI_WIN

        self.player_display.set_outcome(is_player_win, is_ai_win)
        self.ai_display.set_outcome(is_ai_win, is_player_win)

        # Update result text
        outcome_text = {
            Outcome.PLAYER_WIN: "¡GANASTE! 🎉",
            Outcome.AI_WIN: "PERDISTE 😢",
            Outcome.DRAW: "EMPATE 🤝",
        }
        self.result_label.setText(outcome_text[result.match_result.outcome])
        self.explanation_label.setText(result.match_result.explanation)

        # Update stats cards
        stats = result.stats
        self.stat_wins.set_value(stats.player_wins)
        self.stat_losses.set_value(stats.ai_wins)
        self.stat_draws.set_value(stats.draws)
        self.stat_streak.set_value(stats.current_streak if stats.current_streak > 0 else stats.current_streak)
        self.stat_winrate.set_value(int(stats.player_win_rate * 100))

        # Update charts
        total = stats.total_rounds
        if total > 0:
            self.winrate_chart.add_point(
                stats.player_wins / total,
                stats.ai_wins / total,
                stats.draws / total,
            )

        # Update heatmap
        freq = self.game_use_case.ai.get_move_frequencies()
        self.move_heatmap.update_frequencies(freq.tolist())

        # Update confidence meter
        pred = self.game_use_case.ai.explain_prediction(self.game_use_case.history[:-1])
        predicted = Move.from_string(pred["predicted_move"]) if "predicted_move" in pred else None
        self.confidence_meter.update_confidence(result.round_record.ai_confidence, predicted)

        # Add to log
        outcome_emoji = {"PLAYER_WIN": "✅", "AI_WIN": "❌", "DRAW": "➖"}
        log_text = f"R{result.round_record.round_num}: {move.emoji} vs {result.match_result.ai_move.emoji}  {outcome_emoji.get(result.match_result.outcome.name, '')}"
        log_color = {
            Outcome.PLAYER_WIN: "#00ff88",
            Outcome.AI_WIN: "#ff3366",
            Outcome.DRAW: "#ffaa00",
        }.get(result.match_result.outcome, "#e8f0fe")
        self.round_log.add_entry(log_text, log_color)

        # Show new achievements
        if result.new_achievements:
            QTimer.singleShot(500, lambda: self._show_achievements(result.new_achievements))

        # Check game over
        if result.is_game_over:
            QTimer.singleShot(1000, self._finish_game)
        else:
            # Re-enable buttons
            QTimer.singleShot(300, self._enable_move_buttons)

    def _enable_move_buttons(self) -> None:
        for btn in self.move_buttons.values():
            btn.setEnabled(True)
            btn.set_selected(False)

    def _finish_game(self) -> None:
        """Finish current game and show results."""
        if not self.game_use_case:
            return

        final_data = self.game_use_case.finish_game()

        # Save profile
        self.profile_repo.save(self.profile)

        # Save history
        game_id = self.history_repo.save_game(final_data)

        # Update profile display
        self._update_profile_display()

        # Show result dialog
        stats = final_data["final_stats"]
        msg = (
            f"Partida terminada\n\n"
            f"Rondas: {stats['rounds']}\n"
            f"Victorias: {stats['player_wins']}  |  Derrotas: {stats['ai_wins']}  |  Empates: {stats['draws']}\n"
            f"Win Rate: {stats['player_win_rate']*100:.1f}%\n"
            f"Mejor racha: {stats['best_streak']}\n\n"
            f"ELO: {self.profile.elo}"
        )

        if self.is_tournament and self.tournament:
            tourney = final_data["tournament"]
            if tourney and tourney["is_finished"]:
                msg += f"\n\n🏆 TORNEO TERMINADO\n"
                msg += f"Ganador: {'Tú' if tourney['winner'] == 'player' else 'IA'}\n"
                msg += f"Marcador: {tourney['player_games']} - {tourney['ai_games']}"

        QMessageBox.information(self, "Fin de Partida", msg)

        # If tournament continues, start next game
        if self.is_tournament and self.tournament and not self.tournament.is_finished:
            self.game_use_case.reset_for_new_game()
            self._reset_ui_for_new_game()
            self._update_tournament_ui()
        else:
            self.statusBar().showMessage("Partida terminada - Ctrl+N para nueva partida")

    def _end_game(self) -> None:
        """Handle end game button."""
        if self.game_use_case and self.game_use_case.stats.total_rounds > 0:
            reply = QMessageBox.question(
                self, "Confirmar",
                "¿Terminar la partida actual? Se guardarán las estadísticas.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._finish_game()
        else:
            self._new_game()

    def _random_move(self) -> None:
        """Play a random move."""
        import random
        move = Move(random.randrange(5))
        self._on_move_clicked(move)

    def _show_achievements(self, achievements: list[str]) -> None:
        dialog = AchievementDialog(achievements, self)
        dialog.exec()

    def _show_settings(self) -> None:
        dialog = SettingsDialog(self.settings_repo, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_settings = dialog.get_settings()
            self.settings_repo.save(new_settings)
            self.settings = new_settings

            # Apply theme change if needed
            if new_settings["theme"] != self.current_theme:
                self._change_theme(new_settings["theme"])

            # Reload profile if name changed
            if new_settings["player_name"] != self.profile.name:
                self.profile.name = new_settings["player_name"]
                self.profile_repo.save(self.profile)
                self._update_profile_display()

    def _change_theme(self, theme_name: str) -> None:
        self.current_theme = theme_name
        self.settings_repo.set("theme", theme_name)
        from PySide6.QtWidgets import QApplication
        apply_theme(QApplication.instance(), theme_name)

        # Update all themed widgets
        self._refresh_theme()

    def _refresh_theme(self) -> None:
        """Refresh theme on all custom widgets."""
        widgets_to_update = [
            self.ai_display, self.player_display,
            self.stat_wins, self.stat_losses, self.stat_draws, self.stat_streak, self.stat_winrate,
            self.winrate_chart, self.move_heatmap, self.confidence_meter,
            self.round_log, self.elo_display, self.profile_elo,
        ]
        for w in widgets_to_update:
            w.theme_name = self.current_theme
            w.theme = THEMES[self.current_theme]
            if hasattr(w, 'move_colors'):
                w.move_colors = MOVE_COLORS[self.current_theme]
            w.update()

        for btn in self.move_buttons.values():
            btn.theme_name = self.current_theme
            btn.theme = THEMES[self.current_theme]
            btn.move_colors = MOVE_COLORS[self.current_theme]
            btn.update()

    def _export_game(self) -> None:
        if not self.game_use_case or not self.game_use_case.round_records:
            QMessageBox.warning(self, "Exportar", "No hay partida para exportar.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Exportar Partida", "partida_rpsls.json", "JSON (*.json)"
        )
        if file_path:
            import json
            data = {
                "profile": self.profile.to_dict() if self.profile else {},
                "rounds": [r.to_dict() for r in self.game_use_case.round_records],
                "final_stats": {
                    "rounds": self.game_use_case.stats.total_rounds,
                    "player_wins": self.game_use_case.stats.player_wins,
                    "ai_wins": self.game_use_case.stats.ai_wins,
                    "draws": self.game_use_case.stats.draws,
                }
            }
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            QMessageBox.information(self, "Exportar", f"Partida exportada a {file_path}")

    def _show_rules(self) -> None:
        rules = """
        <h2>🪨📄✂️🦎🖖  Piedra-Papel-Tijera-Lagarto-Spock</h2>
        <p><b>Reglas de victoria:</b></p>
        <ul>
        <li>✂️ Tijera <b>corta</b> 📄 Papel</li>
        <li>📄 Papel <b>envuelve</b> 🪨 Piedra</li>
        <li>🪨 Piedra <b>aplasta</b> ✂️ Tijera</li>
        <li>🪨 Piedra <b>machaca</b> 🦎 Lagarto</li>
        <li>🦎 Lagarto <b>envenena</b> 🖖 Spock</li>
        <li>🖖 Spock <b>rompe</b> ✂️ Tijera</li>
        <li>✂️ Tijera <b>decapita</b> 🦎 Lagarto</li>
        <li>🦎 Lagarto <b>come</b> 📄 Papel</li>
        <li>📄 Papel <b>desautoriza</b> 🖖 Spock</li>
        <li>🖖 Spock <b>vaporiza</b> 🪨 Piedra</li>
        </ul>
        <p><b>IA Adaptativa:</b> Las primeras 3 jugadas son aleatorias. A partir de la 4ª, la IA analiza tus patrones (frecuencias, cadenas de Markov, secuencias repetidas) para predecir tu siguiente movimiento y contraatacar.</p>
        <p><b>Controles:</b> Teclas 1-5 para movimientos, Espacio para aleatorio, Ctrl+N nueva partida, Ctrl+T torneo.</p>
        """
        QMessageBox.information(self, "Reglas", rules)

    def _show_about(self) -> None:
        QMessageBox.about(self, "Acerca de",
            "RPSLS Pro v1.0\n\n"
            "Piedra-Papel-Tijera-Lagarto-Spock con IA adaptativa\n"
            "Clean Architecture + PySide6\n\n"
            "Desarrollado como práctica de IA - Unidad 4")

    def _show_menu(self) -> None:
        """Show context menu."""
        from PySide6.QtWidgets import QMenu
        menu = QMenu(self)
        menu.addAction("Nueva Partida (Ctrl+N)", self._new_game)
        menu.addAction("Nuevo Torneo (Ctrl+T)", self._start_tournament)
        menu.addSeparator()
        menu.addAction("Configuración (Ctrl+,)", self._show_settings)
        menu.addSeparator()
        menu.addAction("Salir (Ctrl+Q)", self.close)
        menu.exec(self.mapToGlobal(self.findChild(QPushButton, "").pos() if self.findChild(QPushButton, "") else self.rect().topRight()))

    def closeEvent(self, event) -> None:
        # Save settings
        self.settings_repo.save(self.settings)
        # Save profile
        if self.profile:
            self.profile_repo.save(self.profile)
        event.accept()
