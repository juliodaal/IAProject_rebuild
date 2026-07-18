"""Shared metric containers for the adversarial bot and the puzzle solvers.
These mirror the measurements of the original manuals' comparative tables."""

from dataclasses import asdict, dataclass


@dataclass
class MinimaxMetrics:
    nodes: int = 0          # successor nodes generated (original "nos gerados")
    cuts_max: int = 0       # prunings at MAX levels (original "cortes max")
    cuts_min: int = 0       # prunings at MIN levels (original "cortes min")
    depth: int = 0          # search depth used
    time_ms: float = 0.0
    timed_out: bool = False

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass
class SolverMetrics:
    algorithm: str = ""
    heuristic: str | None = None
    status: str = "unsolved"     # solved | exhausted | limit
    generated: int = 0           # nodes generated
    expanded: int = 0            # nodes expanded
    depth: int = 0               # solution depth
    score: int = 0               # accumulated points of the solution node
    penetrance: float | None = None       # depth / generated
    branching_factor: float | None = None # generated ** (1/depth)
    peak_memory: int = 0         # max nodes held simultaneously
    time_ms: float = 0.0
    path: list | None = None     # list of (row, col) from start to goal

    def finish(self, solution_depth: int | None = None):
        if self.status == "solved" and solution_depth:
            self.depth = solution_depth
            if self.generated:
                self.penetrance = round(solution_depth / self.generated, 6)
                self.branching_factor = round(self.generated ** (1 / solution_depth), 4)
        return self

    def as_dict(self) -> dict:
        return asdict(self)
