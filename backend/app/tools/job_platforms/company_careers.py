import asyncio
import json
import time
from datetime import UTC, datetime
from html import unescape
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup
from pydantic import ValidationError

from app.schemas.job import Job, PlatformResult, SearchQuery
from app.services.discovery_validation import expired, junior_level, pakistan_location, parse_date, public_url, discover_from_feed
from app.tools.job_platforms.base import BaseJobAdapter

GREENHOUSE_HOSTS = {"job-boards.greenhouse.io", "boards.greenhouse.io", "job-boards.eu.greenhouse.io"}
HTML_LIMIT = 2_000_000
USER_AGENT = "RolePilot"


async def bounded_get(client: httpx.AsyncClient, url: str, **kwargs) -> bytes:
    async with client.stream("GET", url, follow_redirects=False, **kwargs) as response:
        response.raise_for_status()
        data = bytearray()
        async for part in response.aiter_bytes():
            data.extend(part)
            if len(data) > HTML_LIMIT:
                raise ValueError("Source response exceeded the configured safety limit")
        return bytes(data)


def plain(value: object) -> str:
    if not isinstance(value, str):
        return ""
    soup = BeautifulSoup(unescape(value), "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return " ".join(soup.get_text(" ", strip=True).split())


def greenhouse_job(row: dict) -> Job | None:
    if expired(row.get("application_deadline")):
        return None
    location = pakistan_location((row.get("location") or {}).get("name") or "")
    title = row.get("title") or ""
    description = plain(row.get("content"))
    level, years = junior_level(title, description)
    url = row.get("absolute_url") or ""
    if not location or not level or not public_url(url) or urlsplit(url).hostname not in GREENHOUSE_HOSTS:
        return None
    identifier = str(row["id"]) if row.get("id") else None
    return Job(platform="Greenhouse", title=title, company=row.get("company_name"),
               url=url, job_url=url, application_url=url, application_type="job_page",
               location=location, description=description, experience_level=level, min_years=years,
               external_id=identifier, source_job_id=identifier, posted_at=parse_date(row.get("first_published")),
               last_verified_at=datetime.now(UTC), is_active=True)


def posting_nodes(value):
    if isinstance(value, list):
        for item in value:
            yield from posting_nodes(item)
    elif isinstance(value, dict):
        kinds = value.get("@type", [])
        if kinds == "JobPosting" or isinstance(kinds, list) and "JobPosting" in kinds:
            yield value
        yield from posting_nodes(value.get("@graph"))
        yield from posting_nodes(value.get("mainEntity"))


def structured_jobs(html: bytes, page_url: str) -> list[Job]:
    found = []
    soup = BeautifulSoup(html, "html.parser")
    for element in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(element.string or "")
        except (ValueError, TypeError):
            continue
        for row in posting_nodes(data):
            try:
                job = structured_job(row, page_url)
            except (ValueError, TypeError, AttributeError, ValidationError):
                continue
            if job:
                found.append(job)
    return found


def structured_job(row: dict, page_url: str) -> Job | None:
    if expired(row.get("validThrough")):
        return None
    places = row.get("jobLocation") or []
    if isinstance(places, dict):
        places = [places]
    locations = []
    for place in places:
        address = place.get("address", {})
        country = address.get("addressCountry") or ""
        if isinstance(country, dict):
            country = country.get("name") or ""
        label = " ".join(filter(None, [address.get("addressLocality"), address.get("addressRegion")]))
        location = pakistan_location(label, country)
        if location:
            locations.append(location)
    if not locations:
        return None
    title = row.get("title") or ""
    description = plain(row.get("description"))
    employment = row.get("employmentType")
    if isinstance(employment, list):
        employment = ", ".join(str(item) for item in employment)
    level, years = junior_level(title, description, employment or "")
    original = urljoin(page_url, row.get("url") or page_url)
    # One structured posting without an explicit URL is accepted only if its
    # document itself is an individual posting, checked by structured_jobs' caller.
    if not level or not public_url(original) or urlsplit(original).netloc != urlsplit(page_url).netloc:
        return None
    action = row.get("potentialAction") or {}
    target = action.get("target") if isinstance(action, dict) and action.get("@type") == "ApplyAction" else None
    if isinstance(target, dict):
        target = target.get("urlTemplate")
    direct = urljoin(page_url, target) if isinstance(target, str) else None
    identifier = row.get("identifier") or {}
    identifier = str(identifier.get("value")) if isinstance(identifier, dict) and identifier.get("value") else None
    salary = row.get("baseSalary")
    salary = salary if isinstance(salary, dict) else None
    amount = (salary or {}).get("value")
    amount = amount if isinstance(amount, dict) else {"value": amount}
    def number(value):
        return value if type(value) in (int, float) and value >= 0 else None

    skills = row.get("skills")
    skills = [item.strip() for item in skills if isinstance(item, str) and item.strip()] if isinstance(skills, list) else []
    return Job(platform="Employer careers", title=title, company=(row.get("hiringOrganization") or {}).get("name"),
               url=original, job_url=original, location=locations[0], description=description,
               application_url=direct if direct and public_url(direct) else None,
               application_type="direct" if direct and public_url(direct) else "unknown",
               source_job_id=identifier, employment_type=employment, experience_level=level, min_years=years,
               required_skills=skills, salary=salary, posted_at=parse_date(row.get("datePosted")),
               salary_min=number(amount.get("minValue", amount.get("value"))),
               salary_max=number(amount.get("maxValue", amount.get("value"))),
               salary_currency=(salary or {}).get("currency"),
               remote=True if row.get("jobLocationType") == "TELECOMMUTE" else None,
               last_verified_at=datetime.now(UTC), is_active=True)


class CareerPagesAdapter(BaseJobAdapter):
    name = "Employer careers"

    def __init__(self, boards: list[str], pages: list[str], timeout: float = 9) -> None:
        self.boards = boards
        self.pages = pages
        self.timeout = timeout
        self.host_locks: dict[str, asyncio.Lock] = {}
        self.robots: dict[str, tuple[float, RobotFileParser]] = {}
        self.last_request: dict[str, float] = {}

    async def _html(self, url: str, client: httpx.AsyncClient) -> list[Job]:
        if url not in self.pages or not public_url(url):
            raise ValueError("Employer page is outside the configured allowlist")
        origin = f"https://{urlsplit(url).netloc}"
        async with self.host_locks.setdefault(origin, asyncio.Lock()):
            cached = self.robots.get(origin)
            parser = cached[1] if cached and time.monotonic() - cached[0] < 300 else None
            if parser is None:
                parser = RobotFileParser()
                try:
                    rules = await bounded_get(client, origin + "/robots.txt", headers={"User-Agent": USER_AGENT})
                    parser.parse(rules.decode("utf-8", errors="replace").splitlines())
                except httpx.HTTPStatusError as exc:
                    if exc.response.status_code not in (404, 410):
                        raise
                    parser.parse([])
                self.robots[origin] = (time.monotonic(), parser)
                self.last_request[origin] = time.monotonic()
            if not parser.can_fetch(USER_AGENT, url) or not parser.can_fetch("*", url):
                raise ValueError("Employer page is disallowed by robots.txt")
            rate = parser.request_rate(USER_AGENT) or parser.request_rate("*")
            delay = max(1, parser.crawl_delay(USER_AGENT) or parser.crawl_delay("*") or 0,
                        rate.seconds / rate.requests if rate and rate.requests else 0)
            await asyncio.sleep(max(0, delay - (time.monotonic() - self.last_request.get(origin, 0))))
            try:
                html = await bounded_get(client, url, headers={"User-Agent": USER_AGENT})
            finally:
                self.last_request[origin] = time.monotonic()
        # Configured HTML URLs must point to a single vacancy. Index pages
        # are handled only through an official listing API.
        path = urlsplit(url).path.rstrip("/").casefold()
        if path.rsplit("/", 1)[-1] in {"", "jobs", "careers", "vacancies", "search", "openings"}:
            return []
        candidates = structured_jobs(html, url)
        return candidates if len(candidates) == 1 and str(candidates[0].job_url) == url else []

    async def _board(self, board: str, client: httpx.AsyncClient) -> list[Job]:
        data = json.loads(await bounded_get(
            client, f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs", params={"content": "true"}
        ))
        output = []
        for row in data["jobs"]:
            try:
                job = greenhouse_job(row)
            except (AttributeError, TypeError, ValueError, ValidationError):
                continue
            if job:
                output.append(job)
        return output

    async def search(self, queries: list[SearchQuery], client: httpx.AsyncClient) -> PlatformResult:
        calls = [self._board(board, client) for board in self.boards]
        calls.extend(self._html(page, client) for page in self.pages)
        responses = await asyncio.gather(*(asyncio.wait_for(call, self.timeout) for call in calls), return_exceptions=True)
        jobs = discover_from_feed([job for result in responses if isinstance(result, list) for job in result], queries)
        failures = sum(isinstance(result, BaseException) for result in responses)
        return PlatformResult(platform=self.name, jobs=jobs,
                              status="live" if calls and failures < len(calls) else "error",
                              message=f"{failures} employer source(s) could not be read." if failures else
                              ("No employer sources configured." if not calls else None))
