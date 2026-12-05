from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


def _topic_confidence(state: Dict[str, Any], claims: List[Dict[str, Any]], topic_idx: int, areas: List[Dict[str, Any]]) -> float:
    if topic_idx >= len(areas):
        return 1.0
    area = areas[topic_idx]
    linked = set(area.get("linked_claim_ids") or [])
    if not linked:
        return 0.8 if state.get("topic_turns", 0) >= 1 else 0.0
    relevant = [c for c in claims if c["claim_key"] in linked]
    if not relevant:
        return 0.75
    resolved = sum(1 for c in relevant if c["status"] in {"VERIFIED", "CONTRADICTION"})
    return resolved / len(relevant)


def decide_next_action(
    *,
    state: Dict[str, Any],
    plan: Dict[str, Any],
    claims: List[Dict[str, Any]],
    answer_quality: str,
    suggested_next: str,
    interview_budget_exhausted: bool,
    deadline: Optional[datetime],
    now: Optional[datetime] = None,
) -> Tuple[str, Dict[str, Any], Optional[str]]:
    """
    Pure Python finite-state interview controller (Section 9.6).
    Returns (directive, updated_state, target_claim_key).
    """
    current_time = now or datetime.now(timezone.utc)
    new_state = dict(state)
    areas: List[Dict[str, Any]] = plan.get("areas") or []
    turns = int(new_state.get("turns", 0)) + 1
    max_turns = int(plan.get("max_turns") or new_state.get("max_turns") or 12)
    min_turns = int(new_state.get("min_turns") or 5)
    topic_idx = int(new_state.get("topic_idx", 0))
    topic_turns = int(new_state.get("topic_turns", 0)) + 1
    followups_on_topic = int(new_state.get("followups_on_topic", 0))
    phase = new_state.get("phase", "WARMUP")

    new_state["turns"] = turns
    new_state["topic_turns"] = topic_turns

    if interview_budget_exhausted or (deadline and current_time >= deadline) or turns >= max_turns:
        new_state["phase"] = "WRAP_UP"
        return "WRAP_UP", new_state, None

    # Clarification always takes priority if a claim needs clarification (max 1 per claim)
    clarify_claim = next((c for c in claims if c.get("needs_clarification") and int(c.get("clarification_count") or 0) < 1), None)
    if clarify_claim:
        new_state["phase"] = "CLARIFY"
        return "CLARIFY", new_state, clarify_claim["claim_key"]

    if phase == "WARMUP":
        if len(areas) > 1:
            new_state["phase"] = "TOPIC"
            new_state["topic_idx"] = 1
            new_state["topic_turns"] = 0
            new_state["followups_on_topic"] = 0
            nxt_claims = areas[1].get("linked_claim_ids") or []
            return "NEXT_TOPIC", new_state, (nxt_claims[0] if nxt_claims else None)
        new_state["phase"] = "WRAP_UP"
        return "WRAP_UP", new_state, None

    if answer_quality in {"vague", "non_answer"} and followups_on_topic < 2:
        new_state["phase"] = "FOLLOW_UP"
        new_state["followups_on_topic"] = followups_on_topic + 1
        cur_claims = areas[topic_idx].get("linked_claim_ids") or [] if topic_idx < len(areas) else []
        return "FOLLOW_UP", new_state, (cur_claims[0] if cur_claims else None)

    cur_area = areas[topic_idx] if topic_idx < len(areas) else {}
    cur_max = int(cur_area.get("max_turns") or 2)
    if _topic_confidence(new_state, claims, topic_idx, areas) >= 0.7 or topic_turns >= cur_max:
        next_idx = topic_idx + 1
        if next_idx < len(areas):
            new_state["phase"] = "TOPIC"
            new_state["topic_idx"] = next_idx
            new_state["topic_turns"] = 0
            new_state["followups_on_topic"] = 0
            nxt_claims = areas[next_idx].get("linked_claim_ids") or []
            return "NEXT_TOPIC", new_state, (nxt_claims[0] if nxt_claims else None)
        # Only wrap up if we met min_turns or have no more unverified claims to probe
        unverified = [c for c in claims if c["status"] == "UNVERIFIED"]
        if turns >= min_turns or not unverified:
            new_state["phase"] = "WRAP_UP"
            return "WRAP_UP", new_state, None
        return "PROBE_CLAIM", new_state, unverified[0]["claim_key"]

    allowed = {"FOLLOW_UP", "PROBE_CLAIM", "NEXT_TOPIC", "WRAP_UP"}
    chosen = suggested_next if suggested_next in allowed else "NEXT_TOPIC"
    if chosen == "WRAP_UP" and turns < min_turns and topic_idx + 1 < len(areas):
        chosen = "NEXT_TOPIC"
    if chosen == "FOLLOW_UP" and followups_on_topic >= 2:
        chosen = "NEXT_TOPIC"

    if chosen == "NEXT_TOPIC" and topic_idx + 1 < len(areas):
        new_state["phase"] = "TOPIC"
        new_state["topic_idx"] = topic_idx + 1
        new_state["topic_turns"] = 0
        new_state["followups_on_topic"] = 0
        nxt_claims = areas[topic_idx + 1].get("linked_claim_ids") or []
        return "NEXT_TOPIC", new_state, (nxt_claims[0] if nxt_claims else None)
    if chosen == "FOLLOW_UP":
        new_state["phase"] = "FOLLOW_UP"
        new_state["followups_on_topic"] = followups_on_topic + 1
    cur_claims = cur_area.get("linked_claim_ids") or []
    return chosen, new_state, (cur_claims[0] if cur_claims else None)
