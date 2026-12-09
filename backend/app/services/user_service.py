from __future__ import annotations

import uuid
from typing import Any, Dict, List
from urllib.parse import urlencode

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ConflictError, ForbiddenError, NotFoundError
from app.models.core import CompanyMember, Profile
from app.models.invite import CompanyInvite
from app.models.ledger import ActivityLog
from app.utils.time import utcnow


def list_team_members(db: Session, *, company_id: uuid.UUID) -> List[Dict[str, Any]]:
    rows = db.execute(
        select(CompanyMember, Profile)
        .outerjoin(Profile, Profile.id == CompanyMember.user_id)
        .where(CompanyMember.company_id == company_id)
        .order_by(CompanyMember.created_at.asc())
    ).all()
    return [
        {
            "id": str(m.id),
            "user_id": str(m.user_id),
            "full_name": p.full_name if p else None,
            "email": (p.email if p else None) or m.invited_email,
            "role": m.role,
            "status": m.status,
            "created_at": m.created_at.isoformat(),
        }
        for m, p in rows
    ]


def invite_member(
    db: Session,
    *,
    company_id: uuid.UUID,
    actor_id: uuid.UUID,
    actor_role: str,
    email: str,
    role: str,
) -> Dict[str, Any]:
    if actor_role == "hr_manager" and role == "owner":
        raise ForbiddenError("HR Manager cannot invite an owner")

    email = email.strip().lower()
    existing_profile = db.scalar(select(Profile).where(func.lower(Profile.email) == email))
    if existing_profile:
        existing_mem = db.scalar(
            select(CompanyMember).where(
                CompanyMember.company_id == company_id,
                CompanyMember.user_id == existing_profile.id,
            )
        )
        if existing_mem:
            raise ConflictError("User is already a member of this company")
        member = CompanyMember(
            company_id=company_id,
            user_id=existing_profile.id,
            role=role,
            status="active",
            invited_email=email,
        )
        db.add(member)
    else:
        # No account yet: persist a pending invite. It is claimed when this email completes registration.
        invite = db.scalar(
            select(CompanyInvite).where(CompanyInvite.company_id == company_id, CompanyInvite.email == email)
        )
        if invite is None:
            invite = CompanyInvite(company_id=company_id, email=email, role=role, status="pending", invited_by=actor_id)
            db.add(invite)
        else:
            invite.role = role
            invite.status = "pending"
            invite.invited_by = actor_id
            invite.created_at = utcnow()
            invite.accepted_at = None
        query = urlencode({"invited_email": email, "company_id": str(company_id), "role": role})
        invite_link = f"{get_settings().PORTAL_BASE_URL.rstrip('/')}/signup?{query}"
        db.add(
            ActivityLog(
                company_id=company_id,
                actor_id=actor_id,
                actor_type="user",
                action="team.invite_created",
                metadata_json={"email": email, "role": role},
            )
        )
        db.commit()
        return {"invite_link": invite_link, "status": "pending_signup"}

    db.add(
        ActivityLog(
            company_id=company_id,
            actor_id=actor_id,
            actor_type="user",
            action="team.member_added",
            entity_type="company_member",
            entity_id=member.id,
            metadata_json={"email": email, "role": role},
        )
    )
    db.commit()
    invite_link = f"{get_settings().PORTAL_BASE_URL.rstrip('/')}/login"
    return {"invite_link": invite_link, "status": "active", "member_id": str(member.id)}


def update_member(
    db: Session,
    *,
    company_id: uuid.UUID,
    actor_id: uuid.UUID,
    member_id: uuid.UUID,
    role: str | None,
    status: str | None,
) -> Dict[str, Any]:
    member = db.scalar(
        select(CompanyMember).where(CompanyMember.id == member_id, CompanyMember.company_id == company_id)
    )
    if not member:
        raise NotFoundError("Team member not found")

    # Last-owner protection
    if member.role == "owner" and ((role and role != "owner") or (status and status != "active")):
        owner_count = len(
            db.scalars(
                select(CompanyMember).where(
                    CompanyMember.company_id == company_id,
                    CompanyMember.role == "owner",
                    CompanyMember.status == "active",
                )
            ).all()
        )
        if owner_count <= 1:
            raise ConflictError("Cannot demote or disable the last company owner", code="LAST_OWNER")

    if role is not None:
        member.role = role
    if status is not None:
        member.status = status

    db.add(
        ActivityLog(
            company_id=company_id,
            actor_id=actor_id,
            actor_type="user",
            action="team.member_updated",
            entity_type="company_member",
            entity_id=member.id,
            metadata_json={"role": member.role, "status": member.status},
        )
    )
    db.commit()
    db.refresh(member)
    return {"id": str(member.id), "user_id": str(member.user_id), "role": member.role, "status": member.status}
