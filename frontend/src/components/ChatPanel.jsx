import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'

export default function ChatPanel({ gameId, onStateUpdate, humanTurn }) {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'I am your game companion. Ask about the game or command me: "move to G2", "muévete a B3", "which move is best?"',
    },
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [disabled, setDisabled] = useState(false)
  const listRef = useRef(null)

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages])

  const send = async (e) => {
    e.preventDefault()
    const text = input.trim()
    if (!text || sending) return
    setInput('')
    setMessages((m) => [...m, { role: 'user', text }])
    setSending(true)
    try {
      const resp = await api.chat(gameId, text)
      setMessages((m) => [...m, { role: 'assistant', text: resp.reply, moved: resp.moved }])
      if (resp.disabled) setDisabled(true)
      if (resp.state) onStateUpdate(resp.state, { botFollows: resp.moved })
    } catch (err) {
      setMessages((m) => [...m, { role: 'assistant', text: `Error: ${err.message}`, error: true }])
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="chat">
      {disabled && (
        <div className="chat-disabled-banner">
          AI CHAT OFFLINE — no OpenAI API key. The board is fully playable by clicks.
        </div>
      )}
      <div className="chat-list" ref={listRef}>
        {messages.map((m, i) => (
          <div
            key={i}
            className={`chat-msg ${m.role === 'user' ? 'chat-user' : 'chat-bot'} ${m.error ? 'chat-error' : ''}`}
          >
            {m.text}
            {m.moved && <span className="chat-moved-tag">MOVE EXECUTED</span>}
          </div>
        ))}
        {sending && <div className="chat-msg chat-bot chat-typing">…</div>}
      </div>
      <form className="chat-input-row" onSubmit={send}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={humanTurn ? 'move to G2 · muévete a B3 · best move?' : 'ask me anything about the game…'}
          aria-label="chat message"
          disabled={sending}
        />
        <button type="submit" className="btn-primary btn-sm" disabled={sending || !input.trim()}>
          SEND
        </button>
      </form>
    </div>
  )
}
