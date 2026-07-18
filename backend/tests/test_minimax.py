import time

from app.engine.game import GameState, current_legal_moves, new_game, play
from app.ai.minimax import choose_move
from .helpers import board_with


def test_returns_legal_move_on_fresh_game():
    state = new_game(seed=42)
    move, metrics = choose_move(state, depth=3, time_limit_ms=2000)
    assert move in current_legal_moves(state)
    assert metrics.nodes > 0
    assert metrics.time_ms >= 0


def test_depth_one_takes_best_immediate_cell():
    board = board_with({(4, 4): -1, (6, 3): 90, (2, 3): 1, (9, 9): -2})
    state = GameState(board=board)
    move, _ = choose_move(state, depth=1)
    assert move == (6, 3)


def test_player_two_maximizes_its_own_score():
    """Regression for original bug: P2's bot maximized P1's advantage."""
    board = board_with({(4, 4): -2, (6, 3): 90, (2, 3): 1, (0, 0): -1})
    state = GameState(board=board, current=2)
    move, _ = choose_move(state, depth=1)
    assert move == (6, 3)


def test_takes_the_cell_the_opponent_needs():
    """P2's only possible move is (6,3). P1 can take it (scoring 30 and blocking
    P2 completely, final 30-0) or play (2,3)=20 and let P2 answer with the 30
    (final 20-30). Depth 2 must see the block."""
    board = board_with({
        (4, 4): -1,
        (6, 3): 30, (2, 3): 20,       # P1's two options
        (8, 4): -2,                   # (6,3) is P2's only knight-jump target
    })
    state = GameState(board=board)
    move, _ = choose_move(state, depth=2)
    assert move == (6, 3)


def test_respects_time_limit():
    state = new_game(seed=7)
    start = time.monotonic()
    move, metrics = choose_move(state, depth=8, time_limit_ms=300)
    elapsed = time.monotonic() - start
    assert move in current_legal_moves(state)
    assert elapsed < 2.0  # hard stop well above the 0.3s budget


def test_bot_vs_bot_full_game_terminates():
    state = new_game(seed=99)
    while not state.finished:
        move, _ = choose_move(state, depth=2, time_limit_ms=500)
        state = play(state, move)
    assert state.ply > 0
    assert sum(state.scores) > 0
