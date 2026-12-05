from __future__ import annotations

import io
from reportlab.pdfgen import canvas

from tests.conftest import register_company


def _sample_pdf() -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 750
    for ln in [
        "Tariq Mahmood",
        "Backend Engineer | 2022-2026",
        "EXPERIENCE",
        "Built FastAPI REST services and PostgreSQL schemas handling 200k daily requests.",
        "Deployed containerized workloads on AWS ECS with Docker and GitHub Actions CI/CD.",
        "SKILLS: Python, FastAPI, PostgreSQL, Docker, AWS ECS, Redis",
    ]:
        c.drawString(40, y, ln)
        y -= 18
    c.save()
    return buf.getvalue()


def test_end_to_end_happy_path_and_edge_cases(client):
    comp = register_company(client, "e2e_owner@example.com", "E2E Tech", "E2E Owner")
    headers = comp["headers"]

    # 1. Create job & analyze JD twice (verify hash cache works)
    job = client.post(
        "/api/jobs",
        json={
            "title": "Backend Python Developer",
            "description": "Build reliable FastAPI and PostgreSQL services deployed on AWS ECS with Docker.",
            "required_skills": ["Python", "FastAPI", "PostgreSQL"],
            "difficulty": "mid",
        },
        headers=headers,
    ).json()
    a1 = client.post(f"/api/jobs/{job['id']}/analyze", headers=headers)
    assert a1.status_code == 202
    usage_before = client.get("/api/companies/me/usage", headers=headers).json()["total_calls"]
    a2 = client.post(f"/api/jobs/{job['id']}/analyze", headers=headers)
    assert a2.status_code == 202
    usage_after = client.get("/api/companies/me/usage", headers=headers).json()["total_calls"]
    assert usage_after == usage_before  # 0 extra AI calls on cached JD

    # 2. Create candidate + upload resume + duplicate rejected 409
    cand = client.post("/api/candidates", json={"full_name": "Tariq Mahmood", "email": "tariq@example.com"}, headers=headers).json()
    pdf_bytes = _sample_pdf()
    up = client.post(
        "/api/resumes/upload",
        data={"candidate_id": cand["id"]},
        files={"file": ("tariq.pdf", pdf_bytes, "application/pdf")},
        headers=headers,
    )
    assert up.status_code == 202
    rid = up.json()["resume_id"]
    dup = client.post(
        "/api/resumes/upload",
        data={"candidate_id": cand["id"]},
        files={"file": ("tariq.pdf", pdf_bytes, "application/pdf")},
        headers=headers,
    )
    assert dup.status_code == 409

    # Signed download URL works
    dl = client.get(f"/api/resumes/{rid}/download-url", headers=headers)
    assert dl.status_code == 200
    assert "url" in dl.json()

    # 3. Create interview + issue link + regenerate link invalidates old link
    iv = client.post(
        "/api/interviews",
        json={"candidate_id": cand["id"], "resume_id": rid, "job_id": job["id"], "config": {"num_questions": 5, "duration_min": 15}},
        headers=headers,
    ).json()
    iid = iv["interview_id"]
    link1 = client.post(f"/api/interviews/{iid}/link", headers=headers).json()["token"]
    link2 = client.post(f"/api/interviews/{iid}/link", headers=headers).json()["token"]
    assert client.get(f"/api/portal/interview/{link1}").status_code == 404
    assert client.get(f"/api/portal/interview/{link2}").status_code == 200

    # 4. Consent gate enforced before start
    assert client.post(f"/api/portal/interview/{link2}/start").status_code == 403
    assert client.post(f"/api/portal/interview/{link2}/consent", json={"accepted": True}).status_code == 200
    start = client.post(f"/api/portal/interview/{link2}/start").json()
    q = start["question"]

    # 5. State survives refresh
    state = client.get(f"/api/portal/interview/{link2}/state").json()
    assert state["current_question"]["id"] == q["id"]

    # 6. Submit answer with idempotency check & stale question check
    ans_payload = {
        "question_id": q["id"],
        "answer": "I built FastAPI REST services backed by PostgreSQL and Docker on AWS ECS handling 200k requests/day, cutting latency by 35%.",
        "client_message_id": "idem-key-1",
    }
    r1 = client.post(f"/api/portal/interview/{link2}/answer", json=ans_payload)
    assert r1.status_code == 200
    r1_dup = client.post(f"/api/portal/interview/{link2}/answer", json=ans_payload)
    assert r1_dup.status_code == 200
    assert r1_dup.json()["next_question"]["id"] == r1.json()["next_question"]["id"]
    # Submitting against old q["id"] with a new client_message_id -> 409 STALE_QUESTION
    stale = client.post(
        f"/api/portal/interview/{link2}/answer",
        json={"question_id": q["id"], "answer": "Another answer", "client_message_id": "new-key"},
    )
    assert stale.status_code == 409

    # Complete remaining turns
    q = r1.json()["next_question"]
    for i in range(10):
        resp = client.post(
            f"/api/portal/interview/{link2}/answer",
            json={
                "question_id": q["id"],
                "answer": "I used PostgreSQL indexing, Redis caching, and Pytest CI pipelines in Docker to keep uptime above 99.9% and reduce p95 latency.",
                "client_message_id": f"turn-{i}",
            },
        )
        assert resp.status_code == 200
        if resp.json().get("completed"):
            break
        q = resp.json()["next_question"]

    # 7. Claim map, report, recruiter decision, dashboard, notifications
    claims = client.get(f"/api/interviews/{iid}/claims", headers=headers).json()
    assert len(claims["claims"]) >= 1
    report = client.get(f"/api/reports/{iid}", headers=headers).json()
    assert report["overall_score"] >= 0
    assert "advisory_notice" in report

    dec = client.patch(
        f"/api/interviews/{iid}/decision",
        json={"recruiter_decision": "advance", "recruiter_notes": "Strong concrete examples."},
        headers=headers,
    )
    assert dec.status_code == 200

    dash = client.get("/api/dashboard/summary", headers=headers).json()
    assert dash["completed"] == 1
    notifs = client.get("/api/notifications", headers=headers).json()
    assert len(notifs["items"]) >= 1
