"""Chess-style notation: columns A-J left to right, rows 1-10 top to bottom.
A1 == [0, 0], J10 == [9, 9]. The engine works in (row, col); humans and the
LLM chat use notation strings.
"""

from .board import SIZE

COLUMNS = "ABCDEFGHIJ"


def to_notation(pos: tuple[int, int]) -> str:
    row, col = pos
    if not (0 <= row < SIZE and 0 <= col < SIZE):
        raise ValueError(f"position out of range: {pos}")
    return f"{COLUMNS[col]}{row + 1}"


def parse_notation(text: str) -> tuple[int, int]:
    s = text.strip().upper()
    if len(s) < 2 or s[0] not in COLUMNS or not s[1:].isdigit():
        raise ValueError(f"invalid cell notation: {text!r}")
    row = int(s[1:]) - 1
    col = COLUMNS.index(s[0])
    if not 0 <= row < SIZE:
        raise ValueError(f"row out of range in: {text!r}")
    return (row, col)
