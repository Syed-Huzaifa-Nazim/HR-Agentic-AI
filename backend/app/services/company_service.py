from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.candidate import Resume
from app.models.core import Company
from app.models.ledger import ActivityLog, TokenUsage


def get_company_me(db: Session, *, company_id: uuid.UUID) -> Dict[str, Any]:
    company = db.get(Company, company_id)
    if not company:
        raise NotFoundError("Company not found")

    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_tokens = int(
        db.scalar(
            select(func.coalesce(func.sum(TokenUsage.input_tokens + TokenUsage.output_tokens), 0)).where(
                TokenUsage.company_id == company_id,
                TokenUsage.created_at >= month_start,
            )
        )
        or 0
    )
    resumes_count = int(
        db.scalar(select(func.count(Resume.id)).where(Resume.company_id == company_id)) or 0
    )

    return {
        "id": str(company.id),
        "name": company.name,
        "slug": company.slug,
        "status": company.status,
        "plan": company.plan,
        "limits": {
            "monthly_token_budget": company.monthly_token_budget,
            "max_resumes": company.max_resumes,
        },
        "usage_summary": {
            "monthly_tokens_used": monthly_tokens,
            "resumes_uploaded": resumes_count,
        },
    }


def update_company_me(
    db: Session,
    *,
    company_id: uuid.UUID,
    actor_id: uuid.UUID,
    name: str,
) -> Dict[str, Any]:
    company = db.get(Company, company_id)
    if not company:
        raise NotFoundError("Company not found")
    old_name = company.name
    company.name = name.strip()
    db.add(
        ActivityLog(
            company_id=company.id,
            actor_id=actor_id,
            actor_type="user",
            action="company.updated",
            entity_type="company",
            entity_id=company.id,
            metadata_json={"before": old_name, "after": company.name},
        )
    )
    db.commit()
    return get_company_me(db, company_id=company_id)
