from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import RequestContext, require_roles
from app.core.errors import NotFoundError
from app.database.session import get_db
from app.models.core import JobPosition
from app.models.interview import Interview
from app.models.ledger import ActivityLog
from app.schemas.api import JobCreateRequest, JobUpdateRequest
from app.services.jd_analyzer import ensure_jd_analysis
from app.utils.ids import parse_uuid
from app.utils.text_clean import strip_control_chars

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _job_dto(job: JobPosition) -> dict:
    return {
        "id": str(job.id),
        "title": job.title,
        "description": job.description,
        "required_skills": job.required_skills,
        "difficulty": job.difficulty,
        "jd_analysis": job.jd_analysis,
        "status": job.status,
        "created_at": job.created_at.isoformat(),
        "updated_at": job.updated_at.isoformat(),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_job(
    body: JobCreateRequest,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    job = JobPosition(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        title=strip_control_chars(body.title).strip(),
        description=strip_control_chars(body.description).strip(),
        required_skills=[strip_control_chars(s).strip() for s in body.required_skills if s.strip()],
        difficulty=body.difficulty,
    )
    db.add(job)
    db.flush()
    db.add(
        ActivityLog(
            company_id=ctx.company_id,
            actor_id=ctx.user_id,
            actor_type="user",
            action="job.created",
            entity_type="job_position",
            entity_id=job.id,
        )
    )
    db.commit()
    db.refresh(job)
    return _job_dto(job)


@router.get("")
def list_jobs(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    stmt = select(JobPosition).where(JobPosition.company_id == ctx.company_id)
    if status_filter:
        stmt = stmt.where(JobPosition.status == status_filter)
    rows = db.scalars(stmt.order_by(JobPosition.created_at.desc())).all()
    total = len(rows)
    items = [_job_dto(j) for j in rows[(page - 1) * page_size : page * page_size]]
    return {"items": items, "page": page, "page_size": page_size, "total": total}


@router.get("/{job_id}")
def get_job(
    job_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    jid = parse_uuid(job_id, "job")
    job = db.scalar(select(JobPosition).where(JobPosition.id == jid, JobPosition.company_id == ctx.company_id))
    if not job:
        raise NotFoundError("Job position not found")
    return _job_dto(job)


@router.patch("/{job_id}")
def update_job(
    job_id: str,
    body: JobUpdateRequest,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    jid = parse_uuid(job_id, "job")
    job = db.scalar(select(JobPosition).where(JobPosition.id == jid, JobPosition.company_id == ctx.company_id))
    if not job:
        raise NotFoundError("Job position not found")

    if body.title is not None:
        job.title = strip_control_chars(body.title).strip()
    if body.description is not None:
        new_desc = strip_control_chars(body.description).strip()
        if new_desc != job.description:
            job.description = new_desc
            job.jd_analysis = None
            job.jd_hash = None
    if body.required_skills is not None:
        job.required_skills = [strip_control_chars(s).strip() for s in body.required_skills if s.strip()]
        job.jd_analysis = None
        job.jd_hash = None
    if body.difficulty is not None:
        job.difficulty = body.difficulty
    if body.status is not None:
        job.status = body.status

    db.commit()
    db.refresh(job)
    return _job_dto(job)


@router.post("/{job_id}/analyze", status_code=status.HTTP_202_ACCEPTED)
def analyze_job(
    job_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    jid = parse_uuid(job_id, "job")
    analysis = ensure_jd_analysis(db, company_id=ctx.company_id, user_id=ctx.user_id, job_id=jid)
    return {"status": "analyzed", "jd_analysis": analysis}


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(
    job_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager")),
    db: Session = Depends(get_db),
):
    jid = parse_uuid(job_id, "job")
    job = db.scalar(select(JobPosition).where(JobPosition.id == jid, JobPosition.company_id == ctx.company_id))
    if not job:
        raise NotFoundError("Job position not found")
    iv_cnt = int(db.scalar(select(func.count(Interview.id)).where(Interview.job_id == job.id)) or 0)
    if iv_cnt > 0:
        job.status = "archived"
    else:
        db.delete(job)
    db.commit()
    return None
