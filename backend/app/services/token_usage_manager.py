from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AIUnavailableError, BudgetExceededError
from app.models.core import Company
from app.models.interview import Interview
from app.models.ledger import PlatformSetting, TokenUsage
from app.services.notification_service import notify_company_roles
from app.utils.time import ensure_utc
from app.utils.tokenizers import count_tokens

TASK_LIMITS: Dict[str, Dict[str, int]] = {
    "extraction": {"max_input": 6500, "max_output": 1800},
    "jd": {"max_input": 3000, "max_output": 900},
    "plan": {"max_input": 3500, "max_output": 1200},
    "turn": {"max_input": 3000, "max_output": 500},
    "report": {"max_input": 5000, "max_output": 2000},
}

# Shadow prices per 1M tokens (USD) to forecast paid cost while operating on free tiers
SHADOW_PRICES_PER_1M: Dict[str, tuple[float, float]] = {
    "gemini-2.5-flash": (0.15, 0.60),
    "llama-3.1-8b-instant": (0.05, 0.08),
    "llama-3.3-70b-versatile": (0.59, 0.79),
    "fake-deterministic-v1": (0.10, 0.40),
}

USER_DAILY_TOKEN_CAP = 150000


def compute_shadow_cost(model: str, in_tokens: int, out_tokens: int) -> float:
    pin, pout = SHADOW_PRICES_PER_1M.get(model or "", (0.15, 0.60))
    return round((in_tokens * pin + out_tokens * pout) / 1_000_000.0, 6)


def _get_setting(db: Session, key: str, default: Any) -> Any:
    row = db.get(PlatformSetting, key)
    return row.value if row is not None else default


def check_budgets(
    db: Session,
    *,
    company_id: uuid.UUID,
    user_id: Optional[uuid.UUID] = None,
    interview: Optional[Interview] = None,
    needed_tokens: int = 0,
    allow_running_grace: bool = False,
    settings: Optional[Settings] = None,
) -> Dict[str, Any]:
    """Check all 5 budget gates: global kill switch/daily, company monthly, user daily, interview cap."""
    cfg = settings or get_settings()
    ai_enabled = _get_setting(db, "ai_enabled", True)
    if ai_enabled is False or str(ai_enabled).lower() == "false":
        raise AIUnavailableError("AI features are currently paused by platform administrator", code="AI_DISABLED")

    now = datetime.now(timezone.utc)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # 1. Global daily cap
    global_cap = int(_get_setting(db, "global_daily_token_cap", cfg.GLOBAL_DAILY_TOKEN_CAP))
    global_used = int(
        db.scalar(
            select(func.coalesce(func.sum(TokenUsage.input_tokens + TokenUsage.output_tokens), 0)).where(
                TokenUsage.created_at >= day_start
            )
        )
        or 0
    )
    if global_used + needed_tokens > global_cap:
        raise BudgetExceededError(
            "Platform daily AI token allowance reached",
            details={"scope": "global_daily", "used": global_used, "cap": global_cap},
        )

    # 2. Company monthly budget (10% grace if finishing an already-running interview)
    company = db.get(Company, company_id)
    comp_budget = int(company.monthly_token_budget if company else cfg.COMPANY_MONTHLY_TOKEN_BUDGET)
    comp_used = int(
        db.scalar(
            select(func.coalesce(func.sum(TokenUsage.input_tokens + TokenUsage.output_tokens), 0)).where(
                TokenUsage.company_id == company_id,
                TokenUsage.created_at >= month_start,
            )
        )
        or 0
    )
    effective_comp_cap = int(comp_budget * 1.10) if allow_running_grace else comp_budget
    if comp_used + needed_tokens > effective_comp_cap:
        notify_company_roles(
            db,
            company_id=company_id,
            roles=["owner", "hr_manager"],
            notif_type="budget_100",
            title="Monthly AI token budget reached",
            body="Your company has reached 100% of its monthly AI token allowance.",
            link="/app/settings/usage",
        )
        db.commit()
        raise BudgetExceededError(
            "Monthly AI allowance reached for your company",
            details={"scope": "company_monthly", "used": comp_used, "budget": comp_budget},
        )

    # 3. Per-user daily cap
    if user_id is not None:
        user_used = int(
            db.scalar(
                select(func.coalesce(func.sum(TokenUsage.input_tokens + TokenUsage.output_tokens), 0)).where(
                    TokenUsage.user_id == user_id,
                    TokenUsage.created_at >= day_start,
                )
            )
            or 0
        )
        if user_used + needed_tokens > USER_DAILY_TOKEN_CAP:
            raise BudgetExceededError(
                "Daily user AI token allowance reached",
                details={"scope": "user_daily", "used": user_used, "cap": USER_DAILY_TOKEN_CAP},
            )

    # 4. Per-interview cap
    interview_exhausted = False
    if interview is not None:
        int_budget = int(interview.token_budget or cfg.DEFAULT_INTERVIEW_TOKEN_BUDGET)
        if int(interview.tokens_used or 0) + needed_tokens > int_budget:
            interview_exhausted = True

    return {
        "allowed": not interview_exhausted,
        "interview_exhausted": interview_exhausted,
        "company_used": comp_used,
        "company_budget": comp_budget,
        "global_used": global_used,
        "global_cap": global_cap,
    }


