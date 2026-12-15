"""Game moves and win/lose relationships."""
from __future__ import annotations
from enum import IntEnum
from dataclasses import dataclass
from typing import Final


class Move(IntEnum):
    """Five moves in Rock-Paper-Scissors-Lizard-Spock."""
    ROCK = 0      # 🪨 Piedra
    PAPER = 1     # 📄 Papel
    SCISSORS = 2  # ✂️ Tijera
    LIZARD = 3    # 🦎 Lagarto
    SPOCK = 4     # 🖖 Spock

    @property
    def emoji(self) -> str:
        return _EMOJIS[self]

    @property
    def name_es(self) -> str:
        return _NAMES_ES[self]

    @property
    def name_en(self) -> str:
        return _NAMES_EN[self]

    @classmethod
    def from_string(cls, s: str) -> Move:
        s = s.strip().lower()
        for move in Move:
            if move.name_es.lower() == s or move.name_en.lower() == s or str(move.value) == s:
                return move
        raise ValueError(f"Movimiento inválido: {s}")

    def __str__(self) -> str:
        return f"{self.emoji} {self.name_es}"


# Win rules: key beats value
# Piedra aplasta Tijera, Piedra machaca Lagarto
# Papel envuelve Piedra, Papel desautoriza Spock
# Tijera corta Papel, Tijera decapita Lagarto
# Lagarto envenena Spock, Lagarto come Papel
# Spock rompe Tijera, Spock vaporiza Piedra
_WIN_RULES: Final[dict[Move, tuple[Move, Move]]] = {
    Move.ROCK: (Move.SCISSORS, Move.LIZARD),
    Move.PAPER: (Move.ROCK, Move.SPOCK),
    Move.SCISSORS: (Move.PAPER, Move.LIZARD),
    Move.LIZARD: (Move.SPOCK, Move.PAPER),
    Move.SPOCK: (Move.SCISSORS, Move.ROCK),
}

_NAMES_ES: Final[dict[Move, str]] = {
    Move.ROCK: "Piedra",
    Move.PAPER: "Papel",
    Move.SCISSORS: "Tijera",
    Move.LIZARD: "Lagarto",
    Move.SPOCK: "Spock",
}

_NAMES_EN: Final[dict[Move, str]] = {
    Move.ROCK: "Rock",
    Move.PAPER: "Paper",
    Move.SCISSORS: "Scissors",
    Move.LIZARD: "Lizard",
    Move.SPOCK: "Spock",
}

_EMOJIS: Final[dict[Move, str]] = {
    Move.ROCK: "🪨",
    Move.PAPER: "📄",
    Move.SCISSORS: "✂️",
    Move.LIZARD: "🦎",
    Move.SPOCK: "🖖",
}


@dataclass(frozen=True, slots=True)
class MatchResult:
    """Result of a single round."""
    player_move: Move
    ai_move: Move
    outcome: Outcome

    @property
    def explanation(self) -> str:
        """Human-readable explanation of who won and why."""
        if self.outcome == Outcome.DRAW:
            return f"Empate: ambos eligieron {self.player_move.name_es}"
        winner = self.player_move if self.outcome == Outcome.PLAYER_WIN else self.ai_move
        loser = self.ai_move if self.outcome == Outcome.PLAYER_WIN else self.player_move
        verb = _WIN_VERBS.get((winner, loser), "vence a")
        return f"{winner.name_es} {verb} {loser.name_es}"


class Outcome(IntEnum):
    """Round outcome from player perspective."""
    PLAYER_WIN = 1
    DRAW = 0
    AI_WIN = -1


# Spanish verbs for win explanations
_WIN_VERBS: Final[dict[tuple[Move, Move], str]] = {
    (Move.ROCK, Move.SCISSORS): "aplastas",
    (Move.ROCK, Move.LIZARD): "machacas",
    (Move.PAPER, Move.ROCK): "envuelves",
    (Move.PAPER, Move.SPOCK): "desautorizas",
    (Move.SCISSORS, Move.PAPER): "cortas",
    (Move.SCISSORS, Move.LIZARD): "decapitas",
    (Move.LIZARD, Move.SPOCK): "envenenas",
    (Move.LIZARD, Move.PAPER): "te comes",
    (Move.SPOCK, Move.SCISSORS): "rompes",
    (Move.SPOCK, Move.ROCK): "vaporizas",
}


def resolve(player: Move, ai: Move) -> Outcome:
    """Determine round outcome from player's perspective."""
    if player == ai:
        return Outcome.DRAW
    return Outcome.PLAYER_WIN if ai in _WIN_RULES[player] else Outcome.AI_WIN


def get_winning_moves(move: Move) -> tuple[Move, ...]:
    """Return the two moves that beat the given move."""
    return tuple(w for w, losers in _WIN_RULES.items() if move in losers)


def get_losing_moves(move: Move) -> tuple[Move, ...]:
    """Return the two moves that lose to the given move."""
    return _WIN_RULES[move]


# Payoff matrix: [player][ai] = outcome value (1, 0, -1)
PAYOFF_MATRIX: Final[list[list[int]]] = [
    [resolve(p, a).value for a in Move] for p in Move
]