from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Job, Company, JobMatch, Application, Skill, StudentSkill, User
from app.schemas.schemas import ApplicationCreate, ApplicationUpdate
from app.core.dependencies import get_current_user
from app.services.matching_service import parse_skills, match_skills
import json
import re
from urllib.parse import urlparse
from datetime import datetime, timezone
from app.services.job_providers import SUPPORTED_COUNTRIES, search_adzuna
from app.services.resume_service import extract_skills

router = APIRouter(tags=["Jobs"])


def _job_response(job: Job, company: Company | None) -> dict:
    return {
        "id": job.id,
        "title": job.title,
        "company": company.name if company else "Independent",
        "description": job.description,
        "location": job.location,
        "work_mode": job.work_mode,
        "experience_level": job.experience_level,
        "required_skills": job.required_skills,
        "application_url": job.application_url,
        "source": job.source,
        "last_verified": job.last_verified.isoformat(),
    }


def _cache_adzuna_results(db: Session, results: list[dict]) -> list[Job]:
    jobs = []
    for item in results:
        title = item.get("title")
        application_url = item.get("redirect_url")
        if not title or not application_url or urlparse(application_url).scheme not in {"http", "https"}:
            continue

        company_data = item.get("company") or {}
        company_name = company_data.get("display_name") or "Employer not provided"
        company = db.scalar(select(Company).where(Company.name == company_name))
        if not company:
            company = Company(name=company_name)
            db.add(company)
            db.flush()

        location_data = item.get("location") or {}
        location = location_data.get("display_name") or "Location not specified"
        description = item.get("description") or ""
        skills = extract_skills(f"{title} {description}")
        details = []
        if item.get("salary_min") or item.get("salary_max"):
            salary_range = " - ".join(
                str(int(value)) for value in (item.get("salary_min"), item.get("salary_max")) if value
            )
            details.append(f"Salary listed: {salary_range}")
        if item.get("contract_type"):
            details.append(f"Contract: {item['contract_type']}")
        if details:
            description = f"{description}\n\n" + " | ".join(details)

        existing = db.scalar(
            select(Job).where(Job.source == "Adzuna", Job.application_url == application_url)
        )
        values = {
            "company_id": company.id,
            "title": title[:255],
            "description": description,
            "location": location[:255],
            "work_mode": "remote" if "remote" in f"{title} {location} {description}".lower() else "unspecified",
            "experience_level": "unspecified",
            "required_skills": ",".join(skills) or None,
            "source": "Adzuna",
            "application_url": application_url[:1000],
            "active": True,
        }
        if existing:
            for key, value in values.items():
                setattr(existing, key, value)
            existing.last_verified = datetime.now(timezone.utc).replace(tzinfo=None)
            jobs.append(existing)
        else:
            job = Job(**values)
            db.add(job)
            jobs.append(job)

    db.flush()
    return jobs


