import { useState } from 'react'

const FIELDS = {
  owner: ['Zuständig', 300],
  nextAction: ['Nächster Schritt', 5000],
}

export default function NextStepForm({ tender, saving, onSave }) {
  // Only fields being edited: { owner: { text, before } }. The list refreshes in the background, so typed text
  // is kept here, and `before` shows whether someone else has changed the field since the typing started.
  const [drafts, setDrafts] = useState({})
  const saved = tender.assessment
  const changed = Object.keys(drafts).filter((key) => drafts[key].text !== saved[key])

  const edit = (key, text) =>
    setDrafts((all) => ({ ...all, [key]: { text, before: all[key]?.before ?? saved[key] } }))

  async function submit(event) {
    event.preventDefault()
    const ok = await onSave(tender, Object.fromEntries(changed.map((key) => [key, drafts[key].text])))
    if (ok) setDrafts({})
  }

  return (
    <form className="next-step" onSubmit={submit}>
      {Object.entries(FIELDS).map(([key, [label, maxLength]]) => (
        <label key={key}>
          {label}
          <input
            name={key}
            maxLength={maxLength}
            value={drafts[key]?.text ?? saved[key]}
            readOnly={saving}
            onChange={(e) => edit(key, e.target.value)}
          />
          {changed.includes(key) && drafts[key].before !== saved[key] && (
            <span className="warning" role="alert">
              Inzwischen von jemand anderem geändert: „{saved[key] || 'leer'}“. Speichern überschreibt das.
            </span>
          )}
        </label>
      ))}
      <button className="action" disabled={saving || changed.length === 0}>Speichern</button>
    </form>
  )
}
