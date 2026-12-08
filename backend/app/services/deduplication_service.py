from app.schemas.job import Job
from app.utils.helpers import canonical_url
from app.utils.text_cleaner import normalized


def deduplicate(jobs: list[Job]) -> list[Job]:
    """Prefer the richest listing across connected URL and company/title/location matches."""
    ordered = sorted(jobs, key=lambda job: (
        job.source == "fixture",
        job.application_url is None,
        -(len(job.description) + 50 * (
            len(job.required_skills) + len(job.preferred_skills)
            + bool(job.education_requirement) + (job.min_years is not None)
        )),
    ))
    parents = list(range(len(ordered)))
    urls: dict[str, int] = {}
    identities: dict[tuple[str, str, str], int] = {}

    def root(index: int) -> int:
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    def merge(first: int, second: int) -> None:
        a, b = sorted((root(first), root(second)))
        parents[b] = a

    for index, job in enumerate(ordered):
        url = canonical_url(str(job.job_url or job.url))
        merge(index, urls.setdefault(url, index))
        key = normalized(job.title), normalized(job.company or ""), normalized(job.location or "")
        if all(key):
            merge(index, identities.setdefault(key, index))
    return [job for index, job in enumerate(ordered) if root(index) == index]
