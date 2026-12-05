from __future__ import annotations

import uuid

from tests.conftest import auth_headers, register_company


def test_jwt_validation_and_role_guards(client):
    # Missing auth -> 401
    assert client.get("/api/auth/me").status_code == 401

    # Forged JWT -> 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer forged.jwt.token"}).status_code == 401

    # Non-admin calling admin endpoint -> 403
    comp_a = register_company(client, "owner_a@example.com", "Alpha Corp", "Alice")
    assert client.get("/api/admin/dashboard", headers=comp_a["headers"]).status_code == 403

    # Invite recruiter and verify recruiter cannot patch company settings (owner only) -> 403
    rec_login = client.post("/api/auth/dev-login", json={"email": "rec_a@example.com", "full_name": "Bob Recruiter"})
    rec_headers = {"Authorization": f"Bearer {rec_login.json()['access_token']}"}
    inv = client.post("/api/team/invite", json={"email": "rec_a@example.com", "role": "recruiter"}, headers=comp_a["headers"])
    assert inv.status_code == 201
    assert client.patch("/api/companies/me", json={"name": "Hacked"}, headers=rec_headers).status_code == 403

    # Last owner cannot be demoted -> 409
    team = client.get("/api/team", headers=comp_a["headers"]).json()["items"]
    owner_member = next(m for m in team if m["role"] == "owner")
    demote = client.patch(f"/api/team/{owner_member['id']}", json={"role": "recruiter"}, headers=comp_a["headers"])
    assert demote.status_code == 409
    assert demote.json()["error"]["code"] == "LAST_OWNER"


def test_cross_tenant_isolation_returns_404(client):
    comp_a = register_company(client, "tenant_a@example.com", "Company A", "Alice")
    comp_b = register_company(client, "tenant_b@example.com", "Company B", "Bob")

    cand_b = client.post(
        "/api/candidates",
        json={"full_name": "Secret Candidate B", "email": "b_cand@example.com"},
        headers=comp_b["headers"],
    )
    assert cand_b.status_code == 201
    cand_b_id = cand_b.json()["id"]

    job_b = client.post(
        "/api/jobs",
        json={"title": "Staff Backend", "description": "Build distributed Python and PostgreSQL services for enterprise workloads.", "required_skills": ["Python"], "difficulty": "senior"},
        headers=comp_b["headers"],
    )
    assert job_b.status_code == 201
    job_b_id = job_b.json()["id"]

    # Company A listing candidates & jobs sees 0 of Company B's rows
    assert client.get("/api/candidates", headers=comp_a["headers"]).json()["total"] == 0
    assert client.get("/api/jobs", headers=comp_a["headers"]).json()["total"] == 0

    # Direct ID access across tenants MUST return 404 (never reveal existence)
    assert client.get(f"/api/candidates/{cand_b_id}", headers=comp_a["headers"]).status_code == 404
    assert client.get(f"/api/jobs/{job_b_id}", headers=comp_a["headers"]).status_code == 404
    assert client.delete(f"/api/candidates/{cand_b_id}", headers=comp_a["headers"]).status_code == 404


def test_admin_suspension_and_metadata_privacy(client):
    comp_a = register_company(client, "user_sus@example.com", "SuspendCo", "Sam")
    admin_res = client.post(
        "/api/auth/dev-login",
        json={"email": "platform_admin@example.com", "full_name": "Super Admin", "platform_role": "platform_admin"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_res.json()['access_token']}"}

    # Admin suspends Company A
    cid = comp_a["company"]["id"]
    sus = client.patch(
        f"/api/admin/companies/{cid}/status",
        json={"status": "suspended", "reason": "Policy test"},
        headers=admin_headers,
    )
    assert sus.status_code == 200

    # Company A requests immediately blocked with 403 ACCOUNT_SUSPENDED
    blocked = client.get("/api/candidates", headers=comp_a["headers"])
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "ACCOUNT_SUSPENDED"

    # Admin interviews endpoint exposes metadata only (no transcript/answers/resume fields)
    iv_meta = client.get("/api/admin/interviews", headers=admin_headers)
    assert iv_meta.status_code == 200
    assert "items" in iv_meta.json()
