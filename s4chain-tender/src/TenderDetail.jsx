import { CRITERIA, formatDeadline, MODULES, rating, STATUS } from './labels'
import NextStepForm from './NextStepForm'

const ACTIONS = { Qualified: 'Interessant', 'No bid': 'Ablehnen' }

export default function TenderDetail({ tender, saving, onSave, onClose }) {
  const { assessment, score } = tender
  const modules = [...new Set([...MODULES, ...assessment.sapModules])]

  const toggleModule = (name) =>
    onSave(tender, {
      sapModules: assessment.sapModules.includes(name)
        ? assessment.sapModules.filter((m) => m !== name)
        : [...assessment.sapModules, name],
    })

  return (
    <div className="detail">
      <strong>{tender.title}</strong>
      <p className="muted">
        {tender.buyer} · Frist: {formatDeadline(tender.deadline)} · Status: {STATUS[assessment.status]}
        {tender.url && (
          <>
            {' · '}
            <a href={tender.url} target="_blank" rel="noreferrer">Originalbekanntmachung</a>
          </>
        )}
      </p>
      {tender.description && <p className="description">{tender.description}</p>}
      {score.label === 'No bid' && <p className="muted">Grund für „Kein Angebot“: {score.reason}</p>}

      <h3>Bewertung (0 bis 5)</h3>
      <div className="ratings">
        {Object.entries(CRITERIA).map(([key, [label]]) => (
          <label key={key}>
            {label}
            <select
              value={rating(tender, key) ?? ''}
              disabled={saving}
              onChange={(e) =>
                onSave(tender, { scores: { [key]: e.target.value === '' ? null : Number(e.target.value) } })
              }
            >
              <option value="">Offen</option>
              {[0, 1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}
            </select>
          </label>
        ))}
      </div>

      <h3>SAP-Module</h3>
      <div className="modules">
        {modules.map((name) => (
          <label key={name}>
            <input
              type="checkbox"
              checked={assessment.sapModules.includes(name)}
              disabled={saving}
              onChange={() => toggleModule(name)}
            />{' '}
            {name}
          </label>
        ))}
      </div>

      <h3>Zuständigkeit</h3>
      <NextStepForm tender={tender} saving={saving} onSave={onSave} />

      <h3>Entscheidung</h3>
      <button
        type="button"
        className="action"
        disabled={saving}
        onClick={() => onSave(tender, { favourite: !assessment.favourite })}
      >
        {assessment.favourite ? '★ Favorit entfernen' : '☆ Als Favorit speichern'}
      </button>
      {/* The backend says which status changes are allowed next. */}
      {assessment.nextStatuses.map((status) => (
        <button
          key={status}
          type="button"
          className="action"
          disabled={saving}
          onClick={() => onSave(tender, { status })}
        >
          {ACTIONS[status] ?? `Status: ${STATUS[status]}`}
        </button>
      ))}
      <button type="button" className="plain" onClick={onClose}>Schließen</button>
    </div>
  )
}
