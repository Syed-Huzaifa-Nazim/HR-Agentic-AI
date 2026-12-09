from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.models.core import Company, CompanyMember, Profile
from app.models.invite import CompanyInvite
from app.models.ledger import ActivityLog, PlatformSetting
from app.utils.ids import slugify
from app.utils.time import utcnow


def get_or_sync_profile(
    db: Session,
    *,
    user_id: uuid.UUID,
    email: Optional[str],
    full_name: str,
) -> Profile:
    profile = db.get(Profile, user_id)
    if profile is None:
        profile = Profile(
            id=user_id,
            full_name=full_name or (email.split("@")[0] if email else "User"),
            email=email,
            platform_role="user",
            status="active",
            last_sign_in_at=utcnow(),
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    else:
        changed = False
        if email and profile.email != email:
            profile.email = email
            changed = True
        if full_name and not profile.full_name:
            profile.full_name = full_name
            changed = True
        profile.last_sign_in_at = utcnow()
        if changed:
            db.commit()
        else:
            db.commit()
    return profile


def get_me_payload(db: Session, *, profile: Profile) -> Dict[str, Any]:
    rows = db.execute(
        select(CompanyMember, Company)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(CompanyMember.user_id == profile.id, CompanyMember.status == "active")
    ).all()

    memberships: List[Dict[str, Any]] = []
    for m, c in rows:
        memberships.append({
            "member_id": str(m.id),
            "company_id": str(c.id),
            "company_name": c.name,
            "company_status": c.status,
            "role": m.role,
        })

    return {
        "user": {
            "id": str(profile.id),
            "email": profile.email,
            "full_name": profile.full_name,
        },
        "platform_role": profile.platform_role,
        "status": profile.status,
        "memberships": memberships,
        "active_company_id": memberships[0]["company_id"] if memberships else None,
    }


def _normalized_email(profile: Profile) -> str:
    return (profile.email or "").strip().lower()


def list_pending_invites(db: Session, *, profile: Profile) -> List[Dict[str, Any]]:
    """Pending team invitations addressed to the signed-in user's email."""
    email = _normalized_email(profile)
    if not email:
        return []
    rows = db.execute(
        select(CompanyInvite, Company)
        .join(Company, Company.id == CompanyInvite.company_id)
        .where(
            CompanyInvite.email == email,
            CompanyInvite.status == "pending",
            Company.status == "active",
        )
        .order_by(CompanyInvite.created_at.asc())
    ).all()
    return [
        {"company_id": str(inv.company_id), "company_name": company.name, "role": inv.role}
        for inv, company in rows
    ]


def _accept_invite(db: Session, *, profile: Profile, company_id: uuid.UUID) -> Dict[str, Any]:
    invite = db.scalar(
        select(CompanyInvite).where(
            CompanyInvite.company_id == company_id,
            CompanyInvite.email == _normalized_email(profile),
            CompanyInvite.status == "pending",
        )
    )
    if invite is None:
        raise NotFoundError("No pending invitation found for this account", code="INVITE_NOT_FOUND")
    company = db.get(Company, company_id)
    if company is None or company.status != "active":
        raise ForbiddenError("This company is not accepting new members")

    member = CompanyMember(
        company_id=company.id,
        user_id=profile.id,
        role=invite.role,
        status="active",
        invited_email=profile.email,
    )
    db.add(member)
    invite.status = "accepted"
    invite.accepted_at = utcnow()
    db.flush()
    db.add(
        ActivityLog(
            company_id=company.id,
            actor_id=profile.id,
            actor_type="user",
            action="team.invite_accepted",
            entity_type="company_member",
            entity_id=member.id,
            metadata_json={"email": profile.email, "role": invite.role},
        )
    )
    db.commit()
    db.refresh(company)
    db.refresh(member)
    return {
        "company": {"id": str(company.id), "name": company.name, "slug": company.slug, "plan": company.plan},
        "membership": {"id": str(member.id), "role": member.role},
    }


def complete_registration(
    db: Session,
    *,
    profile: Profile,
    company_name: Optional[str] = None,
    invite_company_id: Optional[uuid.UUID] = None,
) -> Dict[str, Any]:
    """Create a new company (owner) or, when invite_company_id is given, join an invited company."""
    if invite_company_id is not None:
        existing_member = db.scalar(
            select(CompanyMember).where(CompanyMember.user_id == profile.id, CompanyMember.status == "active")
        )
        if existing_member:
            raise ConflictError("User already belongs to a company")
        return _accept_invite(db, profile=profile, company_id=invite_company_id)

    name = (company_name or "").strip()
    if len(name) < 2:
        raise ValidationError("Provide a company name (min 2 characters) or accept a pending invitation")

    reg_setting = db.get(PlatformSetting, "registration_open")
    if reg_setting and (reg_setting.value is False or str(reg_setting.value).lower() == "false"):
        raise ForbiddenError("New company registration is currently closed", code="REGISTRATION_CLOSED")

    existing = db.scalar(
        select(CompanyMember).where(CompanyMember.user_id == profile.id, CompanyMember.status == "active")
    )
    if existing:
        raise ConflictError("User already belongs to a company")

    company = Company(
        name=name,
        slug=slugify(name),
        created_by=profile.id,
    )
    db.add(company)
    db.flush()

    member = CompanyMember(
        company_id=company.id,
        user_id=profile.id,
        role="owner",
        status="active",
        invited_email=profile.email,
    )
    db.add(member)
    db.add(
        ActivityLog(
            company_id=company.id,
            actor_id=profile.id,
            actor_type="user",
            action="company.registered",
            entity_type="company",
            entity_id=company.id,
            metadata_json={"company_name": company.name},
        )
    )
    db.commit()
    db.refresh(company)
    db.refresh(member)

    return {
        "company": {"id": str(company.id), "name": company.name, "slug": company.slug, "plan": company.plan},
        "membership": {"id": str(member.id), "role": member.role},
    }
