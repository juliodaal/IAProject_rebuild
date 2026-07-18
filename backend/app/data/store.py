"""SQLite persistence: every game, move and solver run is logged so /stats can
reproduce the comparative-analysis tables of the original manuals.

stdlib sqlite3, one short-lived connection per operation (thread-safe under
FastAPI's threadpool). The DB file location comes from the KNIGHT_DB env var
(tests point it at a temp file); default lives next to the backend package.
"""

import os
import sqlite3
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parents[2] / "knight.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (
    id          TEXT PRIMARY KEY,
    mode        TEXT NOT NULL,
    p1_engine   TEXT,
    p2_engine   TEXT,
    started_at  TEXT DEFAULT CURRENT_TIMESTAMP,
    finished_at TEXT,
    winner      INTEGER,
    score1      INTEGER,
    score2      INTEGER
);
CREATE TABLE IF NOT EXISTS moves (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     TEXT NOT NULL,
    ply         INTEGER NOT NULL,
    player      INTEGER NOT NULL,
    dest        TEXT NOT NULL,
    gained      INTEGER NOT NULL,
    erased_value INTEGER,
    engine      TEXT,                -- NULL for human moves
    nodes       INTEGER,
    cuts_max    INTEGER,
    cuts_min    INTEGER,
    time_ms     REAL,
    created_at  TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS solver_runs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     TEXT,
    algorithm   TEXT NOT NULL,
    heuristic   TEXT,
    target      INTEGER NOT NULL,
    status      TEXT NOT NULL,
    generated   INTEGER,
    expanded    INTEGER,
    depth       INTEGER,
    score       INTEGER,
    penetrance  REAL,
    branching_factor REAL,
    peak_memory INTEGER,
    time_ms     REAL,
    created_at  TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def db_path() -> str:
    return os.environ.get("KNIGHT_DB", str(DEFAULT_DB))


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def log_game_start(game_id: str, mode: str, p1_engine: str | None, p2_engine: str | None):
    with _connect() as conn:
        conn.execute(
            "INSERT INTO games (id, mode, p1_engine, p2_engine) VALUES (?, ?, ?, ?)",
            (game_id, mode, p1_engine, p2_engine),
        )


def log_move(
    game_id: str,
    ply: int,
    player: int,
    dest: str,
    gained: int,
    erased_value: int | None,
    engine: str | None = None,
    metrics: dict | None = None,
):
    m = metrics or {}
    with _connect() as conn:
        conn.execute(
            """INSERT INTO moves
               (game_id, ply, player, dest, gained, erased_value, engine,
                nodes, cuts_max, cuts_min, time_ms)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                game_id, ply, player, dest, gained, erased_value, engine,
                m.get("nodes"), m.get("cuts_max"), m.get("cuts_min"), m.get("time_ms"),
            ),
        )


def log_game_end(game_id: str, winner: int | None, score1: int, score2: int):
    with _connect() as conn:
        conn.execute(
            """UPDATE games SET finished_at = CURRENT_TIMESTAMP,
               winner = ?, score1 = ?, score2 = ? WHERE id = ?""",
            (winner, score1, score2, game_id),
        )


def log_solver_run(game_id: str | None, target: int, result: dict):
    with _connect() as conn:
        conn.execute(
            """INSERT INTO solver_runs
               (game_id, algorithm, heuristic, target, status, generated, expanded,
                depth, score, penetrance, branching_factor, peak_memory, time_ms)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                game_id, result["algorithm"], result.get("heuristic"), target,
                result["status"], result.get("generated"), result.get("expanded"),
                result.get("depth"), result.get("score"), result.get("penetrance"),
                result.get("branching_factor"), result.get("peak_memory"),
                result.get("time_ms"),
            ),
        )


def stats() -> dict:
    with _connect() as conn:
        games = conn.execute(
            """SELECT COUNT(*) AS total,
                      SUM(CASE WHEN finished_at IS NOT NULL THEN 1 ELSE 0 END) AS finished
               FROM games"""
        ).fetchone()
        engine_rows = conn.execute(
            """SELECT engine,
                      COUNT(*)      AS moves,
                      AVG(nodes)    AS avg_nodes,
                      AVG(cuts_max) AS avg_cuts_max,
                      AVG(cuts_min) AS avg_cuts_min,
                      AVG(time_ms)  AS avg_time_ms,
                      MAX(nodes)    AS max_nodes
               FROM moves WHERE engine IS NOT NULL GROUP BY engine"""
        ).fetchall()
        engine_wins = conn.execute(
            """SELECT eng AS engine, COUNT(*) AS wins FROM (
                   SELECT CASE WHEN winner = 1 THEN p1_engine ELSE p2_engine END AS eng
                   FROM games WHERE winner IS NOT NULL
               ) WHERE eng IS NOT NULL GROUP BY eng"""
        ).fetchall()
        solver_rows = conn.execute(
            """SELECT algorithm, heuristic,
                      COUNT(*) AS runs,
                      SUM(CASE WHEN status = 'solved' THEN 1 ELSE 0 END) AS solved,
                      AVG(generated)   AS avg_generated,
                      AVG(expanded)    AS avg_expanded,
                      AVG(depth)       AS avg_depth,
                      AVG(penetrance)  AS avg_penetrance,
                      AVG(peak_memory) AS avg_peak_memory,
                      AVG(time_ms)     AS avg_time_ms
               FROM solver_runs GROUP BY algorithm, heuristic
               ORDER BY algorithm"""
        ).fetchall()
    wins = {r["engine"]: r["wins"] for r in engine_wins}
    return {
        "games": {"total": games["total"], "finished": games["finished"] or 0},
        "engines": [
            {**dict(r), "wins": wins.get(r["engine"], 0)} for r in engine_rows
        ],
        "solvers": [dict(r) for r in solver_rows],
    }
