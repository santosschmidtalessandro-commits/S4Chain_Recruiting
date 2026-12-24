# S4Chain Tender Dashboard

Web frontend (React, Vite) for the tender area of the backend in [`../backend`](../backend/).

## Start

1. Start the backend: in `backend`, run `.venv\Scripts\python run.py`. The first start asks for a user name and password.
2. In this folder, run `npm install` (once) and `npm run dev`, then open http://localhost:5173 and sign in.

Vite forwards `/api` to `http://127.0.0.1:8000` (see `vite.config.js`), so `APP_CORS_ORIGINS` is not needed.
This applies to `npm run dev` and `npm run preview`; a hosted build needs the same forwarding from its web server.

The list refreshes every 30 seconds and when you return to the browser tab.

## Structure

| Path | Purpose |
|---|---|
| `src/api.js` | All calls to the backend, sign-in token |
| `src/labels.js` | German texts for API values, display helpers |
| `src/Login.jsx` | Sign-in |
| `src/Dashboard.jsx` | Key figures, filters and tender list |
| `src/TenderDetail.jsx` | Rating, SAP modules, favourite and status of one tender |
| `src/NextStepForm.jsx` | Person responsible and next step |
| `dashboard.html` | Original design prototype with sample data, not connected |

`npm run lint` checks the code, `npm run build` creates the production files in `dist/`.
