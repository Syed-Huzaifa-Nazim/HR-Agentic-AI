from __future__ import annotations

import re
import uuid

from app.core.errors import NotFoundError


def parse_uuid(value: str, label: str = "resource") -> uuid.UUID:
    try:
        return uuid.UUID(str(value))
    except Exception as exc:
        raise NotFoundError(f"{label} not found") from exc


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    suffix = uuid.uuid4().hex[:6]
    return f"{slug[:40] or 'company'}-{suffix}"
