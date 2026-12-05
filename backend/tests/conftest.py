from __future__ import annotations

import os
import sys
import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend root is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Configure isolated test environment BEFORE importing app modules
_TEST_DIR = tempfile.mkdtemp(prefix="hr_ai_test_")
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TEST_DIR) / 'test.db'}"
os.environ["LOCAL_DEV_AUTH"] = "true"
os.environ["LOCAL_DEV_JWT_SECRET"] = "test-secret-key-for-pytest-32chars"
os.environ["LOCAL_STORAGE_DIR"] = str(Path(_TEST_DIR) / "storage")
os.environ["AI_FAKE_PROVIDER"] = "true"
os.environ["RATE_LIMIT_DEFAULT"] = "1000/minute"

from app.core.config import get_settings  # noqa: E402
from app.core.security import create_local_dev_jwt  # noqa: E402
from app.database.session import Base, SessionLocal, engine, init_db_schema  # noqa: E402
from main import create_app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    get_settings.cache_clear()
    Base.metadata.drop_all(bind=engine)
    init_db_schema(engine)
    yield


@pytest.fixture()
def client():
    app = create_app()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db():
    with SessionLocal() as session:
        yield session


def auth_headers(email: str, full_name: str = "Test User", user_id: str | None = None) -> dict:
    uid = user_id or str(uuid.uuid5(uuid.NAMESPACE_DNS, f"dev:{email}"))
    token = create_local_dev_jwt(uid, email, full_name, get_settings())
    return {"Authorization": f"Bearer {token}"}


def register_company(client: TestClient, email: str, company_name: str, full_name: str = "Owner") -> dict:
    res = client.post(
        "/api/auth/dev-login",
        json={"email": email, "full_name": full_name, "platform_role": "user"},
    )
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    comp = client.post("/api/auth/complete-registration", json={"company_name": company_name}, headers=headers)
    assert comp.status_code == 201, comp.text
    return {"headers": headers, "company": comp.json()["company"], "me": res.json()["me"]}
