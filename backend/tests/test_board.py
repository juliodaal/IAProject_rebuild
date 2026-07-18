import random

from app.engine.board import (
    SIZE,
    cell,
    find_value,
    generate_board,
    numeric_cells,
    remaining_count,
    set_cell,
)


def test_generated_board_is_10x10_with_all_values_once():
    board = generate_board(random.Random(42))
    assert len(board) == SIZE
    assert all(len(row) == SIZE for row in board)
    values = sorted(v for row in board for v in row)
    assert values == list(range(100))


def test_generation_is_seed_deterministic():
    assert generate_board(random.Random(7)) == generate_board(random.Random(7))
    assert generate_board(random.Random(7)) != generate_board(random.Random(8))


def test_set_cell_does_not_mutate_original():
    board = generate_board(random.Random(1))
    before = [list(r) for r in board]
    set_cell(board, 3, 3, None)
    assert board == before


def test_find_value_and_cell():
    board = generate_board(random.Random(3))
    pos = find_value(board, 57)
    assert pos is not None
    assert cell(board, *pos) == 57
    assert find_value(board, 1234) is None


def test_remaining_count_ignores_markers_and_none():
    board = generate_board(random.Random(2))
    assert remaining_count(board) == 100
    board = set_cell(board, 0, 0, None)
    board = set_cell(board, 0, 1, -1)
    board = set_cell(board, 0, 2, -2)
    assert remaining_count(board) == 97
    assert len(numeric_cells(board)) == 97
