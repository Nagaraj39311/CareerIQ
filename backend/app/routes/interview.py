from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
import json
from app.database import get_db
from app.models.models import Interview, InterviewAnswer, StudentProfile, User
from app.schemas.schemas import InterviewStart, InterviewAnswerRequest
from app.core.dependencies import get_current_user
from app.agents.interview_agent import generate_questions_with_ai, evaluate_with_ai

router = APIRouter(prefix="/interview", tags=["Interviews"])


@router.post("/start")
async def start(payload: InterviewStart, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current.id))
    role = payload.target_role or (profile.target_role if profile and profile.target_role else "Software Engineer")
    generation = await generate_questions_with_ai(payload.interview_type, role, payload.difficulty)
    questions = generation["questions"]
    interview = Interview(user_id=current.id, interview_type=payload.interview_type, target_role=role,
                          difficulty=payload.difficulty, questions=json.dumps(questions), total_score=0)
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return {
        "id": interview.id,
        "questions": questions,
        "ai_generated": generation["ai_generated"],
        "generation_notice": generation["generation_notice"],
    }


@router.post("/answer")
async def answer(payload: InterviewAnswerRequest, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    interview = db.get(Interview, payload.interview_id)
    if not interview or interview.user_id != current.id:
        raise HTTPException(404, "Interview not found")
    try:
        session_questions = json.loads(interview.questions)
    except (json.JSONDecodeError, TypeError):
        session_questions = []
    if not isinstance(session_questions, list):
        session_questions = []
    submitted_question = payload.question.strip()
    if submitted_question not in {question.strip() for question in session_questions if isinstance(question, str)}:
        raise HTTPException(400, "Question does not belong to this interview")
    result = await evaluate_with_ai(payload.question, payload.answer, interview.target_role or "target role")
    existing = db.scalar(
        select(InterviewAnswer).where(
            InterviewAnswer.interview_id == interview.id,
            InterviewAnswer.question == submitted_question,
        )
    )
    if existing:
        existing.answer = payload.answer
        existing.feedback = json.dumps(result)
        existing.score = result["score"]
    else:
        db.add(InterviewAnswer(interview_id=interview.id, question=submitted_question, answer=payload.answer,
                               feedback=json.dumps(result), score=result["score"]))
    db.commit()
    return result


@router.post("/finish")
def finish(payload: dict, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    interview = db.get(Interview, payload.get("interview_id"))
    if not interview or interview.user_id != current.id:
        raise HTTPException(404, "Interview not found")
    answers = db.scalars(select(InterviewAnswer).where(InterviewAnswer.interview_id == interview.id)).all()
    score = round(sum(answer.score for answer in answers) / len(answers), 1) if answers else 0
    answer_reviews = []
    for answer_record in answers:
        try:
            answer_reviews.append(json.loads(answer_record.feedback))
        except (json.JSONDecodeError, TypeError):
            continue
    improvements = sorted({
        topic
        for review in answer_reviews
        for topic in review.get("areas_for_improvement", [])
        if isinstance(topic, str)
    })
    recommended_topics = sorted({
        topic
        for review in answer_reviews
        for topic in review.get("recommended_topics", [])
        if isinstance(topic, str)
    })
    ai_evaluations = sum(review.get("evaluation_method") in {"gemini", "openai"} for review in answer_reviews)
    report = {
        "total_score": score,
        "performance": "Strong" if score >= 75 else "Developing",
        "answers_evaluated": len(answers),
        "ai_evaluated_answers": ai_evaluations,
        "evaluation_method": "AI-assisted" if ai_evaluations else "deterministic heuristic",
        "areas_for_improvement": improvements or ["Practice concise, evidence-based answers"],
        "recommended_topics": recommended_topics or ["Role fundamentals", "Testing", "Technical communication"],
    }
    interview.report = json.dumps(report)
    interview.total_score = score
    db.commit()
    return report


@router.get("/history")
def history(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Interview).where(Interview.user_id == current.id).order_by(Interview.created_at.desc())).all()
    return [{"id": row.id, "interview_type": row.interview_type, "target_role": row.target_role,
             "difficulty": row.difficulty, "total_score": row.total_score,
             "created_at": row.created_at.isoformat()} for row in rows]
