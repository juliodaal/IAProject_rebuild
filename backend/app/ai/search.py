"""Single-player puzzle solvers (Projeto1 port + the reimplemented bonus trio).

Classic three, ported from procura.LISP:
  - BFS, DFS (depth limit), A* (heuristics h1 and h2 below)
Bonus algorithms listed in the original manual whose code was lost, rebuilt:
  - IDA*  — iterative deepening on f-cost thresholds, linear memory
  - RBFS  — recursive best-first search with f-limits, linear memory
  - SMA*  — simplified memory-bounded A*: the open list is capped; when full the
            worst leaf is forgotten and its f-value backed up to its parent.

Heuristics (verbatim from the original, see docs/RULES.md):
  h1(x) = (target - accumulated) / mean(remaining cell values)
  h2(x) = 0.5 * manhattan(knight, highest-value cell) + accumulated
All implementations are iterative or depth-bounded — none can hit the stack
overflows that killed the original on problems E-F.

The puzzle state: a board where -1 marks the knight; score counts points gained
since the solve started; goal is score >= target.
"""

import heapq
import itertools
import time
from collections import deque
from dataclasses import dataclass

from ..engine.board import Board, find_value, numeric_cells
from ..engine.rules import apply_move, legal_moves
from .metrics import SolverMetrics

KNIGHT = -1
ALGORITHMS = ("bfs", "dfs", "astar", "idastar", "rbfs", "smastar")

DEFAULT_MAX_GENERATED = 100_000
DEFAULT_TIME_LIMIT_MS = 5_000
DEFAULT_MEMORY_LIMIT = 250          # SMA* open-list cap, in nodes
DEFAULT_DEPTH_LIMIT = 50            # DFS


@dataclass
class PNode:
    board: Board
    score: int
    pos: tuple[int, int]
    g: int = 0
    h: float = 0.0
    f: float = 0.0
    parent: "PNode | None" = None
    forgotten: float | None = None    # SMA*: best f backed up from dropped children


def manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def h1(node: PNode, target: int) -> float:
    values = [v for _, _, v in numeric_cells(node.board)]
    mean = (sum(values) / len(values)) if values else 1
    return (target - node.score) / (mean or 1)


def h2(node: PNode, target: int) -> float:
    cells = numeric_cells(node.board)
    if not cells:
        return node.score
    best = max(cells, key=lambda t: t[2])
    return 0.5 * manhattan(node.pos, (best[0], best[1])) + node.score

HEURISTICS = {"h1": h1, "h2": h2}


def path_of(node: PNode) -> list[tuple[int, int]]:
    path = []
    while node is not None:
        path.append(node.pos)
        node = node.parent
    return list(reversed(path))


class _Run:
    """Bookkeeping shared by every algorithm: counters, limits, successor gen."""

    def __init__(self, target, heuristic, max_generated, time_limit_ms):
        self.target = target
        self.h = HEURISTICS.get(heuristic)
        self.heuristic = heuristic if self.h else None
        self.metrics = SolverMetrics(heuristic=self.heuristic)
        self.max_generated = max_generated
        self.deadline = time.monotonic() + time_limit_ms / 1000
        self.start = time.monotonic()

    def over_budget(self) -> bool:
        return (
            self.metrics.generated > self.max_generated
            or time.monotonic() > self.deadline
        )

    def goal(self, node: PNode) -> bool:
        return node.score >= self.target

    def successors(self, node: PNode) -> list[PNode]:
        out = []
        for dest in legal_moves(node.board, KNIGHT):
            # doubles erased by highest-value default; legality already known
            fx = apply_move(node.board, KNIGHT, dest, validate=False)
            child = PNode(
                board=fx.board,
                score=node.score + fx.gained,
                pos=dest,
                g=node.g + 1,
                parent=node,
            )
            if self.h:
                child.h = self.h(child, self.target)
            child.f = child.g + child.h
            out.append(child)
        self.metrics.generated += len(out)
        return out

    def note_memory(self, held: int):
        if held > self.metrics.peak_memory:
            self.metrics.peak_memory = held

    def solved(self, node: PNode) -> SolverMetrics:
        m = self.metrics
        m.status = "solved"
        m.score = node.score
        m.path = path_of(node)
        m.time_ms = round((time.monotonic() - self.start) * 1000, 3)
        return m.finish(solution_depth=node.g)

    def failed(self) -> SolverMetrics:
        m = self.metrics
        m.status = "limit" if self.over_budget() else "exhausted"
        m.time_ms = round((time.monotonic() - self.start) * 1000, 3)
        return m


def _make_root(board: Board, run: _Run) -> PNode:
    pos = find_value(board, KNIGHT)
    if pos is None:
        raise ValueError("board has no knight (-1) placed")
    root = PNode(board=board, score=0, pos=pos)
    if run.h:
        root.h = run.h(root, run.target)
    root.f = root.h
    return root


def _state_key(node: PNode):
    return (tuple(tuple(row) for row in node.board), node.score)


# ---------------------------------------------------------------- BFS / DFS

def _uninformed(board, run: _Run, lifo: bool, depth_limit: int | None) -> SolverMetrics:
    frontier = deque([_make_root(board, run)])
    while frontier and not run.over_budget():
        node = frontier.pop() if lifo else frontier.popleft()
        run.metrics.expanded += 1
        if run.goal(node):
            return run.solved(node)
        if depth_limit is not None and node.g >= depth_limit:
            continue
        children = run.successors(node)
        frontier.extend(children)
        run.note_memory(len(frontier) + run.metrics.expanded)
    return run.failed()


# ---------------------------------------------------------------- A*

