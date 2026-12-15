"""Tests for AI predictors and engine."""
import numpy as np
import pytest

from domain.moves import Move, Outcome
from domain.ai import (
    FrequencyPredictor, MarkovPredictor, PatternDetector,
    UCBBandit, AIEngine, DifficultyLevel
)


class TestFrequencyPredictor:
    """Test frequency-based prediction."""

    def test_initial_uniform(self):
        predictor = FrequencyPredictor()
        probs = predictor.predict([])
        assert np.allclose(probs, 0.2)

    def test_updates_counts(self):
        predictor = FrequencyPredictor(alpha=1.0)
        predictor.update(Move.ROCK)
        predictor.update(Move.ROCK)
        predictor.update(Move.PAPER)

        probs = predictor.predict([])
        # With Laplace smoothing: ROCK=3, PAPER=2, others=1, total=8
        assert probs[Move.ROCK] == 3/8
        assert probs[Move.PAPER] == 2/8
        assert probs[Move.SCISSORS] == 1/8

    def test_reset(self):
        predictor = FrequencyPredictor()
        predictor.update(Move.ROCK)
        predictor.reset()
        probs = predictor.predict([])
        assert np.allclose(probs, 0.2)


class TestMarkovPredictor:
    """Test Markov chain predictor."""

    def test_initial_uniform(self):
        predictor = MarkovPredictor(order=2)
        probs = predictor.predict([Move.ROCK, Move.PAPER])
        assert np.allclose(probs, 0.2)

    def test_learns_transitions(self):
        predictor = MarkovPredictor(order=1)
        # Sequence: ROCK -> PAPER -> SCISSORS
        predictor.update(Move.ROCK)
        predictor.update(Move.PAPER)
        predictor.update(Move.SCISSORS)

        # After ROCK, should predict PAPER
        probs = predictor.predict([Move.ROCK])
        assert probs[Move.PAPER] > 0.5

    def test_order_2(self):
        predictor = MarkovPredictor(order=2)
        # Sequence: ROCK, PAPER -> SCISSORS
        predictor.update(Move.ROCK)
        predictor.update(Move.PAPER)
        predictor.update(Move.SCISSORS)

        probs = predictor.predict([Move.ROCK, Move.PAPER])
        assert probs[Move.SCISSORS] > 0.5

    def test_reset(self):
        predictor = MarkovPredictor(order=2)
        predictor.update(Move.ROCK)
        predictor.update(Move.PAPER)
        predictor.reset()
        probs = predictor.predict([Move.ROCK, Move.PAPER])
        assert np.allclose(probs, 0.2)


class TestPatternDetector:
    """Test pattern detection."""

    def test_detects_repeating_pattern(self):
        detector = PatternDetector(max_pattern_len=3)
        # Pattern: ROCK, PAPER, ROCK, PAPER, ROCK, PAPER
        history = [Move.ROCK, Move.PAPER] * 3
        for m in history:
            detector.update(m)

        # Should predict ROCK after PAPER
        probs = detector.predict(history)
        assert probs[Move.ROCK] > 0.3

    def test_anti_pattern_three_in_a_row(self):
        detector = PatternDetector()
        history = [Move.ROCK, Move.ROCK, Move.ROCK]
        for m in history:
            detector.update(m)

        probs = detector.predict(history)
        # Should penalize ROCK
        assert probs[Move.ROCK] < 0.2

    def test_reset(self):
        detector = PatternDetector()
        detector.update(Move.ROCK)
        detector.reset()
        probs = detector.predict([Move.ROCK])
        assert np.allclose(probs, 0.2)


