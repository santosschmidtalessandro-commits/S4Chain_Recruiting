# SAP Tender Radar: Backend

Backend service for identifying and evaluating public SAP tenders. It stores tender notices, validates and saves
bid/no-bid assessments, and provides them through a REST API. A Streamlit application demonstrates the functionality
until a frontend is integrated.

**Status:** prototype for local use. The included data set contains 20 public notices from
[TED (Tenders Electronic Daily)](https://ted.europa.eu), as of 16 December 2026.

## Features

- REST API for tenders and assessments, with interactive OpenAPI documentation
- Input validation for all requests
- Partial updates: concurrent edits of different fields are preserved
- Amended notices replace earlier versions, and existing assessments are carried over
- Change log with a timestamp for every saved assessment
- Weighted bid/no-bid scoring in the demo application

## Architecture

```mermaid
flowchart LR
    A[Tender data<br/>JSON] --> B[load.py<br/>Validation and import]
    B --> C[(SQLite)]
    C <--> D[REST API<br/>FastAPI]
    D <--> E[Demo application<br/>Streamlit]
    D <-.-> F[Frontend<br/>planned]
```

Clients access the data only through the API.

## Getting started

Requirement: Python 3.11 or newer. The commands are for Windows PowerShell and are run in this folder.

**Installation (once)**

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

**Start the API and the demo application**

```powershell
.venv\Scripts\python run.py
```

The sample data is loaded automatically on the first start. `Ctrl+C` stops both services.

| Service | Address |
|---|---|
| Demo application | http://localhost:8501 |
| API documentation | http://127.0.0.1:8000/docs |

**Run individual components**

```powershell
.venv\Scripts\python load.py [file]               # import tenders, existing assessments are kept
.venv\Scripts\python -m uvicorn main:app          # API only
.venv\Scripts\python -m streamlit run demo.py     # demo only, requires the API
```

## API reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/tenders` | Returns all tenders |
| GET | `/api/reviews` | Returns all assessments, grouped by tender ID |
| PUT | `/api/tenders/{id}/review` | Updates an assessment. Fields that are not sent remain unchanged |

Example request body:

```json
{
  "scores": { "references": 4, "capacity": 3 },
  "status": "Qualified",
  "owner": "Example User",
  "nextAction": "Clarify eligibility criteria"
}
```

| Field | Values |
|---|---|
| `scores` | `technical_fit`, `references`, `capacity`, `commercial`, `strategic`: 0 to 5, or `null` if not assessed |
| `status` | `Identified`, `Qualified`, `Bid/no-bid`, `Submitted`, `Negotiation`, `Won`, `Lost` |
| `blocker`, `owner`, `nextAction` | Text, up to 2,000 characters |

| Status code | Meaning |
|---|---|
| 200 | Saved. The response contains the complete assessment |
| 404 | Unknown tender ID |
| 422 | Invalid field or value |

## Scoring model

| Criterion | Weight |
|---|---|
| Technical fit | 30% |
| References and eligibility | 25% |
| Resources and availability | 20% |
| Commercial viability | 15% |
| Strategic value | 10% |

Each criterion contributes weight × score / 5, for a maximum of 100 points.

| Result | Decision |
|---|---|
| 75 or more | Consider bid |
| 60 to 74 | Escalate |
| Below 60 | No bid |

A blocker, an expired deadline or a technical fit of 0 always results in "No bid". While criteria are still open, the
result is shown as a range. The decision is a recommendation and does not replace a review of the original notice.

## Project structure

| Path | Purpose |
|---|---|
| `main.py` | API endpoints |
| `models.py` | Data models and validation |
| `db.py` | Data access (SQLite) |
| `load.py` | Data import |
| `score.py` | Scoring rules |
| `demo.py` | Demo application |
| `run.py` | Starts the API and the demo application |
| `data/` | Sample data |
| `tests/` | Automated tests |

## Tests

```powershell
.venv\Scripts\python -m pytest
```

## Known limitations

- There is no authentication. The services must not be exposed beyond the local computer.
- The change log does not record which user made a change.
- The tender data is static. There is no live connection to TED.
- Scores are calculated in the demo application and are not yet part of the API response.

## Planned next steps

1. Live import through the TED Search API
2. Frontend integration, including relevance score, SAP module and favourites
3. Additional register fields, such as lot, contact and margin
4. Authentication and user-related change history
