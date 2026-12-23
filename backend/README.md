# SAP Business Platform: Backend

Backend for a small SAP consultancy: it finds and evaluates public SAP tenders, staffs project roles with
freelancers and supports recruiting permanent staff. All data is available through a REST API. A Streamlit demo shows the functions until the frontend is connected.
The overview of the whole repository is in the [main README](../README.md).

The platform is built in steps. This version contains all three areas: tenders, freelancers (pool,
staffing requests, proposals) and recruiting (jobs, candidates, applications), with a database layer, migrations,
sign-in, a change log and data protection tools (deletion list and deletion of overdue records).

**Status:** prototype for local use. Tenders come live from TED (`fetch-ted`); a saved set of 20 notices from
16 December 2026 is included for tests and first starts.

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

### Demo data

A new database contains only the sample tenders. Freelancers, jobs and candidates are a company's own data and are
entered by its staff. For demonstrations, `load-demo-data` adds clearly fictional records ("Sample Consultant A",
addresses at example.com), including people whose deletion date is near or has passed. It only runs on a database
without freelancers, requests, jobs or candidates.

### Administration commands

```powershell
.venv\Scripts\python -m app.cli create-user <name>          # add a user (role admin by default)
.venv\Scripts\python -m app.cli set-password <name>         # change a password
.venv\Scripts\python -m app.cli import-tenders [file]       # import TED notices from JSON
.venv\Scripts\python -m app.cli fetch-ted [--days 7]        # import current SAP notices directly from TED
.venv\Scripts\python -m app.cli migrate                     # update the database tables
.venv\Scripts\python -m app.cli purge-expired               # delete people past their deletion date
.venv\Scripts\python -m app.cli load-demo-data              # add fictional sample data to an empty database
```

