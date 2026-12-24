import { Fragment, useCallback, useEffect, useRef, useState } from 'react'
import { getTenders, getUser, saveAssessment } from './api'
import { DECIDED, DECISION, formatDeadline, IN_REVIEW, MODULES, points, STATUS } from './labels'
import TenderDetail from './TenderDetail'

const PAGES = { Dashboard: '▦', Ausschreibungen: '▤', Favoriten: '☆', Entscheidungen: '✓' }
const REFRESH_MS = 30_000
const NO_FILTER = { search: '', module: '', score: 0 }

const isOnPage = (tender, page) =>
  (page !== 'Favoriten' || tender.assessment.favourite) &&
  (page !== 'Entscheidungen' || DECIDED.includes(tender.assessment.status))

const matches = (tender, { search, module, score }) =>
  `${tender.title} ${tender.buyer}`.toLowerCase().includes(search.trim().toLowerCase()) &&
  (!module || tender.assessment.sapModules.includes(module)) &&
  tender.score.low >= score

export default function Dashboard({ onSignOut }) {
  const [user, setUser] = useState(null)
  const [tenders, setTenders] = useState(null)
  const [page, setPage] = useState('Dashboard')
  const [filter, setFilter] = useState(NO_FILTER)
  const [selected, setSelected] = useState(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [loadError, setLoadError] = useState('')
  const saves = useRef(0) // goes up when a save starts and ends

  const showError = useCallback(
    (e, show = setError) => (e.status === 401 ? onSignOut('Die Anmeldung ist abgelaufen.') : show(e.message)),
    [onSignOut],
  )

  // Loads the data now, every 30 seconds and when the user returns to this browser tab.
  useEffect(() => {
    let active = true
    async function refresh() {
      const before = saves.current
      try {
        const [me, list] = await Promise.all([getUser(), getTenders()])
        if (!active) return
        setUser(me)
        setLoadError('')
        // A list requested before or during a save could still hold the old values.
        if (saves.current === before && before % 2 === 0) setTenders(list)
      } catch (e) {
        if (active) showError(e, setLoadError)
      }
    }
    const refreshIfVisible = () => document.hidden || refresh()

    refresh()
    const timer = setInterval(refreshIfVisible, REFRESH_MS)
    document.addEventListener('visibilitychange', refreshIfVisible)
    return () => {
      active = false
      clearInterval(timer)
      document.removeEventListener('visibilitychange', refreshIfVisible)
    }
  }, [showError])

  // Returns whether the change was saved.
  async function save(tender, changes) {
    saves.current += 1
    setSaving(true)
    setError('')
    try {
      const updated = await saveAssessment(tender, changes)
      setTenders((list) => list.map((t) => (t.id === updated.id ? updated : t)))
      return true
    } catch (e) {
      if (e.status === 409) {
        setError('Nicht gespeichert: Die Ausschreibung wurde inzwischen geändert. Bitte prüfen und erneut versuchen.')
        await getTenders().then(setTenders, showError)
      } else {
        showError(e)
      }
      return false
    } finally {
      saves.current += 1
      setSaving(false)
    }
  }

  const all = tenders ?? []
  const rows = all.filter((t) => isOnPage(t, page) && matches(t, filter))
  const modules = [...new Set([...MODULES, ...all.flatMap((t) => t.assessment.sapModules)])]
  const cards = [
    ['Ausschreibungen', all.length],
    ['Angebot erwägen', all.filter((t) => t.score.label === 'Consider bid').length, '#15846a'],
    ['In Prüfung', all.filter((t) => IN_REVIEW.includes(t.assessment.status)).length, '#cc8b20'],
    ['Entschieden', all.filter((t) => DECIDED.includes(t.assessment.status)).length],
  ]

  return (
    <div className="shell">
      <aside>
        <div className="brand">◈ S4Chain</div>
        <div className="sub">TENDER INTELLIGENCE</div>
        {Object.entries(PAGES).map(([name, icon]) => (
          <button
            key={name}
            type="button"
            className={`nav ${name === page ? 'active' : ''}`}
            aria-current={name === page ? 'page' : undefined}
            onClick={() => {
              setPage(name)
              setSelected(null)
            }}
          >
            {icon} {name}
          </button>
        ))}
      </aside>

      <main>
        <div className="top">
          <div>
            <h1>{page}</h1>
            <div className="muted">SAP-Ausschreibungen finden, bewerten und entscheiden</div>
          </div>
          <div className="user">
            {user && <span className="badge">● {user.username}</span>}
            <button type="button" className="plain" onClick={() => onSignOut()}>Abmelden</button>
          </div>
        </div>

        <div className="cards">
          {cards.map(([label, number, color]) => (
            <div className="card" key={label}>
              <div className="muted">{label}</div>
              <div className="number" style={{ color }}>{tenders ? number : '–'}</div>
            </div>
          ))}
        </div>

        <section className="panel">
          <div className="panelhead">
            <strong>{page === 'Dashboard' ? 'Aktuelle Ausschreibungen' : page}</strong>
            <button type="button" className="action" onClick={() => setFilter(NO_FILTER)}>
              Filter zurücksetzen
            </button>
          </div>

          <div className="toolbar">
            <input
              aria-label="Ausschreibungen suchen"
              placeholder="Titel oder Auftraggeber suchen ..."
              value={filter.search}
              onChange={(e) => setFilter({ ...filter, search: e.target.value })}
            />
            <select
              aria-label="SAP-Modul"
              value={filter.module}
              onChange={(e) => setFilter({ ...filter, module: e.target.value })}
            >
              <option value="">Alle SAP-Module</option>
              {modules.map((name) => <option key={name}>{name}</option>)}
            </select>
            <select
              aria-label="Punkte"
              value={filter.score}
              onChange={(e) => setFilter({ ...filter, score: Number(e.target.value) })}
            >
              <option value={0}>Alle Bewertungen</option>
              <option value={75}>Ab 75 Punkten</option>
              <option value={60}>Ab 60 Punkten</option>
            </select>
          </div>

          {error && <div className="message" role="alert">{error}</div>}
          {loadError && <div className="message" role="alert">{loadError}</div>}

          <div className="tablewrap">
            <table>
              <thead>
                <tr>
                  <th>Ausschreibung</th>
                  <th>Frist</th>
                  <th>Modul</th>
                  <th>Punkte</th>
                  <th>Empfehlung</th>
                  <th>Status</th>
                  <th>Zuständig</th>
                  <th>Aktion</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((t) => {
                  const [decision, color] = DECISION[t.score.label]
                  const open = t.id === selected
                  return (
                    <Fragment key={t.id}>
                      <tr>
                        <td>
                          <strong>{t.assessment.favourite && '★ '}{t.title}</strong>
                          <div className="muted">{t.buyer}</div>
                        </td>
                        <td>{formatDeadline(t.deadline)}</td>
                        <td>{t.assessment.sapModules.join(', ') || '–'}</td>
                        <td className="nowrap">{points(t.score)}</td>
                        <td><span className={`badge ${color}`}>{decision}</span></td>
                        <td>{STATUS[t.assessment.status]}</td>
                        <td>{t.assessment.owner || '–'}</td>
                        <td>
                          <button
                            type="button"
                            className="action"
                            aria-expanded={open}
                            onClick={() => setSelected(open ? null : t.id)}
                          >
                            Details
                          </button>
                        </td>
                      </tr>
                      {open && (
                        <tr>
                          <td colSpan={8}>
                            <TenderDetail
                              tender={t}
                              saving={saving}
                              onSave={save}
                              onClose={() => setSelected(null)}
                            />
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  )
                })}
                {rows.length === 0 && (
                  <tr>
                    <td colSpan={8}>
                      {tenders ? 'Keine passenden Ausschreibungen.' : loadError ? 'Keine Daten geladen.' : 'Wird geladen ...'}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </div>
  )
}
