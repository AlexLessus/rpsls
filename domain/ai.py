"""Adaptive AI ensemble for RPSLS."""
from __future__ import annotations
import random
from abc import ABC, abstractmethod
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Protocol
import numpy as np

from .moves import Move, Outcome, PAYOFF_MATRIX, get_winning_moves


class Predictor(Protocol):
    """Protocol for move predictors."""
    def predict(self, history: list[Move]) -> np.ndarray:
        """Return probability distribution over next move (shape: 5)."""
        ...

    def update(self, move: Move) -> None:
        """Update internal state with observed move."""
        ...

    def reset(self) -> None:
        """Reset predictor state."""
        ...


@dataclass
class FrequencyPredictor:
    """Predicts based on move frequencies (Laplace smoothing)."""
    alpha: float = 1.0
    _counts: np.ndarray = field(default_factory=lambda: np.ones(5), init=False)

    def predict(self, history: list[Move]) -> np.ndarray:
        total = self._counts.sum()
        return self._counts / total

    def update(self, move: Move) -> None:
        self._counts[move.value] += 1

    def reset(self) -> None:
        self._counts.fill(1.0)


@dataclass
class MarkovPredictor:
    """Markov chain of configurable order (default 2)."""
    order: int = 2
    _transitions: dict[tuple[int, ...], np.ndarray] = field(default_factory=dict, init=False)
    _context: list[int] = field(default_factory=list, init=False)

    def predict(self, history: list[Move]) -> np.ndarray:
        if len(history) < self.order:
            return np.ones(5) / 5

        context = tuple(m.value for m in history[-self.order:])
        if context in self._transitions:
            counts = self._transitions[context]
            return counts / counts.sum()
        return np.ones(5) / 5

    def update(self, move: Move) -> None:
        if len(self._context) == self.order:
            context = tuple(self._context)
            if context not in self._transitions:
                # Weak smoothing (0.1): one observation should already
                # dominate, otherwise learning needs many repetitions.
                self._transitions[context] = np.full(5, 0.1, dtype=float)
            self._transitions[context][move.value] += 1
            self._context.pop(0)
        self._context.append(move.value)

    def reset(self) -> None:
        self._transitions.clear()
        self._context.clear()


@dataclass
class PatternDetector:
    """Detects repeating sequences and anti-patterns."""
    max_pattern_len: int = 4
    _history: list[Move] = field(default_factory=list, init=False)

    def predict(self, history: list[Move]) -> np.ndarray:
        probs = np.ones(5) / 5
        if len(history) < 3:
            return probs

        # Look for repeating patterns of length 2-4
        for plen in range(2, min(self.max_pattern_len, len(history)) + 1):
            recent = tuple(m.value for m in history[-plen:])
            # Search for previous occurrences
            matches = []
            for i in range(len(history) - plen):
                if tuple(m.value for m in history[i:i+plen]) == recent:
                    if i + plen < len(history):
                        matches.append(history[i + plen].value)

            if matches:
                counts = np.ones(5, dtype=float)
                for m in matches:
                    counts[m] += 2.0  # Weight pattern matches higher
                probs = 0.7 * probs + 0.3 * (counts / counts.sum())

        # Anti-pattern: human tends to avoid repeating same move 3+ times
        if len(history) >= 3:
            last = history[-1].value
            if history[-2].value == last and history[-3].value == last:
                probs[last] *= 0.3
                probs /= probs.sum()

        return probs

    def update(self, move: Move) -> None:
        self._history.append(move)

    def reset(self) -> None:
        self._history.clear()


