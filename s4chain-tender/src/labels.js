// German texts for the values of the API, and small display helpers.
export const STATUS = {
  Identified: 'Neu',
  Qualified: 'Interessant',
  'Bid/no-bid': 'Angebotsentscheidung',
  Submitted: 'Angebot abgegeben',
  Negotiation: 'Verhandlung',
  Won: 'Gewonnen',
  Lost: 'Verloren',
  'No bid': 'Abgelehnt',
}
export const IN_REVIEW = ['Qualified', 'Bid/no-bid']
export const DECIDED = ['Submitted', 'Negotiation', 'Won', 'Lost', 'No bid']

// score.label of the API: [text, badge colour]
export const DECISION = {
  'Consider bid': ['Angebot erwägen', ''],
  Escalate: ['Eskalieren', 'mid'],
  'Needs input': ['Bewertung offen', 'none'],
  'No bid': ['Kein Angebot', 'low'],
}

// API field: [text, name of the criterion in score.openCriteria]
export const CRITERIA = {
  technicalFit: ['Fachliche Eignung (30 %)', 'technical_fit'],
  references: ['Referenzen (25 %)', 'references'],
  capacity: ['Ressourcen (20 %)', 'capacity'],
  commercial: ['Wirtschaftlichkeit (15 %)', 'commercial'],
  strategic: ['Strategischer Wert (10 %)', 'strategic'],
}

export const MODULES = ['EWM', 'S/4HANA', 'TM', 'FI/CO']

export const points = ({ low, high }) => (low === high ? `${low}` : `${low}–${high}`)

export function formatDeadline(deadline) {
  if (!deadline) return 'Keine Frist'
  const [date, time] = deadline.split('T')
  const day = date.split('-').reverse().join('.')
  return time ? `${day}, ${time} Uhr` : day
}

// The rating that counts. The backend suggests the technical fit until someone rates it.
export function rating(tender, key) {
  const saved = tender.assessment.scores[key]
  if (saved !== null) return saved
  const isOpen = tender.score.openCriteria.includes(CRITERIA[key][1])
  return key === 'technicalFit' && !isOpen ? tender.fit : null
}
