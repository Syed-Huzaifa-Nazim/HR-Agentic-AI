from __future__ import annotations

from typing import List, Literal

from pydantic import BaseModel, Field


class PlanArea(BaseModel):
    topic: str
    competency: str
    linked_claim_ids: List[str] = Field(default_factory=list)
    question_type: Literal["warmup", "behavioral", "technical", "situational", "project", "closing"] = "technical"
    question_seeds: List[str] = Field(default_factory=list)
    min_turns: int = Field(default=1, ge=1, le=3)
    max_turns: int = Field(default=2, ge=1, le=4)
    rationale: str = ""


class InterviewPlanOutput(BaseModel):
    areas: List[PlanArea] = Field(default_factory=list)
    opening_message: str = ""
