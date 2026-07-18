// Live decision telemetry: how fast each bot engine thinks, always on screen.
export default function TelemetryBar({ view, telemetry }) {
  const bots = [1, 2].filter((p) => view.engines[String(p)])
  if (bots.length === 0) return null

  const fmt = (v) => (v === null || v === undefined ? '—' : Number(v).toLocaleString())

  return (
    <div className="telemetry">
      {bots.map((p) => {
        const m = telemetry[p]
        const engine = view.engines[String(p)]
        return (
          <div key={p} className={`tele-card ${p === 1 ? 'tele-p1' : 'tele-p2'}`}>
            <span className="tele-engine">
              P{p} · {engine.toUpperCase()}
            </span>
            {m ? (
              <span className="tele-stats mono">
                <span title="decision time">⏱ {fmt(m.time_ms)} ms</span>
                <span title="nodes generated">nodes {fmt(m.nodes)}</span>
                {m.cuts_max !== undefined && (
                  <span title="alpha/beta cuts">cuts {fmt(m.cuts_max)}/{fmt(m.cuts_min)}</span>
                )}
                {m.peak_memory !== undefined && (
                  <span title="peak memory (nodes held)">mem {fmt(m.peak_memory)}</span>
                )}
                {m.planned !== undefined && (
                  <span className={m.planned ? 'tele-ok' : 'tele-warn'}>
                    {m.planned ? 'planned' : 'fallback'}
                  </span>
                )}
              </span>
            ) : (
              <span className="tele-stats mono tele-idle">waiting for first decision…</span>
            )}
          </div>
        )
      })}
    </div>
  )
}
