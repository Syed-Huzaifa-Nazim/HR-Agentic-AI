from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from app.schemas.ai.turn import ALLOWED_SIGNALS
from app.utils.text_clean import jaccard_token_overlap, quote_in_text


@dataclass
class ClaimTransition:
    claim_key: str
    new_status: str
    status_reason: str
    needs_clarification: bool
    increment_clarification: bool
    effect: str
    evidence_quote: str
    signals: List[str]
    explanation: str


def apply_claim_rules(
    *,
    claim_state: Dict[str, Any],
    proposal: Dict[str, Any],
    answer_text: str,
    answer_quality: str,
) -> ClaimTransition | None:
    """Deterministic Claim Verification Engine (Section 9.5). LLM proposes; Python decides."""
    proposed = (proposal.get("proposed_status") or "NO_CHANGE").upper()
    if proposed == "NO_CHANGE":
        return None

    claim_key = claim_state["claim_key"]
    statement = claim_state["statement"]
    clarification_count = int(claim_state.get("clarification_count") or 0)

    raw_quote = (proposal.get("evidence_quote") or "").strip()
    quote_valid = quote_in_text(raw_quote, answer_text)
    signals = [s for s in (proposal.get("signals") or []) if s in ALLOWED_SIGNALS]
    distinct_signals = list(dict.fromkeys(signals))
    explanation = (proposal.get("explanation") or "").strip()[:240]

    if proposed == "VERIFIED":
        is_restatement = jaccard_token_overlap(raw_quote, statement) >= 0.8
        if (
            quote_valid
            and len(distinct_signals) >= 2
            and answer_quality not in {"vague", "non_answer"}
            and not is_restatement
        ):
            return ClaimTransition(
                claim_key=claim_key,
                new_status="VERIFIED",
                status_reason=explanation or "Supported by specific evidence and signals.",
                needs_clarification=False,
                increment_clarification=False,
                effect="supports",
                evidence_quote=raw_quote,
                signals=distinct_signals,
                explanation=explanation,
            )
        # Downgrade to WEAK
        fallback_quote = raw_quote if quote_valid else answer_text[:140].strip()
        return ClaimTransition(
            claim_key=claim_key,
            new_status="WEAK",
            status_reason="insufficient specific evidence",
            needs_clarification=False,
            increment_clarification=False,
            effect="weakens",
            evidence_quote=fallback_quote,
            signals=distinct_signals,
            explanation="Downgraded: insufficient specific evidence or missing verifiable quote.",
        )

    if proposed == "WEAK":
        if quote_valid or answer_quality in {"vague", "non_answer"}:
            eff_quote = raw_quote if quote_valid else answer_text[:140].strip()
            return ClaimTransition(
                claim_key=claim_key,
                new_status="WEAK",
                status_reason=explanation or "Answer lacked concrete depth or ownership.",
                needs_clarification=False,
                increment_clarification=False,
                effect="weakens",
                evidence_quote=eff_quote,
                signals=distinct_signals,
                explanation=explanation or "Answer lacked concrete evidence.",
            )
        return None

    if proposed == "CONTRADICTION":
        resume_quote = (proposal.get("resume_quote") or "").strip()
        # Require genuine quote in answer and genuine resume statement match
        resume_match = quote_in_text(resume_quote, statement) if resume_quote else False
        if quote_valid and resume_match and explanation and clarification_count >= 1:
            return ClaimTransition(
                claim_key=claim_key,
                new_status="CONTRADICTION",
                status_reason=explanation,
                needs_clarification=False,
                increment_clarification=False,
                effect="contradicts",
                evidence_quote=raw_quote,
                signals=distinct_signals,
                explanation=explanation,
            )
        # No prior clarification yet (or missing quote) -> keep WEAK and trigger CLARIFY turn
        eff_quote = raw_quote if quote_valid else answer_text[:140].strip()
        return ClaimTransition(
            claim_key=claim_key,
            new_status="WEAK",
            status_reason="Needs clarification — response may conflict with resume claim.",
            needs_clarification=(clarification_count == 0),
            increment_clarification=False,
            effect="weakens",
            evidence_quote=eff_quote,
            signals=distinct_signals,
            explanation=explanation or "Needs clarification before confirming inconsistency.",
        )

    return None
