from pathlib import Path
import uuid

from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models.models import (
    AgentExecutionLog,
    Company,
    Interview,
    InterviewAnswer,
    Job,
    Resume,
    Skill,
    SkillAssessment,
    StudentSkill,
    User,
)
from app.services.resume_service import MAX_RESUME_SIZE_BYTES


client = TestClient(app)


def auth_headers(email: str) -> dict[str, str]:
    response = client.post(
        "/auth/login",
        json={"email": email, "password": "strongpass123"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def register_student(email: str) -> dict[str, str]:
    response = client.post(
        "/auth/register",
        json={"name": "End To End Student", "email": email, "password": "strongpass123"},
    )
    assert response.status_code in (200, 409)
    return auth_headers(email)


def test_student_career_workflow():
    headers = register_student("career.e2e@example.com")

    job_search = client.get(
        "/jobs/search",
        headers=headers,
        params={"q": "Python Developer", "country": "in"},
    )
    assert job_search.status_code == 200
    assert "results" in job_search.json()
    assert "sources" in job_search.json()

    profile = client.put(
        "/profile",
        headers=headers,
        json={
            "education": "B.Tech Computer Science",
            "graduation_year": 2027,
            "college_name": "Engineering College",
            "career_interests": "Backend development",
            "preferred_roles": "Python Developer",
            "preferred_locations": "Bangalore, Remote",
            "target_role": "Python Backend Developer",
        },
    )
    assert profile.status_code == 200

    skills = client.put(
        "/profile/skills",
        headers=headers,
        json={"skills": {"Python": 4, "Git": 3, "SQL": 3}},
    )
    assert skills.status_code == 200

    resume = client.post(
        "/resume/analyze",
        headers=headers,
        json={
            "text": (
                "Python developer education at Engineering College. "
                "Built FastAPI projects using SQL, Docker, Git, and MySQL."
            )
        },
    )
    assert resume.status_code == 200
    assert resume.json()["score"] >= 0

    gaps = client.post(
        "/skills/analyze",
        headers=headers,
        json={"target_role": "Python Backend Developer"},
    )
    assert gaps.status_code == 200
    assert "missing" in gaps.json()

    roadmap = client.post(
        "/roadmap/generate",
        headers=headers,
        json={"target_role": "Python Backend Developer"},
    )
    assert roadmap.status_code == 200
    assert roadmap.json()["tasks"]

    interview = client.post(
        "/interview/start",
        headers=headers,
        json={
            "interview_type": "python",
            "target_role": "Python Backend Developer",
            "difficulty": "medium",
        },
    )
    assert interview.status_code == 200
    interview_id = interview.json()["id"]

    answer = client.post(
        "/interview/answer",
        headers=headers,
        json={
            "interview_id": interview_id,
            "question": interview.json()["questions"][0],
            "answer": "Decorators wrap functions to add behavior while preserving reusable function logic.",
        },
    )
    assert answer.status_code == 200

    finish = client.post(
        "/interview/finish",
        headers=headers,
        json={"interview_id": interview_id},
    )
    assert finish.status_code == 200
    assert "total_score" in finish.json()

    projects = client.post(
        "/projects/recommend",
        headers=headers,
        json={"target_role": "Python Backend Developer", "experience_level": "entry"},
    )
    assert projects.status_code == 200
    assert projects.json()
    repeated_projects = client.post(
        "/projects/recommend",
        headers=headers,
        json={"target_role": "Python Backend Developer", "experience_level": "entry"},
    )
    assert repeated_projects.status_code == 200
    assert [project["id"] for project in repeated_projects.json()] == [
        project["id"] for project in projects.json()
    ]

    conversation = client.post(
        "/agent/chat",
        headers=headers,
        json={"message": "Which skills should I learn next?"},
    )
    assert conversation.status_code == 200
    assert "response" in conversation.json()
    assert conversation.json()["provider_status"] in {"deterministic", "gemini", "openai", "unavailable"}
    follow_up = client.post(
        "/agent/chat",
        headers=headers,
        json={
            "message": "Can you make that a study plan?",
            "conversation_id": conversation.json()["conversation_id"],
        },
    )
    assert follow_up.status_code == 200
    history = client.get(
        f"/agent/conversations/{conversation.json()['conversation_id']}",
        headers=headers,
    )
    assert history.status_code == 200
    assert len(history.json()) == 4


def test_admin_role_enforcement():
    student_headers = register_student("rbac.e2e@example.com")
    admin_dashboard = client.get("/admin/dashboard", headers=student_headers)
    assert admin_dashboard.status_code == 403


def test_account_deletion_removes_resume_file_and_owned_records():
    headers = register_student("account.deletion.e2e@example.com")
    user_id = client.get("/auth/me", headers=headers).json()["id"]
    upload_directory = Path(__file__).resolve().parents[2] / "uploads"
    resume_path = upload_directory / f"{user_id}_{uuid.uuid4().hex}.pdf"
    resume_path.write_bytes(b"%PDF-test")

    db = SessionLocal()
    try:
        skill = Skill(name=f"Deletion Test Skill {uuid.uuid4().hex}")
        db.add(skill)
        db.flush()
        db.add(StudentSkill(user_id=user_id, skill_id=skill.id, proficiency=3))
        db.add(Resume(user_id=user_id, original_name="test.pdf", file_path=str(resume_path)))
        interview = Interview(
            user_id=user_id,
            interview_type="technical",
            target_role="Test role",
            difficulty="easy",
            questions="[]",
        )
        db.add(interview)
        db.flush()
        db.add(InterviewAnswer(interview_id=interview.id, question="Test?", answer="Test"))
        db.add(SkillAssessment(user_id=user_id, target_role="Test role", result="{}"))
        db.add(AgentExecutionLog(user_id=user_id, agent_name="test", intent="test", status="ok"))
        db.commit()
    finally:
        db.close()

    try:
        response = client.delete("/auth/account", headers=headers)
        assert response.status_code == 200
        assert not resume_path.exists()

        db = SessionLocal()
        try:
            assert db.get(User, user_id) is None
            assert db.query(StudentSkill).filter_by(user_id=user_id).count() == 0
            assert db.query(Interview).filter_by(user_id=user_id).count() == 0
            assert db.query(SkillAssessment).filter_by(user_id=user_id).count() == 0
            assert db.query(AgentExecutionLog).filter_by(user_id=user_id).count() == 0
            assert db.query(Resume).filter_by(user_id=user_id).count() == 0
        finally:
            db.close()
    finally:
        resume_path.unlink(missing_ok=True)


def test_resume_upload_rejects_oversize_and_invalid_pdfs_without_leaving_files():
    headers = register_student("resume.upload.limits.e2e@example.com")
    user_id = client.get("/auth/me", headers=headers).json()["id"]
    upload_directory = Path(__file__).resolve().parents[2] / "uploads"
    existing_files = set(upload_directory.glob(f"{user_id}_*.pdf"))

    oversized = client.post(
        "/resume/upload",
        headers=headers,
        files={
            "file": (
                "large.pdf",
                b"%PDF-" + b"x" * (MAX_RESUME_SIZE_BYTES + 64 * 1024 + 1),
                "application/pdf",
            )
        },
    )
    assert oversized.status_code == 413

    oversized_file = client.post(
        "/resume/upload",
        headers=headers,
        files={
            "file": (
                "large-file.pdf",
                b"%PDF-" + b"x" * MAX_RESUME_SIZE_BYTES,
                "application/pdf",
            )
        },
    )
    assert oversized_file.status_code == 413

    invalid_signature = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("not-a-pdf.pdf", b"plain text", "application/pdf")},
    )
    assert invalid_signature.status_code == 400

    malformed_pdf = client.post(
        "/resume/upload",
        headers=headers,
        files={"file": ("malformed.pdf", b"%PDF-not-a-valid-document", "application/pdf")},
    )
    assert malformed_pdf.status_code == 400
    assert set(upload_directory.glob(f"{user_id}_*.pdf")) == existing_files


