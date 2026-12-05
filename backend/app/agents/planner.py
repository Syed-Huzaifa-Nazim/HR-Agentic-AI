from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.agents.providers.base import AIResult
from app.agents.providers.router import ProviderRouter
from app.schemas.ai.plan import InterviewPlanOutput
from app.utils.text_clean import contains_protected_topic

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "planner.v1.txt"
PROMPT_VERSION = "planner.v1"


def generate_interview_plan(
    *,
    redacted_profile: Dict[str, Any],
    jd_analysis: Dict[str, Any],
    gap_map: Dict[str, Any],
    config: Dict[str, Any],
    router: Optional[ProviderRouter] = None,
) -> Tuple[Dict[str, Any], AIResult, str]:
    system_prompt = PROMPT_PATH.read_text(encoding="utf-8")
    prov_router = router or ProviderRouter()

    claims = redacted_profile.get("claims") or []
    claims_compact = "\n".join(
        f"{c['id']}|{c['category']}|imp={c['importance']}|{c['statement']}" for c in claims[:12]
    )
    gaps_compact = ", ".join(g["skill"] for g in (gap_map.get("gaps") or [])[:5]) or "None"
    comps_compact = ", ".join(c["name"] for c in (jd_analysis.get("competencies") or []))

    user_msg = (
        f"Config: difficulty={config.get('difficulty','mid')}, num_questions={config.get('num_questions',8)}, "
        f"type_mix={config.get('type_mix','mixed')}, language={config.get('language','en')}\n"
        f"Competencies: {comps_compact}\n"
        f"Top JD Gaps: {gaps_compact}\n"
        f"Claims:\n{claims_compact}\n"
    )
    ai_res = prov_router.run(
        task="plan",
        system=system_prompt,
        messages=[{"role": "user", "content": user_msg}],
        schema=InterviewPlanOutput,
        max_output_tokens=1200,
        temperature=0.3,
    )
    plan = _enforce_plan_constraints(dict(ai_res.data), claims, gap_map, jd_analysis, config)
    return plan, ai_res, PROMPT_VERSION


def _enforce_plan_constraints(
    plan: Dict[str, Any],
    claims: List[Dict[str, Any]],
    gap_map: Dict[str, Any],
    jd_analysis: Dict[str, Any],
    config: Dict[str, Any],
) -> Dict[str, Any]:
    areas: List[Dict[str, Any]] = []
    competencies = [c["name"] for c in (jd_analysis.get("competencies") or [])] or ["Technical Depth"]

    for raw in plan.get("areas") or []:
        # Scrub any protected-topic seeds
        seeds = [s for s in (raw.get("question_seeds") or []) if not contains_protected_topic(s)]
        if not seeds:
            seeds = [f"Tell me about your hands-on experience with {raw.get('topic', 'this area')}."]
        area = {
            "topic": raw.get("topic") or "Technical Deep Dive",
            "competency": raw.get("competency") if raw.get("competency") in competencies else competencies[0],
            "linked_claim_ids": list(raw.get("linked_claim_ids") or []),
            "question_type": raw.get("question_type") or "technical",
            "question_seeds": seeds[:2],
            "min_turns": max(1, int(raw.get("min_turns") or 1)),
            "max_turns": max(1, min(3, int(raw.get("max_turns") or 2))),
            "rationale": raw.get("rationale") or "",
        }
        areas.append(area)

    # Ensure warm-up is first
    warmups = [a for a in areas if a["question_type"] == "warmup"]
    non_warmups = [a for a in areas if a["question_type"] != "warmup"]
    if not warmups:
        warmups = [{
            "topic": "Background Warm-Up",
            "competency": competencies[-1],
            "linked_claim_ids": [],
            "question_type": "warmup",
            "question_seeds": ["Could you share a brief overview of your most recent work and key focus areas?"],
            "min_turns": 1,
            "max_turns": 1,
            "rationale": "Establish context",
        }]
    areas = [warmups[0], *non_warmups]

    # Ensure top-3 claims by importance are covered
    top_claim_ids = [c["id"] for c in sorted(claims, key=lambda x: x.get("importance", 3), reverse=True)[:3]]
    covered = {cid for a in areas for cid in a["linked_claim_ids"]}
    missing_top = [cid for cid in top_claim_ids if cid not in covered]
    if missing_top:
        if len(areas) > 1:
            areas[1]["linked_claim_ids"] = list(dict.fromkeys([*areas[1]["linked_claim_ids"], *missing_top]))
        else:
            areas.append({
                "topic": "Key Claim Verification",
                "competency": competencies[0],
                "linked_claim_ids": missing_top,
                "question_type": "project",
                "question_seeds": ["Walk me through the concrete steps, tools, and outcomes you personally owned."],
                "min_turns": 1,
                "max_turns": 3,
                "rationale": "Cover top unverified resume claims",
            })

    # Ensure biggest JD gap is covered
    gaps = gap_map.get("gaps") or []
    if gaps:
        top_gap = gaps[0]["skill"]
        if not any(top_gap.lower() in (a["topic"] + " " + a["rationale"]).lower() for a in areas):
            areas.append({
                "topic": f"Role Requirement: {top_gap}",
                "competency": competencies[0],
                "linked_claim_ids": [],
                "question_type": "technical" if config.get("type_mix") != "behavioral" else "situational",
                "question_seeds": [f"How have you worked with or prepared to work with {top_gap} in production?"],
                "min_turns": 1,
                "max_turns": 2,
                "rationale": f"Cover JD requirement gap: {top_gap}",
            })

    # Enforce 4..8 assessment areas
    while len(areas) < 4:
        comp = competencies[len(areas) % len(competencies)]
        areas.append({
            "topic": f"{comp} Assessment",
            "competency": comp,
            "linked_claim_ids": [],
            "question_type": "technical" if config.get("type_mix") == "technical" else "behavioral",
            "question_seeds": [f"Describe a challenging situation demonstrating your {comp}."],
            "min_turns": 1,
            "max_turns": 2,
            "rationale": "Ensure minimum 4 assessment areas",
        })
    areas = areas[:8]

    num_questions = int(config.get("num_questions") or 8)
    max_turns_cap = num_questions + 4
    opening = (plan.get("opening_message") or "").strip()
    if not opening or contains_protected_topic(opening):
        opening = "Welcome! Thanks for joining this AI-assisted screening interview. To start, could you briefly tell me about your most recent role and the systems or projects you focused on?"

    return {
        "areas": areas,
        "opening_message": opening,
        "max_turns": max_turns_cap,
    }
