# CLAUDE.md — Knight Game (Jogo do Cavalo) Web Remake

## 0. FIRST: Learn the original project

Before writing any code, fetch and study the original university project:

**Reference repository: https://github.com/juliodaal/AIProject**

Read ALL of these files (they define the game rules and algorithms you must replicate):
- `README.md` — full technical manuals for both sub-projects
- `Projeto1/ManualTecnico.md` and `Projeto1/*.LISP` — single-player mode: BFS, DFS, A* search over the board
- `Projeto2/ManualTecnico.md` and `Projeto2/*.LISP` — adversarial mode: Minimax with Alpha-Beta pruning

The original is written in Common Lisp. Your job is to **port the game engine and algorithms to Python**, expose them via a FastAPI backend, and build a web frontend. Do not invent rules — replicate the ones in the manuals exactly.

## 1. Game rules (summary — verify against the manuals)

- Board: **10×10**, cells hold unique numeric values (0–99). Board is randomly shuffled at game start.
- Piece: chess **knight** (8 L-shaped move operators). A knight may only move to a cell that still holds a value (not visited/erased, not occupied).
- **Scoring:** landing on a cell adds its value to the player's accumulated score. When the knight leaves a cell, that cell becomes NIL (inaccessible forever).
- **Symmetric rule:** landing on a two-distinct-digit number (e.g. 57) erases its symmetric (75) from the board.
- **Doubles rule:** landing on a double (e.g. 66) erases one other double from the board — the player chooses which (bot default: erase the highest-value double).
- **Two-player mode (Projeto2):** player 1 = `-1`, player 2 = `-2` on the board. Players alternate turns. A player with no legal moves passes; game ends when neither can move. Highest score wins.
- **First move:** player 1 chooses a starting cell on row 0 (their edge); player 2 on row 9. Verify exact start rules in the manual.

## 2. What we are building

A web remake of Projeto2 (the adversarial game) with:

1. **Visual board** (frontend): 10×10 grid, knight pieces, live scores, cell values, and — on the human's turn — **highlighted/dimmed legal destination cells**.
2. **Game modes:** `Player vs Bot` and `Bot vs Bot` (selectable at game start).
3. **Bot engine:** Minimax with Alpha-Beta pruning ported from `Projeto2/algoritmo.LISP`, using the original weighted heuristic: `v = 3*depth + 5*(points_p1 - points_p2) + 2*(remaining_cells)`. Configurable depth/time limit.
4. **AI chat panel** (right side): the human talks to an LLM in natural language ("move to G2", "muévete a la casilla 84", "which move is best?"). The LLM interprets the message and executes moves via **tool calling** against the backend. Chat also answers questions about the game state.
5. **Data layer:** every game is logged (moves, scores, algorithm metrics: nodes generated, alpha/beta cuts, evaluation time) to SQLite. A `/stats` endpoint + simple stats view reproduces the "Análise Comparativa" tables of the original manuals (this is the data-analysis angle of the project).
6. **Algorithm comparison (core feature, user decision):** the Projeto1 solvers plus the manual's bonus trio — BFS, DFS, A* (h1/h2), IDA*, RBFS, SMA* — run on the current board via `POST /game/{id}/analyze` and are compared side by side (nodes generated/expanded, depth, penetrance, peak memory, time). Bot engines are also selectable per player (alphabeta / greedy / and all six solvers as path-planning engines) for Bot-vs-Bot benchmarking, with live decision telemetry (nodes, time, memory) on screen.

## 3. Architecture

Monorepo, two clearly separated apps that talk over HTTP:

