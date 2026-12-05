from __future__ import annotations

import logging
import threading
import uuid
from datetime import timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.agents.claim_engine import apply_claim_rules
from app.agents.controller import decide_next_action
from app.agents.interviewer_evaluator import run_turn_evaluation_and_next
from app.agents.planner import generate_interview_plan
from app.core.config import get_settings
from app.core.errors import (
    AIUnavailableError,
    ConflictError,
    ForbiddenError,
    GoneError,
    NotFoundError,
    ValidationError,
)
from app.core.security import generate_interview_token, hash_token
from app.database.session import SessionLocal
from app.models.candidate import Candidate, CandidateProfile, Resume
from app.models.core import Company, JobPosition
from app.models.interview import (
    CandidateClaim,
    ClaimEvidence,
    Interview,
    InterviewAnswer,
    InterviewQuestion,
    InterviewReport,
)
from app.models.ledger import ActivityLog, PlatformSetting
from app.services.jd_analyzer import build_candidate_gap_map, ensure_jd_analysis
from app.services.notification_service import notify_company_roles
from app.services.report_service import generate_and_store_report
from app.services.token_usage_manager import check_budgets, estimate_call_tokens, log_token_usage
from app.utils.text_clean import strip_control_chars
from app.utils.time import add_days, ensure_utc, utcnow

logger = logging.getLogger(__name__)

_SQLITE_LOCKS_GUARD = threading.Lock()
_SQLITE_LOCKS: Dict[str, threading.Lock] = {}


def _get_local_lock(interview_id: uuid.UUID) -> threading.Lock:
    key = str(interview_id)
    with _SQLITE_LOCKS_GUARD:
        if key not in _SQLITE_LOCKS:
            _SQLITE_LOCKS[key] = threading.Lock()
        return _SQLITE_LOCKS[key]


def _acquire_interview_lock(db: Session, interview_id: uuid.UUID) -> Optional[threading.Lock]:
    dialect = db.bind.dialect.name if db.bind else "sqlite"
    if dialect == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:iid))"), {"iid": str(interview_id)})
        return None
    lock = _get_local_lock(interview_id)
    lock.acquire()
    return lock


def create_interview(
    db: Session,
    *,
    company_id: uuid.UUID,
    user_id: uuid.UUID,
    candidate_id: uuid.UUID,
    resume_id: uuid.UUID,
    job_id: uuid.UUID,
    config: Dict[str, Any],
) -> Dict[str, Any]:
    cand = db.scalar(
        select(Candidate).where(Candidate.id == candidate_id, Candidate.company_id == company_id, Candidate.deleted_at.is_(None))
    )
    if not cand:
        raise NotFoundError("Candidate not found")
    resume = db.scalar(
        select(Resume).where(Resume.id == resume_id, Resume.candidate_id == candidate_id, Resume.company_id == company_id)
    )
    if not resume:
        raise NotFoundError("Resume not found")
    if resume.parse_status != "ready":
        raise ConflictError("Resume must finish profile extraction before scheduling an interview", code="RESUME_NOT_READY")

    job = db.scalar(select(JobPosition).where(JobPosition.id == job_id, JobPosition.company_id == company_id))
    if not job:
        raise NotFoundError("Job position not found")

    active = db.scalar(
        select(Interview).where(
            Interview.company_id == company_id,
            Interview.candidate_id == candidate_id,
            Interview.job_id == job_id,
            Interview.status.in_(["created", "ready", "consent", "in_progress", "paused_ai_unavailable"]),
        )
    )
    if active:
        raise ConflictError("An active interview already exists for this candidate and job")

    check_budgets(db, company_id=company_id, user_id=user_id, needed_tokens=5000)

    budget_row = db.get(PlatformSetting, "default_interview_token_budget")
    default_budget = int(budget_row.value) if budget_row else get_settings().DEFAULT_INTERVIEW_TOKEN_BUDGET

    raw_token = generate_interview_token()
    expiry_days = int(config.get("link_expiry_days") or 7)
    iv = Interview(
        company_id=company_id,
        candidate_id=candidate_id,
        job_id=job_id,
        resume_id=resume_id,
        created_by=user_id,
        config=config,
        status="created",
        access_token_hash=hash_token(raw_token),
        token_expires_at=add_days(expiry_days),
        token_budget=default_budget,
    )
    db.add(iv)
    db.add(
        ActivityLog(
            company_id=company_id,
            actor_id=user_id,
            actor_type="user",
            action="interview.created",
            entity_type="interview",
            entity_id=iv.id,
        )
    )
    db.commit()
    db.refresh(iv)
    return {"interview_id": str(iv.id), "status": iv.status}


