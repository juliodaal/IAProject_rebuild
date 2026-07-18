import pytest

from app.engine.board import cell
from app.engine.game import GameState, current_legal_moves, new_game, play
from app.ai.bots import ENGINES, decide
from .helpers import board_with


@pytest.mark.parametrize("engine", ENGINES)
def test_engines_return_legal_first_placement(engine):
    state = new_game(seed=42)
    move, metrics = decide(engine, state, depth=2, time_limit_ms=1000)
    assert move in current_legal_moves(state)
    assert metrics["engine"] == engine


@pytest.mark.parametrize("engine", ENGINES)
def test_engines_return_legal_midgame_move(engine):
    state = new_game(seed=42)
    for _ in range(4):  # play a few plies with any legal move
        state = play(state, current_legal_moves(state)[0])
    move, _ = decide(engine, state, depth=2, time_limit_ms=1000)
    assert move in current_legal_moves(state)


def test_greedy_takes_highest_value():
    board = board_with({(4, 4): -1, (6, 3): 12, (2, 3): 88, (9, 9): -2})
    state = GameState(board=board)
    move, _ = decide("greedy", state)
    assert move == (2, 3)
    assert cell(board, 2, 3) == 88


def test_astar_bot_reports_planning_metrics():
    state = new_game(seed=8)
    state = play(state, current_legal_moves(state)[0])
    state = play(state, current_legal_moves(state)[0])
    move, metrics = decide("astar", state, time_limit_ms=2000)
    assert move in current_legal_moves(state)
    assert "planned" in metrics or metrics["nodes"] >= 0


def test_unknown_engine_rejected():
    with pytest.raises(ValueError):
        decide("stockfish", new_game(seed=1))
