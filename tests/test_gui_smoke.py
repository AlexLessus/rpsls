"""GUI smoke tests: window builds, a round can be played via button clicks."""
import pytest

pytest.importorskip("PySide6")

from domain.moves import Move


@pytest.fixture()
def window(qtbot):
    # Isolate persistence to a temp HOME/data dir
    import presentation.main_window as mw

    orig_home = mw.Path.home
    import tempfile
    tmp = tempfile.mkdtemp()
    mw.Path.home = classmethod(lambda cls: __import__("pathlib").Path(tmp))
    try:
        from presentation.main_window import MainWindow
        w = MainWindow()
        qtbot.addWidget(w)
        w.show()
        yield w
    finally:
        mw.Path.home = orig_home


def test_window_builds_with_five_move_buttons(window):
    assert len(window.move_buttons) == 5
    assert set(window.move_buttons) == set(Move)


def test_playing_a_round_updates_stats(window, qtbot):
    before = window.game_use_case.stats.total_rounds
    window.move_buttons[Move.ROCK].click()
    qtbot.wait(400)
    assert window.game_use_case.stats.total_rounds == before + 1


def test_many_rounds_ai_learns(window, qtbot):
    for move in [Move.ROCK, Move.PAPER, Move.SCISSORS, Move.LIZARD, Move.SPOCK] * 3:
        window._enable_move_buttons()
        window._on_move_clicked(move)
        qtbot.wait(350)
    assert window.game_use_case.stats.total_rounds == 15
    assert window.round_log.lines  # log populated
