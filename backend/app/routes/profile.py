from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import StudentProfile, StudentSkill, Skill, User
from app.schemas.schemas import ProfileUpdate, SkillUpdate
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/profile", tags=["Profile"])


@router.get("")
def get_profile(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current.id))
    return {"id": profile.id if profile else None, "education": profile.education if profile else None,
            "graduation_year": profile.graduation_year if profile else None,
            "college_name": profile.college_name if profile else None,
            "career_interests": profile.career_interests if profile else None,
            "preferred_roles": profile.preferred_roles if profile else None,
            "preferred_locations": profile.preferred_locations if profile else None,
            "target_role": profile.target_role if profile else None}


@router.put("")
def update_profile(payload: ProfileUpdate, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current.id))
    if not profile:
        profile = StudentProfile(user_id=current.id)
        db.add(profile)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return {"message": "Profile updated", "target_role": profile.target_role}


@router.get("/skills")
def get_skills(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(Skill.name, StudentSkill.proficiency).join(StudentSkill, StudentSkill.skill_id == Skill.id).where(StudentSkill.user_id == current.id)).all()
    return [{"name": name, "proficiency": proficiency} for name, proficiency in rows]


@router.put("/skills")
def put_skills(payload: SkillUpdate, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(StudentSkill).filter(StudentSkill.user_id == current.id).delete()
    for name, proficiency in payload.skills.items():
        skill = db.scalar(select(Skill).where(Skill.name == name.strip()))
        if not skill:
            skill = Skill(name=name.strip())
            db.add(skill)
            db.flush()
        db.add(StudentSkill(user_id=current.id, skill_id=skill.id, proficiency=min(5, max(1, proficiency))))
    db.commit()
    return {"message": "Skills updated"}
