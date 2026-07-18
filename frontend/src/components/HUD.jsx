export default function HUD({ view, thinking, onRematch }) {
  const { scores, current, finished, winner, last_move: last, engines, blocked } = view

  const playerLabel = (p) =>
    engines[String(p)] ? `BOT · ${engines[String(p)]}` : 'HUMAN'

  return (
    <div className="hud">
      {[1, 2].map((p) => (
        <div
          key={p}
          className={[
            'hud-player',
            p === 1 ? 'hud-p1' : 'hud-p2',
            !finished && current === p && 'hud-active',
            blocked[String(p)] && 'hud-blocked',
          ]
            .filter(Boolean)
            .join(' ')}
        >
          <div className="hud-name">
            P{p} <span className="hud-engine">{playerLabel(p)}</span>
          </div>
          <div className="hud-score">{scores[String(p)]}</div>
          <div className="hud-status">
            {blocked[String(p)]
              ? 'BLOCKED'
              : !finished && current === p
                ? thinking && engines[String(p)]
                  ? 'THINKING…'
                  : 'TO MOVE'
                : ' '}
          </div>
        </div>
      ))}
      <div className="hud-center">
        {finished ? (
          <div className="hud-finished">
            <div className={`hud-result ${winner === 1 ? 'hud-res-p1' : winner === 2 ? 'hud-res-p2' : ''}`}>
              {winner ? `PLAYER ${winner} WINS` : 'DRAW'}
            </div>
            {onRematch && (
              <button type="button" className="btn-primary btn-sm" onClick={onRematch}>
                ↻ REMATCH
              </button>
            )}
          </div>
        ) : last ? (
          <div className="hud-last">
            <span className="hud-last-label">LAST</span> P{last.player} → {last.notation} (+{last.gained})
            {last.erased_value !== null && last.erased_value !== undefined && (
              <span className="hud-erased"> · erased {last.erased_value}</span>
            )}
          </div>
        ) : (
          <div className="hud-last">
            <span className="hud-last-label">START</span> pick a cell on your home row
          </div>
        )}
      </div>
    </div>
  )
}
