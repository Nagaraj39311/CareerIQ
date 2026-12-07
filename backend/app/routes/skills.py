from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import StudentProfile, StudentSkill, Skill, SkillAssessment, User
from app.core.dependencies import get_current_user
from app.agents.skill_gap_agent import analyze

router = APIRouter(prefix="/skills", tags=["Skills"])


@router.post("/analyze")
def analyze_skills(payload: dict, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    role = payload.get("target_role")
    if not role:
        profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current.id))
        role = profile.target_role if profile and profile.target_role else "Software Engineer"
    names = db.execute(select(Skill.name).join(StudentSkill, StudentSkill.skill_id == Skill.id).where(StudentSkill.user_id == current.id)).scalars().all()
    result = analyze(role, set(names))
    db.add(SkillAssessment(user_id=current.id, target_role=role, result=str(result)))
    db.commit()
    return result


@router.get("/gaps")
def get_gaps(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current.id))
    role = profile.target_role if profile and profile.target_role else "Software Engineer"
    names = db.execute(select(Skill.name).join(StudentSkill, StudentSkill.skill_id == Skill.id).where(StudentSkill.user_id == current.id)).scalars().all()
    return analyze(role, set(names))
