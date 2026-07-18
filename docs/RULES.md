# Knight Game — Ported Rule Set

Rules ported from the original Common Lisp project
([juliodaal/AIProject](https://github.com/juliodaal/AIProject)), verified against the
source files (`Projeto2/jogo.LISP`, `Projeto2/algoritmo.LISP`, `Projeto2/interact.LISP`,
`Projeto1/puzzle.LISP`, `Projeto1/procura.LISP`), not just the manuals. Where the manuals
and the code disagree, the discrepancy is documented below.

## Board

- 10×10 grid. At game start the numbers **0–99** are shuffled and placed one per cell
  (`lista-numeros` + `baralhar` + `tabuleiro-aleatorio`).
- Cell contents during play: a number `0–99`, `null` (erased/inaccessible, Lisp `NIL`),
  `-1` (player 1's knight) or `-2` (player 2's knight).
- Human-facing notation is chess-style: columns `A–J` (left→right), rows `1–10`
  (top→bottom), so `A1` is `[0,0]` and `J10` is `[9,9]`. The original console UI printed
  column letters A–J and row indices 0–9; we keep letters+1-based rows for familiarity.

## Movement

- The knight has the 8 standard L-shaped operators, in the original's order:
  `(+2,-1) (+2,+1) (+1,+2) (-1,+2) (-2,+1) (-2,-1) (-1,-2) (+1,-2)` (row, col).
- A destination is legal if it is on the board and holds a **number** — not erased
  (`null`) and not occupied by either knight (`obter-coordenadas-de-jogo`).

## First placement

- A player not yet on the board "moves" by choosing **any numeric cell on their home
  row**: row 0 for player 1 (`-1`), row 9 for player 2 (`-2`)
  (`obter-coordenadas-iniciais`). The chosen cell's value scores normally and the
  symmetric/doubles rule fires for it, exactly like a regular move.

## Scoring and cell erasure

Applying a move to `dest` (also `simular-jogada` order of operations):

1. The mover's score increases by the value of `dest`.
2. **Erase side-effect** (computed while `dest` still holds its value):
   - If `dest`'s value is a **double** (11, 22, …, 99): one *other* double still on the
     board is erased. A human player chooses which; bots erase the **highest-value**
     double remaining.
   - Otherwise (**symmetric rule**): the reverse-digit value is erased if present.
     `valor-simetrico` reverses digits, with `n < 10 → n*10`. Examples: 57 erases 75,
     30 erases 3, **5 erases 50**. (The rule is broader than the manual's
     "two distinct digits" phrasing — the code applies it to every non-double.)
   - If the counterpart doesn't exist (already erased/visited), nothing extra happens.
3. The mover's previous cell becomes `null` forever; the knight marker moves to `dest`.

## Turns, blocking and game end (Projeto2 / `interact.LISP` `jogar` loop)

- Players alternate, player 1 first (in Human-vs-Computer the human picks who plays
  first; Computer-vs-Computer always starts with player 1).
- A player whose turn arrives with **no legal move is blocked**: they pass, and the flag
  is permanent in the original (cells are only ever removed, so moves can never
  reappear). We replicate: once blocked, always skipped.
- The game ends when **both** players are blocked. Higher score wins; equal scores are
  a draw.

## Alpha-Beta bot (Projeto2 / `algoritmo.LISP`)

- Fixed-depth Minimax with Alpha-Beta pruning; original default depth **8**, with a
  wall-clock time limit chosen between **1000–5000 ms** and a ~50 ms safety margin
  (`tempo-limite - 50000` internal units).
- Node evaluation (exact original formula, `criar-no`):
  `v = 3*g + 5*(points_p1 - points_p2) + 2*(remaining numeric cells)` where `g` is the
  node depth and the last term is the **count** of cells still holding numbers
  (`obter-numero-casa-tabuleiro`), not their sum.
- Metrics recorded per decision: successor nodes generated, alpha cuts, beta cuts,
  elapsed time (the original logged these to `log.dat`; we log to SQLite).

### Original bugs — corrected in this port (documented deviations)

1. `sucessores` bound `pontos-j2` to `(no-pontos-acumulados-j1 no)` — player 2's score
   was read from player 1's accumulator during search. Ported correctly.
2. The bot always ran the root as MAX over `5*(p1 - p2)` even when playing as player 2,
   i.e. player 2's bot maximized its opponent's advantage. Our evaluation uses the
   **mover's perspective**: `5*(points_me - points_opponent)`.
3. Doubles erasure during human play let the *human* choose, but the computer chose a
   **random** double (`(random (length duplos-atuais))`), while the technical manual
   states "by default remove the highest value". We follow the manual: bots (and search
   simulations) deterministically erase the highest remaining double.
4. In `Projeto1/puzzle.LISP` the doubles candidate list did not exclude the landed cell
   itself; `Projeto2/jogo.LISP` did exclude it. We use the Projeto2 behaviour everywhere.

## Single-player puzzle (Projeto1) — used by the analysis mode

- One knight (`T` marker in Lisp). Start: choose a numeric cell on **row 0**; that
  value scores immediately and triggers the erase side-effect.
- Objective: reach an accumulated score `>=` a target (`valor-objetivo`).
- Successors apply the same movement + erase rules. For determinism inside the solvers,
  doubles are erased using the highest-value default (see deviation 3).
- Solvers ported: **BFS**, **DFS** (depth limit `d`, nodes deeper than `d` are pruned),
  **A\*** with two original heuristics:
  - `h1(x) = o(x) / m(x)` — points still needed divided by the mean value of remaining
    numeric cells;
  - `h2(x) = 0.5 * manhattan(knight, highest-value cell) + accumulated_points`
    (kept verbatim; note it is not admissible — part of the comparative story).
- Bonus algorithms the original manual listed but whose code was lost, reimplemented
  here: **IDA\*** (iterative-deepening f-thresholds, linear memory), **RBFS**
  (recursive best-first with f-limits, linear memory) and **SMA\*** (bounded open list;
  when full, drops the worst leaf and backs its f-value up to its parent).
- Metrics per run: nodes generated, nodes expanded, penetrance (`solution depth /
  nodes generated`), solution depth, effective branching factor, **peak memory** (max
  nodes held simultaneously — the metric where IDA*/RBFS/SMA* shine), wall time. The
  original implementations overflowed the stack on problems E–F; all ports here are
  iterative or depth-safe.