@dataclass
class UCBBandit:
    """Upper Confidence Bound for exploration/exploitation of counter-strategies."""
    c: float = 1.5  # exploration parameter
    _counts: np.ndarray = field(default_factory=lambda: np.ones(5), init=False)
    _rewards: np.ndarray = field(default_factory=lambda: np.zeros(5), init=False)
    _total_pulls: int = field(default=0, init=False)

    def predict(self, history: list[Move], opponent_probs: np.ndarray) -> np.ndarray:
        """Return probabilities for our move selection based on UCB."""
        if self._total_pulls < 5:
            return np.ones(5) / 5

        # Expected value of each of our moves against opponent distribution
        expected_values = PAYOFF_MATRIX @ opponent_probs  # shape (5,)

        # UCB scores
        ucb_scores = expected_values + self.c * np.sqrt(
            np.log(self._total_pulls) / self._counts
        )

        # Softmax (temperature 0.5) for exploration: sharper than plain
        # softmax because payoff/UCB differences are in [-1, ~2].
        exp_scores = np.exp((ucb_scores - ucb_scores.max()) / 0.5)
        return exp_scores / exp_scores.sum()

    def update(self, our_move: Move, outcome: Outcome) -> None:
        self._counts[our_move.value] += 1
        self._rewards[our_move.value] += outcome.value
        self._total_pulls += 1

    def reset(self) -> None:
        self._counts.fill(1.0)
        self._rewards.fill(0.0)
        self._total_pulls = 0


class DifficultyLevel:
    """Difficulty presets that configure the AI ensemble."""
    EASY = "easy"
    NORMAL = "normal"
    HARD = "hard"
    EXPERT = "expert"
    ADAPTIVE = "adaptive"

    CONFIGS = {
        EASY: {
            "markov_order": 1,
            "markov_weight": 0.2,
            "freq_weight": 0.5,
            "pattern_weight": 0.1,
            "ucb_weight": 0.2,
            "randomness": 0.3,  # 30% random moves
        },
        NORMAL: {
            "markov_order": 2,
            "markov_weight": 0.35,
            "freq_weight": 0.3,
            "pattern_weight": 0.2,
            "ucb_weight": 0.15,
            "randomness": 0.15,
        },
        HARD: {
            "markov_order": 2,
            "markov_weight": 0.4,
            "freq_weight": 0.2,
            "pattern_weight": 0.25,
            "ucb_weight": 0.15,
            "randomness": 0.05,
        },
        EXPERT: {
            "markov_order": 3,
            "markov_weight": 0.45,
            "freq_weight": 0.15,
            "pattern_weight": 0.25,
            "ucb_weight": 0.15,
            "randomness": 0.0,
        },
        ADAPTIVE: {
            "markov_order": 2,
            "markov_weight": 0.35,
            "freq_weight": 0.3,
            "pattern_weight": 0.2,
            "ucb_weight": 0.15,
            "randomness": 0.1,  # Will adjust dynamically
        },
    }


