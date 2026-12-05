from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.agents.providers.base import AIResult
from app.agents.providers.router import ProviderRouter
from app.agents.redactor import build_redacted_profile
from app.schemas.ai.profile import CandidateProfileExtraction

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "extractor.v1.txt"
PROMPT_VERSION = "extractor.v1"

SKILL_ALIASES = {
    "py": "python",
    "python3": "python",
    "js": "javascript",
    "ts": "typescript",
    "postgres": "postgresql",
    "k8s": "kubernetes",
    "aws ecs": "aws ecs",
    "reactjs": "react",
    "node": "node.js",
    "nodejs": "node.js",
}


def _parse_ym(val: str) -> Optional[int]:
    """Convert YYYY-MM or YYYY or 'present' into total months."""
    v = (val or "").strip().lower()
    if not v:
        return None
    if v in {"present", "current", "now"}:
        now = datetime.now(timezone.utc)
        return now.year * 12 + now.month
    m = re.match(r"^(\d{4})(?:[-/](\d{1,2}))?", v)
    if not m:
        return None
    y = int(m.group(1))
    mo = int(m.group(2)) if m.group(2) else 1
    mo = min(12, max(1, mo))
    return y * 12 + mo


def compute_experience_and_gaps(experience: List[Dict[str, Any]]) -> Tuple[float, List[Dict[str, str]]]:
    intervals: List[Tuple[int, int]] = []
    for exp in experience:
        s = _parse_ym(exp.get("start", ""))
        e = _parse_ym(exp.get("end", ""))
        if s is not None and e is not None and e >= s:
            intervals.append((s, e))
    if not intervals:
        return 0.0, []

    intervals.sort()
    merged: List[Tuple[int, int]] = [intervals[0]]
    gaps: List[Dict[str, str]] = []
    for s, e in intervals[1:]:
        prev_s, prev_e = merged[-1]
        if s <= prev_e:
            merged[-1] = (prev_s, max(prev_e, e))
        else:
            gap_months = s - prev_e
            if gap_months >= 6:
                gaps.append({
                    "type": "employment_gap",
                    "detail": f"Detected {gap_months}-month gap between roles",
                })
            merged.append((s, e))

    total_months = sum((e - s + 1) for s, e in merged)
    return round(total_months / 12.0, 1), gaps


def extract_candidate_profile(
    *,
    clean_resume_text: str,
    candidate_pii: Optional[Dict[str, str]] = None,
    router: Optional[ProviderRouter] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any], AIResult, str]:
    """Run one-time extraction, deterministic Python post-processing, and redaction."""
    system_prompt = PROMPT_PATH.read_text(encoding="utf-8")
    prov_router = router or ProviderRouter()
    ai_res = prov_router.run(
        task="extraction",
        system=system_prompt,
        messages=[{"role": "user", "content": f"<resume_text>\n{clean_resume_text}\n</resume_text>"}],
        schema=CandidateProfileExtraction,
        max_output_tokens=1800,
        temperature=0.2,
    )

    profile = dict(ai_res.data)
    # Normalize skill names
    norm_skills = []
    seen_skills = set()
    for sk in profile.get("skills") or []:
        raw_name = (sk.get("name") or "").strip()
        norm = SKILL_ALIASES.get(raw_name.lower(), raw_name.lower())
        if norm and norm not in seen_skills:
            seen_skills.add(norm)
            norm_skills.append({
                "name": raw_name,
                "normalized": norm,
                "evidence_refs": sk.get("evidence_refs") or [],
                "self_rated": sk.get("self_rated"),
            })
    profile["skills"] = norm_skills

    # Deterministic years of experience + gap flags
    years_exp, gap_flags = compute_experience_and_gaps(profile.get("experience") or [])
    profile["total_years_experience"] = years_exp
    existing_gaps = list(profile.get("gaps_flags") or [])
    existing_gaps.extend(gap_flags)
    profile["gaps_flags"] = existing_gaps

    # Cap claims at 15 ranked by importance and assign canonical IDs c1..cN
    raw_claims = sorted(
        profile.get("claims") or [],
        key=lambda c: int(c.get("importance") or 3),
        reverse=True,
    )[:15]
    claims = []
    for idx, cl in enumerate(raw_claims, start=1):
        claims.append({
            "id": f"c{idx}",
            "statement": (cl.get("statement") or "").strip(),
            "category": cl.get("category") or "skill",
            "importance": max(1, min(5, int(cl.get("importance") or 3))),
            "source_ref": cl.get("source_ref") or "exp:1",
            "why_verify": cl.get("why_verify") or "",
        })
    profile["claims"] = claims

    redacted = build_redacted_profile(profile, candidate_pii=candidate_pii)
    return profile, redacted, ai_res, PROMPT_VERSION
