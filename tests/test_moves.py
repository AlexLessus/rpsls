"""Tests for game moves and rules."""
import pytest

from domain.moves import Move, Outcome, resolve, get_winning_moves, get_losing_moves, PAYOFF_MATRIX


class TestMoves:
    """Test Move enum and basic properties."""

    def test_move_values(self):
        assert Move.ROCK.value == 0
        assert Move.PAPER.value == 1
        assert Move.SCISSORS.value == 2
        assert Move.LIZARD.value == 3
        assert Move.SPOCK.value == 4

    def test_move_emojis(self):
        assert Move.ROCK.emoji == "🪨"
        assert Move.PAPER.emoji == "📄"
        assert Move.SCISSORS.emoji == "✂️"
        assert Move.LIZARD.emoji == "🦎"
        assert Move.SPOCK.emoji == "🖖"

    def test_move_names_es(self):
        assert Move.ROCK.name_es == "Piedra"
        assert Move.PAPER.name_es == "Papel"
        assert Move.SCISSORS.name_es == "Tijera"
        assert Move.LIZARD.name_es == "Lagarto"
        assert Move.SPOCK.name_es == "Spock"

    def test_from_string(self):
        assert Move.from_string("piedra") == Move.ROCK
        assert Move.from_string("rock") == Move.ROCK
        assert Move.from_string("0") == Move.ROCK
        assert Move.from_string("PAPEL") == Move.PAPER

        with pytest.raises(ValueError):
            Move.from_string("invalido")


class TestWinRules:
    """Test win/lose relationships per the official rules."""

    def test_rock_wins(self):
        # Piedra aplasta Tijera
        assert resolve(Move.ROCK, Move.SCISSORS) == Outcome.PLAYER_WIN
        # Piedra machaca Lagarto
        assert resolve(Move.ROCK, Move.LIZARD) == Outcome.PLAYER_WIN

    def test_paper_wins(self):
        # Papel envuelve Piedra
        assert resolve(Move.PAPER, Move.ROCK) == Outcome.PLAYER_WIN
        # Papel desautoriza Spock
        assert resolve(Move.PAPER, Move.SPOCK) == Outcome.PLAYER_WIN

    def test_scissors_wins(self):
        # Tijera corta Papel
        assert resolve(Move.SCISSORS, Move.PAPER) == Outcome.PLAYER_WIN
        # Tijera decapita Lagarto
        assert resolve(Move.SCISSORS, Move.LIZARD) == Outcome.PLAYER_WIN

    def test_lizard_wins(self):
        # Lagarto envenena Spock
        assert resolve(Move.LIZARD, Move.SPOCK) == Outcome.PLAYER_WIN
        # Lagarto come Papel
        assert resolve(Move.LIZARD, Move.PAPER) == Outcome.PLAYER_WIN

    def test_spock_wins(self):
        # Spock rompe Tijera
        assert resolve(Move.SPOCK, Move.SCISSORS) == Outcome.PLAYER_WIN
        # Spock vaporiza Piedra
        assert resolve(Move.SPOCK, Move.ROCK) == Outcome.PLAYER_WIN

    def test_draws(self):
        for move in Move:
            assert resolve(move, move) == Outcome.DRAW

    def test_symmetry(self):
        """If A beats B, then B loses to A."""
        for a in Move:
            for b in Move:
                if a != b:
                    result = resolve(a, b)
                    opposite = resolve(b, a)
                    assert result == -opposite, f"{a} vs {b}: {result} != -{opposite}"


class TestHelperFunctions:
    """Test helper functions for move relationships."""

    def test_get_winning_moves(self):
        # Moves that beat Rock: Paper, Spock
        winners = get_winning_moves(Move.ROCK)
        assert Move.PAPER in winners
        assert Move.SPOCK in winners
        assert len(winners) == 2

    def test_get_losing_moves(self):
        # Moves that lose to Rock: Scissors, Lizard
        losers = get_losing_moves(Move.ROCK)
        assert Move.SCISSORS in losers
        assert Move.LIZARD in losers
        assert len(losers) == 2

    def test_each_move_beats_two_loses_to_two(self):
        for move in Move:
            winners = get_winning_moves(move)
            losers = get_losing_moves(move)
            assert len(winners) == 2
            assert len(losers) == 2
            # No overlap
            assert set(winners).isdisjoint(set(losers))


class TestPayoffMatrix:
    """Test the payoff matrix correctness."""

    def test_matrix_shape(self):
        assert len(PAYOFF_MATRIX) == 5
        assert all(len(row) == 5 for row in PAYOFF_MATRIX)

    def test_matrix_values(self):
        for i, player_move in enumerate(Move):
            for j, ai_move in enumerate(Move):
                expected = resolve(player_move, ai_move).value
                assert PAYOFF_MATRIX[i][j] == expected, \
                    f"Matrix[{i}][{j}] = {PAYOFF_MATRIX[i][j]}, expected {expected}"

    def test_matrix_sums(self):
        """Each row should sum to 0 (2 wins, 2 losses, 1 draw = 2-2+0=0)."""
        for row in PAYOFF_MATRIX:
            assert sum(row) == 0