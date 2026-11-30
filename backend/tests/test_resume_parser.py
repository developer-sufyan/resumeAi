import asyncio
from pathlib import Path

import httpx
import pymupdf
import pytest
from pydantic import SecretStr

from app.agents.graph import JobAgent
from app.core.config import Settings
from app.core.errors import AgentError
from app.core.llm import OpenRouter
from app.schemas.resume import ResumeProfile
from app.tools.resume.pdf_extractor import extract_text


def test_sample_extracts_and_parses(sample_path: Path, settings: Settings, llm: OpenRouter) -> None:
    data = sample_path.read_bytes()
    assert "PostgreSQL" in extract_text(data, settings)
    profile = asyncio.run(JobAgent(settings, llm=llm).analyze(data))
    assert profile.full_name == "Ayesha Khan"
    assert profile.phone is None
    assert profile.certifications == []


def test_scanned_or_empty_pdf(settings: Settings) -> None:
    with pymupdf.open() as doc:
        doc.new_page()
        with pytest.raises(AgentError, match="no extractable text"):
            extract_text(doc.tobytes(), settings)


def test_missing_configuration(sample_path: Path, settings: Settings) -> None:
    with pytest.raises(AgentError, match="OPENROUTER_API_KEY") as error:
        asyncio.run(JobAgent(settings).analyze(sample_path.read_bytes()))
    assert error.value.status == 503


def test_openrouter_wire_format(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    original_send = httpx.AsyncClient.send

    async def send(client: httpx.AsyncClient, request: httpx.Request, **kwargs: object) -> httpx.Response:
        import json

        assert str(request.url) == "https://openrouter.ai/api/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-token"
        payload = json.loads(request.content)
        assert payload["model"] == "test/structured-model"
        assert payload["response_format"]["type"] == "json_schema"
        return httpx.Response(200, json={
            "id": "test", "object": "chat.completion", "created": 1, "model": payload["model"],
            "choices": [{"index": 0, "finish_reason": "stop", "message": {
                "role": "assistant",
                "content": ResumeProfile(skills=["Python"]).model_dump_json(),
            }}],
        }, request=request)

    monkeypatch.setattr(httpx.AsyncClient, "send", send)
    configured = settings.model_copy(update={
        "openrouter_api_key": SecretStr("test-token"), "openrouter_model": "test/structured-model",
    })
    result = asyncio.run(OpenRouter(configured).structured(ResumeProfile, "Extract facts", "Python"))
    assert result.skills == ["Python"]
    assert original_send is not send
