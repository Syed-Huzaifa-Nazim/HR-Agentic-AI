from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import RequestContext, require_roles
from app.database.session import get_db
from app.services.analytics_service import get_company_dashboard

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def dashboard_summary(
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager", "recruiter")),
    db: Session = Depends(get_db),
):
    return get_company_dashboard(db, company_id=ctx.company_id)
