"""Two-player game state machine (port of the jogar loop in interact.LISP).

Pure: every transition returns a new GameState. Player numbers are 1 and 2
externally; markers on the board are -1 and -2 (original convention).
"""

import random
from dataclasses import dataclass, field, replace

from .board import Board, generate_board
from .rules import IllegalMove, MoveEffect, apply_move, legal_moves

MARKERS = {1: -1, 2: -2}


@dataclass(frozen=True)
class LastMove:
    player: int
    to: tuple[int, int]
    gained: int
    erased: tuple[int, int] | None
    erased_value: int | None
    vacated: tuple[int, int] | None


@dataclass(frozen=True)
class GameState:
    board: Board
    scores: tuple[int, int] = (0, 0)          # (player 1, player 2)
    current: int = 1                          # player to move: 1 | 2
    blocked: tuple[bool, bool] = (False, False)
    finished: bool = False
    ply: int = 0
    last_move: LastMove | None = None

    def score(self, player: int) -> int:
        return self.scores[player - 1]

    def is_blocked(self, player: int) -> bool:
        return self.blocked[player - 1]

    @property
    def winner(self) -> int | None:
        """1, 2 or None (draw / not finished)."""
        if not self.finished or self.scores[0] == self.scores[1]:
            return None
        return 1 if self.scores[0] > self.scores[1] else 2


def new_game(seed: int | None = None, first_player: int = 1) -> GameState:
    rng = random.Random(seed) if seed is not None else random.Random()
    return _advance_turn(GameState(board=generate_board(rng), current=first_player))


def current_legal_moves(state: GameState) -> list[tuple[int, int]]:
    if state.finished:
        return []
    return legal_moves(state.board, MARKERS[state.current])


def play(state: GameState, dest: tuple[int, int], erase_double: int | None = None) -> GameState:
    """Apply the current player's move and hand the turn over (skipping and
    permanently flagging blocked players; game ends when both are blocked)."""
    if state.finished:
        raise IllegalMove("game is over")
    player = state.current
    effect: MoveEffect = apply_move(state.board, MARKERS[player], dest, erase_double)

    scores = list(state.scores)
    scores[player - 1] += effect.gained
    moved = replace(
        state,
        board=effect.board,
        scores=tuple(scores),
        ply=state.ply + 1,
        last_move=LastMove(
            player=player,
            to=dest,
            gained=effect.gained,
            erased=effect.erased,
            erased_value=effect.erased_value,
            vacated=effect.vacated,
        ),
        current=2 if player == 1 else 1,
    )
    return _advance_turn(moved)


def _advance_turn(state: GameState) -> GameState:
    """Give the turn to the next player able to move. A player found without
    moves is blocked forever (cells are only ever removed, so no move can
    reappear — matches the original bloq-j1/bloq-j2 flags)."""
    blocked = list(state.blocked)
    current = state.current
    for _ in range(2):
        if blocked[current - 1] or not legal_moves(state.board, MARKERS[current]):
            blocked[current - 1] = True
            current = 2 if current == 1 else 1
        else:
            return replace(state, current=current, blocked=tuple(blocked))
    return replace(state, blocked=(True, True), finished=True, current=current)
