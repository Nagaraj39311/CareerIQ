from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Literal, Optional


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


class ProfileUpdate(BaseModel):
    education: Optional[str] = Field(default=None, max_length=255)
    graduation_year: Optional[int] = None
    college_name: Optional[str] = Field(default=None, max_length=255)
    career_interests: Optional[str] = Field(default=None, max_length=4000)
    preferred_roles: Optional[str] = Field(default=None, max_length=1000)
    preferred_locations: Optional[str] = Field(default=None, max_length=1000)
    target_role: Optional[str] = Field(default=None, max_length=120)


class ApplicationCreate(BaseModel):
    job_id: int
    status: Literal["saved", "applied", "interview", "offer", "rejected", "withdrawn"] = "saved"
    notes: Optional[str] = Field(default=None, max_length=4000)


class ApplicationUpdate(BaseModel):
    status: Optional[Literal["saved", "applied", "interview", "offer", "rejected", "withdrawn"]] = None
    notes: Optional[str] = Field(default=None, max_length=4000)


class SkillUpdate(BaseModel):
    skills: dict[str, int]


class RoadmapGenerate(BaseModel):
    target_role: Optional[str] = None


class TaskUpdate(BaseModel):
    completed: bool


class InterviewStart(BaseModel):
    interview_type: str = Field(default="technical", max_length=50)
    target_role: Optional[str] = Field(default=None, max_length=120)
    difficulty: str = Field(default="medium", max_length=20)


class InterviewAnswerRequest(BaseModel):
    interview_id: int
    question: str = Field(min_length=1, max_length=2000)
    answer: str = Field(min_length=1, max_length=12000)


class ProjectRequest(BaseModel):
    target_role: Optional[str] = Field(default=None, max_length=120)
    experience_level: str = Field(default="entry", max_length=30)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: Optional[int] = None


class ResumeTextAnalysis(BaseModel):
    text: str = Field(min_length=1, max_length=50000)


class JobCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=20000)
    location: Optional[str] = Field(default=None, max_length=255)
    work_mode: str = Field(default="onsite", max_length=30)
    experience_level: str = Field(default="entry", max_length=50)
    required_skills: Optional[str] = Field(default=None, max_length=4000)
    application_url: Optional[str] = Field(default=None, max_length=1000)


class JobUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=20000)
    location: Optional[str] = Field(default=None, max_length=255)
    work_mode: Optional[str] = Field(default=None, max_length=30)
    experience_level: Optional[str] = Field(default=None, max_length=50)
    required_skills: Optional[str] = Field(default=None, max_length=4000)
    application_url: Optional[str] = Field(default=None, max_length=1000)
    active: Optional[bool] = None
