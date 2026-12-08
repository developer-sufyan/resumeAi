"""Published employer boards with verified Pakistan inventory."""
import asyncio
import json
import re

from app.services.discovery_validation import expired, parse_date
from app.tools.job_platforms.company_careers import bounded_get
from app.tools.job_platforms.public_job_boards import PublicBoardsAdapter, job_from_fields, location


class SmartRecruitersAdapter(PublicBoardsAdapter):
    name = "SmartRecruiters"

    async def fetch(self, board, client):
        endpoint = f"https://api.smartrecruiters.com/v1/companies/{board}/postings"
        offset = 0
        postings = {}
        while True:
            page = json.loads(await bounded_get(client, endpoint, params={"limit": 100, "offset": offset}))
            rows = page["content"]
            if not rows:
                break
            new = {
                row["id"]: row for row in rows
                if re.fullmatch(r"[0-9]+", str(row.get("id", ""))) and row["id"] not in postings
            }
            if not new:
                break
            postings.update(new)
            offset += len(rows)
            if offset >= page["totalFound"]:
                break
        identifiers = [
            identifier for identifier, row in postings.items()
            if (row.get("location") or {}).get("country", "").casefold() == "pk"
        ]
        semaphore = asyncio.Semaphore(4)

        async def detail(identifier):
            async with semaphore:
                result = json.loads(await bounded_get(client, f"{endpoint}/{identifier}"))
                return {**result, "_board": board}

        results = await asyncio.gather(*(detail(identifier) for identifier in identifiers), return_exceptions=True)
        details = [result for result in results if isinstance(result, dict)]
        if identifiers and not details:
            raise ValueError("No SmartRecruiters posting details were available")
        return details

    def normalize(self, row):
        if row.get("active") is not True or row.get("visibility") != "PUBLIC":
            return None
        address = row.get("location") or {}
        if address.get("country", "").casefold() != "pk":
            return None
        sections = (row.get("jobAd") or {}).get("sections") or {}
        description = " ".join(
            (sections.get(key) or {}).get("text") or ""
            for key in ("jobDescription", "qualifications", "additionalInformation")
        )
        job = job_from_fields(
            self.name, row.get("name"), description,
            [location(address.get("fullLocation") or "", address["country"], address.get("city") or "")],
            row.get("postingUrl"), row.get("applyUrl"), row.get("id"),
            company=(row.get("company") or {}).get("name"), employment=(row.get("typeOfEmployment") or {}).get("label"),
            posted=parse_date(row.get("releasedDate")), remote=address.get("remote"),
            hosts={"jobs.smartrecruiters.com"},
            early_career=(row.get("experienceLevel") or {}).get("id") in {"internship", "entry_level", "associate"},
        )
        compensation = row.get("compensation") or {}
        if job and compensation.get("currency") == "PKR":
            job = job.model_copy(update={
                "salary_currency": "PKR", "salary_min": compensation.get("min"), "salary_max": compensation.get("max"),
            })
        return job


class RecruiteeAdapter(PublicBoardsAdapter):
    name = "Recruitee"

    async def fetch(self, board, client):
        response = json.loads(await bounded_get(client, f"https://{board}.recruitee.com/api/offers/"))
        return [{**offer, "_board": board} for offer in response["offers"] if isinstance(offer, dict)]

    def normalize(self, row):
        if row.get("status") != "published" or expired(row.get("close_at")):
            return None
        country = row.get("country_code") or ""
        if country.casefold() not in {"pk", "pakistan"}:
            return None
        description = " ".join(filter(None, [row.get("description"), row.get("requirements")]))
        mode = row.get("employment_type_code") or ""
        employment = {
            "internship": "Internship", "fulltime_permanent": "Full-time",
            "fulltime_fixed_term": "Full-time", "parttime_permanent": "Part-time",
            "parttime_fixed_term": "Part-time", "freelance": "Freelance",
        }.get(mode)
        return job_from_fields(
            self.name, row.get("title"), description,
            [location(row.get("location") or "", country, row.get("city") or "")],
            row.get("careers_url"), row.get("careers_apply_url"), row.get("id"),
            company=row.get("company_name"), employment=employment, posted=parse_date(row.get("published_at")),
            remote=row.get("remote"), hosts={f"{row['_board']}.recruitee.com"},
            early_career=row.get("experience_code") == "entry_level",
        )
