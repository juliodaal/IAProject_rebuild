"""Game rules ported from Projeto2/jogo.LISP (see docs/RULES.md for the exact
mapping and the documented deviations from the original).
"""

from dataclasses import dataclass, field

from .board import Board, cell, find_value, in_bounds, set_cell

# The 8 knight operators in the original order (operador-1 .. operador-8).
KNIGHT_OPERATORS: list[tuple[int, int]] = [
    (2, -1), (2, 1), (1, 2), (-1, 2), (-2, 1), (-2, -1), (-1, -2), (1, -2),
]

HOME_ROW = {-1: 0, -2: 9}  # player marker -> starting row


def is_double(value) -> bool:
    """True for 11, 22, ..., 99 (original e-duplop-valor: exactly two equal digits)."""
    return (
        isinstance(value, int)
        and 10 <= value <= 99
        and value // 10 == value % 10
    )


def symmetric_value(n: int) -> int:
    """Digit-reversed counterpart (original valor-simetrico): 57->75, 30->3, 5->50."""
    if n < 10:
        return n * 10
    return int(str(n)[::-1])


def doubles_on_board(board: Board, exclude: tuple[int, int] | None = None) -> list[tuple[int, int, int]]:
    """All (row, col, value) doubles still on the board, minus the excluded cell."""
    return [
        (r, c, v)
        for r, row in enumerate(board)
        for c, v in enumerate(row)
        if is_double(v) and (r, c) != exclude
    ]


def initial_cells(board: Board, marker: int) -> list[tuple[int, int]]:
    """First-placement options: numeric cells on the player's home row
    (original obter-coordenadas-iniciais)."""
    row = HOME_ROW[marker]
    return [(row, c) for c, v in enumerate(board[row]) if v is not None and v >= 0]


def legal_moves(board: Board, marker: int) -> list[tuple[int, int]]:
    """Legal destinations for a player (original obter-coordenadas-de-jogo):
    home-row placement if the knight is not on the board yet, else the 8 knight
    jumps onto cells that still hold a number."""
    pos = find_value(board, marker)
    if pos is None:
        return initial_cells(board, marker)
    moves = []
    for dr, dc in KNIGHT_OPERATORS:
        r, c = pos[0] + dr, pos[1] + dc
        if in_bounds(r, c):
            v = cell(board, r, c)
            if v is not None and v >= 0:
                moves.append((r, c))
    return moves


@dataclass
class MoveEffect:
    """Result of applying a move: the new board plus everything the UI animates."""
    board: Board
    gained: int
    erased: tuple[int, int] | None = None       # cell wiped by symmetric/doubles rule
    erased_value: int | None = None
    vacated: tuple[int, int] | None = None      # cell the knight left (now None)
    double_choices: list[int] = field(default_factory=list)  # doubles that were up for choice


class IllegalMove(Exception):
    pass


def apply_move(
    board: Board,
    marker: int,
    dest: tuple[int, int],
    erase_double: int | None = None,
    validate: bool = True,
) -> MoveEffect:
    """Score + erase side-effect + knight relocation, in the original order
    (mover-peca: escolher-solucao runs while dest still holds its value, then mover).

    erase_double: value of the double the player chose to erase (human choice);
    bots/None fall back to the highest remaining double (manual's default).
    validate=False skips the legality re-check for callers (the search
    algorithms) whose destinations already come from legal_moves().
    """
    if validate and dest not in legal_moves(board, marker):
        raise IllegalMove(f"illegal destination {dest} for player {marker}")

    value = cell(board, *dest)
    erased = erased_value = None
    double_choices: list[int] = []

    if is_double(value):
        candidates = doubles_on_board(board, exclude=dest)
        double_choices = sorted((v for _, _, v in candidates), reverse=True)
        if candidates:
            if erase_double is not None:
                if erase_double not in double_choices:
                    raise IllegalMove(f"double {erase_double} is not on the board")
                target = erase_double
            else:
                target = double_choices[0]  # highest-value default
            pos = find_value(board, target)
            board = set_cell(board, *pos, None)
            erased, erased_value = pos, target
    else:
        pos = find_value(board, symmetric_value(value))
        # pos == dest happens for 0 (its symmetric is itself); the knight is
        # about to occupy that cell anyway, so there is nothing extra to erase.
        if pos is not None and pos != dest:
            erased_value = cell(board, *pos)
            board = set_cell(board, *pos, None)
            erased = pos

    origin = find_value(board, marker)
    if origin is not None:
        board = set_cell(board, *origin, None)
    board = set_cell(board, *dest, marker)

    return MoveEffect(
        board=board,
        gained=value,
        erased=erased,
        erased_value=erased_value,
        vacated=origin,
        double_choices=double_choices,
    )
