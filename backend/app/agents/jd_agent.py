from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.agents.providers.base import AIResult
from app.agents.providers.router import ProviderRouter
from app.schemas.ai.jd import JDAnalysisOutput

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "jd.v1.txt"
PROMPT_VERSION = "jd.v1"


def analyze_job_description(
    *,
    title: str,
    description: str,
    required_skills: List[str],
    difficulty: str,
    router: Optional[ProviderRouter] = None,
) -> Tuple[Dict[str, Any], AIResult, str]:
    system_prompt = PROMPT_PATH.read_text(encoding="utf-8")
    prov_router = router or ProviderRouter()
    user_msg = (
        f"Title: {title}\n"
        f"Difficulty: {difficulty}\n"
        f"Recruiter Required Skills: {', '.join(required_skills)}\n"
        f"<job_description>\n{description}\n</job_description>"
    )
    ai_res = prov_router.run(
        task="jd",
        system=system_prompt,
        messages=[{"role": "user", "content": user_msg}],
        schema=JDAnalysisOutput,
        max_output_tokens=900,
        temperature=0.2,
    )
    analysis = dict(ai_res.data)
    # Merge explicit recruiter skills
    merged_req = list(dict.fromkeys([*required_skills, *(analysis.get("required_skills") or [])]))
    analysis["required_skills"] = merged_req

    # Normalize competency weights to sum exactly 1.0
    comps = list(analysis.get("competencies") or [])
    if not comps:
        comps = [
            {"name": "Technical Depth", "weight": 0.4, "description": "Core stack mastery"},
            {"name": "Ownership & Impact", "weight": 0.3, "description": "Execution and measurable results"},
            {"name": "Problem Solving", "weight": 0.3, "description": "Trade-offs and system reasoning"},
        ]
    total_w = sum(max(0.01, float(c.get("weight", 0.25))) for c in comps)
    for c in comps:
        c["weight"] = round(max(0.01, float(c.get("weight", 0.25))) / total_w, 3)
    # Adjust rounding drift on first item
    drift = round(1.0 - sum(c["weight"] for c in comps), 3)
    comps[0]["weight"] = round(comps[0]["weight"] + drift, 3)
    analysis["competencies"] = comps

    return analysis, ai_res, PROMPT_VERSION


def compute_gap_map(jd_analysis: Dict[str, Any], redacted_profile: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministically compare JD requirements against candidate skills & evidence."""
    req_skills = jd_analysis.get("required_skills") or []
    prof_skills = {
        (s.get("normalized") or s.get("name") or "").lower(): s
        for s in (redacted_profile.get("skills") or [])
    }
    matches: List[str] = []
    gaps: List[Dict[str, str]] = []
    for sk in req_skills:
        key = sk.strip().lower()
        entry = prof_skills.get(key)
        if entry and (entry.get("evidence_refs") or []):
            matches.append(sk)
        elif entry:
            gaps.append({"skill": sk, "reason": "listed_without_project_evidence"})
        else:
            gaps.append({"skill": sk, "reason": "missing_from_resume"})
    return {"matches": matches, "gaps": gaps}
