from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import User, Job, Company, Application
from app.schemas.schemas import JobCreate, JobUpdate
from app.core.dependencies import require_admin

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/dashboard")
def dashboard(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return {
        "students": db.scalar(select(func.count(User.id)).where(User.role == "student")) or 0,
        "jobs": db.scalar(select(func.count(Job.id)).where(Job.active == True)) or 0,
        "companies": db.scalar(select(func.count(Company.id))) or 0,
        "applications": db.scalar(select(func.count(Application.id))) or 0,
    }


@router.post("/jobs")
def create_job(payload: JobCreate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.name == payload.company_name))
    if not company:
        company = Company(name=payload.company_name)
        db.add(company)
        db.flush()
    job = Job(company_id=company.id, title=payload.title, description=payload.description,
              location=payload.location, work_mode=payload.work_mode,
              experience_level=payload.experience_level, required_skills=payload.required_skills,
              application_url=payload.application_url)
    db.add(job)
    db.commit()
    db.refresh(job)
    return {"id": job.id, "title": job.title}


@router.put("/jobs/{job_id}")
def update_job(job_id: int, payload: JobUpdate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    updates = payload.model_dump(exclude_unset=True)
    company_name = updates.pop("company_name", None)
    if company_name is not None:
        company = db.scalar(select(Company).where(Company.name == company_name))
        if not company:
            company = Company(name=company_name)
            db.add(company)
            db.flush()
        job.company_id = company.id
    for key, value in updates.items():
        setattr(job, key, value)
    db.commit()
    return {"id": job.id, "title": job.title}


@router.delete("/jobs/{job_id}")
def delete_job(job_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    job.active = False
    db.commit()
    return {"message": "Job archived"}


@router.get("/users")
def users(page: int = 1, limit: int = 50, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(User).offset((page - 1) * limit).limit(limit)).all()
    return [{"id": row.id, "name": row.name, "email": row.email, "role": row.role, "is_active": row.is_active} for row in rows]
