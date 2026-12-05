from __future__ import annotations

import hashlib
import uuid
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.jd_agent import analyze_job_description, compute_gap_map
from app.core.errors import AIUnavailableError, NotFoundError
from app.models.core import JobPosition
from app.services.token_usage_manager import check_budgets, estimate_call_tokens, log_token_usage


def compute_jd_hash(title: str, description: str, required_skills: list, difficulty: str) -> str:
    payload = f"{title}|{difficulty}|{','.join(sorted(required_skills))}|{description}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def ensure_jd_analysis(
    db: Session,
    *,
    company_id: uuid.UUID,
    user_id: Optional[uuid.UUID],
    job_id: uuid.UUID,
) -> Dict[str, Any]:
    job = db.scalar(select(JobPosition).where(JobPosition.id == job_id, JobPosition.company_id == company_id))
    if not job:
        raise NotFoundError("Job position not found")

    cur_hash = compute_jd_hash(job.title, job.description, job.required_skills or [], job.difficulty)
    if job.jd_analysis is not None and job.jd_hash == cur_hash:
        return job.jd_analysis  # Hash cache hit: 0 LLM tokens!

    est = estimate_call_tokens("jd", job.description)
    check_budgets(db, company_id=company_id, user_id=user_id, needed_tokens=est)

    try:
        analysis, ai_res, _ = analyze_job_description(
            title=job.title,
            description=job.description,
            required_skills=job.required_skills or [],
            difficulty=job.difficulty,
        )
    except AIUnavailableError as exc:
        log_token_usage(
            db,
            company_id=company_id,
            user_id=user_id,
            interview_id=None,
            operation="jd_analysis",
            provider="router",
            model="",
            input_tokens=0,
            output_tokens=0,
            estimated=True,
            latency_ms=0,
            success=False,
            error_code=exc.code,
        )
        db.commit()
        raise

    job.jd_analysis = analysis
    job.jd_hash = cur_hash
    log_token_usage(
        db,
        company_id=company_id,
        user_id=user_id,
        interview_id=None,
        operation="jd_analysis",
        provider=ai_res.provider,
        model=ai_res.model,
        input_tokens=ai_res.input_tokens or est,
        output_tokens=ai_res.output_tokens or 300,
        estimated=ai_res.estimated,
        latency_ms=ai_res.latency_ms,
        success=True,
    )
    db.commit()
    return analysis


def build_candidate_gap_map(jd_analysis: Dict[str, Any], redacted_profile: Dict[str, Any]) -> Dict[str, Any]:
    return compute_gap_map(jd_analysis, redacted_profile)
