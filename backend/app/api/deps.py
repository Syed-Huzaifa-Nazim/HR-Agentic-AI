from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from typing import Callable, Dict, Optional, Tuple

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.security import verify_jwt_token
from app.database.session import get_db
from app.models.core import Company, CompanyMember, Profile
from app.services.auth_service import get_or_sync_profile

bearer_scheme = HTTPBearer(auto_error=False)

# 60-second in-memory status cache per user/company (invalidated by admin suspension)
_STATUS_CACHE: Dict[str, Tuple[float, str, str]] = {}
_CACHE_TTL_S = 60.0


def invalidate_status_cache(key_prefix: Optional[str] = None) -> None:
    if key_prefix is None:
        _STATUS_CACHE.clear()
    else:
        for k in list(_STATUS_CACHE.keys()):
            if key_prefix in k:
                _STATUS_CACHE.pop(k, None)


@dataclass
class RequestContext:
    user_id: uuid.UUID
    email: Optional[str]
    full_name: str
    platform_role: str
    company_id: uuid.UUID
    company_name: str
    role: str
    profile: Profile


def get_current_profile(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Profile:
    if not creds or not creds.credentials:
        raise UnauthorizedError("Missing Bearer token")
    claims = verify_jwt_token(creds.credentials, settings)
    sub = claims.get("sub")
    if not sub:
        raise UnauthorizedError("Token missing subject claim")
    try:
        user_id = uuid.UUID(str(sub))
    except Exception as exc:
        raise UnauthorizedError("Invalid subject UUID in token") from exc

    email = claims.get("email")
    meta = claims.get("user_metadata") or {}
    full_name = meta.get("full_name") or ""
    profile = get_or_sync_profile(db, user_id=user_id, email=email, full_name=full_name)
    if profile.status != "active":
        raise ForbiddenError("Account has been suspended", code="ACCOUNT_SUSPENDED")
    return profile


def get_request_context(
    profile: Profile = Depends(get_current_profile),
    x_company_id: Optional[str] = Header(default=None, alias="X-Company-Id"),
    db: Session = Depends(get_db),
) -> RequestContext:
    cache_key = f"{profile.id}:{x_company_id or 'default'}"
    cached = _STATUS_CACHE.get(cache_key)
    now = time.monotonic()

    stmt = (
        select(CompanyMember, Company)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(CompanyMember.user_id == profile.id, CompanyMember.status == "active")
    )
    if x_company_id:
        try:
            cid = uuid.UUID(x_company_id)
            stmt = stmt.where(CompanyMember.company_id == cid)
        except Exception as exc:
            raise ForbiddenError("Invalid company header") from exc

    row = db.execute(stmt.order_by(CompanyMember.created_at.asc())).first()
    if not row:
        raise ForbiddenError("No active company membership found", code="NO_COMPANY_MEMBERSHIP")

    member, company = row
    if profile.status != "active" or member.status != "active" or company.status != "active":
        _STATUS_CACHE.pop(cache_key, None)
        raise ForbiddenError("Account or company has been suspended", code="ACCOUNT_SUSPENDED")

    if cached and (now - cached[0]) < _CACHE_TTL_S:
        if cached[1] != "active" or cached[2] != "active":
            raise ForbiddenError("Account or company has been suspended", code="ACCOUNT_SUSPENDED")
    else:
        _STATUS_CACHE[cache_key] = (now, profile.status, company.status)

    return RequestContext(
        user_id=profile.id,
        email=profile.email,
        full_name=profile.full_name or "",
        platform_role=profile.platform_role,
        company_id=company.id,
        company_name=company.name,
        role=member.role,
        profile=profile,
    )


def require_roles(*roles: str) -> Callable[[RequestContext], RequestContext]:
    def _checker(ctx: RequestContext = Depends(get_request_context)) -> RequestContext:
        if ctx.role not in roles:
            raise ForbiddenError("Insufficient role permissions for this action")
        return ctx

    return _checker


def require_platform_admin(profile: Profile = Depends(get_current_profile)) -> Profile:
    if profile.platform_role != "platform_admin":
        raise ForbiddenError("Platform administrator access required")
    return profile
