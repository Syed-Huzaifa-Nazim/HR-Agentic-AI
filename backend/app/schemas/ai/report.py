from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


class EvidenceNarrativeItem(BaseModel):
    point: str
    answer_id: str = ""
    quote: str = ""


class ReportNarrativeOutput(BaseModel):
    summary: str
    strengths: List[EvidenceNarrativeItem] = Field(default_factory=list)
    improvements: List[EvidenceNarrativeItem] = Field(default_factory=list)
    next_steps: List[str] = Field(default_factory=list)
