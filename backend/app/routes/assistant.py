import json
import logging

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import (
    AgentExecutionLog,
    Conversation,
    ConversationMessage,
    StudentProfile,
    StudentSkill,
    Skill,
    Resume,
    User,
    Job,
)
from app.schemas.schemas import ChatRequest
from app.core.dependencies import get_current_user
from app.agents.orchestrator import route_message
from app.services.ai_provider import configured_provider, generate_career_response, AIProviderError

router = APIRouter(prefix="/agent", tags=["Career Assistant"])
logger = logging.getLogger(__name__)


@router.post("/chat")
async def chat(payload: ChatRequest, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = db.get(Conversation, payload.conversation_id) if payload.conversation_id else None
    if not conversation or conversation.user_id != current.id:
        conversation = Conversation(user_id=current.id)
        db.add(conversation)
        db.flush()
    history_records = db.scalars(
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conversation.id)
        .order_by(ConversationMessage.created_at.desc())
        .limit(8)
    ).all()
    history = list(reversed(history_records))
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == current.id))
    resume = db.scalar(select(Resume).where(Resume.user_id == current.id).order_by(Resume.created_at.desc()))
    resume_context = json.loads(resume.analysis) if resume and resume.analysis else None
    skill_names = db.execute(select(Skill.name).join(StudentSkill, StudentSkill.skill_id == Skill.id).where(StudentSkill.user_id == current.id)).scalars().all()
    jobs = db.scalars(select(Job).where(Job.active == True).order_by(Job.last_verified.desc()).limit(20)).all()
    context = {"target_role": profile.target_role if profile and profile.target_role else "Software Engineer",
               "skills": list(skill_names), "resume": resume_context,
               "jobs": [
                   {
                       "title": job.title,
                       "company": job.company.name if job.company else "Independent",
                       "required_skills": job.required_skills,
                   }
                   for job in jobs
               ]}
    intent, response = route_message(payload.message, context)
    prompt = (
        f"Student message: {payload.message}\n"
        f"Detected intent: {intent}\n"
        f"Target role: {context['target_role']}\n"
        f"Known skills: {', '.join(context['skills']) or 'none recorded'}\n"
        f"Resume context: {json.dumps(resume_context or {})}\n"
        f"Recent conversation: {json.dumps([{'role': item.role, 'content': item.content} for item in history])}\n"
        f"Deterministic career guidance: {response}\n"
        "Respond with concise, personalized, actionable advice. Do not invent qualifications."
    )
    provider = configured_provider()
    provider_status = "deterministic"
    provider_notice = None
    try:
        response = await generate_career_response(prompt, response)
        if provider:
            provider_status = provider
        else:
            provider_notice = "AI provider is not configured; deterministic career guidance was used."
    except AIProviderError as error:
        logger.warning("Career assistant provider failed for user %s: %s", current.id, error)
        provider_status = "unavailable"
        provider_notice = "AI provider was unavailable; deterministic career guidance was used."
    db.add(ConversationMessage(conversation_id=conversation.id, role="user", content=payload.message))
    db.add(ConversationMessage(conversation_id=conversation.id, role="assistant", content=response))
    db.add(
        AgentExecutionLog(
            user_id=current.id,
            agent_name=f"{intent}_agent",
            intent=intent,
            status=provider_status,
            details=provider_notice,
        )
    )
    db.commit()
    return {
        "conversation_id": conversation.id,
        "intent": intent,
        "response": response,
        "provider_status": provider_status,
        "provider_notice": provider_notice,
    }


@router.get("/conversations")
def conversations(current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Conversation).where(Conversation.user_id == current.id).order_by(Conversation.created_at.desc())).all()
    return [{"id": row.id, "title": row.title, "created_at": row.created_at.isoformat()} for row in rows]


@router.get("/conversations/{conversation_id}")
def conversation_detail(conversation_id: int, current: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation = db.get(Conversation, conversation_id)
    if not conversation or conversation.user_id != current.id:
        return []
    messages = db.scalars(select(ConversationMessage).where(ConversationMessage.conversation_id == conversation_id).order_by(ConversationMessage.created_at)).all()
    return [{"role": message.role, "content": message.content, "created_at": message.created_at.isoformat()} for message in messages]
