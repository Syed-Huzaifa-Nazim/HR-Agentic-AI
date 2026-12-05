from __future__ import annotations

import copy
import re
from typing import Any, Dict, List, Optional

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)?\d{3,4}[\s.-]?\d{3,4}")
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.I)
PRONOUN_RE = re.compile(r"\b(he|him|his|she|her|hers)\b", re.I)


def _scrub_text(text: str, entities: List[str]) -> str:
    if not text:
        return ""
    out = EMAIL_RE.sub("[email]", text)
    out = URL_RE.sub("[link]", out)
    out = PHONE_RE.sub("[phone]", out)
    for ent in sorted(set(e.strip() for e in entities if e and len(e.strip()) >= 3), key=len, reverse=True):
        out = re.sub(re.escape(ent), "[REDACTED]", out, flags=re.I)
    out = PRONOUN_RE.sub("they", out)
    return out


def build_redacted_profile(profile_json: Dict[str, Any], candidate_pii: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Produce a bias-minimized view for AI evaluation (excludes name, contact, gender, age, institution, employer)."""
    prof = copy.deepcopy(profile_json)
    entities: List[str] = list(prof.get("pii_entities") or [])
    if candidate_pii:
        for k in ("full_name", "email", "phone"):
            val = candidate_pii.get(k)
            if val:
                entities.append(val)
                if k == "full_name":
                    entities.extend([p for p in val.split() if len(p) >= 3])

    company_map: Dict[str, str] = {}
    masked_exp = []
    for idx, exp in enumerate(prof.get("experience") or []):
        orig_comp = (exp.get("company") or "").strip()
        if orig_comp:
            entities.append(orig_comp)
            if orig_comp not in company_map:
                label = chr(ord("A") + (len(company_map) % 26))
                company_map[orig_comp] = f"Company {label}"
        masked_exp.append({
            "id": exp.get("id", f"exp:{idx + 1}"),
            "title": _scrub_text(exp.get("title", ""), entities),
            "company": company_map.get(orig_comp, f"Company {chr(ord('A') + (idx % 26))}"),
            "start": exp.get("start", ""),
            "end": exp.get("end", ""),
            "summary": _scrub_text(exp.get("summary", ""), entities),
            "achievements": [_scrub_text(a, entities) for a in (exp.get("achievements") or [])],
        })

    masked_edu = []
    for edu in prof.get("education") or []:
        inst = (edu.get("institution") or "").strip()
        if inst:
            entities.append(inst)
        masked_edu.append({
            "degree": edu.get("degree", ""),
            "field": edu.get("field", ""),
            "year": edu.get("year", ""),
        })

    masked_projects = []
    for proj in prof.get("projects") or []:
        masked_projects.append({
            "id": proj.get("id", "proj:1"),
            "name": _scrub_text(proj.get("name", ""), entities),
            "role": _scrub_text(proj.get("role", ""), entities),
            "tech": proj.get("tech") or [],
            "summary": _scrub_text(proj.get("summary", ""), entities),
            "outcomes": [_scrub_text(o, entities) for o in (proj.get("outcomes") or [])],
        })

    masked_claims = []
    for cl in prof.get("claims") or []:
        masked_claims.append({
            "id": cl.get("id"),
            "statement": _scrub_text(cl.get("statement", ""), entities),
            "category": cl.get("category"),
            "importance": cl.get("importance"),
            "source_ref": cl.get("source_ref"),
            "why_verify": _scrub_text(cl.get("why_verify", ""), entities),
        })

    return {
        "headline": _scrub_text(prof.get("headline") or "", entities),
        "total_years_experience": prof.get("total_years_experience", 0.0),
        "skills": prof.get("skills") or [],
        "experience": masked_exp,
        "projects": masked_projects,
        "education": masked_edu,
        "claims": masked_claims,
        "gaps_flags": prof.get("gaps_flags") or [],
    }
