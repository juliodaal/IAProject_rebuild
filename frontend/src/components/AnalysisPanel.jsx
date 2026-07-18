import { useState } from 'react'
import { api } from '../api.js'

const ALG_LABELS = {
  bfs: 'BFS',
  dfs: 'DFS',
  astar: 'A*',
  idastar: 'IDA*',
  rbfs: 'RBFS',
  smastar: 'SMA*',
}

function Bar({ value, max, color }) {
  const pct = max > 0 ? Math.max(2, (value / max) * 100) : 2
  return (
    <div className="bar-track">
      <div className={`bar-fill bar-${color}`} style={{ width: `${pct}%` }} />
    </div>
  )
}

function num(v) {
  if (v === null || v === undefined) return '—'
  return typeof v === 'number' && !Number.isInteger(v) ? v.toFixed(3) : String(v)
}

export default function AnalysisPanel({ gameId, placed }) {
  const [target, setTarget] = useState(100)
  const [heuristic, setHeuristic] = useState('h1')
  const [running, setRunning] = useState(false)
  const [results, setResults] = useState(null)
  const [error, setError] = useState(null)

  const run = async () => {
    setRunning(true)
    setError(null)
    try {
      const resp = await api.analyze(gameId, { algorithm: 'all', target: Number(target), heuristic })
      setResults(resp)
    } catch (err) {
      setError(err.message)
    } finally {
      setRunning(false)
    }
  }

  const rows = results?.results || []
  const maxGen = Math.max(...rows.map((r) => r.generated || 0), 1)
  const maxMem = Math.max(...rows.map((r) => r.peak_memory || 0), 1)
  const maxTime = Math.max(...rows.map((r) => r.time_ms || 0), 1)

  return (
    <div className="analysis">
      <p className="analysis-intro">
        Run the six search algorithms of the original project on the <em>current board</em> from the
        current player's position, and compare how they perform hunting the same target score.
      </p>
      <div className="analysis-controls">
        <label>
          TARGET
          <input
            type="number"
            min="10"
            max="4000"
            value={target}
            onChange={(e) => setTarget(e.target.value)}
          />
        </label>
        <label>
          HEURISTIC
          <select value={heuristic} onChange={(e) => setHeuristic(e.target.value)}>
            <option value="h1">h1 — points/avg</option>
            <option value="h2">h2 — manhattan</option>
          </select>
        </label>
        <button type="button" className="btn-primary btn-sm" onClick={run} disabled={running || !placed}>
          {running ? 'RUNNING…' : 'RUN ALL 6'}
        </button>
      </div>
      {!placed && <div className="analysis-hint">Place your knight first (make a move), then analyze.</div>}
      {error && <div className="analysis-error">{error}</div>}

      {rows.length > 0 && (
        <>
          <div className="analysis-meta mono">
            target {results.target} · player {results.player}
          </div>
          <div className="analysis-table-wrap">
            <table className="analysis-table">
              <thead>
                <tr>
                  <th>ALG</th>
                  <th>STATUS</th>
                  <th>NODES GEN</th>
                  <th>EXPANDED</th>
                  <th>DEPTH</th>
                  <th>PENETR.</th>
                  <th>PEAK MEM</th>
                  <th>TIME ms</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.algorithm} className={r.status !== 'solved' ? 'row-failed' : ''}>
                    <td className="mono alg-name">{ALG_LABELS[r.algorithm]}</td>
                    <td>
                      <span className={`status status-${r.status}`}>{r.status}</span>
                    </td>
                    <td className="mono">
                      {num(r.generated)}
                      <Bar value={r.generated || 0} max={maxGen} color="cyan" />
                    </td>
                    <td className="mono">{num(r.expanded)}</td>
                    <td className="mono">{r.status === 'solved' ? num(r.depth) : '—'}</td>
                    <td className="mono">{num(r.penetrance)}</td>
                    <td className="mono">
                      {num(r.peak_memory)}
                      <Bar value={r.peak_memory || 0} max={maxMem} color="magenta" />
                    </td>
                    <td className="mono">
                      {num(r.time_ms)}
                      <Bar value={r.time_ms || 0} max={maxTime} color="gold" />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="analysis-legend">
            <span className="legend-item"><i className="dot dot-cyan" /> nodes generated</span>
            <span className="legend-item"><i className="dot dot-magenta" /> peak memory</span>
            <span className="legend-item"><i className="dot dot-gold" /> time</span>
          </div>
          <p className="analysis-note">
            IDA*, RBFS and SMA* are the memory-bounded bonus algorithms of the original manual — watch
            the magenta bars: they hold far fewer nodes than A*/BFS on hard targets.
          </p>
        </>
      )}
    </div>
  )
}
