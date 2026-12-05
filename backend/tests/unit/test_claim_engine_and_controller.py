from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.agents.claim_engine import apply_claim_rules
from app.agents.controller import decide_next_action
from app.agents.providers.base import AIProvider, AIResult
from app.agents.providers.router import ProviderRouter
from app.agents.redactor import build_redacted_profile
from app.core.errors import AIUnavailableError, RateLimitedError
from app.schemas.ai.turn import TurnOutput


def test_claim_rule_restated_resume_sentence_downgraded():
    res = apply_claim_rules(
        claim_state={"claim_key": "c1", "statement": "Led migration of billing service to AWS ECS", "clarification_count": 0},
        proposal={
            "claim_id": "c1",
            "proposed_status": "VERIFIED",
            "signals": ["named_tools", "own_role_stated"],
            "evidence_quote": "Led migration of billing service to AWS ECS",
            "explanation": "Matches resume",
        },
        answer_text="Yes, I led migration of billing service to AWS ECS.",
        answer_quality="adequate",
    )
    assert res is not None
    assert res.new_status == "WEAK"
    assert "insufficient specific evidence" in res.status_reason


def test_claim_rule_fabricated_quote_downgraded():
    res = apply_claim_rules(
        claim_state={"claim_key": "c1", "statement": "Built distributed cache", "clarification_count": 0},
        proposal={
            "claim_id": "c1",
            "proposed_status": "VERIFIED",
            "signals": ["named_tools", "concrete_numbers"],
            "evidence_quote": "I reduced Redis p99 latency to 2ms",
            "explanation": "Strong metrics",
        },
        answer_text="We worked on caching things with the team.",
        answer_quality="vague",
    )
    assert res is not None
    assert res.new_status == "WEAK"


def test_claim_rule_verified_requires_two_signals_and_real_quote():
    ans = "I personally migrated our billing service to AWS ECS Fargate using Terraform, cutting monthly compute cost by 30%."
    res = apply_claim_rules(
        claim_state={"claim_key": "c1", "statement": "Migrated billing to AWS ECS cutting cost 30%", "clarification_count": 0},
        proposal={
            "claim_id": "c1",
            "proposed_status": "VERIFIED",
            "signals": ["named_tools", "concrete_numbers", "own_role_stated"],
            "evidence_quote": "migrated our billing service to AWS ECS Fargate using Terraform, cutting monthly compute cost by 30%",
            "explanation": "Detailed personal role, tools, and metric.",
        },
        answer_text=ans,
        answer_quality="strong",
    )
    assert res is not None
    assert res.new_status == "VERIFIED"
    assert res.effect == "supports"


def test_claim_rule_contradiction_requires_prior_clarification():
    ans = "Actually we only handled 50 requests a day, not 10M."
    # First occurrence: clarification_count == 0 -> must stay WEAK and set needs_clarification
    first = apply_claim_rules(
        claim_state={"claim_key": "c1", "statement": "Led ML platform serving 10M predictions/day", "clarification_count": 0},
        proposal={
            "claim_id": "c1",
            "proposed_status": "CONTRADICTION",
            "signals": ["concrete_numbers"],
            "evidence_quote": "only handled 50 requests a day",
            "resume_quote": "serving 10M predictions/day",
            "explanation": "Scale differs significantly",
        },
        answer_text=ans,
        answer_quality="adequate",
    )
    assert first is not None
    assert first.new_status == "WEAK"
    assert first.needs_clarification is True

    # After clarification question was asked (clarification_count == 1) -> accepted as CONTRADICTION
    second = apply_claim_rules(
        claim_state={"claim_key": "c1", "statement": "Led ML platform serving 10M predictions/day", "clarification_count": 1},
        proposal={
            "claim_id": "c1",
            "proposed_status": "CONTRADICTION",
            "signals": ["concrete_numbers"],
            "evidence_quote": "only handled 50 requests a day",
            "resume_quote": "serving 10M predictions/day",
            "explanation": "Confirmed smaller scale after clarification.",
        },
        answer_text=ans,
        answer_quality="adequate",
    )
    assert second is not None
    assert second.new_status == "CONTRADICTION"
    assert second.effect == "contradicts"


