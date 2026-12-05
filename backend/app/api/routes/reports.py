from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import RequestContext, require_roles
from app.core.errors import NotFoundError, ValidationError
from app.database.session import get_db
from app.models.interview import Interview
from app.services.report_service import generate_and_store_report, get_report
from app.utils.ids import parse_uuid

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/{interview_id}")
def get_interview_report(
    interview_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    return get_report(db, company_id=ctx.company_id, interview_id=parse_uuid(interview_id, "interview"))


@router.post("/{interview_id}/regenerate", status_code=status.HTTP_202_ACCEPTED)
def regenerate_report(
    interview_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager")),
    db: Session = Depends(get_db),
):
    iid = parse_uuid(interview_id, "interview")
    iv = db.scalar(select(Interview).where(Interview.id == iid, Interview.company_id == ctx.company_id))
    if not iv:
        raise NotFoundError("Interview not found")
    rep = generate_and_store_report(db, interview_id=iid, force=True)
    return {"status": "ready", "overall_score": rep.get("overall_score")}


@router.get("/{interview_id}/export")
def export_report(
    interview_id: str,
    format: str = Query(default="json"),
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    if format not in {"json"}:
        raise ValidationError("Only format=json is supported in MVP")
    data = get_report(db, company_id=ctx.company_id, interview_id=parse_uuid(interview_id, "interview"))
    return Response(
        content=json.dumps(data, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="report-{interview_id}.json"'},
    )
