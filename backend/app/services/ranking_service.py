from app.schemas.matching import Match
from app.utils.text_cleaner import normalized


def rank(matches: list[Match]) -> list[Match]:
    return sorted(matches, key=lambda match: (
        -match.score, normalized(match.job.title),
        normalized(match.job.company or ""), str(match.job.url),
    ))