def test_controller_state_machine_transitions():
    plan = {
        "areas": [
            {"topic": "Warmup", "linked_claim_ids": [], "max_turns": 1},
            {"topic": "ECS", "linked_claim_ids": ["c1"], "max_turns": 2},
            {"topic": "Python", "linked_claim_ids": ["c2"], "max_turns": 2},
        ],
        "max_turns": 10,
    }
    claims = [
        {"claim_key": "c1", "status": "UNVERIFIED", "needs_clarification": False, "clarification_count": 0},
        {"claim_key": "c2", "status": "UNVERIFIED", "needs_clarification": False, "clarification_count": 0},
    ]
    # Warmup moves to topic 1
    d1, st1, _ = decide_next_action(
        state={"phase": "WARMUP", "topic_idx": 0, "turns": 0, "min_turns": 5},
        plan=plan,
        claims=claims,
        answer_quality="adequate",
        suggested_next="NEXT_TOPIC",
        interview_budget_exhausted=False,
        deadline=datetime.now(timezone.utc) + timedelta(minutes=10),
    )
    assert d1 == "NEXT_TOPIC"
    assert st1["topic_idx"] == 1

    # Needs clarification takes priority
    claims[0]["needs_clarification"] = True
    d2, _, target = decide_next_action(
        state=st1,
        plan=plan,
        claims=claims,
        answer_quality="adequate",
        suggested_next="NEXT_TOPIC",
        interview_budget_exhausted=False,
        deadline=None,
    )
    assert d2 == "CLARIFY"
    assert target == "c1"

    # Budget exhaustion forces WRAP_UP
    claims[0]["needs_clarification"] = False
    d3, _, _ = decide_next_action(
        state=st1,
        plan=plan,
        claims=claims,
        answer_quality="strong",
        suggested_next="NEXT_TOPIC",
        interview_budget_exhausted=True,
        deadline=None,
    )
    assert d3 == "WRAP_UP"


def test_redactor_strips_pii_institutions_and_employers():
    raw_profile = {
        "headline": "Senior Engineer at MegaCorp",
        "total_years_experience": 4.0,
        "skills": [{"name": "Python", "evidence_refs": ["exp:1"]}],
        "experience": [
            {
                "id": "exp:1",
                "title": "Lead Engineer",
                "company": "MegaCorp",
                "start": "2022-01",
                "end": "present",
                "summary": "John Doe built APIs at MegaCorp. Contact john@example.com or +1-555-0199.",
                "achievements": ["Led team at MegaCorp"],
            }
        ],
        "projects": [],
        "education": [{"degree": "BS", "field": "CS", "institution": "MIT", "year": "2020"}],
        "claims": [{"id": "c1", "statement": "Built APIs at MegaCorp", "category": "role", "importance": 5, "source_ref": "exp:1", "why_verify": ""}],
        "gaps_flags": [],
        "pii_entities": ["John Doe", "MegaCorp", "MIT"],
    }
    redacted = build_redacted_profile(raw_profile, candidate_pii={"full_name": "John Doe", "email": "john@example.com", "phone": "+1-555-0199"})
    dumped = str(redacted)
    assert "John Doe" not in dumped
    assert "john@example.com" not in dumped
    assert "MegaCorp" not in dumped
    assert "MIT" not in dumped
    assert redacted["experience"][0]["company"] == "Company A"


def test_provider_router_fallback_and_circuit_breaker():
    class RateLimitStub(AIProvider):
        name = "rl_stub"
        default_model = "m1"

        def complete_json(self, **kwargs):
            raise RateLimitedError("429")

    class BrokenJsonThenOkStub(AIProvider):
        name = "ok_stub"
        default_model = "m2"

        def __init__(self):
            self.calls = 0

        def complete_json(self, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return AIResult(data={}, raw_text="not json", input_tokens=10, output_tokens=5, estimated=False, model="m2", latency_ms=5, provider="ok_stub")
            return AIResult(
                data={
                    "evaluation": {"answer_quality": "adequate", "rubric": {}, "note": "ok"},
                    "claim_updates": [],
                    "suggested_next": "NEXT_TOPIC",
                    "next_message": "Thanks! Tell me more.",
                },
                raw_text="{}",
                input_tokens=10,
                output_tokens=10,
                estimated=False,
                model="m2",
                latency_ms=5,
                provider="ok_stub",
            )

    from app.core.config import Settings

    s = Settings(AI_PROVIDER_CHAIN_TURN="rl_stub,ok_stub", AI_FAKE_PROVIDER=False)
    router = ProviderRouter(
        settings=s,
        custom_providers={"rl_stub": (RateLimitStub(), None), "ok_stub": (BrokenJsonThenOkStub(), None)},
    )
    router.breaker._failures.clear()
    router.breaker._open_until.clear()

    res = router.run(
        task="turn",
        system="sys",
        messages=[{"role": "user", "content": "hi"}],
        schema=TurnOutput,
        max_output_tokens=100,
    )
    assert res.provider == "ok_stub"
    assert res.data["next_message"] == "Thanks! Tell me more."