@router.get("/jobs/search")
def search_jobs(
    q: str = "",
    location: str = "",
    work_mode: str = "",
    experience_level: str = "",
    country: str = Query("in", min_length=2, max_length=2),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    country_code = country.lower()
    if country_code not in SUPPORTED_COUNTRIES:
        raise HTTPException(422, "Unsupported job-search country code")

    local_query = select(Job).where(Job.active == True, Job.source != "Adzuna")
    if q:
        terms = re.findall(r"[\w+#.]+", q)[:8]
        if terms:
            local_query = local_query.where(
                or_(*[
                    or_(Job.title.ilike(f"%{term}%"), Job.description.ilike(f"%{term}%"))
                    for term in terms
                ])
            )
    if location:
        local_query = local_query.where(Job.location.ilike(f"%{location}%"))
    if work_mode:
        local_query = local_query.where(Job.work_mode == work_mode)
    if experience_level:
        local_query = local_query.where(Job.experience_level == experience_level)
    local_total = db.scalar(select(func.count()).select_from(local_query.subquery())) or 0
    combined_start = (page - 1) * limit
    combined_end = combined_start + limit
    provider = search_adzuna(q, location, country_code, 1, combined_end)
    external_jobs = _cache_adzuna_results(db, provider["jobs"]) if provider["ok"] else []
    db.commit()
    external_items: list[dict] = []
    for job in external_jobs:
        if work_mode and job.work_mode != work_mode:
            continue
        if experience_level and job.experience_level != experience_level:
            continue
        company = db.get(Company, job.company_id) if job.company_id else None
        external_items.append(_job_response(job, company))

    external_count = len(external_items)
    local_start = max(0, combined_start - external_count)
    local_count = max(0, combined_end - max(external_count, combined_start))
    local_jobs = db.scalars(
        local_query.order_by(Job.last_verified.desc()).offset(local_start).limit(local_count)
    ).all()
    local_items = [
        _job_response(job, db.get(Company, job.company_id) if job.company_id else None)
        for job in local_jobs
    ]
    if combined_start < external_count:
        external_slice = external_items[combined_start:min(combined_end, external_count)]
        results = external_slice + local_items
    else:
        results = local_items
    results = results[:limit]
    sources = [
        {"name": "CareerIQ listings", "configured": True, "ok": True, "count": local_total},
        {
            "name": "Adzuna",
            "configured": provider["configured"],
            "ok": provider["ok"],
            "count": external_count if work_mode or experience_level else (provider["total"] if provider["ok"] else 0),
            "message": provider["message"],
        },
    ]
    provider_total = (
        external_count
        if work_mode or experience_level
        else (provider["total"] if provider["ok"] else 0)
    )
    total = local_total + provider_total
    return {
        "results": results,
        "page": page,
        "limit": limit,
        "total_results": total,
        "has_more": page * limit < total,
        "sources": sources,
        "country": country_code,
    }


@router.get("/jobs")
def list_jobs(q: str = "", location: str = "", work_mode: str = "", experience_level: str = "",
             page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
             db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    query = select(Job).where(Job.active == True)
    if q:
        query = query.where(Job.title.ilike(f"%{q}%"))
    if location:
        query = query.where(Job.location.ilike(f"%{location}%"))
    if work_mode:
        query = query.where(Job.work_mode == work_mode)
    if experience_level:
        query = query.where(Job.experience_level == experience_level)
    rows = db.scalars(query.offset((page - 1) * limit).limit(limit)).all()
    return [{"id": row.id, "title": row.title, "location": row.location, "work_mode": row.work_mode,
             "experience_level": row.experience_level, "required_skills": row.required_skills,
             "source": row.source, "last_verified": row.last_verified.isoformat()} for row in rows]


@router.get("/jobs/recommended")
def recommended_jobs(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    skill_names = db.execute(select(Skill.name).join(StudentSkill, StudentSkill.skill_id == Skill.id).where(StudentSkill.user_id == current.id)).scalars().all()
    result = []
    for job in db.scalars(select(Job).where(Job.active == True)).all():
        match = match_skills(set(skill.lower() for skill in skill_names), parse_skills(job.required_skills))
        result.append({"id": job.id, "title": job.title, "location": job.location, "compatibility_score": match["score"],
                       "matched_skills": match["matched"], "missing_skills": match["missing"]})
    return sorted(result, key=lambda item: item["compatibility_score"], reverse=True)


@router.post("/jobs/match")
def match_job(payload: dict, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job_id = payload.get("job_id")
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    skill_names = db.execute(select(Skill.name).join(StudentSkill, StudentSkill.skill_id == Skill.id).where(StudentSkill.user_id == current.id)).scalars().all()
    match = match_skills(set(skill.lower() for skill in skill_names), parse_skills(job.required_skills))
    db.add(JobMatch(user_id=current.id, job_id=job.id, compatibility_score=match["score"],
                    matched_skills=json.dumps(match["matched"]), missing_skills=json.dumps(match["missing"])))
    db.commit()
    return {"job_id": job.id, "compatibility_score": match["score"], "matched_skills": match["matched"], "missing_skills": match["missing"]}


@router.get("/jobs/{job_id}")
def job_detail(job_id: int, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    company = db.get(Company, job.company_id) if job.company_id else None
    return {"id": job.id, "title": job.title, "company": company.name if company else "Independent",
            "description": job.description, "location": job.location, "work_mode": job.work_mode,
            "experience_level": job.experience_level, "required_skills": job.required_skills,
            "application_url": job.application_url, "source": job.source,
            "last_verified": job.last_verified.isoformat()}


@router.post("/applications")
def create_application(payload: ApplicationCreate, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.get(Job, payload.job_id):
        raise HTTPException(404, "Job not found")
    application = Application(user_id=current.id, job_id=payload.job_id, status=payload.status, notes=payload.notes)
    db.add(application)
    db.commit()
    db.refresh(application)
    return {"id": application.id, "status": application.status}


@router.get("/applications")
def list_applications(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Application).where(Application.user_id == current.id).order_by(Application.created_at.desc())).all()
    result = []
    for row in rows:
        job = db.get(Job, row.job_id)
        company = db.get(Company, job.company_id) if job and job.company_id else None
        result.append({
            "id": row.id,
            "job_id": row.job_id,
            "job_title": job.title if job else "Unknown job",
            "company": company.name if company else "Independent",
            "status": row.status,
            "notes": row.notes,
            "created_at": row.created_at.isoformat(),
        })
    return result


@router.patch("/applications/{application_id}")
def update_application(application_id: int, payload: ApplicationUpdate,
                       current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    application = db.get(Application, application_id)
    if not application or application.user_id != current.id:
        raise HTTPException(404, "Application not found")
    if payload.status is not None:
        application.status = payload.status
    if payload.notes is not None:
        application.notes = payload.notes
    db.commit()
    db.refresh(application)
    return {"id": application.id, "status": application.status, "notes": application.notes}


@router.delete("/applications/{application_id}", status_code=204)
def delete_application(application_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    application = db.get(Application, application_id)
    if not application or application.user_id != current.id:
        raise HTTPException(404, "Application not found")
    db.delete(application)
    db.commit()