### Tests and code checks

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
```

On GitHub, the workflow `.github/workflows/backend.yml` runs the same checks on every push and pull request that
changes the backend (Python 3.13). A red check means a test or the lint failed; the log shows which.

## Structure

| Path | Purpose |
|---|---|
| `app/core/` | Settings, database, security, change log, shared scoring engine, paging and helpers |
| `app/auth/` | Users and sign-in |
| `app/tenders/` | Tenders, assessments, import with amended notices |
| `app/freelancers/` | Freelancer pool, staffing requests, proposals with scoring and margin |
| `app/recruiting/` | Jobs, candidates, applications with interview stages and scoring |
| `app/privacy/` | Deletion list and deletion of overdue records |
| `app/kpis/` | Performance indicators with the targets from the concept documents |
| `app/demo_data.py` | Fictional sample records for demonstrations |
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

JSON uses camelCase. Amounts in euros are numbers with at most two decimal places; the backend calculates them
exactly (as decimals), so 1200.10 − 950.05 − 49.95 − 0.10 is exactly 200. Lists support `limit` (up to 200) and
`offset` and return `items` and `total`.

**Edit protection.** Every record that can be changed returns a `version`, which goes up by one with each saved
change. Send the version you loaded with a PATCH (`{"owner": "Sales", "version": 3}`): if someone else saved a change
in the meantime, the answer is 409 and nothing is saved, so no one overwrites another person's work unnoticed. Reload
the record and apply the change again. Without `version` the last save wins. A tender's assessment has its own
`version` (0 until it is first saved), separate from the notice's.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks API and database |
| POST | `/api/v1/auth/token` | Signs in; returns an access token |
| GET | `/api/v1/auth/me` | The signed-in user |
| GET | `/api/v1/audit` | Change log, newest first; filters `entity`, `entityId` |
| GET | `/api/v1/overview` | Key figures for tenders, freelancers and recruiting |
| GET | `/api/v1/scorecards` | Criteria, weights and thresholds, for building rating forms |
| GET | `/api/v1/kpis` | Performance indicators for the last `days` (default 30), with targets |
| GET | `/api/v1/tenders` | Tenders by deadline; filters `q`, `status`, `kind`, `channel`, `favourite`, `openOnly` |
| POST | `/api/v1/tenders` | Adds an opportunity from another source; it gets the number `OPP-<n>` |
| PATCH, DELETE | `/api/v1/tenders/{id}` | Changes or deletes an opportunity entered by hand; TED notices answer 409 |
| GET | `/api/v1/tenders/{id}` | One tender with assessment and suggested decision |
| PATCH | `/api/v1/tenders/{id}/assessment` | Changes only the fields that are sent; ratings merge one by one |
| POST | `/api/v1/tenders/import` | Adds or updates TED notices; existing assessments are kept |
| POST | `/api/v1/tenders/fetch-ted` | Imports SAP notices of the last `days` (default 7, up to 90) directly from TED; administrators only |
| GET | `/api/v1/freelancers` | Freelancer pool by name; filters `q`, `profileType`, `poolStatus`, `sapModule`, `availableBy`, `availabilityStale` |
| POST | `/api/v1/freelancers` | Adds a freelancer |
| GET | `/api/v1/freelancers/{id}` | One freelancer |
| PATCH | `/api/v1/freelancers/{id}` | Changes only the fields that are sent |
| DELETE | `/api/v1/freelancers/{id}` | Erases the freelancer and their proposals |
| GET | `/api/v1/freelancers/{id}/proposals` | Requests the freelancer is proposed for |
| GET | `/api/v1/staffing-requests` | Staffing requests by start date; filters `status`, `tenderId` |
| POST | `/api/v1/staffing-requests` | Creates a request, optionally linked to a tender |
| GET | `/api/v1/staffing-requests/{id}` | The request with its proposals, best score first |
| PATCH, DELETE | `/api/v1/staffing-requests/{id}` | Changes or deletes a request; deleting removes its proposals |
| POST | `/api/v1/staffing-requests/{id}/proposals` | Proposes a freelancer (`freelancerId`) |
| PATCH, DELETE | `/api/v1/proposals/{id}` | Rates, updates or removes a proposal |
| GET | `/api/v1/jobs` | Jobs, newest first, with the number of candidates; filter `status` |
| POST | `/api/v1/jobs` | Creates a job |
| GET | `/api/v1/jobs/{id}` | The job with its applications, best score first |
| PATCH, DELETE | `/api/v1/jobs/{id}` | Changes or deletes a job; deleting removes its applications |
| POST | `/api/v1/jobs/{id}/applications` | Adds a candidate to the job's pipeline (`candidateId`) |
| GET | `/api/v1/candidates` | Candidates by name; filters `q`, `talentPool`, `roleInterest`, `expertise` |
| POST | `/api/v1/candidates` | Adds a candidate |
| GET, PATCH, DELETE | `/api/v1/candidates/{id}` | Reads, changes or erases a candidate and their applications |
| GET | `/api/v1/candidates/{id}/applications` | Jobs the candidate is in the pipeline for |
| PATCH, DELETE | `/api/v1/applications/{id}` | Rates, moves or removes an application |
| GET | `/api/v1/privacy/due` | People whose deletion date has passed or falls within `withinDays` (default 30) |
| POST | `/api/v1/privacy/purge` | Deletes everyone past their deletion date; administrators only |

| Status | Meaning |
|---|---|
| 401 | Not signed in or session expired |
| 403 | Administrator rights required |
| 404 | Unknown record |
| 502 | TED could not be reached or rejected the search |
| 409 | A record changed by someone else since you loaded it, a status change out of order, a TED notice changed by hand, the same freelancer proposed twice for one request, or the same candidate twice for one job |
| 422 | Invalid field or value; nothing is saved |

## Live TED import

`fetch-ted` (or `POST /api/v1/tenders/fetch-ted`) asks the public TED Search API
(`https://api.ted.europa.eu/v3/notices/search`, no key needed) for notices published in the last days and imports
them like a file import: repeat runs only update, and existing assessments are kept.

- The search is set by `APP_TED_QUERY` (default: SAP in Germany, Austria and Switzerland; calls for competition and
  prior information notices). `APP_TED_MAX_NOTICES` limits one run (default 500).
- TED's full-text search also finds notices that mention SAP only somewhere in the documents. Only notices with SAP
  in the title or procedure description are imported; the others are counted as `skippedWithoutSap`.
- Titles and descriptions are taken in German, otherwise English. Deadline is the earliest tender deadline of all
  lots (otherwise the deadline for requests to take part), in local time. Values are taken only in EUR.
- The suggested technical fit (0 to 5) is one point each for: SAP in the title (counts twice), an SAP product such
  as S/4HANA or SuccessFactors, a named module or topic, consulting or implementation work, and an IT services CPV
  code. `fitReasons` lists which rules applied. It is a starting point; the team's own rating decides.
