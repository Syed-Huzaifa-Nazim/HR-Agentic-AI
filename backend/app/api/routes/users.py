from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import RequestContext, require_roles
from app.database.session import get_db
from app.schemas.api import TeamInviteRequest, TeamMemberUpdateRequest
from app.services.user_service import invite_member, list_team_members, update_member
from app.utils.ids import parse_uuid

router = APIRouter(prefix="/api/team", tags=["team"])


@router.get("")
def get_team(
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager")),
    db: Session = Depends(get_db),
):
    return {"items": list_team_members(db, company_id=ctx.company_id)}


@router.post("/invite", status_code=status.HTTP_201_CREATED)
def invite_team_member(
    body: TeamInviteRequest,
    ctx: RequestContext = Depends(require_roles("owner", "hr_manager")),
    db: Session = Depends(get_db),
):
    return invite_member(
        db,
        company_id=ctx.company_id,
        actor_id=ctx.user_id,
        actor_role=ctx.role,
        email=str(body.email),
        role=body.role,
    )


@router.patch("/{member_id}")
def patch_team_member(
    member_id: str,
    body: TeamMemberUpdateRequest,
    ctx: RequestContext = Depends(require_roles("owner")),
    db: Session = Depends(get_db),
):
    mid = parse_uuid(member_id, "member")
    return update_member(
        db,
        company_id=ctx.company_id,
        actor_id=ctx.user_id,
        member_id=mid,
        role=body.role,
        status=body.status,
    )
