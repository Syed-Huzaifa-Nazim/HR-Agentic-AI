from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import RequestContext, require_roles
from app.database.session import get_db
from app.schemas.api import CompanyUpdateRequest
from app.services.company_service import get_company_me, update_company_me
from app.services.token_usage_manager import build_usage_report

router = APIRouter(prefix="/api/companies", tags=["companies"])


@router.get("/me")
def get_my_company(
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    return get_company_me(db, company_id=ctx.company_id)


@router.patch("/me")
def patch_my_company(
    body: CompanyUpdateRequest,
    ctx: RequestContext = Depends(require_roles("owner")),
    db: Session = Depends(get_db),
):
    return update_company_me(db, company_id=ctx.company_id, actor_id=ctx.user_id, name=body.name)


@router.get("/me/usage")
def get_my_company_usage(
    days: int = Query(default=30, ge=1, le=90),
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager")),
    db: Session = Depends(get_db),
):
    return build_usage_report(db, company_id=ctx.company_id, days=days)
