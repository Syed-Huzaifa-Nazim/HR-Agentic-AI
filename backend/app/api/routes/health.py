from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_platform_admin
from app.core.config import get_settings
from app.database.session import get_db
from app.models.core import Profile
from app.services.admin_service import get_system_health

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    return {"status": "ok", "version": get_settings().APP_VERSION}


@router.get("/health/deep")
def deep_health(_admin: Profile = Depends(require_platform_admin), db: Session = Depends(get_db)):
    return get_system_health(db)