def _astar(board, run: _Run) -> SolverMetrics:
    counter = itertools.count()
    root = _make_root(board, run)
    open_heap = [(root.f, next(counter), root)]
    best_f: dict = {_state_key(root): root.f}
    closed: set = set()
    while open_heap and not run.over_budget():
        f, _, node = heapq.heappop(open_heap)
        key = _state_key(node)
        if key in closed:
            continue
        closed.add(key)
        run.metrics.expanded += 1
        if run.goal(node):
            return run.solved(node)
        for child in run.successors(node):
            ck = _state_key(child)
            if ck in closed or best_f.get(ck, float("inf")) <= child.f:
                continue
            best_f[ck] = child.f
            heapq.heappush(open_heap, (child.f, next(counter), child))
        run.note_memory(len(open_heap) + len(closed))
    return run.failed()


# ---------------------------------------------------------------- IDA*

def _idastar(board, run: _Run) -> SolverMetrics:
    root = _make_root(board, run)
    bound = root.f
    while not run.over_budget():
        # Iterative depth-first search bounded by f <= bound.
        next_bound = float("inf")
        frontier = [root]
        path_len = 1
        while frontier and not run.over_budget():
            node = frontier.pop()
            if node.f > bound:
                next_bound = min(next_bound, node.f)
                continue
            run.metrics.expanded += 1
            if run.goal(node):
                return run.solved(node)
            frontier.extend(reversed(run.successors(node)))
            run.note_memory(len(frontier))
        if next_bound == float("inf"):
            return run.failed()
        bound = next_bound
    return run.failed()


# ---------------------------------------------------------------- RBFS

def _rbfs(board, run: _Run) -> SolverMetrics:
    root = _make_root(board, run)
    alive = {"count": 1}

    def rec(node: PNode, f_limit: float, depth: int):
        if run.over_budget():
            return None, float("inf")
        if run.goal(node):
            return node, node.f
        run.metrics.expanded += 1
        children = run.successors(node)
        if not children:
            return None, float("inf")
        alive["count"] += len(children)
        run.note_memory(alive["count"])
        for c in children:
            c.f = max(c.f, node.f)  # inherit parent's backed-up value
        try:
            while True:
                children.sort(key=lambda n: n.f)
                best = children[0]
                if best.f > f_limit or best.f == float("inf"):
                    return None, best.f
                alternative = children[1].f if len(children) > 1 else float("inf")
                result, best.f = rec(best, min(f_limit, alternative), depth + 1)
                if result is not None:
                    return result, best.f
        finally:
            alive["count"] -= len(children)

    result, _ = rec(root, float("inf"), 1)
    return run.solved(result) if result is not None else run.failed()


# ---------------------------------------------------------------- SMA* (simplified)

def _smastar(board, run: _Run, memory_limit: int) -> SolverMetrics:
    """Simplified SMA*: the open list never exceeds memory_limit nodes. When a
    successor must be added to a full list, the worst node (highest f, shallowest)
    is forgotten and its f backed up into its parent's `forgotten` slot, so the
    parent remembers how promising the dropped subtree was. With too little
    memory the search can genuinely fail — that is authentic SMA* behaviour."""
    counter = itertools.count()
    root = _make_root(board, run)
    open_list: list[PNode] = [root]

    def push(node: PNode):
        if len(open_list) < memory_limit:
            open_list.append(node)
            return
        worst = max(open_list, key=lambda n: (n.f, -n.g))
        if (node.f, -node.g) >= (worst.f, -worst.g):
            dropped = node
        else:
            open_list.remove(worst)
            open_list.append(node)
            dropped = worst
        if dropped.parent is not None:
            p = dropped.parent
            p.forgotten = min(p.forgotten, dropped.f) if p.forgotten is not None else dropped.f

    while open_list and not run.over_budget():
        node = min(open_list, key=lambda n: (n.f, -n.g))
        open_list.remove(node)
        run.metrics.expanded += 1
        if run.goal(node):
            return run.solved(node)
        children = run.successors(node)
        if not children and node.forgotten is not None:
            # re-open the forgotten subtree by keeping the parent around
            node.f = max(node.f, node.forgotten)
            node.forgotten = None
            push(node)
            continue
        for child in children:
            push(child)
        run.note_memory(len(open_list))
    return run.failed()


# ---------------------------------------------------------------- entry point

def solve(
    board: Board,
    target: int,
    algorithm: str,
    heuristic: str = "h1",
    depth_limit: int = DEFAULT_DEPTH_LIMIT,
    memory_limit: int = DEFAULT_MEMORY_LIMIT,
    max_generated: int = DEFAULT_MAX_GENERATED,
    time_limit_ms: int = DEFAULT_TIME_LIMIT_MS,
) -> SolverMetrics:
    """Run one solver on a board whose knight is the -1 marker.

    target: points to accumulate (counted from 0 at the start of the solve).
    """
    if algorithm not in ALGORITHMS:
        raise ValueError(f"unknown algorithm {algorithm!r}, expected one of {ALGORITHMS}")
    informed = algorithm in ("astar", "idastar", "rbfs", "smastar")
    run = _Run(
        target=target,
        heuristic=heuristic if informed else None,
        max_generated=max_generated,
        time_limit_ms=time_limit_ms,
    )
    run.metrics.algorithm = algorithm

    if algorithm == "bfs":
        return _uninformed(board, run, lifo=False, depth_limit=None)
    if algorithm == "dfs":
        return _uninformed(board, run, lifo=True, depth_limit=depth_limit)
    if algorithm == "astar":
        return _astar(board, run)
    if algorithm == "idastar":
        return _idastar(board, run)
    if algorithm == "rbfs":
        return _rbfs(board, run)
    return _smastar(board, run, memory_limit)