def test_external_job_search_caches_and_labels_provider_listing(monkeypatch):
    headers = register_student("jobs.provider.e2e@example.com")
    monkeypatch.setattr(
        "app.routes.jobs.search_adzuna",
        lambda query, location, country, page, limit: {
            "configured": True,
            "ok": True,
            "total": 1,
            "message": None,
            "jobs": [
                {
                    "title": "Python API Engineer",
                    "description": "Build Python and FastAPI services with SQL.",
                    "redirect_url": "https://jobs.example.com/careeriq-provider-test",
                    "company": {"display_name": "Provider Test Company"},
                    "location": {"display_name": "Remote, United States"},
                }
            ],
        },
    )
    response = client.get(
        "/jobs/search",
        headers=headers,
        params={"q": "Python API Engineer", "country": "us"},
    )

    assert response.status_code == 200
    result = next(
        item for item in response.json()["results"]
        if item["application_url"] == "https://jobs.example.com/careeriq-provider-test"
    )
    assert result["source"] == "Adzuna"
    assert result["required_skills"]
    cleanup = SessionLocal()
    try:
        cleanup.query(Job).filter_by(
            application_url="https://jobs.example.com/careeriq-provider-test"
        ).delete(synchronize_session=False)
        cleanup.query(Company).filter_by(name="Provider Test Company").delete(
            synchronize_session=False
        )
        cleanup.commit()
    finally:
        cleanup.close()


def test_job_search_matches_any_role_keyword(monkeypatch):
    headers = register_student("jobs.keywords.e2e@example.com")
    db = SessionLocal()
    try:
        company = db.query(Company).filter_by(name="Keyword Search Test Company").first()
        if not company:
            company = Company(name="Keyword Search Test Company")
            db.add(company)
            db.flush()
        if not db.query(Job).filter_by(title="Python Backend Intern Test").first():
            db.add(
                Job(
                    company_id=company.id,
                    title="Python Backend Intern Test",
                    description="Build and maintain APIs.",
                    location="Keyword Test City",
                    work_mode="hybrid",
                    experience_level="entry",
                    required_skills="python,fastapi",
                    source="CareerIQ Test",
                    application_url="https://example.com/python-backend-test",
                )
            )
        db.commit()
    finally:
        db.close()

    monkeypatch.setattr(
        "app.routes.jobs.search_adzuna",
        lambda query, location, country, page, limit: {
            "configured": False,
            "ok": False,
            "total": 0,
            "jobs": [],
            "message": "Provider not configured",
        },
    )
    response = client.get(
        "/jobs/search",
        headers=headers,
        params={"q": "Python Developer", "location": "Keyword Test City", "country": "in"},
    )

    assert response.status_code == 200
    assert any(job["title"] == "Python Backend Intern Test" for job in response.json()["results"])
    cleanup = SessionLocal()
    try:
        cleanup.query(Job).filter_by(
            title="Python Backend Intern Test",
            source="CareerIQ Test",
        ).delete(synchronize_session=False)
        cleanup.query(Company).filter_by(name="Keyword Search Test Company").delete(
            synchronize_session=False
        )
        cleanup.commit()
    finally:
        cleanup.close()
