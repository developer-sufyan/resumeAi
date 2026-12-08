import asyncio
import json
import re
from abc import abstractmethod
from datetime import UTC, datetime
from urllib.parse import urlsplit

import httpx
from pydantic import ValidationError

from app.schemas.job import Job, PlatformResult, SearchQuery
from app.services.discovery_validation import SENIOR, expired, junior_level, pakistan_location, parse_date, public_url, discover_from_feed
from app.tools.job_platforms.base import BaseJobAdapter
from app.tools.job_platforms.company_careers import bounded_get, plain


def location(name: str = "", country: str = "", city: str = "") -> str | None:
    return pakistan_location(city or name, country)


def job_from_fields(platform, title, description, locations, url, apply, identifier,
                    *, company=None, employment=None, posted=None, remote=None, hosts=(), early_career=False):
    place = next((item for item in locations if item), None)
    description = plain(description)
    level, years = junior_level(title or "", description, employment or "")
    if not level and early_career and not SENIOR.search(title or "") and (years is None or years < 3):
        level = "Entry-level"
    if not place or not level or not url or not public_url(url) or urlsplit(url).hostname not in hosts:
        return None
    if not apply or not public_url(apply) or urlsplit(apply).hostname not in hosts:
        apply = None
    identifier = str(identifier) if identifier else None
    return Job(platform=platform, title=title, description=description,
               url=url, job_url=url, application_url=apply, application_type="direct" if apply else "unknown",
               location=place, source_job_id=identifier, external_id=identifier, company=company,
               employment_type=employment, experience_level=level, min_years=years, remote=remote,
               posted_at=posted, last_verified_at=datetime.now(UTC), is_active=True)


class PublicBoardsAdapter(BaseJobAdapter):
    def __init__(self, boards: list[str], timeout: float) -> None:
        self.boards = list(dict.fromkeys(board for board in boards if re.fullmatch(r"[A-Za-z0-9_-]+", board)))
        self.timeout = timeout

    @abstractmethod
    async def fetch(self, board: str, client: httpx.AsyncClient) -> list[dict]:
        """Fetch published vacancies from the provider's public feed."""

    @abstractmethod
    def normalize(self, row: dict) -> Job | None:
        """Convert the provider's evidence into a single job."""

    async def search(self, queries: list[SearchQuery], client: httpx.AsyncClient) -> PlatformResult:
        feeds = await asyncio.gather(
            *(asyncio.wait_for(self.fetch(board, client), timeout=self.timeout) for board in self.boards),
            return_exceptions=True,
        )
        jobs = []
        unavailable = [board for board, feed in zip(self.boards, feeds) if isinstance(feed, BaseException)]
        malformed = 0
        for feed in feeds:
            if not isinstance(feed, list):
                continue
            for row in feed:
                try:
                    job = self.normalize(row)
                    if job:
                        jobs.append(job)
                except (ValueError, TypeError, AttributeError, OverflowError, OSError, ValidationError):
                    malformed += 1
        messages = []
        if unavailable:
            messages.append("Could not read boards: " + ", ".join(unavailable) + ".")
        if malformed:
            messages.append(f"Skipped {malformed} malformed posting(s).")
        if not self.boards:
            messages.append("No employer boards configured.")
        return PlatformResult(platform=self.name, status="live" if len(unavailable) < len(self.boards) else "error",
                              jobs=discover_from_feed(jobs, queries), message=" ".join(messages) or None)


