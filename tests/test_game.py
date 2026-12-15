"""Tests for game state, stats, tournament, and ELO."""
import pytest
from datetime import datetime

from domain.moves import Move, Outcome, MatchResult
from domain.game import (
    GameStats, PlayerProfile, TournamentConfig, TournamentState, GameMode,
    RoundRecord, EloCalculator, check_achievements, ACHIEVEMENTS
)
from domain.ai import AIEngine, DifficultyLevel
from application.game_use_case import GameUseCase, create_game


class TestGameStats:
    """Test game statistics tracking."""

    def test_initial_stats(self):
        stats = GameStats()
        assert stats.total_rounds == 0
        assert stats.player_wins == 0
        assert stats.ai_wins == 0
        assert stats.draws == 0
        assert stats.current_streak == 0

    def test_record_player_win(self):
        stats = GameStats()
        result = MatchResult(Move.ROCK, Move.SCISSORS, Outcome.PLAYER_WIN)
        stats.record_round(result)

        assert stats.total_rounds == 1
        assert stats.player_wins == 1
        assert stats.current_streak == 1
        assert stats.best_streak == 1

    def test_record_ai_win(self):
        stats = GameStats()
        result = MatchResult(Move.SCISSORS, Move.ROCK, Outcome.AI_WIN)
        stats.record_round(result)

        assert stats.ai_wins == 1
        assert stats.current_streak == -1
        assert stats.worst_streak == -1

    def test_record_draw(self):
        stats = GameStats()
        result = MatchResult(Move.ROCK, Move.ROCK, Outcome.DRAW)
        stats.record_round(result)

        assert stats.draws == 1
        assert stats.current_streak == 0  # Streak breaks on draw

    def test_streak_tracking(self):
        stats = GameStats()
        # Player wins 3 in a row
        for _ in range(3):
            stats.record_round(MatchResult(Move.ROCK, Move.SCISSORS, Outcome.PLAYER_WIN))
        assert stats.current_streak == 3
        assert stats.best_streak == 3

        # Then AI wins 2
        for _ in range(2):
            stats.record_round(MatchResult(Move.SCISSORS, Move.ROCK, Outcome.AI_WIN))
        assert stats.current_streak == -2
        assert stats.worst_streak == -2

    def test_win_rates(self):
        stats = GameStats()
        stats.record_round(MatchResult(Move.ROCK, Move.SCISSORS, Outcome.PLAYER_WIN))
        stats.record_round(MatchResult(Move.PAPER, Move.ROCK, Outcome.PLAYER_WIN))
        stats.record_round(MatchResult(Move.SCISSORS, Move.ROCK, Outcome.AI_WIN))
        stats.record_round(MatchResult(Move.ROCK, Move.ROCK, Outcome.DRAW))

        assert stats.player_win_rate == 0.5
        assert stats.ai_win_rate == 0.25

    def test_move_counts(self):
        stats = GameStats()
        stats.record_round(MatchResult(Move.ROCK, Move.SCISSORS, Outcome.PLAYER_WIN))
        stats.record_round(MatchResult(Move.ROCK, Move.PAPER, Outcome.AI_WIN))
        stats.record_round(MatchResult(Move.PAPER, Move.ROCK, Outcome.PLAYER_WIN))

        assert stats.move_counts[Move.ROCK] == 2
        assert stats.move_counts[Move.PAPER] == 1
        assert stats.move_counts[Move.SCISSORS] == 0


class TestPlayerProfile:
    """Test player profile persistence."""

    def test_initial_profile(self):
        profile = PlayerProfile(name="Test")
        assert profile.name == "Test"
        assert profile.elo == 1000
        assert profile.total_games == 0

    def test_win_rate(self):
        profile = PlayerProfile()
        profile.total_games = 10
        profile.total_wins = 6
        profile.total_losses = 3
        profile.total_draws = 1
        assert profile.win_rate == 0.6

    def test_to_from_dict(self):
        profile = PlayerProfile(name="Test", elo=1200, total_games=5, total_wins=3)
        profile.achievements.add("first_win")

        data = profile.to_dict()
        restored = PlayerProfile.from_dict(data)

        assert restored.name == "Test"
        assert restored.elo == 1200
        assert restored.total_games == 5
        assert restored.total_wins == 3
        assert "first_win" in restored.achievements


class TestEloCalculator:
    """Test ELO rating calculations."""

    def test_expected_score_equal(self):
        # Equal ratings -> 0.5 expected
        assert EloCalculator.expected_score(1000, 1000) == 0.5

    def test_expected_score_higher(self):
        # Higher rating -> higher expected
        exp = EloCalculator.expected_score(1200, 1000)
        assert exp > 0.5
        assert exp < 1.0

    def test_expected_score_lower(self):
        # Lower rating -> lower expected
        exp = EloCalculator.expected_score(1000, 1200)
        assert exp < 0.5
        assert exp > 0.0

    def test_update_ratings_win(self):
        new_a, new_b = EloCalculator.update_ratings(1000, 1000, 1.0)
        assert new_a > 1000
        assert new_b < 1000
        # Sum should be conserved (approximately)
        assert abs((new_a + new_b) - 2000) < 1

    def test_update_ratings_draw(self):
        new_a, new_b = EloCalculator.update_ratings(1000, 1000, 0.5)
        assert new_a == 1000
        assert new_b == 1000

    def test_update_ratings_loss(self):
        new_a, new_b = EloCalculator.update_ratings(1000, 1000, 0.0)
        assert new_a < 1000
        assert new_b > 1000

    def test_elo_conservation(self):
        """Total ELO should be conserved in zero-sum."""
        for _ in range(100):
            r1, r2 = EloCalculator.update_ratings(1000, 1000, 1.0)
            assert abs((r1 + r2) - 2000) < 1


