from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field

ALLOWED_SIGNALS = {
    "concrete_numbers",
    "named_tools",
    "own_role_stated",
    "tradeoff_discussed",
    "outcome_described",
}


class RubricDimension(BaseModel):
    score: Optional[int] = Field(default=None, ge=0, le=4)
    quote: str = ""


class RubricMap(BaseModel):
    specificity: RubricDimension = Field(default_factory=RubricDimension)
    depth: RubricDimension = Field(default_factory=RubricDimension)
    ownership: RubricDimension = Field(default_factory=RubricDimension)
    impact: RubricDimension = Field(default_factory=RubricDimension)
    consistency: RubricDimension = Field(default_factory=RubricDimension)
    clarity: RubricDimension = Field(default_factory=RubricDimension)


class TurnEvaluation(BaseModel):
    answer_quality: Literal["strong", "adequate", "vague", "off_topic", "non_answer"] = "adequate"
    rubric: RubricMap = Field(default_factory=RubricMap)
    note: str = Field(default="", max_length=250)


class ClaimUpdateProposal(BaseModel):
    claim_id: str
    proposed_status: Literal["VERIFIED", "WEAK", "CONTRADICTION", "NO_CHANGE"] = "NO_CHANGE"
    signals: List[str] = Field(default_factory=list)
    evidence_quote: str = ""
    resume_quote: str = ""
    explanation: str = ""


class TurnOutput(BaseModel):
    evaluation: TurnEvaluation
    claim_updates: List[ClaimUpdateProposal] = Field(default_factory=list)
    suggested_next: Literal["FOLLOW_UP", "PROBE_CLAIM", "NEXT_TOPIC", "WRAP_UP"] = "NEXT_TOPIC"
    next_message: str