class LeverAdapter(PublicBoardsAdapter):
    name = "Lever"

    async def fetch(self, board, client):
        published = {}
        offset = 0
        while True:
            rows = json.loads(await bounded_get(
                client, f"https://api.lever.co/v0/postings/{board}",
                params={"mode": "json", "limit": 100, "skip": offset},
            ))
            if not isinstance(rows, list):
                raise ValueError("Expected Lever postings")
            new = {row["id"]: {**row, "_board": board} for row in rows
                   if isinstance(row, dict) and row.get("id") and row["id"] not in published}
            published.update(new)
            if len(rows) < 100 or not new:
                return list(published.values())
            offset += len(rows)

    def normalize(self, row):
        categories = row.get("categories") or {}
        primary = location(categories.get("location") or "", row.get("country") or "")
        alternate = [location(item) for item in categories.get("allLocations") or []
                     if isinstance(item, str) and "pakistan" in item.casefold()]
        content = " ".join(filter(None, [row.get("descriptionPlain"), row.get("descriptionBodyPlain"),
                   " ".join(section.get("content", "") for section in row.get("lists") or []),
                   row.get("additionalPlain")]))
        created = row.get("createdAt")
        posted = datetime.fromtimestamp(created / 1000, UTC) if isinstance(created, (int, float)) else None
        names = {"circadiahealth": "Circadia Health", "USMobile": "US Mobile"}
        return job_from_fields(self.name, row.get("text"), content, [primary, *alternate],
                               row.get("hostedUrl"), row.get("applyUrl"), row.get("id"),
                               company=names.get(row.get("_board")), employment=categories.get("commitment"), posted=posted,
                               remote=(row.get("workplaceType") or "").casefold() == "remote" or None,
                               hosts={"jobs.lever.co", "jobs.eu.lever.co"})


class AshbyAdapter(PublicBoardsAdapter):
    name = "Ashby"

    async def fetch(self, board, client):
        payload = json.loads(await bounded_get(client, f"https://api.ashbyhq.com/posting-api/job-board/{board}"))
        rows = payload["jobs"]
        if not isinstance(rows, list):
            raise ValueError("Expected Ashby postings")
        return [{**row, "_board": board} for row in rows if isinstance(row, dict)]

    def normalize(self, row):
        if row.get("isListed") is not True:
            return None
        address = (row.get("address") or {}).get("postalAddress") or row.get("address") or {}
        places = [location(row.get("location") or "", address.get("addressCountry") or "", address.get("addressLocality") or "")]
        places.extend(location(item.get("location") or "", (item.get("address") or {}).get("addressCountry") or "")
                      for item in row.get("secondaryLocations") or [])
        names = {"AdalFi": "Adal Fintech", "tajir": "Tajir", "kodifly": "Kodifly"}
        url = row.get("jobUrl")
        identifier = row.get("id") or (urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1] if url else None)
        return job_from_fields(self.name, row.get("title"), row.get("descriptionPlain") or row.get("descriptionHtml"),
                               places, url, row.get("applyUrl"), identifier,
                               company=names.get(row.get("_board")), employment=row.get("employmentType"),
                               posted=parse_date(row.get("publishedAt")), remote=row.get("isRemote"),
                               hosts={"jobs.ashbyhq.com"})


class WorkableAdapter(PublicBoardsAdapter):
    name = "Workable"

    async def fetch(self, board, client):
        payload = json.loads(await bounded_get(client, f"https://apply.workable.com/api/v1/widget/accounts/{board}",
                                               params={"details": "true"}))
        rows = payload["jobs"]
        if not isinstance(rows, list):
            raise ValueError("Expected Workable postings")
        return [{**row, "_board": board} for row in rows if isinstance(row, dict)]

    def normalize(self, row):
        closed = {"closed", "draft", "archived", "internal", "unpublished", "confidential"}
        if any(str(row.get(key, "")).casefold() in closed for key in ("state", "status")) or expired(row.get("application_deadline")):
            return None
        places = [location(row.get("location") or "", row.get("country") or "", row.get("city") or "")]
        places.extend(location(city=item.get("city") or "", country=item.get("countryCode") or item.get("country") or "")
                      for item in row.get("locations") or [] if not item.get("hidden"))
        employment = row.get("employment_type")
        if (row.get("experience") or "").casefold() == "internship":
            employment = "Internship"
        return job_from_fields(self.name, row.get("title"), row.get("description"), places,
                               row.get("shortlink") or row.get("url"), row.get("application_url"), row.get("shortcode"),
                               company="Pakistan Single Window" if row.get("_board") == "pakistan-single-window" else None,
                               employment=employment, posted=parse_date(row.get("published_on")),
                               remote=row.get("telecommuting"), hosts={"apply.workable.com"})
