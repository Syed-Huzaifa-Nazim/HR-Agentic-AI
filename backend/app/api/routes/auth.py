from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_profile
from app.core.config import get_settings
from app.core.errors import ForbiddenError
from app.core.security import create_local_dev_jwt
from app.database.session import get_db
from app.models.core import Profile
from app.models.ledger import ActivityLog
from app.schemas.api import CompleteRegistrationRequest, DevLoginRequest
from app.services.auth_service import (
    complete_registration,
    get_me_payload,
    get_or_sync_profile,
    list_pending_invites,
)
from app.utils.ids import parse_uuid

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/complete-registration", status_code=status.HTTP_201_CREATED)
def complete_company_registration(
    body: CompleteRegistrationRequest,
    profile: Profile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    invite_company_id = parse_uuid(body.invite_company_id, "invitation") if body.invite_company_id else None
    return complete_registration(
        db,
        profile=profile,
        company_name=body.company_name,
        invite_company_id=invite_company_id,
    )


@router.get("/invites")
def pending_invites(profile: Profile = Depends(get_current_profile), db: Session = Depends(get_db)):
    return {"items": list_pending_invites(db, profile=profile)}


@router.get("/me")
def me(profile: Profile = Depends(get_current_profile), db: Session = Depends(get_db)):
    return get_me_payload(db, profile=profile)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(profile: Profile = Depends(get_current_profile), db: Session = Depends(get_db)):
    db.add(ActivityLog(actor_id=profile.id, actor_type="user", action="auth.logout"))
    db.commit()
    return None


@router.post("/dev-login")
def dev_login(body: DevLoginRequest, db: Session = Depends(get_db)):
    """Local development & SQA login endpoint. Strictly disabled unless LOCAL_DEV_AUTH=true outside production."""
    settings = get_settings()
    if not settings.LOCAL_DEV_AUTH or settings.APP_ENV == "production":
        raise ForbiddenError("Local dev login is disabled")

    existing = db.scalar(select(Profile).where(Profile.email == body.email))
    uid = existing.id if existing else uuid.uuid5(uuid.NAMESPACE_DNS, f"dev:{body.email}")
    profile = get_or_sync_profile(db, user_id=uid, email=str(body.email), full_name=body.full_name)
    if existing is None and body.platform_role == "platform_admin":
        profile.platform_role = "platform_admin"
        db.commit()
    token = create_local_dev_jwt(str(profile.id), str(body.email), profile.full_name or body.full_name, settings)
    return {"access_token": token, "token_type": "bearer", "me": get_me_payload(db, profile=profile)}
