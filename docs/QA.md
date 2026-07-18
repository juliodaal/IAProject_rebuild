# Manual QA checklist — frontend

Run `npm run dev` and open http://localhost:5173.

## New game
- [ ] New-game modal shows on load: mode toggle, engine selects, depth + time sliders.
- [ ] BOT vs BOT reveals the Player 1 engine select (cyan tag); PLAYER vs BOT hides it.
- [ ] START GAME renders a 10×10 board with values 0–99, A–J column and 1–10 row labels.

## Player vs Bot
- [ ] At start, exactly the 10 cells of row 1 (top) are highlighted (cyan glow); the rest are dimmed.
- [ ] Highlighted cells match `legal_moves` from `GET /game/{id}` (spot-check in devtools).
- [ ] Clicking a highlighted cell moves the knight (cyan), score updates, HUD shows the move.
- [ ] The bot answers automatically after ~0.4s; magenta knight appears; HUD shows THINKING… meanwhile.
- [ ] Landing on a non-double value whose reverse is on the board triggers the gold/red glitch
      animation on the erased cell, and HUD shows "erased N".
- [ ] Landing on a double (11..99) with other doubles present opens the gold choice modal;
      choosing erases exactly that double; CANCEL MOVE aborts.
- [ ] Illegal cells are not clickable; keyboard Tab reaches only legal cells.
- [ ] When a player has no moves their HUD card shows BLOCKED and dims.
- [ ] Game end shows PLAYER N WINS / DRAW banner; no further clicks accepted.

## Bot vs Bot
- [ ] STEP plays exactly one bot move.
- [ ] AUTO-PLAY runs the full game; PAUSE stops it; SPEED changes the pace.
- [ ] Autoplay stops automatically at game end.

## Chat panel
- [ ] Without API key: first message returns the "AI CHAT OFFLINE" banner; game still playable.
- [ ] With API key: "move to G2" (when legal) executes the move and the board refreshes.
- [ ] "muévete a <celda legal>" in Spanish works the same.
- [ ] Asking to move to an illegal cell is refused with the legal options.
- [ ] Questions ("who is winning?") answer without moving.

## Analysis tab
- [ ] Before placing the knight: hint shown, RUN disabled.
- [ ] RUN ALL 6 returns a row per algorithm with status/nodes/depth/memory/time and bars.
- [ ] Failed runs (status limit/exhausted) render dimmed, not broken.

## Stats tab
- [ ] KPIs and both tables populate after playing moves and running analyses; REFRESH updates.

## General
- [ ] No horizontal scroll at 1440, 1024 and 768 px wide.
- [ ] `prefers-reduced-motion: reduce` disables glow/glitch animations.
- [ ] Errors (backend down) surface as the red toast, not a white screen.