def log_token_usage(
    db: Session,
    *,
    company_id: uuid.UUID,
    user_id: Optional[uuid.UUID],
    interview_id: Optional[uuid.UUID],
    operation: str,
    provider: str,
    model: str,
    input_tokens: int,
    output_tokens: int,
    estimated: bool,
    latency_ms: int,
    success: bool,
    error_code: Optional[str] = None,
) -> TokenUsage:
    shadow = compute_shadow_cost(model, input_tokens, output_tokens)
    row = TokenUsage(
        company_id=company_id,
        user_id=user_id,
        interview_id=interview_id,
        operation=operation,
        provider=provider,
        model=model,
        input_tokens=max(0, int(input_tokens)),
        output_tokens=max(0, int(output_tokens)),
        estimated=estimated,
        shadow_cost_usd=shadow,
        latency_ms=latency_ms,
        success=success,
        error_code=error_code,
    )
    db.add(row)

    total_call = max(0, int(input_tokens)) + max(0, int(output_tokens))
    if interview_id is not None:
        iv = db.get(Interview, interview_id)
        if iv is not None:
            iv.tokens_used = int(iv.tokens_used or 0) + total_call

    # Soft warning at 80% company monthly budget
    company = db.get(Company, company_id)
    if company:
        month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        used = int(
            db.scalar(
                select(func.coalesce(func.sum(TokenUsage.input_tokens + TokenUsage.output_tokens), 0)).where(
                    TokenUsage.company_id == company_id,
                    TokenUsage.created_at >= month_start,
                )
            )
            or 0
        ) + total_call
        if used >= int(company.monthly_token_budget * 0.8) and (used - total_call) < int(company.monthly_token_budget * 0.8):
            notify_company_roles(
                db,
                company_id=company_id,
                roles=["owner", "hr_manager"],
                notif_type="budget_80",
                title="AI token usage reached 80% of monthly budget",
                body=f"Used {used:,} of {company.monthly_token_budget:,} tokens this month.",
                link="/app/settings/usage",
            )
    db.flush()
    return row


def estimate_call_tokens(task: str, text: str) -> int:
    limits = TASK_LIMITS.get(task, {"max_input": 3000, "max_output": 500})
    return count_tokens(text) + limits["max_output"]


def build_usage_report(
    db: Session,
    *,
    company_id: Optional[uuid.UUID] = None,
    days: int = 30,
) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=days)
    stmt = select(TokenUsage).where(TokenUsage.created_at >= since)
    if company_id is not None:
        stmt = stmt.where(TokenUsage.company_id == company_id)
    rows = db.scalars(stmt.order_by(TokenUsage.created_at.asc())).all()

    total_in = sum(r.input_tokens for r in rows)
    total_out = sum(r.output_tokens for r in rows)
    total_tokens = total_in + total_out
    shadow_total = round(sum(float(r.shadow_cost_usd or 0) for r in rows), 4)
    failures = sum(1 for r in rows if not r.success)
    estimated_cnt = sum(1 for r in rows if r.estimated)
    latencies = sorted(r.latency_ms for r in rows if r.latency_ms is not None)
    p50 = latencies[len(latencies) // 2] if latencies else 0
    p95 = latencies[min(len(latencies) - 1, int(len(latencies) * 0.95))] if latencies else 0

    by_day: Dict[str, int] = {}
    by_op: Dict[str, int] = {}
    by_model: Dict[str, int] = {}
    by_company: Dict[str, int] = {}
    for r in rows:
        tot = r.input_tokens + r.output_tokens
        day_k = r.created_at.strftime("%Y-%m-%d")
        by_day[day_k] = by_day.get(day_k, 0) + tot
        by_op[r.operation] = by_op.get(r.operation, 0) + tot
        m_key = f"{r.provider}/{r.model or 'default'}"
        by_model[m_key] = by_model.get(m_key, 0) + tot
        cid = str(r.company_id)
        by_company[cid] = by_company.get(cid, 0) + tot

    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_tokens = sum((r.input_tokens + r.output_tokens) for r in rows if ensure_utc(r.created_at) >= day_start)
    global_cap = int(_get_setting(db, "global_daily_token_cap", get_settings().GLOBAL_DAILY_TOKEN_CAP))

    return {
        "total_calls": len(rows),
        "total_input_tokens": total_in,
        "total_output_tokens": total_out,
        "total_tokens": total_tokens,
        "today_tokens": today_tokens,
        "global_daily_cap": global_cap,
        "shadow_cost_usd": shadow_total,
        "error_rate": round(failures / len(rows), 4) if rows else 0.0,
        "estimated_share": round(estimated_cnt / len(rows), 4) if rows else 0.0,
        "p50_latency_ms": p50,
        "p95_latency_ms": p95,
        "by_day": [{"date": k, "tokens": v} for k, v in sorted(by_day.items())],
        "by_operation": [{"operation": k, "tokens": v} for k, v in by_op.items()],
        "by_model": [{"model": k, "tokens": v} for k, v in by_model.items()],
        "top_companies": sorted(
            [{"company_id": k, "tokens": v} for k, v in by_company.items()],
            key=lambda x: x["tokens"],
            reverse=True,
        )[:10],
    }
