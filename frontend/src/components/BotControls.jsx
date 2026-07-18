export default function BotControls({ autoplay, onToggleAutoplay, onStep, canStep, speed, onSpeed }) {
  return (
    <div className="bot-controls">
      <button type="button" className="btn-ghost btn-sm" onClick={onStep} disabled={!canStep}>
        STEP ▸
      </button>
      <button
        type="button"
        className={`btn-primary btn-sm ${autoplay ? 'btn-live' : ''}`}
        onClick={onToggleAutoplay}
        disabled={!canStep && !autoplay}
      >
        {autoplay ? '■ PAUSE' : '▶ AUTO-PLAY'}
      </button>
      <label className="speed-label">
        SPEED
        <select value={speed} onChange={(e) => onSpeed(Number(e.target.value))}>
          <option value={1200}>SLOW</option>
          <option value={600}>NORMAL</option>
          <option value={150}>FAST</option>
        </select>
      </label>
    </div>
  )
}
