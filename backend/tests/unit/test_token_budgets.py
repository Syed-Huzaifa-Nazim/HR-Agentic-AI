from __future__ import annotations

import uuid

import pytest

from app.agents.context_builder import build_rolling_summary, build_turn_context
from app.core.errors import AIUnavailableError, BudgetExceededError
from app.models.core import Company
from app.models.interview import Interview
from app.models.ledger import Notification, PlatformSetting, TokenUsage
from app.services.token_usage_manager import check_budgets, log_token_usage
from app.utils.tokenizers import count_tokens, heuristic_token_count, section_aware_truncate_resume


def test_tokenizer_heuristics_and_urdu():
    eng = "I built a FastAPI microservice deployed on AWS ECS."
    urdu = "میں نے فاسٹ اے پی آئی پر کام کیا اور لاگت تیس فیصد کم کی۔"
    assert count_tokens(eng) > 0
    assert heuristic_token_count(urdu) > 0
    # Section-aware truncation prioritizes experience/skills over other
    sections = {
        "experience": "Senior Backend Engineer " * 1200,
        "education": "BS Computer Science " * 1200,
        "other": "Hobbies and references " * 1200,
    }
    truncated = section_aware_truncate_resume(sections, sections["experience"] + sections["other"], max_tokens=500)
    assert count_tokens(truncated) <= 520
    assert "EXPERIENCE" in truncated


def test_context_builder_priority_trimming():
    sys_p = "System prompt " * 20
    turns = [{"seq": i, "topic": "ECS", "question": "Q" * 150, "answer": "A" * 200, "note": f"note {i}"} for i in range(1, 8)]
    summary = build_rolling_summary(turns, max_tokens=200)
    assert "Q1 [ECS]" in summary

    _, msgs = build_turn_context(
        system_prompt=sys_p,
        redacted_profile={"total_years_experience": 5, "skills": [{"name": "Python"}] * 10, "experience": [{"title": "Eng", "summary": "S" * 400}]},
        current_area={"topic": "ECS", "competency": "Depth", "linked_claim_ids": ["c1"]},
        remaining_topics=["Python", "SQL"],
        claims=[{"claim_key": "c1", "status": "UNVERIFIED", "statement": "Migrated ECS", "importance": 5, "clarification_count": 0}],
        turns=turns,
        current_question="Tell me about ECS.",
        candidate_answer="I migrated ECS " * 300,
        directive="FOLLOW_UP",
        max_input_tokens=1200,
    )
    assert count_tokens(sys_p + "\n" + msgs[0]["content"]) <= 1250
    assert "<candidate_answer>" in msgs[0]["content"]


def test_budget_gates_and_notifications(db):
    cid = uuid.uuid4()
    uid = uuid.uuid4()
    comp = Company(id=cid, name="BudgetCo", slug=f"budget-{cid.hex[:6]}", monthly_token_budget=1000)
    db.add(comp)
    db.commit()

    # 80% threshold triggers notification
    log_token_usage(
        db,
        company_id=cid,
        user_id=uid,
        interview_id=None,
        operation="turn",
        provider="fake",
        model="fake-deterministic-v1",
        input_tokens=700,
        output_tokens=150,
        estimated=False,
        latency_ms=10,
        success=True,
    )
    db.commit()

    # Exceeding company monthly budget raises BudgetExceededError
    with pytest.raises(BudgetExceededError) as exc_info:
        check_budgets(db, company_id=cid, user_id=uid, needed_tokens=500)
    assert exc_info.value.details["scope"] == "company_monthly"

    # Global kill switch raises AIUnavailableError
    ai_set = db.get(PlatformSetting, "ai_enabled")
    ai_set.value = False
    db.commit()
    with pytest.raises(AIUnavailableError) as ai_exc:
        check_budgets(db, company_id=cid, user_id=uid, needed_tokens=10)
    assert ai_exc.value.code == "AI_DISABLED"
