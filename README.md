# ♞ Knight Game — Neon Remake

A full web remake of my university Artificial Intelligence project (Instituto Politécnico de
Setúbal): the **Jogo do Cavalo**, an adversarial board game solved with classic AI search
algorithms. The original was written in **Common Lisp** ([reference repo](https://github.com/juliodaal/AIProject));
this rebuild ports the engine and every algorithm to **Python**, wraps them in a FastAPI
backend, and adds a cyberpunk-styled **React** frontend with an **LLM game companion** that
plays moves from natural-language commands.

<!-- screenshot: docs/screenshot.png — capture the board mid-game with the analysis panel open -->

## Why this project

The point of the original coursework was learning the algorithms — uninformed and informed
search, then adversarial search. This remake keeps that spirit and pushes it further:

- **Port, don't reinvent**: game rules and heuristics are replicated from the original Lisp
  sources (documented, with the bugs I found, in [`docs/RULES.md`](docs/RULES.md)).
- **Why Python?** The algorithms were the interesting part of the Lisp project; porting them
  made me re-understand every one of them, and Python + FastAPI + React turns a console
  exercise into something you can actually play and measure.
- **Data angle**: every move and every solver run is logged to SQLite, so the app reproduces
  (live) the comparative-analysis tables from the original technical manuals.

## The game

10×10 board holding the shuffled numbers 0–99. Two knights move in standard chess L-jumps,
scoring the value of each cell they land on. Cells are destroyed as you leave them, plus:

- **Symmetric rule** — landing on a non-double number erases its digit-reversed twin
  (57 kills 75, 30 kills 3, 5 kills 50).
- **Doubles rule** — landing on 11…99 lets you erase any other double on the board.

A player without moves is blocked; when both are blocked, the highest score wins.

## Algorithms

| Algorithm | Type | Role |
|-----------|------|------|
| **Minimax + Alpha-Beta** | adversarial | The game bot. Original heuristic `v = 3·depth + 5·(my points − opp points) + 2·remaining cells`, configurable depth and time limit, instrumented (nodes, α/β cuts, time). |
| **BFS / DFS / A\*** | single-player search | The original Projeto1 solvers (A\* with both original heuristics `h1 = points-needed / avg-cell-value` and `h2 = 0.5·manhattan + accumulated`). |
| **IDA\* / RBFS / SMA\*** | memory-bounded search | The "bonus" algorithms of the original manual, rebuilt from scratch. The original recursive Lisp solvers stack-overflowed on hard problems — these solve them in linear/bounded memory. |
| **Greedy + solver-guided engines** | bot engines | Every search algorithm doubles as a selectable opponent: BFS/DFS/A\*/IDA\*/RBFS/SMA\* plan a scoring path each turn and play its first step (greedy fallback), so any pair of algorithms can be benchmarked head-to-head in Bot vs Bot with live decision telemetry. |

The **Analysis** tab runs all six solvers on the *current* board and compares nodes
generated/expanded, solution depth, penetrance, **peak memory** and time. The **Stats** tab
aggregates every logged game and benchmark from SQLite.

## Features

- 🎮 **Player vs Bot** and **Bot vs Bot** (step or auto-play), engine selectable per player
- 🟦 Legal-move highlighting, erase-animations for the symmetric/doubles rules
- 🤖 **AI chat companion** (OpenAI tool calling): *"move to G2"*, *"muévete a B3"*,
  *"which move is best?"* — it validates legality before acting and refuses illegal moves
- 📊 Live algorithm benchmarking + persistent stats (`/stats`)
- 🔌 Runs fully offline without an OpenAI key (chat panel disables itself gracefully)

## Quickstart

Requirements: **Node 20+** and **Python 3.12+** on PATH.

```bash
git clone <this-repo>
cd knight-game
npm run setup     # venv + pip install + npm install (both apps)
npm run dev       # first run: asks for your OpenAI API key (Enter to skip)
                  # then starts backend :8000 + frontend :5173
```

Open **http://localhost:5173**.

> **About the API key** — the console wizard lets you pick any OpenAI-compatible provider:
> OpenAI (`gpt-4o-mini`), Groq (free tier), OpenRouter or DeepSeek, plus a custom model name.
> The key is stored only in `backend/.env`, which is gitignored: everyone who clones the
> project uses their own key and pays their own usage. No key = no chat, everything else works.

## Architecture

```
frontend/  React 18 + Vite (plain CSS, no UI framework)
backend/   FastAPI
  app/engine/   pure game rules (board, knight ops, symmetric/doubles, turns)
  app/ai/       minimax.py (α-β) · search.py (6 solvers) · bots.py
  app/llm/      OpenAI tool-calling loop (get_state / get_legal_moves / move_knight)
  app/data/     SQLite logging + /stats aggregation
  app/api/      REST routes
```

More detail in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md); the ported rule set and the
deviations from the original Lisp (including two bugs found in the original bot) are in
[`docs/RULES.md`](docs/RULES.md).

### API surface

`POST /game/new` · `GET /game/{id}` · `POST /game/{id}/move` · `POST /game/{id}/bot-move` ·
`POST /game/{id}/chat` · `POST /game/{id}/analyze` · `GET /stats`

## Tests

```bash
cd backend && .venv/bin/python -m pytest tests/ -q     # 103 tests
```

Covers knight geometry, every scoring/erase rule, turn blocking, the α-β bot (legality,
known-position choices, time limits), all six solvers (correctness, budgets, the
linear-memory property of IDA*/RBFS, SMA*'s hard memory cap), every REST endpoint including
error codes, and the chat tool-loop against a mocked OpenAI client.

## Resolved versions

Python 3.12+ (tested on 3.14) · FastAPI 0.139 · Uvicorn 0.51 · Pydantic 2.13 ·
OpenAI SDK 1.109 · pytest 8.4 · Node 20+ (tested on 26) · Vite 6 · React 18.3 ·
concurrently 9.

## Credits

Original project: Julio Sousa — *Inteligência Artificial*, Licenciatura Engenharia
Informática, Instituto Politécnico de Setúbal. Projeto1 co-authored with Marco Ventura.
This repository is the solo web remake.
