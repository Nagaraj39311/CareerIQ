import json
import os
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Resume, Skill, StudentSkill, User
from app.core.dependencies import get_current_user
from app.schemas.schemas import ResumeTextAnalysis
from app.services.resume_service import (
    InvalidResumePDFError,
    ResumeTooLargeError,
    analyze_resume_text,
    extract_pdf_text,
    store_pdf_upload,
)

router = APIRouter(prefix="/resume", tags=["Resume"])


@router.post("/upload")
def upload_resume(file: UploadFile = File(...), current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF resumes are accepted")
    directory = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "uploads"))
    os.makedirs(directory, exist_ok=True)
    filename = f"{current.id}_{uuid.uuid4().hex}.pdf"
    path = os.path.join(directory, filename)
    persisted = False
    try:
        try:
            store_pdf_upload(file.file, path)
            text = extract_pdf_text(path)
        except ResumeTooLargeError as exc:
            raise HTTPException(413, "Resume PDF exceeds the 10 MiB upload limit") from exc
        except InvalidResumePDFError as exc:
            raise HTTPException(400, "The uploaded file is not a readable PDF") from exc

        analysis = analyze_resume_text(text)
        resume = Resume(user_id=current.id, original_name=file.filename, file_path=path, extracted_text=text,
                        analysis=json.dumps(analysis), score=analysis["score"])
        db.add(resume)
        db.flush()
        for name in analysis["extracted_skills"]:
            skill = db.scalar(select(Skill).where(Skill.name == name))
            if not skill:
                skill = Skill(name=name)
                db.add(skill)
                db.flush()
            if not db.scalar(select(StudentSkill).where(StudentSkill.user_id == current.id, StudentSkill.skill_id == skill.id)):
                db.add(StudentSkill(user_id=current.id, skill_id=skill.id, proficiency=3))
        db.commit()
        persisted = True
        return {"id": resume.id, "score": resume.score, "analysis": analysis}
    finally:
        if not persisted and os.path.exists(path):
            os.remove(path)


@router.post("/analyze")
def analyze_resume(payload: ResumeTextAnalysis, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return analyze_resume_text(payload.text)


@router.get("/history")
def resume_history(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Resume).where(Resume.user_id == current.id).order_by(Resume.created_at.desc())).all()
    return [{"id": row.id, "original_name": row.original_name, "score": row.score, "created_at": row.created_at.isoformat()} for row in rows]


@router.get("/{resume_id}")
def resume_detail(resume_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.get(Resume, resume_id)
    if not resume or resume.user_id != current.id:
        raise HTTPException(404, "Resume not found")
    analysis = json.loads(resume.analysis) if resume.analysis else {}
    return {"id": resume.id, "original_name": resume.original_name, "score": resume.score,
            "analysis": analysis, "created_at": resume.created_at.isoformat()}


@router.delete("/{resume_id}", status_code=204)
def delete_resume(resume_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.get(Resume, resume_id)
    if not resume or resume.user_id != current.id:
        raise HTTPException(404, "Resume not found")
    upload_directory = (Path(__file__).resolve().parents[2] / "uploads").resolve()
    path = Path(resume.file_path).resolve()
    if path.parent != upload_directory or not path.name.startswith(f"{current.id}_"):
        raise HTTPException(500, "A stored resume path is invalid; deletion was stopped")
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        raise HTTPException(500, "The resume file could not be removed") from exc
    db.delete(resume)
    db.commit()
