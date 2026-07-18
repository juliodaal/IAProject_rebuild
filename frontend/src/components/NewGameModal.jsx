import { useState } from 'react'

const ENGINES = [
  { id: 'alphabeta', label: 'Alpha-Beta (Minimax) — adversarial' },
  { id: 'greedy', label: 'Greedy — highest cell now' },
  { id: 'astar', label: 'A* — informed path planner' },
  { id: 'idastar', label: 'IDA* — iterative deepening A*' },
  { id: 'rbfs', label: 'RBFS — recursive best-first' },
  { id: 'smastar', label: 'SMA* — memory-bounded A*' },
  { id: 'bfs', label: 'BFS — breadth-first planner' },
  { id: 'dfs', label: 'DFS — depth-first planner' },
]

export default function NewGameModal({ onStart, starting }) {
  const [mode, setMode] = useState('pvb')
  const [p1Engine, setP1Engine] = useState('alphabeta')
  const [p2Engine, setP2Engine] = useState('alphabeta')
  const [depth, setDepth] = useState(4)
  const [timeLimit, setTimeLimit] = useState(2000)

  const submit = (e) => {
    e.preventDefault()
    onStart({
      mode,
      p1_engine: mode === 'bvb' ? p1Engine : null,
      p2_engine: p2Engine,
      depth: Number(depth),
      time_limit_ms: Number(timeLimit),
    })
  }

  return (
    <div className="modal-backdrop">
      <form className="modal newgame" onSubmit={submit}>
        <h1 className="title-glitch" data-text="KNIGHT GAME">
          KNIGHT GAME
        </h1>
        <p className="newgame-sub">Jogo do Cavalo — neon remake of a Common Lisp AI project</p>

        <div className="field-group">
          <span className="field-label">GAME MODE</span>
          <div className="segmented">
            <button
              type="button"
              className={mode === 'pvb' ? 'seg-active' : ''}
              onClick={() => setMode('pvb')}
            >
              PLAYER vs BOT
            </button>
            <button
              type="button"
              className={mode === 'bvb' ? 'seg-active' : ''}
              onClick={() => setMode('bvb')}
            >
              BOT vs BOT
            </button>
          </div>
        </div>

        {mode === 'bvb' && (
          <div className="field-group">
            <label className="field-label" htmlFor="p1-engine">
              PLAYER 1 ENGINE <span className="tag-p1">CYAN</span>
            </label>
            <select id="p1-engine" value={p1Engine} onChange={(e) => setP1Engine(e.target.value)}>
              {ENGINES.map((eng) => (
                <option key={eng.id} value={eng.id}>
                  {eng.label}
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="field-group">
          <label className="field-label" htmlFor="p2-engine">
            PLAYER 2 ENGINE <span className="tag-p2">MAGENTA</span>
          </label>
          <select id="p2-engine" value={p2Engine} onChange={(e) => setP2Engine(e.target.value)}>
            {ENGINES.map((eng) => (
              <option key={eng.id} value={eng.id}>
                {eng.label}
              </option>
            ))}
          </select>
        </div>

        <div className="field-row">
          <div className="field-group">
            <label className="field-label" htmlFor="depth">
              SEARCH DEPTH: <span className="mono">{depth}</span>
            </label>
            <input
              id="depth"
              type="range"
              min="1"
              max="8"
              value={depth}
              onChange={(e) => setDepth(e.target.value)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="tl">
              TIME LIMIT: <span className="mono">{timeLimit}ms</span>
            </label>
            <input
              id="tl"
              type="range"
              min="500"
              max="5000"
              step="250"
              value={timeLimit}
              onChange={(e) => setTimeLimit(e.target.value)}
            />
          </div>
        </div>

        <button className="btn-primary" type="submit" disabled={starting}>
          {starting ? 'GENERATING BOARD…' : 'START GAME'}
        </button>
      </form>
    </div>
  )
}
