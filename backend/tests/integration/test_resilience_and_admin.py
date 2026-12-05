from __future__ import annotations

import io
from reportlab.pdfgen import canvas

from tests.conftest import register_company


def _pdf_bytes(text_lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 750
    for ln in text_lines:
        c.drawString(40, y, ln)
        y -= 18
    c.save()
    return buf.getvalue()


def test_ai_kill_switch_pause_recovery_and_compare(client):
    comp = register_company(client, "ops@example.com", "OpsCo", "Ops Owner")
    headers = comp["headers"]
    admin_res = client.post(
        "/api/auth/dev-login",
        json={"email": "ops_admin@example.com", "full_name": "Admin", "platform_role": "platform_admin"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_res.json()['access_token']}"}

    job = client.post(
        "/api/jobs",
        json={
            "title": "Platform Engineer",
            "description": "Manage Python FastAPI APIs, AWS ECS, PostgreSQL, Docker, and observability systems.",
            "required_skills": ["Python", "AWS ECS", "Docker"],
            "difficulty": "mid",
        },
        headers=headers,
    ).json()

    # Create two candidates and complete/pause interviews
    c1 = client.post("/api/candidates", json={"full_name": "Candidate One"}, headers=headers).json()
    c2 = client.post("/api/candidates", json={"full_name": "Candidate Two"}, headers=headers).json()

    up1 = client.post(
        "/api/resumes/upload",
        data={"candidate_id": c1["id"]},
        files={
            "file": (
                "c1.pdf",
                _pdf_bytes([
                    "Candidate One | Senior Platform Engineer | 2021-2026",
                    "EXPERIENCE",
                    "Led AWS ECS migration reducing infrastructure costs by 25% using Terraform and Docker.",
                    "Built Python FastAPI microservices and PostgreSQL pipelines handling 300k daily requests.",
                    "SKILLS: Python, FastAPI, AWS ECS, Docker, Terraform, PostgreSQL, Redis",
                ]),
                "application/pdf",
            )
        },
        headers=headers,
    ).json()
    up2 = client.post(
        "/api/resumes/upload",
        data={"candidate_id": c2["id"]},
        files={
            "file": (
                "c2.pdf",
                _pdf_bytes([
                    "Candidate Two | Backend Engineer | 2022-2026",
                    "EXPERIENCE",
                    "Built Python FastAPI microservices and PostgreSQL pipelines for internal billing apps.",
                    "Deployed containerized services on AWS ECS with Docker and automated CI/CD workflows.",
                    "SKILLS: Python, FastAPI, PostgreSQL, Docker, AWS ECS, GitHub Actions",
                ]),
                "application/pdf",
            )
        },
        headers=headers,
    ).json()

    iv1 = client.post("/api/interviews", json={"candidate_id": c1["id"], "resume_id": up1["resume_id"], "job_id": job["id"], "config": {"num_questions": 5}}, headers=headers).json()
    iv2 = client.post("/api/interviews", json={"candidate_id": c2["id"], "resume_id": up2["resume_id"], "job_id": job["id"], "config": {"num_questions": 5}}, headers=headers).json()

    tok1 = client.post(f"/api/interviews/{iv1['interview_id']}/link", headers=headers).json()["token"]
    tok2 = client.post(f"/api/interviews/{iv2['interview_id']}/link", headers=headers).json()["token"]

    # Candidate 1 completes via early end + deletion request
    client.post(f"/api/portal/interview/{tok1}/consent", json={"accepted": True})
    q1 = client.post(f"/api/portal/interview/{tok1}/start").json()["question"]
    client.post(
        f"/api/portal/interview/{tok1}/answer",
        json={"question_id": q1["id"], "answer": "I led the AWS ECS migration using Docker and Terraform, saving 25% monthly cost.", "client_message_id": "m1"},
    )
    assert client.post(f"/api/portal/interview/{tok1}/end", json={"reason": "Done early"}).status_code == 200
    assert client.post(f"/api/portal/interview/{tok1}/deletion-request", json={"message": "Please delete after hiring"}).status_code == 202

    # Candidate 2 starts, then admin toggles AI kill switch -> 503 AI_DISABLED -> progress saved -> re-enable AI -> resumes cleanly!
    client.post(f"/api/portal/interview/{tok2}/consent", json={"accepted": True})
    q2 = client.post(f"/api/portal/interview/{tok2}/start").json()["question"]

    assert client.patch("/api/admin/settings", json={"ai_enabled": False}, headers=admin_headers).status_code == 200
    paused = client.post(
        f"/api/portal/interview/{tok2}/answer",
        json={"question_id": q2["id"], "answer": "I built FastAPI and PostgreSQL services handling 100k requests/day.", "client_message_id": "m2"},
    )
    assert paused.status_code == 503
    assert paused.json()["error"]["code"] == "AI_DISABLED"

    # Re-enable AI and retry with SAME client_message_id -> recovers & evaluates!
    assert client.patch("/api/admin/settings", json={"ai_enabled": True}, headers=admin_headers).status_code == 200
    resumed = client.post(
        f"/api/portal/interview/{tok2}/answer",
        json={"question_id": q2["id"], "answer": "I built FastAPI and PostgreSQL services handling 100k requests/day.", "client_message_id": "m2"},
    )
    assert resumed.status_code == 200
    assert client.post(f"/api/portal/interview/{tok2}/end", json={}).status_code == 200

    # Compare both completed interviews
    cmp_res = client.post(
        "/api/interviews/compare",
        json={"interview_ids": [iv1["interview_id"], iv2["interview_id"]]},
        headers=headers,
    )
    assert cmp_res.status_code == 200
    assert len(cmp_res.json()["candidates"]) == 2

    # Admin analytics, system health, token usage, activity log all work
    assert client.get("/api/admin/dashboard", headers=admin_headers).status_code == 200
    assert client.get("/api/admin/analytics", headers=admin_headers).status_code == 200
    assert client.get("/api/admin/token-usage", headers=admin_headers).status_code == 200
    assert client.get("/api/admin/system-health", headers=admin_headers).status_code == 200
    assert client.get("/api/admin/activity", headers=admin_headers).status_code == 200
