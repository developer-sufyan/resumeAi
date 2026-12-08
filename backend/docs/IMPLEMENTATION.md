# RolePilot implementation guide

RolePilot reads a text-based PDF résumé, extracts a structured profile, derives Pakistan-focused job searches, and stores the profile and search history. The homepage handles upload, repeat searches, pagination, bookmarks, and direct application links for individual postings.

**Current source behavior.** Official employer boards can supply individual Pakistan listings. Greenhouse, Lever, Ashby, and Workable provide key-free public employer feeds. LinkedIn, Indeed Pakistan, and optional NJP supply manual links. See the [Hybrid discovery guide](HYBRID_DISCOVERY.md) for source coverage and configuration.

## Project structure

```text
resumeAi/
├── backend/
│   ├── docs/IMPLEMENTATION.md
│   ├── .env.example
│   ├── pyproject.toml / uv.lock
│   ├── app/
│   │   ├── main.py             FastAPI factory
│   │   ├── api/v1/             Health, résumé, agent, and jobs endpoints
│   │   ├── agents/             LangGraph state, nodes, and subgraphs
│   │   ├── core/               Settings, errors, logging, and OpenRouter
│   │   ├── schemas/            Pydantic API and domain models
│   │   ├── services/           Search, matching, and persistence
│   │   └── tools/              PDF extraction and source adapters
│   ├── data/resumes/           CLI default résumé location
│   ├── tests/
│   ├── dev.py                  Reloading FastAPI entry point
│   └── run.py                  Terminal workflow
└── frontend/
    ├── next.config.mjs         Backend proxy
    ├── package.json / package-lock.json
    ├── src/
    │   ├── app/                Next.js routes and styles
    │   ├── components/         Homepage, cards, and workspace
    │   ├── hooks/              Upload and search state
    │   ├── lib/                API client and Zod contracts
    │   └── services/           Résumé and job API calls
    └── tests/
```

## Local setup

Use Python 3.11+, UV, and Node.js 22 LTS with npm. PostgreSQL is required for durable API storage. OpenRouter credentials and a model that supports structured output are required for PDF analysis.

### Backend

From the project root in PowerShell:

```powershell
Set-Location .\backend
uv sync --locked
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set the following values in `backend/.env`. Replace the placeholders and keep credentials out of Git and frontend configuration.

```dotenv
OPENROUTER_API_KEY=YOUR_KEY
OPENROUTER_MODEL=YOUR_STRUCTURED_OUTPUT_MODEL
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
DATABASE_URL=postgresql://rolepilot:YOUR_PASSWORD@127.0.0.1:5432/rolepilot
```

For hosted PostgreSQL, use the provider’s connection string. The database role needs permission to create the application tables and index on first use and read and write them afterward.

```powershell
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

