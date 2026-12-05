from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import RequestContext, require_roles
from app.database.session import get_db
from app.services.notification_service import list_notifications, mark_all_read, mark_notification_read
from app.utils.ids import parse_uuid

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("")
def get_notifications(
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    return list_notifications(db, company_id=ctx.company_id, user_id=ctx.user_id)


@router.post("/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
def read_one(
    notification_id: str,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    mark_notification_read(db, notification_id=parse_uuid(notification_id, "notification"), user_id=ctx.user_id)
    return None


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
def read_all(
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    mark_all_read(db, company_id=ctx.company_id, user_id=ctx.user_id)
    return None
