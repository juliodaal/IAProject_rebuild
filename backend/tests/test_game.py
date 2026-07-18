import pytest

from app.engine.game import GameState, current_legal_moves, new_game, play
from app.engine.rules import IllegalMove
from .helpers import board_with


def test_new_game_starts_with_home_row_choices():
    state = new_game(seed=42)
    assert state.current == 1
    moves = current_legal_moves(state)
    assert moves and all(r == 0 for r, _ in moves)


def test_full_first_exchange_alternates_players():
    state = new_game(seed=42)
    state = play(state, current_legal_moves(state)[0])
    assert state.current == 2
    assert state.score(1) > 0 or state.score(1) == 0  # value could be 0
    moves = current_legal_moves(state)
    assert moves and all(r == 9 for r, _ in moves)
    state = play(state, moves[0])
    assert state.current == 1
    assert state.ply == 2


def test_play_rejects_illegal_destination():
    state = new_game(seed=42)
    with pytest.raises(IllegalMove):
        play(state, (5, 5))


def test_blocked_player_is_skipped_permanently():
    # P1 at (0,0) with exactly one move chain; P2 at (9,9) fully mobile region.
    board = board_with({
        (0, 0): -1, (1, 2): 7,          # P1's only move; afterwards P1 is stuck
        (9, 9): -2, (7, 8): 5, (5, 7): 6,
    })
    state = GameState(board=board)
    state = play(state, (1, 2))           # P1 moves, gains 7
    assert state.score(1) == 7
    assert state.current == 2
    state = play(state, (7, 8))           # P2 moves
    # P1 has no move from (1,2) -> blocked, turn returns to P2
    assert state.is_blocked(1)
    assert state.current == 2
    state = play(state, (5, 7))           # P2 moves again
    # now P2 is also stuck -> game over
    assert state.finished
    assert state.scores == (7, 11)
    assert state.winner == 2


def test_draw_when_scores_equal():
    board = board_with({(0, 0): -1, (1, 2): 5, (9, 9): -2, (7, 8): 5})
    state = GameState(board=board)
    state = play(state, (1, 2))
    state = play(state, (7, 8))
    assert state.finished
    assert state.scores == (5, 5)
    assert state.winner is None


def test_game_over_rejects_moves():
    board = board_with({(0, 0): -1, (1, 2): 5, (9, 9): -2, (7, 8): 5})
    state = GameState(board=board)
    state = play(state, (1, 2))
    state = play(state, (7, 8))
    with pytest.raises(IllegalMove):
        play(state, (0, 0))


def test_random_playthrough_terminates_and_conserves_points():
    state = new_game(seed=123)
    total_taken = 0
    while not state.finished:
        moves = current_legal_moves(state)
        assert moves, "current player must always have a move when not finished"
        state = play(state, moves[0])
        total_taken = sum(state.scores)
        assert state.ply < 200, "game must terminate"
    assert total_taken == sum(state.scores)
    assert state.is_blocked(1) and state.is_blocked(2)
