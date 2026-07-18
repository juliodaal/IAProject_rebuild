"""Test helpers: build small deterministic boards."""

from app.engine.board import SIZE


def empty_board():
    return [[None] * SIZE for _ in range(SIZE)]


def board_with(cells: dict):
    """cells: {(row, col): value}"""
    b = empty_board()
    for (r, c), v in cells.items():
        b[r][c] = v
    return b
