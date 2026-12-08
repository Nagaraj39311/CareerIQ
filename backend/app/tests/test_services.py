from app.services.matching_service import match_skills
from app.agents.skill_gap_agent import analyze
from app.agents.roadmap_agent import generate
import pytest
import httpx
from io import BytesIO
from pathlib import Path
from pydantic import ValidationError
from app.agents.interview_agent import evaluate, evaluate_with_ai, generate_questions_with_ai
from app.agents.orchestrator import career_graph, route_message
from app.services.ai_provider import generate_career_response
from app.config import DEVELOPMENT_SECRET_KEY, Settings, settings
from app.services.job_providers import search_adzuna
from app.services import job_providers
from app.services.resume_service import (
    InvalidResumePDFError,
    ResumeTooLargeError,
    extract_pdf_text,
    store_pdf_upload,
)


def test_job_matching_calculates_transparently():
    result = match_skills({"python", "git"}, {"python", "fastapi", "sql"})
    assert result["score"] == 33.3
    assert "fastapi" in result["missing"]


def test_skill_gap_identifies_missing_skills():
    result = analyze("Python Backend Developer", {"python", "git"})
    assert "fastapi" in result["missing"]


def test_roadmap_and_interview_evaluation():
    tasks = generate("Python Backend Developer", ["fastapi", "sql"])
    assert len(tasks) == 2
    evaluation = evaluate("I would define the problem, implement a tested solution, and measure the result.")
    assert 0 <= evaluation["score"] <= 100
    assert evaluation["evaluation_method"] == "deterministic"


def test_langgraph_routes_to_contextual_specialist():
    intent, response = route_message(
        "Recommend a job for my skills",
        {
            "target_role": "Python Backend Developer",
            "skills": ["python", "sql"],
            "jobs": [
                {
                    "title": "Python Intern",
                    "company": "Example Co",
                    "required_skills": "python,sql,fastapi",
                }
            ],
        },
    )
    assert intent == "jobs"
    assert "Python Intern" in response
    assert career_graph is not None


@pytest.mark.asyncio
async def test_ai_provider_falls_back_without_credentials(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    result = await generate_career_response("Am I ready?", "Continue building projects.")
    assert result == "Continue building projects."


@pytest.mark.asyncio
async def test_interview_generates_clear_fallback_when_ai_unconfigured(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    questions = await generate_questions_with_ai("python", "Python Developer", "medium")
    review = await evaluate_with_ai(
        "Explain decorators",
        "A decorator wraps a function to add reusable behavior. For example, I implemented timing and tested the result.",
        "Python Developer",
    )
    assert len(questions["questions"]) == 4
    assert not questions["ai_generated"]
    assert review["evaluation_method"] == "deterministic"
    assert review["evaluation_notice"]


def test_adzuna_provider_errors_do_not_log_api_key(monkeypatch, caplog):
    secret = "never-log-this-adzuna-key"
    monkeypatch.setattr(settings, "adzuna_app_id", "test-app")
    monkeypatch.setattr(settings, "adzuna_app_key", secret)

    def fail_request(*args, **kwargs):
        request = httpx.Request(
            "GET",
            f"https://api.adzuna.com/jobs?app_key={secret}",
        )
        response = httpx.Response(503, request=request)
        raise httpx.HTTPStatusError("upstream failure", request=request, response=response)

    monkeypatch.setattr(httpx, "get", fail_request)
    result = search_adzuna("developer", "Bangalore", "in", 1, 20)
    assert result["configured"]
    assert not result["ok"]
    assert secret not in caplog.text


def test_adzuna_search_cache_is_bounded(monkeypatch):
    monkeypatch.setattr(settings, "adzuna_app_id", "test-app")
    monkeypatch.setattr(settings, "adzuna_app_key", "test-key")
    monkeypatch.setattr(job_providers, "MAX_CACHE_ENTRIES", 2)
    job_providers._search_cache.clear()

    def successful_response(*args, **kwargs):
        request = httpx.Request("GET", "https://api.adzuna.com/jobs")
        return httpx.Response(200, json={"count": 0, "results": []}, request=request)

    monkeypatch.setattr(httpx, "get", successful_response)
    for index in range(3):
        result = search_adzuna(f"query-{index}", "", "in", 1, 10)
        assert result["ok"]

    assert len(job_providers._search_cache) == 2
    job_providers._search_cache.clear()


@pytest.mark.parametrize(
    "secret",
    [
        DEVELOPMENT_SECRET_KEY,
        "change-this-to-a-long-random-secret",
        "short",
    ],
)
def test_production_settings_reject_weak_secret_keys(secret):
    with pytest.raises(ValidationError):
        Settings(app_env="production", secret_key=secret)


def test_production_settings_accept_configured_secret():
    settings = Settings(app_env="production", secret_key="a" * 48)
    assert settings.secret_key == "a" * 48


@pytest.mark.parametrize(
    ("raw_url", "expected_url"),
    [
        ("postgres://user:pass@host:5432/careeriq", "postgresql+psycopg://user:pass@host:5432/careeriq"),
        ("postgresql://user:pass@host:5432/careeriq", "postgresql+psycopg://user:pass@host:5432/careeriq"),
        ("  postgresql://user:pass@host:5432/careeriq  ", "postgresql+psycopg://user:pass@host:5432/careeriq"),
        ("postgresql+psycopg://user:pass@host:5432/careeriq", "postgresql+psycopg://user:pass@host:5432/careeriq"),
        ("sqlite:///./careeriq.db", "sqlite:///./careeriq.db"),
    ],
)
def test_database_url_normalizes_postgres_schemes_to_psycopg(raw_url, expected_url):
    configured = Settings(database_url=raw_url)
    assert configured.database_url == expected_url


def test_pdf_upload_rejects_oversize_and_removes_partial_file(tmp_path: Path):
    destination = tmp_path / "oversize.pdf"

    with pytest.raises(ResumeTooLargeError):
        store_pdf_upload(BytesIO(b"%PDF-" + b"x" * 20), str(destination), max_bytes=10)

    assert not destination.exists()


def test_pdf_upload_requires_pdf_signature_and_removes_invalid_file(tmp_path: Path):
    destination = tmp_path / "not-a-pdf.pdf"

    with pytest.raises(InvalidResumePDFError):
        store_pdf_upload(BytesIO(b"plain text"), str(destination))

    assert not destination.exists()


def test_pdf_extraction_reports_malformed_pdf(tmp_path: Path):
    source = tmp_path / "malformed.pdf"
    source.write_bytes(b"%PDF-not-a-valid-document")

    with pytest.raises(InvalidResumePDFError):
        extract_pdf_text(str(source))
