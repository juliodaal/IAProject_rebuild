import random

import pytest

from app.engine.board import generate_board, set_cell
from app.engine.rules import KNIGHT_OPERATORS
from app.ai.search import ALGORITHMS, solve
from .helpers import board_with


def small_board():
    """Knight at (0,0); a short value trail reachable by knight jumps."""
    return board_with({
        (0, 0): -1,
        (1, 2): 10, (2, 4): 20, (3, 6): 30,   # chain of knight jumps
        (2, 1): 5,                            # side option
    })


def assert_path_is_legal(path):
    for a, b in zip(path, path[1:]):
        assert (b[0] - a[0], b[1] - a[1]) in KNIGHT_OPERATORS, f"{a} -> {b} not a knight jump"


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_every_algorithm_solves_small_board(algorithm):
    result = solve(small_board(), target=30, algorithm=algorithm)
    assert result.status == "solved", f"{algorithm}: {result}"
    assert result.score >= 30
    assert result.path[0] == (0, 0)
    assert_path_is_legal(result.path)
    assert result.depth == len(result.path) - 1
    assert result.generated > 0 and result.expanded > 0
    assert result.penetrance and 0 < result.penetrance <= 1
    assert result.peak_memory > 0
    assert result.time_ms >= 0


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_unreachable_target_reports_failure(algorithm):
    result = solve(
        small_board(), target=1000, algorithm=algorithm,
        max_generated=5_000, time_limit_ms=1_000,
    )
    assert result.status in ("exhausted", "limit")
    assert result.path is None


def test_bfs_finds_shallowest_solution():
    result = solve(small_board(), target=10, algorithm="bfs")
    assert result.status == "solved"
    assert result.depth == 1  # one jump to (1,2)=10


def test_dfs_depth_limit_blocks_deep_solutions():
    result = solve(small_board(), target=60, algorithm="dfs", depth_limit=2)
    assert result.status == "exhausted"  # needs 3 jumps: 10+20+30


def test_astar_h2_heuristic_also_solves():
    result = solve(small_board(), target=30, algorithm="astar", heuristic="h2")
    assert result.status == "solved"
    assert result.heuristic == "h2"


def test_uninformed_algorithms_report_no_heuristic():
    result = solve(small_board(), target=10, algorithm="bfs", heuristic="h1")
    assert result.heuristic is None


def test_smastar_respects_memory_limit():
    board = set_cell(generate_board(random.Random(5)), 0, 0, -1)
    result = solve(
        board, target=120, algorithm="smastar", memory_limit=50,
        max_generated=20_000, time_limit_ms=2_000,
    )
    # open list is capped: peak memory can never exceed the configured bound
    assert result.peak_memory <= 50
    assert result.status in ("solved", "exhausted", "limit")


def test_linear_memory_property_of_idastar_and_rbfs():
    """IDA* holds only the current DFS frontier and RBFS only the recursion
    path with siblings — peak memory must stay O(branching * depth), unlike
    A* whose frontier can grow with the number of nodes generated."""
    board = set_cell(generate_board(random.Random(11)), 0, 0, -1)
    budget = {"max_generated": 30_000, "time_limit_ms": 2_000}
    for alg in ("idastar", "rbfs"):
        result = solve(board, target=200, algorithm=alg, **budget)
        assert result.status == "solved"
        assert result.peak_memory <= 8 * (result.depth + 1)


def test_full_board_moderate_target_within_budget():
    board = set_cell(generate_board(random.Random(3)), 0, 0, -1)
    result = solve(board, target=150, algorithm="astar", time_limit_ms=5000, max_generated=50_000)
    assert result.status == "solved"
    assert_path_is_legal(result.path)


def test_unknown_algorithm_rejected():
    with pytest.raises(ValueError):
        solve(small_board(), target=10, algorithm="dijkstra")
