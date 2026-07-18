import { useEffect, useState } from 'react'
import { api } from '../api.js'

function num(v, digits = 1) {
  if (v === null || v === undefined) return '—'
  return typeof v === 'number' ? Number(v.toFixed(digits)).toLocaleString() : String(v)
}

export default function StatsPanel() {
  const [stats, setStats] = useState(null)
  const [error, setError] = useState(null)

  const refresh = () => {
    api.stats().then(setStats).catch((e) => setError(e.message))
  }
  useEffect(refresh, [])

  if (error) return <div className="analysis-error">{error}</div>
  if (!stats) return <div className="stats-loading">loading…</div>

  return (
    <div className="stats">
      <div className="stats-head">
        <div className="stats-kpis">
          <div className="kpi">
            <span className="kpi-value">{stats.games.total}</span>
            <span className="kpi-label">GAMES</span>
          </div>
          <div className="kpi">
            <span className="kpi-value">{stats.games.finished}</span>
            <span className="kpi-label">FINISHED</span>
          </div>
        </div>
        <button type="button" className="btn-ghost btn-sm" onClick={refresh}>
          REFRESH
        </button>
      </div>

      <h3>BOT ENGINES — per move</h3>
      <div className="analysis-table-wrap">
        <table className="analysis-table">
          <thead>
            <tr>
              <th>ENGINE</th>
              <th>MOVES</th>
              <th>WINS</th>
              <th>AVG NODES</th>
              <th>AVG CUTS α/β</th>
              <th>AVG ms</th>
            </tr>
          </thead>
          <tbody>
            {stats.engines.length === 0 && (
              <tr><td colSpan="6" className="empty-row">no bot moves logged yet</td></tr>
            )}
            {stats.engines.map((e) => (
              <tr key={e.engine}>
                <td className="mono alg-name">{e.engine}</td>
                <td className="mono">{e.moves}</td>
                <td className="mono">{e.wins}</td>
                <td className="mono">{num(e.avg_nodes)}</td>
                <td className="mono">
                  {num(e.avg_cuts_max)} / {num(e.avg_cuts_min)}
                </td>
                <td className="mono">{num(e.avg_time_ms)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3>SEARCH ALGORITHMS — benchmark history</h3>
      <div className="analysis-table-wrap">
        <table className="analysis-table">
          <thead>
            <tr>
              <th>ALG</th>
              <th>H</th>
              <th>RUNS</th>
              <th>SOLVED</th>
              <th>AVG GEN</th>
              <th>AVG DEPTH</th>
              <th>AVG MEM</th>
              <th>AVG ms</th>
            </tr>
          </thead>
          <tbody>
            {stats.solvers.length === 0 && (
              <tr><td colSpan="8" className="empty-row">run an analysis to populate this table</td></tr>
            )}
            {stats.solvers.map((s, i) => (
              <tr key={i}>
                <td className="mono alg-name">{s.algorithm}</td>
                <td className="mono">{s.heuristic || '—'}</td>
                <td className="mono">{s.runs}</td>
                <td className="mono">{s.solved}/{s.runs}</td>
                <td className="mono">{num(s.avg_generated)}</td>
                <td className="mono">{num(s.avg_depth)}</td>
                <td className="mono">{num(s.avg_peak_memory)}</td>
                <td className="mono">{num(s.avg_time_ms)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="analysis-note">
        This view reproduces the "Análise Comparativa" tables of the original technical manuals,
        fed live from every game and benchmark stored in SQLite.
      </p>
    </div>
  )
}
