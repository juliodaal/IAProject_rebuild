import { useEffect, useRef, useState } from 'react'
import { api } from './api.js'
import Board from './components/Board.jsx'
import HUD from './components/HUD.jsx'
import NewGameModal from './components/NewGameModal.jsx'
import DoubleChoiceModal from './components/DoubleChoiceModal.jsx'
import ChatPanel from './components/ChatPanel.jsx'
import BotControls from './components/BotControls.jsx'
import AnalysisPanel from './components/AnalysisPanel.jsx'
import StatsPanel from './components/StatsPanel.jsx'
import TelemetryBar from './components/TelemetryBar.jsx'

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

export default function App() {
  const [view, setView] = useState(null)
  const [starting, setStarting] = useState(false)
  const [busy, setBusy] = useState(false)
  const [thinking, setThinking] = useState(false)
  const [doubleChoice, setDoubleChoice] = useState(null) // pending move on a double
  const [tab, setTab] = useState('chat')
  const [autoplay, setAutoplay] = useState(false)
  const [speed, setSpeed] = useState(600)
  const [toast, setToast] = useState(null)
  const [telemetry, setTelemetry] = useState({})
  const [lastConfig, setLastConfig] = useState(null)
  const botLoop = useRef(false)
  const autoplayRef = useRef(false)
  autoplayRef.current = autoplay

  const showError = (err) => {
    setToast(err.message)
    setTimeout(() => setToast(null), 4000)
  }

  const startGame = async (config) => {
    setStarting(true)
    try {
      setAutoplay(false)
      const state = await api.newGame(config)
      setLastConfig(config)
      setTelemetry({})
      setView(state)
      setTab('chat')
    } catch (err) {
      showError(err)
    } finally {
      setStarting(false)
    }
  }

  const noteTelemetry = (state) => {
    if (state.bot) {
      setTelemetry((t) => ({ ...t, [state.bot.player]: state.bot.metrics }))
    }
  }

  // Run bot moves until it is a human's turn again (handles blocked humans too).
  const runBotTurns = async (state) => {
    if (botLoop.current) return
    botLoop.current = true
    setThinking(true)
    try {
      let current = state
      while (current.current_is_bot && !current.finished) {
        await sleep(420) // let the previous move's animation land
        current = await api.botMove(current.game_id)
        noteTelemetry(current)
        setView(current)
        if (current.mode === 'bvb' && !autoplayRef.current) break
      }
    } catch (err) {
      if (err.status !== 409) showError(err)
    } finally {
      botLoop.current = false
      setThinking(false)
    }
  }

  const doMove = async (notation, eraseDouble = null) => {
    setBusy(true)
    try {
      const state = await api.move(view.game_id, notation, eraseDouble)
      setView(state)
      if (state.current_is_bot && !state.finished) runBotTurns(state)
    } catch (err) {
      showError(err)
    } finally {
      setBusy(false)
    }
  }

  const onCellClick = (move) => {
    if (move.is_double) {
      const choices = [...view.doubles_on_board]
      const landedIdx = choices.indexOf(move.value)
      if (landedIdx !== -1) choices.splice(landedIdx, 1)
      if (choices.length > 0) {
        setDoubleChoice({ move, choices })
        return
      }
    }
    doMove(move.notation)
  }

  // Bot-vs-bot autoplay loop.
  useEffect(() => {
    if (!autoplay || !view || view.finished) return
    let cancelled = false
    const tick = async () => {
      try {
        const state = await api.botMove(view.game_id)
        if (!cancelled) {
          noteTelemetry(state)
          setView(state)
        }
        if (state.finished) setAutoplay(false)
      } catch (err) {
        setAutoplay(false)
        if (err.status !== 409) showError(err)
      }
    }
    const t = setTimeout(tick, speed)
    return () => {
      cancelled = true
      clearTimeout(t)
    }
  }, [autoplay, view, speed])

  const onChatState = (state, { botFollows } = {}) => {
    setView(state)
    if (botFollows && state.current_is_bot && !state.finished) runBotTurns(state)
  }

  const isBvB = view?.mode === 'bvb'
  const humanTurn = view && !view.current_is_bot && !view.finished
  const currentMarker = view?.current === 1 ? -1 : -2
  const placed = view ? view.board.some((row) => row.includes(currentMarker)) : false

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="brand-glyph">♞</span>
          <h1 className="brand-title" data-text="KNIGHT GAME">KNIGHT GAME</h1>
          <span className="brand-sub">LISP → PYTHON REBUILD</span>
        </div>
        {view && (
          <div className="topbar-actions">
            {isBvB && (
              <BotControls
                autoplay={autoplay}
                onToggleAutoplay={() => setAutoplay((a) => !a)}
                onStep={() => runBotTurns(view)}
                canStep={!view.finished && !thinking && !autoplay}
                speed={speed}
                onSpeed={setSpeed}
              />
            )}
            <button type="button" className="btn-ghost btn-sm" onClick={() => setView(null)}>
              NEW GAME
            </button>
          </div>
        )}
      </header>

      {!view && <NewGameModal onStart={startGame} starting={starting} />}

      {view && (
        <main className="layout">
          <section className="board-side">
            <HUD
              view={view}
              thinking={thinking}
              onRematch={lastConfig ? () => startGame(lastConfig) : null}
            />
            <TelemetryBar view={view} telemetry={telemetry} />
            <Board view={view} onCellClick={onCellClick} busy={busy || thinking} />
          </section>
          <aside className="panel-side">
            <nav className="tabs" aria-label="side panels">
              {['chat', 'analysis', 'stats'].map((t) => (
                <button
                  key={t}
                  type="button"
                  className={tab === t ? 'tab tab-active' : 'tab'}
                  onClick={() => setTab(t)}
                >
                  {t.toUpperCase()}
                </button>
              ))}
            </nav>
            <div className="panel-body">
              {tab === 'chat' && (
                <ChatPanel gameId={view.game_id} onStateUpdate={onChatState} humanTurn={humanTurn} />
              )}
              {tab === 'analysis' && <AnalysisPanel gameId={view.game_id} placed={placed} />}
              {tab === 'stats' && <StatsPanel />}
            </div>
          </aside>
        </main>
      )}

      {doubleChoice && (
        <DoubleChoiceModal
          move={doubleChoice.move}
          choices={doubleChoice.choices}
          onChoose={(v) => {
            setDoubleChoice(null)
            doMove(doubleChoice.move.notation, v)
          }}
          onCancel={() => setDoubleChoice(null)}
        />
      )}

      {toast && <div className="toast" role="alert">{toast}</div>}
    </div>
  )
}
