from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import RequestContext, require_roles
from app.database.session import get_db
from app.schemas.api import (
    CompareInterviewsRequest,
    InterviewCreateRequest,
    InterviewLinkRequest,
    RecruiterDecisionRequest,
)
from app.services.interview_service import (
    cancel_interview,
    compare_interviews,
    create_interview,
    generate_candidate_link,
    get_interview_claims,
    get_interview_detail,
    list_interviews,
    prepare_interview_plan,
    record_recruiter_decision,
)
from app.utils.ids import parse_uuid

router = APIRouter(prefix="/api/interviews", tags=["interviews"])


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def create_interview_endpoint(
    body: InterviewCreateRequest,
    background_tasks: BackgroundTasks,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    res = create_interview(
        db,
        company_id=ctx.company_id,
        user_id=ctx.user_id,
        candidate_id=parse_uuid(body.candidate_id, "candidate"),
        resume_id=parse_uuid(body.resume_id, "resume"),
        job_id=parse_uuid(body.job_id, "job"),
        config=body.config.model_dump(),
    )
    iid = parse_uuid(res["interview_id"], "interview")
    background_tasks.add_task(prepare_interview_plan, iid, actor_user_id=ctx.user_id)
    return res


@router.get("")
def list_interviews_endpoint(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    job_id: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    jid = parse_uuid(job_id, "job") if job_id else None
    return list_interviews(db, company_id=ctx.company_id, status=status_filter, job_id=jid, page=page, page_size=page_size)


@router.post("/compare")
def compare_interviews_endpoint(
    body: CompareInterviewsRequest,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    ids = [parse_uuid(i, "interview") for i in body.interview_ids]
    return compare_interviews(db, company_id=ctx.company_id, interview_ids=ids)


@router.get("/{interview_id}")
def get_interview_endpoint(
    interview_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    return get_interview_detail(db, company_id=ctx.company_id, interview_id=parse_uuid(interview_id, "interview"))


@router.post("/{interview_id}/link")
def issue_interview_link(
    interview_id: str,
    body: Optional[InterviewLinkRequest] = None,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    return generate_candidate_link(
        db,
        company_id=ctx.company_id,
        user_id=ctx.user_id,
        interview_id=parse_uuid(interview_id, "interview"),
        expiry_days=body.expiry_days if body else None,
    )


@router.get("/{interview_id}/claims")
def get_claims_map(
    interview_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    return get_interview_claims(db, company_id=ctx.company_id, interview_id=parse_uuid(interview_id, "interview"))


@router.post("/{interview_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
def cancel_interview_endpoint(
    interview_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    cancel_interview(db, company_id=ctx.company_id, user_id=ctx.user_id, interview_id=parse_uuid(interview_id, "interview"))
    return None


@router.patch("/{interview_id}/decision")
def update_recruiter_decision(
    interview_id: str,
    body: RecruiterDecisionRequest,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    return record_recruiter_decision(
        db,
        company_id=ctx.company_id,
        user_id=ctx.user_id,
        interview_id=parse_uuid(interview_id, "interview"),
        decision=body.recruiter_decision,
        notes=body.recruiter_notes,
    )
