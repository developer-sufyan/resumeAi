import re

from app.schemas.resume import Experience, ResumeProfile
from app.services.discovery_validation import city_in


SKILLS = (
    "Python", "FastAPI", "Django", "Flask", "LangChain", "LangGraph", "RAG",
    "Prompt Engineering", "LLMs", "JavaScript", "TypeScript", "React", "Next.js",
    "Node.js", "Express.js", "PostgreSQL", "MongoDB", "SQL", "REST API", "Java",
    "Spring Boot", "C++", "C#", ".NET", "Docker", "Kubernetes", "AWS", "Azure",
    "Git", "Excel", "Power BI", "Tableau", "Figma", "Adobe Photoshop",
    "Lead Generation", "Cold Calling", "Customer Service", "Digital Marketing",
    "Bookkeeping", "Financial Reporting", "Recruitment", "Procurement",
    "Quality Control", "Supplier Management", "Inventory Management",
)
TITLE = re.compile(
    r"(?i)^(?=.{3,75}$)(?:[\w.+#]+[ /-]+){0,7}"
    r"(?:engineer|developer|designer|analyst|accountant|recruiter|"
    r"specialist|coordinator|assistant|representative|intern)(?:\s*\([^()]+\))?$"
)
SUMMARY = re.compile(r"(?im)^(?:professional summary|summary|career objective|profile)\s*:?\s*\n")


def extract_local_profile(text: str) -> ResumeProfile:
    """Recover evidence directly visible in a text PDF when the model times out."""
    lines = [line.strip(" \t•") for line in text.splitlines()]
    titles = list(dict.fromkeys(line for line in lines if TITLE.fullmatch(line)))
    skills = [
        skill for skill in SKILLS
        if re.search(r"(?<![\w+#])" + re.escape(skill) + r"(?![\w+#])", text, re.I)
    ]
    city = city_in("\n".join(lines[:10]))
    summary = SUMMARY.search(text)
    return ResumeProfile(
        skills=skills,
        experience=[Experience(title=title) for title in titles[:8]],
        location=f"{city}, Pakistan" if city else None,
        professional_summary=next(iter(text[summary.end():].splitlines()), "")[:600] or None if summary else None,
    )
