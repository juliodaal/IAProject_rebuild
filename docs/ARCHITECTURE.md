# Architecture

Two apps in one repo, talking over HTTP. No shared code.

```
┌────────────────────────┐         ┌─────────────────────────────────┐
│  frontend/  (React)    │  HTTP   │  backend/  (FastAPI, :8000)     │
│  Vite dev server :5173 │ ──────► │                                 │
│                        │  JSON   │  api/routes.py   ── REST layer  │
│  Board · HUD · Chat    │         │  llm/chat.py     ── OpenAI tool │
│  AnalysisPanel         │         │                     calling     │
└────────────────────────┘         │  ai/minimax.py   ── αβ bot      │
                                   │  ai/search.py    ── 6 solvers   │
                                   │  ai/bots.py      ── greedy/A*   │
                                   │  engine/         ── pure rules  │
                                   │  data/store.py   ── SQLite      │
                                   └─────────────────────────────────┘
```

## Backend layers

- **`engine/`** — pure, framework-free. `board.py` (generation, cell access,
  immutable-style updates), `rules.py` (knight operators, legal moves, symmetric/doubles
  erasure), `game.py` (turn loop state machine: scores, blocking, game over),
  `notation.py` (`A1..J10` ⇄ `[row, col]`). Functions take state, return new state —
  everything unit-testable without FastAPI.
- **`ai/`** — `minimax.py` implements Alpha-Beta over `game` states with the original
  evaluation and time limit, instrumented (nodes, alpha/beta cuts, ms).
  `search.py` implements the single-player solvers (BFS, DFS, A*, IDA*, RBFS, SMA*)
  over puzzle states with shared metrics instrumentation (`metrics.py`).
  `bots.py` maps engine names (`alphabeta`, `greedy`, `astar`) to move-choosers.
- **`api/routes.py`** — REST endpoints; games held in an in-memory registry
  (`dict[str, Game]`); every move/decision logged to SQLite via `data/store.py`.
- **`llm/chat.py`** — OpenAI tool-calling loop (`gpt-4o-mini`). Tools: `get_state`,
  `get_legal_moves`, `move_knight`. The loop executes real engine moves and returns the
  final text + whether the board changed. Without `OPENAI_API_KEY` the endpoint returns
  a friendly "chat disabled" payload — the game is fully playable without it.

## Endpoints

| Method | Path                  | Purpose                                            |
|--------|-----------------------|----------------------------------------------------|
| POST   | `/game/new`           | Create game (mode, per-player engines, depth/time) |
| GET    | `/game/{id}`          | Full state incl. legal moves + last-move effects   |
| POST   | `/game/{id}/move`     | Human move (validates; 4xx on illegal)             |
| POST   | `/game/{id}/bot-move` | Current player's engine decides + metrics          |
| POST   | `/game/{id}/chat`     | LLM chat with tool calling                         |
| POST   | `/game/{id}/analyze`  | Run solver(s) on current board, compare metrics    |
| GET    | `/stats`              | Aggregated per-engine/per-algorithm metrics        |

## Frontend

React 18 + Vite, plain CSS (design tokens in `styles/tokens.css`), no UI framework.
`api.js` centralizes the base URL. Components: `Board`/`Cell` (CSS Grid, legal-move
highlights, erase animations), `HUD`, `NewGameModal`, `BotControls` (step/autoplay),
`ChatPanel`, `AnalysisPanel` (solver comparison table + bar charts, `/stats` view).

## Data

SQLite (stdlib `sqlite3`), file `backend/knight.sqlite` (gitignored). Tables:
`games` (id, mode, engines, started/finished, winner, final scores),
`moves` (game, ply, player, from, to, value, erased cell, engine, nodes, alpha cuts,
beta cuts, eval ms), `solver_runs` (game, algorithm, heuristic, target, solved, depth,
nodes generated/expanded, penetrance, peak memory, ms). `/stats` aggregates with SQL.
