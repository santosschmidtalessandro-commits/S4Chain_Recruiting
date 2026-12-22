# SAP Business Platform

An internal platform for a small SAP consultancy. It brings three areas of work together in one place:

| Area | Purpose |
|---|---|
| Tenders and opportunities | Find public SAP tenders (live from TED, the EU's Tenders Electronic Daily), add opportunities from other sources, assess them and decide whether to bid |
| Freelancer sourcing | Keep a pool of SAP freelancers, staff project roles, compare proposals on rate, margin and compliance |
| Recruiting | Manage jobs, candidates and applications through a fixed set of stages, with scoring |

Shared across all areas: sign-in with roles, a change log, key figures and KPIs, and data protection tools for
personal data (deletion dates and deletion of overdue records).

**Status:** prototype for local use. The backend is complete for a first version; the web frontend is being built.

## Repository layout

| Folder | Contents | Technology |
|---|---|---|
| [`backend/`](backend/) | REST API, database, migrations, tests and a Streamlit demo | Python 3.13, FastAPI, SQLAlchemy, Alembic |
| [`s4chain-tender/`](s4chain-tender/) | Web frontend | React 19, Vite |
| `.github/workflows/` | Automatic checks for the backend on every push | GitHub Actions |

Each folder has its own README with the details.

## Quick start

Requirements: Python 3.11 or newer, Node.js 22 or newer. Commands are for Windows PowerShell.

**Backend** (API and demo):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python run.py
```

On the first start this creates the database and asks for a first user. Then:

| Service | Address |
|---|---|
| API documentation | http://127.0.0.1:8000/docs |
| Demo | http://localhost:8501 |

**Frontend:**

```powershell
cd s4chain-tender
npm install
npm run dev
```

The development server runs at http://localhost:5173.

## Connecting the frontend to the API

1. In `backend/.env`, allow the frontend's address: `APP_CORS_ORIGINS=["http://localhost:5173"]`, then restart the
   backend.
2. Sign in with `POST /api/v1/auth/token` (form fields `username`, `password`). The answer contains `accessToken`.
3. Send `Authorization: Bearer <accessToken>` with every request. `GET /api/v1/auth/me` returns the user and role.

All endpoints, fields and error codes are listed in [`backend/README.md`](backend/README.md) and can be tried in the
API documentation (button **Authorize**). The Streamlit demo in `backend/demo/` shows each screen working against the
API and can serve as a reference.

## Working together

- **One owner per folder.** Backend changes stay in `backend/` and `.github/`; frontend changes stay in
  `s4chain-tender/`. Wishes for the other side go to the person responsible, not into their files.
- **Pull before you push**: `git pull`, then `git push`.
- **Short, clear commit messages** that say what changed, for example "Add tender list page".
- **Branches for larger work**, merged into `main` with a pull request.
- **Never commit** secrets (`.env`), databases (`*.db`), installed packages (`node_modules/`, `.venv/`), build output
  or installers.

## Checks

Every push that changes `backend/` runs lint (`ruff`) and the test suite on GitHub. Run the same locally in
`backend`:

```powershell
.venv\Scripts\python -m pytest -q
.venv\Scripts\ruff check . ; .venv\Scripts\ruff format --check .
```
