# SAP Business Platform: Backend

Backend for identifying and evaluating public SAP tenders. It stores TED notices and bid/no-bid assessments and
provides them through a REST API. A Streamlit demo shows the functions until the frontend is connected.

The platform is built in steps. This version contains the tender area with a database layer and migrations;
freelancer sourcing, recruiting, sign-in and data protection follow in later steps.

**Status:** prototype for local use. The tender data is a saved set of 20 TED notices from 16 December 2026.

## Getting started

Requirement: Python 3.11 or newer. Commands are for Windows PowerShell, run in this folder.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python run.py
```

On the first start `run.py` creates the database and imports the sample tenders. Then it starts both services.
`Ctrl+C` stops both.

| Service | Address |
|---|---|
| Demo | http://localhost:8501 |
| API documentation | http://127.0.0.1:8000/docs |

### Administration commands

```powershell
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
| `app/core/` | Settings, database, shared scoring engine, paging and helpers |
| `app/tenders/` | Tenders, assessments, import with amended notices |
| `app/cli.py` | Administration commands |
| `migrations/` | Database versions (Alembic) |
| `demo/` | Streamlit demo |
| `tests/` | Automated tests |
| `run.py` | Starts API and demo |

Each area follows the same layout: `models.py` (tables), `schemas.py` (API formats and validation),
`scoring.py` (rules), `service.py` (logic) and `router.py` (endpoints). Clients use only the API.

## API

JSON uses camelCase. Lists support `limit` (up to 200) and `offset` and return `items` and `total`.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks API and database |
| GET | `/api/v1/tenders` | Tenders by deadline; filters `q`, `status`, `kind`, `openOnly` |
| GET | `/api/v1/tenders/{id}` | One tender with assessment and suggested decision |
| PATCH | `/api/v1/tenders/{id}/assessment` | Changes only the fields that are sent; ratings merge one by one |
| POST | `/api/v1/tenders/import` | Adds or updates TED notices; existing assessments are kept |

| Status | Meaning |
|---|---|
| 404 | Unknown tender |
| 422 | Invalid field or value; nothing is saved |

## Scoring

Points = sum of weight × rating ÷ 5, up to 100. Ratings run from 0 to 5.

| Criterion | Weight |
|---|---|
| Technical fit | 30% |
| References and eligibility | 25% |
| Resources and availability | 20% |
| Commercial viability | 15% |
| Strategic value | 10% |

75 or more: consider bid. 60 to 74: escalate. Below 60: no bid. A blocker, a passed deadline or a technical fit
of 0 always mean no bid. While criteria are open, the result is shown as a range. The tool suggests; people decide.

## Known limitations

- No sign-in yet. Run it only on your own computer.
- No live TED import; tenders come from a JSON file.
