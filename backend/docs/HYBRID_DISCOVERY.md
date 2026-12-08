# Hybrid Pakistan job discovery

RolePilot queries independent sources concurrently, verifies individual postings, normalizes the result, and then uses the existing deduplication and 0–100 matching pipeline. FastAPI persists completed reports to the configured PostgreSQL store. The homepage shows individual cards first and places browser searches and source messages under **Sources and manual searches**.

## Source configuration

Set these optional board overrides in `backend/.env` and restart FastAPI.

```dotenv
CAREER_BOARDS=["podium81","joblogic"]
LEVER_BOARDS=["circadiahealth","USMobile"]
ASHBY_BOARDS=["AdalFi","tajir","kodifly"]
WORKABLE_BOARDS=["pakistan-single-window"]
CAREER_PAGE_URLS=[]
ENABLE_NJP=false
```

| Source | Behavior |
|---|---|
| Official employer boards | Reads the public Greenhouse Job Board API for configured board tokens. Podium and Joblogic are defaults with known Pakistan roles. No employer API token is required. |
| Lever, Ashby, Workable | Read official public employer posting feeds. No API key is required. Configure board IDs from the employer’s public careers page. |
| Employer JSON-LD | Add exact individual HTTPS posting URLs to `CAREER_PAGE_URLS` only after checking the site’s terms and getting permission where required. The adapter observes robots rules, spaces requests by origin, and accepts a single `JobPosting` entry on the requested page. Redirects and blocked pages are excluded. |
| Indeed and LinkedIn | Return manual search links. Approved listing feeds are not configured. |
| NJP | Off by default. Set `ENABLE_NJP=true` to include the official government vacancy search as a manual option. |
| Rozee and Mustakbil | No automated integration. Permitted listing access was not verified for Rozee. Mustakbil’s terms restrict automated extraction. |

Search result snippets, listing indexes, and generic search URLs are never converted to individual vacancies. The engine filters auto-discovered roles by evidence of Pakistan location and junior or internship eligibility. Coverage is limited to configured public employer boards and explicitly approved HTML pages. Missing criteria or uncertain eligibility can reduce coverage.

## Normalized posting fields

The existing `job.url`, `platform` and `source` fields remain compatible with prior matches. `platform` identifies the original posting source. `source` records provenance such as live, cached, or manually supplied.

- `job_id` is a stable digest of the canonical job URL for verified discovered jobs. `source_job_id` retains a provider ID when supplied, alongside the existing `external_id`.
- `job_url` identifies the original vacancy. `application_url` is the provider-declared application destination when available. `application_type` is `direct`, `job_page`, or `unknown`.
- `requires_login` remains null unless known. `required_documents` is empty when no structured requirement is available. `application_status` starts at `not_started`.
- `last_verified_at` records the successful feed or detail check. `is_active` represents published visibility with no explicit expiry at verification time. `posted_at` is present only if supplied by the source.
- `salary` preserves reported JSON-LD data. When numeric amounts and currency are present, the API exposes `salary_min`, `salary_max` and `salary_currency` for clients. `required_skills` is populated only when provided as structured job data.

An official public feed verifies that the posting is published. A Greenhouse application link is its official vacancy page and application surface. Cross-origin application links declared by approved HTML pages are validated as public HTTPS URLs but are not fetched automatically. When no separate application URL is available, the frontend links to the verified vacancy itself. RolePilot does not log in, fill forms, or submit applications. Future submission must be a separate workflow with explicit user approval.

## Verification

From `backend/` run `uv run python -m pytest -q` for endpoint, matching, provider contract, robots, expiration, invalid URL, and partial failure tests. Set `RUN_LIVE_DISCOVERY=1` to run the real public Greenhouse test; it checks Pakistan vacancies and confirms application destinations against live detail responses. The same live flag checks actual Lever, Ashby, and Workable postings, including Pakistan location and direct-link metadata. HTML contract tests use fixtures and do not grant permission to crawl other sites.

Sources: [Greenhouse Job Board API](https://docs.greenhouse.io/job-board.html), [Podium board](https://job-boards.greenhouse.io/podium81), [Joblogic board](https://job-boards.greenhouse.io/joblogic), [Lever Postings API](https://github.com/lever/postings-api) and [Ashby Job Postings API](https://developers.ashbyhq.com/docs/public-job-posting-api), [Mustakbil terms](https://www.mustakbil.com/about/terms), and [NJP help](https://njp.gov.pk/help).
