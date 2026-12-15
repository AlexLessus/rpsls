"""Game state, tournament, and statistics models."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
import json

from .moves import Move, Outcome, MatchResult
from .ai import AIEngine, DifficultyLevel


class GameMode(Enum):
    SINGLE = "single"
    TOURNAMENT = "tournament"
    ENDLESS = "endless"


@dataclass
class RoundRecord:
    """Single round record for history/replay."""
    round_num: int
    player_move: Move
    ai_move: Move
    outcome: Outcome
    timestamp: datetime = field(default_factory=datetime.now)
    ai_confidence: float = 0.0
    prediction_breakdown: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "round": self.round_num,
            "player": self.player_move.name_es,
            "ai": self.ai_move.name_es,
            "outcome": self.outcome.name,
            "timestamp": self.timestamp.isoformat(),
            "ai_confidence": self.ai_confidence,
            "prediction": self.prediction_breakdown,
        }

    @classmethod
    def from_dict(cls, data: dict) -> RoundRecord:
        return cls(
            round_num=data["round"],
            player_move=Move.from_string(data["player"]),
            ai_move=Move.from_string(data["ai"]),
            outcome=Outcome[data["outcome"]],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            ai_confidence=data.get("ai_confidence", 0.0),
            prediction_breakdown=data.get("prediction", {}),
        )


@dataclass
class GameStats:
    """Aggregated game statistics."""
    total_rounds: int = 0
    player_wins: int = 0
    ai_wins: int = 0
    draws: int = 0
    current_streak: int = 0  # positive = player, negative = AI
    best_streak: int = 0
    worst_streak: int = 0
    move_counts: dict[Move, int] = field(default_factory=lambda: {m: 0 for m in Move})
    outcome_history: list[Outcome] = field(default_factory=list)

    @property
    def player_win_rate(self) -> float:
        if self.total_rounds == 0:
            return 0.0
        return self.player_wins / self.total_rounds

    @property
    def ai_win_rate(self) -> float:
        if self.total_rounds == 0:
            return 0.0
        return self.ai_wins / self.total_rounds

    def record_round(self, result: MatchResult, ai_confidence: float = 0.0) -> None:
        self.total_rounds += 1
        self.move_counts[result.player_move] += 1
        self.outcome_history.append(result.outcome)

        if result.outcome == Outcome.PLAYER_WIN:
            self.player_wins += 1
            self.current_streak = max(1, self.current_streak + 1)
            self.best_streak = max(self.best_streak, self.current_streak)
        elif result.outcome == Outcome.AI_WIN:
            self.ai_wins += 1
            self.current_streak = min(-1, self.current_streak - 1)
            self.worst_streak = min(self.worst_streak, self.current_streak)
        else:
            self.draws += 1
            # Streak breaks on draw
            self.current_streak = 0


@dataclass
class PlayerProfile:
    """Persistent player profile with ELO and achievements."""
    name: str = "Jugador"
    elo: int = 1000
    total_games: int = 0
    total_wins: int = 0
    total_losses: int = 0
    total_draws: int = 0
    best_streak: int = 0
    achievements: set[str] = field(default_factory=set)
    created_at: datetime = field(default_factory=datetime.now)
    last_played: datetime = field(default_factory=datetime.now)

    @property
    def win_rate(self) -> float:
        if self.total_games == 0:
            return 0.0
        return self.total_wins / self.total_games

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "elo": self.elo,
            "total_games": self.total_games,
            "total_wins": self.total_wins,
            "total_losses": self.total_losses,
            "total_draws": self.total_draws,
            "best_streak": self.best_streak,
            "achievements": list(self.achievements),
            "created_at": self.created_at.isoformat(),
            "last_played": self.last_played.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> PlayerProfile:
        p = cls(
            name=data["name"],
            elo=data["elo"],
            total_games=data["total_games"],
            total_wins=data["total_wins"],
            total_losses=data["total_losses"],
            total_draws=data["total_draws"],
            best_streak=data["best_streak"],
            achievements=set(data.get("achievements", [])),
            created_at=datetime.fromisoformat(data["created_at"]),
            last_played=datetime.fromisoformat(data["last_played"]),
        )
        return p


@dataclass
class TournamentConfig:
    """Tournament configuration."""
    mode: GameMode = GameMode.TOURNAMENT
    best_of: int = 5  # 3, 5, 7, 9
    difficulty: str = DifficultyLevel.NORMAL
    player_name: str = "Jugador"


@dataclass
class TournamentState:
    """Current tournament state."""
    config: TournamentConfig
    current_game: int = 1
    player_game_wins: int = 0
    ai_game_wins: int = 0
    game_stats: list[GameStats] = field(default_factory=list)
    current_stats: GameStats = field(default_factory=GameStats)
    is_finished: bool = False
    winner: Optional[str] = None  # "player", "ai", or None

    @property
    def games_needed_to_win(self) -> int:
        return (self.config.best_of // 2) + 1

    @property
    def max_games(self) -> int:
        return self.config.best_of

    def record_game_result(self, stats: GameStats) -> None:
        self.game_stats.append(stats)
        if stats.player_wins > stats.ai_wins:
            self.player_game_wins += 1
        elif stats.ai_wins > stats.player_wins:
            self.ai_game_wins += 1

        # Check if tournament is decided
        if self.player_game_wins >= self.games_needed_to_win:
            self.is_finished = True
            self.winner = "player"
        elif self.ai_game_wins >= self.games_needed_to_win:
            self.is_finished = True
            self.winner = "ai"
        elif len(self.game_stats) >= self.max_games:
            self.is_finished = True
            self.winner = "player" if self.player_game_wins > self.ai_game_wins else "ai"

        self.current_game += 1
        self.current_stats = GameStats()


class EloCalculator:
    """ELO rating calculator."""
    K_FACTOR = 32
    INITIAL_RATING = 1000

    @staticmethod
    def expected_score(rating_a: int, rating_b: int) -> float:
        return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))

    @classmethod
    def update_ratings(cls, rating_a: int, rating_b: int, score_a: float) -> tuple[int, int]:
        """
        Update ratings after a match.
        score_a: 1.0 = A wins, 0.5 = draw, 0.0 = B wins
        """
        ea = cls.expected_score(rating_a, rating_b)
        eb = cls.expected_score(rating_b, rating_a)
        new_a = rating_a + cls.K_FACTOR * (score_a - ea)
        new_b = rating_b + cls.K_FACTOR * ((1 - score_a) - eb)
        return round(new_a), round(new_b)


# Achievement definitions
ACHIEVEMENTS = {
    "first_win": ("Primera Victoria", "Gana tu primera partida"),
    "streak_3": ("En Rachita", "Gana 3 rondas seguidas"),
    "streak_5": ("Imparable", "Gana 5 rondas seguidas"),
    "streak_10": ("Leyenda", "Gana 10 rondas seguidas"),
    "beat_expert": ("Maestro", "Gana contra IA Experta"),
    "perfect_game": ("Partida Perfecta", "Gana 3-0 en un mejor de 5"),
    "comeback": ("Remontada", "Gana un torneo perdiendo 0-2"),
    "all_moves": ("Polifacético", "Usa los 5 movimientos en una partida"),
    "hundred_games": ("Centurión", "Juega 100 partidas"),
}


def check_achievements(profile: PlayerProfile, stats: GameStats, tournament: TournamentState | None = None) -> list[str]:
    """Check and return newly unlocked achievements."""
    new_achievements = []

    if (profile.total_wins >= 1 or stats.player_wins >= 1) and "first_win" not in profile.achievements:
        new_achievements.append("first_win")

    if stats.best_streak >= 3 and "streak_3" not in profile.achievements:
        new_achievements.append("streak_3")
    if stats.best_streak >= 5 and "streak_5" not in profile.achievements:
        new_achievements.append("streak_5")
    if stats.best_streak >= 10 and "streak_10" not in profile.achievements:
        new_achievements.append("streak_10")

    if tournament and tournament.config.difficulty == DifficultyLevel.EXPERT and tournament.winner == "player":
        if "beat_expert" not in profile.achievements:
            new_achievements.append("beat_expert")

    if tournament and tournament.config.best_of == 5:
        if stats.player_wins == 3 and stats.ai_wins == 0 and "perfect_game" not in profile.achievements:
            new_achievements.append("perfect_game")

    if tournament and tournament.winner == "player":
        if tournament.player_game_wins == 3 and tournament.ai_game_wins >= 2:
            if "comeback" not in profile.achievements:
                new_achievements.append("comeback")

    if len(stats.move_counts) == 5 and all(v > 0 for v in stats.move_counts.values()):
        if "all_moves" not in profile.achievements:
            new_achievements.append("all_moves")

    if profile.total_games >= 100 and "hundred_games" not in profile.achievements:
        new_achievements.append("hundred_games")

    return new_achievements