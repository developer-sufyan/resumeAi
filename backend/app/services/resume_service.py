import asyncio

from app.core.errors import AgentError
from app.core.llm import OpenRouter
from app.schemas.resume import ResumeProfile
from app.tools.resume.local_profile import extract_local_profile


class ResumeService:
    def __init__(self, llm: OpenRouter) -> None:
        self.llm = llm

    async def parse(self, text: str) -> ResumeProfile:
        try:
            async with asyncio.timeout(self.llm.settings.resume_model_budget):
                return await self._parse_with_model(text)
        except (TimeoutError, AgentError) as exc:
            if isinstance(exc, AgentError) and exc.status != 504:
                raise
            profile = extract_local_profile(text)
            if not (profile.skills or profile.experience):
                raise AgentError(
                    "Resume analysis timed out, and local extraction found no clear job titles or supported skills.",
                    504,
                ) from exc
            profile._local_extraction = True
            return profile

    async def _parse_with_model(self, text: str) -> ResumeProfile:
        return await self.llm.structured(
            ResumeProfile,
            "Extract only facts in the resume. Use null for unknown scalar fields and "
            "empty lists for unknown collections. Do not guess dates or preferences. "
            "Infer years of experience only from clear work dates, without double-counting "
            "overlapping roles. Preserve technical skill names as written.",
            text,
        )

    @staticmethod
    def validate(profile: ResumeProfile) -> ResumeProfile:
        if not any((profile.experience, profile.skills, profile.programming_languages,
                    profile.frameworks, profile.tools_and_technologies, profile.education,
                    profile.projects, profile.certifications, profile.professional_summary,
                    profile.preferences.job_titles)):
            raise AgentError("The resume contains insufficient career information for job search.")
        return profile
