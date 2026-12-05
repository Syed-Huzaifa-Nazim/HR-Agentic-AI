from __future__ import annotations

import uuid
from typing import Any, Dict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.candidate import Candidate
from app.models.interview import CandidateClaim, Interview, InterviewReport
from app.models.ledger import ActivityLog


def get_company_dashboard(db: Session, *, company_id: uuid.UUID) -> Dict[str, Any]:
    total_candidates = int(
        db.scalar(
            select(func.count(Candidate.id)).where(Candidate.company_id == company_id, Candidate.deleted_at.is_(None))
        )
        or 0
    )
    interviews = db.scalars(select(Interview).where(Interview.company_id == company_id)).all()
    total_iv = len(interviews)
    pending = sum(1 for i in interviews if i.status in {"created", "ready", "consent"})
    in_progress = sum(1 for i in interviews if i.status in {"in_progress", "paused_ai_unavailable"})
    completed = sum(1 for i in interviews if i.status in {"completed", "report_ready"})

    avg_score_val = db.scalar(
        select(func.avg(InterviewReport.overall_score)).where(InterviewReport.company_id == company_id)
    )
    avg_score = round(float(avg_score_val), 1) if avg_score_val is not None else None

    claims = db.scalars(select(CandidateClaim).where(CandidateClaim.company_id == company_id)).all()
    claim_dist = {
        "UNVERIFIED": sum(1 for c in claims if c.status == "UNVERIFIED"),
        "VERIFIED": sum(1 for c in claims if c.status == "VERIFIED"),
        "WEAK": sum(1 for c in claims if c.status == "WEAK"),
        "CONTRADICTION": sum(1 for c in claims if c.status == "CONTRADICTION"),
    }

    logs = db.scalars(
        select(ActivityLog)
        .where(ActivityLog.company_id == company_id)
        .order_by(ActivityLog.created_at.desc())
        .limit(10)
    ).all()

    return {
        "total_candidates": total_candidates,
        "interviews_total": total_iv,
        "pending": pending,
        "in_progress": in_progress,
        "completed": completed,
        "avg_score": avg_score,
        "claim_status_distribution": claim_dist,
        "recent_activity": [
            {
                "id": log_entry.id,
                "action": log_entry.action,
                "entity_type": log_entry.entity_type,
                "entity_id": str(log_entry.entity_id) if log_entry.entity_id else None,
                "created_at": log_entry.created_at.isoformat(),
            }
            for log_entry in logs
        ],
    }
