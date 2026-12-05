from __future__ import annotations

from typing import List, Literal

from pydantic import BaseModel, Field


class CompetencyWeight(BaseModel):
    name: str
    weight: float = Field(default=0.25, ge=0.05, le=1.0)
    description: str = ""


class JDAnalysisOutput(BaseModel):
    required_skills: List[str] = Field(default_factory=list)
    nice_to_have: List[str] = Field(default_factory=list)
    competencies: List[CompetencyWeight] = Field(default_factory=list)
    experience_level: Literal["junior", "mid", "senior"] = "mid"
    summary: str = ""
