from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.agents.providers.base import AIResult
from app.agents.providers.router import ProviderRouter
from app.schemas.ai.report import ReportNarrativeOutput
from app.utils.text_clean import quote_in_text

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "report.v1.txt"
PROMPT_VERSION = "report.v1"

FORBIDDEN_REPORT_WORDS = re.compile(r"\b(lied|dishonest|dishonesty|fraud|fake)\b", re.I)


def compute_competency_scores(
    *,
    jd_analysis: Dict[str, Any],
    qa_pairs: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], float, str]:
    """Deterministic Python score aggregation (Section 9.4)."""
    comps = (jd_analysis or {}).get("competencies") or [
        {"name": "Technical Depth", "weight": 0.4},
        {"name": "Ownership & Impact", "weight": 0.3},
        {"name": "System Problem Solving", "weight": 0.3},
    ]

    by_comp: Dict[str, List[Dict[str, Any]]] = {}
    all_answered = [q for q in qa_pairs if q.get("answer_score") is not None]
    for qa in all_answered:
        c_name = qa.get("competency") or comps[0]["name"]
        by_comp.setdefault(c_name, []).append(qa)

    comp_rows: List[Dict[str, Any]] = []
    total_weighted = 0.0
    total_weight = 0.0
    low_evidence_count = 0

    for c in comps:
        name = c["name"]
        weight = float(c.get("weight", 0.25))
        items = by_comp.get(name, [])
        # If no direct questions matched this competency name, fall back only as empty (low evidence)
        count = len(items)
        if count == 0:
            score_100 = 0.0
            conf = "low"
        else:
            mean_4 = sum(float(x["answer_score"]) for x in items) / count
            score_100 = round(25.0 * mean_4, 2)
            conf = "high" if count >= 4 else ("medium" if count >= 2 else "low")
        if conf == "low":
            low_evidence_count += 1

        comp_rows.append({
            "competency": name,
            "score": score_100,
            "weight": round(weight, 3),
            "confidence": conf,
            "answer_ids": [str(x["answer_id"]) for x in items],
            "evidence_summary": f"Based on {count} evaluated answer(s) ({conf} evidence).",
        })
        if count > 0:
            total_weighted += weight * score_100
            total_weight += weight

    overall = round(total_weighted / total_weight, 2) if total_weight > 0 else 0.0
    if low_evidence_count >= max(2, len(comp_rows)) or overall < 55.0:
        band = "Insufficient evidence — consider a human interview"
    elif overall >= 75.0:
        band = "Recommend advancing to next round"
    else:
        band = "Recruiter review recommended"

    return comp_rows, overall, band


def generate_final_report(
    *,
    jd_analysis: Dict[str, Any],
    qa_pairs: List[Dict[str, Any]],
    claims: List[Dict[str, Any]],
    budget_limited: bool = False,
    router: Optional[ProviderRouter] = None,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], float, str, AIResult, str]:
    comp_rows, overall, band = compute_competency_scores(jd_analysis=jd_analysis, qa_pairs=qa_pairs)

    answers_by_id = {str(q["answer_id"]): q["answer_text"] for q in qa_pairs if q.get("answer_id")}
    evidence_lines = []
    for q in qa_pairs:
        if not q.get("answer_id"):
            continue
        excerpt = (q.get("answer_text") or "")[:160].replace("\n", " ")
        evidence_lines.append(f"answer_id={q['answer_id']} | score={q.get('answer_score', 0)} | quote={excerpt}")

    claim_counts = {
        "verified": sum(1 for c in claims if c["status"] == "VERIFIED"),
        "weak": sum(1 for c in claims if c["status"] == "WEAK"),
        "contradiction": sum(1 for c in claims if c["status"] == "CONTRADICTION"),
        "unverified": sum(1 for c in claims if c["status"] == "UNVERIFIED"),
    }

    system_prompt = PROMPT_PATH.read_text(encoding="utf-8")
    user_msg = (
        f"Overall Score: {overall}/100 | Band: {band}\n"
        f"Claims Summary: {claim_counts}\n"
        f"Competencies: {comp_rows}\n"
        f"Answer Evidence:\n" + "\n".join(evidence_lines[:15])
    )
    prov_router = router or ProviderRouter()
    ai_res = prov_router.run(
        task="report",
        system=system_prompt,
        messages=[{"role": "user", "content": user_msg}],
        schema=ReportNarrativeOutput,
        max_output_tokens=2000,
        temperature=0.25,
    )
    narrative = dict(ai_res.data)

    # Verify every cited answer_id and quote exists; scrub forbidden words
    def sanitize_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        clean = []
        for it in items:
            aid = str(it.get("answer_id") or "")
            quote = (it.get("quote") or "").strip()
            point = FORBIDDEN_REPORT_WORDS.sub("inconsistent", it.get("point") or "")
            if aid in answers_by_id:
                ans_txt = answers_by_id[aid]
                if not quote or not quote_in_text(quote, ans_txt):
                    quote = ans_txt[:140].strip()
                clean.append({"point": point, "answer_id": aid, "quote": quote})
            else:
                clean.append({"point": point, "answer_id": "", "quote": ""})
        return clean

    summary = FORBIDDEN_REPORT_WORDS.sub("inconsistent", narrative.get("summary") or "")
    limitations = [
        "Text-only AI screening; non-verbal cues and live coding were not assessed.",
        "Weak or inconsistent answers are observations, not a finding of bad faith; verify in a human interview.",
        "Non-native phrasing and Roman Urdu/Urdu responses are evaluated on technical content only.",
    ]
    if budget_limited:
        limitations.append("Limited evidence: interview reached token budget before all planned areas completed.")
    if any(c["confidence"] == "low" for c in comp_rows):
        limitations.append("One or more competencies have low evidence (< 2 evaluated answers).")

    report_json = {
        "overall_score": overall,
        "band": band,
        "advisory_notice": "AI-generated advisory report. A human recruiter makes all hiring decisions.",
        "summary": summary,
        "competencies": comp_rows,
        "claims": {
            **claim_counts,
            "items": [
                {
                    "id": str(c["id"]),
                    "claim_key": c["claim_key"],
                    "statement": c["statement"],
                    "status": c["status"],
                    "display_status": "Needs clarification — inconsistent with resume" if c["status"] == "CONTRADICTION" else c["status"],
                    "status_reason": c.get("status_reason") or "",
                    "evidence": c.get("evidence") or [],
                }
                for c in claims
            ],
        },
        "strengths": sanitize_items(narrative.get("strengths") or []),
        "improvements": sanitize_items(narrative.get("improvements") or []),
        "next_steps": [FORBIDDEN_REPORT_WORDS.sub("inconsistent", s) for s in (narrative.get("next_steps") or [])],
        "limitations": limitations,
        "transcript_refs": [
            {"seq": q["seq"], "question_id": str(q["question_id"]), "answer_id": str(q["answer_id"]) if q.get("answer_id") else None}
            for q in qa_pairs
        ],
    }
    return report_json, comp_rows, overall, band, ai_res, PROMPT_VERSION
