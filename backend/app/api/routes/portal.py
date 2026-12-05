from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.database.session import get_db
from app.schemas.api import ConsentRequest, DeletionRequestBody, PortalAnswerRequest, PortalEndRequest
from app.services.interview_service import (
    portal_deletion_request,
    portal_end_early,
    portal_get_info,
    portal_get_state,
    portal_start_interview,
    portal_submit_answer,
    portal_submit_consent,
)
from app.utils.ids import parse_uuid

router = APIRouter(prefix="/api/portal/interview", tags=["portal"])


def _set_portal_headers(response: Response) -> None:
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"


@router.get("/{token}")
@limiter.limit("60/minute")
def get_portal_interview(token: str, request: Request, response: Response, db: Session = Depends(get_db)):
    _set_portal_headers(response)
    return portal_get_info(db, token=token)


@router.post("/{token}/consent")
@limiter.limit("30/minute")
def submit_consent(token: str, body: ConsentRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    _set_portal_headers(response)
    return portal_submit_consent(db, token=token, accepted=body.accepted)


@router.post("/{token}/start")
@limiter.limit("20/minute")
def start_interview(token: str, request: Request, response: Response, db: Session = Depends(get_db)):
    _set_portal_headers(response)
    return portal_start_interview(db, token=token)


@router.get("/{token}/state")
@limiter.limit("60/minute")
def get_state(token: str, request: Request, response: Response, db: Session = Depends(get_db)):
    _set_portal_headers(response)
    return portal_get_state(db, token=token)


@router.post("/{token}/answer")
@limiter.limit("30/10minutes")
def submit_answer(
    token: str,
    body: PortalAnswerRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    _set_portal_headers(response)
    qid = parse_uuid(body.question_id, "question")
    return portal_submit_answer(
        db,
        token=token,
        question_id=qid,
        answer_text=body.answer,
        client_message_id=body.client_message_id,
    )


@router.post("/{token}/end")
@limiter.limit("10/minute")
def end_interview(token: str, body: PortalEndRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    _set_portal_headers(response)
    return portal_end_early(db, token=token, reason=body.reason)


@router.post("/{token}/deletion-request", status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("5/hour")
def request_deletion(
    token: str,
    body: DeletionRequestBody,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    _set_portal_headers(response)
    portal_deletion_request(db, token=token, message=body.message)
    return {"status": "received"}