- For a daily import, run `fetch-ted --days 2` as a scheduled task.

## Opportunities from other sources

TED notices come by import. Opportunities from supplier portals, project boards, partner networks, other public
portals or direct requests are entered by hand with `POST /api/v1/tenders`: `title` and `channel` are required;
`platform`, `buyer`, `description`, `deadline`, `valueEur`, `url` and `note` are optional. They get the same
assessment, scoring and register as TED notices, except the automatic technical fit, which only TED notices have.
Every tender shows its `channel`: `TED`, `Other public portal`, `Supplier portal`, `Project board`,
`Partner network` or `Direct contact`.

## Assessment fields

| Field | Values |
|---|---|
| `scores` | `technicalFit`, `references`, `capacity`, `commercial`, `strategic`: 0 to 5, or `null` if not rated |
| `status` | `Identified`, `Qualified`, `Bid/no-bid`, `Submitted`, `Negotiation`, `Won`, `Lost`, `No bid`; only in the order below |
| `blocker`, `owner`, `nextAction`, `lot`, `contact`, `eligibility` | Text |
| `mandatoryCriteriaMet`, `favourite` | true or false |
| `followUpOn` | Date |
| `sapModules` | List of text |
| `availableConsultants`, `revenuePotentialEur`, `marginPercent` | Numbers; margin from -100 to 100 |
| `nextStatuses` | Read only: the statuses the tender may move to next, for building the status choice |

### Status order

A tender moves forward through the bid process. A status change out of this order answers 409 and saves nothing of
that request.

| From | May move to |
|---|---|
| `Identified` | `Qualified`, `No bid` |
| `Qualified` | `Bid/no-bid`, `No bid`, back to `Identified` |
| `Bid/no-bid` | `Submitted`, `No bid`, back to `Qualified` |
| `Submitted` | `Negotiation`, `Won`, `Lost` |
| `Negotiation` | `Won`, `Lost`, back to `Submitted` |
| `Won`, `Lost` | Reopened to `Negotiation` only, to correct a result |
| `No bid` | Reopened to `Identified` |

`No bid` means the company decided not to bid; `Lost` means a submitted bid was not accepted. Only `Won` and
`Lost` count towards the win rate.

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
| `availabilityStale` | Read only: true when availability was never checked or not in the last 60 days (`APP_AVAILABILITY_CHECK_DAYS`) |

## Job and candidate fields

| Field | Values |
|---|---|
| Job: `title`, `roleLevel` | Required |
| `roleLevel`, `roleInterest` | `Junior Consultant`, `Consultant`, `Senior Consultant`, `Manager / Director`, `Solution Architect / Developer`, `Data Migration Expert`, `Cutover Manager`, `Process Consultant` |
| Job: `status` | `Open`, `On hold`, `Filled`, `Closed` |
| Job: `headcount` | 1 to 100 |
| Candidate: `name`, `legalBasis` | Required |
| `seniority` | `Junior`, `Professional`, `Senior`, `Lead` |
| `interest` | `Unknown`, `Low`, `Medium`, `High` |
| `talentPool` | true or false: keep in touch for later roles |
| `salaryExpectationEur` | Only if the candidate volunteers it |
| `legalBasis`, `privacyNoticeSentOn`, `retentionUntil` | As for freelancers |

## Application fields

| Field | Values |
|---|---|
| `scores` | `sapItExpertise`, `projectExperience`, `methodology`, `communication`, `teamwork`, `languages`, `motivation`, `certifications`: 1 to 5, or `null` |
| `stage` | `Identified`, `Prequalified`, `Contacted`, `Response`, `Initial interview`, `Technical interview`, `Management interview`, `Offer`, `Contract`, `Onboarding`, `Rejected`, `No interest`, `Follow-up`, `Talent pool` |
| `mandatoryRequirementsMet` | true or false |

## Proposal fields

