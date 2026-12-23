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

## Running the full project

These steps take a new computer from nothing to the backend, the demo and the frontend running side by side. They
are written for Windows PowerShell; on macOS or Linux use `.venv/bin/python` instead of `.venv\Scripts\python`.

### 1. Install the tools (once)

| Tool | Version | Check with |
|---|---|---|
| [Git](https://git-scm.com/downloads) | any recent | `git --version` |
| [Python](https://www.python.org/downloads/) | 3.11 or newer (3.13 recommended); tick "Add python.exe to PATH" | `python --version` |
| [Node.js](https://nodejs.org/) | 22 or newer (LTS) | `node --version` |

Open a new PowerShell window after installing, so the commands are found.

### 2. Get the code (once)

```powershell
cd $HOME\Desktop
git clone https://github.com/santosschmidtalessandro-commits/S4Chain_Recruiting.git
cd S4Chain_Recruiting
git checkout platform
```

The complete backend is on the `platform` branch until it is merged into `main`.

### 3. Set up the backend (once)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

### 4. Start the backend and the demo

```powershell
.venv\Scripts\python run.py
```

On the first start this:

1. creates `backend\.env` with a random secret key,
2. creates the database (`backend\app.db`) and imports 20 sample tenders,
3. asks for a first user. User name: lower case, no spaces, for example `first.last`. Password: at least 12
   characters. Type it; pasting with Ctrl+V can stop the prompt.

Then both services run until you press `Ctrl+C`:

| Service | Address |
|---|---|
| Demo (Streamlit) | http://localhost:8501 |
| API documentation | http://127.0.0.1:8000/docs |

Sign in to the demo with the user you just created. Leave this window open.

### 5. Add data (optional)

Open a second PowerShell window in `backend` (stop the services first with `Ctrl+C` if a command reports the
database as busy):

```powershell
.venv\Scripts\python -m app.cli load-demo-data          # fictional freelancers, jobs and candidates
.venv\Scripts\python -m app.cli fetch-ted --days 30     # current SAP tenders live from TED
.venv\Scripts\python -m app.cli create-user first.last  # a user for each teammate
```

`load-demo-data` only runs on a database without freelancers, jobs or candidates.

### 6. Start the frontend

In a third PowerShell window:

```powershell
cd $HOME\Desktop\S4Chain_Recruiting\s4chain-tender
npm install
npm run dev
```

The frontend runs at http://localhost:5173.

### 7. Let the frontend call the API (once)

Browsers block calls to another address unless the API allows it. Add this line to `backend\.env`, then stop the
backend with `Ctrl+C` and start it again with `run.py`:

```
APP_CORS_ORIGINS=["http://localhost:5173"]
```

The frontend signs in with `POST /api/v1/auth/token` (form fields `username`, `password`), receives
`accessToken` and sends `Authorization: Bearer <accessToken>` with every request. `GET /api/v1/auth/me` returns the
user and role. All endpoints, fields and error codes are in [`backend/README.md`](backend/README.md) and can be tried
in the API documentation (button **Authorize**). The demo in `backend/demo/` shows each screen working against the
API.

When saving a change, send back the record's `version` as loaded. A 409 answer then means someone else changed the
record in the meantime: reload it and apply the change again.

### Every day after that

```powershell
cd $HOME\Desktop\S4Chain_Recruiting
git pull
cd backend
.venv\Scripts\python -m pip install -r requirements-dev.txt   # only if requirements changed
.venv\Scripts\python run.py                                   # also updates the database tables
```

and in another window `npm install` (only if `package.json` changed) and `npm run dev` in `s4chain-tender`.

### When something goes wrong

| Message or symptom | Cause and fix |
|---|---|
| `The module '.venv' could not be loaded` | The window is in the wrong folder. `cd` into `backend` first |
| `python` is not recognized | Python is not on the PATH. Reinstall with "Add python.exe to PATH", then open a new window |
| `npm` cannot be loaded because running scripts is disabled | Run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| Port 8000 or 8501 is already in use | The services are still running in another window. Stop them with `Ctrl+C` there |
| `Passwords need at least 12 characters` / invalid user name | Use 12+ characters; user names are lower case without spaces |
| Signed out in the demo after a while | The sign-in lasts 8 hours. Sign in again |
| Frontend shows network or CORS errors | Step 7 is missing, or the backend was not restarted after it |
| `load-demo-data` refuses | The database already has records. It is meant for an empty database only |
| Start again with an empty database | Stop the services, delete `backend\app.db`, run `run.py` again |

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
