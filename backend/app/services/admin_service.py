from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import httpx
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.agents.providers.router import ProviderRouter
from app.core.config import get_settings
from app.core.errors import ConflictError, NotFoundError
from app.models.candidate import Candidate, Resume
from app.models.core import Company, CompanyMember, Profile
from app.models.interview import CandidateClaim, Interview, InterviewReport
from app.models.ledger import ActivityLog, PlatformSetting, TokenUsage
from app.services.token_usage_manager import build_usage_report


def get_admin_dashboard(db: Session) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    d7 = now - timedelta(days=7)
    d30 = now - timedelta(days=30)

    companies = int(db.scalar(select(func.count(Company.id))) or 0)
    users = int(db.scalar(select(func.count(Profile.id))) or 0)
    recruiters = int(db.scalar(select(func.count(CompanyMember.id)).where(CompanyMember.status == "active")) or 0)
    candidates = int(db.scalar(select(func.count(Candidate.id)).where(Candidate.deleted_at.is_(None))) or 0)
    interviews_total = int(db.scalar(select(func.count(Interview.id))) or 0)
    interviews_active = int(
        db.scalar(select(func.count(Interview.id)).where(Interview.status.in_(["in_progress", "consent", "ready"]))) or 0
    )
    active_7d = int(db.scalar(select(func.count(Profile.id)).where(Profile.last_sign_in_at >= d7)) or 0)
    active_30d = int(db.scalar(select(func.count(Profile.id)).where(Profile.last_sign_in_at >= d30)) or 0)
    storage_bytes = int(db.scalar(select(func.coalesce(func.sum(Resume.size_bytes), 0))) or 0)

    today_calls = db.scalars(select(TokenUsage).where(TokenUsage.created_at >= day_start)).all()
    tokens_today = sum(c.input_tokens + c.output_tokens for c in today_calls)
    errors_today = sum(1 for c in today_calls if not c.success)
    cap_row = db.get(PlatformSetting, "global_daily_token_cap")
    global_cap = int(cap_row.value) if cap_row else get_settings().GLOBAL_DAILY_TOKEN_CAP

    return {
        "companies": companies,
        "users": users,
        "recruiters": recruiters,
        "candidates": candidates,
        "interviews_total": interviews_total,
        "interviews_active": interviews_active,
        "active_users_7d": active_7d,
        "active_users_30d": active_30d,
        "storage_used_bytes": storage_bytes,
        "storage_quota_bytes": 1024 * 1024 * 1024,
        "ai_calls_today": len(today_calls),
        "tokens_today": tokens_today,
        "global_daily_token_cap": global_cap,
        "error_rate_today": round(errors_today / len(today_calls), 4) if today_calls else 0.0,
    }