def prepare_interview_plan(
    interview_id: uuid.UUID,
    *,
    actor_user_id: Optional[uuid.UUID] = None,
    db_override: Optional[Session] = None,
) -> None:
    own_session = db_override is None
    db = db_override or SessionLocal()
    try:
        iv = db.get(Interview, interview_id)
        if not iv or iv.plan is not None:
            return
        prof = db.scalar(select(CandidateProfile).where(CandidateProfile.resume_id == iv.resume_id))
        if not prof:
            return
        jd_analysis = ensure_jd_analysis(
            db, company_id=iv.company_id, user_id=actor_user_id or iv.created_by, job_id=iv.job_id
        )
        gap_map = build_candidate_gap_map(jd_analysis, prof.redacted_profile_json)
        est = estimate_call_tokens("plan", str(prof.redacted_profile_json)[:1500])
        check_budgets(db, company_id=iv.company_id, user_id=actor_user_id or iv.created_by, interview=iv, needed_tokens=est)

        plan, ai_res, _ = generate_interview_plan(
            redacted_profile=prof.redacted_profile_json,
            jd_analysis=jd_analysis,
            gap_map=gap_map,
            config=iv.config or {},
        )
        plan["gap_map"] = gap_map
        iv.plan = plan
        iv.state = {
            "phase": "WARMUP",
            "topic_idx": 0,
            "topic_turns": 0,
            "followups_on_topic": 0,
            "turns": 0,
            "min_turns": min(5, int((iv.config or {}).get("num_questions") or 8)),
            "max_turns": int(plan.get("max_turns") or 12),
        }
        iv.status = "ready"

        # Copy claims from extracted profile into per-interview candidate_claims table
        existing_claims = db.scalars(select(CandidateClaim).where(CandidateClaim.interview_id == iv.id)).all()
        if not existing_claims:
            for cl in (prof.profile_json or {}).get("claims") or []:
                db.add(
                    CandidateClaim(
                        interview_id=iv.id,
                        company_id=iv.company_id,
                        claim_key=cl["id"],
                        statement=cl["statement"],
                        category=cl.get("category") or "skill",
                        importance=int(cl.get("importance") or 3),
                        source_ref=cl.get("source_ref"),
                        status="UNVERIFIED",
                    )
                )

        log_token_usage(
            db,
            company_id=iv.company_id,
            user_id=actor_user_id or iv.created_by,
            interview_id=iv.id,
            operation="planning",
            provider=ai_res.provider,
            model=ai_res.model,
            input_tokens=ai_res.input_tokens or est,
            output_tokens=ai_res.output_tokens or 400,
            estimated=ai_res.estimated,
            latency_ms=ai_res.latency_ms,
            success=True,
        )
        db.commit()
    except Exception:
        logger.exception("Failed to prepare interview plan")
        db.rollback()
    finally:
        if own_session:
            db.close()


def generate_candidate_link(
    db: Session,
    *,
    company_id: uuid.UUID,
    user_id: uuid.UUID,
    interview_id: uuid.UUID,
    expiry_days: Optional[int] = None,
) -> Dict[str, Any]:
    iv = db.scalar(select(Interview).where(Interview.id == interview_id, Interview.company_id == company_id))
    if not iv:
        raise NotFoundError("Interview not found")
    if iv.status in {"completed", "report_ready", "cancelled"}:
        raise ConflictError("Cannot issue a link for a finished or cancelled interview")

    if iv.plan is None:
        prepare_interview_plan(iv.id, actor_user_id=user_id, db_override=db)
        db.refresh(iv)

    raw_token = generate_interview_token()
    days = expiry_days or int((iv.config or {}).get("link_expiry_days") or 7)
    iv.access_token_hash = hash_token(raw_token)
    iv.token_expires_at = add_days(days)
    db.add(
        ActivityLog(
            company_id=company_id,
            actor_id=user_id,
            actor_type="user",
            action="interview.link_issued",
            entity_type="interview",
            entity_id=iv.id,
        )
    )
    db.commit()
    url = f"{get_settings().PORTAL_BASE_URL.rstrip('/')}/interview/{raw_token}"
    return {"url": url, "token": raw_token, "expires_at": iv.token_expires_at.isoformat()}


