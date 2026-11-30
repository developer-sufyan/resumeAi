# AI Resume & Job Search Agent

A Python backend and terminal application for Pakistan-focused job searches. It extracts a text-based PDF with PyMuPDF, parses the resume and proposes search queries through OpenRouter, and uses LangGraph to coordinate platform searches, normalization, deduplication and ranking.

## Setup

Install Python 3.11 or newer and UV. From this directory, run the following PowerShell commands.

```powershell
uv sync --locked
Copy-Item .env.example .env
```

Set `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` in `.env`. Select an OpenRouter model that supports structured JSON schema output. The default `OPENROUTER_BASE_URL` is `https://openrouter.ai/api/v1`. The application starts without credentials and returns a configuration error for PDF analysis and the full agent until credentials are set. Searches with an existing profile can use explicit queries or fall back to the candidate's titles and skills. [OpenRouter structured outputs](https://openrouter.ai/docs/features/structured-outputs)

Resume analysis sends extracted PDF text, including contact details when present, to OpenRouter. Query generation excludes the dedicated name, email and phone fields. Use a local or otherwise trusted deployment for this MVP. The API uses a process-wide latest-results store and has no authentication. The CLI saves the last completed search in `data/results/latest.json`, excluding the parsed candidate profile. API memory resets when the process restarts.

## Terminal

```powershell
uv run python run.py
uv run python run.py --resume 'C:/path/to/resume.pdf'
uv run python run.py --menu
uv run python run.py --jobs 'C:/path/to/postings.json'
```

The default run uses the included fictional sample resume. The menu can analyze the chosen resume, search with the profile, run the complete workflow, and reopen the latest CLI report. Ranked results are displayed up to 10 by default. The platform table shows each manual destination and its suggested query.

For scored results, collect real postings manually and save them as a JSON array with these fields.

| Field | Type | Required |
|---|---|---|
| `title`, `url` | Strings with a job title and HTTP(S) posting URL | Yes |
| `platform`, `company`, `location`, `description`, `education_requirement` | Strings | No |
| `required_skills`, `preferred_skills` | Arrays of strings | No |
| `min_years` | Non-negative number | No |
| `remote` | Boolean | No |

The application labels submitted postings as `manual`. It reads the provided posting text and never fetches the posting URL. Automated adapters can supply `live` or `cached` listings through the same `Job` schema. The built-in adapters currently produce links only, so a run with no provided listings has no ranked jobs.

## Platform access

| Platform | Built-in behavior | Access review |
|---|---|---|
| Rozee.pk | Manual browser search page | No permitted public listing API was verified. The automated fetch of the search page returned HTTP 403. [Rozee terms](https://www.rozee.pk/site/termsConditions) |
| Mustakbil.com | Manual Pakistan jobs page | The terms prohibit automated extraction. [Mustakbil terms](https://www.mustakbil.com/about/terms) |
| Indeed Pakistan | Manual search URL with keywords and location | API use is tied to an approved integration. [Indeed developer agreement](https://docs.indeed.com/legal-terms/developer-agreement) |
| LinkedIn Jobs | Manual search URL with keywords and location | Automated extraction requires written authorization. [LinkedIn Jobs terms](https://www.linkedin.com/legal/jobs-terms-conditions) |
| National Jobs Portal | Manual portal link | No permitted public listing API was verified. The portal documents searching through its website. [NJP help](https://njp.gov.pk/help) |

Each adapter implements `BaseJobAdapter` and runs concurrently with an individual timeout. Register additional authorized adapters through the `JobAgent` constructor. The workflow consumes the same result contract regardless of platform. Built-in manual adapters make zero platform requests.

## API

```powershell
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [Swagger UI](http://127.0.0.1:8000/docs) or retrieve the [OpenAPI schema](http://127.0.0.1:8000/openapi.json).

| Method and path | Request and response |
|---|---|
| `GET /api/v1/health` | Application health and whether OpenRouter credentials and model are configured |
| `POST /api/v1/resume/analyze` | Multipart `file`, returns `resume_id` and `profile` |
| `POST /api/v1/jobs/search` | JSON with exactly one of `profile` or `resume_id`, plus optional `queries` and `jobs`. Each query has `keywords` and optional `location` |
| `POST /api/v1/agent/run` | Multipart `file` with optional `jobs` JSON array in a form field, returns the profile and search report |
| `GET /api/v1/jobs/results` | Latest API search report. Returns 404 before a search completes |

```powershell
curl.exe -F "file=@data/resumes/sample_resume.pdf" http://127.0.0.1:8000/api/v1/resume/analyze
```

Example profile-based search that works without OpenRouter credentials.

```powershell
$body = @{ profile = @{ skills = @('Python', 'FastAPI'); location = 'Lahore' }; queries = @(@{ keywords = 'Python Backend Engineer'; location = 'Lahore' }) } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/jobs/search -ContentType 'application/json' -Body $body
```

PDF defaults are 5 MiB, 20 pages and 30,000 extracted characters. Settings include `MAX_PDF_BYTES`, `MAX_PDF_PAGES`, `MAX_RESUME_CHARS`, `MAX_QUERIES`, `MAX_JOBS_PER_PLATFORM`, `CLI_RESULT_LIMIT`, `PLATFORM_TIMEOUT` and `LLM_TIMEOUT`. Image-only and password-protected PDFs are rejected. Resume identifiers are retained for the most recent 100 analyses in each API process.

## Ranking

The deterministic score is a weighted average of available factors on a 0–100 scale. Defaults are skills 40, experience 25, education 10, title 15 and location 10. Set variables such as `MATCH_WEIGHTS__SKILLS=50` to tune the weights. Missing listing education or location details are omitted from the applicable denominator. A required skill contributes three times as much as a preferred skill. The score uses skill aliases, overlap with job titles and descriptions, years of experience where specified, degree terms, location and remote preferences. Each result includes the factors and evidence used to calculate the score. Limited listing information can still yield a high score on the factors available, so review the evidence and concerns alongside the number.

## Tests

```powershell
uv run --locked python -m pytest -q
```

The tests cover PDF extraction and validation, a mocked OpenRouter HTTP exchange, all five manual adapters, isolated platform failures and timeouts, deduplication, ranking, API and terminal workflows. Live OpenRouter verification requires your credentials and selected model.