| Field | Values |
|---|---|
| `scores` | `technicalExpertise`, `projectReferences`, `availability`, `commercialFit`, `communication`, `certifications`: 1 to 5, or `null` |
| `status` | `Identified`, `Contacted`, `Qualified`, `Submitted`, `Approved`, `Contracted`, `Completed`, `Rejected`, `On hold` |
| `mandatoryCriteriaMet` | true or false |
| `compliance` | `statusReview`, `agencyWorkReview`, `contractReview`, `clientApproval`, `privacyReview`, `evidenceReview`: true, false or `null`; merged one by one like ratings |
| `contractorDayRateEur`, `expensesPerDayEur`, `intermediaryFeePerDayEur` | EUR per day, 0 or more |
| `billingModel` | `Daily rate`, `Hourly rate`, `Fixed price` |
| `hoursPerDay`, `paymentTermsDays` | Numbers |

Responses add `score`, `commercials` (contribution per day and margin), `complianceCleared`, `openChecks` and
`readyForApproval`.

## Scoring

Points = sum of weight × rating ÷ maximum rating, up to 100. While criteria are open, the result is a range.

### Tenders

Ratings run from 0 to 5.

| Criterion | Weight |
|---|---|
| Technical fit | 30% |
| References and eligibility | 25% |
| Resources and availability | 20% |
| Commercial viability | 15% |
| Strategic value | 10% |

75 or more: consider bid. 60 to 74: escalate. Below 60: no bid. A blocker, unmet mandatory criteria, a passed
deadline or a technical fit of 0 always mean no bid.

### Freelancer proposals

Ratings run from 1 to 5.

| Criterion | Weight |
|---|---|
| Technical expertise | 30% |
| Project references | 25% |
| Availability / capacity | 15% |
| Daily rate / commercial fit | 15% |
| Communication / language | 10% |
| Certifications / methods | 5% |

80 or more: priority. Unmet mandatory criteria: not suitable. A proposal is ready for approval when the mandatory
criteria are met and all six compliance checks are cleared: independent status (status determination under
§ 7a SGB IV), no temporary agency work under the AÜG, contract, client approval, privacy and evidence.
Contribution per day = client rate − contractor rate − expenses − intermediary fee; margin = contribution ÷ client
rate, before overheads. All rates are per day.

### Candidates

Ratings run from 1 to 5.

| Criterion | Weight |
|---|---|
| SAP and IT expertise | 25% |
| Project experience | 20% |
| Methodological expertise | 10% |
| Communication | 10% |
| Teamwork | 10% |
| Language skills | 10% |
| Motivation and potential | 10% |
| Certifications | 5% |

Unmet mandatory requirements: not suitable. There is no fixed threshold; candidates are ranked by points.

The tool suggests; people decide.

## KPIs

`GET /api/v1/kpis?days=30` returns the indicators named in the three concept documents, each area with its targets.
Targets are the illustrative monthly planning values from the concepts, not benchmarks.

| Area | Indicators |
|---|---|
| Project acquisition | New opportunities by source; qualified, bids submitted, won, lost and no bid in the period (from the change log); win rate and open pipeline value |
| Freelancer sourcing | New and open requests, proposals per open request, days to the first proposal, average margin, availability to check |
| Recruiting | Identified, contacted, responses and response rate, initial and technical interviews, offers, hires, offer acceptance, time to hire |

Recruiting figures come from the stage history: every stage change of an application is stored with its date.
The history holds no personal data and is deleted with the application.

## Security

- Two roles: `admin` (default) and `member`. Only administrators can run deletions.
- Passwords are stored as scrypt hashes, at least 12 characters.
- Sign-in tokens are signed with `APP_SECRET_KEY` and expire after 8 hours (`APP_TOKEN_MINUTES`).
- Every change is logged with the user and the time. For freelancers, candidates, proposals and applications the
  log stores only which fields changed, never the values, so deleting a person leaves no personal data behind.
- Every freelancer and candidate needs a legal basis and gets a deletion date, by default 180 days after creation
  (`APP_RETENTION_DAYS`). The period is to be confirmed by the data protection officer.

## Known limitations

- Local use only: no HTTPS and no login rate limiting yet. Do not expose the services to a network.
- The live TED import runs when started (command or endpoint); it is not scheduled by the application itself.
- Deletion is triggered by an administrator or by running `purge-expired`, for example as a daily scheduled task.
  It does not run on its own yet.
- SQLite has no exact decimal type: amounts are stored as floating point and read back rounded to whole cents,
  which is exact for the allowed range. A PostgreSQL database stores them as exact `NUMERIC(12, 2)`.
- Both roles have full access to all three areas, except deletion runs. Finer roles can be added later.
