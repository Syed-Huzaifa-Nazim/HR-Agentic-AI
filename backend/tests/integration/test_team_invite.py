from __future__ import annotations

from tests.conftest import register_company


def _login(client, email: str, name: str = "Invitee") -> dict:
    res = client.post("/api/auth/dev-login", json={"email": email, "full_name": name})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_invited_new_user_joins_inviters_company_with_invited_role(client):
    owner = register_company(client, "owner@example.com", "Invite Co", "Owner")
    inv = client.post("/api/team/invite", json={"email": "New.Hire@Example.com", "role": "hr_manager"}, headers=owner["headers"])
    assert inv.status_code == 201
    assert inv.json()["status"] == "pending_signup"
    assert "new.hire%40example.com" in inv.json()["invite_link"]

    headers = _login(client, "new.hire@example.com")
    assert client.get("/api/auth/me", headers=headers).json()["memberships"] == []

    pending = client.get("/api/auth/invites", headers=headers).json()["items"]
    assert len(pending) == 1 and pending[0]["role"] == "hr_manager" and pending[0]["company_name"] == "Invite Co"

    joined = client.post("/api/auth/complete-registration", json={"invite_company_id": pending[0]["company_id"]}, headers=headers)
    assert joined.status_code == 201, joined.text
    assert joined.json()["company"]["id"] == owner["company"]["id"]
    assert joined.json()["membership"]["role"] == "hr_manager"

    memberships = client.get("/api/auth/me", headers=headers).json()["memberships"]
    assert len(memberships) == 1 and memberships[0]["company_id"] == owner["company"]["id"]
    assert client.get("/api/auth/invites", headers=headers).json()["items"] == []
    emails = {m["email"] for m in client.get("/api/team", headers=owner["headers"]).json()["items"]}
    assert "new.hire@example.com" in emails


def test_cannot_accept_invite_addressed_to_someone_else(client):
    owner = register_company(client, "owner2@example.com", "Invite Co 2", "Owner")
    client.post("/api/team/invite", json={"email": "target@example.com", "role": "recruiter"}, headers=owner["headers"])
    intruder = _login(client, "intruder@example.com", "Intruder")
    res = client.post("/api/auth/complete-registration", json={"invite_company_id": owner["company"]["id"]}, headers=intruder)
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "INVITE_NOT_FOUND"
    assert client.get("/api/auth/me", headers=intruder).json()["memberships"] == []


def test_invite_cannot_be_reused_and_normal_signup_still_works(client):
    owner = register_company(client, "owner3@example.com", "Invite Co 3", "Owner")
    client.post("/api/team/invite", json={"email": "once@example.com", "role": "recruiter"}, headers=owner["headers"])
    headers = _login(client, "once@example.com")
    cid = owner["company"]["id"]
    assert client.post("/api/auth/complete-registration", json={"invite_company_id": cid}, headers=headers).status_code == 201
    assert client.post("/api/auth/complete-registration", json={"invite_company_id": cid}, headers=headers).status_code == 409

    # Regular new-company signup is unchanged
    solo = register_company(client, "solo@example.com", "Solo Co", "Solo")
    assert solo["company"]["name"] == "Solo Co"


def test_registration_requires_company_name_or_invite(client):
    headers = _login(client, "nobody@example.com")
    res = client.post("/api/auth/complete-registration", json={}, headers=headers)
    assert res.status_code == 422
