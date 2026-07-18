"""Board primitives. A board is a 10x10 list of lists whose cells hold an int
value 0-99, a player marker (-1 / -2), or None (erased / inaccessible).

All mutating helpers return a new board; callers never see shared state change.
"""

import random

SIZE = 10
P1_MARKER = -1
P2_MARKER = -2

Board = list  # list[list[int | None]]


def generate_board(rng: random.Random | None = None) -> Board:
    """Shuffle 0..99 into a 10x10 grid (original lista-numeros + baralhar)."""
    rng = rng or random.Random()
    values = list(range(SIZE * SIZE))
    rng.shuffle(values)
    return [values[i * SIZE : (i + 1) * SIZE] for i in range(SIZE)]


def in_bounds(row: int, col: int) -> bool:
    return 0 <= row < SIZE and 0 <= col < SIZE


def cell(board: Board, row: int, col: int):
    return board[row][col] if in_bounds(row, col) else None


def set_cell(board: Board, row: int, col: int, value) -> Board:
    new = [list(r) for r in board]
    new[row][col] = value
    return new


def find_value(board: Board, value) -> tuple[int, int] | None:
    """Position of a value/marker on the board (original posicao-casa)."""
    for r, row in enumerate(board):
        for c, v in enumerate(row):
            if v == value:
                return (r, c)
    return None


def numeric_cells(board: Board) -> list[tuple[int, int, int]]:
    """All (row, col, value) triples still holding a number."""
    return [
        (r, c, v)
        for r, row in enumerate(board)
        for c, v in enumerate(row)
        if v is not None and v >= 0
    ]


def remaining_count(board: Board) -> int:
    """Count of numeric cells left (original obter-numero-casa-tabuleiro)."""
    return len(numeric_cells(board))


def remaining_values(board: Board) -> list[int]:
    return [v for _, _, v in numeric_cells(board)]