`uv run python dev.py` is the equivalent development entry point. Open [Swagger UI](http://127.0.0.1:8000/docs) for the generated API contract.

### Frontend

In a second PowerShell terminal from the project root:

```powershell
Set-Location .\frontend
npm ci
npm run dev
```

Open [RolePilot](http://localhost:3000). The browser calls `/backend-api/*` on Next.js. The rewrite forwards to FastAPI’s `/api/v1/*`. The upstream defaults to `http://localhost:8000`, resolved to `127.0.0.1` by the rewrite. To change it, set `NEXT_PUBLIC_API_BASE_URL` in `frontend/.env.local` and restart Next.js.

| Configuration | Default |
|---|---|
| `MAX_PDF_BYTES`, `MAX_PDF_PAGES`, `MAX_RESUME_CHARS` | 5 MiB, 20 pages, 30,000 characters |
| `MAX_QUERIES` | 4 newly generated queries. Stored queries can extend replacement and repeat searches |
| `LLM_TIMEOUT`, `PLATFORM_TIMEOUT` | 45 seconds per model request, 12 seconds per adapter |
| `CLI_RESULT_LIMIT` | 10 displayed terminal results |
| Next.js proxy timeout / browser API timeout | 205 seconds / 210 seconds |

The browser accepts up to 10 MiB before submission. Set `MAX_PDF_BYTES=10485760` if FastAPI should use the same byte limit.

## Complete website flow

```mermaid
flowchart TD
  A["Choose or drop PDF"] --> B["POST /api/v1/agent/run"]
  B --> C["Validate PDF and extract text"]
  C --> D["Parse profile with OpenRouter"]
  D --> E["Generate queries grounded in the current resume"]
  E --> F["Run employer and manual discovery in parallel"]
  F --> G["Normalize, deduplicate, score, and rank supplied jobs"]
  G --> H["Save profile, queries, and report"]
  H --> I["Jobs for you: cards or source-aware empty state"]
  J["Return in same browser"] --> K["Restore profile by saved resume ID"]
  K --> L["Find jobs from my resume"]
  L --> M["POST /api/v1/jobs/search with saved ID"]
  M --> F
```

### Upload a résumé

1. The homepage checks the file extension, size, and `%PDF-` header. It sends multipart `file` to `/backend-api/agent/run` and shows upload and analysis status.
2. FastAPI validates the PDF and PyMuPDF extracts text. Scans without extractable text and encrypted PDFs are rejected.
3. OpenRouter parses the extracted text into profile data including skills, experience, education, projects, and available preferences. Missing information is represented as null or an empty collection.
4. The agent derives role, skill, and location queries. It falls back to résumé-derived titles or skills if query generation fails. All enabled adapters run concurrently and report their status independently.
5. Discovered jobs go through normalization, validation, deduplication, scoring, and ranking. Supplied jobs use the existing ranking contract. The API records the report, then returns the résumé ID, profile, search criteria, source statuses, matches, and warnings.
6. The homepage displays **Jobs for you** and the search criteria. It displays up to eight matches per page, with Previous and Next when needed. Each available card shows the role, source, location, job type and salary when provided, a bookmark, and an **Apply now** link to the job URL.

### Return, search again, or replace the PDF

- The browser stores a résumé ID in local storage. On a later visit, it uses `GET /api/v1/resume/{resume_id}` to load the profile. A session-storage résumé cache supports the current tab.
- **Find jobs from my resume** sends `resume_id` to `POST /api/v1/jobs/search`. The backend uses stored keywords when present, without re-uploading or re-parsing the PDF. A new search updates the report and resets pagination.
- **Replace PDF** sends the current résumé ID with the new PDF. The backend replaces the profile and filename on the same record, activates queries from the replacement résumé, and preserves older unique keywords as history. Deduplication checks normalized keywords and location together. The same term for two different cities remains two queries.
- **Saved** opens bookmarked cards. Bookmarks and preferences are browser-local.

| Frontend route | Purpose |
|---|---|
| `/` and `/dashboard` | Résumé upload, search, results, and saved tab |
| `/jobs` | Redirects to the homepage upload section |
| `/resume` | Dedicated résumé management and analysis |
| `/profile` | Extracted profile details |
| `/saved-jobs` | Dedicated bookmark view |
| `/settings` | Browser preferences and backend health |

## Backend mechanics

- The [LangGraph entry point](../app/agents/graph.py) selects the PDF flow or existing-profile flow. Its subgraphs handle résumé processing, source search, and ranking. [Workflow nodes](../app/agents/nodes.py) implement the individual operations.
- The [search service](../app/services/job_search_service.py) registers [official employer boards](../app/tools/job_platforms/company_careers.py), [Lever, Ashby, and Workable](../app/tools/job_platforms/public_job_boards.py), [Indeed](../app/tools/job_platforms/indeed.py) and [LinkedIn](../app/tools/job_platforms/linkedin.py). Each adapter receives the same queries and a timeout or error in one source does not stop the other.
- The [deduplication service](../app/services/deduplication_service.py) compares canonical URLs and normalized company, title, and location when those fields are present. It prefers more informative listings.
- The [matching service](../app/services/matching_service.py) scores jobs from 0 to 100 using skills, experience, education, title, and location. Default weights are 40, 25, 10, 15, and 10. Required skills carry more weight than preferred skills. Each match contains an explanation and matching and missing skills. Ranking sorts by descending score.
- The [PostgreSQL store](../app/services/postgres_store.py) creates tables on first storage use. Saving a résumé and its accompanying report is transactional. It sets the statement timeout within the transaction so it works with the configured PostgreSQL pooler.

## Data and privacy

| Record | Storage |
|---|---|
| Extracted profile, filename, normalized query collection, update timestamp | `rolepilot_resumes` in PostgreSQL |
| Completed API search reports and associated résumé ID when available | `rolepilot_search_reports` in PostgreSQL |
| Résumé ID, bookmarks, preferences | Browser local storage |
| Temporary résumé cache | Browser session storage |
| Original PDF | Request and browser memory during use |
| Last CLI report | `backend/data/results/latest.json` when saved by the CLI |

Without `DATABASE_URL`, FastAPI uses a temporary store that retains up to 100 résumés. If a configured database is unavailable, storage operations return `503`. The health endpoint indicates whether FastAPI responds and OpenRouter is configured. A résumé lookup exercises the database connection.

Extracted résumé text goes to OpenRouter and may contain contact information. Query generation excludes the dedicated name, email, and phone fields. There are no user accounts or authentication, so use this application locally or in a trusted environment. Treat résumé IDs as private. An unscoped latest-results request returns the newest report across the backend.

## API reference

Base URL is `http://127.0.0.1:8000/api/v1`.

| Endpoint | Request | Response |
|---|---|---|
| `GET /health` | None | `status` and `llm_configured` |
| `POST /resume/analyze` | Multipart `file` and optional `resume_id` | Stored ID, profile, and filename |
| `GET /resume/{resume_id}` | Résumé UUID | Stored ID, profile, and filename |
| `POST /agent/run` | Multipart `file`, optional `resume_id` and `jobs` JSON array | Résumé ID, profile, and search report |
| `POST /jobs/search` | JSON with either `resume_id` or `profile`, plus optional `queries` and `jobs` | Search report |
| `GET /jobs/results` | Optional `resume_id` query parameter | Latest report for the requested scope |

A report includes `created_at`, `queries`, `platforms`, `matches`, and `warnings`. Each match embeds an individual `job` with its title, source, and HTTP(S) URL. API callers can supply up to 100 postings in a request. The eight-card page size only affects how the frontend displays the returned matches.

### API walkthrough in PowerShell

```powershell
$api = 'http://127.0.0.1:8000/api/v1'
$pdf = 'C:\path\to\resume.pdf'
$run = curl.exe --fail-with-body -sS -F "file=@$pdf;type=application/pdf" "$api/agent/run" | ConvertFrom-Json
$resumeId = $run.resume_id
Invoke-RestMethod "$api/resume/$resumeId"

$body = @{ resume_id = $resumeId } | ConvertTo-Json
Invoke-RestMethod "$api/jobs/search" -Method Post -ContentType 'application/json' -Body $body
Invoke-RestMethod "$api/jobs/results?resume_id=$resumeId"

$replacement = 'C:\path\to\updated-resume.pdf'
curl.exe --fail-with-body -sS -F "file=@$replacement;type=application/pdf" -F "resume_id=$resumeId" "$api/agent/run"
```

## Testing and troubleshooting

From `backend/` run `uv run python -m pytest -q`. From `frontend/` run `npm test`. For the [PostgreSQL persistence test](../tests/test_persistence.py), set `TEST_DATABASE_URL` to a disposable PostgreSQL database and run `uv run python -m pytest tests/test_persistence.py -q`. The test writes synthetic records and verifies recovery through a fresh FastAPI instance.

| Symptom | Check |
|---|---|
| Frontend could not connect | Compare `/api/v1/health` on port 8000 and `/backend-api/health` on port 3000. Check the Next.js upstream setting. |
| Model configuration or extraction error | Verify OpenRouter key, model, and structured-output support. For PDF errors, check byte, page, encryption, and text limits. |
| Health succeeds but résumé lookup returns `503` | Check the PostgreSQL DSN, network access, and permissions. Health does not probe the database. |
| Saved résumé is unavailable after restart | Confirm PostgreSQL is configured and reachable and use the same browser profile. |
| Criteria appear but there are no individual listings | Inspect `platforms` in the report. Manual sources provide browser links. Check the source messages for feed failures or search limits. |
| Old keywords remain after replacement | Earlier unique criteria are retained as history. Search uses the most recent résumé profile and active queries. |

The terminal workflow is available from `backend/` with `uv run python run.py --menu`. See the [backend README](../README.md) and [frontend README](../../frontend/README.md) for component-specific notes.

