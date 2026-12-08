import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import SessionLocal, get_db
from app.models.models import Job, Resume

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_readiness_checks_database():
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_readiness_fails_when_users_table_is_missing(monkeypatch):
    incomplete_engine = create_engine("sqlite://", poolclass=StaticPool)
    monkeypatch.setattr("app.main.engine", incomplete_engine)

    try:
        response = client.get("/ready")
    finally:
        incomplete_engine.dispose()

    assert response.status_code == 503
    assert response.json()["detail"] == "Database is not ready"


def test_login_with_valid_credentials():
    email = f"auth-valid-{uuid.uuid4().hex}@example.com"
    registered = client.post(
        "/auth/register",
        json={"name": "Auth Test Student", "email": email, "password": "strongpass123"},
    )
    assert registered.status_code == 200

    response = client.post(
        "/auth/login",
        json={"email": email, "password": "strongpass123"},
    )

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_login_with_invalid_credentials():
    email = f"auth-invalid-{uuid.uuid4().hex}@example.com"
    registered = client.post(
        "/auth/register",
        json={"name": "Auth Test Student", "email": email, "password": "strongpass123"},
    )
    assert registered.status_code == 200

    response = client.post(
        "/auth/login",
        json={"email": email, "password": "incorrect-test-password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_login_database_error_returns_service_unavailable():
    broken_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    broken_session = sessionmaker(autocommit=False, autoflush=False, bind=broken_engine)

    def get_db_without_schema():
        db = broken_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = get_db_without_schema
    try:
        response = client.post(
            "/auth/login",
            json={"email": "schema-check@example.com", "password": "invalid-test-password"},
            headers={"Origin": "http://127.0.0.1:5501"},
        )
    finally:
        app.dependency_overrides.pop(get_db, None)
        broken_engine.dispose()

    assert response.status_code == 503
    assert response.json()["detail"] == "Authentication service is temporarily unavailable"
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5501"


def test_resume_history_can_be_deleted_with_its_file():
    email = f"resume-history-{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"name": "Resume History Student", "email": email, "password": "strongpass123"},
    )
    login = client.post("/auth/login", json={"email": email, "password": "strongpass123"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    user = client.get("/auth/me", headers=headers).json()
    upload_directory = Path(__file__).resolve().parents[2] / "uploads"
    upload_directory.mkdir(exist_ok=True)
    resume_path = upload_directory / f"{user['id']}_{uuid.uuid4().hex}.pdf"
    resume_path.write_bytes(b"%PDF-test")

    db = SessionLocal()
    resume = Resume(user_id=user["id"], original_name="history.pdf", file_path=str(resume_path), score=70)
    db.add(resume)
    db.commit()
    db.refresh(resume)
    resume_id = resume.id
    db.close()

    try:
        history = client.get("/resume/history", headers=headers)
        assert any(row["id"] == resume_id for row in history.json())

        deleted = client.delete(f"/resume/{resume_id}", headers=headers)

        assert deleted.status_code == 204
        assert not resume_path.exists()
    finally:
        resume_path.unlink(missing_ok=True)


def test_register_and_login():
    email = "student.careeriq@example.com"
    registered = client.post("/auth/register", json={"name": "Career Student", "email": email, "password": "strongpass123"})
    assert registered.status_code in (200, 409)
    login = client.post("/auth/login", json={"email": email, "password": "strongpass123"})
    assert login.status_code == 200
    assert "access_token" in login.json()


def test_profile_requires_authentication():
    response = client.get("/profile")
    assert response.status_code == 401


def test_api_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_local_live_server_port_5501_is_allowed_by_cors():
    response = client.options(
        "/auth/login",
        headers={
            "Origin": "http://127.0.0.1:5501",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5501"


def test_dashboard_does_not_fabricate_resume_or_readiness():
    email = "dashboard.empty@example.com"
    registered = client.post(
        "/auth/register",
        json={"name": "Empty Dashboard", "email": email, "password": "strongpass123"},
    )
    assert registered.status_code == 200
    login = client.post(
        "/auth/login",
        json={"email": email, "password": "strongpass123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    response = client.get("/dashboard", headers=headers)

    assert response.status_code == 200
    assert response.json()["resume_score"] is None
    assert response.json()["career_readiness"] is None


def test_application_update_and_delete_are_owner_scoped():
    email = "application.lifecycle@example.com"
    client.post(
        "/auth/register",
        json={"name": "Application Student", "email": email, "password": "strongpass123"},
    )
    login = client.post("/auth/login", json={"email": email, "password": "strongpass123"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    db = SessionLocal()
    job = db.query(Job).filter(Job.title == "Lifecycle Test Role").first()
    if not job:
        job = Job(title="Lifecycle Test Role", description="Test job", active=True)
        db.add(job)
        db.commit()
        db.refresh(job)
    db.close()

    created = client.post(
        "/applications",
        headers=headers,
        json={"job_id": job.id, "status": "saved", "notes": "Initial note"},
    )
    assert created.status_code == 200
    application_id = created.json()["id"]

    updated = client.patch(
        f"/applications/{application_id}",
        headers=headers,
        json={"status": "interview", "notes": "Interview scheduled"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "interview"

    deleted = client.delete(f"/applications/{application_id}", headers=headers)
    assert deleted.status_code == 204


def test_interview_answer_requires_a_session_question():
    email = "interview.integrity@example.com"
    client.post(
        "/auth/register",
        json={"name": "Interview Student", "email": email, "password": "strongpass123"},
    )
    login = client.post("/auth/login", json={"email": email, "password": "strongpass123"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    started = client.post(
        "/interview/start",
        headers=headers,
        json={"interview_type": "technical", "target_role": "Backend Developer", "difficulty": "medium"},
    )
    assert started.status_code == 200
    question = started.json()["questions"][0]

    invalid = client.post(
        "/interview/answer",
        headers=headers,
        json={"interview_id": started.json()["id"], "question": "Unrelated question", "answer": "Some answer"},
    )
    assert invalid.status_code == 400

    valid = client.post(
        "/interview/answer",
        headers=headers,
        json={"interview_id": started.json()["id"], "question": question, "answer": "I solved the problem, measured the result, and tested the implementation."},
    )
    assert valid.status_code == 200


def test_job_search_paginates_provider_and_local_sources(monkeypatch):
    suffix = uuid.uuid4().hex[:8]
    email = f"pagination-{suffix}@example.com"
    client.post(
        "/auth/register",
        json={"name": "Pagination Student", "email": email, "password": "strongpass123"},
    )
    login = client.post("/auth/login", json={"email": email, "password": "strongpass123"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    db = SessionLocal()
    local_titles = {f"pagination-fixture-{suffix}-{index}" for index in range(2)}
    for title in local_titles:
        db.add(Job(title=title, description="pagination-fixture", source="CareerIQ Admin", active=True))
    db.commit()
    db.close()

    external_jobs = [
        {
            "title": f"external-fixture-{suffix}-{index}",
            "redirect_url": f"https://jobs.example.com/{suffix}/{index}",
            "company": {"display_name": f"Fixture Company {suffix} {index}"},
            "location": {"display_name": "Remote"},
            "description": "pagination-fixture",
        }
        for index in range(2)
    ]
    monkeypatch.setattr(
        "app.routes.jobs.search_adzuna",
        lambda *args: {
            "configured": True,
            "ok": True,
            "total": 2,
            "jobs": external_jobs,
            "message": None,
        },
    )

    first_page = client.get(
        "/jobs/search",
        headers=headers,
        params={"q": "pagination-fixture", "page": 1, "limit": 2},
    )
    second_page = client.get(
        "/jobs/search",
        headers=headers,
        params={"q": "pagination-fixture", "page": 2, "limit": 2},
    )

    assert first_page.status_code == second_page.status_code == 200
    assert all(item["source"] == "Adzuna" for item in first_page.json()["results"])
    assert {item["title"] for item in second_page.json()["results"]} == local_titles


def test_generated_roadmap_tasks_include_ids_and_can_be_toggled():
    email = f"roadmap-{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"name": "Roadmap Student", "email": email, "password": "strongpass123"},
    )
    login = client.post("/auth/login", json={"email": email, "password": "strongpass123"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    generated = client.post("/roadmap/generate", headers=headers, json={"target_role": "Python Backend Developer"})
    assert generated.status_code == 200
    tasks = generated.json()["tasks"]
    assert tasks
    first_task = tasks[0]
    assert isinstance(first_task["id"], int)
    assert first_task["completed"] is False

    toggled = client.patch(
        f"/roadmap/tasks/{first_task['id']}",
        headers=headers,
        json={"completed": True},
    )
    assert toggled.status_code == 200
    assert toggled.json()["completed"] is True