```
knight-game/
├── CLAUDE.md
├── README.md
├── package.json          # root: orchestration scripts only
├── .gitignore            # MUST include backend/.env, __pycache__, node_modules, *.sqlite
├── frontend/             # React 18 + Vite (per user decision; no UI framework, plain CSS)
│   ├── index.html
│   ├── vite.config.js
│   └── src/              # App.jsx, api.js, components/, styles/
└── backend/              # Python + FastAPI
    ├── requirements.txt
    ├── .env.example      # OPENAI_API_KEY=  (the real .env is NEVER committed)
    ├── app/
    │   ├── main.py       # FastAPI app + CORS + static config
    │   ├── engine/       # board.py, rules.py, game.py  (pure logic, no I/O)
    │   ├── ai/           # minimax.py (alpha-beta), search.py (bfs/dfs/astar)
    │   ├── llm/          # chat.py — OpenAI client + tool-calling loop
    │   ├── data/         # store.py — SQLite logging + stats queries
    │   └── api/          # routes.py — REST endpoints
    └── tests/            # pytest — engine, rules, minimax, api
```

### Backend (Python 3.12, FastAPI)

Endpoints (all JSON):
- `POST /game/new` — body: `{mode: "pvb"|"bvb", depth?, time_limit_ms?}` → new game id + initial board
- `GET  /game/{id}` — full state: board, scores, turn, legal_moves, status
- `POST /game/{id}/move` — body: `{to: [row, col]}` → validates, applies rules (symmetric/doubles), returns new state
- `POST /game/{id}/bot-move` — triggers the Alpha-Beta bot for the current player → move + metrics
- `POST /game/{id}/chat` — body: `{message}` → LLM response; the LLM has tools: `get_state`, `get_legal_moves`, `move_knight(to)`; when it calls `move_knight` the backend executes the real move and returns the updated state in the chat response
- `GET  /stats` — aggregated game/algorithm metrics from SQLite

Engine rules:
- The engine (`engine/`) is **pure and framework-free**: functions take state, return new state. No FastAPI imports, no globals. This is what makes it testable.
- Cell notation for humans: chess-style `A1..J10` (column letter + row number). Provide `notation.py` helpers to convert both ways. The chat and UI use notation; the engine uses `[row, col]`.

### LLM chat (tool calling)

- Provider: OpenAI, model `gpt-4o-mini` (cheapest capable option; make the model name a single constant so it can be swapped).
- Implement a standard tool-calling loop: send user message + game context → if the model returns tool calls, execute them against the engine, feed results back, repeat until a final text answer.
- System prompt: the assistant is a game companion; it may only act through the provided tools; on the human's turn it may execute a move ONLY when the user clearly requests one; it must refuse moves that are not in `legal_moves`.
- The API key comes ONLY from `backend/.env` (`OPENAI_API_KEY`). Never hardcode it, never log it, never commit it.

### Frontend (React + Vite)

- React 18 + Vite, plain CSS with design tokens (cyberpunk neon theme: Orbitron/Rajdhani/JetBrains Mono, cyan = P1, magenta = P2). No UI framework, no CSS framework.
- Layout: board left (~65%), tabbed panel right (~35%: Chat / Analysis / Stats). Responsive enough for a laptop screen; mobile is out of scope.
- Board renders from `GET /game/{id}` state. On the human's turn, fetch `legal_moves` and visually highlight those cells (e.g. brighter/outlined) while dimming the rest; clicking a highlighted cell also performs the move (chat is an alternative input, not the only one).
- Show: both scores, whose turn it is, last move, and erased-cell animations for the symmetric/doubles rules (simple CSS transitions are fine).
- Chat panel: message list + input. Messages go to `POST /game/{id}/chat`. When the LLM executes a move, the board refreshes.
- In Bot vs Bot mode: a "step" and "auto-play" control; poll `bot-move` per turn and animate.
- No build step. Plain ES modules served statically. `api.js` centralizes the backend base URL.

## 4. One-command run + first-run API key setup

Root `package.json` scripts (use `concurrently` as the only root dependency):

- `npm run setup` — creates Python venv, installs `backend/requirements.txt`, checks Node version.
- `npm run dev` — runs a small bootstrap script that:
  1. If `backend/.env` is missing or has no `OPENAI_API_KEY`: prompts in the console → *"Paste your OpenAI API key (it will be saved to backend/.env, which is gitignored):"* → writes the file.
  2. Starts backend (`uvicorn app.main:app --port 8000`) and frontend (static server on port 5173) with `concurrently`.
  3. Prints: `➜ Open http://localhost:5173`