class TestTournament:
    """Test tournament logic."""

    def test_best_of_5_needs_3_wins(self):
        config = TournamentConfig(best_of=5)
        tournament = TournamentState(config=config)
        assert tournament.games_needed_to_win == 3

    def test_best_of_3_needs_2_wins(self):
        config = TournamentConfig(best_of=3)
        tournament = TournamentState(config=config)
        assert tournament.games_needed_to_win == 2

    def test_tournament_ends_when_player_reaches_target(self):
        config = TournamentConfig(best_of=5)
        tournament = TournamentState(config=config)

        # Player wins 3 games
        stats = GameStats()
        stats.player_wins = 2
        stats.ai_wins = 0
        tournament.record_game_result(stats)
        tournament.record_game_result(stats)
        tournament.record_game_result(stats)

        assert tournament.is_finished
        assert tournament.winner == "player"
        assert tournament.player_game_wins == 3

    def test_tournament_ends_when_ai_reaches_target(self):
        config = TournamentConfig(best_of=5)
        tournament = TournamentState(config=config)

        stats = GameStats()
        stats.player_wins = 0
        stats.ai_wins = 2
        for _ in range(3):
            tournament.record_game_result(stats)

        assert tournament.is_finished
        assert tournament.winner == "ai"

    def test_tournament_max_games_limit(self):
        config = TournamentConfig(best_of=5)
        tournament = TournamentState(config=config)

        # 2-2 split after 4 games, 5th game decides
        stats_p = GameStats()
        stats_p.player_wins = 2
        stats_p.ai_wins = 0
        stats_a = GameStats()
        stats_a.player_wins = 0
        stats_a.ai_wins = 2

        tournament.record_game_result(stats_p)
        tournament.record_game_result(stats_p)
        tournament.record_game_result(stats_a)
        tournament.record_game_result(stats_a)
        # 5th game
        tournament.record_game_result(stats_p)

        assert tournament.is_finished
        assert len(tournament.game_stats) == 5


class TestRoundRecord:
    """Test round record serialization."""

    def test_to_from_dict(self):
        record = RoundRecord(
            round_num=1,
            player_move=Move.ROCK,
            ai_move=Move.SCISSORS,
            outcome=Outcome.PLAYER_WIN,
            timestamp=datetime(2024, 1, 1, 12, 0, 0),
            ai_confidence=0.75,
            prediction_breakdown={"predicted_move": "Piedra"},
        )

        data = record.to_dict()
        restored = RoundRecord.from_dict(data)

        assert restored.round_num == 1
        assert restored.player_move == Move.ROCK
        assert restored.ai_move == Move.SCISSORS
        assert restored.outcome == Outcome.PLAYER_WIN
        assert restored.ai_confidence == 0.75


class TestAchievements:
    """Test achievement unlocking logic."""

    def test_first_win(self):
        profile = PlayerProfile()
        stats = GameStats()
        stats.player_wins = 1

        new = check_achievements(profile, stats)
        assert "first_win" in new

    def test_streak_achievements(self):
        profile = PlayerProfile()
        stats = GameStats()
        stats.best_streak = 3

        new = check_achievements(profile, stats)
        assert "streak_3" in new

        stats.best_streak = 5
        new = check_achievements(profile, stats)
        assert "streak_5" in new

        stats.best_streak = 10
        new = check_achievements(profile, stats)
        assert "streak_10" in new

    def test_all_moves_achievement(self):
        profile = PlayerProfile()
        stats = GameStats()
        for move in Move:
            stats.move_counts[move] = 1

        new = check_achievements(profile, stats)
        assert "all_moves" in new

    def test_no_duplicate_achievements(self):
        profile = PlayerProfile()
        profile.achievements.add("first_win")
        stats = GameStats()
        stats.player_wins = 5

        new = check_achievements(profile, stats)
        assert "first_win" not in new


class TestGameUseCase:
    """Test the game use case orchestration."""

    def test_create_game(self):
        use_case, profile, tournament = create_game(
            difficulty=DifficultyLevel.NORMAL,
            player_name="Test",
        )
        assert use_case is not None
        assert profile.name == "Test"
        assert tournament is None

    def test_create_tournament_game(self):
        config = TournamentConfig(best_of=3, difficulty=DifficultyLevel.HARD)
        use_case, profile, tournament = create_game(
            difficulty=DifficultyLevel.HARD,
            player_name="Test",
            tournament_config=config,
        )
        assert tournament is not None
        assert tournament.config.best_of == 3

    def test_play_round_returns_result(self):
        use_case, _, _ = create_game()
        result = use_case.play_round(Move.ROCK)

        assert isinstance(result.match_result, MatchResult)
        assert result.match_result.player_move == Move.ROCK
        assert result.stats.total_rounds == 1
        assert len(result.round_record.prediction_breakdown) >= 0

    def test_finish_game_updates_profile(self):
        use_case, profile, _ = create_game()
        use_case.play_round(Move.ROCK)
        use_case.play_round(Move.PAPER)
        use_case.play_round(Move.SCISSORS)

        final = use_case.finish_game()
        assert final["profile"]["total_games"] == 1
        assert "final_stats" in final
        assert final["final_stats"]["rounds"] == 3