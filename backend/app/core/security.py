from __future__ import annotations

import hashlib
import hmac
import secrets
from functools import lru_cache
from typing import Any, Dict, Optional

import jwt
from jwt import PyJWKClient

from app.core.config import Settings
from app.core.errors import UnauthorizedError


def generate_interview_token() -> str:
    """256-bit URL-safe random token for candidate interview links."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """SHA-256 hex digest stored in DB instead of plaintext token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def constant_time_equals(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


@lru_cache(maxsize=4)
def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url, cache_keys=True)


def verify_jwt_token(token: str, settings: Settings) -> Dict[str, Any]:
    """Verify Supabase JWT (or local dev JWT when LOCAL_DEV_AUTH=true outside production)."""
    if not token:
        raise UnauthorizedError("Missing authentication token")

    # Local development / SQA mode (explicitly forbidden in production by Settings validator)
    if settings.LOCAL_DEV_AUTH and settings.APP_ENV != "production":
        try:
            return jwt.decode(
                token,
                settings.LOCAL_DEV_JWT_SECRET,
                algorithms=["HS256"],
                audience="authenticated",
            )
        except jwt.PyJWTError as exc:
            # Fall through if Supabase keys are also configured
            if not settings.SUPABASE_JWT_SECRET and not settings.SUPABASE_JWKS_URL:
                raise UnauthorizedError("Invalid or expired token") from exc

    issuer: Optional[str] = settings.SUPABASE_JWT_ISSUER or None

    # Legacy HS256 shared secret
    if settings.SUPABASE_JWT_SECRET:
        try:
            kwargs: Dict[str, Any] = {
                "algorithms": ["HS256"],
                "audience": "authenticated",
            }
            if issuer:
                kwargs["issuer"] = issuer
            return jwt.decode(token, settings.SUPABASE_JWT_SECRET, **kwargs)
        except jwt.PyJWTError as exc:
            raise UnauthorizedError("Invalid or expired token") from exc

    # Asymmetric JWKS verification
    if settings.SUPABASE_JWKS_URL:
        try:
            client = _get_jwks_client(settings.SUPABASE_JWKS_URL)
            signing_key = client.get_signing_key_from_jwt(token)
            kwargs = {
                "algorithms": ["RS256", "ES256"],
                "audience": "authenticated",
            }
            if issuer:
                kwargs["issuer"] = issuer
            return jwt.decode(token, signing_key.key, **kwargs)
        except Exception as exc:
            raise UnauthorizedError("Invalid or expired token") from exc

    raise UnauthorizedError("Authentication verifier is not configured")


def create_local_dev_jwt(
    user_id: str,
    email: str,
    full_name: str,
    settings: Settings,
    expires_seconds: int = 86400,
) -> str:
    """Issue a signed JWT for local development / SQA testing (never used in production)."""
    import time

    if settings.APP_ENV == "production" or not settings.LOCAL_DEV_AUTH:
        raise UnauthorizedError("Local dev token issuance is disabled")
    now = int(time.time())
    payload = {
        "sub": user_id,
        "email": email,
        "aud": "authenticated",
        "role": "authenticated",
        "user_metadata": {"full_name": full_name},
        "iat": now,
        "exp": now + expires_seconds,
    }
    return jwt.encode(payload, settings.LOCAL_DEV_JWT_SECRET, algorithm="HS256")
