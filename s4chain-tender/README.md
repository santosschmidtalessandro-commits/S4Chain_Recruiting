# S4Chain Tender Dashboard

Web frontend (React, Vite) for the tender area of the backend in [`../backend`](../backend/). It shows the tenders
stored in the backend and lets the team rate them, assign them and record decisions. The interface is in German.

## Getting started

Requirements: Python 3.11 or newer and Node.js 22 or newer. Commands are for Windows PowerShell, run from the
repository folder.

**1. Start the backend** (terminal 1, leave it open)

```powershell
cd backend
python -m venv .venv                                          # once
.venv\Scripts\python -m pip install -r requirements-dev.txt   # once
.venv\Scripts\python run.py
```

The first start imports 20 sample tenders and asks for a user name and a password, see [Users](#users).

**2. Start the frontend** (terminal 2, leave it open)

```powershell
cd s4chain-tender
npm.cmd install      # once, and when package.json changes
npm.cmd run dev
```

**3. Open http://localhost:5173** and sign in with the user from step 1.

| Service | Address |
|---|---|
| Frontend | http://localhost:5173 |
| Backend demo (Streamlit) | http://localhost:8501 |
| API documentation | http://127.0.0.1:8000/docs |

`Ctrl+C` in a terminal stops its services.

### Node.js without administrator rights

Download the Windows **.zip** (not the .msi) from [nodejs.org](https://nodejs.org/en/download), extract it to a folder
of your own and add that folder to the `Path` variable of your user account. Then restart VS Code.

## Users

There is no default user, and passwords are never written into the repository. Every computer has its own database
(`backend\app.db`), so everyone creates their own user there. User names are lower case without spaces, passwords
have at least 12 characters. The password stays invisible while you type.

```powershell
cd backend
.venv\Scripts\python -m app.cli create-user first.last     # add a user
.venv\Scripts\python -m app.cli set-password first.last    # forgotten password
```

A sign-in lasts 8 hours and ends when the browser tab is closed. The same user works in the backend demo.

## Using the dashboard

| Page | Shows |
|---|---|
| Dashboard, Ausschreibungen | All tenders, by deadline |
| Favoriten | Tenders marked as favourite |
| Entscheidungen | Tenders that were submitted, won, lost or declined |

The list can be searched by title and buyer and filtered by SAP module and points. **Details** opens a tender:

- **Bewertung:** five criteria from 0 to 5. Each choice is saved at once and the backend updates points and
  recommendation. Open criteria give a range such as 30–100. The backend suggests the technical fit of TED notices.
- **SAP-Module:** empty at first. The module filter only finds tenders with modules set here.
- **Zuständigkeit:** person responsible and next step, saved with **Speichern**. The person is plain text: no user
  account is needed and nobody is notified.
- **Entscheidung:** favourite and status. Only the status changes the backend allows next are offered.

| Shown | Status in the API |
|---|---|
| Neu | `Identified` |
| Interessant | `Qualified` |
| Angebotsentscheidung | `Bid/no-bid` |
| Angebot abgegeben | `Submitted` |
| Verhandlung | `Negotiation` |
| Gewonnen, Verloren | `Won`, `Lost` |
| Abgelehnt | `No bid` |

## How it works with the backend

- **Connection:** Vite forwards `/api` to `http://127.0.0.1:8000` (`vite.config.js`), so `APP_CORS_ORIGINS` is not
  needed. This applies to `npm run dev` and `npm run preview`; a hosted build needs the same forwarding from its web
  server.
- **Shared data:** frontend and backend demo use the same database. The list refreshes every 30 seconds and when you
  return to the browser tab.
- **Edit protection:** every change sends the `version` of the assessment. If someone else was faster, nothing is
  saved, the list reloads and a message appears. Typed text is kept, with a warning if the same field was changed.

## Structure

| Path | Purpose |
|---|---|
| `src/api.js` | All calls to the backend, sign-in token |
| `src/labels.js` | German texts for API values, display helpers |
| `src/App.jsx` | Switches between sign-in and dashboard |
| `src/Login.jsx` | Sign-in |
| `src/Dashboard.jsx` | Key figures, filters, tender list and refresh |
| `src/TenderDetail.jsx` | Rating, SAP modules, favourite and status of one tender |
| `src/NextStepForm.jsx` | Person responsible and next step |
| `dashboard.html` | Original design prototype with sample data, not connected |

`npm.cmd run lint` checks the code, `npm.cmd run build` creates the production files in `dist/`.

## When something goes wrong

| Message or symptom | Cause and fix |
|---|---|
| `node` or `npm` is not recognized | Node.js is missing or not on the `Path`. Restart VS Code after changing it |
| `npm` cannot be loaded because running scripts is disabled | Use `npm.cmd` instead of `npm` |
| `Found another Vite dev process for this project` | The frontend is already running. Open http://localhost:5173, or stop the other one |
| `Port 8000 is already in use` | The backend is still running in another terminal. Stop it there with `Ctrl+C` |
| `Benutzername oder Passwort ist falsch` | Check the exact user name, or set a new password, see [Users](#users) |
| `Das Backend antwortet nicht` | Start `run.py` in `backend` |

## Not included yet

- Pages for freelancers and recruiting
- Lot, contact, margin and the other register fields (available in the backend demo)
- Adding opportunities by hand and fetching notices from TED (available in the backend demo)
- German texts for the reasons behind "Kein Angebot", which the API returns in English
- Automated frontend tests
