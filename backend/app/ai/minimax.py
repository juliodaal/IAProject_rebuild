"""Minimax with Alpha-Beta pruning, ported from Projeto2/algoritmo.LISP.

Original evaluation: v = 3*g + 5*(points_p1 - points_p2) + 2*(remaining cells),
computed here from the *mover's* perspective (see docs/RULES.md, deviation 2).
Default depth 8 and a wall-clock limit with a ~50 ms safety margin, as in the
original (tempo-limite between 1000 and 5000 ms).
"""

import time

from ..engine.board import remaining_count
from ..engine.game import GameState, current_legal_moves, play
from .metrics import MinimaxMetrics

DEFAULT_DEPTH = 8
DEFAULT_TIME_LIMIT_MS = 3000
SAFETY_MARGIN_S = 0.05

WIN = 999_999
LOSS = -999_999


def evaluate(state: GameState, g: int, root_player: int) -> float:
    me = state.score(root_player)
    opp = state.score(2 if root_player == 1 else 1)
    return 3 * g + 5 * (me - opp) + 2 * remaining_count(state.board)


def choose_move(
    state: GameState,
    depth: int = DEFAULT_DEPTH,
    time_limit_ms: int = DEFAULT_TIME_LIMIT_MS,
) -> tuple[tuple[int, int] | None, MinimaxMetrics]:
    """Best move for state.current, with search metrics."""
    metrics = MinimaxMetrics(depth=depth)
    moves = current_legal_moves(state)
    if not moves:
        return None, metrics

    root_player = state.current
    deadline = time.monotonic() + time_limit_ms / 1000 - SAFETY_MARGIN_S
    start = time.monotonic()

    best_move, best_value = moves[0], float("-inf")
    alpha, beta = float("-inf"), float("inf")
    for move in moves:
        child = play(state, move)
        metrics.nodes += 1
        value = _alphabeta(child, depth - 1, 1, alpha, beta, root_player, deadline, metrics)
        if value > best_value:
            best_value, best_move = value, move
        alpha = max(alpha, value)
        if time.monotonic() > deadline:
            metrics.timed_out = True
            break

    metrics.time_ms = round((time.monotonic() - start) * 1000, 3)
    return best_move, metrics


def _alphabeta(
    state: GameState,
    depth: int,
    g: int,
    alpha: float,
    beta: float,
    root_player: int,
    deadline: float,
    metrics: MinimaxMetrics,
) -> float:
    if state.finished:
        # terminal: decide by real outcome, keep magnitude comparable
        diff = state.score(root_player) - state.score(2 if root_player == 1 else 1)
        return WIN + diff if diff > 0 else (LOSS + diff if diff < 0 else 0)
    if depth == 0 or time.monotonic() > deadline:
        if time.monotonic() > deadline:
            metrics.timed_out = True
        return evaluate(state, g, root_player)

    maximizing = state.current == root_player
    value = float("-inf") if maximizing else float("inf")
    for move in current_legal_moves(state):
        child = play(state, move)
        metrics.nodes += 1
        child_value = _alphabeta(child, depth - 1, g + 1, alpha, beta, root_player, deadline, metrics)
        if maximizing:
            value = max(value, child_value)
            alpha = max(alpha, value)
            if beta <= alpha:
                metrics.cuts_max += 1
                break
        else:
            value = min(value, child_value)
            beta = min(beta, value)
            if beta <= alpha:
                metrics.cuts_min += 1
                break
    return value
