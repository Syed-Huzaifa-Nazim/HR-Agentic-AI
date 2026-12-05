from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import invalidate_status_cache, require_platform_admin
from app.database.session import get_db
from app.models.core import Profile
from app.schemas.api import PlatformSettingsUpdateRequest, StatusUpdateRequest
from app.services.admin_service import (
    get_admin_analytics,
    get_admin_company_detail,
    get_admin_dashboard,
    get_ai_errors,
    get_platform_settings,
    get_system_health,
    list_admin_activity,
    list_admin_companies,
    list_admin_interviews_metadata,
    list_admin_users,
    set_company_status,
    set_user_status,
    update_platform_settings,
)
from app.services.token_usage_manager import build_usage_report
from app.utils.ids import parse_uuid

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/dashboard")
def admin_dashboard(_admin: Profile = Depends(require_platform_admin), db: Session = Depends(get_db)):
    return get_admin_dashboard(db)


@router.get("/companies")
def admin_companies(
    q: str = Query(default=""),
    status: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _admin: Profile = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    return list_admin_companies(db, q=q, status=status, page=page, page_size=page_size)


@router.get("/companies/{company_id}")
def admin_company_detail(
    company_id: str,
    _admin: Profile = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    return get_admin_company_detail(db, company_id=parse_uuid(company_id, "company"))


@router.patch("/companies/{company_id}/status")
def admin_company_status(
    company_id: str,
    body: StatusUpdateRequest,
    admin: Profile = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    res = set_company_status(
        db,
        company_id=parse_uuid(company_id, "company"),
        admin_id=admin.id,
        status=body.status,
        reason=body.reason,
    )
    invalidate_status_cache()
    return res


@router.get("/users")
def admin_users(
    q: str = Query(default=""),
    status: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _admin: Profile = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    return list_admin_users(db, q=q, status=status, page=page, page_size=page_size)


@router.patch("/users/{user_id}/status")
def admin_user_status(
    user_id: str,
    body: StatusUpdateRequest,
    admin: Profile = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    res = set_user_status(
        db,
        target_user_id=parse_uuid(user_id, "user"),
        admin_id=admin.id,
        status=body.status,
        reason=body.reason,
    )
    invalidate_status_cache(user_id)
    return res


@router.get("/interviews")
def admin_interviews(
    status: Optional[str] = Query(default=None),
    company_id: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _admin: Profile = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    cid = parse_uuid(company_id, "company") if company_id else None
    return list_admin_interviews_metadata(db, status=status, company_id=cid, page=page, page_size=page_size)


@router.get("/analytics")
def admin_analytics(
    days: int = Query(default=30, ge=1, le=90),
    _admin: Profile = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    return get_admin_analytics(db, days=days)


@router.get("/token-usage")
def admin_token_usage(
    days: int = Query(default=30, ge=1, le=90),
    _admin: Profile = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    return build_usage_report(db, days=days)


@router.get("/ai-errors")
def admin_ai_errors(_admin: Profile = Depends(require_platform_admin), db: Session = Depends(get_db)):
    return get_ai_errors(db)


@router.get("/system-health")
def admin_system_health(_admin: Profile = Depends(require_platform_admin), db: Session = Depends(get_db)):
    return get_system_health(db)


@router.get("/settings")
def admin_get_settings(_admin: Profile = Depends(require_platform_admin), db: Session = Depends(get_db)):
    return get_platform_settings(db)


@router.patch("/settings")
def admin_patch_settings(
    body: PlatformSettingsUpdateRequest,
    admin: Profile = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    return update_platform_settings(db, admin_id=admin.id, updates=body.model_dump(exclude_none=True))


@router.get("/activity")
def admin_activity(
    action: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    _admin: Profile = Depends(require_platform_admin),
    db: Session = Depends(get_db),
):
    return list_admin_activity(db, action=action, page=page, page_size=page_size)