def get_interview_detail(db: Session, *, company_id: uuid.UUID, interview_id: uuid.UUID) -> Dict[str, Any]:
    iv = db.scalar(select(Interview).where(Interview.id == interview_id, Interview.company_id == company_id))
    if not iv:
        raise NotFoundError("Interview not found")
    cand = db.get(Candidate, iv.candidate_id)
    job = db.get(JobPosition, iv.job_id)
    questions = db.scalars(
        select(InterviewQuestion).where(InterviewQuestion.interview_id == iv.id).order_by(InterviewQuestion.seq.asc())
    ).all()
    answers = db.scalars(select(InterviewAnswer).where(InterviewAnswer.interview_id == iv.id)).all()
    ans_by_q = {a.question_id: a for a in answers}

    transcript = []
    for q in questions:
        a = ans_by_q.get(q.id)
        transcript.append({
            "question_id": str(q.id),
            "seq": q.seq,
            "topic": q.topic,
            "competency": q.competency,
            "question_type": q.question_type,
            "question_text": q.question_text,
            "asked_at": q.asked_at.isoformat(),
            "answer": {
                "id": str(a.id),
                "answer_text": a.answer_text,
                "answer_score": float(a.answer_score) if a.answer_score is not None else None,
                "flags": a.flags,
                "answered_at": a.answered_at.isoformat(),
            }
            if a
            else None,
        })

    return {
        "id": str(iv.id),
        "status": iv.status,
        "candidate": {"id": str(cand.id), "full_name": cand.full_name, "email": cand.email} if cand else None,
        "job": {"id": str(job.id), "title": job.title} if job else None,
        "config": iv.config,
        "plan": iv.plan,
        "state": iv.state,
        "tokens_used": iv.tokens_used,
        "token_budget": iv.token_budget,
        "token_expires_at": iv.token_expires_at.isoformat(),
        "started_at": iv.started_at.isoformat() if iv.started_at else None,
        "completed_at": iv.completed_at.isoformat() if iv.completed_at else None,
        "recruiter_decision": iv.recruiter_decision,
        "recruiter_notes": iv.recruiter_notes,
        "transcript": transcript,
    }


def get_interview_claims(db: Session, *, company_id: uuid.UUID, interview_id: uuid.UUID) -> Dict[str, Any]:
    iv = db.scalar(select(Interview).where(Interview.id == interview_id, Interview.company_id == company_id))
    if not iv:
        raise NotFoundError("Interview not found")
    claims = db.scalars(
        select(CandidateClaim).where(CandidateClaim.interview_id == iv.id).order_by(CandidateClaim.importance.desc(), CandidateClaim.claim_key.asc())
    ).all()
    items = []
    for cl in claims:
        evs = db.scalars(
            select(ClaimEvidence).where(ClaimEvidence.claim_id == cl.id).order_by(ClaimEvidence.created_at.asc())
        ).all()
        items.append({
            "id": str(cl.id),
            "key": cl.claim_key,
            "statement": cl.statement,
            "category": cl.category,
            "importance": cl.importance,
            "status": cl.status,
            "display_status": "Needs clarification — inconsistent with resume" if cl.status == "CONTRADICTION" else cl.status,
            "reason": cl.status_reason,
            "needs_clarification": cl.needs_clarification,
            "evidence": [
                {
                    "id": str(e.id),
                    "quote": e.evidence_quote,
                    "effect": e.effect,
                    "signals": e.signals,
                    "explanation": e.explanation,
                    "created_at": e.created_at.isoformat(),
                }
                for e in evs
            ],
        })
    return {"interview_status": iv.status, "claims": items, "updated_at": utcnow().isoformat()}


