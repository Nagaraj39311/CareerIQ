from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import StudentProfile, StudentSkill, Skill, Project, ProjectRecommendation, User
from app.schemas.schemas import ProjectRequest
from app.core.dependencies import get_current_user
from app.agents.project_agent import recommend
from app.agents.skill_gap_agent import analyze

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("/recommend")
def recommend_projects(payload: ProjectRequest, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current.id))
    role = payload.target_role or (profile.target_role if profile and profile.target_role else "Software Engineer")
    names = db.execute(select(Skill.name).join(StudentSkill, StudentSkill.skill_id == Skill.id).where(StudentSkill.user_id == current.id)).scalars().all()
    gap = analyze(role, set(names))
    recommendations = recommend(role, payload.experience_level, gap["missing"])
    saved = []
    for item in recommendations:
        project = db.scalar(
            select(Project)
            .join(ProjectRecommendation, ProjectRecommendation.project_id == Project.id)
            .where(
                ProjectRecommendation.user_id == current.id,
                Project.title == item["title"],
                Project.technology_stack == item["technology_stack"],
            )
        )
        if project:
            saved.append({"id": project.id, **item})
            continue

        project = db.scalar(
            select(Project).where(
                Project.title == item["title"],
                Project.technology_stack == item["technology_stack"],
            )
        )
        if not project:
            project = Project(
                title=item["title"],
                problem_statement=item["problem_statement"],
                description=item["description"],
                technology_stack=item["technology_stack"],
                difficulty=item["difficulty"],
                core_features=item["core_features"],
                skills_gained=item["skills_gained"],
                roadmap=item["roadmap"],
            )
            db.add(project)
            db.flush()
        db.add(ProjectRecommendation(user_id=current.id, project_id=project.id, reason=item["reason"]))
        saved.append({"id": project.id, **item})
    db.commit()
    return saved


@router.get("/recommended")
def recommended(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(Project, ProjectRecommendation).join(ProjectRecommendation, ProjectRecommendation.project_id == Project.id).where(ProjectRecommendation.user_id == current.id).order_by(ProjectRecommendation.created_at.desc())).all()
    return [{"id": project.id, "title": project.title, "description": project.description,
             "technology_stack": project.technology_stack, "difficulty": project.difficulty,
             "core_features": project.core_features, "skills_gained": project.skills_gained,
             "roadmap": project.roadmap, "reason": recommendation.reason}
            for project, recommendation in rows]
