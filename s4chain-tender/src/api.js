// All calls to the backend. Vite forwards /api to http://127.0.0.1:8000 (see vite.config.js).
const BASE = '/api/v1'
const TOKEN_KEY = 's4chain-token'
const PAGE_SIZE = 200

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

// The token is kept until the browser tab is closed.
export const isSignedIn = () => Boolean(sessionStorage.getItem(TOKEN_KEY))
export const signOut = () => sessionStorage.removeItem(TOKEN_KEY)

async function request(path, options = {}) {
  const token = sessionStorage.getItem(TOKEN_KEY)
  const headers = { ...options.headers }
  if (token) headers.Authorization = `Bearer ${token}`

  let response
  try {
    response = await fetch(BASE + path, { ...options, headers })
  } catch {
    throw new ApiError(0, 'Keine Verbindung zum Server.')
  }
  const body = await response.json().catch(() => null)
  if (response.ok && body !== null) return body

  // Without a JSON answer, the error comes from the Vite proxy: the backend is not running.
  if (body === null) throw new ApiError(0, 'Das Backend antwortet nicht. Läuft run.py im Ordner backend?')
  const detail = typeof body.detail === 'string' ? body.detail : 'Ungültige Eingabe.'
  throw new ApiError(response.status, detail)
}

export async function signIn(username, password) {
  signOut()
  const token = await request('/auth/token', {
    method: 'POST',
    body: new URLSearchParams({ username, password }),
  })
  sessionStorage.setItem(TOKEN_KEY, token.accessToken)
}

export const getUser = () => request('/auth/me')

export async function getTenders() {
  const tenders = []
  for (;;) {
    const page = await request(`/tenders?limit=${PAGE_SIZE}&offset=${tenders.length}`)
    tenders.push(...page.items)
    if (page.items.length === 0 || tenders.length >= page.total) return tenders
  }
}

// Sends the loaded version, so the backend refuses the change (409) if someone else was faster.
export const saveAssessment = (tender, changes) =>
  request(`/tenders/${encodeURIComponent(tender.id)}/assessment`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...changes, version: tender.assessment.version }),
  })
