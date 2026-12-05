from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class SkillEntry(BaseModel):
    name: str
    evidence_refs: List[str] = Field(default_factory=list)
    self_rated: Optional[str] = None


class ExperienceEntry(BaseModel):
    id: str = "exp:1"
    title: str = ""
    company: str = ""
    start: str = ""
    end: str = ""
    summary: str = ""
    achievements: List[str] = Field(default_factory=list)


class ProjectEntry(BaseModel):
    id: str = "proj:1"
    name: str = ""
    role: str = ""
    tech: List[str] = Field(default_factory=list)
    summary: str = ""
    outcomes: List[str] = Field(default_factory=list)


class EducationEntry(BaseModel):
    degree: str = ""
    field: str = ""
    institution: str = ""
    year: str = ""


class ClaimEntry(BaseModel):
    id: str = "c1"
    statement: str
    category: Literal["skill", "role", "metric", "leadership", "tool"] = "skill"
    importance: int = Field(default=3, ge=1, le=5)
    source_ref: str = "exp:1"
    why_verify: str = ""


class GapFlag(BaseModel):
    type: Literal["employment_gap", "missing_jd_skill", "vague_role"] = "vague_role"
    detail: str = ""


class CandidateProfileExtraction(BaseModel):
    headline: Optional[str] = None
    total_years_experience: Optional[float] = None
    skills: List[SkillEntry] = Field(default_factory=list)
    experience: List[ExperienceEntry] = Field(default_factory=list)
    projects: List[ProjectEntry] = Field(default_factory=list)
    education: List[EducationEntry] = Field(default_factory=list)
    claims: List[ClaimEntry] = Field(default_factory=list)
    gaps_flags: List[GapFlag] = Field(default_factory=list)
    pii_entities: List[str] = Field(default_factory=list)
