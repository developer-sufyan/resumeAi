# RolePilot frontend

RolePilot is a responsive Next.js App Router dashboard for resume analysis and job discovery in Pakistan. It uses JSX, Tailwind CSS, shadcn/ui, Lucide React, Axios, React Hook Form and Zod.

## Run locally

Use a supported Node.js version (Node.js 22 LTS recommended). Start FastAPI from the neighboring [backend folder](../backend) on port 8000, then run these commands from `frontend`.

```powershell
npm ci
Copy-Item .env.example .env.local
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Set `NEXT_PUBLIC_API_BASE_URL` to the backend origin when running it elsewhere. Next.js rewrites same-origin `/backend-api/*` requests to the configured FastAPI `/api/v1/*` paths. Restart development or rebuild production after changing the origin. [Next.js rewrites](https://nextjs.org/docs/app/api-reference/config/next-config-js/rewrites)

```powershell
npm test
npm run build
npm start
```

## Backend integration

| Frontend action | Backend contract |
|---|---|
| Analyze or replace a resume | Multipart `POST /api/v1/resume/analyze` with `file`. Returns `resume_id` and `profile`. |
| Search with your own query | JSON `POST /api/v1/jobs/search` with `resume_id` and `queries` containing keyword and location pairs. Falls back to the already-analyzed profile if the backend has lost the ID. |
| Generate a search from a resume | Multipart `POST /api/v1/agent/run` with the PDF. The existing route generates its own queries. |
| Load latest results | `GET /api/v1/jobs/results`, which returns the latest report for the running backend process. |
| Check connectivity | `GET /api/v1/health`. |

The query composer extracts a keyword phrase and location locally because the backend has no free-text query, salary, employment type, experience level, or work arrangement inputs. Listing filters use only metadata returned by the API. Ranked listings show employment type, posting date, work mode, experience level, and salary when supplied. Those fields show as unavailable or are omitted where appropriate. Selecting a filter hides records whose applicable value is unavailable. A generic waiting indicator reflects the backend's synchronous request/response lifecycle.

Upload validation accepts up to 10 MB in the browser. FastAPI defaults to 5 MiB and enforces its own page and text limits. Set `MAX_PDF_BYTES=10485760` in the backend environment if you want both byte limits to accept 10 MiB. OpenRouter credentials and model selection belong in the backend environment.

Indeed Pakistan and LinkedIn Jobs supply browser search links. The app shows ranked listings from verified employer sources and postings supplied via the backend API. Search results show the actual backend status and render ranked cards only for listings present in the API response. Bookmarks and preferences are stored on this browser. The browser remembers the resume ID and reloads the profile from FastAPI. With PostgreSQL configured, resume searches reuse stored keywords across browser and backend restarts. The original PDF remains in memory. End local session clears the active resume and search; this interface has no server authentication.
