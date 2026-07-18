const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

async function request(path, options = {}) {
  const resp = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  const data = await resp.json().catch(() => ({}))
  if (!resp.ok) {
    const detail = data.detail || `HTTP ${resp.status}`
    const err = new Error(typeof detail === 'string' ? detail : JSON.stringify(detail))
    err.status = resp.status
    throw err
  }
  return data
}

export const api = {
  newGame: (body) => request('/game/new', { method: 'POST', body: JSON.stringify(body) }),
  getGame: (id) => request(`/game/${id}`),
  move: (id, to, eraseDouble = null) =>
    request(`/game/${id}/move`, {
      method: 'POST',
      body: JSON.stringify({ to, erase_double: eraseDouble }),
    }),
  botMove: (id) => request(`/game/${id}/bot-move`, { method: 'POST' }),
  analyze: (id, body) =>
    request(`/game/${id}/analyze`, { method: 'POST', body: JSON.stringify(body) }),
  chat: (id, message) =>
    request(`/game/${id}/chat`, { method: 'POST', body: JSON.stringify({ message }) }),
  stats: () => request('/stats'),
}
