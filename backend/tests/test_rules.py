import pytest

from app.engine.rules import (
    IllegalMove,
    KNIGHT_OPERATORS,
    apply_move,
    doubles_on_board,
    initial_cells,
    is_double,
    legal_moves,
    symmetric_value,
)
from .helpers import board_with


# ---------- predicates ----------

def test_is_double():
    assert all(is_double(v) for v in (11, 22, 33, 44, 55, 66, 77, 88, 99))
    assert not any(is_double(v) for v in (0, 5, 10, 12, 21, 100, None, -1, -2))


def test_symmetric_value():
    assert symmetric_value(57) == 75
    assert symmetric_value(75) == 57
    assert symmetric_value(30) == 3
    assert symmetric_value(5) == 50
    assert symmetric_value(0) == 0


# ---------- knight geometry ----------

def test_knight_operators_match_original_order():
    assert KNIGHT_OPERATORS == [
        (2, -1), (2, 1), (1, 2), (-1, 2), (-2, 1), (-2, -1), (-1, -2), (1, -2),
    ]


def test_legal_moves_center_full_board():
    cells = {(r, c): 10 for r in range(10) for c in range(10)}
    cells[(4, 4)] = -1
    board = board_with(cells)
    assert sorted(legal_moves(board, -1)) == sorted(
        [(6, 3), (6, 5), (5, 6), (3, 6), (2, 5), (2, 3), (3, 2), (5, 2)]
    )


def test_legal_moves_corner_clipped_by_bounds():
    cells = {(r, c): 10 for r in range(10) for c in range(10)}
    cells[(0, 0)] = -1
    board = board_with(cells)
    assert sorted(legal_moves(board, -1)) == [(1, 2), (2, 1)]


def test_legal_moves_exclude_erased_and_occupied():
    board = board_with({(4, 4): -1, (6, 3): 42, (6, 5): -2, (5, 6): None})
    # only (6,3) holds a number; (6,5) is the opponent, (5,6) erased, rest empty
    assert legal_moves(board, -1) == [(6, 3)]


# ---------- first placement ----------

def test_initial_cells_home_rows():
    board = board_with({(0, 0): 5, (0, 3): None, (0, 7): 12, (9, 2): 8, (9, 9): -1})
    assert initial_cells(board, -1) == [(0, 0), (0, 7)]
    assert initial_cells(board, -2) == [(9, 2)]


def test_legal_moves_before_placement_are_home_row():
    board = board_with({(0, 1): 4, (0, 2): 9, (9, 5): 3})
    assert legal_moves(board, -1) == [(0, 1), (0, 2)]
    assert legal_moves(board, -2) == [(9, 5)]


# ---------- applying moves: scoring, symmetric, doubles ----------

def test_apply_move_scores_and_vacates():
    board = board_with({(4, 4): -1, (6, 3): 42})
    fx = apply_move(board, -1, (6, 3))
    assert fx.gained == 42
    assert fx.vacated == (4, 4)
    assert fx.board[4][4] is None
    assert fx.board[6][3] == -1


def test_symmetric_rule_erases_reverse():
    board = board_with({(4, 4): -1, (6, 3): 57, (0, 9): 75})
    fx = apply_move(board, -1, (6, 3))
    assert fx.erased == (0, 9)
    assert fx.erased_value == 75
    assert fx.board[0][9] is None


def test_symmetric_rule_single_digit_erases_times_ten():
    board = board_with({(4, 4): -1, (6, 3): 5, (2, 2): 50})
    fx = apply_move(board, -1, (6, 3))
    assert fx.erased == (2, 2)
    assert fx.board[2][2] is None


def test_symmetric_rule_no_counterpart_no_erase():
    board = board_with({(4, 4): -1, (6, 3): 57})
    fx = apply_move(board, -1, (6, 3))
    assert fx.erased is None


def test_landing_on_zero_erases_nothing_extra():
    board = board_with({(4, 4): -1, (6, 3): 0, (1, 1): 10})
    fx = apply_move(board, -1, (6, 3))
    assert fx.erased is None
    assert fx.board[1][1] == 10


def test_doubles_rule_default_erases_highest():
    board = board_with({(4, 4): -1, (6, 3): 66, (1, 1): 22, (2, 2): 88})
    fx = apply_move(board, -1, (6, 3))
    assert fx.erased == (2, 2)
    assert fx.erased_value == 88
    assert fx.double_choices == [88, 22]
    assert fx.board[1][1] == 22  # the other double survives


def test_doubles_rule_player_choice():
    board = board_with({(4, 4): -1, (6, 3): 66, (1, 1): 22, (2, 2): 88})
    fx = apply_move(board, -1, (6, 3), erase_double=22)
    assert fx.erased == (1, 1)
    assert fx.erased_value == 22


def test_doubles_rule_invalid_choice_rejected():
    board = board_with({(4, 4): -1, (6, 3): 66, (1, 1): 22})
    with pytest.raises(IllegalMove):
        apply_move(board, -1, (6, 3), erase_double=99)


def test_doubles_rule_no_other_double_no_erase():
    board = board_with({(4, 4): -1, (6, 3): 66})
    fx = apply_move(board, -1, (6, 3))
    assert fx.erased is None
    assert fx.double_choices == []


def test_doubles_on_board_excludes_landed_cell():
    board = board_with({(6, 3): 66, (1, 1): 22})
    assert doubles_on_board(board, exclude=(6, 3)) == [(1, 1, 22)]


def test_illegal_destination_raises():
    board = board_with({(4, 4): -1, (6, 3): 42})
    with pytest.raises(IllegalMove):
        apply_move(board, -1, (5, 5))


def test_first_placement_scores_and_applies_effects():
    board = board_with({(0, 2): 57, (5, 5): 75})
    fx = apply_move(board, -1, (0, 2))
    assert fx.gained == 57
    assert fx.erased == (5, 5)
    assert fx.vacated is None
    assert fx.board[0][2] == -1