- The chat feature degrades gracefully: if no API key is provided (user presses Enter), the game still runs fully via clicks; the chat panel shows "AI chat disabled — no API key".

## 5. Technology versions (pin these)

- Python 3.12+ · fastapi 0.1xx · uvicorn · openai 1.x · pydantic 2.x · pytest 8.x
- Node 20+ · concurrently 9.x
- Frontend: React 18.3 + Vite 6 (user decision — supersedes the original vanilla-JS plan). CSS Grid for the board.
- SQLite via Python stdlib `sqlite3` (no ORM — keep it simple).

Before installing anything, verify version compatibility. Record final resolved versions in the README.

## 6. Execution plan — PHASES (execute one phase at a time, wait for approval between phases)

**Phase 0 — Study & blueprint.** Fetch the reference repo, read both manuals, write `docs/RULES.md` (the ported rule set in your own words, with the ambiguities you found and how you resolved them) and `docs/ARCHITECTURE.md`. *Test: none (docs). Human reviews rules before any code.*

**Phase 1 — Engine.** `board.py`, `rules.py`, `game.py`: board generation, notation, legal move calculation, move application with symmetric/doubles rules, turn passing, game-over detection. *Tests: pytest for every rule — knight geometry, symmetric erase, double erase, blocked cells, pass logic, scoring.*

**Phase 2 — Bot.** Port Alpha-Beta with the original heuristic and time limit; instrument metrics (nodes, cuts, time). *Tests: bot always returns a legal move; known small-board positions produce the expected best move; respects time limit.*

**Phase 3 — API + data.** FastAPI routes, in-memory game registry, SQLite logging, `/stats`. *Tests: httpx/pytest API tests for every endpoint, including invalid moves → 4xx.*

**Phase 4 — Frontend.** Board, highlights, scores, mode selection, click-to-move, bot-vs-bot autoplay. *Test: manual checklist in `docs/QA.md` (rendered board matches API state, highlights match legal_moves, full game playable by clicks).*

**Phase 5 — Chat/LLM.** Tool-calling loop, chat UI, graceful no-key mode. *Tests: mocked-OpenAI unit tests for the tool loop; manual: "move to G2" in Spanish and English executes the correct move; illegal requests are refused.*

**Phase 6 — Polish + optional solvers.** One-command bootstrap, README with GIF/screenshot, stats view; optionally expose BFS/DFS/A* analysis mode. *Test: clean-clone test — `git clone && npm run setup && npm run dev` works on a machine with only Node+Python.*

**End of every phase:** report status — done items, remaining items, issues found, and any direction changes — then STOP and wait for approval.

## 7. Git & security rules (non-negotiable)

- Julio is the **sole author** of all commits. No AI co-author trailers, no `Co-Authored-By`, no AI mentions in commit messages.
- Work only on feature branches (`feat/engine`, `feat/bot`, ...). **Never commit or push to `main`/`master` without explicit prior authorization.** Julio provides the origin.
- Before every commit/push: run the test suite, and verify no secrets are staged (`git diff --cached` must contain no keys; `.env` must be ignored).
- This repository will be **public** (portfolio piece): no keys, no tokens, no personal data beyond what's in the README credits, `.env.example` only.
- Commit style: small, conventional (`feat:`, `fix:`, `test:`, `docs:`), one logical change each.

## 8. Definition of done (v1)

`git clone` → `npm run setup` → `npm run dev` → paste key (or skip) → open the link → choose Player vs Bot → see the board with highlighted legal cells → play a full game via clicks AND via chat commands ("muévete a G2") → scores update with symmetric/doubles rules applied → Bot vs Bot autoplay works → `/stats` shows algorithm metrics. All pytest suites green.
