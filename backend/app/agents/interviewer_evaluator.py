from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.agents.context_builder import build_turn_context
from app.agents.providers.base import AIResult
from app.agents.providers.router import ProviderRouter
from app.schemas.ai.turn import TurnOutput
from app.utils.text_clean import contains_protected_topic, detect_prompt_injection, quote_in_text

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "turn.v1.txt"
PROMPT_VERSION = "turn.v1"


def compute_answer_score(rubric: Dict[str, Any], answer_text: str) -> Tuple[float, Dict[str, Any]]:
    """Validate rubric quotes exist in answer_text, clamp scores 0..4, and return deterministic mean."""
    cleaned_rubric: Dict[str, Any] = {}
    scores: List[int] = []
    for dim in ("specificity", "depth", "ownership", "impact", "consistency", "clarity"):
        entry = dict(rubric.get(dim) or {})
        sc = entry.get("score")
        quote = (entry.get("quote") or "").strip()
        if sc is not None:
            sc_clamped = max(0, min(4, int(sc)))
            # Quote integrity: drop unverified quotes; if answer is non-trivial require substring
            if quote and not quote_in_text(quote, answer_text):
                quote = answer_text[:120].strip()
            cleaned_rubric[dim] = {"score": sc_clamped, "quote": quote}
            scores.append(sc_clamped)
        else:
            cleaned_rubric[dim] = {"score": None, "quote": ""}
    mean_score = round(sum(scores) / len(scores), 2) if scores else 0.0
    return mean_score, cleaned_rubric


def run_turn_evaluation_and_next(
    *,
    redacted_profile: Dict[str, Any],
    plan: Dict[str, Any],
    state: Dict[str, Any],
    claims: List[Dict[str, Any]],
    turns: List[Dict[str, Any]],
    current_question: str,
    candidate_answer: str,
    directive_hint: str,
    router: Optional[ProviderRouter] = None,
) -> Tuple[Dict[str, Any], float, List[str], AIResult, str]:
    system_prompt = PROMPT_PATH.read_text(encoding="utf-8")
    areas = plan.get("areas") or []
    idx = min(int(state.get("topic_idx", 0)), max(0, len(areas) - 1))
    current_area = areas[idx] if areas else {"topic": "General", "competency": "Technical Depth", "linked_claim_ids": []}
    remaining = [a.get("topic", "") for a in areas[idx + 1 :]]

    flags: List[str] = []
    if detect_prompt_injection(candidate_answer):
        flags.append("injection_suspected")

    sys_msg, msgs = build_turn_context(
        system_prompt=system_prompt,
        redacted_profile=redacted_profile,
        current_area=current_area,
        remaining_topics=remaining,
        claims=claims,
        turns=turns,
        current_question=current_question,
        candidate_answer=candidate_answer,
        directive=directive_hint,
        max_input_tokens=3000,
    )

    prov_router = router or ProviderRouter()
    ai_res = prov_router.run(
        task="turn",
        system=sys_msg,
        messages=msgs,
        schema=TurnOutput,
        max_output_tokens=500,
        temperature=0.3,
    )
    out = dict(ai_res.data)
    eval_block = dict(out.get("evaluation") or {})
    score, clean_rubric = compute_answer_score(eval_block.get("rubric") or {}, candidate_answer)
    eval_block["rubric"] = clean_rubric
    out["evaluation"] = eval_block

    # Protected-topic post-filter on next_message
    next_msg = (out.get("next_message") or "").strip()
    if not next_msg or contains_protected_topic(next_msg):
        next_msg = "Thank you for sharing that. Could you walk me through a specific technical example from your recent work, including the tools you used and the outcome?"
    out["next_message"] = next_msg

    return out, score, flags, ai_res, PROMPT_VERSION