def list_admin_companies(db: Session, *, q: str = "", status: Optional[str] = None, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
    stmt = select(Company)
    if q:
        stmt = stmt.where(Company.name.ilike(f"%{q}%"))
    if status:
        stmt = stmt.where(Company.status == status)
    rows = db.scalars(stmt.order_by(Company.created_at.desc())).all()
    total = len(rows)
    sliced = rows[(page - 1) * page_size : page * page_size]

    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    items = []
    for c in sliced:
        m_cnt = int(db.scalar(select(func.count(CompanyMember.id)).where(CompanyMember.company_id == c.id)) or 0)
        iv_cnt = int(db.scalar(select(func.count(Interview.id)).where(Interview.company_id == c.id)) or 0)
        tok_month = int(
            db.scalar(
                select(func.coalesce(func.sum(TokenUsage.input_tokens + TokenUsage.output_tokens), 0)).where(
                    TokenUsage.company_id == c.id, TokenUsage.created_at >= month_start
                )
            )
            or 0
        )
        items.append({
            "id": str(c.id),
            "name": c.name,
            "slug": c.slug,
            "plan": c.plan,
            "status": c.status,
            "members_count": m_cnt,
            "interviews_count": iv_cnt,
            "monthly_tokens_used": tok_month,
            "monthly_token_budget": c.monthly_token_budget,
            "created_at": c.created_at.isoformat(),
        })
    return {"items": items, "page": page, "page_size": page_size, "total": total}


def get_admin_company_detail(db: Session, *, company_id: uuid.UUID) -> Dict[str, Any]:
    c = db.get(Company, company_id)
    if not c:
        raise NotFoundError("Company not found")
    members = db.execute(
        select(CompanyMember, Profile)
        .outerjoin(Profile, Profile.id == CompanyMember.user_id)
        .where(CompanyMember.company_id == company_id)
    ).all()
    usage = build_usage_report(db, company_id=company_id, days=30)
    return {
        "id": str(c.id),
        "name": c.name,
        "slug": c.slug,
        "plan": c.plan,
        "status": c.status,
        "monthly_token_budget": c.monthly_token_budget,
        "max_resumes": c.max_resumes,
        "created_at": c.created_at.isoformat(),
        "members": [
            {
                "id": str(m.id),
                "user_id": str(m.user_id),
                "full_name": p.full_name if p else None,
                "email": p.email if p else m.invited_email,
                "role": m.role,
                "status": m.status,
            }
            for m, p in members
        ],
        "usage": usage,
    }


def set_company_status(db: Session, *, company_id: uuid.UUID, admin_id: uuid.UUID, status: str, reason: str) -> Dict[str, Any]:
    c = db.get(Company, company_id)
    if not c:
        raise NotFoundError("Company not found")
    before = c.status
    c.status = status
    db.add(
        ActivityLog(
            company_id=c.id,
            actor_id=admin_id,
            actor_type="user",
            action="admin.company_status_changed",
            entity_type="company",
            entity_id=c.id,
            metadata_json={"before": before, "after": status, "reason": reason},
        )
    )
    db.commit()
    return {"id": str(c.id), "status": c.status}


def list_admin_users(db: Session, *, q: str = "", status: Optional[str] = None, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
    stmt = select(Profile)
    if q:
        stmt = stmt.where((Profile.full_name.ilike(f"%{q}%")) | (Profile.email.ilike(f"%{q}%")))
    if status:
        stmt = stmt.where(Profile.status == status)
    rows = db.scalars(stmt.order_by(Profile.created_at.desc())).all()
    total = len(rows)
    sliced = rows[(page - 1) * page_size : page * page_size]

    items = []
    for p in sliced:
        mem = db.execute(
            select(CompanyMember, Company)
            .join(Company, Company.id == CompanyMember.company_id)
            .where(CompanyMember.user_id == p.id)
        ).first()
        items.append({
            "id": str(p.id),
            "full_name": p.full_name,
            "email": p.email,
            "platform_role": p.platform_role,
            "status": p.status,
            "company_name": mem[1].name if mem else None,
            "company_role": mem[0].role if mem else None,
            "last_sign_in_at": p.last_sign_in_at.isoformat() if p.last_sign_in_at else None,
            "created_at": p.created_at.isoformat(),
        })
    return {"items": items, "page": page, "page_size": page_size, "total": total}


def set_user_status(db: Session, *, target_user_id: uuid.UUID, admin_id: uuid.UUID, status: str, reason: str) -> Dict[str, Any]:
    p = db.get(Profile, target_user_id)
    if not p:
        raise NotFoundError("User not found")
    if p.platform_role == "platform_admin" and status == "suspended":
        admin_cnt = int(
            db.scalar(
                select(func.count(Profile.id)).where(Profile.platform_role == "platform_admin", Profile.status == "active")
            )
            or 0
        )
        if admin_cnt <= 1:
            raise ConflictError("Cannot suspend the last remaining active platform admin")

    before = p.status
    p.status = status

    # Sync ban/unban to Supabase Auth Admin API when configured
    cfg = get_settings()
    if cfg.SUPABASE_SERVICE_ROLE_KEY and "example.supabase.co" not in cfg.SUPABASE_URL:
        try:
            url = f"{cfg.SUPABASE_URL.rstrip('/')}/auth/v1/admin/users/{target_user_id}"
            headers = {
                "Authorization": f"Bearer {cfg.SUPABASE_SERVICE_ROLE_KEY}",
                "apikey": cfg.SUPABASE_SERVICE_ROLE_KEY,
            }
            ban_dur = "876000h" if status == "suspended" else "none"
            with httpx.Client(timeout=10) as client:
                client.put(url, headers=headers, json={"ban_duration": ban_dur})
        except Exception:
            pass

    db.add(
        ActivityLog(
            actor_id=admin_id,
            actor_type="user",
            action="admin.user_status_changed",
            entity_type="profile",
            entity_id=p.id,
            metadata_json={"before": before, "after": status, "reason": reason},
        )
    )
    db.commit()
    return {"id": str(p.id), "status": p.status}


def list_admin_interviews_metadata(db: Session, *, status: Optional[str] = None, company_id: Optional[uuid.UUID] = None, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
    """Metadata only — intentionally excludes transcripts, answers, and resume content."""
    stmt = select(Interview)
    if status:
        stmt = stmt.where(Interview.status == status)
    if company_id:
        stmt = stmt.where(Interview.company_id == company_id)
    rows = db.scalars(stmt.order_by(Interview.created_at.desc())).all()
    total = len(rows)
    sliced = rows[(page - 1) * page_size : page * page_size]

    items = []
    for iv in sliced:
        comp = db.get(Company, iv.company_id)
        rep = db.scalar(select(InterviewReport).where(InterviewReport.interview_id == iv.id))
        items.append({
            "id": str(iv.id),
            "company_id": str(iv.company_id),
            "company_name": comp.name if comp else None,
            "status": iv.status,
            "overall_score": float(rep.overall_score) if (rep and rep.overall_score is not None) else None,
            "tokens_used": iv.tokens_used,
            "created_at": iv.created_at.isoformat(),
            "completed_at": iv.completed_at.isoformat() if iv.completed_at else None,
        })
    return {"items": items, "page": page, "page_size": page_size, "total": total}


def get_admin_analytics(db: Session, *, days: int = 30) -> Dict[str, Any]:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    profiles = db.scalars(select(Profile).where(Profile.created_at >= since)).all()
    interviews = db.scalars(select(Interview).where(Interview.created_at >= since)).all()
    reports = db.scalars(select(InterviewReport).where(InterviewReport.generated_at >= since)).all()
    claims = db.scalars(select(CandidateClaim)).all()

    signups_by_day: Dict[str, int] = {}
    for p in profiles:
        k = p.created_at.strftime("%Y-%m-%d")
        signups_by_day[k] = signups_by_day.get(k, 0) + 1

    iv_by_day: Dict[str, int] = {}
    for iv in interviews:
        k = iv.created_at.strftime("%Y-%m-%d")
        iv_by_day[k] = iv_by_day.get(k, 0) + 1

    completed = sum(1 for iv in interviews if iv.status in {"completed", "report_ready"})
    completion_rate = round(completed / len(interviews), 3) if interviews else 0.0
    avg_score = round(sum(float(r.overall_score or 0) for r in reports) / len(reports), 1) if reports else 0.0

    return {
        "signups_by_day": [{"date": k, "count": v} for k, v in sorted(signups_by_day.items())],
        "interviews_by_day": [{"date": k, "count": v} for k, v in sorted(iv_by_day.items())],
        "completion_rate": completion_rate,
        "avg_score": avg_score,
        "claim_status_distribution": {
            "UNVERIFIED": sum(1 for c in claims if c.status == "UNVERIFIED"),
            "VERIFIED": sum(1 for c in claims if c.status == "VERIFIED"),
            "WEAK": sum(1 for c in claims if c.status == "WEAK"),
            "CONTRADICTION": sum(1 for c in claims if c.status == "CONTRADICTION"),
        },
        "funnel": {
            "resumes_uploaded": int(db.scalar(select(func.count(Resume.id))) or 0),
            "interviews_planned": len(interviews),
            "interviews_started": sum(1 for iv in interviews if iv.started_at is not None),
            "interviews_completed": completed,
            "reports_generated": len(reports),
        },
    }


def get_ai_errors(db: Session, *, limit: int = 50) -> Dict[str, Any]:
    rows = db.scalars(
        select(TokenUsage).where(TokenUsage.success.is_(False)).order_by(TokenUsage.created_at.desc()).limit(limit)
    ).all()
    grouped: Dict[str, int] = {}
    for r in rows:
        key = f"{r.provider}:{r.error_code or 'UNKNOWN'}"
        grouped[key] = grouped.get(key, 0) + 1
    return {
        "grouped": [{"key": k, "count": v} for k, v in grouped.items()],
        "recent": [
            {
                "id": r.id,
                "operation": r.operation,
                "provider": r.provider,
                "model": r.model,
                "error_code": r.error_code,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    }


def get_system_health(db: Session) -> Dict[str, Any]:
    cfg = get_settings()
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    router = ProviderRouter(cfg)
    storage_bytes = int(db.scalar(select(func.coalesce(func.sum(Resume.size_bytes), 0))) or 0)
    return {
        "version": cfg.APP_VERSION,
        "db": "ok" if db_ok else "error",
        "storage": "ok",
        "storage_used_bytes": storage_bytes,
        "storage_quota_bytes": 1024 * 1024 * 1024,
        "ai_providers": router.available_provider_names(),
        "circuit_breakers": router.breaker.snapshot(),
    }


def get_platform_settings(db: Session) -> Dict[str, Any]:
    rows = db.scalars(select(PlatformSetting)).all()
    return {r.key: r.value for r in rows}


def update_platform_settings(db: Session, *, admin_id: uuid.UUID, updates: Dict[str, Any]) -> Dict[str, Any]:
    before = get_platform_settings(db)
    for k, v in updates.items():
        if v is None:
            continue
        row = db.get(PlatformSetting, k)
        if row:
            row.value = v
            row.updated_by = admin_id
        else:
            db.add(PlatformSetting(key=k, value=v, updated_by=admin_id))
    db.add(
        ActivityLog(
            actor_id=admin_id,
            actor_type="user",
            action="admin.settings_updated",
            entity_type="platform_settings",
            metadata_json={"before": before, "after": updates},
        )
    )
    db.commit()
    return get_platform_settings(db)


def list_admin_activity(db: Session, *, action: Optional[str] = None, page: int = 1, page_size: int = 30) -> Dict[str, Any]:
    stmt = select(ActivityLog)
    if action:
        stmt = stmt.where(ActivityLog.action.ilike(f"%{action}%"))
    rows = db.scalars(stmt.order_by(ActivityLog.created_at.desc())).all()
    total = len(rows)
    sliced = rows[(page - 1) * page_size : page * page_size]
    return {
        "items": [
            {
                "id": log_entry.id,
                "company_id": str(log_entry.company_id) if log_entry.company_id else None,
                "actor_id": str(log_entry.actor_id) if log_entry.actor_id else None,
                "actor_type": log_entry.actor_type,
                "action": log_entry.action,
                "entity_type": log_entry.entity_type,
                "entity_id": str(log_entry.entity_id) if log_entry.entity_id else None,
                "metadata": log_entry.metadata_json,
                "created_at": log_entry.created_at.isoformat(),
            }
            for log_entry in sliced
        ],
        "page": page,
        "page_size": page_size,
        "total": total,
    }
