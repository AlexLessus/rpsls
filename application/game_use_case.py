"""Game use case - orchestrates a single game round."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

from domain.moves import Move, Outcome, MatchResult, resolve
from domain.ai import AIEngine, DifficultyLevel
from domain.game import GameStats, RoundRecord, PlayerProfile, TournamentState, TournamentConfig, GameMode, check_achievements, EloCalculator


@dataclass
class RoundResult:
    """Result of playing a round."""
    match_result: MatchResult
    stats: GameStats
    round_record: RoundRecord
    new_achievements: list[str]
    is_game_over: bool = False
    tournament_state: Optional[TournamentState] = None


class GameUseCase:
    """Orchestrates game logic for single rounds and tournaments."""

    def __init__(
        self,
        ai_engine: AIEngine,
        profile: PlayerProfile,
        tournament: Optional[TournamentState] = None,
    ):
        self.ai = ai_engine
        self.profile = profile
        self.tournament = tournament
        self.stats = GameStats()
        self.history: list[Move] = []
        self.round_records: list[RoundRecord] = []
        self._round_number = 0

    def play_round(self, player_move: Move) -> RoundResult:
        """Play a single round and return comprehensive result."""
        self._round_number += 1

        # AI chooses move (based on history BEFORE this round)
        ai_move = self.ai.choose_move(self.history)

        # Resolve outcome
        outcome = resolve(player_move, ai_move)
        match_result = MatchResult(player_move, ai_move, outcome)

        # Record for AI learning (player move only - no cheating!)
        self.ai.record_player_move(player_move)
        self.ai.record_outcome(ai_move, outcome)

        # Update history
        self.history.append(player_move)

        # Create round record
        prediction = self.ai.explain_prediction(self.history[:-1])  # Before this move
        round_record = RoundRecord(
            round_num=self._round_number,
            player_move=player_move,
            ai_move=ai_move,
            outcome=outcome,
            ai_confidence=self.ai.prediction_confidence,
            prediction_breakdown=prediction,
        )
        self.round_records.append(round_record)

        # Update stats
        self.stats.record_round(match_result, self.ai.prediction_confidence)

        # Check achievements
        new_achievements = check_achievements(self.profile, self.stats, self.tournament)
        for ach in new_achievements:
            self.profile.achievements.add(ach)

        # Check game over conditions
        is_game_over = False
        if self.tournament:
            is_game_over = self.tournament.is_finished

        return RoundResult(
            match_result=match_result,
            stats=self.stats,
            round_record=round_record,
            new_achievements=new_achievements,
            is_game_over=is_game_over,
            tournament_state=self.tournament,
        )

    def finish_game(self) -> dict:
        """Finalize game, update profile and tournament."""
        # Update profile
        self.profile.total_games += 1
        self.profile.last_played = __import__('datetime').datetime.now()
        if self.stats.player_wins > self.stats.ai_wins:
            self.profile.total_wins += 1
        elif self.stats.ai_wins > self.stats.player_wins:
            self.profile.total_losses += 1
        else:
            self.profile.total_draws += 1
        self.profile.best_streak = max(self.profile.best_streak, self.stats.best_streak)

        # Update tournament if applicable
        tournament_result = None
        if self.tournament:
            self.tournament.record_game_result(self.stats)
            tournament_result = {
                "current_game": self.tournament.current_game,
                "player_games": self.tournament.player_game_wins,
                "ai_games": self.tournament.ai_game_wins,
                "is_finished": self.tournament.is_finished,
                "winner": self.tournament.winner,
            }
            # Update ELO based on tournament result
            if self.tournament.is_finished:
                ai_elo = 1000 + ({"easy": -200, "normal": 0, "hard": 200, "expert": 400}.get(self.ai.difficulty, 0))
                score = 1.0 if self.tournament.winner == "player" else 0.0
                new_player_elo, _ = EloCalculator.update_ratings(self.profile.elo, ai_elo, score)
                self.profile.elo = new_player_elo

        # Final achievement check
        final_achievements = check_achievements(self.profile, self.stats, self.tournament)
        for ach in final_achievements:
            self.profile.achievements.add(ach)

        return {
            "profile": self.profile.to_dict(),
            "final_stats": {
                "rounds": self.stats.total_rounds,
                "player_wins": self.stats.player_wins,
                "ai_wins": self.stats.ai_wins,
                "draws": self.stats.draws,
                "player_win_rate": self.stats.player_win_rate,
                "best_streak": self.stats.best_streak,
            },
            "tournament": tournament_result,
            "new_achievements": final_achievements,
            "history": [r.to_dict() for r in self.round_records],
        }

    def reset_for_new_game(self) -> None:
        """Reset for new game in tournament."""
        self.ai.reset()
        self.stats = GameStats()
        self.history.clear()
        self.round_records.clear()
        self._round_number = 0


def create_game(
    difficulty: str = DifficultyLevel.NORMAL,
    player_name: str = "Jugador",
    tournament_config: Optional[TournamentConfig] = None,
) -> tuple[GameUseCase, PlayerProfile, Optional[TournamentState]]:
    """Factory to create a new game with all dependencies."""
    ai = AIEngine(difficulty=difficulty)
    profile = PlayerProfile(name=player_name)
    tournament = None

    if tournament_config:
        tournament = TournamentState(config=tournament_config)

    use_case = GameUseCase(ai, profile, tournament)
    return use_case, profile, tournament