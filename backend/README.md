# SAP Business Platform: Backend

Backend for identifying and evaluating public SAP tenders and for managing a pool of SAP freelancers. It stores
TED notices, bid/no-bid assessments and freelancer profiles and provides them through a REST API. A Streamlit demo shows the functions until the frontend is connected.

The platform is built in steps. This version contains the tender area and the freelancer pool, with a
database layer, migrations, sign-in and a change log. Staffing requests, recruiting and data protection tools
follow in later steps.

**Status:** prototype for local use. The tender data is a saved set of 20 TED notices from 16 December 2026.

## Getting started

Requirement: Python 3.11 or newer. Commands are for Windows PowerShell, run in this folder.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python run.py
```

On the first start `run.py` creates a `.env` file with a random secret key, creates the database, imports the
sample tenders and asks for a first user name and password. Then it starts both services. `Ctrl+C` stops both.

| Service | Address |
|---|---|
| Demo | http://localhost:8501 |
| API documentation | http://127.0.0.1:8000/docs |

### Administration commands

```powershell
.venv\Scripts\python -m app.cli create-user <name>          # add a user (role admin by default)
.venv\Scripts\python -m app.cli set-password <name>         # change a password
.venv\Scripts\python -m app.cli import-tenders [file]       # import TED notices from JSON
.venv\Scripts\python -m app.cli migrate                     # update the database tables
```

### Tests and code checks

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
```

## Structure

| Path | Purpose |
|---|---|
| `app/core/` | Settings, database, security, change log, shared scoring engine, paging and helpers |
| `app/auth/` | Users and sign-in |
| `app/tenders/` | Tenders, assessments, import with amended notices |
| `app/freelancers/` | Freelancer pool |
| `app/cli.py` | Administration commands |
| `migrations/` | Database versions (Alembic) |
| `demo/` | Streamlit demo |
| `tests/` | Automated tests |
| `run.py` | Starts API and demo |

Each area follows the same layout: `models.py` (tables), `schemas.py` (API formats and validation),
`scoring.py` (rules), `service.py` (logic) and `router.py` (endpoints). Clients use only the API.

## API

Every endpoint except `/health` and the sign-in needs a token: `POST /api/v1/auth/token` with user name and
password, then send `Authorization: Bearer <token>`. In the API documentation, use **Authorize**.

JSON uses camelCase. Lists support `limit` (up to 200) and `offset` and return `items` and `total`.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks API and database |
| POST | `/api/v1/auth/token` | Signs in; returns an access token |
| GET | `/api/v1/auth/me` | The signed-in user |
| GET | `/api/v1/audit` | Change log, newest first; filters `entity`, `entityId` |
| GET | `/api/v1/overview` | Key figures: open tenders, suggested decisions, favourites, active freelancers |
| GET | `/api/v1/scorecards` | Criteria, weights and thresholds, for building rating forms |
| GET | `/api/v1/tenders` | Tenders by deadline; filters `q`, `status`, `kind`, `favourite`, `openOnly` |
| GET | `/api/v1/tenders/{id}` | One tender with assessment and suggested decision |
| PATCH | `/api/v1/tenders/{id}/assessment` | Changes only the fields that are sent; ratings merge one by one |
| POST | `/api/v1/tenders/import` | Adds or updates TED notices; existing assessments are kept |
| GET | `/api/v1/freelancers` | Freelancer pool by name; filters `q`, `profileType`, `poolStatus`, `sapModule`, `availableBy` |
| POST | `/api/v1/freelancers` | Adds a freelancer |
| GET | `/api/v1/freelancers/{id}` | One freelancer |
| PATCH | `/api/v1/freelancers/{id}` | Changes only the fields that are sent |
| DELETE | `/api/v1/freelancers/{id}` | Erases the freelancer |

| Status | Meaning |
|---|---|
| 401 | Not signed in or session expired |
| 404 | Unknown tender or freelancer |
| 422 | Invalid field or value; nothing is saved |

## Assessment fields

| Field | Values |
|---|---|
| `scores` | `technicalFit`, `references`, `capacity`, `commercial`, `strategic`: 0 to 5, or `null` if not rated |
| `status` | `Identified`, `Qualified`, `Bid/no-bid`, `Submitted`, `Negotiation`, `Won`, `Lost` |
| `blocker`, `owner`, `nextAction`, `lot`, `contact`, `eligibility` | Text |
| `mandatoryCriteriaMet`, `favourite` | true or false |
| `followUpOn` | Date |
| `sapModules` | List of text |
| `availableConsultants`, `revenuePotentialEur`, `marginPercent` | Numbers; margin from -100 to 100 |

## Freelancer fields

| Field | Values |
|---|---|
| `name`, `profileType`, `legalBasis` | Required |
| `profileType` | `SAP functional`, `SAP technical`, `Transformation / cutover`, `Data migration`, `Project and process consulting` |
| `sapModules`, `skills`, `languages`, `certifications` | Lists of text |
| `workMode` | `Remote`, `On-site`, `Hybrid` |
| `contractModel` | `Direct contract`, `Via intermediary`, `Subcontractor` |
| `poolStatus` | `Active`, `On hold`, `Do not contact` |
| `dayRateEur` | Number, 0 or more |
| `availableFrom`, `availabilityCheckedOn` | Dates |
| `legalBasis` | `Consent`, `Legitimate interest`, `Pre-contractual measures`, `Contract` |
| `privacyNoticeSentOn`, `retentionUntil` | Dates; `retentionUntil` is the deletion date |

## Scoring

Points = sum of weight × rating ÷ 5, up to 100. Ratings run from 0 to 5.

| Criterion | Weight |
|---|---|
| Technical fit | 30% |
| References and eligibility | 25% |
| Resources and availability | 20% |
| Commercial viability | 15% |
| Strategic value | 10% |

75 or more: consider bid. 60 to 74: escalate. Below 60: no bid. A blocker, unmet mandatory criteria, a passed
deadline or a technical fit of 0 always mean no bid. While criteria are open, the result is shown as a range.
The tool suggests; people decide.

## Security

- Passwords are stored as scrypt hashes, at least 12 characters.
- Sign-in tokens are signed with `APP_SECRET_KEY` and expire after 8 hours (`APP_TOKEN_MINUTES`).
- Every change is logged with the user and the time. For freelancers the log stores only which fields changed,
  never the values, so deleting a freelancer leaves no personal data behind.
- Every freelancer needs a legal basis and gets a deletion date, by default 180 days after creation
  (`APP_RETENTION_DAYS`). The period is to be confirmed by the data protection officer.

## Known limitations

- Local use only: no HTTPS and no login rate limiting yet. Do not expose the services to a network.
- No live TED import; tenders come from a JSON file.
- Deletion dates are stored and counted in the overview, but not yet enforced. Automatic deletion follows in a
  later step.
