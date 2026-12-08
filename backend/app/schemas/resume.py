from pydantic import BaseModel, ConfigDict, Field, PrivateAttr


class ResumeModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class Experience(ResumeModel):
    title: str | None = None
    company: str | None = None
    start: str | None = None
    end: str | None = None
    highlights: list[str] = Field(default_factory=list)


class Education(ResumeModel):
    degree: str | None = None
    institution: str | None = None
    field: str | None = None
    graduation_date: str | None = None


class Project(ResumeModel):
    name: str | None = None
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)


class Preferences(ResumeModel):
    job_titles: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    remote: bool | None = None
    employment_types: list[str] = Field(default_factory=list)


class ResumeProfile(ResumeModel):
    _local_extraction: bool = PrivateAttr(default=False)
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    professional_summary: str | None = None
    skills: list[str] = Field(default_factory=list)
    programming_languages: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    tools_and_technologies: list[str] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    years_of_experience: float | None = Field(None, ge=0, le=80)
    preferences: Preferences = Field(default_factory=Preferences)
