from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
import json
from app.database import get_db
from app.models.models import Roadmap, RoadmapTask, StudentProfile, StudentSkill, Skill, User
from app.schemas.schemas import RoadmapGenerate, TaskUpdate
from app.core.dependencies import get_current_user
from app.agents.skill_gap_agent import analyze
from app.agents.roadmap_agent import generate

router = APIRouter(prefix="/roadmap", tags=["Roadmap"])


@router.post("/generate")
def generate_roadmap(payload: RoadmapGenerate, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current.id))
    role = payload.target_role or (profile.target_role if profile and profile.target_role else "Software Engineer")
    names = db.execute(select(Skill.name).join(StudentSkill, StudentSkill.skill_id == Skill.id).where(StudentSkill.user_id == current.id)).scalars().all()
    gap = analyze(role, set(names))
    tasks = generate(role, gap["missing"])
    roadmap = Roadmap(user_id=current.id, target_role=role, plan=json.dumps(tasks))
    db.add(roadmap)
    db.flush()
    created_tasks = []
    for task in tasks:
        row = RoadmapTask(
            roadmap_id=roadmap.id,
            title=task["title"],
            description=task["description"],
            week=task["week"],
        )
        db.add(row)
        created_tasks.append(row)
    db.commit()
    db.refresh(roadmap)
    return {
        "id": roadmap.id,
        "target_role": role,
        "tasks": [
            {
                "id": row.id,
                "title": row.title,
                "description": row.description,
                "week": row.week,
                "completed": row.completed,
            }
            for row in created_tasks
        ],
    }


@router.get("")
def latest(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    roadmap = db.scalar(select(Roadmap).where(Roadmap.user_id == current.id).order_by(Roadmap.created_at.desc()))
    if not roadmap:
        return {"roadmap": None, "tasks": []}
    tasks = db.scalars(select(RoadmapTask).where(RoadmapTask.roadmap_id == roadmap.id).order_by(RoadmapTask.week)).all()
    return {"roadmap": {"id": roadmap.id, "target_role": roadmap.target_role},
            "tasks": [{"id": task.id, "title": task.title, "description": task.description, "week": task.week, "completed": task.completed} for task in tasks]}


@router.get("/{roadmap_id}")
def get_roadmap(roadmap_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    roadmap = db.get(Roadmap, roadmap_id)
    if not roadmap or roadmap.user_id != current.id:
        raise HTTPException(404, "Roadmap not found")
    tasks = db.scalars(select(RoadmapTask).where(RoadmapTask.roadmap_id == roadmap.id)).all()
    return {"id": roadmap.id, "target_role": roadmap.target_role,
            "tasks": [{"id": task.id, "title": task.title, "description": task.description, "week": task.week, "completed": task.completed} for task in tasks]}


@router.patch("/tasks/{task_id}")
def update_task(task_id: int, payload: TaskUpdate, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.get(RoadmapTask, task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    roadmap = db.get(Roadmap, task.roadmap_id)
    if roadmap.user_id != current.id:
        raise HTTPException(403, "Not authorized")
    task.completed = payload.completed
    db.commit()
    return {"id": task.id, "completed": task.completed}
