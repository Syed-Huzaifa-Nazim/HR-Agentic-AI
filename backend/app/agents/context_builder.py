from __future__ import annotations

from typing import Any, Dict, List, Tuple

from app.agents.providers.base import Msg
from app.utils.tokenizers import count_tokens, truncate_middle, truncate_to_tokens


def build_rolling_summary(turns: List[Dict[str, Any]], max_tokens: int = 300) -> str:
    """Zero-token deterministic rolling summary built from older turns' eval_note fields."""
    if len(turns) <= 2:
        return ""
    older = turns[:-2]
    lines = [
        f"Q{t.get('seq', idx + 1)} [{t.get('topic', 'general')}] {t.get('note', '')}"
        for idx, t in enumerate(older)
        if t.get("note")
    ]
    return truncate_to_tokens("\n".join(lines), max_tokens)


def build_turn_context(
    *,
    system_prompt: str,
    redacted_profile: Dict[str, Any],
    current_area: Dict[str, Any],
    remaining_topics: List[str],
    claims: List[Dict[str, Any]],
    turns: List[Dict[str, Any]],
    current_question: str,
    candidate_answer: str,
    directive: str,
    max_input_tokens: int = 3000,
) -> Tuple[str, List[Msg]]:
    """Assemble compact turn context (approx <= 2,200 tokens, hard capped at 3,000) with priority trimming."""
    # Profile slice (relevant experience/projects/skills)
    profile_slice = (
        f"YearsExp: {redacted_profile.get('total_years_experience', 0)} | "
        f"Skills: {', '.join(s.get('name', '') for s in (redacted_profile.get('skills') or [])[:12])}"
    )
    if redacted_profile.get("experience"):
        exp0 = redacted_profile["experience"][0]
        profile_slice += f"\nRecent Role: {exp0.get('title','')} ({exp0.get('start','')}-{exp0.get('end','')}) - {exp0.get('summary','')[:180]}"
    profile_slice = truncate_to_tokens(profile_slice, 450)

    plan_slice = truncate_to_tokens(
        f"Topic: {current_area.get('topic','')} ({current_area.get('competency','')}) | Remaining: {', '.join(remaining_topics[:4])}",
        150,
    )

    # Compact claim map lines (active + top priority)
    linked = set(current_area.get("linked_claim_ids") or [])
    prioritized_claims = sorted(
        claims,
        key=lambda c: (0 if c["claim_key"] in linked else 1, -int(c.get("importance", 3))),
    )
    claim_lines = [
        f"{c['claim_key']}|{c['status']}|{c['statement'][:90]}|clarified:{c.get('clarification_count',0)}"
        for c in prioritized_claims[:6]
    ]
    claim_block = truncate_to_tokens("\n".join(claim_lines), 250)

    summary_block = build_rolling_summary(turns, max_tokens=300)
    last_turns = turns[-2:]
    recent_block = "\n".join(
        f"Q: {t.get('question','')[:180]}\nA: {t.get('answer','')[:240]}" for t in last_turns
    )
    recent_block = truncate_to_tokens(recent_block, 500)

    safe_answer = truncate_middle(candidate_answer, 600)

    def compose(p_slice: str, c_block: str, s_block: str, r_block: str, ans: str) -> str:
        parts = [f"DIRECTIVE: {directive}", f"PLAN: {plan_slice}"]
        if p_slice:
            parts.append(f"PROFILE_SLICE:\n{p_slice}")
        if c_block:
            parts.append(f"CLAIMS:\n{c_block}")
        if s_block:
            parts.append(f"SUMMARY:\n{s_block}")
        if r_block:
            parts.append(f"RECENT_TURNS:\n{r_block}")
        parts.append(f"CURRENT_QUESTION: {current_question}")
        parts.append(f"<candidate_answer>\n{ans}\n</candidate_answer>")
        return "\n\n".join(parts)

    user_content = compose(profile_slice, claim_block, summary_block, recent_block, safe_answer)
    # Priority trimming if total exceeds max_input_tokens
    if count_tokens(system_prompt + "\n" + user_content) > max_input_tokens:
        recent_block = ""
        user_content = compose(profile_slice, claim_block, summary_block, recent_block, safe_answer)
    if count_tokens(system_prompt + "\n" + user_content) > max_input_tokens:
        profile_slice = ""
        user_content = compose(profile_slice, claim_block, summary_block, recent_block, safe_answer)
    if count_tokens(system_prompt + "\n" + user_content) > max_input_tokens:
        claim_block = "\n".join(claim_lines[:2])
        user_content = compose(profile_slice, claim_block, summary_block, recent_block, safe_answer)
    if count_tokens(system_prompt + "\n" + user_content) > max_input_tokens:
        summary_block = ""
        user_content = compose(profile_slice, claim_block, summary_block, recent_block, safe_answer)
    if count_tokens(system_prompt + "\n" + user_content) > max_input_tokens:
        safe_answer = truncate_middle(safe_answer, 350)
        user_content = compose(profile_slice, claim_block, summary_block, recent_block, safe_answer)

    return system_prompt, [{"role": "user", "content": user_content}]
