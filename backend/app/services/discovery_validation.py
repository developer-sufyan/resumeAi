import re
from datetime import UTC, date, datetime
from hashlib import sha256
from ipaddress import ip_address
from urllib.parse import urlsplit

from app.schemas.job import Job, SearchQuery
from app.utils.helpers import canonical_url
from app.utils.text_cleaner import normalized

CITIES = ("Karachi", "Lahore", "Islamabad", "Rawalpindi", "Faisalabad", "Multan",
          "Peshawar", "Quetta", "Sialkot", "Gujranwala", "Bahawalpur", "Sargodha", "Hyderabad")
EARLY = re.compile(r"\b(?:intern(?:ship)?|junior|jr|associate|trainee|graduate program(?:me)?|entry[- ]level)\b", re.I)
SENIOR = re.compile(r"\b(?:senior|sr|principal|manager|director|head|staff|mid[- ]level|lead)\b", re.I)
EXPERIENCE = re.compile(r"\b(\d+)(?:\+|\s*(?:[-–]|to)\s*\d+)?\s+(?:years?|yrs?)\s+(?:of\s+)?(?:relevant\s+|work\s+|professional\s+)?experience\b", re.I)
STOP = {"intern", "internship", "internships", "junior", "graduate", "trainee", "entry", "level", "job",
        "jobs", "pakistan", "pk", "in", "for", "the", "and", "role", "roles", "opportunities"}
GENERIC = {"engineer", "engineering", "developer", "assistant", "analyst", "specialist", "representative",
           "associate", "graduate", "program", "programme", "executive", "officer", "development"}


def public_url(value: str) -> bool:
    try:
        url = urlsplit(value)
        if (url.scheme != "https" or not url.hostname or "." not in url.hostname or
                url.username or url.password or url.port not in (None, 443) or
                url.hostname.lower().endswith((".localhost", ".local", ".internal"))):
            return False
        try:
            ip_address(url.hostname)
        except ValueError:
            return bool(re.fullmatch(r"[a-z0-9.-]+", url.hostname, re.I))
        return False
    except ValueError:
        return False


def parse_date(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return result if result.tzinfo else result.replace(tzinfo=UTC)
    except ValueError:
        return None


def expired(value: object) -> bool:
    instant = parse_date(value)
    if not instant:
        return False
    if isinstance(value, str) and len(value) == 10:
        return instant.date() < date.today()
    return instant < datetime.now(UTC)


def city_in(value: str) -> str | None:
    return next((city for city in CITIES if re.search(rf"\b{city}\b", value, re.I)), None)


def pakistan_location(label: str, country: str = "") -> str | None:
    if country and normalized(country) not in {"pk", "pak", "pakistan"}:
        return None
    city = city_in(label)
    if not country and not re.search(r"\b(?:Pakistan|PK)\b", label, re.I):
        if not city or city == "Hyderabad" or normalized(label) != normalized(city):
            return None
    return f"{city}, Pakistan" if city else "Pakistan"


def junior_level(title: str, description: str, employment: str = "") -> tuple[str | None, int | None]:
    marks = [int(value) for value in EXPERIENCE.findall(description)]
    years = max(marks, default=None)
    if SENIOR.search(title) or (years is not None and years >= 3):
        return None, years
    if re.search(r"\bintern(?:ship)?\b", f"{title} {employment}", re.I):
        return "Internship", years
    if (EARLY.search(title) or years is not None or re.search(
        r"\b(?:fresh graduates?|0\s*(?:to|[-–])\s*[12]\s+years?)\b", description, re.I
    )):
        return "Junior" if re.search(r"\bjunior\b", title, re.I) else "Entry-level", years
    return None, years


def tokens(value: str) -> set[str]:
    return set(re.findall(r"\b[\w]+(?:[+#]+|\.[\w]+)?", value.casefold()))


def relevant(job: Job, queries: list[SearchQuery]) -> bool:
    for query in queries:
        city = city_in(query.location)
        location = normalized(query.location)
        if city and not re.search(r"\b(?:pakistan|pk)\b", location) and location != normalized(city) and not location.endswith((", sindh", ", punjab", ", kpk", ", balochistan")):
            continue
        if city and city_in(job.location or "") != city:
            continue
        if not city and location not in {"pakistan", "pk", "pak", "remote", "remote pakistan", "remote, pakistan", "pakistan (remote)", "anywhere in pakistan"}:
            continue
        if "remote" in location and job.remote is not True:
            continue
        terms = tokens(query.keywords) - STOP
        if re.search(r"\bintern(?:ships?)?\b", query.keywords, re.I) and job.experience_level != "Internship":
            continue
        if not terms:
            return True
        significant = terms - GENERIC
        if (significant or terms) & tokens(job.title):
            return True
        if significant and significant <= tokens(job.description):
            return True
    return False


def discover_from_feed(jobs: list[Job], queries: list[SearchQuery]) -> list[Job]:
    """Expand locally against the same board snapshot when initial coverage is low."""
    initial = [job for job in jobs if relevant(job, queries[:6])]
    if len({str(job.job_url or job.url) for job in initial}) >= 20 or len(queries) <= 6:
        return initial
    initial_urls = {str(job.job_url or job.url) for job in initial}
    return initial + [
        job for job in jobs if str(job.job_url or job.url) not in initial_urls
        and relevant(job, queries[6:])
    ]


def validate_discovered(job: Job) -> Job | None:
    original = str(job.job_url or job.url)
    if job.is_active is not True or not public_url(original) or not job.location or not job.experience_level:
        return None
    application = str(job.application_url) if job.application_url else None
    if application and not public_url(application):
        application = None
    return job.model_copy(update={
        "job_id": sha256(canonical_url(original).encode()).hexdigest()[:24],
        "job_url": job.job_url or job.url,
        "application_url": job.application_url if application else None,
        "application_type": job.application_type if application else "unknown",
    })