class TestUCBBandit:
    """Test Upper Confidence Bound bandit."""

    def test_initial_exploration(self):
        bandit = UCBBandit()
        opponent_probs = np.ones(5) / 5
        probs = bandit.predict([], opponent_probs)
        assert np.allclose(probs, 0.2, atol=0.1)

    def test_exploits_winning_moves(self):
        bandit = UCBBandit(c=0.1)  # Low exploration
        opponent_probs = np.array([1.0, 0, 0, 0, 0])  # Opponent always plays ROCK

        # Simulate: we play PAPER (beats ROCK) and win
        for _ in range(10):
            bandit.update(Move.PAPER, Outcome.PLAYER_WIN)

        probs = bandit.predict([], opponent_probs)
        # PAPER and SPOCK both beat ROCK (EV=1), and SPOCK is unexplored
        # so UCB explores it too: PAPER cannot exceed ~0.5. What must hold:
        # winning moves >> losing/drawing moves.
        assert probs[Move.PAPER] > 0.3
        assert probs[Move.PAPER] > probs[Move.ROCK]
        assert probs[Move.PAPER] > probs[Move.SCISSORS]

    def test_explores_less_pulled_arms(self):
        bandit = UCBBandit(c=2.0)  # High exploration
        opponent_probs = np.ones(5) / 5

        # Pull ROCK many times
        for _ in range(20):
            bandit.update(Move.ROCK, Outcome.DRAW)

        probs = bandit.predict([], opponent_probs)
        # Other arms should have higher UCB due to exploration bonus
        assert probs[Move.ROCK] < 0.5


class TestAIEngine:
    """Test the main AI engine."""

    def test_first_three_random(self):
        ai = AIEngine(difficulty=DifficultyLevel.NORMAL)
        history = []

        moves = [ai.choose_move(history) for _ in range(3)]
        # All should be valid moves
        assert all(m in Move for m in moves)

    def test_uses_history_after_three(self):
        ai = AIEngine(difficulty=DifficultyLevel.NORMAL)
        history = [Move.ROCK, Move.PAPER, Move.SCISSORS]

        # Record player moves
        for m in history:
            ai.record_player_move(m)

        # AI should now use predictors
        move = ai.choose_move(history)
        assert move in Move

    def test_difficulty_configs(self):
        for diff in [DifficultyLevel.EASY, DifficultyLevel.NORMAL,
                     DifficultyLevel.HARD, DifficultyLevel.EXPERT]:
            ai = AIEngine(difficulty=diff)
            assert ai.difficulty == diff
            assert ai._config is not None

    def test_adaptive_difficulty_adjusts(self):
        ai = AIEngine(difficulty=DifficultyLevel.ADAPTIVE)
        history = [Move.ROCK] * 10
        for m in history:
            ai.record_player_move(m)

        # Simulate player winning a lot
        ai._player_wins = 8
        ai._round_count = 10

        initial_randomness = ai._config["randomness"]
        ai.choose_move(history)
        # Randomness should decrease when player wins too much
        assert ai._config["randomness"] <= initial_randomness

    def test_explain_prediction(self):
        ai = AIEngine(difficulty=DifficultyLevel.NORMAL)
        history = [Move.ROCK, Move.PAPER, Move.SCISSORS, Move.ROCK, Move.PAPER]
        for m in history:
            ai.record_player_move(m)

        explanation = ai.explain_prediction(history)
        assert "combined" in explanation
        assert "confidence" in explanation
        assert "markov" in explanation
        assert "frequency" in explanation
        assert "patterns" in explanation
        assert "predicted_move" in explanation

    def test_record_outcome_updates_bandit(self):
        ai = AIEngine(difficulty=DifficultyLevel.NORMAL)
        ai.record_outcome(Move.PAPER, Outcome.PLAYER_WIN)
        # Bandit should now favor PAPER slightly
        assert ai._bandit._counts[Move.PAPER] > 1


class TestDifficultyLevels:
    """Test difficulty presets."""

    def test_all_difficulties_defined(self):
        assert len(DifficultyLevel.CONFIGS) == 5
        for diff in [DifficultyLevel.EASY, DifficultyLevel.NORMAL,
                     DifficultyLevel.HARD, DifficultyLevel.EXPERT,
                     DifficultyLevel.ADAPTIVE]:
            assert diff in DifficultyLevel.CONFIGS

    def test_weights_sum_to_one(self):
        for diff, cfg in DifficultyLevel.CONFIGS.items():
            total = cfg["markov_weight"] + cfg["freq_weight"] + \
                    cfg["pattern_weight"] + cfg["ucb_weight"]
            assert abs(total - 1.0) < 0.01

    def test_expert_has_no_randomness(self):
        assert DifficultyLevel.CONFIGS[DifficultyLevel.EXPERT]["randomness"] == 0.0

    def test_easy_has_most_randomness(self):
        assert DifficultyLevel.CONFIGS[DifficultyLevel.EASY]["randomness"] == 0.3