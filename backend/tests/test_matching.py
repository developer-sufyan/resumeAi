from app.core.config import MatchWeights
from app.schemas.job import Job
from app.schemas.resume import Education, Experience, ResumeProfile
from app.services.deduplication_service import deduplicate
from app.services.job_search_service import JobSearchService
from app.services.matching_service import match_job
from app.services.ranking_service import rank


def test_match_required_skills_count_more_than_preferred() -> None:
    profile = ResumeProfile(skills=["Postgres"])
    job = Job(platform="fixture", source="fixture", title="Engineer", url="https://example.com/1",
              required_skills=["PostgreSQL"], preferred_skills=["Docker"])
    match = match_job(profile, job, MatchWeights(skills=1, experience=0, education=0, title=0, location=0))
    assert match.score == 75
    assert match.matching_skills == ["PostgreSQL"]
    assert match.missing_skills == ["Docker"]


def test_normalization_deduplication_and_ranking() -> None:
    profile = ResumeProfile(
        location="Lahore", programming_languages=["Python"],
        experience=[Experience(title="Backend Engineer", highlights=["Built Python APIs"])],
        education=[Education(degree="BS Computer Science")], years_of_experience=4,
    )
    first = Job(
        platform="fixture", source="fixture", title="Backend Engineer", company="Example",
        location="Lahore, Pakistan", url="https://example.com/1?utm_source=ad",
        required_skills=["Python"], min_years=3, education_requirement="BS Computer Science",
        description="<p>Python APIs</p><script>bad</script>",
    )
    duplicate = first.model_copy(update={"description": "", "required_skills": []})
    other = Job(platform="fixture", source="fixture", title="Designer",
                url="https://example.com/2", location="Karachi", required_skills=["Figma"])
    unique = deduplicate(JobSearchService.normalize([duplicate, first, other]))
    assert len(unique) == 2
    assert unique[0].description == "Python APIs"
    matches = rank([match_job(profile, job, MatchWeights()) for job in unique])
    assert matches[0].score == 100
    assert matches[0].relevant_experience == ["Backend Engineer"]
    assert matches[1].score == 0
    assert "Figma" in matches[1].missing_skills
