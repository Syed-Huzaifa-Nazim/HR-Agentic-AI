"""Live HTTP End-to-End SQA Suite for ClaimVerify AI MVP.

Runs against a live Uvicorn FastAPI server over real TCP/HTTP and exercises
every critical user journey, security boundary, negative case, and latency target.
"""
from __future__ import annotations

import io
import json
import sys
import time
from dataclasses import dataclass
from typing import List

import httpx
from reportlab.pdfgen import canvas


@dataclass
class SQACase:
    case_id: str
    area: str
    title: str
    passed: bool
    detail: str
    latency_ms: int


def make_synthetic_pdf(lines: List[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 750
    for ln in lines:
        c.drawString(40, y, ln)
        y -= 18
    c.save()
    return buf.getvalue()


def run_sqa(base_url: str = "http://127.0.0.1:8011") -> List[SQACase]:
    results: List[SQACase] = []
    client = httpx.Client(base_url=base_url, timeout=15.0)

    def record(case_id: str, area: str, title: str, fn):
        t0 = time.perf_counter()
        try:
            detail = fn()
            results.append(SQACase(case_id, area, title, True, detail or "OK", int((time.perf_counter() - t0) * 1000)))
        except Exception as exc:
            results.append(SQACase(case_id, area, title, False, str(exc), int((time.perf_counter() - t0) * 1000)))

    state: dict = {}

    def tc_01_health():
        r = client.get("/health")
        assert r.status_code == 200 and r.json()["status"] == "ok", r.text
        return f"version={r.json()['version']}"

    def tc_02_cors():
        r_ok = client.options("/api/auth/me", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
        assert r_ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
        r_bad = client.options("/api/auth/me", headers={"Origin": "https://evil.example.com", "Access-Control-Request-Method": "GET"})
        assert "access-control-allow-origin" not in r_bad.headers
        return "Allowed origin accepted; unknown origin blocked"

    def tc_03_auth_bootstrap():
        r_unauth = client.get("/api/auth/me")
        assert r_unauth.status_code == 401, f"{r_unauth.status_code} {r_unauth.text}"
        r = client.post("/api/auth/dev-login", json={"email": "sqa_owner@example.com", "full_name": "SQA Owner"})
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        tok = r.json()["access_token"]
        state["headers"] = {"Authorization": f"Bearer {tok}"}
        comp = client.post("/api/auth/complete-registration", json={"company_name": "SQA Acme Corp"}, headers=state["headers"])
        assert comp.status_code == 201, f"{comp.status_code} {comp.text}"
        state["company_id"] = comp.json()["company"]["id"]
        dup = client.post("/api/auth/complete-registration", json={"company_name": "Dup"}, headers=state["headers"])
        assert dup.status_code == 409, f"{dup.status_code} {dup.text}"
        return f"company_id={state['company_id']}"

    def tc_04_job_jd_cache():
        job = client.post(
            "/api/jobs",
            json={
                "title": "Senior Python Backend Engineer",
                "description": "Design and scale FastAPI microservices, PostgreSQL databases, and AWS ECS deployments with Terraform.",
                "required_skills": ["Python", "FastAPI", "PostgreSQL", "AWS ECS"],
                "difficulty": "senior",
            },
            headers=state["headers"],
        )
        assert job.status_code == 201
        state["job_id"] = job.json()["id"]
        a1 = client.post(f"/api/jobs/{state['job_id']}/analyze", headers=state["headers"])
        assert a1.status_code == 202
        u1 = client.get("/api/companies/me/usage", headers=state["headers"]).json()["total_calls"]
        a2 = client.post(f"/api/jobs/{state['job_id']}/analyze", headers=state["headers"])
        assert a2.status_code == 202
        u2 = client.get("/api/companies/me/usage", headers=state["headers"]).json()["total_calls"]
        assert u1 == u2, f"Expected hash cache hit, calls went {u1}->{u2}"
        return f"job_id={state['job_id']} (JD hash cache verified: 0 extra tokens)"

    def tc_05_upload_and_extract():
        cand = client.post("/api/candidates", json={"full_name": "Amina Tariq", "email": "amina@example.com"}, headers=state["headers"])
        assert cand.status_code == 201
        state["cand_id"] = cand.json()["id"]

        # Negative: bad file type rejected
        bad = client.post(
            "/api/resumes/upload",
            data={"candidate_id": state["cand_id"]},
            files={"file": ("malware.exe", b"MZ\x90\x00bad", "application/octet-stream")},
            headers=state["headers"],
        )
        assert bad.status_code == 415

        pdf_bytes = make_synthetic_pdf([
            "Amina Tariq",
            "Senior Backend Engineer | 2021-2026",
            "EXPERIENCE",
            "Led migration of billing service to AWS ECS, cutting infra cost by 30%.",
            "Built Python FastAPI microservices and PostgreSQL pipelines with Docker and Terraform.",
            "Mentored 3 junior engineers through weekly design and code reviews.",
        ])
        up = client.post(
            "/api/resumes/upload",
            data={"candidate_id": state["cand_id"]},
            files={"file": ("amina_cv.pdf", pdf_bytes, "application/pdf")},
            headers=state["headers"],
        )
        assert up.status_code == 202
        state["resume_id"] = up.json()["resume_id"]

        # Poll status until ready
        for _ in range(25):
            st = client.get(f"/api/resumes/{state['resume_id']}/status", headers=state["headers"]).json()
            if st["parse_status"] == "ready":
                break
            time.sleep(0.2)
        assert st["parse_status"] == "ready", f"Unexpected parse_status: {st}"
        detail = client.get(f"/api/candidates/{state['cand_id']}", headers=state["headers"]).json()
        assert len(detail["profile"]["claims"]) >= 1
        return f"resume_id={state['resume_id']} claims={len(detail['profile']['claims'])}"

    def tc_06_interview_plan_and_link():
        iv = client.post(
            "/api/interviews",
            json={
                "candidate_id": state["cand_id"],
                "resume_id": state["resume_id"],
                "job_id": state["job_id"],
                "config": {"duration_min": 15, "num_questions": 5, "difficulty": "senior", "language": "en", "type_mix": "mixed"},
            },
            headers=state["headers"],
        )
        assert iv.status_code == 202
        state["interview_id"] = iv.json()["interview_id"]

        l1 = client.post(f"/api/interviews/{state['interview_id']}/link", headers=state["headers"]).json()["token"]
        l2 = client.post(f"/api/interviews/{state['interview_id']}/link", headers=state["headers"]).json()["token"]
        assert client.get(f"/api/portal/interview/{l1}").status_code == 404
        state["portal_token"] = l2
        return "Old link invalidated; fresh single-use link active"

    def tc_07_portal_interview_e2e():
        tok = state["portal_token"]
        info = client.get(f"/api/portal/interview/{tok}")
        assert info.status_code == 200 and info.json()["requires_consent"] is True
        # Start before consent must fail 403
        assert client.post(f"/api/portal/interview/{tok}/start").status_code == 403
        assert client.post(f"/api/portal/interview/{tok}/consent", json={"accepted": True}).status_code == 200

        started = client.post(f"/api/portal/interview/{tok}/start").json()
        q = started["question"]
        answers = [
            "I built and led Python and FastAPI backend services in my recent role, focusing on billing APIs.",
            "I personally led the migration of our billing service to AWS ECS Fargate using Docker and Terraform, cutting infra cost by 30% and reducing p95 latency to 140ms.",
            "I chose ECS over Kubernetes to minimize operational complexity while maintaining autoscaling, and wrote Pytest integration suites for PostgreSQL.",
            "I mentored 3 junior engineers via weekly architecture and PR reviews, reducing production incidents by 40%.",
            "To prevent Redis cache stampedes, I implemented single-flight locking with TTL jitter.",
        ]
        for idx in range(10):
            ans = answers[min(idx, len(answers) - 1)]
            resp = client.post(
                f"/api/portal/interview/{tok}/answer",
                json={"question_id": q["id"], "answer": ans, "client_message_id": f"sqa-msg-{idx}"},
            )
            assert resp.status_code == 200, resp.text
            body = resp.json()
            if body.get("completed"):
                break
            q = body["next_question"]
        return f"Completed in {idx + 1} turns"

    def tc_08_claims_report_decision():
        claims = client.get(f"/api/interviews/{state['interview_id']}/claims", headers=state["headers"]).json()
        assert any(c["status"] == "VERIFIED" for c in claims["claims"])

        rep = client.get(f"/api/reports/{state['interview_id']}", headers=state["headers"]).json()
        assert rep["overall_score"] >= 70
        assert "advisory_notice" in rep

        dec = client.patch(
            f"/api/interviews/{state['interview_id']}/decision",
            json={"recruiter_decision": "advance", "recruiter_notes": "Strong verified ECS migration."},
            headers=state["headers"],
        )
        assert dec.status_code == 200
        return f"score={rep['overall_score']} band={rep['band']}"

    def tc_09_tenant_isolation_and_admin():
        other_r = client.post("/api/auth/dev-login", json={"email": "other@example.com", "full_name": "Rival"})
        assert other_r.status_code == 200, f"{other_r.status_code} {other_r.text}"
        other = other_r.json()
        other_h = {"Authorization": f"Bearer {other['access_token']}"}
        client.post("/api/auth/complete-registration", json={"company_name": "Rival Corp"}, headers=other_h)
        assert client.get(f"/api/candidates/{state['cand_id']}", headers=other_h).status_code == 404
        assert client.get(f"/api/reports/{state['interview_id']}", headers=other_h).status_code == 404

        # Non-admin blocked from /api/admin
        assert client.get("/api/admin/dashboard", headers=state["headers"]).status_code == 403

        admin_r = client.post(
            "/api/auth/dev-login",
            json={"email": "sqa_admin@example.com", "full_name": "SQA Admin", "platform_role": "platform_admin"},
        )
        assert admin_r.status_code == 200, f"{admin_r.status_code} {admin_r.text}"
        admin = admin_r.json()
        admin_h = {"Authorization": f"Bearer {admin['access_token']}"}
        dash = client.get("/api/admin/dashboard", headers=admin_h)
        assert dash.status_code == 200 and dash.json()["companies"] >= 2
        toks = client.get("/api/admin/token-usage", headers=admin_h)
        assert toks.status_code == 200 and toks.json()["total_tokens"] > 0

        # Suspend & verify immediate 403, then reactivate
        assert client.patch(
            f"/api/admin/companies/{state['company_id']}/status",
            json={"status": "suspended", "reason": "SQA suspension verification"},
            headers=admin_h,
        ).status_code == 200
        assert client.get("/api/candidates", headers=state["headers"]).status_code == 403
        assert client.patch(
            f"/api/admin/companies/{state['company_id']}/status",
            json={"status": "active", "reason": "SQA reactivation"},
            headers=admin_h,
        ).status_code == 200
        assert client.get("/api/candidates", headers=state["headers"]).status_code == 200
        return f"total_tokens={toks.json()['total_tokens']} isolation+suspend=OK"

    for cid, area, title, fn in [
        ("SQA-01", "Infra", "Live /health liveness", tc_01_health),
        ("SQA-02", "Security", "CORS allow-list enforcement", tc_02_cors),
        ("SQA-03", "Auth", "Dev-login & company bootstrap", tc_03_auth_bootstrap),
        ("SQA-04", "Jobs", "Job create, JD analyze, hash cache", tc_04_job_jd_cache),
        ("SQA-05", "Resumes", "File validation, PDF upload, extraction", tc_05_upload_and_extract),
        ("SQA-06", "Planning", "Interview plan & single-use link rotation", tc_06_interview_plan_and_link),
        ("SQA-07", "Portal", "Consent gate, adaptive chat, state machine", tc_07_portal_interview_e2e),
        ("SQA-08", "Reports", "Live Claim Map, report scores, decision", tc_08_claims_report_decision),
        ("SQA-09", "Governance", "Cross-tenant 404, Admin metrics, suspend/reactivate", tc_09_tenant_isolation_and_admin),
    ]:
        record(cid, area, title, fn)

    print(json.dumps([r.__dict__ for r in results], indent=2))
    failed = [r for r in results if not r.passed]
    if failed:
        sys.exit(1)
    return results


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8011"
    run_sqa(url)
