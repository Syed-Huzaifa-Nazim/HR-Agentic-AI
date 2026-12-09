from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field


# --- Auth & Membership ---
class CompleteRegistrationRequest(BaseModel):
    """Either create a new company (company_name) or join one via a pending invite (invite_company_id)."""

    company_name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    invite_company_id: Optional[str] = Field(default=None, max_length=64)


class DevLoginRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(default="Demo Recruiter", min_length=1, max_length=120)
    platform_role: Literal["user", "platform_admin"] = "user"


class TeamInviteRequest(BaseModel):
    email: EmailStr
    role: Literal["hr_manager", "recruiter"] = "recruiter"


class TeamMemberUpdateRequest(BaseModel):
    role: Optional[Literal["owner", "hr_manager", "recruiter"]] = None
    status: Optional[Literal["active", "disabled"]] = None


class CompanyUpdateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)


# --- Jobs ---
class JobCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=120)
    description: str = Field(..., min_length=50, max_length=6000)
    required_skills: List[str] = Field(default_factory=list, max_length=30)
    difficulty: Literal["junior", "mid", "senior"] = "mid"


class JobUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=120)
    description: Optional[str] = Field(default=None, min_length=50, max_length=6000)
    required_skills: Optional[List[str]] = Field(default=None, max_length=30)
    difficulty: Optional[Literal["junior", "mid", "senior"]] = None
    status: Optional[Literal["open", "archived"]] = None


# --- Candidates ---
class CandidateCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=40)


class CandidateUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=40)
    status: Optional[str] = Field(default=None, max_length=32)


# --- Interviews ---
class InterviewConfig(BaseModel):
    duration_min: int = Field(default=15, ge=10, le=30)
    num_questions: int = Field(default=8, ge=5, le=12)
    difficulty: Literal["junior", "mid", "senior"] = "mid"
    language: Literal["en", "roman_urdu", "urdu"] = "en"
    type_mix: Literal["mixed", "technical", "behavioral"] = "mixed"
    link_expiry_days: int = Field(default=7, ge=1, le=14)


class InterviewCreateRequest(BaseModel):
    candidate_id: str
    resume_id: str
    job_id: str
    config: InterviewConfig = Field(default_factory=InterviewConfig)


class InterviewLinkRequest(BaseModel):
    expiry_days: Optional[int] = Field(default=None, ge=1, le=14)


class RecruiterDecisionRequest(BaseModel):
    recruiter_decision: Literal["advance", "hold", "decline"]
    recruiter_notes: Optional[str] = Field(default=None, max_length=4000)


class CompareInterviewsRequest(BaseModel):
    interview_ids: List[str] = Field(..., min_length=2, max_length=4)


# --- Candidate Portal ---
class ConsentRequest(BaseModel):
    accepted: bool


class PortalAnswerRequest(BaseModel):
    question_id: str
    answer: str = Field(..., min_length=1, max_length=2000)
    client_message_id: str = Field(..., min_length=1, max_length=128)


class PortalEndRequest(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=500)


class DeletionRequestBody(BaseModel):
    message: Optional[str] = Field(default=None, max_length=1000)


# --- Admin ---
class StatusUpdateRequest(BaseModel):
    status: Literal["active", "suspended"]
    reason: str = Field(..., min_length=3, max_length=500)


class PlatformSettingsUpdateRequest(BaseModel):
    ai_enabled: Optional[bool] = None
    global_daily_token_cap: Optional[int] = Field(default=None, ge=10000, le=10000000)
    default_interview_token_budget: Optional[int] = Field(default=None, ge=10000, le=500000)
    registration_open: Optional[bool] = None
