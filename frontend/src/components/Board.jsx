import KnightIcon from './KnightIcon.jsx'

const COLS = 'ABCDEFGHIJ'.split('')

export default function Board({ view, onCellClick, busy }) {
  const legal = new Map(view.legal_moves.map((m) => [`${m.pos[0]},${m.pos[1]}`, m]))
  const humanTurn = !view.current_is_bot && !view.finished
  const last = view.last_move

  return (
    <div className="board-wrap">
      <div className="board-cols" aria-hidden="true">
        <span />
        {COLS.map((c) => (
          <span key={c}>{c}</span>
        ))}
      </div>
      <div className="board-body">
        <div className="board-rows" aria-hidden="true">
          {Array.from({ length: 10 }, (_, r) => (
            <span key={r}>{r + 1}</span>
          ))}
        </div>
        <div className="board" role="grid" aria-label="game board">
          {view.board.map((row, r) =>
            row.map((value, c) => {
              const key = `${r},${c}`
              const move = legal.get(key)
              const isLegal = Boolean(move)
              const clickable = humanTurn && isLegal && !busy
              const isP1 = value === -1
              const isP2 = value === -2
              const isDead = value === null
              const justErased =
                last && last.erased && last.erased[0] === r && last.erased[1] === c
              const justLanded = last && last.to[0] === r && last.to[1] === c
              const classes = [
                'cell',
                isDead && 'cell-dead',
                isP1 && 'cell-p1',
                isP2 && 'cell-p2',
                isLegal && 'cell-legal',
                humanTurn && !isLegal && !isP1 && !isP2 && 'cell-dimmed',
                move?.is_double && 'cell-double-target',
                justErased && 'cell-just-erased',
                justLanded && 'cell-just-landed',
              ]
                .filter(Boolean)
                .join(' ')
              return (
                <button
                  key={key}
                  type="button"
                  className={classes}
                  disabled={!clickable}
                  onClick={() => clickable && onCellClick(move)}
                  aria-label={`${COLS[c]}${r + 1}${value !== null && value >= 0 ? `, value ${value}` : ''}${isLegal ? ', legal move' : ''}`}
                >
                  {isP1 || isP2 ? (
                    <span className="knight">
                      <KnightIcon />
                    </span>
                  ) : value !== null ? (
                    <span className="cell-value">{value}</span>
                  ) : null}
                </button>
              )
            }),
          )}
        </div>
      </div>
    </div>
  )
}