def list_interviews(
    db: Session,
    *,
    company_id: uuid.UUID,
    status: Optional[str] = None,
    job_id: Optional[uuid.UUID] = None,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    stmt = select(Interview).where(Interview.company_id == company_id)
    if status:
        stmt = stmt.where(Interview.status == status)
    if job_id:
        stmt = stmt.where(Interview.job_id == job_id)
    rows = db.scalars(stmt.order_by(Interview.created_at.desc())).all()
    total = len(rows)
    sliced = rows[(page - 1) * page_size : page * page_size]

    items = []
    for iv in sliced:
        cand = db.get(Candidate, iv.candidate_id)
        job = db.get(JobPosition, iv.job_id)
        rep = db.scalar(select(InterviewReport).where(InterviewReport.interview_id == iv.id))
        items.append({
            "id": str(iv.id),
            "status": iv.status,
            "candidate_id": str(iv.candidate_id),
            "candidate_name": cand.full_name if cand else "Unknown",
            "job_id": str(iv.job_id),
            "job_title": job.title if job else "Unknown",
            "overall_score": float(rep.overall_score) if (rep and rep.overall_score is not None) else None,
            "band": rep.band if rep else None,
            "recruiter_decision": iv.recruiter_decision,
            "tokens_used": iv.tokens_used,
            "created_at": iv.created_at.isoformat(),
        })
    return {"items": items, "page": page, "page_size": page_size, "total": total}


def cancel_interview(db: Session, *, company_id: uuid.UUID, user_id: uuid.UUID, interview_id: uuid.UUID) -> None:
    iv = db.scalar(select(Interview).where(Interview.id == interview_id, Interview.company_id == company_id))
    if not iv:
        raise NotFoundError("Interview not found")
    if iv.status in {"completed", "report_ready"}:
        raise ConflictError("Cannot cancel a completed interview")
    iv.status = "cancelled"
    db.add(
        ActivityLog(
            company_id=company_id,
            actor_id=user_id,
            actor_type="user",
            action="interview.cancelled",
            entity_type="interview",
            entity_id=iv.id,
        )
    )
    db.commit()


def record_recruiter_decision(
    db: Session,
    *,
    company_id: uuid.UUID,
    user_id: uuid.UUID,
    interview_id: uuid.UUID,
    decision: str,
    notes: Optional[str],
) -> Dict[str, Any]:
    iv = db.scalar(select(Interview).where(Interview.id == interview_id, Interview.company_id == company_id))
    if not iv:
        raise NotFoundError("Interview not found")
    iv.recruiter_decision = decision
    if notes is not None:
        iv.recruiter_notes = strip_control_chars(notes)
    db.add(
        ActivityLog(
            company_id=company_id,
            actor_id=user_id,
            actor_type="user",
            action="interview.recruiter_decision",
            entity_type="interview",
            entity_id=iv.id,
            metadata_json={"decision": decision},
        )
    )
    db.commit()
    return {"interview_id": str(iv.id), "recruiter_decision": iv.recruiter_decision, "recruiter_notes": iv.recruiter_notes}


def compare_interviews(db: Session, *, company_id: uuid.UUID, interview_ids: List[uuid.UUID]) -> Dict[str, Any]:
    interviews = db.scalars(
        select(Interview).where(Interview.company_id == company_id, Interview.id.in_(interview_ids))
    ).all()
    if len(interviews) != len(set(interview_ids)):
        raise NotFoundError("One or more interviews not found")
    job_ids = {iv.job_id for iv in interviews}
    if len(job_ids) > 1:
        raise ValidationError("All compared interviews must belong to the same job position")

    results = []
    for iv in interviews:
        cand = db.get(Candidate, iv.candidate_id)
        rep = db.scalar(select(InterviewReport).where(InterviewReport.interview_id == iv.id))
        claims = db.scalars(select(CandidateClaim).where(CandidateClaim.interview_id == iv.id)).all()
        results.append({
            "interview_id": str(iv.id),
            "candidate_name": cand.full_name if cand else "Candidate",
            "status": iv.status,
            "overall_score": float(rep.overall_score) if (rep and rep.overall_score is not None) else None,
            "band": rep.band if rep else None,
            "recruiter_decision": iv.recruiter_decision,
            "claims_summary": {
                "verified": sum(1 for c in claims if c.status == "VERIFIED"),
                "weak": sum(1 for c in claims if c.status == "WEAK"),
                "contradiction": sum(1 for c in claims if c.status == "CONTRADICTION"),
                "unverified": sum(1 for c in claims if c.status == "UNVERIFIED"),
            },
            "competencies": (rep.report_json.get("competencies") if rep else []),
        })
    return {"job_id": str(next(iter(job_ids))), "candidates": results}


# ==================== CANDIDATE PORTAL ====================

def _resolve_portal_interview(db: Session, token: str) -> Interview:
    t_hash = hash_token(token)
    iv = db.scalar(select(Interview).where(Interview.access_token_hash == t_hash))
    if not iv:
        raise NotFoundError("Interview link is invalid", code="LINK_INVALID")
    if iv.status in {"cancelled", "abandoned"}:
        raise GoneError("This interview link is no longer active", code="LINK_EXPIRED")
    if ensure_utc(iv.token_expires_at) < utcnow() and iv.status not in {"completed", "report_ready"}:
        iv.status = "expired"
        db.commit()
        raise GoneError("This interview link has expired", code="LINK_EXPIRED")
    return iv


def _remaining_seconds(iv: Interview) -> int:
    duration_sec = int((iv.config or {}).get("duration_min") or 15) * 60
    if not iv.started_at:
        return duration_sec
    elapsed = int((utcnow() - ensure_utc(iv.started_at)).total_seconds())
    return max(0, duration_sec - elapsed)


def portal_get_info(db: Session, *, token: str) -> Dict[str, Any]:
    iv = _resolve_portal_interview(db, token)
    company = db.get(Company, iv.company_id)
    job = db.get(JobPosition, iv.job_id)
    cand = db.get(Candidate, iv.candidate_id)
    first_name = (cand.full_name.split()[0] if (cand and cand.full_name) else "there")
    comp_name = company.name if company else "Hiring Company"
    return {
        "company_name": comp_name,
        "job_title": job.title if job else "Open Position",
        "candidate_first_name": first_name,
        "duration_min": int((iv.config or {}).get("duration_min") or 15),
        "estimated_questions": int((iv.config or {}).get("num_questions") or 8),
        "status": iv.status,
        "requires_consent": iv.consent_ai_at is None,
        "ai_disclosure_text": (
            f"This interview is conducted by an AI assistant on behalf of {comp_name}. "
            "Your answers will be analyzed to help the hiring team. A human recruiter makes all hiring decisions. "
            "Your data is stored securely and you can request deletion at any time."
        ),
    }


def portal_submit_consent(db: Session, *, token: str, accepted: bool) -> Dict[str, Any]:
    if not accepted:
        raise ValidationError("Consent must be accepted to proceed with the AI interview")
    iv = _resolve_portal_interview(db, token)
    if iv.consent_ai_at is None:
        iv.consent_ai_at = utcnow()
        if iv.status in {"created", "ready"}:
            iv.status = "consent"
        db.add(
            ActivityLog(
                company_id=iv.company_id,
                actor_type="candidate",
                action="portal.consent_accepted",
                entity_type="interview",
                entity_id=iv.id,
            )
        )
        db.commit()
    return {"status": iv.status, "consent_ai_at": iv.consent_ai_at.isoformat()}


def portal_start_interview(db: Session, *, token: str) -> Dict[str, Any]:
    iv = _resolve_portal_interview(db, token)
    if iv.consent_ai_at is None:
        raise ForbiddenError("AI disclosure consent is required before starting", code="CONSENT_REQUIRED")

    if iv.plan is None:
        prepare_interview_plan(iv.id, db_override=db)
        db.refresh(iv)

    existing_qs = db.scalars(
        select(InterviewQuestion).where(InterviewQuestion.interview_id == iv.id).order_by(InterviewQuestion.seq.asc())
    ).all()
    if existing_qs:
        return portal_get_state(db, token=token)

    plan = iv.plan or {}
    areas = plan.get("areas") or []
    first_area = areas[0] if areas else {"topic": "Warm-Up", "competency": "Communication"}
    opening_q = plan.get("opening_message") or "Welcome! Could you briefly share an overview of your recent work and key projects?"

    q1 = InterviewQuestion(
        interview_id=iv.id,
        company_id=iv.company_id,
        seq=1,
        topic=first_area.get("topic"),
        competency=first_area.get("competency"),
        question_text=opening_q,
        question_type="warmup",
        is_followup=False,
    )
    db.add(q1)
    iv.status = "in_progress"
    iv.started_at = iv.started_at or utcnow()
    db.commit()
    db.refresh(q1)
    return {
        "status": iv.status,
        "question": {"id": str(q1.id), "seq": q1.seq, "text": q1.question_text},
        "progress": {
            "answered": 0,
            "estimated_total": int((iv.config or {}).get("num_questions") or 8),
            "remaining_seconds": _remaining_seconds(iv),
        },
    }


def portal_get_state(db: Session, *, token: str) -> Dict[str, Any]:
    iv = _resolve_portal_interview(db, token)
    questions = db.scalars(
        select(InterviewQuestion).where(InterviewQuestion.interview_id == iv.id).order_by(InterviewQuestion.seq.asc())
    ).all()
    answers = db.scalars(select(InterviewAnswer).where(InterviewAnswer.interview_id == iv.id)).all()
    ans_by_q = {a.question_id: a for a in answers}

    transcript_tail = []
    current_q = None
    for q in questions:
        a = ans_by_q.get(q.id)
        transcript_tail.append({"role": "interviewer", "question_id": str(q.id), "seq": q.seq, "text": q.question_text})
        if a:
            transcript_tail.append({"role": "candidate", "text": a.answer_text})
        else:
            current_q = {"id": str(q.id), "seq": q.seq, "text": q.question_text}

    return {
        "status": iv.status,
        "completed": iv.status in {"completed", "report_ready"},
        "current_question": current_q,
        "progress": {
            "answered": len(answers),
            "estimated_total": int((iv.config or {}).get("num_questions") or 8),
            "remaining_seconds": _remaining_seconds(iv),
        },
        "transcript_tail": transcript_tail[-12:],
    }


def portal_submit_answer(
    db: Session,
    *,
    token: str,
    question_id: uuid.UUID,
    answer_text: str,
    client_message_id: str,
) -> Dict[str, Any]:
    iv = _resolve_portal_interview(db, token)
    if iv.status in {"completed", "report_ready"}:
        return {"completed": True, "message": "This interview is already complete. Thank you for your time."}
    if iv.consent_ai_at is None:
        raise ForbiddenError("Consent required", code="CONSENT_REQUIRED")

    clean_ans = strip_control_chars(answer_text).strip()
    if not clean_ans:
        raise ValidationError("Answer cannot be empty")
    if len(clean_ans) > 2000:
        raise ValidationError("Answer exceeds 2,000 characters", code="ANSWER_TOO_LONG")

    lock = _acquire_interview_lock(db, iv.id)
    try:
        db.refresh(iv)
        # Idempotency check
        dup_ans = db.scalar(
            select(InterviewAnswer).where(
                InterviewAnswer.interview_id == iv.id,
                InterviewAnswer.client_message_id == client_message_id,
            )
        )
        if dup_ans:
            if dup_ans.evaluation is not None:
                state_payload = portal_get_state(db, token=token)
                if state_payload["completed"]:
                    return {"completed": True, "message": "Thank you for your time. The hiring team will review your interview and be in touch."}
                return {
                    "completed": False,
                    "next_question": state_payload["current_question"],
                    "progress": state_payload["progress"],
                }
            ans = dup_ans
            q = db.get(InterviewQuestion, ans.question_id)
        else:
            questions = db.scalars(
                select(InterviewQuestion).where(InterviewQuestion.interview_id == iv.id).order_by(InterviewQuestion.seq.asc())
            ).all()
            if not questions:
                raise ConflictError("Interview has not been started yet")
            latest_q = questions[-1]
            if latest_q.id != question_id:
                raise ConflictError("Question is no longer current", code="STALE_QUESTION")
            existing_q_ans = db.scalar(select(InterviewAnswer).where(InterviewAnswer.question_id == latest_q.id))
            if existing_q_ans:
                raise ConflictError("Question already answered", code="STALE_QUESTION")
            q = latest_q
            ans = InterviewAnswer(
                interview_id=iv.id,
                company_id=iv.company_id,
                question_id=q.id,
                client_message_id=client_message_id,
                answer_text=clean_ans,
            )
            db.add(ans)
            db.commit()
            db.refresh(ans)

        # Load profile, claims, and turn history
        prof = db.scalar(select(CandidateProfile).where(CandidateProfile.resume_id == iv.resume_id))
        redacted_profile = prof.redacted_profile_json if prof else {}
        claims_rows = db.scalars(select(CandidateClaim).where(CandidateClaim.interview_id == iv.id)).all()
        claims_dicts = [
            {
                "id": c.id,
                "claim_key": c.claim_key,
                "statement": c.statement,
                "status": c.status,
                "importance": c.importance,
                "needs_clarification": c.needs_clarification,
                "clarification_count": c.clarification_count,
            }
            for c in claims_rows
        ]

        all_qs = db.scalars(
            select(InterviewQuestion).where(InterviewQuestion.interview_id == iv.id).order_by(InterviewQuestion.seq.asc())
        ).all()
        all_ans = db.scalars(select(InterviewAnswer).where(InterviewAnswer.interview_id == iv.id)).all()
        ans_map = {a.question_id: a for a in all_ans}
        turns_history = []
        for prev_q in all_qs:
            if prev_q.id == q.id:
                continue
            prev_a = ans_map.get(prev_q.id)
            if prev_a:
                turns_history.append({
                    "seq": prev_q.seq,
                    "topic": prev_q.topic or "general",
                    "question": prev_q.question_text,
                    "answer": prev_a.answer_text,
                    "note": (prev_a.evaluation or {}).get("note", ""),
                })

        # Check budgets before calling LLM
        budget_info = check_budgets(
            db,
            company_id=iv.company_id,
            user_id=iv.created_by,
            interview=iv,
            needed_tokens=3000,
            allow_running_grace=True,
        )
        interview_exhausted = bool(budget_info["interview_exhausted"])
        if interview_exhausted:
            st = dict(iv.state or {})
            st["budget_limited"] = True
            iv.state = st

        cur_state = dict(iv.state or {})
        directive_hint = cur_state.get("phase", "TOPIC")
        if q.claim_id:
            target_c = next((c for c in claims_rows if c.id == q.claim_id), None)
            if target_c:
                directive_hint = f"{directive_hint} claim={target_c.claim_key}"

        try:
            turn_out, ans_score, flags, ai_res, _ = run_turn_evaluation_and_next(
                redacted_profile=redacted_profile,
                plan=iv.plan or {},
                state=cur_state,
                claims=claims_dicts,
                turns=turns_history,
                current_question=q.question_text,
                candidate_answer=clean_ans,
                directive_hint=directive_hint,
            )
        except AIUnavailableError as exc:
            iv.status = "paused_ai_unavailable"
            log_token_usage(
                db,
                company_id=iv.company_id,
                user_id=iv.created_by,
                interview_id=iv.id,
                operation="turn",
                provider="router",
                model="",
                input_tokens=0,
                output_tokens=0,
                estimated=True,
                latency_ms=0,
                success=False,
                error_code=exc.code,
            )
            notify_company_roles(
                db,
                company_id=iv.company_id,
                roles=None,
                notif_type="ai_paused",
                title="Interview paused due to AI provider outage",
                body="Candidate progress is saved; interview can resume once AI recovers.",
                link=f"/app/interviews/{iv.id}",
            )
            db.commit()
            raise AIUnavailableError(
                "The interviewer needs a short pause. Your progress is saved — please try again shortly."
            ) from exc

        # Persist answer evaluation
        ans.evaluation = turn_out["evaluation"]
        ans.answer_score = ans_score
        ans.flags = flags
        if iv.status == "paused_ai_unavailable":
            iv.status = "in_progress"

        log_token_usage(
            db,
            company_id=iv.company_id,
            user_id=iv.created_by,
            interview_id=iv.id,
            operation="turn",
            provider=ai_res.provider,
            model=ai_res.model,
            input_tokens=ai_res.input_tokens or 1500,
            output_tokens=ai_res.output_tokens or 250,
            estimated=ai_res.estimated,
            latency_ms=ai_res.latency_ms,
            success=True,
        )

        # Deterministic Claim Verification Engine
        claims_by_key = {c.claim_key: c for c in claims_rows}
        answer_quality = turn_out["evaluation"].get("answer_quality", "adequate")
        for prop in turn_out.get("claim_updates") or []:
            ckey = prop.get("claim_id")
            cl_row = claims_by_key.get(ckey)
            if not cl_row:
                continue
            trans = apply_claim_rules(
                claim_state={
                    "claim_key": cl_row.claim_key,
                    "statement": cl_row.statement,
                    "clarification_count": cl_row.clarification_count,
                },
                proposal=prop,
                answer_text=clean_ans,
                answer_quality=answer_quality,
            )
            if trans:
                cl_row.status = trans.new_status
                cl_row.status_reason = trans.status_reason
                cl_row.needs_clarification = trans.needs_clarification
                cl_row.last_question_id = q.id
                cl_row.last_answer_id = ans.id
                db.add(
                    ClaimEvidence(
                        claim_id=cl_row.id,
                        company_id=iv.company_id,
                        interview_id=iv.id,
                        question_id=q.id,
                        answer_id=ans.id,
                        evidence_quote=trans.evidence_quote,
                        signals=trans.signals,
                        effect=trans.effect,
                        explanation=trans.explanation,
                    )
                )

        # Refresh claims dicts for controller
        updated_claims_dicts = [
            {
                "claim_key": c.claim_key,
                "status": c.status,
                "needs_clarification": c.needs_clarification,
                "clarification_count": c.clarification_count,
            }
            for c in claims_rows
        ]
        duration_min = int((iv.config or {}).get("duration_min") or 15)
        deadline = ensure_utc(iv.started_at) + timedelta(minutes=duration_min) if iv.started_at else None

        directive, new_state, target_claim_key = decide_next_action(
            state=cur_state,
            plan=iv.plan or {},
            claims=updated_claims_dicts,
            answer_quality=answer_quality,
            suggested_next=turn_out.get("suggested_next", "NEXT_TOPIC"),
            interview_budget_exhausted=interview_exhausted,
            deadline=deadline,
        )
        iv.state = new_state

        if directive == "WRAP_UP":
            iv.status = "completed"
            iv.completed_at = utcnow()
            notify_company_roles(
                db,
                company_id=iv.company_id,
                roles=None,
                notif_type="interview_completed",
                title="Candidate completed AI interview",
                body="Interview is finished and the report is being generated.",
                link=f"/app/interviews/{iv.id}",
            )
            db.commit()
            # Generate report automatically
            try:
                generate_and_store_report(db, interview_id=iv.id)
            except Exception:
                logger.exception("Auto report generation failed; interview remains completed")
            return {
                "completed": True,
                "message": "Thank you for your time. The hiring team will review your interview and be in touch.",
            }

        # Create next question
        areas = (iv.plan or {}).get("areas") or []
        t_idx = min(int(new_state.get("topic_idx", 0)), max(0, len(areas) - 1))
        area = areas[t_idx] if areas else {"topic": "Technical Depth", "competency": "Technical Depth", "question_type": "technical"}
        q_type = "clarify" if directive == "CLARIFY" else area.get("question_type", "technical")
        next_msg = turn_out["next_message"]

        target_claim_row = claims_by_key.get(target_claim_key) if target_claim_key else None
        if directive == "CLARIFY" and target_claim_row:
            target_claim_row.needs_clarification = False
            target_claim_row.clarification_count = int(target_claim_row.clarification_count or 0) + 1
            if "clarify" not in next_msg.lower() and "resume" not in next_msg.lower():
                next_msg = f"Just to clarify one point from your resume ({target_claim_row.statement[:90]}): could you walk me through your exact role and the specific numbers involved?"

        next_q = InterviewQuestion(
            interview_id=iv.id,
            company_id=iv.company_id,
            seq=q.seq + 1,
            topic=area.get("topic"),
            competency=area.get("competency"),
            question_text=next_msg,
            question_type=q_type if q_type in {"warmup", "behavioral", "technical", "situational", "project", "clarify", "closing"} else "technical",
            claim_id=target_claim_row.id if target_claim_row else None,
            is_followup=(directive in {"FOLLOW_UP", "CLARIFY"}),
            parent_question_id=q.id if directive in {"FOLLOW_UP", "CLARIFY"} else None,
        )
        db.add(next_q)
        db.commit()
        db.refresh(next_q)

        return {
            "completed": False,
            "next_question": {"id": str(next_q.id), "seq": next_q.seq, "text": next_q.question_text},
            "progress": {
                "answered": len(all_ans),
                "estimated_total": int((iv.config or {}).get("num_questions") or 8),
                "remaining_seconds": _remaining_seconds(iv),
            },
        }
    finally:
        if lock is not None:
            lock.release()


def portal_end_early(db: Session, *, token: str, reason: Optional[str]) -> Dict[str, Any]:
    iv = _resolve_portal_interview(db, token)
    if iv.status not in {"completed", "report_ready"}:
        iv.status = "completed"
        iv.completed_at = utcnow()
        db.add(
            ActivityLog(
                company_id=iv.company_id,
                actor_type="candidate",
                action="portal.ended_early",
                entity_type="interview",
                entity_id=iv.id,
                metadata_json={"reason": (reason or "")[:200]},
            )
        )
        db.commit()
        try:
            generate_and_store_report(db, interview_id=iv.id)
        except Exception:
            logger.exception("Report generation after early end failed")
    return {"completed": True}


def portal_deletion_request(db: Session, *, token: str, message: Optional[str]) -> None:
    iv = _resolve_portal_interview(db, token)
    db.add(
        ActivityLog(
            company_id=iv.company_id,
            actor_type="candidate",
            action="portal.deletion_requested",
            entity_type="candidate",
            entity_id=iv.candidate_id,
            metadata_json={"message": (message or "")[:400]},
        )
    )
    notify_company_roles(
        db,
        company_id=iv.company_id,
        roles=["owner", "hr_manager"],
        notif_type="deletion_request",
        title="Candidate requested data deletion",
        body="A candidate submitted a data deletion request via the interview portal.",
        link=f"/app/candidates/{iv.candidate_id}",
    )
    db.commit()
