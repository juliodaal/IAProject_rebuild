"""Selectable bot engines for the adversarial game.

  - alphabeta : Minimax + Alpha-Beta (the original Projeto2 bot)
  - greedy    : takes the highest-value cell reachable right now
  - bfs / dfs / astar / idastar / rbfs / smastar : solver-guided — the engine
    plans a point-collecting path on its own view of the board (opponent
    treated as a wall) using that search algorithm, then plays the first step.
    If the plan fails within budget it falls back to the greedy move.

Every engine returns (move, metrics_dict). Moves are always legal.
"""

from ..engine.board import cell, find_value, remaining_values, set_cell
from ..engine.game import GameState, current_legal_moves
from . import minimax, search

SOLVER_ENGINES = search.ALGORITHMS          # bfs, dfs, astar, idastar, rbfs, smastar
ENGINES = ("alphabeta", "greedy", *SOLVER_ENGINES)

# Planning budget per decision: how many points ahead each solver hunts.
# Uninformed searches get a closer target so their frontier stays tractable.
TARGET_POINTS = {"bfs": 30, "dfs": 40}
DEFAULT_TARGET_POINTS = 60
NODE_BUDGET = 20_000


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

    return _solver_move(engine, state, moves, time_limit_ms)


def _greedy_of(state: GameState, moves) -> tuple[int, int]:
    return max(moves, key=lambda p: cell(state.board, *p))


def _solver_move(engine: str, state: GameState, moves, time_limit_ms) -> tuple[tuple[int, int], dict]:
    marker = -1 if state.current == 1 else -2
    opponent = -2 if marker == -1 else -1
    pos = find_value(state.board, marker)
    if pos is None:
        # first placement: no path to plan yet, take the richest home-row cell
        return _greedy_of(state, moves), {"engine": engine, "nodes": len(moves), "time_ms": 0.0}

    # solver's view: I am the only knight (-1); the opponent is a wall
    board = state.board
    opp_pos = find_value(board, opponent)
    if opp_pos is not None:
        board = set_cell(board, *opp_pos, None)
    if marker != search.KNIGHT:
        board = set_cell(board, *pos, search.KNIGHT)

    points_ahead = TARGET_POINTS.get(engine, DEFAULT_TARGET_POINTS)
    target = min(points_ahead, sum(remaining_values(board)))
    result = search.solve(
        board,
        target=target,
        algorithm=engine,
        heuristic="h1",
        max_generated=NODE_BUDGET,
        time_limit_ms=time_limit_ms,
    )
    metrics = {
        "engine": engine,
        "nodes": result.generated,
        "expanded": result.expanded,
        "peak_memory": result.peak_memory,
        "depth": result.depth,
        "time_ms": result.time_ms,
        "planned": result.status == "solved",
    }
    if result.status == "solved" and result.path and len(result.path) > 1:
        first_step = result.path[1]
        if first_step in moves:
            return first_step, metrics
    # no plan found in budget: greedy fallback
    return _greedy_of(state, moves), metrics
