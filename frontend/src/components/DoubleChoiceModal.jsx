// Shown when the human lands on a double (11..99) and must pick which other
// double gets erased from the board.
export default function DoubleChoiceModal({ move, choices, onChoose, onCancel }) {
  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="choose double to erase">
      <div className="modal double-modal">
        <h2>DOUBLE {move.value}!</h2>
        <p>
          Landing on <span className="mono gold">{move.notation}</span> erases another double.
          Choose which one:
        </p>
        <div className="double-options">
          {choices.map((v) => (
            <button key={v} type="button" className="double-chip" onClick={() => onChoose(v)}>
              {v}
            </button>
          ))}
        </div>
        <button type="button" className="btn-ghost" onClick={onCancel}>
          CANCEL MOVE
        </button>
      </div>
    </div>
  )
}
