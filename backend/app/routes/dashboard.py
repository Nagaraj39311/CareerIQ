from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import User, Resume, Application, Job, RoadmapTask, Roadmap, StudentSkill, Skill
from app.core.dependencies import get_current_user
from app.services.matching_service import match_skills, parse_skills

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("")
def dashboard(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.scalar(select(Resume).where(Resume.user_id == current.id).order_by(Resume.created_at.desc()))
    applications = db.scalar(select(func.count(Application.id)).where(Application.user_id == current.id)) or 0
    roadmap = db.scalar(select(Roadmap).where(Roadmap.user_id == current.id).order_by(Roadmap.created_at.desc()))
    completed = db.scalar(select(func.count(RoadmapTask.id)).where(RoadmapTask.roadmap_id == roadmap.id, RoadmapTask.completed == True)) if roadmap else 0
    total_tasks = db.scalar(select(func.count(RoadmapTask.id)).where(RoadmapTask.roadmap_id == roadmap.id)) if roadmap else 0
    skills = db.scalar(select(func.count(StudentSkill.id)).where(StudentSkill.user_id == current.id)) or 0
    skill_names = db.execute(
        select(Skill.name)
        .join(StudentSkill, StudentSkill.skill_id == Skill.id)
        .where(StudentSkill.user_id == current.id)
    ).scalars().all()
    recommended = 0
    for job in db.scalars(select(Job).where(Job.active == True)).all():
        match = match_skills(
            {skill.lower() for skill in skill_names},
            parse_skills(job.required_skills),
        )
        if match["score"] > 0:
            recommended += 1
    roadmap_progress = round(completed / total_tasks * 100, 1) if total_tasks else 0
    readiness_parts = []
    if resume:
        readiness_parts.append((resume.score or 0) * 0.6)
    if roadmap:
        readiness_parts.append(roadmap_progress * 0.4)
    career_readiness = round(sum(readiness_parts), 1) if readiness_parts else None
    return {"name": current.name, "resume_score": resume.score if resume else None,
            "career_readiness": career_readiness,
            "recommended_jobs": recommended, "applications": applications, "skills": skills,
            "roadmap_progress": roadmap_progress}
