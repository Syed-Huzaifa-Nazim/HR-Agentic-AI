from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, ForbiddenError
from app.models.core import Company, CompanyMember, Profile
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


def complete_registration(
    db: Session,
    *,
    profile: Profile,
    company_name: str,
) -> Dict[str, Any]:
    reg_setting = db.get(PlatformSetting, "registration_open")
    if reg_setting and (reg_setting.value is False or str(reg_setting.value).lower() == "false"):
        raise ForbiddenError("New company registration is currently closed", code="REGISTRATION_CLOSED")

    existing = db.scalar(
        select(CompanyMember).where(CompanyMember.user_id == profile.id, CompanyMember.status == "active")
    )
    if existing:
        raise ConflictError("User already belongs to a company")

    company = Company(
        name=company_name.strip(),
        slug=slugify(company_name),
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
