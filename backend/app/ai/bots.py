"""Selectable bot engines for the adversarial game.

  - alphabeta : Minimax + Alpha-Beta (the original Projeto2 bot)
  - greedy    : takes the highest-value cell reachable right now
  - astar     : A*-guided — plans a point-collecting path on its own view of the
                board (opponent treated as a wall) and plays the first step

Every engine returns (move, metrics_dict). Moves are always legal.
"""

from ..engine.board import cell, find_value, remaining_values, set_cell
from ..engine.game import GameState, current_legal_moves
from . import minimax, search

ENGINES = ("alphabeta", "greedy", "astar")

ASTAR_TARGET_POINTS = 60      # plan one "problem" worth of points ahead
ASTAR_NODE_BUDGET = 20_000


def decide(
    engine: str,
    state: GameState,
    depth: int = minimax.DEFAULT_DEPTH,
    time_limit_ms: int = minimax.DEFAULT_TIME_LIMIT_MS,
) -> tuple[tuple[int, int] | None, dict]:
    if engine not in ENGINES:
        raise ValueError(f"unknown engine {engine!r}, expected one of {ENGINES}")
    moves = current_legal_moves(state)
    if not moves:
        return None, {"engine": engine}

    if engine == "alphabeta":
        move, metrics = minimax.choose_move(state, depth=depth, time_limit_ms=time_limit_ms)
        return move, {"engine": engine, **metrics.as_dict()}

    if engine == "greedy":
        move = max(moves, key=lambda pos: cell(state.board, *pos))
        return move, {"engine": engine, "nodes": len(moves), "time_ms": 0.0}

    return _astar_move(state, moves, time_limit_ms)


def _astar_move(state: GameState, moves, time_limit_ms) -> tuple[tuple[int, int], dict]:
    marker = -1 if state.current == 1 else -2
    opponent = -2 if marker == -1 else -1
    pos = find_value(state.board, marker)
    if pos is None:
        # first placement: no path to plan yet, take the richest home-row cell
        move = max(moves, key=lambda p: cell(state.board, *p))
        return move, {"engine": "astar", "nodes": len(moves), "time_ms": 0.0}

    # solver's view: I am the only knight (-1); the opponent is a wall
    board = state.board
    opp_pos = find_value(board, opponent)
    if opp_pos is not None:
        board = set_cell(board, *opp_pos, None)
    if marker != search.KNIGHT:
        board = set_cell(board, *pos, search.KNIGHT)

    target = min(ASTAR_TARGET_POINTS, sum(remaining_values(board)))
    result = search.solve(
        board,
        target=target,
        algorithm="astar",
        heuristic="h1",
        max_generated=ASTAR_NODE_BUDGET,
        time_limit_ms=time_limit_ms,
    )
    metrics = {
        "engine": "astar",
        "nodes": result.generated,
        "time_ms": result.time_ms,
        "planned": result.status == "solved",
    }
    if result.status == "solved" and result.path and len(result.path) > 1:
        first_step = result.path[1]
        if first_step in moves:
            return first_step, metrics
    # no plan found in budget: greedy fallback
    return max(moves, key=lambda p: cell(state.board, *p)), metrics