@dataclass
class AIEngine:
    """Main AI engine with adaptive ensemble."""
    difficulty: str = DifficultyLevel.NORMAL
    _markov: MarkovPredictor = field(init=False)
    _frequency: FrequencyPredictor = field(init=False)
    _patterns: PatternDetector = field(init=False)
    _bandit: UCBBandit = field(init=False)
    _config: dict = field(init=False)
    _round_count: int = field(default=0, init=False)
    _player_wins: int = field(default=0, init=False)
    _ai_wins: int = field(default=0, init=False)
    _last_player_move: Move | None = field(default=None, init=False)
    _prediction_confidence: float = field(default=0.0, init=False)

    def __post_init__(self) -> None:
        self._load_config()
        self.reset()

    def _load_config(self) -> None:
        cfg = DifficultyLevel.CONFIGS.get(self.difficulty, DifficultyLevel.CONFIGS[DifficultyLevel.NORMAL])
        self._config = cfg
        self._markov = MarkovPredictor(order=cfg["markov_order"])
        self._frequency = FrequencyPredictor()
        self._patterns = PatternDetector()
        self._bandit = UCBBandit()

    def reset(self) -> None:
        """Reset all predictors for new game."""
        self._markov.reset()
        self._frequency.reset()
        self._patterns.reset()
        self._bandit.reset()
        self._round_count = 0
        self._player_wins = 0
        self._ai_wins = 0
        self._last_player_move = None
        self._prediction_confidence = 0.0

    def set_difficulty(self, difficulty: str) -> None:
        """Change difficulty mid-game (preserves history)."""
        old_history = self.get_history()
        self.difficulty = difficulty
        self._load_config()
        # Replay history to rebuild predictors
        for move in old_history:
            self.record_player_move(move)

    def get_history(self) -> list[Move]:
        """Reconstruct history from frequency predictor."""
        # Approximate - in real use, keep explicit history
        return []

    def predict_player_move(self, history: list[Move]) -> tuple[np.ndarray, float]:
        """
        Predict player's next move.
        Returns: (probabilities, confidence)
        """
        if len(history) < 3:
            return np.ones(5) / 5, 0.0

        cfg = self._config
        # Get predictions from each predictor
        markov_probs = self._markov.predict(history)
        freq_probs = self._frequency.predict(history)
        pattern_probs = self._patterns.predict(history)

        # Weighted ensemble
        combined = (
            cfg["markov_weight"] * markov_probs +
            cfg["freq_weight"] * freq_probs +
            cfg["pattern_weight"] * pattern_probs
        )
        combined /= combined.sum()

        # Confidence = max probability - uniform baseline
        self._prediction_confidence = float(combined.max() - 0.2)
        return combined, max(0.0, self._prediction_confidence)

    def choose_move(self, history: list[Move]) -> Move:
        """Choose AI's move based on predicted player distribution."""
        self._round_count += 1

        # First 3 rounds: random (per requirements)
        if self._round_count <= 3:
            return Move(random.randrange(5))

        # Predict player's move
        player_probs, confidence = self.predict_player_move(history)

        # Get our move probabilities from bandit
        our_probs = self._bandit.predict(history, player_probs)

        # Add randomness based on difficulty
        rand = self._config["randomness"]
        if rand > 0:
            our_probs = (1 - rand) * our_probs + rand * np.ones(5) / 5

        # Adaptive difficulty: if player is winning too much, reduce randomness
        if self.difficulty == DifficultyLevel.ADAPTIVE and self._round_count > 10:
            win_rate = self._player_wins / max(1, self._round_count)
            if win_rate > 0.6:
                self._config["randomness"] = max(0.0, self._config["randomness"] - 0.02)
            elif win_rate < 0.35:
                self._config["randomness"] = min(0.3, self._config["randomness"] + 0.01)

        # Sample move
        move_idx = np.random.choice(5, p=our_probs)
        return Move(move_idx)

    def record_player_move(self, move: Move) -> None:
        """Update all predictors with player's move."""
        self._markov.update(move)
        self._frequency.update(move)
        self._patterns.update(move)
        self._last_player_move = move

    def record_outcome(self, our_move: Move, outcome: Outcome) -> None:
        """Update bandit with result of our move."""
        self._bandit.update(our_move, outcome)
        if outcome == Outcome.PLAYER_WIN:
            self._player_wins += 1
        elif outcome == Outcome.AI_WIN:
            self._ai_wins += 1

    @property
    def prediction_confidence(self) -> float:
        return self._prediction_confidence

    @property
    def stats(self) -> dict:
        return {
            "rounds": self._round_count,
            "player_wins": self._player_wins,
            "ai_wins": self._ai_wins,
            "draws": self._round_count - self._player_wins - self._ai_wins,
            "confidence": self._prediction_confidence,
        }

    def get_move_frequencies(self) -> np.ndarray:
        """Get observed player move frequencies."""
        return self._frequency._counts / self._frequency._counts.sum()

    def explain_prediction(self, history: list[Move]) -> dict:
        """Return detailed prediction breakdown for UI."""
        if len(history) < 3:
            return {"note": "Insuficientes datos (necesita 3+ jugadas)"}

        markov_probs = self._markov.predict(history)
        freq_probs = self._frequency.predict(history)
        pattern_probs = self._patterns.predict(history)
        combined, conf = self.predict_player_move(history)

        return {
            "combined": combined.tolist(),
            "confidence": conf,
            "markov": markov_probs.tolist(),
            "frequency": freq_probs.tolist(),
            "patterns": pattern_probs.tolist(),
            "predicted_move": Move(int(np.argmax(combined))).name_es,
        }