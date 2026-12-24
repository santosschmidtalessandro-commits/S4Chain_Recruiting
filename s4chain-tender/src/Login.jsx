import { useState } from 'react'
import { signIn } from './api'

export default function Login({ notice, onSignedIn }) {
  const [error, setError] = useState(notice)
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setBusy(true)
    setError('')
    try {
      await signIn(form.get('username'), form.get('password'))
      onSignedIn()
    } catch (e) {
      setError(e.status === 401 ? 'Benutzername oder Passwort ist falsch.' : e.message)
      setBusy(false)
    }
  }

  return (
    <main>
      <form className="panel login" onSubmit={submit}>
        <div>
          <h1>◈ S4Chain</h1>
          <div className="muted">Bitte anmelden</div>
        </div>
        {error && <div className="message" role="alert">{error}</div>}
        <label>
          Benutzername
          <input name="username" autoComplete="username" autoCapitalize="none" required autoFocus />
        </label>
        <label>
          Passwort
          <input name="password" type="password" autoComplete="current-password" required />
        </label>
        <button className="action" disabled={busy}>Anmelden</button>
      </form>
    </main>
  )
}
