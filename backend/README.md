# AI Resume & Job Search Agent

A Python backend and terminal application for Pakistan-focused job searches. It extracts a text-based PDF with PyMuPDF, parses the resume and proposes search queries through OpenRouter, and uses LangGraph to coordinate platform searches, normalization, deduplication and ranking.

## Setup

Install Python 3.11 or newer and UV. From this directory, run the following PowerShell commands.

```powershell
uv sync --locked
Copy-Item .env.example .env
```

Set `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` in `.env`. Select an OpenRouter model that supports structured JSON schema output. The default `OPENROUTER_BASE_URL` is `https://openrouter.ai/api/v1`. The application starts without credentials and returns a configuration error for PDF analysis and the full agent until credentials are set. Searches with an existing profile can use explicit queries or fall back to the candidate's titles and skills. [OpenRouter structured outputs](https://openrouter.ai/docs/features/structured-outputs)

Resume analysis sends extracted PDF text, including contact details when present, to OpenRouter. Query generation excludes the dedicated name, email and phone fields. Use a local or otherwise trusted deployment for this MVP. The API has no account authentication. The CLI saves the last completed search in `data/results/latest.json`, excluding the parsed candidate profile. API data persists across restarts when PostgreSQL is configured.

## PostgreSQL storage

Create a PostgreSQL database and set its connection URL in the backend's `.env` file.

```dotenv
DATABASE_URL=postgresql://rolepilot:YOUR_PASSWORD@127.0.0.1:5432/rolepilot
```

The database role needs permission to create tables and indexes in its schema on first use. Restart FastAPI after setting `DATABASE_URL`. The backend creates the resume and search-report tables on the first storage operation. With no URL, it uses temporary in-process storage. If a configured database is unreachable, resume and report operations return a service error.

A stored resume includes the extracted profile, filename and unique search queries. An upload with the same `resume_id` replaces the profile and activates only the new resume queries. Earlier unique queries remain stored as history. The PDF itself is not stored. Completed API search reports are recorded in PostgreSQL, including the associated resume ID for resume-based searches. The browser stores the resume identifier so that it can reload the profile and search without the PDF. Bookmarks and preferences remain browser-local. There is no account sync across browsers.


## Terminal

```powershell
uv run python run.py
uv run python run.py --resume 'C:/path/to/resume.pdf'
uv run python run.py --menu
uv run python run.py --jobs 'C:/path/to/postings.json'
```

The default run uses the included fictional sample resume. The menu can analyze the chosen resume, search with the profile, run the complete workflow, and reopen the latest CLI report. Ranked results are displayed up to 10 by default. The platform table shows each manual destination and its suggested query.

To score additional postings you collected, save them as a JSON array with these fields.

| Field | Type | Required |
|---|---|---|
| `title`, `url` | Strings with a job title and HTTP(S) posting URL | Yes |
| `platform`, `company`, `location`, `description`, `education_requirement` | Strings | No |
| `required_skills`, `preferred_skills` | Arrays of strings | No |
| `min_years` | Non-negative number | No |
| `remote` | Boolean | No |

The application labels submitted postings as `manual`. It reads the provided posting text and never fetches the posting URL.

## Platform access

RolePilot reads official public employer feeds, from Greenhouse, Lever, Ashby, and Workable, with optional approved employer JSON-LD pages. Indeed and LinkedIn remain manual sources. See the [hybrid discovery guide](docs/HYBRID_DISCOVERY.md).

## API

```powershell
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [Swagger UI](http://127.0.0.1:8000/docs) or retrieve the [OpenAPI schema](http://127.0.0.1:8000/openapi.json).

| Method and path | Request and response |
|---|---|
| `GET /api/v1/health` | Application health and whether OpenRouter credentials and model are configured |
| `POST /api/v1/resume/analyze` | Multipart `file` plus optional `resume_id`, returns the parsed profile |
| `GET /api/v1/resume/{resume_id}` | Load the saved resume profile |
| `POST /api/v1/jobs/search` | JSON with exactly one of `profile` or `resume_id`, plus optional `queries` and `jobs`. Each query has `keywords` and optional `location` |
| `POST /api/v1/agent/run` | Multipart `file` with optional `jobs` JSON array in a form field, accepts an optional `resume_id`, returns the saved resume ID, profile and search report |
| `GET /api/v1/jobs/results` | Latest API search report, optionally scoped with `resume_id`. Returns 404 before a search completes |

```powershell
curl.exe -F "file=@data/resumes/sample_resume.pdf" http://127.0.0.1:8000/api/v1/resume/analyze
```

Example profile-based search that works without OpenRouter credentials.

```powershell
$body = @{ profile = @{ skills = @('Python', 'FastAPI'); location = 'Lahore' }; queries = @(@{ keywords = 'Python Backend Engineer'; location = 'Lahore' }) } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/jobs/search -ContentType 'application/json' -Body $body
```

PDF defaults are 5 MiB, 20 pages and 30,000 extracted characters. Settings include `MAX_PDF_BYTES`, `MAX_PDF_PAGES`, `MAX_RESUME_CHARS`, `MAX_QUERIES`, `CLI_RESULT_LIMIT`, `PLATFORM_TIMEOUT` and `LLM_TIMEOUT`. Image-only and password-protected PDFs are rejected. Temporary storage retains the most recent 100 resumes.

## Ranking

The deterministic score is a weighted average of available factors on a 0–100 scale. Defaults are skills 40, experience 25, education 10, title 15 and location 10. Set variables such as `MATCH_WEIGHTS__SKILLS=50` to tune the weights. Missing listing education or location details are omitted from the applicable denominator. A required skill contributes three times as much as a preferred skill. The score uses skill aliases, overlap with job titles and descriptions, years of experience where specified, degree terms, location and remote preferences. Each result includes the factors and evidence used to calculate the score. Limited listing information can still yield a high score on the factors available, so review the evidence and concerns alongside the number.

## Tests

```powershell
uv run --locked python -m pytest -q
```

The tests cover PDF extraction and validation, a mocked OpenRouter HTTP exchange, LinkedIn and Indeed search links, isolated platform failures and timeouts, deduplication, ranking, API and terminal workflows. Live OpenRouter verification requires your credentials and selected model.

[Implementation and website flow](docs/IMPLEMENTATION.md)
