from __future__ import annotations

import uuid
from typing import Any, Dict, List

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.agents.reporter import generate_final_report
from app.core.errors import AIUnavailableError, ConflictError, NotFoundError
from app.models.core import JobPosition
from app.models.interview import (
    CandidateClaim,
    ClaimEvidence,
    CompetencyScore,
    Interview,
    InterviewAnswer,
    InterviewQuestion,
    InterviewReport,
)
from app.services.notification_service import notify_company_roles
from app.services.token_usage_manager import check_budgets, log_token_usage


def generate_and_store_report(db: Session, *, interview_id: uuid.UUID, force: bool = False) -> Dict[str, Any]:
    iv = db.get(Interview, interview_id)
    if not iv:
        raise NotFoundError("Interview not found")

    existing = db.scalar(select(InterviewReport).where(InterviewReport.interview_id == iv.id))
    if existing and not force:
        return existing.report_json

    job = db.get(JobPosition, iv.job_id)
    jd_analysis = (job.jd_analysis if job else None) or {}

    questions = db.scalars(
        select(InterviewQuestion).where(InterviewQuestion.interview_id == iv.id).order_by(InterviewQuestion.seq.asc())
    ).all()
    answers = db.scalars(select(InterviewAnswer).where(InterviewAnswer.interview_id == iv.id)).all()
    ans_by_qid = {a.question_id: a for a in answers}

    qa_pairs: List[Dict[str, Any]] = []
    for q in questions:
        a = ans_by_qid.get(q.id)
        qa_pairs.append({
            "seq": q.seq,
            "question_id": q.id,
            "competency": q.competency,
            "question_text": q.question_text,
            "answer_id": a.id if a else None,
            "answer_text": a.answer_text if a else "",
            "answer_score": float(a.answer_score) if (a and a.answer_score is not None) else None,
        })

    claims_rows = db.scalars(
        select(CandidateClaim).where(CandidateClaim.interview_id == iv.id).order_by(CandidateClaim.importance.desc())
    ).all()
    claims_data = []
    for c in claims_rows:
        evs = db.scalars(
            select(ClaimEvidence).where(ClaimEvidence.claim_id == c.id).order_by(ClaimEvidence.created_at.asc())
        ).all()
        claims_data.append({
            "id": c.id,
            "claim_key": c.claim_key,
            "statement": c.statement,
            "status": c.status,
            "status_reason": c.status_reason,
            "evidence": [
                {
                    "id": str(e.id),
                    "quote": e.evidence_quote,
                    "effect": e.effect,
                    "signals": e.signals,
                    "explanation": e.explanation,
                    "answer_id": str(e.answer_id) if e.answer_id else None,
                }
                for e in evs
            ],
        })

    check_budgets(db, company_id=iv.company_id, interview=iv, needed_tokens=2000, allow_running_grace=True)
    budget_limited = bool((iv.state or {}).get("budget_limited"))

    try:
        report_json, comp_rows, overall, band, ai_res, prompt_ver = generate_final_report(
            jd_analysis=jd_analysis,
            qa_pairs=qa_pairs,
            claims=claims_data,
            budget_limited=budget_limited,
        )
    except AIUnavailableError as exc:
        log_token_usage(
            db,
            company_id=iv.company_id,
            user_id=iv.created_by,
            interview_id=iv.id,
            operation="report",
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

    # Replace competency scores cleanly
    db.execute(delete(CompetencyScore).where(CompetencyScore.interview_id == iv.id))
    for cr in comp_rows:
        db.add(
            CompetencyScore(
                interview_id=iv.id,
                company_id=iv.company_id,
                competency=cr["competency"],
                score=cr["score"],
                weight=cr["weight"],
                confidence=cr["confidence"],
                answer_ids=cr["answer_ids"],
                evidence_summary=cr["evidence_summary"],
            )
        )

    if existing:
        existing.overall_score = overall
        existing.band = band
        existing.report_json = report_json
        existing.model = ai_res.model
        existing.prompt_version = prompt_ver
    else:
        db.add(
            InterviewReport(
                interview_id=iv.id,
                company_id=iv.company_id,
                overall_score=overall,
                band=band,
                report_json=report_json,
                model=ai_res.model,
                prompt_version=prompt_ver,
            )
        )

    log_token_usage(
        db,
        company_id=iv.company_id,
        user_id=iv.created_by,
        interview_id=iv.id,
        operation="report",
        provider=ai_res.provider,
        model=ai_res.model,
        input_tokens=ai_res.input_tokens or 1200,
        output_tokens=ai_res.output_tokens or 600,
        estimated=ai_res.estimated,
        latency_ms=ai_res.latency_ms,
        success=True,
    )

    iv.status = "report_ready"
    notify_company_roles(
        db,
        company_id=iv.company_id,
        roles=None,
        notif_type="report_ready",
        title="Interview report is ready",
        body=f"Report generated ({overall}/100 — {band}).",
        link=f"/app/reports/{iv.id}",
    )
    db.commit()
    return report_json


def get_report(db: Session, *, company_id: uuid.UUID, interview_id: uuid.UUID) -> Dict[str, Any]:
    iv = db.scalar(select(Interview).where(Interview.id == interview_id, Interview.company_id == company_id))
    if not iv:
        raise NotFoundError("Interview not found")
    rep = db.scalar(select(InterviewReport).where(InterviewReport.interview_id == iv.id))
    if not rep:
        raise ConflictError("Report is not ready yet", code="REPORT_NOT_READY")
    return {
        "interview_id": str(iv.id),
        "overall_score": float(rep.overall_score) if rep.overall_score is not None else 0.0,
        "band": rep.band,
        "generated_at": rep.generated_at.isoformat(),
        "recruiter_decision": iv.recruiter_decision,
        "recruiter_notes": iv.recruiter_notes,
        **rep.report_json,
    }
