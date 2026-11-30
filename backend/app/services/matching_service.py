import re

from app.core.config import MatchWeights
from app.schemas.job import Job
from app.schemas.matching import Match
from app.schemas.resume import ResumeProfile
from app.utils.text_cleaner import normalized, tokens

SKILL_ALIASES = {
    "postgres": "postgresql", "js": "javascript", "ts": "typescript",
    "nodejs": "node.js", "node js": "node.js", "react.js": "react",
    "amazon web services": "aws", "k8s": "kubernetes",
}


def skill_key(skill: str) -> str:
    key = normalized(skill)
    return SKILL_ALIASES.get(key, key)


def contains_phrase(value: str, phrase: str) -> bool:
    return bool(phrase and re.search(r"(?<![\w+#])" + re.escape(phrase) + r"(?![\w+#])", value))


def overlap(left: str, right: str) -> float:
    """Use job terms as the denominator so longer resumes do not dilute evidence."""
    terms = tokens(right) - {"and", "the", "of", "in", "for", "a", "with"}
    return len(tokens(left) & terms) / len(terms) if terms else 0.0


def match_job(profile: ResumeProfile, job: Job, weights: MatchWeights) -> Match:
    factors: dict[str, float] = {}
    concerns: list[str] = []
    matching: list[str] = []
    missing: list[str] = []
    candidate_skills = {
        skill_key(skill) for skill in (
            profile.skills + profile.programming_languages + profile.frameworks
            + profile.tools_and_technologies + [
                item for project in profile.projects for item in project.technologies
            ]
        ) if skill.strip()
    }
    required = {skill_key(skill): skill for skill in job.required_skills if skill.strip()}
    preferred = {
        skill_key(skill): skill for skill in job.preferred_skills
        if skill.strip() and skill_key(skill) not in required
    }
    if required or preferred:
        matching = [label for key, label in (required | preferred).items() if key in candidate_skills]
        missing = [label for key, label in (required | preferred).items() if key not in candidate_skills]
        factors["skills"] = (
            3 * len(required.keys() & candidate_skills) + len(preferred.keys() & candidate_skills)
        ) / (3 * len(required) + len(preferred))
        gaps = [label for key, label in required.items() if key not in candidate_skills]
        if gaps:
            concerns.append("Required skills without resume evidence: " + ", ".join(gaps))
    elif job.description:
        description = normalized(job.description)
        mentioned = sorted({
            skill_key(key) for key in candidate_skills | SKILL_ALIASES.keys()
            if skill_key(key) in candidate_skills and contains_phrase(description, key)
        })
        matching.extend(mentioned)
        if mentioned:
            factors["skills"] = min(len(mentioned) / 3, 1)
        concerns.append("The listing does not specify a structured skill checklist.")
    else:
        concerns.append("The listing provides no skill requirements.")

    titles = profile.preferences.job_titles + [
        role.title for role in profile.experience if role.title
    ]
    factors["title"] = max((overlap(title, job.title) for title in titles), default=0)
    experience = []
    for role in profile.experience:
        evidence = " ".join([role.title or "", *role.highlights])
        relevance = max(overlap(evidence, job.title), overlap(evidence, job.description))
        if relevance:
            label = " at ".join(filter(None, [role.title, role.company]))
            experience.append((relevance, label or "; ".join(role.highlights)))
    experience.sort(reverse=True)
    role_relevance = experience[0][0] if experience else 0.0
    if job.min_years:
        years = profile.years_of_experience
        years_fit = min((years or 0) / job.min_years, 1)
        factors["experience"] = (role_relevance + years_fit) / 2
        if years is None or years < job.min_years:
            concerns.append(f"Resume does not establish {job.min_years:g} years of experience.")
    else:
        factors["experience"] = role_relevance

    if job.education_requirement:
        degrees = [" ".join(filter(None, [item.degree, item.field])) for item in profile.education]
        education = max((overlap(degree, job.education_requirement) for degree in degrees), default=0)
        factors["education"] = education
        if education < 1:
            concerns.append("Verify the listed education requirement.")

    locations = profile.preferences.locations or ([profile.location] if profile.location else [])
    if job.remote and profile.preferences.remote is not False:
        factors["location"] = 1
    elif job.remote and profile.preferences.remote is False:
        factors["location"] = 0
        concerns.append("Remote work conflicts with the stated preference.")
    elif job.location and locations:
        job_location = normalized(job.location)
        factors["location"] = float(any(
            contains_phrase(job_location, normalized(location))
            or contains_phrase(normalized(location), job_location)
            for location in locations
        ))
        if not factors["location"]:
            concerns.append("Check location and relocation compatibility.")

    weight = weights.model_dump()
    total = sum(weight[key] for key in factors)
    score = round(100 * sum(value * weight[key] for key, value in factors.items()) / total, 1) if total else 0
    evidence = []
    if matching:
        evidence.append("skills: " + ", ".join(matching))
    if experience:
        evidence.append("experience: " + experience[0][1])
    if factors.get("location"):
        evidence.append("compatible location or remote work")
    return Match(
        job=job, score=score, matching_skills=matching, missing_skills=missing,
        relevant_experience=[label for _, label in experience], concerns=concerns,
        recommendation="Matched evidence includes " + "; ".join(evidence) + "." if evidence
        else "The listing has limited matching evidence in the resume.",
        factors={key: round(value, 4) for key, value in factors.items()},
    )
