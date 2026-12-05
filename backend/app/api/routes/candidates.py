from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import RequestContext, require_roles
from app.core.errors import ConflictError, NotFoundError
from app.database.session import get_db
from app.models.candidate import Candidate, CandidateProfile, Resume
from app.models.interview import Interview
from app.models.ledger import ActivityLog
from app.schemas.api import CandidateCreateRequest, CandidateUpdateRequest
from app.services.storage_service import StorageService
from app.utils.ids import parse_uuid
from app.utils.text_clean import strip_control_chars
from app.utils.time import utcnow

router = APIRouter(prefix="/api/candidates", tags=["candidates"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_candidate(
    body: CandidateCreateRequest,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    cand = Candidate(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        full_name=strip_control_chars(body.full_name).strip(),
        email=str(body.email) if body.email else None,
        phone=strip_control_chars(body.phone).strip() if body.phone else None,
    )
    db.add(cand)
    db.flush()
    db.add(
        ActivityLog(
            company_id=ctx.company_id,
            actor_id=ctx.user_id,
            actor_type="user",
            action="candidate.created",
            entity_type="candidate",
            entity_id=cand.id,
        )
    )
    db.commit()
    db.refresh(cand)
    return {
        "id": str(cand.id),
        "full_name": cand.full_name,
        "email": cand.email,
        "phone": cand.phone,
        "status": cand.status,
        "created_at": cand.created_at.isoformat(),
    }


@router.get("")
def list_candidates(
    q: str = Query(default=""),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    stmt = select(Candidate).where(Candidate.company_id == ctx.company_id, Candidate.deleted_at.is_(None))
    if q:
        stmt = stmt.where((Candidate.full_name.ilike(f"%{q}%")) | (Candidate.email.ilike(f"%{q}%")))
    if status_filter:
        stmt = stmt.where(Candidate.status == status_filter)
    rows = db.scalars(stmt.order_by(Candidate.created_at.desc())).all()
    total = len(rows)
    sliced = rows[(page - 1) * page_size : page * page_size]

    items = []
    for c in sliced:
        latest_res = db.scalar(
            select(Resume).where(Resume.candidate_id == c.id).order_by(Resume.created_at.desc())
        )
        latest_iv = db.scalar(
            select(Interview).where(Interview.candidate_id == c.id).order_by(Interview.created_at.desc())
        )
        items.append({
            "id": str(c.id),
            "full_name": c.full_name,
            "email": c.email,
            "phone": c.phone,
            "status": c.status,
            "latest_resume_id": str(latest_res.id) if latest_res else None,
            "latest_resume_status": latest_res.parse_status if latest_res else None,
            "latest_interview_id": str(latest_iv.id) if latest_iv else None,
            "latest_interview_status": latest_iv.status if latest_iv else None,
            "created_at": c.created_at.isoformat(),
        })
    return {"items": items, "page": page, "page_size": page_size, "total": total}


@router.get("/{candidate_id}")
def get_candidate(
    candidate_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    cid = parse_uuid(candidate_id, "candidate")
    cand = db.scalar(
        select(Candidate).where(
            Candidate.id == cid,
            Candidate.company_id == ctx.company_id,
            Candidate.deleted_at.is_(None),
        )
    )
    if not cand:
        raise NotFoundError("Candidate not found")

    resumes = db.scalars(select(Resume).where(Resume.candidate_id == cand.id).order_by(Resume.created_at.desc())).all()
    prof = db.scalar(
        select(CandidateProfile).where(CandidateProfile.candidate_id == cand.id).order_by(CandidateProfile.created_at.desc())
    )
    interviews = db.scalars(
        select(Interview).where(Interview.candidate_id == cand.id).order_by(Interview.created_at.desc())
    ).all()

    return {
        "id": str(cand.id),
        "full_name": cand.full_name,
        "email": cand.email,
        "phone": cand.phone,
        "status": cand.status,
        "created_at": cand.created_at.isoformat(),
        "resumes": [
            {
                "id": str(r.id),
                "original_filename": r.original_filename,
                "size_bytes": r.size_bytes,
                "parse_status": r.parse_status,
                "parse_error": r.parse_error,
                "token_estimate": r.token_estimate,
                "created_at": r.created_at.isoformat(),
            }
            for r in resumes
        ],
        "profile": prof.profile_json if prof else None,
        "interviews": [
            {
                "id": str(i.id),
                "job_id": str(i.job_id),
                "status": i.status,
                "recruiter_decision": i.recruiter_decision,
                "created_at": i.created_at.isoformat(),
            }
            for i in interviews
        ],
    }


@router.patch("/{candidate_id}")
def update_candidate(
    candidate_id: str,
    body: CandidateUpdateRequest,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    cid = parse_uuid(candidate_id, "candidate")
    cand = db.scalar(
        select(Candidate).where(
            Candidate.id == cid,
            Candidate.company_id == ctx.company_id,
            Candidate.deleted_at.is_(None),
        )
    )
    if not cand:
        raise NotFoundError("Candidate not found")
    if body.full_name is not None:
        cand.full_name = strip_control_chars(body.full_name).strip()
    if body.email is not None:
        cand.email = str(body.email)
    if body.phone is not None:
        cand.phone = strip_control_chars(body.phone).strip()
    if body.status is not None:
        cand.status = body.status
    db.commit()
    db.refresh(cand)
    return {"id": str(cand.id), "full_name": cand.full_name, "email": cand.email, "phone": cand.phone, "status": cand.status}


@router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate(
    candidate_id: str,
    hard: bool = Query(default=False),
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager")),
    db: Session = Depends(get_db),
):
    cid = parse_uuid(candidate_id, "candidate")
    cand = db.scalar(select(Candidate).where(Candidate.id == cid, Candidate.company_id == ctx.company_id))
    if not cand:
        raise NotFoundError("Candidate not found")

    active_iv = db.scalar(
        select(Interview).where(
            Interview.candidate_id == cand.id,
            Interview.status.in_(["in_progress", "consent"]),
        )
    )
    if active_iv:
        raise ConflictError("Cannot delete candidate while an interview is in progress")

    if hard:
        resumes = db.scalars(select(Resume).where(Resume.candidate_id == cand.id)).all()
        storage = StorageService()
        for r in resumes:
            storage.delete_object(r.storage_path)
        db.delete(cand)
    else:
        cand.deleted_at = utcnow()
        cand.status = "deleted"

    db.add(
        ActivityLog(
            company_id=ctx.company_id,
            actor_id=ctx.user_id,
            actor_type="user",
            action="candidate.deleted",
            entity_type="candidate",
            entity_id=cid,
            metadata_json={"hard": hard},
        )
    )
    db.commit()
    return None
