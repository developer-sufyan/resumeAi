from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class MatchWeights(BaseModel):
    skills: float = Field(40, ge=0)
    responsibilities: float = Field(25, ge=0)
    experience: float = Field(20, ge=0)
    industry: float = Field(5, ge=0)
    education: float = Field(0, ge=0)
    title: float = Field(10, ge=0)
    location: float = Field(0, ge=0)

    @model_validator(mode="after")
    def require_positive_total(self) -> "MatchWeights":
        if not any(self.model_dump().values()):
            raise ValueError("At least one weight must be positive")
        return self


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env", env_nested_delimiter="__", extra="ignore"
    )
    career_boards: list[str] = Field(default_factory=lambda: ["podium81", "joblogic"])
    lever_boards: list[str] = Field(default_factory=lambda: ["circadiahealth", "USMobile"])
    ashby_boards: list[str] = Field(default_factory=lambda: ["AdalFi", "tajir", "kodifly"])
    workable_boards: list[str] = Field(default_factory=lambda: ["pakistan-single-window"])
    smartrecruiters_boards: list[str] = Field(default_factory=lambda: ["SoftpersInteractive"])
    recruitee_boards: list[str] = Field(default_factory=lambda: ["gustileder", "ozeol"])
    enable_duckduckgo: bool = True
    career_page_urls: list[str] = Field(default_factory=list)
    enable_njp: bool = False
    database_url: SecretStr | None = None
    openrouter_api_key: SecretStr | None = None
    openrouter_model: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    llm_timeout: float = Field(45, gt=0)
    resume_model_budget: float = Field(20, gt=0)
    query_model_budget: float = Field(8, gt=0)
    platform_timeout: float = Field(12, gt=0)
    max_pdf_bytes: int = Field(5 * 1024 * 1024, gt=0)
    max_pdf_pages: int = Field(20, gt=0)
    max_resume_chars: int = Field(30_000, gt=0)
    max_queries: int = Field(30, ge=1, le=40)
    cli_result_limit: int = Field(10, gt=0)
    match_weights: MatchWeights = Field(default_factory=MatchWeights)

    @property
    def llm_ready(self) -> bool:
        return bool(
            self.openrouter_api_key
            and self.openrouter_api_key.get_secret_value().strip()
            and self.openrouter_model.strip()
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
