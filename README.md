# ResumeAi

ResumeAi is a résumé-based job discovery app for Pakistan. Upload a text-based PDF to find internships, graduate programmes, and junior roles using your experience, projects, and skills. Results include match explanations and links to individual postings or application pages when the source provides them.

## What it does

- Extracts a structured profile from a PDF using OpenRouter. If the model times out, local extraction can recover recognizable job titles and skills.
- Generates multiple searches using résumé evidence, with Pakistan-wide coverage by default.
- Searches employer feeds in parallel, filters for Pakistan and early-career roles, deduplicates postings, and ranks the results.
- Reuses a saved résumé profile and supports PDF replacement. Set up PostgreSQL to keep profiles and search history across backend restarts.
- Offers two Next.js interfaces. The newer ResumeAi interface includes an interactive WebGL island, a filterable job carousel, and save and dismiss controls.

## Repository layout

| Folder | Purpose |
| --- | --- |
| [backend/](backend/) | Python, FastAPI, LangGraph, OpenRouter, job adapters, and PostgreSQL storage |
| [frontend/](frontend/) | Original RolePilot web interface |
| [frontend_new/](frontend_new/) | ResumeAi interface built with Next.js, TypeScript, Three.js, and React Three Fiber |

## Quick start

Install Python 3.11 or newer, [uv](https://docs.astral.sh/uv/), and Node.js 20.9 or newer with npm. The commands below assume Windows PowerShell and start from the repository root. Open a separate terminal for each service you run.

### 1. Start the backend

```powershell
cd backend
Copy-Item .env.example .env
uv sync --locked
uv run --locked python dev.py
```

Set the following values in `backend/.env` before uploading your first résumé. If the file already exists, edit it directly.

| Variable | Purpose |
| --- | --- |
| `OPENROUTER_API_KEY` | Your OpenRouter key |
| `OPENROUTER_MODEL` | Model ID from your OpenRouter account. Choose a model that supports structured JSON output. |
| `OPENROUTER_BASE_URL` | Defaults to `https://openrouter.ai/api/v1` |
| `DATABASE_URL` | Optional PostgreSQL connection string. Unset or blank uses in-memory storage. |

FastAPI runs at [http://127.0.0.1:8000](http://127.0.0.1:8000). See [Swagger UI](http://127.0.0.1:8000/docs) for the API contract. When configured, the backend creates its résumé and search-report tables on first use. The database account needs permission to create those tables.

### 2. Start the ResumeAi frontend

```powershell
cd frontend_new
npm ci
npm run dev
```

Open [http://localhost:3001](http://localhost:3001). To use another FastAPI host, set `NOVA_API_ORIGIN` in `frontend_new/.env.local` before starting Next.js. Example:

```dotenv
NOVA_API_ORIGIN=http://127.0.0.1:8000
```

### 3. Optional original frontend

```powershell
cd frontend
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). This frontend supports `NEXT_PUBLIC_API_BASE_URL` in `frontend/.env.local` for a custom backend origin. Both frontends can run together and use the same backend.

## How résumé matching works

1. Upload a text-based PDF. Default limits are 5 MiB and 20 pages. Scanned or password-protected PDFs need to be converted to a readable PDF before upload.
2. The agent extracts experience, skills, and projects, then prepares role- and skill-based queries.
3. The adapters fetch published jobs and check location and early-career evidence. The agent deduplicates and ranks the results using candidate skills, responsibilities, experience, title relevance, and industry evidence.
4. Open a job card for details and use its application or posting link. Use **Find my matches** in the new frontend to search again using the stored résumé. Use **Replace PDF** to update the profile.

The newer frontend labels its initial sample cards and market analytics as illustrative. Searches and résumé uploads load actual results from the backend.

## Job sources

| Source | Result type |
| --- | --- |
| Greenhouse and configured employer career pages | Individual postings from public employer sources |
| Lever, Ashby, Workable, SmartRecruiters, and Recruitee | Individual postings from configured public employer boards |
| LinkedIn and Indeed Pakistan | Manual search links |
| DuckDuckGo | Manual search links. The Instant Answer endpoint supplies informational responses. |
| NJP | Optional manual search links, enabled with `ENABLE_NJP=true` |

Configure board identifiers using `CAREER_BOARDS`, `LEVER_BOARDS`, `ASHBY_BOARDS`, `WORKABLE_BOARDS`, `SMARTRECRUITERS_BOARDS`, and `RECRUITEE_BOARDS`. Use JSON arrays for these environment variables. Configured feeds determine coverage, so job counts vary by employer inventory, role, and active filters.

## API overview

All endpoints are under `/api/v1`.

| Method and route | Purpose |
| --- | --- |
| `GET /health` | Check health and whether OpenRouter is configured |
| `POST /resume/analyze` | Extract and save a résumé profile from a multipart PDF upload |
| `GET /resume/{resume_id}` | Retrieve a saved profile |
| `POST /agent/run` | Upload and analyze a PDF, search sources, and return ranked matches |
| `POST /jobs/search` | Search using a saved résumé ID or supplied profile |
| `GET /jobs/results` | Retrieve the latest report, optionally scoped by résumé ID |

## Tests and builds

Run each command from the corresponding folder.

| Folder | Validation |
| --- | --- |
| `backend/` | `uv run --locked python -m pytest -q` |
| `frontend/` | `npm test` and `npm run build` |
| `frontend_new/` | `npm run build` |

Backend tests for live source discovery are opt-in with `RUN_LIVE_DISCOVERY=1`. The PostgreSQL persistence test uses `TEST_DATABASE_URL`, which should point to a disposable database. To regenerate the 3D model from `frontend_new/`, run `node scripts/build-island.mjs`.

## Publishing to GitHub

Keep real `.env` files, API keys, database credentials, and personal résumés out of the repository. Commit environment templates, lockfiles, source files, and the bundled 3D assets. Keep the local backend private until you add authentication and access controls for stored résumé profiles and reports.

## Project documentation

- [Backend setup and CLI](backend/README.md)
- [Implementation and application flow](backend/docs/IMPLEMENTATION.md)
- [Job discovery architecture](backend/docs/HYBRID_DISCOVERY.md)
- [ResumeAi frontend run guide](frontend_new/README.md)
- [ResumeAi design and interactions](frontend_new/DESIGN.md)
